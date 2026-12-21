# Start working branches from main

- **Status:** Valid
- **Status date:** 2026-12-20
- **Decision date:** 2026-12-20
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#26 — standard workflows](https://github.com/saschatrebbin/simple-servicetag-generator/issues/26#issuecomment-7896059946)

## Context and question

The project introduced a test-only workflow for `development`. Subsequent
phases integrated working branches directly into `main`. At the time of
the decision, `development` was 22 commits behind `main` with no unique
commits. Which branch should a contributor start from?

## Options considered

### Permanent integration branch

- **Description:** Merge work into `development` before advancing `main`.
- **Outcome:** Declined.
- **Reasons:** Every change would need another merge and someone would need to keep both branches synchronized.

### Direct working branches

- **Description:** Branch from verified `main` and submit the result to `main`.
- **Outcome:** Chosen.
- **Reasons:** PR checks and on-demand candidates already support validation before integration.

### Optional integration branch

- **Description:** Use `development` for selected large efforts.
- **Outcome:** Declined.
- **Reasons:** The approach leaves responsibility for the branch's state unclear.

## Decision

Track each substantial concern in an issue. Assess the current state and
record decisions and an approved plan before implementation. Start from
the current verified `main` and use an English branch name identifying
the issue or phase. Use brief English commit messages with issue references.
Keep progress and adjustments in new issue comments.

## Rationale

One starting point lets the next contributor reconstruct a change from
the issue, working branch and commits. This matches the integration path
used for the first three phases.

## Consequences

Remove a working branch after verifying its merge and any requested
publication. Exclude permanent and unmerged branches. Review older branches
separately. Branch naming remains a working agreement without new CI checks.

## Relationship to previous decisions

[ADR 0004](0004-rename-default-branch.md) established `main` as the default.
[ADR 0002](0002-development-test-workflow.md) remains valid for the existing
`development` workflow. Retiring that branch and workflow requires separate
consideration.

## Additional references

- [Branch names and commits](../workflows.md#branching-and-commits)
- [Pull requests and completion](0024-pull-requests-reviews-and-completion.md)
