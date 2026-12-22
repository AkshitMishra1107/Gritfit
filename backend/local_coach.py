"""Useful, entirely local coaching and explicit plan commands.

This is a small intent parser, not a language model or exercise verifier. It only
changes a plan when a supported command is explicit, and delegates every change
to the same domain rules used by the app's buttons.
"""
import re
import unicodedata
from datetime import timedelta
from zoneinfo import ZoneInfo

from .domain import DomainError, act, dt, iso, uid


def _normal(text):
    text = unicodedata.normalize("NFKC", str(text)).casefold()
    text = text.replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def classify_message(text):
    """Recognize deliberately narrow commands; questions and negations stay safe."""
    value = _normal(text).strip(" .!।")
    prefix = r"(?:(?:please|kindly) |(?:(?:can|could|would) you )(?:please )?)?"
    target = r"(?: (?:my |the )?(?:plan|commitment|routine|schedule))?"
    suffix = r"(?: (?:please|for now))?"
    for intent, command in (("pause", "pause"), ("resume", "resume|unpause"), ("cancel", "cancel")):
        if re.fullmatch(prefix + r"(?:" + command + r")" + target + suffix + r"\??", value):
            return intent
    hindi_commands = {
        "रोक दो": "pause", "मेरा प्लान रोक दो": "pause", "कुछ दिन रोक दो": "pause",
        "फिर से चालू करो": "resume", "प्लान फिर शुरू करो": "resume",
        "मेरा प्लान रद्द करो": "cancel", "प्लान रद्द करो": "cancel",
        "plan pause karo": "pause", "plan resume karo": "resume", "plan cancel karo": "cancel",
    }
    if value in hindi_commands:
        return hindi_commands[value]
    if value in {"yes", "yes please", "i will", "yes i will", "yes, i will", "haan", "han", "हाँ", "हां", "जी हाँ", "जी हां"}:
        return "affirmative"
    recommit = (
        r"(?:yes[,!]? )?(?:i )?recommit(?: to (?:my |the )?plan)?",
        r"(?:yes[,!]? )?i(?:'ll| will| am|'m) (?:come|coming|go|going|get) (?:back|again)(?: tomorrow| today| now)?",
        r"(?:yes[,!]? )?i(?:'ll| will| am|'m) (?:come|coming|go|going) (?:tomorrow|today)",
        r"(?:yes[,!]? )?i(?:'ll| will) (?:try again|return|restart|go tomorrow|come tomorrow|do it)(?: tomorrow| today)?",
        r"(?:हाँ[,!]? |हां[,!]? )?मैं (?:वापस|फिर से|कल) (?:आऊंगा|आऊँगा|आऊंगी|आऊँगी|शुरू करूंगा|शुरू करूँगा|शुरू करूंगी)",
        r"(?:haan )?(?:main |mai )?(?:kal |wapas )?(?:aaunga|aaungi|aunga|aungi|aayunga)",
    )
    if any(re.fullmatch(pattern, value) for pattern in recommit):
        return "recommit"
    # A claim is recorded as a self-report, including ordinary English/Hindi variants.
    if (re.fullmatch(r"(?:i(?:'ve| have)? )?(?:(?:just |already )?)(?:finished|completed|done)(?: (?:my |the )?(?:workout|session|exercise|training))?(?: today)?", value)
            or value in {"workout done", "session done", "i worked out", "i went to the gym", "कसरत पूरी", "वर्कआउट पूरा", "मैंने कसरत की", "workout ho gaya"}):
        return "checkin"
    if re.search(r"\b(?:money|payment|charge|charged|refund|rupees|card|stake|stakes|points)\b|पैसे|पॉइंट|पैसा", value):
        return "money"
    if re.search(r"\b(?:reason|why|motivation|motivate|purpose)\b|वजह|कारण", value):
        return "reason"
    if re.search(r"\b(?:next|schedule|when|time|timing|tomorrow|reschedul\w*|change.*(?:day|time))\b|अगला|अगली|कब|समय", value):
        return "schedule"
    if re.search(r"\b(?:status|progress|how am i|how did i)\b|प्रगति|स्थिति", value):
        return "status"
    if re.search(r"\b(?:tired|busy|missed|hard|struggling|can't|cannot|failed|overwhelmed)\b|थक|मुश्किल|व्यस्त", value):
        return "struggling"
    if re.search(r"\b(?:recover\w*|recommit|grace|pause|resume|cancel|unpause)\b|वापस|फिर से", value):
        return "recovery"
    if re.search(r"\b(?:help|what can you|how do i|what should i)\b|मदद", value):
        return "help"
    return "general"


