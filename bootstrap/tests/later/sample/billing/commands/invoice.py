"""create and email the invoices for a month"""
from billing import invoices


def arguments(parser):
    parser.add_argument("month", help="such as 2026-06")


def run(store, args):
    for invoice in invoices.create_all(store, args.month):
        print(f"{invoice['number']}: {invoice['total']}")
