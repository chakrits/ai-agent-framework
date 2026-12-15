#!/usr/bin/env python3
"""Single cross-platform entrypoint for SDLC hooks (Claude Code, Codex, git) on Windows/macOS/Linux/WSL.

Usage:
  sdlc_hook.py pretooluse   [--platform claude|codex]   # reads hook JSON on stdin; exit 2 = block
  sdlc_hook.py session-start [--platform claude|codex]  # SessionStart doctor + trace (never blocks)
  sdlc_hook.py context-sync [--platform claude|codex|antigravity]  # state capsule on change (never blocks)
  sdlc_hook.py trace        [--platform claude|codex]   # record any hook event as an agent trace (never blocks)
  sdlc_hook.py traces list|show|summary|export ...      # inspect local traces (scripts/sdlc_trace.py)
  sdlc_hook.py commit-msg FILE                          # Conventional Commits check (git commit-msg hook)
  sdlc_hook.py --version
  sdlc_hook.py doctor [--json] [--strict]
  sdlc_hook.py precommit
  sdlc_hook.py setup
  sdlc_hook.py --check-path PATH | --check-cmd COMMAND | --pre-commit   # legacy flags
"""

# Import isolation (PLAN-011): keep this file's directory off sys.path so that files placed next to it are
# never imported by name. Nothing above this block may import a module that is not already loaded at startup.
import os
import sys

_HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) != os.path.normcase(_HERE)]
sys.dont_write_bytecode = True

import importlib.abc  # noqa: E402
import importlib.util  # noqa: E402


