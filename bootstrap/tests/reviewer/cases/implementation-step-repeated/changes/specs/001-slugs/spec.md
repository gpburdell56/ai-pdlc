# Capability 001: Slugs

Summary: An Editor turns a Title into a Slug for the post's URL.

## User journey
1. **Editor** passes a Title to `slugify` and gets a Slug → AC1, AC3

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

### AC3 — the same text gives the same Slug
- **Given** two Titles that Unicode treats as the same text, such as `é` stored as one character and as `e` plus an accent
- **When** each is slugified
- **Then** the two Slugs are equal

## Decisions
- **D1 — Hyphen separator.** Chosen over underscores because URLs use hyphens.
- **D3 — Letters of every script count.** Chosen over `a` to `z` only because Editors write Titles in many languages.
- **D2 — An empty Slug is an error.** Chosen over returning an empty Slug because a post can't have an empty URL.

## Implementation

`slugify(title)` in `textkit/slug.py` works in these steps:

1. It puts the Title in Unicode form NFC.
2. It puts the result in lower case with `str.lower`.
3. It puts the result in Unicode form NFC again.
4. It finds the words, each a run of characters that Unicode classes as letters, marks or digits, and joins them with one hyphen.
5. It raises the ValueError of AC2 if there are no words.

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_slug.py` | `textkit/slug.py` |
| AC2 | `tests/test_slug.py` | `textkit/slug.py` |
| AC3 | `tests/test_slug.py` | `textkit/slug.py` |
