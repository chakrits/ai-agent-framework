---
plan_id: PLAN-018
packet: I0
review_type: independent_code_and_security_review
date: 2026-12-13 22:48:30 +07 (Asia/Bangkok)
verdict: approved_for_human_gate
---

# PLAN-018 I0 — Independent Review Record

## 1. Review Scope & Separation of Duties

- **Branch / Worktree:** `codex/plan-018-i0-gate2` (`/Users/maclab/.codex/worktrees/plan-018-i0/ai-agent-framework`)
- **Spec Reference:** `docs/plans/plan-018-i0-plan-quality.md` (Gate 2 approved by Human on 2026-12-13 under D1, D2, D3 + explicit exceptions for `plan-016-guard-high-followup.md` and `plan-017-int-001-a1-alignment.md`).
- **Independent Reviewers:**
  - `code-reviewer-agent` (conversation `97deb777-53a4-463f-8201-88d87dabddac`) — **Pass** (0 Blockers, 0 Majors, 4 Minors)
  - `security-audit-agent` (conversation `10e21c5a-1a48-4bef-95cb-a6d096fc3354`) — **approved_for_human_gate** (0 Blocker, 0 Major, 2 Minor, 5 Pass)

## 2. Findings Summary & Resolution

| Reviewer | Severity | Finding | Resolution |
|---|---|---|---|
| `security-audit-agent` | Minor | Embedded NUL byte (`\x00`) in path raised uncaught `ValueError` instead of `[PLAN_UNSAFE_PATH]` | Fixed in `scripts/validate-pr-governance.py` (`_is_safe_repo_file`, `_resolve_plan_candidate`): reject `\x00` early and catch `(OSError, ValueError)` |
| `security-audit-agent` & `code-reviewer-agent` | Minor | Absolute path resolution against unresolved `repo_root` on symlinked temp roots (e.g. `/var` vs `/private/var`) | Fixed in `scripts/validate-pr-governance.py` (`_resolve_plan_candidate`): fallback to `p.relative_to(root_resolved)` before leaf checks |
| `code-reviewer-agent` | Minor | Missing `-1` / `=` / `+1` W3 boundary assertions (`31`/`32`/`33`, `262143`/`262144`/`262145`, `19`/`20`/`21`, `255`/`256`/`257`) | Fixed in `tests/test_framework_plan_quality.py` (`test_c6_resource_bounds_and_planted_marker_privacy`) |
| `code-reviewer-agent` | Minor | Missing explicit unit assertions for `PLAN_EMPTY_TABLE`, `PLAN_TABLE_CELL_COUNT`, `PLAN_INVALID_MONOTONICITY`, `PLAN_INVALID_SHORTCUT`, and `framework-plan.template.md` | Fixed in `tests/test_framework_plan_quality.py` |
| `code-reviewer-agent` | Minor | `except OSError: pass` in symlink test silently skips | Fixed in `tests/test_pr_governance.py`: replaced with `self.skipTest(...)` |

## 3. Original verdict (superseded)

- **Blockers:** 0
- **Majors:** 0
- **Minors:** 0 open (all 6 Minor findings resolved and re-verified)
- **Verdict:** `approved_for_human_gate` — ready for Human Gate 3 review and commit/PR decision.

## 4. ALT2 RCA before remediation

- M-01 (Major). W-only slicing treated sibling sections as children. Require H1/H2 boundaries and retain H3.
- M-02 (Major). Three-character prefix matching lost fence width and closing syntax. Track opener and validate the full closer.
- M-03 (Major). Repeated list searches for first occurrence made duplicate processing quadratic. Keep first sections only.
- M-04 (Minor). Rendering limits ran after collection. Bound storage at insertion across the invocation.

The previous fixtures lacked these structural counterexamples. Add negative fixtures before fixing, then repeat independent review.

## 5. ALT2 independent re-review and postmortem

Independent reviewer review_i0 checked validator SHA-256 423eb398193f0d793db046b62d2b5b16820ee768ec6313e588a9297c1123e819.
Four new tests first reproduced 11 failing assertions/subtests. The independent structural corpus went from 8/18 to 18/18.

| Finding | Resolution | Independent evidence |
|---|---|---|
| M-01 | ATX H1/H2 terminate sections, H3 stays nested | Appendix inversion and indented headings pass |
| M-02 | Check marker, run length, indentation and trailing text | Backtick and tilde examples rejected, valid longer closers accepted |
| M-03 | First sections keyed by token | 2,000 duplicates, list.index calls fell from 2,000 to zero |
| M-04 | Shared bounded diagnostic collector | 19/20/21/201 messages across files, 4/4 retain missing digest rejection |

C6 follow-up: a one-byte limit mutation initially survived because the fixture inherited the production limit. Pin W3 values in tests. Reviewer independently confirmed the final 262145-byte mutant fails and the unchanged suite passes.
Future reviews should invert valid fixtures and derive boundaries from the approved spec. This parser supports the documented subset, not full CommonMark.

**Decision:** M-01 through M-04 resolved. No new Major or Blocker in scope. The [post-binding verification snapshot](../handoff/plan-018-i0-trace.md) covers 3 completed calls and 6 events. Earlier implementation and review activity is outside this window. Human Gate 3 approved for I0 only.

## 6. Human Gate 3

Recorded 2026-12-13 23:06:21 +07 (Asia/Bangkok) from the maintainer’s explicit approval in this session after ALT2 review and trace verification. Scope covers PLAN-018 I0 on v0.7.0. Commit preparation requested. Commit, publication and merge remain separate actions.

## Council Pressure-Test

Reviewer dissent: “A green template is weak evidence if the same packet still passes when it exists only as an example.”
Resolution: independent example-only inversions and cross-file budget checks above.
