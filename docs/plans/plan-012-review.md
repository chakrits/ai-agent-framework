---
review_id: REV-012
spec_ref: PLAN-012
review_stage: pre_gate_2
base_commit: e5060664b8b272aa46e20fc3f4e578fe7eff7e3d
origin_main_commit: 9c801ebae0ba71a8f0cd39fc86470f2d31b273e9
reviewed_draft_sha256: 10547ea9eb840555707ad56d0ebd6f19e1951104e0ccb0f0f1552f96b067e772
reviewed_at: 2026-11-27 20:59:30 +07 (Asia/Bangkok)
verdict: changes_requested
---

# PLAN-012 Pre-Gate 2 Review Feedback (Kill Critic)

ตรวจร่างที่ยังไม่อยู่ใน Git จาก worktree `.worktrees/PLAN-010` (`HEAD` `e506066`) อ้างเลขบรรทัดของ [PLAN-012](plan-012-runtime-pilot-and-project-pack-binding.md) ณ SHA-256 `10547ea9eb840555707ad56d0ebd6f19e1951104e0ccb0f0f1552f96b067e772`

- **Verdict:** `changes_requested` (Blocker: **3**, Major: **5**, Minor: **2**)
- **คำตัดสินก่อน Gate 2:** แนวคิดด้าน Security (read-only Git, ปิด `fsmonitor`, ปิด TOCTOU ใน G8, state integrity + rollback warning) และ TDD negative matrix ทำได้ดีมาก แต่ยังมี **3 Blockers และ 5 Majors** ที่ต้องแก้ไขในร่างแผนให้ชัดเจนก่อนอนุมัติ Gate 2

---

## Strengths (สิ่งที่ออกแบบดีแล้วและควรคงไว้)

