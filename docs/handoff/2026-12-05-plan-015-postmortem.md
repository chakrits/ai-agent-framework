---
doc_type: rca_and_postmortem
plan_id: PLAN-015
review_ref: REV-015
tracking_issue: "#26"
created: "2026-12-05 19:35:00 +07 (Asia/Bangkok)"
author: main agent session (verified against independent reviews)
---

# RCA, Solution & Postmortem — PLAN-015 Independent Review (`REV-015`)

> เอกสารนี้จัดทำตามหลัก **RCA (Root Cause Analysis) → Solution → Postmortem**: ทุกข้อค้นพบระดับ Blocker และ Major จากการตรวจอิสระ (`code-reviewer-agent` + `security-audit-agent`) ต้องสืบหาต้นเหตุที่แท้จริง (Why it happened), ออกแบบวิธีแก้เชิงระบบ (Solution), และสรุปบทเรียนป้องกันซ้ำ (Postmortem)

---

## 1. Timeline

1. **19:16–19:22 +07 (`2026-12-05`):** Implement Waves 1–3 ใน `.worktrees/PLAN-015` (ฐาน `4dd44f5`); ชุดตรวจเบื้องต้นผ่าน `275 tests OK (skipped=3)` และ evals `10/10`.
2. **19:23–19:29 +07:** ส่งตรวจอิสระแบบขนานผ่าน `code-reviewer-agent` และ `security-audit-agent` → ทั้งสองฝ่ายคืน verdict `changes_requested` (3 security Blockers + 1 code-review Blocker + 8 Majors รวมกัน + Minors).
3. **19:29–19:33 +07:** วิเคราะห์ RCA ทีละประเด็น, ลงมือแก้โค้ด/schema/CI, เพิ่ม regression tests และบันทึกผลใน [plan-015-review.md](../plans/plan-015-review.md).
4. **19:35 +07:** ออกรายงาน Postmortem ฉบับนี้, บันทึกกฎ `RCA → Solution → Postmortem` ลงใน [AGENTS.md](../../AGENTS.md), และรันชุดตรวจสอบเต็มรูปแบบรอบสุดท้าย.

---

## 2. Root Cause Analysis (RCA) & Solution Matrix

