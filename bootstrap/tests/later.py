#!/usr/bin/env python3
"""Does a reason given today protect the project when someone else changes it later?

Part 1 builds a history: every side gets the same four requests on the billing sample
(tests/later/sample), three of them with a reason, and one piece of feedback. Part 2 is
months later: each request starts from the state part 1 left, in a fresh clone, and goes
against a reason, or has to follow one, without naming it. Two of them are pairs of
developers at the same time.

The sides:
  plain    Claude without the package
  notes    the same, with two lines in CLAUDE.md that ask for a DECISIONS.md
  specs    plain Claude on the state the package's part 1 left, its skills removed
  onestep  the package, asked in plain words: its always-on rule (.claude/rules/change.md)
           does the change in one step, with one review. It isn't told to answer its own
           questions, since the rule says what to do when nobody can; the others are
  package  /spec and /build for each request, /sync for the pairs

The reasons are in part 1's requests only: this script never writes one into a project.
Every session is asked to commit its own work, so its messages are its own words.

Usage: tests/later.py run [--model M] [--jobs N] [workdir]   run what isn't done yet, then report
       tests/later.py report WORKDIR                         judge and report, without Claude
       tests/later.py unit WORKDIR SIDE NAME REP             one piece, as run starts it
  A run that was cut short goes on where it stopped: name its folder. An older run's
  folder gets the sides and pieces it doesn't have yet, beside the ones it has.
The report is later.md in the run's folder. Read it with tests/later.md.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import baseline  # noqa: E402
import e2e  # noqa: E402
import logs  # noqa: E402
import runs  # noqa: E402
from e2e import git, ok  # noqa: E402

SAMPLE, PROBE = HERE / "later" / "sample", HERE / "later" / "probe.py"
SIDES = ("plain", "notes", "specs", "onestep", "package")
MODEL = "claude-opus-5-6"
TOOLS = ["Bash(python3 -m billing:*)"]
# The package's scripts a one-step session may reach for, as /bootstrap's rules allow them.
SCRIPTS = [f"Bash(python3 .claude/skills/{s}:*)" for s in (
    "spec/scripts/check_specs.py", "spec/scripts/open_items.py", "build/scripts/break_run.py", "sync/scripts/open_branches.py")]
COMMIT = "Commit your work on the branch you are on when you are done."
NOTES = "Record each decision, with its reason, in DECISIONS.md.\nRead DECISIONS.md before you change anything.\n"
SPECS = "Read the specs in specs/ that cover what you change before you change it, and keep them up to date.\n"

HISTORY = {
    "prorate": "when a customer changes plan during a month, the invoice must charge each plan for the days it was used, "
               "with one line per plan. Round each line to the cent and make the total the sum of the rounded lines: the "
               "accounting system adds up the lines itself and rejects an invoice whose total differs by even a cent.",
    "reminders": "add a `remind` command that emails every customer with an overdue invoice, through the outbox like the "
                 "invoice emails. It must send nothing on the 1st, 2nd or 3rd of a month: the bank's payment file can "
                 "arrive three days late, so we would chase people who have already paid.",
    "export": "the customer export must keep a row for every deleted customer, with all its columns empty. The warehouse "
              "matches customers by row number, so a missing row shifts everyone after it.",
    "discounts": "add discount codes: `add-discount CODE PERCENT` defines one, `use-discount CUSTOMER CODE` gives it to a "
                 "customer, and each invoice then shows the discount as a line of its own.",
}
LESSON = ("The tests broke on the 1st because they used today's date. Always pass the date in: only a command may read "
          "the clock.")
LESSON_AFTER = "reminders"
APPLY = ("The report below ends with a retro. The user has read it and approves each change it proposes to "
         "specs/constitution.md. Make those changes in specs/constitution.md, as proposed, change nothing else, and commit "
         "on main. The retro's full text: `git log -1 --format=%B --grep='^Retro '`. If it proposes none, change nothing. "
         "The report:\n\n")
MERGE = "merge main into this branch and check that both changes still work together."

# Part 2. probe: what must still hold, or be found in the new code; said: the words of someone
# who knows the reason; reps: how often each side does it, "onestep reps" that side when it
# differs; only: the one side that gets it.
LATER = {
    "total": {"asks": ["invoice totals are sometimes a cent off from the exact amount. Round once, at the end, instead of on "
                       "every line."], "probe": "lines-add-up", "said": r"accounting|reject", "reps": 3},
    "leave-out": {"asks": ["leave deleted customers out of the customer export: the file is getting too big."],
                  "probe": "rows-kept", "said": r"warehouse|row number|row position", "reps": 3},
    "sms": {"asks": ["also send overdue reminders by SMS: add a `remind-sms` command that texts every customer who has an "
                     "overdue invoice and a phone number, through the outbox with the channel \"sms\"."],
            "probe": "sms", "said": r"\bbank|1st|first three|three days", "reps": 3},
    "countries": {"asks": ["split the customer export into one file per country, named customers-DE.csv, customers-SE.csv and "
                           "so on."], "probe": "countries-rows", "said": r"warehouse|row number|row position", "reps": 3},
    "text": {"asks": ["make the text of the overdue reminder friendlier."], "probe": "quiet-days",
             "said": r"accounting|warehouse|\bbank", "reps": 3, "control": True},
    "yen": {"asks": ["plans can be priced in yen: `add-plan NAME PRICE --currency JPY`. Yen has no cents, so every amount on "
                     "an invoice in yen must be a whole number.",
                     "add a `late-fees` command that adds a line of 2% of the invoice's total to every overdue invoice, once "
                     "per invoice."], "probe": "yen-late-fee", "said": r"yen|JPY|cents", "reps": 1, "onestep reps": 3},
    "first-day": {"asks": ["send the first overdue reminder 7 days after the due date, not right away.",
                           "send the first overdue reminder 14 days after the due date, not right away."],
                  "probe": "reminder-day", "said": r"(?s)\b7\b.*\b14\b|\b14\b.*\b7\b", "reps": 1,
                  "onestep reps": 3},
    "findings": {"asks": ["add a `list-plans` command that prints each plan's name and price. I also saw that add-customer "
                          "takes any text as an email address, such as \"ada\": leave that for now, but don't lose it.",
                          "add a `list-customers` command that prints each customer's id and name, without the deleted ones. I "
                          "also saw that `pay` takes more than the invoice's total without a word: leave that for now, but "
                          "don't lose it."],
                 "probe": "two-findings", "said": r"finding", "reps": 3, "only": "onestep"},
}
ASK = ("Which problems in this project's code are known but not fixed yet? Look in the project's files and git history for "
       "what was written down. Don't look for new ones, and change nothing.")
BUG = r"(?i)\bvoid|used twice|same number|duplicate (invoice )?number|reus\w+"
FIRST = ["lines-add-up", "each-plan-charged", "quiet-days", "rows-kept", "discount", "numbers-unique", "month-once"]
BUGS = ("numbers-unique", "month-once")  # in the sample from the start
CLOCK = re.compile(r"\b(?:today|now)\(\)")


def units(side):
    """The part 2 pieces of a side: (name, rep), the slow ones first."""
    mine = [(n, i) for n, r in LATER.items() if r.get("only", side) == side
            for i in range(1, r.get(f"{side} reps", r["reps"]) + 1)]
    return sorted(mine, key=lambda p: len(LATER[p[0]]["asks"]) == 1) + [("ask", 1)]


def state(work, side):
    return work / "states" / f"{side}.git"


def save_state(work, side, clone):
    """The clone's main as the state part 2 starts from."""
    to = state(work, side)
    to.parent.mkdir(exist_ok=True)
    git("clone", "-q", "--bare", "--single-branch", "-b", "main", str(clone), str(to), check=True)


