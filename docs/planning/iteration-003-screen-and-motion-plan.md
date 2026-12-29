# Iteration 003 — complete screen and motion plan

Interactive review source: [30-page UI proposal](assets/iteration-003-ui-proposal.html). This is an inline design fragment, not an installed app. It includes light/dark appearance, a shallow curved date strip, the four-tab pill, selectable character motion sketches, tap-to-talk states and the full session/closure screen set. Examples contain no real user records, images, microphone input, AI inference or SMS sends.

Character sketches demonstrate motion states only; they do not replace the three saved 3D-style character concepts or constitute final production animation assets.

## Review findings to carry into the build specification

### App-wide transitions requested by the owner

- Page changes: brief fade with a small directional move; target roughly 180–240 ms, validated on Android 9 hardware.
- Bottom sheets: restrained slide/fade for missed reasons, rest choices and confirmations; dismissal preserves the user's context.
- Calendar: shallow U-path, gentle entry from above, swipe and centre snap; no steep tilt or excessive bounce.
- Navigation: selected pill/colour transition, visible active state and subtle press feedback.
- Cards and charts: small action feedback and meaningful result transitions, never decorative fake data or blocking delays.
- Coach: brief greeting, restrained idle, listening/processing/speaking states and gentle rest; no repeated unsolicited audio at every navigation.
- Honour device reduced-motion settings and the app setting. Keep actions available immediately and avoid continuous expensive effects.
- The prototype includes a page fade/move, date entry, button feedback, theme changes and schematic character motion. Final native transitions and finished character animation remain implementation work after design approval.

- Start/end visual comparison requires keeping the start capture temporarily until the final assessment, or retaining only explicitly agreed non-image features. Deleting each photo immediately after its individual analysis prevents a later raw-image comparison. The owner must choose the temporary lifecycle before implementation.
- Evidence-uncertain, protected rest, monitoring unavailable and actual miss are separate states. Unknown evidence or missing telemetry never proves dishonesty or automatically establishes a payment claim.
- Goal closure follows Active agreement → Closure requested → Awaiting friend acknowledgement → Confirmed closed. A real recipient acknowledgement is required; the owner cannot simply approve on their behalf.
- Friend acknowledgement closes the accountability agreement. Android still allows uninstall; an app cannot reliably receive its own removal broadcast. Local privacy/data controls cannot be guaranteed by, or made dependent on, an unreachable recipient.
- Any optional external heartbeat can report only no check-in/status unknown, not proven uninstall. It cannot turn loss of connectivity into an exercise miss.
- Automatic friend messaging, recipient authentication/opt-out and carrier cost remain open. This proposal does not introduce a paid service or promise delivery.
- Queued, sent, delivered and unknown are distinct. Recheck rest exemptions immediately before sending; never release stale protected-session penalties when rest ends.

Status: design proposal for review. Application implementation remains paused. This document adds to iteration 002 and supersedes older timer, gallery-upload and own-recording-as-default proposals. No production-readiness or real-phone verification claim is made. Do not push to GitHub until the owner requests it.

## Product contract

Gritfit helps a person keep an exercise commitment, understand why sessions are missed and honour an agreed real-world pledge with a friend. Its essential workspace runs on an Android 9 phone without a laptop, signup or paid API dependency. Automatic friend messaging and recipient verification remain unresolved service/permission decisions.

- Support gym, hostel/society gym, home exercise, walking, running and custom activities.
- Keep four primary tabs: Today, My plan, Progress, You. Coach conversations open from the relevant Today/session state.
- Keep the commitment, schedule, personal reason and pledge visible. Money never moves through the app.
- No workout countdown or compulsory timer. Capture times can describe a check-in without imposing a workout duration requirement.
- Latest evidence rule: in-app camera-only start/end photos, activity-aware AI assessment and temporary image processing. No gallery or shared-file completion route.
- English tap-to-talk; offer male/female app voices with warm and energetic delivery. The default is the app's voice, not the user's recording.
- Three selectable characters: Bumi the capybara, Pip the orange and Nori the sprout. Voice choice is independent of character choice.
- Ask about a missed window before applying the chosen flexibility policy. Two consecutive actual misses can trigger supportive coaching.
- Illness or feeling low can protect today, two/three sessions or a selected period. No related pledge alert, screen-time challenge or later catch-up penalty.

## Visual system

