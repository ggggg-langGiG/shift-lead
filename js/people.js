// Shift Lead: people (loads after game.js, before player.js). Justin, Dec 18 2026 (people batch: "too blocky").
//
// Every worker (the lead, the coworker, the helper) is a CONTROL RIG: plain groups in a fixed layout that the game code
// poses (player.js walking, crew.js smoke break and door), facing +z, feet at y 0, in metres:
//   root (position, turn) -> body (leans the whole figure at the feet) -> legL/legR (hip pivots) -> shinL/shinR (knees)
//                                                                   -> spine (bends at the waist) -> armL/armR (shoulders)
//                                                                      -> foreL/foreR (elbows) -> handL/handR (palm anchors)
//                                                                   -> head (neck pivot)
// Arms are posed by angle (walk swing) or reach for a point with armIK (two-bone IK: reach, carry, smoke, the door).
// Knees and elbows follow on their own (peopleTick) unless IK set them this frame.
//
// What you SEE is one of two things:
// 1. The built-in worker (always there): a smooth, normally proportioned figure in a t-shirt, hi-vis vest, jeans, work
//    boots and a hard hat (1.8 m with the hat).
// 2. A rigged human GLB, if one is in the models folder (see models/README.txt): it's scaled to GLB_H (2.25 m), its bones follow
//    the control rig (retarget), and its own idle / walk / run clips play under that (AnimationMixer), with the rig
//    taking over the arms, head and spine only where the game poses them (reach, carry, smoke, nods, bending to work).
//    A hard hat and a hi-vis vest in each worker's colours are fitted to it. If anything about the file doesn't work,
//    the built-in worker stays (and a warning goes to the browser console).
const PEOPLE=[];
const _pv=new T.Vector3(),_pv2=new T.Vector3(),_pq=new T.Quaternion(),_pq2=new T.Quaternion(),_pq3=new T.Quaternion(),_pm=new T.Matrix4(),_DN=new T.Vector3(0,-1,0);
// rig layout (metres): hip pivot height, leg spacing, thigh, shin (+ boot), waist, shoulder, arm and neck positions
const RIG={hip:.93,legX:.1,thigh:.44,shin:.49,ank:.07,waist:.95,shX:.19,shY:.47,L1:.29,L2:.26,hand:.07,neck:.58};

function personModel(c){
 const root=new T.Group(),body=new T.Group(),u=root.userData;root.add(body);u.body=body;
 u.dim={L1:RIG.L1,L2:RIG.L2,hand:RIG.hand};u.c=c;
 const sm=(col,o)=>mat(col,Object.assign({roughness:.85,metalness:0},o||{}));
 const shirt=sm(c.shirt||'#2c3e5c'),vest=sm(c.vest,{roughness:.6}),skin=sm(c.skin||'#e7b48d',{roughness:.7}),jeans=sm(c.pants||'#3d5c8c',{roughness:.9}),
  boot=sm('#4a3424',{roughness:.75}),sole=sm('#161616'),hat=mat(c.hat,{roughness:.35,metalness:.05}),strip=mat('#e8ecc0',{emissive:'#2a2c18',roughness:.4,metalness:.3}),
  belt=sm('#1c1a18');
 const ctl=[];
 const add=(p,geo,m,x,y,z)=>{const o=new T.Mesh(geo,m);o.position.set(x||0,y||0,z||0);o.castShadow=true;p.add(o);ctl.push(o);return o};
 const piv=(p,x,y,z)=>{const g=new T.Group();g.position.set(x,y,z);p.add(g);return g};
 // a limb hanging down from its pivot: rounded at both ends, r0 at the top, r1 at the bottom
 const limb=(p,r0,r1,len,m,y0)=>{y0=y0||0;add(p,new T.CylinderGeometry(r0,r1,len,14),m,0,y0-len/2,0);add(p,new T.SphereGeometry(r0,14,10),m,0,y0,0);add(p,new T.SphereGeometry(r1,14,10),m,0,y0-len,0)};
 // legs: jeans, then a work boot (leather upper, dark sole, toe out front)
 // the foot hangs from an ankle pivot RIG.ank above the sole (footL/footR): it follows the shin when walking, and stays
 // flat on a stair tread when legIK turns it (Dec 19 2026: without it the toe dug into the treads going down)
 for(const s of[-1,1]){const L=piv(body,s*RIG.legX,RIG.hip,0),K=piv(L,0,-RIG.thigh,0),A=piv(K,0,-(RIG.shin-RIG.ank),0),ay=RIG.shin-RIG.ank;
  limb(L,.085,.062,RIG.thigh,jeans);limb(K,.06,.05,.33,jeans);
  add(K,new T.CylinderGeometry(.06,.062,.13,14),boot,0,-.37,0);
  add(A,new T.BoxGeometry(.115,.08,.25),boot,0,ay-.44,.045);
  add(A,new T.SphereGeometry(.058,12,8,0,Math.PI*2,0,Math.PI/2),boot,0,ay-.48,.17).scale.set(1,1.1,.9);
  add(A,new T.BoxGeometry(.125,.025,.29),sole,0,ay-.4775,.05);
  u[s<0?'legL':'legR']=L;u[s<0?'shinL':'shinR']=K;u[s<0?'footL':'footR']=A}
 u.ank=RIG.ank;
 // hips (jeans) and belt
 add(body,new T.SphereGeometry(.17,18,12),jeans,0,RIG.waist-.02,0).scale.set(1,.7,.75);
 add(body,new T.CylinderGeometry(.172,.172,.05,20),belt,0,RIG.waist+.04,0).scale.set(1,1,.75);
 // the upper body bends at the waist
 const sp=piv(body,0,RIG.waist,0);u.spine=sp;
 const torso=new T.LatheGeometry([[.001,-.02],[.155,-.02],[.165,.08],[.172,.22],[.188,.36],[.182,.44],[.13,.51],[.06,.55],[.001,.56]].map(p=>new T.Vector2(p[0],p[1])),20);
 add(sp,torso,shirt).scale.set(1,1,.7);
 // hi-vis vest over the t-shirt (open over the shoulders), two reflective bands
 const vg=new T.LatheGeometry([[.168,.02],[.176,.12],[.183,.24],[.198,.36],[.192,.44],[.15,.5]].map(p=>new T.Vector2(p[0],p[1])),20);
 add(sp,vg,vest).scale.set(1,1,.72);vest.side=T.DoubleSide;
 for(const y of[.17,.3])add(sp,new T.CylinderGeometry(.182+y*.04,.18+y*.04,.035,20,1,true),strip,0,y,0).scale.set(1.01,1,.73);
 // neck and head (the head turns / nods at the neck)
 add(sp,new T.CylinderGeometry(.05,.055,.09,12),skin,0,.56,0);
 const hd=piv(sp,0,RIG.neck,0);u.head=hd;
 add(hd,new T.SphereGeometry(.105,20,16),skin,0,.12,.005).scale.set(.95,1.13,1.05);
 for(const s of[-1,1])add(hd,new T.SphereGeometry(.024,8,6),skin,s*.1,.115,-.005).scale.set(.5,1,.8);   // ears
 add(hd,new T.ConeGeometry(.018,.045,8),skin,0,.105,.115).rotation.x=Math.PI/2;                        // nose
 add(hd,new T.SphereGeometry(.1,16,8,0,Math.PI*2,0,Math.PI/2),sm('#4b3526'),0,.14,-.012).scale.set(1,.9,1.05); // hair under the hat
 // hard hat: a smooth dome, the brim a peak in front, short at the back (Justin, Dec 19 2026: the ridge box on top is gone)
 add(hd,new T.SphereGeometry(.128,20,12,0,Math.PI*2,0,Math.PI/2),hat,0,.17,0).scale.set(1,.88,1.1);
 add(hd,new T.CylinderGeometry(.142,.142,.014,24),hat,0,.172,.025).scale.set(1,1,1.22);
 // arms: short t-shirt sleeve, bare arm, elbow, forearm, hand (the palm anchor is where held things go)
 for(const s of[-1,1]){const A=piv(sp,s*RIG.shX,RIG.shY,0),F=piv(A,0,-RIG.L1,0),H=piv(F,0,-RIG.L2-RIG.hand,0);
  add(A,new T.SphereGeometry(.068,14,10),shirt,0,0,0);limb(A,.066,.058,.13,shirt);limb(A,.05,.044,RIG.L1,skin);
  limb(F,.043,.034,RIG.L2,skin);add(H,new T.SphereGeometry(.045,12,10),skin,0,.01,0).scale.set(.8,1.35,.55);
  u[s<0?'armL':'armR']=A;u[s<0?'foreL':'foreR']=F;u[s<0?'handL':'handR']=H}
 const held=new T.Mesh(new T.BoxGeometry(.6,.5,.4),mat('#c9a16a'));held.position.set(0,1.2,.45);held.visible=false;held.castShadow=true;body.add(held);u.held=held;
 u.ctl=ctl;u.rig=[body,u.spine,u.head,u.armL,u.armR,u.foreL,u.foreR,u.legL,u.legR,u.shinL,u.shinR,u.footL,u.footR];
 u.bend=0;u.ikL=0;u.ikR=0;u.spd=0;u.last=null;
 PEOPLE.push(root);return root}

