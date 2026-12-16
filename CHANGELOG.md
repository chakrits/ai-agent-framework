# Changelog

All notable changes to this project are documented here. This file is maintained by
[release-please](https://github.com/googleapis/release-please) from [Conventional Commits](https://www.conventionalcommits.org/).

## [0.9.0](https://github.com/chakrits/ai-agent-framework/compare/v0.8.1...v0.9.0) (2026-12-16)


### Features

* **governance:** add PLAN-019 document snapshots ([1ddef56](https://github.com/chakrits/ai-agent-framework/commit/1ddef5656255dc5e7847a111b3fd5d56f495f0e4))
* **governance:** add PLAN-019 document snapshots (PR 1A) ([e574859](https://github.com/chakrits/ai-agent-framework/commit/e574859625cc3a0bd232a673e66b39cc93664634))
* **governance:** connect PLAN-019 journal retention ([5aa9a3e](https://github.com/chakrits/ai-agent-framework/commit/5aa9a3e267440dc5f40717e28379a0dfa078aba4))
* **governance:** connect PLAN-019 journal retention (PR 1C) ([ed73e65](https://github.com/chakrits/ai-agent-framework/commit/ed73e6594e1940b76cf256d559b725ebd47fe5cc))
* **governance:** record PLAN-019 route and gate history ([d932ae9](https://github.com/chakrits/ai-agent-framework/commit/d932ae918a5f7e5c9534c519f6f115a54cac546c))
* **governance:** record PLAN-019 route and gate history (PR 1B) ([0a75420](https://github.com/chakrits/ai-agent-framework/commit/0a7542031c89b330bb7248c470dda7ccb2331f31))
* **guard:** return the pre-tool deny by a deadline whatever the checking does (PLAN-016 A6) ([6e37c6b](https://github.com/chakrits/ai-agent-framework/commit/6e37c6be5fed2d9180b46e6eb0857412a6575a68))


### Bug Fixes

* **guard:** bound hook input before it is parsed (PLAN-016 A1) ([c15c39c](https://github.com/chakrits/ai-agent-framework/commit/c15c39ccedfa5faa1da824b2724f8fc2a268c396))
* **guard:** close the review findings on deadline, deny and trace cut (PLAN-016 A9) ([e113415](https://github.com/chakrits/ai-agent-framework/commit/e113415d32dd12ab7fb79763319aafa7b8555283))
* **guard:** deny commands that exceed the analysis budgets (PLAN-016 A4) ([1e5f22e](https://github.com/chakrits/ai-agent-framework/commit/1e5f22ebefca378545c42027ff1ac4780d50533b))
* **guard:** do not fail on a path the system cannot resolve, and make CI tests portable (PLAN-016 A10) ([903ea41](https://github.com/chakrits/ai-agent-framework/commit/903ea4193fcf7f0efcb90025b58cba962c5f0833))
* **guard:** handle long inputs in time proportional to their size (PLAN-016 A2) ([5eade5b](https://github.com/chakrits/ai-agent-framework/commit/5eade5bd25df96a6be81746193dbb9c0ff9e3252))
* **guard:** keep redaction memory flat and never store the start of a cut secret (PLAN-016 A8) ([d113b8e](https://github.com/chakrits/ai-agent-framework/commit/d113b8e9ab2f71b659e46075a8d02f3db19aed3c))
* **guard:** keep redirect marking and path matching linear on long inputs (PLAN-016 A7) ([68fe3b8](https://github.com/chakrits/ai-agent-framework/commit/68fe3b86e29a6de3e6e01f81308765e65f346a88))
* **guard:** PLAN-016 guard hardening follow-up (A1-A9) ([83f79f6](https://github.com/chakrits/ai-agent-framework/commit/83f79f6b6ef1b4530949484b6781cce88ce1abd2))
* **guard:** redact trace text in time proportional to its size (PLAN-016 A5) ([bab6583](https://github.com/chakrits/ai-agent-framework/commit/bab65832dc478baf5cd13452f11e69cb02d201db))
* **guard:** run no configured command while reading an index (PLAN-016 A3) ([088aa97](https://github.com/chakrits/ai-agent-framework/commit/088aa974c17a214da509b74dca753cd4dc43528f))

## [0.8.1](https://github.com/chakrits/ai-agent-framework/compare/v0.8.0...v0.8.1) (2026-12-14)


### Bug Fixes

* **qa:** validate visible Markdown evidence and matrix boundaries ([cb031b6](https://github.com/chakrits/ai-agent-framework/commit/cb031b67aac04d8fa7cb8897bcb29b2a913d3e1b))
* **qa:** validate visible Markdown evidence and matrix boundaries (PLAN-017 1/5) ([08a572b](https://github.com/chakrits/ai-agent-framework/commit/08a572b16075c06f238ccf196879889938f596de))
* **validation:** enforce shared report and work-item visibility rules ([bd96c90](https://github.com/chakrits/ai-agent-framework/commit/bd96c9028dacdc14a6e2df9d0303c7fa410b7d66))
* **validation:** enforce shared report and work-item visibility rules (PLAN-017 2/5) ([4cd1b9c](https://github.com/chakrits/ai-agent-framework/commit/4cd1b9ca4435d0ba0691eeb390885fcf22c0f5be))

## [0.8.0](https://github.com/chakrits/ai-agent-framework/compare/v0.7.0...v0.8.0) (2026-12-13)


### Features

* **PLAN-018:** enforce framework plan quality and bounded governance validation ([c0142e9](https://github.com/chakrits/ai-agent-framework/commit/c0142e9dce610f98ddd7e432e7abb1f0fdf5805e))
* **PLAN-018:** enforce framework plan quality and bounded governance validation ([85cd152](https://github.com/chakrits/ai-agent-framework/commit/85cd15292da2e6cc31e60fd80a088a1b69e273c5))

## [0.7.0](https://github.com/chakrits/ai-agent-framework/compare/v0.6.0...v0.7.0) (2026-12-13)


### Features

* **trace:** record and count unrouted-write warnings (PLAN-018 I1) ([3efb9a0](https://github.com/chakrits/ai-agent-framework/commit/3efb9a09d69fe96b2decbb7c2c377a4e7c24e0dd))
* **trace:** record and count unrouted-write warnings (PLAN-018 I1) ([5658fe6](https://github.com/chakrits/ai-agent-framework/commit/5658fe66e33576ab6a0f13d80a05928ec4d18fea))


### Bug Fixes

* **trace:** bound recorded warnings and count totals (PLAN-018 I1) ([ebb68d8](https://github.com/chakrits/ai-agent-framework/commit/ebb68d826a332261fe295604fd15b97f4766ca41))
* **trace:** redact recorded warnings like reasons (PLAN-018 I1) ([471965c](https://github.com/chakrits/ai-agent-framework/commit/471965c2cd2a60b19b263608fb4a71655686c4a7))

## [0.6.0](https://github.com/chakrits/ai-agent-framework/compare/v0.5.1...v0.6.0) (2026-12-05)


### Features

* verify runtime smoke evidence for the Webapp pilot ([71bde74](https://github.com/chakrits/ai-agent-framework/commit/71bde74b563b1f51576f084b69b1922560231661))
* verify runtime smoke evidence for the Webapp pilot (PLAN-012) ([9404966](https://github.com/chakrits/ai-agent-framework/commit/940496687da554de499863165505e737878d9472))

## [0.5.1](https://github.com/chakrits/ai-agent-framework/compare/v0.5.0...v0.5.1) (2026-12-05)


### Bug Fixes

* **guard:** harden the SDLC guard (PLAN-013) ([ecb660c](https://github.com/chakrits/ai-agent-framework/commit/ecb660ccc184d3d285816a2a36d212b667b33218))

## [0.5.0](https://github.com/chakrits/ai-agent-framework/compare/v0.4.0...v0.5.0) (2026-12-05)


### Features

* **governance:** implement PLAN-015 state-driven ADLC kernel, hook continuity, and 1-hop prompt ([ce60691](https://github.com/chakrits/ai-agent-framework/commit/ce60691cb1ce23ae7d52538d8774f657be296a06))
* **governance:** PLAN-015 state-driven ADLC kernel, hook continuity, and 1-hop prompt ([cc90a43](https://github.com/chakrits/ai-agent-framework/commit/cc90a43011863d6d7a1136495570d13c6dda4e27))


### Bug Fixes

* **route:** use GetConsoleMode on Windows to reject NUL/DEVNULL as TTY ([7a67ad7](https://github.com/chakrits/ai-agent-framework/commit/7a67ad7d726322ee98e14780374dffd70a6be024))

## [0.4.0](https://github.com/chakrits/ai-agent-framework/compare/v0.3.3...v0.4.0) (2026-12-04)


### Features

* bind Codex trace to work-item checkouts ([0f2315b](https://github.com/chakrits/ai-agent-framework/commit/0f2315bc0c477f61bb446e2308d87024bd1b2909))
* enforce Standard plan checkpoint and full review routing ([73a0798](https://github.com/chakrits/ai-agent-framework/commit/73a0798d10dbbe6f22dc5e697835879107b14ec0))
* improve governance continuity and work-item trace attribution ([74cd613](https://github.com/chakrits/ai-agent-framework/commit/74cd613ac2c350f779857a21d3a49ca29a9111d0))

## [0.3.3](https://github.com/chakrits/ai-agent-framework/compare/v0.3.2...v0.3.3) (2026-11-27)


### Bug Fixes

* **guard:** isolate entry point imports and fail closed on load errors ([a090409](https://github.com/chakrits/ai-agent-framework/commit/a090409a9acaa4bccf758123e35471afec1cea7e))
* **guard:** isolate entry point imports and fail closed on load errors ([0c5425a](https://github.com/chakrits/ai-agent-framework/commit/0c5425ac4a1fbdbdac0571c47d5ab3855769d5a6))

## [0.3.2](https://github.com/chakrits/ai-agent-framework/compare/v0.3.1...v0.3.2) (2026-11-27)


### Bug Fixes

* **ci:** require FastAPI endpoint tests to run and harden path test ([5662ae3](https://github.com/chakrits/ai-agent-framework/commit/5662ae3a228aaedb7db8a3fe92ee79dee71e36b6))
* scrub trace export paths before truncation and verify CI evidence (PLAN-009) ([0553126](https://github.com/chakrits/ai-agent-framework/commit/055312682dda3a9742fbd60f6291752b110d2d9b))
* **trace:** scrub paths before truncating exported commands ([eadcc98](https://github.com/chakrits/ai-agent-framework/commit/eadcc983fd91e4ba5d3b9e347eccf74950848763))

## [0.3.1](https://github.com/chakrits/ai-agent-framework/compare/v0.3.0...v0.3.1) (2026-11-27)


### Bug Fixes

* **agents:** align role prompts with routes and contracts ([f120f49](https://github.com/chakrits/ai-agent-framework/commit/f120f494dab05b36b4239710849d7f1e4eca3775))

## [0.3.0](https://github.com/chakrits/ai-agent-framework/compare/v0.2.0...v0.3.0) (2026-11-22)


### Features

* add antigravity hooks, orchestrator v1 persistence, worktree/docker, live evals and INT-001 pilot after review feedback ([5ae1169](https://github.com/chakrits/ai-agent-framework/commit/5ae1169cfb6e44b1204af7478c9a15db948f89ff))
* **validator:** add --require-digest and --digest-file to validate_work_item ([ee5a055](https://github.com/chakrits/ai-agent-framework/commit/ee5a055cb5e1109fe0677cd85b62106958d5eaef))


### Bug Fixes

* resolve PLAN-006 review rounds 2-6 findings across orchestrator, evals, docker and validators ([16db38c](https://github.com/chakrits/ai-agent-framework/commit/16db38c533a7acc57d34c5c6c68d290d92c42d52))
* **validator:** ignore headings in code fences and require real section content ([3fce192](https://github.com/chakrits/ai-agent-framework/commit/3fce19298fd934dcab4b5fcea6cdefb164e48c1f))
* **validator:** reject empty digest sections and require-flags without work dir ([7872de4](https://github.com/chakrits/ai-agent-framework/commit/7872de481d4b7460596a590f3ad9eba292e33fdd))

## [0.2.0](https://github.com/chakrits/ai-agent-framework/compare/v0.1.0...v0.2.0) (2026-11-21)


### Features

* trace v1.1 with model/effort, local timestamps, more hook events and level control ([c78aed9](https://github.com/chakrits/ai-agent-framework/commit/c78aed92ad498b7c2ebc415d60a18aac485a04a1))

## 0.1.0 (2026-11-21)

### Features

* AI-native SDLC framework: canonical `.agents/` core, thin Claude Code / Codex / Antigravity adapters, artifact contracts, dynamic routing
* Cross-platform guardrails (Windows, macOS, Linux, WSL): PreToolUse guard, path normalization, bash/PowerShell/cmd command analysis, SessionStart doctor, pre-commit gate
* Agent trace: local, redacted JSONL record of prompts, commands, outputs and guard decisions, with a `traces` CLI
* Versioning with release-please and Conventional Commits enforcement
