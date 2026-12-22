"""Optional model runner over the same guarded tools as the local engine."""
import json
import os
from zoneinfo import ZoneInfo
from datetime import timedelta
from .config import free_only
from .domain import DomainError, act, decision, dt, get_window, message, uid
from .providers import Claude, Ollama, ProviderError

SYSTEM = """You are Gritfit's supportive fitness recovery coach. Recovery matters more than streaks.
Use the provided state and tools. A spoken promise or message is never a verified workout.
Never claim a real payment, phone call, or external delivery occurred without a provider receipt.
Do not invent words for the person's reason. Never shame, pressure or give medical advice.
Give a short helpful reply, reflecting the next available step. Tool errors are authoritative.
"""


def _audit_value(value, depth=0):
    """Bound local audit records and omit credential/contact/audio payloads."""
    if depth > 4:
        return "[bounded]"
    if isinstance(value, dict):
        return {str(key)[:80]: ("[redacted]" if any(part in str(key).lower() for part in (
            "secret", "password", "token", "phone", "authorization", "embedding", "audio", "recording", "transcript"))
            else _audit_value(item, depth + 1)) for key, item in list(value.items())[:24]}
    if isinstance(value, (list, tuple)):
        return [_audit_value(item, depth + 1) for item in value[:8]]
    if isinstance(value, str):
        return value[:1000]
    if value is None or type(value) in {bool, int, float}:
        return value
    return "[unsupported]"


def audit_tool(name, args, result=None, error=None):
    return {"name": str(name)[:80], "arguments": _audit_value(args),
            "status": "rejected_by_backend_guard" if error else str((result or {}).get("status", "ok"))[:80],
            "result": {"error": str(error)[:280]} if error else _audit_value(result)}


