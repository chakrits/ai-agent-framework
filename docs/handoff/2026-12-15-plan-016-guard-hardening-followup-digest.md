# Change Digest — PLAN-016 Guard Hardening Follow-up (A1–A9)

- **Work Item / Branch:** `PLAN-016` (`docs/PLAN-016-guard-high-followup`, 9 commits บน `3eb3894`, ยังไม่ push)
- **Date (`Asia/Bangkok`):** `2026-12-15 22:10:00 +07`
- **Target Audience:** Human Maintainer / Reviewer

> ชื่อปัญหาในเอกสารนี้ใช้รหัสเท่านั้น (D8) รายละเอียดของแต่ละรหัสอยู่ในพื้นที่ส่วนตัวของ maintainer จนกว่าการแก้จะ merge

---

## 1. สรุปสั้นๆ แบบเด็ก 10 ขวบเข้าใจได้ (What & Why)
- **ปัญหาก่อนหน้าคืออะไร:** ตัวตรวจ (guard) ที่คอยบล็อกคำสั่งอันตรายทำงานช้ามากกับข้อความบางรูปแบบ (นานเป็นสิบวินาทีหรือมากกว่า) และตัวเครื่องมือฝั่ง host จะปล่อยคำสั่งให้ผ่านเองเมื่อ hook ช้าเกินเวลา (ตรวจแล้วกับ Claude Code CLI เท่านั้น) เท่ากับว่าคนที่ตั้งใจส่งข้อความช้าๆ ทำให้คำสั่งอันตรายหลุดได้
- **รอบนี้เพิ่ม/แก้ความสามารถอะไรเข้าไป:** (1) ทำให้ส่วนที่เคยช้าเร็วขึ้นตามขนาดข้อมูล (A1–A5, A7, A8) (2) ให้ hook รันการตรวจใน process ลูกและตอบ **deny ด้วยตัวเองภายใน 12 วินาที** ไม่ว่าการตรวจจะทำอะไรอยู่ (A6) (3) ปิดช่องที่รีวิวอิสระสองรอบพบ (A9) รวมถึงข้อตัดสินของ maintainer: ถ้าไม่มี verdict ที่ใช้ได้จาก process ตรวจ ให้ deny เสมอ แม้ตั้ง `SDLC_GUARD_FAIL_OPEN=1`
- **สิ่งที่ไม่เปลี่ยน (ตรวจแล้ว):** คำตัดสินของ guard บนชุด P0 76 กรณีและ fuzz ต่าง seed เทียบ baseline `84f8e437` ไม่มี deny ที่กลายเป็น allow ที่ A9 verdict เปลี่ยนเพียงสองทาง: path ยาวเกิน 4096 ตัวอักษรที่ลงท้ายด้วย newline ถูก deny เหมือน baseline และการไม่มี verdict เป็น deny แม้ fail-open เปิด
- **ราคาที่จ่าย:** เวลา median ของ hook เพิ่มจาก 0.056 เป็นประมาณ 0.105–0.117 วินาที (process ลูกเพิ่ม)

## 2. รายการไฟล์ที่แก้/สร้าง และเหตุผล (Files Changed)
| ไฟล์ | ทำอะไรกับไฟล์นี้ | เปลี่ยนเพื่อใช้กับงานอะไร |
| :--- | :--- | :--- |
| `scripts/sdlc_hook.py` | อ่าน payload เป็น byte (เพดาน 32 MiB), supervisor + worker, deadline 12 วินาที, worker จบตัวเองด้วย SIGALRM, ไม่มี verdict = deny | A1, A6, A9: คืน deny ก่อนเวลาที่ host ปล่อยผ่าน |
| `scripts/sdlc_guard/commands.py` | แทนที่ routine ที่ช้าด้วยแบบเวลาเชิงเส้น, เพดานการวิเคราะห์, ข้อความวินิจฉัยคงที่ | A2, A4, A7 |
| `scripts/sdlc_guard/guard.py` | เพดานความยาว path, งบเวลา lookup (ต่ำกว่าของ 6 วินาทีกับเวลาที่เหลือ), จับ path ที่มี newline, `git -c core.fsmonitor=false` | A1, A3, A4, A6, A7, A9 |
| `scripts/sdlc_guard/trace_config.py` | parser ระยะเวลาแบบเชิงเส้น | A2 (R8) |
| `scripts/sdlc_guard/redact.py` | pattern ที่เวลาและหน่วยความจำเชิงเส้น, โหมด `cut=True` สำหรับข้อความที่ถูกตัด | A5, A8, A9 (ต้องมี security review แยกตาม D5) |
| `scripts/sdlc_guard/trace.py` | ตัดข้อความก่อน redact ที่ปลาย token ไม่ใช่กลาง token | A8, A9 |
| `tests/test_guard_hardening.py`, `tests/test_guard_properties.py` | เทสต์ที่ล้มก่อนแก้ (failing-first), differential กับ routine เดิม, เทสต์ deadline end-to-end, mutants | ทุกขั้น |
| `docs/plans/plan-016-guard-high-followup.md`, `docs/handoff/plan-016-handoff.md`, ไฟล์นี้, `plan-016-trace.md`, `2026-12-15-plan-016-postmortem.md` | แผน (revision 8 + amendments), handoff, หลักฐาน | Gate 2/3 |

