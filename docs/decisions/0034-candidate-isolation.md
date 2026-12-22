# Isolate candidate execution from package publication

- **Status:** Valid
- **Status date:** 2026-12-21
- **Decision date:** 2026-12-21
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issues:** [#61](https://github.com/saschatrebbin/simple-servicetag-generator/issues/61), [#59 S4](https://github.com/saschatrebbin/simple-servicetag-generator/issues/59), [#60](https://github.com/saschatrebbin/simple-servicetag-generator/issues/60)

## Context and options

The previous job installed branch dependencies, executed tests, built and ran the image, logged in and ran the registry smoke test on one runner with package write permission. Delaying login left the same workspace available to earlier steps. Rebuilding in a clean publishing job would lose the identity of the tested image.

## Decision and rationale

Use separate request, test, build and publish runners. Pin both source checkouts to the same resolved commit. Keep branch tests apart from the image build. Only publication receives package write permission. Use trusted workflow code there and never start the transferred image on that runner.

Transfer the smoke-tested image by artifact ID within the run. Verify the archive checksum before loading and the Docker image ID and three release labels before login and after pulling by registry digest. The archive checksum covers transport bytes. The local ID identifies the Docker image. The registry digest identifies the published manifest used for acceptance and promotion. These values serve different purposes.

## Consequences

The extra runners and transfer cost time and storage. The checks depend on trusted workflow code, the build runner and GitHub's artifact service. They do not prove the safety of the selected source. The registry check now verifies identity instead of executing a second smoke test with write access. Manual acceptance still exercises the published digest.

This extends [ADR 0005](0005-container-candidates-and-promotion.md) and [#36](https://github.com/saschatrebbin/simple-servicetag-generator/issues/36). Owner approval, the workflow fingerprint and promotion without rebuilding remain required. See the [handoff and retry procedure](../workflows.md#build-and-test-a-candidate).