def _current_windows(state, now):
    commitment = state.get("commitment") or {}
    return [w for w in state.get("windows", [])
            if w.get("commitment_id") == commitment.get("id")
            and w.get("stake_status") == "AUTHORIZED"
            and w.get("state") not in {"completed", "cancelled"}
            and dt(w["grace_deadline"]) >= now]


def _stamp(value, commitment):
    stamp = dt(value).astimezone(ZoneInfo(commitment.get("timezone", "UTC")))
    return stamp.strftime("%a %d %b, %H:%M") + " (" + commitment.get("timezone", "UTC") + ")"


def _recovery_window(state, now):
    eligible = [w for w in _current_windows(state, now) if w["state"] == "missed"]
    return max(eligible, key=lambda w: dt(w["opens_at"])) if eligible else None


def _ask_recommit(state, window, now):
    state["coach_context"] = {"kind": "recommit", "window_id": window["id"],
                              "expires_at": iso(min(now + timedelta(minutes=20), dt(window["grace_deadline"])))}


def _has_recommit_context(state, window, now):
    context = state.get("coach_context") or {}
    try:
        return (context.get("kind") == "recommit" and context.get("window_id") == window["id"]
                and dt(context["expires_at"]) >= now)
    except (KeyError, TypeError, ValueError):
        return False


