# Iteration 008 — connected Android build and review

This is the implementation record for the rebuild authorised after the Edition 006 review and the later Edition 007 discussion. Earlier specifications remain historical snapshots. This document describes the standalone Android experience, not the older optional server website. Local Git checkpoints are being saved. GitHub publication remains deferred to the owner.

## Product and navigation

Gritfit helps a person make a realistic movement plan, keep an optional agreement with a friend, and recover gently when a day goes wrong. The essential app runs on an Android 9 or newer ARM phone without signup, a laptop, a payment card or a paid API. The installed app stores its workspace locally using Android Keystore encryption.

The four persistent sections are Today, My plan, Progress and You. The coach opens in the context of the selected session and expands into a conversation without replacing the transcript. No compulsory workout timer is displayed.

| Section | What is present |
| --- | --- |
| Welcome | Name-only setup, original coach artwork, explanation that the plan lives on this phone |
| Today | Shallow U-shaped seven-day strip, swipe navigation, calendar, the relevant current or upcoming scheduled session, a prominent contextual action, personal flexible activities and the month view below the session content |
| Session details | Status, planned time, relevant completion or recovery actions, photo/review state, correction controls and a contextual coach entry |
| My plan | Multiple routines, personal or pledged setup, schedule editor, private reason, reminders, smaller personal option, rest, archive and optional agreement management |
| Progress | One cell for every actual date in the selected month, month navigation, all/pledged/routine filters, selected-day details and weekly review |
| You | Name, Bumi/Pip/Nori, voice style and actual installed voice selection, light/dark/system appearance, reduced motion, larger text, quiet hours, conversation retention, optional usage consent, reminder readiness, SIM setup and private backup/restore/reset |

## Routine and schedule flow

Start with **Describe my week** or the manual routine form. The description parser handles a bounded set of common English activity, weekday and time phrases. It returns editable drafts and questions. It is not a general language model and does not silently accept an ambiguous request.

One person can keep scheduled pledged gym sessions alongside flexible personal walks. Each routine retains its own activity, goal, optional reason, timezone, reminders, verification method and weekly slots. Different activities use separate routines. The weekly editor supports more than one slot on the same day and retains slot identifiers when reopening or changing unrelated metadata.

Schedule editing is a visible action. Change one occurrence, future sessions from a date, or a repeating week. Review a preview before applying it. Overnight slots use the following end date. Conflicts are checked. Completed history and existing missed outcomes remain. A single moved occurrence keeps its identity and original accountability period.

Accepted financial rules cannot be erased by editing a routine. Changes to covered repeating targets apply prospectively and need fresh friend acceptance. Archiving a pledged routine does not wipe its accepted current-period obligations. A changed agreement remains pending until its recipient accepts its terms.

## Completion and evidence

Personal activities offer Quick Done and Undo. Flexible activities do not acquire an artificial displayed appointment or become a financial miss after Undo. A smaller personal activity can be offered on a difficult day. It does not silently satisfy a different pledged workout.

Photo-based pledged sessions require fresh start and end captures through the app camera. There is no gallery import. The trusted native bridge looks up the session activity before assessment. Bundled image-label, pose and equipment models assess activity context on the phone. Images are processed temporarily and are not added to an app photo history or backup. Recorded outcomes and assessment times remain.

These models do not establish effort, identity, duration, sweat or that a person has not photographed a screen. A still image is supporting context, not proof that a workout occurred. Real activity-specific accuracy needs physical-phone testing. An uncertain result stays Unverified, offers retry and opens a 24-hour review hold. It does not automatically become a charge. A later-day photograph is not accepted as evidence for yesterday.

A gym that prohibits photography can use a friend-confirmation method only when this was included in the accepted agreement. The friend replies to a session-specific request. This is recorded as friend attestation, separately from photo assessment. An absent reply is not completion.

## Missing a session and protected rest

