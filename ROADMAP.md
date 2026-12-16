# AI-Native SDLC Agent Framework — Roadmap (v2)

> **Architecture:** Enterprise-agnostic Canonical Core (`.agents/` + `docs/`) + Thin Multi-Harness Adapters (`.claude/`, `.codex/`, `.agent/`) + Deterministic Cross-Platform Guardrails (`scripts/sdlc_guard/`) + Optional Python Orchestrator
> **Analysis & Rationale:** [Framework Review & Roadmap v2](docs/plans/framework-review-roadmap-v2.md) · [Claude AI-Native SDLC Playbook Analysis](docs/knowledge/benchmarks/claude-ai-native-sdlc-playbook-analysis.md) · [Cross-Platform Plan](docs/plans/cross-platform-harness-plan.md)
> **Last re-baseline:** 2026-11-21 · **Last update:** 2026-12-16 (PLAN-016 merged, PLAN-019 PR 1A/1B merged, PLAN-020 A1 committed)

## สถานะที่ใช้

| สถานะ | ความหมาย |
| :--- | :--- |
| ✅ **Verified** | มี test / CI รันผ่านบน remote แล้ว |
| 🟡 **Implemented** | โค้ดเสร็จและผ่าน test ในเครื่อง แต่ยังไม่ผ่าน CI บน remote หรือยังขาดการยืนยันบางส่วน |
| 🟠 **Scaffolded** | มีไฟล์/โครงแล้ว แต่ยังไม่ได้พิสูจน์ว่าใช้งานได้จริง |
| ⬜ **Missing** | ยังไม่ได้เริ่ม |

> กฎ: ห้ามติ๊ก ✅ ถ้าไม่มีหลักฐาน (CI run, artifact หรือ test output) แนบไว้

---

## Overview

| Phase | Name | สถานะ | Primary Goal | Exit Criteria |
| :--- | :--- | :---: | :--- | :--- |
| P0 | Foundation & Governance | 🟠 | `AGENTS.md`, constitution, routing | มี commit แรก + CI เขียว; ลบโฟลเดอร์ reference ที่ว่าง |
| P1 | Spec-Driven Artifact Spine | 🟠 | Contracts + templates + traceability IDs | validator ครบ 5 artifact (ปัจจุบันครบ 2/5) |
| P2 | Core Agents, Skills & Adapters | 🟠 | Canonical agents/skills + adapters | E2E pilot ผ่าน 3 gates (ย้ายไป P9) |
| P3 | Harness, Hooks & CI Evals | 🟠 | Validators, guard, evals | guard ใช้งานได้จริง (แก้ใน P5); evals ยังไม่ได้รัน agent จริง (ย้ายไป P10) |
| P4 | Python Orchestrator & Stage 6 | 🟠 | Orchestrator + `bands.yaml` | ตอนนี้ dry-run เท่านั้น; ยังไม่อ่าน `bands.yaml`; ข้าม HITL gate ผ่าน API ได้ (แก้ใน P10) |
| **P5** | **Hardening & Cross-Platform Baseline** | 🟡 | ให้ guardrail ใช้งานได้จริงบน Windows / macOS / Linux / WSL | CI matrix เขียวทั้ง 3 OS + ผ่าน checklist ยืนยันบน Windows |
| P6 | Runtime Registry & Work Records | 🟡 | รองรับหลาย runtime + บันทึกการทำงาน | runtime ตัวอย่าง 2 ตัว + work item 1 ชุด ผ่าน validator |
| P7 | Agent Trace & Observability | 🟡 | Trace จากทุก platform | trace จาก Claude + Codex ผ่าน schema validation และอ้างอิง `INT-xxx` ได้ |
| P8 | Multi-Platform Parity | ⬜ | Codex / Antigravity / Gemini เท่าเทียมกัน | มีบันทึกการยืนยันต่อ platform และต่อเวอร์ชัน |
| P9 | Real E2E Pilot | ⬜ | ทำ feature จริงข้าม FE + BE + DB | artifacts + ADR + CHANGELOG + trace ครบ, merge ผ่าน branch protection |
| P10 | Agent Evals & Orchestrator v1 | ⬜ | รัน eval กับ agent จริง + persistent state | eval ≥10 เคสรันตาม schedule; resume หลัง restart ได้; การอนุมัติระบุตัวผู้อนุมัติ |
| P11 | Closed-Loop Ops & Stack Skills | ⬜ | ใช้ bands กับ metric จริง + skills ต่อ stack | breach จริงสร้าง draft intent; skill ใหม่ทุกตัวมี eval |
| P12 | Framework Packaging (optional) | ⬜ | แพ็ก core เป็น package/plugin | runtime repo ภายนอกติดตั้งได้และผ่าน CI |

**ลำดับความสำคัญ:** P5 → P6/P7 (ตอบโจทย์หลัก: หลาย runtime + บันทึกการทำงาน) → P9 (พิสูจน์ทั้งระบบ) → P8/P10/P11

