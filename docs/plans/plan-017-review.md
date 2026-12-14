---
review_id: REV-017
plan_ref: PLAN-017
intent_ref: INT-001
spec_ref: SPEC-001 (Addendum A2)
worktree: .worktrees/PLAN-017
branch: docs/PLAN-017-int-001-a1-alignment
baseline_sha: 84f8e4374bc981fdf7d7e0aafd5d436a6b204d3a
verdict: approved_for_human_gate
review_scope: PLAN-017 Addendum 1 code and security
gate_3: approved
---

# Independent Code & Security Review Record — PLAN-017 Revision 3 (C1–C6)

> บันทึกผลตรวจอิสระ (`Implementer ≠ Verifier`) ตาม [แผน PLAN-017 Revision 3](plan-017-int-001-a1-alignment.md) บน worktree `.worktrees/PLAN-017`
> **สถานะของ `INT-001` Gate 3:** เอกสาร [work/INT-001/REVIEW.md](../../work/INT-001/REVIEW.md) ยังคง **`verdict: blocked_security`** (รอบ 8) แยกจากงานนี้ การปิด `PLAN-017` (`M-04`, `SEC-M1`–`SEC-M3`, `SEC-M5`, `C5`, `C6`) เป็นเงื่อนไขจำเป็นแต่ยังไม่เพียงพอจนกว่าจะมี Round 9 re-review ของ `INT-001` และคำตัดสิน Human ต่อ `SEC-B1`, `SEC-M4`, `M-02` และ `M-03`

---

## Round 1 — Initial Independent Review & Security Audit (`2026-12-14`, Pending Remediation)

### 1.1 Code Review (`code-reviewer-agent` · `5b552107`)
- **Round 1 Verdict:** `changes_requested` *(0 code/security defects ในฟังก์ชันที่ตรวจสอบ; ติดข้อจำกัด subagent ไม่มี shell tool และเอกสารอ้างถึงไฟล์รีวิวนี้ก่อนถูกสร้าง)*
- **Findings Summary:**
  - **Blocker (Environment / Tooling Gap):** Subagent environment มีเฉพาะเครื่องมืออ่าน/สื่อสาร ไม่มี shell tool จึงไม่สามารถรัน `unittest`, dual-CLI probes หรือ `shasum` เองได้
  - **Major (Premature / Broken Artifact Citation):** `work/INT-001/change-digest.md`, `docs/handoff/2026-12-14-plan-017-int-001-a1-alignment-digest.md` และ `docs/handoff/2026-12-14-plan-017-postmortem.md` อ้างถึง `docs/plans/plan-017-review.md` ก่อนที่ไฟล์นี้จะถูกสร้างขึ้น
  - **Minors (3):**
    1. `work/INT-001/spec.md` Addendum A2 (`A2.4`) ยังระบุ "รอ candidate commit SHA หลัง Gate 3" (จะต้องผูก exact candidate SHA ใน Gate 3 packet / PR head)
    2. `scripts/qa_report.py:113-133`: `if not cells: column = None` ล้าง cursor เมื่อมี block comment/code block คั่นกลางตารางนิยาม (สอดคล้องกับ CommonMark table termination และ subset ใน A2.1)
    3. `scripts/qa_report.py:203`: Section 12 column 4 (`Test Case IDs`) ใช้ `TEST_CASE_ID_RE.findall` ตาม scope เดิมของ `PLAN-017:83`

