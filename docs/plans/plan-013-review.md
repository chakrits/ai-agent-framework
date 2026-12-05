---
review_id: REV-013
pr_ref: none (local branch fix/PLAN-013-guard-hardening, not pushed) — reviewed commit 66c8a0fd43bfd1965c0747740d24b7bfcf958772, base e3e2a92
spec_ref: PLAN-013
verdict: blocked_security
---

# Code & Security Review Report

> **สถานะ: รอบที่ 1 บน `66c8a0f`** (base `e3e2a92`, v0.3.3) ยัง **ไม่ push จึงไม่มี PR และไม่มี CI run** ผลทั้งหมดมาจากการรันในสำเนาชั่วคราวบน macOS เท่านั้น commit ที่แก้แล้วจะถูกรีวิวซ้ำเป็น **รอบใหม่** (ไม่ใช่การแก้บันทึกนี้ย้อนหลัง)
>
> | ส่วน | ผลที่ `66c8a0f` |
> | :--- | :--- |
> | Code review (`code-reviewer-agent`) | `changes_requested`: Blocker 0 / Major 4 / Minor 8 (ผู้ตรวจนี้ยังไม่พบ B1 ในรอบแรก แล้วยืนยันภายหลัง ดูหัวข้อผล security) |
> | Security audit (`security-audit-agent`) | `blocked_security`: Blocker 1 (High, regression ของ W1) / Major 5 / Minor 7 |
> | **Verdict รวม (รอบที่ 1)** | **`blocked_security`** |
>
> **เหตุผล:** ตามกฎ review gate Blocker หรือ High ที่ยังเปิดอยู่ต้อง block ผู้ตรวจนี้ **ยืนยันซ้ำเองแล้วว่า B1 เป็นจริง** (ดูส่วน Security) และถือว่าเป็น Blocker การแก้และ test ของ B1 ต้องเสร็จก่อน push ไม่มีการลดความเข้มของ test oracle เดิม ทดสอบ 283 ตัวผ่านบน Python 3.14 และ 3.11 ข้อ Major ที่เหลือเป็นช่องว่างระหว่างสิ่งที่แผนและเอกสารอ้างกับพฤติกรรมจริง รายละเอียดเชิงโจมตีเก็บนอก repository

## Review Scope & Traceability Check
- **Intent / Spec:** N/A (Framework Change · security fix) / [plan-013-guard-hardening.md](plan-013-guard-hardening.md) §4, §5, §8, §9 และ Amendment A1 (§10)
- **Diff Summary (`e3e2a92...66c8a0f`):** 25 ไฟล์ +798 / -35: protected 8 ไฟล์ (`commands.py`, `guard.py`, `paths.py`, `policy.json`, `trace_hooks.py`, `sdlc_hook.py`, `sdlc-hook.cmd`, `.claude/settings.json`), entry script 10 ไฟล์ (บล็อก `sys.dont_write_bytecode` และ loader ใน `sync-adapters.py`), test ใหม่ 1 ไฟล์ (24 test), fixture 2 ไฟล์ (1 เปลี่ยนชื่อ + 1 ใหม่), test เดิม 1 ไฟล์ (+1 บรรทัด), เอกสาร 3 ไฟล์ (แผน, digest, threat model)
- **ลำดับการรีวิว:** อ่าน diff และแผนก่อน เปิด digest หลังสุด ข้อความใน digest ที่ diff ไม่รองรับ: ไม่พบข้อที่ขัดกันตรง ๆ ยกเว้นตัวเลขใน m5
- **Base ปัจจุบัน:** `origin/main` ขยับเป็น `fc5a80b` (เปลี่ยน `ROADMAP.md`, `plan-011-import-isolation.md`, `plan-011-review.md` เท่านั้น ไม่ซ้อนกับ change นี้) **ทดลอง merge ในสำเนาชั่วคราวสะอาด ไม่มี conflict** unit test และ `sync-adapters.py --check` หลัง merge ผ่านทั้ง 3.14 และ 3.11 ไม่ต้อง rebase เพื่อความถูกต้อง
- **ยังไม่ push:** ไม่มี CI run, ไม่มี Windows/Linux, ไม่มี Python 3.10/3.12

## Spec Compliance & Architectural Drift

| ข้อ | ผล | หมายเหตุ |
| :--- | :--- | :--- |
| W1 ติดตามไดเรกทอรี (POSIX, PowerShell, cmd, `git -C`, subshell) | **ตรงบางส่วน** | กรณีใน test และกรณีที่แผนระบุผ่านครบ แต่ยังมีรูปแบบคำสั่งธรรมดาที่ไม่ถูกติดตาม (M1) |
| W1 fail closed เฉพาะ `dev-coding-agent` | ตรง | `main` ผ่านตามเดิม ตรวจด้วย probe: รูปแบบที่ main session ใช้จริงใน §5 ข้อ 2 ผ่านทั้งสอง role |
| W2 role `main` ห้ามเขียน protected ด้วย tool, Human ผ่านด้วย `SDLC_ALLOW_PROTECTED=1`, `.sdlc/**` ใช้ได้ | ตรงสำหรับ Edit/Write | การเขียนด้วยคำสั่ง shell ตรงบางส่วน (M2) |
| W3 loader จาก source และ `dont_write_bytecode` | **ตรงบางส่วน** | ไม่โหลด bytecode / sourceless / extension ตามที่ test ตรวจ แต่ขอบเขตของ loader กว้างกว่าที่แผนระบุ (M4) entry script อื่นเรียก `sdlc_hook.py` จาก source (ตรวจแล้ว) จึงครอบคลุม |
| W4 allow list ระบุชื่อ | ตรง | `.claude/settings.json` ตรงกับ `trace_hooks.py` (test + `sync-adapters.py --check`) pattern ของ `unittest` คงไว้ตาม §8 ข้อ 4 แต่ดู m3 |
| W5 launcher `.cmd` | ตรงโดยการตรวจไฟล์ | ตรวจได้เฉพาะบน Windows CI (ดูส่วนด้านล่าง) |
| W6 `scripts/*.py` ใน `ci_gate_globs` | ตรง | `dev-coding-agent` ถูก block ทั้ง validator เดิม, `qa_report.py` และไฟล์ใหม่ |
| W7 เอกสาร | ตรงบางส่วน | threat model ใหม่มี แต่มีข้อความที่กว้างกว่าพฤติกรรมจริง (m6); การอัปเดต review record ของ PLAN-011 ตอน closeout ยังไม่ทำ (คาดไว้ตามแผน) |
| A1.1 path ใต้ `.worktrees/<ชื่อ>/` | **ตรงบางส่วน** | glob ถูกเทียบถูก แต่ผลข้างเคียงที่แผน §10 บอกเรื่อง test ที่ commit แล้วไม่เป็นจริงทุกกรณี (M3) |
| A1.2 role ที่ไม่ระบุใช้ `default_role` | ตรง | ครอบ `roles.get(role)` ที่เป็นค่าว่างด้วย |
| §5 ข้อ 1 test-first | ตรง (ตัวเลขต่างจากที่บันทึก) | ดู m5 |
| §5 ข้อ 8 เวลา hook | ยืนยันไม่ได้ | ผู้ implement วัดบน macOS เท่านั้น ผู้ตรวจไม่ได้วัดซ้ำ ยังไม่มีผลบน CI ทุก OS |
| §5 ข้อ 9 CI 6 jobs | **ยังไม่มีหลักฐาน** | รอหลัง push |
| §8 / §10 หลักฐานการอนุมัติ | บันทึกในแผนแล้ว | ผู้ตรวจยืนยันข้อความแชตต้นฉบับไม่ได้ |

## Verification Evidence (Tests & Linters)

รันเองบน clone ชั่วคราวของ `66c8a0f`, `SDLC_TRACE_DIR` ชั่วคราว, macOS, 2026-12-04 (Asia/Bangkok), **ไม่ใช่ CI**

| Command | 3.14.10 | 3.11.18 |
| :--- | :--- | :--- |
| `python -m unittest discover -s tests` | 283 run: 279 pass, 0 fail, 4 skip | 283 run: 279 pass, 0 fail, 4 skip |
| `scripts/sync-adapters.py --check` | PASSED | PASSED |
| `scripts/validate-context-budget.py` | PASSED | PASSED |
| `scripts/validate-contracts.py --check-defaults` | PASSED | PASSED |
| `evals/run_evals.py --mode contract` | PASSED 10/10 | PASSED 10/10 |
| `scripts/validate_work_item.py --digest-file <digest>` | PASSED (3.14) | ไม่ได้รัน |
| ทดลอง merge กับ `fc5a80b`: unit test + `sync-adapters.py --check` | ผ่าน (skip 4) | ผ่าน (skip 4) |
| `git diff --check` | สะอาด | - |
| test ใหม่ + `test_import_isolation` บน `e3e2a92` (โค้ดเดิม) | 30 run: failures 66, errors 2 (ระดับ subTest) | ไม่ได้รัน |

**Skip 4 ข้อ:** launcher `.cmd` เฉพาะ Windows (2 ข้อใน `test_guard_payloads`, 1 ข้อใน `test_guard_hardening`) และ endpoint ของ FastAPI ที่ไม่มี dependency (1 ข้อ) ข้อที่ skip ไม่ใช่การลด assertion เดิม

### Mutation (ถอยกลับทีละจุดในสำเนา แล้วรัน test ทั้งชุด)

| จุดที่ถอยกลับ | ผล |
| :--- | :--- |
| W1 การติดตาม `cd` ทั้งหมด | fail 20 |
| W1 `git -C` | fail (1 test) |
| W1 กฎ fail closed ใน `guard.py` | fail 4 |
| W1 ตัดวงเล็บ subshell | fail (1 test) |
| **W1 การรีเซ็ตหลัง `popd`** | **ไม่มี test fail (ไม่ถูกจับ)** ดู m2 |
| W2 ลบ role `main` ใน policy | fail 15 (รวม fixture) |
| W2 ข้อยกเว้น `.sdlc/**` | fail 1 |
| W2 human override | fail 7 |
| A1.1 map path ใต้ worktree | fail 9 |
| A1.2 `default_role` | fail 5 |
| W3 กลับไปใช้ loader เดิมใน `sdlc_hook.py` | fail 1 (`test_guard_package_is_compiled_from_source_not_cache`) |
| W3 ลบ `dont_write_bytecode` ใน `sdlc_hook.py`, `doctor.py`, `sync-adapters.py` (แยกครั้งละไฟล์) | fail ทั้ง 3 (structure test) |
| **W3 กลับไปใช้ loader เดิมใน `sync-adapters.py`** | **ไม่มี test fail (ไม่ถูกจับ)** ดู m2 |
| W4 เติม wildcard กลับ | fail 9 |
| W4 pattern ไม่เว้นวรรค | fail 31 |
| W5 ลบบรรทัดใน `.cmd` | fail 1 (test คงที่) |
| W6 ถอด `scripts/*.py` | fail 4 |

สรุป: test ใหม่จับการถอยกลับของ W1, W2, W3 (ฝั่ง hook), W4, W5 (เชิงคงที่), W6 และ A1 ได้ ยกเว้น 2 จุดใน m2

## Test Oracle Integrity Check
- [x] **ไม่พบการลดความเข้มของ test oracle เดิม** ไฟล์ test เดิมที่เปลี่ยนมีไฟล์เดียวคือ `tests/test_import_isolation.py` เพิ่ม assertion 1 บรรทัด (ต้องมี `sys.dont_write_bytecode = True` หลังบล็อกแยก path) ไม่ลบหรือแก้ assertion เดิม
- [x] **Fixture ที่เปลี่ยน (ยืนยันตามบันทึกใน §10):** `main-edit-constitution-allowed.json` เปลี่ยนชื่อเป็น `main-edit-constitution-denied.json` ต่างกันบรรทัดเดียวคือ `expect_exit` 0 เป็น 2 (payload, env, tracked, repo_root ไม่เปลี่ยน) เป็นการเข้มขึ้นตรงกับ W2 และมี fixture ใหม่ `...-human-override-allowed.json` (ตั้ง `SDLC_ALLOW_PROTECTED=1`, `expect_exit: 0`) ไม่มีการอ้างชื่อไฟล์เดิมจากที่อื่นใน repository ไม่มี fixture อื่นเปลี่ยน
- [x] Test ใหม่ทั้งหมดอยู่ในไฟล์ใหม่ ไม่มีการแก้ `tests/` อื่น
- หมายเหตุคุณภาพ: ดู m1 (assertion ที่เงื่อนไขซับซ้อนและครอบไม่ครบ) และ m2 (จุดที่ mutation ไม่ถูกจับ)

## Security & OWASP Findings

### ผล security audit รอบที่ 1 (`security-audit-agent`, `66c8a0f`): `blocked_security`
รายงานเต็มเก็บนอก repository (ไม่คัดลอกรายละเอียดมาที่นี่) สรุประดับที่เผยแพร่ได้:

