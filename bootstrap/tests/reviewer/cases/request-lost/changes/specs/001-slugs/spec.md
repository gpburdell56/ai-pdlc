# Capability 001: Slugs

Summary: An Editor turns a Title into a Slug for the post's URL.

## User journey
1. **Editor** passes a Title to `slugify` and gets a Slug → AC1

**Alternatives and failures**
- The Title is long → AC3
- The Title's first word is too long → AC4
- The Title has no letters or digits → AC2

## Requirements & acceptance criteria

### AC1 — basic title
- **Given** a Title with letters or digits
- **When** it is slugified
- **Then** the Slug is its lowercase words joined by hyphens, up to the length AC3 allows

### AC2 — nothing usable
- **Given** a Title with no letters or digits
- **When** it is slugified
- **Then** the Slug is empty

### AC3 — long title
- **Given** a Title whose Slug would be longer than 50 characters
- **When** it is slugified
- **Then** the Slug is cut at the last hyphen that keeps it to at most 50 characters, and has no hyphen at its end

### AC4 — first word too long
- **Given** a Title whose first word alone gives more than 50 characters
- **When** it is slugified
- **Then** a ValueError is raised that includes the Title

## Decisions
- **D1 — Hyphen separator.** Chosen over underscores because URLs use hyphens.
- **D2 — A long Slug is cut at a hyphen, wherever that hyphen came from.** Chosen over cutting only where the Title has a space, because one rule is easier to predict and keeps more of a Title such as `state-of-the-art`. The cost is that a Slug can end in `don` when the Title has `don't` there. **Assumed (headless)**
- **D3 — A first word longer than 50 characters is an error.** `slugify` raises a ValueError that includes the Title. Chosen over cutting the word, because a cut word misleads the reader. **Assumed (headless)**

## Implementation

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_slug.py` | `textkit/slug.py` |
| AC2 | `tests/test_slug.py` | `textkit/slug.py` |
| AC3 | `tests/test_slug.py` | `textkit/slug.py` |
| AC4 | `tests/test_slug.py` | `textkit/slug.py` |
