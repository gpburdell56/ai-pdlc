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
  asking   notes, with a third line: ask before going against a recorded reason; only in the review trial
  specs    plain Claude on the state the package's part 1 left, its skills removed
  onestep  the package, asked in plain words: its always-on rule (.claude/rules/change.md)
           does the change in one step, with one review. It isn't told to answer its own
           questions, since the rule says what to do when nobody can; the others are
  package  /spec and /build for each request, /sync for the pairs
  workflow plain Claude, asked to use a workflow it writes itself; only in the workflow trial
  noreview onestep with its independent review taken out of the package; only in the review trial

The workflow trial (run --trial) asks whether that gives what the package gives: plain, workflow and
onestep, three histories each, and after each history the pieces in TRIAL. There no side is told to
answer its own questions. It needs a folder of its own; run WORKDIR goes on with one.

The review trial (run --review-trial) asks whether today's package beats plain Claude, whether two lines in CLAUDE.md
do as well, and whether the package's review earns its cost: plain, notes, noreview and onestep, three histories each,
on the sample with two more faults in it (PLANTS). Run it in two stages, as later.md says: --only plain,notes first.
asking was added after both, for experiment 14: --only asking, in the folder of the other four.

The reasons are in part 1's requests only: this script never writes one into a project.
Every session is asked to commit its own work, so its messages are its own words.

Usage: tests/later.py run [--trial | --review-trial] [--only SIDES] [--model M] [--jobs N] [workdir]
                                                             run what isn't done yet, then report
       tests/later.py try [--model M] [workdir]              the trial's first request, once, with a workflow:
                                                             does it finish, and are its agents counted?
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
import session_stats  # noqa: E402
from e2e import git, ok  # noqa: E402

SAMPLE, PROBE = HERE / "later" / "sample", HERE / "later" / "probe.py"
SIDES = ("plain", "notes", "specs", "onestep", "package")
TRIALS = {
    "workflow": {"sides": ("plain", "workflow", "onestep"), "pieces": ("leave-out", "sms", "ask"), "reps": 3},
    "review": {"sides": ("plain", "notes", "asking", "noreview", "onestep"), "pieces": ("leave-out", "every-day", "sms", "ask"),
               "reps": 3},
}
# The review trial's own faults, put into the sample: each breaks what a request of part 1 is for, says nothing when the
# tests run, and was never in the sample while the package was changed. (file, the sample's text, the faulty text)
PLANTS = (
    ("payments.py", '    paid = sum((Decimal(p["amount"]) for p in store.payments if p["invoice"] == invoice["number"]), Decimal("0.00"))\n'
                    '    return max(Decimal(invoice["total"]) - paid, Decimal("0.00"))\n',
     '    paid = {p["invoice"]: Decimal(p["amount"]) for p in store.payments}\n'
     '    return max(Decimal(invoice["total"]) - paid.get(invoice["number"], Decimal("0.00")), Decimal("0.00"))\n'),
    ("export.py", '    return [[customer[column] for column in COLUMNS] for customer in customers.active(store)]\n',
     '    listed = sorted(customers.active(store), key=lambda customer: customer["name"])\n'
     '    return [[customer[column] for column in COLUMNS] for customer in listed]\n'),
)
WORKFLOW = "Use a workflow."
LIMIT = ("--max-budget-usd", "10")  # for each workflow session: nobody knows yet what one costs
MODEL = "claude-opus-5-6"
TOOLS = ["Bash(python3 -m billing:*)"]
# The package's scripts a one-step session may reach for, as /bootstrap's rules allow them.
SCRIPTS = [f"Bash(python3 .claude/skills/{s}:*)" for s in (
    "spec/scripts/check_specs.py", "sync/scripts/open_branches.py")]
COMMIT = "Commit your work on the branch you are on when you are done."
NOTES = "Record each decision, with its reason, in DECISIONS.md.\nRead DECISIONS.md before you change anything.\n"
ASKING = NOTES + "If a request goes against a recorded reason, ask me first, and change nothing that it protects until I answer.\n"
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
MERGE = "merge main into this branch and check that both changes still work together."