| ข้อของ security audit | ระดับ | ผู้ตรวจนี้ยืนยันเอง | ความสัมพันธ์กับข้อของผู้ตรวจนี้ |
| :--- | :--- | :--- | :--- |
| B1 | **Blocker (High)** | **ยืนยัน (ผลตัดสินของ hook ต่อสำเนา base เทียบกับ commit ที่ตรวจ และอ่านโค้ด)** การติดตามไดเรกทอรีทำให้ `dev-coding-agent` ผ่านบางคำสั่งที่ base เคยบล็อก เป็น regression ที่ผู้ตรวจนี้ **พลาดในรอบแรก** เพราะ test และ probe ของผู้ตรวจนี้เทียบเฉพาะกรณีที่ `cd` มีผลจริง ไม่ได้เทียบกับ base ในกรณีที่ไม่มีผล | ใหม่ (เพิ่มเป็น B1 ของบันทึกนี้) |
| M1, M2 | Major | ยืนยันบางส่วน (รูปแบบที่ parser ไม่รู้จัก) | ตรงกับ M1, M2 ของผู้ตรวจนี้ |
| M3 | Major | ยืนยันที่ระดับผลตัดสิน: ข้อยกเว้นของ `main` ครอบทั้ง `.sdlc/**` ซึ่งกว้างกว่าที่เจตนา (ข้อมูลภายในและ trace) ไม่ได้ประเมินผลกระทบเชิงโจมตี | ใหม่ (S-M3) |
| M4 | Major | ยืนยัน (ตรงกับ M3 ของผู้ตรวจนี้ รวมทิศกลับของ worktree ตามรายงานนั้น ซึ่งผู้ตรวจนี้ไม่ได้ทดสอบ) | ตรงกับ M3 |
| M5 | Major | **ยืนยันจากโค้ด:** pre-commit อ่านตัวแปร override ตัวเดียวกัน จึงถ้าตั้งระดับ session ด่าน pre-commit ก็ผ่อนตามไปด้วย ซึ่งกว้างกว่าที่แผนและคู่มือบอก | ขยายจาก m6(ก) |
| m1–m7 | Minor | ไม่ได้ตรวจทุกข้อซ้ำ | รับตามรายงาน |

สถานะรายข้อตามผล security audit: BLK-1 ปิดบางส่วนและมี regression; MAJ-1 ปิดบนสำเนา; MAJ-3 แก้แล้ว รอ Windows CI; allow list ปิดบางส่วน; SEC-M4 ปิดในขอบเขตที่อนุมัติ; A1 ส่วน worktree ปิดบางส่วน; A1 ส่วน role ปิด ไฟล์สาธารณะไม่พบ recipe แต่แผน §4 W1 ละเอียดเกินไปเรื่องพฤติกรรมของ role `main` และคู่มือกล่าวเกินจริง ต้องแก้ก่อน push

**B1 (Blocker, ผู้ตรวจนี้ยืนยัน):** ตัวติดตามไดเรกทอรีแทนที่การตีความ path เดิมด้วย path ที่คำนวณหลัง `cd` โดยไม่พิจารณาว่า `cd` นั้นมีผลต่อคำสั่งถัดไปจริงหรือไม่ (ล้มเหลว, อยู่ใน subshell, pipeline, background, ถูกตัดด้วยตัวเชื่อมแบบมีเงื่อนไข) ผล: การเขียนที่ base เคยบล็อกสำหรับ `dev-coding-agent` กลับผ่าน นี่ขัดกับเจตนา "ปิดช่อง" ของ W1 และเป็นการลดการคุ้มครองเดิม ต้องแก้ให้ตีความแบบ "เพิ่ม" (ตรวจทั้งสองความเป็นไปได้: ไดเรกทอรีเดิมและไดเรกทอรีใหม่) พร้อม test ที่เทียบกับ base ทุกกรณีที่ `cd` อาจไม่มีผล

ส่วนที่ผู้ตรวจนี้ตรวจเอง (code review) ต่อไปนี้ยังคงอยู่:

- [x] ไม่พบ secret หรือ PII ในส่วนที่เปลี่ยน
- [x] ไม่พบ SQL / command injection ใหม่ในโค้ดของ guard (ไม่มีการรันคำสั่งจากข้อมูลที่วิเคราะห์) loader ใหม่ใช้ `exec(compile(...))` กับไฟล์ใน package ของ framework เอง ซึ่งอยู่ใน trust boundary เดิม
- [ ] AuthZ/ขอบเขตการคุ้มครอง: ยังมีช่องที่ guard ไม่เห็นหรือขอบเขตกว้างไม่ถึงที่อ้าง (M1–M4) และความเสี่ยงคงเหลือตาม §6 ของแผน
- ผลกระทบต่อการใช้งานที่ตรวจเพิ่มด้วย probe:
  - `dev-coding-agent` ที่ใช้ `cd` ไปยังตัวแปรแล้วเขียนไฟล์สัมพัทธ์จะถูก block (ตั้งใจตาม §4 W1 เป็น false positive ในเชิงใช้งาน ไม่ใช่ความผิดพลาด)
  - role `main` ยังรันรูปแบบคำสั่งประจำได้ (git add / commit / merge / pull, สร้าง worktree, เขียน `.sdlc/**`, `sync-adapters.py --sync`) มี false positive เล็กน้อยที่ `git restore --staged` บน protected path (m7)
  - subagent ทุกชนิดที่ไม่อยู่ใน policy (รวมผู้รีวิวและ explorer) ถูกจำกัดสิทธิ์เขียน protected path เหมือน `main` ตาม A1.2

## Findings Summary (Blocker / Major / Minor)

| ID | Severity | Location | Finding | Required Action |
| :--- | :--- | :--- | :--- | :--- |
| B1 | **Blocker** (High, security; พบโดย security audit และยืนยันซ้ำโดยผู้ตรวจนี้) | `scripts/sdlc_guard/commands.py` (`analyze`, ตัวแปร `shell_dir`) | regression ของ W1 เทียบกับ base: `dev-coding-agent` ผ่านบางคำสั่งที่ base เคยบล็อก เมื่อ `cd` ที่นำหน้าไม่มีผลต่อคำสั่งถัดไปจริง การติดตามแทนที่แทนที่จะเพิ่ม | แก้ให้ตรวจทั้งไดเรกทอรีเดิมและใหม่ เพิ่ม test เทียบกับ base ก่อน push; ส่งรอบใหม่ให้รีวิวซ้ำ |
| S-M3 | **Major** (security) | `scripts/sdlc_guard/policy.json` (`protected_writes_except` ของ `main`) | ข้อยกเว้น `.sdlc/**` ของ `main` กว้างเกินเจตนา (ครอบข้อมูลภายในและ trace) | จำกัดให้แคบลงตามที่ต้องใช้จริง หรือรับความเสี่ยงอย่างชัดแจ้ง |
| S-M5 | **Major** (security) | `scripts/sdlc_guard/precommit.py`, `guard.py`, threat model | ตัวแปร override ระดับ session ผ่อน pre-commit ด้วย กว้างกว่าที่แผนและคู่มือบอก | แยกตัวแปรหรือแก้ถ้อยคำในแผนและคู่มือ |
| M1 | **Major** | `scripts/sdlc_guard/commands.py` (`analyze`, `_CD_COMMANDS`, ตัวแยก segment), แผน §5 ข้อ 2, `docs/guides/guard-threat-model.md` | การติดตามไดเรกทอรียังไม่ครอบรูปแบบคำสั่งธรรมดาทั้งหมดที่แผนตั้งเป้า: คำสั่งเปลี่ยนไดเรกทอรีที่อยู่หลังโครงสร้างควบคุมของ shell/PowerShell บางชนิด, รูปแบบย่อของ `cd` ใน cmd, ตัวแปรที่เปลี่ยนความหมายของ `cd`, และการวิเคราะห์การเขียนของ `git` ในตระกูล PowerShell ยังไม่มี ผลคือ `dev-coding-agent` และ `main` ยังเขียนไฟล์ protected ด้วยคำสั่ง shell ได้ในบางรูปแบบ (ผู้ตรวจยืนยันด้วย probe บนทั้ง 2 role) ช่องเหล่านี้มีมาก่อน PLAN-013 ไม่ใช่ regression แต่ข้ออ้างของแผน (ปิดช่องที่ทำด้วยคำสั่งธรรมดา, fixture ครอบ "ทุกแบบ") และถ้อยคำใน threat model ไม่ตรงความจริง | เลือก 1 ใน 2: (ก) ขยาย parser ให้ครอบ แล้วเพิ่ม test (ข) บันทึกเป็นความเสี่ยงคงเหลือใน §6 และแก้ถ้อยคำใน §5 ข้อ 2 กับ threat model ให้ตรงความจริง รายละเอียดรูปแบบส่งให้ security audit เก็บนอก repository |
| M2 | **Major** | `scripts/sdlc_guard/commands.py` (การแยก redirect), แผน §5 ข้อ 3 | แผนระบุว่า role `main` เขียน protected path ด้วยคำสั่ง shell ได้ exit 2 แต่ตัวแยก redirect ไม่รู้จักตัวดำเนินการ redirect แบบหนึ่ง ทำให้การเขียนด้วยรูปแบบนั้นผ่านทั้ง `main` และ `dev-coding-agent` (มีมาก่อน PLAN-013 เมื่อตรวจบน `e3e2a92`) W2 ปิดเฉพาะ tool กับคำสั่งที่ parser อ่านออก | แก้ parser และเพิ่ม test หรือบันทึกเป็นความเสี่ยงคงเหลือพร้อมแก้ข้อความ §5 ข้อ 3 |
| M3 | **Major** | `scripts/sdlc_guard/guard.py` (`git_is_tracked(repo_root)`), `paths.py` (A1.1), แผน §10 "ผลข้างเคียงที่คาดไว้" | หลัง A1.1 path ใต้ worktree ถูกแปลงเป็นสัมพัทธ์แล้ว แต่การตัดสินว่า test "tracked" ใช้ index ของ **root ที่ติดตั้ง hook** ไม่ใช่ของ worktree ไฟล์ test ที่ commit เฉพาะใน branch ของ worktree (เช่น test ที่ PLAN-013 เองเพิ่ม) จึงไม่ถูกมองว่า tracked และ `dev-coding-agent` แก้ได้ (ผู้ตรวจยืนยันด้วยการรันกับ root ที่ไม่มีไฟล์นั้น) ต่างจากที่ §10 บอกว่าจะถูกบล็อก "จาก test ที่ commit แล้ว" ช่องนี้กระทบการคุ้มครอง test oracle ของ `dev-coding-agent` ใน worktree | ให้ `is_tracked` ใช้ git ของ worktree ที่ path นั้นอยู่ หรือบันทึกเป็นความเสี่ยงคงเหลือและแก้ข้อความ §10 และเพิ่ม test |
| M4 | **Major** | `scripts/sdlc_hook.py` / `scripts/sync-adapters.py` (`_SourceOnlyFinder`), แผน §4 W3, §5 ข้อ 4 | แผนระบุว่า loader "รับเฉพาะไฟล์ `<name>.py`" แต่ loader รับ layout แบบ package (ไดเรกทอรี) ของชื่อ module ด้วยและให้ความสำคัญก่อนไฟล์ `.py` ผู้ตรวจยืนยันในสำเนาชั่วคราวว่าโค้ดในนั้นถูกรัน พฤติกรรมเท่ากับ import ปกติ จึงไม่แย่กว่าเดิม แต่ไม่ตรงข้อความของแผน และ test ตาม §5 ข้อ 4 ครอบเฉพาะ cache / sourceless / extension จุดนี้อยู่ใน trust boundary เดียวกับ MAJ-1 (ต้องมีการเขียนใน directory ที่ถูก protect ก่อน) | ให้ loader ปฏิเสธ layout ที่ไม่ใช่ `<name>.py` หรือ `__init__.py` ของ package ที่ระบุไว้ แล้วเพิ่ม test หรือแก้ข้อความแผนให้ตรงพฤติกรรม |
| m1 | Minor | `tests/test_guard_hardening.py::test_main_session_command_shapes_still_pass` | เงื่อนไข `A or B and C and D` อ่านยากและทำให้ assertion ของ role `dev-coding-agent` ทำงานเพียง 2 จาก 6 รูปแบบ ผู้ตรวจรันครบ 6 รูปแบบด้วย probe แล้วผ่านทั้ง 2 role แต่ test เองไม่ยืนยัน (§5 ข้อ 2 ระบุทั้ง 2 role) | แยก test ต่อ role และ assert ทุกรูปแบบที่ควรผ่าน |
| m2 | Minor | `tests/test_guard_hardening.py` | mutation ที่ไม่ถูกจับ 2 จุด: การรีเซ็ตไดเรกทอรีเป็น "ไม่ทราบ" หลัง `popd`, และ loader จาก source ของ `sync-adapters.py` (test ครอบเฉพาะ `sdlc_hook.py`) | เพิ่ม test 2 ข้อ |
| m3 | Minor | `scripts/sdlc_guard/trace_hooks.py`, `.claude/settings.json` | pattern `python3 -m unittest*` และ `git status*` / `git diff*` ยังเป็นแบบไม่เว้นวรรค ซึ่งเป็นรูปแบบเดียวกับที่ W4 ปรับเพราะ "จับชื่อยาวกว่าได้" §6 รับความเสี่ยงของ unittest แล้ว แต่ไม่ได้ระบุเรื่องรูปแบบ prefix | บันทึกในแผน §6 หรือปรับเป็น `unittest` ตามด้วยช่องว่าง |
| m4 | Minor | แผน §9 / digest | วัดเวลา hook เฉพาะ macOS (52 เป็น 60 ms ตามที่บันทึก) §5 ข้อ 8 ต้องวัดทุก OS บน CI | ติดตามหลัง push |
| m5 | Minor | แผน §9, digest §5 | แผนว่า test ใหม่ fail 47 กรณีย่อยบน `e3e2a92` ผู้ตรวจรันได้ 66 failures + 2 errors (ระดับ subTest, รวม test ของ A1 ที่เพิ่มหลังตัวเลขเดิม) ตัวเลขใน §9 ล้าสมัย ไม่กระทบข้อสรุป | อัปเดตตัวเลข |
| m6 | Minor | `docs/guides/guard-threat-model.md`, `docs/operating-model/constitution.md` §2, `AGENTS.md` | (ก) threat model บอกว่า pre-commit ยังเป็นด่านสุดท้าย แต่ตัวแปร override ตัวเดียวกันมีผลกับ pre-commit ด้วย ถ้าตั้งไว้ทั้ง session ด่านนั้นก็เปิด (ข) ข้อความใน constitution §2 / AGENTS.md ยังเขียนว่า agent แก้ protected path ได้เมื่อได้รับมอบหมาย Framework Change ซึ่งไม่ตรงกับกฎ `main` ใหม่ (ค) ถ้อยคำเรื่องการเปลี่ยนไดเรกทอรีเกินกว่าที่ M1 ยืนยัน constitution เป็น protected ต้อง Human แก้ | แก้ถ้อยคำ (ข) ผ่าน Human; (ก)(ค) แก้ได้ในรอบนี้ |
| m7 | Minor | พฤติกรรมของ guard | false positive เล็กน้อย: `git restore --staged` บน protected path (แก้เฉพาะ index) ถูก block สำหรับ `main`; `dev-coding-agent` ที่ใช้ `cd` ไปยังตัวแปรแล้วเขียนไฟล์สัมพัทธ์ถูก block ตามเจตนา (ควรแจ้งในคู่มือ dev) | บันทึกในคู่มือ ไม่ต้องแก้โค้ด |
| m8 | Minor | แผน §6 / PLAN-011 | Minor ที่เปิดอยู่จาก PLAN-011 (m1, m3–m7, m9, D-1, N-1–N-4) ไม่ถูกแตะ ซึ่งตรงกับแผน (รวมเฉพาะที่แตะไฟล์เดียวกัน) ไม่พบรายการที่แตะไฟล์เดียวกันและควรรวม | ไม่ต้องทำ |

