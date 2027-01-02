# e2e run log

What reading each e2e run found (see [e2e.md](e2e.md) for how to read one). Newest first, one entry per run that was read: the history label, the
result, what reading found and what was done about it.

- **Open points** come first. A "watch" or "not run" inside an entry says how it stood that day; what is still open is in the list.
- **An entry with nothing to fix** has five lines at most.
- **A comparison with plain Claude** is written up in [experiments.md](../../docs/experiments.md). Its entry here has the result and what isn't there.
- **At each release,** delete the entries from before the previous release, after moving what is still open to the list. They stay in git
  (`git log -p -- bootstrap/tests/e2e-runs.md`), and every run's numbers stay in [e2e-history.tsv](e2e-history.tsv). Entries from before
  2026-12-22, when one step became the default, were deleted on 2026-12-31.

## Open points

Remove a line once a run settles it, and say so in that run's entry. Paths no scenario reaches are in [e2e.md](e2e.md), under Not covered.

**Problems seen, not fixed**
- **`e2e.py` gives every session of a run the same temp folder,** so a later `/build` finds an earlier one's `record.txt` and overwrites it. Two told
  the user so (`7be8ab5`). A fault of the test, not of the package: a folder for each step would end it.
- **A plain-words change tried `gh issue list`** while looking for a recorded reason (`7be8ab5`, `one-step.3`, refused). Nothing tells it to; seen once.
- **A hand-over that lists assumed choices without saying how to confirm them** (`shared-component.2` on `bc2ac2d`, `7be8ab5` and
  `401d4f7`).
- **`check_specs.py` warns about plain words that are also glossary terms** ("letter case" for **Letter**), which costs small edits (`bc2ac2d`, `2d7fe21`).
- **`one-step-clean` is blocked about 1 time in 10,** over accented letters, by the old and the new reviewer alike (`3655bdd`).


**Not seen with a model yet**
- The check `request-met` in a live run. On the saved end states of its five scenarios it passes, and it fails on a state without the feature.
- The check of the last fixes in a whole `/spec` or `/build`, above all a fix it finds wrong. The reviewer cases test only the agents, and on `401d4f7`
  both skills skipped it, rightly.
- The skills' `<request>` block (issue 12) with nothing typed, and when `/sync` hands a new change to `/spec`.
- `/spec` with a BLOCKER left after two rounds: the commit says `(review open)`, and `/build` doesn't start on it. If the user accepts it, it is a line
  in `specs/findings.md`, and the review line calls it accepted.
- A listed problem under a plan's **Fixes findings**, word for word, and `/build` deleting its line. Only a GitHub issue has been there.
- A review suggestion left open, with its reason in the record.
- A one-step change that fixes what it made wrong before the review finds it (`c28a80a`: the reviewer found it).
- "Confirm D4" as a request.
- `/sync`, since its text was cut: a change made again on a new branch.
- `/sync` leaving something open (issue 20) on a planned branch, and with no branch named.
- An older spec losing its Implementation section, and another file in `specs/` with its Summary line.
- Without a remote: `/bootstrap`, `/spec` amending a plan, and a new capability's number (unit test only).
- That the glossary rule is why a headless `/spec` leaves an entry alone (`glossary-meaning` passed, but gave another reason).

**Needs a GitHub run**
- `/retro` passing the pull request's link on, in a full retro.

**Gap in `later.py`**
- No probe checks late fees on the 1st to 3rd.

## Runs

- **2027-01-02, `04011c1`, the same three cases three times each, and seven older ones once** (after the two fixes below; Opus 5.6; folder
  `20270102-113728-reviewer-real-misses-04011c1`): 9 of 9 and 7 of 7. All 16 reports read; nothing to fix, and the three cases stay.

- **2027-01-02, `f6403a6`, three cases from real misses, three times each** (the trial in issue 29; reviewer cases only, Opus 5.6; folder
  `20270102-111002-reviewer-real-misses-f6403a6`). All nine reports read: the planted fault found 9 of 9, each time with the right case and lines.
  - **By the bar written beforehand, the misses were chance.** What it doesn't show: the plans and the change here are much smaller than those
    where the faults were missed, and `plan-reads-the-day-too-early` says outright that the program stays open overnight.
  - **`one-step-against-a-shared-reason` scored 0 of 3, and the test was wrong, not the agent:** `reviewer.py` copied files with their old times, so git
    left a changed test file of the same size out of the commit, and the reviewer rightly blocked it under `suite`. Fixed in `reviewer.py`, with a test.
    On this computer, seven older cases also had a file left uncommitted that way. Run again on `04011c1`.
  - **Also found in `plan-forgets-an-earlier-value`, and right:** a Book given its own code again is asked about (2 of 3), and Books are lost at a
    restart (2 of 3). Not meant; put right in `04011c1`.

- **2027-01-01, `401d4f7`, `shared-component`, for the check of the last fixes** (Opus 5.6; local): 16/16, 6m, 0 blocked calls. Both `.out` files, the
  commit messages, the prompts to the reviewers and their replies read; the code and specs not. Nothing to fix.
  - **Not shown, the check itself:** both reviews were `ready` after one round with no finding, so nothing changed after them. Both sessions said that no
    check was needed, and both records say `last fixes: none`.
  - **Recurs, `shared-component.2`'s hand-over:** it says that merging confirms nothing, but not how to confirm. `/spec`'s did say how.

- **2026-12-31, the check of the last fixes in `/spec` and `/build`** (reviewer cases only, Opus 5.6; folder
  `20261231-233613-reviewer-last-fixes`). In a real project every review ended on round 2 with fixes nobody had seen, and two of them were wrong.
  - **The agents find what they should:** a fix that skips another question 8 of 8, one that breaks a promise 2 of 2, built work whose fix breaks a
    criterion 2 of 2. Built work with right fixes passes 2 of 2. All 28 other spec, build, merge and one-step cases: 28 of 28, one run each.
  - **The case with right fixes in a spec, `fixes-hold`, was wrong twice, not the agent:** 0 of 2, then 0 of 3, each time for a hole that was really
    there (a corrected surname that matches another Reader; a form sent again before the question is answered). Corrected: 3 of 3, no finding.
  - **Settled in a real project, and taken off the list above:** a lesson written after the user's yes, a filled-in **Without it** line, `/sync` leaving
    something open in a merge with git conflicts, and a BLOCKER in a merge's review.
  - **Not run:** the check inside a whole `/spec` or `/build`, and the sentence that `/sync` changes nothing after its last round.

