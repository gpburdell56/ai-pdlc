# Findings

- no spec (textkit/authors.py): `add` takes any text as a name, also one with a line break or none at all — `add(authors, "Ada\nByron")` returns 1
