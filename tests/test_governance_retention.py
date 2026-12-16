from datetime import datetime, timedelta, timezone
import json
from unittest import mock

import test_governance_evidence as fixtures
from sdlc_guard import governance_journal as journal, trace
import unittest


class JournalRetentionTests(unittest.TestCase):
    setUp = fixtures.GovernanceEvidenceTests.setUp
    git = fixtures.GovernanceEvidenceTests.git
    route = fixtures.GovernanceEvidenceTests.route
    initialize = fixtures.GovernanceEvidenceTests.initialize
    assert_success = fixtures.GovernanceEvidenceTests.assert_success
    now = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)
    cutoff = now - timedelta(days=30)
    old = cutoff - timedelta(seconds=1)

    def events(self):
        return sorted(self.journal.glob("[0-9]*.json"))

    def run_at(self, instant, *, close=True):
        with mock.patch.object(journal, "datetime", wraps=datetime) as clock:
            clock.now.side_effect = lambda tz: instant.astimezone(tz)
            self.assert_success(self.initialize())
            if close:
                self.assert_success(self.route("clear"))

    def test_removes_expired_prefix_without_rewriting_retained_events(self):
        self.run_at(self.old)
        self.run_at(self.cutoff)
        retained = {path: path.read_bytes() for path in self.events()[4:]}
        self.assertEqual(journal.cleanup(self.root, 30, now=self.now), 4)
        self.assertEqual({path: path.read_bytes() for path in self.events()}, retained)
        self.assert_success(self.initialize())

    def test_old_active_run_and_its_route_are_preserved(self):
        self.run_at(self.old, close=False)
        state = self.state.read_bytes()
        self.assertEqual(journal.cleanup(self.root, 30, now=self.now), 0)
        self.assertEqual(len(self.events()), 2)
        self.assertEqual(self.state.read_bytes(), state)

    def test_new_run_after_full_expiration_continues_sequence_and_checkout(self):
        self.run_at(self.old)
        initial = json.loads(self.events()[0].read_bytes())
        self.assertEqual(journal.cleanup(self.root, 30, now=self.now), 4)
        self.assertEqual(self.events(), [])
        self.assert_success(self.initialize())
        resumed = json.loads(self.events()[0].read_bytes())
        self.assertEqual(resumed["sequence"], 5)
        self.assertEqual(resumed["checkout_id"], initial["checkout_id"])

    def test_interrupted_cleanup_can_resume_without_dropping_live_evidence(self):
        self.run_at(self.old)
        self.run_at(self.now, close=False)
        expired = self.events()[0]
        old_bytes = expired.read_bytes()
        self.assertEqual(journal.cleanup(self.root, 30, now=self.now), 4)
        expired.write_bytes(old_bytes)
        self.assert_success(self.route("stage", "design"))
        self.assertEqual(journal.cleanup(self.root, 30, now=self.now), 1)
        self.assertEqual(len(self.events()), 4)

    def test_corrupt_or_locked_journal_leaves_existing_events_untouched(self):
        self.run_at(self.old)
        (self.journal / ".lock").mkdir()
        with self.assertRaisesRegex(ValueError, "busy"):
            journal.cleanup(self.root, 30, now=self.now)
        (self.journal / ".lock").rmdir()
        self.events()[-1].write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "hash chain"):
            journal.cleanup(self.root, 30, now=self.now)
        self.assertEqual(len(self.events()), 4)

    def test_maintenance_uses_effective_trace_retention_without_changing_return_keys(self):
        self.run_at(self.old)
        with mock.patch.object(journal, "datetime", wraps=datetime) as clock:
            clock.now.side_effect = lambda tz: self.now.astimezone(tz)
            result = trace.maintenance(self.root, {"SDLC_TRACE_RETENTION_DAYS": "30"})
        self.assertEqual(set(result), {"traces_removed", "state_removed"})
        self.assertEqual(self.events(), [])

    def test_recent_event_prevents_pruning_even_if_close_timestamp_is_old(self):
        self.run_at(self.now, close=False)
        with mock.patch.object(journal, "datetime", wraps=datetime) as clock:
            clock.now.side_effect = lambda tz: self.old.astimezone(tz)
            self.assert_success(self.route("clear"))
        self.assertEqual(journal.cleanup(self.root, 30, now=self.now), 0)
        self.assertEqual(len(self.events()), 4)

    def test_maintenance_leaves_locked_journal_for_a_later_session(self):
        self.run_at(self.old)
        (self.journal / ".lock").mkdir()
        with mock.patch.object(journal, "datetime", wraps=datetime) as clock:
            clock.now.side_effect = lambda tz: self.now.astimezone(tz)
            trace.maintenance(self.root, {})
        self.assertEqual(len(self.events()), 4)
        self.assertTrue((self.journal / ".lock").is_dir())
