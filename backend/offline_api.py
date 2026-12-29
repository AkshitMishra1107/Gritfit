"""Single-profile Android engine. Only the standard library and pure rules load.

Kotlin owns encrypted persistence, UI-origin checks and OS permissions. It must
set ``native`` itself for device-worker requests, never trust that flag from JS.
No network client, server, API key or account service is imported here.
"""
import base64
import binascii
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import secrets
from zoneinfo import ZoneInfo

from .domain import DomainError, act, create_commitment, dt, empty_state, event, get_window, iso, message, tick, uid, verify
from .insights import summarize
from .local_coach import local_reply
from . import commitment_v4 as v4


FORMAT = "gritfit-local-v1"
MAX_JSON = 12_000_000
MAX_AUDIO = 2_000_000
VOICE_DAYS = 30
AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/mp4", "audio/wav", "audio/mpeg", "audio/aac", "audio/3gpp", "audio/amr", "audio/x-wav", "audio/flac"}


class ApiError(ValueError):
    def __init__(self, status, detail):
        self.status, self.detail = status, detail


def _empty():
    return {"version": 1, "profile": None, "state": None, "voice": None,
            "device_receipts": {}, "workout_receipts": [], "reminder_receipts": {}, "last_sync": None}


def _time(value):
    if not isinstance(value, str):
        raise DomainError("Use a timezone-aware timestamp.")
    result = dt(value)
    if result.tzinfo is None:
        raise DomainError("Use a timezone-aware timestamp.")
    return result.astimezone(timezone.utc)


