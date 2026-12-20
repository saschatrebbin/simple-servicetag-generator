# Scope structured errors to V2 generators

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#24](https://github.com/saschatrebbin/simple-servicetag-generator/issues/24#issuecomment-7870790645)

## Context and question

Bottle supplied HTML errors even to clients expecting JSON. Invalid password numbers could trigger an internal error.

## Options considered

Always returning JSON would disregard the requested representation. Mirroring every format could make CSV errors look like generated records. The maintainer chose a mixed policy.

## Decision

Use English messages with stable codes, HTTP status and an optional parameter. Match JSON, XML, HTML or text. Return text for CSV errors and JSON for unsupported suffixes. Distinguish invalid inputs (400), unknown generators (404), internal failures (500) and exhausted generation (503).

## Rationale

Clients can use status and code to handle errors. Internal failures must not disclose exception details.

## Consequences

Clients must check HTTP status before parsing results. The error boundary only covers generator routes in V2.

## Relationship to previous decisions

Retains V1 behaviour under [0012](0012-api-version-policy.md) ([#14](https://github.com/saschatrebbin/simple-servicetag-generator/issues/14)) and the [help contract](0008-html-api-usage-help.md) ([#23](https://github.com/saschatrebbin/simple-servicetag-generator/issues/23)).

## Additional references

[Phase 2 contract and scope](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7870795355)