// ---------- two-bone arm IK ----------
// Reach the palm of arm `side` (-1 left, 1 right) to world point tW, blended over the current pose by w (0..1). The
// elbow bends down, out and a little back, like a real arm.
function handIK(root,side,tW,w){w=Math.min(1,w);if(w<=0)return;
 const u=root.userData,arm=side<0?u.armL:u.armR,fore=side<0?u.foreL:u.foreR,d=u.dim;root.updateMatrixWorld(true);
 const t=arm.parent.worldToLocal(_pv.copy(tW)).sub(arm.position);let dist=t.length();const n=t.clone().divideScalar(dist||1);
 const L1=d.L1,L2=d.L2+d.hand,dmx=L1+L2-.003,SOFT=.07;dist=Math.max(dist,Math.abs(L1-L2)+.03);
 // soft reach: the arm straightens gradually as a target nears the end of its reach, instead of snapping straight the
 // frame it passes it (the elbow jumped at the punch clock's card rack, just out of reach, Justin Dec 19 2026)
 if(dist>dmx-SOFT)dist=dmx-SOFT*Math.exp(-(dist-(dmx-SOFT))/SOFT);
 // the elbow goes out on the arm's OWN side of the body: armL sits at +x on the loaded worker (its +x is his left), so
 // `side` pointed his elbows in across his chest and the upper arms twisted (Justin's cap-box carry, Dec 19 2026)
 const ss=Math.sign(arm.position.x)||side,pole=new T.Vector3(ss*.6,-1,-.12);pole.addScaledVector(n,-pole.dot(n));if(pole.lengthSq()<1e-6)pole.set(0,0,-1);pole.normalize();
 const a=(L1*L1+dist*dist-L2*L2)/(2*dist),h=Math.sqrt(Math.max(0,L1*L1-a*a));
 const E=n.clone().multiplyScalar(a).addScaledVector(pole,h),e1=E.clone().normalize(),e2=n.clone().multiplyScalar(dist).sub(E).normalize();
 // the forearm's side of the upper arm: away from the pole, in the bend plane. Taken from the pole, not the forearm, so
 // it stays put when the arm is nearly straight (the forearm's sideways part is then tiny and flipped about: the arm
 // twisted in one frame, Justin's punch-clock "glitch", Dec 19 2026)
 const z=pole.clone().addScaledVector(e1,-pole.dot(e1)).negate();if(z.lengthSq()<1e-6)z.set(0,0,1).addScaledVector(e1,-e1.z);z.normalize();
 const y=e1.clone().negate(),x=new T.Vector3().crossVectors(y,z);
 _pm.makeBasis(x,y,z);_pq.setFromRotationMatrix(_pm);
 const bend=Math.acos(Math.max(-1,Math.min(1,e1.dot(e2))));
 arm.quaternion.slerp(_pq,w);fore.rotation.set(fore.rotation.x*(1-w)-bend*w,0,0);
 if(side<0)u.ikL=Math.max(u.ikL,w);else u.ikR=Math.max(u.ikR,w)}
// ---------- two-bone leg IK (the crossover stairs, plant.js stairLegs) ----------
// Put the sole under the ankle of leg `side` (0 left, 1 right) fwd metres in front of the figure's feet point and h
// metres above it, the foot flat, blended by w over the leg's current (walk swing) pose. The knee bends forward like a
// real knee. Sets u.ikLeg so peopleTick leaves the knees and feet alone this frame.
function legIK(root,side,fwd,h,w){if(!(w>0))return;w=Math.min(1,w);
 const u=root.userData,L=side?u.legR:u.legL,K=side?u.shinR:u.shinL,F=side?u.footR:u.footL,H=u.ank||.07,L1=-K.position.y,L2=L.position.y-L1-H;
 const dy=h+H-(L.position.y+u.body.position.y),dz=fwd-L.position.z,cl=v=>Math.max(-1,Math.min(1,v));
 const d=Math.max(.15,Math.min(L1+L2-.002,Math.hypot(dy,dz)));
 const phi=Math.atan2(-dz,-dy),al=Math.acos(cl((L1*L1+d*d-L2*L2)/(2*L1*d))),ga=Math.acos(cl((L1*L1+L2*L2-d*d)/(2*L1*L2)));
 const a0=L.rotation.x,k0=.04+Math.max(0,a0)*1.15+Math.max(0,-a0)*.25; // what the knee would have done on its own
 L.rotation.x=a0+(phi-al-a0)*w;K.rotation.set(k0+(Math.PI-ga-k0)*w,0,0);
 F.rotation.set(-(L.rotation.x+K.rotation.x)*w,0,0); // flat on the tread (the body stays upright on the stairs)
 u.ikLeg=1}
