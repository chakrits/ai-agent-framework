---
plan_id: PLAN-019
packet: E1
work_type: framework_change
risk_tier: high
status: draft_pending_gate_2
baseline: 3eb38949226883ad7578f44578233009f78f3453
release: v0.8.1
---

# PLAN-019 — หลักฐานการเลือกเส้นทางและการเริ่มงาน

## Human decision requested

ขอ Gate 2 สำหรับ E1 ตาม ALT2 ให้ผู้ตรวจย้อนจากคำสั่งเขียนที่ Guard เห็นไปถึงเหตุผลเลือกเส้นทาง ข้อกำหนดฉบับที่ผูกไว้ และการตัดสินใจของ Human ได้ แม้เปลี่ยน stage หรือ clear route แล้ว

- D1 เก็บประวัติใน checkout เท่านั้น เปิดใช้กับงานใหม่ที่เลือกบันทึกหลักฐาน รองรับ route v1 และคำสั่งเดิมทั้งหมด ไม่มี Gate เพิ่ม ไม่มีการอนุมัติอัตโนมัติ
- D2 ให้ Human บันทึก Gate ผ่าน CLI เดิมใน interactive terminal แยกสถานะการบันทึกออกจากการตรวจเทียบหลักฐานต้นทางของผู้ตรวจอิสระ
- D3 ให้ผู้ตรวจอิสระดูแล fixtures และตรวจ code/security ก่อน Gate 3 ส่วนการแก้และ commit ไฟล์ protected ให้ Maintainer ดำเนินการตาม policy

Excluded: ไม่เปลี่ยนสิทธิ์ การตัดสิน Guard หรือ adapter ไม่ดึงแชต ไม่เก็บ prompt หรือเหตุผลภายในโมเดล ไม่เติมประวัติย้อนหลัง ไม่อ้างว่าการผูกเอกสารพิสูจน์การอ่าน ไม่ทำระบบยืนยันตัวตนหรือ CI Gate 3 ของ [PLAN-018 I3c](plan-018-enforced-governance-telemetry-personas.md) และไม่แก้การระบุเจ้าของ event ของ I2b

## W1 Contract inventory

| Baseline contract | Current behavior | Proposed delta and compatibility |
|---|---|---|
| [Router](../../orchestrator/core/router.py) และ [routing](../workflow/dynamic-routing.md) | classify_and_route ให้ risk และ stages ส่วน init รับ type และ tier จากผู้ใช้ | เก็บ input แบบ enum, เหตุผลจากรายการที่กำหนด, ผล router และเส้นทางที่เลือกแยกกัน ถ้าขัดกับ [constitution](../operating-model/constitution.md) แสดง conflict ห้ามแก้ tier เงียบ ๆ |
| [Route CLI](../../scripts/sdlc_route.py) และ [schema v1](../contracts/active-route.schema.json) | init ใส่ approval_ref ได้เอง approve เปลี่ยน ref กับ stage ส่วน clear ลบ state | เพิ่มตัวเลือกบันทึกเหตุการณ์ใน CLI เดิม แยก journal v1 ใน .sdlc/governance/ ไม่เพิ่ม field ใน route v1 ไม่แปลง ref เดิมเป็น Gate ที่ตรวจแล้ว |
| [Guard](../../scripts/sdlc_guard/guard.py) และ [hook](../../scripts/sdlc_hook.py) | Guard โหลด route ตอนตัดสิน แล้ว hook ส่งผลให้ Trace | ส่ง digest ของ route ที่ใช้จริงและชนิด write ที่ Guard รู้จักไปยัง recorder ห้ามโหลด route ใหม่แทนค่าขณะตัดสิน |
| [Trace](../../scripts/sdlc_guard/trace.py) และ [event schema](../contracts/trace-event.schema.json) | decision มีผล เหตุผล และ warnings ของ I1 | เพิ่ม optional evidence_id และสถานะจำกัดค่า อ่าน event เก่าได้ แสดง unknown เมื่อไม่มีหลักฐาน คง summary/export เดิม |
| [Trace CLI](../../scripts/sdlc_guard/trace_cli.py) | summary แสดงสถิติ | เสนอ python3 -B scripts/sdlc_trace.py audit --work-item PLAN-019 สำหรับดู timeline ในเครื่อง แยกแต่ละ run และ checkout |

### Adapter × outcome

ทุกช่องอ้างถึงข้อมูลที่เพิ่มเข้า audit เฉพาะ hook ที่ host ส่งจริง คง exit code, stdout, stderr และ permission flow ของ adapter เดิม

