const fs = require("node:fs");
const path = require("node:path");
const {createRequire} = require("node:module");
const {createHash} = require("node:crypto");
const {zstdCompressSync} = require("node:zlib");
const out = process.argv[2];
if(!out)throw Error("Pass an output .fig path");
const requireExportTool = createRequire(path.resolve(".tools/gritfit-figma-export/package.json"));
const fig = requireExportTool("openfig-core");
const original = fs.readFileSync("docs/planning/iteration-017-full-flow-review.js","utf8");
const start = original.indexOf("const nodes=new Map()");
const stop = original.indexOf("function cssColor(");
if(start<0||stop<=start) throw Error("Review source boundary unavailable");
const AsyncFunction=Object.getPrototypeOf(async function(){}).constructor;

async function main() {
 const review=await new AsyncFunction(original.slice(start,stop)+
  "return {nodes,screens,chapterDefinitions,linksByNode,links,phone,area,box,frame,pill,cta,txt,sys,nav,tool,glyph,picture,shade,fill,rgb,label,heat,row,thumbnail,ico,S};")();
 const {nodes,screens,chapterDefinitions,linksByNode,links,phone,area,box,frame,pill,cta,txt,sys,nav,glyph,picture,shade,fill,label,heat,row,thumbnail,ico,S}=review;
 const customInteractions=new Map();
 function addInteraction(node,to,trigger="ON_CLICK",slide=null){customInteractions.set(node.id,{to,trigger,slide});}
 function outline(p,name,x,y,w,h,to,icon){
  const a=area(p,name,x,y,w,h,to);const d=box(a,"Control surface",0,0,w,h,S.baseDark,14,S.faint);
  d.fills=[fill(S.baseDark,.55)];d.strokes=[fill(S.white,.37)];
  glyph(a,icon,Math.round((w-22)/2),Math.round((h-22)/2),22,S.white);return a;
 }
 function photo(p,k,x,y,w,h,r=0,anchor=.5,art="editorial"){
  const n=picture(p,k,x,y,w,h,r,anchor);n.forceArt=art;return n;
 }
 function labelPill(p,s,x,y,w,light){const f=frame(p,s,x,y,w,25,light?S.paper:S.midDark,8);txt(f,s,4,5,w-8,11,light?S.ink:S.white,"strong",15,"CENTER");return f;}
 function thisWeek(p,picked=2){
  const lab=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"], nums=[12,13,14,15,16,17,18];
  for(let i=0;i<7;i++){
   const day=area(p,"May "+nums[i],18+i*51,80,49,54,i===picked?null:i===6?"rest-day":"day-next");
   const b=box(day,"Day surface",1,0,46,53,picked===i?S.paper:S.baseDark,11);
   if(picked!==i)b.fills=[fill(S.baseDark,.34)];
   txt(day,lab[i],0,7,49,11,picked===i?S.ink:S.cream,"body",14,"CENTER");txt(day,String(nums[i]),0,24,49,20,picked===i?S.ink:S.cream,"head",24,"CENTER",-.6);
  }
 }
 const dayActivities=[
   {key:"gym",title:"Strength\nsession",place:"5:30–6:30 pm · Local gym",frame:"today",done:"today-gym-done",status:"Pledged",action:"session-pledged",crop:.54,art:"editorial"},
   {key:"run",title:"Evening run",place:"6:40–7:05 pm · Running track",frame:"today-run",done:"today-run-done",status:"Personal",action:"today-run-done",crop:.54,art:"editorial"},
   {key:"walk",title:"Walk",place:"7:15–7:40 pm · Around the neighbourhood",frame:"today-walk",done:"today-walk-done",status:"Personal",action:"today-walk-done",crop:.52,art:"editorial"},
 ];
 function activity(item,index,done=false){
  const key=done?item.done:item.frame;
  const p=phone(key,item.title.replace("\n"," ")+" · "+(done?"completed":"carousel "+(index+1)),0,0,true);
  const backdropPhoto=photo(p,item.key,0,0,390,844,0,item.crop,item.art);
  backdropPhoto.layerBlur=18;
  const scrim=box(p,"Photo scrim",0,0,390,844,null);
  scrim.fills=[{type:"GRADIENT_LINEAR",gradientTransform:[[0,1,0],[-1,0,1]],gradientStops:[
   {position:0,color:{...rgb(S.ink),a:.7}},{position:.28,color:{...rgb(S.ink),a:.09}},{position:.44,color:{...rgb(S.ink),a:.12}},{position:.80,color:{...rgb(S.ink),a:.9}},{position:1,color:{...rgb(S.ink),a:1}}]}];
  sys(p,null,true);txt(p,"gritfit.",20,37,210,29,S.white,"head",33,"LEFT",-1.6);txt(p,"Wed, May 14",248,43,123,12,S.white,"strong",16,"RIGHT");thisWeek(p);
  const hero=area(p,"Swipe activity photo",17,148,356,230,null);
  photo(hero,item.key,0,0,356,230,22,item.crop,item.art);
  const bumi=area(p,"Talk with Bumi",298,646,72,101,"coach");picture(bumi,"bumi",2,0,68,68);txt(bumi,"Bumi",0,72,72,12,S.white,"strong",16,"CENTER");
  const greeting=frame(p,"Greeting",207,664,85,28,S.paper,8);
  txt(greeting,"Hey, Alex.",3,5,79,12,S.ink,"strong",17,"CENTER");
  const glass=area(p,"Activity details",17,423,356,151,null);
  const bg=box(glass,"Tinted glass",0,0,356,151,S.midDark,22,S.faint);
  bg.fills=[fill(S.baseDark,.79)];bg.strokes=[fill(S.white,.32)];bg.backdrop=14;
  txt(glass,done?"Completed":"Planned activity",15,13,208,12,S.cream,"strong",16);
  labelPill(glass,item.status,276,12,68,true);
  txt(glass,item.title,15,42,311,45,S.white,"head",46,"LEFT",-1.9);
  txt(glass,item.place,15,133,277,13,S.cream,"body",18);
  const change=area(glass,"Change this activity",282,115,69,46,"change");
  txt(change,"Change",2,14,65,12,S.white,"strong",17,"CENTER");
  const action=area(p,done?"Session done":index===0?"Start session":"Mark session done",17,582,356,58,done?index===0?"success":"quick-done":item.action);
  box(action,"Action surface",0,0,356,58,done?S.green:S.orange,19);
  box(action,"Icon enclosure",8,7,43,44,done?S.greenInk:"#F47C4F",12);
  if(done||index>0)glyph(action,"check",19,18,21,done?S.white:S.ink);
  else {const tri=figmaIcon("play",21,S.ink);action.appendChild(tri);tri.x=19;tri.y=19;}
  txt(action,action.name,62,17,249,18,done?S.greenInk:S.ink,"strong",24);
  glyph(action,"back",321,19,20,S.ink);
  if(index>0){const prev=outline(p,"Previous activity",18,374,46,46,null,"back");addInteraction(prev,dayActivities[index-1].frame,"ON_CLICK","SLIDE_FROM_LEFT");}
  if(index<2){const next=outline(p,"Next activity",326,374,46,46,null,"back");next.children.at(-1).flipX=true;addInteraction(next,dayActivities[index+1].frame,"ON_CLICK","SLIDE_FROM_RIGHT");}
  for(const [i,x] of dayActivities.entries()){
   const jump=area(p,"Show "+x.title.replace("\n"," "),144+i*26,378,25,40,null);
   box(jump,"Position",i===index?3:9,16,i===index?17:5,5,i===index?S.orange:S.faint,3);
   if(i!==index)addInteraction(jump,x.frame,"ON_CLICK",i>index?"SLIDE_FROM_RIGHT":"SLIDE_FROM_LEFT");
  }
  txt(p,(index+1)+" / 3",227,386,60,13,S.cream,"strong",18);
  if(!done) addInteraction(hero,dayActivities[(index+1)%3].frame,"DRAG",index<2?"SLIDE_FROM_RIGHT":"SLIDE_FROM_LEFT");
  nav(p,"today");
  return p;
 }
 function rgb(s){const h=s.slice(1);return {r:parseInt(h.slice(0,2),16)/255,g:parseInt(h.slice(2,4),16)/255,b:parseInt(h.slice(4),16)/255};}
 function figmaIcon(key,size,color){
  const paths={play:"M9 5l11 7-11 7z"};
  const n=box(nodes.get(screens.welcome),"Icon · "+key,0,0,size,size,null);n.type="VECTOR";
  n.markup='<svg><path d="'+paths[key]+'" stroke="'+color+'"/></svg>';n.remove();return n;
 }
 for(const [i,item] of dayActivities.entries()){activity(item,i);activity(item,i,true);}
 const firstChapter=chapterDefinitions[1][1];
 firstChapter.splice(1,0,"today-run","today-walk","today-gym-done","today-run-done","today-walk-done");

 const plannerData={
  gym:["Strength session","Local gym","5:30 pm"],run:["Evening run","Running track","6:40 pm"],walk:["Walk","Around the neighbourhood","7:15 pm"],home:["Home workout","At home","6:00 pm"]
 };
 const week=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"];
 const dayWeek=n=>(new Date(2025,4,n).getDay()+6)%7;
 function schedule(n) {
  const w=dayWeek(n),list=[];
  if([0,2,4].includes(w))list.push("gym");
  if([1,3].includes(w)||n===14)list.push("run");
  if([0,2,5].includes(w))list.push("walk");
  if(n===18)list.push("home");
  return list;
 }
 function miniRow(p,item,y){
  const [name,where,time]=plannerData[item];
  const a=area(p,name,0,y,346,52,item==="gym"?"session-pledged":item==="run"?"today-run":"session-personal");
  box(a,"Row separator",0,0,346,1,S.line);photo(a,item,0,6,39,39,8);
  txt(a,name,49,8,206,14,S.ink,"strong",18);
  txt(a,where,49,30,207,11,S.muted,"body",15);
  txt(a,time,247,17,98,13,S.ink,"strong",17,"RIGHT");
 }
 function agenda(p,view,selected){
  const top=view==="month"?548:322;
  const list=frame(p,"Scrollable scheduled activities",22,top,346,751-top,null,0);
  list.scrollDirection="VERTICAL";list.clipsContent=true;
  const allDays=view==="month"?Array.from({length:31},(_,i)=>i+1):[12,13,14,15,16,17,18];
  const dates=[selected,...allDays.filter(i=>i!==selected&&schedule(i).length)];
  let y=0;
  for(const [i,d] of dates.entries()){
   if(i===1){txt(list,view==="month"?"All planned this month":"Rest of this week",0,y+7,266,16,S.ink,"head",21);y+=37;}
   const set=schedule(d);
   txt(list,week[dayWeek(d)]+", May "+d,0,y+7,235,15,S.ink,"strong",20);
   txt(list,set.length+" planned",244,y+8,101,12,S.muted,"body",16,"RIGHT");y+=34;
   if(!set.length){txt(list,"Nothing scheduled.",0,y+3,335,13,S.muted,"body",18);y+=35;}
   for(const item of set){miniRow(list,item,y);y+=52;}
  }
 }
 function planner(key,mode,selected=14){
  const isMonth=mode==="month";const p=phone(key,(isMonth?"Month planner · May 2025":"Weekly planner · May 12–18")+(selected===14?"":" · Day "+selected),0,0);
  sys(p);label(p,isMonth?"MAY 2025":"WEEK OF MAY 12",22,59,248);txt(p,"Your schedule",21,87,348,42,S.ink,"head",45,"LEFT",-1.8);
  const segment=frame(p,"Planner period",22,155,346,55,S.ash,17);
  cta(segment,"Week",4,4,168,isMonth?"plan":null,isMonth?"quiet":"dark",47);
  cta(segment,"Month",174,4,168,isMonth?null:"plan-month",isMonth?"dark":"quiet",47);
  if(!isMonth){
   for(let i=0;i<7;i++){
    const d=i+12, count=schedule(d).length, b=area(p,"May "+d+" · "+count+" activities",22+i*50,229,46,60,d===selected?null:d===14?"plan":"week-"+d);
    box(b,"Day surface",0,0,46,60,d===selected?S.tint:S.white,10,d===selected?S.orangeDark:S.line);
    txt(b,week[i],0,5,46,10,S.muted,"strong",14,"CENTER");
    txt(b,String(d),0,21,46,16,S.ink,"head",20,"CENTER");
    txt(b,String(count),0,42,46,11,S.muted,"body",14,"CENTER");
   }
  }else{
   const offset=3;
   week.forEach((w,i)=>txt(p,w[0],22+i*50,233,46,11,S.muted,"strong",15,"CENTER"));
   for(let d=1;d<=31;d++){
    const index=offset+d-1,count=schedule(d).length, b=area(p,"May "+d+" · "+count+" planned",22+(index%7)*50,257+Math.floor(index/7)*45,46,40,d===selected?null:d===14?"plan-month":d===16?"month-day":"month-"+d);
    box(b,"Scheduled day",0,0,46,40,count?S.tint:S.ash,9,d===selected?S.ink:null);
    txt(b,String(d),1,5,44,13,S.ink,"strong",17,"CENTER");if(count)box(b,"Activity marker",21,27,4,4,S.orangeDark,2);
   }
  }
  agenda(p,mode,selected);nav(p,"plan");return p;
 }
 planner("plan","week");planner("plan-month","month");planner("month-day","month",16);
 chapterDefinitions[2][1].splice(2,0,"month-day");
 const dateVariants=[];
 for(let d=12;d<=18;d++)if(d!==14){planner("week-"+d,"week",d);dateVariants.push("week-"+d);}
 for(let d=1;d<=31;d++)if(d!==14&&d!==16){planner("month-"+d,"month",d);dateVariants.push("month-"+d);}

 const completionCounts=[1,1,2,0,1,2,1,0,2,4,0,1,2,1];
 const keep=new Set([3,5,7,9,14]);
 function consistency(key,pledged,selected=14){
  const p=phone(key,pledged?"Consistency · Pledged":"Consistency · All activity",0,0);
  sys(p);label(p,"MAY 2025",22,60,210);
  txt(p,pledged?"05":"18",20,96,340,105,S.ink,"head",108,"LEFT",-7);
  txt(p,pledged?"pledged sessions kept":"sessions completed",23,217,347,25,S.ink,"head",30,"LEFT",-.7);
  const choices=frame(p,"Activity filter",22,273,346,55,S.ash,17);cta(choices,"All activity",4,4,168,pledged?"progress":null,pledged?"quiet":"dark",47);
  cta(choices,"Pledged",174,4,168,pledged?null:"pledged-progress",pledged?"dark":"quiet",47);
  const shades=[S.ash,S.tint,"#F5AD85","#E77542",S.orangeDark];week.forEach((w,i)=>txt(p,w[0],21+i*50,351,46,11,S.muted,"strong",15,"CENTER"));
  for(let d=1;d<=31;d++){
    const i=d+2, x=21+i%7*50,y=374+Math.floor(i/7)*42,count=completionCounts[d-1]??0;
    const level=pledged?(keep.has(d)?4:0):Math.min(count,4);
    const z=area(p,"May "+d+(d>14?" · future":" · "+(pledged?(keep.has(d)?1:0):count)+" kept"),x,y,46,39,d>14?null:(pledged?"pledged-day-":"all-day-")+d);
    box(z,d>14?"Future date":"Consistency level "+level,0,0,46,38,d>14?S.paper:shades[level],9,d===selected?S.ink:d>14?S.line:null);
    txt(z,String(d),0,9,46,13,level===4?S.white:S.ink,"strong",18,"CENTER");
  }
  if(!pledged){
   txt(p,"0",239,643,19,11,S.muted,"strong",15,"CENTER");
   shades.forEach((c,i)=>box(p,"Level "+i,259+i*17,645,12,12,c,3));txt(p,"4+",346,643,23,11,S.muted,"strong",15,"CENTER");
  }else{box(p,"Pledged marker",232,646,10,10,S.orangeDark,3);txt(p,"Pledged completion",250,641,122,11,S.muted,"body",16);}
  const summary=area(p,"Open activity detail for May "+selected,21,674,348,65,(pledged?"pledged-day-":"all-day-")+selected);box(summary,"Selected day surface",0,0,348,65,S.white,14,S.line);
  txt(summary,"Wed, May 14",12,10,316,16,S.ink,"strong",20);txt(summary,pledged?"1 of 1 pledged sessions kept":"1 completed session",12,35,322,13,S.muted,"body",17);nav(p,"progress");
  return p;
 }
 consistency("progress",false);consistency("pledged-progress",true);
 const graphVariants=[];
 for(const pledged of [false,true])for(let d=1;d<=14;d++){
   const key=(pledged?"pledged-day-":"all-day-")+d;
   const count=pledged?Number(keep.has(d)):completionCounts[d-1];
   const p=phone(key,(pledged?"Pledged":"All activity")+" · May "+d,0,0);
   sys(p,pledged?"pledged-progress":"progress");
   txt(p,week[dayWeek(d)]+", May "+d,22,113,346,42,S.ink,"head",46,"LEFT",-1.4);
   txt(p,pledged?"Pledged activity":"All activity",23,172,346,15,S.muted,"body",21);
   txt(p,String(count),20,236,340,93,S.ink,"head",97,"LEFT",-3);
   txt(p,pledged?"Pledged sessions kept":"Sessions completed",23,332,345,25,S.ink,"head",30);
   row(p,"See planned activities","Open this date in the monthly planner",442,d===14?"plan-month":d===16?"month-day":"month-"+d);
   cta(p,"Back to consistency",22,690,346,pledged?"pledged-progress":"progress");nav(p,"progress");
   graphVariants.push(key);
 }

 const index=phone("review-index","Review index",0,0,true);sys(index,null,true);
 txt(index,"gritfit.",22,56,322,33,S.cream,"head",39,"LEFT",-1.5);
 txt(index,"Review the\nfull journey.",21,115,350,54,S.cream,"head",53,"LEFT",-2.6);
 const mainSections=[["Start or tell us your week","welcome"],["Swipe activity cards","today"],["Weekly and monthly planner","plan"],["Friend agreement","pledge-start"],["Bumi and recovery","coach"],["Bklit consistency","progress"],["Settings and closure","you"],["Photo directions","gallery-1"]];
 mainSections.forEach(([caption,key],i)=>{
   const l=area(index,caption,22,259+i*60,346,51,key);box(l,"Review route",0,0,346,51,S.midDark,13);txt(l,caption,13,12,302,16,S.cream,"strong",23);glyph(l,"back",314,15,20,S.cream);l.children.at(-1).flipX=true;
 });
 const quickClose=area(index,"Open closure",22,747,346,47,"closure");box(quickClose,"Closure route",0,0,346,47,S.orange,14);txt(quickClose,"Review closure",4,13,338,15,S.ink,"strong",21,"CENTER");
 require("./iteration-018-design-states.cjs")(review,addInteraction,photo);
 chapterDefinitions.push(["Planner date selections",dateVariants],["Consistency date details",graphVariants]);
 for(const [source,to]of links)if(!linksByNode.has(source))linksByNode.set(source,to);
 for (const [source,to] of linksByNode) {
   const raw=nodes.get(source);let parent=raw;
   while(parent?.parent&&parent.parent.type!=="PAGE")parent=parent.parent;
   if(parent?.id===screens.flexible&&to==="today")linksByNode.set(source,"today-flex");
   if(parent?.id===screens.appearance&&to==="you"&&raw?.name==="Save preferences")linksByNode.set(source,"dark-ready");
 }
 await encodeReview(review,chapterDefinitions,customInteractions,linksByNode);
}

