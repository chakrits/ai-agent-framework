---
plan_id: PLAN-012
parent_plan: PLAN-010
wave: 2
work_type: framework_change
risk_tier: high
status: merged
baseline: 9ed1709cd0ce669c892339d83dfc9ca3a3f56b19
---

# PLAN-012 · Wave 2 Runtime Verifier & Landing Page Pilot

**Goal** ให้ reviewer ตรวจย้อนจาก work item ไปถึง app repo, Git revision และผล smoke test ที่ตรวจซ้ำได้ โดยใช้ landing page ใน Git repo จำลองหนึ่งแห่ง

**Route** Framework Change → Human Gate 2 → implement/test → Human Gate 3

**Tracking** [Issue #13](https://github.com/chakrits/ai-agent-framework/issues/13) · [Wave 1 merged](https://github.com/chakrits/ai-agent-framework/pull/18) · [ADR-001](../adr/ADR-001-workspace-boundaries.md)

**Revision** ร่างนี้ตอบ [REV-012](plan-012-review.md) ที่ตรวจร่าง SHA-256 `10547ea9eb840555707ad56d0ebd6f19e1951104e0ccb0f0f1552f96b067e772` ใช้ path เดิมของไฟล์แผนเพื่อรักษาลิงก์จากรีวิว เลขบรรทัดใน REV-012 อ้างร่างเดิม

## 1. Scope และลำดับส่งมอบ

- เลือก execution scope **B เฉพาะ Runtime Verifier + HTML pilot** จาก [PLAN-010 §4.2](plan-010-workspace-and-runtime-architecture.md) Verifier ทำงานแบบ host-only CLI และอ่าน checkout เพื่อยืนยันหลักฐาน ส่วนการรัน smoke test ทำโดย operator และ reviewer ใน repo ของแอป
- **PR แรก** ส่ง verifier, registry, กฎ Git/Docker ignore, regression และ artifacts ของ pilot ใน framework repo หน้า HTML และ smoke test มี commit อยู่ใน Git repo ลูก
- **G8 เป็น Framework Spec, Gate 2 และ PR แยก** ส่ง pilot ก่อน เพราะ landing page ไม่ใช้ project pack รายละเอียดที่ต้องส่งต่ออยู่ใน §7
- [Orchestrator service ปัจจุบัน](../../orchestrator/api/handlers.py#L69) ใช้ framework root และ dry-run executor รอบนี้จึงไม่แก้ CLI/API ให้ orchestrator รันงานข้าม repo และไม่เปลี่ยน loader, state store, guard, Dockerfile, release config หรือ CI gates
- สำหรับ [P6](../../ROADMAP.md) ใช้ registry/fixture สอง runtime IDs และ work item ที่ตรวจได้หนึ่งชุด พร้อม repo จำลองหนึ่งแห่งสำหรับ pilot ให้รายงานส่วนที่ทำได้จริงและเก็บ STATUS, CHANGELOG, work log หรือเกณฑ์อื่นที่ยังค้างแยกไว้ ผลของหน้า HTML ไม่ครอบคลุม build, dependency, deploy หรือเกณฑ์ P9

## 2. Workspace Layout · ALT 1

| ตำแหน่ง | หน้าที่ |
|---|---|
| `runtimes/<app>/` | Local checkout ใต้ root ของ framework worktree แต่ละแอปมี Git root, history และ origin แยกกัน |
| `runtimes/webapp/` | App repo จำลองสำหรับ pilot ใช้ runtime ID `webapp` |
| `registry/runtimes.json` | Registry ที่ framework track ใช้ JSON สำหรับ Python stdlib เป็นตำแหน่งที่เสนอแทนตัวอย่าง `runtimes/registry.yaml` ใน Roadmap |
| `<approved-local-origin-root>/webapp.git` | Local bare origin อยู่นอก framework checkout clone ด้วย local `file://` URI และบันทึก origin key `webapp.git` แบบย้ายเครื่องได้ |

- เพิ่ม `/runtimes/` ใน `.gitignore` และ `runtimes/` ใน `.dockerignore` เพราะ [Compose](../../docker-compose.yml#L4) ใช้ root เป็น build context ยืนยันว่า `git check-ignore --no-index runtimes/webapp/index.html` สำเร็จ และคำสั่งเดียวกันกับ `registry/runtimes.json` คืน exit 1
- Clone framework ใหม่จะมี registry ส่วน user หรือ CI job ที่ต้องใช้ pilot ต้องเตรียม target checkout แยกตาม revision สำหรับ unit tests ใช้ repo ชั่วคราวแบบ offline
- ก่อน stage หรือ commit ให้เตรียม `.worktrees/PLAN-012` และ branch ใหม่จาก `origin/main` ที่ตรวจแล้ว บันทึก SHA ที่ใช้จริงและย้ายร่างกับ REV-012 ไปไว้ใน worktree ใหม่ ถ้า upstream เดินหน้าจากฐานในร่าง ให้ตรวจ diff ที่เกี่ยวข้องแล้วอัปเดต baseline ก่อนเริ่ม ไม่ต้องขยับ local `main` หรือแก้ branch ของ PLAN-010
- เมื่อกลับมาทำงานวันที่ 2026-12-05 ตรวจแล้วว่า path งานในเครื่อง 15 รายการไม่ซ้อนกับ 85 path ที่ upstream เปลี่ยน ทดสอบ verifier บนสำเนาของฐานใหม่ก่อน fast-forward ของ branch `codex/plan-012-runtime-verifier` ดูหลักฐานและจุดหยุดปัจจุบันใน [INT-002 execution plan](../../work/INT-002/plan.md)

## 3. Gate 2 Inputs และ Work-Item Artifacts

| รายการ | การตัดสินใจก่อนเริ่ม |
|---|---|
| Layout | Human เลือก ALT 1 และชื่อ `runtimes/<app>/` กับ `registry/runtimes.json` แล้ว |
| Work item / owner | Human Maintainer เป็นเจ้าของ pilot และยืนยัน `INT-002` สำหรับ `webapp` |
| Target change | เสนอ `index.html` หน้าเดียว มีหัวข้อ `Runtime Pilot`, ลิงก์ `Contact` ที่ชี้ไป `#contact` และ section ที่มี ID `contact` |
| Verification | เสนอ `python3 scripts/verify_landing.py` จาก app root ให้ Human รับรอง runner, ผู้ตรวจอิสระ และปลายทางหลักฐานก่อนเริ่ม |
| Protected contract | เสนอเพิ่ม schema และ inventory ใน `docs/contracts/` ให้ maintainer รับผิดชอบการเปลี่ยน protected paths ตาม [AGENTS.md](../../AGENTS.md#7-guardrails-circuit-breakers--common-pitfalls) |

ใช้ `work/<INT-xxx>/` เชื่อม runtime กับ work item จริง แยกค่าใช้จ่ายของเอกสารไว้ใน pilot:

- **Validator พื้นฐาน** ต้องมี `intent.md`, `spec.md`, `test-report.md` และ `tasks.json` ตรวจ URD → FS → TC → TASK ตาม [validator ปัจจุบัน](../../scripts/validate_work_item.py#L227)
- **Artifacts เพิ่มสำหรับส่ง Gate 3** เตรียม `plan.md`, `REVIEW.md`, `change-digest.md` และ `trace-summary.md` ที่ผ่านการ export ตามกติกา รวมถึงผลตรวจขอบเขต path และ trust ของ verifier เก็บหลักฐาน smoke test ที่ `work/<INT-xxx>/evidence/landing-smoke.json`
- ปรับ `work/index.yaml` และรายการ Roadmap หลัง merge ตาม closeout ระหว่างทำงาน verifier ตรวจ ID, path และ artifacts ที่อยู่ใน worktree จาก binding ใน registry ส่วนการตรวจ `work/index.yaml` ทำตอน closeout
- งบเผื่อที่เสนอ **หนึ่งช่วงงานแยกสำหรับจัดทำ work item และ review evidence** นอกเวลาทำ verifier และหน้า HTML เจ้าของงานต้องยืนยันก่อนจัดตารางส่งมอบ

## 4. Implementation Increments

### 4.1 Registry, Evidence และ Verifier

**Framework files** แก้ `.gitignore`, `.dockerignore` และ `orchestrator/cli.py` เพิ่ม `registry/runtimes.json`, `docs/contracts/runtime-evidence.schema.json`, `orchestrator/core/runtime_evidence.py`, `tests/test_runtime_evidence.py` และ fixture สอง runtime IDs ใน `tests/fixtures/runtime-evidence/` เพิ่มรายการใน [contract inventory](../contracts/README.md)

```text
python3 -m orchestrator.cli verify-runtime-evidence \
  --registry registry/runtimes.json --evidence <evidence.json> \
  --checkout runtimes/webapp --local-origin-root <approved-local-origin-root>
```

- **Registry v1** ระบุ runtime ID ไม่ซ้ำ, relative origin key และ INT ID ที่อนุมัติ ให้ reviewer ยืนยัน registry จาก framework revision ที่ใช้รัน **Evidence v1** ระบุ runtime ID, full Git SHA, INT ID, verification command ID, exit code, `evidence_ref` และ `evidence_sha256` ตรวจ exact runtime/INT binding และ work item ด้วย validator เดิม
- **Artifact integrity** ให้ `evidence_ref` เป็น path สัมพัทธ์จาก `work/<INT-xxx>/evidence/` เช่น `landing-smoke.json` หลัง resolve ต้องอยู่ใต้ directory ที่อนุมัติ ตรวจว่าเป็นไฟล์ปกติ มีเนื้อหา และ digest SHA-256 ของ bytes ที่อ่านตรงกับ `evidence_sha256` อ่าน bytes ชุดเดียวสำหรับ hash และ parse JSON ปฏิเสธ file หาย ว่าง digest ไม่ตรง path หลุดขอบเขตหรือ report ที่ข้อมูลไม่ตรงกับ evidence
- **Report contract** runner บันทึก full SHA, verification command ID, exit code และจำนวน tests run, failed, errored, skipped ให้ verifier ตรวจว่า SHA/command/exit code ตรงกับ evidence เมื่อไม่มี test รันหรือมี fail/error/skip ให้คืน `VERIFICATION_FAILED`
- **Trust boundary** ผล verifier ยืนยันความสอดคล้องของ checkout และความสมบูรณ์ของไฟล์หลักฐาน ส่วนผู้ตรวจอิสระยืนยันการรันจริงโดยรัน smoke test ซ้ำที่ SHA เดียวกันและบันทึกผลแยก ผู้เขียน evidence สามารถสร้าง report และ digest คู่กันได้ จึงต้องมีหลักฐานของผู้ตรวจสำหรับ Gate 3
- **Git host trust** ใช้ verifier กับ checkout และ Git configuration ที่ operator ตรวจและเชื่อถือ รวมถึง config ของ submodule หากมี การตรวจความสะอาดใช้ `git status` ตามปกติ ซึ่งอาจเรียก content filter ที่ตั้งไว้ใน Git ส่วน smoke command เป็นงานของ operator และ reviewer ตาม scope เดิม
- **Checkout checks** Resolve framework root, checkout, Git top-level และ local origin root ให้ checkout อยู่ใต้ `runtimes/` และ Git top-level ตรงกับ checkout ที่ขอและต่างจาก framework root ตรวจ origin เดียวเทียบกับ `<local-origin-root>/<origin_key>` หลัง resolve และตรวจ HEAD ตรงกับ evidence พร้อม clean status ปฏิเสธ origin key ที่เป็น absolute path, traversal หรือ resolve ออกนอก root
- **URI และ Git** รองรับ local `file://` URI แบบไม่มี host, credential, query หรือ fragment แปลง percent encoding ครั้งเดียวด้วย platform-aware `url2pathname` ทดสอบ Windows drive letter, ช่องว่าง และ `%20` ที่ตั้งใจเก็บเป็นตัวอักษร เรียก Git ด้วย argv, timeout และ `GIT_OPTIONAL_LOCKS=0` พร้อม `-c core.fsmonitor=false -c core.untrackedCache=false` สำหรับการตรวจ status เคลียร์ Git env overrides ที่เปลี่ยน repo, index หรือ config ของ subprocess และห้ามสั่ง fetch หรือ execute command จาก JSON
- **Outputs** exit 0 ออก JSON ที่มี `checkout_verified`, `evidence_integrity_verified`, runtime ID, SHA และ INT ID ส่วน exit 2 ใช้ `INVALID_EVIDENCE` สำหรับไฟล์/รูปแบบ/hash ผิด, `UNKNOWN_RUNTIME` สำหรับ ID ไม่รู้จัก, `CHECKOUT_MISMATCH` สำหรับ checkout/origin/HEAD/status ผิด และ `VERIFICATION_FAILED` สำหรับผลรันที่รายงานไม่ผ่าน

- [ ] เขียน failing tests สำหรับ malformed/empty JSON, duplicate runtime, valid INT ที่ผูกผิด, artifact หาย/ว่าง/hash ผิด/path escape, report ที่ SHA หรือ command ID ไม่ตรง และ report ที่รันศูนย์ tests หรือมี skip
- [ ] เขียน failing tests สำหรับ `runtimes/webapp/` ที่ Git ยังชี้ repo แม่, origin หาย/ซ้ำ/อยู่นอก root, URI ที่ต้อง decode ครั้งเดียว, dirty checkout, SHA mismatch และ Git timeout
- [ ] Implement CLI และ verifier แล้วให้ tests ผ่านใน CI matrix เดิม โดยตรวจ schema ด้วย positive/negative samples ใน verifier suite ส่วน `validate-contracts.py --check-defaults` ตรวจการอ่านไฟล์ schema ตามกลไกเดิม
- [ ] ตรวจ ignore rules และยืนยันว่า framework diff ไม่มีไฟล์ app หรือ Git metadata ของ repo ลูก

### 4.2 Target Repo Smoke Pilot และการคุม Test Oracle

**App repo files** `tests/test_landing.py`, `scripts/verify_landing.py` และ `index.html` เก็บใน repo ลูก

- [ ] หลัง Gate 2 สร้าง bare origin, clone app repo แล้วให้ Human/QA วาง smoke test และ runner ก่อนเพิ่ม HTML รันให้เห็นว่าทดสอบล้มเหลวเพราะยังไม่มีหน้า
- [ ] ให้ Human/QA ตรวจ test/runner และบันทึก Git SHA ของ commit ที่เก็บ oracle ที่อนุมัติก่อน implement HTML ผู้ลงมือแก้เพียง `index.html` ใน increment นี้
- [ ] Runner ใช้ Python stdlib ตรวจหัวข้อ, ลิงก์ และ section ID ส่งผล JSON ทาง stdout และคืน exit 0 เมื่อรันอย่างน้อยหนึ่ง test ทุก test ผ่านและไม่มี skip ให้ operator redirect report ไปยัง work item ใน framework เพื่อให้ target checkout ยังสะอาด
- [ ] ผู้ตรวจอิสระเทียบ `tests/test_landing.py` และ `scripts/verify_landing.py` กับ oracle SHA, ตรวจ diff ของ repo ลูก, รันบน target SHA เดียวกันและบันทึกผลซ้ำ ยืนยัน checkout/revision ก่อนและหลังรัน
- [ ] รัน verifier แล้วแนบ evidence, hash, reviewer result และ target SHA เข้ากับ INT ที่อนุมัติ

**Guard boundary** [Framework guard](../../scripts/sdlc_guard/guard.py#L79) ใช้ Git index ของ framework สำหรับ tracked-test rule ส่วน repo ลูกมี index และ hook setup ของตัวเอง Wave 2 ใช้ Human/QA review กับ oracle ที่ตรึงด้วย SHA เป็นตัวคุม repo ลูก และเว้นการขยาย guard ข้าม repo ไว้สำหรับการพิจารณาแยก

## 5. Verification, Rollback และ Gate 3

```bash
python3 -m unittest discover -s tests -p 'test_runtime_evidence.py' -v
python3 scripts/validate-contracts.py --check-defaults
python3 scripts/sync-adapters.py --check
python3 scripts/validate-context-budget.py
python3 evals/run_evals.py --mode contract
python3 -m unittest discover -s tests -v
git diff --check
```

ใช้ trace directory ชั่วคราวสำหรับ tests แล้วรัน `validate_work_item.py work/<INT-xxx> --require-review --require-digest` ด้วย ID จริง บันทึก pass/fail/skip จาก Linux/macOS/Windows Python 3.10/3.12 ตาม CI matrix เดิม โดยตรวจ Windows URI บน runner จริงและบันทึกข้อจำกัดที่ยังไม่ทดสอบ ให้ผู้ตรวจอิสระและ maintainer ใช้หลักฐานชุดเดียวกันที่ Gate 3

**Rollback** ย้อน commit ฝั่ง framework ตาม increment หากย้อน ignore rules ให้ย้าย checkout ของแอปออกก่อนและคง Git repo ลูก, bare origin และ evidence ไว้สำหรับ audit การย้อน HTML ใช้ Git ของ repo ลูก Verifier ไม่มี data migration

## 6. Gate 2 Approval

- **Git host trust confirmation (2026-12-05, Asia/Bangkok)** Human Maintainer รับรองในแชตให้ Runtime Verifier ใช้กับ local checkout และ Git config ที่ operator ตรวจและเชื่อถือ คำรับรองนี้ครอบคลุมเงื่อนไข Git host trust ใน §4.1

- **Approver / Decision** Human Maintainer · Approved
- **Approved scope** Runtime Verifier + HTML pilot เท่านั้น
- **Selected layout** ALT 1 · nested independent Git clones ที่ `runtimes/<app>/`
- **Approved draft SHA-256** `af8b1c7e12d41876a2146d772dacecf8af24bde2eea6de2ef65af4ce97755328`
- **Evidence** ข้อความในแชต “โอเค  approve PLAN-012” บันทึกเมื่อ 2026-11-27 เวลา 21:12 น. (Asia/Bangkok)
- **Pilot owner / INT ID** Human Maintainer เป็นเจ้าของ pilot · `INT-002` · ข้อความในแชต “ใช้ INT-002 สำหรับ Webapp pilot ผมเป็นเจ้าของ pilot”
- **Verification** `python3 scripts/verify_landing.py` จาก app root, ผู้ตรวจอิสระแยกจาก implementer และ report ที่ `work/INT-002/evidence/landing-smoke.json`
- **Worktree / Branch** `.worktrees/PLAN-012` · `codex/plan-012-runtime-verifier` จาก `origin/main` `9c801ebae0ba71a8f0cd39fc86470f2d31b273e9`
- **Implementation readiness** ยืนยันข้อมูล §3 แล้ว เริ่ม verifier และ test-first ใน repo ลูกได้ ส่ง oracle ให้ Human/QA ตรวจและอนุมัติ commit ก่อนแก้ HTML

## 7. สิ่งที่ส่งต่อไปยัง G8 Spec แยก

- ใช้ `pack.json` แบบ versioned เป็นแหล่ง binding เดียวสำหรับ orchestrator และอัปเดต EBMC wrapper ให้ชี้กลับไปที่ manifest ระบุ role/skill mapping, ชื่อชน core และ validation ของ pack ID/path
- ระบุ SHA-256 จาก path ที่เรียงแบบคงที่และ content ที่ normalize CRLF เป็น LF ใช้ bytes หลัง normalize ชุดเดียวสำหรับ digest และ prompt
- ระบุ contract ของ state เก่าและ state ที่เก็บ binding ไม่ครบ ให้ resume ใช้ pack/digest เดิมและหยุดเมื่อ pack หายหรือเปลี่ยนก่อน advance state
- ระบุ `GET /runs/{run_id}` สำหรับ pack ID/digest ใน scope ที่ได้รับอนุญาต `GET /agents` สำหรับ effective skills และ HTTP 400 เมื่อ pack ID ผิดรูปแบบ ให้ approve คืน HTTP 409 เมื่อ pack ที่ผูกหายหรือ drift ทดสอบจริงใน `TestFastAPIHttpEndpoints` ที่ CI เรียก
- ให้ G8 มี rollback, compatibility tests และ Gate 2/3 ของตัวเอง

## 8. Closeout

| รายการ | ผลและหลักฐาน |
|---|---|
| Integration | [PR #33](https://github.com/chakrits/ai-agent-framework/pull/33) merge เข้า `main` เมื่อ 2026-12-05 23:15:41 +07 ที่ `940496687da554de499863165505e737878d9472` จาก head `71bde74b563b1f51576f084b69b1922560231661` สนับสนุน [issue #13](https://github.com/chakrits/ai-agent-framework/issues/13) และเข้า release [v0.6.0](https://github.com/chakrits/ai-agent-framework/releases/tag/v0.6.0) ผ่าน [PR #34](https://github.com/chakrits/ai-agent-framework/pull/34) |
| CI | [Run 47540649209](https://github.com/chakrits/ai-agent-framework/actions/runs/47540649209) ผ่าน 6/6 jobs บน Ubuntu, macOS และ Windows สำหรับ Python 3.10/3.12 Windows ทั้งสอง jobs รัน 356 tests ผ่าน 352 ข้าม 4 และ `test_origin_uri_decodes_percent_encoding_once` ผ่านทั้ง [Python 3.10](https://github.com/chakrits/ai-agent-framework/actions/runs/47540649209/job/145737929280) และ [Python 3.12](https://github.com/chakrits/ai-agent-framework/actions/runs/47540649209/job/145737929324) |
| Pilot evidence | ผู้ตรวจอิสระยืนยัน oracle `ec4a058` และ smoke test ของ app ที่ `7b7bbfd` ผ่าน 1/1 จาก checkout สะอาด Runtime Verifier ยืนยัน Git checkout และ SHA-256 ของหลักฐานตรงกัน Trace บันทึกการรัน smoke 1 คำสั่งเป็น 2 hook events [ผลตรวจ app](../../work/INT-002/evidence/independent-pilot-review.md) · [Runtime evidence](../../work/INT-002/evidence/runtime-evidence.json) · [Trace summary](../../work/INT-002/trace-summary.md) |
| Gate 3 record | [Independent review และ Human Sign-Off](../../work/INT-002/REVIEW.md#gate-3-human-sign-off) บันทึกผล `approved_for_human_gate` และคำตัดสิน `Approved` จาก Human Maintainer ในแชตวันที่ 2026-12-05 (Asia/Bangkok) หลัง merge PR #33 โดยอ้าง PR #33 และ app SHA `7b7bbfd` ทะเบียน `work/index.yaml` ระบุ INT-002 เป็น `completed` |

งานที่ส่งแล้วครอบคลุม host-only Runtime Verifier และ HTML pilot ตาม ADR-001 เพิ่มหลักฐานให้ Roadmap P6 โดยใช้ `registry/runtimes.json` และ work item หนึ่งชุดที่ตรวจได้จริง เป้าหมาย P9 ยังเปิดอยู่ เพราะหลักฐานนี้ครอบคลุม smoke test ของหน้า HTML หน้าเดียว ส่วน G8, การ build, deploy และงานหลาย runtime ยังอยู่ในขอบเขตแยกตามแผน