def local_reply(state, now, text):
    """Reply and apply explicit supported actions against freshly loaded state.

    Call this inside the same transaction that saves ``state``. It does not make
    network requests, start a timer, verify a workout, or move real money.
    """
    intent = classify_message(text)
    commitment = state.get("commitment")
    before_status = (commitment or {}).get("status")
    window = _recovery_window(state, now) if commitment else None
    tool_results = []

    def perform(action, selected=None):
        args = {"window_id": selected["id"]} if selected else {}
        try:
            act(state, action, args, now)
        except DomainError as exc:
            tool_results.append({"name": "plan_action", "arguments": {"action": action, **args},
                                 "status": "rejected_by_backend_guard", "result": {"error": str(exc)[:280]}})
            return str(exc)
        tool_results.append({"name": "plan_action", "arguments": {"action": action, **args},
                             "status": "applied", "result": {"plan_status": commitment.get("status"),
                             "session_state": selected.get("state") if selected else None,
                             "recovery_state": selected.get("recovery_state") if selected else None,
                             "stake_status": selected.get("stake_status") if selected else None}})
        state.pop("coach_context", None)
        return None

    if not commitment:
        reply = "Start with one commitment: choose your days, a session length and your own reason. I can then show your next session, help you recover, or pause and resume your plan. This coach works locally without an API key."
    elif intent in {"pause", "resume", "cancel"}:
        error = perform(intent)
        descriptions = {
            "pause": "Your plan is paused and outstanding virtual holds are cancelled. Say ‘resume my plan’ when you want future sessions scheduled again.",
            "resume": "Your plan is active again. Future sessions follow your saved days and time; past cancelled sessions stay in your history.",
            "cancel": "Your commitment is cancelled and outstanding virtual holds are cancelled. You can create a new commitment whenever you are ready.",
        }
        reply = error or descriptions[intent]
    elif intent in {"recommit", "affirmative"}:
        if not window or commitment.get("status") != "active":
            reply = "There is no missed session with an active recovery window to recommit to. Check My commitment for your next session; saying yes does not complete a workout."
        elif intent == "affirmative" and not _has_recommit_context(state, window, now):
            reply = "Do you mean you want to recommit to your missed session? Say ‘recommit’ to record that promise. Your virtual points stay held until completion."
            _ask_recommit(state, window, now)
        elif (re.search(r"\btomorrow\b|\bkal\b|कल", _normal(text))
              and (now.astimezone(ZoneInfo(commitment["timezone"])).date() + timedelta(days=1)
                   > dt(window["grace_deadline"]).astimezone(ZoneInfo(commitment["timezone"])).date())):
            reply = "This recovery window ends " + _stamp(window["grace_deadline"], commitment) + ". Tomorrow is outside it, so I have not changed this session. You can use the next scheduled session or pause your plan."
        else:
            error = perform("recommit", window)
            reply = error or ("Your promise to come back is recorded. It does not change your schedule or extend the recovery deadline: "
                              + _stamp(window["grace_deadline"], commitment)
                              + ". Your virtual points stay held until completion. Open the session when you are ready.")
    elif intent == "checkin":
        options = [w for w in _current_windows(state, now) if dt(w["opens_at"]) <= now]
        selected = max(options, key=lambda w: dt(w["opens_at"])) if options else None
        if selected and commitment.get("status") == "active":
            error = perform("checkin", selected)
            reply = error or "Your check-in is saved as a self-report. A message does not verify exercise or release virtual points. Open your session for the timer or sync eligible Health Connect exercise evidence."
        else:
            reply = "I hear that you exercised. There is no open or recoverable session to attach this claim to, so I have not marked a session complete. Your activity history shows the existing evidence."
    elif intent == "money":
        reply = ("Gritfit uses virtual points only: " + str(commitment.get("stake", 0))
                 + " per session. No card is needed and no money is held, charged or refunded. A promise or message does not release points; recorded completion does. Pausing cancels outstanding virtual holds.")
    elif intent == "reason":
        reply = "Here are your exact saved words: “" + str(commitment.get("reason", "")) + "” Your goal is “" + str(commitment.get("goal", "")) + "”. You can listen to your own recording on the overview."
    elif intent == "schedule":
        future = sorted([w for w in _current_windows(state, now) if w["state"] in {"scheduled", "open"}], key=lambda w: dt(w["opens_at"]))
        if commitment.get("status") != "active":
            reply = "Your commitment is " + commitment.get("status", "inactive") + ". " + ("Say ‘resume my plan’ to schedule future sessions." if commitment.get("status") == "paused" else "Create a new commitment to choose a new schedule.")
        elif future:
            selected = future[0]
            reply = ("Your " + ("current" if selected["state"] == "open" else "next") + " session is "
                     + _stamp(selected["opens_at"], commitment) + ", for " + str(commitment["duration_minutes"])
                     + " minutes. Open My commitment for your schedule. I have not changed any session times.")
        else:
            reply = "There is no upcoming session in the current schedule view. Open My commitment to review your saved days and time."
    elif intent == "status":
        own = [w for w in state.get("windows", []) if w.get("commitment_id") == commitment.get("id")]
        complete = sum(w.get("state") == "completed" for w in own)
        recovered = sum(w.get("state") == "completed" and w.get("recovered", False) for w in own)
        reply = ("Your plan is " + commitment.get("status", "inactive") + ": " + str(complete)
                 + " completed session(s), including " + str(recovered) + " recovery session(s). "
                 + "Activity & decisions shows the evidence source for each session; timer evidence records time rather than proving exercise.")
    elif intent in {"struggling", "recovery", "help", "general"}:
        if commitment.get("status") == "paused":
            reply = "Your plan is paused. You can take the time you need, or say ‘resume my plan’ when you are ready. Ask ‘what is my reason?’ to hear your own saved words."
        elif commitment.get("status") == "cancelled":
            reply = "Your previous commitment is cancelled. You can create a fresh commitment when it fits your life. No real money is involved."
        elif window:
            reply = ("A missed day does not erase your progress. Your recovery window ends "
                     + _stamp(window["grace_deadline"], commitment)
                     + ". Would you like to recommit? Say ‘recommit’ or ‘yes’ to record a promise; completion evidence is still needed to release points. You can also say ‘pause my plan’.")
            _ask_recommit(state, window, now)
        else:
            reply = ("Your goal is “" + str(commitment.get("goal", ""))
                     + "”. I can show your next session, recall your exact reason, explain your progress, or pause and resume your plan. Try ‘when is my next session?’ You can also record a check-in; a message alone does not verify exercise.")
    else:
        reply = "Open your dashboard for the current next step."

    state.setdefault("agent_runs", []).append({
        "id": uid(), "event": "message.received", "rule": "Explicit local intents use domain guards; messages and promises never verify exercise.",
        "action": "local_coach", "engine": "local-rules-v2", "intent": intent,
        "input_snapshot": {"message": str(text)[:1000], "commitment_id": (commitment or {}).get("id"),
                           "plan_status": before_status},
        "tool_results": tool_results, "result_summary": reply[:1600], "created_at": iso(now),
    })
    return reply
