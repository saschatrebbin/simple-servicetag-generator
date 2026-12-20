# Use one V2 generator response model

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#24](https://github.com/saschatrebbin/simple-servicetag-generator/issues/24#issuecomment-7870790645)

## Context and question

Generator-specific JSON keys and inconsistent suffix handling forced clients to branch on the endpoint. The password CSV writer split values containing commas.

## Options considered

The maintainer chose a common list of objects over separate top-level keys, and effective settings over minimal or operational metadata. The existing readable identifier text won over tab-separated fields or omitting the short form.

## Decision

Use data and meta in JSON and response/data/item with a sibling meta in XML. Keep lists for single results. Default to text, accept .txt and .text, and support .json, .xml, .csv and .html. Reject unknown suffixes. Use UTF-8. Text has one result per line including a final LF. CSV has a header, one record per result and no metadata.

## Rationale

All formats can consume one generated result. Clients can iterate data without checking the requested count.

## Consequences

Clients must migrate password, identifiers and ids to data and read settings under meta. Password text now ends in LF. Identifier text retains both forms.

## Relationship to previous decisions

Applies the [V2 version policy](0012-api-version-policy.md) ([#14](https://github.com/saschatrebbin/simple-servicetag-generator/issues/14)). Extends the [Nano ID CSV rule](0010-nanoid-csv.md) ([#32](https://github.com/saschatrebbin/simple-servicetag-generator/issues/32)) and preserves [collision estimate removal](0011-nanoid-collision-display.md) ([#22](https://github.com/saschatrebbin/simple-servicetag-generator/issues/22)).

## Additional references

[Phase 2 contract and scope](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7870795355)
