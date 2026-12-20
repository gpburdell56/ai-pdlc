#!/usr/bin/env python3
"""Reads the e2e run's Claude Code session logs: the test harness's one reader.

The session log is the one record of a session. This reads it (and its
subagents' logs), finds the fixed lines the skills write and the facts the log
records anyway, and keeps them as events in a run's trace.jsonl, as events.md
describes. It keeps only the events' fields, never file contents or command
output. A session with no PDLC skill in it adds nothing.

Usage: logs.py extract LOG... --trace F     record these sessions' events in F
       logs.py check --trace F [--since YYYY-MM-DD] [--session ID...]
                                            each skill run against the events its
                                            path requires; exit 1 if any are missing
       logs.py summary --trace F [--since YYYY-MM-DD]
                                            counts and patterns across the run
       logs.py incidents SESSIONS [--history FILE] [--label TEXT] [--minutes N]
                         [--checks OK/ALL] [--budgets SCENARIOS_DIR]
                                            blocked calls, scripts written on the fly,
                                            step minutes, each scenario against its
                                            budget; --history appends the run's line
       logs.py sizes SESSION...             stated, measured and switched size ("-" if none)
       logs.py timing FOLDER [--last 15]    where the newest sessions spent their time

SESSIONS has one "<step>\t<session log>" line per step (e2e.sh writes it).
"""
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

import scenarios  # tests/scenarios.py, next to this file
from datetime import datetime
from pathlib import Path

# /build's Red: and Green: lines are read as check_specs.py --test-first reads them.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".apm" / "skills" / "spec" / "scripts"))
from check_specs import test_lines  # noqa: E402

HERE = Path(__file__).resolve().parent
EVENTS_MD = HERE / "events.md"
SKILLS = {"bootstrap", "idea", "spec", "build", "retro"}

# The fixed lines (events.md). Each starts its line, after any list marker.
LEAD = r"^[^A-Za-z\n]*"
SIZE = re.compile(LEAD + r"Size: (wording|small|full)\b(?:\s*\(was (wording|small|full)\))?\s*(?:[—–-]+\s*)?(.*)$", re.M)
WORKAROUND = re.compile(LEAD + r"Workaround: (.+?)\s*$", re.M)
FINDING = re.compile(LEAD + r"Finding: (.+?)\s*$", re.M)
# The Plan: line of /spec's commit message (the plan it adds) and of /build's record (removed).
PLAN = re.compile(r"(?<![\w-])Plan: (removed )?(specs/plans/[\w.-]+\.md)")
MSG_FILE = re.compile(r"(?:\s-F|--file)[ =]['\"]?([^\s'\";&|]+)")
# What the log records anyway.
COMMAND = re.compile(r"<command-name>/([\w-]+)</command-name>(?:.*?<command-args>(.*?)</command-args>)?", re.S)
MEASURED = re.compile(r"^SIZE (wording|small|full)$", re.M)
# The reasons are the indented list right under the SIZE line, not later output of a chained command.
REASONS = re.compile(r"^SIZE (?:wording|small|full)\n((?:[ \t]+- .+\n?)*)", re.M)
REASON = re.compile(r"^\s+- (.+)$", re.M)
# A resumed subagent (SendMessage) reports back in a task notification, not a tool result.
NOTIFICATION = re.compile(r"<task-notification>.*?<task-id>([^<]+)</task-id>.*?<result>(.*?)</result>", re.S)
BLOCKER = re.compile(r"^\s*BLOCKER (\S+)", re.M)
VERDICT = re.compile(r"VERDICT: (.+)")
# Claude Code's own wording when it refuses a tool call (not a command's own errors).
DENIED = re.compile(r"requires? approval|Permission to use \w+ has been denied|can.t be checked before it runs"
                    r"|general rule")
SCRIPT_FILE = re.compile(r"\.(py|sh)$")
REDIRECT = re.compile(r"(?:>|\btee\s+(?:-a\s+)?)\s*([^\s;|&<>]+\.(?:py|sh))\b")


def _ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def _iso(t):
    return datetime.fromtimestamp(t).astimezone().isoformat(timespec="seconds")


def _text(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content or [])


def _load(path):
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


