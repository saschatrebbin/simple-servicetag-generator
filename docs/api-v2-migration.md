# Migrate V2 clients to the shared response contract

Phase 2 updates the three V2 generators in place. The same contract applies to `/v2/...` and `/api/v2/...`. Start with [API conventions](api-conventions.md) for the current contract and [ADR 0012](decisions/0012-api-version-policy.md) for the version policy.

All seven V1 generator paths retain their single unwrapped value, content type and lack of a trailing newline. Existing V1 callers can keep using their URLs. Generator usage help and `/health` retain their own response contracts.

## Discovering word lists

Clients can now fetch [the catalogue](wordlists.md#catalogue-api) under either V2 prefix. The new paths default to JSON. Existing generators still default to text. Clients iterating over `/help` should use the documented default for each resource.

## JSON and XML

Password and Identifier now include `wordlist` and `wordlist_size` in metadata on both paths, even for requests without an explicit selection. Allow these fields in strict schemas. Remove any previously ignored `wordlist` parameter unless it names an [available list](wordlists.md). The default output values and the text and CSV layouts are unchanged.

Switch JSON readers to `data` for results and `meta` for effective settings. Switch XML readers to `/response/data/item` and `/response/meta`. Both formats use a collection even when `count=1`.

The examples below show one result per generator with representative values. Each previous response reflects the contract immediately before Phase 2.

### Password

Previous JSON and XML

```json
{"password":"Delta-Sierra-007"}
```

```xml
<response><password>Delta-Sierra-007</password></response>
```

Current JSON and XML

```json
{
  "data": [{"password": "Delta-Sierra-007"}],
  "meta": {"count": 1, "prefix": "", "suffix": "", "words": 2, "numbers": 3, "separator": "-", "wordlist": "international", "wordlist_size": 26}
}
```

```xml
<response>
  <data><item><password>Delta-Sierra-007</password></item></data>
  <meta>
    <count>1</count><prefix/><suffix/>
    <words>2</words><numbers>3</numbers><separator>-</separator>
    <wordlist>international</wordlist><wordlist_size>26</wordlist_size>
  </meta>
</response>
```

### Identifier

Previous JSON and XML

```json
{
  "identifiers": [{"long": "Delta-Sierra-007", "short": "DS-007"}],
  "count": 1, "words": 2, "numbers": 3, "separator": "-", "prefix": ""
}
```

```xml
<response>
  <count>1</count>
  <identifiers>
    <identifier><long>Delta-Sierra-007</long><short>DS-007</short></identifier>
  </identifiers>
</response>
```

Current JSON and XML

```json
{
  "data": [{"long": "Delta-Sierra-007", "short": "DS-007"}],
  "meta": {"count": 1, "prefix": "", "suffix": "", "words": 2, "numbers": 3, "separator": "-", "wordlist": "international", "wordlist_size": 26}
}
```

```xml
<response>
  <data><item><long>Delta-Sierra-007</long><short>DS-007</short></item></data>
  <meta>
    <count>1</count><prefix/><suffix/>
    <words>2</words><numbers>3</numbers><separator>-</separator>
    <wordlist>international</wordlist><wordlist_size>26</wordlist_size>
  </meta>
</response>
```

### Nano ID

Previous JSON and XML

```json
{"ids":["m8Q"],"count":1,"length":3,"alphabet_size":62}
```

```xml
<response>
  <count>1</count><length>3</length><alphabet_size>62</alphabet_size>
  <ids><id>m8Q</id></ids>
</response>
```

Current JSON and XML

```json
{
  "data": [{"id": "m8Q"}],
  "meta": {"count": 1, "length": 3, "alphabet_size": 62, "prefix": "", "suffix": ""}
}
```

```xml
<response>
  <data><item><id>m8Q</id></item></data>
  <meta><count>1</count><length>3</length><alphabet_size>62</alphabet_size><prefix/><suffix/></meta>
</response>
```

Older Nano ID clients that still read `collision_probability` can remove that dependency. The field was [removed before Phase 2](decisions/0011-nanoid-collision-display.md).

## Formats and errors

- Select a format with a path suffix. The bare path returns text. Prefer `.txt` for an explicit suffix and keep using `.text` as an alias if needed. The other options are `.json`, `.xml`, `.csv` and `.html`. Password and Nano ID previously treated unknown suffixes as text. Unknown suffixes now return HTTP 400 with a JSON `unsupported_format` error.
- Read all formats as UTF-8. Text has one result per line and ends with LF, including single passwords that previously had no final newline. Strip the record ending while preserving spaces in the value. Identifier text still uses `long (short)`. Nano ID text begins with the first ID.
- Use a CSV parser and read every record after the header, including the last. The columns are `password`, `long,short` or `id`, depending on the generator. Password values containing commas and quotes now use standard CSV quoting. HTML displays escaped result values. Identifier and Nano ID pages also provide copy controls.
- Check HTTP status before parsing results. The previous handlers used Bottle error pages. V2 errors now use a stable code, an English message and an optional parameter name. JSON uses `error` and XML uses `/response/error`. HTML uses an error page. Text and CSV requests receive plain-text errors. Handle 400 for invalid parameters or impossible combinations, 404 for unknown generators, 500 for unexpected failures and 503 for retry exhaustion. The [error table](api-conventions.md#v2-errors) lists the codes.

## Query parameters and limits

- All three generators accept `count=1` through `1000` and default to one result. Password previously generated only one value. A successful batch contains distinct results within that response. An impossible batch returns 400 and exhausted retries return 503 with no partial results. The service keeps no history across requests.
- Password and Identifier accept `words=1` through `20` and `numbers=0` through `20`. Password previously enforced only the minimums. Defaults are two words for Password, five for Identifier and three digits for both. With `numbers=0`, the digit block and its preceding separator are omitted. The default separator is `-`. Both generators now also accept an empty separator or one ASCII space, alongside single ASCII punctuation characters.
- All three generators accept literal `prefix` and `suffix` up to 64 decoded characters each. Password gains both affixes and Identifier gains `suffix`. Include any desired delimiter in the affix. Identifier applies the same affixes to both forms.
- Identifier now decodes UTF-8 prefixes correctly. For example, `prefix=%C3%A4-` now produces `ä-` where older responses contained `Ã¤-`. Remove any client workaround that decodes the prefix a second time.
- URL-encode query values as UTF-8. All output formats require printable ASCII (U+0020–U+007E) or `ÄÖÜäöüßẞ` in affixes. Some Identifier and Nano ID values that previously passed, including letters outside this set, now return 400. Nano ID previously restricted additional characters only for XML and could fall back to raw values after failed decoding. Invalid UTF-8 now returns 400 in every format.
- Nano ID accepts `length=1` through `256` for the random portion, with a default of 21. Keep at least one alphabet group enabled. Nano ID applies affixes directly around the ungrouped random portion.

The [Phase 2 decisions](https://github.com/saschatrebbin/simple-servicetag-generator/issues/42#issuecomment-7870795355) record the rationale.
