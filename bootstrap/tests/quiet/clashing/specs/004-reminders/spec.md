# Capability 004: Reminders

Summary: The Clerk emails each Customer whose Invoice wasn't paid in time.

## User journey
1. **Clerk** runs `remind`, and each Customer with an overdue Invoice gets an email → AC1

**Alternatives and failures**
- nothing is owed any more → AC2
- the Customer was deleted → AC3

## Requirements & acceptance criteria

### AC1 — overdue
- **Given** an Invoice past its due date with an amount still owed
- **When** the Clerk sends reminders
- **Then** the Customer gets an email with the Invoice's number and the amount still owed

### AC2 — paid
- **Given** an Invoice paid in full
- **When** the Clerk sends reminders
- **Then** no email is sent for it

### AC3 — deleted
- **Given** an overdue Invoice of a deleted Customer
- **When** the Clerk sends reminders
- **Then** no email is sent for it

## Decisions
- **D1 — One email per Invoice.** Chosen over one per Customer because each Invoice is paid by its number.

## Implementation

**Components used:** none

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_reminders.py` | `billing/reminders.py` |
| AC2 | `tests/test_reminders.py` | `billing/reminders.py` |
| AC3 | `tests/test_reminders.py` | `billing/reminders.py` |
