# Use English for the service's HTML pages

- **Status:** Valid
- **Status date:** 2026-12-20
- **Decision date:** 2026-12-20
- **Decided by:** Sascha Trebbin
- **Related issue:** [#16 – HTML language](https://github.com/saschatrebbin/simple-servicetag-generator/issues/16#issuecomment-7894238197)

## Context and question

Password, help and error pages used English. Identifier and Nano ID pages
used German. Which convention should also apply to new clipboard controls?

## Options considered

- **Fixed English (chosen).** Matches the API vocabulary, help and errors.
- **Fixed German (declined).** Would require translating existing help and errors.
- **Automatic language detection or a language parameter (declined).** Both
  require multiple maintained translations. The latter also expands the API.
- **Central text catalogue or translation framework (declined).** Moving every
  string out of six page templates adds maintenance work for a single language.

## Decision

Set `lang="en"` in the shared header. Write titles, headings, counts, metadata,
controls, hints, feedback and accessible names in English. Use singular and
plural according to the result count. Keep page text with its template and
shared messages with the common component.

## Rationale

Users can move between help, results and errors with consistent terminology.
The service can maintain one set of labels without language negotiation.

## Consequences

German interface labels change. User data, including German characters in
affixes, stays intact. The choice of a future spelling alphabet is independent.
The service offers no language selector.

## Relationship to previous decisions

This extends [HTML templates and escaping](0003-html-templates-and-escaping.md)
and [HTML help](0008-html-api-usage-help.md). Both remain valid.

## Additional references

- [Clipboard behaviour](0021-html-clipboard.md)
- [Phase 3 plan](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7894548015)
