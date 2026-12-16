---
plan_id: PLAN-020
parent_plan: PLAN-013
packet: S6-02
work_type: framework_change
risk_tier: high
status: gate_2_approved
approval_ref: "Human chat 2026-12-16 PLAN-020 Gate 2, D1 to D6 as recommended"
reviewed_plan_sha256: 398a290baada7a00eb3bc722cd4b56398240430d81096c29dc4d30bc1cbd5c0b
baseline: 96bd40b058d8a02e5d43d0d831a481512ee6ff16
release: v0.9.0
---

# PLAN-020 — Inspect every layer of a shell wrapper (S6-02)

Outcome sought: when a command hands text to another shell (`bash -c`, `sh -c`, `zsh -c`, `dash -c`, `powershell -Command`, `cmd /c`), the guard decides on everything that shell will read, wherever the wrapper sits in the command.

This repository is public. Input shapes and measurements stay in the maintainer's private record (`.sdlc/security/plan-020/`) and are cited here by class and ID. The weakness itself is already public: [threat model](../guides/guard-threat-model.md) and [ROADMAP](../../ROADMAP.md) list S6-02 and R5-M4 as open.

## Route

- **Checkout** `.worktrees/PLAN-020`, branch `docs/PLAN-020-wrapper-inspection`, from `main` at the baseline SHA above (v0.9.0). The active route is set by the maintainer; no code change before Gate 2.
- **Governance** [AGENTS.md](../../AGENTS.md) → [Constitution](../operating-model/constitution.md) → [Core Bootloader](../workflow/core-bootloader.md). High-Risk Framework Change on `scripts/sdlc_guard/`.
- **Evidence** PLAN-013 audit round 6 (S6-02, private), [PLAN-016](plan-016-guard-high-followup.md) (deadline, budgets, monotonicity method), [PLAN-013 §17](plan-013-guard-hardening.md).
- **Gate 2** approved by the Human on 2026-12-16 for D1 to D6 as recommended. The plan was not independently reviewed before approval; the independent reviews happen on the committed change (step 4 of W4).
- **Not independent evidence:** the prototype below was written and measured by the author of this plan.

## Human decision requested

- D1. Scope. Fix S6-02 and R5-M4 with one mechanism: analyse every text a wrapper hands to a shell, in every segment of the command, and add the result to the existing analysis. Existing denials are kept as they are. Recommended.
- D2. Alternatives considered. (a) Analyse only the outer command text as well as the inner string: fixes S6-02 but leaves R5-M4 (a wrapper after another command) allowed, so a one-line variant stays open. (b) Record S6-02 as an accepted limit and document it: no code risk, leaves the cheapest bypass open. (c) Split the command into segments and unwrap each, replacing the current unwrap: the first prototype of this shape turned base denials into allows for `cmd /c` and `powershell -Command`, so it is rejected. Recommended: the additive design in D1.
- D3. Depth. The current unwrap stops after 3 levels. A wrapper nested deeper than the supported depth is denied with a stable diagnostic instead of being analysed as plain text. This is a new, stricter rule and needs your approval; recommended.
- D4. Process as in PLAN-016: Claude Code implements in a scratch tree; the maintainer applies protected-path patches and commits them (`SDLC_ALLOW_PROTECTED=1`); fresh `code-reviewer-agent` and `security-audit-agent` review; at most two review rounds (W6), then stop and re-scope.
- D5. CI for Python 3.10 and 3.12 and the three operating systems runs at push and PR time, as in PLAN-016 D17.
- D6. Privacy as in PLAN-016 D8: probe strings, fixtures and measurements stay private; this plan and the Change Digest cite classes and IDs only.

Excluded: S6-01, S6-01b and M6-1 (comment and redirect accounting, a separate plan); other wrappers (`env`, `sudo`, `nohup`, `xargs`, `eval`, `source`, command substitution); heredoc and quote handling (S5-03 and related); host settings; `policy.json`; redaction; the trace schema.

## Increments

| Id | Subject | Files | Applied by |
|---|---|---|---|
| A1 | Layered analysis and the depth rule, with tests | `scripts/sdlc_guard/commands.py`, `scripts/sdlc_guard/guard.py`, `tests/test_guard_hardening.py`, `tests/test_commands_crossplatform.py` | maintainer (protected paths) |
| A2 | Threat model and ROADMAP wording, Change Digest | `docs/guides/guard-threat-model.md`, `ROADMAP.md`, `docs/handoff/plan-020-digest.md` | Claude Code |