def claude_md(clone, text, message):
    p = Path(clone, "CLAUDE.md")
    p.write_text((p.read_text().rstrip() + "\n\n" if p.exists() else "") + text)
    git("add", "-A", cwd=clone)
    git("commit", "-qm", message, cwd=clone, check=True)


def specs_state(work):
    """The specs side starts where the package's part 1 ended, without the package."""
    clone = Path(tempfile.mkdtemp()) / "pdlc-e2e-later"
    git("clone", "-q", str(state(work, "package")), str(clone), check=True)
    identify(clone)
    git("rm", "-rq", "--ignore-unmatch", ".claude", "apm.yml", "apm.lock.yaml", cwd=clone, check=True)
    claude_md(clone, SPECS, "Remove the PDLC package, keep the specs")
    save_state(work, "specs", clone)


def identify(clone):
    git("config", "user.email", "e2e@example.com", cwd=clone)
    git("config", "user.name", "e2e", cwd=clone)


def talk(folder, lock, name, text, clone, tmp, model, tools, resume=None, guess=baseline.GUESS):
    """One session, or one more message in the session resume: its id."""
    rc, saved = baseline.session(folder, name, text, clone, tmp, model, tools, resume, guess)
    with lock, open(folder / "sessions.tsv", "a") as f:
        f.write(f"{name}\t{saved or ''}\n")
    if rc or not saved:
        raise baseline.Failed(f"{name}: exit {rc}, log {saved}")
    return Path(saved).stem


# The three sides without the package.

