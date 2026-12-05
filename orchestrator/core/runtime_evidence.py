"""Verify checkout identity and smoke evidence using Git on a trusted local checkout."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from urllib.request import url2pathname

_FRAMEWORK = Path(__file__).resolve().parents[2]
_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_ITEM = re.compile(r"INT-[0-9]{3,}")
_COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_DIGEST = re.compile(r"[0-9a-f]{64}")
_ORIGIN_KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._% -]*\.git")
_TIMEOUT = 10
_MAX_BYTES = 1024 * 1024


class EvidenceError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON property")
        result[key] = value
    return result


def _read_bytes(path: Path) -> bytes:
    if not path.is_file():
        raise ValueError("Expected a regular file")
    with path.open("rb") as file:
        data = file.read(_MAX_BYTES + 1)
    if not data or len(data) > _MAX_BYTES:
        raise ValueError("File is empty or larger than 1 MiB")
    return data


def _json_object(data: bytes) -> dict[str, Any]:
    obj = json.loads(data, object_pairs_hook=_unique_object)
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object")
    return obj


def _matches(value: Any, pattern: re.Pattern[str]) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _count(value: Any) -> bool:
    return type(value) is int and value >= 0


def _load_records(registry: Path, evidence: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    try:
        catalog = _json_object(_read_bytes(registry))
        record = _json_object(_read_bytes(evidence))
        if set(catalog) != {"version", "runtimes"} or type(catalog["version"]) is not int or catalog["version"] != 1:
            raise ValueError("Invalid registry version or fields")
        runtimes = catalog["runtimes"]
        if not isinstance(runtimes, dict) or not runtimes:
            raise ValueError("Registry requires runtime entries")
        for runtime_id, entry in runtimes.items():
            if (not _matches(runtime_id, _SLUG) or not isinstance(entry, dict)
                or set(entry) != {"origin_key", "work_item_id"}
                or not _matches(entry["origin_key"], _ORIGIN_KEY)
                or not _matches(entry["work_item_id"], _ITEM)):
                raise ValueError("Invalid runtime registry entry")
        if (
            set(record) != {"version", "runtime_id", "commit_sha", "work_item_id", "command_id",
                            "exit_code", "evidence_ref", "evidence_sha256"}
            or type(record["version"]) is not int or record["version"] != 1
            or not _matches(record["runtime_id"], _SLUG)
            or not _matches(record["commit_sha"], _COMMIT)
            or not _matches(record["work_item_id"], _ITEM)
            or not _matches(record["command_id"], _SLUG)
            or not _count(record["exit_code"])
            or not _matches(record["evidence_sha256"], _DIGEST)
            or not isinstance(record["evidence_ref"], str) or not record["evidence_ref"]
        ):
            raise ValueError("Invalid evidence fields")
    except (OSError, RecursionError, ValueError) as exc:
        raise EvidenceError("INVALID_EVIDENCE", "Could not validate registry or evidence JSON") from exc

    runtime = runtimes.get(record["runtime_id"])
    if runtime is None:
        raise EvidenceError("UNKNOWN_RUNTIME", "Runtime is absent from the registry")
    if runtime["work_item_id"] != record["work_item_id"]:
        raise EvidenceError("INVALID_EVIDENCE", "Work item does not match the runtime registry")
    return runtime, record


def _git(path: Path, *args: str) -> str:
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    result = subprocess.run(
        ["git", "-C", str(path), "-c", "core.fsmonitor=false",
         "-c", "core.untrackedCache=false", *args],
        capture_output=True, check=True, timeout=_TIMEOUT, env=env,
    )
    return os.fsdecode(result.stdout).rstrip("\r\n")


def _check_checkout(
    framework: Path, checkout: Path, origin_root: Path, origin_key: str, commit: str
) -> None:
    try:
        app_root = checkout.resolve(strict=True)
        runtime_root = (framework / "runtimes").resolve(strict=True)
        if not runtime_root.is_relative_to(framework) or not app_root.is_relative_to(runtime_root):
            raise ValueError("Checkout is outside the workspace runtime directory")
        if app_root in (framework, runtime_root):
            raise ValueError("Checkout must identify a child app")
        top_level = Path(_git(app_root, "rev-parse", "--show-toplevel")).resolve(strict=True)
        if top_level != app_root:
            raise ValueError("Checkout must be the root of an independent Git repository")
        common_dir_args = ("rev-parse", "--path-format=absolute", "--git-common-dir")
        framework_git_dir = Path(_git(framework, *common_dir_args)).resolve(strict=True)
        app_git_dir = Path(_git(app_root, *common_dir_args)).resolve(strict=True)
        if framework_git_dir == app_git_dir:
            raise ValueError("Checkout must not share the framework Git repository")

        declared_root = origin_root.resolve(strict=True)
        if declared_root.is_relative_to(framework):
            raise ValueError("Local origin root must be outside the framework checkout")
        expected_origin = (declared_root / origin_key).resolve(strict=True)
        if not expected_origin.is_relative_to(declared_root):
            raise ValueError("Registered origin is outside the approved local origin root")
        raw_urls = _git(app_root, "config", "--includes", "--null", "--get-all", "remote.origin.url")
        urls = raw_urls.split("\0")
        if len(urls) != 2 or urls[-1] or any(char.isspace() or ord(char) < 32 for char in urls[0]):
            raise ValueError("Checkout must have exactly one origin URL")
        uri = urlsplit(urls[0])
        if uri.scheme != "file" or uri.netloc or uri.query or uri.fragment or not uri.path:
            raise ValueError("Expected a local file URI")
        decoded = url2pathname(uri.path)
        if decoded.replace("\\", "/").startswith("//"):
            raise ValueError("Origin must be a local path without a network or device prefix")
        origin_path = Path(decoded)
        if os.name == "nt" and not re.fullmatch(r"[A-Za-z]:", origin_path.drive):
            raise ValueError("Origin must use a local Windows drive")
        if not origin_path.is_absolute() or origin_path.resolve(strict=True) != expected_origin:
            raise ValueError("Checkout origin does not match the registered bare repository")
        if _git(expected_origin, "rev-parse", "--is-bare-repository") != "true":
            raise ValueError("Registered local origin must be a bare Git repository")
        if _git(app_root, "rev-parse", "--verify", "HEAD") != commit:
            raise ValueError("Checkout HEAD does not match the evidence")
        if _git(app_root, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"):
            raise ValueError("Checkout contains uncommitted changes")
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        message = str(exc) if type(exc) is ValueError else "Could not verify the local Git checkout"
        raise EvidenceError("CHECKOUT_MISMATCH", message) from exc


def _check_report(work_item: Path, record: dict[str, Any]) -> None:
    try:
        evidence_root = (work_item / "evidence").resolve(strict=True)
        ref = Path(record["evidence_ref"])
        if ref.is_absolute() or ref.anchor or ".." in ref.parts:
            raise ValueError("Evidence reference must be relative to the work-item evidence directory")
        artifact = (evidence_root / ref).resolve(strict=True)
        if not evidence_root.is_relative_to(work_item) or not artifact.is_relative_to(evidence_root):
            raise ValueError("Evidence file is outside the authorized work item")
        data = _read_bytes(artifact)
        if hashlib.sha256(data).hexdigest() != record["evidence_sha256"]:
            raise ValueError("Evidence digest does not match")
        report = _json_object(data)
        fields = {"commit_sha", "command_id", "exit_code", "tests_run", "failures", "errors", "skipped"}
        if (set(report) != fields or
            not all(_count(report[key]) for key in ("exit_code", "tests_run", "failures", "errors", "skipped"))):
            raise ValueError("Smoke report fields are invalid")
        if any(report[key] != record[key] for key in ("commit_sha", "command_id", "exit_code")):
            raise ValueError("Smoke report does not match the evidence record")
    except (OSError, RuntimeError, ValueError) as exc:
        message = str(exc) if type(exc) is ValueError else "Could not read the smoke report"
        raise EvidenceError("INVALID_EVIDENCE", message) from exc

    if (report["exit_code"] or not report["tests_run"] or
        any(report[key] for key in ("failures", "errors", "skipped"))):
        raise EvidenceError("VERIFICATION_FAILED", "Report must record at least one test and no failures, errors or skips")


def verify_runtime_evidence(
    framework: Path, registry: Path, evidence: Path, checkout: Path, origin_root: Path
) -> tuple[int, dict[str, Any]]:
    """Verify checkout and artifact integrity. Independent execution occurs outside this command."""
    try:
        framework = framework.resolve(strict=True)
        runtime, record = _load_records(registry, evidence)
        _check_checkout(framework, checkout, origin_root, runtime["origin_key"], record["commit_sha"])
        work_item = (framework / "work" / record["work_item_id"]).resolve(strict=True)
        if work_item != framework / "work" / record["work_item_id"]:
            raise EvidenceError("INVALID_EVIDENCE", "Work item must use its canonical framework path")
        for name in ("intent.md", "spec.md", "test-report.md", "tasks.json"):
            artifact = work_item / name
            if artifact.resolve(strict=True) != artifact:
                raise EvidenceError("INVALID_EVIDENCE", "Work-item artifacts must use their canonical paths")
        tasks = _json_object(_read_bytes(work_item / "tasks.json"))
        if tasks.get("intent_ref") != record["work_item_id"]:
            raise EvidenceError("INVALID_EVIDENCE", "Work-item tasks identify a different intent")
        validation = subprocess.run(
            [sys.executable, "-B", str(_FRAMEWORK / "scripts" / "validate_work_item.py"), str(work_item)],
            capture_output=True, check=False, timeout=_TIMEOUT,
        )
        if validation.returncode:
            raise EvidenceError("INVALID_EVIDENCE", "Work item did not pass traceability validation")
        _check_report(work_item, record)
    except EvidenceError as exc:
        return 2, {"error": exc.code, "message": str(exc)}
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        return 2, {"error": "INVALID_EVIDENCE", "message": "Could not read or validate the framework work item"}

    return 0, {
        "checkout_verified": True,
        "evidence_integrity_verified": True,
        "runtime_id": record["runtime_id"],
        "commit_sha": record["commit_sha"],
        "work_item_id": record["work_item_id"],
    }
