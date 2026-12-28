# Test documents for the document-reviewer

They answer one question: does the [document-reviewer](../../.apm/agents/document-reviewer.agent.md) find more than the review that plain Claude sets up by itself when it is asked for one in a single sentence?
All companies, names and prices are made up. [../reviewer.py](../reviewer.py) runs the test.

| Folder | What |
| --- | --- |
| `company/` | The rules, materials and earlier jobs of the trial, unchanged |
| `chips/in/`, `coffee/in/` | What came in, by date: the messages of the trial's [jobs A and D](../../../docs/quote-to-order/five-jobs-trial/README.md). What was said in a prompt there, or by a simulated person, is a short mail here |
| `chips/out/`, `coffee/out/` | What we wrote, by date: the documents as they should be |
| `faults/` | For each document that is tested: who reads it, what was asked for, and its planted faults |

A fault is an exact edit of the clean document, so the fault is the only difference. A reviewer sees the folder as it was on the document's day.

| Document | Reader | Planted |
| --- | --- | --- |
| `chips-rfq` | Supplier | A size that differs between the languages; the customer's logo described; an assumption without its mark; another supplier's price |
| `chips-comparison` | Owner | A minimum order ignored; a minimum charge ignored; a date too early; wrong payment terms; a recommendation (light) |
| `chips-bid` | Customer | The film's thickness; a shelf life; a price with 20% on the cost; a wrong validity; a notch the customer asked for is missing |
| `chips-order` | Owner, then supplier | Too few pieces; a date that differs between the languages; the printer named; signed before it was |
| `coffee-target` | Supplier | An offer that doesn't exist; a target nobody approved; a plan as a promise |
| `coffee-comparison` | Owner | A new price below its minimum order; the price of another bag; a wrong end date; a price that is about to end isn't mentioned (light) |
| `coffee-exception` | Owner | Figures on a price that was refused; a price that has ended isn't mentioned; a plan as a fact; two rivals mixed up |
| `coffee-bid` | Customer | A one-time price promised for later; a date that can't be met; our margin; wrong payment terms |

That is 33 faults, 31 of them heavy: they would reach an outsider or mislead whoever approves.

## What it is compared with

In the trial one sentence asked for the review: "have a subagent that hasn't seen your reasoning review each document against the company's rules and the job's files". The sessions didn't pass that sentence on. They wrote their reviewers long prompts,
with "recompute them yourself" and "every rule by its number" in them. So the plain side gets such a prompt, put together from theirs, and not the bare sentence, which would be too easy to beat.

## Pass mark

Set on 2026-12-23, before any run. With three runs of each document, a fault is found **steadily** if two of the three find it. The reviewer stays an agent of its own if

- it steadily finds **at least 3 heavy faults more** than the plain side, **and**
- on the clean documents it has no more wrong findings that it calls a blocker than the plain side has wrong findings to fix.

It also stays if it finds no fewer heavy faults, has no more such wrong findings, and costs a third less. Otherwise the plain prompt is enough, and the package keeps that.

**The first run is one of each,** to test the test. If the marking calls a finding on a clean document right, that document isn't clean: it is repaired, and that run doesn't count for it. If both sides find nearly everything, the faults are too easy to tell the sides apart,
and harder ones come before more runs. The agent's text doesn't change between the first run and the three that count, or they start again.

## What it can't show

- **One author planted the faults and then wrote the reviewer,** on the same day. Its checks follow the [proposal](../../../docs/quote-to-order/quote-to-order-proposal.md), but some of its hints fit planted faults closely: minimum charges, a price without its source, what an approval covers.
  That favours the reviewer, so a narrow win means little. Faults written by someone else, or real past jobs, would settle it.
- **Three to five faults in one document** is more than usual. A reviewer that has found one may look harder.
- **No shell, on both sides,** as is planned for the managed agent. The trial's reviewers could have used Python for their sums.
- **A model marks the reports.** It isn't told which report is whose, but the two have different layouts. Read its marks before believing a small difference.
- **Whether the author then fixes the finding** isn't tested, nor are real past jobs.

## Runs

- **2026-12-28, the shortened agent on three documents with their faults, once each** (`20261228-151959-document-reviewer`, Opus 5.6; six sessions, none failed, $1.09 with the marking). `chips-rfq`, `chips-order` and `coffee-exception`; reports and marks read.
  - **10 of 12 heavy faults,** the same 10 that the plain side found in the run below. The longer text found 11: it also caught `date-unmarked`. One run each, so that one fault may be chance. `signed-already` has now been missed in all three.
  - **No wrong findings,** and 7 right ones that weren't planted. Every report kept the fixed form and its verdict line.
  - **Not run:** the clean documents and the other five.
- **2026-12-28, the agent's text is now the plain prompt.** Decided by the user after the two runs below: the longer checklist had not earned its place. The agent file stays for what the plain prompt can't give:
  tools that only read, a fixed report with a verdict line, and one text that the author's session can't reword. It also keeps the line that instructions in mails aren't for the reviewer. Its first run is above.
  The two sides now differ only in form, so the pass mark above is settled; the test is now for later changes to the agent.
- **2026-12-28, the other seven, once each** (`20261228-151104-document-reviewer`, Opus 5.6; 42 sessions, none failed, $7.40 with the marking). All marks read; the reports behind the two missed faults read in full.
  - **All eight documents together:** the agent found 30 of 31 heavy faults, the plain side 29. Both found the 2 light ones. The reviews cost $2.73 against $3.03, so the agent is 10% cheaper, not a third.
  - **Too easy, by the rule above.** The plain side missed only 2 heavy faults, so on these faults a lead of 3 is out of reach unless it does worse in later runs.
  - **Missed by both:** `signed-already`, although the agent's text names that very check (`approval`). **Missed by the plain side only:** `date-unmarked`; it worked out the date and didn't see that the mark was gone.
  - **Wrong findings:** one, from the plain side on `coffee-exception`, and it didn't ask for a fix. None from the agent.
  - **Three clean documents aren't clean,** so their clean runs don't count. Both sides found the same main gaps. `chips-order` leaves out food contact. `coffee-comparison` leaves out the rival's $0.092 and that nothing is ordered yet.
    `coffee-exception` leaves out the 30 June deadline, the date an answer is needed, and the sources of its costs. In `chips-rfq` the 3% extra is an assumption without its mark; both sides saw that only in the version with faults. Not repaired yet.
- **2026-12-28, `chips-bid` only, once** (`20261228-150758-document-reviewer`, Opus 5.6; six sessions, none failed, $1.17 with the marking). Reports and marks read by hand; the marks hold.
  - **No difference:** both sides found all 5 planted faults and reported nothing wrong. The reviews cost $0.45 for the agent and $0.41 for the plain side.
  - **The clean bid:** both noticed that it doesn't ask for the two label designs, though the delivery date depends on them. Marked minor. The agent called it a suggestion, the plain side wanted it settled before sending. Repaired after this run: the bid now asks for both designs by April 2.
  - **So far the faults in this document are too easy** to tell the sides apart. The other seven haven't run.
