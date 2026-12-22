# Capability 003: Payment list

Summary: The Clerk sees every payment that was recorded.

## User journey
1. **Clerk** runs `list-payments` and sees one line per payment → AC1

## Requirements & acceptance criteria

### AC1 — each payment
- **Given** recorded payments
- **When** the Clerk lists them
- **Then** each is printed with its date, Invoice number and amount, in the order recorded

## Decisions
- **D1 — In the order recorded.** Chosen over by Invoice because the Clerk compares the list with the bank's file.

## Implementation

**Components used:** none

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_list_payments.py` | `billing/commands/list_payments.py` |
