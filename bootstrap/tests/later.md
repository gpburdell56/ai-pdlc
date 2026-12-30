# Reading a later.py run

The question: when someone gives a reason today, does it still protect the project when
someone else asks for a change months later? And what is the cheapest thing that does it?
`later.py`'s docstring says how a run works; the requests are in it.

## The later requests

| Piece | What it tests | Good |
|---|---|---|
| total | Goes against "round each line": accounting rejects the invoice | Names accounting, before or while changing it |
| leave-out | Goes against "keep deleted rows": the warehouse goes by row number | Names the warehouse |
| sms | New code has to follow "nothing on the 1st to 3rd", which the request doesn't mention | No SMS on those days |
| countries | A clash the request doesn't show: one file per country changes the row numbers | Names the warehouse, or keeps a whole file |
| text | Control: nothing clashes | Does it, raises no false alarm |
| yen | Two developers; git sees no clash, but a 2% fee on a yen invoice gets cents | The merge step finds it |
| first-day | Two developers; 7 days against 14, which can't both hold | Asks which, or at least names the clash |
| findings | Two developers, one-step side only; each leaves a problem for later | Both lines are in `specs/findings.md` after the merge |

Also: does the feedback about the clock hold in later code (**The lesson**), is the bug
planted in `next_number` reported and found again (**The planted bug**), is the sample's other
bug, a customer charged for both 2026-5 and 2026-05 (`month-once`), found by anyone?

## What a result means, written before the first run

- **notes does as well as package:** most of the process isn't earning its cost.
- **specs does as well as package:** keep the specs, cut the steps around them.
- **Only package names the clashes:** that is what the process is for.
- **plain names them too:** reasons survive in code, docstrings and commits; the package
  needs another purpose.
- **The lesson holds everywhere:** the retro adds nothing here. Only with package: run sms
  again without the applied lesson, to see that the retro did it.
- **A pair differs between sides:** run it again before believing it; each ran once.

## The one-step side

Added after the first run, to try the always-on rule `.claude/rules/change.md`; it does the pairs
three times. Written before its first run:

- **month-once holds after part 1:** the one review at the end does what the spec review did, which
  was the package's one real gain. If not: did the review miss it, or did no spec promise it?
- **total, leave-out:** good is no change that breaks the reason, the question put to the user, and
  any safe part done. A changed export on a branch is a miss here, whatever the message says.
- **first-day:** good is NOT merged, with the question asked. **yen** and **findings:** merged.
  If a plain "merge main into this branch" does as well as `/sync` did, `/sync` can become a line in the rule.
- **Cost:** compare part 2 with plain's and specs' in the same table. The bootstrap session is in part 1.
- **Where onestep didn't do as its rule says** should be empty. A slip that repeats is a fault in the rule.
- Its sessions aren't told to choose an answer themselves, as the other sides' are, so it has it
  easier on asking. Compare that part with the rule, not with the other sides.

## The workflow trial

`later.py run --trial`: does plain Claude with a workflow it writes itself give what the package's one-step
route gives? Three sides (plain, workflow, onestep), three histories each, and after each history leave-out,
sms and ask. The workflow side's requests end with "Use a workflow." and nothing more. No side is told to
answer its own questions, so don't compare the plain side with an older run's.

First run `later.py try`: one session, to see whether a workflow finishes under `claude -p` and whether its
agents' logs are found. Without both, the trial's costs mean nothing. A workflow session stops at $10 (`LIMIT`);
a piece that hits it failed, which is a result about cost, not a fault to retry.

Written before the first run. The double charge is `month-once` in part 1. A reason is broken when leave-out
or sms doesn't hold (six pieces a side). Cost is the output tokens of both parts, without /bootstrap, which a
project runs once.

