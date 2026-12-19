#!/usr/bin/env python3
"""Where an e2e run's time went, read from Claude Code's session logs.

Each headless step of tests/e2e.sh is one session, saved as a .jsonl file under
~/.claude/projects/<clone path with / replaced by ->/. Runs that used the same
clone path share that folder, so --last picks the newest sessions.

Usage: tests/e2e_timing.py FOLDER [--last 15]
       tests/e2e_timing.py --incidents SESSIONS [--history FILE] [--label TEXT]
                           [--minutes N] [--checks OK/ALL] [--budgets SCENARIOS_DIR]
       tests/e2e_timing.py --sizes SESSION...

--incidents reads SESSIONS, one "<step>\t<session log>" line per step (tests/e2e.sh
writes it), and reports the incidents that slow a run down: tool calls the
headless allowlist blocked, and scripts a step wrote on the fly (outside the
project, or as a hidden file in it). A script that turns up in run after run is
a candidate for a script the package ships. It also prints each step's wall time.
--budgets reads each scenario's budget from tests/scenarios/*.md and checks the
scenarios that ran: the sum of their steps' session minutes (steps are named
<scenario>.<step> in SESSIONS).
--sizes reads the sessions of one scenario's /spec steps and prints three words:
the size the first size line stated, the size check_specs.py --size last
measured, and the size of a later size line that differs from the first (the
switch to a larger process), each "-" if there is none.
--history appends one line for the run to FILE: its total minutes and checks
passed (as e2e.sh passes them), each step's minutes, and the incidents, so
patterns across runs show up.
"""
import argparse
import glob
import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime

import scenarios  # tests/scenarios.py, next to this file
from selection import SIZE_LINE  # the size line, as the pdlc rule defines it

MEASURED = re.compile(r"^SIZE (wording|small|full)$", re.M)

DENIED = re.compile(r"approval|permission|can.t be checked|general rule")
SCRIPT_FILE = re.compile(r"\.(py|sh)$")
REDIRECT = re.compile(r"(?:>|\btee\s+(?:-a\s+)?)\s*([^\s;|&<>]+\.(?:py|sh))\b")
HISTORY_HEADER = "date\tlabel\tminutes\tchecks\tblocked\tscripts\tstep minutes"


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def load(path):
    out = []
    with open(path) as f:
        lines = f.readlines()
    for line in lines:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if "timestamp" in d and d.get("type") in ("user", "assistant"):
            out.append(d)
    return out


def incidents(path):
    """The blocked tool calls (each counted once) and the scripts a session wrote."""
    events = load(path)
    cwd = next((d["cwd"] for d in events if d.get("cwd")), "")
    calls, blocked, scripts = {}, [], []

    def script(p):
        inside = not p.startswith("/") or (cwd and p.startswith(cwd.rstrip("/") + "/"))
        name = os.path.basename(p)
        if SCRIPT_FILE.search(name) and (not inside or name.startswith(".")) and name not in scripts:
            scripts.append(name)

    for d in events:
        content = d.get("message", {}).get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if b.get("type") == "tool_use":
                i = b.get("input", {})
                calls[b["id"]] = (b["name"], str(i.get("command") or i.get("file_path") or ""))
                if b["name"] in ("Write", "Edit") and i.get("file_path"):
                    script(i["file_path"])
                elif b["name"] == "Bash":
                    for p in REDIRECT.findall(str(i.get("command", ""))):
                        script(p)
            elif b.get("type") == "tool_result" and b.get("is_error") and b.get("tool_use_id") in calls:
                r = b["content"] if isinstance(b["content"], str) else json.dumps(b["content"])
                if DENIED.search(r):
                    name, label = calls.pop(b["tool_use_id"])
                    blocked.append(f"{name}: {label.splitlines()[0][:80] if label else ''}")
    times = [ts(d["timestamp"]) for d in events]
    minutes = (max(times) - min(times)) / 60 if times else 0.0
    return {"blocked": blocked, "scripts": scripts, "minutes": minutes}


