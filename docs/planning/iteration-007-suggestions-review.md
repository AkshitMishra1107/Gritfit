# Gritfit Edition 007 suggestion review

Review of the supplied 17-page PDF against confirmed owner choices and Edition 006. Prepared 24 December 2026. Status is analysis for discussion. Application development and further voice/animation work remain paused. No new suggestion is approved by this review alone.

## Overall assessment

Edition 007 improves the structure of the plan. It adds explicit states, guided coach actions, reminder recovery, measurable quality checks and a practical pilot. It also contains proposed policy changes and release-order conflicts that should be resolved before it becomes the next approved specification.

The strongest additions make existing intentions testable. The most consequential additions change who assesses completion, what the friend learns, how illness is treated, and when financial messaging becomes active. Those require separate owner decisions.

I recommend retaining the confirmed Edition 006 boundaries while adopting the useful planning detail selectively. Preserve the original PDF and keep this review separate from it.

## What remains confirmed

Personal activities support Quick Done with optional photos. Pledged sessions require fresh in-app start/end photos with temporary processing. Users choose shared or separate allowances. Each additional eligible miss beyond the accepted allowance adds the agreed rupee amount.

Gym can be pledged while walking is flexible and personal. A completed personal walk does not complete a different pledged session. Rest for illness or feeling low must be understanding and suppress related consequences and friend alerts. The friend has no app requirement and is involved through accepted SMS terms. The coach uses app voices, English and tap-to-talk. The app must remain free for essential phone-only Android use.

The owner has asked to review documentation before restarting the build. Voice and motion must be acceptable in an actual audition before they are treated as solved.

## Suggestions worth carrying forward

| Edition 007 item | Recommendation | Detail needed |
| --- | --- | --- |
| Personal reason resurfaced at recovery, pages 1 and 6 | Adopt with adjustment | Gentle and optional. Suppress when illness/rest is known. Avoid making a person disclose a reason before receiving help |
| Recovery rather than a streak as success, pages 1 and 10 | Adopt the principle | Keep the requested month dots. Define the calculation and show unresolved recovery episodes |
| Explicit session state table, page 4 | Adopt with correction | Separate reschedule history from lifecycle state. Include cancelled, expired and correction behaviour |
| Optional reason stored verbatim, page 5 | Adopt | Provide an ordinary edit control and generic coach language if blank |
| Guided coach intents, page 9 | Adopt as the dependable action set | Keep natural language and speech as entry routes. Clarify unsupported requests without pretending to understand them |
| Exact alarm/reminder recovery, page 10 | Adopt device-aware requirements | Appropriate scheduling and fallback, reboot/edit rebuild, permission handling and a test reminder |
| Phone readiness help, page 10 | Adopt | Show actual device state. Do not demand every battery exception or imply guaranteed delivery |
| Prebuilt plus dynamic voice paths, page 11 | Adopt the evaluation plan | Actual quality, licensing, offline performance and continuing free operation still need proof |
| Ten-line voice audition and repeated use, page 11 | Adopt | Include Indian names, times, rupees, interruptions, warm rest and energetic encouragement |
| One character state-machine sample, pages 11–12 | Adopt | Keep original identity. Review actual movement and interruption with real audio before choosing a tool |
| Pure versioned rules and golden examples, page 12 | Adopt | Rules independently validate model proposals and produce the same outcome across interface implementations |
| Safe migration and change log, pages 4 and 12 | Adopt | Preserve history, old accepted terms, reminders and private records |
| Friend data consent/deletion, page 12 | Adopt | Do not send operational summaries before acceptance. Explain number retention and opt-out |
| Friend chooses per-miss updates or a digest, page 8 | Adopt as an explicit setup choice | The person and friend need matching accepted expectations, timing, exceptions and correction rules |
| One summary after an outage, page 8 | Adopt with reconciliation | Cancel invalid events first, compute incremental amounts once, and keep invitation/closure separate |
| Small voluntary pilot, page 16 | Adopt after owner testing | Proposed sample sizes and targets are hypotheses, with explicit consent and minimal export fields |

These are recommendations. Several refine requirements already present in Edition 006 and should not be presented as newly discovered implemented capabilities.

## Changes I would not adopt automatically

### A universal minimum workout duration

Edition 007 proposes that an end photo count only after 70 percent of planned time and at least 20 minutes. This is a new completion restriction. Removing a visible countdown does not remove the effect of the time restriction.

A ten-minute pledged walk would become impossible to finish within its own plan under a 20-minute floor. A person starting a one-hour session late could have an earliest finish after the planned close. A shorter legitimate session might become Unverified even with relevant photos. Waiting with the app open does not establish effort.

If wanted, use an optional routine-specific elapsed-time rule shown in the agreed terms, with no floor longer than the planned session. Define late start, paused/interrupted activity, early finish, deadline extension and clock changes before implementation. My recommendation is to keep the initial photo rule and review suspiciously immediate completions as a private product issue until an elapsed-time policy is explicitly accepted.

