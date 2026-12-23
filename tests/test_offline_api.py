import base64
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import subprocess
import sys
import unittest

from backend.offline_api import handle


NOW = datetime(2027, 1, 4, 11, tzinfo=timezone.utc)


class OfflineEngine(unittest.TestCase):
    def setUp(self):
        self.workspace = {}

    def call(self, path, method="GET", body=None, *, now=NOW, native=False, binary=None, mime=None):
        request = {"path": path, "method": method, "body": body or {}, "native": native}
        if binary is not None:
            request.update(binary_base64=base64.b64encode(binary).decode("ascii"), mime=mime)
        response = json.loads(handle(json.dumps(self.workspace), json.dumps(request), now.isoformat()))
        if response.get("persist"):
            self.workspace = response["workspace"]
        return response

    def profile(self):
        response = self.call("/auth/local", "POST", {"name": "Akshit"})
        self.assertEqual(response["status"], 200, response)
        return response["body"]

    def commitment(self, **fields):
        self.profile()
        values = {"goal": "Move every day", "reason": "I want more energy to enjoy my life.",
                  "days": list(range(7)), "time": "12:00", "timezone": "UTC", "duration_minutes": 5,
                  "stake": 100, "voice_consent": True, "usage_consent": True}
        values.update(fields)
        response = self.call("/commitment", "POST", values)
        self.assertEqual(response["status"], 200, response)
        return response["body"]["state"]["windows"][0]

    def test_name_only_profile_runs_without_email_account_or_network(self):
        self.assertEqual(self.call("/state")["status"], 401)
        body = self.profile()
        self.assertTrue(body["on_device"])
        self.assertTrue(body["free_only"])
        self.assertIsNone(body["user"]["email"])
        self.assertFalse(body["user"]["admin"])
        self.assertFalse(body["state"]["recovery_coach_available"])
        self.assertEqual(self.call("/auth/local", "POST", {"name": "Someone else"})["status"], 409)
        self.assertEqual(self.call("/state")["body"]["state"]["name"], "Akshit")

    def test_timer_stakes_and_restart_complete_one_local_session(self):
        window = self.commitment()
        opened = NOW+timedelta(hours=1)
        result = self.call("/actions", "POST", {"action": "start", "window_id": window["id"]}, now=opened)
        self.assertEqual(result["status"], 200, result)
        # Passing the persisted JSON to a new invocation simulates process death.
        saved = json.dumps(self.workspace)
        response = json.loads(handle(saved, json.dumps({"path": "/state"}), (opened+timedelta(minutes=2)).isoformat()))
        self.workspace = response["workspace"]
        self.assertEqual(response["body"]["state"]["windows"][0]["started_at"], opened.isoformat())
        self.assertEqual(self.call("/actions", "POST", {"action": "finish", "window_id": window["id"]}, now=opened+timedelta(minutes=4))["status"], 400)
        result = self.call("/actions", "POST", {"action": "finish", "window_id": window["id"]}, now=opened+timedelta(minutes=5))
        settled = next(w for w in result["body"]["state"]["windows"] if w["id"] == window["id"])
        self.assertEqual(settled["state"], "completed")
        self.assertEqual(settled["stake_status"], "CANCELLED")
        self.assertIn("low-assurance", settled["verification"])
        self.assertEqual(self.call("/insights", now=opened+timedelta(minutes=5))["body"]["virtual_points_released"], 100)

    def test_manual_claim_and_direct_capture_cannot_settle_points(self):
        window = self.commitment()
        result = self.call("/actions", "POST", {"action": "checkin", "window_id": window["id"]}, now=NOW+timedelta(hours=1))
        self.assertEqual(result["status"], 200)
        self.assertEqual(result["body"]["state"]["windows"][0]["stake_status"], "AUTHORIZED")
        self.assertEqual(self.call("/actions", "POST", {"action": "capture", "window_id": window["id"]})["status"], 400)

    def test_native_only_evidence_rejects_manual_future_short_and_replayed_workouts(self):
        window = self.commitment()
        opened = NOW+timedelta(hours=1); now = opened+timedelta(minutes=6)
        payload = {"event_id": "workout-event", "window_id": window["id"], "type": "workout", "manual": False,
                   "record_id": "real-os-record", "starts_at": opened.isoformat(), "ends_at": (opened+timedelta(minutes=5)).isoformat()}
        self.assertEqual(self.call("/device/sync", "POST", payload, now=now)["status"], 403)
        for change in ({"manual": True}, {"ends_at": (now+timedelta(hours=1)).isoformat()},
                       {"ends_at": (opened+timedelta(minutes=4)).isoformat()}):
            result = self.call("/device/sync", "POST", {**payload, **change}, now=now, native=True)
            self.assertEqual(result["status"], 400, result)
        accepted = self.call("/device/sync", "POST", payload, now=now, native=True)
        self.assertEqual(accepted["status"], 200, accepted)
        self.assertEqual(accepted["body"]["window_state"], "completed")
        repeated = self.call("/device/sync", "POST", payload, now=now, native=True)
        self.assertTrue(repeated["body"]["duplicate"])
        self.assertEqual(self.call("/device/sync", "POST", {**payload, "event_id": "another-event"}, now=now, native=True)["status"], 409)

    def test_partial_usage_does_not_escalate_but_exact_observation_can(self):
        window = self.commitment()
        opened = NOW+timedelta(hours=1); now = opened+timedelta(minutes=6)
        payload = {"event_id": "usage-partial", "window_id": window["id"], "type": "usage", "minutes": 4,
                   "starts_at": opened.isoformat(), "ends_at": (opened+timedelta(minutes=5)).isoformat(),
                   "observed_since": (opened+timedelta(minutes=1)).isoformat(), "coverage_complete": True}
        partial = self.call("/device/sync", "POST", payload, now=now, native=True)
        self.assertEqual(partial["status"], 200, partial)
        self.assertEqual(self.workspace["state"]["interventions"], [])
        self.assertFalse(self.workspace["state"]["usage"][-1]["coverage_complete"])
        self.assertEqual(self.call("/device/sync", "POST", {**payload, "minutes": 3}, now=now, native=True)["status"], 409)
        full = self.call("/device/sync", "POST", {**payload, "event_id": "usage-full", "observed_since": opened.isoformat()}, now=now, native=True)
        self.assertEqual(full["status"], 200, full)
        self.assertEqual(len(self.workspace["state"]["interventions"]), 1)
        self.assertEqual(self.workspace["state"]["windows"][0]["stake_status"], "AUTHORIZED")
        self.assertTrue(self.call("/state", now=now)["body"]["state"]["recovery_coach_available"])

    def test_reminders_are_native_quiet_hour_bounded_and_deduplicated(self):
        self.commitment()
        now = NOW+timedelta(hours=1)
        self.assertEqual(self.call("/device/reminders", now=now)["status"], 403)
        reminders = self.call("/device/reminders", now=now, native=True)["body"]["reminders"]
        self.assertEqual(len(reminders), 1)
        identifier = reminders[0]["id"]
        for duplicate in (False, True):
            r = self.call("/device/reminders/ack", "POST", {"id": identifier}, now=now, native=True)
            self.assertEqual(r["body"]["duplicate"], duplicate)
        self.assertEqual(self.call("/device/reminders", now=now, native=True)["body"]["reminders"], [])
        self.assertEqual(self.call("/device/reminders/ack", "POST", {"id": "invented"}, now=now, native=True)["status"], 409)
        self.assertEqual(self.call("/device/reminders", now=NOW.replace(hour=22), native=True)["body"]["reminders"], [])

    def test_recording_replay_retention_and_consent_work_offline(self):
        self.commitment()
        challenge = self.call("/voice/challenge", "POST")["body"]["state"]["voice_challenge"]
        self.assertTrue(challenge["phrase"].startswith("my code is "))
        raw = b"locally recorded audio" * 20
        saved = self.call("/voice", "POST", binary=raw, mime="audio/amr")
        self.assertEqual(saved["status"], 200, saved)
        played = self.call("/voice")["body"]
        self.assertEqual(base64.b64decode(played["base64"]), raw)
        self.assertEqual(played["mime"], "audio/amr")
        self.assertEqual(self.call("/voice", now=NOW+timedelta(days=31))["status"], 404)
        self.assertIsNone(self.workspace["voice"])
        self.call("/voice", "POST", binary=raw, mime="audio/amr", now=NOW+timedelta(days=31))
        self.call("/settings", "POST", {"voice_consent": False}, now=NOW+timedelta(days=31))
        self.assertIsNone(self.workspace["voice"])
        self.assertFalse(self.workspace["state"]["voice_available"])

    def test_failed_preference_update_does_not_partially_rename_profile(self):
        self.commitment()
        r = self.call("/settings", "POST", {"name": "Changed", "usage_consent": "yes"})
        self.assertEqual(r["status"], 400)
        self.assertEqual(self.workspace["profile"]["name"], "Akshit")

    def test_backup_restore_validates_schema_and_never_imports_external_privileges(self):
        self.commitment()
        self.call("/voice", "POST", binary=b"recording" * 20, mime="audio/wav")
        backup = self.call("/export")["body"]
        self.assertEqual(backup["format"], "gritfit-local-v1")
        self.assertNotIn("password", json.dumps(backup))
        original = deepcopy(self.workspace)
        invalid = deepcopy(backup); invalid["state"]["windows"][0]["stake"] = 999999
        self.assertEqual(self.call("/import", "POST", {"backup": invalid})["status"], 400)
        self.assertEqual(self.workspace, original)
        invalid = deepcopy(backup); invalid["state"]["messages"][0]["body"] = {"invalid": "message"}
        self.assertEqual(self.call("/import", "POST", {"backup": invalid})["status"], 400)
        self.assertEqual(self.workspace, original)
        backup["profile"]["admin"] = True
        backup["state"].update(ai_consent=True, external_opt_in=True, admin=True)
        self.call("/account", "DELETE")
        restored = self.call("/import", "POST", {"backup": backup})
        self.assertEqual(restored["status"], 200, restored)
        self.assertFalse(restored["body"]["user"]["admin"])
        self.assertFalse(restored["body"]["state"]["ai_consent"])
        self.assertNotIn("external_opt_in", restored["body"]["state"])
        self.assertEqual(self.call("/voice")["body"]["mime"], "audio/wav")

    def test_corrupt_storage_is_not_overwritten_and_reset_removes_all_personal_data(self):
        response = json.loads(handle("not JSON", '{"path":"/state"}', NOW.isoformat()))
        self.assertEqual(response["status"], 409)
        self.assertFalse(response["persist"])
        self.assertIsNone(response["workspace"])
        self.commitment()
        self.call("/account", "DELETE")
        self.assertIsNone(self.workspace["profile"])
        self.assertIsNone(self.workspace["state"])
        self.assertEqual(self.call("/state")["status"], 401)

    def test_android_engine_imports_without_any_server_or_network_package(self):
        script = """import sys, importlib.abc
class Block(importlib.abc.MetaPathFinder):
 def find_spec(self, fullname, path=None, target=None):
  if fullname.split('.')[0] in {'fastapi','httpx','cryptography','pydantic','uvicorn'}:
   raise AssertionError('Server dependency attempted: '+fullname)
sys.meta_path.insert(0,Block())
from backend.offline_api import handle
import json
assert json.loads(handle('{}','{\"path\":\"/state\"}','2027-01-04T11:00:00+00:00'))['status']==401
print('pure on-device imports passed')
"""
        result = subprocess.run([sys.executable, "-c", script], capture_output=True, timeout=20, check=True)
        self.assertIn(b"pure on-device imports passed", result.stdout)

