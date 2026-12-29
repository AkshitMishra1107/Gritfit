# Gritfit Android review pack
## Intended product, current APK and remaining work
Review edition 006 · 23 December 2026

This pack is for the owner and an independent reviewer to assess the complete Android product before rebuilding. Application development and further voice/animation work are paused. The installed APK has not been updated to implement this specification.

Read the intended experience alongside the current-state gap matrix. Requirements, recommendations, existing code and verified outcomes are deliberately labelled. A planning prototype or unfinished study is not evidence that a feature works on a phone.

## How to review this pack

Read the decision record and current-build summary first. Then review the complete product specification, especially schedule editing, shared/separate allowances, personal versus pledged completion, voice and rest. Use the screen inventory to follow each journey. Finish with the gap matrix, tradeoffs and review worksheet.

The owner has accepted personal Quick Done with optional photos, fresh start/end photos for pledged sessions, user-selectable shared or separate allowances, and a rupee consequence for every additional eligible miss beyond the accepted allowance. These points are settled. iPhone is deferred.

The next product build should follow review of this scope, connected flows and an actual acceptable voice/motion audition. No production-readiness claim is made by this document.

## Current build snapshot

| Item | Observed state |
| --- | --- |
| Installable package | dist/gritfit.apk, version 0.4.0, package in.gritfit.companion |
| Device target | Android 9 minimum, ARM64 and 32-bit ARM release libraries |
| File size | 123,907,042 bytes, approximately 124 MB |
| SHA-256 | b97008ce55b1e2569afbd232f286d0550b24522a40c6ee516958120a801fe634 |
| APK recorded build time | 23 December 2026, 17:55 on the development laptop |
| Core architecture | Android interface with bundled local web UI, local Python rules, encrypted local workspace and bundled image models |
| Current coach | Rule-based intent branches and templated replies |
| Current speech | Installed Android recognition and text-to-speech services |
| Current animation | Original rendered character atlas frames and CSS effects |
| Current routine limit | One active commitment, one activity and a common time window for its selected days |
| Current pledge trigger | One fixed pledge alert per commitment and period |
| Current schedule controls | Creation and some missed-session moves, without a recurring schedule editor |
| Physical-phone feedback | App feels disconnected, planning gap is evident, voice sounds robotic, animation and transitions feel unsatisfactory |
| New release state | Product proposal only, no replacement APK built |
| Distribution | Local APK, GitHub pushes deferred, no Sites publication |
| New auditions | No new voice or character motion accepted, further work paused |

The historical build guide records 295 Python tests, 5 interface tests, 28 Android unit tests and 4 Android 9 emulator tests. Those 332 results concern the previous build. They do not validate the new multi-routine scope, recurring editor, shared allowances or desired voice and motion. The physical-phone feedback is direct evidence that functional checks were insufficient for the intended product quality.

No carrier SMS was sent during that documented verification. Actual activity recognition, two-phone SMS, installed speech quality, reminder reliability and sustained motion on the target handset remain unverified. This pack adds a source review, not a new full test run.

## The most important gaps

| Gap | Why it matters |
| --- | --- |
| No recurring schedule editor | People cannot maintain an ordinary changing week |
| Single commitment/activity model | Cannot represent pledged gym and flexible personal walks together |
| No shared/separate agreement groups | The latest allowance choice has no implemented data/rule model |
| Fixed period-level pledge alert | Does not implement ₹500 for each extra eligible miss |
| Robotic installed speech | Voice identity, expression and natural values do not meet the owner's expectation |
| Limited coach understanding | Speech-to-text plus rules does not establish rich personal conversation |
| Fragmented screen updates | Date, scroll, conversation and character state can feel disconnected |
| Discrete character animation | No approved finished continuous performance follows audio and interruption |
| Graph built from session records | Needs actual month dates, mixed-day truth and activity filters |
| Incomplete agreement lifecycle | Amendments, opt-out and corrections need complete flows |
| Schema migration | New routines must preserve old history and accepted terms |
| Real-phone verification | Emulator success does not establish camera, SIM, speech or motion quality |

## Original vision and subsequent decisions

The supplied Gritfit — Build Guide (from scratch).docx is a historical starting point. It proposed a hosted agent with paid/provider dependencies, card pre-authorisation, outbound calls, WhatsApp and the user's cloned voice. Later instructions materially changed the deliverable. Older repository documents sometimes describe that older server edition. Their existence does not mean those integrations work in the standalone APK.

