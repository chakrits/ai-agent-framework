# PLAN-018 · คำตอบต่อรีวิวก่อน Gate 2, RCA และแผนแก้ไขระดับ workflow

> ตรวจเมื่อ 2026-12-06 11:25:48 +07 (Asia/Bangkok) บน `0861d9ef8ddddff83ee672e93a8fa1dfc56bdf33` ต่อ [รีวิว](plan-018-review.md) ของ [ร่าง PLAN-018](plan-018-enforced-governance-telemetry-personas.md) (ยังไม่ commit)
> สถานะ: **Human อนุมัติแผนแก้ไขนี้แล้ว (2026-12-06)** ร่างถูกแก้เป็น revision 2 ตาม §4–§6 โดยไม่แก้ร่างก่อนได้รับอนุมัติ เพื่อไม่ทำซ้ำรูปแบบ "แก้ก่อนรู้สาเหตุ" ของ PLAN-013

## 1. ข้อสรุป

- **Finding ทั้ง 7 ข้อและจุดบอดร่วมเป็นจริง** ผู้เขียนร่างตรวจซ้ำกับโค้ดแล้วทุกข้อ ไม่มีข้อที่เป็นเท็จ มีหนึ่งข้อที่เห็นด้วยกับ finding แต่เสนอวิธีแก้ต่างออกไปบางส่วน (I3b)
- **สาเหตุหลักไม่ใช่ความผิดพลาดรายข้อ** แต่เป็นความล้มเหลวประเภทเดียวกับ PLAN-013 ที่เกิดซ้ำภายในหนึ่งวันหลังเขียน postmortem บทเรียนถูกเก็บเป็นข้อความ แต่ไม่ได้ถูกแปลงเป็นขั้นตอนบังคับในการเขียนแผน (CA-1, CA-7 ของ PLAN-013 ยังไม่ทำ)
- **ยอมรับ ALT1 ของผู้รีวิว** คือขอ Gate 2 เฉพาะ I1 และเพิ่ม I0 (checklist การเขียนแผน) ที่ต้องผ่านก่อนส่งรีวิวรอบถัดไป ส่วนอื่นเปลี่ยนเป็น decision record ที่ Human ตัดสินทีละเรื่อง

## 2. ผลตรวจ finding (จริง / เท็จ)

