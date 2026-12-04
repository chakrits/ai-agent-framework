---
plan_id: PLAN-014
work_type: framework_change
risk_tier: high
status: merged
baseline_sha: fc5a80b5fab50fbadfe836fb6991e8f6e4f5f5f4
merged: "2026-12-04 23:16:15 +07 (PR #23, merge commit 74cd613)"
---

# PLAN-014 · Governance Continuity

> **Goal** Keep the active route recoverable across worktree changes and resume, associate tool evidence with the correct work item, and enforce the two documented routing requirements in new Orchestrator runs.
>
> **Route** Framework Change → Human Gate 2 → implement and independently verify → Human Gate 3. This document is the Framework Spec and implementation plan.

**Gate 2** Approved by the Human maintainer in this Codex chat on 2026-12-04 at approximately 22:17 +07. Reference is the message “อนุมัติ **PLAN-014**”. Approval covers the implementation scope in §§2–5.

**Merge** The Human maintainer merged [PR #23](https://github.com/chakrits/ai-agent-framework/pull/23) into `main` at 23:16:15 +07 on 2026-12-04. GitHub reports all six checks passed on final head `7791bc8`. See the [CI run](https://github.com/chakrits/ai-agent-framework/actions/runs/47373337030) and the remaining evidence in [tracking issue #22](https://github.com/chakrits/ai-agent-framework/issues/22).

## 1. Evidence and decision

| Observation | Baseline and consequence |
| :--- | :--- |
| The hook's framework branch and the actual tool checkout can differ | The pilot ran commands from `PLAN-012` while the session trace used branch `docs/PLAN-009-closeout`. `summary --work-item INT-002` returned zero sessions and zero events. [Trace builder](../../scripts/sdlc_guard/trace.py) · [Trace CLI](../../scripts/sdlc_guard/trace_cli.py) |
| Codex records compaction but its SessionStart matcher omits the compact source | A resumed agent needs the route record when it moves between worktrees or continues after compaction. [Core Bootloader](../workflow/core-bootloader.md) · [Adapter generator](../../scripts/sync-adapters.py) |
| Two executable routes fall short of written governance | A low-risk bug fix starts with no Standard Plan Checkpoint, and high-risk docs/tests still select `lightweight_review`. [Constitution §1](../operating-model/constitution.md#1-human-in-the-loop-hitl-tiered-gate-governance) · [Router](../../orchestrator/core/router.py) |

| Approach considered | Trade-off |
| :--- | :--- |
| Document the handoff only | Useful immediately, but item-scoped evidence and the two runtime routing checks still depend on manual handling. |
| **Use the existing plan record, explicit trace binding and targeted router changes** | Delivers recoverable context, work-item attribution and executable checkpoints while preserving the existing gate numbers and artifacts. Selected for this draft. |
| Centralize all route and approval state in a new registry | Requires shared persistence across harnesses, a migration and broader authority decisions. The pilot and the observed gaps can be addressed with existing local and Orchestrator state. |

The first use of the manual record is in the existing PLAN-012 pilot execution plan. PLAN-014 does not alter the pilot scope, stage files in its app repository, or assign a new work-item ID. Use the current local `origin/main` ref above as the draft baseline. Compare it with the fetched target after Gate 2, and check PLAN-013 before implementation because both plans touch hook and guard code.

## 2. Scope and acceptance criteria

| ID | Requirement and expected outcome |
| :--- | :--- |
| GC-01 | The existing Plan Packet or work-item plan records work ID, target Git root/branch/HEAD, rule references, Work Type/Tier, latest approval reference and next stopping point. The bootloader checks the same record on entry, checkout change, resume/compaction and scope change. Read-only queries use relevant context without requiring a Plan Packet. |
| GC-02 | In one Codex session, a qualified tool call from a registered framework worktree or app checkout is attributed to the selected INT. Calls from the unregistered base checkout, an unregistered nested repo, another INT checkout or without a reliable tool cwd are excluded. Switching away and back preserves the correct attribution, including after resume/compaction. Existing history is immutable. |
| GC-03 | For newly created Standard Orchestrator runs, stop at the unnumbered `Plan Checkpoint` before the first mutating stage. Maintainer/Tech Lead approval uses the existing approval surface and run scope. A wrong gate, wrong scope or ineligible actor cannot advance the run. |
| GC-04 | Newly created `test_or_docs_only/high` runs follow Standard gates, then schedule a full Bugs/Security/Compliance review. Low/medium docs/tests continue through lightweight review. Framework/protected docs follow the Framework route after classification under the Constitution. A dry run proves the route and pause behavior only. |
| GC-05 | Existing trace schema, historical events and persisted runs remain readable. Tracing stays local and non-blocking. A binding is an attribution hint, not an instruction-load attestation, an approval, an authorization decision or proof that a command succeeded. |

## 3. Slice A · Route record and trace attribution

**Implementation files.** Update [Core Bootloader](../workflow/core-bootloader.md), [Trace Manual](../guides/agent-trace-manual.md), `scripts/sdlc_guard/trace_cli.py`, `scripts/sdlc_guard/trace.py`, `scripts/sdlc_guard/doctor.py`, `scripts/sync-adapters.py` and generated `.codex/hooks.json`. Keep binding storage separate from the model/effort state in `scripts/sdlc_guard/trace_binding.py`. Extend `tests/test_trace.py`, `tests/test_trace_v11.py` and `tests/test_precommit_doctor.py`. The route record fits inside existing artifacts.

**Proposed interfaces and boundaries.**

- `sdlc_trace.py bind --session <full-id> --work-item <INT-id> --worktree <path> [--target <path>]` registers checkout scope for trace attribution. Follow the existing local human-only CLI pattern. Run it against the same store in which `sdlc_trace.py list` sees the live hook session, using the existing global `--dir` option or the hook host's trace defaults. Validate the full session ID without silently normalizing it. Require a matching `work/<INT-id>/plan.md` contained in a registered linked worktree of the same framework Git common directory. The operator confirms the optional target is the exact app path approved in that plan. The CLI validates it as a canonical, separate Git root inside that worktree's `runtimes/`. Reject invalid IDs, path escapes, differing IDs for the same canonical checkout in one session, and the base checkout used as a substitute for a linked worktree. An exact repeat is idempotent. Use a fresh session to reuse the same checkout for a different work item. The plan remains the source for approval evidence.
- Store bindings in a gitignored directory beside the selected trace store. Keep them independent of the existing last-model state, use atomic updates under a per-session lock, and apply local retention. Keep a scoped-session marker while that session has retained trace events so an unreadable or expired binding cannot silently revert to env/branch attribution. Run Git probes with argument lists, local-only operations, bounded timeouts and no inherited Git locator variables. Keep policy roots, tool permissions and project-pack handling independent of the binding.
- Resolve a bound tool's effective checkout from an absolute hook-provided `cwd` and its closest Git root. The existing session/hook `git_branch` field keeps its meaning. Do not guess a checkout from command text, a shell's internal directory switch, prompt prose or the last active worktree. A recognized binding takes precedence for tool attribution. While a session has bindings, an unmatched or malformed scope yields no item tag. Preserve current env/branch behavior for sessions without bindings.
- Bind synchronous Codex `PreToolUse` by checkout and copy the item to `PostToolUse` only for a matching pre-event receipt in the same session and checkout using `tool_use_id`. A delayed post event without a receipt, or a tool result without a usable ID or cwd, stays untagged. Keep receipts bounded and separate from binding state. Existing trace events are immutable. Prompt/lifecycle events remain available by session. Use the existing `work_item` field and summary/export filter. An unreadable scoped record leaves the event untagged and trace collection continues.
- Add `compact` to the generated Codex SessionStart matcher. On startup, resume and compact, doctor points the agent to revalidate the route record. No approval is conveyed by hook output. Document where to run `bind`, how to inspect the selected trace store, and how to run checkout-scoped commands using a tool workdir.

**Test-first increments.**

- [ ] Add a failing temporary-store test for GC-02. Register worktree A and its app for `INT-002`, and worktree B for a different synthetic ID. Drive hook events for base, A, unregistered nested repo, app, B, resume, then A again. Assert the INT-002 summary includes only A/app tool results and that a sanitized export excludes unrelated command sentinels. Include an unborn app branch and paths with spaces.
- [ ] Add focused cases for invalid/duplicate bindings, a different framework Git common directory, path/symlink escapes, another session, missing cwd or tool ID, stale or mismatched post receipts, broken state and retention. Assert no false attribution, no plaintext source disclosure in export and unchanged legacy results from isolated fixtures. Exercise two concurrent identical registrations and a conflict.
- [ ] Implement bindings and checkout resolution, then exercise the existing `sdlc_trace.py summary` and `export` filters against the same fixtures. Keep all test traces in temporary storage.
- [ ] Assert the generated matcher accepts `compact`; regenerate adapters via `python3 scripts/sync-adapters.py --sync` and check parity. In a real trusted Codex environment, independently run a no-op command with explicit workdirs before and after resume/compaction and record the returned item summary. If real-host compact cannot be reproduced, record that evidence gap separately from passing tests.

## 4. Slice B · Executable Standard checkpoint and full review

**Implementation files.** Update `orchestrator/core/router.py`, `orchestrator/core/state_store.py`, `orchestrator/graphs/sdlc_pipeline.py`, `orchestrator/api/auth.py`, `orchestrator/api/handlers.py`, `.agents/agents/code-reviewer-agent.md`, and the affected Constitution/routing notes, including `docs/diagrams/routing.workflow.json` and its generated view. Exercise `tests/test_phase4_orchestrator.py` and `tests/test_orchestrator_api.py`. Use the existing approval endpoint and state store.

**Proposed interfaces and boundaries.**

- Add optional `RouteStage.human_gate_before: str | None = None` at the end of the dataclass and deserialize it with a missing-key default. Set it to `Plan Checkpoint` on the first authoring/build stage on Standard routes. The config impact check can run first as a planning stage. Preserve the fast-track and numbered Gate sequences. The stage cursor stays at the unstarted stage while paused.
- Map `Plan Checkpoint` to Maintainer/Tech Lead under existing run-scope and administrative RBAC semantics. The human reviews the Plan Packet via the existing chat/PR workflow before approving. The Orchestrator enforces the pause, scope and role without reading or validating that external artifact. Preserve the authorized dry-run simulation and its distinct telemetry. Saved legacy runs retain their serialized route and load without migration. Document manual checkpoint review for legacy work as an operator step.
- Persist the selected project-pack name (including explicit null for no pack) for new runs containing a Plan Checkpoint, and reuse it on approval and later resume of those runs. Reject a different requested name with the existing conflict response before state advances. Old serialized runs without this field keep their previous loading behavior. This preserves the bundle selection across the new pause. It introduces no runtime registry or pack-content digest binding.
- For high-risk docs/tests, reuse the full independent review stage and make the three passes explicit in reviewer instructions. Keep `lightweight_review` for low/medium docs/tests and preserve Gate 3. Update the authoritative documentation and generated guidance only after the executable behavior matches.

**Test-first increments.**

- [ ] Add table-driven route assertions for isolated low/medium bugs, low/medium config, and docs/tests at every risk level. Assert Standard checkpoints, ordering before authoring and existing numbered gates on new features, API/schema, fast-track, and Framework.
- [ ] Use a recording executor to assert no authoring stage runs before approval, including after a persisted reload. For the API, verify wrong scope/role and gate mismatch leave state unchanged, authorized Maintainer/Tech Lead advances the correct stage once, and repeating the original `expected_gate` returns HTTP 409. Cover resume with no requested pack, a matching pack, a conflicting pack (409), a no-pack run and an older serialized run without the new fields.
- [ ] Assert `test_or_docs_only/high` schedules full review and the reviewer receives the explicit Bugs, Security and Compliance instructions. Verify low/medium routes keep lightweight review and can still pause at Gate 3.
- [ ] Implement stage pause, approval mapping and review route. Run the targeted tests, then sync generated guidance and review route-preview output against the matrix.

## 5. Verification, rollback and Gate 3

**Slice A commit** The maintainer committed the verified trace increment as `0f2315bc0c477f61bb446e2308d87024bd1b2909` on 2026-12-04 23:00:45 +07. The committed diff matched the reviewed SHA-256 `3501056ce153ce84e1e0e4b7cc76fa507405ba7031cee0ed2149e3173b92bccf`. Slice B carries the Orchestrator changes and accompanying review evidence.

Implementation notes. The metadata store uses the canonical trace directory and a bounded set of lock files keyed by session. A tool remains untagged if it cannot get the lock within 500 ms. Bindings retain the Git directory identity as well as the checkout path, so replacing a checkout requires a fresh session and binding. PLAN-013 is on a separate local branch with changes overlapping the hook generator and command guard. The verified remote main is still the baseline above. Reconcile the overlap and independently recheck parity and guard behavior before integration if PLAN-013 lands first.

### Live Codex evidence · 2026-12-04 +07

| Check | Observed result |
| :--- | :--- |
| Resume and switch across three repositories | The original bound test session recorded `SessionStart` with `source=resume`. Each probe exited 0. The INT-002 summary contained 4 events from 2 calls, one call in the pilot framework worktree and one in the app checkout. The PLAN-014 control call was excluded from the summary and sanitized export. |
| Binding survives manual compaction | The fork was bound at 22:50:53. The same session recorded `PreCompact` at 22:51:11 and `PostCompact` at 22:51:19. The 22:53 probes produced 4 INT-002 events from 2 calls using that binding. The control remained untagged and was excluded from the export. |
| Route reminder after manual compaction | The generated matcher includes `compact`. A direct handler test with a temporary store accepted a `SessionStart` payload with `source=compact`, preserved the source in trace and emitted the reminder. The live Desktop session recorded the compaction and subsequent probes without a recorded `SessionStart` with that source. The result confirms binding continuity. Live model-visible reminder delivery remains unverified. |

Codex v0.174.0 queues the compact source in session memory after installing compacted history and consumes that queue in the following turn. An in-memory queue is consistent with a delivery gap when the host reloads a thread, but the pilot does not establish whether a reload or another dispatch condition caused this observation. The [Core Bootloader](../workflow/core-bootloader.md#step-4-revalidate-the-route-before-changing-files) makes route revalidation before the first file change explicit even when the host does not surface a reminder. [OpenAI hook contract](https://developers.openai.com/codex/hooks#sessionstart) · [Versioned queue code](https://github.com/openai/codex/blob/rust-v0.174.0/codex-rs/core/src/session/mod.rs#L5341) · [Versioned dispatch code](https://github.com/openai/codex/blob/rust-v0.174.0/codex-rs/core/src/hook_runtime.rs#L135)

The pilot results are acceptance evidence for the framework change. The final CI matrix passed on Ubuntu, macOS and Windows with Python 3.10 and 3.12, including the FastAPI checkpoint lifecycle test fixed in `7791bc8`. The dedicated PLAN-014 INT trace export and live delivery of the post-compaction route reminder remained open at merge. The [independent review](plan-014-review.md) retains its recorded verdict. Track the missing evidence in [issue #22](https://github.com/chakrits/ai-agent-framework/issues/22).

```sh
python3 -m unittest discover -s tests -p 'test_trace*.py' -v
python3 -m unittest discover -s tests -p test_phase4_orchestrator.py -v
python3 -m unittest discover -s tests -p test_orchestrator_api.py -v
python3 scripts/sync-adapters.py --check
python3 scripts/validate-context-budget.py
python3 scripts/validate-contracts.py --check-defaults
python3 evals/run_evals.py --mode contract
python3 -m unittest discover -s tests -v
git diff --check
```

Use local verification and the repository CI matrix after implementation. Record exact pass/fail/skip results and any host-specific gaps. Keep raw traces gitignored and attach only reviewed, sanitized evidence. Rehearse rollback by loading saved state without the added field and confirming legacy trace summary behavior.

Before implementation, record the Gate 2 decision, approver and reference in this plan and identify the work-item ID for PLAN-014's trace export. The existing export requires an INT; the pilot's INT-002 remains associated with PLAN-012. Prepare independent review and a Pre-PR Change Digest in their canonical locations and run the applicable digest/work-item validator. Require fresh scope review if PLAN-013 or a changed base affects a protected path or the verified assumptions. Separate Slice A and Slice B into reviewable increments. Before each commit, present staged files and the secret/privacy scan to the Human. Protected files go through maintainer review and commit per the Constitution. Gate 3 and merge remain Human decisions.

**Rollback.** Revert the affected slice and regenerate any affected adapter or generated diagram. Preserve existing trace and binding data until retention expires. Finish or explicitly restart runs paused at the new checkpoint before reverting the router slice so a pending checkpoint is never silently treated as approved. No migrations, runtime app changes or G8 Project Pack binding are in this plan.