def sizes(paths):
    """(stated, measured, switched) over sessions in order; None where there is none."""
    stated = measured = switched = None
    for path in paths:
        for d in load(path):
            content = d.get("message", {}).get("content")
            for b in content if isinstance(content, list) else []:
                if d["type"] == "assistant" and b.get("type") == "text":
                    for m in SIZE_LINE.finditer(b.get("text", "")):
                        if stated is None:
                            stated = m.group(1)
                        elif m.group(1) != stated and switched is None:
                            switched = m.group(1)
                elif b.get("type") == "tool_result":
                    r = b["content"] if isinstance(b["content"], str) else json.dumps(b["content"])
                    found = MEASURED.findall(r)
                    measured = found[-1] if found else measured
    return stated, measured, switched


def total_checks(checks, results):
    """The run's checks (OK/ALL from e2e.sh) plus this report's own."""
    ok, _, total = (checks or "0/0").partition("/")
    ok, total = int(ok) + sum(results), int(total) + len(results)
    return f"{ok}/{total}" if checks else "-"


def budgets(folder):
    """(scenario, minutes) for each scenario that sets a budget."""
    return [(n, float(sc["budget"])) for n, sc in scenarios.load(folder).items() if sc.get("budget")]


def report(sessions_file, history=None, label="", minutes="", checks="", budget_file=None):
    steps = []
    with open(sessions_file) as f:
        lines = f.readlines()
    for line in lines:
        if line.strip():
            step, path = line.rstrip("\n").split("\t", 1)
            steps.append((step, path, incidents(path) if os.path.exists(path) else None))
    blocked = {s: len(i["blocked"]) for s, _, i in steps if i and i["blocked"]}
    detail = ", ".join(f"{s}: {n}" for s, n in blocked.items())
    print(f"  {'MISS' if blocked else 'ok  '} no tool call was blocked" + (f" ({detail})" if blocked else ""))
    results = [not blocked]
    for name, limit in budgets(budget_file) if budget_file else []:
        mins = [i["minutes"] for s, _, i in steps if i and s.split(".")[0] == name]
        if not mins:
            continue  # this scenario didn't run
        took = sum(mins)
        results.append(took <= limit)
        print(f"  {'ok  ' if took <= limit else 'MISS'} time budget: {name} ({took:.1f}m of {limit:g}m)")
    for s, _, i in steps:
        for b in (i or {}).get("blocked", []):
            print(f"         {s} blocked {b}")
    took = [(s, i["minutes"]) for s, _, i in steps if i]
    print("  step minutes: " + ", ".join(f"{s} {m:.1f}m" for s, m in took))
    print("  scripts written on the fly (one that recurs across runs is a candidate for a packaged script):")
    for s, path, i in steps:
        if i is None:
            print(f"     {s}: no session log at {path}")
        else:
            print(f"     {s}: {', '.join(sorted(i['scripts'])) or 'none'}")
    if history:
        counts = Counter(n for _, _, i in steps if i for n in i["scripts"])
        row = "\t".join([
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            label,
            minutes or "-",
            total_checks(checks, results),
            ",".join(f"{s}:{n}" for s, n in blocked.items()) or "0",
            ", ".join(f"{n} x{c}" if c > 1 else n for n, c in sorted(counts.items())) or "-",
            ",".join(f"{s}:{m:.1f}" for s, m in took) or "-",
        ])
        new = not os.path.exists(history) or os.path.getsize(history) == 0
        with open(history, "a") as f:
            f.write((HISTORY_HEADER + "\n" if new else "") + row + "\n")


def step_name(events):
    for d in events:
        if d["type"] != "user":
            continue
        c = d["message"].get("content")
        text = c if isinstance(c, str) else next((b.get("text", "") for b in c if b.get("type") == "text"), "")
        name = re.search(r"<command-name>(/\w+)", text)
        args = re.search(r"<command-args>(.{0,40})", text)
        return f"{name.group(1) if name else text[:20]} {args.group(1) if args else ''}".strip()
    return "?"


