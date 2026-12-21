#!/usr/bin/env bash
set -euo pipefail

image=${1:?Pass the image reference to test}
# Check the installed files in fresh containers without a running HTTP service.
docker run --rm --network none "$image" python diagnostics.py
docker run --rm --network none "$image" python diagnostics.py --json | python3 -c '
import json, sys
report = json.load(sys.stdin)
assert report["status"] == "healthy"
assert [check["name"] for check in report["checks"]] == [
    "runtime", "configuration", "help", "templates", "wordlists", "generators"
]
assert all(check["status"] == "ok" for check in report["checks"])
'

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

curl --fail --silent 'http://127.0.0.1:3000/v2/password.json?count=2' | python3 -c 'import json, sys; batch = json.load(sys.stdin); assert batch["meta"]["wordlist"] == "international" and batch["meta"]["wordlist_size"] == 26 and batch["meta"]["count"] == 2 and len({item["password"] for item in batch["data"]}) == 2'
curl --fail --silent 'http://127.0.0.1:3000/v2/nanoid.csv?prefix=A%2CB' | python3 -c 'import csv, sys; header, row = csv.reader(sys.stdin); assert header == ["id"] and len(row) == 1 and row[0].startswith("A,B")'

# Validate the shipped resources independently of the server's working directory.
docker exec -w / "$name" python -c 'import sys; sys.path.insert(0, "/code"); import wordlists; assert len(wordlists.get_wordlist("international").entries) == 26'
curl --fail --silent 'http://127.0.0.1:3000/api/v2/identifier.json?wordlist=INTERNATIONAL' | python3 -c 'import json, sys; meta = json.load(sys.stdin)["meta"]; assert (meta["wordlist"], meta["wordlist_size"]) == ("international", 26)'
curl --silent --show-error --write-out '\n%{http_code}' 'http://127.0.0.1:3000/v2/password.json?wordlist=unknown' | python3 -c '
import json, sys
body, status = sys.stdin.read().rsplit("\n", 1)
assert status == "400"
error = json.loads(body)["error"]
assert (error["code"], error["parameter"]) == ("invalid_parameter", "wordlist")
'
curl --fail --silent 'http://127.0.0.1:3000/v2/identifier.json?wordlist=din5009-2022&words=1&numbers=0&count=30' | python3 -c '
import json, sys
result = json.load(sys.stdin)
assert (result["meta"]["wordlist"], result["meta"]["wordlist_size"]) == ("din5009-2022", 30)
pairs = {item["short"]: item["long"] for item in result["data"]}
assert len(pairs) == 30 and pairs["ẞ"] == "Eszett" and pairs["Ä"] == "Umlaut Aachen"
'
curl --fail --silent 'http://127.0.0.1:3000/v2/password.json?wordlist=din5009-2022-ascii&words=1&numbers=0&count=26' | python3 -c '
import json, sys
result = json.load(sys.stdin)
assert (result["meta"]["wordlist"], result["meta"]["wordlist_size"]) == ("din5009-2022-ascii", 26)
words = {item["password"] for item in result["data"]}
assert len(words) == 26 and "Muenchen" in words and all(w.isascii() for w in words)
'

catalog=http://127.0.0.1:3000/v2/wordlists
curl --fail --silent "$catalog" | python3 -c '
import json, sys
data = json.load(sys.stdin)
assert data["meta"] == {"count": 3, "default": "international"}
assert [row["size"] for row in data["data"]] == [26, 30, 26]
'
for id in international din5009-2022 din5009-2022-ascii; do
  curl --fail --silent "$catalog/$id" | python3 -c '
import json, sys
result = json.load(sys.stdin)
name = sys.argv[1]
assert result["meta"]["id"] == name
assert len(result["data"]) == (30 if name == "din5009-2022" else 26)
if name.endswith("-ascii"):
    assert all(v.isascii() for row in result["data"] for v in row.values())
' "$id"
done
curl --fail --silent "$catalog.html" | python3 -c 'import sys; assert "/v2/wordlists/international.html" in sys.stdin.read()'
curl --fail --silent "$catalog/international.html" | python3 -c 'import sys; assert "Juliett" in sys.stdin.read()'
curl --fail --silent "$catalog/din5009-2022.csv" | python3 -c '
import csv, sys
header, *rows = csv.reader(sys.stdin)
assert header == ["symbol", "word"] and len(rows) == 30
'
test "$(curl --silent --show-error --output /dev/null --write-out '%{http_code}' "$catalog/unknown")" = 404
