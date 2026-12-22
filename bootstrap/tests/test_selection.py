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

| Case | Starts from | Request | Expected | Routes to | Why |
|---|---|---|---|---|---|
| wording-plain | small | /spec 001 make the Summary plainer. | wording | 001 | Only a sentence. |
| unsure | small | /spec 001 make slugs better. | full | | Too vague; when unsure, it is full. |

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
        self.assertEqual((cases[0]["routes to"], cases[1]["routes to"]), ("001", ""))

    def test_finds_the_route_at_the_start_of_the_size_lines_reason(self):
        self.assertEqual(selection.route_of("Size: small — 002-file-names: only AC4 changes."), "002-file-names")
        self.assertEqual(selection.route_of("Size: wording — component ascii-folding: a sentence"),
                         "component ascii-folding")
        self.assertEqual(selection.route_of("**Size: full** — new 003-word-count: a new capability"),
                         "new 003-word-count")
        self.assertEqual(selection.route_of("Size: full (was small) — 001-slugs: D2 changes too"), "001-slugs")
        # A component by its title, as a run wrote it, not its file name.
        self.assertEqual(selection.route_of("Size: full — component Title chunker: adds G3"),
                         "component Title chunker")
        self.assertIsNone(selection.route_of("Size: small — only AC4 changes; no decision does."))
        self.assertIsNone(selection.route_of(None))

    def test_a_route_matches_by_its_start(self):
        self.assertTrue(selection.routed("001-slugs", "001"))
        self.assertTrue(selection.routed("component ascii-folding", "component"))
        self.assertTrue(selection.routed("new 003-word-count", "new"))
        self.assertFalse(selection.routed("001-slugs", "002"))
        self.assertFalse(selection.routed(None, "001"))
        self.assertTrue(selection.routed(None, ""))  # no route expected: not checked

    def test_finds_the_size_line(self):
        found = selection.size_line(text_event("Read the spec.\n\nSize: small — only AC4 changes.\n\nNext"))
        self.assertEqual(found, ("small", "Size: small — only AC4 changes."))
        self.assertEqual(selection.size_line(text_event("**Size: full** — new capability"))[0], "full")
        self.assertIsNone(selection.size_line(text_event("The size check agrees.")))
        self.assertIsNone(selection.size_line(json.dumps({"type": "user", "message": {"content": "Size: small"}})))
        self.assertIsNone(selection.size_line("not json"))

    def test_stops_the_session_at_the_size_line(self):
        with tempfile.TemporaryDirectory() as d:
            claude = fake_claude(d, [json.dumps({"type": "system"}),
                                     text_event("Size: wording — 001-slugs: one sentence.")])
            start = time.time()
            r = selection.run_case([claude], d, timeout=20)
            self.assertLess(time.time() - start, 10)  # stopped, not left to hang
            self.assertEqual(r["stated"], "wording")
            self.assertEqual(r["line"], "Size: wording — 001-slugs: one sentence.")
            self.assertEqual(r["route"], "001-slugs")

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
        cmd = selection.command("x")
        note = cmd[cmd.index("--append-system-prompt") + 1]
        self.assertIn("can only read", note)

    def test_the_request_is_the_prompt_alone(self):
        # The note goes in the system prompt: in the prompt it would be /spec's $ARGUMENTS,
        # and a request of /spec alone would read as new work.
        self.assertEqual(selection.command("/spec")[2], "/spec")

    def test_the_note_asks_for_questions_on_a_question_line(self):
        cmd = selection.command("x")
        self.assertIn("Question:", cmd[cmd.index("--append-system-prompt") + 1])

    def test_records_a_question_asked_before_the_size_line(self):
        with tempfile.TemporaryDirectory() as d:
            claude = fake_claude(d, [text_event("Two could.\n\nQuestion: 001 or 002? I chose 001."),
                                     text_event("Size: small — 001-slugs: one criterion.")])
            self.assertTrue(selection.run_case([claude], d, timeout=20)["asked"])
            claude = fake_claude(d, [text_event("Size: small — 001-slugs: one criterion.")])
            self.assertFalse(selection.run_case([claude], d, timeout=20)["asked"])

    def test_a_question_after_the_size_line_is_not_asking_which(self):
        # A run wrote the size line and then its interview's questions in one message.
        with tempfile.TemporaryDirectory() as d:
            claude = fake_claude(d, [text_event("Size: small — 001-slugs: AC3.\n\nQuestion: which message?")])
            self.assertFalse(selection.run_case([claude], d, timeout=20)["asked"])
            claude = fake_claude(d, [text_event("Question: 001 or 002? I chose 001.\n\nSize: small — 001-slugs: AC3.")])
            self.assertTrue(selection.run_case([claude], d, timeout=20)["asked"])

    def test_an_ask_tool_call_counts_as_a_question(self):
        ask = json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "AskUserQuestion", "input": {"questions": []}}]}})
        with tempfile.TemporaryDirectory() as d:
            claude = fake_claude(d, [ask, text_event("Size: small — 001-slugs: one criterion.")])
            self.assertTrue(selection.run_case([claude], d, timeout=20)["asked"])

    def test_a_bold_label_is_a_size_line(self):
        # small-tweak-two-criteria, 5 runs: "routed to nothing" from a later "- Size: full, as stated above.";
        # a bold label (`**Size:** full — 001-slugs:`) did not read as one.
        found = selection.size_line(text_event("**Size:** full — 001-slugs: two criteria are added."))
        self.assertEqual(found[0], "full")
        self.assertEqual(selection.route_of(found[1]), "001-slugs")
        self.assertEqual(selection.size_line(text_event("- **Size:** small (was wording) — 001-slugs: x"))[0], "small")

    def test_keeps_what_the_session_said_before_the_stop(self):
        with tempfile.TemporaryDirectory() as d:
            claude = fake_claude(d, [text_event("Reading the spec."), text_event("Size: small — 001-slugs: one.")])
            r = selection.run_case([claude], d, timeout=20)
        self.assertEqual(r["said"], "Reading the spec.\n\nSize: small — 001-slugs: one.")

    def test_a_case_that_routes_to_ask_passes_only_if_it_asked(self):
        r = {"expected": "full", "stated": "full", "routes to": "ask", "route": "001-slugs"}
        self.assertTrue(selection.passed({**r, "asked": True}))
        self.assertFalse(selection.passed({**r, "asked": False}))

    def test_an_empty_expected_size_checks_only_the_route(self):
        r = {"expected": "", "routes to": "001", "route": "001-slugs", "asked": False}
        self.assertTrue(selection.passed({**r, "stated": "small"}))
        self.assertTrue(selection.passed({**r, "stated": "full"}))
        self.assertFalse(selection.passed({**r, "stated": None}))
        self.assertFalse(selection.passed({**r, "stated": "small", "route": "new 003-x"}))

    def test_report(self):
        results = [
            {"case": "a", "expected": "small", "routes to": "001", "route": "001-slugs", "stated": "small",
             "line": "Size: small — x", "seconds": 12.0},
            {"case": "b", "expected": "full", "routes to": "", "route": None, "stated": "small",
             "line": "Size: small — y", "seconds": 20.0},
            {"case": "c", "expected": "full", "routes to": "", "route": None, "stated": None, "last text": "hmm",
             "seconds": 240.0},
            {"case": "d", "expected": "small", "routes to": "002", "route": "001-slugs", "stated": "small",
             "line": "Size: small — z", "seconds": 15.0},
        ]
        out = selection.report(results)
        self.assertIn("ok   a: small, 001-slugs (12s): Size: small — x", out)
        self.assertIn("MISS b: expected full, stated small (20s): Size: small — y", out)
        self.assertIn("MISS c: expected full, no size line in 240s; last said: hmm", out)
        self.assertIn("MISS d: expected route 002, routed to 001-slugs (15s): Size: small — z", out)
        self.assertIn("1/4 cases sized and routed as expected", out)
        asked = selection.report([{**results[0], "asked": True}])
        self.assertIn("ok   a: small, 001-slugs, asked (12s)", asked)  # a question before sizing shows

    def test_expected_any_checks_only_the_question(self):
        # Told to answer its own questions, a session may go on to size a change it chose itself.
        r = {"expected": "any", "routes to": "ask", "route": None, "line": None}
        self.assertTrue(selection.passed({**r, "stated": None, "asked": True}))
        self.assertTrue(selection.passed({**r, "stated": "full", "asked": True}))
        self.assertFalse(selection.passed({**r, "stated": "full", "asked": False}))

    def test_report_on_a_case_of_any_size(self):
        out = selection.report([
            {"case": "f", "expected": "any", "routes to": "ask", "route": None, "asked": True,
             "stated": None, "line": None, "last text": "What change?", "seconds": 30.0},
            {"case": "g", "expected": "any", "routes to": "ask", "route": None, "asked": False,
             "stated": "full", "line": "Size: full — new 002-x: y", "seconds": 8.0}])
        self.assertIn("ok   f: asked, no size line (30s)", out)
        self.assertIn("MISS g: expected a question before the size line, asked none (8s)", out)

    def test_report_says_when_a_case_did_not_ask(self):
        out = selection.report([{"case": "e", "expected": "full", "routes to": "ask", "route": "001-slugs",
                                 "asked": False, "stated": "full", "line": "Size: full — 001-slugs: w",
                                 "seconds": 9.0}])
        self.assertIn("MISS e: expected a question before the size line, asked none (9s): Size: full", out)


if __name__ == "__main__":
    unittest.main()