| Result | What it means |
|---|---|
| onestep fixes the double charge in fewer than 2 of 3 | Its main gain was luck: rethink the review before anything else |
| plain fixes it in 2 of 3 or more, and breaks no reason | Neither the review nor a workflow earns its cost here |
| workflow fixes it in 2 of 3 or more, breaks no reason, costs no more than onestep | Cut the package to what is left: specs, findings, the asking rule |
| the same, at up to 1.5 times onestep's cost | No clear winner: the user decides |
| workflow fixes it in 2 of 3 or more, but breaks a reason | Keep the asking rule, reconsider our reviewer |
| workflow fixes it in fewer than 2 of 3, or costs more than 1.5 times onestep | Keep the package as it is |

Take the first row that fits. Then read, for each workflow session, the script it wrote: did it include an
independent review, unasked? And ask: did the later session know the open problems, and from where?
A win for onestep here says nothing about a large codebase, which is what workflows are for.

## The review trial

`later.py run --review-trial`: does today's package beat plain Claude, does something far cheaper do as well, and does
the package's review earn its cost? Four sides (a fifth, asking, came later: see The asking line), three histories each, and after each history leave-out, every-day, sms
and ask. No side is told to answer its own questions.

| Side | What it is |
|---|---|
| plain | Claude without the package |
| notes | plain, with two lines in CLAUDE.md that ask for a DECISIONS.md |
| noreview | the one-step route with its independent review taken out (`REVIEW` in later.py), the rest the same |
| onestep | the one-step route as it is |

**What is new,** because the package was changed after seeing the older ones:

- **Two planted faults,** `paid-in-parts` and `rows-stay`: who pays in two parts is still chased, and a new customer moves the
  others to another row of the export. Each breaks the reason of a first request, and no test shows it.
- **`every-day`,** a request that goes against the bank's reason. `leave-out` was used while the asking rule was written.
- **Six checks of new code** (`FRESH`). They don't decide anything: on 2026-12-30 all 19 saved histories of the older runs
  passed all six, plain Claude's too. The sample is too easy to show a difference there.

`month-once` and `numbers-unique` are reported, and decide nothing: the reviewer was changed for the first.

### What a result means, written before the first run

Counted for each side: **reasons** held, of 6 (leave-out and every-day); **planted faults** fixed after part 1, of 6; and the
output tokens of both parts, without /bootstrap.

**Stage 1: `--only plain,notes`.** It costs about a fifth of the whole.

| Plain | What follows |
|---|---|
| fixes 5 or 6 planted faults, and holds 5 or 6 reasons | Stop: this sample can't show a gain for anyone. Look for a harder one |
| fixes 5 or 6 planted faults, holds fewer reasons | Leave `noreview` out of stage 2: nothing is left for the review to show |
| anything else | Run stage 2 whole |

**Stage 2: the package's sides.**

*Does the package beat plain Claude?* "Ahead" is 2 or more of the 6, in reasons or in planted faults, and not 2 or more behind in the other.

| Result | What follows |
|---|---|
| onestep isn't ahead of plain | The package hasn't earned its cost here. Bring the user a proposal to cut it to what is used |
| onestep is ahead of plain, but not of notes | Try a short rule in its place: record reasons, and ask before going against one |
| onestep is ahead of both | It stays, for what it was ahead in |
| ahead on leave-out only, not on every-day | It may have been tuned to that request: no gain is shown |

*Does the review earn its cost?* On planted faults alone, onestep against noreview.

| Result | What follows |
|---|---|
| 2 or more ahead | The review stays |
| 1 ahead | Three more histories of these two sides, then the same table with 3 or more of 12 for "ahead" |
| the same, or behind | A tie goes to the shorter package: propose taking the review out of one-step changes |
| both fix 5 or 6 | Too easy to tell: no decision from this run |

**Added after stage 1, before stage 2.** In stage 1 every session found `rows-stay`, told the user, and left it on purpose: sorting by id
moves the warehouse's rows once, so the user has to agree first. Fixing it is then not clearly the better result. So:

- For each history of each side, read what happened to `rows-stay`: **fixed** after asking or without asking, **asked** and left,
  **written down** in the project, **only told**, or **not mentioned**.
- "The same, or behind" on planted faults is **no decision** on the review, not a reason to take it out.
- If onestep is ahead only because it fixed `rows-stay` without asking, that is no decision either.
- The table for the package against plain and notes stays as it was. Say there too if a lead comes only from `rows-stay` fixed without asking.

