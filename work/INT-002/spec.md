# SPEC-002 · Webapp Runtime Pilot

[INT-002](intent.md) ใช้ข้อกำหนดและการอนุมัติ Gate 2 จาก [PLAN-012](../../docs/plans/plan-012-runtime-pilot-and-project-pack-binding.md)

## Requirement-to-Spec Mapping

| Requirement | Function | Acceptance |
| :--- | :--- | :--- |
| URD-001 | FS-001 | หน้า HTML มีหัวข้อ Runtime Pilot, ลิงก์ Contact ไป #contact และ section id contact ตรวจอย่างน้อยหนึ่ง test และไม่มี fail, error หรือ skip |
| URD-002 | FS-002 | Verifier คืน exit 0 เมื่อ registry, checkout, Git SHA และ digest ของ report สอดคล้อง คืน exit 2 เมื่อไม่ตรง |

ผู้ตรวจอิสระรัน smoke test บน Git SHA เดียวกับ evidence และเทียบ oracle กับ commit ที่ Human/QA อนุมัติ