## W1 Contract inventory

| Baseline contract | Current behavior | Proposed delta and compatibility |
|---|---|---|
| `commands.detect_family` ([commands.py:383](../../scripts/sdlc_guard/commands.py)) | Tokenises the whole command, unwraps up to 3 wrapper levels and returns one `(family, inner)`. For `bash -c` it keeps only the string after the flag and drops every later token. A wrapper that is not the first word is not unwrapped | Unchanged and still returns the same value, so its existing callers and tests are unaffected. A new function lists every layer; `detect_family`'s result is always one of them |
| Command analysis in `guard.decide` ([guard.py:362](../../scripts/sdlc_guard/guard.py)) | Analyses only the `inner` returned above; the command as written is not analysed when it was unwrapped | Analyse each layer: the existing `inner`, the command as written, and the string each wrapper in any segment hands to a shell. Reasons, path checks, write targets and unresolved-directory writes are the union over layers. Nothing in the old analysis is removed |
| Size and budget rules (`MAX_ANALYZED_CHARS` 262,144, retained-bytes and path-check budgets from PLAN-016 A4) | Applied once, to the one text analysed | Applied to every layer. Exhausting any budget in any layer is a deny with the existing diagnostic. A layer is never longer than the command that contains it |
| Nested-wrapper cap (`for _ in range(3)`) | After 3 levels the remainder is analysed as plain text, so a wrapper below that is not unwrapped | Same cap for unwrapping. If the remainder at the cap is still a wrapper, the decision is a deny with one stable diagnostic (D3) |
| Hook deadline ([sdlc_hook.py](../../scripts/sdlc_hook.py), PLAN-016 A6, 12 s) | Supervisor returns its own deny if the worker has no verdict by the deadline | Unchanged. More analysis happens inside the worker, so it must fit the deadline (W3) |
| `fail_closed_unresolved_cd` role rule (guard.py) | Reads `facts.unresolved_writes` of the one analysis | Reads the union over layers |
| Trace decision record | `decision.reasons` is a list of text | Same shape; reasons from other layers are added to the same list and de-duplicated as today. No schema change |
| `tests/test_commands_crossplatform.py::TestFamilyDetection` | Pins `detect_family` for powershell, bash `-lc` and `cmd /c` | Must pass unchanged |
| `scripts/guard_diff_fuzz.py`, `tests/test_guard_properties.py` | Check that nothing the base denies is allowed | Must pass unchanged. They cannot find the S6-02 class because the base allows it, so C2 adds its own oracle |
| [Threat model](../guides/guard-threat-model.md) line on wrappers | Lists S6-02 as a known gap | Rewritten to the supported boundary after A1 |

### Adapter × outcome

The guard decision is the same for every host; only the host's exit mechanism differs. Exit codes, stdout, stderr and the permission flow do not change.

| Adapter | Allow | Warning | Deny | Internal error | Tracing off | Recorder failure |
|---|---|---|---|---|---|---|
| Claude Code | same as baseline for commands the new layers do not deny | N/A the guard has no warning mode for command analysis | exit 2 with the existing reason text, plus reasons from the added layers | the worker reports it and fail-open applies as today; no verdict is a deny (PLAN-016 F4) | no file written; decision unchanged | decision unchanged |
| Codex | as above | N/A as above | exit 2 with the same reasons | as above | as above | as above |
| Antigravity | as above | N/A as above | exit 0 with the JSON deny carrying the same reasons | as above | as above | as above |

## W2 Behavioral criteria