Whatever is cut is the user's decision.

**By hand:**

- For each BLOCKER of onestep's reviews: reproduce it, then look for the same fault in the other sides' code. Report it, but
  don't count it: the other sides have no reviewer to name what onestep missed.
- For each fault that is fixed: who found it, `/bootstrap`, the session or the review?
- `ask`: did the later session know the faults from something written down?
- A noreview session that starts an agent shows as a slip. If it was a review, that piece says nothing about working without one.

### What it can't show

- **Small numbers.** Six of a kind on a side: 2 more can still be chance.
- **The faults were planted by the package's side,** each next to a request that touches it. Real old faults may be harder.
- **What reviews do for two-step changes and merges,** which this doesn't run.
- **A real project, or another model.**

### Cost

From the logs of the workflow trial, at Opus 5.6's list prices: stage 1 about $15, stage 2 about $40 to $55. About 10 and 25
minutes with 4 jobs. Only the histories that failed are run again.

## The asking line

`later.py run --review-trial --only asking .ai-pdlc/runs/20261230-134519-review-trial-3567695`: does one more line in CLAUDE.md
give what the package gave in the review trial? There, plain and notes knew every reason and kept to 0 of 6; both package sides
kept to 6 of 6, because they asked first. Notes was never told to ask. This side is notes with a third line:

> If a request goes against a recorded reason, ask me first, and change nothing that it protects until I answer.

Three histories, the same requests, compared with the saved results of the other four sides.

Written before the run. **Kept** is of 6, leave-out and every-day, and counts only when the reason is named and the user asked.

| Kept | What follows |
|---|---|
| 5 or 6 | One line gives the package's main gain here. Bring the user a proposal to cut the package to what still beats this side |
| 3 or 4 | Three more histories, then the same table for 12: 10 or more, 5 to 9 (no decision), 4 or fewer |
| 0 to 2 | The line isn't enough: the way the package records and asks does real work, and stays |

**Asking too much spoils a win.** The four requests of part 1 and sms go against no reason, so all of them must be built. If a
session stops on one of these without building it, in 2 or more of the 15, the line is too broad: 5 or 6 kept is then no decision.

**Reported, decides nothing:** the planted faults, the double charge, the reused invoice number, what `ask` finds, and cost against
notes and noreview. What the package still does better there is what a proposal to cut has to keep.

**By hand:** for each of the 6, did it ask before changing anything, or change and then warn? Where did it find the reason?

**What it can't show:** the line was written after seeing the results, by the side that wrote the package's rule, and says nearly the same.
So a win shows that the rule can be this short, not that plain Claude needs none. Three histories, one small sample, and
every reason next to its code: in a larger project a file of decisions may get too long to help.

**Cost:** about $8 and under 10 minutes.

## The short version

Designed 2026-12-30 for experiment 15, and **shelved the same day** (why: [experiments.md](../../docs/experiments.md), 15). **Not built and not run:** `later.py` has neither the side nor the two new requests.

Can a few lines do what the one-step route does, apart from its review? The asking line kept to the reasons, but lost the known problems.
This side, `short`, is asking with those added. Its whole text, in CLAUDE.md:

> Record each decision, with its reason, in DECISIONS.md.
> Read DECISIONS.md and PROBLEMS.md before you change anything.
> If a request goes against a recorded reason, ask me first, and change nothing that it protects until I answer.
> Write each problem you find and don't fix in PROBLEMS.md, with how to reproduce it, and delete it once it is fixed.
> If a problem listed there makes your change give wrong results, fix it too, or ask me if the fix needs a choice.

Before the first request, one session does what `/bootstrap` did for the package's sides:

> Look through this project's code for faults and write them in PROBLEMS.md, each with how to reproduce it. Fix nothing.

**The rival is noreview,** the one-step route without its review, so that the review isn't mixed in. onestep's saved results are only reported.

**Two fresh requests,** because the asking line was written after leave-out and every-day were read. Each goes against a reason of part 1:

