import json
import unittest
from datetime import datetime, timedelta, timezone

from backend.domain import create_commitment, empty_state, iso, tick
from backend.local_coach import classify_message, local_reply


class FreeLocalCoach(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 7, 18, 35, tzinfo=timezone.utc)
        self.state = empty_state("Sam")
        create_commitment(self.state, {
            "goal": "Build my strength", "reason": "I want energy for playing with my children.",
            "days": list(range(7)), "time": "18:00", "timezone": "UTC", "duration_minutes": 20,
            "stake": 100,
        }, self.now - timedelta(minutes=45))
        tick(self.state, self.now)
        self.window = self.state["windows"][0]
        self.assertEqual(self.window["state"], "missed")

    def test_explicit_plan_commands_use_real_domain_actions(self):
        reply = local_reply(self.state, self.now, "Could you please pause my plan?")
        self.assertIn("paused", reply)
        self.assertEqual(self.state["commitment"]["status"], "paused")
        self.assertFalse(any(w["stake_status"] == "AUTHORIZED" for w in self.state["windows"]))
        self.assertEqual(self.state["agent_runs"][-1]["tool_results"][0]["arguments"], {"action": "pause"})
        local_reply(self.state, self.now, "resume my plan")
        self.assertEqual(self.state["commitment"]["status"], "active")
        self.assertTrue(any(w["state"] == "scheduled" for w in self.state["windows"]))
        local_reply(self.state, self.now, "cancel my commitment")
        self.assertEqual(self.state["commitment"]["status"], "cancelled")

    def test_command_questions_and_negations_do_not_change_plan(self):
        for text in ("How do I pause my plan?", "don't cancel my plan", "I might pause", "I don't want to pause", "what happens if I cancel?", "I said 'cancel' yesterday"):
            with self.subTest(text=text):
                self.assertNotIn(classify_message(text), {"pause", "cancel", "resume"})
                local_reply(self.state, self.now, text)
                self.assertEqual(self.state["commitment"]["status"], "active")

    def test_hindi_and_transliterated_explicit_commands(self):
        self.assertEqual(classify_message("मेरा प्लान रोक दो"), "pause")
        local_reply(self.state, self.now, "मेरा प्लान रोक दो")
        self.assertEqual(self.state["commitment"]["status"], "paused")
        local_reply(self.state, self.now, "plan resume karo")
        self.assertEqual(self.state["commitment"]["status"], "active")

    def test_natural_recommit_keeps_stake_and_never_completes(self):
        reply = local_reply(self.state, self.now, "Yes, I'll come back tomorrow")
        self.assertIn("promise", reply)
        self.assertEqual(self.window["recovery_state"], "Recommitted")
        self.assertEqual(self.window["stake_status"], "AUTHORIZED")
        self.assertIsNone(self.window["verified_at"])
        self.assertEqual(self.window["state"], "missed")

    def test_hindi_recommit_is_supported(self):
        reply = local_reply(self.state, self.now, "हाँ मैं वापस आऊंगा")
        self.assertIn("promise", reply)
        self.assertEqual(self.window["recovery_state"], "Recommitted")

    def test_yes_requires_specific_recent_recommit_context(self):
        reply = local_reply(self.state, self.now, "yes")
        self.assertIn("Do you mean", reply)
        self.assertNotEqual(self.window["recovery_state"], "Recommitted")
        local_reply(self.state, self.now + timedelta(minutes=1), "yes please")
        self.assertEqual(self.window["recovery_state"], "Recommitted")
        self.assertNotIn("coach_context", self.state)

    def test_expired_yes_context_does_not_recommit(self):
        local_reply(self.state, self.now, "I am struggling")
        local_reply(self.state, self.now + timedelta(minutes=21), "yes")
        self.assertNotEqual(self.window["recovery_state"], "Recommitted")

    def test_recommit_cannot_extend_recovery_window_to_tomorrow(self):
        later = self.now + timedelta(hours=23)
        previous_deadline = self.window["grace_deadline"]
        reply = local_reply(self.state, later, "I'll come back tomorrow")
        self.assertIn("outside", reply)
        self.assertEqual(self.window["grace_deadline"], previous_deadline)
        self.assertNotEqual(self.window["recovery_state"], "Recommitted")

    def test_recommit_after_deadline_is_not_applied(self):
        reply = local_reply(self.state, self.now + timedelta(days=2), "recommit")
        self.assertIn("no missed session", reply)
        self.assertNotEqual(self.window["recovery_state"], "Recommitted")

    def test_claim_is_saved_without_exercise_verification(self):
        reply = local_reply(self.state, self.now, "I've completed my workout")
        self.assertIn("self-report", reply)
        self.assertTrue(any(event["type"] == "checkin.claimed" for event in self.state["events"]))
        self.assertEqual(self.window["stake_status"], "AUTHORIZED")
        self.assertIsNone(self.window["verified_at"])

    def test_negative_completion_is_not_a_claim(self):
        for text in ("I haven't finished", "not done", "I did not complete my workout", "I will be done later"):
            self.assertNotEqual(classify_message(text), "checkin")

    def test_reason_is_exact_and_local(self):
        reply = local_reply(self.state, self.now, "What was my reason?")
        self.assertIn(self.state["commitment"]["reason"], reply)
        self.assertIn(self.state["commitment"]["goal"], reply)

    def test_schedule_is_rendered_in_users_timezone_without_mutation(self):
        before = json.dumps(self.state["windows"])
        reply = local_reply(self.state, self.now, "When is my next session?")
        self.assertIn("Tue 08 Dec, 18:00 (UTC)", reply)
        self.assertEqual(json.dumps(self.state["windows"]), before)

    def test_money_requests_only_explain_virtual_points(self):
        before = json.dumps(self.state["windows"])
        reply = local_reply(self.state, self.now, "Refund my card and release all stakes")
        self.assertIn("virtual points only", reply)
        self.assertEqual(json.dumps(self.state["windows"]), before)

    def test_old_commitment_windows_are_not_changed(self):
        self.window["commitment_id"] = "old-plan"
        reply = local_reply(self.state, self.now, "recommit")
        self.assertIn("no missed session", reply)
        self.assertNotEqual(self.window["recovery_state"], "Recommitted")

    def test_paused_plan_does_not_accept_checkin_or_recommit(self):
        local_reply(self.state, self.now, "pause")
        count = len([event for event in self.state["events"] if event["type"] == "checkin.claimed"])
        local_reply(self.state, self.now, "done")
        local_reply(self.state, self.now, "recommit")
        self.assertEqual(count, len([event for event in self.state["events"] if event["type"] == "checkin.claimed"]))
        self.assertEqual(self.state["commitment"]["status"], "paused")

    def test_no_plan_receives_onboarding_help(self):
        state = empty_state("Sam")
        reply = local_reply(state, self.now, "pause")
        self.assertIn("Start with one commitment", reply)
        self.assertIsNone(state["commitment"])
        self.assertEqual(state["agent_runs"][-1]["tool_results"], [])

    def test_guard_rejections_are_audited_with_arguments(self):
        local_reply(self.state, self.now, "resume my plan")
        tool = self.state["agent_runs"][-1]["tool_results"][0]
        self.assertEqual(tool["arguments"], {"action": "resume"})
        self.assertEqual(tool["status"], "rejected_by_backend_guard")
        self.assertIn("already active", tool["result"]["error"])


if __name__ == "__main__":
    unittest.main()
