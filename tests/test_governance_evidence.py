from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
import json
import subprocess
import tempfile
import unittest

from test_context_sync import ROOT, sdlc_route


class GovernanceEvidenceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.plan = "docs/plans/plan-019-example.md"
        self.artifacts = (
            "AGENTS.md",
            "docs/operating-model/constitution.md",
            "docs/workflow/dynamic-routing.md",
            "orchestrator/core/router.py",
            "scripts/sdlc_guard/policy.json",
            self.plan,
        )
        for name in self.artifacts:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"fixture bytes for {name}\n".encode())
        self.git("init", "-q")
        self.git("add", *self.artifacts[:-1])
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "-c", "commit.gpgsign=false", "-c", "core.hooksPath=disabled-hooks",
                 "commit", "-qm", "baseline")
        self.state = self.root / ".sdlc" / "active-route.json"
        self.journal = self.root / ".sdlc" / "governance"

    def git(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.root), *args],
            check=True, capture_output=True, text=True, timeout=10,
        ).stdout.strip()

    def route(self, command, *args, interactive=True):
        output = StringIO()
        error = StringIO()
        with redirect_stdout(output), redirect_stderr(error):
            try:
                code = sdlc_route.main([command, "--root", str(self.root), *args],
                                       is_tty=lambda: interactive)
            except SystemExit as exc:
                code = exc.code
        return code, output.getvalue() + error.getvalue()

    def initialize(self, *options, tracking=True):
        args = ["--work-id", "PLAN-019", "--type", "framework_change", "--tier", "framework"]
        if tracking:
            args.extend(["--reason-code", "framework_path", "--artifact", self.plan])
        return self.route("init", *args, *options)

    def assert_success(self, result):
        code, output = result
        self.assertEqual(code, 0, output)

    def journal_text(self):
        self.assertTrue(self.journal.is_dir())
        return "\n".join(
            path.read_text(encoding="utf-8")
            for path in self.journal.rglob("*")
            if path.is_file()
        )

    def test_legacy_approval_reference_does_not_create_gate_evidence(self):
        self.assert_success(self.initialize("--approval-ref", "legacy reference", tracking=False))
        self.assertEqual(json.loads(self.state.read_bytes())["version"], 1)
        self.assertFalse(self.journal.exists())

    def test_snapshot_retains_document_versions_after_clear(self):
        self.assert_success(self.initialize())
        before = self.journal_text()
        self.assertIn("framework_path", before)
        self.assertIn(self.git("rev-parse", "HEAD"), before)
        for name in self.artifacts:
            contents = (self.root / name).read_bytes()
            self.assertIn(sha256(contents).hexdigest(), before)
            self.assertNotIn(contents.decode().strip(), before)
        self.assert_success(self.route("clear"))
        self.assertFalse(self.state.exists())
        self.assertIn(sha256((self.root / self.plan).read_bytes()).hexdigest(), self.journal_text())

    def test_gate_reference_is_hashed_and_record_only_preserves_route_bytes(self):
        self.assert_success(self.initialize())
        reference = "GATE-REF-MARKER-LOCAL-ONLY"
        self.assert_success(self.route("approve", "--gate", "gate-2", "--ref", reference))
        entry = self.journal_text()
        self.assertIn("gate-2", entry)
        self.assertIn(sha256(reference.encode()).hexdigest(), entry)
        self.assertNotIn(reference, entry)
        self.assertEqual(json.loads(self.state.read_bytes())["stage"], "build")
        route_before = self.state.read_bytes()
        self.assert_success(self.route("approve", "--gate", "gate-3", "--record-only",
                                       "--ref", "fixture release decision"))
        self.assertEqual(self.state.read_bytes(), route_before)
        self.assertIn("gate-3", self.journal_text())

    def test_changed_plan_bytes_require_a_new_snapshot(self):
        self.assert_success(self.initialize())
        recorded_head = self.git("rev-parse", "HEAD")
        route_before = self.state.read_bytes()
        journal_before = self.journal_text()
        (self.root / self.plan).write_bytes(b"changed since route initialization\n")
        self.assertEqual(self.git("rev-parse", "HEAD"), recorded_head)
        code, _ = self.route("approve", "--gate", "gate-2", "--ref", "stale approval")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.state.read_bytes(), route_before)
        self.assertNotIn(sha256(b"stale approval").hexdigest(), self.journal_text().replace(journal_before, ""))

    def test_outside_artifact_cannot_create_route_or_snapshot(self):
        self.assert_success(self.initialize())
        before = self.state.read_bytes()
        journal_before = self.journal_text()
        code, _ = self.initialize("--artifact", "../outside.md")
        self.assertNotEqual(code, 0)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(self.journal_text(), journal_before)

    def test_evidence_flags_do_not_grant_noninteractive_approval(self):
        self.assert_success(self.initialize(tracking=False))
        before = self.state.read_bytes()
        code, output = self.route("approve", "--gate", "gate-2", "--ref",
                                  "noninteractive", interactive=False)
        self.assertEqual(code, 3, output)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertFalse(self.journal.exists())
