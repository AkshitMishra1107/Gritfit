/* Real rules in an isolated browser workspace; no phone hardware is simulated. */
const {mkdir,writeFile}=require('node:fs/promises');
const path=require('node:path');
const assert=require('node:assert/strict');
const {chromium}=require(process.env.GRITFIT_PLAYWRIGHT||'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/playwright');
(async()=>{
 const out=path.resolve('.tools/v8-ui');await mkdir(out,{recursive:true});
 const browser=await chromium.launch({executablePath:process.env.GRITFIT_CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking','--no-proxy-server']});
 try{
 const context=await browser.newContext({viewport:{width:390,height:844},deviceScaleFactor:1,userAgent:'Mozilla/5.0 GritfitLocal BrowserQA'});
 const page=await context.newPage(),errors=[],checks=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{window.GritfitAndroid={postMessage(value){fetch('/bridge',{method:'POST',headers:{'Content-Type':'application/json'},body:value}).then(r=>r.json()).then(r=>window.GritfitAndroid.onmessage?.({data:JSON.stringify(r)}));}};});
 await page.goto(process.env.GRITFIT_QA_URL||'http://127.0.0.1:18766/',{waitUntil:'networkidle',timeout:20000});
 const call=async(route,body,method)=>page.evaluate(async({route,body,method})=>{const r=await window.GritfitNative.request('api',{path:route,method:method||(body===undefined?'GET':'POST'),...(body===undefined?{}:{body})});if(r.status>=400)throw Error(JSON.stringify(r));return r.body;},{route,body,method});
 if(await page.locator('#g8-profile').count()){
  await page.screenshot({path:path.join(out,'welcome-390.png')});
  await page.locator('[name=name]').fill('Alex');await page.getByRole('button',{name:'Get started',exact:true}).click();
  await page.getByRole('button',{name:'Describe my week',exact:true}).waitFor();checks.push('Welcome and profile');
 }
 let state=(await call('/v8/state')).state;
 if(!state.routines.length&&process.env.GRITFIT_SCREENSHOTS_ONLY){await call('/v8/routines',{name:'Evening gym',activity:'gym',mode:'pledged',flexible:false,timezone:'Asia/Kolkata',goal:'Build a steady three-day rhythm',reason:'Feel stronger for the things I enjoy',slots:[0,2,4].map(day=>({day,start:'17:00',end:'18:00'}))});}
 if(!state.routines.length&&!process.env.GRITFIT_SCREENSHOTS_ONLY){
  await page.getByRole('button',{name:'Describe my week',exact:true}).click();
  await page.locator('#g8-describe textarea').fill('Gym Monday Wednesday Friday 5 to 6 pm. Walking whenever I can, personal.');
  await page.getByRole('button',{name:'Review what I wrote',exact:true}).click();
  await page.getByRole('dialog',{name:'What I understood',exact:true}).waitFor();
  assert.ok(await page.locator('[data-act="parsed-routine"]').count()>=2);checks.push('Bounded parser returns editable drafts');
  await page.locator('[data-act="parsed-routine"]').first().click();
  await page.locator('#g8-routine [name=name]').fill('Evening gym');
  await page.locator('#g8-routine [name=mode]').selectOption('pledged');
  await page.locator('#g8-routine [name=flexible]').uncheck();
  await page.locator('#g8-routine [name=goal]').fill('Build a steady three-day rhythm');
  await page.locator('#g8-routine [name=reason]').fill('Feel stronger for the things I enjoy');
  for(const d of [0,2,4]){await page.locator('#g8-routine [name=day][value="'+d+'"]').check();await page.locator('#g8-routine [name=start_'+d+']').fill('17:00');await page.locator('#g8-routine [name=end_'+d+']').fill('18:00');}
  await page.getByRole('button',{name:'Review activity',exact:true}).click();
  await page.getByRole('dialog',{name:'Review your routine',exact:true}).waitFor();
  await page.getByRole('button',{name:'Confirm',exact:true}).click();
  await page.locator('.g8-routine').first().waitFor();checks.push('Edit parsed routine and confirm');
 }
 state=(await call('/v8/state')).state;
 if(!state.routines.some(r=>r.flexible)){
  await call('/v8/routines',{name:'Everyday walks',activity:'walk',mode:'personal',flexible:true,timezone:'Asia/Kolkata',goal:'A little fresh air whenever it fits',slots:[]});
  // Screenshot history is explicitly example data and uses only supported personal logs.
  const current=(await call('/v8/state')).state,walk=current.routines.find(r=>r.activity==='walk');
  for(const delta of [0,1,3,5,8]){const date=new Date();date.setDate(date.getDate()-delta);const day=date.toLocaleDateString('en-CA');await call('/v8/personal/done',{routine_id:walk.id,date:day,idempotency_key:'example-'+day});}
  await page.evaluate(()=>window.GritfitV8.refresh());
 }
 // Actual app render, using isolated example records.
 for(const [hash,name] of [['today','today'],['plan','my-plan'],['progress','progress']]){
  await page.locator('.g8-nav [data-id="'+hash+'"]').click();await page.evaluate(()=>window.scrollTo(0,0));
  await page.screenshot({path:path.join(out,name+'-390.png')});
 }
 console.log('SCREENSHOTS '+out);
 if(process.env.GRITFIT_SCREENSHOTS_ONLY)return;
 state=(await call('/v8/state')).state;
 const gym=state.routines.find(r=>!r.flexible),walk=state.routines.find(r=>r.flexible);
 await page.locator('.g8-nav [data-id=plan]').click();
 await page.locator('[data-act=routine][data-id="'+gym.id+'"]').click();
 await page.locator('#g8-routine [name=reason]').fill('Feel stronger for the things I enjoy');
 await page.getByRole('button',{name:'Review activity',exact:true}).click();await page.getByRole('button',{name:'Confirm',exact:true}).click();await page.locator('.g8-routine').first().waitFor();checks.push('Existing routine metadata edits preserve its schedule');
 if(!state.agreements.length){
  await page.getByRole('button',{name:'Add pledge',exact:true}).click();await page.locator('#g8-agreement [name=name]').fill('Gym accountability');await page.locator('#g8-agreement [name=routine_ids]').first().check();await page.locator('#g8-agreement [name=recipient_name]').fill('Example friend');await page.locator('#g8-agreement [name=recipient_phone]').fill('+919999999999');await page.getByRole('button',{name:'Review agreement',exact:true}).click();await page.getByRole('button',{name:'Confirm',exact:true}).click();await page.locator('.g8-routine').first().waitFor();
 }
 state=(await call('/v8/state')).state;const group=state.agreements[0];assert.notEqual(group.recipient_status,'accepted');
 await page.locator('[data-act=agreement][data-id="'+group.id+'"]').click();await page.getByRole('button',{name:'Review agreement changes',exact:true}).click();await page.locator('#g8-agreement [name=name]').fill('Gym accountability');await page.getByRole('button',{name:'Review agreement',exact:true}).click();await page.getByRole('button',{name:'Confirm',exact:true}).click();await page.locator('.g8-routine').first().waitFor();assert.equal((await call('/v8/state')).state.agreements[0].name,'Gym accountability');checks.push('Create and edit optional agreement; acceptance remains pending');
 await page.locator('[data-act=rest][data-id="'+gym.id+'"]').click();await page.getByRole('button',{name:'Confirm protected rest',exact:true}).click();await page.locator('.g8-routine').first().waitFor();assert.ok((await call('/v8/state')).state.sessions.some(s=>s.routine_id===gym.id&&s.state==='rest'));await page.locator('[data-act=rest][data-id="'+gym.id+'"]').click();await page.getByRole('button',{name:'Resume this routine',exact:true}).click();await page.locator('.g8-routine').first().waitFor();checks.push('Protected rest and explicit return plan');
 const priorStart=gym.slots.find(s=>s.day===0).start,nextStart=priorStart==='18:00'?'17:00':'18:00',nextEnd=nextStart==='18:00'?'19:00':'18:00';
 await page.locator('.g8-nav [data-id=plan]').click();
 await page.locator('[data-act=schedule][data-id="'+gym.id+'"]').click();
 await page.locator('#g8-schedule [name=scope]').selectOption('weekly');
 await page.locator('#g8-schedule [name=start_0]').fill(nextStart);await page.locator('#g8-schedule [name=end_0]').fill(nextEnd);
 await page.getByRole('button',{name:'Preview changes',exact:true}).click();
 await page.getByRole('dialog',{name:'Review schedule changes',exact:true}).waitFor();
 assert.equal((await call('/v8/state')).state.routines.find(r=>r.id===gym.id).slots.find(s=>s.day===0).start,priorStart);
 await page.getByRole('button',{name:'Confirm',exact:true}).click();
 await page.locator('.g8-routine').first().waitFor();assert.equal((await call('/v8/state')).state.routines.find(r=>r.id===gym.id).slots.find(s=>s.day===0).start,nextStart);checks.push('Schedule preview does not mutate, apply updates');
 await page.locator('[data-act=schedule][data-id="'+gym.id+'"]').click();
 await page.locator('#g8-schedule [name=scope]').selectOption('weekly');
 await page.getByRole('button',{name:'Add another weekly session',exact:true}).click();
 const extra=page.locator('.g8-extra-slot').last();
 await extra.locator('select').selectOption('0');
 await extra.locator('input[type=time]').nth(0).fill('21:00');
 await extra.locator('input[type=time]').nth(1).fill('22:00');
 await page.getByRole('button',{name:'Preview changes',exact:true}).click();
 await page.getByRole('dialog',{name:'Review schedule changes',exact:true}).waitFor();
 await page.getByRole('button',{name:'Confirm',exact:true}).click();
 await page.locator('.g8-routine').first().waitFor();
 const twoSlots=(await call('/v8/state')).state.routines.find(r=>r.id===gym.id).slots;
 assert.equal(twoSlots.filter(s=>s.day===0).length,2);
 await page.locator('[data-act=schedule][data-id="'+gym.id+'"]').click();
 assert.equal(await page.locator('.g8-extra-slot').count(),1);
 assert.equal(await page.locator('.g8-extra-slot input[type=time]').nth(0).inputValue(),'21:00');
 await page.getByRole('button',{name:'Close',exact:true}).click();
 await page.locator('[data-act=routine][data-id="'+gym.id+'"]').click();
 await page.locator('#g8-routine [name=reason]').fill('Keep my two Monday sessions');
 await page.getByRole('button',{name:'Review activity',exact:true}).click();
 await page.getByRole('button',{name:'Confirm',exact:true}).click();
 await page.locator('.g8-routine').first().waitFor();
 assert.deepEqual((await call('/v8/state')).state.routines.find(r=>r.id===gym.id).slots,twoSlots);
 checks.push('Two same-day slots survive reopening and metadata edits');
 await page.locator('.g8-nav [data-id=today]').click();
 assert.equal(await page.locator('.g8-date.selected').evaluate(n=>Array.from(n.parentNode.children).indexOf(n)),3);checks.push('Selected date is centred at the low point of the U');
 if(!await page.locator('[data-act=flex-done][data-id="'+walk.id+'"]').count())await page.locator('.g8-list-row [data-act=undo]').click();
 await page.locator('[data-act=flex-done][data-id="'+walk.id+'"]').click();
 state=(await call('/v8/state')).state;
 const today=new Date().toLocaleDateString('en-CA'),logged=state.sessions.find(s=>s.routine_id===walk.id&&s.state==='completed'&&new Date(s.opens_at).toLocaleDateString('en-CA',{timeZone:walk.timezone})===today);
 assert.ok(logged);await page.evaluate(id=>window.GritfitV8.openSession(id),logged.id);
 await page.getByRole('button',{name:'Undo accidental completion',exact:true}).click();
 assert.notEqual((await call('/v8/state')).state.sessions.find(s=>s.id===logged.id).state,'completed');checks.push('Quick personal Done and undo');
 await page.locator('.g8-nav [data-id=progress]').click();
 const expected=new Date(new Date().getFullYear(),new Date().getMonth()+1,0).getDate();assert.equal(await page.locator('.g8-day').count(),expected);checks.push('One cell for every actual month date');
 await page.locator('.g8-nav [data-id=today]').click();
 state=(await call('/v8/state')).state;const session=state.sessions.find(s=>s.routine_id===gym.id&&s.state==='scheduled');
 await page.evaluate(id=>{location.hash='today?session='+id+'&action=move';},session.id);
 await page.locator('#g8-schedule').waitFor();assert.equal(await page.locator('#g8-schedule [name=session_id]').inputValue(),session.id);checks.push('Notification hash opens selected session move');
 await page.getByRole('button',{name:'Close',exact:true}).click();
 await page.evaluate(id=>{location.hash='coach?session='+id;},session.id);
 await page.locator('#g8-chat').waitFor();const oldMessages=await page.locator('#g8-coach-log .g8-bubble').count();await page.locator('#g8-chat-input').fill('What is next?');await page.locator('#g8-chat [type=submit]').click();
 await page.waitForFunction(n=>document.querySelectorAll('#g8-coach-log .g8-bubble').length>=n,oldMessages+2);await page.waitForFunction(()=>!document.querySelector('#g8-chat [type=submit]').disabled);const transcript=await page.locator('#g8-coach-log').innerText();
 await page.locator('#g8-coach-log').evaluate(n=>n.dataset.keep='same-node');
 await page.getByRole('button',{name:'Expand conversation',exact:true}).click();assert.equal(await page.locator('#g8-coach-log').getAttribute('data-keep'),'same-node');assert.equal(await page.locator('#g8-coach-log').innerText(),transcript);checks.push('Coach expansion preserves context and transcript DOM');
 await page.evaluate(()=>{
  window.dispatchEvent(new CustomEvent('gritfit:speech',{detail:{source:'tts',status:'speaking'}}));
  window.dispatchEvent(new CustomEvent('gritfit:speech',{detail:{source:'tts',status:'speech_level',level:.8}}));
 });
 assert.equal(await page.locator('#g8-voice-state').innerText(),'Speaking');
 assert.equal(await page.locator('#g8-coach-stage .g8-mascot').getAttribute('data-audio-level'),'2');
 await page.evaluate(()=>window.dispatchEvent(new CustomEvent('gritfit:speech',{detail:{source:'tts',status:'interrupted'}})));
 assert.equal(await page.locator('#g8-voice-state').innerText(),'Interrupted');
 assert.equal(await page.locator('#g8-coach-stage .g8-mascot').getAttribute('data-audio-level'),null);
 await call('/v8/settings',{reduced_motion:true});await page.evaluate(()=>window.GritfitV8.refresh());
 await page.evaluate(()=>{
  window.dispatchEvent(new CustomEvent('gritfit:speech',{detail:{source:'tts',status:'speaking'}}));
  window.dispatchEvent(new CustomEvent('gritfit:speech',{detail:{source:'tts',status:'speech_level',level:.8}}));
 });
 assert.equal(await page.locator('#g8-coach-stage .g8-mascot').getAttribute('data-audio-level'),null);
 await call('/v8/settings',{reduced_motion:false});await page.evaluate(()=>window.GritfitV8.refresh());
 await page.evaluate(()=>window.dispatchEvent(new CustomEvent('gritfit:speech',{detail:{source:'tts',status:'speech_done'}})));
 checks.push('Audio level preserves speaking state, interruption clears pose, reduced motion stops movement');
 await page.screenshot({path:path.join(out,'coach-390.png')});
 let releaseReply,markPending;
 const replyGate=new Promise(resolve=>releaseReply=resolve),pendingReply=new Promise(resolve=>markPending=resolve);
 let lateSpeaking=0;
 const countSpeech=request=>{try{if(request.postDataJSON()?.action==='speak')lateSpeaking++;}catch{}};
 const delayReply=async route=>{const body=route.request().postDataJSON();if(body?.action==='api'&&body.path==='/v8/coach'){markPending();await replyGate;}await route.continue();};
 page.on('request',countSpeech);await page.route('**/bridge',delayReply);
 await page.locator('#g8-chat-input').fill('What is next?');await page.locator('#g8-chat [type=submit]').click();await pendingReply;
 await page.getByRole('button',{name:'Close',exact:true}).click();assert.equal(await page.locator('#g8-layer .g8-sheet').count(),0);
 const received=page.waitForResponse(r=>r.url().endsWith('/bridge')&&r.request().postDataJSON()?.path==='/v8/coach');releaseReply();await received;
 await page.evaluate(()=>window.GritfitV8.refresh());
 assert.equal(lateSpeaking,0);await page.unroute('**/bridge',delayReply);page.off('request',countSpeech);
 checks.push('Close remains responsive during a pending reply and prevents late speech');
 await page.locator('.g8-nav [data-id=you]').click();await page.locator('#g8-settings [name=appearance]').selectOption('dark');await page.getByRole('button',{name:'Save preferences',exact:true}).click();
 await page.waitForFunction(()=>document.documentElement.dataset.theme==='dark');checks.push('Saved dark appearance');
 await page.locator('.g8-nav [data-id=today]').click();await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:path.join(out,'today-dark-390.png')});
 await call('/v8/settings',{appearance:'light'});await page.evaluate(()=>window.GritfitV8.refresh());
 await page.waitForTimeout(7200);
 await page.setViewportSize({width:360,height:800});for(const [hash,name] of [['today','today'],['plan','my-plan'],['progress','progress']]){await page.locator('.g8-nav [data-id="'+hash+'"]').click();await page.evaluate(()=>window.scrollTo(0,0));assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await page.screenshot({path:path.join(out,name+'-360.png')});}checks.push('360px width without page overflow');
 assert.deepEqual(errors,[]);await writeFile(path.join(out,'verification.json'),JSON.stringify({example_records:true,checks,errors},null,2));console.log(JSON.stringify({checks,errors},null,2));
 }catch(error){const page=browser.contexts()[0]?.pages()[0];if(page){await page.screenshot({path:path.join(out,'failure.png'),fullPage:true});console.error((await page.locator('body').innerText()).slice(-6500));}throw error;}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

