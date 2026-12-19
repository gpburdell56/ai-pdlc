"""Tests for tests/runs.py: where a test run keeps its outputs and session logs.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import runs  # noqa: E402


class Runs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.home = self.d / "home"
        self.clone = self.d / "clone-pdlc-e2e-test"
        self.clone.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_folder_is_under_ai_pdlc_runs_with_date_kind_and_commit(self):
        p = runs.run_dir("e2e", root=self.d, rev="abc1234")
        self.assertTrue(p.is_dir())
        self.assertEqual(p.parent, self.d / ".ai-pdlc" / "runs")
        self.assertRegex(p.name, r"^\d{8}-\d{6}-e2e-abc1234$")  # to the second: parallel lanes and runs

    def test_project_folder_follows_claude_codes_naming(self):
        p = runs.project_dir(self.clone, home=self.home)
        self.assertEqual(p.parent, self.home / ".claude" / "projects")
        self.assertNotRegex(p.name, r"[^A-Za-z0-9-]")
        self.assertTrue(p.name.endswith("clone-pdlc-e2e-test"))

    def test_save_copies_the_session_and_its_subagents(self):
        project = runs.project_dir(self.clone, home=self.home)
        (project / "s1" / "subagents").mkdir(parents=True)
        (project / "s1.jsonl").write_text("{}\n")
        (project / "s1" / "subagents" / "a.jsonl").write_text("{}\n")
        dest = self.d / "run" / "sessions"
        saved = runs.save("s1", self.clone, dest, home=self.home)
        self.assertEqual(saved, dest / "s1.jsonl")
        self.assertTrue((dest / "s1.jsonl").is_file())
        self.assertTrue((dest / "s1" / "subagents" / "a.jsonl").is_file())

    def test_save_of_a_missing_session_returns_none(self):
        self.assertIsNone(runs.save("nope", self.clone, self.d / "run", home=self.home))

    def test_forget_removes_only_a_test_clones_project_folder(self):
        project = runs.project_dir(self.clone, home=self.home)
        project.mkdir(parents=True)
        runs.forget(self.clone, home=self.home)
        self.assertFalse(project.exists())
        mine = self.d / "my-project"
        mine.mkdir()
        kept = runs.project_dir(mine, home=self.home)
        kept.mkdir(parents=True)
        with self.assertRaises(ValueError):
            runs.forget(mine, home=self.home)
        self.assertTrue(kept.exists())

    def test_cli(self):
        project = runs.project_dir(self.clone, home=self.home)
        project.mkdir(parents=True)
        (project / "s2.jsonl").write_text("{}\n")
        env = {**os.environ, "HOME": str(self.home)}
        out = subprocess.run([sys.executable, str(HERE / "runs.py"), "save", "s2", str(self.clone), str(self.d / "out")],
                             capture_output=True, text=True, env=env, check=True).stdout.strip()
        self.assertEqual(out, str(self.d / "out" / "s2.jsonl"))


if __name__ == "__main__":
    unittest.main()
