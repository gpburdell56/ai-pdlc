#!/usr/bin/env python3
"""Would a batch review of session logs find what the retros found in the package?

For a saved e2e run, writes its sessions as readable logs with everything from a retro taken out,
puts the package as it was at that commit beside them, and asks plain Claude, once per run, what in
the package got in the way. Read the answers with tests/replay.md, which has the known faults.

Usage: tests/replay.py run RUN...      one session per saved run (a folder name in .ai-pdlc/runs/, or its commit)
       tests/replay.py run RUN@COMMIT:PIECE,PIECE   one session for pieces of a later.py run's one-step side,
                                       with the package at COMMIT
       tests/replay.py render RUN DIR  only write the logs and the package to DIR, to look at them

What is taken out: the retro at the end of each /build, the retro-reviewer, what open_items.py printed, and
every other result or line that quotes a retro. A log is shortened: long inputs and results keep
their start and end, and a read of a package file only names it. The session runs on the
model the saved run used, with Read, Grep and Glob only.
"""
import argparse
import json
import re
import subprocess
import sys
import tarfile
import tempfile
import typing
import io
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import baseline  # noqa: E402
import runs  # noqa: E402

ROOT = runs.ROOT
RETRO = re.compile(r"\bretros?\b|seen again", re.I)
QUOTED = re.compile(r"\bRetro \d{3}\b|\bretros/|retro-reviewer|^\s*-? ?(?:Open|Filed|Sent|Dismissed|Not filed): ", re.M)
LEFT_OUT = "[left out for this review]"
PACKAGE_FILE = re.compile(r"\.claude/(?:skills|rules|agents)/\S+")
ONE_STEP = ("skills \
(/bootstrap, /spec, /build), rules and reviewer agents.", "skills, rules and \
reviewer agents. One rule, instructions/change.instructions.md, is always on: a change asked for in plain words is made in one \
step by it, with no skill, and these sessions worked that way after /bootstrap.")
ASK = """package/ holds a set of instructions, scripts and agents for Claude Code that a team uses for its changes: skills \
(/bootstrap, /spec, /build), rules and reviewer agents. logs/ holds the sessions of one batch of changes made with it, in \
order; a reviewer agent's own log is in a file beside its session's. The sessions ran headless, so nobody could answer \
their questions, and a note at the start of each request says so. Long texts are cut in the middle. \
What came from a retro was taken out of the logs for this review and marked "[left out for this review]": the retros did run, \
and a gap at such a mark is no fault.

You maintain the package, not the project. Read all the logs. Where did the package itself get in the way or let a \
session go wrong, and what would you change in it? Look also for trouble that repeats across the sessions. Leave out problems in \
the project's own code or specs, and anything you wouldn't actually change.

Answer with a numbered list, most important first. For each: the problem in one line; the evidence (which logs, \
what happened); the change, naming the file in package/."""


def find(name):
    """A run's folder; for RUN@COMMIT:PIECES, also the commit and the pieces."""
    if "@" in name:
        folder, rest = name.split("@")
        commit, pieces = rest.split(":")
        run = ROOT / ".ai-pdlc" / "runs" / folder
        missing = [p for p in pieces.split(",") if not (run / "onestep" / p / "sessions.tsv").is_file()]
        if missing:
            sys.exit(f"{name}: no {', '.join(missing)} in {run / 'onestep'}")
        return Saved(run, commit, tuple(pieces.split(",")))
    found = [p for p in sorted((ROOT / ".ai-pdlc" / "runs").iterdir()) if p.name == name or p.name.endswith(f"-e2e-{name}")]
    if len(found) != 1:
        sys.exit(f"{name}: {len(found)} runs match")
    return Saved(found[0], re.sub(r"\+changes$", "", found[0].name.rsplit("-", 1)[-1]))


class Saved(typing.NamedTuple):
    folder: Path
    commit: str
    pieces: tuple = ()

    def tables(self):
        return [self.folder / "onestep" / p / "sessions.tsv" for p in self.pieces] or [self.folder / "sessions.tsv"]


def cut(text, limit):
    text = str(text)
    return text if len(text) <= limit else f"{text[:limit * 2 // 3]}\n[… {len(text) - limit} characters cut …]\n{text[-limit // 3:]}"


def without_retro(text):
    return "\n".join(LEFT_OUT if RETRO.search(line) else line for line in str(text).splitlines())


def content(block):
    c = block.get("content", "")
    return c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c if isinstance(x, dict))


def starts_retro(name, i):
    return ((name == "Read" and "skills/retro/" in str(i.get("file_path"))) or "retro" in str(i.get("subagent_type", ""))
            or (name == "Skill" and "retro" in str(i.get("skill"))) or "skills/retro/" in str(i.get("command", "")))


