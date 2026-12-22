"""e2e.py's parts that need no Claude: its arguments, playing the user without pull
requests, and the checks that read a scenario's records from git."""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e2e  # noqa: E402

PLAN = """# Plan: add a title

## Tasks
- [x] (AC1) reject empty titles
  - Red: test_ac1_rejects_empty — no ValueError raised
"""


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class Parse(unittest.TestCase):
    def parse(self, *argv, **env):
        old = dict(os.environ)
        os.environ.update(env)
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                return e2e.parse(list(argv))
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_local_by_default_in_two_lanes(self):
        a = self.parse()
        self.assertEqual((a.remote, a.jobs), ("local", 2))

    def test_github_runs_one_lane(self):
        a = self.parse("--github", "--reset")
        self.assertEqual((a.remote, a.jobs, a.reset), ("github", 1, True))

    def test_refuses_what_a_run_cannot_do(self):
        for argv, env in ((["--reset"], {}), (["--github", "--jobs", "2"], {}), ([], {"E2E_REMOTE": "gitlab"}),
                          ([], {"E2E_REPO": "someone/production"})):
            with self.subTest(argv=argv, env=env), self.assertRaises(SystemExit):
                self.parse(*argv, **env)


class Records(unittest.TestCase):
    """A clone with a bare origin, one scenario's /spec and /build commits on a branch."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.origin, self.clone = self.tmp / "origin.git", self.tmp / "clone"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.origin))
        git(self.tmp, "clone", "-q", str(self.origin), str(self.clone))
        c = self.clone
        git(c, "config", "user.email", "t@example.com")
        git(c, "config", "user.name", "t")
        (c / "README.md").write_text("sample\n")
        git(c, "add", "-A")
        git(c, "commit", "-qm", "baseline")
        git(c, "push", "-q", "origin", "HEAD:main")
        self.old = os.getcwd()
        os.chdir(c)
        self.run_ = object.__new__(e2e.Run)
        self.run_.work, self.run_.remote, self.run_.log = self.tmp, "local", self.tmp / "e2e.log"
        self.run_.sessions = self.tmp / "sessions.tsv"
        self.run_.sessions.write_text("")
        self.run_.snapshot("s")

    def tearDown(self):
        os.chdir(self.old)

    def spec(self, branch="spec/001-title", measured="Measured: SIZE small — AC1 changes\n"):
        git(self.clone, "checkout", "-q", "-b", branch)
        Path("specs/plans").mkdir(parents=True)
        Path("specs/plans/001-title.md").write_text(PLAN)
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-qm", "Spec: title\n\nPlan: specs/plans/001-title.md\nSize: small — one rule\n"
                                         + measured + "Spec review: 0 blockers")
        git(self.clone, "push", "-q", "-u", "origin", "HEAD")

    def build(self, paste=True):
        out = subprocess.run([sys.executable, str(e2e.CHECK_SPECS), "--test-first", "specs/plans/001-title.md"],
                             capture_output=True, text=True).stdout.strip()
        Path("specs/plans/001-title.md").unlink()
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-qm", "Build: title\n\nPlan: removed specs/plans/001-title.md\n"
                                         "Review: 0 blockers\nProcess: 1 tasks\n" + (out if paste else ""))
        git(self.clone, "push", "-q", "origin", "HEAD")

    def test_a_branch_with_its_plan_waits_for_build(self):
        self.spec()
        self.run_.merge_local()
        self.assertEqual(self.run_.unmerged(), ["spec/001-title"])
        self.assertFalse(e2e.check_all_merged(self.run_, "s"))

    def test_a_built_change_is_merged_and_its_records_pass(self):
        self.spec()
        self.build()
        self.run_.merge_local()
        self.assertEqual(self.run_.unmerged(), [])
        for check in (e2e.check_all_merged, e2e.check_plan_committed, e2e.check_plan_removed,
                      e2e.check_build_record, e2e.check_process_counts, e2e.check_one_plan):
            with self.subTest(check=check.__name__):
                self.assertTrue(check(self.run_, "s"))
        self.assertFalse(e2e.check_no_plan(self.run_, "s"))

    def test_a_plan_amended_on_its_own_branch_is_one_change(self):
        self.spec()
        self.assertFalse(e2e.check_plan_amended(self.run_, "s"))  # nothing merged yet
        Path("specs/plans/001-title.md").write_text(PLAN + "\n- [ ] (AC2) The amended task\n")
        git(self.clone, "commit", "-qam", "Spec 001: title, amended\n\nPlan: specs/plans/001-title.md\n"
                                          "Size: small — one rule\nSpec review: 1 rounds, ready")
        git(self.clone, "push", "-q", "origin", "HEAD")
        self.build()
        self.run_.merge_local()
        self.assertTrue(e2e.check_plan_amended(self.run_, "s"))

    def test_a_plan_never_amended_is_not(self):
        self.spec()
        self.build()
        self.run_.merge_local()
        self.assertFalse(e2e.check_plan_amended(self.run_, "s"))

    def retro(self, message, file=None):
        if file:
            Path(file).write_text("x\n")
            git(self.clone, "add", "-A")
        git(self.clone, "commit", "-q", "--allow-empty", "-m", message)
        git(self.clone, "push", "-q", "origin", "HEAD")

    def test_a_retro_is_a_commit_with_no_files_and_its_decisions(self):
        self.spec()
        self.build()
        self.retro("Retro 001: title\n\nOutcome: done\n\nDecisions:\nNot filed: slugify(None) raises TypeError")
        self.run_.merge_local()
        self.assertTrue(e2e.check_retro_committed(self.run_, "s"))

    def test_a_retro_file_or_no_retro_is_not(self):
        self.spec()
        self.build()
        self.run_.merge_local()
        self.assertFalse(e2e.check_retro_committed(self.run_, "s"))  # no retro
        git(self.clone, "checkout", "-q", "spec/001-title")
        self.retro("Retro 001: title\n\nDecisions:\nNot filed: x", file="retro.md")
        self.run_.merge_local()
        self.assertFalse(e2e.check_retro_committed(self.run_, "s"))  # a retro with a file

    def change(self, retro, size="small", spec="none", build="none", findings="none"):
        """A merged change whose records say this, and its retro."""
        git(self.clone, "checkout", "-q", "-b", "spec/001-title")
        for message in (
                f"Spec 001: title\n\nSize: small — one rule\nMeasured: SIZE {size} — AC1 changes\n"
                f"Spec review: 1 round, ready (BLOCKERs: {spec}; suggestions left open: none)\n"
                "Findings:\n- none\nPlan: specs/plans/001-title.md",
                f"Build 001: title\n\nReview: 1 round, ready (BLOCKERs: {build}; suggestions left open: name it)\n"
                f"Process: 1 tasks (0 added)\nFindings:\n- {findings}\nPlan: removed specs/plans/001-title.md"):
            git(self.clone, "commit", "-q", "--allow-empty", "-m", message)
        self.retro(retro)
        self.run_.trace = self.tmp / "trace.jsonl"
        self.run_.trace.write_text("")
        self.run_.merge_local()

    def sized(self, stated, measured, expected="small"):
        """check_size and check_size_measured on a /spec commit that says this."""
        self.tearDown()
        self.setUp()
        git(self.clone, "commit", "-q", "--allow-empty", "-m",
            f"Spec 001: title\n\nSize: {stated} — one rule\n" + (f"Measured: SIZE {measured} — x" if measured else ""))
        with unittest.mock.patch.object(e2e.scenarios, "load", lambda: {"s": {"size": expected}}):
            return e2e.check_size(self.run_, "s"), e2e.check_size_measured(self.run_, "s")

    def test_the_size_is_read_from_the_spec_commit_not_the_chat(self):
        self.assertEqual(self.sized("small", "small"), (True, True))
        self.assertEqual(self.sized("full", "full"), (False, True))   # not the scenario's size
        self.assertEqual(self.sized("small", "full"), (True, False))  # it grew, and the record doesn't say so
        self.assertEqual(self.sized("full", "small", "full"), (True, True))  # stated larger: a longer process, no harm
        self.assertEqual(self.sized("small", None), (True, False))

    def test_a_scenario_with_no_spec_commit_has_no_size(self):
        with unittest.mock.patch.object(e2e.scenarios, "load", lambda: {"s": {"size": "small"}}):
            self.assertFalse(e2e.check_size(self.run_, "s"))
            self.assertFalse(e2e.check_size_measured(self.run_, "s"))

    SHORT = "Retro 001: title\n\nShort retro: small, no BLOCKERs, no findings, no blocked commands.\n\nDecisions: none"
    FULL = "Retro 001: title\n\nOutcome: done\n\nDecisions:\n- none"

    def test_a_clean_small_change_gets_a_short_retro(self):
        self.change(self.SHORT)
        self.assertTrue(e2e.check_retro_length(self.run_, "s"))
        self.assertTrue(e2e.check_retro_committed(self.run_, "s"))

    def test_a_full_retro_of_a_clean_small_change_is_a_miss_unless_a_command_was_blocked(self):
        self.change(self.FULL)
        self.assertFalse(e2e.check_retro_length(self.run_, "s"))
        session = "11111111-2222-3333-4444-555555555555"
        self.run_.sessions.write_text(f"s.2-build\t{self.tmp / (session + '.jsonl')}\n")
        self.run_.trace.write_text('{"session": "%s", "event": "blocked", "tool": "Bash", "command": "python3 -c"}\n' % session)
        self.assertTrue(e2e.check_retro_length(self.run_, "s"))

    def test_a_short_retro_must_be_earned(self):
        for kw in ({"size": "full"}, {"spec": "glossary: x, fixed in round 1"}, {"build": "proof: x, fixed in round 1"},
                   {"findings": "slugify(None) raises TypeError"}):
            with self.subTest(**kw):
                self.tearDown()
                self.setUp()
                self.change(self.SHORT, **kw)
                self.assertFalse(e2e.check_retro_length(self.run_, "s"))

    def trouble(self, line, decisions="- none", blocked=None):
        """check_package_trouble on a full retro with this line, in a run with this blocked call."""
        self.tearDown()
        self.setUp()
        self.change(f"Retro 001: title\n\n{line}\n\nOutcome: done\n\nDecisions:\n{decisions}", size="full")
        session = "11111111-2222-3333-4444-555555555555"
        self.run_.sessions.write_text(f"s.2-build\t{self.tmp / (session + '.jsonl')}\n")
        if blocked is not None:
            self.run_.trace.write_text('{"session": "%s", "event": "blocked", "tool": "Bash", "command": "x"%s}\n'
                                       % (session, blocked))
        return e2e.check_package_trouble(self.run_, "s")

    def test_a_full_retro_covers_the_package_only_when_it_caused_trouble(self):
        self.assertTrue(self.trouble("Package trouble: none"))
        self.assertTrue(self.trouble("Package trouble: none", "Open: 001-slugs: a gap in AC2"))
        self.assertTrue(self.trouble("Package trouble: python3 -c was refused", "Open: package: allow it", blocked=""))
        self.assertFalse(self.trouble("Package trouble: none", "Open: package: a faster review"))
        self.assertFalse(self.trouble("Package trouble: none", "Sent: a/b#3 a faster review"))
        self.assertFalse(self.trouble("Outcome: no such line"))

    def test_package_trouble_may_be_a_list(self):
        self.assertTrue(self.trouble("Package trouble:\n- a script on the fly\n- the plan contradicts /build",
                                     "Open: package: allow it", blocked=""))
        self.assertFalse(self.trouble("Package trouble:\n- none", "Open: package: a faster review"))
        self.assertFalse(self.trouble("Package trouble:\n\nOutcome: it did"))

    def test_a_refused_command_in_build_is_package_trouble(self):
        self.assertFalse(self.trouble("Package trouble: none", blocked=""))
        # /build doesn't see what a reviewer agent was refused.
        self.assertTrue(self.trouble("Package trouble: none", blocked=', "agent": "spec-reviewer"'))

    def test_a_refused_command_counts_only_against_its_own_changes_retro(self):
        session = "11111111-2222-3333-4444-555555555555"
        for branch, right in (("spec/002-other", True), ("spec/001-mine-too", True), ("spec/001-mine", False)):
            with self.subTest(branch=branch):
                self.trouble("Branch: spec/001-mine \u00b7 Pull request: none\n\nPackage trouble: none", blocked="")
                with self.run_.trace.open("a") as f:
                    f.write('{"session": "%s", "event": "skill.run", "arguments": "%s \u2014 run"}\n' % (session, branch))
                self.assertEqual(e2e.check_package_trouble(self.run_, "s"), right)

    def test_a_short_retro_needs_no_package_trouble_line(self):
        self.change(self.SHORT)
        self.assertTrue(e2e.check_package_trouble(self.run_, "s"))

    def test_no_retro_has_no_right_length(self):
        self.spec()
        self.run_.trace = self.tmp / "trace.jsonl"
        self.run_.trace.write_text("")
        self.build()
        self.run_.merge_local()
        self.assertFalse(e2e.check_retro_length(self.run_, "s"))

    def test_only_a_short_retro_goes_without_the_retro_reviewer(self):
        for retro, needed in ((self.SHORT, False), (self.FULL, True)):
            with self.subTest(needed=needed):
                self.tearDown()
                self.setUp()
                self.change(retro)
                session = "11111111-2222-3333-4444-555555555555"
                self.run_.sessions.write_text(f"s.2-build\t{self.tmp / (session + '.jsonl')}\n")
                self.run_.trace.write_text("".join(
                    '{"session": "%s", "event": "review", "agent": "%s"}\n' % (session, a)
                    for a in ("spec-reviewer", "acceptance-reviewer")))
                self.assertEqual(e2e.check_reviewers_ran(self.run_, "s"), not needed)

    def test_a_record_must_paste_the_test_first_lines(self):
        self.spec()
        self.build(paste=False)
        self.run_.merge_local()
        self.assertTrue(e2e.check_build_record(self.run_, "s"))
        self.assertFalse(e2e.check_process_counts(self.run_, "s"))

    def test_the_test_first_total_counts_the_tests_the_change_added_or_changed(self):
        # Issue #88: the record said "6 of 12" for 9 tests added.
        self.spec()
        Path("tests").mkdir()
        Path("tests/test_title.py").write_text("def test_ac1_rejects_empty():\n    assert True\n")
        self.build()
        self.run_.merge_local()
        self.assertTrue(e2e.check_tests_counted(self.run_, "s"))

    def test_tests_that_call_a_changed_helper_count_as_changed(self):
        # e2e run ebb92b7: a change to assert_rejected changed the 4 tests that call it.
        Path("tests").mkdir()
        Path("tests/test_title.py").write_text(
            "def check(t):\n    assert t\n\ndef test_ac1_rejects_empty():\n    check(1)\n\n"
            "def test_other():\n    assert True\n")
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-qm", "tests")
        git(self.clone, "push", "-q", "origin", "HEAD")
        self.run_.snapshot("s")
        self.spec()
        Path("tests/test_title.py").write_text(
            "def check(t):\n    assert t, 'no title'\n\ndef test_ac1_rejects_empty():\n    check(1)\n\n"
            "def test_other():\n    assert True\n")
        self.build()
        self.run_.merge_local()
        self.assertTrue(e2e.check_tests_counted(self.run_, "s"))

    def test_a_test_renamed_with_its_body_unchanged_is_not_counted(self):
        # e2e run b7b7ed2: shared-component renamed two test_ac4_* tests to test_ac3_*, bodies
        # unchanged ("refactor only, no Red line"); the check counted 27 for the record's 25.
        Path("tests").mkdir()
        Path("tests/test_title.py").write_text("def test_ac4_cuts_long_run():\n    assert len('x') == 1\n")
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-qm", "tests")
        git(self.clone, "push", "-q", "origin", "HEAD")
        self.run_.snapshot("s")
        self.spec()
        Path("tests/test_title.py").write_text("def test_ac3_cuts_long_run():\n    assert len('x') == 1\n\n"
                                               "def test_ac1_rejects_empty():\n    assert True\n")
        self.build()
        self.run_.merge_local()
        self.assertTrue(e2e.check_tests_counted(self.run_, "s"))

    def test_a_test_first_total_that_misses_a_test_added_is_a_miss(self):
        self.spec()
        Path("tests").mkdir()
        Path("tests/test_title.py").write_text("def test_ac1_rejects_empty():\n    assert True\n\n"
                                               "def test_ac1_rejects_blank():\n    assert True\n")
        self.build()
        self.run_.merge_local()
        self.assertFalse(e2e.check_tests_counted(self.run_, "s"))

    def test_a_failed_git_write_in_the_scenarios_sessions_is_a_miss(self):
        # Issue #94: every /build's git rm of its plan failed first.
        session = "11111111-2222-3333-4444-555555555555"
        self.run_.trace = self.tmp / "trace.jsonl"
        self.run_.sessions.write_text(f"s.2-build\t{self.tmp / (session + '.jsonl')}\n")
        self.run_.trace.write_text('{"session": "%s", "event": "command.failed", "command": "git show"}\n' % session)
        self.assertTrue(e2e.check_git_writes_clean(self.run_, "s"))  # reading a missing path is fine
        with open(self.run_.trace, "a") as f:
            f.write('{"session": "%s", "event": "command.failed", "command": "git add", "exit": 1}\n' % session)
        self.assertFalse(e2e.check_git_writes_clean(self.run_, "s"))

    def test_a_spec_record_without_its_measured_size_is_a_miss(self):
        # ai-pdlc #4: the record gives the size check_specs.py --size measured.
        self.spec(measured="")
        self.build()
        self.run_.merge_local()
        self.assertFalse(e2e.check_plan_committed(self.run_, "s"))

    def test_a_spec_that_waits_stops_before_its_size_line(self):
        # The branch check comes first: /spec that must wait for a merge sizes nothing.
        from test_logs import Log
        first = Log(sid="a").command("spec", "001 x").say("Size: small — 001-slugs: AC3").write(self.tmp)
        waited = Log(sid="b").command("spec", "001 y").say("spec/001-x is built but not merged: merge it first.")
        self.run_.sessions.write_text(f"s.1-spec\t{first}\ns.2-build\t\ns.3-spec\t{waited.write(self.tmp)}\n")
        self.assertTrue(e2e.check_waited_unsized(self.run_, "s"))
        sized = Log(sid="c").command("spec", "001 y").say("Size: small — 001-slugs: AC5").write(self.tmp)
        self.run_.sessions.write_text(f"s.1-spec\t{first}\ns.3-spec\t{sized}\n")
        self.assertFalse(e2e.check_waited_unsized(self.run_, "s"))

    def test_nothing_merged_means_no_plan_and_no_record(self):
        self.assertTrue(e2e.check_no_plan(self.run_, "s"))
        self.assertFalse(e2e.check_plan_committed(self.run_, "s"))
        self.assertFalse(e2e.check_build_record(self.run_, "s"))

    def test_main_moved_and_leftovers_are_per_scenario(self):
        (self.tmp / "main-moved").write_text("other.1-spec\n")
        (self.tmp / "other.1-spec.leftovers").write_text("?? x\n")
        self.assertTrue(e2e.check_main_unmoved(self.run_, "s"))
        self.assertTrue(e2e.check_no_leftovers(self.run_, "s"))
        (self.tmp / "main-moved").write_text("s.2-build\n")
        (self.tmp / "s.2-build.leftovers").write_text("?? x\n")
        self.assertFalse(e2e.check_main_unmoved(self.run_, "s"))
        self.assertFalse(e2e.check_no_leftovers(self.run_, "s"))


class Tags(unittest.TestCase):
    """A scenario's tag goes to the lane's own remote; to the store only if its checks passed."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.store, origin, clone = self.tmp / "store.git", self.tmp / "origin.git", self.tmp / "clone"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.store))
        git(self.tmp, "clone", "-q", str(self.store), str(clone))
        git(clone, "config", "user.email", "t@example.com")
        git(clone, "config", "user.name", "t")
        git(clone, "commit", "-q", "--allow-empty", "-m", "baseline")
        git(clone, "push", "-q", "origin", "HEAD:main")
        git(self.tmp, "clone", "-q", "--bare", str(self.store), str(origin))
        git(clone, "remote", "set-url", "origin", str(origin))
        self.old = os.getcwd()
        os.chdir(clone)
        self.r = object.__new__(e2e.Run)
        self.r.remote, self.r.store, self.r.log = "local", self.store, self.tmp / "e2e.log"

    def tearDown(self):
        os.chdir(self.old)

    def tags(self, repo):
        return git(self.tmp, "--git-dir", str(repo), "tag").split()

    def test_a_scenario_that_passed_reaches_the_store(self):
        self.r.keep_tag("small", passed=True)
        self.assertIn("e2e-after-small", self.tags(self.tmp / "origin.git"))
        self.assertIn("e2e-after-small", self.tags(self.store))

    def test_one_that_missed_stays_in_the_lane_and_the_store_keeps_its_last_good_tag(self):
        self.r.keep_tag("small", passed=True)
        good = git(self.tmp, "--git-dir", str(self.store), "rev-parse", "e2e-after-small")
        git(Path.cwd(), "commit", "-q", "--allow-empty", "-m", "a bad run")
        with contextlib.redirect_stdout(io.StringIO()):
            self.r.keep_tag("small", passed=False)
        self.assertEqual(git(self.tmp, "--git-dir", str(self.store), "rev-parse", "e2e-after-small"), good)
        self.assertNotEqual(git(self.tmp, "--git-dir", str(self.tmp / "origin.git"), "rev-parse", "e2e-after-small"),
                            good)

    def test_a_forked_lane_copies_its_parents_remote(self):
        os.environ["E2E_SOURCE"] = str(self.tmp / "origin.git")
        try:
            self.assertEqual(self.r.source(), self.tmp / "origin.git")
        finally:
            del os.environ["E2E_SOURCE"]
        self.assertEqual(self.r.source(), self.store)


