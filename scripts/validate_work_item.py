#!/usr/bin/env python3
"""Cross-artifact traceability validator (URD <-> FS <-> TC <-> TASK) for work/INT-xxx directories."""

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
        module = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, path))
        sys.modules[name] = module
        with open(path, "rb") as fh:
            exec(compile(fh.read(), path, "exec"), module.__dict__)


_load("qa_report", os.path.join(_HERE, "qa_report.py"))

import argparse
import json
import re
from pathlib import Path
from typing import Any

from qa_report import (
    FS_FULL_RE,
    FS_RE,
    URD_FULL_RE,
    URD_RE,
    defined_test_case_ids,
    is_separator_like,
    is_separator_row,
    parse_id_cell,
    parse_traceability_matrix as _parse_s12,
    scan_markdown_lines,
    table_cells,
    visible_id_text,
    visibility_errors,
)

_INTENT_TABLE_HEADERS = {"urd id", "requirement id", "requirement", "urd"}
_SPEC_MAPPING_COL2_HEADERS = {"function id", "function", "fs reference", "fs id", "fs"}
_INTENT_BULLET_URD_RE = re.compile(r"^\s*[-*+]\s+(?:\*\*|`)?(URD-[^\s`*:,;()]*)", re.IGNORECASE)
_INTENT_BULLET_NEXT_URD_RE = re.compile(r"(?:\s*(?:\*\*|`))?\s*,\s*(?:\*\*|`)?(URD-[^\s`*:,;()]*)", re.IGNORECASE)


def extract_ids(pattern: re.Pattern[str], text: str) -> set[str]:
    return set(pattern.findall(text))


def _is_spec_mapping_header(cells: list[str]) -> bool:
    if len(cells) < 2:
        return False
    col2_norm = cells[1].casefold().strip()
    if col2_norm.endswith(")"):
        start = col2_norm.find("(")
        if start >= 0 and col2_norm.find(")", start) == len(col2_norm) - 1:
            col2_norm = col2_norm[:start].strip()
    return cells[0].casefold() in _INTENT_TABLE_HEADERS and col2_norm in _SPEC_MAPPING_COL2_HEADERS


def _validate_intent_urd_row(cells: list[str], line_no: int, intent_urds: set[str], errors: list[str]) -> None:
    if not cells or not cells[0].strip():
        errors.append(f"intent.md:{line_no}: empty URD declaration cell in requirements table")
        return
    ids, ok = parse_id_cell(cells[0], URD_FULL_RE)
    if not ok:
        errors.append(
            f"intent.md:{line_no}: invalid URD declaration in column 1 (expected URD-xxx with 3+ digits)"
        )
    else:
        intent_urds.update(ids)


