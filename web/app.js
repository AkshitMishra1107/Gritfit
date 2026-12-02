const $ = (s, root = document) => root.querySelector(s);
const app = $('#app');
let data, route = location.hash.slice(1) || 'home', busy = false, clockSync = 0;
let recorder, recordingStream, recordingTimeout;
const paths = {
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
const now = () => state()?.demo ? new Date(data.now) : new Date(Date.now() + clockSync);
const zone = () => state()?.commitment?.timezone || 'Asia/Kolkata';
const date = (value, options = {}) => new Intl.DateTimeFormat('en-IN', {timeZone:zone(), ...options}).format(new Date(value));
const dayKey = value => date(value, {year:'numeric',month:'2-digit',day:'2-digit'});
const time = value => date(value, {hour:'numeric',minute:'2-digit'});
const niceDate = value => date(value, {weekday:'short',day:'numeric',month:'short'});
const activeWindow = () => state()?.windows.find(w => w.started_at && w.state !== 'completed' && w.state !== 'cancelled' && new Date(w.grace_deadline) > now()) || state()?.windows.find(w => w.state === 'open') || [...(state()?.windows || [])].reverse().find(w => w.state === 'missed' && new Date(w.grace_deadline) > now() && w.stake_status === 'AUTHORIZED') || state()?.windows.find(w => w.state === 'scheduled');
const brand = `<a class="brand" href="#home" aria-label="Gritfit home">gritfit<span class="brand-dot">.</span></a>`;

async function api(path, options = {}) {
  const headers = {...(options.body && !(options.body instanceof Blob) ? {'Content-Type':'application/json'} : {}), ...(data?.csrf ? {'X-CSRF-Token':data.csrf} : {}), ...options.headers};
  const r = await fetch('/api' + path, {credentials:'same-origin', ...options, headers});
  let result;
  try { result = await r.json(); } catch { throw new Error('The server returned an unreadable response. Try again.'); }
  if (!r.ok) {
    if (r.status === 401 && !path.startsWith('/auth')) { data = undefined; render(); }
    throw new Error(typeof result.detail === 'string' ? result.detail : 'Check the form values and try again.');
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
function navItem(id, label, glyph) { return `<a href="#${id}" class="nav-item ${route === id ? 'selected' : ''}" ${route === id ? 'aria-current="page"' : ''}>${icon(glyph)}<span>${label}</span>${id==='coach' && state().messages.length ? '<span class="nav-count">'+state().messages.filter(m=>m.direction==='outbound').length+'</span>':''}</a>`; }
function shell(content, title) {
  return `<div class="workspace"><aside class="sidebar">${brand}<nav aria-label="Main navigation">${navItem('home','Overview','home')}${navItem('schedule','My commitment','calendar')}${navItem('coach','Recovery coach','chat')}${navItem('activity','Activity & decisions','activity')}<div class="nav-divider"></div>${navItem('integrations','Connections','link')}${state().demo ? navItem('lab','Demo studio','lab') : ''}${navItem('settings','Settings','settings')}</nav><div class="sidebar-bottom"><div class="sidebar-note">${icon('return')}<p>Recovery over streaks.<span>Coming back is progress.</span></p></div><button class="profile" data-action="logout"><span class="avatar">${esc(state().name.slice(0,1).toUpperCase())}</span><span>${esc(state().name)}<small>${state().demo?'Demo workspace':'Personal workspace'}</small></span>${icon('logout')}</button></div></aside><div class="app-main"><header class="topbar"><div class="breadcrumb">Your workspace <span>/</span> <strong>${title}</strong></div><div class="top-actions"><span class="local-label">${icon('shield')} Free local mode</span><a href="#settings" class="avatar small" aria-label="Account settings">${esc(state().name.slice(0,1).toUpperCase())}</a></div></header>${state().demo ? `<div class="demo-banner">${icon('lab')} <span>You're exploring an isolated demo. <strong>${niceDate(data.now)}, ${time(data.now)}</strong> is the demo clock.</span><a href="#lab">Open demo studio</a></div>` : ''}<main id="main" tabindex="-1" class="content">${content}</main><footer class="app-footer"><span>One session. A fresh start.</span><span>Virtual points only · Your data stays on this server</span></footer></div></div>`;
}
function auth(mode = 'register') {
  return `<main id="main" class="auth-page"><div class="auth-intro">${brand}<div class="intro-content"><div class="intro-mark">${icon('return')}</div><h1>Your next session<br>is a fresh start.</h1><p>You don't need a perfect streak.<br>Just a reason to come back.</p><div class="intro-steps"><div>${icon('calendar')}<span>Make a commitment that fits your life.</span></div><div>${icon('mic')}<span>Keep your own reason close.</span></div><div>${icon('return')}<span>Find your way back after a missed day.</span></div></div></div><span class="intro-footer">A little accountability. A lot of room to be human.</span></div><div class="auth-panel"><div class="auth-box"><span class="pill green">${icon('shield')} Free to run. No API key needed.</span><h2>${mode==='login'?'Welcome back.':'Make room for your comeback.'}</h2><p>${mode==='login'?'Your commitment is right where you left it.':'Start your own plan, or explore the complete recovery loop in the demo.'}</p><form id="auth-form" data-mode="${mode}">${mode==='register'?'<label>Your name<input name="name" autocomplete="name" required maxlength="80" placeholder="What should we call you?"></label>':''}<label>Email address<input name="email" type="email" autocomplete="email" required placeholder="you@example.com"></label><label>Password<input name="password" type="password" minlength="8" maxlength="128" autocomplete="${mode==='login'?'current-password':'new-password'}" required placeholder="At least 8 characters"></label><p id="form-error" class="form-error" role="alert"></p><button class="btn primary wide" type="submit">${mode==='login'?'Sign in':'Create my account'}</button></form><p class="auth-switch">${mode==='login'?'New to Gritfit?':'Already have an account?'} <button class="text-button" data-action="auth-switch" data-mode="${mode==='login'?'register':'login'}">${mode==='login'?'Create an account':'Sign in'}</button></p><div class="or"><span>or take a look around</span></div><button class="btn secondary wide" data-action="demo">${icon('play')} Explore the live demo</button><p class="fine-print">Local accounts use this server's database. No verification email is sent. Demo accounts expire after 24 hours.</p></div></div></main>`;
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
  return `<section class="reason-card"><div class="section-head"><h2>Your reason</h2>${icon('mic')}</div><blockquote>“${esc(c.reason)}”</blockquote><p class="reason-credit">Your words. Your reminder.</p><button class="btn reason-btn" data-action="play">${icon('play')} ${state().voice_available?'Hear my own voice':state().demo?'Preview in device voice':'Record my reason'}</button><small>${state().voice_available?'Your original recording. No voice cloning.':state().demo?'Demo preview uses the device’s standard voice.':'A recording of you, just for you.'}</small></section>`;
}
function sessionCard(w) {
  if (!w) return `<section class="session-card"><h2>Your next step is a little rest.</h2><p>More sessions will appear as your plan moves forward.</p><a href="#schedule" class="btn secondary">See my commitment</a></section>`;
  const c=state().commitment, isRecovery=w.state==='missed'; const available=now()>=new Date(w.opens_at) && now()<=new Date(w.grace_deadline);
  return `<section class="session-card ${isRecovery?'recovery':''}"><div class="session-copy"><span class="pill ${isRecovery?'amber':'green'}">${icon(isRecovery?'return':'clock')} ${isRecovery?'Room for a comeback':w.state==='open'?'Your session is open':'Your next session'}</span><h2>${isRecovery?'A missed day isn’t the end.':esc(c.goal)}</h2><p>${isRecovery?'Your reason is still here. Take a little time for yourself and turn this into a recovery.':'Just '+c.duration_minutes+' minutes to keep a promise to yourself.'}</p><div class="session-meta"><span>${icon('calendar')}${niceDate(w.opens_at)}</span><span>${icon('clock')}${time(w.opens_at)} · ${c.duration_minutes} min</span></div><div class="button-row"><button class="btn primary" data-action="session" data-id="${w.id}" ${!available?'disabled':''}>${icon(w.started_at?'clock':'play')} ${w.started_at?'Continue session':isRecovery?'Start a recovery session':'Start my session'}</button>${isRecovery && w.recovery_state!=='Recommitted'?`<button class="text-button" data-action="recommit" data-id="${w.id}">I'm coming back</button>`:''}</div>${!available?`<small>Opens ${niceDate(w.opens_at)} at ${time(w.opens_at)}.</small>`:''}</div><div class="session-visual" aria-hidden="true"><div class="weight-disc">${icon('weight')}</div><span>SHOW UP<br>FOR YOU.</span></div><div class="session-bottom">${icon('shield')} <span><strong>${w.stake} virtual points held</strong> · Released after completion</span>${isRecovery?`<span>Recovery until ${time(w.grace_deadline)}, ${niceDate(w.grace_deadline)}</span>`:''}</div></section>`;
}
function overview() {
  const s=state(),c=s.commitment; if(!c) return empty();
  const completed=s.windows.filter(w=>w.state==='completed'); const recovered=completed.filter(w=>w.recovered);
  const pending=activeWindow(); const recent=s.messages.filter(m=>m.direction==='outbound').slice(-1)[0];
  return `<div class="page-heading"><div><p class="greeting">Good to see you, ${esc(s.name.split(' ')[0])}.</p><h1>Keep a little promise<br class="mobile-break"> to yourself.</h1><p>Progress is showing up. And finding your way back.</p></div><a class="btn secondary compact" href="#schedule">${icon('calendar')} My commitment</a></div>${c.status==='paused'?'<div class="notice">Your commitment is paused. All outstanding virtual holds were released. Resume in settings when you’re ready.</div>':''}<div class="dashboard-grid"><div class="dashboard-primary"><section class="panel week-panel"><div class="section-head"><h2>A little movement, this week.</h2><span class="muted">${date(now(),{month:'long',year:'numeric'})}</span></div>${weekStrip()}<div class="week-caption"><span><span class="legend-mark"></span> ${c.days.length} sessions planned each week</span><span>Rest is part of the plan.</span></div></section>${sessionCard(pending)}<section class="progress-panel"><div class="section-head"><h2>Every return counts.</h2><span class="muted">Your journey so far</span></div><div class="progress-stats"><div>${icon('weight')}<strong>${completed.length}</strong><span>Sessions completed</span></div><div>${icon('return')}<strong>${recovered.length}</strong><span>Times you came back</span></div><div>${icon('shield')}<strong>${completed.reduce((n,w)=>n+w.stake,0)}</strong><span>Virtual points released</span></div></div></section><section class="panel history-preview"><div class="section-head"><h2>The small steps add up.</h2><a href="#activity">View activity</a></div>${s.events.slice(-3).reverse().map(e=>`<div class="history-row"><span class="history-icon">${icon(e.type.includes('verified')?'check':e.type.includes('missed')?'return':'activity')}</span><div><strong>${esc(eventTitle(e.type))}</strong><span>${esc(e.detail)}</span></div><time>${time(e.created_at)}</time></div>`).join('')}</section></div><aside class="dashboard-secondary">${reasonCard()}<section class="panel coach-preview"><div class="section-head"><h2>A little support</h2><span class="coach-avatar">${icon('chat')}</span></div><span class="pill subtle">Your recovery coach</span><p>${esc(recent?.body || 'One session at a time. Your coach is here when you need a moment to reset.')}</p><a href="#coach" class="btn secondary wide">Talk to my coach</a><small>Local rules engine · No paid AI required</small></section><div class="quiet-note">${icon('sun')}<p>A missed session is a moment.<br>It doesn't have to become your story.</p></div></aside></div>`;
}
function commitmentForm() {
  return `<div class="page-heading"><div><h1>A commitment that fits your life.</h1><p>Keep it small enough to start. Meaningful enough to return to.</p></div></div><form id="commitment-form" class="panel form-panel"><div class="form-section"><h2>What will you make time for?</h2><label>Your goal<input name="goal" required minlength="3" maxlength="120" value="Show up for strength training" placeholder="e.g. Go for an evening walk"></label><label>Why does this matter to you?<textarea name="reason" required minlength="8" maxlength="1000" rows="3" placeholder="In your own words. What would you like to feel, do, or become?"></textarea></label></div><div class="form-section"><h2>Make a little room in your week.</h2><fieldset><legend>Your session days</legend><div class="day-picker">${['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map((d,i)=>`<label><input name="days" value="${i}" type="checkbox" ${[0,2,4].includes(i)?'checked':''}><span>${d}</span></label>`).join('')}</div></fieldset><div class="form-grid"><label>Start time<input name="time" type="time" value="18:00" required></label><label>Session length<select name="duration_minutes"><option value="10">10 minutes</option><option value="20">20 minutes</option><option value="30" selected>30 minutes</option><option value="45">45 minutes</option><option value="60">60 minutes</option></select></label><label>Timezone<select name="timezone"><option value="Asia/Kolkata">India · Asia/Kolkata</option><option value="Europe/London">London · Europe/London</option><option value="America/New_York">New York · America/New_York</option><option value="America/Los_Angeles">Los Angeles · America/Los_Angeles</option><option value="UTC">UTC</option></select></label><label>Virtual points per session<input name="stake" type="number" min="0" max="1000" step="10" value="100" required></label></div><p class="field-help">Points are symbolic. No card, bank account or real payment is involved. Each session has its own stake.</p></div><div class="form-section"><h2>You're in control.</h2><label class="check-label"><input name="voice_consent" type="checkbox"><span>Save and replay a recording of my own reason.<small>Optional. No cloning in local mode. You can delete it at any time.</small></span></label><label class="check-label"><input name="usage_consent" type="checkbox"><span>Allow distraction-time reports for my sessions.<small>Optional. Manual reports are unverified and never trigger a voice intervention on their own.</small></span></label><p class="field-help">After a missed session, you have 24 hours to recover. A promise alone keeps points held. Completion releases them. A forfeit requires an unanswered intervention, expired grace, and three attempts across two channels. You can pause at any time.</p></div><p id="form-error" class="form-error" role="alert"></p><button class="btn primary" type="submit">Save my commitment</button></form>`;
}
const eventTitle = type => ({'commitment.created':'A promise to yourself','window.opened':'Time for a little movement','window.missed':'A new chance to come back','checkin.verified':'You showed up','stake.forfeited':'Virtual stake settled','commitment.recommitted':'You’re coming back','intervention.offered':'Your reason is here','session.started':'Your session has started','demo.reset':'A fresh demo','usage.received':'Distraction signal received'}[type] || type.split('.').join(' ').replace(/^./,c=>c.toUpperCase()));
function schedulePage() {
  if(!state().commitment) return commitmentForm();
  const c=state().commitment;
  return `<div class="page-heading"><div><h1>Your commitment, your pace.</h1><p>${esc(c.goal)} · ${c.days.length} times a week · ${c.time} · ${esc(c.timezone)}</p></div><span class="pill ${c.status==='active'?'green':'amber'}">${esc(c.status)}</span></div><section class="panel schedule-panel"><div class="section-head"><h2>Your sessions</h2><span class="muted">Next two weeks</span></div><div class="session-list">${state().windows.map(w=>`<div class="session-row"><div class="date-tile"><span>${date(w.opens_at,{month:'short'})}</span><strong>${date(w.opens_at,{day:'numeric'})}</strong></div><div class="session-row-info"><strong>${esc(c.goal)}</strong><span>${niceDate(w.opens_at)} · ${time(w.opens_at)} · ${c.duration_minutes} min</span><small>${w.verification?esc(w.verification):w.state==='missed'?'Recovery until '+niceDate(w.grace_deadline)+', '+time(w.grace_deadline):w.stake+' virtual points per session'}</small></div><span class="pill ${w.state==='completed'?'green':w.state==='missed'?'amber':'subtle'}">${w.state==='completed'?(w.recovered?'Recovered':'Completed'):esc(w.state)}</span>${['open','missed'].includes(w.state) && new Date(w.grace_deadline)>now()?`<button class="btn secondary compact" data-action="session" data-id="${w.id}">${w.started_at?'Continue':'Start'}</button>`:''}</div>`).join('')}</div></section>`;
}
function coachPage() {
  return `<div class="page-heading"><div><h1>Here for your next step.</h1><p>A little perspective, whenever you need it.</p></div><span class="pill green">${icon('chat')} Local recovery coach</span></div><div class="coach-layout"><section class="panel conversation"><div class="conversation-head"><span class="coach-avatar">${icon('chat')}</span><div><h2>Your recovery coach</h2><span>Supportive, private, and always on your side.</span></div></div><div class="messages" id="messages" role="log" aria-label="Coach conversation">${state().messages.length?state().messages.map(m=>`<div class="message ${m.direction==='inbound'?'from-you':'from-coach'}"><span>${m.direction==='inbound'?'You':'Gritfit coach'}</span><p>${esc(m.body)}</p><time>${time(m.created_at)}</time></div>`).join(''):'<div class="message from-coach"><span>Gritfit coach</span><p>Start with your reason. What would showing up for yourself make possible?</p></div>'}</div><form id="message-form"><label class="sr-only" for="message-input">Message your coach</label><input id="message-input" name="text" maxlength="1000" required placeholder="What's on your mind?" autocomplete="off"><button class="btn primary" type="submit">Send</button></form><p class="conversation-note">Rule-based support in local mode. Messages are not independently verified check-ins.</p></section><aside>${state().commitment?reasonCard():''}<section class="panel voice-panel"><h2>Keep your own voice close.</h2><p>Read your saved reason into a short recording. We play your actual words back to you.</p><div class="button-row"><button class="btn secondary" data-action="record" ${!state().commitment?.voice_consent?'disabled':''}>${icon('mic')} <span id="record-label">Record my reason</span></button></div><p id="record-status" class="field-help" role="status">${state().commitment?.voice_consent?'Up to 30 seconds. Microphone permission is needed.':'Enable recording consent in settings first.'}</p>${state().voice_available?'<audio controls src="/api/voice" aria-label="Your recorded reason"></audio><button class="text-button danger-text" data-action="delete-voice">Delete recording</button>':''}</section></aside></div>`;
}
function activityPage() {
  return `<div class="page-heading"><div><h1>Every step has a story.</h1><p>A transparent record of what happened, and why.</p></div><a class="btn secondary compact" href="/api/export" download>${icon('download')} Export my data</a></div><section class="panel"><div class="section-head"><h2>Recovery decisions</h2><span class="pill subtle">Local rules engine</span></div>${state().agent_runs.length?state().agent_runs.slice().reverse().map(r=>`<article class="decision-row"><span class="decision-icon">${icon('shield')}</span><div><h3>${esc(r.action.replaceAll('_',' '))}</h3><p>${esc(r.rule)}</p><small>${esc(r.event)} · ${niceDate(r.created_at)}, ${time(r.created_at)}</small></div></article>`).join(''):'<p class="empty-copy">Your first recovery decision will appear here when a session opens or you check in.</p>'}</section><section class="panel activity-panel"><div class="section-head"><h2>Event history</h2><span class="muted">${state().events.length} recorded events</span></div>${state().events.slice().reverse().map(e=>`<div class="event-row"><span class="event-dot"></span><div><strong>${esc(eventTitle(e.type))}</strong><p>${esc(e.detail)}</p><small>${niceDate(e.created_at)}, ${time(e.created_at)}</small></div></div>`).join('') || '<p class="empty-copy">Your first small step will appear here.</p>'}</section>`;
}
function labPage() {
  if(!state().demo) return `<h1>Your personal workspace</h1><p>Sign out and open a demo to explore simulated events without changing your data.</p>`;
  const w=state().windows[0];
  const steps=[['miss','Miss a session','Close the session window with no check-in. Expect a gentle nudge.'],['partial','Sync partial usage','An incomplete report must keep the stake held and avoid escalation.'],['complete','Sync complete usage','22 minutes out of 30 with full demo coverage triggers the reminder.'],['recommit','Choose to come back','Record a clear promise. The stake stays held.'],['recover','Verify recovery','Simulate workout evidence and release the virtual points.'],['forfeit','Try the no-response ending','Simulate three attempts, two channels and grace expiry.']];
  return `<div class="page-heading"><div><h1>A whole recovery, in a few minutes.</h1><p>Real application code. An isolated virtual clock. Clearly simulated external evidence.</p></div><button class="btn secondary compact" data-action="lab" data-step="reset">${icon('return')} Reset scenario</button></div><div class="lab-summary"><div><span>Session state</span><strong>${esc(w.recovery_state)}</strong></div><div><span>Virtual stake</span><strong>${w.stake} pts · ${esc(w.stake_status)}</strong></div><div><span>Demo clock</span><strong>${time(data.now)}, ${niceDate(data.now)}</strong></div></div><section class="panel scenario-list"><div class="section-head"><h2>Walk through the recovery loop</h2><a href="#activity">Watch the decision log</a></div>${steps.map(([id,title,description],i)=>`<div class="scenario-row"><span class="step-number">${i+1}</span><div><h3>${title}</h3><p>${description}</p></div><button class="btn secondary compact" data-action="lab" data-step="${id}">Run step</button></div>`).join('')}</section><div class="notice">For a presentation: run steps 1–5 to show recovery, then reset and run 1, 3 and 6 to show the guarded alternative. No external call, charge, or OS data collection happens in this lab.</div><section class="panel"><h2>The important distinction</h2><p>The dashboard, database, timers, messages, rules and audit trail are live. Evidence and provider deliveries in this scenario are simulations. The Connections page shows the configuration status of external adapters.</p></section>`;
}
function settingsPageBase() {
  const c=state().commitment;
  return `<div class="page-heading"><div><h1>Your plan. Your boundaries.</h1><p>Change what you share, take a pause, or take your data with you.</p></div></div><form id="settings-form" class="panel form-panel"><h2>About you</h2><label>Your name<input name="name" value="${esc(state().name)}" required maxlength="80"></label><p class="field-help">${esc(data.user.email || 'Isolated demo account. Expires after 24 hours.')}</p>${c?`<div class="form-section"><h2>Consent & reminders</h2><label class="check-label"><input name="voice_consent" type="checkbox" ${c.voice_consent?'checked':''}><span>Save and replay my own voice.<small>Turning this off permanently deletes your saved recording.</small></span></label><label class="check-label"><input name="usage_consent" type="checkbox" ${c.usage_consent?'checked':''}><span>Allow session distraction-time reports.<small>Turning this off clears stored usage reports. No app content is collected.</small></span></label><p class="field-help">Voice interventions respect 9 PM–8 AM quiet hours in ${esc(c.timezone)}, and are limited to one per day and two per week. Consent version ${esc(c.consent_version)}.</p></div>`:''}<p id="form-error" class="form-error" role="alert"></p><button class="btn primary" type="submit">Save settings</button></form>${c?`<section class="panel settings-section"><div><h2>${c.status==='active'?'Need a little space?':'Ready when you are.'}</h2><p>${c.status==='active'?'Pause the plan and release all outstanding virtual holds. Come back when it works for you.':'Resume your plan to schedule future sessions again.'}</p></div><button class="btn secondary" data-action="${c.status==='active'?'pause':'resume'}">${c.status==='active'?'Pause my commitment':'Resume my commitment'}</button></section>`:''}<section class="panel settings-section"><div><h2>Your data belongs to you.</h2><p>Export your plan, messages, events and original voice recording as JSON.</p></div><a href="/api/export" class="btn secondary" download>${icon('download')} Export my data</a></section><section class="panel settings-section"><div><h2>Delete this account</h2><p>Permanently remove all your records and recordings from this server.</p></div><button class="btn secondary danger-text" data-action="delete-account">Delete my account</button></section>`;
}
function settingsPage() { return settingsPageBase()+`<section class="panel settings-section"><div><h2>Finished for now?</h2><p>Your progress is saved on this server.</p></div><button class="btn secondary" data-action="logout">Sign out</button></section>`; }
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
function integrationsPage() { return integrationsPageBase()+connectionControls(); }
function connectionRows(rows) {
  return rows.map(r=>`<div class="connection-row"><span class="connection-icon">${icon(r.id?.includes('voice')||r.id?.includes('gnani')?'mic':r.id?.includes('pine')?'shield':r.id?.includes('whatsapp')?'chat':'link')}</span><div><h3>${esc(r.name || r.provider || r.id)}</h3><p>${esc(r.description || r.mode || (r.configured?'Server configuration is present.':'Credentials have not been configured.'))}</p></div><span class="pill ${r.configured&&r.enabled?'green':'subtle'}">${r.configured?(r.enabled?'Configured':'Configured · disabled'):'Not configured'}</span></div>`).join('');
}
async function loadConnections() {
  if(route!=='integrations') return;
  try { const r=await api('/integrations'); connections=r.providers || r; if($('#connections-list')) $('#connections-list').innerHTML=connectionRows(connections); } catch(e) { if($('#connections-list')) $('#connections-list').textContent=e.message; }
  if(!state().demo) try {const r=await api('/devices'); const rows=r.devices || []; if($('#device-list')) $('#device-list').innerHTML=rows.map(d=>`<div class="device-row"><span>${esc(d.name || 'Android device')}</span><button class="text-button danger-text" data-action="revoke-device" data-id="${esc(d.id)}">Revoke</button></div>`).join(''); } catch {}
  if(!state().demo) try {
    const r=await api('/integrations/jobs');
    if($('#provider-jobs'))$('#provider-jobs').innerHTML=r.jobs.length?r.jobs.map(j=>`<div class="device-row"><span>${esc(j.kind)}<small>${esc(j.result||'')}</small></span><span class="pill subtle">${esc(j.status)}</span></div>`).join(''):'<p class="empty-copy">No external requests yet. Local mode needs none.</p>';
    if($('#sandbox-orders'))$('#sandbox-orders').innerHTML=r.stakes.map(s=>{
      let checkout='';try {const u=new URL(s.checkout_url);if(u.protocol==='https:')checkout=`<a class="btn secondary compact" href="${esc(u.href)}" target="_blank" rel="noopener noreferrer">Open sandbox checkout</a>`;}catch{}
      return `<div class="device-row"><span>${s.amount_paise} paise · ${esc(s.status)}</span>${checkout}<button class="text-button" data-action="reconcile-stake" data-id="${esc(s.window_id)}">Reconcile</button></div>`;
    }).join('');
  } catch(e) {if($('#provider-jobs'))$('#provider-jobs').textContent=e.message;}
}
function timerPage() {
  const w=state().windows.find(w=>w.id===sessionStorage.getItem('gritfit_window')) || activeWindow();
  if(!w) return empty();
  return `<div class="page-heading"><div><h1>A little time, just for you.</h1><p>${esc(state().commitment.goal)}</p></div><a href="#home" class="btn secondary compact">Back to overview</a></div><section class="panel timer-panel">${icon('weight','timer-icon')}<h2>${w.state==='completed'?'You showed up.':w.started_at?'You’ve already started. Keep going.':'Ready when you are.'}</h2><div class="timer-value" id="timer-value" role="timer" aria-label="Time remaining">--:--</div><p>${state().commitment.duration_minutes} minutes of room for yourself.</p><div class="timer-actions">${w.state==='completed'?'<a href="#home" class="btn primary">Back to my progress</a>':w.started_at?`<button class="btn primary" data-action="finish" data-id="${w.id}" id="finish-button" disabled>Finish my session</button>${state().demo?'<button class="btn secondary" data-action="lab" data-step="finish_timer">Advance demo timer & finish</button>':''}`:`<button class="btn primary" data-action="start" data-id="${w.id}">${icon('play')} Start my session</button>`}</div><p class="field-help">The server records elapsed time. This is app-timed, low-assurance evidence; it doesn't independently verify exercise.</p>${w.state!=='completed'?`<button class="text-button" data-action="checkin" data-id="${w.id}">Save a self-reported check-in instead</button>`:''}</section>`;
}
function updateTimer() {
  if(route!=='session'||!state()?.commitment) return;
  const w=state().windows.find(w=>w.id===sessionStorage.getItem('gritfit_window')) || activeWindow();
  if(!w || !$('#timer-value')) return;
  const seconds = w.state==='completed'?0:w.started_at?Math.max(0, Math.ceil((new Date(w.started_at).getTime()+state().commitment.duration_minutes*60000-now().getTime())/1000)):state().commitment.duration_minutes*60;
  $('#timer-value').textContent=String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0');
  if($('#finish-button')) $('#finish-button').disabled=seconds>0;
}
function render() {
  const savedFocus = document.activeElement?.id;
  if(!data) { app.innerHTML=auth(); return; }
  const views={home:[overview,'Overview'],schedule:[schedulePage,'My commitment'],new:[commitmentForm,'New commitment'],coach:[coachPage,'Recovery coach'],activity:[activityPage,'Activity & decisions'],lab:[labPage,'Demo studio'],settings:[settingsPage,'Settings'],session:[timerPage,'Your session'],integrations:[integrationsPage,'Connections']};
  const [view,title]=views[route] || views.home;
  app.innerHTML=shell(view(),title); document.title=title+' · Gritfit';
  if(savedFocus && document.getElementById(savedFocus)) document.getElementById(savedFocus).focus({preventScroll:true});
  if(route==='coach'&&$('#messages')) $('#messages').scrollTop=$('#messages').scrollHeight;
  updateTimer();
}

async function playReason() {
  if(!state().commitment) return;
  if(!state().commitment.voice_consent) {notify('Enable recording consent in settings first.');go('settings');return;}
  if(state().voice_available) {
    const audio=new Audio('/api/voice'); await audio.play();
    audio.addEventListener('ended', async()=>{
      const pending=[...state().interventions].reverse().find(i=>!i.played_at);
      if(pending) try {await change('/actions',{action:'played',window_id:pending.window_id});} catch(e){notify(e.message,true);}
    },{once:true});
  } else if(state().demo && 'speechSynthesis' in window) {
    speechSynthesis.cancel(); const utterance=new SpeechSynthesisUtterance(state().commitment.reason);utterance.rate=.9;speechSynthesis.speak(utterance);notify('Demo preview: standard device voice, not a voice clone.');
  } else go('coach');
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
document.addEventListener('click', async e=>{
  const b=e.target.closest('[data-action]'); if(!b||busy)return;
  const action=b.dataset.action;
  if(action==='auth-switch'){app.innerHTML=auth(b.dataset.mode);return;}
  if(action==='delete-account'){$('#confirm-dialog').showModal();return;}
  busy=true;b.disabled=true;
  try {
    if(action==='demo'){accept(await api('/auth/demo',{method:'POST'}));go('home');render();}
    else if(action==='logout'){await api('/auth/logout',{method:'POST'});data=undefined;connections=undefined;render();}
    else if(action==='session'){sessionStorage.setItem('gritfit_window',b.dataset.id);go('session');}
    else if(['start','finish','checkin','recommit','pause','resume'].includes(action)) await change('/actions',{action,window_id:b.dataset.id},action==='checkin'?'Self-report saved. Points remain held.':action==='finish'?'You showed up. Your virtual points are released.':action==='pause'?'Your commitment is paused.':action==='recommit'?'Your promise is saved. Points stay held.':undefined);
    else if(action==='lab')await change('/lab',{step:b.dataset.step},'Demo step recorded.');
    else if(action==='play')await playReason();
    else if(action==='record')await recordVoice();
    else if(action==='prepare-gnani')await change('/integrations/gnani/prepare',{confirm_send_recording:true},'Your Gnani reminder voice is prepared.');
    else if(action==='refresh-connections')await loadConnections();
    else if(action==='reconcile-stake'){await api('/integrations/stakes/reconcile',{method:'POST',body:JSON.stringify({window_id:b.dataset.id})});notify('Read-only reconciliation queued.');await loadConnections();}
    else if(action==='delete-voice'){accept(await api('/voice',{method:'DELETE'}));render();notify('Your recording was deleted.');}
    else if(action==='pair-device'){
      const r=await api('/devices/pair',{method:'POST',body:JSON.stringify({name:'My Android'})});
      const token=r.token||r.device_token;const box=$('#pair-result');box.replaceChildren();const p=document.createElement('p');p.textContent='Copy this token into the Android companion. It is only shown once. Keep it private.';const code=document.createElement('code');code.textContent=token;box.append(p,code);await loadConnections();
    } else if(action==='revoke-device'){await api('/devices/'+encodeURIComponent(b.dataset.id),{method:'DELETE'});await loadConnections();notify('Device access revoked.');}
  } catch(err){notify(err.message,true);} finally{busy=false;if(b.isConnected)b.disabled=false;}
});
document.addEventListener('submit', async e=>{
  const form=e.target;if(!['auth-form','commitment-form','message-form','settings-form','external-form','sandbox-form'].includes(form.id))return;
  e.preventDefault();if(busy)return;busy=true;const submit=$('button[type="submit"]',form);submit.disabled=true;
  const values=new FormData(form);const fields=Object.fromEntries(values.entries());const error=$('[role="alert"]',form);if(error)error.textContent='';
  try {
    if(form.id==='auth-form'){accept(await api('/auth/'+form.dataset.mode,{method:'POST',body:JSON.stringify(fields)}));go(state().commitment?'home':'new');render();}
    else if(form.id==='commitment-form'){
      const p={...fields,days:values.getAll('days').map(Number),duration_minutes:Number(fields.duration_minutes),stake:Number(fields.stake),voice_consent:values.has('voice_consent'),usage_consent:values.has('usage_consent')};
      if(!p.days.length)throw new Error('Choose at least one session day.');
      await change('/commitment',p,'Your commitment is saved.');go('home');
    } else if(form.id==='message-form'){await change('/messages',{text:fields.text});$('#message-input')?.focus();}
    else if(form.id==='settings-form')await change('/settings',{name:fields.name,...(state().commitment?{voice_consent:values.has('voice_consent'),usage_consent:values.has('usage_consent')}: {})},'Settings saved.');
    else if(form.id==='external-form')await change('/integrations/contact',{phone:fields.phone,consent:values.has('consent')},'Pilot sharing settings saved.');
    else if(form.id==='sandbox-form'){await api('/integrations/stakes',{method:'POST',body:JSON.stringify({window_id:fields.window_id,amount_paise:Number(fields.amount_paise),sandbox_only:values.has('sandbox_only')})});notify('Sandbox checkout queued. Refresh receipts after the worker runs.');await loadConnections();}
  } catch(err){if(error)error.textContent=err.message;else notify(err.message,true);}finally{busy=false;if(submit.isConnected)submit.disabled=false;}
});
$('[data-close-dialog]').addEventListener('click',()=>$('#confirm-dialog').close());
$('#confirm-delete').addEventListener('click',async()=>{try{await api('/account',{method:'DELETE'});$('#confirm-dialog').close();data=undefined;render();notify('Your account and its data have been deleted.');}catch(e){notify(e.message,true);}});
window.addEventListener('hashchange',()=>{
  if(recorder?.state==='recording')recorder.stop();
  route=location.hash.slice(1)||'home';render();$('#main')?.focus({preventScroll:true});window.scrollTo(0,0);
});
setInterval(updateTimer,1000);
setInterval(async()=>{if(data&&!busy&&!document.hidden&&!recorder?.state?.includes('recording')&&!['coach','settings','new'].includes(route))try{const result=await api('/state');const changed=JSON.stringify(result.state)!==JSON.stringify(state());accept(result);if(changed)render();}catch{}},30000);
try{accept(await api('/state'));}catch{}
render();
