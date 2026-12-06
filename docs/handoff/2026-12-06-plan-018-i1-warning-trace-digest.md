# Change Digest — PLAN-018 packet I1 (บันทึกและนับ warning ของการเขียนนอก route)

- **Work Item / Branch:** `PLAN-018` packet `I1` (`docs/PLAN-018-enforced-governance-telemetry-personas`)
- **Date (`Asia/Bangkok`):** `2026-12-06 12:46:01 +07`
- **Target Audience:** Human Maintainer / Reviewer

---

## 1. สรุปสั้นๆ แบบเด็ก 10 ขวบเข้าใจได้ (What & Why)
- **ปัญหาก่อนหน้าคืออะไร:** ตัวตรวจ (guard) รู้ตัวว่า "บอทกำลังเขียนไฟล์โดยยังไม่มีบัตรสถานะงาน (`active-route.json`)" และสร้างคำเตือนขึ้นมา แต่แล้วก็ทิ้งไปเฉยๆ ไม่มีที่ไหนจดไว้ จึงไม่รู้เลยว่าเกิดขึ้นบ่อยแค่ไหน ซึ่งเป็นข้อมูลที่ต้องใช้ก่อนตัดสินใจว่าจะบังคับให้ต้องมีบัตรสถานะหรือไม่
- **รอบนี้เพิ่ม/แก้ความสามารถอะไรเข้าไป:** จดคำเตือนนั้นลงสมุดบันทึก (trace) ในเครื่อง และให้คำสั่ง `sdlc_trace.py summary` / `export` นับจำนวนให้ **ไม่มีอะไรเปลี่ยนในการอนุญาตหรือปฏิเสธคำสั่ง และไม่มีข้อความใหม่ไปถึงบอทหรือโมเดลเลย** (การส่งคำเตือนให้โมเดลเห็นเป็นงานแยก I1b ที่ยังไม่ได้ขออนุมัติ)

## 2. รายการไฟล์ที่แก้/สร้าง และเหตุผล (Files Changed)
| ไฟล์ | ทำอะไรกับไฟล์นี้ | เปลี่ยนเพื่อใช้กับงานอะไร |
| :--- | :--- | :--- |
| `scripts/sdlc_hook.py` | ส่ง `warnings` ของ guard ให้ตัวบันทึก (+3/-1 บรรทัด) ไม่แตะข้อความที่พิมพ์หรือ exit code | ให้ trace รู้คำเตือน |
| `scripts/sdlc_guard/trace.py` | เขียน `decision.warnings` ผ่านการ redact แบบเดียวกับ `reasons` (+2) เฉพาะเมื่อผู้เรียกส่ง key นี้มา | บันทึกคำเตือนอย่างปลอดภัย |
| `scripts/sdlc_guard/trace_cli.py` | เพิ่มตัวนับ 4 ตัวใน `summarize`, `summary` (ข้อความ/JSON) และ `export` (Markdown) (+20) แสดงเป็นตัวเลขเท่านั้น | วัดความถี่ของคำเตือน |
| `docs/contracts/trace-event.schema.json` | เพิ่ม `decision.warnings` แบบ optional (+1) | event เก่ายังถูกต้องตาม schema |
| `tests/test_hook_warnings.py` (ใหม่, 16 ข้อ) | เทสต์ตาราง adapter × ผลลัพธ์ (C2), การบันทึก (C3), ตัวนับและ marker (C4) | พิสูจน์ว่าไม่มีอะไรเปลี่ยนนอกจากการบันทึกและการนับ |
| `docs/plans/plan-018-*.md` (3 ไฟล์) | แผน revision 3, รีวิว 3 รอบ, response/RCA | บันทึก Gate 2 ของ I1 และเงื่อนไข G2-1 ถึง G2-3 |

ไม่แก้: `guard.py`, `commands.py`, `paths.py`, `policy.json`, `agy_adapter.py` และไม่แก้ test เดิมใดๆ

