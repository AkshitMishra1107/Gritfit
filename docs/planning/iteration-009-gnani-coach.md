# Iteration 009 — conversational Gnani coach

This iteration adds the requested live assistant to the connected Android app. Edition 008's routines, schedule editing, camera evidence, recovery/rest, agreements, month graph, backups and SMS remain in scope. The primary phone target is the owner's Huawei P20 Lite running Android 9. UI refinement is deferred until functional phone testing, as requested.

## Complete voice loop

With explicit setup, the app records a tap-to-talk question, submits it to Gnani Prisma v3.0, sends the resulting question and relevant local plan context to Evon v3.5, then speaks the reply using Timbre v2.5. Typed questions use the same assistant. The cloud recorder operates independently of the installed Android recognition service and is capped at 25 seconds. Cancel discards a recording, while tapping to finish submits it. Temporary recording and playback buffers are kept in memory and cleared after use.

The assistant receives bounded conversation history and relevant routine/session status, local times, aggregate progress, accepted agreement rules and current protected-rest context. It can answer ordinary questions and follow-up questions using that context. Saved private motivation, friend contact/payment details, SMS contents, photos and unrelated app-usage data are excluded from automatic cloud context. A motivation explicitly typed into a question can be shared with that question. Prior offline replies quoting saved motivation are redacted before later cloud turns.

Replies can propose protected rest, moving a session or opening its weekly editor. The local engine validates identifiers, scope, dates and accepted rules. The user confirms a proposed change before it applies. Generated text does not complete a photo-based workout or independently change a financial agreement or send an SMS. Existing agreement rules remain authoritative.

## Natural speech and interruption

Character and voice remain independent. Voice mappings are Shlok for warm male, Poorvi for warm female, Trupti for energetic female and Pranav for energetic male. Illness, feeling low, exhaustion and current protected rest select a warm reply even when the ordinary preference is energetic. Replay retains the reply's style. Spoken numbers and times use the existing natural-value formatting.

The interface distinguishes thinking, preparing speech, speaking and listening. PCM playback position supplies actual audio levels for the character poses. Stop, Close, backgrounding and a new turn cancel the corresponding request. Stale provider replies are rejected and never replace the current conversation. A cancellation returns a completed bridge response rather than leaving the interface waiting for a timeout.

Optional spoken reminders can use the configured Gnani voice under the existing notification, unlocked-screen, quiet-hours and Do Not Disturb checks. Device speech remains available as an explicitly identified fallback. Offline replies carry an Offline label; they are not presented as successful Gnani replies.

## Private setup and cost boundary

Open You → Gnani settings. Enter a personal API key in the native screen, confirm the relevant context/recording choices and confirm that the account has free credits and paid billing/top-up disabled. The key is encrypted using Android Keystore. It is absent from WebView messages, source, APK assets, workspace backups and Git. Restore/reset clears the credential and consent. Local usage reservations survive disable/reconnect to avoid resetting caps accidentally.

Gnani's [official billing documentation](https://docs.gnani.ai/resources/limits-and-billing) describes 5,000 starting credits and usage prices. These are finite credits, not unlimited free cloud inference. The app does not purchase credits, enable billing, add a card or switch to a paid provider. It has request, text, output-token, recording and speech limits. An authentication, payment or quota response disables cloud access until an explicit reconnect. Requests are not automatically retried. Local counters cannot verify the authoritative account balance or prevent charges caused by a separately enabled provider billing plan, so account settings still matter.

The default local ceiling is 60 requests daily, shared across chat, synthesis and recognition, configurable from 1 to 120. Each complete spoken turn can use three requests. Additional limits are displayed in native settings. The fixed official HTTPS host is allowlisted, redirects are rejected and responses are bounded. No shared private account key is embedded into a distributable APK.

## Verification record

The full Python run passed 372 tests, including native-only coach lifecycle, redaction, stale/cancelled replies, confirmation guards, current versus expired rest context and warm-voice selection. Android debug and release compilation succeeded. All 45 native JVM tests and all eight Android 9 emulator tests passed without skips. The runtime checks include encrypted credential storage, reservation persistence, quota blocking and cancelling an outstanding coach bridge request. Final signed package details are recorded in the Android guide.

A Gritfit key with STT/TTS/LLM scopes was created after owner authorisation. Live Evon and Timbre API requests using that key each returned HTTP 200. Evon returned an appropriate protected-rest response, and Timbre returned playable WAV content. This verifies the account and those endpoints, not a complete physical-phone voice loop. The separate command-line end-to-end smoke could not reach the provider because the local execution environment failed DNS resolution. The browser transcription-upload operation also failed at the automation layer. A live Prisma transcription result has therefore not been claimed.

An automatic approval review rejected writing the key into a plaintext project file. No such file was saved. Subsequent tests kept the key in memory and the authorised provider interface. A documentation form unexpectedly included the test key in a tool trace, so that testing credential must be revoked/replaced before phone use. Do not copy it into a public document or commit it. The new phone credential should be entered directly into the native encrypted settings.

No real carrier SMS or payment was sent. The physical acceptance trial still needs microphone recognition, voice quality, background reminders, camera relevance and a consenting friend's two-way SMS replies. These remaining device checks are part of the agreed phone trial, not evidence supplied by desktop unit tests.

## Saved release

The signed `dist/gritfit-0.9.0.apk` is version code 9, minimum Android API 28, target API 35, with ARM64 and ARMv7 runtimes. It retains the existing publisher identity and passed signature and bundled-content verification. Its SHA-256 is `ad040c4a87260f3e1eb9b0e60492e2180adedad5f2a3fc3768203a3c40165802`. The convenience copy is `dist/gritfit.apk`; version 0.8.0 remains available locally. No provider key is embedded and no GitHub push was made.
