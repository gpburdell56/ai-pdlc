"""replay.py shows a session as it was, without its retro."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay  # noqa: E402


def entry(kind, *blocks):
    return json.dumps({"type": kind, "timestamp": "2026-12-20T10:00:00Z", "message": {"content": list(blocks)}})


def use(id_, name, **i):
    return entry("assistant", {"type": "tool_use", "id": id_, "name": name, "input": i})


def result(id_, text, **more):
    return entry("user", {"type": "tool_result", "tool_use_id": id_, "content": text, **more})


class Render(unittest.TestCase):
    def show(self, *lines):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "s.jsonl"
            log.write_text("\n".join(lines))
            return replay.render(log)

    def test_a_refused_command_is_shown(self):
        out = self.show(use("1", "Bash", command="python3 -c 'x'"), result("1", "This command requires approval", is_error=True))
        self.assertIn("Bash: python3 -c 'x'", out)
        self.assertIn("ERROR: This command requires approval", out)

    def test_the_log_ends_where_the_retro_starts(self):
        for start in (use("2", "Read", file_path="/p/.claude/skills/retro/SKILL.md"), use("2", "Skill", skill="retro"),
                      use("2", "Agent", subagent_type="retro-reviewer"),
                      use("2", "Bash", command="python3 .claude/skills/retro/scripts/session_stats.py x")):
            out = self.show(use("1", "Bash", command="git push"), start, result("2", "a proposal"), use("3", "Bash", command="late"))
            self.assertIn("git push", out)
            self.assertNotIn("proposal", out)
            self.assertNotIn("late", out)
            self.assertIn("[left out for this review]", out)

    def test_an_earlier_retro_is_left_out(self):
        out = self.show(use("1", "Bash", command="git log"), result("1", "abc Retro 001: use a stub"),
                        use("2", "Bash", command="python3 .claude/skills/spec/scripts/open_items.py"), result("2", "use a stub"),
                        entry("assistant", {"type": "text", "text": "Reading.\nThe retro said to use a stub."}))
        self.assertNotIn("stub", out)
        self.assertIn("Reading.", out)

    def test_a_package_file_is_named_and_a_long_text_keeps_both_ends(self):
        out = self.show(use("1", "Read", file_path="/p/.claude/skills/build/SKILL.md"), result("1", "the whole skill"),
                        use("2", "Bash", command="x"), result("2", "START" + "." * 5000 + "END"))
        self.assertIn("skills/build/SKILL.md, see package/", out)
        self.assertNotIn("the whole skill", out)
        self.assertRegex(out, r"START[\s\S]*characters cut[\s\S]*END")


class OneStep(unittest.TestCase):
    def test_the_request_describes_one_step_changes(self):
        ask = replay.ASK.replace(*replay.ONE_STEP)
        self.assertNotEqual(ask, replay.ASK)
        self.assertIn("change.instructions.md", ask)

    def test_a_saved_run_reads_its_own_table_or_its_pieces(self):
        run = replay.Saved(Path("/r"), "abc")
        self.assertEqual(run.tables(), [Path("/r/sessions.tsv")])
        self.assertEqual(run._replace(pieces=("a", "b")).tables(), [Path("/r/onestep/a/sessions.tsv"), Path("/r/onestep/b/sessions.tsv")])


if __name__ == "__main__":
    unittest.main()
