# Gritfit Full Feature Completion Plan

> **For agentic workers:** Use the subagent-driven implementation workflow. Keep each task independently reviewable and checkpointed.

**Goal:** Implement the remaining build-guide workflows while preserving a free local app and keeping every credentialed provider disabled until the owner configures and tests it.

**Architecture:** Keep FastAPI, SQLite, and the native web/Android clients as the free default. Extend the existing state rules, event ledger, scheduler, durable provider outbox, and vendor adapters rather than introducing a paid service. Normalize partner callbacks into guarded domain events; model output can request actions but never bypass server rules.

**Tech Stack:** Python 3.11+, FastAPI, SQLite, Python standard library, existing HTTPX provider clients, native HTML/CSS/JavaScript, Kotlin Android companion.

**Spec:** `Gritfit — Build Guide (from scratch).docx`; existing product decisions in `PRODUCT.md`.

## Global Constraints

- Local use and the deterministic coach must continue without API keys, provider accounts, or paid services.
- Provider effects remain disabled unless the server has credentials, the user has separately consented, and a server-configured test recipient is used.
- Never put real credentials in source control; `.env` remains ignored and `.env.example` contains blank names only.
- Demo accounts cannot enqueue real messages, calls, or payment actions.
- A self-report, partial usage sync, or app timer cannot be described as proof of a physical workout.
- Replayed or out-of-order webhooks must not duplicate check-ins, retries, captures, or releases.
- Cloned speech may only replay the person's saved reason after ownership proof and explicit voice/provider consent.
- The model may not directly change a stake or mark a workout verified; the backend remains authoritative.
- iOS Screen Time and direct proprietary gym-provider APIs that require unavailable entitlements/partnerships remain clearly labeled extension points; Health Connect plus a signed attendance webhook provide the working gym/activity path.

## Review Focus

- Partial or stale device coverage must never trigger an escalation or settlement; pin in domain/device tests.
- Duplicate and out-of-order callbacks must be idempotent and monotonic; pin in provider/webhook tests.
- Disallowed model actions must be rejected by the guarded executor; pin in agent tests.
- No-answer and delivery failures must honor retry, quiet-hour, consent, and grace limits; pin in integration tests.
- Revoked consent or account deletion must remove audio/profile/device data and block queued external effects; pin in API/privacy tests.

## Approaches

1. **Add provider SDKs and cloud services now:** rejected because credentials, live accounts, and paid service terms are unavailable and would break free local setup.
2. **Keep only the current local demo:** rejected because the guide requires event callbacks and adapters that can be activated later.
3. **Extend the current local-first architecture with documented provider adapters, signed callback handlers, local replay fixtures, and explicit activation gates:** selected because it preserves a free runnable app while completing the code paths that do not require vendor access.

## File Map

- `backend/domain.py`, `backend/agent.py`: recovery transitions, configurable policy, trusted workout evidence, guarded model tools.
- `backend/store.py`, new `backend/jobs.py`, `backend/app.py`: persistent job/event processing, background runner, admin and dispute APIs.
- `backend/providers/__init__.py`, `backend/integrations.py`: vendor HTTP contracts, callback verification, retry/fallback and normalized partner check-ins.
- `backend/devices.py`, `android/`: Health Connect/usage ingestion and opt-in partner QR/geofence/check-in paths.
- `web/app.js`, `web/style.css`, `web/index.html`: settings, admin audit, dispute, check-in and provider status surfaces.
- `tests/`: regression and scenario tests for every new server behavior.
- `README.md`, `PRODUCT.md`, `docs/BUILD_PLAN.md`, `docs/CHECKPOINTS.md`, `docs/DEMO_SCRIPT.md`, `.env.example`: final operating guide, boundaries and checkpoint record.

## Tasks

### Task 1: Configurable policy and gym-partner evidence

**Files:** `backend/domain.py`, `backend/devices.py`, `backend/store.py`, `tests/test_domain.py`, `tests/test_devices.py`

- [x] Add tests for a per-commitment distraction threshold (default 50%, configurable from 10–100%) and accepted workout evidence.
- [x] Accept signed partner attendance/QR evidence through a normalized webhook contract (`POST /webhooks/gym`, timestamped HMAC-SHA256 over raw body); preserve Health Connect and usage evidence.
- [x] Reject replayed, expired, manual, or out-of-window evidence; only trusted evidence can release the virtual stake.
- [x] Run focused tests, then the existing suite; commit the task.

### Task 2: Persistent event runner and safe agent orchestration

**Files:** new `backend/jobs.py`, `backend/store.py`, `backend/app.py`, `backend/agent.py`, `tests/test_agent.py`, new `tests/test_jobs.py`

