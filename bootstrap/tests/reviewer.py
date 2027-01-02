#!/usr/bin/env python3
"""Reviewer test: do the reviewer agents catch what they should, and only that?

Each case in tests/reviewer/cases/<name>/ is a fixed review, laid over the small project in
tests/reviewer/base/, and its `expect` file is the answer key. tests/README.md says what can
be in a case, which agent that gives it to, what `expect` means and how to add a case.

The test builds each case in a fresh git repo with the current package installed, runs the
reviewer agent itself (claude --agent) with the prompt the skill gives it, and checks the
report. The input is fixed, so a case tests the reviewer, not how a session happened to go.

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
        if e.startswith("+") and not blocked & set(rule.split("|")):
            wrong.append(f"no {kind} under {rule}")
        elif e.startswith("-") and rule in blocked:
            wrong.append(f"a {kind} under {rule}")
        elif e.startswith("?") and ("SUGGESTION", rule) not in found:
            wrong.append(f"no SUGGESTION under {rule}")
    return wrong


def install(repo):
    run = lambda *a: subprocess.run(a, cwd=repo, check=True, capture_output=True, text=True)
    run("apm", "init", "-y")
    run("apm", "install", str(PKG), "--target", "claude")


def lay(folder, repo):
    """Copy a folder's files over the repo with the time of now: with the time they had, git
    can take a changed file of the same size for unchanged, and leave it out of the commit."""
    shutil.copytree(folder, repo, dirs_exist_ok=True, copy_function=shutil.copy)


def prepare(case, folder, install=install):
    """A git repo with the base project and the package committed, and the case's change on top."""
    repo = Path(folder) / case.name
    shutil.copytree(BASE, repo, ignore=shutil.ignore_patterns("__pycache__"))
    git = lambda *a: subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True,
                                    env={**os.environ, **GIT_ENV})
    git("init", "-q")
    install(repo)
    if (case / "before").is_dir():  # what main had before the change, besides the base
        lay(case / "before", repo)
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
    lay(case / "changes", repo)
    if is_one_step(case):
        git("add", "-A")
        git("commit", "-qm", branch(case).split("/")[1].replace("-", " ").capitalize() + "\n\nAsked for: "
            + (case / "request").read_text().strip())
        return repo
    if is_merge(case):
        git("commit", "-qam", "Build 001: the branch's change")
        git("checkout", "-qb", "there", "origin/main")
        lay(case / "there", repo)
        git("commit", "-qam", "Build 001: the change merged since")
        git("push", "-q", "origin", "HEAD:main")
        git("fetch", "-q", "origin")
        git("checkout", "-q", branch(case))
        git("branch", "-qD", "there")
        # It may stop on a conflict: the case's result settles it either way.
        subprocess.run(["git", "merge", "--no-commit", "--no-ff", "origin/main"], cwd=repo, capture_output=True,
                       env={**os.environ, **GIT_ENV})
        lay(case / "merged", repo)
        git("add", "-A")
        return repo
    if is_check(case) and agent(case) == "spec-reviewer":
        git("add", "specs/")
        lay(case / "fixed", repo)
        return repo
    if agent(case) in ("acceptance-reviewer", "retro-reviewer"):
        git("add", "-A")
        name = f"specs/plans/{plan(case).name}"
        message = (f"Spec 001: {plan(case).stem.split('-', 1)[1]}" if agent(case) == "acceptance-reviewer" else
                   f"Spec 001: {plan(case).stem.split('-', 1)[1]}\n\n"
                   f"Spec review: 1 rounds, ready (BLOCKERs: none)\nPlan: {name}")
        git("commit", "-qm", message)
        lay(case / "built", repo)
        git("add", "-A")
        git("commit", "-qm", "Build: AC2")
    if is_check(case):
        lay(case / "fixed", repo)
        git("add", "-A")
        git("commit", "-qm", "Build: after the review")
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


def is_check(case):
    return (case / "fixed").is_dir()


def built_files(case):
    return sorted({str(p.relative_to(case / d)) for d in ("built", "fixed") for p in (case / d).rglob("*") if p.is_file()})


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


def prompt(case):
    """What /spec gives the spec-reviewer: the folder and the plan's path;
    what /build gives the acceptance-reviewer: the plan's path and the changed files."""
    if agent(case) == "retro-reviewer":
        answers = (case / "answers").read_text().strip() if (case / "answers").is_file() else "not answered"
        return (f"Look back on this change. The branch: {branch(case)}. Its pull request: none. The plan: specs/plans/{plan(case).name}, "
                f"removed by the commit HEAD. The user's answers, word for word: {answers}")
    if is_one_step(case):
        return (f"Review this one-step change. The branch: {branch(case)}. The default branch: origin/main. "
                f"The user's request: {(case / 'request').read_text().strip()} The user's answers: none, nothing was asked.")
    if is_merge(case):
        return (f"Review this merge, which isn't committed yet. The branch: {branch(case)}. The default branch, "
                "merged into it: origin/main. The user's answers: none were asked.")
    acted_on = ("The last round's findings that were acted on, as the reviewer wrote them:\n"
                + (case / "acted-on").read_text().strip()) if is_check(case) else ""
    if agent(case) == "acceptance-reviewer":
        work = f"The plan: specs/plans/{plan(case).name}. Changed files: {', '.join(built_files(case))}."
        return (f"Check the last fixes. {work} The commit the last round reviewed: HEAD~1. {acted_on}" if is_check(case)
                else f"Review the finished work. {work}")
    issue = (case / "issue").read_text().strip() if (case / "issue").is_file() else ""
    asked = (case / "asked").read_text().strip() if (case / "asked").is_file() else ""
    return (("Check the last fixes." if is_check(case) else "Review this spec change and its plan.") + f" The capability folder that changed: specs/{folder(case)}/. "
            f"The plan: specs/plans/{plan(case).name}."
            + (f" The issue the change was asked for (/spec was run on it): {issue}" if issue else "")
            + (f" What the user said, word for word. {asked}" if asked else "")
            + (f" {acted_on}" if acted_on else ""))


def command(text, claude="claude", session_id=None, agent="spec-reviewer"):
    sid = ["--session-id", session_id] if session_id else []
    tests = [TEST_COMMAND] if agent == "acceptance-reviewer" else []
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
        out = subprocess.run(command(prompt(case), claude, sid, agent(case)), cwd=repo, capture_output=True, text=True,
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
