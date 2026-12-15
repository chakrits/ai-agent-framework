---
plan_id: PLAN-016
parent_plan: PLAN-013
work_type: framework_change
risk_tier: high
status: gate_2_approved
approval_ref: "Human chat 2026-12-15 PLAN-016 Gate 2 revision 8"
reviewed_plan_sha256: c3e291eb4301df4a932ff245da17f177ceb9925bc97a82c8f8f4f6e9d9460a54
approved_revision: 7
approved_revision_ref: "Human chat 2026-12-14 PLAN-016 Gate 2 revision 7"
approved_revision_sha256: 755d7e9de1ede2e26a0331ff25ca79150d2ac8b925374de844aa59f147581d85
revision: 8
baseline: 84f8e4374bc981fdf7d7e0aafd5d436a6b204d3a
release: v0.8.1
---

# PLAN-016 · Guard Hardening Follow-up

Outcome sought: the guard returns its deny to the host before the host deadline, for every input it accepts.

**Revision 8** adds work after the independent reviews of the implementation. A1 to A5 (revision 7, approved) are committed on this branch up to `bab6583` and stay as they are. Gate 2 for the added increments below was approved on 2026-12-15, see below. Revision 7 text as amended is kept privately (the SHA-256 of the approved text is in the front matter).

This repository is public. Finding locations, input shapes and measurements for new findings stay in the maintainer's private record and are cited here by ID.

## Route

- **Checkout** `.worktrees/PLAN-016`, branch `docs/PLAN-016-guard-high-followup`, five commits (`c15c39c` to `bab6583`) on `3eb3894`. At `3eb3894` `scripts/sdlc_guard`, the hook and the guard tests are unchanged from the baseline SHA above. The active route was set by the maintainer for revision 7; revision 8 needs it confirmed.
- **Governance** [AGENTS.md](../../AGENTS.md) → [Constitution](../operating-model/constitution.md) → [Core Bootloader](../workflow/core-bootloader.md). High-Risk Framework Change. No code change before the maintainer sets the active route.
- **Evidence** [PLAN-013 §17](plan-013-guard-hardening.md), [postmortem](plan-013-postmortem.md), [threat model](../guides/guard-threat-model.md).
- **Supersedes** revision 6 (SHA-256 `3819df5e971a7e6cd81f0c9aeb0ceddbe94d463362a29a5bdc547cc765fcb3b0`, kept privately).

## Why revision 6 was returned

Independent code and security reviews on 2026-12-14 both asked for revision. Descriptions are withheld until the fix is merged (D8) and are kept in the private record `P16-REV6`.

| ID | Level | In scope of this plan |
|---|---|---|
| S6-03 | High | Yes |
| R1 | High | Yes |
| R2 | High | Yes |
| R3 | High | Yes |
| R4 | High | Yes |
| R5 | Medium | Yes |
| R6 | Medium | Yes, through C1 |
| R7 | Medium | Yes, through W3 |
| R8 | High | Yes, added during A2 |
| R9 | High | Yes, added during A3 |

Host behaviour when a hook exceeds 30 seconds is **not verified** on any host. P0 measures it.

## Why revision 8

Three independent reviews of `bab6583` on 2026-12-14 (security A1 to A4, code A1 to A5, security A5) returned `blocked_security` and `changes_requested`. Neither security review nor the code review found a deny that became an allow. Descriptions stay private (D8) in the record `P16-IMPL`.

| ID | Level | State | Proposed here |
|---|---|---|---|
| R2 | High | Closed for the routines it named | none |
| R10 | High | Open; also on `3eb3894` | A7 |
| R11 | High | Open; also on `3eb3894` | A7 |
| R12 | Medium | Open; introduced by A5 | A8 |
| R13 | Medium | Open; also on `3eb3894` | A8 if D16 is (a) |
| R14 | Major | Open; criterion C2 not met | A6 |
| R15 | Medium | Open; see S6-04 | D15 |
| T1 | Minor | Two test oracle gaps and timing-only growth tests | A6 to A8 |