| Original element | Latest Android direction | Review implication |
| --- | --- | --- |
| Card hold, release and capture | Real-world friend pledge, money handled outside the app | No automatic payment or card dependency |
| Paid model as the brain | Free essential local behaviour, optional no-cost online capability only if viable | Arbitrary human conversation remains a feasibility task |
| User voice cloning | App coach voice with selectable delivery | No cloning or replay of the user's recording by default |
| Escalation calls | Contextual in-app coach and optional spoken reminders | Outbound telephony is outside this release proposal |
| WhatsApp Business conversation | Phone UI and SIM-based friend SMS | Friend needs no Gritfit account or app |
| Gym partner attendance | Camera-based activity context for pledged sessions | Cult.fit or other gym partnerships are deferred |
| Screen-time pattern triggers | Optional private timing reflection | Does not prove a lie or create a money consequence on its own |
| Health Connect or geofence signals | Not required by the accepted phone-only photo flow | Optional future integration needs its own review |
| One fitness commitment | Multiple personal/pledged routines | Requires a new routine/session/agreement model |
| Virtual stakes in earlier local edition | Per-additional-miss rupee agreement | Must be clearly distinguished from actual money transfer |
| Hosted Postgres/Redis and services | Standalone local essentials | Runtime provider/hosting dependency cannot become mandatory |
| Annual-style contribution view | Selected month, one tappable day cell | Correct date aggregation is needed |
| Compulsory countdown in early layouts | No mandatory workout timer | Start/end check-in actions define the session flow |
| Goal deletion/uninstall alert | Friend-confirmed agreement closure, privacy remains accessible | A removed app cannot guarantee a final message |

The original principle of helping a person return after a miss is retained. The newer tone is explicitly understanding, supportive during illness or feeling low, and practical about changing a plan.

## Screen inventory for review

The inventory describes intended screens and panels, not a claim that each exists in the current APK.

| Screen or panel | Entry and main action | Required exit or alternative |
| --- | --- | --- |
| Welcome and name | First launch, enter preferred name | Continue without signup |
| Describe activities | Write or speak the desired week | Structured form alternative |
| Understood routines | Review parsed activity cards | Correct fields or answer clarification |
| Routine editor | Goal, reason, activity and location context | Save or discard draft |
| Weekly setup | Days, per-day slots and flexible routines | Clock/numeric entry and conflict help |
| Coach choice | Original character and real voice audition | Text/silent use if speech unavailable |
| Allowance mode | Shared group or separate groups | Explicit selected membership |
| Agreement terms | Amount, period, misses, moves and recipient | Skip pledge and use personal routines |
| Plan review | Review actual dates and rules | Return to edit individual parts |
| Today upcoming | See date and next activity | Change time or view detail |
| Today ready | Start the selected session | Explain changed plans |
| Today started | Finish the correct active session | Explain interruption |
| Today no session | Log flexible activity | View the next scheduled session |
| Session detail | Same occurrence from any entry | Return to source date/filter |
| Personal Quick Done | Log self-reported completion | Undo or optional camera check |
| Capture guidance | Activity-appropriate framing | Cancel or permission help |
| Start camera | Live fresh capture | Retake or cancel |
| Local assessment | Honest processing state | Retry or recover from failure |
| End camera | Fresh completion capture | Retake or return to active session |
| Completion summary | Result and updated record | Today or history |
| Unverified/retry | Reason and 24-hour review status | New capture or unresolved outcome |
| Missed check-in | Ask what happened and show deadline | Move, skip, rest or private discussion |
| Reason selection | Speak, type or choose a reason | Prefer not to say |
| Move one session | Concrete new slot | Preview or cancel |
| Weekly editor | Edit multiple routine/day/time rows | Review affected future dates |
| Schedule preview | Added/moved/removed sessions and reminders | Save, back or cancel |
| Protected rest | Select sessions or date range | Confirm explicit scope |
| Return from rest | Resume, extend or revise | Continue gentle recovery |
| Coach quick panel | Contextual short question and actions | Expand or dismiss |
| Coach full conversation | Same transcript and session context | Return to originating screen |
| Coach listening | Visible transcript/microphone state | Stop, retry or text |
| Coach action proposal | Exact editable schedule/rest change | Confirm or reject |
| Month graph | One cell per date and activity filter | Day detail |
| Day detail | All sessions and mixed outcomes | Session detail |
| Agreement overview | Accepted rules, membership and allowance | Ledger, amend, opt out or close |
| Friend invitation | Explain sharing and exact reply | Pending, failed or accepted |
| Pending agreement | Honest inactive/pending state | Retry, edit or continue personal use |
| Allowance ledger | Each excess miss and running total | Triggering session |
| Message detail | Prepared/queued/sent/delivered/failed/unknown | Retry or correction as appropriate |
| Amendment | Prospective terms and friend review | Await acceptance without rewriting history |
| Correction | Original and revised outcome | Agreed correction summary if already sent |
| Closure request | Final summary and friend request | Awaiting validated reply |
| Closure pending | Delivery/reply status | Privacy/export remain available |
| Mutually closed | Final factual summary | Archive or start another goal |
| Character and voice settings | Preview identity and real speech | Keep old choice if preview fails |
| Appearance and motion | Theme, readable size and reduced motion | Retain layout and control feedback |
| Reminders and audio | Quiet hours, frequency and spoken reminders | Mute without losing direct actions |
| Permissions and device readiness | Relevant camera/mic/usage/SMS/model state | Recovery to Android settings |
| Backup and restore | Private export and replacement preview | Confirm replacement or cancel |
| Privacy, help and reset | Data handling and recovery explanation | Export, revoke or reset locally |

