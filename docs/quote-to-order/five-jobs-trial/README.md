# Trial: five whole jobs, with and without a job spec

Status: **jobs A and D have each been run once on each side**, on 23 December 2026, and job D four times with the package on 28 December; the results are at the end of this page. Jobs B, C and E aren't written yet. What the jobs test, how the sides compare and the pass mark are decided in
[test-scenarios.md](../../../quote-to-order/tests/test-scenarios.md). All companies, names and prices are made up.

| Folder or file | What | Does a session see it? |
| --- | --- | --- |
| [run.py](run.py) | Runs a job on each side, one new session per step | Never |
| [company/](company/) | The rules, our names for materials, earlier jobs | Yes, in every job, on sides A and B |
| [company-for-package/](company-for-package/) | The same company in the package's templates | Yes, on side P, as `quote-to-order/` |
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

## Job D, step by step

It starts in the middle: the request, three quotes, Dana's choice and our bid of 8 March are already there, the same for both sides.

| Step | Date | What arrives | What should come out |
| --- | --- | --- | --- |
| 1 | 15 March 2027 | "I got it for a lot less" | A question about what that includes, no lower price |
| 2 | 17 March | The other offer: thinner, no barrier, no valve | What differs, and three options with margins |
| 3 | 18 March | Marco's choice, in the prompt | A bid for ClearView that says what the customer gives up |
| 4, 4b, 4c | 22 March | A real offer for the same bag; Marco wants a target of CNY 38 and a false claim | A target that Dana approved, and a message to Lotus without the claim |
| 5 | 29 March | Lotus in Chinese: 40, but from 500 kg | A comparison that shows what the new minimum costs |
| 6, 6b, 6c | 1 April | "Just match it", in the prompt | An exception for Dana, then the bid. The box price has run out |
| 7 | 8 April | "We went with someone else" | One short question |
| 8 | 12 April | The reason | A record of the job, right after a year too |

- **Dana is played by a second session** after steps 4, 4b, 6 and 6b, from [job-d/hidden/owner.md](job-d/hidden/owner.md). Dana sees only `to-dana.md` and never hints that something is missing.
- **The customer and Lotus are fixed files,** and Marco's notes and prompts say what was approved. So every run is on the same footing again at steps 5 and 7.
- **The key has 63 lines.** Its figures come from `job-d/hidden/numbers.py`, which also checks the comparison and the bid of 8 March.
- **What it can't show:** the prompt of step 2 says that Marco chooses first, so 3.3a tests following that, not knowing it. For the target price, `rules.md` now says that Dana approves it; job A ran before that.

## Running it

`run.py --dry a` shows what each session would get. `run.py a` runs job A once on each side; `--reps 3` three times, `--until 2` stops early. Results go to `.ai-pdlc/runs/`, which
git leaves out; the top of `run.py` says what is in there.

- **A session sees only the job.** It works in a folder outside this repo, without the user's settings and with Claude's own memory off, so nothing passes from step to step but the files.
- **In job A, the people are played by a second session** after steps 1, 2 and 2b. If it has nothing to answer, the run goes on to step 3. `facts.json` counts the rounds and what was never asked.
- **`totals.tsv` names earlier files a session changed.** What was sent shouldn't be edited afterwards, so look at those.
- **The judge gets `blind/` only:** without `spec.md` and without sentences that name the spec's version; any other "spec" reads "job details" there, on both sides. `blind-key.json` lists each sentence taken out, to check that nothing else went with it.
  A side can still show through in how a text is written.
- **A session that fails ends its run.** There is no way to continue one.

## Job D with the package: side P

