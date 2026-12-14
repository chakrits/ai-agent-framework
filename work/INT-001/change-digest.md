# Change Digest (Human-Friendly Walkthrough — ELI10)

- **Work Item / Branch:** `INT-001` (ปรับแก้ตาม `PLAN-017`, branch `docs/PLAN-017-int-001-a1-alignment`)
- **Date (`Asia/Bangkok`):** 2026-12-14 14:38:00 +07 (อัปเดตตาม `PLAN-017` Addendum A2 + ALT2 + Round 2 `B-01-R` + Round 3/4 `B-01-R2`/`m-03`/`m-05` และแก้ `m-13`)
- **Target Audience:** Human Maintainer / Reviewer

---

## 1. สรุปสั้นๆ แบบเด็ก 10 ขวบเข้าใจได้ (What & Why)
- **Addendum 1 หลัง Round 7** ตัวตรวจต้องไม่ข้ามข้อกำหนดหรือ Gap ในแถวกำกวม และห้ามให้เครดิตนิยามที่ซ่อนใน HTML ตรวจขอบเขตบรรทัดและตารางร่วมกัน เก็บ marker ของ list ไว้ใช้ซ้ำและเลิกค้นวงเล็บซ้ำจากทุกตำแหน่ง
- **ปัญหาก่อนหน้า:** ตัวตรวจความสอดคล้องของงาน (`validate_work_item.py`) และตัวตรวจรายงานผลทดสอบ (`validate-contracts.py`) ยังตีความตารางไม่เหมือนกันในบางจุด, ในรอบ ALT2 พบจุดอ่อน 6 จุด (`B-01`, `M-01`–`M-03`, `m-01`, `m-02`), และในรอบ Round 2 (`B-01-R`) พบ Reject-to-Accept regression ซ้ำใน `check_intent_to_spec()` เมื่อ `INT-002` มี bullet แล้วมี `+` bullet, plain-text URD, multiple URDs ในหนึ่ง bullet, visible URD หลัง inline-code `` `<!--` ``, หรือ secondary URD reference ใน bullet ([SPEC-001 Addendum A2](spec.md#addendum-a2--validator-alignment--testable-subset-plan-017))
- **รอบนี้เพิ่มอะไร:** ทำให้การตรวจโครงสร้างใน `check_intent_to_spec()` เป็นแบบ **additive** เหนือการดึง visible `URD_RE` ทั้งไฟล์, เพิ่มการข้าม CommonMark inline code spans และ odd-backslash escaped markers (`\<!--`), แทนที่ genuine inline HTML comment ด้วย **ช่องว่างเดียว (`" "`)** เพื่อรักษา `\b` token boundary บนข้อความอังกฤษ/ไทย/multiple URDs (`B-01-R2`), ปรับ bullet parsing เป็น `.match(raw, cursor)` แบบเชิงเส้น ($O(N)$ ไม่คัดลอกสตริงส่วนหาง — `m-05`), แช่แข็ง trace snapshot (`m-03`), และเตรียมแผนแบ่ง **5 PRs** สำหรับตรวจ local (`< 1,000` บรรทัด/PR)

- **รอบ 6 (`B-01-R3`):** เพิ่ม `visible_id_text()` รอบอ่านที่สองสำหรับ inline code ข้ามบรรทัด (เพิ่มข้อกำหนดได้อย่างเดียว) สถานะผลเดิมก่อน Round 7

## 2. รายการไฟล์ที่แก้/สร้าง และเหตุผล (Files Changed)
| ไฟล์ | ทำอะไรกับไฟล์นี้ | เปลี่ยนเพื่อใช้กับงานอะไร |
| :--- | :--- | :--- |
| `scripts/qa_report.py` | เพิ่ม `scan_markdown_lines()` (inline-code-span-aware, `_is_escaped`, แทน inline comment ด้วย `" "`), `is_separator_like()`, `TEST_CASE_ID_FULL_RE` และ table state machine | อุด `SEC-M1`/`M2`, `C5`, `C6`, `B-01`, `B-01-R`, `B-01-R2` (token boundary & escaped marker), `M-01`, `M-02`, `M-03` ร่วมกันทั้งสอง CLI |
| `scripts/validate-contracts.py` | เรียก `visible_lines()`, `defined_test_case_ids()` และ `parse_traceability_matrix(..., allow_partial=True)` | อุดช่องโหว่ `SEC-M1`, `SEC-M2`, `M-01`–`M-03`, `B-01-R`, `B-01-R2` ใน CI report gate โดยคง `Partial` |
| `scripts/validate_work_item.py` | ถอด `if not saw_structured:` ออกให้การตรวจโครงสร้างเป็น additive เหนือ visible `URD_RE`, รองรับ bullet `[-*+]` + multi-URD (`.match(raw, cursor)`), คง active table ข้าม comment, บังคับ Header+Separator และเพิ่ม `parse_spec_urd_fs_mapping()` | อุด `SEC-M1`–`SEC-M3`, `B-01`, `B-01-R`, `M-01`–`M-03`, `m-01`, `m-05` และรักษา `FS-001` monotonicity + `INT-002` |
| `tests/test_work_item_validator.py` | เพิ่ม `TestA2ValidatorAlignment` (รวม 40 tests ในไฟล์; ไม่แก้ 25 tests เดิม; รวม 150-case `Random(20261214)` property diff) | ยืนยันผลบวก/ลบทั้งสอง CLI, replace/append, privacy, adversarial bypasses, ALT2, `B-01-R`, `R4-SEC-M1`, `B-01-R2` และ `m-05` ทั้ง `INT-001`/`INT-002` |
| `work/INT-001/spec.md`, `plan.md`, `tasks.json`, `change-digest.md` | อัปเดต Addendum A2, Visibility Contract, Pre-commit SHA-256 (`m-02`), evidence/target files และ digest | แก้ `M-04`, `SEC-M5`, `m-02`, `m-13` (โดยคง `work/INT-001/test-report.md` และ `REVIEW.md` เดิมไว้) |

## 3. แนวคิดและขั้นตอนการทำงานเบื้องหลัง (How It Works)
1. **Visibility Contract (`scan_markdown_lines`, `B-01`, `B-01-R`, `B-01-R2`):** ข้าม CommonMark inline code spans (`` `<!--` ``, `` `` `<!--` `` `` แบบ $O(n)$) และ `\<!--` (odd backslash) ก่อนจับ HTML comment จริง; แทน genuine inline HTML comments (`<!-- ... -->`, `<!-->`, `<!--->`) ด้วย `" "` เพื่อรักษา `\b` boundary และป้องกันการหลอม token (เช่น `TC-HC-<!-- split -->990`); บรรทัดที่เหลือเพียงช่องว่างยังนับเป็น `is_comment_only = True`
2. **Additive Monotonicity & Linear Bullet Parsing (`check_intent_to_spec`, `B-01-R`, `m-05`):** ตรวจตาราง canonical (รวมตารางว่าง) และ bullet `[-*+]` (ใช้ `_INTENT_BULLET_NEXT_URD_RE.match(raw, cursor)` ลด tail-slicing ให้โตเชิงเส้น $O(N)$) พร้อม union `extract_ids(URD_RE, visible_text)` เสมอ ไม่เกิด Reject-to-Accept regression
3. **Table State Machine + Canonical Header/Separator + Strict IDs (`M-01`–`M-03`, `m-01`):** ทุกตารางบังคับ Header + matching-width Separator, Section 12 col 4 ตรวจทุก token ผ่าน `TEST_CASE_ID_FULL_RE`, และ `spec.md` mapping ปฏิเสธแถวเสียด้วย `spec.md:<line>` โดยไม่ echo แถวดิบหรือ token ผิดรูป
4. **การส่งมอบ** แยก 5 PR ตาม handoff ฉบับ Addendum 1 คง pilot INT-002 และรอ m-02 หลัง commit ส่วน INT-001 ยังคง blocked_security

## 4. ลองใช้งาน / ทดสอบเองได้อย่างไร (Try It Yourself)
```bash
python3 -B scripts/validate_work_item.py work/INT-001 --require-review --require-digest
python3 -B scripts/validate_work_item.py work/INT-002 --require-review --require-digest
python3 -B scripts/validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -p 'test_work_item_validator.py' -v
```

## 5. หลักฐานอ้างอิงที่ตรวจผ่านแล้ว (Verified Evidence)
- **Addendum 1 บน working tree** ใช้ `python3 -B -m unittest discover -s tests -p test_visibility_contract.py` ผ่าน 3/3 รวม 67 fixtures สอง CLI และเกณฑ์ V8 ทดแทน 4 แบบ ดูผลแยกจากประวัติรอบก่อนใน PLAN-017 Review และตรวจซ้ำบนแต่ละ PR ก่อน merge
- **Specs / Review / Trace:** [intent.md](intent.md), [spec.md](spec.md#addendum-a2--validator-alignment--testable-subset-plan-017) (Addendum A2), [REVIEW.md](REVIEW.md) (`blocked_security` เดิม), [plan-017-review.md](../../docs/plans/plan-017-review.md) และ Frozen Trace Snapshot [plan-017-trace.md](../../docs/handoff/plan-017-trace.md) (`Generated 2026-12-14 10:08 +0700`: `Sessions: 6`, `Events: 471`, `Tool calls: 144`, `Blocked by guard: 0`, `Failed tool calls: 0`)
- **SHA binding (`m-02`):** หลัง merge PR 1–4 ผูกกับ `993348836f3d23b0a66f27b0956b7499f0dc8367`: 412 tests OK (`skipped=4`) และ CI บน PR head ของ #45, #47, #48, #49; สถานะ `pending_post_commit_sha_binding` ในบรรทัดอื่นเป็นของรอบก่อน
- **Checks Executed (`pending_post_commit_sha_binding` on `84f8e437`):** `test_work_item_validator.py` ผ่าน 40/40 (`0 failed, 0 skipped`), `test_phase3_harness.py` (8/8) + `test_import_isolation.py` (6/6) + `unittest discover` (409 OK, `skipped=4`: 3 Windows-only cmd.exe + 1 optional `fastapi`), Dual-CLI differential corpus monotonicity 32/32 visible (0 Reject-to-Accept) + 1 `SEC-M2` control (`(0, 0)`), Mutation suite 16/16 KILLED (`M-C1`–`M-C6`, `M-B01`, `M-M01`–`M-M03`, `M-m01`, `M-B01R-1`, `M-B01R-2`, `M-R4-SEC-M1`, `M-B01R2-1`, `M-B01R2-2`), `m-05` linear benchmark ($K=250 \rightarrow 1000 \rightarrow 4000$: `0.110 ms -> 0.411 ms -> 1.499 ms`), `work/INT-001` & `work/INT-002` PASSED ทั้งสอง CLI, `--check-defaults` PASSED; pre-commit SHA-256 ครบชุดบันทึกใน Addendum A2.4 *(16/16 และ 32/32 เป็นผลรอบ 5 ก่อนแก้ `B-01-R3` ยังไม่ได้รันซ้ำ)*
- **Condition-to-Evidence Mapping (Gate 2 / Framework PRs):**

| Condition / Decision | Required Evidence | Observed Result / Ref |
| :--- | :--- | :--- |
| `C1–C6` + ALT2 + `B-01-R` + `R4-SEC-M1` + `B-01-R2`/`m-03`/`m-05` | Dual-CLI positive/negative tests, replace/append, privacy, token boundary/escaped markers, 150-case `Random(20261214)` diff, differential monotonicity, mutation testing & linear bullet benchmark | `TestA2ValidatorAlignment` (`39/39` OK), Differential corpus `32/32` visible (0 Reject-to-Accept) + `1` `SEC-M2` control, `16/16` Mutants KILLED, Trace frozen `2026-12-14 10:08 +0700`, [plan-017-int-001-a1-alignment-digest.md](../../docs/handoff/2026-12-14-plan-017-int-001-a1-alignment-digest.md) *(16/16 และ 32/32 เป็นผลรอบ 5 ก่อนแก้ `B-01-R3` ยังไม่ได้รันซ้ำ)* |
