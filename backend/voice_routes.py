"""Authenticated local voice generation. Audio never goes to an inference API."""
import hashlib
import json
import secrets

from fastapi import HTTPException, Request
from fastapi.responses import Response

from .domain import DomainError, event
from .local_voice import LocalVoiceError, clone_reason, local_voice_status


def register_local_voice(app, store, identity, load, body, limit):
    @app.get("/api/voice/local")
    def status(request: Request):
        with store.connect() as db:
            row = identity(db, request)
            profile = db.execute("SELECT embedding FROM voice_profiles WHERE user_id=?", (row["id"],)).fetchone()
            state, _ = load(row)
            metadata = json.loads(profile["embedding"]) if profile else {}
            ready = bool(metadata.get("engine") == "chatterbox-local" and metadata.get("revision") == state.get("voice_revision") and (state.get("commitment") or {}).get("voice_consent"))
            return {"runtime": local_voice_status(), "voice_ready": ready}

    @app.post("/api/voice/local")
    def prepare(payload: dict, request: Request):
        limit(request, "local_voice", 3)
        with store.connect() as db:
            row = identity(db, request, True)
            state, now = load(row)
            commitment = state.get("commitment") or {}
            if state["demo"] or not commitment.get("voice_consent") or payload.get("own_voice_confirmed") is not True:
                raise DomainError("Use a personal account, enable voice consent and confirm this is your own recording.")
            sample = db.execute("SELECT * FROM voice_samples WHERE user_id=?", (row["id"],)).fetchone()
            proof = state.get("voice_proof")
            if not sample or not proof:
                raise DomainError("Record your own reason and the current ownership phrase before generating a voice.")
            user_id, revision = row["id"], state.get("voice_revision")
            reason, language = commitment["reason"], state.get("voice_language", "en-IN")
            sample_hash = hashlib.sha256(sample["content"]).digest()
        try:
            audio = clone_reason(sample["content"], sample["mime"], reason, reason, language=language,
                                 ownership_phrase=proof["phrase"], owner_attested=True)
        except LocalVoiceError as exc:
            raise HTTPException(503, str(exc)) from None
        with store.connect() as db:
            row = identity(db, request, True)
            state, now = load(row)
            current = db.execute("SELECT content FROM voice_samples WHERE user_id=?", (user_id,)).fetchone()
            commitment = state.get("commitment") or {}
            if row["id"] != user_id or not commitment.get("voice_consent") or commitment.get("reason") != reason or state.get("voice_language", "en-IN") != language or state.get("voice_revision") != revision or not current or not secrets.compare_digest(sample_hash, hashlib.sha256(current["content"]).digest()):
                raise DomainError("Your recording or consent changed during generation. The generated audio was discarded.")
            metadata = {"engine": "chatterbox-local", "revision": revision, "language": language, "ownership_check": "spoken-challenge"}
            db.execute("INSERT OR REPLACE INTO voice_profiles VALUES(?,?,?,?)", (user_id, json.dumps(metadata), audio, reason))
            event(state, "voice.local_generated", "A local model checked the spoken ownership phrase and generated the exact saved reason. No paid inference API was used.", now)
            store.save(db, user_id, state)
            return body(row, state, now)

    @app.get("/api/voice/generated")
    def generated(request: Request):
        with store.connect() as db:
            row = identity(db, request)
            state, _ = load(row)
            profile = db.execute("SELECT * FROM voice_profiles WHERE user_id=?", (row["id"],)).fetchone()
            metadata = json.loads(profile["embedding"]) if profile else {}
            if not profile or metadata.get("engine") != "chatterbox-local" or metadata.get("revision") != state.get("voice_revision") or not (state.get("commitment") or {}).get("voice_consent"):
                raise HTTPException(404, "No current local voice is available. You can replay your original recording.")
            return Response(profile["audio"], media_type="audio/wav", headers={"Cache-Control": "no-store"})
