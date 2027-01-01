"""The people outside the company who get a copy of the bills."""


def add(store, name, email):
    for contact in store.contacts:
        if contact["email"] == email:
            contact["name"] = name
            return contact
    contact = {"name": name, "email": email}
    store.contacts.append(contact)
    return contact
