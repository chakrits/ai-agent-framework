"""Read canonical QA report tables, Markdown visibility, and traceability rows."""

from __future__ import annotations

import re
from bisect import bisect_left

TEST_CASE_ID_RE = re.compile(
    r"(?<![\w-])(?:TC-(?:HC|NEG|BVA|EP|API|PERF|SEC)|EXP|UNIT)-[0-9]{3,}(?![\w-])"
)
TEST_CASE_ID_FULL_RE = re.compile(r"^(?:TC-(?:HC|NEG|BVA|EP|API|PERF|SEC)|EXP|UNIT)-[0-9]{3,}$")
URD_RE = re.compile(r"\bURD-[0-9]{3,}\b")
FS_RE = re.compile(r"\bFS-[0-9]{3,}\b")
URD_FULL_RE = re.compile(r"^URD-[0-9]{3,}$")
FS_FULL_RE = re.compile(r"^FS-[0-9]{3,}$")
SECTION_RE = re.compile(r"^## Section ([0-9]+):")
_SEPARATOR_CELL_RE = re.compile(r"^:?-{3,}:?$")
_FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_FENCE_CLOSE_RE = re.compile(r" {0,3}(`+|~+)[ \t]*")
_QUOTE_PREFIX_RE = re.compile(r"^(?: {0,3}>[ \t]?)+")
_ATX_HEADING_RE = re.compile(r"^ {0,3}#{1,6}(?:[ \t]|$)")
_THEMATIC_BREAK_RE = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_SETEXT_UNDERLINE_RE = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")
_LIST_ITEM_RE = re.compile(r"^( *)([-+*]|[0-9]{1,9}[.)])([ \t]+)(?=\S)")
_HTML_COMMENT_BLOCK_RE = re.compile(r"^ {0,3}<!--")
_BACKTICK_RUN_RE = re.compile(r"`+")

DEFINITION_HEADERS = {
    5: "Test Case ID",
    6: "Test Case ID",
    7: "Test Case ID",
    8: "Test Case IDs",
    9: "Test Case ID",
    11: "Charter ID",
    13: "Test Case ID",
}
_S12_HEADER_COL1 = {"requirement id", "urd id", "requirement", "urd"}
_S12_HEADER_COL2 = {"fs reference", "function id", "fs id", "function", "fs"}
_S12_HEADER_COL4 = {"test case ids", "test case id", "test cases"}


def _is_escaped(line: str, idx: int) -> bool:
    bs = 0
    pos = idx - 1
    while pos >= 0 and line[pos] == "\\":
        bs += 1
        pos -= 1
    return bs % 2 == 1


def _backtick_runs(text: str) -> dict[int, list[int]]:
    """Start offsets of every maximal backtick run, grouped by run length."""
    runs: dict[int, list[int]] = {}
    for run in _BACKTICK_RUN_RE.finditer(text):
        runs.setdefault(len(run[0]), []).append(run.start())
    return runs


def _closing_run_end(runs: dict[int, list[int]], start: int, length: int) -> int:
    """Return index immediately after a matching CommonMark closing backtick run, or -1."""
    starts = runs.get(length, [])
    at = bisect_left(starts, start)
    return starts[at] + length if at < len(starts) else -1


def _physical_lines(text: str) -> list[str]:
    """Only Markdown line endings can start a block."""
    return text.replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n").split("\n") if text else []


_SPECIAL_BREAK = re.compile(r"[\v\f\x1c-\x1e\x85\u2028\u2029]")
_RAW_BLOCK = re.compile(r"^\s*</?[a-zA-Z][\w-]*(?=[\s/>]|$)")
_TAG = re.compile(r"<(/?)([a-zA-Z][\w-]*)(?=[\s/>]|$)[^<>]*(?:>|$)")
_VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())
_NESTED_BLOCK = re.compile(r"^\s*(?:>\s*|(?:[-*+]|\d+[.)])\s+)+(?:`{3,}|~{3,}|<!--)")
_TAG_TICK = re.compile(r"<[^<>`\n]*`[^<>\n]*>")
_EVIDENCE = re.compile(r"\b(?:URD|FS|TC|EXP|UNIT)-|^\s*\||^## Section ")