S6-03, R1, R3, R5, R6, R7, R8 and R9 were judged closed by the security review, R9 by reading. Findings that no increment fixes are bounded by the deadline in A6 or listed as excluded.

The sweeps made by the implementer found fewer slow paths than the reviewers did. Fixing each reported path is therefore not enough to meet the outcome; A6 makes the outcome hold by construction.

## Human decisions

Recorded 2026-12-14 18:34:19 +07 from the maintainer's chat: D1 to D7 as recommended, D8 (b), D9 (a). Gate 2 was approved separately, below.

- D1. Scope is S6-03 plus R1 to R5.
- D2. The maintainer runs a host timeout probe in a throwaway project outside this repository before any code change. A host that cannot be probed counts as fail-open.
- D3. If any host lets the command run, this plan goes before S6-02. If every probed host blocks, return to the maintainer to reorder.
- D4. R3 is bounded by skipping work that cannot succeed, with the same fail-closed answer, plus caps on count and total time.
- D5. The R4 redaction change is approved as its own commit with its own security review.
- D6. Increment B is dropped from this gate.
- D7. The raised cap values in W3 apply, to be confirmed by measurement before they are frozen.
- D8. Finding descriptions stay private until the fix is merged.
- D9. The Claude Code session implements. Fresh code-reviewer and security-audit agents review. The maintainer applies protected-path patches and commits them.

Excluded: S6-01, S6-01b, M6-1, S6-02, R5-M4, S6-05 and the other PLAN-013 Medium and Low items; host settings; policy file changes.

### Revision 8 decisions

Recorded 2026-12-15 17:56:24 +07 from the maintainer's chat: D10 to D17 as recommended, D18 (b). Each decision below shows its options and the recommendation that was taken.

- D10. **Deadline mechanism.** Options: (a) a supervisor: the hook starts the checking process as a child and, if it has not finished in time, ends it and returns the deny itself; (b) a timer signal in the same process, which does not exist on Windows; (c) none. Measured here: a watchdog thread fired at 6.3 s instead of 2.0 s while a slow match held the interpreter, a timer signal fired at 2.0 s on macOS, and the supervisor costs about 30 ms per call (12 ms to 42 ms for a bare child; median hook 52 ms now). Recommended: (a).
- D11. **Deadline value.** All three hosts are configured with 30 for the pre-tool hook; only Claude Code CLI was probed (seconds, fail-open). Options: 12 s, 10 s. Recommended: 12 s, the worst accepted ordinary case being under 3 s.
- D12. **Order.** Options: (a) A6 deadline first, then A7 and A8; (b) fix R10 and R11 first. Recommended: (a), because the deadline is the only change that makes the outcome true by design.
- D13. **Lookup time (R14).** Options: (a) take the lookup budget from the time left on the deadline, at most 6 s; (b) keep 10 s and amend C2 to the deadline. Recommended: (a).
- D14. **R11 fix.** Options: (a) a check in `guard.py` that refuses the unsafe path tokens, measured against the worst many-token case before it is frozen; (b) change the matcher in `paths.py`, which is outside the approved files. Recommended: (a).
- D15. **R15.** Options: (a) no new cap; the deadline bounds it and C2 is amended to say so for this shape; (b) a cap on the length of one word, value chosen by measurement. Recommended: (a).
- D16. **R13.** It is fixed in `trace.py`, outside the approved files. Options: (a) include in A8, with its own security review as D5 required for redaction; (b) a separate plan. Recommended: (a).
- D17. **CI evidence.** CI runs only on GitHub, which means pushing. Options: (a) collect Python 3.10 and 3.12 results locally, then push once when all increments are done and open the PR; (b) a private mirror repository for CI first; (c) push now. Windows stays unmeasured until CI. Recommended: (a).
- D18. **Review of revision 8 before Gate 2.** Revision 7 was approved without one. Options: (a) fresh code and security reviews of this text first; (b) approve now. Recommended: (a).

