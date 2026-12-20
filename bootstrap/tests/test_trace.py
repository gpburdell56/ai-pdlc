"""Tests for .apm/skills/retro/scripts/trace.py: deriving the PDLC trace from
Claude Code's session logs, and checking and summarising it.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / ".apm/skills/retro/scripts/trace.py"
# Loaded under its own name: "trace" is also a module of the standard library.
_spec = importlib.util.spec_from_file_location("pdlc_trace", SCRIPT)
tr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tr)


class Log:
    """Writes a session log in Claude Code's format: one JSON object per line."""

    def __init__(self, sid="s1", cwd="/p", branch="spec/001-empty-title"):
        self.sid, self.cwd, self.branch, self.lines, self.t, self.n = sid, cwd, branch, [], 0, 0

    def _add(self, kind, content):
        self.t += 60
        self.lines.append({"type": kind, "sessionId": self.sid, "cwd": self.cwd, "gitBranch": self.branch,
                           "timestamp": f"2026-12-19T10:{self.t // 60:02d}:00.000Z",
                           "message": {"role": kind, "content": content}})
        return self

    def command(self, name, args=""):
        return self._add("user", f"<command-message>{name}</command-message>\n"
                                 f"<command-name>/{name}</command-name>\n<command-args>{args}</command-args>")

    def say(self, text):
        return self._add("assistant", [{"type": "text", "text": text}])

    def tool(self, name, inp, result, error=False, extra=None):
        self.n += 1
        tid = f"t{self.n}"
        self._add("assistant", [{"type": "tool_use", "id": tid, "name": name, "input": inp}])
        self._add("user", [{"type": "tool_result", "tool_use_id": tid, "is_error": error,
                            "content": result if name != "Agent" else [{"type": "text", "text": result}]}])
        if extra:
            self.lines[-1]["toolUseResult"] = extra
        return self

    def plan(self, line, plan="/p/specs/plans/001-empty-title.md"):
        """/build adds a Red: or Green: line under its task in the plan."""
        return self.tool("Edit", {"file_path": plan, "old_string": "- [ ] (AC2) Change",
                                  "new_string": f"- [ ] (AC2) Change\n  - {line}"}, "ok")

    def notify(self, agent_id, tid, result):
        """A resumed subagent's report, delivered to the main session as a task notification."""
        return self._add("user", f"<task-notification>\n<task-id>{agent_id}</task-id>\n<tool-use-id>{tid}</tool-use-id>\n"
                                 f"<status>completed</status>\n<result>{result}</result>\n</task-notification>")

    def spend(self, mid, inp, cache_write, cache_read, out):
        """An assistant message with token usage; Claude Code repeats a message's usage on each of its entries."""
        self._add("assistant", [{"type": "text", "text": ""}])
        self.lines[-1]["message"].update(id=mid, usage={"input_tokens": inp, "cache_creation_input_tokens": cache_write,
                                                        "cache_read_input_tokens": cache_read, "output_tokens": out})
        return self

    def bash(self, command, result, error=False):
        return self.tool("Bash", {"command": command}, result, error)

    def write(self, folder):
        p = Path(folder) / f"{self.sid}.jsonl"
        p.write_text("".join(json.dumps(x) + "\n" for x in self.lines))
        return p


def spec_small(log):
    return (log.command("spec", "001 empty titles raise")
            .say("Size: small — only AC2 changes.\n\nI'll draft the change.")
            .bash("python3 .claude/skills/spec/scripts/check_specs.py --size",
                  "SIZE small\n  - criteria added, changed or removed: AC2")
            .tool("Agent", {"subagent_type": "spec-reviewer", "prompt": "Review"},
                  "BLOCKER size issue:Context says small → full\nSUGGESTION language spec.md:3 x → y\nVERDICT: changes needed")
            .tool("Agent", {"subagent_type": "spec-reviewer", "prompt": "Review again"}, "VERDICT: ready")
            .bash("git add specs && git commit -q -F - <<'EOF'\nSpec 001: empty titles raise\n\nSize: small — only AC2\n"
                  "Spec review: 2 rounds, ready (BLOCKERs: size ×1)\nPlan: specs/plans/001-empty-title.md\nEOF",
                  "")
            .bash("gh pr create --draft --title x --body y", "https://github.com/o/r/pull/9")
            .say("Pull request: https://github.com/o/r/pull/9"))


