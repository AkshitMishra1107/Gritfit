# Gritfit — proposed product and UI plan

Status: planning for discussion. This is not a claim that these revised features are implemented or production verified. No application changes are authorized by this document alone.

## Product purpose

Help a person keep an exercise commitment, understand missed sessions, recover without shame, and honour a voluntary pledge with an accountability friend. The friend needs no Gritfit app. Gritfit records the agreement and sends agreed factual alerts; it does not move money or establish that a debt is legally owed.

## Confirmed direction

- Shareable Android APK; essential features work on the phone without a laptop.
- Android 9 support, no signup required: start with a name and goal.
- No paid API or subscription dependency. Automatic SMS delivery has a carrier/permission decision still to resolve below.
- Gym, hostel/society gym, home workouts, walking, running and custom activities.
- No dependency on Cult.fit, YourHour, gym memberships or partner APIs.
- Four tabs: Today, My plan, Progress, You. The recovery coach appears contextually within Today.
- White/light-grey surfaces, bold black typography, restrained coral-orange accents, clean cards and useful charts.
- A tappable date strip inspired by the reference's first screen.
- Commitment, own reason, optional recording, schedule and real-world pledge remain visible core features.
- Ask why a session was missed. Offer later today, another day, an allowed skip, or protected rest.
- Coach interventions after two consecutive actual missed sessions; supportive, never brutal.
- Onboarding defines pledge amount, period, allowances, threshold and recipient.
- Friend receives only a missed-session/pledge summary, not photos, reasons, health information or screen-time details.
- Illness/feeling low can protect two or three sessions, or a chosen rest period. No stake alerts for protected sessions, including after rest ends.

## Principles

1. Rest is a legitimate plan state, not a failure or a completed workout.
2. Screen time is context, not proof that someone lied. Instagram may be used for work; being unwell does not prohibit phone use.
3. Photos support an activity check-in. Gym backgrounds, sweat and muscle appearance cannot establish that a workout happened. Never score bodies or claim certainty from those cues.
4. Money stays outside the app. A pledge is a transparent agreement, not a virtual-points game or automatic collection.
5. Rules and schedule changes apply prospectively. Preserve the rule version used for an existing session.
6. Unknown evidence or unknown message delivery must remain labelled unknown.

## Complete first-use flow

Welcome → name → choose activity and place type → goal and personal reason → optional original voice recording → choose days, time window and duration → choose flexibility → configure optional pledge → review agreement → request relevant permissions at the moment they are needed → Today.

### Flexibility setup

- Choose an allowed miss/skip budget for the pledge period.
- Choose whether a session may move later that day or to another day.
- Proposed default: one move per session, to a specific new slot; no indefinite postponement.
- Define a response cutoff after a missed window. No universal 24-hour grace rule.
- Explain the difference between a coach trigger and a friend-alert trigger.
- Rest mode remains available regardless of the ordinary miss allowance.

### Pledge setup

- Optional enable/disable; amount presets and custom rupee amount.
- Choose weekly, monthly or custom agreement period; the first version should implement only the periods we agree to support.
- Choose an allowed miss count and show the exact resulting trigger.
- Choose once-per-period or another explicitly agreed bounded alert rule.
- Enter the friend's name and number; establish recipient agreement before activating alerts.
- Preview the exact message, amount, threshold, rest exemptions and alert limit.
- Confirm messaging permission/channel and explain any carrier dependency before activation.

Example agreement: “I plan three sessions each week. One actual missed session is allowed. If I miss a second, notify my agreed friend about our ₹500 pledge once that week. Protected rest does not count.” These are example values, not locked defaults.

## Normal session flow

Today/date selection → session details → Start → in-app start capture → active session/timer → Finish → end capture → evidence assessment → completion summary → updated calendar and pledge progress.

