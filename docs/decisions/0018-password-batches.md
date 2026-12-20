# Generate distinct V2 passwords in a bounded batch

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#45](https://github.com/saschatrebbin/simple-servicetag-generator/issues/45)

## Context and question

Password was the only V2 generator without a count parameter.

## Options considered

Keeping single-password requests only was considered. The maintainer chose batch support in phase 2 so that every V2 generator can use the same result model.

## Decision

Accept count from 1 to 1,000 with a default of 1. Check feasibility before drawing. Restrict retries, discard duplicates and return no partial results. A request exceeding the result space returns 400. Exhaustion returns 503.

## Rationale

The word list and numeric choices determine the available results. Fixed affixes cannot make an impossible request feasible.

## Consequences

Uniqueness applies within a successful response. The service stores no password history and gives no cross-request guarantee.

## Relationship to previous decisions

Uses [per-password limits](0017-password-limits.md) ([#43](https://github.com/saschatrebbin/simple-servicetag-generator/issues/43)) and the [V2 result model](0013-v2-responses.md) ([#24](https://github.com/saschatrebbin/simple-servicetag-generator/issues/24)).

## Additional references

[Phase 2 contract and scope](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7870795355)
