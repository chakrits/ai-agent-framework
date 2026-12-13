---
plan_id: PLAN-018
work_type: framework_change
risk_tier: high
status: i1_i0_merged
revision: 3
gate2_i1: "approved 2026-12-06 12:06:24 +07 by the Human maintainer in chat; reviewed blob d112f4aa520ca29bcab86a65178a12e9ab5caf42; conditions G2-1..G2-3 in plan-018-review-response.md section 7"
baseline: 0861d9ef8ddddff83ee672e93a8fa1dfc56bdf33
review_ref: plan-018-review.md
review_response_ref: plan-018-review-response.md
related_plans: [PLAN-013, PLAN-014, PLAN-015, PLAN-016, PLAN-017]
---

# PLAN-018 · Enforced Governance, Work-Linked Telemetry, Tier Ladder and Personas (v3)

## Route

- **Checkout** `.worktrees/PLAN-018`, branch `docs/PLAN-018-enforced-governance-telemetry-personas`, based on the baseline above.
- **Governance** [AGENTS.md](../../AGENTS.md) → [Constitution](../operating-model/constitution.md) → [Core Bootloader](../workflow/core-bootloader.md). High-Risk Framework Change.
- **What this revision asks for** Gate 2 for **packet I1 only** (record and summarize warnings; no adapter output change), plus agreement that the authoring controls below govern every later PLAN-018 packet. Every other item is listed in the index with its prerequisite and is not proposed for approval yet.
- **Evidence** Public: [PLAN-013 postmortem](plan-013-postmortem.md), [PLAN-013 review](plan-013-review.md), [INT-001 round 8 review](../../work/INT-001/REVIEW.md), [reviews of this plan](plan-018-review.md), [response and RCA](plan-018-review-response.md). Private: a maintainer-held governance audit dated 2026-12-06, referenced, not published.

## Revision history

| Rev | Date | Change |
| :--- | :--- | :--- |
| 1 | 2026-12-06 | Nine increments under one Gate 2 request. Review round 1: Changes Requested (2 Blocker, 5 Major, 1 shared blind spot); all confirmed. |
| 2 | 2026-12-06 | Root causes RC-A to RC-E. Umbrella with controls W1–W7, packet index, decision records, and packet I1 (record + per-host delivery). Review round 2: Changes Requested for I1 (2 Major in classes already found, plus precision items); all confirmed. |
| 3 | 2026-12-06 | W6 applied: root causes RC-F to RC-I recorded, controls W1–W4 extended. I1 re-scoped to record-only; model delivery moved to packet I1b. |

## Problem (measured scope)

Figures come from the trace store of the main checkout (`.sdlc/traces/`) read twice on 2026-12-06 (by the author before 10:43 +07: 7,364 events; by the reviewer at about 11:03 +07: 7,478 events); the store grows between reads. Denominators are all recorded events of all hosts, including prompts and session events, so ratios describe attribution coverage, not guard effectiveness.

1. **Unrouted-write warnings are computed and then lost.** `guard.decide` appends one warning per target path when a tool writes outside planning paths with no active route ([guard.py:181-182](../../scripts/sdlc_guard/guard.py)). On an allowed decision the hook returns without output ([sdlc_hook.py:191-211](../../scripts/sdlc_hook.py)), and the recorder stores only `allowed` and `reasons` ([sdlc_hook.py:139-146](../../scripts/sdlc_hook.py), [trace.py:283-287](../../scripts/sdlc_guard/trace.py)). The reviewer reproduced this with a Codex fixture: exit 0, empty stdout and stderr, decision `{allowed: true, reasons: []}`.
2. **No route record was found** in the main checkout or in the worktrees that existed on 2026-12-06. Worktrees removed earlier were not inspected, so this is not evidence that routes were never used.
3. **Gate 3 is recorded as prose.** PLAN-013 and INT-001 merged while their Gate 3 tables read `Pending`; the `protect-main` ruleset requires the six CI jobs and zero approving reviews (read with `gh api` on 2026-12-06).
4. **Review rounds have no budget.** PLAN-013 ran six review rounds ([postmortem](plan-013-postmortem.md) RC4). The existing 2-Strike Rule counts failed fix verifications, not review rounds.
5. **Attribution, rule identity and closeout metrics** are incomplete: 25 of 7,478 events carry `work_item`; deny reasons are free text; review history exists only as prose.
6. **Two tier vocabularies** and agent-judged escalation; **personas and a human profile** are not part of the framework.

