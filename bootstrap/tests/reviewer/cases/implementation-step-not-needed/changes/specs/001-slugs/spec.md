# Capability 001: Slugs

Summary: An Editor turns a Title into a Slug for the post's URL.

## User journey
1. **Editor** passes a Title to `slugify` and gets a Slug → AC1

**Alternatives and failures**
- The Title has no letters or digits → AC2

## Requirements & acceptance criteria

### AC1 — basic title
- **Given** a Title with letters or digits
- **When** it is slugified
- **Then** the Slug is its lowercase words joined by hyphens

### AC2 — nothing usable
- **Given** a Title with no letters or digits
- **When** it is slugified
- **Then** a ValueError is raised that includes the Title

## Decisions
- **D1 — Hyphen separator.** Chosen over underscores because URLs use hyphens.
- **D2 — An empty Slug is an error.** Chosen over returning an empty Slug because a post can't have an empty URL.

## Implementation

`slugify(title)` in `textkit/slug.py` works in these steps:

1. It puts the Title in lower case.
2. It finds the words, each a run of `a` to `z` and `0` to `9`, with `re.findall`, and joins them with one hyphen.
3. It replaces each run of hyphens in the result with one, and removes the hyphens at its start and end.
4. It raises the ValueError of AC2 if the result is empty.

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_slug.py` | `textkit/slug.py` |
| AC2 | `tests/test_slug.py` | `textkit/slug.py` |
