# Gritfit on Android

## Install and try your first session

1. Copy only the signed `dist/gritfit.apk` to your ARM Android 9 or newer phone. Open it in Files. If Android asks, allow that file manager to install this package, then turn the permission back off. An older debug build may have a different signature. Export anything you need before removing it. A server profile and a standalone profile are separate.
2. Enter a name, choose Bumi, Pip or Nori, and select an English voice and delivery. Choose the activity, write a goal and reason, then pick your days and local start and end times. For a quick test choose today and a window that includes the current time. You can leave the pledge off.
3. Swipe the date strip or tap a day on **Today**. Use the calendar for a larger jump. Take a fresh start photo, do the session, then capture the end. There is no timer. At the gym, frame a dumbbell or barbell. At home, include a clear exercise pose. Outdoors, include your shoes and the path. Respect other people's privacy.
4. **My plan** shows the schedule, reason, pledge and rest controls. **Progress** shows recorded history. **You** controls the coach, speech, light or dark appearance, reduced motion, usage access, reminders and backups.

## What stays local

### Transfer over the same Wi-Fi

The optional laptop helper shares only the signed APK and stops after two hours. Keep the laptop awake and connect both devices to the same Wi-Fi. Install the free QR generator into the laptop environment with `python -m pip install "qrcode[pil]"`, then run `python scripts/share_apk.py --host YOUR_LAPTOP_WIFI_IPV4`. Scan `dist/gritfit-download-qr.png` on the phone. The printed address is an alternative to scanning. The QR changes each time the helper starts. Windows Firewall or guest Wi-Fi isolation may prevent access. This helper does not change firewall settings.

After installation the laptop can be turned off. A SIM is needed only for the optional SMS agreement. Choose a working default SMS SIM in Android settings if you have two, confirm its included SMS allowance and ask the friend to check their reply costs.

The APK bundles the interface, scheduling rules, coach dialogue, time zones, image labeling, pose detection and equipment classifier. It needs no server login, payment card, API key or laptop. The encrypted workspace uses Android Keystore. A camera check-in uses memory and discards the image. The app keeps assessment outcomes and times. There is no gallery upload. A still photo can suggest activity context but cannot establish effort, duration, identity or whether a picture is being replayed.

The coach is English and rule-based. Tap to talk, then tap to stop. The phone's speech recognizer may require a network connection. Android supplies the available offline speaking voices. Gender is a preference and may fall back to the same voice. Typed chat works when voice services are missing. A proposed change needs confirmation.

Use **You → Backup & privacy** to save a readable JSON file privately. Restoring replaces the phone workspace and requires fresh friend setup. Keep exports away from GitHub and shared drives. Removing the app can remove access to local data.

## Missing a session

- Respond during the chosen period after the scheduled window. Give a private reason, choose a later slot today, move to an available day in the next seven days, skip or take protected rest. Moves retain the original session identity and are limited by your plan.
- An uncertain image remains unverified. You can retry during review. The first uncertain assessment opens a 24-hour review window. An unresolved review does not produce an automatic missed-session charge or friend alert.
- A confirmed skip or an unanswered missed session uses the weekly or monthly allowance. Two consecutive actual misses can prompt the coach. Optional complete usage information may help discuss timing. App use cannot establish what someone was doing or why.
- Protected rest excludes the chosen sessions from accountability. No health detail is sent. Reminder jobs are periodic and Android may delay them. Enable notifications and reminders in the phone controls.

## Optional agreement by SMS

Enter your friend's number with country code and agree on the amount, allowance and period. Use **My plan → Review alert status** for SIM setup and the invitation. Enable SMS only with included texts on the chosen SIM. Confirm your friend's reply costs separately. The app requests permission to send and receive new SMS. It does not request SMS history. Your friend needs no app.

Your friend replies with the exact JOIN command shown in the invitation. Once accepted, exceeding the allowance can send a missed-session summary. Money stays between you and your friend. Request closure in the app and ask the same friend to reply with the CLOSE command. Codes expire after 72 hours. Delivery depends on the SIM, permissions, carrier and background execution. Uninstalling or resetting cannot confirm closure or reliably notify a friend.

## Rebuild and verify

Use JDK 17, Gradle 8.11.1, Node 22, Python 3.11, Android SDK platform 36 and build tools 35.0.0. Set `ANDROID_HOME` and make Java, Gradle and Python available on PATH. The host signing tool needs the project's Python dependencies. Run from the project root.

```powershell
npm ci --prefix scripts/android-ui
node --test tests/test_web_v4.mjs
python -m unittest discover -s tests
gradle -p android :app:assembleRelease :app:testDebugUnitTest
python scripts/verify_android_bundle.py android/app/build/outputs/apk/release/app-release-unsigned.apk
python scripts/sign_apk.py android/app/build/outputs/apk/release/app-release-unsigned.apk --signer "$env:ANDROID_HOME/build-tools/35.0.0/lib/apksigner.jar"
python scripts/verify_android_bundle.py dist/gritfit.apk
```

Use a fresh x86_64 API 28 emulator for `gradle -p android :app:connectedDebugAndroidTest -PgritfitEmulator=true`. The UI smoke test creates a disposable profile only on a fresh emulator. Tests do not send carrier SMS. Check camera accuracy, voice availability, delivery and lock-screen reminders on the target phone before distributing widely.

The build downloads a checksum-pinned [EfficientNet-Lite0 model](https://ai.google.dev/edge/mediapipe/solutions/vision/image_classifier) for equipment labels. The app loads it through [bundled ML Kit image labeling](https://developers.google.com/ml-kit/vision/image-labeling/custom-models/android). No model download is needed on the phone.

On Windows the release identity is in `%LOCALAPPDATA%\Gritfit\signing`, outside the checkout. Back it up privately. Losing it prevents compatible signed updates. Never share the signing directory, password, local database or exported user data.

## Verification for 0.4.0

The local run passed 295 Python tests, 5 interface tests, 28 Android unit tests and 4 Android 9 emulator tests. The emulator ran the x86_64 debug build. Checks covered setup, navigation, a coach conversation, dark mode, reading the encrypted workspace, handling damaged data, and rejecting a blank image with the bundled models.

The signed ARM release passed separate checks for its signature, Android 9 minimum version, both ARM runtimes, offline models and packaged interface. No carrier SMS was sent. Real workout recognition, speech services, background reminders and two-way SMS still need a physical phone trial. Start with the pledge disabled and arrange a test with a consenting friend before enabling it.
