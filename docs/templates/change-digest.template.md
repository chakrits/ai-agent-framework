# Change Digest (Human-Friendly Walkthrough — ELI10)

> เขียนเป็นไฟล์ก่อนเปิด PR/MR สำหรับงาน High-Risk และ Framework (งาน Standard ใช้ส่วน ELI10 สั้น ๆ ใน PR/MR description แทน) เพื่อให้ Human เข้าใจภาพรวมทั้งหมดได้ง่ายภายใน 2–3 นาที (ปรับความละเอียดตามขนาดงาน)

- **Work Item / Branch:** `INT-xxx` (`feat/INT-xxx-<slug>`)
- **Date (`Asia/Bangkok`):** `YYYY-MM-DD HH:mm:ss +07`
- **Target Audience:** Human Maintainer / Reviewer / Product Owner

---

## 1. สรุปสั้นๆ แบบเด็ก 10 ขวบเข้าใจได้ (What & Why)
- **ปัญหาก่อนหน้าคืออะไร:** [อธิบายภาษาคนธรรมดา 1–2 ประโยค]
- **รอบนี้เพิ่ม/แก้ความสามารถอะไรเข้าไป:** [สิ่งใหม่ที่ระบบทำได้ตอนนี้]

## 2. รายการไฟล์ที่แก้/สร้าง และเหตุผล (Files Changed)
| ไฟล์ | ทำอะไรกับไฟล์นี้ | เปลี่ยนเพื่อใช้กับงานอะไร |
| :--- | :--- | :--- |
| `path/to/file` | [เพิ่มฟังก์ชัน / แก้กฎ / ย้ายที่] | [เหตุผลที่เชื่อมกับเป้าหมายงาน] |

## 3. แนวคิดและขั้นตอนการทำงานเบื้องหลัง (How It Works)
1. [ขั้นที่ 1: เริ่มจากจุดไหน รับค่าอะไร]
2. [ขั้นที่ 2: ตัดสินใจหรือแปลงข้อมูลอย่างไร]
3. [ขั้นที่ 3: ผลลัพธ์ปลายทางและกลไกป้องกันพลาด]

## 4. ลองใช้งาน / ทดสอบเองได้อย่างไร (Try It Yourself)
```bash
# คำสั่งสั้นๆ ให้คนลองรันดูผลจริงได้ทันที
```

## 5. หลักฐานอ้างอิงที่ตรวจผ่านแล้ว (Verified Evidence)
- **Specs / Review:** `work/<INT-xxx>/intent.md`, `spec.md`, `REVIEW.md`
- **Checks Executed:** `[ระบุคำสั่งและยอด pass/fail/skip จริงหลังแก้ครั้งสุดท้าย]`
- **Condition-to-Evidence Mapping (Gate 2 / Framework PRs):**

| Condition / Decision | Required Evidence | Observed Result / Ref |
| :--- | :--- | :--- |
| `D1` | `[หลักฐานอ้างอิงที่ตรวจผ่านแล้ว]` | `[ผลลัพธ์ / ลิงก์]` |
