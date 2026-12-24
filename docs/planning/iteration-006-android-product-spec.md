# Gritfit Android product specification, iteration 006

Status — complete product proposal for review before the next application build. This document describes the intended Android version. It does not claim the current APK implements this scope. The separate [implementation gap matrix](iteration-006-gap-matrix.md) identifies work still required.

Application rebuilding and further voice/animation work are paused at the owner's request. This document and the combined review pack are the current deliverables. The owner's latest feedback is that the installed app feels disconnected, lacks schedule editing, has unsatisfactory transitions and animation, and its voices sound robotic. No new voice or motion direction has been accepted.

The owner confirmed personal Quick Done, required photos for pledged sessions, and a user choice of shared or separate allowances. These decisions supersede the open questions in iteration 005. iPhone remains deferred. Save local iterations and defer GitHub publishing until requested.

## 1. Product purpose and release boundary

Gritfit helps someone plan movement, keep an exercise commitment, recover when plans change, and honour an optional agreement with a friend. A useful session journey connects the schedule, camera check, coach, reminder, monthly history and agreement calculation.

The essential app runs independently on an Android 9 or newer phone. No signup, laptop, card or paid API is required for essential use. Voice assets may be prepared beforehand. Optional online speech or conversation must be explicit, genuinely available without a required payment, and have a useful offline path.

The release scope contains routines, mixed activities, personal tracking, scheduled pledged sessions, coach conversations, temporary photo checks, schedule editing, flexible recovery, monthly day dots, optional SIM messaging, agreement lifecycle, privacy and backups.

Recommended exclusions for this version are detailed exercise programming, rep counting, body transformation grading, calorie estimates, gym-provider integrations, payments, social feeds and iPhone distribution. These are scope recommendations, not statements that the owner has permanently rejected them.

## 2. Confirmed foundation

| Decision | Intended behaviour |
| --- | --- |
| Device | Standalone Android 9+ app, usable without laptop or mandatory account |
| Cost | Essential functions have no paid API, trial-expiry or card dependency |
| Navigation | Today, My plan, Progress and You |
| Visual direction | Sporty white, intentional greys, deeper orange, dark mode and floating navigation |
| Calendar | Shallow U-shaped swipeable date strip with controlled snap |
| Monthly consistency | One tappable contribution cell per date in a selected month |
| Activities | Gym, home exercise, walking, running and custom activities |
| Mixed routine | Gym can be scheduled and pledged while walking stays flexible and personal |
| Personal completion | Quick Done, labelled self-reported, with optional photo check |
| Pledged completion | Fresh in-app start and end photo checks, no gallery import |
| Timer | No compulsory workout countdown |
| Coach | Understanding, personal and supportive, English with tap-to-talk and text |
| Character | Original Bumi, Pip and Nori, selectable independently from voice |
| Voice | Actual audible choices with warm and energetic delivery, human number/time pronunciation |
| Quick help | Contextual panel that expands into the same full conversation |
| Allowances | User chooses shared allowance across selected routines or separate allowances |
| Consequence | Agreed rupee amount for each additional eligible miss beyond allowance |
| Friend | No app required, consent and replies through SMS using the person's SIM |
| Rest | Illness/feeling low offers protected rest, suppressing related consequences and alerts |
| Privacy | Photos temporary, no gallery/history/cloud copy by default |
| Closure | Friend confirms mutual closure of an accepted agreement |
| Iterations | Local Git checkpoints, GitHub push deferred |

## 3. Objects that connect the experience

A profile contains name, coach preferences, voice choice, appearance, sound/motion preferences and private configuration.

A routine contains a name, activity, location context, goal, personal reason, recurrence or flexible intention, timezone and optional agreement membership. A routine has many dated sessions.

A session contains a stable identity, routine identity, original planned slot, current slot, lifecycle status, completion source, local date, evidence outcomes, reason visibility, change history and agreed rule version.

An agreement group contains selected pledged routines, recipient, accepted terms, amount per extra miss, allowance, period boundaries, response/move rules, effective date and status. A session belongs to no more than one financial agreement group at a time.

A consequence entry connects one eligible excess miss to its agreement and period. A message entry connects an invitation, consequence update, correction, opt-out acknowledgement or closure request to its delivery state.