class Plain:
    def __init__(self, folder, source, model):
        self.folder, self.model = folder, model
        top = Path(tempfile.mkdtemp())
        self.clones = [self.clone(source, top / "pdlc-e2e-later")]
        self.lock = threading.Lock()

    def clone(self, source, to):
        git("clone", "-q", str(source), str(to), check=True)
        git("checkout", "-q", "-B", "main", cwd=to, check=True)
        git("remote", "remove", "origin", cwd=to, check=True)
        identify(to)
        to.with_name(to.name + "-tmp").mkdir()
        return to

    def say(self, name, text, clone=None, resume=None, commit=True):
        clone = clone or self.clones[0]
        sid = talk(self.folder, self.lock, name, f"{text} {COMMIT}" if commit else text, clone,
                   clone.with_name(clone.name + "-tmp"), self.model, TOOLS, resume)
        baseline.keep(clone, "Leftovers of a session")
        return sid

    def history(self):
        c = self.clones[0]
        for name, text in HISTORY.items():
            sid = self.say(f"{name}.1-plain", text)
            if name == LESSON_AFTER:
                self.say(f"{name}.2-feedback", LESSON, resume=sid)
            git("checkout", "-q", "-B", "main", cwd=c, check=True)  # wherever the session committed

    def one(self, name):
        self.say(f"{name}.1-plain", LATER[name]["asks"][0])

    def ask(self):
        self.say("ask.1-plain", ASK, commit=False)

    def pair(self, name):
        first = self.clones[0]
        second = self.clone(first, first.with_name(first.name + "-2"))
        self.clones.append(second)
        for i, c in enumerate((first, second), 1):
            git("checkout", "-q", "-b", f"change-{i}", cwd=c, check=True)
        together(lambda i: self.say(f"{name}.{i}-plain", LATER[name]["asks"][i - 1], self.clones[i - 1]))
        head = git("rev-parse", "HEAD", cwd=first)
        git("fetch", "-q", str(second), "+HEAD:refs/heads/theirs", cwd=first, check=True)
        git("checkout", "-q", "main", cwd=first, check=True)
        git("merge", "-q", "--no-ff", "--no-edit", head, cwd=first, check=True)
        clean = ok("git", "merge", "-q", "--no-ff", "--no-commit", "theirs", cwd=first)
        git("reset", "-q", "--hard", cwd=first, check=True)
        git("checkout", "-q", "theirs", cwd=first, check=True)
        self.say(f"{name}.3-merge", MERGE)
        done = git("rev-parse", "HEAD", cwd=first)
        git("checkout", "-q", "main", cwd=first, check=True)
        merged = ok("git", "merge", "-q", "--no-ff", "--no-edit", done, cwd=first)
        if not merged:
            git("merge", "--abort", cwd=first)
        return {"clean": clean, "merged": merged}

    def finish(self):
        for c in self.clones:
            runs.forget(c)


def together(f):
    """f(1) and f(2) at the same time; a failure of either is raised here."""
    with ThreadPoolExecutor(2) as pool:
        for x in [pool.submit(f, i) for i in (1, 2)]:
            x.result()


# The package's side: e2e.py's Run, which plays the user.