// which arm (-1 armL, 1 armR) is on the +x (s>0) / -x side of the body: on the loaded worker armL is at +x
function armSide(root,s){const u=root.userData;return (u.armL.position.x>0)===(s>0)?-1:1}
// hold a box in front with both hands (the cap box): each hand flat on its own side of the box (the hand on the +x side
// is the arm at +x: on the loaded worker that's armL, which used to reach across to -x, arms crossed and twisted),
// elbows hanging down by the sides, forearms angled forward under it. Sized from the arms, so it fits the built-in
// figure and the 2.25 m worker; the box moves to sit between the hands.
const CARRY={half:.3,palm:.012,drop:1.2,reach:.84};
function carryPose(root){const u=root.userData,d=u.dim,sp=u.spine;root.updateMatrixWorld(true);
 const sh=u.body.worldToLocal(sp.localToWorld(_pv2.copy(u.armR.position))).clone(),sl=u.body.worldToLocal(sp.localToWorld(_pv2.copy(u.armL.position))).clone();
 const shY=(sh.y+sl.y)/2,shZ=(sh.z+sl.z)/2,shX=(Math.abs(sh.x)+Math.abs(sl.x))/2,x=CARRY.half+CARRY.palm;
 const dy=d.L1*CARRY.drop,rc=(d.L1+d.L2+d.hand)*CARRY.reach,y=shY-dy,z=shZ+Math.sqrt(Math.max(.01,rc*rc-dy*dy-(x-shX)*(x-shX)));
 u.held.position.set(0,y,z);
 for(const s of[-1,1])handIK(root,armSide(root,s),u.body.localToWorld(_pv2.set(s*x,y,z)).clone(),1)}

// ---------- every frame (render.js, before drawing) ----------
function peopleTick(dt){
 if(!GLB.tried){GLB.tried=true;glbStart()}
 if((typeof PAUSE!=="undefined"&&PAUSE.on)||MG.view)return; // paused / in a close-up: nobody is posed this frame, so leave them as they are
 for(const r of PEOPLE)if(r.visible||r===player)peoplePose(r,dt)}
// knees and elbows follow the legs and arms, the upper body leans into a run and bends to work, a GLB follows the rig
function peoplePose(r,dt){const u=r.userData;
 // speed over the ground (for the GLB's idle / walk / run and the run lean)
 r.getWorldPosition(_pv);if(u.last&&dt>0){const v=Math.hypot(_pv.x-u.last.x,_pv.z-u.last.z)/dt;u.spd+=(Math.min(12,v)-u.spd)*Math.min(1,dt*8)}else if(!u.last)u.last=new T.Vector3();u.last.copy(_pv);
 if(!u.ikLeg){u.body.position.y=0;u.footL.rotation.x=u.footR.rotation.x=0; // (on the stairs legIK set the knees, feet and hip drop already)
  for(const [L,K] of[[u.legL,u.shinL],[u.legR,u.shinR]])K.rotation.set(.04+Math.max(0,L.rotation.x)*1.15+Math.max(0,-L.rotation.x)*.25,0,0)}
 if(!(u.ikL>0))u.armL.rotation.z=-.07;if(!(u.ikR>0))u.armR.rotation.z=.07; // arms hang a touch out from the hips
 if(!(u.ikL>0))u.foreL.rotation.set(-(.12+Math.max(0,-u.armL.rotation.x)*.55),0,0);
 if(!(u.ikR>0))u.foreR.rotation.set(-(.12+Math.max(0,-u.armR.rotation.x)*.55),0,0);
 // (a loaded sprint clip leans on its own: no extra run lean then)
 const want=(u.bend||0)+(u.glb&&u.glb.A&&u.glb.A.run?0:Math.min(.16,Math.max(0,u.spd-2)*.03))+(u.spd<.3?Math.sin(tm*1.7+r.id)*.008:0);
 u.spine.rotation.x+=(want-u.spine.rotation.x)*Math.min(1,dt*8||1);
 if(u.glb){drvRest(u.glb);glbPose(r,dt);if(u.grips)jackHands(r,u.grips)}u.grips=null; // (hands on the pallet jack's grips: crew.js)
 u.bend=0;u.ikL=0;u.ikR=0;u.ikLeg=0;u.clip=null;u.clipT=undefined;u.run=undefined}
// a loaded model with this one-off clip (jump / smoke / push)?
const hasClip=(r,k)=>{const G=r.userData.glb;return !!(G&&G.mixer&&G.A[k])};

// ---------- the GLB worker (optional) ----------
// models/worker.glb.js holds the file as text (window.WORKER_GLB_B64), so it loads from a double-clicked index.html
// (Chrome won't let a file:// page read a .glb directly). Served over http (npx serve) models/worker.glb is read as is.
// models/anims.glb(.js) may hold extra animation clips for the same skeleton (WORKER_ANIMS_B64).
const GLB={tried:false,ok:false};
const GLB_H=2.25; // the loaded worker's height in metres (the built-in figure is 1.8)
function b64buf(s){const bin=atob(s),a=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)a[i]=bin.charCodeAt(i);return a.buffer}
function glbStart(){
 if(!T.GLTFLoader)return;
 const get=(b64,file)=>window[b64]?Promise.resolve(b64buf(window[b64])):/^https?:/.test(location.protocol)?fetch(file).then(r=>r.ok?r.arrayBuffer():null).catch(()=>null):Promise.resolve(null);
 // the crew (helper, coworker, pallet-jack driver) wear their own character, models/helper.glb.js (Justin, Dec 20 2026:
 // Helper Worker.fbx, same animations); the lead keeps worker.glb. No helper file: the crew use the lead's model too.
 Promise.all([get('WORKER_GLB_B64','models/worker.glb'),get('WORKER_ANIMS_B64','models/anims.glb'),get('HELPER_GLB_B64','models/helper.glb')]).then(([buf,abuf,hbuf])=>{
  if(!buf)return;
  const parse=b=>new Promise((ok,no)=>new T.GLTFLoader().parse(b.slice(0),'',ok,no));
  (abuf?parse(abuf):Promise.resolve(null)).catch(e=>{console.warn('Shift Lead: models/anims.glb did not load',e);return null}).then(ag=>{
   const extra=ag?ag.animations:[];
   PEOPLE.forEach(r=>{const crew=hbuf&&!(typeof player!=='undefined'&&r===player);(crew?parse(hbuf).catch(e=>{console.warn('Shift Lead: models/helper.glb did not load, the crew use the worker model',e);return parse(buf)}):parse(buf)).then(g=>{try{if(attachGLB(r,g.scene,[...g.animations,...extra]))GLB.ok=true}catch(e){console.warn('Shift Lead: worker model could not be fitted',e)}})
    .catch(e=>console.warn('Shift Lead: models/worker.glb did not load',e))})})})}