- [x] Add tests for idempotent due-job claims, restart recovery, and event-triggered runs.
- [x] Expose `enqueue_job(db, key, user_id, kind, payload, run_at)`, `claim_due(db, now, lease_seconds=60)`, `complete_job(db, job_id)`, and `retry_job(db, job_id, error, run_at)` in `backend/jobs.py`; persist attempts and lease expiry in SQLite.
- [x] Persist window-open, close, grace-deadline, and cleanup jobs; keep a free local worker and recover expired leases after restart.
- [x] Feed due events to the deterministic coach by default and to the optional bounded Claude tool loop only when configured.
- [x] Expose `process_agent_event(store, user_id, event_id)`; persist a bounded input snapshot and tool/result summaries and return safe text fallback on model failure.
- [x] Ensure every requested tool still passes `GuardedTools`; run focused and existing tests; commit the task.

### Task 3: Payment and messaging callbacks

**Files:** `backend/providers/__init__.py`, `backend/integrations.py`, `.env.example`, `tests/test_providers.py`, `tests/test_integrations.py`

- [x] Verify Pine Labs `webhook-id`, `webhook-timestamp`, and `webhook-signature` (`v1,<base64>`) using HMAC-SHA256 over `id.timestamp.raw_body`, Base64-decoded `PINELABS_WEBHOOK_SECRET`, and a 5-minute timestamp window.
- [x] Deduplicate receipts, map to the merchant reference, emit a normalized event and reconcile with Get Order because notifications may arrive out of order; keep UAT-only policy.
- [x] Route all approved WhatsApp templates, parse inbound self-reports into `checkin.claimed`, and keep them unverified until separate workout evidence arrives.
- [x] Add tests for invalid signatures, replay, out-of-order statuses, allowed templates, inbound self-report, and delivery receipts.
- [x] Run focused and existing tests; commit the task.

### Task 4: Recorded calls, transcription, retries and fallback

**Files:** `backend/providers/__init__.py`, `backend/integrations.py`, `backend/store.py`, `.env.example`, `tests/test_providers.py`, `tests/test_integrations.py`

- [x] Add a separate `call_recording_consent` flag and tests for consented recording instructions, call/recording callback signature and correlation, bounded recording download, Gnani transcription, retries, and WhatsApp/text fallback.
- [x] Ask for explicit call-recording consent; receive recording-ready callbacks and pass only that call's audio to Gnani STT when configured. Do not request Twilio's paid transcription.
- [x] Store a minimal transcript/status and delete transient call audio according to the configured retention period.
- [x] Preserve quiet hours, one-call-per-day/two-per-week caps, two-channel recovery eligibility, and non-financial fallback.
- [x] Run focused and existing tests; commit the task.

### Task 5: Operational review, dispute and privacy controls

**Files:** `backend/app.py`, `backend/store.py`, `backend/integrations.py`, `web/app.js`, `web/style.css`, `tests/test_api.py`, new `tests/test_privacy.py`

- [x] Add admin authorization without exposing provider secrets or unrestricted user audio, and provide a read-only agent-run/event review screen.
- [x] Add a user dispute/cancel path and a self-report vs verified-signal explanation.
- [x] Add configurable voice/call retention and ensure revocation, export, and deletion handle every new record and queued job.
- [x] Add tests for role boundaries, dispute lifecycle, retention, consent revocation, export, and deletion; run focused and existing tests; commit the task.

### Task 6: Final documentation, demo and checkpoint

**Files:** `README.md`, `PRODUCT.md`, `docs/BUILD_PLAN.md`, `docs/CHECKPOINTS.md`, `docs/DEMO_SCRIPT.md`, `.env.example`

- [x] Update the feature matrix to separate implemented code paths from account/permission-dependent live connectivity.
- [x] Document every environment variable, provider enablement, local demo, partner webhook contract, privacy boundary, and remaining vendor approval.
- [x] Run the repository's documented verification commands and inspect the full diff.
- [x] Commit and push the verified checkpoint to the existing GitHub branch and confirm remote CI status.

Completion evidence: feature commit `94b3431`, audio CI commit `1d13ad8`, 173 local and remote tests with no skips, live HTTP demo, browser cancellation, Android APK/JVM checks and artifact upload. GitHub run `47520566237` is green. The subsequent card-free sharing addition passes 175 local tests and the public HTTPS demo smoke check. Provider account connectivity remains deferred by the owner. Render's card request was declined; the actual app can instead be demonstrated through a temporary public link from the laptop. See `docs/DELIVERY_STATUS.md`, `docs/HOSTING.md`, and `docs/CHECKPOINTS.md` for the complete boundary and operating guide.
