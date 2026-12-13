---
review_id: REV-018
pr_ref: https://github.com/chakrits/ai-agent-framework/pull/38
spec_ref: SPEC-018
verdict: approved_for_human_gate
---

# Code & Security Review Report: PLAN-018 packet I1 (record and count unrouted-write warnings)

Reviewed 2026-12-06 13:03:20 +07 (Asia/Bangkok) by the independent code reviewer (did not author the change). Head `dd6680288d5fa09bc16e32cba3e8586882cf4c38`, baseline `0861d9ef8ddddff83ee672e93a8fa1dfc56bdf33` (equal to `origin/main`). `SPEC-018` is the frontmatter placeholder for the approved plan [plan-018-enforced-governance-telemetry-personas.md](plan-018-enforced-governance-telemetry-personas.md) revision 3 (packet I1, criteria C1-C4) with the Gate 2 conditions G2-1..G2-3 in [plan-018-review-response.md](plan-018-review-response.md) section 7. No work item exists for this route, so this file is the Framework-tier review record.

> **Superseded:** this paragraph and the sections up to "Round 2" describe `dd66802`. The current verdict is in [R2-1 verification](#r2-1-verification) (`approved_for_human_gate`, head `db8beed`).

**Result in one paragraph.** The implementation is small, correct and does what it claims: 0 Blocker. Across my own 491,400-decision guard corpus and 78 adapter fixtures run on baseline and head, I found no change to any decision, exit code, stdout or stderr. The verdict is `changes_requested` for two Majors that are evidence and test-oracle gaps, not code defects: (M-1) the binding Gate 2 condition G2-1 was not met as written, and (M-2) the C2 byte-identity criterion is not enforced by the tests for the deny and internal-error rows (three behaviour-changing mutants pass all 16 tests). Both are closed in substance by this review's independent runs, but the in-repo oracle and the Gate 3 packet still need to be fixed or explicitly waived by the Human.

## Review Scope & Traceability Check

- **Intent / Spec:** none (Framework Change, `risk_tier: high`, no `work/<INT>/`). Spec is the plan above; approved for packet I1 only at Gate 2 (`2026-12-06 12:06:24 +07`, blob `d112f4a`).
- **Tasks Completed:** plan "Design and files" items 1-5.
- **Diff Summary (read first, before the digest):** `git diff 0861d9e HEAD -- scripts docs/contracts` is 27 insertions and 2 deletions in 4 files; plus `tests/test_hook_warnings.py` (+286, new), three plan/review documents, and the digest.

| File | Change |
| :--- | :--- |
| `scripts/sdlc_hook.py:145-147` | `_trace` passes `list(decision.warnings)` in the recorder decision dict (3 added, 1 removed). |
| `scripts/sdlc_guard/trace.py:288-289` | `build_event` writes `decision.warnings` through `_prep(w, 500, env)` when the key is present. |
| `scripts/sdlc_guard/trace_cli.py:82-89, 98, 110-113, 202-203, 225-228` | `_warning_list`; four counters in `summarize`; one `summary` text line; four `export` Markdown rows. |
| `docs/contracts/trace-event.schema.json:88-89` | optional `decision.warnings: string[]`. |

**Every behavioural difference I could find, including ones the plan does not mention:**

1. PreToolUse trace events now carry `decision.warnings` (empty list for a normal read). Intended (C3).
2. `summary` text always prints a new `warnings:` line, even for a store with no warning data; `summary --json` gains four keys; the `export` table gains four rows. Intended (C4); any external parser of these outputs would see the additions (none in this repository: grep for consumers of `trace-summary` found only `trace_cli.py` and tests).
3. **Event size is no longer bounded for large patches.** An `apply_patch` with N targets previously produced an event whose `input.command` was truncated; it now also carries N warning entries of up to about 530 characters each. Measured (see m-2): 500 targets 2,595 B to 73,998 B; 3,000 targets 2,595 B to 433,498 B; hook wall time 314 ms to 478 ms at 3,000 targets (95 ms to 123 ms at 500). Not in the plan or the digest.
4. More redaction work per hook call (one `_prep` per warning). Negligible for normal calls (2-target patch: 50 ms vs 51 ms).
5. `list(decision.warnings)` is evaluated as an argument before `trace.safe_record`'s try/except, so an exception there would fail closed through `cmd_pretooluse`. `Decision.warnings` is always a list, so this is not reachable; same pattern as the existing `list(decision.reasons)`. No finding.
6. No other caller passes a decision: `_trace` is called with a decision only from `_evaluate(record=True)` (`sdlc_hook.py:205`). `--check-path`/`--check-cmd` call `_evaluate` with `record=False`; `trace` (PostToolUse etc.), `session-start` and `context-sync` pass no decision. I confirmed by running each entry point on baseline and head (see check 4).

**Scope check (required check 2): pass.** `git diff --stat 0861d9e HEAD -- scripts/sdlc_guard/guard.py commands.py paths.py policy.json route_state.py agy_adapter.py scripts/guard_diff_fuzz.py` is empty. `git diff --diff-filter=M --name-only 0861d9e HEAD -- tests` is empty (no existing test modified). The code files changed are exactly the four in the plan's "Design and files" list; the new test file is item 5. `diff -rq` of the baseline and head `scripts/` trees shows exactly three differing files: `sdlc_hook.py`, `trace.py`, `trace_cli.py`.

## Spec Compliance & Architectural Drift

| Criterion | Result | Basis |
| :--- | :--- | :--- |
| C1 every guard decision equals base | **Pass in substance; G2-1 literal condition not met (M-1)** | `guard.py`, `commands.py`, `paths.py`, `policy.json` byte-identical to baseline. My corpus: `allowed`, `reason`, `reasons`, `warnings` equal in 491,400 of 491,400 decisions. |
| C2 adapter output equals base in six rows | **Pass by my run; test oracle incomplete (M-2)** | 78 hook runs (unrouted and routed repos), 0 differences in exit code, stdout, stderr. |
| C3 recorded shape | **Pass** | List on every PreToolUse event with a decision; `[]` for a read; two entries for a two-target patch; deny keeps reasons plus warnings; redacted and truncated like reasons; tracing off and recorder failure write no event and change no decision. |
| C4 counts | **Pass with Minor deviations (m-1, m-4, m-5)** | Definitions match the plan; mixed store gives 3/1/1/3; older events are outside the denominator. |
| W3 claim scope | **Pass with one wording issue (m-6)** | "No text reaches the model" holds for hook output; agent tools can still read the local trace. |
| G2-1 | **Not met as written (M-1)** | See M-1. |
| G2-2 | **Pass** | Distinct markers per field; warning marker absent from `summary`, `summary --json` and `export`; `show --json` documented as a local full-event reader. |
| G2-3 | **Pass, with oracle weakness (m-1)** | 4-event mixed store gives `warning_items=3`, allowed 1, denied 1, `events_with_warning_data=3` in text, JSON and Markdown. |

No architectural drift: the change follows the existing recorder pattern (`_prep`, optional keys, `.get` readers). `from __future__ import annotations` is present in `trace.py`, `trace_cli.py` and the new test; `sdlc_hook.py` has none but its `guard.Decision | None` annotation is pre-existing (runs on 3.10+, fails on 3.9 identically on baseline and head, and 3.9 is not in the CI matrix).

## Verification Evidence (Tests & Linters)

All commands run from the PLAN-018 checkout; `SDLC_TRACE_LEVEL=off` and `python3 -B` unless stated. No `SDLC_*` override was set (other than `SDLC_REPO_ROOT`, `SDLC_TRACE_DIR`, `SDLC_TRACE_LEVEL` on throw-away repos, as instructed). Python 3.14.10 locally.

| # | Check | Command | Observed | Result |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Raw diff first | `git diff 0861d9e HEAD -- scripts docs/contracts` | 27+/2-, 4 files; read before the digest | pass |
| 2 | Scope | `git diff --stat 0861d9e HEAD -- <decision files>`; `git diff --diff-filter=M --name-only 0861d9e HEAD -- tests`; `diff -rq base/scripts cand/scripts` | empty; empty; exactly 3 files differ | pass |
| 3a | G2-1 independent differential | inline Python (scratch only, not persisted, see Limits) loading `0861d9e` and `HEAD` guard packages by file path from `git archive` extractions; compare `allowed`, `reason`, `reasons`, `warnings` | `total=491400 diffs=0 allow_with_warning=6324 deny_with_warning=17756`; role `main` 140,400 decisions (64,030 denies, 6,880 with a warning); role `dev-coding-agent` 70,200 (42,392 denies, 3,440 with a warning); also `qa-function-agent`, `code-reviewer-agent`, `sa-architect-agent`, an unlisted role, and `SDLC_ACTIVE_ROLE` | pass |
| 3b | Corpus shape | same run | 6 repo states: unrouted (12,040 warning decisions), routed build, routed with `allowed_write_globs`, routed plan stage, routed without `approval_ref`, corrupt route file (behaves as unrouted); `unrouted_write_mode` warn, off, enforce; 3 env sets (none, `SDLC_ALLOW_PROTECTED_TOOLS=1`, `SDLC_ACTIVE_ROLE`); tracked on/off; `windows_host` on/off; 23 paths x 6 file tools plus `path` key; 19 commands x 4 shell tools plus list-typed and missing command; 80 random `apply_patch` with 1-5 targets plus duplicate, `input`-key, `Move to` and empty patch | informational |
| 3c | Fuzz tool | `python3 -I scripts/guard_diff_fuzz.py --base 0861d9ef8ddddff83ee672e93a8fa1dfc56bdf33 --n 3000` | `this tree: 10222 decisions, 0 crashes (seed 7, n 3000; generated by this script, not independent)`; `base-deny/this-allow = 0; everyday base-allow/this-deny = 0`; exit 0 | pass |
| 4 | C2 adapter matrix | inline Python running `scripts/sdlc_hook.py pretooluse --platform claude\|codex\|antigravity` on baseline and head, `SDLC_REPO_ROOT` on throw-away repos (unrouted and routed), comparing exit code, stdout, stderr bytes. Rows: allow, allow with warning (Write, two-target `apply_patch`), deny (command, protected path with a warning, secret read), empty stdin, invalid JSON, non-object JSON, `SDLC_TRACE_LEVEL=off` (warn and deny), recorder failure (`SDLC_TRACE_DIR` under a regular file: allow, warn, deny), `SDLC_TRACE_LEVEL=debug` | `cases 78 mismatches 0`; trace file written for allow, warn and deny rows on both trees; none for empty, invalid, off, recorder-failure rows | pass |
| 4b | Other entry points | same method: `--check-path`, `--check-cmd` (allow and deny), `hook` alias, no-argument form, `trace` (PostToolUse), `session-start`, `context-sync` | identical rc/stdout/stderr on both trees; the 4 `--check-*` and `context-sync` write no event; PostToolUse and SessionStart events have no `decision`; recorded events equal after dropping `decision.warnings` and `ts` | pass |
| 5a | Recorded shape | read of the head events produced in 4 | read: `"warnings": []`; two-target patch: 2 entries; deny with warning: `allowed:false`, 1 reason, 1 warning; Antigravity deny of `git push --force`: `"warnings": []`; routed repo write: `[]` | pass |
| 5b | Redaction and truncation | hook run with a synthetic token-shaped path (a) after the 500-character cut, (b) straddling the cut | warning length 531-532 (same cut-plus-marker behaviour as reasons); neither the full token nor its 8-character prefix appears anywhere in the event line | pass |
| 5c | Malformed stored data | `trace_cli.summarize` on 12 hand-built events: warnings as string/None/dict, decision as string/list/None, `allowed` missing/string/None, PostToolUse carrying a decision, non-string items | no crash from the new code; non-list `warnings` is "no data"; non-PreToolUse events are ignored; `decision` not a dict still crashes `summarize`, but this is pre-existing (`is_blocked` at `trace_cli.py:83`; baseline raises `AttributeError` for the same inputs) | pass (pre-existing issue noted) |
| 5d | Other readers | `sdlc_trace.py --dir <head traces> list`, `show s1`, `show s1 --json`, `summary`, `summary --json`; `render_markdown` on empty and no-data stores | no crash; `summary` prints `warnings: warning_items=1 allowed_calls_with_warning=0 denied_calls_with_warning=1 events_with_warning_data=1` for the deny-with-warning event; Markdown rows print 0/0/0/0 for a store without data | pass (see m-4) |
| 6 | Python 3.10 | `ast.parse(src, feature_version=(3,10))` on the four changed Python files | all parse under the 3.10 grammar; the walrus in a comprehension (`trace_cli.py:98`) is valid 3.8+; `X \| None` annotations are covered by `from __future__ import annotations` in three files and are valid at runtime on 3.10 in `sdlc_hook.py` | pass |
| 6b | Interpreters | `python3.10`, `python3.12` | not installed; `uv python list --only-installed` shows only 3.9, 3.11, 3.14. I did not download an interpreter. `python3.11 -B -m unittest tests.test_hook_warnings`: `Ran 16 tests ... OK` | **3.10 and 3.12 not verified locally** |
| 6c | CI on the PR head | `gh pr checks 38`; `gh run view 47614803103 --json headSha,jobs`; run log | head SHA `dd66802...`; 6/6 jobs success (macOS, Ubuntu, Windows x py3.10, py3.12); each log shows `Ran 372 tests` and `OK (skipped=4)` | pass (3.10, 3.12 and Windows are evidenced by CI, not by my own run) |
| 7a | New tests | `SDLC_TRACE_LEVEL=off python3 -B -m unittest tests.test_hook_warnings -v` | `Ran 16 tests in 2.659s` `OK` | pass |
| 7b | Full suite | `SDLC_TRACE_LEVEL=off python3 -B -m unittest discover -s tests` | `Ran 372 tests in 31.870s` `OK (skipped=4)` | pass |
| 7c | Baseline suite | same, in the `git archive 0861d9e` tree | `Ran 348 tests ... FAILED (errors=2, skipped=4)`: the two `setUpClass` errors (`TestInstalledCopy`, `TestPlantedModules`) need a real `.git` that `git archive` does not provide, which is an artefact of my extraction; the digest's 356 = 348 + 8 tests in those two classes, and 356 + 16 = 372 | consistent |
| 7d | Mutation of implementation | copy the head tree plus the new test file into scratch; revert files to baseline | all three impl files reverted: `Ran 16 ... FAILED (failures=1, errors=8)`: **9 of 16 fail, matching the author's claim**; the 7 C2 rows pass on baseline as designed. Hook only reverted: 5 fail. `trace.py` only: 5 fail. `trace_cli.py` only: 4 fail | pass |
| 7e | Further mutants (see Test Oracle Integrity) | scratch copies with single-line changes | 10 killed, **5 survived** | see M-2, m-1, m-3 |
| 8a | PR governance | `python3 -B scripts/validate-pr-governance.py --base origin/main --head HEAD` | `PR governance check PASSED` | pass |
| 8b | Digest | `python3 -B scripts/validate_work_item.py --digest-file docs/handoff/2026-12-06-plan-018-i1-warning-trace-digest.md` | `Work item validation PASSED` | pass |
| 8c | Adapters, contracts, budget, whitespace, evals | `sync-adapters.py --check`; `validate-contracts.py --check-defaults`; `validate-context-budget.py`; `git diff --check origin/main HEAD`; `evals/run_evals.py --mode contract` | `Adapter parity check PASSED (100% synced with .agents/)`; `Contract validation PASSED`; `Context budget check PASSED`; exit 0 and no output; `Eval suite (contract) PASSED (10/10 cases)` | pass |

**What `guard_diff_fuzz.py` observes and does not.** It generates shell commands only (POSIX plus Windows-style wrappers, tools `Bash` and `PowerShell`), runs the guard of this tree and of each `--base` revision in child processes with `env={}`, `is_tracked` always false, and `repo_root` equal to the tree itself, and reads only the boolean `.allowed` (`guard_diff_fuzz.py:158`). It reports (a) base-deny/this-allow and (b) everyday base-allow/this-deny. It never sees `reasons`, `reason` or `warnings`, never exercises `Write`, `Edit` or `apply_patch` (the tools that produce most warnings), never sets roles other than main and `dev-coding-agent`, and never creates a routed repo. It is therefore a weak oracle for C1's "same reasons" and does not touch the new recorder or the CLI at all; its own output labels the corpus as not independent. My corpus in 3a/3b covers the gaps.

**Digest and PR claims against observation.** Test counts (372 pass, 4 skipped; 16 new; 9 red before implementation), `sync-adapters`, `validate-context-budget`, `validate-contracts`, evals 10/10, `git diff --check`, and the fuzz result all reproduced. Differences: the schema change is `+2/-1` (the digest says `+1`); the digest and PR body list the CI matrix as pending, but it is green on the head SHA; the G2-1 "10,578 decisions" run used a temporary script that is not in the repository and cannot be re-run (M-1). `gh pr view 38` does not overclaim otherwise: it states that it is not the Gate 3 sign-off and that the independent implementation review had not been done.

## Test Oracle Integrity Check

- [x] No existing test file is modified or removed (`git diff --diff-filter=M --name-only 0861d9e HEAD -- tests` is empty), no assertion is skipped, no `skip` decorators were added. The 4 skipped tests equal the baseline's 4.
- [x] The author's claim that 9 of 16 new tests fail without the implementation is reproduced (7d). The remaining 7 are the C2 baseline-behaviour rows and pass on baseline by design.
- [ ] **The new oracle is weaker than the criteria it claims to implement.** Single-line mutants of the head tree against the 16 new tests:

| Mutant | Meaning | Result |
| :--- | :--- | :--- |
| `trace.py` without `_prep` on warnings | redaction removed | killed (secret-token test) |
| older events counted as zero-with-data | C4 missing-data rule | killed (3 tests) |
| `warning_items` counts events not entries | C4 unit | killed (2 tests) |
| warning text printed in `summary` | G2-2 | killed |
| hook drops warnings on deny | C3 deny | killed |
| warning text printed to stderr on allow | C2 allow row | killed (2 tests) |
| warning text printed to Antigravity stdout on allow | C2 | killed (3 tests) |
| `safe_record` replaced by `record` | recorder failure row | killed |
| `level=off` check removed | tracing-off row | killed |
| **`denied_calls_with_warning` counts allowed calls** (counters swapped) | C4 | **survived all 16** (m-1) |
| **warning text appended to deny stderr** (`BLOCKED: ... \| <warnings>`) | C2 deny row | **survived all 16** (M-2) |
| **warning text appended to Antigravity deny `reason`** | C2 deny row | **survived all 16** (M-2) |
| **internal-error message text changed** | C2 internal-error row | **survived all 16** (M-2) |
| `warnings` removed from `trace-event.schema.json` | schema field | **survived** (`tests.test_trace` plus the new file, 53 tests) (m-3) |

- Vacuity and quality notes: `test_events_with_warnings_still_validate` (line 189) calls `trace.validate_event`, which checks only required fields, platform, operation and version, so it neither looks at `warnings` nor at the JSON Schema file (m-3). `test_decision_and_allowed_reasons_are_the_same_with_tracing_on_and_off` (line 144) compares tracing on against tracing off on the same tree, not baseline against head, and its name promises more than it checks (M-1, M-2). The tests call the product through subprocesses (not through a test-only helper), the only helper is the fixture builder `_event`, and there is no order dependence (each class builds its own temp repo or store). POSIX/Windows: paths use `Path`, `sys.executable`, `git init -b main` (git 2.28+; already used by `tests/test_context_sync.py:31`); CI passes on Windows. The C2 assertions rely on the shipped `policy.json` default `unrouted_write_mode: "warn"` and on role `main` protecting `scripts/sdlc_guard/**` (m-9).

## Security & OWASP Findings

A separate security audit runs in parallel; this lists only what I noticed.

- [x] AuthN/AuthZ boundaries: no change to any allow/deny decision (3a: 0 differences in 491,400 decisions; 4: 0 differences in 78 hook runs). The guard still denies protected-path writes and force-push on all three adapters.
- [x] Input validation and injection: warning text is data written with `json.dumps` into JSONL; the reports print integers only. No new command execution, no new file path derived from input.
- [x] Secrets and PII: warnings pass the same `_prep` redaction as reasons. A synthetic token-shaped path was redacted both before and across the 500-character cut (5b). The warning text carries repository-relative or absolute paths; the trace store already holds the same paths in `input.file_path`/`input.command` and is gitignored (`.gitignore:7` lists `.sdlc/`). `export` receives counts only (marker test passes; my `render_markdown` run confirms).
- Noted, not a vulnerability: the guard permits the agent to read `.sdlc/traces/**` (`Read` of a trace file, `cat`, and `sdlc_trace.py show --json` all returned `allowed=True` in my `guard.decide` check). The new warning text can therefore reach the model through its own tool calls. Content is the agent's own write targets plus a fixed phrase, so there is no new disclosure, but see m-6 for the claim wording.
- Unbounded count of warning entries per event (m-2) is a local resource and log-size concern, not a confidentiality issue.
- No Critical or High security finding. None blocks on security.

## Findings Summary (Blocker / Major / Minor)

Counts: **Blocker 0, Major 2, Minor 9** (listed individually below; nothing batched into "other").

| Severity | Location | Finding and evidence | Criterion | Required Action |
| :--- | :--- | :--- | :--- | :--- |
| **Major** M-1 | `plan-018-review-response.md` section 7 (G2-1); `tests/test_hook_warnings.py:144-151`; digest section 5 and PR body "G2-1" | G2-1 requires, for Gate 3, (a) a diff showing the decision logic and policy unchanged and (b) a base-vs-candidate comparison of `allowed` and `reasons` on the same fixture **in `tests/test_hook_warnings.py`**. (a) is met. (b) is not: the test file contains no baseline-vs-head comparison (only fixed expectations plus a tracing-on-vs-off comparison on one tree), and the author's 10,578-decision run used "a temporary script outside the repository", limited to Bash/PowerShell commands, and cannot be re-run or inspected. Unrouted-write warnings are produced by write targets, so a shell-only corpus exercises the new field least. The digest discloses the script's location but does not flag it as a deviation from G2-1. Substance is now covered by this review (3a: 491,400 decisions, 0 differences, 24,080 with warnings), so there is no behavioural risk left. | C1, G2-1 | Persist a reproducible comparison (for example a `--compare-decisions` mode of `guard_diff_fuzz.py` that records `allowed`, `reasons`, `warnings`, or a committed script under `scripts/` or `evals/`), or have the Human record at Gate 3 that the diff plus this independent run satisfy G2-1. Update the digest to say which. |
| **Major** M-2 | `tests/test_hook_warnings.py:96-105, 107-118, 120-126`; plan W2 C2 "byte comparison per fixture" | The C2 criterion and matrix say each of six rows must be byte-identical to baseline. The tests pin allow and allow-with-warning exactly (return code, stdout, stderr) but check the deny row only by `returncode == 2`, empty stdout and `stderr.startswith("BLOCKED:")` (Claude/Codex) or JSON `decision == "deny"` and `reason.startswith("BLOCKED:")` (Antigravity), and the internal-error row by prefix plus the substring `internal error`. Three mutants that put the new warning text into deny stderr, into the Antigravity deny reason, or alter the internal-error message passed all 16 tests (table above). Appending warnings to the deny output is exactly the I1b behaviour that I1 promises not to ship, and the recipient table says "Host UI / stderr: deny reasons, unchanged". The digest also records no baseline-vs-head adapter comparison, so the only evidence for C2 is these partial tests. My independent run (4, 4b: 78 runs and 9 other entry points, 0 differences) shows the code is correct today. | C2, W3, recipient table | Pin the deny and internal-error outputs exactly (full stderr string and full Antigravity JSON for the fixtures, after normalising the path), and add the deny-with-warning fixture (`scripts/sdlc_guard/guard.py` write) to the C2 rows with a marker-absent check on every adapter (the plan's marker check covers only allow-with-warning). Optionally record golden outputs captured from `0861d9e`. |
| Minor m-1 | `tests/test_hook_warnings.py:216-221, 236-239` | The Gate-2-mandated mixed store is symmetric (one allowed call and one denied call with a warning), so swapping the two counters in `trace_cli.py:111-112` passes all tests (mutant survived). | C4, G2-3 | Add an asymmetric fixture (for example two allowed-with-warning and zero denied) and a deny-only case. |
| Minor m-2 | `trace.py:288-289`; `sdlc_hook.py:147` | No cap on the number of warning entries. A 500-target patch grew the trace line from 2,595 B to 73,998 B and a 3,000-target patch to 433,498 B (170x), adding about 28 ms and 164 ms of hook latency. The tool-input `command` was already truncated to keep events small, and the append path's fallback comment (`trace.py:318`) assumes "small lines". The same holds for deny `reasons` (pre-existing), but I1 adds a second unbounded list on the allow path. Plan and digest do not mention event size. | C3 (shape), operability | Decide a cap (for example the first N entries plus an `overflow` count and keep `warning_items` as the true total), or document the unbounded size as accepted. A cap must not silently change `warning_items`. |
| Minor m-3 | `tests/test_hook_warnings.py:189-192`; `tests/test_trace.py:266-270`; `trace-event.schema.json:88-89` | No test covers the schema addition: `trace.validate_event` ignores `decision`, and `test_schema_file_matches_validator` checks only the top-level required list and two enums. Removing the `warnings` property left 53 tests green. The test name `test_events_with_warnings_still_validate` overclaims. `validate-contracts.py` checks only that the file parses. | C3 ("trace schema" oracle in plan) | Assert the `decision.warnings` property in the schema file (type array of string, not in `required`) and validate one recorded event against the `decision` sub-schema, or rename the test. |
| Minor m-4 | `trace_cli.py:202-203, 225-228` | Plan C4 says events without the key are "reported as no warning data". For a store with none, `summary` and the committed `export` print `warning_items=0` / `Warning items \| 0` with `events_with_warning_data=0`; no row says "no warning data". A reader of `trace-summary.md` can read "0 warnings". The numbers are correct and the denominator is on the next row. | C4 | Print `n/a (no warning data)` for the four counters when `events_with_warning_data == 0`, or add the phrase to the Markdown; test it. |
| Minor m-5 | `trace_cli.py:110-112` | For a PreToolUse event with warnings and a missing or non-boolean `allowed` (violates the schema), `warning_items` and `events_with_warning_data` count it, but neither `allowed_calls_with_warning` nor `denied_calls_with_warning` does, so allowed + denied can be below the number of events with at least one entry. Malformed data only. | C4 | Document, or count such events in a separate bucket. |
| Minor m-6 | PR body "No text reaches the bot or model"; digest section 1; plan recipient table "Model context: nothing" | True for hook output (verified). Not stated: the guard allows the agent to `Read` and `cat` `.sdlc/traces/**` and to run `sdlc_trace.py show --json` (checked with `guard.decide`), so the new warning text is reachable by the model through its own tools. The plan lists `show --json` only as a "local reader". Also stale or inexact facts: CI shown as pending (now green on the head SHA); schema "+1" (actual +2/-1). | W3 claim scope, recipient table | Reword to "no hook output carries it; the local trace, readable by agent tools, now contains it"; refresh the CI line before Gate 3. |
| Minor m-7 | commit `c59736a` | The first commit adds the new tests without code (9 red when checked out alone), which breaks `git bisect` and per-commit CI. The PR body discloses this. Commit authorship is by the same account for plan, tests and code, so separation between test author and implementer rests on the Gate 2 plan, not on the commits. I cannot verify from the repository that the protected files were committed with the maintainer override as stated. | Process | Squash on merge, or keep as is with the disclosure. |
| Minor m-8 | `docs/guides/agent-trace-manual.md:23-24` | The manual describes `summary` and `export` but not the new `warnings:` line, the four counters, or the `decision.warnings` field; `AGENTS.md` and `CLAUDE.md` do not need changes. | docs hygiene | Add one line to the manual. |
| Minor m-9 | `tests/test_hook_warnings.py:111-112, 162-167, 169-175` | The tests depend on the shipped `policy.json` (`unrouted_write_mode: "warn"`; role `main` protected paths). When a later PLAN-018 packet flips the default (I5), they fail with a message that does not point at the cause. Acceptable as a tripwire if the failure message says so. | maintainability | Add a comment naming the dependency, or pin the policy via a temp copy. |

Process observation (not a defect of the PR): the code-reviewer role is write-scoped to review files, so the `Write` tool and shell redirections into the scratch directory were blocked by the guard; scratch extractions and scripts therefore ran from inline Python and `git archive`, and the corpus scripts are not saved. The method and counts are described in the table above so they can be re-created.

Items I did not find: no change to any decision, adapter output, exit code, stdout or stderr; no crash of `list`, `show`, `summary` or `export` on the new key; no secret leakage in the new field; no Python 3.10 syntax or annotation issue.

## Council Pressure-Test

Applied because `risk_tier: high`. Lenses: Contrarian, Outsider, Executor, First Principles (Expansionist skipped: no design alternatives are in play for a record-only packet).

- **Contrarian (kept verbatim):** "The tests that claim the adapters are byte-identical would still pass if I1 quietly appended the warning paths to the deny message, which is the model-delivery behaviour this packet explicitly defers to I1b. The only thing standing between I1 and I1b today is the reviewer's own run, not the repository."
- **Outsider:** a maintainer reading `trace-summary.md` sees `Warning items | 0` and may conclude the guard never warns, when the true state is often "no data recorded yet" (m-4). The numbers are right, the label is not.
- **First Principles:** the packet exists to measure how often unrouted writes happen. The count is per PreToolUse event and per path entry, so a retried tool call or a wide patch inflates it, and a trace-off or recorder-failure session contributes nothing; the report presents these as plain counts. This is acknowledged in W3 and is fine for a first measurement, but the numbers should not be read as "writes", only as "recorded warnings".
- **Executor:** the smallest fix that closes both Majors is to pin the deny and internal-error outputs and add a persisted decision-equality check to the existing fuzz tool, about 40 lines in tests and one script mode; no production code changes.
- **Preserved dissent / unresolved:** whether M-1 should stand when this review reproduced the comparison independently. I kept it Major because G2-1 is a binding Gate 2 condition and the repository, not a reviewer's scratch run, is the audit record. The Human can waive it explicitly.
- **Blind-spot check (what all passes missed):** hosts. Nothing here shows how Claude Code, Codex and Antigravity actually behave when the hook records an event under load; the CI matrix and my runs exercise the Python hook contract, not the hosts. Also not examined: concurrent hook invocations appending large lines when `flock` fails (the fallback assumes small lines, see m-2).
- **Verdict and one next step:** the implementation is sound; do not merge on the current evidence. Next step: fix M-2 (pin the deny and internal-error rows and add the deny-with-warning marker check), persist or waive G2-1 (M-1), then re-run the two affected tests and this review's matrix; the re-review can be limited to the test file and digest.

## Limits (not verified)

- Python 3.10 and 3.12 were not run locally (interpreters not installed; I did not download any). Evidence is the `ast` 3.10-grammar parse, a local 3.11 run of the new tests (OK), and the CI logs for head `dd66802` (6/6 jobs, 372 tests OK each).
- Windows was not run locally; CI evidence only.
- Behaviour inside the real hosts (Claude Code, Codex, Antigravity) was not exercised; only the hook process contract.
- The comparison against PLAN-016's guard was not done: `origin/main` equals the baseline, so no later guard exists.
- That the maintainer committed the protected files with the override, as the PR body says, cannot be verified from the diff.
- The corpus and adapter scripts were run inline and are not persisted (see process observation).

## Round 2

Reviewed 2026-12-13 21:42 +07 (Asia/Bangkok), head `469ebf4f0a9008821ca4525811c4f829f4bf4ec0`, baseline `0861d9e` (still equal to `origin/main`). Commits reviewed: `ebb68d8`, `e55290c`, `e701d98`, `469ebf4`. This is the last review inside the plan's budget (W6). The sections above describe `dd66802`; this section supersedes their verdict.

**Verdict: `changes_requested`. Blocker 0, Major 1 (R2-1), new Minor 4, carried-over open Minor 2.** Every round-1 Major is closed. R2-1 is a redaction regression introduced by the round-1 fix.

**W6 class statement for R2-1.** The symptom (partial secret recorded) is new. The reason it shipped is a class round 1 already found: a test weaker than its criterion (RC-K). Plan W1 requires "each entry through the same `_prep`" and C3 requires a secret-shaped token in a path to be redacted, but the only redaction test uses one short path, has no straddle case, and passes when entries after the first are not redacted at all. The new bound also came from the unbounded-resource fix (RC-L). I therefore read W6 as **triggered: I1 stops and returns to the Human with an RCA.** Someone who classifies by symptom alone would call it a new class; that reading is the Human's to make, not mine to assume.

### Round-1 findings

| Finding | Status | Evidence |
| :--- | :--- | :--- |
| M-1 G2-1 comparison not in the test file | **Closed** | `TestGuardDecisionsMatchTheBaseline` compares `allowed`, `reasons`, `warnings` on 796 recorded cases. I ran the fixture against baseline and head guards myself: 0 differences on both. Breadth limits are R2-3. |
| M-2 deny and internal-error rows not byte-pinned | **Closed** | `hook_outputs_0861d9e.json` has 29 rows compared by exact equality. I re-captured all rows independently from a `git archive 0861d9e` tree and from head: 0 differences each. Mutants adding warning data to deny stderr, to Antigravity allow stdout, and to stderr on a two-target patch are killed. |
| m-1 symmetric fixture | **Closed** | `TestCountersAreNotSymmetric`; counter-swap mutant killed. |
| m-2 unbounded warning entries | **Closed for warnings** | 20-entry cap with exact `warnings_total`. 3,000-target patch: 5,473 B and 0.35 s (baseline 2,608 B, 0.34 s). 300 long names: 0.22 s (baseline 0.18 s). Unbounded `reasons` on the deny path is pre-existing (observation below). |
| m-3 schema untested | **Closed** | Removing `warnings_total` or changing `maxItems` is killed. |
| m-4 "0" shown for no data | **Closed in behaviour** | Text and Markdown print `n/a (no warning data)`. Only one direction is tested (R2-4). |
| m-5 missing or non-boolean `allowed` | **Open (accepted risk)** | Code unchanged; still in neither counter. Malformed data only. |
| m-6 claim precision | **Closed** | Digest and PR body now say the hook prints nothing new and that the agent can read the local trace. |
| m-7 commit structure | **Open** | History unchanged; `e701d98` also failed Windows CI. Squash on merge. |
| m-8 manual | **Closed** | `agent-trace-manual.md` describes the counters, the cap and the export limitation. |
| m-9 policy coupling | **Closed** | Named in the test module docstring. |

### Judgement on `469ebf4` (realpath stub) and the golden fixtures

- The stub does **not** weaken C1/G2-1 for I1. The diff of `guard.py`, `commands.py`, `paths.py`, `policy.json`, `route_state.py`, `agy_adapter.py`, `redact.py` against baseline is empty, and on macOS with the real `realpath` baseline and head give 0 differences on the same 796 cases (each differs from the stubbed fixture in the same 82 cases, the count the commit message cites).
- What the fixture no longer covers: the symlink/realpath re-check (`check_path` at depth 1) and host-specific path resolution. A regression there would not be caught by this file.
- The fixture is what the baseline produces: 0 differences when replayed on baseline with the stub. The hook goldens are byte-equal to my own capture.
- The stubbed comparison is stated in the test docstring and digest. The capture script for the guard fixture is not committed (R2-3).

### Guard mutants against the new fixture

`guard.py` and `commands.py` are unchanged by this PR, so this measures what the tests would catch, not a defect in the change. Each mutant was run against the new test file, and the survivors were then run against the full suite in a complete `git archive 469ebf4` export with a fresh git repository (unmutated control: `Ran 381`, OK, 4 skipped). An earlier attempt in a partial copy failed its own control and is not used.

| Guard mutant | New test file | Full suite (new failures vs control) |
| :--- | :--- | :--- |
| force-push reason text changed | killed (by the hook output goldens) | not run |
| warning de-duplication removed | killed | not run |
| realpath re-check removed | survived | caught: 12 failures, including `test_new_file_below_a_symlinked_directory_is_judged_by_its_real_location` |
| warnings from the realpath re-check dropped | survived | **survived** |
| plan-stage block reason text changed | survived | **survived** |
| `allowed_write_globs` reason text changed | survived | **survived** |
| `enforce` mode reason text changed | survived | **survived** |
| committed-test reason text changed | survived | **survived** |
| missing-`file_path` fail-closed reason text changed | survived | **survived** |

The six suite-wide survivors are coverage gaps in the repository's tests for unchanged code. They do not change the verdict or the counts. Their absence from the baseline fixture is what R2-3 records.

### New findings

| ID | Severity | Location | Finding and evidence | Required action |
| :--- | :--- | :--- | :--- | :--- |
| R2-1 | **Major** (class: see statement above) | `trace.py:293` (`w[:_WARNING_PRE_CUT]`), introduced by `ebb68d8`; `tests/test_hook_warnings.py:227-231` | Warnings are cut at 1,000 characters **before** redaction, while reasons keep the slack of 4,096 that exists so a secret straddling a cut cannot leak partially. When redactable text earlier in the same warning shrinks, a secret straddling character 1,000 moves inside the 500-byte output and no longer matches its pattern. Reproduced with synthetic values through `build_event` and the hook: 24 characters of a token, a whole URL password, and 40 characters of an environment-variable secret were recorded in `decision.warnings`; `dd66802` redacted all three. Violates plan W1 (same `_prep` as reasons) and C3 (token redacted). The mutant "redact only the first entry" also passes all 25 tests. Limits on impact: it needs more than about 500 characters of secret-shaped text ahead of the secret in one path, the store is local and gitignored, and `input.file_path` is still redacted. Whether this counts as a data leak for Blocker purposes is for the security audit; I did not classify it as one. | Redact with the same slack as reasons and re-measure the time bound, or after a pre-cut drop the trailing partial run (back to the last `/` or whitespace) before redacting. Add the straddle cases and a two-entry redaction test. |
| R2-2 | Minor | `trace.py:34, 36` | The comment explaining `_PRE_CUT_SLACK` was moved onto the end of the `_WARNING_PRE_CUT` line, where it states the opposite of what that constant does (see R2-1). The truncation marker on a pre-cut warning also reports the cut size, not the original size. | Restore the comment to line 34. |
| R2-3 | Minor (class: test weaker than claim) | `tests/test_hook_warnings.py:165-192`; `guard_decisions_0861d9e.json` | The 796 cases hold **no** destructive-command reason (force push, hard reset), no route-state reason (plan stage, `allowed_write_globs`, missing approval), no `enforce` mode, no committed-test reason and no fail-closed reason: the corpus is one unrouted repo, `warn` mode, empty env, nothing tracked. The capture script is not in the repository, so the fixture cannot be regenerated as the docstring asks. PR body does not mention the realpath stub. G2-1 is met as written and my round-1 corpus covered these families. | Commit the capture script and add route-state and destructive-command rows. |
| R2-4 | Minor (class: test weaker than claim) | `tests/test_hook_warnings.py` | Surviving mutants that change real behaviour: pre-cut lowered to 500 or 90 (paths silently truncated); `n/a` chosen from `warning_items` instead of `events_with_warning_data`, so a store that was checked and had zero warnings prints "no data"; zero rows left in Markdown next to `n/a`; non-PreToolUse events counted. Others (keeping the last 20, `total >` instead of `>=`, bool and string coercion, non-boolean `allowed`) are equivalent or unspecified. | Add: two-entry token redaction; a data-with-zero-warnings text and Markdown assertion; one PostToolUse event in the count fixture. |
| R2-5 | Minor (process) | `plan-018-review-response.md` section 9; digest section 5 | The cap, `warnings_total` and the `n/a` text change the design approved at Gate 2. The digest attributes D-A..D-D to the Human, but the response still lists them as decisions to be made and records no approval time or wording; the plan is not amended. I cannot verify the approval. It is disclosed, so it is not a silent deviation, and no G2 condition changes. | Record the decision and timestamp in the response before Gate 3. |

**Observation, pre-existing, not counted:** `reasons` is still unbounded and cut at 4,596 characters before quadratic patterns. A 300-target patch with 4,000-character names into a protected path took 12.77 s on baseline and 12.06 s on head (3,000 short protected targets: 256 KB of trace on both). The PR body's "11.54 s to 0.21 s" holds for the allowed case only. It belongs with the redaction packet (D-C).

### Verification (round 2)

| Check | Observed |
| :--- | :--- |
| `unittest tests.test_hook_warnings`; `discover -s tests` | `Ran 25` OK; `Ran 381` OK (skipped=4) |
| `gh pr checks 38`; run `49121540996` log, head `469ebf4` | 6/6 pass; each `Ran 381 tests`, `OK (skipped=4)`, including py3.10 |
| `ast.parse(feature_version=(3,10))` on changed Python files | parses; local 3.10 interpreter still not run |
| governance, digest, adapter parity, contracts, context budget, `git diff --check`, contract evals | all pass (evals 10/10) |
| `guard_diff_fuzz.py --base 0861d9e --n 3000` | 0 and 0 (shell commands, `.allowed` only) |
| Scope | no decision file or `redact.py` changed; no pre-existing test modified or deleted |
| Time-bound tests, 6 repeats | all pass, about 0.63 s per pair |
| Digest and PR body | counts (381, 25 new, 29 rows, 796) match; the author's "19/19 mutants" comes from an uncommitted scratch run I could not repeat, and my own set found survivors (R2-4) |

Not verified: host behaviour when a hook times out; Windows and Python 3.10 by my own run (CI only); the security report held outside the repository; the Human decisions D-A..D-D.

**Next step for the Human:** under W6, decide how I1 proceeds. My recommendation: authorise one narrow fix for R2-1 (a few lines in `trace.py` plus the straddle and two-entry tests), verified by re-running those probes, instead of a further open review round; and record the D-A..D-D decision.

## R2-1 verification

Verified 2026-12-13 22:00:35 +07 (Asia/Bangkok), head `db8beedc25f9ffbb96e81d953bc45c57159a5ee6`, baseline `0861d9e` (= `origin/main`). Narrow check requested by the maintainer outside the two-round budget, under the one-time W6 exception recorded in the response, section 10. Scope: R2-1, its test, and defects introduced by `471965c` and `db8beed`. This section supersedes the Round 2 verdict.

**R2-1: closed. Verdict for `db8beed`: `approved_for_human_gate`. Blocker 0, Major 0.**

| Check | Observed |
| :--- | :--- |
| Code change | `trace.py`: the 1,000-character pre-cut is removed; each kept warning goes through `_prep(w, 500, env)`, the same call as reasons. No change to `guard.py`, `redact.py`, `sdlc_hook.py` or the fixtures. |
| Probes through `build_event` (token, URL password, environment secret) | Recorded on `469ebf4`, not recorded on `db8beed`; `warnings` equals `reasons` in all three, as on `dd66802`. |
| Position sweep | 495 token positions (around 400-1,100 and 4,540-4,640 characters, with 1 to 22 redactable segments ahead): `warnings == reasons` in all, no leak in either. |
| Probes through the hook | Token and environment secret: gone from the whole event. URL password: still recorded, see the correction below. |
| Mutants against the tests | Killed: redact only the first entry, no redaction, pre-cut at 500, 1,000 or 2,000, limit 400, cap removed. Survived: pre-cut at 3,200 (the test's furthest secret starts at 3,000); **environment redaction dropped for warnings only** (R3-1); slack of the shared `_prep` removed or lowered to 200 (affects reasons equally, so outside this fix). |
| Worst-case recording time (20 kept entries, 3,000 given, best of 3) | `build_event` 0.05 s on `469ebf4`, 1.03 s on `db8beed` (long unbroken runs); patterns with dots 0.26-0.53 s. Through the hook: 20 targets of 5,000 characters 1.07 s (0.16 s before), 300 of 4,000 characters 0.97 s (0.21 s), 3,000 short targets 0.30 s and 5,458 B (unchanged). This agrees with "about 1 second" and is well under the 30 s hook timeout. |
| Tests and validators | new file `Ran 25` OK; full suite `Ran 381` OK (skipped=4); governance, digest, adapter parity, contracts, context budget, `git diff --check`, evals 10/10 pass; fuzz 0 and 0 |
| CI | run `49123942365` on `db8beed`: success, 6/6 jobs, each `Ran 381 tests` |

**Correction to Round 2.** I wrote that all three probes were reproduced through `build_event` and the hook and that `dd66802` redacted all three. That holds through `build_event`. Through the hook, a URL password inside a path is recorded on `dd66802`, `469ebf4` and `db8beed` alike, even for a short path: path normalisation turns `https://` into `https:/`, which the URL pattern does not match. So the URL case was not caused by the pre-cut. It is the normalise-before-redact gap already listed as open (SEC-I1-02, response section 10, digest and PR body), it applies to `reasons` too, and `input.file_path` is redacted. The token and environment-secret regression was real and is fixed.

**Documentation against observation.** The statements about the fix, the worst case of about 1 second, the remaining gaps and the W6 exception match what I see. The Human decisions quoted in response section 10 close R2-5 as a record; I cannot verify the chat text from the repository.

**New Minors from these two commits**

| ID | Location | Finding | Action |
| :--- | :--- | :--- | :--- |
| R3-1 | `tests/test_hook_warnings.py:257-270` | The new test runs with `env={}`, so dropping environment-secret redaction for warnings passes all 25 tests. | Pass a synthetic secret variable in `env` and place it in one entry. |
| R3-2 | digest line 43; digest section 5 and PR body timing line | The heading of section 5 contains a literal `\n` followed by the whole round-2 bullet, so the heading and bullet render as one line. The "300 long names 11.54 s to 0.21 s" figure is labelled as measured before the fix, but the current value here is about 1 s. | Replace `\n` with a line break; update or drop the old timing. |

**Open Minors carried:** R2-3, R2-4 (the pre-cut item is now covered), m-5, m-7, R3-1, R3-2. R2-2 is closed (comment restored; no pre-cut size in the marker) and R2-5 is closed. None blocks Gate 3.

Not verified: host behaviour on hook timeout; Windows and Python 3.10 by my own run (CI only); the security report held outside the repository.

## Gate 3 Human Sign-Off
- **Reviewer:** Human Maintainer (`Boss`)
- **Decision:** `Approved` (scope: PLAN-018 packet I1 only)
- **Timestamp:** `2026-12-13 22:07:13 +07`
- **Recorded by:** the agent session, from the Maintainer's chat message "Approved บันทึกเลย". The time above is the time of recording.
- **Revision:** code as reviewed at `db8beed`; later commits on the branch change documents only.
- **Accepted with this approval** (listed to the Maintainer before the decision):
  - a URL password inside a normalised path is still recorded in the local trace, in `reasons` and `warnings`;
  - worst-case warning recording takes about 1 second;
  - the open Minor and Low findings (R2-3, R2-4, R3-1, m-5, m-7, SEC-I1-02 to SEC-I1-06);
  - no trace summary for PLAN-018, because the local trace store has no event bound to it.
