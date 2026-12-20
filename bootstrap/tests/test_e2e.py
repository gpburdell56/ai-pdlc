"""e2e.py's parts that need no Claude: its arguments, playing the user without pull
requests, and the checks that read a scenario's records from git."""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e2e  # noqa: E402

PLAN = """# Plan: add a title

## Tasks
- [x] (AC1) reject empty titles
  - Red: (AC1) test_ac1_rejects_empty fails: no ValueError raised
  - Green: (AC1) test_ac1_rejects_empty
"""


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class Parse(unittest.TestCase):
    def parse(self, *argv, **env):
        old = dict(os.environ)
        os.environ.update(env)
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                return e2e.parse(list(argv))
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_local_by_default_in_two_lanes(self):
        a = self.parse()
        self.assertEqual((a.remote, a.jobs), ("local", 2))

    def test_github_runs_one_lane(self):
        a = self.parse("--github", "--reset")
        self.assertEqual((a.remote, a.jobs, a.reset), ("github", 1, True))

    def test_refuses_what_a_run_cannot_do(self):
        for argv, env in ((["--reset"], {}), (["--github", "--jobs", "2"], {}), ([], {"E2E_REMOTE": "gitlab"}),
                          ([], {"E2E_REPO": "someone/production"})):
            with self.subTest(argv=argv, env=env), self.assertRaises(SystemExit):
                self.parse(*argv, **env)


class Records(unittest.TestCase):
    """A clone with a bare origin, one scenario's /spec and /build commits on a branch."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.origin, self.clone = self.tmp / "origin.git", self.tmp / "clone"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.origin))
        git(self.tmp, "clone", "-q", str(self.origin), str(self.clone))
        c = self.clone
        git(c, "config", "user.email", "t@example.com")
        git(c, "config", "user.name", "t")
        (c / "README.md").write_text("sample\n")
        git(c, "add", "-A")
        git(c, "commit", "-qm", "baseline")
        git(c, "push", "-q", "origin", "HEAD:main")
        self.old = os.getcwd()
        os.chdir(c)
        self.run_ = object.__new__(e2e.Run)
        self.run_.work, self.run_.remote, self.run_.log = self.tmp, "local", self.tmp / "e2e.log"
        self.run_.sessions = self.tmp / "sessions.tsv"
        self.run_.sessions.write_text("")
        self.run_.snapshot("s")

    def tearDown(self):
        os.chdir(self.old)

    def spec(self, branch="spec/001-title"):
        git(self.clone, "checkout", "-q", "-b", branch)
        Path("specs/plans").mkdir(parents=True)
        Path("specs/plans/001-title.md").write_text(PLAN)
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-qm", "Spec: title\n\nPlan: specs/plans/001-title.md\nSize: small — one rule\n"
                                         "Spec review: 0 blockers")
        git(self.clone, "push", "-q", "-u", "origin", "HEAD")

    def build(self, paste=True):
        out = subprocess.run([sys.executable, str(e2e.CHECK_SPECS), "--test-first", "specs/plans/001-title.md"],
                             capture_output=True, text=True).stdout.strip()
        Path("specs/plans/001-title.md").unlink()
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-qm", "Build: title\n\nPlan: removed specs/plans/001-title.md\n"
                                         "Review: 0 blockers\nProcess: 1 tasks\n" + (out if paste else ""))
        git(self.clone, "push", "-q", "origin", "HEAD")

    def test_a_branch_with_its_plan_waits_for_build(self):
        self.spec()
        self.run_.merge_local()
        self.assertEqual(self.run_.unmerged(), ["spec/001-title"])
        self.assertFalse(e2e.check_all_merged(self.run_, "s"))

    def test_a_built_change_is_merged_and_its_records_pass(self):
        self.spec()
        self.build()
        self.run_.merge_local()
        self.assertEqual(self.run_.unmerged(), [])
        for check in (e2e.check_all_merged, e2e.check_plan_committed, e2e.check_plan_removed,
                      e2e.check_build_record, e2e.check_process_counts, e2e.check_one_plan):
            with self.subTest(check=check.__name__):
                self.assertTrue(check(self.run_, "s"))
        self.assertFalse(e2e.check_no_plan(self.run_, "s"))

    def test_a_record_must_paste_the_test_first_lines(self):
        self.spec()
        self.build(paste=False)
        self.run_.merge_local()
        self.assertTrue(e2e.check_build_record(self.run_, "s"))
        self.assertFalse(e2e.check_process_counts(self.run_, "s"))

    def test_nothing_merged_means_no_plan_and_no_record(self):
        self.assertTrue(e2e.check_no_plan(self.run_, "s"))
        self.assertFalse(e2e.check_plan_committed(self.run_, "s"))
        self.assertFalse(e2e.check_build_record(self.run_, "s"))

    def test_main_moved_and_leftovers_are_per_scenario(self):
        (self.tmp / "main-moved").write_text("other.1-spec\n")
        (self.tmp / "other.1-spec.leftovers").write_text("?? x\n")
        self.assertTrue(e2e.check_main_unmoved(self.run_, "s"))
        self.assertTrue(e2e.check_no_leftovers(self.run_, "s"))
        (self.tmp / "main-moved").write_text("s.2-build\n")
        (self.tmp / "s.2-build.leftovers").write_text("?? x\n")
        self.assertFalse(e2e.check_main_unmoved(self.run_, "s"))
        self.assertFalse(e2e.check_no_leftovers(self.run_, "s"))


if __name__ == "__main__":
    unittest.main()