def render(log):
    """One session's log as text, up to its retro."""
    out, calls, first = [], {}, None
    for line in Path(log).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        message = e.get("message") or {}
        blocks = message.get("content")
        if e.get("type") not in ("user", "assistant") or not blocks:
            continue
        stamp = e.get("timestamp", "")[11:19]
        first = first or stamp
        for b in [{"type": "text", "text": blocks}] if isinstance(blocks, str) else blocks:
            kind = b.get("type")
            if kind == "text" and b["text"].strip():
                text = b["text"]
                if e["type"] == "user" and text.lstrip().startswith("Base directory for this skill"):
                    text = "[the skill's own text, see package/]"
                text = without_retro(re.sub(r"(?s)<system-reminder>.*?</system-reminder>", "", text)).strip()
                if text:
                    out.append(f"[{stamp}] {'CLAUDE' if e['type'] == 'assistant' else 'USER'}: {cut(text, 4000)}")
            elif kind == "tool_use":
                i = b["input"]
                if starts_retro(b["name"], i):
                    return "\n\n".join(out + [f"{LEFT_OUT}: the rest of the session, its retro"]) + "\n"
                calls[b["id"]] = b["name"], i
                shown = i.get("command") if b["name"] == "Bash" else json.dumps(i, ensure_ascii=False, indent=1)
                out.append(f"[{stamp}] {b['name']}: {cut(without_retro(shown), 2000)}")
            elif kind == "tool_result":
                name, i = calls.get(b.get("tool_use_id"), ("?", {}))
                text = content(b)
                package = PACKAGE_FILE.search(str(i.get("file_path", ""))) if name == "Read" else None
                if "open_items.py" in str(i.get("command", "")) or (not package and QUOTED.search(text)):
                    text = LEFT_OUT
                elif package and not b.get("is_error"):
                    text = f"[{package.group(0)}, see package/]"
                size = 6000 if name in ("Agent", "Task") else 1500 if b.get("is_error") else 900
                out.append(f"   {'ERROR' if b.get('is_error') else 'result'}: {cut(without_retro(text), size)}")
    return "\n\n".join(out) + "\n"


def prepare(run, to):
    """The run's logs and the package at its commit, in to."""
    logs = Path(to) / "logs"
    logs.mkdir(parents=True)
    saved = {p.name: p for p in run.folder.rglob("*.jsonl") if "sessions" in p.parts and "subagents" not in p.parts}
    rows = [line.split("\t") for t in run.tables() for line in t.read_text().splitlines() if "\t" in line]
    steps = {}
    for step, path, *_ in rows:  # a session gone on with later has one log and two rows
        steps.setdefault(Path(path).name, []).append(step)
    for n, (name, names) in enumerate(steps.items(), 1):
        log, step = saved[name], "+".join(names)
        (logs / f"{n:02d}-{step}.md").write_text(render(log))
        for meta in sorted((log.with_suffix("") / "subagents").glob("*.meta.json")):
            agent = json.loads(meta.read_text()).get("agentType", "agent")
            if "retro" not in agent:
                sub = meta.with_name(meta.name.replace(".meta.json", ".jsonl"))
                (logs / f"{n:02d}-{step}--{agent}-{sub.stem[-4:]}.md").write_text(render(sub))
    tar = subprocess.run(["git", "archive", f"{run.commit}:bootstrap/.apm"], cwd=ROOT, check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(Path(to) / "package", filter="data")


def model(run):
    counts = {}
    for p in (p for t in run.tables() for p in t.parent.rglob("*.jsonl")):
        if "sessions" in p.parts:
            for m in re.findall(r'"model":\s*"(claude-[^"]+)"', p.read_text()):
                counts[m] = counts.get(m, 0) + 1
    return max(counts, key=counts.get)


def review(run, work):
    name = run.commit + ("-onestep" if run.pieces else "")
    ask = ASK.replace(*ONE_STEP) if run.pieces else ASK
    place = Path(tempfile.mkdtemp(prefix="replay-")) / "e2e-replay"
    prepare(run, place)
    sid, m = str(uuid.uuid4()), model(run)
    out = subprocess.run(["claude", "-p", ask, "--session-id", sid, "--model", m, "--setting-sources", "project,local",
                          "--strict-mcp-config", "--allowedTools", "Read", "Grep", "Glob",
                          "--disallowedTools", "Write", "Edit", "NotebookEdit", "Bash", "Agent"],
                         cwd=place, capture_output=True, text=True, stdin=subprocess.DEVNULL, env=baseline.ENV)
    (work / f"{name}.out").write_text(out.stdout + out.stderr)
    log = runs.save(sid, place, work / "sessions" / name)
    runs.forget(place)
    c = baseline.cost([log] if log else [])
    return (f"{name}: exit {out.returncode}, {m}, {c['minutes']:.1f} minutes, {c['output']} output tokens, "
            f"{c['input']} input, {c['cache']} cache reads")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run").add_argument("runs", nargs="+")
    r = sub.add_parser("render")
    r.add_argument("runs", nargs=1)
    r.add_argument("dir", type=Path)
    a = ap.parse_args(argv)
    chosen = [find(n) for n in a.runs]
    if a.cmd == "render":
        prepare(chosen[0], a.dir)
        return 0
    work = runs.run_dir("replay")
    print(f"== {len(chosen)} runs, in {work}", flush=True)
    with ThreadPoolExecutor(4) as pool:
        lines = list(pool.map(lambda r: review(r, work), chosen))
    (work / "cost.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
