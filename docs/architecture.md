# Architecture overview

This document describes the current implementation of the service and its supporting repository configuration. Update it when those change.

## 1. Purpose and system context

The service provides HTTP endpoints that generate identifiers, tokens, and word-based passwords or passphrases. It is intended primarily for the maintainer's own use. See the [project scope](scope.md) for its purpose and boundaries.

Clients can include a browser, script, or another application. A reverse proxy can be used by a deployment, for example to terminate HTTPS or apply access controls; it is external to this repository. Direct HTTP access to the Bottle service is also possible, depending on the deployment.

```mermaid
flowchart TD
    Client["API client"]
    Proxy["Optional reverse proxy"]
    Service["Python and Bottle service"]
    Random["Operating system randomness"]
    Client -->|"Direct HTTP"| Service
    Client -->|"HTTP or HTTPS"| Proxy
    Proxy -->|"HTTP"| Service
    Service -->|"Python secrets"| Random
```

## 2. Runtime structure

Bottle supplies HTTP routing and request and response objects. The application entry point, `app/simple-servicetag-generator.py`, owns routing and V1 generation. V2 generation lives in `generators.py`. Three sibling modules share V2 validation, formatting and error handling across the generators. They run in the same service. See the [module decision](decisions/0019-v2-modules.md).

```mermaid
flowchart TD
    Router["Bottle routing"]
    Router --> Health["Health endpoint"]
    Router --> Help["JSON and HTML usage help"]
    Router --> Catalog["wordlist_catalog.py"]
    Catalog --> Lists
    Catalog --> Formats
    Router --> V1["V1 generators"]
    Router --> V2["V2 generators"]
    Health --> Runtime["Process runtime state"]
    Help --> HelpData["Manually maintained help file"]
    V1 --> Secrets["Python secrets"]
    V1 --> Lists
    V2 --> Validate["validation.py"]
    Validate --> Lists["wordlists.py"]
    Lists --> Resources["wordlists/*.json"]
    V2 --> Errors["errors.py"]
    Validate --> WordBased["Password and identifier"]
    Validate --> Nano["Nano ID"]
    WordBased --> Formats["formats.py"]
    Nano --> Formats
    Errors --> Templates
    Formats --> Templates["Bottle HTML templates"]
    WordBased --> Common["Word and digit generation"]
    Common --> Lists
    Common --> Secrets
    Nano --> Secrets
```

- **Routing and validation.** The V2 dispatcher resolves the format and generator. `validation.py` decodes query values, applies defaults and checks the supported parameters before generation.
- **Catalogue.** After matching help routes and before dispatching generic V2 generators, the router resolves the requested format (JSON by default). `wordlist_catalog.py` projects approved fields from the loaded registry. `formats.py` renders the result with no new data load or random draws. See [ADR 0031](decisions/0031-word-list-catalogue.md).
- **Word lists.** [The registry](wordlists.md) loads and validates the explicitly bundled UTF-8 JSON files once at import, relative to `wordlists.py`. Missing or invalid input stops startup. V1 derives its lowercase tuple from the international entries. V2 resolves a canonical ID in memory and draws paired words and symbols. Requests cannot supply file paths.
- **Generation:** V1 routes generate service tags, word-based passwords, or short tokens. V2 password and identifier generation share the helper that selects words and digits. Nano ID has its own alphabet and character-generation helpers. Random selection uses Python's `secrets` module and the operating system's randomness source.
- **V2 responses.** `formats.py` renders successful results and effective settings in the selected format. `errors.py` maps generator errors to HTTP statuses and formats their bodies. Unexpected V2 generator failures return a generic message, including in debug mode.
- **HTML.** The V2 renderers pass values to generator and error templates in `app/templates/`. The shared header sets the [page language](decisions/0020-html-language.md). All three generators use `partials/copy_button.tpl` for initially hidden buttons with an action, optional row index and adjacent live status. After binding listeners, `partials/clipboard.tpl` enables the buttons. Each button tracks its own write attempts and reset timer so late completions cannot replace newer feedback. See [clipboard behaviour](decisions/0021-html-clipboard.md). The renderers resolve templates relative to their modules. The Dockerfile copies them into `/code/templates/`.
- **Safe HTML values:** Template files and the shared JavaScript are trusted application code. Dynamic result values are passed as data and rendered in HTML text with SimpleTemplate's normal `{{...}}` escaping; do not disable escaping with `{{!...}}`. For any new output context, apply encoding appropriate to that context instead of inserting data into template source, inline JavaScript, or event handlers. The clipboard reads the displayed values via `textContent`, retaining ordinary leading, trailing, and repeated spaces. This output protection is independent of input validation and does not apply HTML escaping to the other response formats. See the [HTML template decision](decisions/0003-html-templates-and-escaping.md).
- **Health:** `/health` returns JSON containing a health status, timestamp, uptime, and a request count.
- **Usage help:** `/help` projects a short JSON overview from `app/api-help.json`; `<base-route>/help` returns the detailed JSON entry for a preferred route or its alias. The `.html` versions of these paths present the same data in responsive Bottle templates and link the overview with the details. The file is read relative to the application module when help is requested. Its contents are manually maintained against the actual generator behaviour. Missing, unreadable, malformed, or structurally invalid help data produces an HTTP 500 JSON error for help requests, including HTML requests, without preventing the generators or health endpoint from operating. Unknown help paths return a JSON 404. The overview includes each function once with its preferred path and aliases.