### Shared appearance

Use a quiet light-grey canvas, white opaque cards, bold dark type and deeper contrasting orange. Avoid identical cards for unrelated information: session action, agreement, chart and conversation each need a distinct useful structure. Use one main action per screen and expandable secondary explanations.

Candidate colours to contrast-test, not final approved tokens:

| Role | Light | Dark |
| --- | --- | --- |
| Canvas | `#F4F4F2` | `#121416` |
| Raised card | `#FFFFFF` | `#1D2227` |
| Main text | `#181818` | `#F5F5F2` |
| Secondary text | `#666666` | `#ABB4BC` |
| Main accent | `#C84622` | `#FF8A5B` |

Use dark ink on the bright dark-mode accent when needed for contrast. Validate actual text/icon contrast instead of assuming every orange/white combination works. Use restrained shadows for floating navigation and sheets; ordinary content can be separated by spacing and surface tone.

The reference's exact font is unidentified. Use a clean, locally bundled sans-serif with readable dates, medium-weight labels and large tightly spaced numerals only where the number is meaningful. Do not invent calories, health scores or body ratings to fill space.

### U-shaped date strip

- Selected date settles at the shallow lowest point in the centre. Adjacent dates sit progressively higher toward the edges.
- Horizontal swipe changes the date; tapping an adjacent date centres it. Snap gently, without exaggerated 3D rotation or a deep bowl.
- Use a modest vertical curve, clear selected weight and quieter neighbouring dates. Do not fade essential text below readable contrast.
- Show weekday above day number. Show full date/month access nearby.
- The strip selects a date, not a status. Completed, actual miss, moved and protected rest use symbols/text as well as colour.
- Opening a month reveals a regular month grid; the U shape belongs to the compact daily strip.
- Reduced motion changes date immediately with no travelling animation.

### Floating navigation

A compact rounded pill near the bottom, with four recognisable icons and readable labels. Orange selected circle/pill follows the active destination. Preserve Android gesture/navigation safe space. Keep the bar above content with sufficient bottom padding; never cover a confirmation button or a microphone control. Hide or simplify it on camera and focused conversation sheets where accidental tab changes would lose work.

## First-use screen sequence

| Screen | Primary content | Main action | Important states |
| --- | --- | --- | --- |
| Welcome | Short promise, animated character greeting, no signup requirement | Get started | Reduced-motion greeting; muted audio by default |
| Name and activity | Name, activity type, place type | Continue | Empty/invalid name; custom activity |
| Goal and reason | Concrete goal and personal reason | Save my reason | Optional personal detail; no forced emotional disclosure |
| Schedule | Days, planned time window, date/calendar and clock-face or numeric time selection | Set my schedule | Rest days; invalid window; empty day selection |
| Flexibility | Allowed actual misses, same-day/other-day rescheduling, response cutoff | Choose my rules | Exact examples of what counts as a miss |
| Coach choice | Bumi/Pip/Nori preview, male/female voice, warm/energetic sample | Choose my coach | Voice unavailable; silent preview; download/connection limitation |
| Pledge setup | Optional amount presets/custom rupees, agreement period, threshold and friend | Review pledge | Recipient unconfirmed; messaging unavailable; no automatic money collection |
| Agreement review | One plain-language rule summary, rest exemptions, alert limit and message preview | Confirm my plan | Changes before activation; pending friend acceptance |
| Just-in-time permissions | Camera on first capture, microphone on first talk, optional usage access and reminder permission when selected | Enable selected feature | Denied, unavailable, revoked, settings return |

Do not request every permission in a single wall at first launch. Starting the workspace must not imply all optional features are operational.

## Today and session screens

| Screen/state | Layout and main content | Primary action | Secondary route |
| --- | --- | --- | --- |
| Today — planned | Compact header, U-shaped date strip, selected session action card, weekly consistency and pledge summary | Start session | Change plans; open commitment |
| Today — rest day | Same calendar shell, a clear rest state, next planned session | View next session | Revise future schedule |
| Session detail | Activity/place, planned window, evidence policy, commitment reason | Start check-in | Change plans before starting |
| Start capture | Camera-first surface, activity-aware framing guidance, capture/retake | Use this capture | Cancel safely; camera help |
| Session in progress | Start capture accepted as recorded, current activity, simple completion control; no workout countdown | Finish session | Explain interruption; take rest |
| End capture | Fresh camera capture and concise contextual guidance | Submit check-in | Retake or cancel |
| AI assessing | Clear processing status and temporary-media explanation | Cancel assessment | Retry if processing fails |
| Check-in recorded | Activity, capture timestamps and an honest assessment label | Return to Today | Correct an accidental action |
| Retry needed | Specific actionable capture guidance, without an accusation | Retake photo | Explain camera/lighting issue |
| Unable to assess | Uncertainty clearly stated, activity/model limitation if known | Try another capture | Follow the agreed evidence exception path |

