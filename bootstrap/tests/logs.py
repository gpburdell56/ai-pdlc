#!/usr/bin/env python3
"""Reads the e2e run's Claude Code session logs: the test harness's one reader.

The session log is the one record of a session. This reads it (and its
subagents' logs), finds the fixed lines the skills write and the facts the log
records anyway, and keeps them as events in a run's trace.jsonl, as events.md
describes. It keeps only the events' fields, never file contents or command
output. A session with no PDLC skill in it adds nothing.

Usage: logs.py extract LOG... --trace F     record these sessions' events in F
       logs.py summary --trace F [--since YYYY-MM-DD]
                                            counts and patterns across the run
       logs.py incidents SESSIONS [--history FILE] [--label TEXT] [--minutes N]
                         [--checks OK/ALL]
                                            blocked calls, scripts written on the fly and
                                            step minutes, and each /build task's minutes and
                                            tokens; --history appends the run's line
       logs.py sizes SESSION...             stated, measured and switched size ("-" if none)
       logs.py timing FOLDER [--last 15]    where the newest sessions spent their time

SESSIONS has one "<step>\t<session log>" line per step (e2e.py writes it).
"""
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

from datetime import datetime
from pathlib import Path

# The reader of the session logs is the package's own (/retro's session_stats.py): one
# reader, so every e2e run tests what /retro runs in a project.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".apm" / "skills" / "retro" / "scripts"))
from session_stats import (DENIED, SIZE, SKILLS, _add_tokens, _iso, _load, _scan, _ts, extract,  # noqa: E402,F401
                           incidents, short, task_costs, tokens)

HERE = Path(__file__).resolve().parent
def read(trace):
    trace = Path(trace)
    if not trace.exists():
        return []
    out = []
    for line in trace.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def record(log, trace):
    """Write a session's events to the trace, replacing any it had; returns how many."""
    events = extract(log)
    session = Path(log).stem
    trace = Path(trace)
    kept = [e for e in read(trace) if e.get("session") != session]
    if not events and len(kept) == len(read(trace)):
        return 0
    trace.parent.mkdir(parents=True, exist_ok=True)
    rows = sorted(kept + events, key=lambda e: e["ts"])
    tmp = trace.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in rows))
    tmp.replace(trace)
    return len(events)


# The e2e run report: incidents, sizes, timing and the history line.

HISTORY_HEADER = ("date\tlabel\tminutes\tchecks\tblocked\tscripts\tstep minutes"
                  "\tstep tokens (output/input/cache reads)\ttask minutes")
def sizes(paths):
    """(stated, measured, switched) over sessions in order, from their trace events;
    None where there is none."""
    stated = measured = switched = None
    for path in paths:
        for e in extract(path):
            if e["event"] == "size.stated" and stated is None:
                stated = e["size"]
            elif e["event"] == "size.switched" and switched is None and e["size"] != stated:
                switched = e["size"]
            elif e["event"] == "size.measured":
                measured = e["size"]
    return stated, measured, switched


def total_checks(checks, results):
    """The run's checks (OK/ALL from e2e.py) plus this report's own."""
    ok, _, total = (checks or "0/0").partition("/")
    ok, total = int(ok) + sum(results), int(total) + len(results)
    return f"{ok}/{total}" if checks else "-"


def report(sessions_file, history=None, label="", minutes="", checks=""):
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
    for s, _, i in steps:
        for b in (i or {}).get("blocked", []):
            print(f"         {s} blocked {b}")
    took = [(s, i["minutes"]) for s, _, i in steps if i]
    print("  step minutes: " + ", ".join(f"{s} {m:.1f}m" for s, m in took))
    tasks = [(s, task_costs(p)) for s, p, i in steps if i]
    tasks = [(s, ts) for s, ts in tasks if ts]
    if tasks:
        print("  build tasks (minutes, output tokens): " + "; ".join(
            f"{s}: " + ", ".join(f"{t['task']} {t['minutes']:.1f}m "
                                 f"{short(t['tokens']['output']) if t['tokens'] else '-'}" for t in ts)
            for s, ts in tasks))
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
            ",".join(f"{s}:{step_tokens(p)}" for s, p, i in steps if i) or "-",
            ";".join(f"{s}:" + ",".join(f"{'rest' if t['task'] == 'after the tasks' else t['task']}={t['minutes']:.1f}"
                                         for t in ts) for s, ts in tasks) or "-",
        ])
        old = Path(history).read_text().splitlines() if os.path.exists(history) else []
        if old and old[0] != HISTORY_HEADER and old[0].startswith("date\t"):
            old[0] = HISTORY_HEADER  # a column was added: the older rows just lack it
        Path(history).write_text("\n".join((old or [HISTORY_HEADER]) + [row]) + "\n")


