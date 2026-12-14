---
spec_id: SPEC-001
intent_ref: INT-001
status: approved
owner: sa-architect-agent
amendment: A1 approved at Gate 2 (see Addendum A1)
---

# Technical & Functional Specification: Work Item Traceability Validator

## Header & References
| Item | Detail |
| :--- | :--- |
| **Spec ID** | `SPEC-001` |
| **Intent Reference** | `INT-001` |
| **Related ADRs** | `N/A` (additive read-only validator module) |

## Architecture & Component Impact
- **Impacted Modules:** `scripts/validate_work_item.py` (new), `tests/test_work_item_validator.py` (new)
- **Data Flow Summary:** Read `intent.md`, `spec.md`, `test-report.md`, `tasks.json`, and optionally `REVIEW.md` inside `work/<INT-xxx>/` → extract `URD-[0-9]{3,}` and `FS-[0-9]{3,}` sets → validate set inclusion and contract invariants.

> **Addendum A1 (อนุมัติแล้ว):** พฤติกรรมและ module ที่ใช้จริงต่างจากส่วน Architecture, IPO Matrix และ Rollback ด้านล่าง ดู [Addendum A1](#addendum-a1--as-built-behaviour) ท้ายเอกสาร

## IPO Matrix (Input -> Process -> Output)
| Function ID | Function Name | URD Reference | Input | Process/Logic | Expected Output | Validation Rules |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FS-001` | `check_intent_to_spec` | `URD-001` | `intent_text: str`, `spec_text: str` | Extract unique `URD-xxx` IDs from `intent.md` and `spec.md`; compute `intent_urds - spec_urds` | `list[str]` error messages (empty if covered) | Must contain >= 1 `URD-xxx` in `intent.md`; any uncovered `URD-xxx` yields error |
| `FS-002` | `check_spec_downstream` | `URD-002` | `spec_text: str`, `tasks_data: dict`, `report_text: str` | Extract `FS-xxx` from `spec.md`, `tasks.json` (`fs_refs`), and `test-report.md`; verify `spec_fs <= task_fs` and `spec_fs <= report_fs` | `list[str]` error messages (empty if covered) | Must contain >= 1 `FS-xxx` in `spec.md`; missing `FS-xxx` in tasks or test report yields error |

## API & Data Contracts
- **CLI Interface:** `python3 scripts/validate_work_item.py <work_item_dir> [--require-review]`
  - *Addendum (PLAN-007, 2026-11-22 — outside INT-001 scope, does not change `FS-001`/`FS-002`):* the same script later gained `[--require-digest]` (requires a filled `change-digest.md` in the work item) and `[--digest-file PATH]` (checks a standalone digest; `<work_item_dir>` becomes optional). Both flags are opt-in, so the contract above is unchanged when they are omitted.
- **Exit Codes:** `0` = valid & 100% covered; `1` = missing file or traceability error; `2` = CLI usage error.
- **Database / Migration Impact & Rollback:** `N/A` — pure read-only CLI script; rollback is removing the two new files.

## Security, Privacy & NFR Constraints
- **Path Traversal Guard:** Resolve `<work_item_dir>` cleanly and read files read-only; never execute shell commands from parsed Markdown.
- **Performance Target:** `< 200ms` per work item directory.

## Requirement-to-Spec Mapping
| URD ID | Function ID (`FS-xxx`) | Screen / Endpoint (`SCR-xxx`) | Notes |
| :--- | :--- | :--- | :--- |
| `URD-001` | `FS-001` | `CLI-001` | Covered |
| `URD-002` | `FS-002` | `CLI-001` | Covered |

## Gate 2 Approval
- **Reviewer:** `human-maintainer (PLAN-006 approved)`
- **Decision:** `Approved`
- **Timestamp:** `2026-11-21`

---

## Addendum A1 — As-built behaviour

> **ร่างเมื่อ:** 2026-11-27 · **ตรวจกับโค้ดที่:** `3f082dc` · **ที่มา:** finding M-01 ใน [REVIEW.md](REVIEW.md) รอบ 7
> พฤติกรรมใน A1.2 และ module ใน A1.1 เพิ่มเข้ามาระหว่างรีวิวรอบ 3–5 **หลัง** Gate 2 เดิม และเข้า `main` แล้วใน PR #2 การอนุมัติ A1 จึงเป็นการรับรองย้อนหลัง
> A1 **ไม่เปลี่ยนโค้ด** เมื่อข้อความเดิมขัดกับ A1 ให้ใช้ A1 และยังคงใช้ `FS-001` / `FS-002` เดิม

### A1.1 Architecture & Component Impact (แทนรายการ Impacted Modules)

| Module | สถานะ | หน้าที่ |
| :--- | :--- | :--- |
| `scripts/validate_work_item.py` | new | ตัวตรวจ traceability ของ work item |
| `scripts/qa_report.py` | new | อ่านนิยาม test case จากตารางใน QA report ใช้ร่วมกันสองตัวตรวจ |
| `scripts/validate-contracts.py` | **modified** | CI gate: เพิ่มกติกาใน A1.3 มีผลกับ test report ทุกไฟล์ที่ส่งเข้าตรวจ รวม template ใน `--check-defaults` |
| `tests/test_work_item_validator.py` | new | regression tests |

### A1.2 กติกาจริงของ `validate_work_item.py`

**`FS-001`**
- `intent.md` ต้องมี `URD-xxx` อย่างน้อยหนึ่งรายการ
- ทุก URD ใน intent ต้องจับคู่กับ FS ในตาราง Requirement-to-Spec Mapping (สองคอลัมน์แรก) การกล่าวถึงที่อื่นใน spec ไม่นับ

**`FS-002`**
- `spec.md` ต้องมี FS ID และตาราง mapping ต้องมีคู่ URD/FS อย่างน้อยหนึ่งคู่
- คู่ URD/FS ในตาราง mapping กับใน Section 12 ของ `test-report.md` ต้อง **ตรงกันทั้งสองทิศ**
- Section 12 ต้องมีอยู่ และมี FS อย่างน้อยหนึ่งรายการ ทุกแถวข้อมูล (ตั้งแต่ 5 คอลัมน์) ต้องมี URD, มีสถานะ `Covered` (ไม่สนตัวพิมพ์) และแถว `Covered` ต้องมี test case ID
- test case ID ที่ Section 12 หรือ `test_refs` อ้างถึง ต้องมีนิยามในคอลัมน์นิยามของ Section 5–9, 11 หรือ 13
- ทุก task ต้องมี `test_refs` ไม่ว่าง
- สำหรับ FS ใน `fs_refs` ของ task ที่ปรากฏใน Section 12: test case **ทุกตัว** ของ task ต้องผูกกับ FS นั้นใน Section 12 (task ที่อ้างหลาย FS จึงถูกตรวจทุกคู่)
- FS ทุกตัวใน `spec.md` (ทั้งไฟล์) ต้องอยู่ใน `fs_refs` ของ task และใน Section 12 (การกล่าวถึงนอก Section 12 ไม่นับ)
- test case ทุกตัวที่ Section 12 ผูกกับ FS ต้องอยู่ใน `test_refs` ของ task อย่างน้อยหนึ่ง task ที่อ้าง FS นั้น
- `--require-review` ตรวจเพียงว่ามีไฟล์ `REVIEW.md`

### A1.3 กติกาที่เพิ่มใน `validate-contracts.py`

สำหรับแถว Section 12 ที่มีสถานะ `Covered`, `Partial` หรือ `Gap`: แถว `Covered` ต้องมี test case ID และ ID ที่อ้างต้องมีนิยาม

**สองตัวตรวจไม่เท่ากัน (ตั้งใจ):** `validate-contracts.py` ตรวจรูปแบบรายงานทั่วไป จึงยอมให้ `Partial` ผ่าน (ปฏิเสธ `Gap` ตามกติกาเดิม) ส่วน `validate_work_item.py` ตรวจความครบก่อนส่งงาน จึงรับเฉพาะ `Covered`

### A1.4 สิ่งที่ตัวตรวจ **ไม่** บังคับ (known limitations)

exit `0` จึง **ไม่ได้** แปลว่างานผ่าน Gate 3

| กรณี | ผลปัจจุบัน | อ้างอิง |
| :--- | :--- | :--- |
| FS ที่มีเฉพาะใน `tasks.json` | ผ่าน | m-02 |
| URD ใน spec และ report ที่ไม่มีใน intent | ผ่าน | m-02 |
| task ที่ `passes=false`, สถานะ `blocked` หรือ `fs_refs` ว่าง | ผ่าน | m-02 |
| `REVIEW.md` ว่าง | ผ่านแม้ใช้ `--require-review` | m-02 |
| test case ที่ไม่มีนิยามจริงแต่เขียนในคอลัมน์ `Test Case IDs` ของ Section 8 | ถูกนับเป็นนิยาม | m-03 |
| `tasks.json` เสีย, root ไม่ใช่ object หรือ `tasks: null` | traceback แทนข้อความ error | m-05 |
| สถานะ Gate ที่ยังไม่อนุมัติใน intent / spec | ผ่าน | m-01 |
| NFR เรื่อง resolve `<work_item_dir>` | โค้ดไม่เรียก `resolve()` (ยังอ่านอย่างเดียวและไม่รัน shell) | m-06 |

### A1.5 คำตัดสินใน Gate 2

1. **m-01:** ถอด "unapproved gate status" ของ intent Business Flow 2 ออกจาก scope ของ `SPEC-001` (ไม่มี URD / FS / test case รองรับ) โดยไม่แก้ `intent.md` ย้อนหลัง
2. **m-06:** **คง** ข้อกำหนด Path Traversal Guard ไว้ตามเดิม รับว่าโค้ดยังไม่ครบ และทำเป็น follow-up
3. **Risk tier (m-08):** ยกจาก `medium` เป็น `high` เพราะแก้ CI gate (`validate-contracts.py`) หลังอนุมัติจึงแก้ `intent.md` / `work/index.yaml` ใน change แยก
4. **m-02, m-03, m-05:** รับเป็น known limitations และเปิด follow-up นอก `INT-001`

### A1.6 Rollback (แทนข้อความ "removing the two new files")

ลบไฟล์ตรง ๆ **ไม่ได้** แล้ว เพราะ:
- `validate-contracts.py` import `qa_report.py` การลบไฟล์นี้ทำให้ CI พัง
- `validate_work_item.py` มี `--require-digest` / `--digest-file` จาก `PLAN-007` ซึ่ง DoD และ PR/MR template ใช้ และ `PLAN-009` ใช้ใน CI (merge แล้วใน PR #14)

**Rollback:** revert เฉพาะพฤติกรรม traceability ใน change เดียว คือ (ก) ถอด import และกติกา A1.3 ออกจาก `validate-contracts.py` (ข) ถอดการตรวจ `FS-001` / `FS-002` ออกจาก `validate_work_item.py` โดยเก็บส่วน digest ไว้ (ค) ลบ `qa_report.py` หลังไม่มีผู้ import และปรับ tests กับเอกสารที่อ้างคำสั่งเดิมให้ตรงกัน ไม่มี data migration

### Gate 2 Approval (A1)
- **Reviewer:** Human Maintainer (ตอบในแชท)
- **Decision:** `Approved` — ข้อความ: “อนุมัติตามข้อเสนอ” ครอบคลุม A1.1–A1.6 รวมความต่างของสองตัวตรวจ (A1.3) และคำตัดสิน A1.5
- **Recorded at:** 2026-11-27 17:35 +07 (เวลาที่บันทึก ไม่ใช่เวลาอนุมัติที่แน่นอน)

---

## Addendum A2 — Validator Alignment & Testable Subset (`PLAN-017`)

> **ร่างและปรับใช้:** 2026-12-14 · **ฐานเดิม:** `v0.8.0` (`84f8e437`) · **ที่มา:** finding M-04, SEC-M1, SEC-M2, SEC-M3, SEC-M5 ใน [REVIEW.md](REVIEW.md) รอบ 8 และ [แผน PLAN-017 Revision 3](../../docs/plans/plan-017-int-001-a1-alignment.md)
> **การอนุมัติ Gate 2:** `Human chat 2026-12-14 PLAN-017 Gate 2 revision 3` (2026-12-14 07:41:13 +07) ครอบคลุม C1–C6 และ A2 โดยคง A1 ไว้เป็นบันทึกประวัติศาสตร์ และคงสถานะ Gate 3 ของ `INT-001` ที่ `blocked_security` จนกว่าจะมีการตรวจอิสระรอบ 9 และคำตัดสินข้อแยก (SEC-B1, SEC-M4, M-02)

### A2.1 ขอบเขต Markdown ที่รองรับและ parser ร่วม
- ใช้ canonical Markdown pipe table ที่มีแถว header และ separator ครบคู่ (`is_separator_row(cells) and len(cells) == header_cols`), ตัดช่องว่างขอบเซลล์, pipe ปิดท้ายมีหรือไม่มีก็ได้, ID แบบ plain หรือใส่ backtick ทีละตัว และรายการ test case คั่นด้วยจุลภาค (ไม่มีการรับรองผลกับ Markdown syntax ทั่วไปนอก subset นี้)
- Pattern ID: `URD-[0-9]{3,}`, `FS-[0-9]{3,}`, `TEST_CASE_ID_RE` และ `TEST_CASE_ID_FULL_RE`; คอลัมน์นิยาม test case ยังคงอยู่ใน Sections 5–9, 11 และ 13 (รวมคอลัมน์ `Test Case IDs` ของ Section 8 BVA/EP) โดยตรวจทุก token ที่คั่นด้วยจุลภาคผ่าน `parse_id_cell(..., TEST_CASE_ID_FULL_RE)`
- `scripts/qa_report.py` ใช้ `scan_markdown_lines()` (`visible_lines()`) ข้าม CommonMark inline code spans (`` `<!--` ``, `` `` `<!--` `` `` แบบ $O(n)$ โดยไม่ให้ backtick span กลายเป็น HTML comment opener — `B-01-R`) และตัด HTML comments จริง (`<!-- ... -->`, รวมถึง HTML5 `<!-->` / `<!--->` และกัน fence-open หลัง `-->` ในบรรทัดเดียวกัน) กับ fenced code blocks (```` ``` ```` / `~~~`) ออก โดยรักษาสถานะ active table ข้ามบรรทัด comment-only (`is_comment_only`) และบังคับ table state machine ให้รับ header เฉพาะแถวแรกของตารางในตำแหน่งคอลัมน์ canonical เท่านั้น (ป้องกัน header/separator spoof กลางตาราง `M-01`/`M-02` และไม่ละทิ้ง URD หลัง comment `B-01`)
- การเปลี่ยนแปลงร่วม: `scripts/qa_report.py` ให้บริการ `scan_markdown_lines`, `visible_lines`, `is_separator_row`, `is_separator_like`, `parse_id_cell`, `defined_test_case_ids` และ `parse_traceability_matrix`; ทั้ง `scripts/validate-contracts.py` (Report-contract CLI, `allow_partial=True`) และ `scripts/validate_work_item.py` (Work-item CLI, `allow_partial=False`) ใช้ parser แถว, status normalization และ strict col-4 test-ID validation เดียวกัน; โดยใน `check_intent_to_spec()` การตรวจโครงสร้าง (ตาราง canonical + bullet `[-*+]` + comma-separated leading URDs ที่ลดการ slice ส่วนหางเป็น `.match(raw, cursor)` — `m-05`) ทำงานแบบ **additive** เหนือการดึง visible `URD_RE` ทั้งไฟล์ (ไม่ปิดด้วย `if not saw_structured:`) เพื่อรักษา `FS-001` monotonicity 100% (`B-01-R`)
- **Disposition ของ `m-01` (Malformed `spec.md` `## Requirement-to-Spec Mapping` rows):** กำหนดให้ **ปฏิเสธทันที (Reject)** แถวที่คอลัมน์ไม่ครบ (`< 2`), ขาด `URD-xxx` คอลัมน์ 1, ขาด `FS-xxx` คอลัมน์ 2, ขาด canonical header/separator, หรือมีแถวตาราง/หัวข้อซ้ำใน `## Requirement-to-Spec Mapping` ด้วย diagnostic `spec.md:<line>` แบบไม่ echo แถวดิบ ผ่าน `parse_spec_urd_fs_mapping()` (คง `parse_spec_urd_fs_pairs()` เป็น wrapper เพื่อความเข้ากันได้)
- **Visibility Contract (`B-01-R2` & `B-01-R3`, ภายใต้ขอบเขต A2):**
  1. Fenced code blocks จริง (```` ``` ```` / `~~~`) และ HTML comments จริง (`<!-- ... -->`, `<!-->`, `<!--->` ในบรรทัดเดียวกัน และ multi-line comment block ที่เปิดจากต้นบรรทัดตาม `can_open_multiline`) ถูกตัดออกจาก visible text เพื่อคง `SEC-M2` ส่วน `<!--` กลางบรรทัดที่ปิดในบรรทัดถัดไปยังถือเป็นข้อความ visible เหมือนเดิม (fail-closed ตาม `R4-SEC-M1`)
  2. การตัด genuine inline HTML comment ในบรรทัดเดียวกัน (`<!-- ... -->`, `<!-->`, `<!--->`) แทนที่ด้วย **ช่องว่างเดียว (`" "`)** แทน `""` เพื่อไม่ให้ token/identifier ก่อนและหลังคอมเมนต์หลอมรวมจนทำลาย `\b` boundary (อังกฤษ, ไทย, หลาย `URD-xxx`) และคง `is_comment_only = True` บนบรรทัดที่เหลือเพียงช่องว่างหลังลบ comment
  3. CommonMark inline code spans (`` `...` ``, `` ``...`` ``) ในบรรทัดเดียวกัน และ `<!--` ที่ถูก escape ด้วย backslash จำนวนคี่ (`\<!--`) เป็นเนื้อหา visible; even backslash (`\\<!--`) เป็น genuine comment opener (`SEC-M2`)
  4. **Addendum 1** Human อนุมัติ ALT2 ตาม [W1–W4](../../docs/plans/plan-017-gate-2-visibility-addendum.md) และ [บันทึกอนุมัติ](../../docs/handoff/plan-017-handoff.md) ใช้ code span ข้ามบรรทัดเพื่อรวมข้อกำหนดในย่อหน้าเดียว คัดแยก heading, list, quote และ raw HTML หากหลักฐานกำกวมให้ปฏิเสธที่บรรทัดนั้น ห้ามใช้ผล additive เพียงอย่างเดียวสรุป compatibility
  5. ใช้ LF, CRLF, CR เป็นขอบเขตบรรทัด อักขระแบ่งบรรทัดอื่นที่ทำให้หลักฐานกำกวมต้องมี diagnostic ห้ามนับนิยาม TC ใน container ที่ไม่ยืนยัน visibility รวม tag ซ้อนและ tag เปิดข้ามบรรทัด
  6. Section 12 ห้ามข้ามแถวที่ขาด pipe นำหน้า มี escaped pipe หรือเกินความกว้าง header หัวข้อระดับสองแทรกก่อน Section 13 และแถว Gap ผิดตำแหน่งต้องถูกปฏิเสธ คงความต่างของ Partial และข้อยกเว้นตัวอย่างที่ซ่อนจริงตาม W1

### A2.2 ความต่างของสองโปรไฟล์ CLI และความเข้ากันได้ของ `INT-002`
| เงื่อนไข / กรณี | Report-contract CLI (`validate-contracts.py`) | Work-item CLI (`validate_work_item.py`) |
| :--- | :--- | :--- |
| `Covered` ครบ + 3/4 หลัก + `INT-001`/`INT-002` + mixed case/whitespace + comment คั่นแถว + inline code `` `<!--` `` | exit `0` | exit `0` |
| `Partial` (มี test ref หรือ test cell ว่าง; รวม mixed case/whitespace) | exit `0` (ตั้งใจตามโปรไฟล์รายงาน) | exit `1` พร้อม `<artifact>:<line>` และสถานะ `Partial` |
| `Gap` (ทุกตัวพิมพ์/ช่องว่าง/ไม่เว้นช่อง), สถานะว่าง, สถานะไม่รู้จัก | exit `1` พร้อม `<artifact>:<line>` (ไม่ echo ค่าสถานะดิบ) | exit `1` พร้อม `<artifact>:<line>` (ไม่ echo ค่าสถานะดิบ) |
| Section 12 แถวสั้น (`< 5` คอลัมน์), ขาด `URD` คอลัมน์ 1, ขาด `FS` คอลัมน์ 2, header/separator spoof กลางตาราง, หรือขาด canonical header/separator (replace & append) | exit `1` พร้อม `<artifact>:<line>` และเหตุผลเฉพาะแถวนั้น | exit `1` พร้อม `<artifact>:<line>` และเหตุผลเฉพาะแถวนั้น |
| `Covered` ไม่มี test ID, คอลัมน์ 4 มี token ผิดรูปปนอยู่กับรหัสดี (`M-03`, ทั้ง `Covered` และ `Partial`), หรืออ้าง TC ที่ไม่นิยาม / นิยามเฉพาะใน comment / fenced block / ตารางที่ไม่มี separator / prose | exit `1` พร้อม `<artifact>:<line>` และเหตุผล/รหัส TC (ไม่ echo token ผิดรูป) | exit `1` พร้อม `<artifact>:<line>` และเหตุผล/รหัส TC (ไม่ echo token ผิดรูป) |
| `intent.md` เซลล์ประกาศว่าง, รหัส 2 หลัก (`URD-01`), bullet `[-*+]` ผิดรูป (`INT-002`), ขาด header/separator, ตารางว่าง, `URD` หลัง comment/inline-code `` `<!--` ``, หรือ visible `URD-xxx` (`+` bullet, prose, multi-URD bullet, secondary ref) ไม่มี mapping ใน `spec.md` (`B-01-R`) | exit `0` (ไม่เปลี่ยนโปรไฟล์รายงาน) | exit `1` พร้อม `intent.md:<line>` หรือรายชื่อ URD ที่ขาด |
| `spec.md` `## Requirement-to-Spec Mapping` แถวสั้น/ขาด URD/ขาด FS/ขาด canonical header-separator (`m-01`), คู่ `(URD, FS)` ใน `spec.md` vs Section 12 ไม่ตรงกัน, หรือ `tasks.json` ขาด coverage ของ `FS` | exit `0` (รายงานเดี่ยวถูกต้อง) | exit `1` พร้อม `spec.md:<line>` หรือคู่/รหัสที่ขาด |

- **กฎความเข้ากันได้ของ `INT-002` (`SEC-M3` & `B-01-R`):** `check_intent_to_spec` ตรวจแถวในตารางประกาศของ `intent.md` และ bullet declarations (`-`/`*`/`+`, รวมถึง comma-separated) อย่างเข้มงวด พร้อมดึง visible `URD-[0-9]{3,}` ทุกตัวแบบ additive (รวมหลัง comments และ inline-code `` `<!--` ``) เพื่อให้ `- **URD-001** ...` / `- **URD-002** ...` ของ `INT-002` คงผ่าน exit `0` และไม่เกิด Reject-to-Accept regression บน visible URD ที่ขาด mapping

### A2.3 กติกา Diagnostic Privacy (C5) และ Mixed Validity (C6)
- ข้อความ error สำหรับแถวเสียใน `intent.md`, `spec.md` และ `test-report.md` Section 12 แสดงเฉพาะชื่อ artifact (`intent.md`, `spec.md` หรือ `test-report.md`), เลขบรรทัดแบบ 1-based, คำอธิบายกติกาคงที่ และรหัส ID ที่ผ่านการตรวจสอบแล้วเท่านั้น ห้าม echo เนื้อหาแถวดิบ คอลัมน์ที่ 3 ค่าสถานะที่ไม่รู้จัก หรือ token คอลัมน์ 4 ที่ไม่ถูกต้องออกสู่ `stdout`, `stderr`, บันทึก CI หรือ digest
- แถวสั้น, ขาด `FS`, ขาด `URD`, header/separator spoof กลางตาราง, และคอลัมน์ 4 ผิดรูปต้องถูกปฏิเสธตรงแถวที่ผิดทั้งในโหมดแทนแถวเดิมและโหมดเพิ่มแถวต่อจากแถวที่ถูกต้อง โดยไม่พึ่งพาการล้มจาก mapping ปลายทาง

### A2.4 ตาราง Rule-to-Test, ประวัติ Git และ Pre-Commit Fingerprints (`SEC-M5`, `m-02`)
| กติกา A2 / ข้อเท็จจริง | แหล่งที่มาใน Git (ตรวจบน `v0.8.0`) | Positive Oracle (`tests/test_work_item_validator.py`) | Negative Oracle (`tests/test_work_item_validator.py`) | ผลบนสาขาพัฒนา (`pending_post_commit_sha_binding`) |
| :--- | :--- | :--- | :--- | :--- |
| Status normalization & row completeness (`SEC-M1`) | `851a3f7` (`Gap`), `5ae1169` (`Covered`), `16db38c` (A1.3 loop) | `test_positive_controls_both_pilots_four_digit_and_mixed_case_covered` | `test_c1_sec_m1_status_normalization_across_both_clis` | ผ่าน (`40/40`; Report `0` on Partial, `1/1` on Gap/unknown/empty) |
| Visible canonical test definitions (`SEC-M2`) | `16db38c` (`scripts/qa_report.py`) | `test_c2_sec_m2_hidden_definitions_are_rejected_for_covered_and_partial` & `test_b01r2_*` (`even_2_backslashes_genuine_comment`) | `test_c2_sec_m2_*` & `test_adversarial_parser_bypasses_from_security_audit` | ผ่าน (`1/1` on hidden `Covered`/`Partial`/adversarial fence+heading, `0/0` & `0/1` on visible) |
| Intent URD cells, comment/inline-code/boundary continuity, escaped markers, `INT-002` bullets & FS-001 monotonicity (`SEC-M3`, `B-01`, `B-01-R`, `B-01-R2`, `R4-SEC-M1`, `m-05`) | `5ae1169` (`check_intent_to_spec`), `16db38c` (`parse_spec_urd_fs_pairs`) | `test_positive_controls_*`, `test_b01r_*` (`INT-002` + `` `<!--` ``) & `test_b01r2_*` (even `\\<!--` & 1,000-URD linear bullet scaling) | `test_c3_*`, `test_b01_*`, `test_b01r_*`, `test_r4_*`, `test_b01r2_*` (150-case `Random(20261214)` property diff; differential `32/32` visible + `1` `SEC-M2` control) | ผ่าน (Work-item `1` with `intent.md:<line>` / `URD-003`, Report `0`/`1`, differential `32/32` 0 regressions, `K=4000` bullet `1.499 ms`) *(16/16 และ 32/32 เป็นผลรอบ 5 ก่อนแก้ `B-01-R3` ยังไม่ได้รันซ้ำ)* |
| Multiline inline-code spans (`B-01-R3`) | `16db38c` (`qa_report.py`) | `test_b01r3_*` (mapped `URD-002` ใน span ข้ามบรรทัด, hidden controls) | `test_b01r3_*` (single/double backtick, mirror pairing, `SEC-M2` definition rows, FS ใน `spec.md`, 200-case `Random(2026121406)`, scaling ratio) | ผ่าน on `.worktrees/PLAN-017`; `pending_post_commit_sha_binding` |
| Table state, canonical Header+Separator & strict col-4 TC IDs (`M-01`, `M-02`, `M-03`, `m-01`) | `16db38c` (`qa_report.py`), `5ae1169` (`validate_work_item.py`) | `test_positive_controls_both_pilots_four_digit_and_mixed_case_covered` & `test_m01_header_recognition_by_table_state_and_position` (metadata table control) | `test_m01_*`, `test_m02_*`, `test_m03_*`, `test_m01_minor_*` | ผ่าน (`1/1` both CLIs for S12 `M-01`/`M-02`/`M-03`, `0/1` for intent/spec `M-01`/`M-02`/`m-01`, 0 leaks) |
| Safe diagnostics & mixed validity (`C5`, `C6`) | `5ae1169` (line 103 interpolation), `851a3f7`/`16db38c` | `test_c5_c6_diagnostic_privacy_and_mixed_validity_matrix` (unchanged control `0/0`) | `test_c5_c6_diagnostic_privacy_and_mixed_validity_matrix` (6 replace/append cases + privacy marker) & `test_adversarial_parser_bypasses_from_security_audit` | ผ่าน (`1/1` at exact row line, duplicate Section 12 & sparse separators rejected, 0 leaks) |
| Git attribution, SHA-256 fingerprints & deferred scope (`SEC-M5`, `m-02`, `m-03`) | `851a3f7`, `5ae1169`, `16db38c`, `7ad1d8a`, `dae31ae` | A2.1–A2.4 อ้าง commit จริง + Pre-commit SHA-256, frozen trace snapshot `2026-12-14 10:08 +0700`, และคง A1.4 deferrals | Mutation suite รอบ 5 `16/16` KILLED บนโค้ดก่อนแก้ `B-01-R3` ยังไม่ได้รันซ้ำ; mutants รอบ 6 `3/3` KILLED (`M-C1`–`M-C6`, `M-B01`, `M-M01`–`M-M03`, `M-m01`, `M-B01R-1`, `M-B01R-2`, `M-R4-SEC-M1`, `M-B01R2-1`, `M-B01R2-2`) & differential `32/32` (0 Reject-to-Accept) | ผ่าน on `.worktrees/PLAN-017` (`40/40` + full suite `409` tests OK, `skipped=4`); `pending_post_commit_sha_binding` |

### A2.5 ผล Addendum 1 หลัง Round 7

ตาราง A2.4 เป็นประวัติรอบก่อน ใช้ผลด้านล่างสำหรับ candidate ปัจจุบัน ฐาน 84f8e437 ผูกกับ commit `993348836f3d23b0a66f27b0956b7499f0dc8367` แล้ว (`m-02`) ดู [บันทึกการส่งมอบ](../../docs/handoff/plan-017-handoff.md) ข้อความ `pending_post_commit_sha_binding` ใน A2.4 เป็นสถานะของรอบก่อน

| เงื่อนไข | คู่ควบคุมและผลลบ | Oracle |
|---|---|---|
| V1–V4 | ตัวอย่างที่ปิดครบและบรรทัดปกติผ่าน รหัสที่ไม่ map หรือขอบเขตกำกวมถูกปฏิเสธใน profile ที่เกี่ยวข้อง | test_profiles |
| V5–V7 | คงรายงานจริง ปฏิเสธแถวผิดโครงสร้างหรือ TC ที่มีนิยามซ่อนเท่านั้น | test_profiles และ test_hidden_definition |
| V8 | เปรียบเทียบ 128, 256, 512, 1024 และเปลี่ยนกลับให้ทำงานซ้ำทีละจุด | test_work_growth และผล mutation ใน [Review](../../docs/plans/plan-017-review.md) |

SHA-256 (ตรงกับ commit ที่ผูก)

- `scripts/qa_report.py` · `310196bedb934ba1a2c9eb3866ec6bddab2458345076bc8cd0c00b37362a3b6a`
- `scripts/validate-contracts.py` · `dd779a72949977689679b0220841d5e84d6a4c1288f009a5db8fff33cbb8421d`
- `scripts/validate_work_item.py` · `304215386806eed086811eb55395b2a1dac2b13203f01b64b25e13a5695bb6ca`
- `tests/test_work_item_validator.py` · `02a86bb625e4ab786a9bf4925c15f6b766d9fecbd191d7530e62bbb378a90a65`
- `tests/test_visibility_contract.py` · `89a70644f5ae9b92435774e206e3e0f2809849d63ced6bdbec63cf3cafcb371d`
- `docs/handoff/plan-017-trace.md` · `936cea60c121b8d25e92418118c43495d393ad6a7b14ad73a805ae39d64625be`
- `work/INT-001/test-report.md` · `f6a9930441f848650ec915cb734416d1d1e6e0de5f33008017eb197cf391fb67`
- `tests/test_phase3_harness.py` · `1d70e17befa9f942e9778b855ff6ffdfc2a368d994ae302b5cfaee01959e86b0`
- `work/INT-001/REVIEW.md` · `89e5085e108ad16aa892c75f12b01ddb65d58b7c72d272bb389db389ae286409`
