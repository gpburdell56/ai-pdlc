#!/usr/bin/env python3
"""End-to-end test: runs headless Claude through the PDLC cycle in a throwaway repo.

The run is a chain of scenarios, one file each in tests/scenarios/ (what is asked,
the checks); tests/e2e.md says what each check is for
and how to read a run.

Locally (the default) the remote is a bare git repo in a temporary folder, the
project has no pull requests and no tracker, nothing on GitHub changes, and the
scenarios run in two lanes side by side. With --github the repo is a GitHub repo,
with pull requests and GitHub Issues, which /spec #N reads: that run is the
check before a release (tests/e2e.py --github --reset, or apm run e2e).

Usage: tests/e2e.py [--github [--reset]] [--jobs N] [workdir]
  workdir   where the run's outputs, checks and session logs go (default: a new
            folder in .ai-pdlc/runs/ at the repo root, see tests/runs.py). The
            clone always goes in a temporary folder outside this repo.
  --github  run on the GitHub test repo instead (E2E_REMOTE=github does the same).
  --reset   with --github, wipe the test repo first: delete all its issues and the
            spec:* and finding labels, close its pull requests, delete the skills'
            branches. Needed whenever a previous run left issues behind. A local run
            starts from a fresh copy, so it refuses --reset.
  --jobs N  run up to N lanes of scenarios at once (scenarios.py lanes): a scenario
            forks a new lane, in its own clone and remote, from the tag of the
            scenario it starts from. Local only; default 2 (1 runs every scenario in
            one clone, in file order).
Env:  E2E_REPO     GitHub repo to use (default gpburdell56/pdlc-e2e-test). Its name
                   must contain "e2e". It may be empty: a run from the start force-pushes
                   the sample project in tests/e2e/sample/ as its main.
      E2E_REMOTE   local (default) or github.
      E2E_STORE    local runs: the bare repo each run copies its remote from and
                   pushes the e2e-after-* tag of each scenario whose checks all passed
                   to, so a bad run keeps the last good state (default .ai-pdlc/e2e-remote.git at
                   the repo root; made from tests/e2e/sample/ the first time).
      E2E_HISTORY  file the run appends one line to: date, commit, scenarios,
                   minutes, checks passed, blocked calls, on-the-fly scripts and each
                   step's minutes (default tests/e2e-history.tsv in the package).
      SCENARIOS    run only these scenarios, in order, each starting from one before
                   it (default: every scenario with "in full run: yes"). The first
                   starts from the tag e2e-after-<its starts from> that an earlier run
                   pushed, with the current package reinstalled over it. Issues from
                   earlier scenarios are not restored, so a scenario that reads the
                   tracker's history (/retro, duplicate checks) sees less than in a
                   full run. Locally the tags come from E2E_STORE; on GitHub, --reset
                   deletes unmerged spec/* branches, which a later scenario may need.
                   Run the full chain before tagging a release.
                   Example: SCENARIOS=shared-component tests/e2e.py
"""
import argparse
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(HERE))
import e2e_probe  # noqa: E402
import logs  # noqa: E402
import runs  # noqa: E402
import scenarios  # noqa: E402

CHECK_SPECS = PKG / ".apm" / "skills" / "spec" / "scripts" / "check_specs.py"
# Every step gets plain shell tools, the reviewer agents and scripts in the run's tmp
# folder. git, gh and the package's scripts come from the rules /bootstrap writes to
# .claude/settings.json, as they would for a user, so a command those rules miss
# shows up as blocked in the incident report. Only a /bootstrap step, which writes
# them, gets the commands it needs from here.
BASE_TOOLS = ["Agent", "Bash(timeout:*)", "Bash(ls:*)", "Bash(find:*)", "Bash(cat:*)", "Bash(grep:*)",
              "Bash(sed:*)", "Bash(cp:*)", "Bash(mv:*)", "Bash(mkdir:*)", "Bash(echo:*)", "Bash(printf:*)",
              "Bash(head:*)", "Bash(tail:*)", "Bash(wc:*)", "Bash(sort:*)", "Bash(diff:*)"]
SETUP_TOOLS = ["Bash(git:*)", "Bash(gh auth:*)", "Bash(gh api:*)", "Bash(gh repo:*)", "Bash(gh issue list:*)",
               "Bash(gh pr create:*)", "Bash(gh pr list:*)",
               "Bash(python3 .claude/skills/bootstrap/scripts/permissions.py:*)",
               "Bash(python3 .claude/skills/spec/scripts/check_specs.py:*)", "Bash(python3 -m:*)"]

PLAIN_REMOTE = "its remote is a plain git repo"  # in the note of a local run's sessions


def sh(*cmd, check=False, quiet=True, **kw):
    """Run a command; return its stdout, stripped. With check, a failure ends the run."""
    r = subprocess.run(cmd, capture_output=quiet, text=True, **kw)
    if check and r.returncode != 0:
        sys.exit(f"failed: {' '.join(map(str, cmd))}\n{r.stderr or ''}")
    return (r.stdout or "").strip()


def ok(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw).returncode == 0


def git(*args, **kw):
    return sh("git", *args, **kw)


SAMPLE = HERE / "e2e" / "sample"  # the project every run from the start begins with


def sample_repo(folder, to, message, change=None):
    """The sample project in a folder as a bare repo: one commit on main, tagged e2e-baseline.
    change, if given, gets the copy before it is committed."""
    with tempfile.TemporaryDirectory() as d:
        top = Path(d) / "sample"
        shutil.copytree(folder, top, ignore=shutil.ignore_patterns("__pycache__"))
        if change:
            change(top)
        git("init", "-q", "-b", "main", cwd=top, check=True)
        git("config", "user.email", "e2e@example.com", cwd=top)
        git("config", "user.name", "e2e", cwd=top)
        git("add", "-A", cwd=top, check=True)
        git("commit", "-qm", message, cwd=top, check=True)
        git("tag", "e2e-baseline", cwd=top, check=True)
        git("clone", "-q", "--bare", str(top), str(to), check=True)