## Review examples that must remain consistent

A person plans gym Monday, Wednesday and Friday with a pledge and walks flexibly. Logging a walk changes the walk history and activity dot. It never marks the gym session completed.

A person changes only Wednesday from five to six into seven to eight. The session keeps its identity, original period and accepted rule version. The old reminder is cancelled and the new slot appears consistently in all views.

A person changes next week's repeating gym schedule. History and existing misses remain. If the change also changes the accepted financial target, the agreement amendment is separately visible.

A shared gym/running group permits two misses each week at ₹500 per additional miss. After two gym misses and one running miss, the group has three eligible misses and ₹500 recorded. A fourth eligible miss adds another ₹500. Separate mode would calculate each selected group's allowance independently.

A person says they are unwell. Show the specific protected sessions before confirming rest. No related friend alert or delayed catch-up charge is generated for those sessions. A flexible walk remains optional.

An inconclusive end photo remains Unverified. The person can retry a fresh photo. The related financial alert stays on hold under the agreed review policy. The app cannot retrospectively inspect a deleted image.

A person opens the coach from a missed gym session and says “Can I go at seven thirty instead?” The coach asks morning/evening if ambiguous, shows the actual date and editable slot, and changes the session only after confirmation.

A voice reads 17:30 as “half past five in the evening” or “five thirty in the evening,” ₹500 as “five hundred rupees,” and 2 of 3 as “two of your three sessions.” It must not read raw timestamps, status codes or slash punctuation as conversational speech.

## What reviewers should challenge

Does the product help someone make a realistic week and return after a miss? Does adding a pledge help enough to justify the friction? Are flexible personal activities genuinely easy? Can users always understand the consequence before confirming an action?

Are schedule changes understandable without erasing history? Does the distinction between training changes and financial amendments feel fair? Can shared allowances and separate allowances be explained without a long tutorial?

Can real photo checks recognise the selected activities fairly enough? Is mandatory start/end capture acceptable for every pledged routine? Is the chosen uncertainty policy fair despite the possibility of deliberate inconclusive submissions?

Does the coach remember the relevant session and make a useful next step possible? Does speech sound pleasant over repeated daily use? Can a person interrupt naturally? Is offline behaviour useful and honestly described?

Does motion explain a change and preserve context? Does the character feel attentive without obstructing controls or becoming irritating? Does the same experience remain readable on a small Android 9 phone with larger text?

Do SMS consent, amendments, opt-out, correction and closure work through the entire lifecycle? What should happen after a long outage or an unreachable friend? Can another reviewer understand exactly which messages can leave the phone?

## Decisions still open

