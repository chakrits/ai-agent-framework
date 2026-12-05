---
review_id: REV-015
spec_ref: PLAN-015
review_stage: gate_3_pre_pr
base_commit: 4dd44f54ec6fc737c3c6fea41dd9a967337573eb
created: "2026-12-05 19:33:00 +07 (Asia/Bangkok)"
verdict: approved_after_remediation
reviewers:
  - code-reviewer-agent (Independent Code Reviewer)
  - security-audit-agent (Independent Security Auditor)
---

# REV-015 · Independent Review & Security Audit Record (`PLAN-015`)

> **Separation of Duties (`Implementer ≠ Verifier`):** การตรวจรอบนี้ดำเนินการแบบ read-only อิสระโดย `code-reviewer-agent` และ `security-audit-agent` แยกจากผู้เขียนโค้ด แล้วนำข้อค้นพบทั้งหมดมาแก้ไขใน `.worktrees/PLAN-015`

---

## 1. Summary of Independent Findings & Remediations Applied

ทั้งสองผู้ตรวจเดิมส่งผลสรุป **`changes_requested`** และระบุ Blocker / Major / Minor สำคัญ ซึ่งได้รับการแก้ไขครบถ้วนดังตาราง:

| Finding ID | Source | Severity | Summary of Issue | Status & Exact Remediation |
| :--- | :--- | :---: | :--- | :--- |
| **B-1** | Both Reviewers | **Blocker** | `".sdlc/**"` ใน `plan_stage_allow_globs` ทำให้ `main` แก้ `.sdlc/active-route.json` เองได้; `sdlc_route.py` ยังไม่มี TTY/guard check; `guard.py` ขาด `default_role` / `PLAN-013` override alignment | **Fixed:** ถอด `".sdlc/**"` ออกจาก `plan_stage_allow_globs`, ป้องกัน `.sdlc/active-route.json` แบบ unconditional ใน `guard.py`, บล็อก mutating `sdlc_route.py` subcommands (`init/approve/stage/clear`) ใน `commands.py`, บังคับ TTY (`exit 3`) ใน `sdlc_route.py` (`show` ใช้ได้), และใช้ `SDLC_ALLOW_PROTECTED_TOOLS=1` สม่ำเสมอ *(หมายเหตุ: `roles.main.deny_protected_writes` คงรอ rebase บน `PLAN-013` เพื่อไม่แก้ test oracle เดิม `main-edit-constitution-allowed.json`)* |
| **B-2** | Security Audit | **Blocker** | `guard.py` ตรวจ `os.path.lexists(abs_path)` ก่อน `realpath` ทำให้การสร้างไฟล์ใหม่ภายใต้ symlinked directory ใน allowed path (เช่น `docs/plans/link/new.py`) หลุดการตรวจ | **Fixed:** ถอด `os.path.lexists(abs_path)` ออกและ resolve `os.path.realpath(abs_path)` เสมอบน `_depth == 0` พร้อม normalize `real_root` → `repo_root` + เพิ่ม unit test ยืนยัน |
| **B-3** | Security Audit | **Blocker** | `sdlc_hook.py cmd_pretooluse` ยอมให้ stdin ว่างผ่าน (`allow`), และ `agy_adapter.py` ไม่ fail-closed เมื่อ `toolCall` / `toolCall.args` ผิดรูป หรือ `CommandLine` เป็น `list[str]` | **Fixed:** ให้ empty stdin `fail-closed` ใน `cmd_pretooluse`, เพิ่ม `strict_pretooluse=True` ใน `agy_adapter.normalize_payload()`, รองรับ `CommandLine` แบบ `list[str]` + `target_file`/`filePath`, และบังคับ `guard.decide()` fail-closed เมื่อ write/read/shell tool ไม่มี `file_path` หรือ `command` |
| **M-1** | Security Audit | **Major** | `SDLC_ALLOW_PROTECTED_TOOLS` ไม่อยู่ใน `commands.HUMAN_ONLY_OVERRIDES` | **Fixed:** เพิ่ม `"SDLC_ALLOW_PROTECTED_TOOLS"` ลงใน `commands.HUMAN_ONLY_OVERRIDES` |
| **M-2 (Sec)** | Security Audit | **Major** | `paths._match_one()` ไม่ match directory เป้าหมาย (`**/dir/**` เช่น `.ssh`) และ `fnmatch` ยอมให้ `*` ข้าม `/` | **Fixed:** เขียน `_glob_to_regex()` แบบ segment-aware (`*` → `[^/]*`, `**` spans `/`) และให้ `**/dir/**` match ทั้ง directory root และ nested dir |
| **M-2 (Rev)** | Code Reviewer | **Major** | `unrouted_write_mode` ใน `policy.json` ยังไม่ถูกอ่านและใช้งานใน `guard.decide()` | **Fixed:** อ่าน `unrouted_write_mode` (`off|warn|enforce`) ใน `guard.decide()`: `"enforce"` บล็อกการเขียนนอก planning path, `"warn"` บันทึกคำเตือนใน `Decision.warnings` |
| **M-3 (Rev)** | Code Reviewer | **Major** | `docs/contracts/trace-event.schema.json` ยังจำกัด `work_item` เฉพาะ `^INT-[0-9]{3,}$` | **Fixed:** อัปเดต `work_item` pattern เป็น `^(?:INT\|PLAN)-[0-9]{3,}$` |
| **M-3 / #4** | Both Reviewers | **Major** | `validate.yml` interpolate `${{ github.base_ref/head_ref }}` ใน `run:`, `validate-pr-governance.py` ขาด `D` (`ACMRTD`), ขาด `CLAUDE.md`, ไม่มี symlink/traversal check, และ `release-please--` bypass ปลอมชื่อ branch ได้ | **Fixed:** ส่ง `PR_BASE_REF`, `PR_HEAD_REF`, `PR_ACTOR` ผ่าน `env:` ใน `validate.yml`; เพิ่ม `--diff-filter=ACMRTD`, `-c core.quotepath=false`, `--`, `CLAUDE.md`, strict traversal/symlink check (`_is_safe_repo_file`), และจำกัด skip เฉพาะ `release-please--*` เมื่อ `actor == "github-actions[bot]"` ที่แก้เฉพาะ `CHANGELOG.md`/`version.txt`/manifest |
| **M-4 / #5** | Both Reviewers | **Major** | `route_state.save()` ใช้ชื่อ temp PID ที่คาดเดาได้, `validate()` ไม่เข้มเท่า schema (`bool` version, extra keys, minLength), `approve --ref ""` ไม่ปฏิเสธค่าว่าง | **Fixed:** ใช้ `tempfile.NamedTemporaryFile` + symlink check บน `.sdlc/`, เพิ่มความเข้ม `route_state.validate()` ให้ตรง `active-route.schema.json`, และปฏิเสธ `--ref` ว่างใน `sdlc_route.py` |
| **#6** | Code Reviewer | **Major (Process)** | งาน 3 Waves อยู่ใน worktree เดียว (`PLAN-015`) และต้องประสานการ land กับ `PLAN-013` | **Accepted for Gate 3 Commit Strategy:** คงงานทั้งหมดไว้ใน `.worktrees/PLAN-015` เพื่อตรวจรวมทั้ง 3 Waves; ก่อน merge Maintainer ต้องรอ `PLAN-013` merge แล้ว rebase/cherry-pick เป็น Stacked PRs หรือ commit แยกตาม Wave |
| **Minors** | Both Reviewers | **Minor** | Missing live `head8` in `context-sync`, misleading `plan_stage_blocked` message, unused `allowed_write_globs`, `doctor` ignoring `SDLC_REPO_ROOT`, unredacted `StopFailure` `error_type`/`source`, `--platform=` arg, loose `cleanup_worktree` regex, doc nits | **Fixed:** แก้ไขครบทั้ง `_read_head_short()` ใน `sdlc_hook.py`, tailored message + `allowed_write_globs` check ใน `guard.py`, `doctor.session_start(repo_root=...)`, `_prep` redaction บน `error_type`/`source`, `--platform=` parsing, regex ใน `worktree.py`, และปรับข้อความ `AGENTS.md` / `core-bootloader.md` |

