# Gritfit

Gritfit is a recovery-first fitness commitment app. It helps someone set a routine, plan sessions, see their follow-through, and recover after a missed session without treating a streak as the goal.

## Requirements and build history

- [Planning and requirements index](docs/planning/README.md): original scope, reviewed suggestions and later confirmed decisions, kept as separate iterations.
- [Feature status](docs/planning/iteration-010-feature-status.md) and [current release evidence](docs/planning/iteration-014-managed-release.md): implemented paths, test results and remaining phone acceptance.
- [Git checkpoints](docs/CHECKPOINTS.md) maps the milestones from the original concept to the signed Android app. [View all 55 commits from the Android 0.10.0 merge](https://github.com/AkshitMishra1107/Gritfit/pull/1/commits).
- [Original concept](docs/ORIGINAL_CONCEPT.md): the early Cult.fit presentation, retained for context. No live Cult.fit partnership or integration is claimed.

## Start with the Android app

The standalone Android 9+ app is the primary phone experience. The [Android guide](docs/ANDROID_PHONE.md) covers installation, camera check-ins, voice, commitments, SMS, backups, testing and private signing. The APK runs on the phone without a server. The optional website below is a separate earlier experience.

The current signed Android candidate is **0.10.0**, code 11. Its [release record](docs/planning/iteration-014-managed-release.md) contains the actual test and signature receipts; [USB installation and phone testing](docs/android-install-and-test.md) explain setup. The managed free coach needs no provider key on the phone or laptop server: a bounded Android 9 test passed real contextual replies, natural speech playback and synthetic speech transcription through the private Cloudflare relay. Free credits and service limits are finite, with no paid fallback. Actual microphone, camera, SIM SMS and Huawei background behavior still need the owner's handset trial. The iterative source history is published through [PR #1](https://github.com/AkshitMishra1107/Gritfit/pull/1); private settings, generated builds and signed installers stay outside Git.

The [connected-app review](docs/planning/iteration-008-build-review.md), [detailed feature matrix](docs/planning/iteration-010-feature-status.md) and [connected coach decisions](docs/planning/iteration-011-connected-coach-release.md) document the four sections, mixed routines, schedule editing, evidence/recovery, protected rest, contribution calendar and consent-bound SMS agreements. Earlier personal-key and web/server documents describe earlier or optional modes; they are not additional setup requirements for the managed APK.

## Optional server and web app

- Responsive web app with local accounts, a clearly isolated demo, onboarding, commitments, schedules, timed sessions, an in-app recovery coach, activity history, settings, data export, and account deletion.
- FastAPI and SQLite backend with persistent state, per-account isolation, CSRF protection, request limits, a transactional event ledger, and a server-side recovery rules engine.
- Evidence history distinguishes self-reports, app timers, un-attested Android data, and signed gym-partner check-ins. Users can dispute a recorded outcome, cancel a plan, export records, and remove their account.
- Admin review is available only to existing accounts on the server-side `GRITFIT_ADMIN_USER_IDS` allowlist. It shows bounded operational summaries without voice, prompt snapshots, model replies, or provider credentials.
- Private voice recording and replay; optional, consent-gated Gnani voice cloning and transcription with a spoken ownership challenge, audio normalization, call recording, retention, and remote deletion handling.
- Guarded provider adapters and durable outbox for Gnani, Pine Labs UAT, Meta WhatsApp Cloud, Twilio Voice, and signed gym attendance/QR callbacks. Signature checks, deduplication, delivery receipts, bounded retries, and order reconciliation are implemented. External effects are off by default.
- Approved WhatsApp lifecycle templates and weekly summaries, SMS fallback after failed message delivery, and a recorded affirmative reply that can recommit without verifying a workout.
- Optional local Ollama coaching. Optional Claude tool use is gated separately and cannot bypass server rules or initiate an unconsented external action.
- Android companion source for Health Connect exercise sessions and app-usage totals, with explicit Android permissions, encrypted pairing credentials, optional periodic sync, and privacy controls.
- An isolated scenario lab for rehearsing a completed session, a missed session, recovery, and a stake forfeiture without touching a personal account or a real payment.

## Run locally for free

The demo and core app do not need a paid API, cloud account, login service, or external credentials. Python and its open-source dependencies are required. Python 3.11 or newer is recommended.

### Windows

From PowerShell in this folder:

```powershell
.\start.ps1
```

This creates `.venv`, installs the app dependencies, and starts the server. Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

### macOS or Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000). Stop the server with Ctrl+C. The database is created in `data/gritfit.sqlite` on first run. Keep that folder if you want to keep local accounts and activity; back it up privately.

### Docker (optional)

```sh
docker compose up --build
```

This binds the app to the local machine and keeps SQLite in a named Docker volume. Docker is optional.

## Show a live demo

Use **Open demo** on the sign-in screen. It opens a disposable demo account with a controllable clock, sample history, and guided scenarios. From the scenario lab, choose an outcome and advance each step. In particular, the no-response scenario visibly walks through retry evidence, the recovery grace period, and the demo-only virtual-points outcome. Reset the scenario to replay it. No phone call, WhatsApp message, provider request, or payment is made by the demo.

For a short presentation script, see [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md). Use a personal account instead when showing local signup, creating a commitment, recording a voice reason, exporting data, or deleting the account.

To show the running app through a temporary public link without a card, run `.\share-demo.ps1` on Windows, or `python scripts/share_demo.py` with `cloudflared` installed. It uses a separate test database and prints a shareable HTTPS link. Keep the laptop awake and command running during the demonstration. See [docs/HOSTING.md](docs/HOSTING.md). The Vercel preview remains optional and requires Vercel sign-in; Render is not being used because the owner declined its card-verification step.

## Optional server-connected companion mode

The native Android source is in `android/`. The primary APK opens its standalone local experience. The earlier server-connected companion code can pair to a Gritfit account and collect app-usage totals and Health Connect exercise sessions only after permissions. These are separate modes. The Android project builds a debug APK and runs its JVM unit tests in GitHub Actions. Download the `gritfit-android-debug` artifact from a successful workflow run, or build locally with JDK 17, Android SDK 36, and Gradle 8.11.1:

```sh
gradle -p android :app:assembleDebug :app:testDebugUnitTest --no-daemon
```

Install the APK on an Android device, open **Connections** in Gritfit, pair it, and follow the companion's permission prompts. The Android app reports app usage in aggregate; Android does not identify time spent in Reels versus the rest of Instagram or Shorts versus the rest of YouTube. Device reports are labelled as un-attested evidence. A recorded workout and app-usage total do not prove that a person performed a particular exercise.

## Integrations and cost boundary

All external providers are disabled by default (`GRITFIT_ENABLE_EXTERNAL=false`). The core local experience and deterministic coach stay usable with that setting. The provider modules contain the request/response, idempotency, webhook, consent, and reconciliation paths; having the code does not mean an external service is connected or verified. The Connections screen reports configuration status.

To configure a provider, first create and approve the relevant provider account, use its test/sandbox environment, put credentials in a private local `.env` copied from `.env.example`, and then explicitly enable external effects. Never put a credential in GitHub. Keep a phone number in the test-recipient allowlist. Gnani voice processing requires the person's voice, separate confirmation to send it, and a fresh spoken ownership check; FFmpeg converts browser WebM audio for Gnani. Pine Labs is UAT-only; signed events are deduplicated and reconciled against current order status. Twilio recording and transcription require separate recording consent plus voice and external-service consent. WhatsApp needs approved templates and a verified callback. Provider accounts and phone services may charge. Ollama runs on the same computer when installed; Claude requires an Anthropic key and may incur API charges.

The gym callback is a generic partner contract. It does not directly connect to Cult.fit or another gym network; a partner must implement the signed event contract and receive the user's explicit check-in consent. The code does not claim a partnership or hardware-backed proof.

Some provider access, phone numbers, payment sandboxes, approvals, hosting, and model usage may not be free. None is required for the local demonstration. Do not enable real calling or payment collection from this build. A public installation also needs HTTPS, a persistent private database and audio store, protected secrets, operational monitoring, and a deployment security review.

## Configuration

```powershell
Copy-Item .env.example .env
```

For ordinary local use, there is no need to change the example values. `.env` and the local database are ignored by Git. `GRITFIT_PUBLIC_URL` is only needed for callbacks from a provider to a reachable HTTPS deployment. See [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md) for every variable, consent gate, callback and account prerequisite.

## Verification

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
node --check web/app.js
python -m compileall -q backend run.py index.py
```

GitHub Actions runs those checks and builds/tests the Android companion. Run the same checks locally after changing the app. The CI uploads the debug APK as `gritfit-android-debug` when the Android job succeeds.

## Project map

- `web/` — app screens, styling, and browser interactions
- `backend/domain.py` — commitments, schedules, recovery decisions, and stake rules
- `backend/store.py` — SQLite persistence and event/state transactions
- `backend/app.py` — account/API routes and app assembly
- `backend/integrations.py` and `backend/providers/` — consent-guarded provider outbox, adapters, and callbacks
- `backend/devices.py` and `android/` — device pairing, usage signals, and Health Connect
- `tests/` — backend, provider, callback, device, and audio tests
- `PRODUCT.md`, `DESIGN.md`, and `docs/` — product assumptions, interface decisions, checkpoints, and the demo walkthrough
- `Gritfit — Build Guide (from scratch).docx` — supplied requirements document, retained in the repository

## Status and limits

The local app, demo scenarios, provider adapter code, Android source, privacy/admin controls, and automated checks are implemented. The latest recorded pull request checks passed the app and Android jobs, and Vercel reported a successful preview deployment. External accounts and live provider callbacks have not been configured in this workspace, so no live third-party delivery or payment has been verified. This is a runnable prototype and integration foundation, not a claim of verified clinical or exercise evidence, live provider approval, or production hosting.

The build plan, design notes, and checkpoint history are in [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md), [DESIGN.md](DESIGN.md), and [docs/CHECKPOINTS.md](docs/CHECKPOINTS.md).

The section-by-section delivery map is [docs/DELIVERY_STATUS.md](docs/DELIVERY_STATUS.md). User-facing [privacy](web/privacy.html) and [virtual stake terms](web/terms.html) pages are linked in the app.