| Decision | Confirmed boundary | Proposal or work still needed |
| --- | --- | --- |
| Voice identity and accent | English app voice, warm/energetic, personal feel | Choose from actual audible samples |
| Offline dynamic speech | Essential app must remain free | Prove quality, speed and size on target phone |
| Optional Gnani | Candidate, no mandatory paid dependency | Verify account, ongoing allocation, rights and retention |
| Conversation understanding | Plain-language draft and confirmation | Establish supported offline language and optional online improvement |
| Reminder defaults | Respect user control and quiet hours | Set offsets, response cutoff and frequency after review |
| Agreement period | User chooses weekly/monthly | Display precise start/reset dates and timezone |
| Pause semantics | No erasure of prior actual misses | Review prospective protection and friend-facing wording |
| Corrections after sending | Cannot retract SMS | Agree correction summary and delivery display |
| Long-disconnected queue | No confusing stale message burst | Decide aggregation/reconfirmation policy before implementation |
| Retention | Photos temporary, reasons/private context not shared | Set explicit conversation and usage-summary retention |
| Optional exposure cap | No invented hidden cap | Decide whether to offer and how friend accepts it |
| Custom activity recognition | No fake verification | Confirm supported context and honest unsupported path |
| Final artwork and rig | Keep original Bumi, Pip and Nori identity | Approve continuous movement and speech performance |
| Migration | Preserve old history and privacy | Review how old single-commitment records become new routines |

## Independent review worksheet

For each issue, record an identifier, the relevant section/screen, a concrete example, why the proposed behaviour fails, a preferred alternative, priority and whether the owner accepts the change. Keep an optional recommendation separate from a missing confirmed requirement.

Useful categories are missing requirement, contradictory rule, confusing flow, unnecessary friction, free-service dependency, privacy problem, inaccessible layout, unreliable device behaviour and unverified quality claim.

| Review item | Reviewer notes |
| --- | --- |
| Essential daily journey | |
| Schedule editing and conflict handling | |
| Personal versus pledged activity | |
| Shared/separate allowance examples | |
| Financial corrections and period boundaries | |
| Photo fairness and uncertainty | |
| Rest and compassionate recovery | |
| Coach usefulness and remembered context | |
| Actual voice quality and pronunciation | |
| Character motion and navigation continuity | |
| SMS acceptance, failure, opt-out and closure | |
| Offline behaviour and Android 9 reliability | |
| Data retention, export and migration | |
| Most important missing feature | |
| Features that should be removed or simplified | |
| Conditions before another APK build | |

## Review artefacts and source references

The iteration 005 interactive flow at docs/planning/assets/iteration-005-connected-flow.html is an illustrative planning artifact. Some labels still describe choices that were pending at that time. The confirmed decisions in this review pack supersede those labels. It does not perform real camera, AI, speech or SMS operations.

The original character board and rendered character atlas establish identity references. A new desktop motion study was started but is unapproved and is not integrated into the APK. Voice generation work was started before the documentation-only instruction, but no new voice has been accepted or incorporated. Further audition work is paused.

Current implementation evidence is listed in the gap matrix. The original build guide, older server delivery map, previous planning iterations and Android installation guide remain historical reference material. Read their claims within their own scope and date.

The official Gnani pages listed in the product specification were read for provider research. Their initial free allocation and catalogue do not establish a permanently free production service or imply that Gritfit currently connects to an account. No payment setup or new provider account was completed.

## Approval boundary

Reviewing this document does not activate money transfer, send an SMS, publish a site, push GitHub changes or approve a voice provider. Application and audition work remain paused. The next phase should begin only after the owner reviews the findings and chooses the changes to implement.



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



# Gritfit Android implementation gap matrix, iteration 006

This is a source review of the current repository against the [iteration 006 product specification](iteration-006-android-product-spec.md). It is not a new device test or production-readiness assessment. It distinguishes current code from proposed behaviour. Historical test counts remain historical and do not validate the expanded scope.

App rebuilding and further voice/animation work are paused. Current user feedback specifically rejects the robotic quality of the installed voices. A source review can identify the speech mechanism but cannot judge an unheard new sample or claim the issue is fixed.

## Status meanings

Existing foundation means relevant code exists and should be retained/reviewed. Partial means a portion exists but the intended user journey is incomplete. Missing means the reviewed current path does not implement the requirement. Unverified means source or automated checks cannot establish the required physical-device quality.

## Release priorities

P0 covers the data/rule model and core connected journeys. P1 covers finishing the experience and physical-device validation. P2 covers optional refinements after the accepted essential scope. These priorities are implementation recommendations.