| Adapter | Allow | Warning | Deny | Internal error | Tracing off | Recorder failure |
|---|---|---|---|---|---|---|
| Codex | attempt_allowed | นับ warning แบบ I1 | attempt_denied | unknown หากขาด event | ไม่มี write event | incomplete หากจับคู่ไม่ได้ |
| Claude Code | attempt_allowed | คง warnings_total | attempt_denied | unknown หากขาด event | ไม่มี write event | incomplete หากจับคู่ไม่ได้ |
| agy | attempt_allowed เมื่อมี hook | คงผลเดิม | attempt_denied เมื่อมี hook | unknown หากขาด event | ไม่มี write event | incomplete หากจับคู่ไม่ได้ |

### รูปแบบหลักฐานและลำดับเวลา

1. Human ใช้ init พร้อม --reason-code และ --artifact ซ้ำได้ สร้าง run_id ใหม่และ snapshot ก่อนเริ่มงาน ระบุ work_id, checkout_id แบบสุ่ม, branch fingerprint, full HEAD, time +07:00, stage, role, scope digest, work_type, requested risk, tier, reason_code และแหล่ง human_selected หรือ router_observed เฉพาะผลที่ได้จากการเรียกจริง เก็บ rule code เช่น framework_path, schema_change, docs_only หรือ manual_override พร้อมประเภทไฟล์ที่ตรวจพบ ห้ามเดาข้อมูลจากชื่อ branch หรือใช้ผล replay แทนเหตุการณ์เดิม
2. ผูก AGENTS.md, constitution, dynamic-routing, router.py, policy.json และเอกสารอนุมัติที่เลือก เช่น plan กับ addendum หรือ intent กับ spec เก็บ repo-relative path ที่อนุญาต, SHA-256 ของ bytes บนดิสก์, Git blob เมื่อมี, สถานะ clean/dirty/untracked และเวอร์ชัน format เก็บ hash ของเอกสาร draft ได้ แต่ผู้ตรวจต้องมีต้นฉบับจึงเทียบได้ ไม่คัดลอกเนื้อหา
3. Human ใช้ approve --gate gate-2 --ref <reference> กับ snapshot ที่แสดงให้ตรวจ กำหนด checkpoint, gate-1, gate-2, gate-3 แยกรายการ เก็บ hash ของ reference, decision, scope และ snapshot_id หลังคำสั่งสำเร็จเท่านั้น การบันทึก Gate ก่อนหน้าและ Gate 3 ใช้โหมด record-only ไม่เลื่อน stage การปฏิเสธหรือถอนใช้ record-only และทำให้หลักฐานเดิมใช้รับรองงานถัดไปไม่ได้ ไม่มีผลแทนการระงับสิทธิ์ใน Guard
4. init/approve/stage/clear สร้าง event มีลำดับต่อ run, previous hash และ event hash เขียนภายใต้ lock แบบ atomic ห้ามเขียนทับประวัติ แยก pending กับ committed พร้อม digest ก่อนและหลัง เมื่อ crash, lock ชน, sequence ขาด หรือ active state ไม่ตรง ให้แสดง incomplete ไม่มีการนำ ref ล่าสุดมาเติมช่องว่าง clear ปิด run และเก็บประวัติตาม retention
5. เมื่อ Guard ตรวจ write ให้ผูก snapshot กับ PreToolUse ผ่าน evidence_id ที่สร้าง ณ จุดตัดสิน ตรวจ binding ของ session, checkout, work_id และ route digest หากไม่ตรงให้ unknown ห้ามใช้ branch เป็น fallback ใน audit จับคู่ผลหลังทำด้วย session + checkout + tool_call_id ที่ไม่ซ้ำเท่านั้น แสดง first_observed_attempt, first_allowed และ tool_success แยกกัน ผลสำเร็จของ tool ยังยืนยันไม่ได้ว่าไฟล์เปลี่ยนจริง
6. audit เรียงตามลำดับที่บันทึกและความสัมพันธ์ของ ID แยก gate ที่ต้องผ่านก่อนเริ่มตามประเภทงานออกจาก Gate 3 ตอนส่งมอบ ห้ามใช้ approval ภายหลังรับรองคำสั่งก่อนหน้า การเปลี่ยน HEAD, scope, policy หรือเอกสารที่ผูกไว้ก่อน write ให้ stale จนทบทวน snapshot ใหม่ การเปลี่ยนหลังเหตุการณ์แสดง current_drift แยกจากผลในอดีต
7. แสดง reference_only สำหรับ ref ลอย, recorded สำหรับ journal จาก CLI, corroborated เฉพาะเมื่อผู้ตรวจส่ง --evidence-file จากแหล่งอิสระที่ตนเชื่อถือและตรงทั้ง decision, gate, work_id, snapshot digest, ref hash และลำดับก่อน write ไฟล์เทียบต้องมี approver ID และเวลาอนุมัติ รายงานระบุชัดว่าเป็นการเทียบข้อมูลกับแหล่งที่ผู้ตรวจเลือก ไม่ยืนยันตัวตนหรือลายเซ็น อุปกรณ์ที่เขียน journal ได้อาจสร้างประวัติใหม่ทั้งชุดได้

