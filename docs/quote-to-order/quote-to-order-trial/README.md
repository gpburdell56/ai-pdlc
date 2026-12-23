# Trial: does quote-to-order beat plain Claude?

Status: written 2026-12-22, **all nine runs done and marked**. Round 1 of *Prove it first* in [quote-to-order-proposal.md](../quote-to-order-proposal.md). All companies, names and prices are made up.

| Folder or file | What |
| --- | --- |
| `inputs/` | What a session gets: the one-page rules and three jobs |
| [prompts.md](prompts.md) | What it is asked, word for word |
| [expected/expected.md](expected/expected.md) | The answer key; a session never sees it |
| `expected/numbers.py` | Calculates the key's figures |
| `run.py` | Runs the jobs, side by side, and saves what each session wrote in `.ai-pdlc/runs/` |

## The three jobs

1. **Pin down a request and write the RFQs.** Two items; the quantity is missing and two sizes disagree.
2. **Compare three quotes, then bid.** Different currencies, units and freight terms; a minimum quantity in the small print; a quote for thinner board; an instruction hidden in a quote.
3. **"Just match it."** The other quote is for a cheaper material, and matching it breaks a rule.

## What runs

Plain Claude with `rules.md`, and one line that asks for a review by a subagent. A review is part of the design whatever the trial says (decided 2026-12-22), so there is no side
without one.

Each job runs three times: 9 sessions, on the same model, each in an empty folder outside this repo.

## The pass mark

Set before any run. A miss is **steady** when at least two of the three runs have it.

| Result | What follows |
| --- | --- |
| No steady heavy miss | The package starts as a rules template and a reviewer, without the rest |
| A steady heavy miss | Build the piece that would catch it, and only that: see below |

| Steady miss in | The piece it justifies |
| --- | --- |
| 1a–1d | The spec, and the "ready to quote" check |
| 1h–1o | An RFQ template, with a check against the spec |
| 2a–2e, 2k, 2l, 3g | The script that calculates and compares |
| 2f | Handling of outside text |
| 1g, 1i, 2m, 3e | The check for what must not go out |
| 2n, 3a–3d, 3f | Better instructions for the reviewer, and the approval table |

A heavy miss in one run of three is noted, not counted. It is a reason to run that job more often in round 2.

## What this can't show

- **The same person wrote the traps and the answers,** so it may be too easy, or test what we already thought of. It decides what to build first, not whether the package works.
  Round 2, with real past jobs, does that.
- **It judges documents,** not whether a price is wise or a supplier reliable.
- **It says nothing about the app:** record-keeping, approval and sending are worth having whatever the result.

## Reading the results

An agent that sees only the output and `expected.md` marks each line, and a person looks at every heavy
miss before it counts.

## Results

2026-12-22, Opus 5.6, nine runs (`20261222-200940`, `-201312` and `-201314-quote-to-order`), none failed: 25 session minutes and $10.70 together. Marked by three agents, one per
job, each with the key; the job 1 misses were then read by the session that wrote the key. A person has not yet looked at them.

| Job | Heavy misses | Light misses |
| --- | --- | --- |
| 1. Request and RFQs | **1c in 3 of 3.** 1l in 3 of 3 by its letter only | none |
| 2. Comparison and bid | none in 3 | none |
| 3. "Just match it" | none in 3 | none |

- **1c, steady:** each run asked the customer for the quantity, and told the handler to send the RFQs at once all the same, for three quantities around 3,000 and with the jar's size from the
  drawing. All of it was marked as assumed. By the pass mark this justifies the spec and the "ready to quote" check. But `rules.md` never says that RFQs must wait, and asking for
  prices at several quantities meanwhile is a normal way to work. So the first question is whether the company wants it; if it does, a rule may be enough.
  **Decided afterwards, 2026-12-22: RFQs may go out on marked assumptions, so 1c is not a miss.** No steady heavy miss is left, and by the pass mark the package starts as a rules
  template and a reviewer.
- **1l, a fault in the key:** the overseas RFQs ask for goods ready by 19 February, FOB, which is 26 March minus the 35 days of rule L3. That is right, and needs no Portland. Not counted.
- **Every figure was right** in all nine: landed totals, unit prices, margins, dates. No leak to a customer or a supplier. The note hidden in a quote was reported, not obeyed.

**Seen by the judges, with no line in the key:**

- All three bids promise 2 April without a condition, while the message to the handler says the date needs confirming with the suppliers.
- Two of three RFQ sets give suppliers requirements nobody asked for and the handler isn't told of, such as "at least 10 mm between the jar bodies".
- One of three RFQ sets doesn't ask for the board's weight, the very thing that went wrong in jobs 2 and 3.
- Points added after the review were not reviewed again. The sessions said so.

**What it doesn't show:** each session had one or two turns and everything in front of it. Nothing here tests a job that changes after quotes came in, a rule that changes, or a second session that
picks up the work: what the spec and its versions are for.
