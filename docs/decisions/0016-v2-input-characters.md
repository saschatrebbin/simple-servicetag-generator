# Restrict V2 affixes and separators to explicit character sets

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#31](https://github.com/saschatrebbin/simple-servicetag-generator/issues/31#issuecomment-7870791065)

## Context and question

The generators accepted different character sets. Control characters could turn a single text result into multiple lines. A future German spelling alphabet also prompted a review of support for German letters.

## Options considered

A smaller selection of punctuation would make supported characters harder to predict. Printable ASCII alone excludes common German names. General Unicode support would require more rules for invisible characters. The maintainer chose printable ASCII plus eight German letters.

## Decision

Decode UTF-8 before counting. Accept U+0020 through U+007E and Ä Ö Ü ä ö ü ß ẞ in prefixes and suffixes. Preserve spaces. A separator can be empty, one ASCII space or one ASCII punctuation character. Reject invalid values with HTTP 400 before generation in every format.

## Rationale

An explicit set of 103 characters keeps line-oriented responses predictable while allowing German names and punctuation. Each output format still requires its own encoding.

## Consequences

Some previously accepted Nano ID and Identifier values now fail, including tabs, line breaks and letters outside the list. Clients must URL-encode special characters. Internal word lists are independent of these input rules.

## Relationship to previous decisions

The 64-character Nano ID limits in [0009](0009-nanoid-limits.md) ([#21](https://github.com/saschatrebbin/simple-servicetag-generator/issues/21)) remain. The same character policy now applies to all V2 generators.

## Additional references

[Spelling alphabets, #17](https://github.com/saschatrebbin/simple-servicetag-generator/issues/17) and [validation tests](../../tests/test_validation.py).
