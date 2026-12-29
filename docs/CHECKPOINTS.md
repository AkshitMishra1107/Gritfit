# GitHub checkpoints

Work is on `build/free-local-app`, with changes proposed in [draft pull request #1](https://github.com/AkshitMishra1107/Gritfit/pull/1). The original repository commit and the supplied Build Guide were preserved.

## Standalone Android checkpoints

These saved commits continue the original history; they are not a squashed replacement. Requirements and design snapshots are indexed in [planning](planning/README.md). The latest verified release is **0.10.0**, code 11. Its [release record](planning/iteration-014-managed-release.md) distinguishes local/provider/emulator results from the remaining physical-phone trial. Newly triggered GitHub Actions runs are separate receipts; historical green runs below do not establish their status.

| Checkpoint | Commit | Contents |
| --- | --- | --- |
| Offline phone foundation | `86881c6` | Standalone Android 9 package, camera context, voice and consent-bound SIM acknowledgements |
| Connected plan and schedule | `2616a02`, `da67656` | Mixed routines, prospective schedule editing, monthly activity grid and agreement rules |
| Gnani conversational coach | `9f7b402`, `81d4db4` | Contextual AI, natural speech, cancellation and private settings |
| Free managed service | `f3f5726`, `c811d26` | Bounded private relay, native activation and honest readiness |
| Living coach and recovery | `42bed98` | Coach scene, ten-minute check-ins, deliberate extra logs and fresh-evidence comebacks |
| Live managed voice verified | `3854264` | Real contextual chat, native playback and synthetic transcription; Android AudioTrack and Worker fetch fixes |
| Signed Android 0.10.0 | `b860da3` | Compatible publisher signature, packaged source/model checks, connected onboarding and install instructions |

Current receipts: 411 Python engine tests, 59 JVM checks, 24 relay checks, two actual Android playback regressions, one live managed three-endpoint test and one connected onboarding test. Their scopes and limitations are recorded in the release document. No private provider key or publisher identity belongs in Git; APKs and generated builds are also excluded.

## Earlier web and integration history

| Checkpoint | Commit | Contents |
|---|---|---|
| Foundation and plan | `dedd0cb` | Preserve proposal and source guide; record assumptions and free-first plan. |
| Backend and recovery rules | `2394214` | SQLite persistence, local accounts, safety rules, event log, and backend tests. |
| Web and Android foundation | `0d2bb3d` | Responsive app, demo lab, integrations surface, and Android companion source. |
| Provider and agent hardening | `6a555b5` | Provider adapters, guarded coach tools, and safer outbox behavior. |
| Voice proof and Android sources | `c843d5d` | Voice-ownership challenge, audio conversion, and Android components/tests. |
| Android CI setup | `b9bc187`, `a0fbd63` | Provision Android SDK and stop installing the removed legacy SDK `tools` package. |
| Handoff and delivery safety | `bee7634` | Full run/setup/demo docs; explicit WhatsApp eligibility; signed delivery receipts before attempts count; audio replay cannot count as outbound contact. |
| Gym evidence and policy controls | `6cd629f` | Configurable distraction threshold and signed gym attendance/QR webhook contract. |
| Persistent coach jobs | `c7a5e34` | Durable SQLite jobs and guarded event-driven coach orchestration. |
| Payment and messaging callbacks | `06e684e` | Pine Labs signed UAT webhooks and reconciliation; WhatsApp inbound self-report/template flow. |
| Callback test correction | `5e32b42` | Preserve gym window correlation in the device receipt test. |
| Consented call recording | `e76e40d` | Signed recording callbacks, bounded recording retrieval, Gnani transcription, retention and retry/fallback handling. |
| Free preview hosting | `68d87e0` | Vercel writable-storage startup fix, explicit FastAPI configuration, Free Render Blueprint and deployment import tests. |
| Feature completion | `94b3431` | Privacy/admin controls, disputes and cancellation, approved lifecycle messages, SMS fallback, transcript-driven recovery, reconciliation, policies and full delivery map. |
| Complete audio verification | `1d13ad8` | Install FFmpeg in GitHub Actions so browser-audio conversion tests also run remotely. |

Each pushed checkpoint is independently recoverable from the branch history. The handoff checkpoint passed the GitHub push and pull-request workflows: 99 Python tests, JavaScript syntax and Python compile checks, Android APK build, and Android unit tests. Both runs produced the `gritfit-android-debug` artifact. The green runs used branch revision `bee7634` with the SDK setup correction from `a0fbd63`; provider accounts were not connected.

The emailed Android failures were caused by missing SDK command-line tools at `c843d5d`, followed by the retired SDK `tools` package being requested at `b9bc187`. The first fix added Android SDK setup; `a0fbd63` limited that setup to `platform-tools`. The corrected workflow passed on `a0fbd63`, `bee7634`, and current checkpoint `e76e40d`.

At `e76e40d`, GitHub Actions run `46963710879` passed both `app` and `android`, and the Vercel status reported `Deployment has completed`. Push and pull-request runs `46963695880` and `46963710879` both passed app and Android checks. Download `gritfit-android-debug` from the successful Android workflow for the installable debug APK. Provider accounts were not connected; green CI confirms build/test/deployment steps, not live vendor connectivity.

At `94b3431`, the complete local suite passed **173 tests with no skips**, JavaScript syntax and Python compilation passed, the running HTTP demo completed the recovery/export scenario, and the browser showed the correct cancelled-plan result. GitHub app jobs in runs `47520359371` and `47520364435` also passed all 173 cases (two FFmpeg-dependent cases were skipped until `1d13ad8` supplied that dependency), including the real HTTP demo check. The Vercel preview deployment completed, but unauthenticated preview requests redirected to Vercel sign-in. Render configuration is ready; creating the service still requires the owner's Render sign-in and repository authorization. See [HOSTING.md](HOSTING.md).

At `1d13ad8`, [workflow run `47520566237`](https://github.com/AkshitMishra1107/Gritfit/actions/runs/47520566237) passed both **app** and **android**. All **173 Python tests ran with no skips**, the HTTP demo passed, and the JavaScript/Python checks passed. Android debug APK assembly, JVM unit tests and the `gritfit-android-debug` artifact upload all succeeded. Vercel reported deployment success for this revision. No provider connectivity was tested.

Local cleanup removed 29 Python bytecode-cache files and the isolated smoke-test database. Source, documentation, review notes, the original guide, Git history, private environment settings and personal app data were preserved.

Render setup reached the signed-in deployment form with the Free plan selected and the public feature branch configured. Render required card verification (a stated temporary $1 authorization) before creating the service. No card details were entered. Fourteen compiled Android review-cache files were also removed after verification.

The owner subsequently declined card verification. Render setup was cancelled and replaced with `share-demo.ps1` / `scripts/share_demo.py`: a card-free public tunnel running the actual app against a temporary database. Provider/admin credentials are removed from that instance's environment. The complete local suite passed **175 tests**, including sharing isolation/checksum coverage, and the generated public HTTPS link passed the full health/assets/recovery/export smoke check. No paid service or external fitness/payment/messaging provider was used. The link is temporary and requires the laptop and sharing process to stay running.
