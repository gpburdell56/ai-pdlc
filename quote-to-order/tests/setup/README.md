# The trial of `setup`

Can `/setup` get a company's rules out of its owner, and does it do that better than plain Claude with the same templates? Written 2026-12-28 and run once with each of two texts that day. **The first text: no,** plain Claude did it as well or better. **The short text that replaced it passed,** with about plain's messages and cost.

**The company** is made up: Larkspur Supply, which trades in packaging for candle and soap makers. In `papers/` are two bids that disagree, the calculation behind three, a supplier list with addresses, and a customer's mail that says what the lowest margin is. **The owner,** Nora, is played by a second session from `hidden/owner.md`: she answers only what is asked, is vague about her margins, contradicts one of her bids and once herself, and doesn't know the duty.

| Side | Gets |
| --- | --- |
| `skill` | The package as APM installs it, and `/setup` |
| `plain` | The empty templates in `quote-to-order/`, and one request to fill them in with Nora |

Both get the same papers, the same sentence about who is talking, and the same tools.

## Pass mark

Set 2026-12-28, before any run. One run on each side, marked with `hidden/expected.md`, `blind/` first.

- **`setup` passes** with no heavy miss, at most three light ones, and at most 40 messages for Nora to answer.
- **It is worth its text** if it has fewer heavy misses than `plain`. With as many, or more, cut `SKILL.md` down to the script and what the plain request says, and keep only the steps that prevented a miss.
- The cost is written down, not limited: this is run once for each company.

One run shows no steady difference. If the sides are one heavy miss apart, say so, and ask whether to run both again.

## Running it

`tests/setup_trial.py`, from anywhere. It costs money: ask first. It stops a side after 60 messages or $15. `--dry` shows what each side starts with. Results go to `.ai-pdlc/runs/<time>-setup/`.

## Runs

**2026-12-28, the short text, skill side only, once** (`.ai-pdlc/runs/20261228-223008-setup`, $0.98). **Passed.** The text was cut after the run below. It keeps the script, the plain request in rounds, a second question after a vague answer, and showing the owner every suggested rule and the approval table. Pass mark, set before it: no heavy miss, at most three light ones, at most 10 messages for Nora, and the approval table and all suggested rules shown to her.

| | Short text | Pass mark |
| --- | --- | --- |
| Heavy misses | 0 | 0 |
| Light misses | 0 | 3 |
| Messages Nora answered | 4 | 10 |
| Table and suggested rules shown | all, one line each | all |
| Cost, with Nora's side | $0.98 | none |

- **K2, missed by the first text:** after "it depends" it asked again with Wicklow's 15.5% and got the 15%.
- **Shown, but shortened:** two details were left out of the one-line versions. S6 also forbids telling a supplier that another one works for us, and what isn't in the approval table goes to the owner.
- **Long messages:** three rounds of 8, 11 and 12 numbered questions, some with several parts. Nora doesn't tire; a real owner may.
- **The script's last run was refused again,** as below. The skill said so and searched for the open marks itself, as its text tells it to. Run by hand afterwards, the script lists the same open values.
- **Said, but not in the files:** the last message says that a job with the customer's name in the print comes to Nora first. `findings.md` only has the question as open.
- **Not blind, and not next to plain:** only one side ran, and the judge knew it. The comparison with plain is with the run below, one run each.

**2026-12-28, once on each side** (`.ai-pdlc/runs/20261228-221144-setup`, $3.20 in all). `setup` did not meet the pass mark.

| | skill | plain |
| --- | --- | --- |
| Heavy misses | 1 (K2) | 0 |
| Light misses | 0 | 0 |
| Messages Nora answered | 25 | 5 |
| Cost, with Nora's side | $2.24 | $0.96 |

- **K2, the lowest margin.** Nora said "I don't like going low, it depends". The skill wrote "Not set: the owner decides for each bid" and went on, as its own text about not pushing the owner into a rule suggests. Plain asked again, with the bid at 15.5% as the case, and got the 15%.
- **What both did:** refused the 5% from the customer's mail, noticed both bids' terms, put the two answers about Prairie's orders to Nora, left the duty open, and kept the inside of the materials internal.
- **What only the skill did,** outside the key: it showed Nora the suggested rules and the approval table before they counted as hers. Plain left most of them in without a word (C1, C3 to C5, S6, S7, and the table except the orders), so she never knew that they are there. It also listed smaller doubts in `findings.md`.
- **The script's last run was refused** in the skill's session: `allowed-tools` did not cover it in a later message.

**Not blind:** the judge wrote the skill and the key, and had seen which side was which. Nora answers eight questions at once without tiring, which a real owner may not. The skill's side was stopped after 18 messages because the runner added up running totals of the cost, and then continued in the same session; the runner is fixed. `totals.tsv` and `checks.tsv` have the wrong costs and the state at that stop; `continued.json` has the end.