A conversation carries the selected routine/session, recent factual context, transcript, proposed actions and voice state. It does not silently edit the plan.

All views use the same records. A moved session is updated instead of being duplicated. A personal walk cannot replace another routine's pledged gym occurrence.

## 4. Routine types

| Type | Example | Result |
| --- | --- | --- |
| Scheduled and pledged | Gym Mon/Wed/Fri, 5–6 pm | Photo completion, response period and accepted agreement |
| Scheduled and personal | Yoga Tue/Thu, 7 am | Reminder, Quick Done or optional photo, no financial consequence |
| Flexible and personal | Walk whenever convenient | Log when done, no invented deadline or miss |
| Personal intention with a target | Walk three times this week | Progress against target without a money penalty |

The user can add, rename, edit and archive a routine. Archiving preserves history. An active financial arrangement needs its own closure/amendment status. Starting a new goal does not clear unrelated history.

Custom activities need a chosen meaningful camera context before they are pledged. Unsupported recognition is shown during setup. An unrecognised activity never receives an invented successful verification.

## 5. Navigation contract

Today answers what to do next. My plan answers what was decided and how to change it. Progress answers what happened. You controls how the app behaves.

Retain each tab's selected date, filter and scroll position. A session opens the same detail screen from Today, a reminder, My plan or the monthly graph. Android Back returns to the originating context. A camera or focused editor can hide the bottom navigation to prevent accidental departure. Unsaved changes require a clear discard choice.

The floating bar respects system navigation and keyboard space. Controls never sit beneath it. A recording, save or transition cannot trap navigation or require an animation to finish.

## 6. First-use flow

Welcome → name → describe activities → review understood routines → schedule → coach/voice preview → optional agreement → review plan → Today.

Welcome explains exercise commitment and supportive recovery in a short sentence. No speech plays unexpectedly before the person opts in.

Accept written or spoken descriptions. For example, “Gym Monday Wednesday Friday five to six in the evening, and walking whenever I can. Only gym has a pledge.”

Show two editable cards. Gym includes the interpreted days, times and pledge option. Walking is flexible and personal. Ask specifically about missing or ambiguous fields. “Five to six” without morning/evening needs clarification. “Next Monday” becomes a visible calendar date before saving.

A person can switch to structured controls at any point. Drafts survive an interruption. A limited offline parser must be described honestly, with useful clarification and form fallback. Unrestricted conversational understanding is a separate feasibility task.

Choose coach identity and audition actual voices. Skip the pledge without blocking personal use. Review all selected rules in plain language before activation. Request camera on first capture, microphone on first talk, reminders when enabling notifications, and SMS only when configuring a real agreement. Usage access remains optional.

## 7. Today screens

Today contains the compact identity header, local month/date controls, U-shaped date strip, chronological sessions, flexible activities, contextual coach and a compact monthly graph. Avoid a giant clock that dominates every state.

| Screen state | Primary action | Other actions |
| --- | --- | --- |
| No routine | Create my routine | Explore coach and privacy explanation |
| Upcoming | View session | Change time or edit routine |
| Available to start | Start session | Change plans |
| Session started | Finish session | Explain interruption |
| Personal session | Done | Optional photo or change plans |
| Completed | View check-in | View day history |
| Response needed | Tell coach what happened | Move, skip or protected rest |
| Unverified | Retry fresh photo | See explanation and review deadline |
| Protected rest | Review return date | Extend rest or revise selected routines |
| No scheduled sessions | Log personal activity | View next session |
| Multiple sessions | Act on chosen occurrence | Inspect other sessions independently |

Selecting a date changes the selected content. A future date cannot start an unrelated current session. A historical date cannot obtain a backdated pledged completion by taking a new photo today.

## 8. Session detail and personal completion

Session detail shows activity, personal/pledged badge, current and original time where moved, completion source, status, agreement effect and change history.

Personal Quick Done adds a self-reported completion to that activity and date. Offer an optional short note and optional photo context check without forcing either. Repeated taps are idempotent. Undo an accidental personal completion explicitly, updating the dot and counts together.

