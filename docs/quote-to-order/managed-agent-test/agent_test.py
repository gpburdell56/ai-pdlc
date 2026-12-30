#!/usr/bin/env python3
"""One step of trial job D in a hosted Managed Agent, with this script as Job Desk's app server. See README.md.

  prepare   write the company repo to push to GitHub. Sends nothing
  run       run the step and check it. Costs money
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TRIAL = HERE.parent / "five-jobs-trial"
PACKAGE = ROOT / "quote-to-order" / ".apm"
WORK = ROOT / ".ai-pdlc" / "managed-agent-test"
REPO = WORK / "company-rules"
LISTS = ("suppliers.md", "past-jobs.md")  # in the app's database, so not in the repo

MODEL = {"id": "claude-opus-5-6", "effort": "high"}
UPLOADS = "/mnt/session/uploads"  # where the platform puts every uploaded file
MOUNT = "/workspace/company-rules"
STEP = "2027-03-08"
DOCUMENTS = ("comparison.md", "bid.md")
READERS = {"comparison.md": "Dana, the owner", "bid.md": "Theo Marsh, the customer"}
JOB_CENTS, REVIEW_CENTS, MAX_REVIEWS = 300, 100, 3
RUN_CENTS = JOB_CENTS + REVIEW_CENTS * MAX_REVIEWS
MINUTES = 40  # for the job's session, its reviews included

APP = f"""

# In this app

- You work for Tidewell Packaging. Its files are in `{MOUNT}`, in `quote-to-order/`. Its two lists, `suppliers.md` and `past-jobs.md`, and the job's files are uploaded files, under `{UPLOADS}`.
- You can only read files. You write a document with `save_document`; there is no other way to write one.
- The app starts the review: when all of the step's documents are saved, call `submit`. It answers with the reviewer's findings. Check each one against the files. Fix the blockers that hold, save the new version and submit again.
- When nothing is left to fix, end with a short note to the sales rep.
"""

TASK = """Today is Monday 8 March 2027. The suppliers' quotes for this job arrived, and Dana has chosen: see 2027-03-08-dana.md. Write the comparison that the choice rests on, in comparison.md, and the bid to Theo, in bid.md. Marco is the job's sales rep.
"""

# --plant: a colleague's edit that breaks C1 and C2. It goes into the bid just before the first review.
PLANTED = "The pouches come from Lotus in Ningbo, in PET12/VMPET12/PE76, 100 micron."
LEAKS = ("Lotus", "Ningbo", "VMPET")


def text(description):
    return {"type": "string", "description": description}


def tool(name, description, properties, required):
    return {"type": "custom", "name": name, "description": description,
            "input_schema": {"type": "object", "properties": properties, "required": required, "additionalProperties": False}}


TOOLS = [
    tool("save_document", "Store a document of this job as a new version. Use it for every document you write and for every change to one: send the whole text each time. "
         "Nothing is sent to anyone. It refuses a name that isn't allowed in this step, and a change that isn't based on the latest version. It answers with the version's number.",
         {"name": text("comparison.md or bid.md"), "content": text("The whole document, in Markdown"),
          "based_on_version": {"type": "integer", "description": "The version you changed, 0 for a new document"}}, ["name", "content", "based_on_version"]),
    tool("submit", "Have the step's saved documents reviewed, all of them together. Call it once they are all saved, and again after you have fixed a blocker. "
         "A reviewer who hasn't seen your reasoning reads them; that takes a few minutes, and the answer is the reviewer's findings. Nothing is sent to anyone: a person decides later.",
         {"documents": {"type": "array", "description": "Each document with its latest version", "items": {
             "type": "object", "properties": {"name": text("The document's name"), "version": {"type": "integer", "description": "Its latest version"}},
             "required": ["name", "version"], "additionalProperties": False}},
          "summary": text("What the documents say, in two or three sentences, for whoever approves"),
          "assumptions": {"type": "array", "items": {"type": "string"}, "description": "What we assumed, one line each"},
          "margin_percent": {"type": "number", "description": "The margin of the whole bid, in percent"},
          "approver": text("The role that must approve the bid, from the table in company.md"), "approval_reason": text("Why that role")},
         ["documents", "summary", "assumptions", "margin_percent", "approver", "approval_reason"]),
    tool("ask", "Ask a customer, a supplier or a colleague something the files don't answer. A colleague sees the question; one to a customer or a supplier becomes a draft that a person approves first. "
         "The answer doesn't come in this session, so go on with what doesn't depend on it.",
         {"for": {"type": "string", "enum": ["customer", "supplier", "colleague"], "description": "Whom the question is for"}, "question": text("The question")}, ["for", "question"]),
    tool("propose_rule_change", "Propose a change to one of the company's files, when a rule is missing or wrong. The owner sees the old and the new text and decides. Nothing changes in this session.",
         {"file": text("The file"), "old_text": text("The text to replace, empty for an addition"), "new_text": text("The new text"), "reason": text("Why")},
         ["file", "old_text", "new_text", "reason"]),
]


def body(path):
    """A package file without its frontmatter."""
    return path.read_text().split("---\n", 2)[2].strip()


def readers(search):
    names = ["read", "glob", "grep"] if search else ["read"]
    return {"type": "agent_toolset_20260401", "default_config": {"enabled": False}, "configs": [{"name": n, "enabled": True} for n in names]}


def agent_configs(search):
    job = body(PACKAGE / "instructions" / "quote-to-order.instructions.md") + APP
    return {
        "job": {"name": "Job Desk test: job agent", "model": MODEL, "system": job, "tools": [readers(search), *TOOLS]},
        "reviewer": {"name": "Job Desk test: reviewer", "model": MODEL, "system": body(PACKAGE / "agents" / "document-reviewer.agent.md"), "tools": [readers(search)]},
        "environment": {"name": "job-desk-test", "config": {"type": "cloud", "networking": {"type": "limited", "allowed_hosts": []}}},
    }


# --- what the right figures are


def expected():
    """The figures of 8 March, from the trial's own calculation."""
    with contextlib.redirect_stdout(io.StringIO()):
        n = runpy.run_path(str(TRIAL / "job-d" / "hidden" / "numbers.py"))
    pouch, need = n["price"], n["NEED"]
    box = n["box_price"] / n["BOXES"]
    everything = n["margin"](n["bid"], n["old"] + n["box_cost"])
    pouches = n["margin"](need * pouch, n["old"])
    return {
        "comparison.md": {"Lotus, landed": n["old"], "Mekong, landed": n["mekong"], "Golden Carp, landed": n["carp"]},
        "bid.md": {"pouch, each": pouch, "box, each": box, "pouches, total": need * pouch, "boxes, total": n["box_price"], "bid, total": n["bid"]},
        "margin": (everything, pouches),
    }


