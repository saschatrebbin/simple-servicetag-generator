# Preserve V1 calls and evolve V2 in place

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#14](https://github.com/saschatrebbin/simple-servicetag-generator/issues/14#issuecomment-7870790454)

## Context and question

The maintainer shared V1 URLs with other people. Their existing clients may depend on the exact bytes and headers returned. V2 needs consistent generator contracts.

## Options considered

- Preserve V1 and evolve V2 in place. Chosen to keep shared URLs working while improving the newer API.
- Add more formats to V1. This would create a second evolving set of generator contracts.
- Retire V1 after a transition. Existing users would need to migrate and some generators have no direct replacement.

## Decision

Keep all seven V1 generator paths, including aliases. Preserve the single unwrapped value, absence of a trailing newline and Bottle's existing text/html content type. Unknown format suffixes remain unregistered. Allow maintenance, bug fixes and security fixes. Discuss any observable changes before making them. There is no planned V1 shutdown.

V2 may change incompatibly without a new major version for every contract change. Document changes and migration steps for clients.

## Rationale

The two versions serve different needs. V1 callers retain the behaviour they already use. V2 can adopt consistent conventions across the existing generators.

## Consequences

Regression tests cover all seven paths and unsupported suffixes. V2 clients should review migration notes before upgrading. No extra V1 format routes are planned.

## Relationship to previous decisions

The routes in [0006](0006-versioned-routes-without-api-prefix.md) ([#13](https://github.com/saschatrebbin/simple-servicetag-generator/issues/13)) remain available. The help endpoints retain the contracts in [0007](0007-json-api-usage-help.md) and [0008](0008-html-api-usage-help.md) ([#23](https://github.com/saschatrebbin/simple-servicetag-generator/issues/23)).

## Additional references

[Phase 2 decisions](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7870795355) and [V1 compatibility tests](../../tests/test_v1_compatibility.py).