ตัวอย่างผลที่คาดหวังสำหรับ fixture งาน Framework

~~~text
route    framework_change / framework_path / human_selected
rules    AGENTS.md + constitution + dynamic-routing + router + policy
scope    plan + addendum / snapshot S1 / baseline B1
gate     Gate 2 recorded / independent evidence missing
write    first observed attempt denied / no allowed attempt observed
release  Gate 3 not observed
result   incomplete
~~~

## W2 Behavioral criteria

| ID | Required behavior | Negative or boundary | Independent oracle and evidence | Mutation |
|---|---|---|---|---|
| URD-01 / FS-01 | type, reason และ scope → เทียบตาราง routing → แสดงที่มาพร้อม Gate ที่ต้องใช้ | framework medium ที่ขัดกฎให้ conflict ส่วน docs-only ใช้ checkpoint | QA ทำ golden matrix จาก constitution ครบทุกประเภท รวม new feature ที่ต้องมี Gate 1 และ 2 | ใช้ tier ที่ส่งมาอย่างเดียว |
| URD-02 / FS-02 | manifest → hash ไฟล์จริง → ระบุฉบับตอนอนุมัติ | เปลี่ยน addendum หนึ่ง byte ก่อน write ให้ stale แม้ HEAD เดิม เปลี่ยนหลัง write ให้ current_drift | fixture clean, dirty, untracked เทียบ digest ที่กำหนดจากเครื่องมือแยก | ตรวจ HEAD อย่างเดียว |
| URD-03 / FS-03 | gate events → ตรวจลำดับและแหล่ง → แสดงสถานะราย Gate | ref ว่าง, init มี ref, ถอน, ซ้ำ, ผิดงาน, approval มาช้า ต้องไม่ corroborate | QA เทียบ timeline ที่กำหนดเองกับผล CLI และตรวจว่า record-only ไม่แก้ route | ใช้ ref ล่าสุดทุกคำสั่ง |
| URD-04 / FS-04 | decision + binding → ผูก attempt กับ snapshot เดียว → แยก deny, allow, result | session ข้าม checkout, tool ID หายหรือซ้ำ, route เปลี่ยนกลางคำสั่ง, compact, clear แล้ว init ใหม่ ต้องไม่จับคู่ผิด | replay สอง worktree ที่ชื่อ branch คล้ายกันและ event สลับเวลา คาด false link 0 | join ด้วย work_id อย่างเดียว |
| URD-04 / FS-05 | audit → คืน exit 0 เมื่อหลักฐานก่อนเริ่มครบและเทียบตรง มี allowed attempt พร้อมผลสำเร็จ | exit 1 เมื่อข้อมูลขาด, ไม่มี event, stale หรือ conflict และ exit 2 สำหรับ input ผิดรูปแบบหรือเกินเพดาน | fixtures v1 เดิม, tracing off, truncated journal, concurrent writers และไฟล์เทียบปลอมที่ field ไม่ตรง | นับ allowed แทน success |
| URD-04 / FS-06 | ทุก adapter → เทียบผลเดิม byte ต่อ byte → ไม่มีการเปลี่ยนสิทธิ์ | disk full, malformed input, permission denied, timeout และ marker ต้องไม่รั่วหรือทำให้ deny กลายเป็น allow | subprocess เปรียบเทียบ baseline กับ candidate ทุกช่องใน W1 | บังคับ recorder exception เปลี่ยน exit code |

### Recipient × payload

| Recipient | Permitted payload | Marker check |
|---|---|---|
| Local journal | metadata ตาม allowlist และ hash เท่านั้น | ฝัง marker ใน prompt, ref, absolute root, เนื้อหา spec และ stderr ต้องไม่พบใน record |
| Trace ส่วนที่เพิ่ม | opaque ID กับ enum | ห้ามมี marker หรือ path ใน field ใหม่ |
| Human local audit | gate, เหตุผลแบบ enum, path ที่ตรวจแล้ว, digest, timeline และช่องว่าง | ไม่มี raw ref, prompt, error text หรือ approver ID |
| Model, CI, PR และ export เดิม | ไม่มี payload ใหม่อัตโนมัติ ใช้ตารางสรุปที่ Human ตรวจแล้วใน digest | marker ใหม่ 0 ครั้งและไม่แนบ raw trace |

## W3 Claim scope and resource bounds

