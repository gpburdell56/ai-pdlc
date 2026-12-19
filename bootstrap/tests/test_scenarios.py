"""Tests for tests/scenarios.py: reading and checking the e2e scenario files.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scenarios  # noqa: E402

SCRIPT = HERE / "scenarios.py"


def scenario(starts="baseline", full="yes", extra="", requests=("/bootstrap",), why=True, look=True):
    body = "---\nstarts from: %s   # a comment\nin full run: %s\n%s---\n# Title\n\n" % (starts, full, extra)
    if why:
        body += "## Why\nBecause.\n\n"
    body += "## Requests\n" + "".join(f"{i}. {r}\n" for i, r in enumerate(requests, 1)) + "\n"
    if look:
        body += "## What to look for\n- Something?\n"
    return body


E2E_SH = "check_issue_filed() { :; }\ncheck_no_new_issue() { :; }\n"
E2E_MD = "| `issue-filed` | why | how |\n| `no-new-issue` | why | how |\n"


class Scenarios(unittest.TestCase):
    def folder(self, files):
        d = tempfile.mkdtemp()
        for name, text in files.items():
            Path(d, name).write_text(text)
        return Path(d)

    def chain(self):
        return self.folder({
            "00-bootstrap.md": scenario(),
            "01-new.md": scenario("bootstrap", extra="size: full\nbudget: 8\nchecks: issue-filed\n",
                                  requests=("/idea a slug", "/spec 001", "/build 001 — all tasks")),
            "02-wording.md": scenario("new", extra="size: wording\nbudget: 1\nchecks: no-new-issue\n",
                                      requests=("/spec 001 reword",)),
            "03-shared.md": scenario("new", requests=("/idea a file name",)),
            "04-retro.md": scenario("shared", requests=("/retro 002",)),
            "09-stacked.md": scenario("new", full="no", requests=("/spec 001 a",)),
        })

    def test_reads_fields_and_requests(self):
        s = scenarios.load(self.chain())["new"]
        self.assertEqual(s["starts from"], "bootstrap")
        self.assertEqual(s["budget"], "8")
        self.assertEqual(s["checks"], ["issue-filed"])
        self.assertEqual(s["requests"], ["/idea a slug", "/spec 001", "/build 001 — all tasks"])
        self.assertEqual(scenarios.steps(s), ["1-idea", "2-spec", "3-build"])

    def test_full_run_is_in_file_order(self):
        # In one clone a scenario runs on the state the one before it leaves, which
        # includes the state it starts from.
        self.assertEqual(scenarios.order(self.chain()), ["bootstrap", "new", "wording", "shared", "retro"])

    def test_chosen_scenarios_each_start_from_one_before_them(self):
        d = self.chain()
        self.assertEqual(scenarios.order(d, ["new", "wording"]), ["new", "wording"])
        self.assertEqual(scenarios.order(d, ["new", "wording", "shared"]), ["new", "wording", "shared"])
        self.assertEqual(scenarios.order(d, ["stacked"]), ["stacked"])
        with self.assertRaisesRegex(ValueError, "wording starts from new, which isn't before it"):
            scenarios.order(d, ["bootstrap", "wording"])
        with self.assertRaisesRegex(ValueError, "no scenario named nope"):
            scenarios.order(d, ["nope"])

    def test_lanes_fork_where_a_scenario_starts_from_one_that_another_continues(self):
        self.assertEqual(scenarios.lanes(self.chain()),
                         [("baseline", ["bootstrap", "new", "wording"]), ("new", ["shared", "retro"])])
        self.assertEqual(scenarios.lanes(self.chain(), ["new", "wording"]), [("bootstrap", ["new", "wording"])])

    def test_a_valid_folder_has_no_problems(self):
        self.assertEqual(scenarios.problems(self.chain(), E2E_SH, E2E_MD), [])

    def test_finds_problems(self):
        d = self.folder({
            "00-a.md": scenario(why=False),
            "01-b.md": scenario("a", extra="size: huge\nbudget: soon\nchecks: issue-filed, made-up\n", look=False),
            "02-c.md": scenario("a", requests=()),
            "03-d.md": scenario("nowhere", full="maybe"),
            "04-e.md": scenario("f"),
            "05-f.md": scenario("a"),
        })
        found = "\n".join(scenarios.problems(d, E2E_SH, E2E_MD + ""))
        for expected in ["a: no ## Why", "b: no ## What to look for", "b: size huge", "b: budget soon",
                         "b: no check named made-up", "c: no requests", "e: starts from f, which isn't before it in the full run",
                         "d: starts from nowhere", "d: in full run maybe"]:
            self.assertIn(expected, found)

    def test_every_check_needs_a_row_in_e2e_md(self):
        problems = scenarios.problems(self.chain(), E2E_SH, "| `issue-filed` | why | how |\n")
        self.assertEqual(problems, ["e2e.md has no row for check no-new-issue"])

    def test_cli(self):
        d = self.chain()
        run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), "--dir", str(d), *a],
                                        capture_output=True, text=True)
        self.assertEqual(run("order").stdout.split(), ["bootstrap", "new", "wording", "shared", "retro"])
        self.assertEqual(run("lanes").stdout.splitlines(), ["baseline\tbootstrap,new,wording", "new\tshared,retro"])
        self.assertEqual(run("get", "wording", "size").stdout.strip(), "wording")
        self.assertEqual(run("get", "bootstrap", "size").stdout.strip(), "")
        self.assertEqual(run("get", "new", "checks").stdout.split(), ["issue-filed"])
        self.assertEqual(run("steps", "new").stdout.splitlines(),
                         ["1-idea\t/idea a slug", "2-spec\t/spec 001", "3-build\t/build 001 — all tasks"])
        bad = run("order", "bootstrap", "wording")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("wording starts from new", bad.stderr)


if __name__ == "__main__":
    unittest.main()
