# INT-002 Pilot Execution Plan

## สถานะหลังตรวจ pilot แบบอิสระ

- ผู้ตรวจอิสระยืนยัน app SHA `7b7bbfd882adada948cde78529e5c899c471f889` จาก checkout สะอาด ดู [ผลตรวจ](evidence/independent-pilot-review.md) และ [ผล smoke test ที่เก็บไว้](evidence/landing-smoke.json)
- กู้ bare origin ในเครื่องที่ path เดิมที่ app ตั้งไว้ โดย clone จาก app commit ที่มีอยู่ ตรวจว่าเป็น bare repo, refs ตรงกับ app และ `git fsck` ผ่าน จากนั้น Runtime Verifier ยืนยันทั้ง checkout และความสมบูรณ์ของ [หลักฐาน](evidence/runtime-evidence.json)
- Patch สำหรับ Maintainer อยู่ใน `.sdlc/handoffs/plan-012-runtime-contract.patch` และผ่าน `git apply --check` โดยมีเฉพาะ runtime evidence schema และ Contract Inventory
- หลัง Human ผูก session กับ `INT-002` และรัน smoke test จาก app root ได้ `sessions=1 events=2 blocked=0 failures=0` ตรวจแล้วว่าเป็นคู่ก่อนและหลังรันคำสั่งเดียวกัน ดู [trace summary](trace-summary.md)
- Maintainer นำ protected patch เข้า worktree แล้ว ตรวจย้อนกับ patch ตรงทั้งสองไฟล์

## หลักฐานการตรึงชุดทดสอบ

- Human Maintainer อนุมัติในแชตด้วยข้อความ “อนุมัติครับ” หลังเห็นรายการสองไฟล์และผลสแกนในคำขออนุมัติ commit แรกของ app
- ตรึงชุดทดสอบที่ app commit `ec4a0581e9199fc755313de685907eee046fdf22` เมื่อ 2026-12-05 22:04:04 +07 (Asia/Bangkok) Commit มีเฉพาะ `scripts/verify_landing.py` และ `tests/test_landing.py`
- รัน smoke test หลัง commit และก่อนเพิ่ม HTML ได้ Red ตามแผน `1 test`, `1 failure`, `exit 1` พร้อมข้อความ `index.html has not been implemented`
- เพิ่มหน้า `index.html` แล้วรันชุดเดิมจาก app root ได้ Green `1 test`, `0 failures`, `0 errors`, `0 skipped`, `exit 0` Git diff ยืนยันว่า runner และ test ตรงกับ commit ที่ตรึงไว้
- HTML ยังอยู่ใน index ผล Green รอบนี้จึงเป็นหลักฐานจาก working tree หลังอนุมัติ commit ของ `index.html` ให้ผู้ตรวจอิสระรันใหม่จาก checkout สะอาดบน SHA ของหน้า แล้วเก็บผลสำหรับ verifier
- รออนุมัติ commit เฉพาะ `index.html` โดย staged diff SHA-256 คือ `38100376c5e295192c19982b9cdcf03a90cf03e5e2bf8940200e04ddf02157ad` ผ่าน `git diff --cached --check` และไม่พบรูปแบบ secret หรือข้อมูลส่วนบุคคลที่สแกน

## บันทึกสถานะก่อน commit ชุดทดสอบ

ตรวจเมื่อ 2026-12-05 21:55:46 +07 (Asia/Bangkok) หลังได้รับคำสั่งให้เดิน pilot ต่อคู่ขนาน

