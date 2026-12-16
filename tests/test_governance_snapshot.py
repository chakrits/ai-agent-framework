"""Exercise the bounded snapshot reader without touching the active route."""

from hashlib import sha256
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / "scripts" / "sdlc_guard" / "governance_evidence.py"
SPEC = importlib.util.spec_from_file_location("governance_evidence", MODULE)
evidence = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evidence)


class GovernanceSnapshotTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.artifact = "docs/plans/plan-019-fixture.md"
        for name in (*evidence.GOVERNANCE_FILES, self.artifact):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture\n")
        self.git("init", "-q")
        self.git("-c", "core.autocrlf=false", "add", *evidence.GOVERNANCE_FILES)
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "-c", "commit.gpgsign=false", "-c", "core.hooksPath=disabled-hooks",
                 "commit", "-qm", "baseline")

    def git(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.root), *args],
            check=True, capture_output=True, text=True, timeout=10,
        ).stdout.strip()

    def capture(self, *artifacts):
        return evidence.capture_documents(self.root, "PLAN-019", list(artifacts))

    def test_hashes_exact_bytes_and_detects_drift_at_the_same_head(self):
        first = self.capture(self.artifact)
        self.assertEqual(first["head"], self.git("rev-parse", "HEAD"))
        documents = {item["path"]: item for item in first["documents"]}
        self.assertEqual(documents["AGENTS.md"]["git_blob"], self.git("rev-parse", "HEAD:AGENTS.md"))
        self.assertEqual(documents["AGENTS.md"]["status"], "clean")
        self.assertEqual(documents[self.artifact]["status"], "untracked")
        self.assertEqual(documents[self.artifact]["sha256"], sha256(b"fixture\n").hexdigest())
        (self.root / "AGENTS.md").write_bytes(b"changed\n")
        after = self.capture(self.artifact)
        self.assertEqual(after["head"], first["head"])
        self.assertEqual(after["documents"][0]["status"], "dirty")

    def test_rejects_artifact_paths_outside_the_selected_plan(self):
        for paths in (["../outside.md"], ["docs/plans/plan-018-fixture.md"],
                      [self.artifact, self.artifact], []):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                self.capture(*paths)

    def test_rejects_binary_and_oversized_documents(self):
        artifact = self.root / self.artifact
        for contents in (b"binary\0data", b"\xff", b"a" * (evidence.MAX_FILE_BYTES + 1)):
            with self.subTest(length=len(contents)), self.assertRaises(ValueError):
                artifact.write_bytes(contents)
                self.capture(self.artifact)

    def test_checks_aggregate_limit(self):
        for name in evidence.GOVERNANCE_FILES[:4]:
            (self.root / name).write_bytes(b"a" * evidence.MAX_FILE_BYTES)
        with self.assertRaisesRegex(ValueError, "byte limit"):
            self.capture(self.artifact)

    def test_rejects_symlink_artifact(self):
        artifact = self.root / self.artifact
        artifact.unlink()
        try:
            artifact.symlink_to(self.root / "AGENTS.md")
        except OSError:
            self.skipTest("symlinks unavailable on this host")
        with self.assertRaisesRegex(ValueError, "regular file"):
            self.capture(self.artifact)
