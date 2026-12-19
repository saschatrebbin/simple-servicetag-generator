# Remove the Nano ID collision estimate

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#22](https://github.com/saschatrebbin/simple-servicetag-generator/issues/22#issuecomment-7866482759)

## Context and question

Callers wanted to know whether a new ID might match an existing ID. The service has no record of IDs already used elsewhere. The previous estimate described independent draws within one request before duplicate removal.

## Options considered

Improving precision, clarifying the label or making the estimate optional would leave the original question unanswered. The maintainer chose removal across all formats.

## Decision

Remove the computation, text preamble, JSON field and XML element named `collision_probability`, CSV footer and HTML display. Keep the remaining data and duplicate checks.

## Rationale

With a single draw the old display reported zero even when earlier IDs existed. With multiple draws, the service already discards duplicates within the response.

## Consequences

Clients must accept the absent fields and read text from the first line. Consumers remain responsible for uniqueness across requests.

## Relationship to previous decisions

[0009](0009-nanoid-limits.md) ([#21](https://github.com/saschatrebbin/simple-servicetag-generator/issues/21)) governs retries. [0010](0010-nanoid-csv.md) ([#32](https://github.com/saschatrebbin/simple-servicetag-generator/issues/32)) defines the CSV records.

## Additional references

[Collision models and limitations](../cryptography.md)
