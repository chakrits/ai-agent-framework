# ส่งต่องาน PLAN-016 · Guard Hardening

## สถานะ ณ 2026-12-14 (Asia/Bangkok)

- Worktree `.worktrees/PLAN-016` · branch `docs/PLAN-016-guard-high-followup` ที่ `3eb3894` · baseline `84f8e437` (โค้ด guard ไม่เปลี่ยน)
- [ร่าง revision 7](../plans/plan-016-guard-high-followup.md) Human ตัดสิน D1–D9 แล้ว (2026-12-14 18:34:19 +07) **Gate 2 อนุมัติแล้ว** (revision 7, 2026-12-14 18:35:33 +07) รอ maintainer ตั้ง active route ก่อนแก้โค้ด
- revision 6 ถูกส่งกลับจากรีวิวอิสระ 2 ชุด รายละเอียดเก็บเฉพาะเครื่อง maintainer ภายใต้รหัส `P16-REV6` ห้าม commit
- revision 7 ไม่ได้ผ่านรีวิวอิสระก่อนอนุมัติ (Human เลือกอนุมัติเลย)

## ลำดับรับช่วง

1. ให้ผู้ตรวจ code และ security ตรวจ revision 7
2. maintainer ตั้ง active route ของ PLAN-016
3. ทำ P0 (ทดสอบ timeout ของ host และตรึง oracle) ก่อนแก้โค้ด
4. ทำ A1–A5 ทีละ commit (maintainer apply patch protected path และ commit เอง) เทสต์ fail ก่อน แล้วตรวจ C1 ซ้ำหลังแต่ละ commit
5. หลัง merge ส่ง merged guard SHA ให้ PLAN-018 I2a

## Replay

รันจาก root ของ checkout ที่ tree ของ `scripts/sdlc_guard` ตรงกับ baseline (ตรวจด้วย tree hash จึงยังรันได้หลังมี commit เอกสาร) ตัววัดส่งข้อความทดสอบให้ parser ในหน่วยความจำเท่านั้น แต่ละ tuple แสดงจำนวนอักขระ, segments ทุก pass, tokens ทุก pass, ความยาว directory สูงสุด, entries, bytes, path tokens, segments ที่เก็บ, tokens ที่เก็บ ตามลำดับ

```bash
python3 -B - <<'PY'
import subprocess
from scripts.sdlc_guard import commands

assert subprocess.check_output(["git", "rev-parse", "HEAD:scripts/sdlc_guard"], text=True).strip() == "ec25ed0e1fc08010778181fbf1b895fa4ef6dc6c"
assert not subprocess.call(["git", "diff", "--quiet", "HEAD", "--", "scripts/sdlc_guard"])
originals = {name: getattr(commands, name) for name in ("split_segments", "tokenize", "_apply_cd")}

def observe(name):
    def observed(*args, **kwargs):
        result = originals[name](*args, **kwargs)
        if name == "_apply_cd":
            counts[name] = max(counts[name], len(result or ""))
        else:
            counts[name] += len(result)
        return result
    return observed

def measure(command):
    counts.update(dict.fromkeys(originals, 0))
    facts = commands.analyze(command, "posix")
    groups = (facts.path_tokens, facts.write_targets, facts.assignments,
              facts.unresolved_writes, facts.unreadable_redirects)
    entries = len(facts.segments) + sum(map(len, groups))
    payload = sum(len(x.encode("utf-8")) for group in (*facts.segments, *groups) for x in group)
    return (len(command), counts["split_segments"], counts["tokenize"], counts["_apply_cd"],
            entries, payload, len(facts.path_tokens), len(facts.segments), sum(map(len, facts.segments)))

counts = {}
try:
    for name in originals:
        setattr(commands, name, observe(name))
    for size in (1000, 2000, 4000, 16000):
        print("segments", size, measure("; ".join(f"echo {i}" for i in range(size))))
    for size in (50, 100, 200, 400):
        print("directories", size, measure("; ".join(f"cd d{i}; echo x" for i in range(size))))
    import ast
    from pathlib import Path
    tree = ast.parse(Path("scripts/guard_diff_fuzz.py").read_text())
    corpus = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "EVERYDAY")
    print("everyday", len(corpus), tuple(map(max, zip(*(measure(command) for command in corpus)))))
    for size in (7999,8000,8001):
        print("segments", size, measure("; ".join(f"echo {i}" for i in range(size))))
    print("operators", measure("echo a " + " ".join(f">f{i}" for i in range(8000))))
    print("arguments", measure("echo " + " ".join(f"arg{i}" for i in range(4000))))
    print("heredoc", measure("cat <<EOF\n" + "a" * 200000 + "\nEOF\n"))
finally:
    for name, original in originals.items():
        setattr(commands, name, original)
PY
```

