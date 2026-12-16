import json
import unittest

import test_governance_evidence as fixtures


class JournalRecoveryTests(unittest.TestCase):
    setUp = fixtures.GovernanceEvidenceTests.setUp
    git = fixtures.GovernanceEvidenceTests.git
    route = fixtures.GovernanceEvidenceTests.route
    initialize = fixtures.GovernanceEvidenceTests.initialize
    assert_success = fixtures.GovernanceEvidenceTests.assert_success

    def events(self):
        return [json.loads(path.read_bytes()) for path in sorted(self.journal.glob("*.json"))]

    def test_events_link_across_stage_and_clear(self):
        self.assert_success(self.initialize())
        self.assert_success(self.route("stage", "design"))
        self.assert_success(self.route("clear"))
        events = self.events()
        self.assertEqual([event["phase"] for event in events], ["pending", "committed"] * 3)
        self.assertEqual([event["sequence"] for event in events], list(range(1, 7)))
        self.assertIsNone(events[0]["previous_hash"])
        for previous, current in zip(events, events[1:]):
            self.assertEqual(previous["event_hash"], current["previous_hash"])
        self.assertEqual(len({event["run_id"] for event in events}), 1)

    def test_duplicate_approval_does_not_append_or_mutate(self):
        self.assert_success(self.initialize())
        command = ("approve", "--gate", "gate-2", "--ref", "decision one")
        self.assert_success(self.route(*command))
        previous = self.events()
        state = self.state.read_bytes()
        code, output = self.route(*command)
        self.assertEqual(code, 1)
        self.assertIn("duplicate", output)
        self.assertEqual(self.events(), previous)
        self.assertEqual(self.state.read_bytes(), state)

    def test_incomplete_transaction_prevents_a_followup_gate(self):
        self.assert_success(self.initialize())
        (self.journal / "000002.json").unlink()
        state = self.state.read_bytes()
        code, output = self.route("approve", "--gate", "gate-2", "--ref", "decision one")
        self.assertEqual(code, 1)
        self.assertIn("uncommitted", output)
        self.assertEqual(self.state.read_bytes(), state)

    def test_lock_contention_leaves_route_and_events_unchanged(self):
        self.assert_success(self.initialize())
        (self.journal / ".lock").mkdir()
        state = self.state.read_bytes()
        previous = self.events()
        code, output = self.route("stage", "design")
        self.assertEqual(code, 1)
        self.assertIn("busy", output)
        self.assertEqual(self.state.read_bytes(), state)
        self.assertEqual(self.events(), previous)

    def test_withdrawal_record_keeps_historical_approval_and_route(self):
        self.assert_success(self.initialize())
        self.assert_success(self.route("approve", "--gate", "gate-2", "--ref", "approval"))
        state = self.state.read_bytes()
        self.assert_success(self.route("approve", "--gate", "gate-2", "--ref", "withdrawal",
                                       "--decision", "withdrawn", "--record-only"))
        self.assertEqual(self.state.read_bytes(), state)
        decisions = [event["gate_decision"]["decision"] for event in self.events()
                     if "gate_decision" in event]
        self.assertEqual(decisions, ["approved", "withdrawn"])
