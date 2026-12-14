---
plan_id: PLAN-INT-001
intent_ref: INT-001
spec_ref: SPEC-001
owner: dev-coding-agent
---

# Implementation Plan: Work Item Traceability Validator (`INT-001`)

## 1. Scope & Target Files
- **Files to Create:** `scripts/validate_work_item.py`, `tests/test_work_item_validator.py`
- **Files to Modify:** None
- **Protected Files (Do Not Modify):** `work/INT-001/test-report.md`, `docs/operating-model/constitution.md`, `docs/contracts/**`

## 2. Step-by-Step Execution Strategy
1. **Task `TASK-001` (`FS-001`):** Implement `check_intent_to_spec` checking `URD-xxx` coverage and non-empty invariant.
2. **Task `TASK-002` (`FS-002`):** Implement `check_spec_downstream` + CLI (`validate_work_item.py`) checking `FS-xxx` coverage across `spec.md`, `tasks.json`, `test-report.md`, and optional `--require-review`.
3. Verify `work/INT-001` itself passes both `validate-contracts.py` and `validate_work_item.py`, then record evidence in `tasks.json`.

## 3. Verification Commands
- Unit tests: `python3 -m unittest tests/test_work_item_validator.py -v`
- Contract & work item validation: `python3 scripts/validate_work_item.py work/INT-001 --require-review`

## Review Round 3

- Reproduce missing and partial mappings with copies of the pilot artifacts. Keep the QA test report as the baseline.
- Read URD/FS pairs from the Requirement-to-Spec Mapping columns and require each intent URD to have a mapped FS. Compare those pairs with the QA traceability matrix.
- Record local verification and the evidence needed for the human gates in `REVIEW.md`.

## Review Round 4

- In a temporary copy of the pilot, add a second URD that maps to an existing FS. Verify both validators return exit `1` when its Covered row lacks a valid test case ID.
- Enforce the requirement on each row before aggregating test references by function. Verify the same fixture passes once the shared function's existing test case is listed on the new row.
- Record the retrospective Gate 1–2 statement and track the PR head and CI run evidence for Gate 3.

## Review Round 5

- Reproduce undefined test case references in both CLI validators using a temporary pilot copy.
- Read defined test case IDs from the QA report's definition tables. Require traceability and work-item task references to resolve to a definition and report the missing ID.
- Verify from the staged snapshot and record the PR and CI evidence required for Gate 3.

## 4. Rollback / Failure Plan
- Delete `scripts/validate_work_item.py` and `tests/test_work_item_validator.py`.

## Addendum A1 — As-built scope (อนุมัติแล้ว)

