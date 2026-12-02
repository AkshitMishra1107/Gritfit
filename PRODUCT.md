# Gritfit

## Platform
Web application, usable on desktop and mobile browsers.

## Stack
Builder decision under the user's instruction to begin immediately: Python FastAPI, SQLite and native HTML/CSS/JavaScript. No frontend build tool, API key, external font request, or paid service is required. SQLite keeps installation small; PostgreSQL remains a future scale option.

## Users and purpose
People rebuilding a fitness routine after missed sessions. Recovery over streaks is the principle in the supplied build guide. A commitment records the goal, the person's exact reason, session windows and a stake. A pattern of misses gets a supportive intervention, and completion closes the loop.

## Constraints
The user explicitly requires a runnable free default and iterative GitHub checkpoints. Preserve the original HTML proposal. This build includes provider adapters and an Android companion, but external services remain disabled until configured and account-verified. Local mode uses virtual points, an in-app inbox, the person's own saved voice recording, a local rules engine, and clearly labelled demo evidence. Provider APIs may need approval or incur charges; they are not required for local mode.

## Assumptions and decisions
One active commitment per user, one points stake per session, maximum 1000 points per session, 24-hour recovery grace, 21:00–08:00 quiet hours, at most one intervention per day and two per week. Self-reports do not release a stake. A server-timed app session provides low-assurance completion evidence; it is not proof of physical exercise. Demo scenarios are isolated from personal accounts. These are builder decisions, open to later revision.

The implementation provides explicit adapter paths for Gnani, Pine Labs UAT, WhatsApp Cloud, and Twilio; signed WhatsApp and Twilio callbacks; and Pine Labs reconciliation by order reference. No Pine Labs status webhook is currently implemented. Twilio reminders play prepared voice audio and use speech Gather callbacks; they do not record calls or send a phone recording to Gnani. Gnani STT is used for the separately consented voice ownership challenge on the uploaded source audio.

## Source material
The supplied Gritfit Build Guide DOCX is the behavioral authority. The existing HTML proposal supplies brand name, recovery-first tone, amber accent and strong sans-serif typography. It is a concept, not evidence of a Cult.fit partnership. Conflicting proposal copy saying a promise releases a hold is superseded by the guide: only completion evidence releases a stake.