| Finding | ผล | หลักฐานที่ตรวจซ้ำ |
| :--- | :--- | :--- |
| **B1** I3c รับ `Changes Requested` เป็นการอนุมัติ | **จริง** | [review template](../templates/review.template.md) ให้ค่า `Pending` (`Approved` / `Changes Requested`) เงื่อนไข "ไม่ใช่ Pending" จึงผ่านเมื่อ Human ตีกลับ และ [review-gate schema](../contracts/review-gate.schema.yaml) แยก `verdict` ของผู้รีวิวออกจาก Human sign-off ร่างไม่ได้แยกสองคำตัดสินนี้ และไม่ได้ผูกกับ revision หรือตัวตนผู้อนุมัติ |
| **B2** I2 fallback ชื่อ branch ทำให้แสดงงานผิด | **จริง** | `trace_binding.apply` ลบ `work_item` โดยตั้งใจเมื่อ checkout ไม่ตรง ตาม [GC-02](plan-014-governance-continuity.md) และงาน `INT-002` ถูก commit บน branch `codex/plan-012-runtime-verifier` (`71bde74` แก้ `work/INT-002/*`) การเดาจากชื่อ branch จะจัดงานนี้ให้ PLAN-012 |
| **M1** I3a/I3b ตรวจเร็วเกินไปและนับผิดอย่าง | **จริง** (เห็นด้วยบางส่วนกับวิธีแก้) | `validate_work_item_dir` บังคับ intent/spec/test-report/tasks พร้อมกันและเช็กแค่ว่า REVIEW มีอยู่ `INT-001 --require-review` ผ่านทั้งที่ Gate 3 ยัง `Pending` ส่วน [AGENTS.md](../../AGENTS.md) §7 นับ "a fix fails verification twice" ไม่ใช่จำนวนรอบรีวิว **ข้อเห็นต่าง:** ปัญหาของ PLAN-013 คือจำนวนรอบรีวิว จึงยังควรมีงบรอบรีวิว แต่ต้องเป็นกฎใหม่ที่ตั้งชื่อแยก และ Human ตัดสินเป็นนโยบาย ไม่ใช่สวมชื่อกฎ 2-strike |
| **M2** I4 เปลี่ยนนโยบายโดยไม่ประกาศ และไม่รักษาข้อมูลเดิม | **จริง** | T0 ตัด Plan Checkpoint ซึ่ง [constitution](../operating-model/constitution.md) §1 บังคับ, "small feature" ใน T2 ขัดกับ New Feature ใน T3, `route_state.TIERS = ("standard", "high_risk", "framework")` ถูกตรวจตอนโหลด และ `state_store` แปลง `RiskTier(...)` จาก run ที่บันทึกไว้ |
| **M3** I6 คำรับรอง "never sent to external services" ไม่เป็นจริง | **จริง** | การ inject เข้า context ส่งข้อความไปยังผู้ให้บริการโมเดล และ recorder เก็บ prompt/message/output หลัง redaction ตามรูปแบบเท่านั้น |
| **M4** I5/D3 และ I7 ไม่มีกลไกหรือหลักฐานรองรับ | **จริง** | `unrouted_write_mode` เป็นค่าเดียวใน `policy.json` (ต่อ role ต้องเปลี่ยน schema) และ role ที่ไม่รู้จัก fallback เป็น `main` generator ของ Codex ผูก PreToolUse กับ `Bash\|apply_patch` เท่านั้น ส่วนการมี rule `ask` ใน settings ยังไม่พิสูจน์ว่า host หยุดรอจริง |
| **M5** I8 back-test ไม่มี key และค่าคาดหวัง | **จริง** | "one record per closed work item" ไม่ครอบคลุม PLAN, [postmortem PLAN-013](plan-013-postmortem.md) ระบุข้อมูลบางรอบไม่ครบ และ trace เก่าเก็บ reason เป็นข้อความ ไม่มี rule ID |
| **จุดบอด** "route never initialised" และตัวหารสถิติ | **จริง** | ผู้เขียนร่างตรวจเพียงว่าไม่มีไฟล์ใน checkout หลักและ worktree ปัจจุบันในวันตรวจ ไม่ได้ตรวจ worktree ที่ถูกลบไปแล้ว ข้อความที่ถูกต้องคือ "ไม่พบ route ใน checkout หลักและ worktree ที่มีอยู่ ณ 2026-12-06" ส่วน 7,364 กับ 7,478 เป็นคนละ snapshot ต้องระบุเวลาและตัวหาร |

## 3. RCA: ทำไมร่างจึงมี defect เหล่านี้

ใช้หลัก "แต่ละ finding เกิดจากขั้นตอนใดที่ขาดไป" ไม่ใช่ "ข้อความใดผิด"

| Root cause | Finding ที่เกิดจากสาเหตุนี้ | ซ้ำกับ PLAN-013 |
| :--- | :--- | :--- |
| **RC-A ไม่ทำบัญชี contract ก่อนเขียนเกณฑ์** เขียนเกณฑ์จากเจตนา ไม่ได้เปิดดู enum, schema, test และข้อกำหนดเดิมที่ increment แตะ | B1 (Decision enum), B2 (GC-02), M1 (validator, ข้อความ 2-strike), M2 (TIERS, RiskTier), M4 (matcher ของ Codex) | RC2 (แก้แบบแทนที่ โดยไม่ดูของเดิม) |
| **RC-B เกณฑ์ตรวจโครงสร้าง ไม่ได้ตรวจพฤติกรรม** "มี heading", "settings มี ask", "100% มี work_item" เป็นตัวแทนที่ทำให้ผ่านได้ด้วยการเดา | B2, M4, M5, persona criteria | RC3 (corpus ของผู้เขียนเอง) |
| **RC-C ไม่มีกรณีลบในเกณฑ์** ไม่ได้ถามว่า "กฎนี้ทำให้สิ่งที่ Human ปฏิเสธกลายเป็นเขียวได้ไหม" | B1, M1 | RC1 (ไม่มีเกณฑ์ monotonic) ซึ่งร่างใส่ไว้เฉพาะ guard ไม่ได้ขยายไปยัง gate |
| **RC-D คำอ้างเกินหลักฐาน** คำว่า never, 100%, all โดยไม่ระบุขอบเขต | จุดบอด, M3 | RC5 (รายงานเกินหลักฐาน) **ซ้ำตรงตัว** |
| **RC-E ขอบเขตต่อ Gate ใหญ่เกินไป** รวม 9 increment และการเปลี่ยนนโยบาย (tier, profile) เข้ากับงานวิศวกรรมใน Gate เดียว ทำให้รีวิวต้องตรวจทุกอย่างพร้อมกันและหาจุดผิดได้มาก | ทุกข้อ | RC4 (ไม่มี triage/stop rule) |

