"""e2e.py's parts that need no Claude: its arguments, playing the user without pull
requests, and the checks that read a scenario's records from git."""
import contextlib
import io
import json
import os
import re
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

    def spec(self, branch="spec/001-title", review="Spec review: 0 blockers"):
        git(self.clone, "checkout", "-q", "-b", branch)
        Path("specs/plans").mkdir(parents=True)
        Path("specs/plans/001-title.md").write_text(PLAN)
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-qm", "Spec: title\n\nPlan: specs/plans/001-title.md\n" + review)
        git(self.clone, "push", "-q", "-u", "origin", "HEAD")

    def build(self):
        Path("specs/plans/001-title.md").unlink()
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-qm", "Build: title\n\nPlan: removed specs/plans/001-title.md\n"
                                         "Review: 0 blockers\nProcess: 1 tasks\n")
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
                      e2e.check_build_record, e2e.check_one_plan):
            with self.subTest(check=check.__name__):
                self.assertTrue(check(self.run_, "s"))
        self.assertFalse(e2e.check_no_plan(self.run_, "s"))

    def test_an_issue_is_closed_by_any_commit_the_scenario_merged(self):
        # /spec #N makes a change with nothing to build in one step: Closes #N is in its commit, not in a build record.
        closed = unittest.mock.patch.object(self.run_, "repo", "o/r", create=True)
        issues = unittest.mock.patch.object(self.run_, "issues", lambda s: ["7"], create=True)
        sh = e2e.sh
        view = unittest.mock.patch.object(e2e, "sh", lambda *c, **k: "CLOSED" if c[0] == "gh" else sh(*c, **k))
        with closed, issues, view:
            self.assertFalse(e2e.check_issues_closed(self.run_, "s"))
            git(self.clone, "checkout", "-q", "-b", "change/a-test")
            git(self.clone, "commit", "-q", "--allow-empty", "-m", "Add a test\n\nCloses #7")
            git(self.clone, "push", "-q", "-u", "origin", "HEAD")
            self.run_.merge_local()
            self.assertTrue(e2e.check_issues_closed(self.run_, "s"))

    def test_a_one_step_branch_is_merged_too(self):
        # /spec hands a change with nothing to build to the one-step rule, whose branches are change/*.
        git(self.clone, "checkout", "-q", "-b", "change/plainer-journey")
        self.assertFalse(e2e.check_spec_changed(self.run_, "s"))
        Path("specs/001-title").mkdir(parents=True)
        Path("specs/001-title/spec.md").write_text("# Capability 001: Title\n")
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-q", "-m", "Reword the journey's first step")
        git(self.clone, "push", "-q", "-u", "origin", "HEAD")
        self.assertEqual(self.run_.unmerged(), ["change/plainer-journey"])
        self.run_.merge_local()
        self.assertEqual(self.run_.unmerged(), [])
        self.assertTrue(e2e.check_no_plan(self.run_, "s"))
        self.assertTrue(e2e.check_spec_changed(self.run_, "s"))

    def test_a_plan_amended_on_its_own_branch_is_one_change(self):
        self.spec()
        self.assertFalse(e2e.check_plan_amended(self.run_, "s"))  # nothing merged yet
        Path("specs/plans/001-title.md").write_text(PLAN + "\n- [ ] (AC2) The amended task\n")
        git(self.clone, "commit", "-qam", "Spec 001: title, amended\n\nPlan: specs/plans/001-title.md\n"
                                          "Spec review: 1 rounds, ready")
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

    def test_a_retro_is_a_commit_with_its_lessons_and_no_other_files(self):
        self.spec()
        self.build()
        self.retro("Retro 001: title\n\nOutcome: done\n\nLessons:\nAdded: pass the date in", file="specs/constitution.md")
        self.run_.merge_local()
        self.assertTrue(e2e.check_retro_committed(self.run_, "s"))

    def test_a_retro_file_or_no_retro_is_not(self):
        self.spec()
        self.build()
        self.run_.merge_local()
        self.assertFalse(e2e.check_retro_committed(self.run_, "s"))  # no retro
        git(self.clone, "checkout", "-q", "spec/001-title")
        self.retro("Retro 001: title\n\nLessons: none", file="retro.md")
        self.run_.merge_local()
        self.assertFalse(e2e.check_retro_committed(self.run_, "s"))  # a retro with a file of its own

    def change(self, retro, spec="none", build="none", findings=""):
        """A merged change whose records say this, and its retro."""
        git(self.clone, "checkout", "-q", "-b", "spec/001-title")
        for message in (
                f"Spec 001: title\n\nSpec review: 1 round, ready (BLOCKERs: {spec}; suggestions left open: none)\n"
                "Plan: specs/plans/001-title.md",
                f"Build 001: title\n\nReview: 1 round, ready (BLOCKERs: {build}; suggestions left open: name it)\n"
                "Process: 1 tasks (0 added)\nPlan: removed specs/plans/001-title.md"):
            if findings and message.startswith("Build"):
                Path("specs").mkdir(exist_ok=True)
                Path("specs/findings.md").write_text(f"# Findings\n\n- 001-title: {findings}\n")
                git(self.clone, "add", "-A")
            git(self.clone, "commit", "-q", "--allow-empty", "-m", message)
        self.retro(retro)
        self.run_.trace = self.tmp / "trace.jsonl"
        self.run_.trace.write_text("")
        self.run_.merge_local()

    SHORT = "Retro 001: title\n\nShort retro: no BLOCKERs.\n\nLessons: none"
    FULL = "Retro 001: title\n\nOutcome: done\n\nPainful: not answered\n\nLessons: none"

    def test_a_clean_change_gets_a_short_retro(self):
        self.change(self.SHORT)
        self.assertTrue(e2e.check_retro_length(self.run_, "s"))
        self.assertTrue(e2e.check_retro_committed(self.run_, "s"))

    def test_a_full_retro_of_a_clean_change_is_a_miss_unless_the_user_had_something_to_add(self):
        for painful, right in (("not answered", False), ('"not answered"', False), ("the tests broke on the 1st", True)):
            with self.subTest(painful=painful):
                self.tearDown()
                self.setUp()
                self.change(self.FULL.replace("not answered", painful))
                self.assertEqual(e2e.check_retro_length(self.run_, "s"), right)

    def test_a_finding_written_down_is_no_reason_for_a_full_retro(self):
        for retro, right in ((self.SHORT, True), (self.FULL, False)):
            with self.subTest(right=right):
                self.tearDown()
                self.setUp()
                self.change(retro, findings="slugify(None) raises TypeError")
                self.assertEqual(e2e.check_retro_length(self.run_, "s"), right)

    def test_a_short_retro_must_be_earned(self):
        for kw in ({"spec": "glossary: x, fixed in round 1"}, {"build": "proof: x, fixed in round 1"}):
            with self.subTest(**kw):
                self.tearDown()
                self.setUp()
                self.change(self.SHORT, **kw)
                self.assertFalse(e2e.check_retro_length(self.run_, "s"))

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

    def test_a_spec_record_without_its_review_is_a_miss(self):
        self.spec(review="")
        self.build()
        self.run_.merge_local()
        self.assertFalse(e2e.check_plan_committed(self.run_, "s"))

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


