# Gritfit

Gritfit is a recovery-first fitness commitment app. It helps someone set a routine, plan sessions, see their follow-through, and recover after a missed session without treating a streak as the goal.

## What is built

- Responsive web app with local accounts, a clearly isolated demo, onboarding, commitments, schedules, timed sessions, an in-app recovery coach, activity history, settings, data export, and account deletion.
- FastAPI and SQLite backend with persistent state, per-account isolation, CSRF protection, request limits, a transactional event ledger, and a server-side recovery rules engine.
- Private voice recording and replay; an optional, consent-gated Gnani voice workflow with a spoken ownership challenge and audio normalization.
- Guarded provider adapters and durable outbox for Gnani, Pine Labs sandbox, Meta WhatsApp Cloud, and Twilio. Signed/deduplicated WhatsApp and Twilio callbacks, delivery-attempt receipts, and provider reconciliation are implemented. External effects are off by default.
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

## Android companion

The native Android app source is in `android/`. It pairs to a Gritfit account and can collect app-usage totals and Health Connect exercise sessions only after the user grants those permissions. The Android project builds a debug APK and runs its JVM unit tests in GitHub Actions. Download the `gritfit-android-debug` artifact from a successful workflow run, or build locally with JDK 17, Android SDK 36, and Gradle 8.11.1:

```sh
gradle -p android :app:assembleDebug :app:testDebugUnitTest --no-daemon
```

Install the APK on an Android device, open **Connections** in Gritfit, pair it, and follow the companion's permission prompts. The Android app reports app usage in aggregate; Android does not identify time spent in Reels versus the rest of Instagram or Shorts versus the rest of YouTube. Device reports are labelled as un-attested evidence. A recorded workout and app-usage total do not prove that a person performed a particular exercise.

## Integrations and cost boundary

All external providers are disabled by default (`GRITFIT_ENABLE_EXTERNAL=false`). The core local experience and deterministic coach stay usable with that setting. The provider modules contain the request/response, idempotency, webhook, consent, and reconciliation paths; having the code does not mean an external service is connected or verified. The Connections screen reports configuration status.

To configure a provider, first create and approve the relevant provider account, use its test/sandbox environment, put credentials in a private local `.env` copied from `.env.example`, and then explicitly enable external effects. Never put a credential in GitHub. Keep a phone number in the test-recipient allowlist. Gnani voice processing requires the person's voice and separate confirmation to send that recording; FFmpeg is needed to convert browser WebM audio for Gnani. Pine Labs is sandbox-only and reconciles order state by reference; there is no signed Pine Labs status webhook in this version. Twilio reminders play prepared audio and use speech Gather callbacks; calls are not recorded and phone audio is not sent to Gnani. WhatsApp needs approved templates and a verified callback. Twilio can incur charges outside a test account. Ollama runs on the same computer when installed; Claude requires an Anthropic key and may incur API charges.

Some provider access, phone numbers, payment sandboxes, approvals, hosting, and model usage may not be free. None is required for the local demonstration. Do not enable real calling or payment collection from this build. A public installation also needs HTTPS, a persistent private database and audio store, protected secrets, operational monitoring, and a deployment security review.

## Configuration

```powershell
Copy-Item .env.example .env
```

For ordinary local use, there is no need to change the example values. `.env` and the local database are ignored by Git. `GRITFIT_PUBLIC_URL` is only needed for callbacks from a provider to a reachable HTTPS deployment. Optional provider fields and their switches are listed with comments in [.env.example](.env.example).

## Verification

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
node --check web/app.js
python -m compileall -q backend run.py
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

The local app, demo scenarios, provider adapter code, Android source, and automated checks are implemented. External accounts and live provider callbacks have not been configured in this workspace, so no live third-party delivery or payment has been verified. The default build stores user data locally. This is a runnable prototype and integration foundation, not a claim of verified clinical or exercise evidence, live provider approval, or production hosting.

The build plan, design notes, and checkpoint history are in [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md), [DESIGN.md](DESIGN.md), and [docs/CHECKPOINTS.md](docs/CHECKPOINTS.md).
