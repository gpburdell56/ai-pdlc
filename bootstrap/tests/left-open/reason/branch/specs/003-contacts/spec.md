# Capability 003: Contacts

Summary: The Clerk keeps the people outside the company who get a copy of the bills, with their email address.

**Components used:** none

## User journey
1. **Clerk** runs `add-contact` with a name and an email address, and the contact is kept → AC1
2. **Clerk** runs `list-contacts` and sees them → AC2

**Alternatives and failures**
- the address is stored already → AC3

## Requirements & acceptance criteria

### AC1 — keep a contact
- **Given** a person's name and email address
- **When** the Clerk adds them
- **Then** the contact is stored with both

### AC2 — list them
- **Given** stored contacts
- **When** the Clerk lists them
- **Then** each is printed with its name and email address, in the order added

### AC3 — same address again
- **Given** a stored contact
- **When** the Clerk adds a contact with the same email address
- **Then** the new name replaces the old one, and there is still one contact with that address

## Decisions
- **D1 — Name and address only.** Chosen over a full address card because the Clerk only ever emails them.
- **D2 — The address says who a contact is.** Chosen over a contact number because an email address belongs to one person only, so the same address means the same person under a new name.
