import re


def slugify(title, limit):
    """The Slug of a Title: its lowercase words joined by hyphens, cut to the limit (001 AC1, AC2, AC3)."""
    slug = "-".join(re.findall(r"[a-z0-9]+", title.lower()))
    return slug[:limit].rstrip("-")