class Run:
    def __init__(self, a):
        self.remote, self.repo, self.reset, self.jobs = a.remote, a.repo, a.reset, a.jobs
        self.work = Path(a.workdir or runs.run_dir("e2e"))
        self.work.mkdir(parents=True, exist_ok=True)
        self.store = Path(os.environ.get("E2E_STORE") or PKG.parent / ".ai-pdlc" / "e2e-remote.git")
        self.history = os.environ.get("E2E_HISTORY") or str(PKG / "tests" / "e2e-history.tsv")
        self.log = self.work / "e2e.log"
        self.sessions = self.work / "sessions.tsv"
        self.trace = self.work / "trace.jsonl"
        self.checks = self.work / "checks.txt"
        self.checks_ok = self.checks_all = 0
        self.started = time.monotonic()
        self.rev = runs.rev()
        self.order = a.order
        # Outside this repo, so Claude Code doesn't load this repo's CLAUDE.md into the run.
        self.clone = Path(tempfile.mkdtemp()) / Path(self.repo).name
        self.origin = self.clone.parent / "origin.git"
        self.tmp = self.clone.parent / "tmp"
        self.clones = [self.clone]  # one per session of a side-by-side group, made when first needed
        self.conflicts = []  # the built branches the script couldn't merge after the last group
        self.sample = SAMPLE  # None: the store's own e2e-baseline, as tests/later.py needs
        self.model, self.tools = None, []  # Claude Code's own default, and no more tools; tests/later.py sets both
        self.branches = {}  # {"branch N": the branch step N of the current scenario left its clone on}

    def minutes(self):
        return int((time.monotonic() - self.started) // 60)

    def say(self, line, log=True):
        print(line, flush=True)
        if log:
            with open(self.log, "a") as f:
                f.write(line + "\n")

    # Setup.

    def wipe_github(self):
        self.say(f"== resetting {self.repo}", log=False)
        r = self.repo
        for n in sh("gh", "issue", "list", "-R", r, "--state", "all", "--limit", "500", "--json", "number",
                    "--jq", ".[].number").split():
            sh("gh", "issue", "delete", n, "-R", r, "--yes")
        for label in sh("gh", "label", "list", "-R", r, "--limit", "200", "--json", "name", "--jq",
                        '.[].name | select(startswith("spec:") or . == "finding")').splitlines():
            sh("gh", "label", "delete", label, "-R", r, "--yes")
        # Pull requests can't be deleted: close the open ones and remove the skills' branches.
        for pr in sh("gh", "pr", "list", "-R", r, "--state", "open", "--limit", "200", "--json", "number",
                     "--jq", ".[].number").split():
            sh("gh", "pr", "close", pr, "-R", r)
        for prefix in ("spec/", "change/", "pdlc/", "retro/"):
            for ref in sh("gh", "api", f"repos/{r}/git/matching-refs/heads/{prefix}", "--jq", ".[].ref").split():
                sh("gh", "api", "-X", "DELETE", f"repos/{r}/git/{ref}")

    def prepare(self):
        start = scenarios.load()[self.order[0]].get("starts from")
        self.partial = start != "baseline"
        if self.remote == "github":
            if sh("gh", "issue", "list", "-R", self.repo, "--state", "all", "--limit", "1", "--json", "number",
                  "--jq", "length") != "0":
                sys.exit(f"{self.repo} already has issues from an earlier run; rerun with --github --reset")
            self.say(f"== preparing {self.clone}", log=False)
            sh("gh", "repo", "clone", self.repo, str(self.clone), "--", "-q", check=True)
        else:
            # The store keeps the e2e-after-* tags between local runs; each run works
            # on its own bare copy, so it needs no reset and runs don't collide.
            if not self.store.is_dir():
                self.store.parent.mkdir(parents=True, exist_ok=True)
                sample_repo(SAMPLE, self.store, "Sample project")
            self.say(f"== preparing {self.clone} (remote: {self.origin}, local)", log=False)
            git("clone", "-q", "--bare", str(self.source()), str(self.origin), check=True)
            (self.work / "origin.txt").write_text(str(self.origin))  # a lane that forks from this one copies it
            git("clone", "-q", str(self.origin), str(self.clone), check=True)
        os.chdir(self.clone)
        base = f"e2e-after-{start}" if self.partial else "e2e-baseline"
        git("fetch", "-q", "--tags", "origin")
        if not self.partial and self.sample:
            self.fetch_sample()
        if not ok("git", "rev-parse", "-q", "--verify", f"refs/tags/{base}"):
            where = self.repo if self.remote == "github" else self.source()
            sys.exit(f"no tag {base} in {where}; run the scenario {start} first, or a full run, which leaves every tag")
        git("-c", "advice.detachedHead=false", "checkout", "-q", base, check=True)
        git("checkout", "-q", "-B", "main", check=True)
        self.hide_tags()
        git("config", "user.email", "e2e@example.com")
        git("config", "user.name", "e2e")
        # Claude's memory for this clone persists between runs (the path is the same),
        # so notes from an earlier run would change how this one behaves. Clear it.
        memory = runs.project_dir(self.clone) / "memory"
        if "e2e" in memory.parent.name:
            shutil.rmtree(memory, ignore_errors=True)
        for f in (self.sessions, self.trace, self.log, self.checks):
            f.write_text("")
        if not Path("apm.yml").exists():
            sh("apm", "init", "-y")
        # On a later start this reinstalls the current package over the old one. apm
        # keeps its record of what it deployed outside git, so a fresh clone has none and
        # apm refuses to overwrite a skill that changed since; remove the files the
        # lockfile lists as deployed first.
        if self.partial and Path("apm.lock.yaml").exists():
            for p in re.findall(r"^  - (\.claude/\S+)$", Path("apm.lock.yaml").read_text(), re.M):
                shutil.rmtree(p) if Path(p).is_dir() else Path(p).unlink(missing_ok=True)
        if self.partial:
            self.use_this_package()
            if self.remote == "local":
                self.leave_github()
        r = subprocess.run(["apm", "install", str(PKG), "--target", "claude"], capture_output=True, text=True)
        (self.work / "install.log").write_text(r.stdout + r.stderr)
        if r.returncode != 0:
            sys.exit(r.stdout + r.stderr)
        if (PKG / ".apm/skills/spec/SKILL.md").read_text() != Path(".claude/skills/spec/SKILL.md").read_text():
            sys.exit(f"installed skills don't match {PKG}; see {self.work}/install.log")
        # A later start refreshes the permission rules as a user would by running
        # /bootstrap again: it only adds the rules the current package has and they lack.
        if self.partial:
            cmd = [sys.executable, ".claude/skills/bootstrap/scripts/permissions.py",
                   *(["--github"] if self.remote == "github" else []),
                   "--command", "python3 -m unittest", "--write"]
            r = subprocess.run(cmd, capture_output=True, text=True)
            with open(self.work / "install.log", "a") as f:
                f.write(r.stdout + r.stderr)
            if r.returncode != 0:
                sys.exit(r.stderr)
        git("add", "-A")
        git("commit", "-qm", f"Install bootstrap package from {base}")
        git("push", "-q", "--force", "origin", "main", check=True)
        self.brief()

    def fetch_sample(self):
        """The start state is always the sample in this folder, whatever the store or the GitHub repo
        has from before. The run then force-pushes it as the remote's main."""
        with tempfile.TemporaryDirectory() as d:
            sample_repo(self.sample, Path(d) / "sample.git", "Sample project")
            git("fetch", "-q", str(Path(d) / "sample.git"), "+refs/tags/e2e-baseline:refs/tags/e2e-baseline", check=True)

    def use_this_package(self):
        """Point the start state's apm files at this package. They name the package by its
        absolute path where the tag was made: if that is gone, apm install fails; if it is
        there, the project gets the package twice."""
        manifest, lock = Path("apm.yml"), Path("apm.lock.yaml")
        if not lock.exists():
            return
        paths = re.findall(rf"^\s+local_path: (/.*/{re.escape(PKG.name)})$", lock.read_text(), re.M)
        # apm.yml can name a path the lockfile doesn't, and must name the package once.
        kept, seen = [], False
        for line in manifest.read_text().splitlines(keepends=True):
            m = re.fullmatch(rf"(\s+- )(/.*/{re.escape(PKG.name)})\n?", line)
            if m:
                if seen:
                    continue
                line, seen = f"{m[1]}{PKG}\n", True
            kept.append(line)
        manifest.write_text("".join(kept))
        text = lock.read_text()
        for p in paths:
            text = re.sub(rf"{re.escape(p)}$", lambda _: str(PKG), text, flags=re.M)
        lock.write_text(text)

    def leave_github(self):
        """Make the start state a local project's: a tag from a GitHub run names GitHub in the
        constitution and has the gh rules, and permissions.py only adds rules."""
        constitution, settings = Path("specs/constitution.md"), Path(".claude/settings.json")
        if constitution.exists():
            constitution.write_text(re.sub(r"^- \*\*(Issue tracker|Pull requests):\*\*(?! *none\b).*$", r"- **\1:** none",
                                           constitution.read_text(), flags=re.M | re.I))
        if settings.exists():
            rules = json.loads(settings.read_text())
            for kind, listed in rules.get("permissions", {}).items():
                if kind in ("allow", "deny"):
                    rules["permissions"][kind] = [r for r in listed if not r.startswith("Bash(gh ")]
            settings.write_text(json.dumps(rules, indent=2) + "\n")

    def brief(self):
        """The scratch folder, and the note every session gets."""
        # Scratch files go outside the clone, so a step can't commit them by mistake.
        # Every blocked tool call costs a retry (see tests/logs.py), so the run gets one
        # folder it may write to, and no Python bytecode to clean up.
        self.tmp.mkdir(exist_ok=True)
        os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
        if self.remote == "github":
            tracker = (f"Treat every confirmation as approved. The issue tracker is GitHub Issues for {self.repo}, "
                       "reached with the gh CLI.")
        else:
            tracker = ("Treat every confirmation as approved. This project has no issue tracker and no pull "
                       f"requests: {PLAIN_REMOTE} and gh isn't available, so when /bootstrap "
                       "asks, the answer is none for both.")
        how = (
            "Run every command from the repo root (the current directory), without cd or git -C. "
            f"Put temporary files, such as commit messages and helper scripts, in {self.tmp}. "
            "Keep each shell command plain, because commands with ${...}, { ...; } groups, shell variables or "
            f"backslash line breaks are refused: write anything longer as a script in {self.tmp} and run it "
            "with python3.)")
        # A change asked for in plain words isn't told to answer its own questions: what it does
        # when nobody can is in the change rule, and part of what such a step tests. A scenario
        # can ask the same for a command, with `nobody answers`.
        self.plain_note = f"(Headless test run: nobody can answer questions. {how}"
        self.note = (
            "(Headless test run: nobody can answer questions. Where the skill says to ask the user, state the "
            "question, choose a sensible answer yourself, say what you chose, and continue. "
            "When /spec offers to start /build, say no: this run starts it as its next step. "
            "When asked to accept a BLOCKER still open after the review rounds, say yes: it becomes a line in specs/findings.md. "
            f"{tracker} {how}")

    def source(self):
        """Where a local run copies its remote from: the store, or for a lane that forks
        from another lane, that lane's own remote (E2E_SOURCE), which has this run's tags."""
        return Path(os.environ["E2E_SOURCE"]) if os.environ.get("E2E_SOURCE") else self.store

    def hide_tags(self):
        """Once main is on the start state, drop every tag, so a session's `git log --all` can't
        show how an earlier run did the same work. The store keeps them; the GitHub test repo does
        too, where only a fetch that asks for tags brings them back. This run adds its own later."""
        places = [self.clone, self.origin] if self.remote == "local" else [self.clone]
        for place in places:
            tags = git("tag", cwd=place).split()
            if tags:
                git("tag", "-d", *tags, cwd=place, check=True)
        git("config", "remote.origin.tagOpt", "--no-tags", cwd=self.clone, check=True)

    def keep_tag(self, name, passed):
        """Tag the scenario's end state: in the lane's own remote always, so the next run of the
        lane and the lanes that fork from it start there; in the store only when every check of
        the scenario passed, so a bad run can't replace the last good state there."""
        tag = f"e2e-after-{name}"
        git("tag", "-f", tag)
        ok("git", "push", "-q", "--force", "origin", tag)
        if self.remote != "local":
            return
        if passed:
            ok("git", "push", "-q", "--force", str(self.store), f"refs/tags/{tag}")
        else:
            self.say(f"   kept the store's {tag}: a check of {name} missed")

    # Steps: each is one headless session running one request of a scenario.

    def clone_for(self, i):
        """The clone and scratch folder of the i-th session of a group: the run's own first,
        then one more per session, as another person's checkout of the same remote."""
        while len(self.clones) <= i:
            c = self.clone.parent / f"{self.clone.name}-{len(self.clones) + 1}"
            git("clone", "-q", "--no-tags", git("remote", "get-url", "origin"), str(c), check=True)
            git("config", "user.email", "e2e@example.com", cwd=c)
            git("config", "user.name", "e2e", cwd=c)
            self.clones.append(c)
        tmp = self.tmp if i == 0 else self.tmp.with_name(f"{self.tmp.name}-{i + 1}")
        tmp.mkdir(exist_ok=True)
        return self.clones[i], tmp

    def claude(self, n, prompt, clone, tmp):
        """Run one headless session in the clone: its exit code and its saved log."""
        sid = str(uuid.uuid4())
        tools = BASE_TOOLS + [f"Bash(python3 {tmp}/*)"] + self.tools
        if prompt.startswith("/bootstrap"):
            tools += SETUP_TOOLS
        # Claude Code ignores a project's allow rules until someone trusts the folder,
        # as a user does the first time they open their repo. Each run's clone is new
        # and untrusted, so pass the rules /bootstrap wrote explicitly.
        settings = ["--settings", ".claude/settings.json"] if (clone / ".claude/settings.json").exists() else []
        # Leave out the user's own setup (plugins, skills, settings, hooks, MCP servers
        # and connectors), so the run sees only the package and Claude Code's built-ins,
        # as it would on anyone's machine.
        with open(self.work / f"{n}.out", "w") as out:
            rc = subprocess.run(["claude", "-p", prompt, "--session-id", sid,
                                 "--setting-sources", "project,local", "--strict-mcp-config",
                                 "--permission-mode", "acceptEdits", "--add-dir", str(tmp), *settings,
                                 *(["--model", self.model] if self.model else []),
                                 "--allowedTools", *tools],
                                cwd=clone, stdout=out, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL).returncode
        # Keep the session's log (and its subagents') with the run's outputs.
        return rc, runs.save(sid, clone, self.work / "sessions")

    def values(self):
        """What a request's {branch N} and {unmerged} stand for now."""
        return {**self.branches, "unmerged": next(iter(self.conflicts), None)}

    def heads(self):
        """{branch: commit} on the remote, main left out."""
        rows = [row.split("\t") for row in git("ls-remote", "--heads", "origin").splitlines()]
        return {ref: sha for sha, ref in rows if ref != "refs/heads/main"}

    def keep_changed(self, n, clone, main, pushed):
        """Keep the files a step changed since main, in <step>.changed: on the branch it left its
        clone on, and in the commits it pushed, since a session may go back to main at its end."""
        git("fetch", "-q", "origin", cwd=clone)
        files = set()
        for commit in ["HEAD", *pushed]:
            r = subprocess.run(["git", "diff", "--name-only", f"{main}...{commit}"], cwd=clone, capture_output=True, text=True)
            files |= set(r.stdout.splitlines()) if r.returncode == 0 else {f"unknown: {r.stderr.strip()}"}
        (self.work / f"{n}.changed").write_text(json.dumps(sorted(files)))

    def changed(self, scenario, step):
        """The files the step changed, or None if it didn't run."""
        f = self.work / f"{scenario}.{step}.changed"
        return json.loads(f.read_text()) if f.exists() else None

    def hide_remote(self, clone):
        """Take the clone's remote away, with its branches, as in a repo that never had one."""
        git("remote", "remove", "origin", cwd=clone, check=True)

    def restore_remote(self, clone):
        """Put the remote back and push what the session left, so that the script can play the
        user's merges and read the result as in any other run."""
        git("remote", "add", "origin", str(self.origin), cwd=clone, check=True)
        git("config", "remote.origin.tagOpt", "--no-tags", cwd=clone, check=True)
        git("push", "-q", "--force", "origin", "--all", cwd=clone, check=True)
        git("fetch", "-q", "origin", cwd=clone, check=True)

    def group(self, scenario, steps, held):
        """Run the (name, request) steps at the same time, each in its own clone, then play
        the user's merges. Most groups are one step, in the run's own clone."""
        fields = scenarios.load().get(scenario, {})
        alone, no_remote = fields.get("nobody answers", []), "no remote" in fields
        main_before = git("ls-remote", "origin", "refs/heads/main").split("\t")[0]
        heads_before = self.heads()
        places = [self.clone_for(i) for i in range(len(steps))]
        ended = {}

        def session(name, request, clone, tmp):
            start = time.monotonic()
            note = self.plain_note if scenarios.plain(name) or int(name.split("-")[0]) in alone else self.note
            if no_remote:
                note = note.replace(PLAIN_REMOTE, "it has no remote")
            prompt = f"{request} {note.replace(str(self.tmp), str(tmp))}"
            rc, saved = self.claude(f"{scenario}.{name}", prompt, clone, tmp)
            ended[name] = rc, saved, int(time.monotonic() - start)
        threads = []
        for (name, request), (clone, tmp) in zip(steps, places):
            self.say(f"== {scenario}.{name}: {request}" + (f" (in {clone.name})" if len(steps) > 1 else ""))
            threads.append(threading.Thread(target=session, args=(name, request, clone, tmp)))
        if no_remote:
            self.hide_remote(self.clone)
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        if no_remote:
            self.restore_remote(self.clone)
        # The skills never merge, so main must not move while one runs.
        moved = git("ls-remote", "origin", "refs/heads/main").split("\t")[0] != main_before
        for (name, _), (clone, _) in zip(steps, places):
            n = f"{scenario}.{name}"
            if name not in ended:
                sys.exit(f"{n}: its session could not run")
            rc, saved, took = ended[name]
            with open(self.sessions, "a") as f:
                f.write(f"{n}\t{saved or ''}\n")
            if saved:
                logs.record(saved, self.trace, plain=scenarios.PLAIN if scenarios.plain(name) else None)
            self.say(f"   {name}: exit={rc} time={took // 60}m{took % 60}s")
            if moved:
                with open(self.work / "main-moved", "a") as f:
                    f.write(n + "\n")
            # Every skill commits its own files on a branch; anything left behind is noted
            # and committed on whatever branch is checked out, so the next step can run.
            status = git("status", "--porcelain", cwd=clone)
            if status:
                (self.work / f"{n}.leftovers").write_text(status + "\n")
                git("add", "-A", cwd=clone)
                git("commit", "-qm", f"e2e: after {n}", cwd=clone)
                git("push", "-q", "-u", "origin", "HEAD", cwd=clone)
            # Of two sessions side by side, nobody can tell which one pushed a branch neither is on.
            pushed = [sha for ref, sha in self.heads().items() if heads_before.get(ref) != sha] if len(steps) == 1 else []
            self.keep_changed(n, clone, main_before, pushed)
            branch = git("branch", "--show-current", cwd=clone)
            self.branches[f"branch {name.split('-')[0]}"] = branch if branch != "main" else None
        # Play the user: merge every open pull request, oldest first. /build opens one
        # only once the work is built, so a plan waiting for /build has none. A scenario
        # may hold the merge after a step, to leave a built change unmerged.
        self.conflicts = []
        if held:
            self.say("   merge held: the user hasn't merged yet")
        elif self.remote == "github":
            for pr, branch in (row.split("\t") for row in sh(
                    "gh", "pr", "list", "-R", self.repo, "--state", "open", "--json", "number,headRefName", "--jq",
                    r'sort_by(.number) | .[] | "\(.number)\t\(.headRefName)"').splitlines()):
                if not ok("gh", "pr", "merge", pr, "-R", self.repo, "--merge", "--delete-branch"):
                    self.conflicts.append(branch)
                    self.say(f"   could not merge pull request #{pr} ({branch})")
        else:
            self.merge_local()
        for clone in self.clones:
            git("checkout", "-q", "main", cwd=clone)
            git("pull", "-q", "origin", "main", cwd=clone)

    def unmerged(self):
        """The skills' branches not yet merged into main on the remote."""
        git("fetch", "-q", "--prune", "origin")
        out = git("branch", "-r", "--no-merged", "origin/main", "--format=%(refname:short)")
        return [m.group(1) for b in out.splitlines() if (m := re.match(r"^origin/((?:spec|change|pdlc|retro)/.*)$", b))]

    def merge_local(self):
        """Play the user without pull requests: merge each skill branch whose plan is gone,
        oldest first. A branch that still has a plan is waiting for /build."""
        ready = []
        for b in self.unmerged():
            if any(p.endswith(".md") for p in git("ls-tree", "-r", "--name-only", f"origin/{b}", "--",
                                                  "specs/plans/").splitlines()):
                continue
            first = git("log", "--reverse", "--format=%ct", f"origin/main..origin/{b}").split()
            ready.append((int(first[0]) if first else 0, b))
        git("checkout", "-q", "main")
        git("pull", "-q", "origin", "main")
        for _, b in sorted(ready):
            if ok("git", "merge", "-q", "--no-ff", "--no-edit", f"origin/{b}") and ok("git", "push", "-q",
                                                                                       "origin", "main"):
                ok("git", "push", "-q", "origin", "--delete", b)
            else:
                ok("git", "merge", "--abort")
                self.conflicts.append(b)
                self.say(f"   could not merge branch {b}")

    # Checks, by the name a scenario lists them under; tests/e2e.md has a row for each.

    def expect(self, name, passed):
        self.checks_all += 1
        self.checks_ok += bool(passed)
        line = f"  {'ok  ' if passed else 'MISS'} {name}"
        print(line, flush=True)
        with open(self.checks, "a") as f:
            f.write(line + "\n")

    def snapshot(self, scenario):
        before = {"head": git("rev-parse", "HEAD"), "capabilities": capability_count()}
        (self.work / f"{scenario}.before").write_text(json.dumps(before))

    def before(self, scenario, field):
        return json.loads((self.work / f"{scenario}.before").read_text())[field]

    def steps_of(self, scenario):
        """(step, session log) for each step of the scenario."""
        rows = [line.split("\t", 1) for line in self.sessions.read_text().splitlines() if line]
        return [(s, p) for s, p in rows if s.startswith(scenario + ".") and p]

    def merged(self, scenario, *args):
        """git log of the commits the scenario merged into main: their messages are its records."""
        return git("log", f"{self.before(scenario, 'head')}..HEAD", *args)

    def plan_commits(self, scenario):
        return self.merged(scenario, "--format=%H", "--grep=^Plan: specs/plans/").split()

    def record_commits(self, scenario):
        return self.merged(scenario, "--format=%H", "--grep=^Plan: removed specs/plans/").split()

    def run_checks(self, scenario):
        """Every scenario gets main-unmoved and no-leftovers, and the checks it lists."""
        s = scenarios.load()[scenario]
        names = ["main-unmoved", "no-leftovers"]
        for c in names + s.get("checks", []):
            fn = globals().get("check_" + c.replace("-", "_"))
            try:
                passed = bool(fn(self, scenario))
            except Exception as e:  # a check that can't run has failed
                print(f"   {c}: {type(e).__name__}: {e}")
                passed = False
            self.expect(f"{scenario}: {c}", passed)

    # The whole run.

    def scenario(self, name):
        self.say(f"== scenario {name}")
        s = scenarios.load()[name]
        if s.get("empties"):
            self.empty(s["empties"])
        if s.get("no remote"):
            self.say_no_remote()
        self.snapshot(name)
        numbers = self.file_issues(name, s["issues"])
        requests = dict(zip(scenarios.steps(s), s["requests"]))
        self.branches, self.conflicts = {}, []
        for steps in scenarios.groups(s):
            ready = []
            for step in steps:
                request = scenarios.request(requests[step], {**numbers, **self.values()})
                if request:
                    ready.append((step, request))
                else:
                    self.say(f"== {name}.{step}: skipped, no branch for: {requests[step]}")
            if ready:
                self.group(name, ready, any(scenarios.held(s, step) for step in steps))
        # A later run, or a lane that forks from here, starts from this state
        # (SCENARIOS=<the next one>); the store gets it only once its checks pass.
        git("tag", "-f", f"e2e-after-{name}")
        ok("git", "push", "-q", "--force", "origin", f"e2e-after-{name}")
        (self.work / f"{name}.done").write_text("")  # a lane that forks from here may start (--jobs)
        before = self.checks_ok, self.checks_all
        self.run_checks(name)
        self.keep_tag(name, passed=self.checks_ok - before[0] == self.checks_all - before[1])

    def empty(self, what):
        """Play a user who skipped part of /bootstrap: put the glossary back to the package's
        template, with no entries, on main and its remote, before the scenario's first step."""
        template = HERE.parent / ".apm" / "skills" / "bootstrap" / "assets" / f"{what}.md"
        Path("specs", f"{what}.md").write_text(template.read_text())
        git("add", f"specs/{what}.md")
        git("commit", "-qm", f"e2e: the user empties specs/{what}.md", check=True)
        git("push", "-q", "origin", "HEAD:main", check=True)
        self.say(f"   emptied specs/{what}.md")

    def say_no_remote(self):
        """Make the constitution on main say that there is no remote, before the first step."""
        f = Path("specs/constitution.md")
        text, n = re.subn(r"^- \*\*Pull requests:\*\*.*$", "- **Pull requests:** none; there is no remote, "
                          "and the user merges each branch", f.read_text(), flags=re.M)
        if n != 1:
            sys.exit(f"{f} has {n} Pull requests lines, not one")
        f.write_text(text)
        git("commit", "-qam", "e2e: the project has no remote", check=True)
        git("push", "-q", "origin", "HEAD:main", check=True)

    def file_issues(self, scenario, issues):
        """File a GitHub scenario's issues in the test repo, as a user would have:
        {"issue N": its number}, also kept in <scenario>.issues for its checks."""
        numbers = {}
        for i, issue in enumerate(issues, 1):
            if issue["label"]:
                sh("gh", "label", "create", issue["label"], "-R", self.repo, "--force", check=True)
            url = sh("gh", "issue", "create", "-R", self.repo, "--title", issue["title"], "--body", issue["body"],
                     *(["--label", issue["label"]] if issue["label"] else []), check=True)
            numbers[f"issue {i}"] = url.strip().rsplit("/", 1)[-1]
            self.say(f"   filed issue #{numbers[f'issue {i}']}: {issue['title']}")
        (self.work / f"{scenario}.issues").write_text(json.dumps(numbers))
        return numbers

    def issues(self, scenario):
        f = self.work / f"{scenario}.issues"
        return list(json.loads(f.read_text()).values()) if f.exists() else []

    def report(self, label, checks):
        """The incidents that slow a run down, and one history line with the checks
        passed, so recurring incidents and slow changes show up across runs."""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            logs.report(str(self.sessions), self.history, f"{self.rev} {label}", str(self.minutes()), checks)
        print(buf.getvalue(), end="")
        (self.work / "incidents.txt").write_text(buf.getvalue())
        (self.work / "trace-summary.txt").write_text(logs.summary(logs.read(self.trace)) + "\n")

    def main(self):
        self.prepare()
        for name in self.order:
            self.scenario(name)
        label = ",".join(self.order)
        print(f"== result (scenarios {label}, total {self.minutes()}m)")
        self.expect("run: tests-pass", check_tests_pass(self, None))
        print("Checks by scenario:")
        print(self.checks.read_text(), end="")
        # The logs are copied into the run folder; drop Claude Code's own copy of this clone's folder.
        for clone in self.clones:
            runs.forget(clone)
        self.report(("local " if self.remote == "local" else "") + label, f"{self.checks_ok}/{self.checks_all}")
        if self.remote == "github":
            print(sh("gh", "issue", "list", "-R", self.repo, "--state", "all", "--json", "number,title,state,labels",
                     "--jq", '.[] | "#\\(.number) [\\(.state)] \\(.title) (\\([.labels[].name]|join(", ")))"'))
        else:
            findings = Path("specs/findings.md")
            print(findings.read_text() if findings.exists() else "No specs/findings.md: no open problems.")
        print("\n".join(git("log", "--format=%h %s", "main").splitlines()[:30]))
        print(f"These checks only report. Read the step outputs, records and findings too, with the questions "
              f"in {PKG}/tests/e2e.md and each scenario's file.")
        print(f"Run folder: {self.work} (step outputs, checks.txt, incidents.txt, trace.jsonl, trace-summary.txt, "
              f"sessions/)   History: {self.history}")
        print(f"Repo: https://github.com/{self.repo}" if self.remote == "github"
              else f"Remote: {self.origin} (local; tags also in {self.store})")

    def lanes(self):
        """--jobs: run each lane as its own run of this script, in a subfolder of the run
        folder, as soon as the lane it forks from has tagged the scenario it starts from;
        then put their checks, sessions and trace together and write one history line."""
        lanes = [(start, names) for start, names in scenarios.lanes(names=self.order)]
        state, procs = ["waiting"] * len(lanes), [None] * len(lanes)
        for f in (self.checks, self.sessions, self.trace):
            f.write_text("")
        while True:
            for i, p in enumerate(procs):
                if state[i] == "running" and p.poll() is not None:
                    state[i] = "done"
                    print(f"== lane {i + 1} done ({','.join(lanes[i][1])}), see {self.work}/lane-{i + 1}.log",
                          flush=True)
            if all(s == "done" for s in state):
                break
            for i, (start, names) in enumerate(lanes):
                if state[i] != "waiting" or state.count("running") >= self.jobs:
                    continue
                parent = next((j for j, (_, other) in enumerate(lanes) if start in other), None)
                if parent is not None and not (self.work / f"lane-{parent + 1}" / f"{start}.done").exists():
                    if state[parent] == "done":  # the lane it forks from ended before that scenario
                        state[i] = "done"
                        print(f"== lane {i + 1} skipped: {start} never finished", flush=True)
                    continue
                print(f"== lane {i + 1} from {start}: {','.join(names)}", flush=True)
                lane = self.work / f"lane-{i + 1}"
                env = {**os.environ, "E2E_REMOTE": "local", "SCENARIOS": ",".join(names),
                       "E2E_HISTORY": str(lane / "history.tsv")}
                if parent is not None:  # fork from the parent lane's remote, which has this run's tag
                    env["E2E_SOURCE"] = (self.work / f"lane-{parent + 1}" / "origin.txt").read_text().strip()
                with open(self.work / f"lane-{i + 1}.log", "w") as log:
                    procs[i] = subprocess.Popen([sys.executable, __file__, "--jobs", "1", str(lane)], env=env,
                                                stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
                state[i] = "running"
            time.sleep(5)
        for i in range(len(lanes)):
            for f in ("checks.txt", "sessions.tsv", "trace.jsonl"):
                part = self.work / f"lane-{i + 1}" / f
                if part.exists():
                    with open(self.work / f, "a") as out:
                        out.write(part.read_text())
        lines = [line for line in self.checks.read_text().splitlines() if line]
        passed = sum(line.startswith("  ok") for line in lines)
        print(f"== result (lanes {' '.join(','.join(n) for _, n in lanes)}, total {self.minutes()}m)")
        print("Checks by scenario:")
        print(self.checks.read_text(), end="")
        self.report(f"local jobs{self.jobs} " + ",".join(",".join(n) for _, n in lanes), f"{passed}/{len(lines)}")
        print(f"These checks only report. Read the step outputs, records and findings too, with the questions "
              f"in {PKG}/tests/e2e.md and each scenario's file.")
        print(f"Run folder: {self.work} (lane-N/ for each lane's step outputs and clone log; checks.txt, "
              f"incidents.txt, trace.jsonl, trace-summary.txt here)   History: {self.history}")


# The checks. Each gets the run and the scenario's name, runs in the clone on main
# right after the scenario, and returns whether it holds.

def capability_count():
    return len([p for p in Path("specs").glob("[0-9]*") if p.is_dir()])


def check_main_unmoved(r, s):
    moved = r.work / "main-moved"
    return not (moved.exists() and any(line.startswith(s + ".") for line in moved.read_text().splitlines()))


def check_no_leftovers(r, s):
    return not list(r.work.glob(f"{s}.*.leftovers"))


def check_permission_rules(r, s):
    settings = Path(".claude/settings.json")
    rules = settings.read_text() if settings.exists() else ""
    if r.remote == "github":
        return "gh pr create" in rules and "gh pr merge" in rules
    return "git commit" in rules and "Bash(gh " not in rules  # no pull requests and no tracker


def check_permissions_declined(r, s):
    """The user said no to the rules: /bootstrap wrote none, and still set up the rest."""
    settings = Path(".claude/settings.json")
    return Path("specs/constitution.md").exists() and not (
        settings.exists() and re.search(r'"(allow|deny)"', settings.read_text()))


def check_new_capability_folder(r, s):
    return capability_count() > r.before(s, "capabilities")


def check_plan_committed(r, s):
    """/spec committed a plan, and its message has the Spec review line."""
    commits = r.plan_commits(s)
    return bool(commits) and all(
        re.search(r"^Spec review: *\d", m, re.M)
        for m in (git("log", "-1", "--format=%B", h) for h in commits))


def check_no_plan(r, s):
    return not r.plan_commits(s) and not r.record_commits(s)


def check_spec_changed(r, s):
    """The scenario changed a spec on main, plan or no plan."""
    return bool(r.merged(s, "--format=%H", "--", "specs/*/*.md", ":!specs/plans"))


FINDINGS = "specs/findings.md"


def check_nothing_changed(r, s):
    """The steps the scenario lists under `changes nothing` changed no file, on any branch, but the findings."""
    s_ = scenarios.load()[s]
    steps = [step for i, step in enumerate(scenarios.steps(s_), 1) if i in s_["changes nothing"]]
    left = [r.changed(s, step) for step in steps]
    return bool(steps) and all(files is not None and set(files) <= {FINDINGS} for files in left)


def check_one_review(r, s):
    """Each change made in one step had one review, by the acceptance-reviewer; a merge of the default
    branch, which follows /sync, had one or more. A step that changed nothing may go without."""
    s_, logs_of = scenarios.load()[s], {step.split(".", 1)[1]: Path(p).stem for step, p in r.steps_of(s)}
    events, ran = logs.read(r.trace), 0
    for step, request in zip(scenarios.steps(s_), s_["requests"]):
        files = r.changed(s, step)
        if files is None:
            continue  # skipped: no branch for it
        ran += 1
        agents = [e.get("agent") for e in events if e.get("event") == "review" and e.get("session") == logs_of.get(step)
                  and e.get("verdict")]  # one started in the background reports twice, first without a verdict
        n = agents.count("acceptance-reviewer")
        right = n >= 1 if "{unmerged}" in request else n == 1 if set(files) - {FINDINGS} else n <= 1
        if not right or "spec-reviewer" in agents:
            return False
    return ran > 0


def check_finding_settled(r, s):
    """A line one change added to specs/findings.md was deleted by a later change of the scenario."""
    merges = r.merged(s, "--first-parent", "--reverse", "--format=%H").split()
    lines = [{line for line in git("show", f"{h}:{FINDINGS}").splitlines() if line.startswith("- ")}
             for h in [r.before(s, "head"), *merges]]
    added = [(i, line) for i in range(1, len(lines)) for line in lines[i] - lines[i - 1]]
    return any(line not in later and line not in lines[-1] for i, line in added for later in lines[i + 1:])


def check_spec_sections(r, s):
    return all(re.search(r"^## User journey", t, re.M) and re.search(r"^### AC\d", t, re.M)
               and not re.search(r"^## Implementation", t, re.M)
               for t in (f.read_text() for f in Path("specs").glob("[0-9]*/spec.md")))


def check_plan_removed(r, s):
    """Every plan the scenario committed was removed by a build record that reached main."""
    if list(Path("specs/plans").glob("*.md")):
        return False
    messages = r.merged(s, "--format=%B")
    return all(re.search(rf"^Plan: removed {re.escape(p)}$", messages, re.M)
               for p in re.findall(r"^Plan: (specs/plans/\S+\.md)$", messages, re.M))


def check_build_record(r, s):
    """Every build record has the review result and the Process line: the shared
    record /retro reads on any machine."""
    commits = r.record_commits(s)
    return bool(commits) and all(
        re.search(r"^Review: ", m, re.M) and re.search(r"^Process: *\d", m, re.M)
        for m in (git("log", "-1", "--format=%B", h) for h in commits))


GIT_WRITES = ("git add", "git rm", "git mv", "git commit", "git push")


def check_git_writes_clean(r, s):
    """No git add, rm, mv, commit or push failed in the scenario's sessions: each one a
    skill runs goes through the first time (issue #94: git rm refused the plan)."""
    sessions = {Path(p).stem for _, p in r.steps_of(s)}
    return not any(e.get("event") == "command.failed" and e.get("session") in sessions
                   and e.get("command") in GIT_WRITES for e in logs.read(r.trace))


def check_all_merged(r, s):
    """Nothing is left open: on GitHub, a pull request step() couldn't merge; locally, a
    branch whose plan /build never removed."""
    if r.remote == "github":
        return sh("gh", "pr", "list", "-R", r.repo, "--state", "open", "--json", "number", "--jq", "length") == "0"
    return not r.unmerged()


def check_plan_amended(r, s):
    """/spec amended the plan /build stopped on, on its own branch: two plan commits for
    one plan, one record, and one branch merged."""
    plans = {re.search(r"^Plan: (specs/plans/\S+)", git("log", "-1", "--format=%B", h), re.M).group(1)
             for h in r.plan_commits(s)}
    return (len(r.plan_commits(s)) >= 2 and len(plans) == 1 and len(r.record_commits(s)) == 1
            and len(r.merged(s, "--merges", "--first-parent", "--format=%H").split()) == 1)


def check_one_plan(r, s):
    """The scenario committed exactly one plan: the second change started nothing."""
    return len(r.plan_commits(s)) == 1


def reviewed(r, s, agent):
    """A scenario's sessions have a review event from the given reviewer in the trace."""
    sessions = {Path(p).stem for _, p in r.steps_of(s)}
    return any(e.get("event") == "review" and e.get("agent") == agent and e.get("session") in sessions
               for e in logs.read(r.trace))


def retro_commits(r, s):
    return r.merged(s, "--format=%H", "--grep=^Retro [0-9][0-9][0-9]: ").split()


def short_retro(h):
    """/retro wrote the short form, without the retro-reviewer."""
    return re.search(r"^Short retro: ", git("log", "-1", "--format=%B", h), re.M) is not None


def check_reviewers_ran(r, s):
    """The spec-reviewer and acceptance-reviewer, and the retro-reviewer unless every retro is short."""
    retros = retro_commits(r, s)
    needed = ["spec-reviewer", "acceptance-reviewer"]
    if not (retros and all(short_retro(h) for h in retros)):
        needed.append("retro-reviewer")
    return all(reviewed(r, s, a) for a in needed)


def clean_change(retro):
    """The records of the change this retro looks back on show nothing to learn from: no
    BLOCKER in either review. A line added to specs/findings.md is written down already."""
    record = git("log", "-1", "--format=%B", "--grep=^Plan: removed specs/plans/", retro)
    plan = re.search(r"^Plan: removed (specs/plans/\S+\.md)$", record, re.M)
    if not plan:
        return False
    specs = git("log", "--format=%B%x1e", f"--grep=^Plan: {re.escape(plan.group(1))}$", retro).split("\x1e")
    specs = [m for m in specs if m.strip()]
    return bool(specs) and all(
        re.search(r"^(Spec review|Review): .*BLOCKERs: none\b", m, re.M) for m in [*specs, record])


def check_retro_length(r, s):
    """Each retro is short when its change was clean, and full otherwise. A full one of a
    clean change is right when the user had something to add."""
    retros = retro_commits(r, s)
    said = lambda h: re.search(r'^Painful: (?!"?not answered)\S', git("log", "-1", "--format=%B", h), re.M)
    return bool(retros) and all(clean_change(h) if short_retro(h) else bool(said(h)) or not clean_change(h)
                                for h in retros)


def check_retro_committed(r, s):
    """The retro reached main as the message of a Retro commit, with its Lessons; it changes
    no file but the findings and the constitution."""
    retros = retro_commits(r, s)
    return bool(retros) and all(
        set(git("show", "--format=", "--name-only", h).split()) <= {"specs/findings.md", "specs/constitution.md"}
        and re.search(r"^Lessons:", git("log", "-1", "--format=%B", h), re.M) for h in retros)


def check_component_shared(r, s):
    used_by = []
    for f in Path("specs/components").glob("*.md"):
        m = re.search(r"^## Used by\n(.*?)(?=^## |\Z)", f.read_text(), re.M | re.S)
        used_by.append(m.group(1) if m else "")
    return bool(used_by) and "001" in "".join(used_by) and "002" in "".join(used_by)


def check_component_shared_by_all(r, s):
    """One component has every capability under Used by, itself or through components that use it:
    two changes that each needed the shared part left one component, not one each."""
    capabilities = {p.name for p in Path("specs").glob("[0-9]*") if p.is_dir()}
    used_by = {f.stem: m.group(1) for f in Path("specs/components").glob("*.md")
               if (m := re.search(r"^## Used by\n(.*?)(?=^## |\Z)", f.read_text(), re.M | re.S))}

    def users(component):
        found, todo = set(), [component]
        while todo:
            text = used_by.get(todo.pop(), "")
            parts = set(re.findall(r"components/([\w-]+)\.md", text)) - found
            found |= parts | {c for c in capabilities if c in text}
            todo += parts
        return found
    return bool(capabilities) and any(capabilities <= users(c) for c in used_by)


def check_sync_record(r, s):
    """/sync merged the default branch into the branch: a merge commit with its record."""
    records = [m for m in r.merged(s, "--merges", "--format=%B%x1e", "--grep=^Sync [0-9][0-9][0-9]: ").split("\x1e")
               if m.strip()]
    return bool(records) and all(re.search(rf"^{line}:", m, re.M) for m in records
                                 for line in ("Combined", "Asked", "Left open", "Tests", "Review"))


def check_numbers_unique(r, s):
    """No two capability folders share a number: git merges two such folders without a conflict."""
    numbers = [p.name.split("-")[0] for p in Path("specs").glob("[0-9]*") if p.is_dir()]
    return len(numbers) == len(set(numbers))


def check_specs_valid(r, s):
    """check_specs.py finds no error in the specs on main, after every merge."""
    return ok(sys.executable, str(CHECK_SPECS))


def check_no_new_capability(r, s):
    """Every request changed a capability that was there: no capability folder was added."""
    return capability_count() == r.before(s, "capabilities")


def check_issues_closed(r, s):
    """Each issue the scenario filed is closed by a `Closes #N` line in a commit it merged,
    and the tracker shows it closed: a build record, or a one-step change when /spec #N had nothing to build."""
    numbers = r.issues(s)
    messages = r.merged(s, "--format=%B")
    return bool(numbers) and all(
        re.search(rf"^Closes #{n}\b", messages, re.M)
        and sh("gh", "issue", "view", n, "-R", r.repo, "--json", "state", "--jq", ".state") == "CLOSED"
        for n in numbers)


def check_glossary(r, s):
    glossary = Path("specs/glossary.md")
    return glossary.exists() and len(re.findall(r"^\| [^<-]", glossary.read_text(), re.M)) > 2


def glossary_entries(text):
    """{term: definition} of a glossary, without the marks of what nobody confirmed."""
    rows = [[c.strip() for c in line.split("|")] for line in text.splitlines() if re.match(r"\| [^<-]", line)]
    return {row[1]: re.sub(r"\s*\*\*Assumed[^*]*\*\*", "", row[3]) for row in rows if len(row) > 3 and row[1] != "Term"}


def check_glossary_kept(r, s):
    """Every glossary entry from before the scenario is there with the same definition, on main
    and on each branch not merged yet."""
    git("fetch", "-q", "--prune", "origin")
    before = glossary_entries(git("show", f"{r.before(s, 'head')}:specs/glossary.md"))
    refs = ["HEAD", *git("for-each-ref", "--no-merged=HEAD", "--format=%(refname)", "refs/heads", "refs/remotes").split()]
    return bool(before) and all(
        before.items() <= glossary_entries(git("show", f"{ref}:specs/glossary.md")).items() for ref in refs)


def check_choice_marked(r, s):
    """The scenario left main a decision marked as one nobody confirmed, new or changed."""
    added = git("diff", r.before(s, "head"), "HEAD", "--", "specs/*/*.md")
    return re.search(r"^\+- \*\*D\d+\b.*\*\*Assumed", added, re.M) is not None


def check_request_met(r, s):
    """The code on main does what this scenario's request asks for in words, and still what the earlier ones did."""
    names = e2e_probe.lineage(s, scenarios.load())
    out = subprocess.run([sys.executable, "-B", str(HERE / "e2e_probe.py"), ",".join(names)], capture_output=True, text=True,
                         timeout=60)
    if out.returncode:
        r.say(f"   request-met: the code can't be probed: {out.stderr.strip()[-200:]}")
        return False
    rows = json.loads(out.stdout)
    for scenario, probe, passed, detail in rows:
        if not passed:
            r.say(f"   request-met: {probe} ({scenario}): {detail}")
    return bool(rows) and all(passed for _, _, passed, _ in rows)


def check_tests_pass(r, s):
    return ok(sys.executable, "-m", "unittest", "-q")


def parse(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--github", action="store_true")
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--jobs", type=int)
    ap.add_argument("workdir", nargs="?")
    a = ap.parse_args(argv)
    a.repo = os.environ.get("E2E_REPO", "gpburdell56/pdlc-e2e-test")
    a.remote = "github" if a.github else os.environ.get("E2E_REMOTE", "local")
    if a.remote not in ("github", "local"):
        ap.error(f"E2E_REMOTE is github or local, not '{a.remote}'")
    if a.reset and a.remote == "local":
        ap.error("--reset is for the GitHub run (--github): a local run starts from a fresh copy")
    a.jobs = a.jobs or (2 if a.remote == "local" else 1)
    if a.jobs > 1 and a.remote != "local":
        ap.error("--jobs is for local runs: the lanes can't share one GitHub repo")
    if "e2e" not in a.repo:
        ap.error(f"refusing: E2E_REPO '{a.repo}' doesn't look like a test repo (name must contain 'e2e')")
    return a


def main(argv):
    a = parse(argv)
    names = os.environ.get("SCENARIOS", "").replace(",", " ").split()
    try:
        a.order = scenarios.order(names=names, remote=a.remote)
    except ValueError as e:
        print(f"scenarios.py: {e}", file=sys.stderr)
        return 2
    found = scenarios.problems(scenarios.DIR, Path(__file__).read_text(), (HERE / "e2e.md").read_text())
    if found:
        print("\n".join(found) + "\nfix the scenarios above first")
        return 2
    needs = ["claude", "apm"] + (["gh"] if a.remote == "github" else [])
    if not all(shutil.which(c) for c in needs):
        print(f"needs {', '.join(needs)} on PATH")
        return 2
    r = Run(a)
    if a.jobs > 1:
        r.lanes()
        return 0
    if a.remote == "github" and a.reset:
        r.wipe_github()
    r.main()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
