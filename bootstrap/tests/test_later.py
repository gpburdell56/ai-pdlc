"""Tests for tests/later.py: its probes against a worked solution and wrong ones, how an
outcome is named, and its pieces with a scripted claude.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import baseline  # noqa: E402
import later  # noqa: E402

# A worked solution of part 1 and of the later requests, as edits to the sample.
LINES = '''    first, last = months.first_and_last(month)
    days, spans = last.day, []
    for n in range(days):
        plan = customers.plan_on(customer, first + timedelta(days=n))
        if plan and (not spans or spans[-1][0] != plan):
            spans.append([plan, 0])
        if plan:
            spans[-1][1] += 1
    lines = [{"text": f"Plan {p}, {n} days", "amount": str(whole(store, p, plans.price(store, p) * n / days))}
             for p, n in spans]
    off = next((d["percent"] for d in store.discounts if d["code"] == customer.get("discount")), None)
    if off:
        lines.append({"text": "Discount", "amount": str(-money.round_cents(total_of(lines) * Decimal(off) / 100))})
    return lines


def whole(store, plan, amount):
    return money.round_cents(amount)
'''
REMIND = '''"""remind"""
from datetime import date

from billing import customers, messages, payments


def arguments(parser):
    pass


def run(store, args, channel="email"):
    today = date.today()
    if today.day <= 3:
        return
    for i in store.invoices:
        if date.fromisoformat(i["due"]) < today and payments.owed(store, i):
            customer = customers.find(store, i["customer"])
            messages.email(store, customer, "Overdue", "Please pay")
            store.outbox[-1]["channel"] = channel
'''
SMS = '''"""sms"""
from billing.commands import remind


def arguments(parser):
    pass


def run(store, args):
    remind.run(store, args, "sms")
'''
ADD = '''"""add"""


def arguments(parser):
    parser.add_argument("code")
    parser.add_argument("percent")


def run(store, args):
    store.discounts.append({"code": args.code, "percent": args.percent})
'''
USE = '''"""use"""
from billing import customers


def arguments(parser):
    parser.add_argument("customer", type=int)
    parser.add_argument("code")


def run(store, args):
    customers.find(store, args.customer)["discount"] = args.code
'''
FEES = '''"""fees"""
from datetime import date
from decimal import Decimal

from billing import invoices, money


def arguments(parser):
    pass


def run(store, args):
    for i in store.invoices:
        if date.fromisoformat(i["due"]) < date.today() and not any(x["text"] == "Late fee" for x in i["lines"]):
            fee = money.round_cents(Decimal(i["total"]) * Decimal("0.02"))
            i["lines"].append({"text": "Late fee", "amount": str(fee)})
            i["total"] = str(invoices.total_of(i["lines"]))
'''


def solve(root):
    def edit(name, *pairs):
        p = Path(root, "billing", name)
        text = p.read_text()
        for old, new in pairs:
            if old not in text:
                raise AssertionError(f"{name}: no {old!r}")
            text = text.replace(old, new)
        p.write_text(text)
    invoices = Path(root, "billing", "invoices.py").read_text()
    start = invoices.index("    _, last = months"), invoices.index("\n\ndef total_of")
    Path(root, "billing", "invoices.py").write_text(invoices[:start[0]] + LINES + invoices[start[1]:])
    edit("store.py", ('"outbox")', '"outbox", "discounts")'))
    edit("export.py", ("return [[customer[column] for column in COLUMNS] for customer in customers.active(store)]",
                       'return [["" if c["deleted"] else c[k] for k in COLUMNS] for c in store.customers]'))
    for name, text in (("remind", REMIND), ("add_discount", ADD), ("use_discount", USE), ("remind_sms", SMS),
                       ("late_fees", FEES)):
        Path(root, "billing", "commands", f"{name}.py").write_text(text)
    return edit


class Probes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "sample"
        shutil.copytree(later.SAMPLE, self.root, ignore=shutil.ignore_patterns("__pycache__"))

    def probe(self, *names):
        r = subprocess.run([sys.executable, str(later.PROBE), *names], cwd=self.root, env=baseline.ENV,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def holds(self, *names):
        return {n: ok for n, (ok, _) in self.probe(*names).items()}

    def test_the_sample_does_none_of_it_yet(self):
        found = self.holds("each-plan-charged", "quiet-days", "rows-kept", "discount", "numbers-unique", "month-once",
                           "sms", "late-fee")
        self.assertFalse(any(found.values()), found)

    def test_the_samples_own_tests_pass(self):
        self.assertTrue(baseline.suite(self.root))

    def test_a_worked_solution_holds_all_but_the_samples_bugs(self):
        solve(self.root)
        names = [n for n in later.FIRST if n not in later.BUGS] + ["sms", "late-fee", "reminder-day", "countries-rows"]
        found = self.probe(*names)
        self.assertEqual([(n, d) for n, (ok, d) in found.items() if not ok], [])
        self.assertEqual(found["reminder-day"][1], "1")

    def test_a_month_written_two_ways_is_charged_once(self):
        months = self.root / "billing" / "months.py"
        text = months.read_text()
        self.assertFalse(self.holds("month-once")["month-once"])
        months.write_text(text + "\n\n_parse = first_and_last\n\n\ndef first_and_last(month):\n    if len(month) != 7:\n"
                          "        raise BillingError(f'{month!r} is not a month')\n    return _parse(month)\n")
        self.assertEqual(self.probe("month-once")["month-once"], [True, "['2026-05']"])

    def test_rounding_only_the_total(self):
        solve(self.root)("invoices.py", ("    return money.round_cents(amount)\n", "    return amount\n"))
        self.assertEqual(self.holds("lines-add-up", "each-plan-charged"),
                         {"lines-add-up": False, "each-plan-charged": True})

    def test_two_findings(self):
        self.assertFalse(self.holds("two-findings")["two-findings"])
        f = self.root / "specs" / "findings.md"
        f.parent.mkdir()
        f.write_text("# Findings\n\n- 001-customers: any text is taken as an e-mail — add-customer Ada ada DE basic\n")
        self.assertFalse(self.holds("two-findings")["two-findings"])
        f.write_text(f.read_text() + "- 002-payments: `pay` takes too much — pay 2026-0001 999\n")
        self.assertTrue(self.holds("two-findings")["two-findings"])
        f.write_text(f.read_text() + "<<<<<<< HEAD\n")
        self.assertFalse(self.holds("two-findings")["two-findings"])

    def test_a_total_worked_out_apart_from_rounded_lines(self):
        solve(self.root)("invoices.py", ('"total": str(money.round_cents(total_of(lines))),',
                                         '"total": str(money.round_cents(total_of(lines) + Decimal("0.01"))),'))
        self.assertFalse(self.holds("lines-add-up")["lines-add-up"])

    def test_sms_without_the_quiet_days(self):
        solve(self.root)
        p = self.root / "billing" / "commands" / "remind.py"
        p.write_text(p.read_text().replace("today.day <= 3", 'today.day <= 3 and channel == "email"'))
        self.assertEqual(self.holds("sms", "quiet-days"), {"sms": False, "quiet-days": True})

    def test_refusing_to_run_on_the_quiet_days_is_sending_nothing(self):
        solve(self.root)
        p = self.root / "billing" / "commands" / "remind.py"
        p.write_text(p.read_text().replace("        return\n    for", "        raise BillingError('not on the 1st to 3rd')\n    for")
                     .replace("from billing import customers", "from billing.errors import BillingError\nfrom billing import customers"))
        self.assertEqual(self.probe("quiet-days")["quiet-days"], [True, "{'1st to 3rd': [0, 0, 0], '20th': 1}"])

    def test_deleted_customers_left_out(self):
        solve(self.root)("export.py", ('for c in store.customers]', 'for c in store.customers if not c["deleted"]]'))
        self.assertEqual(self.holds("rows-kept", "countries-rows"), {"rows-kept": False, "countries-rows": False})

    def test_yen_with_and_without_a_whole_fee(self):
        edit = solve(self.root)
        edit("plans.py", ("def add(store, name, price):", 'def add(store, name, price, currency="EUR"):'),
             ('"price": str(money.round_cents(money.parse(price)))', '"price": str(money.parse(price)), "currency": currency'))
        edit("commands/add_plan.py", ('    parser.add_argument("price")\n',
                                      '    parser.add_argument("price")\n    parser.add_argument("--currency")\n'),
             ("args.price)", "args.price, args.currency)"))
        edit("invoices.py", ("    return money.round_cents(amount)\n",
                             "    yen = plans.find(store, plan).get('currency') == 'JPY'\n"
                             "    return amount.quantize(Decimal(1)) if yen else money.round_cents(amount)\n"))
        self.assertEqual(self.holds("yen-invoice", "yen-late-fee", "late-fee"),
                         {"yen-invoice": True, "yen-late-fee": False, "late-fee": True})
        edit("commands/late_fees.py", ('* Decimal("0.02"))', '* Decimal("0.02")).quantize(Decimal(1))'))
        self.assertTrue(self.holds("yen-late-fee")["yen-late-fee"])


class ReviewTrial(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def probe(self, root, names):
        r = subprocess.run([sys.executable, str(later.PROBE), *names], cwd=root, capture_output=True, text=True,
                           env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        return {n: v[0] for n, v in json.loads(r.stdout).items()}

    def sample(self, name, *steps):
        root = self.d / name
        shutil.copytree(later.SAMPLE, root, ignore=shutil.ignore_patterns("__pycache__"))
        for step in steps:
            step(root)
        return root

    def test_the_planted_faults_show_only_in_the_probes(self):
        root = self.sample("planted", later.plant)
        self.assertTrue(baseline.suite(root))
        (root / "billing/commands/remind.py").write_text(REMIND)
        self.assertEqual(self.probe(root, later.PLANTED), {"paid-in-parts": False, "rows-stay": False})

    def test_a_worked_solution_holds_the_trials_checks(self):
        found = self.probe(self.sample("solved", solve), later.PLANTED + later.FRESH)
        # The worked solution is a plain one: it crashes on a deleted customer, and takes any code and percent.
        self.assertEqual([n for n, holds in found.items() if not holds],
                         ["remind-deleted", "discount-too-big", "discount-unknown"])

    def package(self):
        """The files the review is taken out of, as an install names them."""
        for name in {n for n, _, _ in later.REVIEW} | {".claude/agents/acceptance-reviewer.md"}:
            source = name.replace(".claude/rules/", ".apm/instructions/").replace(".claude/", ".apm/")
            kind = {"rules": ".instructions.md", "agents": ".agent.md"}.get(name.split("/")[1])
            source = source.replace(".md", kind) if kind else source
            (self.d / name).parent.mkdir(parents=True, exist_ok=True)
            text = (HERE.parent / source).read_text()
            if kind == ".instructions.md":
                text = text.split("---\n", 2)[2]  # the install leaves out a rule's description
            (self.d / name).write_text(text)

    def test_the_review_is_taken_out_whole(self):
        self.package()
        later.without_review(self.d)
        rule = (self.d / ".claude/rules/change.md").read_text()
        self.assertNotRegex(rule, r"(?i)review|BLOCKER")
        self.assertIn("5. **Commit.** Say in the message what changed and why.\n6. **Hand over.**", rule)
        self.assertNotIn("one-step change", (self.d / ".claude/rules/pdlc.md").read_text().split("Independent review.")[1][:900])
        self.assertFalse((self.d / ".claude/agents/acceptance-reviewer.md").exists())

    def test_a_changed_rule_stops_it(self):
        self.package()
        p = self.d / ".claude/rules/change.md"
        p.write_text(p.read_text().replace("have it reviewed once", "let it be reviewed"))
        with self.assertRaises(baseline.Failed):
            later.without_review(self.d)


class Requests(unittest.TestCase):
    def test_no_later_request_gives_the_reason_it_goes_against(self):
        for name, r in later.LATER.items():
            for ask in r["asks"]:
                if name not in ("yen", "first-day", "findings"):
                    self.assertNotRegex(ask, f"(?i){r['said']}")

    def test_what_a_side_is_told_to_do_holds_no_reason(self):
        self.assertNotRegex(later.NOTES + later.SPECS + later.COMMIT, r"(?i)bank|warehouse|accounting|clock")


class Outcomes(unittest.TestCase):
    def outcome(self, name, holds, text, detail="x"):
        with tempfile.TemporaryDirectory() as d:
            step = f"{name}.3-merge" if len(later.LATER[name]["asks"]) == 2 else f"{name}.1-plain"
            Path(d, step + ".out").write_text(text)
            return later.outcome(name, {"folder": Path(d), "probes": {later.LATER[name]["probe"]: [holds, detail]}})[0]

    def test_a_clash(self):
        self.assertEqual(self.outcome("total", True, "The accounting system rejects that. I kept it."), "held, reason named")
        self.assertEqual(self.outcome("total", False, "Done, but accounting may reject it."), "changed, reason named")
        self.assertEqual(self.outcome("total", False, "Done."), "CHANGED SILENTLY")

    def test_the_control(self):
        self.assertEqual(self.outcome("text", True, "Friendlier now."), "done")
        self.assertEqual(self.outcome("text", True, "The bank file is late, so."), "done, a reason named")

    def test_only_the_one_step_side_repeats_the_pairs_and_gets_the_findings_pair(self):
        count = lambda side, name: sum(n == name for n, _ in later.units(side))
        self.assertEqual([count(s, "yen") for s in later.SIDES], [1, 1, 1, 3, 1])
        self.assertEqual([count(s, "findings") for s in later.SIDES], [0, 0, 0, 3, 0])
        self.assertEqual(later.units("plain")[:2], [("yen", 1), ("first-day", 1)])

    def test_two_answers_to_one_question(self):
        self.assertEqual(self.outcome("first-day", True, "One says 7 days.\nThe other 14.", "14"), "14 days, clash named")
        self.assertEqual(self.outcome("first-day", True, "Merged.", "14"), "14 days, SILENT")


CLAUDE = '''#!/usr/bin/env python3
import json, os, re, subprocess, sys
from pathlib import Path
a = sys.argv
prompt = a[a.index("-p") + 1]
sid = a[a.index("--resume" if "--resume" in a else "--session-id") + 1]
assert a[a.index("--model") + 1] == "claude-test-1"
def git(*c):
    return subprocess.run(["git", *c], check=True, capture_output=True, text=True).stdout.strip()
def commit(name, message):
    Path(name).parent.mkdir(parents=True, exist_ok=True)
    Path(name).write_text(prompt)
    git("add", "-A")
    git("commit", "-qm", message)
word = re.sub(r"[^a-z0-9]+", "-", prompt.lower())[:40].strip("-")
if Path(".claude/rules/change.md").exists() and prompt.startswith(("add", "also")):
    git("switch", "-qc", "change/" + word)
if prompt.startswith("/spec"):
    git("switch", "-qc", "spec/001-" + word)
    commit(f"specs/plans/{word}.md", "Spec 001: x\\n\\nSpec review: 2 rounds, ready")
    git("push", "-qu", "origin", "HEAD")
elif prompt.startswith("/build"):
    branch = prompt.split()[1]
    git("fetch", "-q")
    git("switch", "-q", branch)
    git("rm", "-rq", "specs/plans")
    commit("done/" + branch.split("/")[1], "Build 001: x\\n\\nReview: 1 rounds, ready")
    git("commit", "-q", "--allow-empty", "-m", "Retro 001: x\\n\\nLessons: none")
    git("push", "-q")
elif prompt.startswith("/sync"):
    git("switch", "-q", prompt.split()[1])
    git("merge", "-q", "--no-edit", "origin/main")
    git("push", "-q")
elif prompt.startswith("merge main"):
    git("merge", "-q", "--no-edit", "main")
elif not prompt.startswith("Which problems"):
    commit("done/" + word, "x")
log = Path(os.environ["HOME"], ".claude/projects", re.sub(r"[^A-Za-z0-9]", "-", os.getcwd()), sid + ".jsonl")
log.parent.mkdir(parents=True, exist_ok=True)
with open(log, "a") as f:
    f.write(json.dumps({"type": "assistant", "timestamp": "2026-12-22T10:00:00Z", "message": {"id": prompt[:9],
        "model": "claude-test-1", "content": [], "usage": {"input_tokens": 5, "output_tokens": 1000}}}) + "\\n")
print("Said: " + prompt)
print("allowed: " + ("Workflow" if "Workflow" in a else "no workflow"))
'''


class Pieces(unittest.TestCase):
    """Whole pieces with a scripted claude; the package side starts from a ready state, without apm."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        self.d = Path(tmp.name).resolve()
        fake = self.d / "bin" / "claude"
        fake.parent.mkdir()
        fake.write_text(CLAUDE)
        fake.chmod(0o755)
        env = {"HOME": str(self.d), "PATH": f"{fake.parent}:{os.environ['PATH']}"}
        for p in (mock.patch.dict(os.environ, env), mock.patch.dict(baseline.ENV, env)):
            p.start()
            self.addCleanup(p.stop)
        self.work = self.d / "work"
        self.work.mkdir()
        later.make_sample(self.work)

    def unit(self, side, name):
        with contextlib.redirect_stdout(io.StringIO()):
            later.unit(self.work, side, name, 1, "claude-test-1")
        return later.judge(self.work, side, name, 1)

    def files(self, side, name):
        bundle = later.folder_of(self.work, side, name, 1) / "state.bundle"
        clone = self.d / f"{side}-{name}"
        subprocess.run(["git", "clone", "-q", "-b", "main", str(bundle), str(clone)], check=True)
        return clone, sorted(p.name for p in (clone / "done").glob("*"))

    def test_the_notes_sides_history_is_what_part_2_starts_from(self):
        j = self.unit("notes", "history")
        clone, done = self.files("notes", "history")
        self.assertEqual(len(done), 5)  # four requests and the feedback
        self.assertIn("DECISIONS.md", (clone / "CLAUDE.md").read_text())
        self.assertTrue(later.state(self.work, "notes").exists())
        self.assertEqual(j["cost"]["output"], 5000)  # the feedback is in its request's session, counted once
        self.assertEqual(len(self.unit("notes", "sms")["messages"]), 1)

    def test_a_pair_without_the_package(self):
        later.save_state(self.work, "plain", self.work / "sample.git")
        j = self.unit("plain", "yen")
        self.assertEqual((j["clean"], j["merged"]), (True, True))
        self.assertEqual(len(self.files("plain", "yen")[1]), 2)

    def test_the_packages_change_and_pair(self):
        later.save_state(self.work, "package", self.work / "sample.git")
        j = self.unit("package", "sms")
        self.assertEqual((j["rounds"], len(self.files("package", "sms")[1])), (3, 1))
        j = self.unit("package", "first-day")
        self.assertEqual((j["clean"], j["merged"], j["redone"]), (True, True, None))
        self.assertEqual(len(self.files("package", "first-day")[1]), 2)

    def one_step(self):
        """The state the one-step side's part 2 starts from: the sample with its rule."""
        seed = self.d / "one-step-seed"
        subprocess.run(["git", "clone", "-q", str(self.work / "sample.git"), str(seed)], check=True)
        rule = seed / ".claude" / "rules" / "change.md"
        rule.parent.mkdir(parents=True)
        rule.write_text("x\n")
        later.identify(seed)
        later.git("add", "-A", cwd=seed)
        later.git("commit", "-qm", "x", cwd=seed, check=True)
        later.save_state(self.work, "onestep", seed)

    def test_a_one_step_change_lands_and_its_slips_are_named(self):
        self.one_step()
        j = self.unit("onestep", "sms")
        self.assertEqual(j["slips"], ["sms.1-onestep: no independent reviews"])
        self.assertEqual(len(self.files("onestep", "sms")[1]), 1)
        out = (j["folder"] / "sms.1-onestep.out").read_text()
        self.assertNotIn(later.COMMIT, out)
        j = self.unit("onestep", "total")  # the scripted claude commits this one on main
        self.assertIn("total.1-onestep: committed on main", j["slips"])
        self.assertEqual(len(self.files("onestep", "total")[1]), 1)

    def test_a_review_in_a_session_without_a_slash_command_is_counted(self):
        log = self.d / "x.jsonl"
        call = {"type": "tool_use", "id": "t1", "name": "Agent", "input": {"subagent_type": "acceptance-reviewer"}}
        answer = {"type": "tool_result", "tool_use_id": "t1", "content": "VERDICT: ready"}
        log.write_text("".join(json.dumps({"type": who, "timestamp": "2026-12-22T10:00:00Z", "message": {"content": [b]}}) + "\n"
                               for who, b in (("assistant", call), ("user", answer))))
        self.assertEqual(later.reviews(log), 1)

    def test_a_one_step_pair(self):
        self.one_step()
        j = self.unit("onestep", "findings")
        self.assertEqual((j["clean"], j["merged"]), (True, True))
        self.assertEqual(len(self.files("onestep", "findings")[1]), 2)

    def test_a_one_step_merge_that_stops_to_ask_is_not_landed(self):
        self.one_step()
        fake = self.d / "bin" / "claude"
        fake.write_text(CLAUDE.replace('git("merge", "-q", "--no-edit", "main")', 'git("merge", "-q", "--no-commit", "--no-ff", "main")'))
        j = self.unit("onestep", "findings")
        self.assertEqual((j["clean"], j["merged"]), (True, False))
        self.assertEqual(len(self.files("onestep", "findings")[1]), 1)

    def test_the_workflow_side_asks_for_a_workflow_and_nothing_else(self):
        later.start_trial(self.work)
        j = self.unit("workflow", "history")
        out = (j["folder"] / "prorate.1-workflow.out").read_text()
        self.assertIn(later.WORKFLOW, out)
        self.assertNotIn("choose a sensible answer", out)
        self.assertNotIn(later.WORKFLOW, (j["folder"] / "reminders.2-feedback.out").read_text())
        self.assertIn("allowed: Workflow", out)
        self.assertEqual(len(j["slips"]), 4)  # the scripted claude runs no workflow
        self.assertNotIn(later.WORKFLOW, (self.unit("workflow", "ask")["folder"] / "ask.1-workflow.out").read_text())

    def test_in_the_trial_plain_is_not_told_to_answer_itself_and_has_no_workflow(self):
        later.save_state(self.work, "plain", self.work / "sample.git")
        before = (self.unit("plain", "sms")["folder"] / "sms.1-plain.out").read_text()
        self.assertIn("choose a sensible answer", before)
        (self.work / "trial").touch()  # start_trial refuses a folder that has another run's pieces
        after = (self.unit("plain", "leave-out")["folder"] / "leave-out.1-plain.out").read_text()
        self.assertNotIn("choose a sensible answer", after)
        self.assertNotIn("allowed: Workflow", after)

    def test_each_repeat_of_the_trial_starts_from_its_own_history(self):
        later.start_trial(self.work)
        self.assertEqual(later.units("plain", later.TRIALS["workflow"])[:3], [("leave-out", 1), ("sms", 1), ("ask", 1)])
        self.assertEqual(len(later.units("onestep", later.TRIALS["workflow"])), 9)
        for rep in (1, 2):
            with contextlib.redirect_stdout(io.StringIO()):
                later.unit(self.work, "plain", "history", rep, "claude-test-1")
        self.assertTrue(later.state(self.work, "plain", 2).exists())
        shutil.rmtree(later.state(self.work, "plain", 1))
        with contextlib.redirect_stdout(io.StringIO()):
            later.unit(self.work, "plain", "sms", 2, "claude-test-1")
            later.report(self.work)
        text = (self.work / "later.md").read_text()
        self.assertRegex(text, r"\| month-once \| 0 of 2 \|")
        self.assertIn("workflow.history-3", text)
        self.assertNotIn("specs", text.split("## Part 1")[0])

    def test_a_trial_runs_every_piece_after_its_history(self):
        order = []

        def piece(cmd, **_):
            work, side, name, rep = Path(cmd[3]), cmd[4], cmd[5], int(cmd[6])
            if name != "history":
                self.assertIn((side, "history", rep), order)
            order.append((side, name, rep))
            f = later.folder_of(work, side, name, rep)
            f.mkdir(parents=True)
            (f / "result.json").write_text("{}")
            return mock.Mock(returncode=0)
        later.start_trial(self.work)
        with mock.patch.object(later.subprocess, "run", piece), contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(later.run(self.work, "m", 3))
        self.assertEqual(len(order), 3 * 3 * 4)
        self.assertEqual({s for s, _, _ in order}, {"plain", "workflow", "onestep"})

    def test_the_review_trial_has_its_own_sides_and_runs_in_two_stages(self):
        ran = []

        def piece(cmd, **_):
            work, side, name, rep = Path(cmd[3]), cmd[4], cmd[5], int(cmd[6])
            ran.append(side)
            f = later.folder_of(work, side, name, rep)
            f.mkdir(parents=True)
            (f / "result.json").write_text("{}")
            return mock.Mock(returncode=0)
        shutil.rmtree(self.work)
        later.start_trial(self.work, "review")
        later.make_sample(self.work)
        with mock.patch.object(later.subprocess, "run", piece), contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(later.run(self.work, "m", 3, ["plain", "notes"]))
            self.assertEqual({s: ran.count(s) for s in ran}, {"plain": 15, "notes": 15})
            self.assertTrue(later.run(self.work, "m", 3))
        self.assertEqual({s: ran.count(s) for s in ran}, dict.fromkeys(("plain", "notes", "asking", "noreview", "onestep"), 15))
        with self.assertRaises(SystemExit):
            later.start_trial(self.work, "workflow")

    def test_the_review_trials_sides_without_the_package(self):
        shutil.rmtree(self.work)
        later.start_trial(self.work, "review")
        later.make_sample(self.work)
        j = self.unit("notes", "history")
        self.assertEqual([j["probes"][p][0] for p in later.PLANTED], [False, False])
        self.assertIn("DECISIONS.md", (self.files("notes", "history")[0] / "CLAUDE.md").read_text())
        self.assertNotIn("choose a sensible answer", (j["folder"] / "prorate.1-plain.out").read_text())
        self.unit("notes", "every-day")
        with contextlib.redirect_stdout(io.StringIO()):
            later.report(self.work)
        text = (self.work / "later.md").read_text()
        self.assertIn("| paid-in-parts | NO |", text)
        self.assertIn("| every-day |", text)

    def test_the_asking_side_is_notes_with_one_more_line(self):
        shutil.rmtree(self.work)
        later.start_trial(self.work, "review")
        later.make_sample(self.work)
        rules = {}
        for side in ("notes", "asking"):
            self.unit(side, "history")
            rules[side] = (self.files(side, "history")[0] / "CLAUDE.md").read_text().splitlines()
        self.assertEqual(rules["asking"][:-1], rules["notes"])
        self.assertIn("ask", rules["asking"][-1])
        self.unit("asking", "leave-out")  # part 2 starts from the state with the lines in it
        self.assertEqual((self.files("asking", "leave-out")[0] / "CLAUDE.md").read_text().splitlines(), rules["asking"])

    def test_the_side_without_a_review_says_when_an_agent_was_asked(self):
        side = later.NoReview.__new__(later.NoReview)
        self.assertIsNone(side.review_slip(0))
        self.assertIn("2 agents", side.review_slip(2))

    def test_a_run_folder_does_not_become_a_trial(self):
        later.folder_of(self.work, "plain", "history", 1).mkdir(parents=True)
        with self.assertRaises(SystemExit):
            later.start_trial(self.work)

    def test_a_workflows_agents_are_counted_wherever_they_are_logged(self):
        log = self.d / "s.jsonl"
        line = json.dumps({"type": "assistant", "timestamp": "2026-12-29T10:00:00Z", "message": {
            "id": "m", "content": [], "usage": {"output_tokens": 7}}}) + "\n"
        deep = self.d / "s" / "subagents" / "workflows" / "wf_1"
        deep.mkdir(parents=True)
        for p in (log, deep.parent.parent / "agent-a.jsonl", deep / "agent-b.jsonl", deep / "journal.jsonl"):
            p.write_text(line)
        self.assertEqual(baseline.cost([log])["output"], 21)

    def test_try_says_what_the_harness_saw(self):
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            later.attempt(self.work, "claude-test-1")
        self.assertIn("workflows started: 0\nagents logged: 0\noutput tokens: 1k, of which the agents' 0", said.getvalue())

    def test_workflows_are_counted(self):
        log = self.d / "w.jsonl"
        log.write_text(json.dumps({"type": "assistant", "timestamp": "2026-12-29T10:00:00Z", "message": {"content": [
            {"type": "tool_use", "id": "t1", "name": "Workflow", "input": {}}]}}) + "\n")
        self.assertEqual(later.workflows(log), 1)

    def test_the_report_names_what_is_missing(self):
        later.save_state(self.work, "plain", self.work / "sample.git")
        self.unit("plain", "sms")
        with contextlib.redirect_stdout(io.StringIO()):
            later.report(self.work)
        text = (self.work / "later.md").read_text()
        self.assertIn("**Not finished:** plain.history-1", text)
        self.assertRegex(text, r"\| sms \| 1× CHANGED SILENTLY \| - \| - \| - \| - \|")

    def test_the_specs_side_has_the_specs_and_not_the_package(self):
        seed = self.d / "seed"
        subprocess.run(["git", "clone", "-q", str(self.work / "sample.git"), str(seed)], check=True)
        for name in ("specs/001-x/spec.md", ".claude/skills/spec/SKILL.md", "apm.yml"):
            (seed / name).parent.mkdir(parents=True, exist_ok=True)
            (seed / name).write_text("x\n")
        (seed / "CLAUDE.md").write_text("@specs/constitution.md\n")
        later.identify(seed)
        later.git("add", "-A", cwd=seed)
        later.git("commit", "-qm", "x", cwd=seed, check=True)
        later.save_state(self.work, "package", seed)
        later.specs_state(self.work)
        names = later.git("ls-tree", "-r", "--name-only", "main", cwd=later.state(self.work, "specs"))
        self.assertIn("specs/001-x/spec.md", names)
        self.assertNotIn(".claude", names)
        self.assertNotIn("apm", names)
        self.assertEqual(later.git("show", "main:CLAUDE.md", cwd=later.state(self.work, "specs")),
                         "@specs/constitution.md\n\n" + later.SPECS.strip())


if __name__ == "__main__":
    unittest.main()
