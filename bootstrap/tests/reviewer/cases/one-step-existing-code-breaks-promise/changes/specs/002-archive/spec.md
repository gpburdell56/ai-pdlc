# Capability 002: Archive

Summary: An Editor files each post's Slug under its month and sees how many posts each month has.

## User journey
1. **Editor** files a Slug under a month with `add` → AC1
2. **Editor** sees how many posts each month has with `counts` → AC2

## Requirements & acceptance criteria

### AC1 — counted once
- **Given** a Slug that is filed under a month
- **When** it is filed under the same month again
- **Then** nothing is added, so the post is counted once in that month

### AC2 — counts
- **Given** an archive
- **When** the Editor asks for its counts
- **Then** they get each month that has posts, with the number of its posts

## Decisions
- **D1 — Only months with posts are listed.** Chosen over listing empty months too because the archive page links to months that have something to show.

## Implementation

**Components used:** none

The archive is a list of (month, Slug) pairs.

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_archive.py` | `textkit/archive.py` |
| AC2 | `tests/test_archive.py` | `textkit/archive.py` |
