# Android rebuild interface contract

The release implements the approved Edition 006 scope plus owner-approved UI/feature discussion after Edition 007. Edition 007 NEW restrictions such as minimum 20 minutes and illness caps are NOT approved. No universal duration gate, illness cap or automatic rest sharing. Five-minute SMS review, photo-ban friend fallback, optional Settle up, weekly review, smaller personal session and optional positive summaries were approved in the latest exchange.

Keep /auth/local and native bridge. New web UI uses /v8/* APIs. Engine owns backend/routines_v8.py, exposes dispatch(workspace, request, now) and body(workspace, now). Root integrates it into offline_api.py. state retains legacy state intact plus a schema8 marker/data as chosen by engine. Return top-level {state,now,free_only:true,on_device:true,user}. State keys agreed for UI are name, preferences, routines, sessions, agreements, ledger, outbox, conversation, weekly_review, migration. Use lists except preferences, migration and weekly_review. conversation is {messages:[{id,role:'user'|'coach',text,created_at}],proposal:null|{id,type,description,payload},context_session_id}. Every mutation normally returns full body. Native device route receipts retain existing return contracts.

Routine fields are id,name,activity (gym/home/walk/run/custom),mode (personal/pledged),flexible,goal,reason,timezone,slots:[{id,day:0..6,start:'17:00',end:'18:00'}],verification (photo/friend),archived,reminders,smaller_option:{enabled,minutes,activity,pledge_allowed:false}. Agreement membership is explicit agreement_id nullable on routine.

Session fields are id,routine_id,activity,name,mode,verification,original_opens_at,opens_at,closes_at,response_deadline,state (scheduled/open/in_progress/completed/awaiting_response/unverified/missed/skipped/rest/cancelled),completion_source,started_at,verified_at,evidence:{start,end},review_until,reschedule_count,history. Native compatibility also include window_id or use id and commitment_id alias routine_id.

Agreement fields are id,name,routine_ids,allowance_mode (shared/separate),allowed_misses,amount_rupees,period (weekly/monthly),recipient_name,recipient_phone,recipient_status (pending/accepted/opted_out/closed),status,version,notification_mode (per_miss/digest),positive_summary,upi_id,hold_minutes:5,rule_summary,period_total,miss_count,remaining_allowance. Never place a session in two groups. Shared one group selected IDs, separate creates one group per routine.

API operations:
GET /v8/state — initializes/migrates legacy if needed, no automatic new send authority.
POST /v8/routines — create or edit routine, id optional. Payload fields as routine above. Creating a pledged routine without an accepted agreement remains personal training with pledge pending.
POST /v8/routines/archive — {routine_id}.
POST /v8/schedule — {routine_id,scope:'single'|'future'|'weekly',session_id?,effective_date?,slots?,opens_at?,closes_at?,preview:true|false}. Preview returns {preview:{added,moved,removed,summary},...body}; apply requires preview:false.
POST /v8/personal/done — {routine_id,session_id?,date?,note?,smaller?:bool,idempotency_key}. Done does not satisfy pledged sessions.
POST /v8/sessions/action — {session_id,action:'move'|'skip'|'undo'|'correct'|'review'|'attestation',reason?,opens_at?,closes_at?}. start/finish not permitted for pledged photo except native assessment.
POST /v8/rest — {routine_ids?,session_ids?,sessions?:2,until_date?,action?:'start'|'resume'|'extend'}.
POST /v8/agreements — {id?,name,routine_ids,allowance_mode,allowed_misses,amount_rupees,period,recipient_name,recipient_phone,notification_mode,positive_summary,upi_id,response_minutes,max_reschedules}. Edits to accepted money terms pending new acceptance, no historic rewriting.
POST /v8/agreements/action — {agreement_id,action:'invite'|'close'|'cancel_invite'|'summary'|'record_payment'|'amend',amount_rupees?,note?}. No actual bank verification.
POST /v8/messages/cancel — {message_id}. Cancel only unsent, audit and never requeue same event. Correcting session is separate.
POST /v8/coach — {text,session_id?,routine_id?}. Contextual guided help and proposed actions, preserve transcript.
POST /v8/coach/confirm — {proposal_id}. Validate action and scope.
POST /v8/settings — preferences including name,coach_character,voice_gender,voice_style,appearance,reduced_motion,mute_coach,quiet_start,quiet_end,usage_consent,retention_days,spoken_reminders.
GET /v8/review — {weekly_review,...body}; POST /v8/review — {action:'keep'|'adjust',...} may simply confirm reviewed.
GET /v8/export — new versioned no-photo backup; POST /v8/import — {backup}, force fresh friend acceptance and disable SMS transport.
DELETE /v8/account — explicit reset.

Native routes when v8 active must be served by v8 engine:
GET /device/windows retains {windows,now,duration_minutes,usage_consent}, each window include its own duration_minutes.
POST /device/photo-assessment current payload with window_id,phase,activity,label confidence/capture_id fields from CameraAssessmentActivity. Only request.native true. Reject caller-supplied photos from web. Analyse via same existing v4 evidence threshold helpers where safe.
GET /device/reminders → {reminders:[{id,window_id,title,body,route,actions:['start','move','unwell'],scheduled_at?}],now,timezone}. Public lockscreen content generic; no reason/rupees. GET /device/schedule can supply all future notifications for native exact alarms.
POST /device/reminders/ack → {ok}.
POST /device/sms-capability updates physical readiness.
GET /device/sms-config → {enabled,phone,reply_prefix:'GFIT',channel_status,groups:[...]}.
GET /device/pledge-alerts → {alerts:[{id,...}]} only eligible after hold. POST /device/pledge-alerts/authorize {id} → {allowed,phone,message}. Revalidate accepted group/rest/correction/cancel before reserve.
POST /device/pledge-alerts/receipt {id,status,error?} → {ok}. No replay of unknown sends.
POST /device/recipient-reply current {sender,body,received_at?}, JOIN/CLOSE/STOP/DONE codes group-bound sender validated. Native only.
POST /device/sync or /device/usage preserve opt-in exact-window summaries, no money based on usage alone.
New native bridge settlement request accepts agreement_id only, obtains payee/amount from local engine. Opens UPI chooser with explicit Android confirmation, no automatic transfer or success claim. Native camera accepts only trusted session activity/context from /device/session if needed rather than JS mode.

Do not send real SMS or initiate real payment during tests. Root owns offline_api integration, web/index.html,web/app.js, scripts/android-ui/build.mjs, scripts/verify_android_bundle.py and docs/checkpoints. Native agent owns android/ including Gradle packaging. UI agent owns web/app-v8.js and web/v8.css. Engine agent owns backend/routines_v8.py and engine tests only. Communicate contract refinements before changing response names.

