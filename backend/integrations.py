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
CREATE TABLE IF NOT EXISTS provider_delivery_status (
 message_id TEXT NOT NULL, status TEXT NOT NULL, received_at REAL NOT NULL,
 user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
 PRIMARY KEY(message_id,status)
);
"""


def queue(db, user_id, key, kind, payload):
    db.execute("INSERT OR IGNORE INTO outbox VALUES (?, ?, ?, ?, 'pending', NULL, ?)",
               (key, user_id, kind, json.dumps(payload), time.time()))


def enqueue(db, user_id, s):
    if s.get("demo") or not s.get("external_opt_in") or os.environ.get("GRITFIT_ENABLE_EXTERNAL", "").lower() != "true":
        return
    # Stable effect IDs are the idempotency boundary across scheduler restarts.
    consented_at = dt(s["external_consented_at"])
    for m in s["messages"]:
        if m["direction"] == "outbound" and m.get("external_eligible") and dt(m["created_at"]) >= consented_at:
            queue(db, user_id, "wa:" + m["id"], "whatsapp", {"message_id": m["id"]})
    for intervention in s["interventions"]:
        if dt(intervention["created_at"]) >= consented_at:
            queue(db, user_id, "call:" + intervention["id"], "call", {"window_id": intervention["window_id"]})
    for w in s["windows"]:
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
        elif w["recovery_state"] == "StakeForfeited":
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
        source = next((m for m in state["messages"] if m["id"] == json.loads(job["payload"]).get("message_id") and m.get("external_eligible")), None)
        if not source or not source.get("window_id") or not state.get("external_opt_in"):
            return
        w = next((w for w in state["windows"] if w["id"] == source["window_id"]), None)
        if (not w or not state.get("commitment") or state["commitment"]["status"] != "active" or w["state"] != "missed"
                or w["stake_status"] != "AUTHORIZED" or now > dt(w["grace_deadline"])):
            return
        if any(a.get("provider_id") == message_id for a in w["attempts"]):
            return
        w["attempts"].append({"channel": "whatsapp", "provider_id": message_id, "at": iso(now)})
        event(state, "whatsapp.delivered", "A signed WhatsApp delivery receipt was received.", now)
        store.save(db, row["id"], state)
        return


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


class ExternalRuntime:
    def __init__(self, store):
        self.store = store

    def process_one(self):
        if os.environ.get("GRITFIT_ENABLE_EXTERNAL", "").lower() != "true":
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
                source = next((item for item in s.get("messages", [])
                               if item.get("id") == p.get("message_id")
                               and item.get("direction") == "outbound"
                               and item.get("external_eligible")), None)
                if not source:
                    raise ProviderError("WhatsApp message is no longer eligible for external delivery.")
                template = source.get("template_name", "soft_nudge")
                variables = source.get("template_variables")
                if not isinstance(variables, list):
                    variables = [s["name"], s["commitment"]["goal"]]
                result = WhatsApp().send_template(phone, template, variables)
            elif job["kind"] == "call":
                c = s["commitment"]
                w = get_window(s, p)
                current = dt(s["clock"]) if s["demo"] else datetime.now(timezone.utc)
                local_hour = current.astimezone(ZoneInfo(c["timezone"])).hour
                if c["status"] != "active" or w["state"] != "missed" or w["stake_status"] != "AUTHORIZED" or not c["voice_consent"] or w["recovery_state"] != "VoiceIntervention" or not 8 <= local_hour < 21 or current > dt(w["grace_deadline"]):
                    raise ProviderError("Call is no longer allowed by the current recovery state or quiet hours.")
                with self.store.connect() as db:
                    profile = db.execute("SELECT * FROM voice_profiles WHERE user_id=?", (user["id"],)).fetchone()
                    recent = db.execute("SELECT count(*) FROM outbox WHERE user_id=? AND kind='call' AND status IN ('done','uncertain','processing') AND id<>? AND created_at>?", (user["id"], job["id"], time.time()-86400)).fetchone()[0]
                    if not profile or profile["reason"] != c["reason"] or recent:
                        raise ProviderError("Prepare the consented voice profile first; one call per day is allowed.")
                    public = os.environ.get("GRITFIT_PUBLIC_URL", "").rstrip("/")
                    if not public.startswith("https://"):
                        raise ProviderError("A public HTTPS URL is required for calls.")
                    media_id = secrets.token_urlsafe(32)
                    db.execute("INSERT INTO call_media VALUES (?, ?, ?, ?)", (media_id, user["id"], time.time()+1200, w["id"]))
                result = Twilio().call(phone, public + "/media/" + media_id, public + "/webhooks/twilio?job_id=" + quote(job["id"], safe=""))
            elif job["kind"] in {"hold", "reconcile", "cancel", "capture"}:
                with self.store.connect() as db:
                    stake = db.execute("SELECT * FROM external_stakes WHERE window_id=? AND user_id=?", (p["window_id"], user["id"])).fetchone()
                if not stake:
                    raise ProviderError("No sandbox stake exists for this session.")
                pine = PineLabs()
                if job["kind"] == "hold":
                    w = get_window(s, p)
                    if s["commitment"]["status"] != "active" or w["stake_status"] != "AUTHORIZED" or w["state"] in {"completed", "cancelled"} or time.time() > dt(w["grace_deadline"]).timestamp():
                        raise ProviderError("Sandbox hold blocked because the session was paused, settled or expired.")
                    result = pine.checkout(stake["reference"], stake["amount_paise"], callback_url=os.environ.get("GRITFIT_PUBLIC_URL") or None)
                elif job["kind"] == "reconcile":
                    result = pine.by_reference(stake["reference"])
                elif job["kind"] == "cancel":
                    w = get_window(s, p)
                    if w["state"] not in {"completed", "cancelled"}:
                        raise ProviderError("No completed session or cancellation permits release.")
                    result = pine.cancel(stake["order_id"])
                else:
                    w = get_window(s, p)
                    if w["recovery_state"] != "StakeForfeited" or w["stake_status"] != "CAPTURED" or time.time() <= dt(w["grace_deadline"]).timestamp() or len(w["attempts"]) < 3 or len({a["channel"] for a in w["attempts"]}) < 2:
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
            # Store only receipt IDs and state, never tokens or full provider payloads.
            safe = {k: result[k] for k in ("sid", "status", "order_id", "detail") if k in result}
            db.execute("UPDATE outbox SET status=?,result=? WHERE id=?", (outcome, json.dumps(safe), job["id"]))
            latest = db.execute("SELECT state FROM users WHERE id=?", (user["id"],)).fetchone()
            latest_state = json.loads(latest["state"])
            current = datetime.now(timezone.utc)
            if outcome == "done" and job["kind"] in {"hold", "reconcile", "cancel", "capture"}:
                db.execute("UPDATE external_stakes SET order_id=COALESCE(?,order_id),status=?,checkout_url=? WHERE window_id=? AND user_id=?",
                           (result.get("order_id"), result.get("status", "CREATED" if job["kind"] == "hold" else "UNKNOWN"), result.get("redirect_url") or result.get("challenge_url"), p["window_id"], user["id"]))
            if outcome == "uncertain" and job["kind"] in {"hold", "cancel", "capture"}:
                db.execute("UPDATE external_stakes SET status='UNKNOWN' WHERE window_id=? AND user_id=?", (p["window_id"], user["id"]))
            event(latest_state, "provider." + outcome, job["kind"] + ": " + (safe.get("detail") or "Provider request processed; see connection receipts."), current)
            self.store.save(db, user["id"], latest_state)
            if outcome == "done" and job["kind"] == "whatsapp" and result.get("sid"):
                record_whatsapp_delivery(db, self.store, result["sid"], current)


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
                db.execute("UPDATE outbox SET status='blocked' WHERE user_id=? AND status='pending'", (row["id"],))
                db.execute("DELETE FROM voice_profiles WHERE user_id=?", (row["id"],))
                db.execute("DELETE FROM call_media WHERE user_id=?", (row["id"],))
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
            transcript = gnani.transcribe(source_audio, source_mime)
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
        sid = form.get("CallSid", "")
        receipt = hashlib.sha256(json.dumps(form_values, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        with store.connect() as db:
            inserted = db.execute("INSERT OR IGNORE INTO webhook_receipts VALUES ('twilio', ?, ?)", (receipt, time.time()))
            if inserted.rowcount:
                job_id = request.query_params.get("job_id")
                candidates = db.execute("SELECT * FROM outbox WHERE kind='call' AND id=?", (job_id,)).fetchall() if job_id else db.execute("SELECT * FROM outbox WHERE kind='call' AND status='done'").fetchall()
                for job in candidates:
                    if not job_id and json.loads(job["result"] or "{}").get("sid") != sid:
                        continue
                    row = db.execute("SELECT * FROM users WHERE id=?", (job["user_id"],)).fetchone()
                    if not row:
                        continue
                    s, now = load(row)
                    if not s.get("external_opt_in"):
                        continue
                    w = get_window(s, json.loads(job["payload"]))
                    if (form.get("CallStatus", "").lower() == "completed" and sid
                            and s["commitment"]["status"] == "active" and w["state"] == "missed"
                            and w["stake_status"] == "AUTHORIZED" and now <= dt(w["grace_deadline"])
                            and not any(a.get("provider_id") == sid for a in w["attempts"])):
                        w["attempts"].append({"channel": "call", "provider_id": sid, "at": iso(now)})
                        event(s, "call.delivered", "A signed Twilio call-completed receipt was received.", now)
                    speech = form.get("SpeechResult", "").strip().lower()
                    if re.fullmatch(r"(yes|yes please|i will|i am coming back|i'll come back|हाँ|हां)[.! ]*", speech) and w["state"] == "missed" and w["recovery_state"] != "Recommitted":
                        act(s, "recommit", {"window_id": w["id"]}, now)
                    event(s, "call.callback", "Signed voice callback received. A spoken promise does not release a stake.", now)
                    store.save(db, row["id"], s)
        return Response('<Response><Say>Thank you. Your next step is waiting in Gritfit.</Say></Response>', media_type="application/xml")

    @app.get("/media/{media_id}")
    def call_audio(media_id: str):
        with store.connect() as db:
            row = db.execute("SELECT m.*, v.audio, u.state FROM call_media m JOIN voice_profiles v ON m.user_id=v.user_id JOIN users u ON u.id=m.user_id WHERE m.id=? AND m.expires>?", (media_id, time.time())).fetchone()
            s = json.loads(row["state"]) if row else None
            if not s or not s.get("external_opt_in") or not s["commitment"]["voice_consent"]:
                raise HTTPException(404, "Media expired or unavailable.")
            return Response(row["audio"], media_type="audio/wav", headers={"Cache-Control": "no-store"})

    return runtime