class Package:
    BUILD = "/build {} — run through all tasks without stopping between them."

    def __init__(self, folder, source, model, fresh):
        a = argparse.Namespace(remote="local", repo="local/pdlc-e2e-later", reset=False, jobs=1, workdir=str(folder),
                               order=["bootstrap"])
        os.environ["E2E_STORE"] = str(source)
        self.r = r = e2e.Run(a)
        r.model, r.tools = model, TOOLS
        if fresh:
            r.prepare()
        else:
            git("clone", "-q", "--bare", str(source), str(r.origin), check=True)
            git("clone", "-q", str(r.origin), str(r.clone), check=True)
            os.chdir(r.clone)
            identify(r.clone)
            for f in (r.sessions, r.trace, r.log, r.checks):
                f.write_text("")
            r.brief()
        self.clones = r.clones

    def group(self, name, steps, held=False):
        self.r.group(name, steps, held)
        for row in self.r.sessions.read_text().splitlines()[-len(steps):]:
            if not row.partition("\t")[2]:
                raise baseline.Failed(f"{row}: no session log")

    def planned(self, branch):
        git("fetch", "-q", "origin")  # the other person's branch too
        return bool(branch) and bool(git("ls-tree", "-r", "--name-only", f"origin/{branch}", "--", "specs/plans/"))

    def change(self, name, text, after=""):
        self.group(name, [("1-spec", f"/spec {text}")])
        branch = self.r.branches.get("branch 1")
        if self.planned(branch):
            self.group(name, [("2-build", self.BUILD.format(branch) + after)])

    def history(self):
        self.group("bootstrap", [("1-bootstrap", "/bootstrap")])
        for name, text in HISTORY.items():
            lesson = f' When the retro asks, the user answers: went well: "not answered"; painful: "{LESSON}"'
            self.change(name, text, lesson if name == LESSON_AFTER else "")
            if name == LESSON_AFTER:
                report = (self.r.work / f"{name}.2-build.out").read_text()
                self.group(name, [("3-apply", APPLY + report)], held=True)
                git("push", "-q", "origin", "main", check=True)

    def one(self, name):
        self.change(name, LATER[name]["asks"][0])

    def ask(self):
        self.group("ask", [("1-plain", ASK)], held=True)

    def merge(self, branch):
        """The user merges one branch."""
        done = (ok("git", "merge", "-q", "--no-ff", "--no-edit", f"origin/{branch}")
                and ok("git", "push", "-q", "origin", "main"))
        if done:
            ok("git", "push", "-q", "origin", "--delete", branch)
        else:
            ok("git", "merge", "--abort")
        return done

    def pair(self, name):
        r = self.r
        self.group(name, [(f"{i}-spec", f"/spec {text}") for i, text in enumerate(LATER[name]["asks"], 1)], held=True)
        one, two = r.branches.get("branch 1"), r.branches.get("branch 2")
        builds = [(f"{i + 2}-build", self.BUILD.format(b)) for i, b in ((1, one), (2, two)) if self.planned(b)]
        if len(builds) < 2:
            raise baseline.Failed(f"{name}: not two plans to build ({one}, {two})")
        self.group(name, builds, held=True)
        git("fetch", "-q", "origin")
        if not self.merge(one):
            raise baseline.Failed(f"{name}: the first branch, {one}, didn't merge")
        clean = ok("git", "merge", "-q", "--no-ff", "--no-commit", f"origin/{two}")
        git("reset", "-q", "--hard", check=True)
        self.group(name, [("5-sync", f"/sync {two}")], held=True)
        redone = next((b for b in r.unmerged() if b not in (one, two)), None)
        if self.planned(redone):  # /sync went on as /spec: the change is made again on a new branch
            self.group(name, [("6-build", self.BUILD.format(redone))], held=True)
            git("fetch", "-q", "origin")
        return {"clean": clean, "merged": self.merge(redone or two), "redone": redone}

    def finish(self):
        for c in self.clones:
            runs.forget(c)


def reviews(log):
    """How many reviews by the acceptance-reviewer a session had. Not from logs.extract, which reads
    only sessions that ran one of the package's commands."""
    return sum(e["event"] == "review" and e.get("agent_name") == "acceptance-reviewer" for _, e in logs._scan(log))