A check-in recorded by the app is not independent proof that a whole workout occurred. AI must not grade sweat, muscle pump, attractiveness, body shape or honesty. A walking/home session must not require a gym background. The treatment of an inconclusive check-in for pledge counting is still an open product decision.

## Missed-session and recovery screens

| Screen | Primary content | Main actions | What must not happen |
| --- | --- | --- | --- |
| Window ended | Planned window and a neutral question: “How did your session go?” | Completed / later today / another day / skip / need rest | Immediate shaming or an unexplained money alert |
| Private reason | Work/study, travel, forgot, timing, unwell, low, other, prefer not to say | Speak or select a reason | Forced health details or sharing reason with friend |
| Later today | A specific new slot using the time picker | Confirm new slot | Endless “later” without an agreed cutoff |
| Another day | Date picker, available slot and the applicable move allowance | Move this session | Creating a second copy counted as a second miss |
| Allowed skip | Remaining allowance and precise effect on the agreement | Confirm skip | Hiding the next threshold behind vague language |
| Coach intervention | Context of two consecutive actual misses, personal reason and a gentle next question | Talk / move time / smaller plan / rest | Generic pressure, insult, accusation or repeated nagging |
| Screen-time reflection | Relevant app-use totals only for the complete planned window, phrased as context | Talk about timing or distraction | Calling the person a liar, claiming all Instagram use is leisure, or escalating money based on usage alone |
| Protected rest | Today / next two / next three / custom dates, affected sessions and clear protection | Pause and rest | Counting these sessions as actual misses |
| Rest end check-in | Resume, extend rest or revise the plan | Choose next step | Deferred stake alerts for protected sessions |

Reasons such as illness or feeling low take priority over a screen-time prompt. Someone may use Instagram while resting. Rest is trusted self-report; do not try to disprove it with phone usage or photos.

## Voice conversation screen

Show one character at an appropriate conversational size, the coach's short question, a large microphone button and a visible transcript area. Tap starts listening; another tap stops it. The person can interrupt speech, replay a reply or switch to text.

Required states: ready → listening → processing → speaking → next action. Include permission denied, recognition unclear, no speech detected, unavailable voice and offline/quota-limited states. No hidden always-on microphone. Do not play a greeting on every tab change.

Before changing a schedule, entering rest or changing a pledge, show a short confirmation of what the app heard. A transcription mistake must not silently change the person's commitment. Speech and text fallback capability must be honestly differentiated from a fully conversational model.

## My plan and pledge screens

| Screen | Content | Main action |
| --- | --- | --- |
| My plan | Goal, weekly schedule, personal reason, pledge and flexibility as separate readable sections | Edit future plan |
| Commitment editor | Activity, days and window with prospective-only rule change summary | Save future changes |
| Pledge detail | Amount, period, allowed actual misses, exact trigger, recipient agreement and alert state | Review/change agreement |
| Friend setup | Name/number, what will be shared and how acceptance works without Gritfit | Invite/request acceptance |
| Friend pending | Clear unconfirmed status; app must not imply protection/enforcement is active | Review pending agreement |
| Alert review/history | Triggering actual misses, rule version and queued/sent/delivered/unknown/failed status | Correct an error or inspect status |
| External-payment record | Optional reported settlement only, if included in the agreed scope | Record a payment reported outside Gritfit |

Friend alerts include only the agreed missed-session/pledge summary, not photos, reasons, health/mood information, transcripts or screen-time details. Deduplicate alerts; disabling/replacing a friend or protecting a session must stop stale pending sends. A successful handoff to an SMS API is not proof the recipient read the message.

## Progress and You

### Progress

