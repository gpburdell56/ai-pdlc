"""What was invoiced and what came in, by month."""
from collections import defaultdict
from decimal import Decimal

from billing import payments


def by_month(store):
    """[(month, invoiced, still owed)], oldest month first."""
    invoiced, owed = defaultdict(Decimal), defaultdict(Decimal)
    for invoice in store.invoices:
        if invoice.get("void"):
            continue
        invoiced[invoice["month"]] += Decimal(invoice["total"])
        owed[invoice["month"]] += payments.owed(store, invoice)
    return [(month, invoiced[month], owed[month]) for month in sorted(invoiced)]