| ID | Symptom Reported | True Root Cause (Why It Happened) | Chosen Solution | Regression Proof |
| :--- | :--- | :--- | :--- | :--- |
| **B-1** | Role `main` แก้ `.sdlc/active-route.json` เองได้ระหว่าง `stage=plan` และทุก role รัน `sdlc_route.py approve` ผ่าน shell ได้ | 1) ใส่ `".sdlc/**"` ใน `plan_stage_allow_globs` เพื่อให้ `security-audit-agent` เขียน `.sdlc/security/**` โดยลืมว่า `active-route.json` อยู่ใต้ `.sdlc/`<br>2) `guard.py` ตรวจ `deny_protected_writes` เฉพาะเมื่อ `role_rules` ไม่ว่าง<br>3) เพิ่ม `sdlc_route.py` โดยไม่เพิ่ม `_route_cli_reasons` ใน `commands.py` และ TTY check แบบเดียวกับ `trace_cli.py` | 1) ถอด `".sdlc/**"` ออกจาก `plan_stage_allow_globs`<br>2) ล็อก `.sdlc/active-route.json` แบบ **unconditional** ใน `guard.py`<br>3) เพิ่ม `_route_cli_reasons` บล็อก `init/approve/stage/clear` ใน `commands.py` + บังคับ `is_tty()` (`exit 3`) ใน `sdlc_route.py` (`show` ใช้ได้) + คง `roles.main.deny_protected_writes` ไว้rebase บน `PLAN-013` เพื่อไม่พัง test oracle เดิม | `test_route_cli_requires_tty_and_is_blocked_in_agent_shell` และ `test_route_cli_lifecycle_stage_gate_symlinks_and_unrouted_modes` (`test_context_sync.py`) |
| **B-2** | สร้างไฟล์ใหม่ใต้ symlinked directory ใน allowed path (เช่น `docs/plans/escape/evil.py`) หลุดการตรวจ `guard.py` | ใช้ `if _depth == 0 and os.path.lexists(abs_path):` ทำให้เมื่อไฟล์ปลายทางยังไม่ถูกสร้าง (`lexists == False`) Python ไม่เรียก `realpath()` ทั้งที่ ancestor directory เป็น symlink ที่ `realpath()` แก้ไขได้ | ลบเงื่อนไข `lexists` ออกและเรียก `os.path.realpath(abs_path)` เสมอบน `_depth == 0` พร้อม normalize `real_root` → `repo_root` เพื่อรองรับ macOS `/private/var` | Symlinked parent directory regression case ใน `test_context_sync.py` |
| **B-3** | `cmd_pretooluse` อนุญาต stdin ว่าง และ `agy_adapter` ปล่อย `toolCall`/`args` ผิดรูปหรือ `CommandLine: list[str]` ให้ `guard.decide()` เห็นเป็น dict ว่างและ `allowed=True` | ใช้ logic การ normalize แบบ lenient ของ event ติดตามผล (`PostToolUse`/`Stop`) กับ gate ความปลอดภัย (`PreToolUse`) โดยไม่ได้บังคับ fail-closed invariant เมื่อข้อมูลสำคัญขาดหาย | ให้ empty stdin fail-closed ใน `cmd_pretooluse`, เพิ่ม `strict_pretooluse=True` ใน `agy_adapter.normalize_payload()`, รองรับ `list[str]` + fallback keys, และบังคับ `guard.decide()` ปฏิเสธเมื่อ write/read/shell tool ไม่มี `file_path` หรือ `command` | `test_pretooluse_fails_closed_on_empty_or_malformed_agy_payload_and_list_cmd` (`test_agy_hooks.py`) |
| **M-1** | Agent ตั้ง `SDLC_ALLOW_PROTECTED_TOOLS=1` ใน shell inline ได้ | เพิ่มตัวแปร override ใหม่ใน `guard.py` โดยไม่ได้ sync รายชื่อเข้า `commands.HUMAN_ONLY_OVERRIDES` และไม่ fallback `human_override_env` สม่ำเสมอใน `role_rules` | เพิ่ม `"SDLC_ALLOW_PROTECTED_TOOLS"` ใน `commands.HUMAN_ONLY_OVERRIDES` และรวม fallback `human_override_env` ใน `guard.py` | `test_route_cli_requires_tty_and_is_blocked_in_agent_shell` (`test_context_sync.py`) |
| **M-2 (Sec)** | `paths.matches` ไม่ match directory target ของ `**/dir/**` (เช่น `.ssh`) และ `*` ข้าม `/` ได้ | ใช้ `fnmatch.fnmatchcase` ตรงๆ ซึ่งตีความ `*` แบบรวม `/` และเช็ก `path_fold == pat[:-3]` บน `**/.ssh/**` จึงเทียบ `".ssh" == "**/.ssh"` (False) | เขียน `_glob_to_regex()` แบบ segment-aware (`*` → `[^/]*`, `**` spans `/`) และเพิ่มตรวจ root/nested directory สำหรับ `**/dir/**` | `test_directory_glob` (`test_paths_crossplatform.py`) |
| **M-2 (Rev)** | `unrouted_write_mode` ใน `policy.json` เป็น dead config | ประกาศ schema/config ไว้เตรียมสำหรับ Wave 2 แต่ใน `guard.decide()` ตรวจเฉพาะ `active_route is not None` ลืมเขียน branch เมื่อ `active_route is None` | อ่าน `unrouted_write_mode` (`off|warn|enforce`) ใน `guard.decide()`: `"enforce"` ปฏิเสธนอก planning paths, `"warn"` บันทึกใน `Decision.warnings` | `test_route_cli_lifecycle_stage_gate_symlinks_and_unrouted_modes` (`test_context_sync.py`) |
| **M-3 (Rev)** | `trace-event.schema.json` รับเฉพาะ `INT-xxx` ขณะที่โค้ดสร้าง `PLAN-015` | อัปเดต `trace.py`/`trace_binding.py` แต่ลืมตรวจคู่สัญญา JSON Schema ใน `docs/contracts/` | แก้ `trace-event.schema.json` `work_item` เป็น `^(?:INT\|PLAN)-[0-9]{3,}$` | `test_schema_file_matches_validator` (`test_trace.py`) + `validate-contracts.py --check-defaults` |
| **M-3 / #4** | `validate.yml` เสี่ยง shell injection; `validate-pr-governance.py` ขาด deleted files (`D`), `CLAUDE.md`, traversal/symlink guard, และตรวจ `release-please--` ปลอมได้ | 1) เขียน `${{ github.* }}` ใน bash string ตรงๆ<br>2) ลืมคิดกรณี adversarial contributor ตั้งชื่อ branch เลียนแบบ bot หรือใช้ symlink/deleted-file bypass | 1) ย้าย `${{ ... }}` เข้า `env:` (`PR_BASE_REF`, `PR_HEAD_REF`, `PR_ACTOR`)<br>2) เพิ่ม `ACMRTD`, `-c core.quotepath=false`, `--`, `CLAUDE.md`, `_is_safe_repo_file`, และเงื่อนไข bot (`actor == "github-actions[bot]"` + release files only) | `TestPrGovernance` 6 cases (`test_pr_governance.py`) |
| **M-4 / #5** | Temp file ชื่อ predictable PID ใน `route_state.save()`, `validate()` หลวมกว่า JSON Schema, และ `--ref ""` ผ่านได้ | เขียน helper ใหม่แบบเร็วแทนการ reuse pattern ของ `trace_binding._save()`, และไม่ได้เทียบข้อจำกัดทุกบรรทัดของ `active-route.schema.json` กับ `validate()` | ใช้ `NamedTemporaryFile` + `.sdlc` symlink check, บังคับ `type(ver) is int`, extra-key rejection, minLength, nullable checks และปฏิเสธ `--ref` ว่าง | `test_route_cli_lifecycle_stage_gate_symlinks_and_unrouted_modes` (`test_context_sync.py`) |
| **#6** | รวม 3 Waves ไว้ใน worktree เดียว (`.worktrees/PLAN-015`) แทน Stacked PR 1–3 หลัง `PLAN-013` | คำสั่ง `/goal` อนุมัติให้ดำเนินการให้จบครบตามแผนใน worktree นี้ ขณะที่ `PLAN-013` ยังไม่ merge บน remote `main` | คงงานทั้ง 3 Waves ไว้ใน `.worktrees/PLAN-015` พร้อมรีวิวครบถ้วน และระบุขั้นตอนให้ Maintainer แยก land ตาม Wave หลัง `PLAN-013` merge | บันทึกใน `plan-015-review.md` §3 และ `walkthrough.md` |

