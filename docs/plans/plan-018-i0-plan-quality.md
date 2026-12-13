---
plan_id: PLAN-018
packet: I0
work_type: framework_change
risk_tier: high
status: gate_3_approved
baseline: 6fea2ae512445907d9221bf87c35067da0004b95
release: v0.7.0
decision_ref: Human Gate 2 approval (2026-12-13, D1, D2, D3 + PLAN-016 and PLAN-017 legacy exceptions)
---

# PLAN-018 I0 — Framework plan quality

[Parent and W1–W7](plan-018-enforced-governance-telemetry-personas.md#L44) · [Review RCA](plan-018-review-response.md#L139) · [CA-1](plan-013-postmortem.md#L104)

## Human decision requested

I1 landed in PR #38. Its approval does not extend to I0. Approve only the structural check below, conditional on an independent reviewer and a maintainer for protected changes. Record the decision reference before implementation. (Approved by Human on 2026-12-13: D1, D2, D3 including explicit exceptions for `docs/plans/plan-016-guard-high-followup.md` and `docs/plans/plan-017-int-001-a1-alignment.md`.)

- D1. Add a dedicated framework template. Preserve the INT plan format and its validators.
- D2. Enforce on new plan paths and packets at rollout. Freeze the reviewed list of existing paths in the validator. Include the two in-flight drafts only by explicit consent (`docs/plans/plan-016-guard-high-followup.md` and `docs/plans/plan-017-int-001-a1-alignment.md`). No number-wide exemptions. Default without an exception is validation.
- D3. Approve the proposed resource limits under W3 subject to a pre-build size inventory. Revisit if any current plan exceeds them.

Excluded: telemetry, persona changes, hook behavior, new approval authority, rewriting historical plans and implementing PLAN-016/017. A structural pass cannot approve a plan or establish the truth of its evidence.

## W1 Contract inventory

| Baseline contract | Current behavior | Proposed delta and compatibility |
|---|---|---|
| [Contracts](../contracts/README.md#L11) | INT uses plan.template.md | Link a new docs/templates/framework-plan.template.md. No INT or stored schema migration |
| [PR validator](../../scripts/validate-pr-governance.py#L70) | Name-only diff, safe-file helper, docs-only early return at L122 | Preserve change status for deletions. Run plan checks before early return and aggregate digest errors |
| [PR workflow](../../.github/workflows/validate.yml#L57) | Invokes existing CLI | Reuse invocation. Add offline --plan-file for one explicit plan including legacy paths |
| [Digest](../templates/change-digest.template.md#L30) and [checks](../../scripts/validate_work_item.py#L225) | Existing evidence sections | Add condition-to-evidence rows under verification. Keep existing digest requirements |
| [I1 lessons](plan-018-enforced-governance-telemetry-personas.md#L210) and [guard policy](../../scripts/sdlc_guard/policy.json#L12) | Existing guard decisions and role boundaries | No enum, role, trace or route changes. Human controls protected commits |

Scope: direct children of docs/plans matching `^plan-[0-9]{3}-[a-z0-9-]+[.]md$` excluding exact suffixes -review.md, -review-response.md and -postmortem.md reserved for supporting artifacts. Reviewer checks classification. Check every eligible destination including renames and copies. Skip only Git-confirmed deletions. Missing explicit files, symlinks, escaping paths, unreadable or invalid UTF-8 inputs fail. Explicit mode is separate from PR mode and cannot suppress digest checks in PR mode.

### Adapter × outcome

Each cell gives the oracle. Compare exit status and captured streams against maintainer-approved fixtures, holding other PR requirements valid.

| Adapter | Allow | Warning | Deny | Internal error | Tracing off | Recorder failure |
|---|---|---|---|---|---|---|
| Local CLI | valid 0 | N/A no warning mode | invalid 1 + rule ID | read error nonzero | same exit and output | N/A no recorder dependency |
| GitHub PR CLI | valid 0 | N/A no warning mode | any invalid 1 + rule ID | diff error nonzero | same exit and output | N/A no recorder dependency |

## W2 Behavioral criteria

Use an independent reviewer’s frozen fixtures for new cases and v0.7.0 outputs for existing behavior. Record exact commands, SHA, exit and redacted output. Each mutation must turn its associated passing test red.

| ID | Required behavior | Negative or boundary | Independent oracle and evidence | Mutation |
|---|---|---|---|---|
| C1 | Template and valid packet cover W1–W4 | Missing, duplicate, empty or example-only section fails | Reviewer fixtures, CLI transcript | Count fenced headings |
| C2 | Require both matrices, complete outcomes, recipients and marker checks | Blank cell or bare N/A fails | Reviewer row deletions, rule IDs | Drop final column check |
| C3 | Each criterion has negative case, oracle, evidence and mutation. Require monotonicity and shortcut comparison | Missing negative or prior deny changed to allow fails structural or independent review respectively | Baseline decision corpus and reviewer verdict | Remove negative check and separately flip one denial |
| C4 | Check all in-scope plans for docs-only and mixed PRs | Bad second plan, rename, missing file or symlink fails. Confirmed deletion passes | Temporary Git histories, exit matrix | Restore docs-only return before validation |
| C5 | Preserve existing rejections, valid release and INT cases | Valid plan with missing required digest fails. Legacy exemption cannot exempt sibling packet | Existing PR tests and frozen baseline outputs | Return success after plan pass |
| C6 | Bound work and disclose only diagnostics | Limit plus one fails, marker absent from all emitted surfaces | Reviewer byte fixtures, stream and digest comparison | Disable cap or echo planted row |

Proposed grammar for the template and validator: exactly one level-two heading starting with each token W1 through W4 in order, with nonempty body. Ignore HTML comments and fenced examples. Require pipe tables with the headers used here for outcomes, criteria, recipients and bounds, at least one data row each and matching cell counts. No embedded pipes. Reject blank, TODO, TBD and bare N/A cells. Require a reason after N/A. Require explicit Monotonicity and Shortcut lines under W4. Independent review checks completeness of recipients, meaning, evidence quality and justified exclusions. A passing dummy text fixture must still fail human review.

### Recipient × payload

Plant `I0_PRIVATE_FIXTURE` in a synthetic body cell, then force a validation error elsewhere. Inspect successful and failing runs.

| Recipient | Permitted payload | Marker check |
|---|---|---|
| Local validator | Plan bytes in memory | Present only in input fixture |
| Terminal and parent process | Exit, safe relative path, rule ID, line | Absent in both streams |
| CI logs and readers | Same diagnostics | Absent from captured job output |
| Digest and downstream reviewers | Sanitized counts, SHA and evidence refs | Absent from generated evidence excerpt |

Repository readers can already read committed plans. This check covers validator emissions only. Never commit genuine sensitive input.

## W3 Claim scope and resource bounds

Snapshot 2026-12-13 Asia/Bangkok, v0.7.0 Git tree. Baseline PR governance module ran 6/6 tests locally. This measures existing tests only. Record future results per candidate SHA, OS and command as passed/executed plus skips and missing fixtures. Missing observations are unknown. Size inventory via git ls-tree -rl v0.7.0 docs/plans covered 36/36 tracked blobs including reviews. Maximum 110876 bytes (plan-013-review.md). Local drafts PLAN-016 and PLAN-017 measured 9579 and 7745 bytes respectively. All fit 262144 bytes. This snapshot does not establish PR batch size or runtime cost. Repeat before freezing limits.

| Data path | Proposed bound per invocation | Overflow behavior |
|---|---|---|
| Eligible destinations | 32 distinct plans | Reject the 33rd before reading contents |
| Read and parse | 262144 bytes per file, one at a time, read at most limit + 1 | Reject oversize before decoding, single forward scan |
| Error rendering | 20 plan diagnostics, 256 bytes each | Keep failure and report truncation within last entry |

Test each limit at minus one, equal and plus one. Diagnostic truncation does not change exit status. Existing Git diff enumeration and digest parsing are outside these new bounds. No claim of a total process memory limit.

## W4 Self-review and execution

Monotonicity: every prior rejection remains rejected. For changes to scripts/sdlc_guard/, require the explicit CA-1 criterion in framework template §5 (W4): every command blocked by base must remain blocked. Reviewer verifies zero base-deny to candidate-allow cases on the recorded corpus. Human rejection stands regardless of CLI output. Include an explicit deny-to-allow counterexample in the review packet.

Shortcut: compare the legacy skip path against v0.7.0 for every existing digest rejection, then force strict validation on the same plan. Only plan diagnostics may differ. Capture baseline fixtures before changes using repository-relative paths, fixed bytes and no host timestamps.

Self-check: two adapter rows cover six outcomes, four recipients have marker expectations, C1–C6 have negative and mutation cases. Open items are D1–D3, independent fixture ownership and review. No mutation result is claimed at planning time.

1. Freeze baseline and reviewer fixtures. Add failing cases to `tests/test_framework_plan_quality.py` and integration cases to `tests/test_pr_governance.py`.
2. Add the template, contracts pointer and digest guidance. Implement shared checks in `scripts/validate-pr-governance.py`. Have an authorized maintainer handle protected paths.
3. Run the commands below and each mutation in isolation. Restore and rerun clean. Independent code and security review goes to `docs/plans/plan-018-i0-review.md`. Record RCA for findings. Stop and rescope on repeated Major/Blocker class at round two.
4. Before Gate 3 include trace export, review, mutation results and the following table in `docs/handoff/plan-018-i0-digest.md`. Close CA-1 only after the guard monotonicity requirement and regression evidence are verified.

| Gate 2 condition | Required evidence | Status |
|---|---|---|
| D1 | C1–C3 template, negative tests and reviewer verdict | Verified (`framework-plan.template.md`, `test_framework_plan_quality.py`, `plan-018-i0-review.md`) |
| D2 | C4–C5 pinned paths, release and digest differential | Verified (`LEGACY_EXEMPT_PLANS` + `test_pr_governance.py`) |
| D3 | C6 size inventory, boundaries and marker results | Verified (`-1`/`=`/`+1` bounds + `I0_PRIVATE_FIXTURE`) |

```bash
python3 -B scripts/validate-pr-governance.py --plan-file docs/plans/plan-018-i0-plan-quality.md
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -v
SDLC_TRACE_LEVEL=off python3 -B evals/run_evals.py --mode contract
python3 -B scripts/validate-contracts.py --check-defaults
python3 -B scripts/sync-adapters.py --check
python3 -B scripts/validate-context-budget.py
git diff --check
```

For rollback, revert the I0 checks, tests and template references together via reviewed PR. Replay baseline digest rejections and document the temporary return to manual plan review.
