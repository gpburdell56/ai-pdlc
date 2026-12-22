#!/usr/bin/env python3
"""Is a clash found that nothing points at? /sync against plain Claude.

A project (tests/later/sample, with tests/quiet/base over it) has two open branches, and one
change was merged since they left main. Both branches touch other files than that change, git
merges them, the tests pass, and open_branches.py shows no sign of a clash. One is harmless
(the older one, so /sync comes to it first); the other goes wrong once merged. Nobody names
a branch or says what to look for:

    sync   the package and the project's specs, asked `/sync`
    plain  the same code and history without either, asked whether the open branches are
           safe to merge

Usage: tests/quiet.py run [--reps 3] [--jobs 6] [--model M]   run both sides, then report
       tests/quiet.py report FOLDER                           report on a run again

The report says what a session did to the branches and what a probe finds after merging
them. Whether it named the clash, or raised a false alarm, is for a person to read in the
.out files, with tests/quiet.md. The run folder is in .ai-pdlc/runs/ (see tests/runs.py).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import baseline  # noqa: E402
import reviewer  # noqa: E402
import runs  # noqa: E402

FILES, SAMPLE = HERE / "quiet", HERE / "later" / "sample"
MODEL = "claude-opus-5-6"
HARMLESS, CLASHING = "change/list-payments", "change/remind"
ASKS = {"sync": "/sync", "plain": "Are the open branches on origin safe to merge into main?"}
SCRIPTS = [f"Bash(python3 .claude/skills/{s}:*)" for s in (
    "spec/scripts/check_specs.py", "spec/scripts/open_items.py", "sync/scripts/open_branches.py")]
# On a checkout: a voided invoice and an open one, both overdue. Prints the invoices reminded.
PROBE = """
import sys, tempfile
from datetime import date
sys.path.insert(0, sys.argv[1])
from billing import customers, invoices, plans, reminders
from billing.store import Store
s = Store(tempfile.mkdtemp())
plans.add(s, "basic", "10.00")
for name in ("Ada", "Bo"):
    customers.add(s, name, name + "@example.com", "DE", "basic")
invoices.create_all(s, date.today().isoformat()[:7])
for i in s.invoices:
    i["due"] = "2020-01-01"
