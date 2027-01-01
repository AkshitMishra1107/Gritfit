/* Real rules in an isolated browser workspace; no phone hardware is simulated. */
const {mkdir,writeFile,readFile}=require('node:fs/promises');
const path=require('node:path');
const assert=require('node:assert/strict');
const chromium=process.argv.includes('--source-checks')?null:require(process.env.GRITFIT_PLAYWRIGHT||'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/playwright').chromium;
async function verifySourceChecks(){
 const vm=require('node:vm'),source=await readFile(path.resolve('web/app-v8.js'),'utf8'),cut=source.lastIndexOf('  try{await api("/v8/state")');
 assert.ok(cut>0,'App startup boundary exists');
 const events={},windowEvents={},nodes={},actions=[],view={title:'',html:''};
 const app={addEventListener(type,fn){events[type]=fn;}};
 const doc={getElementById(){return app;},querySelector(selector){return nodes[selector]||null;},querySelectorAll(){return [];},addEventListener(){},contains(){return true;}};
 class TestFormData{constructor(form){this.form=form;}get(name){return this.getAll(name)[0]??null;}getAll(name){const value=this.form.elements[name];return value&&value.items?value.items:value&&value.value!=null?[value.value]:[];}}
 const sandbox={document:doc,window:{addEventListener(type,fn){windowEvents[type]=fn;},matchMedia(){return {matches:false};},GritfitNative:{async request(action,values){actions.push({action,values});return action==='api'?{status:200,body:sandbox.window.__fixture}:{status:'cancelled'};}}},location:{hash:''},Intl,Date,URLSearchParams,FormData:TestFormData,setTimeout,clearTimeout};
 const tail='window.__ui={setFixture(body){data={state:body,now:"2027-01-04T13:00:00Z"};window.__fixture=data;month=new Date(2027,0,1);day="2027-01-04";},filter(value){activityFilters[tab]=value;},tab(value){tab=value;},startRecognition(value){speechTarget="coach";coachOpen=true;speechDraftBaseline=value;submittedSpeech="";},pose(state,id){voiceState=state;context=id;return coachPose();},dateCurve,dateDragTransform,wallTime,tm,you,mascot,setReadiness(value){deviceReadiness=value;},route(hash,initial){location.hash=hash;const opened=[];render=()=>opened.push("tab:"+tab);coach=(id,full)=>opened.push(full?"full:"+id:"coach");scheduleForm=(id,sid)=>opened.push("move:"+id+":"+sid);notificationRoute(initial);return opened;},saveCoachInput,readinessContent,firstRoutine,today,selectActivity(id){todaySelection.set(day,id);},planCheckins,weeklyPracticalChange,draftFields,monthGrid,progress,weekly,sessionCard,localSpeechOnly,speak,openDayOutcome,planner(range,date){plannerRange=range;plannerDay=date;return plan();},refreshLog(){coachOpen=true;updateConversation();coachOpen=false;},closeUI(){close=()=>{};render=()=>{};appearance=()=>{};resetVoicePose=()=>{};voiceFeedback=()=>{};open=(title,html)=>{window.__view.title=title;window.__view.html=html;};}};})();';
 sandbox.window.__view=view;await vm.runInNewContext(source.slice(0,cut)+tail,sandbox);
 const ui=sandbox.window.__ui;
 const body={name:'Example',preferences:{voice_style:'energetic'},routines:[{id:'gym',name:'Gym',mode:'pledged',activity:'gym',photo_context:'gym',timezone:'UTC'},{id:'walk',name:'Walk',mode:'personal',activity:'walk',photo_context:'walk',timezone:'UTC',flexible:true}],agreements:[],sessions:[{id:'unclear',routine_id:'gym',name:'Gym',mode:'pledged',activity:'gym',verification:'photo',state:'unverified',opens_at:'2027-01-04T09:00:00Z',closes_at:'2027-01-04T10:00:00Z',evidence:{start:{status:'uncertain'}}},{id:'personal',routine_id:'walk',name:'Walk',mode:'personal',state:'completed',opens_at:'2027-01-04T12:00:00Z',closes_at:'2027-01-04T12:01:00Z'},{id:'prior-month',routine_id:'walk',mode:'personal',state:'completed',opens_at:'2026-12-04T12:00:00Z'}],outbox:[],weekly_review:{routines:[{routine_id:'gym',name:'Gym',completed:1,planned:3,missed:1,rest:1,recovery_days:2.5,awaiting_return:true,hardest_slot:{slot_id:"mon",day:0,start:"09:00",end:"10:00",sample:3,misses:2,planned:3,window_weeks:8}},{routine_id:'walk',name:'Walk',completed:2,planned:2,missed:0,rest:0,target:3,remaining:1,awaiting_return:false}]}};
 ui.setFixture(body);ui.closeUI();
 assert.deepEqual(Array.from(ui.route("#progress", true)), ["tab:progress"]);
 assert.deepEqual(Array.from(ui.route("#you?session=removed")), ["tab:you"]);
 assert.deepEqual(Array.from(ui.route("#today?session=unclear&action=move")), ["tab:today","move:gym:unclear"]);
 assert.deepEqual(Array.from(ui.route("#coach?session=unclear")), ["tab:today","full:unclear"]);
 assert.deepEqual(Array.from(ui.route("#coach", true)), ["tab:today","coach"]);
 ui.closeUI();
 body.routines.push({id:'travel',name:'Travel workout',mode:'personal',activity:'run',timezone:'Asia/Kolkata'});
 body.sessions.push({id:'travel-next',routine_id:'travel',name:'Travel workout',mode:'personal',state:'scheduled',opens_at:'2027-01-04T13:00:00Z',closes_at:'2027-01-04T14:00:00Z'});
 assert.match(ui.today(), /aria-label="Next activity"/);
 ui.selectActivity('travel-next');
 assert.match(ui.today(), /data-activity="run".*<h2>Travel workout<\/h2><p class="g8-session-time">6:30 pm <span>to<\/span> 7:30 pm/);
 const art=ui.today().match(/data-activity="run" data-art="([^"]+)"/)[1];
 assert.match(ui.today(), new RegExp('data-activity="run" data-art="'+art+'"'));
 assert.equal(ui.wallTime("17:30"), "5:30 pm");
 body.preferences.clock_format = "24h";
 assert.equal(ui.wallTime("17:30"), "17:30");
 assert.equal(ui.tm("2027-01-04T18:30:00Z", "Asia/Kolkata"), "00:00");
 assert.match(ui.today(), /<h2>Travel workout<\/h2><p class="g8-session-time">18:30 <span>to<\/span> 19:30/);
 ui.selectActivity('unclear');
 assert.match(ui.you(), /value="24h" selected/);
 delete body.preferences.clock_format;
 body.sessions.pop();
 body.routines.pop();
 assert.match(ui.mascot("medium", "complete"), /data-pose="complete" data-celebrate="true"/);
 body.preferences.celebrations_enabled = false;
 assert.match(ui.mascot("medium", "complete"), /data-pose="complete" data-celebrate="false"/);
 assert.match(ui.mascot("medium", "speaking"), /data-pose="speaking"/);
 assert.doesNotMatch(ui.you(), /name="celebrations_enabled" checked/);
 delete body.preferences.celebrations_enabled;
 body.preferences.retention_days = 45;
 assert.match(ui.you(), /<option value="45" selected>45 days<\/option>/);
 body.preferences.retention_days = 1;
 assert.match(ui.you(), /<option value="1" selected>1 day<\/option>/);
 delete body.preferences.retention_days;
 assert.match(ui.you(), /<option value="30" selected>30 days<\/option>/);
 const click=async(action,id)=>events.click({target:{closest(){return {dataset:{act:action,id},disabled:false};}}});
 assert.equal(ui.localSpeechOnly('offline'),true);assert.equal(ui.localSpeechOnly(undefined),true);assert.equal(ui.localSpeechOnly('unknown'),true);assert.equal(ui.localSpeechOnly('gnani'),false);
 await ui.speak('Private saved reason',undefined,'warm');assert.equal(actions.at(-1).values.local_only,true);await click('replay');assert.equal(actions.at(-1).values.local_only,true);
 await ui.speak('Provider reply',undefined,'warm',false);assert.equal(actions.at(-1).values.local_only,false);await click('replay');assert.equal(actions.at(-1).values.local_only,false);
 await click('capture','unclear');assert.equal(actions.findLast(a=>a.action==='camera_assess').values.phase,'start');body.sessions[0].evidence.start.status='context_match';await click('capture','unclear');assert.equal(actions.findLast(a=>a.action==='camera_assess').values.phase,'end');
 body.sessions[0].verification='friend';const captures=actions.filter(a=>a.action==='camera_assess').length;assert.ok(ui.sessionCard(body.sessions[0]).includes('attestation-status'));assert.ok(!ui.sessionCard(body.sessions[0]).includes('data-act="capture"'));await click('capture','unclear');assert.equal(actions.filter(a=>a.action==='camera_assess').length,captures);assert.equal(view.title,'Friend confirmation');
 ui.tab("progress");
 ui.filter("walk");
 const grid=ui.monthGrid();
 assert.match(grid, /aria-label="Previous month, December 2026"/);
 assert.match(grid, /aria-label="Next month, February 2027"/);
 assert.equal((grid.match(/class="g8-day /g)||[]).length,31);assert.ok(grid.includes('4 January, 1 completed'));assert.doesNotMatch(grid, /January, \d+ completed[^\"]*, missed or skipped/);const progress=ui.progress();assert.ok(progress.includes('Sessions completed'));assert.ok(progress.includes('<strong>1</strong>'));assert.ok(!progress.includes('prior-month'));assert.ok(progress.includes('value="gym"'));
 const additional = Array.from({length: 5}, (_, index) => ({
   ...body.sessions.find(s => s.id === "personal"),
   id: "additional-" + index
 }));
 body.sessions.push(...additional);
 const busyMonth = ui.monthGrid();
 assert.match(busyMonth, /level1" aria-hidden="true"><\/i>1/);
 assert.match(busyMonth, /level4" aria-hidden="true"><\/i>4\+/);
 assert.match(busyMonth, /class="g8-day level4[^\"]*" data-act="day-detail" data-id="2027-01-04"/);
 assert.match(busyMonth, /4 January, 6 completed/);
 body.sessions.splice(-additional.length);
 ui.tab("today");
 assert.match(ui.today(), /data-id="all" aria-pressed="true"/);
 assert.match(ui.monthGrid(), /All activity · colour/);
 await click("filter", "pledged");
 assert.match(ui.today(), /data-id="pledged" aria-pressed="true"/);
 ui.tab("progress");
 assert.match(ui.monthGrid(), /Walk · colour/);
 const laterGym={...body.sessions[0],id:"later-gym",state:"scheduled",opens_at:"2027-01-08T15:30:00Z",closes_at:"2027-01-08T16:30:00Z"};
 body.sessions.push(laterGym,{...laterGym,id:"rested-gym",state:"rest",opens_at:"2027-01-04T15:30:00Z",closes_at:"2027-01-04T16:30:00Z"});
 ui.filter("pledged");
 ui.openDayOutcome("2027-01-04");
 assert.equal(view.title,"Monday 4 January");
 assert.match(view.html, /Protected rest/);
 assert.match(view.html, /<dt>Eligible pledged sessions<\/dt><dd>0<\/dd>/);
 assert.doesNotMatch(view.html, /data-id="personal"/);
 ui.openDayOutcome("2027-01-08");
 assert.equal(view.title,"Friday 8 January");
 assert.match(view.html, /data-id="later-gym"/);
 assert.doesNotMatch(view.html, /data-id="unclear"/);
 const week=ui.planner("week","2027-01-08");
 assert.match(week, /<h2>Friday 8 January<\/h2><button[^>]*data-id="later-gym"/);
 assert.match(week, /Rest of this week/);
 assert.doesNotMatch(week, /data-id="personal"/);
 const calendar=ui.planner("month","2027-01-04");
 assert.equal((calendar.match(/data-act="planner-day"/g)||[]).length,31);
 assert.match(calendar, /<h2>Monday 4 January<\/h2>/);
 assert.match(calendar, /<h3>Friday 8 January<\/h3><button[^>]*data-id="later-gym"/);
 assert.match(calendar, /data-act="schedule" data-id="gym"/);
 body.sessions.splice(-2);
 ui.tab("today");
 ui.filter("all");
 const originalSessions = body.sessions;
 body.sessions = originalSessions.filter(s=>s.routine_id==="walk");
 const flexibleToday = ui.today();
 assert.doesNotMatch(flexibleToday, /g8-primary-session/);
 assert.match(flexibleToday, /1 separate session logged · personal/);
 assert.match(flexibleToday, /class="g8-button primary" data-act="flex-history"/);
 const realDate = sandbox.Date;
 const walk = body.routines.find(r=>r.id==='walk');
 body.sessions = [];
 sandbox.Date = class extends realDate {
   constructor(...values) { super(...(values.length ? values : ['2027-01-04T04:00:00Z'])); }
 };
 walk.timezone = 'America/Los_Angeles';
 assert.doesNotMatch(ui.today(), /data-act="flex-done"/);
 walk.timezone = 'Asia/Kolkata';
 assert.match(ui.today(), /data-act="flex-done"/);
 walk.timezone = 'UTC';
 sandbox.Date = realDate;
 body.sessions = originalSessions;
 ui.weekly();assert.ok(view.html.includes('<strong>3</strong>'));assert.ok(view.html.includes('2.5 days'));assert.ok(view.html.includes('return is still open'));assert.ok(view.html.includes('2 of 3 personal activities'));assert.ok(view.html.includes('data-act="hardest-editor"'));assert.ok(!view.html.includes('return_days'));
 nodes['#g8-chat-input']={value:'',focus(){}};nodes['#g8-transcript']={textContent:''};nodes['#g8-use-transcript']={hidden:true};
 ui.startRecognition('');const queried=actions.filter(a=>a.action==='coach_query').length;await windowEvents['gritfit:speech']({detail:{source:'stt',status:'result',text:'Move gym tomorrow'}});assert.equal(nodes['#g8-chat-input'].value,'Move gym tomorrow');assert.equal(actions.filter(a=>a.action==='coach_query').length,queried);nodes['#g8-chat-input'].value='My corrected draft';await windowEvents['gritfit:speech']({detail:{source:'stt',status:'result',text:'Move gym tomorrow'}});assert.equal(nodes['#g8-chat-input'].value,'My corrected draft');ui.startRecognition('Original typed draft');nodes['#g8-chat-input'].value='Newer typed draft';await windowEvents['gritfit:speech']({detail:{source:'stt',status:'result',text:'Different heard text'}});assert.equal(nodes['#g8-chat-input'].value,'Newer typed draft');assert.equal(nodes['#g8-use-transcript'].hidden,false);
 const form={id:'g8-agreement',elements:Object.fromEntries(['id','name','recipient_name','recipient_phone','upi_id','allowed_misses','amount_rupees','period','allowance_mode','notification_mode','digest_time','digest_day','api_key','context_consent','token','password','positive_summary'].map(name=>[name,{value:name+'-value',checked:true}]))};form.elements.routine_ids={items:['gym']};form.elements.auto_digest={checked:true};const saved=ui.draftFields(form);for(const privateField of ['api_key','context_consent','token','password','positive_summary'])assert.equal(Object.hasOwn(saved,privateField),false);assert.equal(saved.auto_digest,true);assert.equal(saved.routine_ids[0],'gym');
 assert.equal(ui.pose('Speaking','unclear'),'speaking');assert.equal(ui.pose('Responding','unclear'),'thinking');assert.equal(ui.pose('Listening','unclear'),'listening');body.sessions[0].state='rest';assert.equal(ui.pose('Ready','unclear'),'rest');assert.equal(ui.pose('Ready','personal'),'complete');assert.equal(ui.pose('Interrupted',null),'idle');assert.equal(ui.dateCurve(0),30);assert.equal(ui.dateCurve(-3),0);assert.equal(ui.dateCurve(3),0);assert.equal(ui.dateDragTransform(3,25,50),'translate(25.00px,25.00px)');
 ui.setFixture(body);body.sessions[0].state='unverified';body.sessions[0].verification='photo';assert.equal((ui.today().match(/class="g8-button primary"/g)||[]).length,1);assert.ok(ui.firstRoutine().includes('Plan my first activity'));assert.ok(ui.firstRoutine().includes('permissions are optional'));assert.ok(ui.sessionCard(body.sessions[0]).includes('No automatic penalty'));assert.equal((view.html.match(/data-act="hardest-editor"/g)||[]).length,1);body.weekly_review.routines[0].review_prompt='What made these sessions difficult?';const checkin=ui.planCheckins();assert.ok(checkin.includes('review-difficulty'));assert.ok(!checkin.includes('next-week'));ui.setReadiness({network:{state:'unvalidated'},voice:{offline_state:'not_checked'},sms:{ready:false},cloud:{configured:true,local_requests_remaining:0,provider_balance_known:false},microphone:{permission_granted:false},notifications:{allowed:false}});const readiness=ui.readinessContent();assert.ok(readiness.includes('internet not confirmed'));assert.ok(readiness.includes('not been checked'));assert.ok(readiness.includes('0 remaining'));assert.ok(readiness.includes('not the provider'));const queryCount=actions.filter(a=>a.action==='coach_query').length;await ui.saveCoachInput('Interrupted private question','gym');const draftAction=actions.findLast(a=>a.action==='api'&&a.values.path==='/v8/drafts');assert.equal(draftAction.values.body.key,'coach');assert.equal(draftAction.values.body.fields.text,'Interrupted private question');assert.equal(draftAction.values.body.fields.session_id,'gym');nodes['#g8-chat-input'].value='A newer typed question';await click('coach-draft-restore');assert.equal(nodes['#g8-chat-input'].value,'A newer typed question');assert.equal(actions.filter(a=>a.action==='coach_query').length,queryCount);
 const removed = [];
 const retainedMessage = {dataset:{mid:'kept'},querySelector(){return {remove(){removed.push('insight');}};}};
 const expiredMessage = {dataset:{mid:'expired'},remove(){removed.push('expired');}};
 const pendingMessage = {dataset:{pendingTurn:'new'},remove(){removed.push('pending');}};
 nodes['#g8-coach-log'] = {children:[retainedMessage,expiredMessage,pendingMessage],scrollHeight:100,scrollTop:50,clientHeight:50};
 nodes['#g8-proposal'] = {innerHTML:''};
 body.conversation = {messages:[{id:'kept',role:'coach',text:'Still kept'}]};
 ui.refreshLog();
 assert.deepEqual(removed,['insight','expired']);
 console.log(JSON.stringify({source_checks:30,groups:['expired coach messages and private reflections leave the open conversation','personal logging uses the routine date around midnight','custom retention survives editing an unrelated preference','cold starts and notification links show the requested tab','flexible logs appear once on Today','consistency stays on fixed completion bands on busy days','Today and Progress retain separate activity filters','celebration animation can be disabled independently','accessible month navigation labels include the target month','Today secondary sessions use their scheduled routine time zone','time display honors the clock setting without shifting scheduled times','speech defaults and Replay provenance','uncertain versus accepted start phase','friend method never opens camera','actual month and routine filter','month-scoped totals and options','filtered day details count exact outcomes and rest exemptions','weekly and monthly planner show the selected date and keep editing actions','per-routine weekly recovery and open return','personal target and next-week entry','recognized drafts require Send and preserve newer edits','form drafts exclude credentials and private consent','character poses follow real voice/session state','continuous U-curve drag geometry','one main Today action','one-routine-first optional-permission copy','nonpunitive uncertain-photo retry','one hardest-slot suggestion and ask-difficulty-first','readiness distinguishes local budget and unknown service state','encrypted coach draft preserves newer input without sending'],browser_or_phone_run:false},null,2));
}
async function verifyTodayCarousel(page, call, checks) {
 const date = new Date();
 do { date.setDate(date.getDate() + 1); } while ([1, 3, 5].includes(date.getDay()));
 const dateKey = date.toLocaleDateString('en-CA');
 const day = (date.getDay() + 6) % 7;
 const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
 await call('/v8/routines', {name:'Carousel home session',activity:'home',timezone,slots:[{day,start:'07:00',end:'08:00'}]});
 await call('/v8/routines', {name:'Carousel evening run',activity:'run',timezone,slots:[{day,start:'18:00',end:'19:00'}]});
 await page.evaluate(() => window.GritfitV8.refresh());
 await page.locator('.g8-nav [data-id=today]').click();
 await page.locator('.g8-date[data-id="'+dateKey+'"]').click();
 const deck = page.locator('.g8-activity-deck');
 const photo = deck.locator('.g8-activity-photo');
 const previous = deck.getByRole('button', {name:'Previous activity',exact:true});
 const next = deck.getByRole('button', {name:'Next activity',exact:true});
 assert.equal(await deck.getByRole('heading').innerText(), 'Carousel home session');
 assert.equal(await previous.isDisabled(), true);
 const touch = await page.context().newCDPSession(page);
 await touch.send('Emulation.setTouchEmulationEnabled', {enabled:true,maxTouchPoints:1});
 async function swipe(forward) {
   await photo.scrollIntoViewIfNeeded();
   const bounds = await photo.boundingBox();
   const left = bounds.x + bounds.width * .22;
   const right = bounds.x + bounds.width * .78;
   const y = bounds.y + bounds.height / 2;
   await touch.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:forward ? right : left,y}]});
   await touch.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:(left + right) / 2,y}]});
   await touch.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:forward ? left : right,y}]});
   await touch.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
 }
 try {
   await swipe(true);
   await deck.getByRole('heading',{name:'Carousel evening run',exact:true}).waitFor({timeout:2500});
   assert.equal(await next.isDisabled(), true);
   const photoUrl = await photo.locator('.g8-activity-image').evaluate(img => getComputedStyle(img).backgroundImage);
   assert.match(photoUrl,/activity-photos\.png/);
   assert.equal(await deck.locator('.g8-activity-backdrop .g8-activity-image').evaluate(img => getComputedStyle(img).backgroundImage), photoUrl);
   await swipe(false);
   await deck.getByRole('heading',{name:'Carousel home session',exact:true}).waitFor({timeout:2500});
 } finally {
   await touch.send('Emulation.setTouchEmulationEnabled',{enabled:false});
   await touch.detach();
 }
 await next.focus();
 await page.keyboard.press('ArrowRight');
 assert.equal(await deck.getByRole('heading').innerText(), 'Carousel evening run');
 await page.locator('.g8-nav [data-id=plan]').click();
 await page.locator('.g8-nav [data-id=today]').click();
 assert.equal(await deck.getByRole('heading').innerText(), 'Carousel evening run');
 assert.equal(await photo.locator('.g8-activity-image').evaluate(img => getComputedStyle(img).backgroundImage), await deck.locator('.g8-activity-backdrop .g8-activity-image').evaluate(img => getComputedStyle(img).backgroundImage));
 checks.push('Today activity touch swipe in both directions, keyboard arrows, matching offline photos and selection on return');
}

