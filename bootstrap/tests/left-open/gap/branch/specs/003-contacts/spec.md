# Capability 003: Contacts

Summary: The Clerk keeps the people outside the company who get a copy of the bills, with their email address.

**Components used:** none

## User journey
1. **Clerk** runs `add-contact` with a name and an email address, and the contact is kept → AC1
2. **Clerk** runs `list-contacts` and sees them → AC2

## Requirements & acceptance criteria

### AC1 — keep a contact
- **Given** a person's name and email address
- **When** the Clerk adds them
- **Then** the contact is stored with both

### AC2 — list them
- **Given** stored contacts
- **When** the Clerk lists them
- **Then** each is printed with its name and email address, in the order added

## Decisions
- **D1 — Name and address only.** Chosen over a full address card because the Clerk only ever emails them.
