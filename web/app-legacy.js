const $ = (s, root = document) => root.querySelector(s);
const app = $('#app');
let data, route = location.hash.slice(1) || 'home', busy = false, clockSync = 0;
let recorder, recordingStream, recordingTimeout;
let privacy, disputes, adminAudit;
const onDevice = () => !!data?.on_device || /GritfitLocal/.test(navigator.userAgent);
const profileName = () => state()?.name || 'You';
const paths = {
  arrow: '<path d="m9 5 7 7-7 7"/>',
  person: '<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>',
  home: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 11h18m-12 5h.01M12 16h.01M16 16h.01"/>',
  chat: '<path d="M21 11.5a8.5 8.5 0 0 1-8.5 8.5H4l-2 2V11.5a9.5 9.5 0 0 1 19 0Z"/><path d="M7 10h9M7 14h6"/>',
  activity: '<path d="M3 12h4l3-8 4 16 3-8h4"/>',
  settings: '<path d="m12 3 2 3 3-.5 1 3 3 1v4l-3 1-1 3-3-.5-2 3-2-3-3 .5-1-3-3-1v-4l3-1 1-3 3 .5Z"/><circle cx="12" cy="12" r="3"/>',
  lab: '<path d="M9 3h6m-5 0v6L4 19a1.3 1.3 0 0 0 1 2h14a1.3 1.3 0 0 0 1-2L14 9V3M7 15h10"/>',
  link: '<path d="m10 14 4-4m-6 7-1 1a4 4 0 0 1-6-6l5-5a4 4 0 0 1 6 0m0 10a4 4 0 0 0 6 0l5-5a4 4 0 0 0-6-6l-1 1"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  play: '<path d="m9 5 11 7-11 7Z"/>',
  mic: '<rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3M8 22h8"/>',
  shield: '<path d="m12 2 9 4v6c0 5-9 10-9 10S3 17 3 12V6Z"/><path d="m8 12 3 3 5-6"/>',
  weight: '<path d="m6 6 12 12M3 8l5-5M2 5l3-3M16 21l5-5m-2 6 3-3"/>',
  return: '<path d="m8 4-5 5 5 5M3 9h11a6 6 0 0 1 0 12h-3"/>',
  logout: '<path d="M9 4H4v16h5m5-4 4-4-4-4m-5 4h12"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4"/>',
};
const icon = (name, cls = '') => `<svg class="icon ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name] || paths.activity}</svg>`;
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const state = () => data?.state;
const stillViewing = (page,userId) => !!data?.user?.id && route===page && data.user.id===userId;
const now = () => state()?.demo ? new Date(data.now) : new Date(Date.now() + clockSync);
const zone = () => state()?.commitment?.timezone || 'Asia/Kolkata';
const date = (value, options = {}) => new Intl.DateTimeFormat('en-IN', {timeZone:zone(), ...options}).format(new Date(value));
const dayKey = value => date(value, {year:'numeric',month:'2-digit',day:'2-digit'});
const time = value => date(value, {hour:'numeric',minute:'2-digit'});
const niceDate = value => date(value, {weekday:'short',day:'numeric',month:'short'});
const activeWindow = () => state()?.windows.find(w => w.started_at && w.state !== 'completed' && w.state !== 'cancelled' && new Date(w.grace_deadline) > now()) || state()?.windows.find(w => w.state === 'open') || [...(state()?.windows || [])].reverse().find(w => w.state === 'missed' && new Date(w.grace_deadline) > now() && w.stake_status === 'AUTHORIZED') || state()?.windows.find(w => w.state === 'scheduled');
const brand = `<a class="brand" href="#home" aria-label="Gritfit home">gritfit<span class="brand-dot">.</span></a>`;

async function api(path, options = {}) {
  let result, status;
  if(onDevice()) {
    const request={path,method:options.method||'GET'};
    if(options.body instanceof Blob) {
      const bytes=new Uint8Array(await options.body.arrayBuffer());
      if(bytes.length>2000000)throw new Error('Choose a recording under 2 MB.');
      let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
      request.binary_base64=btoa(binary);request.mime=options.headers?.['Content-Type']||options.body.type;
    } else if(options.body!==undefined)request.body=typeof options.body==='string'?JSON.parse(options.body):options.body;
    const response=await window.GritfitNative.request('api',request);
    result=response.body;status=response.status;
  } else {
    const headers={...(options.body && !(options.body instanceof Blob)?{'Content-Type':'application/json'}:{}),...(data?.csrf?{'X-CSRF-Token':data.csrf}:{}),...options.headers};
    const response=await fetch('/api'+path,{credentials:'same-origin',...options,headers});status=response.status;
    try{result=await response.json();}catch{throw new Error('The app could not read that response. Try again.');}
  }
  if(status>=400 || !Number.isInteger(status)) {
    if(status===401 && !path.startsWith('/auth')){data=undefined;render();}
    throw new Error(typeof result?.detail==='string'?result.detail:'Check the form and try again.');
  }
  return result;
}

function accept(result) { data = result; clockSync = new Date(data.now).getTime() - Date.now(); }
function notify(text, error = false) {
  const toast = $('#toast'); toast.textContent = text; toast.className = error ? 'show error' : 'show';
  clearTimeout(notify.timeout); notify.timeout = setTimeout(() => toast.className = '', error ? 8000 : 4500);
}
function go(next) { if (location.hash === '#' + next) { route = next; render(); } else location.hash = next; }
async function change(path, payload, success) {
  accept(await api(path, {method:'POST', body:JSON.stringify(payload)})); render(); if(success) notify(success);
}
function navItem(id, label, glyph) { return `<a href="#${id}" class="nav-item ${route === id ? 'selected' : ''}" ${route === id ? 'aria-current="page"' : ''}>${icon(glyph)}<span>${label}</span></a>`; }
function shell(content, title) {
  return `<div class="workspace" data-route="${esc(route)}"><aside class="sidebar">${brand}<nav aria-label="Main navigation">${navItem('home','Today','home')}${navItem('schedule','My plan','calendar')}${navItem('activity','Progress','activity')}${navItem('settings','You','person')}</nav><div class="sidebar-bottom"><div class="sidebar-note">${icon('return')}<p>Recovery over streaks.<span>A reason to come back.</span></p></div>${state().demo?'<a class="btn secondary wide" href="#lab">Open demo studio</a>':''}${data.user.admin?'<a class="text-button" href="#admin">Admin review</a>':''}<a class="profile" href="#settings"><span class="avatar">${esc(state().name.slice(0,1).toUpperCase())}</span><span>${esc(state().name)}<small>${state().demo?'Demo workspace':onDevice()?'On this phone':'Personal workspace'}</small></span>${icon('settings')}</a></div></aside><div class="app-main"><header class="topbar"><a class="sport-wordmark" href="#home" aria-label="Gritfit home">gritfit<span>.</span></a><div class="breadcrumb"><strong>${title}</strong></div><div class="top-actions">${interventionWindow()?'<a class="icon-button" href="#coach" aria-label="Open my commitment reminder">'+icon('mic')+'</a>':''}<a href="#settings" class="avatar small" aria-label="Account settings">${esc(state().name.slice(0,1).toUpperCase())}</a></div></header>${state().demo ? `<div class="demo-banner">${icon('lab')} <span>Sample workspace. <strong>${niceDate(data.now)}, ${time(data.now)}</strong></span><a href="#lab">Demo studio</a></div>` : ''}${route==='home'||route==='session'?'':sessionContext()}<main id="main" tabindex="-1" class="content">${content}</main><footer class="app-footer"><span>Recovery over streaks.</span><span>Virtual points · ${onDevice()?'Your data stays on this phone':'Your data stays on this server'}</span></footer></div></div>`;
}
function interventionWindow() {
  if(!state()?.commitment || state().commitment.status!=='active')return null;
  return [...state().windows].reverse().find(w=>w.state==='missed' && w.stake_status==='AUTHORIZED' && new Date(w.grace_deadline)>now() && (['VoiceIntervention','Escalate'].includes(w.recovery_state)||(w.recovery_state==='Recommitted'&&state().interventions.some(i=>i.window_id===w.id))))||null;
}

function sessionContext() {
  const c=state().commitment,w=activeWindow();
  if(!c)return `<div class="session-context"><span>A small commitment is a good place to begin.</span><a href="#new">Make my plan</a></div>`;
  if(c.status!=='active')return `<div class="session-context"><span>Your plan is <strong>${esc(c.status)}</strong>. Come back at your own pace.</span><a href="#settings">My settings</a></div>`;
  if(!w)return '';
  if(w.state==='missed')return `<div class="session-context"><span>A fresh start is still possible. <strong>Recover by ${time(w.grace_deadline)}.</strong></span><a href="#coach">My next step</a></div>`;
  if(w.state==='open')return `<div class="session-context"><span><strong>Your session is open.</strong> ${c.duration_minutes} minutes for yourself.</span><a href="#session" data-action="session" data-id="${esc(w.id)}">Open session</a></div>`;
  return `<div class="session-context"><span>Next up: <strong>${niceDate(w.opens_at)}, ${time(w.opens_at)}</strong></span><a href="#schedule">View my plan</a></div>`;
}
async function loadInsights() {
  const userId=data?.user?.id;if(!stillViewing('activity',userId))return;
  try{const r=await api('/insights');if(!stillViewing('activity',userId))return;const target=$('#account-insights');if(target)target.innerHTML=`<div class="insight-strip"><div><strong>${r.recovered_sessions}</strong><span>Times you came back</span></div><div><strong>${r.median_recovery_minutes===null?'—':r.median_recovery_minutes+'m'}</strong><span>Typical time to return</span></div></div>`;}catch{}
}