// bone names from any common rig (Mixamo "mixamorig:LeftArm", Unreal-style "upperarm_l", Blender "upper_arm.L"...)
function boneKey(name){let n=name.toLowerCase().replace(/^mixamorig\d*[:_]?/,'').replace(/^(def|org|bip\d*|armature)[-_ .:]?/,'');
 let side='';if(/left/.test(n)||/(^|[_.\s-])l($|[_.\s-])/.test(n))side='L';else if(/right/.test(n)||/(^|[_.\s-])r($|[_.\s-])/.test(n))side='R';
 const b=n.replace(/left|right/g,'').replace(/(^|[_.\s-])(l|r)(?=$|[_.\s-])/g,'$1').replace(/[_.\s:-]/g,'');
 const k=/^(arm|upperarm|uparm)$/.test(b)?'arm':/^(forearm|lowerarm)$/.test(b)?'fore':/^hand$/.test(b)?'hand':/^(upleg|upperleg|thigh)$/.test(b)?'leg':/^(leg|lowerleg|calf|shin)$/.test(b)?'shin':
  /^(foot|ankle)$/.test(b)?'foot':/^head$/.test(b)?'head':/^(spine0?[1-3]?|chest|upperchest)$/.test(b)?'spine:'+b:/^(hips|pelvis)$/.test(b)?'hips':null;
 if(!k)return null;if(['arm','fore','hand','leg','shin','foot'].includes(k))return side?k+side:null;return k}
const _bq=new T.Quaternion();
function attachGLB(r,sc,clips){const u=r.userData,B={},sp=[];
 sc.traverse(o=>{if(!o.isBone)return;const k=boneKey(o.name);if(!k)return;if(k.startsWith('spine:'))sp.push(o);else if(!B[k])B[k]=o});
 // the spine bone to bend: the middle one of the chain (Spine1 of Spine / Spine1 / Spine2)
 if(sp.length)B.spine=sp[Math.min(sp.length-1,1)];
 const need=['head','armL','armR','foreL','foreR','legL','legR','shinL','shinR'];const miss=need.filter(k=>!B[k]);
 if(miss.length){console.warn('Shift Lead: worker model is missing bones: '+miss.join(', '));return false}
 // scale to GLB_H (Justin, Dec 19 2026: 2.25 m; 1.76 looked too small), feet on the floor, centred
 const wrap=new T.Group();wrap.add(sc);
 // which way it faces: the toes point forward (a foot bone's child), else the face is in front of the head; turn it to +z
 wrap.updateMatrixWorld(true);{const wp=o=>o.getWorldPosition(new T.Vector3()),ft=B.footL||B.footR,toe=ft&&ft.children.find(o=>o.isBone);
  let fz=toe?wp(toe).z-wp(ft).z:0;if(Math.abs(fz)<1e-4){const hc=B.head.children.find(o=>o.isBone);fz=hc?wp(hc).z-wp(B.head).z:0}
  if(fz<-1e-4)wrap.rotation.y=Math.PI}
 if(window.WORKER_FACE)wrap.rotation.y+=+window.WORKER_FACE; // radians, if a model still faces the wrong way
 wrap.updateMatrixWorld(true);const box=new T.Box3().setFromObject(sc),h=box.max.y-box.min.y;if(!(h>.01))return false;
 const s=GLB_H/h;wrap.scale.setScalar(s);wrap.position.set(-(box.min.x+box.max.x)/2*s,-box.min.y*s,-(box.min.z+box.max.z)/2*s);
 sc.traverse(o=>{if(o.isMesh){o.castShadow=true;o.frustumCulled=false;if(o.material&&o.material.map)o.material.map.anisotropy=ANISO}});
 // put it in place with the rig at rest, and measure it
 const saved=u.rig.map(o=>o.quaternion.clone());u.rig.forEach(o=>o.quaternion.identity());
 const rp=r.position.clone(),rr=r.rotation.y;r.position.set(0,0,0);r.rotation.y=0;
 u.body.add(wrap);r.updateMatrixWorld(true);
 const bp=o=>u.body.worldToLocal(o.getWorldPosition(new T.Vector3()));
 // move the rig's pivots onto the model's joints, so reaching and holding line up with its real hands
 const sh=k=>u.spine.worldToLocal(B[k].getWorldPosition(new T.Vector3()));
 u.armL.position.copy(sh('armL'));u.armR.position.copy(sh('armR'));u.head.position.copy(sh('head'));
 const hipL=bp(B.legL),hipR=bp(B.legR);u.legL.position.copy(hipL);u.legR.position.copy(hipR);
 const dl=(a,b)=>bp(B[a]).distanceTo(bp(B[b]));
 u.dim.L1=(dl('armL','foreL')+dl('armR','foreR'))/2;u.dim.L2=B.handL?dl('foreL','handL'):u.dim.L1*.9;u.dim.hand=u.dim.L2*.3;
 u.foreL.position.y=u.foreR.position.y=-u.dim.L1;u.handL.position.y=u.handR.position.y=-u.dim.L2-u.dim.hand;
 u.shinL.position.y=-bp(B.legL).distanceTo(bp(B.shinL));u.shinR.position.y=-bp(B.legR).distanceTo(bp(B.shinR));
 if(B.footL)u.ank=Math.max(.03,Math.min(.15,bp(B.footL).y)); // ankle height over the floor (legIK on the stairs)
 r.updateMatrixWorld(true);
 // rest data: each bone's turn in body space, and the turn that lines its rest direction up with the rig's (limbs down)
 const bodyQ=u.body.getWorldQuaternion(new T.Quaternion()).invert();
 const pair=(c,bk,ck)=>{const b=B[bk];if(!b)return null;const rest=bodyQ.clone().multiply(b.getWorldQuaternion(new T.Quaternion()));let corr=new T.Quaternion();
  const ch=ck&&B[ck]||b.children.find(o=>o.isBone);if(c!==u.spine&&c!==u.head&&ch){const dir=bp(ch).sub(bp(b)).normalize();corr.setFromUnitVectors(dir,_DN)}
  return {c,b,rest,corr}};
 const P=[pair(u.spine,'spine'),pair(u.head,'head'),pair(u.armL,'armL','foreL'),pair(u.foreL,'foreL','handL'),pair(u.armR,'armR','foreR'),pair(u.foreR,'foreR','handR'),
  pair(u.legL,'legL','shinL'),pair(u.shinL,'shinL','footL'),pair(u.legR,'legR','shinR'),pair(u.shinR,'shinR','footR')].filter(Boolean);
 // hard hat and hi-vis vest in this worker's colours, fitted to the model
 glbGear(r,B,box,s,wrap);
 // the built-in figure goes; its pivots stay as the control rig
 u.ctl.forEach(o=>o.visible=false);
 // clips: idle / walk / run by name (or WORKER_CLIPS = {idle:'name', walk:'name', run:'name'}), in place
 let mixer=null;const A={};
 if(clips&&clips.length){mixer=new T.AnimationMixer(sc);const cfg=window.WORKER_CLIPS||{},bad=/(back|bwd|left|right|crouch|carry|sit|zombie|attack|gun|pistol|rifle|sword|punch|jump|die|death|hit|turn)/i;
  const find=(k,re)=>clips.find(c=>cfg[k]&&c.name===cfg[k])||clips.find(c=>re.test(c.name)&&!bad.test(c.name));
  const hipsName=B.hips&&B.hips.name;
  for(const [k,re] of[['idle',/idle/i],['walk',/walk/i],['run',/(jog|run|sprint)/i]]){const c0=find(k,re);if(!c0)continue;const c=c0.clone();
   c.tracks=c.tracks.filter(t=>!/\.scale$/.test(t.name)&&(!/\.position$/.test(t.name)||(hipsName&&t.name.startsWith(T.PropertyBinding.sanitizeNodeName(hipsName)+'.'))));
   c.tracks.forEach(t=>{if(/\.position$/.test(t.name)){const v=t.values,x0=v[0],z0=v[2];for(let i=0;i<v.length;i+=3){v[i]=x0;v[i+2]=z0}}}); // no drifting off: the hips keep their bob, not their travel
   const a=mixer.clipAction(c);a.play();a.setEffectiveWeight(k==='idle'?1:0);a.time=Math.random()*c.duration;A[k]={a,w:k==='idle'?1:0}}
  if(!A.idle&&!A.walk&&!A.run)mixer=null;
  // one-off clips the game plays over the rest (Justin, Dec 19 2026: the Mixamo worker): Jump (the running jump over a
  // belt), Smoke (the smoke break), Push (reaching out to tap a machine's button before its close-up). All in place.
  // Also (Justin, Dec 19 2026): ExitCar (climbing out of his car in the opening scene: it keeps its travel, intro.js moves
  // him to where it ends), StairUp / StairDown (the crossover stairs, in place: the hips keep their rise / drop).
  if(mixer)for(const [k,re] of[['jump',/jump/i],['smoke',/smok/i],['push',/push|button|press/i],['exitcar',/exitcar|exiting.?car/i],['stairup',/stairup|ascend/i],['stairdown',/stairdown|descend/i]]){const c0=clips.find(c=>re.test(c.name));if(!c0)continue;const c=c0.clone();
   c.tracks=c.tracks.filter(t=>!/\.scale$/.test(t.name)&&(!/\.position$/.test(t.name)||(hipsName&&t.name.startsWith(T.PropertyBinding.sanitizeNodeName(hipsName)+'.'))));
   if(k!=='exitcar')c.tracks.forEach(t=>{if(/\.position$/.test(t.name)){const v=t.values,x0=v[0],y0=v[1],z0=v[2];for(let i=0;i<v.length;i+=3){v[i]=x0;v[i+2]=z0;if(k==='jump')v[i+1]=y0}}}); // (the game lifts the jumper itself)
   const a=mixer.clipAction(c);a.play();a.setEffectiveWeight(0);A[k]={a,w:0}}}
 u.glb={B,P,mixer,A,wrap,bodyQ:new T.Quaternion()};
 glbVest(r,wrap);glbMeasure(r);
 r.position.copy(rp);r.rotation.y=rr;u.rig.forEach((o,k)=>o.quaternion.copy(saved[k]));r.updateMatrixWorld(true);
 return true}
