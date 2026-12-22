# Private local storage

The free local server now persists its SQLite database as an authenticated
encrypted file using the open-source `cryptography` library's Fernet API. The
entire database image is encrypted, including account state, voice recordings,
voice profiles, call transcripts, messages, events, and job payloads. SQLite
queries run in memory; this mode does not leave a plaintext live SQLite file,
WAL, or transaction journal on disk.

No account, subscription, external API, or paid encryption service is needed.

## Start and migration

Run Gritfit normally. On the first run, the server generates a storage key beside
the database. With the default database location, the files are:

- `data/gritfit.sqlite`: encrypted database;
- `data/gritfit.sqlite.storage.key`: secret key;
- `data/gritfit.sqlite.lock`: transaction lock with no personal content.

All three remain outside Git. New database/key files have private Unix file
permissions. On Windows they inherit the parent folder's Windows permissions;
keep the project/data folder restricted to your own Windows account. This is not
a claim that Windows access-control rules have been audited or hardened.

Stop any older Gritfit server before updating. An existing ordinary SQLite
database is migrated on successful startup: pending WAL data is checkpointed,
the database is loaded into memory, and an encrypted replacement is written
atomically. Existing accounts and recordings are preserved. A failed transaction
does not save an altered image. Missing keys, invalid formats, and authentication
failures stop access instead of silently replacing data with a blank database.

Existing copies, backups, sync-service history, or operating-system remnants of
the old plaintext file are not retroactively encrypted or securely erased by
this migration.

## Back up and restore

1. Stop Gritfit so you can copy a matching database/key pair.
2. Copy `data/gritfit.sqlite` to your private backup location.
3. Back up `data/gritfit.sqlite.storage.key` separately in another protected
   location. Do not put it in GitHub, share it with a demo, or attach it to an
   ordinary data export. Possession of both files allows reading the database.
4. To restore, stop Gritfit and restore the encrypted database plus its original
   matching `.storage.key` file to the same configured database location.
5. Restart Gritfit and sign in. A new key cannot unlock an older encrypted backup.

Losing the original key means losing access to that encrypted data. Normal
account export is a separate readable download; protect it as personal data.

An operator can supply an existing Fernet key through the private
`GRITFIT_STORAGE_KEY` environment variable instead of a local key file. When that
setting is present, the server does not generate or save an extra key file. Use
the same setting on subsequent starts and keep a private recoverable copy.
Do not switch keys on an existing database without an explicit migration.

## Operating limits

This is a storage mode for a small local installation. Each transaction loads the
complete database into memory, and a changed transaction saves a new encrypted
image. Threads and server processes using this implementation coordinate through
an operating-system lock, so they do not overwrite one another's committed
changes. Read-only transactions do not rewrite the encrypted image.

Large datasets, a network-shared database path, distributed servers and
production-scale storage require a different database architecture. Encryption
does not protect data from an already unlocked or compromised computer, and the
database is readable inside the server's memory while it runs. File sizes, names
and encrypted-token timestamps remain visible. Operating-system memory/swap,
browser downloads and exported copies are outside this database encryption.

The temporary sharing command creates its own database/key in its disposable
folder, so it does not copy the personal installation's key or records.

Implementation references: [Fernet authenticated encryption](https://cryptography.io/en/latest/fernet/)
and [Python's SQLite serialize/deserialize API](https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.serialize).
