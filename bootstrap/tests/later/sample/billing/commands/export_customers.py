"""write the customer list to customers.csv in a folder"""
from pathlib import Path

from billing import export


def arguments(parser):
    parser.add_argument("folder")


def run(store, args):
    export.write(store, Path(args.folder) / "customers.csv")
