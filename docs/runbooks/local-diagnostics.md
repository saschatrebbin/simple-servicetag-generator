# Check an installation locally

Run the command when troubleshooting a deployment, checking an image or validating a local installation. Use a trusted checkout or image and the same Python environment and application settings as the service. The command executes application code and templates with your current permissions. It needs no running server, database, network connection or Node.js.

## Run the checks

From the repository root with the project's Python environment active, choose one of these invocations.

```bash
python app/diagnostics.py
python app/diagnostics.py --json
python app/diagnostics.py --check templates
python app/diagnostics.py --check wordlists --json
python app/diagnostics.py --help
```

For a running Compose service named `app`, select the intended Compose project and file first. Use `-T` for machine-readable output.

```bash
docker compose exec -T app python diagnostics.py
docker compose exec -T app python diagnostics.py --json
```

If the service cannot stay up, set `IMAGE` to the exact image reference and run a disposable container. This checks the image defaults. Reproduce relevant mounts and settings separately if the failure depends on them.

```bash
docker run --rm --network none "$IMAGE" python diagnostics.py --json
```

## Interpret the report

By default all six groups run in the order below. Use `--check` once to select a single group. Only selected groups appear in the report.

| Group | Check | If unsuccessful |
| --- | --- | --- |
| `runtime` | Reads and compiles the service entry point without registering routes. Checks Bottle and shared application modules. Word list data errors are reported separately. | Verify the interpreter, pinned requirements and complete application files. |
| `configuration` | Uses the service's debug parser. Checks for a nonempty host without whitespace, paths or an appended port. Accepts bare IPv6 literals. Requires a decimal port from 1 to 65535. | Check `APP_DEBUG`, `APP_IP` and `APP_PORT` privately. This checks plausibility only and never binds the port. |
| `help` | Reads the installed UTF-8 JSON with the service validator and checks for all required entries including the catalogue help. | Restore the matching `api-help.json` and verify read access. |
| `templates` | Renders both catalogue pages, both help pages, the error page and all three result pages with sample data, including shared partials. | Verify Bottle and the complete templates directory. |
| `wordlists` | Runs startup validation of the bundled resources, default list and ASCII derivation. Compares catalogue metadata and ordered pairs with the registry. | Check for missing, mixed-version or malformed files. Restore trusted resources. |
| `generators` | Generates small batches, checks password structure, paired identifier forms, Nano ID length and alphabet, and distinct values. | Resolve runtime or word list failures first. Run the generator regression tests on the same revision. |

Text shows each group and the overall status. For example, `--check wordlists` on a healthy installation prints the following.

```text
wordlists: ok
Status: healthy
```

Adding `--json` produces one JSON object on standard output.

```json
{"status": "healthy", "checks": [{"name": "wordlists", "status": "ok"}]}
```

- **Exit 0** means all selected checks returned `ok` and the report is `healthy`. Asking for `--help` also exits successfully without running checks.
- **Exit 1** means `unhealthy`. A `failed` check detected an error. A `skipped` check could not run because a prerequisite was unavailable. Both may include a short `message`. For example, a broken word list causes the generator check to be skipped. Run the full command if a single group is skipped.
- **Exit 2** means invalid arguments. Check the usage on stderr. No JSON report is produced for invalid commands.

Read the process exit code before running another command. The CLI withholds generated values, environment contents, paths and raw exception details. For support, record the revision or image digest, selected groups, statuses and exit code. Keep raw configuration and any sensitive logs private. If Python or the CLI itself cannot start, troubleshoot the installation before expecting a report.

## Limits

Each invocation uses a fresh process. It cannot inspect the live worker's memory, uptime or counters. Check `/health` separately through the intended network path. The generator checks do not measure randomness quality. Template rendering does not execute JavaScript. Retain the [browser and candidate checks](candidate-acceptance.md) and the [regression suite](../workflows.md#running-tests).
