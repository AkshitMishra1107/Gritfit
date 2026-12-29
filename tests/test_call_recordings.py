import os
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs
from unittest.mock import patch

import httpx

from backend.domain import empty_state
from backend.integrations import (ExternalRuntime, cleanup_call_recordings,
                                  process_twilio_call_status, process_twilio_recording,
                                  process_remote_recording_deletions, queue_remote_recording_delete,
                                  run_call_retry)
from backend.jobs import process_due_jobs
from backend.providers import ProviderError, Twilio
from backend.store import Store


@patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false"})
class CallRecordingFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "call-recordings.sqlite")
        self.now = datetime.now(timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0)
        self.user_id = "recording-user"
        self.window_id = "window-recording"
        self.call_sid = "CA" + "a" * 32
        self.recording_sid = "RE" + "b" * 32
        self.job_id = "call-job-1"
        self.state = empty_state("Asha")
        self.state.update(external_opt_in=True, external_phone="+911111111111",
                          external_consented_at=self.now.isoformat(), call_recording_consent=True)
        self.state["commitment"] = {"goal": "Move more", "reason": "I want to feel strong.",
                                    "status": "active", "voice_consent": True,
                                    "timezone": "UTC", "duration_minutes": 20}
        self.state["windows"] = [{"id": self.window_id, "state": "missed", "recovery_state": "VoiceIntervention",
                                  "stake_status": "AUTHORIZED", "grace_deadline": (self.now + timedelta(hours=36)).isoformat(),
                                  "attempts": []}]
        with self.store.connect() as db:
            db.execute("INSERT INTO users(id,email,password_hash,state,created_at,demo) VALUES(?,?,?,?,?,0)",
                       (self.user_id, "recording@example.test", "hash", json.dumps(self.state), self.now.timestamp()))
            db.execute("INSERT INTO outbox(id,user_id,kind,payload,status,result,created_at) VALUES(?,?,?,?,?,?,?)",
                       (self.job_id, self.user_id, "call", json.dumps({"window_id": self.window_id}), "done",
                        json.dumps({"sid": self.call_sid, "status": "queued"}), self.now.timestamp()))

    def tearDown(self):
        self.tmp.cleanup()

    def recording_form(self, **overrides):
        form = {"CallSid": self.call_sid, "RecordingSid": self.recording_sid,
                "RecordingStatus": "completed", "RecordingDuration": "12",
                # Callback URLs are untrusted and must not drive media fetches.
                "RecordingUrl": "https://attacker.invalid/recording.wav"}
        form.update(overrides)
        return form

    def test_recording_callback_queues_correlated_work_only_with_consent(self):
        result = process_twilio_recording(self.store, self.job_id, self.recording_form(), now=self.now)
        self.assertTrue(result["queued"])
        with self.store.connect() as db:
            recording = db.execute("SELECT * FROM call_recordings WHERE recording_sid=?", (self.recording_sid,)).fetchone()
            transcribe = db.execute("SELECT * FROM outbox WHERE kind='recording_transcribe'").fetchone()
        self.assertEqual(recording["call_sid"], self.call_sid)
        self.assertEqual(recording["status"], "queued")
        self.assertEqual(transcribe["payload"], json.dumps({"recording_sid": self.recording_sid}))
        with self.store.connect() as db:
            columns = {item["name"] for item in db.execute("PRAGMA table_info(call_recordings)")}
        self.assertNotIn("audio", columns)

    def test_new_accounts_default_call_recording_consent_off(self):
        self.assertFalse(empty_state("Asha")["call_recording_consent"])

    def test_signed_callback_data_is_correlated_and_bounded(self):
        with self.assertRaises(ValueError):
            process_twilio_recording(self.store, self.job_id, self.recording_form(CallSid="CA" + "c" * 32), now=self.now)
        with self.assertRaises(ValueError):
            process_twilio_recording(self.store, self.job_id, self.recording_form(RecordingDuration="91"), now=self.now)

    def test_consent_revocation_prevents_recording_enqueue(self):
        self.state["call_recording_consent"] = False
        with self.store.connect() as db:
            db.execute("UPDATE users SET state=? WHERE id=?", (json.dumps(self.state), self.user_id))
        result = process_twilio_recording(self.store, self.job_id, self.recording_form(), now=self.now)
        self.assertFalse(result["queued"])
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM call_recordings").fetchone()[0], 0)

    def test_definitive_no_answer_schedules_one_retry_but_is_not_workout_proof(self):
        form = {"CallSid": self.call_sid, "CallStatus": "no-answer"}
        first = process_twilio_call_status(self.store, self.job_id, form, self.now, "no-answer-1")
        duplicate = process_twilio_call_status(self.store, self.job_id, form, self.now, "no-answer-1")
        self.assertEqual(first["status"], "no-answer")
        self.assertTrue(duplicate["duplicate"])
        with self.store.connect() as db:
            state = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()[0])
            retries = db.execute("SELECT * FROM jobs WHERE kind='call_retry'").fetchall()
        self.assertEqual(len(retries), 1)
        self.assertEqual(state["windows"][0]["attempts"], [])
        process_due_jobs(self.store, now=self.now + timedelta(hours=24))
        with self.store.connect() as db:
            retry_call = db.execute("SELECT id FROM outbox WHERE id=?", (f"call-retry:{self.window_id}:1",)).fetchone()
        self.assertIsNotNone(retry_call)

    def test_non_definitive_call_status_never_schedules_retry(self):
        result = process_twilio_call_status(self.store, self.job_id,
                                            {"CallSid": self.call_sid, "CallStatus": "unknown"},
                                            self.now, "unknown-status-1")
        self.assertEqual(result["status"], "unknown")
        with self.store.connect() as db:
            retries = db.execute("SELECT count(*) FROM jobs WHERE kind='call_retry'").fetchone()[0]
        self.assertEqual(retries, 0)

    def test_retry_rechecks_weekly_call_cap_and_uses_text_fallback(self):
        with self.store.connect() as db:
            db.execute("INSERT INTO outbox VALUES (?, ?, 'call', ?, 'done', ?, ?)",
                       ("earlier-call", self.user_id, json.dumps({"window_id": "another-window"}),
                        json.dumps({"sid": "CA" + "c" * 32}), self.now.timestamp() + 3600))
        retry = {"user_id": self.user_id, "payload": {"window_id": self.window_id, "attempt": 1}}
        run_call_retry(self.store, retry, now=self.now + timedelta(hours=24))
        with self.store.connect() as db:
            state = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()[0])
            self.assertIsNone(db.execute("SELECT 1 FROM outbox WHERE id=?", (f"call-retry:{self.window_id}:1",)).fetchone())
        self.assertIn("call did not connect", state["messages"][-1]["body"].lower())

    def test_retry_defers_until_one_call_per_rolling_day_limit_expires(self):
        with self.store.connect() as db:
            self.state["windows"][0]["grace_deadline"] = (self.now + timedelta(hours=72)).isoformat()
            db.execute("UPDATE users SET state=? WHERE id=?", (json.dumps(self.state), self.user_id))
        retry_at = self.now + timedelta(hours=23)
        run_call_retry(self.store, {"user_id": self.user_id,
                                    "payload": {"window_id": self.window_id, "attempt": 1}}, now=retry_at)
        with self.store.connect() as db:
            retry_call = db.execute("SELECT 1 FROM outbox WHERE id=?",
                                    (f"call-retry:{self.window_id}:1",)).fetchone()
            deferred = db.execute("SELECT run_at FROM jobs WHERE kind='call_retry' "
                                  "AND job_key LIKE ? ORDER BY run_at DESC LIMIT 1",
                                  (f"call-retry:{self.window_id}:1:defer:%",)).fetchone()
        self.assertIsNone(retry_call)
        self.assertIsNotNone(deferred)
        self.assertEqual(deferred["run_at"], self.now.timestamp() + 86400)

    def test_retry_defers_calls_outside_quiet_hours(self):
        with self.store.connect() as db:
            self.state["windows"][0]["grace_deadline"] = (self.now + timedelta(hours=72)).isoformat()
            db.execute("UPDATE users SET state=? WHERE id=?", (json.dumps(self.state), self.user_id))
        retry_at = self.now + timedelta(hours=34)  # 22:00 UTC
        run_call_retry(self.store, {"user_id": self.user_id,
                                    "payload": {"window_id": self.window_id, "attempt": 1}}, now=retry_at)
        with self.store.connect() as db:
            self.assertIsNone(db.execute("SELECT 1 FROM outbox WHERE id=?", (f"call-retry:{self.window_id}:1",)).fetchone())
            deferred = db.execute("SELECT run_at FROM jobs WHERE kind='call_retry' ORDER BY run_at DESC LIMIT 1").fetchone()
        self.assertIsNotNone(deferred)
        self.assertEqual(datetime.fromtimestamp(deferred["run_at"], timezone.utc).hour, 8)

    def test_transcription_stores_only_text_and_queues_remote_deletion(self):
        process_twilio_recording(self.store, self.job_id, self.recording_form(), now=self.now)

        class FakeTwilio:
            def __init__(self):
                self.deleted = []

            def download_recording(self, recording_sid, max_bytes=2_000_000):
                self.asserted_sid = recording_sid
                return b"audio-bytes", "audio/wav"

            def delete_recording(self, recording_sid):
                self.deleted.append(recording_sid)

        class FakeGnani:
            def transcribe(self, audio, mime, language="en-IN"):
                return "I will return to my goal."

        fake_twilio = FakeTwilio()
        env = {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
               "TWILIO_AUTH_TOKEN": "test-token", "TWILIO_FROM_NUMBER": "+911111111111",
               "GRITFIT_TEST_PHONE": "+911111111111", "GNANI_API_KEY": "test-key"}
        with patch.dict("os.environ", env), patch("backend.integrations.Twilio", return_value=fake_twilio), \
                patch("backend.integrations.Gnani", return_value=FakeGnani()):
            runtime = ExternalRuntime(self.store)
            runtime.process_one()
            with self.store.connect() as db:
                row = db.execute("SELECT transcript,status FROM call_recordings WHERE recording_sid=?",
                                 (self.recording_sid,)).fetchone()
                self.assertEqual(row["status"], "transcribed")
                self.assertEqual(row["transcript"], "I will return to my goal.")
            runtime.process_one()
        self.assertEqual(fake_twilio.deleted, [self.recording_sid])

    def test_consent_revocation_during_download_stops_gnani_transcription(self):
        process_twilio_recording(self.store, self.job_id, self.recording_form(), now=self.now)

        class RevokeTwilio:
            def download_recording(inner, recording_sid, max_bytes=2_000_000):
                with self.store.connect() as db:
                    state = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()[0])
                    state["call_recording_consent"] = False
                    db.execute("UPDATE users SET state=? WHERE id=?", (json.dumps(state), self.user_id))
                return b"audio-bytes", "audio/wav"

        class MustNotTranscribe:
            def transcribe(self, *args, **kwargs):
                self.called = True
                return "not allowed"

        env = {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
               "TWILIO_AUTH_TOKEN": "test-token", "TWILIO_FROM_NUMBER": "+911111111111",
               "GRITFIT_TEST_PHONE": "+911111111111", "GNANI_API_KEY": "test-key"}
        fake_gnani = MustNotTranscribe()
        with patch.dict("os.environ", env), \
                patch("backend.integrations.Twilio", return_value=RevokeTwilio()), \
                patch("backend.integrations.Gnani", return_value=fake_gnani):
            ExternalRuntime(self.store).process_one()
        with self.store.connect() as db:
            row = db.execute("SELECT status FROM call_recordings WHERE recording_sid=?", (self.recording_sid,)).fetchone()
            deletion = db.execute("SELECT status FROM remote_recording_deletions WHERE recording_sid=?",
                                  (self.recording_sid,)).fetchone()
        self.assertEqual(row["status"], "transcription_failed")
        self.assertEqual(deletion["status"], "pending")
        self.assertFalse(getattr(fake_gnani, "called", False))

    def test_expired_transcript_is_deleted_and_remote_recording_is_queued(self):
        process_twilio_recording(self.store, self.job_id, self.recording_form(), now=self.now)
        with self.store.connect() as db:
            db.execute("UPDATE call_recordings SET transcript='private words', status='transcribed', expires=?",
                       (self.now.timestamp() - 1,))
        cleanup_call_recordings(self.store, now=self.now)
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM call_recordings").fetchone()[0], 0)
            queued = db.execute("SELECT recording_sid FROM remote_recording_deletions").fetchone()
        self.assertEqual(queued["recording_sid"], self.recording_sid)

    def test_remote_delete_retries_and_recovers_an_expired_worker_claim(self):
        with self.store.connect() as db:
            queue_remote_recording_delete(db, self.recording_sid, self.now)

        config = {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
                  "TWILIO_AUTH_TOKEN": "test-token", "TWILIO_FROM_NUMBER": "+911111111111",
                  "GRITFIT_TEST_PHONE": "+911111111111"}
        with patch.dict("os.environ", config), patch("backend.integrations.Twilio") as mock_twilio:
            mock_twilio.return_value.delete_recording.side_effect = ProviderError("temporary failure")
            self.assertTrue(process_remote_recording_deletions(self.store, now=self.now))
        with self.store.connect() as db:
            row = db.execute("SELECT status,attempts,next_attempt FROM remote_recording_deletions WHERE recording_sid=?",
                             (self.recording_sid,)).fetchone()
        self.assertEqual(row["status"], "pending")
        self.assertEqual(row["attempts"], 1)
        self.assertGreater(row["next_attempt"], self.now.timestamp())

        with self.store.connect() as db:
            db.execute("UPDATE remote_recording_deletions SET status='processing',next_attempt=? WHERE recording_sid=?",
                       (self.now.timestamp() - 1, self.recording_sid))
        with patch.dict("os.environ", config), patch("backend.integrations.Twilio") as mock_twilio:
            mock_twilio.return_value.delete_recording.return_value = {"status": "deleted"}
            self.assertTrue(process_remote_recording_deletions(self.store, now=self.now + timedelta(minutes=6)))
        with self.store.connect() as db:
            self.assertIsNone(db.execute("SELECT 1 FROM remote_recording_deletions WHERE recording_sid=?",
                                         (self.recording_sid,)).fetchone())


@patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false"})
class TwilioRecordingAdapter(unittest.TestCase):
    def test_outbound_call_records_only_when_callback_is_provided(self):
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(201, json={"sid": "CA" + "a" * 32, "status": "queued"})

        client = httpx.Client(transport=httpx.MockTransport(handler))
        config = {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
                  "TWILIO_AUTH_TOKEN": "test-token", "TWILIO_FROM_NUMBER": "+911111111111",
                  "GRITFIT_TEST_PHONE": "+911111111111"}
        provider = Twilio(config, client)
        provider.call("+911111111111", "https://gritfit.test/media/audio", "https://gritfit.test/webhooks/twilio")
        provider.call("+911111111111", "https://gritfit.test/media/audio", "https://gritfit.test/webhooks/twilio",
                      recording_callback_url="https://gritfit.test/webhooks/twilio/recording?job_id=call-1")
        first = dict(parse_qs(requests[0].content.decode()))
        second = dict(parse_qs(requests[1].content.decode()))
        self.assertNotIn("Record", first)
        self.assertNotIn("Record", second)
        self.assertIn('<Record maxLength="30" timeout="5" transcribe="false"', second["Twiml"][0])
        self.assertIn('recordingStatusCallback="https://gritfit.test/webhooks/twilio/recording?job_id=call-1"', second["Twiml"][0])
        self.assertNotIn("<Record", first["Twiml"][0])
        self.assertNotIn("Transcribe", second)

    def test_recording_download_uses_bounded_authenticated_wav_endpoint(self):
        requests = []

        def handler(request):
            requests.append(request)
            return httpx.Response(200, content=b"RIFFaudio", headers={"content-type": "audio/x-wav"})

        config = {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
                  "TWILIO_AUTH_TOKEN": "test-token", "TWILIO_FROM_NUMBER": "+911111111111",
                  "GRITFIT_TEST_PHONE": "+911111111111"}
        provider = Twilio(config, httpx.Client(transport=httpx.MockTransport(handler)))
        audio, mime = provider.download_recording("RE" + "b" * 32, max_bytes=100)
        self.assertEqual(audio, b"RIFFaudio")
        self.assertEqual(mime, "audio/x-wav")
        self.assertEqual(requests[0].url.path, f"/2010-04-01/Accounts/{config['TWILIO_ACCOUNT_SID']}/Recordings/{'RE' + 'b' * 32}.wav")
        self.assertEqual(requests[0].headers["authorization"], "Basic " + __import__("base64").b64encode(b"AC" + b"0" * 32 + b":test-token").decode())

    def test_recording_download_rejects_oversized_and_non_audio(self):
        config = {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
                  "TWILIO_AUTH_TOKEN": "test-token", "TWILIO_FROM_NUMBER": "+911111111111",
                  "GRITFIT_TEST_PHONE": "+911111111111"}
        provider = Twilio(config, httpx.Client(transport=httpx.MockTransport(
            lambda request: httpx.Response(200, content=b"123456", headers={"content-type": "audio/wav"}))))
        with self.assertRaises(ProviderError):
            provider.download_recording("RE" + "b" * 32, max_bytes=4)
        provider = Twilio(config, httpx.Client(transport=httpx.MockTransport(
            lambda request: httpx.Response(200, content=b"not audio", headers={"content-type": "text/html"}))))
        with self.assertRaises(ProviderError):
            provider.download_recording("RE" + "b" * 32, max_bytes=100)


if __name__ == "__main__":
    unittest.main()