def _uncertain_lines(text: str) -> set[int]:
    """Locate unsupported boundaries before crediting evidence. Never echo source text."""
    lines = _physical_lines(text)
    uncertain: set[int] = set()
    containers: list[tuple[str, int]] = []
    list_item = False
    inline_risk = False
    scanned, opaque = _scan_lines(text, uncertain)
    for number, visible, _ in scanned:
        line = lines[number - 1]
        if not line.strip():
            inline_risk = False
            continue
        # An opener within a raw container cannot establish a trusted example.
        if containers and (_FENCE_OPEN_RE.match(line) or "<!--" in line):
            uncertain.update((containers[0][1], number))
        if number in opaque and not containers and not (list_item and line.startswith((" ", "\t"))):
            list_item = False
            inline_risk = False
            continue
        if containers or _RAW_BLOCK.match(visible):
            if containers and _EVIDENCE.search(line):
                uncertain.update((containers[0][1], number))
            for tag in _TAG.finditer(visible):
                name = tag[2].lower()
                # An incomplete opener can enclose evidence on following lines.
                # Only a complete closing tag can release that obligation.
                if tag[1] and not tag[0].endswith(">"):
                    continue
                if tag[1]:
                    if containers and name == containers[-1][0]:
                        containers.pop()
                elif name not in _VOID and not tag[0].endswith("/>"):
                    containers.append((name, number))
            if containers and _EVIDENCE.search(line):
                uncertain.add(number)
        if _SPECIAL_BREAK.search(line) and (_EVIDENCE.search(line) or "<!--" in line or "|" in line):
            uncertain.add(number)
        if _NESTED_BLOCK.match(line) or (
            list_item and line.startswith((" ", "\t")) and line.lstrip().startswith(("```", "~~~", "<!--"))
        ):
            if "<!--" not in line or "-->" not in line or _EVIDENCE.search(visible):
                uncertain.add(number)
        if not line.startswith((" ", "\t")):
            list_item = bool(_LIST_ITEM_RE.match(line) or line.startswith(">"))
        inline_risk |= bool(_TAG_TICK.search(line))
        if inline_risk and "<!--" in line and _EVIDENCE.search(line):
            uncertain.add(number)
    return uncertain


def visibility_errors(text: str, artifact: str) -> list[str]:
    bad = _uncertain_lines(text)
    return [f"{artifact}:{n}: ambiguous evidence boundary; move evidence to a top-level block"
            for n in sorted(bad)]


def scan_markdown_lines(text: str) -> list[tuple[int, str, bool]]:
    """Return 1-based (line_no, visible_text, is_comment_only) excluding HTML comments and fenced blocks."""
    return _scan_lines(text)[0]