---

## Re-baseline ของ P0–P4 (เดิมติ๊ก `[x]` ทั้งหมด)

| Phase | สิ่งที่มีแล้ว | สิ่งที่ยังไม่ได้พิสูจน์ / ข้อบกพร่อง |
| :--- | :--- | :--- |
| P0 | `AGENTS.md`, `CLAUDE.md`, constitution, bootloader, dynamic routing | repo ยังไม่มี commit → CI ไม่เคยรัน; โฟลเดอร์ `01.`–`09.` ส่วนใหญ่ว่าง |
| P1 | 5 schemas, templates, ID chain `URD→FS→TC→TASK→PR` | มี validator แค่ `tasks.json` และ test report; YAML schema ยังไม่ใช่ JSON Schema จริง |
| P2 | 7 agents, 4 skills, EBMC pack, parity check | ยังไม่มี E2E pilot; agents/skills ยังสั้น (13–32 บรรทัด) |
| P3 | validators, CI, evals 3 เคส | guard เดิมไม่ทำงานใน hook mode (แก้แล้วใน P5); evals ตรวจแค่ sample ที่เขียนไว้ล่วงหน้า |
| P4 | loader, router, pipeline, telemetry, bands | routing ใน doc กับ `router.py` ไม่ตรงกัน; `bands.yaml` ไม่ถูกอ่าน; artifact ไม่ถูกส่งต่อระหว่าง stage; state อยู่ใน memory |

---

## Detailed Phase Breakdown

