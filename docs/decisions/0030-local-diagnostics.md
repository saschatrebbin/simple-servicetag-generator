# Run installation diagnostics locally and keep HTTP health separate

- **Status:** Valid
- **Status date:** 2026-12-21
- **Decision date:** 2026-12-21
- **Decided by:** Sascha Trebbin (maintainer)
- **Related issue:** [#33](https://github.com/saschatrebbin/simple-servicetag-generator/issues/33) and [implementation #52](https://github.com/saschatrebbin/simple-servicetag-generator/issues/52)

## Context and question

An operator needs to check a particular installation, including the case where a missing resource prevents the service from starting. How should the operator initiate those checks and see the results?

## Options considered

- **A. Keep only the test suite and health checks.** Rejected because CI cannot inspect the files and configuration of a specific installation.
- **B. Extend `/health`.** Rejected because polling would repeatedly execute additional work, change the existing contract and expose operational information.
- **C. Add a dedicated HTTP path.** Rejected for now. Calling a path internal provides no access control. Network restrictions, authentication and abuse protection would add operational responsibilities without a demonstrated need for remote access.
- **D. Provide a local command.** Chosen because an operator with access to the project or container can run checks on demand even without a listening web server.

## Decision

Run the six fixed checks in a separate Python process. Use existing local permissions, the same production functions and the installed resources. Provide English text and JSON, predictable exit codes and fixed error messages. Keep the health contract unchanged. No diagnostic HTTP route, scheduled task, stored results or additional credentials are introduced.

## Rationale

Loading dependencies only for the checks that need them keeps independent evidence available after failures. Reusing the production code avoids implementing another generator or a different definition of a valid word list.

## Consequences

The report describes the diagnostic process and its environment at invocation. A healthy result cannot prove reachability, the state of a running worker, browser rendering or clipboard behaviour. Continue running HTTP smoke tests and manual acceptance. Treat skipped requested checks as unsuccessful. Reconsider remote diagnostics only if a concrete operational need justifies a new access model.

## Relationship to previous decisions

Extends the [shared modules](0019-v2-modules.md) and uses [word list validation](0027-word-list-storage.md) from [#17](https://github.com/saschatrebbin/simple-servicetag-generator/issues/17). The [release and deployment decision](0025-release-and-deployment-responsibilities.md) remains in force.

## Additional references

[Local diagnostics](../runbooks/local-diagnostics.md) · [Project workflows](../workflows.md) · [#26](https://github.com/saschatrebbin/simple-servicetag-generator/issues/26)
