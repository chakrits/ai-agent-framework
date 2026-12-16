#!/usr/bin/env python3
"""Manage the per-checkout active SDLC route capsule (.sdlc/active-route.json)."""

# Import isolation (PLAN-011): keep this file's directory off sys.path so that files placed next to it are
# never imported by name. Nothing above this block may import a module that is not already loaded at startup.
import os
import sys

_HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) != os.path.normcase(_HERE)]
sys.dont_write_bytecode = True

import importlib.util  # noqa: E402


def _load_package(name: str, directory: str) -> None:
    """Import a sibling package by path without putting its parent directory on sys.path."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, os.path.join(directory, "__init__.py"), submodule_search_locations=[directory]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)


_load_package("sdlc_guard", os.path.join(_HERE, "sdlc_guard"))

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from sdlc_guard import governance_journal, route_state, trace  # noqa: E402

REASON_CODES = governance_journal.REASONS
GATE_IDS = governance_journal.GATES
GATE_DECISIONS = governance_journal.DECISIONS


def _git_info(root: Path) -> tuple[str, str]:
    branch = trace.read_git_branch(root) or "HEAD"
    head = "0000000"
    try:
        res = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, check=False, timeout=5)
        if res.returncode == 0 and res.stdout.strip():
            head = res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return branch, head


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _stdin_is_interactive_tty() -> bool:
    """Return True only when stdin is a real interactive terminal (rejecting Windows NUL / DEVNULL)."""
    if sys.stdin is None:
        return False
    try:
        if not sys.stdin.isatty():
            return False
        if os.name == "nt":
            import ctypes
            import msvcrt

            handle = msvcrt.get_osfhandle(sys.stdin.fileno())
            mode = ctypes.c_uint32()
            return bool(ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(mode)))
    except (AttributeError, OSError, ValueError):
        return False
    return True


def main(argv: list[str] | None = None, is_tty: object | None = None) -> int:
    tty_fn = is_tty if callable(is_tty) else _stdin_is_interactive_tty
    parser = argparse.ArgumentParser(prog="sdlc_route.py", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    def add_root(p: argparse.ArgumentParser) -> None:
        p.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)

    p_init = sub.add_parser("init", help="Initialize .sdlc/active-route.json for a checkout")
    add_root(p_init)
    p_init.add_argument("--work-id", required=True)
    p_init.add_argument("--type", dest="work_type", required=True)
    p_init.add_argument("--tier", choices=route_state.TIERS, required=True)
    p_init.add_argument("--stage", choices=route_state.STAGES, default="plan")
    p_init.add_argument("--role", default="main")
    p_init.add_argument("--next-stop", default="Human pre-build gate approval")
    p_init.add_argument("--approval-ref", default=None)
    p_init.add_argument("--allow-glob", action="append", default=[])
    p_init.add_argument("--target", dest="target_checkout", default=None)
    p_init.add_argument("--pack", dest="project_pack", default=None)
    p_init.add_argument("--reason-code", choices=REASON_CODES)
    p_init.add_argument("--artifact", action="append", default=[])
    p_init.add_argument("--requested-risk", choices=("low", "medium", "high"))

    p_app = sub.add_parser("approve", help="Record gate approval and advance stage")
    add_root(p_app)
    p_app.add_argument("--ref", required=True)
    p_app.add_argument("--gate", choices=GATE_IDS)
    p_app.add_argument("--decision", choices=GATE_DECISIONS, default="approved")
    p_app.add_argument("--record-only", action="store_true")
    p_app.add_argument("--stage", choices=route_state.STAGES, default="build")
    p_app.add_argument("--role", default=None)
    p_app.add_argument("--next-stop", default="Independent review & verification before Gate 3")

    p_stg = sub.add_parser("stage", help="Update stage, active role, or next stop")
    add_root(p_stg)
    p_stg.add_argument("stage", choices=route_state.STAGES)
    p_stg.add_argument("--role", default=None)
    p_stg.add_argument("--next-stop", default=None)

    p_show = sub.add_parser("show", help="Show current active-route.json")
    add_root(p_show)
    p_show.add_argument("--json", action="store_true")

    p_clr = sub.add_parser("clear", help="Remove .sdlc/active-route.json")
    add_root(p_clr)

    args = parser.parse_args(argv)
    if args.cmd in {"init", "approve", "stage", "clear"} and not tty_fn():
        print(
            f"refused: sdlc_route.py {args.cmd} is human-only. Run it yourself in an interactive terminal.",
            file=sys.stderr,
        )
        return 3
    root = args.root.resolve()
    try:
        if args.cmd == "init":
            branch, head = _git_info(root)
            data = {
                "version": 1,
                "work_id": args.work_id.strip().upper(),
                "work_type": args.work_type.strip(),
                "tier": args.tier,
                "stage": args.stage,
                "active_role": args.role.strip(),
                "checkout_root": str(root),
                "branch": branch,
                "base_sha": head,
                "approval_ref": args.approval_ref.strip() if isinstance(args.approval_ref, str) and args.approval_ref.strip() else None,
                "allowed_write_globs": list(args.allow_glob),
                "target_checkout": args.target_checkout,
                "project_pack": args.project_pack,
                "next_stop": args.next_stop.strip(),
                "updated_at": _now_iso(),
            }
            if args.reason_code is None and (args.artifact or args.requested_risk):
                raise ValueError("--artifact and --requested-risk require --reason-code")
            if args.reason_code and (data["approval_ref"] or data["stage"] != "plan"):
                raise ValueError("tracked routes must start in plan without an approval reference")
            path, snapshot_id = governance_journal.change(
                root, "init", route_state.load(root), data, lambda: route_state.save(root, data),
                reason_code=args.reason_code, artifacts=args.artifact, requested_risk=args.requested_risk,
            )
            print(f"Initialized active route: {path} (digest={route_state.digest(data)})")
            if snapshot_id:
                print(f"Governance snapshot: {snapshot_id}")
        elif args.cmd == "approve":
            ref = args.ref.strip()
            if not ref:
                raise ValueError("--ref must be non-empty")
            current = route_state.load(root)
            if not current:
                print(f"No valid active route in {route_state.route_file(root)}", file=sys.stderr)
                return 1
            if not args.gate and (args.record_only or args.decision != "approved"):
                raise ValueError("--record-only and non-approval decisions require --gate")
            early_gate = args.gate in {"gate-1", "gate-3"}
            if (early_gate or args.decision != "approved") and not args.record_only:
                raise ValueError("this gate decision requires --record-only")
            updated = current.copy()
            if not args.record_only:
                updated["approval_ref"] = ref
                updated["stage"] = args.stage
                if args.role:
                    updated["active_role"] = args.role.strip()
                updated["next_stop"] = args.next_stop.strip()
                updated["updated_at"] = _now_iso()
            _, snapshot_id = governance_journal.change(
                root, "approve", current, updated,
                lambda: None if args.record_only else route_state.save(root, updated),
                gate=args.gate, reference=ref, decision=args.decision,
            )
            if args.gate:
                print(f"Recorded {args.gate} decision for {current['work_id']} (snapshot={snapshot_id})")
            else:
                print(f"Approved {updated['work_id']} -> stage={updated['stage']} (ref={updated['approval_ref']})")
        elif args.cmd == "stage":
            current = route_state.load(root)
            if not current:
                print(f"No valid active route in {route_state.route_file(root)}", file=sys.stderr)
                return 1
            updated = current.copy()
            updated["stage"] = args.stage
            if args.role:
                updated["active_role"] = args.role.strip()
            if args.next_stop:
                updated["next_stop"] = args.next_stop.strip()
            updated["updated_at"] = _now_iso()
            governance_journal.change(
                root, "stage", current, updated, lambda: route_state.save(root, updated),
            )
            print(f"Updated {updated['work_id']} -> stage={updated['stage']}")
        elif args.cmd == "show":
            current = route_state.load(root)
            if not current:
                print("No active route configured.")
                return 1
            if args.json:
                print(json.dumps(current, indent=2, ensure_ascii=False))
            else:
                branch, head = _git_info(root)
                print(route_state.render_capsule(current, reason="show", model="-", branch=branch, head8=head[:8]))
        elif args.cmd == "clear":
            removed, _ = governance_journal.change(
                root, "clear", route_state.load(root), None, lambda: route_state.clear(root),
            )
            print("Cleared active route." if removed else "No active route to clear.")
    except json.JSONDecodeError:
        print("ERROR: invalid governance journal JSON", file=sys.stderr)
        return 1
    except OSError:
        print("ERROR: route or governance journal I/O failed", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
