"""record a payment"""
from billing import payments


def arguments(parser):
    parser.add_argument("invoice")
    parser.add_argument("amount")


def run(store, args):
    payments.record(store, args.invoice, args.amount)
