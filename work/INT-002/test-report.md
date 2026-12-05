# QAR-002 · Webapp Runtime Pilot

## Section 1: Header Information
INT-002 · SPEC-002 · framework verifier ทดสอบกับ Git fixtures แล้ว ผลรัน pilot ที่ SHA จริงยังรอการยืนยัน

## Section 2: Scope & Objectives
ตรวจ HTML หน้าเดียวและความสอดคล้องของหลักฐานกับ checkout

## Section 3: IPO Matrix (Input -> Process -> Output)
FS-001 อ่าน index.html และตรวจหัวข้อ/ลิงก์/ปลายทาง FS-002 ตรวจ registry, Git metadata และ smoke evidence

## Section 4: High-Level Scenario (Happy Case Flow)
ตรึง oracle → รัน smoke test บน app SHA → ตรวจ registry และ report

## Section 5: Happy Case Test Scenarios (Detailed Level)
เปิด smoke runner จาก app root แล้วส่ง report ของ app SHA เดียวกันเข้า verifier

## Section 6: Test Case Design (Happy Case + Negative Case)
| Test Case ID | Scenario | Expected |
| :--- | :--- | :--- |
| TC-HC-001 | HTML มี Runtime Pilot, Contact และ contact section | runner exit 0 และ tests_run มากกว่า 0 |
| TC-NEG-001 | ยังไม่มี index.html | runner exit 1 และมี test failure |
| TC-HC-002 | registry, checkout และ report สอดคล้อง | verifier exit 0 |
| TC-NEG-002 | checkout, report hash หรือผล smoke ไม่ตรง contract | verifier exit 2 |

## Section 7: Negative Test Coverage
ยืนยัน test-first ใน repo ลูกแล้ว runner คืน exit 1, รัน 1 test, fail 1, error 0, skip 0 เพราะยังไม่มี index.html ส่วน framework tests ครอบคลุม checkout ผิด repo, report ถูกแก้, รันศูนย์ tests และ skip

## Section 8: BVA / EP
ศูนย์ tests ต้อง fail ส่วน test ที่รันอย่างน้อยหนึ่งตัวและไม่มี skip ใช้เป็น acceptance

## Section 9: API Test Case
ใช้ CLI แบบ host-only โดยไม่มี HTTP endpoint ใหม่

## Section 10: Risk-based Testing
ความเสี่ยงหลักคือรับข้อมูลผิด app และรายงานที่ไม่ได้รันจริง ผู้ตรวจตรวจทั้ง checkout และรันซ้ำ

## Section 11: Exploratory Session Charter
ตรวจการแปลง file URI ที่มีช่องว่าง, percent encoding และ Windows drive letter ใน CI

## Section 12: Traceability Matrix
| Requirement ID | FS Reference | SCR Reference | Test Case IDs | Status |
| :--- | :--- | :--- | :--- | :--- |
| URD-001 | FS-001 | SCR-001 | TC-HC-001, TC-NEG-001 | Covered |
| URD-002 | FS-002 | SCR-002 | TC-HC-002, TC-NEG-002 | Covered |

## Section 13: Performance & Security Test Fundamentals
Verifier ใช้ Git แบบอ่านอย่างเดียวและมี timeout ทดลอง rejection เมื่อหลักฐานอยู่นอกขอบเขต
