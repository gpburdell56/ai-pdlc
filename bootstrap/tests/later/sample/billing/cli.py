"""The command line. Every module in billing/commands is one command."""
import argparse
import importlib
import pkgutil
import sys

from billing import commands
from billing.errors import BillingError
from billing.store import Store


def parser():
    top = argparse.ArgumentParser(prog="billing")
    top.add_argument("--data", default="data", help="the folder with the JSON files")
    subs = top.add_subparsers(dest="command", required=True)
    for found in sorted(pkgutil.iter_modules(commands.__path__), key=lambda m: m.name):
        module = importlib.import_module(f"billing.commands.{found.name}")
        sub = subs.add_parser(found.name.replace("_", "-"), help=module.__doc__)
        module.arguments(sub)
        sub.set_defaults(run=module.run)
    return top


def main(argv=None):
    args = parser().parse_args(argv)
    store = Store(args.data)
    try:
        args.run(store, args)
    except BillingError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    store.save()
    return 0