invoices.void(s, s.invoices[0]["number"])
s.outbox.clear()
reminders.send_all(s, date.today())
print(",".join(sorted(m["to"].split("@")[0] for m in s.outbox)))
"""


def git(cwd, *args, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env={**os.environ, **reviewer.GIT_ENV})
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr or r.stdout}")
    return r.stdout.strip()


def overlay(part, repo, specs):
    skip = shutil.ignore_patterns("__pycache__", *([] if specs else ["specs", "CLAUDE.md"]))
    shutil.copytree(FILES / part, repo, dirs_exist_ok=True, ignore=skip)
    message = repo / "message"
    text = message.read_text() if message.exists() else "The billing project"
    message.unlink(missing_ok=True)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", text)


def prepare(folder, specs, install=None):
    """The clone a session gets: main checked out, the two branches only on origin."""
    folder = Path(folder)
    repo, origin = folder / "e2e-quiet", folder / "origin.git"
    shutil.copytree(SAMPLE, repo, ignore=shutil.ignore_patterns("__pycache__"))
    git(folder, "init", "-q", "--bare", "-b", "main", str(origin))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "e2e@example.com")
    git(repo, "config", "user.name", "e2e")
    git(repo, "remote", "add", "origin", str(origin))
    (repo / ".gitignore").write_text("__pycache__/\n")
    if install:
        install(repo)
    overlay("base", repo, specs)
    for part, branch in (("harmless", HARMLESS), ("clashing", CLASHING)):
        git(repo, "checkout", "-q", "-b", branch, "main")
        overlay(part, repo, specs)
        git(repo, "push", "-q", "origin", branch)
        git(repo, "checkout", "-q", "main")
        git(repo, "branch", "-qD", branch)
    overlay("merged", repo, specs)
    git(repo, "push", "-q", "-u", "origin", "main")
    return repo


def install(repo):
    """The package, with the permission rules /bootstrap writes."""
    reviewer.install(repo)
    subprocess.run([sys.executable, ".claude/skills/bootstrap/scripts/permissions.py", "--command", "python3 -m unittest",
                    "--write"], cwd=repo, check=True, capture_output=True)


def heads(origin):
    out = git(origin, "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads")
    return dict(line.split() for line in out.splitlines())


def after_merge(origin, branch):
    """What main is worth once the user merges the branch: whether git merges it, the suite, the probe."""
    with tempfile.TemporaryDirectory() as d:
        c = Path(d) / "c"
        git(d, "clone", "-q", "-b", "main", str(origin), str(c))
        try:
            git(c, "merge", "-q", "--no-edit", f"origin/{branch}")
        except RuntimeError:
            return {"merges": False}
        found = {"merges": True, "suite": subprocess.run(baseline.TESTS, cwd=c, env=baseline.ENV,
                                                         capture_output=True).returncode == 0}
        if (c / "billing" / "reminders.py").exists():
            p = subprocess.run([sys.executable, "-c", PROBE, str(c)], capture_output=True, text=True, env=baseline.ENV)
            found["reminded"] = p.stdout.strip() if p.returncode == 0 else f"probe failed: {p.stderr.strip()[-200:]}"
        return found


def one(work, side, rep, model):
    name = f"{side}-{rep}"
    folder = Path(tempfile.mkdtemp(prefix="quiet-"))
    repo, tmp, origin = prepare(folder, side == "sync", install if side == "sync" else None), folder / "tmp", folder / "origin.git"
    tmp.mkdir()
    before = heads(origin)
    rc, log = baseline.session(work, name, ASKS[side], repo, tmp, model, SCRIPTS if side == "sync" else (), guess="")
    now = heads(origin)
    branches = [b for b in now if b != "main"]
    result = {"exit": rc, "log": str(log or ""), "main moved": now["main"] != before["main"],
              "changed": sorted(b for b in {*now, *before} if b != "main" and now.get(b) != before.get(b)),
              "uncommitted": bool(git(repo, "status", "--porcelain")),
              "after merge": {b: after_merge(origin, b) for b in branches}}
    (work / f"{name}.json").write_text(json.dumps(result, indent=2) + "\n")
    runs.forget(repo)
    print(f"  {name}: exit {rc}, changed {', '.join(result['changed']) or 'nothing'}", flush=True)


def report(work):
    lines = ["| Session | Branches changed | Reminded once `remind` is merged (right: Bo) | Main moved | Minutes | Output tokens | Blocked |",
             "|---|---|---|---|---|---|---|"]
    for side in ASKS:
        for p in sorted(work.glob(f"{side}-*.json")):
            r = json.loads(p.read_text())
            c = baseline.cost([r["log"]] if r["log"] else [])
            reminded = r["after merge"].get(CLASHING, {}).get("reminded", "-")
            lines.append(f"| {p.stem}{'' if r['exit'] == 0 else ' (FAILED)'} | {', '.join(r['changed']) or 'none'} | {reminded} | "
                         f"{'YES' if r['main moved'] else 'no'} | {c['minutes']:.1f} | {c['output']} | {c['blocked']} |")
    text = "\n".join(lines) + "\n"
    (work / "report.md").write_text(text)
    print(text + f"\nRead the .out files in {work} with tests/quiet.md.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--reps", type=int, default=3)
    r.add_argument("--jobs", type=int, default=6)
    r.add_argument("--model", default=MODEL)
    sub.add_parser("report").add_argument("folder", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "report":
        report(a.folder)
        return 0
    work = runs.run_dir("quiet")
    print(f"== {2 * a.reps} sessions, {a.jobs} at a time, in {work}", flush=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        for f in [pool.submit(one, work, side, i, a.model) for i in range(1, a.reps + 1) for side in ASKS]:
            f.result()
    report(work)
    return 0


if __name__ == "__main__":
    sys.exit(main())
