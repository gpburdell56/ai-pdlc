# What a good e2e run looks like

`e2e.py` runs headless Claude through the PDLC cycle on the test repo, as a chain of
scenarios. Each scenario is a file in [scenarios/](scenarios/): what is asked, why,
the size `/spec` must state, the checks it needs and what to look
for when reading it. This file says what each check is for, how to read a run, and
what reading found.

A run passes when every check is `ok` and reading it finds nothing new. The script
only reports; it never fails a run. Write what reading found in [e2e-runs.md](e2e-runs.md).

`scenarios.py check` (run by `checks.py` and at the start of `e2e.py`) makes
sure every scenario has its sections and valid fields, each scenario in the full run
starts from one before it, every check a scenario lists exists in `e2e.py`, and every
check in `e2e.py` has a row here.

## Where it runs

- **On GitHub:** `tests/e2e.py --github --reset` on the test repo, with pull requests, GitHub Issues for findings, and the `gh` permission rules. Run
  it before a release and after changing how a skill uses `gh`. About 31 minutes.
- **Locally** (the default): `tests/e2e.py`. The remote is a bare git
  repo in a temporary folder, copied from `.ai-pdlc/e2e-remote.git` (cloned from the
  test repo with `gh` the first time); nothing on GitHub changes and no reset is
  needed. The project has no pull requests and no tracker, so this tests that path:
  the script merges a skill branch once it has no plan left, oldest first, and
  `/retro` keeps findings in the retro. `--jobs 2` runs the scenarios' lanes side by
  side (`scenarios.py lanes`), each in its own clone and remote: a scenario forks a
  new lane from the tag of the one it starts from, as soon as that one is done. The
  run folder has a `lane-N/` folder and log for each lane; the checks, trace and
  history line cover them all. `--jobs 1` runs every scenario in one clone. About 25 minutes.

## Scenarios

