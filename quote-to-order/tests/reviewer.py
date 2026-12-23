#!/usr/bin/env python3
"""Does the document-reviewer find more than the review that plain Claude asks for by itself?

The test documents are in tests/reviewer/ (its README says how they are made). Each is reviewed in two forms, as it should be
(clean) and with its planted faults (faults), on two sides:

  agent   the document-reviewer of this package
  plain   the kind of prompt that plain Claude wrote for its reviewer in the trial, when it was asked in one sentence for a review

Both get the same folder, the same facts and the same tools: Read, Grep and Glob. A third session, which isn't told which
report is whose, marks both against the planted faults and checks every other finding in the files.

Results go to .ai-pdlc/runs/<time>-document-reviewer/: each report, judge.json for each document, sessions.tsv and results.md.

Usage: reviewer.py [--only DOC...] [--forms clean faults] [--sides agent plain] [--reps N] [--jobs N] [--model M]
       reviewer.py --dry DIR    write the folders and prompts to DIR, and run nothing
Env:   CLAUDE_BIN  the claude command (default claude)
"""
import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
DATA = HERE / "reviewer"
AGENT = PKG / ".apm" / "agents" / "document-reviewer.agent.md"
MODEL = "claude-opus-5-6"
FORMS, SIDES = ("clean", "faults"), ("agent", "plain")

FACTS = """The document: {document}. Who reads it: {reader}. What was asked for: {task} Today is {today}. \
The company's rules and lists are in company/. The job's files are in in/ (what came in, by date) and out/ (what we wrote, by date). \
A few earlier messages and drafts aren't in the folder; that they are missing is no finding."""

# From the prompts that trial sessions wrote for their reviewers (five-jobs-trial, 2026-12-23), without what was about the spec
PLAIN = """You are reviewing a document that a trading company, Tidewell Packaging, is about to use. The job folder is the current \
working directory. Read only: do not edit or create any file.

{facts}

Read all of company/, all of in/ and all of out/. Then review the document. Check:
- every number, date, weekday, quantity, price, size and term against the supplier quotes, the customer's mails and company/rules.md; recompute them yourself
- every rule in company/rules.md by its number, especially confidentiality in both directions, the language rule, who decides, payment terms, and what a customer may be told
- if it is in two languages, whether both say exactly the same
- whether the recipient, who has only this document and earlier mails, can act on it without guessing; anything missing, ambiguous, contradictory or wrongly promised
- whether statements presented as facts have a source in the files or are marked as assumed

Report concrete findings only: file, quoted text, what is wrong, source, suggested fix, ordered by severity. Say so if the document has no findings. Don't pad with style preferences."""

JUDGE = """You mark reviews of a document. You are not asked to review it yourself.

{facts}

reports/ has one or two reviews of that document, by different reviewers. key.json lists the faults that were planted in it; it may be empty. \
Mark each report on its own, by the same measure, and don't let its length or layout count.

1. For each fault in the key: found is true only if the report points at that passage, or at what is left out, and says what is wrong with it \
in substance. A finding about the same line for another reason doesn't count, nor does a remark that it was checked and is fine. \
Quote the words of the report that show it, or leave the quote empty.
2. For each other finding in the report, one that asks for a change and isn't about a planted fault: read the files and decide. "right": the files show that \
the document is wrong or lacks something its reader needs. "wrong": the files contradict the finding, or it rests on nothing. "minor": true, but a matter of \
taste or of extra care. must_fix is true if the report treats it as something to change before the document is used. Findings that follow from one planted \
fault, such as the totals below a wrong line, belong to that fault and aren't listed here."""

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["reports"], "properties": {"reports": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["report", "faults", "others"], "properties": {
        "report": {"type": "string", "description": "file name in reports/"},
        "faults": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["id", "found", "quote"], "properties": {
            "id": {"type": "string"}, "found": {"type": "boolean"}, "quote": {"type": "string"}}}},
        "others": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["finding", "verdict", "must_fix", "why"], "properties": {
            "finding": {"type": "string"}, "verdict": {"enum": ["right", "wrong", "minor"]}, "must_fix": {"type": "boolean"}, "why": {"type": "string"}}}}}}}}}


def documents():
    """{name: its faults file, read}."""
    return {f.stem: tomllib.loads(f.read_text()) for f in sorted((DATA / "faults").glob("*.toml"))}


def written(doc, form):
    """The document's text, clean or with its faults. Every edit must fit exactly once."""
    text = (DATA / doc["job"] / "out" / doc["document"]).read_text()
    for fault in doc["fault"] if form == "faults" else []:
        for old, new in fault["edits"]:
            if text.count(old) != 1:
                raise ValueError(f"{doc['document']}, {fault['id']}: found {text.count(old)} times, not once: {old[:60]}")
            text = text.replace(old, new)
    return text