PLAN_EDIT = {"file_path": "/p/specs/plans/001-empty-title.md", "old_string": "- [ ] (AC2) Change", "new_string": "- [x] (AC2) Change"}
RECORD = ("Build 001: empty titles raise\n\nReview: 1 round, ready\nFindings:\n- x\n"
          "Plan: removed specs/plans/001-empty-title.md\n")


def build(log):
    return (log.command("build", "001")
            .plan("Red: (AC2) `test_ac2_empty_title` fails: no ValueError raised")
            .plan("Green: (AC2) `test_ac2_empty_title`")
            .tool("Edit", PLAN_EDIT, "ok")
            .bash("git commit -qam 'AC2: raise on empty titles' -m 'ticks specs/plans/001-empty-title.md'", "")
            .plan("Red: (AC3) test_ac3 passed at once — AC2's check covers it")
            .plan("Green: (AC3) test_ac3")
            .plan("Green: (AC4) test_ac4")
            .say("Workaround: gh pr edit was refused → edited the body with gh api")
            .bash("gh pr edit 9 --body x", "This command requires approval", error=True)
            .tool("Write", {"file_path": "/tmp/fix.py", "content": "x"}, "ok")
            .say("Finding: slugify accepts None and raises TypeError — slugify(None)")
            .tool("Agent", {"subagent_type": "acceptance-reviewer", "prompt": "Review"}, "VERDICT: ready")
            .tool("Write", {"file_path": "/tmp/record.txt", "content": RECORD}, "ok")
            .bash("git rm -q specs/plans/001-empty-title.md && git commit -q -F /tmp/record.txt", "")
            .bash("gh pr ready 9", "")
            .say("Pull request: https://github.com/o/r/pull/9"))