def _name(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 80:
        raise DomainError("Choose a name of 1–80 characters.")
    return value.strip()


def _audio(encoded, mime):
    if not isinstance(encoded, str) or len(encoded) > 2_666_672 or mime not in AUDIO_TYPES:
        raise DomainError("Choose an audio recording under 2 MB in a supported format.")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise DomainError("The audio recording could not be read.") from None
    if not 100 <= len(raw) <= MAX_AUDIO:
        raise DomainError("Choose an audio recording between 100 bytes and 2 MB.")
    return raw


def _state_body(workspace, now):
    profile, state = workspace["profile"], workspace["state"]
    if state.get("experience_v8"):
        from . import routines_v8
        return routines_v8.body(workspace, now)
    v4.defaults(state)
    if (state.get("commitment") or {}).get("schema_version") == 4:
        return v4.body(workspace, now)
    commitment = state.get("commitment") or {}
    current = [w for w in state["windows"] if w.get("commitment_id") == commitment.get("id")]
    misses = sum(w["state"] == "missed" for w in current)
    available = any(w.get("recovery_state") in {"Escalate", "VoiceIntervention", "Recommitted"}
                    and w.get("stake_status") == "AUTHORIZED" and _time(w["grace_deadline"]) >= now for w in current)
    state["recovery_coach_available"] = bool(available or misses >= 2)
    return {"state": state, "csrf": "local", "now": iso(now), "free_only": True, "on_device": True,
            "user": {"id": profile["id"], "name": state["name"], "email": None, "demo": False, "admin": False}}


def _expire_voice(workspace, now):
    voice = workspace.get("voice")
    if voice and _time(voice["created_at"]) <= now - timedelta(days=VOICE_DAYS):
        _forget_voice(workspace)
        event(workspace["state"], "voice.expired", "The saved recording expired after 30 days and was deleted from this phone.", now)


def _forget_voice(workspace):
    workspace["voice"] = None
    if workspace.get("state"):
        workspace["state"]["voice_available"] = False
        workspace["state"].pop("voice_proof", None)
        workspace["state"].pop("voice_challenge", None)
        workspace["state"]["voice_revision"] = uid()


def _reminders(state, now):
    commitment = state.get("commitment")
    if not commitment or commitment["status"] != "active" or not 8 <= now.astimezone(ZoneInfo(commitment["timezone"])).hour < 21:
        return []
    result = []
    for window in state["windows"]:
        if window.get("commitment_id") != commitment["id"] or window["stake_status"] != "AUTHORIZED":
            continue
        if window["state"] == "open":
            result.append({"id": "open:" + window["id"], "window_id": window["id"], "title": "A little time for yourself",
                           "body": "Your Gritfit session is open. Start when you are ready.", "route": "home"})
        elif window["state"] == "missed" and now <= _time(window["grace_deadline"]) and window["recovery_state"] != "Recommitted":
            intervention = next((i for i in reversed(state["interventions"]) if i["window_id"] == window["id"]
                                 and not i.get("played_at") and _time(i["created_at"]) >= now-timedelta(days=1)), None)
            voice = bool(intervention and commitment.get("voice_consent"))
            reminder = {"id": "voice:" + intervention["id"] if voice else "recovery:" + window["id"],
                        "window_id": window["id"], "title": "Your reason is still here",
                        "body": "There is still time to come back. Open Gritfit for your recovery session.", "route": "coach"}
            if voice:
                reminder["voice_text"] = commitment["reason"]
            result.append(reminder)
    return result[-3:]


def _sync(workspace, payload, now):
    state = workspace["state"]
    identifier = payload.get("event_id")
    if not isinstance(identifier, str) or not 1 <= len(identifier) <= 160:
        raise DomainError("A unique device event ID is required.")
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    prior = workspace["device_receipts"].get(identifier)
    if prior:
        if prior != digest:
            raise ApiError(409, "An event ID cannot be reused for different evidence.")
        return {"ok": True, "duplicate": True}
    window = get_window(state, payload)
    commitment = state.get("commitment") or {}
    if commitment.get("status") != "active" or window.get("commitment_id") != commitment.get("id"):
        raise DomainError("Evidence must belong to the current active commitment.")
    start, end = _time(payload.get("starts_at")), _time(payload.get("ends_at"))
    if end <= start or end > now+timedelta(seconds=5):
        raise DomainError("Evidence cannot be in the future or have a negative duration.")
    if payload.get("type") == "usage":
        if start != _time(window["opens_at"]) or end != _time(window["closes_at"]):
            raise DomainError("Usage must cover the exact requested session window.")
        observed = _time(payload.get("observed_since"))
        complete = payload.get("coverage_complete") is True and observed <= start and now >= end
        act(state, "usage", {"window_id": window["id"], "minutes": payload.get("minutes"), "coverage_complete": complete}, now, trusted=True)
        state["usage"][-1]["source"] = "Android on-device usage (not attested)"
        state["events"][-1]["detail"] = "Exact-window Android usage received." if complete else "Partial Android observation; not enough evidence for escalation."
    elif payload.get("type") == "workout":
        if payload.get("manual") is not False:
            raise DomainError("Manually entered exercise records do not verify a workout.")
        record_id = payload.get("record_id")
        if not isinstance(record_id, str) or not 1 <= len(record_id) <= 300:
            raise DomainError("A Health Connect record ID is required.")
        if record_id in workspace["workout_receipts"]:
            raise ApiError(409, "This workout record has already been used.")
        if start < _time(window["opens_at"]) or end > _time(window["grace_deadline"]) or (end-start).total_seconds() < commitment["duration_minutes"]*60:
            raise DomainError("The workout must meet your minimum duration and fit this session's recovery window.")
        verify(state, window, now, "Health Connect (on-device; not attested)")
        workspace["workout_receipts"].append(record_id)
    else:
        raise DomainError("Device evidence must be usage or workout.")
    workspace["device_receipts"][identifier] = digest
    workspace["last_sync"] = iso(now)
    return {"ok": True, "duplicate": False, "window_state": window["state"]}


def _settings(workspace, payload, now):
    state = workspace["state"]
    if "name" in payload:
        name = _name(payload["name"])
        state["name"] = name; workspace["profile"]["name"] = name
    if payload.get("ai_consent") is True or payload.get("call_recording_consent") is True or payload.get("external_opt_in") is True:
        raise DomainError("This app runs on your phone. External AI, telephone recording and paid providers are unavailable.")
    if "voice_language" in payload:
        if payload["voice_language"] not in {"en-IN", "hi-IN"}:
            raise DomainError("Choose English or Hindi.")
        state["voice_language"] = payload["voice_language"]
    commitment = state.get("commitment")
    if commitment:
        threshold = payload.get("distraction_threshold_percent", commitment["distraction_threshold_percent"])
        if type(threshold) is not int or not 10 <= threshold <= 100:
            raise DomainError("Choose a distraction threshold from 10 to 100 percent.")
        commitment.update(distraction_threshold_percent=threshold, distraction_threshold_ratio=threshold/100)
        for key in ("voice_consent", "usage_consent", "gym_checkin_consent"):
            if key in payload:
                if type(payload[key]) is not bool:
                    raise DomainError("Consent must be on or off.")
                commitment[key] = payload[key]
        if payload.get("voice_consent") is False:
            _forget_voice(workspace)
        if payload.get("usage_consent") is False:
            state["usage"] = []
    event(state, "settings.updated", "Your preferences were saved on this phone.", now)


def _export(workspace, now):
    return {"format": FORMAT, "version": 1, "exported_at": iso(now),
            "profile": deepcopy(workspace["profile"]), "state": deepcopy(workspace["state"]),
            "voice": deepcopy(workspace.get("voice")), "device_receipts": dict(workspace["device_receipts"]),
            "workout_receipts": list(workspace["workout_receipts"]), "reminder_receipts": dict(workspace["reminder_receipts"])}


def _validate_backup(backup, now):
    if not isinstance(backup, dict) or backup.get("format") != FORMAT or backup.get("version") != 1:
        raise DomainError("Choose a Gritfit local backup in gritfit-local-v1 format.")
    state, profile = backup.get("state"), backup.get("profile")
    if not isinstance(state, dict) or not isinstance(profile, dict):
        raise DomainError("The backup needs a local profile and saved state.")
    name = _name(profile.get("name"))
    result = _empty()
    result["profile"] = {"id": uid(), "name": name, "created_at": iso(now)}
    clean = empty_state(name)
    commitment = state.get("commitment")
    if commitment is not None:
        if not isinstance(commitment, dict):
            raise DomainError("The saved commitment is invalid.")
        probe = empty_state(name); create_commitment(probe, commitment, now)
        clean["commitment"] = probe["commitment"]
        identifier = commitment.get("id")
        if not isinstance(identifier, str) or not 1 <= len(identifier) <= 100 or commitment.get("status") not in {"active", "paused", "cancelled"}:
            raise DomainError("The saved commitment is invalid.")
        clean["commitment"].update(id=identifier, status=commitment["status"], created_at=iso(_time(commitment.get("created_at"))))
    limits = {"windows": 5000, "messages": 10000, "events": 15000, "agent_runs": 10000, "interventions": 5000, "usage": 10000}
    for key, maximum in limits.items():
        value = state.get(key, [])
        if not isinstance(value, list) or len(value) > maximum or any(not isinstance(item, dict) for item in value):
            raise DomainError("The backup contains invalid or oversized history.")
        clean[key] = deepcopy(value)
    if clean["windows"] and not clean["commitment"]:
        raise DomainError("Session history requires a saved commitment.")
    seen = set()
    for window in clean["windows"]:
        identifier = window.get("id")
        if not isinstance(identifier, str) or not 1 <= len(identifier) <= 100 or identifier in seen:
            raise DomainError("The backup contains invalid or repeated session IDs.")
        seen.add(identifier)
        if window.get("state") not in {"scheduled", "open", "missed", "completed", "cancelled"} or window.get("stake_status") not in {"AUTHORIZED", "CANCELLED", "CAPTURED"}:
            raise DomainError("The backup contains an invalid session outcome.")
        if type(window.get("stake")) is not int or not 0 <= window["stake"] <= 1000:
            raise DomainError("The backup contains an invalid virtual stake.")
        opens, closes, deadline = (_time(window.get(key)) for key in ("opens_at", "closes_at", "grace_deadline"))
        if not opens < closes <= deadline or deadline > closes+timedelta(hours=24):
            raise DomainError("The backup contains invalid session times.")
        if not isinstance(window.get("recovery_state"), str) or len(window["recovery_state"]) > 60 or not isinstance(window.get("commitment_id"), str):
            raise DomainError("The backup contains an invalid recovery state.")
        for key in ("started_at", "verified_at"):
            if window.get(key) is not None:
                _time(window[key])
        attempts = window.get("attempts")
        if not isinstance(attempts, list) or len(attempts) > 100:
            raise DomainError("The backup contains invalid reminder attempts.")
        for attempt in attempts:
            if not isinstance(attempt, dict) or attempt.get("channel") not in {"in_app", "android_notification", "call", "whatsapp", "sms"}:
                raise DomainError("The backup contains an invalid reminder attempt.")
            _time(attempt.get("at"))
        if window.get("verified_at"):
            window["verification"] = "Imported backup evidence (not independently verified)"
    for usage in clean["usage"]:
        if usage.get("window_id") not in seen or type(usage.get("minutes")) not in {int, float} or not math.isfinite(usage["minutes"]) or not 0 <= usage["minutes"] <= 180:
            raise DomainError("The backup contains invalid usage history.")
        usage["coverage_complete"] = False
        usage["source"] = "Imported observation (not trusted for escalation)"
    for intervention in clean["interventions"]:
        if intervention.get("window_id") not in seen or not isinstance(intervention.get("id"), str) or not isinstance(intervention.get("reason"), str):
            raise DomainError("The backup contains an invalid voice reminder.")
        _time(intervention.get("created_at"))
        if intervention.get("played_at") is not None:
            _time(intervention["played_at"])
    for entry in clean["messages"]:
        if (not isinstance(entry.get("id"), str) or not isinstance(entry.get("body"), str)
                or len(entry["body"]) > 5000 or entry.get("direction") not in {"inbound", "outbound"}):
            raise DomainError("The backup contains an invalid message.")
        _time(entry.get("created_at"))
    for entry in clean["events"]:
        if (not isinstance(entry.get("id"), str) or not isinstance(entry.get("type"), str)
                or not isinstance(entry.get("detail"), str) or len(entry["detail"]) > 10000):
            raise DomainError("The backup contains an invalid event.")
        _time(entry.get("created_at"))
    for entry in clean["agent_runs"]:
        if not isinstance(entry.get("id"), str) or not isinstance(entry.get("action"), str):
            raise DomainError("The backup contains an invalid decision record.")
        _time(entry.get("created_at"))
    # Imported content is descriptive history, never a route to external access.
    clean["ai_consent"] = False; clean["call_recording_consent"] = False
    clean["voice_language"] = state.get("voice_language") if state.get("voice_language") in {"en-IN", "hi-IN"} else "en-IN"
    voice = backup.get("voice")
    if voice is not None:
        if not isinstance(voice, dict) or not clean["commitment"] or not clean["commitment"]["voice_consent"]:
            raise DomainError("The backup contains a voice recording without consent.")
        _audio(voice.get("base64"), voice.get("mime"))
        created = _time(voice.get("created_at"))
        if created > now+timedelta(seconds=5):
            raise DomainError("The recording date cannot be in the future.")
        result["voice"] = {"base64": voice["base64"], "mime": voice["mime"], "created_at": iso(created), "reason": clean["commitment"]["reason"]}
        clean["voice_available"] = True
    result["state"] = clean
    for key in ("device_receipts", "reminder_receipts"):
        receipts = backup.get(key, {})
        if not isinstance(receipts, dict) or len(receipts) > 15000 or any(not isinstance(k, str) or not 1 <= len(k) <= 180 or not isinstance(v, str) or len(v) > 100 for k, v in receipts.items()):
            raise DomainError("The backup contains invalid device receipts.")
        result[key] = dict(receipts)
    workouts = backup.get("workout_receipts", [])
    if not isinstance(workouts, list) or len(workouts) > 10000 or any(not isinstance(v, str) or not 1 <= len(v) <= 300 for v in workouts):
        raise DomainError("The backup contains invalid workout receipts.")
    result["workout_receipts"] = list(dict.fromkeys(workouts))
    _expire_voice(result, now)
    event(clean, "backup.imported", "A local backup was restored. Imported observations are not independent exercise verification.", now)
    return result


def _dispatch(workspace, request, now):
    path = request.get("path", "").split("?", 1)[0]
    if path.startswith("/api/"):
        path = path[4:]
    method = str(request.get("method", "GET")).upper()
    payload = request.get("body", {})
    if not isinstance(payload, dict):
        raise DomainError("Request fields must be an object.")
    if path == "/v8/import" and method == "POST":
        from . import routines_v8
        return routines_v8.dispatch(workspace, {**request, "path": path}, now)
    if method == "POST" and path == "/auth/local":
        name = _name(payload.get("name"))
        if workspace.get("profile"):
            raise ApiError(409, "This phone already has a profile. Edit its name in You, or explicitly reset the app to start again.")
        workspace.update(_empty())
        workspace["profile"] = {"id": uid(), "name": name, "created_at": iso(now)}
        workspace["state"] = empty_state(name)
        return _state_body(workspace, now)
    if method == "POST" and path == "/import":
        if isinstance(payload.get("backup"), dict) and payload["backup"].get("format") == v4.FORMAT:
            restored = v4.restore(payload["backup"], now)
            workspace.clear(); workspace.update(restored)
            v4.tick(workspace["state"], now)
            return v4.body(workspace, now)
        restored = _validate_backup(payload.get("backup"), now)
        workspace.clear(); workspace.update(restored)
        tick(workspace["state"], now)
        return _state_body(workspace, now)
    if not workspace.get("profile") or not isinstance(workspace.get("state"), dict):
        raise ApiError(401, "Choose your name to start your own Gritfit plan. No signup is needed.")
    state = workspace["state"]
    if path.startswith("/device/") and request.get("native") is not True:
        raise ApiError(403, "This action requires Android's native device permissions.")
    if path.startswith("/v8/") or state.get("experience_v8"):
        from . import routines_v8
        aliases = {"/state": "/v8/state", "/settings": "/v8/settings",
                   "/messages": "/v8/coach", "/export": "/v8/export",
                   "/account": "/v8/account", "/account/reset": "/v8/account"}
        if path == "/privacy":
            return {"free_only": True, "on_device": True, "photo_retention": "No photo bytes are retained in your history or backup.",
                    "recording": "Voice recognition uses your chosen phone speech service. App voices are separate from your recordings."}
        if path in {"/integrations", "/devices"}:
            return {"providers": [], "devices": [], "free_only": True, "on_device": True}
        return routines_v8.dispatch(workspace, {**request, "path": aliases.get(path, path)}, now)
    if ((state.get("commitment") or {}).get("schema_version") == 4
            or path == "/commitment" and "activity" in payload
            or path == "/settings" and any(k in payload for k in v4.PREFS)):
        return v4.dispatch(workspace, request, now)
    if path == "/state" and method == "GET":
        return _state_body(workspace, now)
    if path == "/commitment" and method == "POST":
        create_commitment(state, payload, now)
        tick(state, now)
    elif path == "/actions" and method == "POST":
        action = payload.get("action")
        if action not in {"start", "finish", "checkin", "recommit", "pause", "resume", "cancel", "usage", "played"}:
            raise DomainError("That action is unavailable. Session outcomes follow the local rules.")
        before = len(state["events"])
        act(state, action, payload, now)
        for entry in state["events"][before:]:
            if entry["type"] == "session.started":
                entry["detail"] = "Device timer started. This records elapsed time, not physical exercise."
    elif path == "/settings" and method == "POST":
        _settings(workspace, payload, now)
    elif path == "/messages" and method == "POST":
        text = payload.get("text")
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 1000:
            raise DomainError("Write a message of up to 1000 characters.")
        message(state, text.strip(), now, "inbound")
        message(state, local_reply(state, now, text.strip()), now)
    elif path == "/voice/challenge" and method == "POST":
        if not (state.get("commitment") or {}).get("voice_consent"):
            raise DomainError("Enable recording consent first.")
        words = ("river", "sunrise", "garden", "ocean", "forest", "silver", "window", "summer", "mountain", "morning", "orange", "yellow")
        state["voice_challenge"] = {"phrase": "my code is " + " ".join(secrets.choice(words) for _ in range(3)), "expires_at": iso(now+timedelta(minutes=5)), "id": uid()}
    elif path == "/voice" and method == "POST":
        commitment = state.get("commitment") or {}
        if not commitment.get("voice_consent"):
            raise DomainError("Enable recording consent first.")
        encoded = request.get("binary_base64", payload.get("base64"))
        mime = request.get("mime", payload.get("mime"))
        raw = _audio(encoded, mime)
        workspace["voice"] = {"base64": base64.b64encode(raw).decode("ascii"), "mime": mime, "reason": commitment["reason"], "created_at": iso(now)}
        state["voice_available"] = True; state["voice_revision"] = uid()
        challenge = state.pop("voice_challenge", None)
        state["voice_proof"] = challenge if challenge and _time(challenge["expires_at"]) > now else None
        event(state, "voice.recorded", "Your original recording was saved only on this phone. No voice clone was created.", now)
    elif path in {"/voice", "/device/voice"} and method == "GET":
        voice = workspace.get("voice")
        if not voice or not (state.get("commitment") or {}).get("voice_consent"):
            raise ApiError(404, "No current recording is available.")
        return {"base64": voice["base64"], "audio_base64": voice["base64"], "mime": voice["mime"]}
    elif path == "/voice" and method == "DELETE":
        _forget_voice(workspace)
        event(state, "voice.deleted", "The saved voice recording was deleted from this phone.", now)
    elif path == "/voice/local" and method == "GET":
        return {"runtime": {"engine": "original-recording", "configured": False, "models_ready": False, "paid_api": False}, "voice_ready": False}
    elif path == "/insights" and method == "GET":
        return summarize(state)
    elif path == "/privacy" and method == "GET":
        return {"free_only": True, "on_device": True, "voice_retention_days": VOICE_DAYS, "call_retention_days": 0,
                "ai_provider": "Recovery support runs on this phone without an API or account.",
                "recording": "Your original recording stays on this phone. Recording consent can be revoked at any time."}
    elif path == "/integrations" and method == "GET":
        return {"free_only": True, "on_device": True, "providers": []}
    elif path == "/devices" and method == "GET":
        return {"devices": [{"id": "local-android", "name": "This Android phone", "created_at": workspace["profile"]["created_at"], "last_sync": workspace.get("last_sync")} ]}
    elif path == "/device/windows" and method == "GET":
        commitment = state.get("commitment") or {}
        return {"windows": [w for w in state["windows"] if w.get("commitment_id") == commitment.get("id")] if commitment.get("status") == "active" else [],
                "now": iso(now), "duration_minutes": commitment.get("duration_minutes", 0), "usage_consent": commitment.get("usage_consent", False)}
    elif path == "/device/sync" and method == "POST":
        return _sync(workspace, payload, now)
    elif path == "/device/reminders" and method == "GET":
        return {"reminders": [item for item in _reminders(state, now) if item["id"] not in workspace["reminder_receipts"]],
                "now": iso(now), "timezone": (state.get("commitment") or {}).get("timezone", "UTC")}
    elif path == "/device/reminders/ack" and method == "POST":
        identifier = payload.get("id")
        if not isinstance(identifier, str) or not 1 <= len(identifier) <= 180:
            raise DomainError("Choose a current reminder to acknowledge.")
        if identifier in workspace["reminder_receipts"]:
            return {"ok": True, "duplicate": True}
        reminder = next((item for item in _reminders(state, now) if item["id"] == identifier), None)
        if not reminder:
            raise ApiError(409, "This reminder is no longer eligible.")
        workspace["reminder_receipts"][identifier] = iso(now)
        window = get_window(state, reminder)
        if window["state"] == "missed":
            window["attempts"].append({"channel": "android_notification", "at": iso(now)})
        event(state, "notification.delivered", "Android reported displaying a reminder. This does not prove it was read or that exercise occurred.", now)
        return {"ok": True, "duplicate": False}
    elif path == "/export" and method == "GET":
        return _export(workspace, now)
    elif path in {"/account", "/account/reset"} and method == "DELETE":
        workspace.clear(); workspace.update(_empty())
        return {"ok": True, "reset": True}
    else:
        raise ApiError(404, "This feature is unavailable in the on-device app.")
    return _state_body(workspace, now)


def handle(workspace_json, request_json, now_iso):
    """Return {workspace,status,body}; Kotlin saves a successful parse atomically."""
    try:
        if not isinstance(workspace_json, str) or len(workspace_json.encode("utf-8")) > MAX_JSON:
            raise ValueError()
        workspace = json.loads(workspace_json)
        if not isinstance(workspace, dict):
            raise ValueError()
        if not workspace:
            workspace = _empty()
        if workspace.get("version") != 1 or (workspace.get("profile") is not None and not isinstance(workspace.get("state"), dict)):
            raise ValueError()
    except (ValueError, TypeError, RecursionError):
        return json.dumps({"workspace": None, "persist": False, "status": 409, "body": {"detail": "Saved app data could not be read. Preserve the file and restore a valid backup."}})
    baseline = deepcopy(workspace)
    try:
        now = _time(now_iso)
        if workspace.get("profile"):
            _expire_voice(workspace, now)
            if workspace["state"].get("experience_v8"):
                # The connected engine owns its clock transitions. Retained
                # legacy history must never create new legacy SMS events.
                pass
            elif (workspace["state"].get("commitment") or {}).get("schema_version") == 4:
                v4.tick(workspace["state"], now)
            else:
                tick(workspace["state"], now)
        baseline = deepcopy(workspace)
        if not isinstance(request_json, str) or len(request_json.encode("utf-8")) > MAX_JSON:
            raise DomainError("The local request is too large.")
        request = json.loads(request_json)
        if not isinstance(request, dict):
            raise DomainError("The local request must be an object.")
        result = _dispatch(workspace, request, now)
        return json.dumps({"workspace": workspace, "persist": True, "status": 200, "body": result}, ensure_ascii=False, allow_nan=False)
    except ApiError as exc:
        code, detail = exc.status, exc.detail
    except (DomainError, ValueError, TypeError, KeyError, OverflowError, RecursionError):
        code, detail = 400, "Check the local request and saved values, then try again."
        import sys
        error = sys.exc_info()[1]
        if isinstance(error, DomainError):
            detail = str(error)
    return json.dumps({"workspace": baseline, "persist": True, "status": code, "body": {"detail": detail}}, ensure_ascii=False, allow_nan=False)
