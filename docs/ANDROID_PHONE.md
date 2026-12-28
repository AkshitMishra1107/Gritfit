# Gritfit on Android

The current signed candidate is **0.10.0**, code 11. Use [the current installation guide](android-install-and-test.md) and [verified release record](planning/iteration-014-managed-release.md). The managed build has working contextual Gnani replies, natural speech playback and synthetic transcription verified on Android 9; it needs no provider key on the phone. Older personal-key/server-mode instructions below apply only to those optional modes. Real microphone, camera, SIM SMS and Huawei background acceptance remain the owner's phone trial.

## Install and try your first session

1. Copy only the signed `dist/gritfit.apk` to your ARM Android 9 or newer phone. Open it in Files. If Android asks, allow that file manager to install this package, then turn the permission back off. An older debug build may have a different signature. Export anything you need before removing it. A server profile and a standalone profile are separate.
2. Enter your name without signup. In **My plan**, add a scheduled or flexible routine. You can review an editable suggestion from a short English description or use the form. Choose the activity, goal, reason, days and local times. Create separate routines for different activities. Leave the pledge off for the first trial.
3. Swipe the curved date strip or tap a day on **Today**. Use the calendar for a larger jump. Personal activities offer **Done** and **Undo**. Photo-based pledged sessions use fresh in-app start and end photos. There is no compulsory timer. At the gym, frame equipment without including other people. At home, include a clear exercise pose. Outdoors, include your shoes and the path.
4. **My plan** contains visible routine and schedule editors, agreement details and protected rest. Preview a one-session or repeating schedule change before applying it. Existing history and accepted obligations are preserved. **Progress** shows one cell per actual day of the selected month with routine and pledge filters. **You** controls the coach, Gnani setup and voice previews, device voice selection, appearance, reduced motion, usage access, reminders and backups.

## What stays local

### Copy by USB to the Huawei P20 Lite

Connect the phone with a data-capable USB cable, unlock it and choose File transfer on the phone. Copy `dist/gritfit-0.10.0.apk` into its Download folder using Windows File Explorer. Open the APK from the phone's Files app. USB debugging is not needed for this method. Keep an existing signed installation and install this as an update when Android offers that option. If Android reports a signature conflict, export the old app's records before considering removal.

For the first trial, set up a personal activity, use Done and Undo, edit its schedule, and preview an actual available voice in You. Then test a camera check-in and a test reminder. A SIM is only needed when testing SMS with a consenting recipient. There is no server to keep running after copying the APK.

