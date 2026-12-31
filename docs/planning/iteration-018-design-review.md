# Gritfit design review 018

This review covers first launch through agreement closure and local profile removal. It uses example dates and sessions. The checkpoint contains the editable design export source and review notes. Android implementation is paused for design approval.

## Setup and the repeating week

- The default path is **name and weekly preset → review and save**. The first week is personal. A pledge, coach voice and device permissions can be set up when their features are needed.
- **Tell us your usual week** accepts spoken or typed input in the proposed product. The prototype shows “Gym Monday, Wednesday and Friday at half past five. I also walk three times a week.” The app asks AM or PM, previews the three recurring gym slots, and puts the walk under flexible goals. The AM and PM examples each have their own saved monthly agenda.
- Weekly repetition is the default for scheduled activities. Editing an occurrence and changing all future occurrences are separate actions. A user can choose the same days and time manually. Ambiguous phrases and conflicts need a question, with the original words and any understood details preserved.

## Interface review

- **Today** uses a sharp activity photo above the details, with the same image blurred behind it. The details and action sit higher, and Bumi sits in reach above the dock. Each activity has two image directions in the library, with different people and settings across strength, running, walking and home training. Choose one photo per occurrence and keep it steady when the user returns.
- **Photo evidence** has a plain viewfinder. The live camera is the only imagery there. The capture screens retain instructions, a short deletion notice and the route to photo review.
- **Planner** shows one selected date plus the rest of the week or month. Its dated controls link to matching agenda states. The planner shows scheduled work and the consistency view shows completed work.
- **Consistency** adapts the Bklit heatmap into one dated cell per day. All activity uses fixed counts 0 to 4+. Pledged uses a single completion accent, with exact counts in the selected-day detail. Future dates have their own visual state. [Bklit Heatmap Chart](https://bklit.com/docs/components/heatmap-chart) · [Trophy Streak Calendar](https://ui.trophy.so/docs/components/streak-calendar)
- **Voice** shows ready, listening, transcript review, editing, reply, stop and typed fallback. Warm and Energetic are delivery choices for the same male Indian English speaker. A rest check-in stays gentle. Bumi can read times conversationally, for example “half past five this evening.” The review specifies the wave states and scripts. [Aceternity Voice Orb](https://ui.aceternity.com/interactions/voice-orb)

## What still needs work

| Priority | Gap | Check before shipping |
| --- | --- | --- |
| Release blocker | Natural-language and spoken setup | Try real phrases with mixed days, different times, AM/PM ambiguity, missing durations, overlapping activities, noisy audio and denied mic access. Confirm the result survives reopen and appears correctly in both views. |
| Release blocker | Edit scope and pledge history | Check that moving one workout does not change the series and that editing future pledged sessions does not rewrite prior outcomes. Show which dates will change before saving. |
| Release blocker | Bumi voice quality | Compare Warm and Energetic from the same approved speaker on the same lines. Check Indian-English names, numbers, times, listening delays, interruption, captions, mute and quiet hours. The existing Gnani auditions use two speakers. |
| Release blocker | Photo verification and friends | Test failed and inconclusive captures, deletion of temporary photos, and the friend-message hold or cancel path. Check delivery and acknowledgement with consenting test recipients. |
| Design QA | Motion and reach | Test true forward and reverse touch swipes, completed card state, Bumi’s brief greeting and settled idle, and the reduced-motion version on a small phone. The Figma drag hotspot demonstrates advancing the cards and the arrows cover both directions. |
| Design QA | Graph and calendar language | Test whether someone can distinguish zero, future, rest, pending and completed days without relying on color. Show exact planned, eligible and kept quantities in the day details, including partial pledges. |
| Usability QA | Time to first usable week | Ask five people to create their normal week, move one workout, and find a future date. Record where they hesitate or get a different calendar from what they expected. |

## Design export

From the repository root with Node 22.15 or newer, the following generates the self-contained import. The tooling dependency is installed in the ignored `.tools` folder. It is used only for the design export.

```powershell
npm install --prefix .tools/gritfit-figma-export --ignore-scripts --no-audit --no-fund openfig-core@0.4.1
node docs/planning/iteration-018-export-figma.cjs '.tools/Gritfit 018 Full Flow.fig'
```

The export reopens the generated file to check the embedded artwork, editable text, and prototype destinations. It checks reachability for both draft times, a weekly date, a monthly date, both graph filters, the voice transcript and reply, and the closure route. Import and presentation in Figma are separate checks. [Figma import help](https://help.figma.com/hc/en-us/articles/360041003114-Import-files-to-the-file-browser)
