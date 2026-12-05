"""Small durable SQLite worker queue for local scheduling and agent events."""
import json
import time
from datetime import date, datetime, time as clock_time, timedelta, timezone
from uuid import uuid4

from .domain import dt, tick

MAX_ATTEMPTS = 8
MAX_ERROR_LENGTH = 500


def _epoch(value):
    if isinstance(value, datetime):
        value = value.timestamp()
    elif isinstance(value, str):
        value = dt(value).timestamp()
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError("Job time must be a timestamp, datetime, or ISO datetime.") from None
    if result != result or result in (float("inf"), float("-inf")):
        raise ValueError("Job time must be finite.")
    return result


def enqueue_job(db, key, user_id, kind, payload, run_at):
    """Insert once by stable key and return the existing or new job ID."""
    if not isinstance(key, str) or not key or len(key) > 240:
        raise ValueError("Job key must contain 1 to 240 characters.")
    if not isinstance(kind, str) or not kind or len(kind) > 80:
        raise ValueError("Job kind must contain 1 to 80 characters.")
    if not isinstance(payload, dict):
        raise ValueError("Job payload must be an object.")
    created = time.time()
    job_id = uuid4().hex
    db.execute(
        "INSERT OR IGNORE INTO jobs(id,job_key,user_id,kind,payload,run_at,status,attempts,created_at,updated_at) "
        "VALUES(?,?,?,?,?,?,'pending',0,?,?)",
        (job_id, key, user_id, kind, json.dumps(payload, separators=(",", ":")), _epoch(run_at), created, created),
    )
    row = db.execute("SELECT id FROM jobs WHERE job_key=?", (key,)).fetchone()
    return row["id"]


def claim_due(db, now, lease_seconds=60):
    """Atomically lease one due job. Expired leases become claimable again."""
    now = _epoch(now)
    lease_seconds = max(1, min(int(lease_seconds), 3600))
    while True:
        row = db.execute(
            "SELECT * FROM jobs WHERE (status='pending' AND run_at<=?) "
            "OR (status='leased' AND lease_until<=?) ORDER BY run_at,created_at LIMIT 1",
            (now, now),
        ).fetchone()
        if row is None:
            return None
        if row["attempts"] >= MAX_ATTEMPTS:
            db.execute("UPDATE jobs SET status='dead',lease_until=NULL,updated_at=? WHERE id=?", (now, row["id"]))
            continue
        changed = db.execute(
            "UPDATE jobs SET status='leased',attempts=attempts+1,lease_until=?,updated_at=? "
            "WHERE id=? AND ((status='pending' AND run_at<=?) OR (status='leased' AND lease_until<=?))",
            (now + lease_seconds, now, row["id"], now, now),
        ).rowcount
        if changed:
            claimed = dict(db.execute("SELECT * FROM jobs WHERE id=?", (row["id"],)).fetchone())
            claimed["payload"] = json.loads(claimed["payload"])
            return claimed


def complete_job(db, job_id):
    now = time.time()
    changed = db.execute(
        "UPDATE jobs SET status='done',lease_until=NULL,last_error=NULL,updated_at=? WHERE id=? AND status='leased'",
        (now, job_id),
    ).rowcount
    return changed == 1


def retry_job(db, job_id, error, run_at):
    """Release a failed lease for retry, or mark it dead after the bounded attempts."""
    now = time.time()
    row = db.execute("SELECT attempts,status FROM jobs WHERE id=?", (job_id,)).fetchone()
    if row is None or row["status"] != "leased":
        return False
    status = "dead" if row["attempts"] >= MAX_ATTEMPTS else "pending"
    db.execute(
        "UPDATE jobs SET status=?,run_at=?,lease_until=NULL,last_error=?,updated_at=? WHERE id=? AND status='leased'",
        (status, _epoch(run_at), str(error)[:MAX_ERROR_LENGTH], now, job_id),
    )
    return True


def schedule_weekly_summary(db, user_id, state, now=None):
    commitment = state.get("commitment") or {}
    if state.get("demo") or commitment.get("status") != "active" or not commitment.get("id"):
        return
    now = now or datetime.now(timezone.utc)
    monday = now.date() - timedelta(days=now.weekday())
    summary_at = datetime.combine(monday, clock_time(hour=9), tzinfo=timezone.utc)
    if summary_at <= now:
        summary_at += timedelta(days=7)
    week = summary_at.strftime("%G-W%V")
    enqueue_job(db, f"weekly-summary:{user_id}:{commitment['id']}:{week}", user_id,
                "weekly_summary", {"commitment_id": commitment["id"], "week": week}, summary_at)


