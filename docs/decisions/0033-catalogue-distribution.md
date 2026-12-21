# Distribute complete spelling mappings through the API

- **Status:** Valid
- **Status date:** 2026-12-21
- **Decision date:** 2026-12-21
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#53](https://github.com/saschatrebbin/simple-servicetag-generator/issues/53#issuecomment-7910639691)

## Context and question

Publishing a complete mapping for direct retrieval requires a separate decision from packaging data or generating individual results.

## Options considered

- **Chosen.** Expose all three lists and carry their provenance into the catalogue.
- **Rejected.** Withholding the German mappings would leave clients maintaining their own versions. Inserting notice lines in CSV and text would change the agreed file structure.

## Decision

The maintainer explicitly accepts the remaining uncertainty for complete API delivery in all five formats. Credit the historical project list and retain the [German source and modification notices](../wordlists.md#german-data), including the project ASCII transformation. Exclude standard text and graphics. No DIN endorsement or permission is claimed.

## Rationale

Structured detail data and HTML can carry credits directly. [CC BY-SA 4.0 section 3(a)(2)](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en) allows context-appropriate attribution, including links where reasonable. For line-oriented HTTP responses use a Link header to the documentation and a licence link for German detail data.

## Consequences

Headers can be lost when saving a file. The help and detail pages instruct recipients to keep and redistribute the notices separately. A link does not establish third-party rights. Reassess the affected distribution if a concrete objection arises.

## Relationship to previous decisions

Extends the scope of [0029](0029-public-spelling-data.md) for [#54](https://github.com/saschatrebbin/simple-servicetag-generator/issues/54). The earlier decision remains the record for repository and image distribution.

## Additional references

[Catalogue contract](../wordlists.md#catalogue-api) · [Implementation plan](https://github.com/saschatrebbin/simple-servicetag-generator/issues/53#issuecomment-7913225673)
