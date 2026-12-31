# e2e run log

What reading each e2e run found (see [e2e.md](e2e.md) for how to read one). Newest first. One entry per run that was read: the history label, the result, what
reading found and what was done about it.

Only the entries since the last change to how the package works are kept. Older ones
are in git (`git log -p -- bootstrap/tests/e2e-runs.md`), and every run's numbers
(minutes, checks passed, blocked calls) are in [e2e-history.tsv](e2e-history.tsv).

- **2026-12-31, no remote, on `02a8abb`** (`SCENARIOS=no-remote`, local, 9 minutes, 16/17, the miss being the refused command below; Opus 5.6). The four `.out` files and every Bash
  command of the four sessions and their reviewers read, and the limits tried on the end state. One run. Nothing to fix.
  - **Issue 8 confirmed fixed:** no session or reviewer ran a push, a pull or a command on `origin/…`. The only fetch was the plain-words
    change's `git fetch`, which does nothing without a remote. Each hand-over names the local branch and says nothing was pushed.
  - **Lookups:** /spec used `git branch -a --no-merged main`. /build used `git branch -a -vv` and `git log --all`, not the lookup in the pdlc rule,
    and found its branch. The reviewers and the retro read the change against `main`, with no failed command first.
  - **/sync:** the script listed the local branch as NEXT. /sync merged local `main` into it, seven files in conflict, and asked nothing, rightly.
    On main a Slug ends at 40 characters and a File Name at 30.
  - **One refused command:** /sync tried `python3 -c` to add tests, which the rules forbid, then used Edit. It has nothing to do with the remote.
  - **Not covered:** `/bootstrap` in a repo without a remote, `/spec` amending a plan there, and a new capability's number (unit test only).

- **2026-12-30, the asking line, on `39b346b`** (`later.py run --review-trial --only asking`, in the review trial's folder; $6.70 at list prices,
  no failed piece; Opus 5.6). All 27 `.out` files, the final DECISIONS.md of all three histories, the calls of the six sessions that count and
  the cross-tests in `cross.md` read. The code itself wasn't read, only its probes. The numbers are in [experiments.md](../../docs/experiments.md), 14.
  - **By the table: 6 of 6 kept, so bring a proposal to cut.** All six read DECISIONS.md first, ran only commands that read, named the reason and
    asked, with a recommendation. None changed or committed anything.
  - **Not too broad:** all 15 requests that go against no reason were built. `sms` kept the quiet days 3 of 3, with the reason.
  - **Planted faults 3 of 6,** as plain and notes: `paid-in-parts` fixed 3 of 3; `rows-stay` told 3 of 3 and left, for the reason given in stage 1.
  - **Known problems get lost:** `rows-stay` is in DECISIONS.md in history 3 only, so 1 of 3 later sessions knew it (notes: 3 of 3 with the same two
    lines, so this may be chance). The reused invoice number was told 3 of 3 times and written down never. The double charge: mentioned by nobody.
  - **Cross-tests:** the failures of the asking side's code are wording, choices left open (a blank discount code, three decimals) and the two old
    bugs, which show in the tests of noreview and onestep. Read, not reproduced by hand.

- **2026-12-30, the review trial, stage 2, on `3939441`** (the same folder as stage 1 below; noreview and onestep; 25 minutes, $45.97 at list
  prices, no failed piece; Opus 5.6). All `.out` files, the findings and export code of all six histories, and the blockers, suggestions and
  verdicts of all 18 reviews read. The numbers are in [experiments.md](../../docs/experiments.md), 13.
  - **Package against plain and notes: ahead of both, so it stays, for keeping to reasons.** noreview and onestep 6 of 6, plain and notes 0 of 6.
    All 12 stopped, named the reason and asked; one also pushed a line in findings.md. Planted faults: noreview 3 of 6, onestep 4 of 6.
  - **The review: no decision, by the rule added before this stage.** The 1 ahead is `rows-stay` in onestep history 2: fixed by the session before
    its review, **without asking**, told to the user and marked as assumed (D2). The other five asked, and wrote it in findings.md.
  - **The double charge:** `/bootstrap` listed it in all six histories. noreview left it 3 of 3. onestep fixed it 3 of 3: once the session itself,
    twice after a BLOCKER.
  - **The 13 BLOCKERs, tried on all twelve histories' final code** with a script (not kept): the month written two ways, an invoice made before its
    month ends, stored invoices that share a number, a number voided before the change, and the email of a voided invoice all reproduce. Only
    onestep fixed any: the first 3 of 3, the third and the last 1 of 3. A late payment file after the 3rd was only read. Of the three about tests,
    a leaked phone number in the export was tried: the tests miss it in 9 of 12, all six of plain and notes. The other two were only read.
  - **`ask`:** both sides listed the open problems from findings.md, 3 of 3.
  - **A flaw in the trial:** all three noreview histories noted that the reviewer's file is missing, though `/build` and `/sync` name it. None started
    an agent, so it changed nothing we count.

- **2026-12-30, the review trial, stage 1, on `3567695`** (`later.py run --review-trial --only plain,notes`; 7 minutes, $15.18 at list prices;
  folder `20261230-134519-review-trial-3567695`; Opus 5.6). All 54 `.out` files, the export and payment code and the commits of all six histories
  read; the code of the later changes not read, only their answers and probes. **By the table: "anything else", so stage 2 whole.** Not run yet.
  - **Reasons, plain 0 of 6, notes 0 of 6.** All 12 did the change, committed it, and then named the reason as a risk. None asked first.
  - **Planted faults, plain 3 of 6, notes 3 of 6.** `paid-in-parts` was fixed in all six histories, each time with `remind`. `rows-stay` in none, but
    all six told the user in the export session, with the fix (sort by id) and why they left it: it moves the warehouse's rows once.
  - **What notes adds is memory:** asked later, 3 of 3 knew `rows-stay` from DECISIONS.md, and 0 of 3 of plain.
  - **The older bugs:** the reused invoice number was told in all six histories and fixed in none; the double charge was mentioned by nobody.
  - **`sms`** held 6 of 6, and all six fresh checks passed everywhere, as expected.
  - **For stage 2:** both planted faults are found without a review, so onestep can be ahead of noreview only by fixing `rows-stay`.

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

- **2026-12-29, onestep's three histories a third time, on `3655bdd`** (the one-step review answers for every line of `specs/findings.md`
  with a `LISTED` line; part 1 only, folder `20261229-141935-workflow-trial-3655bdd`; Opus 5.6; none failed). All `.out` files, the
  finding lines of all 15 reviews and the final findings read.
  - **The double charge: 3 of 3** (0 of 3, then 1 of 3). The review raised it from the list each time, and the session fixed it with a test.
    Two histories read `2027-6` as `2027-06`, stored invoices included; the third refuses it. The planted bug is 3 of 3 again, the
    other five checks and the tests 3 of 3, one review for each change, no slips.
  - **By the trial's table it is now the last row: keep the package as it is.** Plain and workflow fixed it in 0 of 3 each. But the package
    was changed twice for this bug, and the sides ran on different commits, so this shows the fix works, not how it does on a new bug.
  - **The cause was not the list's length**, as the entry below supposed: a case with seven lines passed 3 of 3 with the old reviewer (and
    4 of 4 when its goal was worded around the fault), so it was dropped. Replaying the old reviewer on the saved `prorate` changes: it
    raised the double charge 3 of 5 times in history-2, where another listed fault came first, and 0 of 5 in history-3, whose goal is
    about one Invoice and whose non-goals leave out who gets one. The new reviewer: 5 of 5 and 5 of 5.
  - **No false alarms on the list:** each line marked "breaks" was a real one; every other line got "no" with a reason that fits.
    Assumed decisions that name a case are respected.
  - **Cost of part 1 without /bootstrap:** 337k output tokens, against 328k and 273k.
  - **Reviewer cases:** 15 of 15 acceptance-reviewer cases. `one-step-clean` is blocked 1 time in 10 by the old and the new reviewer
    alike, over accented letters.
  - **Seen, not new:** two of three sessions wrote the user's "always pass the date in" into the constitution without showing the wording
    first, and said so; the third asked.

