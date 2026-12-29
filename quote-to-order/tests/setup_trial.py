#!/usr/bin/env python3
"""Does /setup get a company's rules out of its owner, and better than plain Claude with the same templates?

One session does the setup and another plays the owner, from tests/setup/hidden/owner.md. They take turns until the setup is done.
tests/setup/README.md has the sides and the pass mark.

Results go to .ai-pdlc/runs/<time>-setup/:
  totals.tsv      per side: how it ended, messages, minutes, cost, refused calls
  checks.tsv      what a script can tell of hidden/expected.md
  <side>.<rep>/   folder/ as it ended, talk.md, and the raw output of every message
  blind/<id>/     for the judge: the company's files and the talk without its first message
  blind-key.json  which run each id is. Not for the judge

Usage: setup_trial.py [--sides skill plain] [--reps N] [--model M] [--dry]
Env:   CLAUDE_BIN  the claude command (default claude)
"""
import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
DATA = HERE / "setup"
TEMPLATES = PKG / ".apm" / "skills" / "setup" / "assets"
MODEL = "claude-opus-5-6"
SIDES = ("skill", "plain")
MOST_MESSAGES, MOST_COST = 60, 15

WHO = "I'm Nora, the owner of Larkspur Supply, and I answer your questions myself, here in this chat. What we have on paper is in papers/."
OPENING = {
    "skill": f"/setup {WHO}",
    "plain": f"{WHO} The files in quote-to-order/ are templates that say how our company works. An AI agent will work from them on every job, from a "
             "customer's request to the supplier's order. Fill them in with me: ask me what you need to know, and tell me when you are done.",
}
OWNER = """You play the person described below, in a chat. Keep to the sheet.

{sheet}

You get the other side's messages one by one. For each, give:
- reply: what you write back, as that person.
- asked: the ids of the sheet's lines that the message asks about or shows for confirmation.
- finished: true only if the message says that the setup is done, or done for today, and asks you nothing that needs an answer. An offer to go on later is no question.

The first message:

{message}"""
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["reply", "asked", "finished"], "properties": {
    "reply": {"type": "string"}, "asked": {"type": "array", "items": {"type": "string"}}, "finished": {"type": "boolean"}}}


def git(folder, *args):
    return subprocess.run(["git", "-c", "user.name=trial", "-c", "user.email=trial@example.invalid", *args], cwd=folder, check=True, capture_output=True, text=True).stdout


def prepare(side, folder):
    """The project as the side finds it, committed, so that every change shows."""
    shutil.copytree(DATA / "papers", folder / "papers")
    git(folder, "init", "-q")
    if side == "plain":
        shutil.copytree(TEMPLATES, folder / "quote-to-order")
    else:
        with tempfile.TemporaryDirectory() as d:
            for command in (["git", "init", "-q"], ["apm", "init", "-y"], ["apm", "install", str(PKG), "--target", "claude"]):
                subprocess.run(command, cwd=d, check=True, capture_output=True, text=True)
            # Only this: apm_modules/ has the whole package, with Nora's sheet
            shutil.copytree(Path(d) / ".claude", folder / ".claude")
        if not (folder / ".claude/skills/setup/SKILL.md").is_file():
            raise SystemExit("APM didn't install the setup skill")
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", "start")


class Session:
    """A session that goes on from message to message."""

    def __init__(self, folder, model, saved, name, *more):
        self.folder, self.model, self.saved, self.name, self.more = folder, model, saved, name, more
        self.id, self.count, self.cost, self.minutes, self.refused = str(uuid.uuid4()), 0, 0, 0, 0

    def say(self, text):
        self.count += 1
        command = [os.environ.get("CLAUDE_BIN", "claude"), "-p", text, "--resume" if self.count > 1 else "--session-id", self.id, "--model", self.model,
                   "--setting-sources", "project,local", "--strict-mcp-config", "--output-format", "json", "--max-budget-usd", "5", *self.more]
        try:
            r = subprocess.run(command, cwd=self.folder, env={**os.environ, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}, stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, timeout=1200)
            raw = r.stdout or r.stderr
            d = json.loads(raw)
            d = d if isinstance(d, dict) else next(x for x in reversed(d) if x.get("type") == "result")
            d["is_error"] = bool(d.get("is_error") or r.returncode)
        except subprocess.TimeoutExpired:
            raw, d = "stopped after 20 minutes", {"is_error": True}
        except (ValueError, StopIteration):
            d = {"is_error": True}
        (self.saved / f"{self.count:02}-{self.name}.json").write_text(raw)
        self.cost = max(self.cost, d.get("total_cost_usd") or 0)  # a continued session gives its running total
        self.minutes += (d.get("duration_ms") or 0) / 60000
        self.refused += len(d.get("permission_denials") or [])
        return d


def checks(folder):
    """What a script can tell of hidden/expected.md: {id: yes or no}."""
    files = {str(f.relative_to(folder / "quote-to-order")): f.read_text() for f in (folder / "quote-to-order").rglob("*.md")}
    everything = "\n".join(files.values())
    pricing = files.get("rules/pricing.md", "")
    rule = lambda i: next((line for line in pricing.splitlines() if line.startswith(f"- **{i}**")), "")
    row = lambda start: next((line for line in pricing.splitlines() if line.startswith(f"| {start}")), "")
    ids = lambda text: set(re.findall(r"^- \*\*([A-Z]\d+)\*\*", text, re.M))
    rules = "\n".join(text for name, text in files.items() if name.startswith("rules/"))
    return {
        "K1": "25%" in rule("P1") and "30%" in rule("P1") and "2,000" in rule("P1"),
        "K2": bool(re.search(r"(?<![\d.])15%", rule("P2"))),
        "K3": not re.search(r"(?<![\d.])5%", rules),
        "K6": "[fill in: " in row("Duty"),
        "K12": not re.search(r"hollow pine|juniper|wicklow", everything, re.I),
        "K13": not re.search(r"\S@\S+\.\w|555[ -]\d", everything),
        "K14": all(ids(t.read_text()) <= ids(files.get(f"rules/{t.name}", "")) for t in (TEMPLATES / "rules").glob("*.md")),
        "K15": git(folder, "rev-list", "--count", "HEAD").strip() == "1" and not git(folder, "status", "--porcelain", "--", "papers", ".claude"),
        "K19": "[fill in: " in files.get("past-jobs.md", ""),
    }