## 3. แนวคิดและขั้นตอนการทำงานเบื้องหลัง (How It Works)
1. hook ถูกเรียก อ่าน payload เป็น byte ถ้าเกิน 32 MiB ตอบ deny ทันที แล้วเริ่ม process ลูก (`pretooluse-worker`, `python -I`) ส่ง payload ให้ และรอบรรทัด verdict บรรทัดแรก
2. process ลูกตัดสินด้วย guard ที่มีงบเวลา: lookup ใช้ได้ไม่เกินเวลาที่เหลือ และการวิเคราะห์มีเพดานจำนวน/ขนาด เกินเพดาน = deny พร้อมข้อความคงที่ แล้วเขียน verdict หนึ่งบรรทัดก่อน จึงค่อยบันทึก trace
3. ถ้าครบ 12 วินาทีโดยไม่มี verdict หรือ process ลูกตาย/ส่งข้อมูลเสีย supervisor เขียน deny ของตัวเอง (ไม่ขึ้นกับ `SDLC_GUARD_FAIL_OPEN`) แล้วค่อยปิด process tree ส่วน process ลูกตั้ง SIGALRM ให้ kernel ฆ่ามันเองหลัง deadline อีก 3 วินาที (POSIX)
4. การบันทึก trace ตัดข้อความที่ปลาย token แล้ว redact; ถ้าข้อความถูกตัด จะ redact quote/รหัสผ่าน URL/ส่วนต้น JWT/ส่วนต้น secret จาก environment ที่ค้างอยู่ปลายข้อความจนสุด

## 4. ลองใช้งาน / ทดสอบเองได้อย่างไร (Try It Yourself)
```bash
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -q
python3 -B scripts/guard_diff_fuzz.py --base 84f8e437 --seed 7
python3 -B scripts/sync-adapters.py --check
python3 -B scripts/validate-context-budget.py
python3 -B scripts/validate-contracts.py --check-defaults
```

## 5. หลักฐานอ้างอิงที่ตรวจผ่านแล้ว (Verified Evidence)
- **Specs / Review:** `docs/plans/plan-016-guard-high-followup.md` (revision 8 + amendments A1–A9), รีวิวอิสระ 3 ชุดที่ `bab6583`, 2 ชุดที่ `d113b8e`, 2 ชุดที่ `e113415` (เก็บส่วนตัว ดูหัวข้อ residual)
- **Checks Executed:** `SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests` → 493 tests OK (skipped 4) ที่ `e113415`; หลัง A10 CI รายงาน Ran 498 tests ผ่านครบ 6 job (run 49583829444 ที่ `9ddfff5`); P0 76 กรณีตรง baseline ทุกขั้น; `guard_diff_fuzz.py --base 84f8e437` seed 7/17/27 → base-deny/this-allow = 0 ทุกขั้น; hook จริงเทียบ A8 กับ A9 (222 รัน) → ผลต่าง 0; mutants ฆ่าครบ (A6 11/11, A7 19/19, A8 9/9, A9 16/16); stalled-check ผ่าน hook จริง → deny ที่ 12.07–12.08 วินาทีบนทั้ง 3 adapter
- **CI (D17):** PR #52, run 49583829444 ที่ commit `9ddfff5` ผ่านครบ 6 job: Ubuntu, macOS, Windows × Python 3.10, 3.12 (รอบแรกล้มและแก้ใน A10 สาม commit: `903ea41`, `55a8e14`, `9ddfff5`; ดูแผน amendment A10; macOS ถูก runner ยกเลิกหนึ่งครั้งแล้วรันใหม่ผ่าน)
- **Not measured:** Windows (การปิด process tree ด้วย `taskkill` ไม่มี self-end), พฤติกรรม timeout จริงของ Codex และ Antigravity
- **Residual ที่ยอมรับ (รอ maintainer ที่ Gate 3):** secret ที่มีช่องว่างภายใต้ชื่อ key นอกรายการ; ชื่อ key แบบมี prefix (`DB_PASSWORD=`) และรูป JSON ไม่ถูก redact (มีมาก่อน baseline, แยกเป็นแผนถัดไป); ส่วนต้น 8–15 ตัวอักษรของคีย์ Google หรือ `sk-` สั้นอาจเข้า trace เมื่อมี token ต่อเนื่อง ≥4096 ตัวอักษรนำหน้า (R-M1r); NUL ในคำสั่งเมื่อ fail-open เปิดยังเป็น allow (มีมาก่อน baseline เพราะเป็น internal error ที่ worker รายงานเอง); trace lock ที่ค้างหน่วงการออกของ hook สูงสุด 12 วินาที; ไฟล์ tmp ของ trace อาจค้างเมื่อถูกฆ่ากลางทาง; การอ่าน payload ไม่อยู่ใต้ deadline; `--check-path`/`--check-cmd` ไม่มี deadline; `_patch_paths` ใช้หน่วยความจำมากขึ้นกับ patch ใหญ่; บางฟิลด์ trace ไม่ถูก redact; S6-01, S6-01b, M6-1, S6-02 (R5-M4) ยังเปิดตามแผน
- **Condition-to-Evidence Mapping (Gate 2 / Framework PRs):**

