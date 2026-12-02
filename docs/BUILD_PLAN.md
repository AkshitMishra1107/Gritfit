# Build record and operating plan

## Delivery status

The build steps requested for the local runnable app are implemented. Code was delivered in incremental Git checkpoints on `build/free-local-app`; the current work is reviewed through a draft pull request. This document records the implemented scope and the work that still depends on accounts, permissions, hardware, or a deployment.

## Implemented

1. **Foundation:** preserved the original proposal and supplied Build Guide, recorded product assumptions, set up a GitHub branch, and added privacy-safe defaults.
2. **Backend:** FastAPI service, SQLite state and event storage, local account authentication, CSRF controls, request limits, per-account isolation, data export/deletion, and a deterministic rules engine. The browser cannot directly award completion or change a real external stake.
3. **Web experience:** responsive sign-in, isolated demo, onboarding, commitments, schedule, timed sessions, voice recording and replay, coach, activity, settings, connections, and a scenario lab.
4. **Provider foundation:** consent-gated durable outbox and adapter implementations for Gnani voice, Pine Labs sandbox orders with reference reconciliation, WhatsApp Cloud templates and signed callbacks, and Twilio calls and signed callbacks. WhatsApp delivery and Twilio call-completion receipts are deduplicated before they count toward recovery attempts. Provider errors, idempotency, uncertain outcomes, and webhook replay protections are accounted for. Optional Ollama and separately gated Claude tools are available. External services remain off by default and have not been connected to user credentials. Pine Labs status webhooks are not implemented.
5. **Android:** Kotlin companion source for UsageStats totals, Health Connect exercise-session records, encrypted pairing secrets, explicit permission/privacy surfaces, manual or periodic sync, and JVM unit tests.
6. **Delivery:** Windows, Unix-like, and Docker run instructions; local demo script; configuration example; and GitHub Actions for backend checks and Android build/tests plus a downloadable debug APK.

## Recovery and privacy decisions

- Local use and the deterministic coach do not require a model key or provider account.
- Demo scenarios use a controllable clock and isolated fixture data. Demo effects are virtual and cannot enqueue live provider actions.
- A manual check-in is not completion proof. A server-timed session is low-assurance evidence; it does not establish that an exercise was performed.
- Android use totals and Health Connect records are permission-based and labelled un-attested. Android does not report sub-app usage for Reels or Shorts.
- The Twilio reminder plays prepared audio and uses speech Gather; it does not record a call or forward phone audio to Gnani. Gnani transcription checks the ownership phrase in the user's separately uploaded audio.
- External payment and messaging require configured provider accounts, explicit external consent, and a provider acknowledgement. A timeout becomes an unknown state to reconcile; the app must not blindly repeat an uncertain payment or call.
- Personal audio is private and requires the user's voice consent. Sending a recording to a voice provider has an additional explicit confirmation and ownership challenge.
- A local database is appropriate for an individual prototype. A public multi-user deployment still needs HTTPS, managed backups, protected secrets, operational alerting, and a security/privacy review.

## External pilot prerequisites

The code paths are in the repository, but a real pilot cannot be claimed until the account owner supplies test credentials and approvals, configures a reachable HTTPS callback URL and test recipient, installs the Android APK on a device, grants the required permissions, and verifies each provider's current contract in its own sandbox. Some providers or phone services can charge; keep them disabled unless the user has reviewed their terms. Pine Labs is sandbox-only in this app. No production payment collection is implemented.

## Checkpoints

See [CHECKPOINTS.md](CHECKPOINTS.md) for the pushed commit sequence and [../README.md](../README.md) for setup, testing, and demo instructions.
