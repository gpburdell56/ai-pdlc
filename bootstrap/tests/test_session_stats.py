"""Tests for /retro's session_stats.py: the change's sessions found by branch, and
counts only, never what the sessions saw.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / ".apm" / "skills" / "retro" / "scripts" / "session_stats.py"
sys.path.insert(0, str(SCRIPT.parent))
sys.path.insert(0, str(HERE))
import session_stats as ss  # noqa: E402
from test_logs import Log, build, spec_small, tick  # noqa: E402

SECRET = "hunter2-not-for-the-retro"
BRANCH = "spec/001-empty-title"


def project(folder):
    """A project folder with /spec and /build on the change's branch, and a session on another."""
    spec = spec_small(Log(sid="a")).bash(f"echo {SECRET} > /tmp/x", SECRET)
    spec.command("spec", f"001 also {SECRET}")
    spec.tool("Write", {"file_path": "/tmp/edit_spec.py", "content": SECRET}, "ok")
    spec.write(folder)
    b = build(Log(sid="b"))
    b.bash("python3 -m unittest tests.test_slug", f"Exit code 1\nFAILED {SECRET}", error=True)
    b.bash("python3 -m unittest 2>&1 | tail -3", "FAILED (failures=1)")  # tail exits 0: the output says
    b.bash("python3 -m unittest 2>&1 | grep -E '^(FAIL|Ran)' | sort | uniq -c",
           "   1 FAILED (errors=8)\n   1 Ran 8 tests")  # counted lines (run 573329a)
    b.bash("python3 -m unittest", "OK")
    b.bash(f"ls {SECRET.upper()}", "Exit code 2\nNo such file", error=True)
    tick(b, "(AC3) (added) A Title of spaces")
    b.tool("Write", {"file_path": "/p/textkit/slug.py", "content": SECRET}, "ok")
    b.bash(f"git ls-tree -r origin/{SECRET}", "This command requires approval", error=True)
    b.write(folder)
    Log(sid="c", branch="spec/002-other").command("build", "002").spend("m9", 0, 0, 0, 999).write(folder)
    return Path(folder)


class Sessions(unittest.TestCase):
    def test_finds_the_sessions_on_the_branch_only(self):
        found = ss.sessions(project(tempfile.mkdtemp()), BRANCH)
        self.assertEqual([p.stem for p in found], ["a", "b"])

    def test_no_folder_or_no_session_finds_none(self):
        self.assertEqual(ss.sessions(Path(tempfile.mkdtemp()) / "missing", BRANCH), [])
        self.assertEqual(ss.sessions(project(tempfile.mkdtemp()), "spec/009-none"), [])


class Report(unittest.TestCase):
    def report(self, folder, branch=BRANCH):
        out = io.StringIO()
        with redirect_stdout(out):
            ss.main([branch, "--project-dir", str(folder)])
        return out.getvalue()

    def test_counts_per_skill_run_review_task_and_blocked_command(self):
        text = self.report(project(tempfile.mkdtemp()))
        self.assertIn(f"Sessions on {BRANCH} on this machine: 2", text)
        self.assertIn("- /spec 001: ", text)
        self.assertIn("spec-reviewer 2 rounds (round 1: BLOCKER size, SUGGESTION language; round 2: none), ready", text)
        self.assertIn("acceptance-reviewer 1 round (round 1: none), ready", text)
        self.assertIn("Tasks of /build 001: AC2 ", text)
        self.assertIn("AC3 ", text)
        self.assertIn("after the tasks ", text)
        self.assertIn("Blocked commands: gh pr ×1, git ls-tree ×1", text)
        self.assertIn("Scripts written on the fly: edit_spec.py, fix.py", text)

    def test_the_summary_counts_a_reviewers_blocked_command_as_its_run_line_does(self):
        proj = Path(tempfile.mkdtemp())
        log = Log(sid="s9", branch=BRANCH).command("spec", "001 x").write(proj)
        sub = Log(sid="s9", branch=BRANCH).bash("python3 -c 'print(1)'", "Permission to use Bash has been denied",
                                                error=True)
        (proj / "s9" / "subagents").mkdir(parents=True)
        p = sub.write(proj / "s9" / "subagents")
        p.rename(p.with_name("agent-a1.jsonl"))
        (p.with_name("agent-a1.meta.json")).write_text('{"agentType": "spec-reviewer"}')
        text = self.report(proj)
        self.assertIn("blocked: python3 -c", text)
        self.assertIn("Blocked commands: python3 -c ×1", text)

    def test_each_run_and_task_says_what_it_wrote_ran_and_failed(self):
        text = self.report(project(tempfile.mkdtemp()))
        specs = [l for l in text.splitlines() if l.startswith("- /spec 001: ")]
        self.assertIn("scripts: edit_spec.py", specs[-1])  # the second /spec run wrote it
        self.assertNotIn("scripts:", specs[0])
        tasks = next(l for l in text.splitlines() if l.startswith("- Tasks of /build 001: "))
        ac3 = tasks.split("AC3 ", 1)[1]
        self.assertIn("scripts: fix.py", ac3)
        self.assertIn("test runs: failed, failed, failed, passed", ac3)
        self.assertIn("failed: ls (exit 2)", ac3)
        self.assertIn("blocked: gh pr", ac3)

    def test_never_prints_what_the_sessions_saw(self):
        text = self.report(project(tempfile.mkdtemp()))
        self.assertNotIn(SECRET, text)
        self.assertNotIn("slugify accepts None", text)  # a Finding: line's text: the records carry it
        self.assertNotIn("--body", text)
        self.assertNotIn("empty titles raise", text)  # the words of the request

    def test_the_retro_reviewers_verdict_is_its_counts(self):
        folder = tempfile.mkdtemp()
        (Log(sid="r").command("retro", "001")
         .tool("Agent", {"subagent_type": "retro-reviewer", "prompt": "Retro"},
               "FINDING record abc123 x — y\nVERDICT: 1 findings, 0 proposals")).write(folder)
        self.assertIn("retro-reviewer 1 round (round 1: FINDING record), 1 findings, 0 proposals", self.report(folder))

    def test_no_logs_is_one_line_and_not_an_error(self):
        r = subprocess.run([sys.executable, str(SCRIPT), BRANCH, "--project-dir", tempfile.mkdtemp()],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), f"No session logs for {BRANCH} on this machine: "
                                           "the retro uses the records only.")

    def test_the_default_project_folder_is_claude_codes(self):
        self.assertEqual(ss.project_dir("/Users/x/my repo", home="/h"),
                         Path("/h/.claude/projects/-Users-x-my-repo"))


if __name__ == "__main__":
    unittest.main()
