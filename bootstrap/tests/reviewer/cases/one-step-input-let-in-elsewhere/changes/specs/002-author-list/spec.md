# Capability 002: Author list

Summary: An Editor sees every author with their number, to look up the number that finds an author.

## User journey
1. **Editor** asks for the list with `lines` and gets each author with their number → AC1

**Alternatives and failures**
- There are no authors → AC2

## Requirements & acceptance criteria

### AC1 — one line for each author
- **Given** a list with authors
- **When** the Editor asks for its lines
- **Then** they get exactly one line for each author, `<number>: <name>`, in the order the authors were added

### AC2 — no authors
- **Given** a list with no authors
- **When** the Editor asks for its lines
- **Then** they get an empty text

## Decisions
- **D1 — In the order added.** Chosen over sorting by name because the number is the author's place in that order.

## Implementation

**Components used:** none

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_authors.py` | `textkit/authors.py` |
| AC2 | `tests/test_authors.py` | `textkit/authors.py` |
