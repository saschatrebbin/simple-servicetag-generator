#!/usr/bin/env bash
# Fetch the digest of the top-level registry manifest, not a platform or config digest.
registry_digest() {
  docker buildx imagetools inspect "$1" --format '{{json .Manifest}}' |
    python3 -c 'import json,sys; print(json.load(sys.stdin)["digest"])'
}
