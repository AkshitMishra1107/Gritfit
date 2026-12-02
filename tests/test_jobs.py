import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.domain import empty_state, event
from backend.jobs import claim_due, complete_job, enqueue_job, process_due_jobs, retry_job
from backend.store import Store


class DurableJobs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "jobs.sqlite")
        with self.store.connect() as db:
            db.execute("INSERT INTO users(id,email,password_hash,state,created_at,demo) VALUES(?,?,?,?,?,0)",
                       ("user-1", "jobs@example.test", "hash", json.dumps(empty_state("Test")), 1.0))

    def tearDown(self):
        self.tmp.cleanup()

    def test_job_key_is_idempotent_and_due_claim_is_exclusive(self):
        with self.store.connect() as db:
            first = enqueue_job(db, "once", "user-1", "test", {"value": 1}, 100)
            second = enqueue_job(db, "once", "user-1", "test", {"value": 2}, 100)
            self.assertEqual(first, second)
        with self.store.connect() as db:
            self.assertIsNone(claim_due(db, 99))
            claimed = claim_due(db, 100)
            self.assertEqual(claimed["payload"], {"value": 1})
            self.assertEqual(claimed["attempts"], 1)
            self.assertIsNone(claim_due(db, 100))
            complete_job(db, claimed["id"])
            self.assertIsNone(claim_due(db, 1000))

    def test_expired_lease_is_recovered_after_reopening_store(self):
        with self.store.connect() as db:
            job_id = enqueue_job(db, "restart", "user-1", "test", {}, 100)
        with self.store.connect() as db:
            first = claim_due(db, 100, lease_seconds=60)
            self.assertEqual(first["id"], job_id)
        reopened = Store(Path(self.tmp.name) / "jobs.sqlite")
        with reopened.connect() as db:
            self.assertIsNone(claim_due(db, 159, lease_seconds=60))
            recovered = claim_due(db, 160, lease_seconds=60)
            self.assertEqual(recovered["id"], job_id)
            self.assertEqual(recovered["attempts"], 2)
            retry_job(db, job_id, "temporary failure", 200)
        with reopened.connect() as db:
            self.assertIsNone(claim_due(db, 199))
            retried = claim_due(db, 200)
            self.assertEqual(retried["id"], job_id)
            self.assertEqual(retried["attempts"], 3)

    def test_saving_new_domain_events_enqueues_one_agent_event_job(self):
        state = empty_state("Test")
        now = datetime(2026, 12, 3, tzinfo=timezone.utc)
        created = event(state, "window.opened", "Your session window is open.", now)
        with self.store.connect() as db:
            self.store.save(db, "user-1", state)
            self.store.save(db, "user-1", state)
            rows = db.execute("SELECT job_key, kind, payload FROM jobs").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["job_key"], "agent-event:" + created["id"])
        self.assertEqual(rows[0]["kind"], "agent_event")
        self.assertEqual(json.loads(rows[0]["payload"])["event_id"], created["id"])

    def test_due_window_open_job_triggers_an_agent_run(self):
        now = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)
        state = empty_state("Test")
        state["commitment"] = {"status": "active", "days": [], "time": "12:00", "timezone": "UTC",
                                "duration_minutes": 20, "goal": "Move more", "reason": "I want to feel strong.",
                                "voice_consent": False, "stake": 0}
        state["windows"] = [{"id": "window-1", "opens_at": (now - timedelta(minutes=1)).isoformat(),
                             "closes_at": (now + timedelta(minutes=19)).isoformat(),
                             "grace_deadline": (now + timedelta(hours=24)).isoformat(),
                             "state": "scheduled", "recovery_state": "Scheduled", "stake": 0,
                             "stake_status": "AUTHORIZED", "attempts": []}]
        with self.store.connect() as db:
            self.store.save(db, "user-1", state)
            kinds = {row["kind"] for row in db.execute("SELECT kind FROM jobs")}
        self.assertTrue({"window_open", "window_close", "grace_deadline"}.issubset(kinds))
        self.assertGreaterEqual(process_due_jobs(self.store, now=now), 2)
        with self.store.connect() as db:
            saved = json.loads(db.execute("SELECT state FROM users WHERE id='user-1'").fetchone()["state"])
        self.assertEqual(saved["windows"][0]["state"], "open")
        self.assertTrue(any(run.get("event") == "window.opened" for run in saved["agent_runs"]))


if __name__ == "__main__":
    unittest.main()
