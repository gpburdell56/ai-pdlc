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
