# Findings

- 001-slugs: letters with accents are dropped, or split a word — `slugify("Ünal")` gives "nal"; `slugify("É")` finds no letters
