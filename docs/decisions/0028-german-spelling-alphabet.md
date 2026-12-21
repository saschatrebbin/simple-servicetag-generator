# Version the German spelling alphabet and derive an ASCII variant

- **Status:** Superseded
- **Status date:** 2026-12-21
- **Decision date:** 2026-12-21
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#17](https://github.com/saschatrebbin/simple-servicetag-generator/issues/17#issuecomment-7904334974)

## Context and question

The German list needs single-character symbols and a representation for systems that require ASCII. Distribution rights remain unresolved.

## Options considered

- **Chosen.** Target [DIN 5009:2022-06](https://www.dinmedia.de/de/norm/din-5009/352073096), Annex A, and derive a separate project variant.
- **Rejected.** Replacing ẞ with SS makes the short form variable in length. A second hand-maintained table could drift.

## Decision

Reserve din5009-2022 for 30 entries including Ä, Ö, Ü and ẞ. Preserve multi-part words. Derive din5009-2022-ascii from the A–Z symbols with case-preserving umlaut transliteration. Keep caller affixes unchanged. Future editions receive distinct IDs.

## Rationale

The [DIN announcement](https://www.din.de/de/mitwirken/normenausschuesse/nia/aktuelles/von-aachen-bis-zwickau-867870) identifies the city-based alphabet. Separate IDs make the edition and the project-specific representation explicit.

## Consequences

The [DIN Media software guidance](https://support.dinmedia.de/de/support/solutions/articles/80001166273-kann-ich-eine-norm-in-meiner-software-verwenden-) distinguishes applying a standard from incorporating its content. As of 2026-12-21, permission for public repository distribution, container redistribution and publication of the adaptation has not been established. Withhold both datasets until the basis and any attribution requirements are recorded. The selection decision alone grants no distribution rights.

## Relationship to previous decisions

Applies [0026](0026-word-list-selection.md) and [0027](0027-word-list-storage.md). Affixes continue to follow [0016](0016-v2-input-characters.md).

## Additional references

[Word list reference](../wordlists.md) · [Phase 5A plan](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7905518723)
