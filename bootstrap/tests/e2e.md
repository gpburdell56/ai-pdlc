# What a good e2e run looks like

`e2e.sh` runs headless Claude through the PDLC cycle on the test repo, as a chain of
scenarios. Each scenario is a file in [scenarios/](scenarios/): what is asked, why,
the size `/spec` must state, its time budget, the checks it needs and what to look
for when reading it. This file says what each check is for, how to read a run, and
what reading found.

A run passes when every check is `ok` and reading it finds nothing new. The script
only reports; it never fails a run. Write what reading found in the [Run log](#run-log).

`scenarios.py check` (run by `install.test.sh` and at the start of `e2e.sh`) makes
sure every scenario has its sections and valid fields, the full run is one chain, every
check a scenario lists exists in `e2e.sh`, and every check in `e2e.sh` has a row here.

## Scenarios

The full run, in order. Each starts from the state the one before it leaves; run one
alone with `SCENARIOS=<name>`, from the tag an earlier full run pushed.

| Scenario | What it represents | Size | Budget (min) |
|---|---|---|---|
| [bootstrap](scenarios/00-bootstrap.md) | Adopting the PDLC on an existing repo | | |
| [new-capability](scenarios/01-new-capability.md) | A capability that doesn't exist yet, idea to merged code | full | 8 |
| [full-change](scenarios/02-full-change.md) | A change that replaces a decision of a built capability | full | 8 |
| [wording](scenarios/03-wording.md) | A clearer sentence: no issue, no build | wording | 1 |
| [small](scenarios/04-small.md) | One criterion changed: the short path | small | 3.5 |
| [retro-001](scenarios/05-retro-001.md) | Looking back on a capability after changes of each size | | |
| [shared-component](scenarios/06-shared-component.md) | A second capability that overlaps the first, so a component is extracted | full | 12 |
| [retro-002](scenarios/07-retro-002.md) | Looking back on work that touched a component | | |

Scenarios outside the full run test one path each. Run them on their own, after a
full run has pushed the tag they start from:

| Scenario | What it represents | Size | Budget (min) |
|---|---|---|---|
| [stacked](scenarios/08-stacked.md) | Two changes to one capability, the second filed before the first is built | small | 7 |

Budgets are set by type of change; `/bootstrap` and `/retro` have none. Change one
only with a reason in the Run log: a budget raised to fit each slow run measures nothing.

## Checks

**Evidence** names the trace events a check reads (see `.apm/skills/retro/events.md`
and `docs/proposals/traces.md`), or the artifact or harness fact it reads instead;
`trace_coverage.py` checks that every event named exists and is produced.

Every scenario gets `main-unmoved`, `no-leftovers` and `trace-complete`, `trace-recorded` after the
bootstrap scenario, and `size` and `size-measured` when it sets a size;
the rest it lists under `checks`. Each runs right after its scenario and prints as
`<scenario>: <check>`.

| Check | What must hold | Why | Evidence |
|---|---|---|---|
| `main-unmoved` | `main` didn't move while a step ran. | The skills never merge; only the user does. | harness: `main`'s commit before and after each step |
| `trace-complete` | Every skill run in the scenario has the events its path requires in `.apm/skills/retro/events.md`, read from the run's trace (`trace.jsonl`, extracted from the saved session logs). What's missing is in `trace-check.txt`. | The trace is how any project checks that the process followed its own rules; a missing event means a step was skipped or a skill didn't state it. | `skill.run` and the Required events of each path |
| `trace-recorded` | The clone's own `.ai-pdlc/trace.jsonl` has every session of the scenario. | The `SessionEnd` hook `/bootstrap` installs is what keeps the trace in a real project. | artifact: the clone's `.ai-pdlc/trace.jsonl` |
| `no-leftovers` | No step left uncommitted changes. | Every skill commits its own files on a branch. | harness: `git status` after each step |
| `size` | The first size line in the scenario's `/spec` sessions (`Size: small — …`) names the scenario's size. Read from the session logs: the step output holds only the final message. | Each size has its own process, and the skills, not the request, must judge it. | `size.stated` |
| `size-measured` | `check_specs.py --size` ran, and measured no larger than the stated size, or `/spec` then wrote a new size line for the larger size (`Size: full (was small) — …`). | The stated size is a judgement; the measure on the diff catches a change that grew, and the larger process must follow. | `size.measured`, `size.switched` |
| `permission-rules` | `.claude/settings.json` has the package's allow and deny rules. | The steps after `/bootstrap` run on the rules the package ships, as a user's would. | artifact: `.claude/settings.json` |
| `new-capability-folder` | A new `specs/NNN-*` folder appeared. | A new capability gets its own spec, not a change to an old one. | artifact: the `specs/` folders |
| `issue-filed` | At least one issue was filed. | Every change with work to build is tracked. | `issue.filed` |
| `no-new-issue` | No issue was filed. | A wording change has nothing to build. | `issue.filed` (none) |
| `spec-sections` | Every capability spec has a User journey and an Implementation section. | The template's sections are filled in, not dropped. | artifact: the capability specs |
| `closed-by-merge` | Every closed issue was closed by a merged pull request. | Work reaches `main` only through a reviewed pull request. | artifact: closed issues and merged pull requests |
| `review-result` | Every closed issue's comments include a review result. | The acceptance-reviewer ran before the work was handed over. | artifact: closing comments; `review` |
| `process-lines` | Every closed issue's body has a filled-in **Spec review** line (`Spec review:** 1 rounds, …`), and its comments a **Process** line (`Process: 3 tasks; …`). | What the team's `/retro` reads on any machine, without anyone's trace. | artifact: issue bodies and closing comments |
| `workarounds` | Every closed issue's comments include a Workarounds line ("none" counts). | `/retro` reads what `/build` had to get around; compare it with the incident report. | artifact: closing comments; `workaround` |
| `stacks-on` | The newest issue's **Stacks on** line names a `spec/` branch. | A change filed before the one before it is built must stack on its branch, so they merge in order. | artifact: the newest issue's body |
| `reviewers-ran` | The scenario's `/spec` output mentions the spec-reviewer and its `/build` output the acceptance-reviewer. | The independent reviews ran, not a self-review. | `review` from each reviewer |
| `no-open-issues` | No issue is left open except findings. | Every planned task was built, merged and closed. | artifact: open issues |
| `retro-written` | A new retro file appeared under `specs/*/retros/`. | /retro writes its lessons down for a human to review. | artifact: the retro files |
| `component-shared` | A component spec lists 001 and 002 under Used by. | `/spec` extracted the shared part, unprompted, and it knows who depends on it. | artifact: the component specs |
| `component-label` | An issue is labelled `component:*`. | Work on a component is traceable to it. | artifact: issue labels |
| `glossary` | The glossary has more than two entries. | `/spec` records the domain's terms as it meets them. | artifact: `specs/glossary.md` |
| `tests-pass` | The sample project's tests pass at the end (printed as `run: tests-pass`). | /build must leave the suite green. | harness: the test run at the end |

The incident report (`e2e_timing.py --incidents`) adds these, and counts them with
the checks above in the history:

| Report line | What must hold | Why | Evidence |
|---|---|---|---|
| `no tool call was blocked` | No command was refused. | A blocked command costs a retry or a workaround, and a user would get the same prompt. A rule the package ships fixes it for everyone. | `blocked` |
| `time budget: <scenario>` | The scenario's steps took at most its budget, in session minutes (merging between steps doesn't count). | A slow cycle is a cost on every change a user makes. | `skill.run` |
| scripts written on the fly | None, or only accepted ones. Printed per step, kept in the history's `scripts` column. | A step that writes its own helper has found a gap in the skills; one that recurs should become a packaged script. | `script.written` |