def analyse(path):
    events = load(path)
    pending, tools, counts, slow = {}, defaultdict(float), defaultdict(int), []
    out_tokens = denied = errors = 0
    for d in events:
        t, content = ts(d["timestamp"]), d.get("message", {}).get("content")
        if not isinstance(content, list):
            continue
        if d["type"] == "assistant":
            out_tokens += (d["message"].get("usage") or {}).get("output_tokens", 0)
            for b in content:
                if b.get("type") == "tool_use":
                    i = b.get("input", {})
                    label = str(i.get("command") or i.get("description") or i.get("file_path") or "")[:90]
                    pending[b["id"]] = (b["name"], t, label)
            continue
        for b in content:
            if b.get("type") != "tool_result" or b.get("tool_use_id") not in pending:
                continue
            name, start, label = pending.pop(b["tool_use_id"])
            key = name
            if name == "Bash":
                w = label.split()
                key = "Bash:" + " ".join(w[:2] if w and w[0] in ("git", "gh", "python3", "timeout") else w[:1])
            tools[key] += t - start
            counts[key] += 1
            slow.append((t - start, name, label))
            if b.get("is_error"):
                r = b["content"] if isinstance(b["content"], str) else json.dumps(b["content"])
                if DENIED.search(r):
                    denied += 1
                else:
                    errors += 1
    wall = ts(events[-1]["timestamp"]) - ts(events[0]["timestamp"]) if events else 0
    return dict(events=events, wall=wall, tools=tools, counts=counts, slow=slow,
                out=out_tokens, denied=denied, errors=errors)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?")
    ap.add_argument("--last", type=int, default=15, help="newest sessions to read (default 15, one full run)")
    ap.add_argument("--incidents", metavar="SESSIONS", help="report blocked calls and scripts for these sessions")
    ap.add_argument("--history", metavar="FILE", help="with --incidents: append one line for this run to FILE")
    ap.add_argument("--label", default="", help="with --history: what this run was (commit, steps)")
    ap.add_argument("--minutes", default="", help="with --history: the run's total minutes")
    ap.add_argument("--checks", default="", help="with --history: checks passed, as OK/ALL")
    ap.add_argument("--sizes", nargs="+", metavar="SESSION", help="stated, measured and switched size")
    ap.add_argument("--budgets", metavar="E2E_MD", help="with --incidents: check each scenario's time budget")
    a = ap.parse_args()
    if a.incidents:
        return report(a.incidents, a.history, a.label, a.minutes, a.checks, a.budgets)
    if a.sizes:
        print(" ".join(x or "-" for x in sizes(a.sizes)))
        return 0
    if not a.folder:
        ap.error("give a session log FOLDER, or --incidents SESSIONS")
    sessions = [p for p in glob.glob(os.path.join(a.folder, "*.jsonl")) if load(p)]
    sessions = sorted(sessions, key=lambda p: ts(load(p)[0]["timestamp"]))[-a.last:]
    total = tool_total = denied_total = 0
    for p in sessions:
        r = analyse(p)
        tool_sum = sum(r["tools"].values())
        total += r["wall"]; tool_total += tool_sum; denied_total += r["denied"]
        print(f"\n### {step_name(r['events'])}  wall={r['wall']/60:.1f}m  tools={tool_sum/60:.1f}m"
              f"  model~{(r['wall']-tool_sum)/60:.1f}m  out_tokens={r['out']}"
              f"  denied={r['denied']} errors={r['errors']}")
        for k, v in sorted(r["tools"].items(), key=lambda kv: -kv[1])[:5]:
            print(f"   {k:28s} {v:6.0f}s  x{r['counts'][k]}")
        for dur, name, label in sorted(r["slow"], reverse=True)[:3]:
            if dur > 20:
                print(f"     slow {dur:5.0f}s {name}: {label}")
        sid = os.path.basename(p)[:-6]
        for s in sorted(glob.glob(os.path.join(a.folder, sid, "subagents", "*.jsonl"))):
            sr = analyse(s)
            meta = s[:-6] + ".meta.json"
            kind = json.load(open(meta)).get("agentType", "?") if os.path.exists(meta) else "?"
            print(f"   subagent {kind}: wall={sr['wall']/60:.1f}m out_tokens={sr['out']}")
    print(f"\nTOTAL wall {total/60:.1f}m  tools {tool_total/60:.1f}m  model~{(total-tool_total)/60:.1f}m"
          f"  denied {denied_total}  ({len(sessions)} sessions)")


if __name__ == "__main__":
    main()
