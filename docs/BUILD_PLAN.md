# Build record and operating plan

## Delivery status

The local-first feature scope is implemented in incremental Git checkpoints on `build/free-local-app`, with a draft pull request. The repository includes a runnable web app, backend, Android companion source, provider adapters, operational controls, tests, and a demo path. Live vendor connectivity, real payment processing, on-device permission verification, and a production deployment still depend on accounts, approval, devices, and operator setup.

## Implemented

1. **Foundation:** preserved the original proposal and supplied Build Guide, recorded product assumptions, set up a GitHub branch, and added privacy-safe defaults.
2. **Backend:** FastAPI service, SQLite state and event storage, local account authentication, CSRF controls, request limits, per-account isolation, data export/deletion, and a deterministic rules engine. The browser cannot directly award completion or change a real external stake.
3. **Web experience:** responsive sign-in, isolated demo, onboarding, commitments, schedule, timed sessions, voice recording and replay, coach, activity, settings, connections, and a scenario lab.
4. **Provider foundation:** consent-gated durable outbox and adapters for Gnani voice, Pine Labs UAT, WhatsApp Cloud, Twilio Voice, and generic signed gym attendance/QR events. Signed callbacks, replay protection, idempotency, delivery receipts, status reconciliation, bounded retries, call recording/transcription, remote deletion retries, and quiet-hour/rate guards are implemented. Ollama is optional/local; Claude requires a key and separate consent. External services remain off by default.
5. **Operational controls:** admin allowlist and privacy-filtered event/agent review, attributed dispute resolution, user-owned dispute history, commitment cancellation, evidence explanations, separate AI and call-recording consent, configurable retention, export, and deletion coverage.
6. **Android:** Kotlin companion source for UsageStats totals, Health Connect exercise-session records, encrypted pairing secrets, explicit permission/privacy surfaces, manual or periodic sync, and JVM unit tests.
7. **Delivery:** Windows, Unix-like, and Docker run instructions; local demo script; configuration and integration guides; GitHub Actions for backend checks and Android build/tests plus a downloadable debug APK; Vercel preview deployment integration.

## Recovery and privacy decisions

- Local use and the deterministic coach do not require a model key or provider account.
- Demo scenarios use a controllable clock and isolated fixture data. Demo effects are virtual and cannot enqueue live provider actions.
- A manual check-in is not completion proof. A server-timed session is low-assurance evidence; it does not establish that an exercise was performed.
- Android use totals and Health Connect records are permission-based and labelled un-attested. Android does not report sub-app usage for Reels or Shorts.
- Twilio call recording is disabled by default and requires separate call-recording, voice, and external-service consent. A signed callback is correlated to an eligible call; its media is fetched through bounded authenticated code. Gnani STT receives only that call's audio when configured. Local transcripts and provider audio have separate retention/deletion handling.
- External payment and messaging require configured provider accounts, explicit external consent, and a provider acknowledgement. A timeout becomes an unknown state to reconcile; the app must not blindly repeat an uncertain payment or call.
- Personal audio is private and requires the user's voice consent. Sending a recording to a voice provider has an additional explicit confirmation and ownership challenge.
- A local database is appropriate for an individual prototype. A public multi-user deployment still needs HTTPS, managed backups, protected secrets, operational alerting, and a security/privacy review.

## Implemented code and live setup boundary

| Area | Implemented locally | Still needs a real account/device/approval |
|---|---|---|
| Core app and demo | Local signup, commitments, recovery, history, export/delete, scenario lab | None for local demo |
| Gym evidence | Signed generic attendance/QR event contract with replay/window/consent validation | A gym partner that implements the contract and a shared secret; no direct Cult.fit connection is claimed |
| Android | Pairing API, permission-gated UsageStats and Health Connect source, sync and tests | Install on a compatible phone, grant permissions, verify real signals |
| Gnani | Adapter, source-audio ownership challenge, TTS/STT/embedding flow, call transcription | Credentials, model access, provider terms and current contract validation |
| Pine Labs | UAT order lifecycle, signed callback, deduplication and Get Order reconciliation | Approved UAT merchant account and webhook setup; production payments are not enabled |
| WhatsApp | Approved-template routing, signed inbound callback and delivery receipts | Meta app, verified number, approved templates, callback verification and token |
| Twilio | Guarded reminder calls, signed completion/recording callbacks, media handling and retries | Twilio account/number, public HTTPS callback, recording consent and any account charges |
| AI | Deterministic coach and optional local Ollama | Ollama/model locally, or Anthropic key plus sharing consent; Claude may cost money |
| Hosting | Vercel preview status integration and local run options | Production API/database/audio hosting, HTTPS, backups, monitoring and secret management |

## External pilot prerequisites

The code paths are in the repository, but a connected pilot cannot be claimed until the account owner supplies test credentials and approvals, configures a reachable HTTPS callback URL and allowlisted test recipient, installs the Android APK on a device, grants the required permissions, and verifies each provider's current contract in its own sandbox. Some providers or phone services can charge; keep them disabled unless the account owner has reviewed their terms. Pine Labs is UAT-only. No production payment collection is implemented.

## Checkpoints

See [CHECKPOINTS.md](CHECKPOINTS.md) for the pushed commit sequence and [../README.md](../README.md) for setup, testing, and demo instructions.
