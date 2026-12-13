"""Unit tests for scripts/validate-pr-governance.py (Change Digest CI gate)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import importlib.util  # noqa: E402

_SPEC = importlib.util.spec_from_file_location("validate_pr_governance", ROOT / "scripts" / "validate-pr-governance.py")
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules["validate_pr_governance"] = _MOD
_SPEC.loader.exec_module(_MOD)

VALID_DIGEST = """# Change Digest
## 1. What & Why
Fix hook blind spot.
## 2. Files Changed
| file | action | reason |
| :--- | :--- | :--- |
| `scripts/doctor.py` | edit | parity |
## 3. How It Works
1. Inspects state.
## 4. Try It Yourself
```bash
python3 scripts/doctor.py
```
## 5. Verified Evidence
Passed unit tests cleanly.
"""


class TestPrGovernance(unittest.TestCase):
    def test_framework_change_without_digest_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            errs = _MOD.evaluate_pr_governance(["AGENTS.md", "scripts/doctor.py"], repo_root=Path(tmp))
            self.assertEqual(len(errs), 1)
            self.assertIn("Change Digest", errs[0])

    def test_deleted_framework_file_and_claude_md_require_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            errs = _MOD.evaluate_pr_governance(["CLAUDE.md"], repo_root=Path(tmp))
            self.assertEqual(len(errs), 1)

    def test_framework_change_with_valid_digest_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            digest = repo / "docs" / "handoff" / "2026-12-05-test-digest.md"
            digest.parent.mkdir(parents=True)
            digest.write_text(VALID_DIGEST, encoding="utf-8")
            errs = _MOD.evaluate_pr_governance(
                ["scripts/doctor.py", "docs/handoff/2026-12-05-test-digest.md"], repo_root=repo
            )
            self.assertEqual(errs, [])

    def test_invalid_stub_or_traversal_digest_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            stub = repo / "docs" / "handoff" / "2026-12-05-stub-digest.md"
            stub.parent.mkdir(parents=True)
            stub.write_text("# Stub\n", encoding="utf-8")
            errs = _MOD.evaluate_pr_governance(
                ["scripts/doctor.py", "docs/handoff/2026-12-05-stub-digest.md"], repo_root=repo
            )
            self.assertTrue(errs)
            outside = repo / "docs" / "handoff" / ".." / ".." / "outside-digest.md"
            errs_trav = _MOD.evaluate_pr_governance(
                ["scripts/doctor.py", str(outside)], repo_root=repo
            )
            self.assertTrue(errs_trav)

    def test_non_framework_docs_pr_passes_without_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            errs = _MOD.evaluate_pr_governance(["README.md", "docs/guides/agent-trace-manual.md"], repo_root=Path(tmp))
            self.assertEqual(errs, [])

    def test_release_please_branch_requires_bot_actor_and_release_only_files(self) -> None:
        res_bot = subprocess.run(
            [
                sys.executable, str(ROOT / "scripts" / "validate-pr-governance.py"),
                "--branch", "release-please--branches--main", "--actor", "github-actions[bot]",
                "--changed-files", "CHANGELOG.md", "version.txt",
            ],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_bot.returncode, 0, res_bot.stderr)
        self.assertIn("SKIPPED", res_bot.stdout)

        res_spoof = subprocess.run(
            [
                sys.executable, str(ROOT / "scripts" / "validate-pr-governance.py"),
                "--branch", "release-please--spoof", "--actor", "contributor",
                "--changed-files", "AGENTS.md",
            ],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res_spoof.returncode, 1)

    def test_c4_docs_only_and_mixed_pr_plan_checks_and_aggregation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            plans = repo / "docs" / "plans"
            plans.mkdir(parents=True)
            (plans / "plan-099-bad.md").write_text("# Missing sections\n", encoding="utf-8")

            # Docs-only PR with invalid plan must fail (no early return before plan check)
            errs_docs_only = _MOD.evaluate_pr_governance(["docs/plans/plan-099-bad.md"], repo_root=repo)
            self.assertTrue(any("PLAN_MISSING_HEADING" in e for e in errs_docs_only))

            # Mixed PR: aggregates both plan errors and missing digest error
            errs_mixed = _MOD.evaluate_pr_governance(
                ["scripts/doctor.py", "docs/plans/plan-099-bad.md"], repo_root=repo
            )
            self.assertTrue(any("PLAN_MISSING_HEADING" in e for e in errs_mixed))
            self.assertTrue(any("Change Digest" in e for e in errs_mixed))

            # Valid plan with missing digest on framework change still fails
            from tests.test_framework_plan_quality import VALID_PLAN
            (plans / "plan-098-good.md").write_text(VALID_PLAN, encoding="utf-8")
            errs_no_digest = _MOD.evaluate_pr_governance(
                ["scripts/doctor.py", "docs/plans/plan-098-good.md"], repo_root=repo
            )
            self.assertEqual(len(errs_no_digest), 1)
            self.assertIn("Change Digest", errs_no_digest[0])

    def test_c4_git_history_deletion_rename_and_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True, capture_output=True)

            plans = repo / "docs" / "plans"
            plans.mkdir(parents=True)
            (plans / "plan-015-state-driven-adlc-kernel.md").write_text("# Legacy\n", encoding="utf-8")
            (plans / "plan-090-to-delete.md").write_text("# Old\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True, capture_output=True)

            # Delete plan-090 and rename/copy legacy plan-015 to non-exempt plan-091
            (plans / "plan-090-to-delete.md").unlink()
            (plans / "plan-091-copied.md").write_text("# Legacy copied\n", encoding="utf-8")
            subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "head"], cwd=repo, check=True, capture_output=True)

            res = subprocess.run(
                [
                    sys.executable, str(ROOT / "scripts" / "validate-pr-governance.py"),
                    "--repo-root", str(repo), "--base", "HEAD~1", "--head", "HEAD",
                ],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res.returncode, 1)
            self.assertIn("plan-091-copied.md", res.stderr)
            self.assertNotIn("plan-090-to-delete.md", res.stderr)

    def test_c4_missing_symlink_invalid_utf8_and_cli_plan_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            plans = repo / "docs" / "plans"
            plans.mkdir(parents=True)

            # Missing explicit file
            self.assertTrue(any("PLAN_MISSING_FILE" in e for e in _MOD.validate_explicit_plan_file("docs/plans/plan-999-missing.md", repo_root=repo)))

            # Invalid UTF-8
            bad_utf8 = plans / "plan-998-badutf8.md"
            bad_utf8.write_bytes(b"\xff\xfe\xfd")
            self.assertTrue(any("PLAN_INVALID_UTF8" in e for e in _MOD.validate_explicit_plan_file("docs/plans/plan-998-badutf8.md", repo_root=repo)))

            # Symlink rejected
            target = repo / "outside.md"
            target.write_text("# Target\n", encoding="utf-8")
            link = plans / "plan-997-symlink.md"
            try:
                link.symlink_to(target)
                self.assertTrue(any("PLAN_UNSAFE_PATH" in e for e in _MOD.validate_explicit_plan_file("docs/plans/plan-997-symlink.md", repo_root=repo)))
            except OSError:
                self.skipTest("Symlinks unsupported in this environment")

            # --plan-file cannot be combined with --changed-files
            res_combo = subprocess.run(
                [
                    sys.executable, str(ROOT / "scripts" / "validate-pr-governance.py"),
                    "--plan-file", "docs/plans/plan-018-i0-plan-quality.md",
                    "--changed-files", "README.md",
                ],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_combo.returncode, 1)


if __name__ == "__main__":
    unittest.main()
