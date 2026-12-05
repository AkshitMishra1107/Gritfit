import json
import hashlib
import hmac
import os
import time
from unittest.mock import patch
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.domain import dt


class DeviceIngestion(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=create_app(Path(self.tmp.name)/"test.db")
        self.client=TestClient(self.app)
        r=self.client.post('/api/auth/register',json={"name":"Test","email":"a@example.com","password":"password123"}).json()
        self.csrf={"X-CSRF-Token":r['csrf']}
        self.user_id=r["user"]["id"]
        self.client.post('/api/commitment',headers=self.csrf,json={"goal":"Move every day","reason":"I want to have more energy.","days":list(range(7)),"time":"12:00","timezone":"UTC","duration_minutes":20,"stake":100,"voice_consent":True,"usage_consent":True,"gym_checkin_consent":True})

    def tearDown(self):
        self.client.close();self.tmp.cleanup()

    def pair(self):
        r=self.client.post('/api/devices/pair',headers=self.csrf,json={"name":"Test Android"})
        self.assertEqual(r.status_code,200,r.text)
        self.token=r.json()['token'];self.device_id=r.json()['id']
        return {"Authorization":"Bearer "+self.token}

    def test_pairing_token_is_stored_hashed_and_never_listed(self):
        self.pair()
        self.assertNotIn(self.token,self.client.get('/api/devices').text)
        with self.app.state.store.connect() as db:
            raw=db.execute('SELECT token_hash FROM devices').fetchone()[0]
            self.assertNotEqual(raw,self.token)

    def test_revoked_device_cannot_read_windows(self):
        headers=self.pair()
        self.assertEqual(self.client.get('/api/device/windows',headers=headers).status_code,200)
        self.assertEqual(self.client.delete('/api/devices/'+self.device_id,headers=self.csrf).status_code,200)
        self.assertEqual(self.client.get('/api/device/windows',headers=headers).status_code,401)

    def test_unknown_token_is_rejected(self):
        self.assertEqual(self.client.get('/api/device/windows',headers={"Authorization":"Bearer invalid"}).status_code,401)

    def test_device_cannot_report_someone_elses_window(self):
        headers=self.pair()
        r=self.client.post('/api/device/sync',headers=headers,json={"event_id":"event1","type":"usage","window_id":"foreign","minutes":10,"starts_at":"2026-01-01T00:00:00Z","ends_at":"2026-01-01T00:20:00Z"})
        self.assertEqual(r.status_code,400)

    def signed_gym(self, payload, *, timestamp=None, signature_secret="gym-secret"):
        timestamp = str(int(time.time()) if timestamp is None else timestamp)
        raw = json.dumps(payload, separators=(",", ":")).encode()
        signature = hmac.new(signature_secret.encode(), timestamp.encode() + b"." + raw, hashlib.sha256).hexdigest()
        return self.client.post("/webhooks/gym", content=raw, headers={
            "Content-Type": "application/json", "X-Gritfit-Timestamp": timestamp,
            "X-Gritfit-Signature": "sha256=" + signature,
        })

    def gym_payload(self):
        now = dt(self.client.get("/api/state").json()["now"])
        with self.app.state.store.connect() as db:
            row = db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()
            state = json.loads(row["state"])
            w = state["windows"][0]
            starts, ends = now - timedelta(minutes=5), now
            w["opens_at"] = starts.isoformat()
            w["closes_at"] = (now + timedelta(minutes=15)).isoformat()
            w["grace_deadline"] = (now + timedelta(hours=24)).isoformat()
            w["state"] = "open"
            db.execute("UPDATE users SET state=? WHERE id=?", (json.dumps(state), self.user_id))
        return {"event_id": "gym-event-1", "user_id": self.user_id,
                "window_id": w["id"], "partner": "Cultfit", "source": "gym_qr",
                "occurred_at": ends.isoformat(), "starts_at": starts.isoformat(), "ends_at": ends.isoformat()}

    def test_signed_partner_gym_event_releases_stake(self):
        payload = self.gym_payload()
        with patch.dict(os.environ, {"GRITFIT_GYM_WEBHOOK_SECRET": "gym-secret"}):
            r = self.signed_gym(payload)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["window_state"], "completed")
        with self.app.state.store.connect() as db:
            saved = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()["state"])
        window = next(item for item in saved["windows"] if item["id"] == payload["window_id"])
        self.assertEqual(window["verification"], "Gym partner Cultfit (gym_qr)")
        self.assertEqual(window["stake_status"], "CANCELLED")

    def test_gym_event_requires_explicit_consent(self):
        payload = self.gym_payload()
        with self.app.state.store.connect() as db:
            state = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()[0])
            state["commitment"]["gym_checkin_consent"] = False
            db.execute("UPDATE users SET state=? WHERE id=?", (json.dumps(state), self.user_id))
        with patch.dict(os.environ, {"GRITFIT_GYM_WEBHOOK_SECRET": "gym-secret"}):
            r = self.signed_gym(payload)
        self.assertEqual(r.status_code, 400)

    def test_gym_event_rejects_invalid_signature(self):
        payload = self.gym_payload()
        with patch.dict(os.environ, {"GRITFIT_GYM_WEBHOOK_SECRET": "gym-secret"}):
            r = self.signed_gym(payload, signature_secret="wrong")
        self.assertEqual(r.status_code, 401)

    def test_gym_event_rejects_demo_account(self):
        payload = self.gym_payload()
        with self.app.state.store.connect() as db:
            db.execute("UPDATE users SET demo=1 WHERE id=?", (self.user_id,))
        with patch.dict(os.environ, {"GRITFIT_GYM_WEBHOOK_SECRET": "gym-secret"}):
            r = self.signed_gym(payload)
        self.assertEqual(r.status_code, 403)

    def test_gym_event_rejects_out_of_window_attendance(self):
        payload = self.gym_payload()
        payload["occurred_at"] = (dt(payload["occurred_at"]) - timedelta(days=2)).isoformat()
        with patch.dict(os.environ, {"GRITFIT_GYM_WEBHOOK_SECRET": "gym-secret"}):
            r = self.signed_gym(payload)
        self.assertEqual(r.status_code, 400)

    def test_gym_event_rejects_stale_timestamp(self):
        payload = self.gym_payload()
        with patch.dict(os.environ, {"GRITFIT_GYM_WEBHOOK_SECRET": "gym-secret"}):
            r = self.signed_gym(payload, timestamp=int(time.time()) - 301)
        self.assertEqual(r.status_code, 401)

    def test_gym_event_is_idempotent(self):
        payload = self.gym_payload()
        with patch.dict(os.environ, {"GRITFIT_GYM_WEBHOOK_SECRET": "gym-secret"}):
            first = self.signed_gym(payload)
            second = self.signed_gym(payload)
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(second.status_code, 409)

    def test_future_workout_cannot_release_points(self):
        headers=self.pair();w=self.client.get('/api/device/windows',headers=headers).json()['windows'][0]
        start=dt(w['opens_at'])+timedelta(days=4)
        r=self.client.post('/api/device/sync',headers=headers,json={"event_id":"event1","type":"workout","window_id":w['id'],"starts_at":start.isoformat(),"ends_at":(start+timedelta(minutes=30)).isoformat(),"record_id":"record1","manual":False})
        self.assertEqual(r.status_code,400)


if __name__=='__main__':unittest.main()
