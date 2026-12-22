# Capability 001: Slugs

Summary: An Editor turns a Title into a Slug for the post's URL.

## User journey
1. **Editor** passes a Title and a length limit to `slugify` and gets a Slug → AC1

**Alternatives and failures**
- The Title has no letters or digits → AC2
- The Slug would be longer than the limit → AC3

## Requirements & acceptance criteria

### AC1 — basic title
- **Given** a Title with letters or digits, whose words joined by hyphens fit the limit
- **When** it is slugified
- **Then** the Slug is its lowercase words joined by hyphens

### AC2 — nothing usable
- **Given** a Title with no letters or digits
- **When** it is slugified
- **Then** the Slug is empty

### AC3 — length limit
- **Given** a Title whose words joined by hyphens are longer than the limit
- **When** it is slugified
- **Then** the Slug is their first characters up to the limit, without a hyphen at the end

## Decisions
- **D1 — Hyphen separator.** Chosen over underscores because URLs use hyphens.
- **D2 — The caller always gives the limit.** Chosen over a default because each site has its own; it is a whole number of at least 1, which the caller ensures.

## Implementation

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_slug.py` | `textkit/slug.py` |
| AC2 | `tests/test_slug.py` | `textkit/slug.py` |
| AC3 | `tests/test_slug.py` | `textkit/slug.py` |
