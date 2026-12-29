#!/usr/bin/env python3
"""Create the company's files that are missing, and list what is still open in them.

Never changes a file that is there. Run from the project's root:
python3 .claude/skills/setup/scripts/company_files.py
"""
import re
import subprocess
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "assets"
FILES = Path("quote-to-order")
PRIVATE = ("suppliers.md", "past-jobs.md")  # real people and jobs: hard to erase from git's history
MARK = re.compile(r"\[fill in: [^\]]*\]")


def parts(text):
    """What a file must have: its sections, and its rules or facts by their bold label."""
    return re.findall(r"^(## .+?)\s*$", text, re.M) + re.findall(r"^- \*\*(.+?):?\*\*", text, re.M)


def main():
    created, missing, still_open = [], [], []
    for template in sorted(f for f in TEMPLATES.rglob("*") if f.is_file()):
        file = FILES / template.relative_to(TEMPLATES)
        wanted = template.read_text(encoding="utf-8")
        if not file.exists():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(wanted, encoding="utf-8")
            created.append(f"CREATED {file}")
        text = file.read_text(encoding="utf-8")
        there = parts(text)
        missing += [f"MISSING {file}: {part}" for part in parts(wanted) if part not in there]
        for number, line in enumerate(text.splitlines(), 1):
            still_open += [f"OPEN {file}:{number} {mark}" for mark in MARK.findall(line)]

    ignore = FILES / ".gitignore"
    if not ignore.exists():
        # The slash keeps rules/suppliers.md in git
        ignore.write_text("".join(f"/{name}\n" for name in PRIVATE), encoding="utf-8")
        created.append(f"CREATED {ignore}")
    try:
        tracked = subprocess.run(["git", "ls-files", "--", *(str(FILES / name) for name in PRIVATE)],
                                 capture_output=True, text=True).stdout.split("\n")
    except FileNotFoundError:  # no git, so nothing can be committed
        tracked = []

    lines = created + [f"TRACKED {name}" for name in tracked if name] + missing + still_open
    if lines:
        print("\n".join(lines))
    print()
    if any(tracked):
        print("NEXT: tell the user that git already has the TRACKED files, with real names in them. Don't take them out yourself.")
    if missing:
        print("NEXT: for each MISSING line, show the template's text and ask whether to add it. Change nothing else in that file.")
    if still_open:
        print(f"NEXT: {len(still_open)} values are open. Fill in what the owner confirms; leave the rest marked.")
    if not missing and not still_open:
        print("NEXT: nothing is open. Go to the report.")


if __name__ == "__main__":
    main()
