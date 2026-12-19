# Keep Nano ID CSV to one column of IDs

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#32](https://github.com/saschatrebbin/simple-servicetag-generator/issues/32#issuecomment-7866482439)

## Context and question

Concatenating IDs into lines let a comma in a prefix split one ID into two fields. A generic reader could also interpret the final metadata comment as an ID.

## Options considered

Keeping the comment risks an extra record. An additional column or HTTP header would retain metadata the maintainer no longer needs. Removing it keeps the schema simple.

## Decision

Use Python's CSV writer, UTF-8, commas and LF record endings as in the Identifier. Write the header `id`, then one field per ID, with no metadata.

## Rationale

CSV quoting preserves the original value through parsing, including quotes, commas and spaces. HTML escaping would change the data.

## Consequences

Consumers must parse CSV records and keep the last record. Dropping the final line can now lose an ID.

## Relationship to previous decisions

[0003](0003-html-templates-and-escaping.md) ([#19](https://github.com/saschatrebbin/simple-servicetag-generator/issues/19)) continues to govern HTML. CSV uses its own encoding rules.

## Additional references

[Removal of the collision estimate](0011-nanoid-collision-display.md)
