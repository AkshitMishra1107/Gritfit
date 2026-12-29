# Iteration 011 — the connected consistency experience

This records the owner's decisions after reviewing the four rendered iteration-010 screens. It is a product contract and implementation checklist, not a claim that the complete APK or phone journeys have passed acceptance. Edition 006 and confirmed later decisions remain in scope.

## Purpose and shared state

Gritfit is a consistency and accountability companion. Its loop is **plan → show up or respond → record the outcome → understand a difficulty → return → adjust**. The coach, calendar, reminders, temporary evidence and optional friend pledge support that same loop.

One authoritative session identity and outcome must drive Today, session details, the coach, calendar, progress and the financial ledger. Opening another screen must not create another completion or another miss. A UI check-in is never a financial decision.

## Four main screens

| Screen | Owner-confirmed structure |
| --- | --- |
| Today | Curved date strip; Today's plan with its contextual session action; a large, separate coach card directly below the plan; personal activities and consistency context below. |
| My plan | Mixed personal and pledged routines, their goals and schedules, visible schedule editing, targets, rest and agreement access. |
| Progress | Contribution-style daily squares, Pledged / All activities choice, routine filtering, day details and weekly review. |
| You | Profile, coach/voice choices, appearance, accessibility, readiness, privacy, backup and account-data controls. |

The large Today coach card opens directly into the full conversation. A named character launcher keeps coaching accessible from the other tabs. The same conversation, selected session, history, draft and playback state continue when expanding; no duplicate conversation is created by expansion.

## Coach as a companion

- Preserve Bumi, Pip and Nori; character and voice preference remain independent.
- Show greeting, quiet idle, listening, thinking, real speaking, completion and protected-rest/sleep states with consistent proportions and styling.
- Add a fluid voice wave driven by actual microphone or playback levels. Idle, pending and unavailable audio must not pretend that speech is playing. Stop, dismissal and backgrounding stop audio movement promptly.
- Respect reduced motion, mute, quiet hours, protected rest and the existing offline/online speech privacy boundary.
- Retain previous chats under the chosen retention policy. Restore an interrupted unsent question explicitly; restoration never sends it to the cloud automatically.
- Replies are concise and personal: normally one or two short sentences, one useful question, and a clear proposed action. The local engine still requires confirmation for consequential changes.

## Automatic recovery check-in

The owner chose a **ten-minute buffer after the planned end**, rather than an immediate confrontation. This does not shorten the accepted financial response deadline.

When a relevant unfinished session becomes eligible, the foreground app may open the coach full screen at a safe point. It must not replace an editor, camera capture, unsent draft or existing conversation. Persist acknowledgement/dismissal so the same event does not repeatedly take over the screen; select one relevant check-in rather than replaying old history.

Speak one short greeting only when voice is enabled and quiet-hour/mute rules allow it. Otherwise open silently. Illness/protected rest and uncertain verification stay nonpunitive. A closed/background app uses a private actionable notification; Android is not promised an unrestricted unsolicited full-screen launch.

For repeated misses, ask what made the timing difficult **before** suggesting fewer sessions or another time. An opted-in app-usage reflection stays local, factual and non-accusatory and cannot create a financial consequence.

## Contribution-calendar meaning

The owner asked for a LeetCode-style contribution calendar and separate views:

- **Pledged:** neutral or one orange fill for a day with a verified pledged completion. A different missed or uncertain pledged session on the same date keeps its own visible marker and detailed outcome. An orange day is not a statement that every financial commitment was met.
- **All activities:** orange intensity describes completed-session volume. Exact counts are available on the selected day; the legend describes its actual scale. It is not a fabricated fitness, effort or health score.
- Keep future dates neutral and rest identifiable. Empty dates are not automatically failures. Switching view, month or routine must update the squares, totals and details together.

## Personal counts and pledged comebacks

The owner chose to count **separate flexible personal sessions on the same day**. Default Quick Done remains safe under double taps and request replay. A deliberate “log another session” action confirms a genuinely separate activity and carries a stable idempotency identifier through retries. Weekly targets count those intentional sessions rather than distinct dates.

A pledged completion after its final accepted deadline is a **comeback**, not a reversal of the original miss or financial consequence. Keep the original occurrence, allowance period and ledger intact. Any recorded pledged comeback must use the accepted evidence method; an arbitrary web flag or self-report cannot become verified pledged proof. Record its real completion date rather than repainting the missed date as timely completion.

## Weekly review and connected recovery

Celebrate actual progress, then offer one practical next-week adjustment. A difficult-slot suggestion needs adequate comparable recorded outcomes and must explain its sample. Ask about the difficulty first; show an editable preview before a schedule change. Changes to accepted financial terms still require the existing prospective amendment and friend-acceptance path.

Private explanations must survive moving a session as well as skipping it. They remain excluded from cloud context and friend messages. Rest, rescheduling, uncertainty, completion, late recovery and a real miss need distinct copy and actions.

## Release evidence and dependencies

- Four current-code browser previews with disposable example records are saved in `assets/iteration-010/`. They predate the large coach-card, wave and contribution-view changes above and are not final Android screenshots.
- Earlier verified evidence: 398 Python checks; later targeted flow additions and whole-suite reruns are tracked in the feature-status record. The direct-mode native build passed 55 JVM checks; four read-only readiness policy checks passed separately. Do not merge these into a claimed final package or handset pass.
- A real native Gnani chat passed after fixing accidental coroutine self-cancellation. TTS playback failed; the latest bounded diagnostic has not yet supplied the audio-failure stage. Live native transcription and the complete phone voice loop remain pending.
- The tested relay was deployed at `https://gritfit-coach-proxy.akshitmishra117.workers.dev`, version `74c0ba6a-180d-4ee1-aab5-8a85eff0f102`. Its public health check returned `configured:false`, `blocked:not_configured`, with the expected fixed budgets. Private Gnani/IP-hash secret setup and free-allocation confirmation remain necessary before live forwarding.
- Cloudflare authorization uses account/user read and Worker Scripts write with the deployment login in Windows credential storage. No billing or DNS permission was requested. Provider credentials must not enter source, Git, chat, command arguments, exported backups or the APK.
- The owner will test real SMS, microphone/voice quality, camera context and background behaviour on the Huawei P20 Lite running Android 9. The laptop is not an ongoing runtime dependency once the managed service is configured.

## Review boundaries

The seven accepted refinements cover a focused Today, progressive first-routine setup, concise coach actions, nonpunitive uncertainty, useful weekly adjustments, honest service readiness and interruption recovery. Later visual suggestions such as completely regrouping You or changing navigation styling need their own explicit implementation/review record; they must not be silently represented by an older screenshot.

Further features may be added when they fit the connected loop. A home-screen widget and optional share card were suggestions only; they were not added to this release by implication. Publication remains deferred: save local source checkpoints and let the owner decide the later GitHub push.