class Extract(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def events(self, log):
        return tr.extract(log.write(self.tmp))

    def test_spec_session(self):
        ev = self.events(spec_small(Log()))
        self.assertEqual([e["event"] for e in ev],
                         ["skill.run", "size.stated", "size.measured", "review", "review", "plan.committed", "pr.opened"])
        run, stated, measured, r1, r2, plan, pr = ev
        self.assertEqual((run["skill"], run["arguments"], run["minutes"]), ("spec", "001 empty titles raise", 12.0))
        self.assertEqual(run["branch"], "spec/001-empty-title")
        self.assertEqual((stated["size"], stated["why"], stated["source"]), ("small", "only AC2 changes.", "line"))
        self.assertEqual((measured["size"], measured["reasons"], measured["source"]),
                         ("small", ["criteria added, changed or removed: AC2"], "log"))
        self.assertEqual((r1["agent"], r1["round"], r1["verdict"], r1["blockers"]),
                         ("spec-reviewer", 1, "changes needed", {"size": 1}))
        self.assertEqual((r2["round"], r2["verdict"], r2["blockers"]), (2, "ready", {}))
        self.assertEqual(plan["plan"], "specs/plans/001-empty-title.md")
        self.assertEqual(pr["number"], 9)
        self.assertTrue(all(e["session"] == "s1" and e["skill"] == "spec" for e in ev))

    def test_build_session(self):
        ev = self.events(build(Log()))
        names = [e["event"] for e in ev]
        self.assertEqual(names, ["skill.run", "test.red", "test.green", "task.ticked", "test.passed-at-once",
                                 "test.green", "test.green", "workaround", "blocked", "script.written",
                                 "finding", "review", "build.recorded", "pr.opened"])
        red = ev[1]
        self.assertEqual((red["criterion"], red["test"], red["reason"]), ("AC2", "test_ac2_empty_title", "no ValueError raised"))
        self.assertEqual((ev[3]["plan"], ev[3]["boxes"]), ("specs/plans/001-empty-title.md", 1))
        self.assertEqual(ev[4]["criterion"], "AC3")
        self.assertEqual(ev[7]["text"], "gh pr edit was refused → edited the body with gh api")
        self.assertEqual((ev[8]["tool"], ev[8]["command"]), ("Bash", "gh pr edit 9 --body x"))
        self.assertEqual(ev[9]["file"], "fix.py")
        self.assertEqual(ev[10]["text"], "slugify accepts None and raises TypeError — slugify(None)")
        self.assertEqual((ev[11]["agent"], ev[11]["verdict"]), ("acceptance-reviewer", "ready"))
        self.assertEqual((ev[12]["plan"], ev[12]["findings"]), ("specs/plans/001-empty-title.md", 1))
        self.assertEqual(ev[13]["number"], 9)

    def test_gh_commands_are_not_events(self):
        log = (Log().command("spec", "001 x")
               .bash("gh issue create --title x", "https://github.com/o/r/issues/3")
               .bash("gh issue edit 3 --body x", "https://github.com/o/r/issues/3")
               .bash("gh pr create --title x", "https://github.com/o/r/pull/4"))
        self.assertEqual([e["event"] for e in self.events(log)], ["skill.run"])

    def test_retros_filed_lines(self):
        log = (Log(branch="retro/001-2026-12-19").command("retro", "001")
               .say("Filed: https://github.com/o/r/issues/12\nFiled: https://github.com/o/r/issues/13"))
        ev = self.events(log)
        self.assertEqual([(e["event"], e.get("number")) for e in ev[1:]], [("issue.filed", 12), ("issue.filed", 13)])

    def test_a_commit_without_a_plan_line_or_that_failed_is_not_a_record(self):
        log = (Log().command("spec", "001 x")
               .bash("git commit -qm 'Spec 001: x' -m 'Plan: specs/plans/001-x.md'", "nothing to commit", error=True)
               .bash("git commit -qm 'Spec 001: wording'", "")
               .bash("git log --grep 'Plan: specs/plans/001-x.md'", "abc Spec 001"))
        self.assertEqual([e["event"] for e in self.events(log)], ["skill.run"])

    def test_a_blocker_rule_with_a_location_counts_as_its_rule(self):
        log = Log().command("spec", "001").tool("Agent", {"subagent_type": "spec-reviewer"},
                                               "BLOCKER issue:Tasks no task for AC2\nVERDICT: changes needed")
        self.assertEqual(self.events(log)[1]["blockers"], {"issue": 1})

    def test_a_later_size_line_is_a_switch(self):
        log = (Log().command("spec", "001 x").say("Size: small — one criterion")
               .bash("python3 .claude/skills/spec/scripts/check_specs.py --size", "SIZE full\n  - decisions changed: D2")
               .say("Size: full (was small) — D2 changes too").say("Size: full — still"))
        ev = self.events(log)
        sw = [e for e in ev if e["event"] == "size.switched"]
        self.assertEqual([(e["size"], e["was"], e["why"]) for e in sw], [("full", "small", "D2 changes too")])

    def test_a_measure_chained_with_a_commit_records_both_and_only_the_measures_reasons(self):
        log = (Log().command("spec", "001 x").say("Size: small — one criterion")
               .bash("python3 .claude/skills/spec/scripts/check_specs.py --size && git add specs && "
                     "git commit -qm 'Spec 001: x' -m 'Plan: specs/plans/001-x.md' && gh pr create --draft",
                     "SIZE small\n  - criteria added, changed or removed: AC4\nhttps://github.com/o/r/pull/9\n"
                     "Events carry no details:\n  - see gh event listen --help"))
        ev = self.events(log)
        self.assertEqual([e["event"] for e in ev], ["skill.run", "size.stated", "size.measured", "plan.committed"])
        self.assertEqual(ev[2]["reasons"], ["criteria added, changed or removed: AC4"])

    def test_a_review_round_resumed_with_sendmessage_is_a_round(self):
        main = (Log().command("spec", "002")
                .tool("Agent", {"subagent_type": "spec-reviewer"}, "BLOCKER plan x\nVERDICT: changes needed",
                      extra={"agentId": "a1"})
                .tool("SendMessage", {"to": "a1", "message": "Round 2"}, '{"success":true}')
                .notify("a1", "t2", "All fixed.\nVERDICT: ready")
                .notify("zz", "t9", "VERDICT: ready")).write(self.tmp)
        sub = Log()
        sub.t = 120  # its messages start at minute 3, with the first report
        sub = (sub.spend("x1", 1, 10, 100, 5)   # round 1, by its first report
               .spend("x2", 2, 20, 200, 7).spend("x3", 2, 20, 200, 7))  # round 2, after it
        (self.tmp / "s1" / "subagents").mkdir(parents=True)
        p = sub.write(self.tmp / "s1" / "subagents").rename(self.tmp / "s1" / "subagents" / "agent-a1.jsonl")
        p.with_name("agent-a1.meta.json").write_text('{"agentType": "spec-reviewer", "toolUseId": "t1"}')
        reviews = [e for e in tr.extract(main) if e["event"] == "review"]
        self.assertEqual([(e["agent"], e["round"], e["verdict"], e["blockers"]) for e in reviews],
                         [("spec-reviewer", 1, "changes needed", {"plan": 1}), ("spec-reviewer", 2, "ready", {})])
        self.assertEqual([e["tokens"]["output"] for e in reviews], [5, 14])

    def test_quoted_and_failed_commands_are_not_events(self):
        log = (Log().command("build", "7")
               .say("The plan's Context has a line like **Size:** small — x, and I'll write Red: lines later, "
                    "and a Finding: line if needed.")
               .tool("Edit", {**PLAN_EDIT, "file_path": "/p/specs/001-slugs/spec.md"}, "ok"))
        self.assertEqual([e["event"] for e in self.events(log)], ["skill.run"])

    def test_claude_codes_refusals(self):
        for text in ["This command requires approval",
                     "This Bash command contains multiple operations. The following parts require approval: a, b",
                     "A variable in this command can't be checked before it runs",
                     "Permission to use Bash has been denied. IMPORTANT: ..."]:
            self.assertTrue(tr.DENIED.search(text), text)
        self.assertFalse(tr.DENIED.search("HTTP 403: Resource not accessible (no permission)"))

    def test_a_session_without_a_pdlc_skill_has_no_events(self):
        log = Log().say("Size: small — chat").bash("ls", "x", error=True)
        self.assertEqual(self.events(log), [])

    def test_several_skills_in_one_session(self):
        ev = self.events(build(spec_small(Log())))
        runs = [(e["skill"], e["minutes"]) for e in ev if e["event"] == "skill.run"]
        self.assertEqual(runs, [("spec", 13.0), ("build", 29.0)])
        self.assertEqual([e["skill"] for e in ev if e["event"] == "pr.opened"], ["spec", "build"])

    def test_subagents_blocked_calls_and_scripts(self):
        main = Log().command("spec", "001 x").write(self.tmp)
        sub = Log(sid="s1").bash("rm -rf x", "Permission to use Bash has been denied", error=True)
        (self.tmp / "s1" / "subagents").mkdir(parents=True)
        p = sub.write(self.tmp / "s1" / "subagents")
        p.rename(p.with_name("agent-a1.jsonl"))
        (p.with_name("agent-a1.meta.json")).write_text('{"agentType": "spec-reviewer"}')
        ev = tr.extract(main)
        self.assertEqual([(e["event"], e.get("agent")) for e in ev], [("skill.run", None), ("blocked", "spec-reviewer")])


def tokens_log(folder):
    """/spec with one reviewer subagent, then /build, in one session; message m1 and x1 logged twice."""
    main = (Log().command("spec", "001").spend("m1", 10, 100, 1000, 50).spend("m1", 10, 100, 1000, 50)
            .tool("Agent", {"subagent_type": "spec-reviewer"}, "VERDICT: ready")
            .command("build", "001").spend("m2", 1, 0, 0, 5)).write(folder)
    sub = Log().spend("x1", 2, 20, 200, 7).spend("x1", 2, 20, 200, 7).spend("x2", 1, 0, 0, 3)
    (Path(folder) / "s1" / "subagents").mkdir(parents=True)
    p = sub.write(Path(folder) / "s1" / "subagents")
    p = p.rename(p.with_name("agent-a1.jsonl"))
    p.with_name("agent-a1.meta.json").write_text('{"agentType": "spec-reviewer", "toolUseId": "t1"}')
    return main


class Tokens(unittest.TestCase):
    def test_each_message_counts_once_and_a_reviewers_tokens_go_to_its_review_and_run(self):
        ev = tr.extract(tokens_log(tempfile.mkdtemp()))
        spec, review, build = [e for e in ev if e["event"] in ("skill.run", "review")]
        self.assertEqual(review["tokens"], {"input": 3, "cache_write": 20, "cache_read": 200, "output": 10})
        self.assertEqual(spec["tokens"], {"input": 13, "cache_write": 120, "cache_read": 1200, "output": 60})
        self.assertEqual(build["tokens"], {"input": 1, "cache_write": 0, "cache_read": 0, "output": 5})

    def test_summary_gives_tokens_per_run_and_per_review_round(self):
        text = tr.summary(tr.extract(tokens_log(tempfile.mkdtemp())))
        self.assertIn("- /spec: 60 output, 133 input, 1.2k cache reads per run (1 run)", text)
        self.assertIn("- spec-reviewer: 10 output, 23 input, 200 cache reads per round (1 round)", text)

    def test_a_sessions_tokens_include_its_subagents(self):
        self.assertEqual(tr.tokens(tokens_log(tempfile.mkdtemp())),
                         {"input": 14, "cache_write": 120, "cache_read": 1200, "output": 65})
        self.assertIsNone(tr.tokens(Log().command("spec").write(tempfile.mkdtemp())))

    def test_a_trace_without_tokens_says_so(self):
        text = tr.summary(tr.extract(spec_small(Log()).write(tempfile.mkdtemp())))
        self.assertIn("**Tokens**", text)
        self.assertIn("- not recorded", text)


class SkillLines(unittest.TestCase):
    def test_builds_example_lines_are_read_as_their_events(self):
        text = (SCRIPT.parents[2] / "build" / "SKILL.md").read_text()
        lines = re.findall(r"`((?:Red|Green|Workaround|Finding): [^`]+)`", text)
        log = Log().command("build", "7")
        for line in lines:
            log.plan(line) if line.startswith(("Red", "Green")) else log.say(line)
        ev = tr.extract(log.write(tempfile.mkdtemp()))
        self.assertEqual([e["event"] for e in ev[1:]],
                         ["test.red", "test.red", "test.passed-at-once", "test.green", "finding", "workaround"], lines)
        self.assertEqual((ev[1]["criterion"], ev[1]["test"]), ("AC3", "test_ac3_rejects_empty_title"))
        self.assertEqual((ev[2]["criterion"], ev[2]["test"]), ("AC3", "3 test_ac3_* tests"))


    def test_a_red_line_for_several_tests_at_once(self):
        log = Log().command("build", "2").plan("Red: (G2) 4 `test_g2_*` tests fail: no ValueError raised\n"
                                                "  - Red: (AC2) test_ac2_x fail: no Extension added")
        ev = tr.extract(log.write(tempfile.mkdtemp()))
        self.assertEqual([(e["event"], e["criterion"], e["test"], e["reason"]) for e in ev[1:]],
                         [("test.red", "G2", "4 `test_g2_*` tests", "no ValueError raised"),
                          ("test.red", "AC2", "test_ac2_x", "no Extension added")])


class TraceFile(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.trace = self.tmp / ".ai-pdlc" / "trace.jsonl"

    def test_record_replaces_a_sessions_events(self):
        log = spec_small(Log()).write(self.tmp)
        self.assertEqual(tr.record(log, self.trace), 7)
        tr.record(Log(sid="s2").command("retro").write(self.tmp), self.trace)
        self.assertEqual(tr.record(log, self.trace), 7)
        self.assertEqual(len(tr.read(self.trace)), 8)

    def test_hook_writes_to_the_projects_trace_and_never_fails(self):
        log = spec_small(Log(cwd=str(self.tmp))).write(self.tmp)
        hook = json.dumps({"session_id": "s1", "transcript_path": str(log), "cwd": str(self.tmp)})
        r = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=hook, text=True, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(tr.read(self.trace)), 7)
        other = self.tmp / "other"
        other.mkdir()
        log2 = spec_small(Log(sid="s2", cwd=str(other))).write(self.tmp)
        hook2 = json.dumps({"session_id": "s2", "transcript_path": str(log2), "cwd": str(other)})
        r = subprocess.run([sys.executable, str(SCRIPT), "hook"], input=hook2, text=True, capture_output=True,
                           env={**os.environ, "AI_PDLC_TRACE": "off"})
        self.assertEqual(r.returncode, 0)
        self.assertFalse((other / ".ai-pdlc").exists())  # one developer opted out
        r = subprocess.run([sys.executable, str(SCRIPT), "hook"], input="not json", text=True, capture_output=True,
                           cwd=self.tmp)
        self.assertEqual(r.returncode, 0)
        self.assertIn("trace.py hook:", (self.tmp / ".ai-pdlc" / "trace.log").read_text())


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def check(self, log):
        return tr.check(tr.extract(log.write(self.tmp)))

    def test_a_complete_small_spec_and_build_pass(self):
        results = self.check(build(spec_small(Log())))
        self.assertEqual([(r["skill"], r["path"], r["missing"]) for r in results],
                         [("spec", "small", []), ("build", "any", ["green without a failing test first: AC4"])])

    def test_missing_events_are_not_checked_not_passed(self):
        log = Log().command("spec", "001 x").say("Size: small — AC2").bash(
            "git commit -qm 'Spec 001: x' -m 'Plan: specs/plans/001-x.md'", "")
        (r,) = self.check(log)
        self.assertEqual(r["missing"], ["size.measured", "review"])

    def test_the_path_follows_a_switch(self):
        log = (Log().command("spec", "001 x").say("Size: small — one")
               .bash("python3 .claude/skills/spec/scripts/check_specs.py --size", "SIZE full")
               .say("Size: full (was small) — grew"))
        (r,) = self.check(log)
        self.assertEqual(r["path"], "full")
        self.assertEqual(r["missing"], ["review", "plan.committed"])

    def test_a_late_step_is_reported_once(self):
        log = (Log().command("spec", "001 x")
               .bash("python3 .claude/skills/spec/scripts/check_specs.py --size", "SIZE small")
               .tool("Agent", {"subagent_type": "spec-reviewer"}, "VERDICT: ready")
               .bash("git commit -qm 'Spec 001: x' -m 'Plan: specs/plans/001-x.md'", "").say("Size: small — one"))
        (r,) = self.check(log)
        self.assertEqual(r["missing"], ["out of order: size.measured before size.stated"])

    def test_a_wording_change_ends_with_its_pull_request(self):
        log = (Log().command("spec", "001 typo").say("Size: wording — a typo")
               .bash("python3 .claude/skills/spec/scripts/check_specs.py --size", "SIZE wording")
               .say("Pull request: https://github.com/o/r/pull/4"))
        (r,) = self.check(log)
        self.assertEqual(r["missing"], [])

    def test_a_wording_change_without_pull_requests_needs_none(self):
        log = (Log().command("spec", "001 typo").say("Size: wording — a typo")
               .bash("python3 .claude/skills/spec/scripts/check_specs.py --size", "SIZE wording")
               .say("Pushed spec/001-typo for you to merge."))
        (r,) = self.check(log)
        self.assertEqual(r["missing"], [])

    def test_idea_at_any_size(self):
        (r,) = self.check(Log().command("idea", "x").say("Size: small — one criterion; use /spec 001"))
        self.assertEqual(r["missing"], [])

    def test_without_a_size_line_the_path_is_unknown(self):
        log = Log().command("spec", "001 x").bash("git commit -qm 'Spec 001: x' -m 'Plan: specs/plans/001-x.md'", "")
        (r,) = self.check(log)
        self.assertEqual((r["path"], r["missing"]), ("?", ["size.stated, so the path is unknown"]))

    def test_long_arguments_are_cut(self):
        (run,) = tr.extract(Log().command("spec", "001 " + "x" * 200).write(self.tmp))
        self.assertEqual(len(run["arguments"]), 60)

    def test_order(self):
        log = (Log().command("spec", "001 x").say("Size: small — one")
               .tool("Agent", {"subagent_type": "spec-reviewer"}, "VERDICT: ready")
               .bash("python3 .claude/skills/spec/scripts/check_specs.py --size", "SIZE small")
               .bash("git commit -qm 'Spec 001: x' -m 'Plan: specs/plans/001-x.md'", ""))
        (r,) = self.check(log)
        self.assertEqual(r["missing"], ["out of order: review before size.measured"])

    def test_check_only_the_sessions_given(self):
        trace = self.tmp / "t.jsonl"
        tr.record(spec_small(Log(sid="a")).write(self.tmp), trace)
        tr.record(Log(sid="b").command("spec", "002").write(self.tmp), trace)
        out = io.StringIO()
        with redirect_stdout(out):
            rc = tr.main(["trace.py", "check", "--trace", str(trace), "--session", "a"])
        self.assertEqual((rc, out.getvalue().count("\n")), (0, 1))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(tr.main(["trace.py", "check", "--trace", str(trace), "--session", "a", "--session", "b"]), 1)

    def test_required_events_come_from_events_md(self):
        req = tr.required()
        self.assertEqual(req[("small", "spec")]["steps"],
                         [["skill.run"], ["size.stated"], ["size.measured"], ["review"], ["plan.committed"]])
        self.assertEqual(req[("any", "build")]["steps"][-2:], [["review"], ["build.recorded"]])
        self.assertEqual(req[("any", "build")]["per task"],
                         [["test.red", "test.passed-at-once"], ["test.green"], ["task.ticked"]])


class PassedAtOnce(unittest.TestCase):
    def test_a_break_that_made_it_fail_is_recorded(self):
        tmp = Path(tempfile.mkdtemp())
        log = (Log().command("build", "001")
               .plan("Red: (AC3) test_ac3 passed at once — AC2's check covers it; fails with that check removed")
               .plan("Red: (AC4) test_ac4 passed at once — AC2's check covers it")
               .plan("Red: (AC5) test_ac5_a and test_ac5_b passed at once — AC2 covers them; both fail with it removed"))
        ev = [e for e in tr.extract(log.write(tmp)) if e["event"] == "test.passed-at-once"]
        self.assertEqual([(e["criterion"], e["broken"]) for e in ev], [("AC3", True), ("AC4", False), ("AC5", True)])


class PlanLines(unittest.TestCase):
    """The trace reads Red: and Green: lines from /build's edits to its plan, not from chat."""

    def events(self, log):
        return [e for e in tr.extract(log.write(tempfile.mkdtemp())) if e["event"].startswith("test.")]

    def test_a_line_said_in_chat_only_is_not_read(self):
        self.assertEqual(self.events(Log().command("build", "1").say("Red: (AC2) test_x fails: boom")), [])

    def test_only_the_lines_an_edit_adds_are_read(self):
        log = Log().command("build", "1").tool("Edit", {
            "file_path": "/p/specs/plans/001-x.md",
            "old_string": "- [ ] (AC2) x\n  - Red: (AC2) test_x fails: boom",
            "new_string": "- [x] (AC2) x\n  - Red: (AC2) test_x fails: boom\n  - Green: (AC2) test_x"}, "ok")
        self.assertEqual([e["event"] for e in self.events(log)], ["test.green"])

    def test_an_edit_to_another_file_is_not_read(self):
        log = Log().command("build", "1").tool("Edit", {
            "file_path": "/p/notes.md", "old_string": "a", "new_string": "  - Red: (AC2) test_x fails: boom"}, "ok")
        self.assertEqual(self.events(log), [])

    def test_prose_after_a_green_line_is_dropped(self):
        log = Log().command("build", "1").plan("Green: (G3) 6 test_g3_* tests. Next, the break for the test that passed at once")
        (e,) = self.events(log)
        self.assertEqual((e["criterion"], e["test"]), ("G3", "6 test_g3_* tests"))


class Summary(unittest.TestCase):
    def test_summary_counts_what_retro_needs(self):
        tmp = Path(tempfile.mkdtemp())
        ev = tr.extract(build(spec_small(Log())).write(tmp))
        text = tr.summary(ev)
        for line in ["- /spec: 1 run, 13 min", "- /build: 1 run, 29 min",
                     "- Stated size matched the measure: 1 of 1",
                     "- spec-reviewer: 1 run, 2 rounds; BLOCKERs: size ×1",
                     "- acceptance-reviewer: 1 run, 1 round; BLOCKERs: none",
                     "- Tests seen failing before passing: 1 of 3; passed at once: 1 (seen failing with the code broken: 0); never seen failing: 1",
                     "- gh pr edit was refused → edited the body with gh api",
                     "- Blocked tool calls: 1", "- Scripts written on the fly: fix.py",
                     "- /build 001: green without a failing test first: AC4",
                     "- Findings noted: 1; filed: 0", "- Plans committed: 1; builds recorded: 1",
                     "- spec/001-empty-title: /spec, /build"]:
            self.assertIn(line, text)

    def test_since(self):
        tmp = Path(tempfile.mkdtemp())
        ev = tr.extract(spec_small(Log()).write(tmp))
        self.assertIn("No PDLC skill runs", tr.summary(ev, since="2026-12-20"))
        out = io.StringIO()
        trace = tmp / "t.jsonl"
        trace.write_text("".join(json.dumps(e) + "\n" for e in ev))
        with redirect_stdout(out):
            tr.main(["trace.py", "summary", "--trace", str(trace), "--since", "2026-12-19"])
        self.assertIn("- /spec: 1 run", out.getvalue())


if __name__ == "__main__":
    unittest.main()
