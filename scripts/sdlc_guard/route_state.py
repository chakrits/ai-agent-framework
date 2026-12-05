"""Per-checkout active SDLC route capsule (.sdlc/active-route.json).

Stores minimal governance state (work_id, tier, stage, approval_ref, next_stop) so hooks can re-anchor
context after compaction or model switches and enforce stage-aware PreToolUse boundaries.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Mapping

WORK_ID_RE = re.compile(r"^(?:INT|PLAN)-[0-9]{3,}$")
TIERS = ("standard", "high_risk", "framework")
STAGES = ("plan", "design", "qa_tdd", "build", "review", "closeout")
REQUIRED_FIELDS = (
    "version", "work_id", "work_type", "tier", "stage", "active_role",
    "checkout_root", "branch", "base_sha", "next_stop", "updated_at",
)
OPTIONAL_FIELDS = ("approval_ref", "allowed_write_globs", "target_checkout", "project_pack")
ALLOWED_FIELDS = set(REQUIRED_FIELDS) | set(OPTIONAL_FIELDS)


def _safe_sdlc_dir(checkout_root: str | Path) -> Path:
    root = Path(checkout_root).resolve()
    sdlc_dir = root / ".sdlc"
    if sdlc_dir.is_symlink():
        raise ValueError(f".sdlc must not be a symlink: {sdlc_dir}")
    if sdlc_dir.exists() and not sdlc_dir.resolve().is_relative_to(root):
        raise ValueError(f".sdlc escapes checkout root: {sdlc_dir}")
    return sdlc_dir


def route_file(checkout_root: str | Path) -> Path:
    path = _safe_sdlc_dir(checkout_root) / "active-route.json"
    if path.is_symlink():
        raise ValueError(f"active-route.json must not be a symlink: {path}")
    return path


def validate(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, Mapping):
        return ["active-route must be a JSON object"]
    extra = sorted(set(data.keys()) - ALLOWED_FIELDS)
    if extra:
        errors.append("unexpected field(s): " + ", ".join(extra))
    for key in REQUIRED_FIELDS:
        if key not in data:
            errors.append(f"missing required field: {key}")
    ver = data.get("version")
    if type(ver) is not int or ver != 1:
        errors.append(f"invalid version: {ver!r}")
    if not WORK_ID_RE.fullmatch(str(data.get("work_id") or "")):
        errors.append(f"invalid work_id: {data.get('work_id')!r}")
    if data.get("tier") not in TIERS:
        errors.append(f"invalid tier: {data.get('tier')!r}")
    if data.get("stage") not in STAGES:
        errors.append(f"invalid stage: {data.get('stage')!r}")
    for str_key in ("work_type", "active_role", "checkout_root", "branch", "base_sha", "next_stop", "updated_at"):
        val = data.get(str_key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"{str_key} must be a non-empty string")
    if isinstance(data.get("base_sha"), str) and len(data["base_sha"].strip()) < 7:
        errors.append("base_sha must be at least 7 characters")
    if isinstance(data.get("updated_at"), str) and len(data["updated_at"].strip()) < 10:
        errors.append("updated_at must be at least 10 characters")
    for opt_str in ("approval_ref", "target_checkout", "project_pack"):
        if opt_str in data and data[opt_str] is not None and not isinstance(data[opt_str], str):
            errors.append(f"{opt_str} must be a string or null")
    if "allowed_write_globs" in data and (
        not isinstance(data["allowed_write_globs"], list)
        or not all(isinstance(item, str) for item in data["allowed_write_globs"])
    ):
        errors.append("allowed_write_globs must be a list of strings")
    return errors


def load(checkout_root: str | Path) -> dict[str, Any] | None:
    try:
        path = route_file(checkout_root)
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if validate(data):
        return None
    return dict(data)


def save(checkout_root: str | Path, data: Mapping[str, Any]) -> Path:
    errors = validate(data)
    if errors:
        raise ValueError("; ".join(errors))
    path = route_file(checkout_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
    ) as stream:
        tmp = Path(stream.name)
        try:
            json.dump(data, stream, indent=2, ensure_ascii=False, sort_keys=True)
            stream.write("\n")
        except Exception:
            stream.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return path


def clear(checkout_root: str | Path) -> bool:
    path = route_file(checkout_root)
    try:
        path.unlink()
        return True
    except FileNotFoundError:
        return False


def digest(route: Mapping[str, Any] | None) -> str:
    if not route:
        return "none"
    canonical = json.dumps(route, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def _one_line(val: Any) -> str:
    return str(val).replace("\r", " ").replace("\n", " ").strip()


def render_capsule(
    route: Mapping[str, Any] | None,
    *,
    reason: str,
    model: str,
    branch: str | None = None,
    head8: str | None = None,
) -> str:
    if route:
        approval = _one_line(route.get("approval_ref") or "UNAPPROVED")
        pack = _one_line(route.get("project_pack") or "-")
        br = _one_line(branch or route.get("branch") or "unknown")
        sha = _one_line(head8 or str(route.get("base_sha") or "unknown")[:8])
        next_stop = _one_line(route["next_stop"])
        return "\n".join([
            (
                f"[sdlc-state] reason={_one_line(reason)} | model={_one_line(model)} | work={_one_line(route['work_id'])} "
                f"| tier={_one_line(route['tier'])} | stage={_one_line(route['stage'])} | role={_one_line(route['active_role'])}"
            ),
            f"checkout={br}@{sha} | approval={approval} | pack={pack} | next_stop={next_stop}",
            "rule: Revalidate gate/scope before file edits; never weaken committed test oracles.",
        ])
    return "\n".join([
        f"[sdlc-state] reason={_one_line(reason)} | model={_one_line(model)} | work=UNROUTED | checkout={_one_line(branch or 'unknown')}@{_one_line(head8 or 'unknown')}",
        "rule: Revalidate active Plan Packet or work-item route record before file edits (`docs/workflow/core-bootloader.md`); never weaken test oracles.",
    ])
