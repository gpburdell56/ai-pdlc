from datetime import date


def add(archive, month, slug):
    """File a Slug under a month such as "2026-05"; False if it is filed there already."""
    year, number = (int(part) for part in month.split("-"))
    date(year, number, 1)  # raises ValueError for a month that doesn't exist
    if (month, slug) in archive:
        return False
    archive.append((month, slug))
    return True