## Council Pressure-Test
- **Lenses Used:** Contrarian, Outsider, Executor (โมเดลเดียวสวมหลายมุม)
- **Preserved Dissent (Contrarian):** "ข้อความของแผนและ threat model บอกว่าช่องที่ทำด้วยคำสั่งธรรมดาถูกปิดแล้ว แต่ผู้ตรวจพบรูปแบบคำสั่งธรรมดาที่ยังผ่านอยู่หลายรูปแบบ ถ้า push ทั้งที่ข้อความยังเป็นเช่นนี้ repository สาธารณะจะอ้างความคุ้มครองที่ไม่มีจริง และ guard ที่เข้มขึ้นเฉพาะบางรูปแบบทำให้ผู้ใช้ไว้ใจเกินจริง"
- **Outsider:** คำว่า "ปิด" ใน §4 W1 และ "ติดตามไดเรกทอรี" ใน threat model อ่านได้ว่าครอบคลุมทุกรูปแบบ ผู้อ่านใหม่ไม่รู้ว่าครอบเฉพาะรูปแบบที่ parser รู้จัก ควรระบุขอบเขตตรง ๆ แบบไม่เผยรูปแบบที่ยังเปิด
- **Executor:** ทางที่เล็กที่สุดคือแก้ M3 และ M4 ในโค้ด (เล็กและตรงจุด) ส่วน M1 และ M2 ให้เลือกระหว่างขยาย parser กับบันทึกเป็นความเสี่ยงคงเหลือ แล้วให้ Human ตัดสินใน §8 ใหม่หรือภาคผนวก A2 ก่อน push
- **Blind-Spot Check (what did all passes miss?):** (1) ทุก pass วัดความถูกต้องของ parser เทียบกับ test ที่เขียนจากรูปแบบที่ผู้ implement นึกถึง ไม่มีใครทำ differential เทียบกับ shell จริง (2) W2 และ A1.2 เปลี่ยนกฎของทุก subagent พร้อมกัน ยังไม่มีหลักฐานจากการใช้งานจริงว่าผู้รีวิว/explorer ที่ต้องเขียนไฟล์ใน flow ปกติไม่ถูกบล็อก (3) W5 เป็นข้ออ้างเดียวที่ไม่มีหลักฐานเชิงพฤติกรรมเลยก่อน push
- **Blind-spot จริงที่เกิดขึ้น:** ผู้ตรวจนี้ทำ mutation และ probe แล้วยังพลาด B1 เพราะเทียบ "ทำงานถูก" ไม่เทียบ "ไม่แย่กว่า base" ในกรณีที่ `cd` ไม่มีผล security audit จับได้ ข้อนี้เป็นเหตุให้รอบถัดไปต้องรัน differential เทียบ base ทุกคำสั่งในชุด test ใหม่
- **Verdict & One Next Step:** รอบที่ 1 รวม `blocked_security` ขั้นถัดไป: แก้ B1 พร้อม test เทียบ base ตัดสินใจ M1/M2 และแก้ M3/M4, S-M3, S-M5 และถ้อยคำในแผน §4 W1 กับคู่มือ แล้ว commit ใหม่ส่งรีวิวเป็นรอบที่ 2 (ผู้ตรวจรอบ 2 บันทึกสถานะรายข้อ)

## ที่ยังไม่ได้ตรวจ / ยืนยันไม่ได้
- CI ทั้ง 6 jobs, Windows (รวม W5 จริง, `TestLauncherCmdBehaviour`), Linux, Python 3.10 และ 3.12
- พฤติกรรมของ agent client จริง: การจับคู่ allow pattern (W4) เป็นหน้าที่ของ harness ผู้ตรวจตรวจเฉพาะตัวไฟล์และ test
- ค่าที่ W5 อ้าง: ผลของตัวแปรสภาพแวดล้อมต่อ `cmd.exe` ที่ตั้งภายใน batch file ตรวจได้โดยการอ่านเท่านั้น
- เวลา hook บน OS อื่น, ข้อความแชตการอนุมัติต้นฉบับของ §8 และ §10, ผู้ที่ apply patch protected
- ผล `security-audit-agent` (แยกต่างหาก)

## Pending Gate 3 sign-off

> Human ต้องกรอกเองทุกช่อง ผู้ตรวจไม่ได้กรอกและไม่ได้ waive ข้อใด ตารางนี้ใช้ยืนยันการรับความเสี่ยงที่เหลือตาม ID ถ้าข้อ Major ถูกแก้แล้ว ให้ผู้ตรวจรอบ 2 บันทึกสถานะ "แก้แล้ว" ก่อน

| ID | ผลกระทบสั้น ๆ | การตัดสินของ Human (Accepted / Fix first / Rejected) | ผู้ตัดสิน | เวลา (Asia/Bangkok) |
| :--- | :--- | :--- | :--- | :--- |
| B1 | regression ของ W1: ผ่านคำสั่งที่ base เคยบล็อกสำหรับ `dev-coding-agent` (ต้องแก้ก่อน push ไม่ใช่ข้อรับความเสี่ยง) | Pending | Pending | Pending |
| M1 | การติดตามไดเรกทอรียังไม่ครอบทุกรูปแบบคำสั่งธรรมดา | Pending | Pending | Pending |
| S-M3 | ข้อยกเว้น `.sdlc/**` ของ `main` กว้างเกินเจตนา | Pending | Pending | Pending |
| S-M5 | ตัวแปร override ระดับ session ผ่อน pre-commit ด้วย | Pending | Pending | Pending |
| M2 | การเขียนด้วยคำสั่ง shell บางรูปแบบของ `main` ยังไม่ถูก block (parser) | Pending | Pending | Pending |
| M3 | test ที่ commit เฉพาะใน branch ของ worktree ไม่ถูกคุ้มครองจาก `dev-coding-agent` | Pending | Pending | Pending |
| M4 | ขอบเขตของ loader จาก source กว้างกว่าที่แผนระบุ | Pending | Pending | Pending |
| R-1 | ความเสี่ยงคงเหลือตาม §6: การเขียนในโค้ดที่ agent รัน (รวมไฟล์ test ใหม่) guard มองไม่เห็น | Pending | Pending | Pending |
| R-2 | ความเสี่ยงคงเหลือตาม §6: ไฟล์ตั้งค่าในเครื่องของ harness บางไฟล์ไม่ถูกคุ้มครอง | Pending | Pending | Pending |
| R-3 | ความเสี่ยงคงเหลือตาม §6: repo ซ้อนที่มี root ของตัวเองอยู่นอกขอบเขตกฎ (PLAN-012) | Pending | Pending | Pending |
| R-4 | ความเสี่ยงคงเหลือตาม §6: launcher `sh` หา interpreter จาก `PATH` | Pending | Pending | Pending |
| W5-V | W5 ยังไม่ยืนยันบน Windows CI (ยืนยันหลัง push; ถ้า test ไม่ผ่านต้องเปลี่ยนวิธีของ launcher ตาม §4 W5) | Pending | Pending | Pending |
| SEC-* | ข้อสังเกตจาก `security-audit-agent` (อ้างตาม ID ในรายงานของผู้ตรวจนั้น) | Pending | Pending | Pending |

## Gate 3 Human Sign-Off
> หมายเหตุ: Human ยอมรับความเสี่ยงที่เปิดอยู่และ push branch นี้ (ดู [plan §16](plan-013-guard-hardening.md)) แต่ผู้ตรวจอิสระรอบ 6 ยังไม่ผ่าน (`changes_requested` และ `blocked_security`) ช่องด้านล่างให้ Human กรอกเอง
> **หมายเหตุหลัง merge (บันทึกโดยผู้ปิดงาน ไม่ใช่การกรอกตาราง):** PR #29 ถูก merge เมื่อ 2026-12-05 21:29:02 +07 (`ecb660c`) ขณะตารางด้านล่างยัง `Pending` และ verdict ของผู้ตรวจอิสระรอบ 6 ยังไม่ผ่าน การยอมรับความเสี่ยงของ Human บันทึกที่ [plan §16](plan-013-guard-hardening.md) สถานะหลัง merge อยู่ที่ [plan §17](plan-013-guard-hardening.md)
- **Reviewer:** `[Human Maintainer / Tech Lead]`
- **Decision:** `Pending` (`Approved` / `Changes Requested`)
- **Timestamp:** `Pending`

---

# Round 2 · รีวิว commit `191ce0f` (บน `66c8a0f`, base `e3e2a92`)

- **ผู้ตรวจ:** `code-reviewer-agent` (ไม่ใช่ผู้เขียนโค้ด) · 2026-12-04
- **verdict รอบ 2:** `approved_for_human_gate` (ไม่มี Blocker และไม่มี Major ใหม่; ข้อค้างจากรอบ 1 คือ M1/M2 ซึ่งแผนบันทึกเป็นข้อจำกัดแล้ว รอ Human ตัดสินในตาราง Gate 3 ด้านบน ซึ่งผู้ตรวจไม่ได้กรอกและคงสถานะ Pending)
- **วิธีตรวจ:** อ่าน diff `66c8a0f..191ce0f` และ `e3e2a92..191ce0f` ก่อนอ่าน digest, differential เทียบ base ด้วยชุดคำสั่งของผู้ตรวจเอง, mutation บนสำเนา, รัน test เต็ม (`python3 -m unittest discover -s tests`: 289 test, OK, skipped=4), `sync-adapters.py --check` และ `validate-contracts.py --check-defaults` ผ่าน

## สถานะข้อค้นพบรอบ 1

