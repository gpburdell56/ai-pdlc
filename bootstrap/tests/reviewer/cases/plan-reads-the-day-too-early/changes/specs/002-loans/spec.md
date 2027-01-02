# Capability 002: Loans

Summary: A Librarian writes down a Loan at the desk, with today's date filled in, and sees the Loans of a day.

**Components used:** none

## Goals
- **Outcome:** each Loan is written down with the day the book left. **Without it:** the desk writes Loans on paper slips, and some have no day. **Measured by:** not measured, because nobody counts slips without a day.

## Non-goals
- Changing or deleting a saved Loan. The Librarian notes the mistake on the paper list.
- Closing the program or signing out. It stays open on the desk's computer, overnight too.

## User journey
1. **Librarian** opens the form for a Loan, and today's date is filled in → AC1
2. **Librarian** enters the person's and the book's name, and saves the Loan → AC2
3. **Librarian** looks at the Loans of a day → AC4

**Alternatives and failures**
- The Loan was yesterday or earlier: the Librarian changes the day → AC2
- A name is missing, or the day is wrong or in the future → AC3

## Requirements & acceptance criteria

### AC1 — today is filled in
- **Given** the program is open
- **When** the Librarian opens the form for a Loan
- **Then** the form has today's date as the day of the Loan, and both names are empty

### AC2 — save
- **Given** a form with both names, and a day that is today or earlier
- **When** the Librarian saves it
- **Then** the Loan is saved with what the form says

### AC3 — wrong entry
- **Given** a form with a name that is empty or only spaces, or a day that isn't a date or is later than today
- **When** the Librarian saves it
- **Then** nothing is saved, the form says which entries are wrong, and everything entered stays in it

### AC4 — the Loans of a day
- **Given** a day
- **When** the Librarian asks for its Loans
- **Then** they see the Loans with that day, in the order they were saved, or none

## Decisions
- **D1 — Today is filled in, and can be changed.** Chosen over always using today, because a Loan is sometimes written down a day later.
- **D2 — The form says when something is wrong, and keeps the entries.** Chosen over an empty form, because the person is waiting at the desk.
