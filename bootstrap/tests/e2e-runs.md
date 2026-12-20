# e2e run log

What reading each e2e run found (see [e2e.md](e2e.md) for how to read one). Newest first. One entry per run that was read: the history label, the result, what
reading found and what was done about it.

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

- **2026-12-19, `ec41638 local jobs2`** (confirms 6993e51 test-first from the plan,
  4021d65 local by default, 0283b90 break the code for a test that passed at once):
  31m, 63/78 checks, 9 blocked calls. Most misses come from two causes, not from the
  skills going wrong:
  - `small` had nothing to do (8 misses): new-capability had already chosen on its
    own (its D3) to put the Title in the error message, so /spec found the spec
    already said it, and wrote no plan. The scenario's request depends on what an
    earlier step happens to choose.
  - `shared-component` stopped before its record (6 misses), as it should: /spec
    002 wrote a wrong component Implementation line (the separator "escaped by
    `re.escape`"), the spec-reviewer didn't catch it, the acceptance-reviewer
    blocked it twice, and /build stopped instead of editing the spec.
  - Test first, in lane 1: both records copied `--test-first`'s counts; every test
    that passed at once (6) was seen failing with the code broken; no green without
    a red. But /build wrote some `Red:` lines only in the plan, not in chat (the
    trace counted 4 tests never seen failing, and 0 breaks), and it wrote the lines
    in forms the parsers miss: prose after a `Green:` line, two groups on one `Red:`
    line, `both fail with` for a break. In shared-component, `--test-first` listed
    tests as never seen failing that /build says it saw fail.
  - Blocked: `python3 -B -m unittest` 4 times. The break step's "run again from a
    clean start" made /build reach for `-B`, which the test command's rule doesn't
    cover. Also `python3 -c` twice.
  - wording: /spec measured before stating its size (1 of 4 /spec runs).
  - Budgets: full-change 8.1m of 8 (five breaks), shared-component 14.4m of 12 (two
    review rounds).

- **2026-12-19, `347656e+changes local jobs2 declined-permissions`** (the new
  scenario alone): 1m, 6/6 checks, 1 blocked call (a chained `ls … 2>&1`). The first
  try had 9 blocked calls: the harness gave the setup tools only to the scenario
  named `bootstrap`; now every `/bootstrap` step gets them. `/bootstrap` wrote no
  rules, still wrote the constitution and the trace hook, and its report says the
  rules were declined and each command will be asked for. Miss: it ran the dry run
  and went on without showing the rules or asking, so the decline shows only in the
  report. With no `gh` there are no deny rules, yet step 6 says to tell the user
  what they stop. Left for now: watch the next runs of this scenario.

- **2026-12-19, `72a5372 local jobs2`** (confirms ad455be and 72a5372): 25m, 75/79
  checks, 2 blocked calls. Every /spec stated its size before measuring (wording and
  small too); test first improved from 5 of 11 to 9 of 13 criteria seen failing.
  Misses:
  - `plan-removed` (shared-component) was a harness flake, not the skills: the
    record was there. Under `pipefail`, `git log … | grep -q` fails when grep exits
    before git has written everything (85 of 200 tries on that state). Fixed: no
    check pipes into `grep -q` (an install check keeps it so), and
    `install.test.sh` runs its checks without pipefail.
  - /build still has greens with no red: 001 AC2, 002 G1, AC1/AC6, AC3. In 001 it
    then wrote "Every Green line has a Red line … before it", which wasn't true, so
    the self-check alone doesn't hold. Left for now; the record's Process line
    ("31 of 37 tests seen failing first") claims more than the trace shows.

- **2026-12-19, `02c3219 local jobs2`** (first local run, two lanes): 26m against 34m
  for the GitHub run before it, 74/79 checks, 3 blocked calls (none for gh: the
  local rules have no gh rules). Both lanes ran start to finish; shared-component
  forked from full-change as soon as it was tagged. Every merge, plan, record and
  `all-merged` check passed without GitHub, so the no-pull-requests,
  no-tracker path works. Misses, all `trace-complete`:
  - The wording path required `pr.opened`, which a project without pull requests
    never has. Fixed: no path requires it.
  - /spec for wording and small still wrote the size line only in the final
    message, after editing (full-size changes stated it first). Now asked for in
    the reading step and at the start of each path.
  - /build 001 AC1: a green with no red. Fixed in ad455be (after this run started).
  Selection after the /spec change: 8/9, then `unsure` 2/2 on rerun (once it
  stopped without a size line, saying the read-only session couldn't edit).

- **2026-12-19, `5230587`** (confirms the fixes from the run below): 34m, 73/78
  checks, 10 blocked calls. Confirmed: `reviewers-ran` ok in every scenario; the
  trace counts every review round (spec-reviewer 8 rounds over 4 runs, BLOCKERs plan
  ×5, consistency ×3, components ×1); /retro 002 filed #81 with the `finding` label;
  3 of 4 /spec runs state their size before measuring (the miss is the wording run,
  which stated it only at the end); selection 9/9. Tokens about as before (/spec
  18.5k out/74k in/0.9M cache reads, /build 17.6k/72k/1.4M). The five misses are
  all `trace-complete`:
  - Trace: a `Red:` line for several tests at once ("4 `test_g2_*` tests fail")
    wasn't read, because it said "fail", not "fails". Fixed: both are read.
  - /build: 6 of 11 tested criteria have no `Red:` line at all, so the trace can't
    say they were seen failing: small's build wrote no Red or Green lines; 002's
    tasks 4, 6 and 7 went straight to Green; 001 AC1 likewise. Second run in a row:
    next to fix in /build.

- **2026-12-19, `e2a790a`** (first run of the plan hand-off, the trace and token
  counts): 31m, 71/78 checks, 12 blocked calls, every scenario within budget. Every
  plan was committed, built, recorded and removed; every PR merged; acceptance
  `done` BLOCKERs gone (one `proof`). Tokens per run fell against the e2e4 baseline:
  /spec 15k out/63k in/0.6M cache reads (was 27k/83k/1.3M), /build 18k/72k/1.9M
  (was 21k/97k/3M); shared-component is the costliest (build 35k/109k/4M, two
  review rounds each). Claude Code 2.1.353 now prints that the clone's allow rules
  are ignored as untrusted; `--settings` still applies them, so harmless. Found:
  - Harness: `reviewers-ran` greps the step output, which named no reviewer in
    full-change and small, though the trace has a `review` from each. Should read
    the trace.
  - Trace: a command chaining `check_specs.py --size` and `git commit` records only
    the measure (small: no `plan.committed`), and its reasons pick up later output
    (gh's help text). A second review round sent with SendMessage to the same
    reviewer isn't counted (002: trace 1 round each, records 2) — /retro 002 noticed.
  - /spec: every /spec still writes its size line only in the final message, after
    the measure (`out of order` in all four). The "before anything else" wording
    hasn't worked in two runs.
  - /build: greens without a red first: 001 AC1, AC2 (new-capability), 002 AC5;
    small's build wrote a `Red:` but no `Green:`.
  - Permissions: the package doesn't allow `gh label create` or `gh issue edit`, so
    /retro 002 filed #72 without the `finding` label. `python3 -c` blocked 6 times
    (ticking plan boxes, Unicode checks); /retro 002 proposes Edit and scripts instead.
  - selection.py 7/9: wording-hides-a-criterion and small-one-criterion stated
    full, with reasons that hold on the state this run leaves (the 50 limit is now
    in D3, the journey and the glossary's Slug). The cases need new requests.

  Done, not yet confirmed by a run: `reviewers-ran` reads the trace; the trace
  reads a measure and a commit in one command, keeps only the SIZE block's
  reasons, and counts a round resumed with SendMessage (its verdict comes in a task
  notification), with its own tokens; /spec writes the size line as a message of
  its own before any other step; /build ticks boxes with the Edit tool; the gh
  rules allow `gh label create` and /retro creates the `finding` label if missing;
  two new selection requests (9/9 after). Left as is: /build's missing reds and
  greens (watch the next run), ad hoc `python3 -c` checks (a user gets a prompt).

- **2026-12-19, `de7e8a7+changes steps 1..15`** (before scenarios; steps 1..15 are
  the eight scenarios in order): 41m, 15/15 checks, 26 blocked calls. Read for
  incidents only (this file didn't exist yet). Scripts in the temp folder were
  blocked by a `:*` rule that needs a whole word: fixed with a glob. Tick text with
  backticks in double quotes was blocked: /build now says single quotes. Both fixed
  in b9645b5, not yet confirmed by a run. Over budget (set after this run): small
  (4.0m) and shared-component (16.0m, of which 9.5m in /spec 002). This run used
  the user's own plugins and settings; later runs are isolated.
