"""add a plan"""
from billing import plans


def arguments(parser):
    parser.add_argument("name")
    parser.add_argument("price")


def run(store, args):
    plan = plans.add(store, args.name, args.price)
    print(f"plan {plan['name']}: {plan['price']} a month")