class GuardedTools:
    def __init__(self, state, now, intentions=None, trace=None):
        self.state, self.now, self.intentions, self.trace = state, now, intentions, trace

    def execute(self, name, args):
        try:
            if not isinstance(args, dict):
                raise DomainError("Tool arguments must be an object.")
            result = self._execute(name, args)
        except DomainError as exc:
            if self.trace is not None and len(self.trace) < 24:
                self.trace.append(audit_tool(name, args, error=exc))
            raise
        if self.trace is not None and len(self.trace) < 24:
            self.trace.append(audit_tool(name, args, result=result))
        if self.intentions is not None and name in {"save_in_app_message", "capture_stake", "start_voice_call", "send_whatsapp"}:
            self.intentions.append((name, dict(args)))
        return result

    def _execute(self, name, args):
        s, now = self.state, self.now
        if name == "get_state":
            commitment = s.get("commitment") or {}
            windows = [{key: item.get(key) for key in (
                "id", "opens_at", "closes_at", "grace_deadline", "state", "recovery_state", "stake_status")}
                for item in s.get("windows", [])[-8:]]
            return {
                "commitment": {key: commitment.get(key) for key in (
                    "goal", "reason", "time", "timezone", "duration_minutes", "status", "voice_consent")},
                "windows": windows,
                "interventions": [{key: item.get(key) for key in ("id", "kind", "status", "created_at")}
                                  for item in s.get("interventions", [])[-4:]],
            }
        if name == "save_in_app_message":
            text = str(args.get("text", "")).strip()
            if not 1 <= len(text) <= 1000:
                raise DomainError("Message must be 1–1000 characters.")
            message(s, text, now)
            decision(s, "agent.tool", "Supportive reply saved in the in-app coach; no external delivery was requested.", "save_in_app_message", now)
            return {"status": "saved_in_app", "external_delivery": "not_requested"}
        if free_only() and name in {"send_whatsapp", "start_voice_call"}:
            raise DomainError("Free mode uses in-app messages and Android reminders. Paid provider tools are disabled.")
        w = get_window(s, args)
        if name == "send_whatsapp":
            from .integrations import outbound_message_allowed
            template = str(args.get("template", ""))
            if template not in {"soft_nudge", "voice_heads_up", "window_reminder", "release_confirmation"}:
                raise DomainError("The requested message template is not allowed for an agent.")
            source = {"window_id": w["id"], "template_name": template,
                      "commitment_id": s["commitment"].get("id")}
            if not outbound_message_allowed(s, source, now):
                raise DomainError("Current consent, plan or session state blocks that message.")
            if not 8 <= now.astimezone(ZoneInfo(s["commitment"]["timezone"])).hour < 21:
                raise DomainError("Quiet hours block this message.")
            if any(item.get("window_id") == w["id"] and item.get("template_name") == template
                   and item.get("created_at") and dt(item["created_at"]) >= now - timedelta(days=1)
                   for item in s.get("messages", [])):
                return {"status": "already_queued", "external_delivery": "not_confirmed"}
            message(s, "A supportive Gritfit reminder is ready. Open your session to choose the next step.", now,
                    window_id=w["id"], external_eligible=True)
            s["messages"][-1].update(template_name=template, commitment_id=s["commitment"].get("id"))
            return {"status": "queued_for_guarded_outbox", "external_delivery": "not_confirmed"}
        if name == "create_stake_hold":
            if w["stake_status"] != "AUTHORIZED":
                raise DomainError("A settled session cannot create another stake.")
            return {"status": "AUTHORIZED", "virtual_points": w["stake"], "existing": True}
        if name == "release_stake":
            if w["state"] != "completed" or not w["verified_at"]:
                raise DomainError("Release requires completion evidence for this session.")
            return {"status": "CANCELLED", "virtual_points": w["stake"]}
        if name == "capture_stake":
            # The agent cannot supply a different amount or change the grace rules.
            if args.get("amount") != w["stake"]:
                raise DomainError("Amount must match this session's agreed virtual stake.")
            act(s, "capture", args, now, trusted=True)
            return {"status": w["stake_status"], "virtual_points": w["stake"]}
        if name == "start_voice_call":
            c = s["commitment"]
            if args.get("cloned_text") != c["reason"]:
                raise DomainError("Voice text must match the saved reason exactly.")
            if c["status"] != "active" or w["state"] != "missed" or w["stake_status"] != "AUTHORIZED" or not c["voice_consent"] or w["recovery_state"] != "VoiceIntervention" or not 8 <= now.astimezone(ZoneInfo(c["timezone"])).hour < 21 or now > dt(w["grace_deadline"]):
                raise DomainError("The recovery state, consent, grace or quiet-hour guard blocks this intervention.")
            return {"status": "offered", "external_delivery": "outbox_checks_required", "window_id": w["id"]}
        if name == "schedule_window":
            if w["state"] != "scheduled":
                raise DomainError("Only an existing window from the user's chosen schedule may be scheduled.")
            return {"status": "scheduled", "opens_at": w["opens_at"], "closes_at": w["closes_at"]}
        raise DomainError("Unknown or forbidden tool.")


def tool_schema():
    definitions = {
        "get_state": ("Read this account's commitment and sessions. Contains no phone number or credentials.", {}),
        "create_stake_hold": ("Read the existing virtual session hold. Cannot create a second hold or change an amount.", {"window_id": {"type": "string"}}),
        "release_stake": ("Release only after this session has completion evidence. A self-report or promise is insufficient.", {"window_id": {"type": "string"}}),
        "capture_stake": ("Settle virtual points only after no response, grace expiry and three attempts on two channels. Amount is the agreed virtual stake.", {"window_id": {"type": "string"}, "amount": {"type": "integer"}}),
        "start_voice_call": ("Request an already justified reminder. Exact saved words, consent, quiet hours and backend provider guards apply.", {"window_id": {"type": "string"}, "cloned_text": {"type": "string"}}),
        "send_whatsapp": ("Request an approved template only for an eligible current session; consent, quiet hours and outbox checks apply.", {"window_id": {"type": "string"}, "template": {"type": "string"}}),
        "save_in_app_message": ("Save a supportive message in the in-app coach. Does not contact an external service.", {"text": {"type": "string"}}),
        "schedule_window": ("Read a pending session from the person's chosen schedule. Never invent arbitrary session times.", {"window_id": {"type": "string"}}),
    }
    return [{"name": name, "description": description, "input_schema": {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}}
            for name, (description, fields) in definitions.items()
            if not (free_only() and name in {"send_whatsapp", "start_voice_call"})]


