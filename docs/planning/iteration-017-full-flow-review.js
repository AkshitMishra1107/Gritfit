// Review-only canvas. Screen structures were adapted from the editable design authored for iteration 016.

"use strict";
async function assembleReview() {
const nodes=new Map(), root={id:"0:1",name:"Android design",type:"PAGE",children:[],appendChild(child){child.parent=this;this.children.push(child);}};
let serial=100;
function node(type){
 const n={id:"local:"+ ++serial,type,name:type,children:[],x:0,y:0,width:1,height:1,fills:[],styles:{},
  appendChild(child){if(child.parent)child.remove();child.parent=this;this.children.push(child);},
  resize(width,height){this.width=width;this.height=height;},
  remove(){if(this.parent){this.parent.children=this.parent.children.filter(c=>c!==this);this.parent=null;}}
 };
 root.appendChild(n);nodes.set(n.id,n);return n;
}
for(const [id,hash]of [["2:3","photos"],["2:4","bumi"]])nodes.set(id,{type:"RECTANGLE",fills:[{type:"IMAGE",imageHash:hash}]});
const figma={currentPage:root,loadFontAsync:async()=>{},createFrame:()=>node("FRAME"),createRectangle:()=>node("RECTANGLE"),createText:()=>node("TEXT"),createNodeFromSvg(markup){const n=node("VECTOR");n.markup=markup;return n;},getNodeByIdAsync:async id=>nodes.get(id)};
const page=figma.currentPage;if(page.id!=="0:1")throw Error("Wrong page");
const fonts={head:{family:"Geist",style:"Bold"},black:{family:"Geist",style:"Black"},body:{family:"Inter",style:"Regular"},strong:{family:"Inter",style:"Semi Bold"}};
await Promise.all(Object.values(fonts).map(f=>figma.loadFontAsync(f)));
const S={ink:"#000000",muted:"#646464",neutral:"#E9E9E9",paper:"#F9F9F9",white:"#FFFFFF",baseDark:"#000000",midDark:"#333333",cream:"#F9F9F9",faint:"#A7A7A7",orange:"#E85002",orangeDark:"#9D310E",tint:"#F9DED0",green:"#CDE0BF",greenInk:"#284131",ash:"#EEEEEE",line:"#DFDFDF"};
const rgb=h=>{const c=h.replace("#","");return{r:parseInt(c.slice(0,2),16)/255,g:parseInt(c.slice(2,4),16)/255,b:parseInt(c.slice(4,6),16)/255};};
const fill=(hex,opacity=1)=>({type:"SOLID",color:rgb(hex),opacity});
const created=[];const screens={},links=[];const media=[];
function pos(n,p,x,y){p.appendChild(n);n.x=x;n.y=y;created.push(n.id);return n;}
function frame(p,name,x,y,w,h,bg,r=0){const n=pos(figma.createFrame(),p,x,y);n.name=name;n.resize(w,h);n.fills=bg?[fill(bg)]:[];n.cornerRadius=r;n.clipsContent=true;return n;}
function box(p,name,x,y,w,h,bg,r=0,stroke=null){const n=pos(figma.createRectangle(),p,x,y);n.name=name;n.resize(w,h);n.fills=bg?[fill(bg)]:[];n.cornerRadius=r;if(stroke){n.strokes=[fill(stroke)];n.strokeWeight=1;}return n;}
function txt(p,chars,x,y,w,size=16,color=S.ink,font="body",leading=0,align="LEFT",tracking=0){const n=pos(figma.createText(),p,x,y);n.name=chars.split("\n")[0].slice(0,45);n.fontName=fonts[font];n.fontSize=size;n.fills=[fill(color)];n.lineHeight={unit:"PIXELS",value:leading||Math.round(size*1.22)};n.letterSpacing={unit:"PIXELS",value:tracking};n.characters=chars;n.textAutoResize="HEIGHT";n.resize(w,n.height);n.textAlignHorizontal=align;return n;}
function line(p,x,y,w,color=S.line){box(p,"Divider",x,y,w,1,color);}
function area(p,name,x,y,w,h,to){const n=frame(p,name,x,y,w,h,null);if(to)links.push([n.id,to]);return n;}
function cta(p,label,x,y,w,to,style="accent",h=54){const dark=style==="dark";const n=area(p,label,x,y,w,h,to);const color=style==="accent"?S.orange:dark?S.ink:style==="light"?S.white:S.ash;box(n,"Button fill",0,0,w,h,color,14);txt(n,label,8,(h-20)/2,w-16,15,dark?S.white:S.ink,"strong",20,"CENTER");return n;}
function pill(p,label,x,y,w,dark=false){const n=frame(p,label,x,y,w,29,dark?S.midDark:S.tint,8);txt(n,label,7,6,w-14,12,dark?S.white:S.orangeDark,"strong",16,"CENTER");return n;}
function note(p,label,y,dark=false){txt(p,label,22,y,346,14,dark?S.faint:S.muted,"body",21);}
async function imageHash(id){const n=await figma.getNodeByIdAsync(id);if(n?.type!=="RECTANGLE")throw Error("Missing reference "+id);const data=n.fills;if(!Array.isArray(data))throw Error("Invalid reference "+id);const item=data.find(f=>f.type==="IMAGE");if(!item?.imageHash)throw Error("Missing image fill "+id);return item.imageHash;}
const photoHash=await imageHash("2:3"), coachHash=await imageHash("2:4");
const photos={gym:[0,0],run:[1,0],walk:[0,1],home:[1,1]};
function picture(p,key,x,y,w,h,r=0,anchor=.5){
 const coach=key==="bumi";const [i,j]=coach?[0,0]:photos[key];const cellX=coach?.25:.5, cellY=.5;
 const aspect=w/h;const dx=aspect<1?cellX*aspect:cellX,dy=aspect>1?cellY/aspect:cellY;
 const n=box(p,coach?"Bumi · transparent artwork":"Photo · "+key,x,y,w,h,coach?null:S.midDark,r);
 n.fills=[{type:"IMAGE",imageHash:coach?coachHash:photoHash,scaleMode:"CROP",imageTransform:[[dx,0,i*cellX+(cellX-dx)*anchor],[0,dy,j*cellY+(cellY-dy)*.5]]}];
 n.photoKey=key;media.push({id:n.id,key});return n;
}
function shade(p,x,y,w,h,r=0,strong=false){const n=box(p,"Photo text scrim",x,y,w,h,null,r);n.fills=[{type:"GRADIENT_LINEAR",gradientTransform:[[0,1,0],[-1,0,1]],gradientStops:[{position:0,color:{...rgb(S.ink),a:strong?.36:.12}},{position:.46,color:{...rgb(S.ink),a:.08}},{position:1,color:{...rgb(S.ink),a:.98}}]}];return n;}
const ico={
 today:"M3 10 12 3l9 7v10h-5v-6H8v6H3z",
 plan:"M4 5h16v15H4zm4-2v4m8-4v4M4 10h16",
 progress:"M4 20h16M7 16v-5m5 5V6m5 10v-7",
 you:"M5 20c0-4 3-6 7-6s7 2 7 6M12 5a3 3 0 1 0 0 6 3 3 0 1 0 0-6",
 back:"M15 5l-7 7 7 7",
 mic:"M9 6a3 3 0 1 1 6 0v6a3 3 0 1 1-6 0zm-3 6a6 6 0 1 0 12 0m-6 6v3m-3 0h6",
 check:"m5 12 4 4 10-10",
 close:"m6 6 12 12m0-12L6 18"
};
function glyph(p,key,x,y,size,color){const n=figma.createNodeFromSvg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="'+color+'" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+ico[key]+'"/></svg>');pos(n,p,x,y);n.name="Icon · "+key;n.resize(size,size);return n;}
function nav(p,key,first=false){const f=frame(p,"Bottom dock",18,759,354,62,S.ink,20);
 for(const [i,[id,label]] of [["today","Today"],["plan","My plan"],["progress","Progress"],["you","You"]].entries()){const it=area(f,label,6+i*86,4,85,54,id===key?null:first&&id!=="you"?id+"-first":id);if(id===key)box(it,"Active tab",2,1,81,52,S.orange,14);const color=id===key?S.ink:S.cream;glyph(it,id,33,7,19,color);txt(it,label,3,30,79,10,color,"strong",14,"CENTER");}
 box(p,"Gesture inset",153,831,84,4,S.neutral,2);
}
function tool(p,k,x,y,to,dark=false){const a=area(p,k,x,y,48,48,to);box(a,"Control surface",0,0,48,48,dark?S.midDark:S.ash,15);glyph(a,k,13,13,22,dark?S.white:S.ink);return a;}
function sys(p,back=null,dark=false){const c=dark?S.white:S.ink;txt(p,"9:41",22,16,75,12,c,"strong",15);for(let i=0;i<3;i++)box(p,"Signal",319+i*4,24-i*2,2,4+i*2,c,1);box(p,"Battery",340,20,22,10,null,3,c);box(p,"Battery charge",342,22,15,6,c,1);if(back)tool(p,"back",20,38,back,dark);}
function header(p,title,description,dark=false,top=105){const color=dark?S.cream:S.ink;const lines=title.split("\n").length;
 txt(p,title,22,top,347,title.length>28?43:49,color,"black",title.length>28?44:49,"LEFT",-2.8);if(description)txt(p,description,22,top+(title.length>28?44:49)*lines+13,346,15,dark?S.faint:S.muted,"body",21);
}
function label(p,s,x,y,w,dark=false){return txt(p,s,x,y,w,12,dark?S.faint:S.muted,"strong",16,"LEFT",.45);}
function row(p,title,sub,y,to=null,dark=false,reduced=false){const n=area(p,title,22,y,346,reduced?54:63,to);line(n,0,0,346,dark?S.midDark:S.line);txt(n,title,0,10,309,16,dark?S.cream:S.ink,"strong",21);if(sub)txt(n,sub,0,33,311,13,dark?S.faint:S.muted,"body",18);if(to)txt(n,"›",324,14,21,24,dark?S.cream:S.ink,"body",26,"CENTER");return n;}
function input(p,labelText,value,y,dark=false){txt(p,labelText,22,y,345,14,dark?S.cream:S.ink,"strong",19);box(p,"Field surface",22,y+26,346,55,dark?S.midDark:S.white,12,dark?S.midDark:S.line);txt(p,value,36,y+42,313,17,dark?S.white:S.ink,"strong",23);}
function rule(p,title,body,y,dark=false){const n=frame(p,title,22,y,346,91,dark?S.midDark:S.ash,14);txt(n,title,14,13,318,15,dark?S.cream:S.ink,"strong",19);txt(n,body,14,37,318,13,dark?S.faint:S.muted,"body",18);}
function foot(p,primary,to,secondary=null,secondaryTo=null,dark=false){if(primary)cta(p,primary,22,secondary?695:752,346,to);if(secondary)cta(p,secondary,22,759,346,secondaryTo,dark?"dark":"quiet",52);}
function phone(key,title,x,y,dark=false,background=null){const p=frame(page,title,x,y,390,844,background??(dark?S.baseDark:S.paper),25);screens[key]=p.id;return p;}
function tabRow(p,picked=2){const days=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"];
 for(let i=0;i<7;i++){const n=area(p,days[i],19+i*50,93,48,57,i===picked?null:i===6?"rest-day":"day-next");if(i===picked)box(n,"Selected day",2,0,44,56,S.ink,11);txt(n,days[i],1,5,46,10,i===picked?S.cream:S.muted,"strong",14,"CENTER");txt(n,String(12+i),1,23,46,19,i===picked?S.cream:S.ink,"head",23,"CENTER",-.7);}
}
function buildToday(key,title,x,y,mode){const p=phone(key,title,x,y);sys(p);txt(p,"gritfit.",22,46,120,27,S.ink,"black",31,"LEFT",-1.8);const a=area(p,"Open Bumi",273,39,94,45,"coach");box(a,"Coach control",0,0,94,45,S.ash,15);picture(a,"bumi",4,5,34,34);txt(a,"Coach",36,13,52,12,S.ink,"strong",17);
 tabRow(p,mode==="rest"?6:mode==="next"?3:2);const hero=frame(p,"Planned activity · hero",18,166,354,370,S.baseDark,20);
 if(mode==="gym"||mode==="next"||mode==="done"||mode==="personal"){picture(hero,mode==="next"?"run":"gym",0,0,354,370,0,.64);shade(hero,0,0,354,370,0,true);pill(hero,mode==="done"?"Kept":mode==="next"||mode==="personal"?"Personal":"Pledged",16,16,76,true);
 const t= mode==="next"?"Evening\nrun":mode==="done"?"Gym\ncomplete":"Strength\nsession";
 txt(hero,t,18,167,300,52,S.white,"black",48,"LEFT",-3.6);
 txt(hero,mode==="next"?"Tomorrow · 6:30 pm":mode==="done"?"Start and finish photos reviewed":"5:30–6:30 pm · Local gym",19,275,318,15,S.white,"strong",20);
 cta(hero,mode==="done"?"View completion":mode==="next"?"View session":mode==="personal"?"Quick done":"Start session",18,302,318,mode==="done"?"success":mode==="next"?"session-personal":mode==="personal"?"quick-first":"session-pledged","accent",52);
 } else {picture(hero,"walk",0,0,354,370);shade(hero,0,0,354,370,0,true);txt(hero,mode==="rest"?"Room\nto rest":"Make it\nweekly",18,159,320,54,S.white,"black",49,"LEFT",-3.6);txt(hero,mode==="rest"?"Protected rest · No session due":"Start with an activity you already enjoy",20,271,315,15,S.white,"strong",20);cta(hero,mode==="rest"?"Review your return":"Plan an activity",18,302,318,mode==="rest"?"return":"pick","accent",52);}
 const b=area(p,"Talk to Bumi",18,553,354,179,"coach");picture(b,"bumi",98,-3,154,154);txt(b,"Bumi",0,151,354,16,S.ink,"strong",20,"CENTER");
 nav(p,"today",mode==="personal");return p;
}
function buildWelcome(key,title,x,y,returning=false){const p=phone(key,title,x,y,true);picture(p,returning?"run":"gym",0,0,390,844,0,.72);shade(p,0,0,390,844,0,true);sys(p,null,true);
 txt(p,"gritfit.",22,49,300,35,S.white,"black",42,"LEFT",-2);
 txt(p,returning?"Back to\nyour week.":"Make it\nrepeat.",22,488,346,72,S.white,"black",67,"LEFT",-5.1);
 txt(p,returning?"Your saved plan is ready on this phone.":"A fitness plan for the week you actually have.",24,645,341,16,S.cream,"body",22);
 foot(p,returning?"Continue as Alex":"Create your profile",returning?"today":"profile","Restore a backup","restore",true);return p;}
