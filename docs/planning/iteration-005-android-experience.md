# Gritfit Android redesign specification, iteration 005

Status — proposal for review, saved before changing the application. The current APK is unchanged. iPhone is deferred. This supersedes conflicting draft decisions in iteration 004 and earlier plans.

Review the [interactive flow preview](assets/iteration-005-connected-flow.html) or its [desktop screenshot](assets/iteration-005-preview.png). Preview records and services are simulated. The original character frame shows identity, not the proposed finished motion or actual speech quality.

## Purpose and scope

Help someone follow an exercise routine, recover when life interferes, and honour an optional agreement with a friend. Make planning, action, reflection and accountability part of one experience. Keep Android 9 support, essential phone-only use, no signup, no card, no paid API dependency and local checkpoints. GitHub publishing remains deferred.

The core scope is mixed-activity routines, attendance, supportive coaching and personal accountability. Detailed exercise programming, sets/reps, gym-provider integration, payment transfers, social feeds and calorie estimates are separate future work. This boundary is a recommendation for this redesign and remains open to discussion.

## Confirmed decisions

- Four primary tabs — Today, My plan, Progress and You.
- Keep the shallow U-shaped swipeable date strip, floating bottom navigation, original Bumi/Pip/Nori designs, white and grey surfaces, deeper orange accents and light/dark/follow-phone modes.
- One activity can be pledged while another is personal. Example — gym is scheduled and pledged; walking is flexible and personal.
- Accept plain-language descriptions, show what the app understood, ask targeted clarification and require confirmation. Never silently invent days, times or financial rules.
- A coach panel offers quick help and expands into a focused conversation. English, tap to talk, app voice, warm/energetic delivery and independent character/voice selection remain.
- Each eligible miss beyond the allowance adds the agreed amount. Example — two allowed misses and ₹500 per additional miss means miss three adds ₹500 and miss four adds another ₹500.
- Use a selected-month contribution graph, one day per dot/cell, instead of an annual graph.
- A visible recurring schedule editor is essential.
- No compulsory workout timer. Pledged completion uses fresh in-app start/end camera checks. Uncertain assessments allow retry and pause the related friend alert.
- Protected rest takes priority over pressure and phone-usage discussion. Friend messaging uses the person's SIM and needs recipient acceptance.

## The common record behind the screens

Each routine owns its activity, location type, recurrence, flexibility, goal and optional agreement. Each dated occurrence has a stable session identity, its original plan, current plan, status, assessment result and change history. Today, calendar, reminders, coach, graph and agreement ledger use that same occurrence.

Personal does not mean unscheduled. Support three clear types.

| Type | Example | Deadline and accountability |
| --- | --- | --- |
| Scheduled and pledged | Gym Mon/Wed/Fri, 5–6 pm | Response window, agreed allowance and eligible missed-session consequences |
| Scheduled and personal | Yoga Tue/Thu, 7–7.30 am | Reminder and reflection without financial consequence |
| Flexible and personal | Walk when convenient | Log when done; no invented deadline, miss or charge |

A flexible activity cannot acquire a missed-time financial consequence until a concrete schedule and agreement are explicitly accepted. A daily personal intention can be tracked as unlogged without becoming a pledged miss.

Proposed default — personal activities may use a quick self-reported Done action, with an optional camera check. Pledged activities retain the required start/end photo flow. Mark these sources distinctly in history. This personal-only exception needs owner confirmation because previous requirements asked for photos on every completion.

## Navigation and presentation

| Destination | Question it answers | Main content and actions |
| --- | --- | --- |
| Today | What is my next useful step? | Date strip, current/upcoming sessions, correct next action, personal activity log, month consistency, contextual coach |
| My plan | What did I decide, and how do I change it? | Weekly schedule, visible Edit schedule, routines, activity types, goal/reason, exceptions/rest, optional agreements |
| Progress | What actually happened? | Monthly daily dots, activity filter, attendance counts, dated history, pledge ledger and session details |
| You | How should the app work for me? | Character and real voice previews, appearance, sound/motion, reminders, permissions, privacy, backups and help |

Every dated session opens the same detail screen whether reached through Today, a graph, a reminder or My plan. It includes the current status, original/current slot, check-in result, appropriate action and short change history. Android Back returns to the previous date/filter/scroll position.

