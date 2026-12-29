"""Durable effect outbox and vendor callback boundaries.

External effects are never run in a database transaction. Unknown outcomes
remain uncertain and require reconciliation rather than a blind retry.
"""
import hashlib
import json
import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from urllib.parse import parse_qs, quote
from fastapi import HTTPException, Request
from fastapi.responses import PlainTextResponse, Response
from .domain import DomainError, act, dt, event, get_window, iso, message, uid
from .providers import Gnani, PineLabs, ProviderError, Twilio, WhatsApp
from .jobs import enqueue_job


SCHEMA = """
CREATE TABLE IF NOT EXISTS outbox (
 id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 kind TEXT NOT NULL, payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
 result TEXT, created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS voice_profiles (
 user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
 embedding TEXT NOT NULL, audio BLOB NOT NULL, reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS external_stakes (
 window_id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 reference TEXT UNIQUE NOT NULL, order_id TEXT, amount_paise INTEGER NOT NULL,
 status TEXT NOT NULL, checkout_url TEXT
);
CREATE TABLE IF NOT EXISTS webhook_receipts (
 provider TEXT NOT NULL, id TEXT NOT NULL, received_at REAL NOT NULL,
 PRIMARY KEY(provider,id)
);
CREATE TABLE IF NOT EXISTS call_media (
 id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 expires REAL NOT NULL, window_id TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS call_recordings (
 recording_sid TEXT PRIMARY KEY, call_sid TEXT NOT NULL,
 user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 window_id TEXT NOT NULL, status TEXT NOT NULL, transcript TEXT,
 recorded_at REAL NOT NULL, expires REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS call_recordings_expiry ON call_recordings(expires);
CREATE TABLE IF NOT EXISTS remote_recording_deletions (
 recording_sid TEXT PRIMARY KEY, status TEXT NOT NULL DEFAULT 'pending',
 attempts INTEGER NOT NULL DEFAULT 0, next_attempt REAL NOT NULL,
 created_at REAL NOT NULL, last_error TEXT
);
CREATE TABLE IF NOT EXISTS provider_delivery_status (
 message_id TEXT NOT NULL, status TEXT NOT NULL, received_at REAL NOT NULL,
 user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
 PRIMARY KEY(message_id,status)
);
"""


def queue(db, user_id, key, kind, payload):
    db.execute("INSERT OR IGNORE INTO outbox VALUES (?, ?, ?, ?, 'pending', NULL, ?)",
               (key, user_id, kind, json.dumps(payload), time.time()))


def current_commitment_window(state, window):
    commitment = state.get("commitment") or {}
    if window.get("commitment_id"):
        return window["commitment_id"] == commitment.get("id")
    # Existing databases predate commitment IDs on windows. Their cancelled
    # windows stay historical; a new plan cannot reactivate their effects.
    if commitment.get("created_at") and window.get("closes_at"):
        return dt(window["closes_at"]) >= dt(commitment["created_at"])
    return True


def _outbound_source(state, payload):
    if payload.get("template_name"):
        return {"id": payload.get("message_id"), "direction": "outbound", "external_eligible": True,
                "template_name": payload["template_name"], "window_id": payload.get("window_id"),
                "commitment_id": payload.get("commitment_id")}
    return next((item for item in state.get("messages", []) if item.get("id") == payload.get("message_id")
                 and item.get("direction") == "outbound" and item.get("external_eligible")), None)


def outbound_message_allowed(state, source, now):
    commitment = state.get("commitment") or {}
    if not source or not state.get("external_opt_in") or commitment.get("status") != "active":
        return False
    if source.get("commitment_id") and source["commitment_id"] != commitment.get("id"):
        return False
    template = source.get("template_name", "soft_nudge")
    if template == "weekly_summary":
        return bool(source.get("commitment_id") == commitment.get("id"))
    try:
        window = get_window(state, source)
    except (DomainError, KeyError):
        return False
    if not current_commitment_window(state, window):
        return False
    if template == "release_confirmation":
        return window.get("state") == "completed" and bool(window.get("verified_at"))
    if template == "stake_confirmation":
        return window.get("state") in {"scheduled", "open"} and window.get("stake_status") == "AUTHORIZED"
    if template == "window_reminder":
        return (window.get("state") in {"scheduled", "open"} and window.get("stake_status") == "AUTHORIZED"
                and dt(window["opens_at"]) - timedelta(minutes=10) <= now <= dt(window["closes_at"]))
    return (window.get("state") == "missed" and window.get("stake_status") == "AUTHORIZED"
            and now <= dt(window["grace_deadline"]))


def queue_lifecycle_template(db, user_id, state, template, key, window_id=None):
    commitment = state.get("commitment") or {}
    payload = {"template_name": template, "commitment_id": commitment.get("id"), "window_id": window_id}
    queue(db, user_id, key, "whatsapp", payload)


