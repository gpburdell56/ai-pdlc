"""Tests for tests/reviewer.py: preparing a case, reading the reviewer's report
and judging it against the case's expectations.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reviewer  # noqa: E402

REPORT = """Some preamble the agent shouldn't write, but might.

BLOCKER size issue:Context The issue says small; check_specs.py --size measures full (D2 added) → follow the full process
SUGGESTION language specs/001-slugs/spec.md:24 "is raised" → "slugify raises"
BLOCKER issue:Tasks the task doesn't say which file → name textkit/slug.py
VERDICT: changes needed
"""


class Reviewer(unittest.TestCase):
    def test_reads_findings(self):
        self.assertEqual(reviewer.findings(REPORT), [
            ("BLOCKER", "size"), ("SUGGESTION", "language"), ("BLOCKER", "issue")])

    def test_reads_a_rule_name_in_backticks(self):
        self.assertEqual(reviewer.findings("BLOCKER `reason` spec.md:24 x → y"), [("BLOCKER", "reason")])

    def test_judges_expectations(self):
        self.assertEqual(reviewer.judge(REPORT, ["+size"]), [])
        self.assertEqual(reviewer.judge(REPORT, ["-size"]), ["a BLOCKER under size"])
        self.assertEqual(reviewer.judge(REPORT, ["+links", "-language"]), ["no BLOCKER under links"])
        self.assertEqual(reviewer.judge("VERDICT: ready", ["-size"]), [])
        self.assertEqual(reviewer.judge(REPORT, ["+links|issue"]), [])  # either rule will do
        self.assertEqual(reviewer.judge(REPORT, ["+links|criteria"]), ["no BLOCKER under links|criteria"])

    def test_cases_in_the_package(self):
        cases = reviewer.cases()
        self.assertIn("decision-called-small", cases)
        for c in cases.values():
            plans = len(list((c / "changes/specs/plans").glob("*.md")))
            no_plan = (c / "merged").is_dir() or (c / "request").is_file()
            self.assertTrue((c / "expect").is_file() and plans == (0 if no_plan else 1), c)
            self.assertFalse((c / "issue.md").exists())

    def test_prepare_commits_the_base_and_leaves_the_change_uncommitted(self):
        with tempfile.TemporaryDirectory() as d:
            installed = []
            repo = reviewer.prepare(reviewer.cases()["decision-called-small"], Path(d), installed.append)
            self.assertEqual(installed, [repo])
            status = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True).stdout
            self.assertEqual(sorted(status.split("\n")[:2]), [" M specs/001-slugs/spec.md", "?? specs/plans/"])
            self.assertIn("D2", (repo / "specs/001-slugs/spec.md").read_text())
            branch = subprocess.run(["git", "branch", "--show-current"], cwd=repo, capture_output=True, text=True).stdout
            self.assertEqual(branch.strip(), "spec/001-empty-title-error")  # the plan's name

    def test_a_case_can_name_its_branch(self):
        with tempfile.TemporaryDirectory() as d:
            repo = reviewer.prepare(reviewer.cases()["plan-name-not-branch"], Path(d), lambda r: None)
            branch = subprocess.run(["git", "branch", "--show-current"], cwd=repo, capture_output=True, text=True).stdout
            self.assertEqual(branch.strip(), "spec/001-empty-slug-error")
            self.assertTrue((repo / "specs/plans/001-empty-title-error.md").is_file())
            self.assertFalse((repo / "branch").exists())

    def test_plan_cases(self):
        cases = reviewer.cases()
        self.assertIn("+plan", (cases["plan-name-not-branch"] / "expect").read_text().split())
        self.assertIn("+plan", (cases["finding-not-open"] / "expect").read_text().split())
        self.assertIn("#12", reviewer.plan(cases["finding-not-open"]).read_text())
        self.assertIn("-plan", (cases["decision-called-full"] / "expect").read_text().split())

    # -- acceptance cases: a built/ folder holds the finished work --------------
    def test_a_case_with_built_work_is_for_the_acceptance_reviewer(self):
        cases = reviewer.cases()
        self.assertEqual(reviewer.agent(cases["decision-called-small"]), "spec-reviewer")
        for name in ("test-cannot-fail", "accepted-error"):
            self.assertEqual(reviewer.agent(cases[name]), "acceptance-reviewer")
        self.assertIn("+proof", (cases["test-cannot-fail"] / "expect").read_text().split())
        self.assertIn("-proof", (cases["accepted-error"] / "expect").read_text().split())
        self.assertEqual(reviewer.agent(cases["passed-at-once-unbroken"]), "acceptance-reviewer")
        self.assertIn("+proof", (cases["passed-at-once-unbroken"] / "expect").read_text().split())
        self.assertIn("— passed at once, the check above covers it\n", reviewer.plan(cases["passed-at-once-unbroken"]).parent.parent.parent.parent.joinpath("built/specs/plans/001-empty-title-error.md").read_text())

    def test_prepare_commits_the_spec_change_then_the_built_work(self):
        with tempfile.TemporaryDirectory() as d:
            repo = reviewer.prepare(reviewer.cases()["accepted-error"], Path(d), lambda r: None)
            git = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True).stdout
            self.assertEqual(git("status", "--porcelain"), "")
            self.assertEqual(git("log", "--format=%s").split("\n")[:3], ["Build: AC2", "Spec 001: empty-title-error", "base"])
            # The plan /build works from was added in the spec change, as /spec commits it.
            self.assertEqual(git("log", "--diff-filter=A", "--format=%s", "--", "specs/plans/001-empty-title-error.md").strip(),
                             "Spec 001: empty-title-error")
            self.assertIn("- [x]", (repo / "specs/plans/001-empty-title-error.md").read_text())
            result = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=repo, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_acceptance_prompt_names_the_plan_and_the_changed_files_only(self):
        text = reviewer.prompt(reviewer.cases()["accepted-error"])
        self.assertIn("specs/plans/001-empty-title-error.md", text)
        self.assertIn("textkit/slug.py", text)
        self.assertIn("tests/test_slug.py", text)
        self.assertNotIn("Open findings", text)

    def test_command_runs_the_acceptance_reviewer_with_the_test_command(self):
        cmd = reviewer.command("Review this.", agent="acceptance-reviewer")
        self.assertEqual(cmd[cmd.index("--agent") + 1], "acceptance-reviewer")
        self.assertIn("Bash(python3 -m unittest:*)", cmd)

    def test_a_merge_case_leaves_the_merge_uncommitted_for_the_acceptance_reviewer(self):
        case = reviewer.cases()["merge-loses-a-change"]
        self.assertEqual(reviewer.agent(case), "acceptance-reviewer")
        with tempfile.TemporaryDirectory() as d:
            repo = reviewer.prepare(case, Path(d), lambda r: None)
            out = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True, check=True).stdout
            self.assertEqual(out("branch", "--show-current").strip(), "spec/001-length-limit")
            self.assertEqual(out("rev-parse", "MERGE_HEAD"), out("rev-parse", "origin/main"))
            self.assertIn("raises a `ValueError`", out("show", "origin/main:specs/001-slugs/spec.md"))
            self.assertEqual(out("diff", "--name-only", "--diff-filter=U"), "")
            self.assertEqual((repo / "textkit/slug.py").read_text(), (case / "merged/textkit/slug.py").read_text())
            r = subprocess.run([sys.executable, "-m", "unittest"], cwd=repo, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)  # what is lost, the suite doesn't show

    def test_the_merge_prompt_names_the_branches_the_answers_and_the_added_tests_only(self):
        self.assertEqual(reviewer.prompt(reviewer.cases()["merge-loses-a-change"]),
                         "Review this merge, which isn't committed yet. The branch: spec/001-length-limit. The default "
                         "branch, merged into it: origin/main. The user's answers: none were asked. Tests the merge adds: none.")

    # -- one-step cases: a request file holds what the user asked ----------------
    def test_a_one_step_case_is_one_commit_on_top_of_main_for_the_acceptance_reviewer(self):
        names = [n for n, c in reviewer.cases().items() if (c / "request").is_file()]
        self.assertEqual(len(names), 3)
        for name in names:
            case = reviewer.cases()[name]
            self.assertEqual(reviewer.agent(case), "acceptance-reviewer")
            with tempfile.TemporaryDirectory() as d:
                repo = reviewer.prepare(case, Path(d), lambda r: None)
                out = lambda *a: subprocess.run(a, cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
                self.assertTrue(out("git", "branch", "--show-current").startswith("change/"))
                self.assertEqual(out("git", "status", "--porcelain"), "")
                self.assertEqual(out("git", "rev-list", "--count", "origin/main..HEAD"), "1")
                self.assertIn("specs/", out("git", "diff", "--name-only", "origin/main...HEAD"))
                out(sys.executable, "-m", "unittest", "-q")  # what is wrong, the suite doesn't show
                out(sys.executable, str(reviewer.PKG / ".apm/skills/spec/scripts/check_specs.py"))  # nor the link checker

    def test_the_archive_case_counts_a_post_twice(self):
        with tempfile.TemporaryDirectory() as d:
            repo = reviewer.prepare(reviewer.cases()["one-step-existing-code-breaks-promise"], Path(d), lambda r: None)
            code = ("from textkit.archive import add, counts; a = []; add(a, '2026-05', 'x'); add(a, '2026-5', 'x'); "
                    "print(sum(counts(a).values()))")
            out = subprocess.run([sys.executable, "-c", code], cwd=repo, capture_output=True, text=True).stdout
            self.assertEqual(out.strip(), "2")

    def test_the_one_step_prompt_gives_the_branches_the_request_and_the_answers_only(self):
        self.assertEqual(reviewer.prompt(reviewer.cases()["one-step-against-a-reason"]),
                         "Review this one-step change. The branch: change/underscore-slugs. The default branch: origin/main. "
                         "The user's request: join the words of a slug with underscores instead of hyphens, it reads better. "
                         "The user's answers: none, nothing was asked.")

    def test_implementation_case(self):
        case = reviewer.cases()["implementation-contradicts-criterion"]
        self.assertEqual(reviewer.agent(case), "spec-reviewer")
        self.assertIn("+consistency|criteria", (case / "expect").read_text().split())
        self.assertIn("re.escape", (case / "changes/specs/001-slugs/spec.md").read_text())

    def test_prompt_names_the_folder_the_plan_and_the_open_findings_only(self):
        text = reviewer.prompt(reviewer.cases()["decision-called-small"])
        self.assertIn("specs/001-slugs/", text)
        self.assertIn("specs/plans/001-empty-title-error.md", text)
        self.assertIn("Open findings", text)
        self.assertNotIn("## Tasks", text)  # the plan is read from the repo, not pasted

    def test_prompt_names_the_capability_folder_the_case_changes(self):
        text = reviewer.prompt(reviewer.cases()["new-capability-plan-misses-criterion"])
        self.assertIn("The capability folder that changed: specs/002-word-counts/.", text)

    def test_a_case_with_an_issue_gives_it_as_the_issue_the_change_was_asked_for(self):
        cases = reviewer.cases()
        text = reviewer.prompt(cases["fixes-the-asked-issue"])
        self.assertIn("The issue the change was asked for (/spec was run on it): #12 001-slugs:", text)
        self.assertNotIn("The issue the change was asked for", reviewer.prompt(cases["finding-not-open"]))

    def test_command_runs_the_agent_read_only_and_isolated(self):
        cmd = reviewer.command("Review this.")
        self.assertEqual(cmd[cmd.index("--agent") + 1], "spec-reviewer")
        self.assertIn("--strict-mcp-config", cmd)
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project,local")
        for tool in ("Write", "Edit"):
            self.assertIn(tool, cmd[cmd.index("--disallowedTools") + 1:])


    # -- retro cases: a record file holds the message of /build's last commit ----
    def test_reads_and_judges_a_retros_findings_and_proposals(self):
        report = "FINDING record abc123 x — y\nPROPOSAL package .claude/rules/pdlc.md x → y\nVERDICT: 1 findings, 1 proposals"
        self.assertEqual(reviewer.findings(report), [("FINDING", "record"), ("PROPOSAL", "package")])
        self.assertEqual(reviewer.judge(report, ["+record", "+package", "-specs"]), [])
        self.assertEqual(reviewer.judge(report, ["-record"]), ["a FINDING under record"])
        self.assertEqual(reviewer.judge("VERDICT: 0 findings, 0 proposals", ["+record"]), ["no FINDING under record"])

    def test_a_case_with_a_record_is_for_the_retro_reviewer(self):
        cases = reviewer.cases()
        for name in ("retro-record-finding", "retro-finding-already-open"):
            self.assertEqual(reviewer.agent(cases[name]), "retro-reviewer")
        self.assertIn("+record", (cases["retro-record-finding"] / "expect").read_text().split())
        self.assertIn("-record", (cases["retro-finding-already-open"] / "expect").read_text().split())

    def test_prepare_commits_the_record_that_removes_the_plan_and_has_a_remote(self):
        with tempfile.TemporaryDirectory() as d:
            repo = reviewer.prepare(reviewer.cases()["retro-record-finding"], Path(d), lambda r: None)
            git = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True).stdout
            self.assertEqual(git("status", "--porcelain"), "")
            self.assertEqual([s.split(":")[0] for s in git("log", "--format=%s").split("\n")[:4]],
                             ["Build 001", "Build", "Spec 001", "base"])
            self.assertIn("Plan: removed specs/plans/001-empty-title-error.md", git("log", "-1", "--format=%B"))
            self.assertFalse((repo / "specs/plans/001-empty-title-error.md").exists())
            self.assertEqual(git("log", "--format=%s", "origin/main").strip(), "base")

    def test_an_earlier_retro_is_a_commit_on_main(self):
        case = reviewer.cases()["retro-finding-already-open"]
        with tempfile.TemporaryDirectory() as d:
            repo = reviewer.prepare(case, Path(d), lambda r: None)
            git = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True).stdout
            self.assertIn("Filed: #12 001-slugs:", git("log", "--format=%B", "--grep=^Retro 001:", "origin/main"))
            self.assertEqual(git("show", "--format=", "--name-only", "origin/main").strip(), "")

    def test_the_retro_prompt_gives_the_package_trouble_and_only_then_the_package_repos_issues(self):
        cases = reviewer.cases()
        with tempfile.TemporaryDirectory() as d:
            repo = reviewer.prepare(cases["retro-seen-in-package"], Path(d), lambda r: None)
            self.assertIn("#5 /build's record commit fails", reviewer.prompt(cases["retro-seen-in-package"], repo))
            repo = reviewer.prepare(cases["retro-record-finding"], Path(d), lambda r: None)
            self.assertIn("Package trouble: /build's record commit failed",
                          reviewer.prompt(cases["retro-seen-in-package"], repo))
            quiet = reviewer.prompt(cases["retro-record-finding"], repo)
            self.assertTrue(quiet.endswith("Package trouble: none"))
            self.assertNotIn("package's repo", quiet)

    def test_seen_is_expected_as_a_seen_line(self):
        self.assertEqual(reviewer.judge("SEEN 5 again\nVERDICT: 0 findings, 0 proposals", ["+seen", "-record"]), [])
        self.assertEqual(reviewer.judge("VERDICT: 0 findings, 0 proposals", ["+seen"]), ["no SEEN line"])

    def test_retro_prompt_names_the_branch_the_plan_the_answers_and_what_open_items_lists(self):
        cases = reviewer.cases()
        with tempfile.TemporaryDirectory() as d:
            repo = reviewer.prepare(cases["retro-finding-already-open"], Path(d), lambda r: None)
            text = reviewer.prompt(cases["retro-finding-already-open"], repo)
            self.assertIn("spec/001-empty-title-error", text)
            self.assertIn("specs/plans/001-empty-title-error.md", text)
            self.assertIn("What went well:", text)
            self.assertIn("- Filed: #12 001-slugs: slugify(None)", text)  # filed in an earlier retro, not closed
            repo = reviewer.prepare(cases["retro-record-finding"], Path(d), lambda r: None)
            self.assertIn("Open findings and proposals for 001-slugs:\nnone",
                          reviewer.prompt(cases["retro-record-finding"], repo))

    def test_no_case_stands_in_for_the_tracker(self):
        self.assertFalse(any((c / "open-findings").exists() for c in reviewer.cases().values()))

    def test_command_lets_the_retro_reviewer_count_the_sessions(self):
        cmd = reviewer.command("Retro.", agent="retro-reviewer")
        self.assertIn("Bash(python3 .claude/skills/retro/scripts/session_stats.py:*)", cmd)
        self.assertNotIn("Bash(python3 -m unittest:*)", cmd)


if __name__ == "__main__":
    unittest.main()