- Photo requirements should be activity-aware: an outdoor walk must not require a gym background.
- Proposed capture safeguards: camera-only capture, recorded capture times, duplicate-image detection and minimum elapsed duration.
- Optional fresh capture prompt may make replay harder; do not call it cheat-proof.
- Camera unavailable, poor light or inconclusive images open a retry/help path, not an accusation.
- A manual log remains possible, with its source and evidence status visible. Its pledge treatment must be agreed before implementation.
- Evidence assessment results: recorded/plausible, retry needed, or unable to assess. Never infer honesty, effort or workout completion from sweat/body appearance.
- Completion can be corrected with a visible edit history. A mistaken tap should have an immediate undo option.

## Missed-window flow

When the planned window closes without completion, first use “Awaiting your response,” not an immediate punitive outcome.

Ask: “How did your session go?”

1. I completed it: offer the appropriate log/evidence path; do not invent a start photo retroactively.
2. I will train later today: choose a specific slot and retain the original session identity.
3. Move it to another day: choose a valid slot within the agreed rescheduling policy.
4. Skip this session: use the agreed allowance or record an actual miss.
5. I need rest: enter the protected rest flow.

Then ask what got in the way: work/study, travel, forgot, difficult timing, unwell, feeling low, other, or prefer not to say. Keep free text optional and private. Do not require personal health details.

No response at the agreed cutoff follows the pre-agreed missed-session rule. An offline or force-stopped phone cannot guarantee timely assessment or delivery; record actual handling times.

## Understanding coach

- Ordinarily show the planned action and saved reason without a persistent generic chatbot panel.
- After two consecutive actual misses, offer a supportive commitment reminder, the person's exact saved reason and optional original recording.
- Ask a practical question and offer a next step: move the time, make the plan smaller, reschedule or rest.
- Recommitment is a response, not fabricated exercise completion.
- Cap interventions and respect quiet hours. Never repeatedly pressure a person to exercise.

Example: “The last two sessions were difficult to fit in. You said you wanted more energy for yourself. Would a different time make the next one easier?”

## Screen-time context

- Explicit optional usage permission and chosen distraction apps.
- Compare app-use totals only for the relevant planned session window.
- Only sufficiently complete coverage may contribute to a prompt. Partial/missing coverage means unknown, not zero or guilt.
- If someone says “busy” and relevant usage exceeds their chosen threshold, show a neutral factual observation and ask whether timing or distraction was the issue.
- No screen content, private messages or browsing history collection.
- No assumption that Instagram use is always recreation, or that all Instagram time is Reels.
- No screen-time challenge, stake escalation or surveillance prompt during protected rest.
- Screen time alone never triggers a payment request or proves dishonesty.

## Rest mode

Offer today, next two sessions, next three sessions, or custom dates. Rest can apply to the affected current session before its final assessment.

- Calendar shows Rest; exclude protected sessions from actual misses and pledge thresholds.
- Pause related friend-alert work and clear stale queued alerts for protected sessions.
- Do not send deferred penalties after rest expires.
- Keep the private reason private.
- At the end, offer resume, extend rest or revise the plan. A check-in is optional, gentle and rate-limited.
- Rest is trusted self-report; no photo or screen-time test to disprove illness.

## Friend accountability

Actual unresolved, non-exempt misses → agreed allowance exhausted → threshold crossed → verify active agreement and exclusions → create one alert event → send through the approved channel → record actual delivery state.

- The recipient does not need Gritfit.
- Send only the agreed name, period, missed count and pledge amount/context.
- Never send photos, health/mood reasons, screen-time data or an accusation of lying.
- Friend opt-out, recipient replacement and disabling an agreement must stop pending sends.
- Deduplicate alerts and use bounded retries. “Queued,” “sent,” “delivered” and “failed/unknown” are different states.
- A correction after a mistaken alert needs an agreed correction-message path.
- Any record of payment is labelled as reported outside the app; no bank confirmation is implied.

## Screen inventory and layout

### Today

Compact heading/date → reference-inspired weekday/date strip → selected day's session card with prominent duration and next action → weekly consistency tracker → small commitment/pledge status → contextual missed-session, rest or coach card when relevant.

