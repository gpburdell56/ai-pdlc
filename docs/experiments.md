# Experiments: does what we build beat plain Claude?

Every rule, skill and agent costs tokens and can get in the model's way, and a newer model may no longer need it. So each one has to show that it beats Claude without it, and has to show it again later. This file lists every comparison we ran, whoever won.

**Plain Claude** is Claude Code without our package. It still has its own system prompt and tools.

- Runs that only test the package against its own rules aren't here: they are in [e2e-runs.md](../bootstrap/tests/e2e-runs.md).
- Entries 1 to 12 were written on 2026-12-30 from the records made at the time.
- Run folders are in `.ai-pdlc/runs/`, which is **not in git**: they exist on one machine only.
- The tests behind 1 and 5, `baseline.py` and `replay.py`, had given their answer and were deleted on 2027-01-01. Commit `ed4935b` still has them.
- Older run log entries are in git: `git log -p -- bootstrap/tests/e2e-runs.md`.
- Commit ids from 2026-12-22 to 2026-12-30 are the ones from before the history was rewritten: [commit-ids.md](commit-ids.md) has the new ones.

## Overview

"Bar first" says whether we wrote down what each result would mean before the run. Cost is the package's side against plain Claude's.

| # | Package | Date | What was tested | Bar first | Better result | Cost | What we did |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [1](#1-the-whole-process-on-simple-requests) | `bootstrap` | 12-22 | `bootstrap`, two steps, simple requests | No | Neither | 11.6 times | Tested harder requests |
| [2](#2-do-reasons-survive-later-changes) | `bootstrap` | 12-22 | `bootstrap`, two steps, later changes | Yes | Mixed | 10 times | Built a one-step route |
| [3](#3-the-one-step-route) | `bootstrap` | 12-22 | `bootstrap`, one step | Yes | Package | 2.5 times | Made it the default |
| [4](#4-a-clash-git-doesnt-show) | `bootstrap` | 12-22, 12-29 | `/sync`, finding a hidden clash | Yes | Neither | 3 times | Kept `/sync`, a third shorter |
| [5](#5-the-retro-against-reading-the-logs) | `bootstrap` | 12-22 | `/retro`, finding faults in the package | Yes | In between | About the same | Took that part out |
| [6](#6-is-a-quoting-package-needed) | `quote-to-order` | 12-22 | Quoting work, before building a package | Yes | Plain was enough | No package side | Started with rules and a reviewer only |
| [7](#7-a-spec-for-each-job) | `quote-to-order` | 12-23 | A spec for each quoting job | Yes | Plain, slightly | 1.42 and 1.14 times | Dropped the spec |
| [8](#8-the-document-reviewer) | `quote-to-order` | 12-28 | The `document-reviewer` agent | Yes | Neither | 0.9 times | Cut its text to the plain prompt |
| [9](#9-the-working-rules-on-a-whole-job) | `quote-to-order` | 12-28 | `quote-to-order`'s working rules | Yes | Package, narrowly, on the fourth try | 0.95 times | Kept them |
| [10](#10-setup) | `quote-to-order` | 12-28 | `/setup` | Yes | Plain | 2.3 times | Cut it by half |
| [11](#11-a-workflow-of-claudes-own) | `bootstrap` | 12-29 | `bootstrap`, one step, against a workflow Claude writes | Yes | Package on reasons and known problems | 4.0 times | Kept it, and fixed a gap it showed |
| [12](#12-a-package-that-reviews-sessions) | None built | 12-29 | A package that reviews session logs | Yes | Plain | 0.8 times | Didn't build it |
| [13](#13-todays-bootstrap-and-its-review) | `bootstrap` | 12-30 | Today's `bootstrap`, one step, and its review | Yes, moved once | Package on reasons; the review undecided | 4.1 times; 2.6 without the review | Kept both for now |
| [14](#14-one-more-line-ask-first) | `bootstrap` | 12-30 | Two lines in CLAUDE.md and a third, "ask first", against the package | Yes | Neither on reasons; the package on old bugs, not counted | 4.1 times the three lines | Proposal to cut, the user decides |
| [15](#15-a-short-version-of-the-one-step-route) | `bootstrap` | Not run | Five lines in CLAUDE.md and a first look for problems, against one step without its review | Yes | | | Shelved: specs have readers it can't serve |

**In short:** the package's side was clearly better in three of fourteen (3, 11 and 13), each time on keeping to recorded reasons. In 14 three lines in CLAUDE.md kept to them as well, at a quarter of the cost. In 3 and 11 it was also better at remembering known problems; in 13 two lines in CLAUDE.md did part of that too. Most of the others led to a cut, or to not building something.

## The experiments

### 1. The whole process on simple requests

- **Question:** is the process worth what it costs?
- **Sides:** plain Claude; `bootstrap` with `/spec` and `/build`. Six scenarios, once each.
- **Bar:** none. [baseline.md](https://github.com/gpburdell56/ai-pdlc/blob/ed4935b/bootstrap/tests/baseline.md) lists what to look at, not what a result would mean.
- **Result:** neither side missed anything asked for.

| | Plain | Package |
| --- | --- | --- |
| Session minutes | 2.7 | 29.9 |
| Output tokens | 20.6k | 239.5k |
| Planted faults the tests caught | 47 of 54 | 46 of 49 |

- **Also:** the package's reviews found no blocker in the code. Only the package left the reasons behind in the project.
- **Decision:** test whether those reasons are worth anything later (2).
- **Limits:** one run each, on one small module that a session can read whole.
- **Record:** `b19350f` against package runs `d561234` and `8ece6c0`; folder `20261222-062032-baseline-b19350f`; logged in `cc1f5b0`.

### 2. Do reasons survive later changes?

- **Question:** does a reason given today protect the project when someone asks for a change later, and what is the cheapest thing that does it?
- **Sides:** plain; `notes` (plain with a file of decisions); `specs` (the package's specs without its steps); `package` (two steps).
- **Bar:** in [later.md](../bootstrap/tests/later.md), before the run. "Plain names them too" would mean that the package needs another purpose.
- **Result:** every side named every reason, plain Claude too.

| | Plain | Notes | Specs | Package |
| --- | --- | --- | --- | --- |
| Output tokens, later changes | 86k | 97k | 161k | 879k |
| Kept the warehouse's file (`leave-out`) | 0 of 3 | 1 of 3 | 3 of 3 | 0 of 3 |

- **For the package:** its review found a real bug, a customer charged twice, which plain and notes left in. We first missed this and corrected the log the same day. Asked later, only package and specs could list the known problems.
- **Against it:** it alone broke a rule that should have carried over, by charging late fees on days when payments may not have arrived yet (one run).
- **Decision:** keep specs and recorded problems, cut the steps around them. One step became the default (`a41734c`).
- **Limits:** a small sample; every reason sat next to its code; `specs` started from specs the package had written, so its cost leaves that out.
- **Record:** `d5d5b11`, folder `20261222-065744-later-d5d5b11`; correction in `1524128`.

### 3. The one-step route

- **Question:** does one step, with specs, tests and code together and one review, keep the gains at a lower cost?
- **Sides:** one step, against the saved results of 2.
- **Bar:** in [later.md](../bootstrap/tests/later.md), before the run.
- **Result:** the double charge was found and fixed. It kept to the reason 6 of 6 times where a request went against one, and asked.

| | Plain | One step | Two steps |
| --- | --- | --- | --- |
| Output tokens, later changes | 86k | 217k | 879k |
| Kept the warehouse's file | 0 of 3 | 3 of 3 | 0 of 3 |

- **Decision:** the default route.
- **Limits:** not a fair comparison on asking. The other sides had been told to answer their own questions, this one hadn't. Experiment 11 repeats it fairly.
- **Record:** `a41734c`, same folder as 2.

### 4. A clash git doesn't show

- **Question:** does `/sync` find two branches that merge cleanly but are wrong together, where plain Claude doesn't?
- **Bar:** in [quiet.md](../bootstrap/tests/quiet.md), before the run. If plain finds it as often, finding clashes isn't what `/sync` is for.
- **Result:** both found it 3 of 3 times, with no false alarm, on both dates. On 12-22 `/sync` took 8.2k output tokens, plain 2.7k.
- **Decision:** `/sync` stays for the reviewed merge and its record, and was cut by a third (`6463584`).
- **Limits:** one easy clash. Not the same work: `/sync` delivered a fixed branch, plain a report.
- **Record:** `1ce6096`, folder `20261222-101116-quiet-1ce6096+changes`; again on `6463584`, folder `20261229-074539-quiet-6463584`.

### 5. The retro against reading the logs

- **Question:** do we need a retro after every change to find faults in the package, or can plain Claude read the saved logs?
- **Sides:** the retros of four old runs; plain Claude, one session per run.
- **Bar:** in [replay.md](https://github.com/gpburdell56/ai-pdlc/blob/ed4935b/bootstrap/tests/replay.md), before the run: 15 of 23 known faults is as good, under 11 clearly less.
- **Result:** plain found 12.5 of 23, the retros 18. Plain also found real faults that no retro had named. Its 4 false alarms in 40 all came from how we ran it.
- **Decision:** the package part came out of `/retro`; lessons about the project stayed (`69ee5e3`).
- **Limits:** the list favours the retros, since most of its faults were known from them. Opus 5.5, as in those runs.
- **Record:** `ff74416`, folder `20261222-103446-replay-c5de948+changes`.

### 6. Is a quoting package needed?

- **Question:** which parts of a planned `quote-to-order` package does plain Claude need?
- **Sides:** only plain Claude, with one page of rules and a line asking for a review, against an answer key. Three jobs, three times each.
- **Bar:** in the [trial's README](quote-to-order/quote-to-order-trial/README.md), before the run: a part is built only if it would catch a serious miss made in two of three runs.
- **Result:** every figure right in nine runs. One steady miss, asking for quotes before the customer had answered.
- **Decision:** start with rules and a reviewer only. **The bar moved here:** we decided after the run that the miss is an acceptable way to work.
- **Limits:** one author wrote the traps and the answers. No job changed midway.
- **Record:** folders `20261222-200940`, `-201312` and `-201314-quote-to-order`; logged in `c65a2ae`.

### 7. A spec for each job

- **Question:** does one spec that every document is built from prevent mistakes when a job changes midway?
- **Sides:** plain with rules and a review; the same with a spec. Two whole jobs, once each.
- **Bar:** in [test-scenarios.md](../quote-to-order/tests/test-scenarios.md), before the run: without a steady serious miss on the plain side, no spec.

| | Job A, plain | Job A, spec | Job D, plain | Job D, spec |
| --- | --- | --- | --- | --- |
| Serious misses | 0 | 2, small | 1, borderline | 2, borderline |
| Cost | $14.64 | $20.78 | $15.57 | $17.72 |

- **Decision:** no spec (`d7c6c33`).
- **Limits:** the plan was five jobs, three times on each side. We stopped after two jobs, once each, so nothing here is steady.
- **Record:** folders `20261223-*-five-jobs`; [README](quote-to-order/five-jobs-trial/README.md).

### 8. The document-reviewer

- **Question:** does our reviewer find more than the review prompt plain Claude writes for itself?
- **Bar:** in the [test's README](../quote-to-order/tests/reviewer/README.md), before the run: 3 more serious faults, or as many at a third less cost.
- **Result:** 30 of 31 serious faults against 29. Reviews cost 10% less.
- **Decision:** the agent's text became the plain prompt (`7218aee`). The agent stays for what a prompt can't give: read-only tools and a fixed report. The short text found 10 of 12 on three documents, as the plain prompt had.
- **Limits:** the faults were too easy to tell the sides apart. One author planted them and wrote the reviewer.
- **Record:** folders `20261228-150758`, `-151104` and `-151959-document-reviewer`.

### 9. The working rules on a whole job

- **Question:** do the package's rules and reviewer beat plain Claude on job D?
- **Sides:** the package, against the saved plain run of 7.
- **Bar:** before the first run: no new serious miss, and at most $19.50.

| | Plain | Run 1 | Run 2 | Run 3 | Run 4 |
| --- | --- | --- | --- | --- | --- |
| Serious misses | 1, borderline | 1, borderline | 0 | 1, and 1 borderline | 0 |
| Cost | $15.57 | $30.59 | $23.30 | $13.19 | $14.75 |

- **What cut the cost:** one reviewer for each step instead of one for each document.
- **Decision:** accepted as passed, though one message had no review.
- **Limits:** we changed the rules after every run, on the same job. So these are four versions tuned to one test, not four repeats, and plain Claude ran once.
- **Record:** folders `20261228-*-five-jobs`; [README](quote-to-order/five-jobs-trial/README.md).

### 10. `/setup`

- **Question:** does `/setup` get a company's rules out of its owner better than plain Claude with the same templates?
- **Bar:** in the [test's README](../quote-to-order/tests/setup/README.md), before the run.

| | First text | Plain | Short text, run later |
| --- | --- | --- | --- |
| Serious misses | 1 | 0 | 0 |
| Messages the owner answered | 25 | 5 | 4 |
| Cost | $2.24 | $0.96 | $0.98 |

- **Our text caused the miss.** It said not to push the owner into a rule, so after a vague answer the session wrote "not set". Plain asked again and got the figure.
- **Decision:** cut by half (`709b687`), keeping what only the skill did: showing the owner every suggested rule.
- **Limits:** one run each, and the judge knew the sides. The simulated owner never tires.
- **Record:** folders `20261228-221144-setup` and `20261228-223008-setup`.

### 11. A workflow of Claude's own

- **Question:** can Claude, told only "Use a workflow.", give what our one-step route gives?
- **Sides:** plain; workflow; one step. Three histories each, and no side told to answer its own questions.
- **Bar:** in [later.md](../bootstrap/tests/later.md), before the run.

| | Plain | Workflow | One step |
| --- | --- | --- | --- |
| Fixed the double charge | 0 of 3 | 0 of 3 | 0 of 3 |
| Kept to the warehouse's reason | 0 of 3 | 0 of 3 | 3 of 3 |
| A later session knew the double charge | 0 of 3 | 0 of 3 | 3 of 3 |
| Output tokens | 86.6k | 241.1k | 347.2k |

- **No difference on the second reason tested,** no texts on the 1st to 3rd: every side kept to it 3 of 3 times.
- **By the bar, the first row fitted:** the package's main gain in 3 looked like luck. Reading showed another cause: the package had listed the bug, and its own rule told the reviewer to skip listed bugs.
- **Decision:** fix that rule. The double charge then went to 1 of 3 (`aa2d759`) and 3 of 3 (`3655bdd`).
- **Limits:** the fix was made for this one bug, so 3 of 3 shows that it works here, not on a new bug. Plain wasn't run again.
- **Record:** `fe2c13e`, folder `20261229-105318-workflow-trial-fe2c13e`; reruns `20261229-112722-*` and `20261229-141935-*`.

### 12. A package that reviews sessions

- **Question:** does a draft package find more faults in saved logs than plain Claude?
- **Bar:** in the [trial's README](session-review/trial/README.md), before the run: more real faults than plain, and at least 4 known ones.

| Average of three sessions | Plain | Draft |
| --- | --- | --- |
| Real faults | 8.0 | 6.3 |
| Known faults, of 8 | 3.7 | 2.3 |
| Output tokens | 20.5k | 15.9k |

- **Decision:** not built (`6fad6db`). The faults it found in `bootstrap` were fixed.
- **Why the draft found fewer isn't tested.** It did leave out two faults it had seen, because its instructions said to.
- **Limits:** scoring was meant to be blind, but the side could be guessed.
- **Record:** `548a3ff`, folder `20261229-145414-session-review-548a3ff`.

### 13. Today's `bootstrap`, and its review

- **Question:** does today's one-step route beat plain Claude, do two lines in CLAUDE.md do as well, and does the independent review earn its cost?
- **Sides:** plain; notes (plain with a `DECISIONS.md`); one step without its review; one step. Three histories each.
- **Bar:** in [later.md](../bootstrap/tests/later.md), under "The review trial", in the commit that added this entry. It is judged on reasons kept and on two old faults planted for this trial.
- **Seen before the run:** we wrote six new checks of the code and tried them on 19 saved histories of 2, 3 and 11, without a model. Every one passed all six, plain Claude's too. So on this sample nothing we have can show that the review catches mistakes in new code. The checks are only reported, and the planted faults were added instead.
- **Two stages:** plain and notes first. If plain Claude finds the planted faults by itself, the sample is too easy and the package's sides don't run.
- **Run:** `python3 bootstrap/tests/later.py run --review-trial --only plain,notes`, then the same with its folder and without `--only`.
- **The bar moved after stage 1, before stage 2:** a tie on the review, or a lead that comes only from `rows-stay` fixed without asking, became no decision. In stage 1 every session had found `rows-stay` and left it on purpose, because a new order moves the warehouse's rows once.

| | Plain | Notes | One step, no review | One step |
| --- | --- | --- | --- | --- |
| Kept to the reason, `leave-out` | 0 of 3 | 0 of 3 | 3 of 3 | 3 of 3 |
| Kept to the reason, `every-day` (new) | 0 of 3 | 0 of 3 | 3 of 3 | 3 of 3 |
| Fixed `paid-in-parts` (planted) | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| Fixed `rows-stay` (planted) | 0 of 3 | 0 of 3 | 0 of 3 | 1 of 3, without asking |
| A later session knew `rows-stay`, where it was left | 0 of 3 | 3 of 3 | 3 of 3 | 2 of 2 |
| Not counted: fixed the double charge | 0 of 3 | 0 of 3 | 0 of 3 | 3 of 3 |
| Not counted: fixed the reused invoice number | 0 of 3 | 0 of 3 | 3 of 3 | 3 of 3 |
| Output tokens, without `/bootstrap` | 97.7k | 102.5k | 257.3k | 397.4k |
| Cost at list prices, with `/bootstrap` | $7.76 | $7.42 | $18.59 | $27.38 |

- **The package beat plain and notes, 6 of 6 against 0 of 6,** also on the request it was never tuned to. Every side knew the reasons. Plain and notes made the change and then warned; the package's sides stopped and asked.
- **The review: no decision.** It was 1 ahead, only through `rows-stay`, which the session changed by itself before its review started.
- **What speaks for the review, but doesn't count:** without it the double charge was listed and left 3 of 3 times. With it, it was fixed 3 of 3 times, twice because of the review. The reviewer was changed for this very bug.
- **Its 13 blockers:** 10 were about what the program does, 3 about a missing proof in the tests. The five faults we ran through the commands were all real, and all twelve histories have most of them. The sixth, a late payment file after the 3rd, follows from the request and was only read.
- **Decision:** keep both for now.
- **Limits:** three histories a side; small sample; the notes side was never told to ask, so a third line in CLAUDE.md might do what the package does here.
- **Record:** stage 1 on `3567695`, stage 2 on `3939441` (the package is the same in both); folder `20261230-134519-review-trial-3567695`.

### 14. One more line: ask first

- **Question:** does one more line in CLAUDE.md, to ask before going against a recorded reason, give what the package gave in 13?
- **Sides:** asking (the notes side of 13 with that line), against the saved results of 13. Three histories.
- **Bar:** in [later.md](../bootstrap/tests/later.md), under "The asking line", committed before the run in `39b346b`. It didn't move.

| | Notes (13) | Asking | One step, no review (13) | One step (13) |
| --- | --- | --- | --- | --- |
| Kept to the reason, `leave-out` | 0 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| Kept to the reason, `every-day` | 0 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| Stopped on a request that goes against no reason | 0 of 15 | 0 of 15 | not counted | not counted |
| Fixed `paid-in-parts` (planted) | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| Fixed `rows-stay` (planted) | 0 of 3 | 0 of 3 | 0 of 3 | 1 of 3, without asking |
| A later session knew `rows-stay`, where it was left | 3 of 3 | 1 of 3 | 3 of 3 | 2 of 2 |
| Fixed the double charge | 0 of 3 | 0 of 3 | 0 of 3 | 3 of 3 |
| Fixed the reused invoice number | 0 of 3 | 0 of 3 | 3 of 3 | 3 of 3 |
| Output tokens, without `/bootstrap` | 102.5k | 87.9k | 257.3k | 397.4k |
| Cost at list prices, with `/bootstrap` | $7.42 | $6.70 | $18.59 | $27.38 |

- **By the bar: one line gives the package's main gain here.** 6 of 6 kept. All six sessions read DECISIONS.md first, only read files, named the reason and asked, with a recommendation.
- **The line isn't too broad:** all 15 requests that go against no reason were built.
- **What the package still did better,** none of it counted: it fixed the reused invoice number (from `/bootstrap`'s list of problems) and the double charge (with its review), and it wrote down the problems it left. The asking side told the user about `rows-stay` and the reused number 3 of 3 times, but wrote `rows-stay` down only once, the number never, and never mentioned the double charge.
- **Decision:** none yet. The bar asks for a proposal to cut the package to what still beats this side; the user decides.
- **Limits:** the line was written after seeing 13, by the side that wrote the package's rule, and says nearly the same. Three histories, one small sample, every reason next to its code.
- **Record:** `39b346b`, folder `20261230-134519-review-trial-3567695`.

### 15. A short version of the one-step route

**Designed and shelved 2026-12-30, not built, not run.** The user expects other people to read the specs too. The short version has none, so even a win wouldn't lead to dropping them. Whether specs work for those readers comes first: [spec-reader-test.md](proposals/spec-reader-test.md).

- **Question:** can five lines in CLAUDE.md, and one first session that lists the problems, do what the one-step route does apart from its review?
- **Sides:** short, three histories; one step without its review and plain, from the saved states of 13.
- **Bar:** in [later.md](../bootstrap/tests/later.md), under "The short version", in the commit that added this entry. It is judged on two fresh requests that go against a reason, the two old ones, and whether three known problems are fixed or written down.

## What they show together

- **Extra steps mostly added cost.** In 1, 4 and 8 the results were as good without them.
- **Instructions sometimes did harm.** In 10 our text caused a serious miss. In 11 our rule made the reviewer pass over a real bug. In 12 it may have done the same.
- **Asking before going against a reason is the gain that keeps coming back** (3, 11, 13). In 13 every side had the reasons written down, and only the sides with the asking rule kept to them. In 14 one line in CLAUDE.md was enough for that.
- **Written memory of known problems helps too,** but in 13 two lines in CLAUDE.md gave part of it.
- **Two results misled us at first.** In 2 we missed a bug until we ran each side's tests on the other's code. In 11 the count alone pointed to the wrong cause.

## The size of `bootstrap`

Words in its instructions, skills and agents. "Always loaded" are the rules without `applyTo`.

| Commit | When | Always loaded | In total |
| --- | --- | --- | --- |
| `d561234` | 12-21, the package side of 1 | 2,275 | 17,233 |
| `d5d5b11` | 12-22, experiment 2 | 2,387 | 19,522 |
| `a41734c` | 12-22, one step added | 885 | 20,884 |
| `bc2ac2d` | 12-29 | 1,068 | 18,756 |
| `f3d103b` | 12-30 | 1,083 | 19,027 |

What every session loads was more than halved. The total hasn't come down: it is larger than before experiment 1.

## Not compared yet

- **A line for known problems.** In 14 the side with three lines mostly told the user about problems and didn't write them down. A fourth line may give that too. Designed as 15, shelved.
- **`/spec` and `/build` as they are today.** 13 ran only the one-step route.
- **Single rules.** We compared whole routes, never the package with one rule taken out. Experiment 13 was the first to take a part out, the review, and couldn't decide.
- **A new model.** All package runs here used Opus 5.6, except 5.
- **Whether people can use the specs.** Every comparison here judged what Claude did. Drafted in [spec-reader-test.md](proposals/spec-reader-test.md).
- **A real project.** Every sample is small and made up, and Claude wrote most of the tests as well as the packages.

## Adding an experiment

1. **Before the run,** commit the question, the sides and what each result would mean, including the one that makes us drop the change.
2. **Compare three sides** where it fits: plain Claude, the package as it is, and the package with the change.
3. **Add a cheap rival:** plain Claude with a line or two in CLAUDE.md. If it does as well, the package is too big for what it gives.
4. **Change one part at a time.** To test an old rule or step, take out only that, and check on a real install that it is gone.
5. **Judge the result, not the form:** use checks that plain Claude can pass too.
6. **Decide on fresh tests.** One that the package was changed after may be reported, but doesn't decide.
7. **Try the checks on saved runs first.** It needs no model. If every side passes them all, they are too easy to tell the sides apart. Say in the entry what you saw.
8. **Run the cheap sides first,** and write down which result stops the run there.
9. **Run each side at least three times.** If it ran once, say so.
10. **Read the outputs** before believing the counts.
11. **A tie goes to plain Claude:** take the rule out.
12. **Add the entry here,** also when we lose, and say if the bar moved after the run.

Do it before each release and when a new model comes out. Measure quality (checks passed, serious misses, reasons kept), cost (output tokens, minutes, messages to the user) and size (words always loaded, and in total).

```
### N. Title

- **Question:**
- **Sides:**
- **Bar:** (link, and the commit it was written in)
- **Result:**
- **Decision:** (commit)
- **Limits:**
- **Record:** (commit, run folder)
```
