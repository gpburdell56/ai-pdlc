"""add a contact"""
from billing import contacts


def arguments(parser):
    parser.add_argument("name")
    parser.add_argument("email")


def run(store, args):
    print(f"contact {contacts.add(store, args.name, args.email)['name']}")
