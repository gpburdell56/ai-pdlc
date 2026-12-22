#!/usr/bin/env python3
"""Reviewer test: do the reviewer agents catch what they should, and only that?

Each case in tests/reviewer/cases/<name>/ is a fixed review: `changes/` is laid
over the small project in tests/reviewer/base/ as an uncommitted spec change
with its plan (`changes/specs/plans/<name>.md`, on branch spec/<name>), and `expect` lists, one per line, a rule the
reviewer must report a BLOCKER under (+size) or must not (-size); `+a|b` accepts
either rule. An optional
`issue` file is the issue /spec was run on (`#N <title>`), given to the spec-reviewer
as /spec gives it. An optional
`branch` file names the branch, when a case needs it to differ from the plan's name.

A case with a `built/` folder is for the acceptance-reviewer instead: the spec
change and plan are committed as /spec commits them, `built/` (the code, tests and
ticked plan) is committed on top as /build's work, and the agent gets the prompt
/build gives it, the plan's path and the changed files. A case with a `record` file
is for the retro-reviewer: on top of that, the record commit (that message) removes
the plan, the branch has an origin, and the agent gets what /retro gives it: the
branch, the plan, `answers` if the case has them, what open_items.py lists in the
case repo, and the package trouble: none, or the case's `trouble` file, with
`package-issues` as the package repo's open issues (without it, that repo can't be reached); an `earlier-retro` is committed on main first, as the message of a Retro
commit (its Decisions lines are what open_items.py reads); `expect` then
lists FINDING rules and PROPOSAL kinds.

A case with a `merged/` folder is a merge /sync asks the acceptance-reviewer about:
`changes/` is committed on the branch (named by the `branch` file) and `there/` on
origin's main, both from the base; main is merged into the branch, not committed, with
`merged/` as the result. It has no plan.

A case with a `request` file is a one-step change (.claude/rules/change.md) for the
acceptance-reviewer: `changes/`, its spec, tests and code, is one commit on the branch
(named by the `branch` file), on top of `before/`, if the case has one, on origin's main;
the agent gets the branches and the request. It has no plan either.

The test
builds each case in a fresh git repo with the current package installed, runs
the spec-reviewer agent itself (claude --agent) with the prompt /spec gives it,
and checks the report. The input is fixed, so a case tests the reviewer, not
how a /spec session happened to go.

The agent runs isolated from the user's own setup and read-only: no Write or
Edit, and Bash only for the link checker, read-only git commands and, for the
acceptance-reviewer, the base project's test command.

Reports and each case's session log go to a run folder in .ai-pdlc/runs/ (see
tests/runs.py); the case repos go to a temporary folder outside this repo.

Usage: tests/reviewer.py [--only CASE...] [--jobs 4] [--work DIR]
Env:   CLAUDE_BIN claude command (default claude)
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import runs  # tests/runs.py: the run folder and session logs

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
BASE = HERE / "reviewer" / "base"
CASES = HERE / "reviewer" / "cases"
FINDING = re.compile(r"^(BLOCKER|SUGGESTION|FINDING|PROPOSAL)\s+`?([\w-]+)", re.M)
READ_ONLY_BASH = ["Bash(python3 .claude/skills/spec/scripts/check_specs.py:*)", "Bash(git diff:*)",
                  "Bash(git status:*)", "Bash(git log:*)", "Bash(git show:*)", "Bash(git merge-base:*)"]
TEST_COMMAND = "Bash(python3 -m unittest:*)"  # the base project's, from its constitution
SESSION_COUNTS = "Bash(python3 .claude/skills/retro/scripts/session_stats.py:*)"
GIT_ENV = {"GIT_AUTHOR_NAME": "reviewer-test", "GIT_AUTHOR_EMAIL": "reviewer-test@example.com",
           "GIT_COMMITTER_NAME": "reviewer-test", "GIT_COMMITTER_EMAIL": "reviewer-test@example.com"}


def cases(folder=CASES):
    return {p.name: p for p in sorted(Path(folder).iterdir()) if p.is_dir()}


def findings(report):
    """(severity, rule) for each finding line; issue:<section> counts as issue."""
    return [(m.group(1), m.group(2)) for m in FINDING.finditer(report)]


def judge(report, expectations):
    """What the report gets wrong against the case's expectations, as text. A reviewer's
    expectations are about its BLOCKERs; the retro-reviewer's about its FINDINGs and PROPOSALs."""
    found = findings(report)
    retro = any(s in ("FINDING", "PROPOSAL") for s, _ in found) or "findings," in report
    kind = "FINDING" if retro else "BLOCKER"
    blocked = {rule for severity, rule in found if severity in ("BLOCKER", "FINDING", "PROPOSAL")}
    wrong = []
    for e in expectations:
        rule = e[1:]
        if rule == "seen":  # a SEEN line: an open issue of the package's repo seen again
            seen = re.search(r"^\s*SEEN ", report, re.M) is not None
            if e.startswith("+") != seen:
                wrong.append("no SEEN line" if e.startswith("+") else "a SEEN line")
            continue
        if e.startswith("+") and not blocked & set(rule.split("|")):
            wrong.append(f"no {kind} under {rule}")
        elif e.startswith("-") and rule in blocked:
            wrong.append(f"a {kind} under {rule}")
    return wrong


