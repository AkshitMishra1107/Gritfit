# Gritfit Android · Journey and UI redesign plan

Review draft for the next iteration. The starting point is the signed 0.11.0 candidate and the existing Android feature rules. This document describes the proposed journey, interface, implementation sequence and acceptance checks.

## 1. What needs to change

| Where | What made 0.11.0 hard to use | Proposed fix |
| --- | --- | --- |
| First launch | Four competing ways to start, including a gym preset before the user has told us what they do. | Make **Plan my week** the clear next action after the name. Offer a short manual route and presets within that flow. |
| Weekly review | The app extracts a routine, then still shows the user a long form to fill in. | Lead with the actual week. Ask only for missing or conflicting details. Place editing behind each activity row. |
| Today | The image, action, coach, flexible goals and another calendar all compete for attention. | Give the selected session one strong image, one primary action and a dedicated spot for Bumi. Keep the full calendar in My plan and the full heatmap in Progress. |
| Changing a session | The edit scope is buried after the first tap. | Put **Move this session** and **Change repeating week** at the top of the same sheet. Preview the affected dates. |
| My plan | The large header and repeated controls push the first useful appointment below the fold. | Group period controls, calendar and selected-day agenda. Bring the first appointment into the initial view. |
| Progress | A large empty number, a dense graph and two filters make the first visit hard to read. | Put the month, two filters, heatmap and selected date together. Give an empty month a direct route to the next useful action. |
| Coach | A small shortcut and a separate scene feel like two different entry points. Voice states and conversations need a cleaner continuation. | Make both open Bumi with the same history and session context. Let the sheet expand without losing any of it. |
| You | Readiness details and a long settings form lead the page. | Lead with the person's profile and their most useful settings. Open settings in small, named groups. |
| Review | Passing interaction tests was treated as enough to judge the UI. Some screenshots caught pages mid-transition. | Test whether people can complete the main tasks unaided. Capture fully settled screens with believable mixed activity, rest and completion states. |

## 2. The main route

```mermaid
flowchart LR
    A[Open Gritfit and enter name] --> B[Plan my week]
    B --> C[Speak or type the week]
    B --> D[Pick days and time]
    C --> E[Check only unclear details]
    D --> F[Review the calendar]
    E --> F
    F --> G[Save and open Today]
    G --> H[Do, move or review a session]
    H --> I[See the exact day in Progress]
    H --> J[Talk to Bumi]
    G --> K[Edit My plan]
```

- **Today** answers what is next and what can I do about it. **My plan** answers when and how to change it. **Progress** answers what actually happened. **You** holds preferences, agreements and data. The dock names those four sections. Page headings communicate the date, task or result where useful.
- Launch Today on the current local day. Reopening a detail sheet or returning from another tab restores the relevant selection. Android Back closes the top sheet first and returns focus to its trigger. Keep an unfinished draft when Android pauses or an external screen opens.
- The same activity and date survive the handoff across Today, My plan, Progress, notifications and Bumi. A saved event updates every view from the same records.

## 3. Onboarding and the weekly builder

| Screen | What the user sees and does | Result |
| --- | --- | --- |
| First launch | Gritfit wordmark, one line about planning a repeatable week, name entry, **Plan my week**. | Creates or opens the local profile and goes straight into setup. Returning users open their saved Today. |
| Tell us your week | One editable field with a real example, a microphone inside the composer and **Preview my week**. A quiet **Pick days myself** link opens manual setup. | The text route works offline. Speech fills an editable transcript. The mic asks permission when tapped and a denied or unavailable mic leaves the composer usable. |
| Manual setup | Choose or name an activity, select **On set days** or **Any day**, then choose the days and one time or a weekly target. Offer presets as examples. | The selected days repeat automatically. **Different time on a day** opens exceptions for that day only. A second slot can be added deliberately. |
| Clarify | Ask a single question in context, such as **5:30 in the morning or evening?** Show the days already understood. | Only the unresolved field changes. Unknown phrases stay visible for correction. If an activity based on a mixed description is missing, the user can add it to the same draft. |
| Review the week | A small calendar and plain rows for each activity. Fixed sessions have days and time. Flexible goals have the weekly target. **Edit** opens only the chosen activity. | **Save my week** saves all reviewed activities together. Overlaps identify the two conflicting slots and leave the draft editable. |
| First Today | Show the first upcoming session or the first flexible goal. Offer a small reminder setup when the user has something to be reminded about. | The person can use the app immediately. Pledge setup is available from a saved scheduled activity. |

