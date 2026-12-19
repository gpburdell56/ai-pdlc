"""Tests for .apm/skills/build/scripts/issue.py: ticking checklist boxes in a
GitHub issue body.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import os
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / ".apm/skills/build/scripts/issue.py"
sys.path.insert(0, str(SCRIPT.parent))
import issue  # noqa: E402

BODY = textwrap.dedent("""\
    ## Tasks
    - [ ] (AC1) A Title gives a File name
    - [ ] (AC2) Accents are kept as plain letters
    - [x] (AC3) Already done

    ## Definition of done
    - [ ] Every task above is ticked
    - [ ] Each acceptance criterion above has a passing test
    """)


class Tick(unittest.TestCase):
    def test_ticks_the_box_whose_text_starts_with_the_prefix(self):
        body, ticked = issue.tick(BODY, ["(AC2)"])
        self.assertIn("- [x] (AC2) Accents are kept as plain letters", body)
        self.assertIn("- [ ] (AC1) A Title gives a File name", body)
        self.assertEqual(ticked, ["(AC2) Accents are kept as plain letters"])

    def test_ticks_several_and_keeps_the_rest_of_the_body(self):
        body, _ = issue.tick(BODY, ["(AC1)", "Every task"])
        self.assertEqual(body.count("- [x]"), 3)
        self.assertTrue(body.startswith("## Tasks\n") and body.endswith("passing test\n"))

    def test_a_box_already_ticked_is_left_as_it_is(self):
        body, ticked = issue.tick(BODY, ["(AC3)"])
        self.assertEqual(body, BODY)
        self.assertEqual(ticked, [])

    def test_no_match_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "no box starts with"):
            issue.tick(BODY, ["(AC9)"])

    def test_a_prefix_that_matches_two_open_boxes_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "2 open boxes start with"):
            issue.tick(BODY, ["(AC"])


class Command(unittest.TestCase):
    """Runs the script with a fake gh that serves BODY and records the edit."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        d = Path(self.dir.name)
        (d / "body.md").write_text(BODY)
        gh = d / "gh"
        gh.write_text(textwrap.dedent(f"""\
            #!/bin/sh
            echo "$@" >> "{d}/calls"
            case "$1 $2" in
              "issue view") cat "{d}/body.md" ;;
              "issue edit") while [ $# -gt 0 ]; do
                  [ "$1" = --body-file ] && cp "$2" "{d}/body.md"; shift; done ;;
            esac
            """))
        gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
        self.env = dict(os.environ, PATH=f"{d}:{os.environ['PATH']}")
        self.d = d

    def tearDown(self):
        self.dir.cleanup()

    def run_script(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=self.env)

    def test_tick_edits_the_issue_on_github(self):
        r = self.run_script("tick", "47", "(AC1)", "--repo", "owner/name")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("- [x] (AC1)", (self.d / "body.md").read_text())
        self.assertIn("issue view 47 --repo owner/name", (self.d / "calls").read_text())
        self.assertIn("ticked: (AC1) A Title gives a File name", r.stdout)

    def test_a_bad_prefix_changes_nothing(self):
        r = self.run_script("tick", "47", "(AC1)", "(AC9)")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no box starts with", r.stderr)
        self.assertEqual((self.d / "body.md").read_text(), BODY)
        self.assertNotIn("issue edit", (self.d / "calls").read_text())


if __name__ == "__main__":
    unittest.main()