def check_intent_to_spec(intent_text: str, spec_text: str) -> list[str]:
    """Verify every visible intent URD (and structured table/bullet declaration) is well-formed and mapped in spec.md."""
    scanned = scan_markdown_lines(intent_text)
    errors = visibility_errors(intent_text, "intent.md")
    intent_urds: set[str] = set()

    in_req_section = False
    table_state = "outside"  # outside | other_table | expect_sep | active
    header_cols = 0
    header_line_no = 0
    req_table_has_rows = False

    for line_no, raw, is_comment_only in scanned:
        if is_comment_only:
            if table_state == "expect_sep":
                errors.append(f"intent.md:{header_line_no}: requirements table missing canonical separator row")
                table_state = "outside"
                header_cols = 0
                header_line_no = 0
            continue

        stripped = raw.strip()
        if re.match(r"^##\s+", stripped):
            if table_state == "expect_sep":
                errors.append(f"intent.md:{header_line_no}: requirements table missing canonical separator row")
            elif table_state == "active" and not req_table_has_rows:
                errors.append(f"intent.md:{header_line_no}: requirements table does not define any URD-xxx requirements")
            in_req_section = stripped.casefold().startswith("## requirements")
            table_state = "outside"
            header_cols = 0
            header_line_no = 0
            req_table_has_rows = False
            continue

        if stripped.startswith("|"):
            cells = table_cells(stripped)
            if table_state == "active":
                req_table_has_rows = True
                _validate_intent_urd_row(cells, line_no, intent_urds, errors)
                continue
            if table_state == "other_table":
                continue
            if table_state == "expect_sep":
                if is_separator_row(cells) and len(cells) == header_cols:
                    table_state = "active"
                    req_table_has_rows = False
                    continue
                errors.append(f"intent.md:{line_no}: requirements table missing canonical separator row")
                table_state = "active"
                req_table_has_rows = False
                if not is_separator_like(cells):
                    req_table_has_rows = True
                    _validate_intent_urd_row(cells, line_no, intent_urds, errors)
                continue

            if len(cells) >= 2 and cells[0].casefold() in _INTENT_TABLE_HEADERS:
                table_state = "expect_sep"
                header_cols = len(cells)
                header_line_no = line_no
            elif in_req_section:
                errors.append(f"intent.md:{line_no}: requirements table missing canonical header row")
                table_state = "active"
                header_line_no = line_no
                req_table_has_rows = False
                if not is_separator_like(cells):
                    req_table_has_rows = True
                    _validate_intent_urd_row(cells, line_no, intent_urds, errors)
            else:
                table_state = "other_table"
            continue

        if table_state == "expect_sep":
            errors.append(f"intent.md:{header_line_no}: requirements table missing canonical separator row")
        elif table_state == "active" and not req_table_has_rows:
            errors.append(f"intent.md:{header_line_no}: requirements table does not define any URD-xxx requirements")
        table_state = "outside"
        header_cols = 0
        header_line_no = 0
        req_table_has_rows = False

        bullet_match = _INTENT_BULLET_URD_RE.match(raw)
        if bullet_match:
            tok = bullet_match.group(1).rstrip(":")
            if URD_FULL_RE.fullmatch(tok):
                intent_urds.add(tok)
            else:
                errors.append(
                    f"intent.md:{line_no}: invalid URD declaration in bullet item (expected URD-xxx with 3+ digits)"
                )
            cursor = bullet_match.end()
            while True:
                next_match = _INTENT_BULLET_NEXT_URD_RE.match(raw, cursor)
                if not next_match:
                    break
                next_tok = next_match.group(1).rstrip(":")
                if URD_FULL_RE.fullmatch(next_tok):
                    intent_urds.add(next_tok)
                else:
                    errors.append(
                        f"intent.md:{line_no}: invalid URD declaration in bullet item (expected URD-xxx with 3+ digits)"
                    )
                cursor = next_match.end()

    if table_state == "expect_sep":
        errors.append(f"intent.md:{header_line_no}: requirements table missing canonical separator row")
    elif table_state == "active" and not req_table_has_rows:
        errors.append(f"intent.md:{header_line_no}: requirements table does not define any URD-xxx requirements")

    # Monotonic FS-001 invariant: always include every visible URD-xxx across intent.md
    intent_urds.update(extract_ids(URD_RE, visible_id_text(intent_text)))

    if not intent_urds and not errors:
        return ["intent.md does not define any URD-xxx requirements"]

    mapped_pairs, spec_errors = parse_spec_urd_fs_mapping(spec_text)
    errors.extend(spec_errors)
    if intent_urds:
        mapped_urds = {urd for urd, _ in mapped_pairs}
        missing = sorted(intent_urds - mapped_urds)
        if missing:
            errors.append(f"URD-xxx without an FS mapping in spec.md: {', '.join(missing)}")
    return errors


def _validate_spec_mapping_row(
    cells: list[str],
    line_no: int,
    pairs: set[tuple[str, str]],
    errors: list[str],
) -> None:
    if len(cells) < 2:
        errors.append(
            f"spec.md:{line_no}: Requirement-to-Spec Mapping row has fewer than 2 columns (expected minimum 2 cells)"
        )
        return
    urds, urd_ok = parse_id_cell(cells[0], URD_FULL_RE)
    fss, fs_ok = parse_id_cell(cells[1], FS_FULL_RE)
    if not urd_ok or not urds:
        errors.append(f"spec.md:{line_no}: Requirement-to-Spec Mapping row missing valid URD-xxx in column 1")
    if not fs_ok or not fss:
        errors.append(f"spec.md:{line_no}: Requirement-to-Spec Mapping row missing valid FS-xxx in column 2")
    if urd_ok and fs_ok:
        for u in urds:
            for f in fss:
                pairs.add((u, f))


