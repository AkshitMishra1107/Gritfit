# Gritfit for Android

This is the installable Gritfit app, with the full dashboard, account/onboarding flow, session timer, recovery coach, saved-voice recording/replay, activity history, settings, export and demo screens. It displays the existing responsive interface in Android System WebView and adds optional native phone data, notifications, offline system speech and Android document export. No paid SDK, API key or Play Store account is needed to install the debug APK.

The app still needs a reachable Gritfit backend. It does not run the Python server on the phone and does not turn a temporary sharing link into permanent hosting.

## Install and connect

1. Download `gritfit-android-debug` from a successful GitHub Actions Android job, unzip it and transfer `app-debug.apk` to the phone.
2. Open the APK and allow installation from that specific source when Android asks. The minimum OS is Android 9. Health Connect also needs a supported phone/version and an installed provider of exercise records.
3. Start Gritfit on your own computer. Use its HTTPS address, or run the existing free sharing command from the repository for a temporary demo. Keep the computer awake.
4. Open **Gritfit**, paste that server's root address, and choose **Open Gritfit**. Sign in, create an account or explore the isolated demo.
5. For real phone data, use a personal account, enable the relevant sharing consent, then choose **Connections → Connect this Android phone**. The device token is stored encrypted in Android Keystore and is never returned to the web interface.
6. Open **Phone** to grant optional Usage Access/Health Connect permissions, sync exercise sessions, or enable reminders.

HTTPS is needed for browser microphone recording. A debug APK also accepts private Wi-Fi HTTP addresses (for example `http://192.168.1.20:8000`) and emulator `http://10.0.2.2:8000`. The server must listen on the reachable interface, and your firewall must allow the connection. HTTP is unencrypted; browser microphone capture may be unavailable over LAN HTTP, so use HTTPS or upload an existing audio file. The release app allows HTTPS only.

## Native features and limits

- The origin-bound message bridge is injected only for the explicitly selected server. Other sites open in the browser; certificate errors fail closed. There is no unrestricted JavaScript interface.
- Microphone access is granted only to the selected origin after Android permission. Audio upload uses the system picker. JSON export uses Android's document picker rather than broad storage permission.
- App usage reports aggregate a fixed list of distraction apps for exact session windows. Complete coverage requires enough history and observation before the window began. Reels and Shorts cannot be separated from their parent apps.
- Health Connect exercise is synced when you press **Sync**. Manually entered sessions are excluded. Hardware attestation and background Health Connect reading are not implemented.
- Background usage/reminder work uses WorkManager's 15-minute interval. Android battery management, quiet hours, network access and server availability may delay delivery. Reminders are not exact alarms.
- Spoken reminders are optional and use an installed offline Android voice. They are not voice clones or phone calls. If no suitable offline voice is installed, the notification remains available without speech. Silent mode and local 9 PM–8 AM quiet hours are respected.
- Logging out removes local pairing through the web/native connection. Changing servers clears local pairing and web sign-in. Revoke old devices in the original server's **Connections** screen as well.
- The debug APK is for direct installation/testing. Store publication, release signing and real-device verification remain separate steps.

## Build and checks

Use JDK 17, Gradle 8.11.1, Android SDK platform 36 and build tools 35.0.0:

```sh
gradle -p android :app:assembleDebug :app:testDebugUnitTest --no-daemon
```

The existing GitHub Actions workflow performs this build and uploads the APK. Unit tests cover usage coverage, server-origin restrictions, debug-only private HTTP access, safe navigation and reminder policy. A successful build does not establish that microphone capture, notification delivery or Health Connect has been exercised on a physical phone.

## Web/native bridge

`window.GritfitAndroid.postMessage(JSON.stringify({id, action, ...fields}))` is available when Android System WebView supports `WEB_MESSAGE_LISTENER`. Listen using `GritfitAndroid.onmessage = event => { const reply = JSON.parse(event.data); }`. Replies use `{id, ok, result}` or `{id, ok:false, error}`.

Actions: `status`, `pair` (`token`), `sync`, `permissions`, `notification_permission`, `forget`, `server_settings`, `save_file` (`filename`, `mime:"application/json"`, `text`; max 8 MB). Only the main frame at the selected origin can invoke them. Pairing uses the native-selected server address, never an address supplied by JavaScript. No action returns the device token.

Phone reminders use bearer-authenticated `GET /api/device/reminders` and `POST /api/device/reminders/ack` with `{id}`. Notifications are deduplicated locally and acknowledged after posting; the server controls account ownership and reminder eligibility.