function buildPlan(key,title,x,y){const p=phone(key,title,x,y);sys(p);label(p,"WEEK OF MAY 12",22,58,220);
 txt(p,"Your usual\nweek.",22,93,346,59,S.ink,"black",55,"LEFT",-3.8);
 const wk=frame(p,"Weekly rhythm",21,229,348,54,S.ash,13);
 for(const [i,d] of ["M","T","W","T","F","S","S"].entries()){if([0,2,4].includes(i))box(wk,"Scheduled day",8+i*48,7,43,40,S.ink,9);txt(wk,d,8+i*48,18,43,15,[0,2,4].includes(i)?S.cream:S.ink,"strong",19,"CENTER");}
 const tile=area(p,"Repeating strength session",22,304,346,111,"session-pledged");box(tile,"Activity surface",0,0,346,111,S.white,14,S.line);picture(tile,"gym",9,9,102,93,9);txt(tile,"Strength",126,19,200,26,S.ink,"head",30,"LEFT",-1);txt(tile,"Mon · Wed · Fri",126,54,202,14,S.muted,"strong",18);txt(tile,"5:30–6:30 pm",126,75,202,14,S.muted,"body",18);
 const walk=area(p,"Flexible walk",22,427,346,92,"session-personal");box(walk,"Activity surface",0,0,346,92,S.white,13,S.line);picture(walk,"walk",8,8,80,76,9);txt(walk,"Walk",104,14,218,23,S.ink,"head",28,"LEFT",-.8);txt(walk,"Three per week · Flexible",104,49,220,14,S.muted,"body",18);
 row(p,"Friend agreement","Gym commitment · Accepted",539,"pledge-active");cta(p,"Edit repeating week",22,636,169,"change","dark",51);cta(p,"Add activity",199,636,169,"pick","quiet",51);nav(p,"plan");return p;
}
const cells=[0,1,0,2,1,0,3,0,1,0,2,1,0,1,0,2,0,1,4,0,1,0,2,0,1,2,0,0,1,0,1];
function heat(p,pledged=false,x=23,y=395){const colors=[S.ash,"#F9DED0","#F5AD85","#E77542","#A63715"];const letters=["M","T","W","T","F","S","S"];for(let i=0;i<7;i++)txt(p,letters[i],x+i*49,y-24,43,11,S.muted,"strong",15,"CENTER");for(let i=0;i<31;i++){const g=i+3, xx=x+g%7*49, yy=y+Math.floor(g/7)*42;const a=area(p,"May "+(i+1),xx,yy,47,41,"day-detail");const c=pledged?(cells[i]>1?4:0):cells[i];box(a,"Activity level "+c,1,1,44,37,colors[c],8,i===13?S.ink:null);txt(a,String(i+1),1,10,44,13,c===4?S.white:S.ink,"strong",18,"CENTER");}}
function buildProgress(key,title,x,y,pledged=false){const p=phone(key,title,x,y);sys(p);label(p,"MAY 2025",22,59,240);const toggle=area(p,"Review week",289,43,78,44,"weekly");box(toggle,"Review control",0,0,78,44,S.ash,11);txt(toggle,"Review",0,12,78,13,S.ink,"strong",18,"CENTER");
 txt(p,pledged?"07":"18",19,97,275,108,S.ink,"black",104,"LEFT",-8);
 txt(p,pledged?"pledged sessions kept":"sessions completed",24,208,342,24,S.ink,"head",31,"LEFT",-.95);txt(p,pledged?"Across 8 eligible sessions":"Across 11 active days",24,249,330,14,S.muted,"body",19);
 const px=frame(p,"Activity filter",22,282,346,49,S.ash,13);cta(px,"All activity",4,4,166,pledged?"progress":null,pledged?"quiet":"dark",41);cta(px,"Pledged",174,4,168,pledged?null:"pledged-progress",pledged?"dark":"quiet",41);
 heat(p,pledged);const summary=area(p,"May 14 detail",22,656,346,74,"day-detail");box(summary,"Day detail",0,0,346,74,S.white,12,S.line);txt(summary,"Wed, May 14",13,10,305,16,S.ink,"strong",20);txt(summary,pledged?"1 of 2 kept · 1 in review":"2 sessions logged",13,39,305,13,S.muted,"body",18);txt(summary,"›",319,18,22,24,S.ink,"body",24);nav(p,"progress");return p;}
