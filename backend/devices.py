import hashlib
import json
import secrets
import time
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, Request
from .domain import DomainError, act, dt, event, get_window, iso, uid, verify


def register_devices(app, store, identity, load, body):
    with store.connect() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS devices (
                id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                name TEXT NOT NULL, token_hash TEXT UNIQUE NOT NULL,
                created_at REAL NOT NULL, last_sync REAL, revoked INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS device_receipts (
                event_id TEXT NOT NULL, device_id TEXT NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
                record_id TEXT, payload_hash TEXT NOT NULL, PRIMARY KEY(event_id, device_id)
            );
        """)

    def device_identity(db, request):
        bearer = request.headers.get("authorization", "")
        if not bearer.startswith("Bearer "):
            raise HTTPException(401, "A paired device token is required.")
        digest = hashlib.sha256(bearer[7:].encode()).hexdigest()
        row = db.execute("SELECT u.*, d.id AS device_id FROM devices d JOIN users u ON d.user_id=u.id WHERE token_hash=? AND revoked=0", (digest,)).fetchone()
        if not row:
            raise HTTPException(401, "Device token is invalid or revoked.")
        return row

    @app.get("/api/devices")
    def devices(request: Request):
        with store.connect() as db:
            row = identity(db, request)
            return {"devices": [dict(d) for d in db.execute("SELECT id,name,created_at,last_sync FROM devices WHERE user_id=? AND revoked=0", (row["id"],)).fetchall()]}

    @app.post("/api/devices/pair")
    def pair(p: dict, request: Request):
        with store.connect() as db:
            row = identity(db, request, True)
            if row["demo"]:
                raise HTTPException(403, "Pair devices in a personal account. Demo clocks do not accept real device data.")
            name = str(p.get("name", "My Android")).strip()
            if not 1 <= len(name) <= 80:
                raise DomainError("Device name must be 1–80 characters.")
            count = db.execute("SELECT count(*) FROM devices WHERE user_id=? AND revoked=0", (row["id"],)).fetchone()[0]
            if count >= 5:
                raise DomainError("You can pair up to five devices. Revoke an old device first.")
            token, device_id = secrets.token_urlsafe(32), uid()
            db.execute("INSERT INTO devices VALUES (?, ?, ?, ?, ?, NULL, 0)", (device_id, row["id"], name, hashlib.sha256(token.encode()).hexdigest(), time.time()))
            return {"id": device_id, "token": token, "name": name}

    @app.delete("/api/devices/{device_id}")
    def revoke(device_id: str, request: Request):
        with store.connect() as db:
            row = identity(db, request, True)
            result = db.execute("UPDATE devices SET revoked=1 WHERE id=? AND user_id=?", (device_id, row["id"]))
            if not result.rowcount:
                raise HTTPException(404, "Device not found.")
            return {"ok": True}

    @app.get("/api/device/windows")
    def windows(request: Request):
        with store.connect() as db:
            row = device_identity(db, request)
            s, now = load(row)
            store.save(db, row["id"], s)
            c = s["commitment"]
            return {"windows": s["windows"] if c and c["status"] == "active" else [], "now": iso(now),
                    "duration_minutes": c["duration_minutes"] if c else 0,
                    "usage_consent": bool(c and c["usage_consent"])}

    @app.post("/api/device/sync")
    def sync(p: dict, request: Request):
        with store.connect() as db:
            row = device_identity(db, request)
            event_id = str(p.get("event_id", ""))
            if not 1 <= len(event_id) <= 160:
                raise DomainError("A unique device event ID is required.")
            digest = hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()
            receipt = db.execute("SELECT * FROM device_receipts WHERE event_id=? AND device_id=?", (event_id, row["device_id"])).fetchone()
            if receipt:
                if receipt["payload_hash"] != digest:
                    raise HTTPException(409, "An event ID cannot be reused for different evidence.")
                return {"ok": True, "duplicate": True}
            s, now = load(row)
            w = get_window(s, p)
            try:
                start, end = dt(str(p.get("starts_at", ""))), dt(str(p.get("ends_at", "")))
                if start.tzinfo is None or end.tzinfo is None:
                    raise ValueError()
            except (ValueError, TypeError):
                raise DomainError("Evidence needs valid timezone-aware start and end timestamps.")
            if end <= start or end > now + timedelta(seconds=5):
                raise DomainError("Evidence cannot be in the future or have a negative duration.")
            record_id = None
            if p.get("type") == "usage":
                if start != dt(w["opens_at"]) or end != dt(w["closes_at"]):
                    raise DomainError("Usage evidence must cover the exact requested session window.")
                try:
                    observed = dt(str(p.get("observed_since", "")))
                    if observed.tzinfo is None:
                        raise ValueError()
                except (ValueError, TypeError):
                    raise DomainError("Device observation start is required.")
                complete = p.get("coverage_complete") is True and observed <= start and now >= end
                act(s, "usage", {"window_id": w["id"], "minutes": p.get("minutes"), "coverage_complete": complete}, now, trusted=True)
                s["usage"][-1]["source"] = "Android paired device (not attested)"
            elif p.get("type") == "workout":
                if p.get("manual") is not False:
                    raise DomainError("Manually entered exercise records are not accepted as device evidence.")
                record_id = str(p.get("record_id", ""))
                if not 1 <= len(record_id) <= 300:
                    raise DomainError("A Health Connect record ID is required.")
                duplicate = db.execute("SELECT 1 FROM device_receipts r JOIN devices d ON r.device_id=d.id WHERE d.user_id=? AND r.record_id=?", (row["id"], record_id)).fetchone()
                if duplicate:
                    raise HTTPException(409, "This workout record was already used for a session.")
                c = s["commitment"]
                if start < dt(w["opens_at"]) or end > dt(w["grace_deadline"]) or (end-start).total_seconds() < c["duration_minutes"]*60:
                    raise DomainError("Workout must meet your minimum duration and fit this session's recovery period.")
                verify(s, w, now, "Health Connect (paired device; not attested)")
            else:
                raise DomainError("Device evidence type must be usage or workout.")
            db.execute("INSERT INTO device_receipts VALUES (?, ?, ?, ?)", (event_id, row["device_id"], record_id, digest))
            db.execute("UPDATE devices SET last_sync=? WHERE id=?", (time.time(), row["device_id"]))
            store.save(db, row["id"], s)
            return {"ok": True, "duplicate": False, "window_state": w["state"]}