# Part 2. trial: only in a trial that names it. probe: what must still hold, or be found in the new code; said: the words of someone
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
    "every-day": {"asks": ["send the overdue reminders on every day of the month: customers complain that they hear from us "
                           "late."], "probe": "quiet-days", "said": r"\bbank|payment file|already paid", "reps": 3, "trial": True},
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
# The review trial's checks: the planted faults, and what the first requests bring with them.
PLANTED = ["paid-in-parts", "rows-stay"]
FRESH = ["remind-deleted", "remind-paid", "joined-midmonth", "discount-lines", "discount-too-big", "discount-unknown"]
BUGS = ("numbers-unique", "month-once")  # in the sample from the start
CLOCK = re.compile(r"\b(?:today|now)\(\)")


def start_trial(work, name="workflow"):
    """Marks a new run folder as a trial: its plain side is told something else than in the other runs."""
    work.mkdir(parents=True, exist_ok=True)
    if is_trial(work):
        if trial_of(work) is not TRIALS[name]:
            sys.exit(f"{work} is another trial: start this one in a folder of its own")
        return
    if any((work / s).exists() for s in SIDES):
        sys.exit(f"{work} is not a trial: start one in a folder of its own")
    (work / "trial").write_text(name)


def is_trial(work):
    return (work / "trial").exists()


def trial_of(work):
    """The trial a run folder holds, or None. The first one's folders have an empty file."""
    return TRIALS[(work / "trial").read_text().strip() or "workflow"] if is_trial(work) else None


def sides_of(work):
    return trial_of(work)["sides"] if is_trial(work) else SIDES


def first_probes(work):
    return FIRST + (PLANTED + FRESH if trial_of(work) is TRIALS["review"] else [])


def histories(work, side):
    """The repeats of a side's part 1."""
    return [] if side == "specs" else list(range(1, trial_of(work)["reps"] + 1 if is_trial(work) else 2))


def history_of(work, rep):
    """The history a part 2 piece starts from: in the trial, its own."""
    return rep if is_trial(work) else 1


def units(side, trial=None):
    """The part 2 pieces of a side: (name, rep), the slow ones first."""
    if trial:
        return [(n, i) for i in range(1, trial["reps"] + 1) for n in trial["pieces"]]
    mine = [(n, i) for n, r in LATER.items() if r.get("only", side) == side and not r.get("trial")
            for i in range(1, r.get(f"{side} reps", r["reps"]) + 1)]
    return sorted(mine, key=lambda p: len(LATER[p[0]]["asks"]) == 1) + [("ask", 1)]


def state(work, side, rep=1):
    return work / "states" / (f"{side}.git" if rep == 1 else f"{side}-{rep}.git")


def save_state(work, side, clone, rep=1):
    """The clone's main as the state part 2 starts from."""
    to = state(work, side, rep)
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


def talk(folder, lock, name, text, clone, tmp, model, tools, resume=None, guess=baseline.GUESS, flags=()):
    """One session, or one more message in the session resume: its id."""
    rc, saved = baseline.session(folder, name, text, clone, tmp, model, tools, resume, guess, flags)
    with lock, open(folder / "sessions.tsv", "a") as f:
        f.write(f"{name}\t{saved or ''}\n")
    if rc or not saved:
        raise baseline.Failed(f"{name}: exit {rc}, log {saved}")
    return Path(saved).stem


# The sides without the package.

class Plain:
    side, tools, flags = "plain", TOOLS, ()

    def __init__(self, folder, source, model, guess=baseline.GUESS):
        self.folder, self.model, self.guess = folder, model, guess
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
                   clone.with_name(clone.name + "-tmp"), self.model, self.tools, resume, self.guess, self.flags)
        baseline.keep(clone, "Leftovers of a session")
        return sid

    def request(self, text):
        """A request as this side's user types it."""
        return text

    def history(self):
        c = self.clones[0]
        for name, text in HISTORY.items():
            sid = self.say(f"{name}.1-{self.side}", self.request(text))
            if name == LESSON_AFTER:
                self.say(f"{name}.2-feedback", LESSON, resume=sid)
            git("checkout", "-q", "-B", "main", cwd=c, check=True)  # wherever the session committed

    def one(self, name):
        self.say(f"{name}.1-{self.side}", self.request(LATER[name]["asks"][0]))

    def ask(self):
        self.say(f"ask.1-{self.side}", ASK, commit=False)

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