### P5: Hardening & Cross-Platform Baseline — 🟡 Implemented
- [x] เขียน guard ใหม่เป็น Python (`scripts/sdlc_guard/`) แทน bash: แก้ IFS bug และ path ที่มีช่องว่างทำให้ hook ไม่ทำงาน
- [x] Normalize path ข้าม OS (`C:\`, `\\?\`, UNC, `/c/`, `/mnt/c/`, traversal, symlink, ไม่สนตัวพิมพ์)
- [x] วิเคราะห์คำสั่ง bash / PowerShell / cmd รวมคำสั่งที่ถูก wrap (`powershell -Command`, `-EncodedCommand`, `cmd /c`, `bash -lc`)
- [x] อ่าน role จาก `agent_type`; ล็อก test ที่ commit แล้วสำหรับ dev agent (เช็คกับ git แบบไม่สนตัวพิมพ์); ป้องกัน CI/validator scripts จาก dev agent
- [x] Launchers `scripts/bin/sdlc-hook` (sh) และ `sdlc-hook.cmd` แบบ fail-closed; `.gitattributes` ล็อก line endings
- [x] SessionStart doctor (ตรวจ OS / shell / Python / Git / line endings) + `setup.py` + pre-commit ที่ตรวจ staged diff
- [x] Claude `settings.json` (matcher ครบ, path มี quote) + Codex `.codex/hooks.json` (generated, มี `commandWindows`)
- [x] CI matrix ubuntu / macOS / Windows × Python 3.10 / 3.12 (+ GitLab Windows job แบบเลือกเปิดได้)
- [x] Commit แรก + CI เขียวบน GitHub ทั้ง 6 jobs (ubuntu / macOS / Windows × py3.10 / 3.12) — [run 44866058493](https://github.com/chakrits/ai-agent-framework/actions/runs/44866058493); Windows รัน `.cmd` launcher และ `sh` launcher ผ่าน Git Bash จริง
- [x] แก้ bug ที่พบจาก log ของ Windows CI: `cwd` แบบ relative (`"."`) ถูกแปลงเป็น `/` ทำให้เช็ค protected path พลาด
- [x] Versioning: `version.txt` (SemVer, เริ่ม `0.1.0`) + release-please + `CHANGELOG.md` + commit-msg hook บังคับ Conventional Commits + `LICENSE` (MIT) + `CONTRIBUTING.md` + README badges
- [x] Governance quick fixes: constitution อ้าง `policy.json` แทน `.sdlc` ที่คลุมเครือ, ลบ permission ปลอมใน `settings.json`, อัปเดต PR/MR templates, สแกนเนื้อหา staged diff หา secret ใน pre-commit
- [x] แก้ guard ให้นับ override env var เฉพาะที่มีผลจริง (ไม่นับข้อความใน quote/heredoc) + อัป `actions/checkout@v5`, `setup-python@v6`
- [x] Release แรกและรอบถัดไปผ่าน release-please: `v0.1.0`, `v0.2.0`, `v0.3.0`, `v0.3.1`, `v0.3.2`, `v0.3.3` ([releases](https://github.com/chakrits/ai-agent-framework/releases)); Discussions เปิดแล้ว และ GitHub Actions สร้าง Release PR ได้ (PR #1, #3, #8, #15, #20)
- [x] แก้เทสต์ `test_eval_runner` ที่ fail บน Windows CI มาตั้งแต่ `main` `eca7f22`: fixture ลบ `.git` ที่เป็น read-only ไม่ได้ (`8c4ae79`, PR #4) — CI 6/6 เขียวที่ [run 45005508352](https://github.com/chakrits/ai-agent-framework/actions/runs/45005508352)
- [ ] CI บน GitLab (ยังไม่ได้ผูก remote)
- [x] ตั้ง branch protection บน `main` ด้วย ruleset [`protect-main`](https://github.com/chakrits/ai-agent-framework/rules/27836720) (ยืนยันผ่าน GitHub API เมื่อ 2026-11-27): ห้ามลบและห้าม force push, ต้องเปิด PR (required approvals = 0 เพราะมีผู้ดูแลคนเดียว, ต้อง resolve conversation), merge ได้เฉพาะ merge / rebase, required checks ครบ 6 jobs ของ CI matrix; Repository admin bypass ได้เฉพาะผ่าน PR
  - *ข้อจำกัดที่เหลือ:* admin ยัง merge PR ที่ check ไม่ผ่านได้ (จำเป็นสำหรับ Release PR ที่สร้างด้วย `GITHUB_TOKEN` จึงไม่มี CI รัน — ต้องเปลี่ยนเป็น PAT / GitHub App ก่อนจึงจะเลิก bypass ได้) และยังไม่มี CODEOWNERS
- [ ] ยืนยันบน Windows จริง: Git Bash รับ path `C:\…` ใน `CLAUDE_PROJECT_DIR`, ชื่อ tool PowerShell ของ Claude, Codex `commandWindows` + การ pipe stdin ผ่าน `$input`
- [ ] ให้ `routing.yaml` เป็นแหล่งข้อมูลเดียว — *ความคืบหน้า:* PLAN-007 ทำให้ gate model ใน constitution / dynamic-routing / AGENTS.md ตรงกับ `router.py` แล้ว แต่ยังไม่มี `routing.yaml`

### Governance Consistency (PLAN-007) — ✅ Verified
> แผนและผลรีวิว: [plan-007-governance-consistency.md](docs/plans/plan-007-governance-consistency.md) · [plan-007-review.md](docs/plans/plan-007-review.md) · merge [PR #4](https://github.com/chakrits/ai-agent-framework/pull/4) (`d764d5f`) · release `v0.3.0`
- [x] Gate model เดียวทั้งระบบ (Plan Checkpoint / Gate 1 Intent / Gate 2 Spec / Gate 3 Merge) + ตาราง Risk → Tier ที่เดียวใน constitution; routing, bootloader, AGENTS.md, workflows และ README ตรงกัน
- [x] ที่วาง artifact ตายตัว (`work/<INT-xxx>/`, `docs/plans/`, `docs/handoff/`, `.sdlc/`) + ย้าย `plan.md` ที่ root ไป `docs/plans/plan-005-trace-v1-1.md`
- [x] ELI10 Change Digest + `validate_work_item.py --require-digest` / `--digest-file` (เทสต์ 16 ข้อ)
- [x] ที่เก็บ ADR (`docs/adr/` + template), skill `council-pressure-test`, reviewer อ่าน diff ก่อน digest
- [x] Independent review 3 รอบ (สุดท้าย `approved`) + CI 6/6 เขียวที่ head สุดท้าย
- [ ] ให้ CI / git hook เรียก digest validator — *ความคืบหน้า:* PLAN-009 ให้ CI ตรวจรูปแบบ digest ที่มีอยู่แล้ว ยังไม่บังคับว่าต้องมี digest และ git hook ยังไม่เรียก (แตะ protected path)

### Prompt Consistency & Standard-Tier Records (PLAN-008) — ✅ Verified
> แผนและผลรีวิว: [plan-008-prompt-consistency.md](docs/plans/plan-008-prompt-consistency.md) · [plan-008-review.md](docs/plans/plan-008-review.md) · merge [PR #7](https://github.com/chakrits/ai-agent-framework/pull/7) (`e1d439d`) · release [`v0.3.1`](https://github.com/chakrits/ai-agent-framework/releases/tag/v0.3.1) ([PR #8](https://github.com/chakrits/ai-agent-framework/pull/8), `5c50e1e`)
- [x] แก้ role prompt / skill / workflow ให้ตรงกับ route และ contract
- [x] งาน Standard ที่ไม่มี work item บันทึก `## Plan Checkpoint` / `## Verification` / `## Review` ใน PR/MR (constitution, contracts, templates)
- [x] High-risk bug fix ต้องมีตาราง traceability จาก Fast-Track Spec ไป regression test
- [x] Independent review 3 รอบ (สุดท้าย `approved_for_human_gate`) + CI 6/6 เขียวที่ head สุดท้าย ([run 45957484815](https://github.com/chakrits/ai-agent-framework/actions/runs/45957484815))
- [ ] ยืนยันด้วย live eval ว่า agent ทำตามกติกาใหม่ (ปัจจุบันมีแค่ contract eval)
- [x] ให้ CI ติดตั้ง FastAPI เพื่อรัน HTTP endpoint test ที่ถูกข้าม (PLAN-009, [run 45984856538](https://github.com/chakrits/ai-agent-framework/actions/runs/45984856538))
- [ ] Follow-up G2–G10, G12 และข้อจำกัดใน §8.4 ของแผน (G11 แก้บางส่วนใน PLAN-009)

### Trace Export Scrub & CI Evidence (PLAN-009) — 🟡 Implemented
> แผนและผลรีวิว: [plan-009-ci-evidence-and-trace-scrub.md](docs/plans/plan-009-ci-evidence-and-trace-scrub.md) · [plan-009-review.md](docs/plans/plan-009-review.md) · merge [PR #14](https://github.com/chakrits/ai-agent-framework/pull/14) (`0553126`) · release [`v0.3.2`](https://github.com/chakrits/ai-agent-framework/releases/tag/v0.3.2) ([PR #15](https://github.com/chakrits/ai-agent-framework/pull/15), `1654475`)
- [x] trace export แทน path ก่อนตัดข้อความ (G11 กรณีตัดกลาง path)
- [x] CI ตรวจรูปแบบ Change Digest และรัน FastAPI endpoint test โดย fail เมื่อ test ไม่ได้รัน — CI 6/6 เขียว ([run 45984856538](https://github.com/chakrits/ai-agent-framework/actions/runs/45984856538))
- [ ] Independent review ผ่าน: รอบเดียวได้ `changes_requested` ก่อน merge และการแก้ `5662ae3` ยังไม่ได้รีวิวซ้ำ
- [ ] M1: path / ชื่อผู้ใช้ยังหลุดใน trace export ได้ในรูปอื่น (รวม m2) — อ่านไฟล์ก่อน commit
- [ ] m4, m6, m7 และเปลี่ยน `httpx` เป็น `httpx2` ตามคำเตือนใน CI

### Guard Import Isolation (PLAN-011) — 🟡 Implemented
> แผนและผลรีวิว: [plan-011-import-isolation.md](docs/plans/plan-011-import-isolation.md) · [plan-011-review.md](docs/plans/plan-011-review.md) · merge [PR #19](https://github.com/chakrits/ai-agent-framework/pull/19) (`a090409`) · release [`v0.3.3`](https://github.com/chakrits/ai-agent-framework/releases/tag/v0.3.3) ([PR #20](https://github.com/chakrits/ai-agent-framework/pull/20), `e3e2a92`)
- [x] Entry point ของ guard, validator และ eval แยกเส้นทาง import ของตัวเอง และ launcher ใช้ `-I` (SEC-B1) — CI 6/6 เขียวรวม Windows ([run 46013912563](https://github.com/chakrits/ai-agent-framework/actions/runs/46013912563)), ผู้รีวิวทดลองถอยกลับจุดโหลดทั้ง 7 จุดแล้ว test fail ครบ
- [x] Hook บล็อกเมื่อโหลด guard ไม่สำเร็จ (Amendment A1)
- [x] ผู้อนุมัติยืนยันการรับความเสี่ยงตามรหัสข้อในตารางของ review record (2026-12-04 หลัง merge) — การตัดสิน Gate 3 ยัง `Pending`
- [ ] **ข้อระดับ High ที่ยังเปิดอยู่และข้อ Medium ที่ Human รับไว้ชั่วคราว** (รายละเอียดไม่เผยแพร่ ดู review record) แผนติดตามคือ [PLAN-013](docs/plans/plan-013-guard-hardening.md) (merged แล้ว ข้อที่ยังเปิดอยู่ดู §17 Closeout ในไฟล์เดียวกัน)
- [ ] Minor ที่เปิดอยู่ และการตรวจ MAJ-3 บน Windows

### Guard Hardening หลัง PLAN-011 (PLAN-013) — 🟡 Implemented
> [แผน](docs/plans/plan-013-guard-hardening.md) · [ผลรีวิวอิสระ](docs/plans/plan-013-review.md) · [RCA & Postmortem](docs/plans/plan-013-postmortem.md) · [PR #29](https://github.com/chakrits/ai-agent-framework/pull/29) merge ที่ `ecb660c` เมื่อ 2026-12-05 · release [`v0.5.1`](https://github.com/chakrits/ai-agent-framework/releases/tag/v0.5.1) · CI 6/6 เขียวที่ PR head ([run 47530354433](https://github.com/chakrits/ai-agent-framework/actions/runs/47530354433))

- [x] guard ตามการเปลี่ยนไดเรกทอรีก่อนตัดสินว่าเขียน path ไหน, role `main` เขียน protected path ด้วย tool ไม่ได้ (override แยกเป็น `SDLC_ALLOW_PROTECTED_TOOLS`), โหลด package ของ guard จาก source เท่านั้น, allow list แคบลง, `sdlc-hook.cmd` ไม่หยิบไฟล์ในไดเรกทอรีปัจจุบัน, `scripts/*.py` อยู่ใน CI-gate ของ dev (BLK-1, MAJ-1, MAJ-3, allow list, SEC-M4) พร้อม [threat model](docs/guides/guard-threat-model.md)
- [x] W5 ยืนยันบน Windows runner จริง (test `TestLauncherCmdBehaviour` รันและผ่านบน Windows py3.10 และ py3.12) และชุด test 341 ตัวผ่านบน Linux, macOS, Windows
- [x] เครื่องมือตรวจ: `scripts/guard_diff_fuzz.py` (เทียบ guard กับ git ref ใดก็ได้) และ `tests/test_guard_properties.py` (ผลของ `analyze` ต้องเป็น superset ของการอ่านแบบเดิม)
- [ ] Gate 3: ตารางใน review record ยัง `Pending` และ verdict ของผู้ตรวจอิสระรอบ 6 เป็น `changes_requested` / `blocked_security` (Human ยอมรับความเสี่ยงที่เปิดอยู่ตาม [plan §16](docs/plans/plan-013-guard-hardening.md))
- [ ] **ข้อ High ที่ยังเปิดอยู่** (รายละเอียดไม่เผยแพร่): ~~`cd` ต่อกันทำให้ guard ช้าเกิน timeout ของ hook (S6-03)~~ ปิดโดย [PLAN-016](docs/plans/plan-016-guard-high-followup.md) (A4, A6), wrapper `bash -c` ที่ขึ้นต้นคำสั่งทำให้ส่วนที่ตามมาไม่ถูกวิเคราะห์ (S6-02, มีก่อน PLAN-013), การแก้ comment handling ปิดไม่หมด (S6-01) ยังไม่ได้เปิดแผนติดตาม (รายการที่ยังเปิดหลัง PLAN-016 ดูหัวข้อ PLAN-016)
- [ ] Medium / Minor ที่เปิดอยู่ และการเทียบกับ shell จริง (bash, zsh, pwsh, cmd)

### Guard Hardening Follow-up (PLAN-016) — 🟡 Implemented

> [แผน](docs/plans/plan-016-guard-high-followup.md) · [handoff](docs/handoff/plan-016-handoff.md) · [Change Digest](docs/handoff/2026-12-15-plan-016-guard-hardening-followup-digest.md) · [postmortem](docs/handoff/2026-12-15-plan-016-postmortem.md) · [PR #52](https://github.com/chakrits/ai-agent-framework/pull/52) merge ที่ `83f79f6` เมื่อ 2026-12-16 · CI 6/6 เขียว (Ran 498 tests) · อยู่ใน release PR [#54](https://github.com/chakrits/ai-agent-framework/pull/54) (0.9.0) ยังไม่ release

- [x] guard คืนผล deny ให้ host ก่อน deadline ของ host สำหรับทุก input ที่รับ โดยไม่มี deny ที่กลายเป็น allow (C1): จำกัดขนาด input (A1), deadline supervisor 12 วินาที (A6), จัดการ path ยาวและมีบรรทัดใหม่ (A7, A9), จำกัด memory ของ redaction และตัด trace (A8), ไม่ล้มเมื่อ OS แก้ path ไม่ได้ (A10)
- [x] ข้อ High S6-03 และ R1, R3, R5–R9 ปิดตามผลรีวิว; ไม่ได้ผลลัพธ์ที่ใช้งานได้จากกระบวนการตรวจ = deny เสมอ แม้เปิด `SDLC_GUARD_FAIL_OPEN=1` (การตัดสินใจ F4)
- [x] ตรวจความ monotonic เทียบ baseline: P0 76 กรณีตรงกัน, `guard_diff_fuzz.py` seed 7/17/27 ไม่มี deny ที่กลายเป็น allow
- [ ] **ข้อที่ Human รับไว้ตอน Gate 3** (ดู Change Digest §5): R-M1r, R-M2r, G-M1r, ข้อจำกัดของ trace lock และ timing, การอ่าน payload ที่อยู่นอก deadline
- [ ] ยังไม่ได้วัด: การจบ process tree บน Windows (`taskkill`) และพฤติกรรม timeout จริงของ Codex กับ Antigravity (นับเป็น fail-open ไว้ก่อน)
- [ ] High ที่ยังเปิดและไม่อยู่ในขอบเขต: S6-01, S6-01b, M6-1 ยังไม่มีแผนติดตาม (S6-02 และ R5-M4 ดู PLAN-020)
- [ ] เสนอแผนแยกสำหรับ R-M2r และ G-M1r (ยังไม่เริ่ม)

### Governance Continuity (PLAN-014) — 🟡 Implemented

> [แผนและหลักฐาน live](docs/plans/plan-014-governance-continuity.md) · [PR #23](https://github.com/chakrits/ai-agent-framework/pull/23) merge ที่ `74cd613` · [CI 6/6](https://github.com/chakrits/ai-agent-framework/actions/runs/47373337030)

- [x] Codex ผูก trace กับ Git checkout ของ Work Item ได้ ทดสอบ pilot จริงหลัง resume และ manual compaction แล้ว ทั้งสองรอบกรอง checkout ควบคุมออกจาก summary และ export
- [x] Orchestrator หยุด Standard route ที่ Plan Checkpoint ก่อน authoring รักษา project pack เดิมหลังอนุมัติ และใช้ full review สำหรับ docs/tests ความเสี่ยงสูง
- [ ] เก็บ trace summary ของ INT เฉพาะ PLAN-014 และยืนยันการส่งคำเตือนหลัง compaction บน Codex Desktop ตาม [issue #22](https://github.com/chakrits/ai-agent-framework/issues/22)

### State-Driven ADLC Kernel & Continuity (PLAN-015) — ✅ Verified

> [แผนและสเปก](docs/plans/plan-015-state-driven-adlc-kernel.md) · [ผลรีวิวอิสระ REV-015](docs/plans/plan-015-review.md) · [RCA & Postmortem](docs/handoff/2026-12-05-plan-015-postmortem.md) · [PR #27](https://github.com/chakrits/ai-agent-framework/pull/27) merge ที่ `cc90a43` · [CI 6/6](https://github.com/chakrits/ai-agent-framework/actions/runs/47528541205)

- [x] **Wave 1 (`P0`):** รองรับ Antigravity 2.0 tools (`write_file`, `edit_file`, `read_file`) + `SessionStart` `injectSteps`, เพิ่ม `write_allow_globs` 6 specialist roles, `doctor.py` `workspace_sync`, และรองรับ `PLAN-xxx` ใน `scripts/worktree.py`
- [x] **Wave 2 (`P1`):** เพิ่ม `.sdlc/active-route.json` (`active-route.schema.json`, human-TTY `scripts/sdlc_route.py` ใช้ Win32 `GetConsoleMode` ป้องกัน `NUL`/`DEVNULL` bypass บน Windows), `sdlc_hook.py context-sync` ฉีด `[sdlc-state]` capsule ข้าม `/compact` และ model switch, Stage-Aware `PreToolUse` gate, และ `PLAN-xxx` trace binding/schema parity
- [x] **Wave 3 (`P2`):** ปรับ `AGENTS.md` เป็น 1-Hop Kernel (`92` บรรทัด ≤ `250`), เพิ่มกฎ `RCA → Solution → Postmortem`, และเพิ่ม `scripts/validate-pr-governance.py` บังคับ Change Digest ใน CI สำหรับ High-Risk / Framework PRs (CI matrix 6/6 ผ่านรวม `windows-latest`)

### Enforced Governance & Telemetry (PLAN-018) — 🟡 Implemented (I1, I0)

> [แผนแม่และ closeout](docs/plans/plan-018-enforced-governance-telemetry-personas.md) · [ผลรีวิว I1](docs/plans/plan-018-i1-implementation-review.md) · [PR #38](https://github.com/chakrits/ai-agent-framework/pull/38) merge ที่ `3efb9a0` เมื่อ 2026-12-13

- [x] I1: บันทึก warning ของการเขียนนอก route ลง trace และนับใน `summary`/`export` โดยไม่เปลี่ยนการตัดสินของ guard (Gate 3 อนุมัติเฉพาะ I1)
- [x] [I0](docs/plans/plan-018-i0-plan-quality.md) เพิ่มเทมเพลตและตรวจโครงสร้าง W1–W4 สำหรับแผน Framework ที่เข้าเกณฑ์ ผู้ตรวจอิสระยังต้องตรวจผล mutation และหลักฐาน Gate 2 ([#41](https://github.com/chakrits/ai-agent-framework/pull/41), [#42](https://github.com/chakrits/ai-agent-framework/pull/42))
- [ ] packet ที่เหลือ (I1b ถึง I9) และ decision record DR-1 ถึง DR-6 ยังไม่ได้เสนอ
- [ ] ข้อที่ยังเปิดของ I1: test gap (R2-3, R2-4, R3-1) และ redaction ของ URL password ใน trace (ดู Closeout)

### Wrapper Inspection (PLAN-020) — 🟡 Implemented (รอ CI และ Gate 3)

> [แผน](docs/plans/plan-020-wrapper-inspection.md) · [Change Digest](docs/handoff/plan-020-digest.md) · Gate 2 อนุมัติ 2026-12-16 · A1 commit `de58a70` บน PR [#58](https://github.com/chakrits/ai-agent-framework/pull/58)

- [x] guard อ่านทุกข้อความที่ wrapper ส่งให้ shell (ส่วนที่ตามหลัง wrapper หน้าสุด และ wrapper ที่ไม่ได้อยู่หน้าสุด) ลึก 3 ชั้นและไม่เกิน 16 ข้อความ โดยไม่มี deny ที่กลายเป็น allow (S6-02, R5-M4); ชุดทดสอบ 546 ผ่านในเครื่อง รีวิวอิสระรอบ 1 แล้ว
- [ ] CI บน 3 OS × Python 3.10/3.12 ยังไม่ได้รัน; Windows และ shell จริงยังไม่ได้วัด
- [ ] **Residual ที่ Human รับไว้** (ดู amendment ในแผน): รูปแบบ argument และชื่อ shell ของ wrapper ที่ยังไม่รู้จัก (F1, F3), คำสั่งใต้ keyword ของ shell (F2, มีมาก่อนและควรมีแผนแยก), คำสั่งนำหน้าที่มี option (F4), false denial ของคำสั่งทั่วไปบางรูปแบบ (m1)

### Governance Evidence (PLAN-019) — 🟠 In progress

> [แผน](docs/plans/plan-019-governance-evidence.md) · [PR 1A digest](docs/handoff/plan-019-pr1a-digest.md) · [PR 1B digest](docs/handoff/plan-019-pr1b-digest.md) · [PR #53](https://github.com/chakrits/ai-agent-framework/pull/53) (1A) และ [PR #55](https://github.com/chakrits/ai-agent-framework/pull/55) (1B) merge แล้ว

- [x] PR 1A: document snapshots; PR 1B: route journal และ Gate History ในเครื่อง พร้อม CLI เดิม
- [ ] PR 1C (SessionStart retention) และส่วน audit ของ E1 ตามแผน ยังไม่เสร็จ
- [ ] ตัวแผนยังระบุ `status: draft_pending_gate_2` ทั้งที่ PR ถูก merge แล้ว ต้องให้เจ้าของแผนยืนยันสถานะ Gate 2 และปรับให้ตรงกัน

### Validator Alignment (PLAN-017) — ✅ Verified

> [แผนและ closeout](docs/plans/plan-017-int-001-a1-alignment.md) · [ผลรีวิว](docs/plans/plan-017-review.md) · [PR #45](https://github.com/chakrits/ai-agent-framework/pull/45), [#47](https://github.com/chakrits/ai-agent-framework/pull/47)–[#50](https://github.com/chakrits/ai-agent-framework/pull/50) · release [`v0.8.1`](https://github.com/chakrits/ai-agent-framework/releases/tag/v0.8.1)

- [x] ตัวตรวจ report contract และ work item ใช้ตัวอ่าน Markdown เดียวกัน หลักฐานกำกวมต้องไม่ผ่าน (A2 และ Addendum 1) CI 6/6 ผ่านบน PR ทั้งห้า
- [ ] `INT-001` ยังคง `blocked_security` จนกว่าจะจัดการข้อค้างของรอบ 8 และตรวจอิสระรอบ 9
- [ ] ข้อที่เลื่อนออกไป: ความหมายคอลัมน์ Section 8 (`m-03`), input JSON/task ผิดรูป (`m-05`)

### P6: Runtime Registry & Work Records — 🟡 Implemented in part
- [x] Pilot registry `registry/runtimes.json` และ Runtime Verifier สำหรับ checkout แยกใน `runtimes/<app>/` ตรวจหลักฐานจริงกับ INT-002 แล้ว [PLAN-012 closeout](docs/plans/plan-012-runtime-pilot-and-project-pack-binding.md#8-closeout) · [PR #33](https://github.com/chakrits/ai-agent-framework/pull/33)
- [ ] Runtime metadata สำหรับ stack FE/BE/DB/Redis/API, คำสั่ง build/test/lint/run, env, ports และ health
- [ ] `AGENTS.md` แยกต่อ runtime (ไฟล์ที่ใกล้ที่สุดมีผล) + `STATUS.md` + `CHANGELOG.md` + ADR — *ความคืบหน้า:* ที่เก็บ ADR อยู่ที่ `docs/adr/` แล้ว (PLAN-007) และมี [AGENTS.template.md](docs/templates/AGENTS.template.md) สำหรับ repo ปลายทาง
- [ ] `work/INT-xxx/` เก็บ intent / spec / plan / tasks / test-report / REVIEW + `log.md` และ `work/index.yaml` — *ความคืบหน้า:* ลงทะเบียน INT-001 และ INT-002 แล้ว พร้อม Change Digest และ trace summary; ยังไม่มี `log.md`
- [ ] Validators: `validate-runtimes`, validator ของ intent / spec / review + แปลง contracts เป็น JSON Schema จริง

### P7: Agent Trace & Observability — ⬜
- [x] Trace schema [`trace-event.schema.json`](docs/contracts/trace-event.schema.json) (operation ตาม OTel GenAI: `invoke_agent`, `execute_tool`) + `work_item`
- [x] เขียน trace จาก hooks ของ Claude (SessionStart/End, UserPromptSubmit, Pre/PostToolUse, PostToolUseFailure, SubagentStart/Stop, Stop) และ Codex (`.codex/hooks.json` generated); เก็บใน `.sdlc/traces/` (local, redact secret, ตัด output, retention 30 วัน, lock ข้าม OS)
- [x] CLI `scripts/sdlc_trace.py` (`list` / `show` / `summary` / `export`) — ยืนยันกับ event จริงของ Claude Code และตรวจการผูก checkout กับ summary/export ของ Codex ใน [PLAN-014 live pilot](docs/plans/plan-014-governance-continuity.md#live-codex-evidence--2026-12-04-07)
- [x] Trace v1.1: field `model` / `effort` (+ที่มา), เวลาท้องถิ่นพร้อม offset (UTC+7 ตามเครื่อง, `SDLC_TRACE_TZ=utc` ได้), `prompt_id` / `turn_id` / `permission_mode`, event เพิ่ม (PermissionRequest/Denied, ConfigChange, InstructionsLoaded, StopFailure, PostModelSwitch, Compact, Notification, Task; Codex: PostModelRequest + token_usage, Interrupt) และ Tier 2 แบบ opt-in
- [x] ควบคุม level: `off|info|debug` ผ่าน env > `.sdlc/trace.json`; agent ขอ `debug --for <=120m` ได้, การปิด/ถาวร/unset เป็น human-only (TTY + guard) และบันทึก `TraceConfigChange`
- [x] คู่มือ [agent-trace-manual.md](docs/guides/agent-trace-manual.md), [monitoring guide](docs/guides/agent-trace-monitoring.md) + ตัวอย่าง Alloy/Filebeat/OTel Collector/OpenSearch template (**ยังไม่ได้ทดสอบกับ stack จริง**), skill `agent-trace`
- [ ] ให้ orchestrator `TelemetryTracker` ใช้ schema เดียวกัน + `runtime` field (หลัง P6)
- [ ] ส่งออก OTel (optional) + บันทึก rule ID ของ guard (หลังทำ rule registry; PLAN-018 I2a ซึ่งยังไม่ได้เสนอและพร้อมเริ่มหลัง PLAN-016 merge)

### P8: Multi-Platform Parity — ⬜
- [ ] ตรวจ Antigravity ว่าอ่าน `.agents/` (rules / skills / workflows) ได้เองหรือไม่ → ลด mirror `.agent/`
- [ ] `GEMINI.md` pointer + capability matrix ที่ทดสอบจริงต่อ platform และเวอร์ชัน

### P9: Real E2E Pilot — ⬜
- [ ] Feature จริงข้าม 2 runtime (FE + BE + DB migration) ผ่าน 3 HITL gates ด้วย agent จริง

### P10: Agent Evals & Orchestrator v1 — ⬜
- [ ] แยก evals เป็น contract tests (ของเดิม) และ agent evals (`claude -p` / `codex exec` บน fixtures, กำหนด budget cap)
- [ ] Orchestrator: ปิด `auto_approve_gates` ใน API, บันทึกตัวผู้อนุมัติ, persist state, ส่ง artifact ระหว่าง stage, ใช้ worktree แยกต่อ run
- [ ] `bands.py` อ่าน `bands.yaml` + Western Electric rules

### P11: Closed-Loop Ops & Stack Skills — ⬜
- [ ] ใช้ bands กับ metric จริง (CI failure rate, 5xx, latency) และแปลง incident เป็น eval ถาวร
- [ ] Skills ต่อ stack: API design, DB migration/rollback, Redis caching/keys, frontend

### P12: Framework Packaging (optional) — ⬜
- [ ] แพ็ก core เป็น plugin/package + `framework.lock` สำหรับ runtime repo ที่แยกออกไป

---

## Known Limitations

- Command analysis เป็นแบบ best-effort: script ซ้อนหรือ obfuscation หลบได้ ด่านสุดท้ายคือ pre-commit + CI + branch protection
- กฎ deploy production จับจากข้อความ จึงมี false positive (เช่น `grep "deploy production"`)
- Codex hooks จะยังไม่รันจนกว่าจะ trust ด้วย `/hooks`; Antigravity รองรับ `hooks.json` แบบ synchronous แล้ว (`.agent/hooks.json` generated โดย `sync-adapters.py`) และควรเปิด session ใหม่เพื่อโหลด hook ล่าสุด
- Windows ที่ไม่มี Python 3.10+ จะถูก block ทุก tool call (fail-closed ตามที่ออกแบบ)
