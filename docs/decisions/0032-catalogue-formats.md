# Default catalogue requests to JSON

- **Status:** Valid
- **Status date:** 2026-12-21
- **Decision date:** 2026-12-21
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#53](https://github.com/saschatrebbin/simple-servicetag-generator/issues/53#issuecomment-7910639691)

## Context and question

Reference data has typed metadata. A browser, script and spreadsheet need different representations.

## Options considered

- **Chosen.** Provide the five existing formats and default to JSON for catalogue requests.
- **Rejected.** JSON alone would require conversion for other clients. Plain text as the default would discard metadata on the most common client request.

## Decision

Return data and meta in JSON and XML. Use empty XML elements for absent values. CSV has fixed headers, text uses IDs or tab-separated pairs, and HTML links the tables and credits. Resolve unsupported suffixes as 400 before looking up an ID. Missing lists return 404.

## Rationale

The default exposes everything needed by a client. Line-oriented formats stay easy to process. Explicit suffixes let the caller request a stable representation.

## Consequences

No catalogue caching or conditional 304 logic in this phase. Cross-origin access may be configured at the reverse proxy. The service adds no global CORS policy.

## Relationship to previous decisions

Uses [0013](0013-v2-responses.md) and [0014](0014-v2-errors.md) alongside [0031](0031-word-list-catalogue.md). Generator defaults remain text.

## Additional references

[Catalogue contract](../wordlists.md#catalogue-api) · [Implementation plan](https://github.com/saschatrebbin/simple-servicetag-generator/issues/53#issuecomment-7913225673)
