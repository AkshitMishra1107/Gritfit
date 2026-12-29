import base64
import hashlib
import hmac
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from backend.domain import seed_demo
from backend.integrations import ExternalRuntime, process_pinelabs_webhook, queue, record_whatsapp_inbound
from backend.providers import PineLabs
from backend.store import Store


@patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false"})
class PineWebhookSignature(unittest.TestCase):
    def setUp(self):
        self.secret = base64.b64encode(b"Pine test signing key").decode()
        self.webhook_id = "wh-10001"
        self.timestamp = "1796328000"
        self.raw = b'{"order_id":"order-1","status":"AUTHORIZED"}'
        message = self.webhook_id.encode() + b"." + self.timestamp.encode() + b"." + self.raw
        digest = hmac.new(base64.b64decode(self.secret), message, hashlib.sha256).digest()
        self.signature = "v1," + base64.b64encode(digest).decode()

    def test_valid_signature_uses_decoded_secret_and_raw_payload(self):
        self.assertTrue(PineLabs.valid_webhook_signature(
            self.webhook_id, self.timestamp, self.raw, self.signature, self.secret, now=1796328000))

    def test_signature_rejects_tampering_bad_secret_and_stale_timestamp(self):
        self.assertFalse(PineLabs.valid_webhook_signature(
            self.webhook_id, self.timestamp, self.raw + b" ", self.signature, self.secret, now=1796328000))
        self.assertFalse(PineLabs.valid_webhook_signature(
            self.webhook_id, self.timestamp, self.raw, self.signature, "not-base64", now=1796328000))
        self.assertFalse(PineLabs.valid_webhook_signature(
            self.webhook_id, self.timestamp, self.raw, self.signature, self.secret, now=1796328301))


@patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false"})
class PaymentAndMessageCallbacks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "callbacks.sqlite")
        self.user_id = "callback-user"
        self.state = seed_demo()
        self.state.update(demo=False, external_opt_in=True, external_phone="+911111111111",
                          external_consented_at=self.state["clock"])
        self.window = self.state["windows"][0]
        self.window.update(state="missed", recovery_state="SoftNudge")
        with self.store.connect() as db:
            db.execute("INSERT INTO users VALUES (?, NULL, NULL, ?, 1, 0)",
                       (self.user_id, json.dumps(self.state)))
            db.execute("INSERT INTO external_stakes VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (self.window["id"], self.user_id, "GF-order-1", "order-1", 500,
                        "CREATED", None))

    def tearDown(self):
        self.tmp.cleanup()

    def pine_headers(self, raw, event_id="pine-event-1", timestamp="1796328000"):
        secret = base64.b64encode(b"Pine test signing key").decode()
        signed = event_id.encode() + b"." + timestamp.encode() + b"." + raw
        signature = "v1," + base64.b64encode(hmac.new(base64.b64decode(secret), signed, hashlib.sha256).digest()).decode()
        return {"webhook-id": event_id, "webhook-timestamp": timestamp, "webhook-signature": signature}, secret

    def reconcile_status(self, current, canonical, event_id):
        with self.store.connect() as db:
            db.execute("UPDATE external_stakes SET status=? WHERE window_id=?", (current, self.window["id"]))
        raw = json.dumps({"merchant_order_reference": "GF-order-1", "order_id": "order-1",
                          "status": canonical}, separators=(",", ":")).encode()
        headers, secret = self.pine_headers(raw, event_id)
        with patch.dict(os.environ, {"PINELABS_WEBHOOK_SECRET": secret}):
            return process_pinelabs_webhook(
                self.store, raw, headers,
                lambda reference, order_id: {"order_id": "order-1", "status": canonical},
                now=1796328000)

    def test_pine_bad_signature_is_rejected_before_reconciliation(self):
        raw = b'{"order_id":"order-1","status":"AUTHORIZED"}'
        headers = {"webhook-id": "pine-invalid", "webhook-timestamp": "1796328000",
                   "webhook-signature": "v1,invalid"}
        with patch.dict(os.environ, {"PINELABS_WEBHOOK_SECRET": base64.b64encode(b"key").decode()}):
            with self.assertRaises(HTTPException) as error:
                process_pinelabs_webhook(self.store, raw, headers, lambda *_: self.fail("must reject before lookup"),
                                         now=1796328000)
        self.assertEqual(error.exception.status_code, 401)

    def test_pine_reconciles_canonical_order_once_and_never_releases_virtual_stake(self):
        payload = {"merchant_order_reference": "GF-order-1", "order_id": "order-1", "status": "PENDING"}
        raw = json.dumps(payload, separators=(",", ":")).encode()
        headers, secret = self.pine_headers(raw)
        calls = []

        def canonical(reference, order_id):
            calls.append((reference, order_id))
            return {"order_id": "order-1", "status": "AUTHORIZED"}

        with patch.dict(os.environ, {"PINELABS_WEBHOOK_SECRET": secret}):
            result = process_pinelabs_webhook(self.store, raw, headers, canonical, now=1796328000)
            duplicate = process_pinelabs_webhook(self.store, raw, headers, canonical, now=1796328000)
        self.assertEqual(result["status"], "AUTHORIZED")
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(len(calls), 1)
        with self.store.connect() as db:
            saved_state = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()[0])
            stake = db.execute("SELECT status FROM external_stakes WHERE window_id=?", (self.window["id"],)).fetchone()[0]
        self.assertEqual(stake, "AUTHORIZED")
        saved_window = next(w for w in saved_state["windows"] if w["id"] == self.window["id"])
        self.assertEqual(saved_window["stake_status"], "AUTHORIZED")
        self.assertIsNone(saved_window["verified_at"])
        self.assertTrue(any(e["type"] == "payment.authorized" for e in saved_state["events"]))

    def test_pine_out_of_order_notice_cannot_regress_canonical_status(self):
        with self.store.connect() as db:
            db.execute("UPDATE external_stakes SET status='AUTHORIZED' WHERE window_id=?", (self.window["id"],))
        raw = json.dumps({"merchant_order_reference": "GF-order-1", "order_id": "order-1",
                          "status": "CREATED"}, separators=(",", ":")).encode()
        headers, secret = self.pine_headers(raw, "pine-event-2")
        with patch.dict(os.environ, {"PINELABS_WEBHOOK_SECRET": secret}):
            result = process_pinelabs_webhook(
                self.store, raw, headers, lambda reference, order_id: {"order_id": "order-1", "status": "CREATED"},
                now=1796328000)
        self.assertEqual(result["status"], "AUTHORIZED")
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT status FROM external_stakes WHERE window_id=?",
                                        (self.window["id"],)).fetchone()[0], "AUTHORIZED")

    def test_pine_processed_status_is_supported_and_terminal(self):
        raw = json.dumps({"event_type": "ORDER_PROCESSED", "data": {
            "merchant_order_reference": "GF-order-1", "order_id": "order-1", "status": "AUTHORIZED"
        }}, separators=(",", ":")).encode()
        headers, secret = self.pine_headers(raw, "pine-event-processed")
        with patch.dict(os.environ, {"PINELABS_WEBHOOK_SECRET": secret}):
            result = process_pinelabs_webhook(
                self.store, raw, headers, lambda reference, order_id: {"order_id": "order-1", "status": "PROCESSED"},
                now=1796328000)
        self.assertEqual(result["status"], "PROCESSED")
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT status FROM external_stakes WHERE window_id=?",
                                        (self.window["id"],)).fetchone()[0], "PROCESSED")

    def test_pine_status_transitions_are_explicit_for_equal_stages(self):
        cases = [
            ("PARTIALLY_REFUNDED", "SETTLED", "PARTIALLY_REFUNDED"),
            ("SETTLED", "PARTIALLY_REFUNDED", "PARTIALLY_REFUNDED"),
            ("PROCESSED", "CANCELLED", "PROCESSED"),
            ("CANCELLED", "PROCESSED", "CANCELLED"),
            ("PENDING", "ATTEMPTED", "PENDING"),
            ("ATTEMPTED", "PENDING", "PENDING"),
        ]
        for index, (current, canonical, expected) in enumerate(cases):
            with self.subTest(current=current, canonical=canonical):
                result = self.reconcile_status(current, canonical, f"pine-transition-{index}")
                self.assertEqual(result["status"], expected)

    def test_pine_forward_transitions_and_all_terminal_statuses(self):
        forward = [
            ("PROCESSED", "SETTLED", "SETTLED"),
            ("PARTIALLY_REFUNDED", "FULLY_REFUNDED", "FULLY_REFUNDED"),
            ("AUTHORIZED", "CANCELLED", "CANCELLED"),
        ]
        terminals = ["CANCELLED", "VOIDED", "FAILED", "EXPIRED", "SETTLEMENT_REJECTED", "FULLY_REFUNDED"]
        cases = forward + [(status, "AUTHORIZED", status) for status in terminals]
        for index, (current, canonical, expected) in enumerate(cases):
            with self.subTest(current=current, canonical=canonical):
                result = self.reconcile_status(current, canonical, f"pine-forward-terminal-{index}")
                self.assertEqual(result["status"], expected)

    def test_pine_unknown_order_is_ignored_without_mutation(self):
        raw = json.dumps({"merchant_order_reference": "GF-unknown", "status": "AUTHORIZED"}).encode()
        headers, secret = self.pine_headers(raw, "pine-event-3")
        with patch.dict(os.environ, {"PINELABS_WEBHOOK_SECRET": secret}):
            result = process_pinelabs_webhook(self.store, raw, headers,
                                              lambda reference, order_id: self.fail("unknown orders must not be fetched"),
                                              now=1796328000)
        self.assertTrue(result["ignored"])

    def test_pine_unknown_canonical_status_is_recorded_and_ignored(self):
        raw = json.dumps({"merchant_order_reference": "GF-order-1", "order_id": "order-1",
                          "status": "UNKNOWN"}).encode()
        headers, secret = self.pine_headers(raw, "pine-event-unknown-status")
        with patch.dict(os.environ, {"PINELABS_WEBHOOK_SECRET": secret}):
            result = process_pinelabs_webhook(
                self.store, raw, headers,
                lambda reference, order_id: {"order_id": "order-1", "status": "NEW_PROVIDER_STATUS"},
                now=1796328000)
        self.assertEqual(result["ignored"], "unsupported_status")
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT status FROM external_stakes WHERE window_id=?",
                                        (self.window["id"],)).fetchone()[0], "CREATED")

    def test_signed_whatsapp_self_report_is_claimed_but_not_verified(self):
        result = record_whatsapp_inbound(self.store, "wamid-claim-1", "+911111111111",
                                         "I finished today's workout", now=datetime(2026, 12, 3, tzinfo=timezone.utc))
        self.assertTrue(result["claimed"])
        with self.store.connect() as db:
            saved = json.loads(db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()[0])
        events = [e for e in saved["events"] if e["type"] == "checkin.claimed"]
        self.assertEqual(len(events), 1)
        self.assertIn("unverified", events[0]["detail"].lower())
        saved_window = next(w for w in saved["windows"] if w["id"] == self.window["id"])
        self.assertEqual(saved_window["stake_status"], "AUTHORIZED")
        self.assertIsNone(saved_window["verified_at"])
        self.assertFalse(record_whatsapp_inbound(self.store, "wamid-claim-1", "+911111111111",
                                                 "I finished today's workout")["accepted"])

    def test_approved_message_template_is_selected_from_message_record(self):
        state = json.loads(json.dumps(self.state))
        state["windows"][0].update(state="completed", verified_at=datetime.now(timezone.utc).isoformat())
        state["messages"] = [{"id": "message-1", "direction": "outbound", "created_at": state["clock"],
                               "external_eligible": True, "window_id": self.window["id"],
                               "template_name": "release_confirmation", "template_variables": ["Asha", "strength"]}]
        with self.store.connect() as db:
            db.execute("UPDATE users SET state=? WHERE id=?", (json.dumps(state), self.user_id))
            db.execute("UPDATE external_stakes SET status='CANCELLED' WHERE window_id=?", (self.window["id"],))
            queue(db, self.user_id, "wa:message-1", "whatsapp", {"message_id": "message-1"})

        class CaptureTemplate:
            def __init__(self):
                self.sent = None

            def send_template(self, to, template, variables):
                self.sent = (to, template, variables)
                return {"sid": "wamid-accepted", "status": "accepted"}

        provider = CaptureTemplate()
        with patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false", "GRITFIT_ENABLE_EXTERNAL": "true", "GRITFIT_TEST_PHONE": "+911111111111"}), \
                patch("backend.integrations.WhatsApp", return_value=provider):
            with patch("backend.integrations.datetime") as clock:
                clock.now.return_value = datetime.now(timezone.utc).replace(hour=12)
                ExternalRuntime(self.store).process_one()
        self.assertEqual(provider.sent, ("+911111111111", "release_confirmation", ["Asha", "strength"]))


if __name__ == "__main__":
    unittest.main()
