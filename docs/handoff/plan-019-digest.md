# PLAN-019 E1 · PR 1C · Retention และหลักฐาน W4

## 1. สรุป
นำ Journal retention ไปใช้ช่วง SessionStart รักษา run ที่ยังเปิดและหลักฐานที่ยังไม่หมดอายุ

## 2. ไฟล์ที่เปลี่ยน
- เชื่อม retention กับ trace maintenance และเพิ่มชุดทดสอบ
- แนบรายงาน Independent Review และ Change Digest ของ PR 1C

## 3. วิธีทำงาน
ลบเฉพาะช่วงต้นของ Journal ที่ run ปิดและหมดอายุ ตรวจ chain ก่อนลบ และบันทึก anchor เพื่ออ่านประวัติที่เหลือ หาก maintenance ทำงานไม่ได้ ให้เก็บหลักฐานไว้

## 4. ทดสอบ
คำสั่งด้านล่างใช้ตรวจ candidate ในเครื่องก่อนเผยแพร่ สำหรับ Ubuntu และ Windows ให้ใช้ GitHub Actions ของ Draft PR ตามที่ Human ยืนยัน

~~~bash
export SDLC_TRACE_LEVEL=off
python -B scripts/doctor.py &&
python -B scripts/sync-adapters.py --check &&
python -B scripts/validate-context-budget.py &&
python -B scripts/validate-contracts.py --check-defaults &&
python -B -m unittest discover -s tests -v &&
python -B evals/run_evals.py --mode contract &&
python -I scripts/guard_diff_fuzz.py --base 3eb38949226883ad7578f44578233009f78f3453 --n 3000 --seed 7 &&
git diff --check
~~~

หลังได้รับอนุมัติ commit, push และเปิด Draft PR ให้ใช้ workflow SDLC Framework Validation & Agent Evals บน Ubuntu, macOS และ Windows กับ Python 3.10 และ 3.12 รวม 6 jobs เก็บลิงก์ run, PR head SHA และ SHA ที่ runner checkout พร้อมผล Windows PowerShell smoke test หากมี skipped test ให้เก็บชื่อและเหตุผล ตรวจว่าผลอ้างถึง candidate ล่าสุดของแต่ละ PR แล้วจึงรวบรวมหลักฐานเสนอ Gate 3

## 5. หลักฐาน
| เงื่อนไข | หลักฐาน |
| --- | --- |
| D1 | Route v1 และประวัติ Journal ใช้ golden fixtures และทดสอบ retention กับประวัติที่ยังเปิด |
| D2 | Record-only และการตรวจ prerequisites ผ่านชุด Governance ยืนยันกรณีถอนแล้วอนุมัติใหม่ต้องมี Gate 2 ใหม่ |
| D3 | Maintainer apply protected patches และ [Independent Review](../plans/plan-019-review.md) ปิด M-01 ถึง M-05 |
| FS-01 | Mutation ใช้ tier อย่างเดียวถูกจับโดย route-conflict tests |
| FS-02 | Mutation ตรวจ HEAD อย่างเดียวถูกจับเมื่อแก้ bytes แต่ HEAD เดิม |
| FS-03 | Mutation ใช้คำตัดสินล่าสุดแทนแต่ละ Gate และ mutation ละลำดับการถอนถูกจับโดย regression tests |
| FS-04 และ FS-05 | ส่งต่อ PR 2 ที่มี trace correlation กับ audit CLI |
| FS-06 | เทียบ exit code, stdout และ stderr กับ baseline 33 กรณีจาก 3 adapters และจับ synthetic exit-code mutation ได้ทั้งสาม |

macOS บน candidate ก่อนจัดชุดผ่าน Governance 34/34 และ suite 446 tests, OK, skipped 4 ด้าน Guard differential เทียบ baseline 10,222 คำตัดสิน พบ deny → allow 0 และ false positive ใหม่ 0 การตรวจ CA-1 counterexample ใช้ผลตัดสินสังเคราะห์ ได้ exit 1 ตามคาด ผล Ubuntu และ Windows รอ GitHub Actions หลังเปิด Draft PR การรัน W4 ในเครื่องเป็นหลักฐานเสริม เพราะ workflow เดิมรันชุดทดสอบและ evals แต่ไม่ได้เรียกสคริปต์ mutation ภายนอก
