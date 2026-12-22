# Capability 001: Slugs

Summary: An Editor turns a Title into a Slug for the post's URL.

## User journey
1. **Editor** passes a Title to `slugify` and gets a Slug → AC1

**Alternatives and failures**
- The Title has no letters or digits → AC2
- The Title is long → AC3

## Requirements & acceptance criteria

### AC1 — basic title
- **Given** a Title with letters or digits
- **When** it is slugified
- **Then** the Slug is its lowercase words joined by hyphens

### AC2 — nothing usable
- **Given** a Title with no letters or digits
- **When** it is slugified
- **Then** `slugify` raises a `ValueError` that names the Title

### AC3 — long title
- **Given** a Title whose words joined by hyphens take more than 40 characters
- **When** it is slugified
- **Then** the Slug is the first 40 characters, without a hyphen at the end

## Decisions
- **D1 — Hyphen separator.** Chosen over underscores because URLs use hyphens.
- **D2 — Reject a Title with nothing usable.** Chosen over an empty Slug because a post with no Slug can't be opened.
- **D3 — Limit of 40 characters.** Chosen over no limit because long URLs are cut in emails.

## Implementation

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_slug.py` | `textkit/slug.py` |
| AC2 | `tests/test_slug.py` | `textkit/slug.py` |
| AC3 | `tests/test_slug.py` | `textkit/slug.py` |
