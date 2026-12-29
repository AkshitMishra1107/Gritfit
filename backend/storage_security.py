"""Authenticated encrypted persistence for the free local installation.

SQLite transactions execute in memory. Only a Fernet-encrypted SQLite image is
written to disk; ordinary application SQL and sqlite3.Row values stay unchanged.
This deliberately targets a small local installation, not a large database
cluster: the complete database must fit in memory during a transaction.
"""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
import time

from cryptography.fernet import Fernet, InvalidToken


MAGIC = b"GRITFIT-ENCRYPTED-SQLITE-v1\n"
SQLITE_MAGIC = b"SQLite format 3\x00"
_thread_locks = {}
_lock_registry = threading.Lock()


class StorageSecurityError(RuntimeError):
    """Storage could not be opened safely; do not replace it with an empty DB."""


@contextmanager
def _file_lock(path, timeout=15):
    """Coordinate all Store instances and processes using this database."""
    resolved = str(Path(path).resolve())
    with _lock_registry:
        thread_lock = _thread_locks.setdefault(resolved, threading.RLock())
    deadline = time.monotonic() + timeout
    if not thread_lock.acquire(timeout=timeout):
        raise sqlite3.OperationalError("The local database is busy. Try again.")
    handle = None
    locked = False
    try:
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
        handle = os.fdopen(descriptor, "r+b", buffering=0)
        if os.fstat(handle.fileno()).st_size == 0:
            handle.write(b"\0")
        while True:
            try:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                locked = True
                break
            except (BlockingIOError, OSError):
                if time.monotonic() >= deadline:
                    raise sqlite3.OperationalError("The local database is busy. Try again.") from None
                time.sleep(0.025)
        yield
    finally:
        try:
            if handle is not None:
                try:
                    if locked:
                        handle.seek(0)
                        if os.name == "nt":
                            import msvcrt
                            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                        else:
                            import fcntl
                            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                finally:
                    handle.close()
        finally:
            thread_lock.release()


def _atomic_write(path, content):
    temporary = None
    try:
        descriptor, temporary = tempfile.mkstemp(prefix=".gritfit-encrypted-", suffix=".tmp", dir=path.parent)
        with os.fdopen(descriptor, "wb") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
        temporary = None
        # Flush the directory entry as well on systems that support this.
        if os.name != "nt":
            descriptor = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
    finally:
        if temporary is not None:
            Path(temporary).unlink(missing_ok=True)


class EncryptedDatabase:
    def __init__(self, path):
        self.path = Path(path)
        self.key_path = self.path.with_name(self.path.name + ".storage.key")
        self.lock_path = self.path.with_name(self.path.name + ".lock")

    def _fernet(self, *, encrypted_exists, readonly=False):
        supplied = os.environ.get("GRITFIT_STORAGE_KEY")
        if supplied is not None:
            try:
                key = supplied.encode("ascii", errors="strict")
            except UnicodeError as exc:
                raise StorageSecurityError("Gritfit's storage key is invalid. No data was replaced.") from exc
        elif self.key_path.exists():
            key = self.key_path.read_bytes().strip()
        elif encrypted_exists:
            raise StorageSecurityError(
                "The encrypted Gritfit database needs its original storage key. "
                "Restore the .storage.key file or set GRITFIT_STORAGE_KEY. No data was replaced.")
        elif readonly:
            return None
        else:
            key = Fernet.generate_key()
            descriptor = os.open(self.key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "wb") as output:
                output.write(key + b"\n")
                output.flush()
                os.fsync(output.fileno())
        try:
            return Fernet(key)
        except (ValueError, TypeError) as exc:
            raise StorageSecurityError("Gritfit's storage key is invalid. No data was replaced.") from exc

    def _load_plaintext(self, destination, *, readonly=False):
        # One-time migration only. Stop older Gritfit versions before migrating;
        # they do not know about the new encrypted store's interprocess lock.
        source = sqlite3.connect(self.path.resolve().as_uri() + ("?mode=ro" if readonly else "?mode=rw"),
                                 uri=True, timeout=15)
        try:
            if not readonly:
                result = source.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
                if result and result[0]:
                    raise StorageSecurityError("Close the older Gritfit server before migrating its database.")
                if source.execute("PRAGMA journal_mode=DELETE").fetchone()[0].lower() != "delete":
                    raise StorageSecurityError("Close the older Gritfit server before migrating its database.")
            source.backup(destination)
        finally:
            source.close()
        # A backup from a WAL database retains WAL header flags. VACUUM in RAM
        # makes a standalone, compact image suitable for sqlite3.deserialize.
        destination.execute("VACUUM")

    @contextmanager
    def connect(self, *, readonly=False):
        if readonly and not self.path.is_file():
            raise sqlite3.OperationalError("The Gritfit database does not exist.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with _file_lock(self.lock_path):
            payload = self.path.read_bytes() if self.path.exists() else b""
            encrypted = payload.startswith(MAGIC)
            plaintext = payload.startswith(SQLITE_MAGIC)
            if payload and not encrypted and not plaintext:
                raise StorageSecurityError("The Gritfit database format is invalid. No data was replaced.")
            cipher = self._fernet(encrypted_exists=encrypted, readonly=readonly)
            original = b""
            db = sqlite3.connect(":memory:", timeout=15)
            db.row_factory = sqlite3.Row
            try:
                db.execute("PRAGMA temp_store=MEMORY")
                if encrypted:
                    try:
                        original = cipher.decrypt(payload[len(MAGIC):])
                    except InvalidToken as exc:
                        raise StorageSecurityError(
                            "Gritfit could not authenticate its database. Check the original storage key "
                            "or restore a backup. No data was replaced.") from exc
                    db.deserialize(original)
                elif plaintext:
                    self._load_plaintext(db, readonly=readonly)
                db.execute("PRAGMA foreign_keys=ON")
                db.execute("PRAGMA secure_delete=ON")
                if readonly:
                    db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN" if readonly else "BEGIN IMMEDIATE")
                yield db
                db.commit()
                if not readonly:
                    image = db.serialize()
                    if image != original:
                        _atomic_write(self.path, MAGIC + cipher.encrypt(image))
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()