| Area | Current evidence | Gap against version 006 | Priority |
| --- | --- | --- | --- |
| Standalone local app | [FullAppActivity](../../android/app/src/main/java/in/gritfit/companion/FullAppActivity.kt), [LocalWorkspace](../../android/app/src/main/java/in/gritfit/companion/LocalWorkspace.kt), [offline API](../../backend/offline_api.py) | Existing foundation. Retain phone-only operation while expanding the schema and interface | P0 |
| Multiple simultaneous routines | [create/current/schedule](../../backend/commitment_v4.py) store one commitment and reject another active one | Missing mixed routines and independent goals. Need routine collection and stable occurrence model | P0 |
| Flexible personal activities | [creation validation](../../backend/commitment_v4.py) requires nonempty days and a same-day window | Missing schedule-free personal logging and flexible intention targets | P0 |
| Personal Quick Done | [session flow](../../web/app-v4.js) centres on camera start/end | Missing owner-confirmed lightweight self-reported completion and undo | P0 |
| Activity-specific pledge inclusion | [commitment pledge](../../backend/commitment_v4.py) belongs to the one commitment | Missing simultaneous personal/pledged membership and explicit routine badges | P0 |
| Shared versus separate allowance | [allowed_misses/period](../../backend/commitment_v4.py) belong to one commitment | Missing selectable agreement groups and separate membership accounting | P0 |
| Per-additional-miss amount | [tick](../../backend/commitment_v4.py) uses a commitment-plus-period alert key and one fixed amount | Missing incremental ledger. Third/fourth excess events must calculate independently and not duplicate | P0 |
| Full schedule editor | [plan](../../web/app-v4.js) displays schedule, [dispatch](../../backend/commitment_v4.py) exposes creation without a general recurrence editor | Missing visible recurring editor, effective date, review, conflict resolution and future materialisation | P0 |
| Single occurrence move | [outcome](../../backend/commitment_v4.py), missed-session form in [app-v4](../../web/app-v4.js) | Partial. Moves retain identity, but general pre-session entry, scope choice and unified preview need work | P0 |
| Per-day/multi-slot schedules | [create/schedule](../../backend/commitment_v4.py) uses one start/end for selected days | Missing varying day times, multiple slots and mixed daily activities | P0 |
| Overnight/timezone planning | [create/schedule](../../backend/commitment_v4.py) requires same-day positive duration | Missing explicit overnight end date and timezone travel choice. Must preserve original period ownership | P0 |
| Plain-language plan creation | [setup](../../web/app-v4.js) is a structured form, [coach](../../backend/commitment_v4.py) is rule matching | Missing routine extraction, targeted ambiguity questions and editable parsed confirmation | P0 |
| Shared session detail/context | [chosen/views/render](../../web/app-v4.js) select one current window | Partial. Need the same occurrence detail from every source, multiple sessions per date and reliable origin return | P0 |
| Today state presentation | [today/session/missed/rest](../../web/app-v4.js) exist | Partial. Extend for flexible personal logs, mixed routines, no-session days and graph/ledger coherence | P0 |
| Monthly date graph | [progress](../../web/app-v4.js) maps the latest 42 session records into cells | Missing actual month dates, inert padding, multi-session aggregation, filters and mixed-day truthful details | P0 |
| Pledged camera pipeline | [CameraAssessmentActivity](../../android/app/src/main/java/in/gritfit/companion/CameraAssessmentActivity.kt), [ActivityEvidencePolicy](../../android/app/src/main/java/in/gritfit/companion/ActivityEvidencePolicy.kt) | Existing local-model foundation. Real selected-activity recognition and actionable retry guidance need physical-phone assessment | P1 |
| Temporary-photo lifecycle | Bitmap capture/discard in [CameraAssessmentActivity](../../android/app/src/main/java/in/gritfit/companion/CameraAssessmentActivity.kt) | Existing foundation. Verify cancellation, process death, cache behaviour and no accidental export/log copies on actual device | P1 |
| Unverified outcome | [evidence/tick](../../backend/commitment_v4.py) keep review outcomes distinct and avoid automatic penalty | Existing foundation. Present review status/deadline clearly and preserve across new routine/agreement model | P0 |
| Honest evidence claims | [ActivityEvidencePolicy](../../android/app/src/main/java/in/gritfit/companion/ActivityEvidencePolicy.kt) evaluates context signals | Context checks cannot establish actual workout effort or anti-cheat certainty. No universal workout verification claim | P1 |
| Supportive recovery | [coach/outcome/protect_rest](../../backend/commitment_v4.py) provide reasons, moves and rest | Partial. Contextual panel, richer useful dialogue and confirmed editable action proposals need improvement | P0 |
| Protected rest | [protect_rest/tick](../../backend/commitment_v4.py) exempt protected windows | Existing foundation. Add per-routine scope, preview, return/extend flow and revised multi-group cancellation | P0 |
| Coach quick panel and expand | [coach](../../web/app-v4.js) renders a separate route | Missing shared-state panel expansion and preserved listening/transcript/session context | P0 |
| Personal conversational understanding | [coach](../../backend/commitment_v4.py) uses keyword/regex branches and templates | Partial task help only. No evidence of unrestricted natural conversation. Need context engine and honest offline/online capability boundaries | P0 |
| English speech recognition | [CoachVoice](../../android/app/src/main/java/in/gritfit/companion/CoachVoice.kt) uses Android service with partial/final events | Existing foundation. Physical-phone availability, interruption, network dependence and transcript correction need validation | P1 |
| Attractive distinct voice choices | [CoachVoice](../../android/app/src/main/java/in/gritfit/companion/CoachVoice.kt) selects installed voices by names with common fallback | Partial. Gender preferences can use the same voice. Audition actual distinct voices and explain availability | P0 |
| Warm/energetic speech | [CoachVoice](../../android/app/src/main/java/in/gritfit/companion/CoachVoice.kt) varies rate/pitch | Current parameters do not establish expressive natural delivery. Need actual audible quality gate | P0 |
| Prebuilt personal app phrases | [OfflineReminderVoice](../../android/app/src/main/java/in/gritfit/companion/OfflineReminderVoice.kt) relies on device TTS | Missing approved phrase library, provenance/rights record and coherent choice with dynamic voice | P1 |
| Natural numbers and times | [coach text](../../backend/commitment_v4.py), [speak](../../web/app-v4.js), [CoachVoice](../../android/app/src/main/java/in/gritfit/companion/CoachVoice.kt) | Missing consistent structured spoken-text layer for names, time ranges, money, dates and counts | P0 |
| Gnani optional provider | Current [CoachVoice](../../android/app/src/main/java/in/gritfit/companion/CoachVoice.kt) has no Gnani runtime path | Missing verified account/quota/voice/rights and credential architecture. Audition is separate from a free production dependency | P1 |
| Live arbitrary talk-back | Current speech-to-text plus rule response plus installed TTS | Partial pipeline. No validated low-latency contextual conversation, offline understanding or quota-safe optional service | P0 |
| Character identities | [original art](../../web/assets/coach-bumi.png), [Pip](../../web/assets/coach-pip.png), [Nori](../../web/assets/coach-nori.png) | Existing identity assets. Do not discard or replace casually | P1 |
| Smooth character motion | [v4.css](../../web/v4.css) uses discrete sprite positions and repeated bob/talk loops | Missing finished continuous state transitions and credible audio-following face motion | P0 |
| Connected screen transitions | [render](../../web/app-v4.js) replaces app markup, [v4.css](../../web/v4.css) supplies independent effects | Partial. Stable screen state, panel expansion, action-linked transitions and non-restarting updates need redesign | P0 |
| Dark mode and reduced motion | [settings/theme](../../web/app-v4.js), [v4.css](../../web/v4.css) | Existing controls. Review contrast, large text, keyboard, navigation overlap and new panels physically | P1 |
| Screen-time reflection | [UsageCollector](../../android/app/src/main/java/in/gritfit/companion/UsageCollector.kt), [UsageTimeline](../../android/app/src/main/java/in/gritfit/companion/UsageTimeline.kt), [coach](../../backend/commitment_v4.py) | Existing optional foundation. Multi-routine scope, clear incomplete-data messaging and private retention need review | P1 |
| Reminders/background work | [BackgroundWork](../../android/app/src/main/java/in/gritfit/companion/BackgroundWork.kt), [ReminderWorker](../../android/app/src/main/java/in/gritfit/companion/ReminderWorker.kt) | Periodic jobs exist. No exact-time delivery guarantee. Need edit cancellation, quiet-hours design and physical-device checks | P0 |
| SIM-based outbound SMS | [AccountabilitySms](../../android/app/src/main/java/in/gritfit/companion/AccountabilitySms.kt), [AccountabilitySmsWorker](../../android/app/src/main/java/in/gritfit/companion/AccountabilitySmsWorker.kt) | Existing foundation, unverified real carrier flow. Extend multi-group ledger and stale-event checks | P0 |
| Invitation and closure acceptance | [recipient_reply](../../backend/commitment_v4.py), [SmsReplyPolicy](../../android/app/src/main/java/in/gritfit/companion/SmsReplyPolicy.kt) validate JOIN/CLOSE | Existing foundation, unverified real two-phone behaviour. Extend group scope and amendment version binding | P0 |
| Recipient opt-out | [SmsReplyPolicy](../../android/app/src/main/java/in/gritfit/companion/SmsReplyPolicy.kt), [recipient_reply](../../backend/commitment_v4.py) accept JOIN/CLOSE only | Missing STOP/opt-out lifecycle and immediate pending-send cancellation | P0 |
| Agreement amendments | [pledge routes](../../backend/commitment_v4.py) support invitation/closure, one active commitment | Missing prospective rule versions, replacement recipient and shared/separate migration | P0 |
| Correction ledger | Existing rest and queue checks in [commitment_v4](../../backend/commitment_v4.py) | Partial. No full user-facing consequence corrections and already-sent correction summary journey | P0 |
| Delivery status honesty | [SmsDeliveryReceiver](../../android/app/src/main/java/in/gritfit/companion/SmsDeliveryReceiver.kt), [receipt route](../../backend/commitment_v4.py) | Existing foundation. Need readable ledger and actual SIM verification, with no read-receipt claim | P1 |
| Local private workspace | [LocalWorkspace](../../android/app/src/main/java/in/gritfit/companion/LocalWorkspace.kt) uses app-local encrypted storage and preserves unreadable data | Existing foundation. New schema migration and multi-routine state need correctness tests | P0 |
| Backup/restore | [backup UI](../../web/app-v4.js), [restore](../../backend/commitment_v4.py) | Existing single-commitment foundation. Extend model, preview and fresh friend acceptance without replaying alert authority | P0 |
| Closure/offboarding | [closure UI](../../web/app-v4.js), [closure routes](../../backend/commitment_v4.py) | Partial. Add routine-level archive, grouped agreement closure and unavailable-friend states without blocking privacy | P1 |
| Uninstall alert | No dependable self-uninstall callback path | Platform limitation. Document honestly rather than promising a feature | P1 |
| Real Android 9 quality | [historical verification](../ANDROID_PHONE.md) records emulator and unit checks | User feedback shows design/interaction shortcomings. Physical-device motion, voice, camera and SMS remain release gates | P0 |