function buildYou(key,title,x,y){const p=phone(key,title,x,y);sys(p);label(p,"LOCAL PROFILE",22,57,208);txt(p,"Alex",20,87,347,78,S.ink,"black",78,"LEFT",-5.4);
 const n=area(p,"Bumi voice and delivery",22,192,346,144,"voice");box(n,"Voice card",0,0,346,144,S.ink,16);picture(n,"bumi",222,4,119,119);txt(n,"Bumi’s voice",16,20,222,26,S.cream,"head",29,"LEFT",-.7);txt(n,"Male · Indian English",16,55,200,14,S.faint,"body",20);txt(n,"Warm / Energetic",16,89,207,14,S.orange,"strong",18);
 row(p,"Appearance","Light, dark and reduced motion",353,"appearance");row(p,"Reminders","Quiet hours and session alerts",418,"reminders");row(p,"Friend agreements","Invites, activity and closure",483,"pledge-active");row(p,"Phone setup","Camera, voice and SMS permissions",548,"permissions");row(p,"Privacy and data","Backup, restore and close profile",613,"privacy");nav(p,"you");return p;
}

function chip(p,text,x,y,w,selected,to){const n=area(p,text,x,y,w,45,to);box(n,"Option surface",0,0,w,45,selected?S.ink:S.white,10,S.line);txt(n,text,4,11,w-8,13,selected?S.cream:S.ink,"strong",18,"CENTER");}
function thumbnail(p,x,y,key,w,h){const b=frame(p,key,x,y,w,h,S.midDark,13);picture(b,key,0,0,w,h);shade(b,0,0,w,h,0,false);return b;}
function step(p,n,total){for(let i=0;i<total;i++)box(p,"Setup progress",22+i*(350/total),89,350/total-6,3,i<n?S.orange:S.line,2);}
function buildProfile(p){sys(p,"welcome");step(p,1,4);header(p,"What should\nwe call you?","Your profile and plan start on this phone.",false,120);input(p,"First name","Alex",336);rule(p,"Your plan, on this phone","You can make an encrypted backup whenever you want.",464);foot(p,"Continue","pick");}
function buildPick(p){sys(p,"profile");step(p,2,4);header(p,"Pick a first\nactivity",null,false,117);
 for(const [i,[key,label]] of [["gym","Strength"],["run","Run"],["walk","Walk"],["home","At home"]].entries()){const x=22+i%2*178,y=246+Math.floor(i/2)*170;const t=thumbnail(p,x,y,key,166,155);txt(t,label,11,111,144,23,S.white,"head",27,"LEFT",-.7);links.push([t.id,key==="walk"?"flexible":"repeat"]);}
 cta(p,"Name my own activity",22,604,346,"custom","quiet",52);foot(p,"Continue","repeat","Describe my week","describe");}
function buildRepeat(p){sys(p,"pick");step(p,3,4);header(p,"Make it\nrepeat.","Pick your days. Set the time once.",false,115);chip(p,"Set days",22,289,169,true,null);chip(p,"Flexible",199,289,169,false,"flexible");
 for(const [i,d] of ["M","T","W","T","F","S","S"].entries())chip(p,d,22+i*50,361,46,[0,2,4].includes(i),null);
 input(p,"Start","5:30 pm",432);input(p,"Length","60 minutes",527);
 txt(p,"Mon · Wed · Fri  /  5:30–6:30 pm",22,619,345,14,S.ink,"strong",20);
 cta(p,"Different times",22,649,346,"exceptions","quiet",47);foot(p,"Review week","confirm");}
function buildConfirm(p){sys(p,"repeat");step(p,4,4);header(p,"Your first\nweek is set.",null,false,118);
 const img=thumbnail(p,22,253,"gym",346,220);txt(img,"Strength",14,155,290,35,S.white,"black",41,"LEFT",-1.7);
 row(p,"Mon · Wed · Fri","Repeats every week",497,"repeat");row(p,"5:30–6:30 pm","Personal tracking",566,"repeat");note(p,"You can add reminders and a friend pledge later.",660);foot(p,"Save and open my plan","today-first");}
