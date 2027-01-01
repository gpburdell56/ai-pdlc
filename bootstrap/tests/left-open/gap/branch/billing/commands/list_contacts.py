"""list the contacts"""


def arguments(parser):
    pass


def run(store, args):
    for contact in store.contacts:
        print(f"{contact['name']} <{contact['email']}>")
