#!/usr/bin/env python3
"""Enforce Change Digest presence and format when PRs touch High-Risk or Framework paths."""

# Import isolation (PLAN-011): keep this file's directory off sys.path so that files placed next to it are
# never imported by name. Nothing above this block may import a module that is not already loaded at startup.
import os
import sys

_HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) != os.path.normcase(_HERE)]
sys.dont_write_bytecode = True

import importlib.util  # noqa: E402


def _load(name: str, path: str) -> None:
    """Load one module by path, compiled from source so a stale or planted bytecode cache is never used."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None:
            raise ImportError(f"Cannot load module specification from {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        with open(path, "rb") as fh:
            exec(compile(fh.read(), path, "exec"), module.__dict__)


_load("paths", os.path.join(_HERE, "sdlc_guard", "paths.py"))
_load("validate_work_item", os.path.join(_HERE, "validate_work_item.py"))

import argparse
import subprocess
from pathlib import Path

from paths import matches  # noqa: E402
from validate_work_item import check_change_digest  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

HIGH_RISK_FRAMEWORK_GLOBS: list[str] = [
    "AGENTS.md",
    "CLAUDE.md",
    ".agents/**",
    ".claude/**",
    ".agent/**",
    ".codex/**",
    "docs/contracts/**",
    "docs/operating-model/**",
    "docs/workflow/**",
    "scripts/**",
    "orchestrator/**",
    ".github/workflows/**",
    ".gitlab-ci.yml",
    ".githooks/**",
]

DIGEST_GLOBS: list[str] = [
    "docs/handoff/*-digest.md",
    "work/*/change-digest.md",
]


def _validate_ref(ref: str) -> str:
    clean = ref.strip()
    if not clean or clean.startswith("-"):
        raise ValueError(f"Invalid git ref: {ref!r}")
    return clean


def _git_changed_files(repo_root: Path, base: str, head: str) -> list[str]:
    base_ref = _validate_ref(base)
    head_ref = _validate_ref(head)
    last_err = ""
    for rev_range in (f"{base_ref}...{head_ref}", f"{base_ref}..{head_ref}"):
        res = subprocess.run(
            ["git", "-C", str(repo_root), "-c", "core.quotepath=false", "diff", "--name-only", "--diff-filter=ACMRTD", rev_range, "--"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            return [line.strip().replace("\\", "/") for line in res.stdout.splitlines() if line.strip()]
        last_err = res.stderr.strip()
    raise RuntimeError(f"git diff failed between {base} and {head}: {last_err}")


def _is_safe_repo_file(repo_root: Path, rel: str) -> bool:
    norm = rel.strip().replace("\\", "/")
    if not norm or norm.startswith("/"):
        return False
    p = Path(norm)
    if ".." in p.parts:
        return False
    candidate = repo_root / p
    if candidate.is_symlink():
        return False
    try:
        resolved = candidate.resolve(strict=True)
        root_resolved = repo_root.resolve(strict=True)
    except OSError:
        return False
    return resolved.is_relative_to(root_resolved) and candidate.is_file()


def _is_release_please_bot(branch: str, actor: str, changed: list[str]) -> bool:
    if not (branch.startswith("release-please--") and actor == "github-actions[bot]"):
        return False
    return all(matches(f, ["CHANGELOG.md", "version.txt", ".release-please-manifest.json"]) for f in changed)


def evaluate_pr_governance(
    changed_files: list[str],
    *,
    repo_root: Path = ROOT,
    branch: str = "",
    actor: str = "",
) -> list[str]:
    """Return governance validation errors for the changed files."""
    normalized = [f.strip().replace("\\", "/") for f in changed_files if f.strip()]
    if _is_release_please_bot(branch, actor, normalized):
        return []
    touches_high_risk = [f for f in normalized if matches(f, HIGH_RISK_FRAMEWORK_GLOBS)]
    if not touches_high_risk:
        return []

    digests = [f for f in normalized if matches(f, DIGEST_GLOBS) and _is_safe_repo_file(repo_root, f)]
    if not digests:
        sample = ", ".join(touches_high_risk[:5])
        return [
            f"PR touches High-Risk/Framework path(s) ({sample}) without a valid Change Digest "
            "(expected non-symlink docs/handoff/*-digest.md or work/<INT-xxx>/change-digest.md)"
        ]

    errors: list[str] = []
    for rel in digests:
        text = (repo_root / rel).read_text(encoding="utf-8")
        for err in check_change_digest(text):
            errors.append(f"{rel}: {err}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Change Digest requirements for High-Risk / Framework PRs.")
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--branch", default="")
    parser.add_argument("--actor", default="")
    parser.add_argument("--changed-files", nargs="*", default=None)
    args = parser.parse_args(argv)

    try:
        changed = (
            list(args.changed_files)
            if args.changed_files is not None
            else _git_changed_files(args.repo_root, args.base, args.head)
        )
    except (RuntimeError, ValueError) as exc:
        print(f"PR governance check FAILED: {exc}", file=sys.stderr)
        return 1

    if _is_release_please_bot(args.branch, args.actor, [f.strip().replace("\\", "/") for f in changed if f.strip()]):
        print("PR governance check SKIPPED (release-please bot PR)")
        return 0

    errors = evaluate_pr_governance(changed, repo_root=args.repo_root, branch=args.branch, actor=args.actor)
    if errors:
        print("PR governance check FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("PR governance check PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
