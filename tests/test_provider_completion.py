import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs

import httpx

from backend.domain import empty_state
from backend.integrations import (ExternalRuntime, apply_transcribed_call_reply, enqueue, process_sms_status,
                                  queue_nightly_reconciliation, queue_sms_fallback)
from backend.jobs import _run_weekly_summary
from backend.providers import PineLabs, Twilio
from backend.store import Store


@patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false"})
class CompletedProviderFlows(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "provider.sqlite")
        self.now = datetime.now(timezone.utc)
        self.state = empty_state("Asha")
        self.state.update(external_opt_in=True, external_phone="+15551234567",
                          external_consented_at=(self.now - timedelta(minutes=5)).isoformat())
        self.state["commitment"] = {"id": "current", "status": "active", "timezone": "UTC",
                                    "goal": "Move more", "reason": "To feel strong", "voice_consent": True}
        self.window = {"id": "window", "commitment_id": "current", "state": "missed",
                       "stake_status": "AUTHORIZED", "recovery_state": "VoiceIntervention",
                       "opens_at": (self.now - timedelta(hours=1)).isoformat(),
                       "closes_at": (self.now - timedelta(minutes=40)).isoformat(),
                       "grace_deadline": (self.now + timedelta(hours=23)).isoformat(), "attempts": []}
        self.state["windows"] = [self.window]
        self.state["messages"] = [{"id": "nudge", "direction": "outbound", "external_eligible": True,
                                   "window_id": "window", "created_at": self.now.isoformat()}]
        with self.store.connect() as db:
            db.execute("INSERT INTO users VALUES ('user',NULL,NULL,?,1,0)", (json.dumps(self.state),))

    def tearDown(self):
        self.tmp.cleanup()

    def test_clear_call_reply_recommits_once_without_releasing_points_or_logging_transcript(self):
        recording = {"recording_sid": "RE" + "b" * 32, "call_sid": "CA" + "a" * 32, "window_id": "window"}
        with self.store.connect() as db:
            self.assertTrue(apply_transcribed_call_reply(db, self.store, "user", recording, self.state, "Yes please.", self.now))
            self.assertFalse(apply_transcribed_call_reply(db, self.store, "user", recording, self.state, "Yes please.", self.now))
            details = " ".join(r[0] for r in db.execute("SELECT detail FROM events"))
        self.assertEqual(self.window["recovery_state"], "Recommitted")
        self.assertEqual(self.window["stake_status"], "AUTHORIZED")
        self.assertNotIn("Yes please", details)
        self.assertEqual(sum(e["type"] == "call.completed" for e in self.state["events"]), 1)

    def test_old_plan_messages_and_interventions_are_not_reenqueued(self):
        self.window["commitment_id"] = "old"
        self.state["interventions"] = [{"id": "old-intervention", "window_id": "window", "created_at": self.now.isoformat()}]
        with patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true"}), self.store.connect() as db:
            enqueue(db, "user", self.state)
            self.assertEqual(db.execute("SELECT count(*) FROM outbox").fetchone()[0], 0)

    def test_failed_whatsapp_queues_one_sms_and_only_signed_delivered_status_counts(self):
        sid = "SM" + "c" * 32
        with self.store.connect() as db:
            db.execute("INSERT INTO outbox VALUES ('wa:nudge','user','whatsapp',?,'done',?,1)",
                       (json.dumps({"message_id": "nudge"}), json.dumps({"sid": "wamid.failed"})))
            self.assertTrue(queue_sms_fallback(db, self.store, "wamid.failed", self.now))
            self.assertFalse(queue_sms_fallback(db, self.store, "wamid.failed", self.now))
            self.assertEqual(db.execute("SELECT count(*) FROM outbox WHERE kind='sms'").fetchone()[0], 1)
            db.execute("UPDATE outbox SET status='done',result=? WHERE id='sms-fallback:window'", (json.dumps({"sid": sid}),))
        process_sms_status(self.store, "sms-fallback:window", {"MessageSid": sid, "MessageStatus": "sent"}, self.now)
        with self.store.connect() as db:
            saved = json.loads(db.execute("SELECT state FROM users WHERE id='user'").fetchone()[0])
        self.assertEqual(saved["windows"][0]["attempts"], [])
        process_sms_status(self.store, "sms-fallback:window", {"MessageSid": sid, "MessageStatus": "delivered"}, self.now)
        process_sms_status(self.store, "sms-fallback:window", {"MessageSid": sid, "MessageStatus": "delivered"}, self.now)
        with self.store.connect() as db:
            saved = json.loads(db.execute("SELECT state FROM users WHERE id='user'").fetchone()[0])
        self.assertEqual(len(saved["windows"][0]["attempts"]), 1)
        self.assertEqual(saved["windows"][0]["attempts"][0]["channel"], "sms")

    def test_nightly_reconciliation_includes_authorized_orders_idempotently(self):
        with self.store.connect() as db:
            db.execute("INSERT INTO external_stakes VALUES ('window','user','reference','order',500,'AUTHORIZED',NULL)")
        with patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true"}):
            queue_nightly_reconciliation(self.store, self.now)
            queue_nightly_reconciliation(self.store, self.now)
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM outbox WHERE kind='reconcile'").fetchone()[0], 1)

    def test_release_template_requires_provider_release_receipt(self):
        self.window.update(state="completed", verified_at=self.now.isoformat(), stake_status="CANCELLED")
        with self.store.connect() as db:
            db.execute("INSERT INTO external_stakes VALUES ('window','user','reference','order',500,'AUTHORIZED',NULL)")
        with patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true"}), self.store.connect() as db:
            enqueue(db, "user", self.state)
            self.assertIsNone(db.execute("SELECT 1 FROM outbox WHERE id='wa-release:window'").fetchone())
            db.execute("UPDATE external_stakes SET status='CANCELLED' WHERE window_id='window'")
            enqueue(db, "user", self.state)
            self.assertIsNotNone(db.execute("SELECT 1 FROM outbox WHERE id='wa-release:window'").fetchone())

    def test_weekly_job_writes_local_summary_and_approved_external_template(self):
        job = {"id": "weekly-1", "user_id": "user", "payload": {"commitment_id": "current"}}
        with patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true"}):
            _run_weekly_summary(self.store, job, self.now)
        with self.store.connect() as db:
            saved = json.loads(db.execute("SELECT state FROM users WHERE id='user'").fetchone()[0])
            queued = json.loads(db.execute("SELECT payload FROM outbox WHERE id='wa-summary:weekly-1'").fetchone()[0])
        self.assertTrue(any(e["type"] == "summary.weekly" for e in saved["events"]))
        self.assertEqual(queued["template_name"], "weekly_summary")

    def test_outbox_reconciliation_cannot_roll_back_a_concurrent_terminal_webhook(self):
        with self.store.connect() as db:
            db.execute("INSERT INTO external_stakes VALUES ('window','user','reference','order',500,'AUTHORIZED',NULL)")
            db.execute("INSERT INTO outbox VALUES ('reconcile','user','reconcile',?, 'pending',NULL,1)",
                       (json.dumps({"window_id": "window"}),))
        def stale_get(reference):
            with self.store.connect() as db:
                db.execute("UPDATE external_stakes SET status='CANCELLED' WHERE window_id='window'")
            return {"order_id": "order", "status": "AUTHORIZED"}
        with patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true"}), patch("backend.integrations.PineLabs") as provider:
            provider.return_value.by_reference.side_effect = stale_get
            ExternalRuntime(self.store).process_one()
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT status FROM external_stakes WHERE window_id='window'").fetchone()[0], "CANCELLED")

    def test_capture_rechecks_current_authorization_before_provider_request(self):
        self.window.update(stake_status="CAPTURED", recovery_state="StakeForfeited",
                           grace_deadline=(self.now - timedelta(seconds=1)).isoformat(),
                           attempts=[{"channel": "in_app"}, {"channel": "call"}, {"channel": "whatsapp"}])
        with self.store.connect() as db:
            db.execute("UPDATE users SET state=? WHERE id='user'", (json.dumps(self.state),))
            db.execute("INSERT INTO external_stakes VALUES ('window','user','reference','order',500,'CANCELLED',NULL)")
            db.execute("INSERT INTO outbox VALUES ('capture','user','capture',?,'pending',NULL,1)",
                       (json.dumps({"window_id": "window"}),))
        with patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true"}), patch("backend.integrations.PineLabs") as provider:
            ExternalRuntime(self.store).process_one()
            provider.return_value.capture.assert_not_called()
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT status FROM outbox WHERE id='capture'").fetchone()[0], "blocked")

    def test_cancelled_commitment_cannot_enqueue_a_previously_unqueued_capture(self):
        self.state["commitment"]["status"] = "cancelled"
        self.window.update(stake_status="CAPTURED", recovery_state="StakeForfeited")
        with self.store.connect() as db:
            db.execute("INSERT INTO external_stakes VALUES ('window','user','reference','order',500,'AUTHORIZED',NULL)")
        with patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true"}), self.store.connect() as db:
            enqueue(db, "user", self.state)
            self.assertEqual(db.execute("SELECT count(*) FROM outbox WHERE kind='capture'").fetchone()[0], 0)

    def test_early_sms_receipt_waits_for_matching_send_acknowledgement(self):
        sid = "SM" + "d" * 32
        payload = json.dumps({"window_id": "window", "commitment_id": "current"})
        with self.store.connect() as db:
            db.execute("INSERT INTO outbox VALUES ('sms-race','user','sms',?,'processing',NULL,1)", (payload,))
        result = process_sms_status(self.store, "sms-race", {"MessageSid": sid, "MessageStatus": "delivered"}, self.now)
        self.assertTrue(result["pending_correlation"])
        with self.store.connect() as db:
            saved = json.loads(db.execute("SELECT state FROM users WHERE id='user'").fetchone()[0])
            self.assertEqual(saved["windows"][0]["attempts"], [])
            db.execute("UPDATE outbox SET status='done',result=? WHERE id='sms-race'", (json.dumps({"sid": sid}),))
            from backend.integrations import record_sms_delivery
            record_sms_delivery(db, self.store, "sms-race", {"MessageSid": sid, "MessageStatus": "delivered"}, self.now)
            saved = json.loads(db.execute("SELECT state FROM users WHERE id='user'").fetchone()[0])
        self.assertEqual(len(saved["windows"][0]["attempts"]), 1)


@patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false"})
class AdditionalProviderContracts(unittest.TestCase):
    def test_sms_adapter_uses_configured_recipient_and_delivery_callback(self):
        requests = []
        def handler(request):
            requests.append(request)
            return httpx.Response(201, json={"sid": "SM" + "a" * 32, "status": "queued"})
        config = {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "TWILIO_ACCOUNT_SID": "ACtest", "TWILIO_AUTH_TOKEN": "test",
                  "TWILIO_FROM_NUMBER": "+15551234568", "GRITFIT_TEST_PHONE": "+15551234567"}
        provider = Twilio(config, httpx.Client(transport=httpx.MockTransport(handler)))
        provider.send_sms("+15551234567", "A supportive reminder", "https://gritfit.test/webhooks/twilio/sms")
        values = parse_qs(requests[0].content.decode())
        self.assertEqual(values["StatusCallback"], ["https://gritfit.test/webhooks/twilio/sms"])
        self.assertTrue(requests[0].url.path.endswith("/Messages.json"))

    def test_pine_token_is_cached_until_safety_margin(self):
        calls = []
        def handler(request):
            calls.append(request)
            return httpx.Response(200, json={"access_token": "temporary-token", "expires_in": 120})
        config = {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "PINELABS_CLIENT_ID": "cache-test", "PINELABS_CLIENT_SECRET": "private"}
        provider = PineLabs(config, httpx.Client(transport=httpx.MockTransport(handler)))
        PineLabs._tokens.clear()
        with patch("backend.providers.time.monotonic", return_value=100):
            provider.headers()
        with patch("backend.providers.time.monotonic", return_value=180):
            provider.headers()
        self.assertEqual(len(calls), 1)
        with patch("backend.providers.time.monotonic", return_value=191):
            provider.headers()
        self.assertEqual(len(calls), 2)
        PineLabs._tokens.clear()
