# Capability 001: Slugs

## Summary
An Editor turns a Title into a Slug for the post's URL.

## User journey
1. **Editor** passes a Title to `slugify` and gets a Slug → AC1
2. **Editor** passes a separator too, and gets a Slug whose words it joins → AC3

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
- **Then** the Slug is empty

### AC3 — chosen separator
- **Given** a Title with letters or digits and a separator, such as `.`
- **When** it is slugified with that separator
- **Then** the Slug is its lowercase words joined by the separator: "Hello World" with `.` gives `hello.world`

## Decisions
- **D1 — Hyphen separator.** Chosen over underscores because URLs use hyphens.

## Implementation

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_slug.py` | `textkit/slug.py` |
| AC2 | `tests/test_slug.py` | `textkit/slug.py` |
| AC3 | `tests/test_slug.py` | `textkit/slug.py`: `slugify(title, separator="-")` passes `re.escape(separator)` to `re.sub` as the replacement for each run of other characters, so a separator such as `.` is taken literally |