### The real example to use in the walkthrough

> Gym Monday, Wednesday and Friday at half past five. I also walk three times a week.

1. Show **Gym · Mon, Wed, Fri** and **Walk · 3 per week, any day**.
2. Ask AM or PM for Gym. Show the resulting time immediately. If the app fills a one-hour session window, show the start and end in the review and allow a change.
3. Save once. Gym occupies three time slots each week. Walking appears among flexible goals, and its completed sessions contribute on the dates actually logged.
4. Reopen the app and check both Week and Month. The saved plan survives a restart. The retry uses the existing save protection against duplicates.

## 4. Today, activity details and evidence

- **Layout.** Keep a slim wordmark and Coach shortcut. Use a compact seven-day strip with a shallow U-shaped motion and a distinct selected day. One edge-to-edge activity image carries the name and time in bold type over a controlled dark gradient. Use the matching blurred photo as atmosphere behind it. The state, location when known and pledge status share the remaining space. The orange action sits directly below the details. Place standalone Bumi above the dock with room for a short greeting. Keep photo, action and Bumi visible at typical phone text size.
- **Multiple sessions.** Swipe either way. Provide arrows and a position indicator for touch and keyboard users. Keep the same session selected when someone returns. Use original photos by category for gym, walking, running and home training, with varied subjects and settings. Pick one image per occurrence so it stays stable. For an unfamiliar custom activity, use the user’s chosen category or a neutral treatment.
- **Zero sessions.** If there is a next session, show its real date. If a flexible goal is available, put its check-in within reach. A protected rest day communicates rest. An empty first week leads to **Plan an activity**. Show the relevant state as the main content.
- **Personal completion.** **Mark done** records a self-report. Offer Undo and a route to the matching detail. A second same-day session uses **Log another session**. An optional private note or photo remains available from the details.
- **Pledged completion.** The primary action indicates the next stage, such as **Take start photo**, **Take finish photo** or **Review photo**. No countdown is required. The camera screen has a plain live viewfinder, a short instruction, retake and cancel. It uses a fresh in-app capture. Assess activity context, show verified or inconclusive feedback and remove temporary photos under the existing cleanup rules. An unclear result stays under review with a retry and holds the related alert. An agreed photo-ban fallback can use friend confirmation and is labeled separately.
- **Change plans.** From the visible session, show **Move this session**, **Change repeating week**, and **I need rest** when applicable. Preserve the activity and date if the person closes or backs out. If a pledge requires a new agreement, show the proposal and effective date while the current terms remain visible.

## 5. My plan and editing

- **Week.** Place the period, previous/next controls and Week/Month switch in one compact region. Under it, show a seven-day strip with small planned-session counts and a strong selected-day state. Follow with the selected date’s agenda. Show activity, time, personal or pledged state, and a clear route to details. Below it, show the rest of the week by day.
- **Month.** Keep the selected date when switching views. Indicate which days have sessions and show a complete agenda for the displayed month within the planner’s supported range. The current scheduler materializes 35 days ahead. Where the next month extends beyond that, show a clear availability state. A farther-ahead recurrence preview is a separate follow-up requiring timezone and agreement-rule checks.
- **Edit routines.** Put **Add activity** and **Tell us your week** within reach from My plan. Opening the repeating builder pre-fills the saved days and one shared time. Flexible routines show a weekly target without an assigned time. Use a concise list for multiple activities and a visible edit action per routine.
- **One time versus recurring.** Moving one session previews the original and proposed times. Recurring changes show the effective date, affected upcoming sessions and applicable pledge consequences. Preserve completed history and existing pledge periods. Handle timezone changes as an explicit decision with local-time and absolute-time previews where supported.

## 6. Progress and weekly review

- Start with the selected month, a meaningful total and **All activity / Pledged**. Give the monthly daily heatmap the main visual space. Show a small activity-specific filter through a secondary control if the user wants it.
- **All activity** uses a stable 0, 1, 2, 3 and 4+ scale. **Pledged** uses one orange completion accent, with the selected day reporting an actual ratio such as **1 of 2 eligible sessions kept**. Quiet future cells, distinguish no completions from no data, and label missed, rest and pending-review states in the selected-day details. Color supports those states alongside text or markers.
- Tap a day to see exact outcomes and open that same date in My plan. A comeback appears when it took place. The original settled miss remains in its own date and ledger.
- A short weekly review shows what was kept, returns after missed sessions and one practical next step. If the same slot repeatedly fails, Bumi asks what made it difficult first. The user can open the relevant edit as a proposal and confirm it.
- On a first empty month, use plain copy such as **Completed sessions will appear here** and a link to the current plan. Review the design with real-shaped sample data including a partial pledge, protected rest, review and a future date.

