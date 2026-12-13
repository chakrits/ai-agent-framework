---
plan_id: PLAN-NNN
packet: optional-packet-id
work_type: framework_change
risk_tier: high
status: draft_pending_gate_2
baseline: <commit-sha>
release: vX.Y.Z
---

# PLAN-NNN — <Short Title>

<!--
  Framework Plan Template (PLAN-018 I0).
  Use this template for new framework plans under docs/plans/plan-NNN-slug.md.
  INT work-items continue to use docs/templates/plan.template.md.

  Validator rules:
  - Exactly one ## W1, ## W2, ## W3, ## W4 heading in order, each with non-empty body.
  - All four required pipe tables below must keep exact column headers and >= 1 data row.
  - No blank cells, TODO, TBD, or bare N/A (always give a reason after N/A, e.g. "N/A no warning mode").
  - No embedded pipes inside cells.
  - Explicit "Monotonicity:" and "Shortcut:" lines under ## W4.
-->

## Human decision requested

- D1. <Decision summary, scope, and independent reviewer/maintainer conditions.>

Excluded: <Explicitly list out-of-scope items.>

## W1 Contract inventory

| Baseline contract | Current behavior | Proposed delta and compatibility |
|---|---|---|
| `<contract-or-script-link>` | `<current behavior>` | `<proposed change and compatibility notes>` |

### Adapter × outcome

| Adapter | Allow | Warning | Deny | Internal error | Tracing off | Recorder failure |
|---|---|---|---|---|---|---|
| `<adapter-name>` | `<expected outcome>` | `<expected outcome or N/A with reason>` | `<expected outcome>` | `<expected outcome>` | `<expected outcome>` | `<expected outcome or N/A with reason>` |

## W2 Behavioral criteria

| ID | Required behavior | Negative or boundary | Independent oracle and evidence | Mutation |
|---|---|---|---|---|
| `C1` | `<positive behavior>` | `<negative or boundary case>` | `<independent fixture/oracle and command>` | `<mutation that turns passing test red>` |

### Recipient × payload

| Recipient | Permitted payload | Marker check |
|---|---|---|
| `<recipient>` | `<permitted output surface>` | `<planted-marker absence expectation>` |

## W3 Claim scope and resource bounds

`<Snapshot date, baseline SHA, measured test/inventory scope, and explicit unknowns.>`

| Data path | Proposed bound per invocation | Overflow behavior |
|---|---|---|
| `<data path>` | `<bound>` | `<reject/truncate behavior without leaking data>` |

## W4 Self-review and execution

Monotonicity: `<Explain how every prior rejection/denial remains rejected. For changes to scripts/sdlc_guard/, include the explicit CA-1 criterion: every command blocked by base must remain blocked, verified against a recorded corpus with zero base-deny to candidate-allow cases and an explicit counterexample check.>`

Shortcut: `<Compare any shortcut or early-return path against the baseline path and verify only intended diagnostics differ.>`

1. `<Step 1: Freeze baseline and independent reviewer fixtures; add failing tests.>`
2. `<Step 2: Implement changes and update contracts/templates.>`
3. `<Step 3: Run verification commands, mutation checks, and independent code/security review.>`
4. `<Step 4: Prepare Change Digest (docs/handoff/plan-NNN-digest.md) with Gate 2 condition-to-evidence rows before Gate 3.>`

```bash
python3 -B scripts/validate-pr-governance.py --plan-file docs/plans/plan-NNN-slug.md
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -v
SDLC_TRACE_LEVEL=off python3 -B evals/run_evals.py --mode contract
python3 -B scripts/validate-contracts.py --check-defaults
python3 -B scripts/sync-adapters.py --check
python3 -B scripts/validate-context-budget.py
git diff --check
```
