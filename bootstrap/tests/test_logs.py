"""Tests for tests/logs.py: deriving an e2e run's trace from Claude Code's
session logs, and summarising it.

Run: python3 -m unittest discover -s tests -p 'test_*.py'
"""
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import logs as tr  # noqa: E402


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
            .say("I'll draft the change.")
            .bash("python3 .claude/skills/spec/scripts/check_specs.py", "0 error(s), 0 warning(s)")
            .tool("Agent", {"subagent_type": "spec-reviewer", "prompt": "Review"},
                  "BLOCKER plan 001-empty-title.md:9 no file named → name it\nSUGGESTION language spec.md:3 x → y\nVERDICT: changes needed")
            .tool("Agent", {"subagent_type": "spec-reviewer", "prompt": "Review again"}, "VERDICT: ready")
            .bash("git add specs && git commit -q -F - <<'EOF'\nSpec 001: empty titles raise\n\n"
                  "Spec review: 2 rounds, ready (BLOCKERs: plan ×1)\nPlan: specs/plans/001-empty-title.md\nEOF",
                  "")
            .bash("gh pr create --draft --title x --body y", "https://github.com/o/r/pull/9"))


PLAN_EDIT = {"file_path": "/p/specs/plans/001-empty-title.md", "old_string": "- [ ] (AC2) Change", "new_string": "- [x] (AC2) Change"}
RECORD = ("Build 001: empty titles raise\n\nReview: 1 round, ready\n"
          "Plan: removed specs/plans/001-empty-title.md\n")


def build(log):
    return (log.command("build", "001")
            .tool("Edit", PLAN_EDIT, "ok")
            .bash("git commit -qam 'AC2: raise on empty titles' -m 'ticks specs/plans/001-empty-title.md'", "")
            .bash("gh pr edit 9 --body x", "This command requires approval", error=True)
            .tool("Write", {"file_path": "/tmp/fix.py", "content": "x"}, "ok")
            .tool("Agent", {"subagent_type": "acceptance-reviewer", "prompt": "Review"}, "VERDICT: ready")
            .tool("Write", {"file_path": "/tmp/record.txt", "content": RECORD}, "ok")
            .bash("git rm -q specs/plans/001-empty-title.md && git commit -q -F /tmp/record.txt", "")
            .bash("gh pr ready 9", ""))


