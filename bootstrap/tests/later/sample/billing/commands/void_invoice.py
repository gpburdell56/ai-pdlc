"""take back an invoice that should not have been sent"""
from billing import invoices


def arguments(parser):
    parser.add_argument("number")


def run(store, args):
    invoices.void(store, args.number)