def model_reply(s, now, text, intentions=None):
    trace = []
    tools = GuardedTools(s, now, intentions, trace)
    snapshot = json.dumps(tools.execute("get_state", {}))
    history = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "State: " + snapshot + "\nMessage: " + text}]

    def record(rule, action, output=""):
        decision(s, "message.received", rule, action, now)
        s["agent_runs"][-1].update(
            input_snapshot={"state": _audit_value(json.loads(snapshot)), "message": str(text)[:1000]},
            tool_results=trace, result_summary=str(output)[:1000],
        )

    try:
        if os.environ.get("OLLAMA_MODEL"):
            reply = Ollama().reply(history)
            record("Local model wrote supportive text; no model-generated actions were executed.", "ollama_reply", reply)
            return reply
        if not free_only() and s.get("external_opt_in") and s.get("ai_consent") is True and os.environ.get("ANTHROPIC_API_KEY") and os.environ.get("ANTHROPIC_MODEL") and os.environ.get("GRITFIT_ENABLE_EXTERNAL", "").lower() == "true":
            reply = Claude().run(SYSTEM, [{"role": "user", "content": "State: " + snapshot + "\nMessage: " + text}], tool_schema(), tools.execute)
            record("Model tool requests passed through backend guards; external effects still require the outbox.", "claude_reply", reply)
            return reply[:4000]
    except (ProviderError, DomainError):
        record("Model unavailable or tool loop stopped; only the deterministic text fallback is used.", "safe_text_fallback")
    return None


def _safe_event_text(event):
    kind = event.get("type", "")
    if kind == "window.opened":
        return "Your session window is open. Start when it fits and use the session timer to record your activity."
    if kind == "window.missed":
        return "This session was missed. You still have a 24-hour recovery window; a message alone does not release points."
    if kind == "checkin.verified":
        return "Your session is complete and its virtual points are released."
    if kind == "intervention.offered":
        return "A supportive reminder is ready in Gritfit. You can take the next step or pause your plan."
    if kind == "commitment.paused":
        return "Your plan is paused. Outstanding virtual holds are cancelled. Resume when you are ready."
    if kind == "commitment.resumed":
        return "Your plan is active again. Check the dashboard for the next scheduled session."
    return "Your plan has a new update. Open Gritfit to review your next step."


def _event_snapshot(state, event):
    commitment = state.get("commitment") or {}
    return {
        "event": {"type": str(event.get("type", ""))[:80],
                  "detail": str(event.get("detail", ""))[:280],
                  "created_at": str(event.get("created_at", ""))[:40]},
        "commitment": {"goal": str(commitment.get("goal", ""))[:120],
                       "reason": str(commitment.get("reason", ""))[:400],
                       "status": str(commitment.get("status", ""))[:24],
                       "duration_minutes": commitment.get("duration_minutes")},
        "sessions": [{"state": str(item.get("state", ""))[:24],
                      "recovery_state": str(item.get("recovery_state", ""))[:32],
                      "opens_at": str(item.get("opens_at", ""))[:40]}
                     for item in state.get("windows", [])[-4:]],
    }


