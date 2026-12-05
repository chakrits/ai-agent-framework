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


if __name__ == "__main__":
    unittest.main()
