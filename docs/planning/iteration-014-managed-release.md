# Iteration 014 — managed voice and signed phone release

This record supersedes the pending voice/setup statements in iterations 011–012. It does not turn desktop checks into physical Huawei acceptance. The product scope remains the confirmed Android specification and the detailed feature matrix.

## Private free service

The Gnani key created by the owner was transferred directly from its one-time popup into Cloudflare's encrypted `GNANI_API_KEY` secret. The separate `INSTALL_IP_HASH_SECRET` is also encrypted. Neither value entered source, chat, command arguments, a transfer file, the APK or Git. The phone embeds only the public origin `https://gritfit-coach-proxy.akshitmishra117.workers.dev` and stores its anonymous activation token encrypted on-device.

The account review showed 4,998 available credits, ₹0 in purchases and no billing history before these bounded tests. No card, top-up, paid upgrade or alternate paid provider was added. Credits remain finite; app reservations cannot measure the provider balance. Workers/SQLite Durable Objects remain on the free configuration. Health reports `configured:true`, `blocked:""` after private setup.

The code deployment with the corrected fetch binding is `2be89da7-6cac-45dc-974e-89d8260663eb`; a subsequent dashboard deployment reapplied the free-allocation flag as literal text `true`. The source configuration intentionally defaults that flag to `false`. Future code deployments must explicitly review/re-enable the free allocation; do not treat `--keep-vars` as overriding a conflicting value declared in the configuration file.

## Defects resolved

1. **Android static playback:** a newly created `MODE_STATIC` AudioTrack starts without data. Checking `STATE_INITIALIZED` before its first write short-circuited the write. Playback now rejects an uninitialized track, writes PCM, then verifies the write and initialized state before playing. Two real AudioTrack regressions verify completion, measured levels, buffer wiping and immediate idempotent Stop.
2. **Cloudflare fetch receiver:** storing native `fetch` as an instance property caused a Worker-specific illegal invocation which ordinary Node mocks did not catch. The relay now binds the function to `globalThis`. A production-default-fetch regression enforces that receiver without using the network. [Cloudflare's documented runtime difference](https://developers.cloudflare.com/workers/observability/errors/#illegal-invocation-errors).
3. **Honest per-phone cap:** managed settings, activation copy and local validation now agree on ten requests per phone per UTC day. The service still enforces all existing shared, per-device, text, output-token and audio ceilings; no allowance was reset to make a test pass.
4. **Bounded diagnostics:** coach failures expose only a fixed processing stage, HTTP status and whitelisted relay error enum. Provider bodies, credentials and user content are not diagnostics. The live test accepts managed activation rather than silently requiring a personal-key-only flag; failed diagnostics can retain the same encrypted token for explicit investigation without another enrollment or a counter reset. Successful testing removes test activation.

## Verification

| Check | Actual result | Scope |
| --- | --- | --- |
| Full Python engine suite | 411 passed | Latest engine source, including connected recovery, extra personal logs and check-ins |
| UI source behavior | 17 groups passed | Node VM contracts; not a hardware rendering test |
| Managed native JVM checks | 59 passed; zero failures/errors/skips | Managed URL build; latest diagnostic build successful |
| Relay mock/runtime-semantics suite | 24 passed | Includes global fetch receiver regression, caps, privacy and WAV rules; no provider calls |
| Actual Android 9 static playback | 2 passed | Real AudioTrack start/end/levels/wipe/Stop with synthetic near-silent PCM |
| Native managed activation | Succeeded through native consent UI | No provider key entered on emulator; local usage retained |
| Real managed contextual chat → TTS → STT | Passed in 23.251 seconds | Exactly three local reservations, real Gnani reply, native playback completed, nonempty transcription of synthetic speech |
| Confirmation and external-effect guard | Passed in same live test | Advice did not change activities without confirmation; no SMS, ledger, agreement or payment generated |

The first managed live attempt failed before speech and used one conservative local reservation. It was preserved. The final successful test used the corrected relay and existing free allocation. The final receipt is `.tools/iteration-014-managed-live.log`; it contains fixed statuses and assertions, not provider content or secrets. Earlier failed receipts remain available locally. Playback receipts are in `.tools/iteration-013-playback-runtime.log`.

## Package and owner acceptance

The phone candidate is version 0.10.0, code 11, Android 9+, with ARM64 and ARMv7 offline runtimes. The signing/verification step must record its actual artifact hash below after completion. `scripts/package_android_release.ps1` checks version, architectures, current web assets, required offline models/runtime, absence of live-test content/provider keys, the public managed origin and the APK signature using the existing private publisher identity.

Package receipt: **pending final build/signature verification**.

The owner still needs to test the real microphone/transcript quality, voice preference and pronunciation, camera relevance/temporary evidence, consenting two-way SIM SMS and Huawei background/battery behavior. Synthetic STT proves the real endpoint and native format; it is not a microphone recording test. Photo context cannot prove effort or defeat all cheating. Carrier delivery, exact reminder visibility and uninstall-triggered messages cannot be guaranteed by a desktop test.

See [installation and phone acceptance instructions](../android-install-and-test.md). No laptop server, provider key, Gnani login or Cloudflare login is needed on the phone. Internet is needed for cloud AI/natural voice/transcription; a SIM is needed only for SMS. Privacy choices and Android permissions remain explicit. Local planning/history remain available offline. GitHub publication is deferred to the owner; these are local checkpoints.
