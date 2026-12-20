# Proposal: /retro reviews each change when its pull request opens, from its records and its session logs

Status: agreed and built, 2026-12-20; not yet confirmed by an e2e run. The four decisions below are
decided; the rest of the proposal follows from them.

## Problem

`/retro` runs once a round of work on a capability is merged, in whatever session the
user starts. It reads only git: the size and review lines of `/spec`'s commits, and the
review, test-first counts and findings in `/build`'s records. Three things follow:

- **It can't see effort.** How long each task took, how many tokens it used, which
  commands were blocked, which scripts were written on the fly: all of it is in the
  sessions' logs, which only the test harness reads (`tests/logs.py`). A project using
  the package never sees it, and the harness only sees its own scenarios.
- **It comes late.** Findings wait for the end of the round to be filed, and the
  session logs the round left may be gone by then (Claude Code deletes old ones, 30
  days by default) or on another machine.
- **It is one more branch and pull request.** The retro goes on `retro/NNN-<date>`, a
  pull request of its own, after the change's own pull request has merged.

## Proposal

1. **When: once per change, as `/build`'s last step, once it has opened the change's
   pull request** (without pull requests, once it has pushed the record):
   - `/build` asks the user the two questions, what went well and what was painful. The
     user may skip them.
   - `/build` starts a read-only `retro-reviewer` agent and gives it only the branch,
     the plan's path and the user's answers, word for word. The answers are the user's
     words, not `/build`'s reasoning, so they don't anchor the review, as the open
     findings `/spec` passes to the spec-reviewer don't. The agent reads the records,
     runs the script (3), and reports the retro's text, its proposals and the findings.
     It writes nothing.
   - `/build` writes the retro from the report (5), shows the findings and files them
     once the user agrees (7), and commits and pushes the retro on the branch.
   - If the agent can't be started, `/build` does the analysis itself from
     `.claude/agents/retro-reviewer.md` and says it wasn't independent, as for the other
     reviewers. `/retro NNN` stays as a command, to run all of this later on its own:
     after the agent failed, the user skipped it, or for an older change.
2. **What it reads: the change's records, and the change's session logs on this machine.**
   - The records, from the change's branch: the spec commit, each task's commit, the
     record commit, and the plan as it stood before `/build` deleted it.
   - The session logs: the sessions under `~/.claude/projects/<this repo's folder>/`
     whose entries name the change's branch (`gitBranch`), with their subagents' logs.
     These are the change's `/spec` and `/build` sessions.
3. **A packaged script reads the logs and prints counts only:**
   `.claude/skills/retro/scripts/session_stats.py <branch>`. Per skill run and per
   `/build` task: minutes and tokens. Per review round: the reviewer, its BLOCKER rules
   and verdict. Blocked commands: the command's first two words only (`git ls-tree`),
   never its arguments. Scripts written on the fly: file names only. It never prints file
   contents, prompts, messages or command output, because the retro is committed and
   others read it. If it finds no logs, or can't read them, it says so in one line and
   `/retro` works from the records alone.
4. **One reader.** The harness's `tests/logs.py` imports the package script for what they
   share (finding sessions, tokens, ticks, review rounds, blocked calls), so the e2e run
   tests the reader every time, and the two can't drift apart.
5. **Where it writes: `specs/NNN-slug/retros/<change>.md`, committed on the change's
   branch.** The retro joins the change's pull request and merges with it. There is no
   `retro/*` branch and no second pull request.
6. **The interview is optional.** When the user skips the two questions, the retro is
   written without answers, with "not answered" in those sections. The user can fill
   them in during the pull request.
7. **Findings are filed as now:** `/build` (or `/retro`, run on its own) shows the change's findings (the `Finding:`
   lines of the spec commit and the record, and what the session counts point to) in one
   list, and files them in one batch once the user agrees.
8. **Across changes:** a BLOCKER rule, a slow kind of task or a blocked command that
   recurs is read from the capability's earlier retros (the last few, not only the
   latest), since each now covers one change. That is where proposals to change a skill,
   rule or the constitution come from, as now.

## Decisions

1. **Decided 2026-12-20: yes, ship a session-log reader in the package.** Was: ship one? This reverses "the package installs no
   hook and keeps no trace", which `checks.py` guards. The reader adds no hook and writes
   no trace: it reads the logs only when `/retro` runs. The guard would change to "no
   hook, and the only log reader prints counts". Recommended: yes.
2. **Decided 2026-12-20: once per change.** Was: once per change, or still once per round? Per change makes `/retro` part of each
   pull request; a round's view comes from reading the earlier retros (proposal 8).
   Recommended: per change.
3. **Decided 2026-12-20: on the change's branch.** Was: commit the retro on the change's branch, or keep its own branch? On the change's
   branch, a retro proposal (a constitution edit, say) is reviewed with the change, and
   the reviewer of the pull request sees both. Recommended: the change's branch.
4. **Decided 2026-12-20: `/build` interviews the user, then a read-only `retro-reviewer`
   agent drafts the retro, and `/build` writes, files and commits it** (proposal 1). Was:
   suggest `/retro` in a new session, or start a subagent that can't interview. The agent
   follows `.claude/rules/package-agents.md`: one caller (`/build`, at its last step, or
   when the user explicitly asks), read-only, a fixed report format, a fallback, and a
   line in the principle **Independent review**. The cost is one more step in `/build`,
   whose session pays for the agent's tokens; the per-task report shows how much.

## Risks

- **The log format isn't documented.** A Claude Code update can change it. The script
  fails soft (one line saying what it couldn't read), the unit tests pin the fields it
  reads, and every e2e run exercises it.
- **Privacy.** The logs hold everything the session saw. Counts only, the first two
  words of a blocked command and file names only, nothing else; a unit test checks that
  no fixture's file contents, prompts or outputs appear in its output.
- **Missing logs.** A change built on another machine, or long ago, has none: the retro
  says so and uses the records. A session on the branch that wasn't `/spec` or `/build`
  (the user's own work on it) is counted under its own skill, or as "other".

## What changes

- `/build`: a last step after the pull request: the two questions, the `retro-reviewer`
  agent, writing the retro, filing the findings, the commit. The record stays as it is.
- `.apm/agents/retro-reviewer.agent.md`: what `/retro` judges today (records, recurring
  BLOCKER rules, sizes, test-first, findings, proposals for the constitution or the
  package), plus the script's counts; its report format; the checks `checks.py` makes of
  every agent; reviewer cases in `tests/reviewer/cases/`.
- `/retro`: the same steps run on their own for a change, with the agent: Gather (the
  branch's records, the script), Write (the file per change, on the branch), Commit (no
  `retro/*` branch), the interview made optional, the cross-change view from earlier
  retros.
- `.claude/skills/retro/scripts/session_stats.py`, its unit tests, and a permission rule
  for it in `permissions.py`.
- `tests/logs.py` imports the script; `tests/e2e.py`'s scenarios run `/retro` right after
  each `/build` instead of in `retro-001` and `retro-002`, and `retro-written` checks the
  change's branch.
- `checks.py`: the trace guard changes as in decision 1; contracts for the script's path
  and permission.
- The pdlc rule (when `/retro` runs; `retro-reviewer` under **Independent review**), the
  README and `e2e.md`.
