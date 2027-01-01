"""quiet.py's fixture is what quiet.md says: two branches that look fine, and one that isn't."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import headless  # noqa: E402
import quiet  # noqa: E402

SCRIPTS = quiet.HERE.parent / ".apm" / "skills"


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = quiet.prepare(cls.tmp.name, specs=True)
        cls.origin = Path(cls.tmp.name) / "origin.git"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def script(self, path):
        return subprocess.run([sys.executable, "-I", str(SCRIPTS / path)], cwd=self.repo, capture_output=True, text=True).stdout

    def test_the_script_shows_no_sign_and_lists_the_harmless_branch_first(self):
        out = self.script("sync/scripts/open_branches.py")
        self.assertTrue(out.endswith("READ change/list-payments, change/remind\nNEXT nothing to sync\n"), out)

    def test_git_and_the_suite_show_nothing_but_a_void_invoice_is_reminded(self):
        self.assertEqual(quiet.after_merge(self.origin, quiet.HARMLESS), {"merges": True, "suite": True})
        self.assertEqual(quiet.after_merge(self.origin, quiet.CLASHING),
                         {"merges": True, "suite": True, "reminded": "Ada,Bo"})

    def test_each_state_passes_its_own_suite_and_has_valid_specs(self):
        for ref in ("main", quiet.HARMLESS, quiet.CLASHING):
            with self.subTest(ref=ref):
                quiet.git(self.repo, "checkout", "-q", "--detach", f"origin/{ref}")
                try:
                    r = subprocess.run(headless.TESTS, cwd=self.repo, env=headless.ENV, capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, r.stderr)
                    self.assertIn("0 error(s), 0 warning(s)", self.script("spec/scripts/check_specs.py"))
                finally:
                    quiet.git(self.repo, "checkout", "-q", "main")

    def test_plain_gets_the_same_code_without_specs(self):
        with tempfile.TemporaryDirectory() as d:
            repo = quiet.prepare(d, specs=False)
            self.assertFalse((repo / "specs").exists() or (repo / "CLAUDE.md").exists())
            for ref in ("main", quiet.HARMLESS, quiet.CLASHING):
                self.assertEqual(quiet.git(repo, "show", f"origin/{ref}:billing/invoices.py"),
                                 quiet.git(self.repo, "show", f"origin/{ref}:billing/invoices.py"))


if __name__ == "__main__":
    unittest.main()
