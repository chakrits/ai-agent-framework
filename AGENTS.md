# AGENTS.md — AI-Native SDLC Framework (1-Hop Kernel)

> **Purpose:** Single-hop operational kernel for Claude Code, Codex, Antigravity (`agy`), and `orchestrator/` (CI budget: ≤ 250 lines).
> **On-Demand Lookups (do NOT sequential-read on every turn):** Open [constitution.md](docs/operating-model/constitution.md), [core-bootloader.md](docs/workflow/core-bootloader.md), [dynamic-routing.md](docs/workflow/dynamic-routing.md), [contracts](docs/contracts/README.md), or [knowledge](docs/knowledge/README.md) only when triggered by an edge case, High-Risk gate, or conflict.

---

## 1. Topology & Canonical Artifact Placement

| Concept | Convention (`ai-agent-framework`) |
| :--- | :--- |
| **Stack & VCS** | Python 3.10+ · GitHub (`gh`) / GitLab (`glab`) — `main` protected; PR/MR required |
| **Canonical Core / Adapters** | `.agents/` (`agents/`, `skills/`, `workflows/`) → synced to `.claude/`, `.codex/`, `.agent/` via `sync-adapters.py --sync` |
| **Work Items & Plans** | `work/<INT-xxx>/` (`work/index.yaml`), Framework plans `docs/plans/plan-<NNN>-<slug>.md`, Digests `docs/handoff/` or `work/<ID>/change-digest.md` |
| **Runtime & Hooks State** | `.sdlc/` (gitignored): `traces/`, `state/`, `active-route.json` (`docs/contracts/active-route.schema.json`) |
| **Domain / Runtime Boundary** | Domain overlays in `examples/project-packs/` (e.g., `ebmc/`); product apps live in their own target checkout (`docs/adr/ADR-001-workspace-boundaries.md`) |
| **Isolation & Language** | Worktrees `.worktrees/<INT\|PLAN-xxx>` via `scripts/worktree.py`; Thai for chat/work-items/handoffs/digests; English for code/schemas/commits |
| **Timestamp** | `YYYY-MM-DD HH:mm:ss +07 (Asia/Bangkok)` (docs/reports) · ISO-8601 `+07:00` (traces) |

Never place `intent.md`, `spec.md`, `plan.md`, `tasks.json`, or `REVIEW.md` at the repo root.

---

## 2. 1-Hop Routing, Gates & State Continuity

Agents propose & verify; **Humans approve gates and hold sole merge authority**. Pick the smallest safe route first:

| Work Type | Tier | Gates | Key Outputs / Evidence |
| :--- | :--- | :--- | :--- |
| **Bug Fix (Low/Med)**, **Config (Low/Med)**, **Docs/Test-Only** | **Standard** | Plan Checkpoint → Gate 3 | PR/MR `## Plan Checkpoint`, `## Verification`, `## Review` (full passes if `risk_tier: high`); work-item adds `REVIEW.md` |
| **High-Risk Bug Fix / Config** | **High-Risk (Fast-Track)** | Gate 2 (Fast-Track/Change Plan) → Gate 3 | Repro/rollback + regression table + `REVIEW.md` + `change-digest.md` |
| **Framework Change** (`AGENTS.md`, `.agents/`, `scripts/`, `docs/contracts/`, CI) | **High-Risk (Framework)** | Gate 2 (`plan-<NNN>-<slug>.md`) → Gate 3 | Spec + `plan-<NNN>-review.md` + Change Digest (`docs/handoff/*-digest.md`, **enforced in CI**) |
| **New Feature / API / Schema / Auth / Payment / Secrets** | **High-Risk** | Gate 1 → Gate 2 → TDD → Gate 3 | `intent.md`, `spec.md`, `test-report.md`, `plan.md`, `tasks.json`, `REVIEW.md`, `change-digest.md` |

- **Immediate Escalation:** Any low/med task touching auth, permissions, payment, schema, secrets, CI gates, framework paths, or growing >300 changed lines across >1 module escalates to **High-Risk**.
- **State Capsule (`context-sync` & `active-route.json`):** Use `python3 scripts/sdlc_route.py init/approve/stage` per worktree so hooks auto-reinject `[sdlc-state]` after `SessionStart`, `/compact`, or model switches and block code writes while an active route is unapproved (missing `approval_ref`) or in `stage=plan`. Verify Git root, branch, HEAD, and `approval_ref` after resume/compaction even if a host drops hook output.
- **Progressive Disclosure:** Load specialist `.agents/agents/` and `.agents/skills/` only when triggered (ambiguous → `ba-po-agent`, high-stakes tradeoff → `council-pressure-test`, architecture → `sa-architect-agent`, behavior → `qa-function-agent`/`tdd-implementation`, pre-merge → `code-reviewer-agent` + `security-audit-agent` + `owasp-security-review`).

---

## 3. Lifecycle & Role Boundaries

