#!/usr/bin/env python3
"""Reads a Claude Code session log: the events, minutes and tokens tests/logs.py reports.

Claude Code keeps each session's log under ~/.claude/projects/<the project's folder,
non-alphanumerics as ->/, with its subagents' logs in <session>/subagents/. This reads
one: minutes and tokens per skill run and per /build task, review rounds with their
BLOCKER rules and verdict, blocked commands, and the file names of scripts written on
the fly. Its events are described in events.md. It is a module, not a command.
"""
import json
import os
import re
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

SKILLS = {"bootstrap", "spec", "build", "retro", "sync"}

# The Plan: line of /spec's commit message (the plan it adds) and of /build's record (removed).
PLAN = re.compile(r"(?<![\w-])Plan: (removed )?(specs/plans/[\w.-]+\.md)")
MSG_FILE = re.compile(r"(?:\s-F|--file)[ =]['\"]?([^\s'\";&|]+)")
# What the log records anyway.
COMMAND = re.compile(r"<command-name>/([\w-]+)</command-name>(?:.*?<command-args>(.*?)</command-args>)?", re.S)
# A resumed subagent (SendMessage) reports back in a task notification, not a tool result.
NOTIFICATION = re.compile(r"<task-notification>.*?<task-id>([^<]+)</task-id>.*?<result>(.*?)</result>", re.S)
# A reviewer running in the background hands its report over with this tool, in its own log: the
# main log has only "launched" and a notification that points there.
HANDBACK = "SubagentHandback"
# The tools whose result is the user's answer, so the time until it is theirs.
ASKS = {"AskUserQuestion", "ExitPlanMode"}
BLOCKER = re.compile(r"^\s*BLOCKER `?([^\s`]+)", re.M)
RULE = re.compile(r"^\s*(BLOCKER|SUGGESTION|FINDING|PROPOSAL) `?([\w-]+)", re.M)
TEST_RUN = re.compile(r"\b(?:unittest|pytest|(?:npm|pnpm|yarn) (?:run )?test|go test|cargo test|jest|vitest|make test)\b")
EXIT = re.compile(r"Exit code (\d+)")
TEST_FAILED = re.compile(r"^[\s\d]*(?:FAILED|ERRORS?)\b|^=+ .*\b\d+ (?:failed|errors?)\b|\b\d+ failing\b", re.M)
SUBCOMMANDS = {"git", "gh", "python", "python3", "npm", "pnpm", "yarn", "uv", "pip", "cargo", "go", "make"}
VERDICT = re.compile(r"VERDICT: (.+)")
# Claude Code's own wording when it refuses a tool call (not a command's own errors).
DENIED = re.compile(r"requires? (?:manual )?approval|Permission to use \w+ has been denied|can.t be checked before it runs"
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

    def review(t, name, result, tid, how="result"):
        v = VERDICT.findall(result)
        last = v[-1].strip() if v else ""
        # A reviewer that gates says ready or changes needed; the retro-reviewer gives its counts.
        verdict = (None if not v else "ready" if last.lower().startswith("ready")
                   else last[:40] if re.match(r"\d+ findings?, \d+ proposals?", last) else "changes needed")
        add(t, "review", "log", agent_name=name, verdict=verdict, _tid=tid, _time=t, _how=how,
            blockers=dict(Counter(r.split(":")[0] for r in BLOCKER.findall(result))),
            rules=list(dict.fromkeys(f"{s} {r}" for s, r in RULE.findall(result))))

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
            if b.get("type") == "tool_use":
                i = b.get("input", {}) or {}
                calls[b.get("id")] = (b.get("name"), i)
                if b.get("name") == HANDBACK and (agent or "").endswith("-reviewer"):
                    review(t, agent, str(i.get("message", "")), None, "handback")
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
                    elif name == "Bash" and agent is None:
                        code = EXIT.search(result)
                        if TEST_RUN.search(command):
                            add(t, "test.run", "log", passed=False)
                        else:
                            add(t, "command.failed", "log", command=program(command),
                                exit=int(code.group(1)) if code else None)
                    continue
                if name == "Read" and i.get("file_path"):
                    # The file and how much it returned, never its contents.
                    p = str(i["file_path"])
                    root = cwd.rstrip("/") + "/" if cwd else ""
                    where = p[len(root):] if root and p.startswith(root) else f"outside the project: {os.path.basename(p)}"
                    add(t, "file.read", "log", file=where, chars=len(result),
                        **({"partial": True} if i.get("offset") or i.get("limit") else {}))
                if agent is not None:
                    continue
                if name == "Bash" and TEST_RUN.search(command):
                    # Piped through tail, a failing run exits 0: its runner's summary says it failed.
                    add(t, "test.run", "log", passed=not TEST_FAILED.search(result))
                if name == "Bash":
                    if re.search(r"\bgit commit\b", command):
                        f = MSG_FILE.search(command)
                        message = command + "\n" + (written.get(f.group(1), "") if f else "")
                        m = PLAN.search(message)
                        if m and m.group(1):
                            add(t, "build.recorded", "log", plan=m.group(2))
                        elif m:
                            add(t, "plan.committed", "log", plan=m.group(2))
                elif name in ("Edit", "Write") and "/specs/plans/" in "/" + str(i.get("file_path", "")).lstrip("/"):
                    boxes = (str(i.get("new_string", "")).lower().count("[x]")
                             - str(i.get("old_string", "")).lower().count("[x]"))
                    if boxes > 0:
                        plan = str(i["file_path"])
                        plan = "specs/plans/" + plan.split("/specs/plans/", 1)[-1] if "/specs/plans/" in plan else plan
                        add(t, "task.ticked", "log", plan=plan, boxes=boxes)
                elif name in ("Agent", "Task") and str(i.get("subagent_type", "")).endswith("-reviewer"):
                    info = d["toolUseResult"] if isinstance(d.get("toolUseResult"), dict) else {}
                    review(t, i["subagent_type"], result, b["tool_use_id"], "launch" if info.get("isAsync") else "result")
                    agent_id = info.get("agentId")
                    if agent_id:
                        reviewers[agent_id] = (i["subagent_type"], b["tool_use_id"])
    return events


def program(command):
    """A command as the retro may see it: the program, and its subcommand for git, gh,
    python -m and the like; never its arguments."""
    words = command.split()
    if not words:
        return ""
    first = os.path.basename(words[0])
    if first in SUBCOMMANDS and len(words) > 1 and re.fullmatch(r"-?[a-z][a-z0-9-]*", words[1]):
        return f"{first} {words[1]}"
    return first


def subagents(log):
    """The logs of a session's subagents, those a workflow started included: they may be in folders of their own."""
    sub = Path(log).with_suffix("") / "subagents"
    return sorted(p for p in sub.rglob("*.jsonl") if p.name != "journal.jsonl") if sub.is_dir() else []


def tokens(log):
    """A whole session's tokens, its subagents' included, each message counted once; None if unrecorded."""
    log = Path(log)
    total = None
    for p in [log] + subagents(log):
        for _, e in _scan(p, agent="sub" if p != log else None):
            if e["event"] == "_usage":
                total = _add_tokens(total, e["_u"])
    return total


HOW = ["launch", "result", "handback"]  # where a review's report was found, the best last


def waits(log):
    """(from, to) of each stretch a session waited for its user: up to a message they typed, or their
    answer to a question, from the last thing the session or a subagent did before it. Waiting for
    a permission can't be told from a slow command, so it counts as work."""
    log = Path(log)
    busy = sorted(_ts(d["timestamp"]) for p in subagents(log) for d in _load(p))
    out, asked, last = [], set(), None
    for d in _load(log):
        t, content = _ts(d["timestamp"]), (d.get("message") or {}).get("content")
        blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
        asked |= {b.get("id") for b in blocks if b.get("type") == "tool_use" and b.get("name") in ASKS}
        results = [b.get("tool_use_id") for b in blocks if b.get("type") == "tool_result"]
        typed = (d["type"] == "user" and not results and not d.get("isMeta")
                 and not _text(content).lstrip().startswith("<task-notification>"))
        if last is not None and (typed or asked.intersection(results)):
            i = bisect_right(busy, t)
            start = max(last, busy[i - 1]) if i else last
            if t > start:
                out.append((start, t))
        last = t if last is None else max(last, t)
    return out


def extract(log, plain=None):
    """The events of one session, in order, from its log and its subagents' logs. A session that
    ran none of the package's commands has none, unless plain names what it did ("change")."""
    log = Path(log)
    session = log.stem
    found = _scan(log)
    for p in subagents(log):
        meta = p.with_suffix(".meta.json")
        try:
            info = json.loads(meta.read_text()) if meta.exists() else {}
        except ValueError:
            info = {}
        for t, e in _scan(p, agent=info.get("agentType", "agent")):
            if e["event"] == "_usage":
                e["_sub"] = info.get("toolUseId")
            elif e["event"] == "review":
                e["_tid"] = info.get("toolUseId")
            found.append((t, e))
    # One report can show up in several places: take the handed-over one, then the one in the main
    # log. A launch stays only when no report was found, as a review without a verdict.
    best = defaultdict(int)
    for _, e in found:
        if e["event"] == "review":
            best[e["_tid"]] = max(best[e["_tid"]], HOW.index(e["_how"]))
    found = [(t, e) for t, e in found if e["event"] != "review" or HOW.index(e.pop("_how")) == best[e["_tid"]]]
    found.sort(key=lambda x: x[0])
    times = [_ts(d["timestamp"]) for d in _load(log)]
    if not any(e["event"] == "skill.run" for _, e in found):
        if not plain or not times:
            return []
        found.insert(0, (min(times), dict(event="skill.run", source="harness", skill=plain, arguments="", branch=None)))
    end = max([t for t, _ in found] + times)
    waited = waits(log)

    def close(run, t):
        """A run's minutes: those it worked, and apart from them those it waited for the user."""
        idle = sum(max(0, min(b, t) - max(a, run["_t"])) for a, b in waited)
        run["minutes"] = round((t - run["_t"] - idle) / 60, 1)
        run["waited"] = round(idle / 60, 1)

    out, skill, run, rounds, usage = [], None, None, Counter(), []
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
                close(run, t)
            skill, rounds = e["skill"], Counter()
            run = e
            e["_t"] = t
        elif skill is None:
            continue
        if e["event"] == "review":
            e["agent"] = e.pop("agent_name")
            rounds[e["agent"]] += 1
            e["round"] = rounds[e["agent"]]
        e.update(ts=_iso(t), session=session, skill=skill)
        out.append(e)
    if run:
        close(run, end)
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




TASK = re.compile(r"^\s*- \[[xX]\] \(([^)]*)\)", re.M)


def task_costs(path):
    """What each task /build ticked took, in order: minutes and tokens (subagents' included)
    from the previous task's tick, or the session's start, to its own; then what came after
    the last one (the review and the record) as "after the tasks". A task is named by the
    ids in the brackets it starts with, as written, joined by +; ticking any other box
    (the Definition of done) is not a task."""
    path = Path(path)
    entries = _load(path)
    if not entries:
        return []
    ticks, calls = [], {}
    for d in entries:
        content = d.get("message", {}).get("content")
        for b in content if isinstance(content, list) else []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use" and b.get("name") in ("Edit", "Write"):
                calls[b.get("id")] = b.get("input") or {}
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls and not b.get("is_error"):
                i = calls.pop(b["tool_use_id"])
                if "specs/plans/" not in str(i.get("file_path", "")):
                    continue
                before = set(TASK.findall(str(i.get("old_string", ""))))
                new = [ids for ids in TASK.findall(str(i.get("new_string", i.get("content", "")))) if ids not in before]
                if new:
                    # The ids as the task writes them, so `001 AC1–AC5` keeps its capability and range.
                    ids = re.sub(r"\s*(?:,|\band\b)\s*", "+", new[0].strip())
                    ticks.append((_ts(d["timestamp"]), ids or new[0]))
    if not ticks:
        return []
    scanned = _scan(path)
    usage = [(t, e["_u"]) for t, e in scanned if e["event"] == "_usage"]
    for p in subagents(path):
        usage += [(t, e["_u"]) for t, e in _scan(p, agent="sub") if e["event"] == "_usage"]
    start, end = _ts(entries[0]["timestamp"]), max(_ts(d["timestamp"]) for d in entries)
    bounds = [(start, None)] + ticks + [(max(end, ticks[-1][0]), "after the tasks")]
    out = []
    for (t0, _), (t1, name) in zip(bounds, bounds[1:]):
        spent = None
        for t, u in usage:
            if t0 < t <= t1 or (t == t0 == start):
                spent = _add_tokens(spent, u)
        inside = [e for t, e in scanned if t0 < t <= t1 or (t == t0 == start)]
        out.append({"task": name, "minutes": round((t1 - t0) / 60, 1), "tokens": spent, **facts(inside)})
    return out


def facts(events):
    """What a run or a task wrote, ran and failed, from its events: names and counts only."""
    return {"scripts": list(dict.fromkeys(e["file"] for e in events if e["event"] == "script.written")),
            "tests": ["passed" if e["passed"] else "failed" for e in events if e["event"] == "test.run"],
            "failed": [f"{e['command']} (exit {e['exit']})" if e.get("exit") is not None else e["command"]
                       for e in events if e["event"] == "command.failed"],
            "blocked": [" ".join(e["command"].split()[:2]) or e["tool"] for e in events if e["event"] == "blocked"]}


def incidents(path):
    """The blocked tool calls (each counted once), its subagents' included and named, the
    scripts a session wrote, and its minutes."""
    found = [e for _, e in _scan(path)]
    for p in subagents(path):
        meta = p.with_suffix(".meta.json")
        try:
            agent = json.loads(meta.read_text()).get("agentType", "agent") if meta.exists() else "agent"
        except ValueError:
            agent = "agent"
        found += [e for _, e in _scan(p, agent=agent) if e["event"] == "blocked"]
    blocked = [f"{e['agent'] + ' ' if e.get('agent') else ''}{e['tool']}: {e['command']}"
               for e in found if e["event"] == "blocked"]
    scripts = list(dict.fromkeys(e["file"] for e in found if e["event"] == "script.written"))
    times = [_ts(d["timestamp"]) for d in _load(path)]
    minutes = (max(times) - min(times)) / 60 if times else 0.0
    return {"blocked": blocked, "scripts": scripts, "minutes": minutes}



def short(n):
    """A token count for people: 950, 4.2k, 1.3M."""
    n = round(n)
    if n < 1000:
        return str(n)
    if n < 10 ** 6:
        return f"{n / 1000:.1f}".rstrip("0").rstrip(".") + "k"
    return f"{n / 10 ** 6:.1f}".rstrip("0").rstrip(".") + "M"