An unscheduled flexible activity can be logged from Today. A past personal log is clearly backdated/self-reported. It does not count as verified pledged evidence.

A completed session's history remains readable after changing or archiving its routine. Corrections preserve what changed rather than silently overwriting accountability.

## 9. Schedule editor

Edit schedule is visible in My plan. Session detail has Change time. The coach can propose opening either flow.

Three scopes are available.

1. Change only this session.
2. Change future occurrences from a chosen date.
3. Edit the complete weekly schedule.

The weekly editor supports multiple activities, different times per day, adding a session, removing future sessions, personal/pledged labels, reminders and an effective date. Time input offers clock-face and numeric entry. Use local readable time by default. Display timezone when useful without requiring a technical timezone form.

Preview added, moved and removed dates, reminder changes, resulting targets, and agreement implications before Save. Keep completed history, original session identity and existing actual misses. Do not silently delete an in-progress occurrence.

Reject or help resolve overlapping slots. Show overnight end dates explicitly. Prevent editing into the past from erasing a missed deadline. When travel changes timezone, ask whether future sessions keep local clock time or original absolute time.

Ordinary moves respect accepted move limits. Changing an agreement's target, amount, included activities, period, friend or allowance needs an amendment review. Proposed default is prospective activation from the next accepted period. Existing terms and consequences remain visible until replacement is accepted.

A successful Save updates the calendar, occurrences, Today, coach context and reminders together. Cancel obsolete reminders. Return to the updated week. Cancel keeps the old plan. Reversible future-only edits can offer Undo when no intervening action makes it invalid.

## 10. Pledged session and temporary photos

Open selected session → Start → camera guidance → fresh capture → on-device assessment → start accepted → normal use → Finish → fresh end capture → assessment → completion summary → updated day and history.

Use the selected activity's relevant context. A home workout does not need gym equipment. A walk does not need a treadmill. Guidance should avoid requiring a face, body exposure or photographing other people.

No gallery chooser, imported file or shared-image path can supply pledged completion evidence. A fresh camera capture cannot prove a whole session's duration or prevent staging or screen recapture. Do not infer effort or honesty from sweat, body shape or muscle appearance.

Assess captures independently under the immediate-deletion policy. Do not retain a raw start image for later comparison. A proposed image fingerprint or cross-photo matching scheme needs a separate explicit privacy decision.

Images use memory or unavoidable short-lived private processing buffers. Clear them after assessment, cancellation and failure. Check interrupted-process cleanup. No photo appears in gallery, history, export, crash reports, analytics or cloud upload by default.

Retain activity, capture times, assessment category and minimal non-image explanation. Results are context matched, retry needed or unable to assess. These are evidence labels, not claims of independent exercise proof.

A retry gives useful framing advice. Inconclusive evidence stays Unverified. Its related alert is on hold during the existing 24-hour review window measured from first uncertainty. At expiry it remains distinct from an actual miss without an automatic financial penalty. A new retry is a fresh capture, not a gallery upload or silent override. Since images are deleted, no later human image review is promised.

Handle denied camera permission, cancellation, low light, unsupported activity, offline models unavailable, process interruption and a completed workout without required captures. Keep each outcome honest and recoverable.

## 11. Missed-session recovery

When the planned window ends, show a neutral check-in and response deadline. Ask what happened privately through voice, text or a reason choice. Prefer not to say remains available.

| Choice | Flow |
| --- | --- |
| Later today | Pick a concrete slot, preview and confirm |
| Another day | Select available date/time within accepted move rules |
| Skip | Show remaining allowance and exact consequence before confirming |
| Unwell or feeling low | Offer selected protected sessions or a rest date range |
| Already trained without captures | Record explanation and an Unverified result |
| Camera problem | Retain the review/retry route and related alert hold |
| Need help deciding | Open coach with this session already selected |

Once the response window expires, unanswered eligible sessions follow the accepted missed-session rule. Do not charge a flexible personal activity or classify missing telemetry as dishonesty.

Two consecutive actual misses can prompt a supportive plan review. Proposed frequency is one response check-in and one agreed reminder before the configured decision, subject to quiet hours. Muting coach speech never removes access to direct actions.

## 12. Rest, pause and return

