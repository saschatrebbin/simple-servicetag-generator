# Test a container candidate before release

Use this procedure between [building and approving a candidate](../workflows.md#approve-and-promote).
Keep hostnames, file paths and access details in the local server inventory. Record
the successful build run, build ID, source revision and registry digest before testing.
The moving candidate tag alone cannot identify the tested image.

## Check the target and update only the candidate

On the Docker host, use a fresh Bash session. Set `PROJECT`, `FILE`, `CANDIDATE`
and `PRODUCTION` from the local inventory (Compose project, absolute Compose path
and the two existing container names). Set `BUILD`, `REVISION` and `DIGEST` from
the workflow summary, including the `sha256:` prefix. This procedure assumes
a running candidate service named `app`. Stop on any mismatch. Compose files may
declare the same project name, so always specify the actual project explicitly.

```bash
set -eu
: "${PROJECT:?}" "${FILE:?}" "${CANDIDATE:?}" "${PRODUCTION:?}"
: "${BUILD:?}" "${REVISION:?}" "${DIGEST:?}"
image=ghcr.io/saschatrebbin/simple-servicetag-generator
candidate_compose() { docker compose -p "$PROJECT" -f "$FILE" "$@"; }
production_state() { docker inspect -f '{{.Id}} {{.State.StartedAt}}' "$PRODUCTION"; }
before=$(production_state)
current=$(docker inspect -f '{{.Id}}' "$CANDIDATE")
test "$current" != "${before%% *}"
test "$(candidate_compose ps -q app)" = "$current"
test "$(candidate_compose config --images)" = "$image:candidate"

docker pull "$image:candidate"
expected=$(docker image inspect -f '{{.Id}}' "$image@$DIGEST")
test "$(docker image inspect -f '{{.Id}}' "$image:candidate")" = "$expected"
test "$(docker image inspect -f '{{index .Config.Labels "io.github.servicetag.build"}}' "$expected")" = "$BUILD"
test "$(docker image inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$expected")" = "$REVISION"

candidate_compose up -d --no-deps --no-build --pull never app
test "$(docker inspect -f '{{.Image}}' "$CANDIDATE")" = "$expected"
test "$(production_state)" = "$before"
```

Check the candidate's internal `/health` on port 3000 from its Docker network.
Allow a short startup delay. If the service stays unhealthy, stop and inspect
the candidate logs. Do not approve a failed or mismatched build.

## Check the running candidate installation

Use the verified candidate container from the previous step. Run all groups together and individually. Each invocation must exit 0. Check that the selected groups report `ok` and the overall status is `healthy` in both formats.

```bash
set -eu
docker exec "$CANDIDATE" python diagnostics.py
docker exec "$CANDIDATE" python diagnostics.py --json
for group in runtime configuration help templates wordlists generators; do
  docker exec "$CANDIDATE" python diagnostics.py --check "$group"
  docker exec "$CANDIDATE" python diagnostics.py --check "$group" --json
done
```

Stop on failure and use the [local diagnostics runbook](local-diagnostics.md). Exercise failure cases only in disposable test copies. Continue with HTTP and browser checks after successful diagnostics.

## Verify the public route

From a client with Python 3, export `BASE` as the candidate HTTPS origin.
Run with normal Python assertions enabled. The check avoids printing generated
values and verifies that the comma in the CSV prefix stays inside one field.

```bash
python3 - <<'PY'
import csv, io, json, os
from urllib.error import HTTPError
from urllib.request import urlopen

base = os.environ["BASE"].rstrip("/")
assert base.startswith("https://")

def read(path):
    with urlopen(base + path, timeout=10) as response:
        assert response.status == 200 and response.url == base + path
        return response.read().decode("utf-8")

assert json.loads(read("/health"))["status"] == "healthy"
assert "/v2/password/help.html" in read("/help.html")
for generator in ("identifier", "password"):
    result = json.loads(read(f"/v2/{generator}.json?count=2"))
    rows = result["data"]
    assert len(rows) == result["meta"]["count"] == 2
    assert rows[0] != rows[1]
    for name, size in (("din5009-2022", 30), ("din5009-2022-ascii", 26)):
        selected = json.loads(read(f"/v2/{generator}.json?wordlist={name}&words=1&numbers=0&count={size}"))
        assert (selected["meta"]["wordlist"], selected["meta"]["wordlist_size"]) == (name, size)
        assert len(selected["data"]) == size
        if size == 26:
            assert all(value.isascii() for row in selected["data"] for value in row.values())
        elif generator == "identifier":
            assert {row["short"] for row in selected["data"]} >= set("ÄÖÜẞ")
    explicit = json.loads(read(f"/api/v2/{generator}.json?wordlist=%20INTERNATIONAL%20"))
    for response in (result, explicit):
        assert response["meta"]["wordlist"] == "international"
        assert response["meta"]["wordlist_size"] == 26
    try:
        read(f"/v2/{generator}.json?wordlist=unknown")
    except HTTPError as error:
        assert error.code == 400
        details = json.load(error)["error"]
        assert (details["code"], details["parameter"]) == ("invalid_parameter", "wordlist")
    else:
        raise AssertionError("Unknown word list accepted")
header, row = csv.reader(io.StringIO(read("/v2/nanoid.csv?prefix=A%2CB")))
assert header == ["id"] and len(row) == 1 and row[0].startswith("A,B")
try:
    read("/")
except HTTPError as error:
    assert error.code == 404
else:
    raise AssertionError("Expected 404 at the root")
print("Candidate HTTP checks passed")
PY
```

## Verify the catalogue

From the repository root at the candidate source revision, with the same HTTPS `BASE`, run the following check. It fetches all 56 representations and compares each complete JSON mapping with both generator pools and the local registry. It prints no generated values.

```bash
PYTHONPATH=app python3 - <<'PY'
import json, os
from urllib.request import urlopen
import wordlists

base = os.environ["BASE"].rstrip("/")
assert base.startswith("https://")

def fetch(path, media="application/json"):
    with urlopen(base + path, timeout=15) as response:
        assert response.status == 200 and response.url == base + path
        assert response.headers.get_content_type() == media
        assert response.headers.get_content_charset() == "utf-8"
        return response.read().decode("utf-8")

formats = {"": "application/json", ".json": "application/json", ".xml": "application/xml",
           ".csv": "text/csv", ".txt": "text/plain", ".text": "text/plain", ".html": "text/html"}
ids = wordlists.available_wordlists()
for prefix in ("/v2/wordlists", "/api/v2/wordlists"):
    for name in ("", *ids):
        path = prefix + ("/" + name if name else "")
        bodies = {ext: fetch(path + ext, media) for ext, media in formats.items()}
        assert all(bodies.values()) and bodies[""] == bodies[".json"]
        assert bodies[".txt"] == bodies[".text"]
        rows = json.loads(bodies[""])["data"]
        if name:
            assert rows == [dict(symbol=e.symbol, word=e.word) for e in wordlists.get_wordlist(name).entries]
        else:
            assert [r["id"] for r in rows] == list(ids)
for name in ids:
    entries = wordlists.get_wordlist(name).entries
    query = f"?wordlist={name}&words=1&numbers=0&count={len(entries)}"
    pairs = json.loads(fetch("/v2/identifier.json" + query))["data"]
    words = json.loads(fetch("/v2/password.json" + query))["data"]
    assert sorted((r["short"], r["long"]) for r in pairs) == sorted((e.symbol, e.word) for e in entries)
    assert sorted(r["password"] for r in words) == sorted(e.word for e in entries)
print("Catalogue checks passed")
PY
```

Open `/v2/wordlists.html` on desktop and a phone. Follow the three detail links, the derived list's source list, the help link and the format links. Check layout, umlauts, ẞ, credits, and saved TXT and CSV files. Verify the HTTP Link headers separately and keep the notices with the downloads.

## Check browser copy controls

On Password and Identifier pages, verify that the displayed list name stays outside both individual and batch clipboard values.

For HTML changes, use the public HTTPS origin on a desktop and a real phone.
Record the device, browser and outcome only. Keep generated values out of
reports and screenshots. A narrow desktop window can help check layout but
does not exercise the phone's clipboard.

1. Open `/v2/password.html`, `/v2/nanoid.html` and `/v2/identifier.html`
   individually and with `?count=3`. Check English headings and counts.
   Paste into a local plain text field. Compare exact characters and spaces.
   Check long, short and both identifier forms separately.
2. Check that **Copy all** only appears for batches. Verify display order,
   one result per line, both identifier forms together and no trailing newline.
3. Check keyboard focus, activation and screen reader feedback. Repeat clicks
   quickly. Only the activated button should show **Copied!** for two seconds.
4. Deny clipboard permission where supported. Verify the manual-copy hint,
   select the text and retry after restoring permission. Disable JavaScript
   and reload. Values should remain selectable with no copy controls.
5. Check long values on both devices, for example `/v2/nanoid.html?length=256`.
   Confirm that wrapping does not add characters to the copied value.
   Record any untested cases explicitly.

## Record acceptance

Open `/help.html` for manual testing. Record the date, test result and owner
decision. Before approval, recheck the running image against the recorded digest
and confirm the PR head is still the tested revision. If either changed, stop
and reconcile the build before proceeding. Follow the [release workflow](../workflows.md#approve-and-promote)
and verify that promotion succeeds for both `:stable` and `:master`.
Updating the running production stack is a separate operation.
