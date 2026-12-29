import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// Original procedural 3D audition. No sprite substitution, microphone or speech synthesis.
const host=document.getElementById('coach-stage');
const scene=new THREE.Scene();
const camera=new THREE.PerspectiveCamera(31,1,.1,50);
camera.position.set(3.5,2.85,7.5); camera.lookAt(0,1.55,0);
const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'low-power'});
renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));
renderer.shadowMap.enabled=true; renderer.shadowMap.type=THREE.PCFSoftShadowMap;
renderer.outputColorSpace=THREE.SRGBColorSpace; renderer.toneMapping=THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.18;
host.appendChild(renderer.domElement);
renderer.domElement.setAttribute('aria-label','Bumi, an original articulated capybara coach');
renderer.domElement.setAttribute('role','img');
scene.add(new THREE.HemisphereLight(0xfff6e9,0x9ba8af,2.5));
const key=new THREE.DirectionalLight(0xffedd8,2.7);key.position.set(-3,6,5);key.castShadow=true;
key.shadow.mapSize.set(1024,1024);key.shadow.camera.left=-3;key.shadow.camera.right=3;key.shadow.camera.top=5;key.shadow.camera.bottom=-1;
key.shadow.normalBias=.025;key.shadow.bias=-.0002;key.shadow.radius=5;scene.add(key);
const rim=new THREE.DirectionalLight(0xffffff,2.1);rim.position.set(3,4,-3);scene.add(rim);
const fill=new THREE.DirectionalLight(0xffd9bd,.55);fill.position.set(4,2,5);scene.add(fill);

