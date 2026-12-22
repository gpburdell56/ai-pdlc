"""Tests for session_stats.py, the reader of session logs, on what test_logs.py leaves out:
what a /build task wrote, ran and failed.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import session_stats as ss  # noqa: E402
from test_logs import Log, build, tick  # noqa: E402


class Tasks(unittest.TestCase):
    def test_each_task_says_what_it_wrote_ran_and_failed(self):
        b = build(Log(sid="b"))
        b.bash("python3 -m unittest tests.test_slug", "Exit code 1\nFAILED x", error=True)
        b.bash("python3 -m unittest 2>&1 | tail -3", "FAILED (failures=1)")  # tail exits 0: the output says
        b.bash("python3 -m unittest 2>&1 | grep -E '^(FAIL|Ran)' | sort | uniq -c",
               "   1 FAILED (errors=8)\n   1 Ran 8 tests")  # counted lines (run 573329a)
        b.bash("python3 -m unittest", "OK")
        b.bash("ls x", "Exit code 2\nNo such file", error=True)
        tick(b, "(AC3) (added) A Title of spaces")
        first, second, _ = ss.task_costs(b.write(tempfile.mkdtemp()))
        self.assertEqual((first["task"], second["task"]), ("AC2", "AC3"))
        self.assertEqual(second["scripts"], ["fix.py"])
        self.assertEqual(second["tests"], ["failed", "failed", "failed", "passed"])
        self.assertEqual(second["failed"], ["ls (exit 2)"])
        self.assertEqual(second["blocked"], ["gh pr"])

    def test_the_retro_reviewers_verdict_is_its_counts(self):
        log = (Log(sid="r").command("retro", "001")
               .tool("Agent", {"subagent_type": "retro-reviewer", "prompt": "Retro"},
                     "FINDING record abc123 x — y\nVERDICT: 1 findings, 0 proposals")).write(tempfile.mkdtemp())
        review = next(e for e in ss.extract(log) if e["event"] == "review")
        self.assertEqual((review["rules"], review["verdict"]), (["FINDING record"], "1 findings, 0 proposals"))


if __name__ == "__main__":
    unittest.main()
