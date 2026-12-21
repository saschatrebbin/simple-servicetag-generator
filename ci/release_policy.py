"""Validate candidate requests and the inputs to a container promotion.

GitHub events and registry labels are external input. Never interpolate them
into shell commands without validating them here first.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path


BUILD = r"build-([0-9]+)-([0-9]+)"
SHA = r"[0-9a-f]{40}"
CHECKSUM = r"[0-9a-f]{64}"
DIGEST = rf"sha256:{CHECKSUM}"
APPROVAL = re.compile(
    rf"/release-candidate build=({BUILD}) digest=({DIGEST}) head=({SHA})"
)
BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}")

# This list describes the COPY sources of the known Dockerfile. Fail closed on
# a Dockerfile change: review this list before accepting a different recipe.
SUPPORTED_DOCKERFILE_BLOB = "cedfb38393235527d6f22df8d652e93ac35cf42b"
IMAGE_INPUTS = (
    "Dockerfile",
    ".dockerignore",
    "app/requirements.txt",
    "app/simple-servicetag-generator.py",
    "app/app_resources.py",
    "app/generators.py",
    "app/diagnostics.py",
    "app/diagnostic_checks.py",
    "app/validation.py",
    "app/wordlists.py",
    "app/wordlist_catalog.py",
    "app/wordlists",
    "app/errors.py",
    "app/formats.py",
    "app/api-help.json",
    "app/templates",
)
WORKFLOW_PATH = ".github/workflows/build-candidate.yml"


class PolicyError(ValueError):
    """The request is invalid or a release condition is not satisfied."""


def branch_name(value):
    if not isinstance(value, str) or not BRANCH.fullmatch(value):
        raise PolicyError("Expected a plain branch name, such as development or feature/example")
    check = subprocess.run(
        ["git", "check-ref-format", "--branch", value],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
    )
    if check.returncode:
        raise PolicyError("Invalid Git branch name")
    return value


def candidate_request(event_name, event, owner):
    if event_name == "workflow_dispatch":
        return branch_name(event.get("inputs", {}).get("source_ref"))
    if event_name == "issue_comment":
        comment = event.get("comment", {})
        if comment.get("user", {}).get("login", "").casefold() != owner.casefold():
            raise PolicyError("Only the repository owner may request a candidate by comment")
        match = re.fullmatch(r"/build-candidate ref=(\S+)", comment.get("body", "").strip())
        if not match:
            raise PolicyError("Expected exactly: /build-candidate ref=development")
        return branch_name(match.group(1))
    raise PolicyError("Unsupported candidate trigger")


def release_approval(event, comments, owner):
    """Find the latest owner release request made no later than the merge.

    A later owner comment replaces an earlier one without rewriting history.
    The head SHA binds the approval to the exact PR revision at merge time.
    """
    pr = event.get("pull_request", {})
    if not pr.get("merged") or pr.get("base", {}).get("ref") != "main":
        raise PolicyError("Promotion requires a pull request merged into main")
    merged_at = pr.get("merged_at")
    if not merged_at:
        raise PolicyError("Pull request has no merge timestamp")
    owner_comments = [
        c for c in comments
        if c.get("user", {}).get("login", "").casefold() == owner.casefold()
        and c.get("created_at", "")
        and c["created_at"] <= merged_at
        and c.get("body", "").strip().startswith("/release-candidate")
    ]
    if not owner_comments:
        return None
    comment = max(owner_comments, key=lambda c: (c.get("created_at", ""), c.get("id", 0)))
    if comment.get("updated_at", comment["created_at"]) > merged_at:
        raise PolicyError("The release command was edited after the merge")
    match = APPROVAL.fullmatch(comment["body"].strip())
    if not match:
        raise PolicyError("Invalid release command; no production tag was changed")
    build_id, run_id, attempt, digest, head = match.groups()
    if head != pr.get("head", {}).get("sha"):
        raise PolicyError("Release command does not approve the merged PR head")
    return {"build_id": build_id, "run_id": run_id, "attempt": attempt,
            "digest": digest, "approved_head": head}


def validate_run(run, build_id):
    match = re.fullmatch(BUILD, build_id)
    if not match:
        raise PolicyError("Invalid build identifier")
    run_id, attempt = match.groups()
    if (str(run.get("id")) != run_id or str(run.get("run_attempt")) != attempt
            or run.get("status") != "completed" or run.get("conclusion") != "success"
            or run.get("event") not in {"workflow_dispatch", "issue_comment"}
            or run.get("head_branch") != "main"
            or run.get("path", "").split("@", 1)[0] != WORKFLOW_PATH):
        raise PolicyError("The selected candidate workflow attempt did not complete successfully")


def validate_identity(image_id, build_id, source, pipeline):
    match = re.fullmatch(BUILD, build_id)
    if not match or match.groups() != (os.getenv("GITHUB_RUN_ID"), os.getenv("GITHUB_RUN_ATTEMPT")):
        raise PolicyError("Build identifier does not match this workflow attempt")
    if not re.fullmatch(DIGEST, image_id):
        raise PolicyError("Expected a full Docker image ID")
    if not re.fullmatch(SHA, source) or not re.fullmatch(SHA, pipeline):
        raise PolicyError("Expected full source and workflow SHAs")


def validate_archive(archive, checksum):
    if not re.fullmatch(CHECKSUM, checksum):
        raise PolicyError("Expected a SHA-256 archive checksum")
    # Check the transferred bytes before Docker parses the archive.
    with Path(archive).open("rb") as stream:
        digest = hashlib.sha256()
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    if digest.hexdigest() != checksum:
        raise PolicyError("Candidate archive checksum mismatch")


def validate_image(images, image_id, build_id, source, pipeline):
    if not isinstance(images, list) or len(images) != 1 or not isinstance(images[0], dict):
        raise PolicyError("Expected exactly one inspected image")
    if images[0].get("Id") != image_id:
        raise PolicyError("Loaded image ID differs from the tested image")
    config = images[0].get("Config")
    expected = {
        "org.opencontainers.image.revision": source,
        "io.github.servicetag.build": build_id,
        "io.github.servicetag.pipeline": pipeline,
    }
    # The base image can supply unrelated labels.
    labels = config.get("Labels") if isinstance(config, dict) else None
    if not isinstance(labels, dict) or any(labels.get(key) != value for key, value in expected.items()):
        raise PolicyError("Loaded image labels differ from the expected candidate labels")


def git(*args):
    result = subprocess.run(["git", *args], text=True, capture_output=True, check=False)
    if result.returncode:
        raise PolicyError(f"Git could not verify candidate inputs: {result.stderr.strip()}")
    return result.stdout.strip()


def validate_source(source_sha, target_sha, pipeline_blob):
    if not re.fullmatch(SHA, source_sha) or not re.fullmatch(SHA, target_sha):
        raise PolicyError("Image source and main must be full commit SHAs")
    if not re.fullmatch(SHA, pipeline_blob):
        raise PolicyError("Image has no valid candidate-workflow fingerprint")
    if git("rev-parse", f"{source_sha}:Dockerfile") != SUPPORTED_DOCKERFILE_BLOB:
        raise PolicyError("Dockerfile changed: review and update the image-input policy first")
    if git("rev-parse", f"{target_sha}:{WORKFLOW_PATH}") != pipeline_blob:
        raise PolicyError("Candidate build workflow differs from the one on main")
    changed = git("diff", "--name-only", source_sha, target_sha, "--", *IMAGE_INPUTS)
    if changed:
        raise PolicyError(f"Candidate differs from main in image inputs:\n{changed}")


def output(values):
    # All values have been constrained to safe, single-line characters above.
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as f:
        for key, value in values.items():
            f.write(f"{key}={value}\n")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    request = sub.add_parser("candidate-request")
    request.add_argument("--event-name", required=True)
    request.add_argument("--event", required=True)
    request.add_argument("--owner", required=True)
    approval = sub.add_parser("approval")
    approval.add_argument("--event", required=True)
    approval.add_argument("--comments", required=True)
    approval.add_argument("--owner", required=True)
    run = sub.add_parser("check-run")
    run.add_argument("--run", required=True)
    run.add_argument("--build-id", required=True)
    handoff = sub.add_parser("check-handoff")
    handoff.add_argument("--archive", required=True)
    handoff.add_argument("--checksum", required=True)
    image = sub.add_parser("check-image")
    for command in (handoff, image):
        command.add_argument("--image-id", required=True)
        command.add_argument("--build-id", required=True)
        command.add_argument("--source", required=True)
        command.add_argument("--pipeline", required=True)
    source = sub.add_parser("check-source")
    source.add_argument("--source", required=True)
    source.add_argument("--target", required=True)
    source.add_argument("--pipeline", required=True)
    args = parser.parse_args()
    try:
        if args.command == "candidate-request":
            event = json.loads(Path(args.event).read_text(encoding="utf-8"))
            output({"source_ref": candidate_request(args.event_name, event, args.owner)})
        elif args.command == "approval":
            event = json.loads(Path(args.event).read_text(encoding="utf-8"))
            pages = json.loads(Path(args.comments).read_text(encoding="utf-8"))
            comments = [comment for page in pages for comment in page]
            found = release_approval(event, comments, args.owner)
            output({"requested": "true" if found else "false", **(found or {})})
        elif args.command == "check-run":
            validate_run(json.loads(Path(args.run).read_text(encoding="utf-8")), args.build_id)
        elif args.command in ("check-handoff", "check-image"):
            validate_identity(args.image_id, args.build_id, args.source, args.pipeline)
            if args.command == "check-handoff":
                validate_archive(args.archive, args.checksum)
            else:
                validate_image(json.load(sys.stdin), args.image_id, args.build_id, args.source, args.pipeline)
        else:
            validate_source(args.source, args.target, args.pipeline)
    except (PolicyError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"Container release check failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
