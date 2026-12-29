# Integration and operations guide

Gritfit is usable without a provider account or paid API. External effects default to off, the local coach is deterministic, and the demo never sends a provider request. This guide describes the code contracts and the setup still required to connect real sandbox accounts.

## Operating modes

| Mode | What runs | What it needs |
|---|---|---|
| Free local | Web app, SQLite, local accounts, recovery rules, in-app messages, scenario lab | Python and the packages in `requirements.txt` |
| Local model | Ollama coach on the same computer | Ollama installed and `OLLAMA_MODEL` set |
| Provider test | Explicitly consented adapters, webhooks, and durable worker | Provider test accounts, secrets, reachable HTTPS callback URL, and `GRITFIT_ENABLE_EXTERNAL=true` |
| Public production | Not a supported one-command deployment | HTTPS, managed persistent database/audio storage, secret manager, backups, monitoring, rate controls, and deployment review |

## Environment variables

Copy `.env.example` to `.env`. The example contains no credentials and `.env` is ignored by Git. `run.py` loads the file for local runs.

| Variable | Purpose | Default / boundary |
|---|---|---|
| `GRITFIT_ENABLE_EXTERNAL` | Master switch for provider effects | `false`; keep false for local demos |
| `GRITFIT_DB` | SQLite database path | `data/gritfit.sqlite` |
| `GRITFIT_PUBLIC_URL` | Public base URL used to construct and verify provider callbacks | Empty; set to the exact HTTPS origin for a reachable deployment |
| `GRITFIT_TEST_PHONE` | Single server-allowlisted external pilot recipient | Empty; international E.164 number, such as `+15551234567` |
| `GRITFIT_ADMIN_USER_IDS` | Comma-separated immutable IDs of existing personal accounts allowed to review operations and disputes | Empty; obtain the intended existing ID privately with `python -m backend.admin reviewer@example.com` |
| `GRITFIT_GYM_WEBHOOK_SECRET` | Shared HMAC secret for a gym attendance/QR callback | Empty; webhook returns unavailable until configured |
| `GRITFIT_VOICE_RETENTION_DAYS` | Local source voice/profile retention | `30`, clamped to 1–365 days |
| `GRITFIT_CALL_RETENTION_DAYS` | Local call transcript/recording metadata retention | `7`, clamped to 1–365 days |
| `OLLAMA_MODEL` | Model name for the optional local Ollama service | Empty; no model needed |
| `GNANI_API_KEY` | Gnani voice API credential | Empty; requires an approved provider account |
| `GNANI_TTS_MODEL` | Optional Gnani text-to-speech model selector | Empty; check the account's allowed model names |
| `PINELABS_CLIENT_ID`, `PINELABS_CLIENT_SECRET` | Pine Labs UAT credentials | Empty; UAT adapter only |
| `PINELABS_WEBHOOK_SECRET` | Base64-encoded Pine Labs webhook signing secret | Empty; required and validated before the adapter reports configured |
| `WHATSAPP_TOKEN` | Meta WhatsApp Cloud access token | Empty |
| `WHATSAPP_PHONE_NUMBER_ID` | Meta phone-number resource ID | Empty |
| `WHATSAPP_API_VERSION` | Explicit Graph API version path component | Empty; set the version approved for the Meta app |
| `WHATSAPP_APP_SECRET` | Meta callback HMAC secret | Empty |
| `WHATSAPP_VERIFY_TOKEN` | Callback subscription-verification token | Empty |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` | Twilio API and signed-callback credentials | Empty |
| `TWILIO_FROM_NUMBER` | Approved Twilio sender number | Empty |
| `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` | Optional Claude tool-use coach | Empty; may incur API charges; also requires per-user AI consent, external-sharing consent, and the master switch |

Provider status only reports whether required variables are present. It does not prove that credentials, subscriptions, templates, callback URLs, account permissions, or provider-side policies are valid.

## Consent and data flow

- Local mode stores accounts, commitments, event history, usage summaries, voice samples and call records in SQLite. Keep the database private and back it up privately.
- Health Connect and Android usage collection require the user to pair a device and grant the operating-system permissions. The usage payload is aggregate; it cannot identify Reels/Shorts sub-app time and is not attested proof of a workout.
- Gym evidence requires a separate commitment consent and a partner-generated signature. Self-reports from the app or WhatsApp never become verified completion by themselves.
- Gnani preparation sends the user's own recorded voice only after explicit confirmation and a fresh spoken ownership challenge. FFmpeg is used to normalize browser formats when needed.
- Claude is not used unless the person separately enables AI sharing and external pilot sharing, all required credentials are present, and the master switch is enabled. The code sends a bounded plan snapshot and the message being answered. Ollama runs locally and does not use this external consent path.
- Twilio recording is a separate opt-in. A recorded callback must match a known call and eligible recovery window. The server fetches only the correlated recording with bounded authenticated download, then sends that audio to Gnani STT only when configured and current consent still passes. Twilio and Gnani usage may cost money.
- Settings lets the person choose English (India) or Hindi (India) for optional transcription. A clear affirmative reply can recommit within the recovery window; the transcript never verifies a workout or releases points.
- Disabling voice, recording, or external sharing deletes the associated local audio/profile/transcript records and blocks pending provider jobs. Where supported, a retryable deletion request is queued for the remote Twilio recording. A provider request already in flight may finish before revocation is observed.
- Voice samples/profiles expire after `GRITFIT_VOICE_RETENTION_DAYS`; call recordings/transcripts follow `GRITFIT_CALL_RETENTION_DAYS`. Provider-side deletion is retried separately and may remain queued after account deletion solely to complete that request.
- Admin access is deny-by-default and based on the normalized server allowlist. Admin audit output is bounded and omits voice, full model input snapshots, model reply text and provider credentials. Dispute review records the reviewing admin ID and cannot edit workout evidence or virtual points.

## Callback contracts

All callbacks require a public HTTPS URL. Use the exact origin in `GRITFIT_PUBLIC_URL` because Twilio signature validation includes the configured callback URL.

### Gym attendance/QR

`POST /webhooks/gym` accepts a JSON body with non-empty string fields `event_id`, `user_id`, `window_id`, `partner`, `source`, `occurred_at`, `starts_at`, and `ends_at`. `source` is `gym_qr` or `attendance`; times must include a timezone and fit the user's session/recovery window. Headers are `x-gritfit-timestamp` (Unix seconds) and `x-gritfit-signature` (`sha256=<hex HMAC-SHA256>`). Sign `timestamp + "." + raw_request_body` with `GRITFIT_GYM_WEBHOOK_SECRET`. The timestamp window is five minutes. Event IDs are deduplicated, and the user must have an active plan with gym-check-in consent.

### Pine Labs UAT

`POST /webhooks/pinelabs` expects `webhook-id`, `webhook-timestamp`, and `webhook-signature` headers. The secret is Base64-decoded; the signed bytes are `webhook-id + "." + webhook-timestamp + "." + raw_body`; the expected signature is `v1,` plus Base64 HMAC-SHA256. The event ID is deduplicated and the current Get Order response by order ID/reference is authoritative, so late notifications cannot move the local state backwards. Payment behavior is UAT/pre-authorization only; production collection is not enabled.

### Meta WhatsApp Cloud

`GET /webhooks/whatsapp` validates the configured `WHATSAPP_VERIFY_TOKEN` during subscription verification. `POST /webhooks/whatsapp` validates `x-hub-signature-256` against the raw body and `WHATSAPP_APP_SECRET`, deduplicates inbound message/delivery IDs, and routes only approved templates. An inbound workout claim is stored as an unverified self-report; a separate activity signal is still needed for completion.

### Twilio Voice

`POST /webhooks/twilio` validates Twilio's request signature against `GRITFIT_PUBLIC_URL` and the callback form. The call SID must correlate to the queued call before delivery attempts can count. `POST /webhooks/twilio/recording` is a separate signed callback and only queues transcription for a correlated, consented recording. The server does not trust a callback media URL; it constructs the authenticated Twilio recording endpoint itself and applies content/size/time bounds.

An eligible failed WhatsApp delivery can queue one Twilio SMS fallback to the same allowlisted recipient. SMS uses `/webhooks/twilio/sms` for signed, correlated receipts; provider acceptance alone never counts as delivery. Current consent, session eligibility and quiet hours are checked before sending. Both phone calls and SMS can incur provider charges and remain off in local mode.

## Admin and dispute setup

Create the intended operator's personal account first. On that installation's server, run `python -m backend.admin reviewer@example.com` to look up the existing account's immutable ID, put that ID in the private `GRITFIT_ADMIN_USER_IDS` environment setting, and restart the server. The lookup command is read-only and never grants permissions by itself. Registration does not verify email ownership, so emails are never used as admin authorization. Demo accounts cannot access admin operations. The admin page reads a bounded list of users, domain events, agent tool-status summaries, and dispute requests. It can mark a dispute resolved or rejected with a short note. That review is an audit outcome only; it does not change exercise evidence or stakes.

Personal accounts can dispute an ended session from Activity. One open request is allowed per user/session. Disputes are account-scoped, CSRF-protected, exportable, and deleted with the account. Commitment cancellation cancels outstanding virtual holds and blocks queued reminders, transcription, captures and call-retry jobs. Consented UAT cancellation/reconciliation can still clean up an existing order. In-flight provider requests cannot be recalled.

## Verification and live demo

Run locally with `start.ps1` on Windows or create a virtual environment and run `python run.py` on macOS/Linux. No keys are needed. Use **Open demo** to present controlled outcomes; the demo is isolated and does not exercise provider accounts. For a personal-data walkthrough, create a local personal account. The short script is in [DEMO_SCRIPT.md](DEMO_SCRIPT.md).

GitHub Actions verifies the Python suite, JavaScript syntax, Python compilation, Android debug APK build, and Android JVM unit tests. A passing Vercel status confirms that deployment completed, but live third-party callbacks still require provider setup and end-to-end sandbox testing.
