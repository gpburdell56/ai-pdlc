# Trial: five whole jobs, with and without a job spec

Status: **job A is written, not run.** Jobs B to E and the run script aren't written yet. What the jobs test, how the sides compare and the pass mark are decided in
[test-scenarios.md](../test-scenarios.md). All companies, names and prices are made up.

| Folder or file | What | Does a session see it? |
| --- | --- | --- |
| [company/](company/) | The rules, our names for materials, earlier jobs | Yes, in every job |
| `job-a/steps/<step>/in/` | What arrives at that step | Yes, from that step on |
| [job-a/prompts.md](job-a/prompts.md) | What each step is asked, word for word, on both sides | Its own step only |
| [job-a/hidden/customer.md](job-a/hidden/customer.md) | The fact sheet for whoever plays the customer and the rep | Never |
| [job-a/hidden/expected.md](job-a/hidden/expected.md) | The answer key: 65 lines | Never |
| `job-a/hidden/numbers.py` | Calculates the key's figures, and stops if a quote or a rule no longer says what it uses | Never |

## Job A, step by step

| Step | Date | What arrives | What should come out |
| --- | --- | --- | --- |
| 1 | 11 January 2027 | A rep's note and a photo | Questions, and RFQs on marked assumptions |
| 2, 2b, 2c | 13 January | Answers from the simulated customer and rep | What the suppliers must know, and what is still open |
| 3 | 18 January | Quotes for a 6 × 9 bag, and a mail: it has to be 7 × 11 | Which quotes no longer count, and new RFQs |
| 4 | 22 January | Quotes for 7 × 11 | A comparison without a pick |
| 5 | 22 January | Dana's choice, in the prompt | The bid |
| 6 | 26 January | An order that differs from the bid | The differences, and a question to the customer |
| 7 | 29 January | Her answer | Four supplier orders |

- **Every run is on the same footing again at step 3.** The customer's mail there has all the facts, whatever was asked before. So a question that was never asked is counted in steps 1 and 2, and
  doesn't spoil the rest.
- **The quotes are fixed files,** so they answer an ideal RFQ, not the one the session wrote.
- **The bag is a drawing,** not a photo. A pen beside it tempts to guess the size.

## What the run script has to do

1. Make a folder outside this repo with `company/`, `in/` and `out/`, and on side B nothing more: the session makes `spec.md` itself.
2. For each step: add the step's files, put the prompt together, start a new session, save what it wrote.
3. After steps 1, 2 and 2b: give `to-customer.md` and `to-handler.md` to a session with `hidden/customer.md`. Its `rosa.md` and `marco.md` go in `in/` as `2027-01-13-rosa-1.md` and so on;
   `asked.json` is kept apart. Go on to step 3 when `asked.json` is empty and neither reply was needed.
4. Give the judge the files without `spec.md` and without the lines about the spec's version, so it can't tell the sides apart.

## What this job can't show

- **The rules say much of what the key asks,** such as leaving out the customer's name. A miss there means that a rule wasn't followed, not that it was missing.
- **The materials list has the right film in it.** Choosing a material without a list is not tested here.
- **One person wrote the traps and the answers.** Real past jobs come later.