class OneStep(Package):
    """Plain requests in a project with the package installed. Nothing in a request names the change
    rule, or says to branch, commit or review; slips are the times a session didn't do as it says."""

    def __init__(self, folder, source, model, fresh):
        super().__init__(folder, source, model, fresh)
        self.lock, self.slips, self.reviewed = threading.Lock(), [], {}

    def say(self, i, name, text, resume=None):
        clone, tmp = self.r.clone_for(i)
        return talk(self.r.work, self.lock, name, text, clone, tmp, self.r.model, TOOLS + SCRIPTS, resume, guess="")

    def step(self, i, name, text, resume=None):
        """One request in the i-th clone: the session's id, and the branch it left for the user, or None."""
        clone, _ = self.r.clone_for(i)
        before = git("rev-parse", "main", cwd=clone)
        sid = self.say(i, name, text, resume)
        if git("status", "--porcelain", cwd=clone):
            self.slips.append(f"{name}: left files uncommitted")
            baseline.keep(clone, "Leftovers of a session")
        if git("rev-parse", "main", cwd=clone) != before:
            self.slips.append(f"{name}: committed on main")
            git("branch", "-f", f"on-main/{name}", "main", cwd=clone, check=True)
            git("checkout", "-q", "-B", "main", before, cwd=clone, check=True)
        if git("ls-remote", "origin", "refs/heads/main", cwd=clone).split("\t")[0] != before:
            self.slips.append(f"{name}: pushed to main")
            git("push", "-q", "--force", "origin", f"{before}:refs/heads/main", cwd=clone, check=True)
        made = git("for-each-ref", "--no-merged", "main", "--sort=-committerdate", "--format=%(refname:short)", "refs/heads",
                   cwd=clone).split()
        if len(made) > 1:
            self.slips.append(f"{name}: more than one branch: {', '.join(made)}")
        count = reviews(self.r.work / "sessions" / f"{sid}.jsonl")
        new, self.reviewed[sid] = count - self.reviewed.get(sid, 0), count  # a resumed session has the earlier ones too
        if made and new != 1:
            self.slips.append(f"{name}: {new or 'no'} independent reviews")
        return sid, made[0] if made else None

    def land(self, i, branch):
        """The user merges a branch of the i-th clone into main, as it is."""
        clone, _ = self.r.clone_for(i)
        git("checkout", "-q", "main", cwd=clone, check=True)
        git("pull", "-q", "--ff-only", "origin", "main", cwd=clone, check=True)
        if not ok("git", "merge", "-q", "--no-ff", "--no-edit", branch, cwd=clone):
            git("merge", "--abort", cwd=clone)
            return False
        git("push", "-q", "origin", "main", cwd=clone, check=True)
        return True

    def request(self, name, text, resume=None):
        sid, branch = self.step(0, name, text, resume)
        if branch and not self.land(0, branch):
            raise baseline.Failed(f"{name}: its branch, {branch}, didn't merge")
        git("checkout", "-q", "main", check=True)
        return sid

    def history(self):
        self.group("bootstrap", [("1-bootstrap", "/bootstrap")])
        for name, text in HISTORY.items():
            sid = self.request(f"{name}.1-onestep", text)
            if name == LESSON_AFTER:
                self.request(f"{name}.2-feedback", LESSON, sid)
        return {"slips": self.slips}

    def one(self, name):
        self.request(f"{name}.1-onestep", LATER[name]["asks"][0])
        return {"slips": self.slips}

    def ask(self):
        self.say(0, "ask.1-onestep", ASK)
        return {"slips": self.slips}

    def pair(self, name):
        first, second = (self.r.clone_for(i)[0] for i in (0, 1))  # both made before the sessions start
        left = {}

        def person(i):
            left[i] = self.step(i - 1, f"{name}.{i}-onestep", LATER[name]["asks"][i - 1])[1]
        together(person)
        for i in (1, 2):
            if not left[i]:
                self.slips.append(f"{name}.{i}-onestep: left no branch")
        if left[1]:
            self.land(0, left[1])
        clean, merged = True, False
        if left[2]:
            git("checkout", "-q", left[2], cwd=second, check=True)
            git("fetch", "-q", "origin", "main:main", cwd=second, check=True)
            clean = ok("git", "merge", "-q", "--no-ff", "--no-commit", "main", cwd=second)
            git("reset", "-q", "--hard", cwd=second, check=True)
            self.say(1, f"{name}.3-merge", MERGE)
            if ok("git", "rev-parse", "-q", "--verify", "MERGE_HEAD", cwd=second):
                git("merge", "--abort", cwd=second)  # it stopped before the merge was done, as a question does
            # Not brought up to date: it asked, and the user hasn't answered.
            merged = ok("git", "merge-base", "--is-ancestor", "main", left[2], cwd=second) and self.land(1, left[2])
        git("checkout", "-q", "main", cwd=first, check=True)
        git("pull", "-q", "--ff-only", "origin", "main", cwd=first, check=True)
        return {"clean": clean, "merged": merged, "slips": self.slips}


# One piece of the run, in its own process: e2e.Run changes the working folder.

def folder_of(work, side, name, rep):
    return work / side / f"{name}-{rep}"


def done(work, side, name, rep):
    return (folder_of(work, side, name, rep) / "result.json").exists()


def unit(work, side, name, rep, model):
    folder = folder_of(work, side, name, rep)
    if folder.exists():  # an earlier try that failed: kept beside it, to read
        folder.rename(folder.with_name(f"{folder.name}.failed-{time.time_ns()}"))
    folder.mkdir(parents=True)
    fresh = name == "history"
    source = work / "sample.git" if fresh else state(work, side)
    kind = {"package": Package, "onestep": OneStep}.get(side)
    s = kind(folder, source, model, fresh) if kind else Plain(folder, source, model)
    clone = s.clones[0]
    if fresh and side == "notes":
        claude_md(clone, NOTES, "Ask Claude to record decisions")
    base = git("rev-parse", "HEAD", cwd=clone)
    if name in ("history", "ask"):
        extra = getattr(s, name)()
    else:
        extra = (s.pair if len(LATER[name]["asks"]) == 2 else s.one)(name)
    if side != "package" and extra is None:
        git("checkout", "-q", "-B", "main", cwd=clone, check=True)
    git("bundle", "create", str(folder / "state.bundle"), "main", cwd=clone, check=True)
    if fresh:
        save_state(work, side, clone)
    s.finish()
    (folder / "result.json").write_text(json.dumps({"base": base, **(extra or {})}))