def _clean(test):
    return test.strip().strip("`").strip()


def _findings(message):
    """The items under a record's Findings: line, without "none"."""
    m = re.search(r"^Findings:[ \t]*\n((?:[ \t]*- .*\n?)*)", message, re.M)
    items = re.findall(r"^[ \t]*- (.+)$", m.group(1), re.M) if m else []
    return len([x for x in items if x.strip().lower() not in ("none", "<none>")])


TOKENS = {"input": "input_tokens", "cache_write": "cache_creation_input_tokens",
          "cache_read": "cache_read_input_tokens", "output": "output_tokens"}


def _add_tokens(total, usage):
    total = total or dict.fromkeys(TOKENS, 0)
    for k, v in usage.items():
        total[k] += v
    return total


def _scan(path, agent=None):
    """(time, event) pairs from one log, in order; skill.run carries no minutes yet.
    Each message's token usage is an internal _usage event, counted once: Claude Code
    repeats a message's usage on every entry it writes for it."""
    events, calls, written, seen, reviewers = [], {}, {}, set(), {}
    cwd = ""

    def add(t, event, source, **fields):
        events.append((t, dict(event=event, source=source, **fields, **({"agent": agent} if agent else {}))))

    def review(t, name, result, tid):
        v = VERDICT.findall(result)
        verdict = ("ready" if v[-1].strip().lower().startswith("ready") else "changes needed") if v else None
        add(t, "review", "log", agent_name=name, verdict=verdict, _tid=tid, _time=t,
            blockers=dict(Counter(r.split(":")[0] for r in BLOCKER.findall(result))))

    def script(t, p):
        inside = not p.startswith("/") or (cwd and p.startswith(cwd.rstrip("/") + "/"))
        name = os.path.basename(p)
        if SCRIPT_FILE.search(name) and (not inside or name.startswith(".")):
            add(t, "script.written", "log", file=name)

    for d in _load(path):
        t, content = _ts(d["timestamp"]), d.get("message", {}).get("content")
        cwd = cwd or d.get("cwd", "")
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        if d["type"] == "assistant" and isinstance(msg.get("usage"), dict):
            key = msg.get("id") or d.get("uuid")
            if key not in seen:
                seen.add(key)
                add(t, "_usage", "log", _u={k: int(msg["usage"].get(v) or 0) for k, v in TOKENS.items()})
        if d["type"] == "user" and agent is None:
            m = COMMAND.search(_text(content) if isinstance(content, str) else "".join(
                b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"))
            if m and m.group(1) in SKILLS:
                add(t, "skill.run", "log", skill=m.group(1), arguments=(m.group(2) or "").strip()[:60],
                    branch=d.get("gitBranch") or None)
        if d["type"] == "user" and agent is None and isinstance(content, str):
            for m in NOTIFICATION.finditer(content):
                if m.group(1).strip() in reviewers:
                    name, tid = reviewers[m.group(1).strip()]
                    review(t, name, m.group(2), tid)
        if not isinstance(content, list):
            continue
        for b in content:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text" and d["type"] == "assistant" and agent is None:
                text = b.get("text", "")
                for m in SIZE.finditer(text):
                    add(t, "size.line", "line", size=m.group(1), was=m.group(2), why=m.group(3).strip())
                for m in WORKAROUND.finditer(text):
                    add(t, "workaround", "line", text=m.group(1))
                for m in FINDING.finditer(text):
                    add(t, "finding", "line", text=m.group(1))
            elif b.get("type") == "tool_use":
                i = b.get("input", {}) or {}
                calls[b.get("id")] = (b.get("name"), i)
                if b.get("name") in ("Write", "Edit") and i.get("file_path"):
                    script(t, i["file_path"])
                if b.get("name") == "Write" and i.get("file_path"):
                    written[i["file_path"]] = str(i.get("content", ""))  # for git commit -F
                elif b.get("name") == "Bash":
                    for p in REDIRECT.findall(str(i.get("command", ""))):
                        script(t, p)
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                name, i = calls.pop(b["tool_use_id"])
                result = _text(b.get("content"))
                command = str(i.get("command", ""))
                if b.get("is_error"):
                    if DENIED.search(result):
                        label = command or str(i.get("file_path") or "")
                        add(t, "blocked", "log", tool=name, command=label.splitlines()[0][:80] if label else "")
                    continue
                if agent is not None:
                    continue
                if name == "Bash":
                    # One command may both measure and commit: each is read on its own.
                    if "check_specs.py" in command and "--size" in command:
                        found = MEASURED.findall(result)
                        if found:
                            block = REASONS.findall(result)
                            add(t, "size.measured", "log", size=found[-1],
                                reasons=REASON.findall(block[-1]) if block else [])
                    if re.search(r"\bgit commit\b", command):
                        f = MSG_FILE.search(command)
                        message = command + "\n" + (written.get(f.group(1), "") if f else "")
                        m = PLAN.search(message)
                        if m and m.group(1):
                            add(t, "build.recorded", "log", plan=m.group(2), findings=_findings(message))
                        elif m:
                            add(t, "plan.committed", "log", plan=m.group(2))
                elif name in ("Edit", "Write") and "/specs/plans/" in "/" + str(i.get("file_path", "")).lstrip("/"):
                    # The Red: and Green: lines this edit adds under the plan's tasks.
                    old = set(str(i.get("old_string", "")).splitlines())
                    added = "\n".join(l for l in str(i.get("new_string", i.get("content", ""))).splitlines()
                                      if l not in old)
                    for line in test_lines(added):
                        kind = {"red": "test.red", "once": "test.passed-at-once", "green": "test.green"}[line["kind"]]
                        extra = {k: line[k] for k in ("reason", "broken") if k in line}
                        add(t, kind, "plan", criterion=line["criterion"], test=_clean(line["test"]), **extra)
                    boxes = (str(i.get("new_string", "")).lower().count("[x]")
                             - str(i.get("old_string", "")).lower().count("[x]"))
                    if boxes > 0:
                        plan = str(i["file_path"])
                        plan = "specs/plans/" + plan.split("/specs/plans/", 1)[-1] if "/specs/plans/" in plan else plan
                        add(t, "task.ticked", "log", plan=plan, boxes=boxes)
                elif name in ("Agent", "Task") and str(i.get("subagent_type", "")).endswith("-reviewer"):
                    review(t, i["subagent_type"], result, b["tool_use_id"])
                    agent_id = (d.get("toolUseResult") or {}).get("agentId") if isinstance(
                        d.get("toolUseResult"), dict) else None
                    if agent_id:
                        reviewers[agent_id] = (i["subagent_type"], b["tool_use_id"])
    return events


def tokens(log):
    """A whole session's tokens, its subagents' included, each message counted once; None if unrecorded."""
    log = Path(log)
    sub = log.with_suffix("") / "subagents"
    total = None
    for p in [log] + (sorted(sub.glob("*.jsonl")) if sub.is_dir() else []):
        for _, e in _scan(p, agent="sub" if p != log else None):
            if e["event"] == "_usage":
                total = _add_tokens(total, e["_u"])
    return total


def extract(log):
    """The events of one session, in order, from its log and its subagents' logs."""
    log = Path(log)
    session = log.stem
    found = _scan(log)
    sub = log.with_suffix("") / "subagents"
    for p in sorted(sub.glob("*.jsonl")) if sub.is_dir() else []:
        meta = p.with_suffix(".meta.json")
        try:
            info = json.loads(meta.read_text()) if meta.exists() else {}
        except ValueError:
            info = {}
        found += [(t, {**e, "_sub": info.get("toolUseId")} if e["event"] == "_usage" else e)
                  for t, e in _scan(p, agent=info.get("agentType", "agent"))]
    found.sort(key=lambda x: x[0])
    if not any(e["event"] == "skill.run" for _, e in found):
        return []
    times = [_ts(d["timestamp"]) for d in _load(log)]
    end = max([t for t, _ in found] + times)
    out, skill, run, rounds, size, usage = [], None, None, Counter(), None, []
    for t, e in found:
        if e["event"] == "_usage":
            # A subagent's tokens count for the run it ran in, and for its review below.
            if run:
                run["tokens"] = _add_tokens(run.get("tokens"), e["_u"])
            if e.get("_sub"):
                usage.append((t, e["_sub"], e["_u"]))
            continue
        if e["event"] == "skill.run":
            if run:
                run["minutes"] = round((t - run["_t"]) / 60, 1)
            skill, rounds, size = e["skill"], Counter(), None
            run = e
            e["_t"] = t
        elif skill is None:
            continue
        if e["event"] == "size.line":
            if size is None or e["was"]:
                e["event"] = "size.stated" if size is None and not e["was"] else "size.switched"
                if e["event"] == "size.switched":
                    e["was"] = e["was"] or size
            elif e["size"] != size:
                e["event"], e["was"] = "size.switched", size
            else:
                continue
            if e["event"] == "size.stated":
                del e["was"]
            size = e["size"]
        if e["event"] == "review":
            e["agent"] = e.pop("agent_name")
            rounds[e["agent"]] += 1
            e["round"] = rounds[e["agent"]]
        e.update(ts=_iso(t), session=session, skill=skill)
        out.append(e)
    if run:
        run["minutes"] = round((end - run["_t"]) / 60, 1)
    # A reviewer's tokens go to the round they were spent in: those after its previous round's report.
    last = {}
    for e in out:
        e.pop("_t", None)
        tid, when = e.pop("_tid", None), e.pop("_time", None)
        if e["event"] == "review" and tid:
            spent = None
            for ut, sub, u in usage:
                if sub == tid and last.get(tid, float("-inf")) < ut <= when:
                    spent = _add_tokens(spent, u)
            last[tid] = when
            if spent:
                e["tokens"] = spent
    keys = ["ts", "session", "skill", "event"]
    return [{**{k: e[k] for k in keys}, **{k: v for k, v in e.items() if k not in keys}} for e in out]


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
                  "\tstep tokens (output/input/cache reads)")


def incidents(path):
    """The blocked tool calls (each counted once), the scripts a session wrote, and its minutes."""
    found = [e for _, e in _scan(path)]
    blocked = [f"{e['tool']}: {e['command']}" for e in found if e["event"] == "blocked"]
    scripts = list(dict.fromkeys(e["file"] for e in found if e["event"] == "script.written"))
    times = [_ts(d["timestamp"]) for d in _load(path)]
    minutes = (max(times) - min(times)) / 60 if times else 0.0
    return {"blocked": blocked, "scripts": scripts, "minutes": minutes}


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
            ",".join(f"{s}:{step_tokens(p)}" for s, p, i in steps if i) or "-",
        ])
        new = not os.path.exists(history) or os.path.getsize(history) == 0
        with open(history, "a") as f:
            f.write((HISTORY_HEADER + "\n" if new else "") + row + "\n")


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


