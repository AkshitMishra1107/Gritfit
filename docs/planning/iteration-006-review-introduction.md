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

