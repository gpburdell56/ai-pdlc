"""Tests for tests/e2e_timing.py's incident report: blocked tool calls and
scripts a step wrote on the fly.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e2e_timing  # noqa: E402

SCRIPT = HERE / "e2e_timing.py"
CLONE = "/work/pdlc-e2e-test"


def session(*calls):
    """A session log: each call is (tool name, input, result text, is_error)."""
    lines = [{"type": "user", "timestamp": "2026-12-19T10:00:00Z", "cwd": CLONE,
              "message": {"content": "/build 002"}}]
    for i, (name, inp, result, is_error) in enumerate(calls):
        lines.append({"type": "assistant", "timestamp": f"2026-12-19T10:0{i}:01Z", "cwd": CLONE,
                      "message": {"content": [{"type": "tool_use", "id": f"t{i}", "name": name, "input": inp}]}})
        result_block = {"type": "tool_result", "tool_use_id": f"t{i}", "content": result, "is_error": is_error}
        lines.append({"type": "user", "timestamp": f"2026-12-19T10:0{i}:02Z", "cwd": CLONE,
                      "message": {"content": [result_block]}})
        if is_error:  # the logs sometimes record a result twice
            lines.append(dict(lines[-1]))
    return "\n".join(json.dumps(line) for line in lines) + "\n"


BLOCKED = ("Bash", {"command": "echo ${X}"}, "A variable in braces in this command can't be checked before it runs", True)
TICK = ("Write", {"file_path": "/work/tmp/tick.py", "content": "print(1)"}, "ok", False)
HEREDOC = ("Bash", {"command": "cat > /work/tmp/mutate.py <<'EOF'\nprint(1)\nEOF"}, "", False)
DOTFILE = ("Write", {"file_path": CLONE + "/.break_check.py", "content": ""}, "ok", False)
PRODUCT = ("Write", {"file_path": CLONE + "/textkit/filename.py", "content": ""}, "ok", False)
TEST = ("Edit", {"file_path": CLONE + "/tests/test_names.py", "old_string": "a", "new_string": "b"}, "ok", False)
FAILED = ("Bash", {"command": "python3 -m unittest"}, "Exit code 1", True)


class Incidents(unittest.TestCase):
    def write(self, folder, name, *calls):
        p = Path(folder) / name
        p.write_text(session(*calls))
        return p

    def test_counts_each_blocked_call_once(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d, "a.jsonl", BLOCKED, FAILED, BLOCKED)
            self.assertEqual(len(e2e_timing.incidents(p)["blocked"]), 2)

    def test_finds_scripts_written_outside_the_project_code(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d, "a.jsonl", TICK, HEREDOC, DOTFILE, PRODUCT, TEST)
            self.assertEqual(e2e_timing.incidents(p)["scripts"], ["tick.py", "mutate.py", ".break_check.py"])

    def test_report_misses_on_a_blocked_call_and_appends_history(self):
        with tempfile.TemporaryDirectory() as d:
            a = self.write(d, "a.jsonl", BLOCKED, TICK)
            b = self.write(d, "b.jsonl", TICK, HEREDOC)
            sessions = Path(d) / "sessions.tsv"
            sessions.write_text(f"13-spec\t{a}\n14-build\t{b}\n15-retro\t{d}/missing.jsonl\n")
            history = Path(d) / "history.tsv"
            out = subprocess.run([sys.executable, str(SCRIPT), "--incidents", str(sessions),
                                  "--history", str(history), "--label", "abc1234 steps 13..15"],
                                 capture_output=True, text=True, check=True).stdout
            self.assertIn("MISS no tool call was blocked (13-spec: 1)", out)
            self.assertIn("14-build: mutate.py, tick.py", out)
            self.assertIn("15-retro: no session log", out)
            rows = history.read_text().splitlines()
            self.assertEqual(rows[0].split("\t")[0], "date")  # header on first write
            self.assertIn("abc1234 steps 13..15", rows[1])
            self.assertIn("13-spec:1", rows[1])
            self.assertIn("tick.py x2", rows[1])

    def test_report_is_ok_with_no_blocked_call(self):
        with tempfile.TemporaryDirectory() as d:
            a = self.write(d, "a.jsonl", FAILED)
            sessions = Path(d) / "sessions.tsv"
            sessions.write_text(f"12-idea\t{a}\n")
            out = subprocess.run([sys.executable, str(SCRIPT), "--incidents", str(sessions)],
                                 capture_output=True, text=True, check=True).stdout
            self.assertIn("ok   no tool call was blocked", out)


if __name__ == "__main__":
    unittest.main()
