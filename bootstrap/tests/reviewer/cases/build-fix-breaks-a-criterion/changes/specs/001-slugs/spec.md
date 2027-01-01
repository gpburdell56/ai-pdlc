# Capability 001: Slugs

Summary: An Editor turns a Title into a Slug for the post's URL.

**Components used:** none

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
- **Given** a Title whose Slug would be longer than 40 characters
- **When** it is slugified
- **Then** the Slug has as many of the Title's first words as fit in 40 characters, each one whole

### AC4 — first word too long
- **Given** a Title whose first word has more than 40 letters and digits
- **When** it is slugified
- **Then** the Slug is the first 40 characters of that word, in lowercase

## Decisions
- **D1 — Hyphen separator.** Chosen over underscores because URLs use hyphens.
- **D2 — A first word that is too long is cut.** Chosen over an error, because an Editor can't change a name in a Title.
