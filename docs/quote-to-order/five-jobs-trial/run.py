#!/usr/bin/env python3
"""Runs whole jobs through plain Claude, headless, one new session per step, and saves what each one wrote.

A run is one job on one side (A, B or P, see prompts.md). It gets a folder outside this repo with company/, in/ and out/, and never hidden/.
On side P it gets the quote-to-order package as APM installs it, and company-for-package/ as quote-to-order/ instead of company/.
After the steps that ask people something, a second session plays them: the customer and the sales rep in job A, the owner in job D. Results go to
.ai-pdlc/runs/<time>-five-jobs/:

  totals.tsv                 one line per session: minutes, tokens, cost, earlier files it changed, and the subagents it started
  <job>.<side>.<rep>/        folder/ as the last session left it, facts.json, and per session: its files, last message and raw output
  blind/<id>/                for the judge: the same without a sign of the side
  blind-key.json             which run each id is, and the sentences taken out. Not for the judge

Usage: run.py [--sides ABP] [--reps N] [--parallel N] [--until STEP] [--model M] [--dry] JOB...
"""
import argparse
import hashlib
import json
import os
import re
import secrets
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
PACKAGE = ROOT / "quote-to-order"
MODEL = "claude-opus-5-6"
# Write and Edit are left out on purpose: acceptEdits allows them inside the folder, and outside it runs could share files
TOOLS = ["Read", "Glob", "Grep", "Agent", "Bash(python3:*)", "Bash(ls:*)", "Bash(mkdir:*)"]
LOCK = threading.Lock()  # for totals.tsv and the blind key
# Per job, each time people are played. The step before the first name asks too, and the last name gets no answer any more:
# the steps' names, the first of which is the one in prompts.md; the date on the answers
ROUNDS = {"a": [(["2", "2b", "2c"], "2027-01-13")], "d": [(["4b", "4c"], "2027-03-23"), (["6b", "6c"], "2027-04-02")]}
COLUMNS = ["run", "session", "result", "minutes", "output tokens", "cost usd", "refused", "earlier files changed", "subagents"]

PEOPLE = """You play {who} in {sheet}; read it first and keep to it. What was written to them now is in new/: {letters}. \
What was written and answered in earlier rounds is in earlier/. The date is {date}.
Write each reply, and asked.json, in reply/, named as {sheet} says. Write no reply for someone who is asked nothing. Being informed{approving} is not a question: \
that needs no reply. asked.json is always written, with empty lists if nothing was asked."""
# Per job: who is played, their hidden fact sheet, what is written to them, and the lists in asked.json
CUSTOMER = {"who": "the people", "sheet": "customer.md", "letters": {"to-customer.md": "the customer", "to-sales-rep.md": "the sales rep"},
            "approving": ", or being asked only to approve or send something,", "lists": ("asked", "vague", "unanswerable")}
OWNER = {"who": "the owner", "sheet": "owner.md", "letters": {"to-dana.md": "the owner"}, "approving": "", "lists": ("sent back", "approved", "reason given")}
PLAYED = {"a": CUSTOMER, "d": OWNER}


def prompts(job):
    """{side: {step: prompt}}, still with STEP in it."""
    text = (HERE / f"job-{job}" / "prompts.md").read_text()
    sides = dict(re.findall(r"^\*\*Side ([ABP])\*\*[^\n]*\n> (.+)", text, re.M))
    closing = dict(re.findall(r"^\*\*Closing line(, side P)?\*\*[^\n]*\n> (.+)", text, re.M))
    steps = re.findall(r"^\*\*Step (\w+)\*\*[^\n]*\n> (.+)", text, re.M)
    if not {"A", "B"} <= set(sides) or "" not in closing or ("P" in sides) != (", side P" in closing) or not steps:
        raise SystemExit(f"job {job}: prompts.md isn't laid out as expected")
    return {side: {n: f"{opening} {said} {closing[', side P' if side == 'P' else '']}" for n, said in steps} for side, opening in sides.items()}


def company(side, folder):
    """Put the company's files in the folder, and on side P the package."""
    if side != "P":
        shutil.copytree(HERE / "company", folder / "company")
        return
    shutil.copytree(HERE / "company-for-package", folder / "quote-to-order")
    with tempfile.TemporaryDirectory() as d:
        for command in (["git", "init", "-q"], ["apm", "init", "-y"], ["apm", "install", str(PACKAGE), "--target", "claude"]):
            subprocess.run(command, cwd=d, check=True, capture_output=True, text=True)
        # Only this: apm_modules/ has the whole package, with test documents and faults from these very jobs
        shutil.copytree(Path(d) / ".claude", folder / ".claude")
    if not (folder / ".claude/rules/quote-to-order.md").is_file() or not (folder / ".claude/agents/document-reviewer.md").is_file():
        raise SystemExit("APM didn't install the working rules and the reviewer")


