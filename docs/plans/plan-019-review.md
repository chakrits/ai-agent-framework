---
plan_id: PLAN-019
packet: E1
scope: PR 1
verdict: changes_requested
baseline: 3eb38949226883ad7578f44578233009f78f3453
---

# PLAN-019 E1 · Independent Review ของ PR 1

ผู้ตรวจอิสระอ่าน diff รวมไฟล์ที่ยังไม่ถูกติดตามใน worktree ที่ Maintainer apply แล้ว และรัน Governance tests เอง ผู้เขียน patch ยืนยันผลทดสอบเต็มและรวบรวมรายงานนี้ ขอบเขตครอบคลุม Snapshot, Journal, Gate History, Route CLI และ retention ตาม [แผน Gate 2](plan-019-governance-evidence.md)

## Findings

| ID | ระดับ | หลักฐานและผลกระทบ | เงื่อนไขปิด |
|---|---|---|---|
| M-01 | Major | [governance_journal.py](../../scripts/sdlc_guard/governance_journal.py#L290) ตรวจความสดของ snapshot กับทุกคำตัดสิน ถ้าแผนหรือ HEAD เปลี่ยน จะบันทึกการถอนหรือปฏิเสธแบบ record-only ไม่ได้ เมื่อ scope กลับมาตรงกับของเดิม หลักฐานไม่มีเหตุการณ์ถอนให้ผู้ตรวจใช้ | ตรวจความสดกับคำอนุมัติ ผูกการถอนและการปฏิเสธกับ snapshot เดิมโดยคง route bytes เพิ่มกรณี drift → withdraw → restore และยืนยันลำดับตัดสินจาก journal |
| M-02 | Major | [governance_journal.py](../../scripts/sdlc_guard/governance_journal.py#L306) ใช้เพดานเดียวกันกับ clear ส่วน [retention](../../scripts/sdlc_guard/governance_journal.py#L153) ลบได้เฉพาะช่วงที่ปิด run แล้ว ถ้า run ใช้เพดานจนหมด จะปิดและเข้าสู่ retention ไม่ได้ | กันพื้นที่และ sequence สำหรับธุรกรรมปิด run ทดสอบที่เพดาน byte และ sequence รวมการ prune และเริ่ม run ถัดไป กำหนดผลเมื่อ sequence หมด |
| M-03 | Major | [snapshot](../../scripts/sdlc_guard/governance_journal.py#L248) ผูก fingerprint จาก route ส่วน [approve](../../scripts/sdlc_guard/governance_journal.py#L290) ตรวจ HEAD และไฟล์ การสลับ branch ที่ชี้ commit เดียวกันยังบันทึกอนุมัติให้ snapshot ของ branch เดิมได้ | ตรวจ Git branch ปัจจุบันตอนให้ approval ภายใต้ lock ทดสอบ branch คนละชื่อที่ HEAD และ bytes เท่ากัน |
| M-04 | Major | [sdlc_route.py](../../scripts/sdlc_route.py#L184) เลือก checkpoint หรือ Gate 2 จาก tier ส่วน [Journal](../../scripts/sdlc_guard/governance_journal.py#L236) เก็บ work type, tier และ risk แยกกันโดยไม่มีผลตรวจ conflict กรณี Framework medium และ New Feature ที่ต้องมี Gate 1 และ 2 ยังขาดหลักฐานตาม FS-01 | ใช้กฎ routing ที่อนุมัติให้สอดคล้องกัน เพิ่ม golden matrix ครอบคลุมเส้นทางและกรณี conflict รวม Gate 1 และ 2 ของ New Feature |
| m-01 | Minor | [governance_evidence.py](../../scripts/sdlc_guard/governance_evidence.py#L118) เทียบไฟล์กับ HEAD จึงอาจระบุไฟล์ staged ใหม่เป็น untracked หรือแสดง clean เมื่อ staged edit ยังอยู่แต่ bytes บนดิสก์กลับมาตรง HEAD | ระบุความหมายเทียบกับ HEAD ให้ชัด หรือเพิ่มสถานะ index แยก พร้อมเก็บ digest ของ bytes จริง |

ไม่พบ Critical หรือ High finding ที่ยืนยันจากการตรวจครั้งนี้

## Council Pressure-Test

- Contrarian ตรวจว่าถอนอนุมัติได้แม้ข้อกำหนดเปลี่ยน
- Expansionist ใช้ตาราง routing แหล่งเดียวเพื่อลดผลขัดกันระหว่าง CLI กับ audit
- First Principles ตรวจ branch identity แยกจาก HEAD และ bytes
- Executor ทดสอบว่าปิด run ได้เมื่อเข้าใกล้ขีดจำกัด
- Outsider ระบุให้ชัดว่า clean เทียบกับ HEAD หรือรวม index

> A valid hash chain cannot compensate for a withdrawal that never entered the journal, or establish that two branches pointing at the same commit represent the same approval context.

## Verification

- ผู้ตรวจอิสระรัน Governance tests บน worktree จริงผ่าน 24/24 ใน 2.621s
- ชุดเต็มบน macOS รัน 436 tests ใน 58.536s และได้ OK, skipped 4
- Contract evals ผ่าน 10/10 ส่วน Plan Quality, Contract Validation, Context Budget และ Adapter Parity ผ่านทั้งหมด
- Guard differential เทียบ baseline ด้วย 10,222 คำตัดสิน พบ base-deny → candidate-allow 0 และ everyday base-allow → candidate-deny 0 ชุดคำสั่งมาจาก generator ของ repo ยังขาดหลักฐาน counterexample และ mutation ตาม W4
- ยังไม่มีผลทดสอบ Linux และ Windows สำหรับ candidate นี้
- Scope รวมเกิน 1,000 บรรทัดตาม W4 ให้แบ่ง PR ก่อนเปิดจริง ผู้ตรวจนับได้ +1,339/-18 เมื่อไม่รวมเอกสารแผน

## Gate 3

คงสถานะ changes_requested ให้แก้ M-01 ถึง M-04 ด้วย regression tests และตรวจอิสระซ้ำหลังแก้ พร้อมแนบผลตรวจตาม W4 ก่อนเสนอ Gate 3

## Independent Review รอบ 2 หลังแก้ M-01 ถึง M-04

ผลตรวจบน worktree จริงที่ baseline `3eb3894` คงสถานะ `changes_requested`

| ID | ผลตรวจรอบ 2 | หลักฐาน |
|---|---|---|
| M-01 | ปิดกรณีเดิม การถอนแบบ record-only บันทึกได้หลัง snapshot เปลี่ยน และผลถอนยังมีผลหลังคืนเอกสาร | [Regression tests](../../tests/test_governance_review_regressions.py#L24) |
| M-02 | ปิดกรณีเดิม มี reserve สำหรับ clear ทั้งด้านขนาดและลำดับ หลังใช้เลขลำดับสุดท้าย ระบบปฏิเสธการเปิด run ใหม่ใน Journal เดิมอย่างชัดเจน | [Regression tests](../../tests/test_governance_review_regressions.py#L45) |
| M-03 | ปิดกรณีเดิม การอนุมัติบน branch อื่นที่ชี้ HEAD เดียวกันถูกปฏิเสธ | [Regression test](../../tests/test_governance_review_regressions.py#L67) |
| M-04 | ปิดกรณีเดิม ตารางครอบคลุม work type, route conflict และ Gate 1 ก่อน Gate 2 ผลตรวจเรื่องลำดับหลังอนุมัติใหม่อยู่ใน M-05 | [Regression tests](../../tests/test_governance_review_regressions.py#L79) |
| M-05 | Major · เปิด การอนุมัติ Gate 1 ใหม่หลังถอนอาจทำให้ Gate 2 เก่ากลับใช้ได้ ผู้ตรวจพบว่าตัวอ่านเก็บคำตัดสินล่าสุดแต่ละ Gate และตัวตรวจ prerequisites ไม่เปรียบเทียบลำดับ | [Journal reader](../../scripts/sdlc_guard/governance_journal.py#L165) · [Gate validation](../../scripts/sdlc_guard/governance_journal.py#L371) |
| m-01 | Minor · เปิด สถานะ Git ใน snapshot ยังเทียบกับ HEAD | [Snapshot reader](../../scripts/sdlc_guard/governance_evidence.py#L118) |

**เกณฑ์ปิด M-05** ลำดับ Gate 1 approved → Gate 2 approved → Gate 1 withdrawn → Gate 1 reapproved ต้องเสนอ Gate 3 ไม่ได้จนกว่าจะมี Gate 2 ใหม่ ให้คงหลักฐานเก่าครบและคำนวณผลตามลำดับคำตัดสิน ตรวจกรณี denied ของ Gate ต้นทางด้วย

> Gate 1 approval after a withdrawal restores Gate 1. It cannot retroactively restore Gate 2 without a new recorded decision.

### ผลทดสอบรอบ 2

- ผู้ตรวจอิสระรัน Governance tests ผ่าน 31/31 ใน 4.172s และ Context Sync ผ่าน 5/5 ใน 0.863s บน worktree ที่ apply แล้ว
- ชุดเต็มบน macOS รัน 443 tests ใน 59.518s ได้ OK, skipped 4
- Contract evals ผ่าน 10/10 ส่วน Plan Quality, Contract Validation, Context Budget และ Adapter Parity ผ่านทั้งหมด
- Guard differential เทียบ `3eb3894` ด้วย seed 7 และ n 3000 ได้ 10,222 คำตัดสิน มี deny → allow 0 และ everyday allow → deny 0
- ตรวจ comparator ของ CA-1 ด้วย fixture ผลตัดสินจำลองหนึ่งรายการที่เปลี่ยน deny → allow ระบบรายงาน regression 1 และคืน exit 1 การตรวจนี้ใช้ผลตัดสินสังเคราะห์
- ยังขาด mutation ครบตาม W4, Linux/Windows และการแบ่ง PR ตามขนาด

คง Gate 3 ไว้จนกว่าจะแก้ M-05, ตรวจอิสระซ้ำ และแนบหลักฐานที่เหลือ

## Independent Review รอบ 3 หลังแก้ M-05

**M-05 ปิดแล้ว** ผู้ตรวจอิสระไม่พบ Major ใหม่ใน patch รอบนี้ ส่วนสถานะ Gate 3 ยังพักไว้ตามรายการหลักฐาน W4 ด้านล่าง

- [Journal reader](../../scripts/sdlc_guard/governance_journal.py#L171) คำนวณลำดับการอนุมัติและการถอนหรือปฏิเสธจากคู่ pending/committed ที่สมบูรณ์ [Gate validation](../../scripts/sdlc_guard/governance_journal.py#L379) ปฏิเสธ Gate ถัดไปถ้าการอนุมัติเดิมอยู่ก่อนการย้อนคำตัดสินของ Gate ต้นทาง
- [Regression tests](../../tests/test_governance_review_regressions.py#L126) ยืนยันว่าหลังถอนหรือปฏิเสธและอนุมัติ Gate 1 ใหม่ ระบบปฏิเสธ Gate 3 จนกว่าจะบันทึก Gate 2 ใหม่ ระหว่างปฏิเสธ bytes ของประวัติและ route เดิมคงอยู่ การยืนยัน Gate 1 ซ้ำโดยไม่มีคำตัดสินเชิงลบยังใช้ Gate 2 เดิมได้
- ผู้ตรวจอิสระรัน Governance tests บน worktree จริงผ่าน 34/34 ใน 5.813s และ Context Sync ผ่าน 5/5 ใน 0.966s ส่วนชุดเต็มบน macOS รัน 446 tests ใน 60.903s ได้ OK, skipped 4
- Contract evals ผ่าน 10/10 ส่วน Plan Quality, Contract Validation, Context Budget, Adapter Parity และ diff check ผ่าน
- CA-1 บน candidate หลัง apply เทียบกับ `3eb3894` ด้วย n 3000, seed 7 ได้ 10,222 คำตัดสิน พบ deny → allow 0 และ everyday allow → deny 0 ผลทดสอบ comparator ด้วย fixture สังเคราะห์ของรอบ 2 บันทึกไว้ด้านบน
- Mutation เฉพาะ M-05 ในสำเนาแยก ปิดการส่งต่อลำดับการย้อนคำตัดสินจาก Gate ต้นทางแล้ว test ถอนและ test ปฏิเสธกลับเป็น RED ส่วน test ยืนยัน Gate 1 ซ้ำยังผ่าน
- ก่อนเสนอ Gate 3 ยังต้องแนบ mutation ที่เหลือตาม W4, ผลทดสอบ Linux/Windows และแบ่งชุดส่งตามแผน ขนาด candidate ที่ตรวจคือ +1,581 / −18 เมื่อไม่นับแผนและรายงานนี้ ประเด็น Minor เรื่องสถานะเทียบกับ HEAD ยังเปิดไว้

## Human Gate 3 · PR 1A

Human อนุมัติ Gate 3 สำหรับ PR 1A ใน Codex วันที่ 2026-12-16 (Asia/Bangkok) โดยอ้าง [PR #53](https://github.com/chakrits/ai-agent-framework/pull/53) และ head `1ddef5656255dc5e7847a111b3fd5d56f495f0e4`

- [GitHub Actions run 49586434190](https://github.com/chakrits/ai-agent-framework/actions/runs/49586434190) ผ่าน 6/6 บน Ubuntu, macOS และ Windows กับ Python 3.10 และ 3.12
- GitHub ยืนยัน merge เข้า `main` เมื่อ 2026-12-16 11:25:52 +07 ที่ `e574859625cc3a0bd232a673e66b39cc93664634`
- การอนุมัติครั้งนี้ครอบคลุม PR 1A ส่วน PR 1B และ 1C มีการตรวจและ Gate 3 ของแต่ละชุด

## Human Gate 3 · PR 1B

Human อนุมัติ Gate 3 ใน Codex สำหรับ [PR #55](https://github.com/chakrits/ai-agent-framework/pull/55) ที่ head `d932ae918a5f7e5c9534c519f6f115a54cac546c`

- [GitHub Actions run 49718940015](https://github.com/chakrits/ai-agent-framework/actions/runs/49718940015) ผ่าน 6/6 บน Ubuntu, macOS และ Windows กับ Python 3.10 และ 3.12
- ขณะบันทึก PR ยังเปิดในสถานะ Draft และรอ Human merge เข้า `main`
- การอนุมัติครอบคลุม PR 1B เท่านั้น ส่วน PR 1C มีหลักฐาน CI และ Gate 3 ของชุดนั้น