def schedule_state_jobs(db, user_id, state):
    """Persist window transitions and newly written domain events by stable IDs."""
    if state.get("demo"):
        return
    schedule_weekly_summary(db, user_id, state)
    for item in state.get("events", [])[-100:]:
        event_id = item.get("id")
        if not event_id:
            continue
        run_at = item.get("created_at") or time.time()
        enqueue_job(db, f"agent-event:{event_id}", user_id, "agent_event", {"event_id": event_id}, run_at)
    for window in state.get("windows", []):
        window_id = window.get("id")
        if not window_id:
            continue
        prefix = f"window:{window_id}:"
        if window.get("state") in {"completed", "cancelled"}:
            db.execute(
                "UPDATE jobs SET status='cancelled',lease_until=NULL,updated_at=? "
                "WHERE job_key LIKE ? AND status='pending'",
                (time.time(), prefix + "%"),
            )
            continue
        if window.get("state") == "scheduled":
            enqueue_job(db, prefix + "open", user_id, "window_open", {"window_id": window_id}, window["opens_at"])
        if window.get("state") in {"scheduled", "open"}:
            enqueue_job(db, prefix + "close", user_id, "window_close", {"window_id": window_id},
                        dt(window["closes_at"]) + timedelta(seconds=1))
        if window.get("state") in {"scheduled", "open", "missed"}:
            enqueue_job(db, prefix + "grace", user_id, "grace_deadline", {"window_id": window_id},
                        dt(window["grace_deadline"]) + timedelta(seconds=1))


def schedule_cleanup_job(db, now=None):
    now = datetime.fromtimestamp(_epoch(now if now is not None else time.time()), timezone.utc)
    next_day = now.date() + timedelta(days=1)
    run_at = datetime.combine(next_day, clock_time.min, tzinfo=timezone.utc)
    key = f"cleanup:{next_day.isoformat()}"
    return enqueue_job(db, key, None, "cleanup", {}, run_at)


def _run_window_job(store, job, now):
    user_id = job.get("user_id")
    if not user_id:
        return
    with store.connect() as db:
        row = db.execute("SELECT id,state FROM users WHERE id=? AND demo=0", (user_id,)).fetchone()
        if not row:
            return
        state = json.loads(row["state"])
        before = json.dumps(state, sort_keys=True)
        tick(state, now)
        if before != json.dumps(state, sort_keys=True):
            store.save(db, user_id, state)


def _run_cleanup(store, now):
    with store.connect() as db:
        db.execute("DELETE FROM sessions WHERE expires < ?", (now.timestamp(),))
        db.execute("DELETE FROM users WHERE demo=1 AND created_at < ?", (now.timestamp() - 86400,))
        schedule_cleanup_job(db, now)
    from .integrations import cleanup_call_recordings
    cleanup_call_recordings(store, now)
    from .privacy import cleanup_voice_data
    cleanup_voice_data(store, now)
    from .integrations import queue_nightly_reconciliation
    queue_nightly_reconciliation(store, now)


def _run_weekly_summary(store, job, now):
    from .domain import event, message
    from .integrations import queue_lifecycle_template
    import os
    with store.connect() as db:
        row = db.execute("SELECT state FROM users WHERE id=? AND demo=0", (job["user_id"],)).fetchone()
        if not row:
            return
        state = json.loads(row["state"])
        commitment = state.get("commitment") or {}
        if commitment.get("status") != "active" or commitment.get("id") != job["payload"].get("commitment_id"):
            return
        summary_key = commitment["id"] + ":" + str(job["payload"].get("week") or now.strftime("%G-W%V"))
        if any(item.get("summary_key") == summary_key for item in state.get("events", [])):
            schedule_weekly_summary(db, job["user_id"], state, now)
            return
        completed = sum(bool(w.get("state") == "completed" and w.get("verified_at")
                            and now - timedelta(days=7) <= dt(w["verified_at"]) <= now) for w in state.get("windows", []))
        message(state, f"Your weekly reflection: {completed} session(s) completed. Each return is progress. Choose the next step that fits your week.", now)
        event(state, "summary.weekly", "The weekly recovery summary is ready.", now)["summary_key"] = summary_key
        if state.get("external_opt_in") and os.environ.get("GRITFIT_ENABLE_EXTERNAL", "").lower() == "true":
            queue_lifecycle_template(db, job["user_id"], state, "weekly_summary", "wa-summary:" + job["id"])
        store.save(db, job["user_id"], state)
        schedule_weekly_summary(db, job["user_id"], state, now)


def process_due_jobs(store, now=None, limit=50):
    """Run due local jobs serially; failed work is leased again with bounded backoff."""
    now = now or datetime.now(timezone.utc)
    now_ts = now.timestamp()
    processed = 0
    while processed < max(1, min(int(limit), 500)):
        with store.connect() as db:
            schedule_cleanup_job(db, now)
            job = claim_due(db, now_ts)
        if job is None:
            break
        try:
            if job["kind"] == "agent_event":
                from .agent import process_agent_event
                process_agent_event(store, job["user_id"], job["payload"].get("event_id"), now=now)
            elif job["kind"] in {"window_open", "window_close", "grace_deadline"}:
                _run_window_job(store, job, now)
            elif job["kind"] == "cleanup":
                _run_cleanup(store, now)
            elif job["kind"] == "call_retry":
                from .integrations import run_call_retry
                run_call_retry(store, job, now=now)
            elif job["kind"] == "weekly_summary":
                _run_weekly_summary(store, job, now)
            else:
                raise ValueError("Unknown local job kind.")
            with store.connect() as db:
                complete_job(db, job["id"])
        except Exception as exc:
            delay = min(3600, 15 * (2 ** min(job["attempts"], 8)))
            with store.connect() as db:
                retry_job(db, job["id"], type(exc).__name__ + ": " + str(exc), now_ts + delay)
        processed += 1
    return processed