1. **Read-Only Verifier & Untrusted-Config Defense ([L75–L76](plan-012-runtime-pilot-and-project-pack-binding.md#L75-L76)):** ไม่รันคำสั่งจาก `registry.json` หรือ `evidence.json`, ใช้ Git ผ่าน `argv` + timeout, ปิด optional index writes และ `fsmonitor`, ตรวจ `git top-level` ต่างจาก framework root และตรวจ symlink containment ใต้ `--local-origin-root`
2. **G8 Single-Read Digest & Fail-Closed Resume ([L89–L91](plan-012-runtime-pilot-and-project-pack-binding.md#L89-L91), [L121](plan-012-runtime-pilot-and-project-pack-binding.md#L121)):** อ่าน manifest + skill bytes ชุดเดียวป้องกัน TOCTOU, เก็บทั้ง `project_pack` และ `digest` ลง `PipelineState` / state store, reject drift ด้วย HTTP 409 ก่อน advance state, จัดการ legacy/half-corrupt state และระบุข้อจำกัดตอน rollback ชัดเจน
3. **Honest Scope Accounting ([L23](plan-012-runtime-pilot-and-project-pack-binding.md#L23), [L36](plan-012-runtime-pilot-and-project-pack-binding.md#L36), [L103](plan-012-runtime-pilot-and-project-pack-binding.md#L103)):** ไม่เคลมปิด P6/P9 เกินหลักฐานจริง และระบุตรงๆ ว่า execution pilot ข้าม repo จาก orchestrator อยู่ในทางเลือก C
4. **TDD Negative Cases ([L79–L81](plan-012-runtime-pilot-and-project-pack-binding.md#L79-L81), [L94–L96](plan-012-runtime-pilot-and-project-pack-binding.md#L94-L96)):** ระบุ failing tests ครอบคลุมกรณีผิดพลาดหลักได้ดีมาก

---

## Findings

### Blockers (ต้องแก้ก่อนอนุมัติ Gate 2)

#### B1 · Verification Theatre: Verifier เชื่อ `exit_code: 0` จาก JSON โดยไม่พิสูจน์ไฟล์หลักฐานจริง
- **ตำแหน่ง:** [PLAN-012 L74–L76](plan-012-runtime-pilot-and-project-pack-binding.md#L74-L76)
- **ปัญหา:** `verify-runtime-evidence` ตรวจได้เพียงว่า checkout อยู่ที่ `commit_sha` + clean + `origin` ตรง และ JSON มี `"exit_code": 0` แต่ไม่ได้บังคับว่าไฟล์ที่ `evidence_ref` ชี้ต้องมีอยู่จริง ไม่ว่าง และตรงกับค่า hash — ผู้เขียนหรือ agent สามารถกรอก `"exit_code": 0` และ `"evidence_ref"` ลอยๆ โดยไม่เคยรัน test แล้ว verifier ยังคืน exit 0 (`PASS`) ได้
- **สิ่งที่ต้องแก้ในแผน:**
  1. ระบุให้ชัดในสเปกและ output JSON ว่า `verify-runtime-evidence` ยืนยัน **Provenance & Evidence Integrity** (ไม่ใช่ re-execution ของ test)
  2. เพิ่มฟิลด์บังคับ `evidence_sha256` ใน Evidence v1 schema และกำหนดให้ verifier ตรวจว่าไฟล์ที่ `evidence_ref` ชี้อยู่ภายในขอบเขตที่อนุญาต มีอยู่จริง ไม่ว่าง และมี SHA-256 ตรงกับ `evidence_sha256` (หากไม่ตรง/ไม่พบ/ว่าง → exit 2, `INVALID_EVIDENCE`)

#### B2 · Guardrail Bypass ใน Nested Clone `runtime/webapp/` (Test Oracle Lock ไม่ทำงาน)
- **ตำแหน่ง:** [PLAN-012 L40–L44](plan-012-runtime-pilot-and-project-pack-binding.md#L40-L44) · หลักฐานโค้ด [guard.py L79–L146](../../scripts/sdlc_guard/guard.py#L79-L146)
- **ปัญหา:** `dev-coding-agent` ใช้ `test_code_mode: "tracked"` โดย `git_is_tracked(repo_root)` รัน `git -C <FRAMEWORK_ROOT> ls-files -z` เมื่อ `runtime/webapp/` ถูก ignore ด้วย `/runtime/` ใน `.gitignore` ของ framework repo ไฟล์ `runtime/webapp/tests/test_landing.py` จะไม่ปรากฏใน `ls-files` ของ framework เลย ทำให้ `dev-coding-agent` แก้ไฟล์ test ที่ commit แล้วใน repo ลูกได้โดยไม่ถูก `guard.py` บล็อก และ `.githooks/pre-commit` ของ framework ก็ไม่ทำงานใน repo ลูก
- **สิ่งที่ต้องแก้ในแผน:** ระบุ **Guard Boundary Contract** ให้ชัดเจนก่อน Gate 2 อย่างใดอย่างหนึ่ง:
  - **(ก)** ประกาศเป็น Known Limitation ของ Wave 2 อย่างชัดแจ้งว่า nested checkout `runtime/webapp/` ไม่อยู่ใต้ test-oracle lock ของ framework guard (และให้ Human ตรวจ diff ของ repo ลูกเป็นตัวคุม), **หรือ**
  - **(ข)** เพิ่มงานในสเปกให้ `guard.py` ตรวจ `git ls-files` จาก git root ของไฟล์เป้าหมายเมื่ออยู่ใต้ nested repo

#### B3 · Worktree & Baseline Drift (ร่างแผนวางอยู่ใน Worktree ของ PLAN-010 ที่ Merge แล้ว)
- **ตำแหน่ง:** [PLAN-012 L8](plan-012-runtime-pilot-and-project-pack-binding.md#L8), [L16](plan-012-runtime-pilot-and-project-pack-binding.md#L16)
- **ปัญหา:** ไฟล์นี้นอน untracked อยู่ใน `.worktrees/PLAN-010` (`HEAD` `e506066`, branch `docs/PLAN-010-workspace-and-runtime-architecture` ซึ่ง merge เข้า `origin/main` ไปแล้วที่ PR #18 `9c801eb`) ขณะที่ `baseline` ใน frontmatter ระบุ `9c801eb` และ local `main` ยังอยู่ที่ `3f082dc`
- **สิ่งที่ต้องแก้ในแผน:** ระบุให้ชัดว่าจะ sync `main` ให้ตรง `origin/main` (`9c801eb`) แล้วสร้าง worktree/branch ใหม่ (`.worktrees/PLAN-012`, เช่น `feat/PLAN-012-...`) สำหรับ commit แผนและ implement ไม่ทำงานต่อบน branch ของ `PLAN-010`

---

### Majors (ควรแก้ก่อนอนุมัติ Gate 2)

#### M1 · `runtime/` (gitignored) vs `runtimes/` (tracked) ชื่อชนกันด้วยตัว `s` ตัวเดียว
- **ตำแหน่ง:** [PLAN-012 L44–L45](plan-012-runtime-pilot-and-project-pack-binding.md#L44-L45)
- **ปัญหา:** โฟลเดอร์ระดับ root สองตัวที่ต่างกันแค่ตัว `s` ตัวเดียว โดยตัวหนึ่ง gitignored และอีกตัว git-tracked เป็น cognitive footgun สูงสำหรับทั้งมนุษย์และ AI ทั้งที่ repo มี convention ชัดอยู่แล้วว่า **dot-prefix = local gitignored** (`.sdlc/`, `.worktrees/`, `.obsidian/`)
- **สิ่งที่ต้องแก้ในแผน:** เสนอเปลี่ยน local ignored checkout path เป็น `.runtimes/<app>/` หรือ `.sdlc/checkouts/<app>/` (หาก Human ยืนยันคง `runtime/` ไว้จริง ให้ย้าย tracked registry ไปชื่อที่ไม่ซ้ำ เช่น `registry/runtimes.json` หรือระบุเหตุผลและมาตรการป้องกันการวางไฟล์ผิดที่)

#### M2 · Scope Coupling: Increment 1 (Runtime Pilot) กับ Increment 2 (G8) ไม่เชื่อมกันแต่ถูกมัดไว้ในแผนเดียว
- **ตำแหน่ง:** [PLAN-012 L34–L36](plan-012-runtime-pilot-and-project-pack-binding.md#L34-L36), [L62–L97](plan-012-runtime-pilot-and-project-pack-binding.md#L62-L97)
- **ปัญหา:** Increment 1 กับ Increment 2 ไม่เรียกโค้ดหากันเลย (G8 ใช้ EBMC fixture แยกและ dry run) การมัดรวมกันทำให้ diff แตะ 11+ ไฟล์ (รวม protected contract) และหาก Increment 1 ติดปัญหา Windows/protected path งานแก้ bug G8 จะถูกบล็อกไปด้วย
- **สิ่งที่ต้องแก้ในแผน:** แยกส่งเป็น **2 PR อิสระ** (แนะนำส่ง **G8 Binding** ก่อนเพราะ 0 protected paths แล้วตามด้วย **Runtime Verifier & Pilot**) หรือระบุเงื่อนไขการแตก PR ชัดเจนในแผน

#### M3 · G8 Spec ขาดรายละเอียด Code Contract 5 จุด
- **ตำแหน่ง:** [PLAN-012 L85–L96](plan-012-runtime-pilot-and-project-pack-binding.md#L85-L96) · หลักฐาน [loader.py](../../orchestrator/core/loader.py#L98-L152), [handlers.py](../../orchestrator/api/handlers.py#L46-L57), [handlers.py L168–L181](../../orchestrator/api/handlers.py#L168-L181), [main.py L73–L78](../../orchestrator/api/main.py#L73-L78), [main.py L127–L150](../../orchestrator/api/main.py#L127-L150)
- **ปัญหาและสิ่งที่ต้องระบุเพิ่มในแผน:**
  1. **Pack Manifest File & Dual-Truth:** ปัจจุบัน `examples/project-packs/ebmc/` ไม่มีไฟล์ manifest — ต้องระบุชื่อไฟล์ (เช่น `pack.json`), schema, และระบุชะตากรรมของ `agents/ebmc-function-test-agent.md` (`extends:`) เพื่อไม่ให้เกิด dual-truth
  2. **Digest Canonicalization (Cross-OS):** ระบุ algorithm (`sha256`), ลำดับการเรียงไฟล์ และ **normalize `\r\n` → `\n`** ก่อน hash เพื่อให้ digest บน Windows CI ตรงกับ macOS/Linux
  3. **`_serialize_state()` / `GET /runs/{run_id}`:** ระบุว่าจะคืนฟิลด์ `project_pack` และ `project_pack_digest` ใน response หรือไม่ (ควรคืนเพื่อให้ reviewer/client ตรวจจาก API ได้)
  4. **`GET /agents?project_pack=...` (`main.py:73-78`):** ระบุว่า `list_agents()` ต้องรวม bound pack skills ใน `skills` ของ role ด้วยหรือไม่ และต้องจับ `ValueError` (จาก slug validation) คืน **HTTP 400** (ปัจจุบันจับแค่ `FileNotFoundError` → invalid slug จะเป็น HTTP 500)
  5. **`POST /runs/{run_id}/approve` (`main.py:141-150`):** บังคับให้ `approve_run_gate` แปลงกรณี pack หาย (`FileNotFoundError`) เป็น `GateConflictError` (HTTP 409) เพื่อไม่ให้ FastAPI คืน HTTP 500

#### M4 · Windows CI & Cross-Platform `file://` URI / Git Flags ยังไม่ระบุชัด
- **ตำแหน่ง:** [PLAN-012 L75–L76](plan-012-runtime-pilot-and-project-pack-binding.md#L75-L76)
- **ปัญหา:** CI รัน 6 jobs รวม Windows และ path บนเครื่องมีช่องว่าง (`GitHub Code/AI Agent Framework`)
  - `urlparse("file:///C:/...").path` บน Windows มี `/` นำหน้า drive letter ต้องแปลงด้วย `urllib.request.url2pathname()` + percent-unquote (`%20`)
  - ต้อง `Path.resolve()` ทั้ง `git top-level`, `--checkout`, `origin`, และ `--local-origin-root` เพื่อป้องกัน macOS `/var` → `/private/var` และ Windows case/8.3 path mismatch
  - ระบุ exact read-only Git flags ที่ใช้ได้ข้าม OS (เช่น env `GIT_OPTIONAL_LOCKS=0` + `-c core.fsmonitor=false -c core.untrackedCache=false` และห้ามใช้ `/dev/null` บน Windows)

#### M5 · Hidden Effort Bomb ของ Work Item (`INT-xxx`) และ `validate-contracts.py`
- **ตำแหน่ง:** [PLAN-012 L54](plan-012-runtime-pilot-and-project-pack-binding.md#L54), [L74](plan-012-runtime-pilot-and-project-pack-binding.md#L74), [L111](plan-012-runtime-pilot-and-project-pack-binding.md#L111) · หลักฐาน [validate-contracts.py L111–L131](../../scripts/validate-contracts.py#L111-L131)
- **ปัญหา:**
  1. `validate_work_item.py` บังคับ artifacts ครบชุด (`intent.md`, `spec.md`, 13-section `test-report.md`, `plan.md`, `tasks.json` ที่ URD↔FS↔TC↔TASK 100%) และ `INT-001` เป็นเรื่องอื่น — หากผูก pilot กับ `INT-002` แปลว่า Increment 3 ต้องสร้าง `work/INT-002/` ครบ 8 ไฟล์ + อัปเดต `work/index.yaml` ซึ่งยังไม่ได้แสดงในรายการ Files/Effort ของแผน
  2. `validate-contracts.py --check-defaults` ทำแค่ `json.loads()` บน `docs/contracts/*.json` ไม่ได้ validate `runtimes/registry.json` หรือ evidence sample กับ schema — ควรระบุว่า verifier tests เองเป็นผู้ตรวจ schema หรือจะเพิ่ม check เข้า `validate-contracts.py`

---

### Minors (ปรับเพื่อความชัดเจน)

#### m1 · `orchestrator/Dockerfile` ไม่ได้ `COPY runtimes/`
- **หลักฐาน:** [Dockerfile L16](../../orchestrator/Dockerfile#L16)
- **ข้อเสนอ:** ระบุให้ชัดว่า `verify-runtime-evidence` เป็น host-only CLI ใน Wave 2 (เพราะต้องอ่าน local Git checkout บนเครื่อง host) จึงไม่ต้องแก้ `Dockerfile` รอบนี้

#### m2 · ระบุป้าย "Plumbing Pilot" และ TDD Order สำหรับ Target Repo
- **ตำแหน่ง:** [PLAN-012 L47](plan-012-runtime-pilot-and-project-pack-binding.md#L47), [L100](plan-012-runtime-pilot-and-project-pack-binding.md#L100)
- **ข้อเสนอ:** ย้ำในแผนว่า landing page `index.html` + 3-assert smoke test เป็น **Plumbing Pilot** (ยังไม่ครอบคลุม build/lint/deps) และใน Increment 3 ให้เพิ่ม `test_landing.py` (failing first) ก่อนเพิ่ม `index.html` ให้สอดคล้องกับหลัก Test-First ใน `AGENTS.md §4`

---

## Council Pressure-Test

- **Contrarian:** แผนสร้างความอุ่นใจปลอม 2 จุด คือ Verifier เชื่อ `exit_code: 0` โดยไม่ตรวจ `evidence_sha256` ของไฟล์ log จริง และ `dev-coding-agent` แก้ test ใน `runtime/webapp/tests/` ทะลุ `guard.py` ได้เพราะ `/runtime/` ถูก gitignore
- **First Principles:** Increment 1 (Runtime Verifier) กับ Increment 2 (G8 Binding) ไม่เชื่อมโค้ดหากันเลย — ไม่มีเหตุผลต้องมัดไว้ใน PR เดียวให้เสี่ยงชนกัน
- **Expansionist:** การเพิ่ม `evidence_sha256` + `pack.json` schema + `.runtimes/` จะทำให้ทั้งสองส่วนต่อยอดไป Option C (orchestrator execution ข้าม repo) และ CI attestation ได้โดยไม่ต้องรื้อ schema ใหม่
- **Executor:** แตกเป็น 2 PR (ส่ง G8 ก่อนด้วย 0 protected paths → แล้วทำ Verifier & Pilot บน worktree `.worktrees/PLAN-012` จาก `origin/main` `9c801eb`) จะลดความเสี่ยงและส่งมอบได้เร็วกว่ามาก
- **Outsider:** `runtime/` (gitignored) ข้าง `runtimes/` (tracked) ที่ root และไฟล์ `plan-012` ที่วางใน `.worktrees/PLAN-010` จะทำให้คนใหม่และ AI วางไฟล์/เปิด branch ผิดตั้งแต่เริ่มต้น

---

## Required Revisions Before Gate 2 Approval

- [ ] **B1:** เพิ่ม `evidence_sha256` และ file-existence/non-empty/hash verification สำหรับ `evidence_ref` + นิยามขอบเขต verifier ให้ชัดว่าเป็น Provenance & Integrity check
- [ ] **B2:** ระบุ Guard Boundary Contract สำหรับ nested repo (Known Limitation + Human diff review หรือขยาย `guard.py`)
- [ ] **B3:** ย้ายแผนไป worktree/branch ใหม่ `.worktrees/PLAN-012` บนฐาน `origin/main` (`9c801eb`) แยกจาก `.worktrees/PLAN-010`
- [ ] **M1:** แก้ความชนของชื่อ `runtime/` vs `runtimes/` (แนะนำ `.runtimes/` สำหรับ local gitignored checkouts)
- [ ] **M2:** ตัดสินใจแยก PR ระหว่าง **G8 Binding** กับ **Runtime Verifier & Pilot**
- [ ] **M3:** ระบุ `pack.json` schema + จัดการ dual-truth กับ `ebmc-function-test-agent.md`, ระบุ `sha256` + LF normalization, อัปเดต `_serialize_state()`, `GET /agents` (`ValueError -> 400`) และ `POST /approve` (`FileNotFoundError -> 409`)
- [ ] **M4:** ระบุการแปลง `file://` URI บน Windows (`url2pathname` + `%20`), `Path.resolve()`, และ exact cross-OS read-only Git flags (`GIT_OPTIONAL_LOCKS=0`, `-c core.fsmonitor=false`)
- [ ] **M5:** แสดงรายการไฟล์และ effort ของ pilot work item (`work/INT-xxx/` + `work/index.yaml`) ใน Increment 3 ให้ครบ และระบุวิธีตรวจ schema ใน `validate-contracts.py` หรือ test suite