ใช้คู่กับ [SPEC-001 Addendum A1](spec.md#addendum-a1--as-built-behaviour) บันทึกสิ่งที่ทำจริงในรีวิวรอบ 3–5 (PR #2) ไม่มีการแก้โค้ดเพิ่ม

- **Files to Create (แทน §1):** `scripts/validate_work_item.py`, `scripts/qa_report.py`, `tests/test_work_item_validator.py`
- **Files to Modify (แทน "None" ใน §1):** `scripts/validate-contracts.py` (CI gate)
- **Protected Files:** ตามเดิม
- **Verification Commands (เพิ่มจาก §3):**
  - `python3 scripts/validate-contracts.py --check-defaults`
  - `python3 scripts/validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md`
- **Regression tests ของกติกาที่เพิ่ม** (`tests/test_work_item_validator.py`):
  - `test_mismatched_urd_fs_pair_in_traceability_matrix_fails`
  - `test_covered_pair_on_shared_fs_requires_its_own_test_reference` (ทั้งสองตัวตรวจ)
  - `test_undefined_test_case_in_matrix_and_tasks_is_rejected` (ทั้งสองตัวตรวจ)
  - `test_empty_test_refs_or_missing_tc_or_wrong_fs_mapping_fails`
- **Rollback (แทน §4):** ตาม SPEC-001 A1.6 ห้ามลบไฟล์ตรง ๆ

## Addendum A2 — Validator Alignment (`PLAN-017`)

ใช้คู่กับ [SPEC-001 Addendum A2](spec.md#addendum-a2--validator-alignment--testable-subset-plan-017) และ [แผน PLAN-017 Revision 3](../../docs/plans/plan-017-int-001-a1-alignment.md)

- **Files Modified (Validator & Specs):**
  - `scripts/qa_report.py`: เพิ่ม `scan_markdown_lines()` (inline-code-span-aware สำหรับ `` `<!--` ``, escaped marker `\<!--` vs `\\<!--`, และแทน inline comment ด้วยช่องว่างเดียว `" "` เพื่อรักษา `\b` boundary — `B-01-R2`), `visible_lines()`, `is_separator_row()`, `is_separator_like()`, `parse_id_cell()`, และ `parse_traceability_matrix()` พร้อม table state machine, canonical Header+Separator และ strict comma-separated `TEST_CASE_ID_FULL_RE`
  - `scripts/validate-contracts.py`: ใช้ `visible_lines()`, `defined_test_case_ids()` และ `parse_traceability_matrix(..., allow_partial=True)`
  - `scripts/validate_work_item.py`: ใช้ `scan_markdown_lines()`, `visible_lines()`, `is_separator_like()`, `parse_id_cell()`, `parse_spec_urd_fs_mapping()` และ `parse_traceability_matrix(..., allow_partial=False)` โดยคง structured checks แบบ additive เหนือ visible `URD_RE` ทั้งไฟล์ (`B-01-R`, `FS-001` monotonicity), รองรับ bullet `[-*+]` + comma-separated declarations (`INT-002`) และใช้ `.match(raw, cursor)` แบบเชิงเส้น (`m-05`)
  - `scripts/qa_report.py` (รอบ 6 `B-01-R3`): `visible_id_text()` แบบ additive สำหรับ inline code ข้ามบรรทัด และ index backtick runs
  - `tests/test_work_item_validator.py`: เพิ่มคลาส `TestA2ValidatorAlignment` (14 กลุ่มทดสอบครอบคลุม C1–C6, adversarial bypasses, ALT2 `B-01`/`M-01`–`M-03`/`m-01`, Round 2 `B-01-R`, `PLAN017-R4-SEC-M1`, `B-01-R2` + 150-case `Random(20261214)` property-based diff และ `m-05`; 40 tests รวมทั้งไฟล์; ไม่แตะ 25 tests เดิม)
  - `work/INT-001/spec.md`, `plan.md`, `tasks.json`, `change-digest.md`
- **Verification Commands:**
  - `SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -p 'test_work_item_validator.py' -v`
  - `python3 -B scripts/validate_work_item.py work/INT-001 --require-review --require-digest`
  - `python3 -B scripts/validate_work_item.py work/INT-002 --require-review --require-digest`
  - `python3 -B scripts/validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md`
  - `python3 -B scripts/validate-contracts.py --check-defaults`
  - `SDLC_TRACE_LEVEL=off python3 -B evals/run_evals.py --mode contract`
- **New Regression Tests (`TestA2ValidatorAlignment` in `tests/test_work_item_validator.py`):**
  - `test_positive_controls_both_pilots_four_digit_and_mixed_case_covered`
  - `test_c1_sec_m1_status_normalization_across_both_clis`
  - `test_c2_sec_m2_hidden_definitions_are_rejected_for_covered_and_partial`
  - `test_c3_sec_m3_intent_declarations_and_int_002_bullets`
  - `test_c5_c6_diagnostic_privacy_and_mixed_validity_matrix`
  - `test_adversarial_parser_bypasses_from_security_audit`
  - `test_b01_intent_visible_urd_after_html_comment`
  - `test_m01_header_recognition_by_table_state_and_position`
  - `test_m02_canonical_header_and_separator_enforced`
  - `test_m03_every_test_case_id_in_comma_separated_cell_validated`
  - `test_m01_minor_malformed_spec_mapping_rows_rejected_replace_and_append`
  - `test_b01r_visible_urd_monotonicity_and_inline_code_comments`
  - `test_r4_midline_unclosed_comment_cannot_hide_rows_or_bullets`
  - `test_b01r2_visibility_boundary_escaped_markers_and_property_diff`

### Addendum 1 หลัง Round 7

- [W1–W4](../../docs/plans/plan-017-gate-2-visibility-addendum.md) ใช้แทนรายละเอียด visibility เดิมที่ขัดกัน คง C1–C6 และข้อเลื่อนของ A1
- รัน `SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -p 'test_visibility_contract.py'` ตรวจ V1–V8 เพิ่มจากชุดเดิม เทียบ release และ Round 6 ทีละ CLI บน fixture เดียวกัน
- อ่านผล [Independent Review](../../docs/plans/plan-017-review.md) และตรวจ SHA ใน A2.5 ก่อนเสนอ Gate 3 แยกการตัดสิน INT-001 ออกจาก PLAN-017
