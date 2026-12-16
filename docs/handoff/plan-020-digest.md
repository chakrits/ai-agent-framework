# Change Digest — PLAN-020 Wrapper Inspection (A1)

- **Work Item / Branch:** `PLAN-020` (`docs/PLAN-020-wrapper-inspection`, บน `96bd40b` (v0.9.0))
- **Date (`Asia/Bangkok`):** `2026-12-16 21:00:00 +07`
- **Target Audience:** Human Maintainer / Reviewer

> ชื่อปัญหาในเอกสารนี้ใช้รหัสเท่านั้น (D6) ตัวอย่างคำสั่งและตัวเลขรายกรณีอยู่ในพื้นที่ส่วนตัว (`.sdlc/security/plan-020/`)

---

## 1. สรุปสั้นๆ แบบเด็ก 10 ขวบเข้าใจได้ (What & Why)
- **ปัญหาก่อนหน้าคืออะไร:** เมื่อคำสั่งฝากข้อความให้ shell อีกตัวรัน (เช่น `bash -c '...'`) guard ตรวจเฉพาะข้อความที่ฝาก และทิ้งส่วนที่ตามหลังไป หรือไม่แกะ wrapper ที่ไม่ได้อยู่หน้าสุด ทำให้ผู้ใช้เลี่ยง guard ด้วยบรรทัดเดียวได้ (S6-02, R5-M4)
- **รอบนี้เพิ่ม/แก้ความสามารถอะไรเข้าไป:** guard อ่านทุกข้อความที่ shell จะอ่าน คือคำสั่งตามที่เขียน และสตริงของทุก wrapper ในทุกส่วนของคำสั่ง ลึกได้ 3 ชั้นและไม่เกิน 16 ข้อความ ลึกกว่านั้นถูกปฏิเสธด้วยข้อความคงที่ ผลที่เคยตัดสินไว้ไม่ถูกแทนที่ มีแต่เพิ่ม
- **สิ่งที่ยังไม่ปิด (Human รับไว้ ตัดสินเมื่อ 2026-12-16):** ดูหัวข้อ "Residual ที่ยอมรับ" ในข้อ 5 รวมถึงรูปแบบ argument ของ wrapper ที่ guard ยังไม่รู้จัก (F1, F3) และคำสั่งใต้ keyword ของ shell (F2)

## 2. รายการไฟล์ที่แก้/สร้าง และเหตุผล (Files Changed)
| ไฟล์ | ทำอะไรกับไฟล์นี้ | เปลี่ยนเพื่อใช้กับงานอะไร |
| :--- | :--- | :--- |
| `scripts/sdlc_guard/commands.py` | เพิ่ม `_unwrap_once`, `analyze_layers`, ค่าคงที่ `MAX_WRAPPER_DEPTH`, `MAX_LAYERS`, `WRAPPER_DEPTH_REASON`; `detect_family` คืนค่าเหมือนเดิม | อ่านทุกข้อความที่ wrapper ส่งต่อ (A1) |
| `scripts/sdlc_guard/guard.py` | รวมผลของทุกชั้น (reason, การตรวจ path, งบ path, การเขียนหลัง `cd` ที่แก้ไม่ได้) | ไม่ให้ชั้นหนึ่งล้างผลของอีกชั้น (A1) |
| `tests/test_guard_hardening.py` | เพิ่ม `TestWrapperLayers` | ตรวจส่วนท้ายหลัง wrapper, wrapper ที่ไม่ได้อยู่หน้าสุด, การซ้อน, cap, งบ, เวลา |
| `tests/fixtures/guard_decisions_0861d9e.json` | แก้ expect ของกรณี 164 และ 165 (ยังถูกปฏิเสธ reason เดิมครบ เพิ่ม reason ใหม่) | ให้ test baseline ตรงกับพฤติกรรมใหม่ |
| `docs/plans/plan-020-wrapper-inspection.md` | แผน, การอนุมัติ Gate 2, amendment และ residual | บันทึกการตัดสินใจ |
| `docs/guides/guard-threat-model.md`, `ROADMAP.md` | ปรับถ้อยคำเรื่อง wrapper และสถานะ | ให้เอกสารตรงกับโค้ด |

## 3. แนวคิดและขั้นตอนการทำงานเบื้องหลัง (How It Works)
1. `detect_family` ให้ผลเดิม (ข้อความที่แกะจาก wrapper ที่ขึ้นต้นคำสั่ง) และผลนี้ถูกวิเคราะห์เสมอ จึงไม่มีอะไรที่เคยถูกปฏิเสธกลายเป็นอนุญาต
2. `analyze_layers` วิเคราะห์คำสั่งตามที่เขียน แล้วหาทุก segment ที่เป็น wrapper และวิเคราะห์สตริงของมัน ซ้ำจนถึง 3 ชั้น (เรียงตามความลึก)
3. `guard.decide` รวม reason ทุกชั้น, ตรวจ path ทุกชั้น และถ้ายังมี wrapper เหลือเกินขีดจำกัด จะปฏิเสธด้วยข้อความคงที่ข้อความเดียว

## 4. ลองใช้งาน / ทดสอบเองได้อย่างไร (Try It Yourself)
```bash
SDLC_TRACE_LEVEL=off python3 -B -m unittest tests.test_guard_hardening.TestWrapperLayers
SDLC_TRACE_LEVEL=off python3 -B scripts/guard_diff_fuzz.py --base 96bd40b --seed 7 --n 3000
```