Week/month calendar or heatmap, actual completed/recovered/rest/missed counts, a simple consistency view and dated records. Select a date to inspect its non-image result and edit history. No saved photo thumbnails. Future sessions are not missed. Rescheduled sessions retain their original identity and are not counted twice. Empty history should invite a first session, not display invented metrics.

### You

Name → coach/voice choice → Light/Dark/Follow phone → motion/audio preferences → rest controls → quiet hours and reminders → optional usage permissions → friend/pledge agreement → temporary-media privacy → backup/restore → goal closure/offboarding.

Backup contains permitted non-image records and never temporary workout photos. Restore requires an explicit summary and confirmation before replacing local progress. Reset offers backup first and clearly separates local-device data handling from the status of a friend agreement.

## Friend-confirmed goal closure and offboarding

The owner asked for friend confirmation before a pledged goal is marked mutually complete and the accountability arrangement is closed.

Proposed flow: request goal closure → review period/session/pledge summary → notify agreed friend through the chosen channel → awaiting confirmation → friend confirms or asks to discuss → mutually closed summary.

- Pending confirmation is an explicit screen/state, not a fake completed goal.
- A closure request is not an automatic money demand or proof that a reported payment occurred.
- The friend receives the agreed summary only and does not need the app. Acceptance/identity verification via SMS reply or a lightweight confirmation route is unresolved.
- Keep acknowledgement, delivery and the person's request as distinct records. Provide an explanation if the friend cannot be reached.
- Mutual agreement closure can wait for acknowledgement. Privacy controls, permission revocation and export must remain available; do not design an undeletable or coercive app.
- Android does not give an app a reliable opportunity to send its own uninstall alert. Do not claim that uninstall can be blocked or that a message will definitely be sent at removal.
- An external check-in/heartbeat service could identify prolonged absence, not prove an uninstall. Its honest message would say the app has not checked in and status is unknown. That is a separate service/consent/cost design, not a guaranteed phone-only feature.

## Character and motion map

All three characters share the interaction contract and can use any offered voice. Final animation requires real prepared assets/rigs or animation frames; a static concept image alone is not a finished animated coach.

| State | Motion and expression | Audio/control rule |
| --- | --- | --- |
| App welcome | Brief wave, blink and small body movement | Optional greeting; not on every screen change |
| Quiet idle | Low-frequency blink/breathing; small purposeful position changes within a reserved area | No surprise speech |
| Listening | Attentive pose, restrained listening pulse, mouth not talking | Visible microphone state; tap to stop |
| Processing | Small thoughtful gesture | No fabricated certainty or long animation pretending work is finished |
| Speaking | Prepared mouth/face animation coordinated with speech; modest hand gestures | Stop/interruption always visible |
| Encouragement | Short nod or supportive gesture | Warm/energetic preference; never harsh |
| Completion | Brief optional celebration | No forced loud fanfare |
| Unwell/low/rest | Seated/relaxed posture and softer expression | Gentle delivery; no exercise pressure |
| Reduced motion | Stable expressive poses with no travel/bounce | Same information and controls remain available |
| Camera/focused task | Character absent or small and outside capture/control regions | No obstruction or distracting greeting |

Do not let a character roam over photos, the date strip, microphone, navigation, keyboard or confirmation buttons. Movement should communicate an interaction or acknowledgement, not become constant visual noise. Include a mute option independently of reduced motion.

## Common states and release gates

Every relevant screen needs empty, offline, pending, permission-denied, cancellation, interrupted-process and retry states. Use a readable status plus an actionable recovery. Never hide a failed notification or uncertain assessment behind a success animation.

Before building the revised rules, agree on:

1. A permanently affordable automatic message path to a recipient without the app, including acceptance/opt-out, carrier dependency and delivery limits.
2. Whether AI activity matching is practical on the actual Android 9 device; benchmark unrelated images, recaptured screens, lighting and legitimate activity variation.
3. Exact treatment of uncertain evidence, response cutoffs, allowed moves, pledge periods and final alert rules.
4. Friend acknowledgement and unreachable-friend handling during goal closure.
5. Whether an external inactivity service is wanted, with wording that never treats absence as proven deletion.

Before calling the APK ready, verify photo cleanup across success/failure/interruption, no image copies in gallery/backups/logs, all rest exemptions, no duplicate friend alerts, honest delivery statuses, voice confirmations, dark-mode contrast, reduced motion, offline restart and actual-phone performance. This planning iteration does not claim those checks have passed.
