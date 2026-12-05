# Change Digest — PLAN-015 State-Driven ADLC Kernel (Waves 1–3)

- **Work Item / Branch:** `PLAN-015` (`docs/PLAN-015-state-driven-adlc-kernel`, Related to `#26`)
- **Date (`Asia/Bangkok`):** `2026-12-05 19:35:00 +07`
- **Target Audience:** Human Maintainer / Reviewer

---

## 1. สรุปสั้นๆ แบบเด็ก 10 ขวบเข้าใจได้ (What & Why)
- **ปัญหาก่อนหน้าคืออะไร:** ก่อนหน้านี้กฎของทีมเขียนไว้ในเอกสารหลายไฟล์ต่อกันเป็นทอดๆ แต่ตัวตรวจจับจริง (hooks) มองไม่เห็นการแก้/อ่านไฟล์แบบใหม่ใน Antigravity, ไม่ได้ล็อกขอบเขตการเขียนของบอทสายรีวิว/สแกนความปลอดภัย, และเวลาเราสั่ง `/compact` หรือสลับโมเดลกลางคัน AI มักลืมสถานะแผนที่อนุมัติไว้
- **รอบนี้เพิ่ม/แก้ความสามารถอะไรเข้าไป:** เปลี่ยนระบบให้เก็บ "บัตรสถานะงาน" (`.sdlc/active-route.json`) แยกตามห้องทำงาน (worktree) แล้วให้ hook คอยฉีดสรุปสั้นๆ กลับเข้าไปอัตโนมัติเฉพาะตอนเปิดงาน, หลัง `/compact`, หรือตอนเปลี่ยนโมเดล โดยไม่รบกวนแชตทั่วไป พร้อมปิดจุดบอดของ Antigravity, ล็อกสิทธิ์เขียนของแต่ละ role, ย่อ `AGENTS.md` ให้สั้นกระชับ (≤ 250 บรรทัด) และเพิ่มตัวตรวจใน CI ให้บังคับต้องมี Change Digest ก่อนรวมโค้ดสำคัญทุกครั้ง

## 2. รายการไฟล์ที่แก้/สร้าง และเหตุผล (Files Changed)
| ไฟล์ | ทำอะไรกับไฟล์นี้ | เปลี่ยนเพื่อใช้กับงานอะไร |
| :--- | :--- | :--- |
| `scripts/sdlc_guard/agy_adapter.py`, `trace_hooks.py`, `doctor.py`, `.agent/hooks.json`, `.claude/settings.json` | เพิ่มตัวจับ `write_file`/`edit_file`/`read_file`, fail-closed payload, ส่ง `injectSteps`/`SessionStart` เท่ากัน 3 hosts และเตือน checkout เก่า | ปิดจุดบอดของ Antigravity และทำให้ Claude/Codex/Agy ได้ข้อมูลเริ่มงานเหมือนกัน |
| `scripts/sdlc_guard/guard.py`, `policy.json`, `commands.py`, `paths.py` | เพิ่ม `write_allow_globs` 6 roles, บล็อกแก้โค้ดเมื่อ `active-route` ยังไม่อนุมัติ (`plan_stage_allow_globs`), แก้ symlink ancestor check และ glob `*` | กันบอทสายรีวิวแก้โค้ด, กันบอทแก้โค้ดข้ามหน้าม้า และกันการแอบแก้ `.sdlc/active-route.json` |
| `docs/contracts/active-route.schema.json`, `scripts/sdlc_guard/route_state.py`, `scripts/sdlc_route.py`, `scripts/sdlc_hook.py`, `scripts/sdlc_guard/trace.py`, `trace_binding.py`, `scripts/worktree.py`, `docs/contracts/trace-event.schema.json` | สร้างบัตรสถานะ `.sdlc/active-route.json`, เพิ่มคำสั่ง `context-sync` และรองรับ `PLAN-001..999` ใน worktree/trace | รักษาความต่อเนื่องข้าม `/compact` และ Model Switch และให้ `Framework Change` (`PLAN-xxx`) ใช้ trace export/worktree ได้ |
| `AGENTS.md`, `CLAUDE.md`, `docs/workflow/*`, `docs/knowledge/README.md`, `scripts/validate-context-budget.py`, `scripts/validate-pr-governance.py`, `.github/workflows/validate.yml` | ย่อ `AGENTS.md` เป็น 1-Hop Kernel, ลด budget `500 -> 250`, เพิ่ม `validate-pr-governance.py` ใน CI | ลดเวลาและ token ที่ LLM เสียไปกับการไล่อ่านเอกสารหลายชั้น และบังคับ Change Digest เชิงโครงสร้างใน CI |
| `tests/test_context_sync.py`, `tests/test_pr_governance.py`, `tests/test_agy_hooks.py`, `tests/test_guard_payloads.py`, `tests/test_worktree.py`, `tests/test_paths_crossplatform.py` | เพิ่มและอัปเดต unit tests ครอบคลุมทุก wave และการอุดช่องโหว่จากรีวิวอิสระ | ยืนยันพฤติกรรมอัตโนมัติโดยไม่ลดความเข้มของ test oracles เดิม (ยกเว้น `test_agy_hooks` ที่ Gate 2 อนุมัติ) |

