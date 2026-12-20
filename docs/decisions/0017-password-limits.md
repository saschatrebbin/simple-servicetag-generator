# Limit the work per V2 password

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#43](https://github.com/saschatrebbin/simple-servicetag-generator/issues/43#issuecomment-7870791264)

## Context and question

Previously the password generator checked only minimum values. Requested word and digit counts determined the cost of each result.

## Options considered

The maintainer chose the existing Identifier ranges. No other concrete maximum was proposed.

## Decision

Validate words from 1 to 20 and numbers from 0 to 20 before generation. Default to two words and three digits. Return HTTP 400 for invalid integers or sizes.

## Rationale

The two word generators share their selection logic. Matching limits bound the work and make client validation consistent.

## Consequences

Some previously accepted requests fail. Zero digits suppress the numeric block. Batch limits apply separately.

## Relationship to previous decisions

This extends the approach to bounded work in [0009](0009-nanoid-limits.md) ([#21](https://github.com/saschatrebbin/simple-servicetag-generator/issues/21)) to the password generator.

## Additional references

[Phase 2 contract and scope](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7870795355)