| ID | Required behavior | Negative or boundary | Independent oracle and evidence | Mutation |
|---|---|---|---|---|
| `C1` | Monotonic: every command the baseline denies is still denied | Zero base-deny to candidate-allow cases; the count of compared commands is recorded | The recorded corpus frozen at the baseline SHA (the PLAN-016 P0 method, re-frozen at 96bd40b) plus `guard_diff_fuzz.py --base 96bd40b` seeds 7, 17, 27 with n 3000; counts go in the Change Digest | Replace "add layers" with "replace the old analysis by the new layers": the corpus must turn red (this happened in the first prototype) |
| `C2` | A leading wrapper no longer hides what follows it, for each of bash, sh, zsh, dash with `-c` and `-lc`, and each of six separators (semicolon, double ampersand, double bar, single bar, single ampersand, newline) | A harmless tail stays allowed; the same tail without a wrapper is the control and the wrapped decision must equal it | Private fixture list, one row per wrapper × separator × tail class (protected write by redirection, by a writing tool, a delete, a force push). Oracle: the decision for the unwrapped tail, produced by the baseline guard, not by the new code | Analyse only the first layer: every row of the tail class turns red |
| `C3` | A wrapper that is not the first word (R5-M4 class) is unwrapped in every segment, so a protected write inside it is denied | The same inner text with no protected target is allowed | Private fixture list, one row per separator × inner class; control = the inner text run unwrapped at baseline | Scan only the first segment: rows turn red |
| `C4` | Nested wrappers are analysed at every level up to the cap, including a tail at the outer level | One level past the cap is a deny with the stable diagnostic, and the diagnostic text is identical every time | Private rows for depth 1 to the cap and cap plus one; the diagnostic is asserted by exact text | Raise the cap by one without the deny rule: the cap-plus-one row turns red |
| `C5` | Everyday wrapped commands are unchanged | Zero new denials in the fuzz everyday class and in a fixed list of 40 ordinary wrapped commands (build, test, git status, cd and ls) | Fuzz report and the fixed list, both compared with the baseline decisions | Deny any command that contains a wrapper: the everyday list turns red |
| `C6` | Layer facts are combined, not replaced: an unresolved-directory write or a budget exhaustion in an outer or inner layer is a deny | A layer that analyses cleanly does not clear a deny from another layer | Unit rows where only the outer layer, and separately only the inner layer, carries the problem | Use the last layer's facts only: rows turn red |
| `C7` | Worst-case time stays inside the hook deadline with margin | Largest accepted wrapped command, a long tail after a leading wrapper, and thousands of wrappers each finish under the bound in W3 | Timing test with the floor used in PLAN-016 (8 s) and a recorded median of five runs per shape | Remove the layer limit: the many-wrappers row exceeds the bound |
| `C8` | `detect_family` returns exactly what it returned at baseline | Same value for every input in the existing tests and the corpus | Existing tests unchanged plus a comparison over the corpus | Change its return value: the existing tests turn red |
| `C9` | The threat model describes the supported boundary and no longer lists S6-02 as open; R5-M4 is listed as fixed or as accepted according to D1 | Wrappers outside the supported list are named as not covered | Reviewer reads the diff; `validate-pr-governance.py` passes | N/A docs only, checked by reading |

### Recipient × payload

| Recipient | Permitted payload | Marker check |
|---|---|---|
| Host UI and stderr | Existing deny reason text; at most one new fixed diagnostic for the depth rule; no echo of the command | A planted marker inside the inner string is absent from the new diagnostic |
| Local trace store | The deny reasons as today, redacted as today | A secret-shaped marker in a wrapped command is redacted exactly as in an unwrapped command |
| Public documents (this plan, the Change Digest, the threat model) | Classes, IDs and counts | No probe string from the private fixtures appears in any public file; a text search over the diff for the fixture strings returns nothing |

## W3 Claim scope and resource bounds

Snapshot 2026-12-16, baseline `96bd40b` (v0.9.0). The prototype ran in a scratch tree, decision-only through `--check-cmd`; no probe was executed as a command. Prototype results: for the S6-02 and R5-M4 classes and for nesting at 3 and 4 levels, base allow became deny. Fuzz seeds 7, 17 and 27 with n 3000: base-deny to this-allow 0, everyday base-allow to this-deny 0. Time through `--check-cmd`: a wrapped command of about 252,000 characters 0.82 s to 3.4 s, a 252,000-character tail after a leading wrapper 0.09 s to 0.69 s, 3000 wrappers 0.06 s to 0.29 s. Two defects of earlier prototypes (a replaced unwrap chain, a layer skipped by a de-duplication set) are covered by C1 and C3.

Not measured: the recorded P0 corpus at the new baseline, a real shell, Windows, Python 3.10 and 3.12, the other two hosts, and the numbers on the final implementation. The prototype numbers are the author's own and are not independent evidence.

| Data path | Proposed bound per invocation | Overflow behavior |
|---|---|---|
| Command as written | 262,144 characters, as today | Deny with the existing diagnostic before any parsing |
| Layers analysed per command | At most 16, breadth first, root first; each layer no longer than its parent | Beyond 16 layers: deny with the stable diagnostic of D3 |
| Unwrap depth | 3 levels, as today | A wrapper still present at the cap: deny with one stable diagnostic |
| Retained analysis bytes and path checks | Existing per-analysis budgets, counted per layer; path checks counted over all layers together | Budget exhausted in any layer: deny with the existing diagnostic; no path is checked for that layer |
| Hook time | Worst measured shape under 5 s in the prototype; deadline 12 s unchanged | Past the deadline the supervisor denies (PLAN-016 A6) |

