# ส่งต่องาน PLAN-017 · INT-001 M-04

## บันทึกอนุมัติ Gate 2 Addendum 1 · ALT2

- ผู้อนุมัติ Human เจ้าของงานในแชต PLAN-017 วันที่ 2026-12-14 · บันทึกเมื่อ 2026-12-14 14:10:12 +07 (Asia/Bangkok)
- คำตัดสิน “อนุมัติ PLAN-017 Gate 2 Addendum 1 ตาม ALT2 ครอบคลุม W1–W4 และ V1–V8 ให้ดำเนินการ RCA, TDD, Implementation และ Independent Review รอบใหม่ได้”
- [ร่างที่อนุมัติ](../plans/plan-017-gate-2-visibility-addendum.md) SHA-256 `63238057fcc56f0b08e8f90d62de99eecc49572a23fa6df0c0fd6e76248aa771` เก็บไฟล์เดิมทั้งฉบับ รวมสถานะตอนเสนอร่าง ให้ใช้บันทึกนี้เป็นหลักฐานการอนุมัติส่วนเพิ่มของ Revision 3
- ตรวจ active route แล้ว 2026-12-14 14:14:00 +07 อ้าง Addendum 1 ALT2 W1–W4 V1–V8 ใช้ baseline `v0.8.0` และ [candidate รอบ 6](../plans/plan-017-review.md) แยกกัน สำเนาก่อนแก้และ manifest อยู่ใน `.sdlc/security/plan-017/addendum-1/` เฉพาะเครื่อง
- [ผล Round 7](../plans/plan-017-review.md) เป็น `changes_requested` ก่อนแก้ ดูผลหลังแก้ในหัวข้อ Addendum 1 ของ review เดียวกัน · PLAN-017 Addendum 1 ผ่าน [Human Gate 3](../plans/plan-017-review.md#human-gate-3--plan-017-addendum-1) เตรียมชุด commit ตามแผน 5 PR · INT-001 `blocked_security` · ยังไม่รวม commit, push, PR หรือ merge
- [หลักฐานหลัง binding](plan-017-trace.md) วันที่ 2026-12-14 เวลา 14:53 +07 เฉพาะ verification รอบใหม่ 12 events จาก workspace หลัก ไม่มี blocked หรือ failed ห้ามนับรวมกับ 588 events รอบก่อน

## ข้อมูลอ้างอิง Revision 3

ก่อน stage ตัดเฉพาะบรรทัดว่างเกินท้ายแผน Revision 3 ตาม git diff --check ต้นฉบับก่อนตัด SHA-256 `4975da76de11a0d417aa10497f01eb5e22f0e8a618db578ca5271aa119c360e7` ยังคงอยู่ในสำเนา Round 6 ไม่เปลี่ยนเนื้อหาหรือคำอนุมัติ

- Worktree `.worktrees/PLAN-017` · branch `docs/PLAN-017-int-001-a1-alignment`
- Baseline `v0.8.0` ที่ `84f8e4374bc981fdf7d7e0aafd5d436a6b204d3a` · revision 3 ของ [แผน PLAN-017](../plans/plan-017-int-001-a1-alignment.md)
- Human อนุมัติ Gate 2 ของ PLAN-017 Revision 3 เมื่อ 2026-12-14 ครอบคลุม A2 และ C1–C6 ให้ตรวจ active route ก่อนเริ่มพัฒนา
- INT-001 Gate 3 ยังอยู่ที่ `blocked_security` ตาม [Round 8](../../work/INT-001/REVIEW.md)
- ก่อนรับช่วงต่อให้ตรวจ Git root, branch, HEAD, ไฟล์ค้าง และ `sdlc_route.py show --root .worktrees/PLAN-017`

## สรุป SEC-M1, M2, M3 และ M5 จากการตรวจสอบจริงบน baseline (`84f8e437`)

การยิง probe แบบ dual-CLI บนสำเนาชั่วคราวเทียบระหว่าง **Report-contract CLI** (`validate-contracts.py --tasks ... --test-report ...`) และ **Work-item CLI** (`validate_work_item.py <dir>`) ยืนยันสาเหตุรากของทั้ง 4 finding ดังนี้:

| Finding | สาเหตุที่พบในโค้ด v0.8.0 | พฤติกรรมที่พลาดบน baseline | สิ่งที่ต้องแก้และยืนยัน |
|---|---|---|---|
| **SEC-M1** | `validate-contracts.py:113-126` ตรวจเฉพาะสตริง `\| Gap \|` / `\| gap \|` ตรงตัว แล้วข้ามแถวที่สถานะไม่อยู่ใน `covered`/`partial`/`gap` และทั้งสอง CLI (`validate-contracts.py:120`, `validate_work_item.py:96,102`) ข้ามแถวสั้น `<5` คอลัมน์และไม่บังคับ `FS` คอลัมน์ 2 | Report CLI คืน `0` สำหรับ `\| GAP \|`, `\|Gap\|`, `\|  gap  \|`, สถานะไม่รู้จัก (`TBD`), สถานะว่าง และขาด `URD` คอลัมน์ 1; **ทั้งสอง CLI** คืน `0` เมื่อแถวสั้น `<5` คอลัมน์หรือขาด `FS` คอลัมน์ 2 | ใช้ parser แถวและ status normalization เดียวกันในทั้งสอง CLI: ปฏิเสธ (`exit 1`) แถวสั้น, แถวขาด `URD`/`FS`, สถานะว่าง/ไม่รู้จัก/`Gap` ทุกตัวพิมพ์และช่องว่าง; คงความต่างของ `Partial` (`0` ที่ Report CLI, `1` ที่ Work-item CLI) |
| **SEC-M2** | `qa_report.py:29-45` (`defined_test_case_ids`) อ่านทีละบรรทัดและจับ header/ID โดยไม่ติดตามขอบเขต HTML comment (`<!-- ... -->`) หรือ fenced code block (```` ``` ```` / `~~~`) | เมื่อ `tasks.json` อ้างรหัสเดียวกันด้วย **ทั้งสอง CLI** คืน `0` ทั้งที่ TC ID ถูกนิยามไว้เฉพาะใน HTML comment หรือ fenced block เท่านั้น | นับเฉพาะนิยามที่มองเห็นในตาราง canonical Section 5–9, 11, 13 (รวม Section 8 BVA/EP); ตัด HTML comments และ fenced blocks (` ``` ` / `~~~`) ออกก่อนเก็บนิยาม โดยทดสอบทั้ง `Covered` และ `Partial` |
| **SEC-M3** | `validate_work_item.py:43-52` (`check_intent_to_spec`) ใช้ regex `URD-[0-9]{3,}` สแกนทั้งไฟล์โดยไม่ตรวจแต่ละเซลล์ประกาศของ `intent.md` | Work-item CLI คืน `0` เมื่อตารางประกาศมีเซลล์ว่าง หรือรหัสผิดรูป (`URD-01` สองหลัก) วางปนอยู่ข้าง `URD-001` ที่ถูกต้อง | Work-item CLI ต้องปฏิเสธ (`exit 1`) เซลล์ประกาศ URD ที่ว่างหรือผิดรูปแม้มีรหัสถูกต้องอยู่ด้วย และต้องรองรับรูปแบบ bullet ของ `INT-002` (`- **URD-001** ...`) ให้คงผ่าน `0` ควบคู่กับการตรวจทุก URD ที่ถูกต้องใน mapping |
| **SEC-M5** | ข้อความใน SPEC-001 A1.2–A1.4 อ้างกว้างกว่าที่โค้ดตรวจได้จริง และประวัติ commit บางส่วนระบุต้นกำเนิดคลาดเคลื่อน | ตรวจ `git show` ยืนยันลำดับจริง: `851a3f7` (`\| Gap \|`), `5ae1169` (`validate_work_item.py` + `Covered`), `16db38c` (`qa_report.py` + A1.3 loop), `7ad1d8a` (A1), `dae31ae` (Round 8) | คง A1 เป็นประวัติและเพิ่ม **Addendum A2** ใน `SPEC-001` ที่ผูกทุกข้อกำหนดกับผลบวก/ผลลบที่ตรวจได้บน candidate SHA พร้อมระบุขอบเขตและประวัติ Git ที่ถูกต้อง |

## ลำดับตรวจ CLI ทั้งสองแบบ (Dual-CLI Verification Sequence)

ทุก fixture ที่ใช้ทดสอบและตรวจอิสระหลังแก้ต้องรันผ่าน **ทั้งสอง CLI** เพื่อกันช่องว่างระหว่างโปรไฟล์:
- **Report-contract CLI:** `python3 -B scripts/validate-contracts.py --tasks <dir>/tasks.json --test-report <dir>/test-report.md`
- **Work-item CLI:** `python3 -B scripts/validate_work_item.py <dir>`

1. **ล็อกฐานและ positive controls (ก่อนแก้):** ยืนยันทั้งสอง CLI คืน `0` บนรูป `INT-001` (ตาราง + backtick + รหัส 3 และ 4 หลัก) และรูป `INT-002` (bullet intent + plain IDs)
2. **ตรวจชุดเชิงลบแบบ mixed-validity (แยกแต่ละ finding):** ทุกกรณีเชิงลบต้องมีแถว/รหัสที่ถูกต้องอยู่ร่วมด้วยเพื่อพิสูจน์ว่าตัวตรวจไม่หลุดเมื่อมีรายการดีปนอยู่:
   - **SEC-M1:** `Partial` (มี ref และ test cell ว่าง -> Report `0` / Work-item `1`), `Gap` (`Gap`, `GAP`, `Gap` ไม่เว้นวรรค, `  gap  ` -> `1/1`), สถานะไม่รู้จัก/ว่าง -> `1/1`, แถวสั้น `<5` คอลัมน์ -> `1/1`, ขาด `URD` คอลัมน์ 1 หรือ `FS` คอลัมน์ 2 -> `1/1`, พร้อมทวนตัวพิมพ์ใหญ่-เล็กและช่องว่าง
   - **SEC-M2:** `Covered` และ `Partial` ที่อ้าง TC ID ซึ่งนิยามเฉพาะใน HTML comment (แบบบล็อกมี header และแบบ inline ในเซลล์) หรือใน fenced block (```` ``` ```` และ `~~~`) โดยใส่ ID นั้นใน `tasks.json` ด้วย -> ทั้งสอง CLI ต้องคืน `1` พร้อม diagnostic ระบุ artifact และ row/ID
   - **SEC-M3:** `intent.md` ที่มีเซลล์ประกาศว่าง หรือ `URD-01` สองหลัก ข้าง `URD-001` ที่ถูกต้อง -> Report `0` (ไม่เปลี่ยนโปรไฟล์), Work-item `1`; และ valid `URD-003` ที่ขาดจาก `spec.md` mapping -> `0/1`
   - **Cross-artifact controls:** `Covered` ไม่มี test ID (`1/1`), `Covered` อ้าง TC ที่ไม่นิยาม (`1/1`), คู่ `(URD, FS)` ใน report เกิน/ขาดจาก spec (`0/1`), `tasks.json` ขาด `test_refs` ของ FS (`0/1`)
3. **ตรวจ pilot และ contract ของ repo บน candidate SHA:** รันซ้ำ `validate_work_item.py work/INT-001 --require-review --require-digest`, `validate_work_item.py work/INT-002 --require-review --require-digest`, `validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md`, `validate-contracts.py --check-defaults`, `test_work_item_validator.py`, full unit suite และ `evals/run_evals.py --mode contract`
4. **Mutation check (ตาม W2/W4):** ทดลองถอดเงื่อนไขทีละข้อในสำเนาชั่วคราว (ยอมรับ unknown status, นับ hidden definition, ข้ามเซลล์ประกาศผิดรูป, ลบหลักฐานใน A2) และยืนยันว่าชุดทดสอบจับได้ทุกตัว

## หลักฐานที่ต้องมีก่อนเสนอปลด `blocked_security` ของ INT-001

การปิด **PLAN-017** (`M-04`, `SEC-M1`, `SEC-M2`, `SEC-M3`, `SEC-M5`) เป็นเงื่อนไขจำเป็นแต่ **ยังไม่เพียงพอ** ในตัวเองหากยังขาดรายการอื่นของ Round 8 ก่อนเสนอปลด `blocked_security` ต้องมีครบทั้ง 2 กลุ่ม:

1. **หลักฐานจาก PLAN-017 บน candidate SHA เดียวกัน:**
   - ผล Gate 2 อนุมัติแนวแก้ parser/validator, **Addendum A2** ใน `SPEC-001`, ตาราง matrix ของทั้งสอง CLI (รวมการรองรับ bullet ของ `INT-002`) และรายการที่เลื่อนออกไป (`Round 8 A1.4 m-03`, `Round 8 A1.4 m-05` ฯลฯ)
   - บันทึกผล dual-CLI positive/negative/mutation ครบทุกข้อในตาราง A2 rule-to-test พร้อม exact candidate SHA และผลรัน `work/INT-001` กับ `work/INT-002`
   - เอกสาร `work/INT-001/spec.md` (A2), `plan.md`, `tasks.json`, `change-digest.md` (อัปเดตแก้ `m-13`), `sdlc_trace.py export` ฉบับสด (แก้ `M-03`), และ postmortem
   - ผลรัน full unit suite และ CI 6/6 jobs (`ubuntu`/`macos`/`windows` × `py3.10`/`py3.12`) ผ่านบน PR head / candidate SHA
2. **ผลตรวจอิสระและเงื่อนไข Round 8 ที่แยกอยู่นอกโค้ด PLAN-017:**
   - **SEC-B1 (Pre-existing High Blocker):** ต้องได้รับการแก้ใน change แยกและตรวจ security ซ้ำ หรือมี security sign-off รับความเสี่ยงเป็นลายลักษณ์อักษรจาก Human Maintainer โดยอ้าง `SEC-B1` ชัดเจน
   - **SEC-M4 (Medium):** แก้ใน change แยก หรือมีบันทึก Human รับความเสี่ยงเป็นลายลักษณ์อักษร
   - **คำตัดสิน Human สำหรับ M-02 และ items ย่อย (`m-08`, `m-10`, `m-14`):** บันทึกคำตัดสินรับ/ไม่รับโค้ด PR #2 ย้อนหลัง (`M-02`) และจัดการหรือบันทึกข้อยกเว้นของ `m-08`/`m-10`/`m-14`
   - **Fresh Independent Review & Security Verdict (Round 9):** ผู้ตรวจ code และ security อิสระออกคำตัดสินใหม่บน candidate SHA (ห้ามอ้างผล Round 8 จาก `7ad1d8a`) จึงจะเสนอปลด `blocked_security` เพื่อเข้า Gate 3 sign-off ได้

## ผลตรวจที่มีแล้วบน baseline (`84f8e437`, macOS arm64, Python 3.14.10)

- `validate-pr-governance.py --plan-file docs/plans/plan-017-int-001-a1-alignment.md`: `Plan quality check PASSED`
- `test_work_item_validator.py`: ผ่าน 25/25 (`OK`)
- `validate_work_item.py work/INT-001 --require-review --require-digest` และ `work/INT-002 --require-review --require-digest`: `PASSED` ทั้งคู่
- `validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md` และ `--check-defaults`: `PASSED` ทั้งคู่
- `evals/run_evals.py --mode contract`: `PASSED (10/10 cases)`
- Dual-CLI probes ยืนยันช่องว่าง baseline บนกรณี `SEC-M1` (8 จุด mismatch), `SEC-M2` (5 จุด mismatch), `SEC-M3` (2 จุด mismatch) และยืนยันประวัติ Git สำหรับ `SEC-M5` แล้ว

```bash
python3 -B scripts/validate-pr-governance.py --plan-file docs/plans/plan-017-int-001-a1-alignment.md
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -p 'test_work_item_validator.py' -q
python3 -B scripts/validate_work_item.py work/INT-001 --require-review --require-digest
python3 -B scripts/validate_work_item.py work/INT-002 --require-review --require-digest
python3 -B scripts/validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md
python3 -B scripts/validate-contracts.py --check-defaults
SDLC_TRACE_LEVEL=off python3 -B evals/run_evals.py --mode contract
```

## เกณฑ์เพิ่มใน Revision 3

ทดสอบทั้งแทนแถวเดิมและเพิ่มแถวผิดข้างแถวถูกบนสำเนาชั่วคราวของ INT-001 ตามตาราง Revision 3 ในแผน เก็บ exit code และตรวจชื่อไฟล์ เลขบรรทัดกับสาเหตุของแถวโดยตรง ผลผิดจาก mapping ปลายทางอย่างเดียวให้ถือว่าไม่ผ่าน

กรณีขาด URD ให้ปลูก privacy marker ในคอลัมน์ที่ 3 ตรวจว่ามี marker ใน fixture จริงก่อนเรียก CLI ทั้งสอง ตรวจแยก stdout และ stderr พร้อมตรวจ excerpt ของ CI และ digest ให้พบ marker ศูนย์ครั้ง ทดสอบ mutation ที่ข้ามแถวเสียและพิมพ์แถวเต็มแยกกัน Gate 2 ครอบคลุม diagnostic นี้พร้อม A2 แล้ว

ผล baseline วันที่ 2026-12-14 จากสำเนาใหม่ 8 กรณี พบ marker ใน stderr ของ work-item CLI ทั้งแบบแทนและแบบเพิ่มแถวที่ขาด URD ส่วนแถวสั้นและแถวขาด FS ให้ผล report/work-item เท่ากับ 0/1 เมื่อแทนแถวเดิม และ 0/0 เมื่อเพิ่มแถวผิด เกณฑ์ A2 กำหนด 1/1 พร้อม diagnostic ของแถวนั้น

## สถานะ ALT2 + Round 2 `B-01-R` + Round 5 (`B-01-R2`, `m-03`, `m-05`) & Gate 3 Readiness (`2026-12-14 10:10 +07`)

- **ALT2, `B-01-R` & Round 5 (`B-01-R2` / `m-03` / `m-05`) Findings Closed (`code-reviewer-agent` `a9ba3a74` & `security-audit-agent` `d21b6628` → `approved_for_human_gate`):**
  - `B-01`, `B-01-R` & `B-01-R2`: `scan_markdown_lines()` ข้าม CommonMark inline code spans (`` `<!--` ``, `` `` `<!--` `` `` แบบ $O(n)$) และ odd-backslash escaped markers (`\<!--`, `\\\<!--`; ส่วน even-backslash `\\<!--` เป็น genuine comment ตาม `SEC-M2`) ก่อนจับ `<!--`; แทน genuine inline HTML comments (`<!-- ... -->`, `<!-->`, `<!--->`) ด้วย **ช่องว่างเดียว (`" "`)** เพื่อรักษา `\b` token boundary บนข้อความอังกฤษ/ไทย/multiple URDs และกันการหลอม TC ID (`TC-HC-<!-- split -->990`); แยก `is_comment_only` ออกจากบรรทัดว่างและคง active table state ข้าม comment; ใน `check_intent_to_spec()` คง structured checks (ตาราง canonical + empty table + bullet `[-*+]` + comma-separated declarations) แบบ **additive** เหนือ visible `URD_RE` ทั้งไฟล์ รักษา `FS-001` monotonicity 100%
  - `M-01` & `M-02`: บังคับ table state machine + canonical Header & matching-width Separator ใน Section 12, ตารางนิยาม TC, `intent.md` requirements (รวมตรวจ empty requirements table) และ `spec.md` mapping
  - `M-03`: ตรวจทุก token ที่คั่นด้วยจุลภาคใน Section 12 col 4 (`Covered` และ `Partial`) และตารางนิยามด้วย `parse_id_cell(..., TEST_CASE_ID_FULL_RE)` โดยไม่ echo token ผิดรูป
  - `m-01`: กำหนด Reject disposition ใน SPEC-001 A2 และปฏิเสธแถวเสียใน `spec.md` `## Requirement-to-Spec Mapping` ตรงบรรทัดด้วย `spec.md:<line>` (`parse_spec_urd_fs_mapping()`)
  - `m-02`: สถานะ **`pending_post_commit_sha_binding`** — บันทึก pre-commit SHA-256 fingerprints ของทุกไฟล์ที่แก้บน baseline `84f8e437` ใน `work/INT-001/spec.md` (A2.4) และ `docs/plans/plan-017-review.md`
  - `m-03` *(Round 5 Trace Sync)*: แช่แข็ง [plan-017-trace.md](plan-017-trace.md) ที่ snapshot `2026-12-14 10:08 +0700` (`Sessions: 6`, `Events: 471`, `Tool calls: 144`, `Blocked by guard: 0`, `Failed tool calls: 0`, `Window: 2026-12-14T08:29:40.821+07:00 → 2026-12-14T10:08:59.226+07:00`, SHA-256 `6ee9502d527b4679dfac3c20b8188c489d917bf05201f6aa4f98ba58d46376ae`) และปรับทุกเอกสารให้อ้างตัวเลข snapshot นี้ตรงกัน
  - `m-05` *(Round 5 Bullet Scaling)*: ถอด `^` ออกจาก `_INTENT_BULLET_NEXT_URD_RE` และใช้ `.match(raw, cursor)` ใน `scripts/validate_work_item.py` ลด tail-slicing ให้ scaling เชิงเส้น ($K=250$: `0.110 ms`, $K=1000$: `0.411 ms`, $K=4000$: `1.499 ms`)
- **Verification & Trace Status:** `test_work_item_validator.py` (`39/39`, รวม 150-case `Random(20261214)` property diff), `test_phase3_harness.py` (`8/8`), `test_import_isolation.py` (`6/6`), Full `unittest` (`408/408` OK, `skipped=4`: 3 Windows-only cmd.exe + 1 optional `fastapi`), Differential corpus monotonicity (`32/32` visible 0 Reject-to-Accept regressions + `1` `SEC-M2` control `(0, 0)`), Mutation suite (`16/16` KILLED), `work/INT-001` & `work/INT-002` PASSED ทั้งสอง CLI, Frozen Trace ที่ [plan-017-trace.md](plan-017-trace.md)

## ประวัติรอบ 6 ก่อนตรวจอิสระรอบ 7

- ผู้ตรวจอิสระให้ **`Request Changes`** (`B-01-R3`, `M-04`) · Gate 3 **HOLD** · คำตัดสิน `approved_for_human_gate` ของรอบ 5 ถูกแทนแล้ว
- ผู้พัฒนาแก้แล้ว รอตรวจอิสระซ้ำ รายละเอียดและข้อจำกัดใน [plan-017-review.md](../plans/plan-017-review.md) หัวข้อ Round 6
- `test_work_item_validator.py` 40/40, full suite 409 OK (`skipped=4`), snapshot สะสมทั้ง 4 ผ่าน unittest, pilots, contracts, evals, doctor, adapters, context budget, governance และ digest check; snapshot สุดท้ายตรงกับ worktree ทุกไฟล์ (SHA-256)
- `INT-001` ยังคง `blocked_security` · `m-02` pending

## แผนแบ่ง PR ใหม่หลัง Addendum 1

ใช้ snapshot สะสมจาก v0.8.0 รายการต่อไปนี้แทนแผน 4 PR เดิม ผลตรวจเป็น local ยังไม่มี PR หรือ CI จริง Digest สรุปผล candidate รวม ต้องบอกขอบเขตย่อยในแต่ละ PR ให้ชัด

| PR | ขอบเขต | Changed lines |
|---|---|---|
| 1 | qa_report.py, framework digest, Gate 2 Addendum 1 | 822 |
| 2 | validate-contracts.py, validate_work_item.py, test_visibility_contract.py และ work/INT-001/change-digest.md | 579 |
| 3 | test_work_item_validator.py เพิ่ม import os และ class ถึงก่อน test_m02 คง main guard เดิม | 597 |
| 4 | test_work_item_validator.py ส่วนที่เหลือ | 923 |
| 5 | แผนหลัก Review Postmortem Handoff Trace และ spec/plan/tasks ของ INT-001 | 882 ก่อนผูก SHA |

หลัง Human อนุมัติการส่งมอบ ให้ตรวจ SHA ของ candidate และผล CI 6/6 บนแต่ละ PR เก็บ merged SHA แยกจาก branch SHA สำหรับ m-02 และตรวจ digest อีกครั้ง หากขนาดเกิน 1,000 บรรทัดต้องแบ่งเพิ่ม ห้ามปิด INT-001 ก่อน Round 9 และคำตัดสินแยกตามหลักฐานข้างต้น

## บันทึกการส่งมอบ (`m-02`)

บันทึกเมื่อ 2026-12-14 จาก GitHub และ snapshot ในเครื่อง หัวข้อก่อนหน้าที่ระบุว่ายังไม่มี PR หรือ CI เป็นสถานะก่อนส่งมอบ ตารางนี้คือสถานะล่าสุด

| PR | Branch SHA | Merged SHA | CI บน `main` หลัง merge |
|---|---|---|---|
| [1/5 · #45](https://github.com/chakrits/ai-agent-framework/pull/45) | `cb031b6` | `08a572b` | success |
| [2/5 · #47](https://github.com/chakrits/ai-agent-framework/pull/47) | `bd96c90` | `4cd1b9c` | success |
| [3/5 · #48](https://github.com/chakrits/ai-agent-framework/pull/48) | `bb0de27` | `2723467` | success |
| [4/5 · #49](https://github.com/chakrits/ai-agent-framework/pull/49) | `44de30c` | `9933488` | success · CI บน PR head ผ่าน 6/6 |
| [5/5 · #50](https://github.com/chakrits/ai-agent-framework/pull/50) | `d619c33` | `463216b` | success · CI บน PR head ผ่าน 6/6 |

- **Candidate ที่ผูกกับ `m-02`:** `993348836f3d23b0a66f27b0956b7499f0dc8367` (รวม PR 1–4) SHA-256 ของ scripts, ชุดทดสอบ และ oracle ใน [SPEC-001 A2.5](../../work/INT-001/spec.md) ตรงกับ clean checkout ของ commit นี้ (ยกเว้น trace ซึ่งอยู่ใน PR 5)
- บน commit เดียวกัน (macOS, Python 3.14.10): 412 tests OK (`skipped=4`), contract evals, `INT-001`/`INT-002`, report contract, defaults, adapters และ `doctor --strict` ผ่าน
- ตรวจซ้ำ 2026-12-14 บน `2723467`: ตัวอย่างหลุดของ Round 7 ที่สร้างซ้ำ 27 กรณีถูกปฏิเสธใน profile ที่ baseline ปฏิเสธ พร้อม control ของทั้งสอง pilot (ตรวจโดยผู้พัฒนา ไม่ใช่การตรวจอิสระ)
- `m-02` ของ PLAN-017 ผูก SHA และผล CI บน PR ครบแล้ว · `INT-001` ยังคง `blocked_security`
- Release [v0.8.1](https://github.com/chakrits/ai-agent-framework/releases/tag/v0.8.1) ([PR #46](https://github.com/chakrits/ai-agent-framework/pull/46), `caca16b`) · [Closeout ของ PLAN-017](../plans/plan-017-int-001-a1-alignment.md#closeout)
