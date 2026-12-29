"""Look up an existing local personal account for the private admin allowlist.

Run ``python -m backend.admin reviewer@example.com`` on the server after creating
the intended operator account. This command only reads the local database.
"""
import argparse
import os
import sqlite3
from pathlib import Path
from .storage_security import EncryptedDatabase, StorageSecurityError


def find_account_id(database_path, email):
    path = Path(database_path).resolve()
    with EncryptedDatabase(path).connect(readonly=True) as db:
        row = db.execute("SELECT id FROM users WHERE email=? AND demo=0",
                         (email.strip().lower(),)).fetchone()
    return row[0] if row else None


def main():
    from run import load_env

    project = Path(__file__).resolve().parent.parent
    load_env(project / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email", help="Email of the existing personal account to review")
    args = parser.parse_args()
    path = os.environ.get("GRITFIT_DB") or project / "data" / "gritfit.sqlite"
    try:
        user_id = find_account_id(path, args.email)
    except (sqlite3.Error, StorageSecurityError):
        parser.exit(1, "The account database could not be read. Start Gritfit and create the intended account first.\n")
    if not user_id:
        parser.exit(1, "No existing personal account uses that email.\n")
    print("Existing account ID: " + user_id)
    print("Add this ID to the private GRITFIT_ADMIN_USER_IDS setting and restart the server.")


if __name__ == "__main__":
    main()
