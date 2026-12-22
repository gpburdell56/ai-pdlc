"""Tests for .apm/skills/bootstrap/scripts/permissions.py: the permission rules
/bootstrap adds to .claude/settings.json.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / ".apm/skills/bootstrap/scripts/permissions.py"
sys.path.insert(0, str(SCRIPT.parent))
import permissions  # noqa: E402


class Rules(unittest.TestCase):
    def test_always_allows_the_branch_flow_and_the_package_scripts(self):
        allow, _ = permissions.rules(github=False, commands=[])
        for rule in ("Bash(git commit:*)", "Bash(git push:*)", "Bash(git rm:*)", "Bash(git ls-tree:*)",
                     "Bash(git merge:*)",  # /sync merges the default branch into a spec branch
                     "Bash(git merge-tree:*)",  # tries a merge without touching any file
                     "Bash(python3 .claude/skills/sync/scripts/open_branches.py:*)",
                     "Bash(python3 .claude/skills/spec/scripts/check_specs.py:*)"):
            self.assertIn(rule, allow)
        self.assertFalse(any("issue.py" in r for r in allow))
        self.assertFalse(any(r.startswith("Bash(gh ") for r in allow))

    def test_allows_grep_for_a_session_with_no_grep_tool(self):
        # e2e run 2530e2f: that Claude Code build has no Grep tool and says to use grep.
        allow, _ = permissions.rules(github=False, commands=[])
        self.assertIn("Bash(grep:*)", allow)
        self.assertFalse(any(r.startswith(("Bash(find", "Bash(sed", "Bash(cat")) for r in allow))

    def test_github_adds_the_pull_request_commands_and_reading_an_issue(self):
        allow, deny = permissions.rules(github=True, commands=[])
        for rule in ("Bash(gh issue view:*)", "Bash(gh pr create:*)"):
            self.assertIn(rule, allow)
        # The skills write nothing in an issue tracker, and list no issues: only /spec #N reads one.
        self.assertEqual([r for r in allow if "gh issue" in r or "gh label" in r or "gh search" in r],
                         ["Bash(gh issue view:*)"])
        self.assertIn("Bash(gh pr merge:*)", deny)
        self.assertIn("Bash(gh issue delete:*)", deny)

    def test_never_allows_merging(self):
        allow, _ = permissions.rules(github=True, commands=[])
        self.assertFalse(any("merge:" in r and "gh pr" in r for r in allow))

    def test_no_draft_commands(self):
        # /build opens the one pull request once the work is built; nothing marks one ready.
        allow, _ = permissions.rules(github=True, commands=[])
        self.assertNotIn("Bash(gh pr ready:*)", allow)
        self.assertNotIn("Bash(gh pr edit:*)", allow)

    def test_denies_force_pushes_and_nothing_the_skills_need(self):
        # No skill rewrites a pushed branch, so force pushes are denied, with or without gh.
        for github in (False, True):
            _, deny = permissions.rules(github=github, commands=[])
            denied = lambda c: any(c.startswith(r[len("Bash("):-len(":*)")]) for r in deny)
            for command in ("git push --force", "git push --force-with-lease", "git push -f origin x"):
                self.assertTrue(denied(command), command)
            for command in ("git push -u origin spec/001-x", "git push", "gh pr create"):
                self.assertFalse(denied(command), command)

    def test_project_commands_are_allowed(self):
        allow, _ = permissions.rules(github=False, commands=["python3 -m unittest", " npm test "])
        self.assertIn("Bash(python3 -m unittest:*)", allow)
        self.assertIn("Bash(npm test:*)", allow)


class Merge(unittest.TestCase):
    def test_adds_only_what_is_missing_and_keeps_everything_else(self):
        settings = {"model": "x", "permissions": {"allow": ["Bash(git commit:*)", "Read"], "ask": ["Bash(rm:*)"]}}
        new, added = permissions.merge(settings, ["Bash(git commit:*)", "Bash(git push:*)"], ["Bash(gh pr merge:*)"])
        self.assertEqual(new["model"], "x")
        self.assertEqual(new["permissions"]["ask"], ["Bash(rm:*)"])
        self.assertEqual(new["permissions"]["allow"], ["Bash(git commit:*)", "Read", "Bash(git push:*)"])
        self.assertEqual(new["permissions"]["deny"], ["Bash(gh pr merge:*)"])
        self.assertEqual(added, {"allow": ["Bash(git push:*)"], "deny": ["Bash(gh pr merge:*)"]})

    def test_a_rule_the_user_denied_is_not_allowed(self):
        settings = {"permissions": {"deny": ["Bash(git push:*)"]}}
        new, added = permissions.merge(settings, ["Bash(git push:*)"], [])
        self.assertNotIn("Bash(git push:*)", new["permissions"].get("allow", []))
        self.assertEqual(added["allow"], [])


class Command(unittest.TestCase):
    def run_script(self, repo, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=repo, capture_output=True, text=True)

    def test_without_write_it_only_shows_the_rules(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.run_script(d, "--github", "--command", "python3 -m unittest")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("+ allow Bash(gh pr create:*)", r.stdout)
            self.assertIn("+ deny  Bash(gh pr merge:*)", r.stdout)
            self.assertFalse((Path(d) / ".claude/settings.json").exists())

    def test_write_creates_the_settings_file(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.run_script(d, "--command", "python3 -m unittest", "--write")
            self.assertEqual(r.returncode, 0, r.stderr)
            s = json.loads((Path(d) / ".claude/settings.json").read_text())
            self.assertIn("Bash(python3 -m unittest:*)", s["permissions"]["allow"])

    def test_write_twice_adds_nothing_the_second_time(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_script(d, "--github", "--write")
            before = (Path(d) / ".claude/settings.json").read_text()
            r = self.run_script(d, "--github", "--write")
            self.assertIn("nothing to add", r.stdout)
            self.assertEqual((Path(d) / ".claude/settings.json").read_text(), before)

    def test_a_settings_file_that_isnt_json_is_left_alone(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".claude/settings.json"
            p.parent.mkdir()
            p.write_text("{ not json")
            r = self.run_script(d, "--write")
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("isn't valid JSON", r.stderr)
            self.assertEqual(p.read_text(), "{ not json")


if __name__ == "__main__":
    unittest.main()
