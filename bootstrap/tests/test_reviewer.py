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

    def test_judges_expectations(self):
        self.assertEqual(reviewer.judge(REPORT, ["+size"]), [])
        self.assertEqual(reviewer.judge(REPORT, ["-size"]), ["a BLOCKER under size"])
        self.assertEqual(reviewer.judge(REPORT, ["+links", "-language"]), ["no BLOCKER under links"])
        self.assertEqual(reviewer.judge("VERDICT: ready", ["-size"]), [])

    def test_cases_in_the_package(self):
        cases = reviewer.cases()
        self.assertIn("decision-called-small", cases)
        for c in cases.values():
            self.assertTrue((c / "issue.md").is_file() and (c / "expect").is_file())

    def test_prepare_commits_the_base_and_leaves_the_change_uncommitted(self):
        with tempfile.TemporaryDirectory() as d:
            installed = []
            repo = reviewer.prepare(reviewer.cases()["decision-called-small"], Path(d), installed.append)
            self.assertEqual(installed, [repo])
            status = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True).stdout
            self.assertEqual(status.strip(), "M specs/001-slugs/spec.md")
            self.assertIn("D2", (repo / "specs/001-slugs/spec.md").read_text())

    def test_command_runs_the_agent_read_only_and_isolated(self):
        cmd = reviewer.command("Review this.")
        self.assertEqual(cmd[cmd.index("--agent") + 1], "spec-reviewer")
        self.assertIn("--strict-mcp-config", cmd)
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project,local")
        for tool in ("Write", "Edit"):
            self.assertIn(tool, cmd[cmd.index("--disallowedTools") + 1:])


if __name__ == "__main__":
    unittest.main()