// a hard hat on the head bone and a vest round the chest, sized from the model
const GLB_HAT=false;
function glbGear(r,B,box,s,wrap){const u=r.userData,c=u.c;
 const pin=(bone,obj,worldPos)=>{bone.updateMatrixWorld(true);const ws=bone.getWorldScale(new T.Vector3()),wq=bone.getWorldQuaternion(new T.Quaternion());
  obj.position.copy(bone.worldToLocal(worldPos.clone()));obj.quaternion.copy(wq.invert().multiply(r.getWorldQuaternion(new T.Quaternion())));obj.scale.set(1/ws.x,1/ws.y,1/ws.z);bone.add(obj)};
 const top=box.max.y*s+wrap.position.y,hp=B.head.getWorldPosition(new T.Vector3());
 // no hard hat on a loaded model (Justin, Dec 19 2026: it sat on top of his head and looked goofy; the vest makes the
 // point). Set GLB_HAT true to bring it back.
 if(GLB_HAT){const g=new T.Group(),hm=mat(c.hat,{roughness:.35,metalness:.05});
  const d=new T.Mesh(new T.SphereGeometry(.135,20,12,0,Math.PI*2,0,Math.PI/2),hm);d.scale.set(1,.85,1.12);d.castShadow=true;g.add(d);
  const b=new T.Mesh(new T.CylinderGeometry(.15,.15,.014,24),hm);b.scale.set(1,1,1.22);b.position.z=.025;b.castShadow=true;g.add(b);
  pin(B.head,g,new T.Vector3(hp.x,top-.088,hp.z+.005))}
 if(!B.spine||hasShirt(wrap))return; // (a model with a shirt mesh gets a vest made from it instead: glbVest)
 // chest size: the model's own vertices between the armpits and the waist (bind pose)
 const yA=B.armL.getWorldPosition(new T.Vector3()).y,yH=(B.legL.getWorldPosition(new T.Vector3()).y+B.legR.getWorldPosition(new T.Vector3()).y)/2;
 const shw=Math.abs(B.armL.getWorldPosition(new T.Vector3()).x-B.armR.getWorldPosition(new T.Vector3()).x);
 let rx=0,rz=0,cz=0,n=0;const v=new T.Vector3(),lo=yH+.08,hi=yA-.08;
 sc_each(wrap,o=>{const a=o.geometry.attributes.position;for(let i=0;i<a.count;i+=2){v.fromBufferAttribute(a,i);if(o.isSkinnedMesh)v.applyMatrix4(o.bindMatrix);v.applyMatrix4(o.matrixWorld);
  if(v.y<lo||v.y>hi||Math.abs(v.x)>shw*.42)continue;rx=Math.max(rx,Math.abs(v.x));cz+=v.z;n++}});
 if(!n)return;cz/=n;sc_each(wrap,o=>{const a=o.geometry.attributes.position;for(let i=0;i<a.count;i+=2){v.fromBufferAttribute(a,i);if(o.isSkinnedMesh)v.applyMatrix4(o.bindMatrix);v.applyMatrix4(o.matrixWorld);
  if(v.y<lo||v.y>hi||Math.abs(v.x)>shw*.42)continue;rz=Math.max(rz,Math.abs(v.z-cz))}});
 const g=new T.Group(),vm=mat(c.vest,{roughness:.6,metalness:0,side:T.DoubleSide}),sm=mat('#e8ecc0',{emissive:'#2a2c18',roughness:.4,metalness:.3}),H=hi-lo+.06;
 const sh=new T.Mesh(new T.CylinderGeometry(1.02,1,H,24,1,true),vm);sh.scale.set(rx*1.09,1,rz*1.14);sh.castShadow=true;g.add(sh);
 for(const f of[.35,.62]){const st=new T.Mesh(new T.CylinderGeometry(1.03,1.03,.035,24,1,true),sm);st.scale.set(rx*1.1,1,rz*1.15);st.position.y=-H/2+H*f;g.add(st)}
 pin(B.spine,g,new T.Vector3(0,(lo+hi)/2+.02,cz))}
// The hi-vis vest, made from the model's own shirt (Justin, Dec 19 2026): the shirt's torso (everything skinned to the
// hips, spine and shoulder bones; no sleeves, no collar) copied a little way out from the shirt, in the worker's vest
// colour with two silver reflective bands round it and one over each shoulder. It's skinned to the same bones, so it
// bends, twists and breathes with the body in every animation.
// A character made of one body mesh (the crew's Helper Worker: clothes and skin in one, no shirt mesh) gets its vest from
// that mesh instead (the biggest skinned mesh), cut off at the waist (VEST_WAIST over the hip joint) so the hips' own
// weight doesn't pull the vest down over the trousers.
const shirtOf=w=>{let s=null;w.traverse(o=>{if(!s&&o.isSkinnedMesh&&/shirt|top|jacket|torso|hoodie|sweater/i.test(o.name))s=o});if(s)return s;
 let n=0;w.traverse(o=>{if(o.isSkinnedMesh&&/body/i.test(o.name)&&o.geometry.attributes.position.count>n){n=o.geometry.attributes.position.count;s=o;s.userData.vestBody=1}});return s};
