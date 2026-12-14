"""PLAN-017 Gate 2 Addendum 1. Each fixture declares work/report exits in that order."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_work_item as work  # noqa: E402
import qa_report as qa  # noqa: E402

MARKER = "HANDOFF_CANARY"


def cases():
    pilot = ROOT / "work/INT-001"
    report = (pilot / "test-report.md").read_text(encoding="utf-8")
    covered = next(row for row in report.splitlines() if row.startswith("| `URD-001` | `FS-001`"))
    gap = covered.replace("Covered", "Gap").replace("`CLI-001`", MARKER)
    for name, snippet in (
        ("V1-div", "<div>\n```\n</div>\n\nID\n\n```"),
        ("V1-article", "<article>\n```\n</article>\n\nID\n\n```"),
        ("V1-list", "- example\n  <!--\n\nID\n-->"),
        ("V1-unclosed", "~~~\nID"),
        ("V2-link", "<https://example.org/`> then `open\ntext <!-- ID -->`"),
        ("V2-attr", '<i title="`"> then `open\ntext <!-- ID -->`'),
        ("V3-list", "- stray `\n  ===\n  now `open\n  text <!-- ID -->`"),
        ("V3-quote", "> stray `\n> ===\n> now `open\n> text <!-- ID -->`"),
        ("V3-pre", "stray `\n<pre>\n</pre>\nnow `open\ntext <!-- ID -->`"),
    ):
        for artifact, ident in (("intent.md", "URD-999"), ("spec.md", "FS-999")):
            old = (pilot / artifact).read_text(encoding="utf-8")
            diagnostic = (artifact + ":", ident)
            if name in ("V1-div", "V1-article"):
                diagnostic = (f"{artifact}:{old.count(chr(10)) + 4}:",)
            yield name + artifact, artifact, old + "\n\n" + snippet.replace("ID", ident), (1, 0), diagnostic
    for label, row in (
        ("V1", "<div>\n```\n</div>\n\n" + gap + "\n\n```"),
        ("V5-leading", gap[1:]),
        ("V5-quote", "> " + gap),
        ("V5-escaped", gap.replace(" | Gap", " \\| Covered | Gap")),
        ("V6", "## Notes\n" + gap),
    ):
        for append in (False, True):
            text = (report.replace("\n\n## Section 13:", "\n" + row + "\n\n## Section 13:")
                    if append else report.replace(covered, row))
            line = text[:text.index(row)].count("\n") + 1
            yield label + str(append), "test-report.md", text, (1, 1), (f"test-report.md:{line}:",)
    for char in "\u2028\u2029\x85\v\f":
        for artifact, item in (("intent.md", "URD-999"), ("spec.md", "FS-999"), ("test-report.md", gap)):
            extra = f"note{char}<!--\n{item}\n-->"
            if artifact == "test-report.md":
                text = report.replace("\n\n## Section 13:", "\n" + extra + "\n\n## Section 13:")
            else:
                text = (pilot / artifact).read_text(encoding="utf-8") + "\n" + extra
            line = text[:text.index(extra)].count("\n") + 1
            yield f"V4-{ord(char)}{artifact}", artifact, text, (1, int(item == gap)), (f"{artifact}:{line}:",)
    for status in ("Covered", "Partial"):
        table = "<pre>\n| Test Case ID | Note |\n| --- | --- |\n| TC-HC-999 | example |\n</pre>\n"
        text = report.replace("## Section 6:", table + "\n## Section 6:")
        text = text.replace(covered, covered.replace("TC-HC-001", "TC-HC-999").replace("Covered", status))
        yield "V7-" + status, "test-report.md", text, (1, 1), ("undefined test case ID: TC-HC-999",)
        for tag in ("template", "article", "div><div></div"):
            nested = text.replace("<pre>", "<" + tag + ">").replace("</pre>", "</" + tag.split(">")[0] + ">")
            yield "V7-" + tag + status, "test-report.md", nested, (1, 1), ("undefined test case ID: TC-HC-999",)
    for extra in ("~~~md\n<pre>\nURD-999\n</pre>\n~~~", "<!--\n<pre>\nURD-999\n</pre>\n-->", "- <!-- plain note -->"):
        text = (pilot / "intent.md").read_text(encoding="utf-8") + "\n\n" + extra
        yield "control-" + repr(extra), "intent.md", text, (0, 0), ()
    for label, text in (
        ("V5-wide", report.replace(covered, covered + " Gap |")),
        ("V6-misplaced", report + "\n" + gap + " notes |"),
    ):
        line = next(i for i, row in enumerate(text.splitlines(), 1) if " Gap |" in row)
        yield label, "test-report.md", text, (1, 1), (f"test-report.md:{line}:",)
    for tag in ("template", "div>\n<div></div", "template\n", 'template\n id="example"'):
        wrapped = report.replace("## Section 5:", "<" + tag + ">\n## Section 5:")
        wrapped = wrapped.replace("## Section 7:", "</" + tag.split(">")[0].split()[0] + ">\n## Section 7:")
        yield "V7-wrap-" + tag, "test-report.md", wrapped, (1, 1), ("undefined test case ID: TC-HC-001",)
    for ending in ("\n", "\r", "\r\n"):
        yield f"control-{ending!r}", "test-report.md", report.replace("\n", ending), (0, 0), ()
    for extra in ("<div>plain prose</div>", "<https://example.org/`>", "```txt\nURD-999\n```", "<!-- URD-999 -->"):
        text = (pilot / "intent.md").read_text(encoding="utf-8") + "\n\n" + extra
        yield "control-" + repr(extra), "intent.md", text, (0, 0), ()


def execute(root, artifact, text):
    with tempfile.TemporaryDirectory() as tmp:
        bundle = Path(tmp) / "INT-001"
        shutil.copytree(ROOT / "work/INT-001", bundle)
        (bundle / artifact).write_bytes(text.encode())
        return [subprocess.run(
            [sys.executable, "-B", root / "scripts" / script, *args],
            capture_output=True, text=True, env=dict(os.environ, SDLC_TRACE_LEVEL="off"), timeout=15,
        ) for script, args in (
            ("validate_work_item.py", [bundle]),
            ("validate-contracts.py", ["--tasks", bundle / "tasks.json", "--test-report", bundle / "test-report.md"]),
        )]


class VisibilityContract(unittest.TestCase):
    def test_profiles(self):
        for name, artifact, text, exits, diagnostics in cases():
            with self.subTest(case=name):
                for result, expected in zip(execute(ROOT, artifact, text), exits):
                    self.assertNotIn(MARKER, result.stdout + result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(result.returncode, expected, result.stderr)
                    if expected:
                        self.assertTrue(any(d in result.stderr for d in diagnostics), result.stderr)

    def test_hidden_definition(self):
        report = next(text for label, _, text, *_ in cases() if label == "V7-Covered")
        self.assertNotIn("TC-HC-999", qa.defined_test_case_ids(report))

    def test_work_growth(self):
        """Measure input lengths consumed by regex calls and explicit header scans."""
        original = qa._LIST_ITEM_RE

        class Marker:
            def match(self, line):
                costs.append(len(line))
                return original.match(line)

        class Header(str):
            def casefold(self):
                costs.append(len(self))
                return Header(super().casefold())

            def find(self, sub, start=0):
                costs.append(len(self) - start)
                return super().find(sub, start)

            def rfind(self, sub, start=0):
                costs.append(len(self) - start)
                return super().rfind(sub, start)

            def strip(self):
                costs.append(len(self))
                return Header(super().strip())

        for kind in ("2. x", "===", "missing", "suffix"):
            with self.subTest(shape=kind):
                totals = []
                for n in (128, 256, 512, 1024):
                    costs = []
                    if kind in ("2. x", "==="):
                        with patch.object(qa, "_LIST_ITEM_RE", Marker()):
                            qa._paragraph_blocks(["-" + " " * n + "x"] + [kind] * n, set())
                    else:
                        # A single unanchored regex call can conceal quadratic backtracking.
                        value = "(" * n if kind == "missing" else "Function ID (" + "x" * n + ")"
                        with patch.object(work.re, "sub", side_effect=AssertionError("unmetered regex")):
                            self.assertEqual(work._is_spec_mapping_header(["URD ID", Header(value)]), kind == "suffix")
                    totals.append(sum(costs))
                self.assertGreater(min(totals), 0)
                for small, large in zip(totals, totals[1:]):
                    self.assertLessEqual(large, small * 3, totals)
