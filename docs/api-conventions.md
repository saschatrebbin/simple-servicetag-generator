# API conventions

## Routes and version policy

V2 generators accept GET requests at `/v2/password`, `/v2/identifier` and `/v2/nanoid`. Each has an equivalent `/api/v2/...` alias, including all format suffixes. V2 contracts can change incompatibly in place. See the [V2 migration guide](api-v2-migration.md) before upgrading clients.

V1 keeps all seven generator paths. Each returns a single unwrapped value with no trailing newline and Bottle's `text/html; charset=UTF-8` content type. Format suffixes are unregistered and return 404. V1 remains open to maintenance, bug fixes and security fixes, with observable changes discussed in advance. No shutdown is planned. See the [version policy](decisions/0012-api-version-policy.md).

| Generator | Preferred path | Alias |
|---|---|---|
| Servicetag | `/v1/servicetag` | `/v1/new` |
| Simple password | `/v1/simple-password` | `/v1/simplepassword` |
| Long password | `/v1/long-password` | `/v1/longpassword` |
| Short token | `/v1/short-token` | |

`/health`, `/help[.html]` and `<base-route>/help[.html]` keep their own contracts. The generator suffix and error rules below apply to V2 generator GET requests.

## V2 word list catalogue

GET `/v2/wordlists` for summaries and `/v2/wordlists/<id>` for all pairs. Both support `/api/v2/` aliases. The default is JSON. The same suffixes as the generators select JSON, XML, CSV, text or HTML. See [field types and representations](wordlists.md#catalogue-api). IDs ignore case. Unknown lists return 404 `not_found`. Unsupported formats take precedence and return 400 `unsupported_format` in JSON. Other catalogue errors follow the V2 representation rules. Generator selection via an invalid `wordlist` parameter still returns 400.

## V2 success responses

Append a format suffix to the path, before the query string. All representations use UTF-8 and specify `charset=utf-8`.

| Suffix | Media type | Body |
|---|---|---|
| None, `.txt` (preferred), `.text` (alias) | `text/plain` | One result per line, including a final LF. Identifier uses `long (short)`. |
| `.json` | `application/json` | A `data` array of result objects and a `meta` object. |
| `.xml` | `application/xml` | A `response` element with `data/item` entries and a sibling `meta` element. |
| `.csv` | `text/csv` | A header and one comma-separated record per result, with LF record endings and standard CSV quoting. Contains only result fields. |
| `.html` | `text/html` | A browser view of the generated results with escaped dynamic values. |

JSON and XML keep the collection structure for one result. In JSON, numeric metadata stays numeric. XML represents each result field and metadata entry as an element with text content.

| Generator | Result fields and CSV columns, in order | Metadata fields |
|---|---|---|
| Password | `password` | `count`, `words`, `numbers`, `separator`, `prefix`, `suffix`, `wordlist`, `wordlist_size` |
| Identifier | `long`, `short` | `count`, `words`, `numbers`, `separator`, `prefix`, `suffix`, `wordlist`, `wordlist_size` |
| Nano ID | `id` | `count`, `length`, `alphabet_size`, `prefix`, `suffix` |

Metadata describes the effective settings. For Nano ID, `alphabet_size` reports the number of characters enabled by the alphabet flags.

## V2 parameters and batches

| Applies to | Parameter | Default | Accepted values |
|---|---|---|---|
| All | `count` | 1 | Integer from 1 through 1,000. |
| All | `prefix`, `suffix` | Empty | Up to 64 decoded characters each. |
| Password, Identifier | `wordlist` | `international` | One of [the three lists](wordlists.md) (`international`, `din5009-2022`, `din5009-2022-ascii`), ignoring case and surrounding whitespace. |
| Password, Identifier | `words` | 2 for Password, 5 for Identifier | Integer from 1 through 20. |
| Password, Identifier | `numbers` | 3 | Integer from 0 through 20. |
| Password, Identifier | `separator` | `-` | Empty, one ASCII space or one ASCII punctuation character. |
| Nano ID | `length` | 21 | Integer from 1 through 256, excluding affixes. |
| Nano ID | `digits`, `lower`, `upper`, `special` | First three enabled, `special` disabled | `true`, `1`, `yes` or `false`, `0`, `no`. Case and surrounding whitespace are ignored. Unrecognised values use the flag's default. |

Affixes are literal. They may contain printable ASCII (U+0020–U+007E) and `ÄÖÜäöüßẞ`. The service decodes UTF-8 before counting characters and preserves spaces. URL-encode query values, including reserved characters such as `&`, `#` and `+`. Include any desired punctuation in the affix itself. Both identifier forms receive the same affixes.

Omitting `wordlist` selects `international` (26 entries). Empty, whitespace-only, unknown or invalid UTF-8 names return HTTP 400 with `invalid_parameter` for `wordlist`. JSON and XML always include the canonical name and entry count for these two generators. HTML displays the name separately from copied values. V1 and Nano ID ignore the parameter.

Password and Identifier draw words independently with replacement. The separator joins words and the digit block. The short identifier joins the selected entries’ explicit symbols directly and uses the separator before the digit block. Leading zeroes are preserved, and `numbers=0` omits both the digit block and its preceding separator. Nano ID generates an ungrouped random portion from the enabled character groups (`0–9`, `a–z`, `A–Z` and `-_`). At least one group must be enabled. An unrelated query parameter, such as `separator` on Nano ID, is ignored.

A batch is distinct within a successful response. Password compares the rendered passwords, Identifier compares the short forms, and Nano ID compares the random portions. The service checks feasibility before drawing, discards duplicates and bounds retries. Fixed affixes add no choices. A request exceeding the result space fails with 400. Retry exhaustion returns 503 without partial results. The service keeps no history across requests or installations.

## V2 errors

Check HTTP status before parsing the body. Codes are stable and messages are in English. When an error identifies a particular query parameter, the response can include its name.

| HTTP status | Code | Meaning |
|---|---|---|
| 400 | `invalid_parameter` | Invalid value, range, character or UTF-8 encoding for a supported parameter. |
| 400 | `invalid_combination` | An impossible count or a Nano ID alphabet with every group disabled. |
| 400 | `unsupported_format` | An unknown format suffix. |
| 404 | `not_found` | An unknown generator with a supported format or no suffix. |
| 500 | `internal_error` | Unexpected failure, with a generic message and no exception details. |
| 503 | `generation_exhausted` | The bounded generation budget ran out. |

JSON errors wrap `code`, `message` and optional `parameter` under `error`. XML places those fields under `response/error`. HTML uses an error page. Text uses `code: message` or `code (parameter): message` followed by LF. CSV requests receive plain-text errors. An unsupported suffix always returns JSON, even when the generator name is also unknown.

See the decisions on [responses](decisions/0013-v2-responses.md), [errors](decisions/0014-v2-errors.md), [affixes](decisions/0015-v2-affixes.md), [input characters](decisions/0016-v2-input-characters.md), [password limits](decisions/0017-password-limits.md) and [password batches](decisions/0018-password-batches.md).

## Copying results in a browser

Both V2 route prefixes provide English HTML pages. Use **Copy** beside a
password or Nano ID. For identifiers choose **Copy long form**, **Copy short
form** or **Copy both** (`long-form (short-form)`). **Copy all** appears for
batches and copies each result in order with LF between rows and no trailing
LF. Each identifier row includes both forms. Spaces in values are preserved.

**Copied!** confirms a successful write for two seconds. If the browser
cannot write to the clipboard, select and copy the displayed value manually.
Without JavaScript, the page displays the same values without copy buttons.
