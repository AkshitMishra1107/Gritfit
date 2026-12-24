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