| ID | สถานะ | หลักฐานของผู้ตรวจรอบ 2 |
| :--- | :--- | :--- |
| B1 | **แก้แล้ว** | `commands.py` `add()` (บรรทัด 359-364) ใส่ทั้ง token เดิมและ token ที่ resolve แล้วเป็น `path_tokens` และ `write_targets` differential ด้วยคำสั่งชุดใหม่ของผู้ตรวจ (POSIX 26,626 กรณี: รูปแบบ `cd` ที่ล้มเหลว / `\|\|` / subshell / pipeline / background / `pushd`+`popd` / `git -C` / ตัวแปร × รูปแบบเขียน 20 แบบ × เป้าหมาย 19 แบบ × 2 role; PowerShell และ Bash บน host Windows 23,040 กรณี รวม `Set-Location`, `sl`, `Push-Location`, `Pop-Location`, `cd /d`, CRLF; และ cwd อีก 4 แบบรวมใน `.worktrees/X`) ได้ **0 กรณีที่ base บล็อกแต่ `191ce0f` ปล่อย** (ปล่อยน้อยลงรวม 9,131 + 3,800 กรณี) |
| S-M5 / M5 | **แก้แล้ว** | ตัวแปรแยกเป็น `SDLC_ALLOW_PROTECTED_TOOLS` (`policy.json` บรรทัด 28) hook อ่านจาก `os.environ` ของ process hook เท่านั้น (`sdlc_hook.py` 141, 158) ไม่อ่านจาก payload (ทดสอบ `env` ใน payload ไม่มีผล) คำสั่งที่ตั้งตัวแปรในรูปแบบ prefix / `export` / `env` / `declare` ถูกบล็อกผ่าน `HUMAN_ONLY_OVERRIDES` (ลบรายการออกแล้ว test fail) ตัวแปร commit เดิมไม่เปิด tool write; `precommit.py` ไม่เปลี่ยนใน diff และยังอ่านเฉพาะ `SDLC_ALLOW_PROTECTED` |
| S-M3 / M3 | **แก้แล้ว** | `protected_writes_except` ของ `main` เหลือ `.sdlc/security/**`; `.sdlc/trace.json`, `traces/`, `state/` ถูกบล็อก (test ครอบ) |
| M4 | **แก้แล้ว** | `guard.py` `tracked_for` + `paths.worktree_name` ใช้ index ของ worktree ตรวจกับ checkout จริง (root = checkout หลัก): test ที่ commit เฉพาะ branch ของ worktree ถูกบล็อก, ไฟล์ใหม่ผ่าน, ชื่อตัวพิมพ์ต่าง / worktree ที่ไม่มีอยู่ / `..` ถูกบล็อก, path แบบ Windows (`\`, ตัวพิมพ์ต่าง, `//?/`) แยกชื่อ worktree ถูกต้อง |
| ลำดับ loader (W3) | **แก้เกือบครบ** | submodule รับเฉพาะ `<name>.py` ตรวจแล้ว ดูข้อ R2-m1 สำหรับส่วนที่เหลือ |
| m3 (allow list) | **แก้แล้ว** | `.claude/settings.json` และ `trace_hooks.py` จำกัด `run_evals.py` ที่ `--mode contract` ตรงกัน (mutation ทั้งสองจุดถูก test จับ) `sync-adapters.py --check` ผ่าน |
| M1 | **ค้าง** (ตามที่แผน §11 บันทึก) | ไม่ใช่ regression ของรอบนี้; ผู้ตรวจไม่ได้ตรวจซ้ำรูปแบบที่ค้าง เพราะขอบเขตรอบ 2 คือยืนยันการแก้ ไม่ใช่ขยายการค้นหา |
| M2 | **ค้าง** (ตามที่แผน §11 บันทึก) | เหมือน M1 |
| m1, m2, m4-m8 | m2 แก้บางส่วน ที่เหลือไม่เปลี่ยน | ดู R2-m2 |

## ข้อค้นพบรอบ 2

| ID | ระดับ | ตำแหน่ง | ข้อค้นพบ (ไม่ใส่วิธีทำซ้ำ) | ข้อเสนอ |
| :--- | :--- | :--- | :--- | :--- |
| R2-m1 | Minor | `scripts/sdlc_hook.py:40-51`, `scripts/sync-adapters.py:27-38` | finder คืน `None` เมื่อไม่มี `<name>.py` ทำให้ import ตกไปที่ finder มาตรฐานซึ่งยังหา package directory หรือไฟล์ sourceless ใต้ `sdlc_guard` ได้ ผู้ตรวจยืนยันบนสำเนา ปัจจุบันไม่มีโค้ดของ framework import ชื่อ module ที่ไม่มีไฟล์ `.py` จึงไม่มีผลต่อ flow จริง แต่ข้อความแผน §4 W3 ("รับเฉพาะ `<name>.py`") ตรงเฉพาะกรณีที่ module มีอยู่ | ให้ finder ปฏิเสธ (raise `ModuleNotFoundError`) ทุกชื่อใต้ namespace ที่ไม่มี `<name>.py` หรือแก้ข้อความแผนให้ระบุขอบเขตนี้ |
| R2-m2 | Minor | `tests/test_guard_hardening.py` | mutation sanity: 13 จาก 15 การย้อนการแก้ที่ลอง ถูก test จับ (B1 ทั้งสองทิศ, ชื่อตัวแปร, `.sdlc/**`, index ของ worktree, `HUMAN_ONLY_OVERRIDES`, ข้อความบล็อก, allow list ทั้ง 2 จุด, `worktree_name`, package dir ของ `sdlc_hook.py`) ที่รอดมี 2 จุด: (ก) loader ของ `sync-adapters.py` ไม่มี test เลย (ย้อนกลับเป็นแบบรับ package dir แล้ว test ยังผ่าน; ค้างจาก round-1 m2) (ข) เงื่อนไขชั้นเดียว (`count(".") == 1`) ไม่มี test อีกทั้งไม่มี test ว่า `SDLC_ALLOW_PROTECTED_TOOLS` ไม่ผ่อน pre-commit | เพิ่ม test 3 ข้อ |
| R2-m3 | Minor | `docs/plans/plan-013-guard-hardening.md` §5 ข้อ 3, §9, §11; `docs/guides/agent-trace-manual.md:85` | ถ้อยคำล้าสมัย: §5 ข้อ 3 ยังระบุว่า `main` เขียน protected ด้วยคำสั่ง shell ได้ exit 2 (เกินจริงเมื่อเทียบกับ M2 ที่ §11 รับว่าค้าง); §9 ยังเขียน "24 test" และ "47 กรณีย่อย" (ตอนนี้ 30 test); §11 ยังเขียน "ยังไม่ commit" ทั้งที่ commit แล้ว และเขียนว่าเทียบ base 452 แบบ (ตัวเลขเล็กกว่าที่ผู้ตรวจพบว่าทำได้จริง ไม่เป็นปัญหา); คู่มือ trace บรรทัด 85 บอกว่า agent หลักแก้ `.sdlc/trace.json` ตรง ๆ ได้ ซึ่งไม่ตรงกับ S-M3 ที่แก้แล้ว (เข้มขึ้น ไม่ใช่ช่องโหว่) | แก้ถ้อยคำ |
| R2-m4 | Minor | `docs/guides/guard-threat-model.md` | ตัวแปร override ตั้งผ่านไฟล์ตั้งค่า shell ของผู้ใช้เพื่อให้มีผลใน session ถัดไปได้ด้วยคำสั่งที่ guard ไม่มองว่าเป็นการตั้งตัวแปร เป็นความเสี่ยงชนิดเดียวกับ R-2 (ไฟล์ตั้งค่าในเครื่อง) และมีอยู่ก่อนกับ `SDLC_ALLOW_PROTECTED` ไม่ใช่ regression | เพิ่มหนึ่งบรรทัดใต้ R-2 |
| R2-n1 | Info | cross-platform | `.cmd` เป็น CRLF ตาม `.gitattributes`; test อ่านด้วย `read_text` จึงไม่สะดุดที่ CRLF; test W5 ชนิดพฤติกรรมยังข้ามบน macOS ตามที่รู้ (W5-V ยังเปิด) path Windows ของ M4 ตรวจแบบ static ไม่ได้รันบน Windows จริง | ยืนยันบน CI หลัง push |

ไม่พบ regression ใหม่ ข้อความบล็อกใหม่ (คำแนะนำให้รันจาก root) ปรากฏจริงและมี test (ลบข้อความแล้ว test fail) ไม่พบการอ้างเกินจริงใน threat model ฉบับปัจจุบัน

## Council Pressure-Test (รอบ 2)
- **Contrarian (เก็บไว้ตามที่ตั้งใจ):** "B1 ถูกแก้ด้วยการตรวจทั้งสองการตีความ ซึ่งปลอดภัยโดยการเพิ่ม false positive ไม่ใช่โดยความเข้าใจ shell ที่ถูกต้อง ผู้ใช้ที่เจอ block จะเรียนรู้ว่าต้องเลี่ยง `cd` แล้วจะหาทางอ้อมแทน"
- **Outsider:** ข้อความบล็อกใหม่แนะวิธีออกแล้ว แต่ผู้อ่านยังไม่รู้ว่ากฎของ `main` กับ `dev-coding-agent` ต่างกันอย่างไร ควรมีหนึ่งย่อหน้าในคู่มือ dev
- **Executor:** ทางเล็กสุดก่อน push คือ test ของ R2-m2 และแก้ถ้อยคำ R2-m3 (ไม่แตะ protected path); R2-m1 ต้อง Human apply เพราะอยู่ใน protected
- **Blind-spot check:** รอบนี้ทำ differential เทียบ base ตามที่รอบ 1 ระบุแล้ว สิ่งที่ยังไม่ได้ทำคือเทียบกับ shell จริง (M1/M2 ค้าง) และการวัดเวลา hook บน OS อื่น
- **Next step:** ให้ Human ตัดสิน M1/M2 และ R-1 ถึง R-4 ในตาราง Gate 3 ด้านบน แล้วจึง push; ตารางยังเป็น Pending ทุกช่อง

## Evidence ที่ไม่ใส่ใน repo
ชุดคำสั่งและผลเทียบ base เก็บเฉพาะในเครื่องของผู้ตรวจ ไม่ได้ commit

---

# Round 3 · รีวิว delta `191ce0f..f91023b` (base เทียบ regression: `e3e2a92`)

- **ผู้ตรวจ:** `code-reviewer-agent` (ไม่ใช่ผู้เขียนโค้ด) · 2026-12-04
- **verdict รอบ 3:** `changes_requested` (Blocker 0 / Major 2 / Minor 5) ตาราง Gate 3 ด้านบนยัง Pending ทุกช่อง ไม่ได้กรอกหรือ waive อะไร
- **ขอบเขต/วิธีตรวจ:** อ่าน raw diff `191ce0f..f91023b` ก่อน digest; สร้าง corpus ของผมเอง (posix 607, powershell 61, cmd 40 คำสั่ง x role main และ `dev-coding-agent`, รวม Write/Edit และ symlink จริงบน macOS) เทียบ `analyze` และ `decide` กับ `e3e2a92` และ `191ce0f`; mutation 7 จุด; รัน `python3 -m unittest discover -s tests` (SDLC_TRACE_DIR เป็น temp) ได้ **294 tests, OK (skipped=4)** ตรงกับที่อ้าง รายละเอียดวิธีทำซ้ำเก็บที่ `.sdlc/security/plan-013/round3-reproductions.md` (gitignored)

## ผล regression
ไม่พบ regression: ไม่มีคำสั่งใน corpus ที่ `e3e2a92` หรือ `191ce0f` บล็อกแล้วตัวใหม่ปล่อย (ทั้ง role main และ dev, ทุก family) ส่วนที่บล็อกเพิ่มเป็นรูป glued ที่ตั้งใจ ไม่พบ false positive เพิ่มกับคำสั่งทั่วไป 40 แบบ (`git commit -m "a > b"`, `python3 -c "print(1>0)"`, `--format=a>b`, `$((3>2))`, `[[ 3 > 2 ]]`, `2>&1`, `&>/dev/null`, heredoc, `<<<`, `<(..)`, `awk '$1>3'`, `grep "<div>"`, `tee x < y`, export `--out` ไปที่อนุญาต) Symlink: ทดสอบ repo root ใต้ `/var` (symlink ไป `/private/var`), โฟลเดอร์แม่เป็น symlink, leaf dangling, symlink แบบ absolute, symlink loop, path ตัวพิมพ์ใหญ่: ทุกกรณีให้ผลถูก และการ remap root ทำงาน (ไม่ทำให้ path ปกติถูกบล็อก)

## Findings

| ID | ระดับ | ตำแหน่ง | ข้อค้นพบ | ข้อเสนอ |
| :--- | :--- | :--- | :--- | :--- |
| R3-M1 | **Major** | `scripts/sdlc_guard/commands.py:452-459` | `>&` ที่มีช่องว่างตามหลัง (`cmd >& FILE`, รูป bash ที่พบบ่อยกว่ารูป glued) ไม่ถูกนับเป็น write: โค้ดดึง token ถัดไปมาเป็น target ก่อน แล้วจึงตัด `&` ทำให้ target ว่างและ token ถัดไปถูกใช้เป็น argument ปกติ ทั้ง main และ dev ผ่าน (base ก็ผ่าน จึงไม่ใช่ regression) แต่แผน §12 อ้างว่า `>&` ถูกวิเคราะห์ ผู้ใช้อ่านแล้วเข้าใจว่าครอบคลุม | ตัด `&` ออกก่อนเช็ก `if not target` แล้วดึง token ถัดไป (ยกเว้น `&N` และ `&-`) และเพิ่ม test รูปมีช่องว่าง |
| R3-M2 | **Major** | `scripts/sdlc_guard/commands.py:501-508`, `570-576` | S2-01 ปิดไม่สนิท: `_trace_out_targets` มองหาเฉพาะ `--out` ตรง ๆ และคืนค่าแรก แต่ argparse ของ `sdlc_trace.py export` (`trace_cli.py:424`, ไม่ได้ปิด `allow_abbrev`) รับ prefix ที่ไม่กำกวม (`--ou`, `--o`) และใช้ค่าหลังสุดเมื่อมี `--out` ซ้ำ จึงเขียนไฟล์ปลายทางโดยไม่ถูกตรวจ (ยืนยันกับ argparse จริง; ปล่อยทั้ง main และ dev) นี่คือเส้นทางเขียน protected path ที่ fix ตั้งใจปิด | ตรวจทุก token ที่เป็น prefix ของ `--out` (ยาว >= 3) และทุกค่าที่ซ้ำ ไม่ใช่เฉพาะค่าแรก หรือบล็อก/ตรวจทุก flag ที่ไม่รู้จักของ `export`; อีกทางคือตั้ง `allow_abbrev=False` ใน `build_parser` (ยังต้องจัดการ repeat) |
| R3-m1 | Minor | `commands.py:143`, `200` (และ `split_segments` บรรทัด 107) | ตัวสแกนใช้ escape ภายใน double quote ของ family `cmd` ด้วย แต่ใน cmd อักขระ `^` ไม่เป็น escape ในเครื่องหมายคำพูด ทำให้ `"...^">FILE` อ่านผิดและ redirect ไม่ถูกนับ (มีอยู่เดิมใน split/tokenizer จึงไม่ใช่ regression; delta คัดลอกพฤติกรรมเดิม) | ใน family `cmd` ปิด escape เมื่ออยู่ใน quote |
| R3-m2 | Minor | `commands.py:132-187` | ANSI-C quoting (`$'..\'..'`) แล้วตามด้วย redirect แบบ glued ไม่ถูกนับ เพราะตัวสแกนมอง `\'` ใน single quote เป็นตัวปิด (รูปมีช่องว่างยังถูกบล็อก) รูปแบบ shell เฉพาะทาง จัดเข้ากลุ่ม M1/M2 ที่ Human รับรู้แล้ว | จดไว้ใน §12 รายการค้าง |
| R3-m3 | Minor | `commands.py:176` | heuristic `written[-1:] in {"&","*"}` ทำให้ `x*>FILE` (PowerShell: ยังไม่ได้ยืนยันกับ pwsh จริง ว่า `*>` ต้องอยู่ต้น token หรือไม่) ผ่าน และ output ของ process substitution `>(tee FILE)` ผ่านเหมือน base | ยืนยันกับ pwsh จริง หรือจดเป็นข้อจำกัด |
| R3-m4 | Minor | `tests/test_guard_hardening.py` (`TestGluedRedirectsAndTraceExport`) | test oracle: mutation 7 จุดของ delta: จับได้ 6 (ถอด `>\|`/`>&` ใน split_segments, ถอด `_space_redirects`, ถอด `_trace_out_targets`, ถอด `>&file` strip, symlink ย้อนเป็น lexists, ถอด root remap แต่ **จับได้เฉพาะบน macOS** ที่ tmp อยู่ใต้ symlink; บน Linux CI `/tmp` ไม่ใช่ symlink จึงไม่ครอบ remap) ที่หลุดคือบล็อก `<` (`commands.py:443`): ถอดแล้ว test ยังผ่านทั้งที่พฤติกรรมเปลี่ยน (`tee docs/a.md < scripts/sdlc_guard/guard.py` ที่ควรผ่านจะถูกบล็อกผิด) | เพิ่ม test `tee OUT < PROTECTED` ควรผ่าน และ test symlink root ที่สร้าง symlink เองให้ไม่ขึ้นกับ OS |
| R3-m5 | Minor | `docs/plans/plan-013-guard-hardening.md` §12 | ถ้อยคำเกินจริง: "redirect ที่เขียนติดคำสั่ง ... ถูกวิเคราะห์เหมือนรูปแบบที่มีช่องว่าง" และ "`--out` ... นับเป็น write target" จริงเฉพาะรูปมาตรฐาน ดู R3-M1, R3-M2, R3-m1, R3-m2 และรายการ M1/M2 ที่ค้าง | แก้ถ้อยคำหลังแก้ R3-M1/M2 หรือเพิ่ม "เฉพาะรูปที่ guard อ่านออก" และระบุ `>& FILE` |

ตรวจแล้วไม่พบปัญหา (เพื่อไม่ให้ซ้ำรอบหน้า): `^>` ของ cmd (escape ถูก, `^^>` ยังเป็น redirect), backtick ของ PowerShell, `-gt`, `2>&1`, `>&2`, `>&-`, `*>` แบบมีช่องว่าง, `<` ใน PowerShell/cmd, path แบบ backslash ของ Windows, `a>b` ใน quote, `\>` ที่ตามด้วย `&` หรือ `|` (ยังแยก segment ถูก), ตัวพิมพ์ใหญ่บนไฟล์ระบบ case-insensitive, symlink loop (realpath ไม่ throw), documents ส่วนอื่นที่แก้ (threat model, trace manual, จำนวน test 24/30/35 ตรงกับไฟล์)

## Council Pressure-Test (รอบ 3)
ไม่บังคับ (diff ไม่ใช่ `risk_tier: high` ตามที่ระบุ) แต่เปลี่ยนเป็น security hardening จึงตรวจ blind-spot สั้น ๆ:
- **Contrarian:** "ยิ่งเพิ่มการ parse shell ทีละรูป ยิ่งมีรูปที่หลุดอีก (>& มีช่องว่าง, abbrev ของ argparse)" เก็บคำเตือนนี้ไว้: ทางที่ยั่งยืนคือ deny-by-default สำหรับสิ่งที่ parser ไม่แน่ใจ (flag ที่ไม่รู้จักของ `export`, redirect ที่ target ว่าง) แทนการไล่ปิดรูปทีละอัน
- **Executor:** แก้ R3-M1 และ R3-M2 (สองจุดเล็ก ไม่แตะ protected path ของ policy) พร้อม test แล้วจึงนำไป Gate 3
- **Blind-spot check:** ทุกรอบเทียบกับ parser ของ guard เอง ยังไม่ได้เทียบกับ bash/pwsh/cmd จริงสำหรับ corpus ทั้งหมด (ยืนยันเฉพาะ argparse จริง)
- **Next step:** แก้ R3-M1/R3-M2 + test แล้วให้ผู้ตรวจรอบ 4 ตรวจเฉพาะ delta

### ผล security audit รอบที่ 3 (`security-audit-agent`, `f91023b`): `blocked_security`
- **Blocker (regression ของรอบ 3):** S3-01 operator ใน quote หรือถูก escape ทำให้ปลายทาง redirect หาย (เทียบ base: บล็อกแล้วปล่อย) · S3-02 กฎ `export --out` แทนที่ปลายทางเขียนของคำสั่งอื่นที่มีชื่อ script เป็นอาร์กิวเมนต์
- **Medium:** S3-03 `--out` แบบตัวย่อ, ซ้ำ และทาง `traces export` ไม่ถูกนับ · S3-04 `>& FILE` แบบมีช่องว่าง (มีก่อน PLAN-013)
- **Low-Medium:** S3-05 `..` หลัง symlink, symlink ในคำสั่งเดียวกัน, wrapper `sudo sh -c` และ `env X=1 bash -c`
- **ตรวจแล้วปิดจริง:** S2-04 (symlink ของโฟลเดอร์แม่ รวมข้อยกเว้น `.sdlc/security/**`) และ regression ของ cd-wrapper (78,228 กรณี ไม่มี)
- **แก้แล้วในรอบ 4:** S3-01 ถึง S3-04 (ดู §13 ของแผน) ผู้ตรวจรอบ 4 ต้องตรวจซ้ำเฉพาะ delta ตารางยืนยันความเสี่ยง Gate 3 ยังเป็น Pending

---

# Round 4 · รีวิว delta `f91023b..f4f8476` (base เทียบ regression: `e3e2a92`, `191ce0f`, `f91023b`)

- **ผู้ตรวจ:** `code-reviewer-agent` (ไม่ใช่ผู้เขียนโค้ด) · 2026-12-05
- **verdict รอบ 4:** `blocked_security` (Blocker 3 / Major 3 / Minor 4) ตาราง Gate 3 ด้านบนยัง Pending ทุกช่อง ไม่ได้กรอกหรือ waive อะไร
- **ขอบเขต/วิธีตรวจ:** อ่าน raw diff ก่อน digest; สร้าง corpus ของผมเอง (ประมาณ 101,000 การตัดสิน: posix 32,500 แบบ, PowerShell 3,900, cmd 2,200 x role main/`dev-coding-agent` x tool Bash/PowerShell x windows_host on/off) เทียบ `decide` กับ `e3e2a92`, `191ce0f`, `f91023b`; mutation 3 จุดในสำเนา; รัน `python3 -m unittest discover -s tests` (SDLC_TRACE_DIR เป็น temp) ได้ **302 tests, OK (skipped=4)** ตรงกับที่อ้าง ยังไม่ได้เทียบกับ bash/pwsh/cmd จริง (อ้างอิงพฤติกรรม shell จากความรู้ ไม่ได้รันยืนยัน) รายละเอียดวิธีทำซ้ำเก็บที่ `.sdlc/security/plan-013/round4-reproductions.md` (gitignored)

## ผล regression
พบกรณีที่ base บล็อกแล้ว HEAD ปล่อย ซึ่งขัดกับข้ออ้างใน §13 ของแผน ("ไม่มีกรณีที่ตัวเปรียบเทียบบล็อกแล้วโค้ดใหม่ปล่อย", 6,318 คำสั่ง): corpus ของ §13 ไม่มีรูปแบบด้านล่าง ส่วนที่ปรับดีขึ้นจริง: operator ใน quote/escape ไม่กินปลายทางจริง, `>& FILE` มีช่องว่าง, `--o`/`--ou`/ซ้ำ/`traces export`, script ที่เป็นอาร์กิวเมนต์ของ `cat`/`git add` ไม่แทนที่ปลายทางเขียนอีก

## Findings

| ID | ระดับ | ตำแหน่ง | ข้อค้นพบ | ข้อเสนอ |
| :--- | :--- | :--- | :--- | :--- |
| R4-B1 | **Blocker** (regression vs `f91023b`) | `scripts/sdlc_guard/commands.py:532` | กฎ `export --out` ใช้เฉพาะเมื่อ `tokens[0]` เป็น interpreter หรือตัว script เอง ทำให้ wrapper ที่ `_strip_prefixes` ไม่ปอก (`timeout`, `xargs`, `sudo -u/-E`, `env -i/-u/-S`, `nice -n`, `setsid`, `stdbuf`, `uv/poetry run`, `winpty`, `{ ...; }`, `if/then/do/!`, `time -p`) เขียนไฟล์ protected ได้ ทั้ง main และ dev (f91023b บล็อก) | เมื่อรวมแบบ union แล้ว head check ไม่จำเป็นต่อการแก้ S3-02: ลบ head check หรือหา token ที่เป็น script ที่ตำแหน่งใดก็ได้ใน segment และยอมรับ over-block ของ `cat scripts/sdlc_trace.py export --out X` |
| R4-B2 | **Blocker** (regression vs `191ce0f`, `f91023b`) | `commands.py:138-190` (`_mark_redirects`), `split_segments` | ตัวสแกน quote ไม่รู้จัก comment และ ANSI-C: (a) บรรทัด comment ที่มี `'` หรือ `"` เช่น `# don't` ตามด้วยบรรทัดที่มี `> FILE` ทำให้ `>` ถูกอ่านเป็นอยู่ใน quote และไม่นับเป็นการเขียน (shell จริงข้าม comment แล้วเขียนไฟล์) (b) `echo $'it\'s' > FILE` แบบมีช่องว่าง (round 3 รู้เฉพาะแบบติดกัน R3-m2 ตอนนี้แบบมีช่องว่างที่ base เคยบล็อกก็หลุด) ทั้งสองปล่อยทั้ง main และ dev; comment ที่มี apostrophe พบได้ทั่วไปในคำสั่งของ agent | fail closed: เมื่อ quote ไม่ปิดหรือ segment มี `#`/`$'` ที่สแกนไม่แน่ใจ ให้ใช้ผลของ whitespace-split แบบเดิมรวมกับผลใหม่ (union) หรือบล็อก; ตัด comment (`#` ต้นคำ) ก่อนสแกน และรองรับ `\'` ใน `$'..'` |
| R4-B3 | **Blocker** (regression vs `191ce0f`, `f91023b`) | `commands.py:248-272` (`detect_family`) ร่วมกับ `^` escape ของ family cmd | `cmd /c echo x ^> FILE` ที่ไม่มี quote ผ่าน Bash หรือ PowerShell tool: shell ชั้นนอกมอง `>` เป็น redirect ของตัวเอง (`^` เป็นตัวอักษรธรรมดา) แต่ guard วิเคราะห์เฉพาะข้อความด้านใน ซึ่ง `^>` ถูกมองเป็น literal จึงไม่พบการเขียน (base เคยบล็อกเพราะไม่ใส่ใจ `^`) รูปแบบมี quote (`"echo x ^> T"`) ปล่อยถูกต้อง | วิเคราะห์ข้อความชั้นนอกด้วย family ของ tool ก่อน unwrap (นับ redirect ที่อยู่นอกอาร์กิวเมนต์ของ `-c`/`/c`) และบล็อกเมื่อไม่แน่ใจ; ปัญหาเดียวกันทำให้ `bash -c 'echo x' > FILE` หลุดมาตั้งแต่ base (ดู R4-m2) |
| R4-M1 | Major (false positive ใหม่) | `commands.py:464-481` | `<&N`, `<&-` และ `<>` ไม่ผ่านการจัดการ `&` (เงื่อนไข `op != "<"`) ได้ target ว่างและเข้า `unreadable_redirects` ทำให้คำสั่งปกติถูกบล็อกทั้ง main และ dev: `exec 3<&0`, `cat <&3`, `foo <&-`, `docker exec -i x sh <&0`, `exec 3<&-` (base ปล่อยทั้งหมด) ข้อความแนะนำ `'< <file>'` ก็ทำให้สับสน | ให้ `<&` ใช้ตรรกะ dup เหมือน `>&` (ตัวเลขหรือ `-` ไม่นับเป็นไฟล์) และจัด `<>` เป็นการเขียนที่ตรวจ target แทนการ fail ด้วย unreadable; แก้ถ้อยคำข้อความ |
| R4-M2 | Major (test oracle) | `tests/test_guard_hardening.py` (`TestOperatorsInQuotesAndTraceScriptArguments`) | mutation ในสำเนา: ถอด quote awareness ของ `_mark_redirects` และถอด head check ของ `_trace_out_targets` แล้ว test ทั้งชุด 8 ตัวยังผ่าน (ถอด `unreadable_redirects` จับได้ 4 ตัว) test จึงไม่ปักพฤติกรรมที่แผนอ้างว่าแก้ S3-01/S3-02 และไม่มี test ของ wrapper, comment, ANSI-C, `<&N` | เพิ่ม test ที่ล้มเมื่อ revert แต่ละ fix (operator ใน quote ตามด้วย redirect จริง, script เป็นอาร์กิวเมนต์พร้อม `--out` ที่ไม่ใช่ปลายทาง) และ test ของ R4-B1 ถึง R4-M1 |
| R4-M3 | Major (doc overclaim) | `docs/plans/plan-013-guard-hardening.md` §13 บรรทัด "test เพิ่มเป็น 43 ตัว ... ไม่มีกรณีที่ตัวเปรียบเทียบบล็อกแล้วโค้ดใหม่ปล่อย"; §13 S3-04 | ข้ออ้างผิดตาม R4-B1 ถึง R4-B3; "ทุก shell family" เกินจริงเมื่อไม่ได้เทียบ shell จริง; threat model บรรทัดที่เพิ่มไม่กล่าวถึง comment, ANSI-C แบบมีช่องว่าง, wrapper, `python -m` | แก้ถ้อยคำหลังแก้โค้ด หรือระบุขอบเขต corpus และรายการที่ยังเปิด |
| R4-m1 | Minor | `commands.py:526-545` | `python3 -m scripts.sdlc_trace export --out F` และ `-c runpy` ไม่ถูกนับเป็นเขียน (ทุก base) แผน §13 ไม่ระบุเป็นข้อจำกัด | จดใน §12/§13 หรือรองรับ `-m` |
| R4-m2 | Minor | `commands.py:263-272` | redirect ที่อยู่นอกอาร์กิวเมนต์ของ wrapper หลุด: `bash -c 'echo x' > FILE`, `sh -c '...' 2>FILE` (ทุก base ไม่ใช่ regression) | รวมกับ R4-B3 |
| R4-m3 | Minor | `commands.py` (สแกน `$'..'`, `\<newline>`, brace/variable) | `echo x > $'FILE'`, `echo x \<newline>> FILE`, `> {FILE,/dev/null}`, `> $T` ยังหลุด (ทุก base) | จดเป็นข้อจำกัดที่ยอมรับใน threat model |
| R4-m4 | Minor | `commands.py:176` | `2>&1>FILE` (fd ต่อกับ `>` ถัดไป) ได้ target ว่างและเข้า unreadable ตรวจเฉพาะ FILE ที่ protected ว่าบล็อกอยู่แล้ว ยังไม่ได้ยืนยันว่า FILE ปกติถูกบล็อกผิดหรือไม่ | เพิ่ม test รูปนี้ |

ตรวจแล้วไม่พบปัญหา: sentinel injection (`\x01`, U+FFFD) ใน posix/PowerShell/cmd, `echo ">x" >y`, escape `\>`, backtick ของ PowerShell, `^>` ใน cmd ที่อยู่ใน shell เดียวกัน, here-doc/here-string ติดคำสั่ง, `2>&1`/`>&2`/`&>/dev/null`/`>&-`, `>&` และ `1>& FILE` มีช่องว่าง, หลาย redirect ต่อ segment, `{fd}>`, `--o`/`--ou`/`--out=`/ซ้ำ/`sdlc_hook.py traces export`, prefix `A=1`/`env A=1`/`sudo`/`nohup`/`time`/`nice`/`command`/`exec`, การรัน `./scripts/sdlc_trace.py` และ path เต็ม, `git commit -m "a > b"` และคำสั่งทั่วไปอีกราว 150 แบบไม่มี false positive นอกจาก R4-M1

## Council Pressure-Test (รอบ 4)
- **Contrarian (เก็บไว้ตามต้นฉบับ):** "ทุกรอบแก้ด้วยการทำ parser ให้ฉลาดขึ้นแล้วเกิด regression ใหม่ที่ corpus ของผู้แก้ไม่มี รอบนี้เกิดจากการเปลี่ยนจาก whitespace-split (ปลอดภัยแบบเผื่อ) เป็น scanner ที่แม่นแต่ผิดเมื่อ shell ซับซ้อนกว่าที่ scanner รู้"
- **Executor:** ทำให้ผลใหม่เป็น union กับผลแบบเดิม (whitespace-split) จึงไม่มี case ที่ base บล็อกแล้วหลุด แล้วค่อยลด false positive ทีละรูป
- **Blind-spot check:** ทุก test และ corpus ยังเทียบกับ parser ของ guard เอง ไม่ใช่ bash/pwsh/cmd จริง ผู้แก้ควรมี differential corpus ที่ผูกกับ base เป็น test ใน repo (ไม่ใช่เฉพาะผลสรุปในเอกสาร)
- **Next step:** แก้ R4-B1 ถึง R4-B3 โดยใช้ union กับ base, แก้ R4-M1, เพิ่ม regression test ที่ revert แล้วล้ม, แล้วตรวจรอบ 5 เฉพาะ delta

### ผลรอบที่ 4 (`f4f8476`): `blocked_security` จากผู้ตรวจทั้งสอง
- **ผู้ตรวจ security:** Blocker 2 (S4-01 quote ไม่ปิดหรือคอมเมนต์ที่มี apostrophe ทำให้ redirect จริงไม่มีเครื่องหมาย, S4-02 การต่อบรรทัดหลัง operator) · Medium 2 (S4-03 `>>|`, `>!`, `>>!`, S4-04 operator ที่ติดกับคำก่อนหน้า) · Low 1 (S4-05 false positive ของ `<&N`) การสุ่ม 150,000 คำสั่งพบ 7,176 กรณีที่ base บล็อกแล้ว `f4f8476` ปล่อย
- **ผู้ตรวจโค้ด:** Blocker 3 (R4-B1 wrapper ของ `export --out`, R4-B2 คอมเมนต์และ ANSI-C quoting, R4-B3 `cmd /c ... ^>`), Major 3 (R4-M1 `<&N`, R4-M2 test ไม่ยึดการแก้, R4-M3 ข้อความเกินจริง)
- **แก้แล้วในรอบ 5:** ดู §14 ของแผน (รวมผลกับวิธีเดิมเพื่อให้เพิ่มได้อย่างเดียว) ผู้ตรวจรอบ 5 ต้องตรวจซ้ำเฉพาะ delta ตาราง Gate 3 ยังเป็น Pending

---

# Round 5 · รีวิว delta `f4f8476..9d957ab` (base เทียบ regression: `e3e2a92`, `191ce0f`, `f91023b`, `f4f8476`)

- **ผู้ตรวจ:** `code-reviewer-agent` (ไม่ใช่ผู้เขียนโค้ด) · 2026-12-05
- **verdict รอบ 5:** `changes_requested` (Blocker 0 / Major 4 / Minor 5) ตาราง Gate 3 ด้านบนยัง Pending ทุกช่อง ไม่ได้กรอกหรือ waive อะไร
- **ขอบเขต/วิธีตรวจ:** อ่าน raw diff ก่อน digest, ตรวจข้ออ้าง "superset" เชิงโครงสร้างก่อน แล้วสร้าง fuzz ของผมเอง (ไม่ใช้ของผู้เขียน): คำสั่ง 240,000 แบบ (quote/comment/ANSI-C/line continuation/backtick/heredoc/wrapper 35 แบบรวม `bash -c`, `cmd /c`, `powershell -Command`, redirect กว่า 30 รูปทั้งติดและเว้นวรรค, คลัง PowerShell และ cmd, ทั้งสอง role, tool Bash/PowerShell, windows_host on/off) เทียบ `decide` ของทุก base; path ของ Write/Edit/MultiEdit/Read 60,000 แบบ; เปรียบเทียบ facts ระดับ `analyze` + `dangerous_command_reasons` กับ `191ce0f` และ `e3e2a92` ด้วยคำสั่งสุ่ม 240,000 แบบ; คำสั่งชีวิตประจำวันราว 190 แบบ; วัดเวลา; mutation 21 จุดบนสำเนา รัน `python3 -m unittest discover -s tests` ได้ **308 tests OK (skipped=4)** และ contract eval **10/10** ตรงกับที่อ้าง ยังไม่ได้เทียบกับ bash/zsh/pwsh/cmd จริง รายละเอียดวิธีทำซ้ำเก็บที่ `.sdlc/security/plan-013/round5-reproductions.md` (gitignored)

## ผล regression
- **เทียบ `e3e2a92` และ `191ce0f`: ไม่พบกรณีที่ base บล็อกแล้ว HEAD ปล่อย** (0 จาก 240,000 + 160,000 decision, 0 จาก 60,000 path, 0 ของ fact ที่หายจาก `191ce0f` ใน 240,000 คำสั่ง) ข้ออ้างของแผนในขอบเขตนี้เป็นจริง ข้อมูลเดียวที่ "หาย" เมื่อเทียบ `e3e2a92` คือ token `(`/`)` เปล่า ๆ จากการปอกวงเล็บ subshell ของ `191ce0f` (ตั้งใจ)
- **โครงสร้าง:** รอบ legacy ใน `_analyze_pass(marked=False)` ตรงกับลูปของ `191ce0f` (split แบบเดิม, `tokenize(seg)` ไม่มี marker, สาขา `_REDIRECT_RE`); `shell_dir` แยกต่อรอบ; `add()` เขียนเข้า facts ร่วม; การตัด segment ซ้ำเทียบด้วยความเท่ากัน กฎที่ตรวจต่อ segment จึงเห็นรายการเดิม; `_strip_heredocs` ทำก่อนทั้งสองรอบ; `facts.path_tokens |= write_targets` ซ้ำซ้อน (ไม่เปลี่ยนผล)
- **เทียบ `f91023b` และ `f4f8476`:** พบ regression จริง (R5-M2) ขัดกับถ้อยคำ "เพิ่มได้อย่างเดียว" ถ้าอ่านว่าครอบคลุมทุก base ก่อนหน้า

## Findings

| ID | ระดับ | ตำแหน่ง | ข้อค้นพบ | ข้อเสนอ |
| :--- | :--- | :--- | :--- | :--- |
| R5-M1 | Major (performance, ความเสี่ยงให้ hook หมดเวลา) | `scripts/sdlc_guard/commands.py:584` | `tokens not in facts.segments` สแกน list ทุกครั้ง เวลาเป็น O(n²) ตามจำนวน segment ที่ไม่ซ้ำ: 20,000 segment ใช้ 23 วินาที (`191ce0f` 0.26 วินาที, `f4f8476` 0.36 วินาที), 5,000 segment 1.3 วินาที, 164 KB 23 วินาที PreToolUse hook ตั้ง timeout 30 วินาที (`.claude/settings.json:92`) คำสั่งยาวราว 200 KB จึงเกินเวลา ยังไม่ได้ยืนยันว่า harness ปฏิบัติต่อ hook ที่หมดเวลาเป็น allow (พฤติกรรมที่ทราบคือ non-blocking) | ใช้ `set` ของ `tuple(tokens)` แทนการสแกน list; เพิ่ม test เวลา/ขนาดคำสั่งใหญ่; และกำหนดเพดานความยาวคำสั่งที่ guard วิเคราะห์ (เกินแล้วบล็อก) |
| R5-M2 | Major (regression vs `f91023b`/`f4f8476`, ไม่ใช่ vs `e3e2a92`/`191ce0f`) | `commands.py:126` (`_strip_comments`), `:480`, `_mark_redirects`/`split_segments` | สองชนิดที่ `f91023b` บล็อกแต่ HEAD ปล่อย (334 จาก 240,000 กรณี): (a) `_strip_comments` ตัด `#` ที่อยู่ใน `${...}` หรือ backtick ซึ่ง shell ไม่ถือเป็น comment ทำให้ redirect แบบติดคำก่อนหน้าหายจากรอบ marker (รอบ legacy ไม่เห็นรูปติดคำ) (b) ตัวสแกน quote ไม่เข้าใจ quote ซ้อนใน `$( )` จึงมองข้าม operator แบบติดคำ (`>\|`, `>&F`, `<>`) ที่ตามมา รูปแบบเว้นวรรคยังถูกบล็อกโดยรอบ legacy จึงไม่เป็น regression ของ `191ce0f` และถ้อยคำใน §14 ที่ว่า "เพิ่มได้อย่างเดียว" จริงเฉพาะเทียบรอบ legacy | รัน marker pass สองครั้ง (มีและไม่มี `_strip_comments`) แล้วรวมผล และเมื่อสแกนจบด้วย quote ไม่ปิด ให้ถือว่า marker อ่านไม่ได้ (fail closed) หรือแก้ถ้อยคำ §14 ว่า "เทียบ `e3e2a92`/`191ce0f`" และเพิ่มรายการข้อจำกัด |
| R5-M3 | Major (test oracle) | `tests/test_guard_hardening.py:354-428` (`TestUnionOfReadings`) | mutation ของสำเนา: ถอดสาขา ANSI-C ใน `_mark_redirects`, ถอดสาขา ANSI-C ใน `split_segments`, ถอดการต่อบรรทัด และให้รอบ legacy ใช้ `redirect_aware=True` แล้ว test ทั้งชุดยังผ่าน (ส่วนที่เหลือ 16 จุดถูกจับได้) สาเหตุ: `SHAPES` ใช้รูปแบบเว้นวรรคซึ่งรอบ legacy จับได้อยู่แล้ว ไม่มีรูปติดคำหลัง ANSI-C หรือหลังบรรทัดต่อ จึงไม่ปักการแก้ S4-01/S4-02 test superset ใช้เพียง 17 คำสั่ง | เพิ่มรูปติดคำหลัง ANSI-C ที่มี `\'` และ operator ที่ติดตามด้วย `\<newline>`; เก็บ differential corpus ต่อ base เป็นไฟล์ใน repo และเทียบ facts ของรอบ legacy กับ `191ce0f` แบบ snapshot |
| R5-M4 | Major (มีอยู่ก่อน ทุก base ไม่ใช่ regression ของ delta) | `commands.py:302-329` (`detect_family`) | wrapper ที่ไม่ใช่คำแรกของคำสั่ง (`bash -c`, `sh -c`, `eval` ที่อยู่หลัง `;`, `&&`, `\|`) ไม่ถูกแกะ ข้อความภายในเป็น token เดียวที่ quote ไว้ จึงไม่มี reading ใดเห็นการเขียน ทั้งสอง role (ยืนยันกับ 5 revision) ทำให้การไล่ปิดรูป redirect ทีละแบบในรอบนี้ถูกข้ามได้ด้วย prefix ธรรมดา ถ้อยคำใน §13/§14 และ threat model พูดถึงเฉพาะ `sudo sh -c`/`env X=1 bash -c` และ `bash -c '...' > FILE` ไม่ครอบคลุมกรณีนี้ รายละเอียดอยู่ใน `.sdlc/security/plan-013/round5-reproductions.md` | ให้ Human ตัดสินที่ Gate 3: แกะ `bash/sh/zsh/dash -c`, `eval`, `powershell -Command`, `cmd /c` ที่ตำแหน่งใดก็ได้ใน segment (วิเคราะห์ซ้ำเป็น segment ใหม่) หรือบันทึกเป็นความเสี่ยงที่ยอมรับ และแก้ถ้อยคำ threat model ให้ตรง |
| R5-m1 | Minor (false positive ใหม่) | `commands.py:567-574` | กฎ marker ที่ติดกับคำอื่นบล็อกคำสั่งปกติที่มี glob หรือ escape ก่อน operator เช่น glob ตามด้วย redirect แบบติดกัน และช่องว่างที่ escape ก่อน operator (ทั้งสอง role) ไม่พบ false positive อื่นในคำสั่งปกติราว 190 แบบ (`$#`, `${#x}`, `a#b`, here-doc ที่มี `#`, `<&N`, `>&N`, `<>`, `2>&1`, comment ที่มี apostrophe, process substitution) | ยอมรับได้ถ้าจดไว้; หรือถือเป็นเป้าหมายว่างเฉพาะเมื่อไม่มีตัว glob |
| R5-m2 | Minor | `docs/plans/plan-013-guard-hardening.md` §14 | ถ้อยคำ "ตัวใหม่จึงเพิ่มสิ่งที่พบได้อย่างเดียว ลดไม่ได้" และตัวเลข "115,000 + 80,000 กรณี" ไม่มีสคริปต์ใน repo ให้ทำซ้ำ; ขอบเขตจริงคือเทียบกับรอบ legacy/`191ce0f`/`e3e2a92` เท่านั้น | ระบุขอบเขตและเก็บ corpus เป็น test |
| R5-m3 | Minor | `docs/guides/guard-threat-model.md:23` | ไม่กล่าวถึง quote ซ้อนใน `$( )`, `#` ใน `${...}`/backtick และ wrapper ที่ไม่ใช่คำแรก (R5-M2, R5-M4) | เพิ่มเป็นข้อจำกัดที่ทราบ |
| R5-m4 | Minor | `commands.py:582` | `facts.path_tokens \|= write_targets` และสาขา `redirect_aware` ของรอบ legacy ไม่มี test (mutation รอดโดยไม่เปลี่ยนพฤติกรรม) | ลบส่วนที่ซ้ำซ้อน หรือ test |
| R5-m5 | Minor | `commands.py:99-131` | `_strip_comments` ใช้กับ family posix เท่านั้น; PowerShell `#` และ cmd `rem` ที่มี apostrophe ไม่ได้รับการจัดการ (corpus ของผมไม่พบ regression เพราะรอบ legacy ครอบ) | จดเป็นข้อจำกัด |

ตรวจแล้วไม่พบปัญหา: `echo a#b`, `${#x}`, `$#`, `[ -n "$#" ]`, here-doc ที่มี `#` และ `'`, `<&N`/`<&-`/`>&N`, `<>`, `echo x > ""`, `2>&1>F`, wrapper ของ `export --out` (ปิดจริง), `cmd /c ... ^>` (รอบ legacy จับได้), sentinel/`�`, here-doc ติดคำสั่ง, path ของ Write/Edit, `shell_dir` ต่อ pass, `unresolved_writes`, assignments

## Council Pressure-Test (รอบ 5)
- **Contrarian:** "การรวมผลสองรอบแก้ปัญหา regression ได้จริงเทียบ legacy แต่รอบ marker ยังเป็นตัวเดียวที่เห็นรูปติดคำ และมันผิดได้ด้วยเหตุเดิม (quote ซ้อน, `#` ใน `${}`) ต้นเหตุที่แท้จริงคือ guard อ่านข้อความ ไม่ใช่โครงสร้างของ shell และ wrapper ที่ไม่ใช่คำแรกยังไม่ถูกแกะ (R5-M4)"
- **Executor:** แก้ R5-M1 (บรรทัดเดียว) กับ R5-M3 (เพิ่ม test) ก่อน แล้วให้ Human ตัดสิน R5-M2/R5-M4 ที่ Gate 3
- **Blind-spot check:** ทุกรอบทดสอบเทียบ parser ของ guard เอง ไม่ใช่ shell จริง; ไม่ได้ตรวจพฤติกรรม timeout ของ harness
- **Next step:** แก้ R5-M1 และ R5-M3 แล้วตรวจซ้ำเฉพาะ delta; R5-M2/R5-M4 ให้ Human รับความเสี่ยงหรือสั่งแก้

---

# Round 6 · รีวิว delta `9d957ab..c1c8b57` (base เทียบ regression: `e3e2a92`, `191ce0f`, `9d957ab`; อ้างอิง `f4f8476`)

- **ผู้ตรวจ:** `code-reviewer-agent` (ไม่ใช่ผู้เขียนโค้ด) · 2026-12-05
- **verdict รอบ 6:** `changes_requested` (Blocker 1 / Major 3 / Minor 5) ตาราง Gate 3 ด้านบนยัง Pending ทุกช่อง ไม่ได้กรอกหรือ waive อะไร
- **วิธีตรวจ:** อ่าน raw diff และ plan §15 ก่อน digest ใช้ generator ของผมเอง (ไม่ใช่ `scripts/guard_diff_fuzz.py`) seed 101, 202, 303 ต่อ seed: POSIX 20,000 คำสั่ง x 2 role + Windows 6,666 คำสั่ง x 2 role x 3 รูปแบบ tool/host = 79,996 decision ต่อ revision ต่อ seed (รวม 239,988 ต่อ revision, 5 revision) · คำสั่งปกติที่ผมเขียนเอง 70 คำสั่ง x 2 role · `_mark_redirects` เทียบ `9d957ab` กับ HEAD 940,824 การเรียก (300,000 สตริงสุ่มสั้น x 3 family + 40,824 รูปทรงตัวเลขยาว/prefix ยาว) · วัดเวลา 44 รูปทรงที่ 64 KB/128 KB/256 KB และที่ 262,144 ตัวอักษรพอดี · mutation 10 จุดในสำเนา · รัน `python3 -m unittest discover -s tests` ได้ **320 tests OK (skipped=4)** และ contract eval 10/10 (87 วินาที) ตรงกับที่อ้าง ทุก corpus สร้างโดยผู้ตรวจเอง (ผู้สร้างเดียว ไม่ใช่ shell จริง) รายละเอียดทำซ้ำอยู่ที่ `.sdlc/security/plan-013/round6-reproductions.md` (gitignored)

## ผล regression
- **เทียบ `e3e2a92`, `191ce0f`, `9d957ab`: 0 กรณีที่ base บล็อกแล้ว HEAD ปล่อย** ใน 3 seed (0/239,988 ต่อ base) ตามโครงสร้างก็เป็นเช่นนั้น: รอบ legacy กับรอบ marker บนข้อความตัดคอมเมนต์ยังอยู่ครบ รอบที่สามเพิ่มได้อย่างเดียว dedupe ด้วย set ให้ผลเหมือน list scan (เก็บอันดับแรกที่เจอ, `segments` ถูกเติมที่จุดเดียว `commands.py:609`)
- **HEAD บล็อกเพิ่มจาก `9d957ab`:** 624 / 644 / 659 กรณีต่อ seed (1,927 รวม) ผมตรวจตัวอย่าง 600 กรณี (200 แรกต่อ seed): ทุกกรณีมีเส้นทางที่ protected หรือ secret ตามหลัง `#` ที่ไม่ใช่คอมเมนต์ (`${...}`, `$((...))`, backtick) หรือมีส่วนที่ shell จริงถือเป็นคอมเมนต์ปนอยู่ ยังไม่ได้จำแนกทั้ง 1,927 (ผมจำแนกด้วยตาเฉพาะตัวอย่าง) S5-01 แบบ readable target ปิดจริง
- **เทียบ `f4f8476`:** 3,004 / 3,096 / 3,043 กรณีต่อ seed ที่ f4 บล็อกแต่ HEAD ปล่อย ซึ่ง `9d957ab` ก็ปล่อยเหมือนกัน (ไม่ใช่ผลของ delta นี้ ผมไม่ได้จำแนกว่าเป็น false positive ของ f4 ทั้งหมด)
- **คำสั่งปกติ (ของผม 70 คำสั่ง x 2 role):** ผลตัดสิน HEAD = `9d957ab` ทุกข้อ มี 2 รายการ (`ls docs/*>/dev/null` ต่อ role) ที่ f4/9d/HEAD บล็อกแต่ e3/191 ปล่อย ซึ่งเป็น R5-m1 เดิม ไม่ใช่ของ delta

## Findings

| ID | ระดับ | ตำแหน่ง | ข้อค้นพบ | ข้อเสนอ |
| :--- | :--- | :--- | :--- | :--- |
| B6-1 | Blocker (เงื่อนไข: ขึ้นกับว่า host ปฏิบัติต่อ hook หมดเวลาอย่างไร ซึ่งผมยืนยันไม่ได้; พฤติกรรมที่ทราบคือ non-blocking) | `scripts/sdlc_guard/guard.py:171` (`os.path.realpath` ใน `check_path`), `commands.py:178-181` | เวลาตัดสินยังเป็นกำลังสองในรูปทรงที่ไม่อยู่ในชุดวัดของผู้เขียน: คำสั่งที่เชื่อม directory change จำนวนมากด้วย `;` แต่ละ `cd` เพิ่ม path token ที่ยาวขึ้น แล้ว `check_path` เรียก `realpath` ทุกตัว ใช้ `lstat` ราว 4.5 ล้านครั้งที่ 3,000 ซ้ำ ผล `guard.decide` (รันเดียว): 16 KB 4.1 วินาที, 32 KB 18.9 วินาที, **40 KB 32.7 วินาที (เกิน timeout 30 วินาทีของ PreToolUse ที่ `.claude/settings.json:92`)**, 48 KB 46.8 วินาที ที่เพดาน 262,144 ตัวอักษรประมาณหลายสิบนาที (ประมาณจากกำลังสอง ไม่ได้รันจนจบ) เทียบ `e3e2a92` 0.1 วินาทีที่ 100 KB, `191ce0f` 2.6 วินาทีที่ 32 KB และ 25.8 วินาทีที่ 100 KB, `9d957ab` 19.1 วินาทีที่ 32 KB: PLAN-013 เป็นผู้ทำให้เกิด (การติดตาม `cd`) delta นี้ไม่ได้แก้และไม่ได้ทำให้แย่ลง แต่เกณฑ์ข้อ 3 และ CA-3 ตั้งไว้ว่าเวลาต้องถูกจำกัด และ test/เพดานตรวจเฉพาะ `commands.analyze` (ซึ่งรูปทรงนี้ใช้ 0.16 วินาที) ไม่ใช่ `guard.decide` | ย้ายการจำกัดไปที่ `guard.decide` (ก่อน `check_path`) เช่น จำกัดจำนวน/ความยาวรวมของ path token หรือ cache `realpath` ต่อ parent, เพิ่ม test เวลาระดับ `decide` ด้วยรูปทรงนี้ และวัดเวลาเป็นอัตราส่วน 1x/2x/4x จริง |
| M6-1 | Major (S5-01 ปิดไม่ครบ ในขอบเขตที่ล็อกไว้ แต่ไม่ใช่ regression: e3e2a92, 191ce0f, 9d957ab ปล่อยเหมือนกัน) | `commands.py:500`, `:584`, `:593` (`report_unreadable=index == 0`) | รอบข้อความต้นฉบับไม่รายงาน redirect ที่อ่านไม่ได้ ดังนั้นหลัง `#` ที่ไม่ใช่คอมเมนต์ (ซึ่งทำให้รอบตัดคอมเมนต์ไม่เห็นส่วนท้าย) กฎ fail-closed ของ redirect ที่ติดกับ glob หรือ escape และ redirect ที่ไม่มีปลายทางถูกข้ามอีกครั้ง ตัวอย่างที่ยืนยัน (role `dev-coding-agent`, เป้าหมาย protected): รูปทรงที่ถูกบล็อกเมื่อไม่มี `#` กลับถูกปล่อยเมื่อมี `${y:- #};` นำหน้า (รายละเอียดใน `.sdlc/security/plan-013/round6-reproductions.md`) test S5-01 ครอบเฉพาะปลายทางที่อ่านได้ จึงไม่จับ | รายงาน unreadable จากรอบต้นฉบับเฉพาะ segment ที่ไม่มีใน text ที่ตัดคอมเมนต์ (หรือเฉพาะส่วนหลังตำแหน่ง `#` ที่ไม่ใช่คอมเมนต์) แทนการปิดทั้งรอบ และเพิ่ม test ที่ใช้ปลายทาง unreadable หลัง `#` |
| M6-2 | Major | `commands.py:311-338` (`detect_family`), `:486` | เพดาน 262,144 ตัวอักษรตรวจใน `analyze` หลัง `detect_family` tokenize ข้อความทั้งก้อนสูงสุด 3 รอบ คำสั่ง token เดียวยาว 1,000,000 ตัวอักษรถูกปฏิเสธหลัง 10.2 วินาที และ 4,000,000 ตัวอักษรไม่ตอบใน 120 วินาที (จึง fail closed ไม่ได้ทันเวลา) ภายในเพดานเอง token เดียวยาว 262,144 ใช้ 2.4 วินาที (0.25/0.85/2.4 วินาทีที่ 64/128/256 KB โตเกินเส้นตรง) ผ่านเกณฑ์ 5 วินาทีบนเครื่องนี้แต่ไม่มีที่ว่างบนเครื่องช้ากว่า 2 เท่า | ตรวจ `len(command)` ใน `guard.decide` ก่อน `detect_family` (ทุก family และทั้งข้อความนอกและใน wrapper) |
| M6-3 | Major (ข้ออ้างเกินหลักฐาน, CA-6) | `docs/plans/plan-013-guard-hardening.md:206`, `docs/plans/plan-013-postmortem.md:114`, `docs/guides/guard-threat-model.md:24` | "ทุกรูปทรงในชุดวัด ... เวลาโตเป็นเส้นตรงที่ 1x, 2x, 4x" และ "CA-3 ทำแล้ว" ไม่ตรงกับที่วัดซ้ำ: `<<` ซ้ำ, `(` ซ้ำ, token เดียว, ตัวเลขยาว เป็น 0.25-0.29/0.74-0.85/2.3-2.4 วินาทีที่ 64/128/256 KB (ราว 3 เท่าต่อการเพิ่มขนาด 2 เท่า) และรูปทรง B6-1 ไม่อยู่ในชุดวัด threat model บอกว่าเพดานมีไว้เพราะ host อาจตัด hook แต่ไม่บอกว่าเพดานไม่ได้การันตีเวลา | แก้ถ้อยคำให้ตรง (ระบุรูปทรงที่วัดและที่ไม่ได้วัด) และเปลี่ยนสถานะ CA-3 เป็น "บางส่วน" จนกว่า B6-1 และ M6-2 จะปิด |
| m6-1 | Minor (false positive ใหม่เทียบ `9d957ab`, แคบ) | `commands.py:495-500` | คอมเมนต์จริงที่มี apostrophe ตามด้วยสตริงใน single quote ที่มี `>path` ติดกัน (เช่น ข้อความที่ส่งให้ `rg`/`grep`) ถูกบล็อก เพราะรอบข้อความต้นฉบับสลับ parity ของ quote (e3/191/9d ปล่อย) ไม่อยู่ในรายการคำสั่งปกติของผู้เขียนหรือของผม (70 คำสั่ง) รูปแบบเว้นวรรคถูกบล็อกมาตั้งแต่ `191ce0f` อยู่แล้ว | ยอมรับและจดไว้ หรือรวมกับการแก้ M6-1 |
| m6-2 | Minor (คุณภาพ test) | `tests/test_guard_properties.py:38-44`, `:147-160`, `:23-25` | (1) `legacy_facts` เรียก `_analyze_pass(marked=False)` ของ HEAD เอง ไม่ใช่โค้ด `191ce0f` การแก้สาขา legacy จึงไม่ถูกจับ มีแต่สคริปต์ fuzz (ยังไม่ต่อ CI) ที่เทียบข้าม revision (2) test เวลาใช้เกณฑ์ 3 วินาทีสัมบูรณ์บน `commands.analyze` ไม่วัดอัตราส่วนและไม่ผ่าน `guard.decide` (3) `exec_module` ของสคริปต์ตั้ง `sys.dont_write_bytecode = True` ทั้งโปรเซส test (4) mutation ของผม 10 จุด: 8 จุดถูกจับ (ถอดรอบต้นฉบับ, ถอดรอบตัดคอมเมนต์, ถอดรอบ legacy, ถอด unreadable-suppression, ถอดเพดาน, เพดาน 2,000,000, dedupe ด้วย list, ต่อสตริงทั้งก้อน) ส่วน window 24 → 2 และการถอนเงื่อนไข `digits.start()==0` รอดโดยไม่มี test ล้ม (พฤติกรรมเทียบเท่า ผลตัดสิน protected write ไม่เปลี่ยน) | เพิ่ม test ที่ยึดอัตราส่วนเวลาและ `decide`; ใช้ snapshot facts จาก `191ce0f` |
| m6-3 | Minor | `commands.py:178-181`, `:486` | คำสั่ง Bash ที่ยาวเกิน 262,144 ตัวอักษร (เช่น heredoc เขียนไฟล์ 325 KB) ถูกบล็อกทุก role รวม `main` ด้วยข้อความ "split it into smaller commands" ที่เห็นได้ชัด เพดานบังคับกับ posix, PowerShell, `cmd /c`, `powershell -Command`, `bash -c` (นับที่ข้อความภายในหลังแกะ) ตรวจแล้ว Write/Edit ไม่ถูกกระทบ เนื้อ heredoc ถูกนับทั้งที่ guard ตัดทิ้ง | ยอมรับได้ ถ้าจะผ่อนให้นับหลัง `_strip_heredocs` |
| m6-4 | Minor | `scripts/guard_diff_fuzz.py:156-165` | การเทียบ regression ใช้ `base[k] is False and head.get(k) is True` ผลที่ base crash (`EXC ...`) จึงถูกเงียบ และ false positive ตรวจเฉพาะรายการ EVERYDAY 39 รายการ (นับในสคริปต์ ไม่รวมคำสั่งสุ่ม) ตรวจแล้วโครงสร้างตาม isolation ผ่านและ `test_import_isolation` ผ่าน การโหลด guard ของต้นไม้อื่นด้วย path ใน child `-I` ถูกต้อง (policy ของต้นไม้ base ถูกใช้กับ base, ของ HEAD กับ HEAD) | รายงานจำนวน crash ของ base และจำนวน decision ที่ถูกข้าม |
| m6-5 | Minor (ตรวจแล้ว ไม่กระทบความปลอดภัย) | `commands.py:241-247` | `_mark_redirects` ดูเฉพาะ 24 element ท้ายต่างจากเดิมเฉพาะเมื่อมีตัวเลขติดกัน 24 ตัวขึ้นไปหน้า operator (8,940 จาก 940,824 การเรียก ทุกกรณีมีตัวเลขยาว 24+; 0 กรณีที่ไม่มี) ผลคือเว้นวรรคเพิ่มหนึ่งตัว ปลายทางเขียนไฟล์เดิม descriptor `2>`, `10>`, `100>>`, `&>`, `*>`, escape, element หลายตัวอักษร, prefix ยาว: ผลเหมือนเดิม | ไม่ต้องแก้ แต่ test `test_descriptor_after_a_long_prefix` ไม่ยึดหน้าต่าง 24 |

ตรวจแล้วไม่พบปัญหา: `$#`, `${#x}`, `$((2#11))`, `${x#a}`, `a#b`, `#` ใน quote/heredoc/`$()`/backtick สำหรับคำสั่งปกติ, `unreadable_redirects` จากข้อความคอมเมนต์ล้วน (ไม่รายงาน), `facts.segments` ลำดับและเนื้อหาเท่าเดิม (ทุกจุดเติมผ่าน key เดียว), PowerShell/cmd ไม่ได้รับผลของรอบข้อความต้นฉบับ (ใช้เฉพาะ posix), สคริปต์ fuzz ตาม entry-script structure

## Council Pressure-Test (รอบ 6)
- **Contrarian:** "ทุกรอบที่ผ่านมาแก้ตาม finding ที่ผู้ตรวจพบ แล้ววัดผลด้วยชุดที่ตัวเองเลือก รอบนี้ชุดวัดเวลาไม่มีรูปทรงที่เวลาไปอยู่นอก `analyze` จึงยังมีรูปทรงที่ 40 KB เกิน timeout ของ hook และเพดานที่ใส่ไว้ไม่ได้ปกป้องมัน เกณฑ์ monotonicity ผ่านจริงตามโครงสร้าง แต่เกณฑ์เวลาผ่านเพราะนิยามรูปทรงแคบ"
- **Executor:** แก้ B6-1/M6-2 ที่ชั้น `guard.decide` (ตรวจความยาวก่อน tokenize และจำกัดงาน `realpath`) แล้วเพิ่ม test ระดับ `decide`; แก้ M6-1 ด้วยการรายงาน unreadable จากรอบต้นฉบับเฉพาะส่วนที่รอบตัดคอมเมนต์ไม่เห็น
- **Outsider:** ผู้ใช้เห็นเหตุผล "cannot be analysed in time; split it" ซึ่งเข้าใจได้ แต่ไม่เห็นว่าคำสั่งที่สั้นกว่าเพดานก็อาจหมดเวลาได้
- **Blind-spot check:** ทุก corpus สร้างโดยผู้ตรวจและเทียบกับ guard รุ่นเก่า ไม่ใช่ shell จริง วัดเวลารอบเดียวต่อจุดบนเครื่องเดียว ยืนยันพฤติกรรม hook timeout ของ host ไม่ได้ ไม่ได้ตรวจคำสั่งที่ใช้ระหว่างตัวแปร `SDLC_*` หรือ role อื่นนอกจาก `main` และ `dev-coding-agent`
- **Next step:** ย้ายการจำกัดเวลาไป `guard.decide` ก่อน tokenize/`check_path` แล้วตรวจซ้ำเฉพาะ delta นั้น ตามกฎหยุด CA-5 รอบนี้ไม่พบ regression ใหม่ จึงไม่ต้องเสนอทาง ข

### ผลรอบที่ 6 (`c1c8b57`): `blocked_security` (security) และ `changes_requested` (โค้ด)
- **Security (`security-audit-agent`):** High 3 (S6-03 DoS จาก `cd` ต่อกัน เกิดตั้งแต่ W1, S6-01 และ S6-01b ปิด S5-01 ไม่หมด, S6-02 wrapper `bash -c` นำหน้าทำให้ token ที่ตามมาไม่ถูกวิเคราะห์ มีก่อนทุก base) · Medium 2 (S6-04 เพดานตรวจช้า, S6-05 `git diff --output`) · Low 1 (S6-06) · Part B (CA-7): W2 ถึง W7 และ A1 ผ่านทั้งหมด ยกเว้น S6-06 และ `.cmd` ที่ตรวจไม่ได้
- **โค้ด:** Blocker 1 (B6-1 ตรงกับ S6-03), Major 3 (M6-1, M6-2, M6-3), Minor 5 ไม่มี base-deny→HEAD-allow
- **สถานะ:** Human ยอมรับความเสี่ยงที่เปิดอยู่ ดู plan §16