const VEST_WAIST=.1; // m over the hip joint where a whole-body vest stops
const hasShirt=w=>!!shirtOf(w);
const VEST_TW=.3; // torso weight a shirt vertex needs to be vest
function glbVest(r,wrap){const sh=shirtOf(wrap);if(!sh)return;const c=r.userData.c,g=sh.geometry,P=g.attributes.position,N=g.attributes.normal,SI=g.attributes.skinIndex,SW=g.attributes.skinWeight;
 if(!P||!N||!SI||!SW||SI.isInterleavedBufferAttribute||SW.isInterleavedBufferAttribute)return;
 const bones=sh.skeleton.bones,ok=bones.map(b=>/(hips|spine|shoulder)/i.test(b.name)&&!/(arm|hand|neck|head)/i.test(b.name));
 const gc=(a,i,j)=>a.array[i*a.itemSize+j]; // (three.js r128 has no getComponent; the vest's attributes are plain, not interleaved: checked below)
 const dom=i=>{let k=0,w=-1;for(let j=0;j<4;j++){const wj=gc(SW,i,j);if(wj>w){w=wj;k=gc(SI,i,j)}}return k};
 // a vertex is vest if enough of its weight is on the torso bones (was: its strongest bone). By strongest bone alone the
 // shoulder caps, pulled mostly by the upper arm, were left as bare shirt: a grey patch on top of each shoulder (Justin)
 const tw=i=>{let s=0;for(let j=0;j<4;j++)if(ok[gc(SI,i,j)])s+=gc(SW,i,j);return s};
 const keep=new Uint8Array(P.count);for(let i=0;i<P.count;i++)keep[i]=ok[dom(i)]||tw(i)>=VEST_TW?1:0;
 if(sh.userData.vestBody){const G=r.userData.glb,hb=G&&G.B.hips;if(!hb)return;sh.updateMatrixWorld(true);const Mb=new T.Matrix4().multiplyMatrices(sh.matrixWorld,sh.bindMatrix),vb=new T.Vector3(),y=hb.getWorldPosition(new T.Vector3()).y+VEST_WAIST;
  for(let i=0;i<P.count;i++)if(keep[i]&&vb.fromBufferAttribute(P,i).applyMatrix4(Mb).y<y)keep[i]=0}
 const idx=g.index?g.index.array:null,tri=idx?idx.length/3:P.count/3,out=[];
 for(let t=0;t<tri;t++){const a=idx?idx[t*3]:t*3,b=idx?idx[t*3+1]:t*3+1,d=idx?idx[t*3+2]:t*3+2;if(keep[a]&&keep[b]&&keep[d])out.push(a,b,d)}
 if(out.length<300)return;
 // bind-pose positions in metres (the model's world, standing at rest) to size the offset and place the bands
 sh.updateMatrixWorld(true);const M4=new T.Matrix4().multiplyMatrices(sh.matrixWorld,sh.bindMatrix),v=new T.Vector3(),v2=new T.Vector3();
 const wy=new Float32Array(P.count),wxs=new Float32Array(P.count);let y0=1e9,y1=-1e9;
 for(const i of out){v.fromBufferAttribute(P,i).applyMatrix4(M4);wy[i]=v.y;wxs[i]=v.x;if(v.y<y0)y0=v.y;if(v.y>y1)y1=v.y}
 v.fromBufferAttribute(P,out[0]).applyMatrix4(M4);v2.fromBufferAttribute(P,out[1]).applyMatrix4(M4);
 const dg=Math.hypot(P.getX(out[0])-P.getX(out[1]),P.getY(out[0])-P.getY(out[1]),P.getZ(out[0])-P.getZ(out[1])),k=dg>1e-9?v.distanceTo(v2)/dg:1; // metres per model unit
 // texture coordinates wrapped round the body: u = the angle round it (the seam under the left arm, where a vest is
 // open anyway), v = height. The bands are drawn crisp in a texture (vertex colours came out blotchy).
 const H=y1-y0,off=.011/k,wz=new Float32Array(P.count);let cz=0;for(const i of out){v.fromBufferAttribute(P,i).applyMatrix4(M4);wz[i]=v.z;cz+=v.z}cz/=out.length;
 const n=out.length,pos=new Float32Array(n*3),nor=new Float32Array(n*3),si=new Float32Array(n*4),sw=new Float32Array(n*4),uv=new Float32Array(n*2);
 for(let q=0;q<n;q+=3){const us=[0,1,2].map(j=>{const i=out[q+j];return (Math.atan2(wz[i]-cz,wxs[i])+Math.PI)/(Math.PI*2)});
  if(Math.max(...us)-Math.min(...us)>.5)for(let j=0;j<3;j++)if(us[j]<.5)us[j]+=1; // a triangle across the seam: one side of it
  for(let j=0;j<3;j++){const i=out[q+j],o=q+j;
   pos[o*3]=P.getX(i)+N.getX(i)*off;pos[o*3+1]=P.getY(i)+N.getY(i)*off;pos[o*3+2]=P.getZ(i)+N.getZ(i)*off;nor[o*3]=N.getX(i);nor[o*3+1]=N.getY(i);nor[o*3+2]=N.getZ(i);
   for(let e=0;e<4;e++){si[o*4+e]=gc(SI,i,e);sw[o*4+e]=gc(SW,i,e)}uv[o*2]=us[j];uv[o*2+1]=(wy[i]-y0)/H}}
 const tex=canvasTex(1024,512,(x,W,Hh)=>{x.fillStyle=c.vest;x.fillRect(0,0,W,Hh);x.fillStyle='rgba(0,0,0,.05)';for(let k2=0;k2<900;k2++)x.fillRect(Math.random()*W,Math.random()*Hh,2,2); // a little mesh-fabric grain
  const silver=(x0,y0b,w,h)=>{x.fillStyle='#d9ddd2';x.fillRect(x0,y0b,w,h);x.fillStyle='rgba(255,255,255,.35)';x.fillRect(x0,y0b+h*.35,w,h*.15)};
  for(const f of[.2,.45])silver(0,Hh*(1-f)-Hh*.04,W,Hh*.08);                                   // two bands round the body
  for(const s of[.146,.354,.646,.854])silver(W*s-W*.018,0,W*.036,Hh*(1-.49));                     // up over each shoulder, front and back
 });tex.wrapS=T.RepeatWrapping;
 const ng=new T.BufferGeometry();ng.setAttribute('position',new T.BufferAttribute(pos,3));ng.setAttribute('normal',new T.BufferAttribute(nor,3));
 ng.setAttribute('skinIndex',new T.BufferAttribute(si,4));ng.setAttribute('skinWeight',new T.BufferAttribute(sw,4));ng.setAttribute('uv',new T.BufferAttribute(uv,2));
 const m=new T.SkinnedMesh(ng,new T.MeshStandardMaterial({map:tex,skinning:true,roughness:.62,metalness:.04,emissive:new T.Color(c.vest).multiplyScalar(.06)}));
 m.name='HiVisVest';m.castShadow=true;m.frustumCulled=false;m.position.copy(sh.position);m.quaternion.copy(sh.quaternion);m.scale.copy(sh.scale);
 sh.parent.add(m);m.bind(sh.skeleton,sh.bindMatrix)}