---

## 2. Test Oracle Integrity Confirmation

- มีการอัปเดต test oracle เดิมเพียง 1 จุดตามที่ **Gate 2 (§9 ข้อ 2) อนุมัติล่วงหน้า**: `tests/test_agy_hooks.py` (`test_session_start_and_trace_return_valid_json_stdout`) จาก `{}` เป็นการตรวจ `injectSteps` ของ `SessionStart`.
- Test suite อื่นทั้งหมด (`test_trace_v11.py`, `test_guard_payloads.py`, `test_import_isolation.py`, `evals`, `test_work_item_validator.py` ฯลฯ) คงความเข้มเดิมโดยไม่มีการ skip หรือลด assertion (เช่น ใช้ array index `[0]` / `[1]` ใน `UserPromptSubmit` เพื่อรักษา oracle ของ `test_trace_v11.py` ไว้ครบถ้วน).

---

## 3. Verdict & Gate 3 Prerequisites

- **Verdict:** **`approved_after_remediation`** — Blocker และ Major เชิงเทคนิคทั้งหมดได้รับการแก้ไขและเพิ่ม regression test แล้ว
- **RCA & Postmortem:** [2026-12-05-plan-015-postmortem.md](../handoff/2026-12-05-plan-015-postmortem.md)
- **Before Merge (`Gate 3`):**
  1. รอ `PLAN-013` merge แล้ว rebase บน `main` เพื่อรับ `roles.main.deny_protected_writes` ให้ครบสมบูรณ์ (หรือ split Wave 1/2/3 เป็น Stacked PRs ตาม §2 ของแผน)
  2. Maintainer ตรวจและ commit ไฟล์ใน `protected_globs` ด้วย `SDLC_ALLOW_PROTECTED=1`
  3. หลัง merge `PR #26` (`Related to #26`) จึงอัปเดต `ROADMAP.md` และ closeout ตาม DoD
