# Review changes through pull requests and verify completion

- **Status:** Valid
- **Status date:** 2026-12-20
- **Decision date:** 2026-12-20
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#26 — standard workflows](https://github.com/saschatrebbin/simple-servicetag-generator/issues/26#issuecomment-7896059946)

## Context and question

CI checks proposed changes and merged revisions. The project also needs
a repeatable way to assign review, preserve evidence across sessions and
decide when work is complete.

## Options considered

### Direct updates or PRs for functional changes only

- **Description:** Permit direct pushes to `main` for some or all changes.
- **Outcome:** Declined.
- **Reasons:** Documentation and process changes benefit from the same visible review and pre-merge checks as code.

### Pull requests with risk-based review and merge commits

- **Description:** Use one PR per coherent change and scale the review to its impact.
- **Outcome:** Chosen.
- **Reasons:** The project can retain commit identities and obtain independent scrutiny without requiring a second human maintainer for every PR.

### Squash or rebase merges

- **Description:** Combine changes into one commit or replay commits on the target branch.
- **Outcome:** Declined as the default.
- **Reasons:** Squashing hides individual steps in the target history and rebasing changes commit identities.

## Decision

Use a PR into `main` and a merge commit for regular changes, including
documentation. Group closely related issues and separate independent
prerequisites. Minor corrections may be self-reviewed. Obtain independent
review for substantial documentation, features, API changes, release and
deployment logic. Examine security-sensitive changes in depth. A previously
uninvolved agent may review. The maintainer decides whether to accept the PR.

## Rationale

A common integration point connects issue decisions, test results and the
reviewed head. The [test matrix](../workflows.md#test-requirements)
keeps the depth of verification proportional to the change.

## Consequences

Agree on shared interfaces and one writer per file before parallel work.
One coordinator integrates and tests the combined result. Record checkpoints
for larger efforts so another session can resume. Recheck affected behaviour
after corrections and confirm the reviewed head before merging.

Close an issue with a summary after checking the merged revision, required
documentation and any requested publication. Record deferred items and
follow-ups. Urgent fixes retain the PR, tests and release approval.

## Relationship to previous decisions

This complements [working branches from main](0023-branching-and-change-management.md)
and retains the explicit approval process in [ADR 0005](0005-container-candidates-and-promotion.md).

## Additional references

- [Review requirements](../workflows.md#pull-requests-and-reviews)
- [Definition of done](../workflows.md#definition-of-done)
