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
- **Then** the Slug has as many of the Title's first words as fit in 50 characters, each one whole: a word is what stands between two spaces in the Title, so `don't` is in the Slug as `don-t` or not at all

### AC4 — first word too long
- **Given** a Title whose first word alone gives more than 50 characters
- **When** it is slugified
- **Then** a ValueError is raised that includes the Title

## Decisions
- **D1 — Hyphen separator.** Chosen over underscores because URLs use hyphens.
- **D2 — A word is what stands between two spaces in the Title.** Chosen over cutting at any hyphen of the Slug, because that could leave `don` of `don't`. **Assumed (headless)**
- **D3 — A first word longer than 50 characters is an error.** `slugify` raises a ValueError that includes the Title. Chosen over cutting the word, because a cut word misleads the reader. **Assumed (headless)**

## Implementation

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_slug.py` | `textkit/slug.py` |
| AC2 | `tests/test_slug.py` | `textkit/slug.py` |
| AC3 | `tests/test_slug.py` | `textkit/slug.py` |
| AC4 | `tests/test_slug.py` | `textkit/slug.py` |