function buildCoach(p,state){const isRecovery=state==="recovery";sys(p,"today");txt(p,"Bumi",22,92,320,61,S.ink,"black",61,"LEFT",-4);label(p,state==="listening"?"LISTENING":state==="offline"?"OFFLINE COACH":isRecovery?"SESSION CHECK-IN":"YOUR CONVERSATION",25,162,318);
 picture(p,"bumi",117,196,152,152);
 const waveS=[9,16,22,15,33,45,29,17,39,46,21,13,23,8];for(const[i,b]of waveS.entries())box(p,"Wave segment",119+i*11,378-b/2,4,b,state==="offline"?S.line:S.orange,2);
 if(isRecovery){txt(p,"How did today go?",23,432,345,33,S.ink,"black",35,"LEFT",-1.65);note(p,"Your session ended ten minutes ago. How are you feeling about the rest of today?",480);
 cta(p,"Later today",22,553,169,"move","quiet",55);cta(p,"Another day",199,553,169,"move","quiet",55);cta(p,"I missed it",22,620,169,"miss","quiet",55);cta(p,"I feel unwell",199,620,169,"rest-choice","quiet",55);return;}
 const lines= state==="listening"?[["Bumi","I’m listening. Stop whenever you’re ready."]]:state==="offline"?[["Bumi","I can still help with your saved week here on the phone."]]:[["Alex","I didn’t make it to the gym on Monday."],["Bumi","That slot didn’t work out. How’s today looking?"]];
 for(const[i,[who,msg]]of lines.entries()){const a=frame(p,who,who==="Alex"?102:22,421+i*89,who==="Alex"?266:306,76,who==="Alex"?S.tint:S.ash,13);txt(a,who,12,8,250,11,S.muted,"strong",14);txt(a,msg,12,27,who==="Alex"?240:279,14,S.ink,"body",19);}
 input(p,state==="listening"?"Transcript":"Message","",648);
 // Composer itself is illustrative in the design preview.
 const bar=frame(p,"Conversation controls",22,735,346,62,S.ash,16);const a=area(bar,state==="listening"?"Stop recording":"Microphone",5,6,164,50,state==="listening"?"coach":"listening");box(a,"Mic control",0,0,164,50,S.orange,12);glyph(a,"mic",13,14,21,S.ink);txt(a,state==="listening"?"Stop":"Speak",42,15,113,15,S.ink,"strong",20);
 cta(bar,state==="offline"?"Back to chat":"Check-in example",179,6,162,state==="offline"?"coach":"recover","quiet",50);
}
function buildCamera(p,finish=false){sys(p,finish?"in-session":"session-pledged",true);header(p,finish?"Finish photo":"Start photo","Use a fresh camera photo that shows your workout context.",true,108);const cam=frame(p,"Camera preview",22,221,346,396,S.midDark,18);picture(cam,"gym",0,0,346,396);box(cam,"Viewfinder",28,64,290,244,null,10,S.cream);label(p,"CAMERA ONLY",22,646,310,true);foot(p,"Capture photo",finish?"success":"in-session",null,null,true);}
function buildInfo(p,d){const [key,title,lead,rows,primary,to,secondary,secondaryTo,prev,dark]=d;sys(p,prev,dark);const ht=title.length>25?122:title.includes("\n")?109:105;
 header(p,title,lead,dark,105);let y=ht+160;
 for(const item of (rows??[])){
  const [a,b,c,t]=item;
  if(t==="field"){input(p,a,b,y,dark);y+=96;}
  else if(t==="callout"){rule(p,a,b,y,dark);y+=104;}
  else {row(p,a,b,y,c,dark);y+=65;}
 }
 foot(p,primary,to,secondary,secondaryTo,dark);
}
function buildSession(p,pledged){sys(p,"today");const h=thumbnail(p,22,99,pledged?"gym":"walk",346,314);pill(h,pledged?"Pledged":"Personal",13,13,90,true);txt(h,pledged?"Strength":"Evening\nwalk",14,pledged?224:172,310,53,S.white,"black",48,"LEFT",-3);txt(h,pledged?"5:30–6:30 pm · Local gym":"Flexible · Fits any time today",16,281,313,15,S.white,"strong",19);
 if(pledged){row(p,"Photo check","Fresh start and finish photos",438,"camera-start");row(p,"Change this session","Move it without editing the repeating week",508,"change");note(p,"Low-confidence photos can be retried or held for review.",606);foot(p,"Capture start photo","camera-start","Use agreed friend confirmation","friend-verify");}
 else {row(p,"Quick Done","A personal check-in is enough",449,"quick-done");row(p,"Log another walk","Count a separate session today",519,"extra-log");foot(p,"Mark done","quick-done","Add a private note","private-note");}}
function buildOutcome(p,t){sys(p,t==="review"?"camera-end":"today");if(t==="review"){header(p,"Photo needs\nanother look","The photo didn’t show enough workout context.",false,114);rule(p,"This session is still open","Your friend’s message stays on hold while this is unresolved.",320);row(p,"Use agreed fallback","Only if your agreement permits it",456,"friend-verify");foot(p,"Retake photo","camera-end","Leave it under review","review-held");return;}
 const a=thumbnail(p,22,101,t==="personal"?"walk":"gym",346,299);txt(a,t==="personal"?"Walk\nlogged.":"You showed\nup.",15,156,315,55,S.white,"black",49,"LEFT",-3.4);
 row(p,t==="personal"?"Personal check-in":"Strength session kept",t==="personal"?"You can undo an accidental log.":"The app recorded both photo checks.",428,"progress");
 row(p,"Add a private note","Only you can see it",494,"private-note");foot(p,t==="personal"?"Back to your plan":"See activity history","progress",t==="personal"?"Undo log":null,"today");}
function boardTitle(small,big,y){const n=txt(page,big,0,y,2350,57,S.ink,"black",62,"LEFT",-3.2);txt(page,small,2,y+69,2250,19,S.muted,"strong",26);return n;}
const h=txt(page,"GRITFIT  /  ANDROID",0,-154,1900,80,S.ink,"black",85,"LEFT",-5);txt(page,"Core experience · the activity leads, the dock names each destination",3,-52,1800,23,S.muted,"strong",29);
buildToday("today","14 · Activity due",0,0,"gym");buildPlan("plan","15 · Repeating week",435,0);buildProgress("progress","16 · Month / all activity",870,0);buildYou("you","17 · Profile and preferences",1305,0);
buildWelcome("welcome","01 · First launch",0,1090);buildWelcome("returning","02 · Return to local profile",435,1090,true);

const onboarding=[
["profile","Create a local profile",buildProfile],["pick","Choose an activity",buildPick],["repeat","Set the usual week",buildRepeat],["confirm","Review and save the week",buildConfirm],
["exceptions","Change individual days",p=>buildInfo(p,["exceptions","Different\ntimes","Keep the shared time and override only the days that need it.",[["Wednesday","6:00 pm","","field"],["Friday","5:30 pm","","field"],["Other days","5:30–6:30 pm"]],"Review week","confirm","Back to shared time","repeat","repeat"])],
["flexible","Set a flexible activity",p=>buildInfo(p,["flexible","At your\nown pace","Track your activity whenever it fits the day.",[["Activity","Walk","","field"],["Weekly target","3 sessions","","field"],["Personal goal","Flexible plans carry no stake."]],"Save flexible activity","today-flex","Set fixed days","repeat","pick"])],
["custom","Name a custom activity",p=>buildInfo(p,["custom","Name your\nactivity","Choose the photo category that matches your routine.",[["Activity name","Hostel gym","","field"],["Photo category","Strength","pick"],["Location","Hostel gym","","field"]],"Choose days","repeat",null,null,"pick"])],
["describe","Describe the week",p=>buildInfo(p,["describe","Tell us your\nusual week","Speak or type a description. Check it before saving.",[["Your words","Gym Monday, Wednesday, Friday at half past five.","","field"],["Speak my week","Review microphone access","permission-mic"],["Review and confirm","Gritfit opens matches in the usual week builder","","callout"]],"Review activity matches","pick",null,null,"pick"])]
];
for(const [i,[k,name,build]]of onboarding.entries())build(phone(k,name,(i%6)*435,1090+Math.floor(i/6)*897));
const sessionScreens=[
["day-next","Browse a planned run"],["rest-day","Protected rest day"],["day-empty","No activity planned"],["day-done","Completed strength activity"],
["session-pledged","Pledged activity details",p=>buildSession(p,true)],["session-personal","Personal activity details",p=>buildSession(p,false)],
["camera-start","Capture a fresh start photo",p=>buildCamera(p,false),true],
["in-session","Workout in progress",p=>buildInfo(p,["in-session","Start photo\nrecorded","Finish whenever your workout is done.",[["Finish photo","Capture a fresh view of the selected activity.","","callout"],["Camera not suitable?","Check whether your agreement permits a friend fallback.","friend-verify"],["Change plans","Talk it through with Bumi.","recover"]],"Capture finish photo","camera-end","Return to your plan","today","today",true]),true],
["camera-end","Capture a fresh finish photo",p=>buildCamera(p,true),true],["review-photo","Uncertain photo and retry",p=>buildOutcome(p,"review")],
["success","Verified completion",p=>buildOutcome(p,"pledged")],["quick-done","Personal check-in and undo",p=>buildOutcome(p,"personal")],
["review-held","Evidence remains unverified",p=>buildInfo(p,["review-held","In review","The photo did not show enough workout context.",[["Friend message paused","This session stays unverified while you resolve it.","","callout"],["Try again today","Bring the activity clearly into view.","camera-end"],["Agreed fallback","Request confirmation if your terms allow it.","friend-verify"]],"Return to your plan","today","Talk with Bumi","coach","review-photo"])],
["friend-verify","Friend fallback verification",p=>buildInfo(p,["friend-verify","Ask your\nfriend","Your terms allow a friend to confirm a photo-free session.",[["Friend","Dev · SMS confirmation"],["Awaiting reply","A missing reply keeps this session under review.","","callout"]],"Review SMS draft","sms-review","Back to activity","session-pledged","session-pledged"])],
["extra-log","Log a distinct personal session",p=>buildInfo(p,["extra-log","Log another\nwalk?","You already logged a walk today.",[["Separate session","Count it again when it was a separate walk.","","callout"],["Already logged","Today · 4:20 pm"]],"Log another walk","quick-done","Keep first log only","today","session-personal"])],
["private-note","Write a private note",p=>buildInfo(p,["private-note","A note for\nyourself","Keep a detail that will help next time.",[["Private note","Evening works better after class.","","field"],["Only on your phone","Friend messages do not include private notes.","","callout"]],"Save note","today",null,null,"session-personal"])]
];
for(const [i,[k,name,build,dark]]of sessionScreens.entries()){
 const x=i%6*435,y=3020+Math.floor(i/6)*897;
 if(build)build(phone(k,name,x,y,dark));else buildToday(k,name,x,y,["next","rest","empty","done"][i]);
}