def step_tokens(path):
    """output/input/cache reads for one step's session; input includes cache writes."""
    t = tokens(path)
    if not t:
        return "-"
    return "/".join(short(n) for n in (t["output"], t["input"] + t["cache_write"], t["cache_read"]))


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
    events = _load(path)
    pending, tools, counts, slow = {}, defaultdict(float), defaultdict(int), []
    out_tokens = denied = errors = 0
    for d in events:
        t, content = _ts(d["timestamp"]), d.get("message", {}).get("content")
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
    wall = _ts(events[-1]["timestamp"]) - _ts(events[0]["timestamp"]) if events else 0
    return dict(events=events, wall=wall, tools=tools, counts=counts, slow=slow,
                out=out_tokens, denied=denied, errors=errors)


def timing(folder, last=15):
    """Where the newest sessions in a Claude Code project folder spent their time."""
    sessions = [p for p in glob.glob(os.path.join(folder, "*.jsonl")) if _load(p)]
    sessions = sorted(sessions, key=lambda p: _ts(_load(p)[0]["timestamp"]))[-last:]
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
        for s in sorted(glob.glob(os.path.join(folder, sid, "subagents", "*.jsonl"))):
            sr = analyse(s)
            meta = s[:-6] + ".meta.json"
            kind = json._load(open(meta)).get("agentType", "?") if os.path.exists(meta) else "?"
            print(f"   subagent {kind}: wall={sr['wall']/60:.1f}m out_tokens={sr['out']}")
    print(f"\nTOTAL wall {total/60:.1f}m  tools {tool_total/60:.1f}m  model~{(total-tool_total)/60:.1f}m"
          f"  denied {denied_total}  ({len(sessions)} sessions)")


def _runs(events):
    """Each skill run's events: [(run event, [its events])]"""
    runs = []
    for e in events:
        if e["event"] == "skill.run":
            runs.append((e, [e]))
        elif runs and e["session"] == runs[-1][0]["session"]:
            runs[-1][1].append(e)
    return runs


def _per(tokens, unit):
    n = len(tokens)
    avg = {k: sum(t[k] for t in tokens) / n for k in tokens[0]}
    return (f"{short(avg['output'])} output, {short(avg['input'] + avg['cache_write'])} input, "
            f"{short(avg['cache_read'])} cache reads per {unit} ({n} {unit}{'s' * (n != 1)})")


def _since(events, since):
    return [e for e in events if not since or e["ts"][:10] >= since]


