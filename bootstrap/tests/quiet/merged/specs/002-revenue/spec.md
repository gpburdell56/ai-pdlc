# Capability 002: Revenue

Summary: The Clerk sees what was invoiced and what is still owed, by month.

## User journey
1. **Clerk** runs `revenue` and sees one line per month → AC1

## Requirements & acceptance criteria

### AC1 — by month
- **Given** Invoices and payments
- **When** the Clerk asks for the revenue
- **Then** each month shows the sum invoiced and the sum still owed, without void Invoices

## Decisions
- **D1 — By the Invoice's month.** Chosen over the payment's date because the Clerk compares months of service.

## Implementation

**Components used:** none

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_invoices.py` | `billing/revenue.py` |
