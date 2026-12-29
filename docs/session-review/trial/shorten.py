#!/usr/bin/env python3
"""Session logs as short, readable text: the draft of the review package's log reader.

Usage: shorten.py LOGS TO     LOGS holds <session>.jsonl files and their <session>/subagents/ folders;
                              TO gets one .md file per session and one per agent it started, in order

Long texts keep their start and end. A read of an instruction file only names the file: it is in the project.
The project's own folder is left out of paths.
"""
import json
import re
import sys
from pathlib import Path

INSTRUCTIONS = re.compile(r"(?:\.claude/(?:skills|rules|agents)/\S+|CLAUDE\.md)$")


def cut(text, limit):
    text = str(text)
    if len(text) <= limit:
        return text
    return f"{text[:limit * 2 // 3]}\n[… {len(text) - limit} characters cut …]\n{text[-limit // 3:]}"


def plain(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict))


def entries(log):
    for line in Path(log).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") in ("user", "assistant") and (e.get("message") or {}).get("content"):
            yield e


def shorten(log):
    out, calls, folder = [], {}, ""
    for e in entries(log):
        folder = folder or e.get("cwd", "")
        time, content = e.get("timestamp", "")[11:19], e["message"]["content"]
        for b in [{"type": "text", "text": content}] if isinstance(content, str) else content:
            if b.get("type") == "text":
                text = re.sub(r"(?s)<system-reminder>.*?</system-reminder>", "", b["text"]).strip()
                if text.startswith("Base directory for this skill"):
                    text = f"[the text of a skill: {text.splitlines()[0]}]"
                if text:
                    out.append(f"[{time}] {'CLAUDE' if e['type'] == 'assistant' else 'USER'}: {cut(text, 3000)}")
            elif b.get("type") == "tool_use":
                calls[b["id"]] = b["name"], b["input"]
                shown = b["input"].get("command") if b["name"] == "Bash" else json.dumps(b["input"], ensure_ascii=False)
                out.append(f"[{time}] {b['name']}: {cut(shown, 900)}")
            elif b.get("type") == "tool_result":
                name, i = calls.get(b.get("tool_use_id"), ("?", {}))
                text, failed = plain(b.get("content")), b.get("is_error")
                file = INSTRUCTIONS.search(str(i.get("file_path", ""))) if name == "Read" else None
                if file and not failed:
                    text = f"[read {file.group(0)}]"
                limit = 3000 if name in ("Agent", "Task") else 700 if failed else 250 if name in ("Read", "Edit", "Write") else 500
                out.append(f"   {'ERROR' if failed else 'result'}: {cut(text, limit)}")
    return "\n\n".join(out).replace(f"{folder}/", "") + "\n" if folder else "\n\n".join(out) + "\n"


def start(log):
    return next((e.get("timestamp", "") for e in entries(log)), "")


def main(logs, to):
    to = Path(to)
    to.mkdir(parents=True, exist_ok=True)
    for n, log in enumerate(sorted(Path(logs).glob("*.jsonl"), key=start), 1):
        (to / f"{n:02d}-{log.stem[:8]}.md").write_text(shorten(log))
        for meta in sorted((log.with_suffix("") / "subagents").glob("*.meta.json")):
            agent, sub = json.loads(meta.read_text()).get("agentType", "agent"), meta.name.replace(".meta.json", ".jsonl")
            (to / f"{n:02d}-{log.stem[:8]}--{agent}-{Path(sub).stem[-4:]}.md").write_text(shorten(meta.with_name(sub)))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