### Local diagnostic process

[Local diagnostics](runbooks/local-diagnostics.md) runs only on explicit invocation. `diagnostics.py` parses the arguments and emits a single report. `diagnostic_checks.py` loads dependencies inside each check so a broken registry can be diagnosed without blocking configuration or template checks. The command compiles the HTTP entry point without executing it. Both processes use `generators.py` for V2 batches, `app_resources.py` for debug parsing and help validation, and `wordlists.py` for startup validation. Generated samples are discarded. The command has no route or shared counters. See [ADR 0030](decisions/0030-local-diagnostics.md).

## 3. API groups and request handling

| Route group | Responsibility |
|---|---|
| `/health` | Health information and process-local counters. |
| `/help[.html]` and `<base-route>/help[.html]` | Version-independent overview and detailed usage help; JSON is the default and HTML is optional. |
| `/v1/...` | Existing service tag, word-based password, and short-token generators, including existing aliases. |
| `/v2/password` and `/api/v2/password` | Configurable word-based passwords, singly or in batches. |
| `/v2/identifier` and `/api/v2/identifier` | Long and short identifier forms derived from the same random parts. |
| `/v2/wordlists` and `/api/v2/wordlists` | Read-only overview and complete mappings by ID. |
| `/v2/nanoid` and `/api/v2/nanoid` | Configurable Nano ID generation. |

A V2 generator receives validated parameters and returns a collection of results plus effective settings. The shared response contract covers output formats and errors on both V2 path variants. V1 keeps its exact single-value response format, including its content type and absence of a trailing newline. See the [API conventions](api-conventions.md) and [V2 migration guide](api-v2-migration.md).

Preferred versioned generator paths use `/v1/...` and `/v2/...`. Existing `/api/v2/...` paths and V1 aliases remain available. The service-wide `/help` and operational `/health` are unversioned. The rationale and alternatives are recorded in the [route convention decision](decisions/0006-versioned-routes-without-api-prefix.md); the help design is recorded in the [usage help decision](decisions/0007-json-api-usage-help.md).

## 4. State and storage

The application currently has **no implemented database, persistent result store, or registry of generated IDs**. It does not save generated values for later requests. This statement concerns the application code; browser caches, deployment logs, reverse proxies, and downstream systems may have their own storage behaviour.

There is nevertheless temporary in-memory state:

