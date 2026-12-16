"""Capture bounded document metadata for a PLAN-019 governance snapshot."""

import hashlib
import os
import re
import stat
import subprocess
from pathlib import Path, PurePosixPath

GOVERNANCE_FILES = (
    "AGENTS.md",
    "docs/operating-model/constitution.md",
    "docs/workflow/dynamic-routing.md",
    "orchestrator/core/router.py",
    "scripts/sdlc_guard/policy.json",
)
MAX_FILES = 16
MAX_FILE_BYTES = 256 * 1024
MAX_TOTAL_BYTES = 1024 * 1024
WORK_ID = re.compile(r"(?:PLAN|INT)-[0-9]{3,}")
GIT_OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")


def _allowed_artifact(name: str, work_id: str) -> bool:
    if not name or len(name) > 192 or not re.fullmatch(r"[A-Za-z0-9._/-]+", name):
        return False
    parts = name.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return False
    if work_id.startswith("PLAN-"):
        return (
            len(parts) == 3
            and parts[:2] == ["docs", "plans"]
            and re.fullmatch(work_id.lower() + r"-[a-z0-9-]+\.md", parts[2]) is not None
        )
    return parts[:-1] == ["work", work_id] and parts[-1] in {"intent.md", "spec.md", "plan.md"}


def _git(root: Path, *args: str) -> bytes:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            check=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("Git metadata unavailable for governance snapshot") from exc
    return result.stdout.rstrip(b"\r\n")


def _read_document(root: Path, name: str, remaining: int) -> bytes:
    parts = PurePosixPath(name).parts
    path = root
    for part in parts[:-1]:
        path = path / part
        if path.is_symlink() or not path.is_dir():
            raise ValueError("governance document parent must be a regular directory")

    path = path / parts[-1]
    try:
        before = path.lstat()
        if path.resolve(strict=True) != path or not stat.S_ISREG(before.st_mode):
            raise ValueError("governance document must be a regular file inside the checkout")
        limit = min(MAX_FILE_BYTES, remaining)
        if before.st_size > limit:
            raise ValueError("governance snapshot exceeds its byte limit")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        flags |= getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
                raise ValueError("governance document changed while opening")
            contents = stream.read(limit + 1)
            after = os.fstat(stream.fileno())
        if len(contents) > limit:
            raise ValueError("governance snapshot exceeds its byte limit")
        if (
            opened.st_size != len(contents)
            or opened.st_mtime_ns != after.st_mtime_ns
            or opened.st_ctime_ns != after.st_ctime_ns
            or not os.path.samestat(after, path.lstat())
            or path.resolve(strict=True) != path
        ):
            raise ValueError("governance document changed while reading")
        contents.decode("utf-8")
        if b"\0" in contents:
            raise ValueError("governance snapshot accepts UTF-8 text only")
        return contents
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError("governance document unavailable or invalid UTF-8") from exc


def capture_documents(root: Path, work_id: str, artifacts: list[str]) -> dict:
    """Return HEAD and document hashes. Status compares exact bytes against HEAD."""
    if not WORK_ID.fullmatch(work_id):
        raise ValueError("invalid work ID")
    if not artifacts or len(artifacts) > MAX_FILES - len(GOVERNANCE_FILES):
        raise ValueError("select at least one artifact within the snapshot file limit")
    if len(set(artifacts)) != len(artifacts) or not all(
        _allowed_artifact(name, work_id) for name in artifacts
    ):
        raise ValueError("invalid or duplicate governance artifact")

    root = root.resolve()
    actual_root = Path(os.fsdecode(_git(root, "rev-parse", "--show-toplevel"))).resolve()
    if actual_root != root:
        raise ValueError("governance snapshot requires the Git checkout root")
    head = _git(root, "rev-parse", "--verify", "HEAD").decode("ascii")
    if not GIT_OID.fullmatch(head):
        raise ValueError("Git HEAD is not a full object ID")

    documents = []
    remaining = MAX_TOTAL_BYTES
    for name in (*GOVERNANCE_FILES, *sorted(artifacts)):
        contents = _read_document(root, name, remaining)
        remaining -= len(contents)

        entry = _git(root, "ls-tree", "--full-tree", head, "--", name)
        blob = None
        if entry:
            mode, kind, object_id = entry.partition(b"\t")[0].decode("ascii").split()
            if mode not in {"100644", "100755"} or kind != "blob" or not GIT_OID.fullmatch(object_id):
                raise ValueError("governance reference in Git must be a regular file")
            blob = object_id
        algorithm = "sha256" if len(head) == 64 else "sha1"
        git_header = f"blob {len(contents)}\0".encode("ascii")
        exact_blob = hashlib.new(algorithm, git_header + contents, usedforsecurity=False).hexdigest()
        documents.append({
            "path": name,
            "sha256": hashlib.sha256(contents).hexdigest(),
            "git_blob": blob,
            "status": "untracked" if blob is None else "clean" if blob == exact_blob else "dirty",
        })

    if _git(root, "rev-parse", "--verify", "HEAD").decode("ascii") != head:
        raise ValueError("Git HEAD changed while capturing governance documents")
    return {"version": 1, "head": head, "documents": documents}
