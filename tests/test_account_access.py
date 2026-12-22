import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app, token_hash


class AccountRecovery(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app(Path(self.tmp.name) / "account.sqlite")
        self.client = TestClient(self.app)
        self.email = "owner@example.test"
        self.password = "my-original-password"
        response = self.client.post("/api/auth/register", json={
            "email": self.email, "name": "Owner", "password": self.password,
        })
        self.assertEqual(response.status_code, 200)
        self.user_id = response.json()["user"]["id"]
        self.csrf = response.json()["csrf"]

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def post(self, path, payload=None):
        return self.client.post(path, json=payload or {}, headers={"X-CSRF-Token": self.csrf})

    def code(self):
        response = self.post("/api/account/recovery-code", {"current_password": self.password})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["one_time"])
        return response.json()["recovery_code"]

    def reset(self, code, email=None, password="my-new-password"):
        return self.client.post("/api/auth/recover", json={
            "email": email or self.email, "recovery_code": code, "password": password,
        })

    def login(self, password):
        response = self.client.post("/api/auth/login", json={"email": self.email, "password": password})
        if response.status_code == 200:
            self.csrf = response.json()["csrf"]
        return response

    def test_recovery_code_requires_current_password_and_csrf(self):
        self.assertEqual(self.client.post("/api/account/recovery-code", json={"current_password": self.password}).status_code, 403)
        self.assertEqual(self.post("/api/account/recovery-code", {"current_password": "not-the-password"}).status_code, 401)
        self.assertFalse(self.client.get("/api/account/security").json()["has_recovery_code"])

    def test_only_hash_is_stored_code_never_appears_in_export_or_events(self):
        code = self.code()
        with self.app.state.store.connect() as db:
            recovery = db.execute("SELECT * FROM account_recovery WHERE user_id=?", (self.user_id,)).fetchone()
            state = db.execute("SELECT state FROM users WHERE id=?", (self.user_id,)).fetchone()["state"]
        self.assertEqual(recovery["code_hash"], token_hash(code))
        self.assertNotIn(code, state)
        self.assertNotIn(code, self.client.get("/api/export").text)
        self.assertTrue(self.client.get("/api/account/security").json()["has_recovery_code"])

    def test_rotating_code_invalidates_previous_code(self):
        first = self.code()
        second = self.code()
        self.assertNotEqual(first, second)
        self.assertEqual(self.reset(first).status_code, 401)
        self.assertEqual(self.reset(second).status_code, 200)

    def test_reset_is_one_use_and_requires_new_login(self):
        code = self.code()
        result = self.reset(code)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"ok": True, "sign_in_required": True})
        self.assertEqual(self.client.get("/api/state").status_code, 401)
        self.assertEqual(self.reset(code).status_code, 401)
        self.assertEqual(self.login(self.password).status_code, 401)
        login = self.login("my-new-password")
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.json()["user"]["id"], self.user_id)
        self.assertFalse(self.client.get("/api/account/security").json()["has_recovery_code"])

    def test_recovery_revokes_other_sessions_and_paired_devices(self):
        other = TestClient(self.app)
        try:
            self.assertEqual(other.post("/api/auth/login", json={"email": self.email, "password": self.password}).status_code, 200)
            device = self.post("/api/devices/pair", {"name": "My phone"}).json()
            code = self.code()
            self.assertEqual(self.reset(code).status_code, 200)
            self.assertEqual(other.get("/api/state").status_code, 401)
            self.assertEqual(other.get("/api/device/windows", headers={"Authorization": "Bearer " + device["token"]}).status_code, 401)
            with self.app.state.store.connect() as db:
                self.assertEqual(db.execute("SELECT count(*) FROM sessions WHERE user_id=?", (self.user_id,)).fetchone()[0], 0)
                self.assertEqual(db.execute("SELECT revoked FROM devices WHERE id=?", (device["id"],)).fetchone()[0], 1)
        finally:
            other.close()

    def test_invalid_account_and_invalid_code_return_same_error(self):
        self.code()
        first = self.reset("invalid-recovery-code")
        other = self.reset("invalid-recovery-code", email="unknown@example.test")
        self.assertEqual(first.status_code, 401)
        self.assertEqual(first.json(), other.json())

    def test_code_cannot_be_used_for_a_different_account(self):
        code = self.code()
        other = TestClient(self.app)
        try:
            other.post("/api/auth/register", json={"email": "other@example.test", "name": "Other", "password": "other-password"})
            self.assertEqual(self.reset(code, email="other@example.test").status_code, 401)
            self.assertEqual(self.reset(code).status_code, 200)
        finally:
            other.close()

    def test_recovery_rate_limit_is_enforced(self):
        for _ in range(6):
            self.assertEqual(self.reset("invalid").status_code, 401)
        self.assertEqual(self.reset("invalid").status_code, 429)

    def test_password_change_revokes_current_session_and_recovery_code(self):
        code = self.code()
        result = self.post("/api/account/password", {"current_password": self.password, "password": "changed-password"})
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json()["sign_in_required"])
        self.assertEqual(self.client.get("/api/state").status_code, 401)
        self.assertEqual(self.reset(code).status_code, 401)
        self.assertEqual(self.login(self.password).status_code, 401)
        self.assertEqual(self.login("changed-password").status_code, 200)

    def test_incorrect_current_password_does_not_change_or_revoke_access(self):
        result = self.post("/api/account/password", {"current_password": "incorrect-password", "password": "changed-password"})
        self.assertEqual(result.status_code, 401)
        self.assertEqual(self.client.get("/api/state").status_code, 200)
        self.assertEqual(self.login(self.password).status_code, 200)

    def test_password_validation_applies_to_recovery_and_change(self):
        code = self.code()
        self.assertEqual(self.reset(code, password="short").status_code, 422)
        self.assertEqual(self.post("/api/account/password", {"current_password": self.password, "password": "short"}).status_code, 422)
        self.assertEqual(self.reset(code).status_code, 200)

    def test_recovery_code_is_removed_with_account(self):
        self.code()
        self.assertEqual(self.client.delete("/api/account", headers={"X-CSRF-Token": self.csrf}).status_code, 200)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM account_recovery").fetchone()[0], 0)

    def test_demo_cannot_create_recovery_code_or_change_password(self):
        response = self.client.post("/api/auth/demo")
        self.csrf = response.json()["csrf"]
        self.assertEqual(self.client.get("/api/account/security").status_code, 403)
        self.assertEqual(self.post("/api/account/recovery-code", {"current_password": self.password}).status_code, 403)
        self.assertEqual(self.post("/api/account/password", {"current_password": self.password, "password": "changed-password"}).status_code, 403)


if __name__ == "__main__":
    unittest.main()