ตรวจ source ที่ baseline ข้างต้นตาม W1 ยังไม่มีผล runtime ของ E1 ชุดทดสอบใช้ข้อมูลสังเคราะห์และ temporary checkout เท่านั้น ไม่อ้างความครบถ้วนของ shell ที่ Guard ตรวจไม่พบหรือ host ที่ไม่มี hook

| Data path | Proposed bound per invocation | Overflow behavior |
|---|---|---|
| Snapshot | รวมไม่เกิน 16 ไฟล์ ไฟล์ละ 256 KiB รวม 1 MiB เฉพาะ regular file ใน repo ที่อนุญาต | ปฏิเสธ traversal, symlink, path นอก scope, binary และไฟล์เกินเพดาน ระบุ incomplete ห้าม hash แค่บางส่วน |
| Journal | 16 KiB ต่อ event, 8 MiB ต่อ checkout, อายุไม่เกิน retention ของ trace เมื่อทำ maintenance | เมื่อเต็มหยุดบันทึก แจ้งช่องว่างใน audit ไม่ลบข้อมูลที่ยังไม่หมดอายุและไม่เปลี่ยนผล Guard |
| Audit | อ่านแบบ streaming สูงสุด 32 MiB รวมทุก input, ไฟล์เทียบไม่เกิน 64 KiB | exit 2 ไม่รายงานผลสำเร็จจากข้อมูลบางส่วน |
| Write hook | ไม่เรียก network หรือ subprocess เพิ่ม ใช้ budget เพิ่ม p95 ไม่เกิน 50 ms จาก 100 รอบเทียบ baseline ใน fixture เดียวกัน | เกิน budget ให้หยุด rollout และรายงาน Gate 3 ห้ามข้าม Guard |

## W4 Self-review and execution

Monotonicity: CA-1 ทุกคำสั่งที่ baseline ปฏิเสธต้องถูกปฏิเสธต่อ เก็บ corpus กับ seed และผลเทียบ ต้องมี base-deny → candidate-allow เท่ากับ 0 และ false positive ใหม่ 0 ตรวจ counterexample ด้วย candidate จำลองที่ปล่อยผ่านคำสั่งต้องห้ามหนึ่งรายการ ชุดทดสอบต้องจับได้

Shortcut: เทียบเส้นทางไม่มี route, legacy ref, tracing off, recorder fail, early deny และ override กับฐานเดิมทั้งผลอนุญาต ข้อความ และ exit code ไม่ให้ความล้มเหลวของ audit ข้ามการตัดสินเดิม

1. หลัง Gate 2 ตรวจ diff กับ PLAN-016 และ PLAN-018 ล่าสุด ยืนยัน worktree, route และ binding ก่อนเริ่ม ให้ QA ทำ tests/test_governance_evidence.py กับ golden cases และบันทึก RED ก่อนเขียน behavior
2. แยก PR ที่ทดสอบได้เองตามลำดับ (a) journal และ CLI ใน scripts/sdlc_route.py กับ scripts/sdlc_guard/governance_evidence.py และ schema ใหม่ใน docs/contracts/ (b) decision และ trace ตาม W1 พร้อม schema และ trace_cli (c) คู่มือพร้อมตัวอย่าง audit ใน docs/guides/ แยก PR เพิ่มเมื่อเกิน 1,000 บรรทัด ให้ Maintainer รับ protected patch ทุกครั้ง
3. รัน verification ด้านล่างและ mutation ทุกแถว ขอ independent code/security review ใน docs/plans/plan-019-review.md ตรวจ Linux, macOS และ Windows แยกผลจริงกับส่วนที่ยังไม่ได้ทดสอบ
4. เตรียม docs/handoff/plan-019-digest.md ผูก D1–D3 และ FS-01–06 กับหลักฐาน พร้อม trace export ที่ตรวจข้อมูลแล้วก่อน Gate 3 ขออนุมัติ commit และ external actions แยกตามกฎ
5. Rollback เมื่อพบ false link, marker รั่ว หรือเปลี่ยนผล Guard ให้หยุด rollout และ revert ตามลำดับย้อนกลับผ่าน PR ตรวจว่า route v1 และ trace เดิมยังอ่านได้ เก็บ journal ตาม retention ไม่ rewrite ประวัติ

~~~bash
python3 -B scripts/validate-pr-governance.py --plan-file docs/plans/plan-019-governance-evidence.md
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -v
SDLC_TRACE_LEVEL=off python3 -B evals/run_evals.py --mode contract
python3 -B scripts/validate-contracts.py --check-defaults
python3 -B scripts/sync-adapters.py --check
python3 -B scripts/validate-context-budget.py
python3 -I scripts/guard_diff_fuzz.py --base 3eb38949226883ad7578f44578233009f78f3453 --n 3000 --seed 7
git diff --check
~~~
