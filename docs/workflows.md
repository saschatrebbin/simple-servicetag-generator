# Workflows

Use this guide to take a change from an issue to a verified merge. The
[working agreements in #26](https://github.com/saschatrebbin/simple-servicetag-generator/issues/26#issuecomment-7896059946)
describe human responsibilities. The linked Actions files show what CI
actually enforces. AI agents also follow [AGENTS.md](../AGENTS.md).

## Standard change workflow

1. **Assess the change.** Inspect the current implementation, configuration,
   documentation, decisions and related issues. Describe the goal, constraints,
   dependencies and known problems in a suitable GitHub issue. Keep one
   concern per issue and link related work. A typo within an existing task
   can stay in that issue.
2. **Agree on the outcome.** Present alternatives and a recommendation.
   Record the maintainer's decision and the approved implementation plan
   before starting work. A small correction may need only a few lines.
   Follow the [decision workflow](#decision-workflow) for important choices.
3. **Implement and document together.** Work on a [branch](#branching-and-commits).
   Preserve the original issue description and add dated progress through
   new comments. Include checks, blockers, changes of scope and their reasons.
   Resolve new decisions with the maintainer before the affected step.
4. **Verify and integrate.** Apply the [test matrix](#test-requirements)
   and [review rules](#pull-requests-and-reviews). Open a pull request (PR).
   For a release, obtain [candidate approval](#approve-and-promote) before merging.
5. **Confirm the result.** Verify the merged revision and any publication,
   then follow the [completion checklist](#definition-of-done).

## Decision workflow

### When to make a record

Use a separate decision record for important decisions, particularly those concerning application or repository architecture, the API, or cryptographic processing. These are guidelines rather than automatic rules: the maintainer decides whether a particular subject needs a record.

An editorial correction that leaves the meaning unchanged, or a minor clarification, does not automatically require a new decision. Consider the actual change and its consequences.

### Discuss and decide

1. Discuss the question, context, alternatives, and reasons in an appropriate GitHub issue. An existing relevant issue may be used for its initial discussion.
2. Add progress, clarification, and decisions as new comments. Preserve the original issue text so the discussion remains traceable. This practice applies to all issues.
3. Clearly record the outcome in the issue. A decision may be made before its repository documentation or technical implementation is complete.
4. Create an individual Markdown record using the [decision-record template](templates/decision-record.md). Link the issue and other relevant sources. Once available, the record is the durable reference for the decision, and a comment in the issue should link to it.
5. Track implementation progress separately in the related issue or a linked implementation issue. A `Valid` decision does not imply that the work has already been implemented or specify when it will be implemented.

Record the alternatives actually considered, which were chosen or not chosen, and the reasons at the time. If no other alternatives were considered, say so. Do not invent alternatives, approval, dates, or rationale that cannot be substantiated.

### Location and names

Keep records in [`docs/decisions/`](decisions/) as separate files named with a sequential number and a short descriptive name, for example `0001-descriptive-name.md`. The number represents the order in which records were created; it is not the issue number. The decision date inside the record establishes when the decision was made.

The directory listing is the overview. No separate manually maintained or automatically generated index is required.

### Record fields and statuses

Each record includes its status and status date, decision date, decision maker, related issue, context and question, alternatives and reasons, decision, rationale, consequences, and relevant references. Where a date or decision maker is not yet known, mark it as pending rather than guessing.

| Status | Meaning |
|---|---|
| `Proposed` | The proposal has not yet been accepted. |
| `Valid` | The decision has been made and currently applies. |
| `Superseded` | A later decision has replaced it. |
| `Revoked` | It no longer applies, without necessarily having an immediate replacement. |
| `Rejected` | The proposal was not accepted. |

The **decision date** records when the decision was made. The **status date** records when the current status took effect or was last changed. Keep the original decision date when the status changes.

### Revisit a completed decision

For a later new or substantively changed decision, use a new issue to capture the discussion and create a new decision record. Link the previous records and their related issues from the new record, explaining what is being replaced or revoked and why.

Keep each earlier record in place as its historical account. If its status changes, update only its status and status date; leave its original content and decision date intact. A review alone does not make the earlier decision obsolete. If only part is replaced, make the scope clear in the new record and choose the earlier record's status to reflect what remains applicable.

The earlier issue remains a completed historical record. An additional comment may link to the new issue and decision; reopening or rewriting the earlier issue is not required. Update other affected current documentation when the new state takes effect, while preserving relevant history in accordance with `AGENTS.md`.

## Branching and commits

Start each working branch from the current verified `main`. Use lowercase
English names with hyphens. Include the issue number for one concern or
the phase number for a coordinated group.

| Work | Branch pattern |
| --- | --- |
| New feature, bug fix or refactoring | `feature/<issue>-<description>`, `fix/<issue>-<description>`, `refactor/<issue>-<description>` |
| Documentation or CI | `docs/<issue>-<description>`, `ci/<issue>-<description>` |
| Urgent fix | `hotfix/<issue>-<description>` |
| Coordinated phase | `phase-<number>/<description>` |

Keep related changes together and split larger efforts into logical steps.
Use brief, descriptive English commit messages with an issue reference,
for example `Document the standard change workflow (#26)`.

The `development` branch and its [test workflow](#continuous-integration)
remain available. Routine changes go directly from a working branch into
`main`. Retiring `development` and reviewing its earlier decisions would
require a separate issue. See [branching and change management](decisions/0023-branching-and-change-management.md).

After verifying the merge and any requested publication, remove the merged
working branch. Exclude permanent and unmerged branches. Assess older branches
separately before any cleanup.

## Pull requests and reviews

Use a PR targeting `main` for every regular change, including documentation.
Group tightly coupled issues when they share an implementation and acceptance
test. Keep independent prerequisites in separate PRs. Summarize the changes,
link the issues, report tests and omissions, and list outstanding acceptance
steps. Leave issues open until verification is complete.

| Change | Review |
| --- | --- |
| Typo or minor correction | Self-review is sufficient. |
| Substantial documentation, feature or API change | Obtain an independent review. |
| Release or deployment logic | Obtain an independent review of the affected procedure. |
| Security-sensitive work | Give the independent reviewer the relevant assumptions and failure cases to examine in depth. |

A previously uninvolved agent can perform the independent review. A second
human GitHub reviewer is optional. The maintainer decides whether to accept
the change. Address findings, repeat affected checks and seek a targeted
recheck after substantial revisions. Before merging, verify that the PR head
still matches the reviewed commit and that CI passed on that head.
Use a merge commit to retain the original commit identities and history.
See [review and completion decisions](decisions/0024-pull-requests-reviews-and-completion.md).

## Running tests

Use [local diagnostics](runbooks/local-diagnostics.md) to investigate problems with a specific installation. Run `python app/diagnostics.py` from the repository root. For changes to the command, verify individual groups, failure isolation and both output formats in addition to the suite. Image smoke tests run diagnostics in isolated containers. Repeat the checks in the running candidate before release.

### Test requirements

Use the relevant rows together when a change spans multiple areas. Run PR
CI in every case. The candidate column describes publication requirements.

| Change | Local and acceptance checks | Candidate |
| --- | --- | --- |
| Documentation only | Check links, anchors, commands, examples and factual claims. | No |
| Tests only | Run affected tests and regressions. | No |
| Python application logic | Run the full suite. | Before publication |
| API behaviour | Run the suite and verify response contracts. | Yes |
| HTML or JavaScript | Run Python and Node tests and check real browsers on the candidate. | Yes |
| Dockerfile, runtime dependencies or configuration in the image | Run relevant tests, build and smoke-test the image. | Yes |
| CI or release workflow | Check triggers, workflow behaviour and release policy tests. | Depends on affected inputs |
| Architecture | Run the full suite and integration checks. | Depends on runtime impact |

### Local testing

Install the application's runtime dependency and Node.js 24, then run the full suite from the repository root. Node.js is a test dependency; it is not required in the application container. The Python test command also starts the shared clipboard script's Node.js tests and fails if Node.js is unavailable:

```bash
python -m pip install -r app/requirements.txt
python -m unittest discover -s tests -v
```

Run one test file or one test case when a narrower check is useful:

```bash
# One test file
python -m unittest discover -s tests -p test_debug.py -v

# One test case
python tests/test_debug.py DebugStartupTests.test_invalid_values_fail_before_server_start -v

# Clipboard tests directly
node --test tests/clipboard.test.js
```

When updating Bottle, pin the same official release in `app/requirements.txt` and replace the unmodified vendored `app/bottle.py` and its license together. Run the test suite both with the pinned package installed and in an environment without an installed Bottle package, so the vendored fallback is exercised too. The version and, when the package is installed, the module contents are checked for consistency.

### Continuous integration

The [main validation workflow](../.github/workflows/create-docker-image.yml)
runs the suite on PRs targeting `main` and pushes to `main`. It builds a
temporary image and runs the [smoke test](../ci/smoke-container.sh) without
publishing. Documentation-only PRs also receive these checks.

The [development test workflow](../.github/workflows/test-development.yml) runs the complete suite on Python 3.14 and Node.js 24 when a commit is pushed to `development`. It does not build or publish a container image.

In GitHub Actions, a completed run can be repeated with **Re-run jobs** or **Re-run all jobs**. A repeated run uses the same commit as the original, not necessarily the latest branch head. GitHub permits re-runs within 30 days of the initial run.

The development workflow also defines `workflow_dispatch`, with the test job limited to the `development` ref. GitHub requires the workflow file to exist on the repository's default branch before a new manual run can be started with **Run workflow**. See [GitHub's manual-run documentation](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) and the [decision record](decisions/0002-development-test-workflow.md).

## Parallel and agent-assisted development

Keep small tasks with one contributor. For larger tasks, first agree on
shared interfaces and checkpoints. Assign independent work in parallel,
with one writer per file. Each contributor reports changed files, the
revision or handoff location, checks, omissions and unresolved assumptions.
One coordinator integrates the results, tests them together and sends the
combined diff and acceptance criteria to an independent reviewer.

Choose concurrency based on available resources. When capacity is low,
save progress before starting another round. Add a checkpoint to the issue
at agreed milestones and before pausing, for example:

```markdown
## Progress checkpoint

- Base branch and commit:
- Working branch:
- Current commit (full SHA):
- Completed tasks:
- Test results and skipped checks:
- Outstanding findings:
- Uncommitted or unintegrated changes (owner and safe location):
- Pending decisions:
- Next action:
```

Omit credentials and private infrastructure details. On resumption compare
the checkpoint with the actual branch, commits and working tree. Account for
unintegrated changes before repeating work or replacing files.

## Container candidates and releases

The image is `ghcr.io/saschatrebbin/simple-servicetag-generator`. Image tags and Git branches are separate. The [smoke test](../ci/smoke-container.sh) checks service health, Identifier JSON, all three V2 generator HTML pages, password JSON batches and Nano ID CSV quoting. It also checks the catalogue overview, all three JSON mappings, HTML navigation and detail, German CSV and an unknown list ID.

### Build and test a candidate

Run [Build container candidate](../.github/workflows/build-candidate.yml) manually on the **main** workflow ref and provide the branch to build in `source_ref`, for example `feature/17-spelling-alphabet` (replace this example with your actual branch). The source branch is resolved to an exact commit. With an authenticated GitHub CLI and the necessary Actions permissions, the equivalent browserless command is:

```sh
gh workflow run build-candidate.yml --ref main -f source_ref=feature/17-spelling-alphabet
```

Alternatively, the repository owner can add a standalone issue or pull-request comment:

```text
/build-candidate ref=feature/17-spelling-alphabet
```

The comment route is an optional convenience. Only an exact command from the repository owner is accepted; the regular manual workflow remains available independently. A comment made with a workflow's `GITHUB_TOKEN` is subject to GitHub's restrictions on events triggering other workflows.

**Check contract changes before requesting a candidate.** The candidate workflow runs the smoke script from the trusted workflow revision on `main` against the selected branch's image. The ordinary pull request check uses the integrated script. A passing PR check therefore does not guarantee that the current candidate workflow understands a new response format.

For example, Phase 2 changed Identifier JSON from `identifiers` to `data`.
[PR #48](https://github.com/saschatrebbin/simple-servicetag-generator/pull/48)
first landed a temporary check for both schemas on `main`.
[PR #46](https://github.com/saschatrebbin/simple-servicetag-generator/pull/46)
then restored a strict check for `data` with the API change.

The candidate workflow uses four fresh runners. Only the publisher has package write access.

1. **Request** validates the request on the trusted workflow revision, resolves the branch once and records its commit, workflow blob and build ID.
2. **Test** installs dependencies and runs the selected commit's tests with read access.
3. **Build** checks out the same commit afresh, builds once and runs the trusted smoke test. It saves that image and passes its artifact ID, archive SHA-256 and Docker image ID to the publisher.
4. **Publish** checks out only the trusted revision and downloads the specified artifact from this run. It verifies the attempt and checksum before loading, then checks the image ID and source, build and workflow labels before login. It pushes the unique `build-[run-id]-[attempt]` tag, resolves and pulls the registry digest and checks the image identity again without running the container. Only then does it move and verify `:candidate`.

If a handoff check fails, inspect the failed step and rerun **all jobs** after addressing the cause. A partial rerun can reuse a build ID from another attempt and will be rejected. Check which source commit the new request resolved. A failure after pushing can leave a build tag behind. Check the registry if the final tag update fails.

For [#61](https://github.com/saschatrebbin/simple-servicetag-generator/issues/61), merge the infrastructure change separately without a release comment. The PR image check exercises the archive round trip without publishing. Use the first subsequent candidate on main to verify the four jobs, artifact transfer and registry result. An older candidate's workflow fingerprint cannot authorize promotion across this change.

The workflow run summary records the source commit, build ID, image digest, and exact pull reference. Test this particular digest in the target environment. The `:candidate` tag may subsequently move to another build, so it is not by itself a durable choice of the tested image. Build tags are also mutable registry references; retain the recorded digest and verify it when promoting. There is no automatic cleanup policy.

### Manual acceptance

Follow the [candidate acceptance runbook](runbooks/candidate-acceptance.md) to verify the running image, test the public route and record the manual decision.

### Approve and promote

Use the PR to `main` containing the corresponding source changes. After manual acceptance and before merging, the repository owner explicitly approves the candidate in a **standalone PR conversation comment**, with the build ID and digest from its successful workflow summary and the full current PR head commit SHA:

```text
/release-candidate build=build-[run-id]-[attempt] digest=sha256:[64-hex-digits] head=[40-hex-pr-head]
```

The bracketed parts are placeholders and must be replaced; the command must be one line. The current PR head SHA can be seen in the PR or retrieved with `gh pr view [number] --json headRefOid`. When changing the selected candidate, add a new approval comment; the latest owner command made before the merge is used. If the PR head changes, provide a new approval for the updated head. A malformed or stale command fails the release check. A merge with no approval command does not move production tags.

When the PR merges with an approved candidate, the promotion workflow reruns the test suite and the smoke test. It verifies the candidate workflow attempt succeeded, the build tag still resolves to the approved digest, and the image labels identify the expected build and source. It compares the image inputs against both the merge commit and the current `main` before retagging. Documentation-only changes can be merged without a new image. For publication, changes to the application entry point, shared V2 modules, help data, requirements, templates, Dockerfile or Docker build context rules require a matching candidate. The candidate workflow itself is also fingerprinted. Independent feature branches need a new candidate if their combined image inputs differ from the one already tested. See [Promote approved container candidate](../.github/workflows/promote-candidate.yml).

The current comparison is based on the known Dockerfile and its `COPY` inputs. If the Dockerfile changes, update and test `ci/release_policy.py` to describe the new inputs; promotion fails closed until this review has been done. The checks do not lock the Git branch while registry tags are being updated, so a concurrent change to `main` should be avoided during promotion.

After the checks, the workflow adds `:stable` and `:master` to the approved digest without rebuilding the candidate and verifies both tags. Registry updates are not a transaction: if an operation fails partway through, inspect the run and both tags before retrying. The `:master` tag remains a compatibility alias for `:stable`. No `:latest`, version-numbering scheme, or automatic retention policy is introduced.

See the [container release decision](decisions/0005-container-candidates-and-promotion.md) and [issue #36](https://github.com/saschatrebbin/simple-servicetag-generator/issues/36).

### Previous publication workflow

Before the change for issue #36, a successful push to `main` rebuilt and published an image automatically under `:master`; its image build was separate from the image used by the earlier smoke test. That interim behaviour followed the default-branch rename decision and ended when candidate-based promotion was introduced.

## Deployment and rollback

[Production deployment](decisions/0025-release-and-deployment-responsibilities.md)
requires a separate explicit request from the maintainer. Merging and
promoting an image leave running installations unchanged.

1. Record the running image digest and identify a known working digest for recovery.
2. Deploy the requested image using the installation's local instructions.
3. Check `/health` and the affected functionality.
4. If the deployment fails, restore the known working digest and repeat the
   checks. Record the cause, actions and outcome in the issue.

Keep host-specific commands in local operating notes. Change production tags
only through [candidate promotion](#approve-and-promote).

## Hotfixes

Start a `hotfix/` branch from current `main`, isolate the correction and
add a regression test. Keep planning and review focused on the urgent issue.
Retain traceability, PR checks and the normal candidate and owner approval
steps for a release. Verify the merged fix before closing the issue.

## Definition of done

- [ ] Meet the agreed requirements and acceptance criteria.
- [ ] Complete the required tests and reviews and address their findings.
- [ ] Update affected documentation and decision records.
- [ ] Merge the PR and confirm the checks on the merged revision.
- [ ] Verify any required publication against the approved digest. Include
      production deployment only when explicitly requested.
- [ ] Record deferred items and link follow-up work.
- [ ] Post a closing comment with the outcome, evidence and remaining work,
      then close the issue.