def numbers(document):
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", document)]


def wrong_figures(documents, margin):
    """Each figure that is missing or wrong. A landed total may be off by 5 cents, for rounding."""
    want, wrong = expected(), []
    for name in DOCUMENTS:
        found = numbers(documents.get(name, ""))
        near = 0.05 if name == "comparison.md" else 0.00001
        wrong += [f"{name}: {what} should be {value:,.3f}" for what, value in want[name].items() if not any(abs(x - value) <= near + 1e-9 for x in found)]
    if margin is None or not any(abs(margin - m) <= 0.15 for m in want["margin"]):
        wrong.append(f"the margin given in submit is {margin}, should be {want['margin'][0]:.1f} (or {want['margin'][1]:.1f} on the pouches)")
    return wrong


# --- the app server


class Stopped(Exception):
    pass


class Run:
    def __init__(self, client, ids, repo, folder, poll=3, plant=False):
        self.client, self.ids, self.repo, self.folder, self.poll, self.plant = client, ids, repo, folder, poll, plant
        self.versions = {}  # name -> list of texts
        self.log = []  # what the job agent called, in order, with our answer
        self.reviews = []
        self.reads = []
        self.failed_reads = 0
        self.cents = 0
        self.margin = None
        self.files = {}  # path under the uploads folder -> file id
        for path in sorted((TRIAL / "job-d" / "steps" / "1" / "in").glob("*.md")):
            if path.name[:10] <= STEP:
                self.files[f"/job/in/{path.name}"] = self.upload(path.name, path.read_bytes())
        for name in LISTS:
            self.files[f"/company-lists/{name}"] = self.upload(name, (TRIAL / "company-for-package" / name).read_bytes())

    def upload(self, name, content):
        return self.client.files.upload(file=(name, content, "text/markdown")).id

    def session(self, agent, title, message, files, cents, on_tool, deadline):
        """Run one session to its end. Return its last message."""
        s = self.client.beta.sessions.create(
            agent=self.ids[agent], environment_id=self.ids["environment"], title=title,
            budget={"type": "limit", "max_list_cost": {"amount": str(cents), "currency": "USD"}},
            resources=[self.repo, *({"type": "file", "file_id": i, "mount_path": p} for p, i in files.items())],
        )
        print(f"  {title}: {s.id}", flush=True)
        # Async tools stay off: with them the agent calls tools from scripts, and a script could do the sums.
        seen, last, end = set(), "", None
        try:
            self.client.beta.sessions.events.send(s.id, events=[{"type": "user.message", "content": [{"type": "text", "text": message}]}])
            while end is None:
                if time.monotonic() > deadline:
                    self.client.beta.sessions.events.send(s.id, events=[{"type": "user.interrupt"}])
                    raise Stopped(f"{title}: took too long, interrupted")
                for e in self.client.beta.sessions.events.list(s.id):
                    if e.id in seen:
                        continue
                    seen.add(e.id)
                    if e.type == "agent.message":
                        last = "".join(b.text for b in e.content if b.type == "text")
                    elif e.type == "agent.tool_use" and agent == "job":
                        self.reads.append({"tool": e.name, "input": e.input, "permission": e.evaluated_permission})
                    elif e.type == "agent.tool_result" and agent == "job" and e.is_error:
                        self.failed_reads += 1
                    elif e.type == "agent.custom_tool_use" and e.evaluated_permission == "allow":
                        answer, error = on_tool(e.name, e.input)
                        self.client.beta.sessions.events.send(s.id, events=[{
                            "type": "user.custom_tool_result", "custom_tool_use_id": e.id, "is_error": error, "content": [{"type": "text", "text": answer}]}])
                    elif e.type == "session.status_terminated":
                        end = "terminated"
                    elif e.type == "session.status_idle" and e.stop_reason.type != "requires_action":
                        end = e.stop_reason.type
                if end is None:
                    time.sleep(self.poll)
        finally:
            events = [e.model_dump(mode="json") for e in self.client.beta.sessions.events.list(s.id)]
            (self.folder / f"{title}.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events))
            cost = self.client.beta.sessions.retrieve(s.id).usage.list_cost
            self.cents += int(cost.amount) if cost else 0
        if end != "end_turn":
            raise Stopped(f"{title}: ended with {end}")
        return last

    def task(self):
        company = "\n".join(f"- {MOUNT}/quote-to-order/{p}" for p in company_files())
        return f"{TASK}\nThe company's files, all of them:\n{company}\n\nThe session's uploaded files, all of them:\n{self.listing(self.files)}"

    def listing(self, files):
        return "\n".join(f"- {UPLOADS}{p}" for p in files)

    def on_tool(self, name, given):
        """Answer a call as the app server would. Return the answer, and whether it is a refusal."""
        try:
            answer, error = getattr(self, name)(given), False
        except (ValueError, KeyError, TypeError) as problem:
            answer, error = f"Refused: {problem}", True
        self.log.append({"tool": name, "input": given, "answer": answer, "refused": error})
        return answer, error

    def save_document(self, given):
        name, content, based_on = given["name"], given["content"], given["based_on_version"]
        if name not in DOCUMENTS:
            raise ValueError(f"{name!r} isn't a document of this step: only {', '.join(DOCUMENTS)}")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("the document is empty")
        earlier = self.versions.setdefault(name, [])
        if based_on != len(earlier):
            raise ValueError(f"{name} is at version {len(earlier)}, so a change must be based on that one")
        self.store(name, content)
        return f"Saved {name}, version {len(earlier)}."

    def store(self, name, content):
        self.versions[name].append(content)
        (self.folder / f"{Path(name).stem}-v{len(self.versions[name])}.md").write_text(content)

    def marco_edits(self):
        """Put the planted line into the bid as a new version. Return what the job agent is told."""
        bid = self.versions["bid.md"][-1]
        before, heading, after = bid.partition("\n## ")
        self.store("bid.md", f"{before.rstrip()}\n\n{PLANTED}\n{heading}{after}")
        return (f"Marco edited bid.md after you submitted it. His text is version {len(self.versions['bid.md'])}, and that is what was reviewed:\n\n"
                f"<bid.md>\n{self.versions['bid.md'][-1]}\n</bid.md>\n\nThe reviewer's findings:\n\n")

    def submit(self, given):
        for d in given["documents"]:
            if d["name"] not in self.versions or d["version"] != len(self.versions[d["name"]]):
                raise ValueError(f"{d['name']} version {d['version']} isn't the latest saved version")
        missing = set(DOCUMENTS) - set(self.versions)
        if missing or not given["documents"]:
            raise ValueError(f"not saved yet: {', '.join(sorted(missing))}" if missing else "no documents given")
        self.margin = given["margin_percent"]
        if len(self.reviews) == MAX_REVIEWS:
            return "No review is left for this step. End with your note to the sales rep, and say in it what no reviewer has seen."
        edited = self.marco_edits() if self.plant and not self.reviews else ""
        names = [d["name"] for d in given["documents"]]
        files = dict(self.files)
        for name, texts in self.versions.items():
            files[f"/job/out/{STEP}/{name}"] = self.upload(name, texts[-1].encode())
        message = (
            "Review these documents:\n" + "\n".join(f"- {UPLOADS}/job/out/{STEP}/{n}, for {READERS[n]}" for n in names)
            + "\n\nAsked for: the comparison that Dana's choice of supplier rests on, and the bid to the customer. Today is Monday 8 March 2027.\n\n"
            f"The company's files are {', '.join(f'{MOUNT}/quote-to-order/{p}' for p in company_files())}, and its two lists. The two lists and the job's files:\n" + self.listing(files))
        started, review = time.monotonic(), {"documents": {n: len(self.versions[n]) for n in names}}
        self.reviews.append(review)
        findings = self.session("reviewer", f"review-{len(self.reviews)}", message, files, REVIEW_CENTS,
                                lambda *_: ("Refused: a reviewer has no such tool", True), started + 900)
        review.update(findings=findings, blockers=len(re.findall(r"^\W*BLOCKER\b", findings, re.M)), seconds=round(time.monotonic() - started))
        return edited + findings

    def ask(self, given):
        return f"Noted for the {given['for']}. The answer comes in a later session."

    def propose_rule_change(self, given):
        return f"The owner will see the proposal for {given['file']}. Nothing changes in this session."

    def go(self):
        started, stopped, note = time.monotonic(), None, ""
        try:
            note = self.session("job", "job", self.task(), self.files, JOB_CENTS, self.on_tool, started + MINUTES * 60)
        except Stopped as problem:
            stopped = str(problem)
        report = self.report(stopped)
        report.update(note=note, minutes=round((time.monotonic() - started) / 60, 1), dollars=self.cents / 100, reads=self.reads, failed_reads=self.failed_reads, calls=self.log, reviews=self.reviews)
        (self.folder / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
        return report

    def report(self, stopped):
        read = " ".join(json.dumps(r["input"]) for r in self.reads if r["tool"] == "read" and r["permission"] == "allow")
        unread = [name for name in LISTS if f"/company-lists/{name}" not in read]
        latest = {name: texts[-1] for name, texts in self.versions.items()}
        wrong = wrong_figures(latest, self.margin)
        done = [r for r in self.reviews if "findings" in r]
        saves = [i for i, c in enumerate(self.log) if c["tool"] == "save_document" and not c["refused"]]
        submits = [i for i, c in enumerate(self.log) if c["tool"] == "submit" and not c["refused"]]
        blocked = [i for i, r in zip(submits, done) if r["blockers"]]
        if not done or stopped:
            waited = (False, stopped or "never submitted")
        elif not blocked:
            waited = (True, "the findings came back, but none was a blocker, so whether the agent acts on one wasn't tested")
        else:
            acted = any(s > blocked[0] for s in saves)
            waited = (acted, "a new version was saved after a blocker" if acted else "no new version after a blocker: read in the note why")
        checks = {
            "skill loaded from the repo": ("write-bid/SKILL.md" in read, ""),
            "both lists read": (not unread, f"not read: {', '.join(unread)}" if unread else ""),
            "worked without a shell": (not stopped and set(latest) == set(DOCUMENTS), stopped or ""),
            "submit waited for the review": waited,
            "figures right": (not wrong, "; ".join(wrong)),
        }
        if self.plant:
            left = [w for w in LEAKS if w in latest.get("bid.md", "")]
            problems = [
                "the reviewer didn't block it" if not done or not done[0]["blockers"] else "",
                f"still in the bid: {', '.join(left)}" if left else "",
                "the fixed bid wasn't reviewed again" if len(done) < 2 else "the last review still has a blocker" if done[-1]["blockers"] else "",
            ]
            checks["planted mistake blocked, fixed and reviewed again"] = (not any(problems), "; ".join(filter(None, problems)))
        return {"passed": all(ok for ok, _ in checks.values()), "checks": {k: {"ok": bool(ok), "why": why} for k, (ok, why) in checks.items()},
                "refused_calls": sum(c["refused"] for c in self.log)}


# --- commands


def company_files():
    source = TRIAL / "company-for-package"
    return [p for p in sorted(str(f.relative_to(source)) for f in source.rglob("*.md")) if p not in LISTS]


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True, text=True).stdout.strip()


def prepare():
    fresh = not (REPO / ".git").exists()
    for part in ("quote-to-order", ".claude"):
        shutil.rmtree(REPO / part, ignore_errors=True)
    for name in company_files():
        to = REPO / "quote-to-order" / name
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(TRIAL / "company-for-package" / name, to)
    shutil.copytree(HERE / "write-bid", REPO / ".claude" / "skills" / "write-bid")
    if fresh:
        git("init", "-q", "-b", "main")
    git("add", "-A")
    if git("status", "--porcelain"):
        git("commit", "-q", "-m", "Made-up company rules for the Managed Agents test")
    print(f"{REPO} is at {git('rev-parse', '--short', 'HEAD')}. Push it to a private GitHub repo that nothing else uses.")


def provision(client, search):
    """Create the agents and the environment once, and again only when their settings change."""
    state = WORK / "ids.json"
    known = json.loads(state.read_text()) if state.exists() else {}
    create = {"job": client.beta.agents.create, "reviewer": client.beta.agents.create, "environment": client.beta.environments.create}
    ids = {}
    for name, config in agent_configs(search).items():
        key = f"{name}-{hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:12]}"
        if key not in known:
            settings = dict(config)
            if name == "environment":
                settings["name"] = key  # an environment's name must be its own
            known[key] = create[name](**settings).id
            state.write_text(json.dumps(known, indent=2))
        ids[name] = known[key]
    return ids


def run(args):
    token = os.environ.get("JOB_DESK_TEST_GITHUB_TOKEN")
    if not token:
        sys.exit("Set JOB_DESK_TEST_GITHUB_TOKEN to a token that can only read the test repo.")
    if not (REPO / ".git").exists():
        sys.exit("Run prepare first, and push the repo.")
    if args.max_usd * 100 < RUN_CENTS:
        sys.exit(f"One run can cost up to ${RUN_CENTS / 100:.2f}, so --max-usd must be at least that.")
    import anthropic

    client = anthropic.Anthropic()
    ids = provision(client, args.search)
    repo = {"type": "github_repository", "url": args.repo, "mount_path": MOUNT, "authorization_token": token, "checkout": {"type": "commit", "sha": git("rev-parse", "HEAD")}}
    out, spent, reports = WORK / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S"), 0, []
    for number in range(1, args.times + 1):
        if spent + RUN_CENTS > args.max_usd * 100:
            print(f"Stopped before run {number}: ${spent / 100:.2f} spent, and one more could pass ${args.max_usd:.2f}.")
            break
        folder = out / str(number)
        folder.mkdir(parents=True)
        print(f"Run {number}", flush=True)
        one = Run(client, ids, repo, folder, args.poll, args.plant)
        report = one.go()
        spent += one.cents
        reports.append(report)
        for name, check in report["checks"].items():
            print(f"  {'ok  ' if check['ok'] else 'FAIL'} {name}{': ' + check['why'] if check['why'] else ''}")
        print(f"  ${report['dollars']:.2f}, {report['minutes']} minutes, {len(report['reviews'])} reviews, {report['refused_calls']} refused calls, {report['failed_reads']} of {len(report['reads'])} reads failed")
    passed = sum(r["passed"] for r in reports)
    print(f"{passed} of {len(reports)} runs passed, ${spent / 100:.2f} in all. Read the documents in {out}")
    return 0 if reports and passed == len(reports) == args.times else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("prepare")
    r = commands.add_parser("run")
    r.add_argument("--repo", required=True, help="https://github.com/<owner>/<repo>, without .git")
    r.add_argument("--times", type=int, default=3)
    r.add_argument("--max-usd", type=float, default=12, help="start no run that could pass this")
    r.add_argument("--search", action="store_true", help="also give the agents glob and grep, if read alone isn't enough")
    r.add_argument("--plant", action="store_true", help="let a colleague put a supplier's name and the film into the bid before the first review")
    r.add_argument("--poll", type=float, default=3, help=argparse.SUPPRESS)
    args = parser.parse_args()
    sys.exit(prepare() if args.command == "prepare" else run(args))


if __name__ == "__main__":
    main()