const groups=[
 {y:5760,title:"03   Change the plan",sub:"Single occurrences and repeating edits are different actions. Prior outcomes stay visible.",rows:[
 ["change","34 · Edit scope","Change\nyour plan","What needs to move?",[["This session only","Keep the rest of the repeating week","move"],["Repeating week","Choose days, times and when the change starts","weekly-edit"],["Protected rest","Keep your health reason private","rest-choice"]],"Continue with this session","move",null,null,"plan"],
 ["move","35 · Move just one session","Move this\nsession","Strength · Wednesday, May 14",[["New date","Wednesday, May 14","","field"],["New start time","7:00 pm","","field"],["Original pledge period","Your agreement keeps the original period and move rules.","","callout"]],"Review move","move-preview",null,null,"change"],
 ["move-preview","36 · Confirm a one-off move","Check the\nnew time","The repeating week stays as it is.",[["Before","Wed, May 14 · 5:30–6:30 pm"],["After","Wed, May 14 · 7:00–8:00 pm"],["Outcome","Rescheduled under your current agreement.","","callout"]],"Save this move","day-next","Edit time","move","move"],
 ["weekly-edit","37 · Repeating week edit","Change the\nusual week","Start with what’s already scheduled.",[["Repeating days","Mon · Wed · Fri","repeat"],["New start time","6:00 pm","","field"],["New schedule starts","Monday, May 19","","field"]],"Review changes","amendment","Travel or time zone","timezone","change"],
 ["timezone","38 · Travel and time zone","Time zone","Choose how scheduled sessions move when you travel.",[["Current zone","Asia/Kolkata"],["New zone","Select time zone","","field"],["Keep my local clock time","A five thirty session stays at five thirty local."],["Keep the original moment","The time shown changes to match the new zone."]],"Preview travel change","amendment",null,null,"weekly-edit"],
 ["amendment","39 · Review repeating pledge change","Proposed\nschedule","Mon · Wed · Fri · 6:00–7:00 pm",[["Proposed start","Monday, May 19"],["Current agreement","The existing schedule applies until your friend accepts.","","callout"],["Affected upcoming sessions","Mon 19 · Wed 21 · Fri 23"]],"Request friend acceptance","pledge-pending","Return to editor","weekly-edit","weekly-edit"],
 ["archive","40 · Archive a routine","Archive\nstrength?","You can keep this routine in your records.",[["History stays available","Completed sessions and settled pledge entries remain visible.","","callout"],["Friend agreement","Close or amend an active commitment before ending it.","closure"]],"Review agreement first","closure","Keep activity","plan","plan"],
 ]},
 {y:7750,title:"04   Make and manage a pledge",sub:"Review exact terms, consent, message delays and confirmation with a friend who has no app.",rows:[
 ["pledge-start","41 · Start an optional pledge","Commit with\na friend","Pick a scheduled activity. A personal plan works on its own.",[["Strength","Mon · Wed · Fri · 5:30 pm"],["Accountability is optional","You’ll confirm the exact terms together over SMS.","","callout"]],"Set the terms","pledge-terms","Keep it personal","plan","plan"],
 ["pledge-terms","42 · Amount, allowance and period","Agree the\nterms","Set the consequences before you invite your friend.",[["Per additional miss","₹500","","field"],["Misses allowed","2 per week","","field"],["Allowance","Shared or separate by activity"]],"Add friend and evidence","pledge-friend",null,null,"pledge-start"],
 ["pledge-friend","43 · Friend and proof rules","Who’s in\nwith you?","Your friend doesn’t need Gritfit.",[["Friend’s name and number","Dev · phone number","","field"],["Evidence method","Fresh in-app photos","camera-start"],["Photo-free fallback","Friend confirmation, if agreed","friend-verify"]],"Review the invitation","sms-review",null,null,"pledge-terms"],
 ["sms-review","44 · Review SMS before send","Review the\nmessage","Only the agreed session, rule and amount appear in this message.",[["To Dev","Friend confirmation via your selected SIM"],["Sample SMS","Gym · two allowed misses per week · ₹500 per extra miss. Reply to accept.","","callout"],["Check your SMS plan","Your carrier’s plan covers any sending and reply charges."]],"Preview pending invitation","pledge-pending",null,null,"pledge-friend"],
 ["pledge-pending","45 · Waiting for acceptance","Waiting\nfor Dev","Your friend’s reply confirms the terms.",[["Status","Awaiting SMS acceptance"],["Until accepted","The new pledge or edit has no effect.","","callout"],["Check message status","See outgoing messages and any failed sends","outbox"]],"Back to your week","plan","Review accepted example","pledge-active","plan"],
 ["pledge-active","46 · Active agreement details","Gym\ncommitment","Accepted by Dev.",[["₹500 per extra miss","Two misses allowed each week"],["Coverage and evidence","Strength · fresh photos with agreed fallback"],["Notifications","Pending, sent, cancelled and corrected","outbox"],["Ledger and settle up","See settled outcomes and optional UPI","ledger"],["Edit or close","Future terms need friend confirmation","closure"]],"Review proposed changes","amendment","Set up a pledge","pledge-start","you"],
 ["outbox","47 · Friend SMS hold and cancellation","Friend\nmessages","Review changes before a message leaves your phone.",[["On hold · 2 min left","Extra missed session · scheduled for Dev"],["Cancel queued message","If this was a mistake, correct the outcome before sending.","","callout"],["Already sent or failed","Review delivery before retrying or sending a correction","sms-correction"]],"Cancel this queued message","sms-cancelled",null,null,"pledge-active"],
 ["sms-cancelled","48 · Cancelled friend alert","Message\ncancelled","Dev hasn’t received this queued message.",[["Review the session","Correct the recorded outcome if needed","recover"]],"Back to messages","outbox",null,null,"outbox"],
 ["sms-correction","49 · Delivered, failed and correction","Message\nstatus","Use message history to see what left your phone.",[["Delivered","A sent SMS can’t be recalled."],["Failed","Retry the same event after reviewing SIM readiness.","permissions"],["Correction","A separate message can explain a changed outcome."]],"Review message","sms-review",null,null,"outbox"],
 ["ledger","50 · Pledge ledger","Settled\noutcomes","This week · Strength",[["Total for this period","₹500 · one additional miss"],["Saturday, May 10","Original miss retained after a later comeback","late-return"],["Optional UPI ID","Dev’s saved payment handle","settle"]],"Settle up","settle",null,null,"pledge-active"],
 ["settle","51 · Optional external settlement","Settle up","Check the recipient before opening your UPI app.",[["Recipient","Dev"],["Amount","₹500","","field"],["Record of payment","Confirm payment in your payment app, then record it here.","","callout"]],"Record a payment manually","ledger","Back to ledger","ledger","ledger"],
 ]}
];
const previous=page.children.filter(n=>(n.type==="FRAME"&&n.name===groups[0].rows[0][1]&&n.y===groups[0].y+112)||(n.type==="TEXT"&&[groups[0].title,groups[0].sub].includes(n.name)&&n.y>=groups[0].y&&n.y<groups[0].y+112));
const removed=previous.map(n=>n.id);previous.forEach(n=>n.remove());
for(const g of groups){boardTitle(g.sub,g.title,g.y);for(const[i,d]of g.rows.entries()){const p=phone(d[0],d[1],i%6*435,g.y+112+Math.floor(i/6)*897,d[10]);buildInfo(p,[d[0],...d.slice(2)]);}}

