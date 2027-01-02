import re

LIMIT = 50


def slugify(title):
    """The Slug of a Title (001 AC1, AC2)."""
    return shorten(title.lower(), "-")


def file_name(title):
    """The File Name of a Title (002 AC1, AC2)."""
    return shorten(title.lower(), "_")


def shorten(title, separator):
    """The Title shortener: the first words that fit in the limit (G1, G2)."""
    words = re.findall(r"[a-z0-9]+", title)
    result = words[0][:LIMIT] if words else ""
    for word in words[1:]:
        if len(result + separator + word) > LIMIT:
            break
        result += separator + word
    return result