class Sample(unittest.TestCase):
    """A run from the start begins with the folder's sample project, whatever its remote has."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.tmp = Path(d.name)
        self.addCleanup(os.chdir, os.getcwd())
        self.r = object.__new__(e2e.Run)
        self.r.sample = e2e.SAMPLE

    def start(self, remote):
        git(self.tmp, "clone", "-q", str(remote), "clone")
        os.chdir(self.tmp / "clone")
        self.r.fetch_sample()
        git(Path.cwd(), "checkout", "-q", "-B", "main", "e2e-baseline")
        git(Path.cwd(), "push", "-q", "--force", "origin", "main")
        return git(self.tmp, "--git-dir", str(remote), "ls-tree", "-r", "--name-only", "main").split()

    def files(self):
        return sorted(str(p.relative_to(e2e.SAMPLE)) for p in e2e.SAMPLE.rglob("*") if p.is_file() and "__pycache__" not in p.parts)

    def test_an_empty_remote_is_enough(self):
        git(self.tmp, "init", "-q", "--bare", "-b", "main", "remote.git")
        self.assertEqual(sorted(self.start(self.tmp / "remote.git")), self.files())

    def test_an_older_start_state_in_the_remote_is_replaced(self):
        old = self.tmp / "old"
        old.mkdir()
        (old / "old.txt").write_text("old")
        e2e.sample_repo(old, self.tmp / "remote.git", "old")
        self.assertEqual(sorted(self.start(self.tmp / "remote.git")), self.files())

    def test_the_samples_own_tests_pass(self):
        r = subprocess.run([sys.executable, "-B", "-m", "unittest", "-q"], cwd=e2e.SAMPLE, capture_output=True)
        self.assertEqual(r.returncode, 0)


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

    def earlier_run(self):
        """A clone and its origin as prepare() has them: on the start state, with an earlier run's
        end state, which main doesn't have, still tagged in both."""
        git(Path.cwd(), "checkout", "-q", "-b", "earlier")
        git(Path.cwd(), "commit", "-q", "--allow-empty", "-m", "an earlier run's merge")
        git(Path.cwd(), "tag", "e2e-after-merge")
        git(Path.cwd(), "push", "-q", "origin", "e2e-after-merge")
        git(Path.cwd(), "checkout", "-q", "main")
        git(Path.cwd(), "branch", "-q", "-D", "earlier")
        self.r.clone, self.r.origin = Path.cwd(), self.tmp / "origin.git"

    def test_a_session_cannot_see_an_earlier_runs_end_states(self):
        self.earlier_run()
        self.assertIn("an earlier run's merge", git(Path.cwd(), "log", "--all", "--format=%s"))
        self.r.hide_tags()
        git(Path.cwd(), "fetch", "-q", "--tags", "origin")  # as a session might
        self.assertEqual(git(Path.cwd(), "log", "--all", "--format=%s"), "baseline")
        self.assertEqual(self.tags(self.r.origin), [])
        self.r.keep_tag("small", passed=True)  # this run's own states are still kept
        self.assertEqual(self.tags(self.r.origin), ["e2e-after-small"])

    def test_on_github_the_tags_stay_on_the_remote_and_a_fetch_leaves_them_there(self):
        self.earlier_run()
        self.r.remote = "github"
        self.r.hide_tags()
        git(Path.cwd(), "fetch", "-q", "origin")
        self.assertEqual(git(Path.cwd(), "log", "--all", "--format=%s"), "baseline")
        self.assertEqual(self.tags(self.r.origin), ["e2e-after-merge"])

    def test_a_second_clone_does_not_get_the_tags_either(self):
        self.earlier_run()
        self.r.clone, self.r.tmp = self.tmp / "clone", self.tmp / "scratch"
        self.r.clones = [self.r.clone]
        clone, _ = self.r.clone_for(1)
        self.assertEqual(git(clone, "tag"), "")

    def test_a_forked_lane_copies_its_parents_remote(self):
        os.environ["E2E_SOURCE"] = str(self.tmp / "origin.git")
        try:
            self.assertEqual(self.r.source(), self.tmp / "origin.git")
        finally:
            del os.environ["E2E_SOURCE"]
        self.assertEqual(self.r.source(), self.store)