คำสั่ง echo 16,000 ชุดต้องได้ 32,000 segments, 64,000 tokens, 32,000 entries และ 16,000 path tokens ส่วน operators 8,000 ชุดต้องได้ 16,002 entries ตัวเลขนี้ใช้กำหนดขนาดเพดาน ไม่ใช่ผลตรวจรับ

## สถานะ P0

- active route ตั้งโดย maintainer แล้ว (stage `build`, approval revision 7)
- **ตรึงคำตัดสิน baseline แล้ว:** 76 กรณี (ปฏิเสธ 62, อนุญาต 14) บน `84f8e437` สองบทบาท `main` และ `dev-coding-agent` worktree ให้ผลตรงกับ baseline สคริปต์และผลอยู่ในพื้นที่ส่วนตัวของ maintainer (SHA-256 ของผล `6fd63bf8…`)
- **ทดสอบ timeout ของ host:** maintainer รันแล้ว บันทึกผลในพื้นที่ส่วนตัว
- ตาม D3 แผนนี้ทำก่อน `S6-02`

## สถานะ A1

- maintainer apply และ commit แล้วเป็น `c15c39c` (2026-12-14 19:19:08 +07) ยังไม่ push เก็บไว้ในเครื่องจนกว่า A2 เสร็จ
- ตรวจซ้ำบน worktree จริง: 420 tests OK (`skipped=4`), คำตัดสินชุด P0 ตรงกับ baseline, differential ไม่มี deny ที่กลายเป็น allow, `doctor --strict` ผ่าน
- หลักฐานอยู่ในพื้นที่ส่วนตัว · ยังไม่ผ่านรีวิวอิสระ
- ผลบนสำเนาชั่วคราว: 420 tests OK (`skipped=4`), mutation 4/4 ถูกจับ, คำตัดสินชุด P0 ตรงกับ baseline, differential 3 seed ไม่มี deny ที่กลายเป็น allow
- เพิ่มเพดานใหม่ 2 ค่าที่ไม่อยู่ใน W3: path 4096 ตัวอักษร และ payload 32 MiB maintainer ยืนยันแล้ว ใส่ใน W3 พร้อมบันทึกการแก้แผน

## สถานะ A2

- maintainer apply และ commit แล้วเป็น `5eade5b` (2026-12-14 19:52:01 +07) รวม `trace_config.py` ที่ยืนยันเพิ่ม (R8) ยังไม่ push
- ตรวจซ้ำบน worktree จริง: 426 tests OK (`skipped=4`), คำตัดสินชุด P0 ตรงกับ baseline, differential ไม่มี deny ที่กลายเป็น allow, `doctor --strict` ผ่าน
- ยังไม่ผ่านรีวิวอิสระ · ถัดไป A3

## สถานะ A3

- maintainer apply และ commit แล้วเป็น `088aa97` (2026-12-14 21:22:54 +07) รวมการแก้ R9 ที่ยืนยันเพิ่ม ยังไม่ push
- ตรวจซ้ำบน worktree จริง: 434 tests OK (`skipped=4`), คำตัดสินชุด P0 ตรงกับ baseline, differential ไม่มี deny ที่กลายเป็น allow, `doctor --strict` ผ่าน
- พฤติกรรมที่เปลี่ยน: เมื่อคำสั่งเดียวอ้าง worktree เกินเพดาน บทบาทที่แก้ committed tests ไม่ได้จะถูกปฏิเสธ ข้อความปฏิเสธยังเป็นข้อความกติกา test oracle
- ยังไม่ผ่านรีวิวอิสระ · ถัดไป A4

## สถานะ A4

- maintainer apply และ commit แล้วเป็น `1e5f22e` (2026-12-14 22:40:43 +07) ยังไม่ push
- ตรวจซ้ำบน worktree จริง: 442 tests OK (`skipped=4`), คำตัดสินชุด P0 ตรงกับ baseline, differential ไม่มี deny ที่กลายเป็น allow, `doctor --strict` ผ่าน
- ตัวอย่าง S6-03 ของ PLAN-013 ทุกขนาดและรูปแบบกลับผลก่อน timeout (ตัวเลขอยู่ในพื้นที่ส่วนตัว) รอผู้ตรวจอิสระยืนยันก่อนถือว่าปิด
- maintainer ยืนยันค่าเพิ่มและ deny ใหม่ บันทึกใน W3 แล้ว · เวลาบน Windows ยังไม่ได้วัด
- ยังไม่ผ่านรีวิวอิสระ · ถัดไป A5 แล้วรีวิว code และ security ก่อน Gate 3

