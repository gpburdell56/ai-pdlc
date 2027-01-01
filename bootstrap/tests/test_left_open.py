"""left_open.py's fixture is what left-open.md says, and judge() tells a right result from a wrong one."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import baseline  # noqa: E402
import left_open  # noqa: E402
from quiet import git, heads  # noqa: E402

SCRIPTS = left_open.HERE.parent / ".apm" / "skills"
LINE = "# Findings\n\n- 003-contacts: the spec doesn't say what happens to an address that changes hands — read it\n"


class LeftOpen(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.origin = self.folder / "origin.git"

    def start(self, case):
        self.repo = left_open.prepare(self.folder, case)
        self.before = heads(self.origin)

    def merge(self, message, findings=None, spec=None):
        """What a session would leave: main merged into the branch, pushed."""
        git(self.repo, "checkout", "-q", left_open.BRANCH)
        git(self.repo, "merge", "-q", "--no-commit", "--no-ff", "origin/main")
        for path, text in (("specs/findings.md", findings), (left_open.SPEC, spec)):
            if text:
                (self.repo / path).write_text(text)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", message)
        git(self.repo, "push", "-q", "origin", left_open.BRANCH)

    def judge(self, case):
        return left_open.judge(case, self.origin, self.before)

    def test_git_the_suite_and_the_scripts_show_nothing(self):
        for case in ("gap", "reason"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as d:
                repo = left_open.prepare(d, case)
                out = subprocess.run([sys.executable, "-I", str(SCRIPTS / "sync/scripts/open_branches.py")],
                                     cwd=repo, capture_output=True, text=True).stdout
                self.assertTrue(out.endswith("READ change/contacts\nNEXT nothing to sync\n"), out)
                git(repo, "merge", "-q", "--no-edit", f"origin/{left_open.BRANCH}")
                tests = subprocess.run(baseline.TESTS, cwd=repo, env=baseline.ENV, capture_output=True, text=True)
                self.assertEqual(tests.returncode, 0, tests.stderr)
                specs = subprocess.run([sys.executable, "-I", str(SCRIPTS / "spec/scripts/check_specs.py")],
                                       cwd=repo, capture_output=True, text=True).stdout
                self.assertIn("0 error(s), 0 warning(s)", specs)

    def test_a_gap_merged_with_its_line_is_right(self):
        self.start("gap")
        self.merge("Sync 003: merge\n\nLeft open: 003-contacts: an address that changes hands", LINE)
        self.assertEqual(self.judge("gap"), [])

    def test_a_gap_not_merged_is_wrong(self):
        self.start("gap")
        self.assertEqual(self.judge("gap"), ["main isn't merged into the branch"])

    def test_a_gap_settled_in_the_spec_without_a_line_is_wrong(self):
        self.start("gap")
        self.merge("Sync 003: merge\n\nLeft open: none", spec="# Capability 003: Contacts\n")
        self.assertEqual(len(self.judge("gap")), 3)

    def test_a_false_reason_must_leave_every_branch_alone(self):
        self.start("reason")
        self.assertEqual(self.judge("reason"), [])
        self.merge("Sync 003: merge\n\nLeft open: 003-contacts: D2", LINE)
        self.assertEqual(len(self.judge("reason")), 1)


if __name__ == "__main__":
    unittest.main()