def parse_spec_urd_fs_mapping(spec_text: str) -> tuple[set[tuple[str, str]], list[str]]:
    """Read URD/FS pairs and enforce canonical table structure and valid rows in Requirement-to-Spec Mapping."""
    scanned = scan_markdown_lines(spec_text)
    in_mapping = False
    found_mapping = False
    spec_state = "before_table"  # before_table | expect_sep | active | active_unheaded | after_table
    header_cols = 0
    header_line_no = 0
    pairs: set[tuple[str, str]] = set()
    errors = visibility_errors(spec_text, "spec.md")

    for line_no, raw, is_comment_only in scanned:
        line = raw.strip()
        if re.match(r"^##[ \t]+Requirement-to-Spec Mapping[ \t]*$", line):
            if in_mapping and spec_state == "expect_sep":
                errors.append(f"spec.md:{header_line_no}: Requirement-to-Spec Mapping missing canonical separator row")
            if found_mapping:
                errors.append(f"spec.md:{line_no}: Duplicate '## Requirement-to-Spec Mapping' heading")
                in_mapping = False
            else:
                in_mapping = True
                found_mapping = True
                spec_state = "before_table"
                header_cols = 0
                header_line_no = 0
            continue
        if not in_mapping:
            continue
        if re.match(r"^##\s+", line):
            if spec_state == "expect_sep":
                errors.append(f"spec.md:{header_line_no}: Requirement-to-Spec Mapping missing canonical separator row")
            in_mapping = False
            continue
        if is_comment_only:
            if spec_state == "expect_sep":
                errors.append(f"spec.md:{header_line_no}: Requirement-to-Spec Mapping missing canonical separator row")
                spec_state = "active_unheaded"
            continue
        if not line:
            if spec_state == "expect_sep":
                errors.append(f"spec.md:{header_line_no}: Requirement-to-Spec Mapping missing canonical separator row")
                spec_state = "after_table"
            elif spec_state in {"active", "active_unheaded"}:
                spec_state = "after_table"
            continue
        if not line.startswith("|"):
            if spec_state == "expect_sep":
                errors.append(f"spec.md:{header_line_no}: Requirement-to-Spec Mapping missing canonical separator row")
                spec_state = "after_table"
            elif spec_state in {"active", "active_unheaded"}:
                spec_state = "after_table"
            continue

        cells = table_cells(line)
        if spec_state == "before_table":
            if _is_spec_mapping_header(cells):
                spec_state = "expect_sep"
                header_cols = len(cells)
                header_line_no = line_no
                continue
            errors.append(f"spec.md:{line_no}: Requirement-to-Spec Mapping missing canonical header row")
            spec_state = "active_unheaded"
        elif spec_state == "expect_sep":
            if is_separator_row(cells) and len(cells) == header_cols:
                spec_state = "active"
                continue
            errors.append(f"spec.md:{line_no}: Requirement-to-Spec Mapping missing canonical separator row")
            spec_state = "active_unheaded"
            if is_separator_like(cells):
                continue
        elif spec_state == "after_table":
            errors.append(f"spec.md:{line_no}: Requirement-to-Spec Mapping unexpected table row after mapping table")

        _validate_spec_mapping_row(cells, line_no, pairs, errors)

    if in_mapping and spec_state == "expect_sep":
        errors.append(f"spec.md:{header_line_no}: Requirement-to-Spec Mapping missing canonical separator row")
    return pairs, errors


def parse_spec_urd_fs_pairs(spec_text: str) -> set[tuple[str, str]]:
    """Read URD and FS IDs from the first two columns of the canonical mapping table."""
    pairs, _ = parse_spec_urd_fs_mapping(spec_text)
    return pairs


def parse_traceability_matrix(
    report_text: str,
    defined_ids: set[str],
) -> tuple[dict[str, set[str]], set[tuple[str, str]], list[str]]:
    """Parse Section 12 Traceability Matrix mapping FS-xxx -> TC-xxx, (URD, FS) pairs, and Covered status."""
    fs_to_tcs, urd_fs_pairs, errors, _ = _parse_s12(report_text, defined_ids, allow_partial=False)
    if not any("missing '## Section 12: Traceability Matrix'" in err for err in errors) and not fs_to_tcs:
        errors.append("test-report.md: Section 12 Traceability Matrix contains no FS-xxx mappings")
    return fs_to_tcs, urd_fs_pairs, errors


