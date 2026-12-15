# PLAN-019 E1 · PR 1A · Snapshot และ Contract

## 1. สรุป
ผู้ตรวจต้องแยกเอกสารคนละฉบับได้ ชุดนี้เพิ่มการบันทึก hash ของเอกสารและกำหนดรูปแบบ Journal สำหรับชุดถัดไป

## 2. ไฟล์ที่เปลี่ยน
- เพิ่มแผน PLAN-019, schema, ตัวอ่าน snapshot แบบจำกัดขนาด และชุดทดสอบ Snapshot

## 3. วิธีทำงาน
คำนวณ SHA-256 จาก bytes จริง เทียบ Git blob ที่ HEAD และปฏิเสธ path นอกขอบเขตหรือไฟล์เกินเพดาน การเชื่อม CLI อยู่ใน PR 1B

## 4. ทดสอบ
~~~bash
SDLC_TRACE_LEVEL=off python -B -m unittest discover -s tests -p 'test_governance_snapshot.py' -v
python -B scripts/validate-contracts.py --check-defaults
~~~

## 5. หลักฐาน
D1 และ FS-02 ครอบคลุมการผูกเอกสารและตรวจขอบเขต snapshot ผล Linux/Windows รอ CI ที่ SHA ของ PR 1A