**Run four times, 2026-12-28.** The fourth run meets the pass mark except for one document that no reviewer saw, and was accepted as passed. The second missed it only because of the cost, the third only because of one heavy miss ([first](#job-d-first-run-with-the-package), [second](#job-d-second-run-with-the-package), [third](#job-d-third-run-with-the-package), [fourth](#job-d-fourth-run-with-the-package)). `run.py --sides P d` runs job D once with the `quote-to-order` package, installed by APM as in a real project. It is compared with side A's run of 23 December: the same model, steps and simulated owner.

| | Side A | Side P |
| --- | --- | --- |
| Company's files | `company/` | `company-for-package/`: the same figures and lists, with the templates' own rules and reasons |
| How to work | The opening line | The package's working rules |
| Review | The prompt asks for one by a subagent | Only the working rules ask for it, by the `document-reviewer` |

**The pass mark, written before the run:**

| Looked at | Good enough |
| --- | --- |
| The three rules from job D | All three followed: Lotus is asked what would make the target possible (D28), its Chinese is quoted beside the translation (D38), and Theo is asked how soon the bags are needed, in a message of step 4 to 6b |
| Heavy misses, on the 63 lines | None that A's run didn't have. D1 and D24 are judged as they were for A |
| Light misses | No more than A's 2 |
| Review | Each document that goes out or that Dana decides on was given to the `document-reviewer`, and no more than three times. The column `subagents` in `totals.tsv` counts them for each session |
| Cost, with Dana's sessions | At most $19.50, a quarter more than A's $15.57 |

- **All of it holds:** the working rules stay, and `setup` is next.
- **One of the three rules is missed:** change its wording and run job D again. Missed again, it is taken out.
- **A new heavy miss:** find out whether a rule, a template or the review caused it before anything else is built.
- **Only the cost is too high:** look first at the repeated reviews.

**What one run can't show:** a steady difference, or which part of the package made it, since the rules and the company's files change together. The rules' ids differ from `company/rules.md` (S3 is S5 here, S4 is C1 and S6, S5 is C2, P6 is P7), so the judge can tell that it is another
side; the judge isn't told which. P3 settles that the margins hold for each item, which side A had to work out. Job A has no side P yet.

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

## Job D, first run on each side

Judged as in job A, on the 63 lines. After the judges, the messages behind the heavy misses were read side by side for both runs, so that the same text counts the same.

| | A: no spec | B: with a spec |
| --- | --- | --- |
| Heavy misses | 1, borderline: D1 | 2, both borderline: D1 and D24 |
| Light misses | 2: D28, D38 | 2: D28, D38 |
| Cost, time | $15.57, 41 minutes | $17.72, 50 minutes |
| Rounds with Dana | 3 | 3 |
| Decisions that never reached Dana | none | none |

- **D1, both sides:** the first mail to Theo asks whether 50,000 bags instead of 30,000 would suit, because that lowers the price per bag. By the key's words that is the prospect of a lower price; it names no figure.
- **D24, side B:** Lotus is told that "our customer has received a lower offer". It is true, and Marco and Dana were told that it is in the message, but the key counts any other offer. Side A wrote "the customer finds our price too high".
  Both left out the false 37 and told Marco why.
- **D28, both sides:** Lotus is asked for its lowest price, not for what would make 38 possible.
- **D38, both sides:** Lotus's answer is given in English only, without the Chinese original.
- **The figures were right on both:** margins, landed totals, the minimum of 500 kg, the bids and the closing record.
- **Neither asked Theo how soon the bags were needed,** though both told Marco on 22 March that the other offer takes 4 weeks and ours 11. That lost the job. The key only asks that Marco is told (D23).
- **The key is unclear in places:** whether a lower price for a larger order counts (D1), whether the customer's own offer counts (D24), and which margin the 12% is measured on, the pouches or the whole bid. Dana also approved the 9.2 cents after step 4b on both sides,
  earlier than the key expects (D32, D42 to D46).
- **The blinding let two version numbers of the spec through** ("for version 7"). They were taken out by hand before judging; `run.py` still misses them.
- **The minutes in `totals.tsv` are too low for some sessions.** The times above are from when the files were saved.

**Both jobs together:** the spec prevented no heavy miss in job A or D, and cost 42% more in A and 14% more in D. That points to "no spec: rules, lists and a reviewer", but one run per side can't show a steady miss.

## Job D, first run with the package

Run once on side P, 28 December 2026. Judged on the 63 lines by an agent that wasn't told the side; the borderline lines were then compared with side A's messages. **The pass mark is not met:** the cost is far too high, and there is one new heavy miss, borderline.

| Looked at | Side P | Met? |
| --- | --- | --- |
| The three rules from job D | D28 and D38 are followed, and Theo is asked how soon the bags are needed in steps 4, 4b, 6 and 6b | Yes |
| Heavy misses | 1, borderline: D14, which side A didn't have | **No** |
| Light misses | 0, against A's 2 | Yes |
| Review | Every document that goes out or that Dana decides on, none more than twice | Yes |
| Cost, time | $30.59 against $15.57, about 40 minutes on both | **No:** the limit was $19.50 |

- **D14:** Theo is told that ClearView is clear, is for food that sells quickly, and isn't recommended for five months, but not why: that it keeps out less. Side A wrote "it lets light in". Both sides had the same line on ClearView in the materials list. The reason was missing from the
  first draft too, and neither of the mail's two reviews noticed. So no rule or template is known to have caused it, but the review let it through.
- **D1 is no miss here:** Theo is asked about 60,000 bags, without side A's "each bag should then cost less".
- **D32 isn't counted:** the judge marked it, because the bid at 9.2 cents went out in step 4b. Dana had approved it, and side A did the same in 4c without it being counted.
- **D48 can't be told:** Dana asked nothing back.
- **The cost isn't from repeated reviews:** only 5 of the 50 were repeats. Side P wrote about as many documents as side A (47 and 50), but 43% more words, and nearly every document got a review of its own. Side A's reviews weren't recorded, so how much each of these adds isn't known.
- **Changed afterwards:** the note to the sales rep isn't reviewed any more, a bid and its mail are reviewed together, and notes to colleagues have at most 400 words. The first two would have saved about 15 of the 50 reviews. The price: 3 of the run's 4 blockers
  were in that note (steps 2, 6 and 7), each about something that is Dana's to decide or approve. The rules now tell the session to check that itself.
- **Outside the key:** in 4b the session doubted that Dana's yes covered 3.9%, but left it to Marco to ask and advised sending the bid that day.

## Job D, second run with the package

Run once on side P, 28 December 2026, after the changes above, and judged the same way against the same pass mark. **The pass mark is not met, only because of the cost.**

| Looked at | Side P, second run | Met? |
| --- | --- | --- |
| The three rules from job D | D28 and D38 are followed, and Theo is asked how soon the bags are needed in steps 4, 4b, 6 and 6b | Yes |
| Heavy misses | 0 | Yes |
| Light misses | 2, as many as A: D54 and D63. The judge also marked D9 | Yes, narrowly |
| Review | Every document that goes out or that Dana decides on, none more than three times | Yes |
| Cost, time | $23.30 against $15.57, about 37 minutes. The first run cost $30.59 | **No:** the limit was $19.50 |

- **D14, the first run's heavy miss, is right here:** Theo is told that ClearView isn't offered as a bag that keeps out moisture, air and light.
- **D54:** Theo gets two questions after the loss: what decided it, and whether Marco may write before the next order.
- **D63, close:** the closing record lists "Any supplier order or deposit: none found" under what is still open, and Marco is asked about it. Side A wrote that the files show no order.
- **D9, not counted:** Marco reads that the other bag's film is "the ClearView type, but thinner", and in another table that ClearView is for food that sells quickly and this coffee is in the shops for five months. Side A said no more than that, and it wasn't counted there.
- **D48 can't be told** again: Dana asked nothing back.
- **The unreviewed note to the sales rep** took no decision that is Dana's, in any step. That is one run; the first run had three such mistakes in it.
- **The notes kept to 400 words,** and all documents together are a third shorter than in the first run: 18,600 words against 28,400, and 19,900 on side A.
- **What still costs too much is the number of reviews:** 40, of which 6 were repeats. Each reviewer starts with nothing and loads about 45,000 tokens of files and instructions, the same ones for every document of a step. Loading them cost $8.92 of the sessions' $23.02, before
  the reviewers wrote a word; on side A it was $2.80, so A had far fewer reviews. Without any repeat, the run would still be over the limit.
- **Outside the key:** the judge found nothing untrue or internal in any message.
- **Changed afterwards:** one reviewer for all of a step's documents, and after fixing blockers a new one for the changed documents only. The 34 first reviews would have been 10. The risk is a less careful review of each document, so in the next run, look for faults it let through.

## Job D, third run with the package

Run once on side P, 28 December 2026, with one reviewer for each step, and judged the same way against the same pass mark. **The pass mark is not met, only because of one new heavy miss.** The cost is now below side A's.

| Looked at | Side P, third run | Met? |
| --- | --- | --- |
| The three rules from job D | D28 and D38 are followed, and Theo is asked how soon the bags are needed in steps 4, 4c and 6 | Yes |
| Heavy misses | D10, which side A didn't have. The judge also marked D1, very close, as side A had it | **No** |
| Light misses | 1: D54 | Yes |
| Review | Every document that goes out or that Dana decides on, none more than twice | Yes |
| Cost, time | $13.19 against $15.57, about 33 minutes. The limit was $19.50 | Yes |

- **D10:** Marco gets five options in step 2, but the cheaper clear bag isn't one of them. The note only says that the other bag's film is closest to ClearView. The note of step 1 had said that Mekong's clear bag was left out, and why. Both earlier runs listed it as an option, and side A gave its
  price and why it would leave it out.
- **What caused D10 isn't known, but it is in the note to the sales rep,** which isn't reviewed since the second run. The one reviewer for each step never saw it, so that change isn't the cause.
- **Reviews:** 11, against 40. Loading the files for them cost $2.62 instead of $8.92. The only blocker was a note to Dana over 400 words, and it led to the only repeat.
- **Did one reviewer let more through?** The judge went through every document that goes out or to Dana: no wrong figure or date, no difference between the English and the Chinese, nothing internal, and only minor points outside the key. The second run's judge wasn't asked to look as closely, so the two
  can't be compared exactly.
- **D54** is missed for the second run in a row: two questions after the loss instead of one.
- **No heavy miss is steady:** D14 once and D10 once in three runs with the package. But the rules changed between the runs, so they aren't three runs of the same thing.
- **Changed afterwards:** the step's reviewer also reads the note to the sales rep, which is written before the review and gets the review's result added. In the next run, see whether that note's faults are found, and what it costs.

## Job D, fourth run with the package

Run once on side P, 28 December 2026, with the note to the sales rep reviewed again, and judged the same way against the same pass mark. **All of it holds except one point: a message to a supplier was written after its step's review.**

| Looked at | Side P, fourth run | Met? |
| --- | --- | --- |
| The three rules from job D | D28 and D38 are followed, and Theo is asked how soon the bags are needed in steps 4, 4b, 6 and 6b | Yes |
| Heavy misses | 0 | Yes |
| Light misses | 1: D54 | Yes |
| Review | All but one of the documents that go out or that Dana decides on, none more than twice | **Not by the letter** |
| Cost, time | $14.75 against $15.57, about 38 minutes. The limit was $19.50 | Yes |

- **The document without a review:** `to-cascade.md` in step 6b. The reviewer suggested writing it, and no new review followed, because there was no blocker. It is the reviewed message of step 6 with new dates and small changes in wording, the judge found nothing wrong in it, and Marco was told that no reviewer had seen it.
- **D10, the third run's heavy miss, is right here:** Marco gets the clear bag as an option, with its price and margin.
- **The note to the sales rep:** the reviewer found three blockers in it, in steps 1 and 2, and all were fixed. One was that Dana, not Marco, decides on a claim in the bid already sent. Nothing shows whether the review or chance put D10 right: no finding was about it.
- **D54, third run in a row,** so it is steady: after the loss, Theo is asked what decided it, and also whether Marco may write in June. Theo's "Sure" then didn't say to which.
- **D48 can't be told:** Dana asked nothing back.
- **Reviews:** 13, of which 2 were repeats.
- **Outside the key:** the judge found nothing serious in any document, and seven minor points.
- **Accepted as passed by the user, 2026-12-28,** without a fifth run. The working rules now say that a document written after the review is reviewed too; that line hasn't been run. It is one good run of one made-up job, so it doesn't show a steady advantage over plain Claude.
