---
plan_id: PLAN-017
parent_plan: PLAN-006
intent_ref: INT-001
spec_ref: SPEC-001
finding_ref: M-04
work_type: framework_change
risk_tier: high
status: merged
approval_ref: "Human chat 2026-12-14 PLAN-017 Gate 2 revision 3"
reviewed_plan_sha256: 72110bc4806b4431ab5de5bbda47d3d8c1bc5762b7507c315dd32897994c0913
revision: 3
baseline: 84f8e4374bc981fdf7d7e0aafd5d436a6b204d3a
baseline_release: v0.8.0
---

# PLAN-017 · Align INT-001 Validator Behavior with SPEC-001

## Route and evidence

- **Checkout** `.worktrees/PLAN-017`, branch `docs/PLAN-017-int-001-a1-alignment`, based on the immutable baseline above. Gate 2 covers the scoped validator corrections and A2 addendum below.
- **Governance** [AGENTS.md](../../AGENTS.md) → [Constitution](../operating-model/constitution.md) → [Core Bootloader](../workflow/core-bootloader.md). Changes to validator scripts follow the High-Risk Framework route.
- **Lineage** [PLAN-006 WS-E](plan-006-agy-hooks-fastapi-pilot-evals-docker.md), [SPEC-001 and approved Addendum A1](../../work/INT-001/spec.md#addendum-a1--as-built-behaviour), [pilot QA oracle](../../work/INT-001/test-report.md), [PR #17](https://github.com/chakrits/ai-agent-framework/pull/17). [PR #37](https://github.com/chakrits/ai-agent-framework/pull/37) merged [Round 8](../../work/INT-001/REVIEW.md) at `0861d9e`. Its verdict concerns `7ad1d8a`. It is now tracked in this checkout.

## Baseline review · v0.8.0

- Comparing `9ed1709` to the pinned release across `work/INT-001/`, the three candidate scripts and `tests/test_work_item_validator.py` shows only `work/INT-001/REVIEW.md` changed. Retain M-04 and use the merged review for finding IDs. Reassess each finding on the candidate.
- Local baseline checks below passed on `84f8e437` (`macOS arm64`, `Python 3.14.10`): `test_work_item_validator.py` (25/25), `validate_work_item.py work/INT-001 --require-review --require-digest` (PASSED), `validate_work_item.py work/INT-002 --require-review --require-digest` (PASSED), `validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md` (PASSED), `validate-contracts.py --check-defaults` (PASSED), and contract evals (10/10). These positive results establish compatibility only. `--require-review` checks file presence. Round 8 still records `blocked_security` and pending Gate 3.
- Keep this work separate from PLAN-016 guard remediation and PLAN-018 I0. If another plan changes these validators or their test fixtures first, compare the new base and rerun the compatibility checks before implementation.

### Baseline dual-CLI probe results at v0.8.0 (`84f8e437`)

Temporary-directory dual-CLI probes (`validate-contracts.py --tasks ... --test-report ...` and `validate_work_item.py <dir>`) confirmed the four Round 8 findings against concrete root causes:

| Probe case (alongside valid row) | Finding & root cause | Report exit (obs / A2) | Work-item exit (obs / A2) |
|---|---|---|---|
| Complete Covered (3-digit + 4-digit) & INT-002 bullet format | Positive controls (`INT-001` & `INT-002`) | 0 / 0 | 0 / 0 |
| `Partial` with defined ref or empty test cell | Intentional profile difference (`A1.3`) | 0 / 0 | 1 / 1 |
| `Gap` canonical (`\| Gap \|`) | `validate-contracts.py:113` literal check | 1 / 1 | 1 / 1 |
| `Gap` variants (`GAP`, `Gap` unspaced, `  gap  `) | `SEC-M1` · `validate-contracts.py:113-126` checks literal `\| Gap \|`/`\| gap \|` only; skips `gap` in row loop | **0** / 1 | 1 / 1 |
| Unknown status (`TBD`) or empty status cell | `SEC-M1` · `validate-contracts.py:120` skips non-`covered/partial/gap` rows | **0** / 1 | 1 / 1 |
| Short Section 12 row (`< 5` columns) | `SEC-M1` · `validate-contracts.py:120` & `validate_work_item.py:96` `continue` silently | **0** / 1 | **0** / 1 |
| Missing `URD` in column 1 | `SEC-M1` · `validate-contracts.py:115` checks `URD-xxx` once across block, not per row | **0** / 1 | 1 / 1 |
| Missing `FS` in column 2 | `SEC-M1` · `validate-contracts.py` never checks col 2; `validate_work_item.py:102` checks `urd_ids` only | **0** / 1 | **0** / 1 |
| `Covered` ref in HTML comment block or inline comment (`tasks.json` lists ref) | `SEC-M2` · `qa_report.py:29-45` ignores `<!-- ... -->` visibility | **0** / 1 | **0** / 1 |
| `Covered` ref in triple-backtick or triple-tilde fenced block (`tasks.json` lists ref) | `SEC-M2` · `qa_report.py:29-45` ignores ```` ``` ```` / `~~~` fence visibility | **0** / 1 | **0** / 1 |
| `Partial` ref in inline HTML comment (`tasks.json` lists ref) | `SEC-M2` · hidden definition accepted by `qa_report.py:29-45` | **0** / 1 | 1 / 1 |
| Empty `URD` declaration cell or 2-digit `URD-01` alongside valid `URD-001` | `SEC-M3` · `validate_work_item.py:45` scans full text via regex without checking declaration cells | 0 / 0 | **0** / 1 |
| Valid `URD-003` missing from `spec.md` mapping | Control (`FS-001`) | 0 / 0 | 1 / 1 |

**INT-002 compatibility rule (`SEC-M3`):** `work/INT-001/intent.md` declares requirements in a `## Requirements & Acceptance Criteria` pipe table (`| URD ID | ... |`), whereas `work/INT-002/intent.md` declares them as Markdown bullets (`- **URD-001** ...`, `- **URD-002** ...`). Under A2, `check_intent_to_spec` must validate requirement declaration cells in pipe tables (rejecting empty cells and malformed `URD-` IDs such as 2-digit `URD-01` even alongside valid `URD-001`) AND preserve visible bullet-list declarations (`- **URD-xxx**` / `- URD-xxx`) while rejecting malformed `URD-` tokens in visible declaration lines, keeping `work/INT-002` at exit `0`.

### Proposed A2 rule-to-test & Git attribution matrix (`SEC-M5`)

| A2 Rule / Historical Fact | Git Origin (`v0.8.0` verified) | Positive Oracle | Negative Oracle |
|---|---|---|---|
| Row status & cell completeness (`SEC-M1`: `Covered`/`Partial`/`Gap`, col 1 `URD`, col 2 `FS`, `>= 5` cols) | `851a3f7` (`\| Gap \|`), `5ae1169` (`Covered`), `16db38c` (A1.3 loop) | Both CLIs exit 0 on complete `Covered`; Report 0 / Work-item 1 on valid `Partial` | Both CLIs exit 1 on `GAP`/`Gap`/`  gap  `, unknown/empty status, short row, missing col 1 `URD`, missing col 2 `FS` |
| Visible canonical test definitions only (`SEC-M2`: exclude `<!-- -->` and ```` ``` ````/`~~~`) | `16db38c` (`scripts/qa_report.py`) | Both CLIs exit 0 when ID is defined in visible Section 5–9, 11, 13 table column | Both CLIs exit 1 when `Covered` or `Partial` ID exists only inside HTML comments or fenced blocks |
| Intent URD declaration & mapping (`SEC-M3`: `URD-[0-9]{3,}` cells & `INT-002` bullets) | `5ae1169` (`check_intent_to_spec`), `16db38c` (`parse_spec_urd_fs_pairs`) | Work-item CLI exit 0 on `INT-001` table & `INT-002` bullets; Report CLI unchanged | Work-item CLI exit 1 on empty URD cell, 2-digit `URD-01` alongside `URD-001`, or unmapped valid URD |
| Historical attribution (`SEC-M5`: exact commit lineage & A1.4 bounds) | `851a3f7`, `5ae1169`, `16db38c`, `7ad1d8a`, `dae31ae` | A2 records exact origin commits and candidate SHA verification log | Review blocks if any A2 guarantee lacks both positive and negative candidate-SHA evidence |

## Approved Gate 2 scope

Propose a validator correction and an A2 addendum. Preserve the approved A1 as history. A documentation-only alternative would require explicit acceptance of lower assurance and an individual disposition for each remaining finding.

| Round 8 finding | Source observation at v0.8.0 | Proposed acceptance evidence |
|---|---|---|
| SEC-M1 · FS-002 | `validate-contracts.py` checks literal gap text separately from normalized status and skips unrecognized rows. | Apply the same row parsing to both CLIs and test each status below. |
| SEC-M2 · FS-002 | `qa_report.py` reads lines and header columns without tracking Markdown visibility. | Only visible canonical definitions count. Missing definitions fail even when matching text occurs in comments or fenced examples. |
| SEC-M3 · FS-001 | `check_intent_to_spec` compares regex matches without validating each declaration cell. | Reject malformed or empty requirement declarations even alongside valid ones. Require all valid intent URDs to map in the first two spec columns. |
| SEC-M5 · M-04 | A1.2–A1.4 describe broader guarantees than these checks establish. | Link each A2 rule to a positive and negative result at the candidate SHA, document limitations and correct historical attribution using Git evidence. |

### Human Gate 2 approval

Recorded 2026-12-14 07:41:13 +07 (Asia/Bangkok). The maintainer approved PLAN-017 revision 3 in chat. The approval covers C1–C6. INT-001 remains blocked_security pending independent reassessment and a separate Gate 3 decision.

- [x] Approve the implementation path, four dispositions and C5–C6 diagnostic and fixture rules. Require independent review before closing findings.
- [x] Approve the supported subset below. Treat a new incompatibility with a tracked pilot as a stop for review.
- [x] Confirm the two CLI profiles and the A1.4–A1.5 deferrals. Keep malformed JSON/task shapes (`m-05`), broader Section 8 semantics (`m-03`) and unrelated policy changes out of this increment.

### Proposed A2 regression matrix

Use canonical pipe tables with header and separator, trimmed cells, optional trailing pipe, plain or individually backtick-quoted IDs and comma-separated test IDs. Requirement declaration cells accept `URD-` plus three or more ASCII digits. The mapping uses the same numeric rule for `FS-`. Keep `TEST_CASE_ID_RE` and the existing definition columns in Sections 5–9, 11 and 13, including Section 8 BVA/EP. Exclude HTML comments and fenced examples from evidence. Reject ambiguous required rows with a diagnostic. No general Markdown rendering guarantee.

Each case assumes otherwise complete artifacts. Report means the report-contract CLI. Work item means the cross-artifact CLI. Each 1 requires an artifact plus row or ID in the diagnostic.

| Fixture | Report exit | Work item exit |
|---|---|---|
| Complete Covered including three- and four-digit IDs, both pilot formats | 0 | 0 |
| Partial with defined references or empty test cell | 0 | 1 |
| Gap, unknown or empty status, short row, missing URD or FS | 1 | 1 |
| Covered without test ID, or Covered/Partial referencing an undefined or hidden-only definition | 1 | 1 |
| Empty intent declaration, two-digit declaration or valid intent URD missing from mapping | 0 (report unchanged) | 1 |
| Broken spec/report pair in either direction or missing task-to-test coverage for an FS | 0 (valid report) | 1 |

Repeat recognized status cases with mixed case and surrounding whitespace. Confirm each negative independently with an otherwise valid row present. Capture before/after results on temporary fixtures. These cases are part of the approved regression scope.

### Revision 3 diagnostic and mixed-validity fixtures

The work-item parser at [line 103](../../scripts/validate_work_item.py#L103) interpolates the whole row when column 1 is missing. A marker in unrelated column 3 then reaches the CLI. This diagnostic privacy issue is separate from the historic M-03 trace decision. Gate 2 includes safe diagnostics for both Section 12 CLI paths.

Use a fresh temporary copy of INT-001 per case. Identify the unique Covered URD-001 / FS-001 row by ID. Preserve the header, separator, URD-002 row, tasks and spec. In replacement mode change the original row. In append mode retain it and insert a malformed copy immediately below it. Use the first two cells only for short rows. For missing FS clear only column 2. For missing URD clear only column 1 and replace the unrelated column 3 value with HANDOFF_CANARY. Run each CLI separately and capture stdout and stderr separately.

| Case | Baseline report / work item | A2 report / work item | Required diagnostic on each rejected row |
|---|---|---|---|
| Valid unchanged control | 0 / 0 | 0 / 0 | No row error |
| Short replacement | 0 / 1 | 1 / 1 | Section 12 row number and expected minimum five cells |
| Short appended | 0 / 0 | 1 / 1 | Same rule at appended row |
| Missing FS replacement | 0 / 1 | 1 / 1 | Row number and missing FS in column 2 |
| Missing FS appended | 0 / 0 | 1 / 1 | Same rule at appended row |
| Missing URD replacement with marker | 0 / 1, marker in work-item stderr | 1 / 1 | Row number and missing URD in column 1 |
| Missing URD appended with marker | 0 / 1, marker in work-item stderr | 1 / 1 | Same rule at appended row |

Require artifact name and one-based source line for these malformed rows. Permit fixed rule descriptions and validated IDs only. Assert marker absence in each stream, CI excerpts and digest. A downstream mapping error alone fails the test even when exit status is 1. Confirm the source fixture contains the marker before running the privacy assertion. Repeat the valid Partial profile control and preserve INT-002 bullet coverage.

## Candidate files and sequence

1. Document the cause of each accepted finding and the exact current report/work-item distinction using [validate_work_item.py](../../scripts/validate_work_item.py), [validate-contracts.py](../../scripts/validate-contracts.py), and [qa_report.py](../../scripts/qa_report.py). Agree on A2's rule-to-test table before changing behavior.
2. Add targeted regression coverage in `tests/test_work_item_validator.py` and, if needed, `tests/test_phase3_harness.py`. Assert process exit and diagnostic, preserve the original QA report, and keep current positive tests green.
3. Make the smallest validator changes in the candidate files. Reuse the shared QA parser for common rules and retain separate work-item and report-contract policies. Have the maintainer handle protected file commits under repository governance.
4. Add the approved A2 and execution evidence to `work/INT-001/spec.md`, `plan.md`, and `tasks.json` as needed. Obtain a fresh independent review and security assessment, Change Digest, trace summary and postmortem for the candidate.

The historic acceptance of PR #2 (M-02), trace sufficiency (M-03), guard findings, retrospective Gate 3, and Roadmap P9 remain separate decisions. This change delivers validator/spec alignment and its review evidence.

### Prerequisites to propose lifting `blocked_security` on `INT-001`

Closing PLAN-017 (`M-04`, `SEC-M1`, `SEC-M2`, `SEC-M3`, `SEC-M5`) is **necessary but not sufficient** to lift `blocked_security` on `INT-001` (`work/INT-001/REVIEW.md` Round 8):

1. **PLAN-017 deliverables on candidate SHA:** Shared parser/validator fixes + regression tests (positive & negative per rule, mixed case/whitespace, mixed-validity rows, `INT-001` & `INT-002` re-runs), SPEC-001 Addendum A2 + updated `plan.md`/`tasks.json`, full unit suite + CI 6/6 green, fresh `sdlc_trace.py export` summary (`M-03`), Change Digest (`m-13` update), and postmortem.
2. **Independent verification on candidate SHA:** Fresh independent code review and security audit verifying zero remaining `SEC-M1`–`SEC-M3`, `SEC-M5`, and `M-04` defects and no regression on `INT-002`.
3. **Separate Round 8 prerequisites (outside PLAN-017 code scope):** Maintainer disposition or remediation + re-audit for pre-existing **`SEC-B1` (High Blocker)** and **`SEC-M4` (Medium)**, explicit Human Gate 3 decision on **`M-02`** (PR #2 historical merge), **`M-03`** (fresh trace export or waiver), and disposition/waiver of minor items **`m-08`**, **`m-10`**, **`m-13`**, **`m-14`**. Only after these prerequisites hold can a new Round 9 review verdict propose lifting `blocked_security` for Gate 3 sign-off.

## Verification and rollback

```bash
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -p 'test_work_item_validator.py'
python3 -B scripts/validate_work_item.py work/INT-001 --require-review --require-digest
python3 -B scripts/validate_work_item.py work/INT-002 --require-review --require-digest
python3 -B scripts/validate-contracts.py --tasks work/INT-001/tasks.json --test-report work/INT-001/test-report.md
python3 -B scripts/validate-contracts.py --check-defaults
SDLC_TRACE_LEVEL=off python3 -B evals/run_evals.py --mode contract
git diff --check
```

Run the full unit suite and require the repository CI matrix on the exact candidate. Verify negative cases per validator profile and the unchanged pilot's expected results. Revert the matching parser/validator and A2 behavior changes together if the contract must be rolled back. Preserve the original history and append the rollback decision to the evidence.

## W1 Contract inventory

The v0.7.0 to v0.8.0 comparison found no changes to the guard, hook, pilot artifacts or target INT validators. I0 adds the [framework plan template](../templates/framework-plan.template.md) and structural PR check. This draft keeps its exact-path legacy exception and is also checked explicitly with `--plan-file`. The check validates structure. Reviewer-owned fixtures and observed results establish acceptance.

| Baseline contract | Current behavior | Proposed delta and compatibility |
|---|---|---|
| [SPEC-001](../../work/INT-001/spec.md) | A1 remains the approved historical record | Propose A2 with narrower, testable semantics |
| [QA parser](../../scripts/qa_report.py) and [INT validation](../../scripts/validate_work_item.py) | Two CLI profiles interpret requirement and report evidence | Share row semantics and preserve approved profile differences and INT-002 positives |

| Adapter | Allow | Warning | Deny | Internal error | Tracing off | Recorder failure |
|---|---|---|---|---|---|---|
| Report contract CLI | Exit 0 | N/A no warning mode in scoped rules | Exit 1 with artifact and row or ID | Compare baseline nonzero error status | Same status and output | N/A CLI has no recorder dependency |
| Work-item CLI | Exit 0 | N/A no warning mode in scoped rules | Exit 1 with artifact and row or ID | Compare baseline nonzero error status | Same status and output | N/A CLI has no recorder dependency |

## W2 Behavioral criteria

| ID | Required behavior | Negative or boundary | Independent oracle and evidence | Mutation |
|---|---|---|---|---|
| C1 · SEC-M1 | Both profiles share canonical rows and status normalization | Unknown or missing status fails both; Partial follows the profile matrix | Reviewer-owned dual CLI fixtures and exit/diagnostic log | Accept unknown status |
| C2 · SEC-M2 | Only visible definitions satisfy references | Comments and fenced examples alone fail | Reviewer moves a valid definition out of visible prose and records both exit codes | Accept hidden definitions |
| C3 · SEC-M3 | Work-item validation rejects malformed declarations and maps every valid URD | A malformed cell alongside valid URDs fails; report-only profile stays unchanged | Reviewer-supplied independent mixed-validity fixture | Skip an invalid cell |
| C4 · SEC-M5 | A2 names each observed guarantee and cites exact candidate evidence | Missing negative result or claim beyond tested subset blocks review | Reviewer links each A2 statement to fixture and observed verdict | Remove one evidence reference from a copy of A2 |
| C5 · Diagnostic privacy | Emit only permitted row diagnostics on both CLIs | Missing URD with marker in unrelated column | Independent reviewer captures both streams and checks sanitized excerpts | Echo the entire row |
| C6 · Mixed validity | Reject each malformed row directly in both modes | Preserve a valid mapping while appending malformed data | Independent line-number oracle on fresh copies and paired exit logs | Skip a short row and rely on downstream checks |

| Recipient | Permitted payload | Marker check |
|---|---|---|
| CLI operator and CI readers | Status, artifact and row or ID | Synthetic unrelated cell-content marker absent from streams |
| Review and digest readers | Sanitized test outcomes and candidate SHA | Raw marker absent from published evidence |

## W3 Claim scope and resource bounds

Snapshot 2026-12-13 Asia/Bangkok, release tree above. Local baseline passed 25 work-item validator tests, validation of both tracked pilot records, the INT-001 report/tasks contract and defaults. Contract evals passed 10/10. Re-run both pilots and record exit, counts and exclusions by profile and candidate SHA. Missing coverage remains unknown. This increment proposes no new numeric size or timing limits.

| Data path | Proposed bound per invocation | Overflow behavior |
|---|---|---|
| Report rows and cross-artifact evidence | Preserve current input scope and fixed definition sections; measure both pilot fixtures | Reject out-of-subset required evidence with a diagnostic; no new byte limit |

## W4 Self-review and execution

Monotonicity: Prior denials and existing profile distinctions remain intact. Check both pilot positives and frozen negative fixtures; INT-001 Gate 3 remains blocked_security.

Shortcut: Compare candidate results against the frozen full validation of both CLI profiles and verify only approved changes in the regression matrix. Keep an independent missing-row counterexample.

Record reviewer-owned fixtures, observed mutations and A2 rule-to-test references in the Change Digest. Use the approval reference above for the validator correction and A2 subset.

## Closeout

Recorded 2026-12-14 17:36:49 +07. `status: merged` replaces the Gate 2 status above; the approval records and their hashes refer to the text as approved.

**Delivered.** Both validator CLIs share one Markdown reader and apply the A2 rules and [Addendum 1](plan-017-gate-2-visibility-addendum.md) (W1–W4). [PR #45](https://github.com/chakrits/ai-agent-framework/pull/45), [#47](https://github.com/chakrits/ai-agent-framework/pull/47), [#48](https://github.com/chakrits/ai-agent-framework/pull/48) and [#49](https://github.com/chakrits/ai-agent-framework/pull/49) landed code and tests; [#50](https://github.com/chakrits/ai-agent-framework/pull/50) landed the records at `463216b`. Released in [v0.8.1](https://github.com/chakrits/ai-agent-framework/releases/tag/v0.8.1). SHA binding (`m-02`) is in the [handoff](../handoff/plan-017-handoff.md).

**Round 8 findings addressed here:** M-04, SEC-M1, SEC-M2, SEC-M3, SEC-M5. The [INT-001 verdict](../../work/INT-001/REVIEW.md) stays `blocked_security` until an independent Round 9 review.

**Still open** (none is scheduled by this closeout)

| Item | Summary | Where it goes |
| :--- | :--- | :--- |
| INT-001 | SEC-B1 (re-check against the PLAN-011 fix), SEC-M4, M-02, M-03 and the open minors | a separate change, then Round 9 |
| Deferred A1.4 scope | Section 8 `Test Case IDs` semantics (`m-03`) and malformed JSON or task shapes (`m-05`) | follow-up with regression tests |
| Markdown subset | The reader is not a CommonMark parser. Ambiguous evidence is rejected, so some valid Markdown may need reformatting | W1 is the contract |
| Growth test | One test in `test_work_item_validator.py` uses a timing ratio; it missed four injected slowdowns in Round 7. `test_visibility_contract.py` holds the work-count checks | test follow-up |
| Traces | The worktree traces are kept only on the maintainer's machine | none |

**Process lessons.** Seven numbered review rounds, then the Addendum 1 review. Patching one Markdown shape at a time kept leaving neighbours open until Addendum 1 set one rule: ambiguity must not pass. A differential test must compare against the release, not the previous candidate, which already had the defect. Containers and inline HTML need their own fixtures; random text built without them found nothing.