---

## 3. Postmortem & Preventive Actions

- **What Worked Well:** การบังคับ `Implementer ≠ Verifier` โดยแยกส่งให้ทั้ง `code-reviewer-agent` (logic & spec parity) และ `security-audit-agent` (OWASP / bypass / symlink) ตรวจพร้อมกันก่อนสร้าง PR สามารถจับช่องโหว่ระดับ Blocker ได้ทั้งหมดตั้งแต่ยังไม่ commit หรือ push โค้ดออกภายนอก.
- **Where First-Pass Implementation Failed:**
  1. สร้างป้ายสถานะใหม่ (`.sdlc/active-route.json`) และ CLI ใหม่ (`sdlc_route.py`) โดยไม่ทวน checklist เรื่อง self-modification (`guard.py` + `commands.py` + TTY check) และ config sync (`HUMAN_ONLY_OVERRIDES`).
  2. นำ pattern `lexists` เดิมมาใช้โดยไม่ทดสอบ edge case ของ symlinked directory กับ non-existent file.
  3. ละเลย fail-closed contract บน `PreToolUse` กรณี stdin ว่างหรือ payload ผิดรูป.
- **Systemic Actions Taken:**
  1. เพิ่มข้อบังคับ **`RCA → Solution → Postmortem`** ลงใน [AGENTS.md](../../AGENTS.md) (§4) เพื่อใช้เป็นมาตรฐานถาวรเมื่อแก้ไข defect หรือผลการตรวจรีวิวทุกรอบ.
  2. เพิ่ม regression tests ครอบคลุมช่องโหว่ทุกข้อ (`B-1` ถึง `M-5`) ลงใน test suite ที่รันใน CI (`tests/test_context_sync.py`, `tests/test_agy_hooks.py`, `tests/test_pr_governance.py`, `tests/test_paths_crossplatform.py`).
  3. ยืนยันการรันชุดตรวจเต็ม (`unittest`, `evals`, `sync-adapters`, `validate-context-budget`, `validate-contracts`, `validate_work_item --digest-file`, `validate-pr-governance`, `doctor --strict`, `git diff --check`) หลังแก้ไขครั้งสุดท้าย.

---

## 4. Follow-Up Postmortem — Windows CI Failure (`Run #47526509008` on PR #27)

- **Observed Failure (`2026-12-05 20:59 +07`):**
  - GitHub Actions matrix passed 4/6 jobs (Ubuntu 3.10/3.12 & macOS 3.10/3.12) and failed only on `windows-latest / py3.10` and `windows-latest / py3.12` in `1/279` test: `test_route_cli_requires_tty_and_is_blocked_in_agent_shell` (`AssertionError: 0 != 3`).
- **True Root Cause Analysis (RCA):**
  - บน Windows C Runtime (`ucrt`), `subprocess.DEVNULL` เปิด character device **`NUL`** ซึ่ง `GetFileType(NUL)` คืน `FILE_TYPE_CHAR` ทำให้ `sys.stdin.isatty()` ใน `scripts/sdlc_route.py` คืน **`True`** ทั้งที่ไม่ได้เป็น interactive terminal จริง ส่งผลให้คำสั่ง non-interactive บน Windows (`< NUL` / `DEVNULL`) สามารถ bypass การตรวจ TTY ได้
- **Solution Applied:**
  1. เพิ่ม `_stdin_is_interactive_tty()` ใน `scripts/sdlc_route.py` โดยเรียก Win32 API `kernel32.GetConsoleMode(msvcrt.get_osfhandle(sys.stdin.fileno()), ...)` ผ่าน `ctypes` (stdlib-only) เมื่อ `os.name == "nt"` เพื่อแยก Windows Console จริง (`True`) ออกจาก `NUL` / pipe / file redirect (`False`).
  2. ขยาย regression test ใน `tests/test_context_sync.py` ให้ตรวจทั้ง `stdin=subprocess.DEVNULL` (`NUL`) และ `input=""` (`subprocess.PIPE`) ให้ได้ exit code `3` ทั้งคู่.
- **Preventive Rule:** ทุก interactive human-only CLI gate บน Windows ต้องไม่เชื่อ `isatty()` เพียงอย่างเดียว และต้องทดสอบบน CI Windows runner ด้วย `DEVNULL` และ `PIPE`.
