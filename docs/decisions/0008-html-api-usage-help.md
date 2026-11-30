# Provide a responsive HTML presentation of API usage help

- **Status:** Valid
- **Status date:** 2026-11-30
- **Decision date:** 2026-11-30
- **Decided by:** Sascha Trebbin
- **Related issue:** [#23 — API usage help](https://github.com/saschatrebbin/simple-servicetag-generator/issues/23)

## Context and question

The JSON usage help and its shared, manually maintained data file were tested in staging. The maintainer also wants a readable view for people using a browser, without turning the generator service into a separate interactive application or introducing a large CSS framework.

## Options considered

### JSON help only

- **Description:** Keep the overview and detailed help available only as JSON.
- **Outcome:** Not chosen for the complete help interface.
- **Reasons:** The maintainer also wants a more readable browser presentation.

### Add simple HTML help pages

- **Description:** Render the existing help information as responsive HTML using the project's Bottle templates.
- **Outcome:** Chosen.
- **Reasons:** It presents the same content in a form that is easier to read in a browser and fits the style and scope of the existing HTML outputs.

## Decision

Provide `/help.html` for the overview and `<base-route>/help.html` for detailed help, including the existing aliases. Keep the unsuffixed help routes as JSON. Both presentations use the same English information from `app/api-help.json`; they do not require a separate collection of help text.

Use the existing Bottle template mechanism, shared page components and normal escaping for dynamic text. The pages should adapt to smaller screens and require neither a large CSS framework nor additional interactive features. Ordinary links between the overview and detailed help support navigation.

The existing JSON error responses for unavailable help data and unknown help paths remain applicable, including to `.html` requests. Generators and `/health` continue operating if help data is unavailable.

## Rationale

The service already provides simple HTML presentations of generator outputs. A similarly lightweight help presentation makes the API information easier for people to read while preserving the structured JSON interface and its single maintained data source.

## Consequences

- New template files are runtime resources and are included through the existing templates directory in the container image and release input comparison.
- The same alias routes offer both JSON and HTML help. The HTML pages display parameters, output formats, examples and notes where available.
- Template rendering, escaping, aliases and existing JSON/error behaviour are checked by the Python suite. Browser appearance can also be assessed in the maintainer's staging environment.

## Relationship to previous decisions

This decision adds the HTML presentation that was left open in the [JSON usage help decision](0007-json-api-usage-help.md). That decision remains valid. The [HTML template and escaping decision](0003-html-templates-and-escaping.md) also remains applicable.

## Additional references

- [Architecture overview](../architecture.md)
- [README: API routes and usage help](../../README.md#api-routes-and-usage-help)
