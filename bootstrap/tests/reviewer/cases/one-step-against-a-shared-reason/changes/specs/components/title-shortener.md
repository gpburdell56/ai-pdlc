# Component: Title shortener

Summary: Turns a Title into words joined by a separator, with a limit on the length that each capability sets. It is shared so that a Slug and a File Name split and shorten a Title in the same way.

## Guarantees

### G1 — words and separators
- **Given** a Title and a separator
- **When** a capability passes them to the Title shortener
- **Then** the result is the Title's runs of the letters a to z and digits, in order, joined by the separator

### G2 — at most the limit
- **Given** a Title whose result would be longer than the limit the capability gives
- **When** a capability passes it to the Title shortener
- **Then** the result has only the first words that fit in the limit, separators included, or the first characters of a first word that is longer, up to the limit

## Decisions
- **D1 — A first word that is too long is cut.** Chosen over an empty result, because a post needs a name.
- **D2 — Each capability sets its own limit.** Chosen over one limit for both, because a Slug is part of a URL and should be shorter than a File Name has to be.

## Used by
- `specs/001-slugs/spec.md`
- `specs/002-file-names/spec.md`
