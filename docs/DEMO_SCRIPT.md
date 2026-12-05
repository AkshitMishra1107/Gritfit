# Gritfit demo script

**Length:** about 3 minutes. **Setup:** run the app with `start.ps1` or `python run.py`, then open `http://127.0.0.1:8000`.

For a remote audience without a card or cloud account, run `share-demo.ps1` and share the printed HTTPS link. It runs the same app in temporary test storage. Keep the laptop awake and the sharing command running; Ctrl+C ends the link and removes its temporary data.

## Walkthrough

1. **Open the demo.** On the sign-in screen, choose **Open demo**. Explain that the demo is isolated and uses a deterministic clock, so scenarios can be replayed without making a call or payment.
2. **Show the commitment.** Point out the fitness goal, planned windows, and reason for starting. The regular account flow can create those details and record the person's own voice.
3. **Show an on-time session.** In the scenario lab, choose the completion scenario and advance the guided steps. Show the server-timed session and the resulting event in activity.
4. **Show recovery after a miss.** Reset or choose the missed-session scenario. Advance to the reminder and recovery steps. Explain that a promise or manual check-in does not count as completion evidence, and that a recovery window gives the person a chance to restart.
5. **Show the demo-only consequence.** Choose the no-response ending and follow its steps. Point out the clear demo label and virtual-points entry. It cannot create a real payment or affect a personal account.
6. **Show Connections.** Open Connections and explain which integrations have code paths and are waiting for each provider account, keys, approvals, and explicit consent. All are disabled by default.
7. **Show privacy controls on a personal account.** The demo stays isolated from disputes and external integrations. On a local personal account, show separate AI and call-recording consent, configured retention, data export, plan cancellation, and the review-request flow. To enable Admin review, privately obtain the existing operator account's ID with `python -m backend.admin reviewer@example.com`, set `GRITFIT_ADMIN_USER_IDS` to that ID, and restart the server.

## Suggested explanation

“Gritfit makes it easier to return to a fitness routine after a miss. It plans sessions, gives a person time to recover, and explains what the app can and cannot verify. The demo makes outcomes repeatable. The app and Android companion are built locally; connecting calling, WhatsApp, voice processing, gym partners, or sandbox payments requires the relevant test accounts and approvals, and those connections are intentionally switched off by default.”

## Questions to expect

- **Does it prove a workout happened?** No. A timer shows that a session was opened for a minimum duration. Android can contribute usage totals and Health Connect records with permission, but those signals are not proof of a specific exercise.
- **Does it charge money or send a real message?** The demo does not. It records a clearly labelled virtual-points result. External adapters are disabled until configured and consented to.
- **Can someone see a demo without credentials?** Yes. The local demo needs no account or API key. A personal account can also be created locally.
- **What is ready for a pilot?** The app, backend, database schema, provider adapters, callbacks, guardrails, and Android companion source. A pilot still needs approved provider test accounts, keys, reachable HTTPS callbacks, an Android device, and end-to-end checks against those accounts.