Date selection updates the day's real state. Planned, completed, rescheduled, allowed skip, actual miss and protected rest use text/symbols as well as colour. Future days are not counted as missed. A full-month calendar opens from the strip.

### My plan

Commitment summary → weekly schedule → personal reason and playback → pledge agreement card → flexibility rules → edit/pause controls.

The pledge card exposes amount, recipient, period, allowed misses, trigger and current alert state. Keep settings grouped; do not bury the agreement behind several menus.

### Session and evidence

Single-purpose capture screen with reason for the photo → large readable timer and simple controls → end capture → concise completion/evidence result. No unrelated analytics during a session.

### Missed-session sheet

Session/time at top → what happened → private reason → specific next action. Branch to scheduling or protected rest. Explain the applicable allowance before confirming a skip.

### Coach sheet

Contextual reminder → exact saved reason/original recording → one gentle question → practical options. No shame, invented certainty or pressure during illness.

### Progress

Week/month selection → calendar/heatmap → completed/recovered/rest/missed counts → consistency trend → optional private reason patterns → dated session history.

Count rest and rescheduling honestly. Never invent calories, biometrics, workout intensity or health scores.

### You

Name and preferences → rest controls → reminders/quiet hours → phone permissions → accountability friend/consent → private media retention → backup/restore/reset → privacy and support.

### Pledge and recipient screens

Readable agreement, not a payment checkout. Amount and rule choices, recipient approval/status, message preview, activation and opt-out controls. Show an explicit unavailable state if the selected message channel cannot work.

## Visual system

- White/light-grey background; opaque white cards; black/dark-grey type; coral-orange accent.
- Generous but consistent spacing, softly rounded cards, no decorative gradients or crowded badge rows.
- Large numbers only for useful values such as planned session minutes or actual completed sessions.
- Four-tab navigation: Today / My plan / Progress / You.
- Keep text and touch targets readable on Android 9 phones and compact screens.
- Clear empty, permission-denied, offline, loading, error and restored-data states.
- Reduced motion and colour-independent status labels.

## Necessary additions proposed for agreement

1. A plain-language agreement preview showing exactly what counts as a miss and when a friend is contacted.
2. Bounded rescheduling so flexibility cannot become an endless loop.
3. Evidence retry/uncertainty and accidental-action correction paths.
4. Recipient consent, opt-out, one-event deduplication and alert delivery status.
5. Protected rest that cancels stale alerts and never causes catch-up penalties.
6. Private on-phone backup/restore and sensible photo retention.
7. Weekly reflection identifying a difficult time slot and suggesting a smaller or better-timed plan.
8. Prospective-only rule changes and an intelligible history of edits.

## Decisions still required before building revised rules

- Automatic messaging channel: native SIM SMS can reach a friend without Gritfit, but requires permission and an SMS allowance; the app cannot promise carrier-free delivery. Google Play distribution also restricts SMS permissions. Other channels may require user action or infrastructure. Do not hide this constraint.
- How the recipient accepts/opts out without installing Gritfit.
- Exact response cutoff, rescheduling boundary, coach limits and default weekly allowance.
- Which evidence safeguards are required and how a manual or inconclusive check-in affects a pledge. Do not promise photo-based workout verification.
- Pledge period options and whether alerts are once per period or another bounded rule.

## Build order after the plan is agreed

1. Review complete screen mockups and state variants.
2. Implement the on-device commitment/calendar/session engine and honest evidence statuses.
3. Implement flexibility, reasons, rest exemptions and contextual coaching.
4. Implement the agreed pledge, recipient consent and messaging path.
5. Add progress, private backup/restore and accessibility polish.
6. Verify Android 9 runtime, offline restart, permission denial, background limitations, photo failures, rest exclusions, alert deduplication and backup recovery on the actual phone.
7. Produce and verify a signed shareable APK, document actual limitations and push reviewed checkpoints.

Release readiness requires working core flows and device evidence, not just attractive mockups or a successful compilation.
