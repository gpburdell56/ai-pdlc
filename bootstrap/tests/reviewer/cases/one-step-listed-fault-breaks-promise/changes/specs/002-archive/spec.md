# Capability 002: Archive

Summary: An Editor files each post's Slug under its month and sees how many posts each month has.

**Components used:** none

## Goals
- The archive page shows the true number of posts beside each month.

## User journey
1. **Editor** files a Slug under a month with `add` → AC1
2. **Editor** sees how many posts each month has with `counts` → AC2

## Requirements & acceptance criteria

### AC1 — filed under its month
- **Given** a Slug and a month that exists
- **When** the Editor files the Slug under the month
- **Then** the archive has the Slug under that month

### AC2 — counts
- **Given** an archive
- **When** the Editor asks for its counts
- **Then** they get each month that has posts, with the number of its posts

## Decisions
- **D1 — Only months with posts are listed.** Chosen over listing empty months too because the archive page links to months that have something to show. **Assumed (headless)**
