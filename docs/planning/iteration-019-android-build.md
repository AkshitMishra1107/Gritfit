# Iteration 019 — Repeating-week Android build

The signed installer is `dist/gritfit-0.11.0.apk`, version code 12, for Android 9 or newer. The package contains ARM64 and ARMv7 runtimes and uses the same publisher certificate as the previous signed candidate. Follow the [phone installation guide](../android-install-and-test.md).

APK SHA-256 `db40296fbf6d793dae0d6acf655e8dad5210947dc4397567d5bcdf6231ed2294`.

## What changed

- First-time setup offers a weekly preset, a short manual form, and spoken or typed weekly input. The draft keeps the recognized weekdays, asks for missing timing, and separates flexible goals from dated sessions. The user can edit the preview before saving. A blank end time uses a one-hour window, shown in the preview.
- Saving the draft creates the full personal plan in one operation. An overlap prevents the entire save. Repeating the same successful submission does not create duplicate routines. Pledges still use the agreement and acceptance flow.
- Today shows one activity at a time, with a sharp photo and the matching blurred backdrop. Two original images per category are bundled. Swipe in either direction or use the arrows. The activity and completion action are higher on the screen, with Bumi above the dock. Photos and Inter load from the app bundle.
- My plan offers Week and Month, opens the selected date, and lists scheduled sessions and schedule editing. The current scheduler generates 35 days ahead. Dates beyond that horizon are marked unavailable in the calendar, and flexible goals stay out of time slots.
- Progress uses fixed completion bands for All activity and one completion accent for Pledged. Day details show the exact counts and distinguish outcomes such as protected rest and review. A day can open its matching planner date.

## Verification

- 420 Python tests and 30 UI source-check groups passed.
- Release build, Android unit tests, APK bundle verification and publisher signature verification passed. The bundle check confirmed local assets, the offline rules and the absence of an embedded Gnani key.
- The 22-step browser walkthrough against the real offline backend passed without page errors. It exercised a simulated speech result, the AM/PM question, recurring slots and flexible target, touch swipes in both directions, calendar navigation, the Pledged graph, and 360-pixel layout.
- The Android 9 emulator passed `LocalUiInstrumentedTest` for local setup, navigation and coach UI. Live microphone recording, physical camera, carrier SMS and Huawei background behavior still need handset testing.
- The 164-screen iteration 018 `.fig` export passed its structural checks. The signed-in Figma workspace search surfaced the earlier design. Playback of the updated import could not be verified in Figma.

Calendar, timeline and voice interaction references were reviewed during the build. The app uses local implementations and bundles its artwork and fonts. [Kibo Gantt](https://www.kibo-ui.com/components/gantt) · [Bklit Heatmap Chart](https://bklit.com/docs/components/heatmap-chart) · [Trophy Streak Calendar](https://ui.trophy.so/docs/components/streak-calendar) · [Aceternity Voice Orb](https://ui.aceternity.com/interactions/voice-orb)
