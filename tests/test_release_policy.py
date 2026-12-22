"""Checks for the release gates, without touching a container registry."""

import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ci import release_policy as policy


OWNER = "saschatrebbin"
HEAD = "a" * 40
DIGEST = "sha256:" + "b" * 64
COMMAND = f"/release-candidate build=build-1234-2 digest={DIGEST} head={HEAD}"


class CandidateRequestTests(unittest.TestCase):
    def test_manual_source_is_a_branch_name(self):
        for name in ("development", "feature/example-2"):
            self.assertEqual(policy.candidate_request(
                "workflow_dispatch", {"inputs": {"source_ref": name}}, OWNER), name)

    def test_comment_requires_owner_and_an_exact_command(self):
        event = {"comment": {"user": {"login": OWNER},
                             "body": "/build-candidate ref=feature/example"}}
        self.assertEqual(policy.candidate_request("issue_comment", event, OWNER), "feature/example")
        event["comment"]["user"]["login"] = "other"
        with self.assertRaises(policy.PolicyError):
            policy.candidate_request("issue_comment", event, OWNER)
        event["comment"]["user"]["login"] = OWNER
        event["comment"]["body"] = "/build-candidate ref=development\nrun something else"
        with self.assertRaises(policy.PolicyError):
            policy.candidate_request("issue_comment", event, OWNER)

    def test_bad_refs_and_shell_metacharacters_are_rejected(self):
        for ref in ("", "-bad", "feature/../main", "feature//x", "main;whoami", "main\nmore", "x.lock"):
            with self.subTest(ref=ref), self.assertRaises(policy.PolicyError):
                policy.branch_name(ref)


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.event = {"pull_request": {"merged": True, "merged_at": "2026-11-29T12:00:00Z",
                                       "base": {"ref": "main"}, "head": {"sha": HEAD}}}
        self.comment = {"id": 1, "user": {"login": OWNER}, "body": COMMAND,
                        "created_at": "2026-11-29T11:00:00Z",
                        "updated_at": "2026-11-29T11:00:00Z"}

    def test_no_owner_approval_means_no_promotion(self):
        self.assertIsNone(policy.release_approval(self.event, [], OWNER))
        other = dict(self.comment, user={"login": "someone-else"})
        self.assertIsNone(policy.release_approval(self.event, [other], OWNER))

    def test_approval_binds_build_digest_attempt_and_head(self):
        approval = policy.release_approval(self.event, [self.comment], OWNER)
        self.assertEqual(approval, {"build_id": "build-1234-2", "run_id": "1234",
                                    "attempt": "2", "digest": DIGEST, "approved_head": HEAD})

    def test_stale_or_malformed_approval_fails(self):
        for body in (COMMAND.replace(HEAD, "c" * 40), COMMAND + " extra",
                     COMMAND.replace(DIGEST, "sha256:bad")):
            with self.subTest(body=body), self.assertRaises(policy.PolicyError):
                policy.release_approval(self.event, [dict(self.comment, body=body)], OWNER)

    def test_later_comment_replaces_earlier_approval_without_editing(self):
        later = dict(self.comment, id=2, body=COMMAND.replace("build-1234-2", "build-5678-1"),
                     created_at="2026-11-29T11:30:00Z", updated_at="2026-11-29T11:30:00Z")
        result = policy.release_approval(self.event, [self.comment, later], OWNER)
        self.assertEqual(result["build_id"], "build-5678-1")

    def test_after_merge_or_edited_after_merge_is_not_approval(self):
        after = dict(self.comment, created_at="2026-11-29T12:00:01Z")
        self.assertIsNone(policy.release_approval(self.event, [after], OWNER))
        edited = dict(self.comment, updated_at="2026-11-29T12:00:01Z")
        with self.assertRaises(policy.PolicyError):
            policy.release_approval(self.event, [edited], OWNER)

    def test_unmerged_or_wrong_base_fails(self):
        for change in ({"merged": False}, {"base": {"ref": "development"}}):
            event = copy.deepcopy(self.event)
            event["pull_request"].update(change)
            with self.assertRaises(policy.PolicyError):
                policy.release_approval(event, [self.comment], OWNER)


