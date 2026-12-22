import re


def slugify(title):
    """The Slug of a Title: its lowercase words joined by hyphens (001 AC1, AC2, AC3)."""
    slug = "-".join(re.findall(r"[a-z0-9]+", title.lower()))
    if not slug:
        raise ValueError(f"no letters or digits in the title: {title!r}")
    return slug[:40].rstrip("-")