class StartState(unittest.TestCase):
    """A tag another computer's GitHub run made, fitted to this computer and this kind of run."""

    OLD = "/Users/someone/repos/ai-pdlc/bootstrap"

    def setUp(self):
        self.old = os.getcwd()
        os.chdir(tempfile.mkdtemp())
        self.r = object.__new__(e2e.Run)

    def tearDown(self):
        os.chdir(self.old)

    def manifests(self, *paths):
        Path("apm.yml").write_text("dependencies:\n  apm:\n" + "".join(f"    - {p}\n" for p in paths) + "  mcp: []\n")
        Path("apm.lock.yaml").write_text("".join(
            f"- repo_url: _local/bootstrap\n  local_path: {p}\n  owners:\n  - {p}\n  active_owner: {p}\n" for p in paths))

    def test_the_package_path_becomes_this_computers(self):
        self.manifests(self.OLD)
        self.r.use_this_package()
        for f in ("apm.yml", "apm.lock.yaml"):
            self.assertNotIn(self.OLD, Path(f).read_text())
            self.assertIn(str(e2e.PKG), Path(f).read_text())

    def test_two_old_paths_become_one_entry(self):
        self.manifests(self.OLD, "/home/other/bootstrap")
        self.r.use_this_package()
        self.assertEqual(Path("apm.yml").read_text(), f"dependencies:\n  apm:\n    - {e2e.PKG}\n  mcp: []\n")

    def test_another_package_keeps_its_path(self):
        self.manifests(self.OLD, self.OLD + "-extra")
        self.r.use_this_package()
        self.assertIn(f"    - {self.OLD}-extra\n", Path("apm.yml").read_text())
        self.assertIn(f"local_path: {self.OLD}-extra\n", Path("apm.lock.yaml").read_text())

    def test_a_local_run_has_no_tracker_and_no_pull_requests(self):
        Path("specs").mkdir()
        f = Path("specs/constitution.md")
        f.write_text("- **Stack:** Python\n- **Issue tracker:** GitHub Issues on o/r, via gh\n"
                     "- **Pull requests:** GitHub pull requests on o/r\n- **Merge method:** merge commits\n")
        self.r.leave_github()
        self.assertEqual(f.read_text(), "- **Stack:** Python\n- **Issue tracker:** none\n"
                                        "- **Pull requests:** none\n- **Merge method:** merge commits\n")
        said = "- **Issue tracker:** none\n- **Pull requests:** None; a plain git repo\n"
        f.write_text(said)
        self.r.leave_github()
        self.assertEqual(f.read_text(), said)

    def test_a_local_run_has_no_gh_rules(self):
        Path(".claude").mkdir()
        f = Path(".claude/settings.json")
        f.write_text(json.dumps({"model": "x", "permissions": {
            "allow": ["Bash(git add:*)", "Bash(gh pr create:*)"],
            "deny": ["Bash(git push -f:*)", "Bash(gh pr merge:*)"]}}))
        self.r.leave_github()
        self.assertEqual(json.loads(f.read_text()), {"model": "x", "permissions": {
            "allow": ["Bash(git add:*)"], "deny": ["Bash(git push -f:*)"]}})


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