After the planned window, the app asks about a private reason and offers a later time today, another day, a skip or protected rest. The coach uses an understanding tone. Rest for illness or feeling low has no illness quota, no related automatic financial consequence and no automatic disclosure of health details or rest counts to the friend.

Rescheduling, skipping, correcting an outcome and cancelling an unsent message are distinct actions. Moving retains history and accepted limits. A correction recalculates the applicable record. Cancelling a message suppresses that event and does not falsely mark a workout complete.

Optional Android app-usage totals can support a private discussion about timing. They do not prove dishonesty or reveal whether someone watched Reels rather than another part of Instagram. Usage information alone never creates a charge.

## Agreements, messages and settlement

An agreement identifies its covered scheduled routines, friend, allowance mode, allowance period and amount for each additional eligible miss. Shared allowances combine the selected routines. Separate allowances keep a group for each routine. For example, an allowance of two, four eligible misses and ₹500 per additional miss produces ₹1,000, not ₹500 for the whole week.

The recipient needs no Gritfit installation. The phone sends SMS through the owner's SIM only after setup, permission and confirmation of included texts. Friends may have reply costs. Full invitation terms can occupy up to six SMS parts. The native setup shows the part limit. No test run sends a real carrier message.

JOIN, STOP, CLOSE and DONE replies are bound to the expected sender and challenge. Accepted terms, pending amendments, expiry and opt-out are checked again before sending. A real send is reserved first. Unknown send outcomes are not automatically replayed. Prepared, held, cancelled, sent, delivered and failed are represented separately. Multipart delivery requires the appropriate part receipts.

Financial notifications have a five-minute review hold. A mistaken event can be cancelled before it is sent. The same cancelled event is not recreated automatically. Corrections are separate. Optional positive summaries and per-miss versus digest preferences are included in agreement setup rather than silently enabled.

The optional friend UPI ID stays in the local agreement. Settle up fetches the trusted local payee and amount, asks for confirmation and opens a payment application. Gritfit does not transfer money automatically, process a card or treat an external app return as bank verification. External payment records remain self-reported.

Closure is requested in the app and requires the friend's matching reply. Android cannot guarantee a final message when an app is uninstalled. Reset or uninstall must not be described as confirmed agreement closure.

## Reminders and phone readiness

Lock-screen notification text is generic. It excludes rupee amounts and private missed-session reasons. Start, Move and Unwell actions target the actual session. Device scheduling has a background fallback, quiet-hour handling and permission checks. Alarms are rebuilt after relevant plan changes, reboot, package update and timezone change. A test reminder and device settings help are available.

Android and manufacturer battery controls can still delay background work. The app must not promise guaranteed delivery. A SIM is needed only for optional SMS. Camera, speech service, microphone permission, reminders, usage access and SMS permission are separate capabilities. Missing speech services leave typed coaching usable.

## Visual system and motion

The interface uses white, restrained cool-grey surfaces, dark text and a contrasting deep orange. Dark mode uses dark neutral surfaces and a lighter orange for readable controls. Typography has a clear hierarchy, generous section spacing and a floating four-section navigation bar. Controls are designed around 48-pixel touch targets. Small-screen checks include a 360-pixel viewport and seven-column month grid.

Navigation uses a short opacity/translation entrance. Sheets have a short entrance and dimmed backdrop. There are no perpetual whole-screen effects. Coach opening uses a brief greeting pose from the original artwork. Listening, responding and speaking have distinct states. Native audio-level events select bounded talking poses without resetting Speaking on each audio sample. Stopping or interruption clears the pose. Hidden screens and reduced-motion choices suppress movement.

This is sprite artwork with small state-based movements, not a reviewed skeletal or 3D rig. Audio-level movement is approximate, not phoneme alignment. The owner still needs to review how it feels and sounds on the phone. Existing original character identities are preserved.

## Voice and conversation boundary