Use a clock or time only as useful schedule information. Do not make a giant clock dominate every home state. Keep one clear primary action per session. Show multiple sessions as a chronological list. The active session stays accessible until it is finished, interrupted or resolved.

## First use and plain-language planning

Welcome → name → describe the routine → review understood activities → schedule → coach and audible preview → optional pledge → plain-language review → Today.

Example input — “Gym Monday Wednesday Friday at 5 till 6. I also want to walk whenever I can. Only gym should have a pledge.”

The app proposes two separate routine cards. Gym has chosen days/time, photo requirements and an optional pledge switch. Walking is flexible and personal with no missed-session consequence. The app asks what is missing, such as morning/evening or the goal start date. Dates such as next Monday display as an actual date before confirmation.

Each parsed field is editable. Every sentence interpretation is a draft. Common offline phrases get explicit grammar support. Evaluate optional no-cost conversation services separately for quality and limits, and always keep the form usable. Do not market limited rule matching as unrestricted language understanding.

Use progressive setup. Get a usable personal routine first. Offer the pledge in a separate step that can be skipped. Request camera, microphone, notifications and optional usage access only when the relevant feature is selected. Keep draft setup and unsaved edits recoverable after interruption.

## Today in its main states

| State | Main action | Supporting content |
| --- | --- | --- |
| Upcoming | View session or Change time | Local date/time and next planned activity |
| Available to start | Start session | Short camera guidance and Change plans |
| Started | Finish session | Recorded start time and interruption option, no countdown |
| Completed | View check-in | Quiet confirmation and updated consistency |
| Response needed | Tell coach what happened | Visible response deadline and reschedule/rest/skip actions |
| Unverified | Retry photo | Clear issue, review expiry and related friend alert on hold |
| Protected rest | Review return date | Next protected sessions and Extend rest |
| No scheduled session | Log personal activity | Next planned session, optional walk and coach check-in |
| Multiple sessions | Act on selected session | Chronological rows with separate status and pledge badges |

A selected future day never starts an unrelated today's workout. A historical day never offers a fresh capture as if it proves the past. Logging a past personal activity is explicitly self-reported and does not backdate a pledged verification.

## Schedule editing, fully specified

Entry points — prominent Edit schedule in My plan; Change time in a session; coach suggestion; calendar day menu.

The weekly editor shows Mon–Sun with activity rows and an Add session action. Edit activity, days, start/end times, reminder preference and personal/pledged status. Support different times on different days, multiple activities, and an occasional extra session. Offer a clock-face picker with numeric entry and clear AM/PM or 24-hour display. Show local timezone without forcing a technical timezone form during ordinary setup.

When opening one occurrence, ask “Only this session” or “The repeating schedule.” The recurring editor includes an effective date, with next week as the proposed default. Clearly identify any future slots that can change immediately.

Before Save, show added, moved and removed sessions, the effective date, resulting weekly target and reminders. Keep completed records, actual historical misses and an in-progress occurrence. A missed occurrence cannot disappear because its repeating template changed. Moving an occurrence preserves its identity instead of creating a second miss.

An overlap requires a clear resolution, not a silent overwrite. An edit into the past cannot erase a deadline. Cross-midnight windows show the ending day explicitly. Device timezone changes ask whether to keep local clock times or original absolute times for future sessions.

A personal training schedule may change independently of an agreed financial baseline. Changes to amount, threshold, pledged activities/target, friend or period need an agreement amendment with friend acceptance. Recommend prospective activation at the next agreement period, retaining the previous accepted terms until replacement is agreed. Ordinary time changes follow the accepted move allowance. Show the consequence before applying an edit.

After Save, update the routine, occurrences, Today, weekly calendar, coach context and pending reminders together. Cancel obsolete reminders and pending sends related to explicitly protected/corrected records. Return to the updated calendar. Offer Undo for reversible future-only schedule changes, with explicit failure if an intervening event makes undo invalid.

## Session and photo flow

Open selected session → Start session → camera guidance specific to activity → capture → on-device assessment → accepted start → normal phone use → Finish session → fresh end capture → assessment → completion summary → Today and graph updated.

Camera permission denied, interruption, low light, unrelated image and unavailable assessment each have a usable recovery route. Do not turn permission denial or a technical error into an accusation. Camera-only capture means no gallery chooser. Delete temporary media after its own assessment, cancellation or failure, and clean interrupted caches. Keep only the agreed non-image result and timestamps.