### Friend confirmation after repeated Unverified results

The owner previously wanted completion evidence assessed by the app and friend contact limited to the agreed missed-session summary. Edition 007 adds the friend as an assessor after a proposed threshold of three uncertain sessions.

That changes the evidence and privacy agreement. A friend cannot review deleted photos. Their reply could only be a separate attestation, not an AI verification or image review. An absent reply must not silently turn technical uncertainty into a financial miss.

My recommendation is repeated-capture help, activity/model readiness checks and an honest unsupported path first. If friend attestation is desired, make it a separately accepted optional workflow with exact scope, expiry, consequences and a distinct completion label.

### Capping illness or protected rest

The previous owner direction explicitly prioritised rest and no related friend trigger when unwell or low. A cap plus automatic friend notification changes that direction.

Keep rest available without a health test or automatic financial penalty. Repeated use can prompt a private plan review. A count-only disclosure still tells the friend something beyond the previous missed-session-only scope and must not be added implicitly.

My recommendation is no illness cap and no automatic rest-count sharing in the baseline. Any agreed accountability summary that includes exemptions needs a separate explicit decision.

### UPI Settle up

Opening a chosen UPI app is a plausible convenience, but it adds payment-related handling to a release previously centred on an external private agreement. The app would need the friend's confirmed payment address, explicit amount and payee review, cancellation handling and a partial-payment/correction model.

An external app return is not enough to label money bank-verified. Google Pay's developer guidance says transaction results should be checked through the payment service provider before fulfilment. A generic private settlement link does not supply that reconciliation.

Recommend deferring this button. A self-reported external settlement entry is simpler if a ledger record is useful. Do not activate or test a real transfer during product planning.

