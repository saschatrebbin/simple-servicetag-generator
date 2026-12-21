# Store and validate explicit word and symbol pairs

- **Status:** Valid
- **Status date:** 2026-12-21
- **Decision date:** 2026-12-21
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#17](https://github.com/saschatrebbin/simple-servicetag-generator/issues/17#issuecomment-7904334974)

## Context and question

Capitalization can alter multi-part words. Several words can share an initial. How can the two identifier forms stay paired?

## Options considered

- **Chosen.** Keep one reviewed UTF-8 JSON resource per source list and immutable entries in memory.
- **Rejected.** Deriving short forms from initials loses information. Maintaining duplicate datasets risks inconsistent versions.

## Decision

Store id, name, source, version and entries with symbol and word. Resolve approved files relative to the module once on startup. Reject missing or malformed resources, empty lists, duplicate IDs, duplicate words or symbols, invalid text and symbols of other than one character. Preserve internal spaces. Derive V1 spelling from the international resource.

## Rationale

One draw supplies the exact word and symbol. A fixed registry avoids request-time file access and makes every deployment reproducible.

## Consequences

Invalid resources prevent startup. The entire directory and module are image inputs. Tests verify prefix-free words for unambiguous concatenation. Batch uniqueness still uses rendered passwords or short identifiers.

## Relationship to previous decisions

Extends [0019](0019-v2-modules.md). [0018](0018-password-batches.md) continues to govern password batches.

## Additional references

[Word list reference](../wordlists.md) · [Phase 5A plan](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7905518723)