# Checking against Required events in events.md.

def required(text=None):
    """{(path, skill): {"steps": [[alternatives]...], "per task": [[alternatives]...]}}"""
    text = text if text is not None else EVENTS_MD.read_text()
    m = re.search(r"^## Required events\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    out = {}
    for line in (m.group(1) if m else "").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or not cells[1].startswith("/"):
            continue
        steps, per_task = [], []
        for part in cells[2].split(";"):
            part = part.strip()
            target = steps
            if "per task:" in part:
                before, part = part.split("per task:", 1)
                steps += [re.findall(r"`([^`]+)`", x) for x in re.split(r"→|,", before) if "`" in x]
                target = per_task
            part = re.sub(r"^then\s+", "", part)
            target += [re.findall(r"`([^`]+)`", x) for x in re.split(r"→|,", part) if "`" in x]
        out[(cells[0], cells[1].lstrip("/"))] = {"steps": steps, "per task": per_task}
    return out


def _runs(events):
    """Each skill run's events: [(run event, [its events])]"""
    runs = []
    for e in events:
        if e["event"] == "skill.run":
            runs.append((e, [e]))
        elif runs and e["session"] == runs[-1][0]["session"]:
            runs[-1][1].append(e)
    return runs


def check(events, req=None):
    req = req or required()
    out = []
    for run, evs in _runs(events):
        skill = run["skill"]
        sizes = [e["size"] for e in evs if e["event"] in ("size.stated", "size.switched")]
        path = sizes[-1] if sizes else None
        rule = req.get((path, skill)) or req.get(("any", skill))
        if rule is None and path is None:
            out.append(dict(session=run["session"], skill=skill, arguments=run["arguments"], path="?",
                            missing=["size.stated, so the path is unknown"]))
            continue
        if rule is None:
            path = path or "any"
            out.append(dict(session=run["session"], skill=skill, arguments=run["arguments"], path=path,
                            missing=[f"no Required events for {path} /{skill}"]))
            continue
        path = path if (path, skill) in req else "any"
        names = [e["event"] for e in evs]
        missing, last, last_name = [], -1, None
        for alts in rule["steps"]:
            pos = [names.index(a) for a in alts if a in names]
            if not pos:
                missing.append(" or ".join(alts))
                continue
            # Each step against the one before it, so one late step is reported once.
            if min(pos) < last:
                missing.append(f"out of order: {' or '.join(alts)} before {last_name}")
            last, last_name = min(pos), " or ".join(alts)
        if rule["per task"]:
            first = [a for a in rule["per task"][0]]
            for alts in rule["per task"]:
                if not any(a in names for a in alts):
                    missing.append(" or ".join(alts))
            seen = set()
            for e in evs:
                if e["event"] in first:
                    seen.add(e.get("criterion"))
                elif e["event"] == "test.green" and e.get("criterion") not in seen:
                    missing.append(f"green without a failing test first: {e.get('criterion')}")
        out.append(dict(session=run["session"], skill=skill, arguments=run["arguments"], path=path,
                        missing=missing))
    return out


def short(n):
    """A token count for people: 950, 4.2k, 1.3M."""
    n = round(n)
    if n < 1000:
        return str(n)
    if n < 10 ** 6:
        return f"{n / 1000:.1f}".rstrip("0").rstrip(".") + "k"
    return f"{n / 10 ** 6:.1f}".rstrip("0").rstrip(".") + "M"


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

    lines += ["", "**Workarounds**"]
    wk = [e["text"] for e in events if e["event"] == "workaround"]
    lines += [f"- {w}" for w in wk] or ["- none"]
    blocked = [e for e in events if e["event"] == "blocked"]
    scripts = Counter(e["file"] for e in events if e["event"] == "script.written")
    lines.append(f"- Blocked tool calls: {len(blocked)}")
    lines.append("- Scripts written on the fly: " + (", ".join(
        f"{n} ×{c}" if c > 1 else n for n, c in sorted(scripts.items())) or "none"))

    lines += ["", "**Not checked** (events the path requires that the trace doesn't show)"]
    gaps = [(r, m) for r in check(events) for m in r["missing"]]
    lines += [f"- /{r['skill']} {r['arguments']}: {m}".replace(" :", ":") for r, m in gaps] or ["- none"]
    return "\n".join(lines)


def _arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[1], argv[2:]
    if cmd in ("extract", "check", "summary") and not _arg(rest, "--trace"):
        print("needs --trace FILE", file=sys.stderr)
        return 2
    trace = Path(_arg(rest, "--trace", "-"))
    since = _arg(rest, "--since")
    if cmd == "extract":
        logs = [a for i, a in enumerate(rest) if not a.startswith("--") and (i == 0 or rest[i - 1] != "--trace")]
        for log in logs:
            print(f"{log}: {record(log, trace)} events")
        return 0
    if cmd == "check":
        sessions = {rest[i + 1] for i, a in enumerate(rest[:-1]) if a == "--session"}
        events = [e for e in _since(read(trace), since) if not sessions or e["session"] in sessions]
        results = check(events)
        for r in results:
            status = "ok  " if not r["missing"] else "MISS"
            print(f"{status} /{r['skill']} {r['arguments']} ({r['path']}, session {r['session'][:8]})"
                  + "".join(f"\n       not checked: {m}" for m in r["missing"]))
        return 1 if any(r["missing"] for r in results) else 0
    if cmd == "incidents":
        report(rest[0], _arg(rest, "--history"), _arg(rest, "--label", ""), _arg(rest, "--minutes", ""),
               _arg(rest, "--checks", ""), _arg(rest, "--budgets"))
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