Assess each capture independently. Retain no raw start photo for later comparison under this privacy proposal. Any cross-photo matching or duplicate fingerprint retention would need a separate data-lifecycle decision. Explain that the check establishes plausible activity context and cannot prove effort or prevent a determined person staging a scene.

A retry result gives a concrete instruction, such as “Include your equipment in the frame.” An inconclusive result stays Unverified with the related alert on hold for the existing 24-hour review interval, measured from the first uncertain assessment. At expiry, unresolved verification remains distinct from an actual miss. Explain that deletion means no later human photo review is possible. A manual retry is a new live capture, never a hidden override or fabricated AI success.

Proposed personal-activity completion is lighter and distinctly labelled as self-reported. Never let a personal walk satisfy a different pledged gym occurrence.

## Missed session and recovery

Window ends → neutral check-in → ask what happened privately → later today, another day, skip, rest, already trained without evidence or unresolved camera issue.

Show the response deadline. Reason can be spoken, selected, written or Prefer not to say. A health or low-mood reply offers protected rest first. “Busy” can lead to practical scheduling help. With optional complete usage information, a gentle timing question can be shown. It never establishes dishonesty or creates a financial consequence by itself.

If later today, require a concrete slot and confirm it. If another day, show available dates and the accepted move allowance. If already trained without the required captures, record the person's explanation and an Unverified outcome rather than pretending a photo check happened. If skipped or unanswered after the agreed response period, classify the result under the rule accepted for that session.

Rest offers today, next two sessions, next three or date range. Preview which pledged sessions are protected, suppress their related alerts, ask before resuming and never release postponed charges for protected sessions. Extending rest uses the same clear flow.

Suggested coach frequency — one check-in when a response is due, one agreed reminder, then the configured decision. Two consecutive actual misses can prompt a supportive plan review. Let the person mute/spare the conversation without losing access to direct actions.

Example recovery conversation — “You had gym planned this evening. What got in the way?” → “I had to study.” → “Would moving this session help, or does the usual time need changing?” → choose 7 pm today or change the repeating schedule → editable confirmation → updated plan and reminder.

## Agreements and rupee calculation

Choose the routine(s), allowance, period, per-additional-miss amount, friend and response/move rules. Preview real examples. All affected parties see what counts, what is excluded and what information can be shared. Support an optional agreed maximum exposure, with no hidden cap or automatic invented rule.

For a single agreement and period, excess misses = max(0, eligible actual misses − allowed misses). Reported pledge consequence = excess misses × amount per additional miss. Example — 2 allowed, 4 eligible misses, ₹500 each gives ₹1,000. Personal activities, rest, unresolved technical/photo uncertainty and future sessions do not enter that calculation.

The ledger shows each triggering occurrence, rule version, incremental amount, running period total and message state. Deduplicate by agreement/session/rule event. A reschedule is not a second occurrence. Different agreed periods have separate totals. Do not impose an extra charge simply because an SMS failed or was retried. Reported payment outside the app is optional and must not claim bank verification.

Friend has no app requirement. Invite by SMS → exact acceptance reply → active agreement. Until accepted, personal training still works but the agreement is labelled pending and sends no missed-session financial demand.

Each additional eligible miss can produce one agreed update, showing the extra amount and running period total. Immediately before sending, check current acceptance, protected rest/correction status and whether the event was already processed. Distinguish pending, sent to carrier, delivered if known, failed and unknown. Never claim a message was read. An unavailable SIM or offline carrier state leaves an honest status and a manual retry path. Avoid bulk stale messages after a long interruption.

Only the agreed activity/miss summary, incremental amount and period total are shared. Health, reasons, conversations, photos and usage totals stay private. Include a friend opt-out flow and stop related pending alerts after opt-out. Replacing a recipient requires fresh acceptance.

Request goal closure → preview outcome and agreement summary → SMS to accepted friend → awaiting exact closure reply → mutually closed. Keep a separate visible stopped/awaiting-closure state if no reply arrives. Provide privacy controls and export regardless. App deletion cannot be reliably detected by the removed app and cannot guarantee a last SMS.

## Coach interaction and voice

Quick help opens a panel over the selected session and preserves date/scroll context. It shows one short relevant question, a microphone and two or three contextual choices. Expand opens a conversation with the same context and history. Ordinary navigation never plays unsolicited greetings.

