# PLAN-019 E1 · PR 1B · Route CLI และ Gate History

## 1. สรุป
ผู้ดูแลบันทึกที่มาของ route และคำตัดสิน Gate ได้ ระบบตรวจว่าคำอนุมัติยังใช้กับขอบเขตและลำดับ Gate ปัจจุบัน

## 2. ไฟล์ที่เปลี่ยน
- เพิ่ม Journal และ regression tests พร้อมต่อกับ Route CLI เดิม
- เก็บฟังก์ชัน retention ไว้ใน Journal การเรียกจาก trace maintenance อยู่ใน PR 1C

## 3. วิธีทำงาน
ต่อ pending/committed events ภายใต้ lock ตรวจ hash chain และลำดับคำตัดสินก่อนรับ Gate ถัดไป การใช้ CLI รุ่นเดิมยังรองรับ route v1

## 4. ทดสอบ
~~~bash
SDLC_TRACE_LEVEL=off python -B -m unittest discover -s tests -p 'test_governance*.py' -v
SDLC_TRACE_LEVEL=off python -B -m unittest discover -s tests -p test_context_sync.py -v
~~~

## 5. หลักฐาน
D1–D2 และ FS-01–03 ใช้ผล golden route matrix, drift และ gate history ผล Linux/Windows รอ CI ที่ SHA ของ PR 1B