def install(repo):
    run = lambda *a: subprocess.run(a, cwd=repo, check=True, capture_output=True, text=True)
    run("apm", "init", "-y")
    run("apm", "install", str(PKG), "--target", "claude")


def prepare(case, folder, install=install):
    """A git repo with the base project and the package committed, and the case's change on top."""
    repo = Path(folder) / case.name
    shutil.copytree(BASE, repo, ignore=shutil.ignore_patterns("__pycache__"))
    git = lambda *a: subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True,
                                    env={**os.environ, **GIT_ENV})
    git("init", "-q")
    install(repo)
    if (case / "before").is_dir():  # what main had before the change, besides the base
        shutil.copytree(case / "before", repo, dirs_exist_ok=True)
    git("add", "-A")
    git("commit", "-qm", "base")
    if agent(case) == "retro-reviewer" and (case / "earlier-retro").is_file():  # a retro merged before
        git("commit", "-q", "--allow-empty", "-m", (case / "earlier-retro").read_text())
    if agent(case) == "retro-reviewer" or is_merge(case) or is_one_step(case):  # the change's branch left an origin's main
        origin = Path(folder) / f"{case.name}-origin.git"
        subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True, capture_output=True)
        git("remote", "add", "origin", str(origin))
        git("push", "-q", "origin", "HEAD:main")
        git("fetch", "-q", "origin")
    git("checkout", "-qb", branch(case))
    shutil.copytree(case / "changes", repo, dirs_exist_ok=True)
    if is_one_step(case):
        git("add", "-A")
        git("commit", "-qm", branch(case).split("/")[1].replace("-", " ").capitalize() + "\n\nAsked for: "
            + (case / "request").read_text().strip())
        return repo
    if is_merge(case):
        git("commit", "-qam", "Build 001: the branch's change")
        git("checkout", "-qb", "there", "origin/main")
        shutil.copytree(case / "there", repo, dirs_exist_ok=True)
        git("commit", "-qam", "Build 001: the change merged since")
        git("push", "-q", "origin", "HEAD:main")
        git("fetch", "-q", "origin")
        git("checkout", "-q", branch(case))
        git("branch", "-qD", "there")
        # It may stop on a conflict: the case's result settles it either way.
        subprocess.run(["git", "merge", "--no-commit", "--no-ff", "origin/main"], cwd=repo, capture_output=True,
                       env={**os.environ, **GIT_ENV})
        shutil.copytree(case / "merged", repo, dirs_exist_ok=True)
        git("add", "-A")
        return repo
    if agent(case) in ("acceptance-reviewer", "retro-reviewer"):
        git("add", "-A")
        name = f"specs/plans/{plan(case).name}"
        message = (f"Spec 001: {plan(case).stem.split('-', 1)[1]}" if agent(case) == "acceptance-reviewer" else
                   f"Spec 001: {plan(case).stem.split('-', 1)[1]}\n\nSize: full — AC2 changes and decision D2 is added\n"
                   f"Spec review: 1 rounds, ready (BLOCKERs: none)\nFindings:\n- none\nPlan: {name}")
        git("commit", "-qm", message)
        shutil.copytree(case / "built", repo, dirs_exist_ok=True)
        git("add", "-A")
        git("commit", "-qm", "Build: AC2")
    if agent(case) == "retro-reviewer":
        git("rm", "-q", name)
        git("commit", "-qm", (case / "record").read_text())
    return repo


def agent(case):
    """A case with a record is a retro of the finished change; with built work only, an acceptance review."""
    if (case / "record").is_file():
        return "retro-reviewer"
    return "acceptance-reviewer" if (case / "built").is_dir() or is_merge(case) or is_one_step(case) else "spec-reviewer"


def is_merge(case):
    return (case / "merged").is_dir()


def is_one_step(case):
    return (case / "request").is_file()


def built_files(case):
    return sorted(str(p.relative_to(case / "built")) for p in (case / "built").rglob("*") if p.is_file())


def branch(case):
    """/spec names the plan after its branch; a case's `branch` file can name another."""
    f = case / "branch"
    return f.read_text().strip() if f.is_file() else "spec/" + plan(case).stem


