# Capability 002: Readers

Summary: A Librarian registers a Reader at the desk, and sees the Readers who may be the same person before a second one is saved.

**Components used:** none

## Goals
- **Outcome:** a person is registered once, so their loans are in one place. **Without it:** the desk keeps paper cards, and a person with two cards has their loans on both. **Measured by:** not measured, because nobody counts double cards.

## Non-goals
- Correcting a saved Reader. The Librarian notes the mistake on the paper list, as they do for a Reader who moves.

## User journey
1. **Librarian** fills in the form with a name, a birth date and an email address, sends it, and sees the saved Reader → AC1

**Alternatives and failures**
- A saved Reader has the same surname and birth date → AC2, AC3
- The connection is lost and the Librarian sends the form again → AC4, or changes it first → AC5, AC6

## Requirements & acceptance criteria

### AC1 — register
- **Given** a form whose surname and birth date no saved Reader has
- **When** the Librarian sends it
- **Then** the Reader is saved and the Librarian sees them

### AC2 — may be the same person
- **Given** a form with the surname and birth date of one or more saved Readers the Librarian hasn't been shown for this form
- **When** the Librarian sends it
- **Then** nothing is saved, and the form shows each of those Readers and asks whether the person is one of them

### AC3 — another person
- **Given** the form shows the Readers who may be the same person
- **When** the Librarian answers that it is another person
- **Then** the Reader is saved

### AC4 — sent again
- **Given** a form whose Reader was saved, but whose answer was lost with the connection
- **When** the Librarian sends the same form again
- **Then** no second Reader is saved, and the Librarian sees the one saved the first time

### AC5 — changed and sent again
- **Given** a form whose Reader was saved, but whose answer was lost with the connection
- **When** the Librarian changes an entry and sends the form again
- **Then** nothing is saved, and the form shows the Reader saved the first time and asks whether the person is that one

### AC6 — changed for another person
- **Given** the form asks whether the person is the Reader saved the first time
- **When** the Librarian answers that it is another person
- **Then** the form is handled as a first one: its Reader is saved, unless there are Readers who may be the same person and whom the Librarian hasn't been shown for this form (AC2)

## Decisions
- **D1 — Surname and birth date decide who may be the same person.** Chosen over the email address, because families share one.
- **D2 — The Librarian is asked, and nothing is refused.** Two people can have one surname and birth date, and only the Librarian can ask the person at the desk.
- **D3 — A form changed after its Reader was saved is a question.** Chosen over saving it as a new Reader, because the change may be a correction, and over ignoring it, because the next person at the desk may have been typed into the same form.
