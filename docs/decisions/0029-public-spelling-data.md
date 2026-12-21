# Use publicly documented German spelling pairs

- **Status:** Valid
- **Status date:** 2026-12-21
- **Decision date:** 2026-12-21
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#54](https://github.com/saschatrebbin/simple-servicetag-generator/issues/54)

## Context and question

The project needs the same functional mapping that callers use when spelling German identifiers. The initial plan held the data back pending clarification of redistribution and adaptation rights.

## Options considered

- **Chosen (A).** Independently encode the publicly documented pairs, identify sources and changes, and accept residual uncertainty.
- **Deferred (B).** Seek a legal assessment before proceeding. The maintainer accepts the uncertainty now and has not requested contact with DIN Media.
- **Rejected (C).** A custom city alphabet would change the expected pairings.

## Decision

Use the 30 pairs in the public repository and container and derive the 26-symbol ASCII variant at startup. Keep attribution and transformation notes with the data. Exclude standard text, explanatory material, graphics and table layout. No permission, endorsement or certification by DIN is claimed. Reassess the affected distribution if a concrete objection arises. Public catalogue access remains separate under [#53](https://github.com/saschatrebbin/simple-servicetag-generator/issues/53).

## Rationale

The maintainer considers the functional constraints on the alphabet and the factual character of individual pairs sufficient to proceed. The selection as a whole could raise separate questions under [§ 4 UrhG](https://www.gesetze-im-internet.de/urhg/__4.html) and [§ 87a UrhG](https://www.gesetze-im-internet.de/urhg/__87a.html). This decision records risk acceptance. It assumes no blanket exception for private use, small projects or open source. Wikipedia attribution does not settle third-party rights.

## Consequences

Keep the [versioned source, contributor credit and licence notice](../wordlists.md#german-data) with both representations. Check all mappings and the derived output on updates. Review new editions separately.

## Relationship to previous decisions

Supersedes [0028](0028-german-spelling-alphabet.md) for [#17](https://github.com/saschatrebbin/simple-servicetag-generator/issues/17). Retain its edition-specific IDs, exact multi-part words, single uppercase ẞ, A–Z filtering, umlaut transliteration and unchanged affixes. A new edition still requires a new ID. The previous hold on distribution ends with this decision.
