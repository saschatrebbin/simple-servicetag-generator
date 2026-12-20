# simple-servicetag-generator

A small web service for generating identifiers and passwords, originally also used for naming XCOM 2 campaigns.

## API routes and usage help

Versioned generator routes use `/v1/...` and `/v2/...` as the preferred paths. Each V2 generator has an equivalent `/api/v2/...` alias. All seven V1 paths, including aliases, retain their original single-value responses. V2 can change in place. See the [API conventions](docs/api-conventions.md) for the current contract and the [V2 migration guide](docs/api-v2-migration.md) if you use the earlier V2 responses.

`GET /help` provides a JSON overview of the available functions, their preferred paths, aliases, and links to detailed help. Each function appears once. Add `/help` to any documented base route, including an alias, to obtain the same detailed JSON information; for example, `/v2/nanoid/help` and `/api/v2/nanoid/help`. The unversioned `/health` endpoint also has `/health/help`. Help responses default to JSON independently of the generators' output formats.

Append `.html` for a readable, responsive browser view: `/help.html` shows the overview, while `/v2/nanoid/help.html` and `/api/v2/nanoid/help.html` show the same detailed help. The HTML pages use the same maintained data as the JSON responses and provide links between the overview and individual help pages.

The English help information is maintained manually in [`app/api-help.json`](app/api-help.json). When generator behaviour changes, update the relevant help entry as part of the change. The service reads this file for help requests. If it is unavailable or invalid, help requests, including `.html` requests, return HTTP 500 with a JSON error, while existing generators and `/health` continue to operate. Unknown help paths return a JSON 404. The file is a runtime resource included in the application image. See the [architecture overview](docs/architecture.md#3-api-groups-and-request-handling) for details.

### V2 generators

| Route | Result |
|---|---|
| `/v2/password` | Word-based passwords with configurable words, digits and separator. |
| `/v2/identifier` | Long and short labels from the same words and digits. |
| `/v2/nanoid` | Nano IDs with configurable length and alphabet. |

Open a V2 generator with `.html` to [copy individual or multiple results](docs/api-conventions.md#copying-results-in-a-browser). The English pages also support manual selection when JavaScript or clipboard access is unavailable.

Text is the default. Prefer `.txt` for an explicit suffix. The `.text` alias remains supported. Append `.json`, `.xml`, `.csv` or `.html` for other formats. JSON returns a `data` array with effective settings in `meta`, including for a single result.

```text
GET /v2/password.json?count=2&words=4
GET /v2/identifier?prefix=CASE-
GET /v2/nanoid.csv?length=12&count=5
```

Each V2 generator accepts up to 1,000 results per request and optional literal prefixes and suffixes. A successful response contains distinct results within that batch. The caller or receiving system checks uniqueness across requests and installations. For accepted characters, limits and error handling, see the [API conventions](docs/api-conventions.md).

## Debug configuration

For the regular application start, `APP_DEBUG` is disabled when unset, empty, or set to `false`, `0`, `no`, or `off`. Use `true`, `1`, `yes`, or `on` to enable it. Values are case-insensitive and surrounding whitespace is ignored. Other values cause a startup error. Bottle's own error responses can expose diagnostic details in debug mode. The V2 generator error handler returns generic messages for unexpected failures. See the [architecture overview](docs/architecture.md#5-configuration-and-deployment).

## Tests and container

Run `python -m unittest discover -s tests -v` with the application's dependencies installed (`python -m pip install -r app/requirements.txt`) and Node.js 24 available. The Python test run includes the Node.js clipboard tests; Node.js is not needed at runtime. See [running tests](docs/workflows.md#running-tests) for individual test commands and the test-only workflow for `development`.

The application image uses Python 3.14. Pull requests targeting `main` and pushes to `main` run the tests, build a temporary image, and smoke-test it without publishing. An image candidate is built separately on demand. After automated and manual checks and explicit approval, the same candidate can be promoted to `:stable` and the compatibility alias `:master`. The Dockerfile copies the application and its shared V2 modules, help data, templates and runtime requirements. See [container candidates and releases](docs/workflows.md#container-candidates-and-releases).

See the [architecture overview](docs/architecture.md), [project scope](docs/scope.md), and [cryptographic foundations](docs/cryptography.md) for further details.