- Framework root `.worktrees/PLAN-012` · branch `codex/plan-012-runtime-verifier` · fast-forward ไปที่ `9ed1709cd0ce669c892339d83dfc9ca3a3f56b19` งาน verifier ในเครื่องยังอยู่ครบ
- Target root `.worktrees/PLAN-012/runtimes/webapp` · branch `main` · ยังไม่มี commit หรือ `index.html` ใน checkout นี้
- [Gate 2 เดิม](../../docs/plans/plan-012-runtime-pilot-and-project-pack-binding.md#6-gate-2-approval) อนุมัติ Runtime Verifier + HTML pilot ขั้นถัดไปคือ Human/QA รับรอง oracle และอนุมัติ commit แรกก่อนสร้างหน้า HTML
- ตรวจ `git diff --cached --check` ผ่าน ชุด staged มีเฉพาะ `scripts/verify_landing.py` และ `tests/test_landing.py` SHA-256 ของ staged diff คือ `0adb384be05ade25fd8581b929a77c0180708ecc3ea79c02c0e8d9dc82763259` สแกนบรรทัดที่เพิ่มไม่พบรูปแบบ secret, email หรือ personal path ที่ตรวจ
- รัน `python3 -B scripts/verify_landing.py` จาก app root ได้ผล Red ตามแผนว่า `index.html has not been implemented` โดย `tests_run=1`, `failures=1`, `errors=0`, `skipped=0`, `exit_code=1`
- Protected contract ของ verifier ยังรอ maintainer ส่วน G8 อยู่ในขอบเขต Gate 2 แยก

## เส้นทางและสถานะสำหรับทำงานต่อ

บันทึกเมื่อ 2026-12-04 22:08:06 +07 (Asia/Bangkok) ให้ตรวจ Git และหลักฐานอนุมัติซ้ำเมื่อกลับมาทำงาน เปลี่ยน checkout หรือขอบเขตเปลี่ยน

| รายการ | ค่าที่ตรวจแล้ว |
| :--- | :--- |
| งานและเจ้าของ | `PLAN-012` / `INT-002` · Human Maintainer เป็นเจ้าของ Webapp pilot |
| Framework | `.worktrees/PLAN-012` · `codex/plan-012-runtime-verifier` · `HEAD` `9c801ebae0ba71a8f0cd39fc86470f2d31b273e9` มีการแก้ไขใน worktree ที่ยังไม่ commit |
| Target app | `runtimes/webapp` ภายใน worktree ข้างต้น · Git repo แยก · branch `main` ยังไม่มี commit หรือ `HEAD` |
| แหล่งกฎ | [AGENTS.md](../../AGENTS.md) → [Core Bootloader](../../docs/workflow/core-bootloader.md) → [Constitution §1](../../docs/operating-model/constitution.md#1-human-in-the-loop-hitl-tiered-gate-governance) → [Dynamic Routing](../../docs/workflow/dynamic-routing.md) → [PLAN-012](../../docs/plans/plan-012-runtime-pilot-and-project-pack-binding.md) |
| ประเภทและ Gate | `framework_change` · High-Risk (Framework) · Gate 2 → Gate 3 |
| หลักฐานอนุมัติล่าสุด | [PLAN-012 §6](../../docs/plans/plan-012-runtime-pilot-and-project-pack-binding.md#6-gate-2-approval) บันทึกคำอนุมัติ Gate 2 เฉพาะ Runtime Verifier + HTML pilot และการระบุ `INT-002` จากเจ้าของ pilot |
| จุดหยุดถัดไป | รอ Human/QA รับรอง test oracle และยืนยัน commit แรกของ app ที่มีเฉพาะ `scripts/verify_landing.py` กับ `tests/test_landing.py` โดย staged diff มี SHA-256 `0adb384be05ade25fd8581b929a77c0180708ecc3ea79c02c0e8d9dc82763259` หลัง commit ให้บันทึก Git SHA ของ oracle ก่อนเพิ่ม HTML |

เมื่อทำงานต่อ ให้ระบุ cwd ของ framework หรือ app ให้ตรงกับคำสั่งตรวจ และตรวจ `HEAD` กับรายการ staged ก่อนใช้ผลเดิม อ้างอิงผล test-first จาก [Test Report](test-report.md#section-7-negative-test-coverage) ส่วน trace ตาม `INT-002` ยังพบ 0 events ณ เวลาตรวจ ผลงานใน session เดิมจึงต้องใช้หลักฐานที่ตรวจได้โดยตรง และ Gate 3 ยังต้องมี trace summary ตามแผน

## ขั้นตอนของ pilot

1. เตรียม smoke oracle ใน repo ลูกแล้วแสดงผล fail ก่อนสร้าง HTML ให้ Human/QA ตรวจ oracle และยืนยัน commit แก่ผู้ลงมือ
2. ส่ง verifier ตาม [PLAN-012](../../docs/plans/plan-012-runtime-pilot-and-project-pack-binding.md) และแยก protected contracts ให้ maintainer ตรวจ
3. หลัง oracle ได้รับการอนุมัติ ให้เพิ่ม HTML แล้ว reviewer รัน smoke และ verifier ซ้ำบน revision เดียวกัน
4. เก็บรายงานใน evidence directory ของ work item และขอ Gate 3 ของ framework