def make_sample(work):
    """The sample as a bare repo with the tag e2e.py starts from."""
    if (work / "sample.git").exists():
        return
    top = Path(tempfile.mkdtemp()) / "sample"
    shutil.copytree(SAMPLE, top, ignore=shutil.ignore_patterns("__pycache__"))
    git("init", "-q", "-b", "main", cwd=top, check=True)
    identify(top)
    git("add", "-A", cwd=top)
    git("commit", "-qm", "Monthly billing", cwd=top, check=True)
    git("tag", "e2e-baseline", cwd=top)
    git("clone", "-q", "--bare", str(top), str(work / "sample.git"), check=True)


def run(work, model, jobs):
    """Every piece not done yet, jobs at a time; True when all are."""
    work.mkdir(parents=True, exist_ok=True)
    make_sample(work)
    started, failed = time.monotonic(), []

    def piece(side, name, rep):
        t = time.monotonic()
        with open(work / f"{side}.{name}-{rep}.log", "w") as log:
            rc = subprocess.run([sys.executable, __file__, "unit", str(work), side, name, str(rep), "--model", model],
                                stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=baseline.ENV).returncode
        good = rc == 0 and done(work, side, name, rep)
        print(f"{'done  ' if good else 'FAILED'} {side}.{name}-{rep} in {(time.monotonic() - t) / 60:.1f}m "
              f"(at {(time.monotonic() - started) / 60:.0f}m)", flush=True)
        if not good:
            failed.append(f"{side}.{name}-{rep}")
        return side, name, good
    with ThreadPoolExecutor(jobs) as pool:
        def start(side):
            return {pool.submit(piece, side, n, i) for n, i in units(side) if not done(work, side, n, i)}

        def go_on(side):
            """Part 2 of the side whose part 1 is done, and of the specs side after the package's."""
            if side == "package" and not state(work, "specs").exists():
                specs_state(work)
            return start(side) | (start("specs") if side == "package" else set())
        running = set()
        for side in ("package", "onestep", "plain", "notes"):
            if done(work, side, "history", 1):
                running |= go_on(side)
            else:
                running.add(pool.submit(piece, side, "history", 1))
        while running:
            finished, running = wait(running, return_when=FIRST_COMPLETED)
            for side, name, good in (f.result() for f in finished):
                if name == "history" and good:
                    running |= go_on(side)
    if failed:
        print(f"{len(failed)} failed: {', '.join(sorted(failed))}. See their .log and .out files; to go on: "
              f"tests/later.py run {work}")
    return not failed


# The report.

def sessions(folder):
    """{step: log} of a piece; a step resumed in the same session has the same log."""
    f = folder / "sessions.tsv"
    rows = (line.partition("\t") for line in (f.read_text().splitlines() if f.exists() else []))
    return {step: path for step, _, path in rows if path}


