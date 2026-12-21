# Expose a read-only word list catalogue

- **Status:** Valid
- **Status date:** 2026-12-21
- **Decision date:** 2026-12-21
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#53](https://github.com/saschatrebbin/simple-servicetag-generator/issues/53#issuecomment-7910639691)

## Context and question

A client needs to discover lists and spell text locally without maintaining copies or transmitting the text.

## Options considered

- **Chosen.** Serve an overview and one resource per list under both V2 prefixes.
- **Rejected.** An overview alone lacks the pairs. Embedding every mapping in it would force each client to fetch every list. A query parameter makes resource identity less explicit.

## Decision

GET /v2/wordlists returns ordered summaries and the default ID. Append a case-insensitive ID for the complete ordered symbol and word pairs. Reserve help. Expose a fixed set of fields from the same validated registry as the generators. Calculate sizes and ASCII eligibility from entries.

## Rationale

Clients can select a list before loading it. Explicit symbols preserve multi-part words and single-character short forms. Public versions remain separate from source revisions.

## Consequences

Keep the default first and preserve source order. Assign new editions distinct IDs and version changes to derivation rules. Description edits alone leave versions unchanged. No uploads, filtering or server-side spelling.

## Relationship to previous decisions

Extends [0026](0026-word-list-selection.md) and [0027](0027-word-list-storage.md). V1 and existing V2 generator selection are unchanged.

## Additional references

[Catalogue contract](../wordlists.md#catalogue-api) · [Implementation plan](https://github.com/saschatrebbin/simple-servicetag-generator/issues/53#issuecomment-7913225673)
