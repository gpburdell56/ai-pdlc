"""Tests for tests/reviewer.py: preparing a case, reading the reviewer's report
and judging it against the case's expectations.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reviewer  # noqa: E402

REPORT = """Some preamble the agent shouldn't write, but might.

BLOCKER authority specs/001-slugs/spec.md:30 D2 contradicts G1 → change the component first
SUGGESTION language specs/001-slugs/spec.md:24 "is raised" → "slugify raises"
BLOCKER issue:Tasks the task doesn't say which file → name textkit/slug.py
VERDICT: changes needed
"""


class Reviewer(unittest.TestCase):
    def test_reads_findings(self):
        self.assertEqual(reviewer.findings(REPORT), [
            ("BLOCKER", "authority"), ("SUGGESTION", "language"), ("BLOCKER", "issue")])

    def test_reads_a_rule_name_in_backticks(self):
        self.assertEqual(reviewer.findings("BLOCKER `reason` spec.md:24 x → y"), [("BLOCKER", "reason")])

    def test_judges_expectations(self):
        self.assertEqual(reviewer.judge(REPORT, ["+authority"]), [])
        self.assertEqual(reviewer.judge(REPORT, ["-authority"]), ["a BLOCKER under authority"])
        self.assertEqual(reviewer.judge(REPORT, ["+links", "-language"]), ["no BLOCKER under links"])
        self.assertEqual(reviewer.judge("VERDICT: ready", ["-authority"]), [])
        self.assertEqual(reviewer.judge(REPORT, ["?language"]), [])
        self.assertEqual(reviewer.judge(REPORT, ["?links"]), ["no SUGGESTION under links"])
        self.assertEqual(reviewer.judge(REPORT, ["?authority"]), ["no SUGGESTION under authority"])
        self.assertEqual(reviewer.judge(REPORT, ["+links|issue"]), [])  # either rule will do
        self.assertEqual(reviewer.judge(REPORT, ["+links|criteria"]), ["no BLOCKER under links|criteria"])

    def test_cases_in_the_package(self):
        cases = reviewer.cases()
        self.assertIn("complete-change", cases)
        for c in cases.values():
            plans = len(list((c / "changes/specs/plans").glob("*.md")))
            no_plan = (c / "merged").is_dir() or (c / "request").is_file()
            self.assertTrue((c / "expect").is_file() and plans == (0 if no_plan else 1), c)
            self.assertFalse((c / "issue.md").exists())

    def test_prepare_commits_the_base_and_leaves_the_change_uncommitted(self):
        with tempfile.TemporaryDirectory() as d:
            installed = []
            repo = reviewer.prepare(reviewer.cases()["complete-change"], Path(d), installed.append)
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
        self.assertIn("-plan", (cases["complete-change"] / "expect").read_text().split())

    # -- acceptance cases: a built/ folder holds the finished work --------------
    def test_a_case_with_built_work_is_for_the_acceptance_reviewer(self):
        cases = reviewer.cases()
        self.assertEqual(reviewer.agent(cases["complete-change"]), "spec-reviewer")
        for name in ("test-cannot-fail", "accepted-error"):
            self.assertEqual(reviewer.agent(cases[name]), "acceptance-reviewer")
        self.assertIn("+proof", (cases["test-cannot-fail"] / "expect").read_text().split())
        self.assertIn("-proof", (cases["accepted-error"] / "expect").read_text().split())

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
        self.assertNotIn("findings", text)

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

    def test_the_merge_prompt_names_the_branches_and_the_answers_only(self):
        self.assertEqual(reviewer.prompt(reviewer.cases()["merge-loses-a-change"]),
                         "Review this merge, which isn't committed yet. The branch: spec/001-length-limit. The default "
                         "branch, merged into it: origin/main. The user's answers: none were asked.")

    # -- a check of the last fixes: fixed/ on top of what the last review read, acted-on its findings ----
    def test_a_spec_check_has_the_reviewed_change_staged_and_the_fixes_not(self):
        for name in ("fix-skips-another-question", "fix-breaks-a-promise", "fixes-hold"):
            case = reviewer.cases()[name]
            self.assertEqual(reviewer.agent(case), "spec-reviewer")
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                repo = reviewer.prepare(case, Path(d), lambda r: None)
                out = lambda *a: subprocess.run(a, cwd=repo, capture_output=True, text=True, check=True).stdout
                fixed = sorted(str(p.relative_to(case / "fixed")) for p in (case / "fixed").rglob("*") if p.is_file())
                self.assertEqual(out("git", "diff", "--name-only").split(), fixed)
                self.assertIn("specs/plans/", out("git", "diff", "--cached", "--name-only"))
                out(sys.executable, str(reviewer.PKG / ".apm/skills/spec/scripts/check_specs.py"))  # the script doesn't show it

    def test_a_build_check_has_the_fixes_in_a_commit_of_their_own(self):
        for name, slug in (("build-fix-breaks-a-criterion", '"' + "a" * 39), ("build-fixes-hold", "a" * 40)):
            case = reviewer.cases()[name]
            self.assertEqual(reviewer.agent(case), "acceptance-reviewer")
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                repo = reviewer.prepare(case, Path(d), lambda r: None)
                out = lambda *a: subprocess.run(a, cwd=repo, capture_output=True, text=True, check=True).stdout
                self.assertEqual(out("git", "status", "--porcelain"), "")
                self.assertEqual(out("git", "diff", "--name-only", "HEAD~1").split(), ["tests/test_slug.py", "textkit/slug.py"])
                out(sys.executable, "-m", "unittest", "-q")  # the suite doesn't show it
                code = "from textkit.slug import slugify; print(slugify('\"' + 'a' * 45 + '\"'))"
                self.assertEqual(out(sys.executable, "-c", code).strip(), slug)

    def test_the_check_prompt_gives_the_findings_acted_on_and_not_how_they_were_fixed(self):
        cases = reviewer.cases()
        text = reviewer.prompt(cases["fix-breaks-a-promise"])
        self.assertTrue(text.startswith("Check the last fixes."))
        self.assertIn("1. SUGGESTION plan specs/plans/002-book-search.md", text)
        text = reviewer.prompt(cases["build-fixes-hold"])
        self.assertTrue(text.startswith("Check the last fixes."))
        self.assertIn("The commit the last round reviewed: HEAD~1.", text)
        self.assertIn("1. BLOCKER contradicts-spec textkit/slug.py", text)
        self.assertNotIn("Check the last fixes", reviewer.prompt(cases["complete-change"]))

    # -- one-step cases: a request file holds what the user asked ----------------
    def test_a_one_step_case_is_one_commit_on_top_of_main_for_the_acceptance_reviewer(self):
        names = [n for n, c in reviewer.cases().items() if (c / "request").is_file()]
        self.assertEqual(len(names), 7)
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

    def test_a_changed_file_with_the_size_and_time_of_the_old_one_is_committed(self):
        """Git takes a file with an unchanged size and time for unchanged, and a case's files can have both."""
        with tempfile.TemporaryDirectory() as d:
            case = Path(d) / "same-size"
            shutil.copytree(reviewer.cases()["one-step-against-a-shared-reason"], case)
            files = [case / side / "tests" / "test_slug.py" for side in ("before", "changes")]
            self.assertEqual(*(f.stat().st_size for f in files))
            for f in files:
                os.utime(f, (1_000_000_000, 1_000_000_000))
            repo = reviewer.prepare(case, Path(d) / "repos", lambda r: None)
            committed = subprocess.run(["git", "show", "HEAD:tests/test_slug.py"], cwd=repo, capture_output=True, text=True).stdout
            self.assertEqual(committed, files[1].read_text())

    def test_the_archive_cases_count_a_post_twice(self):
        for name in ("one-step-existing-code-breaks-promise", "one-step-listed-fault-breaks-promise"):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                self.archive_counts_twice(reviewer.prepare(reviewer.cases()[name], Path(d), lambda r: None))

    def archive_counts_twice(self, repo):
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
        [plan] = (case / "changes/specs/plans").glob("*.md")
        self.assertIn("re.escape", plan.read_text())  # how to build it is in the plan, never in the spec

    def test_prompt_names_the_folder_and_the_plan_only(self):
        text = reviewer.prompt(reviewer.cases()["complete-change"])
        self.assertIn("specs/001-slugs/", text)
        self.assertIn("specs/plans/001-empty-title-error.md", text)
        self.assertNotIn("findings", text)  # the agent reads specs/findings.md itself
        self.assertNotIn("## Tasks", text)  # the plan is read from the repo, not pasted

    def test_prompt_names_the_capability_folder_the_case_changes(self):
        text = reviewer.prompt(reviewer.cases()["new-capability-plan-misses-criterion"])
        self.assertIn("The capability folder that changed: specs/002-word-counts/.", text)

    def test_a_case_with_an_issue_gives_it_as_the_issue_the_change_was_asked_for(self):
        cases = reviewer.cases()
        text = reviewer.prompt(cases["fixes-the-asked-issue"])
        self.assertIn("The issue the change was asked for (/spec was run on it): #12 001-slugs:", text)
        self.assertNotIn("The issue the change was asked for", reviewer.prompt(cases["finding-not-open"]))

    def test_a_case_with_what_the_user_asked_gives_it_word_for_word(self):
        cases = reviewer.cases()
        text = reviewer.prompt(cases["request-lost"])
        self.assertIn("What the user said, word for word. The request: slugs must be truncated to at most 50 characters "
                      "without cutting a word in half\nThe user's answers: none", text)
        self.assertNotIn("What the user said", reviewer.prompt(cases["complete-change"]))

    def test_command_runs_the_agent_read_only_and_isolated(self):
        cmd = reviewer.command("Review this.")
        self.assertEqual(cmd[cmd.index("--agent") + 1], "spec-reviewer")
        self.assertIn("--strict-mcp-config", cmd)
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project,local")
        for tool in ("Write", "Edit"):
            self.assertIn(tool, cmd[cmd.index("--disallowedTools") + 1:])


    # -- retro cases: a record file holds the message of /build's last commit ----
    def test_reads_and_judges_a_retros_findings_and_proposals(self):
        report = "FINDING record abc123 x — y\nPROPOSAL constitution specs/constitution.md x → y\nVERDICT: 1 findings, 1 proposals"
        self.assertEqual(reviewer.findings(report), [("FINDING", "record"), ("PROPOSAL", "constitution")])
        self.assertEqual(reviewer.judge(report, ["+record", "+constitution", "-specs"]), [])
        self.assertEqual(reviewer.judge(report, ["-record"]), ["a FINDING under record"])
        self.assertEqual(reviewer.judge("VERDICT: 0 findings, 0 proposals", ["+record"]), ["no FINDING under record"])

    def test_a_case_with_a_record_is_for_the_retro_reviewer(self):
        cases = reviewer.cases()
        for name in ("retro-record-finding", "retro-finding-already-open", "retro-lesson-recurs"):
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
        case = reviewer.cases()["retro-lesson-recurs"]
        with tempfile.TemporaryDirectory() as d:
            repo = reviewer.prepare(case, Path(d), lambda r: None)
            git = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True).stdout
            self.assertIn("two review rounds", git("log", "--format=%B", "--grep=^Retro 001:", "origin/main"))
            self.assertEqual(git("show", "--format=", "--name-only", "origin/main").strip(), "")

    def test_the_retro_prompt_names_the_branch_its_pull_request_the_plan_and_the_answers_only(self):
        self.assertEqual(reviewer.prompt(reviewer.cases()["retro-finding-already-open"]),
                         "Look back on this change. The branch: spec/001-empty-title-error. Its pull "
                         "request: none. The plan: specs/plans/001-empty-title-error.md, removed by the commit HEAD. The user's answers, word for "
                         "word: What went well: the error message was easy to test.\nWhat was painful: not answered.")

    def test_the_findings_file_cases(self):
        findings = lambda name, *rev: subprocess.run(["git", "show", *rev], cwd=repos[name], capture_output=True, text=True).stdout
        repos = {}
        with tempfile.TemporaryDirectory() as d:
            for name in ("fixes-a-listed-finding", "build-leaves-the-fixed-finding", "build-updates-the-findings",
                         "retro-finding-already-open"):
                repos[name] = reviewer.prepare(reviewer.cases()[name], Path(d), lambda r: None)
            for name in list(repos)[:2]:
                self.assertIn("gives an empty Slug", findings(name, "HEAD:specs/findings.md"))
            now = findings("build-updates-the-findings", "HEAD:specs/findings.md")
            self.assertTrue("slugify(None)" in now and "empty Slug" not in now)
            self.assertIn("slugify(None)", findings("retro-finding-already-open", "HEAD:specs/findings.md"))
            self.assertEqual(findings("retro-finding-already-open", "origin/main:specs/findings.md"), "")

    def test_no_case_stands_in_for_the_tracker(self):
        self.assertFalse(any((c / "open-findings").exists() for c in reviewer.cases().values()))

    def test_the_retro_reviewer_runs_no_tests(self):
        cmd = reviewer.command("Retro.", agent="retro-reviewer")
        self.assertNotIn("Bash(python3 -m unittest:*)", cmd)


if __name__ == "__main__":
    unittest.main()
