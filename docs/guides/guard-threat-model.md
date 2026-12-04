# Guard Threat Model: สิ่งที่ guard ป้องกันและไม่ป้องกัน

> สถานะ: PLAN-013 · ใช้อ่านร่วมกับ [policy.json](../../scripts/sdlc_guard/policy.json) และ [constitution](../operating-model/constitution.md)

## guard คืออะไร
`scripts/sdlc_guard/` ตรวจ tool call ของ agent ก่อนทำงาน (hook) และตรวจ staged diff ตอน commit (pre-commit) เป็น **guardrail ไม่ใช่ sandbox** ตรวจได้เฉพาะสิ่งที่อ่านเห็นจาก tool call และข้อความคำสั่ง

## สิ่งที่ตั้งใจป้องกัน
| ภัย | วิธีป้องกัน |
| :--- | :--- |
| agent ที่ทำผิดพลาดหรือถูก prompt injection แก้ไฟล์ governance (`protected_globs`) | hook ปฏิเสธการเขียนด้วย Edit/Write และคำสั่ง shell ที่ guard อ่านออก และรูปแบบ shell ที่ guard วิเคราะห์ได้ (ไม่ใช่ทุกรูปแบบ ดูหัวข้อถัดไป) |
| `dev-coding-agent` แก้ validator, CI gate หรือ test ที่ commit แล้ว | `ci_gate_globs`, `test_code_globs` ใน role `dev-coding-agent` |
| session หลัก (`main`) แก้ไฟล์ protected โดยไม่ผ่าน Human | role `main` ถูกห้ามเขียน protected path ด้วย tool Human ตั้ง `SDLC_ALLOW_PROTECTED_TOOLS=1` ในสภาพแวดล้อมที่เปิด session เพื่อข้าม (แยกจาก `SDLC_ALLOW_PROTECTED` ที่ใช้กับ pre-commit) |
| เนื้อหาในโฟลเดอร์ใกล้ entry script ถูกรันแทนโค้ดของ framework | entry script แยกเส้นทาง import (PLAN-011) และโหลด package ของ guard จาก source เท่านั้น (PLAN-013) |
| allow list ของ harness อนุญาตให้รัน script ใหม่โดยไม่ถาม | allow list ระบุชื่อ script ที่ใช้จริง ไม่ใช้ wildcard ทั้งโฟลเดอร์ |

## สิ่งที่ guard ไม่ป้องกัน (ความเสี่ยงคงเหลือ)
- โครงสร้างคำสั่ง shell และรูปแบบ redirect ที่ guard ไม่วิเคราะห์ guard อ่านข้อความคำสั่งแบบ static ครอบคลุมรูปแบบที่พบบ่อยเท่านั้น
- โค้ดที่ agent รัน เช่น ไฟล์ test ใหม่ที่รันผ่าน `python3 -m unittest` เขียนไฟล์ได้โดย guard มองไม่เห็นการเขียนในโค้ด ลดได้ด้วยการจำกัดสิทธิ์ใน allow list และรีวิว diff แต่ไม่หมด ทางแก้ระดับ OS คือ sandbox ของ harness (งานศึกษาแยก)
- ขอบเขตของกฎ: กฎครอบคลุม path ใต้ root ที่ติดตั้ง hook รวม `.worktrees/<ชื่อ>/` และทุก role (role ที่ `policy.json` ไม่ระบุใช้กฎของ `default_role`) path นอก root นั้น เช่น repo ซ้อนที่มี root ของตัวเอง ไม่ถูกตรวจ ด่านที่เหลือคือ pre-commit (ซึ่งผ่อนลงถ้าตั้ง `SDLC_ALLOW_PROTECTED` เอง) และ CI
- ผู้ที่ควบคุม `PATH`, ตัว interpreter หรือไฟล์ตั้งค่าในเครื่องของ harness
- repo ลูกที่ checkout ซ้อนใต้ framework มี index และ hook ของตัวเอง ใช้ Human/QA review เป็นตัวคุม (ดู PLAN-012)

## ด่านที่ไม่ใช่ guard
CI บน checkout ที่สะอาด, branch protection (`protect-main`), การรีวิวอิสระ และ Human เป็นผู้ merge เพียงผู้เดียว

## หลักการเขียนเอกสารด้านความปลอดภัยของ repo นี้
repo เป็น public จุดอ่อนที่ยังเปิดอยู่บันทึกเป็นรหัสและผลกระทบสั้น ๆ ไม่ใส่วิธีทำซ้ำในไฟล์ที่ commit รายละเอียดเก็บนอก Git
