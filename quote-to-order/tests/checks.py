#!/usr/bin/env python3
"""The fast checks: the form of the working rules, the templates and the reviewer, setup's script, the test documents and their figures, both test runners with a stand-in for claude, and what APM installs.

They run no model. Whether the reviewer finds what it should is tested by tests/reviewer.py, and setup by tests/setup_trial.py.

Usage: tests/checks.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from math import ceil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reviewer  # noqa: E402
import setup_trial  # noqa: E402

PKG, DATA = reviewer.PKG, reviewer.DATA
RULES = PKG / ".apm" / "instructions" / "quote-to-order.instructions.md"
SETUP = PKG / ".apm" / "skills" / "setup"
TEMPLATES = SETUP / "assets"
TEST_COMPANY = r"tidewell|lotus|mekong|golden carp|cascade|harbor|cobalt|dana|marco|rosa|theo|crispguard|clearview|larkspur|nora|shengda|prairie|hearth tin|keepsake"
fails = 0


def check(name, ok):
    """Report one check; `ok` is a bool or a function that returns one."""
    global fails
    try:
        ok = ok() if callable(ok) else ok
    except Exception as e:  # a check that can't run has failed
        name, ok = f"{name} ({type(e).__name__}: {e})", False
    print(f"  {'ok  ' if ok else 'FAIL'} {name}")
    fails += not ok


def rules():
    print("== the working rules")
    text = RULES.read_text()
    check("always on: no applyTo", "applyTo" not in text)
    check("short: at most 650 words", len(text.split()) <= 650)
    check("are the same for every company: nothing of the test's company in them", not re.search(TEST_COMPANY, text, re.I))
    check("call the document-reviewer, with a fallback", "`document-reviewer`" in text and "`.claude/agents/document-reviewer.md`" in text)
    check("give the reviewer everything it asks for", all(w in text for w in ("who will read each", "what was asked for", "today's date", "where the company's and the job's files are")))
    check("one reviewer for all of a step's documents, also the sales rep's note", "one reviewer for all of them together" in text and "at most twice in each step" in text and "also the note to the sales rep" in text)
    check("review a document written after the review too", "or writing another document" in text)
    check("keep the notes to colleagues short", "at most 400 words" in text)
    check("say that the company's files can't loosen them", "never loosen them" in text)
    check("the README names them", "`quote-to-order`" in (PKG / "README.md").read_text())


def templates():
    print("== the templates for the company's files")
    texts = {str(f.relative_to(TEMPLATES)): f.read_text() for f in TEMPLATES.rglob("*") if f.is_file()}
    check("one for each of the company's files", sorted(texts) == [
        "company.md", "findings.md", "glossary.md", "materials.md", "past-jobs.md",
        "rules/pricing.md", "rules/suppliers.md", "rules/terms.md", "suppliers.md"])
    check("nothing of the test's company in them", not re.search(TEST_COMPANY, "".join(texts.values()), re.I))
    lines = [line for name, t in texts.items() if name.startswith("rules/") for line in t.splitlines() if line.startswith("- ")]
    ids = [m.group(1) for line in lines if (m := re.match(r"- \*\*([A-Z]\d+)\*\* ", line))]
    check("every rule has an id of its own and a reason", ids and len(ids) == len(lines) == len(set(ids)) and all(" *Why:* " in line for line in lines))
    named = set(re.findall(r"\b[PLTCS]\d+\b", "".join(texts.values())))
    check("every rule they name exists", named <= set(ids))
    check("what is left open is marked in one way, which the working rules know", all(t.count("[") == t.count("[fill in: ") for t in texts.values())
          and "`[fill in: …]`" in RULES.read_text())
    check("the approval table names the two roles only", lambda: set(re.findall(r"^\| .* \| (.*?)(?:, .*)? \|$", texts["company.md"].split("## Who approves what")[1], re.M))
          == {"Who approves", "---", "Sales rep", "Owner"})


def setup():
    print("== the setup skill and its script")
    skill, command = (SETUP / "SKILL.md").read_text(), "python3 .claude/skills/setup/scripts/company_files.py"
    check("name matches the folder, and only the user starts it", "\nname: setup\n" in skill and "\ndisable-model-invocation: true\n" in skill)
    check("allows the script's command as the steps write it", f"\nallowed-tools: Bash({command})\n" in skill and f"`{command}`" in skill.split("---", 2)[2])
    check("nothing of the test's company in it", not re.search(TEST_COMPANY, skill, re.I))
    check("the README names it", "`setup`" in (PKG / "README.md").read_text())
    names = sorted(str(f.relative_to(TEMPLATES)) for f in TEMPLATES.rglob("*") if f.is_file())
    with tempfile.TemporaryDirectory() as d:
        files = Path(d) / "quote-to-order"
        def run():
            r = subprocess.run([sys.executable, str(SETUP / "scripts" / "company_files.py")], cwd=d, capture_output=True, text=True)
            return r.stdout if r.returncode == 0 else f"exit {r.returncode}: {r.stderr}"
        subprocess.run(["git", "init", "-q"], cwd=d, check=True)
        first = run()
        check("creates every file from its template", lambda: all((files / n).read_text() == (TEMPLATES / n).read_text() for n in names)
              and all(f"CREATED quote-to-order/{n}\n" in first for n in names))
        marks = sum((TEMPLATES / n).read_text().count("[fill in: ") for n in names)
        check("lists every open mark with its line", first.count("\nOPEN ") == marks and "OPEN quote-to-order/company.md:5 " in first)
        ignored = lambda n: subprocess.run(["git", "check-ignore", "-q", f"quote-to-order/{n}"], cwd=d).returncode == 0
        check("keeps the two lists with real people and jobs out of git, and only those", lambda: [n for n in names if ignored(n)] == ["past-jobs.md", "suppliers.md"])
        second = run()
        check("a second run creates nothing", "CREATED" not in second and second.count("\nOPEN ") + second.startswith("OPEN ") == marks)
        # The company's own text, with a rule and a section that a newer template has and it doesn't
        own = "# Pricing\n\n## Margin\n\n- **P1** The target margin is 30%. *Why:* ours\n- **P2** Not used. *Why:* no floor\n"
        (files / "rules" / "pricing.md").write_text(own)
        (files / "glossary.md").unlink()
        third = run()
        check("never changes a file that is there, and creates one that is missing",
              (files / "rules" / "pricing.md").read_text() == own and "CREATED quote-to-order/glossary.md" in third and third.count("CREATED") == 1)
        check("names what a template has and the file doesn't", "MISSING quote-to-order/rules/pricing.md: P3\n" in third
              and "MISSING quote-to-order/rules/pricing.md: ## Landed cost\n" in third)
        check("a rule kept as \"Not used\" isn't missing", "pricing.md: P2" not in third and "pricing.md: P1" not in third)
        for n in names:
            (files / n).write_text(re.sub(r"\[fill in: [^\]]*\]", "x", (TEMPLATES / n).read_text()))
        check("says so when nothing is open, and what is next", lambda: "OPEN" not in (last := run()) and "MISSING" not in last and "NEXT" in last)
        subprocess.run(["git", "add", "-f", "quote-to-order/suppliers.md"], cwd=d, check=True)
        check("warns when git already has one of the two lists", "TRACKED quote-to-order/suppliers.md" in run())


def agent():
    print("== the document-reviewer")
    text = reviewer.AGENT.read_text()
    field = lambda key: re.search(rf"^{key}: (.*)$", text, re.M).group(1)
    check("name matches the file", field("name") == "document-reviewer")
    check("description: allowed when the user asks, never self-starting",
          "user explicitly asks" in field("description") and "never on your own initiative" in field("description"))
    # No Bash either, unlike the other reviewers in this repo: it reads outsiders' text
    check("reads only: no Write, Edit or Bash", field("tools") == "Read, Grep, Glob")
    check("says that it never edits, sends or approves", "never edit files, send anything or approve anything" in text)
    check("report format", all(w in text for w in ("BLOCKER <rule>", "SUGGESTION <rule>", "VERDICT <file>:")))
    check("judges each of several documents by itself", "Review each document by itself" in text)
    check("is the same for every company: nothing of the test's company in it",
          not re.search(TEST_COMPANY, text, re.I))
    check("the README names it", "`document-reviewer`" in (PKG / "README.md").read_text())


def test_documents():
    print("== the test documents")
    docs = reviewer.documents()
    for name, doc in docs.items():
        ids = [f["id"] for f in doc["fault"]]
        check(f"{name}: every fault fits its document exactly once, and has its own id, a weight and a description",
              lambda: reviewer.written(doc, "faults") != reviewer.written(doc, "clean") and len(set(ids)) == len(ids)
              and all(f["weight"] in ("heavy", "light") and f["what"] for f in doc["fault"]))
    clean = sorted(str(f.relative_to(DATA)) for f in DATA.glob("*/out/*/*.md"))
    tested = {f"{d['job']}/out/{d['document']}" for d in docs.values()}
    check("every document of ours is tested, except those the coffee job starts from", {c for c in clean if "/2027-03-08/" not in c} == tested)

    def on_the_day():
        with tempfile.TemporaryDirectory() as d:
            reviewer.prepare(docs["coffee-target"], "clean", d)
            seen = {str(f.relative_to(d)) for f in Path(d).rglob("*.md")}
        return "in/2027-03-23-dana.md" in seen and "in/2027-03-26-lotus.md" not in seen and "out/2027-03-29/comparison.md" not in seen
    check("a review sees nothing from after the document's day", on_the_day)


def figures():
    """The clean documents' figures, from the quotes. A clean document with a wrong figure would make a right finding look false."""
    print("== the clean documents' figures")
    def says(path, *values):
        text = (DATA / path).read_text()
        lost = [v for v in values if v not in text]
        check(f"{path}: {len(values)} figures" + (f"; not there: {lost}" if lost else ""), not lost)
    usd = lambda x: f"${x:,.2f}"
    up = lambda x: ceil(round(x * 1000, 6)) / 1000  # P6
    def landed(kilos, cny, cbm):  # FOB, L1 and L2
        goods = round(kilos * cny / 7.10, 2)
        return goods + round(goods * 0.06, 2) + 95 * max(2, cbm) + 180
    day = lambda d: f"{d.day} {d:%B}"

    kilos, rolls = ceil(8_240 / 75), 9
    lotus, carp, mekong = landed(kilos, 36, 0.7), 20_000 * 0.041 * 1.06 + 180, 8_240 * 0.132
    options = [lotus + rolls * 11 + 60, mekong + rolls * 11, carp + rolls * 11 + 60, lotus + rolls * 190 / 7.10 * 1.06]
    done = [date(2027, 1, 29) + timedelta(days=n + 35 + 8) for n in (40, 35, 45)]
    says("chips/out/2027-01-22/comparison.md", *map(usd, options), *(usd(o + 1_520 + 768) for o in options), *map(day, done),
         usd(options[1] - options[0]), usd(options[3] - options[0]), usd(rolls * 190 / 7.10 * 1.06 + 190 + 180))
    bag, label, box = up((lotus + 8_000 * 0.145) / 8_000 / 0.8), up((rolls * 11 + 60 + 8_000 * 0.045) / 8_000 / 0.8), up(1.92 / 0.8)
    total = 8_000 * (bag + label) + 400 * box + 170
    says("chips/out/2027-01-25/bid.md", f"${bag:.3f}", f"${label:.3f}", f"${box:.2f}", usd(8_000 * bag), usd(8_000 * label), usd(400 * box), usd(total), usd(total / 2),
         f"{date(2027, 1, 25) + timedelta(days=30):%A, %B %-d}")
    kilos = ceil(10_300 / 75)
    says("chips/out/2027-01-29/order-lotus.md", f"{kilos} kg", f"{kilos * 75:,} pieces", *(f"{kilos * 36 * x:,.2f}" for x in (1, 0.3, 0.7)),
         day(date(2027, 1, 29) + timedelta(days=40)))
    old, new = landed(334, 45, 2.4), landed(500, 40, 3.6)
    says("coffee/out/2027-03-29/comparison.md", usd(old), usd(new), usd(30_000 * 0.097), usd(50_000 * 0.072 * 1.06 + 180), usd(new - old),
         *(f"${x:.4f}" for x in (old / 30_060, old / 30_000, new / 45_000, new / 30_000, 3_996 / 50_000, 3_996 / 30_000)),
         day(date(2027, 6, 30) - timedelta(days=75)), day(date(2027, 6, 30) - timedelta(days=70)))
    boxes, cost = 1_250 * 1.375, old + 1_250 * 1.10
    first, match = 30_000 * 0.111 + boxes, 30_000 * 0.092 + boxes
    says("coffee/out/2027-04-01/to-dana.md", usd(first), usd(match), usd(first - cost), usd(match - cost), f"{100 * (first - cost) / first:.1f}%",
         f"{100 * (match - cost) / match:.1f}%", f"{100 * (2_760 - old) / 2_760:.1f}%", f"{100 * (3_330 - old) / 3_330:.1f}%")
    says("coffee/out/2027-04-02/bid.md", usd(match), "$2,239.38", "$2,239.37", f"{date(2027, 4, 2) + timedelta(days=30):%B %-d, %Y}",
         f"{date(2027, 6, 30) - timedelta(days=75):%B %-d}")