## สถานะ A5

- maintainer apply และ commit แล้วเป็น `bab6583` (2026-12-14 23:12:31 +07) ยังไม่ push
- ตรวจซ้ำบน worktree จริง: 445 tests OK (`skipped=4`), คำตัดสินชุด P0 ตรงกับ baseline, ผล redact เท่าเดิมใน differential, `doctor --strict` ผ่าน
- ส่งรีวิวอิสระ: code (A1–A5), security (A1–A4) และ security ของ A5 แยกตาม D5

## ผลรีวิว implementation (2026-12-14 23:49:45 +07)

- รีวิวอิสระ 3 ชุดที่ `bab6583`: security A1–A4 `blocked_security`, code A1–A5 `changes_requested`, security A5 `changes_requested` · **ยังไม่พร้อม Gate 3**
- ไม่พบ deny ที่กลายเป็น allow และ oracle เดิมไม่ถูกลดทอน
- มี finding ที่ยังเปิด รายละเอียดอยู่ในพื้นที่ส่วนตัวตาม D8 · ยังขาด CI matrix, Change Digest, trace summary, postmortem
- รอ maintainer ตัดสินขอบเขตรอบแก้ถัดไป

## Revision 8 (2026-12-15 17:46:44 +07)

- ร่าง [revision 8](../plans/plan-016-guard-high-followup.md) แล้ว **Gate 2 อนุมัติแล้ว 2026-12-15 17:56:24 +07** (D10–D17 ตามที่แนะนำ, D18 (b) ไม่ผ่านรีวิวก่อน; เพิ่ม A6 deadline, A7, A8) revision 7 ที่อนุมัติแล้วและ A1–A5 ที่ commit แล้วไม่เปลี่ยน
- revision 8 ไม่ผ่านรีวิวอิสระก่อนอนุมัติ · รอ maintainer ยืนยัน active route แล้วเริ่ม A6 · ยังไม่ push


## สถานะ A6–A8 (2026-12-15 20:28:29 +07)

- maintainer apply และ commit แล้ว: A6 `6e37c6b`, A7 `68fe3b8`, A8 `d113b8e` ยังไม่ push (อ้าง finding ด้วยรหัสเท่านั้น ตาม D8)
- A6: hook รัน checking ใน child process ที่ถูกคุม คืน deny เองที่ 12 วินาที เวลา median ของ hook เพิ่มจาก 0.056 เป็น 0.117 วินาที (p95 0.105 เป็น 0.191) ทดสอบ check ที่ค้างโดยตั้งใจ ได้ deny ที่ 12.07–12.08 วินาทีบนทั้ง 3 adapter ทั้ง fail-open ปิดและเปิด
- A7: แก้ R10, R11 (D14 a) R15 ไม่เพิ่มเพดาน (D15 a) ให้ deadline คุม และแก้ข้อความ C2 ในแผนแล้ว verdict ที่เปลี่ยนมีเฉพาะ path ที่ยาวเกินเพดาน 4096 ตัวอักษร และเพิ่มได้เฉพาะการปฏิเสธ ชุด 796 คำตัดสินที่บันทึกไว้ไม่เปลี่ยน
- A8: แก้ R12 (`redact.py`) และ R13 (`trace.py`, D16 a) เป็นการแก้ redaction ต้องมี security review แยกตาม D5
- ตรวจแต่ละขั้น: เทสต์ผ่าน (A8: 477, ข้าม 4), P0 76 เคสตรง baseline, fuzz seed 7/17/27 ไม่มี deny ที่กลายเป็น allow, mutants ฆ่าครบ (A6 11/11, A7 19/19, A8 9/9) หลักฐานอยู่ในพื้นที่ส่วนตัว `.sdlc/security/plan-016/a6`–`a8`
- ยังไม่ได้ตรวจ: Windows, Python 3.10/3.12, พฤติกรรม timeout จริงของ Codex และ Antigravity
- ยังขาดก่อน Gate 3: Python 3.10/3.12 (maintainer ตัดสิน 2026-12-15: ใช้ผลจาก CI ตอน push และเปิด PR ไม่รันในเครื่องก่อน), CI matrix 3 OS หลัง push ครั้งเดียว, Change Digest, trace summary, postmortem, ตาราง D1–D18 ต่อหลักฐาน, commit ของแผนและ handoff, รีวิว code และ security ใหม่ของ candidate สุดท้าย พร้อม security review แยกของ redaction
- ยังไม่ push จนกว่า maintainer ตัดสิน

## รีวิวอิสระรอบแรกและ A9 (2026-12-15 21:15:23 +07)

