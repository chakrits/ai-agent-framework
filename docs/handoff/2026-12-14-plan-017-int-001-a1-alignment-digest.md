# Change Digest (Human-Friendly Walkthrough — ELI10)

- **Work Item / Branch:** `PLAN-017` · `INT-001` (`docs/PLAN-017-int-001-a1-alignment`)
- **Date (`Asia/Bangkok`):** 2026-12-14 14:38:00 +07
- **Target Audience:** Human Maintainer / Reviewer / Product Owner

---

## 1. สรุปสั้นๆ แบบเด็ก 10 ขวบเข้าใจได้ (What & Why)
- **Addendum 1 หลัง Round 7** ตัวตรวจต้องไม่ข้ามข้อกำหนดหรือ Gap ในแถวกำกวม และห้ามให้เครดิตนิยามที่ซ่อนใน HTML ตรวจขอบเขตบรรทัดและตารางร่วมกัน เก็บ marker ของ list ไว้ใช้ซ้ำและเลิกค้นวงเล็บซ้ำจากทุกตำแหน่ง
- **ปัญหาก่อนหน้าคืออะไร:** ตัวตรวจรายงานทดสอบของ CI (`validate-contracts.py`) กับตัวตรวจงานทั้งชุด (`validate_work_item.py`) ใช้กติกาอ่านตารางคนละส่วนกัน ทำให้พลาดช่องว่างสำคัญ (`SEC-M1`–`SEC-M3`, `SEC-M5`, `C5`–`C6`), ในรอบ ALT2 พบจุดอ่อนเพิ่ม 6 จุด (`B-01`, `M-01`–`M-03`, `m-01`, `m-02`), และในรอบ Independent Review Round 2 (`B-01-R`) พบ Reject-to-Accept regression ซ้ำใน `check_intent_to_spec()` เมื่อ `INT-002` มี bullet แล้วมี `+` bullet, plain-text URD, multiple URDs ในหนึ่ง bullet, visible URD หลัง inline-code `` `<!--` ``, หรือ secondary URD reference ใน bullet
- **รอบนี้เพิ่ม/แก้ความสามารถอะไรเข้าไป:** ทำให้การตรวจโครงสร้างใน `check_intent_to_spec()` เป็นแบบ **additive** เหนือการดึง visible `URD_RE` ทั้งไฟล์, ข้าม CommonMark inline code spans และ odd-backslash `\<!--`, แทนที่ genuine inline HTML comment ด้วย **ช่องว่างเดียว (`" "`)** เพื่อรักษา `\b` boundary บนข้อความอังกฤษ/ไทย/multiple URDs (`B-01-R2`), ปรับ bullet parsing เป็น `.match(raw, cursor)` แบบเชิงเส้น (`m-05`), แช่แข็ง trace snapshot (`m-03`), พร้อม **Addendum A2 + Visibility Contract**, pre-commit SHA-256 (`pending_post_commit_sha_binding`)

- **รอบ 6 (`Request Changes`: `B-01-R3`, `M-04`) · ผลเดิมก่อน Round 7, Gate 3 HOLD:** เดิม inline code ที่ข้ามบรรทัดทำให้ตัวตรวจคิดว่า `<!--` ข้างในเป็น comment และมองไม่เห็นรหัสข้อกำหนด ตอนนี้เพิ่มรอบอ่านที่สองซึ่งเพิ่มรหัสที่ต้องตรวจได้อย่างเดียว และแก้แผนแบ่ง PR ที่ตก `import os`

