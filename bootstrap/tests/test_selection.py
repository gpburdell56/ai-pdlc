"""Tests for tests/selection.py: reading the cases, finding the size line in a
session's stream, and stopping the session there.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import json
import os
import stat
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import selection  # noqa: E402

CASES = """# Cases

| Case | Starts from | Request | Expected | Why |
|---|---|---|---|---|
| wording-plain | small | /spec 001 make the Summary plainer. | wording | Only a sentence. |
| unsure | small | /spec 001 make slugs better. | full | Too vague; when unsure, it is full. |

Text after the table.
"""


def text_event(text):
    return json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}})


def fake_claude(folder, events, then_sleep=30):
    """A stand-in for claude that prints stream-json events, then hangs."""
    p = Path(folder) / "claude"
    lines = "".join(f"print({e!r}, flush=True)\n" for e in events)
    p.write_text(f"#!{sys.executable}\nimport time\n{lines}time.sleep({then_sleep})\n")
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)


class Selection(unittest.TestCase):
    def test_reads_cases(self):
        cases = selection.parse_cases(CASES)
        self.assertEqual([c["case"] for c in cases], ["wording-plain", "unsure"])
        self.assertEqual(cases[0]["starts from"], "small")
        self.assertEqual(cases[0]["request"], "/spec 001 make the Summary plainer.")
        self.assertEqual(cases[1]["expected"], "full")

    def test_finds_the_size_line(self):
        found = selection.size_line(text_event("Read the spec.\n\nSize: small — only AC4 changes.\n\nNext"))
        self.assertEqual(found, ("small", "Size: small — only AC4 changes."))
        self.assertEqual(selection.size_line(text_event("**Size: full** — new capability"))[0], "full")
        self.assertIsNone(selection.size_line(text_event("The size check agrees.")))
        self.assertIsNone(selection.size_line(json.dumps({"type": "user", "message": {"content": "Size: small"}})))
        self.assertIsNone(selection.size_line("not json"))

    def test_stops_the_session_at_the_size_line(self):
        with tempfile.TemporaryDirectory() as d:
            claude = fake_claude(d, [json.dumps({"type": "system"}), text_event("Size: wording — one sentence.")])
            start = time.time()
            r = selection.run_case([claude], d, timeout=20)
            self.assertLess(time.time() - start, 10)  # stopped, not left to hang
            self.assertEqual(r["stated"], "wording")
            self.assertEqual(r["line"], "Size: wording — one sentence.")

    def test_gives_up_after_the_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            claude = fake_claude(d, [text_event("Let me read the spec first.")])
            r = selection.run_case([claude], d, timeout=1)
            self.assertIsNone(r["stated"])
            self.assertIn("Let me read the spec first.", r["last text"])

    def test_command_is_read_only_and_isolated(self):
        cmd = selection.command("/spec 001 x")
        self.assertIn("stream-json", cmd)
        self.assertIn("--strict-mcp-config", cmd)
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project,local")
        blocked = cmd[cmd.index("--disallowedTools") + 1:]
        for tool in ("Write", "Edit", "Bash", "Agent"):
            self.assertIn(tool, blocked)

    def test_the_note_says_the_session_can_only_read(self):
        # Told nothing, a case hunted for shell and edit tools and stopped with no size line.
        note = selection.command("x")[2]
        self.assertIn("can only read", note)

    def test_report(self):
        results = [
            {"case": "a", "expected": "small", "stated": "small", "line": "Size: small — x", "seconds": 12.0},
            {"case": "b", "expected": "full", "stated": "small", "line": "Size: small — y", "seconds": 20.0},
            {"case": "c", "expected": "full", "stated": None, "last text": "hmm", "seconds": 240.0},
        ]
        out = selection.report(results)
        self.assertIn("ok   a: small (12s): Size: small — x", out)
        self.assertIn("MISS b: expected full, stated small (20s): Size: small — y", out)
        self.assertIn("MISS c: expected full, no size line in 240s; last said: hmm", out)
        self.assertIn("1/3 cases sized as expected", out)


if __name__ == "__main__":
    unittest.main()
