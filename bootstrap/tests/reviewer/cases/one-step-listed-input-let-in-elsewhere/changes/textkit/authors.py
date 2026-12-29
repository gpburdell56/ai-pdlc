def add(authors, name):
    """Add an author; their number is their place in the list, from 1."""
    authors.append(name)
    return len(authors)


def by(authors, number):
    """The name of the author with this number."""
    return authors[number - 1]


def lines(authors):
    """The authors as text, one line each: `<number>: <name>` (002 AC1, AC2)."""
    return "\n".join(f"{number}: {name}" for number, name in enumerate(authors, 1))