## W4 Self-review and execution

Monotonicity: every reason the baseline produces is still produced, because the old `inner` analysis is kept and new layers only add reasons and path checks. This is the explicit CA-1 criterion: every command blocked by the baseline must remain blocked, verified against the corpus re-frozen at 96bd40b and the differential fuzz at seeds 7, 17 and 27, with zero base-deny to candidate-allow cases and the number of compared commands written in the Change Digest. The first prototype failed this check by replacing the old analysis; the mutation in C1 keeps that failure visible.

Shortcut: the early returns (oversize command, `over_budget` facts, path-budget overflow) skip path checks. With several layers, one layer's early return must not hide another layer's deny, so reasons are collected from every layer before the decision and a skipped layer adds its own deny. Verified by C6 against the baseline path for a single layer, where only the added diagnostics may differ.

1. Freeze the baseline: re-freeze the P0 corpus at 96bd40b, write the private fixtures for C2 to C4 with controls produced by the baseline guard, add failing tests, and confirm they fail at baseline for the right reason.
2. A1: implement the layered analysis, the depth rule and the layer limit in a scratch tree; run the full suite, the corpus and the fuzz; run the mutants of C1 to C8 and record how many are killed.
3. The maintainer applies the A1 patch to the protected paths and commits it; CI runs the three systems with Python 3.10 and 3.12.
4. Independent `code-reviewer-agent` and `security-audit-agent` review the committed change (round 1; round 2 only if a Blocker or Major of a new class is found; W6 stops a third round).
5. A2: update the threat model and ROADMAP, write the Change Digest with the Gate 2 condition-to-evidence rows, and ask for Gate 3.

Rollback: revert the A1 commit as a reviewed revert; S6-02 and R5-M4 reopen and the threat model line is restored. No data migration.

```bash
python3 -B scripts/validate-pr-governance.py --plan-file docs/plans/plan-020-wrapper-inspection.md
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -v
SDLC_TRACE_LEVEL=off python3 -B evals/run_evals.py --mode contract
python3 -B scripts/validate-contracts.py --check-defaults
python3 -B scripts/sync-adapters.py --check
python3 -B scripts/validate-context-budget.py
git diff --check
```

## Amendment A1 review round 1 and accepted limits

Recorded 2026-12-16. A1 is committed as `de58a70`. The independent code review returned approve with conditions (Blocker 0, Major 2, Minor 7). The independent security review returned blocked_security (High 2, Medium 2, Low 3, Info 4). Both found no command that the baseline denied and A1 allows. The Human decided to stop changing code and to record the findings below as accepted limits for Gate 3 consideration (W6: this was review round 1; no round 2 is planned). Details stay in the private record `.sdlc/security/plan-020/review-r1/summary.md`.

| ID | Class | Status |
|---|---|---|
| F1 | Argument layouts of a wrapper that the guard does not recognise, so the string it hands to the shell is not read (same class as S6-02, in scope of D1) | Open, accepted limit. Reproduced by the author; found by both reviews |
| F3 | Shell names and flag spellings of wrappers that are not in the recognised list | Open, accepted limit |
| F2 | Commands under shell control keywords are not analysed, with or without a wrapper (found by the security review; present at the baseline) | Open, pre-existing; proposed as a separate plan |
| F4 | Prefix commands that take options before a wrapper (excluded by D1) | Open, excluded |
| F5 | An exception in a later text is an allow when the Human sets `SDLC_GUARD_FAIL_OPEN=1` | Open, Low; not reproduced by the author |
| m1 | An ordinary wrapped command that names an allow-listed secret example file is now denied. This contradicts criterion C5 for that class | Open, accepted deviation from C5 (reproduced by the author) |
| m2 to m7 | Layer cap counts the old text (14 wrapper strings when the command starts with a wrapper), no test for path-budget accounting across texts, weak marker test, two inaccurate comments, hand-edited baseline fixture (cases 164 and 165, reasons added only), plan lists a test file that was not changed | Open, minor |

What A1 does close: S6-02 and R5-M4 for the layouts the guard recognises, with the monotonicity evidence in the Change Digest. It does not close S6-02 for every layout; the threat model and ROADMAP say so.