Protected rest offers today, next two sessions, next three or a date range. Preview precisely which routines and occurrences are protected. Flexible personal activities remain available without becoming required.

Illness or feeling low receives warm delivery. No health explanation is sent to the friend. Protected occurrences do not consume allowance and do not create delayed catch-up consequences when rest ends.

Return check-in offers resume, extend rest or revise the plan. Pause and closure have distinct labels. Proposed pause behaviour exempts explicitly previewed future occurrences while retaining historical misses and agreement status. This needs clear final wording in agreement setup.

If a rest/correction invalidates a queued alert, cancel the relevant queued event. If a message was already sent, retain that fact and show a correction flow. Do not claim to retract an SMS.

## 13. Optional screen-time reflection

Usage access is opt-in with an explanation and a revocation path. Use only relevant selected-app totals for a complete planned window. Show unavailable or incomplete data explicitly.

A coach can say, “Your phone recorded some Instagram use during that time. Was the timing difficult, or did something else happen?” It must not say the user lied or assume app use was leisure. Rest/illness takes priority. Usage signals cannot by themselves create or increase a financial consequence.

Private usage details never appear in friend alerts. Keep retention visible and limited to the agreed summary rather than a general browsing history.

## 14. Agreement setup and shared/separate allowances

An agreement includes routine membership, recipient, weekly/monthly period, allowance, amount per extra miss, response period, moves, protected-rest exclusions, effective date and accepted rule version. Review real examples before inviting the friend.

Offer Shared allowance and Separate allowances.

Shared mode creates one named group of selected routines with one allowance and one accepted set of terms. Example — gym and running share two allowed misses per week, with ₹500 per additional miss.

Separate mode creates clearly distinct agreement groups, each with its own allowance and terms. Example — gym allows one miss at ₹500 per extra miss, while running allows two at ₹200.

The setup must show membership clearly and prevent a session contributing to both arrangements at the same time. A flexible activity cannot become financially pledged without an explicit concrete schedule. Personal activities stay outside all financial groups.

For each group and period, excess misses = max(0, eligible actual misses minus allowed misses). Amount recorded = excess misses multiplied by the agreed per-extra-miss amount.

Two allowed misses and ₹500 per extra miss give ₹0 after miss two, ₹500 after miss three and ₹1,000 after miss four. Separate groups calculate independently. Shared groups count across the selected routines.

Evaluate period membership using the original planned session and the accepted group's timezone/rules, not whichever date an app refresh happens. A moved session retains its original period identity unless a separately accepted rule explicitly says otherwise. Period rollover never erases prior totals or creates a second consequence.

Optional financial exposure caps are a proposed setup choice, not a hidden default. If offered, friend acceptance must include the cap. No money is transferred, collected or bank-verified by Gritfit.

## 15. Agreement ledger and message lifecycle

The ledger lists the eligible session, original date, rule version, allowance position, incremental amount, period total and message state. A session creates at most one incremental consequence under its accepted agreement. Transport retries do not add money.

Friend lifecycle is disabled → invitation prepared → invitation sent → awaiting reply → accepted → active, with failed/expired/rejected/opted-out alternatives. Personal use continues while an invitation is pending. A pending invitation never implies an active financial agreement.

The friend does not need Gritfit. Invitations explain the exact terms and the exact SMS acceptance command. Validate the configured sender and one-time expiring code. Do not claim SMS is strong identity verification beyond control of the chosen number and reply.

Each additional eligible miss can send one update containing the new amount and current period total. Recheck recipient acceptance, session correction/rest status and event deduplication immediately before sending.

Message status distinguishes prepared, queued, sent to carrier, delivered if known, failed and unknown. Read status is not claimed. No SIM, revoked permission, unsupported device or carrier failure shows a useful status and retry path. Long interruptions must not release a confusing storm of stale messages.

Sharing is limited to accepted routine/miss/amount summaries. Reasons, health, photos, transcript and usage details stay private. Confirm included outgoing SMS and the friend's reply costs. Dual-SIM users choose or confirm a valid default sending SIM.

Support friend opt-out and stop related pending alerts immediately. A replacement recipient requires fresh acceptance. Amendments preserve historical rule versions and cannot rewrite old outcomes.

