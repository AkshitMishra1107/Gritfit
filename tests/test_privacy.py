import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.admin import find_account_id
from backend.domain import empty_state
from backend.privacy import cleanup_voice_data, is_admin, voice_retention_days
from backend.store import Store


class VoiceRetention(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "privacy.sqlite")
        self.user_id = "retention-user"
        self.state = empty_state("Asha")
        self.state.update(voice_available=True, external_opt_in=False)
        self.state["commitment"] = {"status": "active", "voice_consent": True, "reason": "I want to feel strong."}
        with self.store.connect() as db:
            db.execute("INSERT INTO users(id,email,password_hash,state,created_at,demo) VALUES(?,?,?,?,?,0)",
                       (self.user_id, "retention@example.test", "hash", json.dumps(self.state), 1.0))
            db.execute("INSERT INTO voice_samples(user_id,content,mime,reason,created_at) VALUES(?,?,?,?,?)",
                       (self.user_id, b"private-audio", "audio/wav", self.state["commitment"]["reason"], 10.0))
            db.execute("INSERT INTO voice_profiles(user_id,embedding,audio,reason) VALUES(?,?,?,?)",
                       (self.user_id, "{}", b"private-clone", self.state["commitment"]["reason"]))
            db.execute("INSERT INTO call_media(id,user_id,expires,window_id) VALUES(?,?,?,?)",
                       ("media-1", self.user_id, 9999999999, "window-1"))
            db.execute("INSERT INTO outbox(id,user_id,kind,payload,status,result,created_at) VALUES(?,?,?,?,?,?,?)",
                       ("call-1", self.user_id, "call", "{}", "pending", None, 10.0))
            db.execute("INSERT INTO outbox(id,user_id,kind,payload,status,result,created_at) VALUES(?,?,?,?,?,?,?)",
                       ("transcribe-1", self.user_id, "recording_transcribe", "{}", "waiting_config", None, 10.0))
            db.execute("INSERT INTO jobs(id,job_key,user_id,kind,payload,run_at,status,attempts,created_at,updated_at) "
                       "VALUES(?,?,?,?,?,?,?,0,?,?)",
                       ("retry-1", "call-retry:window-1:1", self.user_id, "call_retry", "{}", 9999999999,
                        "pending", 10.0, 10.0))

    def tearDown(self):
        self.tmp.cleanup()

    def test_retention_removes_expired_voice_and_blocks_pending_calls(self):
        with patch.dict(os.environ, {"GRITFIT_VOICE_RETENTION_DAYS": "1"}):
            self.assertEqual(voice_retention_days(), 1)
            removed = cleanup_voice_data(self.store, now=datetime.fromtimestamp(86410, timezone.utc))
        self.assertEqual(removed, 1)
        with self.store.connect() as db:
            self.assertIsNone(db.execute("SELECT 1 FROM voice_samples WHERE user_id=?", (self.user_id,)).fetchone())
            self.assertIsNone(db.execute("SELECT 1 FROM voice_profiles WHERE user_id=?", (self.user_id,)).fetchone())
            self.assertIsNone(db.execute("SELECT 1 FROM call_media WHERE user_id=?", (self.user_id,)).fetchone())
            self.assertEqual(db.execute("SELECT status FROM outbox WHERE id='call-1'").fetchone()[0], "blocked")
            self.assertEqual(db.execute("SELECT status FROM outbox WHERE id='transcribe-1'").fetchone()[0], "blocked")
            self.assertEqual(db.execute("SELECT status FROM jobs WHERE id='retry-1'").fetchone()[0], "cancelled")
            saved = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()[0])
        self.assertFalse(saved["voice_available"])
        self.assertFalse(saved["commitment"]["voice_consent"])

    def test_retention_configuration_is_bounded_and_invalid_uses_default(self):
        with patch.dict(os.environ, {"GRITFIT_VOICE_RETENTION_DAYS": "9999"}):
            self.assertEqual(voice_retention_days(), 365)
        with patch.dict(os.environ, {"GRITFIT_VOICE_RETENTION_DAYS": "invalid"}):
            self.assertEqual(voice_retention_days(), 30)

    def test_admin_access_uses_existing_account_id_not_claimed_email(self):
        self.assertEqual(find_account_id(self.store.path, "RETENTION@example.test"), self.user_id)
        self.assertIsNone(find_account_id(self.store.path, "missing@example.test"))
        with patch.dict(os.environ, {"GRITFIT_ADMIN_EMAILS": "retention@example.test", "GRITFIT_ADMIN_USER_IDS": ""}):
            self.assertFalse(is_admin(self.user_id))
        with patch.dict(os.environ, {"GRITFIT_ADMIN_USER_IDS": " other-id , " + self.user_id}):
            self.assertTrue(is_admin(self.user_id))
            self.assertFalse(is_admin("retention@example.test"))