## 2. รายการไฟล์ที่แก้/สร้าง และเหตุผล (Files Changed)
| ไฟล์ | ทำอะไรกับไฟล์นี้ | เปลี่ยนเพื่อใช้กับงานอะไร |
| :--- | :--- | :--- |
| `scripts/qa_report.py` | เพิ่ม `scan_markdown_lines()` (inline-code-span-aware, `_is_escaped`, แทน inline comment ด้วย `" "`), `is_separator_like()`, `TEST_CASE_ID_FULL_RE` และ table state machine | ใช้การคัดกรองคอมเมนต์/fence/inline-code/escaped-marker (`B-01`, `B-01-R`, `B-01-R2`), table state + Header/Separator (`M-01`/`M-02`), strict col-4 (`M-03`), status normalization (`C1`) และ safe diagnostics (`C5`/`C6`) ร่วมกันทั้งสอง CLI |
| `scripts/validate-contracts.py` | ใช้ `visible_lines()`, `defined_test_case_ids()` และ `parse_traceability_matrix(..., allow_partial=True)` | อุดช่องโหว่ `SEC-M1`, `SEC-M2`, `M-01`–`M-03`, `B-01-R`, `B-01-R2`, `C5`, `C6` ใน CI report gate โดยคงการยอมรับ `Partial` |
| `scripts/validate_work_item.py` | ถอด `if not saw_structured:` ออกให้ structured checks เป็น additive เหนือ visible `URD_RE`, รองรับ bullet `[-*+]` + multi-URD (`.match(raw, cursor)`), คง active table ข้าม comment, บังคับ Header+Separator และเพิ่ม `parse_spec_urd_fs_mapping()` | อุดช่องโหว่ `SEC-M1`–`SEC-M3`, `B-01`, `B-01-R`, `M-01`–`M-03`, `m-01`, `m-05`, `C5`, `C6` และรักษา `FS-001` monotonicity + `INT-002` |
| `tests/test_work_item_validator.py` | เพิ่ม `TestA2ValidatorAlignment` (40 tests รวมทั้งไฟล์; ไม่แก้ 25 tests เดิม; รวม 150-case `Random(20261214)` property diff) | ตรวจผลบวก/ลบทั้งสอง CLI, adversarial bypasses, ALT2, `B-01-R`, `R4-SEC-M1`, `B-01-R2`, `m-05`, `INT-002`, replace/append และ diagnostic privacy |
| `work/INT-001/spec.md`, `plan.md`, `tasks.json`, `change-digest.md` | เพิ่ม Addendum A2, Visibility Contract, Pre-commit SHA-256 (`m-02`), evidence/target files และปรับ digest แก้ `m-13` | ปิด `M-04` / `SEC-M5` / `m-02` โดยไม่แตะต้อง QA oracle `test-report.md` และคง `REVIEW.md` รอบ 8 ไว้ |
| `docs/handoff/*` และ `docs/plans/plan-017-review.md` | บันทึก Change Digest, RCA/Postmortem, Frozen Trace Snapshot (`plan-017-trace.md`), แผนแบ่ง 5 PRs (`< 1,000` บรรทัด/PR) และผลตรวจอิสระ | ส่งให้ Human ตรวจข้อจำกัดของ trace และผล local ก่อน Gate 3 |

