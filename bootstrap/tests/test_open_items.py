"""Tests for .apm/skills/spec/scripts/open_items.py: the findings and proposals
still open, read from the Retro commits' Decisions lines and the Closes lines in git.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / ".apm/skills/spec/scripts/open_items.py"


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True,
                   env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@t", "HOME": str(root), "PATH": "/usr/bin:/bin:/usr/local/bin"})


def retro(nnn, *decisions):
    return f"Retro {nnn}: a change\n\nOutcome: done.\n\nDecisions:\n" + "".join(d + "\n" for d in decisions)


class OpenItems(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q", "-b", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, message):
        git(self.root, "commit", "-q", "--allow-empty", "-m", message)

    def run_script(self, *args):
        r = subprocess.run([sys.executable, "-I", str(SCRIPT), *args], cwd=self.root,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_a_filed_item_is_open_until_a_commit_closes_it(self):
        self.commit(retro("001", "Filed: #3 001-slugs: the cap is off by one",
                          "Filed: #4 001-slugs: proposal to log the length"))
        self.commit("Build 001: fix\n\nCloses #3\nPlan: removed specs/plans/001-x.md")
        out = self.run_script("001-slugs")
        self.assertIn("#4 001-slugs: proposal to log the length", out)
        self.assertNotIn("#3", out)

    def test_a_sync_commits_decisions_count_like_a_retros(self):
        self.commit(retro("002", "Open: 002-hashtags: digits only"))
        self.commit("Sync 003: merge main into spec/002-hashtags\n\nCloses 002-hashtags: digits only\n\n"
                    "Decisions:\nOpen: 003-hashtags: digits only")
        self.assertIn("Open: 003-hashtags: digits only (Sync 003, ", self.run_script("003-hashtags"))
        self.assertIn("none", self.run_script("002-hashtags"))

    def test_open_items_are_listed_until_closed(self):
        self.commit(retro("001", "Open: 001-slugs: the cap is off by one", "Open: 001-slugs: log the length"))
        self.commit("Build 001: fix\n\nCloses 001-slugs: the cap is off by one")
        out = self.run_script("001-slugs")
        self.assertIn("Open: 001-slugs: log the length", out)
        self.assertNotIn("off by one", out)

    def test_sent_and_seen_again_lines_are_the_package_repos_not_this_projects(self):
        self.commit(retro("001", "Sent: gpburdell56/ai-pdlc#7 package: break scripts",
                          "Seen again: gpburdell56/ai-pdlc#3", "Open: 001-slugs: a slug can be empty"))
        out = self.run_script("001-slugs", "--package")
        self.assertNotIn("ai-pdlc", out)
        self.assertIn("a slug can be empty", out)

    def test_old_not_filed_and_dismissed_lines_are_not_listed(self):
        self.commit(retro("001", "Not filed: 001-slugs: log the length", "Dismissed: 001-slugs: rename — no"))
        out = self.run_script("001-slugs")
        self.assertNotIn("log the length", out)
        self.assertNotIn("rename", out)
        self.assertNotIn("Dismissed", out)

    def test_items_belong_to_their_title_prefix_or_their_retro(self):
        self.commit(retro("001", "Filed: #5 component cache: stale entries", "Filed: #6 package: shorter Process line",
                          "Open: a slug can be empty"))
        self.commit(retro("002", "Open: an export can time out"))
        out = self.run_script("001-slugs")
        self.assertIn("a slug can be empty", out)
        self.assertNotIn("export", out)
        self.assertNotIn("#5", out)
        self.assertNotIn("#6", out)
        self.assertIn("#5", self.run_script("component cache"))
        with_package = self.run_script("001-slugs", "--package")
        self.assertIn("#6 package: shorter Process line", with_package)

    def test_a_leading_kind_is_read_as_the_retros_wrote_it(self):
        # As retros wrote them in e2e run 6c34051: a list item, a kind, then the title or the kind's scope.
        self.commit(retro("001", "- Open: finding — package: session_stats.py miscounts blocked commands",
                          "- Open: proposal (package): `.claude/skills/spec/SKILL.md` step 5, add a Size measured line",
                          "- Open: proposal (constitution): `specs/constitution.md`, add a principle",
                          "- Open: finding — 001-slugs: a slug can be empty"))
        out = self.run_script("002-file-names", "--package")
        self.assertIn("session_stats.py miscounts", out)
        self.assertIn("Size measured line", out)
        self.assertNotIn("add a principle", out)
        self.assertNotIn("a slug can be empty", out)
        own = self.run_script("001-slugs")
        self.assertIn("add a principle", own)
        self.assertIn("a slug can be empty", own)
        self.assertNotIn("Size measured line", own)

    def test_reads_only_decisions_lines_of_retro_commits(self):
        self.commit("Spec 001: x\n\nOpen: not a decision\nFiled: #9 001-slugs: not a retro")
        self.commit(retro("001"))
        out = self.run_script("001-slugs")
        self.assertNotIn("not a decision", out)
        self.assertNotIn("#9", out)
        self.assertIn("none", out)

    def test_names_the_retro_each_item_comes_from(self):
        self.commit(retro("001", "Open: a slug can be empty"))
        out = self.run_script("001-slugs")
        self.assertRegex(out, r"Open: a slug can be empty \(Retro 001, [0-9a-f]{7}\)")


if __name__ == "__main__":
    unittest.main()