Reference — [Google Pay transaction response guidance](https://developers.google.com/pay/india/api/web/googlepay-response).

## Release order needs revision

The phased approach is useful as an engineering sequence. It is not approval to ship a partial product or remove confirmed requirements.

The proposed v0.5 includes real pledge messaging while opt-out, corrections, amendments, closure and backups appear partly in v0.6. Yet the gap table itself places STOP in v0.5. A person must be able to understand, stop and correct the agreement from the first release that enables it.

The earlier owner's requirement also puts actual voice/motion review before rebuilding. Moving all personality work to v0.7 would leave that quality decision too late.

Recommended order follows these dependencies.

1. Review the complete product rules, a real voice/motion sample and the connected interaction direction.
2. Implement and test the routine/session/agreement model, schedule editing and reminders as internal milestones.
3. Complete personal logging and the photo/recovery/rest flows with month history.
4. Before enabling any real pledge messaging, finish acceptance, incremental calculation, STOP, corrections, amendments, closure and failure states.
5. Test the integrated Android app on the target phone, then conduct the voluntary pilot.
6. Add optional conveniences only after their decisions and feasibility checks are settled.

Shared and separate allowances remain in the accepted overall scope. An internal milestone with one group can be useful, but it must be labelled incomplete until both modes and their migration paths work.

## Contradictions and missing definitions inside Edition 007

| Issue | Why it needs correction |
| --- | --- |
| Natural-language setup is placed in Later while onboarding still describes interpreting a week | Specify whether the first accepted version has a bounded parser or structured setup. Do not imply unrestricted understanding |
| Voice/motion moved to v0.7 but first-use flow needs approved voices and the owner requested auditions before rebuilding | Review sample early, then decide integration milestones |
| v0.5 real SMS versus later STOP/corrections/closure | Complete the necessary lifecycle before activation |
| Unverified retry can lead to Completed while past dates cannot receive new pledged completion | Define what a retry can establish and its temporal limit. A new photo tomorrow cannot prove yesterday's workout |
| Moved is shown as a state but an occurrence can also be upcoming, started or completed after a move | Store move as an event/current slot change, with one lifecycle state |
| Pending, skipped, cancelled and corrected outcomes need distinct rule treatment | Define which consume allowance, which end reminders and which invalidate queued messages |
| Reason must show before asking what happened, but illness should suppress it | Use known context or a neutral first check-in, then show the reason gently if appropriate |
| A session ID is declared unique for consequences | Also preserve agreement version, period attribution and correction history without creating duplicate charges |
| Personal optional photos may be inconclusive | Quick Done must remain a valid self-report for personal activity without inheriting pledge penalties |
| Repeated Unverified threshold is per period while groups can be shared/separate | If ever accepted, define the grouping, count/reset rule and treatment of technical failures |
| Changing a period or group membership | Specify pending amendments, sessions already moved and accepted effective dates |
| Digest preference and quiet hours | Specify sending time, period timezone, pending corrections, opt-out and closure requests |
| Count-only protected-rest disclosure versus health information never leaving | State exactly what is shared and get explicit agreement |
| Store fallback mentions WhatsApp | SMS was the chosen channel. WhatsApp is a new alternative proposal, not a replacement already approved |
| Smaller/on-demand models versus offline essential use | Models required for pledged checks must be ready before such sessions are enabled. An unavailable download is a technical state |
| The data model stores a change log | Set its retention/export rules separately from private conversation and temporary media |

## Measuring recovery properly

Return time is a useful addition, but it needs a reproducible definition. Keep the requested monthly activity graph as the ordinary daily view.

A proposed recovery episode begins with the first eligible miss after a completion. Consecutive misses before the next completion belong to the same episode. It ends at the next relevant completion of the same routine. This avoids treating one return as several independent successes.

Define whether the measure uses elapsed hours or calendar days, exclude the exact protected-rest intervals consistently, and disclose completion sources. Show ongoing episodes as still awaiting return. Do not remove them from sight while displaying only a favourable median of completed recoveries.

A completed walk from another routine cannot end a gym recovery episode. If a routine is archived or its agreement closes, show that separate outcome rather than inventing a completed return.

The two-day target in Edition 007 is a pilot hypothesis. It is not a validated success threshold. A group of about ten users can reveal usability problems but does not establish broad effectiveness.

## Reminder and distribution checks

The reminder proposals are valuable. Android documents exact alarms for appropriately time-critical user-facing work, with permission and version-dependent behaviour. Scheduling, permission readiness and notification delivery should be recorded separately. Recreate relevant future alarms after edits/reboot/timezone changes and retain a usable fallback when permission is unavailable.

Neither an exact alarm API nor a battery-settings guide guarantees a visible notification or a timely user response in every phone state. A reminder quality target should define its tolerance, device state and denominator. A late reminder must not be treated as proof someone ignored it.

Reference — [Android alarm scheduling](https://developer.android.com/develop/background-work/services/alarms).

Edition 007 is right to raise Google Play SMS restrictions. Its wording should be conditional, not a prediction that review will definitely fail. Google lists permitted uses, exceptions and a declaration/review process. Eligibility for this app has not been established.

The owner currently wants a shareable Android APK using SIM SMS. Continue treating that as the current distribution plan. A Play-specific edition using a prefilled message would have different guarantees and needs separate approval. Sideloading does not itself solve recipient consent, SIM availability, permission denial or delivery.

Reference — [Google Play SMS permission policy](https://support.google.com/googleplay/android-developer/answer/10208820?hl=en).

## Technical candidates and proposed budgets

Rive, Jetpack Compose, an improved WebView, Piper and Kokoro are candidates for evaluation. Naming one in a document does not establish its asset workflow, licensing, Android 9 integration, expressive quality or runtime performance. No candidate is selected by this review.

A small comparison of one connected journey is more useful than building two whole interfaces. Measure retained state, input/keyboard handling, back navigation, accessibility, rendering and interruption using the same session data and character/audio sample.

The under-70-MB, under-two-second and no-visible-frame-drop goals are proposed budgets. Establish a real baseline first. Per-architecture packaging can trade one universal APK for separate downloads. A neural voice, animation runtime or mandatory model may add size. On-demand downloads change first-use offline readiness. Document those tradeoffs rather than calling the existing 124-MB package a functional defect solely because of a newly proposed target.

Performance observations should identify the physical handset, warm/cold start definition, installed voice/model state and any first-run downloads.

## Priority and approval classification

Edition 007 calls several additions gaps even though they are not yet approved requirements. In particular, a missing 20-minute gate or missing rest cap is an unimplemented proposal, not automatically a defect.

Use these categories in the next merged document.

- Confirmed requirement that the current APK is missing.
- Refinement that makes a confirmed requirement testable.
- Optional new feature awaiting owner acceptance.
- New restriction or privacy disclosure awaiting separate acceptance.
- Feasibility or external policy check.
- Pilot target requiring measurement.

Keep existing confirmed requirements from Edition 006 unless explicitly changed. Approval of helpful engineering detail must not silently approve rest limits, friend photo assessment, UPI settlement or postponed voice quality.

## Suggested decisions for the next review

| Decision | My recommendation |
| --- | --- |
| Reasons and recovery measure | Accept as gentle optional support and a defined secondary metric |
| Guided intents, shared state, change log and golden examples | Accept |
| Reminder/device readiness and voluntary pilot | Accept with measured limits |
| Minimum duration | Do not impose a universal 20-minute floor. Discuss routine-specific rules separately |
| Repeated Unverified | Private help first. Friend attestation only if explicitly accepted |
| Illness/rest cap | Keep protected illness/rest uncapped in the baseline |
| Rest-count sharing | Keep private unless separately agreed |
| Friend message frequency | Offer per-miss or period digest with accepted timing |
| UPI launch button | Defer |
| Voice/motion quality | Audition and decide before restarting the full rebuild |
| Shared/separate allowance staging | Internal milestone order only, both remain required overall |
| App distribution | Retain current shareable APK direction and separately evaluate any Play edition |

## Review boundary

The supplied Edition 007 PDF is unmodified. This note is an independent comparison and recommendation, not an updated approved specification. No app code, voice implementation, SMS settings, payment flow or deployment changed. The build pause remains in force.

