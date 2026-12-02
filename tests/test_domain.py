import copy
import unittest
from datetime import datetime, timedelta, timezone

from backend.domain import DomainError, act, create_commitment, empty_state, tick


NOW = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)


class RecoveryRules(unittest.TestCase):
    def setUp(self):
        self.state = empty_state("Akshit")
        create_commitment(self.state, {
            "goal": "Strength training", "reason": "I want to feel like myself again.",
            "days": [0, 2, 4], "time": "18:00", "timezone": "Asia/Kolkata",
            "duration_minutes": 20, "stake": 100, "voice_consent": True,
            "usage_consent": True, "distraction_threshold_percent": 60,
        }, NOW)
        self.window = self.state["windows"][0]
        self.close = datetime.fromisoformat(self.window["closes_at"])

    def missed(self):
        tick(self.state, self.close + timedelta(seconds=1))
        return self.window["id"]

    def signal(self, complete=True, **extra):
        return {"window_id": self.window["id"], "minutes": 15,
                "coverage_complete": complete, **extra}

    def test_one_miss_only_nudges_and_keeps_points_held(self):
        self.missed()
        self.assertEqual(self.window["recovery_state"], "SoftNudge")
        self.assertEqual(self.window["stake_status"], "AUTHORIZED")

    def test_partial_signal_never_escalates(self):
        self.missed()
        act(self.state, "usage", self.signal(False), self.close + timedelta(minutes=1), trusted=True)
        self.assertEqual(len(self.state["interventions"]), 0)

    def test_manual_signal_cannot_claim_trusted_coverage(self):
        self.missed()
        act(self.state, "usage", self.signal(), self.close + timedelta(minutes=1))
        self.assertFalse(self.state["usage"][-1]["coverage_complete"])
        self.assertEqual(len(self.state["interventions"]), 0)

    def test_distraction_threshold_is_configurable_per_commitment(self):
        self.assertEqual(self.state["commitment"]["distraction_threshold_percent"], 60)
        self.assertEqual(self.state["commitment"]["distraction_threshold_ratio"], 0.6)

    def test_distraction_threshold_defaults_to_fifty_percent(self):
        state = empty_state("Test")
        create_commitment(state, {
            "goal": "A different goal", "reason": "I want to feel better every day.",
            "days": [0], "time": "18:00", "timezone": "Asia/Kolkata",
            "duration_minutes": 20,
        }, NOW)
        self.assertEqual(state["commitment"]["distraction_threshold_percent"], 50)
        self.assertEqual(state["commitment"]["distraction_threshold_ratio"], 0.5)

    def test_distraction_ratio_uses_the_commitment_threshold(self):
        self.missed()
        act(self.state, "usage", self.signal(minutes=11), self.close + timedelta(minutes=1), trusted=True)
        self.assertEqual(self.window["recovery_state"], "SoftNudge")
        act(self.state, "usage", self.signal(minutes=13), self.close + timedelta(minutes=2), trusted=True)
        self.assertEqual(self.window["recovery_state"], "VoiceIntervention")

    def test_distraction_threshold_rejects_values_outside_ten_to_hundred(self):
        for threshold in (9, 101, True, 50.5):
            with self.subTest(threshold=threshold):
                state = empty_state("Test")
                with self.assertRaises(DomainError):
                    create_commitment(state, {
                        "goal": "Strength training", "reason": "I want to feel like myself again.",
                        "days": [0], "time": "18:00", "timezone": "Asia/Kolkata",
                        "distraction_threshold_percent": threshold,
                    }, NOW)

    def test_complete_matching_signal_escalates_with_consent(self):
        self.missed()
        act(self.state, "usage", self.signal(), self.close + timedelta(minutes=1), trusted=True)
        self.assertEqual(self.window["recovery_state"], "VoiceIntervention")
        self.assertEqual(self.state["interventions"][0]["reason"], "I want to feel like myself again.")

    def test_impossible_duration_is_rejected(self):
        self.missed()
        with self.assertRaises(DomainError):
            act(self.state, "usage", self.signal(minutes=21), self.close, trusted=True)

    def test_foreign_window_is_rejected(self):
        with self.assertRaises(DomainError):
            act(self.state, "checkin", {"window_id": "someone-elses-window"}, NOW)

    def test_self_report_does_not_release_points(self):
        act(self.state, "checkin", {"window_id": self.window["id"], "verified": True}, NOW)
        self.assertEqual(self.window["stake_status"], "AUTHORIZED")
        self.assertNotEqual(self.window["state"], "completed")

    def test_timer_cannot_be_fast_forwarded_by_client(self):
        start = datetime.fromisoformat(self.window["opens_at"])
        act(self.state, "start", {"window_id": self.window["id"]}, start)
        with self.assertRaises(DomainError):
            act(self.state, "finish", {"window_id": self.window["id"], "elapsed": 99999}, start + timedelta(seconds=1))

    def test_server_timed_completion_releases_only_its_stake(self):
        start = datetime.fromisoformat(self.window["opens_at"])
        act(self.state, "start", {"window_id": self.window["id"]}, start)
        act(self.state, "finish", {"window_id": self.window["id"]}, start + timedelta(minutes=20))
        self.assertEqual(self.window["state"], "completed")
        self.assertEqual(self.window["stake_status"], "CANCELLED")
        self.assertEqual(self.state["windows"][1]["stake_status"], "AUTHORIZED")

    def test_recommit_is_not_verified_completion(self):
        self.missed()
        act(self.state, "recommit", {"window_id": self.window["id"]}, self.close)
        self.assertEqual(self.window["recovery_state"], "Recommitted")
        self.assertEqual(self.window["stake_status"], "AUTHORIZED")

    def test_capture_before_grace_is_rejected(self):
        self.missed()
        with self.assertRaises(DomainError):
            act(self.state, "capture", {"window_id": self.window["id"]}, self.close)

    def test_capture_requires_distinct_channels_and_retries(self):
        self.missed()
        self.window["recovery_state"] = "NoResponse"
        self.window["attempts"] = [{"channel": "in_app"}] * 3
        with self.assertRaises(DomainError):
            act(self.state, "capture", {"window_id": self.window["id"]}, self.close + timedelta(days=2))

    def test_no_virtual_forfeit_without_actual_reminder_playback(self):
        self.missed()
        tick(self.state, self.close + timedelta(days=3))
        self.assertNotEqual(self.window["stake_status"], "CAPTURED")

    def test_voice_replay_is_not_an_outbound_recovery_attempt(self):
        self.missed()
        intervention_at = self.close + timedelta(minutes=1)
        act(self.state, "usage", self.signal(), intervention_at, trusted=True)
        self.state["voice_available"] = True
        before = list(self.window["attempts"])
        act(self.state, "played", {"window_id": self.window["id"]}, intervention_at)
        self.assertEqual(self.window["attempts"], before)

        tick(self.state, self.close + timedelta(hours=2))
        tick(self.state, self.close + timedelta(hours=3))
        tick(self.state, datetime.fromisoformat(self.window["grace_deadline"]) + timedelta(seconds=1))
        self.assertNotEqual(self.window["stake_status"], "CAPTURED")

    def test_verified_recovery_within_grace_releases_points(self):
        self.missed()
        self.state['demo']=True
        act(self.state, "verify_demo", {"window_id": self.window["id"]}, self.close + timedelta(hours=1), trusted=True)
        self.assertEqual(self.window["stake_status"], "CANCELLED")
        self.assertTrue(self.window["recovered"])

    def test_forged_verified_event_rejected(self):
        with self.assertRaises(DomainError):
            act(self.state, "verify_demo", {"window_id": self.window["id"]}, NOW)

    def test_quiet_hours_defer_voice_intervention(self):
        self.missed()
        quiet = self.close.replace(hour=17, minute=0)  # 22:30 IST
        act(self.state, "usage", self.signal(), quiet, trusted=True)
        self.assertEqual(len(self.state["interventions"]), 0)
        self.assertEqual(self.window["recovery_state"], "Escalate")

    def test_voice_opt_out_prevents_voice_intervention(self):
        self.state["commitment"]["voice_consent"] = False
        self.missed()
        act(self.state, "usage", self.signal(), self.close, trusted=True)
        self.assertEqual(len(self.state["interventions"]), 0)

    def test_repeated_tick_does_not_duplicate_nudges(self):
        self.missed()
        before = len(self.state["messages"])
        tick(self.state, self.close + timedelta(seconds=1))
        self.assertEqual(len(self.state["messages"]), before)

    def test_pause_cancels_outstanding_stakes(self):
        act(self.state, "pause", {}, NOW)
        self.assertTrue(all(w["stake_status"] == "CANCELLED" for w in self.state["windows"]))

    def test_resume_reinstates_future_dates_with_new_stakes(self):
        old_ids={w['id'] for w in self.state['windows']}
        act(self.state,'pause',{},NOW)
        act(self.state,'resume',{},NOW)
        future=[w for w in self.state['windows'] if w['state']=='scheduled']
        self.assertGreater(len(future),0)
        self.assertTrue(all(w['id'] not in old_ids for w in future))

    def test_demo_verification_requires_demo_account(self):
        with self.assertRaises(DomainError):
            act(self.state,'verify_demo',{'window_id':self.window['id']},self.close,trusted=True)

    def test_stake_cap_and_duplicate_commitment_enforced(self):
        payload = copy.deepcopy(self.state["commitment"])
        with self.assertRaises(DomainError):
            create_commitment(self.state, payload, NOW)
        payload["stake"] = 1001
        with self.assertRaises(DomainError):
            create_commitment(empty_state("A"), payload, NOW)

    def test_recovery_grace_is_24_elapsed_hours_across_dst(self):
        s=empty_state('A')
        create_commitment(s,{'goal':'Evening movement','reason':'I want to feel more energy.','days':[5], 'time':'20:00','timezone':'Europe/Berlin','duration_minutes':20,'stake':100},datetime(2027,3,27,12,tzinfo=timezone.utc))
        w=s['windows'][0]
        self.assertEqual((datetime.fromisoformat(w['grace_deadline'])-datetime.fromisoformat(w['closes_at'])).total_seconds(),86400)


if __name__ == "__main__":
    unittest.main()