Problem 1 is the only one addressed by an engineering packet in this revision. Its measurement is the prerequisite for any later decision about delivering warnings or enforcing routes.

## Authoring controls (apply to every PLAN-018 packet)

From the [response](plan-018-review-response.md) §4 and §6. A packet that lacks any of W1–W4 is not sent to review.

- **W1 Contract inventory.** Before writing criteria, list every enum, schema, test oracle and earlier requirement (GC-xx, constitution §) the packet touches, with `file:line`, current behaviour and compatibility of stored data. **Any criterion about output needs an adapter × outcome matrix** (allow, warning, deny, internal error, tracing off, recorder failure) with the oracle for every cell.
- **W2 Behavioural criteria with negative cases.** Each criterion states the behaviour, what must still fail, an oracle not written by the author for this packet, and the evidence form. Monotonicity extends from the guard to gates: what the base or a Human rejected stays rejected. **Data leaving a component needs a payload table per recipient** with a planted-marker fixture that must not reach recipients it is not meant for.
- **W3 Claim scope.** Every figure carries snapshot time, store, denominator, unit and the value used when data is missing. "Never", "all", "always" and "100%" need evidence covering the whole scope. Privacy statements name every recipient. **Every condition in a criterion must be observable by the component that applies it at run time.**
- **W4 Self-review by filling the matrices.** The author completes every cell of the W1 and W2 tables mechanically and records gaps; open-ended lens questions alone do not count (they let the author act as their own oracle, RC-I).
- **W5 One gate, one subject.** Policy changes go to decision records decided by the Human before any engineering packet depends on them.
- **W6 Review budget.** Two review rounds per packet. If round 2 still finds a Blocker or Major of a class already found, stop, record a new RCA and re-scope instead of fixing a third time.
- **W7 Learning loop.** After each review, map every finding to a root cause and add the missing check to W1–W4 or the I0 checklist.

## Packet index

