import asyncio
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .domain import DomainError, act, create_commitment, dt, empty_state, event, iso, message, seed_demo, tick, uid
from .store import Store
from .devices import register_devices
from .providers import provider_status
from .integrations import forget_call_recordings, register_integrations
from .agent import GuardedTools, model_reply
from .jobs import process_due_jobs, schedule_cleanup_job, schedule_state_jobs

ROOT = Path(__file__).resolve().parent.parent


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(default="", max_length=80)


def utcnow():
    return datetime.now(timezone.utc)


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    key = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1)
    return salt + ":" + key.hex()


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create_app(db_path=None):
    store = Store(db_path or os.environ.get("GRITFIT_DB", ROOT / "data" / "gritfit.sqlite"))
    attempts = defaultdict(deque)
    external_runtime = None

    def scheduler_pass():
        with store.connect() as db:
            now = utcnow()
            schedule_cleanup_job(db, now)
            for row in db.execute("SELECT id, state FROM users WHERE demo=0").fetchall():
                state = json.loads(row["state"])
                before = json.dumps(state)
                tick(state, now)
                if before != json.dumps(state):
                    store.save(db, row["id"], state)
                else:
                    schedule_state_jobs(db, row["id"], state)
            db.execute("DELETE FROM sessions WHERE expires < ?", (time.time(),))
            db.execute("DELETE FROM users WHERE demo=1 AND created_at < ?", (time.time() - 86400,))
        process_due_jobs(store, now=now)
        if external_runtime:
            for _ in range(5):
                external_runtime.process_one()

    @asynccontextmanager
    async def lifespan(app):
        async def loop():
            while True:
                await asyncio.to_thread(scheduler_pass)
                await asyncio.sleep(30)
        task = asyncio.create_task(loop())
        yield
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    app = FastAPI(title="Gritfit", version="0.1.0", lifespan=lifespan)
    app.state.store = store

    @app.middleware("http")
    async def security(request, call_next):
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin")
            expected = str(request.base_url).rstrip("/")
            if origin and origin != expected:
                return JSONResponse({"detail": "Cross-origin requests are not allowed."}, status_code=403)
        try:
            content_length = int(request.headers.get("content-length", "0") or "0")
        except ValueError:
            return JSONResponse({"detail": "Invalid Content-Length."}, status_code=400)
        if content_length > 2_500_000:
            return JSONResponse({"detail": "Upload must be under 2 MB."}, status_code=413)
        response = await call_next(request)
        response.headers.update({
            "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
            "Referrer-Policy": "same-origin", "Permissions-Policy": "microphone=(self), camera=(), geolocation=()",
            "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; media-src 'self' blob:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
        })
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(DomainError)
    async def domain_error(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=400)

    def limit(request, category, maximum=12):
        key = (request.client.host if request.client else "local", category)
        q = attempts[key]
        now = time.monotonic()
        while q and q[0] < now - 600:
            q.popleft()
        if len(q) >= maximum:
            raise HTTPException(429, "Too many attempts. Try again in ten minutes.")
        q.append(now)

    def identity(db, request, mutate=False):
        token = request.cookies.get("gritfit_session", "")
        row = db.execute("SELECT u.*, s.csrf FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires>?", (token_hash(token), time.time())).fetchone()
        if not row:
            raise HTTPException(401, "Sign in or open the demo to continue.")
        if mutate and not hmac.compare_digest(request.headers.get("x-csrf-token", ""), row["csrf"]):
            raise HTTPException(403, "Your session token changed. Reload the page and try again.")
        return row

    def load(row):
        state = json.loads(row["state"])
        state.setdefault("call_recording_consent", False)
        now = dt(state["clock"]) if state["demo"] else utcnow()
        tick(state, now)
        return state, now

    def body(row, state, now):
        return {"state": state, "csrf": row["csrf"], "now": iso(now),
                "user": {"id": row["id"], "name": state["name"], "email": row["email"], "demo": state["demo"]}}

    register_devices(app, store, identity, load, body)
    external_runtime = register_integrations(app, store, identity, load, body)

    @app.get("/api/integrations")
    def integrations(request: Request):
        with store.connect() as db:
            identity(db, request)
        return {"providers": provider_status()}

    def login_response(db, user_id, request):
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        # Rotate and invalidate the current session when signing in again.
        old = request.cookies.get("gritfit_session")
        if old:
            db.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash(old),))
        row = db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        lifetime = 86400 if row["demo"] else 30 * 86400
        db.execute("INSERT INTO sessions VALUES (?, ?, ?, ?)", (token_hash(token), user_id, csrf, time.time() + lifetime))
        row = dict(row)
        row["csrf"] = csrf
        state, now = load(row)
        store.save(db, user_id, state)
        response = JSONResponse(body(row, state, now))
        response.set_cookie("gritfit_session", token, httponly=True, samesite="strict", secure=request.url.scheme == "https", max_age=lifetime)
        return response

    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": "0.1.0", "mode": "free-local", "paid_services": False}

    @app.post("/api/auth/demo")
    def demo(request: Request):
        limit(request, "demo", 30)
        with store.connect() as db:
            user_id = uid()
            state = seed_demo()
            db.execute("INSERT INTO users VALUES (?, NULL, NULL, ?, ?, 1)", (user_id, json.dumps(state), time.time()))
            return login_response(db, user_id, request)

    @app.post("/api/auth/register")
    def register(p: Credentials, request: Request):
        limit(request, "register")
        email = p.email.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or not p.name.strip():
            raise HTTPException(400, "Enter your name and a valid email address.")
        with store.connect() as db:
            if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
                raise HTTPException(409, "An account already uses this email. Sign in instead.")
            user_id = uid()
            db.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?, 0)", (user_id, email, password_hash(p.password), json.dumps(empty_state(p.name.strip())), time.time()))
            return login_response(db, user_id, request)

    @app.post("/api/auth/login")
    def login(p: Credentials, request: Request):
        limit(request, "login")
        with store.connect() as db:
            row = db.execute("SELECT * FROM users WHERE email=?", (p.email.strip().lower(),)).fetchone()
            stored = row["password_hash"] if row else "0" * 32 + ":" + "0" * 128
            actual = password_hash(p.password, stored.split(":")[0])
            if not row or not hmac.compare_digest(stored, actual):
                raise HTTPException(401, "Email or password is incorrect.")
            return login_response(db, row["id"], request)

    @app.post("/api/auth/logout")
    def logout(request: Request):
        with store.connect() as db:
            identity(db, request, True)
            db.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash(request.cookies.get("gritfit_session", "")),))
        response = JSONResponse({"ok": True})
        response.delete_cookie("gritfit_session")
        return response

    @app.get("/api/state")
    def state(request: Request):
        with store.connect() as db:
            row = identity(db, request)
            state, now = load(row)
            store.save(db, row["id"], state)
            return body(row, state, now)

    def mutate(request, fn):
        with store.connect() as db:
            row = identity(db, request, True)
            state, now = load(row)
            fn(state, now, db, row)
            store.save(db, row["id"], state)
            return body(row, state, dt(state["clock"]) if state["demo"] else now)

    @app.post("/api/commitment")
    def commitment(p: dict, request: Request):
        return mutate(request, lambda s, n, db, r: create_commitment(s, p, n))

    @app.post("/api/actions")
    def actions(p: dict, request: Request):
        if p.get("action") not in {"start", "finish", "checkin", "recommit", "pause", "resume", "usage", "played"}:
            raise HTTPException(400, "That action is not available from the browser.")
        return mutate(request, lambda s, n, db, r: act(s, p["action"], p, n))

    @app.post("/api/messages")
    def messages(p: dict, request: Request):
        text = str(p.get("text", "")).strip()
        if not 1 <= len(text) <= 1000:
            raise HTTPException(400, "Write a message of up to 1000 characters.")
        limit(request, "messages", 60)
        with store.connect() as db:
            row = identity(db, request, True)
            s, now = load(row)
            user_id = row["id"]
            message(s, text, now, "inbound")
            event(s, "message.received", "In-app message received; provider delivery requires the external outbox.", now)
            store.save(db, user_id, s)
        # Slow inference runs on a detached snapshot without holding SQLite's writer.
        snapshot = json.loads(json.dumps(s))
        intentions = []
        proposed = model_reply(snapshot, now, text, intentions)
        if not proposed:
            intentions = []
        word = text.lower()
        if any(w in word for w in ["done", "finished", "complete"]):
            fallback = "I've heard your check-in. A message is a self-report; open your session and use its timer to record app completion evidence. Your points stay held until then."
        elif any(w in word for w in ["tired", "busy", "miss", "hard", "can't"]):
            fallback = "Some days are harder to make room for. You can use the 24-hour recovery window or pause your plan in settings. Your next small step is enough."
        elif any(w in word for w in ["reason", "why", "motivat"]):
            fallback = ("Here are your exact words: “" + s["commitment"]["reason"] + "”") if s["commitment"] else "Start by telling me what moving more would make possible for you. You can save it with your first commitment."
        else:
            fallback = "I'm your local, rule-based recovery coach. I can help you find your next session, remember your reason, or understand your recovery window. Your dashboard has the next step."
        with store.connect() as db:
            row = identity(db, request, True)
            if row["id"] != user_id:
                raise HTTPException(409, "Account changed while responding. Reload to continue.")
            s, now = load(row)
            reply = proposed or fallback
            for run in snapshot["agent_runs"]:
                if run["action"] in {"claude_reply", "ollama_reply", "safe_text_fallback"} and not any(r["id"] == run["id"] for r in s["agent_runs"]):
                    s["agent_runs"].append(run)
            if proposed:
                candidate = json.loads(json.dumps(s))
                tools = GuardedTools(candidate, now)
                accepted = True
                for name, args in intentions:
                    try:
                        tools.execute(name, args)
                    except DomainError:
                        accepted = False
                        reply = "Your plan changed while I was responding. Your dashboard has the current next step."
                        break
                if accepted:
                    s = candidate
            message(s, reply, now)
            store.save(db, user_id, s)
            return body(row, s, now)

    @app.post("/api/settings")
    def settings(p: dict, request: Request):
        def update(s, now, db, row):
            if "name" in p:
                name = str(p["name"]).strip()
                if not 1 <= len(name) <= 80:
                    raise DomainError("Your name must be 1–80 characters.")
                s["name"] = name
            if "ai_consent" in p:
                if type(p["ai_consent"]) is not bool:
                    raise DomainError("AI data-sharing consent must be on or off.")
                s["ai_consent"] = p["ai_consent"]
            if "call_recording_consent" in p:
                enabled = p["call_recording_consent"]
                if type(enabled) is not bool:
                    raise DomainError("Call recording consent must be on or off.")
                if enabled and (not s.get("external_opt_in") or not s.get("commitment")
                                or not s["commitment"].get("voice_consent")):
                    raise DomainError("Enable external call consent and voice consent before allowing call recording.")
                s["call_recording_consent"] = enabled
                if not enabled:
                    forget_call_recordings(db, row["id"], now)
            if s["commitment"]:
                for key in ("voice_consent", "usage_consent"):
                    if key in p:
                        if type(p[key]) is not bool:
                            raise DomainError("Consent must be on or off.")
                        s["commitment"][key] = p[key]
                        if key == "voice_consent":
                            s["voice_revision"] = uid()
                if p.get("voice_consent") is False:
                    s["call_recording_consent"] = False
                    forget_call_recordings(db, row["id"], now)
                    db.execute("DELETE FROM voice_samples WHERE user_id=?", (row["id"],))
                    db.execute("DELETE FROM voice_profiles WHERE user_id=?", (row["id"],))
                    db.execute("DELETE FROM call_media WHERE user_id=?", (row["id"],))
                    db.execute("UPDATE outbox SET status='blocked' WHERE user_id=? AND kind='call' AND status='pending'", (row["id"],))
                    s["voice_available"] = False
                if p.get("usage_consent") is False:
                    s["usage"] = []
            event(s, "settings.updated", "Settings and versioned consent updated.", now)
        return mutate(request, update)

    @app.post("/api/voice/challenge")
    def recording_challenge(request: Request):
        def issue(s, now, db, row):
            if not s["commitment"] or not s["commitment"]["voice_consent"]:
                raise DomainError("Enable voice recording consent first.")
            words = ("river", "sunrise", "garden", "ocean", "forest", "silver", "window", "summer", "mountain", "morning", "orange", "yellow")
            s["voice_challenge"] = {"phrase": "my code is " + " ".join(secrets.choice(words) for _ in range(3)),
                                    "expires_at": iso(utcnow() + timedelta(minutes=5)), "id": uid()}
        return mutate(request, issue)

    @app.post("/api/voice")
    async def upload_voice(request: Request):
        audio = await request.body()
        mime = request.headers.get("content-type", "").split(";")[0]
        if mime not in {"audio/webm", "audio/ogg", "audio/mp4", "audio/wav"} or not 100 <= len(audio) <= 2_000_000:
            raise HTTPException(400, "Record an audio clip under 2 MB using a supported browser.")
        def upload(s, now, db, row):
            if not s["commitment"] or not s["commitment"]["voice_consent"]:
                raise DomainError("Enable recording consent in your commitment first.")
            db.execute("INSERT OR REPLACE INTO voice_samples VALUES (?, ?, ?, ?)", (row["id"], audio, mime, s["commitment"]["reason"]))
            db.execute("DELETE FROM voice_profiles WHERE user_id=?", (row["id"],))
            db.execute("DELETE FROM call_media WHERE user_id=?", (row["id"],))
            s["voice_available"] = True
            s["voice_revision"] = uid()
            challenge = s.pop("voice_challenge", None)
            s["voice_proof"] = challenge if challenge and dt(challenge["expires_at"]) > utcnow() else None
            event(s, "voice.recorded", "Original voice recording saved privately. No clone was created.", now)
        return mutate(request, upload)

    @app.get("/api/voice")
    def get_voice(request: Request):
        with store.connect() as db:
            row = identity(db, request)
            sample = db.execute("SELECT * FROM voice_samples WHERE user_id=?", (row["id"],)).fetchone()
            state = json.loads(row["state"])
            if not sample or not state["commitment"] or not state["commitment"]["voice_consent"]:
                raise HTTPException(404, "No voice recording is available.")
            return Response(sample["content"], media_type=sample["mime"])

    @app.delete("/api/voice")
    def delete_voice(request: Request):
        def remove(s, now, db, row):
            db.execute("DELETE FROM voice_samples WHERE user_id=?", (row["id"],))
            db.execute("DELETE FROM voice_profiles WHERE user_id=?", (row["id"],))
            db.execute("DELETE FROM call_media WHERE user_id=?", (row["id"],))
            s["voice_available"] = False
            s["voice_revision"] = uid()
            s.pop("voice_proof", None)
            s.pop("voice_challenge", None)
            event(s, "voice.deleted", "Voice recording deleted.", now)
        return mutate(request, remove)

    @app.post("/api/lab")
    def lab(p: dict, request: Request):
        def run(s, now, db, row):
            if not s["demo"]:
                raise HTTPException(403, "Scenario controls are only available in an isolated demo.")
            step = p.get("step")
            if step == "reset":
                old_events = s["events"]
                fresh = seed_demo(s["name"])
                s.clear()
                s.update(fresh)
                s["events"] = old_events + s["events"]
                event(s, "demo.reset", "Demo scenario reset; previous events retained.", dt(s["clock"]))
                return
            w = s["windows"][0]
            now = dt(s["clock"])
            if step == "miss":
                if w["state"] not in ("scheduled", "open"):
                    raise DomainError("Reset the demo to replay a missed session.")
                now = dt(w["closes_at"]) + timedelta(seconds=1)
                tick(s, now)
            elif step in ("partial", "complete"):
                if w["state"] != "missed":
                    raise DomainError("Simulate a missed session first.")
                act(s, "usage", {"window_id": w["id"], "minutes": 22, "coverage_complete": step == "complete"}, now, trusted=True)
            elif step == "recommit":
                act(s, "recommit", {"window_id": w["id"]}, now)
            elif step == "recover":
                if w["state"] != "missed":
                    raise DomainError("Simulate a missed session first.")
                now += timedelta(minutes=30)
                act(s, "verify_demo", {"window_id": w["id"]}, now, trusted=True)
            elif step == "forfeit":
                if w["recovery_state"] != "VoiceIntervention":
                    raise DomainError("Simulate a miss and complete usage evidence first, then choose the no-response ending.")
                # These are explicitly simulated delivery receipts, never real calls.
                w["attempts"] = [{"channel": "in_app", "at": iso(now)},
                                   {"channel": "call", "at": iso(now + timedelta(hours=1))},
                                   {"channel": "in_app", "at": iso(now + timedelta(hours=2))}]
                event(s, "demo.retries", "Three reminder attempts across two channels simulated.", now)
                now = dt(w["grace_deadline"]) + timedelta(seconds=1)
                w["recovery_state"] = "NoResponse"
                act(s, "capture", {"window_id": w["id"]}, now, trusted=True)
            elif step == "finish_timer":
                if not w["started_at"]:
                    raise DomainError("Start the demo session timer first.")
                now = max(now, dt(w["started_at"]) + timedelta(minutes=s["commitment"]["duration_minutes"]))
                act(s, "finish", {"window_id": w["id"]}, now)
            else:
                raise DomainError("Choose a supported scenario step.")
            s["clock"] = iso(now)
        return mutate(request, run)

    @app.get("/api/export")
    def export(request: Request):
        with store.connect() as db:
            row = identity(db, request)
            state, now = load(row)
            sample = db.execute("SELECT * FROM voice_samples WHERE user_id=?", (row["id"],)).fetchone()
            profile = db.execute("SELECT * FROM voice_profiles WHERE user_id=?", (row["id"],)).fetchone()
            return JSONResponse({"version": 1, "exported_at": iso(utcnow()), "email": row["email"], "state": state,
                                 "devices": [dict(d) for d in db.execute("SELECT id,name,created_at,last_sync,revoked FROM devices WHERE user_id=?", (row["id"],))],
                                 "external_stakes": [dict(d) for d in db.execute("SELECT * FROM external_stakes WHERE user_id=?", (row["id"],))],
                                 "call_recordings": [dict(d) for d in db.execute("SELECT recording_sid,call_sid,window_id,status,transcript,recorded_at,expires FROM call_recordings WHERE user_id=?", (row["id"],))],
                                 "provider_receipts": [dict(d) for d in db.execute("SELECT id,kind,status,result,created_at FROM outbox WHERE user_id=?", (row["id"],))],
                                 "voice_profile": {"embedding": json.loads(profile["embedding"]), "reason": profile["reason"], "audio_base64": base64.b64encode(profile["audio"]).decode()} if profile else None,
                                 "voice": {"mime": sample["mime"], "reason": sample["reason"], "base64": base64.b64encode(sample["content"]).decode()} if sample else None},
                                headers={"Content-Disposition": 'attachment; filename="gritfit-export.json"'})

    @app.delete("/api/account")
    def delete_account(request: Request):
        with store.connect() as db:
            row = identity(db, request, True)
            forget_call_recordings(db, row["id"], utcnow())
            db.execute("DELETE FROM users WHERE id=?", (row["id"],))
        response = JSONResponse({"ok": True})
        response.delete_cookie("gritfit_session")
        return response

    public = ROOT / "web"
    if public.exists():
        app.mount("/assets", StaticFiles(directory=public), name="assets")

        @app.get("/")
        def index():
            return FileResponse(public / "index.html")

    return app


app = create_app()
