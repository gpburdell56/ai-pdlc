"""Tests for tests/trace_coverage.py: every evaluation rule names its evidence, and
every event has a producer and a use.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trace_coverage as tc  # noqa: E402

EVENTS = """# Events

## Events

| Event | Source | Fields | Written by |
|---|---|---|---|
| `size.stated` | line: `Size: ` | size, why | /idea, /spec |
| `test.red` | line: `Red: (` | criterion, test | /build |
| `review` | log: the reviewer's report | agent, verdict | /spec, /build |
| `blocked` | log: a refused tool call | tool | any |

## Required events

| Path | Skill | Events, in order |
|---|---|---|
| small | /spec | `size.stated` → `review` |
| any | /build | per task: `test.red`; then `review` |
"""

E2E = """## Checks

| Check | What must hold | Why | Evidence |
|---|---|---|---|
| `size` | x | y | `size.stated` |
| `tests-pass` | x | y | harness: the test run |
| `no-block` | x | y | `blocked` |

## Reading a run

- Would each test fail without its behaviour? (evidence: `test.red`)
"""

SKILLS = {"spec": "Write the size line first.", "idea": "Write `Size: full — new capability`.",
          "build": "Write `Red: (AC1) test fails: why` before the code."}
RULES = "The size line, `Size: <wording|small|full> — <why>`."


class Coverage(unittest.TestCase):
    def run_it(self, events=EVENTS, consumers=None, skills=None, extractor='"review": ..., "blocked": ...'):
        return tc.coverage(events, consumers if consumers is not None else {"e2e.md": E2E},
                           skills or SKILLS, RULES, extractor)

    def test_reads_events(self):
        ev = tc.events(EVENTS)
        self.assertEqual(ev["size.stated"], {"source": "line", "line": "Size: ", "writers": ["idea", "spec"]})
        self.assertEqual(ev["blocked"]["writers"], ["any"])
        self.assertEqual(tc.required(EVENTS), {"size.stated", "review", "test.red"})

    def test_all_covered(self):
        self.assertEqual(self.run_it(), ([], []))

    def test_a_check_without_evidence_is_an_error(self):
        e2e = E2E.replace("| `size` | x | y | `size.stated` |", "| `size` | x | y | |")
        errors, _ = self.run_it(consumers={"e2e.md": e2e})
        self.assertIn("e2e.md: check `size` names no evidence", errors)

    def test_an_unknown_event_is_an_error(self):
        e2e = E2E.replace("(evidence: `test.red`)", "(evidence: `test.reed`)")
        errors, _ = self.run_it(consumers={"e2e.md": e2e})
        self.assertIn("e2e.md: unknown event `test.reed`", errors)
        events = EVENTS.replace("`size.stated` → `review`", "`size.stated` → `reveiw`")
        errors, _ = self.run_it(events=events)
        self.assertIn("events.md: Required events names unknown event `reveiw`", errors)

    def test_artifact_and_harness_evidence_may_quote_names(self):
        e2e = E2E.replace("harness: the test run", "harness: `git status`; artifact: `specs/`; `blocked`")
        self.assertEqual(self.run_it(consumers={"e2e.md": e2e}), ([], []))
        e2e = E2E.replace("harness: the test run", "artifact: `specs/`; `blockd`")
        errors, _ = self.run_it(consumers={"e2e.md": e2e})
        self.assertEqual(errors, ["e2e.md: unknown event `blockd`"])

    def test_a_line_no_skill_tells_the_model_to_write_is_a_gap(self):
        skills = dict(SKILLS, build="Write a failing test first.")
        _, gaps = self.run_it(skills=skills)
        self.assertIn("`test.red`: no writer's instructions contain `Red: (`", gaps)

    def test_a_shared_rule_counts_as_the_writers_instructions(self):
        skills = dict(SKILLS, idea="", spec="")
        _, gaps = self.run_it(skills=skills)
        self.assertEqual(gaps, [])  # "Size: " is in the pdlc rule

    def test_a_log_event_the_extractor_doesnt_handle_is_a_gap(self):
        _, gaps = self.run_it(extractor='"review": ...')
        self.assertIn("`blocked`: the extractor doesn't produce it", gaps)
        _, gaps = self.run_it(extractor=None)
        self.assertIn("`review`: the extractor doesn't produce it (no extractor yet)", gaps)

    def test_an_event_no_rule_uses_is_a_gap(self):
        _, gaps = self.run_it(consumers={"e2e.md": E2E.replace("| `no-block` | x | y | `blocked` |\n", "")})
        self.assertIn("`blocked`: no evaluation rule uses it", gaps)


if __name__ == "__main__":
    unittest.main()
