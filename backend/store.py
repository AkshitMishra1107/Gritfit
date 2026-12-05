"""SQLite transactions keep decisions, account state and the ledger together."""
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from .integrations import SCHEMA, enqueue
from .jobs import schedule_state_jobs


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY, email TEXT UNIQUE, password_hash TEXT,
                    state TEXT NOT NULL, created_at REAL NOT NULL, demo INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    csrf TEXT NOT NULL, expires REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    type TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS events_user ON events(user_id, created_at);
                CREATE TABLE IF NOT EXISTS agent_runs (
                    id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY, job_key TEXT NOT NULL UNIQUE,
                    user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
                    kind TEXT NOT NULL, payload TEXT NOT NULL,
                    run_at REAL NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
                    attempts INTEGER NOT NULL DEFAULT 0, lease_until REAL,
                    last_error TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS jobs_due ON jobs(status, run_at, lease_until);
                CREATE TABLE IF NOT EXISTS voice_samples (
                    user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                    content BLOB NOT NULL, mime TEXT NOT NULL, reason TEXT NOT NULL,
                    created_at REAL NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS disputes (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    window_id TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'open',
                    created_at TEXT NOT NULL,
                    resolved_at TEXT,
                    resolution TEXT,
                    resolved_by TEXT REFERENCES users(id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS disputes_user ON disputes(user_id, created_at);
                CREATE UNIQUE INDEX IF NOT EXISTS disputes_one_open_per_window ON disputes(user_id,window_id) WHERE status='open';
            """)
            columns = {row["name"] for row in db.execute("PRAGMA table_info(voice_samples)")}
            if "created_at" not in columns:
                db.execute("ALTER TABLE voice_samples ADD COLUMN created_at REAL NOT NULL DEFAULT 0")
            db.execute("UPDATE voice_samples SET created_at=? WHERE created_at<=0", (time.time(),))
            dispute_columns = {row["name"] for row in db.execute("PRAGMA table_info(disputes)")}
            if "resolved_by" not in dispute_columns:
                db.execute("ALTER TABLE disputes ADD COLUMN resolved_by TEXT REFERENCES users(id) ON DELETE SET NULL")
            db.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def save(self, db, user_id, state):
        db.execute("UPDATE users SET state=? WHERE id=?", (json.dumps(state), user_id))
        for e in state["events"]:
            db.execute("INSERT OR IGNORE INTO events VALUES (?, ?, ?, ?, ?)",
                       (e["id"], user_id, e["type"], e["detail"], e["created_at"]))
        db.executemany("INSERT OR IGNORE INTO agent_runs VALUES (?, ?, ?)",
                       [(r["id"], user_id, json.dumps(r)) for r in state["agent_runs"]])
        enqueue(db, user_id, state)
        schedule_state_jobs(db, user_id, state)
