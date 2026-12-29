# Repository and laptop cleanup

The owner authorised publication of the saved requirements and iterative development history. The existing `build/free-local-app` branch and [draft PR #1](https://github.com/AkshitMishra1107/Gritfit/pull/1) were updated without squashing. The latest upstream concept document was preserved in [ORIGINAL_CONCEPT.md](ORIGINAL_CONCEPT.md), while the main README now leads to the current Android app, [requirements index](planning/README.md), [feature matrix](planning/iteration-010-feature-status.md), [release evidence](planning/iteration-014-managed-release.md) and [checkpoints](CHECKPOINTS.md). Main has not been overwritten or force-pushed.

Before publication, 532 unpublished Git blobs were scanned for the checked Gnani/GitHub/AWS credential patterns, private PEM keys and private-file paths; no matches were found. This is a scoped check, not proof that every possible secret format is detectable. Provider/publisher credentials, local data, APKs and generated tool/build files remain excluded from Git. Container build context now also excludes the local toolchain, caches, installers and private signing material.

## Removed locally

| Generated or obsolete material | Reason |
| --- | --- |
| `android/app/build`, `android/build`, `android/.gradle` | Rebuildable outputs and project-local Gradle state; the verified signed release is retained in `dist` |
| `.tools/npm-cache` | Download cache; installed build tools and dependencies remain |
| Downloaded Node runtime ZIP | The verified extracted runtime and checksum record remain |
| Root/backend/tests/scripts Python bytecode caches | Regenerated automatically; source and virtual environments remain |
| Android 0.8.0, 0.9.0 and pre-008 installers and sidecars | Superseded; 0.10.0 and one compatible 0.9.1 rollback remain |
| Old local download QR and disposable `dist/today.png` | Stale transfer/preview artifacts; versioned design screenshots remain in documentation |
| Clean temporary managed-coach worktree | Integrated source is published; its local branch and commits remain in Git |

The 18 measured cleanup targets contained **5,973 files / 1,842,000,090 logical bytes**, approximately 1.8 GB, with zero failed targets. Removing the clean temporary worktree freed additional space. This measures file sizes, not a guarantee of the filesystem's physical free-space change.

## Retained

- All tracked source, tests, original user documents, planning editions, design assets and Git history.
- The signed `dist/gritfit-0.10.0.apk`, matching `dist/gritfit.apk` alias and checksum files, plus the 0.9.1 rollback.
- Installed Android SDK/JDK/Gradle/Node/Python tooling and useful dependency caches for future free builds.
- Private local data/settings and the publisher identity outside the checkout. No provider setting, deployed relay, phone installation or user account was changed by cleanup.
- Local verification receipts referenced by the release record.

After cleanup both current APK paths still have SHA-256 `6370becda222e525ce3d65d0261bdc8ab445630e5701e405c432d6fb3c592731`. Future builds regenerate the removed outputs using the documented build instructions. GitHub Actions results should be checked on the actual latest commit; local release receipts do not imply a new remote run has passed.

The first newly published CI run passed app tests and Android assembly/JVM checks, then exposed a stale instrumentation fixture expecting the former 60-request managed cap. The application and relay already enforce ten. The fixture now expects ten, saves a valid ten-request cap and verifies that eleven is rejected without changing activation/consent. This changes tests only; the signed APK and its hash remain unchanged. Fresh remote CI verifies the correction without recreating the cleaned local build directories.

The next CI run passed that cap check and exposed an onboarding-test race: it observed the background Today render before the first-save confirmation and draft/settings writes finished, then sent a navigation action during the pending save. The regression now waits for the confirmation sheet to close and checks the selected destination tab before continuing. It retains the same feature assertions and does not add arbitrary sleeps or modify application behavior.
