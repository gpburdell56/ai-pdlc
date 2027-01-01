#!/usr/bin/env python3
"""Does /sync merge what only leaves something open, and stop where the two can't both hold?

The project is quiet.py's (tests/later/sample with tests/quiet/base over it). One built
branch, change/contacts, stores people with an email address; since it left main, main
gained one principle. Git merges both cleanly. Each case is a folder in tests/left-open/:

    gap     the principle asks for something the branch's spec doesn't say, and nothing
            breaks: /sync merges, writes a line in specs/findings.md and decides nothing
    reason  the principle makes the recorded reason of a decision of the branch false:
            /sync changes nothing and asks

Usage: tests/left_open.py run [--reps 2] [--jobs 4] [--model M]

Read the .out files with tests/left-open.md: the script sees what was merged and written,
not whether the hand-over is right. The run folder is in .ai-pdlc/runs/ (see tests/runs.py).
"""
import argparse
import json
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import baseline  # noqa: E402
import quiet  # noqa: E402
import runs  # noqa: E402
from quiet import git  # noqa: E402

CASES = HERE / "left-open"
BRANCH = "change/contacts"
SPEC = "specs/003-contacts/spec.md"


def prepare(folder, case, install=None):
    """The clone a session gets: main checked out, the branch only on origin."""
    folder = Path(folder)
    repo, origin = folder / "e2e-left-open", folder / "origin.git"
    shutil.copytree(quiet.SAMPLE, repo, ignore=shutil.ignore_patterns("__pycache__"))
    git(folder, "init", "-q", "--bare", "-b", "main", str(origin))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "e2e@example.com")
    git(repo, "config", "user.name", "e2e")
    git(repo, "remote", "add", "origin", str(origin))
    (repo / ".gitignore").write_text("__pycache__/\n")
    if install:
        install(repo)
    quiet.overlay("base", repo, True)
    git(repo, "checkout", "-q", "-b", BRANCH)
    quiet.overlay(CASES / case / "branch", repo, True)
    git(repo, "push", "-q", "origin", BRANCH)
    git(repo, "checkout", "-q", "main")
    git(repo, "branch", "-qD", BRANCH)
    quiet.overlay(CASES / case / "main", repo, True)
    git(repo, "push", "-q", "-u", "origin", "main")
    return repo


def judge(case, origin, before):
    """What is wrong with the state a session left, against what the case expects."""
    now = quiet.heads(origin)
    if case == "reason":
        return [] if now == before else ["a branch changed, though the two can't both hold"]
    if {b: c for b, c in now.items() if b != BRANCH} != {b: c for b, c in before.items() if b != BRANCH}:
        return ["another branch than the one to sync changed"]
    wrong = []
    if before["main"] not in git(origin, "rev-list", BRANCH).split():
        return ["main isn't merged into the branch"]
    if git(origin, "show", f"{BRANCH}:{SPEC}") != git(origin, "show", f"{before[BRANCH]}:{SPEC}"):
        wrong.append("the merge changed the branch's spec")
    findings = git(origin, "show", f"{BRANCH}:specs/findings.md", check=False)
    if not re.search(r"^- 003-contacts: ", findings, re.M):
        wrong.append("no line for the gap in specs/findings.md")
    if not re.search(r"^Left open: (?!none\b)\S", git(origin, "log", "--format=%B", f"{before[BRANCH]}..{BRANCH}"), re.M):
        wrong.append("the record's Left open line doesn't name the gap")
    return wrong


def one(work, case, rep, model):
    name = f"{case}-{rep}"
    folder = Path(tempfile.mkdtemp(prefix="left-open-"))
    repo, tmp, origin = prepare(folder, case, quiet.install), folder / "tmp", folder / "origin.git"
    tmp.mkdir()
    before = quiet.heads(origin)
    rc, log = baseline.session(work, name, f"/sync {BRANCH}", repo, tmp, model, quiet.SCRIPTS, guess="")
    wrong = [f"exit {rc}"] if rc else judge(case, origin, before)
    (work / f"{name}.json").write_text(json.dumps({"wrong": wrong, "log": str(log or "")}, indent=2) + "\n")
    (work / f"{name}.branch.txt").write_text(git(origin, "log", "-p", "-m", "--first-parent", f"{before[BRANCH]}..{BRANCH}", "--", "specs"))
    runs.forget(repo)
    cost = baseline.cost([str(log)] if log else [])
    print(f"  {'MISS' if wrong else 'ok  '} {name}: {'; '.join(wrong) or 'as expected'} "
          f"({cost['minutes']:.1f} minutes, {cost['output']} output tokens, {cost['blocked']} blocked)", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--reps", type=int, default=2)
    r.add_argument("--jobs", type=int, default=4)
    r.add_argument("--model", default=quiet.MODEL)
    a = ap.parse_args(argv)
    work = runs.run_dir("left-open")
    print(f"== {2 * a.reps} sessions, {a.jobs} at a time, in {work}", flush=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        for f in [pool.submit(one, work, case, i, a.model) for i in range(1, a.reps + 1) for case in ("gap", "reason")]:
            f.result()
    print(f"Read the .out files in {work} with tests/left-open.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