## 3. แนวคิดและขั้นตอนการทำงานเบื้องหลัง (How It Works)
1. **Visibility Contract (`scan_markdown_lines`, `B-01`, `B-01-R`, `B-01-R2`):** ข้าม CommonMark inline code spans (`` `<!--` ``, `` `` `<!--` `` `` แบบ $O(n)$) และ odd-backslash `\<!--` ก่อนจับ `<!--` ส่วน even-backslash `\\<!--` นับเป็น literal `\` + genuine comment (`SEC-M2`); แทน genuine inline HTML comments (`<!-- ... -->`, `<!-->`, `<!--->`) ด้วย `" "` เพื่อรักษา `\b` token boundary และแยก `is_comment_only` ออกจากบรรทัดว่าง
2. **Additive Monotonicity & Linear Bullet Parsing (`check_intent_to_spec`, `B-01-R`, `m-05`):** ตรวจตาราง canonical (รวมตารางว่าง) และ bullet `[-*+]` ด้วย `_INTENT_BULLET_NEXT_URD_RE.match(raw, cursor)` ($O(N)$ ไม่คัดลอกสตริงส่วนหาง) พร้อม union `extract_ids(URD_RE, visible_text)` เสมอ (`baseline_visible_URDs ⊆ candidate_extracted_URDs`)
3. **Table State Machine + Canonical Header/Separator + Strict Col 4 (`M-01`–`M-03`, `m-01`):** ทุกตารางต้องเริ่มด้วย header ในตำแหน่งคอลัมน์ canonical และ separator จำนวนคอลัมน์เท่ากัน; Section 12 col 4 และตารางนิยามใช้ `parse_id_cell(..., TEST_CASE_ID_FULL_RE)`; และ `parse_spec_urd_fs_mapping()` ปฏิเสธแถวเสียด้วย `spec.md:<line>` (0 raw row / canary leaks)
4. **การส่งมอบ** แยก 5 PR ตาม handoff ฉบับ Addendum 1 คง pilot INT-002 และรอ m-02 หลัง commit ส่วน INT-001 ยังคง blocked_security

## 4. ลองใช้งาน / ทดสอบเองได้อย่างไร (Try It Yourself)
```bash
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -p 'test_work_item_validator.py' -v
python3 -B scripts/validate_work_item.py work/INT-001 --require-review --require-digest
python3 -B scripts/validate_work_item.py work/INT-002 --require-review --require-digest
python3 -B scripts/validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md
python3 -B scripts/validate-contracts.py --check-defaults
```

## 5. หลักฐานอ้างอิงที่ตรวจผ่านแล้ว (Verified Evidence)
- **Addendum 1 บน working tree** ใช้ `python3 -B -m unittest discover -s tests -p test_visibility_contract.py` ผ่าน 3/3 รวม 67 fixtures สอง CLI และเกณฑ์ V8 ทดแทน 4 แบบ ดูผลแยกจากประวัติรอบก่อนใน PLAN-017 Review และตรวจซ้ำบนแต่ละ PR ก่อน merge
- **Specs / Review / Trace:** [plan-017-int-001-a1-alignment.md](../plans/plan-017-int-001-a1-alignment.md), [SPEC-001 Addendum A2](../../work/INT-001/spec.md#addendum-a2--validator-alignment--testable-subset-plan-017), [plan-017-review.md](../plans/plan-017-review.md) และ Frozen Trace Snapshot [plan-017-trace.md](plan-017-trace.md) (`Generated 2026-12-14 10:08 +0700`, `Sessions: 6`, `Events: 471`, `Tool calls: 144`, `Blocked by guard: 0`, `Failed tool calls: 0`; `INT-001` ยังคง `blocked_security` ใน [work/INT-001/REVIEW.md](../../work/INT-001/REVIEW.md))
- **SHA binding (`m-02`):** หลัง merge PR 1–4 ผูกกับ `993348836f3d23b0a66f27b0956b7499f0dc8367`: 412 tests OK (`skipped=4`) และ CI บน PR head ของ #45, #47, #48, #49; สถานะ `pending_post_commit_sha_binding` ในบรรทัดอื่นเป็นของรอบก่อน
- **Checks Executed (`pending_post_commit_sha_binding` on `84f8e437`, หลังแก้รอบ 6):** `test_work_item_validator.py` 40/40, full suite 409 tests OK (`skipped=4`), pilots `INT-001`/`INT-002` และ `validate-contracts.py` ผ่าน, contract evals 10/10, differential fuzz 30,000 Reject-to-Accept 0, mutants รอบ 6 3/3 KILLED; mutants 16/16 และ corpus 32/32 เป็นผลรอบ 5 ที่ยังไม่ได้รันซ้ำ; CI 6/6 ยังไม่รัน
- **Condition-to-Evidence Mapping (Gate 2 / Framework PRs):**

| Condition / Decision | Required Evidence | Observed Result / Ref |
| :--- | :--- | :--- |
| `C1 · SEC-M1` | ทั้งสอง CLI ใช้ row parser และ status normalization เดียวกัน; คงผลต่างของ `Partial` | `test_c1_sec_m1_status_normalization_across_both_clis` OK; Mutant `M-C1` KILLED |
| `C2 · SEC-M2` | เฉพาะนิยามที่มองเห็นใน Sections 5–9, 11, 13 เท่านั้นที่ผ่าน (`Covered` และ `Partial`) | `test_c2_sec_m2_hidden_definitions_are_rejected_for_covered_and_partial` OK; Mutant `M-C2` KILLED |
| `C3 · SEC-M3` | Work-item CLI ปฏิเสธเซลล์/bullet URD ผิดรูปข้างรหัสดี; Report CLI คงเดิม; `INT-002` ผ่าน | `test_c3_sec_m3_intent_declarations_and_int_002_bullets` + `work/INT-002` OK; Mutant `M-C3` KILLED |
| `C4 · SEC-M5` | SPEC-001 Addendum A2 ผูกทุกกฎกับผลบวก/ลบและ Git commit lineage จริง (`851a3f7`, `5ae1169`, `16db38c`, `7ad1d8a`, `dae31ae`) | [spec.md Addendum A2](../../work/INT-001/spec.md#addendum-a2--validator-alignment--testable-subset-plan-017); Mutant `M-C4` KILLED |
| `C5 · Diagnostic Privacy` | ไม่มีเนื้อหาแถวดิบหรือคอลัมน์ที่ 3 / token ผิดรูปใน stdout/stderr/digest/CI | `test_c5_c6_*` & `test_m03_*` & `test_m01_minor_*` OK (0 leaks); Mutant `M-C5` KILLED |
| `C6 · Mixed Validity` | แถวสั้น, ขาด `FS`, ขาด `URD` ถูกปฏิเสธตรงเลขบรรทัดทั้งแบบ replace และ append โดยไม่พึ่ง error ปลายทาง | `test_c5_c6_diagnostic_privacy_and_mixed_validity_matrix` OK (7/7 cases); Mutant `M-C6` KILLED |
| `ALT2`, `B-01-R`, `R4-SEC-M1` & `B-01-R2`/`m-03`/`m-05` | Additive visible URD coverage (`+` bullet, prose, multi-URD, inline-code `` `<!--` ``, secondary ref), token boundary `" "` + escaped `\<!--`/`\\<!--`, linear `.match(raw, cursor)`, frozen trace snapshot, 150-case `Random(20261214)` diff & 4-PR split plan | `test_b01_*`, `test_b01r_*`, `test_r4_*`, `test_b01r2_*` (ผลรอบ 5), `16/16` Mutants KILLED, Differential `32/32` visible 0 regressions + `1` `SEC-M2` control, `K=4000` bullet `1.499 ms` |