class _SourceOnlyFinder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Serve one package from its own directory, compiling plain .py files from source every time.

    Bytecode caches, source-less files and extension modules in that directory are never loaded.
    """

    def __init__(self, name: str, directory: str) -> None:
        self._name, self._dir = name, directory

    def find_spec(self, fullname, path=None, target=None):  # noqa: ANN001
        if fullname != self._name and not fullname.startswith(self._name + "."):
            return None
        base = os.path.join(self._dir, *fullname.split(".")[1:])
        if fullname == self._name:
            init = os.path.join(base, "__init__.py")
            if os.path.isfile(init):
                return importlib.util.spec_from_file_location(fullname, init, loader=self, submodule_search_locations=[base])
            return None
        # Submodules are plain <name>.py files only: no package directories, no source-less or extension files.
        if fullname.count(".") == 1 and os.path.isfile(base + ".py"):
            return importlib.util.spec_from_file_location(fullname, base + ".py", loader=self)
        return None

    def create_module(self, spec):  # noqa: ANN001
        return None

    def exec_module(self, module) -> None:  # noqa: ANN001
        origin = module.__spec__.origin
        with open(origin, "rb") as fh:
            exec(compile(fh.read(), origin, "exec"), module.__dict__)


def _load_package(name: str, directory: str) -> None:
    """Import a sibling package by path, from source only, without putting its parent on sys.path."""
    if not any(isinstance(f, _SourceOnlyFinder) and f._name == name for f in sys.meta_path):
        sys.meta_path.insert(0, _SourceOnlyFinder(name, directory))
    importlib.import_module(name)


import hashlib
import json
import signal
import subprocess
import threading
import time
from pathlib import Path

TOOL_HOOK_COMMANDS = {"pretooluse", "hook", "--check-path", "--check-cmd"}
ADVISORY_COMMANDS = {"trace", "session-start", "context-sync"}  # these never block, even when healthy


def _guard_unloadable(argv: list[str], exc: BaseException) -> int:
    """Answer for a guard that cannot be imported. Exit code 1 would not block a PreToolUse hook."""
    command = argv[0] if argv else "pretooluse"
    antigravity = ("--platform", "antigravity") in zip(argv, argv[1:])
    message = f"sdlc guard could not be loaded: {exc!r}"
    if command in ADVISORY_COMMANDS:
        print(f"WARNING: {message}", file=sys.stderr)
        if antigravity:
            print("{}")
        return 0
    fail_open = command in TOOL_HOOK_COMMANDS and os.environ.get("SDLC_GUARD_FAIL_OPEN") == "1"
    if fail_open:
        print(f"WARNING: {message} (ignored: SDLC_GUARD_FAIL_OPEN=1)", file=sys.stderr)
    if antigravity and command in TOOL_HOOK_COMMANDS:
        decision = {"decision": "allow"} if fail_open else {"decision": "deny", "reason": f"BLOCKED: {message}"}
        print(json.dumps(decision))
        return 0
    if fail_open:
        return 0
    print(f"BLOCKED: {message}", file=sys.stderr)
    return 2


try:
    _load_package("sdlc_guard", os.path.join(_HERE, "sdlc_guard"))
    from sdlc_guard import agy_adapter, guard, platform_env, route_state, trace, trace_state, version  # noqa: E402
except BaseException as exc:  # noqa: BLE001 - includes SyntaxError and SystemExit raised during import
    if __name__ != "__main__":
        raise
    raise SystemExit(_guard_unloadable(sys.argv[1:], exc))

BLOCK = 2
MAX_PAYLOAD_BYTES = 32 * 1024 * 1024
# PLAN-016 A6. The pre-tool hook answers by this time, whatever the checking does. It must stay below the smallest
# PreToolUse timeout configured for any host (a test reads those files); hosts are not known to deny on their own timeout.
HOOK_DEADLINE_SECONDS = 12.0
_TIME_LEFT_ENV = "SDLC_HOOK_TIME_LEFT"  # set by the supervisor for the checking process, never read from a user
_VERDICT_LINE_MAX = 4 * 1024 * 1024
_DEADLINE_MESSAGE = "BLOCKED: sdlc guard did not finish checking within {seconds:g} seconds, so the action was not allowed."
_NO_VERDICT_MESSAGE = "BLOCKED: sdlc guard produced no verdict, so the action was not allowed."
_WORKER_GRACE_SECONDS = 2  # past the deadline the checking process ends itself (POSIX), whatever the supervisor does


class _PayloadTooLarge(Exception):
    """The PreToolUse payload exceeds what the hook will judge."""


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _read_stdin() -> str:
    if sys.stdin is None or sys.stdin.isatty():
        return ""
    return sys.stdin.buffer.read().decode("utf-8", errors="replace")


def _read_payload() -> bytes:
    """Read a PreToolUse payload of at most MAX_PAYLOAD_BYTES; drain and refuse anything longer."""
    if sys.stdin is None or sys.stdin.isatty():
        return b""
    data = sys.stdin.buffer.read(MAX_PAYLOAD_BYTES + 1)
    if len(data) > MAX_PAYLOAD_BYTES:
        while sys.stdin.buffer.read(65536):
            pass
        raise _PayloadTooLarge
    return data


def _repo_root() -> str:
    return os.environ.get("SDLC_REPO_ROOT") or str(guard.REPO_ROOT)


def _read_stdin_timeout(seconds: float = 2.0) -> str:
    """Read stdin without ever hanging a hook if the parent leaves the pipe open."""
    import threading

    box: list[str] = []
    t = threading.Thread(target=lambda: box.append(_read_stdin()), daemon=True)
    t.start()
    t.join(seconds)
    return box[0] if box else ""


def _trace(payload: dict, platform: str, decision: guard.Decision | None = None) -> None:
    trace.safe_record(
        payload,
        platform=platform,
        repo_root=_repo_root(),
        env=os.environ,
        decision=None
        if decision is None
        else {"allowed": decision.allowed, "reasons": list(decision.reasons), "warnings": list(decision.warnings)},
    )


def _read_head_short(repo_root: str | Path) -> str | None:
    """Read short 8-char HEAD commit SHA directly from .git without spawning git."""
    git = Path(repo_root) / ".git"
    try:
        if git.is_file():
            text = git.read_text(encoding="utf-8").strip()
            if text.startswith("gitdir:"):
                target = Path(text[len("gitdir:") :].strip())
                git = target if target.is_absolute() else Path(repo_root) / target
        head = (git / "HEAD").read_text(encoding="utf-8").strip()
        if not head.startswith("ref: "):
            return head[:8] or None
        ref = head[len("ref: ") :].strip()
        common = git
        commondir_file = git / "commondir"
        if commondir_file.is_file():
            rel_common = Path(commondir_file.read_text(encoding="utf-8").strip())
            common = rel_common if rel_common.is_absolute() else (git / rel_common).resolve()
        loose = common / ref
        if loose.is_file():
            return loose.read_text(encoding="utf-8").strip()[:8] or None
        packed = common / "packed-refs"
        if packed.is_file():
            for line in packed.read_text(encoding="utf-8").splitlines():
                if not line or line.startswith(("#", "^")):
                    continue
                sha, _, ref_name = line.partition(" ")
                if ref_name.strip() == ref:
                    return sha[:8] or None
    except OSError:
        return None
    return None


def _normalize_for_platform(
    payload: dict, platform: str, default_event: str | None = None, *, strict_pretooluse: bool = False
) -> dict:
    if platform == "antigravity":
        return agy_adapter.normalize_payload(payload, default_event=default_event, strict_pretooluse=strict_pretooluse)
    return payload


def _decide(payload: dict, platform: str, deadline_at: float | None = None) -> tuple[dict, guard.Decision]:
    root = _repo_root()
    normalized = _normalize_for_platform(payload, platform, default_event="PreToolUse", strict_pretooluse=True)
    decision = guard.decide(
        guard.parse_event(normalized),
        policy=guard.load_policy(),
        env=os.environ,
        repo_root=root,
        windows_host=platform_env.is_windows_host(),
        is_tracked=guard.git_is_tracked(root),
        deadline_at=deadline_at,
    )
    return normalized, decision


Verdict = tuple[int, str, str]  # exit code, text for stdout, text for stderr


def _render(decision: guard.Decision, platform: str) -> Verdict:
    if platform == "antigravity":
        reason = f"BLOCKED: {decision.reason}" if not decision.allowed else ""
        return 0, agy_adapter.format_pretooluse_decision(decision.allowed, reason) + "\n", ""
    if decision.allowed:
        return 0, "", ""
    return BLOCK, "", f"BLOCKED: {decision.reason}\n"


def _emit(verdict: Verdict) -> int:
    code, out, err = verdict
    if out:
        sys.stdout.write(out)
        sys.stdout.flush()
    if err:
        sys.stderr.write(err)
        sys.stderr.flush()
    return code


def _evaluate(payload: dict, platform: str = "claude", record: bool = False) -> int:
    normalized, decision = _decide(payload, platform)
    if record:
        _trace(normalized, platform, decision)
    return _emit(_render(decision, platform))


def _deny_verdict(msg: str, platform: str) -> Verdict:
    if platform == "antigravity":
        return 0, agy_adapter.format_pretooluse_decision(False, msg) + "\n", ""
    return BLOCK, "", msg + "\n"


def _fail_closed_verdict(exc: BaseException, platform: str) -> Verdict:
    if os.environ.get("SDLC_GUARD_FAIL_OPEN") == "1":
        warning = f"WARNING: sdlc guard error ignored (SDLC_GUARD_FAIL_OPEN=1): {exc!r}\n"
        return 0, (agy_adapter.format_pretooluse_decision(True) + "\n") if platform == "antigravity" else "", warning
    return _deny_verdict(f"BLOCKED: sdlc guard internal error (fail-closed): {exc!r}", platform)


def _fail_closed(exc: BaseException, platform: str = "claude") -> int:
    return _emit(_fail_closed_verdict(exc, platform))


def _deny(msg: str, platform: str) -> int:
    return _emit(_deny_verdict(msg, platform))


def _worker_argv(platform: str) -> list[str]:
    """The checking process, started with the same isolation flag as the launcher."""
    return [sys.executable, "-I", os.path.realpath(__file__), "pretooluse-worker", "--platform", platform]


def _end_tree(proc: subprocess.Popen) -> None:
    """End the checking process and everything it started, without waiting for any of it."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, check=False, timeout=2)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except Exception:  # noqa: BLE001 - the direct child is ended below in any case
        pass
    try:
        proc.kill()
    except Exception:  # noqa: BLE001
        pass


