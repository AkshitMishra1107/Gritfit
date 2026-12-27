/* Gritfit Android experience. Native permissions and rules remain authoritative. */
(async function () {
  "use strict";
  const app = document.getElementById("app");
  const E = x => String(x == null ? "" : x).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const days = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"];
  const names = {gym:"Gym",home:"Home workout",walk:"Walking",run:"Running",custom:"My activity"};
  const labels = {scheduled:"Planned",open:"Ready to start",in_progress:"Session started",completed:"Completed",awaiting_response:"Needs your response",unverified:"Photo needs review",missed:"Missed",skipped:"Skipped",rest:"Protected rest",cancelled:"Cancelled"};
  let data = null, tab = "today", month = new Date(), day = key(new Date()), busy = false, context = null, returnFocus = null;
  let coachOpen = false, coachEpoch = 0, expanded = false, voiceState = "Ready", lastSpoken = "", lastSpokenStyle="", submittedSpeech = "", voices = [], scheduleDraft = null, pendingRoutine = null, parsedDrafts = [];
  let pendingCoach=null,cancelBarrier=Promise.resolve(),coachMode="offline",coachModeKnown=false,coachNotice="",gnani={configured:false,enabled:false,readiness:"not_configured",live_verified:false};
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
  function tm(t, zone) { return t ? new Intl.DateTimeFormat("en-GB",{hour:"numeric",minute:"2-digit",hour12:true,timeZone:zone||undefined}).format(new Date(t)) : ""; }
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
    if (r.body && r.body.state) { data=r.body; appearance(); }
    return r.body;
  }
  function gnaniEnabled(){return gnani.configured&&gnani.enabled&&!gnani.blocked_reason;}
  function providerName(mode){return /^(gnani|gnaniai)$/i.test(String(mode||""))?"GnaniAI":"Offline coach";}
  function providerInfo(){
    if(gnani.readiness==="unavailable")return "GnaniAI readiness could not be checked. Offline coaching remains available.";
    if(gnani.blocked_reason)return "GnaniAI is paused: "+gnani.blocked_reason+". Offline coaching remains available.";
    if(!gnani.configured)return "GnaniAI is not configured. Offline coach uses local planning rules.";
    if(!gnani.enabled)return "GnaniAI is switched off. Offline coach uses local planning rules.";
    return gnani.live_verified?"GnaniAI is enabled. Free credits are finite; usage limits apply.":"GnaniAI is enabled. A live connection has not been verified yet. Free credits are finite.";
  }
  function updateProviderStatus(){
    all("[data-gnani-mode]").forEach(n=>n.textContent=gnaniEnabled()?"GnaniAI":"Offline coach");
    all("[data-gnani-info]").forEach(n=>n.textContent=providerInfo());
    const mode=$("#g8-coach-mode"),info=$("#g8-coach-notice");if(mode)mode.textContent=providerName(pendingCoach?(gnaniEnabled()?"gnani":"offline"):coachMode);if(info)info.textContent=coachNotice||providerInfo();
    all("#g8-proposal button").forEach(n=>n.disabled=!!pendingCoach);
  }
  async function refreshGnaniStatus(){
    try{const r=await native("gnani_status");gnani={configured:r.configured===true,enabled:r.enabled===true,readiness:String(r.readiness||"unknown").slice(0,100),live_verified:r.live_verified===true,blocked_reason:typeof r.blocked_reason==="string"?r.blocked_reason.slice(0,300):""};if(!coachModeKnown)coachMode=gnaniEnabled()?"gnani":"offline";}
    catch(e){gnani={configured:false,enabled:false,readiness:"unavailable",live_verified:false};}
    updateProviderStatus();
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
    if(reducedMotion())resetVoicePose();
  }
  function mascot(size) { const c=["bumi","pip","nori"].includes(P().coach_character)?P().coach_character:"bumi"; return '<div class="g8-mascot '+(size||"")+'" data-character="'+c+'" data-voice="'+E(voiceState)+'" role="img" aria-label="'+c+' your coach"></div>'; }
  function shell() {
    app.innerHTML='<div class="g8-shell"><header class="g8-header"><a href="#today" class="g8-brand" aria-label="Gritfit Today">gritfit<span>.</span></a><button class="g8-avatar" data-act="nav" data-id="you" aria-label="Your preferences">'+E((S().name||"You").slice(0,1))+'</button></header><main id="g8-main" tabindex="-1"></main><nav class="g8-nav" aria-label="Main sections"></nav></div><div id="g8-layer"></div><div id="g8-notice" role="status" aria-live="polite" hidden></div>';
  }
  function nav(next) { if(coachOpen) close(); positions[tab]=window.scrollY; tab=next; location.hash=next; render();if(!reducedMotion()){$("#g8-main").classList.remove("g8-page-enter");void $("#g8-main").offsetWidth;$("#g8-main").classList.add("g8-page-enter");} window.scrollTo(0,positions[tab]||0); }
  function render() {
    if (!$("#g8-main")) shell();
    $("#g8-main").innerHTML = !data ? welcome() : !routines().some(r=>!r.archived) && tab==="today" ? firstRoutine() : ({today:today,plan:plan,progress:progress,you:you}[tab]||today)();
    $(".g8-nav").innerHTML = data ? [["today","Today"],["plan","My plan"],["progress","Progress"],["you","You"]].map(([id,n])=>'<button '+attr("nav",id)+' aria-current="'+(id===tab?"page":"false")+'" class="'+(id===tab?"selected":"")+'">'+icon(id)+'<span>'+n+'</span></button>').join("") : "";
    $(".g8-header").hidden=!data;
    appearance();
    updateProviderStatus();
  }
  function welcome() {
    return '<section class="g8-welcome"><div class="g8-brand">gritfit<span>.</span></div>'+mascot("hero")+'<h1>Make room<br>for your comeback.</h1><p>A realistic routine. A little encouragement. A fresh start whenever you need one.</p><form id="g8-profile"><label>What should we call you?<input name="name" autocomplete="given-name" required maxlength="80" placeholder="Your name"></label><p class="g8-error" role="alert"></p><button class="g8-button primary" type="submit">Get started</button></form><p class="g8-help">Your plan lives on this phone. No signup needed.</p></section>';
  }
  function firstRoutine() { return '<section class="g8-intro"><span class="g8-eyebrow">Hello, '+E(S().name)+'</span><h1>A week that<br>works for you.</h1><p>Start with one activity. Add gym, a flexible walk or something of your own.</p>'+mascot("hero")+button("Describe my week","describe-plan",null,"primary")+button("Choose days and times myself","routine",null,"outline")+link("Choose my coach first","nav","you")+'</section>'; }
  function dateStrip() {
    const selected=fromKey(day);
    return '<div class="g8-date-heading"><span>'+selected.toLocaleDateString("en-GB",{month:"long",year:"numeric"})+'</span>'+link("Calendar","nav","progress")+'</div><div class="g8-date-scroll" aria-label="Choose a day; swipe for adjacent dates">'+Array.from({length:7},(_,i)=>{const d=new Date(selected);d.setDate(selected.getDate()+i-3);const k=key(d);return '<button data-act="date" data-id="'+k+'" class="g8-date '+(k===day?"selected":"")+'" aria-label="'+dateText(k)+'" aria-pressed="'+(k===day)+'"><small>'+days[(d.getDay()+6)%7]+'</small><strong>'+d.getDate()+'</strong><i></i></button>';}).join("")+'</div>';
  }
  function daySessions(k) { return sessions().filter(s=>sd(s)===k && s.state!=="cancelled"); }
  function monthGrid() {
    const yy=month.getFullYear(),mm=month.getMonth(),offset=(new Date(yy,mm,1).getDay()+6)%7,count=new Date(yy,mm+1,0).getDate();
    let cells=days.map(d=>'<span class="g8-weekday" aria-hidden="true">'+d.slice(0,1)+'</span>').join("");
    for(let i=0;i<offset;i++)cells+='<span></span>';
    for(let d=1;d<=count;d++){
      const k=key(new Date(yy,mm,d)),list=daySessions(k).filter(s=>monthGrid.filter!=="pledged"||s.mode==="pledged"),done=list.filter(s=>s.state==="completed").length;
      const missed=list.some(s=>["missed","skipped"].includes(s.state)),rest=list.some(s=>s.state==="rest"),uncertain=list.some(s=>s.state==="unverified");
      cells+='<button class="g8-day level'+Math.min(done,3)+(k===key(new Date())?" now":"")+(k===day?" chosen":"")+(k>key(new Date())?" future":"")+'" data-act="day-detail" data-id="'+k+'" aria-label="'+E(dateText(k)+", "+done+" completed"+(missed?", missed session":"")+(rest?", protected rest":"")+(uncertain?", unverified":""))+'"><span>'+d+'</span>'+(missed?'<i class="miss"></i>':rest?'<i class="rest"></i>':uncertain?'<i class="uncertain"></i>':"")+'</button>';
    }
    return '<div class="g8-month-head">'+button("‹","month-prev",null,"icon")+'<strong>'+month.toLocaleDateString("en-GB",{month:"long",year:"numeric"})+'</strong>'+button("›","month-next",null,"icon")+'</div><div class="g8-grid-scroll"><div class="g8-month">'+cells+'</div></div><div class="g8-legend"><span>Activities completed</span><i></i>0<i class="one"></i>1<i class="two"></i>2<i class="three"></i>3+</div>';
  }
  function sessionCard(s,small) {
    const r=routine(s.routine_id)||{},zone=r.timezone,personal=s.mode==="personal";
    let action=personal?"Mark done":s.verification==="friend"?"Request confirmation":s.state==="in_progress"?"Finish & capture photo":"Start & capture photo",a=personal?"done":s.verification==="friend"?"attestation":"capture";
    if(["completed","rest","missed","skipped","scheduled"].includes(s.state)){action=s.state==="scheduled"?"View session":s.state==="completed"?"View check-in":s.state==="rest"?"Review rest":"Review what happened";a="session";}
    if(s.state==="awaiting_response"){action="Review what happened";a="recover";}
    if(s.state==="unverified"){action="Retry a fresh photo";a="capture";}
    const settled=["completed","rest","missed","skipped"].includes(s.state);
    return '<article class="g8-session '+(small||settled?"compact":"")+'"><div class="g8-row"><span class="g8-status '+E(s.state)+'">'+E(labels[s.state]||s.state)+'</span><span class="g8-badge">'+(personal?"Personal":pledgeActive(r)?"Pledged":"Pledge pending")+'</span></div><h2>'+E(s.name||r.name||names[s.activity])+'</h2><p class="g8-session-time">'+(r.flexible?'<span>Flexible personal activity · '+(s.state==="completed"?"self-reported":"at your own pace")+'</span>':tm(s.opens_at,zone)+' <span>to</span> '+tm(s.closes_at,zone))+'</p>'+(s.state==="unverified"?'<p class="g8-help">The photo was inconclusive. Retry with a clear activity setting. The related friend alert is on hold.</p>':"")+button(action,a,s.id,settled?"outline":"primary")+(!settled?link("Change plans","changes",s.id):"")+'<div class="g8-context-coach">'+mascot("tiny")+link("Talk it through","coach",s.id)+'</div></article>';
  }
  function today() {
    const list=daySessions(day),rank={in_progress:0,awaiting_response:1,unverified:2,open:3,scheduled:4,rest:5,completed:6,missed:7,skipped:7};
    list.sort((a,b)=>(rank[a.state]||0)-(rank[b.state]||0)||String(a.opens_at).localeCompare(b.opens_at));
    const personal=routines().filter(r=>!r.archived&&r.mode==="personal"&&r.flexible),pending=(S().outbox||[]).filter(m=>["prepared","queued","held","pending"].includes(m.status)&&m.kind!=="invite");
    const active=list.find(s=>!["completed","missed","skipped","cancelled"].includes(s.state));
    const upcoming=day===key(new Date())&&!active?sessions().filter(s=>sd(s)>day&&s.state==="scheduled").sort((a,b)=>String(a.opens_at).localeCompare(b.opens_at))[0]:null;
    const primary=active||upcoming||list[0],other=list.filter(s=>s!==primary&&!(routine(s.routine_id)||{}).flexible);
    const personalRows=personal.map(r=>{const done=list.find(s=>s.routine_id===r.id&&s.state==="completed");return '<div class="g8-list-row"><span><strong>'+E(r.name)+'</strong><small>'+(done?(day===key(new Date())?"Done today":"Logged on this day")+" · self-reported":"Flexible · no money at stake")+'</small></span>'+(done?button("Undo","undo",done.id,"text"):day>key(new Date())?'<span class="g8-help">At your own pace</span>':button("Done","flex-done",r.id,"outline"))+'</div>';}).join("");
    return dateStrip()+(pending.length?'<button class="g8-attention" data-act="messages">'+icon("arrow")+'<span>Review a pending friend message<small>Correct a mistake before it is sent.</small></span></button>':"")+(upcoming?'<p class="g8-up-next">Up next · '+E(dateText(sd(upcoming)))+'</p>':"")+(primary?sessionCard(primary):'<section class="g8-day-off"><h1>'+((S().rest||{}).active?"Room to rest.":"A little breathing room.")+'</h1><p>No scheduled session on this day.</p>'+link("Plan this day","nav","plan")+mascot("small")+'</section>')+(other.length?'<div class="g8-section-head"><h3>Also on this day</h3></div>'+other.map(s=>'<button class="g8-list-row" data-act="session" data-id="'+E(s.id)+'"><span><strong>'+E(s.name||(routine(s.routine_id)||{}).name)+'</strong><small>'+tm(s.opens_at)+' · '+E(labels[s.state]||s.state)+'</small></span>'+icon("arrow")+'</button>').join(""):"")+(personal.length?'<div class="g8-section-head"><h3>At your own pace</h3><span>Personal</span></div>'+personalRows:"")+'<div class="g8-section-head"><h3>Days you moved</h3>'+link("See progress","nav","progress")+'</div>'+monthGrid()+'<button class="g8-review-link" data-act="weekly"><strong>A week to learn from</strong><span>Review your week and adjust the next one '+icon("arrow")+'</span></button>';
  }
  function plan() { return '<div class="g8-page-heading"><h1>My plan</h1><p>Make it fit your actual week.</p></div><div class="g8-section-head"><h2>Your routines</h2>'+link("Add activity","routine")+'</div>'+routines().filter(r=>!r.archived).map(r=>'<article class="g8-routine"><div class="g8-row"><span class="g8-badge">'+(r.mode==="pledged"?(pledgeActive(r)?"Pledged":"Pledge pending"):"Personal")+(r.flexible?" · Flexible":"")+'</span>'+link("Edit activity","routine",r.id)+'</div><h2>'+E(r.name)+'</h2><p>'+E(r.goal||"")+'</p>'+(r.slots||[]).map(sl=>'<div class="g8-slot"><strong>'+days[sl.day]+'</strong><span>'+E(sl.start)+'–'+E(sl.end)+'</span></div>').join("")+(!r.flexible?button("Edit schedule","schedule",r.id,"outline"):"")+(r.reason?'<blockquote>“'+E(r.reason)+'”</blockquote>':"")+'<div class="g8-row">'+link("Protected rest","rest",r.id)+link("Archive","archive",r.id)+'</div></article>').join("")+'<div class="g8-section-head"><h2>Friend agreements</h2>'+link("Add pledge","agreement")+'</div>'+(agreements().length?agreements().map(g=>'<button class="g8-list-row" data-act="agreement" data-id="'+E(g.id)+'"><span><strong>'+E(g.name)+'</strong><small>'+money(g.amount_rupees)+' per extra miss · '+E(g.recipient_status||g.status)+'</small></span>'+icon("arrow")+'</button>').join(""):'<p class="g8-help">A pledge is optional. Your routines work without it.</p>'); }
  function progress() {
    const done=sessions().filter(s=>s.state==="completed"),personal=done.filter(s=>s.mode==="personal"),pledged=done.filter(s=>s.mode==="pledged");
    return '<div class="g8-page-heading"><h1>Progress</h1><p>Every day has its own story.</p></div><div class="g8-segments"><button data-act="filter" data-id="all" aria-pressed="'+(monthGrid.filter!=="pledged")+'">All activity</button><button data-act="filter" data-id="pledged" aria-pressed="'+(monthGrid.filter==="pledged")+'">Pledged</button></div>'+monthGrid()+'<p class="g8-help">A personal walk and a missed gym session remain separate. Tap a day for its full story.</p><div class="g8-totals"><div><strong>'+pledged.length+'</strong><span>Pledged completed</span></div><div><strong>'+personal.length+'</strong><span>Personal logged</span></div></div>'+button("Review this week","weekly",null,"outline")+'<div class="g8-section-head"><h2>Recent sessions</h2></div>'+sessions().filter(s=>sd(s)<=key(new Date())&&s.state!=="cancelled").slice().sort((a,b)=>String(b.opens_at).localeCompare(a.opens_at)).slice(0,20).map(s=>'<button class="g8-list-row" data-act="session" data-id="'+E(s.id)+'"><span><strong>'+E(s.name||(routine(s.routine_id)||{}).name)+'</strong><small>'+E(sd(s))+' · '+E(labels[s.state]||s.state)+'</small></span>'+icon("arrow")+'</button>').join("")+link("View friend messages","messages"); }
  function you() {
    return '<div class="g8-page-heading"><h1>You</h1><p>Your coach. Your preferences.</p></div>'+providerSettings()+'<form id="g8-settings"><label>Your name<input name="name" required value="'+E(S().name||"")+'" maxlength="80"></label><fieldset><legend>Your coach</legend><div class="g8-characters">'+["bumi","pip","nori"].map(c=>'<label><input type="radio" name="coach_character" value="'+c+'" '+((P().coach_character||"bumi")===c?"checked":"")+'><span class="g8-mascot small" data-character="'+c+'" role="img" aria-label="'+c+'"></span><strong>'+c[0].toUpperCase()+c.slice(1)+'</strong></label>').join("")+'</div></fieldset><label>Voice delivery<select name="voice_style"><option value="warm" '+(P().voice_style!=="energetic"?"selected":"")+'>Warm and reassuring</option><option value="energetic" '+(P().voice_style==="energetic"?"selected":"")+'>Energetic and encouraging</option></select></label><label>Voice preference<select name="voice_gender"><option value="female">Female</option><option value="male" '+(P().voice_gender==="male"?"selected":"")+'>Male</option></select></label>'+button("Choose an actual available voice","voices",null,"outline")+button("Preview speaking","voice-preview",null,"outline")+'<p class="g8-help">Available voices depend on this phone. Preview the actual voice before choosing it.</p><label>Appearance<select name="appearance">'+[["system","Follow phone"],["light","Light"],["dark","Dark"]].map(([v,l])=>'<option value="'+v+'" '+((P().appearance||"system")===v?"selected":"")+'>'+l+'</option>').join("")+'</select></label>'+check("reduced_motion","Reduce animation",P().reduced_motion)+check("large_text","Larger text",P().large_text)+check("mute_coach","Mute spoken coach replies",P().mute_coach)+check("spoken_reminders","Speak reminders when appropriate",P().spoken_reminders)+check("usage_consent","Optional session app-usage totals",P().usage_consent)+'<div class="g8-fields"><label>Quiet hours start<input name="quiet_start" type="time" value="'+E(P().quiet_start||"21:00")+'"></label><label>Quiet hours end<input name="quiet_end" type="time" value="'+E(P().quiet_end||"08:00")+'"></label></div><label>Conversation retention<select name="retention_days">'+[7,30,90].map(n=>'<option value="'+n+'" '+(Number(P().retention_days||30)===n?"selected":"")+'>'+n+' days</option>').join("")+'</select></label><p class="g8-error" role="alert"></p><button class="g8-button primary">Save preferences</button></form><div class="g8-settings-links">'+button("Permissions and reminders","permissions",null,"row")+button("Send a test reminder","reminder-test",null,"row")+button("Set up SIM messaging","sms-setup",null,"row")+button("Save a private backup","export",null,"row")+button("Restore a backup","import",null,"row")+button("Privacy and data","privacy",null,"row")+button("Reset this phone’s data","reset",null,"row danger")+'</div>';
  }
  function check(name,label,on) { return '<label class="g8-check"><input type="checkbox" name="'+name+'" '+(on?"checked":"")+'><span>'+label+'</span></label>'; }
  function providerSettings(){return '<section class="g8-provider-setting" aria-label="Coach connection"><div class="g8-row"><strong data-gnani-mode>'+E(gnaniEnabled()?"GnaniAI":"Offline coach")+'</strong>'+button("GnaniAI settings","gnani-settings",null,"text")+'</div><p class="g8-help" data-gnani-info>'+E(providerInfo())+'</p><p class="g8-help">Manage consent, your private credentials and free-credit limits in Android settings.</p></section>';}
  function coachStatusMarkup(){return '<div class="g8-coach-provider"><strong id="g8-coach-mode">'+providerName(coachMode)+'</strong><p id="g8-coach-notice" class="g8-help" role="status">'+E(coachNotice||providerInfo())+'</p></div>';}
  function open(title,html,cls) {
    returnFocus=document.activeElement; coachOpen=false;
    $("#g8-layer").innerHTML='<div class="g8-overlay"><section class="g8-sheet '+(cls||"")+'" role="dialog" aria-modal="true" aria-label="'+E(title)+'"><div class="g8-sheet-top"><h2>'+E(title)+'</h2><button class="g8-close" data-act="close" aria-label="Close">'+icon("close")+'</button></div><div class="g8-sheet-content">'+html+'</div><p id="g8-sheet-error" class="g8-error" role="alert"></p></section></div>';
    document.body.classList.add("g8-modal"); $("#g8-layer .g8-close").focus();
  }
  function close() {if(coachOpen){cancelCoach();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});}resetVoicePose();voiceState="Ready";coachOpen=false;$("#g8-layer").innerHTML="";document.body.classList.remove("g8-modal");if(returnFocus&&document.contains(returnFocus))returnFocus.focus(); }
  function detail(s) {
    context=s.id;const r=routine(s.routine_id)||{};
    open(s.name||r.name||"Session",'<p>'+E(dateText(sd(s)))+'</p>'+sessionCard(s)+(s.state==="awaiting_response"?'<p class="g8-help">Please respond by '+E(dateText(localDay(s.response_deadline,r.timezone)))+' at '+tm(s.response_deadline,r.timezone)+'.</p>':s.state==="unverified"&&s.review_until?'<p class="g8-help">Review stays open until '+E(dateText(localDay(s.review_until,r.timezone)))+' at '+tm(s.review_until,r.timezone)+'.</p>':"")+((s.history||[]).length?'<h3>Changes</h3>'+s.history.map(h=>'<p class="g8-help">'+E(h.description||h.action||h.type||JSON.stringify(h))+'</p>').join(""):"")+(s.completion_source?'<p class="g8-help">Recorded as '+E(s.completion_source)+'.</p>':"")+(s.mode==="personal"&&s.state==="completed"?button("Undo accidental completion","undo",s.id,"outline"):""));
  }
  function routineForm(id,draft) {
    const r=draft||routine(id)||{name:"",activity:"gym",mode:"personal",flexible:false,slots:[{day:0,start:"17:00",end:"18:00"},{day:2,start:"17:00",end:"18:00"},{day:4,start:"17:00",end:"18:00"}]};
    pendingRoutine=r;
    open(id?"Edit activity":"Make room for movement",'<form id="g8-routine"><input type="hidden" name="id" value="'+E(id||"")+'"><label>Activity name<input name="name" required maxlength="80" value="'+E(r.name)+'" placeholder="Evening gym"></label><label>Activity<select name="activity">'+Object.keys(names).map(k=>'<option value="'+k+'" '+(r.activity===k?"selected":"")+'>'+names[k]+'</option>').join("")+'</select></label><label>How should this fit your week?<select name="mode"><option value="personal" '+(r.mode==="personal"?"selected":"")+'>Personal · Quick Done</option><option value="pledged" '+(r.mode==="pledged"?"selected":"")+'>Pledged · evidence required</option></select></label>'+check("flexible","Flexible, without a scheduled deadline",r.flexible)+'<p class="g8-help">Flexible activities are personal. A pledge needs a concrete schedule and your friend’s acceptance.</p><label>Your goal<input name="goal" maxlength="120" value="'+E(r.goal||"")+'" placeholder="Make time to move three days a week"></label><label>Why it matters to you <span class="g8-muted">(optional)</span><textarea name="reason" maxlength="1000">'+E(r.reason||"")+'</textarea></label><label>For pledged check-ins<select name="verification"><option value="photo">Fresh start and end photos</option><option value="friend" '+(r.verification==="friend"?"selected":"")+'>Gym bans photos · agreed friend confirmation</option></select></label><p class="g8-help">The friend confirmation method needs to be included in the agreement. A missing reply is not verification.</p><h3>Repeating week</h3>'+slotsForm(r.slots||[])+'<label>Smaller personal option in minutes<input name="smaller_minutes" type="number" min="1" max="240" value="'+E(r.smaller_option&&r.smaller_option.minutes||10)+'"></label>'+check("smaller_enabled","Offer a smaller personal activity on a difficult day",r.smaller_option&&r.smaller_option.enabled)+'<p class="g8-help">A smaller personal activity never silently satisfies a different pledged session.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Review activity</button></form>');
    const f=$("#g8-routine");
    const reminder=document.createElement("div");reminder.innerHTML=check("reminders","Remind me about scheduled sessions",r.reminders!==false);f.insertBefore(reminder,f.querySelector(".g8-error"));
    if(id){
      for(const name of ["activity","mode","flexible"])f.elements[name].disabled=true;
      f.querySelectorAll(".g8-slot-editor input,.g8-slot-editor select,.g8-slot-editor button").forEach(n=>n.disabled=true);
      const guidance=document.createElement("div");guidance.innerHTML='<p class="g8-help">Use the schedule editor to change days and times. A different activity or pledge type starts as a new routine. Changes to friend verification apply prospectively and require fresh acceptance.</p>'+(!r.flexible?button("Edit schedule","schedule",id,"outline"):"");f.insertBefore(guidance,f.firstChild);
    }
  }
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
  function scheduleForm(id,sid) {
    const r=routine(id);if(!r)return;
    const s=session(sid),date=s?sd(s):key(new Date(Date.now()+86400000));
    open(s?"Change this session":"Edit schedule",'<form id="g8-schedule"><input type="hidden" name="routine_id" value="'+E(id)+'"><input type="hidden" name="session_id" value="'+E(sid||"")+'"><label>Change<select name="scope"><option value="'+(s?"single":"future")+'">'+(s?"Only this session":"Future sessions from this date")+'</option><option value="weekly">Repeating weekly schedule</option></select></label><label>Date to apply from<input type="date" name="effective_date" value="'+date+'" required></label><div class="g8-fields"><label>Single session start<input name="single_start" type="time" value="'+(s?tm24(s.opens_at,r.timezone):"17:00")+'"></label><label>Single session end<input name="single_end" type="time" value="'+(s?tm24(s.closes_at,r.timezone):"18:00")+'"></label></div><h3>Repeating week</h3>'+slotsForm(r.slots||[])+'<p class="g8-help">Completed history and existing misses stay. Changes to accepted pledge terms require a separate review.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Preview changes</button></form>');
    const f=$("#g8-schedule"),help=document.createElement("p");help.className="g8-help";help.textContent="Times follow "+r.timezone+". An end earlier than the start finishes on the following day.";f.insertBefore(help,f.querySelector(".g8-error"));scheduleVisibility(f);
  }
  function scheduleVisibility(f){const single=f.elements.scope.value==="single";f.querySelector(".g8-fields").hidden=!single;f.querySelector(".g8-slot-editor").hidden=single;f.querySelector("h3").hidden=single;}
  function tm24(t,z) { return new Intl.DateTimeFormat("en-GB",{timeZone:z||undefined,hour:"2-digit",minute:"2-digit",hour12:false}).format(new Date(t)); }
  function recover(s) {context=s.id; const r=routine(s.routine_id)||{}; open("What got in the way?",'<p>'+E(s.name||(routine(s.routine_id)||{}).name)+' · '+E(dateText(sd(s)))+'</p><p>Your explanation stays private.</p><form id="g8-recovery"><input type="hidden" name="session_id" value="'+E(s.id)+'"><label>A reason <span class="g8-muted">(optional)</span><select name="reason"><option value="">Prefer not to say</option><option>Work or study</option><option>Travel</option><option>The time did not fit</option><option>Forgot</option><option>Other</option></select></label>'+button("Move this session","move",s.id,"primary")+button("I’m unwell or feeling low","rest",s.routine_id,"outline")+button("Talk it through","coach",s.id,"outline")+(r.smaller_option&&r.smaller_option.enabled?button("Plan a "+r.smaller_option.minutes+" minute personal option","smaller",s.routine_id,"outline"):"")+(s.state==="awaiting_response"?'<p class="g8-help">Please respond by '+E(dateText(localDay(s.response_deadline,r.timezone)))+' at '+tm(s.response_deadline,r.timezone)+'.</p>':"")+'<p class="g8-help">Skipping follows your agreed allowance. A related message has a five-minute review period before it can send.</p><button type="submit" class="g8-button outline">Review skipping this session</button></form>'); }
  function restForm(id) { open("Make room for rest",'<form id="g8-rest">'+(id?'<input type="hidden" name="routine_id" value="'+E(id)+'">':'<label>Routine<select name="routine_id">'+routines().filter(r=>!r.archived).map(r=>'<option value="'+E(r.id)+'">'+E(r.name)+'</option>').join("")+'</select></label>')+'<label>Protect<select name="sessions"><option value="1">Next session</option><option value="2" selected>Next two sessions</option><option value="3">Next three sessions</option></select></label><label>Or through a date<input name="until_date" type="date"></label><p>These sessions will not count against your allowance or trigger related friend alerts. Your health explanation stays private.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Confirm protected rest</button></form>'+button("Resume this routine","resume-rest",id,"text")); }
  function agreementForm(id) {
    const g=agreement(id);if(g){agreementDetail(g);return;}
    open("A little accountability",'<form id="g8-agreement"><label>Agreement name<input name="name" required maxlength="60" placeholder="My gym commitment"></label><fieldset><legend>Include these scheduled routines</legend>'+routines().filter(r=>!r.archived&&!r.flexible).map(r=>check("routine_ids",E(r.name),false).replace('name="routine_ids"','name="routine_ids" value="'+E(r.id)+'"')).join("")+'</fieldset><label>Allowance arrangement<select name="allowance_mode"><option value="shared">Shared across selected routines</option><option value="separate">Separate allowance for each routine</option></select></label><div class="g8-fields"><label>Allowed misses<input name="allowed_misses" type="number" min="0" max="30" value="2" required></label><label>₹ per extra miss<input name="amount_rupees" type="number" min="1" max="1000000" value="500" required></label></div><label>Period<select name="period"><option value="weekly">Weekly</option><option value="monthly">Monthly</option></select></label><label>Friend’s name<input name="recipient_name" required maxlength="60"></label><label>Friend’s phone with country code<input name="recipient_phone" type="tel" placeholder="+91…" required></label><label>Friend’s UPI ID <span class="g8-muted">(optional)</span><input name="upi_id" maxlength="120" placeholder="Provided by your friend"></label><label>Message preference<select name="notification_mode"><option value="per_miss">Each extra eligible miss</option><option value="digest">Period summary</option></select></label>'+check("positive_summary","Include an optional positive period summary",false)+'<p class="g8-help">Two allowed misses at ₹500 means the third adds ₹500 and the fourth adds another ₹500. No money is moved by Gritfit. Your friend must accept before alerts become active.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Review agreement</button></form>');
  }
  function agreementDetail(g) {
    open(g.name||"Agreement",'<span class="g8-status">'+E(g.recipient_status||g.status)+'</span><p>'+E(g.rule_summary||money(g.amount_rupees)+" per extra miss after "+g.allowed_misses+" allowed "+g.period)+'</p><div class="g8-list-row"><span>Period total</span><strong>'+money(g.period_total)+'</strong></div><p class="g8-help">Friend · '+E(g.recipient_name)+'<br>'+E(g.recipient_phone)+'</p>'+((S().ledger||[]).filter(l=>l.agreement_id===g.id).map(l=>'<div class="g8-list-row"><span>'+E(l.description||l.session_id)+'<small>'+E(l.status||"Recorded")+'</small></span><strong>'+money(l.amount_rupees||l.amount)+'</strong></div>').join("")||'<p class="g8-help">No extra-miss entries recorded.</p>')+button(g.recipient_status==="accepted"?"Prepare a period summary":"Prepare invitation","agreement-action",g.id+"|"+(g.recipient_status==="accepted"?"summary":"invite"),"primary")+button("Set up SIM messaging","sms-setup",null,"outline")+button("Review messages","messages",null,"outline")+button("Review agreement changes","agreement-edit",g.id,"outline")+(g.upi_id?button("Review Settle up","settle",g.id,"outline"):"")+button("Record an external payment","record-payment",g.id,"text")+button("Request mutual closure","agreement-action",g.id+"|close","text")+'<p class="g8-help">The friend can opt out by replying with the agreed STOP command. Reasons, photos, conversation and health details stay private.</p>');
  }
  function messages() {open("Friend messages",(S().outbox||[]).length?(S().outbox||[]).slice().reverse().map(m=>'<article class="g8-message-entry"><span class="g8-status">'+E(m.status)+'</span><p>'+E(m.message||m.body||m.text||"Prepared message")+'</p>'+((m.not_before||m.eligible_at)?'<p class="g8-help">Eligible after '+tm(m.not_before||m.eligible_at)+'.</p>':"")+(!["sent","delivered","cancelled","unknown"].includes(m.status)?button("Cancel this unsent message","cancel-message",m.id,"outline"):"")+'</article>').join(""):'<p>No friend messages have been prepared.</p>');}
  function weekly() {
    const w=S().weekly_review||{},completed=Object.prototype.hasOwnProperty.call(w,"completed")?w.completed:sessions().filter(s=>s.state==="completed").length;
    open("A week to learn from",'<p>'+E(w.summary||"See what worked, then make next week realistic.")+'</p><div class="g8-list-row"><span>Completed sessions</span><strong>'+E(completed)+'</strong></div>'+routines().filter(r=>!r.archived).map(r=>'<div class="g8-list-row"><span><strong>'+E(r.name)+'</strong><small>'+E(r.flexible?"Flexible personal activity":r.mode==="pledged"?"Pledged routine":"Personal routine")+'</small></span>'+link("Adjust next week","schedule",r.id)+'</div>').join("")+(w.return_days!=null?'<p>You returned after '+E(w.return_days)+' days.</p>':"")+'<p class="g8-help">Personal activity and pledged outcomes stay separate. Protected rest is not a failure.</p>'+button("Keep my current plan","keep-week",null,"primary"));
  }
  function coach(id,full) {
    if(pendingCoach&&id&&pendingCoach.sessionId!==id){cancelCoach();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});voiceState="Ready";}
    if(id)context=id;expanded=!!full;const greeting=!coachOpen;
    if(!coachOpen){open("Your coach",'<div id="g8-coach-stage"></div>'+coachStatusMarkup()+'<div id="g8-coach-log" role="log" aria-live="polite"></div><p id="g8-coach-draft" class="g8-coach-draft" aria-label="Draft reply" aria-live="polite" hidden></p><div id="g8-proposal"></div><p id="g8-transcript" class="g8-help"></p><div class="g8-talk-controls">'+button("Tap to talk","talk",null,"primary")+button("Stop voice","stop-voice",null,"outline")+button("Replay reply","replay",null,"text")+'</div><p id="g8-voice-state" class="g8-help" aria-live="polite">Ready</p><form id="g8-chat"><label class="g8-sr" for="g8-chat-input">Message your coach</label><div class="g8-compose"><input id="g8-chat-input" name="text" required maxlength="1000" placeholder="Or type your message…"><button class="g8-button primary" type="submit">Send</button></div></form><div class="g8-coach-chips">'+["What is next?","Move this session","Change my usual schedule","I feel unwell","I feel low","Explain my agreement"].map(t=>'<button data-act="coach-chip" data-id="'+E(t)+'">'+E(t)+'</button>').join("")+'</div>','g8-coach');coachOpen=true;}
    $("#g8-layer .g8-sheet").classList.toggle("expanded",expanded);
    $("#g8-coach-stage").innerHTML='<div class="g8-row">'+mascot("medium")+'<div><h3>'+E((P().coach_character||"bumi").replace(/^./,c=>c.toUpperCase()))+'</h3><p class="g8-help">'+(session(context)?E((routine(session(context).routine_id)||{}).name)+" · "+E(labels[session(context).state]):"Here to help you make the next step fit.")+'</p>'+button(expanded?"Quick panel":"Expand conversation","coach-expand",null,"text")+'</div></div>';
    if(greeting&&!reducedMotion()&&!document.hidden)$("#g8-coach-stage .g8-mascot").classList.add("g8-greeting");
    updateConversation();updateProviderStatus();if(greeting)refreshGnaniStatus();
  }
  function updateConversation() {
    if(!coachOpen)return;
    const log=$("#g8-coach-log"),items=(S().conversation||{}).messages||[];
    const stick=log.scrollHeight-log.scrollTop-log.clientHeight<55;
    const existing=new Set(Array.from(log.children).map(n=>n.dataset.mid));
    items.forEach((m,i)=>{const mid=m.id||String(i);if(existing.has(mid))return;const node=document.createElement("div");node.className="g8-bubble "+(m.role==="user"?"mine":"");node.dataset.mid=mid;node.textContent=m.text||m.body||"";if(m.role!=="user"){const provider=document.createElement("span");provider.className="g8-bubble-provider";provider.textContent=providerName(m.provider);node.appendChild(provider);}log.appendChild(node);});
    if(stick)log.scrollTop=log.scrollHeight;
    const p=(S().conversation||{}).proposal;
    $("#g8-proposal").innerHTML=p?'<div class="g8-proposal"><strong>Review this change</strong><p>'+E(p.description)+'</p>'+button(p.type==="schedule_editor"?"Open schedule editor":"Confirm this change","coach-confirm",p.id,"primary")+'</div>':"";
    voiceFeedback();
  }
  function voiceFeedback(){if(!coachOpen)return;$("#g8-voice-state").textContent=voiceState;const mic=$('[data-act="talk"]');if(mic){mic.textContent=voiceState==="Listening"?"Stop listening":"Tap to talk";mic.setAttribute("aria-pressed",String(voiceState==="Listening"));}all(".g8-mascot").forEach(n=>n.dataset.voice=voiceState);}
  function reducedMotion(){return !!P().reduced_motion||window.matchMedia("(prefers-reduced-motion: reduce)").matches;}
  function resetVoicePose(){all(".g8-mascot").forEach(n=>{n.style.removeProperty("background-position");n.style.removeProperty("transform");n.removeAttribute("data-audio-level");n.classList.remove("g8-greeting");});}
  function audioPose(value){
    if(!coachOpen||document.hidden||voiceState!=="Speaking"||reducedMotion())return;
    const level=Math.max(0,Math.min(1,Number(value)||0)),frame=level<.08?0:level<.35?1:2,poses=["0% 0%","0% 100%","33.3333% 100%"];
    all("#g8-coach-stage .g8-mascot").forEach(n=>{n.dataset.audioLevel=String(frame);n.style.backgroundPosition=poses[frame];n.style.transform="translateY("+(-level*1.2).toFixed(2)+"px) scale("+(1+level*.012).toFixed(3)+")";});
  }
  app.addEventListener("animationend",e=>{if(e.animationName==="g8-hello")e.target.classList.remove("g8-greeting");if(e.animationName==="g8-page-in")e.target.classList.remove("g8-page-enter");});
  async function speak(text,epoch,styleOverride) {if(!text||P().mute_coach||epoch!==undefined&&(epoch!==coachEpoch||!coachOpen||document.hidden))return;lastSpoken=text;lastSpokenStyle=["warm","energetic"].includes(styleOverride)?styleOverride:P().voice_style||"warm";voiceState="Preparing voice";voiceFeedback();try{const r=await native("speak",{text,voice_gender:P().voice_gender||"female",voice_style:lastSpokenStyle,voice_id:P().voice_id||""});if(epoch!==undefined&&epoch!==coachEpoch)return;if(r.gender_guaranteed===false)notice("Playing the available phone voice. Preview other installed choices in You.");}catch(e){if(epoch!==undefined&&(epoch!==coachEpoch||!coachOpen||document.hidden))return;voiceState="Ready";voiceFeedback();notice(e.message,true);}}
  async function chat(text) {
    if(!coachOpen||document.hidden)return;
    if(pendingCoach)cancelCoach();
    const epoch=++coachEpoch,turn={epoch,token:"coach-"+epoch+"-"+Date.now(),requestId:null,sessionId:context};pendingCoach=turn;clearCoachDraft();coachNotice="";voiceState="Responding";resetVoicePose();voiceFeedback();updateProviderStatus();
    const question=document.createElement("div");question.className="g8-bubble mine";question.dataset.pendingTurn=turn.token;question.textContent=text;$("#g8-coach-log").appendChild(question);$("#g8-coach-log").scrollTop=$("#g8-coach-log").scrollHeight;
    try{
      await cancelBarrier;await native("stop_speaking");
      if(pendingCoach!==turn||epoch!==coachEpoch||!coachOpen||document.hidden)return;
      const r=await native("coach_query",{text,session_id:context||undefined,client_turn_id:turn.token});
      if(pendingCoach!==turn||epoch!==coachEpoch||!coachOpen||document.hidden)return;
      const body=responseBody(r);if(!body.state)throw Error("The coach reply did not include your saved conversation.");
      data=body;appearance();coachMode=providerName(body.coach_mode)==="GnaniAI"?"gnani":"offline";coachModeKnown=true;coachNotice=typeof body.coach_notice==="string"?body.coach_notice.slice(0,600):coachMode==="offline"&&gnaniEnabled()?"This reply came from Offline coach. GnaniAI did not provide this answer.":"";pendingCoach=null;clearCoachDraft();all("#g8-coach-log [data-pending-turn]").forEach(n=>n.remove());voiceState="Ready";updateConversation();updateProviderStatus();
      const m=((S().conversation||{}).messages||[]).filter(x=>x.role!=="user").slice(-1)[0];if(m)await speak(m.spoken_text||m.text||m.body,epoch,m.voice_style);
    }catch(e){if(epoch!==coachEpoch||pendingCoach!==turn||!coachOpen||document.hidden)return;pendingCoach=null;clearCoachDraft();coachMode="offline";coachModeKnown=true;coachNotice=e.message||"GnaniAI could not reply. Offline planning is available; check GnaniAI settings before trying again.";voiceState="Ready";voiceFeedback();updateProviderStatus();notice(coachNotice,true);}
  }
  async function mutate(path,body) {await api(path,body);render();}
  function describePlan() {open("Describe your week",'<form id="g8-describe"><label>What would you like to make time for?<textarea name="text" required maxlength="1500" placeholder="Gym Monday, Wednesday and Friday, 5 to 6 pm. Walking whenever I can, personal."></textarea></label><p class="g8-help">We will show editable drafts and ask about missing details. Nothing becomes a pledge without your review.</p><p class="g8-error" role="alert"></p><button class="g8-button primary">Review what I wrote</button></form>');}
  function parsedPlan(result) {parsedDrafts=result.drafts||[];open("What I understood",'<p>'+E(result.understanding||"Review each activity before saving it.")+'</p>'+((result.questions||[]).length?'<ul class="g8-help">'+result.questions.map(q=>'<li>'+E(q)+'</li>').join("")+'</ul>':"")+parsedDrafts.map((r,i)=>'<div class="g8-list-row"><span><strong>'+E(r.name)+'</strong><small>'+E(r.flexible?"Flexible · personal":(r.slots||[]).map(s=>days[s.day]+" "+s.start+"–"+s.end).join(", ")||"Days or time need your input")+'</small></span>'+button("Review","parsed-routine",String(i),"outline")+'</div>').join("")+button("Write another description","describe-plan",null,"text"));}
  function skipDescription(s) {const r=routine(s.routine_id)||{},g=agreements().find(g=>g.id===r.agreement_id||g.routine_ids&&g.routine_ids.includes(r.id));if(!g||g.recipient_status!=="accepted")return "This records the session as skipped. There is no accepted financial agreement for this session. Your reason stays private.";const used=Number(g.miss_count||0),allowed=Number(g.allowed_misses||0);return used<allowed?"This uses one allowed miss. You will have "+Math.max(0,allowed-used-1)+" remaining in this period. Your reason stays private.":"This is beyond your allowance and adds "+money(g.amount_rupees)+" under "+g.name+". The period total becomes "+money(Number(g.period_total||0)+Number(g.amount_rupees))+". The related message can be reviewed for five minutes before it is eligible to send.";}
  function editAgreement(id) {const g=agreement(id);agreementForm();const f=$("#g8-agreement");if(!f||!g)return;const hidden=document.createElement("input");hidden.type="hidden";hidden.name="id";hidden.value=id;f.appendChild(hidden);for(const k of ["name","allowance_mode","allowed_misses","amount_rupees","period","recipient_name","recipient_phone","upi_id","notification_mode"]){if(f.elements[k])f.elements[k].value=g[k]==null?"":g[k];}f.elements.positive_summary.checked=!!g.positive_summary;Array.from(f.querySelectorAll('[name="routine_ids"]')).forEach(n=>n.checked=(g.routine_ids||[]).includes(n.value));const p=document.createElement("p");p.className="g8-help";p.textContent="Accepted terms change prospectively and need fresh friend acceptance. Historical outcomes remain unchanged.";f.insertBefore(p,f.firstChild);}
  function notificationRoute() {const raw=location.hash.slice(1),parts=raw.split("?"),params=new URLSearchParams(parts[1]||"");if(["today","plan","progress","you"].includes(parts[0]))tab=parts[0];const id=params.get("session"),action=params.get("action");if(!id||!session(id))return;context=id;render();if(action==="move")scheduleForm(session(id).routine_id,id);else if(action==="unwell")restForm(session(id).routine_id);else if(parts[0]==="coach")coach(id);else detail(session(id));}
  function confirmPanel(title,text,callback){open(title,'<p>'+E(text)+'</p><button class="g8-button primary" data-act="confirm-callback">Confirm</button>'+button("Go back","close",null,"outline"));confirmPanel.callback=callback;}
  let dateTouch=null;
  app.addEventListener("change",e=>{if(e.target.name==="scope"&&e.target.closest("#g8-schedule"))scheduleVisibility(e.target.form);});
  app.addEventListener("touchstart",e=>{if(e.target.closest(".g8-date-scroll")&&e.touches.length===1)dateTouch={x:e.touches[0].clientX,y:e.touches[0].clientY};else dateTouch=null;},{passive:true});
  app.addEventListener("touchend",e=>{if(!dateTouch)return;const p=e.changedTouches[0],dx=p.clientX-dateTouch.x,dy=p.clientY-dateTouch.y;dateTouch=null;if(Math.abs(dx)>42&&Math.abs(dx)>Math.abs(dy)*1.5){const next=fromKey(day);next.setDate(next.getDate()+(dx<0?1:-1));day=key(next);render();}},{passive:true});
  app.addEventListener("click",async e=>{
    const b=e.target.closest("[data-act]");if(!b)return;const a=b.dataset.act,id=b.dataset.id;
    if(a==="close"){close();return;}
    if(a==="stop-voice"){cancelCoach();voiceState="Ready";resetVoicePose();voiceFeedback();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});return;}
    if(a==="coach-chip"){chat(id);return;}
    if(busy)return;
    if(a==="nav"){nav(id);return;}if(a==="date"){day=id;render();return;}
    busy=true;b.disabled=true;
    try{
      if(a==="describe-plan")describePlan();
      else if(a==="add-slot"){const f=b.closest("form"),fd=new FormData(f);if(fd.getAll("day").length+fd.getAll("extra_slot").length>=28)throw Error("Choose up to 28 weekly sessions.");f.querySelector(".g8-extra-slots").insertAdjacentHTML("beforeend",extraSlot({day:0,start:"19:00",end:"20:00"}));const row=f.querySelector(".g8-extra-slots").lastElementChild;row.querySelector("select").focus();row.scrollIntoView({block:"nearest"});}
      else if(a==="remove-slot"){b.closest(".g8-extra-slot").remove();}
      else if(a==="parsed-routine")routineForm(null,parsedDrafts[Number(id)]);
      else if(a==="agreement-edit")editAgreement(id);
      else if(a==="routine")routineForm(id);
      else if(a==="smaller"){const r=routine(id),sm=r.smaller_option||{};routineForm(null,{name:r.name+" · smaller option",activity:sm.activity||r.activity,mode:"personal",flexible:true,slots:[],goal:"A personal option for "+(sm.minutes||10)+" minutes when it helps",verification:"photo",smaller_option:{enabled:false,minutes:sm.minutes||10}});}
      else if(a==="schedule")scheduleForm(id);
      else if(a==="session")detail(session(id));
      else if(a==="day-detail"){const list=daySessions(id);open(dateText(id),list.length?list.map(s=>'<button class="g8-list-row" data-act="session" data-id="'+E(s.id)+'"><span><strong>'+E(s.name||(routine(s.routine_id)||{}).name)+'</strong><small>'+E(labels[s.state]||s.state)+' · '+E(s.completion_source||s.mode)+'</small></span>'+icon("arrow")+'</button>').join(""):'<p>No activity recorded on this day.</p>');}
      else if(a==="month-prev"||a==="month-next"){month=new Date(month.getFullYear(),month.getMonth()+(a==="month-next"?1:-1),1);render();}
      else if(a==="filter"){monthGrid.filter=id;render();}
      else if(a==="changes"){const s=session(id);open("What needs changing?",button("Move this session","move",id,"primary")+button("Edit the repeating schedule","schedule",s.routine_id,"outline")+button("I need rest","rest",s.routine_id,"outline")+button("Talk it through","coach",id,"outline")+button("Review skipping this session","recover",id,"text"));}
      else if(a==="move"){const s=session(id);scheduleForm(s.routine_id,id);}
      else if(a==="recover")recover(session(id));
      else if(a==="rest")restForm(id);
      else if(a==="resume-rest"){await mutate("/v8/rest",{action:"resume",routine_ids:id?[id]:[]});close();notice("Return plan updated.");}
      else if(a==="done"||a==="flex-done"){const s=a==="done"?session(id):null,r=s?routine(s.routine_id):routine(id);await mutate("/v8/personal/done",{routine_id:r.id,session_id:s&&s.id,date:day,idempotency_key:"done-"+r.id+"-"+(s?s.id:day)+"-"+Date.now()});close();notice("Personal activity logged. Your other sessions are unchanged.");}
      else if(a==="undo"){await mutate("/v8/sessions/action",{session_id:id,action:"undo"});close();notice("Accidental personal log undone.");}
      else if(a==="capture"){const s=session(id),r=routine(s.routine_id)||{};context=id;const phase=s.started_at||s.state==="in_progress"||s.evidence&&s.evidence.start?"end":"start";await native("camera_assess",{window_id:id,activity:r.photo_context||s.activity||r.activity,phase});await api("/v8/state");close();render();}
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
      else if(a==="coach"){coach(id);}
      else if(a==="coach-expand"){expanded=!expanded;$("#g8-layer .g8-sheet").classList.toggle("expanded",expanded);b.textContent=expanded?"Quick panel":"Expand conversation";}
      else if(a==="coach-confirm"){const r=await api("/v8/coach/confirm",{proposal_id:id});if(r.editor&&routine(r.editor.routine_id)){cancelCoach();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});scheduleForm(r.editor.routine_id);const f=$("#g8-schedule");f.elements.scope.value="weekly";scheduleVisibility(f);}else{render();updateConversation();notice("Confirmed change saved.");}}
      else if(a==="talk"){if(pendingCoach)await cancelCoach();const epoch=coachEpoch;if(voiceState==="Listening"){await native("speech_stop");if(epoch===coachEpoch)voiceState="Transcribing";}else{await native("stop_speaking");await native("speech_start");if(epoch!==coachEpoch||!coachOpen||document.hidden){native("speech_cancel").catch(()=>{});return;}voiceState="Listening";submittedSpeech="";}voiceFeedback();}
      else if(a==="replay")await speak(lastSpoken,undefined,lastSpokenStyle);
      else if(a==="gnani-settings"){await native("gnani_settings");await refreshGnaniStatus();}
      else if(a==="voices"&&gnaniEnabled()){open("Preview GnaniAI voices",'<p>Each preview uses your available free credits. Choose voice delivery independently of your character.</p>'+[["female","warm"],["male","warm"],["female","energetic"],["male","energetic"]].map(([gender,style])=>button((gender==="female"?"Female":"Male")+" · "+(style==="warm"?"Warm":"Energetic"),"gnani-voice",gender+"|"+style,"outline")).join("")+button("Installed phone voices","device-voices",null,"text"));}
      else if(a==="voices"||a==="device-voices"){const r=await native("voice_catalog");voices=r.voices||r.available||[];open("Installed phone voices",(gnaniEnabled()?'<p class="g8-help">These are fallback voices for when GnaniAI is off. Manage the active speech mode in GnaniAI settings.</p>':"")+(voices.length?voices.map(v=>button(E(v.label||v.name||v.id),"voice-select",v.id||v.name,"outline")).join(""):'<p>No available English voice was reported. Open phone speech settings to install one. Typed coaching remains available.</p>'));}
      else if(a==="gnani-voice"){const [gender,style]=id.split("|");await mutate("/v8/settings",{voice_gender:gender,voice_style:style});await speak("Hi. Your next step can fit the day you are having. Would half past five this evening work?");}
      else if(a==="voice-select"){await mutate("/v8/settings",{voice_id:id});if(gnaniEnabled())notice("Saved as your phone voice for when GnaniAI is off.");else await speak("Hi. Your next step can fit the day you are having. Would half past five this evening work?");}
      else if(a==="voice-preview"){const f=$("#g8-settings");await native("speak",{text:"Hi. Let’s make this week fit your life. Your session is at half past five this evening. Five hundred rupees applies only under your accepted agreement.",voice_gender:f?f.elements.voice_gender.value:P().voice_gender||"female",voice_style:f?f.elements.voice_style.value:P().voice_style||"warm",voice_id:P().voice_id||""});}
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
    e.preventDefault();const f=e.target,formId=f.getAttribute("id");if(formId==="g8-chat"){const input=f.elements.text,text=input.value.trim();if(text){input.value="";chat(text);}return;}if(!formId||busy)return;busy=true;const submit=f.querySelector('[type="submit"],button:not([type])');if(submit)submit.disabled=true;
    const fd=new FormData(f),get=k=>String(fd.get(k)||"");try{
      if(formId==="g8-describe"){parsedPlan(await api("/v8/parse-plan",{text:get("text")}));}
      else if(formId==="g8-profile"){await api("/auth/local",{name:get("name")});await api("/v8/state");shell();render();}
      else if(formId==="g8-routine"){
        const existing=get("id")?routine(get("id")):null,flexible=existing?existing.flexible:fd.has("flexible"),mode=existing?existing.mode:get("mode"),activity=existing?existing.activity:get("activity");if(flexible&&mode==="pledged")throw Error("A flexible activity stays personal. Choose a concrete schedule to pledge it.");
        pendingRoutine={...(get("id")?{id:get("id")}:{}),name:get("name"),activity,mode,flexible,goal:get("goal"),reason:get("reason"),verification:get("verification"),timezone:existing?existing.timezone:Intl.DateTimeFormat().resolvedOptions().timeZone||"Asia/Kolkata",slots:existing?existing.slots:flexible?[]:readSlots(fd),reminders:fd.has("reminders"),smaller_option:{enabled:fd.has("smaller_enabled"),minutes:Number(get("smaller_minutes")),activity:existing&&existing.smaller_option?existing.smaller_option.activity:activity,pledge_allowed:false}};
        if(!flexible&&!pendingRoutine.slots.length)throw Error("Choose at least one day.");
        confirmPanel("Review your routine",pendingRoutine.name+" · "+(flexible?"flexible personal activity":pendingRoutine.slots.map(s=>days[s.day]+" "+s.start+"–"+s.end).join(", "))+". "+(mode==="pledged"?"Fresh evidence is required. Agreement alerts stay pending until your friend accepts.":"Quick Done records a personal self-report."),async()=>{await mutate("/v8/routines",pendingRoutine);close();nav("plan");notice("Routine saved.");});
      }else if(formId==="g8-schedule"){
        scheduleDraft={routine_id:get("routine_id"),scope:get("scope"),session_id:get("session_id")||undefined,effective_date:get("effective_date"),slots:readSlots(fd)};
        if(scheduleDraft.scope==="single"){const endDate=fromKey(get("effective_date"));if(get("single_end")<get("single_start"))endDate.setDate(endDate.getDate()+1);scheduleDraft.opens_at=get("effective_date")+"T"+get("single_start");scheduleDraft.closes_at=key(endDate)+"T"+get("single_end");}
        const r=await api("/v8/schedule",{...scheduleDraft,preview:true}),p=r.preview||{};
        const count=k=>Array.isArray(p[k])?p[k].length:Number(p[k]||0),summary=(p.summary||"Apply these future schedule changes.")+" Added "+count("added")+", moved "+count("moved")+", removed "+count("removed")+". Effective "+dateText(scheduleDraft.effective_date)+". "+(scheduleDraft.scope!=="single"?scheduleDraft.slots.length+" planned sessions in the repeating week. ":"")+"Completed history stays intact and reminders follow the updated plan.";
        confirmPanel("Review schedule changes",summary,async()=>{await mutate("/v8/schedule",{...scheduleDraft,preview:false});close();nav("plan");notice("Schedule updated.");});
      }else if(formId==="g8-recovery"){const id=get("session_id");confirmPanel("Review skipping this session",skipDescription(session(id)),async()=>{await mutate("/v8/sessions/action",{session_id:id,action:"skip",reason:get("reason")});close();notice("Session outcome recorded.");});}
      else if(formId==="g8-rest"){await mutate("/v8/rest",{action:"start",routine_ids:[get("routine_id")],sessions:Number(get("sessions")),until_date:get("until_date")||undefined});close();notice("Protected rest saved.");}
      else if(formId==="g8-agreement"){
        const payload={...(get("id")?{id:get("id")}:{}),name:get("name"),routine_ids:fd.getAll("routine_ids"),allowance_mode:get("allowance_mode"),allowed_misses:Number(get("allowed_misses")),amount_rupees:Number(get("amount_rupees")),period:get("period"),recipient_name:get("recipient_name"),recipient_phone:get("recipient_phone"),upi_id:get("upi_id"),notification_mode:get("notification_mode"),positive_summary:fd.has("positive_summary"),response_minutes:120,max_reschedules:2};
        if(!payload.routine_ids.length)throw Error("Choose at least one scheduled routine.");
        confirmPanel("Review your agreement",payload.name+". "+payload.allowed_misses+" allowed misses "+payload.period+". Each additional eligible miss adds "+money(payload.amount_rupees)+". "+(payload.allowance_mode==="shared"?"The selected routines share one allowance.":"Each routine has its own allowance.")+" "+payload.recipient_name+" must accept before alerts activate. No money is moved.",async()=>{await mutate("/v8/agreements",payload);close();nav("plan");notice("Agreement saved. Invite your friend from its details.");});
      }else if(formId==="g8-payment"){await mutate("/v8/agreements/action",{agreement_id:get("agreement_id"),action:"record_payment",amount_rupees:Number(get("amount_rupees")),note:get("note")});close();notice("External payment recorded as self-reported.");}
      else if(formId==="g8-chat"){const input=f.elements.text,text=input.value.trim();if(text){input.value="";await chat(text);}}
      else if(formId==="g8-settings"){const p={};for(const name of ["name","coach_character","voice_style","voice_gender","appearance","quiet_start","quiet_end"])p[name]=get(name);for(const name of ["reduced_motion","large_text","mute_coach","spoken_reminders","usage_consent"])p[name]=fd.has(name);p.retention_days=Number(get("retention_days"));await mutate("/v8/settings",p);notice("Preferences saved.");}
      else if(formId==="g8-import"){const file=f.elements.backup.files[0];if(!file||file.size>8000000)throw Error("Choose a Gritfit JSON backup under 8 MB.");const text=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=reject;r.readAsText(file);});const backup=JSON.parse(text);confirmPanel("Replace this phone’s records?","This replaces the workspace with your selected backup. Fresh friend acceptance is required.",async()=>{await mutate("/v8/import",{backup});close();nav("today");});}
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
      if(d.status==="speech_level"){audioPose(d.level);return;}
      if(d.status==="speech_range")return;
      if(d.status==="preparing"){resetVoicePose();voiceState="Preparing voice";}
      else if(d.status==="speaking"){resetVoicePose();voiceState="Speaking";}
      else if(["speech_done","done","error","interrupted","stopped"].includes(d.status)){resetVoicePose();if(["Speaking","Preparing voice"].includes(voiceState))voiceState=d.status==="interrupted"?"Interrupted":"Ready";if(d.status==="error")notice(d.error||"The phone voice could not finish. Your reply is still in the transcript.",true);}
      voiceFeedback();return;
    }
    if(!coachOpen||document.hidden)return;
    if(d.status==="partial"){$("#g8-transcript").textContent=d.text||"";return;}
    if(d.status==="result"&&d.text&&d.text!==submittedSpeech){submittedSpeech=d.text;$("#g8-transcript").textContent=d.text;voiceState="Responding";voiceFeedback();try{await chat(d.text);}catch(error){notice(error.message,true);}}
    else if(d.status==="error"){voiceState="Ready";notice(d.error||"Try again or type your message.",true);}
    else if(d.status==="listening")voiceState="Listening";
    else if(d.status==="processing")voiceState="Transcribing";
    else if(d.status==="stopped"||d.status==="interrupted"){voiceState=d.status==="interrupted"?"Interrupted":"Ready";resetVoicePose();}
    voiceFeedback();
  });
  document.addEventListener("visibilitychange",()=>{if(document.hidden){cancelCoach();native("speech_cancel").catch(()=>{});native("stop_speaking").catch(()=>{});voiceState="Ready";resetVoicePose();voiceFeedback();}else{refreshGnaniStatus();if(data&&!$("#g8-layer .g8-sheet"))api("/v8/state").then(render).catch(()=>{});}});
  document.addEventListener("keydown",e=>{if(e.key==="Escape"&&$("#g8-layer .g8-sheet")){close();e.preventDefault();}if(e.key==="Tab"&&$("#g8-layer .g8-sheet")){const items=all('#g8-layer button:not(:disabled),#g8-layer input:not(:disabled),#g8-layer select,#g8-layer textarea');if(items.length){const first=items[0],last=items[items.length-1];if(e.shiftKey&&document.activeElement===first){last.focus();e.preventDefault();}else if(!e.shiftKey&&document.activeElement===last){first.focus();e.preventDefault();}}}});
  window.addEventListener("hashchange",()=>{if(location.hash.includes("?")){notificationRoute();return;}const next=location.hash.slice(1);if(["today","plan","progress","you"].includes(next)&&next!==tab){tab=next;render();}else if(next==="coach")coach(context);});
  window.addEventListener("gritfit:route",e=>{const d=e.detail||{};context=d.window_id||d.session_id||context;if(d.action==="move"&&session(context))scheduleForm(session(context).routine_id,context);else if(d.action==="unwell")restForm((session(context)||{}).routine_id);else if(d.action==="start"&&session(context))detail(session(context));else if(d.route==="coach")coach(context);});
  window.GritfitV8={refresh:async()=>{await api("/v8/state");render();},openSession:id=>{if(session(id))detail(session(id));}};
  try{await api("/v8/state");shell();render();notificationRoute();refreshGnaniStatus();}catch(e){if(e.status===401){data=null;shell();render();}else{shell();$("#g8-main").innerHTML='<section class="g8-intro"><h1>Your records are still yours.</h1><p>'+E(e.message)+'</p>'+button("Try opening again","reload",null,"primary")+'</section>';const b=$('[data-act="reload"]');if(b)b.addEventListener("click",()=>location.reload());}}
})();