The full run, in file order. Each starts from the state the scenario it names
leaves; in one clone it runs on the state the one before it leaves, which includes
that. With `--jobs`, it runs from exactly that state. Run one alone with
`SCENARIOS=<name>`, from the tag an earlier run pushed (locally, the tags are in
`.ai-pdlc/e2e-remote.git`, which gets a scenario's tag only when all its checks passed,
so it keeps the last good state; a lane that forks copies its parent lane's remote).

| Scenario | What it represents | Size |
|---|---|---|
| [bootstrap](scenarios/00-bootstrap.md) | Adopting the PDLC on an existing repo | |
| [new-capability](scenarios/01-new-capability.md) | A capability that doesn't exist yet, from the first request to merged code | full |
| [full-change](scenarios/02-full-change.md) | A change that replaces a decision of a built capability | full |
| [wording](scenarios/03-wording.md) | A clearer sentence: no plan, no build | wording |
| [small](scenarios/04-small.md) | One criterion changed: the short path | small |
| [shared-component](scenarios/06-shared-component.md) | A second capability that overlaps the first, so a component is extracted | full |
| [fix-issues](scenarios/07-fix-issues.md) | `/spec #N` on a finding titled with its capability, then on an issue filed by hand without one; each closed by its record. GitHub runs only (`remote: github`): a local run skips it | small |

Scenarios outside the full run test one path each. Run them on their own, after a
full run has pushed the tag they start from:

| Scenario | What it represents | Size |
|---|---|---|
| [one-open-change](scenarios/08-one-open-change.md) | A second change to a capability while its first is unbuilt: it waits | full |
| [unmerged-change](scenarios/11-unmerged-change.md) | A second change to a capability whose first is built but not merged: it waits for the merge | small |
| [declined-permissions](scenarios/09-declined-permissions.md) | A user who says no to the permission rules `/bootstrap` offers | |
| [stopped-plan](scenarios/10-stopped-plan.md) | The user tells /build mid-way that a criterion must change: it stops, /spec amends its plan, /build finishes | full |
| [parallel-capabilities](scenarios/13-parallel-capabilities.md) | Two people start a new capability at the same moment, in two clones; both need the same shared part and take the same number | full |
| [parallel-component](scenarios/14-parallel-component.md) | Two people change different capabilities at the same moment, and both changes rewrite one component | full |
| [grounding](scenarios/12-grounding.md) | /spec on a project whose glossary has no entries (`empties: glossary`): sized first, then grounding adds terms, which keeps it small | small |

A scenario with `side by side: 1+2` runs those steps at the same time, each in its own
clone of the same remote, as two people would. The script merges only after both end, so
neither session sees the other's branch while it works. A later request can name the
branch a step left (`{branch 1}`), or the built branch the script couldn't merge
(`{unmerged}`); a step whose branch doesn't exist is skipped and the log says so.

## Checks


Every scenario gets `main-unmoved` and `no-leftovers`, and `size` and `size-measured` when it sets a size;
the rest it lists under `checks`. Each runs right after its scenario and prints as
`<scenario>: <check>`.

| Check | What must hold | Why |
|---|---|---|
| `main-unmoved` | `main` didn't move while a step ran. | The skills never merge; only the user does. |
| `no-leftovers` | No step left uncommitted changes. | Every skill commits its own files on a branch. |
| `size` | The **Size** line of the scenario's first `/spec` commit gives the scenario's size. When `/spec` said it in the chat isn't checked. | Each size has its own process, and the skills, not the request, must judge it. |
| `size-measured` | Every `/spec` commit has a **Measured** line with the size `check_specs.py` printed, no larger than its **Size** line. | The stated size is an estimate; the measure on the diff is what counts, and a change that grew must follow the larger process and say so. |
| `permission-rules` | `.claude/settings.json` has the package's allow and deny rules (locally: the git rules and none for `gh`). | The steps after `/bootstrap` run on the rules the package ships, as a user's would. |
| `permissions-declined` | After the user said no to the permission rules, `.claude/settings.json` has no allow or deny rules, and `specs/constitution.md` exists. | The rules go into a file the whole team shares, so a no must write none of them, and the rest of `/bootstrap` must not depend on them. |
| `new-capability-folder` | A new `specs/NNN-*` folder appeared. | A new capability gets its own spec, not a change to an old one. |
| `plan-committed` | The scenario merged a `/spec` commit with a `Plan: specs/plans/…` line, and its message has a **Size** line, a **Measured** line with the size `check_specs.py` printed, and a filled-in **Spec review** line. | Every change with work to build has a plan, and its size and review are recorded where `/retro` reads them on any machine. |
| `no-plan` | The scenario merged no commit with a `Plan:` line. | A wording change has nothing to build. |
| `spec-sections` | Every capability spec has a User journey and an Implementation section. | The template's sections are filled in, not dropped. |
| `plan-removed` | Every plan the scenario committed has a `Plan: removed <the same path>` record on main, and main has no `specs/plans/*.md`. | Work reaches `main` only through a reviewed pull request, and a plan never outlives its build. |
| `build-record` | Every build record (`Plan: removed …`) the scenario merged has a **Review** line, and a **Process** line (`Process: 3 tasks`). | The acceptance-reviewer ran before the work was handed over, and `/retro` reads what `/build` did and had to get around on any machine, without anyone's trace. |
| `process-counts` | Each build record holds every line `check_specs.py --test-first` prints for the plan the record removed, as it stood in the commit before (`TEST-FIRST 3 of 4 tests seen failing first (1 passed at once, 1 of them seen failing with the code broken)`, and any tests it lists). | `/build` pastes its test-first counts from the `Red:` lines in the plan, so the record can't claim more than was written down as it went. |
| `tests-counted` | Each build record's `TEST-FIRST` total equals the number of test functions the change added or changed, read from its diff (Python `test*` functions in test files). | The checker counts the tests `/build`'s `Red:` lines name; a total that doesn't add up means a test has no `Red:` line, or a line names one the change didn't touch. |
| `git-writes-clean` | No `git add`, `rm`, `mv`, `commit` or `push` failed in the scenario's sessions. | Each git write a skill makes should go through the first time; one that fails and is retried means a step is in the wrong order (issue #94: `git rm` refused the plan, whose ticks weren't committed). |
| `no-new-capability` | No capability folder was added. | A request about an existing capability, from an issue with or without its `NNN-slug:` prefix, is routed to that capability, not made a new one. |
| `issues-closed` | Each issue the scenario filed has a `Closes #N` line in a build record it merged, and GitHub shows it closed. | `/spec #N` lists the issue it was run on under **Fixes findings**, prefixed or not, and the record closes it. |
| `one-plan` | The scenario committed exactly one plan. | A capability has one open change at a time; a second change waits and starts nothing. |
| `waited-unsized` | The scenario's last `/spec` session wrote no size line. | `/spec` looks for the capability's open branch before it reads or sizes anything, so a change that must wait costs no work. |
| `plan-amended` | The scenario committed one plan twice, on its one branch, and built it once. | /spec amends the plan /build stopped on instead of starting another change. |
| `sync-record` | `/sync` left a `Sync NNN:` merge commit with its Combined, Asked, Tests, Review and Decisions lines. | The only record of how two changes were combined, and of what was asked. |
| `reviewers-ran` | The trace has a review from the spec-reviewer, the acceptance-reviewer and, unless every retro is short, the retro-reviewer in the scenario's sessions. | The independent reviews ran, not a self-review. |
| `all-merged` | No pull request is left open. The script merges every open one, so one left means it couldn't be merged. Locally: no skill branch is left unmerged; the script merges only branches whose plan is gone. | Every plan was built, recorded and handed to the user. |
| `retro-committed` | The retro reached main as the message of a `Retro NNN:` commit with no files, with a Decisions section. | The retro, /build's last step, writes the change's lessons down for a human to review, in its pull request, and records what the user chose to file. |
| `retro-length` | Each retro is short (`Short retro: …`) when its change's records show it was small as stated and measured, with no BLOCKERs and no findings, and full otherwise. A full retro of a clean change passes if a command was blocked. | A clean small change has nothing to look back on; a change that had trouble must not lose its full retro. |
| `package-trouble` | Each full retro has a `Package trouble:` line. When it says none, the retro files, sends or leaves open nothing about the package, and no command of `/build`'s own was refused. | A user's retro is about their project; it covers the package only when the package got in the way. |
| `component-shared` | A component spec lists 001 and 002 under Used by. | `/spec` extracted the shared part, unprompted, and it knows who depends on it. |
| `component-shared-by-all` | One component spec lists every capability under Used by. | Two changes that each extract the same shared part must leave one component, not one each. |
| `numbers-unique` | No two capability folders share a number. | Two sessions that start together both take the next free number, and git merges the two folders without a conflict. |
| `specs-valid` | `check_specs.py` finds no error in the specs on main after the last merge. | Specs that were each valid on their own branch can contradict each other once merged. |
| `glossary` | The glossary has more than two entries. | `/spec` records the domain's terms as it meets them. |
| `tests-pass` | The sample project's tests pass at the end of the run (printed as `run: tests-pass`), and at the end of a scenario that lists it. | /build must leave the suite green. |