On Huawei, if a reminder works with the app open but arrives late after locking the phone, review **App launch** in Settings or Phone Manager. Manage Gritfit manually and check its Auto-launch, Secondary launch and Run in background switches. Test again with the screen locked. Names can vary by EMUI version. These controls follow [Huawei's background-protection guidance](https://consumer.huawei.com/en/support/content/en-us15850065/); they do not guarantee delivery.

### Transfer over the same Wi-Fi

The optional laptop helper shares only the signed APK and stops after two hours. Keep the laptop awake and connect both devices to the same Wi-Fi. Install the free QR generator into the laptop environment with `python -m pip install "qrcode[pil]"`, then run `python scripts/share_apk.py --host YOUR_LAPTOP_WIFI_IPV4`. Scan `dist/gritfit-download-qr.png` on the phone. The printed address is an alternative to scanning. The QR changes each time the helper starts. Windows Firewall or guest Wi-Fi isolation may prevent access. This helper does not change firewall settings.

After installation the laptop can be turned off. A SIM is needed only for the optional SMS agreement. Choose a working default SMS SIM in Android settings if you have two, confirm its included SMS allowance and ask the friend to check their reply costs.

The APK bundles the interface, scheduling rules, offline coach replies, time zones, image labeling, pose detection and equipment classifier. Essential local features need no server login, payment card, API key or laptop. Optional contextual Gnani AI and natural voice need internet and available free credits; the current managed APK needs no personal key on the phone. The encrypted workspace uses Android Keystore. A camera check-in uses memory and discards the image. The app keeps assessment outcomes and times. There is no gallery upload. A still photo can suggest activity context but cannot establish effort, duration, identity or whether a picture is being replayed.

The coach uses English. Its small conversation panel expands without losing its context or transcript. With Gnani enabled, tap to talk and tap to finish: Prisma transcribes the recording, Evon answers using relevant plan context, and Timbre speaks the reply. The character moves with actual playback levels. Closing the conversation or pressing Stop cancels the turn. A proposed plan change needs confirmation. Offline replies and device speech remain explicitly labelled fallbacks.

### Set up the natural Gnani coach

For the current managed APK, tap Coach, review the privacy choices and tap **Activate**. Optionally allow cloud tap-to-talk and microphone access. Choose warm/energetic and male/female independently of the character. No provider key or account login is required on the phone. The managed limit is ten shared chat/speech/transcription requests per phone per UTC day, with additional service limits and finite free credits. Actual chat, native playback and synthetic transcription passed; test the physical microphone and voice quality on the Huawei.

The following numbered instructions apply only to an optional personal-key build, not the managed release:

1. In your Gnani account, check that free credits remain and paid billing/top-up is disabled. The free allocation is finite. Gritfit does not buy credits or enable billing.
2. Use a private personal key with STT, TTS and LLM access. Do not send the key in chat or put it in GitHub.
3. On the phone, open **You → Gnani settings**. Enter the key directly in the native settings screen. Confirm the cloud-context choice and, if wanted, cloud microphone transcription. The key is encrypted on that phone and is excluded from backups and the APK.
4. Keep the daily request cap low for testing. The default is 60 shared requests per day; a spoken conversation turn can consume three. Additional text, speech and recording limits apply. These are local limits, not a live account-balance check. Authentication, payment or quota errors disable cloud access until you explicitly reconnect.
5. Choose warm or energetic speech and male or female voice independently of Bumi, Pip or Nori. Preview Shlok, Poorvi, Trupti or Pranav. Illness and protected rest select a warm reply. With no Gnani key, preview/select an installed device voice instead; available voices depend on the phone.

Start with typed questions, then tap-to-talk. For example: “What is my next session?”, followed by “I am unwell today.” Check that the reply uses your actual plan, offers rest kindly, and requests confirmation before applying a change. Stop a reply halfway, close and reopen the conversation, and verify there is no delayed speech. No Gemini or AWS key is needed for this integration. See [iteration 009](planning/iteration-009-gnani-coach.md) for the privacy boundary and verification record.

Use **You → Backup & privacy** to save a readable JSON file privately. Restoring replaces the phone workspace and requires fresh friend setup. Keep exports away from GitHub and shared drives. Removing the app can remove access to local data.

## Missing a session

- Respond during the chosen period after the scheduled window. Give a private reason, choose a later slot today, move to an available day in the next seven days, skip or take protected rest. Moves retain the original session identity and are limited by your plan.
- An uncertain image remains unverified. You can retry during review. The first uncertain assessment opens a 24-hour review window. An unresolved review does not produce an automatic missed-session charge or friend alert.
- A confirmed skip or an unanswered missed session uses the weekly or monthly allowance. Two consecutive actual misses can prompt the coach. Optional complete usage information may help discuss timing. App use cannot establish what someone was doing or why.
- Protected rest excludes the chosen sessions from accountability. There is no illness quota and no automatic rest-count message to the friend. Reminders use device scheduling with a background fallback, quiet hours and permission checks. Android may still delay them. Use **You → Send a test reminder** and review the phone's reminder settings.

## Optional agreement by SMS

Enter your friend's number with country code and agree on the amount, allowance and period. Use **My plan → Review alert status** for SIM setup and the invitation. Enable SMS only with included texts on the chosen SIM. Confirm your friend's reply costs separately. The app requests permission to send and receive new SMS. It does not request SMS history. Your friend needs no app.

Your friend replies with the exact JOIN command shown in the invitation. The full terms may require up to six SMS parts, shown before enabling sending. Choose shared or separate allowances, a weekly or monthly period, and the amount for each additional eligible miss. For example, four eligible misses with an allowance of two and ₹500 per additional miss adds ₹1,000.

Each financial alert is held for five minutes with a cancellation control. Cancelling an unsent message does not correct a session outcome. Correct the outcome separately if it is wrong. Unknown delivery is not automatically retried. Optional positive summaries require agreement consent. A gym that prohibits photos can use friend attestation only if this fallback was agreed in advance. It is labelled separately from photo assessment.

Money stays between you and your friend. An optional UPI address and **Settle up** open a payment app after confirmation. Returning from that app is not bank verification. Any external payment record is self-reported. Request closure in Gritfit and ask the same friend to reply with the CLOSE command. The friend can opt out using the invitation's STOP command. Codes expire after 72 hours. Delivery depends on the SIM, permissions, carrier and background execution. Uninstalling or resetting cannot confirm closure or reliably notify a friend.

## Rebuild and verify

Use JDK 17, Gradle 8.11.1, Node 22, Python 3.11, Android SDK platform 36 and build tools 35.0.0. Set `ANDROID_HOME` and make Java, Gradle and Python available on PATH. The host signing tool needs the project's Python dependencies. Run from the project root.

```powershell
npm ci --prefix scripts/android-ui
node --test tests/test_web_v4.mjs
python -m unittest discover -s tests
gradle -p android :app:assembleRelease :app:testDebugUnitTest -PgritfitCoachProxyUrl=https://gritfit-coach-proxy.akshitmishra117.workers.dev
python scripts/verify_android_bundle.py android/app/build/outputs/apk/release/app-release-unsigned.apk --coach-origin https://gritfit-coach-proxy.akshitmishra117.workers.dev
# On the publisher's Windows laptop, preserve the existing release certificate:
.\scripts\package_android_release.ps1
```

Use a disposable x86_64 API 28 emulator with `-PgritfitEmulator=true` for instrumentation. Select tests appropriate to the build: personal-key fixture tests and managed activation have different setup contracts. Live tests require explicit opt-in and existing native consent; do not run them as unattended CI. The current UI smoke test preserves/restores pre-existing encrypted workspace files and requires cloud/background/SMS delivery disabled. Tests do not send carrier SMS. Check camera accuracy, microphone/voice, delivery and lock-screen reminders on the target phone before distributing widely.

The build downloads a checksum-pinned [EfficientNet-Lite0 model](https://ai.google.dev/edge/mediapipe/solutions/vision/image_classifier) for equipment labels. The app loads it through [bundled ML Kit image labeling](https://developers.google.com/ml-kit/vision/image-labeling/custom-models/android). No model download is needed on the phone.

On Windows the release identity is in `%LOCALAPPDATA%\Gritfit\signing`, outside the checkout. Back it up privately. Losing it prevents compatible signed updates. Never share the signing directory, password, local database or exported user data.

## Historical verification for 0.9.0

The rules run passed 372 Python tests. The native JVM suite passed 45 tests. All eight Android 9 emulator tests passed, including encrypted Gnani settings, persistent usage reservations, quota disabling and the packaged coach-cancellation regression. No tests were skipped. Live Evon chat and Timbre voice-generation requests with the authorised test key returned HTTP 200; the latter returned playable WAV audio.

A live Prisma transcription has not yet been verified: the browser upload stalled, while the separate command-line smoke could not resolve the provider host in this execution environment. Real microphone input, natural voice quality, Huawei background reminders, camera relevance and two-way multipart SMS remain phone acceptance checks. No carrier SMS or payment was sent during these desktop checks. A later browser-only interaction rerun was blocked by Windows resource pressure; packaged Android UI checks passed instead.

The signed package is `dist/gritfit-0.9.0.apk`, also copied to `dist/gritfit.apk`. It identifies itself as version 0.9.0, code 9, requires Android API 28 or newer, targets API 35 and includes ARM64 and ARMv7 runtimes. The existing publisher identity signed it successfully; signature, current packaged source hashes, three coach assets, local rules, time zones and all offline models passed verification. The testing key is not included; enter a replacement personal key in encrypted native settings.

SHA-256: `ad040c4a87260f3e1eb9b0e60492e2180adedad5f2a3fc3768203a3c40165802`. Version 0.8.0 remains preserved locally. Checkpoints are saved locally; no GitHub push was performed.

## Historical verification for 0.8.0

The final rules run passed 348 Python tests. The native run passed 35 JVM tests and all seven Android 9 emulator tests with no skipped tests. An additional packaged-UI run passed the regression that holds a coach reply, closes the conversation with Android Back and confirms that no delayed speech starts.

Sixteen browser interaction checks passed with no JavaScript errors, including fresh setup, editable description drafts, mixed routines, two same-day slots, preview/apply, Done/Undo, exact month dates, notification routing, retained coach context, audio-level states, reduced motion, dark appearance and 360-pixel layout. A later browser rerun was blocked because Windows could not start Chrome or Brave under resource pressure. The final delayed-reply fix was therefore verified in the actual packaged Android UI instead.

The signed APK is `dist/gritfit-0.8.0.apk`, also copied to `dist/gritfit.apk`. It identifies itself as version 0.8.0, code 8, requires Android API 28 or newer and contains ARM64 and ARMv7 runtimes. Its signature and packaged source hashes, coaches, local rules, timezone data and offline models passed inspection. The previous APK is preserved locally as `dist/gritfit-before-008.apk`. Publisher credentials remain outside the repository.

The local tests made no carrier SMS send or payment. Actual camera accuracy, voice quality, microphone recognition, Huawei background behaviour and two-way multipart SMS remain physical-phone acceptance checks. The Gnani auditions are separate local review files, not the APK's live speaking engine. See [the complete build review](planning/iteration-008-build-review.md) for implemented behaviour and remaining gaps.

## Historical verification for 0.4.0

The local run passed 295 Python tests, 5 interface tests, 28 Android unit tests and 4 Android 9 emulator tests. The emulator ran the x86_64 debug build. Checks covered setup, navigation, a coach conversation, dark mode, reading the encrypted workspace, handling damaged data, and rejecting a blank image with the bundled models.

The signed ARM release passed separate checks for its signature, Android 9 minimum version, both ARM runtimes, offline models and packaged interface. No carrier SMS was sent. Real workout recognition, speech services, background reminders and two-way SMS still need a physical phone trial. Start with the pledge disabled and arrange a test with a consenting friend before enabling it.
