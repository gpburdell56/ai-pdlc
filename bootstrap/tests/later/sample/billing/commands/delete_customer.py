"""delete a customer"""
from billing import customers


def arguments(parser):
    parser.add_argument("customer", type=int)


def run(store, args):
    customers.delete(store, args.customer)
