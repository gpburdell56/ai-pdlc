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


E2E_PY = "def check_issue_filed(r, s):\n    pass\n\n\ndef check_no_new_issue(r, s):\n    pass\n"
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
            "01-new.md": scenario("bootstrap", extra="checks: issue-filed\n",
                                  requests=("/spec a slug", "/build 001 — all tasks")),
            "02-wording.md": scenario("new", extra="checks: no-new-issue\n",
                                      requests=("/spec 001 reword",)),
            "03-shared.md": scenario("new", requests=("/spec a file name",)),
            "04-retro.md": scenario("shared", requests=("/retro 002",)),
            "09-stacked.md": scenario("new", full="no", requests=("/spec 001 a",)),
        })

    def test_a_github_scenario_runs_only_on_github(self):
        folder = self.chain()
        Path(folder, "05-issue.md").write_text(scenario("new", extra="remote: github\n", requests=("/spec #{issue 1}",))
                                               + "\n## Issues\n1. **001-slugs: a gap** (finding) Seen.\n")
        self.assertNotIn("issue", scenarios.order(folder))
        self.assertIn("issue", scenarios.order(folder, remote="github"))
        with self.assertRaisesRegex(ValueError, "issue runs only with --github"):
            scenarios.order(folder, ["bootstrap", "new", "issue"])
        self.assertEqual(scenarios.problems(folder, E2E_PY, E2E_MD), [])

    def test_a_scenarios_issues(self):
        folder = self.chain()
        text = scenario("new", extra="remote: github\n", requests=("/spec #{issue 1}", "/spec #{issue 2}"))
        text += ("\n## Issues\n1. **001-slugs: a gap** (finding) What was seen.\n"
                 "2. **Say how long the Title was** What a user asked for.\n")
        Path(folder, "05-issue.md").write_text(text)
        s = scenarios.load(folder)["issue"]
        self.assertEqual(s["issues"], [
            {"title": "001-slugs: a gap", "label": "finding", "body": "What was seen."},
            {"title": "Say how long the Title was", "label": None, "body": "What a user asked for."}])
        self.assertEqual(scenarios.request(s["requests"][1], {"issue 1": "7", "issue 2": "8"}), "/spec #8")

    def test_issues_outside_a_github_scenario_are_a_problem(self):
        folder = self.chain()
        Path(folder, "05-issue.md").write_text(scenario("new", requests=("/spec #{issue 1}",)))
        self.assertIn("issue: names {issue 1}, but it isn't a GitHub scenario with that issue",
                      scenarios.problems(folder, E2E_PY, E2E_MD))

    def test_reads_fields_and_requests(self):
        s = scenarios.load(self.chain())["new"]
        self.assertEqual(s["starts from"], "bootstrap")
        self.assertEqual(s["checks"], ["issue-filed"])
        self.assertEqual(s["requests"], ["/spec a slug", "/build 001 — all tasks"])
        self.assertEqual(scenarios.steps(s), ["1-spec", "2-build"])

    def test_held_merges_name_the_steps_after_which_the_user_does_not_merge(self):
        d = self.folder({"00-a.md": scenario(), "01-b.md": scenario(
            "a", full="no", extra="held merges: 2\n", requests=("/spec 001 x", "/build 001", "/spec 001 y"))})
        s = scenarios.load(d)["b"]
        self.assertEqual(s["held merges"], [2])
        self.assertEqual([scenarios.held(s, n) for n in scenarios.steps(s)], [False, True, False])
        self.assertFalse(scenarios.held(scenarios.load(d)["a"], "1-bootstrap"))  # none held by default
        self.assertEqual(scenarios.problems(d, E2E_PY, E2E_MD), [])

    def test_a_held_merge_must_name_a_step(self):
        d = self.folder({"00-a.md": scenario(extra="held merges: 3, x\n")})
        found = "\n".join(scenarios.problems(d, E2E_PY, E2E_MD))
        self.assertIn("a: held merges 3, x: each must be a step number", found)

    def test_a_request_in_plain_words_is_a_change_step(self):
        d = self.folder({"00-a.md": scenario(requests=("/bootstrap", "cap Slugs at 60", "Merge main into {unmerged}"))})
        self.assertEqual(scenarios.steps(scenarios.load(d)["a"]), ["1-bootstrap", "2-change", "3-change"])

    def test_changes_nothing_names_the_steps_that_must_leave_the_project_as_it_was(self):
        d = self.folder({"00-a.md": scenario(extra="changes nothing: 2\n", requests=("cap Slugs", "undo the cap"))})
        self.assertEqual(scenarios.load(d)["a"]["changes nothing"], [2])
        self.assertEqual(scenarios.problems(d, E2E_PY, E2E_MD), [])
        d = self.folder({"00-a.md": scenario(extra="changes nothing: 3\n")})
        self.assertEqual(scenarios.problems(d, E2E_PY, E2E_MD), ["a: changes nothing 3: each must be a step number"])

    def test_empties_names_what_the_script_empties_before_the_first_step(self):
        d = self.folder({"00-a.md": scenario(), "01-b.md": scenario("a", full="no", extra="empties: glossary\n"),
                         "02-c.md": scenario("a", full="no", extra="empties: constitution\n")})
        self.assertEqual(scenarios.load(d)["b"]["empties"], "glossary")
        self.assertEqual(scenarios.problems(d, E2E_PY, E2E_MD), ["c: empties constitution, not glossary"])

    def test_side_by_side_steps_run_as_one_group(self):
        d = self.folder({"00-a.md": scenario(), "01-b.md": scenario(
            "a", full="no", extra="side by side: 1+2, 3+4\n",
            requests=("/spec x", "/spec y", "/build {branch 1}", "/build {branch 2}", "/build {unmerged}: conflicts"))})
        s = scenarios.load(d)["b"]
        self.assertEqual(scenarios.groups(s), [["1-spec", "2-spec"], ["3-build", "4-build"], ["5-build"]])
        self.assertEqual(scenarios.groups(scenarios.load(d)["a"]), [["1-bootstrap"]])
        self.assertEqual(scenarios.problems(d, E2E_PY, E2E_MD), [])

    def test_no_remote_goes_without_side_by_side(self):
        d = self.folder({"00-a.md": scenario(extra="no remote: yes\nside by side: 1+2\n", requests=("/spec x",) * 2)})
        self.assertEqual(scenarios.problems(d, E2E_PY, E2E_MD),
                         ["a: no remote goes with neither side by side nor remote: each needs one"])

    def test_side_by_side_steps_must_follow_each_other(self):
        for raw in ("1+3", "1", "2+3, 3+4", "3+9", "a+b", "2+1"):
            with self.subTest(raw=raw):
                d = self.folder({"00-a.md": scenario(extra=f"side by side: {raw}\n", requests=("/spec x",) * 4)})
                self.assertEqual(scenarios.problems(d, E2E_PY, E2E_MD),
                                 [f"a: side by side {raw}: each must be steps that follow each other, such as 1+2"])

    def test_a_request_names_the_branch_of_an_earlier_step(self):
        values = {"branch 1": "spec/002-x", "branch 2": None, "unmerged": ""}
        self.assertEqual(scenarios.request("/build {branch 1}", values), "/build spec/002-x")
        self.assertIsNone(scenarios.request("/build {branch 2}", values))  # that step made no branch
        self.assertIsNone(scenarios.request("/build {unmerged}: conflicts", values))  # everything merged
        d = self.folder({"00-a.md": scenario(extra="side by side: 1+2\n",
                                             requests=("/spec x", "/build {branch 1}", "/build {branch 3}"))})
        self.assertEqual(scenarios.problems(d, E2E_PY, E2E_MD),
                         ["a: step 2 names {branch 1}, which isn't done before it",
                          "a: step 3 names {branch 3}, which isn't done before it"])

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
        self.assertEqual(scenarios.problems(self.chain(), E2E_PY, E2E_MD), [])

    def test_finds_problems(self):
        d = self.folder({
            "00-a.md": scenario(why=False),
            "01-b.md": scenario("a", extra="empties: specs\nchecks: issue-filed, made-up\n", look=False),
            "02-c.md": scenario("a", requests=()),
            "03-d.md": scenario("nowhere", full="maybe"),
            "04-e.md": scenario("f"),
            "05-f.md": scenario("a"),
        })
        found = "\n".join(scenarios.problems(d, E2E_PY, E2E_MD + ""))
        for expected in ["a: no ## Why", "b: no ## What to look for", "b: empties specs",
                         "b: no check named made-up", "c: no requests", "e: starts from f, which isn't before it in the full run",
                         "d: starts from nowhere", "d: in full run maybe"]:
            self.assertIn(expected, found)

    def test_every_check_needs_a_row_in_e2e_md(self):
        problems = scenarios.problems(self.chain(), E2E_PY, "| `issue-filed` | why | how |\n")
        self.assertEqual(problems, ["e2e.md has no row for check no-new-issue"])

    def test_cli(self):
        d = self.chain()
        run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), "--dir", str(d), *a],
                                        capture_output=True, text=True)
        self.assertEqual(run("order").stdout.split(), ["bootstrap", "new", "wording", "shared", "retro"])
        self.assertEqual(run("lanes").stdout.splitlines(), ["baseline\tbootstrap,new,wording", "new\tshared,retro"])
        self.assertEqual(run("get", "wording", "starts from").stdout.strip(), "new")
        self.assertEqual(run("get", "bootstrap", "empties").stdout.strip(), "")
        self.assertEqual(run("get", "new", "checks").stdout.split(), ["issue-filed"])
        self.assertEqual(run("steps", "new").stdout.splitlines(),
                         ["1-spec\t/spec a slug", "2-build\t/build 001 — all tasks"])
        bad = run("order", "bootstrap", "wording")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("wording starts from new", bad.stderr)


if __name__ == "__main__":
    unittest.main()