// Facts about the one-off clips, measured from the model (so any worker works): which hand pushes and when it's
// furthest out (Push), and which hand brings the cigarette up to the mouth (Smoke).
function glbMeasure(r){const u=r.userData,G=u.glb;if(!G||!G.mixer)return;const B=G.B;if(!B.handL||!B.handR)return;
 const sc=G.wrap.children[0],mx=new T.AnimationMixer(sc),bp=o=>u.body.worldToLocal(o.getWorldPosition(new T.Vector3()));
 const sample=(k,f)=>{const A=G.A[k];if(!A)return;const c=A.a.getClip(),a=mx.clipAction(c);a.play();
  for(let t=0;t<=c.duration;t+=Math.min(.05,c.duration/40)){mx.setTime(t);r.updateMatrixWorld(true);f(t,c.duration)}a.stop();mx.uncacheClip(c)};
 let best=-1e9;sample('push',(t,D)=>{for(const s of[-1,1]){const z=bp(s<0?B.handL:B.handR).z;if(z>best){best=z;G.pushT=t/D;G.pushSide=s}}});
 let dL=1e9,dR=1e9;sample('smoke',()=>{const h=bp(B.head);dL=Math.min(dL,bp(B.handL).distanceTo(h));dR=Math.min(dR,bp(B.handR).distanceTo(h))});
 G.smokeSide=dL<dR?-1:1;
 // Feet on the floor (Justin, Dec 19 2026: walking, his toes and heels sank into the ground): for each clip, how far
 // the lowest point of his shoes is off the floor at FOOT_N moments through it. glbPose lifts / lowers him by that each
 // frame, blended by the clips' weights, so the soles just touch the floor whatever the animation does.
 G.baseY=G.wrap.position.y;G.foot={};
 let feet=[];G.wrap.traverse(o=>{if(o.isSkinnedMesh&&o.boneTransform&&o.geometry.attributes.position&&o.name!=='HiVisVest')feet.push(o)});
 const shoes=feet.filter(o=>/(sneaker|shoe|boot|feet|foot)/i.test(o.name));if(shoes.length)feet=shoes; // just the shoes when they're their own mesh (quicker)
 const low=[];const v=new T.Vector3();r.updateMatrixWorld(true);
 for(const o of feet){const a=o.geometry.attributes.position,ix=[];for(let i=0;i<a.count;i++){o.boneTransform(i,v);v.applyMatrix4(o.matrixWorld);if(v.y<.3)ix.push(i)}if(ix.length)low.push([o,ix])}
 // a model whose bind pose stands lower than its idle (the crew's Helper Worker: the idle's soles are 4 cm over the
 // floor) is lowered so the idle's soles touch it; the per-clip lift below then only ever lifts from there
 if(low.length&&G.A.idle){const c=G.A.idle.a.getClip(),a=mx.clipAction(c);a.play();let mn=1e9;
  for(let s=0;s<16;s++){mx.setTime(c.duration*s/16);r.updateMatrixWorld(true);for(const [o,ix] of low)for(const i of ix){o.boneTransform(i,v);v.applyMatrix4(o.matrixWorld);if(v.y<mn)mn=v.y}}
  a.stop();mx.uncacheClip(c);if(mn>.004&&mn<.2){G.wrap.position.y-=mn;G.baseY=G.wrap.position.y;r.updateMatrixWorld(true)}}
 if(low.length)for(const k of['idle','walk','run','push','smoke']){if(!G.A[k])continue;const arr=new Float32Array(FOOT_N);let n=0;
  const c=G.A[k].a.getClip(),a=mx.clipAction(c);a.play();
  for(let s=0;s<FOOT_N;s++){mx.setTime(c.duration*s/FOOT_N);r.updateMatrixWorld(true);let mn=1e9;
   for(const [o,ix] of low)for(const i of ix){o.boneTransform(i,v);v.applyMatrix4(o.matrixWorld);if(v.y<mn)mn=v.y}
   arr[s]=Math.max(0,Math.min(.25,-mn))} // only ever lift (a sprint's flight phase has both feet up: never pull him down)
  a.stop();mx.uncacheClip(c);G.foot[k]=arr}
 // Climbing the stairs (Justin, Dec 19 2026: the Ascending Stairs clip): each sole's height through the clip (left 0,
 // right 1; the shoe vertices split by which ankle they're nearer) and when each foot lands (the start of its flat spell
 // standing on its step). plant.js glbStairPose plays the clip from where he is on the stairs and holds the standing
 // foot on its tread with these.
 if(low.length&&G.A.stairup&&B.footL&&B.footR){const fl=B.footL.getWorldPosition(new T.Vector3()),fr=B.footR.getWorldPosition(new T.Vector3());
  const side=[[],[]];for(const [o,ix] of low)for(const i of ix){o.boneTransform(i,v);v.applyMatrix4(o.matrixWorld);side[v.distanceTo(fl)<v.distanceTo(fr)?0:1].push([o,i])}
  const c=G.A.stairup.a.getClip(),a=mx.clipAction(c);a.play();const Y=[new Float32Array(FOOT_N),new Float32Array(FOOT_N)];
  for(let s=0;s<FOOT_N;s++){mx.setTime(c.duration*s/FOOT_N);r.updateMatrixWorld(true);
   for(const k of[0,1]){let mn=1e9;for(const [o,i] of side[k]){o.boneTransform(i,v);v.applyMatrix4(o.matrixWorld);if(v.y<mn)mn=v.y}Y[k][s]=mn}}
  a.stop();mx.uncacheClip(c);
  const land=Y.map(y=>{let best=0,bl=0;for(let s=0;s<FOOT_N;s++){let n=0;while(n<FOOT_N&&Math.abs(y[(s+n+1)%FOOT_N]-y[(s+n)%FOOT_N])<.006)n++;if(n>bl){bl=n;best=s}}return best/FOOT_N});
  G.stair={Y,land}}
 mx.stopAllAction();G.mixer.update(0)}
// switch a loaded model's clips at once (no blend): after the car-exit clip the model's hips jump back to its feet
function glbSnap(r,k){const G=r.userData.glb;if(!G||!G.mixer)return;for(const n in G.A){const o=G.A[n];o.w=n===k?1:0;o.a.setEffectiveWeight(o.w)}G.ov=null}
// the sole of foot side (0 left, 1 right) above the root at clip time f (0..1), climbing
// (the clip keeps its rise, so the soles are about two steps higher at its end than at its start: the last stretch is
// carried on from the last two samples, never blended with the first one, or the body popped up to half a metre as the
// loop came round: Justin's "glitches every step going up", Dec 19 2026)
function stairSole(G,side,f){const y=G.stair.Y[side],x=((f%1)+1)%1*FOOT_N,i=Math.floor(x)%FOOT_N,e=x-Math.floor(x);
 return i===FOOT_N-1?y[i]+(y[i]-y[i-1])*e:y[i]+(y[i+1]-y[i])*e}
