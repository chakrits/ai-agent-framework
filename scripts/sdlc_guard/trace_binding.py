"""Codex checkout attribution for a local trace store."""

from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import NamedTemporaryFile
from time import monotonic, sleep


_MAX_RECEIPTS = 1024


def _directory(trace_dir: Path) -> Path:
    trace_dir = trace_dir.resolve()
    key = sha256(os.fsencode(str(trace_dir))).hexdigest()[:24]
    return trace_dir.parent / "trace-bindings" / key


@contextmanager
def _locked(directory: Path, session: str):
    directory.mkdir(parents=True, exist_ok=True)
    lock_key = sha256(session.encode()).hexdigest()[0]
    with (directory / f"{lock_key}.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            def acquire():
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            def acquire():
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        deadline = monotonic() + 0.5
        while True:
            try:
                acquire()
                break
            except OSError:
                if monotonic() >= deadline:
                    raise
                sleep(0.01)
        yield  # closing the handle releases the lock


def _git_path(cwd: Path, option: str) -> Path:
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    result = subprocess.run(
        ["git", "-C", str(cwd), "rev-parse", "--path-format=absolute", option],
        env=env, capture_output=True, check=True, timeout=2,
    )
    return Path(os.fsdecode(result.stdout.rstrip(b"\r\n"))).resolve(strict=True)


def _retained_trace(trace_dir: Path, session: str) -> bool:
    return any(trace_dir.glob(f"????-??-??/{session}.jsonl"))


def _identity(checkout: Path) -> list[str | int]:
    git_dir = _git_path(checkout, "--git-dir")
    identity = git_dir.stat()
    return [str(git_dir), identity.st_dev, identity.st_ino]


def _save(path: Path, bindings: dict[str, list[str | int]]) -> None:
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(bindings, stream)
        except Exception:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def register(
    trace_dir: Path, framework_root: Path, session: str, work_item: str, worktree: Path, target: Path | None,
) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", session) or session == "unknown":
        raise ValueError("invalid full session ID")
    if not re.fullmatch(r"(?:INT|PLAN)-[0-9]{3,}", work_item):
        raise ValueError("invalid work item ID")
    trace_dir = trace_dir.resolve()
    if not _retained_trace(trace_dir, session):
        raise ValueError("session is absent from the selected trace store")
    checkout = worktree.resolve(strict=True)
    common = _git_path(framework_root, "--git-common-dir")
    if (_git_path(checkout, "--show-toplevel") != checkout
            or _git_path(checkout, "--git-common-dir") != common
            or _git_path(checkout, "--git-dir") == common
            or not (checkout / ".git").is_file()):
        raise ValueError("expected a linked worktree of the framework repository")
    if work_item.startswith("PLAN-"):
        plans = sorted((checkout / "docs" / "plans").glob(f"{work_item.lower()}-*.md"))
        valid_plan = any(p.is_file() and p.resolve().is_relative_to(checkout) for p in plans)
        if not valid_plan:
            raise ValueError("framework plan is absent or outside the worktree")
    else:
        plan = checkout / "work" / work_item / "plan.md"
        if not plan.is_file() or not plan.resolve().is_relative_to(checkout):
            raise ValueError("work-item plan is absent or outside the worktree")
    roots = [checkout]
    if target is not None:
        target = target.resolve(strict=True)
        runtimes = checkout / "runtimes"
        if (target == runtimes or not target.is_relative_to(runtimes)
                or _git_path(target, "--show-toplevel") != target
                or _git_path(target, "--git-common-dir") == common):
            raise ValueError("target must be a separate Git checkout inside the worktree's runtimes")
        roots.append(target)
    directory = _directory(trace_dir)
    scope = directory / session
    registrations = {str(root): [work_item, *_identity(root)] for root in roots}
    with _locked(directory, session):
        new_scope = not scope.exists()
        scope.mkdir(exist_ok=True)
        path = scope / "checkouts.json"
        bindings = {} if new_scope else json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(bindings, dict):
            raise ValueError("invalid checkout binding state")
        if any(bindings.get(path, record) != record for path, record in registrations.items()):
            raise ValueError("checkout already has a different binding in this session")
        bindings.update(registrations)
        _save(path, bindings)


def apply(trace_dir: Path, event: dict) -> None:
    """Keep legacy attribution for sessions without bindings, and scope all bound ones."""
    sid = str(event.get("session_id") or "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", sid) or sid == "unknown":
        event.pop("work_item", None)
        return
    directory = _directory(trace_dir)
    scope = directory / sid
    try:
        scope.stat()
    except FileNotFoundError:
        return
    except OSError:
        event.pop("work_item", None)
        return

    event.pop("work_item", None)
    hook = event["event"]
    cwd = Path(event.get("cwd", ""))
    tool_id = event.get("tool_use_id")
    if hook not in {"PreToolUse", "PostToolUse"} or not cwd.is_absolute() or not tool_id:
        return
    try:
        checkout = _git_path(cwd, "--show-toplevel")
        identity = _identity(checkout)
        receipt = scope / (sha256(tool_id.encode()).hexdigest() + ".receipt")
        with _locked(directory, event["session_id"]):
            bindings = json.loads((scope / "checkouts.json").read_text(encoding="utf-8"))
            record = bindings.get(str(checkout))
            if not isinstance(record, list) or len(record) != 4 or record[1:] != identity:
                return
            item = record[0]
            if not isinstance(item, str) or not re.fullmatch(r"(?:INT|PLAN)-[0-9]{3,}", item):
                return
            key = json.dumps([str(checkout), item])
            if hook == "PreToolUse":
                if sum(1 for _ in scope.glob("*.receipt")) >= _MAX_RECEIPTS:
                    return
                with receipt.open("x", encoding="utf-8") as stream:
                    stream.write(key)
            else:
                if receipt.read_text(encoding="utf-8") != key:
                    return
                receipt.unlink()
            event["work_item"] = item
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return


def cleanup(trace_dir: Path, cutoff: float) -> None:
    directory = _directory(trace_dir)
    if not directory.is_dir():
        return
    for scope in directory.iterdir():
        if not scope.is_dir() or scope.is_symlink():
            continue
        try:
            with _locked(directory, scope.name):
                if scope.stat().st_mtime < cutoff and not _retained_trace(trace_dir, scope.name):
                    shutil.rmtree(scope)
                    continue
                for receipt in scope.glob("*.receipt"):
                    if receipt.stat().st_mtime < cutoff:
                        receipt.unlink()
        except OSError:
            continue