## 3. แนวคิดและขั้นตอนการทำงานเบื้องหลัง (How It Works)
1. มนุษย์เริ่มหรืออนุมัติงานผ่าน `scripts/sdlc_route.py` ใน terminal จริงเพื่อบันทึก stage, role และขอบเขตลง `.sdlc/active-route.json` (บอทไม่สามารถรันคำสั่งแก้ route หรือแก้ไฟล์นี้ตรงๆ ได้)
2. ทุกครั้งที่เปิดแชต (`SessionStart`), พิมพ์คำสั่ง (`UserPromptSubmit` / `PreInvocation`), หรือหลัง `/compact` และสลับโมเดล `sdlc_hook.py context-sync` จะเช็ก hash สถานะ — ถ้าเหมือนเดิมจะเงียบ (ไม่เปลือง token) แต่ถ้าเปลี่ยนจะฉีด `[sdlc-state]` 3 บรรทัดให้โมเดลรับรู้ขอบเขตล่าสุดทันที
3. ทุกครั้งที่บอทเรียก tool แก้/อ่านไฟล์หรือรันคำสั่ง `PreToolUse` จะตรวจทั้ง secret, symlink parent, บทบาท (`write_allow_globs`), และ stage ของ `active-route.json` ส่วน CI บน GitHub จะตรวจซ้ำผ่าน `validate-pr-governance.py` ว่า PR ที่แตะไฟล์ framework มี Change Digest ที่ผ่านเกณฑ์แนบมาด้วย

## 4. ลองใช้งาน / ทดสอบเองได้อย่างไร (Try It Yourself)
```bash
cd ".worktrees/PLAN-015"
python3 scripts/sync-adapters.py --check
python3 scripts/validate-context-budget.py
python3 scripts/validate-contracts.py --check-defaults
python3 scripts/doctor.py --strict
python3 scripts/validate_work_item.py --digest-file docs/handoff/2026-12-05-plan-015-state-driven-adlc-kernel-digest.md
SDLC_TRACE_LEVEL=off python3 -m unittest discover -s tests -v
SDLC_TRACE_LEVEL=off python3 evals/run_evals.py --mode contract
```

## 5. หลักฐานอ้างอิงที่ตรวจผ่านแล้ว (Verified Evidence)
- **Specs, Review & Postmortem:** `docs/plans/plan-015-state-driven-adlc-kernel.md`, `docs/plans/plan-015-review.md` (`REV-015`, verdict: `approved_after_remediation`), และ [2026-12-05-plan-015-postmortem.md](2026-12-05-plan-015-postmortem.md) (`RCA → Solution → Postmortem`)
- **Checks Executed (macOS Python 3.14.10, `SDLC_TRACE_LEVEL=off`):**
  - `python3 -m unittest discover -s tests -v`: **`Ran 279 tests in 51.785s — OK (skipped=3)`** (untested on Windows: 3 Windows launcher/path cases skipped)
  - `python3 evals/run_evals.py --mode contract`: **`PASSED (10/10 cases)`**
  - `python3 scripts/sync-adapters.py --check`: **`PASSED (100% synced with .agents/)`**
  - `python3 scripts/validate-context-budget.py`: **`PASSED`** (`AGENTS.md` 92 lines ≤ 250)
  - `python3 scripts/validate-contracts.py --check-defaults`: **`PASSED`**
  - `python3 scripts/doctor.py --strict`: **`PASSED`**
  - `python3 scripts/validate_work_item.py --digest-file ...` & `validate-pr-governance.py`: **`PASSED`**
  - `git diff --check`: **`PASSED`** (exit code 0)
