"""Optional model runner over the same guarded tools as the local engine."""
import json
import os
from zoneinfo import ZoneInfo
from .domain import DomainError, act, decision, dt, get_window, message
from .providers import Claude, Ollama, ProviderError, WhatsApp

SYSTEM = """You are Gritfit's supportive fitness recovery coach. Recovery matters more than streaks.
Use the provided state and tools. A spoken promise or message is never a verified workout.
Never claim a real payment, phone call, or external delivery occurred without a provider receipt.
Do not invent words for the person's reason. Never shame, pressure or give medical advice.
Give a short helpful reply, reflecting the next available step. Tool errors are authoritative.
"""


class GuardedTools:
    def __init__(self, state, now, intentions=None):
        self.state, self.now, self.intentions = state, now, intentions

    def execute(self, name, args):
        result = self._execute(name, args)
        if self.intentions is not None and name in {"send_whatsapp", "capture_stake", "start_voice_call"}:
            self.intentions.append((name, dict(args)))
        return result

    def _execute(self, name, args):
        s, now = self.state, self.now
        if name == "get_state":
            return {k: s[k] for k in ("commitment", "windows", "interventions")}
        if name == "send_whatsapp":
            if args.get("template_name") not in WhatsApp.allowed_templates:
                raise DomainError("Choose an approved message template.")
            text = str(args.get("text", "")).strip()
            if not 1 <= len(text) <= 1000:
                raise DomainError("Message must be 1–1000 characters.")
            message(s, text, now)
            decision(s, "agent.tool", "Approved template requested; external outbox still checks configuration and consent.", "send_whatsapp", now)
            return {"status": "saved_in_app", "external_delivery": "pending_configuration_and_consent"}
        w = get_window(s, args)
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
        "send_whatsapp": ("Save a supportive in-app message and request the configured external template. External delivery is not guaranteed.", {"template_name": {"type": "string", "enum": sorted(WhatsApp.allowed_templates)}, "text": {"type": "string"}}),
        "schedule_window": ("Read a pending session from the person's chosen schedule. Never invent arbitrary session times.", {"window_id": {"type": "string"}}),
    }
    return [{"name": name, "description": description, "input_schema": {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}} for name, (description, fields) in definitions.items()]


def model_reply(s, now, text, intentions=None):
    tools = GuardedTools(s, now, intentions)
    snapshot = json.dumps(tools.execute("get_state", {}))
    history = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "State: " + snapshot + "\nMessage: " + text}]
    try:
        if os.environ.get("OLLAMA_MODEL"):
            reply = Ollama().reply(history)
            decision(s, "message.received", "Local model wrote supportive text; no model-generated actions were executed.", "ollama_reply", now)
            return reply
        if s.get("external_opt_in") and os.environ.get("ANTHROPIC_API_KEY") and os.environ.get("ANTHROPIC_MODEL") and os.environ.get("GRITFIT_ENABLE_EXTERNAL", "").lower() == "true":
            reply = Claude().run(SYSTEM, [{"role": "user", "content": "State: " + snapshot + "\nMessage: " + text}], tool_schema(), tools.execute)
            decision(s, "message.received", "Model tool requests passed through backend guards; external effects still require the outbox.", "claude_reply", now)
            return reply[:4000]
    except (ProviderError, DomainError):
        decision(s, "message.received", "Model unavailable or tool loop stopped; only the deterministic text fallback is used.", "safe_text_fallback", now)
    return None
