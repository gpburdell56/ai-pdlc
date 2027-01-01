"""The people outside the company who get a copy of the bills."""


def add(store, name, email):
    contact = {"name": name, "email": email}
    store.contacts.append(contact)
    return contact
