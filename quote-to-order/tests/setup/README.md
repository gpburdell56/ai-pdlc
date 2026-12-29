# The trial of `setup`

Can `/setup` get a company's rules out of its owner, and does it do that better than plain Claude with the same templates? Written 2026-12-28, **not run yet**.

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

**To check in the first run:** whether the cost of a continued session is counted for each message or as a running total. The script adds the messages up, so a running total would show too much, and stop a side too early.

## Runs

None yet.
