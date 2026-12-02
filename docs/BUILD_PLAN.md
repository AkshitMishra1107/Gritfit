# Free Gritfit implementation plan

The user has requested immediate autonomous implementation, free operation, tested checkpoints and GitHub pushes. This plan translates the supplied guide into an independently runnable first version, rather than requiring paid credentials.

## Checkpoint 1 — foundation
Preserve existing history and proposal. Track the guide, this plan, product assumptions and ignore rules. Branch: build/free-local-app. Push the checkpoint to the existing Gritfit repository.

## Checkpoint 2 — backend and behavioral tests
Implement SQLite persistence, password authentication and isolated guest demos, CSRF protection, an event ledger, agent decisions, session scheduling and a deterministic recovery engine. Tests cover partial versus complete usage evidence, exact-window bounds, timer verification, premature and unverified stake releases, grace/retry guards, intervention consent, quiet hours, rate limits, cross-account isolation, persistence and replay idempotency. Persist all state changes and resulting events in one transaction. Use standard-library unittest with FastAPI TestClient.

## Checkpoint 3 — usable web app
Build a responsive dashboard, commitment onboarding, schedule, timed sessions, original voice recording/replay, in-app coach conversation, activity log, settings/export/deletion and an isolated scenario lab. New accounts start empty; demo fixtures are clearly marked. No API keys or npm packages. Serve UI and API from the same origin.

## Checkpoint 4 — verification and delivery
Run the full backend suite, JavaScript syntax checks, HTTP smoke checks and available browser QA. Review the whole change. Supply Windows and Unix setup, Docker, free-service substitutions, evidence limits and a roadmap for original integrations. Add CI. Commit/push each verified checkpoint, open a draft PR and leave the local app available for review if possible.

## Original requirements and free substitutions
Claude → deterministic event decisions (no paid key). Pine Labs → virtual points only (no real transaction). Gnani → replay the user's actual recording (no synthetic clone). Telephony/WhatsApp → in-app messages and reminder playback. Postgres/Redis → SQLite transactions and an in-process scheduler, with catch-up on startup. Android UsageStats/Health Connect → manual, untrusted reports plus local timed-session evidence; genuine device collection remains future native work. Hosted deployment is not required for local operation; do not promise permanent free hosting.

## Review focus
Never trust browser evidence as health data. Never forfeit before grace plus retries on two distinct channels. Never allow account A to access account B's windows/audio. New demo scenario actions cannot change personal data or use the real clock. A resume/recommit is not completion. Pausing cancels holds. Record exact reasons rather than invented words. Export/deletion must include private voice data and sessions. Backend remains authoritative even if JavaScript is modified.

