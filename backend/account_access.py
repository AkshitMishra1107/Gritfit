"""Private password management and one-use recovery codes, without an email API."""
import hmac
import secrets
import time

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .domain import event


class CurrentPassword(BaseModel):
    current_password: str = Field(min_length=8, max_length=128)


class PasswordChange(CurrentPassword):
    password: str = Field(min_length=8, max_length=128)


class RecoverAccount(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    recovery_code: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=8, max_length=128)


def register_account_access(app, store, identity, load, body, password_hash, token_hash, limit, login_response=None):
    """Register local account routes after the normal login helpers are created."""
    with store.connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS account_recovery (
            user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            code_hash TEXT NOT NULL UNIQUE, created_at REAL NOT NULL
        )""")

    def personal(row):
        if row["demo"] or not row["password_hash"]:
            raise HTTPException(403, "Password and recovery settings require a personal account.")

    def current_password_is_valid(row, password):
        stored = row["password_hash"]
        # Existing accounts use the application's established salted scrypt format.
        actual = password_hash(password, stored.split(":", 1)[0])
        return hmac.compare_digest(stored, actual)

    def invalidate_access(db, user_id):
        db.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        db.execute("UPDATE devices SET revoked=1 WHERE user_id=?", (user_id,))

    def logged_out():
        response = JSONResponse({"ok": True, "sign_in_required": True})
        response.delete_cookie("gritfit_session")
        return response

    @app.get("/api/account/security")
    def security_settings(request: Request):
        with store.connect() as db:
            row = identity(db, request)
            personal(row)
            code = db.execute("SELECT 1 FROM account_recovery WHERE user_id=?", (row["id"],)).fetchone()
            return {"has_recovery_code": bool(code)}

    @app.post("/api/account/recovery-code")
    def create_recovery_code(p: CurrentPassword, request: Request):
        limit(request, "create_recovery_code", 8)
        with store.connect() as db:
            row = identity(db, request, True)
            personal(row)
            if not current_password_is_valid(row, p.current_password):
                raise HTTPException(401, "Current password is incorrect.")
            code = "gritfit-" + secrets.token_urlsafe(32)
            db.execute("INSERT INTO account_recovery(user_id,code_hash,created_at) VALUES(?,?,?) "
                       "ON CONFLICT(user_id) DO UPDATE SET code_hash=excluded.code_hash,created_at=excluded.created_at",
                       (row["id"], token_hash(code), time.time()))
            state, now = load(row)
            event(state, "account.recovery_code_created", "A one-use account recovery code was created; previous recovery code replaced.", now)
            store.save(db, row["id"], state)
            return {"recovery_code": code, "one_time": True}

    @app.post("/api/auth/recover")
    def recover(p: RecoverAccount, request: Request):
        limit(request, "recover_account", 6)
        supplied = token_hash(p.recovery_code.strip())
        with store.connect() as db:
            row = db.execute("SELECT u.*,r.code_hash FROM users u LEFT JOIN account_recovery r ON r.user_id=u.id "
                             "WHERE u.email=? AND u.demo=0", (p.email.strip().lower(),)).fetchone()
            expected = row["code_hash"] if row and row["code_hash"] else "0" * 64
            matched = hmac.compare_digest(expected, supplied)
            if not row or not row["code_hash"] or not matched:
                raise HTTPException(401, "Email or recovery code is incorrect.")
            # Consuming and resetting happen in one transaction: concurrent attempts
            # cannot reuse a code after the first successful password reset.
            db.execute("DELETE FROM account_recovery WHERE user_id=?", (row["id"],))
            db.execute("UPDATE users SET password_hash=? WHERE id=?", (password_hash(p.password), row["id"]))
            invalidate_access(db, row["id"])
            state, now = load(row)
            state.pop("coach_context", None)
            event(state, "account.recovered", "Password reset with a one-use recovery code; all sessions and paired devices revoked.", now)
            store.save(db, row["id"], state)
        return logged_out()

    @app.post("/api/account/password")
    def change_password(p: PasswordChange, request: Request):
        limit(request, "change_password", 8)
        with store.connect() as db:
            row = identity(db, request, True)
            personal(row)
            if not current_password_is_valid(row, p.current_password):
                raise HTTPException(401, "Current password is incorrect.")
            db.execute("UPDATE users SET password_hash=? WHERE id=?", (password_hash(p.password), row["id"]))
            # Also revoke any previously issued recovery code after a password
            # change, so an old printed code cannot override the new credential.
            db.execute("DELETE FROM account_recovery WHERE user_id=?", (row["id"],))
            invalidate_access(db, row["id"])
            state, now = load(row)
            state.pop("coach_context", None)
            event(state, "account.password_changed", "Password changed; previous recovery code, sessions and paired devices revoked.", now)
            store.save(db, row["id"], state)
        return logged_out()
