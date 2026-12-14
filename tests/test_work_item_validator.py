"""Unit tests for scripts/validate_work_item.py (INT-001 pilot implementation)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import validate_work_item  # noqa: E402


class TestWorkItemValidator(unittest.TestCase):
    def test_real_pilot_int_001_passes(self) -> None:
        errors = validate_work_item.validate_work_item_dir(ROOT / "work" / "INT-001", require_review=True)
        self.assertEqual(errors, [])

    def test_missing_urd_in_spec_fails(self) -> None:
        errors = validate_work_item.check_intent_to_spec("URD-001\nURD-002\n", "URD-001 only")
        self.assertTrue(any("URD-002" in e for e in errors))

    def test_zero_urds_in_intent_fails(self) -> None:
        errors = validate_work_item.check_intent_to_spec("no ids here", "URD-001")
        self.assertTrue(errors)

    def test_cli_requires_each_urd_in_canonical_mapping(self) -> None:
        spec = (ROOT / "work" / "INT-001" / "spec.md").read_text(encoding="utf-8")
        mapping_start = spec.index("## Requirement-to-Spec Mapping")
        gate_start = spec.index("## Gate 2 Approval")
        mapping = spec[mapping_start:gate_start]
        for replacement, expected in (
            ("URD-001 FS-001; URD-002 FS-002\n\n", "contains no URD/FS pairs"),
            (mapping.replace("| `URD-002` | `FS-002` |", "| `URD-002` | |"), "URD-002"),
        ):
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as tmp:
                bundle = Path(tmp) / "INT-001"
                shutil.copytree(ROOT / "work" / "INT-001", bundle)
                (bundle / "spec.md").write_text(
                    spec[:mapping_start] + replacement + spec[gate_start:], encoding="utf-8"
                )
                result = subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "validate_work_item.py"), str(bundle)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(expected, result.stderr)

    def test_mismatched_urd_fs_pair_in_traceability_matrix_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "INT-997"
            shutil.copytree(ROOT / "work" / "INT-001", bundle)
            report_path = bundle / "test-report.md"
            text = report_path.read_text(encoding="utf-8")
            # Swap URD-001 -> URD-002 on FS-001 row in Section 12
            tampered = text.replace(
                "| `URD-001` | `FS-001` | `CLI-001` |",
                "| `URD-002` | `FS-001` | `CLI-001` |",
            )
            report_path.write_text(tampered, encoding="utf-8")

            errs = validate_work_item.validate_work_item_dir(bundle, require_review=False)
            self.assertTrue(any("URD-001->FS-001" in e for e in errs))
            self.assertTrue(any("URD-002->FS-001" in e for e in errs))

    def test_covered_pair_on_shared_fs_requires_its_own_test_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "INT-001"
            shutil.copytree(ROOT / "work" / "INT-001", bundle)
            for name, heading, new_row in (
                (
                    "intent.md", "## Business Rules & Constraints",
                    "| `URD-003` | Additional requirement | Covered by the shared function | High |",
                ),
                (
                    "spec.md", "## Gate 2 Approval",
                    "| `URD-003` | `FS-001` | `CLI-001` | Covered |",
                ),
            ):
                path = bundle / name
                text = path.read_text(encoding="utf-8")
                path.write_text(
                    text.replace(f"\n\n{heading}", f"\n{new_row}\n\n{heading}"), encoding="utf-8"
                )

            report = bundle / "test-report.md"
            original = report.read_text(encoding="utf-8")
            report_end = "## Section 13: Performance & Security Test Fundamentals"
            validators = {
                "work-item": ["validate_work_item.py", str(bundle)],
                "contract": ["validate-contracts.py", "--test-report", str(report)],
            }
            for test_cell, expected in (("", 1), ("n/a", 1), ("`TC-HC-001-invalid`", 1), ("`TC-HC-001`", 0)):
                row = f"| `URD-003` | `FS-001` | `CLI-001` | {test_cell} | Covered |"
                report.write_text(
                    original.replace(f"\n\n{report_end}", f"\n{row}\n\n{report_end}"), encoding="utf-8"
                )
                for validator, (script, *args) in validators.items():
                    with self.subTest(validator=validator, test_cell=test_cell):
                        result = subprocess.run(
                            [sys.executable, str(ROOT / "scripts" / script), *args],
                            capture_output=True,
                            text=True,
                            check=False,
                        )
                        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                        if expected:
                            self.assertIn("URD-003", result.stderr)
                            self.assertIn("FS-001", result.stderr)
                            self.assertIn("test case ID", result.stderr)

    def test_undefined_test_case_in_matrix_and_tasks_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "INT-001"
            shutil.copytree(ROOT / "work" / "INT-001", bundle)
            tasks = bundle / "tasks.json"
            data = json.loads(tasks.read_text(encoding="utf-8"))
            data["tasks"][0]["test_refs"].append("TC-HC-998")
            tasks.write_text(json.dumps(data), encoding="utf-8")

            report = bundle / "test-report.md"
            text = report.read_text(encoding="utf-8")
            before, matrix = text.split("## Section 12: Traceability Matrix", 1)
            matrix = matrix.replace("`TC-EP-001` | Covered", "`TC-EP-001`, `TC-HC-998` | Covered", 1)
            before = before.replace("## Section 11:", "An example mentions `TC-HC-998`.\n\n## Section 11:")
            before = before.replace("`TC-BVA-001`, `TC-BVA-002`, `TC-NEG-001` |",
                                    "`TC-BVA-001`, `TC-BVA-002`, `TC-NEG-001`, `TC-HC-998` |")
            undefined = before + "## Section 12: Traceability Matrix" + matrix
            defined = undefined.replace(
                "\n\n## Section 6:",
                "\n| `TC-HC-998` | Additional happy path | Verify output | Work item exists | "
                "Run CLI | Valid input | Exit 0 | High |\n\n## Section 6:",
                1,
            )

            commands = (
                ["validate_work_item.py", str(bundle)],
                ["validate-contracts.py", "--tasks", str(tasks), "--test-report", str(report)],
            )
            for report_text, expected in ((undefined, 1), (defined, 0)):
                report.write_text(report_text, encoding="utf-8")
                for script, *args in commands:
                    with self.subTest(script=script, expected=expected):
                        result = subprocess.run(
                            [sys.executable, str(ROOT / "scripts" / script), *args],
                            capture_output=True,
                            text=True,
                            check=False,
                        )
                        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                        if expected:
                            self.assertIn("undefined test case ID: TC-HC-998", result.stderr)
                            self.assertIn("URD-001", result.stderr)
                            if script == "validate_work_item.py":
                                self.assertIn("TASK-001", result.stderr)

    def test_empty_test_refs_or_missing_tc_or_wrong_fs_mapping_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "INT-998"
            shutil.copytree(ROOT / "work" / "INT-001", bundle)
            tasks = json.loads((bundle / "tasks.json").read_text(encoding="utf-8"))
            tasks["tasks"][0]["test_refs"] = []
            (bundle / "tasks.json").write_text(json.dumps(tasks), encoding="utf-8")

            errs_empty = validate_work_item.validate_work_item_dir(bundle, require_review=False)
            self.assertTrue(any("empty test_refs" in e for e in errs_empty))
            self.assertTrue(any("TC-EP-001" in e for e in errs_empty))

            tasks["tasks"][0]["test_refs"] = ["TC-HC-001", "TC-NEG-001", "TC-BVA-001"]
            tasks["tasks"][1]["test_refs"].append("TC-EP-001")
            (bundle / "tasks.json").write_text(json.dumps(tasks), encoding="utf-8")

            errs_wrong_fs = validate_work_item.validate_work_item_dir(bundle, require_review=False)
            self.assertTrue(any("TC-EP-001" in e and "FS-002" in e for e in errs_wrong_fs))

    def test_missing_fs_in_tasks_and_missing_review_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "INT-999"
            shutil.copytree(ROOT / "work" / "INT-001", bundle)
            (bundle / "REVIEW.md").unlink()
            tasks = json.loads((bundle / "tasks.json").read_text(encoding="utf-8"))
            tasks["tasks"] = [tasks["tasks"][0]]  # drop FS-002
            (bundle / "tasks.json").write_text(json.dumps(tasks), encoding="utf-8")

            errs_review = validate_work_item.validate_work_item_dir(bundle, require_review=True)
            self.assertTrue(any("REVIEW.md" in e for e in errs_review))

            errs_fs = validate_work_item.validate_work_item_dir(bundle, require_review=False)
            self.assertTrue(any("FS-002" in e for e in errs_fs))


VALID_DIGEST = """# Change Digest (ELI10)

