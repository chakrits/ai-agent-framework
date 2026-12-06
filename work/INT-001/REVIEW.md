---
review_id: REV-001
pr_ref: https://github.com/chakrits/ai-agent-framework/pull/17
spec_ref: SPEC-001
verdict: blocked_security
---

# Code & Security Review Report (`INT-001`)

> **รอบ 8** (independent re-review ก่อน Gate 3, บันทึกปัจจุบัน) · code review 2026-11-27 18:31:38 +07 · บันทึกผล security audit 2026-11-27 18:41:51 +07 · **Verdict: `blocked_security`**
> **Reviewed commit:** `7ad1d8a74a44af9c571a1d679ea91ea5852de5f0` (PR #17) บนฐาน `main` `f80092e6a9a40e83de2bd06d4d6232ec4ae3deae`
> **เหตุที่ block:** SEC-B1 (High) จาก `security-audit-agent` ยังเปิดอยู่ finding นี้ **มีมาก่อน `INT-001`** และไม่ได้เกิดจาก PR #17 แต่กติกาให้ Critical/High ที่เปิดอยู่ block Gate 3 และไม่ waive อัตโนมัติ รายละเอียดถูกงดไว้รอ Maintainer ตัดสินเรื่องการเปิดเผย รายงาน security audit ฉบับเต็มเก็บไว้นอก repository สาธารณะรอ Maintainer
> **แม้ SEC-B1 ได้รับการจัดการแล้ว** ผลยังเป็นอย่างน้อย `changes_requested` เพราะ M-04 (ข้อความใน Addendum A1 ไม่ตรงพฤติกรรมจริง) การประเมินเบื้องต้นของรอบนี้ก่อนได้ผล security audit คือ `approved_for_human_gate` และถูกแทนที่แล้ว
> Verdict ผูกกับ revision ข้างต้น การแก้ใด ๆ ต้อง review และตรวจ security ใหม่ที่ SHA ใหม่ ยกเว้นการ commit เฉพาะ `REVIEW.md` ฉบับนี้ ซึ่งไม่เปลี่ยนฐานของ verdict

## Review Scope & Traceability Check
- **Intent / Spec:** `INT-001` / `SPEC-001` + Addendum A1 ([intent.md](intent.md), [spec.md](spec.md), [plan.md](plan.md)) · **Tasks:** `TASK-001`, `TASK-002` ([tasks.json](tasks.json))
- **Diff ของ PR #17:** 5 ไฟล์ใน `work/INT-001/` เท่านั้น (`REVIEW.md`, `change-digest.md`, `plan.md`, `spec.md`, `tasks.json`; +231 / -14) ไม่มีโค้ด, test หรือ CI อ่าน diff และ probe ก่อนอ่าน `change-digest.md`
- **Implementation:** อยู่บน `main` แล้ว (pilot [PR #2](https://github.com/chakrits/ai-agent-framework/pull/2) head `16db38c533a7acc57d34c5c6c68d290d92c42d52`, merge `eca7f22`)
- **CI ของ revision นี้:** [run 45988661267](https://github.com/chakrits/ai-agent-framework/actions/runs/45988661267) `pull_request`, head `7ad1d8a`, **ผ่าน 6/6 jobs** runner checkout merge commit `5585084` ซึ่ง tree (`f1410787a484b651c512194cd1ead557434bee3c`) ตรงกับ tree ของ head
- **โค้ดบน `main` เปลี่ยนหลัง `3f082dc`:** `validate_work_item.py`, `qa_report.py`, `validate-contracts.py`, `tests/test_work_item_validator.py`, `docs/contracts/`, `docs/templates/` และ `AGENTS.md` **ไม่มี diff** ข้ออ้างของ A1 เรื่องพฤติกรรมจึงใช้กับ `7ad1d8a` ได้ สิ่งที่เปลี่ยนและเกี่ยวข้องคือ `.github/workflows/validate.yml` (PLAN-009: ตรวจรูปแบบ digest ด้วย `--digest-file` และรัน FastAPI endpoint test) ส่วนจำนวน test เพิ่มจาก 252 เป็น 253 สอดคล้องกับ `tests/test_trace.py` ที่เพิ่มใน PLAN-009

### สถานะ finding ของรอบ 7
| Finding | สถานะรอบ 8 | หลักฐาน |
| :--- | :--- | :--- |
| Blocker เดิม (Pilot PR/CI evidence) | **ปิด** | ตรวจซ้ำด้วย `gh`: run 44987700139 (`16db38c`) = failure ที่ Windows 2 jobs, run 45005508352 และ 45977410340 = success, run 45988661267 (`7ad1d8a`) ผ่าน 6/6 |
| M-01 spec drift | **ปิดบางส่วน** (ส่วนที่เหลือคือ M-04) | กติกาที่เพิ่ม, module, rollback และ plan ถูกบันทึกใน A1 พร้อมบันทึกอนุมัติ Gate 2 แล้ว แต่ข้อความ A1.2–A1.4 บางข้อไม่ตรงพฤติกรรมจริง |
| M-02 PR #2 merge ขณะ CI แดง | **เปิด** รอ Human ตัดสิน | job สุดท้ายจบ `05:05:04Z`, merge `05:05:50Z`, PR #2 มี 0 review, `REVIEW.md` ใน `eca7f22` เป็น `changes_requested` มี Blocker และ Gate 3 `Pending` |
| m-01 gate status ใน intent | **ปิด** โดยคำตัดสิน A1.5(1) | ไม่มี URD/FS/TC รองรับจริง `intent.md` คงข้อความเดิมตามคำตัดสิน; probe draft/`Pending` ยัง exit 0 |
| m-02 กรณีที่ exit 0 | **เปิด** (รับเป็น limitation) | probe ทั้ง 4 แถวของ A1.4 ได้ exit 0 |
| m-03 TC ปลอมใน Section 8 | **เปิด** (รับเป็น limitation) | `TC-HC-998` ใน `Test Case IDs` ของ Section 8 ผ่านทั้งสองตัวตรวจ |
| m-04 evidence / tests / trace | **ปิดบางส่วน** | `tasks.json` อัปเดตและ `TASK-002` รวมคำสั่ง contract แล้ว (รันซ้ำที่ `3f082dc` ได้ผลตามที่บันทึก) แต่ stamp ยังเป็น `3f082dc` (โค้ดตรงกับ head) และยังไม่พบ automated test ของ `TC-BVA-002`, `TC-EP-001`, `TC-SEC-001`, `TC-PERF-001` ส่วน trace แยกเป็น M-03 |
| m-05 traceback | **เปิด** (รับเป็น limitation) | ยืนยันได้และกว้างกว่าที่เขียน (M-04, SEC-m5) |
| m-06 ไม่ `resolve()` | **เปิด** (คง NFR) | ไม่มี `resolve()` ใน validator (ดู SEC-m2) |
| m-07 digest | **ปิด** (มีข้อใหม่ m-13) | ตารางมี `qa_report.py` / `validate-contracts.py` และระบุข้อจำกัดแล้ว |
| m-08 risk tier | **ปิดบางส่วน** | A1.5(3) อนุมัติยกเป็น `high` และ A1.6 อ้างส่วน `PLAN-007` แล้ว แต่ `intent.md`, `work/index.yaml` และ PR body ยังเป็น `medium` ไม่พบ PR ของ change แยก ทั้งนี้ `new_feature` เป็น High-Risk ตาม [constitution §1](../../docs/operating-model/constitution.md) อยู่แล้ว |

## Spec Compliance & Architectural Drift
- [ ] `FS-001` / `FS-002` ตรงกับ IPO Matrix ที่ปรับด้วย A1.2 ในกรณีปกติ แต่มีรูปแบบ input ที่ผ่านทั้งที่ควรถูกปฏิเสธ (SEC-M1 ถึง SEC-M3)
- [ ] CLI และ stdlib: ใช้ stdlib เท่านั้น (`BR-001`) ผ่าน แต่ `BR-002` (exit `0` เฉพาะเมื่อ traceability ครบ) ไม่เป็นจริงในบางกรณี (SEC-M1 ถึง SEC-M3)
- [ ] ยังมีข้อความใน spec ที่ไม่ตรงพฤติกรรม (M-04)
- [ ] การแก้ข้อความหลังอนุมัติไม่มีบันทึกใน `spec.md` (m-10)
- [ ] `AGENTS.md` §4 ระบุว่าการตรวจ digest "Neither is wired into CI/hooks yet" แต่ CI รัน `--digest-file` แล้ว (m-15, นอก scope `INT-001`)

### ตรวจ Addendum A1 กับโค้ด (probe บนสำเนาชั่วคราว)
| ข้อ | ผล |
| :--- | :--- |
| Header | "A1 ไม่เปลี่ยนโค้ด" และ "เข้า `main` ใน PR #2" ถูก ส่วน "เพิ่มระหว่างรีวิวรอบ 3–5" **ถูกบางส่วน**: `qa_report.py` และการแก้ `validate-contracts.py` เข้ามาใน `16db38c` จริง แต่กติกาบางส่วนของ A1.2 (ต้องมี Section 12, สถานะ `Covered`, `test_refs` ไม่ว่าง, การโยง TC/FS) มีอยู่แล้วใน `5ae1169` |
| A1.1 | **ถูก** ตรงกับ diff ของ PR #2 และ import ในโค้ด |
| A1.2 `FS-001` | **ไม่ถูกทั้งหมด**: กรณีปกติถูกปฏิเสธตามข้อความ แต่ "ทุก URD ใน intent ต้องจับคู่" ไม่เป็นจริงกับ ID บางรูปแบบ (SEC-M3) |
| A1.2 `FS-002` | **ไม่ถูกทั้งหมด**: ข้อความเรื่องทุกแถวข้อมูลต้องมีสถานะ `Covered` และนิยาม test case ไม่เป็นจริงกับเนื้อหาบางรูปแบบ (SEC-M1, SEC-M2) |
| A1.3 ประโยคแรก | **ไม่ครบ**: ไม่ได้บอกว่ามีรูปแบบค่าสถานะที่ทำให้แถวข้ามการตรวจของ gate |
| A1.3 "ปฏิเสธ `Gap`" | **กว้างเกินจริง**: `validate-contracts.py` ปฏิเสธเฉพาะบางรูปแบบการเขียน กติกานี้มีมาตั้งแต่ `851a3f7` |
| A1.4 | แถวที่ระบุ **ถูก** แต่ **ไม่ครบ**: input เสียที่ทำให้ traceback มีมากกว่าที่เขียนและเกิดกับทั้งสองตัวตรวจ, มีรูปแบบ task ที่ผิดซึ่งถูกรับโดยไม่แจ้ง และไม่ได้กล่าวถึงกรณีใน SEC-M1 ถึง SEC-M3 |
| A1.5 | (1), (2) ตรงกับโค้ด (3) ยังไม่ได้ดำเนินการ (m-08) (4) ไม่พบ follow-up ที่บันทึกไว้ (m-11) |
| A1.6 | **ถูกในสาระ**: ลบ `qa_report.py` แล้วทั้งสองสคริปต์ `ModuleNotFoundError`; DoD และ PR/MR template (GitHub, GitLab) ใช้ `--require-digest`; CI ใช้ `--digest-file`; dry-run ถอด (ก)–(ค) แล้ว `--check-defaults` และ `--digest-file` ผ่าน ชุด test ได้ `failures=13, errors=2` ซึ่งเป็นส่วน "ปรับ tests" ที่ A1.6 ระบุ ข้อสังเกต: เหตุผลข้อแรกกล่าวถึงผู้ import เพียง `validate-contracts.py` แต่ `validate_work_item.py` import ด้วย (ขั้นตอน (ค) ครอบคลุมแล้ว) |
| A1 Approval | ตรวจต้นฉบับข้อความในแชทไม่ได้ และประโยค `PLAN-009` ถูกแก้หลังอนุมัติ (m-10) |
| plan.md A1 | รายการไฟล์และคำสั่ง **ถูก**; ชื่อ test ทั้ง 4 มีจริงและสองข้อที่ระบุเรียกทั้งสองตัวตรวจจริง **ไม่ครบ**: ไม่มี `test_cli_requires_each_urd_in_canonical_mapping` (กติกา mapping ของรอบ 3) และหัวข้อ "Regression tests ของกติกาที่เพิ่ม" ไม่ได้บอกว่าบางกติกาไม่มี test (m-12) ส่วน `target_files` ใน `tasks.json` ยังไม่มี `qa_report.py` และ `validate-contracts.py` |

## Verification Evidence (Tests & Linters)
รันเองบน macOS, **Python 3.14.10** (อยู่นอก CI matrix 3.10/3.12) ใน clone ชั่วคราวที่ `7ad1d8a` (ก่อนแก้ไฟล์นี้) โดย `SDLC_TRACE_DIR` เป็น temp directory

| Command | Observed Result |
| :--- | :--- |
| `python3 scripts/doctor.py` | exit 0 |
| `python3 scripts/sync-adapters.py --check` | `Adapter parity check PASSED` |
| `python3 scripts/validate-context-budget.py` | `Context budget check PASSED` |
| `python3 scripts/validate-contracts.py --check-defaults` | `Contract validation PASSED` |
| `python3 scripts/validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md` | `Contract validation PASSED` |
| `python3 scripts/validate_work_item.py work/INT-001 --require-review --require-digest` | `Work item validation PASSED` |
| `python3 scripts/validate_work_item.py --digest-file work/INT-001/change-digest.md` | `Work item validation PASSED` |
| `python3 evals/run_evals.py --mode contract` และ `python3 evals/run_evals.py` | `10/10 cases` ทั้งสองคำสั่ง |
| `python3 -m unittest tests/test_work_item_validator.py -v` | รัน 25: ผ่าน 25, fail 0, skip 0 |
| `python3 -m unittest discover -s tests -v` | รัน 253: ผ่าน 250, fail 0, skip 3 (Windows launcher 2, FastAPI 1) |
| `git diff --check f80092e 7ad1d8a` | exit 0 |

**หลังได้ผล security audit:** ผู้ review ทำซ้ำบนสำเนาชั่วคราวของ `7ad1d8a` และยืนยันได้ว่า SEC-B1, SEC-M4 และกรณีตัวแทนของ SEC-M1, SEC-M2, SEC-M3 เกิดจริง (control ถูกปฏิเสธตามปกติ)

**หลังแก้ไฟล์นี้ครั้งสุดท้าย (ใน worktree):** `validate_work_item.py work/INT-001 --require-review --require-digest` ผ่าน, `validate-contracts.py --check-defaults` ผ่าน, `sync-adapters.py --check` ผ่าน, `validate-context-budget.py` ผ่าน, eval contract `10/10`, `unittest discover -s tests` รัน 253: ผ่าน 250, fail 0, skip 3, `git diff --check` exit 0 และ `git status` แสดงเฉพาะ `REVIEW.md`

**CI (อ่าน log ทั้ง 6 jobs):** ทุก job ได้ `Ran 253 tests` / `OK (skipped=3)`, eval `10/10`, test ของ `test_work_item_validator` เป็น `ok` 25 ข้อ, ขั้น digest พิมพ์ `PASSED` สำหรับ `INT-001` และขั้น FastAPI endpoint รัน 1 test ผ่าน ที่ skip: Ubuntu/macOS = Windows launcher 2 + FastAPI 1; Windows = symlink 1 + TZ 1 + FastAPI 1 (FastAPI ที่ skip ในชุดหลักถูกรันในขั้นแยก)

**Probe ตาม test report:** `TC-HC-001` exit 0; `TC-NEG-001`–`003` และ `TC-BVA-001`/`002` exit 1 พร้อมสาเหตุ; `TC-EP-001` ID ใหม่ที่ถูกรูปแบบ (`URD-1000`) และไม่มี mapping exit 1 ส่วน `URD-1`/`FS-abc` ถูกเมิน; `TC-SEC-001` shell syntax ไม่สร้างไฟล์; `TC-PERF-001` 28.6–29.6 ms ต่อรอบ (5 รอบ)

## Test Oracle Integrity Check
- [x] `test-report.md` SHA-256 `f6a9930441f848650ec915cb734416d1d1e6e0de5f33008017eb197cf391fb67` ตรงกับรอบ 7 และมี commit เดียวใน history (`5ae1169`)
- [x] `tests/test_work_item_validator.py`: `5ae1169..16db38c` บรรทัดที่ถูกลบเป็น comment 2 บรรทัด, `eca7f22..7ad1d8a` ไม่มีบรรทัดถูกลบ
- [x] PR #17 ไม่แก้ test หรือ oracle
- [ ] **ความเพียงพอ (m-12):** mutation บนสำเนาชั่วคราวแล้วรันทั้งชุด พบกติกา 7 ข้อของ `validate_work_item.py` ที่ปิดทีละข้อแล้ว test ยังผ่าน ได้แก่ spec ไม่มี FS, ไม่มี Section 12, แถวไม่มี URD, **สถานะต้องเป็น `Covered`** (ความต่างที่ตั้งใจใน A1.3), Section 12 ไม่มี FS, `spec_fs ⊆ task_fs`, `spec_fs ⊆ report_fs` และเมื่อปิดสองข้อสุดท้ายซึ่งเป็นกติกาหลักของ `FS-002` **พร้อมกัน** ชุด test ยังผ่าน ไม่ใช่การลดความเข้มของ oracle (assertion ของ `FS-002` เป็นแบบนี้ตั้งแต่ `5ae1169`) และพฤติกรรมปัจจุบันยังถูกต้องตาม probe
- **ข้อจำกัดเดิม:** `test-report.md` เข้า history พร้อม implementation จึงพิสูจน์ไม่ได้ว่าเขียนก่อนโค้ด

## Security & OWASP Findings
ผลจาก `security-audit-agent` ที่ `7ad1d8a`: **`blocked_security`** · Blocker 1 · Major 5 · Minor 8 · ไม่พบ Critical และ audit ไม่พบ Critical/High ในโค้ดตรวจ traceability ของ `INT-001` เอง ผู้ code review พิจารณาแล้ว **เห็นด้วยกับระดับความรุนแรงของ SEC-B1 และ SEC-M1 ถึง SEC-M5**

| ID | ระดับ | สรุป | ผู้ review ยืนยันซ้ำ | อ้างอิงข้าม |
| :--- | :--- | :--- | :--- | :--- |
| SEC-B1 | **High (Blocker)** | การควบคุมความปลอดภัยของ repository อาจถูกทำให้ไม่ทำงานได้ (มีมาก่อน `INT-001`) details withheld pending maintainer decision | ใช่ | - |
| SEC-M4 | Medium (Major) | มาตรการคุ้มครองการเปลี่ยนแปลงไฟล์สำคัญครอบคลุมไม่ครบตามนโยบาย details withheld pending maintainer decision | ใช่ | - |
| SEC-M1 | Medium (Major) | ตัวตรวจให้ผลผ่านกับรายการที่ควรนับเป็นช่องว่าง | กรณีตัวแทน | M-04 |
| SEC-M2 | Medium (Major) | เนื้อหาที่ผู้อ่านไม่เห็นอาจถูกนับแทนเนื้อหาที่เห็น | กรณีตัวแทน | M-04 |
| SEC-M3 | Medium (Major) | requirement บางรายการอาจถูกข้ามโดยไม่แจ้ง ซึ่งเกิดโดยไม่ตั้งใจได้ ขัด `URD-001` / `BR-002` | กรณีตัวแทน | M-04 |
| SEC-M5 | Major (ความถูกต้องของ spec) | ข้อความความปลอดภัยใน A1.2–A1.4 ไม่ตรงพฤติกรรม | ใช่ | M-04 (รวม m-09 เดิม) |

**Minor จาก audit (สรุป):**
| ID | สรุป | อ้างอิงข้าม / การยืนยัน |
| :--- | :--- | :--- |
| SEC-m1 | ไม่มีเพดานขนาด input ใช้เวลาและหน่วยความจำสูงได้ | ไม่ได้ยืนยันซ้ำ |
| SEC-m2 | การจัดการ path ไม่จำกัดอยู่ใน work item | m-06; follow-up ควรครอบคลุม |
| SEC-m3 | ไม่ผูก identity ของ artifact และไม่บังคับ schema ครบ | ยืนยันเฉพาะส่วน identity |
| SEC-m4 | output ไม่ escape ค่าจากเอกสาร | ไม่ได้ยืนยันซ้ำ |
| SEC-m5 | input เสียจบด้วย traceback (ยัง fail-closed ในกรณีที่ audit ทดสอบ) | m-05, M-04 |
| SEC-m6 | การบังคับใช้และ CI hardening ยังไม่ครบ | m-15, M-02 |
| SEC-m7 | risk tier ที่อนุมัติเป็น `high` ยังไม่ถูกปรับ | m-08 |
| SEC-m8 | พฤติกรรมบางข้อไม่ตรง `intent.md` | m-01, SEC-M1 ถึง SEC-M3 |

ผลตรวจของ code review ที่ยังใช้ได้:
- [x] ใน `validate_work_item.py`, `qa_report.py`, `validate-contracts.py` ไม่พบ `subprocess`, `eval`, `exec`, การเขียนหรือลบไฟล์ และ probe `TC-SEC-001` ไม่มีการรันคำสั่ง
- [x] สแกนบรรทัดที่เพิ่มใน diff ของ PR #17 ไม่พบ secret หรือ personal path (ตรงกับผล audit)
- [ ] **มี High เปิดอยู่ (SEC-B1)**

## Findings Summary (Blocker / Major / Minor)
**Blocker 1 (SEC-B1) · Major 7 (M-02, M-03, M-04, SEC-M1, SEC-M2, SEC-M3, SEC-M4) · Minor ของ code review ที่เปิดหรือปิดบางส่วน 12 และ Minor จาก audit 8 (บางข้อซ้อนกัน) · ปิดในรอบนี้: Blocker เดิม, m-01, m-07 · ปิดบางส่วน: M-01** (SEC-M5 นับรวมใน M-04; m-09 ยกระดับเป็น M-04)

| Severity | Location | Finding | Required Action |
| :--- | :--- | :--- | :--- |
| **Blocker** SEC-B1 (High, มีมาก่อน `INT-001`) | details withheld | การควบคุมความปลอดภัยของ repository อาจถูกทำให้ไม่ทำงานได้ details withheld pending maintainer decision | แก้ใน change แยกแล้วตรวจ security ซ้ำ หรือ Human ให้ security sign-off รับความเสี่ยงอย่างชัดแจ้งโดยอ้าง finding นี้ |
| **Major** M-04 (เดิม m-09, รวม SEC-M5) | [spec.md](spec.md) A1 header / A1.2–A1.4, [plan.md](plan.md) A1 | ข้อความ as-built ไม่ตรงหรือไม่ครบตามตารางตรวจ A1 รวมข้อความเรื่องสิ่งที่ตัวตรวจปฏิเสธ รอบนี้ยกจาก Minor เพราะการ probe ตามผล audit พบว่า A1.2 ซึ่งรอบประเมินเบื้องต้นระบุว่าถูก ไม่เป็นจริงในบางกรณี | แก้โค้ดพร้อม regression test ใน change แยก หรือแก้ข้อความให้ตรงจริง แล้วอนุมัติแบบ Gate 2 และ review ใหม่ ข้อความที่แก้ต้องเป็นไปตามคำตัดสินเรื่องการเปิดเผยเดียวกับ audit คือระบุเพียงระดับผลกระทบจนกว่า Maintainer จะตัดสิน |
| **Major** SEC-M1, SEC-M2, SEC-M3 | validators | ผลผ่านเท็จของการตรวจ traceability (ดูตาราง Security) | แก้พร้อม regression test หรือ Human รับความเสี่ยงอย่างชัดแจ้ง |
| **Major** SEC-M4 | details withheld | มาตรการคุ้มครองการเปลี่ยนแปลงไฟล์สำคัญครอบคลุมไม่ครบ details withheld pending maintainer decision | แก้ใน change แยก หรือ Human รับความเสี่ยงเป็นลายลักษณ์อักษร |
| **Major** M-02 (Human ตัดสิน) | PR #2, [PLAN-006](../../docs/plans/plan-006-agy-hooks-fastapi-pilot-evals-docker.md) | PR #2 ถูก merge ขณะ Windows แดงและ review ยังไม่อนุมัติ แก้ด้วยโค้ดย้อนหลังไม่ได้ ruleset `protect-main` (สร้าง `2026-11-22T17:10:46+07:00` หลัง merge) ปัจจุบันบังคับ CI 6 jobs แต่ `required_approving_review_count` = 0 และ repository role หนึ่งมี bypass ผ่าน PR | ใน Gate 3 sign-off ระบุว่ารับหรือไม่รับโค้ดบน `main` แบบย้อนหลัง และไม่ใช้ `INT-001` เป็นหลักฐานปิด ROADMAP P9 |
| **Major** M-03 | [trace-summary.md](trace-summary.md) | High-Risk ต้องมี trace summary ที่ Gate 3 ไฟล์มีอยู่แต่ล้าสมัย: สร้าง `2026-11-21 18:57` มีเพียง 3 คำสั่ง ก่อน `16db38c` จึงไม่สะท้อนงานรอบ 3–8 รอบ 7 นับรวมใน m-04 รอบนี้ยกระดับเพราะเป็นข้อกำหนดของ constitution ไม่ถือเป็น Blocker เพราะไฟล์มีจริงจากเครื่องมือ export และ verification evidence สดมีจาก CI และการรันซ้ำ | export ใหม่ด้วย `sdlc_trace.py export` (แล้ว review ใหม่ตามเงื่อนไขในหัวรายงาน) หรือ Human ระบุใน sign-off ว่ารับของเดิมพร้อมเหตุผล |
| Minor m-02 | `check_spec_downstream`, `--require-review` | exit 0 ได้ในกรณีตาม A1.4 | follow-up |
| Minor m-03 | [qa_report.py](../../scripts/qa_report.py) | คอลัมน์ `Test Case IDs` ของ Section 8 นับเป็นนิยาม | follow-up พร้อม regression test |
| Minor m-04 (บางส่วน) | [tasks.json](tasks.json), tests | ยังขาด automated test ของ 4 TC และ evidence stamp อ้าง `3f082dc` | เพิ่ม test ใน follow-up |
| Minor m-05 | validators | traceback กับ input เสีย | follow-up ให้ครอบคลุมกรณีใน M-04 / SEC-m5 |
| Minor m-06 | `validate_work_item_dir` | ไม่ตรง Spec NFR (รับใน A1.5) | follow-up |
| Minor m-08 (บางส่วน) | [intent.md](intent.md), `work/index.yaml` | `risk_tier` ยัง `medium` | ทำ change แยกตาม A1.5(3) |
| Minor m-10 (ใหม่) | [spec.md](spec.md) A1.6 / Gate 2 Approval (A1) | ประโยค `PLAN-009` ถูกแก้หลังอนุมัติ มีบันทึกใน PR body แต่ไม่มีใน `spec.md` และ header ยังระบุว่าตรวจที่ `3f082dc` ขณะที่ PR #14 merge เวลา `10:48:38Z` (17:48 +07) หลังเวลาบันทึกอนุมัติ 17:35 ตัวข้อเท็จจริงใหม่ถูกต้อง แต่ดูข้อความก่อนแก้จาก history ของ PR ไม่ได้ | Human ยืนยันการแก้ใน sign-off |
| Minor m-11 (ใหม่) | A1.5(2), (4) | ระบุว่าเปิด follow-up สำหรับ m-02, m-03, m-05, m-06 แต่ไม่พบใน open issues, `ROADMAP.md` หรือ `docs/plans/` (พบเพียงใน PR body และ artifacts ของงานนี้) | เปิดรายการติดตามก่อนหรือพร้อม closeout |
| Minor m-12 (ใหม่) | [tests/test_work_item_validator.py](../../tests/test_work_item_validator.py) | กติกา 7 ข้อไม่มี test ที่จับการถอดออกได้ รวมกติกาหลักของ `FS-002` | เพิ่ม test ที่ assert ข้อความเฉพาะของแต่ละกติกา |
| Minor m-13 (ใหม่) | [change-digest.md](change-digest.md) §2, §5 และ PR body | เมื่อบันทึกรอบ 8 แล้ว §5 ที่ว่า verdict เป็น `changes_requested` และอ้างเพียงรอบ 7 ล้าสมัย; §5 ไม่มียอด pass/fail/skip; §2 ที่ว่า tests "พิสูจน์ว่าจับกรณีรหัสหาย/โยงผิดได้จริง" กว้างกว่าผล m-12 | implementer อัปเดต §5 และ PR body |
| Minor m-14 (ใหม่) | PR #17 body | Constitution ระบุ `Related to #ID` เป็นหลักฐาน Gate 3 แต่ไม่มี และไม่พบ issue ของ `INT-001` ที่เปิดอยู่ | เพิ่มการอ้างอิง หรือ Human ยกเว้นใน sign-off |
| Minor m-15 (ใหม่, นอก scope) | `AGENTS.md` §4 | ข้อความว่าการตรวจ digest ยังไม่อยู่ใน CI ล้าสมัยหลัง PLAN-009 | แก้ใน Framework Change แยก |

### เทียบกับเงื่อนไข block
| เงื่อนไข ([review-gate schema](../../docs/contracts/review-gate.schema.yaml) และ role rule) | ผล |
| :--- | :--- |
| Blocker หรือ Critical/High เปิดอยู่ | **เข้าเงื่อนไข**: SEC-B1 |
| Oracle ถูกลดความเข้มโดยไม่อนุมัติใหม่ | ไม่พบ (m-12 เป็นความครอบคลุมที่ขาด) |
| Verification ขาด, เก่า หรือถูก skip | ไม่เข้า: CI ของ head และการรันซ้ำสด ส่วน trace ล้าสมัยจัดเป็น M-03 |
| Business logic เปลี่ยนโดยไม่อัปเดต spec/intent (role: unaddressed spec drift) | **เข้าเงื่อนไข**: A1 อัปเดตแล้วแต่ยังไม่ตรงพฤติกรรม (M-04) |

### เงื่อนไขก่อน Gate 3 Sign-Off
1. SEC-B1: ตัดสินเรื่องการเปิดเผย แล้วแก้และตรวจซ้ำ หรือให้ security sign-off รับความเสี่ยงอย่างชัดแจ้ง
2. M-04 และ SEC-M1 ถึง SEC-M3: แก้ หรือปรับข้อความและรับความเสี่ยงโดยอนุมัติแบบ Gate 2
3. SEC-M4: แก้ หรือรับความเสี่ยงเป็นลายลักษณ์อักษร
4. ตัดสิน M-02
5. M-03: export trace ใหม่ หรือรับของเดิมอย่างชัดเจน
6. จัดการ m-14, m-08, m-10, m-13 หรือบันทึกว่ารับไว้
7. review ใหม่ที่ SHA ใหม่พร้อม CI ผ่าน

### สิ่งที่ยังตรวจยืนยันไม่ได้
- ข้อความอนุมัติ Gate 1, Gate 2 และ Gate 2 (A1) ต้นฉบับในแชท และข้อความ `spec.md` ก่อนแก้ประโยค `PLAN-009`
- Finding ของ audit ที่ไม่ได้ทำซ้ำ (SEC-m1, SEC-m4 และบางส่วนของข้ออื่น) และขอบเขตที่ audit ระบุว่าไม่ได้ทดสอบ รวมถึงการแสดงผล Markdown จริง
- ความตรงของ `trace-summary.md` กับ raw trace และไม่ได้ export ใหม่
- การรันเองบน Windows/Linux และ Python 3.10/3.12 (อาศัย CI), FastAPI ในเครื่อง, Docker, live agent evals
- พฤติกรรม Windows ของ pilot revision ในขั้นตอนที่ถูก `skipped` และการมี branch protection อื่นก่อน `protect-main`
- คำสั่งอ่านอย่างเดียวชุดแรกของรอบนี้ (`git`, `gh`, `cat`) รันก่อนตั้ง `SDLC_TRACE_DIR`

## Council Pressure-Test
- **Lenses Used:** Contrarian, Outsider, Executor (single-model)
- **Preserved Dissent (ฝั่งไม่ควร block):** "PR #17 แก้เฉพาะเอกสาร และ SEC-B1 มีมาก่อน `INT-001` การ block ที่ `INT-001` ทำให้บันทึก A1 และผลรีวิวเข้า `main` ช้าลงโดยไม่ลดความเสี่ยงที่มีอยู่แล้ว ควรแยกไปจัดการต่างหาก" ผู้ review ไม่รับเป็นเหตุเปลี่ยน verdict เพราะกติกาไม่ยกเว้น High ที่มีมาก่อน การแยกจัดการหรือรับความเสี่ยงเป็นอำนาจของ Human
- **Dissent จากการประเมินเบื้องต้น (Contrarian, ตัดรายละเอียดวิธีออก):** ไม่ควรเป็น `approved_for_human_gate` เพราะ gate ที่ A1 รับรองยังมีช่องว่าง, กติกาหลักของ `FS-002` ถอดออกทั้งคู่แล้ว test ยังเขียว และหลักฐาน High-Risk ยังไม่ครบ ผล audit สนับสนุนข้อโต้แย้งนี้
- **Outsider:** `blocked_security` อาจถูกอ่านว่า PR นี้สร้างช่องโหว่ ซึ่งไม่ใช่ ต้องระบุว่า SEC-B1 มีมาก่อน
- **Blind-Spot Check:** การประเมินเบื้องต้นตรวจว่าตัวตรวจปฏิเสธกรณีที่ A1 ระบุ แต่ตรวจรูปแบบ input ที่เลี่ยงกติกาและมาตรการคุ้มครองรอบ ๆ ไม่พอ และ CI รัน `validate-contracts.py` โดยตรงเฉพาะ `--check-defaults`
- **Verdict & One Next Step:** `blocked_security` · Maintainer ตัดสินวิธีเปิดเผยและจัดการ SEC-B1

## Gate 3 Human Sign-Off
- **Reviewer:** `[Human Maintainer]`
- **Decision:** `Pending` — verdict เป็น `blocked_security`; รอการจัดการ SEC-B1 และ M-04 แล้ว review ใหม่ ส่วน M-02 / M-03 รอคำตัดสิน
- **Timestamp:** Pending human decision.

---

## Review History
รายงานรอบก่อนหน้า: [รอบแรก](../../docs/plans/PLAN-006-REVIEW-VERDICT.md) · [รอบ 2](../../docs/plans/PLAN-006-REVIEW-ROUND-2.md) · [รอบ 3](../../docs/plans/PLAN-006-REVIEW-ROUND-3.md) · [รอบ 4](../../docs/plans/PLAN-006-REVIEW-ROUND-4.md) · [รอบ 5](../../docs/plans/PLAN-006-REVIEW-ROUND-5.md) · [รอบ 6](../../docs/plans/PLAN-006-REVIEW-ROUND-6.md)

ถัดไปคือรายงานรอบ 7 เก็บตามเดิม (ลดระดับ heading; frontmatter เดิม `pr_ref` = PR #2, `verdict: changes_requested`) แล้วตามด้วยฉบับก่อนรอบ 7

### Round 7 record (previous `REVIEW.md`, reviewed `3f082dc`)

> **รอบ 7** (independent re-review ก่อน Gate 3) · 2026-11-27 17:26:17 +07 · **Verdict: `changes_requested`**
> **Reviewed commit:** `3f082dcb717f1a32aa3644f7272262965b2ef4da` (`main`)
> Blocker เดิมปิดแล้วสำหรับ revision นี้ แต่ยังมี spec drift (M-01) ที่ block Gate 3 และมีข้อเบี่ยงเบนด้าน process (M-02) ที่ Human ต้องตัดสิน

#### Review Scope & Traceability Check
- **Intent / Spec:** `INT-001` / `SPEC-001` ([intent.md](intent.md), [spec.md](spec.md)) · **Tasks:** `TASK-001`, `TASK-002` ([tasks.json](tasks.json))
- **ขอบเขต:** `scripts/validate_work_item.py`, `scripts/qa_report.py`, ส่วนตรวจ test report ใน `scripts/validate-contracts.py`, `tests/test_work_item_validator.py` และ artifacts ใน `work/INT-001/` ที่ revision ข้างต้น (อ่าน `change-digest.md` หลังสรุป finding แล้ว)
- **Pilot revision:** [PR #2](https://github.com/chakrits/ai-agent-framework/pull/2) head `16db38c533a7acc57d34c5c6c68d290d92c42d52`, merge `eca7f225c66ecde7e1eaa84ce0b99c1a2453b656` (tree เดียวกัน `8078a31c7dabeaef2d540bc86abb82bd9e5f7ae8`), merge เมื่อ `2026-11-22T05:05:50Z`
  - CI [run 44987700139](https://github.com/chakrits/ai-agent-framework/actions/runs/44987700139) = **failure**: Ubuntu และ macOS 4 jobs ผ่าน, Windows py3.10/py3.12 ไม่ผ่าน
- **Revision ถัดมา:** [PR #4](https://github.com/chakrits/ai-agent-framework/pull/4) (`PLAN-007`) head `64a29eab720f27d2b692055928bd8f2bf266a8fc`, merge `d764d5fe18bc1441dae909503ad8b8e36354bfc2`, [run 45005508352](https://github.com/chakrits/ai-agent-framework/actions/runs/45005508352) ผ่านครบ 6 jobs
- **Revision ที่ review:** `3f082dcb717f1a32aa3644f7272262965b2ef4da`, push [run 45977410340](https://github.com/chakrits/ai-agent-framework/actions/runs/45977410340) ผ่านครบ 6 jobs

##### การตัดสิน Blocker เดิม (Pilot PR/CI evidence pending)
**ปิดแล้ว โดยย้ายจุดอ้างอิงของ Gate 3 มาที่ `3f082dc`** ไม่ใช่การถือว่า pilot revision ผ่าน CI

1. **CI เขียวของ revision ถัดมาไม่ได้ทำให้ `16db38c` ผ่าน** เพราะเป็นคนละ tree และ `validate_work_item.py` กับ test ของมันเปลี่ยนไปแล้ว หลักฐานของ `16db38c` ยังเป็น `failure`
2. **สาเหตุที่ `16db38c` ไม่ผ่าน:** Windows ล้ม 1 test คือ `test_live_mode_fails_closed_if_git_state_unreadable_or_budget_exceeded` (`tests/test_eval_runner.py:136`, workstream live eval ซึ่งอยู่นอก `FS-001`/`FS-002`) จาก `Ran 236 tests` / `FAILED (failures=1, skipped=3)` ส่วน validator tests ของ INT-001 ทั้ง 9 ข้อเป็น `ok` บน Windows ทั้งสอง version ขั้นตอน eval suite, smoke และ hook smoke บน Windows ถูก `skipped` จึง**ไม่เคยรันกับ pilot revision**
3. **การแก้ใน PR #4** เปลี่ยนเฉพาะ fixture ให้ลบ `.git` แบบ read-only บน Windows ได้ assertion คงเดิม
4. **ความต่อเนื่องของโค้ด INT-001 (`eca7f22..3f082dc`):** `qa_report.py` และ `validate-contracts.py` ไม่มี diff, ฟังก์ชันตรวจ `FS-001`/`FS-002` ไม่ถูกแก้ (บรรทัดที่ถูกลบมีเฉพาะ signature, argparse และข้อความ output ของ `PLAN-007`), test file มีแต่บรรทัดเพิ่ม และ `test-report.md` hash เดิม
5. **หลักฐานที่ revision ที่ review:** ใน run 45977410340 job Windows py3.10 และ py3.12 ได้ `Ran 252 tests` / `OK (skipped=3)` และ `test_work_item_validator` เป็น `ok` 25 ข้อต่อ job

#### Spec Compliance & Architectural Drift
- [x] `FS-001`: ทุก `URD-xxx` ใน intent ต้องมี mapping ใน spec (เข้มกว่าข้อความ `intent_urds - spec_urds` ใน IPO Matrix)
- [x] `FS-002`: `spec_fs <= task_fs` และ `spec_fs <= report_fs` ทำงานตาม spec
- [x] CLI exit `0`/`1`/`2` และใช้ stdlib เท่านั้น (`BR-001`)
- [ ] **มี drift (M-01):** พฤติกรรมและ module ที่เพิ่มในรอบ review 3–6 ไม่อยู่ใน `spec.md`
- **แก้ข้อความรอบก่อน:** "clean separation from `scripts/validate-contracts.py`" **ไม่ถูกต้อง** เพราะทั้งสอง validator import `scripts/qa_report.py` และ `validate-contracts.py` ถูกแก้ใน PR #2
- `AGENTS.md` / `CLAUDE.md`: ไม่พบส่วนที่ล้าสมัยจากโค้ด INT-001

#### Verification Evidence (Tests & Linters)
รันเองบน macOS, Python 3.14.10, `SDLC_TRACE_DIR` เป็น temp directory ที่ `3f082dc` (ก่อนแก้ไฟล์นี้)

| Command | Observed Result |
| :--- | :--- |
| `python3 scripts/doctor.py` | exit 0 |
| `python3 scripts/sync-adapters.py --check` | `Adapter parity check PASSED`, exit 0 |
| `python3 scripts/validate-context-budget.py` | `Context budget check PASSED`, exit 0 |
| `python3 scripts/validate-contracts.py --check-defaults` | `Contract validation PASSED`, exit 0 |
| `python3 scripts/validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md` | `Contract validation PASSED`, exit 0 |
| `python3 scripts/validate_work_item.py work/INT-001 --require-review --require-digest` | `Work item validation PASSED`, exit 0 |
| `python3 evals/run_evals.py --mode contract` และ `python3 evals/run_evals.py` | `10/10 cases`, exit 0 ทั้งสองคำสั่ง |
| `python3 -m unittest tests/test_work_item_validator.py -v` | `Ran 25 tests`, `OK` |
| `python3 -m unittest discover -s tests -v` | `Ran 252 tests`, `OK (skipped=3)`: Windows launcher 2, FastAPI 1 |
| `git diff --check` และ `git diff --check 0e27e94 eca7f22` | exit 0 |

**Pilot snapshot** (`git archive eca7f22` ลง temp directory, macOS): parity, context budget, contracts (2 คำสั่ง), work item (`--require-review`) และ contract evals `10/10` ผ่าน, validator tests `Ran 9 tests OK`, ทั้งชุด `Ran 236 tests OK (skipped=3)` ผลนี้ไม่แทน Windows

**Manual probes** บนสำเนาชั่วคราวของ `work/INT-001` ที่ `3f082dc`:

| กรณี | ผล |
| :--- | :--- |
| `TC-HC-001` baseline | exit 0 |
| `TC-NEG-001`, `TC-NEG-002`, `TC-NEG-003` (ขาด `spec.md` / `REVIEW.md`) | exit 1 พร้อมระบุสิ่งที่ขาด |
| `TC-BVA-001` (0 URD), `TC-BVA-002` (0 FS) | exit 1 |
| `TC-EP-001`: `URD-1`, `FS-abc` แทน ID ใน intent | exit 1 |
| `TC-EP-001`: `URD-1000` ไม่มี mapping / มี mapping ครบ | exit 1 / exit 0 (ถูกต้อง) |
| `TC-SEC-001`: shell syntax ใน `intent.md` | exit 0, ไม่มีไฟล์ถูกสร้างจากคำสั่ง |
| `TC-PERF-001` | ประมาณ 30–36 ms ต่อรอบ (`< 200 ms`) |

#### Test Oracle Integrity Check
- [x] `test-report.md` SHA-256 `f6a9930441f848650ec915cb734416d1d1e6e0de5f33008017eb197cf391fb67` ตรงกันที่ `5ae1169`, `16db38c`, `eca7f22`, `d764d5f`, `3f082dc`
- [x] **Baseline ที่ตรวจซ้ำได้:** `5ae1169` (อยู่บน `main`) ส่วน `7b723bc` ที่รอบก่อนอ้าง มีใน local object store แต่ `git for-each-ref --contains` ไม่พบ ref และ GitHub API ตอบ 422 จึงไม่ควรใช้เป็น baseline ต่อ
- [x] `tests/test_work_item_validator.py`: `5ae1169..16db38c` บรรทัดที่ถูกลบเป็น comment 2 บรรทัด, `eca7f22..3f082dc` ไม่มีบรรทัดถูกลบ
- [x] `tests/test_eval_runner.py` ใน PR #4: แก้ fixture เท่านั้น
- **ข้อจำกัด:** `test-report.md` เข้า history พร้อม implementation ใน commit เดียว (`5ae1169`) จึงพิสูจน์ไม่ได้ว่า QA oracle เขียนก่อนโค้ด

#### Security & OWASP Findings
- [x] **A03 Injection:** `validate_work_item.py` และ `qa_report.py` ไม่มี `subprocess`, `eval`, `exec`, การเขียนหรือลบไฟล์ และ probe `TC-SEC-001` ไม่เกิดการรันคำสั่ง
- [x] **A02/A09 Secrets/PII:** สแกน `work/INT-001/` และไฟล์โค้ด/test ของ INT-001 ด้วย pattern ของ key/token/private key ไม่พบ
- [x] **A01/A07:** ไม่เกี่ยวข้อง (local read-only CLI ไม่มี endpoint)
- [x] **External integrations:** ไม่มี network call, import เฉพาะ stdlib และ module ใน repo
- [ ] Spec NFR ระบุให้ resolve `<work_item_dir>` แต่โค้ดไม่ได้ `resolve()` หรือจำกัด symlink (m-06, ความเสี่ยงต่ำ)
- **ไม่พบ Critical/High**

#### Findings Summary (Blocker / Major / Minor)
**Blocker 0 · Major 2 · Minor 8**

| Severity | Location | Finding | Required Action |
| :--- | :--- | :--- | :--- |
| ~~Blocker~~ ปิดแล้ว | INT-001 pilot PR/CI | หลักฐานครบสำหรับ `3f082dc` ส่วน `16db38c` บันทึกว่า CI ไม่ผ่านบน Windows | ไม่มีสำหรับ finding นี้ การรับ merge เดิมอยู่ใน M-02 |
| **Major** M-01 (block Gate 3) | [spec.md](spec.md), [plan.md](plan.md), [validate_work_item.py](../../scripts/validate_work_item.py), [validate-contracts.py](../../scripts/validate-contracts.py) | โค้ดบังคับ (ก) คู่ URD/FS ใน spec และ Section 12 ตรงกันทั้งสองทิศ (ข) ทุกแถวต้อง `Covered` และมี TC (ค) TC ต้องมีนิยาม (ง) `test_refs` ห้ามว่างและต้องโยง TC/FS/TASK ตรงกับ matrix แต่ `FS-002` ระบุเพียง subset ของ FS นอกจากนี้ Impacted Modules ระบุเฉพาะไฟล์ใหม่ 2 ไฟล์ ขณะที่มี `qa_report.py` เพิ่ม และ `validate-contracts.py` (CI รันอยู่) ปฏิเสธ report ที่เคยผ่าน `plan.md` ยังระบุ "Files to Modify: None" และ rollback "ลบ 2 ไฟล์ใหม่" ไม่คืนพฤติกรรมของ contract validator เข้าเงื่อนไข `Business logic changed without corresponding update to spec.md or intent.md` | เพิ่ม addendum ใน `spec.md` (IPO/Validation Rules, Impacted Modules, rollback) และปรับ `plan.md` ให้ Human อนุมัติแบบ Gate 2 แล้วส่ง re-review ที่ SHA ใหม่พร้อม CI โดยไม่ต้องแก้โค้ดเพื่อปิดข้อนี้ |
| **Major** M-02 | PR #2, [PLAN-006](../../docs/plans/plan-006-agy-hooks-fastapi-pilot-evals-docker.md) Checklist F | PR #2 ถูก merge โดย Maintainer ขณะ Windows แดง (job สุดท้ายจบ `05:05:04Z`), `REVIEW.md` ใน tree ที่ merge เป็น `changes_requested` มี Blocker และ Gate 3 `Pending`, PR ไม่มี review และ body ยังเป็น template ruleset `protect-main` สร้างภายหลัง (`2026-11-22T17:10:46+07:00` = `10:10:46Z`) เกณฑ์ "Gate 1–3 และ CI 3 OS ผ่านก่อน merge" จึงไม่สำเร็จตามแผน | แก้ย้อนหลังด้วยโค้ดไม่ได้ ใน Gate 3 sign-off ให้ Human ระบุว่ารับหรือไม่รับโค้ดบน `main` แบบย้อนหลัง โดยอ้าง `16db38c`/`eca7f22` และ SHA ที่ re-review ไม่ควรใช้ INT-001 เป็นหลักฐานปิด ROADMAP P9 (คงสถานะ ⬜) |
| Minor m-01 | [intent.md](intent.md) Business Flow 2 | ระบุว่า "unapproved gate status" ต้อง exit 1 แต่ไม่มี URD/FS/TC รองรับ ตั้ง intent และ spec เป็น `draft`/`Pending` แล้วยัง exit 0 | ตัดสินใน addendum เดียวกับ M-01 ว่าจะเลื่อนออกนอก scope หรือเปิดงาน implement |
| Minor m-02 | `check_spec_downstream`, `--require-review` | ผ่าน (exit 0) ทั้งกรณี `FS-999` เกินใน tasks, `URD-999` ใน spec/report ที่ไม่มีใน intent, `passes=false`/`blocked`, task ที่ `fs_refs` ว่าง และ `REVIEW.md` ว่าง | แจ้งผู้ใช้ว่า exit 0 ไม่ได้แปลว่าผ่าน Gate 3, เปิด follow-up |
| Minor m-03 | [qa_report.py](../../scripts/qa_report.py) `DEFINITION_HEADERS[8]` | `TC-HC-998` ที่ไม่มีนิยามจริง แต่ใส่ในคอลัมน์ `Test Case IDs` ของ Section 8 (พร้อม matrix และ tasks) ผ่านทั้งสอง validator เป็นส่วนที่เหลือจาก finding รอบ 5 | Section 8 ควรรับเฉพาะ `TC-BVA`/`TC-EP` พร้อม regression test |
| Minor m-04 | [tasks.json](tasks.json), [test-report.md](test-report.md), [trace-summary.md](trace-summary.md) | evidence `9 tests` เป็นของ pilot (ปัจจุบัน 25), evidence ของ `TASK-002` อ้าง contract validation ซึ่งไม่อยู่ใน `verification_cmd`, ไม่พบ automated test เฉพาะของ `TC-BVA-002`, `TC-EP-001`, `TC-SEC-001`, `TC-PERF-001` (รอบนี้ probe ด้วยมือ), trace สร้าง `2026-11-21 18:57` ก่อน commit `16db38c` และมีเฉพาะคำสั่งตรวจ 3 คำสั่ง | อัปเดต evidence ที่ SHA ใหม่ และเพิ่ม regression test |
| Minor m-05 | `validate_work_item_dir` | `tasks.json` ที่ parse ไม่ได้, root เป็น list หรือ `tasks: null` ได้ traceback แทนข้อความ error (exit 1) | จับ error และรายงานตามรูปแบบปกติ |
| Minor m-06 | `main` / `validate_work_item_dir` | ไม่มี `resolve()` ตาม Spec NFR | เพิ่ม หรือแก้ข้อความ NFR |
| Minor m-07 | [change-digest.md](change-digest.md) | ตารางไฟล์ไม่กล่าวถึง `qa_report.py` และ `validate-contracts.py` และคำอธิบายว่าจับทุกรหัสที่ขาด/โยงผิดกว้างกว่าผลจริง (ดู m-02) ส่วนสถานะ verdict และ `pending_gate_3` ตรงกับไฟล์ | อัปเดตพร้อม M-01 |
| Minor m-08 | `risk_tier: medium` | ตามกติกา `AGENTS.md` ปัจจุบัน งานที่แตะ CI gate หรือ diff เกินประมาณ 300 บรรทัดข้าม module จะ escalate เป็น High (ไม่พบข้อความกติกานี้ใน `AGENTS.md` ที่ `eca7f22`) และ addendum ของ `PLAN-007` แก้ spec ที่อนุมัติแล้ว | Human ยืนยัน tier และรับทราบ addendum |

##### สิ่งที่ยังตรวจยืนยันไม่ได้
- ข้อความอนุมัติ Gate 1–2 ต้นฉบับ ผู้อนุมัติ เวลา และ revision (มีเพียงคำชี้แจงย้อนหลังที่บันทึกในรอบ 4)
- ความตรงของ `trace-summary.md` กับ raw trace (อยู่นอกขอบเขต worktree นี้) ตัวเลขในไฟล์จึงไม่ได้ export ซ้ำ
- พฤติกรรม Windows ของ pilot revision ในขั้นตอนที่ถูก `skipped`
- การรันเองบน Windows/Linux และ Python 3.10/3.12 (อาศัย CI), FastAPI endpoint test (skip ทั้ง local และ CI), Docker, live agent evals
- มี branch protection รูปแบบอื่นก่อน ruleset `protect-main` หรือไม่

#### Council Pressure-Test
- **Lenses Used:** Contrarian, Outsider, Executor (single-model)
- **Preserved Dissent (คัดจาก acceptance criterion รอบ 6):** "ให้ Maintainer ดำเนินการ protected commit ตาม workflow แล้วแนบ PR URL, PR head SHA และผล CI ที่ครอบคลุมสาม OS ตามแผนสำหรับ revision เดียวกัน" มุมนี้เห็นว่า `16db38c` ไม่ผ่านเกณฑ์และการย้ายจุดอ้างอิงไป `3f082dc` เป็นการเปลี่ยนเกณฑ์ ซึ่ง Human ต้องยอมรับเอง
- **ข้อโต้แย้งต่อ verdict:** อาจมองได้ว่าควรเป็น `approved_for_human_gate` เพราะการตรวจที่เพิ่มทำให้ validator เข้มขึ้นเท่านั้น ถูกบันทึกใน `plan.md` (Review Round 3–5) และ `tasks.json` แล้ว และการแก้เป็นเพียงเอกสาร ผู้ review ไม่รับข้อโต้แย้งนี้ เพราะ `spec.md` ไม่มีพฤติกรรมตาม M-01, ไม่พบบันทึกการอนุมัติ Gate 2 ของส่วนที่เพิ่ม และทั้ง role rule (`unaddressed spec drift`) กับ `review-gate.schema.yaml` ให้ block
- **Blind-Spot Check:** exit 0 ของ validator ไม่ตรวจสถานะอนุมัติหรือ verdict และ pilot นี้ไม่ได้พิสูจน์ว่า gate หยุด merge ได้จริง
- **Verdict & One Next Step:** `changes_requested` · เขียน spec addendum ตาม M-01 แล้วเสนอ Human อนุมัติ

#### Gate 3 Human Sign-Off
- **Reviewer:** `[Human Maintainer]`
- **Decision:** `Pending` — ต้องปิด M-01 และ re-review ก่อน จากนั้น Human ตัดสิน M-02 (รับโค้ดแบบย้อนหลังหรือไม่)
- **Timestamp:** Pending human decision.

---

ด้านล่างคือเนื้อหา `REVIEW.md` ฉบับก่อนรอบ 7 เก็บตามเดิม (ลดระดับ heading; frontmatter เดิม `pr_ref: pending`, `verdict: changes_requested`) ข้อความบางส่วนล้าสมัยหรือถูกแก้โดยรอบ 7 แล้ว

### Round 6 record (previous `REVIEW.md`)

#### Review Scope & Traceability Check
- **Gate 1–2:** The Round 4 report records the user's statement received on 2026-11-21 that both gates were approved in chat before implementation. This date records when the statement was received. The original messages, approver identities, approval times, and approved revisions are unavailable for independent verification. [Intent](intent.md) · [Spec](spec.md)
- **Tasks Completed:** `TASK-001`, `TASK-002` ([tasks.json](tasks.json))
- **Trace Evidence:** [trace-summary.md](trace-summary.md) records one session and three verification commands across eight events on `main`.
- **Revision Links:** Round 5 reviewed the staged diff at baseline `7b723bc8966089d9be16883f30b8af62ab4a49f7` (SHA-256 `cb0f3b03430b0e9aa6b621a59b587f8dd51399a9b9450fc4cba157bd21719915`). Follow-up edits are on local branch `feat/INT-001-round-4`. The combined patch includes protected paths and awaits the Maintainer's commit. The GitHub lookup found no matching remote branch, pilot PR or PR-triggered CI run for the baseline.
- **PR URL / head SHA / CI run URLs:** Pending publication of the pilot revision.
- **Diff Summary:** Both CLI validators require Covered rows in Section 12 to reference defined test cases. The work-item validator also checks each task's test references against the same QA definitions.

#### Spec Compliance & Architectural Drift
- [x] Implementation matches `SPEC-001` IPO Matrix (`FS-001`, `FS-002`) and CLI contract, enforcing exact `(URD-xxx, FS-xxx)` pairs between `spec.md` and `test-report.md` Section 12.
- [x] Zero external dependencies; clean separation from `scripts/validate-contracts.py`.

#### Verification Evidence (Tests & Linters)
- **Command Executed:** `python3 -m unittest tests/test_work_item_validator.py -v && python3 scripts/validate_work_item.py work/INT-001 --require-review && python3 scripts/validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md`
- **Observed Result:** 9 validator tests passed. Both CLIs returned exit `1` and named `TC-HC-998` while it appeared only in references and prose. Both returned exit `0` when a test definition was added to the temporary report.

#### Test Oracle Integrity Check
- [x] **QA Oracle Baseline Commit:** `7b723bc8966089d9be16883f30b8af62ab4a49f7` (`work/INT-001/test-report.md`)
- [x] **QA Oracle SHA-256:** `f6a9930441f848650ec915cb734416d1d1e6e0de5f33008017eb197cf391fb67`
- [x] **Provenance Verification:** `git diff 7b723bc8966089d9be16883f30b8af62ab4a49f7 -- work/INT-001/test-report.md` produces **0 lines changed** (QA oracle remained strictly frozen while `scripts/validate_work_item.py` was updated).

#### Security & OWASP Findings
- [x] Pure read-only Markdown/JSON parsing; zero shell execution on parsed text (`TC-SEC-001`).
- [x] No hardcoded secrets or PII.

#### Findings Summary (Blocker / Major / Minor)
| Severity | Location | Finding | Required Action |
| :--- | :--- | :--- | :--- |
| Blocker | INT-001 pilot PR/CI | The PR head and CI results for the pilot are pending. | Record the PR URL, head SHA and three-OS CI run URLs for that revision before requesting Gate 3. |

#### Gate 3 Human Sign-Off
- **Reviewer:** `[Human Maintainer]`
- **Decision:** `Pending` — requires the pilot evidence above and independent re-review.
- **Timestamp:** Pending human decision.