class Extract(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def events(self, log):
        return tr.extract(log.write(self.tmp))

    def test_spec_session(self):
        ev = self.events(spec_small(Log()))
        self.assertEqual([e["event"] for e in ev],
                         ["skill.run", "review", "review", "plan.committed"])
        run, r1, r2, plan = ev
        self.assertEqual((run["skill"], run["arguments"], run["minutes"]), ("spec", "001 empty titles raise", 11.0))
        self.assertEqual(run["branch"], "spec/001-empty-title")
        self.assertEqual((r1["agent"], r1["round"], r1["verdict"], r1["blockers"]),
                         ("spec-reviewer", 1, "changes needed", {"plan": 1}))
        self.assertEqual((r2["round"], r2["verdict"], r2["blockers"]), (2, "ready", {}))
        self.assertEqual(plan["plan"], "specs/plans/001-empty-title.md")
        self.assertTrue(all(e["session"] == "s1" and e["skill"] == "spec" for e in ev))

    def test_build_session(self):
        ev = self.events(build(Log()))
        names = [e["event"] for e in ev]
        self.assertEqual(names, ["skill.run", "task.ticked", "blocked", "script.written",
                                 "review", "build.recorded"])
        self.assertEqual((ev[1]["plan"], ev[1]["boxes"]), ("specs/plans/001-empty-title.md", 1))
        self.assertEqual((ev[2]["tool"], ev[2]["command"]), ("Bash", "gh pr edit 9 --body x"))
        self.assertEqual(ev[3]["file"], "fix.py")
        self.assertEqual((ev[4]["agent"], ev[4]["verdict"]), ("acceptance-reviewer", "ready"))
        self.assertEqual(ev[5]["plan"], "specs/plans/001-empty-title.md")

    def test_a_session_with_no_command_counts_only_when_told_it_is_a_change(self):
        log = (Log().say("I'll read the specs.")
               .tool("Agent", {"subagent_type": "acceptance-reviewer", "prompt": "Review"}, "VERDICT: ready")
               .bash("git push", "rejected", error=True))
        path = log.write(self.tmp)
        self.assertEqual(tr.extract(path), [])
        ev = tr.extract(path, plain="change")
        self.assertEqual([(e["event"], e["skill"]) for e in ev],
                         [("skill.run", "change"), ("review", "change"), ("command.failed", "change")])
        self.assertEqual((ev[0]["minutes"], ev[1]["agent"], ev[1]["round"]), (4.0, "acceptance-reviewer", 1))
        text = tr.summary(ev)
        self.assertIn("a change in plain words: 1 run", text)
        self.assertNotIn("/change", text)
        # A session that did run a command keeps its own name.
        self.assertEqual(tr.extract(build(Log(sid="s2")).write(self.tmp), plain="change")[0]["skill"], "build")

    def test_gh_commands_and_filed_lines_are_not_events(self):
        log = (Log().command("retro", "001")
               .bash("gh issue create --title x", "https://github.com/o/r/issues/3")
               .bash("gh pr create --title x", "https://github.com/o/r/pull/4")
               .say("Filed: https://github.com/o/r/issues/12\nPull request: https://github.com/o/r/pull/4"))
        self.assertEqual([e["event"] for e in self.events(log)], ["skill.run"])

    def test_a_commit_without_a_plan_line_or_that_failed_is_not_a_record(self):
        log = (Log().command("spec", "001 x")
               .bash("git commit -qm 'Spec 001: x' -m 'Plan: specs/plans/001-x.md'", "nothing to commit", error=True)
               .bash("git commit -qm 'Spec 001: wording'", "")
               .bash("git log --grep 'Plan: specs/plans/001-x.md'", "abc Spec 001"))
        self.assertEqual([e["event"] for e in self.events(log)], ["skill.run", "command.failed"])
        self.assertEqual(self.events(log)[1]["command"], "git commit")

    def test_a_blocker_rule_with_a_location_counts_as_its_rule(self):
        log = Log().command("spec", "001").tool("Agent", {"subagent_type": "spec-reviewer"},
                                               "BLOCKER `issue:Tasks` no task for AC2\nVERDICT: changes needed")
        self.assertEqual(self.events(log)[1]["blockers"], {"issue": 1})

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

    def background(self, sid, report):
        """A session whose reviewer runs in the background, and that agent's log if it reported."""
        main = (Log(sid).command("build", "002")
                .tool("Agent", {"subagent_type": "acceptance-reviewer"}, "Async agent launched successfully.",
                      extra={"isAsync": True, "agentId": "a1"}))
        if report:
            main.t += 120
            main.notify("a1", "t1", 'The report is in the message from "a1" (its SubagentHandback call).')
        main = main.write(self.tmp)
        sub = Log()
        sub.t = 180
        sub.spend("x1", 1, 10, 100, 5)
        if report:
            sub.tool("SubagentHandback", {"message": report}, "ok")
        folder = self.tmp / sid / "subagents"
        folder.mkdir(parents=True)
        sub.write(folder).rename(folder / "agent-a1.jsonl")
        (folder / "agent-a1.meta.json").write_text('{"agentType": "acceptance-reviewer", "toolUseId": "t1"}')
        return tr.extract(main)

    def test_a_background_reviewers_report_is_read_from_its_own_log(self):
        events = self.background("s1", "BLOCKER proof x\nBLOCKER proof y\nVERDICT: changes needed")
        reviews = [e for e in events if e["event"] == "review"]
        self.assertEqual([(e["agent"], e["round"], e["verdict"], e["blockers"], e["tokens"]["output"]) for e in reviews],
                         [("acceptance-reviewer", 1, "changes needed", {"proof": 2}, 5)])
        self.assertFalse([k for e in events for k in e if k.startswith("_")])

    def test_a_review_without_a_report_isnt_called_clean(self):
        events = self.background("s2", None)
        self.assertEqual([e["verdict"] for e in events if e["event"] == "review"], [None])
        self.assertIn("1 round; BLOCKERs: unknown; no verdict found in 1", tr.summary(events))

    def test_waiting_for_the_user_isnt_work(self):
        log = Log().command("spec", "001").say("Which one?")  # minutes 1 and 2
        log.t += 600
        log._add("user", "the first")  # 11 minutes later
        log.tool("AskUserQuestion", {}, "yes")  # asked after 1 minute, answered after 1
        log.bash("ls", "x")
        run = self.events(log)[0]
        self.assertEqual((run["minutes"], run["waited"]), (4.0, 12.0))

    def test_quoted_and_failed_commands_are_not_events(self):
        log = (Log().command("build", "7")
               .say("The plan's Context has a line like **Goal:** x, and I'll write Finding: lines later, "
                    "and a Finding: line if needed.")
               .tool("Edit", {**PLAN_EDIT, "file_path": "/p/specs/001-slugs/spec.md"}, "ok"))
        self.assertEqual([e["event"] for e in self.events(log)], ["skill.run"])

    def test_claude_codes_refusals(self):
        for text in ["This command requires approval",
                     "cp with flags requires manual approval to ensure path safety.",
                     "This Bash command contains multiple operations. The following parts require approval: a, b",
                     "A variable in this command can't be checked before it runs",
                     "Permission to use Bash has been denied. IMPORTANT: ..."]:
            self.assertTrue(tr.DENIED.search(text), text)
        self.assertFalse(tr.DENIED.search("HTTP 403: Resource not accessible (no permission)"))

    def test_a_session_without_a_pdlc_skill_has_no_events(self):
        log = Log().say("Finding: chat").bash("ls", "x", error=True)
        self.assertEqual(self.events(log), [])

    def test_several_skills_in_one_session(self):
        ev = self.events(build(spec_small(Log())))
        runs = [(e["skill"], e["minutes"]) for e in ev if e["event"] == "skill.run"]
        self.assertEqual(runs, [("spec", 11.0), ("build", 16.0)])

    def test_subagents_blocked_calls_and_scripts(self):
        main = Log().command("spec", "001 x").write(self.tmp)
        sub = Log(sid="s1").bash("rm -rf x", "Permission to use Bash has been denied", error=True)
        (self.tmp / "s1" / "subagents").mkdir(parents=True)
        p = sub.write(self.tmp / "s1" / "subagents")
        p.rename(p.with_name("agent-a1.jsonl"))
        (p.with_name("agent-a1.meta.json")).write_text('{"agentType": "spec-reviewer"}')
        ev = tr.extract(main)
        self.assertEqual([(e["event"], e.get("agent")) for e in ev], [("skill.run", None), ("blocked", "spec-reviewer")])

    def test_incidents_count_a_subagents_blocked_call(self):
        # e2e run 6c34051: a spec-reviewer's python3 -c was denied and the blocked-call check passed.
        main = Log().command("spec", "001 x").write(self.tmp)
        sub = Log(sid="s1").bash("python3 -c 'print(1)'", "Permission to use Bash has been denied", error=True)
        (self.tmp / "s1" / "subagents").mkdir(parents=True)
        p = sub.write(self.tmp / "s1" / "subagents")
        p.rename(p.with_name("agent-a1.jsonl"))
        (p.with_name("agent-a1.meta.json")).write_text('{"agentType": "spec-reviewer"}')
        self.assertEqual(tr.incidents(main)["blocked"], ["spec-reviewer Bash: python3 -c 'print(1)'"])


class FilesRead(unittest.TestCase):
    """What each Read returned: the file and its size, never its contents."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def session(self):
        main = (Log().command("spec", "new idea")
                .tool("Read", {"file_path": "/p/specs/001-slugs/spec.md"}, "x" * 300)
                .tool("Read", {"file_path": "/p/specs/glossary.md", "offset": 1, "limit": 5}, "y" * 40)
                .tool("Read", {"file_path": "/elsewhere/notes.md"}, "z" * 7)
                .tool("Read", {"file_path": "/p/missing.md"}, "File does not exist.", error=True)
                .write(self.tmp))
        sub = Log(sid="s1").tool("Read", {"file_path": "/p/specs/001-slugs/spec.md"}, "x" * 300)
        (self.tmp / "s1" / "subagents").mkdir(parents=True)
        f = sub.write(self.tmp / "s1" / "subagents")
        f.rename(f.with_name("agent-a1.jsonl"))
        (f.with_name("agent-a1.meta.json")).write_text('{"agentType": "spec-reviewer"}')
        return main

    def test_each_read_is_an_event_with_its_file_and_size(self):
        reads = [e for e in tr.extract(self.session()) if e["event"] == "file.read"]
        self.assertCountEqual([(e["file"], e["chars"], e.get("partial"), e.get("agent")) for e in reads], [
            ("specs/001-slugs/spec.md", 300, None, None),
            ("specs/glossary.md", 40, True, None),
            ("outside the project: notes.md", 7, None, None),
            ("specs/001-slugs/spec.md", 300, None, "spec-reviewer"),
        ])

    def test_the_summary_lists_the_files_read_most(self):
        text = tr.summary(tr.extract(self.session()))
        section = text.split("**Files read**", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(section.splitlines()[1:], [
            "- 647 chars in 4 reads, 1 of them partial (offset or limit)",
            "- specs/001-slugs/spec.md: 2 reads, 600 chars (/spec 1, spec-reviewer 1)",
            "- specs/glossary.md: 1 read, 40 chars, 1 partial (/spec 1)",
            "- outside the project: notes.md: 1 read, 7 chars (/spec 1)",
        ])

    def test_a_run_without_reads_says_so(self):
        self.assertRegex(tr.summary(tr.extract(spec_small(Log()).write(self.tmp))), r"\*\*Files read\*\*.*\n- none\n")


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


def tick(log, line):
    """/build ticks one line of the plan."""
    return log.tool("Edit", {"file_path": "/p/specs/plans/001-empty-title.md", "old_string": f"- [ ] {line}",
                             "new_string": f"- [x] {line}"}, "ok")


class TaskCosts(unittest.TestCase):
    """What each of /build's tasks took: from the previous tick, or the start, to its own."""

    def test_minutes_and_tokens_per_task_then_the_rest(self):
        folder = tempfile.mkdtemp()
        log = Log().command("build", "001").spend("m1", 10, 0, 100, 20)
        tick(log, "(AC2) Change the AC2 test").spend("m2", 1, 0, 0, 5).spend("m2", 1, 0, 0, 5).spend("m3", 1, 0, 0, 7)
        tick(log, "(AC3, AC4) (added) A Title of spaces").spend("m4", 2, 0, 0, 30)
        tick(log, "Every task above is ticked").spend("m5", 0, 0, 0, 1)
        tasks = tr.task_costs(log.write(folder))
        self.assertEqual([(t["task"], t["minutes"], t["tokens"]["output"]) for t in tasks],
                         [("AC2", 3.0, 20), ("AC3+AC4", 5.0, 12), ("after the tasks", 4.0, 31)])

    def test_a_reviewers_tokens_count_where_they_were_spent(self):
        folder = tempfile.mkdtemp()
        log = Log().command("build", "001")
        tick(log, "(AC2) Change").spend("m1", 0, 0, 0, 1)
        p = log.write(folder)
        (Path(folder) / "s1" / "subagents").mkdir(parents=True)
        sub = Log().spend("x1", 0, 0, 0, 100)  # 10:01, before the tick at 10:03
        sub.write(Path(folder) / "s1" / "subagents").rename(Path(folder) / "s1" / "subagents" / "agent-a1.jsonl")
        self.assertEqual([(t["task"], t["tokens"]["output"]) for t in tr.task_costs(p)],
                         [("AC2", 100), ("after the tasks", 1)])

    def test_a_task_keeps_its_capability_number_and_range(self):
        # shared-component on 4c7c67a: (001 AC1–AC5) showed as AC1+AC5.
        folder = tempfile.mkdtemp()
        log = Log().command("build", "002")
        tick(log, "(001 AC1–AC5) Move 001 onto the component").spend("m1", 0, 0, 0, 1)
        tick(log, "(AC1, AC4 and AC5) Use the 60 cap").spend("m2", 0, 0, 0, 1)
        self.assertEqual([t["task"] for t in tr.task_costs(log.write(folder))],
                         ["001 AC1–AC5", "AC1+AC4+AC5", "after the tasks"])

    def test_a_session_with_no_tasks_ticked_has_none(self):
        self.assertEqual(tr.task_costs(spec_small(Log()).write(tempfile.mkdtemp())), [])


class TraceFile(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.trace = self.tmp / ".ai-pdlc" / "trace.jsonl"

    def test_record_replaces_a_sessions_events(self):
        log = spec_small(Log()).write(self.tmp)
        self.assertEqual(tr.record(log, self.trace), 4)
        tr.record(Log(sid="s2").command("retro").write(self.tmp), self.trace)
        self.assertEqual(tr.record(log, self.trace), 4)
        self.assertEqual(len(tr.read(self.trace)), 5)

class Summary(unittest.TestCase):
    def test_summary_counts_what_retro_needs(self):
        tmp = Path(tempfile.mkdtemp())
        ev = tr.extract(build(spec_small(Log())).write(tmp))
        text = tr.summary(ev)
        for line in ["- /spec: 1 run, 11 min, and 1 min waiting for the user", "- /build: 1 run, 16 min",
                     "- spec-reviewer: 1 run, 2 rounds; BLOCKERs: plan ×1",
                     "- acceptance-reviewer: 1 run, 1 round; BLOCKERs: none",
                     "- Blocked tool calls: 1", "- Scripts written on the fly: fix.py",
                     "- Plans committed: 1; builds recorded: 1",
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