class AdminDisputesAndCancellation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app(Path(self.tmp.name) / "api.sqlite")
        self.client = TestClient(self.app)
        self.data = self.client.post("/api/auth/register", json={
            "name": "Asha", "email": "asha@example.test", "password": "a-good-password"
        }).json()
        self.csrf = self.data["csrf"]
        self.headers = {"X-CSRF-Token": self.csrf}
        self.commitment = {"goal": "Move more", "reason": "I want to feel stronger every day.",
                           "days": list(range(7)), "time": "12:00", "timezone": "UTC",
                           "duration_minutes": 20, "stake": 100, "voice_consent": False,
                           "usage_consent": False}

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def create_commitment(self):
        response = self.client.post("/api/commitment", json=self.commitment, headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["state"]

    def test_dispute_lifecycle_and_export_are_account_scoped(self):
        self.assertFalse(self.data["state"]["ai_consent"])
        consent = self.client.post("/api/settings", json={"ai_consent": True}, headers=self.headers)
        self.assertEqual(consent.status_code, 200, consent.text)
        self.assertTrue(consent.json()["state"]["ai_consent"])
        consent = self.client.post("/api/settings", json={"ai_consent": False}, headers=self.headers)
        self.assertEqual(consent.status_code, 200, consent.text)
        self.assertFalse(consent.json()["state"]["ai_consent"])
        state = self.create_commitment()
        window_id = state["windows"][0]["id"]
        state["windows"][0].update(state="completed", stake_status="CANCELLED",
                                    verified_at=state["windows"][0]["opens_at"],
                                    verification="Health Connect activity session")
        with self.app.state.store.connect() as db:
            db.execute("UPDATE users SET state=? WHERE email='asha@example.test'", (json.dumps(state),))
        opened = self.client.post("/api/disputes", json={
            "window_id": window_id, "reason": "The evidence was not recorded correctly."
        }, headers=self.headers)
        self.assertEqual(opened.status_code, 201, opened.text)
        dispute = opened.json()["dispute"]
        self.assertEqual(dispute["status"], "open")
        self.assertEqual(self.client.get("/api/disputes").json()["disputes"][0]["id"], dispute["id"])
        other = TestClient(self.app)
        other_data = other.post("/api/auth/register", json={
            "name": "Noah", "email": "noah@example.test", "password": "a-good-password"
        }).json()
        self.assertEqual(other.get("/api/disputes").json()["disputes"], [])
        self.assertEqual(other.post(f"/api/admin/disputes/{dispute['id']}/resolve", json={
            "status": "resolved", "resolution": "Not an administrator."
        }, headers={"X-CSRF-Token": other_data["csrf"]}).status_code, 403)
        other.close()
        duplicate = self.client.post("/api/disputes", json={
            "window_id": window_id, "reason": "A second review request."
        }, headers=self.headers)
        self.assertEqual(duplicate.status_code, 409)
        admin = TestClient(self.app)
        admin_data = admin.post("/api/auth/register", json={
            "name": "Reviewer", "email": "reviewer@example.test", "password": "a-good-password"
        }).json()
        self.assertFalse(admin_data["user"]["admin"])
        with patch.dict(os.environ, {"GRITFIT_ADMIN_USER_IDS": admin_data["user"]["id"]}):
            self.assertTrue(admin.get("/api/state").json()["user"]["admin"])
            self.assertEqual(admin.get("/api/admin/audit").status_code, 200)
            result = admin.post(f"/api/admin/disputes/{dispute['id']}/resolve", json={
                "status": "resolved", "resolution": "The activity record was reviewed."
            }, headers={"X-CSRF-Token": admin_data["csrf"]})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(self.client.get("/api/disputes").json()["disputes"][0]["resolved_by"], admin_data["user"]["id"])
        self.assertEqual(self.client.get("/api/disputes").json()["disputes"][0]["status"], "resolved")
        exported = self.client.get("/api/export").json()
        self.assertEqual(exported["disputes"][0]["id"], dispute["id"])
        self.assertIn("scheduled_jobs", exported)
        admin.close()

    def test_admin_deny_by_default_and_audit_redacts_private_agent_input(self):
        with patch.dict(os.environ, {"GRITFIT_ADMIN_USER_IDS": "", "GRITFIT_ADMIN_EMAILS": "asha@example.test"}):
            self.assertEqual(self.client.get("/api/admin/audit").status_code, 403)
        with self.app.state.store.connect() as db:
            state = json.loads(db.execute("SELECT state FROM users WHERE email='asha@example.test'").fetchone()[0])
            state["agent_runs"].append({"id": "run-1", "action": "event_coach_response", "event": "window.opened",
                                        "engine": "local-rules-v1", "rule": "Local rule", "result_summary": "private reply",
                                        "input_snapshot": {"commitment": {"reason": "private reason"}},
                                        "created_at": "2026-12-04T00:00:00+00:00"})
            user_id = db.execute("SELECT id FROM users WHERE email='asha@example.test'").fetchone()[0]
            db.execute("UPDATE users SET state=? WHERE email='asha@example.test'", (json.dumps(state),))
            db.execute("INSERT INTO agent_runs(id,user_id,payload) VALUES(?,?,?)",
                       ("run-1", user_id, json.dumps(state["agent_runs"][-1])))
        admin = TestClient(self.app)
        admin_data = admin.post("/api/auth/register", json={
            "name": "Reviewer", "email": "reviewer@example.test", "password": "a-good-password"
        }).json()
        with patch.dict(os.environ, {"GRITFIT_ADMIN_USER_IDS": admin_data["user"]["id"]}):
            audit = admin.get("/api/admin/audit").json()
        encoded = json.dumps(audit)
        self.assertNotIn("private reason", encoded)
        self.assertNotIn("private reply", encoded)
        self.assertNotIn("input_snapshot", encoded)
        self.assertNotIn("voice_profile", encoded)
        admin.close()

    def test_gym_consent_and_distraction_threshold_can_be_updated(self):
        self.commitment.update(gym_checkin_consent=True, distraction_threshold_percent=70)
        state = self.create_commitment()
        self.assertTrue(state["commitment"]["gym_checkin_consent"])
        self.assertEqual(state["commitment"]["distraction_threshold_percent"], 70)
        response = self.client.post("/api/settings", json={
            "gym_checkin_consent": False, "distraction_threshold_percent": 35
        }, headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        commitment = response.json()["state"]["commitment"]
        self.assertFalse(commitment["gym_checkin_consent"])
        self.assertEqual(commitment["distraction_threshold_ratio"], .35)
        for invalid in (9, 101, 50.1, "50", True):
            self.assertEqual(self.client.post("/api/settings", json={
                "distraction_threshold_percent": invalid
            }, headers=self.headers).status_code, 400)
        self.assertEqual(self.client.post("/api/settings", json={
            "gym_checkin_consent": "true"
        }, headers=self.headers).status_code, 400)
        self.assertEqual(self.data["state"]["voice_language"], "en-IN")
        response = self.client.post("/api/settings", json={"voice_language": "hi-IN"}, headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["state"]["voice_language"], "hi-IN")
        for invalid in ("fr-FR", True, [], None):
            self.assertEqual(self.client.post("/api/settings", json={
                "voice_language": invalid
            }, headers=self.headers).status_code, 400)

    def test_cancel_ends_plan_and_allows_a_new_commitment(self):
        self.create_commitment()
        user_id = self.data["user"]["id"]
        with self.app.state.store.connect() as db:
            state_row = db.execute("SELECT state FROM users WHERE id=?", (user_id,)).fetchone()
            state = json.loads(state_row["state"])
            state.update(external_opt_in=True, external_phone="+15551234567",
                         external_consented_at="2026-12-04T00:00:00+00:00")
            state["messages"].append({"id": "late-nudge", "body": "A queued nudge", "direction": "outbound",
                                      "channel": "in_app", "created_at": "2026-12-04T00:00:00+00:00",
                                      "window_id": "old-window", "external_eligible": True})
            db.execute("UPDATE users SET state=? WHERE id=?", (json.dumps(state), user_id))
            db.execute("INSERT INTO outbox(id,user_id,kind,payload,status,result,created_at) "
                       "VALUES('queued-call',?,'call','{}','waiting_config',NULL,1)", (user_id,))
            db.execute("INSERT INTO jobs(id,job_key,user_id,kind,payload,run_at,status,attempts,created_at,updated_at) "
                       "VALUES('retry-cancel','retry-cancel',?,'call_retry','{}',9999999999,'pending',0,1,1)", (user_id,))
        with patch.dict(os.environ, {"GRITFIT_ENABLE_EXTERNAL": "true"}):
            result = self.client.post("/api/actions", json={"action": "cancel"}, headers=self.headers)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["state"]["commitment"]["status"], "cancelled")
        self.assertTrue(all(window["state"] == "cancelled" for window in result.json()["state"]["windows"]))
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute("SELECT status FROM outbox WHERE id='queued-call'").fetchone()[0], "blocked")
            self.assertEqual(db.execute("SELECT status FROM jobs WHERE id='retry-cancel'").fetchone()[0], "cancelled")
            self.assertEqual(db.execute("SELECT count(*) FROM outbox WHERE user_id=? AND id='wa:late-nudge'", (user_id,)).fetchone()[0], 0)
        self.assertEqual(self.client.post("/api/actions", json={"action": "pause"}, headers=self.headers).status_code, 400)
        self.assertEqual(self.client.post("/api/actions", json={"action": "resume"}, headers=self.headers).status_code, 400)
        self.assertEqual(self.client.post("/api/commitment", json=self.commitment,
                                          headers=self.headers).status_code, 200)

    def test_consent_revocation_blocks_queued_voice_work_and_account_deletion_cascades(self):
        self.create_commitment()
        user_id = self.data["user"]["id"]
        with self.app.state.store.connect() as db:
            row = db.execute("SELECT state FROM users WHERE id=?", (user_id,)).fetchone()
            state = json.loads(row["state"])
            state["commitment"]["voice_consent"] = True
            state["call_recording_consent"] = True
            state["external_opt_in"] = True
            db.execute("UPDATE users SET state=? WHERE id=?", (json.dumps(state), user_id))
            db.execute("INSERT INTO voice_samples(user_id,content,mime,reason,created_at) VALUES(?,?,?,?,?)",
                       (user_id, b"voice", "audio/wav", "I want to feel stronger.", 10.0))
            db.execute("INSERT INTO outbox(id,user_id,kind,payload,status,result,created_at) "
                       "VALUES('waiting-call',?,'call','{}','waiting_config',NULL,1)", (user_id,))
            db.execute("INSERT INTO outbox(id,user_id,kind,payload,status,result,created_at) "
                       "VALUES('waiting-transcribe',?,'recording_transcribe','{}','waiting_config',NULL,1)", (user_id,))
            db.execute("INSERT INTO jobs(id,job_key,user_id,kind,payload,run_at,status,attempts,created_at,updated_at) "
                       "VALUES('retry-voice','retry-voice',?,'call_retry','{}',9999999999,'pending',0,1,1)", (user_id,))
        response = self.client.post("/api/settings", json={"voice_consent": False}, headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM voice_samples WHERE user_id=?", (user_id,)).fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT status FROM outbox WHERE id='waiting-call'").fetchone()[0], "blocked")
            self.assertEqual(db.execute("SELECT status FROM outbox WHERE id='waiting-transcribe'").fetchone()[0], "blocked")
            self.assertEqual(db.execute("SELECT status FROM jobs WHERE id='retry-voice'").fetchone()[0], "cancelled")
            db.execute("INSERT INTO disputes(id,user_id,window_id,reason,status,created_at) "
                       "VALUES('delete-dispute',?,'window','A review request reason.','open','2026-12-04T00:00:00+00:00')", (user_id,))
        response = self.client.delete("/api/account", headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM disputes WHERE user_id=?", (user_id,)).fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT count(*) FROM jobs WHERE user_id=?", (user_id,)).fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
