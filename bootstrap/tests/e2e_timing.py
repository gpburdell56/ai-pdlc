#!/usr/bin/env python3
"""Where an e2e run's time went, read from Claude Code's session logs.

Each headless step of tests/e2e.sh is one session, saved as a .jsonl file under
~/.claude/projects/<clone path with / replaced by ->/. Runs that used the same
clone path share that folder, so --last picks the newest sessions.

Usage: tests/e2e_timing.py FOLDER [--last 15]
"""
import argparse
import glob
import json
import os
import re
from collections import defaultdict
from datetime import datetime

DENIED = re.compile(r"approval|permission|can.t be checked|general rule")


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def load(path):
    out = []
    for line in open(path):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if "timestamp" in d and d.get("type") in ("user", "assistant"):
            out.append(d)
    return out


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
    ap.add_argument("folder")
    ap.add_argument("--last", type=int, default=15, help="newest sessions to read (default 15, one full run)")
    a = ap.parse_args()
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