### 1.2 Security Audit (`security-audit-agent` · `bac69a12`)
- **Round 1 Verdict (PLAN-017 Delta):** `changes_requested` *(0 Critical / 0 High Blockers; 2 Medium Parser Bypasses; 4 Minor Notes)* · **`INT-001` Overall:** `blocked_security` *(unchanged)*
- **Security Findings Identified:**
  - **Medium `[PLAN017-SEC-M1]`:** `visible_lines()` ใน `scripts/qa_report.py` สแกนลบ `<!--` *ก่อน* จับ `_FENCE_OPEN_RE` ในบรรทัดเดียวกัน ทำให้บรรทัดเปิด fence ที่มี `<!--` ใน info string (เช่น ```` ```markdown <!-- ````) ตั้ง `in_comment = True` ค้างหลังปิด fence และซ่อนแถว `Gap` ที่ตามมาได้
  - **Medium `[PLAN017-SEC-M2]`:** `parse_traceability_matrix()` และ `validate-contracts.py` รับหัวข้อ `## Section 12: Traceability Matrix` แรกแล้วหยุดที่ `##` ถัดไป ทำให้หัวข้อ Section 12 ซ้ำด้านล่าง (หรือต่อท้ายชื่อหัวข้อ) ถูกข้ามโดยไม่ตรวจ
  - **Minor `[PLAN017-SEC-m1]`:** `is_separator_row()` ตรวจเฉพาะช่องไม่ว่าง ทำให้แถวสั้น `| :--- |` หรือแถว sparse `| --- | | | | |` ถูกข้ามแทนที่จะถูกปฏิเสธ
  - **Minor `[PLAN017-SEC-m2]`:** `defined_test_case_ids()` ไม่ reset `header` เมื่อพบหัวข้อ `## ` ที่ไม่ใช่ `## Section N:` (เช่น `## Appendix`)
  - **Minor `[PLAN017-SEC-m3]` / `[PLAN017-SEC-m4]`:** Column 4 ใช้ `TEST_CASE_ID_RE.findall()` ตาม A2.1; edge cases นอก Canonical subset (`<!-->` คั่นบรรทัด, Unicode line separators, 4-space indent)
- **Confirmed Clean in Round 1:** `C5` diagnostic privacy (0 leaks ของคอลัมน์ 3 หรือค่า status ดิบใน CLI และ docs/handoffs), `C3` / `INT-002` bullet compatibility, ReDoS linearity, import isolation (PLAN-011), zero `subprocess`/`eval`/`exec`, protected path boundary

---

## Round 1 Remediation Applied (RCA → Failing-First Test → Fix)

แก้ไขโดยอ้างอิง postmortem ใน [2026-12-14-plan-017-postmortem.md](../handoff/2026-12-14-plan-017-postmortem.md):
1. **Failing-First Regression (`tests/test_work_item_validator.py`):** เพิ่ม `test_adversarial_parser_bypasses_from_security_audit` ทดสอบ `PLAN017-SEC-M1` (fence info-string `<!--` + post-fence `Gap`), `PLAN017-SEC-M2` (duplicate Section 12 heading), `PLAN017-SEC-m1` (sparse และ short separator rows) และ `PLAN017-SEC-m2` (non-Section H2 heading หลัง Section 6); ยืนยัน Red (`0 != 1`) ก่อนแก้
2. **`PLAN017-SEC-M1` (`scripts/qa_report.py` `visible_lines`):** ตรวจ `_FENCE_OPEN_RE` บน `line` เมื่ออยู่นอกคอมเมนต์ *ก่อน* สแกน `<!-- ... -->` เพื่อไม่ให้ info string ของ fence เปิดสถานะ `in_comment`
3. **`PLAN017-SEC-M2` (`scripts/qa_report.py` `parse_traceability_matrix`, `scripts/validate-contracts.py` `validate_test_report_markdown`):** ยึดหัวข้อตรงบรรทัด `^## Section <N>: ...$` และตรวจพบ duplicate `## Section 12: Traceability Matrix` แล้วปฏิเสธทันทีทั้งสอง CLI
4. **`PLAN017-SEC-m1` (`scripts/qa_report.py` `is_separator_row` & `parse_traceability_matrix`):** บังคับ `bool(cells) and all(_SEPARATOR_CELL_RE.match(c) for c in cells)` และตรวจ `len(cells) < 5` ก่อน `is_separator_row` ใน Section 12
5. **`PLAN017-SEC-m2` (`scripts/qa_report.py` `defined_test_case_ids`):** reset `header = ""` และ `column = None` เมื่อพบหัวข้อ `## ` ใด ๆ ที่ไม่ตรง `SECTION_RE`
6. **Pre-Round-2 Parent Verification Results:**
   - `test_work_item_validator.py`: `31 tests` OK (`0 failed, 0 skipped`)
   - `test_phase3_harness.py` + `test_import_isolation.py`: `14 tests` OK (`0 failed, 0 skipped`)
   - Mutation suite `M-C1`–`M-C6`: 6/6 `KILLED`

---

## Round 2 — Re-Verification & Independent Runtime Execution (`2026-12-14`)

### 2.1 Security Audit Round 2 (`security-audit-agent` · `bac69a12`)
- **Round 2 Security Verdict (PLAN-017 Delta):** **`approved_for_human_gate`** *(0 Critical / 0 High / 0 Medium findings remain)*
- **`INT-001` Overall Gate 3 Verdict:** **`blocked_security`** *(unchanged — pre-existing Round 8 `SEC-B1` High Blocker and `SEC-M4` Medium remain separate)*
- **Verified Closed:**
  - `PLAN017-SEC-M1`: `visible_lines()` matches `_FENCE_OPEN_RE` prior to `<!--` scan outside comments (`qa_report.py:56-78`) — **CLOSED**.
  - `PLAN017-SEC-M2`: `parse_traceability_matrix()` matches exact `## Section 12: Traceability Matrix` and rejects duplicate Section 12 headings; `validate-contracts.py:103` anchors all 13 required headings line-strictly — **CLOSED**.
  - `PLAN017-SEC-m1`: `is_separator_row()` requires all cells to match `_SEPARATOR_CELL_RE`; `len(cells) < 5` precedes separator check in Section 12 — **CLOSED**.
  - `PLAN017-SEC-m2`: `defined_test_case_ids()` resets `header = ""` and `column = None` on non-Section H2 headings — **CLOSED**.
- **Residual Notes (Minor / outside A2.1 subset):** Multi-line `--> ```python` closing-then-fence on same line; Column 4 `.findall()` per `PLAN-017:83` (`PLAN017-SEC-m3`); `<!-->` / `\u2028` / 4-space indent (`PLAN017-SEC-m4`); harmless `.replace` no-op at `test_work_item_validator.py:745-748` (removed before final verification pass).

### 2.2 Code Review Round 2 (`code-reviewer-agent` · `5b552107`)
- **Round 2 Static Verdict:** **`approved_for_runtime_verification`** *(0 Blocker / 0 Major on static code, security remediations, oracle integrity, and review/digest artifact alignment; shell execution performed independently by `Independent Runtime Verifier` below)*
- **Minor Notes Resolved Before Final Verification Pass:** Updated `30/30` → `31/31` in `work/INT-001/change-digest.md` (§5) and removed the no-op `.replace` at `tests/test_work_item_validator.py:745-748`.

### 2.3 Independent Runtime Verification (`Independent Runtime Verifier` · `f890d700` & Final Post-Cleanup Pass)
- Executed read-only in `.worktrees/PLAN-017` (`SDLC_TRACE_LEVEL=off`, macOS arm64, Python 3.14.10):
  - `unittest discover -s tests -p 'test_work_item_validator.py' -v`: **`Ran 31 tests` — `OK`** (0 failed, 0 skipped; original 25 tests intact)
  - `unittest tests/test_phase3_harness.py tests/test_import_isolation.py -v`: **`Ran 14 tests` — `OK`**
  - Independent Dual-CLI temp-copy probe matrix (`INT-001` & `INT-002`): **`total=49 passed=49 failed=0`** (short row/missing FS/missing URD in replace & append modes, 0 leaks of synthetic col-3 marker in stdout/stderr, 16 hidden comment/fence probes `(1,1)`, `PLAN017-SEC-M1`/`M2` `(1,1)`, `Partial` `(0,1)`, `Gap`/unknown `(1,1)` with raw unknown token not echoed, `INT-001` & `INT-002` malformed declarations `(0,1)`)
  - Pilots & contracts: `work/INT-001` (`--require-review --require-digest`) `PASSED`, `work/INT-002` (`--require-review --require-digest`) `PASSED`, `--digest-file docs/handoff/2026-12-14-plan-017-int-001-a1-alignment-digest.md` `PASSED`, `validate-contracts.py` (`--check-defaults`, `INT-001`, `INT-002`) `PASSED`
  - Oracle & review integrity: `shasum -a 256 work/INT-001/test-report.md` = `f6a9930441f848650ec915cb734416d1d1e6e0de5f33008017eb197cf391fb67`; `work/INT-001/REVIEW.md` stays `verdict: blocked_security`; `grep` for synthetic col-3 marker across all 6 docs = 0 matches
  - Final post-cleanup pass (`400 tests`: `396 passed`, `4 skipped` on macOS — Windows launcher/TZ/FastAPI tests rely on CI 6/6) + `evals --mode contract` + `validate-pr-governance` + `sync-adapters --check` + `doctor --strict` verified before Gate 3 stop

### 2.4 Trace Binding & Export Status
- Human registered trace checkout binding (`.sdlc/trace-bindings/.../ba6131e7-6135-43bf-99e0-cb9d9f691c9e/checkouts.json` → `.worktrees/PLAN-017` = `PLAN-017`).
- Verbatim `sdlc_trace.py summary --work-item PLAN-017`: `sessions=0 events=0 blocked=0 failures=0 avg_duration_ms=None` (เนื่องจาก Antigravity session `ba6131e7` ส่ง hook `cwd` เป็น main repo root จึงไม่ตรง key `.worktrees/PLAN-017`; session summary จริงของ `ba6131e7`: `sessions=1 events=243 blocked=1 failures=0`). ไม่ได้สร้าง `plan-017-trace.md` ปลอม; คงบันทึกข้อจำกัดนี้ไว้ชัดเจนสำหรับ Gate 3

### 2.5 Combined Gate 3 Readiness Verdict (Pre-ALT2)
- **PLAN-017 Revision 3 Verdict (Round 2):** `approved_for_human_gate` (ถูกส่งเข้าตรวจอิสระรอบ ALT2 แล้วด้านล่าง)
- **INT-001 Gate 3 Verdict:** **`blocked_security`** (คงเดิมตาม Round 8 จนกว่าจะจัดการ/ตัดสิน `SEC-B1`, `SEC-M4`, `M-02`, `M-03`, minors และตรวจ Round 9 บน candidate SHA)

---

## Round 3 — ALT2 Request Changes Remediation & Independent Re-Verification (`2026-12-14`)

### 3.1 ALT2 Remediation Scope (`B-01`, `M-01`, `M-02`, `M-03`, `m-01`, `m-02`)
1. **`B-01` (Blocker):** `scripts/qa_report.py` (`scan_markdown_lines`) แยกบรรทัด `is_comment_only` (`<!-- ... -->`, `<!-->`, `<!--->`) ออกจากบรรทัดว่างและกัน fence-open หลัง `-->` ในบรรทัดเดียวกัน; `check_intent_to_spec`, `defined_test_case_ids`, `parse_traceability_matrix` และ `parse_spec_urd_fs_mapping` คงสถานะ `active` ข้าม comment-only lines
2. **`M-01` (Major):** บังคับ table state machine (`outside`/`before_table` → `expect_sep` → `active`/`other_table`/`after_table`) ในทั้ง 4 parsers ให้รับ header เฉพาะแถวแรกของตารางในตำแหน่งคอลัมน์ canonical เท่านั้น; ปฏิเสธ mid-table header/separator spoofing ทั้ง replace และ append
3. **`M-02` (Major):** บังคับคู่ canonical Header + matching-width Separator (`is_separator_row(cells) and len(cells) == header_cols`) ทุกตาราง (คงการตรวจ `Gap` ของ `test_phase3_harness.py` เมื่อขาด header/separator)
4. **`M-03` (Major):** เพิ่ม `TEST_CASE_ID_FULL_RE` และตรวจทุก token ที่คั่นด้วยจุลภาคผ่าน `parse_id_cell(..., TEST_CASE_ID_FULL_RE)` ในทั้ง Section 12 col 4 (`Covered` และ `Partial`) และตารางนิยาม โดยไม่ echo token ผิดรูป
5. **`m-01` (Minor):** กำหนด Reject disposition ใน `work/INT-001/spec.md` (Addendum A2.1) และเพิ่ม `parse_spec_urd_fs_mapping()` ปฏิเสธแถวเสียใน `spec.md` `Requirement-to-Spec Mapping` ด้วย `spec.md:<line>`
6. **`m-02` (Minor):** บันทึก pre-commit SHA-256 fingerprints บน baseline `84f8e437` พร้อมสถานะ `pending_post_commit_sha_binding` และขั้นตอนผูก candidate commit SHA หลัง Human Gate 3

### 3.2 Independent Code Review & Security Audit Results (ALT2)
- **Code Reviewer (`code-reviewer-agent` · `d26b1322`):**
  - **Static Finding Status:** `0 code/security defects` ในการแก้ `B-01`, `M-01`, `M-02`, `M-03`, `m-01`, `m-02`; Oracle integrity (`tests/test_phase3_harness.py`, `tests/test_work_item_validator.py:1-378`, `work/INT-001/test-report.md`, `work/INT-001/REVIEW.md`) และ `INT-002` compatibility ครบถ้วน
  - **Round Verdict at Static Check:** `changes_requested` *(เนื่องจาก subagent ไม่มี shell tool, ณ ขณะตรวจ `docs/handoff/plan-017-trace.md` ยังไม่ได้ export และ `plan-017-review.md` ยังไม่ได้อัปเดต Round 3 + 1 Minor เรื่อง empty Requirements table fallback)*
  - **Resolutions Applied:** (1) แก้ Minor empty Requirements table (`saw_structured = True` เมื่อเข้าสู่ `active` ใน `scripts/validate_work_item.py` พร้อม regression subtest), (2) Export `docs/handoff/plan-017-trace.md` (`Sessions: 4, Events: 187`), (3) อัปเดต `docs/plans/plan-017-review.md` Round 3, และ (4) รันชุดตรวจ runtime + `shasum -a 256` ครบชุดหลังแก้ครั้งสุดท้าย
- **Security Auditor (`security-audit-agent` · `ebe37202`):**
  - **PLAN-017 ALT2 Security Verdict:** **`approved_for_human_gate`** *(0 Critical / 0 High / 0 Medium; 1 Low `ALT2-SEC-L1` เรื่อง citation `plan-017-trace.md` ซึ่งปิดแล้วด้วยการ export จริง; 2 Info: ปรับ regex `_is_spec_mapping_header` เป็น `r"\([^)]*\)$"` แบบ $O(n)$ แล้ว และคงขอบเขต A2.1/A1.4)*
  - **INT-001 Overall Gate 3 Verdict:** **`blocked_security`** *(คงเดิม)*

### 3.3 Pre-Commit File SHA-256 Fingerprints (`m-02` · `pending_post_commit_sha_binding`)
- **Baseline:** `84f8e4374bc981fdf7d7e0aafd5d436a6b204d3a` (`v0.8.0`)
- `scripts/qa_report.py`: `6c59ea47280abc8cffee8ff10b2d98fe6727e5f185d8170539a8bc0573a41a44`
- `scripts/validate-contracts.py`: `dd779a72949977689679b0220841d5e84d6a4c1288f009a5db8fff33cbb8421d`
- `scripts/validate_work_item.py`: `d7097f0c141935f77a63fd3ef4f5031b24519e75d818fe98596b95e9e3b70437`
- `tests/test_work_item_validator.py`: `7fc8a405553911051b555abcf76aad5b9e3014d0f0574d7b1eaa2d19adfcec21`
- `work/INT-001/test-report.md` (unchanged oracle): `f6a9930441f848650ec915cb734416d1d1e6e0de5f33008017eb197cf391fb67`
- `tests/test_phase3_harness.py` (unchanged oracle): `1d70e17befa9f942e9778b855ff6ffdfc2a368d994ae302b5cfaee01959e86b0`
- `work/INT-001/REVIEW.md` (unchanged Round 8): `89e5085e108ad16aa892c75f12b01ddb65d58b7c72d272bb389db389ae286409`

### 3.4 Trace Binding, Mutation, Monotonicity & Final Runtime Verification
- **Trace Summary & Export (`PLAN-017`):** `python3 -B scripts/sdlc_trace.py export --work-item PLAN-017 --out docs/handoff/plan-017-trace.md` → **`Sessions: 4`, `Events: 187`, `Blocked by guard: 0`, `Failed tool calls: 0`**
- **Corpus Monotonicity & Mutation:** Dual-CLI corpus monotonicity `13/13` (0 Reject-to-Accept regressions vs `84f8e437`); Mutation suite `11/11 KILLED` (`M-C1`–`M-C6`, `M-B01`, `M-M01`–`M-M03`, `M-m01`)
- **Post-Commit `m-02` Binding Requirement:** หลัง Human อนุมัติ Gate 3 และ commit ให้บันทึก candidate commit SHA (`git rev-parse HEAD`) ลงใน `spec.md` (A2.4), `tasks.json`, `plan-017-review.md`, และ Digest พร้อมรันชุดตรวจซ้ำและรอ CI 6/6 ผ่าน

### 3.5 Combined Gate 3 Readiness Verdict (Round 3 — Pre-`B-01-R`)
- **PLAN-017 ALT2 Verdict (Round 3):** `approved_for_human_gate` (ถูกส่งเข้า Independent Review Round 2 และพบ `B-01-R` ด้านล่าง)
- **INT-001 Gate 3 Verdict:** **`blocked_security`** (คงเดิมตาม Round 8 จนกว่าจะจัดการ/ตัดสิน `SEC-B1`, `SEC-M4`, `M-02`, `M-03`, minors และตรวจ Round 9 บน candidate SHA)

---

## Round 4 — Round 2 `Request Changes` (`B-01-R`) Remediation & Independent Review (`2026-12-14`)

### 4.1 `B-01-R` Root Cause & Structural Remediation
- **Trigger (`Request Changes` on `d7097f0c`):** Differential probes บน `INT-002` พบ Reject-to-Accept regression 5 กรณีใน `check_intent_to_spec()`: (1) bullet `+`, (2) plain-text URD, (3) multiple URDs ในหนึ่ง bullet, (4) visible URD หลัง inline-code `` `<!--` ``, และ (5) secondary URD reference ใน bullet
- **Remediation Applied:**
  1. **Additive Monotonicity (`scripts/validate_work_item.py`):** ถอด `if not saw_structured:` ออก ให้การตรวจโครงสร้าง (ตาราง canonical + empty table tracking `req_table_has_rows` + bullet `[-*+]` + comma-separated leading URDs) ทำงานแบบ **additive** เหนือ `intent_urds.update(extract_ids(URD_RE, visible_text))` รักษา `FS-001` visible URD monotonicity 100%
  2. **Inline-Code-Span-Aware Visibility (`scripts/qa_report.py`):** เพิ่ม `_is_escaped()` และ `_find_closing_backticks()` ใน `scan_markdown_lines()` ข้าม CommonMark inline code spans (`` `<!--` ``, `` `` `<!--` `` `` แบบ $O(n)$) ก่อนจับ `<!--` เพื่อไม่ให้ inline code เปิดสถานะ `in_comment`
  3. **Regression & Differential Proof (`tests/test_work_item_validator.py`):** เพิ่ม `test_b01r_visible_urd_monotonicity_and_inline_code_comments` ครอบคลุมทั้ง 5 กรณีบน `INT-002` และ `INT-001`, bullet `+`/multi-URD malformed, inline-code positive control, real HTML comment isolation (`URD-999`), และ Section 12 `` `<!--` `` ก่อน `Gap` (replace & append)

### 4.2 Pre-Commit File SHA-256 Fingerprints (Final Candidate · `pending_post_commit_sha_binding`)
- **Baseline:** `84f8e4374bc981fdf7d7e0aafd5d436a6b204d3a` (`v0.8.0`)
- `scripts/qa_report.py`: `7314951a957a038f3b2c2efd6225b7ef412067ed8a3391d40b1ef89b0905e0df`
- `scripts/validate-contracts.py`: `dd779a72949977689679b0220841d5e84d6a4c1288f009a5db8fff33cbb8421d`
- `scripts/validate_work_item.py`: `a409640c0f342b6080d7e5519a325ed70910ee1cb485aa4bbe46a98d80c9829a`
- `tests/test_work_item_validator.py`: `86a4e873e174116ed8f6151aa9a7fe107d7d19e80f169d95b7ac1b3505f597b9`
- `work/INT-001/test-report.md` (unchanged oracle): `f6a9930441f848650ec915cb734416d1d1e6e0de5f33008017eb197cf391fb67`
- `tests/test_phase3_harness.py` (unchanged oracle): `1d70e17befa9f942e9778b855ff6ffdfc2a368d994ae302b5cfaee01959e86b0`
- `work/INT-001/REVIEW.md` (unchanged Round 8): `89e5085e108ad16aa892c75f12b01ddb65d58b7c72d272bb389db389ae286409`

### 4.3 Differential Corpus, Mutation Suite & Trace Export
- **Differential Corpus Monotonicity (Baseline `84f8e437` vs Round 4 Candidate):** `27/27` dual-CLI cases (`INT-001` & `INT-002` + all `B-01-R` & `R4-SEC-M1` cases) — **`0 Reject-to-Accept regressions`**
- **Mutation Suite (Round 4):** `14/14 KILLED` (`M-C1`–`M-C6`, `M-B01`, `M-M01`–`M-M03`, `M-m01`, `M-B01R-1`, `M-B01R-2`, `M-R4-SEC-M1`)
- **CI-Safe PR Split Plan:** ดูฉบับล่าสุดที่คำนวณใหม่แบบ **4 PRs** ใน [plan-017-handoff.md](../handoff/plan-017-handoff.md) และ §5.3 ด้านล่าง (แทนแผน 3 PRs เดิมที่เกิน budget)
- **Trace Export (`PLAN-017` · Superseded by Round 5 Frozen Snapshot below for `m-03`):** Snapshot รอบ Round 4 ถูกแทนที่ด้วย frozen snapshot ล่าสุดใน [plan-017-trace.md](../handoff/plan-017-trace.md) ที่ **`Generated 2026-12-14 10:08 +0700`** (`Sessions: 6`, `Events: 471`, `Tool calls: 144`, `Blocked by guard: 0`, `Failed tool calls: 0`, SHA-256 `6ee9502d527b4679dfac3c20b8188c489d917bf05201f6aa4f98ba58d46376ae`)

### 4.4 Round 4 Independent Review & Security Audit Results
- **Code Reviewer (`code-reviewer-agent` · `dc068811`):** **`approved_for_human_gate`** *(0 Blocker / 0 Major / 5 Minor; ยืนยัน `B-01-R` ทั้ง 5 กรณี, additive monotonicity, `INT-002` compatibility, oracle integrity และแผนแบ่ง 3 PRs — Minor 1–4 แก้แล้ว: ปรับ `_INTENT_BULLET_NEXT_URD_RE` เป็น linear, แก้การอ้าง `policy.json` เป็น `ci_gate_globs`, เพิ่ม digest ใน PR 3, และอัปเดต §4.4)*
- **Security Auditor (`security-audit-agent` · `8fb95fce`):**
  - *Initial Round 4 Check:* พบ Medium `PLAN017-R4-SEC-M1` (mid-line unclosed `<!--` ตั้ง `in_comment = True` ข้ามแถว/bullet ถัดไป), Low `PLAN017-R4-SEC-L1` ($O(N^2)$ `find` rescan เมื่อมี escaped backticks) และ Info `PLAN017-R4-SEC-I1` (adjacent `\s*`)
  - *Round 4 Re-Verification Verdict:* **`approved_for_human_gate`** *(0 Critical / 0 High / 0 Medium findings remain — ยืนยัน `can_open_multiline` เฉพาะ HTML block type 2 ต้นบรรทัด, cached `start_idx`/`tick_idx` แบบ $O(N)$, tightened `_INTENT_BULLET_NEXT_URD_RE`, และ regression tests `inline_code_open_and_close_same_line` + `test_r4_midline_unclosed_comment_cannot_hide_rows_or_bullets` ครบถ้วน)*

### 4.5 Combined Gate 3 Readiness Verdict (Superseded by Round 5)
- **PLAN-017 Verdict (Round 4):** `approved_for_human_gate` (ถูกส่งตรวจ Independent Review เพิ่มเติมและพบ `B-01-R2`, `m-03`, `m-05` ใน Round 5 ด้านล่าง)
- **INT-001 Gate 3 Verdict:** **`blocked_security`** (คงเดิมตาม Round 8 จนกว่าจะจัดการ/ตัดสิน `SEC-B1`, `SEC-M4`, `M-02`, `M-03`, minors และตรวจ Round 9 บน candidate SHA)

---

## Round 5 — Independent Review (`B-01-R2`, `m-03`, `m-05`) Remediation & Re-Verification (`2026-12-14`)

### 5.1 Root Cause, Visibility Contract & Targeted Fixes
- **Trigger (`Request Changes` on `7314951a` / `a409640c`):**
  1. **`B-01-R2` (Blocker · Visible Identifier Boundary & Escaped Markers):** การลบ inline HTML comment (`<!-- ... -->`, `<!-->`, `<!--->`) ด้วย empty string `""` หลอม token ก่อ/หลังเข้าด้วยกัน (อังกฤษ, ไทย, multiple URDs) จนทำลาย `\b` boundary; และไม่มี `_is_escaped(line, start_idx)` แยก `\<!--` vs `\\<!--`
  2. **`m-03` (Minor · Trace Evidence Synchronization):** ตัวเลขใน §4.3 ไม่ตรงกับ `docs/handoff/plan-017-trace.md` หลังมี session เพิ่ม
  3. **`m-05` (Minor · Bullet Parsing Performance):** `_INTENT_BULLET_NEXT_URD_RE.match(raw[cursor:])` slice สตริงส่วนหางซ้ำทุกรอบ
- **Fixes Applied (Preserving A2 & Gate 2 Rev 3 Scope):**
  1. **`scripts/qa_report.py` (`scan_markdown_lines`):** เพิ่ม `if _is_escaped(line, start_idx):` ให้ odd backslash (`\<!--`, `\\\<!--`) คงเป็น visible text ตาม Visibility Contract และ even backslash (`\\<!--`) คงเป็น genuine comment opener (`SEC-M2`); แทน genuine inline HTML comments (`<!-- ... -->`, `<!-->`, `<!--->`) ด้วย **ช่องว่างเดียว (`" "`)** เพื่อรักษา `\b` boundary และป้องกันการหลอม TC ID (`TC-HC-<!-- split -->990`), โดยคง `is_comment_only = True` เมื่อบรรทัดเหลือเพียง whitespace
  2. **`scripts/validate_work_item.py` (`_INTENT_BULLET_NEXT_URD_RE`):** ถอด `^` ออกและใช้ `.match(raw, cursor)` พร้อม `cursor = next_match.end()` เพื่อสแกนแบบเชิงเส้น $O(N)$
  3. **Visibility Contract & Property-Based Diff (`work/INT-001/spec.md` A2.1 & `tests/test_work_item_validator.py`):** บันทึก Visibility Contract 3 ข้อ และเพิ่ม `test_b01r2_visibility_boundary_escaped_markers_and_property_diff` ครอบคลุม adjacent English/Thai/multi-URD, HTML5 `<!-->`/`<!--->`, odd vs even backslash, Section 5 anti-forgery (`TC-HC-<!-- split -->990`), deterministic `Random(20261214)` 150-case property-based diff, และ 1,000-URD bullet correctness

### 5.2 Final Candidate Pre-Commit SHA-256 Fingerprints (`pending_post_commit_sha_binding`)
- **Baseline:** `84f8e4374bc981fdf7d7e0aafd5d436a6b204d3a` (`v0.8.0`)
- `scripts/qa_report.py`: `390cf90443b0435cfae49f2a6b6e135047536822c840e1fd1304ec5d522869b9`
- `scripts/validate-contracts.py`: `dd779a72949977689679b0220841d5e84d6a4c1288f009a5db8fff33cbb8421d`
- `scripts/validate_work_item.py`: `02f043d169bfcbcb0c9fa456aa520390cd89694a14e0fa2223f099eb0ab0d6e9`
- `tests/test_work_item_validator.py`: `e7b973661df3561740c3934fa5208bfcba16568ecd10eff0ebd23fab824c4480`
- `docs/handoff/plan-017-trace.md` (frozen snapshot): `6ee9502d527b4679dfac3c20b8188c489d917bf05201f6aa4f98ba58d46376ae`
- `work/INT-001/test-report.md` (unchanged oracle): `f6a9930441f848650ec915cb734416d1d1e6e0de5f33008017eb197cf391fb67`
- `tests/test_phase3_harness.py` (unchanged oracle): `1d70e17befa9f942e9778b855ff6ffdfc2a368d994ae302b5cfaee01959e86b0`
- `work/INT-001/REVIEW.md` (unchanged Round 8): `89e5085e108ad16aa892c75f12b01ddb65d58b7c72d272bb389db389ae286409`

### 5.3 Verification Evidence, `m-05` Benchmark, Frozen Trace (`m-03`) & 4-PR Split
- **Unit & Integration Suites:** `test_work_item_validator.py` (`39/39`), `test_phase3_harness.py` (`8/8`), `test_import_isolation.py` (`6/6`), Full `unittest discover -s tests -v` (`Ran 408 tests` OK, `skipped=4`: 3 Windows-only cmd.exe launcher tests + 1 optional `fastapi` HTTP test), `evals/run_evals.py --mode contract` (`10/10`), `INT-001` & `INT-002` PASSED ทั้งสอง CLI
- **Differential Monotonicity & Mutation:** `32/32` visible dual-CLI differential cases (`0 Reject-to-Accept regressions` vs `84f8e437`) + `1` `SEC-M2` even-escape positive control (`base=(0,1)`, `cand=(0,0)`); `16/16` mutants KILLED (เพิ่ม `M-B01R2-1`, `M-B01R2-2`)
- **`m-05` Scaling Benchmark (`check_intent_to_spec` single bullet, median of 7 runs):**
  - $K=250$: `0.110 ms` (min `0.108 ms`)
  - $K=1000$: `0.411 ms` (min `0.397 ms`, `x3.73` vs $4\times K$)
  - $K=4000$: `1.499 ms` (min `1.465 ms`, `x3.65` vs $4\times K$)
- **Frozen Trace Snapshot (`m-03` · [plan-017-trace.md](../handoff/plan-017-trace.md)):**
  - `Generated 2026-12-14 10:08 +0700` · `Sessions: 6` · `Events: 471` · `Tool calls: 144` (Bash `85`, Edit `56`, Write `3`) · `Blocked by guard: 0` · `Failed tool calls: 0` · `Window: 2026-12-14T08:29:40.821+07:00 → 2026-12-14T10:08:59.226+07:00`
- **CI-Safe 4-PR Split Plan (`<= 900` changed lines/PR):** บันทึกตารางแบ่ง PR 4 ก้อนใน [plan-017-handoff.md](../handoff/plan-017-handoff.md) (PR 1 Core `scripts/` + Framework Digest = `837` บรรทัด, PR 2 `tests` part 1 = `596` บรรทัด, PR 3 `tests` part 2 = `582` บรรทัด, PR 4 Docs/Specs/Handoff/Trace + `m-02` merged SHA binding ~`770–800` บรรทัด)

### 5.4 Round 5 Independent Review & Security Audit Results
- **Code Reviewer (`code-reviewer-agent` · `a9ba3a74`):** **`approved_for_human_gate`** *(0 Blocker / 0 Major / 3 Minor — ยืนยัน `_is_escaped` odd/even `\<!--` vs `\\<!--`, `" "` inline comment replacement, `.match(raw, cursor)` linear scaling, oracle preservation, `INT-002` compatibility, 150-case `Random(20261214)` diff, และ `m-03` trace sync; Minor 1–3 เรื่องความสอดคล้องของเลขประมาณการ PR 1, label ของ Round 8 vs Round 5 `m-03`/`m-05` และการอัปเดต §5.4–§5.5 ปิดแล้วในเอกสารรอบนี้)*
- **Security Auditor (`security-audit-agent` · `d21b6628`):** **`approved_for_human_gate`** *(0 Critical / 0 High / 0 Medium / 0 Low; 2 Info — ยืนยันการป้องกัน split TC ID / pipe-table / header / separator / status spoofing, ReDoS freedom ใน `scan_markdown_lines` และ `_INTENT_BULLET_NEXT_URD_RE`, zero canary/C5 leaks, และ PR governance; Info `R5-SEC-I1` ปิดแล้วโดยระบุ `2026-12-14-plan-017-int-001-a1-alignment-digest.md` (~8 บรรทัดสำหรับ `m-02` SHA binding) ในรายการไฟล์ PR 4; `R5-SEC-I2` คงขอบเขต Gate 2 Rev 3 / A1.4 และ `blocked_security` ของ `INT-001`)*

### 5.5 Combined Gate 3 Readiness Verdict (Superseded by Round 6)
- **PLAN-017 Verdict:** **`approved_for_human_gate`** *(0 Blocker / 0 Major / 0 Critical / 0 High / 0 Medium open; พร้อมเข้า Human Gate 3 เพื่ออนุมัติแผนแบ่ง 4 PRs, commit และทำ post-commit `m-02` SHA binding + CI 6/6)*
- **INT-001 Gate 3 Verdict:** **`blocked_security`** (คงเดิมตาม Round 8 จนกว่าจะจัดการ/ตัดสิน `SEC-B1`, `SEC-M4`, `M-02`, `M-03`, minors และตรวจ Round 9 บน candidate SHA)

---

## Round 6 — Independent Review `Request Changes` (`2026-12-14`)

**Verdict ของผู้ตรวจอิสระ: `Request Changes` · Gate 3: `HOLD`** พบ `B-01-R3` (Blocker) และ `M-04` (Major ของแผนแบ่ง PR) ส่วน `B-01`, `B-01-R`, `B-01-R2`, `m-03`, `m-05` ปิดแล้ว

### 6.1 การแก้โดยผู้พัฒนา (ยังไม่ผ่านการตรวจอิสระ)
- เริ่มโดย agent หนึ่ง (RCA, visibility contract, เทสต์ร่าง) และทำต่อโดย Claude Code (แก้เทสต์ร่าง, โค้ด, เอกสาร)
- `B-01-R3`: `visible_id_text()` รอบสองแบบ additive รายละเอียดใน [SPEC-001 A2.1](../../work/INT-001/spec.md)
- `M-04`: แก้ตารางแบ่ง PR และจำลอง snapshot สะสมใน [plan-017-handoff.md](../handoff/plan-017-handoff.md)
- **แก้เทสต์ร่างรอบ 6 (ยังไม่เคย commit) ให้ผู้ตรวจยืนยัน:** (ก) `hard_linebreak` ย้าย `<!--` ไปกลางบรรทัด เพราะต้นบรรทัดเป็น HTML block ที่ขัดย่อหน้า (ข) `<!--` กลางบรรทัดที่ปิดบรรทัดถัดไป คง visible ตามพฤติกรรมเดิม ไม่ซ่อน (ค) fixture ความเร็วเดิมมีบรรทัดขึ้นต้นด้วย backtick สามตัวจึงเปิด fence เอง และเปลี่ยนเกณฑ์ 0.5 s เป็นอัตราส่วน
- เพิ่ม negative: mirror pairing, `SEC-M2` ในตารางนิยาม, FS ใน span ข้ามบรรทัดของ `spec.md`
- แก้ความซับซ้อนเกินเชิงเส้นที่มีอยู่ก่อนใน line-local scan (backtick หลายความยาวก่อน comment: 640k ตัวอักษร `5686 ms` เหลือ `9 ms`; comment จำนวนมากไม่มี backtick: 160k `26 ms` เหลือ `4 ms`) ผล scan เท่าเดิมใน fuzz 30,000 เอกสาร

### 6.2 หลักฐานของผู้พัฒนา (`pending_post_commit_sha_binding` · baseline `84f8e437` · macOS, Python 3.14)
- Reproduce ก่อนแก้: baseline exit `1`, candidate exit `0` ทั้ง single และ double backtick; PR 2 ตามตารางเดิม `NameError`
- `test_work_item_validator.py` `40/40`; full suite `409` tests OK (`skipped=4`); pilots `INT-001`/`INT-002`, `validate-contracts.py`, contract evals `10/10`, `sync-adapters.py --check` ผ่าน
- พบเพิ่มก่อนส่งตรวจ (self-review ด้วยผู้ให้คำปรึกษา ไม่ใช่การตรวจอิสระ): ขอบเขตย่อหน้าตัดเกิน 7 รูปแบบยังหลบได้ เพิ่ม probe ให้ fail ก่อนแล้วแก้; span fuzz 30,000 (บรรทัดที่ CommonMark ไม่ตัดย่อหน้า) missed `0`
- Differential fuzz 30,000 **เทียบกับ candidate ก่อนแก้รอบ 6** (ไม่ใช่ baseline จึงจับ regression แบบ `B-01-R3` ไม่ได้): Reject-to-Accept `0`, ปฏิเสธเพิ่ม `10`; หลักฐานเทียบ baseline คือ probes ใน `probe.py`; ไม่มี CommonMark library ในเครื่องให้ใช้เป็น oracle
- mutants รอบ 6 `3/3` KILLED
- Snapshot สะสม PR 1–4 (ดูตารางใน handoff บรรทัด): ผ่านทุกก้อน และตรงกับ worktree ตาม SHA-256 (รันบนเครื่อง ไม่ใช่ CI)
- **ยังไม่ได้ทำ:** mutants `16/16` และ differential corpus `32/32` ของรอบ 5 ไม่ได้รันซ้ำ (สคริปต์ไม่อยู่ใน repo); CI 6/6 ยังไม่รัน; trace snapshot แช่แข็ง `10:08 +0700` ไม่ครอบคลุมรอบ 6

- สคริปต์, log และ backup ก่อนรับช่วง: `.sdlc/security/plan-017/round6/` ใน worktree นี้ (gitignored)

### 6.3 Pre-Commit SHA-256 (รอบ 6)
- `scripts/qa_report.py`: `7e5ab9b17a982a6576a1625f21d4a19de4f386c890ae52c0f5c09542480a91ab`
- `scripts/validate_work_item.py`: `7fc3a9a09e5259feb91dede616903e4b9fa98c033907f2b3e05f13c36be7252f`
- `tests/test_work_item_validator.py`: `02a86bb625e4ab786a9bf4925c15f6b766d9fecbd191d7530e62bbb378a90a65`
- `scripts/validate-contracts.py`: `dd779a72949977689679b0220841d5e84d6a4c1288f009a5db8fff33cbb8421d` (ไม่เปลี่ยน)
- Oracle และ trace ใน 5.2 ไม่เปลี่ยน

### 6.4 สถานะ
- **PLAN-017:** รอตรวจอิสระซ้ำ ไม่มีการอนุมัติ Gate 3 · **INT-001:** `blocked_security` · **`m-02`:** pending

---

## Round 7 — Independent Code Review & Security Audit (`2026-12-14`) · `changes_requested` · Gate 3 `HOLD`

ตรวจ candidate ของรอบ 6 (ยังไม่ commit) โดย `code-reviewer-agent` และ `security-audit-agent` แบบอ่านอย่างเดียว ผู้พัฒนารัน reproduction ซ้ำบน `84f8e437` เทียบ candidate และยืนยันรายการด้านล่าง (เลข exit คือ work-item CLI / report CLI)

| รหัส | ระดับ | สิ่งที่หลุด | baseline → candidate |
| :--- | :--- | :--- | :--- |
| `B-07-1` / `H2` | Blocker / High | fence หรือ comment ใน list, `<div>` ซ่อน URD/FS ที่ยังไม่ map และแถว `Gap` | URD/FS `1/0 → 0/0`; Gap `1/1 → 0/0` |
| `B-07-2` | Blocker | backtick ใน autolink หรือ HTML attribute จับคู่ผิด | `1/0 → 0/0` |
| `B-07-3` | Blocker | รอบสองรวมบรรทัดข้ามจุดจบ block (setext ใน list/quote, `<pre>`) | `1/0 → 0/0` |
| `H1` | High | `splitlines()` นับ `U+2028`, form feed, `U+0085` เป็นขึ้นบรรทัด ซ่อน `Gap`/URD/FS | `1/1 → 0/0` |
| `H3` | High | escaped pipe, แถวไม่มี pipe นำหน้า, ตารางใน blockquote | report `1 → 0` |
| `M-07-1` / `M1` | Major | Section 12 จบที่ `## ` ใดก็ได้ ตาราง `Gap` ใต้หัวข้ออื่นผ่าน | `1/1 → 0/0` |
| `M-07-2` / `M2` | Major | นิยาม TC ที่ซ่อนใน container ยังถูกนับ (ไม่ใช่ regression) | `1/0 → 1/0` |
| `M3` | Medium | เวลาแบบกำลังสองใน `_interrupting_list_item` และ regex ของ spec header | 85 KB `2.5 s` |

**ข้อสังเกตเพิ่มจากผู้ตรวจ**
- ข้ออ้าง "เพิ่มข้อกำหนดได้อย่างเดียว" และ "Reject-to-Accept 0" ของรอบ 6 ไม่จริงเมื่อเทียบ baseline
- เทสต์อัตราส่วนความเร็วจับ slowdown ที่ฉีดเข้าไปทั้ง 4 แบบไม่ได้
- หลักฐาน RCA-before-implementation ยืนยันจากภายนอกไม่ได้; A2.1 ข้อ 4 เพิ่มหลัง Gate 2 approval จึงต้องยืนยันใหม่
- `M-04` ปิดแล้ว; การแก้เทสต์ร่าง 4 จุดรับได้; oracle ที่ commit แล้วไม่ถูกลดทอน; suite 409 OK (`skipped=4`)

**ทิศทางที่ผู้ตรวจเสนอ:** fail closed แบบสองทิศ คือการหาข้อกำหนดและแถว `Gap` เมื่อกำกวมให้ถือว่ามองเห็น ส่วนนิยาม test case เมื่อกำกวมให้ถือว่าซ่อน ต้องมี Human ตัดสินเพราะเปลี่ยน Visibility Contract ของ A2

## Addendum 1 · ผลตรวจหลัง Round 7 · 2026-12-14 14:42:00 +07

[Human approval](../handoff/plan-017-handoff.md) · [เกณฑ์ W1–W4](plan-017-gate-2-visibility-addendum.md) · [RCA](../handoff/2026-12-14-plan-017-postmortem.md) · [SHA-256 ชุดที่ตรวจ](../../work/INT-001/spec.md) ใน A2.5

**คำตัดสินของผู้ตรวจอิสระเฉพาะโค้ดและ security ของ Addendum 1** ทั้งสองฝ่ายให้ `approved_for_human_gate` บน qa_report.py SHA-256 ขึ้นต้น 310196be และ test_visibility_contract.py 89a70644 ไม่มีการอนุมัติ Gate 3 แทน Human ผลตรวจนี้จำกัดเฉพาะ PLAN-017 และ INT-001 ยัง blocked_security

### ผลตรวจและการแก้ซ้ำ

- รอบแรกผู้ตรวจโค้ดพบ V1/V7 กรณี article, V5/V6 ความกว้างแถวและ Gap ผิดตำแหน่ง รวมถึงการปฏิเสธตัวอย่างถูกต้อง ผู้ตรวจ security พบ V7 ใน template กับ div ซ้อน ทดสอบก่อนแก้แล้วเปลี่ยนการตรวจ block และความกว้างแถว
- รอบถัดมาพบ V7 กรณี tag เปิดข้ามบรรทัด ครอบ Section 5–6 ของ INT-001 ด้วย ID เดิม ทั้งสองตัวอย่างให้ 0/0 ก่อนแก้ และ 1/1 หลังแก้จาก undefined TC ตามคาด
- ผู้ตรวจโค้ดรันชุด Addendum 3/3 บน candidate สุดท้าย ผู้ตรวจ security ตรวจ tag ซ้อนและข้ามบรรทัด 8 กรณี และ positive controls 4 กรณี พร้อมตรวจ C5 ทั้งสอง CLI ไม่พบ marker ใน stdout/stderr จากคอลัมน์ 3–5 ทั้งสองฝ่ายตรวจแบบอ่านอย่างเดียว ขอบเขตไม่รวม CI จริง
- หลักฐานผู้พัฒนาแยกจากผลผู้ตรวจ เก็บ RCA ก่อนแก้ SHA-256 `8fb627371dafd5c8c6e579eaf0f52e5e55a59ca347ab82f57e1325b45355a69a` และ red-final.log 14:34:15 +07 พบ 46 subtest failures ในชุดก่อนเพิ่มกรณีจากผู้ตรวจ เก็บ log และ snapshot ชั่วคราวที่ .sdlc/security/plan-017/addendum-1 เฉพาะเครื่อง

### Differential และ mutation

ใช้ [test_visibility_contract.py](../../tests/test_visibility_contract.py) ฟังก์ชัน cases และ execute กับ input เดียวกัน ลำดับ Work / Report ชุด 67 fixtures ตรงเกณฑ์ 45/67 บน release, 16/67 บน Round 6 และ 67/67 บน candidate ผล 1 → 0 จาก release เกิดเฉพาะ Work ในตัวอย่างที่ยืนยันว่าซ่อนจริงตาม W1 สี่กรณี ได้แก่ fenced plain ID, inline comment, fenced pre และ comment ครอบ pre ส่วน Round 6 ไม่มี 1 → 0 การปฏิเสธเพิ่มตรงกับ W2 ทุกกรณีในชุดนี้

- V1–V7 ทดสอบเปลี่ยน logic ทีละจุด 7/7 ถูกจับ รวม V1 ที่ต้องตรวจบรรทัด opener ให้ตรงเพื่อไม่ให้ error อื่นบังผล
- V8 ไม่พบต้นฉบับ 85 KB และ slowdown 4 แบบของ Round 7 ผู้ตรวจอิสระยืนยันให้ใช้ชุดทดแทน ทดสอบคืนการอ่าน parent ซ้ำใน list และ setext, ค้น suffix ซ้ำและ casefold ซ้ำ ตรวจจับได้ 4/4 ข้อมูลนี้ไม่ใช่การรัน mutation เดิม 16 ตัว
- จำนวนงานที่ instrument ใน test_work_growth นับความยาว input ต่อการเรียกสแกน ไม่ใช่จำนวน instruction ของ Python ทุกคู่เพิ่มไม่เกิน 3 เท่าเมื่อขนาดเพิ่ม 2 เท่า

| รูปแบบ | 128 | 256 | 512 | 1024 | median 7 รอบที่ 1024 (ns) |
|---|---:|---:|---:|---:|---:|
| ordered continuation | 642 | 1282 | 2562 | 5122 | 599125 |
| setext | 514 | 1026 | 2050 | 4098 | 490625 |
| missing close | 256 | 512 | 1024 | 2048 | 667 |
| suffix | 556 | 1068 | 2092 | 4140 | 584 |

### Council Pressure-Test

ข้อทักท้วงหลักคือชุดทดสอบที่ผ่านไม่พิสูจน์ว่าอ่าน Markdown ได้ทุกแบบ จึงจำกัดผลตาม W1 และเก็บตัวอย่างแยกจากการทดสอบ positive ของ pilot ไม่ยอมรับผลจากการล้มคนละเหตุผล ผล local บน macOS Python 3.14.10 รัน 412 tests OK (skipped=4 ได้แก่ Windows 3 และ FastAPI optional 1) ตรวจ CI 6/6 เมื่อเปิด PR

### Verification หลัง Human ผูก Codex กับ PLAN-017

[Trace export](../handoff/plan-017-trace.md) จาก workspace หลักวันที่ 2026-12-14 เวลา 14:53 +07 ตัดรายการคำสั่งออก ตรวจตัวกรอง work item และ session ตรงกัน 1 session, 12 events, 6 tool calls, 0 blocked, 0 failed, 0 warnings ช่วง 14:52:01–14:53:05 +07 ใช้ยืนยันการตรวจซ้ำเท่านั้น ไม่รวมการพัฒนาก่อน binding หรือ 588 events จาก store ใน worktree ที่จบเวลา 10:31:36 +07

- รันจาก worktree บน baseline 84f8e437 สคริปต์และชุดทดสอบตรง SHA-256 ใน A2.5 ชุดเต็ม 412 tests ใน 54.187 วินาที OK (skipped=4) ชุด Visibility Contract 3/3 และ contract evals 10/10
- INT-001 และ INT-002 ผ่านสอง CLI รวมถึง review และ digest checks ผ่าน doctor --strict, adapters, context budget, contract defaults, plan quality และ PR governance ในเครื่อง
- ณ เวลาตรวจซ้ำ PLAN-017 Addendum 1 รอคำตัดสิน Human ยังไม่มี commit หรือ CI บน PR ส่วน INT-001 คง blocked_security

### Human Gate 3 · PLAN-017 Addendum 1

- บันทึกเมื่อ 2026-12-14 15:09:37 +07 (Asia/Bangkok) จากคำอนุมัติของ Human เจ้าของงานในแชต บน baseline `84f8e437` และ candidate ตาม SHA-256 ใน [A2.5](../../work/INT-001/spec.md)
- “อนุมัติ Gate 3 สำหรับ PLAN-017 Addendum 1 และอนุญาตให้เตรียม Commit ตามแผนแบ่ง 5 PR พร้อมตรวจ Protected Files และ Secret Scan”
- ขอบเขตถึงการเตรียมชุด commit เท่านั้น การ commit, push และเปิด PR รอคำสั่งแยก เก็บ m-02 ไว้จนได้ SHA จริงและผล CI ส่วน INT-001 ยังคง `blocked_security`

## การผูก SHA หลังส่งมอบ (`m-02`)

Commit ที่รวม PR 1–4 คือ `993348836f3d23b0a66f27b0956b7499f0dc8367` SHA-256 ใน [A2.5](../../work/INT-001/spec.md) ของ scripts, ชุดทดสอบ และ oracle ตรงกัน CI บน PR head ของ #45, #47, #48, #49 ผ่าน ผู้พัฒนารันชุดตรวจซ้ำบน clean checkout (412 tests OK, `skipped=4`) รายละเอียดใน [handoff](../handoff/plan-017-handoff.md) ไม่ใช่การตรวจอิสระรอบใหม่ · `INT-001` ยังคง `blocked_security`
