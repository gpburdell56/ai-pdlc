# Component: Title shortener

Summary: Turns a Title into words joined by a separator, at most 50 characters long. It is shared so that a post's Slug and File Name have the same words.

## Guarantees

### G1 — words and separators
- **Given** a Title and a separator
- **When** a capability passes them to the Title shortener
- **Then** the result is the Title's runs of the letters a to z and digits, in order, joined by the separator

### G2 — at most 50 characters
- **Given** a Title whose result would be longer than 50 characters
- **When** a capability passes it to the Title shortener
- **Then** the result has only the first words that fit in 50 characters, separators included, or the first 50 characters of a first word that is longer

## Decisions
- **D1 — A first word that is too long is cut.** Chosen over an empty result, because a post needs a name.
- **D2 — One limit for Slugs and File Names.** Chosen over a limit for each, so that both have the same words and an Editor who sees a post's URL finds its file.

## Used by
- `specs/001-slugs/spec.md`
- `specs/002-file-names/spec.md`