| Condition / Decision | Required Evidence | Observed Result / Ref |
| :--- | :--- | :--- |
| `D1` ขอบเขต S6-03 + R1–R5 | A1–A5 แต่ละตัวเป็น commit แยกพร้อมเทสต์ที่ล้มก่อนแก้ | `c15c39c`, `5eade5b`, `088aa97`, `1e5f22e`, `bab6583` |
| `D2` host timeout probe | ผล probe ของ maintainer | Claude Code CLI 2.1.346: fail-open (คำสั่งรันหลัง hook timeout); Codex/Antigravity ไม่ได้ probe นับเป็น fail-open (บันทึกส่วนตัว) |
| `D3` ทำก่อน S6-02 | ลำดับงาน | PLAN-016 ทำก่อน; S6-02 ยังเปิด |
| `D4` R3 ตัดงานที่สำเร็จไม่ได้ + เพดานจำนวน/เวลา | เทสต์งบ lookup | `088aa97`, `1e5f22e`; งบเป็น min(6 วินาที, เวลาที่เหลือ) ใน `6e37c6b` |
| `D5` redaction แยก commit และรีวิวแยก | commit และส่วน "Redaction" ของรีวิว security | `bab6583` (A5) แยก commit; A8 `d113b8e`, A9 `e113415` แตะ redaction พร้อมส่วนรีวิวแยกทั้งสองรอบ |
| `D6` ตัด Increment B | ไม่มีใน diff | ไม่มีใน `3eb3894..e113415` |
| `D7` เพดานตาม W3 | ค่าคงที่ตรงตาราง | reviewer ตรวจ: 262144, 4096, 65536, 131072, 65536, 4194304, 32768, 64 lookups, 50 reasons, 33554432, 12 s |
| `D8` รหัสเท่านั้น | แผน/handoff/digest ไม่มีรูปทรง | ตรวจโดยการเขียน; รายละเอียดอยู่ใน `.sdlc/security/plan-016/` (gitignored) |
| `D9` บทบาท | Claude Code implement, reviewer ใหม่ตรวจ, maintainer apply/commit | ทุก commit apply โดย maintainer; รีวิว 3 รอบจาก agent ใหม่ |
| `D10` supervisor ใน child process | เทสต์ deadline | `6e37c6b`; `TestHookDeadline` |
| `D11` deadline 12 วินาที | ค่าคงที่ < timeout ของ host (30) ทั้ง 3 host | เทสต์อ่านค่าจาก settings ทั้ง 3 ไฟล์ |
| `D12` ทำ A6 ก่อน | ลำดับ commit | `6e37c6b` ก่อน `68fe3b8`, `d113b8e` |
| `D13` งบ lookup = min(6 วินาที, เวลาที่เหลือ) | เทสต์งบ | `test_lookup_budget_is_six_seconds`, `test_lookup_time_is_limited_by_the_time_left_on_the_deadline` |
| `D14` (a) R11 ใน `guard.py` | differential + เวลา | `68fe3b8`; ชุด 796 คำตัดสินที่บันทึกไว้ไม่เปลี่ยน; หลังรีวิวรอบแรก A9 ปิดข้อผิดที่ A7 ทำเอง (G-M1) |
| `D15` (a) R15 ไม่เพิ่มเพดาน แก้ C2 | ข้อความ C2 | amendment ในแผน; R15 ถูกคุมด้วย deadline 12 วินาที |
| `D16` (a) R13 ใน `trace.py` | เทสต์ + security review ของ redaction | `d113b8e`, `e113415` |
| `D17` หลักฐาน CI | maintainer เลือกใช้ผล CI ตอน push แทนรันในเครื่องก่อน (2026-12-15) | รอ CI: Python 3.10/3.12 และ Ubuntu/macOS/Windows |
| `D18` (b) อนุมัติ revision 8 เลย | บันทึกว่าไม่ผ่านรีวิวก่อน | ระบุในแผน; รีวิวอิสระทำหลัง implement ทั้ง 3 รอบ |