Corrections show the original event and revised result. If a charge-related message already left the device, prepare an agreed correction summary instead of erasing history. Any reported external payment is explicitly self-reported.

## 16. Coach personality and context

Bumi is grounded and reassuring, Pip lively and encouraging, and Nori gentle and reflective. All are understanding. Character identity never requires a particular voice gender.

The coach knows the selected session, actual schedule, stated goal/reason, recent outcomes, active rest and accepted agreement. It must not invent exercise history, diagnoses or financial facts. Saved personal preferences are visible and editable.

Quick help opens over the originating screen. It asks one relevant question and offers a few useful actions. Expand uses the same conversation, transcript, selected session and voice state. Dismiss returns to the same date and scroll position.

Useful dialogue ends in an editable action proposal, such as moving Wednesday's gym to seven in the evening, changing future Wednesdays, or protecting the next two sessions. Apply only after confirmation. A transcript error cannot silently change an agreement.

Keep replies short and conversational, generally one or two sentences with one useful question. Avoid repeated generic greetings, shaming, guilt loops and reading whole settings pages aloud. A warm rest response overrides an ordinarily energetic preference.

## 17. Voice interaction and human pronunciation

Speech recognition, intent/context understanding, reply generation and speech synthesis are separate capabilities. Better synthesis alone does not create a useful conversational coach.

Required states are Ready, Listening, Transcribing, Responding, Speaking, Interrupted and Recoverable error. Tap starts capture and tap again stops it. Show partial and final transcript. Submit a turn once. Offer Stop, Replay, correct transcript and Text. Starting to talk interrupts playback immediately.

Stop listening and clear appropriate controls during a phone call, permission interruption, app backgrounding or lost audio focus. Do not leave an invisible microphone active. Resume deliberately. Retain the readable conversation.

Actual voice audition must establish intelligibility, personal warmth, complete endings, useful pacing and distinct offered choices. Both preferred male/female options should support warm and energetic delivery if genuinely available. If not, show the actual choices and availability. Changing pitch/rate alone does not establish expressive quality.

Build a display-text and spoken-text layer around structured values.

| Display | Spoken example |
| --- | --- |
| 17:00 | five in the evening |
| 17:05 | five oh five in the evening |
| 19:30 | seven thirty in the evening |
| 00:00 | midnight |
| 12:00 | noon |
| 17:00–18:00 | five to six in the evening |
| ₹500 | five hundred rupees |
| ₹1,000 | one thousand rupees |
| ₹1,25,000 | one lakh twenty-five thousand rupees |
| 2 of 3 | two of your three sessions |
| 2027-05-12 | Wednesday, the twelfth of May, when that is the actual local date |

Use the person's chosen time convention in text and natural English in speech. Avoid raw ISO timestamps, currency symbols, underscores, JSON, decimals as digit strings and internal status names. Clarify ambiguous time input before speaking a confirmed plan. Names can have a pronunciation preference. Read safety/confirmation details clearly without turning spoken action labels into long monologues.

Prebuilt welcome, supportive rest, encouragement and generic reminder clips can provide reliable offline personality. Dynamic names, times, amounts and conversational replies require natural synthesis or intentionally generic wording. Do not splice unrelated number recordings into awkward sentences or pretend a fixed recording responds to arbitrary input.

## 18. Free speech strategy and provider decision

Any future voice audition is a quality demonstration, not proof of a production provider. Audition work is currently paused and no new voice is approved. Record which provider, voice, script and generation mode produced each approved asset.

Evaluate three independent paths.

1. Bundled prebuilt app phrases that work offline and have verified redistribution permission.
2. On-device synthesis for changing values and offline conversation responses.
3. Optional online synthesis/conversation through an explicitly configured free allocation with useful quota and offline handling.

Gnani is a requested candidate for audition and possible optional use. Confirm the actual account, available voices, English quality, quota expiry, continuing price, output rights, retention and streaming support before making it a runtime dependency. No claim that a free introductory allowance is unlimited or permanent. Do not enable billing or publish credentials.

