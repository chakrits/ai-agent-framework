# INT-002 · ผลตรวจ Webapp pilot โดยผู้ตรวจอิสระ

- ขอบเขตการตรวจตาม [PLAN-012 §4.2](../../../docs/plans/plan-012-runtime-pilot-and-project-pack-binding.md#42-target-repo-smoke-pilot-และการคุม-test-oracle) เฉพาะ app checkout
- App SHA `7b7bbfd882adada948cde78529e5c899c471f889` อยู่ถัดจาก oracle `ec4a0581e9199fc755313de685907eee046fdf22` ผล diff มีเพียง `A index.html` และ runner กับ test ตรงกับ oracle
- Checkout สะอาดก่อนและหลังรัน `python3 -B scripts/verify_landing.py` ผลคือ `exit 0`, รัน 1 ข้อ, failure 0, error 0, skip 0 และผลระบุ SHA ตรงกับ HEAD
- ผู้ตรวจยืนยันหัวข้อ `Runtime Pilot`, ลิงก์ `Contact` ไปยัง `#contact` และ section ที่มี ID ตรงกัน ไม่พบข้อบกพร่องในขอบเขต app ที่ตรวจ
- ผลรันของผู้ลงมือเก็บใน [landing-smoke.json](landing-smoke.json) ค่าที่รายงานตรงกับผลรันอิสระ และตรวจผ่านโดย Runtime Verifier จาก [runtime-evidence.json](runtime-evidence.json)
