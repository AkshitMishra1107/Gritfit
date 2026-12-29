"""Phone-only commitment rules. Photo bytes and provider credentials never enter this engine."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import json
import re
import secrets
import hashlib

from .domain import DomainError, dt, iso, uid, event, message, empty_state

FORMAT = "gritfit-local-v4"
PREFS = {"appearance": "system", "coach_character": "bumi", "voice_gender": "female", "voice_style": "warm", "language": "en", "reduced_motion": False, "mute_coach": False}
ACTIVITIES = {"gym", "home", "walk", "run", "custom"}
MISSES = {"missed", "allowed_skip"}


def time(value):
    if not isinstance(value, str): raise DomainError("Choose a timestamp with its timezone.")
    result = dt(value)
    if result.tzinfo is None: raise DomainError("Include the timezone in your chosen time.")
    return result.astimezone(timezone.utc)


def number(value, low, high, label):
    if type(value) is not int or not low <= value <= high: raise DomainError(label)
    return value


def text(value, low=0, high=1000):
    if not isinstance(value, str) or not low <= len(value.strip()) <= high: raise DomainError("Check the length of this text.")
    return value.strip()


def defaults(s):
    s["preferences"] = {**PREFS, **s.get("preferences", {})}
    s.setdefault("coach", {"available": False, "reply": "", "proposal": None, "suggested_actions": []})
    s.setdefault("pledge_alerts", [])
    s.setdefault("closure", {"status": "active"})
    s.setdefault("photo_receipts", {})
    s.setdefault("sms_outbox", [])
    s.setdefault("sms_capability", {"enabled":False,"permission_granted":False,"sim_available":False,"allowance_confirmed":False})


def body(w, now):
    s = w["state"]; defaults(s)
    projected=public_state(s)
    return {"state": projected, "csrf": "local", "now": iso(now), "free_only": True, "on_device": True,
            "user": {"id": w["profile"]["id"], "name": s["name"], "email": None, "demo": False, "admin": False}}


def public_state(s):
    clean=deepcopy(s)
    for key in ("invite_challenge","closure_challenge","sms_outbox","sms_capability","photo_receipts"):clean.pop(key,None)
    clean["message_status"] = {item["kind"]: item["status"] for item in s.get("sms_outbox", [])}
    return clean


def reminders(w,now):
    s=w["state"];c=s["commitment"];hour=now.astimezone(ZoneInfo(c["timezone"])).hour
    if c["status"]!="active" or not 8<=hour<21 or s.get("rest",{}).get("active"):return []
    seen=w["reminder_receipts"];items=[]
    acknowledged=[i for i in s["interventions"] if i.get("kind")=="coach_notification"]
    recent_day=any(time(i["created_at"])>now-timedelta(hours=24) for i in acknowledged)
    recent_week=sum(time(i["created_at"])>now-timedelta(days=7) for i in acknowledged)
    identifier="coach:"+c["id"]+":"+now.astimezone(ZoneInfo(c["timezone"])).date().isoformat()
    if s["coach"].get("proactive_due") and not recent_day and recent_week<2 and identifier not in seen:
        item={"id":identifier,"title":"A fresh start is still possible","body":"The last two sessions were hard to fit in. Your coach is here to help you find the next step.","route":"coach","voice_gender":s["preferences"]["voice_gender"],"voice_style":s["preferences"]["voice_style"]}
        if c.get("voice_consent") and not s["preferences"]["mute_coach"]:item["voice_text"]="Your commitment matters. You chose it because: "+c["reason"]+". Would a different time or some rest help?"
        items.append(item)
    for win in current(s):
        if win["state"] in {"open","awaiting_response"}:
            identifier=win["id"]+":"+win["state"]
            if identifier not in seen:items.append({"id":identifier,"title":"Your commitment, your pace","body":"Your session is open." if win["state"]=="open" else "How did your session go? You can reschedule or take rest.","route":"home","window_id":win["id"]})
    return items[:3]


def period(c, now):
    local = now.astimezone(ZoneInfo(c["timezone"]))
    return local.strftime("%Y-%m") if c["pledge"]["period"] == "monthly" else (local.date()-timedelta(days=local.weekday())).isoformat()


def create(s, p, now):
    if s.get("commitment") and s["commitment"]["status"] not in {"cancelled", "closed"}: raise DomainError("Finish or cancel the existing commitment before creating another.")
    activity = {"walking": "walk", "running": "run", "home_workout": "home", "strength": "gym"}.get(p.get("activity"), p.get("activity"))
    if activity not in ACTIVITIES: raise DomainError("Choose gym, home exercise, walking, running or your own activity.")
    photo_context = p.get("photo_context") if activity == "custom" else activity
    if photo_context not in {"gym","home","walk","run"}: raise DomainError("Choose gym, home, walking or running as the photo context for your custom activity.")
    days = p.get("days")
    if not isinstance(days, list) or not days or len(days)>7 or any(type(d) is not int or not 0<=d<=6 for d in days) or len(set(days))!=len(days): raise DomainError("Choose valid weekly days.")
    zone = ZoneInfo(p.get("timezone", "Asia/Kolkata"))
    start, end = p.get("time", "17:00"), p.get("end_time", "18:00")
    def minutes(value):
        if not isinstance(value, str) or not re.fullmatch(r"\d{2}:\d{2}", value): raise DomainError("Use a time such as 17:00.")
        h,m=map(int,value.split(":"))
        if h>23 or m>59: raise DomainError("Choose a valid time.")
        return h*60+m
    length = minutes(end)-minutes(start)
    if not 1 <= length <= 720: raise DomainError("Choose a same-day session window, up to twelve hours.")
    pledge = p.get("pledge") or {}
    if not isinstance(pledge, dict): raise DomainError("Check your pledge settings.")
    enabled = pledge.get("enabled", False)
    if type(enabled) is not bool: raise DomainError("Choose whether to enable your pledge.")
    amount = number(pledge.get("amount_rupees",500),1,1000000,"Choose a whole-rupee pledge amount.")
    cadence = pledge.get("period","weekly")
    if cadence not in {"weekly","monthly"}: raise DomainError("Choose weekly or monthly.")
    phone = text(pledge.get("recipient_phone", ""),0,24)
    if phone and not re.fullmatch(r"\+[1-9][0-9]{7,14}",phone): raise DomainError("Enter the friend's full number with country code, such as +91 followed by the number.")
    c = {"schema_version":4,"id":uid(),"status":"active","activity":activity,"photo_context":photo_context,"goal":text(p.get("goal"),3,120),"reason":text(p.get("reason"),8),
         "days":sorted(days),"time":start,"end_time":end,"timezone":str(zone),"duration_minutes":length,"stake":0,"grace_hours":0,
         "allowed_misses":number(p.get("allowed_misses",1),0,30,"Choose an allowed miss count from 0 to 30."),
         "response_minutes":number(p.get("response_minutes",120),15,1440,"Choose a response cutoff from 15 minutes to a day."),
         "max_reschedules":number(p.get("max_reschedules",1),0,3,"Choose up to three moves per session."),
         "voice_consent":p.get("voice_consent",True) is True,"usage_consent":p.get("usage_consent",False) is True,
         "distraction_threshold_percent":number(p.get("distraction_threshold_percent",50),10,100,"Choose a screen-time threshold from 10 to 100 percent."),
         "pledge":{"enabled":enabled,"amount_rupees":amount,"currency":"INR","period":cadence,"recipient_name":text(pledge.get("recipient_name",""),0,80),"recipient_phone":phone,
                   "recipient_status":"pending_acceptance" if enabled else "disabled","channel_status":"needs_setup" if enabled else "disabled","verified_recipient":False},
         "created_at":iso(now),"consent_version":"4.0"}
    s["commitment"]=c; s["closure"]={"status":"active"}; s["photo_receipts"]={}; s["pledge_alerts"]=[]; s["sms_outbox"]=[]
    s.pop("rest",None)
    s["coach"]={"available":False,"reply":"","proposal":None,"suggested_actions":[]}
    s.pop("invite_challenge",None);s.pop("closure_challenge",None);defaults(s)
    event(s,"commitment.created","A photo-check-in commitment was created. Pledge money stays outside Gritfit.",now)
    schedule(s,now)


def current(s):
    c=s.get("commitment") or {}
    return [w for w in s["windows"] if w.get("commitment_id")==c.get("id")]


def schedule(s, now, horizon=15):
    c=s.get("commitment")
    if not c or c["status"]!="active": return
    local=now.astimezone(ZoneInfo(c["timezone"])); h,m=map(int,c["time"].split(":")); eh,em=map(int,c["end_time"].split(":"))
    for i in range(horizon):
        day=(local+timedelta(days=i)).date()
        if day.weekday() not in c["days"]: continue
        start=datetime(day.year,day.month,day.day,h,m,tzinfo=ZoneInfo(c["timezone"])); end=start.replace(hour=eh,minute=em)
        if end<=now or any(w.get("original_opens_at",w["opens_at"])==iso(start) for w in current(s)): continue
        s["windows"].append({"id":uid(),"commitment_id":c["id"],"activity":c["activity"],"opens_at":iso(start),"original_opens_at":iso(start),"closes_at":iso(end),
                             "response_deadline":iso(end+timedelta(minutes=c["response_minutes"])),"grace_deadline":iso(end+timedelta(minutes=c["response_minutes"])),
                             "state":"scheduled","recovery_state":"Scheduled","stake":0,"stake_status":"NOT_APPLICABLE","started_at":None,"verified_at":None,"verification":None,
                             "recovered":False,"attempts":[],"reschedule_count":0,"evidence":{"start":None,"end":None},"rule_version":"4.0"})
    s["windows"].sort(key=lambda x:x["opens_at"])


def tick(s, now):
    defaults(s); c=s.get("commitment")
    if not c or c.get("schema_version")!=4: return
    if s.get("rest",{}).get("active") and now>time(s["rest"]["until"]):
        s["rest"].update(active=False,ended_at=iso(now))
        s["coach"]["reply"]="Your protected rest period has ended. You can resume gently, extend rest, or adjust your plan. Protected sessions remain exempt."
        event(s,"rest.ended","Protected rest ended. Its sessions remain exempt, with no catch-up alerts.",now)
    schedule(s,now)
    if c["status"]=="paused":
        for w in current(s):
            if time(w["closes_at"])<=now and w["state"] in {"scheduled","open","awaiting_response","in_progress"}:w.update(state="rest",recovery_state="PausedExempt")
        s["coach"].update(available=False,proactive_due=False);s["recovery_coach_available"]=False
        return
    for w in current(s):
        if c["status"]!="active" or w["state"] in {"completed","rest","missed","allowed_skip","cancelled"}: continue
        if w["state"]=="scheduled" and now>=time(w["opens_at"]): w.update(state="open",recovery_state="WindowOpen")
        if now>time(w["closes_at"]) and w["state"] in {"open","in_progress"}: w.update(state="awaiting_response",recovery_state="AwaitingResponse")
        if now>time(w["response_deadline"]) and w["state"]=="awaiting_response" and w.get("evidence_review_until"):
            w["evidence_status"]="unverified"
            w["recovery_state"]="Unverified"
            continue
        if now>time(w["response_deadline"]) and w["state"]=="awaiting_response" and not w.get("evidence_issue"):
            w.update(state="missed",recovery_state="Missed");event(s,"session.missed","An unanswered session passed its agreed response cutoff.",now)
    actual=[w for w in current(s) if w["state"] in MISSES and time(w["closes_at"])<=now and period(c,time(w["original_opens_at"]))==period(c,now)]
    if c["pledge"]["enabled"] and len(actual)>c["allowed_misses"] and c["status"]=="active":
        key=c["id"]+":"+period(c,now)
        if not any(a["id"]==key for a in s["pledge_alerts"]):
            s["pledge_alerts"].append({"id":key,"period":period(c,now),"status":"needs_setup","missed_count":len(actual),"amount_rupees":c["pledge"]["amount_rupees"],
                                      "message":f"GFIT: {len(actual)} recorded unresolved sessions exceeded my agreed allowance. Please check in about our INR {c['pledge']['amount_rupees']} pledge. Protected rest is excluded.","created_at":iso(now)})
    recent=[w for w in current(s) if w["state"] in MISSES|{"completed","rest"} and time(w["closes_at"])<=now]
    proactive=len(recent)>=2 and all(w["state"] in MISSES for w in recent[-2:]) and not s.get("rest",{}).get("active",False)
    s["coach"]["proactive_due"]=proactive
    s["coach"]["available"]=bool(any(w["state"] in MISSES|{"awaiting_response"} and time(w["closes_at"])<=now for w in current(s)) or s.get("rest",{}).get("active"))
    s["recovery_coach_available"]=s["coach"]["available"]


def window(s,p):
    w=get_next((x for x in current(s) if x["id"]==p.get("window_id")))
    if not w: raise DomainError("Choose a session in the current commitment.")
    return w


def get_next(items): return next(iter(items),None)


def protect_rest(s,p,now):
    count=number(p.get("sessions",3),1,30,"Choose one to thirty protected sessions.")
    schedule(s,now,horizon=min(366,count*7+7))
    chosen=[w for w in current(s) if w["state"] in {"scheduled","open","awaiting_response","in_progress","missed","allowed_skip"} and time(w["response_deadline"])>=now-timedelta(days=1)]
    if p.get("window_id"):
        first=window(s,p)
        if first not in chosen:raise DomainError("Only a current eligible session may be protected. Completed or stale sessions cannot be rewritten.")
        chosen=[first]+[w for w in chosen if w["id"]!=first["id"]]
    for w in chosen[:count]: w.update(state="rest",recovery_state="ProtectedRest",evidence_issue=False)
    s["rest"]={"active":True,"sessions":count,"started_at":iso(now),"until":max((w["closes_at"] for w in chosen[:count]),default=iso(now))}
    s["coach"].update(available=False,proposal=None,reply="Take the rest you need. Protected sessions do not count against your pledge.")
    # Pending records must never revive as catch-up penalties.
    for a in s["pledge_alerts"]:
        if a["status"] in {"needs_setup","queued","pending","processing"}: a["status"]="cancelled_by_rest"
    event(s,"rest.started","Protected rest selected. Related pending friend alerts were cancelled.",now)


def outcome(s,p,now):
    w=window(s,p);kind=p.get("outcome")
    if w["state"] in {"completed","rest","cancelled"}: raise DomainError("This session already has a settled outcome.")
    if w["state"] in MISSES and kind == "skip": return
    if w["state"] in MISSES and kind in {"later_today", "reschedule"}: raise DomainError("This session passed its response cutoff. Choose a new future commitment rather than rewriting its outcome.")
    w["miss_reason"]=text(p.get("reason",""),0,300)
    if kind=="rest" or w["miss_reason"].lower() in {"unwell","illness","feeling low","low"}: protect_rest(s,{**p,"sessions":p.get("sessions",3)},now);return
    if kind in {"later_today","reschedule"}:
        c=s["commitment"];start=time(p.get("opens_at"))
        if not now<start<=now+timedelta(days=7) or w["reschedule_count"]>=c["max_reschedules"]: raise DomainError("Choose a future slot within seven days and your agreed move allowance.")
        if kind=="later_today" and start.astimezone(ZoneInfo(c["timezone"])).date()!=now.astimezone(ZoneInfo(c["timezone"])).date(): raise DomainError("Choose a time later today.")
        day=start.astimezone(ZoneInfo(c["timezone"])).date()
        if any(other["id"]!=w["id"] and other["state"]!="cancelled" and time(other["opens_at"]).astimezone(ZoneInfo(c["timezone"])).date()==day for other in current(s)):raise DomainError("That day already has a session. Choose a free day so the two commitments do not overlap.")
        end=start+timedelta(minutes=c["duration_minutes"])
        w.update(opens_at=iso(start),closes_at=iso(end),response_deadline=iso(end+timedelta(minutes=c["response_minutes"])),grace_deadline=iso(end+timedelta(minutes=c["response_minutes"])),state="scheduled",recovery_state="Rescheduled",reschedule_count=w["reschedule_count"]+1,started_at=None,evidence={"start":None,"end":None},evidence_issue=False)
    elif kind=="skip":
        c=s["commitment"];used=sum(x["state"] in MISSES and period(c,time(x["original_opens_at"]))==period(c,now) for x in current(s))
        w.update(state="allowed_skip" if used<c["allowed_misses"] else "missed",recovery_state="Skipped",evidence_issue=False)
    else: raise DomainError("Choose later today, reschedule, skip or protected rest.")
    event(s,"session.outcome","A private session outcome was updated under its agreed rules.",now)


def evidence(s,p,now):
    w=window(s,p);phase=p.get("phase");status=p.get("status");receipt=text(p.get("receipt_id"),1,180)
    if phase not in {"start","end"} or status not in {"context_match","retry","uncertain"}: raise DomainError("Check the native photo assessment result.")
    if p.get("activity")!=s["commitment"].get("photo_context",s["commitment"]["activity"]): raise DomainError("The camera assessment must match this commitment's activity context.")
    if receipt in s["photo_receipts"]: raise DomainError("This assessment receipt has already been used.")
    if w["state"] not in {"open","in_progress","awaiting_response"} or s["commitment"]["status"]!="active": raise DomainError("This session is not eligible for a photo check-in.")
    capture_until=max(time(w["response_deadline"]),time(w.get("evidence_review_until",w["response_deadline"])))
    if not time(w["opens_at"])<=now<=capture_until: raise DomainError("This photo retry period has ended. The session remains unverified, without an automatic pledge penalty.")
    if phase=="end" and not (w["evidence"]["start"] or {}).get("status")=="context_match": raise DomainError("Record an accepted start capture before the end capture.")
    record={"phase":phase,"status":status,"receipt_id":receipt,"assessed_at":iso(now)}
    s["photo_receipts"][receipt]={"window_id":w["id"],"phase":phase}
    w["evidence"][phase]=record;w["evidence_issue"]=status!="context_match"
    w["evidence_status"]="accepted_context" if status=="context_match" else "unverified"
    if status!="context_match":w.setdefault("evidence_review_until",iso(now+timedelta(hours=24)))
    if status=="context_match" and phase=="start": w.update(state="in_progress",recovery_state="PhotoStarted",started_at=iso(now))
    if status=="context_match" and phase=="end": w.update(state="completed",recovery_state="PhotoCheckinRecorded",verified_at=iso(now),verification="On-device activity-context assessment; not proof of exertion",recovered=now>time(w["closes_at"]))
    event(s,"photo.assessed","A minimal activity-context assessment was recorded. No photo was stored in the workspace.",now)


def preferences(s,p):
    options={"appearance":{"light","dark","system"},"coach_character":{"bumi","pip","nori"},"voice_gender":{"male","female"},"voice_style":{"warm","energetic"},"language":{"en"}}
    for key,values in options.items():
        if key in p:
            if p[key] not in values: raise DomainError("Choose a supported preference.")
            s["preferences"][key]=p[key]
    for key in ("reduced_motion","mute_coach"):
        if key in p:
            if type(p[key]) is not bool: raise DomainError("Choose an on/off preference.")
            s["preferences"][key]=p[key]
    if "usage_consent" in p and s.get("commitment"):
        if type(p["usage_consent"]) is not bool: raise DomainError("Choose usage consent on or off.")
        s["commitment"]["usage_consent"]=p["usage_consent"]
        if not p["usage_consent"]: s["usage"]=[]
    if "name" in p:s["name"]=text(p["name"],1,80)


def coach(s,p,now):
    words=text(p.get("text"),1,1000);message(s,words,now,"inbound");low=words.lower()
    proposal=None
    c=s["commitment"]
    name=s["name"].split()[0]
    next_slot=get_next(w for w in current(s) if w["state"] in {"scheduled","open","in_progress"})
    slot= time(next_slot["opens_at"]).astimezone(ZoneInfo(c["timezone"])).strftime("%A at %H:%M") if next_slot else None
    if re.search(r"\b(unwell|sick|feeling low|feel low|need (a )?rest|ill|not (feeling )?well|fever|exhausted|burnt out|injured|under the weather)\b",low) and not re.search(r"\bnot (unwell|sick|ill)\b",low):
        count=2 if re.search(r"\b(two|2)\b",low) else 3
        reply=f"Take the rest you need, {name}. Shall we protect your next {count} sessions? They will not count against your pledge."
        proposal={"id":uid(),"action":"rest","description":f"Protect {count} sessions without notifying your friend","body":{"sessions":count}}
    elif re.search(r"\b(hi|hello|hey|morning)\b",low) and len(low.split())<=4:
        reply=f"Hi {name}, it’s {s['preferences']['coach_character'].title()}. " + (f"Your next session is {slot}. How are you feeling about it?" if slot else "How are you feeling today?")
    elif re.search(r"\b(when|schedule|next session|my plan)\b",low):
        reply=f"Your next session starts {slot}. Your goal is “{c['goal']}”." if slot else "There’s no upcoming session right now. You can review your schedule in My plan."
    elif re.search(r"\b(forgot|forget|slept in|overslept)\b",low):
        reply=f"That happens, {name}. You can turn on a spoken reminder in You. What would help you remember the next one?"
    elif re.search(r"\b(pledge|stake|allowance)\b",low):
        p=c["pledge"]
        reply=(f"Your {p['period']} agreement is ₹{p['amount_rupees']}. It allows {c['allowed_misses']} misses. Protected rest doesn’t count. Gritfit never moves money." if p["enabled"] else "You haven’t set a pledge for this goal.")
    elif any(x in low for x in ("busy","work","study","time")):
        reply="It sounds like the planned time was difficult. Would a specific later slot make the next session easier?"
        c=s.get("commitment") or {};latest=get_next(reversed([w for w in current(s) if time(w["opens_at"])<=now and w["state"] in MISSES|{"awaiting_response","in_progress"}]))
        usage=[u for u in s["usage"] if u.get("coverage_complete") is True and latest and u.get("window_id")==latest["id"]]
        if usage and c.get("usage_consent") and not s.get("rest",{}).get("active"):
            minutes=usage[-1]["minutes"]
            if minutes>c["duration_minutes"]*c["distraction_threshold_percent"]/100:reply=f"Your phone recorded {minutes} minutes in selected apps during that window. That may include work. Would a different session time help?"
    elif any(x in low for x in ("why","reason","motivat")):reply="Your own reason was: “"+(s.get("commitment") or {}).get("reason","Make time for yourself.")+"”"
    elif re.search(r"\b(missed|skip|couldn.t go|could not go|didn.t go)\b",low):
        reply=f"Thanks for checking in, {name}. Was it the timing, how you felt, or something else? If the response window is open, we can still move it."
    else:reply=f"I’m here, {name}. I can help with your next session, your reason for starting, or a break. Which would help most?"
    s["coach"].update(reply=reply,proposal=proposal,suggested_actions=["reschedule","rest","review_plan"]);message(s,reply,now)


def stats(s):
    windows=current(s);done=[w for w in windows if w["state"]=="completed"];miss=[w for w in windows if w["state"] in MISSES]
    return {"total_sessions":len(windows),"completed_sessions":len(done),"missed_sessions":len(miss),"recovered_sessions":sum(w["recovered"] for w in done),"rest_sessions":sum(w["state"]=="rest" for w in windows),"completion_rate":round(len(done)*100/(len(done)+len(miss)),1) if done or miss else None,"virtual_points_held":0,"virtual_points_released":0,"virtual_points_forfeited":0,"evidence_note":"Activity-context assessments are not independent proof of exercise."}


def restore(backup,now):
    if backup.get("version")!=4 or not isinstance(backup.get("state"),dict) or not isinstance(backup.get("profile"),dict):raise DomainError("Choose a valid on-device commitment backup.")
    source=backup["state"];name=text(backup["profile"].get("name"),1,80);s=empty_state(name);defaults(s)
    c=source.get("commitment")
    if not isinstance(c,dict) or c.get("schema_version")!=4:raise DomainError("The backup needs a photo-based commitment.")
    create(s,c,now);s["commitment"]["id"]=text(c.get("id"),1,80)
    if c.get("status") not in {"active","paused","cancelled","closed"}:raise DomainError("The backup commitment status is invalid.")
    s["commitment"]["status"]=c["status"];s["windows"]=[]
    prefs=source.get("preferences",{})
    if not isinstance(prefs,dict):raise DomainError("The backup preferences are invalid.")
    preferences(s,prefs)
    wins=source.get("windows",[])
    if not isinstance(wins,list) or len(wins)>10000:raise DomainError("The backup contains too many sessions.")
    ids=set()
    for old in wins:
        if not isinstance(old,dict):raise DomainError("Check the backup session records.")
        identifier=text(old.get("id"),1,80)
        if identifier in ids:raise DomainError("Duplicate session IDs are not allowed.")
        ids.add(identifier)
        if old.get("state") not in {"scheduled","open","awaiting_response","in_progress","completed","missed","rest","allowed_skip","cancelled"}:raise DomainError("Unknown session state in backup.")
        start,end,deadline=(time(old.get(k)) for k in ("opens_at","closes_at","response_deadline"))
        if not start<end<=deadline:raise DomainError("Invalid session dates in backup.")
        clean={"id":identifier,"commitment_id":s["commitment"]["id"],"activity":s["commitment"]["activity"],"opens_at":iso(start),"original_opens_at":iso(time(old.get("original_opens_at",old["opens_at"]))),"closes_at":iso(end),"response_deadline":iso(deadline),"grace_deadline":iso(deadline),"state":old["state"],"recovery_state":text(old.get("recovery_state","Imported"),0,80),"stake":0,"stake_status":"NOT_APPLICABLE","started_at":None,"verified_at":None,"verification":None,"recovered":old.get("recovered") is True,"attempts":[],"reschedule_count":number(old.get("reschedule_count",0),0,3,"Invalid move count."),"evidence":{"start":None,"end":None},"rule_version":"4.0","evidence_issue":old.get("evidence_issue") is True}
        for key in ("started_at","verified_at"):
            if old.get(key) is not None:clean[key]=iso(time(old[key]))
        if old.get("evidence_review_until"):
            clean["evidence_review_until"]=iso(time(old["evidence_review_until"]))
            clean["evidence_status"]="unverified" if clean["state"]!="completed" else "accepted_context"
        if clean["state"]=="completed":
            if not clean["verified_at"]:raise DomainError("Completed sessions need a recorded assessment date.")
            clean["verification"]="Imported activity-context assessment; not independently verified"
        old_evidence=old.get("evidence",{})
        if not isinstance(old_evidence,dict):raise DomainError("Invalid evidence metadata.")
        for phase in ("start","end"):
            record=old_evidence.get(phase)
            if record:
                if not isinstance(record,dict) or record.get("status") not in {"context_match","retry","uncertain"}:raise DomainError("Invalid assessment metadata.")
                clean["evidence"][phase]={"phase":phase,"status":record["status"],"receipt_id":text(record.get("receipt_id"),1,180),"assessed_at":iso(time(record.get("assessed_at")))}
                receipt=clean["evidence"][phase]["receipt_id"]
                if receipt in s["photo_receipts"]:raise DomainError("Duplicate evidence receipt in backup.")
                s["photo_receipts"][receipt]={"window_id":identifier,"phase":phase}
        s["windows"].append(clean)
    s["windows"].sort(key=lambda x:x["opens_at"])
    for key in ("events","messages"):
        records=source.get(key,[])
        if not isinstance(records,list) or len(records)>10000:raise DomainError("Invalid backup history.")
        for r in records:
            if not isinstance(r,dict):raise DomainError("Invalid history record.")
            at=iso(time(r.get("created_at")))
            if key=="events":s[key].append({"id":text(r.get("id"),1,80),"type":text(r.get("type"),1,100),"detail":text(r.get("detail",""),0,1000),"created_at":at})
            else:s[key].append({"id":text(r.get("id"),1,80),"body":text(r.get("body",""),0,1000),"direction":"inbound" if r.get("direction")=="inbound" else "outbound","channel":"in_app","created_at":at,"window_id":None,"external_eligible":False})
    event(s,"backup.imported","Only validated non-image records were restored. Recipient verification must be configured again.",now)
    return {"version":1,"profile":{"id":uid(),"name":name,"created_at":iso(now)},"state":s,"voice":None,"device_receipts":{},"workout_receipts":[],"reminder_receipts":{},"last_sync":None}


def phone_match(configured, sender):
    a=re.sub(r"[^0-9]","",configured);b=re.sub(r"[^0-9]","",sender)
    return bool(a and b and (a==b or len(a)==10 and b=="91"+a))


def prepare_sms(s,kind,now):
    c=s["commitment"];pledge=c["pledge"]
    if not pledge["enabled"] or not pledge["recipient_phone"]:raise DomainError("Set an enabled pledge and its friend number first.")
    if kind=="closure" and not pledge["verified_recipient"]:raise DomainError("Your friend must accept the invitation before mutual closure can be requested.")
    existing=s.get(kind+"_challenge")
    if existing and not existing.get("used") and time(existing["expires_at"])>now:
        latest=get_next(item for item in reversed(s["sms_outbox"]) if item["kind"]==kind)
        if latest and latest["status"] not in {"failed","cancelled_by_pause","cancelled_before_send"}:return
    for item in s["sms_outbox"]:
        if item["kind"]==kind and item["status"] in {"prepared","processing","queued"}:item["status"]="expired"
    code=secrets.token_hex(3).upper()
    challenge={"code":code,"commitment_id":c["id"],"phone":pledge["recipient_phone"],"expires_at":iso(now+timedelta(hours=72)),"used":False}
    s[kind+"_challenge"]=challenge
    content=(f"GFIT: Accept my INR {pledge['amount_rupees']} {pledge['period']} fitness pledge? Allow {c['allowed_misses']} misses; rest excluded. Reply GFIT JOIN {code}." if kind=="invite"
             else f"GFIT: Please review our fitness commitment. If you agree it can close, reply GFIT CLOSE {code}. No payment is made by the app.")
    if len(content)>160 or not content.isascii():raise DomainError("This agreement cannot fit the supported single SMS format.")
    s["sms_outbox"].append({"id":uid(),"kind":kind,"commitment_id":c["id"],"phone":pledge["recipient_phone"],"message":content,"status":"prepared","created_at":iso(now)})


def sms_queue(s,now):
    c=s["commitment"];p=c["pledge"];cap=s["sms_capability"]
    if c["status"] not in {"active","paused"}:return []
    if not all(cap.get(k) is True for k in ("enabled","permission_granted","sim_available","allowance_confirmed")):return []
    pending=[]
    for item in s["sms_outbox"]+s["pledge_alerts"]:
        if item.get("status")=="processing" and time(item["processing_at"])<now-timedelta(minutes=10):item["status"]="unknown"
        if item.get("status") not in {"prepared","needs_setup","queued"}:continue
        if item.get("commitment_id",c["id"])!=c["id"]:continue
        if item.get("kind") not in {"invite","closure"}:
            if item["period"]!=period(c,now):item["status"]="expired_period";continue
            if c["status"]!="active" or s.get("rest",{}).get("active") or not p["verified_recipient"]:continue
            actual=sum(w["state"] in MISSES and period(c,time(w["original_opens_at"]))==item["period"] for w in current(s))
            if actual<=c["allowed_misses"]:item["status"]="cancelled_by_correction";continue
        if item.get("kind") in {"invite","closure"}:
            challenge=s.get(item["kind"]+"_challenge")
            if not challenge or challenge["used"] or time(challenge["expires_at"])<=now:continue
        if not item["message"].isascii() or len(item["message"])>160:continue
        # Reserve before the OS call. Interrupted/unknown sends are never blindly retried.
        item.update(status="processing",processing_at=iso(now))
        pending.append({"id":item["id"],"kind":item.get("kind","pledge"),"commitment_id":c["id"],"phone":item.get("phone",p["recipient_phone"]),"message":item["message"]})
    return pending


def authorize_sms(s,identifier,now):
    item=get_next(a for a in s["sms_outbox"]+s["pledge_alerts"] if a["id"]==identifier)
    c=s["commitment"];p=c["pledge"]
    if not item or item["status"]!="processing":return {"allowed":False}
    okay=all(s["sms_capability"].get(k) is True for k in ("enabled","permission_granted","sim_available","allowance_confirmed")) and c["status"] in {"active","paused"}
    if item.get("kind") not in {"invite","closure"}:okay=okay and c["status"]=="active" and p["verified_recipient"] and item["period"]==period(c,now) and not s.get("rest",{}).get("active",False)
    if not okay:item["status"]="cancelled_before_send";return {"allowed":False}
    return {"allowed":True,"id":item["id"],"phone":item.get("phone",p["recipient_phone"]),"message":item["message"]}


def recipient_reply(s,p,now):
    c=s["commitment"];sender=text(p.get("phone"),1,24);words=text(p.get("text"),1,160).upper()
    match=re.fullmatch(r"GFIT (JOIN|CLOSE) ([A-F0-9]{6})",words)
    if not match or not phone_match(c["pledge"]["recipient_phone"],sender):return {"ok":True,"ignored":True}
    kind="invite" if match[1]=="JOIN" else "closure";challenge=s.get(kind+"_challenge")
    if not challenge or challenge["used"] or challenge["commitment_id"]!=c["id"] or time(challenge["expires_at"])<=now or not secrets.compare_digest(challenge["code"],match[2]):return {"ok":True,"ignored":True}
    if not all(s["sms_capability"].get(k) is True for k in ("enabled","permission_granted","sim_available","allowance_confirmed")):return {"ok":True,"ignored":True}
    challenge["used"]=True
    if kind=="invite":c["pledge"].update(verified_recipient=True,recipient_status="accepted",accepted_at=iso(now));event(s,"friend.accepted","The configured friend replied to the invitation through the native SMS receiver.",now)
    else:
        if s["closure"].get("status")!="awaiting_friend":return {"ok":True,"ignored":True}
        s["closure"].update(status="confirmed_closed",confirmed_at=iso(now));c["status"]="closed"
        event(s,"closure.confirmed","The configured friend confirmed mutual closure through the native SMS receiver.",now)
    return {"ok":True,"kind":kind}


def dispatch(w,request,now):
    s=w["state"];defaults(s);p=request.get("body") or {};path=request.get("path","").split("?",1)[0];method=request.get("method","GET").upper();native=request.get("native") is True
    if path.startswith("/api/"):path=path[4:]
    if not isinstance(p,dict):raise DomainError("Use object fields.")
    if path.startswith("/device/") and not native:raise DomainError("Native device permission is required for this action.")
    if path=="/commitment" and method=="POST":create(s,p,now)
    elif path=="/state" and method=="GET":pass
    elif path=="/settings" and method=="POST":preferences(s,p);w["profile"]["name"]=s["name"]
    elif path in {"/session/start","/session/complete"} and method=="POST":
        win=window(s,p)
        if path.endswith("complete") and win["state"]!="completed":raise DomainError("Completion requires the native start and end photo assessments. No timer or manual claim can bypass them.")
        if path.endswith("start") and win["state"] not in {"open","awaiting_response","in_progress"}:raise DomainError("This session is not ready to start.")
    elif path in {"/device/photo-assessment","/device/evidence"} and method=="POST":evidence(s,p,now)
    elif path=="/session/outcome" and method=="POST":outcome(s,p,now)
    elif path=="/rest" and method=="POST":protect_rest(s,p,now)
    elif path=="/rest/resume" and method=="POST":s["rest"]={"active":False};event(s,"rest.resumed","You chose to resume. Protected sessions remain exempt.",now)
    elif path=="/messages" and method=="POST":coach(s,p,now)
    elif path=="/coach/confirm" and method=="POST":
        proposal=s["coach"].get("proposal")
        if not proposal or proposal["id"]!=p.get("proposal_id"):raise DomainError("Review the current proposed action first.")
        if proposal["action"]=="rest":protect_rest(s,proposal["body"],now)
        s["coach"]["proposal"]=None
    elif path=="/actions" and method=="POST":
        action=p.get("action")
        if s["commitment"]["status"]=="closed":raise DomainError("This goal is closed. Create a new commitment instead of reactivating it.")
        if action in {"finish","checkin","start","usage","capture"}:raise DomainError("Use the photo check-in flow. This legacy action cannot settle your session.")
        if action not in {"pause","resume","cancel","played","recommit"}:raise DomainError("This action is unavailable.")
        if action in {"pause","resume","cancel"}:
            s["commitment"]["status"]={"pause":"paused","resume":"active","cancel":"cancelled"}[action]
            if action!="resume":
                for item in s["sms_outbox"]+s["pledge_alerts"]:
                    if item["status"] in {"prepared","needs_setup","queued","processing"}:item["status"]="cancelled_by_pause" if action=="pause" else "cancelled"
        if action=="recommit":s["coach"]["reply"]="Your intention is saved. Choose a specific next slot; a promise is not a photo check-in."
    elif path=="/insights" and method=="GET":return stats(s)
    elif path=="/pledge/alerts" and method=="GET":return {"alerts":s["pledge_alerts"],"pledge":s["commitment"]["pledge"]}
    elif path=="/pledge/invite" and method=="POST":prepare_sms(s,"invite",now)
    elif path=="/closure/request" and method=="POST":
        if s["commitment"]["pledge"]["enabled"]:
            prepare_sms(s,"closure",now)
            s["closure"]={"status":"awaiting_friend","requested_at":iso(now),"delivery_status":"needs_setup"}
            event(s,"closure.requested","Mutual closure requires an actual verified friend reply.",now)
        else:
            s["closure"]={"status":"closed","closed_at":iso(now),"friend_required":False};s["commitment"]["status"]="closed"
            event(s,"closure.completed","An unpledged goal was closed by its owner. No friend acknowledgement was claimed.",now)
    elif path=="/closure/cancel" and method=="POST":
        if s["closure"].get("status")=="confirmed_closed":raise DomainError("A confirmed closed goal cannot be reopened by withdrawing the request.")
        s["closure"]={"status":"active"}
        if s.get("closure_challenge"):s["closure_challenge"]["used"]=True
        for item in s["sms_outbox"]:
            if item.get("kind")=="closure" and item["status"] in {"prepared","processing","queued"}:item["status"]="cancelled"
    elif path in {"/closure/confirm","/device/closure-confirm"}:raise DomainError("A configured recipient-verification channel is required. The owner cannot confirm on their friend's behalf.")
    elif path=="/device/sms-config" and method=="GET":return {"enabled":s["sms_capability"]["enabled"],"phone":s["commitment"]["pledge"]["recipient_phone"],"reply_prefix":"GFIT","channel_status":s["commitment"]["pledge"]["channel_status"]}
    elif path=="/device/sms-capability" and method=="POST":
        for key in ("enabled","permission_granted","sim_available","allowance_confirmed"):s["sms_capability"][key]=p.get(key) is True
        s["commitment"]["pledge"]["channel_status"]="ready" if all(s["sms_capability"].values()) else "needs_setup"
    elif path=="/device/pledge-alerts" and method=="GET":return {"alerts":sms_queue(s,now)}
    elif path=="/device/pledge-alerts/authorize" and method=="POST":return authorize_sms(s,p.get("id"),now)
    elif path=="/device/pledge-alerts/receipt" and method=="POST":
        item=get_next(a for a in s["sms_outbox"]+s["pledge_alerts"] if a["id"]==p.get("id"))
        status=p.get("status")
        if not item or status not in {"sent","delivered","failed","unknown"}:raise DomainError("Choose a known prepared SMS and a valid result.")
        if item["status"] not in {"processing","sent","failed","unknown","delivered"}:raise DomainError("The native sender did not reserve this SMS.")
        if item["status"]!="delivered" and not(item["status"]=="sent" and status in {"failed","unknown"}):item.update(status=status,updated_at=iso(now))
        return {"ok":True}
    elif path=="/device/recipient-reply" and method=="POST":return recipient_reply(s,p,now)
    elif path=="/device/windows" and method=="GET":return {"windows":[win for win in current(s) if win["state"] in {"scheduled","open","awaiting_response","in_progress","missed","allowed_skip"} and time(win["closes_at"])>=now-timedelta(days=7)],"now":iso(now),"duration_minutes":s["commitment"]["duration_minutes"],"usage_consent":s["commitment"]["usage_consent"]}
    elif path in {"/device/sync","/device/usage"} and method=="POST":
        win=window(s,p);start,end=time(p.get("starts_at")),time(p.get("ends_at"));minutes=p.get("minutes")
        if p.get("type","usage" if path=="/device/usage" else None)!="usage":raise DomainError("Activity records cannot bypass the agreed photo check-in.")
        if not s["commitment"]["usage_consent"] or start!=time(win["opens_at"]) or end!=time(win["closes_at"]) or end>now or type(minutes) is not int or not 0<=minutes<=s["commitment"]["duration_minutes"]:raise DomainError("Check the exact-window usage report and consent.")
        complete=p.get("coverage_complete") is True and time(p.get("observed_since"))<=start
        record={"window_id":win["id"],"minutes":minutes,"coverage_complete":complete}
        digest=hashlib.sha256(json.dumps(record,sort_keys=True).encode()).hexdigest()
        identifier=text(p.get("event_id",digest),1,160)
        if identifier in w["device_receipts"]:
            if w["device_receipts"][identifier]!=digest:raise DomainError("A usage event ID cannot be reused for changed evidence.")
            return {"ok":True,"duplicate":True}
        w["device_receipts"][identifier]=digest
        s["usage"].append({"window_id":win["id"],"minutes":minutes,"coverage_complete":complete,"created_at":iso(now)})
        return {"ok":True,"duplicate":False}
    elif path=="/device/reminders" and method=="GET":
        c=s["commitment"];hour=now.astimezone(ZoneInfo(c["timezone"])).hour
        return {"reminders":reminders(w,now),"now":iso(now),"timezone":c["timezone"]}
    elif path=="/device/reminders/ack" and method=="POST":
        identifier=text(p.get("id"),1,160)
        if identifier in w["reminder_receipts"]:return {"ok":True,"duplicate":True}
        item=get_next(i for i in reminders(w,now) if i["id"]==identifier)
        if not item:raise DomainError("This reminder is no longer eligible.")
        w["reminder_receipts"][identifier]=iso(now)
        if identifier.startswith("coach:"):s["interventions"].append({"id":identifier,"kind":"coach_notification","created_at":iso(now),"played_at":None})
        return {"ok":True,"duplicate":False}
    elif path=="/export" and method=="GET":return {"format":FORMAT,"version":4,"profile":deepcopy(w["profile"]),"state":public_state(s),"exported_at":iso(now)}
    elif path in {"/account","/account/reset"} and method=="DELETE":w.clear();w.update({"version":1,"profile":None,"state":None,"voice":None,"device_receipts":{},"workout_receipts":[],"reminder_receipts":{},"last_sync":None});return {"ok":True,"reset":True}
    elif path=="/privacy" and method=="GET":return {"free_only":True,"on_device":True,"photo_retention":"No photo bytes are stored in the workspace.","voice_retention_days":0,"recording":"App voice is chosen in You. Voice transcription depends on the phone recognizer."}
    elif path=="/integrations" and method=="GET":return {"providers":[],"free_only":True,"on_device":True}
    elif path=="/devices" and method=="GET":return {"devices":[]}
    else:raise DomainError("This action is unavailable in the photo-based commitment app.")
    tick(s,now)
    return body(w,now)