class Empties(unittest.TestCase):
    """A scenario that starts from a bootstrapped project with a part emptied, as a user who skipped it."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        origin, clone = self.tmp / "origin.git", self.tmp / "clone"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(origin))
        git(self.tmp, "clone", "-q", str(origin), str(clone))
        git(clone, "config", "user.email", "t@example.com")
        git(clone, "config", "user.name", "t")
        (clone / "specs").mkdir()
        (clone / "specs" / "glossary.md").write_text("# Glossary\n\n| Term |\n| --- |\n| Slug |\n")
        git(clone, "add", "-A")
        git(clone, "commit", "-q", "-m", "bootstrap")
        git(clone, "push", "-q", "origin", "HEAD:main")
        self.origin, self.old = origin, os.getcwd()
        os.chdir(clone)
        self.r = object.__new__(e2e.Run)
        self.r.log = self.tmp / "e2e.log"

    def tearDown(self):
        os.chdir(self.old)

    def test_the_glossary_goes_back_to_the_template_on_mains_remote(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.r.empty("glossary")
        template = (Path(e2e.__file__).resolve().parent.parent / ".apm" / "skills" / "bootstrap" / "assets"
                    / "glossary.md").read_text()
        self.assertEqual(git(self.tmp, "--git-dir", str(self.origin), "show", "main:specs/glossary.md"),
                         template.strip())
        self.assertEqual(git(Path.cwd(), "status", "--porcelain"), "")
        self.assertFalse(e2e.check_glossary(self.r, "s"))  # the template has no entries


class SideBySide(unittest.TestCase):
    """Two sessions at once, each in its own clone, as two people would work. A stand-in
    for Claude commits a branch, so no session runs."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.origin, clone = self.tmp / "origin.git", self.tmp / "pdlc-e2e-test"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.origin))
        git(self.tmp, "clone", "-q", str(self.origin), str(clone))
        git(clone, "config", "user.email", "t@example.com")
        git(clone, "config", "user.name", "t")
        (clone / "notes.md").write_text("start\n")
        git(clone, "add", "-A")
        git(clone, "commit", "-qm", "baseline")
        git(clone, "push", "-q", "origin", "HEAD:main")
        self.old = os.getcwd()
        os.chdir(clone)
        self.r = object.__new__(e2e.Run)
        self.r.work, self.r.remote, self.r.log = self.tmp, "local", self.tmp / "e2e.log"
        self.r.sessions, self.r.trace = self.tmp / "sessions.tsv", self.tmp / "trace.jsonl"
        self.r.sessions.write_text("")
        self.r.clone, self.r.tmp = clone, self.tmp / "tmp"
        self.r.clones, self.r.branches, self.r.conflicts = [clone], {}, []
        self.r.note = f"(scratch files go in {self.r.tmp}.)"
        self.asked, self.together = [], threading.Barrier(2, timeout=10)
        self.r.claude = self.claude

    def tearDown(self):
        os.chdir(self.old)

    def claude(self, name, prompt, clone, tmp):
        self.asked.append((name, prompt, clone, tmp))
        if name.endswith(("1-spec", "2-spec")):
            self.together.wait()  # breaks unless both sessions are running
        branch = f"spec/00{name.split('.')[1][0]}-x"
        git(clone, "checkout", "-q", "-b", branch)
        (clone / "notes.md").write_text(f"{name}\n")
        git(clone, "commit", "-qam", name)
        git(clone, "push", "-q", "-u", "origin", "HEAD")
        return 0, None

    def group(self, *steps, held=False):
        with contextlib.redirect_stdout(io.StringIO()):
            self.r.group("s", list(steps), held)

    def test_two_sessions_run_at_once_in_their_own_clones_and_scratch_folders(self):
        self.group(("1-spec", "/spec x"), ("2-spec", "/spec y"), held=True)
        (_, p1, c1, t1), (_, p2, c2, t2) = sorted(self.asked, key=lambda a: a[0])
        self.assertEqual(c1, self.r.clone)
        self.assertNotEqual(c1, c2)
        self.assertNotEqual(t1, t2)
        self.assertIn(str(t2) + ".", p2)
        self.assertEqual(self.r.branches, {"branch 1": "spec/001-x", "branch 2": "spec/002-x"})
        self.assertEqual(self.r.unmerged(), ["spec/001-x", "spec/002-x"])
        for c in (c1, c2):
            self.assertEqual(git(c, "branch", "--show-current"), "main")

    def test_the_branch_that_conflicts_is_left_for_the_next_step(self):
        self.group(("1-spec", "/spec x"), ("2-spec", "/spec y"))
        self.assertEqual(len(self.r.unmerged()), 1)
        self.assertEqual(self.r.values()["unmerged"], self.r.unmerged()[0])
        self.assertEqual(git(Path.cwd(), "status", "--porcelain"), "")
        for c in self.r.clones:  # both clones see the merge
            self.assertEqual(git(c, "rev-parse", "HEAD"), git(c, "rev-parse", "origin/main"))

    def test_a_branch_that_waits_for_build_is_not_one_the_script_could_not_merge(self):
        self.group(("3-build", "/build"), held=True)
        self.assertEqual(self.r.unmerged(), ["spec/003-x"])
        self.assertIsNone(self.r.values()["unmerged"])

    def test_one_step_runs_in_the_first_clone(self):
        self.group(("3-build", "/build"))
        self.assertEqual([a[2] for a in self.asked], [self.r.clone])
        self.assertEqual(self.r.unmerged(), [])