const FOOT_N=64;
// how far to lift the model this frame so the shoes touch the floor (the weighted clips' FOOT tables)
function footLift(G){let y=0,w=0;for(const k in G.foot){const o=G.A[k];if(!o||o.w<=.001)continue;const c=o.a.getClip(),f=((o.a.time%c.duration)/c.duration)*FOOT_N,i=Math.floor(f)%FOOT_N,j=(i+1)%FOOT_N,e=f-Math.floor(f),t=G.foot[k];
 y+=o.w*Math.max(t[i],t[j],t[(i+FOOT_N-1)%FOOT_N]);w+=o.w} /* the highest sample round now: a heel strike between samples never sinks */return w>0?y/w:0}
// the cigarette in a loaded model's hand (crew.js smoke break): between the index and middle fingers, sticking out past
// the index finger's side, the filter end in the fingers. Returns false for a model without finger bones.
function glbCig(r,cig){const G=r.userData.glb;if(!G)return false;const s=G.smokeSide||1,side=s<0?'Left':'Right';
 const fb=re=>{let f=null;G.wrap.traverse(o=>{if(!f&&o.isBone&&re.test(o.name))f=o});return f};
 const hand=s<0?G.B.handL:G.B.handR,i2=fb(new RegExp(side+'HandIndex2$')),m2=fb(new RegExp(side+'HandMiddle2$')),i1=fb(new RegExp(side+'HandIndex1$')),p1=fb(new RegExp(side+'HandPinky1$'));
 if(!hand||!i2||!m2||!i1||!p1)return false;
 r.updateMatrixWorld(true);const W=o=>o.getWorldPosition(new T.Vector3());
 const at=W(i2).add(W(m2)).multiplyScalar(.5),ax=W(i1).sub(W(p1)).normalize();
 i2.updateMatrixWorld(true);const ws=i2.getWorldScale(new T.Vector3()),iq=i2.getWorldQuaternion(new T.Quaternion()).invert();
 cig.position.copy(i2.worldToLocal(at.clone().addScaledVector(ax,-.012)));cig.quaternion.setFromUnitVectors(new T.Vector3(0,0,1),ax.clone().applyQuaternion(iq));
 const k=.42;cig.scale.set(k/ws.x,k/ws.y,k/ws.z);i2.add(cig);return true} // k: real size (the built-in worker's cigarette is chunkier, to read on its simpler hands)
function sc_each(o,f){o.traverse(m=>{if(m.isMesh&&m.geometry&&m.geometry.attributes.position)f(m)})}
// each frame: the clips by speed, then the rig's pose over them (all of it with no clips, only what the game poses with)
function glbPose(r,dt){const u=r.userData,G=u.glb;
 if(G.mixer){const v=u.spd,run=!!G.A.run,walk=!!G.A.walk,ov=u.clip&&G.A[u.clip]?u.clip:null;
  let tw={idle:v<.25?1:v<1?1-(v-.25)/.75:0};const mv=1-tw.idle;
  // walk or sprint: the lead's Shift (u.run, player.js), anyone else by speed
  if(run&&walk){const f=u.run!==undefined?(u.run?1:0):v>3.2?1:0; /* one or the other (the weights still fade over ~.1 s): a half walk / half sprint pose sank the feet 15 cm */tw.walk=mv*(1-f);tw.run=mv*f}else if(walk)tw.walk=mv;else if(run)tw.run=mv;
  // a one-off clip asked for this frame (u.clip: jump / smoke / push) takes over; u.clipT (0..1) sets where in it
  if(ov){tw={[ov]:1};const a=G.A[ov].a;if(u.clipT!==undefined){a.timeScale=0;a.time=Math.max(0,Math.min(.999,u.clipT))*a.getClip().duration}else a.timeScale=1}
  const fast=ov||G.ov?14:8;G.ov=ov;
  for(const k in G.A){const o=G.A[k],t=tw[k]||0;o.w+=(t-o.w)*Math.min(1,dt*fast||1);o.a.setEffectiveWeight(o.w)}
  if(G.A.walk)G.A.walk.a.timeScale=Math.max(.7,Math.min(2.2,v/1.5));if(G.A.run)G.A.run.a.timeScale=Math.max(.7,Math.min(1.7,v/4.5));
  G.mixer.update(dt);
  // soles on the floor (not on the stairs, where legIK puts the feet on the treads; not mid-jump)
  if(G.foot&&G.baseY!==undefined)G.wrap.position.y=G.baseY+(u.ikLeg||ov==='jump'?0:footLift(G))}
 r.updateMatrixWorld(true);const bq=u.body.getWorldQuaternion(G.bodyQ).invert();
 const all=!G.mixer,legs=!G.mixer||!(G.A.walk||G.A.run)||!!u.ikLeg; // on the stairs the rig's legs win over the walk clip
 for(const p of G.P){const c=p.c;let w;
  if(c===u.armL||c===u.foreL)w=all?1:u.ikL;else if(c===u.armR||c===u.foreR)w=all?1:u.ikR;
  else if(c===u.legL||c===u.legR||c===u.shinL||c===u.shinR)w=legs?1:0;
  else if(c===u.head)w=all||Math.abs(c.rotation.x)>.01||Math.abs(c.rotation.y)>.01?1:0;
  else w=all||Math.abs(c.rotation.x)>.03?1:0;
  if(w<=0)continue;
  // the bone's turn in body space = the rig part's turn * the rest correction * the bone's rest turn
  _pq.copy(bq).multiply(c.getWorldQuaternion(_pq2)).multiply(p.corr).multiply(p.rest);
  _pq3.copy(bq).multiply(p.b.parent.getWorldQuaternion(_pq2)).invert().multiply(_pq);
  p.b.quaternion.slerp(_pq3,Math.min(1,w));p.b.updateMatrixWorld(true)}}
// how far the figure reaches behind its feet (-z) right now: every visible vertex, skinned ones as posed
function backReach(root){let mn=0;const v=new T.Vector3();root.updateMatrixWorld(true);
 root.traverse(o=>{if(!o.isMesh||!o.geometry||!o.geometry.attributes.position)return;for(let p=o;p&&p!==root;p=p.parent)if(!p.visible)return;
  const a=o.geometry.attributes.position,sk=o.isSkinnedMesh&&o.boneTransform;if(o.isSkinnedMesh&&!sk)return;
  for(let i=0;i<a.count;i++){if(sk)o.boneTransform(i,v);else v.fromBufferAttribute(a,i);v.applyMatrix4(o.matrixWorld);if(v.z<mn)mn=v.z}});
 // (a three.js without the skinning helper: the model's bones plus a body's thickness instead)
 const G=root.userData.glb;if(G&&!THREE.SkinnedMesh.prototype.boneTransform)for(const p of G.P){p.b.getWorldPosition(v);if(v.z-.13<mn)mn=v.z-.13}
 return -mn}