### Human Gate 2 approval

Recorded 2026-12-14 18:35:33 +07: the maintainer approved PLAN-016 revision 7 in chat (SHA-256 of the text as approved is in the front matter). Revision 7 had **not** been independently reviewed when approved; the fresh code and security reviews in D9 cover the implementation and its plan conformance.

## Increments

Each is one commit with its own failing test first, and can be reverted on its own. The content of each step is in the private record.

| Step | Closes | Files |
|---|---|---|
| P0 | evidence only: host probe, frozen baseline, deny corpus | none in the repository |
| A1 | R1 | `commands.py`, `guard.py`, `sdlc_hook.py` |
| A2 | R2, R8 | `commands.py`, `guard.py`, `trace_config.py` |
| A3 | R3, R9 | `guard.py` |
| A4 | S6-03, R5 | `commands.py`, `guard.py` |
| A5 | R4 | `redact.py` |
| A6 | deadline, R14, T1 | `sdlc_hook.py`, `guard.py` |
| A7 | R10, R11, R15 per D15, T1 | `commands.py`, `guard.py` |
| A8 | R12, R13 per D16, T1 | `redact.py`, `trace.py` |
| A9 | findings of the first independent reviews (amendment below) | `guard.py`, `sdlc_hook.py`, `redact.py`, `trace.py` |
| A10 | failures of the first CI runs on the pull request (amendment below) | `guard.py`, tests |

A6 to A8 are approved with revision 8. If D12 is (b) the order of A6 and A7 swaps.

**Amendment 2026-12-14 19:52:01 +07.** R8 was found by the implementer's sweep during A2 and is the same class as R2. Its file, `trace_config.py`, was not in the approved list; the maintainer confirmed it in chat when applying A2. Its description is private (D8).

**Amendment 2026-12-14 21:22:54 +07.** R9 was found during A3 in the same function as R3. It was outside the approved findings; the maintainer confirmed it in chat by applying its patch with A3. Its description is private (D8). With A3 a role that may not edit committed tests is denied when one command needs more worktree lookups than the cap.

**Progress 2026-12-15 20:28:29 +07.** A6, A7 and A8 are committed on top of `bab6583` as `6e37c6b`, `68fe3b8` and `d113b8e`, not pushed. Findings are named by ID only (D8).

- A6: the pre-tool hook runs the checking in a supervised child process and returns its own deny at the 12 s deadline (D10, D11); the lookup budget is the smaller of 6 s and the time left (D13). Measured cost: median hook time 0.056 s to 0.117 s, 95th percentile 0.105 s to 0.191 s. A deliberately stalled check returned the deny at 12.07 to 12.08 s on all three adapters, with fail-open off and on.
- A7: R10 and R11 fixed (D14 a, in `guard.py`, not `paths.py`). R15 has no new cap (D15 a): the deadline bounds it, and C2 reads as amended below. The only verdict change is for paths over the 4096-character cap and can only add denials; the recorded 796-decision corpus is unchanged.
- A8: R12 fixed in `redact.py` and R13 in `trace.py` (D16 a). This commit changes redaction and needs the separate security review required by D5.

**Amendment 2026-12-15 (C2, R15, D15 a).** C2 holds for every shape except one very long word under nested wrappers (R15): there the hook returns its own deny at the 12 s deadline, not within 10 s. All other private shapes are measured below 10 s.

