---
plan_id: PLAN-013
intent_ref: N/A (Framework Change · security fix)
spec_ref: this document (Framework Spec, Gate 2)
parent_plan: PLAN-011 (แผนติดตามของความเสี่ยงที่รับไว้ใน plan-011-review.md)
owner: main agent session (design, test และเตรียม patch) / Human maintainer (Gate 2, apply protected patch, Gate 3)
risk_tier: high
status: merged
merged: 2026-12-05 21:29:02 +07 (PR #29, merge commit ecb660c)
released_in: v0.5.1
gate3_decision: pending
risk_acceptance: recorded_in_section_16
created: 2026-12-04 20:11:18 +07 (Asia/Bangkok)
---

# PLAN-013 · Guard Hardening หลัง PLAN-011

> **ห้าม push จนกว่ารีวิวบน commit ในเครื่องจะผ่าน (§5)** repository เป็น public และแผนนี้อธิบายจุดอ่อนที่ยังเปิดอยู่บน `main`
> **บันทึกหลัง merge (2026-12-05 21:37:43 +07):** เงื่อนไขข้างบนไม่ได้เป็นไปตามที่เขียน Human ตัดสินรับความเสี่ยงและ push ก่อนที่รีวิวจะผ่าน (§16) และ merge PR #29 โดยตาราง Gate 3 ยัง `Pending` ดู §17
> **Route:** Framework Change → Gate 2 → Implement (test-first) → code review + security re-audit บน commit ในเครื่อง → push → CI → Gate 3
> **Branch / Worktree:** `fix/PLAN-013-guard-hardening` · `.worktrees/PLAN-013` (local เท่านั้น) · **Baseline:** `origin/main` `e3e2a92` (v0.3.3)

## 1. ปัญหาและขอบเขตการป้องกัน

PLAN-011 ปิด SEC-B1 แล้ว แต่ Maintainer รับความเสี่ยง 5 ข้อไว้ชั่วคราว (ตาราง Gate 3 ใน [plan-011-review.md](plan-011-review.md), บันทึก 2026-12-04) แผนนี้เป็นแผนติดตามของทั้ง 5 ข้อ

**Threat model ที่แผนนี้ใช้:** guard ป้องกัน agent ที่ทำผิดพลาดหรือถูก prompt injection ซึ่งใช้ tool ตามปกติ (Edit/Write และคำสั่ง shell ที่ guard อ่านได้) **guard ไม่ใช่ sandbox** ผู้ที่รันโค้ดใด ๆ ได้ตามใจย่อมแก้ไฟล์ของ guard ได้เสมอ ด่านสุดท้ายคือ CI บน checkout ที่สะอาด, branch protection และการรีวิวของ Human แผนนี้จึงตั้งเป้า **ปิดช่องที่ทำได้ด้วยคำสั่งธรรมดา** และ **บันทึกช่องที่เหลือให้ตรงความจริง** ไม่อ้างว่าทำให้ guard ปลอดภัยจากการถูกปิดทุกกรณี

## 2. หลักฐาน (สรุปสาธารณะ)

ยืนยันใหม่บนสำเนาชั่วคราวของ `e3e2a92` (macOS) เพราะรายงานฉบับเต็มของ PLAN-011 หายไปกับ scratchpad ตารางละเอียดพร้อมรูปแบบคำสั่งเก็บนอก repository ตาม §8 ข้อ 6

| ข้อ | สรุป | สถานะการยืนยัน |
| :--- | :--- | :--- |
| BLK-1 | การวิเคราะห์คำสั่งไม่ติดตามการเปลี่ยนไดเรกทอรีภายในคำสั่ง จึง resolve path สัมพัทธ์ผิด และ role `main` ไม่มี rule ห้ามเขียน protected path | ยืนยันจากผลตัดสินของ guard (ไม่ได้รันคำสั่งที่ถาม) |
| MAJ-1 | module ใน package ของ guard ถูกโหลดจาก bytecode cache ได้ | ยืนยันในสำเนาชั่วคราว |
| MAJ-3 | launcher บน Windows อาจหยิบ interpreter ผิดตัว | ยังไม่ได้ยืนยันบน Windows |
| §8 ข้อ 3 | allow list อนุญาตให้รัน script ใด ๆ ใต้ `scripts/` และ `evals/` โดยไม่ถาม | ยืนยันจากไฟล์ตั้งค่า |
| SEC-M4 | `ci_gate_globs` ไม่ครอบ validator บางตัวและไฟล์ใหม่ | ยืนยันจากการอ่าน `policy.json` |

## 3. ทางเลือก

| ทางเลือก | ขอบเขต | ข้อดี / ข้อเสีย |
| :--- | :--- | :--- |
| **ALT 1 (แนะนำ)** ปิดช่องที่ทำด้วยคำสั่งธรรมดา | W1–W6 ใน §4 | แก้ตรงกลไกที่พบ, ทดสอบได้บนทุก OS ใน CI / ไม่ปิดการเขียนผ่าน interpreter หรือ script ที่ agent สร้างเอง (จำกัดด้วย W4 และบันทึกเป็นความเสี่ยงคงเหลือ) |
| ALT 2 ALT 1 + ตรวจความสมบูรณ์ของไฟล์ guard ทุกครั้งที่ hook ทำงาน | เทียบไฟล์ guard กับ Git ก่อนตัดสิน ถ้าต่างให้บล็อก | จับการแก้ด้วยวิธีที่ static analysis มองไม่เห็น / ตัวตรวจอยู่ในไฟล์ที่ถูกแก้ได้เอง จึงปกป้องตัวเองไม่ได้, เพิ่มเวลาทุก tool call, บล็อก Human ระหว่างแก้ guard จนต้องมี override ไม่แนะนำ |
| ALT 3 ใช้ sandbox ของ harness | เช่นตั้งค่า sandbox ของ Claude Code / Codex ให้ห้ามเขียน path ของ guard จากคำสั่ง shell | เป็นการบังคับระดับ OS จึงปิดการเขียนผ่าน interpreter ได้ / ต่างกันต่อ platform และเวอร์ชัน ต้องตรวจเอกสารและทดสอบจริงก่อน แนะนำให้ศึกษาเป็นงานแยกหลัง ALT 1 |

## 4. Scope (ALT 1)

| WS | ข้อที่แก้ | การเปลี่ยนแปลง |
| :--- | :--- | :--- |
| **W1** | BLK-1 | ให้การวิเคราะห์คำสั่งติดตามไดเรกทอรีภายในคำสั่งเดียว: `cd`, `pushd`, `chdir`, `cd /d` (cmd), `Set-Location` / `sl` / `Push-Location` (PowerShell) และ `git -C` แล้ว resolve path สัมพัทธ์ทุกตัวหลังจากนั้นด้วยไดเรกทอรีใหม่ guard ตรวจ path ทั้งตามไดเรกทอรีใหม่และตามไดเรกทอรีเดิม เพราะการเปลี่ยนไดเรกทอรีอาจไม่เกิดผล ส่วน role ที่ตั้ง `fail_closed_unresolved_cd` (ปัจจุบัน `dev-coding-agent`) จะถูกบล็อกเมื่อเขียน path สัมพัทธ์หลังการเปลี่ยนที่ระบุปลายทางไม่ได้ |
| **W2** | BLK-1 (role `main`) | ให้ role `main` ถูกห้ามเขียน protected path ด้วย tool (`deny_protected_writes`) เพราะขั้นตอนของ repo กำหนดให้ Human เป็นผู้ apply การแก้ protected อยู่แล้ว ไม่ใส่ข้อห้ามอื่นของ `dev-coding-agent` ให้ `main` ทางผ่านของ Human: ตั้ง `SDLC_ALLOW_PROTECTED_TOOLS=1` ใน environment ที่เปิด session (ตัวแปรนี้แยกจาก `SDLC_ALLOW_PROTECTED` ที่ใช้กับ pre-commit และ agent ตั้งเองในคำสั่งไม่ได้) ข้อยกเว้นของ role `main` จำกัดที่ `.sdlc/security/**` (ตัดสินใน §8 ข้อ 2) |
| **W3** | MAJ-1 | โหลด package `sdlc_guard` ด้วย loader ของเราที่รับเฉพาะไฟล์ `<name>.py` ใน package และ compile จาก source ทุกครั้ง (ไม่อ่าน bytecode cache, ไม่รับไฟล์ sourceless หรือ extension ที่ชื่อชน สำหรับ module ที่มีไฟล์ `<name>.py` อยู่ module ที่ไม่มี `.py` ยังตกไปที่ตัวหาเริ่มต้นของ Python (S2-06) ซึ่งไม่มีโค้ดใดของ guard import แบบนั้น) และตั้ง `sys.dont_write_bytecode` ใน entry script ทุกตัว **หลัง** บล็อกแยก path (structure test ของ PLAN-011 ตรวจ 4 statement แรก) |
| **W4** | §8 ข้อ 3 (บางส่วน) | แคบ allow list เป็นรายชื่อ script ที่ใช้จริง (เช่น `python3 scripts/validate-contracts.py *`) ใน `.claude/settings.json` และ `CLAUDE_PERMISSIONS_ALLOW` ให้ตรงกัน ผลคือ agent ต้องขออนุญาตเมื่อรัน script อื่นใน `scripts/` หรือ `evals/` ส่วน `python3 -m unittest*` คงไว้ เพราะการรัน test เป็นงานหลัก จึงยังรันไฟล์ test ใหม่ที่ agent สร้างได้โดยไม่ถาม (ความเสี่ยงคงเหลือใน §6) |
| **W5** | MAJ-3 | ให้ launcher `.cmd` ตั้ง `NoDefaultCurrentDirectoryInExePath=1` ก่อนเรียก interpreter **โดยไม่รอผลยืนยัน** และเพิ่ม test บน Windows ที่วางไฟล์ชื่อเดียวกับ interpreter ในไดเรกทอรีปัจจุบัน แล้วคาดว่าไฟล์นั้นไม่ถูกหยิบ เพราะ runner Windows มีเฉพาะ CI สาธารณะ จึงแสดงผลแดงบน baseline ก่อนเปิดเผยไม่ได้ (ตัดสินใน §8 ข้อ 5) ถ้า test ใน CI ไม่ผ่าน ให้เปลี่ยนเป็นเรียกผ่าน path เต็ม แล้วประเมินระดับ MAJ-3 ใหม่ |
| **W6** | SEC-M4 | เพิ่ม `scripts/*.py` ใน `ci_gate_globs` ของ `dev-coding-agent` (ครอบ validator ทุกตัวและไฟล์ใหม่) ไม่เปลี่ยน pre-commit (ตัดสินใน §8 ข้อ 3) |
| **W7** | เอกสาร | เพิ่ม `docs/guides/guard-threat-model.md` อธิบายสิ่งที่ guard ป้องกันและไม่ป้องกันตาม §1 โดยไม่มีวิธีทำซ้ำของจุดอ่อนที่ยังเปิด และอัปเดต review record ของ PLAN-011 ตอน closeout |

### 4.1 ไฟล์และผู้ลงมือ

| ไฟล์ | ระดับคุ้มครอง | ผู้ลงมือ |
| :--- | :--- | :--- |
| `scripts/sdlc_guard/commands.py`, `guard.py`, `policy.json`, `trace_hooks.py` | protected | Human apply patch |
| `scripts/sdlc_hook.py`, `scripts/bin/sdlc-hook.cmd`, `.claude/settings.json` | protected | Human apply patch |
| entry script อื่นใน `scripts/` และ `evals/run_evals.py` (W3 `sys.dont_write_bytecode`) | ci_gate / ไม่ถูกคุ้มครอง | main session |
| `tests/` (test ใหม่), `tests/fixtures/hook-payloads/` (fixture ใหม่) | test code | main session (ไม่แก้ test เดิมให้อ่อนลง) |
| `docs/guides/guard-threat-model.md`, แผน, review, digest | ไม่ถูกคุ้มครอง | main session |

## 5. Test-first และเกณฑ์ตรวจรับ

1. Test ใหม่ทุกข้อ **fail บน `e3e2a92`** และผ่านหลังแก้ ยกเว้น test ของ W5 ที่ตรวจได้เฉพาะบน Windows CI หลัง push (บันทึกว่าไม่ได้แสดง baseline แดง)
2. **W1:** fixture ของ hook ครอบรูปแบบคำสั่ง BLK-1 ทุกแบบในหลักฐานส่วนตัว (ยกเว้นแบบที่เป็นความเสี่ยงคงเหลือใน §6) ทั้ง POSIX, PowerShell และ cmd และกรณีไดเรกทอรีไม่แน่นอน ต้องได้ exit 2 สำหรับ `dev-coding-agent` ส่วนคำสั่งที่ควรผ่านยังผ่าน ทั้งกรณีทั่วไป (`cd tests && python3 -m unittest`) และรูปแบบที่ main session ใช้จริง เช่น `cd "$W" || exit 1`, `git -C "$M" ...` และ redirect ไปยัง `"$S/..."` สำหรับทั้ง role `main` และ `dev-coding-agent` เมื่อปลายทางไม่ใช่ protected path
3. **W2:** role `main` เขียน protected path ด้วย Edit/Write และด้วยคำสั่ง shell ที่ guard อ่านออกได้ exit 2 (ไม่ใช่ทุกรูปแบบของ shell ดู §6 และ §12) แต่เขียนไฟล์ทั่วไปได้ตามเดิม
4. **W3:** วาง bytecode cache, ไฟล์ sourceless และไฟล์ชื่อ extension ของ module ใน `sdlc_guard` ในสำเนาชั่วคราว แล้วโค้ดที่วางต้องไม่ถูกรัน และ hook ยังให้ผลตัดสินถูกต้อง (ไม่ใช่บล็อกเพราะโหลดไม่ได้)
5. **W4:** `sync-adapters.py --check` ผ่าน และ allow list ไม่มี pattern ที่รับ script ใด ๆ ใต้ `scripts/` หรือ `evals/` (pattern ของ unittest คงไว้ตาม §6)
6. **W5:** test บน Windows CI ให้ผลที่ชัดเจนว่าไฟล์ในไดเรกทอรีปัจจุบันถูกหยิบหรือไม่ ก่อนและหลังแก้
7. **W6:** `dev-coding-agent` แก้ `scripts/qa_report.py`, `scripts/validate_work_item.py` หรือสร้างไฟล์ใหม่ใน `scripts/` ได้ exit 2
8. วัดเวลาของ hook (`pretooluse` และ `trace`) ก่อนและหลัง W3 บน CI ทุก OS ไม่ให้ช้าลงเกิน 2 เท่าของ baseline หรือเกิน timeout ของ hook
9. Test เดิมทั้งชุดผ่าน CI 6 jobs (3 OS × 3.10 / 3.12) และไม่ถูกลดความเข้ม
10. `code-reviewer-agent` และ `security-audit-agent` ตรวจ commit ในเครื่องก่อน push บันทึก `docs/plans/plan-013-review.md` แบบไม่มีวิธีทำซ้ำของจุดอ่อนที่ยังเปิด
11. Change digest ใน `docs/handoff/`

## 6. ความเสี่ยงคงเหลือหลัง ALT 1

- guard แบบ static มองไม่เห็นการเขียนที่เกิดในโค้ดที่ agent รัน รวมไฟล์ test ใหม่ที่รันผ่าน unittest ได้โดยไม่ถาม W4 ลดลงแต่ไม่หมด (ทางแก้ระดับ OS คือ ALT 3)
- การตั้งค่าในเครื่องของ harness บางไฟล์ไม่ถูกคุ้มครอง ให้ประเมินใน W4 (รายละเอียดในหลักฐานส่วนตัว)
- ขอบเขตของกฎ: Amendment A1 (§10) ขยายกฎให้ครอบคลุม path ใต้ `.worktrees/` และ role ที่ไม่ระบุใน policy ยังต้องตรวจซ้ำโดยผู้รีวิวว่าไม่มีขอบเขตอื่นที่หลุด (เช่น repo ซ้อนที่มี root ของตัวเอง ดู PLAN-012)
- launcher `sh` หา interpreter จาก `PATH` ผู้ที่ควบคุม `PATH` อยู่นอกขอบเขต
- รายการในย่อหน้านี้เผยแพร่ได้เฉพาะระดับนี้ ห้ามใส่รูปแบบคำสั่งหรือวิธีทำซ้ำในไฟล์ที่จะ commit
- Minor ที่เปิดอยู่จาก PLAN-011 (m1, m3–m7, m9, D-1, N-1 ถึง N-4) ให้รวมเฉพาะที่แตะไฟล์เดียวกัน ที่เหลือเป็นงานแยก

## 7. Rollback

Revert change ของ PLAN-013 เป็นชุดเดียว ถ้า W1 หรือ W2 บล็อกงานปกติหลัง apply ให้ Human reverse patch จาก terminal นอก agent ไม่มี data migration

## 8. Gate 2 · สิ่งที่ Human ต้องตัดสิน

| # | เรื่อง | ข้อเสนอ |
| :--- | :--- | :--- |
| 1 | ทางเลือก | ALT 1 และเปิดการศึกษา ALT 3 เป็นงานแยก |
| 2 | W2 ห้าม role `main` เขียน protected path และ W1 fail closed เฉพาะ `dev-coding-agent` | ใช่ ข้อแลก: agent แก้ไฟล์ protected ให้คุณตรง ๆ ไม่ได้อีก ต้องผ่าน patch หรือเปิด session ด้วย `SDLC_ALLOW_PROTECTED_TOOLS=1` เอง |
| 3 | W6 ขอบเขต SEC-M4 | เฉพาะ guard ของ `dev-coding-agent` ไม่เพิ่มการตรวจใน pre-commit |
| 4 | W4 แคบ allow list | ใช่ แต่คง `python3 -m unittest*` และรับความเสี่ยงคงเหลือที่เกี่ยวข้อง ข้อแลก: มีคำขออนุญาตเพิ่มขึ้นเมื่อรัน script นอกรายชื่อ |
| 5 | W5 ทดสอบ MAJ-3 ได้เฉพาะบน Windows CI สาธารณะ | ใส่การแก้ทันทีโดยไม่รอผลยืนยัน และตรวจด้วย CI หลัง push อีกทางคือรัน test อย่างเดียวบน CI ก่อน ซึ่งเปิดเผยประเด็นก่อนแก้ |
| 6 | วิธี land | PR เดียว หลังรีวิวบน commit ในเครื่องผ่าน (เหมือน PLAN-011) |
| 7 | ที่เก็บหลักฐานและรายงาน security ฉบับเต็ม | ชั่วคราวเก็บในโฟลเดอร์ส่วนตัวที่ gitignore ของ checkout หลัก คุณเลือกย้ายไปที่อื่นนอก repository ได้ |
| 8 | ผู้รีวิว | อนุญาตให้ใช้ subagent `security-audit-agent` และ `code-reviewer-agent` |

- **Approver:** Human Maintainer
- **Decision:** อนุมัติตามข้อเสนอทั้ง 8 ข้อ (ALT 1, W1 เฉพาะ `dev-coding-agent`, W2, W4 คง unittest, W5 แก้ทันที, W6 เฉพาะ guard, land PR เดียวหลังรีวิวในเครื่อง, หลักฐานที่ `.sdlc/security/`, ใช้ subagent ตรวจ)
- **Timestamp / Evidence:** 2026-12-04 20:35:32 +07 (เวลาที่บันทึก) · ข้อความในแชต "อนุมัติ PLAN-013" ตอบข้อเสนอ 8 ข้อใน §8

## 9. บันทึกการ Implement (2026-12-04 20:42:00 +07)

- **Test-first:** `tests/test_guard_hardening.py` (24 test ตอนเริ่ม และเพิ่มเป็น 30 และ 35 ในรอบถัดไป) และ test ที่เข้มขึ้นใน `tests/test_import_isolation.py` fail บน `e3e2a92` (47 กรณีย่อย) ยกเว้นกรณีควบคุมที่ควรผ่านตั้งแต่ต้น
- **ไฟล์ไม่ protected:** แก้ใน worktree แล้ว (entry script 10 ไฟล์: บล็อก `sys.dont_write_bytecode` และ loader จาก source ของ `sync-adapters.py`)
- **ไฟล์ protected:** เตรียมเป็น patch เก็บในที่เก็บส่วนตัวนอก Git (SHA-256 `8c1adff371eeb70d6890810bd43d30432066bff2085a917847081404f57e29f8`) พร้อมสคริปต์ที่สร้าง รอ Human apply ไฟล์: `commands.py`, `guard.py`, `paths.py`, `policy.json`, `trace_hooks.py`, `sdlc_hook.py`, `sdlc-hook.cmd`, `.claude/settings.json` (สร้างจาก `sync-adapters.py --sync`)
- **การเปลี่ยน test oracle เดิม (ผลที่ตามมาของ W2 ควรแจ้งให้ชัด):** fixture `main-edit-constitution-allowed.json` ระบุว่า role `main` แก้ constitution ได้ (`expect_exit: 0`) ขัดกับ W2 จึงเปลี่ยนชื่อเป็น `main-edit-constitution-denied.json` และ `expect_exit: 2` พร้อมเพิ่ม fixture `main-edit-constitution-human-override-allowed.json` (ตั้ง `SDLC_ALLOW_PROTECTED_TOOLS=1` แล้วผ่าน) การเปลี่ยนนี้เข้มขึ้น ไม่ใช่ลดความเข้ม แต่เป็นการแก้ expectation ของ test เดิม ผู้รีวิวต้องยืนยัน
- **ตรวจบนสำเนาที่ apply ทั้งหมด (macOS):** unit test 283 ตัวผ่าน (ข้าม 4) บน Python 3.14 และ 3.11, contract eval 10/10, adapter sync, context budget และ contracts ผ่าน
- **เวลา hook (§5 ข้อ 8, macOS, median 25 รอบ):** `pretooluse` 52 → 60 ms, `trace` 50 → 58 ms (ไม่เกิน 2 เท่า) ยังไม่ได้วัดบน Windows
- **W5:** มี test คงที่ (`TestLauncherCmd`) และ test พฤติกรรมเฉพาะ Windows (`TestLauncherCmdBehaviour` วางไฟล์ชื่อเดียวกับ interpreter แล้วคาดว่าไม่ถูกรัน) **ยังไม่ได้รันบน Windows จริง** จะยืนยันเมื่อ CI รัน ถ้าไม่ผ่านให้เปลี่ยนวิธีของ launcher ตาม §4 W5
- **W4 ปรับระหว่าง implement:** pattern เป็นแบบตรงตัวหรือตามด้วยช่องว่างและ argument (`Bash(<py> <script>)` และ `Bash(<py> <script> *)`) เพราะ prefix แบบไม่เว้นวรรคจับไฟล์ชื่อยาวกว่าได้ มี test บังคับรูปแบบ
- **ข้อค้นพบเพิ่ม 2 ข้อ:** แก้ใน Amendment A1 (§10) หลัง Human อนุมัติ
- **ยังไม่ได้ทำ:** commit, รีวิวอิสระ, CI, Windows / Linux / Python 3.10 และ 3.12

## 10. Amendment A1 · ขอบเขตของกฎ (path ใต้ worktree และ role ที่ไม่อยู่ใน policy)

- **ที่มา:** พบระหว่าง implement §9 (หลักฐานละเอียดในหลักฐานส่วนตัว)
- **Approver / Evidence:** Human Maintainer · 2026-12-04 20:50:40 +07 (เวลาที่บันทึก) · ข้อความในแชต "แก้เลย ยืนยัน fixture" ตอบทางเลือก "แก้เลย" ของข้อค้นพบเพิ่ม 2 ข้อ และยืนยันการเปลี่ยน fixture `main-edit-constitution-allowed.json` เป็น `...-denied.json` (expect exit 2) พร้อม fixture ที่ตั้ง `SDLC_ALLOW_PROTECTED_TOOLS=1`
- **A1.1:** path ที่อยู่ใต้ `.worktrees/<ชื่อ>/` ของ root ที่ติดตั้ง hook ให้เทียบ glob เหมือนอยู่ที่ root ของ worktree นั้น (แก้ใน `paths.to_repo_relative`)
- **A1.2:** role ที่ไม่ระบุใน `roles` ของ `policy.json` ใช้กฎของ role ใน `default_role` (ค่า `main`) (แก้ใน `guard.decide` และ `policy.json`)
- **Test:** เพิ่มใน `tests/test_guard_hardening.py` ก่อนแก้ ต้อง fail บนโค้ดก่อน A1
- **ผลข้างเคียงที่คาดไว้:** `dev-coding-agent` ที่ทำงานใน worktree จะถูกบล็อกจาก test ที่ commit แล้วและไฟล์ CI gate ของ worktree เช่นเดียวกับที่ root ซึ่งเป็นเจตนาของกฎเดิม (A1 รอบ 2 ใช้ index ของ worktree นั้นเอง) และ role อื่นที่ไม่ใช่ `main` จะถูกห้ามเขียน protected path ด้วย tool เช่นกัน (Human ข้ามได้ด้วย `SDLC_ALLOW_PROTECTED_TOOLS=1` ตอนเปิด session)

## 11. รอบรีวิวที่ 1 และการแก้รอบ 2 (2026-12-04 21:18:25 +07)

- **ผลรอบ 1 ที่ `66c8a0f`:** `blocked_security` ([plan-013-review.md](plan-013-review.md)) Blocker 1 (B1) เป็น regression ของ W1 เทียบกับ base: การติดตามไดเรกทอรีแทนที่การตีความ path เดิมแทนที่จะเพิ่มเข้าไป จึงมีคำสั่งธรรมดาที่ base บล็อกแต่ `66c8a0f` ปล่อย
- **แก้รอบ 2 (commit `191ce0f`):**
  - B1: ตรวจ path ทั้งก่อนและหลังการเปลี่ยนไดเรกทอรี ทดสอบเทียบ base ด้วยคำสั่ง 452 แบบ × 2 role: ไม่มีกรณีที่ base บล็อกแล้วตัวใหม่ปล่อย
  - M5: ตัวแปรข้ามสำหรับ tool แยกเป็น `SDLC_ALLOW_PROTECTED_TOOLS` ไม่แตะ pre-commit และ agent ตั้งเองในคำสั่งไม่ได้ **เปลี่ยนจากที่ §4 W2 เดิมระบุ**
  - M3 (ความเห็นผู้ตรวจ): ข้อยกเว้น `.sdlc/**` ของ role `main` เหลือ `.sdlc/security/**`
  - M4: test ที่ commit แล้วของ worktree ตรวจด้วย index ของ worktree นั้น
  - Loader รับเฉพาะ `<name>.py` ของ module ย่อย (ไม่รับโฟลเดอร์ package)
  - allow list ของ `evals/run_evals.py` จำกัดที่ `--mode contract`
  - ข้อความบล็อกบอกทางออก และปรับถ้อยคำใน §4, คู่มือ และ digest ไม่ให้กล่าวเกินจริง
- **ไม่แก้ในแผนนี้ (บันทึกเป็นข้อจำกัดของ guard แบบ static):** โครงสร้างคำสั่ง shell และรูปแบบ redirect ที่ guard ไม่วิเคราะห์ (พบ M1 และ M2 ของผู้รีวิว ทั้งสองมีอยู่ก่อน PLAN-013) รายละเอียดเก็บในหลักฐานส่วนตัว ผู้อนุมัติตัดสินว่าจะเปิดแผนติดตามหรือไม่
- **Patch รอบ 2:** เก็บในที่เก็บส่วนตัวนอก Git (SHA-256 `5f2c11ccda565aa13870fb0308ceaf4ea62b81f6745de1fc3b0a6ca762db7344`) ใช้ต่อจาก commit `66c8a0f`
- **ผลตรวจบนสำเนา (macOS):** unit test 289 ตัวผ่าน (ข้าม 4) บน Python 3.14 และ 3.11

## 12. รอบรีวิวที่ 2 และการแก้รอบ 3 (2026-12-04)

- **ผลรอบ 2 ที่ `191ce0f`:** ผู้ตรวจโค้ด `approved_for_human_gate` ผู้ตรวจ security `approved_with_conditions` B1 ปิดแล้ว (ทดสอบเทียบ base หลายหมื่นกรณี ไม่มีกรณีที่ base บล็อกแล้วตัวใหม่ปล่อย) ตัวแปร `SDLC_ALLOW_PROTECTED_TOOLS` ตั้งเองจาก session ไม่ได้
- **Human เลือกแก้ในรอบ 3:** ข้อความในแชต "แก้ S2-01,04,08 + docs"
  - S2-08: redirect ที่เขียนติดคำสั่ง (`>`, `>>`, `>|`, `>&`, `<`) ที่อยู่นอก quote ถูกวิเคราะห์เหมือนรูปแบบที่มีช่องว่าง (ผลรีวิวรอบ 3 พบว่ารอบ 3 ยังมี regression และรูปแบบที่ตกหล่น แก้ใน §13)
  - S2-01: ไฟล์ปลายทาง `--out` ของ `sdlc_trace.py export` นับเป็น write target (รอบ 3 ทำงานผิดขอบเขตและไม่ครอบคลุมตัวย่อ แก้ใน §13)
  - S2-04: symlink ของโฟลเดอร์แม่ถูกตามไปที่ปลายทางจริงแม้ไฟล์ยังไม่มี รวมข้อยกเว้น `.sdlc/security/**`
  - เอกสาร: ปรับถ้อยคำ loader (S2-06), fail-closed cd (S2-07), §5.3, จำนวน test, คู่มือ trace และ threat model
- **ไม่แก้ในแผนนี้ (ID และผลกระทบสั้น ๆ รายละเอียดอยู่ในหลักฐานส่วนตัว):**
  - S2-02: `run_evals.py --mode contract *` รับ argument ที่ทำให้ `--mode` เปลี่ยนได้ จึงไม่บังคับ "contract เท่านั้น" (ช่องทางเดียวกันมีอยู่แล้วผ่าน `python3 -m unittest*`)
  - S2-03: `.claude/settings.local.json` ไม่อยู่ใน protected globs
  - S2-05: worktree ซ้อน worktree ถูกตัดชื่อชั้นเดียว
  - S2-07: การเปลี่ยนไดเรกทอรีที่อยู่ในโครงสร้างคำสั่งที่ guard ไม่วิเคราะห์ ไม่ถูกนับเป็น cd ที่ไม่รู้ปลายทาง
  - `worktree.py *` ใน allow list รับ subcommand ทั้งหมด
  - M1 และ M2 (รูปแบบ shell ที่ guard ไม่วิเคราะห์) ยังเปิด ลดลงบางส่วนจาก S2-08
  - R2-m1 (ตรงกับ S2-06) และ R2-m4 (ตัวแปร override ที่ฝังในไฟล์ตั้งค่า shell)
  Human ตัดสินใน Gate 3 ว่าจะเปิดแผนติดตามหรือไม่

## 13. รอบรีวิวที่ 3 และการแก้รอบ 4 (2026-12-04)

- **ผลรอบ 3 ที่ `f91023b`:** ผู้ตรวจโค้ด `changes_requested` (Major 2, Minor 5) ผู้ตรวจ security `blocked_security` พบ Blocker 2 ข้อที่เป็น regression ของรอบ 3 เอง: S3-01 ตัวแยก redirect ไม่รู้ว่า operator อยู่ใน quote จึงทำให้ปลายทางเขียนหาย และ S3-02 กฎของ `sdlc_trace.py export` แทนที่ปลายทางเขียนของคำสั่งอื่นที่มีชื่อ script เป็นอาร์กิวเมนต์ test ของผมเองจับไม่ได้เพราะ corpus ไม่มีรูปแบบเหล่านี้
- **Human เลือกแก้ในรอบ 4:** ข้อความในแชต "แก้ S3-01,02,03,04 + docs"
  - S3-01: ตัวแยกใส่เครื่องหมายเฉพาะ operator ที่อยู่นอก quote และ escape ส่วน operator ที่อยู่ใน quote เป็นอาร์กิวเมนต์ธรรมดา และ operator ไม่กิน operator อื่นเป็นปลายทาง
  - S3-02: กฎ `export --out` ใช้เมื่อคำสั่งนั้นรัน script จริงเท่านั้น และ**เพิ่ม**ปลายทางเข้ากับปลายทางเขียนของคำสั่ง ไม่แทนที่
  - S3-03: นับทุกค่า `--out` รวมตัวย่อที่ argparse รับ (`--o`, `--ou`) การใช้ซ้ำ และทาง `sdlc_hook.py traces export`
  - S3-04: `>& FILE` แบบมีช่องว่าง, `1>& FILE` และ here-string ที่ติดชื่อคำสั่งถูกนับเป็นการเขียน และ redirect ที่ไม่มีปลายทางที่อ่านได้ถูกบล็อก (fail closed)
  - test เพิ่มเป็น 43 ตัวในไฟล์เดียวกัน และผมทดสอบเทียบด้วยคำสั่ง 6,318 แบบที่ผมเลือกเอง และสรุปว่าไม่มี regression ซึ่ง**ไม่จริง** ผู้ตรวจรอบ 4 พบ regression 3 กลุ่มด้วยการสุ่มคำสั่งที่ใหญ่กว่า (แก้ใน §14)
- **ไม่แก้ในแผนนี้ (รหัสและผลกระทบสั้น ๆ):** S3-05 (`..` หลัง symlink ถูกทำให้ปกติก่อน realpath, symlink ที่สร้างในคำสั่งเดียวกัน, wrapper `sudo sh -c` และ `env X=1 bash -c`) และ R3-m1 ถึง R3-m3 (quoting แบบอื่นของ cmd, PowerShell และ ANSI-C ที่ตามด้วย redirect แบบติดกัน) รวมกับรายการใน §12 ทั้งหมดเป็นข้อจำกัดของ guard แบบ static ที่ยังเปิดอยู่
- **ยังไม่ได้ทำ:** เทียบ parser กับ bash, pwsh และ cmd จริง (ทุกรอบเทียบกับ parser ของ guard เอง), Windows, Linux, Python 3.10 และ 3.12

## 14. รอบรีวิวที่ 4 และการแก้รอบ 5 (2026-12-05)

- **ผลรอบ 4 ที่ `f4f8476`:** ผู้ตรวจโค้ดและผู้ตรวจ security ได้ `blocked_security` ทั้งคู่ S3-01 ถึง S3-04 ปิดจริง แต่ตัวแยกใหม่ทำให้เกิด regression: คอมเมนต์ที่มี apostrophe หรือ ANSI-C quoting ทำให้ตัวแยกเข้าใจว่า redirect อยู่ใน quote (S4-01, High), การต่อบรรทัดหลัง operator (S4-02, High), wrapper ของกฎ `export --out` (R4-B1), `cmd /c` ที่มี `^>` ผ่าน shell ชั้นนอก (R4-B3), false positive ของ `<&N` และ `<>` (S4-05) และ operator ที่ติดกับคำก่อนหน้า (S4-04) ผู้ตรวจสุ่มคำสั่ง 150,000 แบบพบ 7,176 กรณีที่ base บล็อกแต่ `f4f8476` ปล่อย
- **Human เลือกแก้ในรอบ 5:** ข้อความในแชต "รวมผลกับของเดิม"
  - **วิธีแก้เชิงโครงสร้าง:** `analyze` อ่านคำสั่งสองรอบแล้วรวมผล รอบแรกเป็นวิธีเดิม (แยกด้วยช่องว่างและมองหา token ที่เป็น redirect เหมือนที่ guard ทุกเวอร์ชันก่อนหน้าทำ) รอบสองเป็นตัวที่เข้าใจ quote, escape และ operator ที่เขียนติดกัน ตัวใหม่จึง**เพิ่ม**สิ่งที่พบได้อย่างเดียว ลดไม่ได้ **เมื่อเทียบกับวิธีเดิม** (`e3e2a92` และ `191ce0f`) คำสั่งที่วิธีเดิมบล็อกจึงยังถูกบล็อก มี test ที่ตรวจว่าผลรวมเป็น superset ของวิธีเดิม แต่เทียบกับ `f91023b` และ `f4f8476` ตัวอ่านใหม่ยังพลาดบางกรณีได้ (S5-01 ดู §15)
  - ตัวอ่านรอบสองเลิกมอง `#` ที่เป็นคอมเมนต์ และรู้จัก ANSI-C quoting (`$'..\'..'`) และการต่อบรรทัด (`\<newline>`) และ `>>|`, `>!`, `>>!`, `<>`
  - operator ที่ยังติดกับคำก่อนหน้า (`docs/*>file`, ช่องว่างที่ถูก escape ก่อน `>`) และ redirect ที่ไม่มีปลายทาง ถือเป็น redirect ที่อ่านไม่ได้และถูกบล็อก (fail closed)
  - `<&N`, `<&-`, `<>` และปลายทางที่เป็นคำว่างไม่ถูกนับเป็นปลายทางว่างอีก (`exec 3<&0`, `cat <&3`, `echo x > ""` ผ่าน)
  - กฎ `export --out` ใช้กับทุกคำสั่งที่มีชื่อ script ไม่ว่ามี wrapper หรือ `-m` หรือไม่ (เพิ่มเข้าปลายทางเดิม จึงไม่ต้องตรวจคำสั่งแรก)
- **วิธีตรวจที่ใช้รอบนี้:** สุ่มคำสั่งด้วยตัวสร้างที่ผสม quote ไม่สมดุล, คอมเมนต์, ANSI-C, wrapper, `cmd /c`, `bash -c`, operator หลายแบบ และการเขียนติด/เว้นวรรค เทียบ `e3e2a92`, `191ce0f`, `f91023b` และ `f4f8476` ด้วยสองชุดสุ่ม (รวม posix 115,000 กรณี) และ PowerShell/cmd อีกราว 80,000 กรณี ผลเทียบ `e3e2a92` และ `191ce0f`: **ไม่มีกรณีที่ base บล็อกแล้วโค้ดใหม่ปล่อย** ยังไม่ได้เทียบกับ bash, zsh, pwsh และ cmd จริง ตัวเลขนี้เป็นหลักฐานของ corpus ที่สร้างเท่านั้น ไม่ใช่การพิสูจน์
- **ข้อจำกัดที่เปิดอยู่:** S3-05 และ R3-m1 ถึง R3-m3 (เหมือน §13), `python -c` / `runpy` และ `bash -c '...' > FILE` ที่ redirect ชั้นนอกไม่ถูกแกะ, ปลายทางที่เป็น `$'..'`, `{a,b}` หรือ `$VAR`, การเขียนผ่าน process substitution `>(tee FILE)` และ backtick ที่มี quote ไม่สมดุล ทั้งหมดเป็นข้อจำกัดของ guard แบบ static ผลข้างเคียงของการรวมผลกับวิธีเดิม: false positive ที่มีอยู่ก่อนยังคงอยู่ เช่น `tee out < in` ยังนับ `in` เป็นปลายทางเขียน

## 15. รอบ 6 · ขอบเขตและเกณฑ์ตรวจรับ (เขียนก่อนแก้โค้ด)

- **ที่มา:** [plan-013-postmortem.md](plan-013-postmortem.md) (CA-1 ถึง CA-6) และข้อความในแชต "แก้เฉพาะ S5-01+เวลา" (ทาง ค ใน §10 ของ postmortem)
- **ขอบเขต (ล็อก):** แก้เฉพาะ (1) S5-01: ตัวตัดคอมเมนต์ซ่อนส่วนท้ายคำสั่งจากรอบที่เห็น redirect ติดกัน และ (2) เวลา: R5-M1 และ S5-02 (การวิเคราะห์เป็นกำลังสอง) พร้อมเครื่องมือตรวจที่ postmortem กำหนด ได้แก่ สคริปต์ fuzz เทียบ ref (CA-2) และเพดานความยาวคำสั่ง (CA-3) **ไม่แตะ** S5-03, S5-04, S5-05, S5-06, R5-M4, S3-05 และ R3-m1 ถึง m3 (บันทึกเป็นความเสี่ยงคงเหลือใน §14 แล้ว) ถ้าระหว่างแก้พบเรื่องนอกขอบเขต ให้บันทึกเป็นรหัสแล้วหยุดถามก่อน
- **เกณฑ์ตรวจรับ (ต้องผ่านทั้งหมดก่อนส่งผู้ตรวจ):**
  1. **Monotonicity (CA-1):** ในการสุ่มของ agent ทั้ง posix และ PowerShell/cmd ไม่มีกรณีที่ `e3e2a92`, `191ce0f` หรือ `9d957ab` บล็อกแล้วโค้ดใหม่ปล่อย (ยกเว้น false positive ที่ระบุชื่อและแก้โดยตั้งใจ ซึ่งต้องแสดงรายการแยก) และมี test ถาวรว่าผลของ `analyze` เป็น superset ของการอ่านแบบเดิม
  2. **S5-01:** คำสั่งที่มี `#` ใน `${...}`, `$((...))` หรือ `$(...)` นำหน้า redirect ที่เขียนติดกัน ถูกบล็อกเมื่อปลายทางเป็น path protected
  3. **เวลา (CA-3):** คำสั่ง 200 KB ทุกรูปทรงในชุดวัด (operator จำนวนมาก, segment จำนวนมาก, token จำนวนมาก, heredoc ยาว) ถูกตัดสินภายใน 5 วินาทีบนเครื่องนี้ หรือถูกบล็อกแบบ fail closed เมื่อเกินเพดาน การเติบโตของเวลาต้องเป็นเส้นตรง (วัดที่ขนาด 1×, 2×, 4×)
  4. **ไม่มี false positive ใหม่:** คำสั่งปกติในรายการที่ agent เก็บไว้ในสคริปต์ fuzz ได้ผลตัดสินเหมือน `9d957ab`
  5. **Test ล้มเมื่อถอนการแก้:** ถอนแต่ละการแก้ในสำเนาแล้วต้องมี test อย่างน้อยหนึ่งตัวล้ม
  6. **รายงานถึง Human (CA-6):** ทุกตัวเลข corpus ระบุขนาด ผู้สร้าง seed และข้อจำกัด และไม่ใช้ถ้อยคำสรุปเด็ดขาดจากหลักฐานของ agent เพียงฝ่ายเดียว
- **กฎหยุด (CA-5):** ถ้ารอบนี้ยังสร้าง regression ใหม่ที่ผู้ตรวจพบ ให้หยุดและเสนอทาง ข (ถอน parser กลับ `191ce0f`) ไม่แก้ต่อ

### ผลของรอบ 6 (agent รันเองก่อนส่งผู้ตรวจ ยังไม่ผ่านการรีวิวอิสระ)

- **สาเหตุที่ยืนยันด้วยการทดลอง:** S5-01 เกิดเพราะตัวตัดคอมเมนต์ตัด `#` ที่ shell ไม่ถือเป็นคอมเมนต์ (ปิดตัวตัดแล้ว 2 ใน 3 ตัวอย่างถูกบล็อก ส่วนตัวอย่างคอมเมนต์ที่มี apostrophe ถูกปล่อย จึงต้องใช้ทั้งสองข้อความ) ส่วนเวลาเป็นกำลังสอง เพราะ profile พบว่า `re.search` บนข้อความทั้งก้อนต่อหนึ่ง operator ใน `_mark_redirects` (1.5 วินาทีจาก 1.9 วินาทีที่ 4,000 operator) และการสแกน list ของ segment ใน `_analyze_pass` (0.7 วินาทีที่ 4,000 segment)
- **การแก้:** การอ่านแบบมี marker ทำงานทั้งบนข้อความที่ตัดคอมเมนต์และบนข้อความต้นฉบับ (เพิ่มได้อย่างเดียว; รอบข้อความต้นฉบับไม่รายงาน redirect ที่อ่านไม่ได้ เพื่อไม่ให้ข้อความในคอมเมนต์ก่อ false positive ใหม่) · `_mark_redirects` ดูเฉพาะ 24 อักขระท้าย · dedupe ของ segment ใช้ set · คำสั่งยาวเกิน 262,144 ตัวอักษรถูกปฏิเสธ (fail closed)
- **เวลา (macOS, Python 3.14):** operator 4,000 ตัว วิเคราะห์ 1.80 → 0.03 วินาที, segment 4,000 ตัว 0.82 → 0.12 วินาที ในชุดวัดของ agent คำสั่งราว 190 KB ตัดสินเต็มกระบวนการภายใน 1.7 วินาที **ข้อความเดิมของส่วนนี้ที่ว่า "ทุกรูปทรงโตเป็นเส้นตรง" ไม่จริง:** ผู้ตรวจรอบ 6 พบรูปทรงที่ไม่อยู่ในชุดวัด (คำสั่ง `cd` ต่อกัน) ที่ช้าและกินหน่วยความจำเป็นกำลังสอง และหลายรูปทรงโตราว 3 เท่าต่อการเพิ่มขนาดสองเท่า (ดู §16) เกณฑ์ข้อ 3 จึง**ไม่ผ่าน**
- **เกณฑ์ตรวจรับข้อ 1 (สุ่มโดย `scripts/guard_diff_fuzz.py`, 3 seed × n=25,000, ราว 80,000 การตัดสินต่อ seed, สร้างโดย agent เอง):** เทียบ `e3e2a92`, `191ce0f` และ `9d957ab` ไม่มีกรณีที่ base บล็อกแล้วโค้ดใหม่ปล่อย และไม่มี false positive ในรายการคำสั่งปกติ 39 คำสั่ง เทียบ `f4f8476` พบราว 4,000 กรณีต่อ seed ที่ f4 บล็อกแต่โค้ดใหม่ปล่อย ผมจำแนกตัวอย่าง seed 7 (4,000 คำสั่ง, 614 การตัดสิน): 611 เป็น false positive ของ `<&N` และ `<>` ที่แก้ใน §14 โดยตั้งใจ ส่วนอีก 3 เป็นคำสั่งที่ f4 อ่าน `>>|` ผิดหรือเป็นคำสั่งที่ quote ไม่ปิด ซึ่ง shell จริงจะไม่รัน ที่เหลือของ seed อื่นยังไม่ได้จำแนก และ 9d957ab ก็ปล่อยทั้ง 614 กรณีเช่นกัน
- **Mutation:** ถอนการแก้ทีละจุดในสำเนา 5 จุด (ถอด pass ข้อความต้นฉบับ, ถอด pass แบบเดิม, dedupe ด้วย list, ถอดเพดานความยาว, ต่อสตริงทั้งก้อนต่อ operator) test ใหม่ล้มทุกจุด
- **Test:** 320 ตัว (ข้าม 4) บนสำเนาที่ apply patch contract eval 10/10, adapter sync และ contract validation ผ่าน
- **หมายเหตุ:** `test_debug_keeps_up_to_64kb_and_raw_input` ใช้เวลา 27 ถึง 29 วินาทีทั้งบน `9d957ab` และโค้ดใหม่ จึงไม่ได้เกิดจากรอบนี้ ชุด test เต็มจึงใช้เวลาราว 57 วินาทีบนเครื่องนี้ในตอนนี้
- **ข้อจำกัดของหลักฐาน:** ตัวเลขทั้งหมดเทียบกับ guard เวอร์ชันเก่า ไม่ใช่ shell จริง และ corpus สร้างโดย agent เอง (ผู้ตรวจอิสระยังไม่ได้ตรวจรอบนี้)

## 16. รอบรีวิวที่ 6 และการยอมรับความเสี่ยงของ Human (2026-12-05)

- **ผลรอบ 6 ที่ `c1c8b57` (ผู้ตรวจอิสระ 2 คน):** ผู้ตรวจโค้ด `changes_requested` (Blocker 1 แบบมีเงื่อนไข, Major 3, Minor 5) ผู้ตรวจ security `blocked_security` ทั้งสองไม่พบกรณีที่ `e3e2a92`, `191ce0f` หรือ `9d957ab` บล็อกแล้ว `c1c8b57` ปล่อย (corpus ที่ผู้ตรวจสร้างเอง ผู้ตรวจโค้ดราว 240,000 การตัดสินต่อเวอร์ชัน ผู้ตรวจ security ราว 180,000 ต่อเวอร์ชัน ไม่ใช่ shell จริง) และการตรวจ W2 ถึง W7 กับ A1 ซ้ำบน HEAD (CA-7) ผ่านทุกข้อ ยกเว้น worktree ซ้อน worktree (S6-06) และ `.cmd` ซึ่งตรวจไม่ได้เพราะไม่มี Windows
- **สิ่งที่ยังไม่ผ่านและเปิดอยู่ ณ การ push:**
  - **S6-03 (High, DoS, regression เทียบ `e3e2a92`):** คำสั่งที่มี `cd` ต่อกันจำนวนมากทำให้ `guard.decide` ช้าและใช้หน่วยความจำเป็นกำลังสอง เกิน timeout 30 วินาทีของ hook ที่ราว 32 ถึง 40 KB และใช้หน่วยความจำราว 3 GB ที่ 260 KB (ผู้ตรวจ security วัดบนเครื่องเดียว) เกิดตั้งแต่ W1 (`191ce0f`) ไม่ใช่รอบ 6 ยังไม่ยืนยันว่า host ปล่อยคำสั่งต่อเมื่อ hook หมดเวลา เกณฑ์ตรวจรับข้อ 3 ของ §15 จึงไม่ผ่าน
  - **S6-01, S6-01b, M6-1 (High, ไม่ใช่ regression):** S5-01 ลดลงแต่ปิดไม่หมด ในคู่ที่ผู้ตรวจสร้าง 25,000 คู่ยังผ่าน 97 คู่ (เดิมที่ `9d957ab` ผ่าน 2,865) และรอบข้อความต้นฉบับไม่รายงาน redirect ที่อ่านไม่ได้
  - **S6-02 (High, มีก่อนทุก base):** คำสั่งที่ขึ้นต้นด้วย `bash -c '...'` (และ `sh`, `zsh`, `dash`) ทำให้ token ที่ตามมาทั้งหมดไม่ถูกวิเคราะห์ ซึ่งกว้างกว่า R5-M4 ที่เคยบันทึกไว้ เป็นช่องเลี่ยงที่ง่ายที่สุดของ guard นี้ และทำให้การปิด redirect ละเอียดมีผลต่อความผิดพลาดโดยไม่ตั้งใจเป็นหลัก ไม่ใช่การเลี่ยงที่ตั้งใจ
  - S6-04 (Medium): เพดานความยาวตรวจช้าไป (หลัง `shlex.split` ของทั้งก้อน)
  - S6-05 (Medium): `git diff --output=<ไฟล์>` และ `git log --output=...` ผ่าน allow list โดย guard ไม่นับเป็นการเขียน
  - Low: S6-06 (worktree ซ้อน worktree), m6-1 (false positive แคบของ quote ที่มี `>path` ติดกัน), m6-2 ถึง m6-5 (คุณภาพ test และ fuzz)
  - รวมถึงรายการเดิมที่บันทึกใน §14 (S5-03, S5-04, S5-05, S5-06, R5-M4, S3-05, R3-m1 ถึง m3)
- **การตัดสินของ Human:** ข้อความในแชต "ยอมรับความเสี่ยง push" ตอบข้อเสนอสองทาง (ทาง A: แก้เฉพาะเวลาและเอกสารในรอบ 7 หรือทาง B: ยอมรับความเสี่ยงแล้ว push) เลือกทาง B เมื่อ agent ระบุแล้วว่า S6-03 เป็น DoS ที่ PLAN-013 สร้างและเกณฑ์ตรวจรับข้อ 3 ไม่ผ่าน
- **สถานะการรีวิว:** ผู้ตรวจอิสระยังไม่ได้ให้ verdict ที่ผ่าน (รอบ 6: `changes_requested` และ `blocked_security`) การ push นี้เป็นการยอมรับความเสี่ยงของ Human ไม่ใช่การรีวิวที่ผ่าน ตาราง Gate 3 ใน [plan-013-review.md](plan-013-review.md) ยังเป็น Pending ให้ Human กรอก
- **งานติดตามที่ agent เสนอ (ยังไม่ได้เปิด):** (1) จำกัดความยาวของไดเรกทอรีที่ติดตามและย้ายการตรวจความยาวไปก่อน `detect_family` (S6-03, S6-04) (2) แกะ wrapper `bash -c` และนับ `--output` ของ git เป็นการเขียน (S6-02, S6-05) เลขแผนต้องตรวจก่อนใช้ เพราะ `main` มี PLAN-014 อยู่แล้ว

## 17. Closeout (บันทึก 2026-12-05 21:37:43 +07, หลัง merge)

| รายการ | ผล | หลักฐาน |
| :--- | :--- | :--- |
| Merge | Human maintainer merge ด้วย merge commit เมื่อ 2026-12-05 21:29:02 +07 เป็น `ecb660c` ที่ PR head `ce7fc2a` ตอน merge ตาราง Gate 3 ใน [review record](plan-013-review.md) ยัง `Pending` และ verdict ของผู้ตรวจอิสระรอบ 6 เป็น `changes_requested` (โค้ด) กับ `blocked_security` (security) การ merge ทำหลัง Human บันทึกการยอมรับความเสี่ยงใน §16 | [PR #29](https://github.com/chakrits/ai-agent-framework/pull/29) |
| CI ที่ PR head `ce7fc2a` | ผ่าน 6/6 (ubuntu / macOS / Windows × py3.10 / 3.12) ชุดเต็ม 341 tests `OK (skipped=4)` ในสี่ job ที่อ่าน log (Windows py3.10 และ py3.12, ubuntu py3.12, macOS py3.12) job ที่เหลือผ่านตามสถานะของ run | [run 47530354433](https://github.com/chakrits/ai-agent-framework/actions/runs/47530354433) |
| W5 บน Windows จริง | `TestLauncherCmdBehaviour.test_launcher_ignores_interpreter_named_files_in_current_directory` รันและผ่านบน Windows py3.10 และ py3.12 (บน macOS ถูกข้าม) เป็นครั้งแรกที่ยืนยัน W5 บนเครื่อง Windows จริง | [job Windows py3.10](https://github.com/chakrits/ai-agent-framework/actions/runs/47530354433/job/145705905037) |
| CI บน `main` หลัง merge (`ecb660c`) | SDLC Framework Validation ผ่าน | [run 47530772717](https://github.com/chakrits/ai-agent-framework/actions/runs/47530772717) |
| Release | `v0.5.1` มีรายการ `fix(guard): harden the SDLC guard (PLAN-013)` ที่ `ecb660c` | [release](https://github.com/chakrits/ai-agent-framework/releases/tag/v0.5.1), [CHANGELOG](../../CHANGELOG.md) |
| รวมกับ PLAN-015 | branch merge `main` ที่มี PLAN-015 ไว้ใน `ce7fc2a` (conflict ที่ `guard.py` กับ `policy.json` แก้โดยเก็บตรรกะ route และ `write_allow_globs` ของ main แล้วเติมของ PLAN-013) | commit `ce7fc2a` |
| Independent review | 6 รอบ รอบสุดท้ายที่ `c1c8b57`: `changes_requested` และ `blocked_security` ไม่มีรอบที่ผ่านเต็ม `guard.py` ที่ merge กับ PLAN-015 ไม่ได้ผ่านผู้ตรวจอิสระ (มีเฉพาะ test และ fuzz ของ agent) | [review record](plan-013-review.md), §16 |
| RCA และ postmortem | เขียนแล้ว | [plan-013-postmortem.md](plan-013-postmortem.md) |

### สิ่งที่ยืนยันเพิ่มหลัง CI
- W5 (`NoDefaultCurrentDirectoryInExePath` ใน `.cmd`) ทำงานตามที่ออกแบบบน Windows runner
- ชุด test ผ่านบน Linux และ Python 3.10 / 3.12 ซึ่งก่อนหน้านี้ระบุว่ายังไม่ยืนยัน (ยังเป็นการยืนยันด้วย test ไม่ใช่การเทียบกับ shell จริง)

### ผลต่างเชิงพฤติกรรมจากการรวมกับ PLAN-015 (ต้องทราบ)
- การจับคู่ glob ของ main (`paths.py`) ทำให้ `*` ไม่ข้าม `/` ดังนั้น `scripts/*.py` ใน `ci_gate_globs` ของ `dev-coding-agent` (W6) ครอบเฉพาะไฟล์ตรงใน `scripts/` ไม่ครอบ path ซ้อนเหมือนก่อน merge
- ตัวแปร `SDLC_ALLOW_PROTECTED_TOOLS=1` ยกเว้นการเขียน protected เฉพาะ role ที่ระบุ `human_override_env` ของตัวเอง (`main`) แต่ยังยกข้อจำกัด `write_allow_globs` และ route ให้ทุก role ตามการออกแบบของ PLAN-015

### สถานะของความเสี่ยง 5 ข้อจาก PLAN-011
| ข้อ | สถานะ |
| :--- | :--- |
| BLK-1 (guard ไม่ตามไดเรกทอรี และ role `main` เขียน protected ได้) | แก้ตามขอบเขต W1 และ W2 แต่ยังเลี่ยงได้ด้วย wrapper ที่ขึ้นต้นด้วย `bash -c` (S6-02 มีก่อน PLAN-013) และคำสั่ง `cd` ต่อกันทำให้ guard ช้าเกิน timeout ได้ (S6-03) |
| MAJ-1 (โหลด module จาก bytecode cache) | แก้ตามขอบเขต W3 (ตรวจโดยผู้ตรวจรอบ 6) ช่องที่เหลือไม่กระทบ guard ปัจจุบัน (S2-06) |
| MAJ-3 (`.cmd` หยิบไฟล์ในไดเรกทอรีปัจจุบัน) | แก้ตามขอบเขต W5 และยืนยันบน Windows CI แล้ว |
| §8 ข้อ 3 (allow list กว้าง) | แคบลงตาม W4 ยังเหลือ `python3 -m unittest*`, `git diff*` ที่ไม่นับ `--output` เป็นการเขียน (S6-05) และ `run_evals.py --mode contract *` ที่รับ argument ที่เปลี่ยน mode ได้ (S2-02) |
| SEC-M4 (ci_gate globs ขาด `scripts/*.py`) | แก้ตามขอบเขต W6 (ดูข้อสังเกตเรื่อง glob ข้างบน) |

### สถานะของรายการค้าง
| ข้อ | สถานะ |
| :--- | :--- |
| S6-03 (High): `cd` ต่อกันทำให้ guard ช้าและใช้หน่วยความจำเป็นกำลังสอง | **เปิดอยู่** เกิดตั้งแต่ W1 ไม่ใช่ regression ของรอบ 6 เกณฑ์ตรวจรับข้อ 3 ของ §15 ไม่ผ่าน ยังไม่ทราบว่า host ปล่อยคำสั่งต่อเมื่อ hook หมดเวลา 30 วินาที |
| S6-01, S6-01b, M6-1 (High): การแก้ S5-01 ปิดไม่หมด | **เปิดอยู่** |
| S6-02 (High): `bash -c '...'` ที่ขึ้นต้นคำสั่งทำให้ส่วนที่ตามมาไม่ถูกวิเคราะห์ และ R5-M4 | **เปิดอยู่** มีก่อน PLAN-013 |
| S6-04, S6-05 (Medium), S6-06 (Low), และรายการเดิมใน §14 (S5-03 ถึง S5-06, S3-05, R3-m1 ถึง m3) | **เปิดอยู่** |
| Minor อื่น (m6-1 ถึง m6-5 และ Minor ของรอบก่อน) | เปิดอยู่ |
| CA-1 (เกณฑ์ monotonicity ใน template ของแผนที่แตะ guard) และ CA-3 (บางส่วน) ของ [postmortem](plan-013-postmortem.md) | ยังไม่ทำ / ทำบางส่วน |
| ตาราง Gate 3 | ยัง `Pending` Human เป็นผู้กรอก |
| การเทียบกับ bash, zsh, pwsh และ cmd จริง | ยังไม่ได้ทำ ทุกตัวเลขของรอบรีวิวเทียบกับ guard เวอร์ชันเก่า |
| แผนติดตาม | **ยังไม่ได้เปิด** ข้อเสนอ: (1) จำกัดความยาวของไดเรกทอรีที่ติดตามและย้ายการตรวจความยาวไปก่อน `detect_family` (S6-03, S6-04) (2) แกะ wrapper `bash -c` และนับ `--output` ของ git เป็นการเขียน (S6-02, S6-05) เลขถัดไปที่ใช้ได้ต่อจาก PLAN-015 ต้องตรวจก่อนใช้ |

การปิดงานนี้ไม่ใช่การ sign-off Gate 3 และไม่ได้ปิดข้อ High ที่ค้าง รายละเอียดของข้อที่เปิดอยู่ไม่เผยแพร่ในไฟล์นี้ (เก็บไว้ที่ที่เก็บส่วนตัวนอก Git)
