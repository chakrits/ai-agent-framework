#!/usr/bin/env python3
"""Enforce Change Digest and framework plan quality when PRs touch High-Risk or Framework paths."""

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
import re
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

# Resource bounds (PLAN-018 I0 W3)
MAX_PLAN_FILES = 32
MAX_PLAN_BYTES = 262_144
MAX_PLAN_DIAGNOSTICS = 20
MAX_DIAGNOSTIC_BYTES = 256

# Exact legacy paths frozen at v0.7.0 + explicit Gate 2 consent for PLAN-016 and PLAN-017 drafts.
# No number-wide exemptions: sibling packets (e.g. plan-018-i0-plan-quality.md) are validated.
LEGACY_EXEMPT_PLANS: frozenset[str] = frozenset(
    {
        "docs/plans/plan-005-trace-v1-1.md",
        "docs/plans/plan-006-agy-hooks-fastapi-pilot-evals-docker.md",
        "docs/plans/plan-007-governance-consistency.md",
        "docs/plans/plan-008-prompt-consistency.md",
        "docs/plans/plan-009-ci-evidence-and-trace-scrub.md",
        "docs/plans/plan-010-workspace-and-runtime-architecture.md",
        "docs/plans/plan-011-import-isolation.md",
        "docs/plans/plan-012-runtime-pilot-and-project-pack-binding.md",
        "docs/plans/plan-013-guard-hardening.md",
        "docs/plans/plan-014-governance-continuity.md",
        "docs/plans/plan-015-state-driven-adlc-kernel.md",
        "docs/plans/plan-016-guard-high-followup.md",
        "docs/plans/plan-017-int-001-a1-alignment.md",
        "docs/plans/plan-018-enforced-governance-telemetry-personas.md",
    }
)

_PLAN_FILENAME_RE = re.compile(r"^plan-[0-9]{3}-[a-z0-9-]+\.md$")
_EXCLUDED_PLAN_SUFFIXES = ("-review.md", "-review-response.md", "-postmortem.md")
_W_HEADING_RE = re.compile(r"^ {0,3}##\s+(W[1-4])(?:\s|$)")
_SEPARATOR_CELL_RE = re.compile(r"^:?-{3,}:?$")
_TODO_TBD_RE = re.compile(r"\b(?:TODO|TBD)\b", re.IGNORECASE)
_BARE_NA_RE = re.compile(r"^N/?A(?:\s*[-–—:.]*\s*)$", re.IGNORECASE)
_MONOTONICITY_RE = re.compile(r"^\s*(?:[-*]\s+|\*\*)?Monotonicity\*{0,2}\s*:\s*(.*)$")
_SHORTCUT_RE = re.compile(r"^\s*(?:[-*]\s+|\*\*)?Shortcut\*{0,2}\s*:\s*(.*)$")

REQUIRED_TABLES: dict[str, list[tuple[str, ...]]] = {
    "W1": [
        ("Adapter", "Allow", "Warning", "Deny", "Internal error", "Tracing off", "Recorder failure"),
    ],
    "W2": [
        ("ID", "Required behavior", "Negative or boundary", "Independent oracle and evidence", "Mutation"),
        ("Recipient", "Permitted payload", "Marker check"),
    ],
    "W3": [
        ("Data path", "Proposed bound per invocation", "Overflow behavior"),
    ],
}


def _validate_ref(ref: str) -> str:
    clean = ref.strip()
    if not clean or clean.startswith("-"):
        raise ValueError(f"Invalid git ref: {ref!r}")
    return clean


def _normalize_rel(rel: str) -> str:
    return rel.strip().replace("\\", "/")


def is_in_scope_framework_plan(rel: str) -> bool:
    """Return True for direct children of docs/plans matching plan-NNN-slug.md (excluding review/postmortem)."""
    norm = _normalize_rel(rel)
    if not norm.startswith("docs/plans/"):
        return False
    name = norm[len("docs/plans/") :]
    if "/" in name:
        return False
    if any(name.endswith(sfx) for sfx in _EXCLUDED_PLAN_SUFFIXES):
        return False
    return bool(_PLAN_FILENAME_RE.match(name))