## 1. สรุปสั้นๆ (What & Why)
- ปัญหาก่อนหน้า: ตรวจความสัมพันธ์ระหว่าง artifact ด้วยมือและพลาดบ่อย
- รอบนี้เพิ่ม: validator ตรวจ URD/FS/TC/TASK ให้อัตโนมัติ

## 2. ไฟล์ที่แก้
| ไฟล์ | ทำอะไร | เพื่ออะไร |
| :--- | :--- | :--- |
| `scripts/validate_work_item.py` | เพิ่มสคริปต์ | ตรวจ traceability |

## 3. How It Works
1. อ่านไฟล์ intent, spec, test-report, tasks
2. เทียบ ID ข้ามไฟล์
3. รายงาน error ที่ขาด

## 4. Try It Yourself
```bash
python3 scripts/validate_work_item.py work/INT-001
```

## 5. Verified Evidence
- รัน unittest ผ่านหลังแก้ครั้งสุดท้าย
"""


class TestChangeDigestRequirement(unittest.TestCase):
    def _bundle(self, tmp: str, digest: str | None) -> Path:
        bundle = Path(tmp) / "INT-996"
        shutil.copytree(ROOT / "work" / "INT-001", bundle)
        path = bundle / "change-digest.md"
        if path.exists():
            path.unlink()
        if digest is not None:
            path.write_text(digest, encoding="utf-8")
        return bundle

    def test_missing_digest_fails_only_when_required(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._bundle(tmp, None)
            self.assertEqual(validate_work_item.validate_work_item_dir(bundle, require_review=True), [])
            errs = validate_work_item.validate_work_item_dir(bundle, require_review=True, require_digest=True)
            self.assertTrue(any("change-digest.md" in e for e in errs))

    def test_valid_digest_passes_when_required(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._bundle(tmp, VALID_DIGEST)
            errs = validate_work_item.validate_work_item_dir(bundle, require_review=True, require_digest=True)
            self.assertEqual(errs, [])

    def test_unfilled_template_digest_is_rejected(self) -> None:
        template = (ROOT / "docs" / "templates" / "change-digest.template.md").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._bundle(tmp, template)
            errs = validate_work_item.validate_work_item_dir(bundle, require_digest=True)
            self.assertTrue(any("placeholder" in e for e in errs), errs)

    def test_empty_digest_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._bundle(tmp, "   \n")
            errs = validate_work_item.validate_work_item_dir(bundle, require_digest=True)
            self.assertTrue(any("change-digest.md" in e for e in errs), errs)

    def test_cli_flag_controls_exit_code(self) -> None:
        script = str(ROOT / "scripts" / "validate_work_item.py")
        for digest, flag, expected in ((None, [], 0), (None, ["--require-digest"], 1), (VALID_DIGEST, ["--require-digest"], 0)):
            with self.subTest(has_digest=digest is not None, flag=flag), tempfile.TemporaryDirectory() as tmp:
                bundle = self._bundle(tmp, digest)
                result = subprocess.run(
                    [sys.executable, script, str(bundle), *flag], capture_output=True, text=True, check=False
                )
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                if expected:
                    self.assertIn("change-digest.md", result.stderr)

    def test_stub_without_required_sections_is_rejected(self) -> None:
        for stub in ("# x\nok", VALID_DIGEST.replace("## 3. How It Works", "## Three")):
            with self.subTest(stub=stub[:20]):
                errs = validate_work_item.check_change_digest(stub)
                self.assertTrue(any("section" in e for e in errs), errs)

    def test_each_template_placeholder_is_detected_when_left_behind(self) -> None:
        leftovers = (
            "- **Date (`Asia/Bangkok`):** `YYYY-MM-DD HH:mm:ss +07`",
            "| `path/to/file` | แก้กฎ | งานนี้ |",
            "- **ปัญหาก่อนหน้า:** [อธิบายภาษาคนธรรมดา 1–2 ประโยค]",
            "- **รอบนี้เพิ่ม:** [สิ่งใหม่ที่ระบบทำได้ตอนนี้]",
            "| `a.py` | [เพิ่มฟังก์ชัน / แก้กฎ] | ok |",
            "| `a.py` | ok | [เหตุผลที่เชื่อมกับเป้าหมายงาน] |",
            "1. [ขั้นที่ 1: เริ่มจากจุดไหน]",
            "- **Checks Executed:** `[ระบุคำสั่งและยอด pass/fail/skip]`",
        )
        for leftover in leftovers:
            with self.subTest(leftover=leftover[:30]):
                errs = validate_work_item.check_change_digest(VALID_DIGEST + "\n" + leftover + "\n")
                self.assertTrue(any("placeholder" in e for e in errs), errs)

    def test_prose_mentioning_date_format_is_not_a_false_positive(self) -> None:
        prose = VALID_DIGEST + "\nเราใช้รูปแบบ YYYY-MM-DD HH:mm:ss ในไฟล์ trace และอ้างถึง path/to/file เป็นตัวอย่าง\n"
        self.assertEqual(validate_work_item.check_change_digest(prose), [])

    def test_digest_file_mode_checks_a_standalone_handoff_digest(self) -> None:
        script = str(ROOT / "scripts" / "validate_work_item.py")
        template = (ROOT / "docs" / "templates" / "change-digest.template.md").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good-digest.md"
            good.write_text(VALID_DIGEST, encoding="utf-8")
            bad = Path(tmp) / "bad-digest.md"
            bad.write_text(template, encoding="utf-8")
            for path, expected in ((good, 0), (bad, 1), (Path(tmp) / "missing.md", 1)):
                with self.subTest(path=path.name):
                    result = subprocess.run(
                        [sys.executable, script, "--digest-file", str(path)],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
            neither = subprocess.run([sys.executable, script], capture_output=True, text=True, check=False)
            self.assertEqual(neither.returncode, 2, neither.stderr)

    def test_sections_with_headings_but_no_content_are_rejected(self) -> None:
        empty = "# Digest\n\n" + "\n\n".join(f"## {n}. Heading" for n in range(1, 6)) + "\n"
        errs = validate_work_item.check_change_digest(empty)
        self.assertTrue(any("no content" in e for e in errs), errs)
        one_empty = VALID_DIGEST.replace(
            "## 3. How It Works\n1. อ่านไฟล์ intent, spec, test-report, tasks\n2. เทียบ ID ข้ามไฟล์\n3. รายงาน error ที่ขาด\n",
            "## 3. How It Works\n\n",
        )
        self.assertNotEqual(one_empty, VALID_DIGEST)
        errs = validate_work_item.check_change_digest(one_empty)
        self.assertTrue(any("no content" in e and "## 3." in e for e in errs), errs)

    def test_headings_inside_code_fences_do_not_count_as_sections(self) -> None:
        fenced = VALID_DIGEST.replace(
            "## 5. Verified Evidence\n- รัน unittest ผ่านหลังแก้ครั้งสุดท้าย\n",
            "```markdown\n## 5. Verified Evidence\n- example only\n```\n",
        )
        self.assertNotEqual(fenced, VALID_DIGEST)
        errs = validate_work_item.check_change_digest(fenced)
        self.assertTrue(any("missing required section" in e and "## 5." in e for e in errs), errs)

    def test_section_with_only_punctuation_or_subheadings_has_no_content(self) -> None:
        for filler in ("-\n", "### Sub heading\n", "- \n---\n"):
            with self.subTest(filler=filler):
                text = VALID_DIGEST.replace(
                    "## 5. Verified Evidence\n- รัน unittest ผ่านหลังแก้ครั้งสุดท้าย\n",
                    f"## 5. Verified Evidence\n{filler}",
                )
                self.assertNotEqual(text, VALID_DIGEST)
                errs = validate_work_item.check_change_digest(text)
                self.assertTrue(any("no content" in e and "## 5." in e for e in errs), errs)

    def test_code_block_inside_a_section_still_counts_as_content(self) -> None:
        self.assertIn("```bash", VALID_DIGEST)
        self.assertEqual(validate_work_item.check_change_digest(VALID_DIGEST), [])

    def test_work_item_flags_without_work_dir_are_a_usage_error(self) -> None:
        script = str(ROOT / "scripts" / "validate_work_item.py")
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good-digest.md"
            good.write_text(VALID_DIGEST, encoding="utf-8")
            for flag in ("--require-review", "--require-digest"):
                with self.subTest(flag=flag):
                    result = subprocess.run(
                        [sys.executable, script, "--digest-file", str(good), flag],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn("work item directory", result.stderr)

    def test_real_handoff_digest_for_this_plan_is_valid(self) -> None:
        text = (ROOT / "docs" / "handoff" / "2026-11-22-governance-consistency-digest.md").read_text(encoding="utf-8")
        self.assertEqual(validate_work_item.check_change_digest(text), [])

    def test_real_pilot_has_valid_digest(self) -> None:
        errs = validate_work_item.validate_work_item_dir(
            ROOT / "work" / "INT-001", require_review=True, require_digest=True
        )
        self.assertEqual(errs, [])


class TestA2ValidatorAlignment(unittest.TestCase):
    """Dual-CLI regression suite for PLAN-017 Revision 3 (C1-C6 and INT-002 compatibility)."""

    @staticmethod
    def _run_cli(script_name: str, args: list[str]) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ, SDLC_TRACE_LEVEL="off")
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / script_name), *args],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def _run_dual_cli(self, bundle: Path) -> tuple[subprocess.CompletedProcess[str], subprocess.CompletedProcess[str]]:
        report_res = self._run_cli(
            "validate-contracts.py",
            ["--tasks", str(bundle / "tasks.json"), "--test-report", str(bundle / "test-report.md")],
        )
        work_res = self._run_cli("validate_work_item.py", [str(bundle)])
        return report_res, work_res

    @staticmethod
    def _copy_pilot(tmp: str, pilot: str = "INT-001") -> Path:
        bundle = Path(tmp) / pilot
        shutil.copytree(ROOT / "work" / pilot, bundle)
        return bundle

    @staticmethod
    def _replace_or_append_s12_row(report_text: str, new_row: str, *, append: bool) -> tuple[str, int]:
        """Locate the unique Covered URD-001 / FS-001 row and replace or append below it."""
        lines = report_text.splitlines()
        target_idx = next(
            i for i, ln in enumerate(lines)
            if "`URD-001`" in ln and "`FS-001`" in ln and "| Covered |" in ln
        )
        if append:
            lines.insert(target_idx + 1, new_row)
            target_line_no = target_idx + 2  # 1-based line number of appended row
        else:
            lines[target_idx] = new_row
            target_line_no = target_idx + 1  # 1-based line number of replaced row
        return "\n".join(lines) + "\n", target_line_no

    def test_positive_controls_both_pilots_four_digit_and_mixed_case_covered(self) -> None:
        for pilot in ("INT-001", "INT-002"):
            with self.subTest(pilot=pilot):
                bundle = ROOT / "work" / pilot
                report_res = self._run_cli(
                    "validate-contracts.py",
                    ["--tasks", str(bundle / "tasks.json"), "--test-report", str(bundle / "test-report.md")],
                )
                work_res = self._run_cli(
                    "validate_work_item.py",
                    [str(bundle), "--require-review", "--require-digest"],
                )
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 0, work_res.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            intent_path = bundle / "intent.md"
            intent_path.write_text(
                intent_path.read_text(encoding="utf-8").replace(
                    "\n\n## Business Rules & Constraints",
                    "\n| `URD-1000` | 4-digit ID | Passes validation | Low |\n\n## Business Rules & Constraints",
                ),
                encoding="utf-8",
            )
            spec_path = bundle / "spec.md"
            spec_path.write_text(
                spec_path.read_text(encoding="utf-8").replace(
                    "\n\n## Gate 2 Approval",
                    "\n| `URD-1000` | `FS-1000` | `CLI-001` | Covered |\n\n## Gate 2 Approval",
                ),
                encoding="utf-8",
            )
            tasks_path = bundle / "tasks.json"
            tasks_data = json.loads(tasks_path.read_text(encoding="utf-8"))
            tasks_data["tasks"].append(
                {
                    "task_id": "TASK-1000",
                    "title": "Validate 4-digit IDs",
                    "fs_refs": ["FS-1000"],
                    "test_refs": ["TC-HC-1000"],
                    "status": "completed",
                    "passes": True,
                    "verification_cmd": "echo ok",
                    "evidence": "ok",
                }
            )
            tasks_path.write_text(json.dumps(tasks_data), encoding="utf-8")
            report_path = bundle / "test-report.md"
            report_text = report_path.read_text(encoding="utf-8")
            report_text = report_text.replace(
                "\n\n## Section 6:",
                "\n| `TC-HC-1000` | Four-digit TC | Check | Ready | Run | Valid | Exit 0 | Low |\n\n## Section 6:",
                1,
            ).replace(
                "\n\n## Section 13:",
                "\n| `URD-1000` | `FS-1000` | `CLI-001` | `TC-HC-1000` |   cOvErEd   |\n\n## Section 13:",
                1,
            )
            report_path.write_text(report_text, encoding="utf-8")

            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 0, work_res.stderr)

    def test_c1_sec_m1_status_normalization_across_both_clis(self) -> None:
        # 1. Partial profile difference (with defined ref and with empty test cell, including mixed case/whitespace)
        for status_cell in ("Partial", "  pArTiAl  "):
            for tc_cell in ("`TC-HC-001`", ""):
                with self.subTest(kind="partial", status_cell=status_cell, tc_cell=tc_cell), tempfile.TemporaryDirectory() as tmp:
                    bundle = self._copy_pilot(tmp)
                    report_path = bundle / "test-report.md"
                    row = f"| `URD-001` | `FS-001` | `CLI-001` | {tc_cell} | {status_cell} |"
                    updated, row_line = self._replace_or_append_s12_row(report_path.read_text(encoding="utf-8"), row, append=False)
                    report_path.write_text(updated, encoding="utf-8")
                    report_res, work_res = self._run_dual_cli(bundle)
                    self.assertEqual(report_res.returncode, 0, report_res.stderr)
                    self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                    self.assertIn(f"test-report.md:{row_line}", work_res.stderr)
                    self.assertIn("Partial", work_res.stderr)

        # 2. Gap variants (mixed-validity: valid URD-002 row remains present)
        for raw_row_status, expect_spaced in (
            (" Gap ", True),
            (" GAP ", True),
            (" gap ", True),
            ("  gap  ", True),
            ("Gap", False),
        ):
            with self.subTest(kind="gap", status=repr(raw_row_status), spaced=expect_spaced), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                report_path = bundle / "test-report.md"
                if expect_spaced:
                    row = f"| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001` | {raw_row_status.strip()} |" if raw_row_status == raw_row_status.strip() else f"| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001` |{raw_row_status}|"
                else:
                    row = "|`URD-001`|`FS-001`|`CLI-001`|`TC-HC-001`|Gap|"
                updated, row_line = self._replace_or_append_s12_row(report_path.read_text(encoding="utf-8"), row, append=True)
                report_path.write_text(updated, encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                for res in (report_res, work_res):
                    self.assertIn(f"test-report.md:{row_line}", res.stderr)
                    self.assertIn("Gap", res.stderr)

        # 3. Unknown and empty status cells (both CLIs exit 1 and must NOT echo raw unknown token)
        for status_cell in ("TBD", "UNKNOWN_STATUS_MARKER", "", "   "):
            with self.subTest(kind="unknown_empty", status=repr(status_cell)), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                report_path = bundle / "test-report.md"
                row = f"| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001` | {status_cell} |"
                updated, row_line = self._replace_or_append_s12_row(report_path.read_text(encoding="utf-8"), row, append=True)
                report_path.write_text(updated, encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                for res in (report_res, work_res):
                    self.assertIn(f"test-report.md:{row_line}", res.stderr)
                    self.assertNotIn("UNKNOWN_STATUS_MARKER", res.stdout)
                    self.assertNotIn("UNKNOWN_STATUS_MARKER", res.stderr)

    def test_c2_sec_m2_hidden_definitions_are_rejected_for_covered_and_partial(self) -> None:
        hidden_snippets = (
            (
                "html_comment_block",
                "<!--\n| Test Case ID | Test Case Name | Description |\n| :--- | :--- | :--- |\n"
                "| `TC-HC-997` | Hidden block | Not visible |\n-->\n",
            ),
            (
                "html_comment_inline",
                "| <!-- `TC-HC-997` --> | Hidden inline | Not visible | Ready | Run | Data | Exit 0 | High |\n",
            ),
            (
                "fenced_backtick",
                "```markdown\n| Test Case ID | Test Case Name |\n| :--- | :--- |\n| `TC-HC-997` | Fenced |\n```\n",
            ),
            (
                "fenced_tilde",
                "~~~markdown\n| Test Case ID | Test Case Name |\n| :--- | :--- |\n| `TC-HC-997` | Tilde fenced |\n~~~\n",
            ),
        )
        for status in ("Covered", "Partial"):
            for kind, snippet in hidden_snippets:
                with self.subTest(status=status, kind=kind), tempfile.TemporaryDirectory() as tmp:
                    bundle = self._copy_pilot(tmp)
                    tasks_path = bundle / "tasks.json"
                    tasks_data = json.loads(tasks_path.read_text(encoding="utf-8"))
                    tasks_data["tasks"][0]["test_refs"].append("TC-HC-997")
                    tasks_path.write_text(json.dumps(tasks_data), encoding="utf-8")

                    report_path = bundle / "test-report.md"
                    text = report_path.read_text(encoding="utf-8")
                    text = text.replace(
                        "| `TC-HC-001` | Valid Complete Work Item | Verify `INT-001` directory passes all checks | All 5 artifacts exist with matching IDs | 1. Run `python3 scripts/validate_work_item.py <dir> --require-review` | `INT-001` valid bundle | Exit code `0` and stdout `Work item validation PASSED` | High |",
                        "| `TC-HC-001` | Valid Complete Work Item | Verify `INT-001` directory passes all checks | All 5 artifacts exist with matching IDs | 1. Run `python3 scripts/validate_work_item.py <dir> --require-review` | `INT-001` valid bundle | Exit code `0` and stdout `Work item validation PASSED` | High |\n"
                        + snippet.rstrip("\n"),
                        1,
                    )
                    row = f"| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001`, `TC-HC-997` | {status} |"
                    updated, row_line = self._replace_or_append_s12_row(text, row, append=False)
                    report_path.write_text(updated, encoding="utf-8")

                    report_res, work_res = self._run_dual_cli(bundle)
                    self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
                    self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                    for res in (report_res, work_res):
                        self.assertIn(f"test-report.md:{row_line}", res.stderr)
                        self.assertIn("undefined test case ID: TC-HC-997", res.stderr)

        # Positive control: moving definition into visible Section 6 table gives Covered=(0,0) and Partial=(0,1)
        for status, expected_work in (("Covered", 0), ("Partial", 1)):
            with self.subTest(control_status=status), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                tasks_path = bundle / "tasks.json"
                tasks_data = json.loads(tasks_path.read_text(encoding="utf-8"))
                tasks_data["tasks"][0]["test_refs"].append("TC-HC-997")
                tasks_path.write_text(json.dumps(tasks_data), encoding="utf-8")

                report_path = bundle / "test-report.md"
                text = report_path.read_text(encoding="utf-8").replace(
                    "\n\n## Section 6:",
                    "\n| `TC-HC-997` | Visible control | Visible check | Ready | Run | Valid | Exit 0 | High |\n\n## Section 6:",
                    1,
                )
                row = f"| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001`, `TC-HC-997` | {status} |"
                updated, _ = self._replace_or_append_s12_row(text, row, append=False)
                report_path.write_text(updated, encoding="utf-8")

                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, expected_work, work_res.stdout + work_res.stderr)

    def test_c3_sec_m3_intent_declarations_and_int_002_bullets(self) -> None:
        # Empty URD cell and 2-digit URD-01 alongside valid URD-001/URD-002
        for bad_row in (
            "| | Missing URD cell | Should fail | High |",
            "| `URD-01` | Two-digit URD | Should fail | High |",
        ):
            with self.subTest(bad_row=bad_row), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                intent_path = bundle / "intent.md"
                lines = intent_path.read_text(encoding="utf-8").splitlines()
                insert_idx = next(i for i, ln in enumerate(lines) if "`URD-002`" in ln) + 1
                lines.insert(insert_idx, bad_row)
                bad_line_no = insert_idx + 1  # 1-based
                intent_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                self.assertIn(f"intent.md:{bad_line_no}", work_res.stderr)

        # Valid URD-003 missing from spec.md mapping
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            intent_path = bundle / "intent.md"
            intent_path.write_text(
                intent_path.read_text(encoding="utf-8").replace(
                    "\n\n## Business Rules & Constraints",
                    "\n| `URD-003` | Unmapped URD | Fails mapping | High |\n\n## Business Rules & Constraints",
                ),
                encoding="utf-8",
            )
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            self.assertIn("URD-003", work_res.stderr)

        # INT-002 bullet compatibility + rejecting malformed bullet alongside valid bullets
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp, pilot="INT-002")
            intent_path = bundle / "intent.md"
            lines = intent_path.read_text(encoding="utf-8").splitlines()
            lines.append("- **URD-01** malformed two-digit bullet")
            bad_line_no = len(lines)
            intent_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            self.assertIn(f"intent.md:{bad_line_no}", work_res.stderr)

    def test_c5_c6_diagnostic_privacy_and_mixed_validity_matrix(self) -> None:
        # 1. Valid unchanged control -> (0, 0)
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 0, work_res.stdout + work_res.stderr)

        # 2-7. Replacement and append modes for short row, missing FS, and missing URD with column-3 privacy marker
        cases = (
            ("short_replace", "| `URD-001` | `FS-001` |", False, ("5", "columns"), False),
            ("short_append", "| `URD-001` | `FS-001` |", True, ("5", "columns"), False),
            ("missing_fs_replace", "| `URD-001` | | `CLI-001` | `TC-HC-001` | Covered |", False, ("column 2", "FS"), False),
            ("missing_fs_append", "| `URD-001` | | `CLI-001` | `TC-HC-001` | Covered |", True, ("column 2", "FS"), False),
            (
                "missing_urd_replace",
                "| | `FS-001` | HANDOFF_CANARY | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001` | Covered |",
                False,
                ("column 1", "URD"),
                True,
            ),
            (
                "missing_urd_append",
                "| | `FS-001` | HANDOFF_CANARY | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001` | Covered |",
                True,
                ("column 1", "URD"),
                True,
            ),
        )
        for name, bad_row, append_mode, required_tokens, check_canary in cases:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                report_path = bundle / "test-report.md"
                updated, target_line = self._replace_or_append_s12_row(
                    report_path.read_text(encoding="utf-8"), bad_row, append=append_mode
                )
                report_path.write_text(updated, encoding="utf-8")
                if check_canary:
                    self.assertIn("HANDOFF_CANARY", report_path.read_text(encoding="utf-8"))

                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 1, f"{name} report: {report_res.stdout + report_res.stderr}")
                self.assertEqual(work_res.returncode, 1, f"{name} work: {work_res.stdout + work_res.stderr}")
                for cli_name, res in (("report", report_res), ("work-item", work_res)):
                    self.assertIn(f"test-report.md:{target_line}", res.stderr, f"{name} {cli_name}: {res.stderr}")
                    for tok in required_tokens:
                        self.assertIn(tok, res.stderr, f"{name} {cli_name} missing {tok!r}: {res.stderr}")
                    if check_canary:
                        self.assertNotIn("HANDOFF_CANARY", res.stdout, f"{name} {cli_name} leaked to stdout")
                        self.assertNotIn("HANDOFF_CANARY", res.stderr, f"{name} {cli_name} leaked to stderr")

    def test_adversarial_parser_bypasses_from_security_audit(self) -> None:
        # PLAN017-SEC-M1: HTML comment token in fence info string must not suppress post-fence Gap rows
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            report_path = bundle / "test-report.md"
            text = report_path.read_text(encoding="utf-8").replace(
                "\n\n## Section 13:",
                "\n```markdown <!--\n```\n| `URD-003` | `FS-003` | `CLI-001` | `TC-HC-001` | Gap |\n-->\n\n## Section 13:",
                1,
            )
            report_path.write_text(text, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)

        # PLAN017-SEC-M2: Duplicate Section 12 heading must fail both CLIs
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            report_path = bundle / "test-report.md"
            text = report_path.read_text(encoding="utf-8")
            valid_s12 = (
                "## Section 12: Traceability Matrix\n"
                "| Requirement ID | FS Reference | SCR Reference | Test Case IDs | Status |\n"
                "| :--- | :--- | :--- | :--- | :--- |\n"
                "| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001` | Covered |\n"
                "| `URD-002` | `FS-002` | `CLI-001` | `TC-HC-001`, `TC-NEG-002`, `TC-NEG-003`, `TC-BVA-002` | Covered |\n\n"
            )
            tampered = text.replace("## Section 12: Traceability Matrix\n", valid_s12 + "## Section 12: Traceability Matrix\n", 1)
            # Corrupt the last URD-002 row in the duplicate second Section 12
            head, tail = tampered.rsplit("| Covered |", 1)
            tampered = head + "| Gap |" + tail
            report_path.write_text(tampered, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            for res in (report_res, work_res):
                self.assertIn("Duplicate", res.stderr)

        # PLAN017-SEC-m1: Sparse/short separator-like rows in Section 12 must not silently pass
        for bad_sep in ("| --- | | | | |", "| :--- |"):
            with self.subTest(bad_sep=bad_sep), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                report_path = bundle / "test-report.md"
                updated, _ = self._replace_or_append_s12_row(report_path.read_text(encoding="utf-8"), bad_sep, append=True)
                report_path.write_text(updated, encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)

        # PLAN017-SEC-m2: Non-Section H2 heading must reset definition column state
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            tasks_path = bundle / "tasks.json"
            tasks_data = json.loads(tasks_path.read_text(encoding="utf-8"))
            tasks_data["tasks"][0]["test_refs"].append("TC-HC-996")
            tasks_path.write_text(json.dumps(tasks_data), encoding="utf-8")
            report_path = bundle / "test-report.md"
            text = report_path.read_text(encoding="utf-8").replace(
                "\n\n## Section 7:",
                "\n\n## Appendix\n| Test Case ID | Notes |\n| :--- | :--- |\n| `TC-HC-996` | Custom heading |\n\n## Section 7:",
                1,
            )
            row = "| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001`, `TC-HC-996` | Covered |"
            updated, _ = self._replace_or_append_s12_row(text, row, append=False)
            report_path.write_text(updated, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            for res in (report_res, work_res):
                self.assertIn("undefined test case ID: TC-HC-996", res.stderr)

    def test_b01_intent_visible_urd_after_html_comment(self) -> None:
        # Positive control: HTML comment between URD-001 and URD-002 keeps URD-002 visible and valid
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            intent_path = bundle / "intent.md"
            text = intent_path.read_text(encoding="utf-8").replace(
                "| `URD-002` |",
                "<!-- reviewer note -->\n| `URD-002` |",
                1,
            )
            intent_path.write_text(text, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 0, work_res.stderr)

        # Negative: visible unmapped URD-003 after various comment forms must be detected while hidden URD-999 is ignored
        comment_cases = (
            ("single_line", "<!-- hidden `URD-999` -->\n| `URD-003` | Unmapped after single comment | Must fail | High |"),
            (
                "multi_line",
                "<!--\nhidden `URD-999`\n-->\n| `URD-003` | Unmapped after multiline comment | Must fail | High |",
            ),
            (
                "close_same_line",
                "<!-- hidden `URD-999`\n--> | `URD-003` | Unmapped on close line | Must fail | High |",
            ),
            ("html5_empty_comment", "<!-->\n| `URD-003` | Unmapped after empty comment | Must fail | High |"),
            ("html5_triple_dash_comment", "<!--->\n| `URD-003` | Unmapped after triple dash comment | Must fail | High |"),
        )
        for kind, snippet in comment_cases:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                intent_path = bundle / "intent.md"
                text = intent_path.read_text(encoding="utf-8").replace(
                    "\n\n## Business Rules & Constraints",
                    f"\n{snippet}\n\n## Business Rules & Constraints",
                    1,
                )
                intent_path.write_text(text, encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 1, f"{kind}: {work_res.stdout + work_res.stderr}")
                self.assertIn("URD-003", work_res.stderr, f"{kind}: {work_res.stderr}")
                self.assertNotIn("URD-999", work_res.stderr, f"{kind}: {work_res.stderr}")

        # Negative malformed cell right after HTML comment -> rejected with exact line number
        for bad_row in (
            "| `URD-01` | Two-digit after comment | Must fail | High |",
            "| | Empty after comment | Must fail | High |",
        ):
            with self.subTest(bad_row=bad_row), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                intent_path = bundle / "intent.md"
                lines = intent_path.read_text(encoding="utf-8").splitlines()
                insert_idx = next(i for i, ln in enumerate(lines) if "`URD-002`" in ln) + 1
                lines.insert(insert_idx, "<!-- note -->")
                lines.insert(insert_idx + 1, bad_row)
                bad_line_no = insert_idx + 2  # 1-based line of bad_row
                intent_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                self.assertIn(f"intent.md:{bad_line_no}", work_res.stderr)

        # INT-002 bullet compatibility + unmapped bullet after HTML5/multiline comment+fence edge
        for kind, prefix in (
            ("int002_empty_comment", "<!-->"),
            ("int002_triple_dash", "<!--->"),
            ("int002_close_then_backticks", "<!-- hidden `URD-999`\n--> ```not-a-fence```"),
        ):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-002")
                intent_path = bundle / "intent.md"
                text = intent_path.read_text(encoding="utf-8")
                intent_path.write_text(f"{text.rstrip()}\n{prefix}\n- **URD-003** unmapped bullet\n", encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 1, f"{kind}: {work_res.stdout + work_res.stderr}")
                self.assertIn("URD-003", work_res.stderr)
                self.assertNotIn("URD-999", work_res.stderr)

    def test_m01_header_recognition_by_table_state_and_position(self) -> None:
        # Section 12 mid-table spoofed headers & separators in both replace and append modes
        spoof_rows = (
            ("short_header_spoof", "| Requirement ID | FS Reference |"),
            ("gap_in_header_spoof", "| Requirement ID | FS Reference | SCR Reference | Test Case IDs | Gap |"),
            ("full_header_spoof", "| Requirement ID | FS Reference | SCR Reference | Test Case IDs | Status |"),
            ("mid_table_separator", "| :--- | :--- | :--- | :--- | :--- |"),
        )
        for name, spoof_row in spoof_rows:
            for append_mode in (False, True):
                with self.subTest(case=name, append=append_mode), tempfile.TemporaryDirectory() as tmp:
                    bundle = self._copy_pilot(tmp)
                    report_path = bundle / "test-report.md"
                    updated, target_line = self._replace_or_append_s12_row(
                        report_path.read_text(encoding="utf-8"), spoof_row, append=append_mode
                    )
                    report_path.write_text(updated, encoding="utf-8")
                    report_res, work_res = self._run_dual_cli(bundle)
                    self.assertEqual(report_res.returncode, 1, f"{name} append={append_mode}: {report_res.stdout + report_res.stderr}")
                    self.assertEqual(work_res.returncode, 1, f"{name} append={append_mode}: {work_res.stdout + work_res.stderr}")
                    for res in (report_res, work_res):
                        self.assertIn(f"test-report.md:{target_line}", res.stderr)

        # Definition table mid-table header hijack in Section 5 must NOT shift column index
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            tasks_path = bundle / "tasks.json"
            tasks_data = json.loads(tasks_path.read_text(encoding="utf-8"))
            tasks_data["tasks"][0]["test_refs"].append("TC-HC-994")
            tasks_path.write_text(json.dumps(tasks_data), encoding="utf-8")

            report_path = bundle / "test-report.md"
            text = report_path.read_text(encoding="utf-8").replace(
                "\n\n## Section 6:",
                "\n| `TC-HC-995` | First col | Test Case ID | Ready | Run | Data | Exit 0 | High |"
                "\n| Ignored | Not a def | `TC-HC-994` | Ready | Run | Data | Exit 0 | High |\n\n## Section 6:",
                1,
            )
            row = "| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001`, `TC-HC-994` | Covered |"
            updated, _ = self._replace_or_append_s12_row(text, row, append=False)
            report_path.write_text(updated, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            for res in (report_res, work_res):
                self.assertIn("undefined test case ID: TC-HC-994", res.stderr)

        # Non-first-column header in Section 5 (non-definition table) must NOT define TC IDs
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            tasks_path = bundle / "tasks.json"
            tasks_data = json.loads(tasks_path.read_text(encoding="utf-8"))
            tasks_data["tasks"][0]["test_refs"].append("TC-HC-993")
            tasks_path.write_text(json.dumps(tasks_data), encoding="utf-8")

            report_path = bundle / "test-report.md"
            text = report_path.read_text(encoding="utf-8").replace(
                "## Section 5: Happy Case Test Scenarios (Detailed Level)\n",
                "## Section 5: Happy Case Test Scenarios (Detailed Level)\n"
                "| Notes | Test Case ID |\n| :--- | :--- |\n| note | `TC-HC-993` |\n\n",
                1,
            )
            row = "| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001`, `TC-HC-993` | Covered |"
            updated, _ = self._replace_or_append_s12_row(text, row, append=False)
            report_path.write_text(updated, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            for res in (report_res, work_res):
                self.assertIn("undefined test case ID: TC-HC-993", res.stderr)

        # Non-requirements table in intent.md with "URD ID" in a data row must NOT false-trigger,
        # while a mid-table header inside active Requirements table must fail at exact line
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            intent_path = bundle / "intent.md"
            text = intent_path.read_text(encoding="utf-8").replace(
                "| **Stakeholders** | PO, BA, SA, Dev, QA, Maintainer |",
                "| **Stakeholders** | PO, BA, SA, Dev, QA, Maintainer |\n| URD ID | metadata note only |",
                1,
            )
            intent_path.write_text(text, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 0, work_res.stderr)

            lines = text.splitlines()
            insert_idx = next(i for i, ln in enumerate(lines) if "`URD-002`" in ln) + 1
            lines.insert(insert_idx, "| URD ID | Requirement Summary | Measurable Acceptance Criteria | Priority |")
            bad_line_no = insert_idx + 1
            intent_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            self.assertIn(f"intent.md:{bad_line_no}", work_res.stderr)

        # Empty Requirements table (header + separator, 0 rows) must NOT fall back to scraping URD-xxx from prose
        empty_tbl_intent = (
            "## Problem Statement & Objective\n"
            "- Mentions URD-999 in prose only.\n\n"
            "## Requirements & Acceptance Criteria\n"
            "| URD ID | Requirement Summary | Measurable Acceptance Criteria | Priority |\n"
            "| :--- | :--- | :--- | :--- |\n"
        )
        errs = validate_work_item.check_intent_to_spec(empty_tbl_intent, "## Requirement-to-Spec Mapping\n| URD ID | Function ID |\n| :--- | :--- |\n| `URD-999` | `FS-001` |\n")
        self.assertTrue(any("does not define any URD-xxx" in e for e in errs), errs)

if __name__ == "__main__":
    unittest.main()