def enqueue(db, user_id, s):
    if s.get("demo") or not s.get("external_opt_in") or os.environ.get("GRITFIT_ENABLE_EXTERNAL", "").lower() != "true":
        return
    # Stable effect IDs are the idempotency boundary across scheduler restarts.
    consented_at = dt(s["external_consented_at"])
    current = datetime.now(timezone.utc)
    commitment_active = bool(s.get("commitment") and s["commitment"].get("status") == "active")
    if commitment_active:
        for m in s["messages"]:
            if (m["direction"] == "outbound" and m.get("external_eligible") and dt(m["created_at"]) >= consented_at
                    and outbound_message_allowed(s, m, current)):
                queue(db, user_id, "wa:" + m["id"], "whatsapp", {"message_id": m["id"]})
        for intervention in s["interventions"]:
            window = next((w for w in s["windows"] if w["id"] == intervention.get("window_id")), None)
            if (window and current_commitment_window(s, window) and window.get("state") == "missed"
                    and window.get("stake_status") == "AUTHORIZED" and dt(intervention["created_at"]) >= consented_at):
                queue(db, user_id, "call:" + intervention["id"], "call", {"window_id": intervention["window_id"]})
    for w in s["windows"]:
        if commitment_active and current_commitment_window(s, w):
            if w.get("state") in {"scheduled", "open"} and w.get("stake_status") == "AUTHORIZED":
                authorized = db.execute("SELECT 1 FROM external_stakes WHERE window_id=? AND user_id=? AND status='AUTHORIZED'",
                                        (w["id"], user_id)).fetchone()
                if authorized:
                    queue_lifecycle_template(db, user_id, s, "stake_confirmation", "wa-stake:" + w["id"], w["id"])
                if w.get("opens_at") and dt(w["opens_at"]) - timedelta(minutes=10) <= current <= dt(w["closes_at"]):
                    queue_lifecycle_template(db, user_id, s, "window_reminder", "wa-window:" + w["id"], w["id"])
            elif w.get("state") == "completed" and w.get("verified_at") and dt(w["verified_at"]) >= consented_at:
                released = db.execute("SELECT 1 FROM external_stakes WHERE window_id=? AND user_id=? AND status IN ('CANCELLED','VOIDED')",
                                      (w["id"], user_id)).fetchone()
                if released:
                    queue_lifecycle_template(db, user_id, s, "release_confirmation", "wa-release:" + w["id"], w["id"])
        stake = db.execute("SELECT * FROM external_stakes WHERE window_id=? AND user_id=?", (w["id"], user_id)).fetchone()
        if not stake:
            continue
        if stake["status"] in {"CREATED", "PENDING", "UNKNOWN"}:
            hold = db.execute("SELECT status FROM outbox WHERE id=?", ("hold:" + w["id"],)).fetchone()
            if hold and hold["status"] in {"done", "uncertain"}:
                queue(db, user_id, "reconcile:" + w["id"] + ":" + str(int(time.time() // 300)), "reconcile", {"window_id": w["id"]})
        if stake["status"] != "AUTHORIZED":
            continue
        if w["state"] == "completed" or w["state"] == "cancelled":
            queue(db, user_id, "cancel:" + w["id"], "cancel", {"window_id": w["id"]})
        elif commitment_active and current_commitment_window(s, w) and w["recovery_state"] == "StakeForfeited":
            queue(db, user_id, "capture:" + w["id"], "capture", {"window_id": w["id"]})


def record_whatsapp_delivery(db, store, message_id, now):
    statuses = db.execute("SELECT status FROM provider_delivery_status WHERE message_id=?", (message_id,)).fetchall()
    if not any(row["status"] in {"delivered", "read"} for row in statuses):
        return
    jobs = db.execute("SELECT * FROM outbox WHERE kind='whatsapp' AND status IN ('done','processing','uncertain')").fetchall()
    for job in jobs:
        result = json.loads(job["result"] or "{}")
        if result.get("sid") != message_id:
            continue
        row = db.execute("SELECT * FROM users WHERE id=?", (job["user_id"],)).fetchone()
        if not row:
            return
        db.execute("UPDATE provider_delivery_status SET user_id=? WHERE message_id=? AND user_id IS NULL", (row["id"], message_id))
        state = json.loads(row["state"])
        source = _outbound_source(state, json.loads(job["payload"]))
        if not source or not source.get("window_id") or not state.get("external_opt_in"):
            return
        w = next((w for w in state["windows"] if w["id"] == source["window_id"]), None)
        if (not w or not current_commitment_window(state, w) or not state.get("commitment") or state["commitment"]["status"] != "active" or w["state"] != "missed"
                or w["stake_status"] != "AUTHORIZED" or now > dt(w["grace_deadline"])):
            return
        if any(a.get("provider_id") == message_id for a in w["attempts"]):
            return
        w["attempts"].append({"channel": "whatsapp", "provider_id": message_id, "at": iso(now)})
        event(state, "whatsapp.delivered", "A signed WhatsApp delivery receipt was received.", now)
        store.save(db, row["id"], state)
        return


def queue_sms_fallback(db, store, whatsapp_id, now):
    for job in db.execute("SELECT * FROM outbox WHERE kind='whatsapp' AND status IN ('done','processing','uncertain','blocked')"):
        if json.loads(job["result"] or "{}").get("sid") != whatsapp_id and job["id"] != whatsapp_id:
            continue
        user = db.execute("SELECT state FROM users WHERE id=? AND demo=0", (job["user_id"],)).fetchone()
        if not user:
            return False
        state = json.loads(user["state"])
        source = _outbound_source(state, json.loads(job["payload"]))
        if not outbound_message_allowed(state, source, now) or not source.get("window_id"):
            return False
        window = get_window(state, source)
        # An SMS is a recovery fallback, not a second copy of a confirmation.
        if window.get("state") != "missed" or window.get("stake_status") != "AUTHORIZED":
            return False
        if db.execute("SELECT 1 FROM outbox WHERE id=?", ("sms-fallback:" + window["id"],)).fetchone():
            return False
        queue(db, job["user_id"], "sms-fallback:" + window["id"], "sms", {"window_id": window["id"],
              "commitment_id": (state.get("commitment") or {}).get("id")})
        event(state, "sms.fallback_queued", "A failed message has an eligible SMS fallback; delivery is not yet confirmed.", now)
        store.save(db, job["user_id"], state)
        return True
    return False


def process_sms_status(store, job_id, form, now=None):
    now = now or datetime.now(timezone.utc)
    with store.connect() as db:
        return record_sms_delivery(db, store, job_id, form, now)


def record_sms_delivery(db, store, job_id, form, now):
    sid, status = str(form.get("MessageSid", "")), str(form.get("MessageStatus", "")).lower()
    if not re.fullmatch(r"SM[a-fA-F0-9]{32}", sid):
        raise ValueError("Invalid SMS identifier.")
    job = db.execute("SELECT * FROM outbox WHERE id=? AND kind='sms'", (job_id,)).fetchone()
    if not job:
        return {"ignored": "unknown_sms"}
    acknowledged_sid = json.loads(job["result"] or "{}").get("sid")
    if not acknowledged_sid and job["status"] == "processing":
        db.execute("INSERT OR IGNORE INTO provider_delivery_status VALUES (?,?,?,NULL)", (sid, status, now.timestamp()))
        db.execute("DELETE FROM provider_delivery_status WHERE user_id IS NULL AND received_at<?", (now.timestamp() - 86400,))
        return {"pending_correlation": True}
    if acknowledged_sid != sid:
        return {"ignored": "unknown_sms"}
    db.execute("UPDATE provider_delivery_status SET user_id=? WHERE message_id=? AND user_id IS NULL", (job["user_id"], sid))
    inserted = db.execute("INSERT OR IGNORE INTO webhook_receipts VALUES ('twilio_sms',?,?)", (sid + ":" + status, now.timestamp()))
    if not inserted.rowcount:
        return {"duplicate": True}
    user = db.execute("SELECT state FROM users WHERE id=? AND demo=0", (job["user_id"],)).fetchone()
    if not user:
        return {"ignored": "account_unavailable"}
    state, payload = json.loads(user["state"]), json.loads(job["payload"])
    source = dict(payload, template_name="soft_nudge")
    if status == "delivered" and outbound_message_allowed(state, source, now):
        window = get_window(state, payload)
        if not any(a.get("provider_id") == sid for a in window.get("attempts", [])):
            window.setdefault("attempts", []).append({"channel": "sms", "provider_id": sid, "at": iso(now)})
            event(state, "sms.delivered", "A signed SMS delivered receipt was received.", now)
            store.save(db, job["user_id"], state)
    return {"duplicate": False, "status": status}


def queue_nightly_reconciliation(store, now):
    if os.environ.get("GRITFIT_ENABLE_EXTERNAL", "").lower() != "true":
        return 0
    count = 0
    with store.connect() as db:
        for row in db.execute("SELECT e.*,u.state FROM external_stakes e JOIN users u ON e.user_id=u.id "
                              "WHERE u.demo=0 AND e.status IN ('CREATED','ATTEMPTED','PENDING','AUTHORIZED','UNKNOWN')").fetchall():
            state = json.loads(row["state"])
            if state.get("external_opt_in"):
                queue(db, row["user_id"], "nightly-reconcile:" + row["window_id"] + ":" + now.date().isoformat(),
                      "reconcile", {"window_id": row["window_id"]})
                count += 1
    return count


def _workout_self_report(text):
    normalized = re.sub(r"[^\w']+", " ", str(text).lower(), flags=re.UNICODE).strip()
    if not normalized or re.search(r"\b(not|didn't|didnt|haven't|havent|can't|cannot|unable)\b", normalized):
        return False
    return bool(re.search(
        r"^(?:done|completed|finished)(?: my| the| today's| todays)?(?: workout| session| exercise)?$|"
        r"^(?:workout|session|exercise) (?:done|complete|completed|finished)$|"
        r"^i (?:have )?(?:just )?(?:completed|finished|did|worked out|trained)\b",
        normalized,
    ))


def record_whatsapp_inbound(store, message_id, phone, text, now=None):
    """Persist a signed inbound WhatsApp message as a claim, never as completion proof."""
    now = now or datetime.now(timezone.utc)
    text = str(text or "").strip()[:1000]
    phone = "+" + str(phone or "").lstrip("+")
    with store.connect() as db:
        inserted = db.execute(
            "INSERT OR IGNORE INTO webhook_receipts VALUES ('whatsapp', ?, ?)",
            (str(message_id), time.time()),
        )
        if not inserted.rowcount:
            return {"accepted": False, "duplicate": True, "claimed": False}
        if not text:
            return {"accepted": False, "duplicate": False, "claimed": False}
        row = db.execute("SELECT * FROM users WHERE demo=0").fetchall()
        account = None
        for candidate in row:
            state = json.loads(candidate["state"])
            if state.get("external_opt_in") and state.get("external_phone") == phone:
                account = (candidate, state)
                break
        if not account:
            return {"accepted": False, "duplicate": False, "claimed": False}
        row, state = account
        claimed = _workout_self_report(text)
        message(state, text, now, "inbound")
        state["messages"][-1]["channel"] = "whatsapp"
        if claimed:
            event(state, "checkin.claimed", "Signed WhatsApp self-report received; unverified and awaiting separate activity evidence.", now)
            reply = "Your check-in is saved as a self-report. It does not verify a workout or release points; use your session timer or connected activity evidence."
        else:
            event(state, "whatsapp.received", "Signed WhatsApp message saved.", now)
            reply = "Your message is saved in Gritfit."
        message(state, reply, now)
        store.save(db, row["id"], state)
        return {"accepted": True, "duplicate": False, "claimed": claimed}


_PINE_TERMINAL = frozenset({
    "CANCELLED", "VOIDED", "FAILED", "EXPIRED", "SETTLEMENT_REJECTED", "FULLY_REFUNDED",
})
_PINE_FORWARD_TRANSITIONS = {
    # Non-terminal states may skip intermediate notifications because the
    # webhook handler reconciles a current Get Order response.
    "CREATED": {"ATTEMPTED", "PENDING", "AUTHORIZED", "PROCESSED", "SETTLED",
                 "PARTIALLY_REFUNDED", "FULLY_REFUNDED", *_PINE_TERMINAL},
    "ATTEMPTED": {"PENDING", "AUTHORIZED", "PROCESSED", "SETTLED",
                   "PARTIALLY_REFUNDED", "FULLY_REFUNDED", *_PINE_TERMINAL},
    "PENDING": {"AUTHORIZED", "PROCESSED", "SETTLED", "PARTIALLY_REFUNDED",
                "FULLY_REFUNDED", *_PINE_TERMINAL},
    "AUTHORIZED": {"PROCESSED", "SETTLED", "PARTIALLY_REFUNDED", "FULLY_REFUNDED", *_PINE_TERMINAL},
    "PROCESSED": {"SETTLED", "PARTIALLY_REFUNDED", "FULLY_REFUNDED"},
    "SETTLED": {"PARTIALLY_REFUNDED", "FULLY_REFUNDED"},
    "PARTIALLY_REFUNDED": {"FULLY_REFUNDED"},
    "FULLY_REFUNDED": set(),
    "CANCELLED": set(),
    "VOIDED": set(),
    "FAILED": set(),
    "EXPIRED": set(),
    "SETTLEMENT_REJECTED": set(),
}
_PINE_STATUSES = frozenset(_PINE_FORWARD_TRANSITIONS)


def _next_pine_status(current, incoming):
    """Apply only explicit forward transitions; equal-stage states are ordered individually."""
    if current == incoming:
        return current
    if current == "UNKNOWN" or incoming in _PINE_FORWARD_TRANSITIONS.get(current, set()):
        return incoming
    return current


def _pine_status(value):
    value = re.sub(r"[^A-Z]+", "_", str(value or "").upper()).strip("_")
    aliases = {
        "ORDER_CREATED": "CREATED", "ORDER_PENDING": "PENDING", "PAYMENT_PENDING": "PENDING",
        "PAYMENT_AUTHORIZED": "AUTHORIZED", "ORDER_AUTHORIZED": "AUTHORIZED",
        "PAYMENT_CAPTURED": "PROCESSED", "ORDER_CAPTURED": "PROCESSED", "ORDER_PROCESSED": "PROCESSED",
        "CAPTURED": "PROCESSED",
        "ORDER_CANCELLED": "CANCELLED", "ORDER_CANCELED": "CANCELLED",
        "ORDER_SETTLED": "SETTLED", "ORDER_SETTLEMENT_REJECTED": "SETTLEMENT_REJECTED",
        "PAYMENT_ATTEMPTED": "ATTEMPTED",
        "PAYMENT_FAILED": "FAILED", "ORDER_FAILED": "FAILED",
        "ORDER_EXPIRED": "EXPIRED", "PAYMENT_EXPIRED": "EXPIRED",
        "REFUND_PROCESSED": "FULLY_REFUNDED", "REFUND_FAILED": "PROCESSED",
    }
    value = aliases.get(value, value)
    return value if value in _PINE_STATUSES else None


def process_pinelabs_webhook(store, raw, headers, fetch_order=None, now=None):
    """Verify/deduplicate a Pine Labs notice, then apply canonical UAT Get Order state."""
    now = datetime.now(timezone.utc) if now is None else now
    now_epoch = now.timestamp() if isinstance(now, datetime) else float(now)
    secret = os.environ.get("PINELABS_WEBHOOK_SECRET", "")
    webhook_id = headers.get("webhook-id", "")
    timestamp = headers.get("webhook-timestamp", "")
    signature = headers.get("webhook-signature", "")
    if len(raw) > 1_000_000:
        raise HTTPException(413, "Pine Labs webhook body is too large.")
    if not PineLabs.valid_webhook_signature(webhook_id, timestamp, raw, signature, secret, now=now_epoch):
        raise HTTPException(401, "Invalid Pine Labs webhook signature.")
    try:
        payload = json.loads(raw)
    except (ValueError, TypeError):
        raise HTTPException(400, "Invalid Pine Labs webhook JSON.") from None
    if not isinstance(payload, dict):
        raise HTTPException(400, "Invalid Pine Labs webhook payload.")
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    reference = str(data.get("merchant_order_reference") or payload.get("merchant_order_reference") or "")[:100]
    notice_order_id = str(data.get("order_id") or payload.get("order_id") or "")[:120]
    if not reference and not notice_order_id:
        raise HTTPException(400, "Pine Labs webhook is missing its order reference.")

    with store.connect() as db:
        if db.execute("SELECT 1 FROM webhook_receipts WHERE provider='pinelabs' AND id=?", (webhook_id,)).fetchone():
            return {"ok": True, "duplicate": True}
        stake = db.execute("SELECT * FROM external_stakes WHERE reference=?", (reference,)).fetchone() if reference else None
        if not stake and notice_order_id:
            stake = db.execute("SELECT * FROM external_stakes WHERE order_id=?", (notice_order_id,)).fetchone()
        if not stake:
            db.execute("INSERT OR IGNORE INTO webhook_receipts VALUES ('pinelabs', ?, ?)", (webhook_id, time.time()))
            return {"ok": True, "ignored": "unknown_order"}
        if reference and stake["reference"] != reference:
            raise HTTPException(409, "Pine Labs order reference does not match the stored order.")
        if notice_order_id and stake["order_id"] and notice_order_id != stake["order_id"]:
            raise HTTPException(409, "Pine Labs order ID does not match the stored order.")
        stake_snapshot = dict(stake)

    if fetch_order is None:
        provider = PineLabs()
        fetch_order = lambda ref, order_id: provider.get(order_id) if order_id else provider.by_reference(ref)
    try:
        canonical = fetch_order(stake_snapshot["reference"], stake_snapshot["order_id"] or notice_order_id)
    except ProviderError as exc:
        raise HTTPException(503, "Pine Labs UAT reconciliation is unavailable.") from exc
    if not isinstance(canonical, dict):
        raise HTTPException(503, "Pine Labs returned an invalid reconciliation response.")
    status = _pine_status(canonical.get("status"))
    canonical_order_id = str(canonical.get("order_id") or "")[:120]
    if not status:
        with store.connect() as db:
            inserted = db.execute("INSERT OR IGNORE INTO webhook_receipts VALUES ('pinelabs', ?, ?)",
                                  (webhook_id, time.time()))
            if not inserted.rowcount:
                return {"ok": True, "duplicate": True}
        return {"ok": True, "ignored": "unsupported_status"}
    expected_order_id = stake_snapshot["order_id"] or notice_order_id
    if expected_order_id and canonical_order_id and expected_order_id != canonical_order_id:
        raise HTTPException(409, "Pine Labs reconciliation returned a different order ID.")

    with store.connect() as db:
        inserted = db.execute("INSERT OR IGNORE INTO webhook_receipts VALUES ('pinelabs', ?, ?)",
                              (webhook_id, time.time()))
        if not inserted.rowcount:
            return {"ok": True, "duplicate": True}
        stake = db.execute("SELECT * FROM external_stakes WHERE window_id=? AND user_id=?",
                           (stake_snapshot["window_id"], stake_snapshot["user_id"])).fetchone()
        user = db.execute("SELECT state FROM users WHERE id=? AND demo=0", (stake_snapshot["user_id"],)).fetchone()
        if not stake or not user:
            return {"ok": True, "ignored": "order_or_account_removed"}
        current = _pine_status(stake["status"]) or "UNKNOWN"
        effective = _next_pine_status(current, status)
        changed = effective != current
        db.execute("UPDATE external_stakes SET order_id=COALESCE(order_id,?), status=? WHERE window_id=? AND user_id=?",
                   (canonical_order_id or None, effective, stake["window_id"], stake["user_id"]))
        if changed:
            state = json.loads(user["state"])
            event(state, "payment." + effective.lower(),
                  "Pine Labs UAT order status reconciled to " + effective + ". Workout verification and virtual points were not changed.",
                  datetime.fromtimestamp(now_epoch, timezone.utc))
            store.save(db, stake["user_id"], state)
        return {"ok": True, "duplicate": False, "status": effective, "changed": changed}


CALL_RECORDING_MAX_SECONDS = 30
CALL_RECORDING_MAX_BYTES = 2_000_000
_TWILIO_RECORDING_SID = re.compile(r"RE[a-fA-F0-9]{32}\Z")
_TWILIO_CALL_SID = re.compile(r"CA[a-fA-F0-9]{32}\Z")


def call_recording_retention_days():
    try:
        days = int(os.environ.get("GRITFIT_CALL_RETENTION_DAYS", "7"))
    except (TypeError, ValueError):
        return 7
    return min(365, max(1, days))


def queue_remote_recording_delete(db, recording_sid, now=None):
    if not _TWILIO_RECORDING_SID.fullmatch(str(recording_sid or "")):
        return False
    current = time.time() if now is None else (now.timestamp() if isinstance(now, datetime) else float(now))
    db.execute("INSERT OR IGNORE INTO remote_recording_deletions(recording_sid,status,attempts,next_attempt,created_at,last_error) "
               "VALUES(?,'pending',0,?,?,NULL)", (recording_sid, current, current))
    return True


def forget_call_recordings(db, user_id, now=None):
    rows = db.execute("SELECT recording_sid FROM call_recordings WHERE user_id=?", (user_id,)).fetchall()
    for row in rows:
        queue_remote_recording_delete(db, row["recording_sid"], now)
    db.execute("DELETE FROM call_recordings WHERE user_id=?", (user_id,))
    db.execute("UPDATE outbox SET status='blocked' WHERE user_id=? AND kind='recording_transcribe' "
               "AND status IN ('pending','waiting_config')", (user_id,))
    return len(rows)


def cleanup_call_recordings(store, now=None):
    now_epoch = time.time() if now is None else (now.timestamp() if isinstance(now, datetime) else float(now))
    with store.connect() as db:
        rows = db.execute("SELECT recording_sid FROM call_recordings WHERE expires<=?", (now_epoch,)).fetchall()
        for row in rows:
            queue_remote_recording_delete(db, row["recording_sid"], now_epoch)
            db.execute("UPDATE outbox SET status='blocked' WHERE id=? AND status IN ('pending','waiting_config')",
                       ("recording-transcribe:" + row["recording_sid"],))
        db.execute("DELETE FROM call_recordings WHERE expires<=?", (now_epoch,))
        return len(rows)


def _call_recording_is_allowed(state, payload, now):
    commitment = state.get("commitment") or {}
    if (state.get("demo") or not state.get("external_opt_in")
            or state.get("call_recording_consent") is not True
            or commitment.get("status") != "active" or commitment.get("voice_consent") is not True):
        return False
    try:
        window = get_window(state, payload)
    except (DomainError, KeyError, TypeError):
        return False
    return (current_commitment_window(state, window) and window.get("state") == "missed" and window.get("stake_status") == "AUTHORIZED"
            and window.get("recovery_state") in {"VoiceIntervention", "Recommitted"}
            and now <= dt(window["grace_deadline"]))


def apply_transcribed_call_reply(db, store, user_id, recording, state, transcript, now):
    inserted = db.execute("INSERT OR IGNORE INTO webhook_receipts VALUES ('call_transcript',?,?)",
                          (recording["recording_sid"], now.timestamp()))
    if not inserted.rowcount:
        return False
    window = get_window(state, {"window_id": recording["window_id"]})
    safe_event = event(state, "call.completed", "A consented call reply was transcribed. A promise does not verify a workout or release points.", now)
    safe_event.update(recording_sid=recording["recording_sid"], window_id=window["id"], call_sid=recording["call_sid"])
    if re.fullmatch(r"(yes|yes please|i will|i am coming back|i'll come back|हाँ|हां)[.! ]*", transcript.strip().lower()):
        if window.get("recovery_state") != "Recommitted":
            act(state, "recommit", {"window_id": window["id"]}, now)
    store.save(db, user_id, state)
    return True


def process_twilio_recording(store, job_id, form, now=None):
    """Correlate a signed Twilio callback and queue audio processing; never trust its media URL."""
    now = datetime.now(timezone.utc) if now is None else now
    now_epoch = now.timestamp() if isinstance(now, datetime) else float(now)
    recording_sid = str(form.get("RecordingSid", ""))
    call_sid = str(form.get("CallSid", ""))
    if not _TWILIO_RECORDING_SID.fullmatch(recording_sid) or not _TWILIO_CALL_SID.fullmatch(call_sid):
        raise ValueError("Invalid Twilio call or recording identifier.")
    if str(form.get("RecordingStatus", "")).lower() != "completed":
        with store.connect() as db:
            queue_remote_recording_delete(db, recording_sid, now_epoch)
        return {"queued": False, "ignored": "recording_not_completed"}
    try:
        duration = int(form.get("RecordingDuration", ""))
    except (ValueError, TypeError):
        raise ValueError("Invalid Twilio recording duration.") from None
    if not 1 <= duration <= CALL_RECORDING_MAX_SECONDS:
        with store.connect() as db:
            queue_remote_recording_delete(db, recording_sid, now_epoch)
        raise ValueError("Twilio recording duration is outside the allowed limit.")

    with store.connect() as db:
        job = db.execute("SELECT * FROM outbox WHERE id=? AND kind='call'", (job_id,)).fetchone()
        if not job:
            queue_remote_recording_delete(db, recording_sid, now_epoch)
            return {"queued": False, "ignored": "unknown_call"}
        result = json.loads(job["result"] or "{}")
        if result.get("sid") != call_sid or job["status"] not in {"done", "uncertain"}:
            queue_remote_recording_delete(db, recording_sid, now_epoch)
            raise ValueError("Twilio recording does not match the stored call.")
        row = db.execute("SELECT state,demo FROM users WHERE id=?", (job["user_id"],)).fetchone()
        if not row or row["demo"]:
            queue_remote_recording_delete(db, recording_sid, now_epoch)
            return {"queued": False, "ignored": "account_unavailable"}
        state = json.loads(row["state"])
        payload = json.loads(job["payload"])
        if not _call_recording_is_allowed(state, payload, now):
            queue_remote_recording_delete(db, recording_sid, now_epoch)
            db.execute("INSERT OR IGNORE INTO webhook_receipts VALUES ('twilio_recording', ?, ?)",
                       (recording_sid, now_epoch))
            return {"queued": False, "ignored": "consent_or_recovery_changed"}
        inserted = db.execute("INSERT OR IGNORE INTO webhook_receipts VALUES ('twilio_recording', ?, ?)",
                              (recording_sid, now_epoch))
        if not inserted.rowcount:
            return {"queued": False, "duplicate": True}
        expires = now_epoch + call_recording_retention_days() * 86400
        db.execute("INSERT OR IGNORE INTO call_recordings(recording_sid,call_sid,user_id,window_id,status,transcript,recorded_at,expires) "
                   "VALUES(?,?,?,?, 'queued', NULL, ?, ?)",
                   (recording_sid, call_sid, job["user_id"], payload["window_id"], now_epoch, expires))
        queue(db, job["user_id"], "recording-transcribe:" + recording_sid, "recording_transcribe",
              {"recording_sid": recording_sid})
        return {"queued": True, "duplicate": False, "expires_at": expires}


def process_twilio_call_status(store, job_id, form, now=None, receipt_id=None):
    """Apply a signed call callback; only definitive failures can schedule a bounded retry."""
    now = datetime.now(timezone.utc) if now is None else now
    now_epoch = now.timestamp() if isinstance(now, datetime) else float(now)
    call_sid = str(form.get("CallSid", ""))
    status = str(form.get("CallStatus", "")).lower()
    if not _TWILIO_CALL_SID.fullmatch(call_sid):
        raise ValueError("Invalid Twilio call identifier.")
    receipt_id = receipt_id or hashlib.sha256(json.dumps(form, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    with store.connect() as db:
        inserted = db.execute("INSERT OR IGNORE INTO webhook_receipts VALUES ('twilio', ?, ?)",
                              (receipt_id, now_epoch))
        if not inserted.rowcount:
            return {"duplicate": True}
        job = db.execute("SELECT * FROM outbox WHERE id=? AND kind='call'", (job_id,)).fetchone()
        if not job:
            return {"ignored": "unknown_call"}
        result = json.loads(job["result"] or "{}")
        if result.get("sid") != call_sid:
            return {"ignored": "call_sid_mismatch"}
        row = db.execute("SELECT * FROM users WHERE id=? AND demo=0", (job["user_id"],)).fetchone()
        if not row:
            return {"ignored": "account_unavailable"}
        state = json.loads(row["state"])
        try:
            window = get_window(state, json.loads(job["payload"]))
        except (DomainError, KeyError, TypeError):
            return {"ignored": "window_unavailable"}
        commitment = state.get("commitment") or {}
        current_dt = now if isinstance(now, datetime) else datetime.fromtimestamp(now_epoch, timezone.utc)
        eligible = (current_commitment_window(state, window) and state.get("external_opt_in") and commitment.get("status") == "active"
                    and commitment.get("voice_consent") is True and window.get("state") == "missed"
                    and window.get("stake_status") == "AUTHORIZED" and current_dt <= dt(window["grace_deadline"]))
        speech = str(form.get("SpeechResult", "")).strip().lower()
        if (eligible and re.fullmatch(r"(yes|yes please|i will|i am coming back|i'll come back|हाँ|हां)[.! ]*", speech)
                and window.get("recovery_state") != "Recommitted"):
            act(state, "recommit", {"window_id": window["id"]}, current_dt)
        if status == "completed" and eligible and not any(a.get("provider_id") == call_sid for a in window.get("attempts", [])):
            window.setdefault("attempts", []).append({"channel": "call", "provider_id": call_sid, "at": iso(current_dt)})
            event(state, "call.delivered", "A signed Twilio call-completed receipt was received.", current_dt)
        elif status in {"no-answer", "busy", "failed"} and eligible:
            event(state, "call.no_answer", "A signed Twilio callback reported that the reminder did not connect.", current_dt)
            recent = db.execute("SELECT created_at FROM outbox WHERE user_id=? AND kind='call' "
                                "AND status IN ('done','uncertain','processing') AND created_at>? ORDER BY created_at",
                                (row["id"], now_epoch - 7 * 86400)).fetchall()
            deadline = dt(window["grace_deadline"]).timestamp()
            if window.get("recovery_state") == "VoiceIntervention" and len(recent) < 2:
                retry_at = now_epoch + 86400
                if retry_at < deadline:
                    enqueue_job(db, f"call-retry:{window['id']}:1", row["id"], "call_retry",
                                {"window_id": window["id"], "attempt": 1}, retry_at)
                else:
                    _queue_call_fallback(state, window, current_dt)
            elif window.get("recovery_state") == "VoiceIntervention":
                _queue_call_fallback(state, window, current_dt)
        event(state, "call.callback", "Signed voice callback received. A spoken promise does not release a stake.", current_dt)
        store.save(db, row["id"], state)
        return {"duplicate": False, "status": status}


def _queue_call_fallback(state, window, now):
    external = bool(state.get("external_opt_in") and state.get("external_phone") == os.environ.get("GRITFIT_TEST_PHONE"))
    message(state, "The call did not connect. You can reply in Gritfit or WhatsApp when you are ready; a message alone never verifies a workout.",
            now, window_id=window["id"], external_eligible=external)
    if external:
        state["messages"][-1]["template_name"] = "voice_heads_up"
        state["messages"][-1]["template_variables"] = [state.get("name", ""), state["commitment"].get("goal", "")]


def run_call_retry(store, job, now=None):
    now = datetime.now(timezone.utc) if now is None else now
    now_epoch = now.timestamp() if isinstance(now, datetime) else float(now)
    user_id = job.get("user_id")
    payload = job.get("payload", {})
    with store.connect() as db:
        row = db.execute("SELECT state,demo FROM users WHERE id=?", (user_id,)).fetchone() if user_id else None
        if not row or row["demo"]:
            return
        state = json.loads(row["state"])
        try:
            window = get_window(state, payload)
        except (DomainError, KeyError, TypeError):
            return
        commitment = state.get("commitment") or {}
        current_dt = now if isinstance(now, datetime) else datetime.fromtimestamp(now_epoch, timezone.utc)
        retry_eligible = (current_commitment_window(state, window) and state.get("external_opt_in") and commitment.get("status") == "active"
                          and commitment.get("voice_consent") is True and window.get("state") == "missed"
                          and window.get("stake_status") == "AUTHORIZED"
                          and window.get("recovery_state") == "VoiceIntervention")
        if not retry_eligible:
            return
        can_call = current_dt <= dt(window["grace_deadline"])
        calls = db.execute("SELECT created_at FROM outbox WHERE user_id=? AND kind='call' "
                           "AND status IN ('done','uncertain','processing') AND created_at>? ORDER BY created_at",
                           (user_id, now_epoch - 7 * 86400)).fetchall()
        last_day_calls = [r["created_at"] for r in calls if r["created_at"] > now_epoch - 86400]
        if not can_call or len(calls) >= 2 or int(payload.get("attempt", 1)) > 1:
            _queue_call_fallback(state, window, current_dt)
            event(state, "call.fallback", "A reminder call was not retried; an in-app or approved message fallback is available.", current_dt)
            store.save(db, user_id, state)
            return
        local = current_dt.astimezone(ZoneInfo(commitment.get("timezone", "UTC")))
        next_allowed = current_dt.timestamp()
        if local.hour < 8:
            next_allowed = local.replace(hour=8, minute=0, second=0, microsecond=0).astimezone(timezone.utc).timestamp()
        elif local.hour >= 21:
            next_allowed = (local + timedelta(days=1)).replace(hour=8, minute=0, second=0, microsecond=0).astimezone(timezone.utc).timestamp()
        if last_day_calls:
            next_allowed = max(next_allowed, max(last_day_calls) + 86400)
        if next_allowed > now_epoch + 1:
            if next_allowed >= dt(window["grace_deadline"]).timestamp():
                _queue_call_fallback(state, window, current_dt)
                store.save(db, user_id, state)
                return
            key = f"call-retry:{window['id']}:1:defer:{int(next_allowed)}"
            enqueue_job(db, key, user_id, "call_retry", payload, next_allowed)
            return
        queue(db, user_id, f"call-retry:{window['id']}:1", "call", {"window_id": window["id"]})
        event(state, "call.retry_scheduled", "A bounded reminder call retry was queued within consent, quiet-hour and weekly limits.", current_dt)
        store.save(db, user_id, state)


def process_remote_recording_deletions(store, now=None):
    now_epoch = time.time() if now is None else (now.timestamp() if isinstance(now, datetime) else float(now))
    if (os.environ.get("GRITFIT_ENABLE_EXTERNAL", "").lower() != "true"
            or not os.environ.get("TWILIO_ACCOUNT_SID") or not os.environ.get("TWILIO_AUTH_TOKEN")):
        return False
    with store.connect() as db:
        # `next_attempt` doubles as a short lease so a process crash cannot strand a claim.
        db.execute("UPDATE remote_recording_deletions SET status='pending' "
                   "WHERE status='processing' AND next_attempt<=?", (now_epoch,))
        row = db.execute("SELECT * FROM remote_recording_deletions WHERE status='pending' AND next_attempt<=? "
                         "ORDER BY created_at LIMIT 1", (now_epoch,)).fetchone()
        if not row:
            return False
        recording_sid = row["recording_sid"]
        attempts = row["attempts"] + 1
        db.execute("UPDATE remote_recording_deletions SET status='processing',attempts=?,next_attempt=? "
                   "WHERE recording_sid=? AND status='pending'",
                   (attempts, now_epoch + 300, recording_sid))
    try:
        Twilio().delete_recording(recording_sid)
    except Exception as exc:
        with store.connect() as db:
            next_status = "manual" if attempts >= 12 else "pending"
            delay = min(86400, 60 * (2 ** min(attempts, 10)))
            db.execute("UPDATE remote_recording_deletions SET status=?,next_attempt=?,last_error=? WHERE recording_sid=?",
                       (next_status, now_epoch + delay, type(exc).__name__[:80], recording_sid))
    else:
        with store.connect() as db:
            db.execute("DELETE FROM remote_recording_deletions WHERE recording_sid=?", (recording_sid,))
    return True


class ExternalRuntime:
    def __init__(self, store):
        self.store = store

    def process_one(self):
        if os.environ.get("GRITFIT_ENABLE_EXTERNAL", "").lower() != "true":
            return
        if os.environ.get("GNANI_API_KEY") and os.environ.get("TWILIO_ACCOUNT_SID") and os.environ.get("TWILIO_AUTH_TOKEN"):
            with self.store.connect() as db:
                db.execute("UPDATE outbox SET status='pending' WHERE kind='recording_transcribe' AND status='waiting_config'")
                db.execute("UPDATE call_recordings SET status='queued' WHERE status='waiting_provider' AND expires>?", (time.time(),))
        if process_remote_recording_deletions(self.store):
            return
        with self.store.connect() as db:
            job = db.execute("SELECT * FROM outbox WHERE status='pending' ORDER BY created_at LIMIT 1").fetchone()
            if not job:
                return
            db.execute("UPDATE outbox SET status='processing' WHERE id=?", (job["id"],))
            user = db.execute("SELECT * FROM users WHERE id=?", (job["user_id"],)).fetchone()
            if not user:
                return
            s = json.loads(user["state"])
            p = json.loads(job["payload"])
        result, outcome = {}, "done"
        try:
            if s.get("demo") or not s.get("external_opt_in"):
                raise ProviderError("External consent is disabled.")
            phone = s.get("external_phone", "")
            if job["kind"] == "whatsapp":
                # Approved template names, never unrestricted free-form sends.
                source = _outbound_source(s, p)
                current = datetime.now(timezone.utc)
                if (not outbound_message_allowed(s, source, current)
                        or not 8 <= current.astimezone(ZoneInfo(s["commitment"].get("timezone", "UTC"))).hour < 21):
                    raise ProviderError("WhatsApp message is no longer eligible for external delivery.")
                with self.store.connect() as db:
                    day_count = db.execute("SELECT count(*) FROM outbox WHERE user_id=? AND kind IN ('whatsapp','sms') "
                                           "AND id<>? AND status IN ('done','uncertain','processing') AND COALESCE(json_extract(result,'$.sent_at'),created_at)>?",
                                           (user["id"], job["id"], current.timestamp() - 86400)).fetchone()[0]
                    hour_count = db.execute("SELECT count(*) FROM outbox WHERE user_id=? AND kind IN ('whatsapp','sms') "
                                            "AND id<>? AND status IN ('done','uncertain','processing') AND COALESCE(json_extract(result,'$.sent_at'),created_at)>?",
                                            (user["id"], job["id"], current.timestamp() - 3600)).fetchone()[0]
                    if day_count >= 10 or hour_count >= 4:
                        raise ProviderError("External message rate limit reached; use the in-app message.")
                    if source.get("template_name") == "stake_confirmation" and not db.execute(
                            "SELECT 1 FROM external_stakes WHERE user_id=? AND window_id=? AND status='AUTHORIZED'",
                            (user["id"], source.get("window_id"))).fetchone():
                        raise ProviderError("Stake confirmation requires a current authorized UAT order.")
                    if source.get("template_name") == "release_confirmation" and not db.execute(
                            "SELECT 1 FROM external_stakes WHERE user_id=? AND window_id=? AND status IN ('CANCELLED','VOIDED')",
                            (user["id"], source.get("window_id"))).fetchone():
                        raise ProviderError("Release confirmation requires a cancelled or voided UAT order receipt.")
                template = source.get("template_name", "soft_nudge")
                variables = source.get("template_variables")
                if not isinstance(variables, list):
                    variables = [s["name"], s["commitment"]["goal"]]
                result = WhatsApp().send_template(phone, template, variables)
            elif job["kind"] == "sms":
                current = datetime.now(timezone.utc)
                source = dict(p, template_name="soft_nudge")
                if (not outbound_message_allowed(s, source, current)
                        or not 8 <= current.astimezone(ZoneInfo(s["commitment"]["timezone"])).hour < 21):
                    raise ProviderError("SMS fallback is no longer eligible or is outside quiet hours.")
                with self.store.connect() as db:
                    daily = db.execute("SELECT count(*) FROM outbox WHERE user_id=? AND kind IN ('whatsapp','sms') AND id<>? "
                                       "AND status IN ('done','uncertain','processing') AND COALESCE(json_extract(result,'$.sent_at'),created_at)>?",
                                       (user["id"], job["id"], current.timestamp() - 86400)).fetchone()[0]
                    hourly = db.execute("SELECT count(*) FROM outbox WHERE user_id=? AND kind IN ('whatsapp','sms') AND id<>? "
                                        "AND status IN ('done','uncertain','processing') AND COALESCE(json_extract(result,'$.sent_at'),created_at)>?",
                                        (user["id"], job["id"], current.timestamp() - 3600)).fetchone()[0]
                    if daily >= 10 or hourly >= 4:
                        raise ProviderError("External message rate limit reached; use the in-app message.")
                public = os.environ.get("GRITFIT_PUBLIC_URL", "").rstrip("/")
                if not public.startswith("https://"):
                    raise ProviderError("SMS delivery receipts require a public HTTPS callback URL.")
                result = Twilio().send_sms(phone, "Gritfit: Your recovery window is still open. Open the app when you are ready. A reply alone does not verify a workout.",
                                          public + "/webhooks/twilio/sms?job_id=" + quote(job["id"], safe=""))
            elif job["kind"] == "call":
                c = s["commitment"]
                w = get_window(s, p)
                current = dt(s["clock"]) if s["demo"] else datetime.now(timezone.utc)
                local_hour = current.astimezone(ZoneInfo(c["timezone"])).hour
                if not current_commitment_window(s, w) or c["status"] != "active" or w["state"] != "missed" or w["stake_status"] != "AUTHORIZED" or not c["voice_consent"] or w["recovery_state"] != "VoiceIntervention" or not 8 <= local_hour < 21 or current > dt(w["grace_deadline"]):
                    raise ProviderError("Call is no longer allowed by the current recovery state or quiet hours.")
                with self.store.connect() as db:
                    profile = db.execute("SELECT * FROM voice_profiles WHERE user_id=?", (user["id"],)).fetchone()
                    recent_day = db.execute("SELECT count(*) FROM outbox WHERE user_id=? AND kind='call' AND status IN ('done','uncertain','processing') AND id<>? AND created_at>?", (user["id"], job["id"], time.time()-86400)).fetchone()[0]
                    recent_week = db.execute("SELECT count(*) FROM outbox WHERE user_id=? AND kind='call' AND status IN ('done','uncertain','processing') AND id<>? AND created_at>?", (user["id"], job["id"], time.time()-7*86400)).fetchone()[0]
                    if not profile or profile["reason"] != c["reason"] or recent_day or recent_week >= 2:
                        raise ProviderError("Prepare the consented voice profile first; one call per day and two per week are allowed.")
                    public = os.environ.get("GRITFIT_PUBLIC_URL", "").rstrip("/")
                    if not public.startswith("https://"):
                        raise ProviderError("A public HTTPS URL is required for calls.")
                    media_id = secrets.token_urlsafe(32)
                    db.execute("INSERT INTO call_media VALUES (?, ?, ?, ?)", (media_id, user["id"], time.time()+1200, w["id"]))
                callback = public + "/webhooks/twilio?job_id=" + quote(job["id"], safe="")
                recording_callback = (public + "/webhooks/twilio/recording?job_id=" + quote(job["id"], safe="")
                                      if s.get("call_recording_consent") is True else None)
                result = Twilio().call(phone, public + "/media/" + media_id, callback,
                                       recording_callback_url=recording_callback)
            elif job["kind"] == "recording_transcribe":
                recording_sid = str(p.get("recording_sid", ""))
                with self.store.connect() as db:
                    recording = db.execute("SELECT * FROM call_recordings WHERE recording_sid=? AND user_id=?",
                                           (recording_sid, user["id"])).fetchone()
                if (not os.environ.get("GNANI_API_KEY") or not os.environ.get("TWILIO_ACCOUNT_SID")
                        or not os.environ.get("TWILIO_AUTH_TOKEN")):
                    outcome, result = "waiting_config", {"detail": "Call transcription is waiting for Twilio and Gnani configuration."}
                    with self.store.connect() as db:
                        db.execute("UPDATE call_recordings SET status='waiting_provider' WHERE recording_sid=?", (recording_sid,))
                else:
                    if not recording or recording["expires"] <= time.time() or not _call_recording_is_allowed(
                            s, {"window_id": recording["window_id"]}, datetime.now(timezone.utc)):
                        with self.store.connect() as db:
                            queue_remote_recording_delete(db, recording_sid)
                            db.execute("UPDATE call_recordings SET status='revoked' WHERE recording_sid=?", (recording_sid,))
                        raise ProviderError("Call recording consent or recovery eligibility was revoked.")
                    audio, mime = Twilio().download_recording(recording_sid, max_bytes=CALL_RECORDING_MAX_BYTES)
                    with self.store.connect() as db:
                        latest = db.execute("SELECT state FROM users WHERE id=? AND demo=0", (user["id"],)).fetchone()
                        still_allowed = bool(latest and db.execute(
                            "SELECT 1 FROM call_recordings WHERE recording_sid=? AND user_id=? AND expires>?",
                            (recording_sid, user["id"], time.time())).fetchone()
                            and _call_recording_is_allowed(json.loads(latest["state"]),
                                {"window_id": recording["window_id"]}, datetime.now(timezone.utc)))
                    if not still_allowed:
                        del audio
                        with self.store.connect() as db:
                            queue_remote_recording_delete(db, recording_sid)
                        raise ProviderError("Call recording consent changed before transcription.")
                    try:
                        transcript = Gnani().transcribe(audio, mime, s.get("voice_language", "en-IN"))
                    finally:
                        del audio
                    if not isinstance(transcript, str) or not transcript.strip():
                        raise ProviderError("Gnani returned no call transcript.")
                    with self.store.connect() as db:
                        latest = db.execute("SELECT state FROM users WHERE id=? AND demo=0", (user["id"],)).fetchone()
                        row = db.execute("SELECT * FROM call_recordings WHERE recording_sid=? AND user_id=? AND expires>?",
                                         (recording_sid, user["id"], time.time())).fetchone()
                        allowed = bool(latest and row and _call_recording_is_allowed(
                            json.loads(latest["state"]), {"window_id": row["window_id"]}, datetime.now(timezone.utc)))
                        if allowed:
                            db.execute("UPDATE call_recordings SET status='transcribed',transcript=? WHERE recording_sid=?",
                                       (transcript.strip()[:1000], recording_sid))
                            apply_transcribed_call_reply(db, self.store, user["id"], row,
                                                         json.loads(latest["state"]), transcript.strip()[:1000],
                                                         datetime.now(timezone.utc))
                        else:
                            db.execute("DELETE FROM call_recordings WHERE recording_sid=?", (recording_sid,))
                        queue_remote_recording_delete(db, recording_sid)
                    if not allowed:
                        raise ProviderError("Call recording consent changed during transcription.")
                    result = {"status": "transcribed"}
            elif job["kind"] in {"hold", "reconcile", "cancel", "capture"}:
                with self.store.connect() as db:
                    stake = db.execute("SELECT * FROM external_stakes WHERE window_id=? AND user_id=?", (p["window_id"], user["id"])).fetchone()
                if not stake:
                    raise ProviderError("No sandbox stake exists for this session.")
                pine = PineLabs()
                if job["kind"] == "hold":
                    w = get_window(s, p)
                    if not current_commitment_window(s, w) or s["commitment"]["status"] != "active" or w["stake_status"] != "AUTHORIZED" or w["state"] in {"completed", "cancelled"} or time.time() > dt(w["grace_deadline"]).timestamp():
                        raise ProviderError("Sandbox hold blocked because the session was paused, settled or expired.")
                    result = pine.checkout(stake["reference"], stake["amount_paise"], callback_url=os.environ.get("GRITFIT_PUBLIC_URL") or None)
                elif job["kind"] == "reconcile":
                    result = pine.by_reference(stake["reference"])
                elif job["kind"] == "cancel":
                    w = get_window(s, p)
                    if stake["status"] != "AUTHORIZED" or w["state"] not in {"completed", "cancelled"}:
                        raise ProviderError("No completed session or cancellation permits release.")
                    result = pine.cancel(stake["order_id"])
                else:
                    w = get_window(s, p)
                    if not current_commitment_window(s, w) or s["commitment"]["status"] != "active" or stake["status"] != "AUTHORIZED" or w["recovery_state"] != "StakeForfeited" or w["stake_status"] != "CAPTURED" or time.time() <= dt(w["grace_deadline"]).timestamp() or len(w["attempts"]) < 3 or len({a["channel"] for a in w["attempts"]}) < 2:
                        raise ProviderError("Capture is blocked by recovery safeguards.")
                    result = pine.capture(stake["order_id"], stake["amount_paise"], "CAP-" + w["id"])
            else:
                raise ProviderError("Unknown external operation.")
        except ProviderError as exc:
            outcome = "uncertain" if "unknown" in str(exc).lower() else "blocked"
            result = {"detail": str(exc)}
        except Exception:
            outcome, result = "uncertain", {"detail": "Unexpected provider outcome. Reconcile in the provider dashboard before retrying."}
        with self.store.connect() as db:
            if not db.execute("SELECT 1 FROM users WHERE id=?", (user["id"],)).fetchone():
                return
            current = datetime.now(timezone.utc)
            # Store only receipt IDs and state, never tokens or full provider payloads.
            safe = {k: result[k] for k in ("sid", "status", "order_id", "detail") if k in result}
            if job["kind"] in {"whatsapp", "sms"} and outcome in {"done", "uncertain"}:
                safe["sent_at"] = current.timestamp()
            db.execute("UPDATE outbox SET status=?,result=? WHERE id=?", (outcome, json.dumps(safe), job["id"]))
            if job["kind"] == "recording_transcribe" and outcome not in {"done", "waiting_config"}:
                db.execute("UPDATE call_recordings SET status='transcription_failed' WHERE recording_sid=? AND status<>'revoked'",
                           (p.get("recording_sid", ""),))
                queue_remote_recording_delete(db, p.get("recording_sid", ""), current)
            latest = db.execute("SELECT state FROM users WHERE id=?", (user["id"],)).fetchone()
            latest_state = json.loads(latest["state"])
            if job["kind"] == "whatsapp" and outcome == "blocked":
                queue_sms_fallback(db, self.store, job["id"], current)
                latest_state = json.loads(db.execute("SELECT state FROM users WHERE id=?", (user["id"],)).fetchone()["state"])
            if job["kind"] == "call" and outcome == "blocked":
                try:
                    window = get_window(latest_state, p)
                    _queue_call_fallback(latest_state, window, current)
                    event(latest_state, "call.fallback", "A reminder call was unavailable; an in-app or approved message fallback is available.", current)
                except (DomainError, KeyError, TypeError):
                    pass
            if outcome == "done" and job["kind"] in {"hold", "reconcile", "cancel", "capture"}:
                current_stake = db.execute("SELECT status FROM external_stakes WHERE window_id=? AND user_id=?", (p["window_id"], user["id"])).fetchone()
                current_status = _pine_status(current_stake["status"]) or "UNKNOWN"
                status = _next_pine_status(current_status, _pine_status(result.get("status")) or current_status)
                db.execute("UPDATE external_stakes SET order_id=COALESCE(order_id,?),status=?,checkout_url=COALESCE(?,checkout_url) WHERE window_id=? AND user_id=?",
                           (result.get("order_id"), status, result.get("redirect_url") or result.get("challenge_url"), p["window_id"], user["id"]))
            if outcome == "uncertain" and job["kind"] in {"hold", "cancel", "capture"}:
                queue(db, user["id"], "uncertain-reconcile:" + job["id"], "reconcile", {"window_id": p["window_id"]})
            if job["kind"] != "recording_transcribe":
                event(latest_state, "provider." + outcome, job["kind"] + ": " + (safe.get("detail") or "Provider request processed; see connection receipts."), current)
            self.store.save(db, user["id"], latest_state)
            if outcome == "done" and job["kind"] == "whatsapp" and result.get("sid"):
                record_whatsapp_delivery(db, self.store, result["sid"], current)
            if outcome == "done" and job["kind"] == "sms" and result.get("sid"):
                pending = db.execute("SELECT 1 FROM provider_delivery_status WHERE message_id=? AND status='delivered'", (result["sid"],)).fetchone()
                if pending:
                    record_sms_delivery(db, self.store, job["id"], {"MessageSid": result["sid"], "MessageStatus": "delivered"}, current)


def register_integrations(app, store, identity, load, body):
    runtime = ExternalRuntime(store)
    # A process may crash after a provider accepted a request. Do not repeat it.
    with store.connect() as db:
        db.execute("UPDATE outbox SET status='uncertain', result=? WHERE status='processing'", (json.dumps({"detail": "Process restarted during effect. Reconcile before retrying."}),))

    @app.get("/api/integrations/jobs")
    def jobs(request: Request):
        with store.connect() as db:
            row = identity(db, request)
            return {"jobs": [dict(j) for j in db.execute("SELECT id,kind,status,result,created_at FROM outbox WHERE user_id=? ORDER BY created_at DESC LIMIT 50", (row["id"],))],
                    "stakes": [dict(s) for s in db.execute("SELECT window_id,amount_paise,status,checkout_url FROM external_stakes WHERE user_id=?", (row["id"],))]}

    @app.post("/api/integrations/contact")
    def contact(p: dict, request: Request):
        with store.connect() as db:
            row = identity(db, request, True)
            s, now = load(row)
            if s["demo"]:
                raise HTTPException(403, "External connections belong in personal accounts.")
            enabled = p.get("consent") is True
            phone = str(p.get("phone", ""))
            if enabled and (not re.fullmatch(r"\+[1-9]\d{7,14}", phone) or phone != os.environ.get("GRITFIT_TEST_PHONE")):
                raise DomainError("Use the server-configured pilot phone number in international format.")
            if enabled:
                for other in db.execute("SELECT id,state FROM users WHERE id<>? AND demo=0", (row["id"],)):
                    other_state = json.loads(other["state"])
                    if other_state.get("external_opt_in") and other_state.get("external_phone") == phone:
                        raise DomainError("This pilot number is already connected to another account.")
            s.update(external_opt_in=enabled, external_phone=phone if enabled else None, external_consented_at=iso(now))
            if not enabled:
                db.execute("UPDATE outbox SET status='blocked' WHERE user_id=? "
                           "AND status IN ('pending','waiting_config')", (row["id"],))
                db.execute("UPDATE jobs SET status='cancelled',lease_until=NULL,updated_at=? "
                           "WHERE user_id=? AND kind='call_retry' AND status IN ('pending','leased')",
                           (time.time(), row["id"]))
                db.execute("DELETE FROM voice_profiles WHERE user_id=?", (row["id"],))
                db.execute("DELETE FROM call_media WHERE user_id=?", (row["id"],))
                s["call_recording_consent"] = False
                s["ai_consent"] = False
                forget_call_recordings(db, row["id"], now)
            event(s, "integrations.consent", "External pilot sharing enabled." if enabled else "External sharing disabled and cloned profile removed.", now)
            store.save(db, row["id"], s)
            return body(row, s, now)

    @app.post("/api/integrations/gnani/prepare")
    def prepare(p: dict, request: Request):
        with store.connect() as db:
            row = identity(db, request, True)
            s, now = load(row)
            if s["demo"] or not s.get("external_opt_in") or not s["commitment"] or not s["commitment"]["voice_consent"] or p.get("confirm_send_recording") is not True:
                raise DomainError("Enable voice and external sharing consent, then confirm sending your own recording to Gnani.")
            sample = db.execute("SELECT * FROM voice_samples WHERE user_id=?", (row["id"],)).fetchone()
            if not sample:
                raise DomainError("Record your own reason first.")
            proof = s.get("voice_proof")
            if not proof:
                raise DomainError("Re-record your reason using the current ownership phrase before preparing a clone.")
            user_id, reason = row["id"], s["commitment"]["reason"]
            source_hash = hashlib.sha256(sample["content"]).digest()
            revision = s.get("voice_revision")
            consented_at = s.get("external_consented_at")
        try:
            from .audio import normalize_for_gnani
            gnani = Gnani()
            source_audio, source_mime = normalize_for_gnani(sample["content"], sample["mime"])
            transcript = gnani.transcribe(source_audio, source_mime, s.get("voice_language", "en-IN"))
            normalized = re.sub(r"[^a-z ]", " ", transcript.lower())
            if proof["phrase"] not in " ".join(normalized.split()):
                raise DomainError("The ownership phrase could not be confirmed. Re-record your reason and phrase, then try again.")
            embedding = gnani.embedding(source_audio, source_mime)
            audio = gnani.synthesize(reason, embedding, reason)
        except ProviderError as exc:
            raise HTTPException(503, str(exc))
        with store.connect() as db:
            row = identity(db, request, True)
            s, now = load(row)
            current_sample = db.execute("SELECT content FROM voice_samples WHERE user_id=?", (user_id,)).fetchone()
            if row["id"] != user_id or not s.get("external_opt_in") or not s["commitment"]["voice_consent"] or not s["voice_available"] or s.get("voice_revision") != revision or s.get("external_consented_at") != consented_at or not current_sample or not secrets.compare_digest(hashlib.sha256(current_sample["content"]).digest(), source_hash):
                raise DomainError("Consent changed during synthesis. Audio was discarded.")
            db.execute("INSERT OR REPLACE INTO voice_profiles VALUES (?, ?, ?, ?)", (user_id, json.dumps(embedding), audio, reason))
            event(s, "voice.profile_created", "Gnani voice profile prepared from consented original recording.", now)
            store.save(db, user_id, s)
            return body(row, s, now)

    @app.post("/api/integrations/stakes")
    def sandbox_stake(p: dict, request: Request):
        with store.connect() as db:
            row = identity(db, request, True)
            s, now = load(row)
            if s["demo"] or not s.get("external_opt_in") or p.get("sandbox_only") is not True:
                raise DomainError("Sandbox stakes require a personal account, external consent and sandbox confirmation.")
            w = get_window(s, p)
            amount = p.get("amount_paise")
            if type(amount) is not int or not 1 <= amount <= 100000 or w["stake_status"] != "AUTHORIZED":
                raise DomainError("Choose an unsettled session and a sandbox amount of 1–100000 paise.")
            existing = db.execute("SELECT * FROM external_stakes WHERE window_id=? AND user_id=?", (w["id"], row["id"])).fetchone()
            if existing and existing["amount_paise"] != amount:
                raise HTTPException(409, "A different sandbox amount is already registered for this session.")
            if not existing:
                db.execute("INSERT INTO external_stakes VALUES (?, ?, ?, NULL, ?, 'CREATED', NULL)", (w["id"], row["id"], "GF-" + w["id"], amount))
                queue(db, row["id"], "hold:" + w["id"], "hold", {"window_id": w["id"]})
            return {"ok": True, "status": "queued", "sandbox": True}

    @app.post("/api/integrations/stakes/reconcile")
    def reconcile(p: dict, request: Request):
        with store.connect() as db:
            row = identity(db, request, True)
            s, now = load(row)
            w = get_window(s, p)
            if not db.execute("SELECT 1 FROM external_stakes WHERE window_id=? AND user_id=?", (w["id"], row["id"])).fetchone():
                raise DomainError("No sandbox order exists for this session.")
            queue(db, row["id"], "reconcile:" + uid(), "reconcile", {"window_id": w["id"]})
            return {"ok": True}

    @app.get("/webhooks/whatsapp")
    def verify_whatsapp(request: Request):
        token = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")
        if not token or not secrets.compare_digest(request.query_params.get("hub.verify_token", ""), token) or request.query_params.get("hub.mode") != "subscribe":
            raise HTTPException(401, "Invalid verification token.")
        return PlainTextResponse(request.query_params.get("hub.challenge", ""))

    @app.post("/webhooks/pinelabs")
    async def inbound_pinelabs(request: Request):
        return process_pinelabs_webhook(store, await request.body(), request.headers)

    @app.post("/webhooks/whatsapp")
    async def inbound_whatsapp(request: Request):
        raw = await request.body()
        if not WhatsApp.valid_signature(raw, request.headers.get("x-hub-signature-256"), os.environ.get("WHATSAPP_APP_SECRET", "")):
            raise HTTPException(401, "Invalid webhook signature.")
        try:
            payload = json.loads(raw)
        except ValueError:
            raise HTTPException(400, "Invalid JSON.")
        if not isinstance(payload, dict) or not isinstance(payload.get("entry", []), list):
            raise HTTPException(400, "Invalid WhatsApp webhook payload.")
        values = []
        for entry in payload.get("entry", []):
            if not isinstance(entry, dict) or not isinstance(entry.get("changes", []), list):
                raise HTTPException(400, "Invalid WhatsApp webhook entry.")
            for change in entry.get("changes", []):
                if not isinstance(change, dict) or not isinstance(change.get("value", {}), dict):
                    raise HTTPException(400, "Invalid WhatsApp webhook change.")
                value = change.get("value", {})
                if (not isinstance(value.get("messages", []), list)
                        or not isinstance(value.get("statuses", []), list)
                        or any(not isinstance(item, dict) for item in value.get("messages", []))
                        or any(not isinstance(item, dict) for item in value.get("statuses", []))):
                    raise HTTPException(400, "Invalid WhatsApp message or status collection.")
                values.append(value)
        for value in values:
            for m in value.get("messages", []):
                message_id = str(m.get("id", ""))
                if not message_id:
                    continue
                phone = "+" + str(m.get("from", "")).lstrip("+")
                text_payload = m.get("text")
                text = str(text_payload.get("body", ""))[:1000] if isinstance(text_payload, dict) else ""
                record_whatsapp_inbound(store, message_id, phone, text)
            with store.connect() as db:
                for status in value.get("statuses", []):
                    message_id = str(status.get("id", ""))
                    delivery_status = str(status.get("status", "")).lower()
                    received = str(status.get("timestamp", ""))
                    if not message_id or delivery_status not in {"sent", "delivered", "read", "failed"}:
                        continue
                    receipt = f"{message_id}:{delivery_status}:{received}"
                    inserted = db.execute("INSERT OR IGNORE INTO webhook_receipts VALUES ('whatsapp', ?, ?)", (receipt, time.time()))
                    if inserted.rowcount:
                        db.execute("INSERT OR IGNORE INTO provider_delivery_status VALUES (?, ?, ?, NULL)", (message_id, delivery_status, time.time()))
                        db.execute("DELETE FROM provider_delivery_status WHERE user_id IS NULL AND received_at<?", (time.time()-86400,))
                    if delivery_status in {"delivered", "read"}:
                        record_whatsapp_delivery(db, store, message_id, datetime.now(timezone.utc))
                    elif delivery_status == "failed":
                        queue_sms_fallback(db, store, message_id, datetime.now(timezone.utc))
        return {"ok": True}

    @app.post("/webhooks/twilio")
    async def inbound_twilio(request: Request):
        raw = await request.body()
        form_values = parse_qs(raw.decode(errors="replace"), keep_blank_values=True)
        form = {k: v[-1] for k, v in form_values.items()}
        public = os.environ.get("GRITFIT_PUBLIC_URL", "").rstrip("/")
        callback_url = public + "/webhooks/twilio" + ("?" + request.url.query if request.url.query else "")
        if not public or not Twilio.valid_signature(callback_url, form_values, request.headers.get("x-twilio-signature"), os.environ.get("TWILIO_AUTH_TOKEN", "")):
            raise HTTPException(401, "Invalid callback signature.")
        receipt = hashlib.sha256(json.dumps(form_values, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        result = process_twilio_call_status(store, request.query_params.get("job_id", ""), form,
                                           now=datetime.now(timezone.utc), receipt_id=receipt)
        if result.get("ignored") in {"unknown_call", "call_sid_mismatch", "account_unavailable", "window_unavailable"}:
            raise HTTPException(404, "Call callback could not be correlated.")
        return Response('<Response><Say>Thank you. Your next step is waiting in Gritfit.</Say></Response>', media_type="application/xml")

    @app.post("/webhooks/twilio/recording")
    async def inbound_twilio_recording(request: Request):
        raw = await request.body()
        form_values = parse_qs(raw.decode(errors="replace"), keep_blank_values=True)
        form = {key: values[-1] for key, values in form_values.items()}
        public = os.environ.get("GRITFIT_PUBLIC_URL", "").rstrip("/")
        callback_url = public + "/webhooks/twilio/recording" + ("?" + request.url.query if request.url.query else "")
        if not public or not Twilio.valid_signature(callback_url, form_values,
                request.headers.get("x-twilio-signature"), os.environ.get("TWILIO_AUTH_TOKEN", "")):
            raise HTTPException(401, "Invalid recording callback signature.")
        try:
            return process_twilio_recording(store, request.query_params.get("job_id", ""), form)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None

    @app.post("/webhooks/twilio/sms")
    async def inbound_twilio_sms(request: Request):
        form_values = parse_qs((await request.body()).decode(errors="replace"), keep_blank_values=True)
        form = {key: values[-1] for key, values in form_values.items()}
        public = os.environ.get("GRITFIT_PUBLIC_URL", "").rstrip("/")
        callback_url = public + "/webhooks/twilio/sms" + ("?" + request.url.query if request.url.query else "")
        if not public or not Twilio.valid_signature(callback_url, form_values,
                request.headers.get("x-twilio-signature"), os.environ.get("TWILIO_AUTH_TOKEN", "")):
            raise HTTPException(401, "Invalid SMS callback signature.")
        try:
            return process_sms_status(store, request.query_params.get("job_id", ""), form)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None

    @app.get("/media/{media_id}")
    def call_audio(media_id: str):
        with store.connect() as db:
            row = db.execute("SELECT m.*, v.audio, u.state FROM call_media m JOIN voice_profiles v ON m.user_id=v.user_id JOIN users u ON u.id=m.user_id WHERE m.id=? AND m.expires>?", (media_id, time.time())).fetchone()
            s = json.loads(row["state"]) if row else None
            if not s or not s.get("external_opt_in") or not s["commitment"]["voice_consent"]:
                raise HTTPException(404, "Media expired or unavailable.")
            return Response(row["audio"], media_type="audio/wav", headers={"Cache-Control": "no-store"})

    return runtime