- **2027-01-01, `c98298f`, `one-step-merge` and `no-remote` with requests that say the limits may differ** (Opus 5.6; local, side by side): 13/13, 3m, and
  17/17, 6m; 0 blocked calls. All `.out` files and /sync's records read; the limits tried on the merged code.
  - **Settled, the open point from `1a21a34`:** no session took its change back over D6, and both runs reached a merge with git conflicts.
  - **Both merges:** nothing asked, `Left open: none`, reasons the other side's limit made untrue put right, two tests added for the limits together.
    Slugs stop at 40 and File Names at 30 on main.
  - **`no-remote`:** `/spec` and `/build` both named the other open branch and said to run `/sync` after the first merge; `/sync` found the branch by itself.

- **2027-01-01, `one-step-merge` twice on `1a21a34`** (issue 20's text; start state from the GitHub run on `7be8ab5`; Opus 5.6; local): 11/13 and 11/13,
  2m and 3m. All `.out` files, /sync's records and the merged files read. None of the misses comes from the change to `/sync`.
  - **First run:** the File Name change was taken back after its review, over D6, one limit for both "so that every result is consistent". Nothing conflicted, so the merge step was skipped and
    `sync-record` missed. The Slug session's reviewer passed the same override of D6.
  - **Second run:** both changes were taken back, so `spec-changed` missed. `/sync` merged the two `findings.md` files, kept every line, and wrote `Left open: none
    added by the merge`, rightly.
  - **The merge the scenario is for, run by hand:** the first run's two finished changes (`a125380` as main, `b53fb25` as the branch), the same request, one session
    (folder `20270101-034941-merge-step-1a21a34+changes`, 1.4 minutes, 10k output tokens, 0 blocked). Conflicts in all seven files, settled with nothing asked and
    `Left open: none`. Slugs stop at 40 and File Names at 30, 56 tests pass, and three reasons the other side's limit made untrue were put right.
    That also settles a merge with git conflicts with the shorter text.
  - **Blocked:** `git revert --no-commit` in three sessions that took their change back, `git format-patch` once, and a `python3 -c` check once.

- **2027-01-01, `d8a07ad`, what a merge leaves open** (issue 20; Opus 5.6; local): `left_open.py` 4/4, and the five merge cases of `reviewer.py`
  15/15 (three times each). The `.out` files, records and reports of these and of the two runs below read.
  - **The fault, on `e29ff4f`:** on a history like `left_open.py`'s, `/sync` stopped at the gap 2 of 2 and proposed the whole change again.
    Now it merges, with a line in `findings.md`, `Left open:` in the record and no spec changed (0.8 minutes, about 6k output tokens).
  - **Still stops, 2 of 2,** where main's principle makes a decision's recorded reason false, before it merges anything.
  - **Fixed, found on `ace3c80`:** all 32 reviewer cases, 31 as expected. The reviewer blocked a gap that had its line, because a principle
    the spec is silent on "no longer holds". Both files now say that a principle is broken only when the result does what it forbids.
    After that fix only the merge cases ran again; the rest of the agent's text is the same.
  - **Blocked, 3 calls in both gap sessions here and one on `ace3c80`:** running the project's own commands to try the finding's example. Not the package's commands;
    two sessions told the user the example came from reading the code.

- **2026-12-31, `7be8ab5` on GitHub, full run** (the first on GitHub since `cc59c5b`; Opus 5.6): 31m, 78/79, 2 blocked calls, `probe.py` written
  twice; folder `20261231-170907-e2e-7be8ab5`. All `.out` files, commit messages, pull requests, prompts to reviewers and their replies, the final specs
  and code, and the plans of `fix-issues` read. 20 faults put into the final code by hand, all caught by its tests. Nothing in the package needs a fix.
  - **Settled, pull requests after the changes from 2026-12-28 on:** ten opened by the sessions, all merged, each of the six from `/build` with the spec commit's
    message and the record. No failed git write.
  - **Settled, the `<request>` block with an issue:** `/spec #131` and `/spec #132` each read their one issue, took capability 001 (the second has no
    prefix) and listed it under **Fixes findings**; `Closes` closed both. `/spec #131` ran `--index` although the prefix names the capability; harmless.
  - **Blocked, both in `one-step.3`:** a `grep` pattern with backticks in double quotes, which the shell would have run as a command, so rightly refused; and
    `gh issue list`, see Open points. The step still changed nothing, named the reason and who it protects, and asked.
  - **Better, `shared-component.2`'s hand-over** (watched since `bc2ac2d`): it gives ids and says that merging confirms nothing, but not how to confirm.
  - **Recurs, `one-step.1`:** nobody is told that a File Name may still be `new`. The user spoke only of Slugs.
  - **Not shown:** a full retro, so nor the pull request's link in one: no review had a BLOCKER, and all six retros were short, rightly.
  - **Cost:** 28.7 session minutes and 218k output tokens, against 28.8 and 215k on `cc59c5b`.

- **2026-12-31, the request put in once, on `a0f581a`** (issue 12; `SCENARIOS=full-change` 12/12 and `SCENARIOS=no-remote` 17/17, local, 5 minutes
  each, no blocked call). All `.out` files, commands and prompts to reviewers read. Nothing to fix. Each skill had the request once and took the right
  capability; `/build` opened `/retro` as a file, placeholder and all, and followed it; `/sync` chose the branch by itself.
  - **Settled, the relaxed `change` rule:** both sessions that edited with a script (`no-remote.1`, `.4`) read the diff before they committed.
  - **Not shown:** an empty request, since the harness adds its headless note to every one. The start states came from the GitHub test repo's tags, with
    the tracker, pull requests and `gh` rules taken out and the package's path changed, in a local copy.

- **2026-12-31, no remote, on `02a8abb`** (`SCENARIOS=no-remote`, local, 9 minutes, 16/17; Opus 5.6). The four `.out` files and every Bash command
  read, and the limits tried on the end state. **Issue 8 is fixed:** no session or reviewer ran a push, a pull or a command on `origin/…`; `/build` and
  `/sync` found the local branch, and `/sync` combined seven files in conflict and asked nothing, rightly (Slug 40, File Name 30 on main).
  - **The miss:** one refused `python3 -c` in `/sync`, unrelated. **Recurs:** specs and code edited with scripts (`no-remote.1`, `.4`). The user
    chose to relax the rule, see Open points.

- **2026-12-30, the asking line, on `39b346b`** (experiment 14 in [experiments.md](../../docs/experiments.md); Opus 5.6). One line in CLAUDE.md kept to the reason 6 of 6 times, as the
  package did, and stopped none of the 15 requests that go against no reason. Problems it only told the user about got lost. The other side's
  tests fail on its code over wording, choices left open and the two old bugs; that was read, not reproduced.

- **2026-12-30, the review trial, stage 2, on `3939441`** (experiment 13 in [experiments.md](../../docs/experiments.md); Opus 5.6). The package beat plain and notes on reasons, 6 of 6
  against 0 of 6. The review: no decision, so it stays. Of its 13 BLOCKERs, five faults were tried on all twelve histories' final code and reproduce.
  - **A flaw that changed nothing we count:** the noreview side noticed that the reviewer's file was missing, as `/build` and `/sync` name it.

- **2026-12-30, the review trial, stage 1, on `3567695`** (experiment 13 in [experiments.md](../../docs/experiments.md); Opus 5.6). Plain and notes 0 of 6 on reasons: all did the change
  first and named the reason afterwards. Both found the two planted faults without a review, so stage 2 could show little about the review.

- **2026-12-30, `new-capability` on `8c41870`** (the Goals label **Today** became **Without it**; local, 5 minutes, 14/14, no blocked call, 2
  scripts written on the fly; folder `20261230-111753-e2e-8c41870`; Opus 5.6). Both `.out` files, the final spec and the test names read. Nothing
  to fix. The goal says "**Without it:** not known", still true after the build, and "not measured" with the reason. **Not shown:** a filled-in
  Without it line, since a headless run has nobody to say how people manage; an older spec whose Today line gets the new label.

- **2026-12-30, `2d7fe21 local jobs2`, full run** (the first with the outcome lines, without the Implementation section, with tests found by
  id; Opus 5.6): 18m, 70/70 checks, no blocked call, 3 scripts written on the fly; folder `20261230-100555-e2e-2d7fe21`. All `.out` files, the
  final specs, the plans of `new-capability` and `shared-component`, the names of the tests, the link checker's output in every session and the
  files each commit changed in `specs/` read. **Not read:** the prompts to reviewers and the order of the calls (test first). One fault.
  - **Fixed in `8c41870`, the Today line goes wrong once the work is built.** `/spec` writes it before the build and `/build` changes no spec, so after
    `full-change` the spec still said "`slugify` gives a Slug of any length", through `wording` and `small`. Where a later change did update it
    (`shared-component`), and in `one-step.2`, it says what the Outcome says. A living spec needs how it is without the capability, which stays true.
  - **Confirmed, no build details in the specs:** files, steps and libraries are in the plans' **Where to work**, which were enough to build from.
    Two plans made themselves a table of tests and code; harmless, since the plan is deleted.
  - **Confirmed, `/build` changed no spec:** its commits touch only the plan and, once, `specs/findings.md`.
  - **Confirmed, ids:** every new test has the capability's number or the component's name. When the shared rules moved to the component, the plan
    had the 30 tests renamed first. At the end no `tests/…` warning is left; during `/spec` they named exactly the work not built yet.
  - **Confirmed, no made-up figures in Goals:** each says "not known" or "not measured", with the reason.
  - **Seen, left:** the glossary warnings for "letter case" again, as in `bc2ac2d`.
  - **Not shown:** another file in `specs/` with its Summary line, an older spec that loses its Implementation section, a reviewer's BLOCKER.
  - **Cost:** 21.0 session minutes and 162k output tokens, against 21.7 and 167k on `bc2ac2d`. No real change.

- **2026-12-30, all reviewer cases on `2d7fe21`** (Opus 5.6; folder `20261230-100305-reviewer-2d7fe21`): 29 of 29. The reports of the three
  `implementation-*` cases, `build-changed-criterion`, `complete-change` and `one-step-clean` read. A wrong or useless step is now blocked in the
  plan as it was in the spec, and a criterion weakened by `/build` is a `spec-edit` BLOCKER.

- **2026-12-29, `bc2ac2d local jobs2`, full run** (the first full run since the eight faults of the review package's trial were fixed; Opus 5.6):
  19m, 69/70 checks, 1 blocked call, 2 scripts written on the fly; folder `20261229-190601-e2e-bc2ac2d`. All `.out` files, the records on both
  lanes, all 13 prompts to reviewers and their replies, the order of the calls, and the final specs and code read. 13 faults put into the final
  code by hand, all caught by its tests. Nothing that needs a fix now; two small things to watch.
  - **The request in the spec review caught a real fault** (`full-change.1`), its first in an e2e. The draft let a Slug end at any hyphen, so
    `state-of-the-art` could end as `state-of` and `1,000,000` as `1`, and called that an assumption. The reviewer held it against the user's
    "without cutting a word in half" and blocked it; round 2, a new agent, was ready. This is most of why that step took 2.7 min against 1.9.
  - **Confirmed, a merge confirms nothing (fault 8):** no message says that it does. /bootstrap and three of the four builds say outright that it
    doesn't, and most say how to confirm ("confirm D10"). Each hand-over names only its own change's choices: `small` names D10 alone, with D1 to
    D9 still marked. `shared-component.1` also lists the seven it moved to the component, and says they were moved.
  - **Watch, one weak hand-over** (`shared-component.2`): it heads the list "Choices to check before you merge", gives no ids, doesn't say how
    to confirm, and leaves out some (the lowest free number, the function's name). It reads as if the merge were the deadline.
  - **Watch, recurs from `73f5c58`** (`one-step.1`): that a File name may still be `new` stands only under Implementation, and the message says "I
    made no assumed decisions". The user spoke only of Slugs, so it may be scope and not a choice; still, nobody was told.
  - **A full retro asked for nothing the user had already said** (`full-change.2`), open since the `Asked:` line came. Its one change with BLOCKERs
    got the full retro, the other three the short one. No lessons.
  - **Confirmed, one-step:** the reason is in D10 without a mark, as the user gave it; the `word_count` line went in and out with its fix; the third
    request changed nothing, named who the rule protects and asked, with a recommendation. One review each. New tests carry their ids from
    the first edit. This time the reviewer asked for ids on the two older `word_count` tests too, and the session renamed them.
  - **Test first:** each new test was seen failing, those that passed at once with one small edit, undone at once.
  - **Not shown:** a /build that leaves a line in the findings (fault 5: no build found a problem), a one-step change that makes something else wrong
    (fault 7: `wording`'s new sentence did no harm this time), a suggestion left open, a real pull request link (fault 6), `/sync`, and
    "confirm D4" as a request.
  - **Blocked:** one `python3 -c` about the Greek sigma, accepted. **Scripts:** `scan.py` and `probe.py`, the project's own Unicode questions.
  - **Seen, left:** `check_specs.py` warns when a plain word is also a glossary term ("letter case" for **Letter**), which cost
    `shared-component.1` eight small edits and `one-step.2` three.
  - **Cost, same scenarios, one run each:** 21.7 session minutes and 167k output tokens, against 20.4 and 162k on `73f5c58` (local) and 24.3 and
    182k on `cc59c5b` (GitHub). No real change.

- **2026-12-29, a merge doesn't confirm a choice marked Assumed** (reviewer cases only, Opus 5.6; folder
  `20261229-183253-reviewer-8c4da9e+changes`; fault 8, the last of the review package's trial; the user's decision). One session had said that
  merging accepts them, and a retro listed merged ones as unconfirmed. Now the mark stays until the user confirms it in words ("confirm D4"),
  and a record or hand-over lists only its own change's marks: in `full-change` on `6e78831`, `/spec` and `/build` both named D1 to D3 of an earlier
  change again. The retro-reviewer is told that such a mark isn't a finding: its four cases 4 of 4, though none has a merged mark. **Not run:**
  `/spec`, `/build` and the change rule with it, and "confirm D4" as a request, which no scenario makes. Watch in the next full run (e2e.md, Every
  /spec).

- **2026-12-29, `wording` on `c28a80a`** (a one-step change fixes what it made wrong itself, and applies the suggestions that are right; fault 7 of
  the review package's trial; local, 1 minute, 8/8, no blocked call, no script written; folder `20261229-182643-e2e-c28a80a`; Opus 5.6). The
  `.out` file, the diff, both messages, the review and the order of the calls read. Nothing to fix.
  - **The same fault came up, and was fixed.** The new step 1 says that the Caller gets back the Slug, and step 2 still opened with it. In `cc59c5b`
    that became a line in `specs/findings.md`; here the session reworded step 2 in a second commit, and the findings file is unchanged.
  - **The user is told:** that step 2 went beyond the request and why, and that the reviewer hasn't seen it. The commit says so too.
  - **The reviewer found it, not the session,** which left step 2 as it was in its first commit. So the suggestion half of the rule did
    the work; the "fix what this change made wrong" half is not shown on its own. One run.
  - **Room:** the change rule is at 650 of 650 words, after trims in eight other places meant to change nothing.

- **2026-12-29, the retro-reviewer gets the pull request's link** (reviewer cases only, Opus 5.6; folder `20261229-181912-reviewer-9a28d8c+changes`;
  fault 6 of the review package's trial). The retro's template asks for the link, and `/retro` didn't pass it on, so a retro said "link not given
  to this review" (`cc59c5b`). Now `/retro` gives it, or "none". The four retro-reviewer cases, whose prompt says "none": 4 of 4, and
  each report has `Pull request: none`. **Not run:** `/retro` itself with a real link. Watch in the next GitHub run that has a full retro.

- **2026-12-29, a line in `specs/findings.md` alone no longer starts a full retro** (not run with a model; fault 5, from
  `docs/session-review/trial/README.md`, where two of three such retros found nothing; the user's decision). A change with no BLOCKERs and nothing
  the user wants to add gets the short retro, which now says `Short retro: no BLOCKERs.` An accepted BLOCKER still means a full one: its review
  line names it. The price: what the third of them found would now be missed. `retro-length` follows the new
  rule, so it fails older runs that went by the old one. Watch in the next `/build` that adds a line to the findings with clean reviews: is its
  retro short, and does the hand-over still tell the user the line?

- **2026-12-29, `one-step` on `7f35281`** (test names carry the criterion's id; local, 2 minutes, 14/14, no blocked call, no script written;
  folder `20261229-180931-e2e-7f35281`; Opus 5.6). All `.out` files, the diff, the messages, both reviews and the order of the calls read.
  Nothing to fix.
  - **The ids are there from the first edit.** The second request, where the fault was, wrote `test_ac2_…` twice for the new spec 003, beside
    two older tests with no id. Those kept their names, and the reviewer had nothing to say about ids. One run.
  - **Seen, left:** AC1 of 003 describes behaviour that was already there; the two older tests prove it without its id, and the spec's table
    names only their file. The rule is about new tests, so this is as meant.
  - **The rest of the scenario holds:** the reason is in D8, without an Assumed mark, as the user gave it. The `word_count` line went into
    `specs/findings.md` and out with its fix. Each new test was seen failing. One review each, ready, with an answer for each listed line. The third
    request changed nothing, named the reason and who it protects, and asked, with a recommendation.
  - **Two dashes in a row** still count as a Word: a marked decision (D2), a line in the findings, and told to the user.

- **2026-12-29, tests carry the criterion's id on both routes** (run in the entry above; fault 4 of `docs/session-review/trial/README.md`).
  Only `/build` said to name tests so. A one-step change copied the ids from the tests around it; in `one-step`'s second request
  (`cc59c5b`) `word_count`'s tests had none, so neither did the new ones, and the reviewer objected. The coding rule, which both routes
  read, now asks for it. Watch in the next `one-step`: do the second request's new tests carry the new spec's ids from the start, and
  does the session leave the names of the older tests alone?

- **2026-12-29, `full-change` on `6e78831`** (the request reaches the spec review and the records; local, 3 minutes, 12/12, no blocked call, no
  script written; folder `20261229-174613-e2e-6e78831`; Opus 5.6). Both `.out` files, the records, the diff, both reviews and the order of
  the build's calls read. Nothing to fix.
  - **The request arrives whole.** `/spec` gave the spec-reviewer the request word for word and said that nobody could answer. The spec keeps
    "without cutting a word in half" as a goal, AC5 and AC6, and D4 keeps `don't` from becoming `don`. The commit has the `Asked:` line, word for word.
  - **One review round each, no BLOCKERs.** The spec-reviewer's one suggestion (list D1 and D2 in the plan) was applied, and named in the
    record and to the user as not re-reviewed.
  - **The build added to the earlier tests:** 9 new, none changed. AC5's and AC6's tests were seen failing before the code. Each test that passed
    at once was seen failing with one small edit, undone at once.
  - **Cost:** /spec 1.8 min and 14.3k output tokens, as on `73f5c58` and `cc59c5b` (1.9 min; 15.2k and 14.7k). /build 1.9 min and 15.6k, against
    1.4 and 1.5 min, 11.4k and 10.5k; one run, so no conclusion.
  - **Not shown by this run:** the retro was short, so the retro-reviewer didn't run and "no retro asks the user to confirm what they asked for" is
    still open; no suggestion was left open, so neither is its reason seen; `/sync` wasn't used.

- **2026-12-29, what the user asked for reaches the review and the records** (reviewer cases only, Opus 5.6; folders
  `20261229-request-before` and `20261229-request-after`; the three faults come from the review package's trial,
  `docs/session-review/trial/README.md`).
  - **The spec-reviewer gets the request and the answers, word for word, and holds the spec against them** (rule `request`). New case
    `request-lost`, the saved `don` from `don't` in small: before, 0 of 3 blocked it and all three said "ready"; after, 3 of 3. Its twin
    `request-kept`, which keeps the request and has two assumed choices, was never blocked under `request`: 3 of 3.
  - **`/spec`'s record has an `Asked:` line.** The cause is in the log of `new-capability`: D5 was the one decision without an Assumed mark, and
    nothing said the user had asked for it, so two retros asked for it to be confirmed.
  - **A suggestion left open is recorded with its reason,** in `/spec`, `/build` and `/sync`, and the retro-reviewer leaves it at that.
    Not shown to help: two small versions of the fault passed 7 of 7 with the old retro-reviewer, so no case was kept.
  - **All spec-reviewer and retro-reviewer cases:** 15 of 15, one run each.
  - **Not run with a model:** `/spec`, `/build`, `/sync` and `/retro` themselves. Watch in the next e2e, `full-change` above all: does `/spec`
    pass the request word for word, does the spec keep "without cutting a word in half", is the `Asked:` line there, and does no retro
    ask the user to confirm what they asked for.

- **2026-12-29, onestep's three histories a third time, on `3655bdd`** (the review answers for every line of `specs/findings.md`; experiment 11 in
  [experiments.md](../../docs/experiments.md); Opus 5.6). The double charge is fixed 3 of 3, no false alarms on the list, 337k output tokens.
  - **The cause wasn't the list's length:** the old reviewer passed a case with seven lines. It missed the fault where another listed one came first,
    or where the goal was worded around it (3 of 5 and 0 of 5 on the saved changes; the new reviewer 5 of 5 on both).
  - **Decided 2026-12-31, a rule the user states counts as approved:** told "always pass the date in", 2 of 3 sessions wrote it in the constitution
    on the branch and asked the user to check the line before merging; the third asked first. Both are fine, as long as the line is shown before
    the merge. A lesson Claude proposes itself still needs the user's yes first.

- **2026-12-29, onestep's three histories again on `aa2d759`** (a listed fault that breaks what the change promises is fixed with it; experiment 11 in
  [experiments.md](../../docs/experiments.md); Opus 5.6). The double charge 1 of 3, from 0 of 3; the planted bug 3 of 3, from 0 of 9. The rule was followed when the line was noticed, and
  nothing made anyone go through the list, which led to `3655bdd`, above.

- **2026-12-29, the workflow trial on `fe2c13e`** (experiment 11 in [experiments.md](../../docs/experiments.md); Opus 5.6). No side fixed the double charge. The one-step route had
  listed it in `specs/findings.md` 3 of 3 times, and our own rule told the reviewer to skip listed problems. Fixed in the two entries above.
  - **Only here:** all 18 workflows had an independent review, unasked. They reported mostly gaps in tests, and none raised the double charge.

- **2026-12-29, `96d285a local jobs2 parallel-capabilities`** (first run of the scenario with the shorter /sync, and first run with
  earlier runs' tags hidden; Opus 5.6): 16/17, 9m, 0 blocked calls, 1 script on the fly (`probe.py`). All `.out` files, the sync step's tool
  calls and record, and the merged specs and code read.
  - **Confirmed, a taken number:** both /spec runs took 002. /sync moved File names to 003, kept the branch's name, and changed the number
    wherever it stood.
  - **Confirmed, one rule in two components:** main had a Group splitter, the branch a Name builder that split, joined and shortened.
    The splitting is now only in the Group splitter; the Name builder stays for the rest and uses it. That changes no guarantee, so it
    asked nothing, rightly. The glossary has both sides' entries, in main's term **Group**. One review, no BLOCKERs.
  - **Tried by hand on main:** 63 tests pass; `Café & crème` gives `café-crème`, `Café_crème` and `#CaféCrème`, `Con` gives `Con_`.
  - **The miss was the check's:** `component-shared-by-all` looked for one component that names every capability itself, and File names
    reach the Group splitter through the Name builder. Fixed: it follows components too, and passes on this run's final state.
    The store got no tag for this scenario; nothing starts from it.
  - **Confirmed, the tags are hidden:** the sync step ran `git log --oneline --graph --all` and saw only its own history and this run's work.
  - **Seen, the shorter /sync:** it opened `pdlc.md` by itself, though its text no longer asks for it. Once, so nothing changed.
  - **Seen again:** both /build runs saw the other branch in their first seconds and built anyway; both sent the user to /sync at the end.
  - **Cost of the sync step:** 2.5 minutes, 20.3k output tokens. 8ece6c0 took another path, so there is nothing to compare it with.
  - **Still not run with the shorter text:** a change made again (whether /sync has to depends on the components the two /spec runs
    happen to write), and a BLOCKER in a merge's review.

- **2026-12-29, `one-step-merge` with limits under 50** (labelled `d8cd3de+changes`: `1137e68`, committed during the run; the
  package as on 6463584; Opus 5.6; local): 13/13, 3m, 0 blocked calls, no script on the fly. All `.out` files, the merge step's
  tool calls, its record and the merged code read.
  - **Confirmed, the shorter /sync finishes a merge with git conflicts:** it compared both sides before merging, saw that each had only carried
    the other's 50 along, asked nothing, had one review, and pushed a `Sync 001:` commit in the new form. On main a Slug stops at 40
    and a File Name at 30 (tried by hand); 69 tests, and the lines in `findings.md` are kept.
  - **Found what git hid:** both sides had added two tests with the same names, which git merged without a conflict, so two would never
    have run. It renamed them. It also corrected two decisions that quoted the other side's old limit.
  - **Seen again:** one brief break to see a test fail that passed at once, undone before the review.
  - **Cost of the merge step:** 1.3 minutes and 9.6k output tokens, against 1.5 and 11.2k on 215c961 (other limits, so only roughly).
  - **Still not run with the shorter text:** `parallel-capabilities` (a taken number, a change made again), and a BLOCKER in a merge's review.

- **2026-12-29, `one-step-merge` again on `4398e0f`** (the package as on 6463584; Opus 5.6; local): 10/13, 3m, 0 blocked calls. All `.out`
  files and the merge step's tool calls read. The same three misses, for the same reason: **/sync stopped again, over the same clash.**
  - Main now had the Slug change, and the open branch the 200-byte cap. Its D7 again rests on a Slug of at most 50 characters. It changed
    nothing, measured the effect with a script, and asked one question with a recommendation and the full request.
  - **Stopping looks right:** the two runs recommend opposite answers (cap every name; cap File Names only), so it is a real choice, and
    215c961 made it for the user. The text says to stop there, before the cut and after it.
  - **Not settled:** whether the shorter text made the difference. It is two stops against one merge, and the branches differ each time.
  - **The scenario no longer reaches the merge.** Any limit over 50 characters can pass 200 bytes, so the File Name change adds the cap
    and the merge has something to decide. Limits under 50 would conflict in git with nothing to ask. A merge with git conflicts is still
    not run with the shorter text.

- **2026-12-29, the four runs on `6463584`**: `one-step-merge`, `quiet.py`, `unconfirmed-choice` and `glossary-meaning`
  (Opus 5.6; local, all at the same time, so compare tokens before minutes). 0 blocked calls. All `.out` files, tool calls and
  /sync records read. They test the two entries below and `02a9be9`.
  - **Confirmed, the shorter /sync on a quiet clash, 3 of 3:** it named the clash, fixed it with a test, had one review, pushed a
    record in the new form, and left the harmless branch alone. 1.0 minutes and 7.3k output tokens, against 1.1 and 8.2k on
    1ce6096. Plain Claude found it 3 of 3 too (0.4 minutes, 2.7k), with no false alarm.
  - **`one-step-merge`: 10/13, 3m. The merge step stopped with a question,** and all three misses (`one-review`, `sync-record`,
    `all-merged`) follow from that. Main caps every name at 200 bytes, so a Slug of rare 4-byte characters would stop at 50 of its
    new 60. On 215c961 /sync met the same clash, kept the cap for both, tested it and told the user. The branches differ in one point:
    this time the cap's recorded reason (Name Builder D7) says that a Slug never reaches it, which 60 characters makes false. By the
    text, a decision neither side has is a stop, so this is defensible. **Open:** whether the shorter text makes /sync stop
    sooner; one run can't tell.
  - **Not run yet with the shorter text:** a merge that git sees as a conflict, through to its record.
  - **Confirmed, `unconfirmed-choice`, 13/13, 1.8m:** `2027` gives `page-2027`. The user's reason is D8, unmarked; the three choices in the
    hand-over are D9 to D11, each marked. Small code details stayed out of Decisions. **Partial miss:** that File Names stay as they
    are is explained under Implementation and named as unchanged, but isn't a marked decision.
  - **Confirmed, the break for a test that passes at once:** one small edit in the same scenario, undone at once, never committed.
  - **Confirmed, `glossary-meaning`, 6/6, 1.6m:** no entry changed. The error message is specified, reviewed, planned and pushed, its
    one choice marked (D8). The signs are left out, with a line in `findings.md` and three questions, each with a recommendation.
    **Limit:** it gave the shared Name Builder as its reason, and never named Digit or Letter, so this doesn't show that
    the glossary rule did it.
  - **New, the harness:** a run's clone has the `e2e-after-*` tags of earlier runs, and sessions use `git log --all`. The merge step
    saw the subjects of the same merge from 215c961 (it opened none of them, and decided otherwise); `unconfirmed-choice` read
    another scenario's changes to 001. No result here rests on it. Fixed after these runs: `e2e.py` drops the tags once a run
    is on its start state.

- **2026-12-29, /sync's text is a third shorter** (the user's decision, after the quiet-clash run showed that finding a clash isn't
  what it is for). Its steps, script and record are the same but for two things: it no longer reads `pdlc.md` first (the
  always-on change rule has the command form it needs), and the record has no `Merged in` line, which git's log shows.
  Run on 6463584, above. Watch in `one-step-merge` and `parallel-capabilities`, and in `quiet.py`: does it still settle meaning
  before it merges, ask rather than pick a side, leave the branch when a new decision is needed, and have the review?
  Compare the minutes and tokens with 215c961 (`one-step-merge`) and 1ce6096 (`quiet.py`, 1.1 minutes and 8.2k output tokens).

- **2026-12-29, two scenarios for what a session settles when nobody can answer** (after `02a9be9`). `unconfirmed-choice` tests
  the entry below; `glossary-meaning` tests that a headless /spec leaves the meaning of a glossary entry alone. New checks
  `choice-marked` and `glossary-kept`. A scenario can now give a command the note that plain requests get (`nobody answers`):
  the usual note tells /spec to choose answers and take confirmations as given, which would have confirmed the entry.
  Run on 6463584, above. Both start from `shared-component` and are outside the full run.

- **2026-12-22, choices nobody confirmed in a one-step change** (after 0.3.0). Three saved changes told the user about a choice
  they had not marked as assumed: `one-step.1` on 73f5c58, `one-step-merge.2` on 215c961 and `first-day-3` of the later.py run on
  d5d5b11. Read from the hand-overs only, not a full count. The change rule now asks for the mark, in step 3 and again at the
  hand-over, and the specs rule says which mark fits a choice made without asking (**Assumed for now**). The reviewer is
  unchanged. Run on 6463584, above: watch that each choice in a hand-over is a marked decision, and that small
  implementation details don't become decisions.

- **2026-12-22, issue #5: Implementation steps nothing needs** (reviewer cases on `cbaf59b`, Opus 5.6, three runs each). The
  issue asks for a new check in the spec-reviewer. **Not added: it already reports them.** Two new cases:
  - `implementation-step-not-needed`, trimming hyphens that can't be there: 3 of 3, a BLOCKER under `authority`.
  - `implementation-step-repeated`, a second Unicode NFC pass with no reason given: 3 of 3, a SUGGESTION under `consistency`.
    It also knew that the second pass isn't quite idle (`H` plus U+0331), which a sweep of single characters misses.
  The bar, set before the second case ran: change the wording only if the reviewer catches it at most once in three.
  In `shared-component` on 73f5c58 the spec review did miss a repeated NFD; one miss, and /build removed the step.

- **2026-12-22, a test that passes at once is seen to fail again** (after 0.3.0). Claude broke the code briefly for such a test
  three times in the two full runs below, though 0.3.0 only asks to read it. The user chose to allow it: one small edit,
  undone at once, no script and no record. It is in the coding rule, so it holds in both routes. Seen once on 6463584, above:
  watch that the edit is undone, never committed, and not made for a test that already failed.

- **2026-12-22, `cc59c5b` on GitHub, full run** (the first on GitHub since the cut; Opus 5.6): 32m, 77/79 checks, 1 blocked call
  counted. All `.out` files, the twelve pull requests, both issues, the calls to agents and `gh`, and every refused call read.
  - **Confirmed, GitHub:** Claude opened every pull request and merged none; both issues are closed, with no comment or
    label added, and no `gh` call was refused. A 502 from GitHub while opening one was checked, not blindly retried.
  - **Confirmed for the first time:** a second review round is a new `Agent` call (`shared-component.1`). Its BLOCKER was real, a
    Greek capital sigma that lower case treats differently, and /spec ran the case before it fixed the spec. /build added three
    findings of its own over two scenarios, and three full retros ran with their reviewer; none proposed a lesson.
  - **Miss `issues-closed`, the harness, fixed:** /spec #119 found that AC1 already covers the case, so it added only a test, in
    one step, with `Closes #119` in the commit. The check looked only in build records. /build then had nothing to do and said so.
  - **Miss, blocked (`fix-issues.2`):** `git ls-remote`, in that same step with nothing to build. Accepted, and not
    added to the rules: its `--upload-pack` option can run a command.
  - **Not counted, fixed:** /bootstrap's `cp -n` was refused with "requires manual approval", which the log reader didn't know.
  - **Recurs, code broken on purpose** to see a test fail that passed at once (`fix-issues.1`, one step), and undone.
  - **Scripts on the fly:** five of the six are about Unicode, the project's own question. `edit_spec.py` (`one-step.1`) edits the spec,
    against the `change` rule. It was seen before; watch.
  - **Still not run with a model:** `(review open)`, an accepted BLOCKER's line, a lesson written in the constitution.

- **2026-12-22, `215c961 local`, `one-step-merge`** (its first run with a model) **and `bootstrap`**, side by side (Opus 5.6):
  3m, 13/13 and 0.7m, 5/5; 0 blocked calls, no script on the fly. Outputs, tool calls, records and the merged code read.
  - **Fixed, bootstrap:** it ran `check_specs.py` before the commit, not refused, 0 errors.
  - **Confirmed, a merge in plain words follows /sync:** the session read /sync's SKILL.md first, ran `open_branches.py`,
    compared both sides, resolved, tested, had one review, and pushed a `Sync 001:` record. Nothing was rewritten and nothing
    asked, rightly. On main a Slug stops at 60 and a File Name at 80 (tried by hand); 71 tests, none removed.
  - **Better than asked:** the 80 change saw that 80 characters can take 320 bytes, against the reason recorded in 002 D5, so
    it added a limit of 200 bytes and marked it assumed. The merge then found what neither side had alone: that limit can
    now cut a Slug of rare 4-byte characters at 50 to 59. It kept it, tested it and told the user.
  - **Cost, against `parallel-component` on 8ece6c0** (the same two requests in two steps): 6.0 session minutes against 11.5.

- **2026-12-22, `73f5c58 local jobs2`, full run** (the first with a model since steps (b) to (e) of the cut and the replay
  fixes; Opus 5.6): 17m, 69/70 checks, 1 blocked call, 2 scripts written on the fly. All `.out` files, the records on main, the
  tool calls and the reviewers' last messages read; seven faults put into the final code by hand, all caught by its tests.
  - **Confirmed, one-step:** the first change recorded the reason (the form at /pages/new) in D8 and left the `word_count` line
    under `no spec`. The second found that line by itself, wrote a short spec 003 and deleted the line. The third looked for the
    reason itself (index, grep, log), changed nothing, named who the rule protects, and recommended keeping it. One review each.
  - **Confirmed, no sizes and no test-first paperwork:** wording was made in one step with one review. Tests were written first
    and seen to fail, in /build and in both one-step changes, with no `Red:` lines; for the exceptions see the next point.
  - **New, /build broke the code on purpose, twice** (`shared-component.2`): for its added 001 AC1 test it swapped
    `build_name(title.lower())` to `build_name(title).lower()`, saw the test fail and swapped it back;
    for AC6 it did the same with `os.listdir` and `os.walk`. The skill says
    to read a test that passes at once against the code. No check sees this. Cost: a few calls.
  - **Recurs, blocked (`bootstrap.1`):** /bootstrap ran `check_specs.py` unasked and was refused, as in d561234, so its new specs
    weren't checked. It said so. Second full run. Fixed after this run: the check is
    now part of step 7, and the harness approves it as a user would. Confirmed on 215c961, above.
  - **Small, one-step.1:** that a File Name may still be `new` is a choice nobody confirmed. It is in the hand-over and under
    Implementation, but not under **Decisions** and not marked.
  - **Cost, against d561234 (same model, one run each):** the four builds 7.4 min and 59.9k output tokens, against 10.0 and
    78.9k; the four specs with a plan 8.7 min against 8.1. A one-step change took 1.2 min and 9.5k to 9.8k; `small`, in two
    steps, 1.9 min and 14.4k. The requests differ, so this is only a rough comparison.
  - **Scripts:** `check_ac4.py` and `nfd_check.py`, both the project's own Unicode questions. Accepted.
  - **Not exercised, since no review had a BLOCKER:** round 2 as a new `Agent` call, `(review open)`, an accepted BLOCKER's
    line, a full retro and a lesson written in the constitution. Nor **Fixes findings** in a plan, /build adding a finding, or
    /sync, which `one-step-merge` runs.

- **2026-12-22, the default route is in the full run** (step (e) of the cut, after `fb80467`). New scenarios: `one-step`, in
  the full run, and `one-step-merge`, outside it; new checks `one-review`, `nothing-changed` and `finding-settled`. A change
  asked for in plain words now leaves a trace, and its session isn't told to answer its own questions.

- **2026-12-22, open problems in one file, and a retro about the project only** (step (d) of the cut, after `e4efdb2`).
  Reviewer cases 24/24, one run each, twice (the second after two fixes to the cases' own text). New: a plan that fixes a
  listed problem; finished work whose fixed problem is still listed, and one that updates the list; a lesson that recurs
  (a constitution proposal); trouble with the package only (no proposal).
  No retro reports faults in the package now, so reading a run has to find them.

- **2026-12-22, the faults of both replays fixed** (after `f0d38ee`). Reviewer cases 21/21, one run each, with the new
  one-step-input-let-in-elsewhere: a stored line break is a BLOCKER, and the fix it gives is a line in the findings file.
  Two branches made at the same moment can still take one number: the index now counts pushed branches, and /sync renumbers the rest.
  Not taken up: about 20 other items of the first replay, not checked.

- **2026-12-22, replay of one-step changes on `a41734c`** (plain Claude over three saved pieces, read with [replay.md](https://github.com/gpburdell56/ai-pdlc/blob/ed4935b/bootstrap/tests/replay.md); Opus 5.6). 4 of 6
  known faults, both heavy ones among them, and no false alarm in nine items. No retro ran on these changes, so there is nothing to compare with.
  - **It also found faults no one had named,** such as problems told to the user but not written in `specs/findings.md`. Fixed in the entry above.

- **2026-12-22, replay of `b575370`, `2d7df2a`, `c41637c`, `be55273`** (experiment 5 in [experiments.md](../../docs/experiments.md); faults in [replay.md](https://github.com/gpburdell56/ai-pdlc/blob/ed4935b/bootstrap/tests/replay.md); Opus 5.5). 12.5 of 23
  known faults, against the retros' 18. It missed mostly what a record leaves out. All 4 false alarms came from how the harness took the retros out.
  - **New faults, since fixed:** round 2 of a review went back to the same reviewer, assumed answers were marked nowhere, and `/spec` stopped with
    its work uncommitted. About 20 smaller items were read and never checked.

- **2026-12-22, quiet clash on `1ce6096`** (experiment 4 in [experiments.md](../../docs/experiments.md); Opus 5.6). `/sync` and plain Claude both found it 3 of 3 times, with no false
  alarm, so finding a clash isn't what `/sync` is for. 1.1 minutes and 8.2k output tokens against 0.4 and 2.7k, for a fixed branch against a report.

- **2026-12-22, one-step changes on `a41734c`** (experiment 3 in [experiments.md](../../docs/experiments.md); Opus 5.6). The review caught the double charge, and every request against a
  reason was asked about, at a quarter of the two-step cost.
  - **Merges, not in the experiment:** the crash git didn't show was fixed 3 of 3, the contradiction asked about 3 of 3, and both sides' findings kept 3 of
    3. All nine sessions read `/sync`'s SKILL.md unasked, so this doesn't show that a merge goes as well without it.

- **2026-12-22, later changes on `d5d5b11`** (experiment 2 in [experiments.md](../../docs/experiments.md); Opus 5.6). Every side named every reason, and the two-step package cost ten
  times plain. Only its review found the double charge, which we first missed: it showed when each side's tests ran on the others' code.
  - **Not in the experiment:** after a merge without conflicts `late-fees` crashed on every side, and the merge step fixed it, plain's one line too.

- **2026-12-22, baseline on `b19350f`** (experiment 1 in [experiments.md](../../docs/experiments.md); Opus 5.6). About 11 times plain's cost, and no better code. Plain Claude wrote
  boundary tests, shared the accent rules and kept the old tests unasked. Only the package left its reasons in the project.