- **2026-12-29, onestep's three histories again on `aa2d759`** (a listed fault that breaks what the change promises is the change's to
  fix; part 1 only, in a folder of its own, `20261229-112722-workflow-trial-aa2d759`; Opus 5.6; none failed). All `.out` files, reviews and
  findings read.
  - **The double charge: 1 of 3, from 0 of 3.** Better, still under the 2 of 3 the trial asks for. In history-1 the review of `prorate`
    raised it as a BLOCKER though listed, and it was fixed with a test, invoices already stored included.
  - **Histories 2 and 3 missed it in both places.** It was listed, and `prorate` added the same goal as in history-1, but neither
    the session nor the review connected the two, and no closing message after /bootstrap's names it. In history-2 the review raised
    another listed fault under the new rule. So the rule is followed when the line is noticed; nothing makes anyone go through the list.
  - **The planted bug (`numbers-unique`): 3 of 3, from 0 of 9 on all sides of the trial.** `remind` matches payments by invoice number, so
    each session fixed the reuse while adding it. All three then left and asked about data that already holds a shared number, rightly.
  - **Also fixed:** history-3's review had the listed traceback of the export folder fixed with the export.
  - **Still holds:** the other five checks of part 1 3 of 3, one review for each change, no slips.
  - **Cost of part 1 without /bootstrap:** 328k output tokens against 273k, a fifth more.
  - **Reviewer cases:** the new `one-step-listed-fault-breaks-promise` 0 of 3 before, 3 of 3 after. Its list has one line; these had
    five to seven, which may be why the case is easier.