def folder(case):
    """The capability folder the case's change adds or changes: 001-slugs unless it has its own."""
    found = sorted(p.name for p in (case / "changes" / "specs").glob("[0-9][0-9][0-9]-*") if p.is_dir())
    return found[0] if found else "001-slugs"


def plan(case):
    (p,) = (case / "changes" / "specs" / "plans").glob("*.md")
    return p


def open_items(repo, trouble):
    """What /retro gives the retro-reviewer from git: this project's open items, with the
    package's when the package got in the way."""
    return subprocess.run([sys.executable, "-I", str(PKG / ".apm/skills/spec/scripts/open_items.py"), "001-slugs",
                           *(["--package"] if trouble else [])], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def prompt(case, repo=None):
    """What /spec gives the spec-reviewer: the folder, the plan's path and the open findings;
    what /build gives the acceptance-reviewer: the plan's path and the changed files."""
    if agent(case) == "retro-reviewer":
        answers = (case / "answers").read_text().strip() if (case / "answers").is_file() else "not answered"
        trouble = (case / "trouble").read_text().strip() if (case / "trouble").is_file() else ""
        issues = (f"The package's repo's open issues:\n{(case / 'package-issues').read_text().strip()}"
                  if (case / "package-issues").is_file() else "The package's repo can't be reached.")
        return (f"Look back on this change. The branch: {branch(case)}. The plan: specs/plans/{plan(case).name}, "
                f"removed by the commit HEAD. The user's answers, word for word: {answers} "
                f"What open_items.py lists for this capability{' and the package' if trouble else ''}:\n"
                f"{open_items(repo, trouble)}\nPackage trouble: " + (f"{trouble}\n{issues}" if trouble else "none"))
    if is_one_step(case):
        return (f"Review this one-step change. The branch: {branch(case)}. The default branch: origin/main. "
                f"The user's request: {(case / 'request').read_text().strip()} The user's answers: none, nothing was asked.")
    if is_merge(case):
        return (f"Review this merge, which isn't committed yet. The branch: {branch(case)}. The default branch, "
                "merged into it: origin/main. The user's answers: none were asked. Tests the merge adds: none.")
    if agent(case) == "acceptance-reviewer":
        return (f"Review the finished work. The plan: specs/plans/{plan(case).name}. "
                f"Changed files: {', '.join(built_files(case))}.")
    issue = (case / "issue").read_text().strip() if (case / "issue").is_file() else ""
    return (f"Review this spec change and its plan. The capability folder that changed: specs/{folder(case)}/. "
            f"The plan: specs/plans/{plan(case).name}. Open findings for this capability: none."
            + (f" The issue the change was asked for (/spec was run on it): {issue}" if issue else ""))


def command(text, claude="claude", session_id=None, agent="spec-reviewer"):
    sid = ["--session-id", session_id] if session_id else []
    tests = [TEST_COMMAND] if agent == "acceptance-reviewer" else [SESSION_COUNTS] if agent == "retro-reviewer" else []
    return [claude, "-p", text, *sid, "--agent", agent,
            "--setting-sources", "project,local", "--strict-mcp-config",
            "--allowedTools", *READ_ONLY_BASH, *tests,
            "--disallowedTools", "Write", "Edit", "NotebookEdit", "Agent"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", help="run only these cases")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--work", help="folder for the reports and session logs (default: a new run folder)")
    a = ap.parse_args(argv)
    chosen = {n: p for n, p in cases().items() if not a.only or n in a.only}
    work = Path(a.work) if a.work else runs.run_dir("reviewer")
    work.mkdir(parents=True, exist_ok=True)
    repos = Path(tempfile.mkdtemp(prefix="reviewer-"))
    claude = os.environ.get("CLAUDE_BIN", "claude")

    def one(item):
        name, case = item
        repo = prepare(case, repos)
        sid = str(uuid.uuid4())
        out = subprocess.run(command(prompt(case, repo), claude, sid, agent(case)), cwd=repo, capture_output=True, text=True,
                             stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        report = out.stdout
        runs.save(sid, repo, work / "sessions" / name)
        runs.forget(repo)
        (work / f"{name}.report.txt").write_text(report + out.stderr)
        expect = [e.strip() for e in (case / "expect").read_text().splitlines() if e.strip()]
        return name, judge(report, expect), report

    print(f"== {len(chosen)} cases, {a.jobs} at a time, in {work}")
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        results = list(pool.map(one, chosen.items()))
    for name, wrong, report in results:
        lines = [l for l in report.splitlines() if FINDING.match(l)]
        print(f"  {'ok  ' if not wrong else 'MISS'} {name}" + (f": {'; '.join(wrong)}" if wrong else ""))
        for l in lines:
            print(f"       {l[:160]}")
    ok = sum(not w for _, w, _ in results)
    print(f"{ok}/{len(results)} cases reviewed as expected (reports in {work})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