class CandidateRunTests(unittest.TestCase):
    def test_only_the_successful_requested_workflow_attempt_is_accepted(self):
        run = {"id": 1234, "run_attempt": 2, "status": "completed", "conclusion": "success",
               "event": "issue_comment", "head_branch": "main",
               "path": policy.WORKFLOW_PATH + "@refs/heads/main"}
        policy.validate_run(run, "build-1234-2")
        for change in ({"conclusion": "failure"}, {"run_attempt": 1},
                       {"path": ".github/workflows/something-else.yml"},
                       {"event": "push"}, {"head_branch": "development"},
                       {"status": "in_progress"}):
            with self.subTest(change=change), self.assertRaises(policy.PolicyError):
                policy.validate_run(dict(run, **change), "build-1234-2")


class CandidateHandoffTests(unittest.TestCase):
    def setUp(self):
        self.pipeline = "c" * 40
        self.identity = {"--image-id": DIGEST, "--build-id": "build-1234-2",
                         "--source": HEAD, "--pipeline": self.pipeline}
        self.labels = {"org.opencontainers.image.revision": HEAD,
                       "io.github.servicetag.build": "build-1234-2",
                       "io.github.servicetag.pipeline": self.pipeline}
        self.image = {"Id": DIGEST, "Config": {"Labels": self.labels}}

    def check_cli(self, command, *args, stdin="", expected=0, override=None):
        identity = self.identity | (override or {})
        flags = [value for pair in identity.items() for value in pair]
        result = subprocess.run(
            [sys.executable, policy.__file__, command, *flags, *args],
            env=dict(os.environ, GITHUB_RUN_ID="1234", GITHUB_RUN_ATTEMPT="2"),
            input=stdin, text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        if expected:
            self.assertIn("Container release check failed", result.stderr)

    def test_archive_must_match_the_build_checksum(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "image.tar"
            archive.write_bytes(b"candidate")
            checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
            args = ["--archive", str(archive), "--checksum"]
            self.check_cli("check-handoff", *args, checksum)
            for invalid in (checksum.upper(), checksum[:-1], checksum + "\n"):
                with self.subTest(invalid=invalid):
                    self.check_cli("check-handoff", *args, invalid, expected=1)
            archive.write_bytes(b"changed")
            self.check_cli("check-handoff", *args, checksum, expected=1)
            archive.unlink()
            self.check_cli("check-handoff", *args, checksum, expected=1)

    def test_invalid_identity_is_rejected_before_loading(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "image.tar"
            archive.touch()
            checksum = hashlib.sha256(b"").hexdigest()
            for flag, value in (("--build-id", "build-1234-1"), ("--build-id", "build-5678-2"),
                                ("--build-id", "build-1234-2\n"), ("--image-id", DIGEST[7:]),
                                ("--image-id", DIGEST.upper()), ("--source", HEAD[:-1]),
                                ("--pipeline", self.pipeline + "\n")):
                with self.subTest(flag=flag, value=value):
                    self.check_cli("check-handoff", "--archive", str(archive), "--checksum",
                                   checksum, override={flag: value}, expected=1)

    def test_inspect_requires_one_matching_image(self):
        self.check_cli("check-image", stdin=json.dumps([self.image]))
        self.check_cli("check-image", stdin="invalid JSON", expected=1)
        for images in (self.image, [], [None], [self.image, self.image],
                       [dict(self.image, Id="sha256:" + "d" * 64)],
                       [dict(self.image, Config=None)], [dict(self.image, Config={})]):
            with self.subTest(images=images), self.assertRaises(policy.PolicyError):
                policy.validate_image(images, DIGEST, "build-1234-2", HEAD, self.pipeline)

    def test_candidate_labels_must_match_exactly(self):
        for key in self.labels:
            with self.subTest(key=key):
                labels = dict(self.labels, **{key: "changed"})
                self.image["Config"]["Labels"] = labels
                self.check_cli("check-image", stdin=json.dumps([self.image]), expected=1)
                del labels[key]
                self.check_cli("check-image", stdin=json.dumps([self.image]), expected=1)

    def test_inherited_labels_are_allowed(self):
        self.labels["org.opencontainers.image.vendor"] = "base image vendor"
        self.check_cli("check-image", stdin=json.dumps([self.image]))


class SourceComparisonTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.old_cwd = Path.cwd()
        os.chdir(self.directory.name)
        self.addCleanup(os.chdir, self.old_cwd)
        self.run_git("init", "-q")
        self.run_git("config", "user.email", "test@example.invalid")
        self.run_git("config", "user.name", "Test")
        self.write("Dockerfile", (Path(__file__).resolve().parents[1] / "Dockerfile").read_text())
        self.write(".dockerignore", "tests/\n")
        self.write(".github/workflows/build-candidate.yml", "name: candidate\n")
        self.write("app/requirements.txt", "bottle\n")
        self.write("app/simple-servicetag-generator.py", "print('source')\n")
        for name in ("app_resources", "wordlist_catalog", "generators", "diagnostics", "diagnostic_checks"):
            self.write(f"app/{name}.py", "# module\n")
        self.write("app/validation.py", "# validation\n")
        self.write("app/wordlists.py", "# word lists\n")
        self.write("app/wordlists/international.json", "{}\n")
        self.write("app/errors.py", "# errors\n")
        self.write("app/formats.py", "# formats\n")
        self.write("app/api-help.json", '{"example": {}}\n')
        self.write("app/templates/page.tpl", "page\n")
        self.source = self.commit("candidate")
        self.pipeline = self.run_git("rev-parse", "HEAD:.github/workflows/build-candidate.yml")

    def write(self, name, content):
        path = Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def run_git(self, *args):
        return subprocess.check_output(["git", *args], text=True).strip()

    def commit(self, message):
        self.run_git("add", ".")
        self.run_git("commit", "-qm", message)
        return self.run_git("rev-parse", "HEAD")

    def test_documentation_and_vendored_development_bottle_do_not_change_image(self):
        self.write("docs/overview.md", "Documentation\n")
        self.write("app/bottle.py", "development copy\n")
        target = self.commit("documentation only")
        policy.validate_source(self.source, target, self.pipeline)

    def test_changed_template_rejects_an_older_candidate(self):
        self.write("app/templates/page.tpl", "new page\n")
        target = self.commit("changed application")
        with self.assertRaises(policy.PolicyError):
            policy.validate_source(self.source, target, self.pipeline)

    def test_changed_help_data_rejects_an_older_candidate(self):
        self.write("app/api-help.json", '{"example": {"summary": "changed"}}\n')
        target = self.commit("changed help data")
        with self.assertRaises(policy.PolicyError):
            policy.validate_source(self.source, target, self.pipeline)

    def test_changed_runtime_input_rejects_an_older_candidate(self):
        for path in ("app/app_resources.py", "app/generators.py",
                     "app/diagnostics.py", "app/diagnostic_checks.py",
                     "app/validation.py", "app/errors.py", "app/formats.py",
                     "app/wordlists.py", "app/wordlists/international.json",
                     "app/wordlists/new.json", "app/wordlist_catalog.py",
                     "app/templates/wordlist_detail.tpl"):
            with self.subTest(path=path):
                source = self.run_git("rev-parse", "HEAD")
                self.write(path, "# changed\n")
                target = self.commit(f"changed {path}")
                with self.assertRaises(policy.PolicyError) as error:
                    policy.validate_source(source, target, self.pipeline)
                self.assertEqual(str(error.exception), f"Candidate differs from main in image inputs:\n{path}")

    def test_changed_build_workflow_rejects_candidate(self):
        self.write(".github/workflows/build-candidate.yml", "name: changed\n")
        target = self.commit("changed builder")
        with self.assertRaises(policy.PolicyError):
            policy.validate_source(self.source, target, self.pipeline)

    def test_new_dockerfile_requires_input_policy_review(self):
        self.write("Dockerfile", "FROM scratch\n")
        source = self.commit("new image recipe")
        with self.assertRaises(policy.PolicyError):
            policy.validate_source(source, source, self.pipeline)


if __name__ == "__main__":
    unittest.main()
