import re


def slugify(title):
    """The Slug of a Title: its lowercase words joined by underscores (001 AC1, AC2)."""
    return "_".join(re.findall(r"[a-z0-9]+", title.lower()))