## Work ordering

First fix the routine/session/agreement model and its migration plan. Confirm the normalised period/allowance calculations with shared and separate examples.

Next complete the schedule editor and one connected journey across Today, My plan, Progress and coach. Preserve history and state through edits, rest, interruptions and retries.

In parallel, review actual voice and character audition quality. Do not let a good prerecorded sample imply solved arbitrary speech or phone rendering. Approved assets need their provider, generation method and usage rights recorded.

Then extend local camera, SMS lifecycle, settings and backup functionality to the new model. Resolve real-phone failures before calling the redesigned release ready.

## Evidence limitations

This document is based on source review. It did not run new app tests, contact a friend, send SMS, activate billing, use a Gnani account or measure photo-recognition accuracy. The current planning HTML remains a simulated review artifact.

The existing documented 295 Python, 5 interface, 28 Android unit and 4 emulator tests cover the previous build. They must not be reported as tests of mixed routines, shared allowances, schedule editing or newly auditioned voice/motion. Those features need their own targeted acceptance checks after implementation.

## Decisions now settled

Personal activities support Quick Done with optional photos. Pledged activities require live start/end photo checks. Users choose shared or separate allowances. The per-additional-miss rule applies independently inside each chosen accepted agreement group.

Open feasibility items remain voice/runtime availability, continuing free service conditions, asset redistribution permission, low-latency conversation quality, Android 9 performance and real activity-context assessment. See the specification's final sections for remaining product defaults and physical-device review.

