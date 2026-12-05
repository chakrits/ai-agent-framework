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

from sdlc_guard import route_state, trace  # noqa: E402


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

    p_app = sub.add_parser("approve", help="Record gate approval and advance stage")
    add_root(p_app)
    p_app.add_argument("--ref", required=True)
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
            path = route_state.save(root, data)
            print(f"Initialized active route: {path} (digest={route_state.digest(data)})")
        elif args.cmd == "approve":
            ref = args.ref.strip()
            if not ref:
                raise ValueError("--ref must be non-empty")
            current = route_state.load(root)
            if not current:
                print(f"No valid active route in {route_state.route_file(root)}", file=sys.stderr)
                return 1
            current["approval_ref"] = ref
            current["stage"] = args.stage
            if args.role:
                current["active_role"] = args.role.strip()
            current["next_stop"] = args.next_stop.strip()
            current["updated_at"] = _now_iso()
            route_state.save(root, current)
            print(f"Approved {current['work_id']} -> stage={current['stage']} (ref={current['approval_ref']})")
        elif args.cmd == "stage":
            current = route_state.load(root)
            if not current:
                print(f"No valid active route in {route_state.route_file(root)}", file=sys.stderr)
                return 1
            current["stage"] = args.stage
            if args.role:
                current["active_role"] = args.role.strip()
            if args.next_stop:
                current["next_stop"] = args.next_stop.strip()
            current["updated_at"] = _now_iso()
            route_state.save(root, current)
            print(f"Updated {current['work_id']} -> stage={current['stage']}")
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
            removed = route_state.clear(root)
            print("Cleared active route." if removed else "No active route to clear.")
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