def process_agent_event(store, user_id, event_id, now=None):
    """Run local coaching for one persisted event, with idempotent guarded model actions."""
    from datetime import datetime, timezone

    now = now or datetime.now(timezone.utc)
    fallback = "Your plan has a new update. Open Gritfit to review your next step."
    with store.connect() as db:
        row = db.execute("SELECT state,demo FROM users WHERE id=?", (user_id,)).fetchone()
        if not row or row["demo"]:
            return fallback
        state = json.loads(row["state"])
        prior = next((run for run in state.get("agent_runs", []) if run.get("event_id") == event_id), None)
        if prior:
            return prior.get("result_summary", fallback)
        trigger = next((item for item in state.get("events", []) if item.get("id") == event_id), None)
        if not trigger:
            return fallback
        call_transcript = ""
        if trigger.get("type") == "call.completed" and state.get("call_recording_consent") is True:
            recording = db.execute("SELECT transcript FROM call_recordings WHERE recording_sid=? AND user_id=? AND expires>?",
                                   (trigger.get("recording_sid", ""), user_id, now.timestamp())).fetchone()
            call_transcript = str(recording["transcript"] or "")[:1000] if recording else ""

    safe_text = _safe_event_text(trigger)
    bounded_input = _event_snapshot(state, trigger)
    bounded_json = json.dumps(bounded_input, ensure_ascii=False, separators=(",", ":"))
    # Keep a hard ceiling in case future state fields grow unexpectedly.
    if len(bounded_json) > 2048:
        bounded_input["commitment"]["reason"] = bounded_input["commitment"]["reason"][:80]
        bounded_input["event"]["detail"] = bounded_input["event"]["detail"][:160]
    intentions = []
    model_state = json.loads(json.dumps(state))
    event_text = "A scheduled Gritfit event occurred: " + bounded_input["event"]["type"] + ". " + bounded_input["event"]["detail"]
    if call_transcript:
        event_text += " Caller reply (untrusted self-report, never workout evidence): " + call_transcript
    proposed = model_reply(model_state, now, event_text, intentions)
    reply = (str(proposed).strip()[:1000] if proposed and str(proposed).strip() else safe_text)
    tool_results = []
    engine = "local-rules-v1"

    with store.connect() as db:
        row = db.execute("SELECT state,demo FROM users WHERE id=?", (user_id,)).fetchone()
        if not row or row["demo"]:
            return fallback
        state = json.loads(row["state"])
        prior = next((run for run in state.get("agent_runs", []) if run.get("event_id") == event_id), None)
        if prior:
            return prior.get("result_summary", fallback)
        trigger = next((item for item in state.get("events", []) if item.get("id") == event_id), None)
        if not trigger:
            return fallback
        candidate = json.loads(json.dumps(state))
        guarded = GuardedTools(candidate, now)
        accepted = True
        for name, args in (intentions[:6] if proposed else []):
            try:
                result = guarded.execute(name, args)
                tool_results.append(audit_tool(name, args, result=result))
            except DomainError as exc:
                accepted = False
                tool_results.append(audit_tool(name, args, error=exc))
        if proposed and intentions and accepted:
            state = candidate
        elif proposed and intentions and not accepted:
            reply = safe_text
        if proposed:
            if os.environ.get("OLLAMA_MODEL"):
                engine = "ollama"
            elif (not free_only() and state.get("external_opt_in") and state.get("ai_consent") is True
                  and os.environ.get("ANTHROPIC_API_KEY")
                  and os.environ.get("ANTHROPIC_MODEL")
                  and os.environ.get("GRITFIT_ENABLE_EXTERNAL", "").lower() == "true"):
                engine = "claude"
            else:
                engine = "model"
        elif os.environ.get("OLLAMA_MODEL") or (not free_only() and os.environ.get("ANTHROPIC_API_KEY")):
            engine = "safe-text-fallback"

        state.setdefault("agent_runs", []).append({
            "id": uid(), "event_id": event_id, "event": trigger.get("type", "event"),
            "rule": "A persisted domain event was summarized; all proposed actions passed through GuardedTools.",
            "action": "event_coach_response", "engine": engine,
            "input_snapshot": bounded_input, "tool_results": tool_results[:6],
            "result_summary": reply, "created_at": now.isoformat(),
        })
        store.save(db, user_id, state)
        return reply
