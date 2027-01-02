# Capability 001: Slugs

Summary: An Editor turns a Title into a Slug for the post's URL.

**Components used:** [Title shortener](../components/title-shortener.md)

## User journey
1. **Editor** passes a Title to `slugify` and gets a Slug → AC1

**Alternatives and failures**
- The Title has no letters or digits → AC2

## Requirements & acceptance criteria

### AC1 — basic title
- **Given** a Title with letters or digits
- **When** it is slugified
- **Then** the Slug is what the Title shortener gives for the lowercase Title, with hyphens and a limit of 40 characters

### AC2 — nothing usable
- **Given** a Title with no letters or digits
- **When** it is slugified
- **Then** the Slug is empty

## Decisions
- **D1 — Hyphen separator.** Chosen over underscores because URLs use hyphens.
