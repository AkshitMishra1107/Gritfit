# Iteration 016 — Gritfit Android in Figma

[Open the editable Figma design](https://www.figma.com/design/dM7HROVJ9chwzDD8Q3dCCs) · [Open the latest interaction preview](iteration-016-interaction-preview.html). This is the design review for the Android rebuild. The flow uses illustrative names, activities, dates, messages and amounts. The Figma canvas contains 81 phone screens plus a review index. Figma's Starter limit stopped native prototype wiring. The local preview contains the later activity carousel, planner and heatmap refinements with working sample interactions.

## Product direction

Gritfit helps someone show up for a week they can actually repeat. The dark floating navigation identifies each tab, leaving page headings free to name a workout, a week, a result or a person. Each screen has one clear next action. On Today, the selected activity's photo fills the viewport. A dark translucent detail panel holds the large activity title, time window, location and pledge status. A distinct action surface changes between Start, Finish, Mark session done and Session done. A tap on the date strip switches days. A horizontal swipe changes the selected activity within a day, with visible previous/next controls and an activity count when there are multiple sessions. Blank, future, rest and completed days get meaningful content.

Use original photography of different athletes and activity contexts. Strength, running, walking and home training start with local preset imagery. A custom activity can choose a preset that represents it. The photo is decorative and never the sole source for an activity name, state, or action. The Figma frames combine separate photos with editable type, navigation, fields and card layers. The revised preview uses a smaller transparent Bumi with a short arrival and greeting. Bumi and the overlays stay attached to the same screen while the selected activity and background change together. Use product icons and text for controls.

My plan opens to a clear weekly planner and keeps editing available. Month shows every planned occurrence in a dated agenda, with a calendar for jumping directly to a date. The planner answers what is scheduled. Progress leads with a real count and opens the events behind the Bklit-style monthly consistency heatmap. The heatmap answers what happened. You starts with the local profile and Bumi's voice, with quiet hours, accessibility, privacy and agreement controls grouped below.

### Palette in the interaction preview

| Token | Color | Use |
| --- | --- | --- |
| Carbon | `#121212` | Display type, navigation and dark UI foundations |
| Signal orange | `#F45A20` | Primary actions and current tab. Near-black button text gives a 5.50:1 contrast ratio on the solid fill. |
| Deep orange | `#A63715` | Small active text, calendar markers and highest heatmap level. On the neutral light canvas it gives a 6.16:1 contrast ratio. |
| Frost | `#F7F7F5` | Planner and progress background, with white elevated surfaces |
| Graphite | `#5B5B57` | Supporting text on light surfaces |

Today uses darker neutral glass over the photo and a separate solid action surface. The consistency graph uses a stable progression from neutral grey through three oranges to deep orange. A selected cell, named outcome and exact count carry meaning alongside color.

## Screen coverage and behavior

| Figma group | Screens and decisions |
| --- | --- |
| Start your week | First launch, returning local profile, restore entry, enter name, select a photographic activity preset or custom name, enter a usual week, choose a flexible target, set a per-day exception, describe a week in plain English, review, and save. The first saved activity is personal. Existing local data remains available offline. The signup/sign-in request is represented by local profile creation and return access, following the earlier product decision. |
| Follow through | Selected day, next day, empty day, protected rest and completed day. Detail and action differ for scheduled pledges and personal activities. Personal completion supports Quick Done, undo, a deliberate same-day additional log and a private note. Pledge flow includes fresh start photo, in-session state, finish photo, successful completion, uncertain result, retry, unverified hold and an agreed friend fallback. No timer is required. |
| Change the plan | Choose one occurrence versus the repeating week. See the new date and time before saving a move. Review affected occurrences and effective date before a repeat edit. Travel shows how keeping a local clock time differs from keeping the original moment. Preserve settled results and original pledge periods. Archiving has an explicit confirmation and points to closure if a friend agreement is active. |
| Make and manage a pledge | Pick a scheduled activity, configure the amount per additional miss, select allowed misses per period and shared or separate rules, add the friend and evidence method, review the invitation, show acceptance pending and active agreement. Keep current terms through a proposed edit until fresh acceptance. Outgoing messages include hold, cancel, failed/retry, sent and correction states. Settlement goes through a user-confirmed external UPI action or a manual record. |
| Coach and recovery | One Bumi, one Indian English male voice in Warm and Energetic tones, conversation history, editable transcript/draft, listen and stop controls, and typed offline fallback. Touching Bumi opens the conversation with a short greeting when allowed. Only the microphone control starts recording. Play the check-in after the agreed ten-minute foreground buffer. Ask whether to do it later today, another day, mark it missed or protect rest. A private reason and optional timing context do not decide a miss. Allow a protected return or adjustment of the plan. |
| Read your record | Monthly All activity and Pledged filters. All activity uses a stable 0–4+ palette. Pledged uses a completion highlight with exact eligible and kept counts in date detail. Include protected, missed, pending and future days in the underlying state. A late comeback adds a completion without replacing a settled miss. The weekly review celebrates progress before one practical question about the most difficult time. |
| Make it yours | Voice tones, light/dark and reduced motion, reminders and quiet hours, permissions and readiness, private optional timing insights, retention, export and restore, closure request, waiting for a friend, acknowledged closure, and local removal confirmation. Backups restore descriptive history and need fresh agreement consent for future friend actions. Android cannot guarantee a final notification after uninstall. |

## Platform and release decisions to review

- Keep all non-optional planning, history and personal logging usable on Android 9 without a laptop or paid service. Voice, camera and carrier SMS require the device capability and the relevant permission. Make consent contextual. A permission failure has a usable next action.
- Before a Play Store build, review eligibility and declaration requirements for SMS access. Gritfit's existing direct-send and reply processing should be evaluated separately from a Play-safe companion-assisted flow if the permissions are ineligible. Do not assume existing sideloaded functionality will qualify. [Google Play SMS and Call Log permissions](https://support.google.com/googleplay/android-developer/answer/10208820)
- Match the store data disclosure to the actual build, including optional cloud voice and temporary photo processing. Confirm the account-deletion requirements against the shipped identity design if a remote account is added later. [Data safety](https://support.google.com/googleplay/android-developer/answer/10787469) · [Account deletion](https://support.google.com/googleplay/android-developer/answer/13327111)
- Review at ordinary and enlarged Android text sizes, with talkback, reduced motion, low light, absent connectivity and denied permissions. Use 48 dp minimum action targets as an implementation check. Keep one main action above the fold and verify the photo scrim and dark-mode contrasts against the final art.
- Acceptance before implementation: approve the visual direction and images, local-profile entry, repeat-week setup, both completion flows, the voice/recording separation, and the full friend-agreement lifecycle. Listening tests, actual photos, carrier delivery, reminder timing and Android packaging are separate device acceptance work.

## References

Aceternity's Floating Dock informed the compact dock and the public Voice Orb demo informed listening/speaking feedback. Kibo's Mini Calendar informed date selection. Trophy's Streak Calendar and Bklit's Heatmap Chart informed month cells and day-level detail. The four live catalogs were inspected before designing. The screens use an original composition and original photographic assets. [Aceternity](https://ui.aceternity.com/components/floating-dock) · [Kibo](https://www.kibo-ui.com/components/mini-calendar) · [Trophy](https://ui.trophy.so/docs/components/streak-calendar) · [Bklit](https://bklit.com/docs/components/heatmap-chart)

Hevy's separation of routine planning and workout history, Nike Run Club's activity-led entry, and Gentler Streak's recovery language informed the flow review. [Hevy](https://www.hevyapp.com/features/) · [Nike Run Club](https://www.nike.com/nrc-app) · [Gentler Streak](https://gentler.app/)
