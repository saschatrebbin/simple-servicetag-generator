# Select word lists on V2 Password and Identifier

- **Status:** Valid
- **Status date:** 2026-12-21
- **Decision date:** 2026-12-21
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#17](https://github.com/saschatrebbin/simple-servicetag-generator/issues/17#issuecomment-7904334974)

## Context and question

Existing callers rely on the international spelling and on unchanged V1 responses. How should callers request another list?

## Options considered

- **Chosen.** Use a canonical list ID and preserve the existing default.
- **Rejected.** Language aliases such as de cannot distinguish editions or derived variants.

## Decision

On both V2 route prefixes, trim and lowercase the wordlist parameter. Only omission selects the default international list automatically. Empty, unknown and malformed UTF-8 values produce HTTP 400 with invalid_parameter for wordlist. V1 and Nano ID ignore it.

## Rationale

A caller can detect a typo and verify the actual list used for each batch.

## Consequences

JSON and XML always expose wordlist and wordlist_size. Clients with strict schemas must allow both. HTML displays the ID separately from results. Text and CSV retain their layouts.

## Relationship to previous decisions

Extends [0013](0013-v2-responses.md) under [0012](0012-api-version-policy.md) and follows [0014](0014-v2-errors.md). The [spelling correction](https://github.com/saschatrebbin/simple-servicetag-generator/issues/17#issuecomment-7904349049) preserves Juliett and Xray.

## Additional references

[Word list reference](../wordlists.md) · [Phase 5A plan](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7905518723)
