#!/usr/bin/env python3
"""Do the traces cover the evaluation rules? (.apm/skills/retro/events.md)

Reads the events in .apm/skills/retro/events.md and the evidence each evaluation
rule names: the checks in tests/e2e.md (their Evidence column), its reading
questions ("(evidence: ...)"), /retro's skill and template, and the Required
events table, which the per-run check uses. Evidence names events in backticks,
or says what else it reads ("artifact: ...", "harness: ..."), parts separated by ";".

Errors: a check with no evidence, or a name that isn't an event.
Gaps: an event no rule uses; a `line` or `plan` event no writer is told to write (its
skill's instructions, or a shared rule, contain the line's start); a `log` event
the extractor (.apm/skills/retro/scripts/trace.py) doesn't produce.

Usage: tests/trace_coverage.py [--strict]   exit 1 on errors, or on gaps too with --strict
"""
import re
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
NAME = re.compile(r"`([^`]+)`")
EVIDENCE = re.compile(r"\(evidence: ([^)]*)\)")


def _rows(text, heading=None):
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.S | re.M) if heading else None
    rows = []
    for line in (m.group(1) if m else text if not heading else "").splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not set(cells[0]) <= set("-: "):
                rows.append(cells)
    return rows[1:] if heading else rows  # without the header


def events(text):
    out = {}
    for name, source, _fields, writers in (r[:4] for r in _rows(text, "Events")):
        kind, _, rest = source.partition(":")
        line = re.search(r"`([^`]+)`", rest)
        out[name.strip("`")] = {"source": kind.strip(),
                                **({"line": line.group(1)} if kind.strip() in ("line", "plan") and line else {}),
                                "writers": [w.strip().lstrip("/") for w in writers.split(",")]}
    return out


def required(text):
    return {n for row in _rows(text, "Required events") for n in NAME.findall(row[2])}


def evidence(text):
    """(rule, cell) for each row of a table with an Evidence column, and each (evidence: ...)."""
    out, col = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            col = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if "Evidence" in cells:
            col = cells.index("Evidence")
        elif col is not None and not set(cells[0]) <= set("-: "):
            out.append((cells[0], cells[col] if col < len(cells) else ""))
    out += [("a reading question", m.group(1)) for m in EVIDENCE.finditer(text)]
    return out


def coverage(events_md, consumers, skills, rules, extractor):
    """(errors, gaps), each a list of sentences."""
    ev, errors, gaps, used = events(events_md), [], [], set(required(events_md))
    for n in required(events_md) - ev.keys():
        errors.append(f"events.md: Required events names unknown event `{n}`")
    for name, text in consumers.items():
        for rule, cell in evidence(text):
            if not cell:
                errors.append(f"{name}: check {rule} names no evidence")
            events_part = ";".join(x for x in cell.split(";")
                                   if not x.strip().startswith(("artifact:", "harness:")))
            for n in NAME.findall(events_part):
                (used.add(n) if n in ev else errors.append(f"{name}: unknown event `{n}`"))
    for n, e in ev.items():
        if n not in used:
            gaps.append(f"`{n}`: no evaluation rule uses it")
        if e["source"] in ("line", "plan"):
            writers = skills.values() if e["writers"] in (["any"], ["every skill"]) \
                else [skills.get(w, "") for w in e["writers"]]
            if not any(e["line"] in t for t in [*writers, rules]):
                gaps.append(f"`{n}`: no writer's instructions contain `{e['line']}`")
        elif extractor is None:
            gaps.append(f"`{n}`: the extractor doesn't produce it (no extractor yet)")
        elif f'"{n}"' not in extractor:
            gaps.append(f"`{n}`: the extractor doesn't produce it")
    return sorted(set(errors)), gaps


def main(argv):
    retro = PKG / ".apm/skills/retro"
    consumers = {"tests/e2e.md": (PKG / "tests/e2e.md").read_text(),
                 "retro/SKILL.md": (retro / "SKILL.md").read_text(),
                 "retro/assets/retro-template.md": (retro / "assets/retro-template.md").read_text()}
    skills = {p.parent.name: p.read_text() for p in (PKG / ".apm/skills").glob("*/SKILL.md")}
    rules = "\n".join(p.read_text() for p in (PKG / ".apm/instructions").glob("*.md"))
    extractor = retro / "scripts/trace.py"
    errors, gaps = coverage((retro / "events.md").read_text(), consumers, skills, rules,
                            extractor.read_text() if extractor.exists() else None)
    for e in errors:
        print(f"ERROR {e}")
    for g in gaps:
        print(f"GAP   {g}")
    print(f"{len(errors)} errors, {len(gaps)} gaps")
    return 1 if errors or ("--strict" in argv and gaps) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
