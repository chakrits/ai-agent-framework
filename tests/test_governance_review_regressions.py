"""Regression cases for the PLAN-019 PR 1 independent review."""

import json
import unittest
from unittest.mock import patch

import test_governance_evidence as fixtures
from sdlc_guard import governance_journal as journal


class GovernanceReviewRegressions(unittest.TestCase):
    setUp = fixtures.GovernanceEvidenceTests.setUp
    git = fixtures.GovernanceEvidenceTests.git
    route = fixtures.GovernanceEvidenceTests.route
    initialize = fixtures.GovernanceEvidenceTests.initialize
    assert_success = fixtures.GovernanceEvidenceTests.assert_success

    def events(self):
        return [json.loads(path.read_bytes()) for path in sorted(self.journal.glob("[0-9]*.json"))]

    def gate(self, gate, reference, *args):
        return self.route("approve", "--gate", gate, "--ref", reference, *args)

    def test_m01_withdrawal_remains_recordable_after_snapshot_drift(self):
        self.assert_success(self.initialize())
        self.assert_success(self.gate("gate-2", "original approval"))
        plan = self.root / self.plan
        original = plan.read_bytes()
        route = self.state.read_bytes()
        plan.write_bytes(b"scope changed\n")
        try:
            self.assert_success(self.gate("gate-2", "withdrawn approval",
                                          "--decision", "withdrawn", "--record-only"))
        finally:
            plan.write_bytes(original)
        self.assertEqual(self.state.read_bytes(), route)
        decisions = [event for event in self.events() if "gate_decision" in event]
        self.assertEqual([event["gate_decision"]["decision"] for event in decisions],
                         ["approved", "withdrawn"])
        self.assertEqual(decisions[0]["snapshot_id"], decisions[1]["snapshot_id"])
        code, message = self.gate("gate-3", "release after withdrawal", "--record-only")
        self.assertEqual(code, 1, message)
        self.assertIn("gate-2 must have a current approval", message)

    def test_m02_byte_limit_preserves_capacity_to_clear(self):
        self.assert_success(self.initialize())
        existing = sum(path.stat().st_size for path in self.journal.glob("[0-9]*.json"))
        with patch.object(journal, "MAX_JOURNAL", existing + 2 * journal.MAX_EVENT + 512):
            code, message = self.route("stage", "design")
            self.assertEqual(code, 1, message)
            self.assertIn("reserved for closing", message)
            self.assert_success(self.route("clear"))
        self.assertFalse(self.state.exists())
        self.assertEqual(self.events()[-2]["action"], "clear")

    def test_m02_sequence_limit_preserves_the_last_pair_for_clear(self):
        self.assert_success(self.initialize())
        with patch.object(journal, "MAX_SEQUENCE", 4, create=True):
            code, message = self.route("stage", "design")
            self.assertEqual(code, 1, message)
            self.assertIn("sequence", message)
            self.assert_success(self.route("clear"))
            code, message = self.initialize()
            self.assertEqual(code, 1, message)
            self.assertIn("sequence", message)

    def test_m03_same_head_on_different_branch_cannot_receive_approval(self):
        self.assert_success(self.initialize())
        head = self.git("rev-parse", "HEAD")
        self.git("switch", "-qc", "different-branch")
        self.assertEqual(self.git("rev-parse", "HEAD"), head)
        route = self.state.read_bytes()
        code, message = self.gate("gate-2", "approval for old branch")
        self.assertEqual(code, 1, message)
        self.assertIn("branch", message)
        self.assertEqual(self.state.read_bytes(), route)
        self.assertEqual(len(self.events()), 2)

    def test_m04_canonical_route_matrix(self):
        cases = [
            ("framework_change", "framework", "high", ["gate-2"]),
            ("new_feature", "high_risk", "high", ["gate-1", "gate-2"]),
            ("api_schema_change", "high_risk", "high", ["gate-1", "gate-2"]),
            ("bug_fix", "standard", "medium", ["checkpoint"]),
            ("bug_fix", "high_risk", "high", ["gate-2"]),
            ("config_data_change", "standard", "low", ["checkpoint"]),
            ("config_data_change", "high_risk", "high", ["gate-2"]),
            ("test_or_docs_only", "standard", "high", ["checkpoint"]),
        ]
        for work_type, tier, risk, gates in cases:
            with self.subTest(work_type=work_type, tier=tier, risk=risk):
                self.assert_success(self.initialize("--type", work_type, "--tier", tier,
                                                    "--requested-risk", risk))
                snapshot = self.events()[-2]["snapshot"]
                self.assertEqual(snapshot["required_prebuild_gates"], gates)
                self.assert_success(self.route("clear"))

    def test_m04_conflicts_do_not_create_route_or_evidence(self):
        for work_type, tier, risk in [
            ("framework_change", "framework", "medium"),
            ("new_feature", "standard", "high"),
            ("bug_fix", "standard", "high"),
            ("test_or_docs_only", "high_risk", "high"),
        ]:
            with self.subTest(work_type=work_type, tier=tier, risk=risk):
                code, message = self.initialize("--type", work_type, "--tier", tier,
                                                "--requested-risk", risk)
                self.assertEqual(code, 1, message)
                self.assertIn("route conflict", message)
                self.assertFalse(self.state.exists())
                self.assertEqual(self.events(), [])

    def test_m04_gate_two_requires_current_gate_one_for_new_feature(self):
        self.assert_success(self.initialize("--type", "new_feature", "--tier", "high_risk"))
        code, message = self.gate("gate-2", "too early")
        self.assertEqual(code, 1, message)
        self.assertIn("gate-1", message)
        self.assert_success(self.gate("gate-1", "scope approved", "--record-only"))
        self.assert_success(self.gate("gate-1", "scope withdrawn",
                                      "--decision", "withdrawn", "--record-only"))
        self.assertEqual(self.gate("gate-2", "still too early")[0], 1)
        self.assert_success(self.gate("gate-1", "scope approved again", "--record-only"))
        self.assert_success(self.gate("gate-2", "build approved"))
        self.assertEqual(json.loads(self.state.read_bytes())["stage"], "build")

    def assert_m05_upstream_reapproval_requires_fresh_downstream_decision(self, negative):
        self.assert_success(self.initialize("--type", "new_feature", "--tier", "high_risk"))
        self.assert_success(self.gate("gate-1", "original scope approval", "--record-only"))
        self.assert_success(self.gate("gate-2", "original build approval"))
        self.assert_success(self.gate("gate-1", "scope decision reversed", "--decision",
                                      negative, "--record-only"))
        self.assert_success(self.gate("gate-1", "new scope approval", "--record-only"))

        history = {path: path.read_bytes() for path in self.journal.glob("[0-9]*.json")}
        route = self.state.read_bytes()
        code, message = self.gate("gate-3", "release review", "--record-only")
        self.assertEqual(code, 1, message)
        self.assertIn("gate-2", message)
        self.assertEqual(self.state.read_bytes(), route)
        self.assertEqual({path: path.read_bytes() for path in self.journal.glob("[0-9]*.json")},
                         history)

        self.assert_success(self.gate("gate-2", "fresh build approval"))
        self.assert_success(self.gate("gate-3", "release review", "--record-only"))
        self.assertEqual({path: path.read_bytes() for path in history}, history)
        recorded = [(event["gate_decision"]["gate"], event["gate_decision"]["decision"])
                    for event in self.events() if "gate_decision" in event]
        self.assertEqual(recorded, [
            ("gate-1", "approved"), ("gate-2", "approved"), ("gate-1", negative),
            ("gate-1", "approved"), ("gate-2", "approved"), ("gate-3", "approved"),
        ])

    def test_m05_withdrawal_requires_fresh_gate_two_after_gate_one_reapproval(self):
        self.assert_m05_upstream_reapproval_requires_fresh_downstream_decision("withdrawn")

    def test_m05_denial_requires_fresh_gate_two_after_gate_one_reapproval(self):
        self.assert_m05_upstream_reapproval_requires_fresh_downstream_decision("denied")

    def test_m05_additional_approval_without_negative_decision_keeps_gate_two(self):
        self.assert_success(self.initialize("--type", "new_feature", "--tier", "high_risk"))
        self.assert_success(self.gate("gate-1", "scope approval", "--record-only"))
        self.assert_success(self.gate("gate-2", "build approval"))
        self.assert_success(self.gate("gate-1", "scope approval confirmed", "--record-only"))
        self.assert_success(self.gate("gate-3", "release approval", "--record-only"))