## 3. แนวคิดและขั้นตอนการทำงานเบื้องหลัง (How It Works)
1. `guard.decide` ตัดสินเหมือนเดิมทุกอย่าง และสร้าง `warnings` เหมือนเดิม (คำเตือนละหนึ่งเป้าหมายที่เขียน) hook ส่งต่อให้ตัวบันทึกพร้อม `allowed` และ `reasons`
2. ตัวบันทึก redact คำเตือนแล้วเขียนลง `.sdlc/traces/` (ในเครื่อง, gitignored) ถ้าปิด trace หรือเขียนไม่ได้ จะไม่มี event แต่ผลตัดสินและข้อความที่ hook พิมพ์เหมือนเดิมทุกไบต์
3. `summary`/`export` นับ 4 ค่า: `warning_items` (จำนวนรายการ), `allowed_calls_with_warning`, `denied_calls_with_warning` (นับต่อหนึ่งการเรียกเครื่องมือ) และ `events_with_warning_data` (ตัวหาร) event เก่าที่ไม่มี key ไม่ถูกนับเป็นศูนย์ แต่อยู่นอกตัวหาร ข้อความของ warning ไม่ถูกพิมพ์ในรายงานที่ใช้ commit ได้

## 4. ลองใช้งาน / ทดสอบเองได้อย่างไร (Try It Yourself)
```bash
cd ".worktrees/PLAN-018"
SDLC_TRACE_LEVEL=off python3 -B -m unittest tests.test_hook_warnings -v
python3 -B scripts/sdlc_trace.py summary --work-item PLAN-018   # บรรทัด "warnings: warning_items=..." เป็นของใหม่
python3 -I scripts/guard_diff_fuzz.py --base 0861d9ef8ddddff83ee672e93a8fa1dfc56bdf33 --n 3000
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests
```

## 5. หลักฐานอ้างอิงที่ตรวจผ่านแล้ว (Verified Evidence)
- **Specs / Review:** [plan-018-enforced-governance-telemetry-personas.md](../plans/plan-018-enforced-governance-telemetry-personas.md) (revision 3, Gate 2 ของ I1 อนุมัติ 2026-12-06 12:06:24 +07), [plan-018-review.md](../plans/plan-018-review.md) (รอบ 3: พร้อมให้ Human พิจารณา Gate 2 เฉพาะ I1), [plan-018-review-response.md](../plans/plan-018-review-response.md) (RCA RC-A ถึง RC-J)
- **Checks Executed (macOS, Python 3.14, หลัง commit `5658fe6`):**
  - `python3 -B -m unittest discover -s tests` → `Ran 372 tests` `OK (skipped=4)` (baseline `0861d9e` ใน worktree นี้: 356 ผ่าน skip 4; ใหม่ 16)
  - เทสต์ใหม่ก่อน implement: 9 ข้อแดง (ตาม TDD) ส่วนแถว C2 ผ่านบน baseline ก่อนแก้
  - `sync-adapters --check`, `validate-context-budget`, `validate-contracts --check-defaults` → `PASSED`; `evals/run_evals.py --mode contract` → `10/10`; `git diff --check` สะอาด
  - **G2-1:** เทียบ `allowed` + `reasons` + `warnings` ของ guard ฐานเดิมกับ candidate รวม 10,578 การตัดสิน (role `main` และ `dev-coding-agent`, Bash/PowerShell) ผลต่าง **0** (สคริปต์ชั่วคราวนอก repo เพราะ `guard_diff_fuzz.py` เก็บเฉพาะ `.allowed`); `guard_diff_fuzz.py --base 0861d9e --n 3000` → base-deny/this-allow = 0, everyday base-allow/this-deny = 0 (corpus สร้างโดยสคริปต์เอง ไม่ใช่ oracle อิสระ)
  - **G2-2, G2-3:** marker ของ warning ไม่ปรากฏใน summary ข้อความ/JSON/export; mixed store 4 event ได้ `warning_items=3`, allowed 1, denied 1, `events_with_warning_data=3`; `show --json` พิมพ์ event เต็มตามเดิม (ผู้อ่านในเครื่อง ระบุไว้ใน test)
- **ที่ยังไม่ได้ตรวจ (ห้ามอ่านเป็นผ่าน):** Python 3.10/3.12, Linux, Windows และ CI matrix เต็ม (ยังไม่ push); รีวิวอิสระของ implementation; การเทียบกับ guard ของ PLAN-016 (ยังไม่ merge); trace summary ของ PLAN-018 (store ในเครื่องไม่มี event ที่ผูก `PLAN-018` จึง `export` ไม่ได้ ซึ่งสะท้อนปัญหาการผูกงานใน I2b); host ที่แสดงคำเตือนให้โมเดลเห็น (อยู่นอกขอบเขต I1)
