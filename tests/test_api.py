import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from fastapi.testclient import TestClient
from backend.app import create_app


class ApiSecurity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app(Path(self.tmp.name) / "test.sqlite")
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def demo(self, client=None):
        client = client or self.client
        r = client.post("/api/auth/demo")
        self.assertEqual(r.status_code, 200)
        self.csrf = r.json()["csrf"]
        return r.json()

    def post(self, path, data=None):
        return self.client.post(path, json=data or {}, headers={"X-CSRF-Token": self.csrf})

    def test_private_routes_require_login(self):
        self.assertEqual(self.client.get("/api/state").status_code, 401)

    def test_demo_is_isolated_and_persists_in_database(self):
        first = self.demo()["state"]
        second = TestClient(self.app)
        other = self.demo(second)["state"]
        self.assertNotEqual(first["windows"][0]["id"], other["windows"][0]["id"])
        self.assertEqual(self.client.get("/api/state").json()["state"]["commitment"]["goal"], "Show up for strength training")
        second.close()

    def test_mutation_requires_csrf(self):
        self.demo()
        self.assertEqual(self.client.post("/api/actions", json={"action": "pause"}).status_code, 403)

    def test_register_login_and_wrong_password(self):
        data = {"name": "Tester", "email": "test@example.com", "password": "a-good-password"}
        self.assertEqual(self.client.post("/api/auth/register", json=data).status_code, 200)
        self.client.cookies.clear()
        self.assertEqual(self.client.post("/api/auth/login", json={**data, "password": "wrong-password"}).status_code, 401)
        self.assertEqual(self.client.post("/api/auth/login", json=data).status_code, 200)
        self.assertIsNone(self.client.get("/api/state").json()["state"]["commitment"])

    def test_duplicate_email_returns_validation_error(self):
        data = {"name": "Tester", "email": "test@example.com", "password": "a-good-password"}
        self.client.post("/api/auth/register", json=data)
        self.assertEqual(self.client.post("/api/auth/register", json=data).status_code, 409)

    def test_cross_origin_auth_is_blocked(self):
        self.assertEqual(self.client.post("/api/auth/demo", headers={"Origin": "https://evil.example"}).status_code, 403)

    def test_cross_account_window_is_inaccessible(self):
        first = self.demo()["state"]
        other = TestClient(self.app)
        data = self.demo(other)
        r = other.post("/api/actions", json={"action": "checkin", "window_id": first["windows"][0]["id"]}, headers={"X-CSRF-Token": data["csrf"]})
        self.assertEqual(r.status_code, 400)
        other.close()

    def test_browser_cannot_send_privileged_verification(self):
        s = self.demo()["state"]
        r = self.post("/api/actions", {"action": "verify_demo", "window_id": s["windows"][0]["id"]})
        self.assertEqual(r.status_code, 400)

    def test_scenario_replays_partial_complete_recommit_and_recovery(self):
        self.demo()
        for step in ["miss", "partial", "complete", "recommit", "recover"]:
            r = self.post("/api/lab", {"step": step})
            self.assertEqual(r.status_code, 200, r.text)
        state = r.json()["state"]
        self.assertEqual(state["windows"][0]["stake_status"], "CANCELLED")
        self.assertTrue(state["windows"][0]["recovered"])
        self.assertTrue(any(x["action"] == "offer_voice_reminder" for x in state["agent_runs"]))

    def test_personal_account_cannot_use_scenario_lab(self):
        data = self.client.post("/api/auth/register", json={"name": "Tester", "email": "test@example.com", "password": "a-good-password"}).json()
        self.csrf = data["csrf"]
        self.assertEqual(self.post("/api/lab", {"step": "miss"}).status_code, 403)

    def test_delete_removes_account_and_session(self):
        self.demo()
        self.assertEqual(self.client.delete("/api/account", headers={"X-CSRF-Token": self.csrf}).status_code, 200)
        self.assertEqual(self.client.get("/api/state").status_code, 401)

    def test_export_includes_rules_and_records(self):
        self.demo()
        r = self.client.get("/api/export")
        self.assertEqual(r.status_code, 200)
        self.assertIn("events", r.json()["state"])
        self.assertNotIn("password_hash", r.text)

    def test_logout_invalidates_session(self):
        self.demo()
        self.assertEqual(self.post("/api/auth/logout").status_code, 200)
        self.assertEqual(self.client.get("/api/state").status_code, 401)

    def test_server_restart_keeps_account(self):
        self.demo()
        restarted = TestClient(create_app(Path(self.tmp.name) / "test.sqlite"))
        restarted.cookies.update(self.client.cookies)
        self.assertEqual(restarted.get("/api/state").status_code, 200)
        restarted.close()

    def test_integrations_status_is_available_without_secret_values(self):
        self.demo()
        response=self.client.get('/api/integrations')
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.json()['free_only'])
        self.assertEqual([p['id'] for p in response.json()['providers']],['ollama'])

    def test_unconfigured_webhooks_reject_without_mutation(self):
        self.assertEqual(self.client.post('/webhooks/whatsapp',content=b'{}').status_code,401)
        self.assertEqual(self.client.post('/webhooks/twilio',content=b'').status_code,401)

    def test_voice_opt_out_removes_clone_and_temporary_call_media(self):
        r=self.demo();user_id=r['user']['id']
        with self.app.state.store.connect() as db:
            db.execute('INSERT INTO voice_profiles VALUES (?, ?, ?, ?)',(user_id,'{}',b'old-voice','reason'))
            db.execute('INSERT INTO call_media VALUES (?, ?, ?, ?)',('test-media',user_id,9999999999,r['state']['windows'][0]['id']))
        self.assertEqual(self.post('/api/settings',{'voice_consent':False}).status_code,200)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM voice_profiles').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT count(*) FROM call_media').fetchone()[0],0)

    def test_call_recording_consent_is_separate_and_defaults_off(self):
        result = self.demo()
        state = result['state']
        self.assertFalse(state['call_recording_consent'])
        recording_sid = 'RE' + 'c' * 32
        with self.app.state.store.connect() as db:
            db.execute('INSERT INTO call_recordings VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                       (recording_sid, 'CA' + 'a' * 32, result['user']['id'], state['windows'][0]['id'],
                        'transcribed', 'private transcript', 1, 9999999999))
        response = self.post('/api/settings', {'call_recording_consent': False})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['state']['call_recording_consent'])
        self.assertEqual(self.post('/api/settings', {'call_recording_consent': True}).status_code, 400)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM call_recordings').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT count(*) FROM remote_recording_deletions WHERE recording_sid=?',
                                        (recording_sid,)).fetchone()[0], 1)

    def test_delete_voice_removes_cloned_profile_too(self):
        r=self.demo();user_id=r['user']['id']
        with self.app.state.store.connect() as db:
            db.execute('INSERT INTO voice_profiles VALUES (?, ?, ?, ?)',(user_id,'{}',b'old-voice','reason'))
        self.assertEqual(self.client.delete('/api/voice',headers={'X-CSRF-Token':self.csrf}).status_code,200)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM voice_profiles').fetchone()[0],0)

    def test_malformed_content_length_returns_client_error(self):
        self.assertEqual(self.client.post('/api/auth/demo',headers={'Content-Length':'invalid'}).status_code,400)

    def test_model_response_does_not_hold_database_write_lock(self):
        self.demo()
        def model(*args,**kwargs):
            with self.app.state.store.connect() as db:
                db.execute('SELECT count(*) FROM users').fetchone()
            return 'Your next small step is enough.'
        with patch('backend.app.model_reply',side_effect=model):
            response=self.post('/api/messages',{'text':'Help me come back'})
        self.assertEqual(response.status_code,200)

    def test_recording_challenge_is_private_and_requires_voice_consent(self):
        self.demo()
        result=self.post('/api/voice/challenge')
        self.assertEqual(result.status_code,200)
        self.assertIn('my code is',result.json()['state']['voice_challenge']['phrase'])
        self.post('/api/settings',{'voice_consent':False})
        self.assertEqual(self.post('/api/voice/challenge').status_code,400)


if __name__ == "__main__":
    unittest.main()
