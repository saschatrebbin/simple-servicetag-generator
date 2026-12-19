# simple-servicetag-generator

A small web service for generating identifiers and passwords, originally also used for naming XCOM 2 campaigns.

## API routes and usage help

Versioned generator routes use `/v1/...` and `/v2/...` as the preferred paths. Existing `/api/v2/...` routes and V1 aliases remain available. For example, the Nano ID generator is available at both `/v2/nanoid` and `/api/v2/nanoid`, including their existing format suffixes.

`GET /help` provides a JSON overview of the available functions, their preferred paths, aliases, and links to detailed help. Each function appears once. Add `/help` to any documented base route, including an alias, to obtain the same detailed JSON information; for example, `/v2/nanoid/help` and `/api/v2/nanoid/help`. The unversioned `/health` endpoint also has `/health/help`. Help responses default to JSON independently of the generators' output formats.

Append `.html` for a readable, responsive browser view: `/help.html` shows the overview, while `/v2/nanoid/help.html` and `/api/v2/nanoid/help.html` show the same detailed help. The HTML pages use the same maintained data as the JSON responses and provide links between the overview and individual help pages.

The English help information is maintained manually in [`app/api-help.json`](app/api-help.json). When generator behaviour changes, update the relevant help entry as part of the change. The service reads this file for help requests. If it is unavailable or invalid, help requests, including `.html` requests, return HTTP 500 with a JSON error, while existing generators and `/health` continue to operate. Unknown help paths return a JSON 404. The file is a runtime resource included in the application image. See the [architecture overview](docs/architecture.md#3-api-groups-and-request-handling) for details.

### Nano ID compatibility notes

Both Nano ID routes accept a random length of 1–256 (default 21), a count of 1–1,000 (default 1), and up to 64 characters each for the prefix and suffix. UTF-8 prefixes and suffixes are now decoded before counting characters, so previously garbled non-ASCII values may change. Invalid sizes, impossible counts and characters that XML cannot represent in XML requests return HTTP 400. Exhausted retries return HTTP 503 without partial results. Uniqueness applies only within a successful response.

The [collision estimate](docs/decisions/0011-nanoid-collision-display.md) has been removed. Clients should stop reading `collision_probability` from JSON or XML. Text starts with the first ID. Parse [CSV](docs/decisions/0010-nanoid-csv.md) as UTF-8 with a single `id` column and keep every record after the header, including the last one.

## Debug configuration

For the regular application start, `APP_DEBUG` is disabled when unset, empty, or set to `false`, `0`, `no`, or `off`. Use `true`, `1`, `yes`, or `on` to enable it. Values are case-insensitive and surrounding whitespace is ignored. Other values cause a startup error. Enabling debug mode can expose diagnostic details in HTTP error responses. See the [architecture overview](docs/architecture.md#5-configuration-and-deployment) for the configuration context.

## V2 identifier

`GET /v2/identifier` and `GET /api/v2/identifier` generate a human-readable identifier and an abbreviation from the same randomly selected words and digits. Without a format suffix, the response is plain text. Add `.text`, `.json`, `.html`, `.csv`, or `.xml` to the path to select a format.

Example:

```text
GET /api/v2/identifier?words=5&numbers=3&prefix=CASE-
CASE-Delta-Sierra-India-Delta-Zulu-253 (CASE-DSIDZ-253)
```

| Query parameter | Default | Accepted values | Meaning |
| --- | --- | --- | --- |
| `words` | `5` | `1`–`20` | Number of words drawn independently with replacement from the shared word list. |
| `numbers` | `3` | `0`–`20` | Number of digits; leading zeroes are preserved. Zero omits the number and its separator. |
| `count` | `1` | `1`–`1000` | Number of identifier pairs. |
| `separator` | `-` | One character from Python's `string.punctuation` | Separates the long-form words and number, and the short-form letters and number. URL-encode special characters as needed. |
| `prefix` | empty | At most 64 characters, without control characters | Added verbatim to both forms; include any desired delimiter in the prefix. |

JSON always returns an `identifiers` array, including for a single result, with `long` and `short` fields and the requested parameters as metadata. CSV contains `long` and `short` columns. Text contains one `long (short)` pair per line. HTML provides copy buttons for both forms. XML contains a list of identifier elements.

The service is a generator, not a registry. For a single request, short forms are checked for duplicates and regenerated within a bounded number of attempts. Identifiers are **not guaranteed to be unique across requests or installations**. The caller or receiving system is responsible for checking and enforcing any required uniqueness. Fixed prefixes do not add randomness. An impossible number of distinct results returns HTTP 400. Exhausting the retry budget returns HTTP 503; reduce `count` or increase `words` or `numbers`. Invalid parameters and unsupported formats return HTTP 400.

The shared word list now includes `golf`; consequently, it can also occur in existing endpoints. The identifier is not intended to be a secret or an authorization mechanism.

## Tests and container

Run `python -m unittest discover -s tests -v` with the application's dependencies installed (`python -m pip install -r app/requirements.txt`) and Node.js 24 available. The Python test run includes the Node.js clipboard tests; Node.js is not needed at runtime. See [running tests](docs/workflows.md#running-tests) for individual test commands and the test-only workflow for `development`.

The application image uses Python 3.14. Pull requests targeting `main` and pushes to `main` run the tests, build a temporary image, and smoke-test it without publishing. An image candidate is built separately on demand. After automated and manual checks and explicit approval, the same candidate can be promoted to `:stable`; `:master` remains an alias for compatibility. See [container candidates and releases](docs/workflows.md#container-candidates-and-releases). The Dockerfile copies only the application, its help data, templates, and runtime requirements; tests and test output are also excluded from the Docker build context.

See the [architecture overview](docs/architecture.md), [project scope](docs/scope.md), and [cryptographic foundations](docs/cryptography.md) for further details.