**Root cause เหนือสาเหตุทั้งห้า:** บทเรียนของ PLAN-013 อยู่ใน postmortem ในรูปข้อความ แต่ไม่มีขั้นตอนใดในการเขียนแผนที่บังคับให้ใช้บทเรียนนั้นก่อนส่งรีวิว ผู้เขียนคนเดิมจึงทำผิดแบบเดิมในวันถัดมา ซึ่งเป็นปัญหาเดียวกับที่ PLAN-018 อ้างถึง ("กฎด้าน process เป็นเอกสารล้วน")

## 4. แผนแก้ไขระดับ workflow (ไม่ใช่แค่ทำให้รีวิวผ่าน)

### W1 · บัญชี contract ก่อนเขียนเกณฑ์ (แก้ RC-A)
ทุก increment ต้องมีตาราง "ก่อน/หลัง" ที่อ้าง `file:line` ของ enum, schema, test และข้อกำหนดเดิมที่แตะ (เช่น GC-xx, constitution §) และระบุว่าข้อมูลที่บันทึกไว้แล้วยังอ่านได้หรือไม่ ถ้าไม่มีตารางนี้ ห้ามเขียนเกณฑ์

### W2 · เกณฑ์แบบพฤติกรรม คู่กับกรณีลบ (แก้ RC-B, RC-C)
แต่ละเกณฑ์มี 4 ส่วน: **พฤติกรรมที่ต้องเกิด · กรณีที่ต้องยังล้มเหลว · oracle ที่ไม่ได้มาจากผู้เขียน (contract เดิม, fixture จาก Human, host จริง) · รูปแบบหลักฐาน**
และขยาย monotonic จาก guard ไปยัง gate: **"สิ่งที่ base หรือ Human ปฏิเสธ ต้องยังปฏิเสธ"**

### W3 · วินัยของคำอ้าง (แก้ RC-D)
ตัวเลขต้องมีเวลา snapshot, store และตัวหาร คำว่า never, all, 100% ต้องมีหลักฐานครอบคลุมทั้งขอบเขต มิฉะนั้นเขียนเป็นข้อความที่จำกัดขอบเขต คำรับรองด้านความเป็นส่วนตัวต้องระบุว่าข้อมูลไปถึงใคร

### W4 · ตรวจตัวเองแบบโต้แย้งก่อนส่งรีวิว
ใช้มุมมองแบบ Contrarian ("กฎนี้รับรองสิ่งตรงข้ามกับคำตัดสินของ Human ได้ไหม") และ First principles ("เพิ่มเปอร์เซ็นต์ด้วยการเดาได้ไหม") ผ่าน skill `council-pressure-test` แล้วบันทึกไว้ในแผน ว่าข้อใดผู้เขียนพบเองและข้อใดผู้รีวิวพบ

### W5 · หนึ่ง Gate ต่อหนึ่งเรื่อง (แก้ RC-E)
PLAN-018 กลายเป็นแผนแม่ที่มีดัชนีและการควบคุม W1–W7 ส่วนงานวิศวกรรมเสนอทีละ packet (เริ่มที่ I1) ส่วนการเปลี่ยนนโยบาย (tier, งบรอบรีวิว, human profile, การยืนยัน Gate 3) ทำเป็น decision record ให้ Human ตัดสินก่อน แล้วจึงเขียน packet วิศวกรรม

