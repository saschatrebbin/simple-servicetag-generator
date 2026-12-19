# Share validation, rendering and error handling across generators

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#42](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7870795355)

## Context and question

Three generators needed the same request and response rules. Maintaining independent handlers had allowed format and validation behaviour to diverge.

## Options considered

Keeping everything in one file would mix three shared concerns with generator logic. A full package hierarchy for generators and API modules was considered excessive. The maintainer chose three focused modules.

## Decision

Keep routing and generation in the application. Put effective parameter validation in validation.py, successful representations in formats.py and error responses in errors.py. Keep Bottle and the standard library.

## Rationale

The same values can feed all renderers. Each shared responsibility can be tested independently.

## Consequences

The Dockerfile and image-input checks must include each module. Test loaders must resolve sibling imports with both installed and vendored Bottle.

## Relationship to previous decisions

Preserves the [container release policy](0005-container-candidates-and-promotion.md) ([#36](https://github.com/saschatrebbin/simple-servicetag-generator/issues/36)) and implements [the common response model](0013-v2-responses.md) ([#24](https://github.com/saschatrebbin/simple-servicetag-generator/issues/24)).

## Additional references

[Phase 2 contract and scope](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7870795355)
