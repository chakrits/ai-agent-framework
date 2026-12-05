# INT-002 · Runtime Verifier and Webapp Pilot

- **Status** In progress · independent app smoke check and live Runtime Verifier passed. Framework security review and Gate 3 evidence assembly are pending.
- **Plan** [PLAN-012](../../docs/plans/plan-012-runtime-pilot-and-project-pack-binding.md)
- **Framework base** `9ed1709cd0ce669c892339d83dfc9ca3a3f56b19`

## 1. What and Why

The framework can check whether recorded smoke evidence matches a local Git checkout and its work item. An independent reviewer runs the Webapp smoke test to establish that the verification occurred at the reported revision.

## 2. Files Changed

| Path | Purpose |
| :--- | :--- |
| `.gitignore`, `.dockerignore` | Exclude local app checkouts |
| `registry/runtimes.json` | Bind Webapp to INT-002 and its local origin key |
| `orchestrator/cli.py`, `orchestrator/core/runtime_evidence.py` | Provide the host-only verifier |
| `tests/test_runtime_evidence.py`, `tests/fixtures/runtime-evidence/registry.json` | Check valid and invalid evidence against local Git fixtures |
| `work/INT-002/` | Record the requirements, tests and review evidence |
| App repo `scripts/verify_landing.py`, `tests/test_landing.py` | Define and run the landing-page oracle |
| Protected `docs/contracts/` | Schema and inventory update prepared as a separate maintainer patch |

## 3. How It Works

1. Match runtime ID and work item against the approved registry.
2. Verify app Git root, local origin, HEAD and clean status.
3. Verify the smoke report hash, the recorded revision and a nonempty successful suite. The independent reviewer reruns the app check.

## 4. Try It

```bash
python3 -m unittest discover -s tests -p test_runtime_evidence.py -v
python3 scripts/validate_work_item.py work/INT-002 --require-digest
```

## 5. Verification Evidence

- The approved oracle at `ec4a058` returned the expected Red before HTML. An independent reviewer then ran the clean app at `7b7bbfd` with 1 test passed, no failures, errors or skips. See [pilot review](evidence/independent-pilot-review.md).
- The live Runtime Verifier returned `checkout_verified: true` and `evidence_integrity_verified: true`. See [runtime evidence](evidence/runtime-evidence.json).
- Framework suite on the rebased macOS worktree ran 354 tests, with 350 passed and 4 skipped. Contract eval passed 10/10.
- The maintainer applied the protected contract patch. Reverse patch check confirmed both files match the rehearsed patch.
- The [INT-002 trace summary](trace-summary.md) records one app smoke-test command with a matching pair of hook events and zero blocks or failures. It covers the live smoke rerun after binding.
