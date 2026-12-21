# Make the README the starting point for users and contributors

- **Status:** Valid
- **Status date:** 2026-12-20
- **Decision date:** 2026-12-20
- **Decided by:** Sascha Trebbin
- **Related issue:** [#9 – README structure and content](https://github.com/saschatrebbin/simple-servicetag-generator/issues/9#issuecomment-7896048546)

## Context and question

The README had grown with individual changes. It explained API help and
debug settings, but a new user still needed other sources to start the
service. Maintainers already had detailed references for the API, architecture
and release process. How much should the entry point cover?

## Options considered

- **A short list of links (declined).** Readers would have to assemble the
  installation steps and their first request from several documents.
- **A practical introduction with links (chosen).** Users can start a local
  instance, try each generator and learn its limits before following links.
- **A complete manual in the README (declined).** Duplicating parameter
  limits, error contracts and operational procedures invites inconsistent updates.

## Decision

Keep the project name and write the README in English. Lead with the stable
image bound to the local host. Include a small Compose example, a Python
setup and a local build. Use local examples without advertising an operator's
deployment. Describe both API versions, prioritise V2 examples and keep
the XCOM background separate from the introduction.

Use the [API conventions](../api-conventions.md) for precise contracts,
the [migration guide](../api-v2-migration.md) for client changes and
[help data](../../app/api-help.json) for the running service's help.
[Scope](../scope.md) defines intended uses, [architecture](../architecture.md)
explains components and [cryptographic foundations](../cryptography.md)
cover the limits of generation. Keep contribution guidance brief and refer
to [workflows](../workflows.md) for procedures, [runbooks](../runbooks/)
for operational checks and [decision records](./) for rationale.

## Rationale

A short, runnable path serves new users. Linking to the document responsible
for each topic keeps detailed instructions in one place.

## Consequences

When behaviour changes, check the introduction, examples, affected references
and built-in help together. Verify example structure against actual responses
and preserve incoming section links. Keep only the main build and licence
badges. Screenshots and a separate contribution guide would add maintenance
without helping the first request.

## Relationship to previous decisions

This preserves [JSON help](0007-json-api-usage-help.md),
[HTML help](0008-html-api-usage-help.md) and the
[API version policy](0012-api-version-policy.md).

## Additional references

- [README](../../README.md)
- [Phase 4 plan](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7896176366)