// Fine, seeded surface variation catches light without requiring a bitmap asset.
let seed=281;const noise=new Uint8Array(128*128);for(let i=0;i<noise.length;i++){seed=(seed*1664525+1013904223)>>>0;noise[i]=110+(seed%65)}
const grain=new THREE.DataTexture(noise,128,128,THREE.RedFormat);grain.wrapS=grain.wrapT=THREE.RepeatWrapping;grain.repeat.set(6,6);grain.needsUpdate=true;
const material=(color,roughness=.8,extra={})=>new THREE.MeshStandardMaterial({color,roughness,...extra});
const fur=material('#bf8855',.9,{bumpMap:grain,bumpScale:.022});
const faceFur=material('#c89561',.92,{bumpMap:grain,bumpScale:.015});
const muzzleMat=material('#966540',.96,{bumpMap:grain,bumpScale:.014});
const footMat=material('#936342',.92);const innerEar=material('#986347',.95);
const orange=material('#dd662d',.85,{bumpMap:grain,bumpScale:.012});
const towelMat=material('#fff2d7',1,{bumpMap:grain,bumpScale:.025});
const eyeMat=material('#241a14',.12); const dark=material('#35231d',.96);
const tongueMat=material('#bd6b65',.75);const white=material('#fff9e9',.45);
const ball=new THREE.SphereGeometry(1,32,24);
function ellipsoid(parent,mat,pos,size){const o=new THREE.Mesh(ball,mat);o.position.set(...pos);o.scale.set(...size);o.castShadow=true;o.receiveShadow=true;parent.add(o);return o}
function rounded(parent,mat,pos,size,r=.25){const o=new THREE.Mesh(new RoundedBoxGeometry(...size,5,r),mat);o.position.set(...pos);o.castShadow=true;o.receiveShadow=true;parent.add(o);return o}
const bodyRoot=new THREE.Group();scene.add(bodyRoot);bodyRoot.rotation.y=-.06;
const hips=new THREE.Group();bodyRoot.add(hips);
const torso=new THREE.Group();bodyRoot.add(torso);
const belly=ellipsoid(torso,fur,[0,1.32,0],[.78,1,.57]);
ellipsoid(torso,faceFur,[0,1.12,.47],[.5,.66,.16]);
for(const x of [-.38,.38]){
  ellipsoid(hips,fur,[x,.37,.04],[.27,.43,.28]);
  ellipsoid(hips,footMat,[x,.16,.19],[.3,.17,.42]);
  for(let k=-1;k<=1;k++)ellipsoid(hips,footMat,[x+k*.11,.14,.52],[.067,.085,.13]);
}
const neck=new THREE.Group();neck.position.set(0,2.2,.07);torso.add(neck);
const head=new THREE.Group();neck.add(head);
rounded(head,faceFur,[0,.26,.1],[1.44,1.22,1.25],.48);
// Long broad muzzle, small lateral eyes and round high ears retain capybara anatomy.
rounded(head,muzzleMat,[0,.07,.77],[1.0,.67,.8],.29);
ellipsoid(head,faceFur,[-.52,-.09,.52],[.22,.3,.3]);
ellipsoid(head,faceFur,[.52,-.09,.52],[.22,.3,.3]);
for(const x of [-.55,.55]){
 ellipsoid(head,fur,[x,.89,-.1],[.235,.275,.15]);
 ellipsoid(head,innerEar,[x,.9,.021],[.143,.18,.05]);
}
const eyeGroups=[];
for(const side of [-1,1]){
 const pivot=new THREE.Group();pivot.position.set(side*.515,.39,.668);head.add(pivot);eyeGroups.push(pivot);
 ellipsoid(pivot,eyeMat,[0,0,0],[.083,.116,.067]);
 ellipsoid(pivot,white,[-.02,.037,.058],[.024,.029,.012]);
 ellipsoid(pivot,white,[.024,-.035,.06],[.009,.012,.005]);
 const brow=ellipsoid(head,muzzleMat,[side*.52,.57,.64],[.11,.025,.026]);brow.rotation.z=side*-.12;
 ellipsoid(head,dark,[side*.225,.26,1.181],[.051,.026,.017]).rotation.z=side*.3;
 // Whisker freckles, not a human cheek smile.
 for(let k=0;k<3;k++)ellipsoid(head,muzzleMat,[side*(.48+k*.024),-.01-k*.075,.83-k*.03],[.025,.012,.008]);
}
const mouth=new THREE.Group();mouth.position.set(0,-.16,1.17);head.add(mouth);
const mouthInside=ellipsoid(mouth,dark,[0,0,0],[.18,.012,.033]);
const tongue=ellipsoid(mouth,tongueMat,[0,-.03,.025],[.1,.025,.012]);tongue.visible=false;
const jaw=ellipsoid(head,muzzleMat,[0,-.23,.96],[.29,.095,.17]);
const lipCurve=new THREE.CatmullRomCurve3([new THREE.Vector3(-.15,-.158,1.174),new THREE.Vector3(-.08,-.186,1.183),new THREE.Vector3(0,-.191,1.186),new THREE.Vector3(.08,-.186,1.183),new THREE.Vector3(.15,-.158,1.174)]);
const lip=new THREE.Mesh(new THREE.TubeGeometry(lipCurve,20,.009,5,false),dark);head.add(lip);
const headband=new THREE.Mesh(new THREE.TorusGeometry(.724,.079,12,80),orange);headband.rotation.x=Math.PI/2;headband.rotation.y=.08;headband.scale.set(1,.9,1);headband.position.set(0,.64,.11);head.add(headband);
// Cloth strips are continuous rounded geometry, hanging from the shoulders.
for(const side of [-1,1]){
 const towel=new THREE.Group();towel.position.set(side*.48,1.99,.32);towel.rotation.z=side*-.13;towel.rotation.x=.08;torso.add(towel);
 rounded(towel,towelMat,[0,-.38,.2],[.25,.91,.13],.06);
 rounded(towel,orange,[0,-.69,.273],[.25,.09,.025],.012);
 ellipsoid(torso,towelMat,[side*.47,2.03,.14],[.17,.14,.41]);
}
function arm(side){const shoulder=new THREE.Group();shoulder.position.set(side*.69,1.88,.01);torso.add(shoulder);
 ellipsoid(shoulder,fur,[0,-.24,0],[.23,.34,.24]);
 const elbow=new THREE.Group();elbow.position.set(0,-.48,0);shoulder.add(elbow);
 ellipsoid(elbow,fur,[0,-.15,.025],[.19,.27,.2]);
 const paw=ellipsoid(elbow,footMat,[0,-.34,.07],[.2,.22,.21]);
 for(let i=-1;i<=1;i++)ellipsoid(elbow,footMat,[i*.09,-.42,.21],[.061,.09,.069]);
 shoulder.rotation.z=side*.2;return {shoulder,elbow,paw,side};}
const leftArm=arm(-1),rightArm=arm(1);

const floor=new THREE.Mesh(new THREE.PlaneGeometry(30,30),new THREE.ShadowMaterial({opacity:.14}));floor.rotation.x=-Math.PI/2;floor.position.y=-.012;floor.receiveShadow=true;scene.add(floor);

