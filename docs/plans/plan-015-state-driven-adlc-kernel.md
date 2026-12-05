---
plan_id: PLAN-015
work_type: framework_change
risk_tier: high
intent_ref: N/A (Framework / Process Change)
spec_ref: this document (Framework Spec — Gate 2)
tracking_issue: "#26"
owner: main agent session (design & non-protected slices) / Human maintainer (Gate 2, protected-path commits, Gate 3)
status: merged
merged: "2026-12-05 21:08:22 +07 (PR #27, merge commit cc90a43011863d6d7a1136495570d13c6dda4e27)"
baseline_sha: 4dd44f54ec6fc737c3c6fea41dd9a967337573eb
created: "2026-12-05 19:10:00 +07 (Asia/Bangkok)"
---

# PLAN-015 · State-Driven ADLC Kernel, Cross-Harness Hook Continuity & 1-Hop Prompt Architecture

> **Route:** `High-Risk (Framework)` → Human **Gate 2** (this document) → 3 Stacked PRs (`Wave 1 → Wave 2 → Wave 3`) → Independent Review & Security Audit (`REV-015`) + Change Digest → Human **Gate 3**.
> **Tracking Issue:** [#26](https://github.com/chakrits/ai-agent-framework/issues/26) (`Related to #26`)
> **Worktree / Branch:** `.worktrees/PLAN-015` · `docs/PLAN-015-state-driven-adlc-kernel`
> **Baseline:** `origin/main` `4dd44f54ec6fc737c3c6fea41dd9a967337573eb` (`v0.4.0`, post-PLAN-014)

---

## 0. Active Route Record (`core-bootloader.md` Step 4)

| Field | Value |
| :--- | :--- |
| **Work ID** | `PLAN-015` (Tracking: `Related to #26`) |
| **Target Git Root** | `/Users/maclab/WorkSpace/GitHub Code/AI Agent Framework/.worktrees/PLAN-015` |
| **Branch / HEAD** | `docs/PLAN-015-state-driven-adlc-kernel` @ `4dd44f54ec6fc737c3c6fea41dd9a967337573eb` |
| **Work Type & Tier** | `framework_change` · **High-Risk (Framework)** |
| **Rule References** | `AGENTS.md`, `docs/operating-model/constitution.md §1–§4`, `docs/workflow/core-bootloader.md`, `docs/adr/ADR-001-workspace-boundaries.md` |
| **Latest Approval** | Gate 2 (`2026-12-05 19:14:30 +07`); Gate 3 / PR [#27](https://github.com/chakrits/ai-agent-framework/pull/27) merged at `cc90a43` (`2026-12-05 21:08:22 +07`), [CI 6/6](https://github.com/chakrits/ai-agent-framework/actions/runs/47528541205) |
| **Next Stopping Point** | **Closed out (PR #27 merged; tracking Issue #26 closed upon closeout merge)** |

---

## 1. Evidence & Problem Statement (Observed on `origin/main` `4dd44f5`)

ผลการตรวจเทียบระหว่างกติกาในเอกสาร (`AGENTS.md`, `constitution.md`, `core-bootloader.md`, `dynamic-routing.md`, `docs/knowledge/`) กับการบังคับใช้จริงใน `hooks`, `scripts/sdlc_guard/` และข้อมูล trace จริงในเครื่อง (`25` ไฟล์, `5,457` events, `16` sessions — `claude: 3,893`, `codex: 1,421`, `antigravity: 143`) พบช่องว่างหลัก 6 ข้อ:

| ID | Gap | Exact File / Evidence (`origin/main` `4dd44f5`) | Consequence for Agent-Driven SDLC |
| :--- | :--- | :--- | :--- |
| **E1** | **Antigravity (`agy`) Hook Blind Spot** | [`trace_hooks.py:78,91`](../../scripts/sdlc_guard/trace_hooks.py#L78) และ [`agy_adapter.py:8-16`](../../scripts/sdlc_guard/agy_adapter.py#L8) จับเฉพาะ `run_command\|write_to_file\|replace_file_content\|multi_replace_file_content\|view_file`; trace จริงของ `antigravity` จับได้ **`Bash = 115`, `Write/Edit/Read = 0`** | Antigravity 2.0 tool ปกติ (`write_file`, `edit_file`, `read_file`) ไม่ถูกตรวจโดย `PreToolUse` และไม่ถูกบันทึกใน `PostToolUse` |
| **E2** | **Role Boundary Gap (Verifier/Specialist Roles)** | [`policy.json:23-31`](../../scripts/sdlc_guard/policy.json#L23) มีกฎเฉพาะ `dev-coding-agent`; trace จริง `5,457` events มี `main = 3,944`, `code-reviewer-agent = 834`, `security-audit-agent = 555`, `dev-coding-agent = 0` | Verifier/Specialist roles ไม่มี `write_allow_globs` เชิงโครงสร้าง (และบน `main` ให้ต่อยอดจาก `default_role` schema ของ `PLAN-013`) |
| **E3** | **`SessionStart` Asymmetry & Root Checkout Drift** | [`doctor.py:141-148`](../../scripts/sdlc_guard/doctor.py#L141): `antigravity` พิมพ์ `"{}"` (ทิ้ง context ทั้งหมด), `claude` ได้เฉพาะ OS info แต่ขาด route-revalidation reminder ของ `PLAN-014`, และ `doctor.collect()` ไม่เตือนเมื่อ root checkout ค้างหลัง `origin/main` (เช่น local root ค้างที่ `v0.3.2` ขณะ `origin/main` อยู่ `v0.4.0`) | Agent บน `claude` และ `agy` ไม่ได้รับสัญญาณเตือนเดียวกันเมื่อเริ่ม/resume session และอาจอ่านกฎเก่าจาก root checkout ที่ยังไม่ sync |
| **E4** | **Compaction & Model-Switch Continuity Paradox** | [`trace_hooks.py:16-36`](../../scripts/sdlc_guard/trace_hooks.py#L16) ตั้ง `PreCompact`, `PostCompact`, `PostModelSwitch`, `PostModelRequest` เป็น `async` trace-only; `PLAN-014` ยืนยันว่า Codex Desktop ไม่ส่ง `SessionStart(source=compact)` หลัง manual compaction และ `.agent/hooks.json` ไม่มี `PreInvocation` hook | การสั่งให้ LLM จำเองหลัง `/compact` หรือหลังสลับโมเดลว่าจะกลับไปตรวจ Step 4 ขัดกับธรรมชาติของการบีบอัดบริบทแบบ lossy |
| **E5** | **`PLAN-xxx` Tooling Gap** | [`worktree.py:17`](../../scripts/worktree.py#L17), [`trace.py:57`](../../scripts/sdlc_guard/trace.py#L57), [`trace_binding.py:93,161`](../../scripts/sdlc_guard/trace_binding.py#L93) รับเฉพาะ `INT-[0-9]{3,}` | งาน `Framework Change` (`PLAN-xxx`) ใช้ `scripts/worktree.py` และ item-scoped `sdlc_trace.py export` สำหรับ Gate 3 ไม่ได้ |
| **E6** | **Multi-Hop Boot Tax & Optional Digest CI** | `AGENTS.md` (155 บรรทัด) อ้างต่อ 4–6 ทอด (`core-bootloader` → `constitution` → `dynamic-routing` → `contracts/README` → `knowledge`); [`.github/workflows/validate.yml:48-53`](../../.github/workflows/validate.yml#L48) ตรวจ Digest เฉพาะเมื่อมีไฟล์อยู่แล้ว | เปลือง turn/context ในการไล่อ่าน doc ซ้ำทุก session และไม่บังคับ Change Digest เชิงโครงสร้างก่อน merge High-Risk / Framework PR |

---

## 2. Architecture Selection (`ALT 2`) & Cross-Plan Compatibility

> **Selected Strategy (`ALT 2: State-Driven ADLC Kernel`):** *"Code enforces invariants; LLM does reasoning."* แยกงานออกแบบ/โค้ดให้ทำเป็น **3 Stacked PRs** เพื่อให้แต่ละ PR มีขนาดเล็ก (~150–300 source lines/commit ตาม `AGENTS.md §4`) รีวิวและ rollback แยกกันได้

### Cross-Plan Compatibility Constraints
- **`PLAN-013` (`fix/PLAN-013-guard-hardening`):** ขณะนี้ `PLAN-013` อยู่ระหว่าง Gate 3 review ใน worktree แยกและแก้ไข `scripts/sdlc_guard/{guard.py,commands.py,policy.json,trace_hooks.py}`, `scripts/sync-adapters.py`, และ `.claude/settings.json`.
  - **Execution Ordering Rule:** Wave 1 (PR 1) ของ `PLAN-015` **ต้องรอให้ `PLAN-013` merge เข้า `main` หรือ rebase บน commit หลัง merge `PLAN-013` ก่อน** เพื่อหลีกเลี่ยง merge conflict และเพื่อต่อยอดโดยตรงบน schema `default_role: "main"` + `human_override_env: "SDLC_ALLOW_PROTECTED_TOOLS"` ของ `PLAN-013`.
  - **Security Disclosure Rule:** ห้ามนำรายละเอียดช่องทาง bypass หรือ corpus ทดสอบภายในของ `PLAN-013` ที่ยังไม่เผยแพร่ มาอ้างอิงใน PR/issue ของ `PLAN-015`.
- **`PLAN-012` & `PLAN-014` (`ADR-001`):** `.sdlc/active-route.json` ต้องรองรับ `target_checkout` และ `project_pack` (optional fields) เพื่อเชื่อมกับ `trace_binding.py` ของ `PLAN-014` และ runtime/pack pilot ของ `PLAN-012` ได้ทันทีโดยไม่สร้าง state registry ซ้ำซ้อน.

### Stacked Delivery Plan (3 Waves)

| Wave / PR | Branch Name | Primary Scope | Prerequisite |
| :--- | :--- | :--- | :--- |
| **Wave 1 (`P0`)** | `fix/PLAN-015-p0-hook-and-role-parity` | ปิด Antigravity tool blind spot, เพิ่ม `write_allow_globs` สำหรับ specialist roles, ทำ `SessionStart` injection + `workspace_sync` check ให้เท่ากัน 3 hosts, ขยาย `worktree.py` รองรับ `PLAN-xxx` | Merge/Rebase over `PLAN-013` |
| **Wave 2 (`P1`)** | `feat/PLAN-015-p1-state-capsule-and-route-kernel` | เพิ่ม `.sdlc/active-route.json` (`active-route.schema.json`, `scripts/sdlc_route.py`), `sdlc_hook.py context-sync` re-anchor capsule ผ่าน `UserPromptSubmit`/`PreInvocation`/`SessionStart`, Stage-Aware `PreToolUse`, และ `PLAN-xxx` trace binding/export | Wave 1 merged |
| **Wave 3 (`P2`)** | `docs/PLAN-015-p2-one-hop-kernel-and-ci-digest` | ปรับ `AGENTS.md` เป็น 1-Hop Operational Kernel (`≤ 200` lines, budget `250`), จัด `docs/workflow`/`operating-model`/`knowledge` เป็น on-demand lookup, เพิ่ม `scripts/validate-pr-governance.py` บังคับ Change Digest บน High-Risk/Framework PR | Wave 2 merged |

---

## 3. Detailed Design — Wave 1 (`P0`: Close Blind Spots & Parity)

### 3.1 Antigravity Tool & `SessionStart` Parity
- **[MODIFY] `scripts/sdlc_guard/agy_adapter.py`**
  - เพิ่ม mapping ใน `_TOOL_NAME_MAP`: `"write_file": "Write"`, `"edit_file": "Edit"`, `"read_file": "Read"` (คงชื่อเดิม `write_to_file`, `replace_file_content`, `multi_replace_file_content`, `view_file`, `view_file_outline`, `view_code_item` ไว้เพื่อ backward compatibility).
  - ตรวจสอบ `_map_tool_input(args)`: รองรับทั้ง `TargetFile`, `AbsolutePath`, `Path`, `file_path`, `path` และ `CommandLine`, `command` (พร้อมเพิ่ม unit tests ด้วย payload จริงของ Antigravity 2.0 `write_file`, `edit_file`, `read_file`).
  - เพิ่ม `format_inject_system_message(text: str) -> str`: คืน JSON contract ของ Antigravity `{"injectSteps": [{"systemMessage": {"systemMessage": text}}]}` เมื่อ `text.strip()` ไม่ว่าง และคืน `"{}"` เมื่อว่าง.
- **[MODIFY] `scripts/sdlc_guard/trace_hooks.py` & Generated Adapters (`scripts/sync-adapters.py --sync`)**
  - ขยาย `AGY_TOOL_MATCHER` เป็น `"run_command|write_file|edit_file|read_file|write_to_file|replace_file_content|multi_replace_file_content|view_file"`.
  - ขยาย `PostToolUse` matcher ใน `render_agy_hooks()` ให้รวม `write_file|edit_file` ด้วย.
  - รัน `python3 scripts/sync-adapters.py --sync` เพื่อสร้าง `.agent/hooks.json`, `.claude/settings.json`, `.codex/hooks.json` ให้ตรงกัน 100%.

### 3.2 Specialist / Verifier Role Boundaries (`policy.json` + `guard.py`)
- **[MODIFY] `scripts/sdlc_guard/guard.py`**
  - ใน `check_path()` ภายใต้บล็อก `if write and role_rules:` (รักษา `human_override` semantic ของ `PLAN-013`): เพิ่มการตรวจ `write_allow_globs = role_rules.get("write_allow_globs")`:
    - เมื่อ role กำหนด `write_allow_globs` (list) และ `!human_override`: หาก `rel is None` (เขียนนอก repo) หรือ `!paths.matches(rel, write_allow_globs)` → **deny** ด้วยข้อความชัดเจน: `"{role} can only write to its role-scoped paths; denied write to: {shown}"`.
  - คง `default_role: "main"` (รับมาจาก `PLAN-013`) เพื่อให้ unconfigured plugin/custom roles ยังคงถูกบังคับห้ามแก้ protected paths ด้วย.
- **[MODIFY] `scripts/sdlc_guard/policy.json`**
  - เพิ่ม `write_allow_globs` และ `deny_protected_writes: true` ให้กับ specialist roles:
    - `code-reviewer-agent`: `["**/REVIEW.md", "docs/plans/*-review*.md", "work/*/REVIEW.md"]`
    - `security-audit-agent`: `["**/REVIEW.md", "**/security-audit*.md", "docs/plans/*-review*.md", ".sdlc/security/**"]`
    - `ops-maintain-agent`: `["work/*/intent.md", "docs/handoff/**"]`
    - `qa-function-agent`: `["work/*/test-report.md", "**/test-report*.md", "**/test-cases/**", "**/test_cases/**", "tests/**", "**/tests/**", "**/test_*.py", "**/*_test.*"]`
    - `ba-po-agent`: `["work/*/intent.md", "work/index.yaml", "docs/handoff/**"]`
    - `sa-architect-agent`: `["work/*/spec.md", "docs/plans/**", "docs/adr/**"]`

### 3.3 Unified `SessionStart` Injection & Root Sync Health Check (`doctor.py`)
- **[MODIFY] `scripts/sdlc_guard/doctor.py`**
  - เพิ่ม local-only check `"workspace_sync"` ใน `collect()` (ทำงานแบบ offline-safe โดยอ่าน git refs ในเครื่องเท่านั้น ไม่ยิง network):
    - เตือน (`warn`) เมื่ออยู่บน detached root/non-main checkout ที่ล้าหลัง `refs/remotes/origin/main` (เช่น `git rev-list --count HEAD..origin/main > 0` เมื่อ `ROOT` ไม่ใช่ linked worktree และมี `origin/main` ref ในเครื่อง).
    - เตือน (`info`/`warn`) เมื่อจำนวน linked worktrees ใต้ `.worktrees/` เกิน 5 ชุด (เช่นแนะนำให้ clean worktree ที่ merge แล้วด้วย `git worktree remove` / `worktree.py cleanup`).
  - ปรับ `session_start(platform)` ให้คืน route-revalidation reminder เหมือนกันทุกแพลตฟอร์มที่มี hook:
    - `claude`: เพิ่มบรรทัด reminder ใน `additionalContext` JSON.
    - `codex`: พิมพ์บรรทัด reminder ใน stdout (คงพฤติกรรม `PLAN-014`).
    - `antigravity`: เรียก `agy_adapter.format_inject_system_message(text)` แทน `print("{}")` เพื่อให้ Antigravity ได้รับ `[sdlc-doctor]` + route reminder จริงเมื่อเปิด session.
- **[MODIFY] `tests/test_agy_hooks.py`** *(Intentional Oracle Upgrade — Requires Gate 2 Sign-Off §9)*
  - อัปเดต `test_session_start_and_trace_return_valid_json_stdout` จากเดิมที่ assert `json.loads(ss.stdout) == {}` เป็นการตรวจว่า `SessionStart` คืน `injectSteps[0]["systemMessage"]["systemMessage"]` ที่มี `[sdlc-doctor]` และ route reminder (คง assertion ของ `Stop` trace เป็น `{}`).

### 3.4 `PLAN-xxx` Worktree Support (`scripts/worktree.py`)
- **[MODIFY] `scripts/worktree.py` & [MODIFY] `tests/test_worktree.py`**
  - เปลี่ยน `WORK_ITEM_RE` จาก `r"^INT-[0-9]{3,}$"` เป็น `r"^(?:INT|PLAN)-[0-9]{3,}$"`.
  - เพิ่ม optional `--prefix` (`feat|fix|docs|chore`, default `feat` สำหรับ `INT-xxx` และ `docs` สำหรับ `PLAN-xxx` เมื่อไม่ระบุ) โดยคง backward compatibility เต็ม 100% สำหรับคำสั่งเดิม `worktree.py create INT-001 my-slug`.

---

## 4. Detailed Design — Wave 2 (`P1`: State Capsule & Route Continuity Kernel)

### 4.1 Per-Checkout Active Route Contract
- **[NEW] `docs/contracts/active-route.schema.json`**
  - JSON Schema (`version: 1`) สำหรับ `<checkout>/.sdlc/active-route.json` (gitignored ภายใต้ `.sdlc/**`):
    - Required fields: `version` (`1`), `work_id` (`^(INT|PLAN)-[0-9]{3,}$`), `work_type`, `tier` (`standard|high_risk|framework`), `stage` (`plan|design|qa_tdd|build|review|closeout`), `active_role`, `checkout_root`, `branch`, `base_sha`, `next_stop`, `updated_at`.
    - Optional fields: `approval_ref` (null หรือ string อ้างอิงข้อความ/Issue/PR approval), `allowed_write_globs` (array of globs), `target_checkout` (nullable string สำหรับ `ADR-001` app repo), `project_pack` (nullable string สำหรับ `G8` pack เช่น `ebmc`).
- **[NEW] `scripts/sdlc_guard/route_state.py` & [NEW] `scripts/sdlc_route.py`**
  - Standalone CLI (ใช้ Import Isolation Pattern ของ `PLAN-011`) รองรับ subcommands:
    - `init --work-id <ID> --type <work_type> --tier <tier> [--stage plan] [--target <path>] [--pack <name>]`
    - `approve --stage <next_stage> --ref "<approval_ref>"`
    - `stage <stage> [--role <role>] [--next-stop "<text>"]`
    - `show [--json]`
    - `clear`
  - เขียนไฟล์แบบ atomic write (`tmp` + `os.replace`) และ compute deterministic `route_digest` (`sha256` 12-char prefix) เพื่อใช้ตรวจการเปลี่ยนแปลง.

### 4.2 Compaction & Model-Switch Continuity Engine (`context-sync`)
- **[MODIFY] `scripts/sdlc_guard/trace_state.py` & `scripts/sdlc_guard/trace.py`**
  - ขยาย schema ใน `.sdlc/state/<session_id>.json` (ยังคง fallback ปลอดภัยเมื่อเป็น dict ว่าง):
    - `last_model`: ชื่อโมเดลล่าสุดของ session
    - `compaction_seq`: integer counter เริ่มที่ `0`, เพิ่มขึ้น `+1` ทุกครั้งที่ `PreCompact` หรือ `PostCompact` เกิดขึ้น (เฉพาะแพลตฟอร์มที่มี event นั้น เช่น Claude/Codex)
    - `last_injected_fingerprint`: SHA-256 hash ของ `(platform, model, compaction_seq, checkout_root, route_digest)` ที่ฉีด context ไปล่าสุด
    - `last_injected_at`: ISO-8601 timestamp
- **[MODIFY] `scripts/sdlc_hook.py` (เพิ่ม `context-sync`) & [MODIFY] `scripts/sdlc_guard/trace_hooks.py`**
  - เพิ่ม subcommand `sdlc_hook.py context-sync --platform claude|codex|antigravity` (fail-open เสมอ, budget < 15 ms, ไม่มี subprocess git ถ้าไม่จำเป็น — อ่าน `.git/HEAD` ตรงเหมือน `trace.read_git_branch` + `.sdlc/active-route.json` + `.sdlc/state/<session>.json`):
    - คำนวณ `current_fingerprint` จาก `(model, compaction_seq, checkout_root, route_digest)`.
    - **กรณี `current_fingerprint == last_injected_fingerprint`:** ไม่ฉีดซ้ำ (Claude/Codex exit `0` ไม่พิมพ์ stdout; Antigravity พิมพ์ `"{}"`) — **Zero Token Overhead ใน turn ปกติ**.
    - **กรณีต่างกัน** (เปิด session ใหม่, เกิด `PreCompact`/`PostCompact`, เปลี่ยนโมเดล `modelName`/`model` เปลี่ยน, หรือ `active-route.json` เปลี่ยน stage/approval): บันทึก `last_injected_fingerprint` ใหม่ และฉีด State Capsule ขนาดไม่เกิน **8 บรรทัด**:
      ```text
      [sdlc-state] reason=model_switch|compact|route_change | model=<m> | work=<work_id> | tier=<tier> | stage=<stage>
      checkout=<branch>@<head8> | approval=<approval_ref|UNAPPROVED> | next_stop=<next_stop>
      rule: Revalidate gate/scope before file edits; never weaken committed test oracles.
      ```
    - รูปแบบ output ตาม host contract:
      - `antigravity`: Wire กับ **`PreInvocation`** และ `SessionStart` → พิมพ์ `agy_adapter.format_inject_system_message(capsule)`.
      - `claude`: Wire กับ **`UserPromptSubmit`** (synchronous `<15 ms`) + `SessionStart` → พิมพ์ `{"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": capsule}}`.
      - `codex`: Wire กับ `SessionStart` (และตรวจยืนยัน contract ของ `UserPromptSubmit` บน Codex ด้วย unit/smoke test ว่า non-blocking stdout ถูกส่งต่อหรือต้องใช้ `SessionStart` only — หาก Codex `UserPromptSubmit` ไม่รับ stdout injection ให้ fallback เป็น `SessionStart` + documented trace trigger เพื่อไม่ให้เกิด error บน Codex Desktop).

### 4.3 Stage-Aware `PreToolUse` Enforcement (`guard.py` + `policy.json`)
- **[MODIFY] `scripts/sdlc_guard/guard.py` & `scripts/sdlc_guard/policy.json`**
  - เพิ่ม policy key `unrouted_write_mode` (`"off" | "warn" | "enforce"`) และ helper `load_active_route(checkout_root)`:
    - **เมื่อมี `.sdlc/active-route.json` ที่ `stage == "plan"` หรือ `approval_ref` เป็น `null`:** `PreToolUse` บล็อกการเขียนไฟล์นอกกลุ่ม planning/spec paths (`docs/plans/**`, `docs/handoff/**`, `work/*/intent.md`, `work/*/spec.md`, `work/*/plan.md`) ไม่ว่า `role` จะเป็น `main` หรือ `dev-coding-agent` เว้นแต่มี `SDLC_ALLOW_PROTECTED_TOOLS=1` (Human override).
    - **เมื่อไม่มี `.sdlc/active-route.json`:** ปฏิบัติตามค่า `unrouted_write_mode` ที่ Human ตัดสินใน Gate 2 §9 (ค่าแนะนำ: `"warn"` ใน phase เริ่มต้น / `"enforce"` เต็มรูปแบบเมื่อต้องการล็อกทุก checkout).

### 4.4 `PLAN-xxx` Trace Binding & Export Parity
- **[MODIFY] `scripts/sdlc_guard/trace.py`, `scripts/sdlc_guard/trace_binding.py`, `scripts/sdlc_guard/trace_cli.py`**
  - อัปเดต `_WORK_ITEM_RE` และ `fullmatch` check เป็น `(?:INT|PLAN)-[0-9]{3,}`.
  - ใน `trace_binding.register()`: เมื่อ `work_item` ขึ้นต้นด้วย `PLAN-`, ยอมรับไฟล์แผน `docs/plans/plan-<NNN>-*.md` (matching lowercase `plan-<num>`) เป็น plan anchor ของ worktree แทน `work/INT-xxx/plan.md`.
  - ทดสอบ `sdlc_trace.py export --work-item PLAN-015 --out ...` ร่วมกับ binding ใน `tests/test_trace.py` และ `tests/test_trace_v11.py`.

---

## 5. Detailed Design — Wave 3 (`P2`: 1-Hop Prompt Kernel & CI Digest Gate)

### 5.1 1-Hop Operational Kernel (`AGENTS.md` + Bootloader Alignment)
- **[MODIFY] `AGENTS.md`, `CLAUDE.md`, `docs/workflow/core-bootloader.md`, `docs/workflow/dynamic-routing.md`, `docs/knowledge/README.md`**
  - ปรับ `AGENTS.md` ให้คงขนาด **≤ 180–200 บรรทัด** โดยมีตาราง 1-Hop Quick Routing & Gate Decision (สรุปเงื่อนไข Standard vs High-Risk, สิทธิ์ write ต่อ role, และการเรียก `sdlc_route.py` / `sdlc_trace.py`) จบในไฟล์เดียว เพื่อไม่ให้ LLM ต้องเปิดอ่านไฟล์ 4–6 ทอดในงานประจำวัน.
  - ระบุชัดเจนใน `core-bootloader.md`, `dynamic-routing.md`, `constitution.md`, และ `docs/knowledge/README.md` ว่าเอกสารเชิงลึกเหล่านี้เป็น **On-Demand Lookup / Normative Detail** ที่เปิดเฉพาะเมื่อเกิดกรณีพิเศษ, edge case, หรือข้อขัดแย้ง.
- **[MODIFY] `scripts/validate-context-budget.py`**
  - ลดเพดาน budget ของ `AGENTS.md` จาก `500` → `250` บรรทัด (ป้องกัน rule bloat กลับมาอีกในอนาคต).

### 5.2 Deterministic Change Digest CI Enforcement
- **[NEW] `scripts/validate-pr-governance.py` & [MODIFY] `.github/workflows/validate.yml`**
  - ตรวจสอบเฉพาะ `pull_request` event (ข้าม release-please branches/PRs เช่น `release-please--*` อย่างปลอดภัย).
  - อ่านรายการไฟล์ที่เปลี่ยนเทียบกับ base commit (`git diff --name-only <base>..HEAD`):
    - หาก PR แตะ High-Risk / Framework paths (`AGENTS.md`, `.agents/**`, `docs/contracts/**`, `docs/operating-model/**`, `scripts/**`, `orchestrator/**`, `.github/workflows/**`, `policy.json`) → **ต้องมี Change Digest** (`work/INT-*/change-digest.md` หรือ `docs/handoff/*-digest.md`) ที่ถูกเพิ่ม/แก้ไขใน PR นั้น และผ่าน `validate_work_item.py --digest-file` (exit code `0`).
    - ปิดช่องโหว่ `validate.yml:48-53` ที่เดิมตรวจเฉพาะ format เมื่อไฟล์มีอยู่เท่านั้น.

---

## 6. Protected Paths, Separation of Duties & Security Check

| Artifact / File Group | Protection Status | Authoring Responsibility |
| :--- | :--- | :--- |
| `scripts/sdlc_guard/{guard.py,policy.json,agy_adapter.py,trace_hooks.py,doctor.py,trace.py,trace_binding.py,trace_cli.py,trace_state.py,route_state.py}`, `scripts/sdlc_hook.py`, `docs/contracts/active-route.schema.json`, `.claude/settings.json`, `.codex/hooks.json`, `.agent/hooks.json` | **Protected** (`policy.json`) | Agent เตรียม patch + test ใน worktree; **Human Maintainer** ตรวจและ commit ด้วย `SDLC_ALLOW_PROTECTED=1` (หรือเปิด session ด้วย `SDLC_ALLOW_PROTECTED_TOOLS=1`) |
| `scripts/{worktree.py,sdlc_route.py,validate-context-budget.py,validate-pr-governance.py}`, `.github/workflows/validate.yml` | **CI Gate** (`dev-coding-agent` forbidden; Framework Change route) | Main framework session + independent verifier |
| `AGENTS.md`, `CLAUDE.md`, `docs/**`, `tests/**` | Standard tracked (ไม่ weaken existing test oracles เว้นข้อที่อนุมัติใน §9) | Main framework session |

- **Independent Verification (`Implementer ≠ Verifier`):** ทุก PR (`Wave 1`, `Wave 2`, `Wave 3`) ต้องผ่านการตรวจจาก `code-reviewer-agent` และ `security-audit-agent` พร้อมบันทึกผลใน `docs/plans/plan-015-review.md` และเขียน Change Digest ใต้ `docs/handoff/YYYY-MM-DD-plan-015-wave<N>-digest.md` ก่อนเปิด PR.

---

## 7. TDD & Verification Plan

1. **Test-First Discipline:** เขียน failing tests ใหม่สำหรับทุกความสามารถก่อนแก้โค้ด (เช่น `write_file`/`edit_file`/`read_file` payloads ใน `tests/test_agy_hooks.py`, role `write_allow_globs` ใน `tests/test_guard_payloads.py`, `context-sync` fingerprinting และ compaction/model-switch simulation ใน `tests/test_context_sync.py`, `PLAN-xxx` worktree/trace binding ใน `tests/test_worktree.py` และ `tests/test_trace.py`, `validate-pr-governance.py` ใน `tests/test_pr_governance.py`).
2. **Trace Safety:** ใช้ `SDLC_TRACE_LEVEL=off` หรือ temp `SDLC_TRACE_DIR` เสมอระหว่างรัน test.
3. **Full Verification Suite (หลังแก้ไขล่าสุดในแต่ละ Wave):**
   ```sh
   python3 scripts/sync-adapters.py --check
   python3 scripts/validate-context-budget.py
   python3 scripts/validate-contracts.py --check-defaults
   python3 scripts/doctor.py --strict
   SDLC_TRACE_LEVEL=off python3 -m unittest discover -s tests -v
   SDLC_TRACE_LEVEL=off python3 evals/run_evals.py --mode contract
   git diff --check
   ```
4. **Live Smoke Check (หลัง Wave 2):** ทดสอบจริงในเครื่องด้วย `antigravity` (`write_file`, `edit_file`, `SessionStart`, `PreInvocation` หลังสลับ model) และ `claude` / `codex` (`PreCompact` → `context-sync` capsule) แล้ว export หลักฐานผ่าน `python3 scripts/sdlc_trace.py export --work-item PLAN-015 --out docs/handoff/...`.

---

## 8. Rollback Plan

- แต่ละ Wave แยกเป็น 1 PR อิสระ สามารถ `git revert` เฉพาะ merge commit ของ PR นั้นได้โดยไม่กระทบ Wave ก่อนหน้า (เช่น หาก `PreInvocation` / `UserPromptSubmit` `context-sync` มี latency หรือ noise ผิดปกติ สามารถ revert Wave 2 ได้ทันทีโดย Wave 1 hook parity ยังคงทำงานอยู่).
- `.sdlc/active-route.json` และฟิลด์ใหม่ใน `.sdlc/state/<session>.json` เป็น additive gitignored state ที่ reader เดิมข้ามได้ จึงไม่มีปัญหา schema break เมื่อ revert.

---

## 9. Gate 2 · สิ่งที่ Human Maintainer ต้องตัดสินใจและอนุมัติก่อนลงมือ

| # | Decision Item | Proposed Default (Recommendation) | Trade-off / Alternative |
| :---: | :--- | :--- | :--- |
| **1** | **Stacked Wave Sequencing & `PLAN-013` Dependency** | **รันเป็น 3 Stacked PRs (`P0 -> P1 -> P2`)** โดยเริ่ม Wave 1 (`P0`) บนฐานที่รวม `PLAN-013` แล้ว (หรือ rebase หลัง `PLAN-013` merge) | ทำรวดเดียว 1 PR ใหญ่ จะเกิน ~300–1,000 บรรทัด รีวิวยากและขัดแย้งกับ `PLAN-013` |
| **2** | **Update Existing Test Oracle in `tests/test_agy_hooks.py`** | **อนุมัติ** อัปเดต `test_session_start_and_trace_return_valid_json_stdout` จาก `{}` เป็นการตรวจ `injectSteps` `systemMessage` ที่มี `[sdlc-doctor]` | เป็นการเพิ่มความเข้มตาม spec ใหม่ (ไม่ลดความเข้ม) แต่เป็นการแก้ test assertion เดิม จึงต้องขอ Gate 2 ก่อนตามหลัก Oracle Integrity |
| **3** | **Default Mode ของ `unrouted_write_mode` ใน Wave 2** | **แนะนำ: Hybrid (`enforce` เมื่อมี `active-route.json` ที่ `stage == "plan"` / unapproved; `warn` เมื่อยังไม่มี `active-route.json`)** | อีกทางเลือก: `enforce` เต็มรูปแบบแม้ไม่มี `active-route.json` — ปลอดภัยสูงสุด แต่จะบล็อกแชตแก้ไฟล์เล็กน้อยนอก flow จนกว่าจะ init route |
| **4** | **Tighten `AGENTS.md` Budget ใน Wave 3 (`validate-context-budget.py`)** | **ลดจาก `500` → `250` บรรทัด** (เป้าหมายเนื้อหาจริง ≤ 180–200 บรรทัด) | คง `500` ไว้จะเสี่ยงให้ rule bloat กลับมารบกวน LLM attention window อีก |

- **Approver:** Human Maintainer
- **Decision:** อนุมัติตามข้อเสนอทั้ง 4 ข้อ (`ALT 2`, Stacked PRs 1–3, `test_agy_hooks.py` oracle upgrade, Hybrid `unrouted_write_mode`, `AGENTS.md` budget `250`)
- **Timestamp / Evidence:** `2026-12-05 19:14:30 +07 (Asia/Bangkok)` · ข้อความในแชต `"อนุมัติ ทำงานตาม PLAN-015 ได้เลย"`

---

*Status: Merged into `main` via [PR #27](https://github.com/chakrits/ai-agent-framework/pull/27) (`cc90a43`) with [CI 6/6 passing](https://github.com/chakrits/ai-agent-framework/actions/runs/47528541205). See [REV-015](plan-015-review.md) and [RCA & Postmortem](../handoff/2026-12-05-plan-015-postmortem.md).*