STAND_IN = r'''#!/usr/bin/env python3
import json, pathlib, sys
args = sys.argv[1:]
d = {"type": "result", "is_error": False, "total_cost_usd": 0.5, "duration_ms": 60000}
if "--json-schema" in args:
    planted = json.loads(pathlib.Path("key.json").read_text())
    reports = []
    for f in sorted(pathlib.Path("reports").iterdir()):
        agent = "by agent" in f.read_text()
        reports.append({"report": f.name, "faults": [{"id": p["id"], "found": agent, "quote": ""} for p in planted],
                        "others": [] if agent else [{"finding": "x", "verdict": "wrong", "must_fix": True, "why": ""}]})
    d["structured_output"] = {"reports": reports}
else:
    installed = pathlib.Path(".claude/agents/document-reviewer.md").is_file()
    assert installed == ("--agent" in args)
    d["result"] = "by agent" if installed else "by plain"
print(json.dumps(d))
'''


def runner():
    print("== the runner, with a stand-in for claude")
    with tempfile.TemporaryDirectory() as d:
        fake = Path(d) / "claude"
        fake.write_text(STAND_IN)
        fake.chmod(0o755)
        os.environ["CLAUDE_BIN"] = str(fake)
        docs = reviewer.documents()
        done = [reviewer.review("chips-bid", docs["chips-bid"], form, 1, reviewer.SIDES, "none", Path(d)) for form in reviewer.FORMS]
        del os.environ["CLAUDE_BIN"]
        rows, marked = [r for rs, _ in done for r in rs], [m for _, m in done]
        text = reviewer.summary(marked, rows, docs, reviewer.SIDES)
        check("six sessions, none failed", len(rows) == 6 and not any(r["is_error"] for _, _, r in rows))
        check("the marks go back to the right side, whatever the order", "| Heavy faults found, all runs | 5 of 5 | 0 of 5 |" in text
              and "| Other findings, clean: wrong (must fix) | 0 (0) | 1 (1) |" in text)
        check("the key stays out of what a reviewer gets", not any("key.json" in reviewer.prompt(doc, s) for doc in docs.values() for s in reviewer.SIDES))
        check("the costs are counted", "| Cost of the reviews, USD | 1.0 | 1.0 |" in text and "Marking: $1.00, 0 failed." in text)


