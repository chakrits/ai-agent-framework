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
| เนื้อหาในโฟลเดอร์ใกล้ entry script ถูกรันแทนโค้ดของ framework | entry script แยกเส้นทาง import (PLAN-011) และโหลด module ของ guard ที่มีไฟล์ `.py` จาก source เท่านั้น (PLAN-013) module ที่ไม่มีไฟล์ `.py` ยังตกไปที่ตัวหาเริ่มต้นของ Python แต่ guard ไม่ import module แบบนั้น |
| allow list ของ harness อนุญาตให้รัน script ใหม่โดยไม่ถาม | allow list ระบุชื่อ script ที่ใช้จริง ไม่ใช้ wildcard ทั้งโฟลเดอร์ |

## สิ่งที่ guard ไม่ป้องกัน (ความเสี่ยงคงเหลือ)
- โครงสร้างคำสั่ง shell และรูปแบบ redirect ที่ guard ไม่วิเคราะห์ guard อ่านข้อความคำสั่งแบบ static ครอบคลุมรูปแบบที่พบบ่อยเท่านั้น
- โค้ดที่ agent รัน เช่น ไฟล์ test ใหม่ที่รันผ่าน `python3 -m unittest` เขียนไฟล์ได้โดย guard มองไม่เห็นการเขียนในโค้ด ลดได้ด้วยการจำกัดสิทธิ์ใน allow list และรีวิว diff แต่ไม่หมด ทางแก้ระดับ OS คือ sandbox ของ harness (งานศึกษาแยก)
- ขอบเขตของกฎ: กฎครอบคลุม path ใต้ root ที่ติดตั้ง hook รวม `.worktrees/<ชื่อ>/` และทุก role (role ที่ `policy.json` ไม่ระบุใช้กฎของ `default_role`) path นอก root นั้น เช่น repo ซ้อนที่มี root ของตัวเอง ไม่ถูกตรวจ ด่านที่เหลือคือ pre-commit (ซึ่งผ่อนลงถ้าตั้ง `SDLC_ALLOW_PROTECTED` เอง) และ CI
- การเปลี่ยนไดเรกทอรีที่ซ่อนอยู่ในโครงสร้างคำสั่งที่ guard ไม่วิเคราะห์ กฎ "ไม่รู้ไดเรกทอรี = บล็อก" ของ `dev-coding-agent` ครอบคลุมเฉพาะการเปลี่ยนไดเรกทอรีที่ guard อ่านออก
- allow list ของ harness ยังรับ argument บางแบบที่เปลี่ยนพฤติกรรมของ script ที่อนุญาต และไฟล์ตั้งค่าส่วนตัวของ session (`.claude/settings.local.json`) ยังไม่อยู่ใน protected globs ติดตามเป็นรหัส S2-02 และ S2-03
- รูปแบบ quoting และ redirect ที่ parser ของ guard ยังไม่ตรงกับ shell จริงทุกตัว (ติดตามเป็น S3-05 และ R3-m1 ถึง R3-m3) รวมถึงปลายทางที่เป็นตัวแปรหรือ brace expansion, redirect ของ shell ชั้นนอกที่ครอบ `bash -c`, `python -c` ที่เขียนไฟล์ และ backtick ที่ quote ไม่สมดุล และ symlink ที่สร้างในคำสั่งเดียวกับที่เขียนผ่านมัน
- คำสั่งที่ยาวเกิน 262,144 ตัวอักษรถูกปฏิเสธ (fail closed) แต่เพดานนี้**ไม่ได้รับประกันเวลา**: คำสั่งที่มี `cd` ต่อกันจำนวนมากทำให้การตัดสินช้าและใช้หน่วยความจำเป็นกำลังสอง เกิน timeout 30 วินาทีของ hook ที่ราว 32 KB (S6-03) ยังไม่ทราบว่า host ปล่อยคำสั่งต่อเมื่อ hook หมดเวลาหรือไม่
- wrapper ของ shell (`bash -c '...'` และตัวอื่น): [PLAN-020](../plans/plan-020-wrapper-inspection.md) ทำให้ guard อ่านทุกข้อความที่ wrapper ส่งต่อ ทั้งส่วนที่ตามหลังและ wrapper ที่ไม่ได้อยู่หน้าสุด (S6-02, R5-M4) ลึก 3 ชั้นและไม่เกิน 16 ข้อความ แต่ยังเหลือ: รูปแบบ argument และชื่อ shell ที่ guard ไม่รู้จัก (F1, F3), คำสั่งใต้ keyword ของ shell เช่น `then` และ `do` ซึ่งไม่ถูกตรวจทั้งที่ไม่มี wrapper (F2), และคำสั่งนำหน้าที่มี option (F4) ซึ่งเป็นการเลี่ยงที่ง่ายที่สุดของ guard และ `git diff --output=<ไฟล์>` ไม่ถูกนับเป็นการเขียน (S6-05) guard นี้จึงช่วยกันความผิดพลาดและ prompt injection แบบไม่ตั้งใจเลี่ยง ไม่ใช่การเลี่ยงที่ตั้งใจ
- ช่องที่มีมาก่อน PLAN-013 และบันทึกไว้แล้ว ไม่แก้ในแผนนี้: heredoc ที่เปิดในคอมเมนต์หรือใน quote ทำให้ส่วนถัดไปของคำสั่งไม่ถูกวิเคราะห์ (S5-03), quote ไม่สมดุลใน `$()` หรือ backtick ทำให้การอ่านแบบใหม่มองไม่เห็น redirect ที่เขียนติดกัน (S5-04), รูปแบบของ zsh ที่ guard ไม่รู้จัก (S5-05), สำเนา script ที่เปลี่ยนชื่อ (S5-06) และ wrapper ที่ไม่ใช่คำแรกของคำสั่ง (`bash -c`, `eval` หลัง `;`) ไม่ถูกแกะ (R5-M4)
- ตัวแปร `SDLC_ALLOW_PROTECTED_TOOLS` ที่ Human ฝังไว้ในไฟล์ตั้งค่า shell จะมีผลกับทุก session ตั้งเฉพาะตอนเปิด session ที่ต้องการข้าม
- ผู้ที่ควบคุม `PATH`, ตัว interpreter หรือไฟล์ตั้งค่าในเครื่องของ harness
- repo ลูกที่ checkout ซ้อนใต้ framework มี index และ hook ของตัวเอง ใช้ Human/QA review เป็นตัวคุม (ดู PLAN-012)

## ด่านที่ไม่ใช่ guard
CI บน checkout ที่สะอาด, branch protection (`protect-main`), การรีวิวอิสระ และ Human เป็นผู้ merge เพียงผู้เดียว

## หลักการเขียนเอกสารด้านความปลอดภัยของ repo นี้
repo เป็น public จุดอ่อนที่ยังเปิดอยู่บันทึกเป็นรหัสและผลกระทบสั้น ๆ ไม่ใส่วิธีทำซ้ำในไฟล์ที่ commit รายละเอียดเก็บนอก Git
