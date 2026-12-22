"""Free Android notifications: permission-based, quiet-hour bounded and deduplicated."""
from datetime import timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException, Request

from .domain import dt, event, iso


def eligible_reminders(state, now):
    commitment = state.get("commitment")
    if state.get("demo") or not commitment or commitment["status"] != "active":
        return []
    if not 8 <= now.astimezone(ZoneInfo(commitment["timezone"])).hour < 21:
        return []
    reminders = []
    for window in state["windows"]:
        if window["stake_status"] != "AUTHORIZED":
            continue
        if window["state"] == "open":
            reminders.append({"id": "open:" + window["id"], "window_id": window["id"],
                              "title": "A little time for yourself", "body": "Your Gritfit session is open. Start when you are ready.",
                              "route": "home"})
        elif window["state"] == "missed" and now <= dt(window["grace_deadline"]):
            intervention = next((item for item in reversed(state.get("interventions", []))
                                 if item["window_id"] == window["id"] and not item.get("played_at")
                                 and dt(item["created_at"]) >= now - timedelta(days=1)), None)
            if window["recovery_state"] == "Recommitted":
                continue
            voice = bool(intervention and commitment.get("voice_consent"))
            reminder = {"id": ("voice:" + intervention["id"] if voice else "recovery:" + window["id"]),
                        "window_id": window["id"], "title": "Your reason is still here",
                        "body": "There is still time to come back. Open Gritfit for your recovery session.", "route": "coach"}
            if voice:
                reminder["voice_text"] = commitment["reason"][:1000]
            reminders.append(reminder)
    return reminders[-3:]


def register_reminders(app, store, device_identity, load):
    with store.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS device_reminders (
            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            reminder_id TEXT NOT NULL, device_id TEXT, delivered_at TEXT NOT NULL,
            PRIMARY KEY(user_id, reminder_id))""")

    @app.get("/api/device/reminders")
    def reminders(request: Request):
        with store.connect() as db:
            row = device_identity(db, request)
            state, now = load(row)
            store.save(db, row["id"], state)
            seen = {item[0] for item in db.execute("SELECT reminder_id FROM device_reminders WHERE user_id=?", (row["id"],))}
            items = [item for item in eligible_reminders(state, now) if item["id"] not in seen]
            return {"reminders": items, "now": iso(now), "timezone": (state.get("commitment") or {}).get("timezone", "UTC")}

    @app.post("/api/device/reminders/ack")
    def acknowledge(payload: dict, request: Request):
        reminder_id = payload.get("id")
        if not isinstance(reminder_id, str) or not 1 <= len(reminder_id) <= 180:
            raise HTTPException(400, "Choose a current reminder to acknowledge.")
        with store.connect() as db:
            row = device_identity(db, request)
            state, now = load(row)
            if db.execute("SELECT 1 FROM device_reminders WHERE user_id=? AND reminder_id=?", (row["id"], reminder_id)).fetchone():
                return {"ok": True, "duplicate": True}
            reminder = next((item for item in eligible_reminders(state, now) if item["id"] == reminder_id), None)
            if not reminder:
                raise HTTPException(409, "This reminder is no longer eligible. Refresh the current reminders.")
            db.execute("INSERT INTO device_reminders VALUES(?,?,?,?)", (row["id"], reminder_id, row["device_id"], iso(now)))
            window = next(item for item in state["windows"] if item["id"] == reminder["window_id"])
            if window["state"] == "missed":
                window["attempts"].append({"channel": "android_notification", "at": iso(now)})
            event(state, "notification.delivered", "An Android device reported displaying a reminder; this does not prove it was read or that exercise occurred.", now)
            store.save(db, row["id"], state)
            return {"ok": True, "duplicate": False}
