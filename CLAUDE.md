# CLAUDE.md

- Read and follow [AGENTS.md](AGENTS.md) as the 1-hop repository kernel (hooks auto-sync active route state on `SessionStart` and `UserPromptSubmit`).

## Claude Code Specific Notes
- Load specialist roles from `.claude/agents/` (mirrored from `.agents/agents/`).
- Load reusable skills from `.claude/skills/` (mirrored from `.agents/skills/`).
- Always enter **Plan Mode** before multi-file implementation and record the plan where its tier requires: Standard work without a work item in the PR/MR `## Plan Checkpoint`; work items in `work/<INT-xxx>/plan.md` + `tasks.json`; framework changes without a work item in `docs/plans/plan-<NNN>-<slug>.md`. Never create `plan.md`, `tasks.json`, `intent.md`, or `spec.md` at the repo root.
- Never bypass pre-tool or pre-commit validation hooks.