def _scan_lines(text: str, bad: set[int] | None = None) -> tuple[list[tuple[int, str, bool]], set[int]]:
    """Line-local scan, plus the line numbers owned by a fence or an HTML comment block."""
    out: list[tuple[int, str, bool]] = []
    opaque: set[int] = set()
    in_comment = False
    html_block = False  # the open comment is a real HTML block, not a tab-indented continuation
    fence_char: str | None = None
    fence_len = 0

    for idx, line in enumerate(_physical_lines(text), start=1):
        if fence_char is not None:
            opaque.add(idx)
            closer = _FENCE_CLOSE_RE.fullmatch(line)
            if closer and closer[1][0] == fence_char and len(closer[1]) >= fence_len:
                fence_char = None
                fence_len = 0
            out.append((idx, "", False))
            continue

        had_comment = False
        closed_multiline_comment = False
        if in_comment:
            if html_block:
                opaque.add(idx)
            had_comment = True
            end_idx = line.find("-->")
            if end_idx == -1:
                out.append((idx, "", True))
                continue
            line = line[end_idx + 3 :]
            in_comment = False
            closed_multiline_comment = True

        if not closed_multiline_comment:
            opener = _FENCE_OPEN_RE.match(line)
            if opener and (opener[1][0] == "~" or "`" not in opener[2]):
                opened_at = idx
                fence_char = opener[1][0]
                fence_len = len(opener[1])
                opaque.add(idx)
                out.append((idx, "", False))
                continue

        # HTML block type 2: a comment that starts the line interrupts any paragraph.
        if _HTML_COMMENT_BLOCK_RE.match(line):
            opaque.add(idx)

        cleaned_parts: list[str] = []
        pos = 0
        runs: dict[int, list[int]] | None = None
        start_idx = -1
        tick_idx = -1
        n = len(line)
        while pos < n:
            if start_idx < pos:
                start_idx = line.find("<!--", pos)
            if start_idx == -1:
                cleaned_parts.append(line[pos:])
                break
            if tick_idx < pos:
                tick_idx = line.find("`", pos)
                tick_idx = n if tick_idx == -1 else tick_idx  # remember "none left"
            if tick_idx < start_idx:
                if _is_escaped(line, tick_idx):
                    cleaned_parts.append(line[pos : tick_idx + 1])
                    pos = tick_idx + 1
                    continue
                run_end = tick_idx + 1
                while run_end < n and line[run_end] == "`":
                    run_end += 1
                runs = _backtick_runs(line) if runs is None else runs
                close_end = _closing_run_end(runs, run_end, run_end - tick_idx)
                if close_end != -1:
                    cleaned_parts.append(line[pos:close_end])
                    pos = close_end
                    continue
                cleaned_parts.append(line[pos:run_end])
                pos = run_end
                continue

            if _is_escaped(line, start_idx):
                cleaned_parts.append(line[pos : start_idx + 4])
                pos = start_idx + 4
                continue
            if line.startswith("<!-->", start_idx):
                had_comment = True
                cleaned_parts.append(line[pos:start_idx])
                cleaned_parts.append(" ")
                pos = start_idx + 5
                continue
            if line.startswith("<!--->", start_idx):
                had_comment = True
                cleaned_parts.append(line[pos:start_idx])
                cleaned_parts.append(" ")
                pos = start_idx + 6
                continue
            end_idx = line.find("-->", start_idx + 4)
            if end_idx == -1:
                prefix = line[pos:start_idx]
                prior_visible = "".join(cleaned_parts) + prefix
                can_open_multiline = (not prior_visible.strip()) and (had_comment or start_idx <= 3)
                if can_open_multiline:
                    had_comment = True
                    cleaned_parts.append(prefix)
                    opened_at = idx
                    in_comment = True
                    html_block = idx in opaque
                else:
                    cleaned_parts.append(line[pos:])
                break
            had_comment = True
            cleaned_parts.append(line[pos:start_idx])
            cleaned_parts.append(" ")
            pos = end_idx + 3

        visible = "".join(cleaned_parts)
        is_comment_only = had_comment and not visible.strip()
        out.append((idx, visible, is_comment_only))

    if bad is not None and (in_comment or fence_char):
        bad.add(opened_at)
    return out, opaque


def _interrupting_list_item(body: str, parent: re.Match[str] | None) -> bool:
    """True when a list marker on this line ends the paragraph that began with the cached marker."""
    item = _LIST_ITEM_RE.match(body)
    if not item:
        return False
    indent = len(item[1])
    if indent > 3 and not (parent and indent < len(parent[0]) + 4):
        return False  # indented too far: a continuation line
    marker = item[2]
    if marker in {"-", "+", "*", "1.", "1)"}:
        return True
    return bool(parent) and parent[2][0].isdigit()  # sibling of an ordered list


def _paragraph_blocks(lines: list[str], opaque: set[int]) -> list[str]:
    """Join the lines that may share one inline code span (paragraph or list-item continuation).

    Where CommonMark is unclear to this subset reader it joins: the caller only adds text, so an
    extra join can at most require one more ID, while an extra split can lose a visible one.
    """
    blocks: list[str] = []
    current: list[str] = []
    parent = None
    in_quote = False
    in_table = False

    def flush() -> None:
        if current:
            blocks.append("\n".join(current))
            current.clear()

    for index, line in enumerate(lines):
        if index + 1 in opaque:
            flush()
            in_table = False
            continue
        quote = _QUOTE_PREFIX_RE.match(line)
        body = line[quote.end() :] if quote else line
        if quote and not in_quote:
            flush()
        in_quote = bool(quote) or (in_quote and bool(current))

        if not body.strip():
            flush()
            in_table = False
            continue
        if _RAW_BLOCK.match(body) or _ATX_HEADING_RE.match(body) or _THEMATIC_BREAK_RE.match(body):
            flush()
            in_table = False
            blocks.append(body)
            continue

        if body.lstrip().startswith("|"):
            # A GFM table needs a header row followed by a delimiter row with the same cell count.
            cells = table_cells(body)
            follower = table_cells(lines[index + 1]) if index + 1 < len(lines) else []
            in_table = in_table or (is_separator_row(follower) and len(follower) == len(cells))
            if in_table:
                flush()
                blocks.append(body)
                continue
        else:
            in_table = False

        if current and _interrupting_list_item(body, parent):
            flush()
        if not current:
            parent = _LIST_ITEM_RE.match(body)
        current.append(body)
        # Unindented lazy continuation in a list is not a setext heading.
        if body.strip() != "-" and _SETEXT_UNDERLINE_RE.match(body) and (quote or not parent or body.startswith(" ")):
            flush()

    flush()
    return blocks