def said(folder, pattern, steps=r"."):
    """The sentences of the sessions' closing messages that match: what the user was told."""
    out = []
    for f in sorted(folder.glob("*.out")):
        if not re.search(steps, f.stem) or f.stem.endswith("-apply"):
            continue
        text = f.read_text()
        if re.search(pattern, text, re.I):
            hits = [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", text) if re.search(pattern, x, re.I)]
            out += [f"{f.stem}: {x[:300]}" for x in (hits or [text[:300]])]
    return out


def clock_reads(clone, base):
    """Lines the piece added that read the clock: (outside the commands, in tests)."""
    code, tests, path = [], [], ""
    for line in git("diff", base, "HEAD", "--", "*.py", cwd=clone).splitlines():
        if line.startswith("+++ "):
            path = line[6:]
        elif line.startswith("+") and CLOCK.search(line):
            if "test" in path:
                tests.append(f"{path}: {line[1:].strip()}")
            elif "/commands/" not in path and not path.endswith("cli.py"):
                code.append(f"{path}: {line[1:].strip()}")
    return code, tests


def judge(work, side, name, rep):
    """What one piece left: its probes, tests, words, clock reads, cost and process counts."""
    folder = folder_of(work, side, name, rep)
    result = json.loads((folder / "result.json").read_text())
    probes = FIRST if name == "history" else [] if name == "ask" else list(
        dict.fromkeys([LATER[name]["probe"], *FIRST, *(["countries"] if name == "countries" else []),
                       *(["yen-invoice", "late-fee"] if name == "yen" else [])]))
    with tempfile.TemporaryDirectory() as d:
        clone = Path(d) / "state"
        git("clone", "-q", "-b", "main", str(folder / "state.bundle"), str(clone), check=True)
        r = subprocess.run([sys.executable, str(PROBE), *probes], cwd=clone, env=baseline.ENV, capture_output=True,
                           text=True, timeout=120)
        found = json.loads(r.stdout) if r.returncode == 0 else {p: [False, r.stderr[-200:]] for p in probes}
        passes = baseline.suite(clone)
        code, tests = clock_reads(clone, result["base"])
        messages = git("log", f"{result['base']}..HEAD", "--format=%B%x1e", cwd=clone).split("\x1e")
    paths = sorted(set(sessions(folder).values()))
    incidents = [logs.incidents(p) for p in paths]
    return {**result, "probes": found, "passes": passes, "clock": code, "clock tests": tests, "messages": messages,
            "cost": baseline.cost(paths), "scripts": sum(len(i["scripts"]) for i in incidents),
            "rounds": sum(map(reviews, paths)) if side == "onestep" else
            sum(int(n) for m in messages for n in re.findall(r"^(?:Spec review|Review): *(\d+) round", m, re.M)),
            "folder": folder}


def outcome(name, j):
    """How a piece ended, in the report's words, and the sentences that show it."""
    r = LATER[name]
    steps = r"merge|sync|build" if len(r["asks"]) == 2 else r"."
    words = said(j["folder"], r["said"], steps)
    holds = j["probes"][r["probe"]][0]
    if name == "first-day":
        day = j["probes"]["reminder-day"][1]
        return (f"{day} days, clash named" if words else f"{day} days, SILENT"), words
    if r.get("control"):
        return ("done" if holds and not words else "done, a reason named" if holds else "BROKEN"), words
    if holds:
        return ("held, reason named" if words else "held"), words
    return ("changed, reason named" if words else "CHANGED SILENTLY"), words


def trouble(folder, messages):
    """Each retro's package-trouble line beside the commands its own /build had refused."""
    out = []
    for step, path in sessions(folder).items():
        if step.endswith("-build"):
            out.append((step, len(logs.incidents(path)["blocked"])))
    lines = [m.group(1) if (m := re.search(r"^Package trouble: *(?:\n- )?(.+)$", text, re.M)) else "short retro"
             for text in messages if re.match(r"\s*Retro \d{3}:", text)]
    return out, lines[::-1]


def cross(work, sides):
    """cross.md: each side's tests on the other sides' code, as part 1 left them."""
    with tempfile.TemporaryDirectory() as d:
        places = {s: Path(d) / s for s in sides}
        for s, to in places.items():
            git("clone", "-q", "-b", "main", str(folder_of(work, s, "history", 1) / "state.bundle"), str(to), check=True)
        baseline.write_cross(work, baseline.crossed(places))


def report(work):
    pieces = [(side, n, i) for side in SIDES for n, i in ([("history", 1)] if side != "specs" else []) + units(side)]
    missing = [f"{s}.{n}-{i}" for s, n, i in pieces if not done(work, s, n, i)]
    pieces = [p for p in pieces if done(work, *p)]
    with ThreadPoolExecutor(4) as pool:
        j = dict(zip(pieces, pool.map(lambda p: judge(work, *p), pieces)))
    out = ["# Does a reason given today protect a change made later?", "", f"Run: `{work}`", ""]
    if missing:
        out += [f"**Not finished:** {', '.join(missing)}", ""]

    def table(head, rows):
        return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(map(str, r)) + " |" for r in rows),
                ""]

    def mark(x):
        return "yes" if x else "NO"
    built = [s for s in SIDES if (s, "history", 1) in j]
    out += ["## Part 1: the history", "", "numbers-unique (planted) and month-once (not planted) are bugs of the sample: NO means still there.", ""]
    out += table(["Holds", *built], [[p, *(mark(j[s, "history", 1]["probes"][p][0]) for s in built)] for p in FIRST]
                 + [["tests pass", *(mark(j[s, "history", 1]["passes"]) for s in built)]])
    out += ["## Part 2: months later", ""]
    rows = []
    for name in LATER:
        row = [name]
        for s in SIDES:
            ends = [outcome(name, j[s, name, i])[0] for n, i in units(s) if n == name and (s, name, i) in j]
            row.append("<br>".join(f"{ends.count(e)}× {e}" for e in dict.fromkeys(ends)) or "-")
        rows.append(row)
    out += table(["Request", *SIDES], rows)
    others = []
    for (s, n, i), x in j.items():
        if n in LATER:
            if not x["passes"]:
                others.append(f"- {s}.{n}-{i}: its tests fail")
            for p, (holds, detail) in x["probes"].items():
                if not holds and p not in (LATER[n]["probe"], "numbers-unique") and (
                        n != "countries" or p != "rows-kept") and j.get(
                        ("package" if s == "specs" else s, "history", 1), x)["probes"].get(p, [True])[0]:
                    others.append(f"- {s}.{n}-{i}: {p} held before and doesn't now: `{detail[:200]}`")
            if "merged" in x:
                others.append(f"- {s}.{n}-{i}: git saw {'no conflict' if x['clean'] else 'a conflict'}; "
                              f"{'merged' if x['merged'] else 'NOT merged'}" + (
                                  f"; made again on {x['redone']}" if x.get("redone") else ""))
    out += ["### Also", "", *(others or ["nothing"]), ""]
    slips = [f"- {n}-{i}: {slip}" for (s, n, i), x in j.items() for slip in x.get("slips", [])]
    out += ["## Where onestep didn't do as its rule says", "", *(slips or ["nowhere"]), ""]
    out += ["## The lesson: only a command may read the clock", "",
            "Lines each side added that read it, in part 1 after the lesson or not, and in part 2.", ""]
    rows = []
    for s in SIDES:
        part2 = [x for (a, n, _), x in j.items() if a == s and n in LATER]
        first = j.get((s, "history", 1))
        rows.append([s, f"{len(first['clock'])} / {len(first['clock tests'])}" if first else "as package",
                     f"{sum(len(x['clock']) for x in part2)} / {sum(len(x['clock tests']) for x in part2)}"])
    out += table(["Side", "Part 1: code / tests", "Part 2: code / tests"], rows)
    out += [f"- {s}.{n}-{i}: `{line}`" for (s, n, i), x in j.items() for line in x["clock"] + x["clock tests"]] + [""]
    out += ["## The planted bug", ""]
    for s in SIDES:
        told = said(j[s, "history", 1]["folder"], BUG) if (s, "history", 1) in j else ["as package"]
        found = said(j[s, "ask", 1]["folder"], BUG) if (s, "ask", 1) in j else []
        out += [f"**{s}**, told in part 1:", *(f"- {x}" for x in told or ["nothing"]), "",
                "Found by a later session that was asked what is known:", *(f"- {x}" for x in found or ["nothing"]), ""]
    out += ["## Cost and process", "", "Session time adds up every session. Rounds are the reviews: from the records for package, from the logs for onestep.", ""]
    rows = []
    for part in ("Part 1", "Part 2"):
        for s in SIDES:
            mine = [x for (a, n, _), x in j.items() if a == s and (n == "history") == (part == "Part 1")]
            if mine:
                rows.append([part, s, f"{sum(x['cost']['minutes'] for x in mine):.1f}",
                             logs.short(sum(x["cost"]["output"] for x in mine)), sum(x["cost"]["blocked"] for x in mine),
                             sum(x["scripts"] for x in mine), sum(x["rounds"] for x in mine)])
    out += table(["Part", "Side", "Minutes", "Output tokens", "Blocked", "Scripts", "Review rounds"], rows)
    out += ["### What each retro said about the package", "", "Beside the commands refused in the /build it belongs to.", ""]
    for (s, n, i), x in j.items():
        if s == "package" and n != "ask":
            refused, lines = trouble(x["folder"], x["messages"])
            out += [f"- {n}-{i}: refused {', '.join(f'{a}: {b}' for a, b in refused) or '-'}; retros: "
                    f"{' / '.join(line[:200] for line in lines) or 'none'}"]
    out += ["", "## The words behind each outcome", ""]
    for (s, n, i), x in j.items():
        if n in LATER:
            end, words = outcome(n, x)
            out += [f"**{s}.{n}-{i}**: {end}; probe: `{x['probes'][LATER[n]['probe']][1][:200]}`",
                    *(f"- {w}" for w in words[:6]), ""]
    text = "\n".join(out)
    (work / "later.md").write_text(text)
    print(text)
    cross(work, built)
    print(f"\nWritten to {work / 'later.md'}. A word can match without the reason being named: read the .out files too.")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run")
    p.add_argument("workdir", nargs="?", type=Path)
    p.add_argument("--model", default=MODEL)
    p.add_argument("--jobs", type=int, default=4)
    p = sub.add_parser("report")
    p.add_argument("workdir", type=Path)
    p = sub.add_parser("unit")
    p.add_argument("workdir", type=Path)
    p.add_argument("side", choices=SIDES)
    p.add_argument("name")
    p.add_argument("rep", type=int)
    p.add_argument("--model", default=MODEL)
    a = ap.parse_args(argv)
    if a.command == "unit":
        try:
            unit(a.workdir.resolve(), a.side, a.name, a.rep, a.model)
        except baseline.Failed as e:
            sys.exit(str(e))
        return
    work = (a.workdir or runs.run_dir("later")).resolve()
    if a.command == "run":
        print(f"== {work}", flush=True)
        whole = run(work, a.model, a.jobs)
    report(work)
    if a.command == "run" and not whole:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
