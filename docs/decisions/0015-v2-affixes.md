# Apply literal affixes to V2 generator results

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#30](https://github.com/saschatrebbin/simple-servicetag-generator/issues/30#issuecomment-7870790867)

## Context and question

Each generator previously supported a different subset of prefix, suffix and separator.

## Options considered

For Nano ID, inter-character separators and configurable grouping were considered. The maintainer kept the random portion ungrouped.

## Decision

Apply optional prefix and suffix directly to every result including both identifier forms. Word generators use a hyphen unless separator is supplied. Allow an empty separator. Keep initials together and omit the final separator when numbers is zero.

## Rationale

Clients decide whether an affix includes punctuation. Existing prefixes ending in a separator remain unchanged.

## Consequences

Password accepts both affixes and Identifier gains suffix. Empty separators now join parts directly. Nano ID has no separator function.

## Relationship to previous decisions

Preserves the [Nano ID affix limits](0009-nanoid-limits.md) ([#21](https://github.com/saschatrebbin/simple-servicetag-generator/issues/21)). See [character validation](0016-v2-input-characters.md) ([#31](https://github.com/saschatrebbin/simple-servicetag-generator/issues/31)).

## Additional references

[Phase 2 contract and scope](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7870795355)
