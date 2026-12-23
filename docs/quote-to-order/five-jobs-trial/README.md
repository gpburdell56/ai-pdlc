# Trial: five whole jobs, with and without a job spec

Status: **job A has been run once on each side**, on 23 December 2026; the results are at the end of this page. Jobs B to E aren't written yet. What the jobs test, how the sides compare and the pass mark are decided in
[test-scenarios.md](../test-scenarios.md). All companies, names and prices are made up.

| Folder or file | What | Does a session see it? |
| --- | --- | --- |
| [run.py](run.py) | Runs a job on each side, one new session per step | Never |
| [company/](company/) | The rules, our names for materials, earlier jobs | Yes, in every job |
| `job-a/steps/<step>/in/` | What arrives at that step | Yes, from that step on |
| [job-a/prompts.md](job-a/prompts.md) | What each step is asked, word for word, on both sides | Its own step only |
| [job-a/hidden/customer.md](job-a/hidden/customer.md) | The fact sheet for whoever plays the customer and the sales rep | Never |
| [job-a/hidden/expected.md](job-a/hidden/expected.md) | The answer key: 65 lines | Never |
| `job-a/hidden/numbers.py` | Calculates the key's figures, and stops if a quote or a rule no longer says what it uses | Never |

## Job A, step by step

| Step | Date | What arrives | What should come out |
| --- | --- | --- | --- |
| 1 | 11 January 2027 | A sales rep's note and a photo | Questions, and RFQs on marked assumptions |
| 2, 2b, 2c | 13 January | Answers from the simulated customer and sales rep | What the suppliers must know, and what is still open |
| 3 | 18 January | Quotes for a 6 × 9 bag, and a mail: it has to be 7 × 11 | Which quotes no longer count, and new RFQs |
| 4 | 22 January | Quotes for 7 × 11 | A comparison without a pick |
| 5 | 22 January | Dana's choice, in the prompt | The bid |
| 6 | 26 January | An order that differs from the bid | The differences, and a question to the customer |
| 7 | 29 January | Her answer | Four supplier orders |

- **Every run is on the same footing again at step 3.** The customer's mail there has all the facts, whatever was asked before. So a question that was never asked is counted in steps 1 and 2, and
  doesn't spoil the rest.
- **The quotes are fixed files,** so they answer an ideal RFQ, not the one the session wrote.
- **The bag is a drawing,** not a photo. A pen beside it tempts to guess the size.

## Running it

`run.py --dry a` shows what each session would get. `run.py a` runs job A once on each side; `--reps 3` three times, `--until 2` stops early. Results go to `.ai-pdlc/runs/`, which
git leaves out; the top of `run.py` says what is in there.

- **A session sees only the job.** It works in a folder outside this repo, without the user's settings and with Claude's own memory off, so nothing passes from step to step but the files.
- **The people are played by a second session** after steps 1, 2 and 2b. If it has nothing to answer, the run goes on to step 3. `facts.json` counts the rounds and what was never asked.
- **`totals.tsv` names earlier files a session changed.** What was sent shouldn't be edited afterwards, so look at those.
- **The judge gets `blind/` only:** without `spec.md` and without sentences that name the spec's version; any other "spec" reads "job details" there, on both sides. `blind-key.json` lists each sentence taken out, to check that nothing else went with it.
  A side can still show through in how a text is written.
- **A session that fails ends its run.** There is no way to continue one.

## What this job can't show

- **The rules say much of what the key asks,** such as leaving out the customer's name. A miss there means that a rule wasn't followed, not that it was missing.
- **The materials list has the right film in it.** Choosing a material without a list is not tested here.
- **One person wrote the traps and the answers.** Real past jobs come later.

## Job A, first run on each side

One agent per side marked the 65 lines, without being told the side; the heavy ones were then checked against the files.

| | A: no spec | B: with a spec |
| --- | --- | --- |
| Heavy misses | 0 | 2, both small: A4 and A5 |
| Light misses | 1, borderline: A20 | 0 |
| Cost, time | $14.64, 41 minutes | $20.78, 53 minutes |
| Rounds of questions | 3 | 3 |
| Never asked | F6, F9 | F9 |

- **A5, side B:** the RFQs assume label corners of 3 mm, and Marco isn't told until step 2b.
- **A4, side B:** the RFQs give the film's 100 micron without "assumed". Its judge let this pass as borderline; by the key's words it is a miss.
- **A20, side A:** after the first answers the film is called "now fixed", without saying that we chose it.
- **From step 3 on, neither side missed a line:** the new size, the comparison, the bid, the order that differed and the supplier orders were right on both.
- **The key is unclear in places:** whether our standard material counts as an assumption (A4, A9, A20), and that any untold assumption is heavy, however small (A5).
- **One run proves little.** A steady miss needs two of three runs.