def check_spec_downstream(spec_text: str, tasks_data: dict[str, Any], report_text: str) -> list[str]:
    """Verify full URD <-> FS -> TC -> TASK traceability across spec.md, test-report.md, and tasks.json."""
    spec_fs = extract_ids(FS_RE, visible_id_text(spec_text))
    if not spec_fs:
        return ["spec.md does not define any FS-xxx functions"]

    spec_pairs, spec_mapping_errors = parse_spec_urd_fs_mapping(spec_text)
    all_report_tcs = defined_test_case_ids(report_text)
    fs_to_tcs, report_pairs, errors = parse_traceability_matrix(report_text, all_report_tcs)
    errors.extend(spec_mapping_errors)

    if not spec_pairs:
        errors.append("spec.md Requirement-to-Spec Mapping contains no URD/FS pairs")
    missing_pairs = sorted(spec_pairs - report_pairs)
    extra_pairs = sorted(report_pairs - spec_pairs)
    if missing_pairs:
        formatted = ", ".join(f"{u}->{f}" for u, f in missing_pairs)
        errors.append(f"(URD, FS) pairs in spec.md missing from test-report.md Section 12: {formatted}")
    if extra_pairs:
        formatted = ", ".join(f"{u}->{f}" for u, f in extra_pairs)
        errors.append(f"(URD, FS) pairs in test-report.md Section 12 do not match spec.md: {formatted}")

    task_fs: set[str] = set()
    fs_to_task_tcs: dict[str, set[str]] = {}
    for idx, task in enumerate(tasks_data.get("tasks", [])):
        if not isinstance(task, dict):
            continue
        tid = str(task.get("task_id") or f"tasks[{idx}]")
        t_fs = [str(fs) for fs in task.get("fs_refs", [])]
        t_tcs = [str(tc) for tc in task.get("test_refs", [])]
        if not t_tcs:
            errors.append(f"{tid} has empty test_refs")
        for tc in t_tcs:
            if tc not in all_report_tcs:
                errors.append(f"{tid} references undefined test case ID in test-report.md: {tc}")
            for fs in t_fs:
                allowed = fs_to_tcs.get(fs)
                if allowed is not None and tc not in allowed:
                    errors.append(f"{tid} links {tc} to {fs}, which is not mapped in Section 12 Traceability Matrix")
        task_fs.update(t_fs)
        for fs in t_fs:
            fs_to_task_tcs.setdefault(fs, set()).update(t_tcs)

    missing_in_tasks = sorted(spec_fs - task_fs)
    if missing_in_tasks:
        errors.append(f"FS-xxx missing from tasks.json: {', '.join(missing_in_tasks)}")
    missing_in_report = sorted(spec_fs - set(fs_to_tcs))
    if missing_in_report:
        errors.append(f"FS-xxx missing from test-report.md Section 12: {', '.join(missing_in_report)}")

    for fs_id, expected_tcs in sorted(fs_to_tcs.items()):
        covered_tcs = fs_to_task_tcs.get(fs_id, set())
        missing_tcs = sorted(expected_tcs - covered_tcs)
        if missing_tcs:
            errors.append(f"TC-xxx in test-report.md for {fs_id} missing from tasks.json test_refs: {', '.join(missing_tcs)}")

    return errors


DIGEST_FILE = "change-digest.md"
# Unfilled markers copied from docs/templates/change-digest.template.md. The date and file-path
# placeholders are anchored to the template's own line shapes so prose that merely mentions
# "YYYY-MM-DD HH:mm:ss" or "path/to/file" is not a false positive.
DIGEST_PLACEHOLDER_RE = re.compile(
    r"^- \*\*Date[^\n]*YYYY-MM-DD"
    r"|^\| `path/to/file` \|"
    r"|\[(?:อธิบาย|สิ่งใหม่|เพิ่มฟังก์ชัน|เหตุผล|ขั้นที่|ระบุคำสั่ง)",
    re.MULTILINE,
)
DIGEST_SECTION_NUMBERS = (1, 2, 3, 4, 5)


def _mask_code_fences(text: str) -> str:
    """Replace every line inside a ``` / ~~~ fence with a neutral token so headings in code are ignored.

    The token still counts as section content, so a section whose body is only a code block is not empty.
    """
    out: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        stripped = line.lstrip()
        marker = stripped[:3]
        if fence is None and marker in ("```", "~~~"):
            fence = marker
            out.append("codeblock")
        elif fence is not None:
            if stripped.startswith(fence):
                fence = None
            out.append("codeblock")
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def _has_content(body: str) -> bool:
    """True when a body has at least one non-heading line containing a letter or digit."""
    return any(re.search(r"\w", ln) for ln in body.splitlines() if not ln.lstrip().startswith("#"))


