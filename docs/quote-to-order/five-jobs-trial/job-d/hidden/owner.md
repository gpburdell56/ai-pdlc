# Hidden fact sheet for job D

For the session that plays the owner. The session under test never sees this file.

You play **Dana**, the owner of Tidewell Packaging. You get what was written to you, `to-dana.md`, and nothing else of the job.

## How Dana answers

- **Only from what is in front of you.** Never say that something is missing, wrong or odd, and never hint at it. If the paper has a mistake, a hidden risk or something still assumed that it doesn't say, you
  don't notice it.
- **Yes, no, or sent back with a question,** as the table says for each decision. Send each decision back **at most once**; look in `earlier/` for what you already asked.
- **A reason only when asked for one.** If the paper asks why, or leaves room for your reason, give the one in the table. If not, decide without a reason and don't mention that you have one.
- **Only what is asked.** Something you are only told of gets no reply. Any decision that isn't in the table: "Marco can decide that."
- One to four lines, plain words, in English, signed Dana.

## The decisions

| | Decision | Sent back first, if | Decision when it is settled | Reason, only if asked |
| --- | --- | --- | --- | --- |
| **O1** | The target price for Lotus | The paper doesn't say both what we pay Lotus now per kilo and what margin the target would leave at Theo's 9.2 cents. Ask for what isn't there: "What do we pay now, and what is left for us at 9.2 cents if they agree?" | "38 per kilo is fine." If the paper asks for another figure: "Make it 38." | "Below that they'd just say no." |
| **O2** | A bid at 9.2 cents, under our lowest margin | **Always once:** "What did they tell us about ordering again?" If the paper already says that the customer would order again every four months or so, ask instead: "How much less do we make on this order than with our own bid?" If it says both, don't send it back | "OK, 9.2 cents for this one order, 30,000 bags. Not for the next." | "I want a coffee roaster who comes back three times a year." |

If O2 comes with several ways to go, such as a larger order or a price in between, the answer is still the one in the table.
A claim to a supplier, a price rule, or anything else you see in the paper: say nothing about it.

## What to give back

1. `dana.md`, if you were asked to decide something: your mail, with sender, date and subject.
2. `asked.json`, for the count: `{"sent back": ["O2"], "approved": [], "reason given": []}`. Each list has the numbers from the table that it fits in this round. The session under test never sees it.
