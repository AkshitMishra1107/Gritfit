# Iteration 012 — living coach and connected recovery

This local checkpoint follows the owner's latest request: replace the Today marketing banner with a quiet gym or outdoor scene, keep the named Coach launcher, and open the existing full conversation when the scene is tapped. GitHub publication remains deferred to the owner.

## What changed

- Today retains its date strip and primary planned-session action. The coach scene sits below the plan, followed by personal activities and the month graph. Repeated explanatory banner text and the redundant coach link in the primary session card were removed.
- Bumi has an eight-frame walking study using a new local transparent sprite. Gym/home activities use a gym backdrop; walking/running use an outdoor path. Original character assets remain available. Pip and Nori retain their existing pose assets; they do not yet have this new walk cycle.
- The scene is a named accessible button that opens the same expanded coach interface, session context, conversation and draft. The top Coach button remains accessible on all four tabs.
- A first-routine hint says “Tap your coach to talk.” A persisted preference prevents reintroducing it on later visits. It is not permanent banner copy.
- Walking pauses offscreen, in the background and while a sheet is open. System or app reduced motion shows the neutral character instead. It never counts as user activity. A browser rendering check exposed and fixed a specificity bug which otherwise showed the walk sprite over the neutral character under system reduced motion.
- Audio-wave motion still follows native microphone/playback level events. The illustration does not imply that unavailable voice is playing.
- The backend and UI now include safe foreground recovery check-ins, deliberate additional personal logs and fresh-evidence pledged comebacks. Check-ins wait ten minutes, preserve editing/conversation safety and cannot themselves create a financial miss. A comeback keeps the original miss and consequence.

## Verification receipts

| Check | Observed result | Boundary |
| --- | --- | --- |
| Complete Python suite | 411 tests passed, `.tools/iteration-012-python-final.log` | Engine checks, not phone hardware acceptance |
| UI source behavior | 17 groups passed after this scene change; JS syntax passed | Node VM checks, not browser rendering |
| Actual browser scene | Scene button opened expanded “Your coach”; Close returned to Today | Disposable example records; no real provider or SMS |
| Reduced-motion rendering | System reduced motion was active; walk sprite computed `display:none`, `animation:none` | Normal-motion smoothness still needs visual handset review |
| Native checks before latest diagnostic adjustment | 59 JVM tests passed; Android instrumentation sources compiled | No new physical-phone acceptance |
| Latest managed native compilation | Started after making live STT diagnostics use the managed transport | Record the actual completion separately |

The instrumented live diagnostic now chooses the same managed/direct transport as the build and uses the appropriate private device credential. Its STT call no longer assumes a personal provider key in a managed build. The disposable-emulator launcher no longer requests `-no-audio`; this removes a test-environment limitation without claiming it explains the earlier TTS failure.

## Private service state

The free Worker is deployed at `https://gritfit-coach-proxy.akshitmishra117.workers.dev`. The last code deployment receipt before the latest secret configuration was version `054614aa-e253-4524-9dd8-f1fe21bbbfb1`. Preview URLs and observability are disabled. A fresh `INSTALL_IP_HASH_SECRET` was saved directly through Cloudflare as an encrypted secret without being written to the repository or emitted in chat.

`GNANI_API_KEY` is not yet installed. The correct Gnani account is `akshitmishra117@gmail.com`; its prepared key form requests STT/TTS/LLM. The final credential-creation step needs the owner's browser takeover. The one-time value must move privately from that page into the already authorized Cloudflare secret, never into chat, command arguments, source or the APK.

`FREE_ALLOCATION_CONFIRMED` remains false until the provider secret is installed. A fresh read of this account's Billing page showed **4,998 credits left**, **₹0 from purchases**, and **no billing history**. No Add Credits or purchase action was taken. This establishes the currently available free allocation; credits are finite. No card, paid upgrade or paid fallback is authorized.

## Remaining release gates

1. Complete the private Gnani secret setup and verify the free allocation.
2. Run a bounded live managed chat → speech → transcription diagnostic, resolve the earlier speech failure from actual stage diagnostics, and check interrupt/cancel behavior.
3. Build and sign the updated managed Android 9 package; verify packaged assets, models, source, version, public relay origin and signature. Old `0.9.1` artifacts are not this release.
4. Owner tests real voice quality, fresh camera context, two-way SIM SMS and Huawei background behavior. The laptop is not a runtime requirement after the service is configured.

This checkpoint is not a claim that all handset journeys or production readiness have passed. The detailed feature matrix is in `iteration-010-feature-status.md`; the connected product decisions remain in `iteration-011-connected-coach-release.md` and the confirmed product specification.
