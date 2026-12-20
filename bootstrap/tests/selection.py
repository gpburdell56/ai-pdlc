#!/usr/bin/env python3
"""Size selection test: does /spec choose the right workflow?

Each case in tests/selection.md is a request, the scenario state it starts from,
and the size it should get. The test runs the request headless in a copy of the
test repo at that state, with the current package installed, reads the session's
output as it streams, and stops the session at the first size line
(`Size: <wording|small|full> — <why>`, see "Size of a change" in the pdlc rule).
So a case costs seconds of reading, not a whole workflow.

Each case runs isolated from the user's own setup and read-only: no Write, Edit,
Bash or Agent, so a session that isn't stopped in time can't change the repo or
the tracker. The states come from the tags a full e2e run pushes
(e2e-after-<scenario>); run that first. They are read from the local store a local
run pushes them to (E2E_STORE) when there is one, else from the GitHub test repo.

Reports and each case's session log go to a run folder in .ai-pdlc/runs/ (see
tests/runs.py); the clones go to a temporary folder outside this repo.

Usage: tests/selection.py [--only CASE...] [--jobs 4] [--timeout 240] [--work DIR]
Env:   E2E_STORE  local store to clone (default .ai-pdlc/e2e-remote.git at the repo root)
       E2E_REPO   test repo to clone when there is no store (default gpburdell56/pdlc-e2e-test)
       CLAUDE_BIN claude command (default claude)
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
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import runs  # tests/runs.py: the run folder and session logs
import logs  # tests/logs.py, which reads the size line

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
SIZE_LINE = logs.SIZE
NOTE = ("(Headless test run: nobody can answer questions. Where the skill says to ask the user, "
        "state the question, choose a sensible answer yourself, say what you chose, and continue. "
        "Run every command from the repo root. This session can only read: it can't run commands, branch or "
        "edit, so don't look for tools to do that; follow the skill as far as reading allows.)")
DISALLOWED = ["Write", "Edit", "NotebookEdit", "Bash", "Agent"]


def parse_cases(text):
    cases, header = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None  # a table ends at the first line that isn't a row
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == "Case":
            header = [c.lower() for c in cells]
        elif header and not set(cells[0]) <= set("-: "):
            cases.append(dict(zip(header, cells)))
    return cases


def size_line(event_json):
    """(size, line) if this stream-json event is assistant text with a size line."""
    try:
        e = json.loads(event_json)
    except ValueError:
        return None
    if e.get("type") != "assistant":
        return None
    for block in e.get("message", {}).get("content", []):
        if isinstance(block, dict) and block.get("type") == "text":
            m = SIZE_LINE.search(block.get("text", ""))
            if m:
                return m.group(1), m.group(0).strip()
    return None


def last_text(event_json):
    try:
        e = json.loads(event_json)
    except ValueError:
        return None
    if e.get("type") != "assistant":
        return None
    texts = [b.get("text", "") for b in e.get("message", {}).get("content", [])
             if isinstance(b, dict) and b.get("type") == "text"]
    return texts[-1] if texts else None


def command(request, claude="claude", session_id=None):
    sid = ["--session-id", session_id] if session_id else []
    return [claude, "-p", f"{request} {NOTE}", *sid, "--output-format", "stream-json", "--verbose",
            "--setting-sources", "project,local", "--strict-mcp-config",
            "--disallowedTools", *DISALLOWED]


def run_case(cmd, cwd, timeout):
    """Run one session; stop it at the first size line or after timeout seconds."""
    start = time.time()
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            stdin=subprocess.DEVNULL, text=True)
    timer = threading.Timer(timeout, proc.kill)
    timer.start()
    result = {"stated": None, "line": None, "last text": ""}
    try:
        for line in proc.stdout:
            found = size_line(line)
            if found:
                result["stated"], result["line"] = found
                break
            result["last text"] = last_text(line) or result["last text"]
    finally:
        timer.cancel()
        proc.kill()
        proc.stdout.close()
        proc.wait()
    result["seconds"] = time.time() - start
    return result


def report(results):
    lines = []
    for r in results:
        secs = f"{r['seconds']:.0f}s"
        if r["stated"] == r["expected"]:
            lines.append(f"  ok   {r['case']}: {r['stated']} ({secs}): {r['line']}")
        elif r["stated"]:
            lines.append(f"  MISS {r['case']}: expected {r['expected']}, stated {r['stated']} ({secs}): {r['line']}")
        else:
            said = " ".join((r.get("last text") or "").split())[:160]
            lines.append(f"  MISS {r['case']}: expected {r['expected']}, no size line in {secs}; last said: {said}")
    ok = sum(r["stated"] == r["expected"] for r in results)
    lines.append(f"{ok}/{len(results)} cases sized as expected")
    return "\n".join(lines)


def prepare(repo, start, folder):
    """A clone at the state after scenario `start`, with the current package installed."""
    tag = "e2e-baseline" if start == "baseline" else f"e2e-after-{start}"
    clone = Path(folder) / f"base-{start}"
    run = lambda *a, **k: subprocess.run(a, check=True, capture_output=True, text=True, **k)
    store = Path(os.environ.get("E2E_STORE") or PKG.parent / ".ai-pdlc/e2e-remote.git")
    if store.is_dir():
        run("git", "clone", "-q", str(store), str(clone))
    else:
        run("gh", "repo", "clone", repo, str(clone), "--", "-q")
    run("git", "fetch", "-q", "--tags", "origin", cwd=clone)
    run("git", "-c", "advice.detachedHead=false", "checkout", "-q", tag, cwd=clone)
    # apm won't overwrite skills it has no record of deploying: remove them first.
    lock = clone / "apm.lock.yaml"
    for p in re.findall(r"^  - (\.claude/\S+)$", lock.read_text() if lock.exists() else "", re.M):
        target = clone / p
        shutil.rmtree(target) if target.is_dir() else target.unlink(missing_ok=True)
    run("apm", "install", str(PKG), "--target", "claude", cwd=clone)
    return clone


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", default=str(HERE / "selection.md"))
    ap.add_argument("--only", nargs="*", help="run only these cases")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--work", help="folder for the reports and session logs (default: a new run folder)")
    a = ap.parse_args(argv)
    repo = os.environ.get("E2E_REPO", "gpburdell56/pdlc-e2e-test")
    if "e2e" not in repo:
        print(f"refusing: E2E_REPO {repo} doesn't look like a test repo", file=sys.stderr)
        return 2
    cases = parse_cases(Path(a.cases).read_text())
    if a.only:
        cases = [c for c in cases if c["case"] in a.only]
    work = Path(a.work) if a.work else runs.run_dir("selection")
    work.mkdir(parents=True, exist_ok=True)
    clones = Path(tempfile.mkdtemp(prefix="selection-"))
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    bases = {s: prepare(repo, s, clones) for s in sorted({c["starts from"] for c in cases})}
    claude = os.environ.get("CLAUDE_BIN", "claude")

    def one(c):
        cwd = clones / c["case"]
        shutil.copytree(bases[c["starts from"]], cwd, symlinks=True)
        sid = str(uuid.uuid4())
        r = run_case(command(c["request"], claude, sid), cwd, a.timeout)
        runs.save(sid, cwd, work / "sessions" / c["case"])
        runs.forget(cwd)
        print(f"   {c['case']}: {r['stated'] or 'no size line'} ({r['seconds']:.0f}s)", flush=True)
        return {**c, **r}

    print(f"== {len(cases)} cases, {a.jobs} at a time, in {work}")
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        results = list(pool.map(one, cases))
    out = report(results)
    print(out)
    (work / "selection.txt").write_text(out + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
