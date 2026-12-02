# Build checkpoints

- Foundation: connected existing GitHub history; preserved the original proposal and guide; recorded free substitutions and the implementation plan.
- Backend: 34 passing domain/API tests; durable SQLite accounts and sessions, CSRF protection, guarded recovery engine, private voice storage, export/deletion, isolated scenario replay and scheduler catch-up. Windows sandbox blocks asyncio socket pairs; API tests pass when run with approved local-network access.

## Decisions
- Free operation is binding. Paid integrations are intentionally disconnected and described honestly.
- One virtual stake per session resolves the guide's weekly-versus-session ambiguity.
- Rules make decisions without any language-model dependency. A conversational interface must never gain authority over points or verification.
- Run in the existing workspace on a separate branch, as requested. No additional worktree is necessary for an otherwise empty codebase.