const coachY=9780;boardTitle("Touch Bumi to open the same history. The microphone has its own control.","05   Coach and recovery",coachY);
const buddies=[
 ["coach","52 · Bumi / full conversation",p=>buildCoach(p,"ready")],
 ["listening","53 · Listening and editable transcript",p=>buildCoach(p,"listening")],
 ["offline","54 · Offline or voice unavailable",p=>buildCoach(p,"offline")],
 ["recover","55 · Missed-session check-in",p=>buildCoach(p,"recovery")],
 ["miss","56 · Private missed-session reflection",p=>buildInfo(p,["miss","What got\nin the way?","You can tell Bumi as much as you want.",[["Private reason","Class ran late.","","field"],["Private reflection","If you enabled screen-use insights, review timing context here. It does not change your pledge.","","callout"]],"Confirm I missed it","review-miss","Rest instead","rest-choice","recover"])],
 ["rest-choice","57 · Protect rest",p=>buildInfo(p,["rest-choice","Take the time\nyou need","Your reason stays private. Protected sessions don’t send a friend alert.",[["Protect","Next two sessions","","field"],["Or protect until","Choose a date","","field"],["Return","Review your plan when you’re ready.","","callout"]],"Confirm protected rest","rest-day",null,null,"recover"])],
 ["return","58 · Return from protected rest",p=>buildInfo(p,["return","Ready to\ncome back?","Pick the next step that feels realistic.",[["Resume your usual week","Return to the next planned activity.","today"],["Take more time","Extend protected rest","rest-choice"],["Review the plan","See your repeating days and times","plan"]],"Resume next session","today","Review my week","plan","rest-day"])],
 ["review-miss","59 · Check outcome before it settles",p=>buildInfo(p,["review-miss","Review this\nmiss","Review what your agreement says before confirming.",[["Private reason","Only visible to you"],["Current allowance","1 of 2 allowed misses used"],["If an alert is due","A queued message gives you time to cancel or correct it.","","callout"]],"Confirm outcome","outbox","Go back","recover","recover"])],
];
for(const [i,[k,n,b]]of buddies.entries())b(phone(k,n,i%6*435,coachY+112+Math.floor(i/6)*897));
const progressY=11800;boardTitle("Stable quantities, complete day details and recovery history.","06   Read your record",progressY);
buildProgress("pledged-progress","60 · Month / pledged filter",0,progressY+112,true);
const reports=[
 ["day-detail","61 · Exact daily outcomes","Wed,\nMay 14","Every activity behind the color.",[["Gym · 1 of 2 kept","Second session awaiting evidence review","review-held"],["Walk","Personal · logged at 4:20 pm","quick-done"],["Protected rest","A protected occurrence stays outside pledge counts."]],"Back to the month","progress",null,null,"progress"],
 ["weekly","62 · Weekly review","You came\nback.","See this week’s consistency and a practical next step.",[["3 sessions kept","2 pledged · 1 personal"],["Most difficult slot","Wednesday evening. What made that difficult?","coach"],["One change to consider","Try six instead of half past five next week.","","callout"]],"Talk it through","coach","Keep my plan","plan","progress"],
 ["late-return","63 · Late comeback and original outcome","A late return\nstill counts","Today’s return belongs to today.",[["Original session","Sat, May 10 · Missed and settled"],["Comeback","Mon, May 12 · Completed"],["Ledger","Your existing settled outcome stays recorded.","","callout"]],"Back to progress","progress","Review ledger","ledger","ledger"],
];
for(const [i,d]of reports.entries())buildInfo(phone(d[0],d[1],(i+1)*435,progressY+112),[d[0],...d.slice(2)]);
const settingsY=12850;boardTitle("Voice, reminders, dark mode, optional permissions, data and ending a commitment.","07   Make it yours",settingsY);
const settings=[
 ["voice","64 · Bumi’s Warm / Energetic delivery","Bumi’s\nvoice","One male voice · Indian English",[["Warm","Gentle pacing for check-ins and rest"],["Energetic","More lift for starts and comebacks"],["Preview line","“Your next session is at five thirty this evening.”","","callout"]],"Preview conversation","coach","Save delivery","you","you"],
 ["appearance","65 · Dark and accessible appearance","Appearance","Preferences apply to all four tabs.",[["Theme","Light · Dark · System"],["Motion","Reduce non-essential motion"],["Text","Follow your Android text size"]],"Save preferences","you",null,null,"you"],
 ["reminders","66 · Reminders and quiet hours","Reminders","Choose when Gritfit should reach you.",[["Session reminder","Ten minutes before"],["Quiet hours","10:00 pm–7:00 am","","field"],["Lock-screen reminders","Show general copy with Start, Move and Unwell.","","callout"]],"Save reminders","you","Phone notification settings","permissions","you"],
 ["permissions","67 · Phone readiness and permissions","Phone setup","Use each permission when you need the feature.",[["Camera","Fresh workout photos","camera-start"],["Microphone","Talk to Bumi","permission-mic"],["SMS setup","Confirm the SIM used for friend messages","sms-setup"],["Usage access","Optional private timing insight","usage"],["Notifications","Session reminders and check-ins","reminders"]],"Back to settings","you",null,null,"you"],
 ["permission-mic","68 · Microphone permission choice","Talk with\nBumi","Allow access when you want to speak to your coach.",[["Voice on your terms","Recording starts from the mic control. You can also type.","","callout"],["Offline or denied","Keep using your local plan and typed coach.","offline"]],"Request microphone in app","listening","Keep typing","coach","coach"],
 ["sms-setup","69 · SMS SIM readiness","Set up SMS","Gritfit uses your phone’s included SMS where available.",[["Default SIM","Choose the line used for messages","","field"],["Messaging access","Required to process agreement replies on supported installations"],["Pause setup","You can keep using personal routines.","","callout"]],"Back to friend invitation","sms-review","Keep tracking personally","today","permissions"],
 ["usage","70 · Optional timing insight consent","Private\ntiming insight","When you choose to share it with yourself, Bumi can ask about time in selected apps.",[["Usage access","Optional Android permission"],["What stays private","Your app names and health reasons never go to your friend.","","callout"],["Insight can be incomplete","It does not determine a miss or financial consequence."]],"Enable in Android settings","permissions","Keep it off","you","permissions"],
 ["privacy","71 · Privacy and data hub","Privacy\nand data","Your plan stays on this phone unless you choose to make a backup.",[["Photo processing","Temporary workout verification"],["Conversation history","Retention and delete options","retention"],["Export backup","Save your local history","export"],["Restore backup","Review what will be restored","restore"],["Close profile","Resolve any active commitment first","closure"]],"Back to settings","you",null,null,"you"],
 ["retention","72 · Conversation retention","Conversation\nhistory","Choose how long this phone keeps your coach chat.",[["Keep conversation for","30 days","","field"],["Delete existing history","Your saved schedule and check-ins are separate."]],"Save retention","privacy",null,null,"privacy"],
 ["export","73 · Encrypted backup","Back up\nyour plan","Save an encrypted copy in a place you control.",[["Included","Routines, sessions and descriptive pledge history"],["Kept out","Live SMS reply codes, photo bytes and friend-send permission.","","callout"]],"Choose backup location","privacy",null,null,"privacy"],
 ["restore","74 · Restore and review","Restore a\nbackup","Choose your encrypted Gritfit file.",[["Backup file","Select a file","","field"],["After restore","Your history returns. Active pledges require new friend consent.","","callout"]],"Preview restored profile","returning","Go back","welcome","privacy"],
 ["closure","75 · Goal or agreement closure","Close the\ncommitment","Ask your friend to confirm the agreed ending.",[["Choose the reason","Goal reached or end agreement","","field"],["Review settled amounts","Your past outcomes stay in the ledger","ledger"],["Friend confirmation","Your agreement can remain pending until the reply arrives.","","callout"]],"Review closure SMS","closure-pending","Keep agreement active","pledge-active","pledge-active"],
 ["closure-pending","76 · Waiting for closure reply","Closure\nrequested","Dev can confirm the agreement ending by SMS.",[["Status","Waiting for friend confirmation"],["Local tracking","Your personal routines can keep running.","","callout"],["Uninstall","Android cannot deliver a final message after removal."]],"Preview confirmed closure","closure-done","Back to your plan","plan","closure"],
 ["closure-done","77 · Closure approved / remove data","Commitment\nclosed","Dev has confirmed the ending.",[["Keep a copy","Export your records before removing this profile","export"],["Remove local profile","Confirm before deleting the local schedule and conversation.","","callout"]],"Review profile removal","delete-final","Keep local history","you","closure-pending"],
 ["delete-final","78 · End of journey / delete confirmation","Remove this\nprofile?","Review this action before deleting local data.",[["This phone","Schedules, notes and chat will be removed."],["Export first","Keep a copy you control if you need it","export"]],"Confirm remove profile","welcome","Keep profile","you","closure-done"],
];
for(const [i,d]of settings.entries())buildInfo(phone(d[0],d[1],i%6*435,settingsY+112+Math.floor(i/6)*897),[d[0],...d.slice(2)]);