### W6 · งบรอบรีวิวของ PLAN-018 เอง
แต่ละ packet มีงบรีวิว 2 รอบ ถ้ารอบที่ 2 ยังพบ Blocker หรือ Major ในประเภทเดียวกัน ให้หยุดแล้วทำ RCA ใหม่และเสนอขอบเขตใหม่ ห้ามแก้รอบที่ 3 ต่อทันที

### W7 · ปิดวงจรการเรียนรู้
หลังแต่ละรอบรีวิว ให้จดว่า finding ใดที่ checklist W1–W4 ควรจับได้แต่ไม่จับ แล้วเพิ่มข้อนั้นเข้า checklist ทุก finding ของรอบนี้ถูกจัดเข้า RC-A ถึง RC-E แล้ว (§3)

### I0 · ทำให้ W1–W4 บังคับใช้ได้
เพิ่มหัวข้อบังคับใน [plan template](../templates/plan.template.md): "Contract inventory (before/after)", "Criteria (behaviour · must-still-fail · oracle · evidence)", "Claims scope", "Self-review findings" และให้ `validate-pr-governance.py` ตรวจว่าแผนที่อยู่ใน PR ของ framework มีหัวข้อเหล่านี้ งานนี้เป็นการเปลี่ยน template และ validator จึงต้องผ่าน Gate 2 ด้วย (ปิด CA-1 ของ PLAN-013)

## 5. การแก้ร่างราย finding (จะทำหลังได้รับอนุมัติแผนนี้)

| Finding | การแก้ในร่าง v2 | ประเภท |
| :--- | :--- | :--- |
| I1 (เก็บไว้) | เกณฑ์ 3 ชั้น: (1) guard ตัดสินเหมือนเดิมทุก decision (differential กับ baseline และ guard ล่าสุดของ PLAN-016) (2) agent ได้รับ warning เฉพาะ host ที่พิสูจน์แล้วด้วย fixture จริง และแยกระหว่าง "hook ส่ง output" กับ "agent เห็น" (3) trace บันทึก warning ที่ผ่าน redaction โดยมีกรณี read ปกติ, warning, deny และ trace ปิด | Gate 2 packet แรก |
| B1 · I3c | รับเฉพาะ Human `Approved` ที่ผูกกับ head SHA จากตัวตนที่ผู้เขียน PR แก้เองไม่ได้ (ตัวเลือก: GitHub environment ที่มี required reviewer, label ที่ตรวจผู้ใส่ผ่าน API, หรือ sign-off commit แยกที่ตรวจ revision) พร้อมกรณีลบ: decision หาย, ตีกลับ, คนละงาน, code เปลี่ยนหลังอนุมัติ | Decision record → packet |
| B2 · I2 | แยก I2a rule IDs (ทำได้ก่อน) ออกจาก I2b attribution ลำดับความเชื่อถือ: route > binding > ไม่มีค่า ชื่อ branch เป็นได้แค่ `work_item_hint` ซึ่งห้ามใช้ใน export เป้าหมายคือ 100% ของ event ที่เข้าเกณฑ์ และ 0 event นอกขอบเขต | packet แยก |
| M1 · I3a/b | ตรวจ artifact ตาม stage ของ route แทนการตรวจทุกอย่างทุก PR ส่วน 2-strike (นับความพยายามแก้ที่ล้มเหลว) และงบรอบรีวิว (กฎใหม่) แยกเป็นสองกฎ | Decision record (งบรอบรีวิว) → packet |
| M2 · I4 | decision record มีตารางก่อน/หลังต่อ work type ระบุทุกข้อที่เปลี่ยนนโยบาย (เช่น T0 ไม่มี Plan Checkpoint) ให้ Human ตัดสิน รักษา Gate 1 ของ feature จนกว่าจะอนุมัติ อ่านค่า `standard/high_risk/framework` และ `RiskTier` เดิมได้ และทดสอบ rollback หลังเขียนค่าใหม่ | Decision record |
| M3 · I6 | ใช้ D5 แบบ opt-in แสดงตัวอย่างสิ่งที่จะเข้า context ใช้เฉพาะ field ที่อนุญาต และเขียนคำรับรองให้ตรง: "ไม่ commit, ไม่บันทึกใน trace แต่ถูกส่งไปยังผู้ให้บริการโมเดลในฐานะ context" ทดสอบ SessionStart, prompt ที่สะท้อนกลับ, debug trace, export และทดสอบว่า preference เปลี่ยนสิทธิ์หรือ gate ไม่ได้ | Decision record → packet |
| M4 · I5/I7 | I5: เปลี่ยน schema เป็นค่าต่อ role กำหนดตัวชี้วัด rollout (eligible writes ต่อ host/role, อัตราขวางงานที่ควรอนุญาต, เกณฑ์ rollback, เจ้าของ waiver, unknown role) I7: ตาราง host ที่รองรับ และหลักฐานการ allow/deny จริงบน fixture ที่ไม่มีผลข้างเคียงภายนอก ระบุ Codex ว่า "ยังไม่รองรับ" ถ้าพิสูจน์ไม่ได้ | packet หลัง I1 มีข้อมูล |
| M5 · I8 | key `PLAN-xxx`/`INT-xxx`, แหล่งข้อมูลและช่วงวัดต่อ field, ค่า `unknown`/`partial`, นับ event ที่โดนหลายกฎอย่างไร, export ซ้ำต้องได้ผลเดิม และ back-test PLAN-013 กับค่าคาดหวังที่เขียนไว้ก่อน (รอบที่ไม่มี token ต้องเป็น `unknown`) | packet ท้ายสุด |
| ขอบเขต GitLab | รุ่นแรกระบุว่าบังคับบน GitHub เท่านั้น จนกว่า MR pipeline จะเรียก validator เดียวกันพร้อม fixture และกำหนดผู้มีอำนาจให้ waiver รวมถึงข้อที่ห้ามยกเว้น | ทุก packet ที่แตะ CI |
| จุดบอด | แก้ข้อความ Problem §1 และสถิติให้มีเวลา snapshot, store และตัวหาร | ร่าง v2 |

