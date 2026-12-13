# Change Digest (Human-Friendly Walkthrough — ELI10)

- **Work Item / Branch:** `PLAN-018 I0` (`codex/plan-018-i0-gate2`)
- **Date (`Asia/Bangkok`):** `2026-12-13 22:50:00 +07`
- **Target Audience:** Human Maintainer / Reviewer / Product Owner

---

## 1. สรุปสั้นๆ แบบเด็ก 10 ขวบเข้าใจได้ (What & Why)
- **ปัญหาก่อนหน้าคืออะไร:** ก่อนหน้านี้ตัวตรวจ PR (`validate-pr-governance.py`) ตรวจเฉพาะ Change Digest เมื่อแก้ไฟล์ระบบ และถ้าเป็น PR ที่แก้เฉพาะเอกสารใน `docs/plans/` ก็จะข้ามไปเลย ทำให้แผน Framework ใหม่ที่ขาดหัวข้อสำคัญ (`W1`–`W4`), ตารางหลักฐาน, หรือ `Monotonicity`/`Shortcut` หลุดผ่าน CI ได้
- **รอบนี้เพิ่ม/แก้ความสามารถอะไรเข้าไป:** เพิ่มเทมเพลตมาตรฐานสำหรับแผน Framework (`docs/templates/framework-plan.template.md`) พร้อมตัวตรวจโครงสร้างอัตโนมัติใน `scripts/validate-pr-governance.py` ทั้งโหมด PR และโหมด `--plan-file` แบบออฟไลน์ โดยล็อกรายชื่อไฟล์แผนเก่าที่ยกเว้นแบบเจาะจงรายไฟล์ (รวมถึง `plan-016` และ `plan-017` ตาม Gate 2) และจำกัดทรัพยากรการอ่าน/แสดงผลเพื่อป้องกันข้อมูลรั่วไหลหรืออ่านไฟล์ใหญ่เกินกำหนด

## 2. รายการไฟล์ที่แก้/สร้าง และเหตุผล (Files Changed)
| ไฟล์ | ทำอะไรกับไฟล์นี้ | เปลี่ยนเพื่อใช้กับงานอะไร |
| :--- | :--- | :--- |
| `docs/templates/framework-plan.template.md` | สร้างเทมเพลตแผน Framework ใหม่ (`W1`–`W4`) | ตอบโจทย์ D1 โดยไม่กระทบ `plan.template.md` ของงาน INT |
| `docs/contracts/README.md` | เพิ่มแถว `4b. Framework Plan` ชี้ไปยังเทมเพลตใหม่ | เชื่อมมาตรฐานแผน Framework เข้ากับสารบัญสัญญาของระบบ |
| `docs/templates/change-digest.template.md` | เพิ่มตาราง Condition-to-Evidence ใต้หัวข้อ 5 | รองรับการจับคู่เงื่อนไข Gate 2 กับหลักฐานจริงใน Digest |
| `scripts/validate-pr-governance.py` | เพิ่มตัวตรวจ `W1`–`W4`, ตาราง, `Monotonicity`/`Shortcut`, ขีดจำกัด W3, และ `--plan-file` | บังคับคุณภาพแผน Framework ใน PR และ CLI ตาม D2 และ D3 |
| `tests/test_framework_plan_quality.py` | เพิ่ม unit tests ครอบคลุม C1–C6 และขอบเขต `-1`/`=`/`+1` | พิสูจน์พฤติกรรมบวก/ลบ ขอบเขตหน่วยความจำ และความลับ marker |
| `tests/test_pr_governance.py` | เพิ่ม integration tests (Git rename/copy/delete, symlink, docs-only PR) | พิสูจน์การทำงานร่วมกับ Git history และกฎ Change Digest เดิม |
| `docs/plans/plan-018-i0-plan-quality.md` | บันทึกการอนุมัติ Gate 2 และสถานะหลักฐาน | ปิดรอบแผนงาน I0 |
| `docs/plans/plan-018-enforced-governance-telemetry-personas.md` | อัปเดตสถานะของ I0 ในตารางแม่ | เชื่อมลิงก์จากแผนแม่ไปยังแพ็กเก็ต I0 |
| `docs/plans/plan-018-i0-review.md` | บันทึกผลตรวจอิสระจาก code reviewer และ security auditor | เป็นหลักฐานแยกหน้าที่ `Implementer != Verifier` ก่อน Gate 3 |

## 3. แนวคิดและขั้นตอนการทำงานเบื้องหลัง (How It Works)
1. **แยกเส้นทางจาก Git status:** `_git_changed_files_with_status` อ่านผล `git diff --name-status` เพื่อแยกไฟล์ที่ถูกลบจริง (`D`) ออกจากไฟล์ที่สร้าง/แก้ไข/ย้าย/คัดลอก (`A/M/R/C`) จากนั้นตรวจแผนใน `docs/plans/plan-NNN-*.md` (ยกเว้นไฟล์ `-review.md`, `-review-response.md`, `-postmortem.md` และชุด `LEGACY_EXEMPT_PLANS` แบบเจาะจงรายไฟล์) ก่อนตรวจ Change Digest เพื่อให้ PR เฉพาะเอกสารไม่หลุดการตรวจ
2. **ตรวจโครงสร้างแบบ bounded single-pass:** ตรวจ Path traversal, symlink และอ่านไฟล์ไม่เกิน `262,144 + 1` ไบต์ก่อนถอดรหัส UTF-8, ลบคอมเมนต์/โค้ดบล็อกออก แล้วตรวจหัวข้อ `W1`–`W4`, ตารางทั้ง 4 ชุด (ห้ามช่องว่าง, `TODO`, `TBD`, `N/A` ลอย ๆ, หรือ `\|`), และบรรทัด `Monotonicity:` / `Shortcut:` ภายใต้ `W4`
3. **ป้องกันข้อมูลรั่วและจำกัดผลลัพธ์:** ข้อความแจ้งเตือนแสดงเฉพาะ path, เลขบรรทัด, และ `rule_id` (ไม่พิมพ์เนื้อหาในไฟล์แผน) พร้อมจำกัดไม่เกิน `32` ไฟล์, `20` ข้อความ, และ `256` ไบต์ต่อข้อความ

