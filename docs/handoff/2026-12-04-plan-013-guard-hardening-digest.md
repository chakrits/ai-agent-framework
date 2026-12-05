# Change Digest: PLAN-013 Guard Hardening

- **Work Item / Branch:** PLAN-013 (`fix/PLAN-013-guard-hardening`)
- **Date (`Asia/Bangkok`):** `2026-12-04 20:42:00 +07`
- **Target Audience:** Human Maintainer / Reviewer

---

## 1. สรุปสั้นๆ แบบเด็ก 10 ขวบเข้าใจได้ (What & Why)
- **ปัญหาก่อนหน้าคืออะไร:** ตัวตรวจความปลอดภัยของ repo ยังมีช่องที่ agent เลี่ยงได้ด้วยวิธีธรรมดา และ Maintainer รับความเสี่ยงไว้ชั่วคราวใน PLAN-011
- **รอบนี้เพิ่ม/แก้ความสามารถอะไรเข้าไป:** ตัวตรวจติดตามการเปลี่ยนโฟลเดอร์ในคำสั่งเดียว, session หลักถูกห้ามแก้ไฟล์ protected ถ้าไม่ผ่าน Human, โหลดโค้ดตัวตรวจจาก source เท่านั้น, แคบรายการคำสั่งที่รันได้โดยไม่ถาม, แก้ launcher บน Windows และขยายการคุ้มครอง validator
- **ยังไม่ได้แก้:** โค้ดที่ agent สร้างแล้วรันยังเขียนไฟล์ได้โดยตัวตรวจมองไม่เห็น และ path นอก root ที่ติดตั้ง hook (เช่น repo ซ้อน) ไม่ถูกตรวจ ดู `docs/guides/guard-threat-model.md` และ §6 ของแผน

## 2. รายการไฟล์ที่แก้/สร้าง และเหตุผล (Files Changed)
| ไฟล์ | ทำอะไรกับไฟล์นี้ | เปลี่ยนเพื่อใช้กับงานอะไร |
| :--- | :--- | :--- |
| `scripts/sdlc_guard/commands.py`, `guard.py`, `paths.py`, `policy.json` (protected) | ติดตามไดเรกทอรี, กติกา role `main`, ขยาย `ci_gate_globs`, ครอบคลุม path ใต้ `.worktrees/` และ role ที่ไม่ระบุ | W1, W2, W6, A1 |
| `scripts/sdlc_hook.py`, `scripts/sdlc_guard/trace_hooks.py`, `.claude/settings.json`, `scripts/bin/sdlc-hook.cmd` (protected) | loader จาก source, allow list แบบระบุชื่อ, launcher Windows | W3, W4, W5 |
| entry script ที่เหลือใน `scripts/` และ `evals/run_evals.py` | ไม่เขียน bytecode และ loader จาก source | W3 |
| `tests/test_guard_hardening.py` (ใหม่), `tests/test_import_isolation.py`, fixture ของ role `main` | test ใหม่และปรับ expectation ที่ขัดกับ W2 | test-first |
| `docs/guides/guard-threat-model.md` (ใหม่), แผน PLAN-013 | อธิบายขอบเขตการป้องกัน | W7 |

## 3. แนวคิดและขั้นตอนการทำงานเบื้องหลัง (How It Works)
1. ขณะอ่านคำสั่ง ตัวตรวจจำว่าอยู่โฟลเดอร์ไหนหลังคำสั่งเปลี่ยนโฟลเดอร์ แล้วตีความ path สัมพัทธ์ตามโฟลเดอร์นั้น ถ้าไม่รู้ปลายทางและเป็น `dev-coding-agent` จะบล็อกการเขียนแบบสัมพัทธ์
2. session หลักถูกห้ามเขียนไฟล์ protected ด้วย tool ยกเว้น Human ตั้งตัวแปรข้ามเองตอนเปิด session
3. โค้ดของตัวตรวจถูกอ่านจากไฟล์ต้นฉบับทุกครั้ง ไม่ใช้ไฟล์ cache และไม่เขียน cache ใหม่
4. รายการคำสั่งที่รันได้โดยไม่ถามระบุชื่อ script ที่ใช้จริง

## 4. ลองใช้งาน / ทดสอบเองได้อย่างไร (Try It Yourself)
```bash
python3 -m unittest tests.test_guard_hardening tests.test_import_isolation -v
```

## 5. หลักฐานอ้างอิงที่ตรวจผ่านแล้ว (Verified Evidence)
- **Specs / Review:** [PLAN-013](../plans/plan-013-guard-hardening.md) · การรีวิวอิสระรอบ 1 ที่ `66c8a0f` ได้ `blocked_security` (regression ของ W1), รอบ 2 ที่ `191ce0f` ได้ `approved_for_human_gate` (โค้ด) และ `approved_with_conditions` (security), รอบ 3 แก้ S2-01, S2-04, S2-08 และถ้อยคำเอกสาร (ดู §12 ของแผน), รอบ 4 และ 5 แก้ regression ของ parser, รอบ 6 (`c1c8b57`) ได้ `blocked_security` และ `changes_requested` Human ยอมรับความเสี่ยงที่เปิดอยู่แล้ว push (ดู §16 ของแผนและ [postmortem](../plans/plan-013-postmortem.md)) แก้ในรอบ 2 ยังรอรีวิวซ้ำ
- **บนโค้ดก่อนแก้ (`e3e2a92`):** test ใหม่ fail 47 กรณีย่อย
- **หลังแก้ บนสำเนาที่ apply patch (macOS):** unit test 289 ตัวผ่าน (skipped=4) บน Python 3.14.10 และ 3.11.18, contract eval 10/10, validator ผ่าน
- **ยืนยันบน CI หลัง merge:** Windows, Linux, Python 3.10/3.12 และ W5 บน Windows (ดู §17 ของ [plan](../plans/plan-013-guard-hardening.md))
- **ยังไม่ยืนยัน:** การเทียบกับ shell จริง และพฤติกรรมของ host เมื่อ hook หมดเวลา
