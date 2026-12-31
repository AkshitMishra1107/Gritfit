# Iteration 015 — Gritfit redesign proposal

The [interactive preview](iteration-015-ui-preview.html) shows the four proposed tabs and the scheduling and coach journeys using example data. This revision gives Bumi a standalone treatment and moves the screen hierarchy to bigger, stronger type. Implementation starts after the owner has reviewed the flow.

## What the current app makes difficult

| Screen | Observed in the current app | Proposed change |
| --- | --- | --- |
| Today | The date strip and large session card push the coach down. When today is empty, tomorrow's session can dominate the screen. | Compact date strip, a clear section for the selected day's activities, and Bumi visible in the first viewport. On a day off, show the next scheduled activity as a smaller link. |
| My plan | The first routine asks users to work across an activity form, weekday time controls and an optional section. Editing the same routine changes where the relevant controls live. | One weekly timetable with grouped repeat patterns. Onboarding and repeat edits use the same short builder. The user picks the days, sets the time once and can make exceptions per day. |
| Progress | The filter, month header, legend and cells precede the numbers people want. Cell shading depends on the busiest day, so a color can mean something different next month. | Lead with completions and active days for the chosen month. Use a stable color scale and show the detail behind each day. Keep accountability figures distinct from personal tracking. |
| You | Provider settings and readiness occupy the top of the page, ahead of preferences people actually use. | Lead with profile, Bumi's voice and appearance. Give reminders, friend agreements, permissions and data clear groups. Bring setup issues to the surface when they affect an action. |

## The weekly plan is the onboarding

1. Enter a name and pick a first activity such as Gym or Walk, or give an activity your own name. The first activity is personal by default and saves locally.
2. Pick **Set days** or **Flexible**. Set days shows seven weekday buttons. Flexible offers an optional count per week and Quick Done for separate sessions, including deliberate additional logs on the same day. Choosing a common activity fills its name, and **Custom** opens the name field.
3. For set days, choose a start time and duration once. A live summary shows the days, start and end time as you edit. **Different times** reveals overrides only for the chosen days. A second slot on the same day is available in the proposed production week editor. Let users see and confirm all selected days and times before saving.
4. Save and land on Today. Offer reminders when people want a reminder. A pledge starts from a saved scheduled routine. The amount per additional miss, shared or separate allowance, recipient, camera or agreed fallback, and friend acceptance stay in that flow.

In My plan, **Edit week** opens the same builder with saved values. Tapping a scheduled occurrence offers **Move this session** and **Change weekly schedule**. Show the effective date and affected sessions before applying a repeating edit. Where fresh friend acceptance is needed, show **Proposal pending** and the terms that currently apply. Changes must preserve settled results and original pledge periods. Test far-future edits and time-zone changes before release.

## Today and recovery

- Give the next actionable activity one primary button. Personal sessions expose Quick Done when eligible. Pledged sessions keep their agreed camera or friend confirmation route. They retain the same underlying session identity through moves, photo retries, and coach conversations.
- Show a compact date strip with a shallow arc and a usable straight layout for reduced motion. Switching dates updates the plan without switching tabs. Keep the current date easy to return to.
- Bumi stands on the Today canvas under the day's plan. The full transparent character has a small shadow under his feet. He walks briefly or greets once and settles into a gentle idle. On touch, a nudge or tap gets a small reaction and expands into the same conversation with previous messages and any unsent draft. On a phone this is a full-height sheet with the microphone and composer in reach. Give Bumi a screen-reader label and a large touch target. Keep a compact coach control in the header as a second entry point.
- A first greeting can speak when enabled. Muting, quiet hours, interruptions and reduced motion still apply. The microphone starts only from the conversation's microphone control. Stopping or closing interrupts playback and recording. A typed reply remains available when speaking is inconvenient.
- After the agreed ten-minute buffer, a missed-session check-in can open full screen while the app is in use. Ask what happened and offer **Later today**, **Another day**, **I missed it**, and **I feel unwell**. Do not make a financial decision from the greeting, a transcript or a screen-use reflection. Health details stay private and protected sessions do not send related friend messages. Keep the existing delay and cancellation period for applicable friend messages, including ambiguous proof reviews.

## Progress and You

- Put **All activity** and **Pledged** next to each other. Use a contribution-style month grid with weekday headers and touchable dates. In All activity, a 0, 1, 2, 3, or 4+ completion scale stays stable. Show a legend and a textual count for the active day. Future dates use a distinct state. In Pledged, orange means at least one completion. The selected-day detail reports the exact confirmed/eligible count, for example **1 of 2 kept**. Preserve protected rest, pending review and missed outcomes as labeled states in the details. A comeback appears on the day it was logged and leaves a settled miss intact.
- Put a short weekly review below the calendar. Show progress, how the return went and one practical change. Offer to discuss the hardest time with the coach before suggesting an edit.
- Use one character, Bumi, and one English male voice with an Indian accent. Offer **Warm** and **Energetic** delivery with a short preview in settings. Warm is the proposed default. Deliver recovery and health-sensitive replies gently, with quiet and mute taking priority. Use the same speaker identity for both styles.
- Tune how Bumi speaks on pauses, dates, numbers and pacing. For example, say “Five thirty this evening” and “Two sessions left this week.” After a miss, use “That slot didn’t work out. How are you feeling about today?” An upbeat return can be “You showed up again. That’s what counts.” Make listening, thinking and speaking visibly different. Drive the speaking wave from playback and listening from microphone input when available, with simple state indicators as fallbacks. Test recorded examples on the Huawei before choosing the final voice settings.

## Visual direction and checks

Use a white canvas, near-black headings, neutral separators, deep orange for active actions and muted greens for personal activity levels. Set the main screen titles around 36–40 dp with strong weight. Set activity titles around 22–24 dp and primary action labels around 14–15 dp. Let each screen lead with one main element, such as the next session on Today or completed activities on Progress. Keep a low floating tab bar with an active label and icon. Use a short shared transition into the coach and quieter movement elsewhere. Support dark mode, enlarged text, reduced motion and keyboard or screen-reader alternatives. Use 48 dp touch targets, usable contrast, visible focus, and tested layouts at 360 and 390 pixels. Keep fonts and required assets local in the app.

Before implementation sign-off, walk through a first weekly routine, a flexible routine, a schedule exception, an accepted pledge edit, the monthly filter and a recovery conversation. Measure whether the first scheduled routine can be saved with one time entry and whether Bumi and the day's action remain visible without a scroll at ordinary text size. Verify no removal of camera-only evidence, temporary photo handling, SMS controls, agreement confirmation, rest or offline tracking during implementation.

## Component references used

- Aceternity informed the coach expansion and compact navigation. The Voice Orb catalog search returned the pattern, but the item endpoint requested authorization. Use the public demo as reference. [Voice Orb](https://ui.aceternity.com/interactions/voice-orb) · [Floating Dock](https://ui.aceternity.com/components/floating-dock)
- Kibo informed the compact date selection and the week overview. [Kibo UI setup](https://www.kibo-ui.com/docs/setup) · [Calendar](https://www.kibo-ui.com/components/calendar)
- Trophy informed the month contribution pattern and Bklit informed the stable heatmap levels and day detail. [Trophy Streak Calendar](https://ui.trophy.so/docs/components/streak-calendar) · [Bklit Heatmap Chart](https://bklit.com/docs/components/heatmap-chart)
