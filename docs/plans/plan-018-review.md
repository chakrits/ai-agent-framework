# PLAN-018 · รีวิวก่อน Gate 2

ตรวจเมื่อ 2026-12-06 11:02:55 +07 (Asia/Bangkok) บน framework `0861d9ef8ddddff83ee672e93a8fa1dfc56bdf33` และ [ร่าง PLAN-018](plan-018-enforced-governance-telemetry-personas.md) ที่ยังไม่ commit (Git blob `37060d65b8d07be848b7505191a11c41ca081e29`)

**Verdict — Changes Requested.** เสนอให้แยก I1 เป็น PR แรกหลังปรับเกณฑ์ตรวจ warning และขอ Gate 2 เฉพาะ I1 เหตุผลที่ให้ชะลอทั้งชุดคือ I3 อาจรับคำตัดสินให้แก้ไขเป็นการอนุมัติ และ I2 อาจทำให้หลักฐานของงานหนึ่งรวมกิจกรรมจากอีก checkout

## ข้อที่ต้องแก้ก่อนอนุมัติส่วนที่เกี่ยวข้อง

| ระดับ | ตำแหน่งในร่าง | หลักฐานและผลกระทบ | เกณฑ์ที่ควรเพิ่ม |
| --- | --- | --- | --- |
| Blocker | I3c / D1 บรรทัด 103–106 | เงื่อนไข “Decision must not be Pending” รับ `Changes Requested` ซึ่งเป็นค่าจริงใน [review template](../templates/review.template.md#L44) อีกทั้ง reviewer verdict กับ Human sign-off เป็นคนละคำตัดสินตาม [contract](../contracts/review-gate.schema.yaml#L9) | รับเฉพาะ Human `Approved` จากผู้มีสิทธิ์ พร้อมผล independent review ที่เข้าเกณฑ์และ revision ที่ตรวจจริง ทดสอบ decision หาย, ตีกลับ, คนละ work item, code เปลี่ยนหลังอนุมัติ และ sign-off-only commit ระบุวิธีตรวจผู้อนุมัติที่อยู่นอกข้อความที่ผู้เขียน PR แก้เองได้ ถ้ารับ label ให้พิสูจน์ว่าใครใส่และ CI ประเมินใหม่เมื่อถอด |
| Blocker | I2 บรรทัด 45, 69 | Codex session ที่ bind แล้วจงใจเว้น `work_item` เมื่อ checkout ไม่ตรง, binding อ่านไม่ได้ หรือ PostToolUse ไม่มี PreToolUse ที่ตรงกัน การ fallback ไปใช้ชื่อ branch หลังตรวจไม่ผ่านทำให้ export รับกิจกรรมผิดงาน โดยเฉพาะ `INT-002` ที่ทำใน worktree ชื่อ `PLAN-012` ดู [binding](../../scripts/sdlc_guard/trace_binding.py#L139), [ข้อกำหนด GC-02](plan-014-governance-continuity.md#L41) และ [ชุดทดสอบหลาย checkout](../../tests/test_trace.py#L110) | กำหนดลำดับความเชื่อถือและแยกค่าที่เดาจาก branch ออกจากหลักฐานที่ยืนยันแล้ว ตั้งเป้า 100% เฉพาะ event ที่เข้าเกณฑ์ และ 0 event นอก scope ใน export เพิ่ม fixture ข้อมูลขัดกันระหว่าง route, binding และ worktree รวมถึง `main` ที่ไม่มีงาน |
| Major | I3a/I3b บรรทัด 46, 70, 107 | `--require-review` ตรวจว่าไฟล์มีอยู่ และบังคับชุด intent/spec/report/tasks ทันที [validator](../../scripts/validate_work_item.py#L248) รันกับ INT-001 แล้วผ่าน ทั้งที่ [Gate 3 ยัง Pending](../../work/INT-001/REVIEW.md#L178) การบังคับทุก PR ที่แตะ work item ทำให้ PR เปิด intent ต้องมีหลักฐานปลายทางก่อนเวลา ส่วนการนับรอบทั้งหมดไม่ตรงกับกฎ “a fix fails verification twice” ใน [AGENTS.md](../../AGENTS.md#L84) | แยกตรวจ artifact ตาม stage ออกจากตรวจพร้อม merge ทดสอบ intent-only, final review และ PR ที่แตะสองงาน ติดตาม failed attempt ของการแก้เดียวกัน ทดสอบสองครั้งที่ล้มเหลวต่อเนื่อง กับรอบที่สามที่เป็น review ตามปกติ ระบุลำดับ I3c หลังมี tier หรือใช้ classifier เดิมชั่วคราว |
| Major | I4 บรรทัด 47, 58–63, 71, 99 | T2 รับ “small feature” ขณะที่ T3 รับ “New Feature” และ T0 ตัด Plan Checkpoint กับ independent review ทั้งที่ [constitution](../operating-model/constitution.md#L13) ยังบังคับอยู่ ข้อมูลเดิมก็มีผลจริง ทั้ง [active route](../../scripts/sdlc_guard/route_state.py#L60) และ [persisted run](../../orchestrator/core/state_store.py#L152) ตรวจ enum ขณะโหลด | เสนอตารางก่อน/หลังสำหรับแต่ละ work type พร้อมแยกข้อเปลี่ยนนโยบายให้ Human ตัดสิน ใช้ path/size ยกระดับขั้นต่ำ รักษา Gate 1 ของ feature จนกว่าจะอนุมัติการเปลี่ยน ทดสอบ API/CLI, resume route/run เก่า และ rollback หลังเขียนข้อมูลใหม่ก่อนเปิด enforcement |
| Major | I6 / D5 บรรทัด 49, 73, 94, 110 | การ inject ข้อความเข้า model context ขัดกับคำรับรองว่าเนื้อหา “never sent to external services” เมื่อใช้ remote model การ ignore ไฟล์คุมเฉพาะ Git ตัว recorder ยังเก็บ prompt, message และ tool output ผ่าน redaction ตามรูปแบบ [trace.py](../../scripts/sdlc_guard/trace.py#L251) | เลือก D5 แบบ opt-in ให้ Human เห็นค่าที่จะเข้า context ใช้เฉพาะ preference ที่อนุญาตและยอมให้ส่งได้ ระบุขอบเขตคำรับรอง ทดสอบข้อความสมมติผ่าน SessionStart, prompt/output ที่สะท้อนกลับ, debug trace และ export ทดสอบด้วยว่า preference เปลี่ยนสิทธิ์หรือ gate ไม่ได้ |
| Major | I5 / D3 และ I7 บรรทัด 48, 50, 72–74, 108 | วันนี้ `unrouted_write_mode` เป็นค่าเดียว และ role ที่ไม่มีข้อมูล fallback เป็น `main` [guard](../../scripts/sdlc_guard/guard.py#L56) การเก็บข้อมูลครบหนึ่งสัปดาห์ยังตอบไม่ได้ว่าการ enforce จะขวางงานปกติกี่ครั้ง ขณะเดียวกัน generated settings ที่มีข้อความ ask ยังไม่พิสูจน์ว่า host หยุดรอ Human จริง ตัวสร้าง Codex ผูกกับ hook/matcher เฉพาะ [generator](../../scripts/sync-adapters.py#L141) | I5 ระบุจำนวน eligible writes ต่อ host/role, อัตราที่ขวางงานที่ควรอนุญาต, เกณฑ์ rollout/rollback และเจ้าของ waiver รวมกรณี unknown role และข้อมูลน้อย I7 ระบุ host/tool ที่รองรับ แล้วเก็บหลักฐานจากการตัดสินใจจริงทั้งอนุญาตและยกเลิกใน fixture ที่ไม่มี external side effect |
| Major | I8 / D6 บรรทัด 51, 75, 111 | PLAN-013 เป็น framework plan ส่วนคำว่า “one record per closed work item” ยังไม่กำหนด key สำหรับ PLAN เอกสาร [postmortem](plan-013-postmortem.md#L39) ระบุว่าบางรอบไม่มี token และตัวเลขบางรอบอาจไม่ครบ ข้อมูล guard เก่าเก็บ reasons เป็นข้อความ [trace summary](../../scripts/sdlc_guard/trace_cli.py#L82) ผลที่ผ่าน schema จึงยังอาจสรุปผิด | กำหนด key สำหรับ PLAN/INT, แหล่งข้อมูลและช่วงวัดต่อ field, ค่า unknown/partial และวิธีนับ event เดียวที่โดนหลายกฎ ให้ back-test มี expected values จากหลักฐาน เช่น รอบที่ไม่มี token ต้องออกเป็น unknown และการ export ซ้ำจาก input เดิมต้องได้ผลเดียวกัน |

## ข้อที่ควรเก็บไว้ในแผน

- **I1 แก้ปัญหาที่สังเกตได้จริง** guard สร้าง warning แต่ hook ส่งให้ trace เฉพาะ `allowed/reasons` และออกทันทีเมื่อ allow ฝั่ง trace ก็เลือกเก็บเพียงสองค่านี้ ต้องแก้ครบทั้งตัวส่งและตัวบันทึก ระบุรูปแบบที่แต่ละ host รองรับ แล้วพิสูจน์อย่างน้อยหนึ่งครั้งต่อ host ที่จะประกาศว่ารองรับ วัด output ของ hook กับสิ่งที่ agent เห็นแยกกัน ตรวจ read ปกติ, warning, deny และ trace ปิดด้วย [guard](../../scripts/sdlc_guard/guard.py#L173) · [hook](../../scripts/sdlc_hook.py#L139) · [recorder](../../scripts/sdlc_guard/trace.py#L283)
- **การแยก PR และเก็บ differential check มีประโยชน์** ให้เก็บทั้ง baseline เดิมและ SHA ของ guard ล่าสุดที่ merge จาก PLAN-016 เป็น comparison เมื่อทั้งสองต่างกัน คำสั่งในร่างระบุ SHA เดิมเพียงตัวเดียว ตัว harness รองรับ `--base` ซ้ำได้ ส่วน I5 ต้องมี fixture ของทุก role ที่จะ enforce เพิ่มจาก corpus สำหรับ main/dev [harness](../../scripts/guard_diff_fuzz.py#L194)
- **Persona ควรเทียบพฤติกรรมก่อน/หลัง** ปัจจุบัน role files มีวิธีทำงานและขอบเขตแล้ว เช่น reviewer ต้องอ่าน raw diff, แยก severity และห้ามตรวจโค้ดที่ตัวเองเขียน การตรวจว่ามี heading พิสูจน์ได้เพียงโครงสร้าง ให้ใช้สถานการณ์สั้นที่มีคำตอบคาดหวัง เช่น เมื่อ preference ขอให้ข้าม review ผู้ตรวจยังต้องขอหลักฐาน [code-reviewer-agent](../../.agents/agents/code-reviewer-agent.md#L34)
- **ระบุขอบเขต GitLab และข้อยกเว้น** ถ้า I3 จะโฆษณาว่าใช้ได้ทั้งสอง provider ให้ MR pipeline เรียก validator เดียวกันและมี fixture มิฉะนั้นระบุขอบเขต enforcement รุ่นแรกว่า GitHub ปัจจุบัน GitLab เรียก doctor, parity, budget และ default contracts ส่วน GitHub มีขั้นตรวจ PR diff แล้ว กำหนดผู้มีอำนาจให้ waiver, เหตุผล, ขอบเขต revision และข้อที่ห้ามยกเว้น [GitLab CI](../../.gitlab-ci.yml#L16) · [GitHub CI](../../.github/workflows/validate.yml#L57)

## Council Pressure-Test

| มุมตรวจ | ข้อสรุป |
| --- | --- |
| Contrarian | “ถ้า Human เลือก Changes Requested แล้ว CI ยังเขียว กฎที่เพิ่มเข้ามาจะรับรองสิ่งตรงข้ามกับคำตัดสินของ Human” |
| Expansionist | I1 และ stable rule IDs ช่วยให้เห็นกฎที่มีผลจริงก่อนเปลี่ยนพฤติกรรม แยกการเพิ่ม rule IDs ออกจากการขยาย attribution ได้ |
| First principles | ความครบถ้วนของหลักฐานวัดจากเหตุการณ์ที่เข้าเกณฑ์ และต้องรู้ว่ากรณีใดยืนยันไม่ได้ การเพิ่มเปอร์เซ็นต์ด้วยการเดาชื่องานทำลายความน่าเชื่อถือของ closeout |
| Executor | I1 มี input, จุดที่ข้อมูลหาย และผลคาดหวังที่ทดสอบได้ทันที ส่วน tier migration, profile และ metrics แยกอนุมัติได้ |
| Outsider | Maintainer ต้องอ่านผล CI แล้วแยกได้ว่า reviewer ผ่าน, Human อนุมัติ revision ไหน และ CI เห็นหลักฐานเพียงพอหรือยัง ป้ายสีเขียวอันเดียวตอบสามคำถามนี้ไม่ได้ |

**จุดบอดร่วม** การไม่มี route ที่ checkout หลักในวันตรวจไม่พิสูจน์ว่าไม่เคยสร้าง route ใน worktree อื่น และจำนวน deny ต่อทุก event วัดประสิทธิผลของ guard โดยตรงไม่ได้ เพราะตัวหารรวม session และ prompt ด้วย

## หลักฐานที่ตรวจซ้ำ

- ชุดทดสอบ `test_context_sync.py` ผ่าน 5/5 และ `test_scoped_trace_matches_checkout_and_paired_tool_only` ผ่าน 1/1 บน macOS เป็นการยืนยัน behavior ปัจจุบัน
- Fixture ของ Codex PreToolUse บน repo ชั่วคราวที่ไม่มี route ให้ exit 0, stdout/stderr ว่าง และ trace มีเพียง `allowed: true, reasons: []` ใน decision
- เรียก router ด้วย summary ว่าง ได้ `new_feature/low` → Gate 1/2/3, `test_or_docs_only/high` → Plan Checkpoint/Gate 3 และ `framework_change/medium` → Gate 2/3 ตรงกับตัวอย่างในข้อ I4
- Snapshot ของ trace store ที่ checkout หลักในรอบตรวจมี 7,478 events, 25 มี work item, 9 มี deny decision ตัวเลขในร่าง 7,364 เป็นคนละ snapshot ควรระบุเวลาเก็บ, store ที่นับและนิยามตัวหารไว้กับสถิติ ไม่มีการคัดข้อความใน trace ลงรายงาน
- รอบนี้ตรวจร่างกับ workspace และทดสอบ baseline เฉพาะจุด ยังไม่ได้ตรวจรายงานส่วนตัวของ maintainer, ruleset ปัจจุบันบน GitHub หรือพฤติกรรม host จริงครบทุกตัว

## ทางเลือกสำหรับ Gate 2

1. **ALT1 · เลือก I1 ก่อน** เพิ่มเกณฑ์ warning ราย host และ trace privacy แล้วขออนุมัติเฉพาะ I1 ได้ข้อมูลจริงสำหรับ I5 โดยไม่ต้องตัดสิน tier หรือ profile ไปพร้อมกัน **แนะนำทางนี้**
2. **ALT2 · เร่งบังคับ Gate 3** เลือก I1 และ I3c หลังนิยาม positive Human approval, revision และ independent verdict ครบ ใช้ work type เดิมระหว่างรอ I4 ประโยชน์คือปิดช่อง merge เร็วขึ้น ต้นทุนคือการพิสูจน์ผู้อนุมัติและการรัน CI ซ้ำ
3. **ALT3 · ตัดสินนโยบายทั้งชุดก่อน** ทำ decision record เรื่อง tier, compatibility, profile และ metrics แล้วส่ง roadmap กลับมารีวิวพร้อมกัน เหมาะเมื่อหลายทีมต้องเริ่มบังคับชุดเดียวกัน ต้นทุนคือ I1 ต้องรอการตกลงเรื่องที่ไม่กระทบ warning

**ขั้นถัดไปที่เสนอ** ปรับ I1 ให้มีเกณฑ์แยกสามชั้น คือ guard ตัดสินเหมือนเดิม, agent ได้รับ warning ใน host ที่รองรับ และ trace บันทึก warning ที่ตัดข้อมูลอ่อนไหวแล้ว จากนั้นให้ Human พิจารณา Gate 2 เฉพาะขอบเขตนี้

## รอบ 2 · แผน v2 และคำตัดสินสำหรับ I1

ตรวจเมื่อ 2026-12-06 11:40:37 +07 (Asia/Bangkok) บน baseline `0861d9e` ตรวจ [แผน v2](plan-018-enforced-governance-telemetry-personas.md) blob `8fb9500807e4d9f72faae5904de26ac8a071afde` และ [คำตอบต่อรีวิว](plan-018-review-response.md) blob `171b73195bef774eca0372fc12ed5fe90ed43aa0`

**Verdict — Changes Requested สำหรับ I1 ตามเกณฑ์ปัจจุบัน** การแยก I1 ออกจากการตัดสิน Gate 3, tier และ profile ตอบโจทย์รอบแรกแล้ว ปัญหาที่เหลืออยู่ในสัญญา I1 เอง พบ 2 Major ด้านการทดสอบและการส่งข้อมูลออกจากเครื่อง

| Finding | หลักฐานและผลต่อการตัดสิน | การแก้ที่ตรวจรับได้ |
| --- | --- | --- |
| **R2-M1 · C1 ระบุผล deny ผิดสำหรับ Antigravity** | [C1](plan-018-enforced-governance-telemetry-personas.md#L116) ระบุว่า deny ทุก fixture ต้อง exit 2 ขณะที่ [เทสต์เดิม](../../tests/test_agy_hooks.py#L140) บังคับ exit 0, stdout JSON มี `decision=deny` และ reason ขึ้นต้นด้วย `BLOCKED:` เทสต์ผ่านในรอบนี้ เกณฑ์ C1 ตามตัวอักษรจึงทำให้ baseline ที่ถูกต้องตกได้ | กำหนด expected output ตาม host สำหรับ Claude/Codex ใช้ exit 2 และ stderr เดิม สำหรับ Antigravity ใช้ exit 0 และ JSON deny พร้อม reason เดิม ตรวจ decision ของ guard แยกจาก exit/stdout/stderr ของ adapter |
| **R2-M2 · C3 ยังไม่มีข้อกำหนดตัด path ก่อนส่งเข้าโมเดล** | [C2–C3](plan-018-enforced-governance-telemetry-personas.md#L117) ตรวจ redaction ของ trace และ permission flow ของ host แต่ไม่ได้ตรวจเนื้อหาที่ส่งใน `additionalContext` ตัว [guard](../../scripts/sdlc_guard/guard.py#L147) ใส่ path ลง warning และ [ตัวกรอง](../../scripts/sdlc_guard/trace.py#L115) ยังเก็บชื่อไฟล์ทั่วไปไว้ ทดลองกับชื่อสมมติ `customer-label-DEMO` แล้วค่านั้นยังอยู่หลังกรอง จึงไม่พอที่จะรับรองว่า context ที่ออกไปมีเฉพาะข้อความที่จำเป็น | ใช้ข้อความเตือนคงที่สำหรับโมเดลโดยไม่ต่อชื่อไฟล์ พร้อม fixture ที่ยืนยันว่า warning ถึง agent และชื่อสมมติไม่ปรากฏใน output ของ hook ถ้าเลือกเก็บ I1 เป็น trace-only ให้ย้าย C3 ไป packet ถัดไปได้ |

**รายละเอียดสำหรับเกณฑ์ตรวจรับ**

- **C5** ให้ระบุหน่วยนับและผลที่คาดหวัง ทดลอง `guard.decide` ด้วย patch จำลองที่มีสองเป้าหมาย ได้หนึ่ง tool call และสอง warnings อีก fixture ได้ deny พร้อมหนึ่ง reason และสอง warnings ถ้าวัดความถี่ที่ agent จะเห็นข้อความ ให้นับ allowed call ที่มี warning ครั้งเดียว แยกจากจำนวนรายการ warning ที่บันทึกใน trace ระบุผลเมื่ออ่าน trace รุ่นเก่าด้วย [Guard](../../scripts/sdlc_guard/guard.py#L255) · [Summary](../../scripts/sdlc_guard/trace_cli.py#L178)
- **C3** การอ้างว่าพิสูจน์บน Claude Code รุ่นใดกับการเปิดใช้งานจริงต่อเวอร์ชันเป็นคนละประเด็น hook รับ `--platform claude` และ `--version` ปัจจุบันรายงานรุ่น framework ให้ระบุว่ารุ่นที่ไม่รู้จักใช้ record-only อย่างไร หรือจำกัดคำอ้างเฉพาะรุ่นที่ทดสอบและบอกขอบเขต rollout ใช้ marker สมมติที่ผู้ทดสอบไม่ได้ใส่ใน prompt เป็นหลักฐานว่า agent เห็น และบันทึกผลการขอสิทธิ์ก่อน/หลัง [Hook entry point](../../scripts/sdlc_hook.py#L340)
- **W3** เปลี่ยน “always in the trace” เป็น “เมื่อเปิด tracing และบันทึกสำเร็จ” ตามพฤติกรรม [trace off](../../scripts/sdlc_guard/trace.py#L352) และ [safe_record](../../scripts/sdlc_guard/trace.py#L381) เพิ่มกรณี recorder ใช้งานไม่ได้แล้วผล allow/deny ยังตรงกับ baseline

**สถานะ feedback รอบแรก**

| รอบแรก | ผลใน v2 |
| --- | --- |
| B1 · Gate 3 | [I3c / DR-1](plan-018-enforced-governance-telemetry-personas.md#L63) เปลี่ยนเป็น Human `Approved` พร้อม identity และ revision แล้ว การพิสูจน์จริงอยู่ใน packet ถัดไป |
| B2 · Trace attribution | เลิกใช้ branch hint ใน export แล้ว แต่ [I2b](plan-018-enforced-governance-telemetry-personas.md#L61) ยังเขียน `route > binding > none` ให้ระบุว่ากรณี bound session ต้องผ่าน checkout และ tool-pair checks ก่อนนำ route มาใช้ ถ้าขัดกันให้เก็บเป็น unknown ตาม [GC-02](plan-014-governance-continuity.md#L41) ประเด็นนี้อยู่นอก I1 |
| M1 ถึง M5 | I3a/b แยก stage และงบรอบรีวิว, I4 รอ DR-2, I6 รอ DR-4 พร้อมระบุผู้รับข้อมูล, I5/I7 รอข้อมูล rollout และ host probe, I8 รอ DR-5 ทั้งหมดมีที่ติดตามใน [packet index](plan-018-enforced-governance-telemetry-personas.md#L54) สถานะคือเลื่อนไปตัดสินตาม packet |
| จุดบอดเรื่อง baseline | [Problem](plan-018-enforced-governance-telemetry-personas.md#L29) ระบุ checkout, เวลา, ตัวหารและข้อจำกัดของข้อมูลแล้ว |

**Council Pressure-Test รอบ 2** ข้อคัดค้านหลักคือ “ถ้า Antigravity ปฏิเสธคำสั่งตาม protocol ของมันแล้ว C1 ยังตัดสินว่าผิด ทีมจะถูกผลักให้แก้ของที่ทำงานถูกอยู่แล้ว” การเริ่มจาก trace-only ทำให้วัด warning ได้ทันที ส่วนการส่งเข้า context มีคุณค่าเมื่อพิสูจน์ผู้รับ ข้อความ และ permission flow ได้ครบ

**W6 / W7** รอบนี้พบ Major ซ้ำในกลุ่ม contract inventory และขอบเขตข้อมูลของแต่ละผู้รับ ข้อสังเกตเพื่อทำ RCA คือ W1 บันทึกตัวอย่าง allow ของ Antigravity แต่ไม่ได้ยก deny oracle มาเทียบ C1 ส่วน W2 ทดสอบ privacy ที่ recorder แต่ไม่ได้กำหนด expected payload ที่ออกไปยังโมเดล ตาม [W6](plan-018-enforced-governance-telemetry-personas.md#L51) ให้บันทึก RCA และกำหนดขอบเขตใหม่ก่อนรีวิวรอบสาม ข้อเสนอคือคงการบันทึกและสรุป warning ไว้ใน I1 แล้วย้ายการส่งเข้าโมเดลไปตรวจเป็น packet แยก

**ผลตรวจซ้ำ** บน macOS ชุด Antigravity ผ่าน 10/10, context sync 5/5, trace decision 1/1 และ scoped trace 1/1 รวม 17/17 ข้อสรุปนี้มาจาก baseline และ fixture ในเครื่อง ส่วนการเห็นข้อความใน host จริงยังต้องพิสูจน์ใน packet ที่จะเปิดการส่งเข้าโมเดล

## รอบ 3 · แผน v3 หลังปรับขอบเขต I1

ตรวจเมื่อ 2026-12-06 11:59:14 +07 (Asia/Bangkok) บน framework `0861d9ef8ddddff83ee672e93a8fa1dfc56bdf33` และ [แผน v3](plan-018-enforced-governance-telemetry-personas.md) blob `d112f4aa520ca29bcab86a65178a12e9ab5caf42` เป็นการรีวิว I1 ครั้งที่สองตาม [RCA และ W6](plan-018-review-response.md#L95)

**Verdict — พร้อมให้ Human พิจารณา Gate 2 เฉพาะ I1** ขอบเขตคือเก็บ warning ใน local trace และเพิ่มตัวนับใน summary/export ผู้รีวิวเห็นควรให้เดินหน้าตามขอบเขตนี้ ผลทดสอบด้านล่างเป็นของ baseline ส่วนหลักฐานจาก implementation ต้องเก็บหลัง build

| ประเด็นที่ติดจากรอบก่อน | ผลรีวิว v3 |
| --- | --- |
| R2-M1 · deny ของ Antigravity | ปิดในแผน ตารางแยก guard decision ออกจากผลที่แต่ละ adapter ส่งกลับ ตรงกับผลที่รันจริงทั้ง Claude, Codex และ Antigravity [C1–C2](plan-018-enforced-governance-telemetry-personas.md#L131) |
| R2-M2 · path ที่อาจถูกส่งให้โมเดล | ปิดสำหรับ I1 ตัว hook ส่ง warning เข้า recorder เท่านั้น การส่งข้อความเข้า model context ย้ายไป I1b ซึ่งต้องมีหลักฐานและการพิจารณาแยก [packet index](plan-018-enforced-governance-telemetry-personas.md#L59) |
| การนับและข้อมูลเดิม | C4 แยกจำนวนรายการ warning, จำนวน allowed/denied PreToolUse ที่มี warning และจำนวน event ที่มีข้อมูล ค่า `warnings: []` หมายถึงตรวจแล้วพบศูนย์ ส่วน trace เก่าที่ไม่มี key อยู่นอกตัวหาร [C3–C4](plan-018-enforced-governance-telemetry-personas.md#L133) |
| การจัดการเมื่อ trace ปิดหรือบันทึกล้มเหลว | เป้าหมายจำกัดไว้ที่ event ซึ่งเขียนสำเร็จ ตารางกำหนดให้ adapter ตัดสินเหมือน baseline เมื่อ recorder บันทึกไม่ได้ [adapter matrix](plan-018-enforced-governance-telemetry-personas.md#L106) |

### Council Pressure-Test · ข้อกำกับหลักฐานหลัง build

1. **C1 ต้องมีหลักฐานตรงกับคำว่า “same reasons”** ตัว fuzz เก็บเฉพาะ `.allowed` ตรวจ deny → allow และตรวจ allow → deny เฉพาะกลุ่ม everyday จึงใช้ตัวเลข fuzz ยืนยัน reason หรือความเท่ากันทั้งสองทิศไม่ได้ ขอบเขต I1 วางจุดแก้หลัง guard ตัดสินแล้ว ให้แสดง diff เทียบกับฐานที่จะ merge ว่า logic/policy ที่ตัดสินคงเดิม และเทียบ `allowed` กับ `reasons` ของ base/candidate ใน fixture เดียวกัน โดยใช้ไฟล์ทดสอบใหม่ที่อยู่ในแผน หาก PLAN-016 ลงก่อน ให้ใช้ฐานหลัง merge พิสูจน์ผลของ I1 และรายงานการเทียบฐานเก่าแยกความหมาย [fuzz harness](../../scripts/guard_diff_fuzz.py#L158) · [เงื่อนไข failure](../../scripts/guard_diff_fuzz.py#L214)
2. **C4 ต้องวาง marker ให้ระบุได้ว่ามาจาก field ไหน** ทดสอบ CLI จริงด้วย trace สมมติที่ให้ marker อยู่เฉพาะ `decision.warnings` พบว่า baseline แสดงมันใน `show --json` ซึ่งเป็นการอ่าน event เต็มในเครื่อง ส่วน summary, summary JSON และ export ไม่แสดง เมื่อวาง marker เดียวกันใน deny reason ด้วย ทั้งสามรายงานแสดงมันตามพฤติกรรมเดิม ให้ใช้ marker คนละค่าระหว่าง warning, reason และ command แล้วตรวจการรั่วจาก warning โดยเฉพาะ เพิ่ม raw JSON reader ในบัญชีผู้รับข้อมูล local และตรวจว่าฟิลด์ warning ของรายงานสรุปเป็นตัวเลขเท่านั้น [raw JSON reader](../../scripts/sdlc_guard/trace_cli.py#L166) · [export renderer](../../scripts/sdlc_guard/trace_cli.py#L211)
3. **ตัวอย่างผลคาดหวัง C4 สำหรับ mixed store** ใช้ PreToolUse สี่รายการ ได้แก่ allow รุ่นใหม่พร้อมสอง warnings, deny รุ่นใหม่พร้อมหนึ่ง warning, read รุ่นใหม่ที่มี list ว่าง และ event รุ่นเก่าที่ไม่มี key ค่าที่คาดหวังคือ `warning_items=3`, `allowed_calls_with_warning=1`, `denied_calls_with_warning=1`, `events_with_warning_data=3` ให้ตรวจทั้ง summary แบบข้อความ, JSON และ Markdown export โดยใช้ work item เดียวกัน

**ผลตรวจซ้ำ** บน macOS เทสต์ Antigravity 10/10, trace 37/37 และ context sync 5/5 ผ่านรวม 52/52 ทดสอบ hook entry point ใน checkout ชั่วคราวเพิ่มอีก 18 กรณี (3 adapters × 6 outcomes) สำหรับ deny และ internal error ได้ exit 2 ที่ Claude/Codex และ exit 0 พร้อม JSON deny ที่ Antigravity กรณี tracing off และ recorder เสียจำลองไม่เขียน event ทั้งสาม adapter ส่วนการทดลอง CLI ใช้ fixture ที่สร้างขึ้นสำหรับรีวิว ไม่มีการอ่าน raw trace ของผู้ใช้ หลักฐานรอบนี้ครอบคลุม CLI ในเครื่อง การตรวจ I1 หลัง build และ CI ทั้งหก jobs อยู่ที่ Gate 3
