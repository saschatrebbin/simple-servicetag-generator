# Build candidates on demand and promote the tested image

- **Status:** Valid
- **Status date:** 2026-11-29
- **Decision date:** 2026-11-29
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#36 — Container test images and production release](https://github.com/saschatrebbin/simple-servicetag-generator/issues/36)

## Context and question

The previous workflow published a fresh `:master` image after every successful push to `main`. The published image was built separately from the image used by its smoke test. The maintainer wants to test candidates deliberately without changing production and to release the exact tested image without maintaining product version numbers.

## Options considered

### Separate moving tags and individually identified builds

- **Description:** Build on demand, retain a unique build tag and digest, move `:candidate` after automated checks, and promote the tested digest to `:stable` and `:master` after explicit approval.
- **Outcome:** Chosen.
- **Reasons:** It permits independent candidates and makes the tested content selectable even if the moving candidate tag changes. The digest identifies the exact image while the build tag is easier for people to recognise.

### Automatically publish every main change

- **Description:** Keep building and publishing production images on each successful `main` push.
- **Outcome:** Not chosen.
- **Reasons:** This does not provide a separate manual test and final release decision for the precise image.

### Use only moving test and production tags

- **Description:** Maintain tags such as `:testing` and `:stable` without retaining individual build identifiers.
- **Outcome:** Not chosen as the sole identification mechanism.
- **Reasons:** A later candidate would move the testing tag and make earlier candidates less convenient to identify and select.

### Separate image packages or numbered product versions

- **Description:** Use different registry packages for testing and production, or introduce semantic/calendar versions for each release.
- **Outcome:** Not chosen for now.
- **Reasons:** Separate packages and product version numbering add management effort not currently needed for this personal project.

## Decision

Build candidates deliberately from a selected branch. Assign each build a run-and-attempt identifier and record its source commit and registry digest. Set the moving `:candidate` tag only after automated testing of the candidate. A manual workflow is the standard trigger; an owner-authored GitHub comment can be provided as an optional additional trigger when it works reliably.

After manual testing and explicit owner approval on a pull request, merge the source to `main`. Automated checks then verify the candidate, the approval, and the image-relevant source inputs. Promote the selected digest without rebuilding it to `:stable` and, temporarily, to `:master` as a compatibility alias. A merge without candidate approval does not publish a production image. The first `:stable` is established with a newly tested and approved candidate; the existing `:master` remains untouched until that promotion.

Do not automatically delete earlier candidates. GitHub Actions run IDs identify builds; they are not semantic or calendar product versions.

## Rationale

The procedure separates development, candidate testing, and production approval while retaining a small number of recognisable tags. Digest-based promotion keeps the tested content unchanged even when the `:candidate` tag is moved later.

## Consequences

- Candidate creation is deliberate rather than a consequence of every development push. Automated checks precede the moving candidate tag; manual testing and explicit approval precede production.
- PRs and pushes to `main` continue to run tests and temporary smoke-test builds without automatically publishing a fresh image.
- The registry must retain the build and digest until promotion or any later rollback. Tags can move; run records and the digest need to be retained.
- Candidate and merged source inputs must match. A changed Dockerfile requires review of the input-matching policy. Registry tag updates are not atomic.
- Running a workflow through the GitHub UI, CLI or API requires suitable permissions; a comment trigger is optional and does not replace the regular workflow.

## Relationship to previous decisions

The [default-branch rename decision](0004-rename-default-branch.md), [issue #35](https://github.com/saschatrebbin/simple-servicetag-generator/issues/35), remains the historical record of the rename and interim `:master` tag. This decision replaces its interim automatic-publication behaviour while retaining `:master` as a compatibility alias. The [development test workflow](0002-development-test-workflow.md) remains applicable.

## Additional references

- [Container candidates and releases](../workflows.md#container-candidates-and-releases)
- [Architecture overview](../architecture.md)