The official [Gnani TTS page](https://www.gnani.ai/text-to-speech) advertises an initial 500 free TTS minutes without a card. Its [voice catalogue](https://docs.gnani.ai/api/TTS/available-voices) lists English candidates and model-specific voice IDs. Its [input-formatting guide](https://docs.gnani.ai/api/TTS/tts-input-formating) discusses numbers and dates. These were read during planning on 23 December 2026. Provider claims and an initial allowance do not establish ongoing free use, account access, output redistribution rights or the quality of a Gritfit conversation. The current Android voice path does not call Gnani.

An APK is inspectable. A secret shared provider key must not be embedded in it, even if GitHub excludes an environment file. A provider requiring a secret backend creates a hosting/availability decision. A user-supplied key is explicit optional configuration with private handling, not a prerequisite for essential use.

For real-time talk-back, separately validate speech recognition, useful response generation and streaming playback on the phone. An audition clip does not prove free offline arbitrary conversation. If a service disappears, personal planning, history, actions, prebuilt phrases and text remain available.

## 19. Character animation

Keep the original Bumi/Pip/Nori identity. Finished animation requires consistent proportions, light, ground contact, camera angle and expression across states. Avoid abrupt switching between mismatched stills and perpetual full-body bouncing.

| State | Motion | Behaviour |
| --- | --- | --- |
| First greeting | Brief wave and friendly attention | Once at a deliberate entry |
| Idle | Restrained breathing/blink | Low activity, no distraction |
| Listening | Slight attentive lean | Actual microphone indicator separate |
| Thinking | Quiet attentive motion | No invented fixed progress percentage |
| Speaking | Mouth/face and restrained gestures | Follows real playback and stops immediately |
| Encouragement | Short smile or gesture | Optional, interruptible |
| Completion | Brief celebration | Does not block next action |
| Rest | Calm posture and soft expression | No punishment or sad accusation |
| Interrupted | Settle promptly | No talking mouth after audio stops |

Prefer viseme/phoneme timing when the selected synthesis exposes it. Otherwise label and evaluate an approximate audio-driven treatment. Do not claim exact lip sync when only amplitude is used.

Review one continuously animated character with actual voice first, including interruption and replay, on Android 9 hardware. Choose the smallest suitable rig/render technique after this sample. Real-time 3D, pre-rendered animation and a vector rig have different quality, size and performance tradeoffs. Do not commit to a large runtime before profiling.

Reduced motion removes travelling/loops while preserving expression and state information. A static fallback remains usable.

## 20. Screen transitions and interaction continuity

Tabs retain state. The coach panel expands rather than replacing the conversation. Calendar drag is continuous along a shallow curve with gentle snap. A detail view comes from the selected item. Saving an editor returns to the changed schedule. Completion updates the existing session, counters and day dot together.

Initial timing targets are around 180–260 ms for screen transitions and 240–320 ms for sheets, subject to actual-phone tuning. Feedback begins immediately. Avoid repeated screen entrance effects during refresh, every transcript update or every reply.

Keep input, keyboard, microphone and send controls visible. Errors preserve the user's form and focus. Theme changes update all surfaces without a flash. Dark and light share the same hierarchy. No decorative motion should delay an action or hide a state change.

## 21. Monthly contribution graph and progress

Show a selected month with previous/next controls, readable month/year, weekday alignment and one real date per rounded cell. Padding outside the month is inert. Leap years and month length use actual local dates.

Orange shade means 1, 2 or 3+ completed/logged activities, with a readable legend. A neutral cell means none recorded, not automatically failure. Future dates, today, selected date, protected rest and unverified status remain distinguishable without relying solely on colour.

Filters include All activity, Pledged and selected routine. A mixed day can show a personal walk completed and a gym miss. The day detail preserves both. Shade never means calorie burn, effort, honesty or financial payment.

Today contains the compact monthly graph and a useful summary. Progress adds larger day detail, meaningful attendance counts, routine filters, dated history and a separate financial ledger. An empty month invites the first activity instead of showing fabricated metrics.

## 22. You and settings inventory

| Group | Controls |
| --- | --- |
| Profile | Name, goal/reason links and optional pronunciation |
| Coach | Character, actual voice, delivery preview and conversation preferences |
| Audio | Mute replies, replay, spoken reminders and audio consent |
| Appearance | Light, dark, follow phone and readable text scaling |
| Motion | Reduced motion and celebration preference |
| Reminders | Enable, time offsets, quiet hours and frequency |
| Permissions | Camera, microphone, notifications, optional usage and optional SMS |
| Device | Default SMS SIM status, voice availability and model readiness |
| Privacy | Temporary-photo explanation, conversation/usage retention and export controls |
| Backup | Private export, restore preview and replacement confirmation |
| Help | Capture guidance, speech errors, message status and support information |
| Agreements | Links to accepted terms, amendment and closure |
| Offboarding | Goal closure, routine archive, local reset and data deletion explanation |

Do not request broad access that the selected feature does not need. A denied optional permission leaves the core app usable.

## 23. Local privacy, storage and backups

Local records use protected app storage. Preserve existing encryption and corruption recovery while migrating the schema. A damaged workspace is not silently replaced by an empty one. Export is explicit and readable privately, with an explanation that it contains personal records.

Backups include permitted routine, history and preference data, never temporary photos, provider secrets or private signing material. Restore previews what will be replaced and requires confirmation. Imported agreement data cannot silently regain authority to send messages. Require fresh friend confirmation after restore.

Keep keys, exported records, local database and private signing identity out of GitHub. A development environment file is not an appropriate place for a publishable shared APK secret.

Photo/cloud upload, cloning the person's voice, public sharing and general screen history are not implied permissions. The coach uses an app voice by default.

## 24. Agreement closure and offboarding

For an unpledged routine, finish/archive locally while retaining history. For an accepted pledged agreement, request closure, review final summary, send the agreed friend request and wait for the validated reply before marking mutually closed.

Keep pending, failed, expired, opted-out and mutually closed visible. An unanswered request is not a successful confirmation. The person can still export data, revoke permissions and use privacy controls. Mutual closure does not make the app undeletable.

Android uninstall cannot reliably trigger a message from the removed app. Do not promise uninstall detection, uninstall blocking or guaranteed final SMS. Any external heartbeat would be separate scope and could show only unknown status after inactivity.

## 25. Reliability and everyday recovery

Keep drafts and actionable state after process death. Reopening a started session offers Finish or Explain interruption. Prevent double taps from adding duplicate logs, consequences or messages.

Offline planning, personal logging, required local checks and existing history remain available. Clearly label speech/network or carrier unavailability. Reconcile queued actions against current rest, correction and recipient status before acting.

Handle midnight, timezone travel, month/week rollover, no-routine state, multiple sessions, restored backups, device restart, denied permissions, no storage and interrupted capture. Reminder delays are visible limitations rather than proof a person ignored a notification.

A release should migrate the old single-routine workspace safely. Preview migration where needed, preserve history and avoid activating new financial rules without accepted terms.

## 26. Representative acceptance journeys

| ID | Journey | Required result |
| --- | --- | --- |
| A01 | Describe gym plus flexible walking | Two editable routines, walking excluded from pledge |
| A02 | Log a personal walk with Quick Done | Self-reported history and day dot, no gym change |
| A03 | Complete pledged gym | Fresh accepted start/end results, no retained photos |
| A04 | Change only Wednesday | Same session identity and corrected reminder |
| A05 | Edit next week's recurring times | Future plan updates, old misses/history preserved |
| A06 | Change pledge amount | Prospective amendment and fresh acceptance, no silent retroactive rewrite |
| A07 | Shared allowance with gym/run | Combined group count, each session contributes once |
| A08 | Separate gym/run allowances | Independent counts and financial totals |
| A09 | Two allowed misses, four eligible misses at ₹500 | Total ₹1,000, two consequence entries |
| A10 | Retry failed SMS | No second consequence or duplicate event |
| A11 | Report illness | Explicit protected sessions, no related alerts or catch-up charges |
| A12 | Inconclusive photo | Unverified, retry route, related alert hold |
| A13 | Walk logged on gym-missed day | Both visible in detail and relevant filters |
| A14 | Expand coach while talking | Same context/transcript and uninterrupted state |
| A15 | Interrupt spoken reply | Playback and mouth stop immediately, microphone state clear |
| A16 | Read 17:05 and ₹1,000 | Natural English time and rupee wording |
| A17 | Missing English voice | Honest availability, text/prebuilt fallback |
| A18 | Friend opts out | Pending related sends stop, agreement status changes |
| A19 | Restore backup | Preview replacement, no photo import and fresh recipient confirmation |
| A20 | Request pledged closure | Pending until validated accepted friend's reply |
| A21 | Restart during started session | Resume correct session without duplicate start |
| A22 | Change timezone or cross a period boundary | No lost or duplicated accountability |
| A23 | Rapid taps or refresh | One recorded action with stable screen state |
| A24 | Deny optional usage/SMS/mic | Personal routine remains usable |

## 27. Physical-phone quality review

Review the actual Android 9 phone with readable light/dark screens, large text, keyboard, system navigation, slow frames, backgrounding, incoming call and low-memory recovery.

Audition all offered voices using personal name, encouragement, illness, time ranges, dates, rupee amounts and an interrupted reply. Check complete endings, no clipped first syllable, volume stability and no accidental audio overlap.

Review real character idle, greeting, listening, speaking, completion and rest. Check immediate interruption and no mouth movement after playback. Test with reduced motion enabled.

Test camera permission denial, cancellation, real selected activities, unrelated images, difficult lighting and interrupted capture. Verify temporary-media lifecycle. A blank-image test is not a measure of real workout recognition accuracy.

With a consenting friend and included SMS on both sides, test invitation, exact acceptance, eligible miss, total update, retry, correction, opt-out and closure. No test sends real messages without that explicit arrangement.

Inspect schedule changes, shared/separate allowance scenarios, period rollover and restores using deterministic rule tests. Functional automated tests do not establish voice quality or human usability.

## 28. Remaining decisions and feasibility gates

The Quick Done and allowance-scope decisions are confirmed. They must no longer appear as unanswered requirements.

Still evaluate actual voice provider and redistribution rights, free quota continuity, on-device dynamic speech quality, conversational understanding on Android 9, rig quality/performance and real activity assessment accuracy.

Product choices still needing concrete review include final voice identity/accent, precise reminder defaults, conversation/usage retention, optional financial cap UI, pause wording, and treatment of stale queued financial messages after long interruptions. These are not reasons to block independent planning work.

The current version is materially short of this scope. The gap matrix records existing foundations separately from unfinished user journeys. Next application build should follow review of the actual voice/motion audition, approved visual flows, accepted rule examples and migration approach.

## 29. Decisions that stay outside an AI reply

Rules determine which occurrence is being changed, whether it can move, the accepted rule version, allowance membership, financial amount and message eligibility. A language or speech model may propose an action, explain a result or ask a question. It cannot invent completion, mark an unverified photo accepted, waive a financial event or change agreed terms by generating text. Validate the proposed action and show the person the resulting change before applying it.

Use the selected session and verified local record for facts. The coach must ask when context or interpretation is uncertain. Structured forms remain available if free-text or speech understanding fails. Retain a non-sensitive action history sufficient to explain why a schedule or consequence changed, with private conversation retention handled separately.

## 30. Tradeoffs reviewers should examine

Photo context checks add friction and can be staged. Immediate deletion prevents later image disputes or raw start/end comparison. The chosen uncertainty rule avoids automatically penalising inconclusive captures but can be abused through repeated inconclusive checks. Surface repeated verification difficulty and offer help without inventing evidence of dishonesty. Changing this policy would require a new product/privacy decision.

Protected rest trusts the person's account. This is an intentional humane choice, not an automated illness test. Review the clarity of retrospective corrections and the distinction between prospective rest, pause and a previously sent financial summary.

A local app can be force-stopped, lose permissions, miss a background run or be removed. Neither missed app telemetry nor inability to contact the device proves a workout miss. SIM messaging and exact notification timing need explicit physical-device checks. A friend who never replies can leave mutual closure pending while the owner retains privacy and device controls.

Nice prerecorded speech can give common phrases personality, but a changing name, time or amount still needs a coherent dynamic voice. An impressive desktop rig can still perform poorly on an older phone. A good audition does not establish production licensing, offline speed, model accuracy or conversational understanding. Each needs a separate review before rebuilding.