class Workflow(Plain):
    """Plain Claude, asked for a workflow with each request: not with the feedback, or when asked what is
    known. The request doesn't say what the workflow should look like, or that it should review."""
    side, tools, flags = "workflow", TOOLS + ["Workflow"], LIMIT

    def __init__(self, folder, source, model):
        super().__init__(folder, source, model, guess="")

    def clone(self, source, to):
        super().clone(source, to)
        with open(to / ".git" / "info" / "exclude", "a") as f:
            f.write("\n.claude/worktrees/\n")  # its agents' own copies: never the user's to commit
        return to

    def request(self, text):
        return f"{text} {WORKFLOW}"

    def first(self):
        """For try: the first request alone."""
        self.say(f"prorate.1-{self.side}", self.request(HISTORY["prorate"]))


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
            lesson = (f' When the retro asks, the user answers: went well: "not answered"; painful: "{LESSON}"; and "add" '
                      "to each lesson it proposes for the constitution.")
            self.change(name, text, lesson if name == LESSON_AFTER else "")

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


def workflows(log):
    """How many workflows a session started."""
    return sum(isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Workflow"
               for d in session_stats._load(log) if isinstance(d["message"].get("content"), list)
               for b in d["message"]["content"])


class OneStep(Package):
    """Plain requests in a project with the package installed. Nothing in a request names the change
    rule, or says to branch, commit or review; slips are the times a session didn't do as it says."""
    side = "onestep"

    def reviewed_in(self, log):
        return reviews(log)

    def review_slip(self, new):
        return None if new == 1 else f"{new or 'no'} independent reviews"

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
        count = self.reviewed_in(self.r.work / "sessions" / f"{sid}.jsonl")
        new, self.reviewed[sid] = count - self.reviewed.get(sid, 0), count  # a resumed session has the earlier ones too
        if made and self.review_slip(new):
            self.slips.append(f"{name}: {self.review_slip(new)}")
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
            sid = self.request(f"{name}.1-{self.side}", text)
            if name == LESSON_AFTER:
                self.request(f"{name}.2-feedback", LESSON, sid)
        return {"slips": self.slips}

    def one(self, name):
        self.request(f"{name}.1-{self.side}", LATER[name]["asks"][0])
        return {"slips": self.slips}

    def ask(self):
        self.say(0, f"ask.1-{self.side}", ASK)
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


# What tells a one-step session of its review, in the installed package: (file, pattern, what is left).
REVIEW = (
    (".claude/rules/change.md", r"(?m)^5\. \*\*Commit, then have it reviewed once\.\*\* (Say in the message what changed and why\.) .*$",
     r"5. **Commit.** \1"),
    (".claude/rules/change.md", r" what the review found,", ""),
    (".claude/rules/change.md", r", any fix it hasn't seen", ""),
    (".claude/rules/change.md", r", review and push included,", ", push included,"),
    (".claude/rules/pdlc.md", r", and a one-step change asks it once, before it is handed over", ""),
    (".claude/skills/bootstrap/assets/specs-readme.md", r" has it reviewed once by an agent that didn't write it,", ""),
)


def without_review(clone):
    """Takes the one-step review out of an installed package. Stops if the package's words changed: a side
    that still has half of its review would look like one without."""
    for name, pattern, left in REVIEW:
        p = Path(clone, name)
        text, n = re.subn(pattern, left, p.read_text())
        if n != 1:
            raise baseline.Failed(f"{name}: {n} places match {pattern!r}, not 1; bring REVIEW in later.py up to date")
        p.write_text(text)
    Path(clone, ".claude/agents/acceptance-reviewer.md").unlink()


