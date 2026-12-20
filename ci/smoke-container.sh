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
curl --fail --silent 'http://127.0.0.1:3000/api/v2/identifier.json' | python3 -c 'import json, sys; data = json.load(sys.stdin); assert len(data["data"]) == 1; assert data["data"][0]["long"] and data["data"][0]["short"]'
curl --fail --silent 'http://127.0.0.1:3000/api/v2/nanoid.html?prefix=%3Cb%3E' | python3 -c 'import sys; page = sys.stdin.read(); assert "&lt;b&gt;" in page and "<b>" not in page'
curl --fail --silent 'http://127.0.0.1:3000/api/v2/identifier.html' | python3 -c 'import sys; page = sys.stdin.read(); assert "identifier-list" in page and "clipboard" in page'
curl --fail --silent 'http://127.0.0.1:3000/api/v2/password.html?words=2&numbers=0&separator=%3C' | python3 -c 'import sys; page = sys.stdin.read(); assert "Generated Password" in page and "&lt;" in page'

curl --fail --silent 'http://127.0.0.1:3000/v2/password.json?count=2' | python3 -c 'import json, sys; batch = json.load(sys.stdin); assert batch["meta"]["count"] == 2 and len({item["password"] for item in batch["data"]}) == 2'
curl --fail --silent 'http://127.0.0.1:3000/v2/nanoid.csv?prefix=A%2CB' | python3 -c 'import csv, sys; header, row = csv.reader(sys.stdin); assert header == ["id"] and len(row) == 1 and row[0].startswith("A,B")'
