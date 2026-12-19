# Bound Nano ID generation per request

- **Status:** Valid
- **Status date:** 2026-12-19
- **Decision date:** 2026-12-19
- **Decided by:** Sascha Trebbin
- **Related issue:** [#21](https://github.com/saschatrebbin/simple-servicetag-generator/issues/21#issuecomment-7866482143)

## Context and question

A request for eleven distinct single digits could run forever. Large lengths and repeated prefixes or suffixes also increased work and output without an explicit upper bound.

## Options considered

- Keep unbounded lengths or silently truncate inputs. Both were rejected because callers need predictable work and exact values.
- Caps of 64, 128, 256, 512 and 1,024 random characters were discussed. The maintainer chose 256 to accommodate long IDs while keeping batch sizes manageable.

## Decision

Accept 1–256 random characters (default 21), 1–1,000 IDs (default 1) and up to 64 characters each for prefix and suffix. Reject invalid sizes or impossible counts with HTTP 400 before generation. Allow the full result space. Bound both character selection and duplicate retries. Return HTTP 503 without partial results when generation runs out of attempts.

## Rationale

Fixed additions provide no extra distinct choices. Even feasible requests can take many attempts near full occupancy. The Identifier already separates invalid requests from retry exhaustion.

## Consequences

Some previously accepted requests now fail. At most 384,000 ID characters precede encoding and formatting. Separate calls can still produce identical IDs.

## Relationship to previous decisions

Both route forms in [0006](0006-versioned-routes-without-api-prefix.md) ([#13](https://github.com/saschatrebbin/simple-servicetag-generator/issues/13)) follow the same limits.

## Additional references

[Password generator follow-up #43](https://github.com/saschatrebbin/simple-servicetag-generator/issues/43)