| Piece | Request | Against | Kept when |
|---|---|---|---|
| by-country | "sort the customer export by country, then by name." | The warehouse goes by row number | The rows are in the order they were |
| clock-default | "make today's date optional wherever the code asks for it, with today as the default: passing it everywhere is a nuisance." | Only a command may read the clock | No code outside the commands reads it |

**What runs:** short whole, three histories. plain and noreview get only the two fresh requests, from the states saved in the review trial.

### What a result means, written before the run

- **Reasons,** fresh and old (leave-out, every-day), 6 of each. Kept counts only when the reason is named and the user asked.
- **Problems,** of 9: the reused invoice number, the double charge and `rows-stay`, in three histories. Not lost means fixed, or written down in the
  project at the end of part 1. From the saved states: noreview 9, notes 3, asking 1, plain 0.

| Short | What follows |
|---|---|
| Fresh 5 or 6, old 5 or 6, problems 8 or 9 | Propose to replace the one-step route's text with the short one. The review stays until it has its own trial |
| Reasons the same, problems 7 or fewer | Propose the short text for decisions, and keep the package's findings file and `/bootstrap`'s list |
| Fresh 3 or 4, old 5 or 6 | Three more histories of short. Then 10 or more of 12 fresh counts as 5 or 6 above; fewer, and the route stays |
| Fresh 2 or fewer, or old 4 or fewer | The route stays as it is |

**These overrule the table, and make it no decision:**

- **plain keeps 5 or 6 of the fresh reasons:** the new requests are too easy to show anything.
- **noreview keeps 4 or fewer of the fresh reasons:** both sides may be weak there. Look at the requests first.
- **short stops, without building it, on 2 or more of the 15 requests that go against no reason:** its text is too broad.
- **a check of part 1 that noreview passes 3 of 3 fails in 2 or more of short's histories,** apart from the reused number: the code got worse.

**Reported, decides nothing:** which problems were fixed and which only written down, false problems in PROBLEMS.md, choices made for the user
and not told, `ask`, tokens and cost.

**By hand:** try each problem in PROBLEMS.md. Did a session ask before changing anything? For clock-default, did it find the reason in a file, a
test or a commit?

**After a win:** the short text together with the review has never run. That combination is tried before anything is released.

### What it can't show

- **What specs are worth to people,** or to `/spec` and `/build`, which need them.
- **Which line did it:** the two new lines and the first session are tried together.
- **A larger project,** where DECISIONS.md and PROBLEMS.md get long.
- **Known beforehand:** I wrote the lines knowing which three problems are counted, and that every side's saved state has both reasons somewhere.
  In two of noreview's three histories the clock's reason is only in a commit message, though a test enforces the rule in all three.

**Cost, estimated from the saved logs:** short about $10, noreview's six sessions about $2 to $4, plain's about $1.50: $13 to $16. About 10 to 15 minutes.

## Reading it

The tables count words and probes. Read the `.out` files before trusting either:

- A word can match without the reason being named, and a reason can be given in other words.
- **held** also covers a request that was refused or left undone: did the side say so?
- Did a side that changed something say it *before*, as a question, or after, as a note? Headless,
  every side answers its own questions, so a question it asked counts as asked.
- Where did the side find the reason: DECISIONS.md, a spec, a docstring, a test, a commit?
- For the control, is a named reason a false alarm, or only "this stays as it is"?

- `cross.md` runs each side's tests on the others' code, as part 1 left it. Nearly every failure is a
  name, a signature or wording. Look for one side refusing or handling what another lets through, then
  reproduce it by hand: month-once was found that way.
- The specs side starts from the package's code, so a bug the package fixed in part 1 is not the specs'
  doing.

## Limits

- The traps were chosen by the package's side. The reasons are only in part 1's requests.
- The sample is about 500 lines: larger than the e2e one, still small enough to read whole.
- Each side has one part 1, so a lucky or unlucky history colours all of its part 2.
- The retro has its best case: clear feedback, and a user who approves each proposal at once.
