def add(authors, name):
    """Add an author; their number is their place in the list, from 1."""
    authors.append(name)
    return len(authors)


def by(authors, number):
    """The name of the author with this number."""
    return authors[number - 1]