- `start_time` and `request_count` are held in process memory and used by `/health`; a Bottle `after_request` hook increments the request counter.
- All three V2 generators use request-local sets to detect duplicates, reject requests exceeding the available result space and bound retries. See [V2 parameters and batches](api-conventions.md#v2-parameters-and-batches).

These values are not shared across separate processes or installations and do not survive a process restart. The request-local duplicate checks do not provide global uniqueness across requests.

## 5. Configuration and deployment

| Variable | Value passed when unset | Purpose |
|---|---|---|
| `APP_IP` | `0.0.0.0` | Bind address passed to Bottle. |
| `APP_PORT` | `3000` | Port passed to Bottle. |
| `APP_DEBUG` | `False` | Parsed as a Boolean and passed to Bottle's debug argument. |

For the regular application start, `APP_DEBUG` is case-insensitive and surrounding whitespace is ignored. `true`, `1`, `yes`, and `on` enable debugging. `false`, `0`, `no`, `off`, an empty value, or an unset variable disable it. Other values cause a startup error before the server starts. Bottle's own error responses can expose traceback details in debug mode. The choice and alternatives are recorded in the [APP_DEBUG decision](decisions/0001-parse-app-debug-as-boolean.md).

The checked-in Dockerfile uses `python:3.14-slim`. It copies the application entry point, `diagnostics.py`, `diagnostic_checks.py`, `app_resources.py`, `generators.py`, `validation.py`, `wordlists.py`, `wordlist_catalog.py`, the complete `app/wordlists/` directory, `formats.py`, `errors.py`, `app/api-help.json`, the templates and `app/requirements.txt` into `/code`. It installs the pinned Bottle version and runs the Python application. It declares no application data volume. Actual port publishing, reverse proxies, TLS, and any access restrictions are deployment decisions outside the Dockerfile.

The repository also contains an unmodified copy of [Bottle 0.13.5](https://github.com/bottlepy/bottle/releases/tag/0.13.5) at `app/bottle.py`, with its MIT license in `app/BOTTLE-LICENSE`. This copy is not included in the container image. When the application is started directly from `app/`, Python normally imports the adjacent copy; the test suite prefers an installed Bottle distribution and falls back to the local copy. The vendored file and the pinned package must be updated together. The tests check that their versions match and, when Bottle is installed, that its module is byte-for-byte identical to the vendored file.

### Previous Bottle dependency

Before the update for [issue #20](https://github.com/saschatrebbin/simple-servicetag-generator/issues/20), the repository contained a Bottle `0.13-dev` snapshot while the container used the `bottle<=0.13` requirement. The test fallback needed a compatibility shim for the old snapshot on newer Python versions.

### Previous debug behaviour

Before the correction first committed on 2026-11-27, the default string `false` was passed directly to Bottle. Because it is non-empty, it enabled debug mode; setting `APP_DEBUG=false` had the same effect and HTTP errors could expose traceback details. See [issue #25](https://github.com/saschatrebbin/simple-servicetag-generator/issues/25) for the problem and its resolution.

### Previous HTML rendering

Before the change for [issue #19](https://github.com/saschatrebbin/simple-servicetag-generator/issues/19) in November 2026, the handlers built HTML directly in Python strings. The Identifier formatter escaped its values, while the Nano ID and password formatters inserted generated values without HTML escaping. The change moves presentation into templates and consistently escapes dynamic HTML text.

### Previous V2 structure

Before Phase 2, the application entry point held all generator validation and formatting, with separate implementations per endpoint. Phase 2 moved common behaviour into sibling modules to make the V2 contract consistent. See the [module decision](decisions/0019-v2-modules.md) and the [previous response examples](api-v2-migration.md#json-and-xml).

## 6. Security and operational context

The application code does not implement its own authentication, authorization, or rate limiting. A deployment may provide additional protections externally; the repository alone does not establish whether they are present. The standalone Bottle server serves HTTP, while TLS can be supplied by an external component.

Generator randomness, entropy, collision limits, and suitable-use considerations are described in [Cryptographic foundations and limitations](cryptography.md).

## 7. Tests, build, and publication

The GitHub Actions validation workflow runs for pull requests targeting `main` and pushes to `main`. It runs the test suite under Python 3.14 and Node.js 24, then builds a temporary local image without publishing it. The [smoke test](../ci/smoke-container.sh) runs text and JSON diagnostics in fresh containers without networking, then checks `/health`, V2 Identifier JSON, the three V2 generator HTML pages, a two-password JSON batch and Nano ID CSV quoting. It also checks the catalogue overview, all three JSON mappings, HTML navigation and detail, German CSV and an unknown list ID.

The separate candidate workflow resolves a selected branch on explicit request. [ADR 0034](decisions/0034-candidate-isolation.md) separates source execution from registry write access. The PR image check also loads a saved image through the same verification script before smoke testing. It records a build identifier, source commit and registry digest, and sets `:candidate` only after testing the image. After manual testing and owner approval on a pull request, a merged-PR workflow checks the candidate and image inputs and promotes the same digest to `:stable` and the compatibility alias `:master`. A merge without an explicit candidate approval does not publish an image. See [container candidates and releases](workflows.md#container-candidates-and-releases). Updating a running installation requires a [separate deployment request](workflows.md#deployment-and-rollback).

```mermaid
flowchart TD
    Request["Resolve requested revision"] --> Tests["Test source"]
    Tests --> Build["Build once and smoke-test"]
    Build --> Candidate["Verify archive, publish and check digest"]
    Candidate --> Manual["Manual test and approval"]
    Manual --> Merge["Merge to main"]
    Merge --> Verify["Verify image and source"]
    Verify --> Promote["Promote approved digest"]
```

The Python tests cover all seven V1 paths, shared V2 validation and errors, generator limits and batches, response formats and aliases, HTML escaping, JSON and HTML help, `APP_DEBUG` and container release checks. The release checks include all shared V2 modules and help data as image inputs. The same test command invokes Node.js tests for the shared clipboard script with a simulated DOM and clipboard.

A separate test-only workflow runs the full suite under Python 3.14 and Node.js 24 when `development` is pushed or the workflow is manually dispatched for that branch. It neither builds nor publishes an image. See [running tests](workflows.md#running-tests) and the [development test decision](decisions/0002-development-test-workflow.md).

### Previous default branch

Before the default-branch rename on 2026-11-28 for [issue #35](https://github.com/saschatrebbin/simple-servicetag-generator/issues/35), the default branch was `master` and the image tag was derived from its name. The branch was renamed to `main` to align repository naming; the existing `:master` image tag is explicitly retained until the tagging strategy is decided.

### Previous automatic publication

Before the candidate and promotion workflow for [issue #36](https://github.com/saschatrebbin/simple-servicetag-generator/issues/36), successful pushes to `main` ran the tests and smoke-tested a local image, then built another image and published it automatically as `:master`. The separately built published image was not necessarily identical to the smoke-tested image. The candidate workflow replaces this automatic production-publication behaviour; the earlier branch-rename decision remains a historical record.

## 8. Related documents

- [Project scope](scope.md)
- [API conventions](api-conventions.md)
- [V2 migration guide](api-v2-migration.md)
- [Cryptographic foundations and limitations](cryptography.md)
- [Project workflows](workflows.md)
- [README](../README.md)



