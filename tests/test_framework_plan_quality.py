"""Unit tests for framework plan quality enforcement (PLAN-018 I0: C1-C6)."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_SPEC = importlib.util.spec_from_file_location("validate_pr_governance", ROOT / "scripts" / "validate-pr-governance.py")
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules["validate_pr_governance"] = _MOD
_SPEC.loader.exec_module(_MOD)


VALID_PLAN = """---
plan_id: PLAN-099
work_type: framework_change
risk_tier: high
---

# PLAN-099 — Sample

## W1 Contract inventory

| Baseline contract | Current behavior | Proposed delta and compatibility |
|---|---|---|
| `scripts/doctor.py` | existing | add check |

### Adapter × outcome

| Adapter | Allow | Warning | Deny | Internal error | Tracing off | Recorder failure |
|---|---|---|---|---|---|---|
| Local CLI | valid 0 | N/A no warning mode | invalid 1 + rule ID | nonzero | same exit | N/A no recorder |

## W2 Behavioral criteria

| ID | Required behavior | Negative or boundary | Independent oracle and evidence | Mutation |
|---|---|---|---|---|
| C1 | validates headings | missing heading fails | unit test fixture | count fenced headings |

### Recipient × payload

| Recipient | Permitted payload | Marker check |
|---|---|---|
| Terminal | safe relative path and rule ID | marker absent |

## W3 Claim scope and resource bounds

Measured on baseline tree.

| Data path | Proposed bound per invocation | Overflow behavior |
|---|---|---|
| Eligible plans | 32 files | reject 33rd |

## W4 Self-review and execution

