#!/usr/bin/env bash
# Shared by the unprivileged PR check and the publisher before registry login.
set -euo pipefail

archive=${1:?Expected an image archive}
tag=${2:?Expected a local image tag}
identity=(--image-id "$IMAGE_ID" --build-id "$BUILD_ID" --source "$SOURCE_SHA" --pipeline "$PIPELINE_BLOB")
python3 ci/release_policy.py check-handoff --archive "$archive" --checksum "$CHECKSUM" "${identity[@]}"
docker load -i "$archive"
docker image inspect "$tag" | python3 ci/release_policy.py check-image "${identity[@]}"