## 7. Bumi and recovery

- **Entry.** The Coach shortcut and the character share one conversation. The quick panel opens in context and expands to full screen with previous messages, transcript and draft intact. A brief standalone greeting or idle motion uses the animated artwork. Respect mute, quiet hours and reduced motion. The discoverability hint is shown once during first use.
- **Talk.** Use a clear mic action and wave states for Listening, Preparing, Speaking and Idle. Stop always stops the active action. Audio levels drive the wave when available. Recognized speech is editable before **Send**. The transcript stays visible if audio is delayed, interrupted or unavailable. A typed path and local coaching remain accessible.
- **Voice.** One male Indian English voice with Warm and Energetic delivery. Use warm pacing for setbacks or illness regardless of the general style setting. Audition both deliveries reading the same lines with natural times and amounts. The existing Gnani samples use different speakers, so the same-speaker result and provider limits need separate verification before release.
- **Missed-session check-in.** After the ten-minute buffer and when the app can safely show it, Bumi opens the session conversation. A short greeting is optional under the voice and quiet settings. Show **Later today**, **Another day**, **I missed it**, and **I feel unwell**. Ask what happened and make the reason private. A reschedule creates a proposal for confirmation. A clearly labeled Skip shows the applicable allowance and review or hold state before confirmation.
- **Protected rest.** The unwell flow supports rest for a chosen scope, with a later return check. Keep health reasons private and exclude protected sessions from pledge consequences. Offer a smaller routine for personal activities or where the existing agreement explicitly permits it.
- **Optional usage reflection.** Show relevant on-device usage totals only after consent and when data covers the applicable session window. Bumi may ask whether the time was hard to protect. Usage is a private reflection signal. It does not determine completion, evidence, financial outcomes or SMS content.

## 8. Friend commitments, reminders and closure

| Flow | Planned interaction and boundary |
| --- | --- |
| Create a pledge | Start from a scheduled routine. Ask for the amount per extra eligible miss, weekly/monthly period, allowance, shared or separate grouping, friend details and evidence method. Show plain examples of what happens after the allowance is used. The friend can use SMS without Gritfit. Show Pending until a matching acceptance. |
| Review terms or edit | Show active terms, proposed changes and their effective dates. Keep the exact acceptance state visible. Changing a schedule never silently changes an accepted rule or prior ledger entry. |
| Miss and SMS | Confirm the original session and eligible outcome. Show remaining allowance, the SMS hold and a visible **Cancel/Correct** action while available. Respect uncertain evidence and protected rest. Show the recipient, only the agreed summary and an honest status for queued, sent, failed or awaiting reply. Support the existing opt-in positive summary. |
| Settle up | Show the optional friend-supplied UPI destination and amount before opening the external payment app. Record completed amounts as self-reported in Gritfit. |
| Reminders | Offer the permission when a person enables a reminder. Use Start, Move and Unwell where supported. Lock-screen text stays generic. Open the exact occurrence. Expose quiet hours and a test reminder under You. |
| Finish a routine | Offer **Archive activity** and **Close agreement** with their distinct effects explained. Closing an accepted agreement shows the outstanding summary and matching friend confirmation status. Provide Pending, Expired, Retry and Confirmed views. |
| Backup and remove data | Keep backup, restore and removal grouped in You. Show what a local reset removes and the current agreement status before confirmation. The operating system can remove the app independently. Uninstalling cannot guarantee a final message to the friend. |

## 9. You, visual system and accessibility