SETUP_STAND_IN = r'''#!/usr/bin/env python3
import json, pathlib, subprocess, sys
args = sys.argv[1:]
d = {"type": "result", "is_error": False, "total_cost_usd": 0.5, "duration_ms": 60000, "result": "x"}
again = "--resume" in args
d["total_cost_usd"] = 1.0 if again else 0.5  # the running total, as claude gives it
if "--json-schema" in args:
    assert again or "Nora Lindqvist" in args[1]
    d["structured_output"] = {"reply": "around 25", "asked": ["N3"], "finished": again}
else:
    assert not pathlib.Path("hidden").exists() and "Nora Lindqvist" not in args[1]
    if args[1].startswith("/setup"):
        subprocess.run([sys.executable, ".claude/skills/setup/scripts/company_files.py"], check=True, capture_output=True)
    if again:
        assert args[1] == "around 25"
        f = pathlib.Path("quote-to-order/rules/pricing.md")
        f.write_text(f.read_text().replace("- **P2** ", "- **P2** 5% for Wicklow. "))
print(json.dumps(d))
'''


def trial_of_setup():
    print("== the trial of setup, with a stand-in for claude")
    sheet, key = ((setup_trial.DATA / "hidden" / f).read_text() for f in ("owner.md", "expected.md"))
    facts = set(re.findall(r"^\| (N\d+) \|", sheet, re.M))
    check("the key names only facts that the owner's sheet has", set(re.findall(r"\bN\d+\b", key)) <= facts)
    with tempfile.TemporaryDirectory() as d:
        fake, results = Path(d) / "claude", Path(d) / "results"
        fake.write_text(SETUP_STAND_IN)
        fake.chmod(0o755)
        os.environ["CLAUDE_BIN"] = str(fake)
        code = setup_trial.main(["--results", str(results)])
        del os.environ["CLAUDE_BIN"]
        check("both sides end when the owner says so, and the costs are counted", lambda: code == 0 and (results / "totals.tsv").read_text().split("\n")[1:3] == [
            f"{side}.1\tok\t1\t2.0\t1.0\t1.0\t0" for side in setup_trial.SIDES])
        rows = [line.split("\t") for line in (results / "checks.tsv").read_text().splitlines()]
        check("the script's marks are the key's lines marked (script)", rows[0][1:] == re.findall(r"^\| (K\d+) \|.*\*\(script\)\*", key, re.M))
        found = dict(zip(rows[0][1:], rows[1][1:]))
        check("they catch a 5% margin and a customer's name, and pass what is right", all(found[k] == "NO" for k in ("K1", "K2", "K3", "K12"))
              and all(found[k] == "yes" for k in ("K6", "K13", "K14", "K15", "K19")))
        check("the judge's copy doesn't show the side", not any("/setup" in f.read_text() or f.name == ".gitignore" for f in (results / "blind").rglob("*") if f.is_file()))


def install():
    print("== what APM installs")
    with tempfile.TemporaryDirectory() as d:
        run = lambda *a: subprocess.run(a, cwd=d, check=True, capture_output=True, text=True)
        def arrives():
            run("git", "init", "-q")
            run("apm", "init", "-y")
            run("apm", "install", str(PKG), "--target", "claude")
            return sorted(str(f.relative_to(d)) for f in (Path(d) / ".claude").rglob("*") if f.is_file()) == [
                ".claude/agents/document-reviewer.md", ".claude/rules/quote-to-order.md",
                *sorted(f".claude/skills/setup/{f.relative_to(SETUP)}" for f in SETUP.rglob("*") if f.is_file())]
        check("the reviewer in .claude/agents/, the working rules in .claude/rules/, setup with its templates in .claude/skills/, and nothing else", arrives)


if __name__ == "__main__":
    for part in (rules, templates, setup, agent, test_documents, figures, runner, trial_of_setup, install):
        part()
    print(f"{fails} failed" if fails else "all passed")
    sys.exit(1 if fails else 0)
