import copy
import unittest

from backend.domain import empty_state
from backend.insights import summarize


def window(status, **extra):
    return {"state": status, "stake": 100, "stake_status": "AUTHORIZED", "recovered": False,
            "verified_at": None, "closes_at": "2026-12-07T12:00:00+00:00", **extra}


class AccountInsights(unittest.TestCase):
    def test_empty_account_has_counts_but_no_invented_rates(self):
        result = summarize(empty_state("Tester"))
        self.assertEqual(result["total_sessions"], 0)
        self.assertEqual(result["voice_offered"], 0)
        self.assertIsNone(result["completion_rate"])
        self.assertIsNone(result["recovery_rate"])
        self.assertIsNone(result["median_recovery_minutes"])

    def test_future_open_and_waived_windows_do_not_dilute_due_rates(self):
        state = empty_state("Tester")
        state["windows"] = [window("scheduled"), window("open"),
                            window("completed", verified_at="2026-12-07T11:59:00+00:00", stake_status="CANCELLED"),
                            window("missed"), window("cancelled", stake_status="CANCELLED", recovery_state="WaivedByReview")]
        result = summarize(state)
        self.assertEqual(result["eligible_due_sessions"], 2)
        self.assertEqual(result["completion_rate"], 50)
        self.assertEqual(result["waived_sessions"], 1)
        self.assertEqual(result["completed_sessions"], 1)
        self.assertEqual(result["virtual_points_released"], 100)
        self.assertEqual(result["virtual_points_waived"], 100)

    def test_recovery_rate_and_median_use_recorded_delay_after_window_close(self):
        state = empty_state("Tester")
        state["windows"] = [window("completed", recovered=True, verified_at=f"2026-12-07T{hour}:00:00+00:00", stake_status="CANCELLED")
                            for hour in (13, 15)] + [window("missed", stake_status="CAPTURED")]
        result = summarize(state)
        self.assertEqual(result["recovered_sessions"], 2)
        self.assertEqual(result["recovery_opportunities"], 3)
        self.assertEqual(result["recovery_rate"], 66.7)
        self.assertEqual(result["median_recovery_minutes"], 120)
        self.assertEqual(result["virtual_points_forfeited"], 100)

    def test_missing_or_invalid_completion_times_never_invent_recovery_speed(self):
        state = empty_state("Tester")
        state["windows"] = [window("completed", recovered=True, verified_at=value) for value in
                            (None, "broken", "2026-12-07T11:00:00+00:00", "2026-12-07T13:00:00")]
        result = summarize(state)
        self.assertEqual(result["recovered_sessions"], 0)
        self.assertIsNone(result["median_recovery_minutes"])

    def test_listening_counts_acknowledgements_and_leaves_input_unchanged(self):
        state = empty_state("Tester")
        state["interventions"] = [{"played_at": None}, {"played_at": "2026-12-07T12:00:00+00:00"}]
        before = copy.deepcopy(state)
        result = summarize(state)
        self.assertEqual(result["voice_offered"], 2)
        self.assertEqual(result["voice_listened"], 1)
        self.assertIn("acknowledgement", result["evidence_note"])
        self.assertEqual(state, before)


if __name__ == "__main__":
    unittest.main()