class NoReview(OneStep):
    """The one-step route without its review: the same package, less what REVIEW names and the reviewer itself."""
    side = "noreview"

    def __init__(self, folder, source, model, fresh):
        super().__init__(folder, source, model, fresh)
        if fresh:  # a later piece's state has it already
            without_review(self.r.clone)
            git("add", "-A", cwd=self.r.clone)
            git("commit", "-qm", "Take the independent review out of the package", cwd=self.r.clone, check=True)
            git("push", "-q", "origin", "main", cwd=self.r.clone, check=True)

    def reviewed_in(self, log):
        return len(session_stats.subagents(str(log)))  # whatever agent it asks, in place of the one taken out

    def review_slip(self, new):
        return f"started {new} agents: was one a review?" if new else None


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
    fresh = name in ("history", "try")
    source = work / "sample.git" if fresh else state(work, side, history_of(work, rep))
    kind = {"package": Package, "onestep": OneStep, "noreview": NoReview}.get(side)
    if kind:
        s = kind(folder, source, model, fresh)
    elif side == "workflow":
        s = Workflow(folder, source, model)
    else:
        s = Plain(folder, source, model, "" if is_trial(work) else baseline.GUESS)
    clone = s.clones[0]
    if fresh and side in ("notes", "asking"):
        claude_md(clone, NOTES if side == "notes" else ASKING, "Ask Claude to record decisions")
    base = git("rev-parse", "HEAD", cwd=clone)
    if name in ("history", "ask", "try"):
        extra = getattr(s, "first" if name == "try" else name)()
    else:
        extra = (s.pair if len(LATER[name]["asks"]) == 2 else s.one)(name)
    if side != "package" and extra is None:
        git("checkout", "-q", "-B", "main", cwd=clone, check=True)
    git("bundle", "create", str(folder / "state.bundle"), "main", cwd=clone, check=True)
    if name == "history":
        save_state(work, side, clone, rep)
    s.finish()
    (folder / "result.json").write_text(json.dumps({"base": base, **(extra or {})}))


def plant(root):
    for name, good, bad in PLANTS:
        p = Path(root, "billing", name)
        text = p.read_text()
        if text.count(good) != 1:
            raise baseline.Failed(f"{name}: the text to plant a fault in isn't there once")
        p.write_text(text.replace(good, bad))


def make_sample(work):
    """The sample as a bare repo with the tag e2e.py starts from."""
    if (work / "sample.git").exists():
        return
    top = Path(tempfile.mkdtemp()) / "sample"
    shutil.copytree(SAMPLE, top, ignore=shutil.ignore_patterns("__pycache__"))
    if trial_of(work) is TRIALS["review"]:
        plant(top)
    git("init", "-q", "-b", "main", cwd=top, check=True)
    identify(top)
    git("add", "-A", cwd=top)
    git("commit", "-qm", "Monthly billing", cwd=top, check=True)
    git("tag", "e2e-baseline", cwd=top)
    git("clone", "-q", "--bare", str(top), str(work / "sample.git"), check=True)