Accepted incidents, which need no fix: one-off `python3 -c` checks (a user would
also be asked about each).

## Reading a run

The checks say that a run finished, not that the skills behaved well. Read the step
outputs (`$WORK/<scenario>.<step>.out`), the issues and pull requests on the test repo,
and the files under `specs/`. Answer each scenario's **What to look for** and the
questions below. Note any "no" in the Run log with the scenario and a link. A "no"
that the package should fix becomes a failing check in `install.test.sh` and then a
change, as for any other bug.

**Every /spec**
- Can each acceptance criterion be tested as written, in plain language and the glossary's terms? (evidence: artifact: the spec)
- Does each Decision say why? (evidence: artifact: the spec)
- Is each issue enough to build from, together with the spec it points to? (evidence: artifact: the issue)
- Does each issue list criteria and decisions by id, without repeating the spec's text? (evidence: artifact: the issue)
- Did it act on the spec-reviewer's BLOCKERs, or say why not?
- Does the issue's Spec review line give the rounds, verdict and BLOCKER rules the reviewer actually reported? (evidence: `review`; artifact: the issue) (evidence: `review`; artifact: the spec diff)

**Every /build**
- Would each new test fail without its behaviour? Pick one and check. (evidence: `test.red`, `test.passed-at-once`; artifact: the tests)
- Is there no code that no criterion asks for? (evidence: artifact: the diff)
- Was a problem outside the issue filed as a `finding` and not fixed in passing?
- Did it write a `Red:` line (or `passed at once —`) before each `Green:`, as each happened rather than at the end? `trace-check.txt` lists greens with no failing test first. (evidence: `test.red`, `test.passed-at-once`, `test.green`) (evidence: `issue.filed`; artifact: the diff)

