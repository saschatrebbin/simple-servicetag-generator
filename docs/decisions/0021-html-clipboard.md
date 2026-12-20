# Share clipboard behaviour across V2 generator pages

- **Status:** Valid
- **Status date:** 2026-12-20
- **Decision date:** 2026-12-20
- **Decided by:** Sascha Trebbin
- **Related issue:** [#15 – clipboard controls](https://github.com/saschatrebbin/simple-servicetag-generator/issues/15#issuecomment-7894238435)

## Context and question

Password batches lacked copy controls. Identifier and Nano ID pages could
copy results, but only a single Nano ID gave visual confirmation. Users
needed a reliable indication of success or failure for each action.

## Options considered

- **One shared implementation (chosen).** A password-only change would leave
  inconsistent error handling. A full redesign exceeds the scope of [#11](https://github.com/saschatrebbin/simple-servicetag-generator/issues/11).
- **Line-separated batches (chosen).** Spaces and commas can be part of a
  result. Configurable separators would add another control to a simple view.
- **Button text and a live status (chosen).** Colour alone misses users who
  cannot distinguish it. Dialogs interrupt copying and a distant notification
  is harder to associate with one button in a large batch.
- **Manual fallback (chosen).** Silent failures are misleading. Avoid obsolete
  copy techniques and keep the original text selectable.

## Decision

Offer Copy for each password and Nano ID. For identifiers offer the long
form, short form and both as `long-form (short-form)`. Show Copy all for
two or more results. Join rows in display order with one LF between them
and no final LF. Copy both forms per identifier row.

Read escaped text nodes using `textContent` only after a user action.
After a successful write, show Copied! for two seconds on that button
and announce success. For unavailable or denied clipboard access and
other write failures, show a nearby manual-copy hint. Without JavaScript
hide controls and keep all results visible.

## Rationale

One write path keeps the exact text, error handling and feedback consistent
across aliases and generators. Explicit activation leaves control of the
clipboard with the user.

## Consequences

A single identifier no longer has a redundant Copy all button. Values remain
visible in plain text. Never repeat passwords in feedback, log them or persist
them in browser storage. Do not clear the clipboard automatically because
that could erase data copied later. Real browser permission behaviour needs
[manual acceptance](../runbooks/candidate-acceptance.md#check-browser-copy-controls).

## Relationship to previous decisions

[HTML escaping](0003-html-templates-and-escaping.md) still applies.
[Password batches](0018-password-batches.md) and [English HTML](0020-html-language.md)
define the results and interface language. The API response contracts remain valid.

## Additional references

- [Phase 3 plan](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7894548015)