## 4. ลองใช้งาน / ทดสอบเองได้อย่างไร (Try It Yourself)
```bash
python3 -B scripts/validate-pr-governance.py --plan-file docs/plans/plan-018-i0-plan-quality.md
SDLC_TRACE_LEVEL=off python3 -B -m unittest tests/test_framework_plan_quality.py tests/test_pr_governance.py -v
```

## 5. หลักฐานอ้างอิงที่ตรวจผ่านแล้ว (Verified Evidence)
- **Specs / Review:** `docs/plans/plan-018-i0-plan-quality.md`, `docs/plans/plan-018-i0-review.md` (`approved_for_human_gate`, 0 Blocker / 0 Major)
- **Checks Executed:** รันหลังแก้ไขครั้งสุดท้ายบน worktree `codex/plan-018-i0-gate2`:
  - `python3 -B scripts/validate-pr-governance.py --plan-file docs/plans/plan-018-i0-plan-quality.md` → `PASSED`
  - `SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests` → 394 tests, 390 passed, 4 skipped
  - `SDLC_TRACE_LEVEL=off python3 -B evals/run_evals.py --mode contract` → `PASSED (10/10 cases)`
  - `python3 -B scripts/validate-contracts.py --check-defaults` · `sync-adapters.py --check` · `validate-context-budget.py` · `validate_work_item.py --digest-file docs/handoff/plan-018-i0-digest.md` → `PASSED`
  - **Mutation checks (C1–C6):** ทุก mutation 6/6 รายการทำให้ชุดทดสอบพัง (`KILLED`, exit code 1)
- **Condition-to-Evidence Mapping (Gate 2 / Framework PRs):**

| Condition / Decision | Required Evidence | Observed Result / Ref |
| :--- | :--- | :--- |
| `D1` | เทมเพลตใหม่, negative tests และผลตรวจอิสระ | `docs/templates/framework-plan.template.md`, `tests/test_framework_plan_quality.py`, `docs/plans/plan-018-i0-review.md` |
| `D2` | รายชื่อไฟล์ยกเว้นแบบ exact path (รวม `plan-016`, `plan-017`), ตรวจ PR และ digest | `LEGACY_EXEMPT_PLANS` ใน `scripts/validate-pr-governance.py`, `tests/test_pr_governance.py` |
| `D3` | ตารางขนาด baseline และ boundary tests `-1`/`=`/`+1` พร้อม privacy marker | `36/36` blobs at `v0.7.0`, `MAX_PLAN_FILES=32`, `MAX_PLAN_BYTES=262144`, `I0_PRIVATE_FIXTURE` test |

## 6. ALT2 — ผลทบทวนซ้ำ

แก้ขอบเขตหัวข้อและ Markdown fence แล้ว เก็บหัวข้อครั้งเดียวและจำกัดข้อความตั้งแต่รับเข้า รายละเอียด RCA และผลตรวจอิสระอยู่ใน [Review §5](../plans/plan-018-i0-review.md)
ชุดเฉพาะส่วนผ่าน 19/19 ผู้ตรวจอิสระตรวจโครงสร้างผ่าน 18/18 และการจำกัดข้อความข้ามไฟล์ผ่าน 4/4

| Mutation ในสำเนาชั่วคราว | ผลสุดท้าย |
|---|---|
| C1 นับตัวอย่างใน fence | Killed |
| C2 ยอมให้ขาดตาราง | Killed |
| C3 ยอมให้ขาด Monotonicity | Killed |
| C4 ข้ามการตรวจแผนใน PR | Killed |
| C5 ข้ามการตรวจ digest | Killed |
| C6 เพิ่มเพดานเป็น 262145 bytes | Killed หลังแยกค่าคาดหวังจากโค้ด |

[Trace หลัง Binding](plan-018-i0-trace.md) วันที่ 13 ธันวาคม 2026 เวลา 23:03–23:04 +07 ครอบคลุมการตรวจซ้ำในเครื่อง 1 session รวม 6 events จาก 3 tool calls ไม่มี block, failure หรือ warning ข้อมูลนี้ไม่ครอบคลุมการพัฒนาและรีวิวก่อน Binding ผลทดสอบมาจากการรันจริง เพราะ trace ตัดคำสั่งหลายบรรทัดเหลือเพียงบรรทัดแรก ยังไม่ได้ตรวจ CI ข้ามระบบ Human [อนุมัติ Gate 3 เฉพาะ I0](../plans/plan-018-i0-review.md#6-human-gate-3) แล้ว
