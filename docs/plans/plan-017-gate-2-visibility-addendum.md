---
plan_id: PLAN-017
parent_revision: 3
addendum_revision: 1
work_type: framework_change
risk_tier: high
status: pending_gate_2
approval_ref: null
baseline: 84f8e4374bc981fdf7d7e0aafd5d436a6b204d3a
---

# PLAN-017 · Gate 2 Addendum 1 · Visibility Contract หลัง Round 7

ร่าง 2026-12-14 11:55:13 +07 (Asia/Bangkok) · ALT2 · **รอ Human Gate 2** · Gate 3 HOLD

Human เลือก ALT2 และขอเตรียมร่างนี้ การอนุมัติ [Revision 3](plan-017-int-001-a1-alignment.md#human-gate-2-approval) ยังครอบคลุม C1–C6 เดิมเท่านั้น ผล [Round 7](plan-017-review.md) คือ `changes_requested` และ [INT-001](../../work/INT-001/REVIEW.md) ยัง `blocked_security` ตาม Round 8

### หลักฐานก่อนแก้

ผลที่ตรวจซ้ำจากสำเนา INT-001 ในรอบทบทวน Round 7 เรียง Work / Report ทั้งสองฝั่ง ใช้แถว URD-001 ที่เปลี่ยน Covered เป็น Gap เพิ่มหลังแถวแรกและคงแถวเดิมไว้

| กรณี | v0.8.0 | Candidate รอบ 6 |
|---|---|---|
| เอกสารเดิม / เพิ่ม Gap แบบ canonical | 0/0 และ 1/1 ตามลำดับ | 0/0 และ 1/1 ตามลำดับ |
| V1 · div กับ fence, V4 · U+2028 ก่อน comment, V6 · หัวข้อ Notes | 1/1 แต่ละกรณี | 0/0 แต่ละกรณี |
| V5 · ตัด pipe แรก หรือเพิ่ม quote หน้าแถว | 0/1 แต่ละกรณี | 0/0 แต่ละกรณี |

V2, V3, V7, V8 และรูปแบบอื่นใน V1/V4/V5 ที่ไม่ได้ระบุในตารางยังต้องยืนยันแยกตาม fixture ห้ามอ้างว่าตรวจครบจากผลกลุ่มเดียว

### ข้อตัดสินที่ขอจาก Human

- [ ] รับกติกา W1 สำหรับ A2.1 ข้อ 4 และการตีความหลักฐานกำกวม ยอมรับว่าเอกสารนอก subset ที่เคยผ่านอาจต้องจัดรูปแบบใหม่
- [ ] รับ W2–W4 เป็นเกณฑ์ปิด Round 7 และอนุญาตให้ทำ RCA → red tests → implementation → independent review ในขอบเขตนี้
- [ ] บันทึกคำตัดสินพร้อมผู้อนุมัติ เวลา +07 และ SHA-256 ของร่างที่ตรวจในบันทึกอนุมัติแยกต่างหาก ก่อนเริ่มงานให้ Human ยืนยัน route อ้างถึง Addendum 1 ตาม [ขั้นตอนเปลี่ยน scope](../workflow/core-bootloader.md#step-4-revalidate-the-route-before-changing-files)

หากไม่อนุมัติ ให้คง candidate รอบ 6 ไว้ตรวจสอบ ห้ามใช้ approval_ref ของ revision 3 แทนการอนุมัติส่วนเพิ่ม การอนุมัติครั้งนี้ไม่รวม commit, push, PR, merge หรือ Gate 3

## W1 Contract inventory

[สเปก FS-001/002 และ A2 ฉบับทำงาน](../../work/INT-001/spec.md) · [ตัวอ่าน Markdown](../../scripts/qa_report.py#L71) · [Work item](../../scripts/validate_work_item.py) · [Report](../../scripts/validate-contracts.py)

**หลักตัดสิน** ถ้าแยกไม่ได้ว่าข้อกำหนดหรือ Gap ถูกซ่อนจริงหรือไม่ ห้ามข้าม หากแยกไม่ได้ว่านิยาม TC มองเห็นจริงหรือไม่ ห้ามให้เครดิต กรณีที่จัดหมวดแถวหลักฐานไม่ได้ให้ปฏิเสธตรงตำแหน่งนั้น พร้อมบอกวิธีจัดรูปแบบใหม่ ข้อความทั่วไปที่ไม่เกี่ยวกับหลักฐานยังผ่านได้

| Input | Process / Validation | Output ที่เสนอ |
|---|---|---|
| บรรทัดในทุก artifact Markdown | นับ CRLF เป็นหนึ่งบรรทัด รองรับ LF และ CR เดี่ยว ห้ามใช้ U+2028, U+2029, U+0085, VT หรือ FF เป็นจุดเปิดหรือปิด block | ตัวคั่นอื่นในโครงสร้างหลักฐานที่ตีความไม่ได้ให้แจ้งบรรทัดจริงแบบ 1-based |
| Visibility ร่วม | ยกเว้นได้เฉพาะ comment จริงที่ขอบเขตชัดและ fenced example ระดับบนที่เปิดปิดครบด้วย delimiter ชนิดเดิมและยาวพอ รักษาช่องว่างแทน inline comment, odd/even escape และตัวอย่างเดิมของ R2 | ไม่รวม ID ในส่วนที่ยืนยันว่าซ่อน ไม่ต่อชิ้นส่วนเป็น ID ใหม่ กรณี delimiter ค้างที่กระทบหลักฐานให้ปฏิเสธ |
| URD-001 → FS-001, URD-002 → FS-002 | รวม URD ใน intent และ FS ใน spec จากตาราง, bullet, prose และ literal code span ทั้งบรรทัดเดียวและข้ามบรรทัดในย่อหน้าเดียว รวม single/double backticks ห้ามจับคู่ข้ามย่อหน้าหรือ block | ทุก URD ต้อง map ในสองคอลัมน์แรกของ spec ทุก FS ต้องครบทั้ง tasks และ report ถ้าขาดให้ระบุ ID ที่ผ่านการตรวจแล้ว |
| List, quote, setext, raw HTML, autolink และ container ซ้อน | คง bullet ปกติของ INT-002 เมื่อโครงสร้างพิเศษอาจกลบบรรทัดหรือเปลี่ยนความหมายหลักฐาน ให้ปฏิเสธด้วยตำแหน่ง ห้ามจับ backtick ใน attribute หรือ URL มาปิด span ใน prose | ข้อความปกตินอก evidence ผ่านได้ ไม่รับรองการ render Markdown ทั่วไป |
| Section 12 → FS-002 | ต้องมีหัวข้อ canonical เพียงครั้งเดียว จบที่ Section 13 ตาม pilot หรือ EOF เมื่อ schema อนุญาต หัวข้อระดับสองอื่นที่แทรกให้แจ้ง error ตรงหัวข้อ ห้ามละเลยแถว matrix ที่ผิดตำแหน่ง | แถว Gap, สถานะว่างหรือไม่รู้จัก และแถวสั้นต้องถูกปฏิเสธ แม้มี Covered ถูกต้องอยู่แล้ว ห้ามค้นคำว่า Gap ทั่วเอกสาร |
| ตารางหลักฐานและนิยาม TC | คงกติกา header, separator, leading pipe, optional trailing pipe และ ID ของ Rev 3 ปฏิเสธแถวหลักฐานที่ขาด leading pipe, ใช้ escaped pipe จนแบ่งเซลล์กำกวม หรืออยู่ใน quote รับเฉพาะนิยามที่มองเห็นในคอลัมน์ที่กำหนดของ Sections 5–9, 11, 13 | TC ที่อ้างต้องมีนิยามที่ถูกต้องนอกตัวอย่างหรือ container กำกวม คงความต่าง Partial ของสอง CLI |

| Adapter | Allow | Warning | Deny | Internal error | Tracing off | Recorder failure |
|---|---|---|---|---|---|---|
| Report contract CLI | 0 สำหรับ Covered ครบ และ Partial ที่อ้าง TC ถูกต้องหรือช่อง TC ว่าง | ไม่มี warning-only | 1 เมื่อรายงานผิด | nonzero แยกจาก validation | ผลเดิม | ไม่มี recorder dependency |
| Work-item CLI | 0 เมื่อ mapping และ Covered ครบ | ไม่มี warning-only | 1 เมื่อ mapping ขาด, Partial หรือรายงานผิด | nonzero แยกจาก validation | ผลเดิม | ไม่มี recorder dependency |

## W2 Behavioral criteria

ใช้สำเนาชั่วคราวของ [INT-001](../../work/INT-001/test-report.md) และ [INT-002](../../work/INT-002/test-report.md) แยกต่อกรณี ตารางนี้เรียง **Work / Report** ตรงกับ Round 7 ซึ่งสลับจากตาราง Rev 3 ในกรณีแก้ intent หรือ spec เพียงไฟล์เดียว Report ต้องยังผ่าน ข้อมูลด้านล่างเป็นผลที่ต้องการ ไม่ใช่ผลหลังแก้

| ID | Required behavior | Negative or boundary | Independent oracle and evidence | Mutation |
|---|---|---|---|---|
| V1 · B-07-1 / H2 | รักษา URD, FS และ Gap | list ที่มี fence หรือ comment, div จบก่อนหลักฐาน | แยก URD/FS ที่ไม่มี mapping 1/0 และ Gap 1/1 เทียบ fenced example จริง 0/0 | ให้ fence ภายใน container กลบแถวถัดไป |
| V2 · B-07-2 | คงรหัสใน literal span | backtick ใน autolink หรือ HTML attribute | 1/0 เมื่อ ID ขาด เทียบข้อความไม่มี ID 0/0 | จับ delimiter จาก attribute |
| V3 · B-07-3 | ไม่จับคู่ข้าม block | setext ใน list/quote และ pre | 1/0 เมื่อ obligation หาย ตรวจคู่ควบคุม R3 ที่มี mapping 0/0 | รวมคนละ block |
| V4 · H1 | ใช้ขอบเขตบรรทัด W1 | ทดสอบตัวคั่นพิเศษแต่ละตัวและ CR/LF/CRLF | URD/FS ขาด 1/0, Gap 1/1 ตรวจเลขบรรทัดและ control ปกติ 0/0 | คืน splitlines แบบเดิม |
| V5 · H3 | ไม่ทิ้งแถวหลักฐานนอก subset | escaped pipe ที่กำกวม, ไม่มี pipe นำหน้า, quote | เพิ่มและแทนแถว Gap ต้อง 1/1 เทียบ trailing pipe ที่ละได้ 0/0 | ข้ามแถวที่ไม่ขึ้นต้นด้วย pipe |
| V6 · M-07-1 / M1 | รักษาขอบเขต matrix | แทรกหัวข้อ Notes ก่อน Gap หลังแถว Covered | 1/1 ตรงหัวข้อ เทียบ Section 13 ปกติ 0/0 | จบที่หัวข้อใดก็ได้ |
| V7 · M-07-2 / M2 | ไม่นับ TC ที่ซ่อนเป็นนิยาม | อ้าง TC ที่มีนิยามเดียวใน container ทั้ง Covered และ Partial | 1/1 เทียบนิยามจริง Covered 0/0 และ Partial 1/0 | นับนิยามที่ซ่อน |
| V8 · M3 | จำกัดงานซ้ำใน list และ spec header | เพิ่มขนาด input ตาม W3 | ทั้งสองเส้นทางผ่านเกณฑ์ W3 และจับ slowdown ได้ครบ | คืนการสแกน prefix ซ้ำและ regex เดิมแยกกัน |

| Recipient | Permitted payload | Marker check |
|---|---|---|
| stdout, stderr ของทั้งสอง CLI | ชื่อ artifact, เลขบรรทัดหรือ ID ที่ถูกต้อง, เหตุผลและคำแนะนำคงที่ | ใส่ HANDOFF_CANARY ในคอลัมน์ 3, status และ token เสียแยกกัน ต้องพบ 0 ครั้งในทั้งสอง stream |
| CI, digest, trace export | ผลรวม, fixture ID, hash, ข้อผิดพลาดที่กรองแล้ว | 0 marker และ 0 แถวดิบ ห้ามแนบ raw traces |

## W3 Claim scope and resource bounds

| Data path | Proposed bound per invocation | Overflow behavior |
|---|---|---|
| รายงานและ cross-artifact | ยึดขอบเขตไฟล์เดิม ไม่มีเพดานขนาดไฟล์ใหม่ | ปฏิเสธหลักฐานกำกวมตาม W1 ห้ามตัดข้อมูลแล้วผ่าน |
| M3 · list และ spec header | เสนอเกณฑ์ทดสอบจำนวนอักขระที่ตรวจรวมการอ่านซ้ำที่ 1×, 2×, 4×, 8× ของ fixture เดียวกัน เมื่อเพิ่ม input 2 เท่า งานที่นับได้ต้องไม่เกิน 3 เท่าทุกคู่ | หากนับไม่ได้ให้บันทึกว่าไม่มีหลักฐาน ห้ามปิด M3 ด้วยการจับเวลาอย่างเดียว |

รายงานขนาดจริงและ median 7 รอบบนเครื่องเดียวกันเป็นข้อมูลประกอบ เก็บตัวอย่าง 85 KB จากรายงานเมื่อหาได้ ระบุวิธีนับที่ครอบคลุมงานใน regex หรือเปลี่ยนเป็นขั้นตอนที่ตรวจนับได้ ตรวจว่า oracle ปฏิเสธ slowdown ทั้ง 4 แบบจาก Round 7 หากต้นฉบับไม่อยู่ให้ระบุช่องว่างและส่งชุดทดแทนให้ผู้ตรวจยืนยันก่อนอ้างผล

## W4 Self-review and execution

Monotonicity: เทียบทีละ fixture และ CLI กับ v0.8.0 และ candidate รอบ 6 แยกกัน ต้องไม่มี 1 → 0 ที่ไม่ได้รับอนุมัติ บันทึกข้อยกเว้นรายกรณีพร้อมเหตุผลและหลักฐานว่าเป็น comment หรือ example จริง ตรวจ 0 → 1 ทุกรายการเทียบ W1 ทั้งสอง pilot ปกติต้อง 0/0

Shortcut: ห้ามใช้จำนวนเทสต์ผ่านหรือ fuzz ที่เทียบ candidate เดิมเพียงอย่างเดียวแทน differential กับ release ห้ามนับ crash, timeout หรือ error คนละสาเหตุเป็นผลปฏิเสธที่ถูกต้อง

1. หลังอนุมัติ ตรวจ root, branch, HEAD, route และ [fingerprints รอบ 6](plan-017-review.md) เก็บ snapshot ที่รันได้แยกจาก release ก่อนแก้ บันทึก RCA และผล red พร้อมเวลา +07 และ hash ก่อนเปลี่ยนพฤติกรรม แยกกรณีที่ทำซ้ำไม่ได้ออกจากผลยืนยัน
2. เพิ่ม fixtures ที่ทำซ้ำได้ใน [ชุดทดสอบ](../../tests/test_work_item_validator.py) คง oracle เดิมและ C1–C6 ตรวจคู่บวก/ลบและ mixed-validity ทั้ง replace/append เมื่อใช้กับแถว ตรวจ exit และสาเหตุที่ตำแหน่งจริง เก็บ seed และผลแต่ละ CLI แยกกัน
3. แก้เฉพาะสาม scripts ใน W1 ตามความจำเป็น ไม่เพิ่ม dependency, schema หรือ policy ใหม่ ไม่เปลี่ยน A1 และข้อเลื่อนเดิม อัปเดต A2, plan, tasks, digest, postmortem, trace และ review ตามผลจริง เก็บ candidate SHA หลัง commit ตาม m-02
4. รันคำสั่ง [Verification ของ Rev 3](plan-017-int-001-a1-alignment.md#verification-and-rollback) รวมทั้งสอง pilot, contract defaults, adapters, context budget, full suite, evals, plan และ PR governance ตรวจ V1–V8 กับ mutation ทีละตัว ให้ผู้ตรวจอิสระทำ code review และ security audit ซ้ำ
5. คำนวณ split ใหม่ก่อนเสนอ commit เพราะ PR 1 เดิม 994 บรรทัดและเอกสาร PR 4 เพิ่มขึ้น ตรวจ snapshot สะสมทุกก้อนและ CI 6/6 บนแต่ละ PR เมื่อเปิดแล้ว ห้ามนำผลรอบ 6 มาใช้แทน
6. หาก pilot เสีย, oracle อ่อนลง หรือพบ regression นอกขอบเขต ให้หยุดและแจ้ง Human ใช้สำเนาก่อนแก้เปรียบเทียบและย้อนเฉพาะ patch ของรอบนี้เมื่อได้รับอนุมัติ รักษางานเดิมใน worktree และคง Gate 3 HOLD จนผ่านการตรวจอิสระ