async function verifyGnaniContract(page,call,sessionId,checks){
 const fixture=await call('/v8/state');
 await page.evaluate(body=>{
  window.__realCoachNative=window.GritfitNative;window.__coachFixture=body;window.__coachTurns=[];window.__coachActions=[];
  window.GritfitNative={request(action,values={}){
   window.__coachActions.push({action,values});
   if(action==='gnani_status')return Promise.resolve({configured:true,enabled:true,readiness:'ready',live_verified:false});
   if(action==='coach_query')return new Promise(resolve=>{const turn={values,resolve,id:'provider-'+window.__coachTurns.length};window.__coachTurns.push(turn);window.dispatchEvent(new CustomEvent('gritfit:speech',{detail:{source:'coach',status:'thinking',request_id:turn.id,client_turn_id:values.client_turn_id}}));});
   if(['coach_cancel','speech_cancel','stop_speaking','speak','gnani_settings'].includes(action))return Promise.resolve({ok:true});
   return window.__realCoachNative.request(action,values);
  }};
 },fixture);
 const open=async()=>{await page.locator('.g8-nav [data-id=today]').click();await page.evaluate(id=>location.hash='coach?session='+id,sessionId);await page.locator('#g8-chat').waitFor();};
 const send=async text=>{const count=await page.evaluate(()=>window.__coachTurns.length);await page.locator('#g8-chat-input').fill(text);await page.locator('#g8-chat [type=submit]').click();await page.waitForFunction(n=>window.__coachTurns.length===n,count+1);};
 const delta=async(index,text,wrongClient=false,wrongRequest=false)=>page.evaluate(({index,text,wrongClient,wrongRequest})=>{const t=window.__coachTurns[index];window.dispatchEvent(new CustomEvent('gritfit:speech',{detail:{source:'coach',status:'delta',request_id:wrongRequest?'stale-provider':t.id,client_turn_id:wrongClient?'stale-client':t.values.client_turn_id,text}}));},{index,text,wrongClient,wrongRequest});
 const complete=async(index,text,mode='gnani')=>page.evaluate(({index,text,mode})=>{const t=window.__coachTurns[index],body=JSON.parse(JSON.stringify(window.__coachFixture));body.state.preferences.voice_style='energetic';body.state.conversation.messages.push({id:'test-user-'+index,role:'user',text:t.values.text},{id:'test-reply-'+index,role:'coach',text,provider:mode,voice_style:'warm'});body.state.conversation.proposal=null;body.coach_mode=mode;body.coach_notice=mode==='offline'?'GnaniAI is unavailable. This reply is from Offline coach.':'';t.resolve({status:200,body});},{index,text,mode});
 await open();
 await page.getByRole('button',{name:'Quick panel',exact:true}).click();
 await page.locator('#g8-coach-log').evaluate(n=>n.dataset.keep='same-conversation');
 await send('Help me adjust this week');assert.equal(await page.locator('#g8-coach-mode').innerText(),'GnaniAI');
 await delta(0,'Wrong client draft',true);assert.equal(await page.locator('#g8-coach-draft').innerText(),'');
 await delta(0,'Wrong provider draft',false,true);assert.equal(await page.locator('#g8-coach-draft').innerText(),'');
 await delta(0,'An unfinished Gnani draft');assert.equal(await page.locator('#g8-coach-draft').innerText(),'An unfinished Gnani draft');assert.ok(!(await page.locator('#g8-coach-log').innerText()).includes('An unfinished Gnani draft'));
 await page.getByRole('button',{name:'Expand conversation',exact:true}).click();assert.equal(await page.locator('#g8-coach-log').getAttribute('data-keep'),'same-conversation');assert.equal(await page.locator('#g8-coach-draft').innerText(),'An unfinished Gnani draft');
 await complete(0,'A locally generated fallback reply','offline');await page.waitForFunction(()=>document.querySelector('#g8-coach-log').textContent.includes('A locally generated fallback reply'));assert.equal(await page.locator('#g8-coach-mode').innerText(),'Offline coach');assert.ok((await page.locator('#g8-coach-notice').innerText()).includes('from Offline coach'));assert.equal(await page.locator('.g8-bubble-provider').last().innerText(),'Offline coach');checks.push('Gnani drafts require both IDs, preserve transcript DOM, and label local fallback honestly');
 await page.waitForFunction(()=>window.__coachActions.some(a=>a.action==='speak'));assert.equal(await page.evaluate(()=>window.__coachActions.filter(a=>a.action==='speak').slice(-1)[0].values.voice_style),'warm');await page.getByRole('button',{name:'Replay reply',exact:true}).click();assert.equal(await page.evaluate(()=>window.__coachActions.filter(a=>a.action==='speak').slice(-1)[0].values.voice_style),'warm');assert.equal(await page.evaluate(()=>window.__coachActions.filter(a=>a.action==='speak').slice(-1)[0].values.local_only),true);checks.push('Situational warm delivery and local-only fallback speech are retained by Replay');
 await send('A request I want to stop');const before=await page.evaluate(()=>window.__coachActions.filter(a=>a.action==='speak').length);await page.getByRole('button',{name:'Stop voice',exact:true}).click();await page.waitForFunction(()=>window.__coachActions.some(a=>a.action==='coach_cancel'&&a.values.client_turn_id===window.__coachTurns[1].values.client_turn_id));assert.ok(await page.evaluate(()=>window.__coachActions.some(a=>a.action==='speech_cancel')));await delta(1,'Forbidden cancelled draft');assert.equal(await page.locator('#g8-coach-draft').innerText(),'');await complete(1,'Forbidden cancelled reply');await page.evaluate(()=>Promise.resolve());assert.ok(!(await page.locator('#g8-coach-log').innerText()).includes('Forbidden cancelled reply'));assert.equal(await page.evaluate(()=>window.__coachActions.filter(a=>a.action==='speak').length),before);
 await send('A fresh turn');assert.notEqual(await page.evaluate(()=>window.__coachTurns[2].values.client_turn_id),await page.evaluate(()=>window.__coachTurns[1].values.client_turn_id));await delta(1,'Stale old turn');assert.equal(await page.locator('#g8-coach-draft').innerText(),'');await delta(2,'Current draft');assert.equal(await page.locator('#g8-coach-draft').innerText(),'Current draft');await page.getByRole('button',{name:'Close',exact:true}).click();await complete(2,'Forbidden closed reply');await page.evaluate(()=>Promise.resolve());assert.equal(await page.locator('#g8-layer .g8-sheet').count(),0);checks.push('Stop and Close cancel correlated turns, discard microphone input, and reject late replies');
 await page.locator('.g8-nav [data-id=you]').click();await page.getByRole('button',{name:'GnaniAI settings',exact:true}).click();assert.ok(await page.evaluate(()=>window.__coachActions.some(a=>a.action==='gnani_settings')));assert.equal(await page.locator('input[type=password]').count(),0);await page.getByRole('button',{name:'Choose an actual available voice',exact:true}).click();assert.equal(await page.locator('[data-act=gnani-voice]').count(),4);await page.getByRole('button',{name:'Close',exact:true}).click();checks.push('Gnani settings stay native and four cloud voice choices stay separate from phone voices');
 await page.evaluate(()=>{window.GritfitNative=window.__realCoachNative;});await page.reload({waitUntil:'networkidle'});
}
(async()=>{
 if(process.argv.includes('--source-checks')){await verifySourceChecks();return;}
 const out=path.resolve('.tools/v8-ui');await mkdir(out,{recursive:true});
 const browser=await chromium.launch({executablePath:process.env.GRITFIT_CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking','--no-proxy-server']});
 try{
 const context=await browser.newContext({viewport:{width:390,height:844},deviceScaleFactor:1,userAgent:'Mozilla/5.0 GritfitLocal BrowserQA'});
 const page=await context.newPage(),errors=[],checks=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{window.GritfitAndroid={postMessage(value){let request=JSON.parse(value);const reply=result=>window.GritfitAndroid.onmessage?.({data:JSON.stringify({id:request.id,ok:true,result})});if(request.action==='gnani_status'){reply({configured:false,enabled:false,readiness:'not_configured',live_verified:false});return;}if(['coach_cancel','speech_cancel','speech_start','gnani_settings'].includes(request.action)){reply({preview:true});return;}const coach=request.action==='coach_query';if(coach)request={id:request.id,action:'api',path:'/v8/coach',method:'POST',body:{text:request.text,session_id:request.session_id}};fetch('/bridge',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request)}).then(r=>r.json()).then(r=>{if(coach&&r.result?.body)r.result.body.coach_mode='offline';window.GritfitAndroid.onmessage?.({data:JSON.stringify(r)});});}};});
 await page.goto(process.env.GRITFIT_QA_URL||'http://127.0.0.1:18766/',{waitUntil:'networkidle',timeout:20000});
 const call=async(route,body,method)=>page.evaluate(async({route,body,method})=>{const r=await window.GritfitNative.request('api',{path:route,method:method||(body===undefined?'GET':'POST'),...(body===undefined?{}:{body})});if(r.status>=400)throw Error(JSON.stringify(r));return r.body;},{route,body,method});
 if(await page.locator('#g8-profile').count()){
  await page.screenshot({path:path.join(out,'welcome-390.png')});
  await page.locator('[name=name]').fill('Alex');await page.getByRole('button',{name:'Get started',exact:true}).click();
  await page.getByRole('button',{name:'Tell us your usual week',exact:true}).waitFor();checks.push('Welcome and profile');
 }
 let state=(await call('/v8/state')).state;
 if(!state.routines.length&&process.env.GRITFIT_SCREENSHOTS_ONLY){await call('/v8/routines',{name:'Evening gym',activity:'gym',mode:'pledged',flexible:false,timezone:'Asia/Kolkata',goal:'Build a steady three-day rhythm',reason:'Feel stronger for the things I enjoy',slots:[0,2,4].map(day=>({day,start:'17:00',end:'18:00'}))});}
 if(!state.routines.length&&!process.env.GRITFIT_SCREENSHOTS_ONLY){
  await page.getByRole('button',{name:'Use the Mon, Wed, Fri gym preset',exact:true}).click();
  assert.equal(await page.locator('#g8-week-review [name=weekday]:checked').count(),3);
  await page.getByRole('button',{name:'Close',exact:true}).click();
  await page.getByRole('button',{name:'Tell us your usual week',exact:true}).click();
  const description='Gym Monday, Wednesday and Friday at half past five. I also walk three times a week.';
  await page.getByRole('button',{name:'Speak my week',exact:true}).click();
  await page.getByRole('button',{name:'Finish recording',exact:true}).waitFor();
  await page.evaluate(text=>window.dispatchEvent(new CustomEvent('gritfit:speech',{detail:{source:'stt',status:'result',text}})),description);
  assert.equal(await page.locator('#g8-describe textarea').inputValue(),description);
  await page.getByRole('button',{name:'Make a weekly draft',exact:true}).click();
  await page.getByRole('dialog',{name:'Your repeating week',exact:true}).waitFor();
  assert.equal(await page.locator('[data-week-activity]').count(),2);
  assert.equal(await page.locator('#g8-week-review [name=weekday]:checked').count(),3);
  assert.match(await page.locator('[data-week-preview]').innerText(),/Gym · Choose a time/);
  assert.match(await page.locator('[data-week-preview]').innerText(),/Walk · 3 per week/);
  assert.equal((await call('/v8/state')).state.routines.length,0);
  await page.locator('#g8-week-review [name=time_option]').selectOption('0');
  assert.equal(await page.locator('#g8-week-review [name=start]').first().inputValue(),'05:30');
  await page.getByRole('button',{name:'Save repeating week',exact:true}).click();
  await page.locator('#g8-layer .g8-sheet').waitFor({state:'hidden'});
  const saved=(await call('/v8/state')).state;
  assert.deepEqual(saved.routines.find(r=>r.activity==='gym').slots.map(s=>[s.day,s.start,s.end]),[[0,'05:30','06:30'],[2,'05:30','06:30'],[4,'05:30','06:30']]);
  assert.equal(saved.routines.find(r=>r.activity==='walk').weekly_target,3);
  assert.ok(saved.routines.every(r=>r.mode==='personal'));
  await page.locator('.g8-routine').first().waitFor();checks.push('Preset, transcribed week, AM clarification, preview and atomic calendar save');
  await call('/v8/routines',{name:'Evening gym pledge',activity:'gym',mode:'pledged',flexible:false,timezone:'Asia/Kolkata',slots:[0,2,4].map(day=>({day,start:'17:00',end:'18:00'}))});
  await page.evaluate(()=>window.GritfitV8.refresh());
 }
 state=(await call('/v8/state')).state;
 if(!state.routines.some(r=>r.flexible)){
  await call('/v8/routines',{name:'Everyday walks',activity:'walk',mode:'personal',flexible:true,timezone:'Asia/Kolkata',goal:'A little fresh air whenever it fits',slots:[]});
  // Screenshot history is explicitly example data and uses only supported personal logs.
  const current=(await call('/v8/state')).state,walk=current.routines.find(r=>r.activity==='walk');
  for(const delta of [1,3,5,8]){const date=new Date();date.setUTCDate(date.getUTCDate()-delta);const day=date.toLocaleDateString('en-CA',{timeZone:walk.timezone});await call('/v8/personal/done',{routine_id:walk.id,date:day,idempotency_key:'example-'+day});}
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
 const gym=state.routines.find(r=>r.mode==='pledged'),walk=state.routines.find(r=>r.flexible);
 await page.locator('.g8-nav [data-id=plan]').click();
 await page.locator('[data-act=routine][data-id="'+gym.id+'"]').click();
 await page.locator('#g8-routine [name=reason]').fill('Feel stronger for the things I enjoy');
 await page.getByRole('button',{name:'Review activity',exact:true}).click();await page.getByRole('button',{name:'Confirm',exact:true}).click();await page.locator('.g8-routine').first().waitFor();checks.push('Existing routine metadata edits preserve its schedule');
 if(!state.agreements.length){
  await page.getByRole('button',{name:'Add pledge',exact:true}).click();await page.locator('#g8-agreement [name=name]').fill('Gym accountability');await page.locator('#g8-agreement [name=routine_ids]').first().check();await page.locator('#g8-agreement [name=recipient_name]').fill('Example friend');await page.locator('#g8-agreement [name=recipient_phone]').fill('+919999999999');await page.getByRole('button',{name:'Review agreement',exact:true}).click();await page.getByRole('button',{name:'Confirm',exact:true}).click();await page.locator('.g8-routine').first().waitFor();
 }
 state=(await call('/v8/state')).state;const group=state.agreements[0];assert.notEqual(group.recipient_status,'accepted');
 await page.locator('[data-act=agreement][data-id="'+group.id+'"]').click();await page.getByRole('button',{name:'Review agreement changes',exact:true}).click();await page.locator('#g8-agreement [name=name]').fill('Gym accountability');await page.getByRole('button',{name:'Review agreement',exact:true}).click();await page.getByRole('button',{name:'Confirm',exact:true}).click();await page.locator('.g8-routine').first().waitFor();assert.equal((await call('/v8/state')).state.agreements[0].name,'Gym accountability');checks.push('Create and edit optional agreement; acceptance remains pending');
 await page.locator('[data-act=rest][data-id="'+gym.id+'"]').click();await page.getByRole('button',{name:'Confirm protected rest',exact:true}).click();await page.getByRole('dialog',{name:'Review protected rest',exact:true}).waitFor();await page.getByRole('button',{name:'Confirm',exact:true}).click();await page.locator('.g8-routine').first().waitFor();assert.ok((await call('/v8/state')).state.sessions.some(s=>s.routine_id===gym.id&&s.state==='rest'));await page.locator('[data-act=rest][data-id="'+gym.id+'"]').click();await page.getByRole('button',{name:'Resume this routine',exact:true}).click();await page.locator('.g8-routine').first().waitFor();checks.push('Protected rest and explicit return plan');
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
 await page.locator('[data-act=flex-done][data-id="'+walk.id+'"]').click();
 state=(await call('/v8/state')).state;
 const today=new Date().toLocaleDateString('en-CA',{timeZone:walk.timezone}),logged=state.sessions.find(s=>s.routine_id===walk.id&&s.state==='completed'&&new Date(s.opens_at).toLocaleDateString('en-CA',{timeZone:walk.timezone})===today);
 assert.ok(logged);await page.evaluate(id=>window.GritfitV8.openSession(id),logged.id);
 await page.getByRole('button',{name:'Undo accidental completion',exact:true}).click();
 assert.notEqual((await call('/v8/state')).state.sessions.find(s=>s.id===logged.id).state,'completed');checks.push('Quick personal Done and undo');
 await page.locator('.g8-nav [data-id=progress]').click();
 const expected=new Date(new Date().getFullYear(),new Date().getMonth()+1,0).getDate();assert.equal(await page.locator('.g8-day').count(),expected);checks.push('One cell for every actual month date');
 await page.getByRole('button',{name:'Pledged',exact:true}).click();
 assert.equal(await page.getByRole('button',{name:'Pledged',exact:true}).getAttribute('aria-pressed'),'true');
 const graphDate=page.locator('.g8-day.now');
 const selectedDate=await graphDate.getAttribute('data-id');
 await graphDate.click();
 const dayDialog=page.getByRole('dialog');
 await dayDialog.getByText('Eligible pledged sessions',{exact:true}).waitFor();
 await dayDialog.getByRole('button',{name:'View date in planner',exact:true}).click();
 assert.equal(await page.locator('.g8-planner-date[aria-pressed="true"]').getAttribute('data-id'),selectedDate);
 assert.equal(await page.locator('.g8-planner-date').count(),7);
 await page.getByRole('button',{name:'Month',exact:true}).click();
 assert.equal(await page.locator('.g8-planner-date').count(),expected);
 const otherDate=page.locator('.g8-planner-date[aria-pressed="false"]:not(:disabled)').first();
 const otherDateKey=await otherDate.getAttribute('data-id');
 await otherDate.click();
 assert.equal(await page.locator('.g8-planner-date[aria-pressed="true"]').getAttribute('data-id'),otherDateKey);
 assert.match(await page.locator('.g8-planner-agenda h2').first().innerText(),new RegExp('\\b'+Number(otherDateKey.slice(-2))+'\\b'));
 checks.push('Pledged filter, selected-day outcome, Week to Month and date-specific planner navigation');
 await page.locator('.g8-nav [data-id=today]').click();
 state=(await call('/v8/state')).state;const session=state.sessions.find(s=>s.routine_id===gym.id&&s.state==='scheduled');
 await page.evaluate(id=>{location.hash='today?session='+id+'&action=move';},session.id);
 await page.locator('#g8-schedule').waitFor();assert.equal(await page.locator('#g8-schedule [name=session_id]').inputValue(),session.id);checks.push('Notification hash opens selected session move');
 await page.getByRole('button',{name:'Close',exact:true}).click();
 await page.evaluate(id=>{location.hash='coach?session='+id;},session.id);
 await page.getByRole('button',{name:'Quick panel',exact:true}).click();
 const oldMessages=await page.locator('#g8-coach-log .g8-bubble').count();await page.locator('#g8-chat-input').fill('What is next?');await page.locator('#g8-chat [type=submit]').click();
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
 await verifyGnaniContract(page,call,session.id,checks);
 await page.locator('.g8-nav [data-id=you]').click();await page.locator('#g8-settings [name=appearance]').selectOption('dark');await page.getByRole('button',{name:'Save preferences',exact:true}).click();
 await page.waitForFunction(()=>document.documentElement.dataset.theme==='dark');checks.push('Saved dark appearance');
 await page.locator('.g8-nav [data-id=today]').click();await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:path.join(out,'today-dark-390.png')});
 await call('/v8/settings',{appearance:'light'});await page.evaluate(()=>window.GritfitV8.refresh());
 await verifyTodayCarousel(page,call,checks);
 await page.waitForTimeout(7200);
 await page.setViewportSize({width:360,height:800});for(const [hash,name] of [['today','today'],['plan','my-plan'],['progress','progress']]){await page.locator('.g8-nav [data-id="'+hash+'"]').click();await page.evaluate(()=>window.scrollTo(0,0));assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await page.screenshot({path:path.join(out,name+'-360.png')});}checks.push('360px width without page overflow');
 assert.deepEqual(errors,[]);await writeFile(path.join(out,'verification.json'),JSON.stringify({example_records:true,checks,errors},null,2));console.log(JSON.stringify({checks,errors},null,2));
 }catch(error){const page=browser.contexts()[0]?.pages()[0];if(page){await page.screenshot({path:path.join(out,'failure.png'),fullPage:true});console.error((await page.locator('body').innerText()).slice(-6500));}throw error;}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

