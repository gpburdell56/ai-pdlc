"""add a customer"""
from billing import customers


def arguments(parser):
    parser.add_argument("name")
    parser.add_argument("email")
    parser.add_argument("country", help="two letters, such as DE")
    parser.add_argument("plan")
    parser.add_argument("--phone", default="")


def run(store, args):
    customer = customers.add(store, args.name, args.email, args.country, args.plan, args.phone)
    print(f"customer {customer['id']}: {customer['name']}")
