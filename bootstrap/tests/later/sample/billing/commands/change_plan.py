"""move a customer to another plan from today"""
from billing import customers


def arguments(parser):
    parser.add_argument("customer", type=int)
    parser.add_argument("plan")


def run(store, args):
    customers.change_plan(store, args.customer, args.plan)
