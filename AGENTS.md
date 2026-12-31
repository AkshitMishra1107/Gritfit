# Gritfit project instructions

## UI work

Before designing or changing UI components, browse the current official references below and use the examples relevant to the work.

| Library | Gritfit use | Official references |
| --- | --- | --- |
| Aceternity UI | Coach wave and conversation transitions, bottom navigation | [CLI](https://ui.aceternity.com/docs/cli), [Voice Orb](https://ui.aceternity.com/interactions/voice-orb), [Floating Dock](https://ui.aceternity.com/components/floating-dock) |
| Kibo UI | Schedule editing and timeline states | [Setup](https://www.kibo-ui.com/docs/setup), [Gantt](https://www.kibo-ui.com/components/gantt) |
| Trophy UI | Daily consistency and monthly calendar states | [Docs](https://ui.trophy.so/docs), [Streak Calendar](https://ui.trophy.so/docs/components/streak-calendar) |
| Bklit UI | Progress heatmaps and readable chart labels | [Installation](https://bklit.com/docs/installation), [Heatmap Chart](https://bklit.com/docs/components/heatmap-chart) |

The Android app bundles its HTML, CSS and JavaScript locally for Android 9 and newer. Adapt relevant ideas in `web/app-v8.js` and `web/v8.css` while preserving offline use, reduced motion, dark mode and accessible labels. Check the license before reusing source or assets. Use free resources and keep existing app behavior intact when applying a design pattern.
