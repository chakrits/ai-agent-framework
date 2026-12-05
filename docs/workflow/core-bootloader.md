# Core Bootloader

> **Lookup Role:** On-Demand reference for classification edge cases, state revalidation, and route recovery. Daily operational rules live in the 1-Hop kernel at [AGENTS.md](../../AGENTS.md).

## Step 1: Classify the Task

Determine the **Work Type** and **Risk Tier**:

| Work Type | Examples | Risk Tier (Typical) |
| :--- | :--- | :--- |
| **New Feature** | New endpoint, UI flow, business rule, module | Medium / High |
| **Bug Fix** | Defect reproduction, hotfix, regression fix | Low / Medium / High |
| **API / Schema Change** | Breaking contract change, DB migration, auth change | High |
| **Config / Data Change** | Env config, feature flag, reference data update | Low / Medium |
| **Test-Only / Docs-Only** | Adding Robot/unit tests, updating README/SOP | Low |
| **Framework / Process Change** | Editing `AGENTS.md`, `.agents/`, `docs/contracts/`, CI gates | High |

## Step 2: Select Route

Map Risk Tier to governance Tier (Standard vs High-Risk) with the table in [constitution.md §1](../operating-model/constitution.md), then follow [dynamic-routing.md](dynamic-routing.md) for the exact stage sequence, required artifacts, and HITL gates.

## Step 3: Load Context Economically

1. Load `docs/operating-model/constitution.md` when triggered by High-Risk gate, scope escalation, or rule conflict.
2. Load only the active stage's **Agent Role** from `.agents/agents/`.
3. Load only relevant **Skills** from `.agents/skills/` (and active Project Pack if applicable).
4. Load the target **Template** from `docs/templates/`.

## Step 4: Revalidate the route before changing files

In the existing Plan Packet or work-item plan, record the work ID, target Git root, branch and HEAD, rule references, Work Type and Tier, most recent approval reference, and next stopping point. If a framework task also uses an app repository, record both checkouts. Read-only questions need only relevant context.

Check this record at task entry, after resume or compaction, when changing checkouts, and when scope changes (also recorded automatically in `.sdlc/active-route.json` via `scripts/sdlc_route.py` and re-injected by `sdlc_hook.py context-sync`). Verify the actual Git root, branch, HEAD, and relevant working-tree changes before relying on earlier evidence. If scope or risk changes, return to the pre-build checkpoint required by the route. A checkout or session change does not extend approval.

After compaction, complete this check before the first file change even if the host does not surface the hook reminder. Use the latest recorded approval and next stopping point to decide whether work can proceed.
