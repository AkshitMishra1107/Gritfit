# Iteration 002 — character, voice and private evidence

Status: planning only. Saved at the owner's request. No app implementation or GitHub push is authorized by this snapshot alone.

## Confirmed foundation retained

Standalone Android 9+ core; no required laptop or signup; no paid-service dependency. Activities include gym, home workouts, walking, running and custom activities. Four tabs: Today, My plan, Progress, You. Commitments and configurable real-world friend pledges remain. Money is handled outside the app. A friend does not need Gritfit and receives only the agreed missed-session summary. Automatic messaging channel, recipient acceptance and carrier costs are still unresolved.

Missed session → ask what happened and why → later today, specific reschedule, allowed skip or protected rest. Actual-miss allowance and pledge triggers are set during onboarding. Coach intervention is supportive and follows two consecutive actual misses. Illness/feeling low permits protected rest for two or three sessions or a chosen period. Protected sessions never cause stake alerts or later catch-up penalties. Screen time can prompt a factual, gentle question when relevant, but cannot prove dishonesty and never overrides protected rest.

## Visual changes

- Shallow U-shaped scrolling date strip; selected day lower and central; neighbouring dates rise gently towards the edges.
- Horizontal swipe and snap, with restrained motion and reduced-motion alternative.
- Reference-inspired clean sans-serif type and large readable numerals; exact reference font not identified.
- Compact floating bottom navigation pill with four icons/labels and contrasting orange selected state.
- Light / Dark / Follow phone setting in You.
- Deeper orange, intentional grey hierarchy, opaque cards and restrained shadows; sufficient contrast in both themes.
- Calendar and clock-face/numeric time selection for scheduling.
- No compulsory workout timer. In-progress session UI focuses on start/end capture and completion.

## Coach character and speech

- Show three original friendly fitness-character proposals inspired by the supplied animal/fruit examples; do not copy them.
- Character selection is separate from gender/voice selection. Every character can use either voice delivery.
- Offer male and female app voices, each with warm and energetic styles.
- English only for the first version.
- Tap to begin speaking, tap again to stop. Keep text available as a fallback.
- App asks about a missed session, displays a short transcript, replies aloud and confirms schedule/rest/pledge changes before applying them.
- Default reminder uses the app's voice, not the person's own recording.
- Illness, feeling low and rest always receive gentle delivery; energetic never means aggressive, shaming or coercive.
- Stop/interruption control, clear listening state and no undisclosed always-on background microphone.

## Latest completion and photo requirement

- Completion requires the agreed start/end photo flow. This supersedes the earlier proposal allowing a photo-free mark-done completion.
- Camera-only capture within Gritfit. No gallery chooser, imported image, file picker or shared-file completion route.
- AI-based analysis must assess activity relevance to the selected workout. A random unrelated image must not silently count as accepted evidence.
- Home exercise, running and walking need appropriate context; they must not be rejected for lacking gym equipment.
- Assess start/end sequence, capture freshness and obvious duplicate/unrelated or recaptured content where feasible. Optional fresh capture prompts are an idea, not yet an agreed requirement.
- Results: activity-context match, retry needed, or unable to assess. Never present uncertain analysis as independent proof that a whole workout occurred.
- Do not use sweat, apparent muscle pump, body shape or attractiveness as measures of completion or honesty.
- Camera-only capture makes old-gallery reuse harder; a person can still photograph a screen or staged scene. No claim of cheat-proof verification.
- An inconclusive assessment needs a fair retry/correction path before a stake event. Exact treatment remains to be agreed.

## Temporary-image privacy requirement

- Process images on the phone where feasible, using RAM and short-lived private processing buffers/cache only as required by the camera/AI pipeline.
- Do not save images to the gallery, progress history, backup, cloud storage, analytics, crash attachments or a server by default.
- Remove temporary images after assessment and on cancellation/failure, with cleanup for interrupted processing.
- Retain only the minimal non-image assessment record needed for history: activity, timestamps, result and applicable rule version. No thumbnail.
- No permanent start/end photo database. Later human review of deleted images will not be possible; the product needs an immediate retry/result-review flow.
- Cross-session duplicate detection would require retaining a separately agreed non-image fingerprint; do not silently introduce that retention.
- No claim of universal secure erasure from every OS/storage layer. The implementation must test actual file lifecycle and avoid unnecessary disk copies.
- Cloud image analysis is not approved by these local-deletion requirements. Any proposed external upload must be discussed first, including provider retention and cost.

## Character proposals

1. Bumi: a grounded, friendly capybara training companion.
2. Pip: an upbeat, rounded mandarin character with a sporty personality.
3. Nori: a gentle sprout character that feels supportive during rest and recovery.

The generated concept board is a design exploration, not final artwork or the selected identity. Character choice is pending. Created using built-in image generation; the prompt is preserved in [the prompt record](iteration-002-character-prompt.txt).

![Three original coach character concepts: Bumi, Pip and Nori](assets/iteration-002-character-board.png)

## Useful additions to consider

- Practice week before activating real-world pledge messages, so users learn the rules without contacting a friend accidentally.
- Permission/delivery readiness: do not imply a friend alert is active when the required channel cannot work.
- Short voice confirmation for consequential changes, to prevent recognition mistakes changing a commitment.
- Weekly schedule adjustment from actual missed-session reasons, rather than adding unrelated metrics or more tabs.

## Feasibility gates before promising the feature

1. Benchmark activity-aware AI on realistic Android 9 hardware, different activities, poor lighting, unrelated images and recaptures. Measure false accepts and false rejects.
2. Verify temporary image cleanup on success, cancellation, failure and process interruption.
3. Verify voice availability and intelligibility on the actual phone; free quotas/trials must not silently become required paid services.
4. Resolve automatic friend messaging without recipient app installation, including consent, opt-out, permission, cost and delivery limits.
5. Test the revised flow and screens with the owner before app development resumes.

The app's value is personal commitment, supportive recovery and an honest agreed accountability process. Photos add evidence and friction; they do not establish that a determined person cannot cheat.