Monotonicity: every prior rejection remains rejected.
Shortcut: compare legacy skip path against v0.7.0; only plan diagnostics differ.
"""


class TestFrameworkPlanQuality(unittest.TestCase):
    def test_section_boundaries(self) -> None:
        for heading in ("# Appendix", "## Appendix", "  ## Appendix", "### Details"):
            with self.subTest(heading=heading):
                text = VALID_PLAN.replace("Monotonicity:", heading + "\nMonotonicity:")
                errors = _MOD.validate_framework_plan_text(text, "plan")
                self.assertEqual(bool(errors), heading != "### Details")

    def test_nested_examples(self) -> None:
        for marker in ("```", "~~~"):
            opener = marker + marker[0] + "markdown\n"
            for inner in (marker, marker * 2 + " info", "    " + marker * 2, ""):
                with self.subTest(inner=inner):
                    text = opener + inner + "\n" + VALID_PLAN + marker * 2
                    self.assertTrue(_MOD.validate_framework_plan_text(text, "plan"))
            self.assertFalse(_MOD.validate_framework_plan_text(opener + marker * 2 + "\n" + VALID_PLAN, "plan"))

    def test_duplicate_scan_does_not_rescan_headings(self) -> None:
        searches = []
        def observe(frame, event, arg):
            if event == "c_call" and getattr(arg, "__name__", "") == "index" and isinstance(arg.__self__, list):
                searches.append(len(arg.__self__))

        previous = sys.getprofile()
        try:
            sys.setprofile(observe)
            errors = _MOD.validate_framework_plan_text("## W1\n" * 200, "plan")
        finally:
            sys.setprofile(previous)
        self.assertIn("PLAN_DUPLICATE_HEADING", errors[0])
        self.assertEqual(sum(searches), 0)

    def test_diagnostics_bounded_before_rendering(self) -> None:
        errors = _MOD.validate_framework_plan_text("## W1\n" * 200, "ท" * 100)
        self.assertEqual(len(errors), 20)
        self.assertIn("PLAN_DIAGNOSTICS_TRUNCATED", errors[-1])
        self.assertTrue(all(len(e.encode()) <= 256 for e in errors))

    def test_c1_valid_plan_and_real_plan_018_i0_pass(self) -> None:
        self.assertEqual(_MOD.validate_framework_plan_text(VALID_PLAN, "docs/plans/plan-099-sample.md"), [])
        self.assertEqual(
            _MOD.validate_explicit_plan_file("docs/plans/plan-018-i0-plan-quality.md", repo_root=ROOT),
            [],
        )
        self.assertEqual(
            _MOD.validate_explicit_plan_file("docs/templates/framework-plan.template.md", repo_root=ROOT),
            [],
        )

    def test_c1_missing_duplicate_order_empty_and_fenced_headings(self) -> None:
        # Missing W3
        no_w3 = VALID_PLAN.replace("## W3 Claim scope and resource bounds", "### W3 Claim scope")
        errs = _MOD.validate_framework_plan_text(no_w3, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_MISSING_HEADING" in e for e in errs))

        # Duplicate W2
        dup_w2 = VALID_PLAN + "\n## W2 Extra\nBody\n"
        errs = _MOD.validate_framework_plan_text(dup_w2, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_DUPLICATE_HEADING" in e for e in errs))

        # Out-of-order W3 before W2
        swapped = VALID_PLAN.replace("## W2 Behavioral criteria", "## W9 temp").replace("## W3 Claim scope and resource bounds", "## W2 Claim scope").replace("## W9 temp", "## W3 Behavioral criteria")
        errs = _MOD.validate_framework_plan_text(swapped, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_HEADING_ORDER" in e for e in errs))

        # Empty body under W1
        empty_w1 = VALID_PLAN.split("## W1")[0] + "## W1 Contract inventory\n<!-- comment only -->\n```md\n## W1 fenced\n```\n## W2" + VALID_PLAN.split("## W2", 1)[1]
        errs = _MOD.validate_framework_plan_text(empty_w1, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_EMPTY_SECTION" in e for e in errs))

        # Fenced ## W2 should NOT count as real heading, and extra ## W2 inside fence should NOT duplicate
        fenced_extra = VALID_PLAN + "\n```markdown\n## W2 Inside Fence\n```\n<!-- ## W2 Inside Comment -->\n"
        self.assertEqual(_MOD.validate_framework_plan_text(fenced_extra, "docs/plans/plan-099-sample.md"), [])

        fenced_only_w4 = VALID_PLAN.replace("## W4 Self-review and execution", "```md\n## W4 Self-review and execution\n```")
        errs = _MOD.validate_framework_plan_text(fenced_only_w4, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_MISSING_HEADING" in e for e in errs))

    def test_c2_tables_blank_todo_bare_na_and_embedded_pipe(self) -> None:
        # Missing Recipient table
        no_recip = VALID_PLAN.replace("| Recipient | Permitted payload | Marker check |", "| Who | What | Check |")
        errs = _MOD.validate_framework_plan_text(no_recip, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_MISSING_TABLE" in e for e in errs))

        # Blank cell
        blank_cell = VALID_PLAN.replace("| Local CLI | valid 0 |", "| Local CLI |  |")
        errs = _MOD.validate_framework_plan_text(blank_cell, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_BLANK_CELL" in e for e in errs))

        # TODO / TBD
        todo_cell = VALID_PLAN.replace("| Local CLI | valid 0 |", "| Local CLI | TBD |")
        errs = _MOD.validate_framework_plan_text(todo_cell, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_PLACEHOLDER_CELL" in e for e in errs))

        # Bare N/A fails, N/A with reason passes
        bare_na = VALID_PLAN.replace("N/A no warning mode", "N/A")
        errs = _MOD.validate_framework_plan_text(bare_na, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_BARE_NA_CELL" in e for e in errs))

        # Embedded pipe
        emb_pipe = VALID_PLAN.replace("marker absent", r"marker \| absent")
        errs = _MOD.validate_framework_plan_text(emb_pipe, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_EMBEDDED_PIPE" in e for e in errs))

        # Empty table (no data rows) and cell count mismatch
        empty_tbl = VALID_PLAN.replace("| Local CLI | valid 0 | N/A no warning mode | invalid 1 + rule ID | nonzero | same exit | N/A no recorder |", "")
        errs = _MOD.validate_framework_plan_text(empty_tbl, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_EMPTY_TABLE" in e for e in errs))

        bad_cols = VALID_PLAN.replace("| Local CLI | valid 0 | N/A no warning mode | invalid 1 + rule ID | nonzero | same exit | N/A no recorder |", "| Local CLI | valid 0 |")
        errs = _MOD.validate_framework_plan_text(bad_cols, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_TABLE_CELL_COUNT" in e for e in errs))

    def test_c3_monotonicity_and_shortcut_required(self) -> None:
        no_mono = VALID_PLAN.replace("Monotonicity: every prior rejection remains rejected.", "")
        errs = _MOD.validate_framework_plan_text(no_mono, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_MISSING_MONOTONICITY" in e for e in errs))

        tbd_mono = VALID_PLAN.replace("Monotonicity: every prior rejection remains rejected.", "Monotonicity: TBD")
        errs = _MOD.validate_framework_plan_text(tbd_mono, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_INVALID_MONOTONICITY" in e for e in errs))

        no_short = VALID_PLAN.replace("Shortcut: compare legacy skip path against v0.7.0; only plan diagnostics differ.", "")
        errs = _MOD.validate_framework_plan_text(no_short, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_MISSING_SHORTCUT" in e for e in errs))

        tbd_short = VALID_PLAN.replace("Shortcut: compare legacy skip path against v0.7.0; only plan diagnostics differ.", "Shortcut: N/A")
        errs = _MOD.validate_framework_plan_text(tbd_short, "docs/plans/plan-099-sample.md")
        self.assertTrue(any("PLAN_INVALID_SHORTCUT" in e for e in errs))

    def test_c5_legacy_exemptions_and_sibling_packet(self) -> None:
        self.assertIn("docs/plans/plan-016-guard-high-followup.md", _MOD.LEGACY_EXEMPT_PLANS)
        self.assertIn("docs/plans/plan-017-int-001-a1-alignment.md", _MOD.LEGACY_EXEMPT_PLANS)
        self.assertIn("docs/plans/plan-018-enforced-governance-telemetry-personas.md", _MOD.LEGACY_EXEMPT_PLANS)
        self.assertNotIn("docs/plans/plan-018-i0-plan-quality.md", _MOD.LEGACY_EXEMPT_PLANS)

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            plans = repo / "docs" / "plans"
            plans.mkdir(parents=True)
            # Legacy exempt file with old format passes in PR mode
            (plans / "plan-016-guard-high-followup.md").write_text("# Old format\n", encoding="utf-8")
            self.assertEqual(
                _MOD.evaluate_pr_governance(["docs/plans/plan-016-guard-high-followup.md"], repo_root=repo),
                [],
            )
            # Sibling packet (same number, different path) is NOT exempt!
            (plans / "plan-016-packet-b.md").write_text("# Old format\n", encoding="utf-8")
            errs = _MOD.evaluate_pr_governance(["docs/plans/plan-016-packet-b.md"], repo_root=repo)
            self.assertTrue(any("PLAN_MISSING_HEADING" in e for e in errs))

            # Explicit --plan-file checks even legacy exempt paths
            explicit_errs = _MOD.validate_explicit_plan_file("docs/plans/plan-016-guard-high-followup.md", repo_root=repo)
            self.assertTrue(any("PLAN_MISSING_HEADING" in e for e in explicit_errs))

    def test_c6_resource_bounds_and_planted_marker_privacy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            plans = repo / "docs" / "plans"
            plans.mkdir(parents=True)

            # 31, 32 valid plans pass; 33rd rejected before reading contents
            paths_32 = []
            for i in range(1, 33):
                rel = f"docs/plans/plan-{900 + i:03d}-test.md"
                (repo / rel).write_text(VALID_PLAN, encoding="utf-8")
                paths_32.append(rel)
            self.assertEqual(_MOD.evaluate_pr_governance(paths_32[:31], repo_root=repo), [])
            self.assertEqual(_MOD.evaluate_pr_governance(paths_32, repo_root=repo), [])

            rel_33 = "docs/plans/plan-933-test.md"
            # Intentionally invalid/missing 33rd: rejected by count cap before reading
            errs_33 = _MOD.evaluate_pr_governance(paths_32 + [rel_33], repo_root=repo)
            self.assertTrue(any("PLAN_TOO_MANY_FILES" in e for e in errs_33))

            # Byte bound: 262143, 262144 pass; 262145 (even invalid UTF-8 at tail) rejected as PLAN_OVERSIZE
            exact_pad = VALID_PLAN.encode("utf-8")
            pad_len_ok = 262_144 - len(exact_pad)  # W3 contract, independent of the implementation
            minus_one_file = plans / "plan-949-minusone.md"
            minus_one_file.write_bytes(exact_pad + (b" " * (pad_len_ok - 1)))
            self.assertEqual(_MOD.validate_explicit_plan_file("docs/plans/plan-949-minusone.md", repo_root=repo), [])

            ok_file = plans / "plan-950-exact.md"
            ok_file.write_bytes(exact_pad + (b" " * pad_len_ok))
            self.assertEqual(_MOD.validate_explicit_plan_file("docs/plans/plan-950-exact.md", repo_root=repo), [])

            over_file = plans / "plan-951-over.md"
            over_file.write_bytes(exact_pad + (b" " * pad_len_ok) + b"\xff")
            errs_over = _MOD.validate_explicit_plan_file("docs/plans/plan-951-over.md", repo_root=repo)
            self.assertTrue(any("PLAN_OVERSIZE" in e for e in errs_over))

            # Diagnostic count cap (19, 20 pass untruncated; 21 truncated) & byte cap (255, 256, 257)
            self.assertEqual(len(_MOD._cap_plan_diagnostics([f"d{i}" for i in range(19)])), 19)
            cap_20 = _MOD._cap_plan_diagnostics([f"d{i}" for i in range(20)])
            self.assertEqual(len(cap_20), 20)
            self.assertNotIn("PLAN_DIAGNOSTICS_TRUNCATED", cap_20[-1])
            self.assertEqual(len(_MOD._truncate_utf8("a" * 255, 256).encode("utf-8")), 255)
            self.assertEqual(len(_MOD._truncate_utf8("a" * 256, 256).encode("utf-8")), 256)
            self.assertEqual(len(_MOD._truncate_utf8("a" * 257, 256).encode("utf-8")), 256)
            self.assertTrue(_MOD._truncate_utf8("a" * 257, 256).endswith("..."))

            # Diagnostic count cap (20) & byte cap (256)
            many_bad_rows = "\n".join("| x |  |  |  |  |" for _ in range(10))
            noisy = VALID_PLAN.replace("| C1 | validates headings | missing heading fails | unit test fixture | count fenced headings |", many_bad_rows)
            (plans / "plan-952-noisy.md").write_text(noisy, encoding="utf-8")
            errs_noisy = _MOD.validate_explicit_plan_file("docs/plans/plan-952-noisy.md", repo_root=repo)
            self.assertEqual(len(errs_noisy), 20)
            self.assertIn("PLAN_DIAGNOSTICS_TRUNCATED", errs_noisy[-1])
            for e in errs_noisy:
                self.assertLessEqual(len(e.encode("utf-8")), 256)

            # Planted marker I0_PRIVATE_FIXTURE never leaks into diagnostics
            marked = VALID_PLAN.replace("valid 0", "I0_PRIVATE_FIXTURE").replace("marker absent", "")
            (plans / "plan-953-marker.md").write_text(marked, encoding="utf-8")
            errs_marker = _MOD.validate_explicit_plan_file("docs/plans/plan-953-marker.md", repo_root=repo)
            self.assertTrue(errs_marker)
            self.assertFalse(any("I0_PRIVATE_FIXTURE" in e for e in errs_marker))


if __name__ == "__main__":
    unittest.main()
