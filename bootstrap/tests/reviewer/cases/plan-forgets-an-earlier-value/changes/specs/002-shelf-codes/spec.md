# Capability 002: Shelf codes

Summary: A Librarian gives each Book a Shelf Code, changes it, and withdraws the Book. A code that belonged to a withdrawn Book is used again only after the Librarian has seen which Book had it.

**Components used:** none

## Goals
- **Outcome:** an old loan slip, which has only a Shelf Code on it, can be traced to the right Book. **Without it:** the desk keeps a paper list, and a code used twice leads to the wrong Book. **Measured by:** not measured, because nobody counts slips that were traced wrongly.

## Non-goals
- Asking about a code that a Book still on the shelf had earlier. The Librarian can ask for that Book at the desk.
- Bringing a withdrawn Book back. It is added as a new Book.

## User journey
1. **Librarian** adds a Book with its name and a Shelf Code → AC1
2. **Librarian** changes the Book's Shelf Code when it moves to another shelf → AC2
3. **Librarian** withdraws the Book when it is worn out → AC3

**Alternatives and failures**
- A Book on the shelf has the Shelf Code → AC4
- The Shelf Code belonged to a withdrawn Book → AC5, AC6
- The name has no letter or digit, or the Shelf Code has another form → AC7

## Requirements & acceptance criteria

### AC1 — add
- **Given** a name and a Shelf Code that AC4, AC5 and AC7 don't stop
- **When** the Librarian adds the Book
- **Then** it is on the shelf with that name and Shelf Code

### AC2 — change the code
- **Given** a Book on the shelf and a Shelf Code that AC4, AC5 and AC7 don't stop
- **When** the Librarian changes the Book's Shelf Code to it
- **Then** the Book has the new Shelf Code

### AC3 — withdraw
- **Given** a Book on the shelf
- **When** the Librarian withdraws it
- **Then** it is no longer on the shelf, and the day is kept

### AC4 — code in use
- **Given** a Shelf Code that another Book on the shelf has
- **When** the Librarian adds a Book with it, or changes a Book's Shelf Code to it
- **Then** nothing is saved, and the Librarian sees the Book that has it

### AC5 — code that belonged to a withdrawn Book
- **Given** a Shelf Code that belonged to one or more withdrawn Books, and that no Book on the shelf has
- **When** the Librarian adds a Book with it, or changes a Book's Shelf Code to it
- **Then** nothing is saved, and the Librarian sees the name of each of those Books and the day it was withdrawn, and is asked whether to use the code again

### AC6 — use it again
- **Given** the question of AC5
- **When** the Librarian answers yes
- **Then** the Book is added, or has the new Shelf Code, and the withdrawn Books stay as they were

### AC7 — wrong entry
- **Given** a name without any letter or digit, or a Shelf Code that isn't three capital letters, a space and three digits
- **When** the Librarian adds a Book or changes its Shelf Code
- **Then** nothing is saved, and the Librarian sees which entry is wrong

## Decisions
- **D1 — A code of a withdrawn Book can be used again, after a question.** Chosen over refusing it, because the library would run out of codes for a shelf, and over allowing it without a word, because old loan slips have only the code on them.
- **D2 — A code in use is always refused.** Chosen over a question, because two Books on the shelf with one code can't be told apart.
- **D3 — No check for two Librarians at the same moment.** There is one computer at the desk, and one Librarian uses it at a time.
- **D4 — The desk's program keeps the Books.** It saves and loads them between runs, as it does with the rest of what `textkit` gives it. Chosen over storing them here, which would keep them in two places.