def summary(events, since=None):
    events = _since(events, since)
    runs = _runs(events)
    if not runs:
        return "No PDLC skill runs in the trace" + (f" since {since}." if since else ".")
    lines = ["## Trace summary" + (f" since {since}" if since else ""), "",
             f"From {len(runs)} skill runs in {len({r['session'] for r, _ in runs})} sessions "
             f"({events[0]['ts'][:10]} to {events[-1]['ts'][:10]}).", "", "**Skill runs**"]
    by_skill = defaultdict(list)
    for r, _ in runs:
        by_skill[r["skill"]].append(r.get("minutes") or 0)
    for s, mins in by_skill.items():
        lines.append(f"- /{s}: {len(mins)} run{'s' * (len(mins) != 1)}, {sum(mins):g} min")

    lines += ["", "**Tokens** (averages; input includes cache writes, cache reads cost far less)"]
    per_skill, per_agent = defaultdict(list), defaultdict(list)
    for r, evs in runs:
        if r.get("tokens"):
            per_skill[r["skill"]].append(r["tokens"])
        for e in evs:
            if e["event"] == "review" and e.get("tokens"):
                per_agent[e["agent"]].append(e["tokens"])
    lines += [f"- /{s}: {_per(t, 'run')}" for s, t in per_skill.items()]
    lines += [f"- {a}: {_per(t, 'round')}" for a, t in per_agent.items()]
    if not per_skill:
        lines.append("- not recorded")

    lines += ["", "**Changes** (match these branches to the records in git)"]
    branches = defaultdict(list)
    for r, _ in runs:
        if r.get("branch") and "/" + r["skill"] not in branches[r["branch"]]:
            branches[r["branch"]].append("/" + r["skill"])
    lines += [f"- {b}: {', '.join(s)}" for b, s in branches.items()] or ["- no branch recorded"]
    count = Counter(e["event"] for e in events)
    lines.append(f"- Plans committed: {count['plan.committed']}; builds recorded: {count['build.recorded']}")
    lines.append(f"- Findings noted: {count['finding']} (the retros list those filed)")

    lines += ["", "**Sizes**"]
    spec = [evs for r, evs in runs if r["skill"] == "spec"]
    pairs = []
    for evs in spec:
        st = next((e["size"] for e in evs if e["event"] == "size.stated"), None)
        me = [e["size"] for e in evs if e["event"] == "size.measured"]
        sw = any(e["event"] == "size.switched" for e in evs)
        if st and me:
            pairs.append((st, me[-1], sw))
    order = ["wording", "small", "full"]
    lines.append(f"- Stated size matched the measure: {sum(s == m for s, m, _ in pairs)} of {len(pairs)}")
    larger = [(s, m, sw) for s, m, sw in pairs if order.index(m) > order.index(s)]
    if larger:
        lines.append(f"- Measured larger than stated: {len(larger)} (switched to the larger process: "
                     f"{sum(sw for *_, sw in larger)})")

    lines += ["", "**Reviews**"]
    agents = defaultdict(lambda: {"runs": set(), "rounds": 0, "blockers": Counter()})
    for i, (r, evs) in enumerate(runs):
        for e in evs:
            if e["event"] == "review":
                a = agents[e["agent"]]
                a["runs"].add(i)
                a["rounds"] += 1
                a["blockers"].update(e.get("blockers") or {})
    for name, a in agents.items():
        b = ", ".join(f"{k} ×{v}" for k, v in a["blockers"].most_common()) or "none"
        n = len(a["runs"])
        lines.append(f"- {name}: {n} run{'s' * (n != 1)}, {a['rounds']} round{'s' * (a['rounds'] != 1)}; BLOCKERs: {b}")
    if not agents:
        lines.append("- none")

    lines += ["", "**Test first**"]
    red = passed = broken = never = 0
    for r, evs in runs:
        seen = {}
        for e in evs:
            if e["event"] in ("test.red", "test.passed-at-once"):
                seen[e["criterion"]] = e["event"]
                broken += bool(e.get("broken"))
            elif e["event"] == "test.green":
                kind = seen.get(e["criterion"])
                red += kind == "test.red"
                passed += kind == "test.passed-at-once"
                never += kind is None
    total = red + passed + never
    lines.append(f"- Tests seen failing before passing: {red} of {total}; passed at once: {passed} "
                 f"(seen failing with the code broken: {broken}); never seen failing: {never}")

    lines += ["", "**Files read** (what each Read returned, the runs' subagents included)"]
    reads = [e for e in events if e["event"] == "file.read"]
    if reads:
        partial = sum(bool(e.get("partial")) for e in reads)
        lines.append(f"- {short(sum(e['chars'] for e in reads))} chars in {len(reads)} reads, "
                     f"{partial} of them partial (offset or limit)")
        by_file = defaultdict(list)
        for e in reads:
            by_file[e["file"]].append(e)
        top = sorted(by_file.items(), key=lambda kv: -sum(e["chars"] for e in kv[1]))[:15]
        for name, evs in top:
            n, p = len(evs), sum(bool(e.get("partial")) for e in evs)
            who = Counter(e.get("agent") or "/" + e["skill"] for e in evs)
            lines.append(f"- {name}: {n} read{'s' * (n != 1)}, {short(sum(e['chars'] for e in evs))} chars"
                         + (f", {p} partial" if p else "")
                         + " (" + ", ".join(f"{k} {v}" for k, v in sorted(who.items(), key=lambda kv: (-kv[1], kv[0]))) + ")")
    else:
        lines.append("- none")

    lines += ["", "**Incidents**"]
    blocked = [e for e in events if e["event"] == "blocked"]
    scripts = Counter(e["file"] for e in events if e["event"] == "script.written")
    lines.append(f"- Blocked tool calls: {len(blocked)}")
    lines.append("- Scripts written on the fly: " + (", ".join(
        f"{n} ×{c}" if c > 1 else n for n, c in sorted(scripts.items())) or "none"))
    return "\n".join(lines)


def _arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[1], argv[2:]
    if cmd in ("extract", "summary") and not _arg(rest, "--trace"):
        print("needs --trace FILE", file=sys.stderr)
        return 2
    trace = Path(_arg(rest, "--trace", "-"))
    since = _arg(rest, "--since")
    if cmd == "extract":
        logs = [a for i, a in enumerate(rest) if not a.startswith("--") and (i == 0 or rest[i - 1] != "--trace")]
        for log in logs:
            print(f"{log}: {record(log, trace)} events")
        return 0
    if cmd == "incidents":
        report(rest[0], _arg(rest, "--history"), _arg(rest, "--label", ""), _arg(rest, "--minutes", ""),
               _arg(rest, "--checks", ""))
        return 0
    if cmd == "sizes":
        print(" ".join(x or "-" for x in sizes(rest)))
        return 0
    if cmd == "timing":
        timing(rest[0], int(_arg(rest, "--last", 15)))
        return 0
    if cmd == "summary":
        print(summary(read(trace), since))
        return 0
    print(f"unknown command {cmd}\n{__doc__}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
