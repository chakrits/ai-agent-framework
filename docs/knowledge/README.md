# Knowledge Index

> **Lookup Role:** On-demand benchmark and provenance reference (do not mandatory-load on normal coding turns). Use this directory for research and benchmark analysis with a traceable source. The [authority order in AGENTS.md](../../AGENTS.md#5-source-of-truth--knowledge-loop) governs conflicts. A benchmark recommendation stays a proposal until the applicable spec or ADR is approved. Record architectural decisions in the [ADR index](../adr/README.md).

For new summaries, record the source, the repository revision where relevant, and the implication for the framework. Aim for 150 lines or fewer per summary as reviewer guidance.

- [Claude AI-Native SDLC Playbook analysis](benchmarks/claude-ai-native-sdlc-playbook-analysis.md)
- [Historical EBMC prompt](../reference-architecture/04.%20Agent%20Workflows/Testing%20Agents/function-test-agent.md) documents the origin of the [EBMC pack](../../examples/project-packs/ebmc/README.md).
- [PLAN-014 live Codex evidence](../plans/plan-014-governance-continuity.md#live-codex-evidence--2026-12-04-07), merged at `74cd613`, records checkout attribution after resume and compaction. The Bootloader route check still applies when the host fails to surface a reminder.
- [PLAN-015 State-Driven ADLC Kernel & Postmortem](../handoff/2026-12-05-plan-015-postmortem.md), merged via [PR #27](https://github.com/chakrits/ai-agent-framework/pull/27) at `cc90a43`, records the cross-harness `context-sync` state kernel, the mandatory `RCA -> Solution -> Postmortem` rule, and the Windows `ucrt` `NUL`/`DEVNULL` `isatty()` -> `GetConsoleMode` lesson (`CI run 47528541205`).
