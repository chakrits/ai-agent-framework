# Change Digest — PLAN-018 packet I1 (บันทึกและนับ warning ของการเขียนนอก route) — revision 2 หลังรีวิวอิสระรอบ 1

- **Work Item / Branch:** `PLAN-018` packet `I1` (`docs/PLAN-018-enforced-governance-telemetry-personas`, PR #38)
- **Date (`Asia/Bangkok`):** `2026-12-13 21:25:00 +07`
- **Target Audience:** Human Maintainer / Reviewer

---

## 1. สรุปสั้นๆ แบบเด็ก 10 ขวบเข้าใจได้ (What & Why)
- **ปัญหาก่อนหน้าคืออะไร:** ตัวตรวจ (guard) สร้างคำเตือน "เขียนไฟล์โดยยังไม่มีบัตรสถานะงาน (`active-route.json`)" แล้วทิ้งไป ไม่รู้ว่าเกิดบ่อยแค่ไหน ซึ่งเป็นข้อมูลที่ต้องใช้ก่อนตัดสินใจว่าจะบังคับให้ต้องมีบัตรหรือไม่
- **รอบนี้เพิ่ม/แก้ความสามารถอะไรเข้าไป:** จดคำเตือนลงสมุดบันทึก (trace) ในเครื่อง ไม่เกิน 20 รายการต่อหนึ่งการตัดสิน พร้อมจำนวนจริง และให้ `sdlc_trace.py summary` / `export` นับเป็นตัวเลข
- **สิ่งที่ไม่เปลี่ยน (ตรวจแล้ว):** การอนุญาต/ปฏิเสธทุกกรณี และข้อความ/exit code ที่ hook พิมพ์ในทุก adapter เหมือน baseline ทุกไบต์ **ข้อความ warning ไม่ถูกส่งออกทาง hook** แต่ถูกบันทึกในไฟล์ trace ในเครื่อง ซึ่ง agent อ่านได้เองด้วยเครื่องมืออ่านไฟล์ (จึงไม่ควรอ่านว่า "โมเดลไม่เห็นข้อความนี้เลย") การส่งคำเตือนเข้า context ของโมเดลเป็นงานแยก I1b ที่ยังไม่ได้ขออนุมัติ

## 2. รายการไฟล์ที่แก้/สร้าง และเหตุผล (Files Changed)
| ไฟล์ | ทำอะไรกับไฟล์นี้ | เปลี่ยนเพื่อใช้กับงานอะไร |
| :--- | :--- | :--- |
| `scripts/sdlc_hook.py` | ส่ง `warnings` ให้ตัวบันทึก (ไม่แตะ output หรือ exit code) | ให้ trace รู้คำเตือน |
| `scripts/sdlc_guard/trace.py` | เก็บไม่เกิน 20 รายการ redact และตัดแบบเดียวกับ `reasons` และเก็บ `warnings_total` ที่เป็นจำนวนจริง | จำกัดขนาดและเวลา (รีวิวความปลอดภัย SEC-I1-01) |
| `scripts/sdlc_guard/trace_cli.py` | ตัวนับ 4 ตัวใน `summary`/`export` ใช้ `warnings_total` ตรวจชนิดของ `warnings` และ `warnings_total` (ไม่ได้ตรวจ field อื่น) และแสดง `n/a (no warning data)` เมื่อไม่มีข้อมูล | วัดความถี่โดยไม่ทำให้ event เก่าดูเหมือนศูนย์ |
| `docs/contracts/trace-event.schema.json` | `decision.warnings` (สูงสุด 20) และ `warnings_total` แบบ optional | event เก่ายังถูกต้อง |
| `tests/test_hook_warnings.py` (25 ข้อ) | golden เทียบ baseline ทุกแถว adapter, corpus การตัดสินของ guard, เพดานขนาด/เวลา, fixture ตัวนับแบบไม่สมมาตร, test schema | ปิด M-1, M-2 และ Minor ที่รีวิวพบ |
| `tests/fixtures/hook_outputs_0861d9e.json`, `guard_decisions_0861d9e.json` | ผลที่จับจากการรัน baseline `0861d9e` จริง (29 แถว hook, 796 การตัดสิน, วิธีจับอยู่ใน `_meta`) | oracle ที่ผู้เขียนไม่ได้พิมพ์เอง |
| `docs/guides/agent-trace-manual.md` | อธิบายตัวนับ ข้อจำกัด และ `show --json` | เอกสาร |
| `docs/plans/plan-018-*.md`, ไฟล์นี้ | แผน, รีวิว, response/RCA | บันทึก Gate 2 และผลรีวิว |

ไม่แก้: `guard.py`, `commands.py`, `paths.py`, `policy.json`, `agy_adapter.py` และไม่แก้ test เดิมใดๆ

## 3. แนวคิดและขั้นตอนการทำงานเบื้องหลัง (How It Works)
1. `guard.decide` ตัดสินเหมือนเดิมทุกอย่างและสร้าง `warnings` เหมือนเดิม (หนึ่งรายการต่อเป้าหมายที่เขียน และ **อีกหนึ่งรายการเมื่อ path เป็น symlink ที่ชี้ไป path อื่น**) hook ส่งต่อให้ตัวบันทึก
2. ตัวบันทึกเก็บ 20 รายการแรก (รายการละไม่เกิน 500 ไบต์หลัง redact) และ `warnings_total` ถ้าปิด trace หรือเขียนไม่ได้ จะไม่มี event แต่ผลตัดสินและข้อความที่ hook พิมพ์เหมือนเดิม
3. `summary`/`export` นับ `warning_items` (ผลรวมของ `warnings_total` หน่วยเป็นรายการ ไม่ใช่เป้าหมาย), `allowed_calls_with_warning`, `denied_calls_with_warning` (ต่อหนึ่งการเรียกเครื่องมือ) และ `events_with_warning_data` (ตัวหาร) event เก่าที่ไม่มี key อยู่นอกตัวหารและแสดง `n/a` ไม่มีข้อความ warning ในรายงานที่ใช้ commit ได้
4. **ข้อจำกัดที่รู้:** `export` กรองตาม work item จึงนับเฉพาะ event ที่ผูกงาน (การเขียนที่ยังไม่มี route ส่วนใหญ่จึงไม่ถูกนับ แก้โดย packet I2b); ผู้อ่าน `show --json` เห็นข้อความเต็ม; trace store ไม่ใช่หลักฐานกันการแก้ไข (guard มองไม่เห็นหลายวิธีเขียน/ลบ `.sdlc/traces` เป็นปัญหาที่มีมาก่อน) packet I5 จึงไม่ควรใช้ตัวเลขนี้เป็นหลักฐานเดียว; regex ของ redaction เป็นกำลังสองบนข้อความยาว (มีมาก่อน) I1 จำกัดเฉพาะจำนวน warning ที่บันทึก (20) การบันทึก warning เลวร้ายสุดประมาณ 1 วินาที ซึ่งไม่ครอบคลุมเวลาทั้ง hook: คำสั่งที่ถูกปฏิเสธและมีเหตุผลยาวจำนวนมากเกิน timeout 30 วินาทีอยู่แล้วทั้งบน baseline; redact หลัง normalize path ยังมีช่องว่างใน trace ในเครื่อง; `warnings_total` ปลอมไม่มีเพดาน (ค่าที่ใหญ่มากอาจทำให้ `summary`/`export` crash)

## 4. ลองใช้งาน / ทดสอบเองได้อย่างไร (Try It Yourself)
```bash
cd ".worktrees/PLAN-018"
SDLC_TRACE_LEVEL=off python3 -B -m unittest tests.test_hook_warnings -v
python3 -B scripts/sdlc_trace.py summary --work-item PLAN-018
python3 -I scripts/guard_diff_fuzz.py --base 0861d9ef8ddddff83ee672e93a8fa1dfc56bdf33 --n 3000
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests
```

## 5. หลักฐานอ้างอิงที่ตรวจผ่านแล้ว (Verified Evidence)
- **ตรวจเฉพาะจุดหลังแก้ R2-1 (`db8beed`):** โค้ดและความปลอดภัยได้ `approved_for_human_gate` ทั้งคู่ (R2-1 และ SEC-I1-08 ปิด, ไม่มี Medium ขึ้นไปที่ PR นี้สร้าง); ยังเปิด Minor R2-3, R2-4, m-5, m-7, R3-1 (test redaction รันด้วย env ว่าง จึงไม่จับการหายของการ redact ค่า secret จาก environment เฉพาะใน warnings) และ Low SEC-I1-02 ถึง 06; URL password ใน path ที่ถูก normalize ยังถูกบันทึกทั้งใน `reasons` และ `warnings` (มีมาก่อนการ pre-cut)
- **รีวิวรอบ 2 (`469ebf4`):** โค้ด `changes_requested` (Major 1: R2-1 เศษ secret ใน `warnings` จากการ pre-cut), ความปลอดภัย `approved_for_human_gate` (จัดเรื่องเดียวกันเป็น Low) Human อนุญาตข้อยกเว้น W6 เพื่อแก้ R2-1 (response §10); หลังแก้ (`471965c`, worktree จริง): ชุดเต็ม 381 ผ่าน skip 4, validator และ contract evals ผ่าน, `guard_diff_fuzz` 0/0; ตัวเลขขนาด/เวลาและ mutation check ด้านล่างวัดก่อนการแก้นี้ และ mutation check รันจากสคริปต์นอก repo
- **Specs / Review:** [plan-018-enforced-governance-telemetry-personas.md](../plans/plan-018-enforced-governance-telemetry-personas.md) (revision 3, Gate 2 ของ I1 อนุมัติ 2026-12-06 12:06:24 +07), [plan-018-review.md](../plans/plan-018-review.md) (รีวิวแผน 3 รอบ), [plan-018-i1-implementation-review.md](../plans/plan-018-i1-implementation-review.md) (รีวิวโค้ดอิสระรอบ 1: `changes_requested`, Major 2), รายงานความปลอดภัยอิสระรอบ 1 (`changes_requested`, Medium 1; เก็บนอก repo), [plan-018-review-response.md](../plans/plan-018-review-response.md) §8–§9 (RCA RC-K ถึง RC-N และการตัดสินใจ D-A ถึง D-D ของ Human)
- **ตารางเงื่อนไข Gate 2 → หลักฐาน → ผล**

| เงื่อนไข | หลักฐาน | ผล |
| :--- | :--- | :--- |
| G2-1 diff แสดงว่า logic และ policy ไม่เปลี่ยน | ไม่มี diff ใน `guard.py`, `commands.py`, `paths.py`, `policy.json` (`git diff 0861d9e HEAD`) | ครบ |
| G2-1 เทียบ `allowed` + `reasons` ของ base/candidate บน fixture เดียวกัน **ใน `tests/test_hook_warnings.py`** | `TestGuardDecisionsMatchTheBaseline` เทียบ `allowed`, `reasons`, `warnings` กับ 796 การตัดสินที่จับจาก baseline (ผลต่าง 0); ผู้ตรวจโค้ดอิสระเทียบเพิ่มด้วย corpus ของตนเอง 491,400 การตัดสิน ผลต่าง 0 | **ครบ** (รอบแรกเบี่ยง: ใช้สคริปต์นอก repo ที่ผมไม่ได้เรียกว่าเป็นการเบี่ยง; แก้แล้วตามการตัดสินใจ D-B) |
| G2-2 marker คนละค่าใน warning, reason, command | `test_warning_marker_never_reaches_the_reports`; `show --json` ระบุเป็นผู้อ่านในเครื่อง | ครบ |
| G2-3 mixed store 4 event ได้ 3, 1, 1, 3 ทั้ง 3 รูปแบบ | `test_gate2_mixed_store_counts_in_json_text_and_export` + fixture ไม่สมมาตร (7, 2, 1, 4) | ครบ |

- **Checks Executed (macOS, Python 3.14, ใน worktree จริงที่ `e55290c` หลัง maintainer commit ไฟล์ protected ใน `ebb68d8`; 2026-12-13):**
  - `python3 -B -m unittest discover -s tests` → `Ran 381 tests` `OK (skipped=4)` (baseline `0861d9e`: 356; test ใหม่ 25)
  - `sync-adapters --check`, `validate-context-budget`, `validate-contracts --check-defaults` → `PASSED`; contract evals `10/10`; `git diff --check` สะอาด
  - **Mutation check (รันใน scratch copy ที่เนื้อหาโค้ดตรงกับ `ebb68d8`):** 19 mutant (deny stderr/reason มี warning, internal-error เปลี่ยน, allow path พิมพ์ context, สลับตัวนับ, ลบ schema, ไม่มีเพดาน/pre-cut, total ผิด, event เก่านับเป็นข้อมูล, รั่วลง export, ข้าม redaction, แก้ข้อความ/ผลของ guard, ลบ dedupe, ไม่บันทึก warning) ถูกจับครบ 19/19 (รอบแรกของผมรอด 3 ตัว: M08, M17, M18; แก้ test แล้ว)
  - **ขนาดและเวลา (สคริปต์วัดของผู้เขียน รันใน scratch copy เดียวกัน วันที่ 2026-12-06):** `apply_patch` 3,000 เป้าหมาย trace 397 KB เป็น 5.2 KB เวลา 0.46 วินาทีเป็น 0.30 วินาที; 300 เป้าหมายชื่อยาว 4,000 ตัว 11.54 วินาทีเป็น 0.21 วินาที (baseline 0.17) ตัวเลขเวลาชุดนี้เป็นของก่อนแก้ R2-1: หลังแก้ การบันทึก warning กรณีเลวร้ายสุดอยู่ที่ประมาณ 1 วินาที และผู้ตรวจความปลอดภัยวัดกรณีเลวร้ายสุดของ hook ได้ 1.23 วินาที (baseline 0.28)
  - `guard_diff_fuzz.py --base 0861d9e --n 3000`: base-deny/this-allow = 0, everyday base-allow/this-deny = 0 (เครื่องมือนี้เห็นเฉพาะ `.allowed` ของคำสั่ง shell)
- **CI รอบแรกหลังแก้ (`e701d98`, run 49120782013):** Windows 2 jobs ไม่ผ่านที่ `test_recorded_corpus` (อีก 4 jobs ผ่าน) สาเหตุอยู่ที่ test ของผมเอง: fixture จับบน macOS แต่ `guard.decide` ตรวจ path ซ้ำด้วย `os.path.realpath` ซึ่งบน Windows เปลี่ยน `/x` เป็น path บน drive และเพิ่ม warning หนึ่งรายการ (จำลองบน macOS ได้: ต่าง 26 กรณี ผลอนุญาต/ปฏิเสธไม่ต่างเลย) แก้โดยจับและเทียบด้วย `realpath` แบบ identity ทั้งสองฝั่ง การตรวจ symlink มี test ของ guard อยู่แล้ว ไม่แก้โค้ด production
- **CI:** `dd66802` (ก่อนการแก้) ผ่านครบ 6 jobs; ผล CI ของ commit การแก้รอบนี้ดูที่ check ของ PR #38 (เอกสารนี้เขียนก่อน push)
- **ที่ยังไม่ได้ตรวจ (ห้ามอ่านเป็นผ่าน):** การเทียบกับ guard ของ PLAN-016 (ยังไม่ merge); พฤติกรรม host เมื่อ hook หมดเวลา (ยังไม่ทราบ ตาม threat model S6-03); trace summary ของ PLAN-018 (ไม่มี event ที่ผูก `PLAN-018` ใน store จึง `export` ไม่ได้); Linux/Windows ในเครื่อง (อาศัย CI)
