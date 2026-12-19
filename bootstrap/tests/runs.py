#!/usr/bin/env python3
"""Where a test run keeps what it leaves behind.

Each run of e2e.sh, selection.py or reviewer.py gets a folder
.ai-pdlc/runs/<YYYYMMDD-HHMMSS>-<kind>-<commit>/ at the root of this repo
(gitignored): its outputs, checks and reports, and a copy of every session log
under sessions/. Claude Code keeps session logs under
~/.claude/projects/<working folder, non-alphanumerics as ->/ and deletes old
ones after a while, so a run copies them out to keep its evidence.

The clones the sessions work in stay in a temporary folder outside this repo:
inside it, Claude Code would load this repo's CLAUDE.md into them.

Usage: tests/runs.py dir KIND [REV]          make a run folder, print its path
       tests/runs.py save SESSION_ID CWD DEST copy a session's logs, print the copy
       tests/runs.py forget CWD              remove a test clone's ~/.claude/projects folder
"""
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def rev(root=ROOT):
    r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True)
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "bootstrap"], cwd=root,
                           capture_output=True, text=True).stdout.strip()
    return (r.stdout.strip() or "norev") + ("+changes" if dirty else "")


def run_dir(kind, root=ROOT, rev=None):
    name = f"{datetime.now():%Y%m%d-%H%M%S}-{kind}-{rev or globals()['rev'](root)}"
    p = Path(root) / ".ai-pdlc" / "runs" / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def project_dir(cwd, home=None):
    real = str(Path(cwd).resolve())
    return Path(home or Path.home()) / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", real)


def save(session_id, cwd, dest, home=None):
    """Copy <session>.jsonl and its <session>/ folder (subagents) into dest."""
    src = project_dir(cwd, home)
    log = src / f"{session_id}.jsonl"
    if not log.is_file():
        return None
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(log, dest / log.name)
    if (src / session_id).is_dir():
        shutil.copytree(src / session_id, dest / session_id, dirs_exist_ok=True)
    return dest / log.name


def forget(cwd, home=None):
    """Remove the ~/.claude/projects folder of a test clone, once its logs are saved."""
    p = project_dir(cwd, home)
    if "e2e" not in p.name and "selection" not in p.name and "reviewer" not in p.name:
        raise ValueError(f"refusing: {p} isn't a test clone's folder")
    shutil.rmtree(p, ignore_errors=True)


def main(argv):
    cmd, args = argv[1], argv[2:]
    if cmd == "dir":
        print(run_dir(args[0], rev=args[1] if len(args) > 1 else None))
    elif cmd == "save":
        saved = save(*args)
        print(saved or "")
        return 0 if saved else 1
    elif cmd == "forget":
        forget(args[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