buildToday("today-first","11 · First personal activity ready",1740,1987,"personal");
const firstPlan=phone("plan-first","12 · First week / personal setup",2175,1987);
sys(firstPlan);label(firstPlan,"WEEK OF MAY 12",22,61,220);header(firstPlan,"It starts\nwith one.",null,false,102);const block=thumbnail(firstPlan,22,248,"gym",346,285);
txt(block,"Strength",14,181,300,45,S.white,"black",45,"LEFT",-2.5);txt(block,"Mon · Wed · Fri · 5:30 pm",15,237,300,15,S.white,"strong",20);
row(firstPlan,"Edit your usual week","Set the time once, then adjust individual days",560,"change");
row(firstPlan,"Add a friend pledge","Optional accountability with someone you trust",627,"pledge-start");nav(firstPlan,"plan",true);
const initialProgress=phone("progress-first","13 · First progress / no activity logged",1305,3020);
initialProgress.x=2610;
sys(initialProgress);label(initialProgress,"FIRST WEEK",22,61,280);txt(initialProgress,"0",20,104,290,112,S.ink,"black",105,"LEFT",-8);txt(initialProgress,"completed sessions",24,219,342,25,S.ink,"head",32,"LEFT",-1);
const ph=thumbnail(initialProgress,22,287,"walk",346,310);txt(ph,"The first one\nsets the pace.",15,179,310,42,S.white,"black",39,"LEFT",-2);
cta(initialProgress,"See planned activity",22,632,346,"today-first","dark");nav(initialProgress,"progress",true);
const firstDone=phone("quick-first","79 · First personal strength check-in",1305,progressY+112);
firstDone.x=1740;
sys(firstDone,"today-first");const q=thumbnail(firstDone,22,104,"gym",346,336);txt(q,"Strength\nlogged.",15,180,314,55,S.white,"black",50,"LEFT",-3.2);
row(firstDone,"Personal check-in","Recorded on your phone",470,"progress");row(firstDone,"Add a note","Only you can see it",550,"private-note");
foot(firstDone,"See your progress","progress","Undo this check-in","today-first");


