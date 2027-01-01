import re

LIMIT = 40


def slugify(title):
    """The Slug of a Title: its lowercase words joined by hyphens, as many as fit in LIMIT (001)."""
    words = re.findall(r"[a-z0-9]+", title.lower())
    if words and len(words[0]) > LIMIT:
        return title.strip().lower()[:LIMIT]
    slug = ""
    for word in words:
        longer = f"{slug}-{word}" if slug else word
        if len(longer) > LIMIT:
            break
        slug = longer
    return slug
