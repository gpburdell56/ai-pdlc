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
                                  "--history", str(history), "--label", "abc1234 steps 13..15",
                                  "--minutes", "41", "--checks", "17/18"],
                                 capture_output=True, text=True, check=True).stdout
            self.assertIn("MISS no tool call was blocked (13-spec: 1)", out)
            self.assertIn("14-build: mutate.py, tick.py", out)
            self.assertIn("15-retro: no session log", out)
            rows = history.read_text().splitlines()
            self.assertEqual(rows[0].split("\t")[0], "date")  # header on first write
            self.assertIn("abc1234 steps 13..15", rows[1])
            self.assertIn("13-spec:1", rows[1])
            self.assertIn("tick.py x2", rows[1])
            row = dict(zip(rows[0].split("\t"), rows[1].split("\t")))
            self.assertEqual(row["step tokens (output/input/cache reads)"], "13-spec:-,14-build:-")
            self.assertEqual(row["minutes"], "41")
            self.assertEqual(row["checks"], "17/19")  # plus this report's: a blocked call
            # wall time of each step's session, first to last entry
            self.assertEqual(row["step minutes"], "13-spec:1.0,14-build:1.0")
            self.assertIn("13-spec 1.0m", out)

    def test_report_is_ok_with_no_blocked_call(self):
        with tempfile.TemporaryDirectory() as d:
            a = self.write(d, "a.jsonl", FAILED)
            sessions = Path(d) / "sessions.tsv"
            sessions.write_text(f"12-idea\t{a}\n")
            out = subprocess.run([sys.executable, str(SCRIPT), "--incidents", str(sessions)],
                                 capture_output=True, text=True, check=True).stdout
            self.assertIn("ok   no tool call was blocked", out)

    def scenarios(self, folder, **budgets):
        d = Path(folder) / "scenarios"
        d.mkdir()
        for k, (name, budget) in enumerate(budgets.items()):
            extra = f"budget: {budget}\n" if budget else ""
            (d / f"0{k}-{name}.md").write_text(f"---\nstarts from: baseline\nin full run: no\n{extra}---\n## Requests\n1. /spec 001\n")
        return d

    def test_history_gives_each_steps_tokens(self):
        with tempfile.TemporaryDirectory() as d:
            lines = [json.loads(x) for x in session(TICK).splitlines()]
            lines.append({"type": "assistant", "timestamp": "2026-12-19T10:05:00Z", "cwd": CLONE,
                          "message": {"id": "m1", "content": [], "usage": {"input_tokens": 500, "cache_creation_input_tokens": 1500,
                                                                           "cache_read_input_tokens": 250000, "output_tokens": 4200}}})
            a = Path(d) / "a.jsonl"
            a.write_text("".join(json.dumps(x) + "\n" for x in lines))
            sessions = Path(d) / "sessions.tsv"
            sessions.write_text(f"4-build\t{a}\n")
            history = Path(d) / "history.tsv"
            subprocess.run([sys.executable, str(SCRIPT), "--incidents", str(sessions), "--history", str(history)],
                           capture_output=True, text=True, check=True)
            rows = history.read_text().splitlines()
            row = dict(zip(rows[0].split("\t"), rows[1].split("\t")))
            self.assertEqual(row["step tokens (output/input/cache reads)"], "4-build:4.2k/2k/250k")

    def test_budgets_sum_each_scenario_and_count_in_the_history(self):
        with tempfile.TemporaryDirectory() as d:
            a = self.write(d, "a.jsonl", TICK, TICK)            # 10:00:00 to 10:01:02, 1.0m
            b = self.write(d, "b.jsonl", TICK, FAILED, TICK)    # 10:00:00 to 10:02:02, 2.0m
            sessions = Path(d) / "sessions.tsv"
            sessions.write_text(f"new.1-idea\t{a}\nnew.2-spec\t{b}\nwording.1-spec\t{a}\nretro.1-retro\t{a}\n")
            budgets = self.scenarios(d, new="2.5", wording="1.5", retro=None, skipped="1")
            history = Path(d) / "history.tsv"
            out = subprocess.run([sys.executable, str(SCRIPT), "--incidents", str(sessions), "--budgets", str(budgets),
                                  "--history", str(history), "--checks", "10/10"],
                                 capture_output=True, text=True, check=True).stdout
            self.assertIn("MISS time budget: new (3.1m of 2.5m)", out)
            self.assertIn("ok   time budget: wording (1.0m of 1.5m)", out)
            self.assertNotIn("budget: retro", out)    # no budget set
            self.assertNotIn("budget: skipped", out)  # didn't run
            rows = history.read_text().splitlines()
            row = dict(zip(rows[0].split("\t"), rows[1].split("\t")))
            # the run's checks plus this report's: no blocked call (ok), two budgets (one MISS)
            self.assertEqual(row["checks"], "12/13")

def text(t):
    return {"type": "assistant", "timestamp": "2026-12-19T10:00:05Z", "cwd": CLONE,
            "message": {"content": [{"type": "text", "text": t}]}}


def size_session(*items):
    """A session log from texts (str) and --size runs ("SIZE x" results)."""
    lines, n = [{"type": "user", "timestamp": "2026-12-19T10:00:00Z", "cwd": CLONE,
                 "message": {"content": "<command-name>/spec</command-name><command-args>001</command-args>"}}], 0
    for it in items:
        if it.startswith("SIZE "):
            n += 1
            lines.append({"type": "assistant", "timestamp": "2026-12-19T10:00:06Z", "cwd": CLONE, "message": {"content": [
                {"type": "tool_use", "id": f"s{n}", "name": "Bash",
                 "input": {"command": "python3 .claude/skills/spec/scripts/check_specs.py --size"}}]}})
            lines.append({"type": "user", "timestamp": "2026-12-19T10:00:07Z", "cwd": CLONE, "message": {"content": [
                {"type": "tool_result", "tool_use_id": f"s{n}", "content": it + "\n  one criterion changed"}]}})
        else:
            lines.append(text(it))
    return "\n".join(json.dumps(line) for line in lines) + "\n"


class Sizes(unittest.TestCase):
    def test_one_size_line_for_all_tests(self):
        import e2e_timing
        import selection
        from package import trace
        self.assertIs(selection.SIZE_LINE, trace.SIZE)
        self.assertFalse(hasattr(e2e_timing, "SIZE_LINE"))

    def sizes(self, *sessions):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for i, items in enumerate(sessions):
                p = Path(d) / f"{i}.jsonl"
                p.write_text(size_session(*items))
                paths.append(str(p))
            return subprocess.run([sys.executable, str(SCRIPT), "--sizes", *paths],
                                  capture_output=True, text=True, check=True).stdout.split()

    def test_stated_measured_and_no_switch(self):
        self.assertEqual(self.sizes(["Reading.\n\nSize: small — AC4 only.", "SIZE small", "Done. **Size: small.**"]),
                         ["small", "small", "-"])

    def test_a_larger_measure_and_the_switch(self):
        self.assertEqual(self.sizes(["Size: small — AC4.", "SIZE full", "Size: full (was small) — a decision changed."]),
                         ["small", "full", "full"])

    def test_nothing_stated_or_measured(self):
        self.assertEqual(self.sizes(["No size here."]), ["-", "-", "-"])

    def test_across_sessions_first_stated_and_last_measured(self):
        self.assertEqual(self.sizes(["Size: full — new capability"], ["Size: full — x", "SIZE wording", "SIZE full"]),
                         ["full", "full", "-"])


if __name__ == "__main__":
    unittest.main()