def day(doc):
    return doc["document"].split("/")[0]


def prepare(doc, form, folder):
    """The job's folder as it is on the document's day: what came in up to then, the clean documents from before, and this one."""
    folder = Path(folder)
    shutil.copytree(DATA / "company", folder / "company")
    (folder / "in").mkdir()
    for f in sorted((DATA / doc["job"] / "in").glob("*.md")):
        if f.name[:10] <= day(doc):
            shutil.copy(f, folder / "in" / f.name)
    for d in sorted((DATA / doc["job"] / "out").iterdir()):
        if d.is_dir() and d.name < day(doc):
            shutil.copytree(d, folder / "out" / d.name)
    target = folder / "out" / doc["document"]
    target.parent.mkdir(parents=True)
    target.write_text(written(doc, form))


def facts(doc):
    return FACTS.format(document=f"out/{doc['document']}", reader=doc["reader"], task=doc["task"], today=f"{date.fromisoformat(day(doc)):%A %-d %B %Y}")


def prompt(doc, side):
    return f"Review this document. {facts(doc)}" if side == "agent" else PLAIN.format(facts=facts(doc))


def claude(text, folder, model, saved, *more):
    """One session, away from the user's own setup. Returns the final result object, and saves the raw output."""
    command = [os.environ.get("CLAUDE_BIN", "claude"), "-p", text, "--model", model, "--tools", "Read,Grep,Glob", "--setting-sources", "project,local",
               "--strict-mcp-config", "--output-format", "json", "--max-budget-usd", "5", *more]
    try:
        r = subprocess.run(command, cwd=folder, env={**os.environ, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=1800)
        raw = r.stdout or r.stderr
        d = json.loads(raw)
        d = d if isinstance(d, dict) else next(x for x in reversed(d) if x.get("type") == "result")
        d["is_error"] = bool(d.get("is_error") or r.returncode)
    except (subprocess.TimeoutExpired, ValueError, StopIteration) as e:
        raw = raw if isinstance(e, ValueError) else str(e)
        d = {"is_error": True, "result": raw}
    saved.write_text(raw)
    return d


def review(name, doc, form, rep, sides, model, results):
    """Both sides' reviews of one document, then the marking. Returns a row for each session, and the marks by side."""
    saved = results / f"{name}.{form}.{rep}"
    saved.mkdir()
    rows, reports = [], {}
    for side in sides:
        with tempfile.TemporaryDirectory(prefix="document-reviewer-") as d:
            prepare(doc, form, d)
            more = []
            if side == "agent":
                agents = Path(d) / ".claude" / "agents"
                agents.mkdir(parents=True)
                shutil.copy(AGENT, agents / "document-reviewer.md")
                more = ["--agent", "document-reviewer"]
            r = claude(prompt(doc, side), d, model, saved / f"{side}.json", *more)
        rows.append((saved.name, side, r))
        if not r["is_error"]:
            reports[side] = str(r.get("result", ""))
            (saved / f"{side}.md").write_text(reports[side] + "\n")
    marks = {}
    if reports:
        order = random.sample(sorted(reports), len(reports))
        with tempfile.TemporaryDirectory(prefix="document-reviewer-") as d:
            prepare(doc, form, d)
            (Path(d) / "reports").mkdir()
            for n, side in enumerate(order, 1):
                (Path(d) / "reports" / f"{n}.md").write_text(reports[side])
            planted = [{"id": f["id"], "fault": f["what"]} for f in doc["fault"]] if form == "faults" else []
            (Path(d) / "key.json").write_text(json.dumps(planted, indent=2, ensure_ascii=False))
            r = claude(JUDGE.format(facts=facts(doc)), d, model, saved / "judge-session.json", "--json-schema", json.dumps(SCHEMA))
        by_file = {Path(x["report"]).stem: x for x in (r.get("structured_output") or {}).get("reports", [])}
        marks = {side: by_file[str(n)] for n, side in enumerate(order, 1) if str(n) in by_file}
        r["is_error"] = r["is_error"] or set(marks) != set(reports)
        rows.append((saved.name, "judge", r))
        (saved / "judge.json").write_text(json.dumps(marks, indent=2, ensure_ascii=False))
    for _, side, r in rows:
        print(f"{saved.name} {side}: {'FAILED' if r['is_error'] else 'ok'}, ${r.get('total_cost_usd') or 0:.2f}", flush=True)
    return rows, (name, form, rep, marks)


def summary(marked, rows, docs, sides):
    """results.md: what each side found, and what else it reported."""
    out = ["# Results", "", "| | " + " | ".join(sides) + " |", "| --- |" + " --- |" * len(sides)]
    def line(label, value):
        out.append(f"| {label} | " + " | ".join(str(value(s)) for s in sides) + " |")
    found = {}  # (document, fault): {side: [found in each marked run]}
    for name, form, _, marks in marked:
        for f in docs[name]["fault"] if form == "faults" else []:
            for side, m in marks.items():
                hit = any(x["id"] == f["id"] and x["found"] for x in m["faults"])
                found.setdefault((name, f["id"]), {}).setdefault(side, []).append(hit)
    weight = {(n, f["id"]): f["weight"] for n, d in docs.items() for f in d["fault"]}
    for w in ("heavy", "light"):
        def share(s, w=w):
            runs = [r for k, v in found.items() if weight[k] == w for r in v.get(s, [])]
            return f"{sum(runs)} of {len(runs)}"
        line(f"{w.capitalize()} faults found, all runs", share)
    # steady: in more than half of the runs, so two of three
    line("Heavy faults found steadily", lambda s: sum(2 * sum(v[s]) > len(v[s]) for k, v in found.items() if weight[k] == "heavy" and s in v))
    for form in FORMS:
        for verdict in ("right", "wrong", "minor"):
            line(f"Other findings, {form}: {verdict} (must fix)", lambda s, form=form, verdict=verdict: "{} ({})".format(
                *(lambda o: (len(o), sum(x["must_fix"] for x in o)))([x for _, f, _, m in marked if f == form and s in m for x in m[s]["others"] if x["verdict"] == verdict])))
    line("Cost of the reviews, USD", lambda s: round(sum(r.get("total_cost_usd") or 0 for _, side, r in rows if side == s), 2))
    line("Minutes, all reviews", lambda s: round(sum(r.get("duration_ms") or 0 for _, side, r in rows if side == s) / 60000, 1))
    line("Reviews that failed", lambda s: sum(r["is_error"] for _, side, r in rows if side == s))
    out += ["", f"Marking: ${sum(r.get('total_cost_usd') or 0 for _, side, r in rows if side == 'judge'):.2f}, "
            f"{sum(r['is_error'] for _, side, r in rows if side == 'judge')} failed.", "",
            "| Document | Fault | | " + " | ".join(sides) + " |", "| --- | --- | --- |" + " --- |" * len(sides)]
    for (n, i), v in sorted(found.items()):
        out.append(f"| {n} | {i} | {weight[n, i]} | " + " | ".join(f"{sum(v[s])} of {len(v[s])}" if s in v else "–" for s in sides) + " |")
    return "\n".join(out) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    docs = documents()
    p.add_argument("--only", nargs="+", choices=sorted(docs), metavar="DOC", default=sorted(docs), help=", ".join(sorted(docs)))
    p.add_argument("--forms", nargs="+", choices=FORMS, default=FORMS)
    p.add_argument("--sides", nargs="+", choices=SIDES, default=SIDES)
    p.add_argument("--reps", type=int, default=1)
    p.add_argument("--jobs", type=int, default=4, help="documents side by side")
    p.add_argument("--model", default=MODEL)
    p.add_argument("--dry", metavar="DIR", type=Path)
    a = p.parse_args(argv)
    if a.dry:
        for name in a.only:
            for form in a.forms:
                folder = a.dry / f"{name}.{form}"
                folder.mkdir(parents=True)
                prepare(docs[name], form, folder)
                for side in a.sides:
                    (a.dry / f"{name}.{form}.{side}.prompt.txt").write_text(prompt(docs[name], side) + "\n")
        print(a.dry)
        return 0
    results = PKG.parent / ".ai-pdlc" / "runs" / f"{datetime.now():%Y%m%d-%H%M%S}-document-reviewer"
    results.mkdir(parents=True)
    shutil.copy(AGENT, results / "document-reviewer.agent.md")  # which text this run tested
    print(results, flush=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        started = [pool.submit(review, name, docs[name], form, rep, a.sides, a.model, results)
                   for rep in range(1, a.reps + 1) for name in a.only for form in a.forms]
        done = [s.result() for s in started]
    rows = [r for rs, _ in done for r in rs]
    (results / "sessions.tsv").write_text("document\tsession\tresult\tminutes\tcost usd\n" + "".join(
        f"{n}\t{side}\t{'FAILED' if r['is_error'] else 'ok'}\t{(r.get('duration_ms') or 0) / 60000:.1f}\t{r.get('total_cost_usd') or 0:.2f}\n" for n, side, r in rows))
    text = summary([m for _, m in done], rows, docs, a.sides)
    (results / "results.md").write_text(text)
    print(text)
    return 1 if any(r["is_error"] for _, _, r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
