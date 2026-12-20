#!/usr/bin/env bash
set -euo pipefail

image=${1:?Pass the image reference to test}
name=servicetag-ci
docker run -d --name "$name" -p 127.0.0.1:3000:3000 "$image"
trap 'docker logs "$name"; docker rm -f "$name"' EXIT
for attempt in $(seq 1 30); do
  if curl --fail --silent http://127.0.0.1:3000/health > /dev/null; then
    break
  fi
  if [ "$attempt" -eq 30 ]; then
    echo 'Container did not become healthy' >&2
    exit 1
  fi
  sleep 1
done
# Candidate builds run this trusted main-branch check against either side of
# the V2 migration. PR #46 restores the data-only contract after the transition.
curl --fail --silent 'http://127.0.0.1:3000/api/v2/identifier.json' | python3 -c '
import json, sys

payload = json.load(sys.stdin)
assert isinstance(payload, dict)
assert ("data" in payload) != ("identifiers" in payload)
items = payload["data"] if "data" in payload else payload["identifiers"]
assert isinstance(items, list) and len(items) == 1
for key in ("long", "short"):
    assert isinstance(items[0][key], str) and items[0][key]
'
curl --fail --silent 'http://127.0.0.1:3000/api/v2/nanoid.html?prefix=%3Cb%3E' | python3 -c 'import sys; page = sys.stdin.read(); assert "&lt;b&gt;" in page and "<b>" not in page'
curl --fail --silent 'http://127.0.0.1:3000/api/v2/identifier.html' | python3 -c 'import sys; page = sys.stdin.read(); assert "identifier-list" in page and "clipboard" in page'
curl --fail --silent 'http://127.0.0.1:3000/api/v2/password.html?words=2&numbers=0&separator=%3C' | python3 -c 'import sys; page = sys.stdin.read(); assert "Generated Password" in page and "&lt;" in page'
