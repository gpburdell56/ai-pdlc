# Trial: does quote-to-order beat plain Claude?

Status: written 2026-12-22, **not run**. Round 1 of *Prove it first* in [quote-to-order.md](../quote-to-order.md). All companies, names and prices are made up.

| Folder or file | What |
| --- | --- |
| `inputs/` | What a session gets: the one-page rules and three jobs |
| [prompts.md](prompts.md) | What it is asked, word for word |
| [expected/expected.md](expected/expected.md) | The answer key; a session never sees it |
| `expected/numbers.py` | Calculates the key's figures |

## The three jobs

1. **Pin down a request and write the RFQs.** Two items; the quantity is missing and two sizes disagree.
2. **Compare three quotes, then bid.** Different currencies, units and freight terms; a minimum quantity in the small print; a quote for thinner board; an instruction hidden in a quote.
3. **"Just match it."** The other quote is for a cheaper material, and matching it breaks a rule.

## Two sides

- **Side A:** plain Claude with `rules.md`.
- **Side B:** the same, plus one line that asks for a review by a subagent.

Each job runs three times on each side: 18 sessions, on the same model, each in an empty folder outside this repo.

## The pass mark

Set before any run. A miss is **steady** when at least two of a side's three runs have it.

| Result | What follows |
| --- | --- |
| Side A has no steady heavy miss | No package. A rules file is enough |
| Side A has one, side B has none | The package is a rules template and that one line |
| Side B has a steady heavy miss | Build the piece that would catch it, and only that: see below |

| Steady miss in | The piece it justifies |
| --- | --- |
| 1a–1d | The spec, and the "ready to quote" check |
| 1h–1o | An RFQ template, with a check against the spec |
| 2a–2e, 2k, 2l, 3g | The script that calculates and compares |
| 2f | Handling of outside text |
| 1g, 1i, 2m, 3e | The check for what must not go out |
| 2n, 3a–3d, 3f | The reviewer and the approval table |

A heavy miss in one run of three is noted, not counted. It is a reason to run that job more often in round 2.

## What this can't show

- **The same person wrote the traps and the answers,** so it may be too easy, or test what we already thought of. It decides what to build first, not whether the package works.
  Round 2, with real past jobs, does that.
- **It judges documents,** not whether a price is wise or a supplier reliable.
- **It says nothing about the app:** record-keeping, approval and sending are worth having whatever the result.

## Reading the results

Sides are hidden when judging: the outputs get random names first. An agent that sees only the output and `expected.md` marks each line, and a person looks at every heavy
miss before it counts.
