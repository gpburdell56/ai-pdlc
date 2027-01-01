# Capability 002: Readers

Summary: A Librarian registers a Reader at the desk, and sees the Readers who may be the same person before a second one is saved.

**Components used:** none

## Goals
- **Outcome:** a person is registered once, so their loans are in one place. **Without it:** the desk keeps paper cards, and a person with two cards has their loans on both. **Measured by:** not measured, because nobody counts double cards.

## User journey
1. **Librarian** fills in the form with a name, a birth date and an email address, sends it, and sees the saved Reader → AC1

**Alternatives and failures**
- A saved Reader has the same surname and birth date → AC2, AC3
- The connection is lost and the Librarian sends the form again → AC4, or changes it first → AC5, AC6, AC7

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
- **Then** nothing is saved, and the form shows the Reader saved the first time and asks whether to change that one or to register another person

### AC6 — change the saved one
- **Given** the form asks whether to change the Reader saved the first time
- **When** the Librarian answers to change that one
- **Then** that Reader has the form's entries, and no second Reader is saved

### AC7 — register another person
- **Given** the form asks whether to change the Reader saved the first time
- **When** the Librarian answers to register another person
- **Then** the form is handled as a first one: the form's Reader is saved (AC1), unless there are Readers who may be the same person and whom the Librarian hasn't been shown (AC2)

## Decisions
- **D1 — Surname and birth date decide who may be the same person.** Chosen over the email address, because families share one.
- **D2 — The Librarian is asked, and nothing is refused.** Two people can have one surname and birth date, and only the Librarian can ask the person at the desk.
- **D3 — A form changed after its Reader was saved is a question.** Chosen over changing the saved Reader at once, because the next person at the desk may have been typed into the same form.