const gallery=[["gallery-1","Activity photography · first selection",false],["gallery-2","Activity photography · editorial additions",true]];
for(const [key,name,isEditorial] of gallery){
 const p=phone(key,name,0,16030,true);sys(p,null,true);
 header(p,isEditorial?"New training\nportraits":"Activity\nphotography","Strength, running, walking and home training.",true,99);
 for(const [i,[kind,labelText]] of [["gym","Strength"],["run","Run"],["walk","Walk"],["home","At home"]].entries()){
  const tile=thumbnail(p,22+176*(i%2),274+200*Math.floor(i/2),kind,166,183);
  tile.forceArt=isEditorial?"editorial":"original";
  txt(tile,labelText,12,140,140,24,S.white,"head",27,"LEFT",-.9);
 }
 cta(p,isEditorial?"See original photos":"See editorial additions",22,745,346,isEditorial?"gallery-1":"gallery-2");
}
const chapterDefinitions=[
 ["Entry and setup",["welcome","returning","profile","pick","repeat","confirm","exceptions","flexible","custom","describe","today-first","plan-first","progress-first"]],
 ["Activities and proof",["today","day-next","rest-day","day-empty","day-done","session-pledged","session-personal","camera-start","in-session","camera-end","review-photo","success","quick-done","review-held","friend-verify","extra-log","private-note","quick-first"]],
 ["Week and month",["plan","plan-month","change","move","move-preview","weekly-edit","timezone","amendment","archive"]],
 ["Friend pledge",["pledge-start","pledge-terms","pledge-friend","sms-review","pledge-pending","pledge-active","outbox","sms-cancelled","sms-correction","ledger","settle"]],
 ["Bumi and recovery",["coach","listening","offline","recover","miss","rest-choice","return","review-miss"]],
 ["Consistency",["progress","pledged-progress","day-detail","weekly","late-return"]],
 ["Settings and closure",["you","voice","appearance","dark-ready","reminders","permissions","permission-mic","sms-setup","usage","privacy","retention","export","restore","closure","closure-pending","closure-done","delete-final"]],
 ["Photo library",["gallery-1","gallery-2"]]
];
const special={
 today:["Swipe between today’s activities","view=activity"],
 plan:["Weekly planner","view=planner"],
 "plan-month":["Monthly planner and full agenda","view=planner&range=month"],
 progress:["Bklit consistency · All activity","view=progress"],
 "pledged-progress":["Bklit consistency · Pledged","view=progress&filter=pledged"],
 "today-flex":["First flexible activity","view=activity"]
};
screens["plan-month"]=screens.plan;
const flexible=phone("today-flex","First flexible activity",0,15400);
sys(flexible);label(flexible,"YOUR FIRST WEEK",22,59,290);
txt(flexible,"Walk",20,96,348,74,S.ink,"black",76,"LEFT",-4.4);
const walkStarter=thumbnail(flexible,22,207,"walk",346,324);txt(walkStarter,"A little\nfresh air.",15,196,314,43,S.white,"black",41,"LEFT",-2.5);
row(flexible,"Flexible target","3 walks per week · no fixed time",555,"flexible");cta(flexible,"Mark this walk done",22,646,346,"quick-done");nav(flexible,"today",true);
const night=phone("dark-ready","Dark appearance example",0,15400,true);sys(night,"appearance",true);
txt(night,"gritfit.",22,56,250,34,S.cream,"black",40,"LEFT",-2);
const darkArt=thumbnail(night,19,134,"gym",352,459);txt(darkArt,"Strength\nsession",16,284,309,50,S.white,"black",47,"LEFT",-3);txt(darkArt,"5:30–6:30 pm · Local gym",16,391,310,16,S.white,"strong",20);
cta(night,"Start session",22,619,346,"session-pledged");nav(night,"today");
delete special["today-flex"];
const linksByNode=new Map(links);
const knownEntries=chapterDefinitions.flatMap(([,keys])=>keys);
const missing=knownEntries.filter(key=>!screens[key]&&!special[key]);
if(missing.length)throw Error("Missing review screens: "+missing.join(", "));
for(const k of ["welcome","confirm","camera-end"]){
 const root=nodes.get(screens[k]);
 for(const [id,to] of linksByNode){
  let target=nodes.get(id);
  while(target?.parent&&target.parent.type!=="PAGE")target=target.parent;
  if(target!==root)continue;
  if(k==="confirm"&&to==="today")linksByNode.set(id,"today-first");
  if(k==="camera-end"&&to==="review-photo")linksByNode.set(id,"success");
 }
}
function cssColor(c,alpha=1){return "rgba("+Math.round(c.r*255)+","+Math.round(c.g*255)+","+Math.round(c.b*255)+","+alpha+")";}
function artFor(n){
 for(let e=n;e;e=e.parent)if(e.forceArt)return e.forceArt;
 for(let e=n;e;e=e.parent)if(e.id===screens.welcome||e.id===screens.returning||e.id===screens.pick||e.id===screens["today-first"]||e.id===screens["dark-ready"])return "editorial";
 return "original";
}
function makeEl(n){
 const destination=linksByNode.get(n.id);
 const target=knownEntries.includes(destination)?destination:null;
 const el=document.createElement(target?"button":"div");
 el.className="layer "+(target?"hit ":"")+(n.type==="TEXT"?"type":n.type==="FRAME"?"shape cut":"shape");
 if(target){el.type="button";el.dataset.route=target;el.setAttribute("aria-label",n.name);}
 const st=el.style;
 st.left=n.x+"px";st.top=n.y+"px";st.width=n.width+"px";
 if(n.type!=="TEXT")st.height=n.height+"px";
 if(n.cornerRadius)st.borderRadius=Math.min(32,n.cornerRadius+(n.cornerRadius>7?3:0))+"px";
 const paint=Array.isArray(n.fills)?n.fills[0]:null;
 if(n.type==="TEXT"){
  const display=n.fontName?.family==="Geist";if(display)el.classList.add("display");
  st.fontSize=n.fontSize+"px";st.lineHeight=(n.lineHeight?.value??Math.round(n.fontSize*1.24))+"px";
  st.letterSpacing=Math.max(display?-n.fontSize*.047:-n.fontSize*.015,n.letterSpacing?.value??0)+"px";
  st.fontWeight=n.fontName?.style==="Black"?"650":n.fontName?.style==="Bold"?"640":n.fontName?.style==="Semi Bold"?"580":"420";
  st.color=paint?.color?cssColor(paint.color,paint.opacity??1):"#121212";
  st.textAlign=(n.textAlignHorizontal??"LEFT").toLowerCase();el.textContent=n.characters;
 } else if(paint?.type==="SOLID")st.background=cssColor(paint.color,paint.opacity??1);
 else if(paint?.type==="GRADIENT_LINEAR"){
  st.background="linear-gradient(180deg,"+paint.gradientStops.map(stop=>cssColor(stop.color,stop.color.a??1)+" "+Math.round(stop.position*100)+"%").join(",")+")";
 } else if(paint?.type==="IMAGE"){
  const im=document.createElement("img"), [a,b]=paint.imageTransform;
  im.alt="";im.decoding="async";
  im.src=paint.imageHash==="bumi"?"../../web/assets/coach-bumi.png":artFor(n)==="editorial"?"assets/iteration-017/editorial-activity-photos.png":"assets/iteration-016/activity-photos.png";
  const w=n.width/a[0],h=n.height/b[1];
  Object.assign(im.style,{width:w+"px",height:h+"px",left:-a[2]*w+"px",top:-b[2]*h+"px"});el.append(im);
 }
 if(n.strokes?.[0])st.border=(n.strokeWeight||1)+"px solid "+cssColor(n.strokes[0].color);
 if(n.type==="VECTOR"){
  el.innerHTML=n.markup;
  const svg=el.firstElementChild;if(svg){svg.style.width="100%";svg.style.height="100%";}
 }
 for(const child of n.children)el.append(makeEl(child));
 return el;
}
const device=document.querySelector("#device");
const host=document.querySelector("#phone-wrap");
let current="welcome",previousFrame=null;
function labelFor(key){
 if(special[key])return special[key][0];
 return nodes.get(screens[key])?.name.replace(/^\d+\s*·\s*/,"")||key;
}
function fit(){
 const width=host.parentElement.clientWidth;
 const scale=Math.min(1,width/390);
 host.style.width=390*scale+"px";host.style.height=844*scale+"px";
 device.style.transform="scale("+scale+")";
}
const frameScaleObserver=new ResizeObserver(fit);frameScaleObserver.observe(host.parentElement);
function render(key,focus=false){
 if(!knownEntries.includes(key))return;
 current=key;previousFrame=null;
 const chapter=chapterDefinitions.find(([,keys])=>keys.includes(key));const at=chapter[1].indexOf(key);
 if(special[key]){
  const iframe=document.createElement("iframe");iframe.title=special[key][0];
  iframe.src="iteration-016-interaction-preview.html?embed=1&art=editorial&"+special[key][1];
  device.replaceChildren(iframe);previousFrame=iframe;
 }else{
  const n=nodes.get(screens[key]);const screen=makeEl(n);
  screen.style.left="0";screen.style.top="0";device.replaceChildren(screen);
 }
 document.querySelector("#screen-name").textContent=labelFor(key);
 document.querySelector("#chapter-label").textContent=chapter[0];
 document.querySelector("#back").disabled=at===0;
 document.querySelector("#forward").disabled=at===chapter[1].length-1;
 document.querySelector("#mobile-index").value=key;
 const options=document.querySelector("#screens");
 options.replaceChildren(...chapter[1].map(k=>makeRoute(k,labelFor(k),"option",k===key)));
 for(const node of document.querySelectorAll(".chapter"))node.setAttribute("aria-pressed",String(node.dataset.route===chapter[1][0]));
 if(focus)options.querySelector('[aria-current="page"]')?.focus();
 document.title="Gritfit · "+labelFor(key);
 fit();
}
function makeRoute(key,title,cls,selected=false){
 const b=document.createElement("button");b.type="button";b.dataset.route=key;b.textContent=title;b.className=cls;
 if(selected)b.setAttribute("aria-current","page");return b;
}
const tabs=document.querySelector("#chapters");
const picker=document.querySelector("#mobile-index");
for(const [title,keys] of chapterDefinitions){
 const button=makeRoute(keys[0],title,"chapter");const info=document.createElement("small");info.textContent=keys.length;button.append(info);tabs.append(button);
 const group=document.createElement("optgroup");group.label=title;
 for(const key of keys){const op=document.createElement("option");op.value=key;op.textContent=labelFor(key);group.append(op);}picker.append(group);
}
document.addEventListener("click",event=>{
 const route=event.target.closest("button[data-route]");
 if(route){render(route.dataset.route);return;}
 const dir=event.target.id==="back"?-1:event.target.id==="forward"?1:0;
 if(dir){const ids=chapterDefinitions.find(([,keys])=>keys.includes(current))[1];const k=ids[ids.indexOf(current)+dir];if(k)render(k);}
});
picker.addEventListener("change",()=>render(picker.value));
window.addEventListener("message",event=>{
 const route=event.data?.screen;
 if(event.source===previousFrame?.contentWindow&&event.data?.type==="gritfit-flow"&&(route==="you"||route==="coach"))render(route);
});
render("welcome");
}
assembleReview().catch(error=>{const target=document.querySelector("#screen-name");target.textContent="Design preview could not load.";console.error(error);});