- รีวิว code และ security บน `d113b8e`: ไม่มี Critical หรือ High, verdict `changes_requested` ทั้งคู่ (ส่วน security: Guard และ Redaction แยกกัน) finding หลักคือ G-M1 (deny กลายเป็น allow ในรูปทรงที่เกิดจาก A7), R-M1, R-M2, F1 (เศษ secret ที่ถูกตัด) รายละเอียดอยู่ใน `.sdlc/security/plan-016/final-review/` (ส่วนตัว)
- A9 commit `e113415` (ยังไม่ push) แก้ข้อข้างต้นพร้อม F2/G-L1, G-L4, F5 และตามที่ maintainer ตัดสิน F4: **ไม่มี verdict ที่ใช้ได้จาก worker = deny เสมอ แม้ตั้ง `SDLC_GUARD_FAIL_OPEN=1`**
- ตรวจ: เทสต์ผ่าน 493 (ข้าม 4) ที่ `e113415` และ CI รายงาน Ran 498 หลัง A10, P0 76 เคสตรง baseline, fuzz seed 7/17/27 ไม่มี deny ที่กลายเป็น allow, hook จริง A8 เทียบ A9 ไม่มีผลต่าง (222 รัน), mutants ฆ่าครบ 16/16 หลักฐานอยู่ใน `.sdlc/security/plan-016/a9`
- ข้อจำกัดที่เหลือ: secret ที่มีช่องว่างภายใต้ชื่อ key นอกรายการ, secret จาก environment ที่เหลือส่วนต้นสั้นกว่า 4 ตัวอักษร, run ของ token ยาวเกิน 4096 โดยไม่มี `-` หรือ `.`, Windows ไม่มี worker ที่จบตัวเอง (ยังไม่ได้วัดการปิด tree), การอ่าน payload อยู่นอก deadline, `--check-path`/`--check-cmd` ไม่มี deadline, ยังไม่ได้ตรวจ Python 3.10/3.12
- ขั้นถัดไป: รีวิวอิสระรอบสองบน candidate ใหม่ แล้วจึงเตรียม Change Digest, trace summary, postmortem, ตาราง D1–D18 และตัดสินเรื่อง push

## หลักฐานก่อน Gate 3 (2026-12-15 22:10 +07)

- ตัดสินหยุดแก้โค้ดหลังรีวิวรอบสาม (code approve; security Guard approve; security Redaction `changes_requested` ที่ Medium สองข้อ: R-M1r ใหม่หลัง A9, R-M2r มีมาก่อน) แล้วบันทึกเป็น residual ในแผนและ digest
- เตรียมแล้ว (ยังไม่ commit): [Change Digest](2026-12-15-plan-016-guard-hardening-followup-digest.md) พร้อมตาราง D1–D18, [trace summary](plan-016-trace.md) (session ไม่ได้ผูก work item จึงเป็นตัวเลขของ session ทั้งหมด), [postmortem](2026-12-15-plan-016-postmortem.md)
- ยังขาด: ผล CI (Python 3.10/3.12 และ Ubuntu/macOS/Windows หลัง push และเปิด PR), commit ของเอกสาร (ต้องให้ maintainer ยืนยัน), ตัดสินเรื่อง push และ Gate 3

## CI และ A10 (2026-12-15)

- push branch และเปิด PR #52 แล้ว CI รอบแรกล้ม 5 จาก 6 job: เทสต์วัดเวลาที่แคบเกินสำหรับ runner ช้า, เทสต์ที่ส่ง payload ผ่านบรรทัดคำสั่ง (Windows จำกัด 32 KB), และ guard บน Windows py3.10 ที่ `os.path.realpath` ปฏิเสธ path ยาวราว 32,000 ตัวอักษร
- A10 (3 commit: `903ea41`, `55a8e14`, `9ddfff5`) แก้ guard หนึ่งจุด (ข้ามการตามลิงก์เมื่อระบบปฏิเสธ resolve path ยาวเกิน; NUL ยัง raise) ที่เหลือเป็นเทสต์ แล้ว push แล้ว
- **CI รอบที่สี่ (run 49583829444, commit `9ddfff5`) ผ่านครบ 6 job:** Ubuntu, macOS, Windows × Python 3.10, 3.12 (macOS ถูก runner ยกเลิกหนึ่งครั้งแล้วรันใหม่ผ่าน)
- ยังไม่ได้วัด: การปิด process tree บน Windows (`taskkill`), พฤติกรรม timeout จริงของ Codex และ Antigravity
- ขั้นถัดไป: maintainer ตัดสิน Gate 3 และรับ residual ที่ระบุใน digest แล้ว merge (ผมไม่ merge)