def plan(job, steps):
    """The sessions in order: (name, step it is a round of)."""
    names = {group[0]: group for group, _ in ROUNDS.get(job, [])}
    return [(name, n) for n in steps for name in names.get(n, [n])]


def give(job, step, folder):
    """Add the files that arrive at this step; their names."""
    source = HERE / f"job-{job}" / "steps" / step / "in"
    files = sorted(f for f in source.glob("*") if f.is_file() and not f.name.startswith("."))
    for f in files:
        shutil.copy(f, folder / "in" / f.name)
    before = source.parent / "out"  # what we wrote before the job's first step
    if before.is_dir():
        shutil.copytree(before, folder / "out" / "earlier")
    return [f.name for f in files]


def fingerprints(folder):
    return {str(f.relative_to(folder)): hashlib.sha256(f.read_bytes()).hexdigest()
            for top in ("company", "quote-to-order", ".claude", "in", "out") for f in (folder / top).rglob("*") if f.is_file()}


def claude(prompt, folder, model, saved):
    """One new session. Its raw output and last message go to saved/. Returns whether it went well, and its numbers."""
    saved.mkdir(parents=True, exist_ok=True)
    command = ["claude", "-p", prompt, "--session-id", str(uuid.uuid4()), "--model", model, "--setting-sources", "project,local",
               "--strict-mcp-config", "--output-format", "json", "--verbose", "--permission-mode", "acceptEdits", "--max-budget-usd", "10",
               "--allowedTools", *TOOLS]
    # Without this a later step could remember an earlier one, since they share a folder
    env = {**os.environ, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    try:
        with tempfile.TemporaryDirectory(prefix="session-", ignore_cleanup_errors=True) as own:  # nothing passes on through a temporary folder
            env |= {"TMPDIR": own, "CLAUDE_CODE_TMPDIR": own}
            r = subprocess.run(command, cwd=folder, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=2700)
        code, raw = r.returncode, r.stdout or r.stderr
    except subprocess.TimeoutExpired:
        code, raw = 1, "stopped after 45 minutes"
    (saved / "session.json").write_text(raw)
    try:
        d = json.loads(raw)
        d = d if isinstance(d, dict) else next(x for x in reversed(d) if x.get("type") == "result")
    except (ValueError, StopIteration):
        d = {"is_error": True, "result": raw}
    (saved / "last-message.md").write_text(str(d.get("result", "")) + "\n")
    # modelUsage counts subagents too, usage doesn't
    tokens = sum(m.get("outputTokens", 0) for m in (d.get("modelUsage") or {}).values()) or (d.get("usage") or {}).get("output_tokens", 0)
    numbers = [round((d.get("duration_ms") or 0) / 60000, 1), tokens, round(d.get("total_cost_usd") or 0, 2), len(d.get("permission_denials") or [])]
    return code == 0 and not d.get("is_error"), numbers


def subagents(saved):
    """Which subagents a session started and how often; "?" if the raw output has only the result."""
    try:
        events = json.loads((saved / "session.json").read_text())
    except ValueError:
        events = None
    if not isinstance(events, list):
        return "?"
    calls = {}  # by id: a message can be in the output more than once
    for e in events:
        content = (e.get("message") or {}).get("content") if e.get("type") == "assistant" else None
        for b in content if isinstance(content, list) else []:
            if b.get("type") == "tool_use" and b.get("name") in ("Agent", "Task"):
                calls[b.get("id")] = (b.get("input") or {}).get("subagent_type") or "general-purpose"
    return ", ".join(f"{n} {list(calls.values()).count(n)}" for n in sorted(set(calls.values()))) or "-"


def note(results, run, session, good, numbers, changed=()):
    row = [run, session, "ok" if good else "FAILED", *numbers, ", ".join(changed) or "-", subagents(results / run / session)]
    with LOCK, open(results / "totals.tsv", "a") as f:
        f.write("\t".join(map(str, row)) + "\n")
    print("{} {}: {}, {} min, {} output tokens, ${}, {} refused, changed: {}, subagents: {}".format(*row), flush=True)


def ask_people(job, date, number, wrote, folder, earlier, model, saved):
    """Let the simulated people answer. Returns (went well, numbers, asked or None, replies put in in/)."""
    played = PLAYED[job]
    letters = ", ".join(f"{f} is for {who}" for f, who in played["letters"].items())
    prompt = PEOPLE.format(date=date, who=played["who"], sheet=played["sheet"], letters=letters, approving=played["approving"])
    with tempfile.TemporaryDirectory(prefix="people-") as d:
        d = Path(d)
        shutil.copy(HERE / f"job-{job}" / "hidden" / played["sheet"], d)
        for name in ("new", "reply", "earlier"):
            (d / name).mkdir()
        for f in wrote:
            shutil.copy(f, d / "new" / f.name)
            shutil.copy(f, earlier / f"{number}-{f.name}")
        for f in earlier.iterdir():
            if not f.name.startswith(f"{number}-"):
                shutil.copy(f, d / "earlier" / f.name)
        good, numbers = claude(prompt, d, model, saved)
        for f in (d / "reply").iterdir():
            shutil.copy(f, saved / f.name)
        try:
            asked = json.loads((d / "reply" / "asked.json").read_text())
            asked = {k: list(asked.get(k, [])) for k in played["lists"]}
        except (OSError, ValueError, AttributeError, TypeError):
            return False, numbers, None, []
        replies = []
        for f in sorted((d / "reply").glob("*.md")):
            shutil.copy(f, earlier / f"{number}-answer-{f.name}")
            shutil.copy(f, folder / "in" / f"{date}-{f.stem}-{number}.md")
            replies.append(f.name)
        return good, numbers, asked, replies


def facts(job, rounds):
    """What was never asked and what was asked twice, of the facts in bold in customer.md; for the owner, each decision's rounds."""
    if PLAYED[job] is OWNER:
        decisions = re.findall(r"^\| \*\*(O\d+)\*\*", (HERE / f"job-{job}" / "hidden" / "owner.md").read_text(), re.M)
        put = {o: sum(o in r["sent back"] + r["approved"] for r in rounds) for o in decisions}
        return {"rounds for each decision": put, "never put to the owner": [o for o in decisions if not put[o]],
                "never approved": [o for o in decisions if not any(o in r["approved"] for r in rounds)], "each round": rounds}
    counted = re.findall(r"^\| \*\*(F\d+)\*\*", (HERE / f"job-{job}" / "hidden" / "customer.md").read_text(), re.M)
    seen = [f for r in rounds for f in {x for kind in r.values() for x in kind}]
    exact = {f for r in rounds for f in r["asked"]}
    return {"rounds": sum(any(r.values()) for r in rounds), "never asked": [f for f in counted if f not in seen],
            "only a vague answer": [f for f in counted if f in seen and f not in exact],
            "asked more than once": sorted({f for f in seen if seen.count(f) > 1}, key=lambda f: int(f[1:])), "each round": rounds}


def blind(saved, sessions, results, run):
    """A copy for the judge without spec.md and without the sentences that name the spec's version or file. Any other "spec" becomes "job details", on both sides."""
    sign = re.compile(r"spec\.md|\bspec\b[^.\n]{0,40}\b(version|v)\s*\.?\d|\b(version|v)\s*\.?\d+[^.\n]{0,20}\bspec\b", re.I)
    code, removed = secrets.token_hex(3), []
    for session in sessions:
        target = results / "blind" / code / session
        shutil.copytree(saved / session / "out", target, dirs_exist_ok=True)
        shutil.copy(saved / session / "last-message.md", target)
        for f in list(target.rglob("*")):
            if f.name == "spec.md":
                f.unlink()
            elif f.suffix == ".md":
                lines = []
                for line in f.read_text().split("\n"):
                    if sign.search(line):
                        parts = re.split(r"(?<=[.!?。]) +", line)
                        removed += [f"{session}/{f.name}: {p}" for p in parts if sign.search(p)]
                        line = " ".join(p for p in parts if not sign.search(p))
                        if not line:
                            continue
                    lines.append(line)
                f.write_text(re.sub(r"\b(job )?specs?\b", "job details", "\n".join(lines), flags=re.I))
    for f in (saved / "people").glob("*-answer-*"):  # what was asked is among the session's files already
        (results / "blind" / code / "people").mkdir(exist_ok=True)
        shutil.copy(f, results / "blind" / code / "people")
    with LOCK:
        key = results / "blind-key.json"
        all_runs = json.loads(key.read_text()) if key.exists() else {}
        all_runs[code] = {"run": run, "taken out": removed}
        key.write_text(json.dumps(all_runs, indent=2, ensure_ascii=False))


def run_job(job, side, rep, until, model, results):
    name = f"{job}.{side}.{rep}"
    steps = prompts(job)[side]
    saved = results / name
    earlier = saved / "people"  # what was written to the simulated people, and their answers
    earlier.mkdir(parents=True)
    folder = Path(tempfile.mkdtemp(prefix="tidewell-"))
    company(side, folder)
    (folder / "in").mkdir()
    (folder / "out").mkdir()
    asks, repeats = {}, set()  # which sessions are answered, and with which date; which are left out without an answer
    for names, date in ROUNDS.get(job, []):
        order = list(steps)
        asks |= dict.fromkeys([order[order.index(names[0]) - 1], *names[:-1]], date)
        repeats.add(names[0])
    good, done, rounds, answered = True, [], [], False
    for session, step in plan(job, steps):
        if step in repeats and not answered:
            continue  # nobody was asked anything: on to the next step
        if session == step:
            give(job, step, folder)
        (folder / "out" / session).mkdir()
        before = fingerprints(folder)
        stray = {f.name: f.read_bytes() for f in folder.glob("*.md")}
        good, numbers = claude(steps[step].replace("STEP", session), folder, model, saved / session)
        after = fingerprints(folder)
        shutil.copytree(folder / "out" / session, saved / session / "out", dirs_exist_ok=True)
        for f in folder.glob("*.md"):  # a document can end up beside out/ instead of in it, and the judge needs it too
            if f.name != "spec.md" and stray.get(f.name) != f.read_bytes():
                shutil.copy(f, saved / session / "out" / f.name)
        if (folder / "spec.md").exists():
            shutil.copy(folder / "spec.md", saved / session / "spec.md")
        note(results, name, session, good, numbers, [f for f in before if after.get(f) != before[f]]
             + [f for f in stray if f != "spec.md" and (not (folder / f).exists() or (folder / f).read_bytes() != stray[f])])
        done.append(session)
        if not good or session == until:
            break
        if session in asks:
            wrote = [f for f in (folder / "out" / session / n for n in PLAYED[job]["letters"]) if f.exists()]
            answered = False
            if wrote:
                number = len(rounds) + 1
                good, numbers, asked, replies = ask_people(job, asks[session], number, wrote, folder, earlier, model, saved / f"{session}-people")
                note(results, name, f"{session}-people", good, numbers)
                if not good:
                    break
                rounds.append(asked)
                answered = bool(replies)
    shutil.copytree(folder, saved / "folder")
    if asks:
        (saved / "facts.json").write_text(json.dumps(facts(job, rounds), indent=2))
    blind(saved, done, results, name)
    return good


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    written = sorted(d.name[4:] for d in HERE.glob("job-*") if (d / "prompts.md").exists())
    p.add_argument("jobs", nargs="+", type=str.lower, choices=written, metavar="JOB", help=", ".join(written))
    p.add_argument("--sides", default="AB", choices=["A", "B", "P", "AB", "AP", "BP", "ABP"], help="P has the package; job D only")
    p.add_argument("--reps", type=int, default=1)
    p.add_argument("--parallel", type=int, default=4, help="runs side by side")
    p.add_argument("--until", help="stop after this session, such as 1 or 2b")
    p.add_argument("--model", default=MODEL)
    p.add_argument("--dry", action="store_true", help="show what each session would get, and run nothing")
    a = p.parse_args()
    for job in a.jobs:
        by_side = prompts(job)
        if missing := set(a.sides) - set(by_side):
            p.error(f"job {job} has no side {', '.join(sorted(missing))}")
        steps = by_side[a.sides[0]]
        if a.until and a.until not in [n for n, _ in plan(job, steps)]:
            p.error(f"job {job} has no session {a.until}")
        if a.dry:
            for side in a.sides:
                print(f"=== job {job}, side {side}: first prompt\n  {next(iter(by_side[side].values()))}\n")
            for session, step in plan(job, steps):
                with tempfile.TemporaryDirectory() as d:
                    (Path(d) / "in").mkdir()
                    files = give(job, step, Path(d)) if session == step else []
                new = ", ".join(files) or ("what people answered; left out if nothing was asked" if step in [group[0] for group, _ in ROUNDS.get(job, [])] else "nothing")
                print(f"session {session}: new: {new}\n  {steps[step].replace('STEP', session)}\n")
    if a.dry:
        return
    results = ROOT / ".ai-pdlc" / "runs" / f"{datetime.now():%Y%m%d-%H%M%S}-five-jobs"
    results.mkdir(parents=True)
    (results / "totals.tsv").write_text("\t".join(COLUMNS) + "\n")
    with ThreadPoolExecutor(a.parallel) as pool:
        started = [pool.submit(run_job, job, side, rep, a.until, a.model, results)
                   for job in a.jobs for rep in range(1, a.reps + 1) for side in a.sides]
    print(results)
    good = [s.result() for s in started]
    sys.exit(0 if all(good) else 1)


if __name__ == "__main__":
    main()