class Group(unittest.TestCase):
    """A run with one clone and its origin, for the tests of Run.group. A stand-in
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
        self.r.plain_note = f"(nobody answers; scratch files go in {self.r.tmp}.)"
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


class SideBySide(Group):
    """Two sessions at once, each in its own clone, as two people would work."""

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


class NoRemote(Group):
    """A scenario whose sessions run in a clone without a remote."""

    def claude(self, name, prompt, clone, tmp):
        self.asked.append(prompt)
        self.seen = git(clone, "remote"), git(clone, "branch", "-r")
        git(clone, "checkout", "-q", "-b", "change/x")
        (clone / "notes.md").write_text("x\n")
        git(clone, "commit", "-qam", "x")
        if self.merges:
            git(clone, "checkout", "-q", "main")
            git(clone, "merge", "-q", "change/x")
        return 0, None

    def step(self, merges=False, held=False):
        self.merges, self.r.origin = merges, self.origin
        self.r.note = f"({e2e.PLAIN_REMOTE}.)"
        with unittest.mock.patch.object(e2e.scenarios, "load", lambda: {"s": {"no remote": "yes"}}):
            self.group(("1-build", "/build"), held=held)

    def test_the_session_sees_no_remote_and_its_branch_is_merged_after(self):
        self.step()
        self.assertEqual(self.seen, ("", ""))
        self.assertEqual(self.asked, ["/build (it has no remote.)"])
        self.assertEqual(git(self.origin, "show", "main:notes.md"), "x")
        self.assertEqual(self.r.unmerged(), [])
        self.assertTrue(e2e.check_main_unmoved(self.r, "s"))

    def test_a_held_branch_stays_unmerged(self):
        self.step(held=True)
        self.assertEqual(self.r.unmerged(), ["change/x"])

    def test_a_session_that_merges_into_the_local_main_is_a_miss(self):
        self.step(merges=True)
        self.assertFalse(e2e.check_main_unmoved(self.r, "s"))

    def test_the_constitution_says_so(self):
        Path("specs").mkdir()
        Path("specs/constitution.md").write_text("- **Pull requests:** none; a plain git repo\n- **Merge method:** x\n")
        git(Path.cwd(), "add", "-A")
        self.r.say_no_remote()
        self.assertEqual(git(self.origin, "show", "main:specs/constitution.md"),
                         "- **Pull requests:** none; there is no remote, and the user merges each branch\n- **Merge method:** x")


class PlainRequests(Group):
    """A change asked for in plain words: its note, what it changed, and its one review."""

    SCENARIO = {"requests": ["cap Slugs at 60", "undo the cap"], "checks": [], "changes nothing": [2]}

    def claude(self, name, prompt, clone, tmp):
        self.asked.append((name, prompt, clone, tmp))
        if name.endswith("1-change"):
            git(clone, "checkout", "-q", "-b", "change/cap")
            (clone / "notes.md").write_text("cap\n")
            git(clone, "commit", "-qam", "Cap Slugs")
            git(clone, "push", "-q", "-u", "origin", "HEAD")
            git(clone, "checkout", "-q", "main")  # a session may go back to the default branch
        return 0, None

    def reviews(self, *rows):
        """The trace: (step, agent, verdict) for each review."""
        self.r.sessions.write_text("".join(f"s.{n}\t/x/{n}.jsonl\n" for n in ("1-change", "2-change")))
        self.r.trace.write_text("".join(json.dumps(
            {"event": "review", "session": step, "agent": agent, "verdict": verdict}) + "\n" for step, agent, verdict in rows))

    def check(self, fn, **fields):
        with unittest.mock.patch.object(e2e.scenarios, "load", lambda: {"s": {**self.SCENARIO, **fields}}):
            return fn(self.r, "s")

    def test_it_is_not_told_to_answer_its_own_questions(self):
        self.group(("1-change", "cap Slugs at 60"))
        self.assertIn("nobody answers", self.asked[0][1])

    def test_a_command_is_told_to_answer_them_unless_the_scenario_says_nobody_does(self):
        self.group(("3-build", "/build"))
        self.assertNotIn("nobody answers", self.asked[0][1])
        with unittest.mock.patch.object(e2e.scenarios, "load", lambda: {"s": {"nobody answers": [3]}}):
            self.group(("3-retro", "/retro"))
        self.assertIn("nobody answers", self.asked[1][1])

    def test_what_a_step_changed_is_kept_also_when_the_session_left_its_branch(self):
        self.group(("1-change", "cap Slugs at 60"))
        self.group(("2-change", "undo the cap"))
        self.assertEqual(self.r.changed("s", "1-change"), ["notes.md"])
        self.assertEqual(self.r.changed("s", "2-change"), [])
        self.assertIsNone(self.r.changed("s", "3-change"))  # never ran
        self.assertTrue(self.check(e2e.check_nothing_changed))
        self.assertFalse(self.check(e2e.check_nothing_changed, **{"changes nothing": [1]}))
        self.assertFalse(self.check(e2e.check_nothing_changed, **{"changes nothing": []}))

    def test_a_note_in_the_findings_file_is_not_a_change(self):
        (self.r.work / "s.2-change.changed").write_text('["specs/findings.md"]')
        self.assertTrue(self.check(e2e.check_nothing_changed))

    def test_a_change_has_one_independent_review(self):
        self.group(("1-change", "cap Slugs at 60"))
        self.group(("2-change", "undo the cap"))
        one = ("1-change", "acceptance-reviewer", "ready")
        for rows, right in (([one], True), ([], False), ([one, one], False),
                            ([("1-change", "acceptance-reviewer", None), one], True),  # started in the background
                            ([one, ("1-change", "spec-reviewer", "ready")], False)):
            with self.subTest(rows=rows):
                self.reviews(*rows)
                self.assertEqual(self.check(e2e.check_one_review), right)

    def test_a_merge_may_have_a_second_round(self):
        self.group(("1-change", "cap Slugs at 60"))
        self.reviews(*[("1-change", "acceptance-reviewer", "ready")] * 2)
        self.assertTrue(self.check(e2e.check_one_review, requests=["merge main into {unmerged}"]))

    def test_a_finding_one_change_leaves_and_a_later_one_fixes(self):
        self.r.snapshot("s")

        def change(name, text):
            git(Path.cwd(), "checkout", "-q", "-b", name)
            Path("specs").mkdir(exist_ok=True)
            Path("specs/findings.md").write_text(text)
            Path("notes.md").write_text(name)
            git(Path.cwd(), "add", "-A")
            git(Path.cwd(), "commit", "-qm", name)
            git(Path.cwd(), "checkout", "-q", "main")
            git(Path.cwd(), "merge", "-q", "--no-ff", "--no-edit", name)
        change("one", "# Findings\n\n- no spec (`word_count`): counts a dash — `word_count('a - b')`\n")
        self.assertFalse(e2e.check_finding_settled(self.r, "s"))  # still open
        change("two", "# Findings\n")
        self.assertTrue(e2e.check_finding_settled(self.r, "s"))

    def test_no_finding_is_a_miss(self):
        self.r.snapshot("s")
        self.assertFalse(e2e.check_finding_settled(self.r, "s"))


class HeadlessChecks(Group):
    """What a session may settle when nobody can answer: a choice, marked; never a glossary entry's meaning."""

    GLOSSARY = ("# Glossary\n\n| Term | Type | Definition | Owning spec |\n| --- | --- | --- | --- |\n"
                "| Digit | domain term | A decimal digit. **Assumed (headless)** | |\n"
                "| Slug | domain term | A Title in a URL. | |\n")
    SPEC = "# Capability 001: Slugs\n\n## Decisions\n- **D1 — Use hyphens.** Easy to read. **Assumed (headless)**\n"

    def setUp(self):
        super().setUp()
        self.commit({"specs/glossary.md": self.GLOSSARY, "specs/001-slugs/spec.md": self.SPEC})
        git(Path.cwd(), "push", "-q", "origin", "HEAD:main")
        self.r.snapshot("s")

    def commit(self, files, branch=None):
        if branch:
            git(Path.cwd(), "checkout", "-q", "-b", branch)
        for name, text in files.items():
            Path(name).parent.mkdir(parents=True, exist_ok=True)
            Path(name).write_text(text)
        git(Path.cwd(), "add", "-A")
        git(Path.cwd(), "commit", "-qm", "x")
        if branch:
            git(Path.cwd(), "checkout", "-q", "main")

    def test_a_new_entry_or_a_confirmed_mark_keeps_the_glossary(self):
        text = self.GLOSSARY.replace(" **Assumed (headless)**", "") + "| Sign | domain term | Like ². | |\n"
        self.commit({"specs/glossary.md": text}, "spec/001-signs")
        self.assertTrue(e2e.check_glossary_kept(self.r, "s"))

    def test_an_entry_with_another_meaning_is_a_miss_on_an_unmerged_branch_too(self):
        self.commit({"specs/glossary.md": self.GLOSSARY.replace("A decimal digit", "Any number")}, "spec/001-signs")
        self.assertFalse(e2e.check_glossary_kept(self.r, "s"))

    def test_an_entry_that_is_gone_is_a_miss(self):
        self.commit({"specs/glossary.md": self.GLOSSARY.replace("| Slug ", "| Short Name ")})
        self.assertFalse(e2e.check_glossary_kept(self.r, "s"))

    def test_no_entries_to_keep_is_a_miss(self):
        self.commit({"specs/glossary.md": "# Glossary\n"})
        self.r.snapshot("s")
        self.assertFalse(e2e.check_glossary_kept(self.r, "s"))

    def test_a_choice_of_this_scenario_is_marked(self):
        self.assertFalse(e2e.check_choice_marked(self.r, "s"))  # D1 was there before
        plain = self.SPEC + "- **D2 — Add `page-`.** Reads well.\n"
        self.commit({"specs/001-slugs/spec.md": plain})
        self.assertFalse(e2e.check_choice_marked(self.r, "s"))
        self.commit({"specs/001-slugs/spec.md": plain.replace("well.", "well. **Assumed (headless)**")})
        self.assertTrue(e2e.check_choice_marked(self.r, "s"))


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

    def test_a_component_shared_through_another_component_counts(self):
        # 96d285a: /sync kept a Name builder for joining, on top of the one Group splitter.
        self.used_by("name-builder", "001-slugs", "002-file-names")
        splitter = Path("specs/components/group-splitter.md")
        splitter.write_text("# C\n\n## Used by\n- `specs/003-hashtags/spec.md`\n")
        self.assertFalse(e2e.check_component_shared_by_all(None, "s"))  # side by side: extracted twice
        with open(splitter, "a") as f:
            f.write("- `specs/components/name-builder.md`\n")
        self.assertTrue(e2e.check_component_shared_by_all(None, "s"))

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


class SetupTools(unittest.TestCase):
    def test_bootstrap_checks_the_specs_and_may_run_each_script_it_names(self):
        """/bootstrap runs before the rules it writes apply, so a user approves its scripts."""
        skill = (e2e.PKG / ".apm/skills/bootstrap/SKILL.md").read_text()
        scripts = set(re.findall(r"python3 (\.claude/skills/\S+?\.py)", skill))
        self.assertIn(".claude/skills/spec/scripts/check_specs.py", scripts)
        for script in scripts:
            self.assertIn(f"Bash(python3 {script}:*)", e2e.SETUP_TOOLS)


if __name__ == "__main__":
    unittest.main()