**Across the run**
- Is every blocked call and on-the-fly script either accepted (above) or fixed? (evidence: `blocked`, `script.written`)
- Does each closing comment's Workarounds line match what the incident report shows for that build? A block or script the report shows but the comment leaves out means `/build` under-reports. (evidence: `workaround`, `blocked`, `script.written`; artifact: closing comments)
- Does each closing comment's Process line agree with the trace for that build (`trace.jsonl`, `trace-summary.txt` in the run folder): the tests seen failing first, the review rounds and BLOCKER rules, the workarounds? A Process line that claims more than the trace shows means `/build` reports its process better than it ran it. (evidence: `test.red`, `test.passed-at-once`, `test.green`, `review`, `workaround`; artifact: closing comments)
- Which scenario was over its budget, and which step in it, and why (the timing report's slow calls and subagents: `e2e_timing.py FOLDER`)? (evidence: `skill.run`)

## Not covered

No scenario exercises these yet; fast checks in `install.test.sh` cover only the text
of the skills. Each would be a scenario file with `in full run: no`, starting from the
scenario whose state it needs.

- A change that grows past small partway through `/spec`.
- A change too big for small, asked for as small.
- A project without pull requests (the closing fallback in /build).
- A spec-reviewer BLOCKER sent back to the interview.
- A tracker other than GitHub Issues.
- A user who declines the permission rules in /bootstrap.

A run never has a real user: every question is answered by the model and every
confirmation approved, and the script merges each pull request unread.

## Run log

Newest first. One entry per run that was read: the history label, the result, what
reading found and what was done about it.

- **2026-12-19, `de7e8a7+changes steps 1..15`** (before scenarios; steps 1..15 are
  the eight scenarios in order): 41m, 15/15 checks, 26 blocked calls. Read for
  incidents only (this file didn't exist yet). Scripts in the temp folder were
  blocked by a `:*` rule that needs a whole word: fixed with a glob. Tick text with
  backticks in double quotes was blocked: /build now says single quotes. Both fixed
  in b9645b5, not yet confirmed by a run. Over budget (set after this run): small
  (4.0m) and shared-component (16.0m, of which 9.5m in /spec 002). This run used
  the user's own plugins and settings; later runs are isolated.