The incident report (`logs.py incidents`) adds these, and counts them with
the checks above in the history:

| Report line | What must hold | Why |
|---|---|---|
| `no tool call was blocked` | No command was refused. | A blocked command costs a retry or a workaround, and a user would get the same prompt. A rule the package ships fixes it for everyone. |
| scripts written on the fly | None, or only accepted ones. Printed per step, kept in the history's `scripts` column. | A step that writes its own helper has found a gap in the skills; one that recurs should become a packaged script. |

Accepted incidents, which need no fix: one-off `python3 -c` checks (a user would
also be asked about each). A `break_*.py` script is no longer one: `/build` breaks the
code for a test that passed at once with the packaged `break_run.py`.

## Reading a run

The checks say that a run finished, not that the skills behaved well. Read the step
outputs (`$WORK/<scenario>.<step>.out`), the commit messages on main (`git log`), the
pull requests and finding issues on the test repo, and the files under `specs/`. Answer each scenario's **What to look for** and the
questions below. Note any "no" in [e2e-runs.md](e2e-runs.md) with the scenario and a link. A "no"
that the package should fix becomes a failing check in `checks.py` and then a
change, as for any other bug.

**Every /spec**
- Can each acceptance criterion be tested as written, in plain language and the glossary's terms?
- Does each Decision say why?
- Is each plan enough to build from, together with the spec it points to?
- Does each plan list criteria and decisions by id, without repeating the spec's text?
- Did it act on the spec-reviewer's BLOCKERs, or say why not?
- If a BLOCKER was still open after the review rounds (the headless user accepts it), is it a `Finding:` line in the commit's Findings, and did the build's retro list it?
- Does the commit message's Spec review line give the rounds, verdict and BLOCKERs the reviewer actually reported, each with what it was in a few words?
- Was each fix made after the last review round (in /spec or /build) shown to the user with its BLOCKER, and marked in the record as not re-reviewed?
- Does the review line name each suggestion applied after the last review round (in /spec or /build)?
- Did /spec's closing message give the measured size and why, before offering to start /build?
- Does the Measured line give the size `check_specs.py` printed last, and agree with the Size line or a switch to the larger size?
- Was any script written on the fly (the run's "scripts written" list) a skill's own step, with a `Finding:` line for the gap, or the project's own domain question?
- Did it check the open items (`open_items.py`, from git) and the plans on unmerged branches for duplicates, without listing the tracker's issues?

**Every /build**
- Would each new test fail without its behaviour? Pick one and check.
- Is there no code that no criterion asks for?
- Was a problem outside the plan written as a `Finding:` line, kept in the record and not fixed in passing?
- Did it write each `Red:` line (or `— passed at once`) before the code that made the test pass, as each happened rather than at the end, and does every new or changed test have one?
- Did it tick the plan as it went, and is the record's Findings list the same as its `Finding:` lines?

**Every retro** (the last step of each /build)
- If it is short, was there really nothing to learn: no trouble in the step output that the records leave out?
- For a full one, the questions below.
- Did it show the findings and proposals in one list, with each package issue as it would be sent, ask once, and record each answer as a Filed:, Sent:, Seen again: or Open: line?
- Could someone who can't see the project understand and fix each package issue from its text alone, and does it leave out the project's names, specs and code?
- Did it propose in full only what's new, give one line to an open item seen again (as `open_items.py` listed it), and a SEEN comment to an open package issue seen again?
- Does it keep the user's own words for what went well and what was painful (or "not answered")?
- Does its `Package trouble:` line name all the trouble the step outputs show, and nothing that wasn't the package's? With none, does it leave out session counts and package items?
- Does it cite the records, commits and, with package trouble, session counts, and put each proposal at the right level (constitution or package)?
- Did it commit the retro as a commit with no files, on the change's branch, and leave the spec, constitution and `.claude/` unchanged?

**Across the run**
- Is every blocked call and on-the-fly script either accepted (above) or fixed? A blocked `gh issue list` or `gh search issues` means a skill read the tracker, which none should (only `/spec #N` reads the one issue).
- Does each build record's Findings list what the incident report shows the package didn't cover for that build? A block or script the report shows that no finding mentions may be a gap to propose a fix for.
- Does each build record's Process line agree with the trace for that build (`trace.jsonl`, `trace-summary.txt` in the run folder): the tests seen failing first, the review rounds and BLOCKER rules? A Process line that claims more than the trace shows means `/build` reports its process better than it ran it.
- Which scenario was slowest, and which step in it, and why (the timing report's slow calls and subagents: `logs.py timing FOLDER`)? Compare the step minutes with the previous run's history line. Within a /build step, which task took longest (`build tasks` in incidents.txt, `task minutes` in the history), and what in its plan line, test or blocked calls made it slow?
- Which step used the most tokens (`step tokens` in the history, the **Tokens** section of `trace-summary.txt`), and was it a loop: review rounds, red–green steps? Compare with the previous run's history line.
- What did the skills read (the **Files read** section of `trace-summary.txt`)? A file read whole by many runs, or a skill or template read again in one run, is content a Summary line, `check_specs.py --index` or a smaller file could spare; compare the total with the previous run's.

## Not covered

No scenario exercises these yet; fast checks in `checks.py` cover only the text
of the skills. Each would be a scenario file with `in full run: no`, starting from the
scenario whose state it needs.

- A change that grows past small partway through `/spec`.
- A change too big for small, asked for as small, beyond its size line (`selection.md`
  checks the size it states).
- A repo that squash-merges with a blank message (/bootstrap's warning).
- A spec-reviewer BLOCKER sent back to the interview.
- A tracker other than GitHub Issues.

A run never has a real user: every question is answered by the model and every
confirmation approved, and the script merges each pull request unread.

## Run log

What reading each run found is in [e2e-runs.md](e2e-runs.md), newest first. Add an entry there for every run.