## 5. หลักฐานอ้างอิงที่ตรวจผ่านแล้ว (Verified Evidence)
- **Specs / Review:** `docs/plans/plan-020-wrapper-inspection.md`; รีวิวอิสระรอบ 1 ที่ `de58a70`: โค้ด approve with conditions (Blocker 0, Major 2, Minor 7), ความปลอดภัย blocked_security (High 2, Medium 2, Low 3, Info 4) สรุปส่วนตัวที่ `.sdlc/security/plan-020/review-r1/summary.md` ยังไม่มีรอบ 2 (Human เลือกบันทึกข้อจำกัดโดยไม่แก้โค้ดเพิ่ม)
- **Checks Executed:** `SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests` → 546 tests OK (skipped 4) ที่ scratch tree ก่อน commit และ 546 OK ในรีวิวโค้ด; corpus 102 กรณีที่ freeze ที่ `96bd40b`: deny ที่กลายเป็น allow = 0, 7 กรณีเปลี่ยนจาก allow เป็น deny (รูปแบบ S6-02 และ R5-M4); `guard_diff_fuzz.py --base 96bd40b` seed 7/17/27 (n 3000): deny ที่กลายเป็น allow = 0, false positive ในชุดของสคริปต์ = 0; mutants ฆ่า 10/10; ผู้ตรวจความปลอดภัยเทียบ 180,336 กรณีและ 25,000 กรณีสุ่ม: deny ที่กลายเป็น allow = 0
- **เวลา (`--check-cmd`, median 5 รัน, ที่ขีดจำกัด 262,144 ตัวอักษร):** สตริงใหญ่ที่ห่อ wrapper 0.88 → 1.79 วินาที; ส่วนท้ายใหญ่หลัง wrapper 0.09 → 0.39 วินาที; ผู้ตรวจวัดกรณีแย่สุด (ห่อ 3 ชั้น) 1.6–1.9 → 4.5–4.9 วินาที ต่ำกว่า deadline 12 วินาที
- **CI (D5):** ยังไม่ได้รัน (ต้องรันบน PR; Python 3.10/3.12 และ 3 OS)
- **Not measured:** Windows, Python 3.10 และ 3.12, shell จริง, พฤติกรรมจริงของ Codex และ Antigravity
- **Residual ที่ยอมรับ (Human ตัดสินใจ 2026-12-16: บันทึกข้อจำกัดโดยไม่แก้โค้ดเพิ่ม รอ Gate 3):**
  - F1 (High, ตรวจซ้ำแล้ว) และ F3 (Medium): รูปแบบ argument ของ wrapper บางแบบ และชื่อ shell บางตัว guard ยังไม่แกะ ผู้ตรวจทั้งสองพบ F1 ตรงกัน และเป็นช่องประเภทเดียวกับ S6-02 ที่แผนตั้งใจปิด
  - F2 (High, มีมาก่อน ไม่เกี่ยวกับ wrapper): คำสั่งใต้ keyword ของ shell ไม่ถูกตรวจ ควรมีแผนแยก
  - F4: คำสั่งนำหน้าที่มี option (`env -i`, `sudo -u`, `timeout`) ไม่ถูกแกะ (นอกขอบเขตตามแผน)
  - F5 (Low): exception ในชั้นหลังกลายเป็น allow เมื่อ Human ตั้ง `SDLC_GUARD_FAIL_OPEN=1` (ตรวจซ้ำไม่ได้)
  - m1: คำสั่งทั่วไปที่ห่อ wrapper และอ้างไฟล์ตัวอย่างความลับที่อยู่ใน allow list ถูกปฏิเสธใหม่ (ตรวจซ้ำแล้ว) ข้อความ "คำสั่งทั่วไปไม่เปลี่ยน" ในแผนจึงมีข้อยกเว้นนี้
  - m2–m7: ขีดจำกัด 16 ข้อความนับชั้นเก่าด้วย (คำสั่งที่ขึ้นต้นด้วย wrapper ได้น้อยกว่า 1), ไม่มีเทสต์งบ path ข้ามชั้น, test marker อ่อน, comment ผิด 2 ที่, แก้ fixture ด้วยมือ, แผนระบุไฟล์ทดสอบที่ไม่ได้แก้
- **Condition-to-Evidence Mapping (Gate 2 / Framework PRs):**

| Condition / Decision | Required Evidence | Observed Result / Ref |
| :--- | :--- | :--- |
| `D1` ขอบเขต S6-02 พร้อม R5-M4 ด้วยกลไกเดียว | เทสต์ C2 และ C3; corpus และ fuzz | ผ่าน (546 tests, corpus 0, fuzz 0); ช่อง F1 และ F3 ของ wrapper ยังเปิด ดู Residual |
| `D2` เลือกแบบเพิ่มชั้น ไม่แทนที่ | mutation ของ C1; เปรียบเทียบ corpus | ผ่าน (ฆ่าได้ และ deny ที่กลายเป็น allow = 0) |
| `D3` wrapper ซ้อนเกินขีดจำกัดถูกปฏิเสธด้วยข้อความคงที่ | เทสต์ C4 | ผ่าน; ผู้ตรวจพบว่าข้อความไม่ตรงกรณีที่มี wrapper เรียงกันหลายตัว (Residual) |
| `D4` Claude implement ใน scratch, maintainer apply, รีวิวอิสระ ไม่เกิน 2 รอบ | patch และ commit `de58a70`; รีวิวรอบ 1 | ครบรอบ 1; Human เลือกหยุดแก้และบันทึกข้อจำกัด |
| `D5` CI บน 3 OS × Python 3.10/3.12 ตอน push | ผล CI ของ PR | รอ push |
| `D6` ความเป็นส่วนตัว: ตัวอย่างและการวัดอยู่ใน private | ค้นข้อความใน diff สาธารณะ | แผนและ digest ไม่มีตัวอย่างคำสั่ง; ชุดทดสอบใน `tests/` มีรูปแบบคำสั่งทั่วไปตามที่จำเป็น |
