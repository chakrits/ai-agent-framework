# INT-002 · Findings จากการตรวจ Runtime Verifier

ผู้ตรวจอิสระตรวจ implementation ใน worktree PLAN-012 บน framework base `9ed1709` เทียบกับ [PLAN-012 §4.1](../../../docs/plans/plan-012-runtime-pilot-and-project-pack-binding.md#41-registry-evidence-และ-verifier) และรัน targeted suite ผ่าน 13/13 ผลนี้เป็นการตรวจระหว่างพัฒนา

| งานแก้ | เกณฑ์ตรวจรับ |
|---|---|
| Git repository identity | ยืนยันว่า app และ framework มี Git common directory คนละแห่ง เพื่อให้เงื่อนไข repo แยกเป็นจริง |
| Origin | ตรวจว่าค่าที่ Git ใช้จริงมี origin เพียงรายการเดียวและเป็น local origin ที่ลงทะเบียน |
| Clean checkout | ตรวจสถานะ submodule อย่างชัดเจนและคงพฤติกรรมเดิมสำหรับ repo ปกติ |
| Git configuration trust | กำหนดและตรวจขอบเขต git config ที่ verifier รองรับ ให้คำกล่าวว่า verifier ไม่รัน app code ตรงกับการทำงานจริง ข้อนี้มาจากการอ่านซอร์สและยังไม่มีหลักฐานว่ากระทบ pilot checkout |
| Evidence schema | ให้ Maintainer ตรวจและนำ patch เข้า worktree แล้วทดสอบ schema กับตัวอย่างที่ผ่านและไม่ผ่านตามแผน |

## ผลตรวจซ้ำหลังแก้สามรายการแรก

ผู้ตรวจอิสระทวนการเทียบ Git common directory, การอ่าน effective origin และการรวมสถานะ submodule แล้ว เห็นว่าการแก้ตอบข้อพบเดิมสำหรับ checkout ที่ operator เชื่อถือ ชุดทดสอบ macOS ผ่าน 14/14 เทสต์ที่เพิ่มใช้ Git จริงกับ fixture ที่ถูกต้องและยืนยันคำสั่งที่ verifier เรียก ส่วนผลต่อกรณีขอบทั้งสามมาจากการตรวจโค้ด

## ผลทดสอบ protected schema บนสำเนาชั่วคราว

นำ patch SHA-256 `a3029e85886bcd53395b9d061f881d50da53bc5b094aa72854a1ef6769b6b3ab` ไปใช้กับสำเนาของ `docs/contracts/` จาก framework base `9ed1709` แล้วตรวจด้วย `jsonschema 4.26.0` (Draft 2020-12) ตัว schema ถูกต้อง ยอมรับ [หลักฐานจริงของ pilot](runtime-evidence.json) 1 รายการและปฏิเสธข้อมูลผิดรูปแบบ 11 รายการ ครอบคลุม field หายและเกิน, version, runtime ID, commit SHA, work item ID, command ID, exit code ติดลบและแบบ boolean, artifact ref ว่าง และ digest ผิดความยาว ตรวจแล้วว่า Contract Inventory ลิงก์ไปยัง schema ใหม่

Maintainer นำ protected patch เข้า worktree แล้ว ผู้ตรวจอิสระตรวจว่าไฟล์ทั้งสองตรงกับ patch และรัน schema validation ซ้ำบน worktree จริงได้ผลเดิม งานที่ยังเปิดคือการเพิ่มตัวอย่าง schema เข้า verifier suite ตาม §4.1, การยืนยันขอบเขต Git config และ CI ตาม matrix ผล smoke test ของ app ที่บันทึกไว้ยังใช้กับ app revision เดิม
