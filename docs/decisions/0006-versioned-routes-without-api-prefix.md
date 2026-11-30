# Use versioned generator routes without an API prefix

- **Status:** Valid
- **Status date:** 2026-11-30
- **Decision date:** 2026-11-30
- **Decided by:** Sascha Trebbin
- **Related issue:** [#13 — API URL conventions and existing routes](https://github.com/saschatrebbin/simple-servicetag-generator/issues/13)

## Context and question

V1 generator routes use `/v1/...`. The V2 password and identifier are accessible both with and without `/api`, while Nano ID was available only under `/api/v2/nanoid`. A consistent preferred convention is needed without breaking existing consumers.

## Options considered

### Use `/api/v1/...` and `/api/v2/...`

- **Description:** Make the `/api` prefix part of preferred routes for both versions, adding preferred V1 routes and retaining current paths as aliases.
- **Outcome:** Not chosen.
- **Reasons:** The maintainer chose routes without the additional prefix for this API-first service.

### Use `/v1/...` and `/v2/...`

- **Description:** Prefer versioned routes without `/api`, add the missing `/v2/nanoid` route, and keep existing routes as aliases.
- **Outcome:** Chosen.
- **Reasons:** The project is principally a generator API. Its HTML output supports use of the API rather than making this project a separate web application, so the extra prefix is not needed to distinguish the API from an application frontend.

### Use `/v1/...` and `/api/v2/...`

- **Description:** Retain the different V1 and V2 route prefixes and choose `/api/v2/...` for V2.
- **Outcome:** Not chosen.
- **Reasons:** The maintainer chose the consistent versioned convention without `/api`.

## Decision

Use `/v1/...` and `/v2/...` as preferred versioned generator paths. Add `/v2/nanoid` and its format-suffixed variants. Retain existing `/api/v2/...` routes and V1 aliases with their existing behaviour. The unversioned `/health` remains the operational endpoint. No removal or deprecation of existing routes is decided here.

For usage help, the service-wide `/help` is unversioned and individual help is available below each generator or health base route, including aliases. The help design is documented separately in the [usage help decision](0007-json-api-usage-help.md).

## Rationale

The chosen convention fits the service's API-first scope and gives new versioned generator routes a common shape. Existing routes remain available to avoid forcing migrations on current clients.

## Consequences

- Nano ID is available both with and without `/api`; both routes use the same generator and format handling.
- Existing callers can continue using their paths. Help and documentation must identify preferred paths and aliases accurately.
- Output format and suffix conventions are still handled in [issue #24](https://github.com/saschatrebbin/simple-servicetag-generator/issues/24); this decision does not standardize them.

## Relationship to previous decisions

No previous decision record is superseded. The scope of HTML output remains described by the [project scope](../scope.md) and the [HTML template decision](0003-html-templates-and-escaping.md).

## Additional references

- [API usage help, issue #23](https://github.com/saschatrebbin/simple-servicetag-generator/issues/23)
- [Architecture overview](../architecture.md)
