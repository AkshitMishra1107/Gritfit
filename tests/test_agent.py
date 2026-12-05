import unittest
import json
import tempfile
import os
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch
from backend.agent import GuardedTools, model_reply, process_agent_event
from backend.domain import DomainError, empty_state, event, seed_demo
from backend.store import Store


class ToolAuthority(unittest.TestCase):
    def setUp(self):
        self.s=seed_demo();self.now=datetime(2026,12,7,12,35,tzinfo=timezone.utc)
        self.tools=GuardedTools(self.s,self.now)

    def test_agent_cannot_release_unverified_stake(self):
        with self.assertRaises(DomainError):
            self.tools.execute('release_stake',{'window_id':self.s['windows'][0]['id']})

    def test_agent_cannot_capture_before_grace(self):
        with self.assertRaises(DomainError):
            self.tools.execute('capture_stake',{'window_id':self.s['windows'][0]['id'],'amount_paise':99999})

    def test_agent_cannot_put_new_words_in_users_voice(self):
        with self.assertRaises(DomainError):
            self.tools.execute('start_voice_call',{'window_id':self.s['windows'][0]['id'],'cloned_text':'Something you never said'})

    def test_read_state_does_not_reveal_contact_details(self):
        self.s['external_phone']='+911111111111'
        self.assertNotIn('external_phone',self.tools.execute('get_state',{}))

    def test_claude_requires_separate_ai_consent(self):
        self.s["external_opt_in"] = True
        env = {"ANTHROPIC_API_KEY": "private-test", "ANTHROPIC_MODEL": "model-test",
               "GRITFIT_ENABLE_EXTERNAL": "true"}
        with patch.dict(os.environ, env), patch("backend.agent.Claude.run", return_value="A safe response.") as run:
            self.assertIsNone(model_reply(self.s, self.now, "Help me."))
            run.assert_not_called()
            self.s["ai_consent"] = True
            self.assertEqual(model_reply(self.s, self.now, "Help me."), "A safe response.")
            run.assert_called_once()

    def test_model_message_tool_is_explicitly_in_app_only(self):
        result=self.tools.execute('save_in_app_message',{'text':'A small step is enough.'})
        self.assertEqual(result['status'],'saved_in_app')
        self.assertEqual(result['external_delivery'],'not_requested')
        self.assertFalse(self.s['messages'][-1]['external_eligible'])

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(DomainError):self.tools.execute('transfer_money',{})

    def test_voice_intent_is_rejected_after_pause(self):
        from backend.domain import act
        w=self.s['windows'][0];w.update(state='missed',recovery_state='VoiceIntervention')
        act(self.s,'pause',{},self.now)
        with self.assertRaises(DomainError):
            self.tools.execute('start_voice_call',{'window_id':w['id'],'cloned_text':self.s['commitment']['reason']})


class EventAgent(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "agent.sqlite")
        self.state = empty_state("Test")
        self.state["commitment"] = {"goal": "Move more", "reason": "I want to feel strong.", "status": "active",
                                    "voice_consent": False, "timezone": "UTC"}
        self.now = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)
        self.trigger = event(self.state, "window.opened", "Your session window is open." * 100, self.now)
        with self.store.connect() as db:
            db.execute("INSERT INTO users(id,email,password_hash,state,created_at,demo) VALUES(?,?,?,?,?,0)",
                       ("agent-user", "agent@example.test", "hash", json.dumps(self.state), 1.0))

    def tearDown(self):
        self.tmp.cleanup()

    def test_event_run_is_persisted_with_bounded_snapshot_and_safe_fallback(self):
        result = process_agent_event(self.store, "agent-user", self.trigger["id"], now=self.now)
        self.assertIn("session window is open", result.lower())
        with self.store.connect() as db:
            state = json.loads(db.execute("SELECT state FROM users WHERE id='agent-user'").fetchone()["state"])
        runs = [run for run in state["agent_runs"] if run.get("event_id") == self.trigger["id"]]
        self.assertEqual(len(runs), 1)
        self.assertLessEqual(len(json.dumps(runs[0]["input_snapshot"])), 2048)
        self.assertTrue(runs[0]["result_summary"])
        self.assertEqual(runs[0]["tool_results"], [])

    def test_reprocessing_same_event_is_idempotent(self):
        first = process_agent_event(self.store, "agent-user", self.trigger["id"], now=self.now)
        second = process_agent_event(self.store, "agent-user", self.trigger["id"], now=self.now)
        self.assertEqual(first, second)
        with self.store.connect() as db:
            state = json.loads(db.execute("SELECT state FROM users WHERE id='agent-user'").fetchone()["state"])
        self.assertEqual(sum(run.get("event_id") == self.trigger["id"] for run in state["agent_runs"]), 1)

    def test_event_audit_does_not_label_claude_without_ai_consent(self):
        self.state["external_opt_in"] = True
        self.state["external_consented_at"] = self.now.isoformat()
        self.state["ai_consent"] = False
        with self.store.connect() as db:
            db.execute("UPDATE users SET state=? WHERE id='agent-user'", (json.dumps(self.state),))
        env = {"ANTHROPIC_API_KEY": "private-test", "ANTHROPIC_MODEL": "model-test",
               "GRITFIT_ENABLE_EXTERNAL": "true"}
        with patch.dict(os.environ, env), patch("backend.agent.model_reply", return_value="A safe response."):
            process_agent_event(self.store, "agent-user", self.trigger["id"], now=self.now)
        with self.store.connect() as db:
            saved = json.loads(db.execute("SELECT state FROM users WHERE id='agent-user'").fetchone()["state"])
        run = next(run for run in saved["agent_runs"] if run.get("event_id") == self.trigger["id"])
        self.assertEqual(run["engine"], "model")


if __name__=='__main__':unittest.main()