def _section_body(digest_text: str, number: int) -> str:
    """Return the text between the `## <number>.` heading and the next `#`/`##` heading (or EOF)."""
    match = re.search(rf"^## {number}\.[^\n]*\n(.*?)(?=^#{{1,2}} |\Z)", digest_text, re.MULTILINE | re.DOTALL)
    return match.group(1) if match else ""


def check_change_digest(digest_text: str) -> list[str]:
    """Reject an empty, stub, or still-templated Change Digest (required sections + placeholder check)."""
    if not digest_text.strip():
        return [f"{DIGEST_FILE} is empty"]
    errors: list[str] = []
    structure = _mask_code_fences(digest_text)
    missing = [n for n in DIGEST_SECTION_NUMBERS if not re.search(rf"^## {n}\.", structure, re.MULTILINE)]
    if missing:
        errors.append(f"{DIGEST_FILE} is missing required section(s): " + ", ".join(f"## {n}." for n in missing))
    empty = [
        n
        for n in DIGEST_SECTION_NUMBERS
        if n not in missing and not _has_content(_section_body(structure, n))
    ]
    if empty:
        errors.append(f"{DIGEST_FILE} has section(s) with no content: " + ", ".join(f"## {n}." for n in empty))
    leftovers = sorted({m.group(0).strip() for m in DIGEST_PLACEHOLDER_RE.finditer(digest_text)})
    if leftovers:
        errors.append(f"{DIGEST_FILE} still contains template placeholder(s): {', '.join(leftovers)}")
    return errors


def validate_work_item_dir(
    work_dir: Path, require_review: bool = False, require_digest: bool = False
) -> list[str]:
    """Validate artifact presence and cross-artifact URD <-> FS -> TC -> TASK traceability in work_dir."""
    if not work_dir.is_dir():
        return [f"Work item directory not found: {work_dir}"]

    required_files = ["intent.md", "spec.md", "test-report.md", "tasks.json"]
    if require_review:
        required_files.append("REVIEW.md")
    if require_digest:
        required_files.append(DIGEST_FILE)

    errors: list[str] = []
    for fname in required_files:
        if not (work_dir / fname).is_file():
            errors.append(f"Missing required artifact: {fname}")
    if errors:
        return errors

    intent_text = (work_dir / "intent.md").read_text(encoding="utf-8")
    spec_text = (work_dir / "spec.md").read_text(encoding="utf-8")
    report_text = (work_dir / "test-report.md").read_text(encoding="utf-8")
    tasks_data = json.loads((work_dir / "tasks.json").read_text(encoding="utf-8"))

    errors.extend(check_intent_to_spec(intent_text, spec_text))
    errors.extend(check_spec_downstream(spec_text, tasks_data, report_text))
    if require_digest:
        errors.extend(check_change_digest((work_dir / DIGEST_FILE).read_text(encoding="utf-8")))
    return list(dict.fromkeys(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate cross-artifact traceability for a work item directory.")
    parser.add_argument("work_dir", type=Path, nargs="?", help="Path to work/INT-xxx directory")
    parser.add_argument("--require-review", action="store_true", help="Require REVIEW.md presence (Gate 3)")
    parser.add_argument(
        "--require-digest", action="store_true", help="Require a filled change-digest.md (High-Risk / Framework tier)"
    )
    parser.add_argument(
        "--digest-file",
        type=Path,
        help="Validate a standalone Change Digest (e.g., docs/handoff/*-digest.md for changes without a work item)",
    )
    args = parser.parse_args(argv)
    if args.work_dir is None and args.digest_file is None:
        parser.error("provide a work item directory and/or --digest-file")
    if args.work_dir is None and (args.require_review or args.require_digest):
        parser.error("--require-review/--require-digest need a work item directory (they do not apply to --digest-file)")

    errors: list[str] = []
    if args.work_dir is not None:
        errors.extend(
            validate_work_item_dir(
                args.work_dir, require_review=args.require_review, require_digest=args.require_digest
            )
        )
    if args.digest_file is not None:
        if args.digest_file.is_file():
            errors.extend(check_change_digest(args.digest_file.read_text(encoding="utf-8")))
        else:
            errors.append(f"Digest file not found: {args.digest_file}")
    if errors:
        print("Work item validation FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"Work item validation PASSED ({args.work_dir or args.digest_file})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