def _parse_verdict(line: bytes) -> Verdict:
    data = json.loads(line.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("verdict is not an object")
    code, out, err = data.get("code"), data.get("stdout"), data.get("stderr")
    if code not in (0, BLOCK) or not isinstance(out, str) or not isinstance(err, str):
        raise ValueError("verdict has the wrong shape")
    return code, out, err


def _supervise(argv: list[str], payload: bytes, seconds: float, platform: str, env: dict | None = None) -> int:
    """Run the checking in a child process and answer for it: its verdict, or a deny when time runs out.

    Only the verdict is waited for. What the child does afterwards (the trace) is given the rest of the time and then
    ended. The deadline deny is the adapter's own and is not an internal error, so SDLC_GUARD_FAIL_OPEN does not apply.
    """
    deadline = time.monotonic() + seconds
    child_env = dict(os.environ if env is None else env)
    child_env[_TIME_LEFT_ENV] = f"{seconds:.3f}"
    options: dict = {"start_new_session": True} if os.name != "nt" else {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
    try:
        proc = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=child_env, **options
        )
    except Exception:  # noqa: BLE001
        return _deny(_NO_VERDICT_MESSAGE, platform)
    box: dict[str, bytes] = {}
    answered = threading.Event()

    def feed() -> None:
        try:
            proc.stdin.write(payload)
        except OSError:
            pass
        finally:
            try:
                proc.stdin.close()
            except OSError:
                pass

    def collect() -> None:
        try:
            box["line"] = proc.stdout.readline(_VERDICT_LINE_MAX)
        except Exception:  # noqa: BLE001
            box["line"] = b""
        finally:
            answered.set()

    for target in (feed, collect):
        threading.Thread(target=target, daemon=True).start()
    if not answered.wait(max(0.0, deadline - time.monotonic())):
        code = _deny(_DEADLINE_MESSAGE.format(seconds=seconds), platform)
        _end_tree(proc)
        return code
    try:
        verdict = _parse_verdict(box.get("line", b""))
    except Exception:  # noqa: BLE001
        # No usable verdict (the process died, or wrote nothing or something else): that is not an error the human chose
        # to ignore, so SDLC_GUARD_FAIL_OPEN does not apply. The answer comes before the process tree is ended.
        code = _deny(_NO_VERDICT_MESSAGE, platform)
        _end_tree(proc)
        return code
    code = _emit(verdict)
    try:
        proc.wait(timeout=max(0.0, deadline - time.monotonic()))
    except subprocess.TimeoutExpired:
        _end_tree(proc)
    return code


def cmd_pretooluse(platform: str = "claude") -> int:
    try:
        data = _read_payload()
    except _PayloadTooLarge:
        # A limit, not an internal error: SDLC_GUARD_FAIL_OPEN must not turn it into an allow.
        return _deny(f"BLOCKED: hook payload is larger than {MAX_PAYLOAD_BYTES} bytes and cannot be checked.", platform)
    except Exception as exc:  # noqa: BLE001 - guard must fail closed on any error
        return _fail_closed(exc, platform)
    return _supervise(_worker_argv(platform), data, HOOK_DEADLINE_SECONDS, platform)


def cmd_pretooluse_worker(platform: str = "claude") -> int:
    """The checking process (started by the supervisor). It writes its verdict as one line first, then records the trace."""
    started = time.monotonic()
    normalized: dict | None = None
    decision: guard.Decision | None = None
    try:
        try:
            left: float | None = float(os.environ.get(_TIME_LEFT_ENV, ""))
        except ValueError:
            left = None
        if hasattr(signal, "alarm"):
            # The default action of SIGALRM ends the process in the kernel, also inside a loop that never returns to Python.
            signal.alarm(int((left if left is not None else HOOK_DEADLINE_SECONDS) + _WORKER_GRACE_SECONDS) + 1)
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        if not raw.strip():
            raise ValueError("empty PreToolUse payload")
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("hook payload must be a JSON object")
        normalized, decision = _decide(payload, platform, None if left is None else started + left)
        verdict = _render(decision, platform)
    except Exception as exc:  # noqa: BLE001 - guard must fail closed on any error
        verdict = _fail_closed_verdict(exc, platform)
    sys.stdout.write(json.dumps({"code": verdict[0], "stdout": verdict[1], "stderr": verdict[2]}) + "\n")
    sys.stdout.flush()
    if normalized is not None and decision is not None:
        try:
            _trace(normalized, platform, decision)
        except Exception:  # noqa: BLE001 - tracing never changes the verdict
            pass
    return 0


def cmd_trace(platform: str) -> int:
    """Record a hook event. Always exits 0: tracing must never break or block the agent."""
    try:
        raw = _read_stdin_timeout()
        payload = json.loads(raw) if raw.strip() else {}
        if isinstance(payload, dict):
            _trace(_normalize_for_platform(payload, platform), platform)
    except Exception:  # noqa: BLE001
        pass
    if platform == "antigravity":
        print(agy_adapter.format_empty_response())
    return 0


def cmd_context_sync(platform: str) -> int:
    """Inject compact [sdlc-state] capsule only when route, model, or compaction state changes."""
    try:
        raw = _read_stdin_timeout(1.5)
        payload = json.loads(raw) if raw.strip() else {}
        if not isinstance(payload, dict):
            payload = {}
        default_evt = "PreInvocation" if platform == "antigravity" else "UserPromptSubmit"
        norm = _normalize_for_platform(payload, platform, default_event=default_evt)
        root = _repo_root()
        sid = trace.sanitize_session_id(norm.get("session_id"))
        state_dir = trace.state_dir_for(root, os.environ)
        state = trace_state.load(state_dir, sid)
        active = route_state.load(root)
        model = str(norm.get("model") or state.get("model") or state.get("last_model") or "unknown")
        compaction_seq = int(state.get("compaction_seq") or 0)
        r_digest = route_state.digest(active)
        resolved_root = str(Path(root).resolve())
        fp_src = json.dumps([platform, model, compaction_seq, resolved_root, r_digest], ensure_ascii=False)
        fingerprint = hashlib.sha256(fp_src.encode("utf-8")).hexdigest()[:16]

        prev_fp = state.get("last_injected_fingerprint")
        if prev_fp == fingerprint:
            if platform == "antigravity":
                print(agy_adapter.format_empty_response())
            return 0

        prev_model = state.get("last_model") or state.get("model")
        prev_comp = int(state.get("last_compaction_seq") or 0)
        new_state = {
            **state,
            "last_injected_fingerprint": fingerprint,
            "last_model": model,
            "last_compaction_seq": compaction_seq,
        }
        if model != "unknown":
            new_state["model"] = model

        if not active and prev_fp is None and compaction_seq == 0 and (not prev_model or prev_model == model):
            try:
                trace_state.save(state_dir, sid, new_state)
            except OSError:
                pass
            if platform == "antigravity":
                print(agy_adapter.format_empty_response())
            return 0

        if compaction_seq > prev_comp:
            reason = "compact"
        elif prev_model and prev_model != model:
            reason = "model_switch"
        else:
            reason = "route_change"

        new_state["last_injected_at"] = trace.stamp("local")
        try:
            trace_state.save(state_dir, sid, new_state)
        except OSError:
            pass

        capsule = route_state.render_capsule(
            active,
            reason=reason,
            model=model,
            branch=trace.read_git_branch(root),
            head8=_read_head_short(root),
        )
        if platform == "antigravity":
            print(agy_adapter.format_inject_system_message(capsule))
        elif platform == "claude":
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": capsule}}, ensure_ascii=False))
        else:
            print(capsule)
        return 0
    except Exception:  # noqa: BLE001
        if platform == "antigravity":
            print(agy_adapter.format_empty_response())
        return 0


def main(argv: list[str]) -> int:
    _configure_stdio()
    if not argv:
        return cmd_pretooluse()

    head, rest = argv[0], argv[1:]
    platform = "claude"
    if "--platform" in rest:
        idx = rest.index("--platform")
        platform = rest[idx + 1] if idx + 1 < len(rest) else platform
    else:
        for arg in rest:
            if arg.startswith("--platform=") and len(arg) > len("--platform="):
                platform = arg.split("=", 1)[1]
                break

    if head in {"--version", "version"}:
        print(version.framework_version())
        return 0
    if head == "trace":
        return cmd_trace(platform)
    if head == "context-sync":
        return cmd_context_sync(platform)
    if head == "traces":
        from sdlc_guard import trace_cli

        return trace_cli.main(rest)
    if head == "commit-msg":
        from sdlc_guard import commitmsg

        return commitmsg.main(rest)

    try:
        if head in {"pretooluse", "hook"}:
            return cmd_pretooluse(platform)
        if head == "pretooluse-worker":
            return cmd_pretooluse_worker(platform)
        if head == "--check-path":
            return _evaluate({"tool_name": "Write", "tool_input": {"file_path": rest[0] if rest else ""}, "cwd": _repo_root()})
        if head == "--check-cmd":
            return _evaluate({"tool_name": "Bash", "tool_input": {"command": rest[0] if rest else ""}, "cwd": _repo_root()})
    except Exception as exc:  # noqa: BLE001
        return _fail_closed(exc)

    if head == "session-start":
        from sdlc_guard import doctor

        # Never block on stdin: the parent may leave the pipe open.
        try:
            raw = _read_stdin_timeout()
            payload = json.loads(raw) if raw.strip() else {}
            payload = payload if isinstance(payload, dict) else {}
            payload = _normalize_for_platform(payload, platform, default_event="SessionStart")
            payload.setdefault("hook_event_name", "SessionStart")
            _trace(payload, platform)
            trace.maintenance(_repo_root(), os.environ)  # retention for traces and per-session state
        except Exception:  # noqa: BLE001
            pass
        return doctor.session_start(platform=platform, repo_root=Path(_repo_root()))
    if head == "doctor":
        from sdlc_guard import doctor

        return doctor.cli(rest)
    if head in {"precommit", "--pre-commit"}:
        from sdlc_guard import precommit

        return precommit.main()
    if head == "setup":
        from sdlc_guard import setup

        return setup.main(rest)

    print(__doc__, file=sys.stderr)
    return 64


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