1. **Classify & Plan:** Record target files, tests, verification cmds, risks, rollback; get Pre-Build approval (`Plan Checkpoint` or Gate 1/2).
2. **Enforced Role Scopes (`policy.json`):** Specialist roles (`code-reviewer-agent`, `security-audit-agent`, `ops-maintain-agent`, `qa-function-agent`, `ba-po-agent`, `sa-architect-agent`) are hook-scoped to their artifact globs (`write_allow_globs`); `dev-coding-agent` cannot edit committed test oracles or CI gates.
3. **Separation of Duties (`Implementer ≠ Verifier ≠ Approver`):** Never let the code author act as final verifier; use independent review (`REVIEW.md` / PR `## Review`).

## 4. Sizing, Commits, RCA & ELI10 Comprehension

- **Sizing & Commits:** ~100–300 lines/commit; split PRs >1,000 lines; keep refactors and behavior commits separate; Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`).
- **Test-First & Enterprise-Agnostic Core:** Identify/write failing tests before behavior fixes; place project-specific business rules in `examples/project-packs/`, never in `.agents/` or `docs/contracts/`.
- **RCA → Solution → Postmortem:** For every bug, security finding, or review Blocker/Major, record true Root Cause Analysis (RCA) before coding the Solution, add regression tests, and submit a Postmortem (`docs/handoff/` or PR section) after verification.
- **ELI10 Comprehension Rule:** Explain changes clearly (what file, why, how, observed evidence). High-Risk / Framework PRs **must** include a validated Change Digest before PR creation (`validate-pr-governance.py`); Standard PRs use a short ELI10 section in the PR description.

---

## 5. Source of Truth & Knowledge Loop

When information conflicts, resolve in strict order:
1. Explicit Human instruction in active session
2. Approved specs (`intent.md`, `spec.md`, ADR, `constitution.md`)
3. Status & ADR logs (`ROADMAP.md`, `docs/adr/`)
4. Current code & passing tests
5. Handoffs / trace summaries (`docs/handoff/`)
6. Agent inference *(must be labeled `[Assumption]`)*

Search `docs/` and `work/<INT-xxx>/` before asking; promote recurring findings into `evals/` or `docs/knowledge/` at closeout (only after PR merge; never hand-edit `CHANGELOG.md` / `version.txt`).

---

## 6. Operational Command Reference

- **Health & Adapters:** `python3 scripts/doctor.py --strict` · `python3 scripts/sync-adapters.py --sync|--check` · `python3 scripts/validate-context-budget.py`
- **Contracts, Work Items & PR Gate:** `python3 scripts/validate-contracts.py --check-defaults` · `python3 scripts/validate_work_item.py work/<INT-xxx> --require-review --require-digest` · `python3 scripts/validate-pr-governance.py`
- **Tests & Evals:** `SDLC_TRACE_LEVEL=off python3 -m unittest discover -s tests -v` · `SDLC_TRACE_LEVEL=off python3 evals/run_evals.py --mode contract`
- **Route, Worktrees & Traces:** `python3 scripts/sdlc_route.py init|approve|stage|show|clear` · `python3 scripts/worktree.py create <INT-xxx|PLAN-xxx> <slug>` · `python3 scripts/sdlc_trace.py list|show|summary|export`

---

## 7. Guardrails & Stop Conditions

- **Always:** Verify worktree isolation before edits; run fresh checks after final edit; store heavy logs in `work/<INT-xxx>/`; write ADRs in `docs/adr/`.
- **Ask First:** Before `git commit` (list staged files + secret scan), before external `gh`/`glab`/PR actions, and before modifying `protected_globs` in `policy.json` (Human commits protected files with `SDLC_ALLOW_PROTECTED=1`).
- **Never:** Commit secrets/`.env*`/raw `.sdlc/traces/`; hand-edit `.claude/settings.json`, `.codex/hooks.json`, or `.agent/hooks.json`; set `SDLC_ALLOW_PROTECTED=1` or real `SDLC_TRACE_DIR` in tests; modify `docs/reference-architecture/` unasked; merge PRs directly.
- **Stop Conditions (2-Strike Rule):** Halt and escalate if requirements force guesswork, a fix fails verification twice, or failures hit outside blast radius.

---

## 8. Definition of Done (Ready for Human Gate)

- **Fresh Checks:** All impacted validators (`sync-adapters --check`, `validate-context-budget`, `validate-contracts`, `validate-pr-governance`, `unittest`, `evals`) pass *after* final edit with verbatim counts and untested-OS notes.
- **Hygiene & Continuity:** `git diff --check` clean; zero secrets/scratch files; canonical artifact paths; tests/evals run without weakening oracles.
- **Human Review Packet:** Independent `REVIEW.md` (or PR `## Review`), ELI10 summary + Change Digest (`work/<INT-xxx>/` or `docs/handoff/*-digest.md`), and `sdlc_trace.py export` (High-Risk / Framework).
