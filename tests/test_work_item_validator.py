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

    def test_m02_canonical_header_and_separator_enforced(self) -> None:
        s12_header = "| Requirement ID | FS Reference | SCR Reference | Test Case IDs | Status |\n"
        s12_sep = "| :--- | :--- | :--- | :--- | :--- |\n"

        # Section 12 missing header, missing separator, or mismatched-width separator -> both CLIs exit 1
        for kind, old, new in (
            ("s12_missing_header", s12_header + s12_sep, ""),
            ("s12_missing_separator", s12_header + s12_sep, s12_header),
            ("s12_mismatched_separator", s12_header + s12_sep, s12_header + "| :--- | :--- |\n"),
        ):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                report_path = bundle / "test-report.md"
                text = report_path.read_text(encoding="utf-8")
                self.assertIn(old, text)
                report_path.write_text(text.replace(old, new, 1), encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 1, f"{kind}: {report_res.stdout + report_res.stderr}")
                self.assertEqual(work_res.returncode, 1, f"{kind}: {work_res.stdout + work_res.stderr}")
                for res in (report_res, work_res):
                    self.assertIn("test-report.md:", res.stderr)

        # Definition table in Section 5 missing separator must NOT define TC-HC-992
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            tasks_path = bundle / "tasks.json"
            tasks_data = json.loads(tasks_path.read_text(encoding="utf-8"))
            tasks_data["tasks"][0]["test_refs"].append("TC-HC-992")
            tasks_path.write_text(json.dumps(tasks_data), encoding="utf-8")

            report_path = bundle / "test-report.md"
            text = report_path.read_text(encoding="utf-8").replace(
                "\n\n## Section 6:",
                "\n\n| Test Case ID | Notes |\n| `TC-HC-992` | Missing separator |\n\n## Section 6:",
                1,
            )
            row = "| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001`, `TC-HC-992` | Covered |"
            updated, _ = self._replace_or_append_s12_row(text, row, append=False)
            report_path.write_text(updated, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            for res in (report_res, work_res):
                self.assertIn("undefined test case ID: TC-HC-992", res.stderr)

        # Intent Requirements table missing header / separator / mismatched separator -> Work-item exits 1
        intent_hdr = "| URD ID | Requirement Summary | Measurable Acceptance Criteria | Priority |\n"
        intent_sep = "| :--- | :--- | :--- | :--- |\n"
        for kind, old, new in (
            ("intent_missing_header", intent_hdr + intent_sep, ""),
            ("intent_missing_separator", intent_hdr + intent_sep, intent_hdr),
            ("intent_mismatched_separator", intent_hdr + intent_sep, intent_hdr + "| :--- | :--- |\n"),
        ):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                intent_path = bundle / "intent.md"
                text = intent_path.read_text(encoding="utf-8")
                self.assertIn(old, text)
                intent_path.write_text(text.replace(old, new, 1), encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 1, f"{kind}: {work_res.stdout + work_res.stderr}")
                self.assertIn("intent.md:", work_res.stderr)

        # Spec Requirement-to-Spec Mapping table missing header / separator / mismatched separator -> Work-item exits 1
        spec_hdr = "| URD ID | Function ID (`FS-xxx`) | Screen / Endpoint (`SCR-xxx`) | Notes |\n"
        spec_sep = "| :--- | :--- | :--- | :--- |\n"
        for kind, old, new in (
            ("spec_missing_header", spec_hdr + spec_sep, ""),
            ("spec_missing_separator", spec_hdr + spec_sep, spec_hdr),
            ("spec_mismatched_separator", spec_hdr + spec_sep, spec_hdr + "| :--- | :--- |\n"),
        ):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                spec_path = bundle / "spec.md"
                text = spec_path.read_text(encoding="utf-8")
                self.assertIn(old, text)
                spec_path.write_text(text.replace(old, new, 1), encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 1, f"{kind}: {work_res.stdout + work_res.stderr}")
                self.assertIn("spec.md:", work_res.stderr)

    def test_m03_every_test_case_id_in_comma_separated_cell_validated(self) -> None:
        bad_cells = (
            ("two_digit_mixed", "`TC-HC-001`, `TC-HC-01`"),
            ("suffix_mixed", "`TC-HC-001`, `TC-HC-001-invalid`"),
            ("canary_mixed", "`TC-HC-001`, `BAD_TC_CANARY`"),
            ("trailing_comma", "`TC-HC-001`, "),
            ("missing_comma", "`TC-HC-001` `TC-NEG-001`"),
        )
        for kind, tc_cell in bad_cells:
            for append_mode in (False, True):
                with self.subTest(kind=kind, append=append_mode), tempfile.TemporaryDirectory() as tmp:
                    bundle = self._copy_pilot(tmp)
                    report_path = bundle / "test-report.md"
                    row = f"| `URD-001` | `FS-001` | `CLI-001` | {tc_cell} | Covered |"
                    updated, target_line = self._replace_or_append_s12_row(
                        report_path.read_text(encoding="utf-8"), row, append=append_mode
                    )
                    report_path.write_text(updated, encoding="utf-8")
                    report_res, work_res = self._run_dual_cli(bundle)
                    self.assertEqual(report_res.returncode, 1, f"{kind} append={append_mode}: {report_res.stdout + report_res.stderr}")
                    self.assertEqual(work_res.returncode, 1, f"{kind} append={append_mode}: {work_res.stdout + work_res.stderr}")
                    for res in (report_res, work_res):
                        self.assertIn(f"test-report.md:{target_line}", res.stderr)
                        self.assertIn("test case ID", res.stderr)
                        self.assertNotIn("BAD_TC_CANARY", res.stdout)
                        self.assertNotIn("BAD_TC_CANARY", res.stderr)

        # Partial row with mixed valid + invalid TC ID must fail BOTH CLIs without leaking canary
        for append_mode in (False, True):
            with self.subTest(kind="partial_mixed", append=append_mode), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp)
                report_path = bundle / "test-report.md"
                row = "| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `BAD_TC_CANARY` | Partial |"
                updated, target_line = self._replace_or_append_s12_row(
                    report_path.read_text(encoding="utf-8"), row, append=append_mode
                )
                report_path.write_text(updated, encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                for res in (report_res, work_res):
                    self.assertIn(f"test-report.md:{target_line}", res.stderr)
                    self.assertIn("test case ID", res.stderr)
                    self.assertNotIn("BAD_TC_CANARY", res.stdout)
                    self.assertNotIn("BAD_TC_CANARY", res.stderr)

        # Definition column containing prose around a TC ID ("see TC-HC-991") must NOT count as defined
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp)
            tasks_path = bundle / "tasks.json"
            tasks_data = json.loads(tasks_path.read_text(encoding="utf-8"))
            tasks_data["tasks"][0]["test_refs"].append("TC-HC-991")
            tasks_path.write_text(json.dumps(tasks_data), encoding="utf-8")

            report_path = bundle / "test-report.md"
            text = report_path.read_text(encoding="utf-8").replace(
                "\n\n## Section 6:",
                "\n| see `TC-HC-991` | Prose in def col | Should not define | Ready | Run | Data | Exit 0 | High |\n\n## Section 6:",
                1,
            )
            row = "| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001`, `TC-HC-991` | Covered |"
            updated, _ = self._replace_or_append_s12_row(text, row, append=False)
            report_path.write_text(updated, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            for res in (report_res, work_res):
                self.assertIn("undefined test case ID: TC-HC-991", res.stderr)

    def test_m01_minor_malformed_spec_mapping_rows_rejected_replace_and_append(self) -> None:
        bad_spec_rows = (
            ("short_row", "| `URD-001` |", False),
            ("empty_urd_canary", "| | `FS-001` | HANDOFF_CANARY | Covered |", True),
            ("two_digit_urd", "| `URD-01` | `FS-001` | `CLI-001` | Covered |", False),
            ("empty_fs", "| `URD-001` | | `CLI-001` | Covered |", False),
            ("two_digit_fs", "| `URD-001` | `FS-01` | `CLI-001` | Covered |", False),
        )
        for kind, bad_row, check_canary in bad_spec_rows:
            for append_mode in (False, True):
                with self.subTest(kind=kind, append=append_mode), tempfile.TemporaryDirectory() as tmp:
                    bundle = self._copy_pilot(tmp)
                    spec_path = bundle / "spec.md"
                    lines = spec_path.read_text(encoding="utf-8").splitlines()
                    target_idx = next(i for i, ln in enumerate(lines) if "| `URD-001` | `FS-001` |" in ln)
                    if append_mode:
                        lines.insert(target_idx + 1, bad_row)
                        target_line = target_idx + 2
                    else:
                        lines[target_idx] = bad_row
                        target_line = target_idx + 1
                    spec_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                    if check_canary:
                        self.assertIn("HANDOFF_CANARY", spec_path.read_text(encoding="utf-8"))

                    report_res, work_res = self._run_dual_cli(bundle)
                    self.assertEqual(report_res.returncode, 0, report_res.stderr)
                    self.assertEqual(work_res.returncode, 1, f"{kind} append={append_mode}: {work_res.stdout + work_res.stderr}")
                    self.assertIn(f"spec.md:{target_line}", work_res.stderr)
                    if check_canary:
                        self.assertNotIn("HANDOFF_CANARY", work_res.stdout)
                        self.assertNotIn("HANDOFF_CANARY", work_res.stderr)

    def test_b01r_visible_urd_monotonicity_and_inline_code_comments(self) -> None:
        # 1. All 5 B-01-R cases on INT-002 (structured bullets already present) must fail Work-item CLI
        int002_cases = (
            ("plus_bullet_bold", lambda txt: txt.rstrip() + "\n+ **URD-003** unmapped plus bullet\n"),
            ("plus_bullet_plain", lambda txt: txt.rstrip() + "\n+ URD-003 unmapped plain plus bullet\n"),
            ("plain_text_urd", lambda txt: txt.rstrip() + "\nAdditional requirement URD-003 must be mapped.\n"),
            (
                "multiple_urds_in_one_bullet",
                lambda txt: txt.replace("- **URD-002**", "- **URD-002**, **URD-003**", 1),
            ),
            (
                "inline_code_comment_same_line",
                lambda txt: txt.rstrip() + "\n- Note about `<!--` syntax referencing URD-003\n",
            ),
            (
                "inline_code_open_and_close_same_line",
                lambda txt: txt.rstrip() + "\n- Use `<!--` with URD-003 and `-->` markers\n",
            ),
            (
                "inline_code_comment_prev_line",
                lambda txt: txt.rstrip() + "\nAvoid `<!--` and `` `<!--` `` markers.\n- **URD-003** visible after inline code\n",
            ),
            (
                "secondary_urd_in_bullet",
                lambda txt: txt.replace(
                    "- **URD-002**",
                    "- **URD-002** covers primary flow and also requires URD-003",
                    1,
                ),
            ),
        )
        for kind, transform in int002_cases:
            with self.subTest(pilot="INT-002", kind=kind), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-002")
                intent_path = bundle / "intent.md"
                updated = transform(intent_path.read_text(encoding="utf-8"))
                self.assertIn("URD-003", updated)
                intent_path.write_text(updated, encoding="utf-8")

                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 1, f"{kind}: {work_res.stdout + work_res.stderr}")
                self.assertIn("URD-003", work_res.stderr, f"{kind}: {work_res.stderr}")

        # 2. Same B-01-R visible URD cases on INT-001 (table-structured intent) must also fail Work-item CLI
        int001_cases = (
            ("plus_bullet", lambda txt: txt.rstrip() + "\n+ **URD-003** unmapped plus bullet\n"),
            ("plain_text_urd", lambda txt: txt.rstrip() + "\nUnmapped prose URD-003 reference.\n"),
            (
                "inline_code_comment_before_row",
                lambda txt: txt.replace(
                    "| `URD-002` |",
                    "<!-- note -->\n| `URD-003` | Uses `<!--` marker | Fail unmapped | High |\n| `URD-002` |",
                    1,
                ),
            ),
            (
                "inline_code_comment_prev_line_row",
                lambda txt: txt.replace(
                    "## Requirements & Acceptance Criteria\n",
                    "## Requirements & Acceptance Criteria\nEscaped `` `<!--` `` example.\n",
                    1,
                ).replace(
                    "\n\n## Business Rules & Constraints",
                    "\n| `URD-003` | Visible after inline code | Must fail | High |\n\n## Business Rules & Constraints",
                    1,
                ),
            ),
            (
                "secondary_urd_in_bullet",
                lambda txt: txt.rstrip() + "\n- **URD-001** also triggers URD-003\n",
            ),
        )
        for kind, transform in int001_cases:
            with self.subTest(pilot="INT-001", kind=kind), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-001")
                intent_path = bundle / "intent.md"
                updated = transform(intent_path.read_text(encoding="utf-8"))
                self.assertIn("URD-003", updated)
                intent_path.write_text(updated, encoding="utf-8")

                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 1, f"{kind}: {work_res.stdout + work_res.stderr}")
                self.assertIn("URD-003", work_res.stderr, f"{kind}: {work_res.stderr}")

        # 3. Strictness preserved on + bullets, multi-URD bullet declarations, real HTML comments, and positive inline-code control
        for bad_bullet in (
            "+ **URD-01** malformed two-digit plus bullet",
            "- **URD-001**, **URD-01** malformed second bullet declaration",
        ):
            with self.subTest(bad_bullet=bad_bullet), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-002")
                intent_path = bundle / "intent.md"
                lines = intent_path.read_text(encoding="utf-8").splitlines()
                lines.append(bad_bullet)
                bad_line_no = len(lines)
                intent_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                self.assertIn(f"intent.md:{bad_line_no}", work_res.stderr)

        # Real HTML comment alongside inline-code <!-- must still hide URD-999 while catching visible URD-003
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp, pilot="INT-002")
            intent_path = bundle / "intent.md"
            text = intent_path.read_text(encoding="utf-8")
            intent_path.write_text(
                f"{text.rstrip()}\n- Note on `<!--`\n<!-- hidden URD-999 -->\n+ **URD-003** visible\n",
                encoding="utf-8",
            )
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            self.assertIn("URD-003", work_res.stderr)
            self.assertNotIn("URD-999", work_res.stderr)

        # Positive control: INT-002 with inline-code `<!--` in prose and all visible URDs mapped -> (0, 0)
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp, pilot="INT-002")
            intent_path = bundle / "intent.md"
            intent_path.write_text(
                intent_path.read_text(encoding="utf-8").rstrip() + "\nหมายเหตุ: ตัวอย่าง `<!--` ใน inline code\n",
                encoding="utf-8",
            )
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 0, work_res.stderr)

        # 4. Inline-code `<!--` in test-report.md Section 12 before a Gap row (replace & append) must fail BOTH CLIs
        for append_mode in (False, True):
            with self.subTest(report_inline_code_gap_append=append_mode), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-001")
                report_path = bundle / "test-report.md"
                text = report_path.read_text(encoding="utf-8").replace(
                    "| `URD-001` | `FS-001` | `CLI-001` |",
                    "| `URD-001` | `FS-001` | `<!--` |",
                    1,
                )
                gap_row = "| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001` | Gap |"
                if append_mode:
                    updated, target_line = self._replace_or_append_s12_row(
                        text.replace("| `URD-001` | `FS-001` | `<!--` |", "| `URD-001` | `FS-001` | `CLI-001` |", 1),
                        gap_row,
                        append=True,
                    )
                    # Put inline-code `<!--` in the preserved first row and Gap in the appended row
                    updated = updated.replace("| `URD-001` | `FS-001` | `CLI-001` |", "| `URD-001` | `FS-001` | `<!--` |", 1)
                else:
                    lines = text.splitlines()
                    idx = next(i for i, ln in enumerate(lines) if "`URD-002`" in ln and "| Covered |" in ln)
                    lines[idx] = gap_row
                    updated = "\n".join(lines) + "\n"
                    target_line = idx + 1
                report_path.write_text(updated, encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                for res in (report_res, work_res):
                    self.assertIn(f"test-report.md:{target_line}", res.stderr)
                    self.assertIn("Gap", res.stderr)

    def test_r4_midline_unclosed_comment_cannot_hide_rows_or_bullets(self) -> None:
        # PLAN017-R4-SEC-M1: Mid-line unclosed <!-- must NOT set in_comment=True across following rows or bullets
        # 1. Section 12: Covered row with trailing unclosed <!-- followed by Gap row (replace & append) -> both CLIs exit 1
        for append_mode in (False, True):
            with self.subTest(section12_append=append_mode), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-001")
                report_path = bundle / "test-report.md"
                text = report_path.read_text(encoding="utf-8").replace(
                    "| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001` | Covered |",
                    "| `URD-001` | `FS-001` | `CLI-001` | `TC-HC-001`, `TC-NEG-001`, `TC-BVA-001`, `TC-EP-001` | Covered | <!--",
                    1,
                )
                gap_row = "| `URD-002` | `FS-002` | `CLI-001` | `TC-HC-001` | Gap |"
                lines = text.splitlines()
                idx = next(i for i, ln in enumerate(lines) if "`URD-002`" in ln and "| Covered |" in ln)
                if append_mode:
                    lines.insert(idx + 1, gap_row)
                    target_line = idx + 2
                else:
                    lines[idx] = gap_row
                    target_line = idx + 1
                report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                for res in (report_res, work_res):
                    self.assertIn(f"test-report.md:{target_line}", res.stderr)
                    self.assertIn("Gap", res.stderr)

        # 2. INT-002 & INT-001: Mid-line unclosed <!-- before visible unmapped URD-003 -> Work-item CLI exits 1
        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp, pilot="INT-002")
            intent_path = bundle / "intent.md"
            updated = intent_path.read_text(encoding="utf-8").replace(
                "- **URD-002**",
                "- **URD-002** <!--\n- **URD-003** unmapped after midline unclosed comment\n- **URD-002**",
                1,
            )
            intent_path.write_text(updated, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            self.assertIn("URD-003", work_res.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp, pilot="INT-001")
            intent_path = bundle / "intent.md"
            updated = intent_path.read_text(encoding="utf-8").replace(
                "| `URD-001` | Cross-check `URD-xxx` coverage between `intent.md` and `spec.md` | Every `URD-xxx` in `intent.md` appears in `spec.md`; missing mapping fails with exit code `1` | High |",
                "| `URD-001` | Cross-check `URD-xxx` coverage between `intent.md` and `spec.md` | Every `URD-xxx` in `intent.md` appears in `spec.md`; missing mapping fails with exit code `1` | High | <!--\n| `URD-003` | Unmapped after midline comment | Fails | High |",
                1,
            )
            intent_path.write_text(updated, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 0, report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            self.assertIn("URD-003", work_res.stderr)

    def test_b01r2_visibility_boundary_escaped_markers_and_property_diff(self) -> None:
        """B-01-R2 & m-05: Preserve visible token boundaries, escaped markers, and linear bullet scan."""
        import random
        import qa_report

        boundary_probes = [
            ("eng_prefix", "- prefix<!-- hidden URD-999 -->URD-003 must fail"),
            ("eng_suffix", "- URD-003<!-- hidden URD-999 -->suffix must fail"),
            ("thai_prefix", "- ข้อกำหนด<!-- hidden URD-999 -->URD-003 ต้องไม่ผ่าน"),
            ("thai_suffix", "- URD-003<!-- hidden URD-999 -->ต้องรองรับ"),
            ("multi_urd_adjacent", "- URD-001<!-- hidden URD-999 -->URD-003"),
            ("multi_urd_backtick", "- `URD-001`<!-- hidden URD-999 -->`URD-003`"),
            ("html5_short_eng", "- foo<!-->URD-003"),
            ("html5_dash_thai", "- ข้อกำหนด<!--->URD-003"),
        ]
        for label, probe_line in boundary_probes:
            for pilot in ("INT-002", "INT-001"):
                with self.subTest(probe=label, pilot=pilot):
                    with tempfile.TemporaryDirectory() as tmp:
                        bundle = self._copy_pilot(tmp, pilot=pilot)
                        intent_path = bundle / "intent.md"
                        intent_text = intent_path.read_text(encoding="utf-8")
                        intent_path.write_text(f"{intent_text.rstrip()}\n{probe_line}\n", encoding="utf-8")
                        report_res, work_res = self._run_dual_cli(bundle)
                        self.assertEqual(report_res.returncode, 0, report_res.stderr)
                        self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                        self.assertIn("URD-003", work_res.stderr)
                        self.assertNotIn("URD-999", work_res.stderr)

        # Escaped HTML comment markers: odd backslashes remain literal visible text; even backslashes open genuine comments.
        for label, escaped_line in (
            ("odd_1_backslash", "- \\<!-- URD-003 -->"),
            ("odd_3_backslashes", "- \\\\\\<!-- URD-003 -->"),
        ):
            with self.subTest(escaped=label):
                with tempfile.TemporaryDirectory() as tmp:
                    bundle = self._copy_pilot(tmp, pilot="INT-002")
                    intent_path = bundle / "intent.md"
                    intent_text = intent_path.read_text(encoding="utf-8")
                    intent_path.write_text(f"{intent_text.rstrip()}\n{escaped_line}\n", encoding="utf-8")
                    report_res, work_res = self._run_dual_cli(bundle)
                    self.assertEqual(report_res.returncode, 0, report_res.stderr)
                    self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                    self.assertIn("URD-003", work_res.stderr)

        with self.subTest(escaped="even_2_backslashes_genuine_comment"):
            with tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-002")
                intent_path = bundle / "intent.md"
                intent_text = intent_path.read_text(encoding="utf-8")
                intent_path.write_text(
                    f"{intent_text.rstrip()}\n- Note \\\\<!-- hidden URD-999 --> visible end\n",
                    encoding="utf-8",
                )
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 0, work_res.stdout + work_res.stderr)

        with self.subTest(escaped="odd_backslash_before_s12_gap"):
            with tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-001")
                report_path = bundle / "test-report.md"
                updated, line_no = self._replace_or_append_s12_row(
                    report_path.read_text(encoding="utf-8"),
                    "\\<!--\n| `URD-001` | `FS-001` | High | `TC-HC-001` | Gap |",
                    append=True,
                )
                report_path.write_text(updated, encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                self.assertIn(f"test-report.md:{line_no + 1}", report_res.stderr)
                self.assertIn(f"test-report.md:{line_no + 1}", work_res.stderr)

        # Anti-forgery: split Section 5 TC ID via inline HTML comment must be rejected (no token coalescing).
        with self.subTest(anti_forgery="section5_split_tc_id"):
            with tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-001")
                report_path = bundle / "test-report.md"
                report_text = report_path.read_text(encoding="utf-8")
                report_text = report_text.replace(
                    "| `TC-HC-001` | Valid Complete Work Item | Verify `INT-001` directory passes all checks | All 5 artifacts exist with matching IDs | 1. Run `python3 scripts/validate_work_item.py <dir> --require-review` | `INT-001` valid bundle | Exit code `0` and stdout `Work item validation PASSED` | High |",
                    "| `TC-HC-001` | Valid Complete Work Item | Verify `INT-001` directory passes all checks | All 5 artifacts exist with matching IDs | 1. Run `python3 scripts/validate_work_item.py <dir> --require-review` | `INT-001` valid bundle | Exit code `0` and stdout `Work item validation PASSED` | High |\n"
                    "| TC-HC-<!-- split -->990 | Forged TC ID | Split via inline comment | P | S | D | E | High |",
                    1,
                ).replace(
                    "`TC-EP-001` | Covered |",
                    "`TC-EP-001`, `TC-HC-990` | Covered |",
                    1,
                )
                report_path.write_text(report_text, encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
                self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)

        # Deterministic property-based differential tests (seed=20261214, 150 cases).
        rng = random.Random(20261214)
        int002_spec = (ROOT / "work" / "INT-002" / "spec.md").read_text(encoding="utf-8")
        tokens_prefix = ["alpha", "spec", "ข้อกำหนด", "รายการ", "`URD-001`", "URD-001"]
        tokens_suffix = ["beta", "item", "ต้องตรวจ", "ครบถ้วน", ""]
        comments = [
            "<!-- hidden URD-999 -->",
            "<!-- hidden URD-998 URD-999 -->",
            "<!-->",
            "<!--->",
        ]
        for case_idx in range(150):
            bullet_sym = rng.choice(["-", "*", "+"])
            pref = rng.choice(tokens_prefix)
            suf = rng.choice(tokens_suffix)
            cmt = rng.choice(comments)
            cmt_after = rng.choice(comments)
            vis_id = rng.choice(["URD-003", "URD-004"])
            placement = case_idx % 3
            if placement == 0:
                bullet_body = f"{pref}{cmt}{vis_id}{cmt_after}{suf}"
            elif placement == 1:
                bullet_body = f"{pref}{cmt}{vis_id}"
            else:
                bullet_body = f"{pref} {vis_id}{cmt_after}{suf}"
            expected_visible = {"URD-001", "URD-002", vis_id}
            if pref in ("`URD-001`", "URD-001"):
                expected_visible.add("URD-001")
            lines = [
                "# Intent",
                "- **URD-001**: base one",
                "- **URD-002**: base two",
                f"{bullet_sym} {bullet_body}",
            ]
            if case_idx % 2 == 0:
                lines.append("- Note \\<!-- URD-005 --> literal")
                expected_visible.add("URD-005")
            if case_idx % 3 == 0:
                lines.append("- Note \\\\<!-- URD-997 --> hidden")
            if case_idx % 4 == 0:
                lines.append("```markdown\nURD-996\n```")
            if case_idx % 5 == 0:
                lines.append("<!--\nURD-995\n-->")
            lines.append("- Inline code `` `<!--` `` marker keeps URD-004 visible")
            expected_visible.add("URD-004")

            intent_doc = "\n".join(lines) + "\n"
            visible_text = "\n".join(
                vis for _, vis, _ in qa_report.scan_markdown_lines(intent_doc)
            )
            found_urds = set(qa_report.URD_RE.findall(visible_text))
            hidden_only = {"URD-995", "URD-996", "URD-997", "URD-998", "URD-999"}
            self.assertTrue(
                expected_visible <= found_urds,
                f"case={case_idx}: missing {expected_visible - found_urds} in {visible_text!r}",
            )
            self.assertTrue(
                hidden_only.isdisjoint(found_urds),
                f"case={case_idx}: leaked hidden {hidden_only & found_urds}",
            )
            errs = validate_work_item.check_intent_to_spec(intent_doc, int002_spec)
            err_blob = "\n".join(errs)
            for req_urd in sorted(expected_visible - {"URD-001", "URD-002"}):
                self.assertIn(req_urd, err_blob, f"case={case_idx}: check_intent_to_spec missed {req_urd}")
            for hid_urd in hidden_only:
                self.assertNotIn(hid_urd, err_blob, f"case={case_idx}: leaked hidden {hid_urd} in errors")

        # m-05: 1,000-URD single bullet + trailing invalid **URD-01** correctness check.
        many_urds = ", ".join(["URD-001" if i % 2 == 0 else "URD-002" for i in range(1000)])
        long_intent = f"- {many_urds}, **URD-01**\n"
        long_errs = validate_work_item.check_intent_to_spec(long_intent, int002_spec)
        self.assertTrue(
            any("invalid URD declaration in bullet item" in e for e in long_errs),
            f"Expected invalid URD-01 bullet error, got: {long_errs}",
        )

    def test_b01r3_multiline_inline_code_spans_boundaries_and_bounded_perf(self) -> None:
        """B-01-R3: Preserve multiline inline-code state, block boundaries, unmatched delimiters, and linear perf."""
        import random
        import time
        import qa_report

        # 1. Multiline inline code spans must preserve visible unmapped URDs (exit 1 on both pilots).
        multiline_visible_probes = [
            (
                "single_backtick_repro",
                "- **URD-001** see `example\n  text <!-- URD-999 -->`",
                "URD-999",
            ),
            (
                "double_backtick_repro",
                "- **URD-001** see ``example `inner`\n  middle <!-- URD-999 -->\n  end``",
                "URD-999",
            ),
            (
                "comment_open_on_line1_inside_code",
                "- **URD-001** see `<!--\n  URD-999 -->`",
                "URD-999",
            ),
            (
                "shell_pipe_continuation_inside_code",
                "- **URD-001** run `cat input\n  | grep pattern <!-- URD-999 -->`",
                "URD-999",
            ),
            (
                "even_backslash_before_multiline_open_tick",
                "- **URD-001** slash \\\\`code\n  text <!-- URD-003 -->`",
                "URD-003",
            ),
            (
                "hard_linebreak_backslash_before_line2_tick",
                "- **URD-001** break \\\n`code\n  text <!-- URD-003 -->`",
                "URD-003",
            ),
            (
                "midline_comment_closing_on_next_line_stays_visible",
                "- **URD-001** text <!-- note\n  URD-999 --> still visible",
                "URD-999",
            ),
            (
                "mirror_pairing_must_not_hide_line_local_visible_urd",
                "- **URD-001** see `open\n  `<!-- URD-005 -->`",
                "URD-005",
            ),
            (
                "ordered_2_does_not_interrupt_paragraph",
                "- **URD-001** see `open\n  2) text <!-- URD-999 -->`",
                "URD-999",
            ),
            (
                "pipe_lines_without_delimiter_are_not_a_table",
                "- **URD-001** run `cat\n  | grep a\n  | grep b <!-- URD-999 -->`",
                "URD-999",
            ),
            (
                "deeply_indented_dash_is_continuation",
                "- **URD-001** see `open\n      - text <!-- URD-999 -->`",
                "URD-999",
            ),
            (
                "tab_indented_comment_is_continuation",
                "- **URD-001** see `open\n\t<!-- URD-999 -->`",
                "URD-999",
            ),
            (
                "tab_indented_multiline_comment_is_continuation",
                "- **URD-001** see `open\n\t<!--\n  URD-999 -->`",
                "URD-999",
            ),
            (
                "lazy_equals_line_in_list_item",
                "- **URD-001** see `open\n===\n  text <!-- URD-999 -->`",
                "URD-999",
            ),
            (
                "empty_list_marker_does_not_interrupt",
                "- **URD-001** see `open\n  - \n  text <!-- URD-999 -->`",
                "URD-999",
            ),
            (
                "nested_list_item_still_interrupts",
                "- **URD-001** stray ` tick\n    - nested `code\n      <!-- URD-999 -->`",
                "URD-999",
            ),
        ]
        for label, snippet, expected_urd in multiline_visible_probes:
            for pilot in ("INT-002", "INT-001"):
                with self.subTest(visible_probe=label, pilot=pilot), tempfile.TemporaryDirectory() as tmp:
                    bundle = self._copy_pilot(tmp, pilot=pilot)
                    intent_path = bundle / "intent.md"
                    intent_text = intent_path.read_text(encoding="utf-8")
                    intent_path.write_text(f"{intent_text.rstrip()}\n{snippet}\n", encoding="utf-8")
                    report_res, work_res = self._run_dual_cli(bundle)
                    self.assertEqual(report_res.returncode, 0, report_res.stderr)
                    self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
                    self.assertIn(expected_urd, work_res.stderr)

        # 2. Multiline positive controls (mapped URD-002 inside multiline 1-tick & 2-tick code spans -> exit 0).
        for label, snippet in (
            ("pos_single_tick", "- **URD-001** see `example\n  text <!-- URD-002 -->`"),
            ("pos_double_tick", "- **URD-001** see ``example `x`\n  text <!-- URD-002 -->``"),
        ):
            with self.subTest(positive_control=label), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-002")
                intent_path = bundle / "intent.md"
                intent_text = intent_path.read_text(encoding="utf-8")
                intent_path.write_text(f"{intent_text.rstrip()}\n{snippet}\n", encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 0, work_res.stdout + work_res.stderr)

        # 3. Unmatched delimiters, block/paragraph boundaries, escaped openers & genuine comments (URD-999 hidden -> exit 0).
        hidden_boundary_controls = [
            (
                "unmatched_single_tick_before_inline_comment",
                "- **URD-001** unmatched `backtick\n  text <!-- hidden URD-999 --> no closer",
            ),
            (
                "mismatched_double_open_single_after_comment",
                "- **URD-001** mismatched ``backtick\n  text <!-- hidden URD-999 --> single `",
            ),
            (
                "blank_line_paragraph_boundary",
                "- **URD-001** open `unmatched\n\n  text <!-- hidden URD-999 --> close `",
            ),
            (
                "new_list_item_boundary",
                "- **URD-001** open `unmatched\n- **URD-002** <!-- hidden URD-999 --> close `",
            ),
            (
                "atx_heading_boundary",
                "Paragraph open `unmatched\n## Notes <!-- hidden URD-999 --> close `",
            ),
            (
                "fenced_block_boundary",
                "- **URD-001** open `unmatched\n```markdown\nURD-998\n```\n<!-- hidden URD-999 --> close `",
            ),
            (
                "html_block_type2_interrupts_paragraph",
                "- **URD-001** open `unmatched\n<!--\n  hidden URD-999\n-->\nand `unmatched",
            ),
            (
                "escaped_opening_backtick_line1",
                "- **URD-001** escaped \\`not_code\n  text <!-- hidden URD-999 --> stray `",
            ),
        ]
        for label, snippet in hidden_boundary_controls:
            with self.subTest(hidden_control=label), tempfile.TemporaryDirectory() as tmp:
                bundle = self._copy_pilot(tmp, pilot="INT-002")
                intent_path = bundle / "intent.md"
                intent_text = intent_path.read_text(encoding="utf-8")
                intent_path.write_text(f"{intent_text.rstrip()}\n{snippet}\n", encoding="utf-8")
                report_res, work_res = self._run_dual_cli(bundle)
                self.assertEqual(report_res.returncode, 0, report_res.stderr)
                self.assertEqual(work_res.returncode, 0, f"{label}: {work_res.stdout + work_res.stderr}")

        # Comment spanning lines must not shift line numbers of later diagnostics.
        with self.subTest(multiline_comment_line_alignment="urd003_and_exact_lineno"), tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp, pilot="INT-002")
            intent_path = bundle / "intent.md"
            base_lines = intent_path.read_text(encoding="utf-8").rstrip().splitlines()
            extra = [
                "- **URD-001** prefix<!-- hidden",
                "  URD-999 -->URD-003",
                "- **URD-01** malformed after multiline comment",
            ]
            bad_bullet_line = len(base_lines) + 3
            intent_path.write_text("\n".join(base_lines + extra) + "\n", encoding="utf-8")
            _, work_res = self._run_dual_cli(bundle)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            self.assertIn("URD-003", work_res.stderr)
            self.assertIn("URD-999", work_res.stderr)
            self.assertIn(f"intent.md:{bad_bullet_line}: invalid URD declaration in bullet item", work_res.stderr)

        # 4. Section 12 multiline inline code in surrounding prose must not hide Gap row (both CLIs exit 1).
        with self.subTest(section12="multiline_code_before_gap"), tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp, pilot="INT-001")
            report_path = bundle / "test-report.md"
            report_text = report_path.read_text(encoding="utf-8").replace(
                "## Section 12: Traceability Matrix\n",
                "Note `open\n  <!-- not a comment -->`\n\n## Section 12: Traceability Matrix\n",
                1,
            )
            updated, gap_line = self._replace_or_append_s12_row(
                report_text,
                "| `URD-001` | `FS-001` | High | `TC-HC-001` | Gap |",
                append=True,
            )
            report_path.write_text(updated, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            self.assertIn(f"test-report.md:{gap_line}", report_res.stderr)
            self.assertIn(f"test-report.md:{gap_line}", work_res.stderr)

        # 5. Deterministic multiline differential property generator (seed=2026121406, 200 multiline documents).
        rng = random.Random(2026121406)
        int002_spec = (ROOT / "work" / "INT-002" / "spec.md").read_text(encoding="utf-8")
        hidden_pool = {"URD-994", "URD-995", "URD-996", "URD-997", "URD-998", "URD-999"}
        for case_idx in range(200):
            expected_visible = {"URD-001", "URD-002"}
            doc_lines = [
                "# Multiline Differential Intent",
                "- **URD-001**: base one",
                "- **URD-002**: base two",
            ]
            # Block A: multiline 1-tick or 2-tick inline code span across 2-3 lines
            ticks = "`" if rng.randint(0, 1) == 0 else "``"
            inner_noise = " `nested` " if ticks == "``" else " plain "
            vis_a = rng.choice(["URD-003", "URD-004"])
            expected_visible.add(vis_a)
            b_sym = rng.choice(["-", "*", "+"])
            if case_idx % 2 == 0:
                doc_lines.extend([
                    f"{b_sym} ข้อกำหนด {ticks}line1{inner_noise}",
                    f"  continuation <!-- {vis_a} --> end{ticks}",
                ])
            else:
                doc_lines.extend([
                    f"{b_sym} prefix {ticks}<!--",
                    f"  middle {vis_a}",
                    f"  --> suffix{ticks}",
                ])

            # Block B: unmatched backtick + genuine comment across boundary or same paragraph
            boundary_mode = case_idx % 4
            if boundary_mode == 0:
                doc_lines.extend([
                    "- **URD-001** unmatched `open",
                    "  still para <!-- hidden URD-999 --> no closer",
                ])
            elif boundary_mode == 1:
                doc_lines.extend([
                    "- **URD-001** unmatched `open",
                    "",
                    "New para <!-- hidden URD-998 --> trailing `",
                ])
            elif boundary_mode == 2:
                doc_lines.extend([
                    "- **URD-001** mismatched ``open",
                    "  continuation <!-- hidden URD-997 --> single `",
                ])
            else:
                doc_lines.extend([
                    "- **URD-001** escaped \\`open",
                    "  continuation <!-- hidden URD-996 --> trailing `",
                ])

            # Block C: fenced block + multiline HTML comment + escaped markers
            if case_idx % 3 == 0:
                doc_lines.extend(["~~~markdown", "URD-995", "~~~"])
            if case_idx % 5 == 0:
                doc_lines.extend(["<!--", "  URD-994", "-->"])
            if case_idx % 2 == 1:
                doc_lines.extend([
                    "- **URD-002** literal",
                    "  escaped \\<!-- URD-005 --> and \\\\<!-- URD-999 -->",
                ])
                expected_visible.add("URD-005")

            intent_doc = "\n".join(doc_lines) + "\n"
            scanned = qa_report.scan_markdown_lines(intent_doc)
            self.assertEqual(
                [ln_no for ln_no, _, _ in scanned],
                list(range(1, len(doc_lines) + 1)),
                f"case={case_idx}: physical line numbering drifted",
            )
            visible_text = qa_report.visible_id_text(intent_doc)
            found_urds = set(qa_report.URD_RE.findall(visible_text))
            self.assertTrue(
                expected_visible <= found_urds,
                f"case={case_idx}: missing {expected_visible - found_urds} in {visible_text!r}",
            )
            self.assertTrue(
                hidden_pool.isdisjoint(found_urds),
                f"case={case_idx}: leaked hidden {hidden_pool & found_urds} in {visible_text!r}",
            )
            errs = validate_work_item.check_intent_to_spec(intent_doc, int002_spec)
            err_blob = "\n".join(errs)
            for req_urd in sorted(expected_visible - {"URD-001", "URD-002"}):
                self.assertIn(req_urd, err_blob, f"case={case_idx}: missed {req_urd}")
            for hid_urd in hidden_pool:
                self.assertNotIn(hid_urd, err_blob, f"case={case_idx}: leaked {hid_urd}")

        # 6. SEC-M2: an open backtick in one definition row must not reveal a commented row below it.
        with self.subTest(sec_m2="unmatched_backtick_across_definition_rows"), tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp, pilot="INT-001")
            report_path = bundle / "test-report.md"
            report_text = report_path.read_text(encoding="utf-8").replace(
                "## Section 12: Traceability Matrix\n",
                "## Section 13: Extra\n\n| Test Case ID | Note |\n| :--- | :--- |\n"
                "| `TC-HC-998` | open ` tick |\n<!-- | `TC-HC-999` | ` | -->\n\n"
                "## Section 12: Traceability Matrix\n",
                1,
            )
            updated, _ = self._replace_or_append_s12_row(
                report_text,
                "| `URD-001` | `FS-001` | High | `TC-HC-999` | Covered |",
                append=True,
            )
            report_path.write_text(updated, encoding="utf-8")
            report_res, work_res = self._run_dual_cli(bundle)
            self.assertEqual(report_res.returncode, 1, report_res.stdout + report_res.stderr)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            self.assertIn("undefined test case ID: TC-HC-999", report_res.stderr)
            self.assertIn("undefined test case ID: TC-HC-999", work_res.stderr)

        # 7. spec.md has the same shape: an FS inside a multiline code span still needs task coverage.
        with self.subTest(spec_fs="multiline_code_span"), tempfile.TemporaryDirectory() as tmp:
            bundle = self._copy_pilot(tmp, pilot="INT-002")
            spec_path = bundle / "spec.md"
            spec_text = spec_path.read_text(encoding="utf-8").rstrip()
            spec_path.write_text(f"{spec_text}\n\nNote `example\n  text <!-- FS-999 -->`\n", encoding="utf-8")
            _, work_res = self._run_dual_cli(bundle)
            self.assertEqual(work_res.returncode, 1, work_res.stdout + work_res.stderr)
            self.assertIn("FS-999", work_res.stderr)

        # 8. Long adversarial input scales near-linearly (ratio bound, independent of runner speed).
        def build(scale: int) -> str:
            runs = [f"  x {'`' * k} word_{k}" for k in range(1, 150 * scale + 1)]
            filler = ["  \\` escaped and ``paired`` text <!-- never closed" for _ in range(2000 * scale)]
            return "\n".join(
                ["- **URD-001** start", *runs, *filler, "  tail `a", "  <b> URD-003`"]
            )

        timings = []
        for scale in (1, 2):
            doc = build(scale)
            best = float("inf")
            for _ in range(3):
                t0 = time.perf_counter()
                found = qa_report.visible_id_text(doc)
                best = min(best, time.perf_counter() - t0)
            self.assertIn("URD-003", found)
            timings.append(best)
        self.assertGreater(len(build(1)), 100_000)
        # Input grows about 2.6x from scale 1 to 2; quadratic behaviour would exceed 6x.
        self.assertLess(timings[1], max(timings[0], 0.005) * 6, f"timings={timings}")


if __name__ == "__main__":
    unittest.main()