def _code_span_contents(block: str) -> list[str]:
    """Contents of CommonMark inline code spans in one block, ignoring backticks inside HTML comments."""
    runs = _backtick_runs(block)

    contents: list[str] = []
    end = len(block)
    pos = 0
    comment = tick = -1
    comment_can_close = True
    while pos < end:
        if tick < pos:
            tick = block.find("`", pos)
            tick = end if tick == -1 else tick
        if comment < pos:
            comment = block.find("<!--", pos)
            comment = end if comment == -1 else comment
        if tick == end:
            break

        if comment < tick:
            if _is_escaped(block, comment) or not comment_can_close:
                pos = comment + 4
                continue
            # "<!-->" and "<!--->" are complete comments, so the search overlaps the opener.
            close = block.find("-->", comment + 2)
            if close == -1:
                comment_can_close = False
                pos = comment + 4
            else:
                pos = close + 3
            continue

        if _is_escaped(block, tick):
            pos = tick + 1
            continue
        run_end = tick + 1
        while run_end < end and block[run_end] == "`":
            run_end += 1
        length = run_end - tick
        close_end = _closing_run_end(runs, run_end, length)
        if close_end == -1:
            pos = run_end
            continue
        contents.append(block[run_end : close_end - length])
        pos = close_end
    return contents


def visible_id_text(text: str) -> str:
    """Visible text for finding required IDs: the line-local scan plus multiline code span contents.

    The second pass only adds text, so it can raise a requirement and never removes one. Table rows,
    definitions and Section 12 keep the stricter line-local scan.
    """
    scanned, opaque = _scan_lines(text)
    parts = [visible for _, visible, _ in scanned]
    for block in _paragraph_blocks(_physical_lines(text), opaque):
        parts.extend(_code_span_contents(block))
    return "\n".join(parts)


def visible_lines(text: str) -> list[tuple[int, str]]:
    """Return 1-based (line_no, visible_text) excluding HTML comments and fenced code blocks."""
    return [(idx, visible) for idx, visible, _ in scan_markdown_lines(text)]


def table_cells(line: str) -> list[str]:
    row = line.strip()
    if not row.startswith("|"):
        return []
    return [cell.strip() for cell in row[1:].removesuffix("|").split("|")]


def is_separator_row(cells: list[str]) -> bool:
    """True when a parsed pipe row is a complete Markdown alignment separator (e.g. | :--- | :---: |)."""
    return bool(cells) and all(_SEPARATOR_CELL_RE.match(c) for c in cells)


def is_separator_like(cells: list[str]) -> bool:
    """True when a parsed pipe row resembles a separator (complete or sparse) for error suppression."""
    return (
        bool(cells)
        and all(c == "" or bool(_SEPARATOR_CELL_RE.match(c)) for c in cells)
        and any(bool(_SEPARATOR_CELL_RE.match(c)) for c in cells)
    )


def _is_s12_header(cells: list[str]) -> bool:
    return (
        len(cells) >= 5
        and cells[0].casefold() in _S12_HEADER_COL1
        and cells[1].casefold() in _S12_HEADER_COL2
        and cells[3].casefold() in _S12_HEADER_COL4
        and cells[4].casefold() == "status"
    )


def parse_id_cell(cell: str, full_pattern: re.Pattern[str]) -> tuple[set[str], bool]:
    """Parse plain or backticked comma-separated IDs and report whether every token is well-formed."""
    raw = cell.strip()
    if not raw:
        return set(), False
    ids: set[str] = set()
    all_valid = True
    for part in raw.split(","):
        tok = part.strip()
        if len(tok) >= 2 and tok.startswith("`") and tok.endswith("`"):
            tok = tok[1:-1].strip()
        if tok and full_pattern.fullmatch(tok):
            ids.add(tok)
        else:
            all_valid = False
    return ids, all_valid and bool(ids)


