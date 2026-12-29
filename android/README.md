# Gritfit Android — on-device workspace

The default launcher bundles the interface and the pure Python commitment engine in the APK. No laptop, server address, account signup or paid API is needed for the core workspace. Android 9 (API28) is the minimum. Python3.11 supports both ARM64 and32-bit ARM; emulator builds use `-PgritfitEmulator=true` for x86_64.

## Core and platform boundaries

- The local engine runs through Chaquopy. Android Keystore AES-GCM protects the AtomicFile workspace. Corrupt data or a missing key fails closed rather than silently replacing the workspace.
- WebViewAssetLoader serves bundled assets at `https://appassets.androidplatform.net`. Only that main-frame origin can use the native message bridge. JavaScript cannot claim native evidence privileges, select an arbitrary clock or submit device-only routes.
- Modern WebViews use a main-frame listener. Older Android 9 WebViews use an origin-bound message port for the bundled main page. A compiled APK alone cannot establish physical-phone compatibility.
- Separate server mode is optional and preserves origin checks, HTTPS release restrictions and encrypted pairing credentials. Changing servers clears pairing and cookies.

## Private camera assessment

`camera_assess` opens the app's private CameraX activity. It never invokes a gallery picker or external capture provider. Images are captured into memory, assessed by bundled MLKit image-label/pose models and recycled. No photo is written to gallery, app export, server, logs or a saved photo history. FLAG_SECURE prevents normal screenshots of the live camera view. Interrupted tasks release their in-memory bitmap when analysis terminates.

ActivityEvidencePolicy classifies context as `context_match`, `retry` or `uncertain`. It does not establish exercise effort, honesty, sweat or body changes. The conservative label policy needs genuine-photo validation; some valid activity photos may remain uncertain. Start/end receipt metadata is trusted-host submitted to `/device/photo-assessment`; no photo bytes cross into JavaScript/Python. Start/end photos are assessed independently, so this implementation does not claim cross-image visual comparison or cross-session duplicate detection.

## Voice

English SpeechRecognizer uses the installed Android service and prefers offline recognition, but some providers may require network access. The UI must disclose this before first use. No app-owned paid API key is included. Microphone permission is requested only for explicit talking/recording.

CoachVoice uses an installed offline English TextToSpeech voice. Warm/energetic styles adjust delivery rate/pitch. Android Voice metadata does not reliably expose gender: male/female preference is best effort and the actual voice ID plus `gender_guaranteed:false` is returned. The app must not claim a distinct male/female voice exists when that phone exposes only one. Text remains available if recognition or speech is unavailable. Speech stops on backgrounding.

## Optional friend SMS and acknowledgements

Default disabled. Native SmsSetupActivity explains the SEND_SMS/RECEIVE_SMS permissions, requires the owner to acknowledge an included SIM SMS allowance and then requests Android permission. Carrier-free delivery cannot be guaranteed. This permission flow is for direct APK testing/distribution; Google Play SMS permission policy eligibility has not been established.

Only engine-prepared messages/recipients are used. GET `/device/pledge-alerts` reserves eligible queue events; POST `/device/pledge-alerts/authorize` rechecks rest, consent and cancellation immediately before a send. Multi-part messages are refused. A native persisted attempt marker plus engine leases prevents blind duplicate retries. Unknown is recorded before attempting; real platform sent/delivery callbacks advance the state. No real message is sent during tests without a ready SIM and explicit opt-in.

The signature-permission protected RecipientReplyReceiver observes new SMS only. It immediately ignores everything except exact `GFIT JOIN <6HEX>` or `GFIT CLOSE <6HEX>` commands from the configured recipient. It never reads SMS history or persists/logs unrelated messages. The engine separately verifies one-use code, expiry and agreement version. This is phone-SIM acknowledgement, not a bank settlement or independent tamper-proof identity system.

An app cannot reliably receive its own uninstall broadcast or block Android uninstall. Goal agreement closure and local device/privacy controls remain separate.

## Bridge contract

Requests: `window.GritfitAndroid.postMessage(JSON.stringify({id,action,...}))`. Replies: `{id,ok,result}` or `{id,ok:false,error}`. Origin/main-frame checks are mandatory. The web adapter uses correlated request IDs.

- `api`: local `{path,method,body,binary_base64?,mime?}` -> `{status,body}`; host strips caller-controlled `native` and clock fields.
- `camera_assess`: `{window_id,activity:gym|home|walk|run,phase:start|end}` -> assessment receipt. The native host persists its trusted receipt before replying. Use selected photo context for custom activities.
- `speech_start` / `speech_stop`: permission-based recognition; `gritfit:speech` events have listening/partial/processing/result/stopped/error states and optional text.
- `speak`: `{text,voice_gender:male|female,voice_style:warm|energetic}` -> actual installed voice metadata. `stop_speaking` cancels.
- `sms_setup`: open explicit permission/allowance setup; `sms_process`: process only prepared eligible messages; `status.sms` exposes readiness.
- `status`, `sync`, `permissions`, `notification_permission`, `forget`, `server_settings`, `save_file` preserve the existing boundaries. JSON exports use Android's document picker, max8MB. Photo files cannot be supplied through that picker.

## Background limits and verification

WorkManager runs usage/reminders and opt-in SMS checks at a15-minute best-effort interval. Local workers do not require internet; SMS still needs the carrier. Android can delay/stop work. Health Connect is optional, needs its app/permissions on compatible Android9 phones, and manually entered records are excluded.

See the [phone and build guide](../docs/ANDROID_PHONE.md) for prerequisites, setup, release verification and device testing.