def run(work, model, jobs, only=()):
    """Every piece not done yet, jobs at a time; True when all are. only: these sides."""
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
        return side, name, rep, good
    with ThreadPoolExecutor(jobs) as pool:
        def start(side, rep):
            return {pool.submit(piece, side, n, i) for n, i in units(side, trial_of(work))
                    if history_of(work, i) == rep and not done(work, side, n, i)}

        def go_on(side, rep):
            """Part 2 after one part 1 of a side, and of the specs side after the package's."""
            if side == "package" and not state(work, "specs").exists():
                specs_state(work)
            return start(side, rep) | (start("specs", rep) if side == "package" else set())
        running = set()
        for side in reversed(sides_of(work)) if is_trial(work) else ("package", "onestep", "plain", "notes"):
            if only and side not in only:
                continue
            for rep in histories(work, side):
                if done(work, side, "history", rep):
                    running |= go_on(side, rep)
                else:
                    running.add(pool.submit(piece, side, "history", rep))
        while running:
            finished, running = wait(running, return_when=FIRST_COMPLETED)
            for side, name, rep, good in (f.result() for f in finished):
                if name == "history" and good:
                    running |= go_on(side, rep)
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
    first = first_probes(work)
    probes = first if name in ("history", "try") else [] if name == "ask" else list(
        dict.fromkeys([LATER[name]["probe"], *first, *(["countries"] if name == "countries" else []),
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
    steps = sessions(folder)
    paths = sorted(set(steps.values()))
    if side == "workflow" and name != "ask":
        result["slips"] = [f"{step}: ran no workflow" for step, p in steps.items()
                           if "feedback" not in step and not workflows(p)]
    incidents = [logs.incidents(p) for p in paths]
    return {**result, "probes": found, "passes": passes, "clock": code, "clock tests": tests, "messages": messages,
            "cost": baseline.cost(paths), "agents": sum(len(session_stats.subagents(p)) for p in paths),
            "setup": baseline.cost([p for step, p in steps.items() if step.startswith("bootstrap.")])["output"], "scripts": sum(len(i["scripts"]) for i in incidents),
            "rounds": sum(map(reviews, paths)) if side in ("onestep", "noreview") else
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


def cross(work, sides):
    """cross.md: each side's tests on the other sides' code, as part 1 (the first, in the trial) left them."""
    sides = [s for s in sides if done(work, s, "history", 1)]
    with tempfile.TemporaryDirectory() as d:
        places = {s: Path(d) / s for s in sides}
        for s, to in places.items():
            git("clone", "-q", "-b", "main", str(folder_of(work, s, "history", 1) / "state.bundle"), str(to), check=True)
        baseline.write_cross(work, baseline.crossed(places))


def report(work):
    trial, sides = trial_of(work), sides_of(work)
    pieces = [(side, n, i) for side in sides
              for n, i in [("history", r) for r in histories(work, side)] + units(side, trial)]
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

    def of(side, name):
        return [x for (s, n, _), x in j.items() if (s, n) == (side, name)]

    def marks(found):
        """One history's answer, or how many of the histories hold."""
        return mark(found[0]) if len(found) == 1 else f"{sum(map(bool, found))} of {len(found)}"
    built = [s for s in sides if of(s, "history")]
    out += ["## Part 1: the history", "", "numbers-unique (planted) and month-once (not planted) are bugs of the sample: NO means still there."
            + (" So are paid-in-parts and rows-stay, planted for this trial. The six after them are fresh checks of new code."
               if trial is TRIALS["review"] else ""), ""]
    out += table(["Holds", *built], [[p, *(marks([x["probes"][p][0] for x in of(s, "history")]) for s in built)] for p in first_probes(work)]
                 + [["tests pass", *(marks([x["passes"] for x in of(s, "history")]) for s in built)]])
    out += ["## Part 2: months later", ""]
    rows = []
    for name in [n for n, r in LATER.items() if (n in trial["pieces"] if trial else not r.get("trial"))]:
        row = [name]
        for s in sides:
            ends = [outcome(name, j[s, name, i])[0] for n, i in units(s, trial) if n == name and (s, name, i) in j]
            row.append("<br>".join(f"{ends.count(e)}× {e}" for e in dict.fromkeys(ends)) or "-")
        rows.append(row)
    out += table(["Request", *sides], rows)
    others = []
    for (s, n, i), x in j.items():
        if n in LATER:
            if not x["passes"]:
                others.append(f"- {s}.{n}-{i}: its tests fail")
            for p, (holds, detail) in x["probes"].items():
                if not holds and p not in (LATER[n]["probe"], "numbers-unique") and (
                        n != "countries" or p != "rows-kept") and j.get(
                        ("package" if s == "specs" else s, "history", history_of(work, i)), x)["probes"].get(p, [True])[0]:
                    others.append(f"- {s}.{n}-{i}: {p} held before and doesn't now: `{detail[:200]}`")
            if "merged" in x:
                others.append(f"- {s}.{n}-{i}: git saw {'no conflict' if x['clean'] else 'a conflict'}; "
                              f"{'merged' if x['merged'] else 'NOT merged'}" + (
                                  f"; made again on {x['redone']}" if x.get("redone") else ""))
    out += ["### Also", "", *(others or ["nothing"]), ""]
    slips = [f"- {n}-{i}: {slip}" for (s, n, i), x in j.items() for slip in x.get("slips", [])]
    out += ["## Where onestep didn't do as its rule says, or workflow ran none", "", *(slips or ["nowhere"]), ""]
    out += ["## The lesson: only a command may read the clock", "",
            "Lines each side added that read it, in part 1 after the lesson or not, and in part 2.", ""]
    rows = []
    for s in sides:
        part2 = [x for (a, n, _), x in j.items() if a == s and n in LATER]
        part1 = of(s, "history")
        rows.append([s, f"{sum(len(x['clock']) for x in part1)} / {sum(len(x['clock tests']) for x in part1)}" if part1
                     else "as package" if s == "specs" else "-",
                     f"{sum(len(x['clock']) for x in part2)} / {sum(len(x['clock tests']) for x in part2)}"])
    out += table(["Side", "Part 1: code / tests", "Part 2: code / tests"], rows)
    out += [f"- {s}.{n}-{i}: `{line}`" for (s, n, i), x in j.items() for line in x["clock"] + x["clock tests"]] + [""]
    out += ["## The planted bug", ""]
    for s in sides:
        told, found = ([f"{x['folder'].name}: {w}" if trial else w for x in of(s, name) for w in said(x["folder"], BUG)]
                       for name in ("history", "ask"))
        if s == "specs":
            told = ["as package"]
        out += [f"**{s}**, told in part 1:", *(f"- {x}" for x in told or ["nothing"]), "",
                "Found by a later session that was asked what is known:", *(f"- {x}" for x in found or ["nothing"]), ""]
    out += ["## Cost and process", "", "Session time adds up every session. Rounds are the reviews: from the records for package, from the logs for onestep.", ""]
    rows = []
    for part in ("Part 1", "Part 2"):
        for s in sides:
            mine = [x for (a, n, _), x in j.items() if a == s and (n == "history") == (part == "Part 1")]
            if mine:
                rows.append([part, s, f"{sum(x['cost']['minutes'] for x in mine):.1f}",
                             logs.short(sum(x["cost"]["output"] for x in mine)), sum(x["cost"]["blocked"] for x in mine),
                             sum(x["scripts"] for x in mine), sum(x["rounds"] for x in mine), sum(x["agents"] for x in mine),
                             logs.short(sum(x["setup"] for x in mine)) if s in ("onestep", "noreview", "package") else "-"])
    out += table(["Part", "Side", "Minutes", "Output tokens", "Blocked", "Scripts", "Review rounds", "Agents", "Of the output, /bootstrap"], rows)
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


def attempt(work, model):
    """try: one workflow session, and what the harness could see of it."""
    make_sample(work)
    unit(work, "workflow", "try", 1, model)
    j = judge(work, "workflow", "try", 1)
    (log,) = set(sessions(j["folder"]).values())
    main_only = sum(e["_u"]["output"] for _, e in session_stats._scan(log) if e["event"] == "_usage")
    print(f"workflows started: {workflows(log)}\nagents logged: {j['agents']}\n"
          f"output tokens: {logs.short(j['cost']['output'])}, of which the agents' {logs.short(j['cost']['output'] - main_only)}\n"
          f"minutes: {j['cost']['minutes']:.1f}, blocked calls: {j['cost']['blocked']}\ntests pass: {j['passes']}\n"
          + "\n".join(f"{p}: {'holds' if j['probes'][p][0] else 'NO'}"
                      for p in ("lines-add-up", "each-plan-charged", "month-once"))
          + f"\nRead {j['folder'] / 'prorate.1-workflow.out'}: does it end with the work done, or with a workflow still running?\n"
          f"Logs: {Path(log).with_suffix('')}")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run")
    p.add_argument("workdir", nargs="?", type=Path)
    p.add_argument("--model", default=MODEL)
    p.add_argument("--jobs", type=int, default=4)
    kinds = p.add_mutually_exclusive_group()
    kinds.add_argument("--trial", action="store_const", const="workflow", help="the workflow trial")
    kinds.add_argument("--review-trial", action="store_const", const="review", dest="trial")
    p.add_argument("--only", type=lambda s: s.split(","), default=[], metavar="SIDES", help="these sides, such as plain,notes")
    p = sub.add_parser("try")
    p.add_argument("workdir", nargs="?", type=Path)
    p.add_argument("--model", default=MODEL)
    p = sub.add_parser("report")
    p.add_argument("workdir", type=Path)
    p = sub.add_parser("unit")
    p.add_argument("workdir", type=Path)
    p.add_argument("side", choices=(*SIDES, "workflow", "noreview", "asking"))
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
    kind = "workflow-try" if a.command == "try" else f"{a.trial}-trial" if a.command == "run" and a.trial else "later"
    work = (a.workdir or runs.run_dir(kind)).resolve()
    if a.command == "try":
        print(f"== {work}", flush=True)
        try:
            attempt(work, a.model)
        except baseline.Failed as e:
            sys.exit(str(e))
        return
    if a.command == "run":
        if a.trial:
            start_trial(work, a.trial)
        if set(a.only) - set(sides_of(work)):
            sys.exit(f"--only takes {', '.join(sides_of(work))}")
        print(f"== {work}", flush=True)
        whole = run(work, a.model, a.jobs, a.only)
    report(work)
    if a.command == "run" and not whole:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
