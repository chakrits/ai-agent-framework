"""Single source of truth for which hook events carry the agent trace on Claude Code and Codex.

Tier 1: registered by default (low volume, high audit value). Tier 2: opt-in per group via
`scripts/sdlc_trace.py hooks enable <group>` (written to the user's gitignored .claude/settings.local.json).
Never trace: WorktreeCreate / WorktreeRemove (a hook replaces git's worktree handling), MessageDisplay
(fires per streamed delta), Setup (only for --init). Trace handlers print nothing and always exit 0, so they
never alter decisions of hooks that can make them (PermissionRequest, ConfigChange, PreCompact, ...).
"""

from __future__ import annotations

from typing import Any

CLAUDE_COMMAND = 'sh "$CLAUDE_PROJECT_DIR/scripts/bin/sdlc-hook" {sub} --platform claude'

CLAUDE_TIER1_ASYNC = (
    "UserPromptSubmit", "PostToolUse", "PostToolUseFailure", "SubagentStart", "SubagentStop", "Stop", "StopFailure",
    "PostModelSwitch", "PermissionRequest", "PermissionDenied", "ConfigChange", "InstructionsLoaded",
    "PreCompact", "PostCompact", "Notification", "TaskCreated", "TaskCompleted",
)
CLAUDE_TIER1_SYNC = ("SessionEnd",)
CLAUDE_MATCH_ALL_TOOLS = ("PostToolUse", "PostToolUseFailure")
CLAUDE_TIER2: dict[str, tuple[str, ...]] = {
    "cwd": ("CwdChanged",),
    "commands": ("UserPromptExpansion",),
    "batch": ("PostToolBatch",),
    "elicitation": ("Elicitation", "ElicitationResult"),
    "directories": ("DirectoryAdded",),
    "model-switch": ("PreModelSwitch",),
}
CODEX_TIER1_ASYNC = (
    "UserPromptSubmit", "PostToolUse", "SubagentStart", "SubagentStop", "Stop",
    "PermissionRequest", "PostModelRequest", "PreCompact", "PostCompact", "Interrupt",
)
CODEX_TIER1_SYNC = ("SessionEnd",)
FORBIDDEN_TRACE_EVENTS = ("WorktreeCreate", "WorktreeRemove", "MessageDisplay", "Setup")

_ALLOWED_SCRIPTS = (
    "scripts/sdlc_trace.py", "scripts/sync-adapters.py", "scripts/validate_work_item.py", "scripts/validate-contracts.py",
    "scripts/validate-context-budget.py", "scripts/doctor.py", "scripts/worktree.py", "evals/run_evals.py --mode contract",
)
# Named scripts only: a wildcard over scripts/ or evals/ would let an agent run any script it just created.
CLAUDE_PERMISSIONS_ALLOW = (
    "Bash(git status*)", "Bash(git diff*)",
    *(
        f"Bash({python} {script}{tail})"
        for script in _ALLOWED_SCRIPTS
        for python in ("python3", "python", "py -3")
        for tail in ("", " *")  # exact command, or the command followed by arguments; never a longer file name
    ),
    "Bash(python3 -m unittest*)", "Bash(python -m unittest*)", "Bash(py -3 -m unittest*)",
    "Bash(sh scripts/bin/sdlc-hook *)",
)


def claude_handler(sub: str, *, timeout: int = 10, background: bool = False) -> dict[str, Any]:
    handler: dict[str, Any] = {"type": "command", "command": CLAUDE_COMMAND.format(sub=sub), "timeout": timeout}
    if background:
        handler["async"] = True
    return handler


def claude_trace_entry(event: str) -> dict[str, Any]:
    """One settings entry for a trace-only hook (silent, async, never blocks)."""
    entry: dict[str, Any] = {"hooks": [claude_handler("trace", background=True)]}
    if event in CLAUDE_MATCH_ALL_TOOLS:
        entry = {"matcher": "*", **entry}
    return entry


def render_claude_settings() -> dict[str, Any]:
    """The complete, generated .claude/settings.json (do not edit by hand; run scripts/sync-adapters.py --sync)."""
    hooks: dict[str, Any] = {
        "SessionStart": [{"matcher": "startup|resume|clear|compact", "hooks": [claude_handler("session-start", timeout=30)]}],
        "UserPromptSubmit": [claude_trace_entry("UserPromptSubmit"), {"hooks": [claude_handler("context-sync", timeout=10)]}],
        "PreToolUse": [{
            "matcher": "Edit|Write|MultiEdit|NotebookEdit|Bash|PowerShell|Read",
            "hooks": [claude_handler("pretooluse", timeout=30)],
        }],
    }
    for event in CLAUDE_TIER1_ASYNC:
        hooks.setdefault(event, [claude_trace_entry(event)])
    for event in CLAUDE_TIER1_SYNC:
        hooks[event] = [{"hooks": [claude_handler("trace")]}]
    return {"permissions": {"allow": list(CLAUDE_PERMISSIONS_ALLOW)}, "hooks": hooks}


AGY_COMMAND = 'sh "$(git rev-parse --show-toplevel)/scripts/bin/sdlc-hook" {sub} --platform antigravity'
AGY_TOOL_MATCHER = (
    "run_command|write_file|edit_file|read_file|"
    "write_to_file|replace_file_content|multi_replace_file_content|view_file"
)


def render_agy_hooks() -> dict[str, Any]:
    """Generate .agent/hooks.json for Antigravity (synchronous hooks; stdout JSON contract)."""

    def cmd(sub: str, timeout: int = 10) -> dict[str, Any]:
        return {"type": "command", "command": AGY_COMMAND.format(sub=sub), "timeout": timeout}

    return {
        "sdlc-guard": {
            "SessionStart": [cmd("session-start", timeout=30)],
            "PreInvocation": [cmd("context-sync", timeout=10)],
            "PreToolUse": [{"matcher": AGY_TOOL_MATCHER, "hooks": [cmd("pretooluse", timeout=30)]}],
            "PostToolUse": [
                {
                    "matcher": "run_command|write_file|edit_file|write_to_file|replace_file_content|multi_replace_file_content",
                    "hooks": [cmd("trace", timeout=10)],
                }
            ],
            "Stop": [cmd("trace", timeout=10)],
        }
    }