let state='idle',stateStart=0,energy=0,speechEnergy=0,lastTime=performance.now(),elapsed=0,paused=false;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
window.setCoachState=function(next){const aliases={ready:'idle',responding:'thinking',processing:'thinking',transcribing:'thinking',greeting:'greet',celebration:'celebrate',stop:'idle',stopped:'idle',speech_done:'idle'};next=aliases[next]||next;if(!['idle','greet','listening','thinking','speaking','rest','celebrate'].includes(next))next='idle';state=next;stateStart=elapsed;if(state!=='speaking'){speechEnergy=0;energy=0}document.querySelectorAll('[data-coach-state]').forEach(b=>{const on=b.dataset.coachState===state;b.classList.toggle('selected',on);b.setAttribute('aria-pressed',on)});const label=document.getElementById('coach-state');if(label)label.textContent={idle:'Here with you',greet:'A little hello',listening:'Listening to you',thinking:'Thinking it through',speaking:'Speaking',rest:'Take the rest you need',celebrate:'You showed up'}[state];window.dispatchEvent(new CustomEvent('coach-state-change',{detail:{state}}));};
window.setSpeechEnergy=function(level){speechEnergy=Math.max(0,Math.min(1,Number(level)||0))};
window.setCoachMotionReduced=function(value){paused=!!value};
window.coachAudition={kind:'articulated-webgl',character:'bumi',states:['idle','greet','listening','thinking','speaking','rest','celebrate'],phonemeSync:false};
document.querySelectorAll('[data-coach-state]').forEach(b=>b.addEventListener('click',()=>window.setCoachState(b.dataset.coachState)));
const lerp=THREE.MathUtils.lerp;
function tick(now){requestAnimationFrame(tick);const dt=Math.min((now-lastTime)/1000,.05);lastTime=now;if(document.hidden)return;elapsed+=dt;const t=elapsed,age=t-stateStart,smooth=1-Math.exp(-dt*8),still=paused||reduced.matches;
 const breath=still?0:Math.sin(t*1.65)*.012;const rest=state==='rest';
 torso.scale.y=1+breath;torso.position.y=-breath*.42;
 const bounce=state==='celebrate'&&!still&&age<1.5?Math.max(0,Math.sin(age*7.5))*.065:0;bodyRoot.position.y=lerp(bodyRoot.position.y,bounce,smooth);
 head.rotation.x=lerp(head.rotation.x,rest?.1:state==='listening'?-.055:state==='thinking'?.025:Math.sin(t*.9)*.012,smooth);
 head.rotation.z=lerp(head.rotation.z,state==='listening'?-.085:state==='thinking'?.1:rest?.07:0,smooth);
 head.rotation.y=lerp(head.rotation.y,state==='thinking'?-.12:state==='listening'?.04:Math.sin(t*.55)*.025,smooth);
 const blinkPhase=t%4.7;let blink=rest?.16:blinkPhase>.07&&blinkPhase<.24?Math.max(.04,Math.abs(blinkPhase-.155)/.085):1;
 if(still&&!rest)blink=1;eyeGroups.forEach(e=>e.scale.y=lerp(e.scale.y,blink,1-Math.exp(-dt*27)));
 let wave=state==='greet'&&age<2.8&&!still,celebrate=state==='celebrate'&&age<1.7&&!still;
 rightArm.shoulder.rotation.z=lerp(rightArm.shoulder.rotation.z,wave?2.25+Math.sin(age*9)*.14:celebrate?1.8:.2,smooth);
 rightArm.elbow.rotation.z=lerp(rightArm.elbow.rotation.z,wave?.35+Math.sin(age*9)*.15:celebrate?.6:.17,smooth);
 rightArm.shoulder.rotation.x=lerp(rightArm.shoulder.rotation.x,wave?-.22:rest?.2:0,smooth);
 leftArm.shoulder.rotation.z=lerp(leftArm.shoulder.rotation.z,celebrate?-1.8:rest?-.06:-.2,smooth);
 leftArm.elbow.rotation.z=lerp(leftArm.elbow.rotation.z,celebrate?-.6:-.17,smooth);
 energy=lerp(energy,state==='speaking'?speechEnergy:0,1-Math.exp(-dt*19));
 mouthInside.scale.y=.012+energy*.105;mouthInside.scale.x=.18-energy*.035;mouthInside.visible=energy>.04;
 tongue.visible=energy>.14;tongue.position.y=-.015-energy*.036;
 jaw.position.y=-.23-energy*.058;lip.visible=energy<.08;
 if(state==='speaking'&&!still)head.rotation.x+=energy*.016;
 renderer.render(scene,camera);
}
function resize(){const w=host.clientWidth,h=host.clientHeight;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()}
new ResizeObserver(resize).observe(host);resize();requestAnimationFrame(tick);window.setCoachState('idle');