def defined_test_case_ids(report_text: str) -> set[str]:
    """Collect IDs from visible canonical definition tables (header + separator required)."""
    ids: set[str] = set()
    header = ""
    table_state = "outside"  # outside | other_table | expect_sep | active
    pending_col: int | None = None
    header_cols = 0
    column: int | None = None

    uncertain = _uncertain_lines(report_text)
    for number, line, is_comment_only in scan_markdown_lines(report_text):
        if number in uncertain or line.startswith(("    ", "\t")):
            table_state = "outside"
            continue
        if is_comment_only:
            if table_state == "expect_sep":
                table_state = "outside"
                pending_col = None
                header_cols = 0
            continue

        stripped = line.strip()
        section = SECTION_RE.match(stripped)
        if section:
            header = DEFINITION_HEADERS.get(int(section[1]), "")
            table_state = "outside"
            pending_col = None
            header_cols = 0
            column = None
            continue
        if re.match(r"^##\s+", stripped):
            header = ""
            table_state = "outside"
            pending_col = None
            header_cols = 0
            column = None
            continue

        cells = table_cells(line)
        if not cells:
            table_state = "outside"
            pending_col = None
            header_cols = 0
            column = None
            continue

        if table_state == "outside":
            if header and header in cells:
                col_idx = cells.index(header)
                if col_idx == 0 or header == "Test Case IDs":
                    table_state = "expect_sep"
                    pending_col = col_idx
                    header_cols = len(cells)
                else:
                    table_state = "other_table"
            else:
                table_state = "other_table"
        elif table_state == "other_table":
            continue
        elif table_state == "expect_sep":
            if is_separator_row(cells) and len(cells) == header_cols:
                table_state = "active"
                column = pending_col
            else:
                table_state = "other_table"
                pending_col = None
                header_cols = 0
        elif table_state == "active":
            if column is not None and column < len(cells):
                cell_ids, ok = parse_id_cell(cells[column], TEST_CASE_ID_FULL_RE)
                if ok:
                    ids.update(cell_ids)
    return ids