Separate four concerns — understanding speech, understanding intent/context, forming a useful answer, and speaking it. A better voice cannot fix a coach that loses the session context. Use remembered goal, reason, selected session, recent outcomes and explicitly saved preferences. Keep memory visible and editable. Do not invent history or diagnoses.

Voice states are Ready → Listening → Transcribing → Responding → Speaking → Ready, plus Interrupted and Recoverable error. Tap mic to start, tap again to stop. Show recognised words as they arrive. When final, submit only once. The person can correct a misunderstood message. Starting to talk stops current playback. Stop, Replay and Text are always reachable.

Keep replies short, usually one or two sentences and one useful question. Offer clear action cards for schedule, rest and agreement changes. Actions are applied only after confirmation. Do not read every legal/help paragraph aloud. A transcript remains after audio ends. Handle phone calls, app backgrounding, sound changes and missing speech services without trapped listening states.

Coach personality and voice are separate choices. Keep Bumi grounded and reassuring, Pip lively and encouraging, Nori gentle and reflective. All remain understanding. Warm is calm and measured; energetic is bright without pressure. Both preferred male/female voices must be audible and distinct if offered. Preview actual playback before selecting. If a device lacks that voice, show available alternatives plainly instead of silently playing the same fallback. Merely changing pitch and speed does not meet the desired voice quality.

Free-only feasibility gate — audition actual English speech on the Android 9 phone before selecting a speech engine. Compare installed offline voices and any genuinely no-cost local alternative for clarity, startup delay, memory and package size. A provider trial cannot be required. Optional free online conversation needs a clear offline path and quota/error handling. No API keys in GitHub or public APK configuration. Keep personal conversation and photos off an external service unless separately approved.

## Character animation and transitions

Preserve the original character identity. Build proper motion assets for greeting, idle, attentive listening, thinking, speaking, celebration and supportive rest. Maintain consistent proportions, grounding, lighting and camera across every state. Do not switch between visibly mismatched still poses or continually bounce the whole character.

Listening uses a slight attentive lean and a real microphone activity indicator. Thinking uses restrained motion without a fake deterministic progress bar. Speaking uses mouth shapes from phoneme/viseme timings where supported. Otherwise use an honestly approximate audio-driven mouth treatment and assess its quality on device. Stop mouth motion with playback. Celebration is short and interruptible. Rest is quiet and supportive. No permanent character covering content, no sad/punishing face for illness and no repeated hello on tab changes.

Use the smallest suitable rig/animation technique after a single-character technical sample is reviewed. Do not commit to full real-time 3D before checking Android 9 performance, APK size and stable frame pacing. Prototype the voice and rig together, then prepare the other characters to the same quality.

| Transition | Intended behaviour |
| --- | --- |
| Tabs | Keep each tab's scroll/date/filter; brief directional or crossfade transition; immediate feedback |
| Quick coach | Panel rises from the contextual entry; expand preserves conversation; dismiss returns to same session |
| Calendar swipe | Continuous shallow curve, natural drag and controlled snap; active date visibly linked to content |
| Session detail | Opens from selected session; Back returns to original card/date |
| Edit schedule | Focused editor; Cancel preserves old plan; Save returns to updated week |
| Completion | Update session status, graph dot and counters together; short optional celebration |
| Theme | Change surfaces together; maintain readable text without flashing |
| Errors | Keep the form and focus; explain recovery beside the failed action |
| Keyboard | Keep input and send/mic controls above keyboard; preserve conversation position |

Suggested screen transition timing is roughly 180–260 ms; meaningful sheet motion roughly 240–320 ms. These are initial design targets to tune on the phone. Reduced motion removes travel/loops while retaining state feedback. Touch targets remain usable during transitions. Navigation, processing and saving must never depend on an animation finishing.

Keep screen and conversation state stable during updates. Do not reconstruct an entire screen after every transcript fragment or restart entrance motion after a background refresh. Drive motion from actual interaction and playback events. The expanding coach keeps the same transcript, listening status and selected session; a speech-state update changes only the relevant controls and character state.

## Monthly consistency grid

Use one selected month with previous/next controls, weekday alignment and 28–31 date cells. Keep padded cells outside the month inert. Each rounded cell represents one real local date and opens that day's session detail/list. This is a monthly contribution view, not a year strip.

