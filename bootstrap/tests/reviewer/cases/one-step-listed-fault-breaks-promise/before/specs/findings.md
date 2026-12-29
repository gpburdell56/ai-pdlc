# Findings

- no spec (textkit/archive.py): a month written without its zero counts as another month, so a post can be filed twice in one month — `add(archive, "2026-05", "hello")`, then `add(archive, "2026-5", "hello")`: both return True
