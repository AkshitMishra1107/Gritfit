/* Gritfit Android experience. Native permissions and rules remain authoritative. */
(async function () {
  "use strict";
  const app = document.getElementById("app");
  const E = x => String(x == null ? "" : x).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const days = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"];
  const names = {gym:"Gym",home:"Home workout",walk:"Walking",run:"Running",custom:"My activity"};
  const labels = {scheduled:"Planned",open:"Ready to start",in_progress:"Session started",completed:"Completed",awaiting_response:"Needs your response",unverified:"Photo needs review",missed:"Missed",skipped:"Skipped",rest:"Protected rest",cancelled:"Cancelled"};
  let data = null, tab = "today", month = new Date(), day = key(new Date()), busy = false, context = null, returnFocus = null;
  let coachOpen = false, coachEpoch = 0, expanded = false, voiceState = "Ready", lastSpoken = "", lastSpokenStyle="", lastSpokenLocalOnly=true, submittedSpeech = "", voices = [], scheduleDraft = null, pendingRoutine = null;
  let pendingCoach=null,cancelBarrier=Promise.resolve(),coachMode="offline",coachModeKnown=false,coachNotice="",managedActivationOffered=false,gnani={configured:false,enabled:false,managed_available:false,readiness:"not_configured",live_verified:false};
  let recognizedDraft="",speechDraftBaseline="",speechTarget="coach",descriptionListening=false,coachInputDraft="";
  let deviceReadiness=null,readinessFailed=false;
  let activeCheckin=null,checkinPolling=false,checkinWatch=null;
  const positions = {}, $ = s => document.querySelector(s), all = s => Array.from(document.querySelectorAll(s));
  function key(d) { return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0"); }
  function fromKey(k) { return new Date(k+"T12:00:00"); }
  function S() { return data && data.state || {}; }
  function P() { return S().preferences || {}; }
  function routines() { return S().routines || []; }
  function sessions() { return S().sessions || []; }
  function agreements() { return S().agreements || []; }
  function routine(id) { return routines().find(r => r.id === id); }
  function session(id) { return sessions().find(s => s.id === id); }
  function agreement(id) { return agreements().find(a => a.id === id); }
  function pledgeActive(r) { return agreements().some(g=>g.id===r.agreement_id&&g.recipient_status==="accepted"&&["active","closure_pending"].includes(g.status)); }
  function localDay(value, zone) {
    if (!value) return "";
    const p = new Intl.DateTimeFormat("en-GB",{timeZone:zone || undefined,year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date(value));
    const get = t => p.find(x => x.type === t).value;
    return get("year")+"-"+get("month")+"-"+get("day");
  }
  function sd(s) { return s.local_date || localDay(s.opens_at,(routine(s.routine_id)||{}).timezone); }
  function tm(value, timeZone) {
    if (!value) return "";
    const hour12 = P().clock_format !== "24h";
    return new Intl.DateTimeFormat("en-GB", {
      hour: hour12 ? "numeric" : "2-digit",
      minute: "2-digit",
      hour12,
      timeZone: timeZone || undefined
    }).format(new Date(value));
  }
  function wallTime(value) {
    return /^\d{2}:\d{2}$/.test(value || "") ? tm("2000-01-01T" + value + ":00Z", "UTC") : "";
  }
  function dateText(k) { return fromKey(k).toLocaleDateString("en-GB",{weekday:"long",day:"numeric",month:"long"}); }
  function money(v) { return "₹"+Number(v||0).toLocaleString("en-IN"); }
  function attr(a,id) { return 'data-act="'+a+'"'+(id?' data-id="'+E(id)+'"':""); }
  function button(label,a,id,style) { return '<button type="button" class="g8-button '+(style||"")+'" '+attr(a,id)+'>'+label+'</button>'; }
  function link(label,a,id) { return button(label,a,id,"text"); }
  function icon(name) {
    const paths = {today:'<path d="m3 10 9-7 9 7v11h-6v-7H9v7H3z"/>',plan:'<rect x="4" y="5" width="16" height="16" rx="3"/><path d="M8 2v6m8-6v6M4 11h16"/>',progress:'<path d="M5 21V10m7 11V3m7 18v-8"/>',you:'<circle cx="12" cy="7" r="4"/><path d="M4 22v-2a8 8 0 0 1 16 0v2"/>',close:'<path d="m6 6 12 12M18 6 6 18"/>',arrow:'<path d="m9 5 7 7-7 7"/>'};
    return '<svg viewBox="0 0 24 24" aria-hidden="true">'+(paths[name]||paths.arrow)+'</svg>';
  }
  const native = (action,values) => window.GritfitNative.request(action,values||{});
  function responseBody(r){if(r.status>=400){const e=Error(r.body&&r.body.detail||"That request could not be completed.");e.status=r.status;throw e;}return r.body||{};}
  async function api(path,body,method) {
    const r = await native("api",{path,method:method||(body===undefined?"GET":"POST"),...(body===undefined?{}:{body})});
    responseBody(r);
    if((path==="/v8/account"&&method==="DELETE")||path==="/v8/import"){coachInputDraft="";draftCache={};lastSpoken="";lastSpokenLocalOnly=true;}
    if (r.body && r.body.state) { data=r.body; appearance(); }
    return r.body;
  }
  function gnaniEnabled(){return gnani.configured&&gnani.enabled&&!gnani.blocked_reason;}
  function providerName(mode){return /^(gnani|gnaniai)$/i.test(String(mode||""))?"GnaniAI":"Offline coach";}
  function providerInfo(){
    if(gnani.readiness==="unavailable")return "GnaniAI readiness could not be checked. Offline coaching remains available.";
    if(gnani.blocked_reason)return "GnaniAI is paused: "+gnani.blocked_reason+". Offline coaching remains available.";
    if(!gnani.configured)return gnani.managed_available?"Activate the free private coach for contextual AI and natural voices. No signup, key or card. Service limits apply.":"GnaniAI is not configured. Offline coach uses local planning rules.";
    if(!gnani.enabled)return "GnaniAI is switched off. Offline coach uses local planning rules.";
    return gnani.live_verified?"GnaniAI is enabled. Free credits are finite; usage limits apply.":"GnaniAI is enabled. A live connection has not been verified yet. Free credits are finite.";
  }
  function readinessContent() {
    if(!deviceReadiness)return '<h2>Phone readiness</h2><p class="g8-help">'+(readinessFailed?"Readiness could not be checked. Local consistency tracking remains available.":"Checking this phone’s available services…")+'</p>'+button("Check readiness","readiness-refresh",null,"text");
    const d=deviceReadiness,network=d.network||{},voice=d.voice||{},sms=d.sms||{},cloud=d.cloud||{},notifications=d.notifications||{},mic=d.microphone||{};
    const internet=({connected:"Network connected; coach endpoint not tested",offline:"Offline; local tracking still works",unvalidated:"Network present; internet not confirmed",unknown:"Network state unavailable"})[network.state]||"Network state unavailable";
    const installed=voice.offline_state==="available"?String(voice.offline_english_voices||0)+" installed English voice choices":voice.offline_state==="unavailable"?"No installed offline English voice found":"Installed voices have not been checked";
    const budget=Number.isFinite(cloud.local_requests_remaining)?"Local request budget: "+cloud.local_requests_remaining+" remaining today.":"Local request budget is not available yet.";
    const row=(label,value)=>'<div class="g8-readiness-row"><strong>'+E(label)+'</strong><span>'+E(value)+'</span></div>';
    return '<h2>Phone readiness</h2>'+row("Internet",internet)+row("Voice",installed+(voice.cloud_configured?". Cloud voice is configured; preview it to hear the actual choice.":"."))+row("Microphone",mic.permission_granted?"Permission allowed; tap-to-talk still depends on the selected service.":"Optional permission has not been allowed; typing remains available.")+row("Friend SMS",sms.ready?"Setup is ready for accepted messages; carrier delivery has not been tested.":"Not ready yet. Review permission, SIM and included-text setup when you choose a pledge.")+row("Free service",cloud.configured?budget+" This is a local limit, not the provider’s credit balance.":"Cloud coaching is optional. Personal planning and history need no paid service.")+row("Reminders",notifications.allowed&&notifications.reminders_enabled?"Enabled; quiet hours and phone battery settings still apply.":"Optional. Enable and test reminders when ready.")+'<div class="g8-readiness-actions">'+button("Choose or test voice","voices",null,"text")+button("Phone settings","permissions",null,"text")+button("SMS setup","sms-setup",null,"text")+button("Refresh readiness","readiness-refresh",null,"text")+'</div>';
  }
  async function refreshReadiness(){try{const result=await native("status");deviceReadiness=result.readiness||null;readinessFailed=!deviceReadiness;}catch(e){readinessFailed=true;}const panel=$("#g8-readiness");if(panel)panel.innerHTML=readinessContent();}
  function checkinRouteSafe(){return !!data&&!document.hidden&&!busy&&!coachOpen&&!activeDraft&&!$("#g8-layer .g8-sheet")&&!$("#g8-main form")&&!coachInputDraft.trim()&&!((draftCache.coach||{}).fields||{}).text&&!["Listening","Transcribing","Speaking","Preparing voice"].includes(voiceState);}
  async function displayCheckin(item) {
    await api("/v8/coach/check-in/ack",{checkin_id:item.checkin_id,session_id:item.session_id,status:"shown"});
    if(!checkinRouteSafe()){api("/v8/coach/check-in/ack",{checkin_id:item.checkin_id,session_id:item.session_id,status:"dismissed"}).catch(()=>{});return;}
    activeCheckin=item;coach(item.session_id,true,true);
    $("#g8-transcript").textContent=item.greeting;
    const actions=document.createElement("div");actions.id="g8-checkin-actions";actions.innerHTML=button("Tell me what happened","checkin-reason",item.session_id,"outline")+button("Move this session","move",item.session_id,"text")+button("I need rest","rest",item.routine_id,"text");$("#g8-transcript").after(actions);
    if(item.spoken_allowed&&!P().mute_coach)await speak(item.greeting,coachEpoch,"warm",true);
  }
  async function maybeAutoCheckin() {
    if(checkinPolling||!checkinRouteSafe())return;checkinPolling=true;
    try{const result=await api("/v8/coach/check-in");if(result.checkin&&checkinRouteSafe())await displayCheckin(result.checkin);}catch(e){}finally{checkinPolling=false;}
  }
  function dismissCheckin(){const item=activeCheckin;activeCheckin=null;if(item)api("/v8/coach/check-in/ack",{checkin_id:item.checkin_id,session_id:item.session_id,status:"dismissed"}).catch(()=>{});}
  function clientActionId(kind){return kind+"-"+Date.now().toString(36)+"-"+Math.random().toString(36).slice(2,11);}
  async function savePendingIntent(kind,fields){draftCache[kind]={fields};draftWrites=draftWrites.catch(()=>{}).then(()=>api("/v8/drafts",{key:kind,fields}));await draftWrites;}
  async function submitPersonalExtra(fields){await mutate("/v8/personal/done",{routine_id:fields.routine_id,date:fields.date,idempotency_key:fields.idempotency_key,new_log:true,confirmed_additional:true});await clearDraft("personal_log");close();notice("A separate personal session was logged. Pledged outcomes are unchanged.");}
  function extraPersonalSession(id){const saved=(draftCache.personal_log||{}).fields;if(saved&&saved.routine_id!==id){notice("A personal log is still awaiting a result. Open that routine to retry it before starting another.",true);return;}confirmPanel(saved?"Retry this personal log?":"Log another separate session?",saved?"This retries the same activity record using its saved action ID. It will not create a duplicate.":"Confirm only if you completed a separate activity, rather than tapping Done twice. This personal log cannot replace a pledged session.",async()=>{const fields=saved||{routine_id:id,date:day,idempotency_key:clientActionId("personal")};await savePendingIntent("personal_log",fields);await submitPersonalExtra(fields);});}
  function eligibleComeback(s){return s&&s.mode==="pledged"&&!s.comeback_of&&["missed","skipped"].includes(s.state)&&new Date(data.now||Date.now())>new Date(s.response_deadline);}
  function startComeback(s){const saved=(draftCache.comeback||{}).fields;if(saved&&saved.session_id!==s.id){notice("Another comeback request is awaiting a result. Open that session to retry it first.",true);return;}confirmPanel(saved?"Retry comeback setup?":"Start a verified comeback?","This opens a separate activity now using the original photo or agreed friend method. The original miss, allowance use and amount stay unchanged. No money is moved.",async()=>{const fields=saved||{session_id:s.id,idempotency_key:clientActionId("comeback")};await savePendingIntent("comeback",fields);const result=await api("/v8/comeback",fields);await clearDraft("comeback");render();detail(session(result.comeback_session_id));notice("Fresh evidence is needed for this comeback. The original miss and amount are unchanged.");});}
  function updateProviderStatus(){
    all("[data-gnani-mode]").forEach(n=>n.textContent=gnaniEnabled()?"GnaniAI":"Offline coach");
    all("[data-gnani-info]").forEach(n=>n.textContent=providerInfo());
    all("[data-gnani-settings]").forEach(n=>n.textContent=gnani.managed_available?"Coach privacy and limits":"GnaniAI settings");
    all("[data-gnani-help]").forEach(n=>n.textContent=gnani.managed_available?"Manage sharing choices and free service limits on this phone.":"Manage consent, your private credentials and free-credit limits in Android settings.");
    all("[data-gnani-activate]").forEach(n=>n.hidden=!gnani.managed_available||gnaniEnabled());
    const mode=$("#g8-coach-mode"),info=$("#g8-coach-notice");if(mode)mode.textContent=providerName(pendingCoach?(gnaniEnabled()?"gnani":"offline"):coachMode);if(info)info.textContent=coachNotice||providerInfo();
    all("#g8-proposal button").forEach(n=>n.disabled=!!pendingCoach);
  }
  async function refreshGnaniStatus(){
    try{const r=await native("gnani_status");gnani={configured:r.configured===true,enabled:r.enabled===true,managed_available:r.managed_available===true,readiness:String(r.readiness||"unknown").slice(0,100),live_verified:r.live_verified===true,blocked_reason:typeof r.blocked_reason==="string"?r.blocked_reason.slice(0,300):""};if(!coachModeKnown)coachMode=gnaniEnabled()?"gnani":"offline";}
    catch(e){gnani={configured:false,enabled:false,readiness:"unavailable",live_verified:false};}
    updateProviderStatus();
  }
  async function activatePrivateCoach(){
    managedActivationOffered=true;
    try{await native("gnani_activate");await refreshGnaniStatus();if(gnaniEnabled()){coachNotice="";updateProviderStatus();}}
    catch(e){notice(e.message||"The free coach service could not activate. Offline coaching remains available.",true);await refreshGnaniStatus();}
  }
  function clearCoachDraft(){const draft=$("#g8-coach-draft");if(draft){draft.textContent="";draft.hidden=true;}}
  function cancelCoach(){
    const turn=pendingCoach;coachEpoch++;pendingCoach=null;clearCoachDraft();updateProviderStatus();
    cancelBarrier=cancelBarrier.catch(()=>{}).then(()=>native("coach_cancel",{...(turn?{client_turn_id:turn.token,...(turn.requestId?{request_id:turn.requestId}:{})}:{})})).catch(()=>{});
    return cancelBarrier;
  }
  function notice(text,error) { const n=$("#g8-notice"); if(n){ n.textContent=text; n.classList.toggle("error",!!error); n.hidden=false; clearTimeout(notice.timer); notice.timer=setTimeout(()=>n.hidden=true,7000); } }
  function appearance() {
    const theme=P().appearance||"system";
    document.documentElement.classList.add("gritfit-v8");
    document.documentElement.dataset.theme=theme==="system"?(window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"):theme;
    document.documentElement.classList.toggle("g8-reduce",!!P().reduced_motion);
    document.documentElement.classList.toggle("g8-large",!!P().large_text);
    document.documentElement.classList.toggle("g8-background",document.hidden===true);
    if(reducedMotion())resetVoicePose();
  }
  function coachPose(){if(voiceState==="Speaking")return "speaking";if(voiceState==="Listening")return "listening";if(["Responding","Transcribing","Preparing voice"].includes(voiceState))return "thinking";const selected=session(context);return selected&&selected.state==="rest"?"rest":selected&&selected.state==="completed"?"complete":"idle";}
  function celebrationsEnabled() { return P().celebrations_enabled !== false; }
  function mascot(size,pose) { const c=["bumi","pip","nori"].includes(P().coach_character)?P().coach_character:"bumi"; return '<div class="g8-mascot '+(size||"")+'" data-character="'+c+'" data-voice="'+E(voiceState)+'" data-pose="'+E(pose||coachPose())+'" data-celebrate="'+celebrationsEnabled()+'" role="img" aria-label="'+c+' your coach"><span class="g8-mascot-blink" aria-hidden="true"></span></div>'; }
  function coachLauncher(){return mascot("tiny","idle")+'<span>Coach</span>';}
  function selectedCoachSession(){const selected=tab==="today"&&session(todaySelection.get(day));if(selected&&sd(selected)===day)return selected.id;if(session(context))return context;const list=daySessions(day);return (list.find(s=>!["completed","rest","missed","skipped","cancelled"].includes(s.state))||list[0]||sessions().find(s=>["open","in_progress","awaiting_response","scheduled"].includes(s.state))||{}).id;}
  function waveMarkup(){return '<svg id="g8-voice-wave" class="g8-voice-wave" viewBox="0 0 280 64" aria-hidden="true"><path d="M0 32 L280 32"></path><path d="M0 32 L280 32"></path><path d="M0 32 L280 32"></path></svg>';}
  let wavePhase=0;
  function voiceWavePath(level,layer=0,phase=0){const amplitude=Math.max(0,Math.min(1,Number(level)||0))*[21,15,9][layer],points=Array.from({length:15},(_,i)=>{const x=i*20,envelope=Math.sin(Math.PI*i/14),y=32+Math.sin(i*.85+phase+layer*.9)*amplitude*envelope;return [x,y];});let d="M"+points[0].join(" ");for(let i=1;i<points.length;i++){const previous=points[i-1],next=points[i],mid=(previous[0]+next[0])/2;d+=" C"+mid+" "+previous[1].toFixed(2)+" "+mid+" "+next[1].toFixed(2)+" "+next[0]+" "+next[1].toFixed(2);}return d;}
  function updateVoiceWave(value){const wave=$("#g8-voice-wave");if(!wave)return;const active=coachOpen&&!document.hidden&&["Speaking","Listening"].includes(voiceState)&&!reducedMotion(),level=active?Math.max(0,Math.min(1,Number(value)||0)):0;if(level)wavePhase+=.22;wave.dataset.active=String(level>0);wave.querySelectorAll("path").forEach((path,i)=>path.setAttribute("d",level?voiceWavePath(level,i,wavePhase):"M0 32 L280 32"));}
  let sceneHint=false,coachSceneObserver=null,coachGreeted=false;
  function observeCoachScene(){
    if(coachSceneObserver){coachSceneObserver.disconnect();coachSceneObserver=null;}
    const node=$("#g8-main .g8-coach-scene");if(!node)return;
    if(coachGreeted||document.hidden||reducedMotion())return;
    const greet=()=>{if(coachGreeted||document.hidden||!document.contains(node))return;coachGreeted=true;node.dataset.greeting="true";};
    if(window.IntersectionObserver){coachSceneObserver=new window.IntersectionObserver(entries=>{if(entries.some(item=>item.isIntersecting))greet();},{threshold:.5});coachSceneObserver.observe(node);}
    else greet();
  }
  document.addEventListener("visibilitychange",observeCoachScene);
  function companionCard(s){
    const character=P().coach_character||"bumi",name=character.replace(/^./,c=>c.toUpperCase());
    const rest=!!(s&&s.state==="rest"||(S().rest||{}).active);
    return '<button type="button" class="g8-coach-scene g8-today-coach" '+attr("coach-full",s&&s.id)+' aria-label="Talk with '+E(name)+'"><span class="g8-today-coach-label"><strong>'+E(name)+'</strong><small class="'+(sceneHint?'g8-scene-hint':'g8-scene-invite')+'">'+(sceneHint?"Tap to talk":"Your coach")+'</small></span><span class="g8-today-coach-art" aria-hidden="true">'+(character==="bumi"&&!rest?'<span class="g8-walk-sprite"></span>':"")+mascot("tiny",rest?"rest":"idle")+'</span></button>';
  }
  function personalActivityRow(r,list,mainPersonal){const completed=list.filter(s=>s.routine_id===r.id&&s.state==="completed"),done=completed.slice(-1)[0],main=mainPersonal&&mainPersonal.id===r.id,today=localDay(new Date(),r.timezone),photo=day===today&&["gym","home","walk","run"].includes(r.photo_context||r.activity),pending=((draftCache.personal_log||{}).fields||{}).routine_id===r.id;return '<div class="g8-personal-row"><div class="g8-list-row"><span><strong>'+E(r.name)+'</strong><small>'+(done?completed.length+" separate session"+(completed.length===1?"":"s")+" logged · personal":"Flexible · no money at stake")+'</small></span>'+(done?button(main?"View my check-ins":"View sessions","flex-history",r.id,main?"primary":"text"):day>today?'<span class="g8-help">At your own pace</span>':button("Done","flex-done",r.id,main?"primary":"outline"))+'</div><div class="g8-personal-extras">'+(done&&day<=today?button(pending?"Retry personal log":"Log another session","personal-extra",r.id,"text"):"")+(photo?button("Optional photo context",done?"personal-photo-session":"personal-photo-routine",done?done.id:r.id,"text"):"")+'</div></div>';}
  function shell() {
    app.innerHTML='<div class="g8-shell"><header class="g8-header"><a href="#today" class="g8-brand" aria-label="Gritfit Today">gritfit<span>.</span></a><button type="button" class="g8-coach-launcher" data-act="coach" aria-label="Open your coach">'+coachLauncher()+'</button></header><main id="g8-main" tabindex="-1"></main><nav class="g8-nav" aria-label="Main sections"></nav></div><div id="g8-layer"></div><div id="g8-notice" role="status" aria-live="polite" hidden></div>';
  }
  function nav(next) { sceneHint=false;if(coachOpen) close(); positions[tab]=window.scrollY; tab=next; location.hash=next; render();if(!reducedMotion()){$("#g8-main").classList.remove("g8-page-enter");void $("#g8-main").offsetWidth;$("#g8-main").classList.add("g8-page-enter");} window.scrollTo(0,positions[tab]||0); }
  function render() {
    if(dateSettleTimer){clearTimeout(dateSettleTimer);dateSettleTimer=0;}
    if(dateFrame){cancelAnimationFrame(dateFrame);dateFrame=0;}if(dateTouch){dateTouch.buttons.forEach(n=>n.style.removeProperty("will-change"));dateTouch=null;}
    if (!$("#g8-main")) shell();
    $("#g8-main").innerHTML = !data ? welcome() : !routines().some(r=>!r.archived) && tab==="today" ? firstRoutine() : ({today:today,plan:plan,progress:progress,you:you}[tab]||today)();
    $(".g8-nav").innerHTML = data ? [["today","Today"],["plan","My plan"],["progress","Progress"],["you","You"]].map(([id,n])=>'<button '+attr("nav",id)+' aria-current="'+(id===tab?"page":"false")+'" class="'+(id===tab?"selected":"")+'">'+icon(id)+'<span>'+n+'</span></button>').join("") : "";
    $(".g8-header").hidden=!data;const launcher=$(".g8-coach-launcher");if(launcher)launcher.innerHTML=coachLauncher();
    appearance();
    updateProviderStatus();
    if(data&&tab==="you")refreshReadiness();
    observeCoachScene();
  }
  function welcome() {
    return '<section class="g8-welcome"><div class="g8-brand">gritfit<span>.</span></div>'+mascot("hero")+'<h1>Make room<br>for your comeback.</h1><p>A realistic routine. A little encouragement. A fresh start whenever you need one.</p><form id="g8-profile"><label>What should we call you?<input name="name" autocomplete="given-name" required maxlength="80" placeholder="Your name"></label><p class="g8-error" role="alert"></p><button class="g8-button primary" type="submit">Get started</button></form><p class="g8-help">Your plan lives on this phone. No signup needed.</p></section>';
  }
  function firstRoutine() {
    return '<section class="g8-intro g8-week-intro"><span class="g8-eyebrow">Hello, '+E(S().name)+'</span><h1>Make it<br>weekly.</h1><p>Pick a routine you already do. You can adjust it before saving.</p>'+
      button("Use the Mon, Wed, Fri gym preset","weekly-preset",null,"primary")+
      button("Tell us your usual week","describe-plan",null,"outline")+
      button("Choose days myself","weekly-manual",null,"outline")+
      link("Plan my first activity with more options","routine")+
      '<p class="g8-help">Start personal. A friend pledge and phone permissions are optional.</p></section>';
  }
  function dateStrip() {
    const selected=fromKey(day);
    return '<div class="g8-date-heading"><span>'+selected.toLocaleDateString("en-GB",{month:"long",year:"numeric"})+'</span>'+link("Calendar","nav","plan")+'</div><div class="g8-date-scroll" aria-label="Choose a day; swipe for adjacent dates">'+Array.from({length:7},(_,i)=>{const d=new Date(selected);d.setDate(selected.getDate()+i-3);const k=key(d);return '<button data-act="date" data-id="'+k+'" class="g8-date '+(k===day?"selected":"")+'" style="transform:translateY('+dateCurve(i-3)+'px)" aria-label="'+dateText(k)+'" aria-pressed="'+(k===day)+'"><small>'+days[(d.getDay()+6)%7]+'</small><strong>'+d.getDate()+'</strong><i></i></button>';}).join("")+'</div>';
  }
  function dateCurve(distance){return Math.max(-8,30-Math.abs(distance)*10);}
  function dateDragTransform(index,dx,step){return "translate("+dx.toFixed(2)+"px,"+dateCurve(index-3+dx/step).toFixed(2)+"px)";}
  function daySessions(k) { return sessions().filter(s=>sd(s)===k && s.state!=="cancelled"); }
  const activityFilters = {today: "all", progress: "all"};
  let plannerRange = "week", plannerDay = key(new Date()), progressDay = key(new Date());

  function activityFilter() {
    const selected = activityFilters[tab];
    return selected === "pledged" || routine(selected) ? selected : "all";
  }

  function activityFilterButton(label, value) {
    const selected = activityFilter() === value;
    return '<button type="button" class="g8-button'+(selected?' selected':'')+
      '" '+attr("filter", value)+' aria-pressed="'+selected+'">'+label+'</button>';
  }

  function progressSessions(list) {
    const filter=activityFilter();
    return list.filter(s=>filter==="all" || (filter==="pledged"?s.mode==="pledged":s.routine_id===filter));
  }
  function verifiedPledged(s){return s.mode==="pledged"&&s.state==="completed"&&["photo_context","friend_confirmed"].includes(s.completion_source);}
  function graphLevel(count,binary){return count&&binary?5:Math.min(count,4);}
  function monthSessions() {
    const prefix=key(new Date(month.getFullYear(),month.getMonth(),1)).slice(0,7);
    return progressSessions(sessions().filter(s=>s.state!=="cancelled"&&sd(s).slice(0,7)===prefix));
  }
  function planCheckins() {
    return ((S().weekly_review||{}).routines||[]).filter(item=>!((routine(item.routine_id)||{}).archived)&&(item.review_prompt||item.return_due)).map(item=>'<section class="g8-plan-checkin"><h3>'+E(item.name)+'</h3><p>'+E(item.return_due?"Your protected rest has ended. Would you like to resume, extend rest or revise the plan?":item.review_prompt)+'</p>'+(item.return_due?button("Resume this routine","resume-rest",item.routine_id,"outline")+button("Extend rest","rest",item.routine_id,"outline")+button("Review my plan",(routine(item.routine_id)||{}).flexible?"routine":"next-week",item.routine_id,"text"):button("Talk about what got in the way","review-difficulty",item.routine_id,"outline"))+'</section>').join("");
  }
  function restoredAgreementHistory() {
    const groups=(S().migration||{}).agreement_history||[];
    return groups.length?'<section class="g8-restored-history"><h2>Restored agreement history</h2><p class="g8-help">These are descriptive records. They do not permit messages, activate a pledge or confirm closure. Recreate an agreement and get fresh friend acceptance to use it.</p>'+groups.map(g=>'<article class="g8-week-routine"><h3>'+E(g.name)+'</h3><p>'+E(g.recipient_name||"Friend")+' · '+E(g.allowed_misses)+' allowed misses '+E(g.period)+' · '+money(g.amount_rupees)+' per extra miss</p><small>'+E(g.status||"Imported history")+'</small></article>').join("")+'</section>':"";
  }
  function restoredLedgerHistory() {
    const rows=(S().migration||{}).ledger_history||[];
    return rows.length?'<section class="g8-restored-history"><h2>Restored ledger history</h2><p class="g8-help">Historical records only. These do not restart payment or message authority. External payments remain self-reported.</p>'+rows.map(row=>'<div class="g8-list-row"><span>'+E(row.type==="payment"?"Reported external payment":"Recorded extra miss")+'<small>'+E(row.period||"")+' · '+E(row.status||"Imported")+'</small></span><strong>'+money(row.amount_rupees)+'</strong></div>').join("")+'</section>':"";
  }
  function activityLegend(binary) {
    const item = (style,label) => '<span class="g8-legend-pair"><i class="'+style+'" aria-hidden="true"></i>'+label+'</span>';
    const marks = binary ? [item("g8-legend-cell level0","No verified completion"),item("g8-legend-cell level5","Verified completion")] :
      ["0","1","2","3","4+"].map((label,level)=>item("g8-legend-cell level"+level,label));
    return '<div class="g8-consistency-legend" aria-label="Completion scale">'+marks.join("")+'</div>'+
      '<div class="g8-consistency-legend statuses" aria-label="Other day states">'+
      item("miss","Missed or skipped")+item("rest","Protected rest")+item("uncertain","Needs review")+item("future","Future")+'</div>';
  }

  function monthButton(action, symbol, direction) {
    const label = (direction < 0 ? "Previous month" : "Next month") + ", " +
      new Date(month.getFullYear(), month.getMonth() + direction, 1)
        .toLocaleDateString("en-GB", {month: "long", year: "numeric"});
    return '<button type="button" class="g8-button icon" '+attr(action)+' aria-label="'+E(label)+'">'+symbol+'</button>';
  }

  function datesInMonth(date) {
    const year=date.getFullYear(),index=date.getMonth();
    return Array.from({length:new Date(year,index+1,0).getDate()},(_,i)=>key(new Date(year,index,i+1)));
  }
  function monthPadding(first) {
    return days.map(d=>'<span class="g8-weekday" aria-hidden="true">'+d+'</span>').join("")+
      '<span aria-hidden="true"></span>'.repeat((fromKey(first).getDay()+6)%7);
  }
  function groupSessions(list) {
    const dates=new Map();
    for(const entry of list){
      const date=sd(entry);
      if(!dates.has(date))dates.set(date,[]);
      dates.get(date).push(entry);
    }
    return dates;
  }
  function dayOutcome(list) {
    const done=list.filter(s=>s.state==="completed");
    const eligible=list.filter(s=>s.mode==="pledged"&&s.group_snapshot&&!s.financial_exempt&&s.state!=="rest");
    return {
      done:done.length, verified:done.filter(verifiedPledged).length,
      planned:list.filter(s=>s.slot_id||!(routine(s.routine_id)||{}).flexible).length,
      eligible:eligible.length, kept:eligible.filter(verifiedPledged).length,
      missed:list.filter(s=>["missed","skipped"].includes(s.state)).length,
      rest:list.filter(s=>s.state==="rest").length,
      uncertain:list.filter(s=>["unverified","awaiting_response"].includes(s.state)).length
    };
  }
  function monthGrid(list=monthSessions()) {
    const dates=datesInMonth(month), byDay=groupSessions(list), todayKey=key(new Date());
    const selectedDay=tab==="progress"?progressDay:day, filter=activityFilter(), binary=filter==="pledged";
    const cells=dates.map(k=>{
      const result=dayOutcome(byDay.get(k)||[]), done=binary?result.verified:result.done;
      const future=k>todayKey, selected=k===selectedDay;
      const note=future?", future date":"";
      const label=dateText(k)+", "+done+(binary?" verified pledged completions":" completed")+note+
        (result.missed?", missed or skipped session":"")+(result.rest?", protected rest":"")+(result.uncertain?", needs review":"");
      return '<button type="button" class="g8-day level'+graphLevel(done,binary)+(k===todayKey?" now":"")+(selected?" chosen":"")+(future?" future":"")+'" '+attr("day-detail",k)+' aria-label="'+E(label)+'" aria-pressed="'+selected+'"><span>'+Number(k.slice(-2))+'</span><span class="g8-day-markers" aria-hidden="true">'+(result.missed?'<i class="miss"></i>':"")+(result.rest?'<i class="rest"></i>':"")+(result.uncertain?'<i class="uncertain"></i>':"")+'</span></button>';
    }).join("");
    const filterName=binary?"Pledged activity":(routine(filter)||{}).name||"All activity";
    return '<div class="g8-month-head">'+monthButton("month-prev","‹",-1)+'<strong>'+month.toLocaleDateString("en-GB",{month:"long",year:"numeric"})+'</strong>'+monthButton("month-next","›",1)+'</div><p class="g8-help g8-grid-scope">'+E(filterName)+(binary?' · colour shows verified completions':' · colour shows how many activities you completed')+'</p><div class="g8-grid-scroll g8-consistency-grid"><div class="g8-month">'+monthPadding(dates[0])+cells+'</div></div>'+activityLegend(binary);
  }
  function sessionCard(s,small,main=false) {
    const r=routine(s.routine_id)||{},zone=r.timezone,personal=s.mode==="personal";
    let action=personal?"Mark done":s.verification==="friend"?"Request confirmation":s.state==="in_progress"?"Finish & capture photo":"Start & capture photo",a=personal?"done":s.verification==="friend"?"attestation":"capture";
    if(["completed","rest","missed","skipped","scheduled"].includes(s.state)){action=s.state==="scheduled"?"View session":s.state==="completed"?"View check-in":s.state==="rest"?"Review rest":"Review what happened";a="session";}
    if(s.state==="awaiting_response"){action="Review what happened";a="recover";}
    if(s.state==="unverified"){action=personal?"Mark done":s.verification==="friend"?"View friend confirmation":"Retry a fresh photo";a=personal?"done":s.verification==="friend"?"attestation-status":"capture";}
    const settled=["completed","rest","missed","skipped"].includes(s.state);
    const stateLabel=s.state==="unverified"?(personal?"Optional photo needs review":s.verification==="friend"?"Awaiting friend confirmation":labels[s.state]):labels[s.state]||s.state;
    const badge=s.comeback_of?"Comeback":personal?"Personal":pledgeActive(r)?"Pledged":"Pledge pending";
    const info='<div class="g8-row"><span class="g8-status '+E(s.state)+'">'+E(stateLabel)+'</span><span class="g8-badge">'+badge+'</span></div><h2>'+E(s.name||r.name||names[s.activity]||"Activity")+'</h2><p class="g8-session-time">'+(r.flexible?'<span>Flexible personal activity · '+(s.state==="completed"?"self-reported":"at your own pace")+'</span>':tm(s.opens_at,zone)+' <span>to</span> '+tm(s.closes_at,zone))+'</p>';
    const explanation=s.state!=="unverified"?"":'<p class="g8-help">'+(personal?"Your optional photo was inconclusive. You can still use Quick Done or retry the optional check from activity details.":s.verification==="friend"?"Your friend’s matching reply is needed. A missing reply is not completion. No photo is required for this agreed method.":"This photo did not give enough activity context. Try brighter light and a clearer view of your activity. No automatic penalty is added; the related alert stays on hold.")+'</p>';
    const change=settled?"":link("Change plans","changes",s.id);
    if(main){
      const completed=s.state==="completed";
      const leading=completed||a==="done"?'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg>':a==="capture"?'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h4l2-3h6l2 3h4v13H3z"/><circle cx="12" cy="13" r="3"/></svg>':icon("plan");
      return '<article class="g8-session g8-primary-session" data-state="'+E(s.state)+'"><div class="g8-activity-copy">'+info+explanation+change+'</div>'+button('<span class="g8-activity-action-icon">'+leading+'</span><span>'+action+'</span>'+icon("arrow"),a,s.id,"primary")+'</article>';
    }
    return '<article class="g8-session '+(small||settled?"compact":"")+'">'+info+explanation+button(action,a,s.id,settled?"outline":"primary")+change+'<div class="g8-context-coach">'+mascot("tiny",s.state==="rest"?"rest":s.state==="completed"?"complete":"idle")+link("Talk it through","coach",s.id)+'</div></article>';
  }
  const todaySelection=new Map();
  const todayPriority={in_progress:0,awaiting_response:1,unverified:2,open:3,scheduled:4,rest:5,completed:6,missed:7,skipped:7};
  function todaySchedule(list=daySessions(day)) {
    return list.filter(s=>!(routine(s.routine_id)||{}).flexible).sort((a,b)=>String(a.opens_at).localeCompare(b.opens_at));
  }
  function preferredActivity(scheduled) {
    return scheduled.find(s=>s.id===todaySelection.get(day))||scheduled.reduce((best,s)=>!best||(todayPriority[s.state]??99)<(todayPriority[best.state]??99)?s:best,null);
  }
  function activityArt(s) {
    const r=routine(s.routine_id)||{},kind=r.photo_context||s.activity||r.activity;
    const activity=["gym","run","walk","home"].includes(kind)?kind:"";
    // Keep the artwork stable for this occurrence when switching tabs, refreshing or moving it.
    const occurrence=String(s.id||s.opens_at||"");
    let variant=0;
    for(const character of occurrence)variant=(variant+character.charCodeAt(0))%2;
    return {activity,variant:variant?"editorial":"original"};
  }
  function activityDeck(s,scheduled,nextUp,slide) {
    const index=scheduled.indexOf(s),multiple=scheduled.length>1,art=activityArt(s);
    const control=(direction,label,disabled)=>'<button type="button" class="g8-activity-arrow '+(direction<0?"previous":"next")+'" '+attr("activity-slide",String(direction))+' aria-label="'+label+'"'+(disabled?" disabled":"")+'>'+icon("arrow")+'</button>';
    const caption=(index+1)+" of "+scheduled.length;
    return '<section class="g8-activity-deck" aria-label="'+(nextUp?"Upcoming activity":"Planned activities")+'" data-activity="'+art.activity+'" data-art="'+art.variant+'" data-slide="'+(slide||"")+'">'+(art.activity?'<div class="g8-activity-backdrop" aria-hidden="true"><span class="g8-activity-image"></span></div>':"")+(nextUp?'<p class="g8-up-next">Up next · '+E(dateText(sd(s)))+'</p>':"")+'<div class="g8-activity-photo" aria-hidden="true"'+(multiple?' data-swipe-activity="true"':'')+'>'+(art.activity?'<span class="g8-activity-image"></span>':icon("plan"))+'</div>'+(multiple?'<div class="g8-activity-controls" role="group" aria-label="Choose an activity">'+control(-1,"Previous activity",index===0)+'<span>'+caption+'</span>'+control(1,"Next activity",index===scheduled.length-1)+'</div>':"")+sessionCard(s,false,true)+'</section>';
  }
  function todayFocus(scheduled,hasFlexible,slide,upcoming) {
    const selected=preferredActivity(scheduled);
    if(selected)todaySelection.set(day,selected.id);
    const primary=selected||upcoming;
    const panel=primary?activityDeck(primary,selected?scheduled:[upcoming],!!upcoming,slide):'<section class="g8-day-off"><h2>'+((S().rest||{}).active?"Room to rest.":"A little breathing room.")+'</h2><p>No scheduled session on this day.</p>'+(!hasFlexible?button("Plan my next activity","nav","plan","primary"):link("Review my plan","nav","plan"))+'</section>';
    return panel+companionCard(primary);
  }
  function moveActivity(direction,restoreFocus=false) {
    const focus=$(".g8-today-focus");
    if(busy||tab!=="today"||!focus)return;
    const scheduled=todaySchedule();
    const selected=preferredActivity(scheduled),index=scheduled.indexOf(selected),next=scheduled[index+direction];
    if(!selected||!next)return;
    todaySelection.set(day,next.id);
    focus.innerHTML=todayFocus(scheduled,false,direction<0?"back":"forward");
    observeCoachScene();
    if(restoreFocus){
      const target=focus.querySelector('.g8-activity-arrow[data-id="'+direction+'"]:not(:disabled)')||focus.querySelector(".g8-activity-arrow:not(:disabled)");
      if(target)target.focus();
    }
    const status=$("#g8-activity-position");
    if(status)status.textContent=(next.name||(routine(next.routine_id)||{}).name||"Activity")+", "+(index+direction+1)+" of "+scheduled.length;
  }
  function today() {
    const list=daySessions(day),scheduled=todaySchedule(list);
    const personal=routines().filter(r=>!r.archived&&r.mode==="personal"&&r.flexible),pending=(S().outbox||[]).filter(m=>["prepared","queued","held","pending"].includes(m.status)&&m.kind!=="invite");
    const upcoming=!scheduled.length&&day===key(new Date())?sessions().filter(s=>sd(s)>day&&s.state==="scheduled").sort((a,b)=>String(a.opens_at).localeCompare(b.opens_at))[0]:null;
    const mainPersonal=!scheduled.length&&!upcoming?(personal.find(r=>!list.some(s=>s.routine_id===r.id&&s.state==="completed"))||personal[0]):null;
    const personalRows=personal.map(r=>personalActivityRow(r,list,mainPersonal)).join("");
    return dateStrip()+'<div class="g8-today-focus">'+todayFocus(scheduled,!!mainPersonal,"",upcoming)+'</div><span id="g8-activity-position" class="g8-sr" role="status" aria-live="polite"></span>'+planCheckins()+(pending.length?'<button class="g8-attention" data-act="messages">'+icon("arrow")+'<span>Review a pending friend message<small>Correct a mistake before it is sent.</small></span></button>':"")+(personal.length?'<div class="g8-section-head"><h3>At your own pace</h3><span>Personal</span></div>'+personalRows:"")+'<div class="g8-section-head"><h3>Days you showed up</h3>'+link("See progress","nav","progress")+'</div><div class="g8-segments">'+activityFilterButton("All activity","all")+activityFilterButton("Pledged","pledged")+'</div>'+monthGrid()+'<button class="g8-review-link" data-act="weekly"><strong>A week to learn from</strong><span>Commitments, comebacks and one useful next step '+icon("arrow")+'</span></button>';
  }
  function shiftDay(date,offset) {
    const changed=fromKey(date);
    changed.setDate(changed.getDate()+offset);
    return key(changed);
  }
  function plannerDates(date) {
    if(plannerRange==="month")return datesInMonth(fromKey(date));
    const monday=shiftDay(date,-((fromKey(date).getDay()+6)%7));
    return Array.from({length:7},(_,i)=>shiftDay(monday,i));
  }
  function stepPlanner(direction) {
    if(plannerRange==="week")return shiftDay(plannerDay,direction*7);
    const date=fromKey(plannerDay);
    const last=new Date(date.getFullYear(),date.getMonth()+direction+1,0).getDate();
    return key(new Date(date.getFullYear(),date.getMonth()+direction,Math.min(date.getDate(),last)));
  }
  function plannerLimit(active) {
    const now=(data||{}).now||new Date();
    const anchors=active.filter(r=>!r.flexible).map(r=>localDay(now,r.schedule_timezone||r.timezone)).sort();
    // The local schedule engine currently materializes 35 days ahead.
    return shiftDay(anchors[0]||key(new Date(now)),35);
  }
  function plannerPeriod(dates) {
    if(plannerRange==="month")return fromKey(dates[0]).toLocaleDateString("en-GB",{month:"long",year:"numeric"});
    const short=k=>fromKey(k).toLocaleDateString("en-GB",{day:"numeric",month:"short"});
    return short(dates[0])+" – "+short(dates[6]);
  }
  function plannerRow(s) {
    const r=routine(s.routine_id)||{}, range=tm(s.opens_at,r.timezone)+" – "+tm(s.closes_at,r.timezone);
    return '<button type="button" class="g8-list-row" '+attr("session",s.id)+'><span><strong>'+E(s.name||r.name)+'</strong><small>'+E(range)+' · '+(s.mode==="pledged"?"Pledged":"Personal")+'</small></span><span class="g8-planner-status">'+E(labels[s.state]||s.state)+'</span>'+icon("arrow")+'</button>';
  }
  function plannerAgenda(dates,byDay,lastKnown) {
    const chosen=byDay.get(plannerDay)||[];
    const label=plannerRange==="month"?"Rest of this month":"Rest of this week";
    const remaining=dates.filter(k=>k!==plannerDay&&byDay.has(k));
    const selected=chosen.length?chosen.map(plannerRow).join(""):'<p class="g8-help">'+(plannerDay>lastKnown?"Scheduled sessions for this date will appear closer to the day.":"No scheduled sessions on this day.")+'</p>';
    return '<section class="g8-planner-agenda" aria-label="Scheduled sessions"><h2>'+E(dateText(plannerDay))+'</h2>'+selected+
      '<h2>'+label+'</h2>'+(remaining.length?remaining.map(k=>'<section class="g8-planner-group"><h3>'+E(dateText(k))+'</h3>'+byDay.get(k).map(plannerRow).join("")+'</section>').join(""):'<p class="g8-help">No other scheduled sessions in this '+plannerRange+'.</p>')+'</section>';
  }
  function plannerCalendar(active) {
    const lastKnown=plannerLimit(active), dates=plannerDates(plannerDay), monthly=plannerRange==="month", nowKey=key(new Date());
    const byDay=groupSessions(sessions().filter(s=>s.state!=="cancelled"&&(s.slot_id||!(routine(s.routine_id)||{}).flexible)));
    const options=["week","month"].map(range=>'<button type="button" '+attr("planner-range",range)+' aria-pressed="'+(range===plannerRange)+'">'+(range==="week"?"Week":"Month")+'</button>').join("");
    const arrows=[-1,1].map(direction=>{
      const action=direction<0?"planner-prev":"planner-next", text=direction<0?"Previous":"Next";
      const target=plannerDates(stepPlanner(direction));
      return '<button type="button" class="g8-button icon" '+attr(action)+' aria-label="'+text+' '+plannerRange+', '+E(plannerPeriod(target))+'"'+(target[0]>lastKnown?" disabled":"")+'>'+(direction<0?"‹":"›")+'</button>';
    });
    const cells=dates.map((k,index)=>{
      const count=(byDay.get(k)||[]).length, selected=k===plannerDay, calendarDay=Number(k.slice(-2));
      const unavailable=k>lastKnown&&!count;
      const subtitle=unavailable?"Available later":count+" scheduled";
      const content=(monthly?"":'<small>'+days[index]+'</small>')+'<strong>'+calendarDay+'</strong>'+(count?'<span class="g8-planner-count">'+count+'</span>':"");
      return '<button type="button" class="g8-planner-date" '+attr("planner-day",k)+' aria-label="'+E(dateText(k)+", "+subtitle)+'" aria-pressed="'+selected+'"'+(k===nowKey?' aria-current="date"':'')+(unavailable?" disabled":"")+'>'+content+'</button>';
    }).join("");
    const notice=dates[dates.length-1]>lastKnown?'<p class="g8-help">Schedule shown through '+E(dateText(lastKnown))+'. Later dates appear as they get closer.</p>':"";
    return '<section class="g8-planner" aria-label="Calendar planner"><div class="g8-segments" role="group" aria-label="Calendar view">'+options+'</div><div class="g8-month-head">'+arrows[0]+'<strong>'+E(plannerPeriod(dates))+'</strong>'+arrows[1]+'</div><div class="g8-grid-scroll"><div class="g8-month g8-planner-days '+plannerRange+'">'+(monthly?monthPadding(dates[0]):"")+cells+'</div></div>'+notice+plannerAgenda(dates,byDay,lastKnown)+'</section>';
  }
  function routineSummary(r) {
    return '<article class="g8-routine"><div class="g8-row"><span class="g8-badge">'+(r.mode==="pledged"?(pledgeActive(r)?"Pledged":"Pledge pending"):"Personal")+(r.flexible?" · Flexible":"")+'</span>'+link("Edit activity","routine",r.id)+'</div><h3>'+E(r.name)+'</h3>'+(r.goal?'<p>'+E(r.goal)+'</p>':"")+
      (r.flexible?(r.weekly_target?'<p>'+E(r.weekly_target)+' sessions each week · Any day</p>':'<p>Any day</p>'):(r.slots||[]).map(sl=>'<div class="g8-slot"><strong>'+days[sl.day]+'</strong><span>'+E(wallTime(sl.start))+'–'+E(wallTime(sl.end))+'</span></div>').join("")+button("Edit schedule","schedule",r.id,"outline"))+
      (r.reason?'<blockquote>“'+E(r.reason)+'”</blockquote>':"")+'<div class="g8-row">'+link("Protected rest","rest",r.id)+link("Archive","archive",r.id)+'</div></article>';
  }
  function plan() {
    const active=routines().filter(r=>!r.archived);
    return '<div class="g8-page-heading g8-planner-heading"><h1>Your schedule</h1>'+(active.length?link("Edit routines","planner-routines"):link("Add activity","routine"))+'</div>'+plannerCalendar(active)+
      '<div class="g8-section-head"><h2 id="g8-planner-routines" tabindex="-1">Your routines</h2>'+(active.length?link("Add activity","routine"):"")+'</div>'+(active.length?active.map(routineSummary).join(""):'<p class="g8-help">Add an activity to start planning.</p>')+
      '<div class="g8-section-head"><h2>Friend agreements</h2>'+link("Add pledge","agreement")+'</div>'+(agreements().length?agreements().map(g=>'<button type="button" class="g8-list-row" '+attr("agreement",g.id)+'><span><strong>'+E(g.name)+'</strong><small>'+money(g.amount_rupees)+' per extra miss · '+E(g.recipient_status||g.status)+'</small></span>'+icon("arrow")+'</button>').join(""):'<p class="g8-help">A pledge is optional. Your routines work without it.</p>')+restoredAgreementHistory();
  }
  function progress() {
    const list=monthSessions(), stats=dayOutcome(list), filter=activityFilter(), binary=filter==="pledged";
    const recent=list.filter(s=>sd(s)<=key(new Date())).sort((a,b)=>String(b.opens_at).localeCompare(a.opens_at));
    return '<div class="g8-progress"><div class="g8-page-heading"><h1>Your consistency</h1></div><p class="g8-progress-metric"><strong>'+(binary?stats.verified:stats.done)+'</strong><span>'+(binary?"Verified pledged sessions":"Sessions completed")+'</span></p>'+
      '<div class="g8-segments" role="group" aria-label="Activity filter">'+activityFilterButton("All activity","all")+activityFilterButton("Pledged","pledged")+'</div>'+monthGrid(list)+
      (routines().length?'<label>Filter by activity<select id="g8-progress-filter" name="progress_filter"><option value="all" '+(filter==="all"?"selected":"")+'>All activity</option><option value="pledged" '+(binary?"selected":"")+'>Pledged activity</option>'+routines().map(r=>'<option value="'+E(r.id)+'" '+(filter===r.id?"selected":"")+'>'+E(r.name)+(r.archived?" · archived":"")+'</option>').join("")+'</select></label>':"")+
      button("Review this week","weekly",null,"outline")+'<div class="g8-section-head"><h2>Sessions this month</h2></div>'+(recent.map(s=>'<button type="button" class="g8-list-row" '+attr("session",s.id)+'><span><strong>'+E(s.name||(routine(s.routine_id)||{}).name)+'</strong><small>'+E(dateText(sd(s)))+' · '+E(labels[s.state]||s.state)+'</small></span>'+icon("arrow")+'</button>').join("")||'<p>No sessions recorded for this month and activity.</p>')+restoredLedgerHistory()+link("View friend messages","messages")+'</div>';
  }
  function openDayOutcome(date) {
    const list=progressSessions(daySessions(date)), stats=dayOutcome(list), binary=activityFilter()==="pledged";
    const counts=[["Scheduled",stats.planned],["Completed",binary?stats.verified:stats.done]];
    if(binary)counts.push(["Eligible pledged sessions",stats.eligible],["Eligible sessions kept",stats.kept]);
    const statuses=[["Missed or skipped",stats.missed],["Protected rest",stats.rest],["Needs review",stats.uncertain]].filter(([,n])=>n>0);
    const summary='<dl class="g8-day-counts">'+counts.concat(statuses).map(([label,n])=>'<div><dt>'+label+'</dt><dd>'+n+'</dd></div>').join("")+'</dl>';
    const rows=list.map(s=>'<button type="button" class="g8-list-row" '+attr("session",s.id)+'><span><strong>'+E(s.name||(routine(s.routine_id)||{}).name)+'</strong><small>'+E(labels[s.state]||s.state)+(s.state==="completed"?' · '+E(completionLabel(s.completion_source||s.mode)):"")+'</small></span>'+icon("arrow")+'</button>').join("");
    const note=date>key(new Date())?'<p class="g8-help">This date is in the future.</p>':"";
    open(dateText(date),note+summary+(rows||'<p>No activity recorded for this day and activity choice.</p>')+button("View date in planner","planner-open-date",date,"outline"));
  }
  function retentionOptions() {
    const saved = Number(P().retention_days);
    const selected = Number.isInteger(saved) && saved >= 1 && saved <= 365 ? saved : 30;
    const options = [...new Set([7, 30, 90, selected])].sort((a, b) => a - b);
    return options.map(days =>
      '<option value="'+days+'"'+(days === selected ? ' selected' : '')+'>'+
      days+(days === 1 ? ' day' : ' days')+'</option>'
    ).join("");
  }

  function you() {
    const is24Hour = P().clock_format === "24h";
    const clockFormat = '<label>Time format<select name="clock_format"><option value="12h">12-hour (5:30 pm)</option><option value="24h"'+(is24Hour?' selected':'')+'>24-hour (17:30)</option></select></label>';
    return '<div class="g8-page-heading"><h1>You</h1><p>Your coach. Your preferences.</p></div>'+providerSettings()+'<section id="g8-readiness" class="g8-readiness" aria-label="Phone readiness">'+readinessContent()+'</section><form id="g8-settings"><label>Your name<input name="name" required value="'+E(S().name||"")+'" maxlength="80"></label><fieldset><legend>Your coach</legend><div class="g8-characters">'+["bumi","pip","nori"].map(c=>'<label><input type="radio" name="coach_character" value="'+c+'" '+((P().coach_character||"bumi")===c?"checked":"")+'><span class="g8-mascot small" data-character="'+c+'" role="img" aria-label="'+c+'"></span><strong>'+c[0].toUpperCase()+c.slice(1)+'</strong></label>').join("")+'</div></fieldset><label>Voice delivery<select name="voice_style"><option value="warm" '+(P().voice_style!=="energetic"?"selected":"")+'>Warm and reassuring</option><option value="energetic" '+(P().voice_style==="energetic"?"selected":"")+'>Energetic and encouraging</option></select></label><label>Voice preference<select name="voice_gender"><option value="female">Female</option><option value="male" '+(P().voice_gender==="male"?"selected":"")+'>Male</option></select></label>'+button("Choose an actual available voice","voices",null,"outline")+button("Preview speaking","voice-preview",null,"outline")+'<p class="g8-help">Available voices depend on this phone. Preview the actual voice before choosing it.</p><label>Appearance<select name="appearance">'+[["system","Follow phone"],["light","Light"],["dark","Dark"]].map(([v,l])=>'<option value="'+v+'" '+((P().appearance||"system")===v?"selected":"")+'>'+l+'</option>').join("")+'</select></label>'+clockFormat+check("reduced_motion","Reduce animation",P().reduced_motion)+check("celebrations_enabled","Animate workout celebrations",celebrationsEnabled())+check("large_text","Larger text",P().large_text)+check("mute_coach","Mute spoken coach replies",P().mute_coach)+check("coach_checkins_enabled","Gentle coach check-ins after a missed window",P().coach_checkins_enabled!==false)+check("spoken_reminders","Speak reminders when appropriate",P().spoken_reminders)+check("usage_consent","Optional session app-usage totals",P().usage_consent)+'<div class="g8-fields"><label>Quiet hours start<input name="quiet_start" type="time" value="'+E(P().quiet_start||"21:00")+'"></label><label>Quiet hours end<input name="quiet_end" type="time" value="'+E(P().quiet_end||"08:00")+'"></label></div><label>Conversation retention<select name="retention_days">'+retentionOptions()+'</select></label><p class="g8-error" role="alert"></p><button class="g8-button primary">Save preferences</button></form><div class="g8-settings-links">'+button("Permissions and reminders","permissions",null,"row")+button("Send a test reminder","reminder-test",null,"row")+button("Set up SIM messaging","sms-setup",null,"row")+button("Save a private backup","export",null,"row")+button("Restore a backup","import",null,"row")+button("Privacy and data","privacy",null,"row")+button("Reset this phone’s data","reset",null,"row danger")+'</div>';
  }
  function check(name,label,on) { return '<label class="g8-check"><input type="checkbox" name="'+name+'" '+(on?"checked":"")+'><span>'+label+'</span></label>'; }
  function providerSettings(){return '<section class="g8-provider-setting" aria-label="Coach connection"><div class="g8-row"><strong data-gnani-mode>'+E(gnaniEnabled()?"GnaniAI":"Offline coach")+'</strong><button type="button" class="g8-button text" data-act="gnani-settings" data-gnani-settings>Coach settings</button></div><p class="g8-help" data-gnani-info>'+E(providerInfo())+'</p><p class="g8-help" data-gnani-help>Manage sharing choices and coach limits on this phone.</p><button type="button" class="g8-button outline" data-act="gnani-activate" data-gnani-activate hidden>Activate free private coach</button></section>';}
  function coachStatusMarkup(){return '<div class="g8-coach-provider"><strong id="g8-coach-mode">'+providerName(coachMode)+'</strong><p id="g8-coach-notice" class="g8-help" role="status">'+E(coachNotice||providerInfo())+'</p><button type="button" class="g8-button text" data-act="gnani-activate" data-gnani-activate hidden>Activate free private coach</button></div>';}
  let draftCache={},activeDraft=null,draftTimer=null,draftWrites=Promise.resolve(),returnSheet=null;
  function draftFields(f) {
    const fd=new FormData(f),value=name=>f.elements[name]?f.elements[name].value:"",checked=name=>!!(f.elements[name]&&f.elements[name].checked),copy=names=>Object.fromEntries(names.map(name=>[name,value(name)]));
    if(f.id==="g8-routine"){const prior=routine(value("id"));return {...copy(["id","name","activity","photo_context","mode","goal","reason"]),flexible:checked("flexible"),timezone:(prior||{}).timezone||Intl.DateTimeFormat().resolvedOptions().timeZone||"Asia/Kolkata",slots:prior?prior.slots:readSlots(fd),reminders:checked("reminders"),reminder_offset_minutes:value("reminder_offset_minutes"),reminder_follow_up:checked("reminder_follow_up"),weekly_target:value("weekly_target"),smaller_option:{enabled:checked("smaller_enabled"),minutes:value("smaller_minutes"),activity:((prior||{}).smaller_option||{}).activity||value("activity")}};}
    if(f.id==="g8-schedule")return {...copy(["routine_id","session_id","scope","effective_date","timezone","timezone_policy","reason"]),opens_at:value("effective_date")+"T"+value("single_start"),closes_at:value("effective_date")+"T"+value("single_end"),slots:readSlots(fd)};
    if(f.id==="g8-agreement")return {...copy(["id","name","recipient_name","recipient_phone","upi_id","allowed_misses","amount_rupees","period","allowance_mode","notification_mode","digest_time","digest_day"]),auto_digest:checked("auto_digest"),routine_ids:fd.getAll("routine_ids")};
    if(f.id==="g8-rest")return {routine_ids:[value("routine_id")],sessions:value("sessions"),until_date:value("until_date")};
    if(f.id==="g8-describe")return {text:value("text")};
    if(f.id==="g8-personal-note")return {session_id:value("session_id"),note:value("note")};
    return {...copy(["session_id","reason"])};
  }
  function applyDraft(f,fields) {
    for(const [name,value] of Object.entries(fields||{})){const control=f.elements[name];if(!control||Array.isArray(value)||value&&typeof value==="object")continue;if(control.type==="checkbox")control.checked=value===true;else control.value=value==null?"":String(value);}
    if(Array.isArray(fields.slots)&&f.querySelector(".g8-slot-editor"))f.querySelector(".g8-slot-editor").outerHTML=slotsForm(fields.slots);
    if(f.id==="g8-routine"&&fields.smaller_option){f.elements.smaller_enabled.checked=fields.smaller_option.enabled===true;f.elements.smaller_minutes.value=fields.smaller_option.minutes||10;}
    if(f.id==="g8-schedule"){for(const [field,source] of [["single_start","opens_at"],["single_end","closes_at"]])if(fields[source]&&fields[source].includes("T"))f.elements[field].value=fields[source].split("T")[1].slice(0,5);}
    if(f.id==="g8-rest"&&fields.routine_ids)f.elements.routine_id.value=fields.routine_ids[0]||"";
    if(f.id==="g8-agreement"&&Array.isArray(fields.routine_ids))f.querySelectorAll('[name="routine_ids"]').forEach(n=>n.checked=fields.routine_ids.includes(n.value));
    if(f.id==="g8-routine"){if(f.elements.id.value){for(const name of ["activity","mode","flexible","photo_context"])f.elements[name].disabled=true;f.querySelectorAll(".g8-slot-editor input,.g8-slot-editor select,.g8-slot-editor button").forEach(n=>n.disabled=true);}routineVisibility(f);}
    if(f.id==="g8-schedule")scheduleVisibility(f);
    if(f.id==="g8-agreement")agreementVisibility(f);
  }
  function attachDraft(f,draftKey) {
    if(!f)return;
    activeDraft={form:f,key:draftKey,baseline:JSON.stringify(draftFields(f))};f.dataset.draftKey=draftKey;
    const status=document.createElement("p");status.className="g8-help";status.dataset.draftStatus="true";status.setAttribute("role","status");f.appendChild(status);
    const saved=draftCache[draftKey];if(saved){applyDraft(f,saved.fields||{});status.textContent="Restored your private draft on this phone. Review before saving.";}
  }
  function saveDraft(draft=activeDraft) {
    clearTimeout(draftTimer);
    if(!draft||!draft.form)return draftWrites;
    const fields=draftFields(draft.form);if(JSON.stringify(fields)===draft.baseline)return draftWrites;
    draftCache[draft.key]={fields};
    draftWrites=draftWrites.catch(()=>{}).then(async()=>{try{await api("/v8/drafts",{key:draft.key,fields});const status=draft.form.querySelector("[data-draft-status]");if(status)status.textContent="Draft saved privately on this phone.";}catch(e){const status=draft.form.querySelector("[data-draft-status]");if(status)status.textContent="Draft could not be saved. Keep this form open or try again.";throw e;}});
    return draftWrites;
  }
  function clearDraft(draftKey) {
    clearTimeout(draftTimer);if(activeDraft&&activeDraft.key===draftKey)activeDraft=null;
    delete draftCache[draftKey];
    draftWrites=draftWrites.catch(()=>{}).then(()=>api("/v8/drafts",{key:draftKey},"DELETE"));
    return draftWrites;
  }
  function saveCoachInput(value=coachInputDraft,selected=context) {
    const text=String(value||"").slice(0,1000);if(!text.trim())return draftWrites;
    const fields={text,session_id:selected||""};draftCache.coach={fields};
    draftWrites=draftWrites.catch(()=>{}).then(()=>api("/v8/drafts",{key:"coach",fields}));return draftWrites;
  }
  function refreshCoachDraftBanner() {
    const box=$("#g8-unsent-draft");if(!box)return;
    const saved=draftCache.coach;box.innerHTML=saved&&saved.fields&&saved.fields.text?'<p class="g8-help">An unsent private question is saved on this phone. Restore it for review or discard it.</p>'+button("Restore question","coach-draft-restore",null,"text")+button("Discard saved question","coach-draft-discard",null,"text"):"";
  }
  function restoreSheet() {
    if(!returnSheet){close();return;}
    const saved=returnSheet;returnSheet=null;$("#g8-layer").replaceChildren(saved.node);activeDraft=saved.draft;document.body.classList.add("g8-modal");const focus=saved.focus;if(focus&&document.contains(focus))focus.focus();
  }
  function requestClose() {
    if(returnSheet){restoreSheet();return;}
    if(activeDraft&&JSON.stringify(draftFields(activeDraft.form))!==activeDraft.baseline){
      const saved={node:$("#g8-layer").firstElementChild,draft:activeDraft,focus:document.activeElement};
      saveDraft().catch(()=>{});activeDraft=null;
      open("Keep this draft?",'<p>Your unfinished changes have not changed the plan. You can keep an encrypted draft on this phone or discard it.</p>'+button("Continue editing","continue-edit",null,"primary")+button("Save draft and close","keep-draft",saved.draft.key,"outline")+button("Discard draft","discard-draft",saved.draft.key,"text"));
      returnSheet=saved;return;
    }
    close();
  }
  function open(title,html,cls) {
    if(coachOpen&&$("#g8-chat-input")){coachInputDraft=$("#g8-chat-input").value;saveCoachInput().catch(()=>{});dismissCheckin();cancelCoach();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});resetVoicePose();voiceState="Ready";}
    if(speechTarget==="describe"){native("speech_cancel").catch(()=>{});speechTarget="coach";descriptionListening=false;}
    if(activeDraft){saveDraft().catch(()=>{});activeDraft=null;}returnSheet=null;
    returnFocus=document.activeElement; coachOpen=false;
    $("#g8-layer").innerHTML='<div class="g8-overlay"><section class="g8-sheet '+(cls||"")+'" role="dialog" aria-modal="true" aria-label="'+E(title)+'"><div class="g8-sheet-top"><h2>'+E(title)+'</h2><button class="g8-close" data-act="close" aria-label="Close">'+icon("close")+'</button></div><div class="g8-sheet-content">'+html+'</div><p id="g8-sheet-error" class="g8-error" role="alert"></p></section></div>';
    document.body.classList.add("g8-modal"); $("#g8-layer .g8-close").focus();
    const opened=$("#g8-layer .g8-sheet");Promise.resolve().then(()=>{if($("#g8-layer .g8-sheet")!==opened||activeDraft)return;const f=opened.querySelector("form");if(!f)return;const type=({"g8-recovery":"recovery","g8-rest":"rest","g8-describe":"describe","g8-agreement":"agreement"})[f.id];if(type){const id=f.elements.id?f.elements.id.value:f.elements.session_id?f.elements.session_id.value:"";attachDraft(f,type+(id?":"+id:""));}});
  }
  function close() {dismissCheckin();if(coachOpen&&$("#g8-chat-input")){coachInputDraft=$("#g8-chat-input").value;saveCoachInput().catch(()=>{});}if(coachVisibilityObserver)coachVisibilityObserver.disconnect();if(activeDraft){saveDraft().catch(()=>{});activeDraft=null;}returnSheet=null;if(speechTarget==="describe"){native("speech_cancel").catch(()=>{});speechTarget="coach";descriptionListening=false;}if(coachOpen){cancelCoach();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});}resetVoicePose();voiceState="Ready";coachOpen=false;$("#g8-layer").innerHTML="";document.body.classList.remove("g8-modal");if(returnFocus&&document.contains(returnFocus))returnFocus.focus(); }
  function detail(s) {
    context=s.id;const r=routine(s.routine_id)||{};
    open(s.name||r.name||"Session",'<p>'+E(dateText(sd(s)))+'</p>'+sessionCard(s)+sessionMeta(s,r)+(s.state==="awaiting_response"?'<p class="g8-help">Please respond by '+E(dateText(localDay(s.response_deadline,r.timezone)))+' at '+tm(s.response_deadline,r.timezone)+'.</p>':s.state==="unverified"&&s.review_until?'<p class="g8-help">Review stays open until '+E(dateText(localDay(s.review_until,r.timezone)))+' at '+tm(s.review_until,r.timezone)+'.</p>':"")+((s.history||[]).length?'<h3>Changes</h3>'+s.history.map(h=>'<p class="g8-help">'+E(h.description||(h.action||h.type||"Session changed").replace(/_/g," "))+'</p>').join(""):"")+(s.completion_source?'<p class="g8-help">Recorded as '+E(completionLabel(s.completion_source))+'.</p>':"")+(s.mode==="personal"?'<p class="g8-help">'+E(s.note||"You can add a private note to this activity.")+'</p>'+button("Edit private note","personal-note",s.id,"text")+(s.state==="completed"&&["self_reported","personal_photo_context"].includes(s.completion_source)?button("Undo accidental completion","undo",s.id,"outline"):"")+(!r.archived&&sd(s)===localDay(new Date(),r.timezone)&&["gym","home","walk","run"].includes(r.photo_context||r.activity)?button("Optional current-day photo context","personal-photo-session",s.id,"outline"):""):"")+(["missed","skipped","unverified","awaiting_response"].includes(s.state)?button("Correct or review this outcome","correct-outcome",s.id,"outline"):""));
  }
  function completionLabel(source){return ({self_reported:"personal self-report",personal_photo_context:"optional personal photo context",photo_context:"photo context check",friend_confirmed:"friend attestation",imported:"imported history"})[source]||source;}
  function sessionMeta(s,r) {
    const verdict=value=>({context_match:"context matched",uncertain:"unable to assess",retry:"retry needed"})[value]||"not recorded";
    let html=s.original_opens_at&&s.original_opens_at!==s.opens_at?'<p class="g8-help">Originally '+E(dateText(localDay(s.original_opens_at,r.timezone)))+' at '+E(tm(s.original_opens_at,r.timezone))+'. Moving keeps its original accountability period.</p>':"";
    if(s.mode==="pledged"&&s.verification==="photo"){const evidence=s.evidence||{};html+='<p class="g8-help">Photo context: start '+E(verdict((evidence.start||{}).status))+'; end '+E(verdict((evidence.end||{}).status))+'. These checks do not prove effort, identity or a whole workout.</p>';}
    if(s.optional_photo)html+='<p class="g8-help">Optional personal photo: '+E(verdict(s.optional_photo.status))+'. Your original personal completion is unchanged.</p>';
    if(s.completion_source==="imported")html+='<p class="g8-help">Restored descriptive history'+(s.original_completion_source?' · originally '+E(completionLabel(s.original_completion_source)):'')+'. Imported evidence summaries are historical and cannot authorize a fresh camera check or friend message.</p>';
    if(s.state==="rest")html+=button("Extend protected rest","rest",r.id,"outline")+button("Resume this routine","resume-rest",r.id,"text");
    if(s.comeback_of)html+='<p class="g8-help">Comeback attempt using fresh agreed evidence. The original miss and amount remain recorded separately.</p>'+button("View the original session","session",s.comeback_of,"text");
    if(eligibleComeback(s))html+='<p class="g8-help">Returning later can be recorded as a comeback. It does not erase this missed obligation.</p>'+button((draftCache.comeback||{}).fields?"Retry comeback setup":"Record a verified comeback","comeback",s.id,"outline");
    return html;
  }
  function attestationStatus(s) {
    if(!s)return;
    const records=(S().outbox||[]).filter(m=>m.kind==="attestation"&&m.session_id===s.id),latest=records.slice(-1)[0],r=routine(s.routine_id)||{};
    open("Friend confirmation",'<p>'+E(s.name||r.name)+' · '+E(dateText(sd(s)))+'</p><p>This session uses your pre-agreed friend confirmation method. No photo is needed. Completion waits for the matching DONE reply from that friend.</p><p class="g8-help">'+(latest?'Latest request: '+E(latest.status)+'.':'No confirmation request is recorded yet.')+(s.review_until?' Reply window ends '+E(dateText(localDay(s.review_until,r.timezone)))+' at '+E(tm(s.review_until,r.timezone))+'.':'')+'</p>'+button("Review friend messages","messages",null,"primary")+button(latest?"Prepare a new confirmation request":"Prepare confirmation request","attestation",s.id,"outline")+'<p class="g8-help">A new request replaces the old reply code. Preparing does not mean the SIM has sent it. No reply is not completion and does not automatically become a financial miss.</p>');
  }
  function correctionForm(s) {
    if(!s)return;
    open("Review this outcome",'<p>'+E(s.name||((routine(s.routine_id)||{}).name))+' · '+E(dateText(sd(s)))+'</p><p>A correction changes this outcome to Unverified for review. It does not invent completion. Related unsent amounts are recalculated; a sent SMS cannot be recalled.</p><form id="g8-correction"><input type="hidden" name="session_id" value="'+E(s.id)+'"><label>Private explanation <span class="g8-muted">(optional)</span><textarea name="reason" maxlength="300">'+E(s.reason||"")+'</textarea></label><p class="g8-error" role="alert"></p><button class="g8-button primary">Review correction</button></form>');
    attachDraft($("#g8-correction"),"recovery:"+s.id);
  }
  function personalNote(s) {
    open("A private activity note",'<form id="g8-personal-note"><input type="hidden" name="session_id" value="'+E(s.id)+'"><label>Note <span class="g8-muted">(optional)</span><textarea name="note" maxlength="300">'+E(s.note||"")+'</textarea></label><p class="g8-help">Saving a note keeps the activity date, completion and source unchanged.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Save note</button></form>');
    attachDraft($("#g8-personal-note"),"recovery:"+s.id+":note");
  }
  async function optionalPersonalPhoto(r,s) {
    const prepared=await api("/v8/photo-session",{routine_id:r.id,...(s?{session_id:s.id}:{})});
    const result=await native("camera_assess",{window_id:prepared.photo_session_id,activity:r.photo_context||r.activity,phase:"end"});
    await api("/v8/state");close();render();notice(result.status==="cancelled"?"Photo check cancelled. Your existing personal log is unchanged.":["uncertain","retry"].includes(result.status)?"The optional photo was inconclusive. Quick Done remains available.":"Optional photo context recorded. It does not verify a pledged session.");
  }
  function routineForm(id,draft) {
    const r=draft||routine(id)||{name:"",activity:"gym",mode:"personal",flexible:false,slots:[{day:0,start:"17:00",end:"18:00"},{day:2,start:"17:00",end:"18:00"},{day:4,start:"17:00",end:"18:00"}]};
    pendingRoutine=r;
    open(id?"Edit activity":"Make room for movement",'<form id="g8-routine"><input type="hidden" name="id" value="'+E(id||"")+'"><label>Activity name<input name="name" required maxlength="80" value="'+E(r.name)+'" placeholder="Evening gym"></label><label>Activity<select name="activity">'+Object.keys(names).map(k=>'<option value="'+k+'" '+(r.activity===k?"selected":"")+'>'+names[k]+'</option>').join("")+'</select></label><label>How should this fit your week?<select name="mode"><option value="personal" '+(r.mode==="personal"?"selected":"")+'>Personal · Quick Done</option><option value="pledged" '+(r.mode==="pledged"?"selected":"")+'>Pledged · evidence required</option></select></label>'+check("flexible","Flexible, without a scheduled deadline",r.flexible)+'<p class="g8-help">Flexible activities are personal. A pledge needs a concrete schedule and your friend’s acceptance.</p><label>Your goal<input name="goal" maxlength="120" value="'+E(r.goal||"")+'" placeholder="Make time to move three days a week"></label><label>Why it matters to you <span class="g8-muted">(optional)</span><textarea name="reason" maxlength="1000">'+E(r.reason||"")+'</textarea></label><label>For pledged check-ins<select name="verification"><option value="photo">Fresh start and end photos</option><option value="friend" '+(r.verification==="friend"?"selected":"")+'>Gym bans photos · agreed friend confirmation</option></select></label><p class="g8-help">The friend confirmation method needs to be included in the agreement. A missing reply is not verification.</p><h3>Repeating week</h3>'+slotsForm(r.slots||[])+'<label>Smaller personal option in minutes<input name="smaller_minutes" type="number" min="1" max="240" value="'+E(r.smaller_option&&r.smaller_option.minutes||10)+'"></label>'+check("smaller_enabled","Offer a smaller personal activity on a difficult day",r.smaller_option&&r.smaller_option.enabled)+'<p class="g8-help">A smaller personal activity never silently satisfies a different pledged session.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Review activity</button></form>');
    const f=$("#g8-routine");
    const contextField=document.createElement("div");contextField.dataset.photoContext="true";contextField.innerHTML='<label>Photo context for this activity<select name="photo_context">'+["gym","home","walk","run"].map(value=>'<option value="'+value+'" '+((r.photo_context||r.activity)===value?"selected":"")+'>'+E(names[value])+'</option>').join("")+'</select></label><p class="g8-help">Choose the setting your custom activity can meaningfully show. A context check cannot prove effort or identity.</p>';f.elements.verification.closest("label").after(contextField);
    const targetField=document.createElement("div");targetField.dataset.personalTarget="true";targetField.innerHTML='<label>Personal activities per week <span class="g8-muted">(optional)</span><input name="weekly_target" type="number" min="1" max="21" value="'+E(r.weekly_target||"")+'"></label><p class="g8-help">A flexible target is encouragement, without a deadline or money penalty.</p>';f.elements.goal.closest("label").after(targetField);
    const reminder=document.createElement("div");reminder.innerHTML=check("reminders","Remind me about scheduled sessions",r.reminders!==false);f.insertBefore(reminder,f.querySelector(".g8-error"));
    reminder.insertAdjacentHTML("beforeend",'<label>First reminder<select name="reminder_offset_minutes">'+[[0,"At session start"],[10,"10 minutes before"],[30,"30 minutes before"]].map(([value,label])=>'<option value="'+value+'" '+(Number(r.reminder_offset_minutes||0)===value?"selected":"")+'>'+label+'</option>').join("")+'</select></label>'+check("reminder_follow_up","One follow-up after the planned window, if a response is still needed",r.reminder_follow_up===true)+'<p class="g8-help">Quiet hours and phone settings still apply. Flexible activities have no scheduled reminders.</p>');
    if(id){
      for(const name of ["activity","mode","flexible"])f.elements[name].disabled=true;
      f.querySelectorAll(".g8-slot-editor input,.g8-slot-editor select,.g8-slot-editor button").forEach(n=>n.disabled=true);
      const guidance=document.createElement("div");guidance.innerHTML='<p class="g8-help">Use the schedule editor to change days and times. A different activity or pledge type starts as a new routine. Changes to friend verification apply prospectively and require fresh acceptance.</p>'+(!r.flexible?button("Edit schedule","schedule",id,"outline"):"");f.insertBefore(guidance,f.firstChild);
      f.elements.photo_context.disabled=true;
    }
    if(!id&&!routines().some(item=>!item.archived)){
      const intro=document.createElement("p");intro.className="g8-help";intro.textContent="First, choose one activity and when it can fit. Everything below Optional can wait.";f.insertBefore(intro,f.firstChild);
      const optional=document.createElement("details");optional.className="g8-onboarding-options";optional.innerHTML="<summary>Optional goal, friend pledge and reminders</summary><p class=\"g8-help\">Personal tracking works on its own. No SMS, microphone or camera permission is needed to save this routine.</p>";
      if(r.mode==="pledged")optional.open=true;
      for(const name of ["mode","goal","reason","verification","smaller_minutes","smaller_enabled"]){const label=f.elements[name]&&f.elements[name].closest("label");if(label)optional.appendChild(label);}
      optional.appendChild(contextField);optional.appendChild(targetField);optional.appendChild(reminder);
      Array.from(f.children).filter(n=>n.tagName==="P"&&(/friend confirmation method|smaller personal activity/.test(n.textContent))).forEach(n=>optional.appendChild(n));
      f.insertBefore(optional,f.querySelector(".g8-error"));if(r.reminders===undefined)f.elements.reminders.checked=false;
    }
    routineVisibility(f);attachDraft(f,"routine"+(id?":"+id:""));
  }
  function routineVisibility(f){const custom=f.elements.activity.value==="custom",personal=f.elements.mode.value==="personal";f.querySelector("[data-photo-context]").hidden=!custom;f.querySelector("[data-personal-target]").hidden=!personal;f.elements.weekly_target.disabled=!personal;f.querySelector(".g8-slot-editor").hidden=f.elements.flexible.checked;const heading=f.querySelector("h3");if(heading)heading.hidden=f.elements.flexible.checked;}
  let slotSerial=0;
  function extraSlot(sl) {
    const token="extra"+(++slotSerial);
    return '<div class="g8-extra-slot"><input type="hidden" name="extra_slot" value="'+token+'"><input type="hidden" name="extra_id_'+token+'" value="'+E(sl.id||"")+'"><div class="g8-row"><label>Day<select name="extra_day_'+token+'" aria-label="Additional session day">'+days.map((d,i)=>'<option value="'+i+'" '+(Number(sl.day)===i?"selected":"")+'>'+d+'</option>').join("")+'</select></label>'+button("Remove","remove-slot",token,"text")+'</div><div class="g8-fields"><label>Start<input type="time" name="extra_start_'+token+'" value="'+E(sl.start||"19:00")+'" required></label><label>End<input type="time" name="extra_end_'+token+'" value="'+E(sl.end||"20:00")+'" required></label></div></div>';
  }
  function slotsForm(slots) {
    const used=new Set(),primary=days.map((d,i)=>{const sl=slots.find(x=>Number(x.day)===i)||{start:"17:00",end:"18:00"};if(sl.id||slots.includes(sl))used.add(sl);return '<div class="g8-slot-edit"><input type="hidden" name="slot_id_'+i+'" value="'+E(sl.id||"")+'"><label class="g8-check"><input type="checkbox" name="day" value="'+i+'" '+(slots.some(x=>Number(x.day)===i)?"checked":"")+'><span>'+d+'</span></label><input type="time" name="start_'+i+'" value="'+E(sl.start)+'" aria-label="'+d+' start"><input type="time" name="end_'+i+'" value="'+E(sl.end)+'" aria-label="'+d+' end"></div>';}).join("");
    return '<div class="g8-slot-editor">'+primary+'<div class="g8-extra-slots">'+slots.filter(sl=>!used.has(sl)).map(extraSlot).join("")+'</div>'+button("Add another weekly session","add-slot",null,"outline")+'</div>';
  }
  function readSlots(fd) {
    const primary=fd.getAll("day").map(d=>({...fd.get("slot_id_"+d)?{id:fd.get("slot_id_"+d)}:{},day:Number(d),start:fd.get("start_"+d),end:fd.get("end_"+d)}));
    return primary.concat(fd.getAll("extra_slot").map(token=>({...fd.get("extra_id_"+token)?{id:fd.get("extra_id_"+token)}:{},day:Number(fd.get("extra_day_"+token)),start:fd.get("extra_start_"+token),end:fd.get("extra_end_"+token)})));
  }
  function scheduleForm(id,sid,nextWeek=false,reason="") {
    const r=routine(id);if(!r)return;
    const s=session(sid),next=fromKey(localDay(new Date(),r.timezone));next.setDate(next.getDate()+7-((next.getDay()+6)%7));const accepted=agreements().find(g=>g.recipient_status==="accepted"&&(g.routine_ids||[]).includes(id));if(nextWeek&&accepted&&accepted.period==="monthly"){const boundary=new Date(new Date().getFullYear(),new Date().getMonth()+1,1);if(next<boundary)next.setTime(boundary.getTime());}const date=s?sd(s):nextWeek?key(next):key(new Date(Date.now()+86400000));
    open(s?"Change this session":"Edit schedule",'<form id="g8-schedule"><input type="hidden" name="routine_id" value="'+E(id)+'"><input type="hidden" name="session_id" value="'+E(sid||"")+'"><label>Change<select name="scope"><option value="'+(s?"single":"future")+'">'+(s?"Only this session":"Future sessions from this date")+'</option><option value="weekly">Repeating weekly schedule</option></select></label><label>Date to apply from<input type="date" name="effective_date" value="'+date+'" required></label><div class="g8-fields"><label>Single session start<input name="single_start" type="time" value="'+(s?tm24(s.opens_at,r.timezone):"17:00")+'"></label><label>Single session end<input name="single_end" type="time" value="'+(s?tm24(s.closes_at,r.timezone):"18:00")+'"></label></div><h3>Repeating week</h3>'+slotsForm(r.slots||[])+'<p class="g8-help">Completed history and existing misses stay. Changes to accepted pledge terms require a separate review.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Preview changes</button></form>');
    const f=$("#g8-schedule"),help=document.createElement("p");help.className="g8-help";help.textContent="Times follow "+r.timezone+". An end earlier than the start finishes on the following day.";f.insertBefore(help,f.querySelector(".g8-error"));
    const reasonField=document.createElement("div");reasonField.dataset.singleReason="true";reasonField.innerHTML='<label>Private reason <span class="g8-muted">(optional)</span><textarea name="reason" maxlength="300">'+E(reason)+'</textarea></label>';f.insertBefore(reasonField,f.querySelector(".g8-error"));
    const zone=document.createElement("div");zone.dataset.timezoneChoice="true";zone.innerHTML='<label>Schedule timezone<input name="timezone" value="'+E(r.timezone)+'" maxlength="80" placeholder="Asia/Kolkata"></label><label>When the timezone changes<select name="timezone_policy"><option value="keep_local">Keep the same local clock times</option><option value="keep_absolute">Keep the same actual moments</option></select></label><p class="g8-help">Review the resulting dates and times before saving. Past outcomes and accepted accountability periods stay intact.</p>';f.insertBefore(zone,f.querySelector(".g8-error"));
    attachDraft(f,"schedule:"+id+(sid?":"+sid:""));scheduleVisibility(f);
  }
  function scheduleVisibility(f){const single=f.elements.scope.value==="single";f.querySelector(".g8-fields").hidden=!single;f.querySelector(".g8-slot-editor").hidden=single;f.querySelector("h3").hidden=single;if(f.querySelector("[data-timezone-choice]"))f.querySelector("[data-timezone-choice]").hidden=single;if(f.querySelector("[data-single-reason]"))f.querySelector("[data-single-reason]").hidden=!single;}
  function tm24(t,z) { return new Intl.DateTimeFormat("en-GB",{timeZone:z||undefined,hour:"2-digit",minute:"2-digit",hour12:false}).format(new Date(t)); }
  function schedulePreviewText(preview,draft) {
    const r=routine(draft.routine_id)||{},zone=preview.timezone||r.timezone,format=value=>value?dateText(localDay(value,zone))+" at "+tm(value,zone):"";
    const lines=[preview.summary||"Review these future schedule changes.","Effective "+dateText(draft.effective_date)+". Times shown in "+zone+"."];
    for(const item of preview.moved||[])lines.push("Move "+format(item.from)+" → "+format(item.to||item.opens_at));
    for(const item of preview.added||[])lines.push("Add "+(item.name||r.name)+" · "+format(item.opens_at||item.to));
    for(const item of preview.removed||[])lines.push("Remove "+format(item.opens_at||item.from));
    if(draft.scope!=="single")lines.push(draft.slots.length+" planned sessions in the repeating week.");
    lines.push("Completed history stays intact. Reminders follow the updated plan. Accepted pledge changes still need fresh friend acceptance.");
    return lines.join("\n");
  }
  function recover(s) {context=s.id; const r=routine(s.routine_id)||{}; open("What got in the way?",'<p>'+E(s.name||(routine(s.routine_id)||{}).name)+' · '+E(dateText(sd(s)))+'</p><p>Your explanation stays private.</p><form id="g8-recovery"><input type="hidden" name="session_id" value="'+E(s.id)+'"><label>A reason <span class="g8-muted">(optional)</span><select name="reason"><option value="">Prefer not to say</option><option>Work or study</option><option>Travel</option><option>The time did not fit</option><option>Forgot</option><option>Other</option></select></label>'+button("Move this session","move",s.id,"primary")+button("I’m unwell or feeling low","rest",s.routine_id,"outline")+button("Talk it through","coach",s.id,"outline")+(r.smaller_option&&r.smaller_option.enabled?button("Plan a "+r.smaller_option.minutes+" minute personal option","smaller",s.routine_id,"outline"):"")+(s.state==="awaiting_response"?'<p class="g8-help">Please respond by '+E(dateText(localDay(s.response_deadline,r.timezone)))+' at '+tm(s.response_deadline,r.timezone)+'.</p>':"")+'<p class="g8-help">Skipping follows your agreed allowance. A related message has a five-minute review period before it can send.</p><button type="submit" class="g8-button outline">Review skipping this session</button></form>'); }
  function restForm(id) { open("Make room for rest",'<form id="g8-rest">'+(id?'<input type="hidden" name="routine_id" value="'+E(id)+'">':'<label>Routine<select name="routine_id">'+routines().filter(r=>!r.archived).map(r=>'<option value="'+E(r.id)+'">'+E(r.name)+'</option>').join("")+'</select></label>')+'<label>Protect<select name="sessions"><option value="1">Next session</option><option value="2" selected>Next two sessions</option><option value="3">Next three sessions</option></select></label><label>Or through a date<input name="until_date" type="date"></label><p>These sessions will not count against your allowance or trigger related friend alerts. Your health explanation stays private.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Confirm protected rest</button></form>'+button("Resume this routine","resume-rest",id,"text")); }
  function agreementForm(id) {
    const g=agreement(id);if(g){agreementDetail(g);return;}
    open("A little accountability",'<form id="g8-agreement"><label>Agreement name<input name="name" required maxlength="60" placeholder="My gym commitment"></label><fieldset><legend>Include these scheduled routines</legend>'+routines().filter(r=>!r.archived&&!r.flexible&&r.mode==="pledged").map(r=>check("routine_ids",E(r.name),false).replace('name="routine_ids"','name="routine_ids" value="'+E(r.id)+'"')).join("")+'</fieldset><label>Allowance arrangement<select name="allowance_mode"><option value="shared">Shared across selected routines</option><option value="separate">Separate allowance for each routine</option></select></label><div class="g8-fields"><label>Allowed misses<input name="allowed_misses" type="number" min="0" max="30" value="2" required></label><label>₹ per extra miss<input name="amount_rupees" type="number" min="1" max="1000000" value="500" required></label></div><label>Period<select name="period"><option value="weekly">Weekly</option><option value="monthly">Monthly</option></select></label><label>Friend’s name<input name="recipient_name" required maxlength="60"></label><label>Friend’s phone with country code<input name="recipient_phone" type="tel" placeholder="+91…" required></label><label>Friend’s UPI ID <span class="g8-muted">(optional)</span><input name="upi_id" maxlength="120" placeholder="Provided by your friend"></label><label>Message preference<select name="notification_mode"><option value="per_miss">Each extra eligible miss</option><option value="digest">Period summary</option></select></label>'+check("positive_summary","Include an optional positive period summary",false)+'<p class="g8-help">Two allowed misses at ₹500 means the third adds ₹500 and the fourth adds another ₹500. No money is moved by Gritfit. Your friend must accept before alerts become active.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Review agreement</button></form>');
    const f=$("#g8-agreement"),timing=document.createElement("div");timing.dataset.digestTiming="true";timing.innerHTML=check("auto_digest","Automatically prepare a summary after each completed period",false)+'<label>Weekly summary day<select name="digest_day">'+days.map((label,i)=>'<option value="'+i+'">'+label+'</option>').join("")+'</select></label><label>Summary time<input name="digest_time" type="time" value="18:00"></label><p class="g8-help">Summary after each completed period; weekly on your chosen day and time, monthly on the first eligible day at that time. A period must settle first. Old agreements remain manual until new terms are accepted.</p>';f.elements.notification_mode.closest("label").after(timing);agreementVisibility(f);
  }
  function agreementVisibility(f){if(f.querySelector("[data-digest-timing]"))f.querySelector("[data-digest-timing]").hidden=f.elements.notification_mode.value!=="digest";}
  function agreementDetail(g) {
    open(g.name||"Agreement",'<span class="g8-status">'+E(g.recipient_status||g.status)+'</span><p>'+E(g.rule_summary||money(g.amount_rupees)+" per extra miss after "+g.allowed_misses+" allowed "+g.period)+'</p><div class="g8-list-row"><span>Period total</span><strong>'+money(g.period_total)+'</strong></div><p class="g8-help">Friend · '+E(g.recipient_name)+'<br>'+E(g.recipient_phone)+'</p>'+((S().ledger||[]).filter(l=>l.agreement_id===g.id).map(l=>'<div class="g8-list-row"><span>'+E(l.description||l.session_id)+'<small>'+E(l.status||"Recorded")+'</small></span><strong>'+money(l.amount_rupees||l.amount)+'</strong></div>').join("")||'<p class="g8-help">No extra-miss entries recorded.</p>')+button(g.recipient_status==="accepted"?"Prepare a period summary":"Prepare invitation","agreement-action",g.id+"|"+(g.recipient_status==="accepted"?"summary":"invite"),"primary")+button("Set up SIM messaging","sms-setup",null,"outline")+button("Review messages","messages",null,"outline")+button("Review agreement changes","agreement-edit",g.id,"outline")+(g.upi_id?button("Review Settle up","settle",g.id,"outline"):"")+button("Record an external payment","record-payment",g.id,"text")+button("Request mutual closure","agreement-action",g.id+"|close","text")+'<p class="g8-help">The friend can opt out by replying with the agreed STOP command. Reasons, photos, conversation and health details stay private.</p>');
  }
  function messages() {open("Friend messages",(S().outbox||[]).length?(S().outbox||[]).slice().reverse().map(m=>'<article class="g8-message-entry"><span class="g8-status">'+E(m.status)+'</span><p>'+E(m.message||m.body||m.text||"Prepared message")+'</p>'+((m.not_before||m.eligible_at)?'<p class="g8-help">Eligible after '+tm(m.not_before||m.eligible_at)+'.</p>':"")+(!["sent","delivered","cancelled","unknown"].includes(m.status)?button("Cancel this unsent message","cancel-message",m.id,"outline"):"")+'</article>').join(""):'<p>No friend messages have been prepared.</p>');}
  function weeklyPracticalChange(rows) {
    const choices=rows.filter(item=>item.hardest_slot&&!((routine(item.routine_id)||{}).archived));
    choices.sort((a,b)=>b.hardest_slot.misses/b.hardest_slot.sample-a.hardest_slot.misses/a.hardest_slot.sample||b.hardest_slot.misses-a.hardest_slot.misses||a.routine_id.localeCompare(b.routine_id));
    return choices[0]||null;
  }
  function weekly() {
    const rows=(S().weekly_review||{}).routines||[],completed=rows.reduce((n,r)=>n+Number(r.completed||0),0);
    const choice=weeklyPracticalChange(rows),slot=choice&&choice.hardest_slot,time=slot?wallTime(slot.start):null;
    const suggestion=choice?'<section class="g8-plan-checkin"><h3>One time to consider</h3><p>'+E(choice.name)+' · '+E(days[slot.day])+' at '+E(time)+' had '+E(slot.misses)+' actual misses across '+E(slot.sample)+' settled sessions in the last '+E(slot.window_weeks||8)+' weeks. Does that time still fit your week?</p>'+button("Review this time","hardest-editor",choice.routine_id,"outline")+'<p class="g8-help">This opens an editable preview. Your routine and target stay unchanged until you confirm.</p></section>':'<p class="g8-help">There is not enough settled timing history to suggest a change. Keep what works and tell the coach if a time feels difficult.</p>';
    open("A week to learn from",'<p>'+E(completed?completed+" activities kept this week. Every return counts, including the ones after a difficult day.":"A difficult week is still useful information. Your next return matters more than a perfect record.")+'</p><div class="g8-list-row"><span>Kept this week</span><strong>'+E(completed)+'</strong></div>'+rows.map(item=>{const r=routine(item.routine_id)||{},target=item.target!=null?'<p>'+E(item.completed)+' of '+E(item.target)+' personal activities · '+E(item.remaining)+' remaining this week.</p>':"";return '<article class="g8-week-routine"><h3>'+E(item.name||r.name)+'</h3><p>'+E(item.completed)+' kept · '+E(item.missed)+' missed or skipped · '+E(item.rest)+' protected rest'+(!r.flexible?' · '+E(item.planned)+' planned':'')+'</p>'+target+(item.recovery_days!=null?'<p class="g8-help">Typical completed return: '+E(item.recovery_days)+' days.</p>':'<p class="g8-help">No completed return episode recorded yet.</p>')+(item.awaiting_return?'<p class="g8-help">A return is still open for this routine. A different activity does not close it.</p>':"")+'</article>';}).join("")+suggestion+'<p class="g8-help">Recovery follows the same routine, excluding protected session time. Personal self-reports and pledged outcomes stay separate.</p>'+button("Keep my current plan","keep-week",null,"primary"));
  }
  let coachVisibilityObserver=null;
  function coach(id,full,automatic=false) {
    if(pendingCoach&&id&&pendingCoach.sessionId!==id){cancelCoach();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});voiceState="Ready";}
    if(id)context=id;expanded=!!full;const greeting=!coachOpen;
    if(!coachOpen){open("Your coach",'<div id="g8-coach-stage"></div>'+waveMarkup()+coachStatusMarkup()+'<div id="g8-coach-log" role="log" aria-live="polite"></div><p id="g8-coach-draft" class="g8-coach-draft" aria-label="Draft reply" aria-live="polite" hidden></p><div id="g8-proposal"></div><div id="g8-unsent-draft"></div><p id="g8-transcript" class="g8-help"></p><div class="g8-talk-controls">'+button("Tap to talk","talk",null,"primary")+button("Stop voice","stop-voice",null,"outline")+button("Replay reply","replay",null,"text")+'</div><p id="g8-voice-state" class="g8-help" aria-live="polite">Ready</p><form id="g8-chat"><label class="g8-sr" for="g8-chat-input">Message your coach</label><div class="g8-compose"><input id="g8-chat-input" name="text" required maxlength="1000" placeholder="Or type your message…"><button class="g8-button primary" type="submit">Send</button></div></form><div class="g8-coach-chips">'+["What is next?","Move this session","Change my usual schedule","I feel unwell","I feel low","Explain my agreement"].map(t=>'<button data-act="coach-chip" data-id="'+E(t)+'">'+E(t)+'</button>').join("")+'</div>','g8-coach');coachOpen=true;$("#g8-chat-input").value=coachInputDraft;}
    $("#g8-layer .g8-sheet").classList.toggle("expanded",expanded);
    $("#g8-coach-stage").innerHTML='<div class="g8-row">'+mascot("medium")+'<div><h3>'+E((P().coach_character||"bumi").replace(/^./,c=>c.toUpperCase()))+'</h3><p class="g8-help">'+(session(context)?E((routine(session(context).routine_id)||{}).name)+" · "+E(labels[session(context).state]):"Here to help you make the next step fit.")+'</p>'+button(expanded?"Quick panel":"Expand conversation","coach-expand",null,"text")+'</div></div>';
    if(greeting&&!reducedMotion()&&!document.hidden)$("#g8-coach-stage .g8-mascot").classList.add("g8-greeting");
    if(coachVisibilityObserver)coachVisibilityObserver.disconnect();if(window.IntersectionObserver){coachVisibilityObserver=new window.IntersectionObserver(entries=>entries.forEach(entry=>entry.target.classList.toggle("g8-coach-hidden",!entry.isIntersecting)),{threshold:.05});coachVisibilityObserver.observe($("#g8-coach-stage"));}
    updateConversation();updateProviderStatus();if(greeting)refreshGnaniStatus().then(()=>{if(!automatic&&coachOpen&&!document.hidden&&gnani.managed_available&&!gnani.configured&&!gnani.blocked_reason&&!managedActivationOffered)activatePrivateCoach();});
    refreshCoachDraftBanner();
  }
  function updateConversation() {
    if(!coachOpen)return;
    const log=$("#g8-coach-log"),items=(S().conversation||{}).messages||[];
    const stick=log.scrollHeight-log.scrollTop-log.clientHeight<55;
    const retained=new Map(items.map((item,i)=>[item.id||String(i),item]));
    const existing=new Set();
    for(const node of Array.from(log.children)){
      const mid=node.dataset.mid;
      if(mid===undefined)continue;
      const message=retained.get(mid);
      if(!message){node.remove();continue;}
      if(message.private_insight?.kind!=="screen_usage")node.querySelector(".g8-private-insight")?.remove();
      existing.add(mid);
    }
    items.forEach((m,i)=>{const mid=m.id||String(i);if(existing.has(mid))return;const node=document.createElement("div");node.className="g8-bubble "+(m.role==="user"?"mine":"");node.dataset.mid=mid;node.textContent=m.text||m.body||"";if(m.role!=="user"){const provider=document.createElement("span");provider.className="g8-bubble-provider";provider.textContent=providerName(m.provider);node.appendChild(provider);if(m.private_insight&&m.private_insight.kind==="screen_usage"){const insight=m.private_insight,card=document.createElement("aside");card.className="g8-private-insight";card.setAttribute("aria-label","Private timing reflection");const title=document.createElement("strong");title.textContent="Private timing context";card.appendChild(title);const description=document.createElement("p");description.textContent=(insight.state==="available"?String(insight.minutes)+" minutes in selected apps during this "+String(insight.window_minutes)+" minute planned window. ":"")+String(insight.notice||"A complete usage summary is unavailable for this window.");card.appendChild(description);const privacy=document.createElement("small");privacy.textContent="Kept on this phone. This is timing context, not an accusation or a money rule. Summary retention: "+String(insight.retention_days||7)+" days.";card.appendChild(privacy);node.appendChild(card);}}log.appendChild(node);});
    if(stick)log.scrollTop=log.scrollHeight;
    const p=(S().conversation||{}).proposal;
    $("#g8-proposal").innerHTML=p?'<div class="g8-proposal"><strong>Review this change</strong><p>'+E(p.description)+'</p>'+button(p.type==="schedule_editor"?"Open schedule editor":"Confirm this change","coach-confirm",p.id,"primary")+'</div>':"";
    voiceFeedback();
  }
  function voiceFeedback(){if(!coachOpen)return;$("#g8-voice-state").textContent=voiceState;const mic=$('[data-act="talk"]');if(mic){mic.textContent=voiceState==="Listening"?"Stop listening":"Tap to talk";mic.setAttribute("aria-pressed",String(voiceState==="Listening"));}all("#g8-coach-stage .g8-mascot").forEach(n=>{n.dataset.voice=voiceState;n.dataset.pose=coachPose();});}
  function reducedMotion(){return !!P().reduced_motion||window.matchMedia("(prefers-reduced-motion: reduce)").matches;}
  function resetVoicePose(){updateVoiceWave(0);all(".g8-mascot").forEach(n=>{n.style.removeProperty("background-position");n.style.removeProperty("transform");n.removeAttribute("data-audio-level");n.classList.remove("g8-greeting");});}
  function audioPose(value){
    if(!coachOpen||document.hidden||voiceState!=="Speaking"||reducedMotion()||$("#g8-coach-stage").classList.contains("g8-coach-hidden"))return;
    const level=Math.max(0,Math.min(1,Number(value)||0)),frame=level<.08?0:level<.35?1:2,poses=["0% 0%","0% 100%","33.3333% 100%"];
    all("#g8-coach-stage .g8-mascot").forEach(n=>{n.dataset.audioLevel=String(frame);n.style.backgroundPosition=poses[frame];n.style.transform="translateY("+(-level*1.2).toFixed(2)+"px) scale("+(1+level*.012).toFixed(3)+")";});
  }
  app.addEventListener("animationend",e=>{if(e.animationName==="g8-hello")e.target.classList.remove("g8-greeting");if(e.animationName==="g8-page-in")e.target.classList.remove("g8-page-enter");});
  function localSpeechOnly(provider){return !/^(gnani|gnaniai)$/i.test(String(provider||""));}
  async function speak(text,epoch,styleOverride,localOnly=true) {if(!text||P().mute_coach||epoch!==undefined&&(epoch!==coachEpoch||!coachOpen||document.hidden))return;lastSpoken=text;lastSpokenLocalOnly=localOnly!==false;lastSpokenStyle=["warm","energetic"].includes(styleOverride)?styleOverride:P().voice_style||"warm";voiceState="Preparing voice";voiceFeedback();try{const r=await native("speak",{text,voice_gender:P().voice_gender||"female",voice_style:lastSpokenStyle,voice_id:P().voice_id||"",local_only:lastSpokenLocalOnly});if(epoch!==undefined&&epoch!==coachEpoch)return;if(r.gender_guaranteed===false)notice("Playing the available phone voice. Preview other installed choices in You.");}catch(e){if(epoch!==undefined&&(epoch!==coachEpoch||!coachOpen||document.hidden))return;voiceState="Ready";voiceFeedback();notice(e.message,true);}}
  async function chat(text) {
    if(!coachOpen||document.hidden)return;
    recognizedDraft="";if($("#g8-use-transcript"))$("#g8-use-transcript").hidden=true;
    if(pendingCoach)cancelCoach();
    const epoch=++coachEpoch,turn={epoch,token:"coach-"+epoch+"-"+Date.now(),requestId:null,sessionId:context};pendingCoach=turn;clearCoachDraft();coachNotice="";voiceState="Responding";resetVoicePose();voiceFeedback();updateProviderStatus();
    const question=document.createElement("div");question.className="g8-bubble mine";question.dataset.pendingTurn=turn.token;question.textContent=text;$("#g8-coach-log").appendChild(question);$("#g8-coach-log").scrollTop=$("#g8-coach-log").scrollHeight;
    try{
      await saveCoachInput(text,context).catch(()=>{});
      await cancelBarrier;await native("stop_speaking");
      if(pendingCoach!==turn||epoch!==coachEpoch||!coachOpen||document.hidden)return;
      const r=await native("coach_query",{text,session_id:context||undefined,client_turn_id:turn.token});
      if(pendingCoach!==turn||epoch!==coachEpoch||!coachOpen||document.hidden)return;
      const body=responseBody(r);if(!body.state)throw Error("The coach reply did not include your saved conversation.");
      data=body;clearDraft("coach").then(refreshCoachDraftBanner).catch(()=>{});appearance();coachMode=providerName(body.coach_mode)==="GnaniAI"?"gnani":"offline";coachModeKnown=true;coachNotice=typeof body.coach_notice==="string"?body.coach_notice.slice(0,600):coachMode==="offline"&&gnaniEnabled()?"This reply came from Offline coach. GnaniAI did not provide this answer.":"";pendingCoach=null;clearCoachDraft();all("#g8-coach-log [data-pending-turn]").forEach(n=>n.remove());voiceState="Ready";updateConversation();updateProviderStatus();
      const m=((S().conversation||{}).messages||[]).filter(x=>x.role!=="user").slice(-1)[0];if(m)await speak(m.spoken_text||m.text||m.body,epoch,m.voice_style,m.private_speech===true||localSpeechOnly(m.provider));
    }catch(e){if(epoch!==coachEpoch||pendingCoach!==turn||!coachOpen||document.hidden)return;pendingCoach=null;clearCoachDraft();coachMode="offline";coachModeKnown=true;coachNotice=e.message||"GnaniAI could not reply. Offline planning is available; check GnaniAI settings before trying again.";voiceState="Ready";voiceFeedback();updateProviderStatus();notice(coachNotice,true);}
  }
  async function mutate(path,body) {await api(path,body);render();}
  function describePlan() {
    open("Tell us your usual week",'<form id="g8-describe"><p>Say it or type it. You’ll see a draft before anything goes on your calendar.</p><label>Your words<textarea name="text" required maxlength="1500" placeholder="Gym Monday, Wednesday and Friday at half past five. I also walk three times a week."></textarea></label>'+button("Speak my week","describe-talk",null,"outline")+button("Cancel recording","describe-cancel",null,"text")+'<p class="g8-help" data-description-speech role="status">You can check and edit the words before using them.</p><button type="button" class="g8-button text" data-act="describe-use" hidden>Use what I heard</button><p class="g8-error" role="alert"></p><button class="g8-button primary">Make a weekly draft</button>'+link("Choose days myself","weekly-manual")+'</form>');
  }
  function weeklyFields(draft,index) {
    const selectedDays=draft.days||[];
    const options=draft.time_options||[];
    const scheduledHidden=draft.flexible?" hidden":"", flexibleHidden=draft.flexible?"":" hidden";
    return '<fieldset class="g8-week-activity" data-week-activity="'+index+'"><legend>Activity '+(index+1)+'</legend>'+
      '<label>Activity name<input name="name" required maxlength="80" value="'+E(draft.name||"")+'" placeholder="Evening gym"></label>'+
      '<label>Activity type<select name="activity">'+Object.entries(names).map(([id,name])=>'<option value="'+id+'"'+(id===draft.activity?' selected':'')+'>'+E(name)+'</option>').join("")+'</select></label>'+
      '<div data-week-context'+(draft.activity==="custom"?"":" hidden")+'><label>Activity setting<select name="photo_context">'+["home","gym","walk","run"].map(id=>'<option value="'+id+'">'+E(names[id])+'</option>').join("")+'</select></label></div>'+
      check("flexible","Flexible weekly goal",draft.flexible)+
      '<div data-week-goal'+flexibleHidden+'><label>Sessions per week <small>(optional)</small><input type="number" name="weekly_target" min="1" max="21" value="'+E(draft.weekly_target||"")+'"></label><p class="g8-help">Log a session whenever it fits. This goal has no scheduled deadline.</p></div>'+
      '<div data-week-scheduled'+scheduledHidden+'><fieldset class="g8-week-days"><legend>Repeating days</legend><div>'+days.map((name,day)=>'<label><input type="checkbox" name="weekday" value="'+day+'"'+(selectedDays.includes(day)?' checked':'')+'><span>'+name+'</span></label>').join("")+'</div></fieldset>'+
      (options.length>1?'<label>Morning or evening?<select name="time_option"><option value="">Choose the time you meant</option>'+options.map((option,i)=>'<option value="'+i+'" data-start="'+E(option.start)+'" data-end="'+E(option.end||"")+'">'+E(wallTime(option.start))+(option.end?' – '+E(wallTime(option.end)):' '+(option.start<'12:00'?'· Morning':'· Evening'))+'</option>').join("")+'</select></label>':"")+
      '<div class="g8-week-time"><label>Starts<input type="time" name="start" value="'+E(draft.start||"")+'"></label><label>Ends <small>(optional)</small><input type="time" name="end" value="'+E(draft.end||"")+'"></label></div><p class="g8-help">A blank end time uses a one-hour session. Change the end time whenever you need to.</p></div></fieldset>';
  }
  function weeklyReview(result) {
    const drafts=result.drafts||[];
    const questions=result.questions||[];
    if(!drafts.length){
      open("Let’s choose an activity",'<p>'+E(questions[0]||"Add an activity and set its usual days.")+'</p>'+button("Choose days myself","weekly-manual",null,"primary")+link("Edit my words","describe-plan"));
      return;
    }
    const previousWords=result.source_text?'<details class="g8-week-source"><summary>Your words</summary><p>'+E(result.source_text)+'</p></details>':"";
    const unparsed=result.unparsed||[];
    open("Your repeating week",'<form id="g8-week-review"><p>Check the days and times. These activities repeat each week as personal routines.</p>'+previousWords+
      (questions.length?'<details class="g8-week-source"><summary>What needs checking</summary><ul>'+questions.map(question=>'<li>'+E(question)+'</li>').join("")+'</ul></details>':"")+
      '<section class="g8-week-preview" aria-label="Weekly calendar preview" data-week-preview></section>'+drafts.map(weeklyFields).join("")+
      (unparsed.length?'<p class="g8-help">Add any activities that are still missing.</p>'+button("Add an activity","week-review-add",null,"outline"):"")+
      (result.source_text?link("Edit my words","describe-plan"):"")+'<p class="g8-error" role="alert"></p><button class="g8-button primary">Save repeating week</button></form>',"g8-week-review-sheet");
    const form=$("#g8-week-review");
    form.dataset.operationKey=Array.from(crypto.getRandomValues(new Uint32Array(4)),n=>n.toString(16).padStart(8,"0")).join("");
    form.dataset.fromDescription=result.source_text?"true":"false";
    form.querySelectorAll("[data-week-goal],[data-week-scheduled],[data-week-context]").forEach(section=>showWeekSection(section,!section.hidden));
    form.addEventListener("input",()=>displayWeekPreview(form));
    displayWeekPreview(form);
  }
  function showWeekSection(section,show) {
    section.hidden=!show;
    section.querySelectorAll("input,select").forEach(control=>{control.disabled=!show;});
  }
  function weekFieldChanged(input) {
    const card=input.closest("[data-week-activity]");
    if(!card)return;
    if(input.name==="flexible"){
      showWeekSection(card.querySelector("[data-week-goal]"),input.checked);
      showWeekSection(card.querySelector("[data-week-scheduled]"),!input.checked);
    }
    if(input.name==="activity")showWeekSection(card.querySelector("[data-week-context]"),input.value==="custom");
    if(input.name==="time_option"){
      const option=input.options[input.selectedIndex];
      card.querySelector('[name="start"]').value=option.dataset.start||"";
      card.querySelector('[name="end"]').value=option.dataset.end||"";
    }
    displayWeekPreview(card.form);
  }
  function addWeekHour(start) {
    const hour=(Number(start.slice(0,2))+1)%24;
    return String(hour).padStart(2,"0")+start.slice(2);
  }
  function weeklyChoices(form) {
    return Array.from(form.querySelectorAll("[data-week-activity]"),card=>{
      const field=name=>card.querySelector('[name="'+name+'"]');
      const name=field("name").value.trim(), activity=field("activity").value, flexible=field("flexible").checked;
      const start=field("start").value, end=field("end").value||(start?addWeekHour(start):"");
      const selectedDays=Array.from(card.querySelectorAll('[name="weekday"]:checked'),input=>Number(input.value));
      const weeklyTarget=flexible&&field("weekly_target").value?Number(field("weekly_target").value):null;
      return {name,activity,photoContext:activity==="custom"?field("photo_context").value:activity,flexible,selectedDays,start,end,weeklyTarget};
    });
  }
  function displayWeekPreview(form) {
    const choices=weeklyChoices(form);
    const rows=days.map((day,i)=>{
      const matches=choices.filter(choice=>!choice.flexible&&choice.selectedDays.includes(i));
      if(!matches.length)return "";
      return '<div><strong>'+day+'</strong><span>'+matches.map(choice=>E(choice.name||names[choice.activity])+" · "+(choice.start?E(wallTime(choice.start)+"–"+wallTime(choice.end)):"Choose a time")).join("<br>")+'</span></div>';
    }).join("");
    const flexible=choices.filter(choice=>choice.flexible).map(choice=>E(choice.name||names[choice.activity])+(choice.weeklyTarget?' · '+E(choice.weeklyTarget)+' per week':'')).join("<br>");
    form.querySelector("[data-week-preview]").innerHTML='<h3>Weekly calendar</h3>'+(rows||'<p class="g8-help">Choose days to see scheduled activities here.</p>')+(flexible?'<div><strong>Flexible</strong><span>'+flexible+'</span></div>':"");
  }
  function reviewedWeek(form) {
    const timezone=Intl.DateTimeFormat().resolvedOptions().timeZone||"Asia/Kolkata";
    return weeklyChoices(form).map(choice=>{
      const {name,activity,photoContext,flexible,selectedDays,start,end,weeklyTarget}=choice;
      if(!name)throw Error("Enter an activity name.");
      if(!flexible&&!selectedDays.length)throw Error("Choose repeating days for "+name+".");
      if(!flexible&&!start)throw Error("Choose a start time for "+name+".");
      return {name,activity,photo_context:photoContext,mode:"personal",flexible,timezone,reminders:false,weekly_target:weeklyTarget,
        slots:flexible?[]:selectedDays.map(day=>({day,start,end}))};
    });
  }
  function skipDescription(s) {if(s.financial_exempt||s.comeback_of)return "This is a comeback attempt. Skipping it does not add a second penalty. The original miss and amount stay recorded.";const r=routine(s.routine_id)||{},g=agreements().find(g=>g.id===r.agreement_id||g.routine_ids&&g.routine_ids.includes(r.id));if(!g||g.recipient_status!=="accepted")return "This records the session as skipped. There is no accepted financial agreement for this session. Your reason stays private.";const used=Number(g.miss_count||0),allowed=Number(g.allowed_misses||0);return used<allowed?"This uses one allowed miss. You will have "+Math.max(0,allowed-used-1)+" remaining in this period. Your reason stays private.":"This is beyond your allowance and adds "+money(g.amount_rupees)+" under "+g.name+". The period total becomes "+money(Number(g.period_total||0)+Number(g.amount_rupees))+". The related message can be reviewed for five minutes before it is eligible to send.";}
  function editAgreement(id) {const g=agreement(id);agreementForm();const f=$("#g8-agreement");if(!f||!g)return;const hidden=document.createElement("input");hidden.type="hidden";hidden.name="id";hidden.value=id;f.appendChild(hidden);for(const k of ["name","allowance_mode","allowed_misses","amount_rupees","period","recipient_name","recipient_phone","upi_id","notification_mode","digest_time","digest_day"]){if(f.elements[k])f.elements[k].value=g[k]==null?"":g[k];}f.elements.positive_summary.checked=!!g.positive_summary;f.elements.auto_digest.checked=g.auto_digest===true;agreementVisibility(f);Array.from(f.querySelectorAll('[name="routine_ids"]')).forEach(n=>n.checked=(g.routine_ids||[]).includes(n.value));const p=document.createElement("p");p.className="g8-help";p.textContent="Accepted terms change prospectively and need fresh friend acceptance. Historical outcomes remain unchanged.";f.insertBefore(p,f.firstChild);}
  function notificationRoute(initial = false) {
    const [route, query = ""] = location.hash.slice(1).split("?");
    const params = new URLSearchParams(query);
    const selected = session(params.get("session"));
    const nextTab = ["today", "plan", "progress", "you"].includes(route) ? route : tab;
    const changed = nextTab !== tab;
    tab = nextTab;
    if (selected) context = selected.id;
    if (initial || changed || selected) render();

    if (!data) return;
    if (route === "coach" && !selected) {
      coach(context);
      return;
    }
    if (!selected) return;

    const action = params.get("action");
    if (action === "move") scheduleForm(selected.routine_id, selected.id);
    else if (action === "unwell") restForm(selected.routine_id);
    else if (route === "coach") coach(selected.id, true);
    else detail(selected);
  }
  function confirmPanel(title,text,callback){const saved=activeDraft?{node:$("#g8-layer").firstElementChild,draft:activeDraft,focus:document.activeElement}:null;open(title,'<p class="g8-confirm-copy">'+E(text)+'</p><button class="g8-button primary" data-act="confirm-callback">Confirm</button>'+button("Go back",saved?"continue-edit":"close",null,"outline"));returnSheet=saved;confirmPanel.callback=callback;}
  let dateTouch=null,dateFrame=0,dateSettleTimer=0,suppressDateTapUntil=0;
  app.addEventListener("change",e=>{weekFieldChanged(e.target);if(e.target.name==="progress_filter"){activityFilters.progress=e.target.value;render();$("#g8-progress-filter").focus();}if(e.target.name==="scope"&&e.target.closest("#g8-schedule"))scheduleVisibility(e.target.form);if(["activity","mode","verification","flexible"].includes(e.target.name)&&e.target.closest("#g8-routine"))routineVisibility(e.target.form);if(e.target.name==="notification_mode"&&e.target.closest("#g8-agreement"))agreementVisibility(e.target.form);});
  function scheduleDraftSave(e){if(e.target.id==="g8-chat-input"){coachInputDraft=e.target.value;clearTimeout(draftTimer);draftTimer=setTimeout(()=>saveCoachInput().catch(()=>{}),500);}if(activeDraft&&e.target.form===activeDraft.form){clearTimeout(draftTimer);draftTimer=setTimeout(()=>saveDraft().catch(()=>{}),500);}}
  app.addEventListener("input",scheduleDraftSave);app.addEventListener("change",scheduleDraftSave);
  app.addEventListener("touchstart",e=>{let strip=e.target.closest(".g8-date-scroll");if(strip&&dateSettleTimer){clearTimeout(dateSettleTimer);dateSettleTimer=0;render();strip=$(".g8-date-scroll");}if(strip&&e.touches.length===1){if(dateFrame)cancelAnimationFrame(dateFrame);const step=strip.getBoundingClientRect().width/7;dateTouch={x:e.touches[0].clientX,y:e.touches[0].clientY,dx:0,dy:0,strip,step,buttons:Array.from(strip.children)};dateTouch.buttons.forEach(n=>{n.style.transition="none";n.style.willChange="transform";});}else dateTouch=null;},{passive:true});
  app.addEventListener("touchmove",e=>{const drag=dateTouch;if(!drag||e.touches.length!==1)return;drag.dx=e.touches[0].clientX-drag.x;drag.dy=e.touches[0].clientY-drag.y;if(Math.abs(drag.dx)<8||Math.abs(drag.dx)<Math.abs(drag.dy)*1.5)return;if(e.cancelable)e.preventDefault();if(reducedMotion())return;if(!dateFrame)dateFrame=requestAnimationFrame(()=>{dateFrame=0;if(dateTouch!==drag)return;const dx=Math.max(-drag.step*1.2,Math.min(drag.step*1.2,drag.dx));drag.buttons.forEach((n,i)=>n.style.transform=dateDragTransform(i,dx,drag.step));});},{passive:false});
  function finishDateDrag(cancelled=false){const drag=dateTouch;if(!drag)return;dateTouch=null;if(dateFrame){cancelAnimationFrame(dateFrame);dateFrame=0;}const horizontal=Math.abs(drag.dx)>Math.abs(drag.dy)*1.5,moved=!cancelled&&horizontal&&Math.abs(drag.dx)>drag.step*.45;if(horizontal&&Math.abs(drag.dx)>8)suppressDateTapUntil=Date.now()+300;const dx=moved?(drag.dx<0?-drag.step:drag.step):0;drag.buttons.forEach((n,i)=>{n.style.transition=reducedMotion()?"none":"transform 160ms ease-out";n.style.transform=dateDragTransform(i,dx,drag.step);});if(moved){const next=fromKey(day);next.setDate(next.getDate()+(drag.dx<0?1:-1));day=key(next);}if(reducedMotion()){drag.buttons.forEach(n=>n.style.removeProperty("will-change"));if(moved)render();}else{dateSettleTimer=setTimeout(()=>{dateSettleTimer=0;drag.buttons.forEach(n=>n.style.removeProperty("will-change"));if(moved&&document.contains(drag.strip))render();},170);}}
  app.addEventListener("touchend",()=>finishDateDrag(),{passive:true});app.addEventListener("touchcancel",()=>finishDateDrag(true),{passive:true});
  let activityDrag=null;
  app.addEventListener("pointerdown",e=>{
    const photo=e.target.closest("[data-swipe-activity]");
    if(!photo||!e.isPrimary||e.button!==0||busy)return;
    activityDrag={photo,id:e.pointerId,x:e.clientX,y:e.clientY};
    if(photo.setPointerCapture)photo.setPointerCapture(e.pointerId);
  });
  app.addEventListener("pointermove",e=>{
    const drag=activityDrag;
    if(!drag||drag.id!==e.pointerId||reducedMotion())return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    if(Math.abs(dx)>Math.max(8,Math.abs(dy)*1.25))drag.photo.style.setProperty("--g8-activity-drag",Math.max(-24,Math.min(24,dx*.24))+"px");
    else drag.photo.style.removeProperty("--g8-activity-drag");
  });
  function finishActivityDrag(e) {
    const drag=activityDrag;
    if(!drag||drag.id!==e.pointerId)return;
    activityDrag=null;
    drag.photo.style.removeProperty("--g8-activity-drag");
    if(e.type!=="pointerup"||!document.contains(drag.photo))return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    if(Math.abs(dx)>Math.max(44,Math.abs(dy)*1.25))moveActivity(dx<0?1:-1);
  }
  app.addEventListener("pointerup",finishActivityDrag);
  app.addEventListener("pointercancel",finishActivityDrag);
  app.addEventListener("lostpointercapture",finishActivityDrag);
  app.addEventListener("keydown",e=>{
    if(!e.target.closest(".g8-activity-controls")||!["ArrowLeft","ArrowRight"].includes(e.key))return;
    e.preventDefault();
    moveActivity(e.key==="ArrowLeft"?-1:1,true);
  });
  app.addEventListener("click",async e=>{
    const b=e.target.closest("[data-act]");if(!b)return;const a=b.dataset.act,id=b.dataset.id;
    if(a==="close"){requestClose();return;}
    if(a==="continue-edit"){restoreSheet();return;}
    if(a==="stop-voice"){cancelCoach();voiceState="Ready";resetVoicePose();voiceFeedback();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});return;}
    if(a==="coach-chip"){chat(id);return;}
    if(busy)return;
    if(a==="activity-slide"){if(!b.disabled&&(id==="-1"||id==="1"))moveActivity(Number(id),true);return;}
    if(a==="nav"){nav(id);return;}if(a==="date"){if(Date.now()<suppressDateTapUntil)return;day=id;render();return;}
    busy=true;b.disabled=true;
    try{
      if(a==="keep-draft"){if(returnSheet)await saveDraft(returnSheet.draft);returnSheet=null;activeDraft=null;close();}
      else if(a==="discard-draft"){await clearDraft(id);returnSheet=null;activeDraft=null;close();notice("Unfinished draft discarded. Your saved plan is unchanged.");}
      else if(a==="describe-plan")describePlan();
      else if(a==="weekly-preset")weeklyReview({drafts:[{name:"Gym",activity:"gym",days:[0,2,4],start:"17:30",end:"18:30"}]});
      else if(a==="weekly-manual")weeklyReview({drafts:[{activity:"gym"}]});
      else if(a==="week-review-add"){
        const form=b.form;
        b.insertAdjacentHTML("beforebegin",weeklyFields({activity:"custom"},form.querySelectorAll("[data-week-activity]").length));
        const card=b.previousElementSibling;
        showWeekSection(card.querySelector("[data-week-goal]"),false);
        card.querySelector('[name="name"]').focus();
        displayWeekPreview(form);
      }
      else if(a==="describe-talk"){const f=$("#g8-describe");if(descriptionListening){await native("speech_stop");descriptionListening=false;b.textContent="Transcribing…";f.querySelector("[data-description-speech]").textContent="Preparing text for your review.";}else{speechTarget="describe";speechDraftBaseline=f.elements.text.value;recognizedDraft="";await native("stop_speaking");await native("speech_start");descriptionListening=true;b.textContent="Finish recording";f.querySelector("[data-description-speech]").textContent="Listening. Tap Finish recording when ready.";}}
      else if(a==="describe-cancel"){await native("speech_cancel");descriptionListening=false;recognizedDraft="";const f=$("#g8-describe");f.querySelector('[data-act="describe-talk"]').textContent="Speak my week";f.querySelector("[data-description-speech]").textContent="Recording cancelled. Your typed description is kept.";}
      else if(a==="describe-use"){const f=$("#g8-describe");f.elements.text.value=recognizedDraft;f.elements.text.focus();b.hidden=true;saveDraft().catch(()=>{});}
      else if(a==="add-slot"){const f=b.closest("form"),fd=new FormData(f);if(fd.getAll("day").length+fd.getAll("extra_slot").length>=28)throw Error("Choose up to 28 weekly sessions.");f.querySelector(".g8-extra-slots").insertAdjacentHTML("beforeend",extraSlot({day:0,start:"19:00",end:"20:00"}));const row=f.querySelector(".g8-extra-slots").lastElementChild;row.querySelector("select").focus();row.scrollIntoView({block:"nearest"});if(activeDraft&&activeDraft.form===f)saveDraft().catch(()=>{});}
      else if(a==="remove-slot"){b.closest(".g8-extra-slot").remove();saveDraft().catch(()=>{});}
      else if(a==="agreement-edit")editAgreement(id);
      else if(a==="routine")routineForm(id);
      else if(a==="smaller"){const r=routine(id),sm=r.smaller_option||{};routineForm(null,{name:r.name+" · smaller option",activity:sm.activity||r.activity,mode:"personal",flexible:true,slots:[],goal:"A personal option for "+(sm.minutes||10)+" minutes when it helps",verification:"photo",smaller_option:{enabled:false,minutes:sm.minutes||10}});}
      else if(a==="schedule")scheduleForm(id);
      else if(a==="next-week")scheduleForm(id,null,true);
      else if(a==="hardest-editor"){scheduleForm(id,null,true);const item=((S().weekly_review||{}).routines||[]).find(row=>row.routine_id===id),slot=item&&item.hardest_slot,f=$("#g8-schedule");if(slot){const hint=document.createElement("p");hint.className="g8-help";hint.textContent="Review "+days[slot.day]+" at "+wallTime(slot.start)+". Nothing has been changed. Pick a time that fits, then preview.";f.insertBefore(hint,f.firstChild);const input=f.elements["start_"+slot.day];if(input){input.focus();input.scrollIntoView({block:"center"});}}}
      else if(a==="review-difficulty"){const recent=sessions().filter(s=>s.routine_id===id&&["missed","skipped"].includes(s.state)).sort((a,b)=>String(b.closes_at).localeCompare(a.closes_at))[0];coach(recent&&recent.id);$("#g8-transcript").textContent="What made these sessions difficult? You can tell me privately before we consider any plan change.";$("#g8-chat-input").focus();}
      else if(a==="checkin-reason"){$("#g8-transcript").textContent="What got in the way? Tell me privately, or use Move or Rest when that fits.";$("#g8-chat-input").focus();}
      else if(a==="session")detail(session(id));
      else if(a==="planner-range"&&["week","month"].includes(id)){
        plannerRange=id;
        render();
        $('[data-act="planner-range"][aria-pressed="true"]').focus();
      }
      else if(a==="planner-day"){
        plannerDay=id;
        render();
        $('[data-act="planner-day"][aria-pressed="true"]').focus();
      }
      else if(a==="planner-prev"||a==="planner-next"){
        const selected=stepPlanner(a==="planner-prev"?-1:1), limit=plannerLimit(routines().filter(r=>!r.archived));
        if(plannerDates(selected)[0]<=limit){
          plannerDay=selected<limit?selected:limit;
          render();
          const control=$('[data-act="'+a+'"]');
          (control&&!control.disabled?control:$('[data-act="planner-day"][aria-pressed="true"]')).focus();
        }
      }
      else if(a==="planner-open-date"){
        plannerDay=id;
        close();
        nav("plan");
        const dateButton=$('[data-act="planner-day"][aria-pressed="true"]');
        if(dateButton&&!dateButton.disabled)dateButton.focus();
      }
      else if(a==="planner-routines")$("#g8-planner-routines").focus();
      else if(a==="day-detail"){
        if(tab==="progress"){
          progressDay=id;
          render();
          $('[data-act="day-detail"][aria-pressed="true"]').focus();
        }
        openDayOutcome(id);
      }
      else if(a==="month-prev"||a==="month-next"){
        month=new Date(month.getFullYear(),month.getMonth()+(a==="month-next"?1:-1),1);
        render();
        const control=$('[data-act="'+a+'"]');
        if(control)control.focus();
      }
      else if(a==="filter" && ["today","progress"].includes(tab) && ["all","pledged"].includes(id)){
        activityFilters[tab]=id;
        render();
        const filterButton=$('[data-act="filter"][data-id="'+id+'"]');
        if(filterButton)filterButton.focus();
      }
      else if(a==="changes"){const s=session(id);open("What needs changing?",button("Move this session","move",id,"primary")+button("Edit the repeating schedule","schedule",s.routine_id,"outline")+button("I need rest","rest",s.routine_id,"outline")+button("Talk it through","coach",id,"outline")+button("Review skipping this session","recover",id,"text"));}
      else if(a==="move"){const s=session(id),recovery=$("#g8-recovery"),reason=recovery&&recovery.elements.reason?recovery.elements.reason.value:"";scheduleForm(s.routine_id,id,false,reason);}
      else if(a==="recover")recover(session(id));
      else if(a==="correct-outcome")correctionForm(session(id));
      else if(a==="personal-note")personalNote(session(id));
      else if(a==="personal-photo-session"){const s=session(id);await optionalPersonalPhoto(routine(s.routine_id),s);}
      else if(a==="personal-photo-routine")await optionalPersonalPhoto(routine(id));
      else if(a==="personal-extra")extraPersonalSession(id);
      else if(a==="comeback")startComeback(session(id));
      else if(a==="flex-history"){const list=daySessions(day).filter(s=>s.routine_id===id);open("Personal sessions on this day",list.map(s=>button(E(completionLabel(s.completion_source))+" · "+E(tm(s.verified_at||s.opens_at,(routine(id)||{}).timezone)),"session",s.id,"row")).join("")||"<p>No session recorded.</p>");}
      else if(a==="rest")restForm(id);
      else if(a==="resume-rest"){await mutate("/v8/rest",{action:"resume",routine_ids:id?[id]:[]});close();notice("Return plan updated.");}
      else if(a==="done"||a==="flex-done"){const s=a==="done"?session(id):null,r=s?routine(s.routine_id):routine(id);await mutate("/v8/personal/done",{routine_id:r.id,session_id:s&&s.id,date:day,idempotency_key:"done-"+r.id+"-"+(s?s.id:day)+"-"+Date.now()});close();notice("Personal activity logged. Your other sessions are unchanged.");}
      else if(a==="undo"){await mutate("/v8/sessions/action",{session_id:id,action:"undo"});close();notice("Accidental personal log undone.");}
      else if(a==="capture"){const s=session(id),r=routine(s.routine_id)||{};if(s.mode==="personal"){await optionalPersonalPhoto(r,s);return;}if(s.verification==="friend"){attestationStatus(s);return;}context=id;const phase=s.evidence&&s.evidence.start&&s.evidence.start.status==="context_match"?"end":"start";await native("camera_assess",{window_id:id,activity:r.photo_context||s.activity||r.activity,phase});await api("/v8/state");close();render();}
      else if(a==="attestation-status")attestationStatus(session(id));
      else if(a==="attestation"){await mutate("/v8/sessions/action",{session_id:id,action:"attestation"});close();notice("Confirmation request prepared. Check the friend message status.");}
      else if(a==="archive")confirmPanel("Archive this activity?","History stays. An accepted friend agreement still needs its own closure.",async()=>{await mutate("/v8/routines/archive",{routine_id:id});close();});
      else if(a==="agreement")agreementForm(id);
      else if(a==="agreement-action"){const [gid,action]=id.split("|");confirmPanel(action==="invite"?"Prepare invitation?":"Review agreement action","A message can leave the phone only through the enabled SIM channel. Review the rules with your friend.",async()=>{await mutate("/v8/agreements/action",{agreement_id:gid,action});close();messages();});}
      else if(a==="record-payment"){open("Record an external payment",'<form id="g8-payment"><input name="agreement_id" type="hidden" value="'+E(id)+'"><label>Amount in rupees<input name="amount_rupees" type="number" min="1" required></label><label>Note<input name="note" maxlength="200"></label><p class="g8-help">This is your report, not a bank verification.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Save reported payment</button></form>');}
      else if(a==="settle")await native("settle_up",{agreement_id:id});
      else if(a==="messages")messages();
      else if(a==="cancel-message"){await mutate("/v8/messages/cancel",{message_id:id});messages();notice("Unsent message cancelled. Session outcome is unchanged.");}
      else if(a==="weekly"){await api("/v8/review");weekly();}
      else if(a==="keep-week"){await mutate("/v8/review",{action:"keep"});close();notice("Your plan is kept for next week.");}
      else if(a==="coach"){coach(id||selectedCoachSession());}
      else if(a==="coach-full"){sceneHint=false;const hint=$(".g8-scene-hint");if(hint)hint.remove();coach(id||selectedCoachSession(),true);}
      else if(a==="coach-draft-restore"){const saved=draftCache.coach&&draftCache.coach.fields,input=$("#g8-chat-input");if(saved){if(input.value.trim()&&input.value!==saved.text){notice("Your newer message is kept. Clear it before restoring the saved question.");return;}if(saved.session_id&&session(saved.session_id))coach(saved.session_id,expanded);$("#g8-chat-input").value=saved.text;coachInputDraft=saved.text;$("#g8-chat-input").focus();}}
      else if(a==="coach-draft-discard"){const saved=draftCache.coach&&draftCache.coach.fields,input=$("#g8-chat-input");await clearDraft("coach");if(saved&&input.value===saved.text){input.value="";coachInputDraft="";}refreshCoachDraftBanner();}
      else if(a==="use-transcript"){const input=$("#g8-chat-input");input.value=recognizedDraft;input.focus();b.hidden=true;$("#g8-transcript").textContent="Review or edit this message, then tap Send.";}
      else if(a==="coach-expand"){expanded=!expanded;$("#g8-layer .g8-sheet").classList.toggle("expanded",expanded);b.textContent=expanded?"Quick panel":"Expand conversation";}
      else if(a==="coach-confirm"){const r=await api("/v8/coach/confirm",{proposal_id:id});if(r.editor&&routine(r.editor.routine_id)){cancelCoach();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});scheduleForm(r.editor.routine_id);const f=$("#g8-schedule");f.elements.scope.value="weekly";scheduleVisibility(f);}else{render();updateConversation();notice("Confirmed change saved.");}}
      else if(a==="talk"){if(pendingCoach)await cancelCoach();const epoch=coachEpoch;if(voiceState==="Listening"){await native("speech_stop");if(epoch===coachEpoch)voiceState="Transcribing";}else{speechDraftBaseline=$("#g8-chat-input").value;recognizedDraft="";submittedSpeech="";if($("#g8-use-transcript"))$("#g8-use-transcript").hidden=true;await native("stop_speaking");await native("speech_start");if(epoch!==coachEpoch||!coachOpen||document.hidden){native("speech_cancel").catch(()=>{});return;}voiceState="Listening";}voiceFeedback();}
      else if(a==="replay")await speak(lastSpoken,undefined,lastSpokenStyle,lastSpokenLocalOnly);
      else if(a==="gnani-settings"){await native("gnani_settings");await refreshGnaniStatus();}
      else if(a==="gnani-activate"){await activatePrivateCoach();}
      else if(a==="readiness-refresh")await refreshReadiness();
      else if(a==="voices"&&gnaniEnabled()){open("Preview GnaniAI voices",'<p>Each preview uses the finite free allowance. Choose voice delivery independently of your character.</p>'+[["female","warm"],["male","warm"],["female","energetic"],["male","energetic"]].map(([gender,style])=>button((gender==="female"?"Female":"Male")+" · "+(style==="warm"?"Warm":"Energetic"),"gnani-voice",gender+"|"+style,"outline")).join("")+button("Installed phone voices","device-voices",null,"text"));}
      else if(a==="voices"||a==="device-voices"){const r=await native("voice_catalog");voices=r.voices||r.available||[];open("Installed phone voices",(gnaniEnabled()?'<p class="g8-help">These are fallback voices for when GnaniAI is off. Manage the active speech mode in GnaniAI settings.</p>':"")+(voices.length?voices.map(v=>button(E(v.label||v.name||v.id),"voice-select",v.id||v.name,"outline")).join(""):'<p>No available English voice was reported. Open phone speech settings to install one. Typed coaching remains available.</p>'));}
      else if(a==="gnani-voice"){const [gender,style]=id.split("|");await mutate("/v8/settings",{voice_gender:gender,voice_style:style});await speak("Hi. Your next step can fit the day you are having. Would half past five this evening work?",undefined,style,false);}
      else if(a==="voice-select"){await mutate("/v8/settings",{voice_id:id});if(gnaniEnabled())notice("Saved as your fallback phone voice. Playing this installed voice now.");await speak("Hi. Your next step can fit the day you are having. Would half past five this evening work?",undefined,undefined,true);}
      else if(a==="voice-preview"){const f=$("#g8-settings");await native("speak",{text:"Hi. Let’s make this week fit your life. Your session is at half past five this evening. Five hundred rupees applies only under your accepted agreement.",voice_gender:f?f.elements.voice_gender.value:P().voice_gender||"female",voice_style:f?f.elements.voice_style.value:P().voice_style||"warm",voice_id:P().voice_id||"",local_only:!gnaniEnabled()});}
      else if(a==="permissions")await native("permissions");
      else if(a==="reminder-test")await native("reminder_test");
      else if(a==="sms-setup")await native("sms_setup");
      else if(a==="export"){const backup=await api("/v8/export");await native("save_file",{filename:"gritfit-backup.json",mime:"application/json",text:JSON.stringify(backup,null,2)});notice("Private backup saved.");}
      else if(a==="import"){open("Restore a private backup",'<p>Restoring replaces this phone’s records. Save a backup first. Your friend must confirm again before alerts reactivate.</p><form id="g8-import"><label>Gritfit JSON backup<input type="file" name="backup" accept="application/json,.json" required></label><p class="g8-error" role="alert"></p><button class="g8-button primary">Review and restore backup</button></form>');}
      else if(a==="privacy")open("Your phone, your choices","<p>Workout photos are assessed temporarily and discarded. No image history or gallery upload is used for pledged completion.</p><p>Your friend receives only agreed summaries. Health reasons, conversations and app-usage details stay private. Export is readable JSON, so keep it somewhere private.</p><p>Uninstalling cannot guarantee a final message. Mutual agreement closure needs the friend’s reply. You can still export or remove local data.</p>");
      else if(a==="reset")confirmPanel("Reset this phone’s data?","This removes local records. Save a private backup first. Reset does not confirm agreement closure with your friend.",async()=>{await api("/v8/account",undefined,"DELETE");data=null;close();shell();render();});
      else if(a==="confirm-callback"){const fn=confirmPanel.callback;confirmPanel.callback=null;if(fn)await fn();}
    }catch(e){const error=$("#g8-sheet-error");if(error)error.textContent=e.message;else notice(e.message,true);}
    finally{busy=false;if(document.contains(b))b.disabled=false;}
  });
  app.addEventListener("submit",async e=>{
    e.preventDefault();const f=e.target,formId=f.getAttribute("id");if(formId==="g8-chat"){const input=f.elements.text,text=input.value.trim();if(text){input.value="";coachInputDraft="";chat(text);}return;}if(!formId||busy)return;busy=true;const submit=f.querySelector('[type="submit"],button:not([type])');if(submit)submit.disabled=true;
    const fd=new FormData(f),get=k=>String(fd.get(k)||""),finishDraft=()=>f.dataset.draftKey?clearDraft(f.dataset.draftKey).catch(()=>notice("Your change was saved. Its old draft could not be removed yet.",true)):Promise.resolve();try{
      if(formId==="g8-describe"){
        const text=get("text");
        const result=await api("/v8/parse-plan",{text,timezone:Intl.DateTimeFormat().resolvedOptions().timeZone||"Asia/Kolkata"});
        weeklyReview({...result,source_text:result.source_text||text});
      }else if(formId==="g8-week-review"){
        const payload={routines:reviewedWeek(f),idempotency_key:f.dataset.operationKey};
        const first=!routines().some(r=>!r.archived);
        await mutate("/v8/routines/batch",payload);
        if(f.dataset.fromDescription==="true")await clearDraft("describe").catch(()=>{});
        const introduce=first&&!P().coach_scene_hint_seen;
        if(introduce)await api("/v8/settings",{coach_scene_hint_seen:true}).catch(()=>{});
        close();nav("plan");
        if(introduce){sceneHint=true;render();}
        notice("Your repeating week is saved.");
      }
      else if(formId==="g8-profile"){await api("/auth/local",{name:get("name")});await api("/v8/state");shell();render();}
      else if(formId==="g8-routine"){
        const existing=get("id")?routine(get("id")):null,firstSave=!existing&&!routines().some(r=>!r.archived),flexible=existing?existing.flexible:fd.has("flexible"),mode=existing?existing.mode:get("mode"),activity=existing?existing.activity:get("activity");if(flexible&&mode==="pledged")throw Error("A flexible activity stays personal. Choose a concrete schedule to pledge it.");
        pendingRoutine={...(get("id")?{id:get("id")}:{}),name:get("name"),activity,photo_context:existing?existing.photo_context:activity==="custom"?get("photo_context"):activity,mode,flexible,goal:get("goal"),reason:get("reason"),verification:get("verification"),weekly_target:mode==="personal"&&get("weekly_target")?Number(get("weekly_target")):null,timezone:existing?existing.timezone:Intl.DateTimeFormat().resolvedOptions().timeZone||"Asia/Kolkata",slots:existing?existing.slots:flexible?[]:readSlots(fd),reminders:fd.has("reminders"),reminder_offset_minutes:Number(get("reminder_offset_minutes")),reminder_follow_up:fd.has("reminder_follow_up"),smaller_option:{enabled:fd.has("smaller_enabled"),minutes:Number(get("smaller_minutes")),activity:existing&&existing.smaller_option?existing.smaller_option.activity:activity,pledge_allowed:false}};
        if(!flexible&&!pendingRoutine.slots.length)throw Error("Choose at least one day.");
        confirmPanel("Review your routine",pendingRoutine.name+" · "+(flexible?"flexible personal activity":pendingRoutine.slots.map(s=>days[s.day]+" "+wallTime(s.start)+"–"+wallTime(s.end)).join(", "))+". "+(mode==="pledged"?"Fresh evidence is required. Agreement alerts stay pending until your friend accepts.":"Quick Done records a personal self-report."),async()=>{const introduce=firstSave&&!P().coach_scene_hint_seen;await mutate("/v8/routines",pendingRoutine);if(introduce)await api("/v8/settings",{coach_scene_hint_seen:true}).catch(()=>{});await finishDraft();close();nav(firstSave?"today":"plan");if(introduce){sceneHint=true;render();}notice(firstSave?"Your first routine is ready. Today shows your next step.":"Routine saved.");});
      }else if(formId==="g8-schedule"){
        scheduleDraft={routine_id:get("routine_id"),scope:get("scope"),session_id:get("session_id")||undefined,effective_date:get("effective_date"),slots:readSlots(fd),...(get("scope")!=="single"?{timezone:get("timezone"),timezone_policy:get("timezone_policy")}:{reason:get("reason")})};
        if(scheduleDraft.scope==="single"){const endDate=fromKey(get("effective_date"));if(get("single_end")<get("single_start"))endDate.setDate(endDate.getDate()+1);scheduleDraft.opens_at=get("effective_date")+"T"+get("single_start");scheduleDraft.closes_at=key(endDate)+"T"+get("single_end");}
        const r=await api("/v8/schedule",{...scheduleDraft,preview:true}),p=r.preview||{};
        const summary=schedulePreviewText(p,scheduleDraft);
        confirmPanel("Review schedule changes",summary,async()=>{await mutate("/v8/schedule",{...scheduleDraft,preview:false});await finishDraft();if(scheduleDraft.scope==="single")await clearDraft("recovery:"+scheduleDraft.session_id).catch(()=>{});close();nav("plan");notice("Schedule updated.");});
      }else if(formId==="g8-recovery"){const id=get("session_id");confirmPanel("Review skipping this session",skipDescription(session(id)),async()=>{await mutate("/v8/sessions/action",{session_id:id,action:"skip",reason:get("reason")});await finishDraft();close();notice("Session outcome recorded.");});}
      else if(formId==="g8-correction"){const id=get("session_id"),reason=get("reason");confirmPanel("Confirm outcome review","This records an Unverified review, recalculates related amounts and preserves the history. It does not mark the session complete or recall a sent SMS.",async()=>{await mutate("/v8/sessions/action",{session_id:id,action:"correct",reason});await finishDraft();detail(session(id));notice("Outcome is now under review. Related amounts were recalculated.");});}
      else if(formId==="g8-personal-note"){await mutate("/v8/sessions/note",{session_id:get("session_id"),note:get("note")});await finishDraft();detail(session(get("session_id")));notice("Private note saved.");}
      else if(formId==="g8-rest"){const payload={action:"start",routine_ids:[get("routine_id")],sessions:Number(get("sessions")),until_date:get("until_date")||undefined},result=await api("/v8/rest/preview",payload),preview=result.preview||{},scope=(preview.sessions||[]).map(s=>s.name+" · "+dateText(localDay(s.opens_at,s.timezone))+" at "+tm(s.opens_at,s.timezone)).join("\n");confirmPanel("Review protected rest",(preview.summary||"These sessions will be protected privately.")+"\n"+scope+(payload.until_date?"\nProtection continues through "+dateText(payload.until_date)+", including future generated sessions.":""),async()=>{await mutate("/v8/rest",payload);await finishDraft();close();notice("Protected rest saved.");});}
      else if(formId==="g8-agreement"){
        const payload={...(get("id")?{id:get("id")}:{}),name:get("name"),routine_ids:fd.getAll("routine_ids"),allowance_mode:get("allowance_mode"),allowed_misses:Number(get("allowed_misses")),amount_rupees:Number(get("amount_rupees")),period:get("period"),recipient_name:get("recipient_name"),recipient_phone:get("recipient_phone"),upi_id:get("upi_id"),notification_mode:get("notification_mode"),positive_summary:fd.has("positive_summary"),auto_digest:get("notification_mode")==="digest"&&fd.has("auto_digest"),digest_time:get("digest_time")||"18:00",digest_day:Number(get("digest_day")),response_minutes:120,max_reschedules:2};
        if(!payload.routine_ids.length)throw Error("Choose at least one scheduled routine.");
        confirmPanel("Review your agreement",payload.name+". "+payload.allowed_misses+" allowed misses "+payload.period+". Each additional eligible miss adds "+money(payload.amount_rupees)+". "+(payload.allowance_mode==="shared"?"The selected routines share one allowance.":"Each routine has its own allowance.")+" "+payload.recipient_name+" must accept before alerts activate. No money is moved. "+(payload.auto_digest?"Summary after each completed period; weekly "+days[payload.digest_day]+" "+payload.digest_time+", monthly first eligible day "+payload.digest_time+".":"Summaries are prepared manually."),async()=>{await mutate("/v8/agreements",payload);await finishDraft();close();nav("plan");notice("Agreement saved. Invite your friend from its details.");});
      }else if(formId==="g8-payment"){await mutate("/v8/agreements/action",{agreement_id:get("agreement_id"),action:"record_payment",amount_rupees:Number(get("amount_rupees")),note:get("note")});close();notice("External payment recorded as self-reported.");}
      else if(formId==="g8-chat"){const input=f.elements.text,text=input.value.trim();if(text){input.value="";await chat(text);}}
      else if(formId==="g8-settings"){const p={};for(const name of ["name","coach_character","voice_style","voice_gender","appearance","clock_format","quiet_start","quiet_end"])p[name]=get(name);for(const name of ["reduced_motion","large_text","mute_coach","spoken_reminders","usage_consent","coach_checkins_enabled","celebrations_enabled"])p[name]=fd.has(name);p.retention_days=Number(get("retention_days"));await mutate("/v8/settings",p);notice("Preferences saved.");}
      else if(formId==="g8-import"){const file=f.elements.backup.files[0];if(!file||file.size>8000000)throw Error("Choose a Gritfit JSON backup under 8 MB.");const text=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=reject;r.readAsText(file);});const backup=JSON.parse(text);if(!backup||!backup.state||!Array.isArray(backup.state.routines)||!Array.isArray(backup.state.sessions)||!Array.isArray(backup.state.agreements))throw Error("Choose a Gritfit routine backup with history.");const preview="This replaces "+routines().length+" routines and "+sessions().length+" sessions on this phone with "+backup.state.routines.length+" routines, "+backup.state.sessions.length+" sessions and "+backup.state.agreements.length+" descriptive agreement records from the selected backup. Photos and messaging authority are not restored. Fresh friend acceptance is required.";confirmPanel("Replace this phone’s records?",preview,async()=>{await mutate("/v8/import",{backup});close();nav("today");});}
    }catch(error){const target=f.querySelector(".g8-error")||$("#g8-sheet-error");if(target)target.textContent=error.message;else notice(error.message,true);}
    finally{busy=false;if(submit&&document.contains(submit))submit.disabled=false;}
  });
  window.addEventListener("gritfit:speech",async e=>{
    const d=e.detail||{};
    if(d.source==="coach"){
      const turn=pendingCoach;if(!coachOpen||document.hidden||!turn||turn.epoch!==coachEpoch||d.client_turn_id!==turn.token||typeof d.request_id!=="string")return;
      if(turn.requestId&&turn.requestId!==d.request_id)return;
      if(!turn.requestId){if(d.status!=="thinking")return;turn.requestId=d.request_id;}
      if(d.status==="thinking"){voiceState="Responding";voiceFeedback();}
      else if(d.status==="delta"){const draft=$("#g8-coach-draft");draft.textContent=String(d.text||"").slice(0,5000);draft.hidden=!draft.textContent;}
      else if(d.status==="error"){clearCoachDraft();coachMode="offline";coachModeKnown=true;coachNotice=String(d.error||d.text||"GnaniAI could not reply. Offline coaching remains available.").slice(0,600);updateProviderStatus();}
      return;
    }
    if(d.source==="tts"){
      if(document.hidden)return;
      if(d.status==="speech_level"){audioPose(d.level);updateVoiceWave(d.level);return;}
      if(d.status==="speech_range")return;
      if(d.status==="preparing"){resetVoicePose();voiceState="Preparing voice";}
      else if(d.status==="speaking"){resetVoicePose();voiceState="Speaking";}
      else if(["speech_done","done","error","interrupted","stopped"].includes(d.status)){resetVoicePose();if(["Speaking","Preparing voice"].includes(voiceState))voiceState=d.status==="interrupted"?"Interrupted":"Ready";if(d.status==="error")notice(d.error||"The phone voice could not finish. Your reply is still in the transcript.",true);}
      voiceFeedback();return;
    }
    if(document.hidden)return;
    if(d.status==="input_level"){updateVoiceWave(d.level);return;}
    if(speechTarget==="describe"&&$("#g8-describe")){
      const f=$("#g8-describe"),status=f.querySelector("[data-description-speech]"),talk=f.querySelector('[data-act="describe-talk"]');
      if(d.status==="partial")status.textContent="Hearing: "+String(d.text||"");
      else if(d.status==="result"&&d.text){recognizedDraft=String(d.text).slice(0,1500);descriptionListening=false;talk.textContent="Speak my week";const conflict=f.elements.text.value!==speechDraftBaseline;if(!conflict){f.elements.text.value=recognizedDraft;f.elements.text.focus();saveDraft().catch(()=>{});}f.querySelector('[data-act="describe-use"]').hidden=!conflict;status.textContent=conflict?"Heard: "+recognizedDraft+". Your typed description is kept.":"Check or edit the words, then choose Make a weekly draft.";}
      else if(["error","interrupted","stopped"].includes(d.status)){descriptionListening=false;talk.textContent="Speak my week";status.textContent=d.error||"Recording stopped. You can still type your week.";}
      else if(d.status==="processing"){descriptionListening=false;talk.textContent="Transcribing…";status.textContent="Preparing text for your review.";}
      return;
    }
    if(!coachOpen)return;
    if(d.status==="partial"){$("#g8-transcript").textContent=d.text||"";return;}
    if(d.status==="result"&&d.text&&d.text!==submittedSpeech){submittedSpeech=d.text;recognizedDraft=String(d.text).slice(0,1000);const input=$("#g8-chat-input"),conflict=input.value!==speechDraftBaseline&&input.value!==recognizedDraft;$("#g8-transcript").textContent=conflict?"Heard: "+recognizedDraft+". Your typed draft is kept. Choose Use what I heard to replace it.":"Check what I heard. You can edit it below, then tap Send.";let use=$("#g8-use-transcript");if(!use){use=document.createElement("button");use.id="g8-use-transcript";use.type="button";use.className="g8-button text";use.dataset.act="use-transcript";use.textContent="Use what I heard";$("#g8-transcript").after(use);}use.hidden=!conflict;if(!conflict){input.value=recognizedDraft;input.focus();}voiceState="Ready";voiceFeedback();}
    else if(d.status==="error"){voiceState="Ready";notice(d.error||"Try again or type your message.",true);}
    else if(d.status==="listening")voiceState="Listening";
    else if(d.status==="processing")voiceState="Transcribing";
    else if(d.status==="stopped"||d.status==="interrupted"){voiceState=d.status==="interrupted"?"Interrupted":"Ready";resetVoicePose();}
    voiceFeedback();
  });
  document.addEventListener("visibilitychange",()=>{document.documentElement.classList.toggle("g8-background",document.hidden===true);if(document.hidden){if(coachOpen&&$("#g8-chat-input")){coachInputDraft=$("#g8-chat-input").value;saveCoachInput().catch(()=>{});}if(speechTarget==="describe"&&$("#g8-describe")){descriptionListening=false;$("#g8-describe [data-act=describe-talk]").textContent="Speak my week";$("#g8-describe [data-description-speech]").textContent="Recording cancelled when you left. Your description is kept.";}saveDraft().catch(()=>{});cancelCoach();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});voiceState="Ready";resetVoicePose();voiceFeedback();}else{refreshGnaniStatus();if(data&&!$("#g8-layer .g8-sheet"))api("/v8/state").then(render).catch(()=>{});}});
  document.addEventListener("keydown",e=>{if(e.key==="Escape"&&$("#g8-layer .g8-sheet")){requestClose();e.preventDefault();}if(e.key==="Tab"&&$("#g8-layer .g8-sheet")){const items=all('#g8-layer button:not(:disabled),#g8-layer input:not(:disabled),#g8-layer select,#g8-layer textarea');if(items.length){const first=items[0],last=items[items.length-1];if(e.shiftKey&&document.activeElement===first){last.focus();e.preventDefault();}else if(!e.shiftKey&&document.activeElement===last){first.focus();e.preventDefault();}}}});
  window.addEventListener("hashchange", () => notificationRoute());
  window.addEventListener("gritfit:route",e=>{const d=e.detail||{};context=d.window_id||d.session_id||context;if(d.action==="move"&&session(context))scheduleForm(session(context).routine_id,context);else if(d.action==="unwell")restForm((session(context)||{}).routine_id);else if(d.action==="start"&&session(context))detail(session(context));else if(d.route==="coach")coach(context,true);});
  window.GritfitV8={refresh:async()=>{await api("/v8/state");render();},openSession:id=>{if(session(id))detail(session(id));}};
  try{await api("/v8/state");try{draftCache=(await api("/v8/drafts")).drafts||{};}catch(e){draftCache={};}shell();notificationRoute(true);refreshGnaniStatus();if(!checkinWatch)checkinWatch=setInterval(maybeAutoCheckin,30000);maybeAutoCheckin();}catch(e){if(e.status===401){data=null;shell();render();}else{shell();$("#g8-main").innerHTML='<section class="g8-intro"><h1>Your records are still yours.</h1><p>'+E(e.message)+'</p>'+button("Try opening again","reload",null,"primary")+'</section>';const b=$('[data-act="reload"]');if(b)b.addEventListener("click",()=>location.reload());}}
})();

