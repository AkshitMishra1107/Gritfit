# Android Gnani coach integration contract

Owner requested complete natural Gnani speaking plus contextual conversational AI before the next APK, using existing free credits only. No paid provider fallback, card, billing change or embedded shared account key. Keys are entered and stored natively, encrypted, excluded from exports and Git. All existing 008 features remain in scope. This is an implementation contract, not a successful live-connection claim.

## Shared native bridge

`gnani_status` returns sanitized configuration, enabled state, free-budget counters and connection readiness. Never returns a key. `gnani_settings` opens a native configuration activity. `coach_query {text,session_id?}` returns the same `{status,body}` envelope as native `api`, with full state plus `coach_mode` and an optional plain-language `coach_notice`. It uses Gnani when configured and consented, otherwise the existing offline coach with an explicit mode. Failures are visible, never silently presented as AI success. `coach_cancel` invalidates a pending turn and disconnects its request. `speak` uses Gnani when enabled, with warm/energetic female/male choices independent of character, otherwise explicitly identified device speech. `stop_speaking` stops every playback/preparation path. `speech_start` / `speech_stop` support tap-to-talk. Gnani STT may be an explicitly consented fallback when Android recognition is unavailable.

Streaming events share `gritfit:speech`: `{source:'coach',status:'thinking'|'delta'|'done'|'error',request_id,text?}`. Optional partial text is a draft, not a committed transcript message. Audio events retain `{source:'tts',status:'speaking'|'speech_level'|'speech_done'|'error',level?}`. Input recognition events keep the existing result/partial/error shapes. Generations and cancellation suppress late replies/audio after Close, Stop, backgrounding or a new query. No perpetual animation or hidden playback.

## Local engine, native-only endpoints

`POST /device/coach-begin {text,session_id?}` records a user turn, creates a request ID, prepares a bounded context/history and returns `{request_id,messages:[{role,content}],...normal body}`. No key or photos, recipient phone/UPI, SMS bodies or unrelated app usage is included. Context includes relevant routine/session status and times, aggregate progress, accepted financial rules, protected-rest state and the user's words. Consent explains that questions and relevant plan context go to Gnani. Do not include the private saved motivation automatically.

`POST /device/coach-complete {request_id,reply?,proposal?,fallback?:bool}` commits only the matching pending turn. Stale/cancelled completions are rejected. A fallback emits the actual local rules reply without duplicating the user turn. Provider text is bounded plain text. Proposals are restricted to `rest`, `move`, or `schedule_editor`; identifiers must be from the current context, timestamps validated through the normal rules. Destructive/account/payment/SMS actions cannot be proposed or executed by model output. Existing `/v8/coach/confirm` remains the mutation gate and applies the same schedule/rest validations. A model reply cannot complete a photo-based workout or alter money rules.

`POST /device/coach-cancel {request_id?}` invalidates the current turn. Beginning another invalidates the earlier turn. Export/restore must not retain pending provider authority. `/v8/coach` remains the explicit offline fallback. Public web callers cannot use these native endpoints.

## Native ownership and integration

Engine agent owns `backend/routines_v8.py` and new engine tests. Native agent owns NEW `Gnani*.kt` files, relevant focused tests and the Android manifest entry for its new settings activity. Root owns `FullAppActivity.kt`, existing `CoachVoice.kt` integration, `LocalWorkspace.kt`, web UI, version/package, docs and final checks. Avoid concurrent edits outside ownership.

Native class interface proposed: `GnaniAssistant(context,event)` with `status():JSONObject`, `configured():Boolean`, `suspend fun query(text:String,sessionId:String?):JSONObject` returning the envelope, `cancel()`, `speak(text,gender,style,answer)`, `stopSpeaking()`, `close()`. If a different signature is necessary, notify root before changing. Underlying client accepts injectable HTTP transport for tests, fixed official HTTPS host allowlist, no redirects/key leakage, strict timeouts and bounded responses. Speech audio is private temporary data and deleted on stop/completion/failure/startup cleanup. Playback obtains audio focus and reports real playback levels. Do not resubmit a failed charged request automatically.

## Free access and verification

One account key may scope STT, TTS and LLM. Use only the verified free account allocation, explicit daily/request/input/output caps and a conservative local usage ledger. Show that free credits are finite and cannot be authoritatively inferred from a local counter. Never enable billing or auto-topup. Fail closed on quota/payment/auth errors and require an explicit user action to reconnect. A shared private key is not shipped in a distributable APK. A live credential smoke test remains required before claiming successful Gnani connectivity. No real SMS or payment is part of these tests.