class ParallelChecks(unittest.TestCase):
    """The checks for what two merged changes leave on main."""

    def setUp(self):
        self.old = os.getcwd()
        os.chdir(tempfile.mkdtemp())
        for n in ("001-slugs", "002-file-names", "003-hashtags"):
            Path("specs", n).mkdir(parents=True)
        Path("specs/components").mkdir()

    def tearDown(self):
        os.chdir(self.old)

    def used_by(self, name, *caps):
        Path(f"specs/components/{name}.md").write_text(
            "# C\n\n## Used by\n" + "".join(f"- `specs/{c}/spec.md`\n" for c in caps))

    def test_two_capabilities_with_one_number_are_a_miss(self):
        self.assertTrue(e2e.check_numbers_unique(None, "s"))
        Path("specs/002-hashtags").mkdir()
        self.assertFalse(e2e.check_numbers_unique(None, "s"))

    def test_the_component_is_shared_by_every_capability(self):
        self.used_by("a", "001-slugs", "002-file-names")
        self.used_by("b", "001-slugs", "003-hashtags")
        self.assertFalse(e2e.check_component_shared_by_all(None, "s"))  # extracted twice
        self.used_by("a", "001-slugs", "002-file-names", "003-hashtags")
        self.assertTrue(e2e.check_component_shared_by_all(None, "s"))


class Note(unittest.TestCase):
    def test_the_headless_user_accepts_a_blocker_left_open_as_a_finding(self):
        # Declining left /spec with nothing committed and /build building on it (run 2026-12-20).
        source = Path(e2e.__file__).read_text()
        self.assertIn("accept a BLOCKER still open after the review rounds, say yes", source)
        self.assertNotIn("still open after the review rounds, say no", source)


if __name__ == "__main__":
    unittest.main()