**Amendment 2026-12-15 21:15:23 +07 (A9).** The first independent code and security reviews of `d113b8e` returned `changes_requested` (no Critical or High). A9 was not in the approved text; the maintainer asked for it in chat. Commit `e113415`, not pushed. It closes the reviewers' Medium findings G-M1 (a deny-to-allow counterexample introduced by A7), R-M1, R-M2 and the Major F1 in the code review (a partial secret kept at the cut), and the Low findings F2/G-L1 (the checking process ends itself in the kernel, POSIX), G-L4 (the deny is written before the process tree is ended) and F5 (end-to-end deadline tests). The maintainer decided F4: **no usable verdict from the checking process is a deny whatever `SDLC_GUARD_FAIL_OPEN` says**; an internal error the checking process reports itself still follows that variable. A9 changes verdicts in two ways: a path over 4096 characters that ends in a line break is denied as at baseline, and a missing verdict is a deny under fail-open. Findings are named by ID (D8). Not fixed in A9, listed as residual: a secret with spaces under a key name outside the list, partial environment secrets shorter than 4 characters, a token run of 4096 characters or more with no dash or dot, the missing self-ending process on Windows, the payload read being outside the deadline, and `--check-path` and `--check-cmd` having no deadline. A second round of independent reviews is required on the exact candidate.

**Amendment 2026-12-15 (A10, CI).** The first CI run on the pull request (D17) failed on five of six jobs. A10 is three commits, `903ea41`, `55a8e14` and `9ddfff5`, applied by the maintainer and pushed. One change is in the guard: when the system refuses to resolve a path of about 32,000 characters or more (Windows with Python 3.10), the guard no longer raises; no such path exists, so no link is followed and the other checks decide. A NUL in a path still raises. It was present at baseline. The rest is tests: timing bounds of 3 s on slow runners became 8 s (the old routine took 45 s, the deadline is 12 s); a 100 KB payload no longer goes through the command line, which Windows limits to 32 KB; two tests no longer depend on the console encoding or on how the system handles a NUL. Findings are not involved. The fourth run (run 49583829444, commit `9ddfff5`) passed on all six jobs: Ubuntu, macOS and Windows with Python 3.10 and 3.12; the macOS jobs were cancelled once by the runner service and ran again.

**Note 2026-12-15 (D17).** The maintainer chose to get the Python 3.10 and 3.12 results from the CI run when the branch is pushed and the pull request is opened, not from a local run first. Until then they are unmeasured.

**Open from this work:** the test suite passes in CI on Ubuntu, macOS and Windows with Python 3.10 and 3.12 (run 49583829444, commit `9ddfff5`); the Windows process-tree end is not measured, and the host timeout behaviour of Codex and Antigravity is unprobed and counted as fail-open. Reading the payload is not under the deadline. Residuals of A8 are in the private record.

Paths are under `scripts/`; tests go in `tests/test_guard_properties.py` and `tests/test_guard_hardening.py`. If P0 changes the severity or order, return to Gate 2.

### Human Gate 2 approval, revision 8

Recorded 2026-12-15 17:56:24 +07: the maintainer chose D18 (b), approve without a prior independent review, which this record reads as approval of PLAN-016 revision 8 (SHA-256 of the text as approved is in the front matter). Revision 8 has **not** been independently reviewed. The fresh code and security reviews in D9, with the separate redaction review in D5, cover the implementation and its conformance to this text. Gate 3 is still to be decided.

## Required behaviour

- Exhausting a budget sets a flag that stays set and becomes a deny reason in every analysis pass.
- Overflow returns a `Decision`. It never raises, because `SDLC_GUARD_FAIL_OPEN=1` turns an exception into an allow.
- A directory over its cap is a denial. It is never treated as unknown or truncated, for `main` or any other role.
- A lookup that is skipped or capped gives the same fail-closed answer as an unreadable index.
- A budget diagnostic is constant text plus cap name and counts, never input.
- The deadline (A6) is part of the pre-tool hook only. When it passes, the hook returns the adapter's own deny and does not wait for the checking process or for anything it started. `SDLC_GUARD_FAIL_OPEN` cannot turn it into an allow.
- The checking process starts with the same isolation flag as the launcher.
- The deny is written before any trace work, so a slow or locked trace store cannot delay it.
- The deadline is below the smallest configured host timeout, kept so by a test that reads all three host configuration files.

## Baseline evidence