def _git_changed_files_with_status(repo_root: Path, base: str, head: str) -> tuple[list[str], set[str]]:
    """Return (changed_paths, deleted_paths) from git diff --name-status, preserving rename/copy destinations."""
    base_ref = _validate_ref(base)
    head_ref = _validate_ref(head)
    last_err = ""
    for rev_range in (f"{base_ref}...{head_ref}", f"{base_ref}..{head_ref}"):
        res = subprocess.run(
            ["git", "-C", str(repo_root), "-c", "core.quotepath=false", "diff", "--name-status", "--diff-filter=ACMRTD", rev_range, "--"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            changed: list[str] = []
            deleted: set[str] = set()
            for raw_line in res.stdout.splitlines():
                if not raw_line.strip():
                    continue
                parts = raw_line.split("\t")
                status = parts[0].strip()
                if status.startswith(("R", "C")) and len(parts) >= 3:
                    dest = _normalize_rel(parts[2])
                    if dest:
                        changed.append(dest)
                elif len(parts) >= 2:
                    path = _normalize_rel(parts[1])
                    if path:
                        changed.append(path)
                        if status.startswith("D"):
                            deleted.add(path)
            return changed, deleted
        last_err = res.stderr.strip()
    raise RuntimeError(f"git diff failed between {base} and {head}: {last_err}")


def _git_changed_files(repo_root: Path, base: str, head: str) -> list[str]:
    changed, _ = _git_changed_files_with_status(repo_root, base, head)
    return changed


def _is_safe_repo_file(repo_root: Path, rel: str) -> bool:
    norm = _normalize_rel(rel)
    if not norm or norm.startswith("/") or "\x00" in norm:
        return False
    p = Path(norm)
    if ".." in p.parts:
        return False
    candidate = repo_root / p
    try:
        if candidate.is_symlink():
            return False
        resolved = candidate.resolve(strict=True)
        root_resolved = repo_root.resolve(strict=True)
    except (OSError, ValueError):
        return False
    return resolved.is_relative_to(root_resolved) and candidate.is_file()


def _resolve_plan_candidate(repo_root: Path, rel_or_path: str) -> tuple[str, Path | None, str | None]:
    """Resolve a safe relative path inside repo_root, returning (safe_label, path_or_none, error_or_none)."""
    norm = _normalize_rel(rel_or_path)
    if not norm or "\x00" in norm:
        return "<unsafe>", None, "<unsafe>: [PLAN_UNSAFE_PATH] Empty or invalid plan path"
    p = Path(norm)
    if p.is_absolute():
        try:
            root_resolved = repo_root.resolve(strict=True)
            try:
                rel_candidate = p.relative_to(repo_root)
            except ValueError:
                rel_candidate = p.relative_to(root_resolved)
            norm = _normalize_rel(str(rel_candidate))
            p = Path(norm)
        except (OSError, ValueError):
            return Path(norm).name or "<outside>", None, f"{Path(norm).name or '<outside>'}: [PLAN_UNSAFE_PATH] Path escapes repository root"
    if ".." in p.parts:
        return norm, None, f"{norm}: [PLAN_UNSAFE_PATH] Path traversal is not allowed"
    candidate = repo_root / p
    try:
        if candidate.is_symlink():
            return norm, None, f"{norm}: [PLAN_UNSAFE_PATH] Symlink plan files are not allowed"
        if not candidate.exists():
            return norm, None, f"{norm}: [PLAN_MISSING_FILE] Plan file does not exist"
        resolved = candidate.resolve(strict=True)
        root_resolved = repo_root.resolve(strict=True)
    except (OSError, ValueError):
        return norm, None, f"{norm}: [PLAN_UNREADABLE] Unable to resolve plan file"
    if not resolved.is_relative_to(root_resolved) or not candidate.is_file():
        return norm, None, f"{norm}: [PLAN_UNSAFE_PATH] Plan path must be a regular file inside repository root"
    return norm, candidate, None


def _read_bounded_plan_text(candidate: Path, safe_label: str) -> tuple[str | None, str | None]:
    """Read at most MAX_PLAN_BYTES + 1 bytes before UTF-8 decoding."""
    try:
        with candidate.open("rb") as fh:
            raw = fh.read(MAX_PLAN_BYTES + 1)
    except OSError:
        return None, f"{safe_label}: [PLAN_UNREADABLE] Unable to read plan file"
    if len(raw) > MAX_PLAN_BYTES:
        return None, f"{safe_label}: [PLAN_OVERSIZE] Plan exceeds {MAX_PLAN_BYTES} byte limit"
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError:
        return None, f"{safe_label}: [PLAN_INVALID_UTF8] Plan file is not valid UTF-8"


def _fmt_diag(rel: str, rule_id: str, message: str, line_no: int | None = None) -> str:
    loc = f"{rel}:{line_no}" if line_no is not None else rel
    return f"{loc}: [{rule_id}] {message}"


def _truncate_utf8(text: str, max_bytes: int) -> str:
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    suffix = b"..."
    budget = max(0, max_bytes - len(suffix))
    clipped = raw[:budget]
    while clipped:
        try:
            return clipped.decode("utf-8") + "..."
        except UnicodeDecodeError:
            clipped = clipped[:-1]
    return "..."[:max_bytes]


class _PlanDiagnostics:
    """One output budget shared by all plan checks in a run."""

    def __init__(self) -> None:
        self.entries: list[str] = []
        self.omitted = 0

    def append(self, message: str) -> None:
        if len(self.entries) < MAX_PLAN_DIAGNOSTICS:
            self.entries.append(_truncate_utf8(message, MAX_DIAGNOSTIC_BYTES))
        else:
            # On first overflow the summary replaces the last retained message.
            self.omitted += 1 if self.omitted else 2

    def render(self) -> list[str]:
        if self.omitted:
            note = f"[PLAN_DIAGNOSTICS_TRUNCATED] ... ({self.omitted} more plan diagnostics omitted)"
            self.entries[-1] = _truncate_utf8(note, MAX_DIAGNOSTIC_BYTES)
        return self.entries


def _cap_plan_diagnostics(diags: list[str]) -> list[str]:
    output = _PlanDiagnostics()
    for message in diags:
        output.append(message)
    return output.render()


def _strip_comments_and_fences(text: str) -> list[tuple[int, str]]:
    """Single forward scan returning 1-based (line_no, visible_line) outside HTML comments and fenced blocks."""
    out: list[tuple[int, str]] = []
    in_comment = False
    fence: str | None = None
    for idx, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line
        if fence is not None:
            closer = re.fullmatch(r" {0,3}(`+|~+)[ \t]*", line)
            if closer and closer[1].startswith(fence):
                fence = None
            out.append((idx, ""))
            continue

        if in_comment:
            end_idx = line.find("-->")
            if end_idx == -1:
                out.append((idx, ""))
                continue
            line = line[end_idx + 3 :]
            in_comment = False

        # Strip inline/multi-line HTML comments on this line
        cleaned_parts: list[str] = []
        pos = 0
        while pos < len(line):
            start_idx = line.find("<!--", pos)
            if start_idx == -1:
                cleaned_parts.append(line[pos:])
                break
            cleaned_parts.append(line[pos:start_idx])
            end_idx = line.find("-->", start_idx + 4)
            if end_idx == -1:
                in_comment = True
                break
            pos = end_idx + 3

        visible = "".join(cleaned_parts)
        opener = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", visible)
        if opener and (opener[1][0] == "~" or "`" not in opener[2]):
            fence = opener[1]
            out.append((idx, ""))
            continue
        out.append((idx, visible))
    return out


def _parse_pipe_row(line: str) -> tuple[list[str] | None, bool]:
    """Parse a markdown pipe row. Returns (cells, has_embedded_pipe)."""
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")) or len(stripped) < 2:
        return None, False
    if "\\|" in stripped:
        return None, True
    inner = stripped[1:-1]
    return [c.strip() for c in inner.split("|")], False


def _is_invalid_cell_value(val: str) -> str | None:
    """Return rule_id if cell is blank, TODO/TBD, or bare N/A without reason."""
    s = val.strip()
    if not s:
        return "PLAN_BLANK_CELL"
    if _TODO_TBD_RE.search(s):
        return "PLAN_PLACEHOLDER_CELL"
    if _BARE_NA_RE.match(s):
        return "PLAN_BARE_NA_CELL"
    return None


def _validate_section_tables(
    section: str,
    lines: list[tuple[int, str]],
    rel: str,
    diags: _PlanDiagnostics,
) -> None:
    """Validate pipe tables in a section and verify required tables are present."""
    expected_headers = REQUIRED_TABLES.get(section, [])
    found_headers: set[tuple[str, ...]] = set()
    i = 0
    n = len(lines)
    while i < n:
        line_no, text = lines[i]
        if not text.lstrip().startswith("|"):
            i += 1
            continue

        header_cells, has_esc = _parse_pipe_row(text)
        if has_esc or header_cells is None:
            diags.append(_fmt_diag(rel, "PLAN_EMBEDDED_PIPE" if has_esc else "PLAN_INVALID_TABLE", "Malformed pipe table header row", line_no))
            i += 1
            continue

        if i + 1 >= n or not lines[i + 1][1].lstrip().startswith("|"):
            i += 1
            continue

        sep_line_no, sep_text = lines[i + 1]
        sep_cells, sep_esc = _parse_pipe_row(sep_text)
        if sep_esc or sep_cells is None or len(sep_cells) != len(header_cells) or not all(_SEPARATOR_CELL_RE.match(c) for c in sep_cells):
            # Not a valid markdown separator; advance past header
            diags.append(_fmt_diag(rel, "PLAN_INVALID_TABLE", "Malformed pipe table separator row", sep_line_no))
            i += 2
            continue

        header_tuple = tuple(header_cells)
        is_required = header_tuple in expected_headers
        if is_required:
            found_headers.add(header_tuple)

        col_count = len(header_cells)
        row_idx = i + 2
        data_rows = 0
        while row_idx < n and lines[row_idx][1].lstrip().startswith("|"):
            r_no, r_text = lines[row_idx]
            cells, r_esc = _parse_pipe_row(r_text)
            if r_esc:
                diags.append(_fmt_diag(rel, "PLAN_EMBEDDED_PIPE", "Embedded pipe in table row", r_no))
            elif cells is None or len(cells) != col_count:
                diags.append(_fmt_diag(rel, "PLAN_TABLE_CELL_COUNT", f"Table row cell count mismatch (expected {col_count})", r_no))
            else:
                data_rows += 1
                for cell in cells:
                    err_rule = _is_invalid_cell_value(cell)
                    if err_rule:
                        diags.append(_fmt_diag(rel, err_rule, f"Invalid cell value ({err_rule})", r_no))
            row_idx += 1

        if data_rows == 0:
            diags.append(_fmt_diag(rel, "PLAN_EMPTY_TABLE", "Pipe table must have at least one data row", line_no))
        i = row_idx

    for req in expected_headers:
        if req not in found_headers:
            diags.append(_fmt_diag(rel, "PLAN_MISSING_TABLE", f"Missing required table in {section} ({req[0]} | ...)", None))


def validate_framework_plan_text(text: str, rel_path: str) -> list[str]:
    """Validate structural grammar of a framework plan document without leaking its contents."""
    output = _PlanDiagnostics()
    _collect_plan_errors(text, rel_path, output)
    return output.render()


def _collect_plan_errors(text: str, rel_path: str, diags: _PlanDiagnostics) -> None:
    visible_lines = _strip_comments_and_fences(text)
    sections: dict[str, tuple[int, list[tuple[int, str]]]] = {}
    current: list[tuple[int, str]] | None = None
    for line_no, line in visible_lines:
        if re.match(r"^ {0,3}#{1,2}(?:[ \t]|$)", line):
            current = None
            match = _W_HEADING_RE.match(line)
            if match:
                token = match[1]
                if token in sections:
                    diags.append(_fmt_diag(rel_path, "PLAN_DUPLICATE_HEADING", f"Duplicate heading {token}", line_no))
                else:
                    current = []
                    sections[token] = (line_no, current)
        elif current is not None:
            current.append((line_no, line))

    expected_order = ["W1", "W2", "W3", "W4"]
    for tok in expected_order:
        if tok not in sections:
            diags.append(_fmt_diag(rel_path, "PLAN_MISSING_HEADING", f"Missing required heading ## {tok}", None))
    if len(sections) == 4 and list(sections) != expected_order:
        first_line = next(iter(sections.values()))[0]
        diags.append(_fmt_diag(rel_path, "PLAN_HEADING_ORDER", "Headings W1..W4 must appear in order", first_line))

    for tok, (h_line, body) in sections.items():
        if not any(ln.strip() for _, ln in body):
            diags.append(_fmt_diag(rel_path, "PLAN_EMPTY_SECTION", f"Section {tok} has empty body", h_line))
            continue

        _validate_section_tables(tok, body, rel_path, diags)

        if tok == "W4":
            has_mono = False
            has_short = False
            for b_no, b_line in body:
                m_mono = _MONOTONICITY_RE.match(b_line)
                if m_mono:
                    has_mono = True
                    if _is_invalid_cell_value(m_mono.group(1)):
                        diags.append(_fmt_diag(rel_path, "PLAN_INVALID_MONOTONICITY", "Monotonicity line must be substantive", b_no))
                m_short = _SHORTCUT_RE.match(b_line)
                if m_short:
                    has_short = True
                    if _is_invalid_cell_value(m_short.group(1)):
                        diags.append(_fmt_diag(rel_path, "PLAN_INVALID_SHORTCUT", "Shortcut line must be substantive", b_no))
            if not has_mono:
                diags.append(_fmt_diag(rel_path, "PLAN_MISSING_MONOTONICITY", "Missing Monotonicity line under W4", h_line))
            if not has_short:
                diags.append(_fmt_diag(rel_path, "PLAN_MISSING_SHORTCUT", "Missing Shortcut line under W4", h_line))


def validate_explicit_plan_file(plan_file: str, *, repo_root: Path = ROOT) -> list[str]:
    """Validate one explicit plan file (including legacy paths), bounded and symlink-safe."""
    safe_label, candidate, err = _resolve_plan_candidate(repo_root, plan_file)
    if err or candidate is None:
        return _cap_plan_diagnostics([err or f"{safe_label}: [PLAN_UNSAFE_PATH] Invalid plan path"])
    text, read_err = _read_bounded_plan_text(candidate, safe_label)
    if read_err or text is None:
        return _cap_plan_diagnostics([read_err or f"{safe_label}: [PLAN_UNREADABLE] Unable to read plan file"])
    return validate_framework_plan_text(text, safe_label)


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
    deleted_files: set[str] | None = None,
) -> list[str]:
    """Return governance validation errors (framework plan quality + Change Digest) for the changed files."""
    normalized = [_normalize_rel(f) for f in changed_files if f.strip()]
    deleted = {_normalize_rel(f) for f in (deleted_files or set()) if f.strip()}
    if _is_release_please_bot(branch, actor, normalized):
        return []

    # Step 1: Collect eligible non-deleted, non-exempt in-scope framework plans BEFORE any early return.
    seen_plans: set[str] = set()
    eligible_plans: list[str] = []
    for rel in normalized:
        if rel in deleted:
            continue
        if is_in_scope_framework_plan(rel) and rel not in LEGACY_EXEMPT_PLANS and rel not in seen_plans:
            seen_plans.add(rel)
            eligible_plans.append(rel)

    output = _PlanDiagnostics()
    if len(eligible_plans) > MAX_PLAN_FILES:
        output.append(
            _fmt_diag(
                eligible_plans[MAX_PLAN_FILES],
                "PLAN_TOO_MANY_FILES",
                f"Too many eligible framework plans ({len(eligible_plans)} > {MAX_PLAN_FILES})",
            )
        )
    for rel in eligible_plans[:MAX_PLAN_FILES]:
        safe_label, candidate, path_err = _resolve_plan_candidate(repo_root, rel)
        if path_err or candidate is None:
            output.append(path_err or f"{safe_label}: [PLAN_UNSAFE_PATH] Invalid plan path")
            continue
        text, read_err = _read_bounded_plan_text(candidate, safe_label)
        if read_err or text is None:
            output.append(read_err or f"{safe_label}: [PLAN_UNREADABLE] Unable to read plan file")
            continue
        _collect_plan_errors(text, safe_label, output)

    plan_errors = output.render()

    # Step 2: Check Change Digest requirement for High-Risk / Framework paths and aggregate with plan errors.
    digest_errors: list[str] = []
    touches_high_risk = [f for f in normalized if matches(f, HIGH_RISK_FRAMEWORK_GLOBS)]
    if touches_high_risk:
        digests = [f for f in normalized if matches(f, DIGEST_GLOBS) and _is_safe_repo_file(repo_root, f)]
        if not digests:
            sample = ", ".join(touches_high_risk[:5])
            digest_errors.append(
                f"PR touches High-Risk/Framework path(s) ({sample}) without a valid Change Digest "
                "(expected non-symlink docs/handoff/*-digest.md or work/<INT-xxx>/change-digest.md)"
            )
        else:
            for rel in digests:
                text = (repo_root / rel).read_text(encoding="utf-8")
                for err in check_change_digest(text):
                    digest_errors.append(f"{rel}: {err}")

    return plan_errors + digest_errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate framework plan quality and Change Digest requirements.")
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--branch", default="")
    parser.add_argument("--actor", default="")
    parser.add_argument("--changed-files", nargs="*", default=None)
    parser.add_argument("--plan-file", default=None, help="Offline single-plan validation mode (checks legacy paths too)")
    args = parser.parse_args(argv)

    if args.plan_file is not None and args.changed_files is not None:
        print("Plan quality check FAILED: --plan-file cannot be combined with --changed-files", file=sys.stderr)
        return 1

    if args.plan_file is not None:
        errors = validate_explicit_plan_file(args.plan_file, repo_root=args.repo_root)
        if errors:
            print("Plan quality check FAILED:", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            return 1
        print("Plan quality check PASSED")
        return 0

    try:
        if args.changed_files is not None:
            changed = list(args.changed_files)
            deleted: set[str] = set()
        else:
            changed, deleted = _git_changed_files_with_status(args.repo_root, args.base, args.head)
    except (RuntimeError, ValueError) as exc:
        print(f"PR governance check FAILED: {exc}", file=sys.stderr)
        return 1

    if _is_release_please_bot(args.branch, args.actor, [_normalize_rel(f) for f in changed if f.strip()]):
        print("PR governance check SKIPPED (release-please bot PR)")
        return 0

    errors = evaluate_pr_governance(
        changed,
        repo_root=args.repo_root,
        branch=args.branch,
        actor=args.actor,
        deleted_files=deleted,
    )
    if errors:
        print("PR governance check FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("PR governance check PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
