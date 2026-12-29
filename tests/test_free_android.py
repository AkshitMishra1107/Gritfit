import io
import json
import os
import tempfile
import unittest
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.domain import iso, tick
from backend.providers import Gnani, ProviderError


class FreeAndroidFlow(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        policy = patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "true", "GRITFIT_ENABLE_EXTERNAL": "true"})
        policy.start(); self.addCleanup(policy.stop)
        self.now = datetime(2027, 1, 4, 12, tzinfo=timezone.utc)
        clock = patch("backend.app.utcnow", return_value=self.now)
        clock.start(); self.addCleanup(clock.stop)
        self.app = create_app(Path(self.folder.name) / "app.sqlite")
        self.client = TestClient(self.app); self.addCleanup(self.client.close)
        response = self.client.post("/api/auth/register", json={"name": "Test", "email": "android@example.com", "password": "password123"}).json()
        self.user_id = response["user"]["id"]
        self.csrf = {"X-CSRF-Token": response["csrf"]}
        response = self.client.post("/api/commitment", headers=self.csrf, json={"goal": "Move daily", "reason": "I want more energy for my family.", "days": list(range(7)), "time": "12:00", "timezone": "UTC", "duration_minutes": 20, "stake": 100, "voice_consent": True, "usage_consent": True})
        self.assertEqual(response.status_code, 200, response.text)
        pair = self.client.post("/api/devices/pair", headers=self.csrf, json={"name": "Test phone"}).json()
        self.device_id = pair["id"]; self.bearer = {"Authorization": "Bearer " + pair["token"]}

    def edit(self, change):
        with self.app.state.store.connect() as db:
            state = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()[0])
            window = state["windows"][0]
            state["commitment"]["time"] = "11:50"
            window.update(opens_at=iso(self.now-timedelta(minutes=10)), closes_at=iso(self.now+timedelta(minutes=10)), grace_deadline=iso(self.now+timedelta(hours=24)), state="open", recovery_state="WindowOpen")
            change(state, window)
            self.app.state.store.save(db, self.user_id, state)

    def test_paid_connections_blocked_even_with_external_switch_on(self):
        for route in ("contact", "gnani/prepare", "stakes"):
            r = self.client.post("/api/integrations/" + route, headers=self.csrf, json={})
            self.assertEqual(r.status_code, 403)
        status = self.client.get("/api/integrations").json()
        self.assertTrue(status["free_only"])
        self.assertEqual([p["id"] for p in status["providers"]], ["ollama"])
        with httpx.Client(transport=httpx.MockTransport(lambda request: self.fail("A paid HTTP request was attempted"))) as client:
            with self.assertRaisesRegex(ProviderError, "Free-only"):
                Gnani({"GRITFIT_ENABLE_EXTERNAL": "true", "GNANI_API_KEY": "fake"}, client).embedding(b"test", "audio/wav")

    def test_native_reminder_ack_is_deduplicated_and_requires_current_device(self):
        self.edit(lambda s, w: None)
        r = self.client.get("/api/device/reminders", headers=self.bearer)
        self.assertEqual(r.status_code, 200, r.text)
        reminder = r.json()["reminders"][0]
        self.assertNotIn("voice_text", reminder)
        for duplicate in (False, True):
            r = self.client.post("/api/device/reminders/ack", headers=self.bearer, json={"id": reminder["id"]})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()["duplicate"], duplicate)
        self.assertEqual(self.client.get("/api/device/reminders", headers=self.bearer).json()["reminders"], [])
        self.assertEqual(self.client.post("/api/device/reminders/ack", headers=self.bearer, json={"id": "invented"}).status_code, 409)
        self.client.delete("/api/devices/" + self.device_id, headers=self.csrf)
        self.assertEqual(self.client.get("/api/device/reminders", headers=self.bearer).status_code, 401)

    def test_paused_or_quiet_plans_do_not_notify(self):
        self.edit(lambda s, w: s["commitment"].update(status="paused"))
        self.assertEqual(self.client.get("/api/device/reminders", headers=self.bearer).json()["reminders"], [])
        self.edit(lambda s, w: s["commitment"].update(status="active", timezone="Pacific/Honolulu"))
        self.assertEqual(self.client.get("/api/device/reminders", headers=self.bearer).json()["reminders"], [])

    def test_recovery_notification_is_a_second_confirmed_channel_not_workout_evidence(self):
        def missed(s, w):
            w.update(state="missed", closes_at=iso(self.now-timedelta(minutes=1)), recovery_state="SoftNudge")
        self.edit(missed)
        reminder = self.client.get("/api/device/reminders", headers=self.bearer).json()["reminders"][0]
        self.client.post("/api/device/reminders/ack", headers=self.bearer, json={"id": reminder["id"]})
        with self.app.state.store.connect() as db:
            state = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()[0])
        window = state["windows"][0]
        self.assertIsNone(window["verified_at"])
        self.assertEqual(window["stake_status"], "AUTHORIZED")
        self.assertEqual(sum(a["channel"] == "android_notification" for a in window["attempts"]), 1)

    def test_expired_promise_cannot_hold_virtual_points_forever(self):
        def expired(s, w):
            w.update(state="missed", recovery_state="Recommitted", closes_at=iso(self.now-timedelta(days=2)), grace_deadline=iso(self.now-timedelta(days=1)))
            tick(s, self.now)
            self.assertEqual(w["stake_status"], "CANCELLED")
            self.assertEqual(w["recovery_state"], "ExpiredUnverified")
            self.assertIsNone(w["verified_at"])
        self.edit(expired)

    def record(self):
        self.client.post("/api/voice/challenge", headers=self.csrf)
        self.client.post("/api/voice", headers={**self.csrf, "Content-Type": "audio/wav"}, content=b"audio" * 100)

    def test_local_voice_requires_confirmation_and_rechecks_consent_after_generation(self):
        self.record()
        self.assertEqual(self.client.post("/api/voice/local", headers=self.csrf, json={}).status_code, 400)
        def revoke(*args, **kwargs):
            with self.app.state.store.connect() as db:
                state = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()[0])
                state["commitment"]["voice_consent"] = False
                self.app.state.store.save(db, self.user_id, state)
            return b"wav"
        with patch("backend.voice_routes.clone_reason", side_effect=revoke):
            r = self.client.post("/api/voice/local", headers=self.csrf, json={"own_voice_confirmed": True})
        self.assertEqual(r.status_code, 400, r.text)
        self.assertEqual(self.client.get("/api/voice/generated").status_code, 404)

    def test_generated_audio_is_account_private_and_original_is_preserved(self):
        self.record()
        with patch("backend.voice_routes.clone_reason", return_value=b"generated-audio"):
            r = self.client.post("/api/voice/local", headers=self.csrf, json={"own_voice_confirmed": True})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.client.get("/api/voice/generated").content, b"generated-audio")
        self.assertEqual(self.client.get("/api/voice").content, b"audio" * 100)
        with TestClient(self.app) as outsider:
            self.assertEqual(outsider.get("/api/voice/generated").status_code, 401)