| Packet | Subject | Status | Prerequisite |
| :--- | :--- | :--- | :--- |
| **I1** | Record unrouted-write warnings in the trace and count them in the trace summary; no adapter output changes | **Merged** (PR #38, `3efb9a0`, 2026-12-13); see Closeout | none |
| I1b | Deliver a fixed warning text (no paths, no file names) to the model on hosts proven by a planted-marker probe; record-only for unknown hosts and versions; permission flow checked before and after | Not proposed | I1 data; host probe; recipient payload table |
| [I0](plan-018-i0-plan-quality.md) | W1–W4 framework template, both matrices and validator for PLAN-013 CA-1 | Merged (#41, #42) | I1 reviewed and merged |
| I2a | Stable `rule_id` for every deny reason | Not proposed | Rebase on PLAN-016's first merged guard increment |
| I2b | Work attribution under GC-02: a bound session must pass the checkout and tool-pair checks before any route value is used; conflicts are recorded as unknown; branch names only as a separate hint never used in export | Not proposed | I2a; fixtures for conflicting route, binding and worktree |
| I3a | Stage-aware work-item validation in CI | Not proposed | Stage-to-artifact table derived from the route stages |
| I3c | Gate 3 check bound to a Human `Approved` decision, head SHA and an approver identity outside author-editable text | Not proposed | DR-1 |
| I3b | Review-round budget as its own named rule | Not proposed | DR-3 |
| I4 | Tier ladder | Not proposed | DR-2 |
| I5 | Per-role route enforcement | Not proposed | I1 data; DR-6 |
| I6 | Personas, human profile, turn protocol | Not proposed | DR-4 |
| I7 | Host-level ask rules and verified time | Not proposed | Host support matrix with real allow/cancel evidence |
| I8 | Closeout metrics | Not proposed | DR-5 |
| I9 | Project-pack QA mode and PHI patterns | Not proposed | none (optional) |

First enforcement scope for every CI packet is GitHub only, until the GitLab pipeline calls the same validators with fixtures. Each CI packet names who may grant a waiver, its scope and the rules that cannot be waived.

### Decision records required before the dependent packets

| ID | Question for the Human | Must state |
| :--- | :--- | :--- |
| DR-1 | How a Gate 3 approval is proven to CI | which identity, bound to which revision, behaviour on re-push, how rejection stays red |
| DR-2 | Tier ladder | before/after table per work type, every policy change (e.g. dropping a Plan Checkpoint), read compatibility for `standard/high_risk/framework` and `RiskTier` |
| DR-3 | Review-round budget | threshold, what counts as a round, relation to the 2-Strike Rule |
| DR-4 | Human profile delivery | opt-in, allowed fields, preview, recipients (the model provider receives injected text) |
| DR-5 | Closeout metrics | key scheme for PLAN and INT, source and window per field, `unknown`/`partial` values |
| DR-6 | Route enforcement rollout | roles, thresholds from I1 data, rollback trigger, waiver owner, unknown-role handling |

## Packet I1 · Record and count unrouted-write warnings

**Goal.** Make the existing warning measurable without changing any decision or any adapter output: when tracing is on and the event is written, the PreToolUse event carries the warnings, and the trace summary counts them.

**Non-goals.** No delivery to the model (I1b), no enforcement, no change to `unrouted_write_mode`, no claim that an agent sees or follows a warning.

### W1 Contract inventory

| Contract | Location | Today | After I1 | Stored-data compatibility |
| :--- | :--- | :--- | :--- | :--- |
| `Decision.warnings` | [guard.py:31-35](../../scripts/sdlc_guard/guard.py), [guard.py:181-182](../../scripts/sdlc_guard/guard.py); de-duplicated at [guard.py:255-256](../../scripts/sdlc_guard/guard.py) | one entry per target path, path included | unchanged (read by the hook) | n/a |
| Adapter outputs | [sdlc_hook.py:191-224](../../scripts/sdlc_hook.py), [agy_adapter.py:86-91](../../scripts/sdlc_guard/agy_adapter.py) | see matrix below | **unchanged** | n/a |
| Recorder decision fields | [sdlc_hook.py:139-146](../../scripts/sdlc_hook.py), [trace.py:283-287](../../scripts/sdlc_guard/trace.py); reasons pass `_prep` ([trace.py:115-122](../../scripts/sdlc_guard/trace.py)) | `allowed`, `reasons` | adds `warnings` (list, possibly empty) on every event that carries a decision; each entry through the same `_prep` | older events lack the key and are read as "no warning data", not zero |
| Recording preconditions | [trace.py:352-353](../../scripts/sdlc_guard/trace.py) (level `off` returns), [trace.py:381-386](../../scripts/sdlc_guard/trace.py) (`safe_record` swallows errors); Codex events pass `trace_binding.apply` | as stated | unchanged | n/a |
| Trace schema `decision` | [trace-event.schema.json](../contracts/trace-event.schema.json) (`required: [allowed, reasons]`, no `additionalProperties` limit); oracle [test_trace.py:266-270](../../tests/test_trace.py) | as stated | optional `warnings: string[]` | old events stay valid |
| Trace readers | [trace_cli.py:70,85,129](../../scripts/sdlc_guard/trace_cli.py) use `.get` on `decision`; `summarize` at [trace_cli.py:82-99](../../scripts/sdlc_guard/trace_cli.py); `export` writes block reasons into `trace-summary.md` ([trace_cli.py:236-246](../../scripts/sdlc_guard/trace_cli.py)) | ignore unknown keys | `summarize` adds warning counts; `export` adds counts only, never warning text | old and new events readable |
| Existing warn/enforce oracle | [test_context_sync.py:69-83](../../tests/test_context_sync.py) | warn → allowed with warnings; enforce → denied | unchanged | n/a |
| Protected paths | `scripts/sdlc_hook.py`, `scripts/sdlc_guard/**`, `docs/contracts/**` | protected | the maintainer commits with `SDLC_ALLOW_PROTECTED=1` | n/a |

**Adapter × outcome matrix (must be byte-identical to the baseline after I1)**

| Outcome | Claude / Codex | Antigravity | Oracle |
| :--- | :--- | :--- | :--- |
| Allow, no warning | exit 0, empty stdout and stderr | exit 0, stdout exactly `{"decision": "allow"}` | [test_guard_payloads.py](../../tests/test_guard_payloads.py) fixtures; [test_agy_hooks.py:118,183](../../tests/test_agy_hooks.py) |
| Allow with warning | same as allow | same as allow | base output for the same fixture (new differential test) |
| Deny | exit 2, stderr `BLOCKED: <reasons>` | exit 0, JSON `decision=deny`, `reason` starts with `BLOCKED:` | CI hook smoke test; [test_agy_hooks.py:128-144](../../tests/test_agy_hooks.py) |
| Internal error (fail-closed) | exit 2, stderr `BLOCKED: sdlc guard internal error ...` | exit 0, JSON deny | `sdlc_hook._fail_closed` on the baseline |
| Tracing off | decision and output as above; no trace file | same | baseline run with `SDLC_TRACE_LEVEL=off` |
| Recorder failure (unwritable trace directory) | decision and output as above; no event | same | baseline run with the same fixture |

### Recipient payload table

| Recipient | Before I1 | After I1 | Planted-marker check |
| :--- | :--- | :--- | :--- |
| Local trace file (`.sdlc/traces/`, gitignored) | tool input and deny reasons, including repository paths | adds warning entries, including repository paths, after `_prep` | a secret-shaped token placed in a path is redacted; the file-name marker is present (expected: this store already holds paths) |
| Model context | nothing from an allowed PreToolUse | nothing (unchanged) | for the allow-with-warning fixture, marker absent from stdout and stderr of every adapter (deny output already names the denied path and is unchanged) |
| Host UI / stderr | deny reasons | unchanged | as above |
| `sdlc_trace.py summary` output | counts and top block reasons | adds warning counts only | marker absent |
| `sdlc_trace.py export` (`trace-summary.md`, committed) | counts and top block reasons | adds warning counts only | marker absent |

### W2 Acceptance criteria

| # | Behaviour | Must still fail / stay unchanged | Oracle (not written for I1) | Evidence |
| :--- | :--- | :--- | :--- | :--- |
| C1 | Every guard decision equals the base | every base deny stays a deny with the same reasons | `guard_diff_fuzz.py` against the baseline (and PLAN-016's latest merged guard, if any) for roles `main` and `dev-coding-agent` | counts per base and role |
| C2 | Every adapter output equals the base in all six matrix rows | Antigravity deny stays exit 0 with JSON deny; Claude/Codex deny stays exit 2 | matrix oracles above, run on base and candidate | byte comparison per fixture |
| C3 | With tracing on and a writable store, a PreToolUse event carries `decision.warnings`: an empty list for a normal read, two entries for a two-target patch outside planning paths (one tool call), and the deny reasons plus any warnings for a deny | tracing off writes no file; a recorder failure writes no event and changes no decision; a secret-shaped token in a path is redacted | redaction rules in `redact.py`; [test_trace.py:242-247](../../tests/test_trace.py); trace schema | new test file output |
| C4 | `summary` and `export` report `warning_items` (entries), `allowed_calls_with_warning` and `denied_calls_with_warning` (PreToolUse events with at least one entry), over `events_with_warning_data` (events carrying the key); events without the key are reported as "no warning data" | a store with only older events reports zero items over zero events with data, not zero over all events; no warning text appears in either output | existing summary output on a fixture store; marker check | before/after output |

### W3 Claim scope

I1 records warnings when tracing is enabled and the event is written successfully. It does not deliver anything to the model, does not change any adapter output, does not enforce routes, and does not show that agents see or follow warnings. New data goes only to the local, gitignored trace store; committed outputs receive counts only.

### Design and files

1. `scripts/sdlc_hook.py`: pass `decision.warnings` to `_trace`. No change to any printed output or exit code.
2. `scripts/sdlc_guard/trace.py`: write `decision.warnings` through `_prep` on every event that has a decision.
3. `scripts/sdlc_guard/trace_cli.py`: the C4 counts in `summarize`, `summary` and `export`.
4. `docs/contracts/trace-event.schema.json`: optional `decision.warnings`.
5. New test file `tests/test_hook_warnings.py`: matrix differential (C2), recorder cases (C3), counts and marker checks (C4). No existing oracle is edited.

Estimated size: 80–150 changed lines.

### Verification

```bash
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -v
python3 -I scripts/guard_diff_fuzz.py --base 0861d9ef8ddddff83ee672e93a8fa1dfc56bdf33 --n 3000
python3 -B scripts/sync-adapters.py --check
python3 -B scripts/validate-contracts.py --check-defaults
SDLC_TRACE_LEVEL=off python3 -B evals/run_evals.py --mode contract
python3 -B scripts/validate-pr-governance.py
git diff --check
```

Add a second `--base` with PLAN-016's latest merged guard if one exists when I1 is built. CI matrix: Ubuntu, macOS, Windows × Python 3.10, 3.12.

### Rollback

Revert the I1 commit. Events already written with `decision.warnings` stay readable because readers use `.get` and the schema field is optional.

### W4 Self-review (matrix completion)

| Table | Cells | Gaps found by the author in this revision |
| :--- | :--- | :--- |
| Adapter × outcome | 6 outcomes × 2 adapter families, each with an oracle | Revision 2 had only the Antigravity allow oracle; deny, internal error, tracing off and recorder failure are now listed. |
| Recipient payload | 5 recipients, each with a marker check | Revision 2 checked only the trace; `export` writes into a committed file, so it is limited to counts. |
| Run-time observability (W3) | every condition in C1–C4 | Removed the per-host-version condition (the hook knows only `--platform`); units and the missing-data value are defined in C4. |

### W6 Review budget

The next review is the second review of I1 and the last within budget. If it finds a Major of a class already found, I1 stops and returns to the Human with an RCA instead of a further revision.

## Gate 2 request

1. Approve packet I1 (record-only scope, matrices, criteria C1–C4, files above).
2. Agree that W1–W7, as extended in revision 3, govern all later PLAN-018 packets.
3. Name an independent reviewer for I1 and confirm the maintainer commits the protected changes.

## Closeout · packet I1

| Item | Evidence |
| :--- | :--- |
| Merge | [PR #38](https://github.com/chakrits/ai-agent-framework/pull/38), merge commit `3efb9a09d69fe96b2decbb7c2c377a4e7c24e0dd`, 2026-12-13 22:11:14 +07 |
| Code equals the reviewed revision | `git diff db8beed 3efb9a0 -- scripts docs/contracts tests` is empty |
| CI at the PR head `3234266` | SDLC Framework Validation run completed with success |
| Reviews | [implementation review](plan-018-i1-implementation-review.md): `approved_for_human_gate` at `db8beed` |
| Gate 3 | `Approved` for I1 only, 2026-12-13 22:07:13 +07, recorded in the review |

**Delivered:** unrouted-write warnings are recorded in the local trace (20 entries per decision plus `warnings_total`) and counted by `sdlc_trace.py summary` and `export`. No allow/deny decision and no hook output changed.

**Still open** (accepted at Gate 3 or pre-existing; none is scheduled unless listed)

| Item | Summary | Where it goes |
| :--- | :--- | :--- |
| R2-3, R2-4, R3-1 | guard corpus lacks destructive-command, route-state and `enforce` cases; fixture capture script not in the repository; some mutants survive, including environment-secret redaction for warnings | test follow-up |
| SEC-I1-02 | a URL password inside a normalised path is still recorded in the local trace | redaction packet (with D-C) |
| SEC-I1-03, SEC-I1-04, m-5 | counts are entries, not targets; `export` counts only events bound to a work item; malformed events | I2b and before I5 uses the counts |
| SEC-I1-05, SEC-I1-06, m-7 | wording and test gaps; commit history | no action planned |
| Pre-existing | long deny reasons exceed the hook timeout; host behaviour on a timeout is unknown; the trace store is not tamper-evident; redaction patterns are quadratic | PLAN-016 and the redaction packet |
| No trace summary for PLAN-018 | no event in the local store is bound to it | I2b |

**Process lessons for I0:** mutation check per criterion with recorded results; resource bound table for every per-call data path; a test that compares any shortcut of a protective step with the original path; golden outputs captured from the baseline and independent of the host; a Gate 2 condition to evidence table in the digest.

## I0 closeout

[Packet I0](plan-018-i0-plan-quality.md) received [Human Gate 3 approval](plan-018-i0-review.md#6-human-gate-3) with [verification trace](../handoff/plan-018-i0-trace.md). See the I0 packet for its own Gate 2 decision.

[PR #41](https://github.com/chakrits/ai-agent-framework/pull/41) landed the plan and templates at `246814c`. [PR #42](https://github.com/chakrits/ai-agent-framework/pull/42) merged the validator and tests at `c0142e9` on 2026-12-13 23:17:10 +07 (Asia/Bangkok). The merge tree matches reviewed head `85cd152`. All six [post-merge CI jobs](https://github.com/chakrits/ai-agent-framework/actions/runs/49133048808) passed on `c0142e9`. See the [change digest](../handoff/plan-018-i0-digest.md) for local evidence.

The validator checks structure. Reviewers still verify mutation results, resource assumptions and the Gate 2 evidence mapping. I1 follow-ups remain open. I2a depends on the first merged PLAN-016 guard increment. No additional packet is approved here.
