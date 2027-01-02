# Capability 002: File names

Summary: An Editor turns a Title into a File Name for the post's text.

**Components used:** [Title shortener](../components/title-shortener.md)

## User journey
1. **Editor** passes a Title to `file_name` and gets a File Name → AC1

**Alternatives and failures**
- The Title has no letters or digits → AC2

## Requirements & acceptance criteria

### AC1 — basic title
- **Given** a Title with letters or digits
- **When** it is made into a File Name
- **Then** the File Name is what the Title shortener gives for the lowercase Title, with underscores and a limit of 50 characters

### AC2 — nothing usable
- **Given** a Title with no letters or digits
- **When** it is made into a File Name
- **Then** the File Name is empty

## Decisions
- **D1 — Underscore separator.** Chosen over hyphens because the Editors' other files have underscores.
