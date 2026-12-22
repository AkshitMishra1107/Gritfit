"""Verify encrypted persistence, legacy migration, failures and serialization."""
from concurrent.futures import ThreadPoolExecutor
import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from cryptography.fernet import Fernet

from backend.storage_security import EncryptedDatabase, MAGIC, StorageSecurityError
from backend.store import Store


def _increment_process(path, count):
    database = EncryptedDatabase(path)
    for _ in range(count):
        with database.connect() as db:
            current = db.execute("SELECT value FROM counter").fetchone()[0]
            db.execute("UPDATE counter SET value=?", (current + 1,))


def _write_legacy_wal(path):
    old = sqlite3.connect(path)
    old.execute("PRAGMA journal_mode=WAL")
    old.execute("CREATE TABLE counter(value INTEGER)")
    old.execute("INSERT INTO counter VALUES(42)")
    old.commit()
    # Simulate an interrupted old process: SQLite's normal close would already
    # checkpoint its WAL, hiding the migration case this test must exercise.
    os._exit(0)


class EncryptedStorage(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary.name) / "personal.sqlite"
        self.environment = patch.dict(os.environ)
        self.environment.start()
        os.environ.pop("GRITFIT_STORAGE_KEY", None)

    def tearDown(self):
        self.environment.stop()
        self.temporary.cleanup()

    def create_secret(self):
        storage = EncryptedDatabase(self.path)
        with storage.connect() as db:
            db.execute("CREATE TABLE secrets (reason TEXT, audio BLOB)")
            db.execute("INSERT INTO secrets VALUES (?,?)", ("personal reason not for disk", b"private voice bytes"))
        return storage

    def test_restart_roundtrip_encrypts_text_blobs_and_sqlite_metadata(self):
        storage = self.create_secret()
        persisted = self.path.read_bytes()
        self.assertTrue(persisted.startswith(MAGIC))
        self.assertNotIn(b"personal reason", persisted)
        self.assertNotIn(b"private voice", persisted)
        self.assertNotIn(b"CREATE TABLE", persisted)
        with self.assertRaises(sqlite3.DatabaseError):
            raw = sqlite3.connect(self.path)
            try:
                raw.execute("SELECT * FROM secrets").fetchall()
            finally:
                raw.close()
        with EncryptedDatabase(self.path).connect() as db:
            row = db.execute("SELECT * FROM secrets").fetchone()
            self.assertEqual(dict(row), {"reason": "personal reason not for disk", "audio": b"private voice bytes"})
        self.assertTrue(storage.key_path.exists())
        self.assertFalse(Path(str(self.path) + "-wal").exists())
        self.assertFalse(Path(str(self.path) + "-journal").exists())

    def test_readonly_transaction_does_not_rewrite_encrypted_image(self):
        storage = self.create_secret()
        before = self.path.read_bytes()
        with storage.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM secrets").fetchone()[0], 1)
        self.assertEqual(self.path.read_bytes(), before)
        with storage.connect(readonly=True) as db:
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("DELETE FROM secrets")
        self.assertEqual(self.path.read_bytes(), before)

    def test_rollback_keeps_committed_image_and_data(self):
        storage = self.create_secret()
        before = self.path.read_bytes()
        with self.assertRaisesRegex(RuntimeError, "cancelled"):
            with storage.connect() as db:
                db.execute("DELETE FROM secrets")
                raise RuntimeError("cancelled")
        self.assertEqual(self.path.read_bytes(), before)
        with storage.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM secrets").fetchone()[0], 1)

    def test_missing_or_wrong_key_never_replaces_database(self):
        storage = self.create_secret()
        before = self.path.read_bytes()
        key = storage.key_path.read_bytes()
        storage.key_path.unlink()
        with self.assertRaisesRegex(StorageSecurityError, "original storage key"):
            with storage.connect():
                pass
        self.assertFalse(storage.key_path.exists())
        os.environ["GRITFIT_STORAGE_KEY"] = Fernet.generate_key().decode()
        with self.assertRaisesRegex(StorageSecurityError, "authenticate"):
            with storage.connect():
                pass
        self.assertEqual(self.path.read_bytes(), before)
        os.environ["GRITFIT_STORAGE_KEY"] = key.decode().strip()
        with storage.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM secrets").fetchone()[0], 1)

    def test_modified_encrypted_file_fails_closed(self):
        storage = self.create_secret()
        damaged = bytearray(self.path.read_bytes())
        damaged[len(MAGIC) + 30] ^= 1
        self.path.write_bytes(damaged)
        with self.assertRaises(StorageSecurityError):
            with storage.connect():
                pass
        self.assertEqual(self.path.read_bytes(), damaged)

    def test_invalid_existing_file_is_preserved(self):
        self.path.write_bytes(b"unrecognized existing data")
        with self.assertRaisesRegex(StorageSecurityError, "format"):
            with EncryptedDatabase(self.path).connect():
                pass
        self.assertEqual(self.path.read_bytes(), b"unrecognized existing data")
        self.assertFalse(EncryptedDatabase(self.path).key_path.exists())

    def test_environment_key_does_not_write_key_file(self):
        os.environ["GRITFIT_STORAGE_KEY"] = Fernet.generate_key().decode()
        storage = self.create_secret()
        self.assertFalse(storage.key_path.exists())
        with EncryptedDatabase(self.path).connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM secrets").fetchone()[0], 1)

    def test_plaintext_store_migrates_without_losing_accounts_or_voice(self):
        with sqlite3.connect(self.path) as old:
            old.executescript("CREATE TABLE secrets (reason TEXT,audio BLOB); CREATE TABLE counter(value INTEGER);")
            old.execute("INSERT INTO secrets VALUES (?,?)", ("keep this reason", b"keep this recording"))
            old.execute("INSERT INTO counter VALUES (7)")
        old.close()
        storage = EncryptedDatabase(self.path)
        with storage.connect() as db:
            self.assertEqual(db.execute("SELECT reason FROM secrets").fetchone()[0], "keep this reason")
        self.assertTrue(self.path.read_bytes().startswith(MAGIC))
        with storage.connect() as db:
            self.assertEqual(db.execute("SELECT audio FROM secrets").fetchone()[0], b"keep this recording")
            self.assertEqual(db.execute("SELECT value FROM counter").fetchone()[0], 7)

    def test_wal_migration_preserves_committed_wal_data(self):
        process = multiprocessing.get_context("spawn").Process(target=_write_legacy_wal, args=(str(self.path),))
        process.start()
        process.join(20)
        if process.is_alive():
            process.terminate()
            process.join(5)
            self.fail("Legacy database writer did not finish")
        self.assertEqual(process.exitcode, 0)
        self.assertTrue(Path(str(self.path) + "-wal").exists())
        with EncryptedDatabase(self.path).connect() as db:
            self.assertEqual(db.execute("SELECT value FROM counter").fetchone()[0], 42)
        self.assertTrue(self.path.read_bytes().startswith(MAGIC))
        self.assertFalse(Path(str(self.path) + "-wal").exists())
        self.assertFalse(Path(str(self.path) + "-shm").exists())

    def test_store_schema_and_foreign_keys_remain_compatible(self):
        store = Store(self.path)
        with store.connect() as db:
            self.assertEqual(db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO voice_samples VALUES('missing',?,'audio/wav','reason',1)", (b"audio",))
        self.assertTrue(self.path.read_bytes().startswith(MAGIC))

    def test_threads_and_processes_do_not_lose_committed_updates(self):
        storage = EncryptedDatabase(self.path)
        with storage.connect() as db:
            db.execute("CREATE TABLE counter(value INTEGER)")
            db.execute("INSERT INTO counter VALUES(0)")
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: _increment_process(str(self.path), 8), range(4)))
        context = multiprocessing.get_context("spawn")
        processes = [context.Process(target=_increment_process, args=(str(self.path), 6)) for _ in range(2)]
        for process in processes:
            process.start()
        for process in processes:
            process.join(30)
            if process.is_alive():
                process.terminate()
                process.join(5)
                self.fail("Database worker did not finish")
            self.assertEqual(process.exitcode, 0)
        with storage.connect() as db:
            self.assertEqual(db.execute("SELECT value FROM counter").fetchone()[0], 44)


if __name__ == "__main__":
    unittest.main()
