# Connected app redesign draft

This proposal responds to the installed app feeling disconnected, incomplete schedule controls and unsatisfactory voice and motion. It is a planning snapshot, not a description of shipped behaviour. Keep the current build available while reviewing the replacement flow. GitHub publication remains deferred.

## Findings from the current implementation

My plan displays recurring days and times but offers no recurring schedule editor. Moving a missed session is a separate operation and does not meet this need. The rules engine exposes commitment creation without a general schedule update operation. Voice relies on installed Android speech services. Gender selection can resolve to the same fallback voice, and warm and energetic delivery currently change rate and pitch. Coach replies use intent rules and templates. Character animation uses discrete expression frames and CSS loops. These mechanisms need redesign to meet expectations for fluid motion and personal conversation.

## Product journey

Set an intention, choose a realistic weekly schedule, see the next session, check in with the camera, finish, and see the result reflected everywhere. If plans change, offer a single clear place to move the session, adjust the recurring plan or take rest. The coach opens with the selected session and its actual status already available. Any proposed schedule change needs confirmation and updates the calendar, reminder and progress views together.

## Four sections

Today contains the curved date strip, selected day's session, the action appropriate to its state, weekly attendance and a compact contextual coach entry. Selecting a previous day opens its session details. Selecting a future day offers planning actions. Rest and no-session days have purposeful content.

My plan contains the weekly calendar and a visible Edit schedule button, activity and goal settings, exceptions and rest, and the optional friend agreement. Schedule editing chooses days, per-day start and end times and an effective date. Offer one occurrence or future occurrences when editing an individual session. Show a preview of affected sessions before saving. Preserve completed records, existing misses and an active session. Resolve overlaps explicitly. Rebuild future reminders after saving.

Progress contains attendance history, understandable weekly trends and session detail. Completed, missed, moved, rest and unverified remain distinct. Explain which events affect the agreement. Tapping a chart or calendar entry opens the same session detail used elsewhere.

You contains coach selection and a working voice preview, appearance, motion and audio preferences, notification settings, optional usage access and private backups. Keep frequently used schedule controls in My plan.

## Shared session behaviour

Specify scheduled, available to start, started, photo review, completed, awaiting response, moved, skipped, missed and protected rest. Define the visible action, reminder, coach context, progress effect and agreement effect for every state. Handle offline use, midnight, timezone changes, cancelled camera capture, denied permissions and interrupted sessions. An uncertain photo remains unverified with retry and the agreed alert hold. Schedule changes must not rewrite historical accountability.

## Coach and voice

Use one consistent conversation surface that opens from Today, a session and a reminder. Start with the relevant context and offer a short reply plus useful actions. A missed session first asks what happened. Illness and feeling low offer protected rest without a friend alert. Show the proposed dates and consequences before applying changes.

Design separate idle, listening, transcribing, responding, speaking, interrupted and error states. Show the transcript, support immediate stop and replay, and stop the coach speaking when the person begins talking. Avoid overlapping audio. Select actual available voices with a preview instead of promising a gender the device cannot provide. Evaluate any optional free speech or conversation provider for quality, limits and fallback before making it a dependency. The essential app must remain usable without a paid service. A natural voice and conversational intelligence are separate work items.

## Motion and appearance

Retain the original Bumi, Pip and Nori character designs, white and grey surfaces, deeper orange accents, dark mode and floating four-tab navigation. Establish a coherent type scale, spacing and elevation system. Use the date strip as the distinctive home element. Keep characters anchored so they do not cover controls.

Create purposeful character transitions for a greeting, listening, speaking, encouragement and supportive rest. Use continuous rigged motion or enough carefully authored frames to avoid abrupt expression switching. Mouth movement must follow actual audio activity and stop with playback. Screen transitions should retain navigation context. Editing opens an editor and saving returns to the updated source screen. Completion changes the existing session and weekly progress together. Respect reduced motion. Prototype these interactions on the target Android 9 phone before extending them app-wide.

## iPhone scope to decide

The Android APK cannot be installed on iPhone. A web app is a possible free distribution path but requires its own storage, camera, speech and notification implementation. A native iPhone edition requires an iOS implementation and an Apple build/signing workflow. Standard iOS SMS composition requires a person to send and does not provide the Android automatic alert and incoming-reply workflow. Design an alternative agreement channel before claiming feature parity. Keep this decision separate from completing the Android redesign.

## Review before implementation

Review Today in its main states, the schedule editor and a complete missed-session conversation as interactive prototypes. Review the actual character and voice behaviour on a phone. Then implement one complete journey across all four sections before expanding. Automated functional checks alone do not establish release polish or physical-phone reliability.

Decisions still needed include whether the core scope is attendance and accountability or detailed exercise programming, the desired coach presentation, and whether an iPhone edition is now a requirement.