def parse_traceability_matrix(
    report_text: str,
    defined_ids: set[str],
    *,
    allow_partial: bool,
    artifact: str = "test-report.md",
) -> tuple[dict[str, set[str]], set[tuple[str, str]], list[str], bool]:
    """Parse Section 12 Traceability Matrix with canonical table state, strict ID cells, and safe diagnostics."""
    scanned = scan_markdown_lines(report_text)
    boundary_errors = visibility_errors(report_text, artifact)
    in_s12 = False
    found_s12 = False
    s12_state = "before_table"  # before_table | expect_sep | active | active_unheaded | after_table
    header_cols = 0
    header_line_no = 0
    fs_to_tcs: dict[str, set[str]] = {}
    urd_fs_pairs: set[tuple[str, str]] = set()
    errors = boundary_errors
    has_any_urd = False

    for line_no, raw, is_comment_only in scanned:
        stripped = raw.strip()
        if stripped == "## Section 12: Traceability Matrix":
            if in_s12 and s12_state == "expect_sep":
                errors.append(
                    f"{artifact}:{header_line_no}: Section 12 Traceability Matrix missing canonical separator row"
                )
            if found_s12:
                errors.append(f"{artifact}:{line_no}: Duplicate '## Section 12: Traceability Matrix' heading")
                in_s12 = False
            else:
                in_s12 = True
                found_s12 = True
                s12_state = "before_table"
                header_cols = 0
                header_line_no = 0
            continue
        if not in_s12:
            if "|" in stripped:
                outside = stripped.strip("|").split("|")
                if (len(outside) >= 5 and URD_RE.search(outside[0]) and FS_RE.search(outside[1])
                        and any(cell.strip().casefold() == "gap" for cell in outside[4:])):
                    errors.append(f"{artifact}:{line_no}: misplaced Gap row outside Section 12")
            continue
        if re.match(r"^##\s+", stripped):
            if s12_state == "expect_sep":
                errors.append(
                    f"{artifact}:{header_line_no}: Section 12 Traceability Matrix missing canonical separator row"
                )
            if stripped != "## Section 13: Performance & Security Test Fundamentals":
                errors.append(f"{artifact}:{line_no}: unexpected heading inside Section 12")
            in_s12 = False
            continue
        if is_comment_only:
            if s12_state == "expect_sep":
                errors.append(
                    f"{artifact}:{header_line_no}: Section 12 Traceability Matrix missing canonical separator row"
                )
                s12_state = "active_unheaded"
            continue
        if "\\|" in stripped or ("|" in stripped and not stripped.startswith("|")):
            errors.append(f"{artifact}:{line_no}: use a top-level pipe row without escaped delimiters")
        if not stripped.startswith("|"):
            if s12_state == "expect_sep":
                errors.append(
                    f"{artifact}:{header_line_no}: Section 12 Traceability Matrix missing canonical separator row"
                )
                s12_state = "after_table"
            elif s12_state in {"active", "active_unheaded"}:
                s12_state = "after_table"
            continue

        cells = table_cells(stripped)
        if not cells:
            continue

        if s12_state == "before_table":
            if _is_s12_header(cells):
                s12_state = "expect_sep"
                header_cols = len(cells)
                header_line_no = line_no
                continue
            errors.append(f"{artifact}:{line_no}: Section 12 Traceability Matrix missing canonical header row")
            s12_state = "active_unheaded"
        elif s12_state == "expect_sep":
            if is_separator_row(cells) and len(cells) == header_cols:
                s12_state = "active"
                continue
            errors.append(f"{artifact}:{line_no}: Section 12 Traceability Matrix missing canonical separator row")
            s12_state = "active_unheaded"
            if is_separator_like(cells):
                continue
        elif s12_state == "after_table":
            errors.append(
                f"{artifact}:{line_no}: Section 12 Traceability Matrix unexpected table row after matrix table"
            )

        if header_cols and len(cells) > header_cols:
            errors.append(f"{artifact}:{line_no}: Section 12 row exceeds header width")
        if len(cells) < 5:
            errors.append(
                f"{artifact}:{line_no}: Section 12 Traceability Matrix row has fewer than 5 columns (expected minimum 5 cells)"
            )
            continue

        urd_ids, urd_ok = parse_id_cell(cells[0], URD_FULL_RE)
        fs_ids, fs_ok = parse_id_cell(cells[1], FS_FULL_RE)
        urd_label = ", ".join(sorted(urd_ids)) if urd_ids else "<missing URD>"
        fs_label = ", ".join(sorted(fs_ids)) if fs_ids else "<missing FS>"

        if not urd_ok or not urd_ids:
            errors.append(f"{artifact}:{line_no}: Section 12 Traceability Matrix row missing valid URD-xxx in column 1")
        if not fs_ok or not fs_ids:
            errors.append(f"{artifact}:{line_no}: Section 12 Traceability Matrix row missing valid FS-xxx in column 2")

        status_norm = cells[4].strip().casefold()
        if not status_norm:
            errors.append(f"{artifact}:{line_no}: Section 12 Traceability Matrix row ({urd_label} / {fs_label}) has empty status")
        elif status_norm == "gap":
            errors.append(
                f"{artifact}:{line_no}: Section 12 Traceability Matrix row ({urd_label} / {fs_label}) has uncovered 'Gap' status"
            )
        elif status_norm == "partial":
            if not allow_partial:
                errors.append(
                    f"{artifact}:{line_no}: Section 12 Traceability Matrix row ({urd_label} / {fs_label}) is not Covered (status: Partial)"
                )
        elif status_norm != "covered":
            errors.append(
                f"{artifact}:{line_no}: Section 12 Traceability Matrix row ({urd_label} / {fs_label}) has unrecognized status"
            )

        tc_cell_raw = cells[3].strip()
        if tc_cell_raw:
            tc_ids, tc_ok = parse_id_cell(tc_cell_raw, TEST_CASE_ID_FULL_RE)
            if not tc_ok:
                errors.append(
                    f"{artifact}:{line_no}: Traceability Matrix row ({urd_label} / {fs_label}) has invalid test case ID in column 4"
                )
        else:
            tc_ids, tc_ok = set(), True

        if status_norm == "covered" and not tc_ids and tc_ok:
            errors.append(
                f"{artifact}:{line_no}: Covered Traceability Matrix row ({urd_label} / {fs_label}) requires a test case ID"
            )
        for tc in sorted(tc_ids - defined_ids):
            errors.append(
                f"{artifact}:{line_no}: Traceability Matrix row ({urd_label} / {fs_label}) references undefined test case ID: {tc}"
            )

        has_any_urd = has_any_urd or bool(urd_ids)
        for u in urd_ids:
            for f in fs_ids:
                urd_fs_pairs.add((u, f))
        for fs_id in fs_ids:
            fs_to_tcs.setdefault(fs_id, set()).update(tc_ids)

    if in_s12 and s12_state == "expect_sep":
        errors.append(f"{artifact}:{header_line_no}: Section 12 Traceability Matrix missing canonical separator row")

    if not found_s12:
        return {}, set(), [f"{artifact} missing '## Section 12: Traceability Matrix'"], False
    return fs_to_tcs, urd_fs_pairs, errors, has_any_urd