async function encodeReview(review,chapters,custom,links) {
 const {nodes,screens,S}=review, doc=fig.createEmptyFigDoc();
 const canvas=doc.message.nodeChanges.find(n=>n.type==="CANVAS"&&!n.internalOnly);
 if(!canvas)throw Error("Missing editable design canvas");
 const indexes=["review-index",...chapters.flatMap(c=>c[1])];
 const unique=[...new Set(indexes)];if(unique.length!==indexes.length)throw Error("Duplicate review route");
 for(const key of unique)if(!nodes.has(screens[key]))throw Error("Missing screen: "+key);
 canvas.name="Gritfit · Signup to closure";
 canvas.backgroundColor={r:.923,g:.923,b:.91,a:1};
 canvas.prototypeDevice={type:"NONE"};
 canvas.prototypeBackgroundColor={r:.075,g:.075,b:.075,a:1};
 doc.meta={...doc.meta,file_name:"Gritfit — 018 Full flow review",version:0};
 const images=new Map(), artCache=new Map();
 const imagesPaths={
   original:"docs/planning/assets/iteration-016/activity-photos.png",
   editorial:"docs/planning/assets/iteration-017/editorial-activity-photos.png",
   bumi:"web/assets/coach-bumi.png",
 };
 for(const [key,name] of Object.entries(imagesPaths)){
   const bytes=fs.readFileSync(name);
   if(bytes.readUInt32BE(12)!==0x49484452)throw Error("Expected original PNG asset "+name);
   // The file format uses a content identifier for deduplication.
   const digest=createHash("sha1").update(bytes).digest();
   images.set(digest.toString("hex"),bytes);
   artCache.set(key,{hash:Uint8Array.from(digest),width:bytes.readUInt32BE(16),height:bytes.readUInt32BE(20)});
 }
 const guidByModel=new Map(), outputByModel=new Map();
 let id=100;
 const next=()=>({sessionID:1,localID:id++});
 const posString=i=>"a"+Array.from({length:5},(_,n)=>String.fromCharCode(97+Math.floor(i/26**(4-n))%26)).join("");
 const transform=(x=0,y=0)=>({m00:1,m01:0,m02:x,m10:0,m11:1,m12:y});
 const matrix=ab=>({m00:ab[0][0],m01:ab[0][1],m02:ab[0][2],m10:ab[1][0],m11:ab[1][1],m12:ab[1][2]});
 const selectionSwatches={panel:"#F9F9F9",surface:"#333333",support:"#646464",soft:"#A7A7A7",orange:"#E85002",ink:"#000000"};
 const count={text:0,frames:0,vectors:0,photos:0,destinations:0,drag:0,scrollFrames:0};
 const edited=Object.assign({},Object.fromEntries(unique.map(key=>[key,nodes.get(screens[key])])));
 function art(n) {
   if(n.fills?.[0]?.imageHash==="bumi")return artCache.get("bumi");
   for(let e=n;e;e=e.parent)if(e.forceArt)return artCache.get(e.forceArt);
   for(let e=n;e;e=e.parent)if([screens.welcome,screens.returning,screens.pick,screens["today-first"],screens["dark-ready"]].includes(e.id))return artCache.get("editorial");
   return artCache.get("original");
 }
 function paint(p,n){
   if(p.type==="SOLID")return{type:"SOLID",color:{...p.color,a:1},opacity:p.opacity??1,visible:true,blendMode:"NORMAL"};
   if(p.type==="GRADIENT_LINEAR")return{type:"GRADIENT_LINEAR",opacity:1,visible:true,blendMode:"NORMAL",transform:matrix(p.gradientTransform),stops:p.gradientStops};
   if(p.type==="IMAGE"){
     const a=art(n);count.photos++;
     return{type:"IMAGE",visible:true,opacity:1,blendMode:"NORMAL",image:{hash:a.hash},originalImageWidth:a.width,originalImageHeight:a.height,imageShouldColorManage:true,imageScaleMode:"STRETCH",transform:matrix(p.imageTransform)};
   }
   throw Error("Unsupported paint "+p.type);
 }
 function wrapCount(value,width,fontSize,weight){
  const avg=fontSize*(weight==="Regular"?.52:.55);
  return value.split("\n").reduce((acc,L)=>acc+Math.max(1,Math.ceil(L.length*avg/Math.max(width,1))),0);
 }
 function applyText(o,n){
   const size=n.fontSize??16, body=n.fontName?.family==="Inter";
   const style=body?(n.fontName.style==="Regular"?"Regular":"Semi Bold"):"Semi Bold";
   const face={family:"Inter",style,postscript:style==="Regular"?"Inter-Regular":"Inter-SemiBold"};
   const leading=n.lineHeight?.value??Math.round(size*1.2);
   const chars=n.characters??"";
   const height=Math.max(leading,wrapCount(chars,n.width,size,style)*leading);
   const letter=Math.max(body?-size*.015:-size*.046,n.letterSpacing?.value??0);
   Object.assign(o,{fontSize:size,fontName:face,letterSpacing:{value:letter,units:"PIXELS"},
    lineHeight:{value:leading,units:"PIXELS"},textAlignHorizontal:n.textAlignHorizontal||"LEFT",textAlignVertical:"TOP",
    textAutoResize:"HEIGHT",textData:{characters:chars,layoutVersion:1,
      fontMetaData:[{key:face,fontLineHeight:leading/size,fontStyle:"NORMAL",fontWeight:style==="Regular"?400:600}]},
    size:{x:n.width,y:height}});
   count.text++;
 }
 function applyVector(o,n){
   const a=n.markup?.match(/<path d="([^"]+)"/),m=n.markup?.match(/stroke="(#[0-9a-fA-F]+)"/);
   if(!a||!m)throw Error("Vector icon is missing its path or color: "+n.name);
      const bezierPaths={
     "M5 20c0-4 3-6 7-6s7 2 7 6M12 5a3 3 0 1 0 0 6 3 3 0 1 0 0-6":"M5 20c0-4 3-6 7-6s7 2 7 6M12 5C10.343 5 9 6.343 9 8s1.343 3 3 3 3-1.343 3-3-1.343-3-3-3Z",
     "M9 6a3 3 0 1 1 6 0v6a3 3 0 1 1-6 0zm-3 6a6 6 0 1 0 12 0m-6 6v3m-3 0h6":"M9 6C9 4.343 10.343 3 12 3s3 1.343 3 3v6c0 1.657-1.343 3-3 3s-3-1.343-3-3ZM6 12c0 3.314 2.686 6 6 6s6-2.686 6-6m-6 6v3m-3 0h6"
   };
   const paths=[fig.parseSVGPathData(bezierPaths[a[1]]??a[1])];
   if(!doc.message.blobs)doc.message.blobs=[];
   const blob=doc.message.blobs.length;
   doc.message.blobs.push({bytes:fig.encodeVectorNetworkBlob(paths,{emitRegions:false})});
   o.vectorData={vectorNetworkBlob:blob,normalizedSize:{x:24,y:24}};
   o.fillPaints=[];o.strokeWeight=1.8*(n.width/24);o.strokeAlign="CENTER";o.strokeCap="ROUND";o.strokeJoin="ROUND";
   o.strokePaints=[fig.makeSolidPaint(m[1])];
   if(n.flipX){o.transform.m00=-1;o.transform.m02+=n.width;}
   count.vectors++;
 }
 function make(n,parent,i,x=n.x,y=n.y){
  const guid=next(), current={guid,phase:"CREATED",type:n.type==="RECTANGLE"?"ROUNDED_RECTANGLE":n.type,name:n.name,visible:true,opacity:1,
    parentIndex:{guid:parent,position:posString(i)},size:{x:n.width,y:n.height},transform:transform(x,y),
    fillPaints:(n.fills||[]).map(p=>paint(p,n)),strokeWeight:n.strokeWeight||0,strokeAlign:"INSIDE",strokeJoin:"ROUND"};
  if(n.type==="FRAME"){current.frameMaskDisabled=!n.clipsContent;count.frames++;}
  if(n.strokes?.length)current.strokePaints=n.strokes.map(s=>paint(s,n));
  if(n.cornerRadius>0){current.cornerRadius=Math.min(n.cornerRadius+2,n.height/2,n.width/2);current.cornerSmoothing=.62;}
  if(n.scrollDirection){current.scrollDirection=n.scrollDirection;current.frameMaskDisabled=false;count.scrollFrames++;}
  if(n.backdrop)current.effects=[{type:"BACKGROUND_BLUR",radius:n.backdrop,visible:true,blendMode:"NORMAL"}];
  if(n.layerBlur)current.effects=[{type:"FOREGROUND_BLUR",radius:n.layerBlur,visible:true,blendMode:"NORMAL"}];
  if(n.type==="TEXT")applyText(current,n);
  if(n.type==="VECTOR")applyVector(current,n);
  guidByModel.set(n.id,guid);outputByModel.set(n.id,current);
  doc.message.nodeChanges.push(current);
  for(const [j,child] of n.children.entries())make(child,guid,j);
  return current;
 }
 let cursor=0, rootIndex=0;
 const reviewIndex=make(edited["review-index"],canvas.guid,rootIndex++,0,0);
 reviewIndex.prototypeStartingPoint={name:"Review index",description:"Jump into the editable Android journey",position:"a"};
 const palette=make({id:"palette-scope",type:"FRAME",name:"Approved palette and type",width:1790,height:385,x:0,y:0,clipsContent:true,fills:[{type:"SOLID",color:{r:1,g:1,b:1}}],cornerRadius:27,children:[]},canvas.guid,rootIndex++,435,0);
 function rightText(parent,name,txt,x,y,w,size,color,subindex){
   return make({id:"label:"+parent.localID+":"+subindex,type:"TEXT",name,width:w,height:size*1.3,x,y,characters:txt,fontSize:size,fontName:{family:"Geist",style:"Bold"},lineHeight:{value:Math.round(size*1.18)},letterSpacing:{value:-size*.036},fills:[{type:"SOLID",color}],children:[]},parent,subindex);
 }
 function asColor(hex){return fig.hexToFigColor(hex);}
 rightText(palette.guid,"Design reference","Gritfit · Approved palette and Inter",30,23,1670,51,asColor(S.ink),0);
 rightText(palette.guid,"Typography","Medium-bold display type, quieter support text, high-contrast controls.",32,100,1640,20,asColor(S.muted),1);
 for(const [i,[role,value]] of Object.entries(selectionSwatches).entries()){
   const x=32+i*286;
   make({id:"swatch:"+role,type:"RECTANGLE",name:role,width:262,height:103,x,y:170,cornerRadius:17,fills:[{type:"SOLID",color:asColor(value)}],children:[]},palette.guid,2+i*3);
   rightText(palette.guid,"Color role",role,x,289,245,18,asColor(S.ink),3+i*3);
   rightText(palette.guid,"Exact hex",value,x,320,245,16,asColor(S.muted),4+i*3);
 }
 cursor=1010;
 for(const [chapterNumber,[name,keys]] of chapters.entries()){
   const label={id:"chapter:"+chapterNumber,type:"TEXT",name,width:2400,height:69,x:0,y:cursor,
     characters:String(chapterNumber+1).padStart(2,"0")+"   "+name,fontSize:57,fontName:{family:"Geist",style:"Bold"},lineHeight:{value:65},letterSpacing:{value:-2},fills:[{type:"SOLID",color:asColor(S.ink)}],children:[]};
   make(label,canvas.guid,rootIndex++);
   for(const [i,key] of keys.entries()){
     const n=edited[key];const o=make(n,canvas.guid,rootIndex++,i%6*433,cursor+90+Math.floor(i/6)*891);
     if(key==="welcome")o.prototypeStartingPoint={name:"First launch through closure",description:"Start with a local profile, plan a week and review the remaining branches",position:"b"};
   }
   cursor+=Math.ceil(keys.length/6)*891+142;
 }
 canvas.prototypeStartNodeID=guidByModel.get(screens["review-index"]);
 const validInteractions=new Map();
 for(const [source,to] of links)if(!validInteractions.has(source))validInteractions.set(source,{to,trigger:"ON_CLICK"});
 for(const [source,to] of custom)validInteractions.set(source,to);
 const active=new Map(), routeByGuid=new Map(unique.map(k=>[screens[k],k]));
 for(const [source,spec] of validInteractions){
   const start=outputByModel.get(source),dest=guidByModel.get(screens[spec.to]);
   if(!start||!dest)continue;
   let parent=nodes.get(source);
  while(parent?.parent&&parent.parent.type!=="PAGE")parent=parent.parent;
   const owner=routeByGuid.get(parent?.id);if(!owner||owner===spec.to)continue;
   let arr=active.get(owner);if(!arr){arr=[];active.set(owner,arr);}arr.push(spec.to);
   const slide=spec.slide??"DISSOLVE";
   const desc={id:next(),event:{interactionType:spec.trigger},actions:[{connectionType:"INTERNAL_NODE",navigationType:"NAVIGATE",transitionNodeID:dest,transitionType:slide,transitionDuration:slide==="DISSOLVE"?.18:.28,easingType:"OUT_CUBIC"}],stateManagementVersion:1};
   start.prototypeInteractions=[desc];
   // Retain the corresponding legacy action fields for older Figma imports.
   start.transitionNodeID=dest;start.connectionType="INTERNAL_NODE";start.interactionType=spec.trigger;start.transitionType=slide;start.transitionDuration=slide==="DISSOLVE"?.18:.28;
   count.destinations++;if(spec.trigger==="DRAG")count.drag++;
 }
 const reachable=new Set(["review-index"]), fifo=["review-index"];
 while(fifo.length)for(const k of active.get(fifo.shift())??[])if(!reachable.has(k)){reachable.add(k);fifo.push(k);}
 // Review navigation includes the important entry and closure routes. Alternate states also remain visible on the canvas.
 for(const key of ["welcome","profile","confirm","describe","describe-clarify","plan-saved-am-month","plan-saved-pm-month","today","today-run","today-walk","plan","plan-month","month-day","week-13","month-23","progress","pledged-progress","all-day-14","pledged-day-14","coach","transcript","coach-speaking","closure","delete-final"])if(!reachable.has(key))throw Error("Required flow is unreachable: "+key);
 for(const key of ["camera-start","camera-end"]){
   const containsPhoto=n=>n.fills?.some(p=>p.type==="IMAGE")||n.children.some(containsPhoto);
   if(containsPhoto(edited[key]))throw Error("Camera screen contains decorative imagery: "+key);
 }
 const parts=fig.encodeFigParts(doc);
 const canvasFig=fig.assembleCanvasFig({...parts,messageCompressed:zstdCompressSync(parts.messageRaw)});
 const bytes=fig.createFigZip({canvasFig,meta:doc.meta,images,thumbnail:doc.thumbnail});
 const checked=await fig.parseFig(bytes);
 const checkedNames=new Set(checked.nodes.filter(n=>n.type==="FRAME"&&n.parentIndex?.guid?.localID===canvas.guid.localID&&n.parentIndex?.guid?.sessionID===canvas.guid.sessionID).map(n=>n.name));
 if(!checkedNames.has("Review index")||!checkedNames.has("Month planner · May 2025")||checked.images.size!==3)throw Error("Encoded review lost basic structure");
 const checkedInteractions=checked.nodes.flatMap(n=>n.prototypeInteractions??[]);
 if(checkedInteractions.length!==count.destinations||!checkedInteractions.some(i=>i.event?.interactionType==="DRAG"))throw Error("Encoded review lost prototype links");
 const byGuid=new Set(checked.nodes.map(fig.nodeId));
 for(const i of checkedInteractions){
   const g=i.actions?.[0]?.transitionNodeID;if(!byGuid.has(g?.sessionID+":"+g?.localID))throw Error("Broken decoded destination");
 }
 if(!checked.nodes.some(n=>n.type==="TEXT"&&n.fontName?.family==="Inter"&&n.textData?.characters?.includes("Make it\nweekly")))throw Error("Missing editable Inter setup text");
 fs.writeFileSync(out,bytes);
 const result={out,bytes:bytes.length,phoneScreens:unique.length-1,editableText:count.text,editableVectorIcons:count.vectors,photoFills:count.photos,prototypeLinks:count.destinations,dragLinks:count.drag,scrollingAgendaFrames:count.scrollFrames,assetFiles:images.size,primaryPathChecks:"passed",reachableFromIndex:reachable.size};
 console.log(JSON.stringify(result,null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
