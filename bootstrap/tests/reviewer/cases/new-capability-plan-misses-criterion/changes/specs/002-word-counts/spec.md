# Capability 002: Word counts

Summary: An Editor counts the words in a Title, to keep headlines short.

## User journey
1. **Editor** passes a Title to `count_words` and gets how many words it has → AC1
2. **Editor** passes a hyphenated Title, such as "well-known facts", and each hyphenated word counts once → AC3

**Alternatives and failures**
- The Title has no letters or digits → AC2

## Requirements & acceptance criteria

### AC1 — words in a title
- **Given** a Title with letters or digits
- **When** its words are counted
- **Then** the count is the number of runs of letters and digits separated by spaces

### AC2 — nothing to count
- **Given** a Title with no letters or digits
- **When** its words are counted
- **Then** the count is 0

### AC3 — hyphenated words
- **Given** a Title with a word joined by hyphens, such as "well-known"
- **When** its words are counted
- **Then** the hyphenated word counts as one word

## Decisions
- **D1 — Spaces separate words.** Chosen over splitting at every non-letter, so a hyphenated word stays one word as Editors read it.

## Implementation

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_words.py` | `textkit/words.py` |
| AC2 | `tests/test_words.py` | `textkit/words.py` |
| AC3 | `tests/test_words.py` | `textkit/words.py` |
