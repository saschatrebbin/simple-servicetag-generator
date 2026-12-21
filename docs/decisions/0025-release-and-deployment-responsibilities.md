# Require a separate request to deploy to production

- **Status:** Valid
- **Status date:** 2026-12-20
- **Decision date:** 2026-12-20
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#26 — standard workflows](https://github.com/saschatrebbin/simple-servicetag-generator/issues/26#issuecomment-7896059946)

## Context and question

The release procedure publishes a verified image in the registry. Who
decides when a running installation should move to a new image, and how
should the operator recover if the deployment fails?

## Options considered

### Automatic deployment after merge

- **Description:** Update the running installation whenever a PR merges.
- **Outcome:** Declined.
- **Reasons:** A merge can occur without a candidate or publication.

### Automatic deployment after promotion

- **Description:** Roll out each newly approved production digest immediately.
- **Outcome:** Declined.
- **Reasons:** This couples release timing to operations and requires automated monitoring and recovery.

### Separate deployment request

- **Description:** The maintainer explicitly requests a production update.
- **Outcome:** Chosen.
- **Reasons:** The operator can schedule the change, establish a recovery point and verify the installation independently.

## Decision

Production deployment requires a separate explicit request from the
maintainer. The operator records the running digest and identifies a
known working digest before changing the installation. Verify health and
affected functions after deployment. On failure, restore the known working
digest, repeat the checks and document the cause and outcome.

## Rationale

A digest identifies the exact image even after a tag moves. Recovery can
therefore target one installation without changing what other consumers pull.

## Consequences

A release can be complete while an installation still runs an earlier
image. Include deployment in completion criteria only when requested.
Keep host-specific commands in local operating notes. Registry production
tags continue to change only through approved promotion.

## Relationship to previous decisions

[ADR 0005](0005-container-candidates-and-promotion.md) governs building and
promoting images. It remains valid. This record covers the separate
operational decision to update a running installation.

## Additional references

- [Deployment and rollback](../workflows.md#deployment-and-rollback)
- [Definition of done](../workflows.md#definition-of-done)
