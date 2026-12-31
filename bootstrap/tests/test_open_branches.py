"""Tests for .apm/skills/sync/scripts/open_branches.py: the unmerged spec branches, and
which of them no longer merge into the default branch as they are.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / ".apm/skills/sync/scripts/open_branches.py"
SPEC = "# Capability 001: Slugs\n\nSummary: x.\n\none\n\ntwo\n\nthree\n\nfour\n\nfive\n\nsix\n"


class OpenBranches(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        origin = Path(self.tmp.name) / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(origin), str(self.root)], check=True, capture_output=True)
        self.git("checkout", "-qB", "main")
        self.when = 1700000000
        self.commit("base", {"specs/001-slugs/spec.md": SPEC, "specs/glossary.md": "a\n\nb\n\nc\n", "code.py": "x = 1\n"})
        self.git("push", "-q", "-u", "origin", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        when = f"{getattr(self, 'when', 1700000000)} +0000"
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@t", "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, env=env)

    def commit(self, message, files):
        for path, text in files.items():
            p = self.root / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        self.when += 60
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def branch(self, name, files, start="main"):
        self.git("checkout", "-qb", name, start)
        self.commit(name, files)
        self.git("push", "-q", "origin", name)
        self.git("checkout", "-q", "main")

    def main(self, files):
        self.commit("main moves", files)
        self.git("push", "-q", "origin", "main")

    def run_script(self):
        r = subprocess.run([sys.executable, "-I", str(SCRIPT)], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_no_open_branch(self):
        self.assertEqual(self.run_script(), "No open branches.\nNEXT nothing to sync\n")

    def test_a_branch_with_all_of_main_merges_as_it_is(self):
        self.branch("spec/001-a", {"code.py": "x = 2\n"})
        self.assertEqual(self.run_script(), "spec/001-a: built, merges as it is\nNEXT nothing to sync\n")

    def test_a_branch_main_moved_past_is_to_be_read_though_no_file_shows_a_clash(self):
        # Two changes can clash through entirely different files.
        self.branch("spec/001-a", {"code.py": "x = 2\n"})
        self.main({"other.py": "y = 1\n"})
        self.assertEqual(self.run_script(), "spec/001-a: built, no sign of a clash, read both changes\n"
                                            "READ spec/001-a\nNEXT nothing to sync\n")

    def test_the_branches_to_read_are_listed_oldest_first_without_planned_ones_or_the_next(self):
        self.branch("spec/002-z", {"z.py": "z\n"})
        self.branch("change/a", {"a.py": "a\n"})
        self.branch("spec/003-p", {"p.py": "p\n", "specs/plans/003-p.md": "- [ ] t\n"})
        self.branch("spec/004-c", {"code.py": "x = 4\n"})
        self.main({"code.py": "x = 3\n"})
        out = self.run_script()
        self.assertIn("spec/003-p: planned, no sign of a clash\n", out)
        self.assertTrue(out.endswith("READ spec/002-z, change/a\nNEXT /sync spec/004-c\n"), out)

    def test_a_conflict_names_its_files(self):
        self.branch("spec/001-a", {"code.py": "x = 2\n"})
        self.main({"code.py": "x = 3\n"})
        out = self.run_script()
        self.assertIn("spec/001-a: built, needs a sync\n  - conflicts in code.py\n", out)
        self.assertTrue(out.endswith("NEXT /sync spec/001-a\n"), out)

    def test_a_taken_number_needs_a_sync_though_git_sees_no_conflict(self):
        self.branch("spec/002-hashtags", {"specs/002-hashtags/spec.md": "h\n"})
        self.main({"specs/002-file-names/spec.md": "f\n"})
        self.assertIn("  - number 002 is taken by 002-file-names\n", self.run_script())

    def test_one_spec_changed_on_both_sides_needs_a_sync_though_git_sees_no_conflict(self):
        self.branch("spec/001-a", {"specs/001-slugs/spec.md": SPEC.replace("one", "ONE")})
        self.main({"specs/001-slugs/spec.md": SPEC.replace("six", "SIX")})
        out = self.run_script()
        self.assertIn("  - both sides changed specs/001-slugs/spec.md\n", out)
        self.assertNotIn("conflicts in", out)

    def test_a_component_added_on_each_side_needs_a_sync(self):
        # Both may cover one rule (e2e 719af47: Name Builder and Title splitter).
        self.branch("spec/002-b", {"specs/components/title-splitter.md": "s\n"})
        self.main({"specs/components/name-builder.md": "n\n"})
        self.assertIn("  - each side adds a component: title-splitter here, name-builder there\n", self.run_script())

    def test_a_component_changed_there_that_a_spec_changed_here_uses(self):
        self.main({"specs/components/cache.md": "50\n", "specs/002-b/spec.md": "uses components/cache.md\n"})
        self.branch("spec/002-b", {"specs/002-b/spec.md": "uses components/cache.md, more\n"})
        self.main({"specs/components/cache.md": "60\n"})
        self.assertIn("  - specs/002-b/spec.md uses the component cache, which changed there\n", self.run_script())

    def test_a_component_changed_here_that_a_spec_changed_there_uses(self):
        self.main({"specs/components/cache.md": "50\n"})
        self.branch("spec/001-a", {"specs/components/cache.md": "60\n"})
        self.main({"specs/002-b/spec.md": "uses components/cache.md\n"})
        self.assertIn("  - specs/002-b/spec.md, changed there, uses the component cache, which changed here\n",
                      self.run_script())

    def test_one_code_file_changed_on_both_sides_needs_a_sync_though_git_sees_no_conflict(self):
        lines = [f"x{i} = {i}\n" for i in range(12)]
        self.main({"code.py": "".join(lines)})
        self.branch("spec/001-a", {"code.py": "".join(["x0 = 9\n", *lines[1:]])})
        self.main({"code.py": "".join([*lines[:-1], "x11 = 9\n"])})
        out = self.run_script()
        self.assertIn("needs a sync\n  - both sides changed code.py\n", out)
        self.assertNotIn("conflicts in", out)

    def test_a_file_in_conflict_is_named_once(self):
        self.branch("spec/001-a", {"code.py": "x = 2\n"})
        self.main({"code.py": "x = 3\n"})
        self.assertNotIn("both sides changed", self.run_script())

    def test_glossary_entries_added_on_both_sides_are_no_reason_alone(self):
        self.branch("spec/001-a", {"specs/glossary.md": "a\na2\n\nb\n\nc\n"})
        self.main({"specs/glossary.md": "a\n\nb\n\nc\nc2\n"})
        self.assertIn("spec/001-a: built, no sign of a clash", self.run_script())

    def test_a_planned_branch_is_listed_but_is_not_next(self):
        self.branch("spec/001-a", {"code.py": "x = 2\n", "specs/plans/001-a.md": "- [ ] t\n"})
        self.main({"code.py": "x = 3\n"})
        out = self.run_script()
        self.assertIn("spec/001-a: planned, needs a sync\n", out)
        self.assertTrue(out.endswith("NEXT nothing to sync\n"), out)

    def test_the_oldest_built_branch_is_next(self):
        self.branch("spec/002-z", {"code.py": "x = 2\n"})
        self.branch("spec/001-a", {"code.py": "x = 4\n"})
        self.main({"code.py": "x = 3\n"})
        self.assertTrue(self.run_script().endswith("NEXT /sync spec/002-z\n"))

    def test_a_synced_branch_needs_nothing_more(self):
        self.branch("spec/001-a", {"specs/001-slugs/spec.md": SPEC.replace("one", "ONE")})
        self.main({"specs/001-slugs/spec.md": SPEC.replace("six", "SIX")})
        self.git("checkout", "-q", "spec/001-a")
        self.git("merge", "-q", "--no-edit", "origin/main")
        self.git("push", "-q", "origin", "spec/001-a")
        self.assertIn("spec/001-a: built, merges as it is", self.run_script())

    def test_a_replaced_branch_is_the_users_to_delete_and_never_next(self):
        self.branch("spec/002-old", {"code.py": "x = 2\n"})
        self.branch("spec/004-later", {"code.py": "x = 4\n"})
        self.main({"code.py": "x = 3\n"})
        self.git("checkout", "-qb", "spec/003-new", "main")
        self.commit("Spec 003: again\n\nReplaces spec/002-old, which /sync could not merge", {"new.py": "y\n"})
        self.git("push", "-q", "origin", "spec/003-new")
        self.git("checkout", "-q", "main")
        out = self.run_script()
        self.assertIn("spec/002-old: replaced by spec/003-new, delete it once that is merged\n", out)
        self.assertTrue(out.endswith("NEXT /sync spec/004-later\n"), out)
        self.git("merge", "-q", "--no-ff", "--no-edit", "spec/003-new")
        self.git("push", "-q", "origin", "main")
        self.assertIn("spec/002-old: replaced by a change on origin/main, delete it\n", self.run_script())

    def test_a_one_step_changes_branch_is_listed_and_can_be_next_or_replaced(self):
        self.branch("change/late-fees", {"specs/002-fees/spec.md": "f\n"})
        self.main({"specs/002-currencies/spec.md": "c\n"})
        out = self.run_script()
        self.assertIn("change/late-fees: built, needs a sync\n  - number 002 is taken by 002-currencies\n", out)
        self.assertTrue(out.endswith("NEXT /sync change/late-fees\n"), out)
        self.branch("change/fees-again", {"new.py": "y\n"})
        self.git("checkout", "-q", "change/fees-again")
        self.commit("Charge late fees\n\nReplaces change/late-fees", {"new.py": "z\n"})
        self.git("push", "-q", "origin", "change/fees-again")
        self.assertIn("change/late-fees: replaced by change/fees-again, delete it once that is merged\n", self.run_script())

    def test_other_branches_and_merged_ones_are_left_out(self):
        self.branch("pdlc/bootstrap", {"code.py": "x = 2\n"})
        self.git("push", "-q", "origin", "main:spec/001-merged")
        self.assertIn("No open branches.", self.run_script())


class WithoutARemoteDefault(OpenBranches):
    """Projects that work locally: no remote, or one nothing was fetched from."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.root)], check=True)
        self.when = 1700000000
        self.commit("base", {"specs/001-slugs/spec.md": SPEC, "specs/glossary.md": "a\n\nb\n\nc\n", "code.py": "x = 1\n"})

    def git(self, *args):
        """As with a remote, where a push has nowhere to go and origin/main is main."""
        if args[0] == "push":
            local = [a for a in args if ":" in a]
            if local:
                super().git("branch", local[0].split(":")[1], local[0].split(":")[0])
            return
        super().git(*("main" if a == "origin/main" else a for a in args))

    def run_script(self):
        # The same cases as with a remote; only the default branch's name differs.
        return super().run_script().replace("a change on main,", "a change on origin/main,")

    def test_a_remote_nothing_was_pushed_to(self):
        super().git("remote", "add", "origin", str(self.root / "none.git"))
        self.branch("spec/001-a", {"code.py": "x = 2\n"})
        self.assertIn("spec/001-a: built, merges as it is", self.run_script())

    def test_a_master_branch(self):
        super().git("branch", "-m", "main", "master")
        self.assertIn("No open branches.", self.run_script())

    def test_origin_with_branches_but_no_known_default_is_an_error_not_the_local_branches(self):
        super().git("update-ref", "refs/remotes/origin/develop", "HEAD")
        r = subprocess.run([sys.executable, "-I", str(SCRIPT)], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("git remote set-head origin --auto", r.stderr)

    def test_no_default_branch_here_either(self):
        super().git("branch", "-m", "main", "trunk")
        r = subprocess.run([sys.executable, "-I", str(SCRIPT)], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("no main or master", r.stderr)


if __name__ == "__main__":
    unittest.main()
