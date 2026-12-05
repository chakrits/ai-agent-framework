# Change Digest · PLAN-014 Governance Continuity

- **Work Item / Branch:** `PLAN-014` · `codex/plan-014-governance-continuity`
- **Date (Asia/Bangkok):** 2026-12-04 22:23:31 +07
- **Target Audience:** Human Maintainer / Reviewer

## 1. What & Why

เมื่อ Codex ทำงานหลาย checkout ในแชตเดียว trace เคยอ้าง branch ที่ hook เริ่มทำงาน ทำให้กรองหลักฐานตาม INT แล้วได้ศูนย์ ทั้งที่มีผลทดสอบบันทึกอยู่ อีกด้านหนึ่ง Orchestrator เคยข้าม Plan Checkpoint ใน Standard และเลือก lightweight review ให้ docs/tests ความเสี่ยงสูง การเปลี่ยนนี้ช่วยให้ Agent กลับมาทำงานจากแผนเดิม เก็บหลักฐานตาม checkout และรออนุมัติก่อนเริ่มแก้งาน

## 2. Files Changed

| ส่วน | สิ่งที่เปลี่ยน |
| :--- | :--- |
| `scripts/sdlc_guard/` และตัวสร้าง adapter | เพิ่มการลงทะเบียน checkout ต่อ session, ยืนยัน Git identity, จับคู่เหตุการณ์ก่อนและหลังรัน, และคืนคำแนะนำกลับไปอ่านแผนเมื่อเริ่มหรือ resume |
| `orchestrator/` | เพิ่ม Plan Checkpoint ก่อนขั้น authoring ใน Standard, ตรวจลำดับอนุมัติ และรักษา project pack เดิมหลัง pause |
| Workflow, reviewer และเอกสาร | อธิบายการตรวจ Plan Packet และเปิด full review สำหรับ docs/tests ที่มีความเสี่ยงสูง แก้ข้อความใน diagram source และ HTML ให้ตรงกัน |
| `tests/` | ตรวจจุดหยุดก่อนเขียน การกู้ run การปฏิเสธ gate/role/scope/pack ผิด และการกรอง trace ข้าม checkout |

## 3. How It Works

1. Agent ตรวจงาน, checkout, HEAD, หลักฐานอนุมัติ และจุดหยุดจาก Plan Packet หรือแผน Work Item เมื่อเริ่มหรือกลับมาทำต่อ
2. Human ผูก session กับ checkout ที่อนุมัติใน trace store เดียวกับ hook แล้ว trace ระบุ INT จาก Git checkout จริง ผลคำสั่งต้องจับคู่กับเหตุการณ์ก่อนรันใน scope เดียวกัน
3. Orchestrator หยุด Standard route ที่ Plan Checkpoint ก่อนแก้ไฟล์ หลังผู้มีบทบาทและ scope ถูกต้องอนุมัติ จึงทำขั้นต่อไปด้วย pack เดิม

## 4. Try It Yourself

```sh
SDLC_TRACE_LEVEL=off python3 -m unittest discover -s tests -p test_trace.py -k scoped_trace
SDLC_TRACE_LEVEL=off python3 -m unittest discover -s tests -p 'test_*orchestrator*.py'
python3 scripts/sync-adapters.py --check
```

## 5. Verified Evidence

- [Framework Spec และ Gate 2](../plans/plan-014-governance-continuity.md)
- macOS local verification รัน unittest 262 รายการ ผ่าน 259 ข้าม 3 รวมกรณี Codex fixture สอง Work Items, checkout ที่ไม่ได้ลงทะเบียน, ผลที่ไม่มีคู่, Git repo ที่ถูกแทนที่ และ state ที่อ่านไม่ได้
- Adapter parity, context budget และ contract validation ผ่าน Contract evals ผ่าน 10/10
- ทดสอบ Codex จริงแล้วทั้งหลัง resume และ manual compaction แต่ละรอบได้ 4 events จาก 2 คำสั่งของ INT-002 ส่วนคำสั่งควบคุมใน PLAN-014 ถูกกรองออกจาก summary และ export ดูรายละเอียดใน [หลักฐาน live](../plans/plan-014-governance-continuity.md#live-codex-evidence--2026-12-04-07)
- ทดสอบ handler โดยตรงแล้วส่งคำเตือนให้กลับไปตรวจแผนได้ แต่ trace ของ Desktop รอบนี้ยังไม่พบ `SessionStart(source=compact)` จึงยังยืนยันการส่งคำเตือนถึง Agent หลัง compaction ไม่ได้ หลักฐานที่ยังขาดสำหรับ Gate 3 คือ trace export ของ INT เฉพาะ PLAN-014 และผล CI