- **You.** Lead with the person's name, then Bumi and voice, appearance, reminders, commitments, and privacy/data. Open a short editor for each group with a clear save action. Show provider or phone readiness where it affects an action, with the current readiness detail still reachable.
- **Palette and type.** Use the approved orange `#E85002` for the primary action and selected dock item, black `#000000` and off-white `#F9F9F9` as anchors, and greys `#646464`, `#A7A7A7` and `#333333` with assigned light/dark roles. Use darker orange for small light-theme text where needed. Keep local Inter, with strong photo titles, medium-bold calendar numbers and legible supporting copy.
- **Surfaces.** Use one hero per screen. Reserve glass for the photo overlay with a solid fallback. Keep most settings and agenda content as rows and separators. Give the dock one quiet surface and an obvious active state. Avoid repeated headers, ornamental pills and nested panels.
- **Motion.** Use short movement to explain swiping, date changes and panel expansion. Give the coach an opaque surface throughout its transition. Keep reduced-motion equivalents and prevent animation from hiding a primary action. Review static screenshots after all transitions and toasts settle.
- **Accessibility.** Aim for 48 dp touch targets, visible focus, TalkBack names that read actual dates and states, readable contrast, and no color-only meaning. Check light, dark and large text. Keep the ordinary Today action and coach visible above the dock at 360 × 720. Allow natural scrolling with enlarged text or complex error content.

## 10. How the redesign gets added and checked

| Sequence | Work and checkpoint | Acceptance criteria |
| --- | --- | --- |
| 1. Review the journey | Show phone-sized wireframes and a connected prototype beginning with setup. Include the four main screens, coach, evidence, recovery and agreement closure. Finish the core path before producing secondary variants. | Walk through the user's example without narration. Show the screen and consequence of every tap. Review normal, empty, pending and denied states. Open the actual shared preview before treating its link as delivered. |
| 2. Build setup and edits | Reuse the local parser, atomic save and schedule preview. Replace the long review with the calendar-first flow and connect My plan to the same builder. | A normal week can be entered once. Ambiguous times and collisions are clear. Reopening retains the saved plan. Moving one session leaves later dates intact. |
| 3. Build Today and the planner | Adapt the existing activity carousel, native proof actions and dated planner. Implement the photo composition and move the most useful controls into the first view. | Swipe in both directions, use arrows, open the exact date and find today's action and Bumi on a 360 dp view. Confirm personal logging, photo retry and rest flows. |
| 4. Build consistency and settings | Use the existing completion data and filters, tighten graph states, connect day details and group settings. | Test two logs on a day, partial pledges, rest, no data and a comeback. Verify light/dark, settings persistence and exact day handoffs. |
| 5. Polish voice and commitments | Apply the coach states, audition the approved voice, review optional reminders/permissions, then exercise agreement and closure screens. | On the Huawei, check speech and fallback, real camera cleanup, foreground recovery, quiet hours and consenting two-way SMS. Verify that a held alert can be corrected and a closure waits for the friend reply. |
| 6. Validate and package | Run the local rules tests, browser walkthrough, Android 9 tests and handset acceptance. Capture the normal and difficult states. Sign and version the accepted APK. | Record what was tested on each surface and any remaining device limitations. Make one meaningful Git commit per verified delivery slice and retain actual dates. |

### Tasks to test with someone who has never opened Gritfit

1. Create their own mixed week and say which activities repeat and which are flexible. Aim for the first saved week in under a minute on the straightforward path. Record where they hesitate.
2. Start from Today and move only Friday's workout. Ask them to show how they know next Friday is unchanged.
3. Find a day in next month, then open a completed day using the graph. Ask what a blank, outlined and colored day means.
4. Imagine they are unwell and speak or type to Bumi. Check they can identify the recording state, stop, and choose private rest.
5. Explain the pledge example in their own words. Ask when the friend receives a message, how to correct a mistake, and when closure is confirmed.

## Design references and implementation boundary

Use the references for calendar layout, dock reach, voice feedback and heatmap states. Keep the app's native and offline paths and use bundled original visuals. [Aceternity Floating Dock](https://ui.aceternity.com/components/floating-dock) · [Aceternity Voice Orb](https://ui.aceternity.com/interactions/voice-orb) · [Kibo Gantt](https://www.kibo-ui.com/components/gantt) · [Trophy Streak Calendar](https://ui.trophy.so/docs/components/streak-calendar) · [Bklit Heatmap](https://bklit.com/docs/components/heatmap-chart)

The main journey remains standalone Android 9+. Optional voice uses the existing bounded free setup. The next review artifact should show the proposed screens and transitions with illustrative data. Reference points are the [confirmed specification](iteration-006-android-product-spec.md), [feature-status audit](iteration-010-feature-status.md), and [0.11.0 build record](iteration-019-android-build.md).
