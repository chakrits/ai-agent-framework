from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from orchestrator.core import runtime_evidence
from orchestrator.core.runtime_evidence import verify_runtime_evidence

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_FIXTURE = ROOT / "tests" / "fixtures" / "runtime-evidence" / "registry.json"
EVIDENCE_SCHEMA = ROOT / "docs" / "contracts" / "runtime-evidence.schema.json"
COMMAND_ID = "landing-smoke-v1"


def git(path: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(path), *args], capture_output=True, check=True, text=True
    ).stdout.strip()


class TestRuntimeEvidence(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="runtime evidence ")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.framework = root / "framework"
        self.framework.mkdir()
        git(self.framework, "init", "--quiet")
        self.checkout = self.framework / "runtimes" / "webapp"
        self.checkout.parent.mkdir()
        self.origins = root / "local origins"
        self.origins.mkdir()
        origin = self.origins / "webapp.git"
        origin.mkdir()
        git(origin, "init", "--bare", "--quiet")
        git(self.checkout.parent, "clone", "--quiet", origin.as_uri(), "webapp")
        html = self.checkout / "index.html"
        html.write_text("<h1>Runtime Pilot</h1>", encoding="utf-8")
        git(self.checkout, "add", "index.html")
        git(self.checkout, "-c", "user.name=Test", "-c", "user.email=test@example.com",
            "-c", "core.hooksPath=" + str(root / "absent-hooks"), "-c", "commit.gpgsign=false",
            "commit", "--quiet", "-m", "test: add fixture")
        self.sha = git(self.checkout, "rev-parse", "HEAD")
        work_item = self.framework / "work" / "INT-002"
        shutil.copytree(ROOT / "work" / "INT-002", work_item, ignore=shutil.ignore_patterns("evidence"))
        self.report = work_item / "evidence" / "landing-smoke.json"
        self.report.parent.mkdir()
        self.registry = self.framework / "registry.json"
        shutil.copyfile(REGISTRY_FIXTURE, self.registry)
        self.evidence = self.framework / "evidence.json"
        self.record = {
            "version": 1, "runtime_id": "webapp", "commit_sha": self.sha,
            "work_item_id": "INT-002", "command_id": COMMAND_ID, "exit_code": 0,
            "evidence_ref": self.report.name,
        }
        self.report_data = {
            "commit_sha": self.sha, "command_id": COMMAND_ID, "exit_code": 0,
            "tests_run": 1, "failures": 0, "errors": 0, "skipped": 0,
        }
        self.write_evidence()

    def write_evidence(self) -> None:
        self.report.write_text(json.dumps(self.report_data), encoding="utf-8")
        self.record["evidence_sha256"] = hashlib.sha256(self.report.read_bytes()).hexdigest()
        self.evidence.write_text(json.dumps(self.record), encoding="utf-8")

    def verify(self, checkout: Path | None = None) -> tuple[int, dict]:
        return verify_runtime_evidence(
            self.framework, self.registry, self.evidence, checkout or self.checkout, self.origins
        )

    def assert_error(self, expected: str, checkout: Path | None = None) -> None:
        status, result = self.verify(checkout)
        self.assertEqual(status, 2, result)
        self.assertEqual(result["error"], expected)

    def test_verified_evidence(self) -> None:
        status, result = self.verify()
        self.assertEqual(status, 0, result)
        self.assertEqual(result["commit_sha"], self.sha)
        self.assertEqual(result["work_item_id"], "INT-002")
        self.assertIs(result["evidence_integrity_verified"], True)
        self.assertIs(result["checkout_verified"], True)

    def test_evidence_schema_matches_verifier_record_contract(self) -> None:
        schema = json.loads(EVIDENCE_SCHEMA.read_text(encoding="utf-8"))
        properties = {
            "version": {"type": "integer", "const": 1},
            "runtime_id": {"type": "string", "pattern": "^[a-z0-9]+(?:-[a-z0-9]+)*$"},
            "commit_sha": {"type": "string", "pattern": "^(?:[0-9a-f]{40}|[0-9a-f]{64})$"},
            "work_item_id": {"type": "string", "pattern": "^INT-[0-9]{3,}$"},
            "command_id": {"type": "string", "pattern": "^[a-z0-9]+(?:-[a-z0-9]+)*$"},
            "evidence_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
            "exit_code": {"type": "integer", "minimum": 0},
            "evidence_ref": {"type": "string", "minLength": 1},
        }
        self.assertEqual(schema["type"], "object")
        self.assertIs(schema["additionalProperties"], False)
        self.assertCountEqual(schema["required"], properties)
        self.assertEqual(schema["properties"], properties)

        valid_record = json.loads(self.evidence.read_text(encoding="utf-8"))
        self.assertCountEqual(valid_record, schema["required"])
        self.assertEqual(self.verify()[0], 0)

        invalid_records = {
            "missing field": {key: value for key, value in valid_record.items() if key != "evidence_ref"},
            "extra field": dict(valid_record, extra=True),
            "unknown version": dict(valid_record, version=2),
            "invalid runtime ID": dict(valid_record, runtime_id="WebApp"),
            "invalid commit SHA": dict(valid_record, commit_sha="7b7bbfd"),
            "invalid work item ID": dict(valid_record, work_item_id="INT-2"),
            "invalid command ID": dict(valid_record, command_id="Landing smoke"),
            "negative exit code": dict(valid_record, exit_code=-1),
            "boolean exit code": dict(valid_record, exit_code=False),
            "empty evidence reference": dict(valid_record, evidence_ref=""),
            "invalid digest": dict(valid_record, evidence_sha256="f" * 63),
        }
        for scenario, record in invalid_records.items():
            with self.subTest(scenario=scenario):
                self.evidence.write_text(json.dumps(record), encoding="utf-8")
                self.assert_error("INVALID_EVIDENCE")

    def test_queries_git_identity_and_effective_checkout_state(self) -> None:
        with patch.object(runtime_evidence, "_git", wraps=runtime_evidence._git) as query:
            self.assertEqual(self.verify()[0], 0)

        app = self.checkout.resolve()
        framework = self.framework.resolve()
        commands = [call.args for call in query.call_args_list]
        for folder in (framework, app):
            self.assertIn((folder, "rev-parse", "--path-format=absolute", "--git-common-dir"), commands)
        self.assertIn((app, "config", "--includes", "--null", "--get-all", "remote.origin.url"), commands)
        self.assertIn((app, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"), commands)

    def test_invalid_json_and_duplicate_runtime_key(self) -> None:
        for bad in ("", "{", '{"version":1,"runtimes":{"webapp":{},"webapp":{}}}'):
            with self.subTest(data=bad):
                self.registry.write_text(bad, encoding="utf-8")
                self.assert_error("INVALID_EVIDENCE")

    def test_wrong_work_item_and_unknown_runtime(self) -> None:
        self.record["work_item_id"] = "INT-003"
        self.write_evidence()
        self.assert_error("INVALID_EVIDENCE")
        self.record["runtime_id"] = "missing"
        self.write_evidence()
        self.assert_error("UNKNOWN_RUNTIME")

    def test_work_item_artifacts_identify_another_intent(self) -> None:
        tasks = self.report.parent.parent / "tasks.json"
        data = json.loads(tasks.read_text(encoding="utf-8"))
        data["intent_ref"] = "INT-003"
        tasks.write_text(json.dumps(data), encoding="utf-8")
        self.assert_error("INVALID_EVIDENCE")

    def test_artifact_missing_empty_modified_or_outside_root(self) -> None:
        for case in ("missing", "empty", "modified", "outside"):
            with self.subTest(case=case):
                self.record["evidence_ref"] = self.report.name
                self.write_evidence()
                if case == "missing":
                    self.report.unlink()
                elif case == "empty":
                    self.report.write_bytes(b"")
                elif case == "modified":
                    self.report.write_bytes(b"changed")
                else:
                    self.record["evidence_ref"] = "../intent.md"
                    self.write_evidence()
                self.assert_error("INVALID_EVIDENCE")

    def test_report_mismatch_and_result_must_have_passing_tests(self) -> None:
        for field, value, error in (
            ("command_id", "other", "INVALID_EVIDENCE"),
            ("commit_sha", "f" * 40, "INVALID_EVIDENCE"),
            ("tests_run", 0, "VERIFICATION_FAILED"),
            ("skipped", 1, "VERIFICATION_FAILED"),
            ("failures", 1, "VERIFICATION_FAILED"),
            ("errors", 1, "VERIFICATION_FAILED"),
        ):
            with self.subTest(field=field):
                original = self.report_data[field]
                self.report_data[field] = value
                self.write_evidence()
                self.assert_error(error)
                self.report_data[field] = original

    def test_rejects_fallback_to_framework_git_root(self) -> None:
        candidate = self.checkout.parent / "not-a-repo"
        candidate.mkdir()
        (candidate / "index.html").write_text("<h1>Example</h1>", encoding="utf-8")
        self.assert_error("CHECKOUT_MISMATCH", candidate)

    def test_rejects_origin_errors(self) -> None:
        uri = (self.origins / "webapp.git").as_uri()
        for other in ((self.origins.parent / "webapp.git").as_uri(),
                      (self.origins / "other.git").as_uri()):
            git(self.checkout, "remote", "set-url", "origin", other)
            self.assert_error("CHECKOUT_MISMATCH")
        git(self.checkout, "config", "--add", "remote.origin.url", uri)
        self.assert_error("CHECKOUT_MISMATCH")
        git(self.checkout, "config", "--replace-all", "remote.origin.url", uri)
        git(self.checkout, "config", "--add", "remote.origin.url", "")
        self.assert_error("CHECKOUT_MISMATCH")
        git(self.checkout, "remote", "remove", "origin")
        self.assert_error("CHECKOUT_MISMATCH")

    def test_rejects_network_or_device_path_in_hostless_file_uri(self) -> None:
        for uri in ("file:////example.invalid/share/webapp.git",
                    "file:///%5C%5C.%5Cdevice%5Cwebapp.git"):
            with self.subTest(uri=uri):
                git(self.checkout, "remote", "set-url", "origin", uri)
                self.assert_error("CHECKOUT_MISMATCH")

    def test_origin_uri_decodes_percent_encoding_once(self) -> None:
        new_origin = self.origins / "webapp%20.git"
        (self.origins / "webapp.git").rename(new_origin)
        git(self.checkout, "remote", "set-url", "origin", new_origin.as_uri())
        registry = json.loads(self.registry.read_text(encoding="utf-8"))
        registry["runtimes"]["webapp"]["origin_key"] = new_origin.name
        self.registry.write_text(json.dumps(registry), encoding="utf-8")
        self.assertEqual(self.verify()[0], 0)

    def test_rejects_dirty_checkout_and_sha_mismatch(self) -> None:
        scratch = self.checkout / "untracked.txt"
        scratch.touch()
        self.assert_error("CHECKOUT_MISMATCH")
        scratch.unlink()
        self.record["commit_sha"] = "f" * 40
        self.report_data["commit_sha"] = "f" * 40
        self.write_evidence()
        self.assert_error("CHECKOUT_MISMATCH")

    def test_git_timeout(self) -> None:
        with patch("orchestrator.core.runtime_evidence.subprocess.run",
                   side_effect=subprocess.TimeoutExpired("git", 10)):
            self.assert_error("CHECKOUT_MISMATCH")

    def test_cli_uses_registered_options(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "orchestrator.cli", "verify-runtime-evidence", "--help"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--local-origin-root", result.stdout)