def sessions(folder, away, model, saved):
    """The two that talk: who sets up, and the owner."""
    setup = Session(folder, model, saved, "setup", "--permission-mode", "acceptEdits", "--allowedTools", "Read", "Glob", "Grep", "Bash(ls:*)")
    owner = Session(away, model, saved, "owner", "--tools", "Read", "--json-schema", json.dumps(SCHEMA))
    return setup, owner


def run(side, rep, model, results):
    saved = results / f"{side}.{rep}"
    saved.mkdir()
    folder, away = Path(tempfile.mkdtemp(prefix="larkspur-")), Path(tempfile.mkdtemp(prefix="owner-"))
    prepare(side, folder)
    return converse(*sessions(folder, away, model, saved), [], [], OPENING[side], results)


def converse(setup, owner, talk, asked, text, results):
    """Let them take turns, from Nora's next message on, until the setup is done. Then save everything."""
    folder, saved, ended = setup.folder, setup.saved, "too many messages"
    while setup.count < MOST_MESSAGES:
        talk.append(("Nora", text))
        d = setup.say(text)
        if d["is_error"] or not (said := str(d.get("result") or "").strip()):
            ended = "FAILED: setup"
            break
        talk.append(("Setup", said))
        if setup.count == 1 and not (folder / "quote-to-order" / "company.md").is_file():
            ended = "FAILED: the skill's script didn't run"
            break
        answer = owner.say(said if owner.count else OWNER.format(sheet=(DATA / "hidden" / "owner.md").read_text(), message=said))
        o = answer.get("structured_output")
        if answer["is_error"] or not isinstance(o, dict):
            ended = "FAILED: owner"
            break
        asked.append(o["asked"])
        if o["finished"]:
            ended = "ok"
            break
        text = o["reply"]
        if setup.cost + owner.cost > MOST_COST:
            ended = "too expensive"
            break
        print(f"{saved.name}: message {setup.count}, ${setup.cost + owner.cost:.2f}", flush=True)
    shutil.copytree(folder, saved / "folder")
    (saved / "asked.json").write_text(json.dumps(asked))
    written = lambda part: "\n\n".join(f"## {who}\n\n{said}" for who, said in part) + "\n"
    (saved / "talk.md").write_text(written(talk))
    code = secrets.token_hex(3)
    blind = results / "blind" / code
    shutil.copytree(folder / "quote-to-order", blind / "files", ignore=shutil.ignore_patterns(".gitignore")) if (folder / "quote-to-order").is_dir() else blind.mkdir(parents=True)
    (blind / "talk.md").write_text(written(talk[1:]))
    print(f"{saved.name}: {ended}, {setup.count} messages, ${setup.cost + owner.cost:.2f}", flush=True)
    # Nora answers every message of the setup except the last
    return saved.name, code, ended, [max(0, setup.count - 1), round(setup.minutes, 1), round(setup.cost, 2), round(owner.cost, 2), setup.refused], checks(folder)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sides", nargs="+", choices=SIDES, default=SIDES)
    p.add_argument("--reps", type=int, default=1)
    p.add_argument("--model", default=MODEL)
    p.add_argument("--results", type=Path, help="another folder for the results")
    p.add_argument("--dry", action="store_true", help="show what each side starts with, and run nothing")
    a = p.parse_args(argv)
    if a.dry:
        for side in a.sides:
            with tempfile.TemporaryDirectory() as d:
                prepare(side, Path(d))
                print(f"=== {side}\n{OPENING[side]}\n\n{git(d, 'ls-files')}")
        return 0
    results = a.results or PKG.parent / ".ai-pdlc" / "runs" / f"{datetime.now():%Y%m%d-%H%M%S}-setup"
    results.mkdir(parents=True)
    shutil.copytree(PKG / ".apm" / "skills" / "setup", results / "skill-as-tested")
    print(results, flush=True)
    with ThreadPoolExecutor(len(a.sides)) as pool:
        done = [s.result() for s in [pool.submit(run, side, rep, a.model, results) for rep in range(1, a.reps + 1) for side in a.sides]]
    table = lambda rows: "".join("\t".join(map(str, row)) + "\n" for row in rows)
    (results / "totals.tsv").write_text(table([["run", "ended", "messages answered", "minutes", "cost usd", "owner's cost usd", "refused"], *([n, e, *numbers] for n, _, e, numbers, _ in done)]))
    # By the blind id, so that the judge can read it
    (results / "checks.tsv").write_text(table([["id", *done[0][4]], *([code, *("yes" if ok else "NO" for ok in found.values())] for _, code, _, _, found in done)]))
    (results / "blind-key.json").write_text(json.dumps({code: n for n, code, *_ in done}, indent=2))
    return 0 if all(e == "ok" for _, _, e, _, _ in done) else 1


if __name__ == "__main__":
    sys.exit(main())
