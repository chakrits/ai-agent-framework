"""Adapter normalizing Antigravity (agy) camelCase hooks.json payloads and stdout JSON responses."""

from __future__ import annotations

import json
from typing import Any, Mapping

_TOOL_NAME_MAP: dict[str, str] = {
    "run_command": "Bash",
    "write_file": "Write",
    "edit_file": "Edit",
    "read_file": "Read",
    "write_to_file": "Write",
    "replace_file_content": "Edit",
    "multi_replace_file_content": "Edit",
    "view_file": "Read",
    "view_file_outline": "Read",
    "view_code_item": "Read",
}


def _map_tool_input(args: Mapping[str, Any]) -> dict[str, Any]:
    mapped: dict[str, Any] = {}
    cmd_val = args.get("CommandLine") if "CommandLine" in args else args.get("command")
    if isinstance(cmd_val, str) or (isinstance(cmd_val, list) and all(isinstance(v, str) for v in cmd_val)):
        mapped["command"] = cmd_val

    for key in ("TargetFile", "AbsolutePath", "Path", "file_path", "path", "target_file", "filePath"):
        val = args.get(key)
        if isinstance(val, str) and val:
            mapped["file_path"] = val
            break

    if not mapped and args:
        return dict(args)
    return mapped


def normalize_payload(
    raw: Mapping[str, Any], default_event: str | None = None, *, strict_pretooluse: bool = False
) -> dict[str, Any]:
    """Translate Antigravity camelCase stdin JSON into canonical SDLC hook payload keys."""
    out: dict[str, Any] = dict(raw)

    if "session_id" not in out and raw.get("conversationId"):
        out["session_id"] = raw["conversationId"]
    if "hook_event_name" not in out:
        out["hook_event_name"] = raw.get("hookEventName") or default_event or "unknown"
    if "model" not in out and raw.get("modelName"):
        out["model"] = raw["modelName"]
    if "prompt" not in out and raw.get("lastUserInput"):
        out["prompt"] = raw["lastUserInput"]

    tool_call = raw.get("toolCall")
    if tool_call is not None:
        if strict_pretooluse and not isinstance(tool_call, Mapping):
            raise ValueError("Antigravity toolCall must be a JSON object")
        if isinstance(tool_call, Mapping):
            raw_name = tool_call.get("name")
            if strict_pretooluse and (not isinstance(raw_name, str) or not raw_name.strip()):
                raise ValueError("Antigravity toolCall.name must be a non-empty string")
            name_str = str(raw_name or "")
            out.setdefault("tool_name", _TOOL_NAME_MAP.get(name_str, name_str))
            if tool_call.get("id") and "tool_use_id" not in out:
                out["tool_use_id"] = tool_call["id"]
            args = tool_call.get("args")
            if strict_pretooluse and not isinstance(args, Mapping):
                raise ValueError("Antigravity toolCall.args must be a JSON object")
            if isinstance(args, Mapping) and (not isinstance(out.get("tool_input"), Mapping) or not out.get("tool_input")):
                out["tool_input"] = _map_tool_input(args)
    elif strict_pretooluse:
        if not isinstance(out.get("tool_name"), str) or not out["tool_name"].strip():
            raise ValueError("Missing toolCall in Antigravity PreToolUse payload")
        if not isinstance(out.get("tool_input"), Mapping):
            raise ValueError("Missing tool_input in Antigravity PreToolUse payload")

    if out.get("hook_event_name") == "PostToolUse" and "tool_response" not in out and raw.get("error"):
        out["tool_response"] = {"stdout": "", "stderr": str(raw["error"]), "exit_code": 1}

    if raw.get("terminationReason") and "reason" not in out:
        out["reason"] = raw["terminationReason"]

    return out


def format_pretooluse_decision(allowed: bool, reason: str = "") -> str:
    """Render Antigravity PreToolUse stdout JSON."""
    payload: dict[str, Any] = {"decision": "allow" if allowed else "deny"}
    if not allowed and reason:
        payload["reason"] = reason
    return json.dumps(payload, ensure_ascii=False)


def format_empty_response() -> str:
    """Render empty JSON acknowledgment expected by PostToolUse / Stop hooks."""
    return "{}"


def format_inject_system_message(text: str) -> str:
    """Render Antigravity injectSteps systemMessage JSON for SessionStart / PreInvocation."""
    if not text or not text.strip():
        return "{}"
    return json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": text}}]}, ensure_ascii=False)
