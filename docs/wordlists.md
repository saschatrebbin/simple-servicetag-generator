# Word lists

## Available selection

V2 Password and Identifier accept `wordlist=international` on both route prefixes. This is the default list. Try `/v2/identifier.json?wordlist=international&words=2&numbers=0`. A draw of `Juliett` and `Xray` gives `Juliett-Xray` and `JX`. The two fields represent one draw.

The [international resource](../app/wordlists/international.json) preserves the 26 entries, order and spelling of the [original project list](https://github.com/saschatrebbin/simple-servicetag-generator/blob/e8555124ec1fcf31e179833c7c54e74a87f774c7/app/simple-servicetag-generator.py#L25). Its inspiration is the ICAO spelling alphabet. The project version controls compatibility, including the double t in Juliett. V1 ServiceTag uses lowercase, while the V1 password routes retain their capitalized spelling. V1 and Nano ID ignore the selection.

A draw selects one entry with replacement. Its word keeps its exact case and any internal spaces. The separator joins entries and the optional number block. Short identifiers concatenate the explicit symbols before adding the optional separator and digits. Treat outputs as complete strings. Splitting on spaces can break a multi-part word.

JSON and XML report the effective ID and number of entries. HTML shows the ID outside the clipboard values. See [API conventions](api-conventions.md#v2-parameters-and-batches) for errors and [generation limits](cryptography.md#word-based-generators) for the effect of list size. Callers remain responsible for checking target-system character support, uniqueness across requests and suitability for secrets.

## German data

The [German resource](../app/wordlists/din5009-2022.json) records the functional pairs associated with DIN 5009:2022-06, Annex A. A draw of Berlin, Umlaut Aachen and Düsseldorf with digits 482 produces `Berlin-Umlaut Aachen-Düsseldorf-482` and `BÄD-482`.

- `din5009-2022` contains 30 entries from DIN 5009:2022-06, Annex A. The additional symbols are Ä, Ö, Ü and uppercase ẞ. Eszett has one draw. Its short form stays one character.
- `din5009-2022-ascii` is a project variant. Keep the 26 entries with symbols A–Z and transliterate Ä/Ö/Ü and ä/ö/ü in their words to Ae/Oe/Ue and ae/oe/ue. Validate uniqueness and ASCII after conversion. Caller-supplied affixes stay literal and may include German characters.

Source and credit: Wikipedia contributors, [Buchstabiertafel, revision 273105000](https://de.wikipedia.org/w/index.php?title=Buchstabiertafel&oldid=273105000) ([history](https://de.wikipedia.org/w/index.php?title=Buchstabiertafel&action=history)). Cross-checked against [Duden](https://www.duden.de/sprachwissen/sprachratgeber/Das-Buchstabieralphabet). The project selected the German pairs, expanded the umlaut notation and encoded them in JSON. The ASCII transformation is described above. Wikipedia contributions and their adaptations are available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) to the extent applicable. No DIN approval or certification is claimed. [ADR 0029](decisions/0029-public-spelling-data.md) records the maintainer’s decision and remaining uncertainty.

## Adding a list

1. Record provenance, edition, permissions for distribution and adaptations, and any required notices. Give a new edition its own lowercase ID.
2. Follow the [storage decision](decisions/0027-word-list-storage.md). Register a reviewed source explicitly in [wordlists.py](../app/wordlists.py). Derive variants from their source during loading and check the resulting IDs, sizes and symbol sets.
3. Check that no word is the prefix of another. This ensures that a sequence can be distinguished even with no separator. Test the smallest impossible batch and the largest valid batch for small pools.
4. Update both help entries, [selection documentation](decisions/0026-word-list-selection.md), format tests and container checks. Verify the image from another working directory and check that all affected files are covered by the release policy.

## Catalogue API

Request `GET /v2/wordlists` and use the returned IDs with `GET /v2/wordlists/<id>`. The same paths work under `/api/v2/`. For both routes, omit the suffix or use `.json` for JSON. One shared help entry at `/v2/wordlists/help` describes both paths. Append `.html` for browser help. Query parameters are ignored. Send no text or secrets in a URL.

The overview returns an ordered `data` array with the default first. Each summary contains `id`, `name`, `description`, `language`, `version` (strings), `size` (integer), `ascii_only` (boolean for both symbols and words), and `derived_from` (source ID or null). The language identifies the spoken words. The overview metadata is currently:

```json
{"count": 3, "default": "international"}
```

| ID | Language | Version string | Entries | ASCII only | Derived from |
| --- | --- | --- | ---: | --- | --- |
| international | en | 1 | 26 | true | — |
| din5009-2022 | de | 2022-06 | 30 | false | — |
| din5009-2022-ascii | de | 2022-06-project-1 | 26 | true | din5009-2022 |

The detail response contains the complete ordered array of `symbol` and `word` string pairs in `data`. Its `meta` contains the summary fields plus `source`, `attribution` (contributor history), `license` (URLs) and `changes` (text). Missing optional values are null. Preserve case, internal spaces and the single symbol ẞ. Use the explicit symbol when building a lookup table:

```javascript
const response = await fetch('/v2/wordlists/din5009-2022');
if (!response.ok) throw new Error('Word list unavailable');
const { data } = await response.json();
const words = new Map(data.map(({ symbol, word }) => [symbol, word]));
```

Use a same-origin path or configure cross-origin access at deployment time. The service adds no catalogue-specific caching or CORS settings. IDs are case-insensitive on lookup and canonical in results. Unknown IDs return 404. Unknown suffixes return 400 before lookup. See [API conventions](api-conventions.md#v2-word-list-catalogue).

| Format | Overview | Detail |
| --- | --- | --- |
| `.xml` | Summary fields under `response/data/item`, metadata under `response/meta` | Same structure with pairs, empty elements for missing values |
| `.csv` | `id,name,language,size,version,ascii_only,derived_from` | `symbol,word` |
| `.txt` or `.text` | One ID per line | One symbol, a tab and its word per line |
| `.html` | Linked table and default marker | Mapping, format links, navigation and credits |

All formats are UTF-8. Text and CSV use LF including the last line. CSV includes a header and empty fields for absent values. XML and CSV use lowercase booleans. List editions have stable IDs and retain resource order. Description edits leave versions unchanged. New standard editions receive new IDs and a changed derivation rule gets a new version.

### Saving and sharing

Text and CSV responses carry a `Link` header with `rel="describedby"` pointing to this reference. German detail exports also link to the licence. Saved files generally lose those headers. Keep the corresponding detail JSON or HTML alongside the file and pass on the source, credit, licence and modification notes when sharing it. For the German lists see [German data](#german-data) and [ADR 0033](decisions/0033-catalogue-distribution.md).
