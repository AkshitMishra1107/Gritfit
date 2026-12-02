# GitHub checkpoints

Work is on `build/free-local-app`, with changes proposed in [draft pull request #1](https://github.com/AkshitMishra1107/Gritfit/pull/1). The original repository commit and the supplied Build Guide were preserved.

| Checkpoint | Commit | Contents |
|---|---|---|
| Foundation and plan | `dedd0cb` | Preserve proposal and source guide; record assumptions and free-first plan. |
| Backend and recovery rules | `2394214` | SQLite persistence, local accounts, safety rules, event log, and backend tests. |
| Web and Android foundation | `0d2bb3d` | Responsive app, demo lab, integrations surface, and Android companion source. |
| Provider and agent hardening | `6a555b5` | Provider adapters, guarded coach tools, and safer outbox behavior. |
| Voice proof and Android sources | `c843d5d` | Voice-ownership challenge, audio conversion, and Android components/tests. |
| Android CI setup | `b9bc187`, `a0fbd63` | Provision Android SDK and stop installing the removed legacy SDK `tools` package. |
| Handoff and delivery safety | `bee7634` | Full run/setup/demo docs; explicit WhatsApp eligibility; signed delivery receipts before attempts count; audio replay cannot count as outbound contact. |

Each pushed checkpoint is independently recoverable from the branch history. The handoff checkpoint passed the GitHub push and pull-request workflows: 99 Python tests, JavaScript syntax and Python compile checks, Android APK build, and Android unit tests. Both runs produced the `gritfit-android-debug` artifact. The green runs used branch revision `bee7634` with the SDK setup correction from `a0fbd63`; provider accounts were not connected.

The initial Android CI run failed because the runner tried to install the removed SDK `tools` package. The workflow was corrected in `a0fbd63`; later push and PR runs on `bee7634` completed successfully. Open the PR's Checks tab to download the debug APK artifact.
