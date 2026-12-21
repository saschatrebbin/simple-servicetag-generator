# Word lists

## Available selection

V2 Password and Identifier accept `wordlist=international` on both route prefixes. This is the only bundled list and the default. Try `/v2/identifier.json?wordlist=international&words=2&numbers=0`. A draw of `Juliett` and `Xray` gives `Juliett-Xray` and `JX`. The two fields represent one draw.

The [international resource](../app/wordlists/international.json) preserves the 26 entries, order and spelling of the [original project list](https://github.com/saschatrebbin/simple-servicetag-generator/blob/e8555124ec1fcf31e179833c7c54e74a87f774c7/app/simple-servicetag-generator.py#L25). Its inspiration is the ICAO spelling alphabet. The project version controls compatibility, including the double t in Juliett. V1 ServiceTag uses lowercase, while the V1 password routes retain their capitalized spelling. V1 and Nano ID ignore the selection.

A draw selects one entry with replacement. Its word keeps its exact case and any internal spaces. The separator joins entries and the optional number block. Short identifiers concatenate the explicit symbols before adding the optional separator and digits. Treat outputs as complete strings. Splitting on spaces can break a multi-part word.

JSON and XML report the effective ID and number of entries. HTML shows the ID outside the clipboard values. See [API conventions](api-conventions.md#v2-parameters-and-batches) for errors and [generation limits](cryptography.md#word-based-generators) for the effect of list size. Callers remain responsible for checking target-system character support, uniqueness across requests and suitability for secrets.

## Planned German data

**Unavailable pending redistribution clearance.** Requests for either planned ID currently return HTTP 400. [ADR 0028](decisions/0028-german-spelling-alphabet.md) records the source and open conditions.

- `din5009-2022` targets 30 entries from DIN 5009:2022-06, Annex A. The additional symbols are Ä, Ö, Ü and uppercase ẞ. Eszett has one draw. Its short form stays one character.
- `din5009-2022-ascii` is a project variant. Keep the 26 entries with symbols A–Z and transliterate Ä/Ö/Ü and ä/ö/ü in their words to Ae/Oe/Ue and ae/oe/ue. Validate uniqueness and ASCII after conversion. Caller-supplied affixes stay literal and may include German characters.

Only synthetic test data exercises the additional symbols and derivation. No DIN mapping is bundled.

## Adding a list

1. Record provenance, edition, permissions for distribution and adaptations, and any required notices. Give a new edition its own lowercase ID.
2. Follow the [storage decision](decisions/0027-word-list-storage.md). Register a reviewed source explicitly in [wordlists.py](../app/wordlists.py). Derive variants from their source during loading and check the resulting IDs, sizes and symbol sets.
3. Check that no word is the prefix of another. This ensures that a sequence can be distinguished even with no separator. Test the smallest impossible batch and the largest valid batch for small pools.
4. Update both help entries, [selection documentation](decisions/0026-word-list-selection.md), format tests and container checks. Verify the image from another working directory and check that all affected files are covered by the release policy.

A public catalogue would need a separate assessment under [#53](https://github.com/saschatrebbin/simple-servicetag-generator/issues/53).
