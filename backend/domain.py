"""Recovery rules. No provider, browser, or model can bypass this layer."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class DomainError(ValueError):
    pass


def iso(value):
    return value.astimezone(timezone.utc).isoformat()


def dt(value):
    return datetime.fromisoformat(value)


def uid():
    return uuid4().hex


def empty_state(name):
    return {"name": name, "commitment": None, "windows": [], "messages": [],
            "events": [], "agent_runs": [], "interventions": [], "usage": [],
            "voice_available": False, "call_recording_consent": False,
            "ai_consent": False, "voice_language": "en-IN",
            "demo": False, "clock": None}


def event(s, kind, detail, now):
    e = {"id": uid(), "type": kind, "detail": detail, "created_at": iso(now)}
    s["events"].append(e)
    return e


def message(s, text, now, direction="outbound", window_id=None, external_eligible=False):
    s["messages"].append({"id": uid(), "body": text, "direction": direction,
                          "channel": "in_app", "created_at": iso(now),
                          "window_id": window_id, "external_eligible": external_eligible})


def decision(s, trigger, rule, action, now):
    s["agent_runs"].append({"id": uid(), "event": trigger, "rule": rule,
                            "action": action, "engine": "local-rules-v1", "created_at": iso(now)})


def create_commitment(s, p, now):
    if s["commitment"] and s["commitment"].get("status") != "cancelled":
        raise DomainError("You already have a commitment. Pause or resume it in settings.")
    goal, reason = str(p.get("goal", "")).strip(), str(p.get("reason", "")).strip()
    days = p.get("days", [])
    if not 3 <= len(goal) <= 120 or not 8 <= len(reason) <= 1000:
        raise DomainError("Add a goal (3–120 characters) and your reason (8–1000 characters).")
    if not days or len(days) > 7 or len(set(days)) != len(days) or any(type(d) is not int or d not in range(7) for d in days):
        raise DomainError("Choose at least one day of the week.")
    stake, duration = p.get("stake", 100), p.get("duration_minutes", 20)
    if type(stake) is not int or not 0 <= stake <= 1000:
        raise DomainError("Choose a virtual stake between 0 and 1000 points.")
    if type(duration) is not int or not 5 <= duration <= 180:
        raise DomainError("Session duration must be between 5 and 180 minutes.")
    try:
        zone = ZoneInfo(p.get("timezone", "Asia/Kolkata"))
        hour, minute = map(int, str(p.get("time", "18:00")).split(":"))
        if hour not in range(24) or minute not in range(60):
            raise ValueError()
    except (ValueError, ZoneInfoNotFoundError, TypeError):
        raise DomainError("Choose a valid time and IANA timezone.")
    threshold = p.get("distraction_threshold_percent", 50)
    if type(threshold) is not int or not 10 <= threshold <= 100:
        raise DomainError("Distraction threshold must be a whole percentage from 10 to 100.")
    s["commitment"] = {"id": uid(), "goal": goal, "reason": reason, "days": sorted(days),
                       "time": f"{hour:02d}:{minute:02d}", "timezone": str(zone),
                       "duration_minutes": duration, "stake": stake, "grace_hours": 24,
                       "distraction_threshold_percent": threshold,
                       "distraction_threshold_ratio": threshold / 100,
                       "voice_consent": p.get("voice_consent") is True,
                       "usage_consent": p.get("usage_consent") is True,
                       "gym_checkin_consent": p.get("gym_checkin_consent") is True,
                       "consent_version": "1.0",
                       "consented_at": iso(now), "status": "active", "created_at": iso(now)}
    schedule(s, now)
    event(s, "commitment.created", "Commitment created with virtual points. No money is held or charged.", now)
    message(s, f"You're in, {s['name'].split()[0]}. Your plan is {goal.lower()}, {len(days)} times a week. One missed day doesn't define your week. I'll help you find your way back.", now)


def schedule(s, now):
    c = s["commitment"]
    if not c or c["status"] != "active":
        return
    zone = ZoneInfo(c["timezone"])
    local = now.astimezone(zone)
    hour, minute = map(int, c["time"].split(":"))
    for i in range(15):
        day = (local + timedelta(days=i)).date()
        start = datetime(day.year, day.month, day.day, hour, minute, tzinfo=zone)
        end = start.astimezone(timezone.utc) + timedelta(minutes=c["duration_minutes"])
        key = iso(start)
        if day.weekday() not in c["days"] or end <= now or any(w["opens_at"] == key and (w["state"] != "cancelled" or w.get("recovery_state") == "WaivedByReview") for w in s["windows"]):
            continue
        s["windows"].append({"id": uid(), "commitment_id": c["id"], "opens_at": key, "closes_at": iso(end),
                             "grace_deadline": iso(end + timedelta(hours=24)), "state": "scheduled",
                             "recovery_state": "Scheduled", "stake": c["stake"], "stake_status": "AUTHORIZED",
                             "started_at": None, "verified_at": None, "verification": None,
                             "recovered": False, "attempts": []})
    s["windows"].sort(key=lambda w: w["opens_at"])


def get_window(s, p):
    w = next((w for w in s["windows"] if w["id"] == p.get("window_id")), None)
    if not w:
        raise DomainError("This session does not belong to your account.")
    return w


def drift(s, w, now):
    c = s["commitment"]
    misses = sum(x["state"] == "missed" and dt(x["closes_at"]) <= now for x in s["windows"])
    threshold = c.get("distraction_threshold_ratio", 0.5)
    complete = any(x["window_id"] == w["id"] and x["coverage_complete"] and
                   x["minutes"] > c["duration_minutes"] * threshold for x in s["usage"])
    if misses < 2 and not complete:
        if w["recovery_state"] not in ("SoftNudge", "Recommitted"):
            w["recovery_state"] = "SoftNudge"
            local_hour = now.astimezone(ZoneInfo(c["timezone"])).hour
            message(s, "A missed session is just a missed session. Want to make a little room to move? You have 24 hours to come back to this one.", now,
                    window_id=w["id"], external_eligible=8 <= local_hour < 21)
            w["attempts"].append({"channel": "in_app", "at": iso(now)})
            decision(s, "window.missed", "One miss; no complete trusted distraction evidence.", "soft_nudge", now)
        return
    if w["recovery_state"] in ("VoiceIntervention", "Recommitted", "NoResponse", "StakeForfeited"):
        return
    w["recovery_state"] = "Escalate"
    local_hour = now.astimezone(ZoneInfo(c["timezone"])).hour
    recent_day = any(dt(x["created_at"]) > now - timedelta(hours=24) for x in s["interventions"])
    recent_week = sum(dt(x["created_at"]) > now - timedelta(days=7) for x in s["interventions"])
    if not c["voice_consent"] or not 8 <= local_hour < 21 or recent_day or recent_week >= 2:
        if not w.get("defer_logged"):
            decision(s, "drift.detected", "Voice deferred: consent, quiet hours, or rate limit. Points remain held.", "text_fallback", now)
            message(s, "Looks like finding time has been harder lately. Your reason is still here whenever you're ready. A short recovery session is enough to restart.", now,
                    window_id=w["id"])
            w["defer_logged"] = True
        return
    s["interventions"].append({"id": uid(), "window_id": w["id"], "reason": c["reason"],
                                "created_at": iso(now), "played_at": None})
    w["recovery_state"] = "VoiceIntervention"
    message(s, "Let's come back to what matters to you. Your own words are waiting in your reason card. Listen when you're ready, then choose your next step.", now)
    decision(s, "drift.detected", "Two misses, or one miss plus complete trusted usage over half the exact window.", "offer_voice_reminder", now)
    event(s, "intervention.offered", "In-app reminder offered. No phone call was placed.", now)


def verify(s, w, now, source):
    if w["state"] in ("completed", "cancelled") or w["stake_status"] != "AUTHORIZED":
        raise DomainError("This session has already been settled.")
    if not dt(w["opens_at"]) <= now <= dt(w["grace_deadline"]):
        raise DomainError("Completion must arrive within the session or its 24-hour recovery window.")
    w.update(state="completed", recovery_state="CompletedVerified", stake_status="CANCELLED",
             verified_at=iso(now), verification=source, recovered=now > dt(w["closes_at"]))
    event(s, "checkin.verified", f"{source}: {w['stake']} virtual points released.", now)
    decision(s, "checkin.verified", "Completion evidence exists for this session; only its stake can be released.", "release_stake", now)
    message(s, "You came back. That's what counts. Your session is complete and your virtual points are released.", now)


def tick(s, now):
    c = s["commitment"]
    if not c or c["status"] != "active":
        return
    schedule(s, now)
    for w in s["windows"]:
        if w["state"] == "scheduled" and now >= dt(w["opens_at"]):
            w["state"], w["recovery_state"] = "open", "WindowOpen"
            event(s, "window.opened", "Your session window is open.", now)
        if w["state"] == "open" and now > dt(w["closes_at"]):
            w["state"], w["recovery_state"] = "missed", "Missed"
            event(s, "window.missed", "Window closed without completion evidence.", now)
        if w["state"] == "missed" and now <= dt(w["grace_deadline"]):
            drift(s, w, now)
            # Actual in-app attempts are separated by at least one hour.
            if w["attempts"] and len(w["attempts"]) < 3 and now >= dt(w["attempts"][-1]["at"]) + timedelta(hours=1):
                local_hour = now.astimezone(ZoneInfo(c["timezone"])).hour
                message(s, "There's still time for a recovery session. Your points stay held until completion or a fully guarded settlement.", now,
                        window_id=w["id"], external_eligible=8 <= local_hour < 21)
                w["attempts"].append({"channel": "in_app", "at": iso(now)})
        if w["state"] == "missed" and now > dt(w["grace_deadline"]) and w["recovery_state"] != "Recommitted":
            channels = {a["channel"] for a in w["attempts"]}
            if len(w["attempts"]) >= 3 and len(channels) >= 2 and w["stake_status"] == "AUTHORIZED":
                w["recovery_state"] = "NoResponse"
                act(s, "capture", {"window_id": w["id"]}, now, trusted=True)
        if w["state"] == "missed" and now > dt(w["grace_deadline"]) and w["stake_status"] == "AUTHORIZED":
            w["stake_status"] = "CANCELLED"
            w["recovery_state"] = "ExpiredUnverified"
            event(s, "stake.expired", "The virtual hold expired without exercise verification. Recommitment or insufficient confirmed reminder attempts cannot justify forfeiture.", now)


def act(s, action, p, now, trusted=False):
    c = s["commitment"]
    if not c:
        raise DomainError("Create a commitment first.")
    if action == "pause":
        if c.get("status") != "active":
            raise DomainError("Only an active commitment can be paused.")
        c["status"] = "paused"
        for w in s["windows"]:
            if w["stake_status"] == "AUTHORIZED":
                w["stake_status"], w["state"] = "CANCELLED", "cancelled"
        event(s, "commitment.paused", "Commitment paused; outstanding virtual holds cancelled.", now)
        return
    if action == "cancel":
        if c.get("status") == "cancelled":
            raise DomainError("This commitment is already cancelled.")
        c["status"] = "cancelled"
        for w in s["windows"]:
            if w["stake_status"] == "AUTHORIZED":
                w["stake_status"], w["state"] = "CANCELLED", "cancelled"
        event(s, "commitment.cancelled", "Commitment cancelled; outstanding virtual holds cancelled.", now)
        return
    if action == "resume":
        if c["status"] != "paused":
            raise DomainError("Your commitment is already active.")
        c["status"] = "active"
        # Cancelled holds remain history. Recreate upcoming dates with new IDs.
        schedule(s, now)
        event(s, "commitment.resumed", "Commitment resumed. Future sessions will be scheduled.", now)
        return
    if c["status"] != "active":
        raise DomainError("Resume your commitment before checking in.")
    w = get_window(s, p)
    if action == "capture":
        if not trusted or w["recovery_state"] != "NoResponse" or now <= dt(w["grace_deadline"]) or len(w["attempts"]) < 3 or len({a["channel"] for a in w["attempts"]}) < 2 or w["stake_status"] != "AUTHORIZED":
            raise DomainError("Forfeit blocked: grace, no-response state, retries and two channels are required.")
        w["stake_status"], w["recovery_state"] = "CAPTURED", "StakeForfeited"
        event(s, "stake.forfeited", f"{w['stake']} virtual points forfeited. No real money moved.", now)
        return
    if w["state"] in ("completed", "cancelled") or w["stake_status"] != "AUTHORIZED":
        raise DomainError("This session has already been settled.")
    if action == "checkin":
        event(s, "checkin.claimed", "Self-reported completion; no points released.", now)
        message(s, "Thanks for checking in. This is saved as a self-report. Use the session timer for app completion evidence; a message alone doesn't release points.", now)
    elif action == "start":
        if not dt(w["opens_at"]) <= now <= dt(w["grace_deadline"]) - timedelta(minutes=c["duration_minutes"]):
            raise DomainError("Start within your session or with enough time left in the recovery window.")
        if not w["started_at"]:
            w["started_at"] = iso(now)
            event(s, "session.started", "Server timer started. This records time, not physical exercise.", now)
    elif action == "finish":
        if not w["started_at"] or now < dt(w["started_at"]) + timedelta(minutes=c["duration_minutes"]):
            raise DomainError("Your session timer isn't complete yet. Keep going at your own pace.")
        verify(s, w, now, "App timer (low-assurance evidence)")
    elif action == "verify_demo":
        if not trusted or not s.get("demo"):
            raise DomainError("Simulated verification requires an isolated demo account.")
        verify(s, w, now, "Simulated device evidence (demo only)")
    elif action == "recommit":
        if w["state"] != "missed" or now > dt(w["grace_deadline"]):
            raise DomainError("Recommit during a missed session's recovery window.")
        w["recovery_state"] = "Recommitted"
        event(s, "commitment.recommitted", "Promise recorded. Virtual points stay held until completion.", now)
        message(s, "I'm glad you're coming back. Start a recovery session when you're ready. Your points stay held until you finish.", now)
    elif action == "usage":
        if not c["usage_consent"]:
            raise DomainError("Usage reporting is disabled. You can enable it in settings.")
        minutes = p.get("minutes")
        if type(minutes) not in (int, float) or not 0 <= minutes <= c["duration_minutes"]:
            raise DomainError("Usage minutes cannot exceed the session window or be negative.")
        s["usage"].append({"window_id": w["id"], "minutes": minutes,
                            "coverage_complete": bool(trusted and p.get("coverage_complete")),
                            "source": "demo-device" if trusted else "self-report", "received_at": iso(now)})
        event(s, "usage.received", "Complete demo evidence received." if trusted and p.get("coverage_complete") else "Partial or manual signal; not trusted for escalation.", now)
        if w["state"] == "missed":
            drift(s, w, now)
    elif action == "played":
        if not c["voice_consent"] or (not s["voice_available"] and not s["demo"]):
            raise DomainError("Record your reason and enable voice consent first.")
        intervention = next((x for x in reversed(s["interventions"]) if x["window_id"] == w["id"]), None)
        if not intervention:
            raise DomainError("There is no reminder for this session.")
        if not intervention["played_at"]:
            intervention["played_at"] = iso(now)
            event(s, "reminder.played", "Original voice reminder replay acknowledged in browser (low assurance).", now)
    else:
        raise DomainError("Unknown action.")


def seed_demo(name="Akshit"):
    now = datetime(2026, 12, 7, 12, 35, tzinfo=timezone.utc)
    s = empty_state(name)
    s.update(demo=True, clock=iso(now))
    create_commitment(s, {"goal": "Show up for strength training", "reason": "I want to feel stronger, have more energy, and keep the promise I made to myself.",
                          "days": [0, 2, 4], "time": "18:00", "timezone": "Asia/Kolkata", "duration_minutes": 30,
                          "stake": 100, "voice_consent": True, "usage_consent": True}, now)
    tick(s, now)
    return s
