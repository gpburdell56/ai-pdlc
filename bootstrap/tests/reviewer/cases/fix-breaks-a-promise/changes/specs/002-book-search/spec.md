# Capability 002: Book search

Summary: A Librarian finds a Book by part of its name or of its ISBN, as they read it on the cover.

**Components used:** none

## Goals
- **Outcome:** a Librarian finds a Book from whatever part of the cover can still be read. **Without it:** they walk to the shelf. **Measured by:** not measured.

## User journey
1. **Librarian** types part of a Book's name or ISBN and sees the Books that match → AC1, AC2

**Alternatives and failures**
- No Book matches → AC3

## Requirements & acceptance criteria

### AC1 — by name
- **Given** saved Books
- **When** the Librarian searches for a text
- **Then** they see each Book whose name contains it, in any letter case

### AC2 — by ISBN
- **Given** saved Books
- **When** the Librarian searches for any part of an ISBN, as it is printed on the Book or without its hyphens
- **Then** they see each Book whose ISBN contains that part

### AC3 — nothing found
- **Given** no Book matches
- **When** the Librarian searches
- **Then** they see an empty list

## Decisions
- **D1 — One search field for both.** Chosen over a field for each, because the Librarian types what they can read.