Counters below are unchanged history from revision 6, collected on the baseline with the [handoff replay](../handoff/plan-016-handoff.md#replay). They size the caps; they are not acceptance results.

| Fixture | Characters | Segments processed | Tokens processed | Entries | Logical bytes | Path tokens |
|---|---|---|---|---|---|---|
| Everyday maxima | 45 | 5 | 20 | 10 | 113 | 8 |
| echo 7999 | 86877 | 15998 | 31996 | 15998 | 93768 | 7999 |
| echo 8000 | 86888 | 16000 | 32000 | 16000 | 93780 | 8000 |
| echo 8001 | 86899 | 16002 | 32004 | 16002 | 93792 | 8001 |
| echo 16000 | 180888 | 32000 | 64000 | 32000 | 201780 | 16000 |
| operators 8000 | 54896 | 2 | 24004 | 16002 | 77786 | 8001 |
| arguments 4000 | 30894 | 2 | 8002 | 4001 | 53784 | 4000 |
| heredoc payload 200000 | 200015 | 2 | 4 | 2 | 13 | 1 |

| Fixture | Segments processed | Tokens processed | Entries | Bytes | Path tokens | Saved segments and tokens |
|---|---|---|---|---|---|---|
| echo 4000 | 8000 | 16000 | 8000 | 45780 | 4000 | 4000 and 8000 |
| echo 16000 | 32000 | 64000 | 32000 | 201780 | 16000 | 16000 and 32000 |
| directories 100 / 200 / 400 | 400 / 800 / 1600 | 800 / 1600 / 3200 | 401 / 801 / 1601 | 39274 / 168774 / 727774 | 300 / 600 / 1200 | 101 / 201 / 401 segments and 202 / 402 / 802 tokens |

## W1 Contract inventory

| Baseline contract | Current behavior | Proposed delta and compatibility |
|---|---|---|
| [Decision](../../scripts/sdlc_guard/guard.py) | One outcome per event | Same outcomes within budget; explicit deny beyond it |
| [Analysis](../../scripts/sdlc_guard/commands.py) | As at baseline | Bounded as in W3; verdicts otherwise unchanged |
| [Hook](../../scripts/sdlc_hook.py) | Returns the decision to the host | Same envelopes; fail-closed on read errors |
| [Recorder redaction](../../scripts/sdlc_guard/redact.py) | Rewrites secrets before storage | Same output on the existing corpus |
| Supervisor (A6) | The checking runs inside the hook process | A child process runs the checking; the hook enforces the deadline, ends the child on expiry and returns the deny |
| Host configuration | 30 for the pre-tool hook on all three hosts | A test keeps the deadline below the smallest value |

| Deadline outcome | Claude | Codex | Antigravity |
|---|---|---|---|
| Deadline passes | Exit 2, BLOCKED stderr | Exit 2, BLOCKED stderr | Exit 0, JSON deny |
| Same, with SDLC_GUARD_FAIL_OPEN set | Same deny | Same deny | Same deny |

| Adapter | Allow | Warning | Deny | Internal error | Tracing off | Recorder failure |
|---|---|---|---|---|---|---|
| Claude | Exit 0 | Exit 0 and bounded trace | Exit 2, BLOCKED stderr | Match frozen baseline envelope | Same decision and no event | Match baseline decision and envelope |
| Codex | Exit 0 | Exit 0 and bounded trace | Exit 2, BLOCKED stderr | Match frozen baseline envelope | Same decision and no event | Match baseline decision and envelope |
| Antigravity | Exit 0, baseline envelope | Exit 0, baseline envelope and bounded trace | Exit 0, JSON deny | Match frozen baseline envelope | Same decision and no event | Match baseline decision and envelope |

## W2 Behavioral criteria

| ID | Required behavior | Negative or boundary | Independent oracle and evidence | Mutation |
|---|---|---|---|---|
| C1 | No deny becomes an allow | Deny corpus covering each denial category for `main` and `dev-coding-agent` | Frozen baseline verdicts, `guard_diff_fuzz.py --base 84f8e437` with seeds 7, 17 and 27, and one counterexample check | Invert one deny |
| C2 | Full hook returns within 10 s for every private shape and the S6-03 reproducer | Sizes up to the character cap, inputs without that cap also at 1,048,576; trace off, info and debug | Reviewer records the maximum of five runs per shape on each adapter | Restore one old routine |
| C3 | Work is linear on each replaced path | Inputs at n, 2n and 4n | Counted work where the routine loops in Python; elsewhere a timing ratio over an eight-fold input with a stated margin, backed by a mutant that restores the old routine | Restore the old routine |
| C4 | Replaced routines accept and reject what the old ones did | At least 10,000 generated strings per routine, including near misses | Differential against the baseline function | Drop one alternative from the new routine |
| C5 | Each budget denies above and allows at its limit | One under, at and over, for each cap and both roles | Reviewer tallies operations independently | Disable one budget check |
| C6 | External lookups are bounded | Many distinct names; unreadable index; missing directory | Call count and verdicts recorded | Remove the lookup cap; turn a skipped lookup into untracked |
| C7 | Ordinary commands keep their verdicts | 39 everyday commands, both legacy timing fixtures with and without a comment, long non-ASCII and long argument commands | Baseline facts and verdicts | Return early before analysis completes |
| C8 | Warnings and diagnostics stay bounded and clean | 19, 20 and 21 warnings, synthetic markers, very many denied targets | Count and marker checks on each recipient | Echo input in the budget diagnostic |
| C9 | The deny is returned by the deadline whatever the checking does | A checking process that never ends; one that starts a child holding the pipe open; each adapter; with and without SDLC_GUARD_FAIL_OPEN | The supervisor tested directly with stand-in workers, and the real hook with a deliberately slow routine; time to the deny recorded | Never fire; honour FAIL_OPEN on expiry; wait for the pipes to close; end only the direct child; start the child without the isolation flag |
| C10 | The supervisor does not change verdicts and costs little | 39 everyday commands, the P0 corpus, both roles, three adapters | Median hook time before and after, recorded; verdicts identical to the P0 baseline | Pass a changed payload to the child |
| C11 | Each reported open slow path returns within 10 s | Every private shape for R10, R11, R12 and R15, at their limits, trace off, info and debug | Reviewer repeats the shapes and records the maximum of five runs | Restore the old routine |
| C12 | Redaction memory is proportional to the input | A long run of token characters of several MB | Peak memory against a bound, not timing | Restore the old pattern |

| Recipient | Permitted payload | Marker check |
|---|---|---|
| Host and model | Decision envelope and bounded diagnostics | Input marker absent from budget diagnostics |
| Local raw trace and authorized readers | Redacted warnings and exact total | Synthetic credential marker absent |
| Aggregate trace, CI and digest readers | Counts, timing and verdicts | Both raw markers absent |

## W3 Claim scope and resource bounds

Snapshot 2026-12-14 Asia/Bangkok. Claims cover the POSIX analyzer and the paths named by the findings. PowerShell and cmd shapes, Linux and Windows timing, Python 3.10 and 3.12, peak memory near the caps and live host timeouts are **unknown** until measured; the one host measurement is Claude Code CLI 2.1.346 (fail-open). The memory of the checking process is not bounded by the deadline. This plan does not claim that no other slow path exists.

| Data path | Proposed bound per invocation | Overflow behavior |
|---|---|---|
| Original command characters | 262144 (revision 6: 262144) | Deny before parsing |
| Tracked directory characters | 4096 (revision 6: 1024) | Deny |
| Segments across passes | 65536 (revision 6: 32768) | Deny |
| Tokens across passes | 131072 (revision 6: 65536) | Deny |
| Retained entries | 65536 (revision 6: 32768) | Deny |
| Retained logical bytes | 4194304 (revision 6: 524288) | Deny |
| Path checks | 32768 (revision 6: 16000) | Deny before resolution |
| Distinct external lookups | 64, and 10 s in total | Answer as unreadable index |
| Reported deny reasons | 50 entries plus total count | Truncate the list; the verdict is unchanged |
| Path field characters (added by A1) | 4096 | Deny before resolution |
| Characters per reported reason (added by A4) | 1000 | Cut the text; the verdict is unchanged |
| Path text from path fields and patch headers, bytes (added by A4) | 4194304 | Deny before resolution |
| Hook payload bytes (added by A1) | 33554432 | Deny, also when SDLC_GUARD_FAIL_OPEN is set |
| Hook deadline, seconds (proposed by revision 8, D11) | 12 | Deny from the supervisor; the checking process is ended |
| Distinct external lookups, total time (D13) | the smaller of 6 s and the time left on the deadline (revision 7: 10 s) | Answer as unreadable index |

A cap that fails C2 or C7 in measurement returns to Gate 2 with the observed value.

**Amendment 2026-12-14 22:40:43 +07.** The rows marked A4 were not in the approved text. The maintainer confirmed them, and the new denials they and the other caps bring, when applying A4: very long chains of directory changes, more distinct paths, segments or tokens in one command than the caps, and many files after a change into a very deep directory. Ordinary large commands in C7 stay allowed. Windows timing near the path-check cap is unknown.

**Amendment 2026-12-14 19:19:08 +07.** The two rows marked A1 were not in the approved text. The maintainer confirmed both in chat when applying A1. A payload just under the byte cap returns in under 1 s with tracing off or info; at debug level it takes about 11 s, above the C2 target, and is rechecked after A5.

## W4 Self-review and execution

Monotonicity: every command blocked by the baseline stays blocked. C1 checks this against a deny corpus and a differential with zero baseline-deny to candidate-allow cases, plus an explicit counterexample. New denials are limited to inputs over a cap.

Shortcut: each early deny and each skipped lookup is compared with the full baseline path on the same input; only the budget diagnostic may differ.

1. Run P0, then capture baseline oracles and failing tests before any code change.
2. Implement A1 to A8 one commit at a time on top of `bab6583`, never rewriting earlier commits; rerun C1 after each.
3. Run the commands below, the mutations, and fresh code and security reviews on the exact candidate, with a separate security review of redaction (D5).
4. Collect the CI evidence by the route chosen in D17, including Python 3.10 and 3.12.
5. Prepare the Change Digest with a decision-to-evidence row for D1 to D18, trace summary and postmortem before Gate 3.

```bash
SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests -q
python3 -B scripts/guard_diff_fuzz.py --base 84f8e437 --seed 7
python3 -B scripts/sync-adapters.py --check
python3 -B scripts/validate-context-budget.py
python3 -B scripts/validate-contracts.py --check-defaults
python3 -B scripts/validate-pr-governance.py --base origin/main --head HEAD
SDLC_TRACE_LEVEL=off python3 -B evals/run_evals.py --mode contract
git diff --check
```

CI must pass on Ubuntu, macOS and Windows with Python 3.10 and 3.12.

## Rollback

Revert the affected commit as a reviewed revert and keep the other protections. If a revert reopens a High finding, record it and return to security review. No data migrations. S6-03 is reopened if A4 is reverted. Reverting A6 removes the deadline and returns the checking to the hook process.

## Residual after this plan

**Added 2026-12-15 22:10 +07 after the second round of independent reviews.** The maintainer chose to stop changing code and to record these as accepted residuals for Gate 3 (descriptions private, D8): R-M1r (new after A9, a few characters of the start of some keys), R-M2r and G-M1r (both present at baseline), F3 and G-L3 (a stalled trace lock delays the exit of the hook; temporary trace files may remain), F6 (timing floors in growth tests), the payload read and `--check-path` and `--check-cmd` outside the deadline, the missing self-ending checking process on Windows, `_patch_paths` memory on very large patches, trace fields stored without redaction, and the low items listed in the private reviews. R-M2r and G-M1r are proposed as a separate plan.


S6-01, S6-01b, M6-1 and S6-02 (with R5-M4) stay open High items. Low and Info items from the reviews that no increment fixes are bounded by the deadline or listed in the private record.