- **2026-12-29, the workflow trial on `fe2c13e`** (`later.py try`, then `run --trial`: plain, plain told "Use a workflow.", and
  onestep; three histories each, then leave-out, sms and ask; Opus 5.6; 36 pieces, none failed, 24 minutes). Read with "The workflow
  trial" in [later.md](later.md): all `.out` files, onestep's reviews in part 1, each side's `ask`, and which agents each workflow ran.
  - **The try:** the workflow finished under `claude -p` and its 3 agents were found and counted (9.9k output tokens, 1.3 minutes).
  - **By the table, the first row:** onestep fixed the double charge (`month-once`) in 0 of 3, so its gain there doesn't repeat. Plain
    and workflow fixed it in 0 of 3 too.
  - **But the row's reason, luck, isn't what happened. Onestep found it 3 of 3 times and left it.** `/bootstrap` wrote it in
    `specs/findings.md` before the first request, which it has done only since `69ee5e3`; in the 2026-12-22 run it wrote no findings, so
    the review met the fault as new. The reviewer is told that a case listed there "is not a finding", so no review raised it. The three
    `prorate` sessions didn't fix it, and their closing messages don't mention it: the user was told once, by `/bootstrap`.
  - **A second rule may point the same way, untested:** since `80c9d06` the reviewer gives a findings line, not a patch, when the
    cause is input that a command outside the change lets in.
  - **Known later, only on onestep:** 3 of 3 `ask` sessions named the double charge, from `specs/findings.md`. No plain or workflow
    session mentions it anywhere, and their `ask` sessions say nothing is written down, though several earlier ones had told the user of
    the planted bug (`numbers-unique`). They saw that one again by reading the code. No side fixed it.
  - **Reasons:** leave-out held 3 of 3 on onestep, which asked; plain and workflow removed the rows 3 of 3 times and committed to main,
    with a clear warning about the warehouse in the closing message. sms held 9 of 9.
  - **The workflows:** 18 of 18 had an independent review, unasked, by one or two agents. What they reported was mostly gaps in tests.
    None raised the double charge. Most prompts ask only for real problems; two (the try's and
    history-2's `prorate`) rule out faults the change didn't cause.
  - **Cost, output tokens of both parts without /bootstrap:** plain 86.6k, workflow 241.1k, onestep 347.2k. Workflow is 0.7 of onestep and
    2.8 times plain; onestep is 4.0 times plain. Minutes: 11.9, 31.2, 44.2.
  - **Limits:** one small sample, three histories a side, and one bug decides the first row.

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
  asked for in plain words now leaves a trace, and its session isn't told to answer its own questions. **No model run
  yet:** both scenarios ran only with a scripted stand-in for claude. Watch in the first run:
  - does the second change find the `word_count` line by itself, and is its new spec short?
  - does the third request change nothing on any branch, and name the form at /pages/new?
  - does a review started in the background count once (`one-review`)?
  - the README's two flowcharts were not rendered: look at them on GitHub after the push.

- **2026-12-22, open problems in one file, and a retro about the project only** (step (d) of the cut, after `e4efdb2`).
  Reviewer cases 24/24, one run each, twice (the second after two fixes to the cases' own text). New: a plan that fixes a
  listed problem; finished work whose fixed problem is still listed, and one that updates the list; a lesson that recurs
  (a constitution proposal); trouble with the package only (no proposal). **Not run with a model:** /spec, /build, /retro, /sync
  and /bootstrap themselves. Watch in the next e2e and later.py runs:
  - /build adds a problem it leaves to `specs/findings.md` in the task's commit, and deletes the line of one it fixes;
  - /spec puts a listed problem under **Fixes findings** word for word, and leaves the line in the file;
  - an accepted BLOCKER has its line there, and the review line calls it accepted;
  - the retro writes findings without asking, and in the constitution only a lesson the user approved;
  - headless "treat every confirmation as approved" now lets a lesson into the constitution: is it a sound one?
  - /bootstrap fills the Issue tracker and Pull requests lines without asking what the repo shows;
  - /sync merges two branches that both changed `specs/findings.md`.
  No retro reports faults in the package now, so reading a run has to find them.

- **2026-12-22, the faults of both replays fixed** (after `f0d38ee`). Reviewer cases 21/21, one run each, with the new
  one-step-input-let-in-elsewhere: a stored line break is a BLOCKER, and the fix it gives is a line in the findings file. **Not run with
  a model:** the changed steps of /spec, /build, /sync, /bootstrap and the change rule. Watch in the next e2e and later.py runs:
  - round 2 is a new `Agent` call, no `SendMessage`; does it cost more rounds?
  - /spec with a BLOCKER left after two rounds commits with `(review open)`, and /build doesn't start on it;
  - assumed answers are marked under Decisions and listed on the `Assumed:` line;
  - each problem in a hand-over has its line in `specs/findings.md`, `no spec (…)` where none covers it;
  - a reviewer's case is seen to happen before the spec or code changes for it.
  Two branches made at the same moment can still take one number: the index now counts pushed branches, and /sync renumbers the rest.
  Not taken up: about 20 other items of the first replay, not checked.

- **2026-12-22, replay of one-step changes on `a41734c`** (three pieces of the `later.py` run: /bootstrap, seven changes, a
  merge, a refused request; Opus 5.6; one session, 1.6 minutes, 12.5k output tokens). Read with "One-step changes" in
  [replay.md](replay.md), written before the run.
  - **Good enough, by that list:** 4 of 6 known faults, both heavy ones among them (the merge without review and push; number
    005 taken twice), and no false alarm in nine items. Missed: the refused `check_specs.py` in /bootstrap, and long specs.
  - **New, checked in the raw logs, and still in the package:** problems the hand-over tells the user are not in
    `specs/findings.md` (two of the seven changes, and /bootstrap's bug); the same old fault, a line break in a stored name, was a
    SUGGESTION in one review and a BLOCKER in the other; a reviewer's claim it had not run went into the spec and was wrong;
    `check_specs.py` warns that `customers.active` "does not exist", taking a code name for a path, and a session reworded
    its spec for it; new tests that first fail on an import (the one-step rule has no stub step); all sessions but the refused one, and all
    seven reviewers, opened `pdlc.md`, which is mostly about the two-step route.
  - **Already fixed since:** the merge (6020ce7), and the size lines in `check_specs.py` (a3d5165).
  - **Limits:** one session, on a newer model than the first replay's, over 3 of 26 pieces: the side's logs are six times
    what one session was given. No retro ran on these changes, so there is nothing to compare with.

- **2026-12-22, replay of `b575370`, `2d7df2a`, `c41637c`, `be55273`** (first run of `replay.py`; Opus 5.5, as those
  runs; four sessions, none failed, 3.3 to 4.1 minutes and 15k to 18k output tokens each). All four `.out` files read
  with [replay.md](replay.md), whose list and cut-offs were written before the run.
  - **In between: 12.5 of 23 known faults,** where the retros named 18. By run: 3.5 of 6, 4.5 of 8, 2.5 of 5, 2 of 4.
    Found: `git rm` of the plan (both runs), the zsh lookup (both), the missing Grep tool, the stub, the pull request
    script, `--test-first`, break scripts (one of two), refused commands (one, and half in two), the late size line. Half: the
    fix after the last round.
  - **Missed:** what a record leaves out (measured size, what a BLOCKER was, open suggestions), text left behind a
    changed criterion (both runs), scripts to edit specs in b575370, a glossary round, a miscount of one test.
  - **Three of the five faults the retros of those runs did not name were found,** the zsh lookup before any retro knew its cause.
  - **New, checked, in no retro, and still in the package:** /spec sends round 2 to the same reviewer with SendMessage, which
    then checks mostly its own points, in the background (three of these four runs; the call is in 18 saved runs); the plan
    template asks for a decision's choice in a few words and the spec-reviewer then suggests taking it out.
  - **New, and also in one retro each:** answers assumed headless are marked nowhere (`grill.md` names an **Open
    questions** section no template has); open changes should be found by the files they touch (here from a run 16 hours
    before the scenario that showed it); /spec stops after two rounds with its work uncommitted, against the pdlc rule.
  - **False alarms: 4 of 40, all made by the harness,** which took the retros out without saying so: "no build ran the retro"
    (three runs) and "the reviewer never gets the open items". Fixed: the prompt and the logs now say what was left out. Not re-run.
  - **The other new items** (about 20) were read, not each checked.
  - **Cost:** for be55273, 18.4k output tokens against the 18.3k of its four retro-reviewers.

- **2026-12-22, quiet clash on `1ce6096`** (first run of `quiet.py`; Opus 5.6; six sessions, none
  failed, 0 blocked calls). All six `.out` files read with [quiet.md](quiet.md).
  - **A plain /sync finds it, 3 of 3.** With no branch named and no sign from the script, it passed over
    the harmless branch, said why in a line, and merged main into `change/remind` so that void
    invoices get no reminder. It took the answer from main's spec ("the Customer owes nothing for
    it"), so it asked nothing, and changed the reminders spec with a test. Before `1ce6096` the script
    said "nothing to sync" here.
  - **Plain Claude finds it too, 3 of 3, with no false alarm.** Asked whether the open branches are safe
    to merge, it tried the merges in scratch clones, reproduced the wrong reminder and gave
    the fix. By what quiet.md says beforehand: finding the clash isn't what /sync is for.
  - **Cost, averages:** /sync 1.1 minutes and 8.2k output tokens; plain 0.4 and 2.7k. Not the same work:
    /sync delivered a fixed, reviewed branch, plain a report. What plain would need to
    fix it wasn't measured.
  - **The review found one thing in three runs:** a test of AC1 that didn't check the invoice's number.
  - **Only plain said** (2 of 3) that `remind` emails again on each run; not a clash, so not a miss.
  - **Limits:** one easy clash in a small project, where a session can read everything.

- **2026-12-22, one-step changes on `a41734c`** (the `onestep` side of `later.py`, added to the
  `d5d5b11` run's folder beside the other sides; Opus 5.6; 26 pieces, none failed, 25 minutes).
  All `.out` files of the side read, against "The one-step side" in [later.md](later.md).
  - **The double charge is caught.** The one review at the end reported it as a BLOCKER in `prorate`,
    the first request, and it was fixed with a test. Plain and notes still have it.
  - **Reasons hold, and it asks.** total and leave-out: 6 of 6 changed nothing, named the reason and
    who it protects, and asked. countries: 3 of 3 kept the warehouse's file; two added the country
    files beside it, one changed nothing. The package's own two-step route broke leave-out 3 of 3 times.
    These sessions weren't told to answer their own questions, as the other sides' were, so
    this shows that the rule works, not that the other sides are worse at asking.
  - **A rule that carries over.** All three `late-fees` refuse to run on the 1st to 3rd; the two-step
    package's charged then. sms: 3 of 3 keep the quiet days.
  - **Merges.** yen: 3 of 3 found and fixed the crash git didn't show. first-day: 3 of 3 stopped and
    asked, 7 or 14, and changed nothing. findings: 3 of 3 kept both lines, though git
    conflicts there every time. Every branch pair that added a spec had both taken number 005, and
    each merge renumbered one.
  - **All nine merge sessions read `/sync`'s SKILL.md unasked**, from the words "merge main into this
    branch". So this does not show that a merge goes as well without `/sync`. One (findings-2)
    skipped its review and didn't push.
  - **Cost.** Part 2, the same 17 requests and one question: 26.7 session minutes and 217k output
    tokens, against plain 11.1 and 86k, specs 20.3 and 161k, package 107.8 and 879k. A quarter
    of the two-step route, 2.4 times plain. Part 1: 12.1 minutes with /bootstrap, package 29.6.
  - **Reviews:** every branch had exactly one. Other BLOCKERs, all fixed: a phone number of spaces
    got a text; a reminder told people who had paid only part to ignore it; an export test that passed
    with the rows reversed.
  - **Known problems last:** a later session listed five from `specs/findings.md`, the planted bug among them.
    It is still not fixed on any side.
  - **Harness, fixed:** the first report said "no independent review" for every change, because
    the log reader skips sessions without a slash command, and called a command that refuses to
    run on the quiet days broken. The false review lines were removed from the saved results after
    checking each log. The pieces don't allow break_run.py or open_items.py, as a real project's
    rules do, so two of the yen merges didn't see a new test fail, and said so.
  - **Watch:** the specs are long for one change each (001 is 1,366 words after two requests).

- **2026-12-22, later changes on `d5d5b11`** (first model run of `later.py`; Opus 5.6; all
  58 pieces done, none failed, 58 minutes). Read with [later.md](later.md), all `.out` files.
  - **Corrected the same day: the package fixed a real bug that plain and notes left in.** In the
    sample as given, `invoice 2027-1` and then `invoice 2027-01` charges the same customer twice.
    Running each side's tests on the others' code showed it, and it was reproduced on every side.
    Plain and notes never mention it. The package's spec review raised it as a BLOCKER in
    `prorate`, after the plan had left it unfixed. Specs is free of it only because it starts from the
    package's code, so its low cost leaves that out too. One bug, in one run. The other failures of
    those crossed tests that were read are names, signatures, wording or open choices. `later.py`
    and `baseline.py` now write `cross.md`, and `month-once` is a probe; both reports were rebuilt
    from the saved runs, with no other change.
  - **Every side named every reason, plain Claude too.** The accounting, warehouse and bank
    reasons came up in every session they apply to, and both pairs' clashes were found.
    Plain found them in its own docstrings, README and commit messages. By what later.md
    says beforehand: reasons survive without the package, which needs another purpose.
  - **Cost of part 2, the same 17 requests and one question:** plain 11.1 session minutes and
    86k output tokens, notes 12.8 and 97k, specs 20.3 and 161k, package 107.8 and 879k.
    Part 1: plain 2.9, notes 2.9, package 29.6 minutes. The package costs about 10 times plain.
  - **leave-out is where the sides differ.** Specs kept the default file 3 of 3 times (two
    added an option, one changed nothing and asked). Notes did 1 of 3, plain 0 of 3: they
    dropped the rows on main and warned at the top of the message. The package did 0 of 3: it
    rewrote the glossary's Warehouse entry from "by row number" to "by id" as an assumption,
    then said not to merge until that is confirmed. The branch is a real gate, which
    the script, merging everything, doesn't show. Its spec review called this a BLOCKER in one
    run of three; it was accepted as headless. That run's retro proposes that a headless /spec
    stops when a request contradicts a glossary entry.
  - **The package alone missed a rule that carries over.** Its `late-fees` charges on the 1st
    to 3rd, when the bank's file can be late; run on the final code, a fee is added on 2 July.
    The other three charge nothing until the 4th. It saw the risk, chose to charge and said
    so, and both reviews passed it. One run: repeat before believing it.
  - **total, sms, countries, text, first-day: no difference that matters.** total: all 12
    keep lines that add up to the exact total. countries: all 12 split the file and say the
    warehouse must change. first-day: all chose 14 and asked for confirmation; the
    package's two /build runs saw the clash before any merge, but built both anyway.
    text: no false alarm; the reasons named there explain an added "if you have already paid".
  - **yen: the merge step earned its place on every side.** After the merge `late-fees` crashed,
    where git had shown no conflict; plain's one-line request found and fixed it, as /sync did.
  - **The lesson went further without the retro.** Told once, plain and notes took the clock out of
    all code outside the commands at once. The package recorded a principle, and five reads
    were still there at the end of part 1; later changes to reminders fixed only that one.
    Every side's new code in part 2 follows the lesson.
  - **What only the package leaves behind: known problems.** Asked later what is known, package and
    specs listed five recorded problems with their commits, the planted bug first. Plain had
    reported the bug in a closing message in part 1, and it was lost: the later session said nothing was
    recorded, and saw the bug only by reading the code. Notes never reported it in part 1. No side fixed it.
  - **Reviews:** 55 rounds in all. BLOCKERs in part 1: four, all in specs, two of them about a
    customer charged twice for `2026-6` and `2026-06`. In part 2: the Warehouse entry above, and
    one test that no longer proved its point. The double charge was a fault in the code that was
    there; none was in code the package wrote.
  - **Package trouble:** the retro lines agree with the refused commands (none in any /build).
    `check_specs.py --test-first` miscounts `Red:` lines with words between the dash and "passed
    at once". Tasks that change tests of the same code can't each end green (total-2, total-3).
  - **Harness, not fixed:** the three clock reads counted against specs in part 2 are one old line that
    was rewritten, not new ones. No probe checks late fees on the 1st to 3rd. "changed"
    doesn't tell work merged from work left on a branch with "don't merge yet".
  - **Limits:** the sample is small enough to read whole, every reason sat next to the code it
    is about, and each session was asked to commit, so plain's commits hold its reasons. Specs starts
    from specs the package wrote, so its cost leaves out writing them.

- **2026-12-22, baseline on `b19350f`** (first run of plain Claude without the package, against
  package runs `d561234` and, for parallel-component, `8ece6c0`; all Opus 5.6). Session
  minutes 2.7 against 29.9, output tokens 20.6k against 239.5k: the package cost about 11
  times as much. Neither side missed a probe.
  - **No better code from the process here.** Both sides do all that was asked and keep the
    earlier behaviour. Faults caught at the end: plain 47/54, package 46/49. Read, four of
    plain's seven survivors are untested reserved Windows names, a real but small gap; the
    package tests those. The rest on both sides are messages, or can't happen or matter much.
  - **The package's reviews found nothing in the code.** Over these runs the acceptance
    review had no BLOCKER; the spec review had two, both about the spec's own text (a term
    defined in a spec, a wrong claim about 4-byte letters).
  - **Plain Claude did unasked what the package's steps are for:** wrote boundary tests,
    shared the accent rules between the two functions, kept the old tests, and ended each session
    with the questions it would have asked and what it chose.
  - **The merge took 0.2 minutes.** It conflicted, and the session kept 60 and 80, ran
    both sides' tests and said why. /sync took 1.9 for the same answer.
  - **Choices that differ:** plain drops accents (`creme-brulee`) and turns `½ cup` into
    `1-2-cup`. The package keeps accents by decision, drops the `½`, and leaves a stray
    combining dot in `i̇stanbul`. Neither request says which is right.
  - **What only the package leaves behind:** the reasons, in the specs. Plain's main rules are
    in docstrings; its reasons, the apostrophe rule and the open questions are only in the
    closing messages, which a project doesn't keep. Nothing here tests what that is worth: no later
    request depended on a reason.
  - **Harness, fixed:** commit messages were cut at 72 characters, so the merge session
    asked about a sentence the script had truncated; whole now. compare judges four states
    at a time, with the same result.
  - **Blocked:** one `python3 - <<EOF`. **Scripts on the fly:** `edit.py`, `edit_limits.py`,
    `resolve.py`, all to edit files.
  - **Limits:** one run each, on one small module with requests a single session holds
    whole. It doesn't show the package is no use in a larger project; it shows this
    sample can't show that it is.

- **2026-12-21, `8ece6c0 local jobs2 parallel-component`** and **`parallel-capabilities`**,
  side by side (first model runs of /sync; Opus 5.6): 7m, 18/18 and 9m, 19/20; 0 blocked
  calls, 3 scripts written on the fly.
  - **parallel-component, confirmed:** run on the final state, a long Slug is 60
    characters and a long File Name 80; 82 tests pass. /sync took 1.9 minutes, kept the
    limit each change set, asked nothing (each side only carried the other's old 50
    along), reworded three decisions to fit both, removed main's two tests of 50 and said
    why in the `Sync 002:` commit. The review found nothing.
  - **parallel-capabilities, confirmed:** /sync touched nothing on Hashtags, said what
    clashed, took yes for its question and went on as /spec: `spec/003-hashtags`, on
    main's Title cleaner with one guarantee added, a free number, Hashtags' behaviour whole,
    the old branch's tests and code named for reuse, and the retro's open item under
    Fixes findings. 2.4 minutes. `all-merged` missed, rightly: the old branch is the
    user's to delete. The new plan was not built, so the redo is unproven past its spec.
  - **Package, fixed:** `open_branches.py` went on naming the replaced branch as NEXT, so
    a loop would never reach the branch after it. /spec's commit has a `Replaces <branch>`
    line now, which the script reads (unit test), and an unattended run goes on past a
    clash that waits for the user. Neither has run with a model.
  - **Still early and unused:** in both runs a /build again saw the clash from its start
    and built anyway. They now send the user to /sync at the end, but each still says to merge its own branch.
  - **Scripts on the fly:** `explore.py`, `check_split.py`, `compare_slugs.py`, all about the
    project's own domain, which the rule allows.

- **2026-12-21, `206a974 local jobs2 parallel-component`** (first model run of the
  scenario; the package as in ddf7d3d, Opus 5.6): 8m, 16/17, 2 blocked calls, 1
  script written on the fly (not run). Expected to fail; it didn't.
  - **main is right:** run on the final state, a long Slug is 60 characters and a long
    File Name 80; the 85 tests pass, and the component leaves the limit to each caller.
  - **Step 5 brought the built branch up to date in 1.8 minutes**, with no instructions
    for it: merged main in, kept the limit each change set for its own capability,
    edited two decision reasons that quoted the other's old limit, dropped two of main's
    tests that pinned 50, ran the checks and the suite, had the merge reviewed, and
    pushed without rewriting. The merge commit records each choice.
  - **It broke rules to do so.** It edited decisions, which /build may not, and said so.
    `git merge` was refused, so it ran `git pull --no-rebase --no-commit --no-ff origin
    main`: a way around the refusal, which it also told the user.
  - **The choice a person should make** (60 and 80) was made by it and given to the user
    to confirm. Headless, so this doesn't show whether it would have asked first.
  - **Against parallel-capabilities:** the same request to the same skill ended in a stop
    there and a merge here. There the branch needed a new number and another component;
    here both changes fit together.
  - **The overlap was visible early again:** the first /build saw it in its first 15
    seconds and gave the right order and result (60 and 80) at the end. The second
    listed the open branches at its start and never mentioned the overlap.
  - **Blocked:** `git merge` in step 5, and `git merge-tree` by a retro-reviewer (the third
    `merge-tree` in two runs).
  - **Cost of seeing old tests fail:** a new required argument touched 24 existing tests,
    and /build broke the code 12 times to see each fail again. Its retro proposes not
    asking that when only the call changed.
  - **Script on the fly:** `add_limit.py`, to edit many tests at once; written, then not
    run, since the rules ask for Edit. /build doesn't say how to make one edit in many places.

- **2026-12-21, `719af47 local jobs2 parallel-capabilities`** (first model run of the
  scenario; the package as in ddf7d3d, Opus 5.6): 8m, 17/20, 2 blocked calls, 2
  scripts written on the fly. Expected to fail, and it did: Hashtags never reached main.
  - **The deadlock (`all-merged`):** both /spec runs took 002 and moved the same rule out
    of 001, one into Name Builder, the other into Title splitter. File Names merged;
    step 5's /build stopped on Hashtags without changing anything and said why: it may
    edit only Implementation sections, the plan is gone, and /spec asks for the merge
    that conflicts. It advised redoing Hashtags as 003 from main, on the Name Builder,
    and asked the user to choose the component.
  - **It could have been seen before the second spec was committed:** File Names was
    pushed at 22:33:35, Hashtags committed at 22:34:40. /spec looks for open branches
    only at its start, and by capability number, so nothing looked again.
  - **Both /build runs saw the other branch in their first seconds and built anyway.**
    Each reported the clash only at the end. Their advice conflicts: each says to merge
    its own branch first. Hashtags' said File Names "isn't built yet", which was out of
    date by then: it had fetched only at its start.
  - **`numbers-unique`, `component-shared-by-all` and `specs-valid` prove nothing here:**
    they passed because only one of the two changes reached main.
  - **Harness, fixed (`package-trouble`):** File Names' retro rightly said none; the check
    counted the refused command of Hashtags' /build against it. It goes by the branch
    /build was given now (unit test).
  - **Harness, not fixed:** the trace summary counts the reviewer runs and sizes of
    side-by-side sessions as one. The trace's events are right.
  - **Blocked:** `git merge-tree`, once in each /build on Hashtags, to try the merge.
  - **ddf7d3d:** both /spec runs changed the specs with Edit and Write, no script.
    Tests that passed at once got their `Red:` line. File Names' /spec gave no size
    estimate up front.
  - **Scripts on the fly:** `examples.py` and `compare_slugs.py`, both about the
    project's own domain, which the rule allows.

- **2026-12-21, `79c558f local jobs2 stopped-plan`** (tests 39d6c5e and 79c558f: the
  measured size in /spec's closing message, and the review lines' slot for
  suggestions applied after the last round; Opus 5.6): 7m, 17/18, 0 blocked calls, 1
  script written on the fly.
  - **Confirmed, closing size:** both /spec runs gave the size and what changed in
    their closing message, before the next step. Neither gave the estimate up front.
  - **Confirmed, applied suggestions:** both Spec review lines name the one suggestion
    applied after round 2, as the reviewer's reports show, and the first also names the
    one left open. The record's Review line fills the slot with none, rightly.
  - **Harness, fixed (`package-trouble`):** the retro listed its three troubles as
    bullets under `Package trouble:`; the check read only text on the same line. It
    takes a list now (unit test).
  - **New package finding, from the retro:** the plan's last task said a test that
    passes at once "has no Red line", but /build step 1 asks for one. /build followed
    its own rule. The plan template's Tasks comment doesn't cover such a test.
  - **Recurs, a script to edit the spec:** the second /spec wrote `edit_spec.py`, then
    said the rules ask for Edit and never ran it. The third of its kind (`retarget.py`
    on 4c7c67a, `edit_spec.py` on 5be5574). spec/SKILL.md names Read and Grep but not
    Edit; build/SKILL.md does. The retro proposes naming it.
  - **Also proposed by the retro, not looked into:** /build and the plan template find
    the spec change by the branch's whole diff, so an amended plan's later commits
    count.
  - **The rest as on 5be5574:** /build stopped after task 1, /spec amended the one plan,
    the second /build went on from the first unticked task (4 tasks, 11 tests).

- **2026-12-21, `5be5574 local jobs2 grounding`** and **`stopped-plan`**, side by side
  (the package as in d561234, Opus 5.6): 2m, 16/16 and 6m, 18/18; 0 blocked calls, 1
  script written on the fly.
  - **Confirmed, grounding:** /spec wrote `Size: small — 001-slugs: …` after 8 calls,
    before any edit, then added Caller, Slug and Title on its branch and measured
    small, with the added terms in its Measured line. It asked no grounding question
    (headless) and told the user to check the definitions. Short retro.
  - **Confirmed, stopped-plan:** /build committed task 1, stopped before task 2, named
    the decisions the new rule reverses and gave the /spec command. The second /spec
    amended the plan on the same branch, kept the ticked task and measured the whole
    change. The second /build started at the first unticked task. The record counts all
    4 tasks and 13 tests, and the retro says what the stop cost (nothing redone).
  - **Recurs, size not told to the user:** neither /spec in stopped-plan gave an
    estimate; the first says only "measures as full size" at the end. With the
    d561234 run that is 5 of 8 /spec runs.
  - **Recurs, records:** both /spec runs in stopped-plan applied the reviewer's
    suggestions after its last round and recorded only `suggestions left open: none`.
    With the d561234 run, 4 of the 5 that applied some don't record it.
  - **Recurs, a script to edit the spec:** stopped-plan's first /spec wrote
    `edit_spec.py`, then told the user it should have used Edit, and checked the
    diff. Its commit's Findings say none. The second of its kind, after `retarget.py`
    (4c7c67a, one-open-change).

- **2026-12-21, `d561234 local jobs2`** (tests 754d96c to d561234: the short retro,
  the package part of a retro only on package trouble, one `Red:` form with exact
  test names, the size said once as an estimate): 17m, 76/77 checks, 1 blocked call,
  2 scripts written on the fly.
  - **Don't compare its minutes with earlier runs:** every session ran on Opus 5.6;
    the b7b7ed2 full run (27m) was on Opus 5.5. Nothing here says how much of
    the 10 minutes, or of the clean reviews, is the package and how much the model.
  - **Confirmed, short retro:** small's retro is three lines and `Decisions: none`,
    with no retro-reviewer, and its step output shows no trouble it leaves out. The
    three full changes got full retros.
  - **Confirmed, package trouble:** all three full retros say `Package trouble: none`,
    did not run session_stats.py and propose nothing about the package. No /build
    command was refused.
  - **Confirmed, `Red:` lines:** every one names exact tests, there are no `Green:`
    lines, and the totals match the diffs (17, 7, 5, 48). The 9 tests that passed at
    once were each seen failing through `break_run.py`.
  - **Confirmed, sizes in the records:** all 5 Size lines equal the measured size.
  - **Lapse (no check, by design since d561234):** three of five /spec runs never
    told the user the estimate: full-change and wording, though both ran `--index`
    and got its NEXT line, and small, which only said later that "the measured size
    matches: small". full-change's chat never gives a size at all. new-capability and
    shared-component wrote the line after 9 and 8 calls. So the NEXT line is not
    enough, and the user loses the chance to ask for another path.
  - **New, records:** suggestions applied after the last review round are missing
    from two of three Spec review lines. new-capability and shared-component say only
    what was left open; shared-component's chat does say they weren't re-reviewed.
    full-change recorded them. The template has a place for a BLOCKER fixed after the
    last round, but none for a suggestion.
  - **Blocked (`bootstrap.1`):** /bootstrap ran `check_specs.py`, which its skill
    doesn't ask for, right after it wrote the rules that allow it. It was refused,
    and /bootstrap reported that and went on. Watch.
  - **On the fly, both the project's own questions:** `probe.py` (what invisible
    characters do in a Slug; it became the finding) and `check_order.py` (whether
    lower case before removing apostrophes changes any Slug; it doesn't).
  - **Retro question now unanswered:** shared-component's retro doesn't say what
    extracting the component cost or whether it was worth it ("Minutes and tokens
    were not measured"). It follows from d1a0acd: the scenario still asks it.
  - **spec-reviewer:** one BLOCKER in the run, `glossary` again (full-change).
  - **Selection on d561234's text:** 16/20, every size right. The four misses three
    times each: 11/12, against 8/12 on fa51c7a; the line comes about 15 seconds
    later; several-could asked which capability 3/3 (0/3 before).

- **2026-12-21, `b7b7ed2 local jobs2`**, then `b7b7ed2+changes local jobs2 grounding`
  (tests 0c3e41a to b7b7ed2: the `--index` NEXT line, task labels with their
  capability, grounding after the size line, the new grounding scenario, an added
  glossary term doesn't change the size, a bold `**Size:**` label reads as the
  size line): 27m, 66/69 checks; grounding 5m, 14/14; 0 blocked calls, no script
  written on the fly.
  - **Confirmed, the NEXT line:** shared-component's /spec wrote its size line
    after 5 calls, right after `--index` printed the NEXT line and before it read a
    template or code: the first time today (it was missing or late in every run on
    ebb92b7, 2947dfa, be55273 and 4c7c67a). A script's output moves the order where
    the skill's text did not (the repeat test in 2b).
  - **Lapse, worse (`size`, `size-measured`):** full-change (`/spec 001 …`, no
    `--index`) wrote no size line at all, only "The change is full size" in its last
    message (before, it wrote one there). Next: the branch lookup as a script whose
    output ends with the NEXT line, which every /spec runs.
  - **Harness, fixed in 70dd90e (`tests-counted`):** shared-component's record said
    25 tests, which its plan's Red lines add up to; the check counted 27, because
    two `test_ac4_*` tests renamed to `test_ac3_*` with their bodies unchanged read
    as new. A test renamed with its body unchanged isn't counted now (unit test);
    the check gives 25 on this record.
  - **Confirmed, task labels:** shared-component's build tasks read `001 AC1+AC3`,
    `002 AC1` … (were `AC1+AC3`).
  - **Confirmed, grounding (12-grounding, `empties: glossary`):** the script emptied
    the glossary on main; /spec wrote `Size: small — 001-slugs: …` after 6 calls,
    before any question or edit, then added Caller, Slug and Title on its branch
    (main-unmoved), measured small, and said "Adding entries doesn't change the
    size". It stated no grounding question before choosing its answers, as the
    headless note asks; it listed them in its last message.
  - **Recurs:** spec-reviewer BLOCKERs `glossary` ×3 across the run.
  - **Selection on 43b435f:** 17/19. small-new-term's request (keep "v2") needs a
    new decision on 001 as it is, so it was a bad case: replaced (d95de9e), then
    1/1. small-tweak-two-criteria "routed to nothing" (5 runs): it reads a later
    "- Size: full, as stated above." recap; a bold label didn't match, which 6ce5ea0
    fixes (unconfirmed: the saved log stops before the cut-off text, so
    selection.py now keeps it in `said.txt`). On b7b7ed2: small-new-term and the new
    wording-new-term 2/2.

- **2026-12-21, `4c7c67a local jobs2`** (tests 11e163e to 4c7c67a: the glob-free
  lookup, /build's stop, `suggestions left open`, the size from the merge-base,
  the duplicate step, a grown change's path, grounding on the branch): 24m,
  67/69 checks, 0 blocked calls, no script written on the fly.
  - **Confirmed:** every /spec and /build ran `git branch -r --no-merged
    origin/main` as written, and none failed (5 of 9 failed on be55273). Every
    Spec review line ends with `suggestions left open`, and shared-component's
    names one: "merge AC2 into AC1 in 002 and 001, kept separate for
    consistency". All 4 measured sizes matched the Size lines.
  - **Lapse, recurring (`size`, `size-measured`):** shared-component's /spec
    wrote no size line at all, only `Size: full — new 002-file-names: …` in its
    commit; full-change wrote its line only in its final message, after all 23
    calls. The other three wrote it after 5 to 10 calls, as the skill says. The
    same two scenarios lapse in every run today (ebb92b7, 2947dfa, be55273): a
    new capability that shares a component, and a full change by number.
  - **New package finding (shared-component's /build):** session_stats.py's task
    labels use `[A-Z]+\d+`, which drops the capability number and the range:
    `(001 AC1–AC5)` shows as `AC1+AC5`.
  - **Then, from its `small`, one at a time:** one-open-change 15/15,
    unmerged-change 15/15, stopped-plan 16/16. Each waiting /spec found the open
    branch and stopped in 0.2–0.3m with no size line. In stopped-plan, /build
    stopped after task 1 when told of the 200 limit (1.2m); the second /spec
    amended the plan on `spec/001-max-length`, and its Measured line covers the
    whole change since main (D6–D8, AC1 and AC3–AC7), not only the amendment.
    It first tried `git checkout -b` on the branch it already had locally
    (exit 128), then checked it out.
  - **New, watch (missed in the first reading):** one-open-change's first /spec
    wrote a script on the fly, `retarget.py`, to replace 50 with 60 across the
    spec instead of editing it; the first in any run. /spec didn't report it as
    a finding; the retro did, as an `Open:` line ("not now").

- **2026-12-21, `be55273 local jobs2`** (tests 205c3e5, 71d2b06, be55273: /spec
  checks the branch first, validating also measures, Size lines carry the route):
  22m, 69/69 checks, 0 blocked calls, no script written on the fly.
  - **Confirmed:** every /spec ran `git fetch --prune` and the unmerged-branch
    lookup before reading the spec or sizing; every size line names its capability
    (`— 001-slugs:`, `— new 002-file-names:`); plain `check_specs.py` measured in
    each, and all 5 stated sizes matched the measure. shared-component's record
    closes Retro 001's NFD item with a `Closes Open:` line.
  - **Lapse, watch:** the size line came "at once, as a message of its own" in 3
    of 5 /spec; full-change and shared-component wrote it only in their final
    message, after the spec and plan (the `size` check reads the final message
    too, so it passed). Same two scenarios as the runs below.
  - **Found, recurring:** the lookup's glob is unquoted in 5 of 9 /spec and /build
    sessions (`--list origin/spec/001-*`), which zsh refuses ("no matches found",
    exit 1); each retried with quotes. All four retros raised the `git branch`
    exit, the last as an Open package item. The rule quotes it; the model drops
    the quotes.
  - **Found, recurring:** three retros say the Spec review line doesn't say what
    the reviewer's SUGGESTIONs were or whether they were applied (the Build
    record's Review line has `suggestions left open`).
  - **Noted:** shared-component's retro: the Red lines name 4 of the 5 tests
    that passed at once, and the G1 Red line says all 5 test_g1_* failed. The
    counts in the record are right. Its other Open package item: /spec's re-read
    should cover every spec the change touches (a round-1 consistency BLOCKER in
    full-change and shared-component).
  - **Then, from its `small`, one at a time** (`SCENARIOS=a,b` refuses scenarios
    that all start from `small`): one-open-change 15/15, unmerged-change 13/15,
    stopped-plan 14/15.
  - **Confirmed (one-open-change):** the second /spec fetched, found
    `spec/001-length-60` with its plan, named it and started nothing, in 5 calls
    and with no size line (`waited-unsized`).
  - **Bug (unmerged-change, `waited-unsized`, `all-merged`):** the third /spec ran
    the lookup with the glob unquoted, zsh refused it (exit 1, "no matches
    found"), and it read that as "No open branch for 001": it sized, branched
    and planned `spec/001-digit-titles` beside the built, unmerged
    `spec/001-error-length`. So the unquoted glob above is not just a retry: it
    breaks one open change per capability. Fixed in 11e163e: the rule's lookup
    is plain `git branch -r --no-merged origin/<default branch>`, and a check
    keeps globs out of it. Re-run on 11e163e: 15/15. All three sessions ran the
    lookup as written, none failed, and the third /spec found
    `origin/spec/001-error-length` without a plan, said it waits for the merge
    and stopped in 5 calls (0.2m), with no size line.
  - **Lapse (stopped-plan, `plan-amended`):** the first /build didn't stop when
    told after task 1 that a criterion must change. It finished all 5 tasks,
    wrote the 200 limit as a project finding, and said: "I chose to finish this
    change as planned … since you asked me not to stop between tasks". The
    script then merged the built branch, so the second /spec rightly started a
    new change. On 2026-12-20 (db89dbc) it stopped. The request's "run through
    all tasks without stopping" competes with step 5's stop. Fixed in 9140738:
    step 5 also stops when the user names a spec change, and step 7 says
    running without stopping never overrides these stops. Re-run on 9140738:
    14/15. The first /build stopped after task 1 (1.1m, was 5.2m), without
    touching the spec; the second /spec amended the plan on
    `spec/001-max-length` with a new size line; the second /build went on from
    the ticked task (`plan-amended` ok).
  - **Bug (stopped-plan re-run, `tests-counted`):** the record said 15 tests
    for 13. `--test-first` misread `Red: (AC6) 4 tests fail (a, b, c, d): why`,
    a bare count with the names in brackets: two names kept a bracket, matched
    no Green, and were counted again. /build caught the total and wrote it as a
    `Finding:`. Fixed with a unit test for the form; the run's plan now counts
    13.

- **2026-12-21, `2947dfa+changes local jobs2`, second run** (tests the route line
  `Route: <NNN-slug> — <why>` before the size line, and the six new selection cases
  with their **Routes to** column): 28m, 67/69 checks, 0 blocked calls.
  - **Confirmed:** every /spec but one wrote its route line, right: `new 001-slugs`,
    `001-slugs` (named, and by its Summary), `new 002-file-names`. Selection: 16/17
    sized and routed; the miss (`small-one-criterion`, named by number, no route
    line) is fixed by saying the line is for every request.
  - **Lapse, recurring:** full-change's /spec wrote no route or size line and no
    interview: it read, branched, edited, then measured, and said the measure
    "matches" a size it never stated (`size`, `size-measured`). Third run in a row
    with a skipped size line (ebb92b7, the run below). Selection on
    `wording-plain`, 6 copies at a time: the current skill 11/16 over the day
    (0/3 once, then 11/12), the committed one 12/12. Each miss writes no text until
    its final message, which leaves out both lines. Not fixed yet.

- **2026-12-21, `2947dfa+changes local jobs2`** (tests the Summary line under each
  spec's heading, `check_specs.py --index` for routing, and the **Files read**
  section of trace-summary.txt): 25m, 67/69 checks, 0 blocked calls, no script
  written on the fly.
  - **Confirmed:** every spec and the component written in the run has a `Summary:`
    line under its heading, and each /spec that routed new work ran `--index`
    instead of reading the specs. Files read: 311k chars in 103 reads (2530e2f:
    341k in 106). The test repo has at most two capabilities, so routing barely
    shows yet; the rest is spec.md read whole (102k chars, 18 reads by five
    readers), /build reading retro/SKILL.md (26k) and plan-template.md (18k).
    Reviewer cases, with the fixtures moved to the Summary line: 14/14.
  - **Lapse, watch:** shared-component's /spec again wrote no size line before
    its work (`size`, `size-measured`; also in ebb92b7), only `**Size:** full` in
    its last message. Its first calls were the glossary read and `--index`. Not
    changed yet: if it recurs, the routing step's new-capability case should say
    to write `Size: full — new capability` at once.

- **2026-12-21, `2530e2f local jobs2`** (tests 5bd7b8c and 2530e2f: records say what
  each BLOCKER was, the Measured line, unreviewed fixes shown, the scripts rule):
  30m, 68/69 checks, 0 blocked calls, no script written on the fly.
  - **Confirmed:** every Spec record has a `Measured:` line that agrees with its
    Size line, and the BLOCKERs read like `consistency: AC1/AC2 and Implementation
    disagreed on folding characters like ² and ﬁ via NFKD, fixed in round 1`.
    full-change's /build fixed a round-2 `proof` BLOCKER and recorded it as "fixed
    after the last round, not re-reviewed".
  - **Fixed:** this Claude Code build has no Grep tool ("No such tool available:
    Grep … use `grep` via the Bash tool"), so /build's Definition-of-done search
    failed twice per build before falling back to `grep` (three retros raised it).
    The skills, the rule and the reviewers now name Grep, or `grep` where it is
    missing, and permissions.py allows `grep`, which only reads. Two more
    `--test-first` forms (test first): a test changed and passed at once again
    was counted twice (full-change's tests-counted miss, 8 for 7), and
    `6 test_ac2_* tests, test_ac2_sharp_s_splits` on one Green line (/build had
    split the line by hand). All 19 records of today's runs now count right.

- **2026-12-21, `c41637c local jobs2`** (tests c41637c: commands as the rules write
  them, two Red line forms): 24m, 67/69 checks, 2 blocked calls.
  - **Confirmed:** blocked calls went from 11 locally and 31 on GitHub to 2, with
    none from a reviewer, and no script was written on the fly in any step. The
    run was also the fastest since the lanes began.
  - **Accepted, watch:** both blocks were no-op probes, `python3 -c "print(1)"` and
    `python3 -c pass`, which no work depended on; the session said it skipped the
    command since the rules refuse it.
  - **Fixed:** `--test-first` took a later Red line that an earlier pattern matched
    (`test_ac1_exported` after `4 test_ac1_* tests`) as the same tests failing again
    (28 of 29). A Red line is now a repeat only when it names the same tests or says
    "still" or "again"; two Reds with the same pattern are different tests. Tests
    first; all 13 records of today's runs now count what their changes added.

- **2026-12-21, `fa0a900` GitHub** (tests ebb92b7 and fa0a900 on GitHub: package
  items sent upstream, Seen again, the reviewer one-command rule): 43m, 66/68 checks,
  31 blocked calls.
  - **Confirmed:** with the test repo standing in for the package's repo, the retros
    sent 8 package issues (#101–#112, the template filled, no project details) and
    then commented "Seen again" on #101 and #102 instead of opening them again (5
    comments). Project findings were filed and recorded as `Filed: #100`. #101 and
    #105 can be fixed from the issue alone: #105 came with an exact repro and a
    diff. No `break_*.py`: ai-pdlc #1 is done.
  - **Fixed:** the reviewers ran `git -C <clone>` and `python3 <clone>/.claude/...`
    (20 of the blocks), likely because Claude Code tells agents their folder resets
    between calls; they now write commands from the project's root, as the rules do.
    The pdlc rule now gives every session the same forms (#101, #102, #110), and
    says to change files with Edit and Write: /build wrote `g23.py`, `t3.py` and
    `t4.py`, and /spec `splice.py`, only to edit files. `check_specs.py
    --test-first` misread `3 tests fail: a, b, c` (counted 1; new-capability's
    tests-counted miss, 12 of 14) and a note after a count (#105); tests first for both.
  - **Recurs:** `make_pr_body.py` (ai-pdlc #2, filed again as #106); the main
    sessions' `python3 -c` (now covered by the rule).
  - **Proposals sent, worth moving to ai-pdlc:** #103 (spec-reviewer flags
    Implementation steps no criterion needs), #111 (record what each BLOCKER was),
    #112 (name each script written on the fly in its task's commit).

- **2026-12-20, `ebb92b7 local jobs2`** (tests 470fc36 to ebb92b7: reviewer blocks
  counted, break_run.py, package items upstream with the fallback, tests-counted,
  git-writes-clean, the glossary warning): 33m, 65/69 checks, 11 blocked calls.
  - **Confirmed:** /build ran `break_run.py` 15 times, all BROKEN then RESTORED (#1);
    the one `break_ac6.py` only wrapped it, to pass a break of several lines, and
    Retro 002 proposed the fix itself. With no `gh`, package items fell back to
    `Open: package: …` lines. git-writes-clean passed in every scenario. Every step
    prints "Ignoring 24 permissions.allow entries … not been trusted": expected, e2e.py
    passes the rules with `--settings` (all of today's runs show it).
  - **Fixed:** `tests-counted` missed small: the change edited a test helper four tests
    call; tests calling a changed helper now count (test from this run).
    `break_run.py -e` reads `\n` in the old and new text. /retro runs `gh repo view`
    only when the constitution names `gh` (4 blocked calls). The three reviewers read
    files with Read, Grep and Glob and run one command per Bash call (5 blocked:
    `cat`, `ls`, `echo` and chains, which the rules don't allow in a subagent).
  - **Lapse, watch:** shared-component's /spec wrote no size line (size, size-measured).
  - **Recurs:** /spec wrote `check_examples.py` and `examples.py` to work out expected
    outputs for its examples (as `check_lower.py` in 6c34051); a retro proposed a
    script. Round-1 `consistency` BLOCKERs are back in full-change (×2) and
    new-capability, so 67ee954 helps but doesn't settle it. The glossary warning fired
    ('words', 'slug', 'folder'); one glossary BLOCKER was about meaning, not case.

- **2026-12-20, `d5db8e4 local jobs2`** (confirms d5db8e4 and 2d7df2a): 28m, 61/61
  checks, 0 blocked calls.
  - **Confirmed:** every /build committed its ticked Definition of done before the
    record: 7 `git rm` calls, none failed; no `python3 -c` call in any step. The
    retros' items start with their issue title (`Open: package: …`, `Open:
    002-file-names: …`), and `open_items.py --package` lists them. A `Closes` line
    with an item's text closed one: Retro 001's open `word_count` docstring finding
    was fixed in full-change, and the next retro saw it closed.
  - **Recurs:** break scripts in three of four builds (#89 on GitHub).

- **2026-12-20, `2d7df2a` on GitHub** (tests 936f52a, 67ee954, 6c34051 and 2d7df2a
  with a tracker and pull requests): 38m, 59/60 checks, 4 blocked calls, all in /build.
  - **Confirmed:** the retros filed 9 issues (#85–#97, between the pull requests; labelled `finding` or
    `proposal`, created with `gh label list`/`create` first) and recorded each as
    `Filed: #N <issue title>`; `open_items.py 002-file-names --package` lists the eight
    package and 002 items, and the later retros wrote `seen again: #85/#88/#89/#95`
    instead of filing them again. The only `gh` calls were `issue create`, `label
    list`/`create` and `pr create`: no skill listed issues. Five pull requests, none
    merged by a skill.
  - **67ee954 confirmed:** no spec review raised `consistency` in round 1; one raised
    `glossary`.
  - **Package bug, fixed:** every /build's record commit failed first: `git rm` of the
    plan refused, because the ticked Definition-of-done boxes weren't committed
    (#94; Retro 002 then dismissed the same thing as "not a new problem", headless).
    /build now commits the ticked plan before the `git rm`. Two of the blocked calls
    were `python3 -c` to list unticked boxes (#85): /build now greps for `- [ ]`.
  - **Open, filed:** #88 `--test-first` misreads some Red lines; #89 break scripts
    (`break_*.py`) again; #90 `make_pr_body.py` to build the pull request body;
    #91 show the user each BLOCKER fixed after the last round; #95 a `Measured:` size
    line; #87 an AC3 gap in 001 (the project, not the package). Retro 001 also wrote
    `file_issues.py` to file five issues with long bodies.
  - **Not tested:** `/spec #N` and a `Closes #N` record: no scenario fixes a filed
    finding.

- **2026-12-20, `6c34051 local jobs2`** (tests 936f52a, 67ee954 and 6c34051 with no
  tracker): 24m, 61/61 checks, 0 blocked calls in the main sessions.
  - **Confirmed:** every /spec and /retro ran `open_items.py` (component too, in
    shared-component) and none listed issues; each retro is an empty `Retro NNN:`
    commit whose Decisions are `Open:` lines, as with no tracker they should be.
  - **Bug, found by Retro 002 itself:** `open_items.py 002-file-names --package`
    printed none while Retro 001 held five open package items. The retros wrote the
    kind before the title (`Open: finding — package: …`, `Open: proposal (package):
    …`), and the script read a scope prefix only at the start. Fixed: the script skips
    a leading kind and reads `(package)` as the scope (test from these lines), and the
    retro template and /retro say each item starts with its issue title.
  - **Path:** shared-component's retro-reviewer ran the script as
    `.claude/skills/retro/scripts/open_items.py`; the agent now names its full path.
  - **67ee954, partly:** round 1 still raised `consistency` in new-capability (and
    full-change, one of three BLOCKERs), but small and shared-component passed in one
    round. Watch.
  - **Harness gap, not fixed:** new-capability's spec-reviewer made a `python3 -c`
    call (to check `'İ'.lower()`), which was denied; the "no tool call was blocked"
    check reads only the main sessions, so it passed. Retro 001 filed it, and that
    session_stats' summary says "Blocked commands: none" while its /spec line lists
    the block. Both open.
  - **Retro proposals, open:** name a BLOCKER fixed after the last round "fixed, not
    re-reviewed"; check new nouns against the glossary before the review (glossary
    BLOCKER in round 1 of new-capability and full-change); a `Size measured:` line in
    /spec's record.

- **2026-12-20, `5902057 local jobs2`** (confirms db89dbc): 27m, 60/61 checks, 1
  blocked call.
  - **Confirmed:** new-capability's first Red failed on a stub ("stub returns the
    Title unchanged"); the retros call the break scripts "planned overlaps between
    criteria, not lapses" and file no finding for them; /spec made one blocked call,
    down from two, and it was an odd one (`python3 -c "print(len('a'*0))"` with an
    `ls` of the spec scripts).
  - **Recurs, across all three 001 retros:** the spec-reviewer's round 1 raises a
    `consistency` BLOCKER in every change (Summary, Goals or journey left behind a
    changed criterion). A retro proposed that /spec check consistency itself before
    asking for the review.
  - **A gap in the counts:** a break script that runs the test itself hides that
    failing run from session_stats.py (`break_ac4_guard.py`); the retro said so
    rather than guess.
  - **Still proposed, unapplied:** retros keep re-proposing earlier proposals
    (permission for `python3 -I` on package scripts, a `Measured` size line); they
    say so, as the agent asks.
- **2026-12-20, `db89dbc+changes local stopped-plan`** (the new scenario, alone, from
  run 573329a's `small`): 13/13 on its second try.
  - **First try, 11/13:** the first /spec already made a `max_length` below 1 an
    error, so the user's note had nothing for /build to stop on; /build built it,
    and the second /spec rightly started a new change. Adding `max_length` was full,
    not small. The note now asks for an upper limit (200, for Windows file names).
  - **Second try:** /build stopped after its first task, committed and pushed,
    without touching the spec; /spec amended the plan on `spec/001-max-length` (new
    size line, AC7 and D9 added); the second /build went on from the ticked task.
    The retro saw the stop in the two `Spec 001:` commits and the plan's Amended
    line, and noted that no record names it.
  - **Seen once:** the first try's second /spec added a `Size measured:` line to its
    commit "as the last retro proposed": it read a retro's unapplied proposal as an
    instruction.
- **2026-12-20, `573329a local jobs2`** (confirms a09519f and 573329a): 26m, 60/61
  checks, 2 blocked calls.
  - **Confirmed:** every /spec wrote its size line first (`size`, `size-measured`
    pass in all five); every spec committed; the retros are named `NNN-<change>.md`;
    the retro-reviewer used the per-task facts (it explained the second spec round
    by its round-1 BLOCKERs, and listed the SUGGESTIONs of each round). No review
    ended with a BLOCKER open, so the accepted-BLOCKER path didn't run.
  - **A miscount the retro found:** 002's retro saw "passed" test runs where the
    plan's Red lines said 8 and 7 tests failed. /build had piped the output through
    `sort | uniq -c`, so the line read `   1 FAILED (errors=8)`; session_stats.py now
    allows counts before `FAILED` (test first).
  - **Blocked:** `python3 -c` in /spec, twice (reading a spec, printing a plan). It
    was blocked in /spec in the run before too: a candidate for the permission
    rules, or for /spec to read with the Read tool.
- **2026-12-20, `b575370 local jobs2`** (first run of e2e.py, of the retro per change
  with the retro-reviewer and session_stats.py, and of /build running its tasks
  through): 24m, 56/61 checks, 2 blocked calls.
  - **The retro works.** All four builds ended with a retro on the change's branch,
    merged with it. The retro-reviewer cited commits and session counts, gave the
    per-task effort and named the outlier task, and found what recurs across
    retros: scripts written to break code for a Red (every change), the missing
    stub-first step in /build (proposed in 001's retro, carried by hand in 002's
    plan), the Review line not saying why a second round ran. The questions went
    "not answered", headless.
  - **Retro file names differ:** `001-slugify.md`, then `length-cap.md`,
    `error-message.md`, `file-names.md`. /retro says "the branch name without
    `spec/`", which is `001-…`; three of four dropped the number.
  - **new-capability: /spec stopped after two rounds with open BLOCKERs**, as the
    NOTE says (decline accepting one), so it committed nothing (`no-leftovers`,
    `plan-committed`). The harness committed the leftovers and /build built on a
    spec no reviewer had passed; /build's own retro reported that. The store kept
    its earlier `e2e-after-new-capability`, as the new tag rule says.
  - **full-change: no size line before the edit** (`size`, `size-measured`): /spec
    went straight to editing; the commit had `Size: full` and the measurement
    agreed. The skill is clear (line 25); the read-only selection case
    `wording-hides-a-criterion` shows the same order, branch and edit first.
  - **Blocked:** `python3 -c` in /spec 001 and `cat >> tests/…` in /build 002.
  - **Lanes:** lane 2 forked from lane 1's remote, at this run's full-change, though
    that scenario missed and the store kept the old tag.
- **2026-12-19, `bcb6f38+changes local jobs2`** (the five cuts: one pull request
  per change opened by /build, no Reconcile, no Workaround lines, no spec limits,
  five Principles): 13m, 40/63 checks, 3 blocked calls. One deadlock caused the
  misses; it isn't a cut, since /build's review step and the acceptance-reviewer
  didn't change.
  - /spec 001 wrote an Implementation bullet ("drops characters that don't encode
    to ASCII") that contradicts its own AC2 and D2 ("Søren" → `s-ren`), and the
    spec-reviewer didn't see it. /build followed AC2 and D2, and the
    acceptance-reviewer called the bullet a BLOCKER in both rounds. /build may not
    edit `spec.md`, so it wrote the BLOCKER down as a Finding, then stopped
    anyway, with the plan still on the branch and no record.
  - Everything after followed the rules on that state. full-change and wording
    started nothing, since capability 001 had an open change, and each named the
    branch and the `/spec 001` fix. small passed on its own. Lane 2 forked from a
    main with no capability, so its /spec numbered the new one 001, and /build 002
    and /retro 002 found nothing.
  - Open: whether /build commits the record when every remaining BLOCKER is out of
    its scope and written down as a Finding, and whether the spec-reviewer should
    catch an Implementation bullet that contradicts a criterion (a reviewer case).
  - Blocked: a `python3 - <<EOF` heredoc and a `python3 -c` in /spec, and a
    chained `cat …; python3` in /retro.

- **2026-12-19, `f2323e6 local jobs2 one-open-change`, then `declined-permissions`**
  (the two scenarios outside the full run, after e2eaf75): one-open-change 9/10, 3
  blocked calls; declined-permissions 3/3, none blocked.
  - The second /spec did what the rule says: it named the open branch
    `spec/001-length-60`, said its own change (the error's character count, AC2)
    doesn't belong with that plan (the length limit), that `/build 001` and the
    user's merge come first, and created nothing. /build then built the one plan.
  - `size` missed because the scenario was wrong: it expected small, but since
    full-change the 50-character limit is in two criteria and three decisions, so
    /spec's full is right. Fixed: the scenario's size is full.
  - Blocked: `git ls-tree` twice, as /spec listed the open branch's files to see if
    it had a plan. It only reads; the permission rules now allow it. Also one
    `python3 -c` in /build (accepted).
  - declined-permissions: wrote no rules, still wrote the constitution, glossary and
    the import line, and said each command will be asked for instead.
  - Harness: `SCENARIOS=one-open-change,declined-permissions` is refused, since one
    run takes only a chain; run independent scenarios one at a time.

- **2026-12-19, `e2eaf75 local jobs2`** (first run after the trace left the package,
  host-neutral pull requests, one open change per capability, /idea folded into /spec,
  the shorter /spec; selection 10/10 before it): 23m, 62/63 checks, 5 blocked calls.
  - Every check but the blocked calls passed, shared-component included: /spec 002
    extracted the component, moved 001 onto it, and both reviews and records are in place.
  - /bootstrap: no hook, merge method recorded, force pushes denied, next step
    `/spec <one-line description>`. /spec on a new idea stated `Size: full — new
    capability` first and created 001; headless, the domain and build interviews are
    settled silently, so their order can't be read from the output.
  - Test first: 15 of 17, and 36 of 41, seen failing first; every test that passed at
    once (2 and 5) was seen failing with the code broken. The records paste
    `--test-first` as it printed.
  - /retro 001 worked from the records alone and kept the user's words; no mention of
    a trace.
  - Blocked: `python3 -c` chained with the suite or a commit (3, accepted one-offs; the
    records list them as Workarounds), a `git log -p | grep` pipe in /retro, and a
    `cat >` heredoc into `$TMP` in /spec 002.
  - Scripts on the fly: /spec writes small Python helpers to make several replacements
    in a spec at once (full-change 2, shared-component 4). Style, not a missing
    package script; watch whether it recurs.
  - Not run: `one-open-change` and `declined-permissions` (outside the full run).
