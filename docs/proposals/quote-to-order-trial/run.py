#!/usr/bin/env python3
"""Runs the trial's jobs through plain Claude, headless, and saves what each session wrote.

Each run gets a new folder outside this repo with rules.md and the job's files, never expected/. The prompts are
read from prompts.md. Results go to .ai-pdlc/runs/<time>-quote-to-order/<job>.<run>/: the folder as the session left it,
each turn's reply (turn-N.md) and its numbers (turn-N.json). totals.tsv has one line per turn.

Runs go side by side, --jobs at a time; the turns of one run follow each other.

Usage: run.py [--reps N] [--jobs N] [--model M] [--dry] JOB...       JOB is 1, 2 or 3
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODEL = "claude-opus-5-6"
TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Agent", "Bash(python3:*)", "Bash(ls:*)", "Bash(mkdir:*)"]
LOCK = threading.Lock()  # for totals.tsv
LATER = {("1", "answer.md"): 2}  # files a job gets only at a later turn


def prompts():
    """{job: [prompt of each turn]}, each ending with the line that asks for a review."""
    text = (HERE / "prompts.md").read_text()
    review = re.search(r"\*(Before you finish, .+?)\*", text).group(1)
    out = {}
    for job, said in re.findall(r"^\*\*Job (\d)[^\n]*\n> ([^\n]+)", text, re.M):
        out.setdefault(job, []).append(f"{said} {review}")
    return out


def give(job, turn, folder):
    """Copy what the session may see from this turn on; the names copied."""
    source = HERE / "inputs" / f"job-{job}"
    files = [(f, f.relative_to(source)) for f in sorted(source.rglob("*")) if f.is_file()]
    if turn == 1:
        files.append((HERE / "inputs" / "rules.md", Path("rules.md")))
    given = []
    for f, name in files:
        if LATER.get((job, str(name)), 1) == turn:
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, folder / name)
            given.append(str(name))
    return given


def run(job, rep, turns, model, results):
    folder = Path(tempfile.mkdtemp(prefix="tidewell-"))
    saved = results / f"{job}.{rep}"
    saved.mkdir(parents=True)
    sid, good = str(uuid.uuid4()), True
    for n, prompt in enumerate(turns, 1):
        give(job, n, folder)
        r = subprocess.run(["claude", "-p", prompt, "--resume" if n > 1 else "--session-id", sid, "--model", model,
                            "--setting-sources", "project,local", "--strict-mcp-config", "--output-format", "json",
                            "--permission-mode", "acceptEdits", "--max-budget-usd", "10", "--allowedTools", *TOOLS],
                           cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1800)
        (saved / f"turn-{n}.json").write_text(r.stdout or r.stderr)
        try:
            d = json.loads(r.stdout)
            d = d if isinstance(d, dict) else next(x for x in reversed(d) if x.get("type") == "result")
        except (ValueError, StopIteration):
            d = {"is_error": True, "result": r.stdout + r.stderr}
        (saved / f"turn-{n}.md").write_text(str(d.get("result", "")) + "\n")
        good = r.returncode == 0 and not d.get("is_error")
        used = d.get("usage") or {}
        row = [f"{job}.{rep}", n, "ok" if good else "FAILED", round((d.get("duration_ms") or 0) / 60000, 1),
               used.get("output_tokens", ""), d.get("total_cost_usd", ""), len(d.get("permission_denials") or [])]
        with LOCK, open(results / "totals.tsv", "a") as f:
            f.write("\t".join(map(str, row)) + "\n")
        print("job {} turn {}: {}, {} min, {} output tokens, ${}, {} refused".format(*row), flush=True)
        if not good:
            break
    shutil.copytree(folder, saved / "folder")
    return good


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("jobs", nargs="+", choices=["1", "2", "3"])
    p.add_argument("--reps", type=int, default=1)
    p.add_argument("--jobs", dest="parallel", type=int, default=4, help="runs side by side")
    p.add_argument("--model", default=MODEL)
    p.add_argument("--dry", action="store_true", help="show what each session would get, and run nothing")
    a = p.parse_args()
    turns = prompts()
    if a.dry:
        for job in a.jobs:
            for n, prompt in enumerate(turns[job], 1):
                with tempfile.TemporaryDirectory() as d:
                    print(f"job {job} turn {n}: gets {give(job, n, Path(d))}\n  {prompt}\n")
        return
    results = ROOT / ".ai-pdlc" / "runs" / f"{datetime.now():%Y%m%d-%H%M%S}-quote-to-order"
    results.mkdir(parents=True)
    (results / "totals.tsv").write_text("run\tturn\tresult\tminutes\toutput tokens\tcost usd\trefused\n")
    with ThreadPoolExecutor(a.parallel) as pool:
        started = [pool.submit(run, job, rep, turns[job], a.model, results) for job in a.jobs for rep in range(1, a.reps + 1)]
    good = [s.result() for s in started]
    print(results)
    sys.exit(0 if all(good) else 1)


if __name__ == "__main__":
    main()