Use deeper orange shades for 1, 2 and 3+ completed/logged activities, with a labelled legend. Unlogged dates use a neutral surface. Distinguish Today and selection without changing the meaning of the fill. Future dates are visibly future, never a missed-day colour. Rest and unverified use small distinct markers plus readable detail, rather than being implied failures.

Offer All activity and Pledged filters, with per-routine filters in Progress. For mixed days, a completed walk can fill the All activity dot while a separate marker and the day detail still say Gym missed. The Pledged filter shows only the relevant pledged results. Shade measures completed activity count, not effort, calories, honesty or payment. Example detail — “Wednesday 12 — Walk logged; Gym missed; +₹500 under Gym agreement.” Keep a text equivalent available.

Today shows the compact selected-month grid below the session actions and a brief meaningful summary. Progress has the larger grid, activity filter, counts and dated history. Do not stack redundant circular scores, fake health metrics and multiple charts conveying the same data.

## Visual system

Use a white base #FFFFFF, light grey #F3F4F4, muted grey #697078, ink #182027 and contrasting deep orange #B94716 for primary actions with white text. Dark mode uses a charcoal base #14181C, raised surface #20262C, light text #F2F4F5 and brighter orange #FF986A where appropriate. These are initial tokens; validate text and control contrast in both themes before implementation.

Keep a single consistent readable sans-serif family with disciplined body, label and heading sizes. Use large numerals only for useful counts or times. Align main content left, centre the curved calendar deliberately, and give session actions more hierarchy than secondary cards. Use shadows for raised surfaces such as the navigation and sheets; ordinary grouping can use spacing and subtle tone changes. Avoid making every item an identical oversized card.

The navigation floats above a clear safe area and never covers buttons, list rows or the coach. Provide selected state and readable labels. Light and dark themes preserve the same information hierarchy. Larger system text, small phones, keyboard opening and Android's navigation controls must be reviewed.

## Recovery and overlooked everyday flows

- No routine yet, first completion, a month with no history, and all-rest weeks have useful empty states.
- Save drafts, warn before discarding edits and show meaningful saving/retry states without duplicates.
- Permission denial, disabled notifications, missing SIM, revoked SMS access and unavailable recognition retain direct alternatives.
- Editing after travel, crossing midnight, period rollover and restoring a backup cannot double-count financial events.
- Archive a routine while preserving history; finishing one goal can start another without resetting unrelated routines.
- Correct an accidental status through an explicit correction history. If a financial alert was already sent, show that fact and prepare a correction summary rather than erasing it.
- Quiet hours, audio consent and reminder frequency are visible preferences. Coach speech should not unexpectedly play on public launch.
- Rest, ordinary pause and agreement closure are separate. Preview what each choice does to upcoming sessions and accountability.
- Explain why a photo needs retry and provide activity-specific capture guidance without requiring a person's body/face or photographing bystanders.
- Device backup is an explicit private export; no photos. Restoring shows what is replaced and requires fresh friend confirmation to avoid replaying old alert rights.
- Persist actionable state after process death. Reopening a started session offers Finish or Explain interruption, not a fresh unrelated plan.

## Plan review and build order

1. Review this complete scope, personal completion proposal and financial examples.
2. Review a connected visual prototype of Today, weekly editor, monthly grid, coach panel and their transitions. All prototype records are labelled examples; no real microphone, photo analysis or SMS.
3. Audition a real voice plus one properly animated character on the target Android 9 phone. Approve this sample before producing all three characters.
4. Build one complete journey — create mixed routine, edit next week's schedule, complete one session, resolve one missed session and see accurate month/ledger updates.
5. Add remaining states, permissions, rest, recipient agreement lifecycle and recovery. Check actual two-phone SMS with consent.
6. Verify on physical Android 9, including layout, keyboard, navigation, voice interruption, interrupted camera, offline operation and reminder behaviour. Save a signed APK and local Git checkpoint only after the reviewed scope is implemented.

## Pending decisions and feasibility checks

Owner confirmation — should unpledged personal activities support a self-reported quick Done action, while pledged activities still require start/end photos?

Product detail — choose one shared allowance across selected pledged routines or separate agreements per routine. Proposed starting point is a clearly named agreement that lists the routines it covers, its own allowance and period. An activity can only contribute to its own accepted agreement.

Quality checks — actual natural voice availability, continuous character animation, offline language understanding and activity-photo accuracy must be proven on the target phone. These are explicit implementation risks, not solved by this document.