## 6. รอบ 2: ผลตรวจ, RCA และการกำหนดขอบเขตใหม่ (W6/W7)

ตรวจเมื่อ 2026-12-06 หลัง [รีวิวรอบ 2](plan-018-review.md#รอบ-2--แผน-v2-และคำตัดสินสำหรับ-i1) ของ revision 2

| Finding | ผล | หลักฐานที่ตรวจซ้ำ |
| :--- | :--- | :--- |
| **R2-M1** C1 บังคับ deny = exit 2 ซึ่ง Antigravity ไม่ใช้ | **จริง** | `test_agy_hooks.py:128-144` บังคับ exit 0 และ JSON `decision=deny` ที่ reason ขึ้นต้นด้วย `BLOCKED:` ส่วน fail-closed ของ Antigravity ก็คืน exit 0 พร้อม deny (`sdlc_hook.py:_fail_closed`) |
| **R2-M2** context ที่ส่งเข้าโมเดลมี path | **จริง** | `guard.decide` กับ patch สองไฟล์ให้ 2 warnings ที่มีชื่อไฟล์เต็ม และ `redact.redact` คืนชื่อ `customer-label-DEMO` ครบ |
| C5 หน่วยนับไม่ชัด | **จริง** | หนึ่ง tool call ได้ 2 รายการ warning ส่วน trace รุ่นเก่าไม่มีข้อมูล (ไม่ได้แปลว่าเป็นศูนย์) |
| C3 คำอ้างรายเวอร์ชัน | **จริง** | hook รับเพียง `--platform claude` ไม่รู้เวอร์ชันของ host จึงใช้เงื่อนไขรายเวอร์ชันตอนทำงานจริงไม่ได้ |
| W3 "always in the trace" | **จริง** | `record` คืนค่าทันทีเมื่อ level เป็น `off` และ `safe_record` กลืน exception |

**ตาม W6:** ทั้งสอง Major อยู่ในประเภทที่พบแล้วในรอบแรก (RC-A บัญชี contract และ RC-D ขอบเขตผู้รับข้อมูล) จึงหยุด ไม่แก้รายข้อ และทำ RCA ก่อน

**RCA (W7): ทำไม W1–W4 ที่เพิ่งเพิ่มเข้ามาไม่จับข้อเหล่านี้**

| สาเหตุ | กลไกที่พลาด | ข้อที่เพิ่มเข้า W |
| :--- | :--- | :--- |
| **RC-F บัญชีเป็นรายการ ไม่ใช่ตาราง adapter × ผลลัพธ์** W1 มีแถวของ Antigravity แต่ยกมาเฉพาะ oracle ของ allow เกณฑ์ C1 จึงเขียนจากพฤติกรรมของ Claude แล้วใช้กับทุก host | สับสนระหว่าง "การตัดสินของ guard" กับ "รูปแบบการส่งผลของ adapter" | W1: ทุกเกณฑ์ที่อ้างถึง output ต้องมีตาราง adapter × {allow, warning, deny, internal error, trace off, recorder ล้มเหลว} ที่อ้าง oracle ของทุกช่อง |
| **RC-G ระบุผู้รับ แต่ไม่ระบุ payload ต่อผู้รับ** W3 ระบุว่า trace และผู้ให้บริการโมเดลได้รับข้อมูล แต่เกณฑ์ตรวจ redaction เฉพาะที่ trace | ตรวจที่ผู้รับคนแรกแล้วถือว่าครอบคลุมทั้งหมด | W2/W3: ตาราง payload ต่อผู้รับ พร้อม fixture ที่ฝัง marker สมมติ ซึ่งต้องไม่ปรากฏในผู้รับที่ไม่ควรได้ |
| **RC-H คำอ้างที่ส่วนที่บังคับใช้สังเกตไม่ได้** เงื่อนไขรายเวอร์ชัน และหน่วยนับที่ไม่ได้นิยาม | เขียนเงื่อนไขจากมุมผู้ทดสอบ ไม่ใช่จากข้อมูลที่ hook มีตอนทำงาน | W3: เงื่อนไขทุกข้อต้องสังเกตได้โดยส่วนที่บังคับใช้ ตัวเลขทุกตัวต้องนิยามหน่วยและค่าเมื่อไม่มีข้อมูล |
| **RC-I self-review แบบคำถามอิสระไม่เป็นอิสระ** W4 ถามคำถามตาม lens แล้วผู้เขียนตอบจากสิ่งที่คิดไว้แล้ว จึงไม่พบช่องที่ไม่ได้คิด (ซ้ำ RC3 ของ PLAN-013) | ใช้ผู้เขียนเป็น oracle ของตัวเอง | W4: self-review ต้องเติมตาราง W1/W2 ให้ครบทุกช่องแบบกลไก ไม่ใช่ตอบคำถามเปิด |

**การกำหนดขอบเขตใหม่:** I1 เหลือการบันทึกและสรุป warning (record-only) ไม่เปลี่ยน output ของ adapter ใดเลย การส่ง warning เข้าโมเดลย้ายไป packet I1b ซึ่งต้องใช้ข้อความคงที่ที่ไม่มี path, หลักฐาน marker และสถานะของ host ที่ไม่รู้จักเป็น record-only ตามข้อเสนอของผู้รีวิว รีวิวรอบ 3 ของแผนเป็นรอบที่ 2 ของ I1 (รอบ 1 ของแผนรีวิวทั้งชุด v1) จึงเป็นรอบสุดท้ายของ I1 ตามงบ W6 ถ้ายังพบ Major ประเภทเดิม จะหยุด I1 แล้วส่งเรื่องกลับให้ Human ตัดสิน

## 7. รอบ 3: ผลรีวิวและเงื่อนไขหลักฐานหลัง build

[รีวิวรอบ 3](plan-018-review.md#รอบ-3--แผน-v3-หลังปรับขอบเขต-i1) (2026-12-06 11:59:14 +07) ตรวจแผน revision 3 blob `d112f4aa520ca29bcab86a65178a12e9ab5caf42` ซึ่งตรงกับไฟล์ปัจจุบัน (`git hash-object`) **Verdict: พร้อมให้ Human พิจารณา Gate 2 เฉพาะ I1** ไม่มี Blocker หรือ Major ใหม่ จึงจบภายในงบ W6 (I1 ใช้ 2 รอบ)

ผู้เขียนไม่แก้แผนหลังรีวิว เพื่อให้ Gate 2 อ้าง blob ที่ถูกรีวิวได้ตรงตัว ข้อกำกับ 3 ข้อจากรีวิวถือเป็น **เงื่อนไขผูกพันของ Gate 2** และใช้ตรวจรับหลัง build

| ข้อกำกับ | ตรวจซ้ำ | สิ่งที่ต้องส่งใน Gate 3 packet ของ I1 |
| :--- | :--- | :--- |
| G2-1 · C1 "same reasons" พิสูจน์ด้วย fuzz ไม่ได้ | **จริง** `guard_diff_fuzz.py` เก็บเฉพาะ `.allowed` (บรรทัด 158) และนับเฉพาะ deny → allow กับ allow → deny ของกลุ่ม everyday | diff ที่แสดงว่า logic และ policy ที่ใช้ตัดสินไม่เปลี่ยน และการเทียบ `allowed` กับ `reasons` ของ base/candidate บน fixture เดียวกันใน `tests/test_hook_warnings.py` ถ้า PLAN-016 merge ก่อน ให้ใช้ฐานหลัง merge และรายงานการเทียบกับฐานเก่าแยกต่างหาก |
| G2-2 · marker ต้องระบุได้ว่ามาจาก field ไหน | **จริง** `show --json` พิมพ์ event เต็ม (บรรทัด 166-168) ซึ่งเป็นผู้อ่าน local ที่ไม่อยู่ในตารางผู้รับ | marker คนละค่าใน warning, reason และ command ตรวจว่า marker ของ warning ไม่อยู่ใน summary, summary JSON และ export ส่วน `show --json` บันทึกเป็นผู้อ่าน local ที่ได้เห็น event เต็มตามเดิม และฟิลด์ warning ในรายงานสรุปเป็นตัวเลขเท่านั้น |
| G2-3 · ผลคาดหวังของ mixed store | ใช้ตามรีวิว | PreToolUse 4 รายการ (allow + 2 warnings, deny + 1 warning, read + `[]`, event รุ่นเก่าไม่มี key) ต้องได้ `warning_items=3`, `allowed_calls_with_warning=1`, `denied_calls_with_warning=1`, `events_with_warning_data=3` ทั้งใน summary ข้อความ, JSON และ Markdown export ของ work item เดียวกัน |

**W7 จากรอบ 3** (เพิ่มเข้า checklist ของ I0)
- **RC-J หลักฐานต้องสังเกตคุณสมบัติที่อ้างได้** C1 อ้าง "same reasons" แต่เครื่องมือที่ระบุเป็นหลักฐานเห็นเฉพาะ `allowed` → เพิ่มคอลัมน์ "เครื่องมือหลักฐานสังเกตอะไรได้" ในตาราง W2
- **RC-G (ขยาย)** ตารางผู้รับต้องรวม **ผู้อ่านทุกตัวของ store** ไม่ใช่เฉพาะ output ที่ packet แก้ (เช่น `show --json`)

## 8. ลำดับถัดไป

1. Human พิจารณา Gate 2 ของ I1 ตาม [Gate 2 request](plan-018-enforced-governance-telemetry-personas.md) พร้อมเงื่อนไข G2-1 ถึง G2-3
2. ถ้าอนุมัติ: commit แผน รีวิว และ response บน branch ของ PLAN-018 แล้วเริ่ม build I1 (ไฟล์ protected ให้ maintainer commit ด้วย `SDLC_ALLOW_PROTECTED=1`)
3. หลัง I1: packet I0 (checklist W1–W4 พร้อม RC-F ถึง RC-J) ก่อน packet อื่น
4. Decision record DR-1 ถึง DR-6 ทำทีละเรื่องเมื่อ Human พร้อม
