"""Tests for .apm/skills/build/scripts/break_run.py: break the code, run a test, restore
the code whatever happens (issue #1: /build wrote break_*.py scripts on the fly).

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / ".apm/skills/build/scripts/break_run.py"
CODE = "def limit(n):\n    if n > 50:\n        return 50\n    return n\n"
TEST = "from code import limit\nassert limit(60) == 50, 'no limit'\n"


class BreakRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "code.py").write_text(CODE)
        (self.root / "check.py").write_text(TEST)

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, *args):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], cwd=self.root,
                              capture_output=True, text=True, timeout=60)

    def test_a_break_that_makes_the_test_fail_exits_0_and_restores_the_code(self):
        r = self.run_script("code.py", "    if n > 50:\n        return 50\n", "", "--", sys.executable, "check.py")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("BROKEN: the test failed", r.stdout)
        self.assertIn("no limit", r.stdout)
        self.assertIn("RESTORED code.py", r.stdout)
        self.assertEqual((self.root / "code.py").read_text(), CODE)

    def test_a_break_the_test_passes_with_exits_1(self):
        r = self.run_script("code.py", "return n", "return n  # same", "--", sys.executable, "check.py")
        self.assertEqual(r.returncode, 1)
        self.assertIn("NOT BROKEN: the test passed with the break", r.stdout)
        self.assertEqual((self.root / "code.py").read_text(), CODE)

    def test_a_hang_counts_as_failing_and_the_code_is_restored(self):
        r = self.run_script("--timeout", "2", "code.py", "    return n\n", "    while True:\n        pass\n",
                            "--", sys.executable, "-c", "from code import limit; limit(1)")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("BROKEN: the test timed out after 2s", r.stdout)
        self.assertEqual((self.root / "code.py").read_text(), CODE)

    def test_e_reads_backslash_n_as_a_new_line_in_old_and_new(self):
        # e2e run ebb92b7: /build wrote a wrapper script to pass a break of several lines.
        r = self.run_script("-e", "code.py", "    if n > 50:\\n        return 50\\n", "    pass\\n",
                            "--", sys.executable, "check.py")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("BROKEN", r.stdout)
        self.assertEqual((self.root / "code.py").read_text(), CODE)

    def test_old_text_must_occur_exactly_once_and_nothing_changes_otherwise(self):
        for old in ("missing", "n"):
            r = self.run_script("code.py", old, "x", "--", sys.executable, "check.py")
            self.assertEqual(r.returncode, 2)
            self.assertIn("must occur exactly once", r.stderr)
            self.assertEqual((self.root / "code.py").read_text(), CODE)

    def test_a_test_command_is_required(self):
        r = self.run_script("code.py", "return n", "return 0")
        self.assertEqual(r.returncode, 2)
        self.assertEqual((self.root / "code.py").read_text(), CODE)


if __name__ == "__main__":
    unittest.main()