English tap-to-talk, transcript display, replay, stop and typed input are available. Speech recognition depends on the installed Android service and may use a network connection. Spoken values format times and Indian rupee amounts for speech. Available offline English voices are listed by actual installed identifier. An unavailable requested voice is reported instead of silently using the same fallback for every choice.

Warm and energetic delivery are preferences independent of character choice. The coach supports guided conversation and reviewed action proposals. It is a local rules-based coach, not an unrestricted conversational AI.

The requested natural Indian-English Gnani voice remains unfinished. The newer model returned an audio-generation failure. A later Timbre v2.5 request succeeded and the Shlok audition is saved locally for owner review. It has not been accepted or bundled as the app voice. There is no phone-side Gnani connection or committed Gnani credential. An AWS trial is not an essential dependency. Installed device speech should not be presented as meeting the requested human voice quality until the owner hears it.

Gnani advertises a finite starting allocation followed by paid usage, rather than unlimited free dynamic speech. Its [English TTS page](https://www.gnani.ai/ja-jp/text-to-speech/english) describes this boundary. A successful audition does not establish a permanently free production API. The free essential phone path remains the installed voice service. Downloaded prompts would require owner quality approval and confirmed reuse terms before bundling.

## Backup, migration and checkpoints

Exports contain no session photographs or live transport permission. Restore validates records before replacing the workspace, retains historical session identifiers, remaps routine scopes including ongoing protected rest and rejects duplicate identifiers. A failed import leaves the previous workspace intact. Restoring disables SMS authority and usage consent and requires fresh agreement setup. Historical accepted terms are descriptive records, not current permission to contact a friend.

The previous local experience is migrated without repeatedly running the old commitment engine afterward. Local Git checkpoints keep source and review history. APKs, local workspaces, signed voice-result receipts, credentials, build caches and publisher keys are ignored by Git. Publisher signing files remain outside the checkout and must be backed up privately.

## Verification and remaining release gates

The final package passed 348 Python tests, 35 native JVM tests and all seven Android 9 emulator tests with no skips. A separate final packaged-UI run passed the delayed-reply/Back-button voice-interruption regression. Sixteen browser checks passed with zero JavaScript errors. A subsequent browser rerun could not launch Chrome or Brave because Windows reported resource exhaustion. The final interruption fix was checked in the packaged app instead. The [Android guide](../ANDROID_PHONE.md) records package, signature and phone-testing details.

The ARM release is version 0.8.0, code 8, minimum Android API 28. The signed APK passed source-hash and model-content verification. These checks cover rules, root workspace persistence, browser interactions, native policies and an Android 9 emulator. Browser preview uses isolated example records and never pretends to have a real camera, SIM, speech service or payment application.

Saved review screenshots use isolated example records. They are views of the working interface, not evidence of a physical workout or SMS delivery.

| Today | My plan | Progress | Dark appearance |
| --- | --- | --- | --- |
| [Open screenshot](assets/iteration-008/today.png) | [Open screenshot](assets/iteration-008/my-plan.png) | [Open screenshot](assets/iteration-008/progress.png) | [Open screenshot](assets/iteration-008/today-dark.png) |

Four short Gnani Timbre v2.5 auditions are saved privately under `.tools/coach-audio-source`: Shlok warm male, Poorvi softer female, Trupti energetic female candidate and Pranav energetic male candidate. Their labels are audition intentions, not a guarantee of perceived delivery. The owner has requested replay and has not approved a final voice. They are excluded from Git and the APK pending review and reuse confirmation.

Physical-phone review remains necessary for workout classification, installed voice quality, microphone recognition, keyboard behaviour, battery restrictions, carrier delivery and replies, multipart SMS, dual-SIM settings and notification visibility. These are not validated by browser screenshots. There is no real SMS or payment in automated tests.

The app is not declared production-ready merely because builds pass. The most important unresolved owner-facing quality decision is the natural voice and character audition. The APK is a reviewable integrated build with the above boundaries, not proof that every earlier aspiration has passed production acceptance.
