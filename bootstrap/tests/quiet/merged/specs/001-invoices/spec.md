# Capability 001: Invoices

Summary: The Clerk creates and emails each Customer's Invoice for a month, and takes back one that was wrong.

## User journey
1. **Clerk** runs `invoice` with a month, and each Customer gets an Invoice → AC1, AC2
2. **Clerk** runs `void-invoice` on one that was wrong → AC3

**Alternatives and failures**
- the Invoice has a payment: it can't be voided → AC4

## Requirements & acceptance criteria

### AC1 — charge the plan
- **Given** a Customer on a plan
- **When** the Clerk runs `invoice` for the month
- **Then** the Invoice charges the plan's price and is emailed

### AC2 — once a month
- **Given** a month that has its Invoice
- **When** the Clerk runs `invoice` for it again
- **Then** no second Invoice is made

### AC3 — take one back
- **Given** an Invoice that should not have been sent, with no payment
- **When** the Clerk voids it
- **Then** the Invoice stays, marked void, and the Customer owes nothing for it: it can't be paid and the month can get a new one

### AC4 — paid ones stay
- **Given** an Invoice with a payment
- **When** the Clerk voids it
- **Then** it is refused with an error

## Decisions
- **D1 — One Invoice a month.** Chosen over one per plan because Customers pay once a month.
- **D2 — A void Invoice is kept.** Chosen over removing it because the auditor asks for every number that was used.

## Implementation

**Components used:** none

| AC | Test location | Code |
| --- | --- | --- |
| AC1 | `tests/test_invoices.py` | `billing/invoices.py` |
| AC2 | `tests/test_invoices.py` | `billing/invoices.py` |
| AC3 | `tests/test_invoices.py` | `billing/invoices.py` |
| AC4 | `tests/test_invoices.py` | `billing/invoices.py` |
