# Provide JSON usage help from a shared file

- **Status:** Valid
- **Status date:** 2026-11-30
- **Decision date:** 2026-11-30
- **Decided by:** Sascha Trebbin
- **Related issue:** [#23 — API usage help](https://github.com/saschatrebbin/simple-servicetag-generator/issues/23)

## Context and question

The maintainer wants API usage information to be discoverable by LLM-enabled clients and usable by programs without an LLM. The service needs a concise overview and detailed help without requiring the same help text to be maintained for each route alias.

## Options considered

### Concise overview with individual detailed help

- **Description:** A service-wide overview lists each function once, including alternative routes, and links to detailed help for that function.
- **Outcome:** Chosen.
- **Reasons:** The overview is intended for discovery, while details belong with the individual function.

### Only individual help, or a complete central help listing

- **Description:** Provide individual help without a central overview, or put every detail in the central overview.
- **Outcome:** Not chosen.
- **Reasons:** The maintainer wants both discovery and individual help; the detailed central listing was considered more information than desired in the overview.

### Individual help below each base route

- **Description:** Place detailed help at `<base-route>/help` for the preferred route and each existing alias.
- **Outcome:** Chosen.
- **Reasons:** The maintainer found this relationship between a route and its help more intuitive.

### All detailed help under a central help prefix

- **Description:** Put detailed entries under a shared path such as `/api/help/v2/nanoid`.
- **Outcome:** Not chosen.
- **Reasons:** The maintainer preferred help directly below each described route.

### Separate JSON file or Python data structure

- **Description:** Maintain help information in one separate JSON file or in a shared Python data structure.
- **Outcome:** A separate JSON file was chosen.
- **Reasons:** The maintainer expressed a preference for a separate file; no additional rationale was recorded.

### Named JSON objects or lists

- **Description:** Index endpoint and parameter information by name, or represent them as lists with name fields.
- **Outcome:** Named objects were chosen.
- **Reasons:** The maintainer selected the named-object example; no additional rationale was recorded.

## Decision

Use `/help` for a short version-independent JSON overview and `<base-route>/help` for detailed JSON help at every supported generator and health base route, including existing aliases. The overview lists each function once with its preferred path and aliases. English help information is manually maintained in one separate `app/api-help.json` file and included in the container image.

If the file is missing, unreadable, malformed, or structurally invalid, help requests return an explicit JSON error while generators and `/health` remain operational. The current implementation uses HTTP 500 for this failure and 404 for unknown help paths. Normal and simulated-failure behaviour are covered by the Python test suite before image builds. The maintainer checks the candidate image in staging.

An HTML presentation is an open future option; it is not part of this decision's implementation. General generator output-format conventions remain in [issue #24](https://github.com/saschatrebbin/simple-servicetag-generator/issues/24).

## Rationale

Short discovery and individual details support both an LLM client and an ordinary program. Deriving both views from one maintained help file avoids maintaining a separate description for each route or response.

## Consequences

- The help file is a runtime resource and a container image input; a change to it requires a matching candidate for release.
- Help information intentionally repeats facts implemented in generator code so clients can discover them. The implementation remains authoritative for actual behaviour, and the maintainer updates the help manually; no automatic comparison of those facts against generator logic is required.
- Python tests verify availability, route coverage, and failure isolation. The maintainer checks that the file and endpoints work in the staged container.
- Future HTML help, if adopted, should follow the existing [HTML template decision](0003-html-templates-and-escaping.md).

## Relationship to previous decisions

The [versioned route convention](0006-versioned-routes-without-api-prefix.md) defines preferred routes and compatibility aliases. No earlier decision record is superseded.

## Additional references

- [Architecture overview](../architecture.md)
- [README: API routes and usage help](../../README.md#api-routes-and-usage-help)
