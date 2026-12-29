import copy
from datetime import datetime, timedelta, timezone
import unittest

from backend.domain import DomainError, create_commitment, empty_state
from backend.outcomes import apply_review_outcome


NOW = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)


class ReviewedOutcomes(unittest.TestCase):
    def setUp(self):
        self.state = empty_state("Tester")
        create_commitment(self.state, {"goal": "Strength training", "reason": "Keep my body moving regularly.",
                                      "days": [0, 2], "time": "18:00", "timezone": "Asia/Kolkata",
                                      "duration_minutes": 20, "stake": 100}, NOW)
        self.window = self.state["windows"][0]

    def test_review_note_does_not_change_state_or_points(self):
        before = copy.deepcopy(self.state)
        result = apply_review_outcome(self.state, self.window["id"], "note_only", NOW)
        self.assertEqual(self.state, before)
        self.assertEqual(result["before"], result["after"])
        self.assertEqual(result["virtual_points_waived"], 0)

    def test_waiver_closes_held_stake_without_verifying_workout(self):
        result = apply_review_outcome(self.state, self.window["id"], "waive_virtual_stake", NOW)
        self.assertEqual(self.window["state"], "cancelled")
        self.assertEqual(self.window["stake_status"], "CANCELLED")
        self.assertEqual(self.window["recovery_state"], "WaivedByReview")
        self.assertIsNone(self.window["verified_at"])
        self.assertIsNone(self.window["verification"])
        self.assertFalse(self.window["recovered"])
        self.assertFalse(result["physical_activity_verified"])
        self.assertEqual(result["virtual_points_waived"], 100)
        self.assertEqual(self.state["windows"][1]["stake_status"], "AUTHORIZED")

    def test_forfeiture_is_reversed_and_original_outcome_is_in_audit(self):
        self.window.update(state="missed", recovery_state="StakeForfeited", stake_status="CAPTURED")
        result = apply_review_outcome(self.state, self.window["id"], "waive_virtual_stake", NOW)
        self.assertEqual(result["before"]["stake_status"], "CAPTURED")
        self.assertEqual(result["after"]["stake_status"], "CANCELLED")
        self.assertEqual(self.window["review_correction"]["before"], result["before"])
        self.assertEqual(self.state["events"][-1]["correction"]["after"], result["after"])
        self.assertEqual(self.state["agent_runs"][-1]["action"], "waive_virtual_stake")
        self.assertFalse(self.window["recovered"])

    def test_completed_cancelled_released_or_invalid_stakes_are_rejected_unchanged(self):
        for changes in ({"state": "completed"}, {"state": "cancelled"}, {"stake_status": "CANCELLED"},
                        {"stake_status": "CREATED"}, {"verified_at": NOW.isoformat()}, {"stake": True},
                        {"stake": -1}, {"stake": 1001}):
            with self.subTest(changes=changes):
                state = copy.deepcopy(self.state)
                state["windows"][0].update(changes)
                before = copy.deepcopy(state)
                with self.assertRaises(DomainError):
                    apply_review_outcome(state, self.window["id"], "waive_virtual_stake", NOW)
                self.assertEqual(state, before)

    def test_repeating_waiver_cannot_restore_points_twice(self):
        apply_review_outcome(self.state, self.window["id"], "waive_virtual_stake", NOW)
        before = copy.deepcopy(self.state)
        with self.assertRaises(DomainError):
            apply_review_outcome(self.state, self.window["id"], "waive_virtual_stake", NOW + timedelta(minutes=1))
        self.assertEqual(self.state, before)

    def test_foreign_window_and_unknown_action_are_rejected(self):
        before = copy.deepcopy(self.state)
        for window_id, outcome in (("foreign", "waive_virtual_stake"), (self.window["id"], "verify_workout")):
            with self.assertRaises(DomainError):
                apply_review_outcome(self.state, window_id, outcome, NOW)
        self.assertEqual(self.state, before)


if __name__ == "__main__":
    unittest.main()
