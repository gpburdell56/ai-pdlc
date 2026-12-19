"""Tests for .apm/skills/bootstrap/scripts/trace_setup.py: turning the PDLC trace
on (the default) or off in a project.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / ".apm/skills/bootstrap/scripts/trace_setup.py"
HOOK = 'python3 "$CLAUDE_PROJECT_DIR/.claude/skills/retro/scripts/trace.py" hook'


class TraceSetup(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / ".claude").mkdir()
        self.settings = self.dir / ".claude" / "settings.json"

    def run_it(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.dir,
                              capture_output=True, text=True, check=True).stdout

    def hooks(self):
        return [h["command"] for g in json.loads(self.settings.read_text())["hooks"]["SessionEnd"] for h in g["hooks"]]

    def test_without_write_it_only_prints(self):
        out = self.run_it()
        self.assertIn(HOOK, out)
        self.assertIn(".ai-pdlc/", out)
        self.assertFalse(self.settings.exists())
        self.assertFalse((self.dir / ".gitignore").exists())

    def test_write_adds_the_hook_and_the_ignore_once_and_keeps_the_rest(self):
        self.settings.write_text(json.dumps({"permissions": {"allow": ["Bash(git status:*)"]},
                                             "hooks": {"SessionEnd": [{"hooks": [{"type": "command", "command": "echo bye"}]}]}}))
        (self.dir / ".gitignore").write_text("node_modules/")
        self.run_it("--write")
        self.run_it("--write")
        self.assertEqual(self.hooks(), ["echo bye", HOOK])
        self.assertEqual(json.loads(self.settings.read_text())["permissions"]["allow"], ["Bash(git status:*)"])
        self.assertEqual((self.dir / ".gitignore").read_text(), "node_modules/\n.ai-pdlc/\n")

    def test_off_removes_only_the_trace_hook(self):
        self.settings.write_text(json.dumps({"hooks": {"SessionEnd": [{"hooks": [{"type": "command", "command": "echo bye"}]}]}}))
        self.run_it("--write")
        out = self.run_it("--off")
        self.assertEqual(self.hooks(), ["echo bye"])
        self.assertIn("off", out)
        self.run_it("--off")  # already off: no change, no error
        self.assertEqual(self.hooks(), ["echo bye"])


if __name__ == "__main__":
    unittest.main()
