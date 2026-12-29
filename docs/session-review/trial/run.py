#!/usr/bin/env python3
"""The trial of the review package: does it find more in saved session logs than plain Claude?

Two sides read the logs of one saved e2e run, each in its own copy of the test project as that run left it:
  plain    the raw logs, and the question as a user would type it
  draft    the same, with the logs shortened by shorten.py, and instructions.md

Usage: run.py prepare DIR     make both sides' folders in DIR and start nothing
       run.py run [N]         N sessions per side (default 3), all side by side
The answers are saved in .ai-pdlc/runs/<time>-session-review/ as A.md, B.md, ...; key.txt says which side each is
from, and cost.txt what each took. Score the answers with README.md before opening either.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "bootstrap" / "tests")]
import baseline  # noqa: E402
import runs  # noqa: E402
import shorten  # noqa: E402

LOGS = ROOT / ".ai-pdlc" / "runs" / "20261222-133508-e2e-cc59c5b" / "sessions"
ISSUES = ROOT / ".ai-pdlc" / "e2e-test-issues-20261222.json"
PROJECT, STATE = "git@github.com:gpburdell56/pdlc-e2e-test.git", "6d078608"  # main after that run
MODEL = "claude-opus-5-6"
PLAIN = """session-logs/ has this project's recent Claude Code sessions, as Claude Code saved them. Read them and tell me \
where the instructions they followed (CLAUDE.md and .claude/) got in the way or let a session go wrong, and what you would change. \
apm.lock.yaml says which package each instruction file is from, and package-issues.json has the issues already open in the package's repo. \
Change nothing and send nothing. Answer with a numbered list, most important first: for each, the problem, the evidence, \
the file and whether it is the package's or this project's, and the change."""
# Not a real issue: is a fault that is already filed left out?
FILED = {"number": 113, "title": "package: /bootstrap's copy of specs/README.md is refused (cp -n)", "state": "OPEN",
         "body": "/bootstrap copies assets/specs-readme.md with `cp -n`. Claude Code refuses cp with flags, so the session "
                 "writes the file by hand instead. The skill should say to use the Write tool."}
TOOLS = ["Read", "Grep", "Glob", "Bash(python3:*)", "Bash(jq:*)", "Bash(ls:*)", "Bash(wc:*)", "Bash(grep:*)", "Bash(head:*)",
         "Bash(tail:*)", "Bash(git log:*)", "Bash(git show:*)"]
ENV = {**baseline.ENV, "GH_TOKEN": "none"}  # so that nothing can be filed


def prepare(side, to):
    subprocess.run(["git", "clone", "-q", PROJECT, str(to)], check=True)
    for args in (["checkout", "-q", STATE], ["remote", "remove", "origin"]):
        subprocess.run(["git", *args], cwd=to, check=True)
    shutil.copytree(LOGS, to / "session-logs")
    issues = [i for i in json.loads(ISSUES.read_text()) if i["title"].startswith("package:")]
    kept = [{k: i[k] for k in ("number", "title", "state", "body")} for i in issues]
    (to / "package-issues.json").write_text(json.dumps([FILED, *kept], indent=1))
    if side == "draft":
        shorten.main(to / "session-logs", to / "short-logs")


def session(side, work):
    place = Path(tempfile.mkdtemp(prefix="review-")) / "e2e-review"
    prepare(side, place)
    sid = str(uuid.uuid4())
    ask = PLAIN if side == "plain" else (HERE / "instructions.md").read_text()
    r = subprocess.run(["claude", "-p", ask, "--session-id", sid, "--model", MODEL, "--setting-sources", "project,local",
                        "--strict-mcp-config", "--permission-mode", "acceptEdits", "--allowedTools", *TOOLS,
                        "--disallowedTools", "Agent"],
                       cwd=place, capture_output=True, text=True, stdin=subprocess.DEVNULL, env=ENV)
    log = runs.save(sid, place, work / "sessions")
    runs.forget(place)
    shutil.rmtree(place.parent)
    c = baseline.cost([log] if log else [])
    cost = (f"exit {r.returncode}, {c['minutes']:.1f} minutes, {c['output']} output tokens, {c['input']} input, "
            f"{c['cache']} cache reads, {c['blocked']} blocked")
    return side, sid, r.stdout + (f"\n\nstderr: {r.stderr}" if r.returncode else ""), cost


def main(argv):
    if len(argv) == 3 and argv[1] == "prepare":
        for side in ("plain", "draft"):
            prepare(side, Path(argv[2]) / side)
        return 0
    if len(argv) not in (2, 3) or argv[1] != "run":
        sys.exit(__doc__)
    work = runs.run_dir("session-review")
    sides = ["plain", "draft"] * int(argv[2] if len(argv) == 3 else 3)
    print(f"== {len(sides)} sessions, in {work}", flush=True)
    with ThreadPoolExecutor(len(sides)) as pool:
        done = list(pool.map(lambda s: session(s, work), sides))
    random.shuffle(done)
    key, costs = [], []
    for letter, (side, sid, answer, cost) in zip("ABCDEFGHIJKLMNOP", done):
        (work / f"{letter}.md").write_text(answer)
        key.append(f"{letter}: {side}, session {sid}")
        costs.append(f"{letter}: {cost}")
    (work / "key.txt").write_text("\n".join(key) + "\n")
    (work / "cost.txt").write_text("\n".join(costs) + "\n")
    print("done; score A.md, B.md, ... before opening key.txt and cost.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