function localVoicePanel() {
  const c=state().commitment;
  if(!c)return '';
  if(!state().demo&&!onDevice())setTimeout(loadLocalVoice,0);
  const directRecording=!!(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
  return `<section class="panel voice-panel"><h2>Keep your own voice close.</h2><p>Save a short recording of your reason. Your own words are here whenever you need to hear them.</p><div class="button-row"><button class="btn secondary" data-action="record" ${!c.voice_consent||!directRecording?'disabled':''}>${icon('mic')} <span id="record-label">Record my reason</span></button></div><p id="record-status" class="field-help" role="status">${!c.voice_consent?'Enable recording consent in Settings first.':directRecording?'Record 5–30 seconds. You choose when to allow the microphone.':'Use a recording from your phone below. Direct recording needs a secure connection.'}</p>${state().voice_available?(onDevice()?'<button class="btn secondary" data-action="play">Listen to my recording</button><button class="text-button danger-text" data-action="delete-voice">Delete recording</button>':'<audio controls src="/api/voice" aria-label="Your recorded reason"></audio><button class="text-button danger-text" data-action="delete-voice">Delete recording</button>'):''}${state().demo?'':`<details class="voice-option" ${!directRecording&&c.voice_consent?'open':''}><summary>Use a recording from my phone</summary><p>Get a fresh phrase, say it followed by your saved reason in your phone’s recorder, then choose the file here.</p><button class="btn secondary" data-action="voice-upload-challenge" ${!c.voice_consent?'disabled':''}>Get my recording phrase</button><p id="voice-upload-phrase" class="field-help" role="status"></p><label class="voice-upload">Choose a 5–30 second recording<input id="voice-upload" type="file" accept="audio/*" capture ${!c.voice_consent?'disabled':''}></label></details>${onDevice()?'':`<details class="voice-option"><summary>Generate a reminder in my voice</summary><p>An optional free model on your server checks your spoken phrase and generates your exact saved reason in your voice. Your original recording stays available.</p><p id="local-voice-status" class="field-help">Checking local voice setup…</p><label class="check-label"><input id="own-voice-confirmed" type="checkbox" ${!c.voice_consent?'disabled':''}><span>This is my own voice, and I agree to generate my saved reason.</span></label><div class="button-row"><button class="btn secondary" data-action="local-voice-generate" ${!c.voice_consent||!state().voice_available?'disabled':''}>Generate my voice</button><button class="btn secondary" data-action="local-voice-play" id="local-voice-play" disabled>Listen to generated reason</button></div></details>`}`}</section>`;
}

async function loadLocalVoice() {
  const userId=data?.user?.id;
  if(!stillViewing('coach',userId)||!$('#local-voice-status'))return;
  try {const r=await api('/voice/local');if(!stillViewing('coach',userId)||!$('#local-voice-status'))return;$('#local-voice-status').textContent=r.runtime.configured?(r.runtime.models_ready?'Local models are prepared. Generation may take a few minutes.':'Local voice environment found. Prepare the free models on your server first.'):'Local voice models are optional and need a separate setup on your server. Your original recording works now.';$('#local-voice-play').disabled=!r.voice_ready;}catch(e){if(stillViewing('coach',userId)&&$('#local-voice-status'))$('#local-voice-status').textContent=e.message;}
}
function localWelcome() {
  return `<main id="main" class="local-welcome"><a class="sport-wordmark" href="#home" aria-label="Gritfit">gritfit<span>.</span></a><div class="welcome-emblem">${icon('weight')}</div><h1>A promise<br>worth keeping.</h1><p>Choose your goal, save your reason and make a little room to show up.</p><form id="local-profile-form"><label>What should we call you?<input name="name" required maxlength="80" autocomplete="given-name" placeholder="Your name"></label><p class="form-error" role="alert"></p><button class="btn primary wide" type="submit">Make my commitment ${icon('arrow')}</button></form><p class="welcome-privacy">No account. No card. Your plan stays on this phone.</p></main>`;
}
function localYouPage() {
  const s=state(),c=s.commitment;
  return `<div class="you-heading"><div class="you-avatar">${esc(s.name.slice(0,1).toUpperCase())}</div><div><span>Your space</span><h1>${esc(s.name)}</h1></div></div><section class="panel you-plan"><span>My commitment</span><h2>${esc(c?.goal||'Start with one small goal.')}</h2><a href="#${c?'schedule':'new'}" class="text-button">${c?'View my plan & stake':'Make my commitment'} ${icon('arrow')}</a></section><section class="panel phone-tools"><div class="section-head"><h2>Your phone</h2>${icon('person')}</div><p>Choose the permissions and reminders that fit your routine.</p><div class="button-row"><button class="btn secondary" data-action="android-permissions">Permissions & reminders</button><button class="btn secondary" data-action="android-sync">Sync activity</button></div><a class="text-button" href="#integrations">Connected apps & data ${icon('arrow')}</a></section>${c?localVoicePanel():''}<details class="panel personal-settings"><summary>My profile & boundaries</summary><form id="settings-form"><label>Your name<input name="name" value="${esc(s.name)}" required maxlength="80" autocomplete="given-name"></label>${c?`<label class="check-label"><input name="voice_consent" type="checkbox" ${c.voice_consent?'checked':''}><span>Save and replay my own voice.<small>Turning this off deletes your recordings.</small></span></label><label class="check-label"><input name="usage_consent" type="checkbox" ${c.usage_consent?'checked':''}><span>Use app-time reports for my session windows.<small>Screen content is never read.</small></span></label><label class="check-label"><input name="gym_checkin_consent" type="checkbox" ${c.gym_checkin_consent?'checked':''}><span>Accept attendance records from a connected gym.</span></label><label>Voice language<select name="voice_language"><option value="en-IN" ${s.voice_language!=='hi-IN'?'selected':''}>English</option><option value="hi-IN" ${s.voice_language==='hi-IN'?'selected':''}>Hindi</option></select></label><label>Distraction threshold (% of session)<input name="distraction_threshold_percent" type="number" min="10" max="100" value="${c.distraction_threshold_percent||50}" required><small>Only complete reports can contribute to a missed pattern.</small></label>`:''}<p class="form-error" role="alert"></p><button class="btn secondary" type="submit">Save my settings</button></form></details>${c?`<section class="panel pause-plan"><h2>${c.status==='active'?'Need a little space?':c.status==='paused'?'Ready to return?':'A fresh commitment'}</h2><p>${c.status==='active'?'Pause when you need to. Outstanding virtual holds are released.':c.status==='paused'?'Your reason is here when you are ready to resume.':'Choose a goal that fits your next chapter.'}</p><div class="button-row">${c.status==='cancelled'?'<a class="btn secondary" href="#new">Make a new commitment</a>':`<button class="btn secondary" data-action="${c.status==='active'?'pause':'resume'}">${c.status==='active'?'Pause my plan':'Resume my plan'}</button><button class="text-button danger-text" data-action="cancel-commitment">End this commitment</button>`}</div></section>`:''}<section class="panel backup-panel"><h2>Your progress belongs to you.</h2><p>Keep a private backup when changing phones. Restoring a backup replaces the plan currently on this phone.</p><a href="/api/export" class="btn secondary" download>${icon('download')} Save my backup</a><label class="restore-backup">Restore a Gritfit backup<input id="restore-backup" type="file" accept="application/json,.json"></label><p class="backup-note">Backups may contain your saved voice. Keep the file private.</p></section><section class="panel local-data"><h2>Stored on this phone.</h2><p>Your plan runs here, without a laptop or paid service.</p><div class="legal-links"><a href="/assets/privacy.html" target="_blank" rel="noopener">Privacy</a><a href="/assets/terms.html" target="_blank" rel="noopener">Virtual stake terms</a></div><button class="text-button danger-text" data-action="delete-account">Reset Gritfit on this phone</button></section>`;
}
function localConnectionsPage() {
  return `<div class="page-heading"><div><h1>Phone & apps</h1><p>Connect activity to the commitment you made.</p></div></div><section class="panel phone-tools"><div class="section-head"><h2>Activity access</h2>${icon('link')}</div><p>Allow app-time reports and exercise records in your phone settings, then sync when you want to update your sessions.</p><div class="button-row"><button class="btn primary" data-action="android-permissions">Choose permissions</button><button class="btn secondary" data-action="android-sync">Sync now</button></div><p class="field-help">Exercise records depend on a compatible Health Connect app and fitness app. App-time totals cannot distinguish Reels or Shorts within an app.</p></section><section class="panel"><h2>Reminders that respect your day.</h2><p>Gritfit reminds you when a missed pattern needs attention. Your saved reason stays yours. Notifications depend on your phone permissions and background settings.</p><button class="btn secondary" data-action="android-permissions">Reminder settings</button></section><a href="#settings" class="text-button">Back to You</a>`;
}
function auth(mode = 'register') {
  if(onDevice())return localWelcome();
  if (mode === 'recover') return `<main class="auth-page"><div class="auth-intro">${brand}<div class="intro-content"><h1>Find your way back.</h1><p>Your private recovery code restores access without an email service.</p></div></div><div class="auth-panel"><div class="auth-box"><h2>Recover your account</h2><p>Use the code you saved in account settings. It works once. After resetting, sign in and create a new code.</p><form id="recover-form"><label>Email<input name="email" type="email" required autocomplete="email"></label><label>Recovery code<input name="recovery_code" required maxlength="128" autocomplete="off" spellcheck="false"></label><label>New password<input name="password" type="password" required minlength="8" maxlength="128" autocomplete="new-password"></label><p class="form-error" role="alert"></p><button class="btn primary wide" type="submit">Reset my password</button></form><button class="text-button" data-action="auth-switch" data-mode="login">Back to sign in</button></div></div></main>`;
  return `<main id="main" class="auth-page"><div class="auth-intro">${brand}<div class="intro-content"><div class="intro-mark">${icon('return')}</div><h1>Your next session<br>is a fresh start.</h1><p>You don't need a perfect streak.<br>Just a reason to come back.</p><div class="intro-steps"><div>${icon('calendar')}<span>Make a commitment that fits your life.</span></div><div>${icon('mic')}<span>Keep your own reason close.</span></div><div>${icon('return')}<span>Find your way back after a missed day.</span></div></div></div><span class="intro-footer">A little accountability. A lot of room to be human.</span></div><div class="auth-panel"><div class="auth-box"><span class="pill green">${icon('shield')} Your space to start again. Free to use.</span><h2>${mode==='login'?'Welcome back.':'Make room for your comeback.'}</h2><p>${mode==='login'?'Your commitment is right where you left it.':'Start your own plan, or explore the complete recovery loop in the demo.'}</p><form id="auth-form" data-mode="${mode}">${mode==='register'?'<label>Your name<input name="name" autocomplete="name" required maxlength="80" placeholder="What should we call you?"></label>':''}<label>Email address<input name="email" type="email" autocomplete="email" required placeholder="you@example.com"></label><label>Password<input name="password" type="password" minlength="8" maxlength="128" autocomplete="${mode==='login'?'current-password':'new-password'}" required placeholder="At least 8 characters"></label><p id="form-error" class="form-error" role="alert"></p><button class="btn primary wide" type="submit">${mode==='login'?'Sign in':'Create my account'}</button></form><p class="auth-switch">${mode==='login'?'New to Gritfit?':'Already have an account?'} <button class="text-button" data-action="auth-switch" data-mode="${mode==='login'?'register':'login'}">${mode==='login'?'Create an account':'Sign in'}</button></p><button class="text-button" data-action="auth-switch" data-mode="recover">Forgot your password? Use a recovery code</button><div class="or"><span>or take a look around</span></div><button class="btn secondary wide" data-action="demo">${icon('play')} Explore the live demo</button><p class="fine-print"><a href="/assets/privacy.html" target="_blank" rel="noopener">Privacy policy</a> · <a href="/assets/terms.html" target="_blank" rel="noopener">Virtual stake terms</a></p><p class="fine-print">Local accounts use this server's database. No verification email is sent. Demo accounts expire after 24 hours.</p></div></div></main>`;
}
function empty() {
  return `<div class="page-heading"><div><h1>A good place to start.</h1><p>Your next chapter begins with one small commitment.</p></div><span class="pill green">${icon('sun')} Your own pace</span></div><section class="welcome-panel"><div class="welcome-art">${icon('weight')}</div><h2>What are you showing up for?</h2><p>Pick your days, set a small virtual stake, and save the reason that makes it matter. We'll help you come back when life gets in the way.</p><a href="#new" class="btn primary">Create my first commitment</a><div class="welcome-details"><span>${icon('shield')} Virtual points, no real charges</span><span>${icon('return')} A 24-hour recovery window</span></div></section>`;
}
function weekStrip() {
  const start = new Date(now()); const weekday = Number(new Intl.DateTimeFormat('en-US',{timeZone:zone(),weekday:'short'}).format(start).replace(/Mon/,'1').replace(/Tue/,'2').replace(/Wed/,'3').replace(/Thu/,'4').replace(/Fri/,'5').replace(/Sat/,'6').replace(/Sun/,'7'));
  start.setUTCDate(start.getUTCDate() - weekday + 1);
  return `<div class="week-strip">${Array.from({length:7},(_,i) => {
    const d = new Date(start); d.setUTCDate(d.getUTCDate()+i); const key=dayKey(d); const w=state().windows.find(x=>dayKey(x.opens_at)===key); const today=key===dayKey(now());
    const status=w?.state==='completed'?'Done':w?.state==='missed'?'Recovery':w?.state==='open'?'Today':w?.state==='scheduled'?'Planned':'Rest day';
    return `<div class="week-day ${today?'today':''} ${w?.state==='completed'?'done':''}"><span>${date(d,{weekday:'short'})}</span><strong>${date(d,{day:'numeric'})}</strong><div class="day-mark">${w?.state==='completed'?icon('check'):w && w.state!=='cancelled'?icon('weight'):'<span class="rest-dot"></span>'}</div><small>${status}</small></div>`;
  }).join('')}</div>`;
}
function reasonCard() {
  const c=state().commitment;
  return `<section class="reason-card"><div class="section-head"><h2>Your reason</h2>${icon('mic')}</div><blockquote>“${esc(c.reason)}”</blockquote><p class="reason-credit">Your words. Your reminder.</p><button class="btn reason-btn" data-action="play">${icon('play')} ${state().voice_available?'Hear my own voice':state().demo?'Preview in device voice':'Record my reason'}</button><small>${state().voice_available?'Your original recording, saved by you.':state().demo?'Demo preview uses the device’s standard voice.':'A recording of you, just for you.'}</small></section>`;
}
function sessionCard(w) {
  if (!w) return `<section class="session-card"><h2>Your next step is a little rest.</h2><p>More sessions will appear as your plan moves forward.</p><a href="#schedule" class="btn secondary">View my plan</a></section>`;
  const c=state().commitment, isRecovery=w.state==='missed'; const available=now()>=new Date(w.opens_at) && now()<=new Date(w.grace_deadline);
  return `<section class="session-card ${isRecovery?'recovery':''}"><div class="session-copy"><span class="pill ${isRecovery?'amber':'green'}">${icon(isRecovery?'return':'clock')} ${isRecovery?'Room for a comeback':w.state==='open'?'Your session is open':'Your next session'}</span><h2>${isRecovery?'A missed day isn’t the end.':esc(c.goal)}</h2><p>${isRecovery?'Your reason is still here. Take a little time for yourself and turn this into a recovery.':'Just '+c.duration_minutes+' minutes to keep a promise to yourself.'}</p><div class="session-meta"><span>${icon('calendar')}${niceDate(w.opens_at)}</span><span>${icon('clock')}${time(w.opens_at)} · ${c.duration_minutes} min</span></div><div class="button-row"><button class="btn primary" data-action="session" data-id="${w.id}" ${!available?'disabled':''}>${icon(w.started_at?'clock':'play')} ${w.started_at?'Continue session':isRecovery?'Start a recovery session':'Start my session'}</button>${isRecovery && w.recovery_state!=='Recommitted'?`<button class="text-button" data-action="recommit" data-id="${w.id}">I'm coming back</button>`:''}</div>${!available?`<small>Opens ${niceDate(w.opens_at)} at ${time(w.opens_at)}.</small>`:''}</div><div class="session-visual" aria-hidden="true"><div class="weight-disc">${icon('weight')}</div><span>SHOW UP<br>FOR YOU.</span></div><div class="session-bottom">${icon('shield')} <span><strong>${w.stake} virtual points held</strong> · Released when this session is completed</span>${isRecovery?`<span>Recovery until ${time(w.grace_deadline)}, ${niceDate(w.grace_deadline)}</span>`:''}</div></section>`;
}
function overview() {
  const s=state(),c=s.commitment;if(!c)return empty();
  const pending=activeWindow(),pattern=interventionWindow();
  const weekday=new Intl.DateTimeFormat('en-US',{timeZone:zone(),weekday:'short'}).format(now());
  const monday=new Date(now());monday.setUTCDate(monday.getUTCDate()-['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].indexOf(weekday));
  const days=new Set(Array.from({length:7},(_,i)=>{const d=new Date(monday);d.setUTCDate(d.getUTCDate()+i);return dayKey(d);}));
  const completed=s.windows.filter(w=>w.state==='completed'&&w.verified_at&&days.has(dayKey(w.opens_at)));
  const recovered=completed.filter(w=>w.recovered);
  const available=pending&&pending.stake_status==='AUTHORIZED'&&now()>=new Date(pending.opens_at)&&now()<=new Date(pending.grace_deadline);
  const seconds=pending?.started_at?Math.max(0,Math.ceil((new Date(pending.started_at).getTime()+c.duration_minutes*60000-now().getTime())/1000)):c.duration_minutes*60;
  const clock=String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0');
  return `<div class="today-heading"><div><span>${date(now(),{weekday:'long',day:'numeric',month:'long'})}</span><h1>Today</h1></div><a class="icon-button" href="#schedule" aria-label="View my plan">${icon('calendar')}</a></div>${c.status!=='active'?`<div class="notice">Your plan is ${esc(c.status)}. <a href="#settings">Manage my plan</a></div>`:''}<div class="sport-today-grid"><div class="sport-today-main"><section class="workout-hero"><div class="workout-tabs"><span class="current">${pending?.state==='missed'?'Recovery session':pending?.state==='open'?'Your session is open':'Next workout'}</span><a href="#schedule">My plan</a></div><div class="workout-clock" id="today-timer" aria-label="Session time">${clock}</div><div class="workout-unit">${pending?.started_at?'remaining':'minutes for yourself'}</div><h2>${esc(c.goal)}</h2><p class="workout-schedule">${pending?niceDate(pending.opens_at)+' at '+time(pending.opens_at):'Take a rest. Your next session will appear here.'}</p><div class="workout-actions">${pending?`<button class="btn primary" data-action="session" data-id="${esc(pending.id)}" ${!available?'disabled':''}>${icon(pending.started_at?'clock':'play')} ${pending.started_at?'Continue workout':pending.state==='missed'?'Start recovery':'Start workout'}</button>`:'<a class="btn secondary" href="#schedule">View my plan</a>'}</div><a class="workout-stake" href="#schedule">${icon('shield')}<span><strong>${pending?pending.stake:c.stake} virtual points</strong> ${pending?.stake_status==='AUTHORIZED'?'held for this session':'per session'}</span></a>${pending?.state==='missed'?`<p class="workout-deadline">Room to recover until ${niceDate(pending.grace_deadline)}, ${time(pending.grace_deadline)}.</p>`:''}</section><section class="panel sport-week"><div class="section-head"><h2>This week</h2><span>${c.days.length} sessions planned</span></div>${weekStrip()}<div class="consistency-row"><span><strong>${completed.length}</strong> completed</span><span><strong>${recovered.length}</strong> recovered</span><a href="#activity">View progress</a></div></section><div class="sport-small-stats"><a class="sport-stat" href="#activity">${icon('check')}<strong>${completed.length}<small> / ${c.days.length}</small></strong><span>Sessions this week</span></a><a class="sport-stat" href="#activity">${icon('return')}<strong>${recovered.length}</strong><span>Times you came back</span></a></div></div><aside class="sport-today-side">${reasonCard()}${pattern?`<section class="panel commitment-reminder"><span class="reminder-mark">${icon('mic')}</span><h2>Come back to your commitment.</h2><p>A missed pattern has shown up. Listen to the reason you saved, then choose your next step.</p><a class="btn primary" href="#coach">Open my reminder</a></section>`:''}<a class="plan-link" href="#schedule"><span>${icon('shield')} Your commitment & virtual stake</span>${icon('arrow')}</a></aside></div>`;
}

function commitmentForm() {
  return `<div class="page-heading"><div><h1>A commitment that fits your life.</h1><p>Keep it small enough to start. Meaningful enough to return to.</p></div></div><form id="commitment-form" class="panel form-panel"><div class="form-section"><h2>What will you make time for?</h2><label>Your goal<input name="goal" required minlength="3" maxlength="120" value="Show up for strength training" placeholder="e.g. Go for an evening walk"></label><label>Why does this matter to you?<textarea name="reason" required minlength="8" maxlength="1000" rows="3" placeholder="In your own words. What would you like to feel, do, or become?"></textarea></label></div><div class="form-section"><h2>Make a little room in your week.</h2><fieldset><legend>Your session days</legend><div class="day-picker">${['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map((d,i)=>`<label><input name="days" value="${i}" type="checkbox" ${[0,2,4].includes(i)?'checked':''}><span>${d}</span></label>`).join('')}</div></fieldset><div class="form-grid"><label>Start time<input name="time" type="time" value="18:00" required></label><label>Session length<select name="duration_minutes"><option value="10">10 minutes</option><option value="20">20 minutes</option><option value="30" selected>30 minutes</option><option value="45">45 minutes</option><option value="60">60 minutes</option></select></label><label>Timezone<select name="timezone"><option value="Asia/Kolkata">India · Asia/Kolkata</option><option value="Europe/London">London · Europe/London</option><option value="America/New_York">New York · America/New_York</option><option value="America/Los_Angeles">Los Angeles · America/Los_Angeles</option><option value="UTC">UTC</option></select></label><label>Virtual points per session<input name="stake" type="number" min="0" max="1000" step="10" value="100" required></label></div><p class="field-help">Points are symbolic. No card, bank account or real payment is involved. Each session has its own stake.</p></div><div class="form-section"><h2>You're in control.</h2><label class="check-label"><input name="voice_consent" type="checkbox"><span>Save and replay a recording of my own reason.<small>Optional. No cloning in local mode. You can delete it at any time.</small></span></label><label class="check-label"><input name="usage_consent" type="checkbox"><span>Allow distraction-time reports for my sessions.<small>Optional. Manual reports are unverified and never trigger a voice intervention on their own.</small></span></label><label>Distraction threshold (% of session)<input name="distraction_threshold_percent" type="number" min="10" max="100" step="1" value="50" required><small>Escalation considers complete connected usage above this share of the session. Partial reports do not trigger it.</small></label><label class="check-label"><input name="gym_checkin_consent" type="checkbox"><span>Accept signed attendance or QR records from my gym partner.<small>Optional. A partner must be connected by the server operator before it can send records.</small></span></label><p class="field-help">After a missed session, you have 24 hours to recover. A promise alone keeps points held. Completion releases them. A forfeit requires an unanswered intervention, expired grace, and three attempts across two channels. You can pause at any time.</p></div><p id="form-error" class="form-error" role="alert"></p><button class="btn primary" type="submit">Save my commitment</button></form>`;
}
const eventTitle = type => ({'commitment.created':'A promise to yourself','window.opened':'Time for a little movement','window.missed':'A new chance to come back','checkin.verified':'You showed up','stake.forfeited':'Virtual stake settled','commitment.recommitted':'You’re coming back','intervention.offered':'Your reason is here','session.started':'Your session has started','demo.reset':'A fresh demo','usage.received':'Distraction signal received'}[type] || type.split('.').join(' ').replace(/^./,c=>c.toUpperCase()));
function schedulePage() {
  if(!state().commitment) return commitmentForm();
  const c=state().commitment;
  return `<div class="page-heading"><div><h1>My plan. My own pace.</h1><p>${esc(c.goal)} · ${c.days.length} times a week · ${c.time} · ${esc(c.timezone)}</p></div><span class="pill ${c.status==='active'?'green':'amber'}">${esc(c.status)}</span></div><section class="panel plan-contract"><div class="section-head"><h2>My commitment</h2><span class="pill subtle">Virtual stake</span></div><blockquote>“${esc(c.reason)}”</blockquote><div class="plan-stake"><strong>${c.stake}</strong><span>virtual points per session</span></div><p>Points are held for each planned session. A promise alone does not complete a workout. Your activity source is recorded when a session is completed.</p><a class="text-button" href="#settings">Manage my commitment</a></section><section class="panel schedule-panel"><div class="section-head"><h2>Your sessions</h2><span class="muted">Next two weeks</span></div><div class="session-list">${state().windows.map(w=>`<div class="session-row"><div class="date-tile"><span>${date(w.opens_at,{month:'short'})}</span><strong>${date(w.opens_at,{day:'numeric'})}</strong></div><div class="session-row-info"><strong>${esc(c.goal)}</strong><span>${niceDate(w.opens_at)} · ${time(w.opens_at)} · ${c.duration_minutes} min</span><small>${w.verification?esc(w.verification):w.state==='missed'?'Recovery until '+niceDate(w.grace_deadline)+', '+time(w.grace_deadline):w.stake+' virtual points per session'}</small></div><span class="pill ${w.state==='completed'?'green':w.state==='missed'?'amber':'subtle'}">${w.state==='completed'?(w.recovered?'Recovered':'Completed'):esc(w.state)}</span>${['open','missed'].includes(w.state) && new Date(w.grace_deadline)>now()?`<button class="btn secondary compact" data-action="session" data-id="${w.id}">${w.started_at?'Continue':'Start'}</button>`:''}</div>`).join('')}</div></section>`;
}
function coachPage() {
  if(!interventionWindow())return `<div class="page-heading"><div><h1>Your reason is here.</h1><p>Gritfit steps in when a missed pattern needs attention. Your commitment stays close every day.</p></div></div><div class="quiet-coach">${state().commitment?reasonCard():empty()}<a class="btn secondary" href="#home">Back to Today</a></div>`;
  return `<div class="page-heading"><div><h1>Come back to your commitment.</h1><p>A missed pattern is a chance to reconnect with the reason you saved.</p></div><span class="pill green">${icon('chat')} Your recovery coach</span></div><div class="coach-layout"><section class="panel conversation"><div class="conversation-head"><span class="coach-avatar">${icon('chat')}</span><div><h2>Your recovery coach</h2><span>Your saved reason. Your next step.</span></div></div><div class="messages" id="messages" role="log" aria-label="Coach conversation">${state().messages.length?state().messages.map(m=>`<div class="message ${m.direction==='inbound'?'from-you':'from-coach'}"><span>${m.direction==='inbound'?'You':'Gritfit coach'}</span><p>${esc(m.body)}</p><time>${time(m.created_at)}</time></div>`).join(''):'<div class="message from-coach"><span>Gritfit coach</span><p>Start with your reason. What would showing up for yourself make possible?</p></div>'}</div><form id="message-form"><label class="sr-only" for="message-input">Message your coach</label><input id="message-input" name="text" maxlength="1000" required placeholder="What's on your mind?" autocomplete="off"><button class="btn primary" type="submit">Send</button></form><p class="conversation-note">A message alone does not complete a session or release points.</p></section><aside>${state().commitment?reasonCard():''}${localVoicePanel()}</aside></div>`;
}
function recordDay(value) {
  const parts=new Intl.DateTimeFormat('en-GB',{timeZone:zone(),year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date(value));
  const part=type=>parts.find(p=>p.type===type).value;
  return `${part('year')}-${part('month')}-${part('day')}`;
}
function progressHeatmap() {
  const today=recordDay(now()),base=new Date(today+'T12:00:00Z');
  base.setUTCDate(base.getUTCDate()-((base.getUTCDay()+6)%7)-35);
  const days=Array.from({length:42},(_,i)=>{const day=new Date(base);day.setUTCDate(day.getUTCDate()+i);const key=day.toISOString().slice(0,10);const windows=state().windows.filter(w=>recordDay(w.opens_at)===key);const completed=windows.filter(w=>w.state==='completed'&&w.verified_at);const missed=windows.some(w=>w.state==='missed');const planned=windows.some(w=>['scheduled','open'].includes(w.state));const status=completed.length?'done':missed?'missed':planned?'planned':'empty';return {day,key,completed:completed.length,status,label:completed.length?completed.length+' completed session'+(completed.length>1?'s':''):missed?'Missed session':planned?'Planned session':'No saved session'};});
  const total=days.reduce((sum,d)=>sum+d.completed,0);
  return `<section class="sport-progress"><div class="sport-progress-head"><h2>Your consistency</h2><span>6 weeks at a glance</span></div><div class="sport-total"><strong>${total}</strong><span>Sessions completed</span><small>Every return counts.</small></div><div class="heatmap-weekdays" aria-hidden="true">${['M','T','W','T','F','S','S'].map(d=>'<span>'+d+'</span>').join('')}</div><ol class="session-heatmap" aria-label="Recorded sessions over six weeks">${days.map(d=>`<li class="heatmap-day ${d.status} ${d.key===today?'current':''} ${d.key>today?'future':''}" title="${d.key}: ${esc(d.label)}" aria-label="${d.key}: ${esc(d.label)}">${d.day.getUTCDate()}</li>`).join('')}</ol><div class="heatmap-legend"><span><i class="done"></i>Completed</span><span><i class="missed"></i>Missed</span><span><i></i>No record</span></div><p class="sport-progress-note">Based on your saved session records. The source of each completion is shown below.</p></section>`;
}
function activityPage() {
  setTimeout(loadInsights,0);
  setTimeout(loadDisputes,0);
  const reviewable=state().windows.filter(w=>['completed','missed','cancelled'].includes(w.state));
  return `<div class="page-heading"><div><h1>Every step has a story.</h1><p>A transparent record of what happened, and why.</p></div><a class="btn secondary compact" href="/api/export" download>${icon('download')} Export my data</a></div>${progressHeatmap()}<div id="account-insights" aria-live="polite"></div><details class="notice evidence-note"><summary>How your sessions are recorded</summary><p><strong>Self-report:</strong> a claim you made; it never verifies a workout or releases points. <strong>Session timer:</strong> records elapsed app time, not the exercise itself. <strong>Health Connect or Android:</strong> permission-based device evidence with limited assurance. <strong>Signed partner attendance:</strong> a distinct gym check-in source. The recorded source is shown in your history.</p></details><section class="panel"><div class="section-head"><h2>Recovery decisions</h2><span class="pill subtle">Local rules engine</span></div>${state().agent_runs.length?state().agent_runs.slice().reverse().map(r=>`<article class="decision-row"><span class="decision-icon">${icon('shield')}</span><div><h3>${esc(r.action.replaceAll('_',' '))}</h3><p>${esc(r.rule)}</p><small>${esc(r.event)} · ${niceDate(r.created_at)}, ${time(r.created_at)}</small></div></article>`).join(''):'<p class="empty-copy">Your first recovery decision will appear here when a session opens or you check in.</p>'}</section><section class="panel activity-panel"><div class="section-head"><h2>Event history</h2><span class="muted">${state().events.length} recorded events</span></div>${state().events.slice().reverse().map(e=>`<div class="event-row"><span class="event-dot"></span><div><strong>${esc(eventTitle(e.type))}</strong><p>${esc(e.detail)}</p><small>${niceDate(e.created_at)}, ${time(e.created_at)}</small></div></div>`).join('') || '<p class="empty-copy">Your first small step will appear here.</p>'}</section>${state().demo?'':`<section class="panel dispute-panel"><div class="section-head"><h2>Ask us to review a session</h2><span class="pill subtle">No automatic stake changes</span></div><p>If a record looks wrong, tell us which session and what happened. A review request never changes workout evidence or virtual points by itself.</p><form id="dispute-form"><label>Session<select name="window_id" required>${reviewable.length?reviewable.map(w=>`<option value="${esc(w.id)}">${niceDate(w.opens_at)} · ${esc(w.state)}</option>`).join(''):'<option value="">No sessions to review yet</option>'}</select></label><label>What should we review?<textarea name="reason" minlength="8" maxlength="1000" required placeholder="Describe the record or issue"></textarea></label><p class="form-error" role="alert"></p><button class="btn secondary" type="submit" ${reviewable.length?'':'disabled'}>Submit review request</button></form><div class="section-head dispute-list-head"><h3>Your requests</h3></div><div id="disputes-list" aria-live="polite"><p class="empty-copy">Loading requests…</p></div></section>`}`;
}
async function loadDisputes() {
  const userId=data?.user?.id;
  if(!stillViewing('activity',userId)||state().demo||!$('#disputes-list')) return;
  try {
    const response=await api('/disputes');if(!stillViewing('activity',userId)||!$('#disputes-list'))return;disputes=response.disputes||[];
    $('#disputes-list').innerHTML=disputes.length?disputes.map(d=>`<article class="dispute-row"><div><strong>${esc(d.status)}</strong><p>${esc(d.reason)}</p><small>${niceDate(d.created_at)}</small>${d.resolution?`<p class="review-note">Review: ${esc(d.resolution)}</p>`:''}</div><span class="pill ${d.status==='open'?'amber':'subtle'}">${esc(d.status)}</span></article>`).join(''):'<p class="empty-copy">You have not asked for a review.</p>';
  } catch(e) { if(stillViewing('activity',userId)&&$('#disputes-list'))$('#disputes-list').textContent=e.message; }
}

function labPage() {
  if(!state().demo) return `<h1>Your personal workspace</h1><p>Sign out and open a demo to explore simulated events without changing your data.</p>`;
  const w=state().windows[0];
  const steps=[['miss','Miss a session','Close the session window with no check-in. Expect a gentle nudge.'],['partial','Sync partial usage','An incomplete report must keep the stake held and avoid escalation.'],['complete','Sync complete usage','22 minutes out of 30 with full demo coverage triggers the reminder.'],['recommit','Choose to come back','Record a clear promise. The stake stays held.'],['recover','Verify recovery','Simulate workout evidence and release the virtual points.'],['forfeit','Try the no-response ending','Simulate three attempts, two channels and grace expiry.']];
  return `<div class="page-heading"><div><h1>A whole recovery, in a few minutes.</h1><p>Real application code. An isolated virtual clock. Clearly simulated external evidence.</p></div><button class="btn secondary compact" data-action="lab" data-step="reset">${icon('return')} Reset scenario</button></div><div class="lab-summary"><div><span>Session state</span><strong>${esc(w.recovery_state)}</strong></div><div><span>Virtual stake</span><strong>${w.stake} pts · ${esc(w.stake_status)}</strong></div><div><span>Demo clock</span><strong>${time(data.now)}, ${niceDate(data.now)}</strong></div></div><section class="panel scenario-list"><div class="section-head"><h2>Walk through the recovery loop</h2><a href="#activity">Watch the decision log</a></div>${steps.map(([id,title,description],i)=>`<div class="scenario-row"><span class="step-number">${i+1}</span><div><h3>${title}</h3><p>${description}</p></div><button class="btn secondary compact" data-action="lab" data-step="${id}">Run step</button></div>`).join('')}</section><div class="notice">For a presentation: run steps 1–5 to show recovery, then reset and run 1, 3 and 6 to show the guarded alternative. No external call, charge, or OS data collection happens in this lab.</div><section class="panel"><h2>The important distinction</h2><p>The dashboard, database, timers, messages, rules and audit trail are live. Evidence and provider deliveries in this scenario are simulations. Phone & apps shows the connections available to this installation.</p></section>`;
}
function settingsPageBase() {
  setTimeout(loadPrivacy,0);
  const c=state().commitment;
  return `<div class="page-heading"><div><h1>Your plan. Your boundaries.</h1><p>Choose what you share, take a pause, cancel, or take your data with you.</p></div></div><form id="settings-form" class="panel form-panel"><h2>About you</h2><label>Your name<input name="name" value="${esc(state().name)}" required maxlength="80"></label><p class="field-help">${esc(data.user.email || 'Isolated demo account. Expires after 24 hours.')}</p>${c?`<div class="form-section"><h2>Consent & reminders</h2><label>Voice processing language<select name="voice_language"><option value="en-IN" ${state().voice_language==='hi-IN'?'':'selected'}>English (India)</option><option value="hi-IN" ${state().voice_language==='hi-IN'?'selected':''}>Hindi (India)</option></select><small>Used for optional provider transcription. Local recording and replay work without a provider.</small></label><label class="check-label"><input name="voice_consent" type="checkbox" ${c.voice_consent?'checked':''}><span>Save and replay my own voice.<small>Turning this off deletes your saved recording and any generated voice profile.</small></span></label><label class="check-label"><input name="usage_consent" type="checkbox" ${c.usage_consent?'checked':''}><span>Allow session distraction-time reports.<small>Turning this off clears stored usage reports. No app content is collected.</small></span></label><label>Distraction threshold (% of session)<input name="distraction_threshold_percent" type="number" min="10" max="100" step="1" value="${esc(c.distraction_threshold_percent||50)}" required><small>Only complete connected usage reports above this share can contribute to escalation.</small></label><label class="check-label"><input name="gym_checkin_consent" type="checkbox" ${c.gym_checkin_consent?'checked':''}><span>Accept signed attendance or QR records from my gym partner.<small>Turning this off stops new partner check-ins; existing history remains in your account.</small></span></label><p class="field-help">Voice interventions respect 8 AM–9 PM quiet hours in ${esc(c.timezone)}, and are limited to one per day and two per week. Consent version ${esc(c.consent_version)}.</p></div>`:''}${state().demo || data.free_only?'':`<div class="form-section"><h2>Optional service data sharing</h2><label class="check-label"><input name="ai_consent" type="checkbox" ${state().ai_consent?'checked':''}><span>Allow my bounded plan context to be sent to Claude for coach replies.<small>This is separate from provider connection consent. Only sent when the server has enabled Claude, credentials are configured, and you have enabled pilot sharing. The deterministic local coach works without this.</small></span></label><label class="check-label"><input name="call_recording_consent" type="checkbox" ${state().call_recording_consent?'checked':''} ${!state().external_opt_in||!c?.voice_consent?'disabled':''}><span>Allow recording of my Gritfit reminder calls.<small>Separate from saving your own voice. Twilio may record an eligible reminder; audio is sent to Gnani STT only when configured. Revocation blocks queued work and queues remote deletion.</small></span></label></div>`}<p id="form-error" class="form-error" role="alert"></p><button class="btn primary" type="submit">Save settings</button></form>${c?`<section class="panel settings-section"><div><h2>${c.status==='active'?'Need a little space?':c.status==='paused'?'Ready when you are.':'Commitment ended'}</h2><p>${c.status==='active'?'Pause the plan and release outstanding virtual holds, or cancel the plan.':c.status==='paused'?'Resume your plan when it works for you, or cancel it.':'Start a new commitment whenever you are ready.'}</p></div><div class="button-row">${c.status==='cancelled'?'<a class="btn secondary" href="#new">Start a new commitment</a>':`<button class="btn secondary" data-action="${c.status==='active'?'pause':'resume'}">${c.status==='active'?'Pause my commitment':'Resume my commitment'}</button><button class="btn secondary danger-text" data-action="cancel-commitment">Cancel commitment</button>`}</div></section>`:''}<section class="panel settings-section"><div><h2>Your data belongs to you.</h2><p>Export your plan, sessions, review requests, voice records, and scheduled work. Deleting your account removes your server-side records.</p></div><a href="/api/export" class="btn secondary" download>${icon('download')} Export my data</a></section><section class="panel privacy-retention"><h2>Retention and privacy</h2><p><a href="/assets/privacy.html" target="_blank" rel="noopener">Privacy policy</a> · <a href="/assets/terms.html" target="_blank" rel="noopener">Virtual stake terms</a></p><p>${data.free_only?'Your recordings and generated voice expire automatically. Turning off voice consent deletes them from this server.':'Voice samples and profiles expire automatically. Call transcripts and provider recordings follow their own retention window. Turning off consent deletes local audio/transcripts and queues provider-audio deletion when supported.'}</p><div id="retention-summary" class="retention-summary" aria-live="polite">Loading current server retention settings…</div></section><section class="panel settings-section"><div><h2>Delete this account</h2><p>${data.free_only?'Permanently remove your account, records and recordings from this server.':'Permanently remove your records and recordings from this server. Any pending provider-audio deletion remains queued only to complete that deletion.'}</p></div><button class="btn secondary danger-text" data-action="delete-account">Delete my account</button></section>`;
}
function accountSecurityPanel() {
  if(state().demo) return '';
  return `<section class="panel form-panel settings-section"><h2>Keep access to your account</h2><p>Save a private recovery code in case you forget your password. No email provider is needed. Keep the code somewhere safe outside this app.</p><form id="recovery-code-form"><label>Current password<input name="current_password" type="password" minlength="8" maxlength="128" required autocomplete="current-password"></label><p class="form-error" role="alert"></p><button class="btn secondary" type="submit">Create a new recovery code</button></form></section><section class="panel form-panel settings-section"><h2>Change your password</h2><p>This signs out every session and disconnects paired phones. Sign in again, reconnect your phone and save a fresh recovery code.</p><form id="password-form"><label>Current password<input name="current_password" type="password" required minlength="8" maxlength="128" autocomplete="current-password"></label><label>New password<input name="password" type="password" required minlength="8" maxlength="128" autocomplete="new-password"></label><p class="form-error" role="alert"></p><button class="btn secondary" type="submit">Change password & sign out</button></form></section>`;
}
function settingsPage() { if(onDevice())return localYouPage();return settingsPageBase()+localVoicePanel()+accountSecurityPanel()+`<section class="panel settings-section"><div><h2>Finished for now?</h2><p>Your progress is saved on this server.</p></div><button class="btn secondary" data-action="logout">Sign out</button></section>`; }
async function loadPrivacy() {
  const userId=data?.user?.id;
  if(!stillViewing('settings',userId)||!$('#retention-summary')) return;
  try { const response=await api('/privacy');if(!stillViewing('settings',userId)||!$('#retention-summary'))return;privacy=response; $('#retention-summary').textContent=data.free_only?`Your voice recordings are kept for ${privacy.voice_retention_days} days. ${privacy.recording}`:`Voice data: ${privacy.voice_retention_days} days · Call records: ${privacy.call_retention_days} days. ${privacy.recording}`; }
  catch(e) { if(stillViewing('settings',userId)&&$('#retention-summary'))$('#retention-summary').textContent=e.message; }
}

function adminPage() {
  if(!data.user.admin) return `<div class="page-heading"><div><h1>Admin review</h1><p>This account is not enabled for operational review.</p></div></div>`;
  setTimeout(loadAdminAudit,0);
  return `<div class="page-heading"><div><h1>Operational review</h1><p>Read-only event and agent summaries. Prompts, audio, model replies, and provider credentials are excluded.</p></div><button class="btn secondary compact" data-action="refresh-admin">Refresh review</button></div><div class="notice">Admin access is controlled by the server-side account ID allowlist. Resolve a review with a note, or explicitly waive its virtual stake. Exercise evidence is preserved.</div><div id="admin-audit" aria-live="polite"><section class="panel"><p class="empty-copy">Loading operational records…</p></section></div>`;
}
async function loadAdminAudit() {
  const userId=data?.user?.id;
  if(route!=='admin'||!data?.user?.admin||!$('#admin-audit')) return;
  try {
    const response=await api('/admin/audit?limit=50');if(!stillViewing('admin',userId)||!$('#admin-audit'))return;adminAudit=response;
    const users=adminAudit.users.map(u=>`<tr><td>${esc(u.name)}</td><td>${esc(u.email)}</td><td>${esc(u.commitment_status)}</td><td>${u.session_count}</td></tr>`).join('');
    const events=adminAudit.events.map(x=>`<article class="audit-row"><div><strong>${esc(x.type.replaceAll('_',' '))}</strong><span>${esc(x.email)} · ${esc(x.created_at)}</span></div><p>${esc(x.detail)}</p></article>`).join('');
    const runs=adminAudit.agent_runs.map(x=>`<article class="audit-row"><div><strong>${esc(x.action||'agent run')}</strong><span>${esc(x.email)} · ${esc(x.engine||'local')} · ${esc(x.created_at||'')}</span></div><p>${esc(x.rule||x.event||'Recorded event')}</p><small>${esc((x.tool_results||[]).map(t=>`${t.name}: ${t.status}`).join(' · '))}</small></article>`).join('');
    const disputes=adminAudit.disputes.map(d=>`<article class="admin-dispute"><div><strong>${esc(d.status)} · ${esc(d.email)}</strong><p>${esc(d.reason)}</p><small>Session ${esc(d.window_id)} · ${esc(d.created_at)}</small></div>${d.status==='open'?`<form class="dispute-resolve-form" data-id="${esc(d.id)}"><label>Outcome<select name="status"><option value="resolved">Resolved</option><option value="rejected">Rejected</option></select></label><label>Review note<select name="outcome" aria-label="Virtual stake outcome"><option value="note_only">Keep current points</option><option value="waive_virtual_stake">Waive virtual stake</option></select><input name="resolution" maxlength="500" required></label><button class="btn secondary compact" type="submit">Save review</button></form>`:''}</article>`).join('');
    $('#admin-audit').innerHTML=`<section class="panel"><div class="section-head"><h2>Personal accounts</h2><span class="pill subtle">${adminAudit.users.length} recent</span></div><div class="table-scroll"><table class="audit-table"><thead><tr><th>Name</th><th>Email</th><th>Plan</th><th>Sessions</th></tr></thead><tbody>${users||'<tr><td colspan="4">No personal accounts recorded.</td></tr>'}</tbody></table></div></section><div class="audit-columns"><section class="panel"><div class="section-head"><h2>Agent runs</h2><span class="pill subtle">${adminAudit.agent_runs.length}</span></div>${runs||'<p class="empty-copy">No runs recorded.</p>'}</section><section class="panel"><div class="section-head"><h2>Recent events</h2><span class="pill subtle">${adminAudit.events.length}</span></div>${events||'<p class="empty-copy">No events recorded.</p>'}</section></div><section class="panel"><div class="section-head"><h2>Disputes</h2><span class="pill subtle">${adminAudit.disputes.length}</span></div>${disputes||'<p class="empty-copy">No review requests.</p>'}</section>`;
  } catch(e) { if(stillViewing('admin',userId)&&$('#admin-audit'))$('#admin-audit').textContent=e.message; }
}

let connections;
function integrationsPageBase() {
  setTimeout(loadConnections,0);
  return `<div class="page-heading"><div><h1>Everything has a place.</h1><p>Your app runs locally. External adapters connect here when configured.</p></div><span class="pill green">No secrets shown</span></div><div class="notice">Local mode uses virtual points, an in-app coach and original recording replay. Keys belong in the server's private environment, never in the browser or GitHub.</div><section class="panel"><div class="section-head"><h2>Service connections</h2><span class="muted">Configuration is not a live service test</span></div><div id="connections-list">${connections?connectionRows(connections):'<p class="empty-copy">Loading connection status…</p>'}</div></section><section class="panel device-panel"><div class="section-head"><h2>Your Android companion</h2>${icon('link')}</div><p>Connect your own Android device to sync app-usage totals and Health Connect exercise sessions. OS permissions are required. Gym apps can contribute workouts through Health Connect when they support it.</p><p class="field-help">A device report has limited assurance. No direct Cult.fit attendance API or partnership is claimed.</p>${state().demo?'<p class="field-help">Device pairing is available in personal accounts. The demo uses simulated device evidence.</p>':'<button class="btn secondary" data-action="pair-device">Create device pairing token</button><div id="pair-result" class="pair-result" role="status"></div><div id="device-list"></div>'}</section>`;
}
function connectionControls() {
  if(state().demo) return '';
  const s=state();
  return `<section class="panel external-panel"><h2>Connect a pilot account</h2><p>Enable only the services you have permission to test. Provider charges may apply when external services are enabled on the server.</p><form id="external-form"><label>Your configured pilot phone number<input name="phone" type="tel" value="${esc(s.external_phone||'')}" placeholder="+91…" autocomplete="tel"></label><label class="check-label"><input name="consent" type="checkbox" ${s.external_opt_in?'checked':''}><span>Share my commitment, reminder text and chosen voice recording with the configured providers for this pilot.<small>You can turn this off here. The recipient must match the server’s pilot number.</small></span></label><p class="form-error" role="alert" id="external-error"></p><button class="btn secondary" type="submit">Save pilot connection</button></form></section><section class="panel external-panel"><h2>Prepare my reminder voice</h2><p>Send your saved recording to Gnani to prepare your own cloned reason. Recording consent and pilot sharing must both be enabled.</p><button class="btn secondary" data-action="prepare-gnani" ${!s.external_opt_in||!s.voice_available?'disabled':''}>Send my recording to Gnani & prepare voice</button></section>${s.commitment?`<section class="panel external-panel"><h2>Test a sandbox stake</h2><p>Pine Labs UAT only. This is separate from your virtual points. Open the returned sandbox checkout to authorize a test card.</p><form id="sandbox-form"><div class="form-grid"><label>Session<select name="window_id">${s.windows.filter(w=>w.stake_status==='AUTHORIZED').map(w=>`<option value="${w.id}">${niceDate(w.opens_at)}, ${time(w.opens_at)}</option>`).join('')}</select></label><label>Test amount in paise<input name="amount_paise" type="number" min="1" max="100000" value="10000" required></label></div><label class="check-label"><input name="sandbox_only" type="checkbox" required><span>I am using sandbox credentials and a test card.</span></label><p id="sandbox-error" class="form-error" role="alert"></p><button type="submit" class="btn secondary" ${!s.external_opt_in?'disabled':''}>Queue sandbox checkout</button></form><div id="sandbox-orders"></div></section>`:''}<section class="panel external-panel"><div class="section-head"><h2>Provider receipts</h2><button class="text-button" data-action="refresh-connections">Refresh receipts</button></div><div id="provider-jobs"><p class="empty-copy">Loading receipts…</p></div></section>`;
}
function freeConnectionsPage() {
  setTimeout(loadConnections, 0);
  return `<div class="page-heading"><div><h1>Make this your everyday app.</h1><p>Your sessions, your reason and your recovery. Free to use. No card required.</p></div><span class="pill green">Free to use</span></div>
  <section class="panel device-panel"><div class="section-head"><h2>Your Android phone</h2>${icon('link')}</div>
  <p>The Android app includes this complete workspace. Connect this phone to read exercise sessions from Health Connect, sync distraction-app totals and receive recovery reminders.</p>
  ${state().demo ? '<p class="field-help">The demo uses sample evidence. Create a personal account to connect your phone.</p>' : window.GritfitNative?.available() ? `<div class="button-row"><button class="btn primary" data-action="android-connect">Connect this phone</button><button class="btn secondary" data-action="android-sync">Sync now</button><button class="btn secondary" data-action="android-permissions">Phone permissions & reminders</button><button class="text-button" data-action="android-server">Change server address</button></div><p id="android-status" class="field-help" role="status">Checking this phone…</p>` : '<p class="field-help">Install the Gritfit Android app to enable phone permissions and notifications. The website remains fully usable here.</p><button class="btn secondary" data-action="pair-device">Create a token for my Android app</button><div id="pair-result" class="pair-result" role="status"></div>'}
  <div id="device-list"></div><p class="field-help">Health Connect can receive workouts from compatible fitness apps. Partner attendance needs a gym connection. App usage totals cannot distinguish Reels or Shorts within an app. Background reminders are best effort; Android can delay them.</p></section>
  <section class="panel"><div class="section-head"><h2>Part of your everyday routine</h2>${icon('shield')}</div><div class="connection-row"><div><h3>Virtual stakes</h3><p>Your points follow the session and recovery rules. No bank card or real-money collection.</p></div><span class="pill green">Ready</span></div><div class="connection-row"><div><h3>Recovery coach & inbox</h3><p>Ask about your next session, remember your reason, pause, resume or recommit. Messages stay on this server.</p></div><span class="pill green">Ready</span></div><div class="connection-row"><div><h3>Your own recorded reason</h3><p>Record and replay your original words. Android also offers an optional system voice. It is clearly separate from your recording.</p></div><span class="pill green">Ready</span></div></section>
  <section class="panel"><h2>Optional local AI</h2><p>The coach works without a model. If you install Ollama on your server, you can add local model replies without a paid API.</p><div id="connections-list">${connections ? connectionRows(connections) : '<p class="empty-copy">Checking local model settings…</p>'}</div></section>`;
}
function integrationsPage() { if(onDevice())return localConnectionsPage();return data.free_only ? freeConnectionsPage() : integrationsPageBase()+connectionControls(); }
function connectionRows(rows) {
  return rows.map(r=>`<div class="connection-row"><span class="connection-icon">${icon(r.id?.includes('voice')||r.id?.includes('gnani')?'mic':r.id?.includes('pine')?'shield':r.id?.includes('whatsapp')?'chat':'link')}</span><div><h3>${esc(r.name || r.provider || r.id)}</h3><p>${esc(r.description || r.mode || (r.configured?'Server configuration is present.':'Credentials have not been configured.'))}</p></div><span class="pill ${r.configured&&r.enabled?'green':'subtle'}">${r.configured?(r.enabled?'Configured':'Configured · disabled'):'Not configured'}</span></div>`).join('');
}
async function loadConnections() {
  const userId=data?.user?.id;
  if(!stillViewing('integrations',userId)) return;
  if(window.GritfitNative?.available()) loadAndroidStatus();
  try { const r=await api('/integrations');if(!stillViewing('integrations',userId))return; connections=r.providers || r; if($('#connections-list')) $('#connections-list').innerHTML=connectionRows(connections); } catch(e) { if(stillViewing('integrations',userId)&&$('#connections-list')) $('#connections-list').textContent=e.message; }
  if(stillViewing('integrations',userId)&&!state().demo) try {const r=await api('/devices');if(!stillViewing('integrations',userId))return; const rows=r.devices || []; if($('#device-list')) $('#device-list').innerHTML=rows.map(d=>`<div class="device-row"><span>${esc(d.name || 'Android device')}</span><button class="text-button danger-text" data-action="revoke-device" data-id="${esc(d.id)}">Revoke</button></div>`).join(''); } catch {}
  if(stillViewing('integrations',userId)&&!state().demo&&!data.free_only) try {
    const r=await api('/integrations/jobs');if(!stillViewing('integrations',userId))return;
    if($('#provider-jobs'))$('#provider-jobs').innerHTML=r.jobs.length?r.jobs.map(j=>`<div class="device-row"><span>${esc(j.kind)}<small>${esc(j.result||'')}</small></span><span class="pill subtle">${esc(j.status)}</span></div>`).join(''):'<p class="empty-copy">No external requests yet. Local mode needs none.</p>';
    if($('#sandbox-orders'))$('#sandbox-orders').innerHTML=r.stakes.map(s=>{
      let checkout='';try {const u=new URL(s.checkout_url);if(u.protocol==='https:')checkout=`<a class="btn secondary compact" href="${esc(u.href)}" target="_blank" rel="noopener noreferrer">Open sandbox checkout</a>`;}catch{}
      return `<div class="device-row"><span>${s.amount_paise} paise · ${esc(s.status)}</span>${checkout}<button class="text-button" data-action="reconcile-stake" data-id="${esc(s.window_id)}">Reconcile</button></div>`;
    }).join('');
  } catch(e) {if($('#provider-jobs'))$('#provider-jobs').textContent=e.message;}
}
function timerPage() {
  const w=state().windows.find(w=>w.id===sessionStorage.getItem('gritfit_window'))||activeWindow();if(!w)return empty();
  const closed=w.stake_status!=='AUTHORIZED'&&w.state!=='completed';
  return `<div class="page-heading timer-heading"><div><h1>Your session</h1><p>${esc(state().commitment.goal)}</p></div><a class="icon-button" href="#home" aria-label="Back to Today">${icon('return')}</a></div><section class="panel timer-panel"><h2>${w.state==='completed'?'You showed up.':closed?'This session is closed.':w.started_at?'Keep going. You are here.':'A little time for yourself.'}</h2><div class="timer-dial" id="timer-dial" role="progressbar" aria-label="Elapsed session time" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><div class="timer-dial-content"><div class="timer-value" id="timer-value" role="timer" aria-label="Time remaining">--:--</div><div class="timer-caption">${w.state==='completed'?'Session complete':closed?'Virtual stake settled':w.started_at?'remaining':'minutes in your plan'}</div></div></div><div class="timer-actions">${w.state==='completed'||closed?'<a href="#activity" class="btn primary">View my progress</a>':w.started_at?`<button class="btn primary" data-action="finish" data-id="${w.id}" id="finish-button" disabled>Finish workout</button>${state().demo?'<button class="btn secondary" data-action="lab" data-step="finish_timer">Advance demo & finish</button>':''}`:`<button class="btn primary" data-action="start" data-id="${w.id}">${icon('play')} Start workout</button>`}</div><p class="field-help">This timer records elapsed app time. It does not independently prove physical exercise.</p>${!closed&&w.state!=='completed'?`<button class="text-button" data-action="checkin" data-id="${w.id}">Save a self-reported check-in</button>`:''}</section>`;
}

function updateTimer() {
  if(!['home','session'].includes(route)||!state()?.commitment)return;
  const w=route==='session'?(state().windows.find(w=>w.id===sessionStorage.getItem('gritfit_window'))||activeWindow()):activeWindow();
  if(!w)return;
  const total=state().commitment.duration_minutes*60;
  const seconds=w.state==='completed'?0:w.started_at?Math.max(0,Math.ceil((new Date(w.started_at).getTime()+total*1000-now().getTime())/1000)):total;
  const text=String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0');
  const value=route==='home'?$('#today-timer'):$('#timer-value');
  if(value)value.textContent=w.stake_status!=='AUTHORIZED'&&w.state!=='completed'?'—':text;
  const progress=Math.max(0,Math.min(100,100*(total-seconds)/total)),dial=$('#timer-dial');
  if(dial){dial.style.setProperty('--timer-progress',`${progress*3.6}deg`);dial.setAttribute('aria-valuenow',String(Math.round(progress)));}
  if($('#finish-button'))$('#finish-button').disabled=seconds>0;
}

function render() {
  const savedFocus = document.activeElement?.id;
  if(!data) { app.innerHTML=auth(); return; }
  const views={home:[overview,'Today'],schedule:[schedulePage,'My plan'],new:[commitmentForm,'Make my plan'],coach:[coachPage,'Coach'],activity:[activityPage,'Progress'],lab:[labPage,'Demo studio'],settings:[settingsPage,'You'],admin:[adminPage,'Admin review'],session:[timerPage,'Your session'],integrations:[integrationsPage,'Phone & apps']};
  const [view,title]=Object.prototype.hasOwnProperty.call(views,route)?views[route]:views.home;
  app.innerHTML=shell(view(),title); document.title=title+' · Gritfit';
  if(savedFocus && document.getElementById(savedFocus)) document.getElementById(savedFocus).focus({preventScroll:true});
  if(route==='coach'&&$('#messages')) $('#messages').scrollTop=$('#messages').scrollHeight;
  updateTimer();
}

async function playReason() {
  if(!state().commitment) return;
  if(!state().commitment.voice_consent) {notify('Enable recording consent in settings first.');go('settings');return;}
  if(state().voice_available) {
    let audio,objectUrl;
    if(onDevice()){const r=await api('/voice');const raw=atob(r.audio_base64||r.base64);const bytes=Uint8Array.from(raw,c=>c.charCodeAt(0));objectUrl=URL.createObjectURL(new Blob([bytes],{type:r.mime||'audio/wav'}));audio=new Audio(objectUrl);audio.addEventListener('ended',()=>URL.revokeObjectURL(objectUrl),{once:true});audio.addEventListener('error',()=>URL.revokeObjectURL(objectUrl),{once:true});}else audio=new Audio('/api/voice');
    await audio.play();
    audio.addEventListener('ended', async()=>{
      const pending=[...state().interventions].reverse().find(i=>!i.played_at);
      if(pending) try {await change('/actions',{action:'played',window_id:pending.window_id});} catch(e){notify(e.message,true);}
    },{once:true});
  } else if(state().demo && 'speechSynthesis' in window) {
    speechSynthesis.cancel(); const utterance=new SpeechSynthesisUtterance(state().commitment.reason);utterance.rate=.9;speechSynthesis.speak(utterance);notify('Demo preview: standard device voice, not a voice clone.');
  } else go('settings');
}
async function recordVoice() {
  if(recorder?.state==='recording') {recorder.stop();return;}
  if(!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) throw new Error('Recording needs a supported browser on localhost or HTTPS.');
  accept(await api('/voice/challenge',{method:'POST'}));
  const phrase=state().voice_challenge.phrase;
  if($('#record-status'))$('#record-status').textContent='First say “'+phrase+'”, then read your reason above. Your recording begins after microphone permission.';
  recordingStream=await navigator.mediaDevices.getUserMedia({audio:true});
  const mime=['audio/webm','audio/mp4','audio/ogg'].find(t=>MediaRecorder.isTypeSupported(t));
  recorder=new MediaRecorder(recordingStream,mime?{mimeType:mime}:{}); const chunks=[];
  recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};
  recorder.onstop=async()=>{
    clearTimeout(recordingTimeout);recordingStream.getTracks().forEach(t=>t.stop());
    try {const blob=new Blob(chunks,{type:recorder.mimeType});accept(await api('/voice',{method:'POST',body:blob,headers:{'Content-Type':recorder.mimeType}}));render();notify('Your own voice is saved.');} catch(e){notify(e.message,true);render();}
  };
  recorder.start(); if($('#record-label'))$('#record-label').textContent='Stop & save recording';if($('#record-status'))$('#record-status').textContent='Recording… First say “'+phrase+'”, then your reason. Stops after 30 seconds.';
  recordingTimeout=setTimeout(()=>{if(recorder.state==='recording')recorder.stop();},30000);
}
async function loadAndroidStatus() {
  try {
    const s = await window.GritfitNative.request('status');
    const target = $('#android-status');
    if (target) target.textContent = `${s.paired ? 'Phone connected.' : 'Phone not connected yet.'} ${s.usage_permission ? 'Usage access allowed.' : 'Usage access is optional.'} ${s.health_available ? 'Health Connect is available.' : 'Health Connect is unavailable on this phone.'} Open phone permissions to choose background sync and reminders.`;
  } catch (error) { if ($('#android-status')) $('#android-status').textContent = error.message; }
}
async function forgetAndroid() {
  if(onDevice())return;
  if (!window.GritfitNative?.available()) return;
  await window.GritfitNative.request('forget');
  const id = localStorage.getItem('gritfit_android_device');
  if (id) { try { await api('/devices/' + encodeURIComponent(id), {method:'DELETE'}); } catch {} }
  localStorage.removeItem('gritfit_android_device');
}
document.addEventListener('click', async e=>{
  const exportLink = e.target.closest('a[href="/api/export"]');
  if (exportLink && window.GritfitNative?.available()) {
    e.preventDefault();
    try { const exported = await api('/export'); await window.GritfitNative.request('save_file', {filename:'gritfit-export.json', mime:'application/json', text:JSON.stringify(exported,null,2)}); }
    catch (error) { notify(error.message, true); }
    return;
  }
  const b=e.target.closest('[data-action]'); if(!b||busy)return;
  let action=b.dataset.action;
  if(b.tagName==='A')e.preventDefault();
  if(action==='auth-switch'){app.innerHTML=auth(b.dataset.mode);return;}
  if(action==='delete-account'){if(onDevice()){$('#confirm-title').textContent='Reset Gritfit on this phone?';$('#confirm-dialog p').textContent='This permanently removes your current plan, progress and recordings from this phone. Save a backup first if you want to keep them.';$('#confirm-delete').textContent='Reset this phone';}$('#confirm-dialog').showModal();return;}
  if(action==='cancel-commitment'){if(!window.confirm('Cancel this commitment? Outstanding virtual holds will be cancelled and future sessions will stop.'))return;action='cancel';}
  busy=true;b.disabled=true;
  try {
    if(action==='close-recovery-code'){$('#recovery-dialog').close();$('#recovery-code').textContent='';return;}
    if(action==='save-recovery-code'){
      const text=JSON.stringify({recovery_code:$('#recovery-code').textContent},null,2);
      if(window.GritfitNative?.available())await window.GritfitNative.request('save_file',{filename:'gritfit-recovery-code.json',mime:'application/json',text});
      else {const url=URL.createObjectURL(new Blob([text],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download='gritfit-recovery-code.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
      return;
    }
    if(action==='demo'){accept(await api('/auth/demo',{method:'POST'}));go('home');render();}
    else if(action==='logout'){await forgetAndroid();await api('/auth/logout',{method:'POST'});data=undefined;connections=undefined;render();}
    else if(action==='android-connect'){
      const r=await api('/devices/pair',{method:'POST',body:JSON.stringify({name:'Gritfit Android'})});
      try { await window.GritfitNative.request('pair',{token:r.token}); }
      catch (error) { await api('/devices/'+encodeURIComponent(r.id),{method:'DELETE'});throw error; }
      const old=localStorage.getItem('gritfit_android_device');
      localStorage.setItem('gritfit_android_device',r.id);
      if(old && old!==r.id) await api('/devices/'+encodeURIComponent(old),{method:'DELETE'});
      await loadConnections();notify('Phone connected. Choose permissions and reminders in phone settings.');
    }
    else if(action==='android-sync'){const r=await window.GritfitNative.request('sync');notify(r.summary||r.message||'Phone sync finished.');accept(await api('/state'));render();}
    else if(action==='android-server')await window.GritfitNative.request('server_settings');
    else if(action==='android-permissions')await window.GritfitNative.request('permissions');
    else if(action==='session'){sessionStorage.setItem('gritfit_window',b.dataset.id);go('session');}
    else if(['start','finish','checkin','recommit','pause','resume','cancel'].includes(action)) await change('/actions',{action,window_id:b.dataset.id},action==='checkin'?'Self-report saved. Points remain held.':action==='finish'?'You showed up. Your virtual points are released.':action==='pause'?'Your commitment is paused.':action==='cancel'?'Commitment cancelled. Outstanding virtual holds were cancelled.':action==='recommit'?'Your promise is saved. Points stay held.':undefined);
    else if(action==='lab')await change('/lab',{step:b.dataset.step},'Demo step recorded.');
    else if(action==='play')await playReason();
    else if(action==='record')await recordVoice();
    else if(action==='voice-upload-challenge'){accept(await api('/voice/challenge',{method:'POST'}));$('#voice-upload-phrase').textContent='First say “'+state().voice_challenge.phrase+'”, then your saved reason. Choose the recording within five minutes.';}
    else if(action==='local-voice-generate'){
      if(!$('#own-voice-confirmed').checked)throw new Error('Confirm this recording is your own voice first.');
      $('#local-voice-status').textContent='Generating on your server. Keep this page open; it can take a few minutes.';
      accept(await api('/voice/local',{method:'POST',body:JSON.stringify({own_voice_confirmed:true})}));await loadLocalVoice();notify('Your reason was generated locally.');
    }
    else if(action==='local-voice-play'){await new Audio('/api/voice/generated').play();}
    else if(action==='prepare-gnani')await change('/integrations/gnani/prepare',{confirm_send_recording:true},'Your Gnani reminder voice is prepared.');
    else if(action==='refresh-connections')await loadConnections();
    else if(action==='refresh-admin')await loadAdminAudit();
    else if(action==='reconcile-stake'){await api('/integrations/stakes/reconcile',{method:'POST',body:JSON.stringify({window_id:b.dataset.id})});notify('Read-only reconciliation queued.');await loadConnections();}
    else if(action==='delete-voice'){accept(await api('/voice',{method:'DELETE'}));render();notify('Your recording was deleted.');}
    else if(action==='pair-device'){
      const r=await api('/devices/pair',{method:'POST',body:JSON.stringify({name:'My Android'})});
      const token=r.token||r.device_token;const box=$('#pair-result');box.replaceChildren();const p=document.createElement('p');p.textContent='Copy this token into the Gritfit Android app. It is shown once. Keep it private.';const code=document.createElement('code');code.textContent=token;box.append(p,code);await loadConnections();
    } else if(action==='revoke-device'){await api('/devices/'+encodeURIComponent(b.dataset.id),{method:'DELETE'});await loadConnections();notify('Device access revoked.');}
  } catch(err){notify(err.message,true);} finally{busy=false;if(b.isConnected)b.disabled=false;}
});
document.addEventListener('change',async e=>{
  if(e.target.id==='restore-backup'&&e.target.files?.length){const file=e.target.files[0];if(file.size>4*1024*1024){notify('Choose a Gritfit backup under 4 MB.',true);return;}try{const backup=JSON.parse(await file.text());if(!window.confirm('Replace this phone’s current plan and progress with this backup? Save your current backup first if you want to keep it.')){e.target.value='';return;}accept(await api('/import',{method:'POST',body:JSON.stringify({backup})}));go(state().commitment?'home':'new');render();notify('Your backup is restored on this phone.');}catch(error){notify(error.message||'This backup could not be read.',true);}return;}
  if(e.target.id!=='voice-upload'||!e.target.files?.length)return;
  const file=e.target.files[0];if(file.size>2000000){notify('Choose a recording under 2 MB.',true);return;}
  const types={wav:'audio/wav',mp3:'audio/mpeg',m4a:'audio/mp4',ogg:'audio/ogg',webm:'audio/webm','3gp':'audio/3gpp',aac:'audio/aac'};
  const mime=file.type||types[file.name.split('.').pop().toLowerCase()];
  try{accept(await api('/voice',{method:'POST',body:file,headers:{'Content-Type':mime||'application/octet-stream'}}));render();notify('Your recording is saved. You can listen to it now.');}catch(error){notify(error.message,true);}
});
document.addEventListener('submit', async e=>{
  const form=e.target;const formKind=form.classList.contains('dispute-resolve-form')?'dispute-resolve-form':form.id;if(!['auth-form','commitment-form','message-form','settings-form','external-form','sandbox-form','dispute-form','dispute-resolve-form','recover-form','recovery-code-form','password-form','local-profile-form'].includes(formKind))return;
  e.preventDefault();if(busy)return;busy=true;const submit=$('button[type="submit"]',form);submit.disabled=true;
  const values=new FormData(form);const fields=Object.fromEntries(values.entries());const error=$('[role="alert"]',form);if(error)error.textContent='';
  try {
    if(formKind==='local-profile-form'){accept(await api('/auth/local',{method:'POST',body:JSON.stringify({name:fields.name})}));go(state().commitment?'home':'new');render();}
    else if(formKind==='auth-form'){await forgetAndroid();accept(await api('/auth/'+form.dataset.mode,{method:'POST',body:JSON.stringify(fields)}));go(state().commitment?'home':'new');render();}
    else if(formKind==='recover-form'){await api('/auth/recover',{method:'POST',body:JSON.stringify(fields)});app.innerHTML=auth('login');notify('Password reset. Sign in and save a new recovery code.');}
    else if(formKind==='recovery-code-form'){const r=await api('/account/recovery-code',{method:'POST',body:JSON.stringify(fields)});form.reset();$('#recovery-code').textContent=r.recovery_code;$('#recovery-dialog').showModal();}
    else if(formKind==='password-form'){await api('/account/password',{method:'POST',body:JSON.stringify(fields)});await forgetAndroid();data=undefined;render();app.innerHTML=auth('login');notify('Password changed. Sign in again and reconnect your phone.');}
    else if(formKind==='commitment-form'){
      const p={...fields,days:values.getAll('days').map(Number),duration_minutes:Number(fields.duration_minutes),stake:Number(fields.stake),distraction_threshold_percent:Number(fields.distraction_threshold_percent),gym_checkin_consent:values.has('gym_checkin_consent'),voice_consent:values.has('voice_consent'),usage_consent:values.has('usage_consent')};
      if(!p.days.length)throw new Error('Choose at least one session day.');
      await change('/commitment',p,'Your commitment is saved.');go('home');
    } else if(formKind==='message-form'){await change('/messages',{text:fields.text});$('#message-input')?.focus();}
    else if(formKind==='settings-form')await change('/settings',{name:fields.name,...(state().commitment?{voice_language:fields.voice_language,voice_consent:values.has('voice_consent'),usage_consent:values.has('usage_consent'),gym_checkin_consent:values.has('gym_checkin_consent'),distraction_threshold_percent:Number(fields.distraction_threshold_percent)}: {}),...(data.user.demo?{}:{ai_consent:values.has('ai_consent'),call_recording_consent:values.has('call_recording_consent')})},'Settings saved.');
    else if(formKind==='external-form')await change('/integrations/contact',{phone:fields.phone,consent:values.has('consent')},'Pilot sharing settings saved.');
    else if(formKind==='dispute-form'){await api('/disputes',{method:'POST',body:JSON.stringify({window_id:fields.window_id,reason:fields.reason})});render();notify('Review request submitted. It does not change workout evidence or virtual points.');}
    else if(formKind==='dispute-resolve-form'){await api('/admin/disputes/'+encodeURIComponent(form.dataset.id)+'/resolve',{method:'POST',body:JSON.stringify({status:fields.status,resolution:fields.resolution,outcome:fields.outcome||'note_only'})});await loadAdminAudit();notify('Review outcome saved.');}
    else if(formKind==='sandbox-form'){await api('/integrations/stakes',{method:'POST',body:JSON.stringify({window_id:fields.window_id,amount_paise:Number(fields.amount_paise),sandbox_only:values.has('sandbox_only')})});notify('Sandbox checkout queued. Refresh receipts after the worker runs.');await loadConnections();}
  } catch(err){if(error)error.textContent=err.message;else notify(err.message,true);}finally{busy=false;if(submit.isConnected)submit.disabled=false;}
});
$('[data-close-dialog]').addEventListener('click',()=>$('#confirm-dialog').close());
$('#recovery-dialog').addEventListener('close',()=>$('#recovery-code').textContent='');
$('#confirm-delete').addEventListener('click',async()=>{try{await forgetAndroid();await api('/account',{method:'DELETE'});$('#confirm-dialog').close();data=undefined;render();notify('Your account and its data have been deleted.');}catch(e){notify(e.message,true);}});
window.addEventListener('hashchange',()=>{
  if(recorder?.state==='recording')recorder.stop();
  route=location.hash.slice(1)||'home';render();$('#main')?.focus({preventScroll:true});window.scrollTo(0,0);
});
setInterval(updateTimer,1000);
setInterval(async()=>{if(data&&!busy&&!document.hidden&&!recorder?.state?.includes('recording')&&!['coach','settings','new'].includes(route))try{const result=await api('/state');const changed=JSON.stringify(result.state)!==JSON.stringify(state());accept(result);if(changed)render();}catch{}},30000);
try{accept(await api('/state'));}catch{}
render();
