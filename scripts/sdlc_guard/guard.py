"""PreToolUse decision engine shared by Claude Code and Codex payloads on every OS."""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping

from . import commands, paths, route_state

POLICY_PATH = Path(__file__).with_name("policy.json")
REPO_ROOT = Path(__file__).resolve().parents[2]
_PATCH_HEADERS = ("*** Add File: ", "*** Update File: ", "*** Delete File: ", "*** Move to: ")
# PATH_MAX on Linux; no file system here accepts a longer path.
MAX_PATH_CHARS = 4_096
# Path checks per event, from path fields, patch headers and command tokens together (PLAN-016 A4).
MAX_PATH_CHECKS = 32_768
# What a denial reports. The verdict never depends on these.
MAX_REPORTED_REASONS = 50
MAX_REASON_CHARS = 1_000
# Each worktree's index is a separate git call. Bound how many one event may make, and their total time.
MAX_WORKTREE_LOOKUPS = 64
MAX_LOOKUP_SECONDS = 6.0


@dataclass
class Event:
    tool_name: str
    tool_input: dict[str, Any]
    cwd: str | None
    agent_type: str | None
    hook_event: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class Decision:
    allowed: bool
    reason: str = ""
    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def load_policy(path: Path = POLICY_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_event(data: Mapping[str, Any]) -> Event:
    tool_input = data.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        tool_input = {"command": tool_input}
    return Event(
        tool_name=str(data.get("tool_name") or ""),
        tool_input=tool_input,
        cwd=data.get("cwd"),
        agent_type=data.get("agent_type") or None,
        hook_event=data.get("hook_event_name"),
        raw=dict(data),
    )


def resolve_role(event: Event, env: Mapping[str, str]) -> str:
    """Claude sends agent_type inside subagents; fall back to SDLC_ACTIVE_ROLE, then 'main'."""
    role = event.agent_type or env.get("SDLC_ACTIVE_ROLE") or "main"
    return role.rsplit(":", 1)[-1].strip() or "main"


def _assume_tracked(_rel: str) -> bool:
    """The answer for an index that cannot be read: treat the file as an existing oracle (fail closed)."""
    return True


def _path_budget_reason(what: str, limit: int) -> str:
    return f"Event exceeds the guard's analysis limit for {what} ({limit}); split it into smaller operations."


def _bounded(reasons: list[str]) -> list[str]:
    """The first reasons in order, each cut to a fixed length."""
    return [r if len(r) <= MAX_REASON_CHARS else r[:MAX_REASON_CHARS] + " (truncated)" for r in reasons[:MAX_REPORTED_REASONS]]


def _long_with_line_break(path: str) -> bool:
    return len(path) > MAX_PATH_CHARS and "\n" in path


def _flat(path: str) -> str:
    """A long path with a line break, as one word: ``.`` in a glob stops at a line break, and a glob that fails
    there is slow in proportion to the square of the length. Shorter paths are matched exactly as they were."""
    if not _long_with_line_break(path):
        return path
    # A glob ends in ``$``, which also matches before one last line break: that one stays, so nothing matched before is lost.
    last = "\n" if path.endswith("\n") else ""
    return path[: len(path) - len(last)].replace("\n", "\x00") + last


def _hits(path: str, globs: Any) -> bool:
    """Whether a path matches globs that DENY it (flattening can only make a path match more)."""
    return paths.matches(_flat(path), globs)


def _allowed_by(path: str, globs: Any) -> bool:
    """Whether a path matches globs that ALLOW it. A long path with a line break is never allowed by a glob."""
    return not _long_with_line_break(path) and paths.matches(path, globs)


def _command_text(value: Any) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return " ".join(f'"{v}"' if (" " in v and '"' not in v) else v for v in value)
    return None


def _patch_paths(patch: str) -> list[str]:
    """The file named by each patch header line, without trailing blanks (a blank name stays one character)."""
    found: list[str] = []
    for line in patch.split("\n"):
        for header in _PATCH_HEADERS:
            if line.startswith(header):
                name = line[len(header) :]
                if name:
                    found.append(name.rstrip() or name[0])
                break
    return found


def event_paths(event: Event) -> list[str]:
    ti = event.tool_input
    found = [str(ti[k]) for k in ("file_path", "path", "notebook_path") if isinstance(ti.get(k), str) and ti.get(k)]
    if event.tool_name == "apply_patch":
        patch = _command_text(ti.get("command")) or str(ti.get("input") or ti.get("patch") or "")
        found.extend(_patch_paths(patch))
    return found


def git_is_tracked(repo_root: str, timeout: float = MAX_LOOKUP_SECONDS) -> Callable[[str], bool]:
    """Case-insensitive tracked-file check.

    Git pathspecs are case-sensitive, so `TESTS/Test_A.py` would look untracked on NTFS/APFS even though it
    is the same file. Read the index once and compare casefolded paths instead.
    """
    cache: dict[str, set[str] | None] = {}
    seconds = [timeout]

    def tracked_set() -> set[str] | None:
        if "v" not in cache:
            try:
                res = subprocess.run(
                    ["git", "-C", repo_root, "-c", "core.fsmonitor=false", "ls-files", "-z"], capture_output=True, check=False, timeout=seconds[0]
                )
                cache["v"] = (
                    {p.casefold() for p in res.stdout.decode("utf-8", errors="replace").split("\0") if p}
                    if res.returncode == 0
                    else None
                )
            except (OSError, subprocess.SubprocessError):
                cache["v"] = None
        return cache["v"]

    def check(rel: str) -> bool:
        files = tracked_set()
        if files is None:
            return True  # cannot prove it is new -> treat as an existing oracle (fail closed)
        return rel.replace("\\", "/").casefold() in files

    def limit(remaining: float) -> None:
        """Shorten the time the index read may take to what is left of a shared budget."""
        seconds[0] = min(seconds[0], remaining)

    check.limit = limit  # type: ignore[attr-defined]
    return check


def decide(
    event: Event,
    policy: Mapping[str, Any],
    env: Mapping[str, str],
    repo_root: str,
    windows_host: bool,
    is_tracked: Callable[[str], bool],
    tracked_in_worktree: Callable[[str], Callable[[str], bool]] | None = None,
    deadline_at: float | None = None,
) -> Decision:
    role = resolve_role(event, env)
    roles: Mapping[str, Any] = policy.get("roles", {})
    # A role the policy does not list (reviewers, explorers, plugin agents) gets the rules of the default role.
    role_rules: Mapping[str, Any] = roles.get(role) or roles.get(policy.get("default_role", "main"), {})
    cwd = event.cwd or repo_root
    reasons: list[str] = []
    warnings: list[str] = []
    worktree_checks: dict[str, Callable[[str], bool]] = {}
    lookups = 0
    lookup_seconds = 0.0

    def timed(check: Callable[[str], bool]) -> Callable[[str], bool]:
        """Count what a check spends against the shared budget, and give it only what is left."""

        def run(rel: str) -> bool:
            nonlocal lookup_seconds
            remaining = MAX_LOOKUP_SECONDS - lookup_seconds
            if deadline_at is not None:
                remaining = min(remaining, deadline_at - time.monotonic())  # never spend what the hook deadline has left
            if remaining <= 0:
                return True
            limit = getattr(check, "limit", None)
            if limit:
                limit(remaining)
            start = time.monotonic()
            try:
                return check(rel)
            finally:
                lookup_seconds += time.monotonic() - start

        return run

    root_index = timed(is_tracked)

    def open_worktree_index(name: str) -> Callable[[str], bool]:
        nonlocal lookups
        directory = os.path.join(repo_root, ".worktrees", name)
        if tracked_in_worktree is None and not os.path.isdir(directory):
            return _assume_tracked  # there is no index to read, and git would lead to the same answer
        if lookups >= MAX_WORKTREE_LOOKUPS:
            return _assume_tracked
        lookups += 1
        return timed(tracked_in_worktree(name) if tracked_in_worktree else git_is_tracked(directory))

    def tracked_for(abs_path: str) -> Callable[[str], bool]:
        """Committed-test check against the index of the worktree the path is in (the root's index otherwise)."""
        name = paths.worktree_name(abs_path, repo_root=repo_root, windows_host=windows_host)
        if not name:
            return root_index
        if name not in worktree_checks:
            worktree_checks[name] = open_worktree_index(name)
        return worktree_checks[name]
    active_route = route_state.load(repo_root)
    plan_stage_blocked = bool(
        active_route and (active_route.get("stage") == "plan" or not active_route.get("approval_ref"))
    )
    unrouted_mode = str(policy.get("unrouted_write_mode") or "off").strip().lower()
    override_env = role_rules.get("human_override_env") or "SDLC_ALLOW_PROTECTED_TOOLS"
    route_human_override = env.get(override_env) == "1"

    def check_path(raw_path: str, write: bool, _depth: int = 0) -> None:
        rel, abs_path = paths.to_repo_relative(raw_path, repo_root=repo_root, cwd=cwd, windows_host=windows_host)
        shown = rel if rel is not None else abs_path
        candidates = [c for c in (rel, abs_path) if c]
        if any(_hits(c, policy["secret_globs"]) for c in candidates) and not _allowed_by(
            shown, policy.get("secret_allow_globs", [])
        ):
            reasons.append(f"Access to sensitive secret path is denied: {shown}")
        if write and rel is not None and _hits(rel, [".sdlc/active-route.json"]) and not route_human_override:
            reasons.append(f"Active route file .sdlc/active-route.json cannot be edited via agent tools: {shown}")
        if write and plan_stage_blocked and not route_human_override:
            plan_allow = policy.get("plan_stage_allow_globs", [])
            if rel is None or not _allowed_by(rel, plan_allow):
                if active_route.get("stage") == "plan" and not active_route.get("approval_ref"):
                    msg = (
                        f"Active route {active_route.get('work_id')} is in stage=plan without approval_ref; "
                        f"code writes are blocked until approved: {shown}"
                    )
                elif active_route.get("stage") == "plan":
                    msg = f"Active route {active_route.get('work_id')} is in stage=plan; code writes are blocked: {shown}"
                else:
                    msg = (
                        f"Active route {active_route.get('work_id')} (stage={active_route.get('stage')}) "
                        f"has no approval_ref; code writes are blocked until approved: {shown}"
                    )
                reasons.append(msg)
        elif write and active_route is None:
            plan_allow = policy.get("plan_stage_allow_globs", [])
            unapproved_target = rel is None or not _allowed_by(rel, plan_allow)
            if unapproved_target and not route_human_override:
                if unrouted_mode == "enforce":
                    reasons.append(
                        f"unrouted_write_mode=enforce requires an approved .sdlc/active-route.json before editing: {shown}"
                    )
                elif unrouted_mode == "warn":
                    warnings.append(f"Writing outside planning paths without .sdlc/active-route.json: {shown}")
        if write and active_route and not route_human_override:
            route_allow = active_route.get("allowed_write_globs") or []
            if route_allow and (rel is None or not _allowed_by(rel, route_allow)):
                reasons.append(
                    f"Active route {active_route.get('work_id')} restricts writes to allowed_write_globs; denied: {shown}"
                )
        if write and role_rules:
            override = role_rules.get("human_override_env") or "SDLC_ALLOW_PROTECTED_TOOLS"
            human_override = env.get(override) == "1"
            # Only a role that names its own override variable (the main session) may write protected paths with it.
            protected_override = bool(role_rules.get("human_override_env")) and human_override
            allow_globs = role_rules.get("write_allow_globs")
            if allow_globs is not None and not human_override:
                if rel is None or not _allowed_by(rel, allow_globs):
                    reasons.append(f"{role} can only write to its role-scoped paths; denied write to: {shown}")
            if rel is not None:
                if (
                    role_rules.get("deny_protected_writes")
                    and _hits(rel, policy["protected_globs"])
                    and not _allowed_by(rel, role_rules.get("protected_writes_except", []))
                    and not protected_override
                ):
                    reasons.append(f"{role} cannot modify protected governance/contract path: {rel}")
                if _hits(rel, role_rules.get("ci_gate_globs", [])):
                    reasons.append(f"{role} cannot modify CI gate / validator scripts: {rel} (Framework Change route)")
                if _hits(rel, role_rules.get("qa_artifact_globs", [])):
                    reasons.append(f"Test oracle integrity rule forbids {role} from altering QA test specs: {rel}")
                mode = role_rules.get("test_code_mode", "off")
                if _hits(rel, role_rules.get("test_code_globs", [])) and (
                    mode == "all" or (mode == "tracked" and tracked_for(abs_path)(rel))
                ):
                    reasons.append(
                        f"Test oracle integrity rule forbids {role} from editing committed tests: {rel} "
                        "(add new test files instead, or route the change to qa-function-agent)"
                    )
        # Always inspect the realpath on _depth == 0 (catches symlinked parent dirs even for non-existent new files).
        if _depth == 0:
            try:
                resolved = os.path.realpath(abs_path)
            except ValueError:
                # Some systems refuse to resolve a path this long (Windows with Python 3.10): no such path exists, so there
                # is no link to follow. A path with a NUL is a different error and still raises.
                if "\x00" in abs_path:
                    raise
                return
            real = paths.canonical(resolved, windows_host=windows_host)
            real_root = paths.canonical(os.path.realpath(repo_root), windows_host=windows_host).rstrip("/")
            root = paths.canonical(repo_root, windows_host=windows_host).rstrip("/")
            if real_root and (real.casefold() == real_root.casefold() or real.casefold().startswith(real_root.casefold() + "/")):
                real = root + real[len(real_root) :]
            if real.casefold() != abs_path.casefold():
                check_path(real, write, _depth=1)

    is_write_tool = event.tool_name in policy.get("write_tools", [])
    extracted_paths = event_paths(event)
    if (is_write_tool or event.tool_name in {"Read", "view_file"}) and not extracted_paths:
        reasons.append(f"Tool {event.tool_name} requires a target file_path (fail-closed).")
    path_bytes = sum(len(p.encode("utf-8", "surrogatepass")) for p in extracted_paths)
    path_overflow = None
    if len(extracted_paths) > MAX_PATH_CHECKS:
        path_overflow = _path_budget_reason("path checks", MAX_PATH_CHECKS)
    elif path_bytes > commands.MAX_RETAINED_BYTES:
        path_overflow = _path_budget_reason("path bytes", commands.MAX_RETAINED_BYTES)
    if path_overflow:
        reasons.append(path_overflow)
    for p in () if path_overflow else extracted_paths:
        if len(p) > MAX_PATH_CHARS:
            reasons.append(f"Path is longer than {MAX_PATH_CHARS} characters and cannot be checked.")
            continue
        check_path(p, write=is_write_tool)

    command = _command_text(event.tool_input.get("command"))
    if event.tool_name in policy.get("shell_tools", []) and command is None:
        reasons.append(f"Shell tool {event.tool_name} requires a command string (fail-closed).")
    if command and event.tool_name != "apply_patch" and len(command) > commands.MAX_ANALYZED_CHARS:
        # Bound the original text before any parsing, wrapper unwrapping included.
        reasons.append(commands.OVERSIZE_REASON)
    elif command and event.tool_name != "apply_patch":
        # Every text a shell would read: the command, and the string of each wrapper in any segment (PLAN-020).
        layers, unread = commands.analyze_layers(event.tool_name, command, windows_host=windows_host)
        for facts in layers:
            reasons.extend(
                commands.dangerous_command_reasons(
                    facts, env, allow_force_with_lease=bool(policy.get("allow_force_with_lease", False))
                )
            )
        if unread:
            reasons.append(commands.WRAPPER_DEPTH_REASON)
        # An analysis that ran out of budget keeps no paths and is already a denial.
        submitted = len(extracted_paths) + sum(len(f.path_tokens) for f in layers)
        if submitted > MAX_PATH_CHECKS:
            reasons.append(_path_budget_reason("path checks", MAX_PATH_CHECKS))
        else:
            for facts in layers:
                for tok in sorted(facts.path_tokens):
                    check_path(tok, write=tok in facts.write_targets)
        unresolved = sorted(set().union(*(f.unresolved_writes for f in layers)))
        if role_rules.get("fail_closed_unresolved_cd") and unresolved:
            reasons.append(
                f"{role} cannot write relative paths after a directory change the guard cannot resolve: "
                + ", ".join(unresolved)
                + " (run from the repository root, or write to a path that does not depend on a changed directory)"
            )

    found = list(dict.fromkeys(reasons))
    reasons = _bounded(found)
    warnings = list(dict.fromkeys(warnings))
    omitted = len(found) - len(reasons)
    report = reasons + ([f"{omitted} more reasons not shown."] if omitted else [])  # not a reason of its own
    return Decision(allowed=not reasons, reason="; ".join(report), reasons=reasons, warnings=warnings)
