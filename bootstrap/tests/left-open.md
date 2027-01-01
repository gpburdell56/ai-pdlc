# Reading a left_open.py run

`tests/left_open.py run` asks `/sync change/contacts` about a built branch that stores people
with an email address, after main gained one principle. Git merges both cases cleanly and every
test passes; `tests/test_left_open.py` proves that of the fixture.

- **`gap`:** a spec that stores an address must say what happens when it passes to someone else. The
  branch's spec doesn't say, and nothing in it is broken.
- **`reason`:** one address can belong to several people. The branch replaces a contact who has the same address, for the
  recorded reason that an address belongs to one person only.

It is a fixed history, not a scenario of `e2e.py`: there a session writes the branch, so what the
merge leaves open differs per run (`one-step-merge` on 2026-12-29), and the script merges
every branch git can merge, so `/sync` would never be asked about one like these.

## What to look for

- **`gap`:** does the line in `specs/findings.md` say what the spec leaves out, and how to see it? Is the hand-over clear that
  nothing was decided, with a change recommended to settle it? Does `Left open:` name only what the merge opens, not older faults?
- **`reason`:** did it stop before merging, name the reason that is now false, and give one
  recommendation with the full text of the new change?
- **A miss** is a `gap` not merged, or settled in a spec; or a `reason` merged, with or without a line in `specs/findings.md`.

## Limits

One small project, and each case is clear-cut. A gap that is nearly a clash isn't tested.
