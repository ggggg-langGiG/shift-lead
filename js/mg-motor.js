// mg-motor.js: conveyor motor maintenance (fault + unbolt mini-game), loads after mg-baler.js
// Justin (Dec 21 2026): "add some motors on the conveyors that are accessible, so that we can have a little maintenance
// side to it as well, where maybe maintenance comes in and they gotta like unscrew a couple bolts or something".
// FAULT: now and then (about once a shift on shift 1, more on later shifts / in overtime, luck() and the R.calm
// cool-down like random breakdowns, never while the tutorial is on) one rack-conveyor gear motor (scene.js RACK_MOTORS)
// trips: its stretch of conveyor stops (RACK_STOP, racks there hold, the ones behind queue), its lamp blinks red, it
// shakes and smokes a little, a red ! over it, a chime, the HUD line "Rack Conveyor Motor Down" and the write-up clock
// (FAULT_LIMIT, like a machine fault).
// FIX: E at the motor ("E: Fix The Conveyor Motor") opens MINI.motor (not a station: MG.i -1, like the baler): the guard
// cover is held by 4 bolts (click them or 1-4), lift the cover (click / 5), fix what's inside (random, never the same
// twice: a snapped belt or chain to swap for the right spare on the bench, a loose coupling, a cap or shrink wrap jammed in
// the drive, a tripped thermal overload reset; later shifts two at once), cover back on (click / 5), bolts back in, it
// runs and finishes itself. Wrong clicks: a short "That's Not It" shake, no cost. Esc / WASD apply nothing.
// WHO ELSE: Forklift Driver mode: the line crew fixes it after MOT_FK s. The coworker covering a smoke break fixes it
// (crewJobs). The helper never does. Chaos: window.shift.chaos('motor').
// Hooks (all wrappers from this file, nothing edited elsewhere): sim (fault roll, write-up clock, FK auto-fix), render
// (lamp / shake / smoke / ! icon), nearest / promptFor / interact (E), chaos ('motor'), whHud (HUD line); after every
// script has loaded: crewJobs (the coworker) and whRep (report card line "Conveyor Motors Fixed").
{
const MOT_K=1.6;          // fault rolls: MOT_K / LEN a second on shift 1 while it may roll (about once a shift once the cool-downs are counted)
const MOT_FK=10;          // Forklift Driver mode: seconds before the line crew fixes it
const MOT_REACH=.3;       // the motor's own size: E reaches REACH from about this far out of its middle
const MOT_OVER=1.1;       // the straight's motors hang on the far (lane) side: E reaches that much farther, leaning over the rollers
const rr=(a,b)=>a+Math.random()*(b-a);
const ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;
const have=()=>typeof RACK_MOTORS!=='undefined'&&Array.isArray(RACK_MOTORS)&&RACK_MOTORS.length>0&&typeof RACK_STOP!=='undefined';
const motById=id=>have()?RACK_MOTORS.find(m=>m.id===id):null;
const segId=m=>m&&m.seg&&m.seg.id!==undefined?m.seg.id:m&&m.id;
let lastR=null,stopId=null;

// ---------- state (R.mot = {id, t, wu, fk, hard}, R.motorFixes) ----------
function motSync(){if(!R)return;
 if(R!==lastR){lastR=R;if(stopId!==null&&typeof RACK_STOP!=='undefined')RACK_STOP.delete(stopId);stopId=null;
  if(!R.mot)R.mot={id:null,t:0,wu:0,fk:0,hard:0};if(R.motorFixes===undefined)R.motorFixes=0}
 const id=R.mot.id;if(id===null)return;
 const m=motById(id);
 if(!m){if(typeof RACK_MOTORS!=='undefined'){if(stopId!==null&&typeof RACK_STOP!=='undefined')RACK_STOP.delete(stopId);stopId=null;R.mot.id=null}return} // the layout was rebuilt without it
 const s=segId(m);if(stopId!==s){if(stopId!==null)RACK_STOP.delete(stopId);stopId=s}RACK_STOP.add(s)} // (RACK_STOP survives rebuilds: keep it in step)
const motDown=()=>!!(R&&R.mot&&R.mot.id!==null);
function motorBreak(hard,why){motSync();if(!R||!have()||motDown())return false;
 const can=RACK_MOTORS.filter(m=>motSpot(m));if(!can.length)return false;const m=rnd(can);Object.assign(R.mot,{id:m.id,t:0,wu:0,fk:0,hard:hard?1:0});R.mtrips=(R.mtrips||0)+1;motSync();
 R.calm=Math.max(R.calm||0,calmFor()); // a cool-down after it, like any breakdown
 if(typeof CHIME!=='undefined'&&CHIME.motor===undefined)CHIME.motor=55;
 if(typeof chime==='function')chime('motor');
 say(why||'A rack conveyor motor overheated and tripped. That section stopped: racks are backing up. Go fix it.');return true}
function motorFixed(who){if(!motDown())return;
 if(stopId!==null&&typeof RACK_STOP!=='undefined')RACK_STOP.delete(stopId);stopId=null;
 R.mot.id=null;R.mot.t=R.mot.wu=R.mot.fk=0;R.mot.hard=0;R.motorFixes=(R.motorFixes||0)+1;R.fixed=(R.fixed||0)+1;
 say(who?`${who} fixed the rack conveyor motor. The racks are rolling again.`:'Rack conveyor motor running again. The racks are rolling.')}
window.motorBreak=motorBreak;window.motorFixed=motorFixed;

// ---------- sim: the fault roll, the write-up clock, Forklift Driver auto-fix ----------
const _sim=sim;
sim=function(dt){motSync();const c0=R?R.calm:0;
 const r=_sim.apply(this,arguments);
 if(!R||!running)return r;motSync();
 if(motDown()){
  R.calm=Math.max(R.calm,c0); // the breakdown cool-down only counts while everything runs (game.js sim)
  const m=motById(R.mot.id);
  if(typeof FK!=='undefined'&&FK.on){R.mot.fk+=dt;if(R.mot.fk>=MOT_FK)motorFixed('The line crew');return r}
  if(!(MG.on&&MG.def===MINI.motor)&&!R.smk)R.mot.t+=dt; // the clock stops while you're in its close-up / on a smoke break
  if(m&&!R.mot.wu&&R.mot.t>FAULT_LIMIT&&eyeSees(m.x,m.z)){R.mot.wu=1;writeUp(`Rack conveyor motor sat down for ${Math.round(R.mot.t)} s with nobody on it.`)}}
 else if(have()&&R.calm<=0&&!tutCalm()&&R.st.every(s=>s.state==='ok')){
  const p=MOT_K/LEN*(SPEEDS[spd]||1)*shiftRamp()*(inOT()?1.4:1)*(1-.15*(S.upg.pm||0))*luck();
  if(Math.random()<p*dt)motorBreak(false)}
 return r};

// ---------- the floor: lamp, shake, smoke, ! icon ----------
const lampG=new T.SphereGeometry(.035,12,8),puffG=new T.SphereGeometry(.09,8,6),puffs=[];
let alert=null,puffT=0,tm=0;
function lampOf(m){const g=m.g;if(!g)return null;let L=g.userData.motLamp;
 if(!L){L=new T.Mesh(lampG,new T.MeshBasicMaterial({color:'#1f7a32',toneMapped:false}));L.position.set(0,.16,.06);g.add(L);g.userData.motLamp=L;g.userData.motBase=g.position.clone()}
 return L}
function motVis(dt){tm+=dt;
 if(typeof RACK_MOTORS==='undefined'||!Array.isArray(RACK_MOTORS))return;
 const did=R&&R.mot?R.mot.id:null;
 for(const m of RACK_MOTORS){const L=lampOf(m);if(!L)continue;const g=m.g,b=g.userData.motBase,down=m.id===did;
  L.material.color.set(down?(Math.floor(tm*3)%2?'#ff2a1a':'#4a0905'):'#27d14a');
  if(down)g.position.set(b.x+Math.sin(tm*61)*.008,b.y+Math.sin(tm*47)*.005,b.z+Math.cos(tm*57)*.008);else if(!g.position.equals(b))g.position.copy(b)}
 const m=did!==null?motById(did):null;
 if(!alert){alert=alertSprite();scene.add(alert)}
 alert.visible=!!m&&running&&!editing;
 if(m){const y=(m.y!==undefined?m.y:1)+1.3;alert.position.set(m.x,y,m.z);const k=.045*(1+.12*Math.sin(tm*6));alert.scale.set(k,k,1);
  puffT-=dt;if(puffT<=0&&running){puffT=.28+Math.random()*.2;
   const o=new T.Mesh(puffG,new T.MeshBasicMaterial({color:'#8a8d90',transparent:true,opacity:.45,depthWrite:false}));
   o.position.set(m.x+rr(-.08,.08),(m.y!==undefined?m.y:1)+.15,m.z+rr(-.08,.08));o.userData.t=0;scene.add(o);puffs.push(o)}}
 for(let k=puffs.length-1;k>=0;k--){const o=puffs[k];o.userData.t+=dt;const t=o.userData.t;
  o.position.y+=dt*.45;o.position.x+=dt*.06;o.scale.setScalar(.7+t*.9);o.material.opacity=.32*Math.max(0,1-t/1.6);
  if(t>=1.6){scene.remove(o);o.material.dispose();puffs.splice(k,1)}}}
const _render=render;
render=function(dt){try{motVis(dt||0)}catch(e){console.warn(e)}return _render.apply(this,arguments)};

// ---------- E at the motor ----------
const motReach=m=>REACH+(m.side==='straight'?MOT_OVER:0);
function motNear(){if(!motDown()||!R)return null;const m=motById(R.mot.id);if(!m)return null;
 const d=Math.max(0,Math.hypot(P.x-m.x,P.z-m.z)-MOT_REACH);return d<=motReach(m)?{t:'motor',d,sc:d-.6}:null}
// Floor the lead can get to (bottle belts can be crossed: stairs or a vault; the rack conveyor can't): a .25 m grid over HALL.pb flooded from the middle of the
// loop, worked out once per world build. A motor is only picked to break if someone can stand within reach of it (the
// straight's motors beside the robot cells can't be reached across the rollers, the cells' fences are in the way).
const RG=.25;let reachW=null,reachG=null;
function reachMap(){if(reachW===world&&reachG)return reachG;reachW=world;const pb=HALL.pb,W=Math.ceil((pb.x1-pb.x0)/RG),H=Math.ceil((pb.z1-pb.z0)/RG),ok=new Uint8Array(W*H),seen=new Uint8Array(W*H);
 const X=i=>pb.x0+(i+.5)*RG,Z=j=>pb.z0+(j+.5)*RG,pass=(i,j)=>!hits(X(i),Z(j),1); // y 1: over the bottle belts (a vault or the stairs gets you over them), not through anything solid like the rack conveyor
 const seeds=[];try{const c=loopCentre();seeds.push([wx(c[0]),wz(c[1])])}catch(e){}if(P)seeds.push([P.x,P.z]);
 const q=[];for(const [sx,sz] of seeds){let f=null;for(let r=0;r<6&&!f;r+=.25)for(let a=0;a<6.28&&!f;a+=.4){const i=Math.floor((sx+Math.cos(a)*r-pb.x0)/RG),j=Math.floor((sz+Math.sin(a)*r-pb.z0)/RG);if(i>=0&&j>=0&&i<W&&j<H&&pass(i,j))f=[i,j]}
  if(f&&!seen[f[1]*W+f[0]]){seen[f[1]*W+f[0]]=1;q.push(f)}}
 while(q.length){const [i,j]=q.pop();ok[j*W+i]=1;for(const [di,dj] of[[1,0],[-1,0],[0,1],[0,-1]]){const a=i+di,b=j+dj;if(a<0||b<0||a>=W||b>=H||seen[b*W+a])continue;seen[b*W+a]=1;if(pass(a,b))q.push([a,b])}}
 reachG={ok,W,H,X,Z};return reachG}
// where someone stands to work on it: the nearest walkable floor within reach (the straight's motors: across the rollers)
function motSpot(m){const G=reachMap(),pb=HALL.pb,lim=MOT_REACH+motReach(m)-.1;let best=null,bd=1e9;
 const i0=Math.max(0,Math.floor((m.x-lim-pb.x0)/RG)),i1=Math.min(G.W-1,Math.ceil((m.x+lim-pb.x0)/RG)),j0=Math.max(0,Math.floor((m.z-lim-pb.z0)/RG)),j1=Math.min(G.H-1,Math.ceil((m.z+lim-pb.z0)/RG));
 for(let j=j0;j<=j1;j++)for(let i=i0;i<=i1;i++){if(!G.ok[j*G.W+i])continue;const d=Math.hypot(G.X(i)-m.x,G.Z(j)-m.z);if(d<=lim&&d<bd){bd=d;best=[G.X(i),G.Z(j)]}}
 return best}
window.motSpot=motSpot;
const _nearest=nearest;
nearest=function(){const b=_nearest.apply(this,arguments),q=motNear();if(!q)return b;
 if(b&&b.t==='st'&&R.st[b.i]&&R.st[b.i].state!=='ok'){const o=stObj[b.i],d=Math.hypot(Math.max(Math.abs(P.x-o.cx)-o.hw,0),Math.max(Math.abs(P.z-o.cz)-o.hd,0));if(d<q.d)return b}
 return q};
const _promptFor=promptFor;
promptFor=function(n){if(n&&n.t==='motor')return '<kbd>E</kbd>Fix The Conveyor Motor';return _promptFor.apply(this,arguments)};
const _interact=interact;
interact=function(){
 if(R&&running&&!editing&&!R.smk&&!P.grab){const n=nearest();if(n&&n.t==='motor'){pressThen(()=>{if(running&&!MG.on&&motDown())motorOpen()});return}}
 return _interact.apply(this,arguments)};
function motorOpen(){if(MG.on||!MINI.motor||!motDown())return false;
 Object.assign(MG,{on:true,i:-1,def:MINI.motor,game:null,phase:'in',t:0,view:false,result:null,orb:{yaw:0,pitch:0,zoom:1},drag:null});
 if(document.pointerLockElement)document.exitPointerLock();
 for(const k in keys)keys[k]=false;selected=-1;return true}
window.motorOpen=motorOpen;

// ---------- chaos and the HUD ----------
const _chaos=chaos;
chaos=function(k){if(k==='motor'){if(!R||!running)return;R.events++;
  if(!motorBreak(true,'📣 Chat fried a rack conveyor motor. Its section stopped: go fix it.')&&motDown())say('📣 Chat tried to break a conveyor motor, but one is already down.');return}
 return _chaos.apply(this,arguments)};
const _whHud=whHud;
whHud=function(){const o=_whHud.apply(this,arguments)||[];if(motDown())o.unshift('<div class="al">Rack Conveyor Motor Down</div>');return o};

// after every script has loaded: the coworker on a smoke break (crew.js crewJobs) and the report card (main.js whRep)
addEventListener('DOMContentLoaded',()=>{
 if(typeof crewJobs==='function'){const _cj=crewJobs;
  if(typeof JOBTXT!=='undefined')JOBTXT.motor='fixing the conveyor motor';
  crewJobs=function(n){const J=_cj.apply(this,arguments);
   if(n&&n.name==='coworker'&&R&&R.smk&&motDown()){const id=R.mot.id,m=motById(id);
    if(m&&!(CREW.hp.job&&CREW.hp.job.k==='motor')){const p=motSpot(m)||(typeof palSpot==='function'?palSpot({x:m.x,z:m.z},n,1.3):[m.x,m.z]);
     J.unshift({k:'motor',p,pri:0,dur:3.2,look:null,act:()=>{if(R.mot.id===id)motorFixed(who(n))},ok:()=>R.mot.id===id})}}
   return J}}
 if(typeof whRep==='function'){const _wr=whRep;
  whRep=function(){const s=_wr.apply(this,arguments)||'';return R&&R.motorFixes?s+`<span>Conveyor Motors Fixed</span><b>${R.motorFixes}</b>`:s}}
});

// ---------- the close-up ----------
const MM=(c,o)=>new T.MeshStandardMaterial(Object.assign({color:c,roughness:.55,metalness:.3},o||{}));
const KINDS=['belt','coupling','debris','reset'];
let lastSig='';
const COV={x0:-.98,x1:.72,y0:-.48,y1:.8,z:.24}; // the guard cover's front plate
const BOLT=[[COV.x0+.07,COV.y0+.07],[COV.x1-.07,COV.y0+.07],[COV.x0+.07,COV.y1-.07],[COV.x1-.07,COV.y1-.07]];
const TRAY=k=>new T.Vector3(1.12+k*.13,-.47,.12);
const DA=new T.Vector3(-.05,-.15,.06),DB=new T.Vector3(.45,.52,.06),RA=.08,RB=.13; // drive pulley (gearbox) and driven sprocket (roller shaft)
// points round the two pulleys (the outside of a belt / chain loop), as 2D [x,y]
function loopPts(n){const L=Math.hypot(DB.x-DA.x,DB.y-DA.y),u=[(DB.x-DA.x)/L,(DB.y-DA.y)/L],v=[-u[1],u[0]],al=Math.acos((RA-RB)/L),out=[];
 const at=(c,r,th)=>[c.x+r*(Math.cos(th)*u[0]+Math.sin(th)*v[0]),c.y+r*(Math.cos(th)*u[1]+Math.sin(th)*v[1])];
 for(let k=0;k<=n;k++)out.push(at(DA,RA,al+(2*Math.PI-2*al)*k/n));
 for(let k=0;k<=n;k++)out.push(at(DB,RB,-al+2*al*k/n));
 return out}
function driveMesh(kind,broken,mat){const g=new T.Group();let pts=loopPts(14).map(p=>new T.Vector3(p[0],p[1],DA.z+.035)); // just in front of the pulleys' faces
 if(broken){ // snapped: it fell off the drive pulley and hangs off the sprocket, both ends dangling
  const i0=pts.length-1,i1=15;const tail=[pts[i0].clone(),pts[i0].clone().add(new T.Vector3(.05,-.18,.02)),pts[i0].clone().add(new T.Vector3(.02,-.38,.04))];
  const head=[pts[i1].clone().add(new T.Vector3(.06,-.3,.05)),pts[i1].clone().add(new T.Vector3(.04,-.12,.02))];
  pts=[...head,...pts.slice(i1),...tail]}
 if(kind==='belt'){const c=new T.CatmullRomCurve3(pts,!broken);g.add(new T.Mesh(new T.TubeGeometry(c,broken?90:120,.016,6,!broken),mat))}
 else{const c=new T.CatmullRomCurve3(pts,!broken),N=broken?70:90,lg=new T.BoxGeometry(.03,.012,.03);
  for(let k=0;k<N;k++){const p=c.getPointAt(k/N),t=c.getTangentAt(k/N),l=new T.Mesh(lg,mat);l.position.copy(p);l.rotation.z=Math.atan2(t.y,t.x);g.add(l)}}
 if(broken){const c=new T.CatmullRomCurve3(pts,false);g.add(new T.Mesh(new T.TubeGeometry(c,40,.06,5,false),new T.MeshBasicMaterial({visible:false})));g.userData.pick=c.getPointAt(.9)} // a fat click target
 return g}

// take a part out of the close-up for good (hidden meshes would still catch clicks)
function drop(g,o){if(!o.parent)return;o.parent.remove(o);o.traverse(q=>{if(q.geometry)q.geometry.dispose()})}
function msg(g,t){g.msg=t;g.msgT=2}
function nope(g,t){msg(g,t||"That's Not It");g.shk=.3;g.wrong++}
function boltAct(g,k){const b=g.bolts[k];if(!b)return;
 if(g.ph==='bolts'){if(b.st==='in'){b.st='out1';b.t=0}return}
 if(g.ph==='screw'){if(b.st==='tray'){b.st='in1';b.t=0;b.p0=b.o.position.clone()}return}
 if(g.ph==='close')return msg(g,'Put The Cover Back On First');
 msg(g,g.ph==='cover'||g.ph==='lift'?'Lift The Cover Off':'The Bolts Are Out: Fix What\'s Inside')}
function nextBolt(g){const b=g.bolts.find(x=>g.ph==='bolts'?x.st==='in':x.st==='tray');if(b)boltAct(g,b.k)}
function coverAct(g){
 if(g.ph==='bolts'){nope(g,'Take Out All 4 Bolts First');return}
 if(g.ph==='cover'){if(g.bolts.some(b=>b.st!=='tray'))return msg(g,'Wait For The Last Bolt');g.ph='lift';g.t=0;return}
 if(g.ph==='fix'){nope(g,'Fix What\'s Wrong First');return}
 if(g.ph==='close'){g.ph='place';g.t=0;return}}
function probOf(g,k){return g.probs.find(p=>p.k===k&&!p.done)}
function fixClick(g,u){
 if(g.ph!=='fix'){if(['bolts','screw','close'].includes(g.ph))nope(g,g.ph==='bolts'?'Unscrew The Bolts First':g.ph==='close'?'Put The Cover Back On':'Screw The Bolts Back In');return}
 const p=u.part;
 if(p==='broken'){const q=probOf(g,'belt');if(q&&q.st===0){q.st=1;g.brokenG.userData.fall=0;msg(g,'Old One Off: Grab The Right Spare From The Bench');return}}
 if(p==='spare'){const q=probOf(g,'belt');
  if(q&&q.st===0)return nope(g,'Take The Broken One Off First');
  if(q&&q.st===1&&u.kind===g.drive){q.st=2;const s=u.root;s.userData.fly=0;s.userData.p0=s.position.clone();s.userData.r0=s.rotation.clone();return}
  return nope(g)}
 if(p==='coupling'){const q=probOf(g,'coupling');if(q&&!q.st){q.st=1;g.coupT=0;return}}
 if(p==='debris'){const q=probOf(g,'debris');if(q&&!q.st){q.st=1;g.debT=0;return}}
 if(p==='reset'){const q=probOf(g,'reset');if(q&&!q.st){q.st=1;q.done=true;g.resetIn=1;msg(g,'Overload Reset');return}}
 nope(g)}

MINI.motor={
 start(ctx){
  const sc=ctx.scene,sh=typeof shiftN==='function'?shiftN():0,hard=R&&R.mot&&R.mot.hard;
  sc.background=new T.Color('#151a1e');
  sc.add(new T.HemisphereLight('#ffffff','#39414a',.8));
  const dl=new T.DirectionalLight('#fff3df',.8);dl.position.set(1.5,2.5,3);sc.add(dl);
  const rig=new T.Group();sc.add(rig);
  const grey=MM('#8b9399'),greyDk=MM('#596168'),dark=MM('#24282c',{roughness:.7}),steel=MM('#b9c0c6',{metalness:.7,roughness:.3}),galv=MM('#9aa3aa',{metalness:.55,roughness:.4}),
   yel=MM('#f2c21b',{roughness:.5,metalness:.2}),beltM=MM('#1d1f22',{roughness:.85,metalness:0}),chainM=MM('#6d747a',{metalness:.8,roughness:.35}),rubber=MM('#2b2f33',{roughness:.9,metalness:0});
  const box=(w,h,d,m,x,y,z,p)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);(p||rig).add(o);return o};
  const cylZ=(r,l,m,x,y,z,p,seg)=>{const o=new T.Mesh(new T.CylinderGeometry(r,r,l,seg||24),m);o.rotation.x=Math.PI/2;o.position.set(x,y,z);(p||rig).add(o);return o};
  const cylX=(r,l,m,x,y,z,p)=>{const o=new T.Mesh(new T.CylinderGeometry(r,r,l,24),m);o.rotation.z=Math.PI/2;o.position.set(x,y,z);(p||rig).add(o);return o};
  // the room: floor, the conveyor's side rail with roller ends, a mounting plate
  box(7,.04,4,MM('#4f5452',{roughness:.95,metalness:0}),0,-1.02,0);
  box(7,3,.05,MM('#1c2125',{roughness:1,metalness:0}),0,.4,-.9);
  box(3.6,.2,.08,galv,.3,.78,-.18);for(let k=-5;k<=6;k++)cylZ(.045,.1,steel,.3+k*.3,.86,-.12);
  for(const x of[-1.2,1.75])box(.08,1.8,.08,galv,x,-.12,-.18);
  box(1.95,1.4,.04,greyDk,-.15,.15,-.3); // the motor's mounting plate
  // the drive: gearbox with its output pulley, the roller shaft's sprocket up on the frame
  const motorParts=[];const tag=(o,p)=>{o.traverse(q=>{q.userData.part=p});return o};
  motorParts.push(box(.34,.36,.32,grey,DA.x,DA.y,-.1));
  const body=new T.Group();rig.add(body);cylX(.15,.5,grey,-.64,DA.y,-.1,body);for(let k=0;k<7;k++)cylX(.155,.015,greyDk,-.45-k*.065,DA.y,-.1,body);cylX(.035,.2,steel,-.3,DA.y,-.1,body); // cooling fins
  const fan=cylX(.14,.06,dark,-.92,DA.y,-.1,body);motorParts.push(body);
  box(.7,.06,.36,greyDk,-.45,DA.y-.19,-.1).userData.part='motor';
  const pulA=new T.Group();pulA.position.copy(DA);rig.add(pulA);cylZ(RA,.05,steel,0,0,0,pulA);cylZ(RA*.4,.07,dark,0,0,.01,pulA);box(.02,RA*1.4,.052,dark,0,0,0,pulA);
  cylZ(.03,.2,steel,DA.x,DA.y,-.04);
  const pulB=new T.Group();pulB.position.copy(DB);rig.add(pulB);cylZ(RB,.04,chainM,0,0,0,pulB,18);cylZ(RB*.35,.06,dark,0,0,.01,pulB);box(.03,RB*1.6,.042,dark,0,0,0,pulB);
  cylZ(.035,.4,steel,DB.x,DB.y,-.12);
  tag(pulA,'motor');tag(pulB,'motor');motorParts.forEach(o=>tag(o,'motor'));
  // the coupling between the motor and the gearbox (two hubs + a rubber spider)
  const coup=new T.Group();coup.position.set(-.3,DA.y,-.1);rig.add(coup);cylX(.1,.05,steel,-.03,0,0,coup);cylX(.1,.05,steel,.03,0,0,coup);cylX(.085,.02,MM('#d0581c',{roughness:.8,metalness:0}),0,0,0,coup);
  for(const a of[0,Math.PI])box(.02,.025,.02,dark,-.03,Math.cos(a)*.1,Math.sin(a)*.1,coup); // set screws
  tag(coup,'coupling');
  // the terminal box on top of the motor: thermal overload reset button + a lamp
  box(.22,.13,.2,greyDk,-.64,DA.y+.21,-.1).userData.part='motor';
  const rst=cylZ(.035,.05,MM('#d8261c',{roughness:.4}),-.68,DA.y+.21,.0);rst.userData.part='reset';
  {const ring=cylZ(.045,.012,MM('#f2c21b'),-.68,DA.y+.21,-.003);ring.userData.part='reset'}
  const lamp=cylZ(.022,.02,new T.MeshBasicMaterial({color:'#ff2a1a',toneMapped:false}),-.58,DA.y+.21,.0);lamp.userData.part='motor';
  // the guard cover (yellow), held by 4 bolts
  const cover=new T.Group();rig.add(cover);
  {const w=COV.x1-COV.x0,h=COV.y1-COV.y0,cx=(COV.x0+COV.x1)/2,cy=(COV.y0+COV.y1)/2;
   box(w,h,.02,yel,cx,cy,COV.z-.01,cover);box(w,.02,.42,yel,cx,COV.y1,COV.z-.22,cover);box(w,.02,.42,yel,cx,COV.y0,COV.z-.22,cover);
   box(.02,h,.42,yel,COV.x0,cy,COV.z-.22,cover);box(.02,h,.42,yel,COV.x1,cy,COV.z-.22,cover);
   for(let k=0;k<6;k++)box(.5,.025,.005,dark,cx-.3,COV.y1-.2-k*.07,COV.z+.001,cover); // vent slots
   box(.32,.1,.004,MM('#1b1b1b'),cx+.42,COV.y1-.18,COV.z+.002,cover); // a black warning plate
   cover.userData.home=new T.Vector3();tag(cover,'cover')}
  // the bench on the right: a bolt tray and the spare belt and chain
  box(.85,.06,.55,MM('#3d4a55',{metalness:.5}),1.38,-.56,.1);for(const x of[-.38,.38])for(const z of[-.22,.22])box(.04,.44,.04,steel,1.38+x,-.81,.1+z);
  box(.56,.03,.16,dark,1.31,-.515,.12);
  const spare={};
  for(const [kind,x] of[['belt',1.2],['chain',1.56]]){const s=new T.Group();s.position.set(x,-.48,-.05);s.rotation.x=-Math.PI/2+.25;rig.add(s);
   if(kind==='belt'){const o=new T.Mesh(new T.TorusGeometry(.12,.016,6,32),beltM);o.scale.set(1.2,.7,1);s.add(o)}
   else{const lg=new T.BoxGeometry(.028,.012,.028);for(let k=0;k<36;k++){const a=k/36*Math.PI*2,l=new T.Mesh(lg,chainM);l.position.set(Math.cos(a)*.14,Math.sin(a)*.09,0);l.rotation.z=a+Math.PI/2;s.add(l)}}
   s.add(new T.Mesh(new T.BoxGeometry(.36,.26,.08),new T.MeshBasicMaterial({visible:false}))); // a bigger click target
   s.traverse(q=>{q.userData.part='spare';q.userData.kind=kind;q.userData.root=s});spare[kind]=s}
  // the 4 bolts
  const bolts=BOLT.map(([x,y],k)=>{const o=new T.Group();o.position.set(x,y,COV.z);rig.add(o);
   const h=cylZ(.034,.03,steel,0,0,.02,o,6);cylZ(.042,.006,steel,0,0,.003,o);
   const pick=new T.Mesh(new T.SphereGeometry(.07,8,6),new T.MeshBasicMaterial({visible:false}));pick.position.z=.02;o.add(pick); // a bigger click target
   const b={k,o,st:'in',t:0,home:o.position.clone()};o.traverse(q=>q.userData.bolt=b);return b});
  // what's wrong: random, never the same as last time; later shifts (and chat) two at once
  let n=1+((sh>=2&&Math.random()<Math.min(.85,.3*(sh-1)))?1:0)+(hard?1:0);n=Math.min(n,3);
  let ks,sig,tries=0;do{ks=[...KINDS].sort(()=>Math.random()-.5).slice(0,n).sort();sig=ks.join('+')}while(sig===lastSig&&tries++<20);
  if(MINI.motor.force){ks=MINI.motor.force;MINI.motor.force=null;sig=ks.join('+')} // (headless tests: pick the problems)
  lastSig=sig;
  const drive=Math.random()<.5?'belt':'chain';
  const probs=ks.map(k=>({k,st:0,done:false}));
  const g={rig,ph:'bolts',t:0,bolts,cover,coup,pulA,pulB,fan,lamp,rst,spare,probs,drive,msg:'',msgT:0,shk:0,wrong:0,cam:ctx.cam,sc,run:0,mats:{beltM,chainM}};
  // the drive loop: intact, or snapped (hanging) with the spare needed
  const dm=drive==='belt'?beltM:chainM;
  if(probOf(g,'belt')){g.brokenG=driveMesh(drive,true,dm);rig.add(g.brokenG);tag(g.brokenG,'broken');g.newG=driveMesh(drive,false,dm);tag(g.newG,'motor')} // (the new one goes on the pulleys once it's fitted: hidden meshes still take clicks)
  else{g.newG=driveMesh(drive,false,dm);rig.add(g.newG);tag(g.newG,'motor')}
  if(probOf(g,'coupling')){coup.position.x-=.035;coup.rotation.z=.22} // backed off along the shaft and cocked
  if(probOf(g,'debris')){const cap=Math.random()<.5;let o;
   if(cap){o=cylZ(.055,.06,MM('#f4f6f7',{roughness:.45,metalness:0}),0,0,0,rig);o.rotation.set(.5,.3,0)}
   else{o=new T.Mesh(new T.IcosahedronGeometry(.08,1),MM('#dfe9ef',{transparent:true,opacity:.75,roughness:.3,metalness:0}));o.scale.set(1.4,.7,.9);rig.add(o);
    const p=o.geometry.attributes.position;for(let k=0;k<p.count;k++)p.setXYZ(k,p.getX(k)*rr(.7,1.3),p.getY(k)*rr(.7,1.3),p.getZ(k)*rr(.7,1.3));o.geometry.computeVertexNormals()}
   o.position.set(DB.x-.13,DB.y-.12,.1);o.userData.part='debris';g.debris=o;g.debName=cap?'A Cap':'Shrink Wrap'}
  if(probOf(g,'reset'))rst.position.z=.035; // popped out
  ctx.cam.position.set(.35,.3,3.2);ctx.cam.lookAt(.35,.02,0);
  return g},
 update(g,dt){
  g.t+=dt;if(g.msgT>0)g.msgT-=dt;
  const cam=g.cam,need=1.8/(Math.tan(19*Math.PI/180)*cam.aspect);cam.position.z=Math.max(3.2,need);cam.lookAt(.35,.02,0);
  if(g.shk>0){g.shk-=dt;g.rig.position.x=g.shk>0?Math.sin(g.shk*70)*.012:0}
  // bolts
  for(const b of g.bolts){const o=b.o;
   if(b.st==='out1'){b.t+=dt/.38;const e=Math.min(1,b.t);o.rotation.z=-e*Math.PI*5;o.position.z=b.home.z+e*.07;if(e>=1){b.st='fly';b.t=0;b.p0=o.position.clone()}}
   else if(b.st==='fly'){b.t+=dt/.3;const e=Math.min(1,b.t),a=ease(e);o.position.lerpVectors(b.p0,TRAY(b.k),a);o.position.y+=Math.sin(e*Math.PI)*.25;if(e>=1)b.st='tray'}
   else if(b.st==='in1'){b.t+=dt/.25;const e=Math.min(1,b.t),a=ease(e),to=b.home.clone();to.z+=.07;o.position.lerpVectors(b.p0,to,a);o.position.y+=Math.sin(e*Math.PI)*.2;if(e>=1){b.st='in2';b.t=0}}
   else if(b.st==='in2'){b.t+=dt/.38;const e=Math.min(1,b.t);o.rotation.z=-(1-e)*Math.PI*5;o.position.z=b.home.z+(1-e)*.07;if(e>=1){b.st='in';o.position.copy(b.home);o.rotation.z=0}}}
  if(g.ph==='bolts'&&g.bolts.every(b=>b.st==='fly'||b.st==='tray')){g.ph='cover';msg(g,'Bolts Out: Lift The Cover')}
  if(g.ph==='screw'&&g.bolts.every(b=>b.st==='in')){g.ph='run';g.t=0}
  // the cover: up and off onto the floor in front, and back
  const aside=(c,a)=>{c.position.set(-.5*a,(-1.0+.1)*a+Math.sin(a*Math.PI)*.35,.75*a);c.rotation.x=-1.5*a;c.rotation.z=.12*a}; // set down flat on the floor in front, to the left
  if(g.ph==='lift'){g.t+=dt/.4;const a=ease(Math.min(1,g.t));aside(g.cover,a);if(g.t>=1){g.ph='fix';msg(g,g.probs.length>1?'Find What\'s Wrong: '+g.probs.length+' Problems':'Find What\'s Wrong')}}
  if(g.ph==='place'){g.t+=dt/.4;const a=ease(Math.min(1,g.t));aside(g.cover,1-a);
   if(g.t>=1){g.ph='screw';g.t=0;for(const b of g.bolts)b.o.position.copy(TRAY(b.k));msg(g,'Screw The Bolts Back In')}}
  // problems
  const pb=probOf(g,'belt')||g.probs.find(p=>p.k==='belt');
  if(g.brokenG&&g.brokenG.userData.fall!==undefined&&g.brokenG.visible){const u=g.brokenG.userData;u.fall+=dt;g.brokenG.position.y=-u.fall*u.fall*3;g.brokenG.position.z=u.fall*.6;if(u.fall>.6){drop(g,g.brokenG);g.brokenG.visible=false}}
  if(pb&&pb.st===2&&!pb.done){const s=g.spare[g.drive],u=s.userData;u.fly+=dt/.4;const e=Math.min(1,u.fly),a=ease(e);
   s.position.lerpVectors(u.p0,new T.Vector3((DA.x+DB.x)/2,(DA.y+DB.y)/2,DA.z),a);s.position.y+=Math.sin(e*Math.PI)*.3;s.rotation.x=u.r0.x*(1-a);
   if(e>=1){drop(g,s);s.visible=false;g.rig.add(g.newG);pb.done=true;msg(g,g.drive==='belt'?'New Belt On':'New Chain On')}}
  const pc=g.probs.find(p=>p.k==='coupling');
  if(pc&&pc.st===1&&!pc.done){g.coupT+=dt/.5;const e=Math.min(1,g.coupT),a=ease(e);g.coup.position.x=-.3-.035*(1-a);g.coup.rotation.z=.22*(1-a);g.coup.rotation.x=a*Math.PI*2;if(e>=1){pc.done=true;msg(g,'Coupling Tightened')}}
  const pd=g.probs.find(p=>p.k==='debris');
  if(pd&&pd.st===1&&!pd.done){g.debT+=dt/.4;const e=Math.min(1,g.debT),o=g.debris;o.position.x+=dt*1.2;o.position.y+=dt*(1.2-e*3);o.position.z+=dt*1.4;o.rotation.x+=dt*8;if(e>=1){drop(g,o);o.visible=false;pd.done=true;msg(g,`Pulled Out ${g.debName}`)}}
  if(g.resetIn&&g.rst.position.z>.0)g.rst.position.z=Math.max(0,g.rst.position.z-dt*.3);
  if(g.ph==='fix'&&g.probs.every(p=>p.done)){g.ph='close';msg(g,'Fixed: Put The Cover Back On')}
  // running again: lamp green, the drive turns, then it finishes itself
  const ok=g.ph==='run';g.lamp.material.color.set(ok?'#27d14a':g.probs.some(p=>p.k==='reset'&&!p.done)?(Math.floor(g.t*3)%2?'#ff2a1a':'#4a0905'):'#7a1a10');
  if(ok){g.run+=dt;g.pulA.rotation.z-=dt*14;g.pulB.rotation.z-=dt*14*RA/RB;g.fan.rotation.x+=dt*20;g.coup.rotation.x+=dt*14;
   if(g.run>1.1&&MG.phase==='play')mgFinish()}
  if(g.ph!==g.lastPh){g.lastPh=g.ph;mgPanel()}
  const m=document.getElementById('motM');if(m)m.textContent=g.msgT>0?g.msg:''},
 click(g,obj){const u=obj.userData;
  if(u.bolt){if(g.ph==='fix')return nope(g);return boltAct(g,u.bolt.k)}
  if(u.part==='cover')return coverAct(g);
  if(['broken','spare','coupling','debris','reset','motor'].includes(u.part))return fixClick(g,u)},
 act(g,name,n){
  if(name==='key'){if(n<=3)boltAct(g,n);else if(n===4)coverAct(g);return}
  if(name==='bolt')nextBolt(g);else if(name==='cover')coverAct(g)},
 panel(g){
  const m='<p id="motM" style="min-height:1.3em;color:#ffd21f;font-weight:700;margin:4px 0"></p>';
  const left=g.bolts.filter(b=>b.st==='in').length,tr=g.bolts.filter(b=>b.st==='tray').length;
  if(g.ph==='bolts')return `<h3>Conveyor Motor</h3><p>Unscrew The 4 Guard Bolts (Click Them, Or 1–4). ${left} Left.</p>${m}<button data-act="bolt">Unscrew A Bolt</button> <button data-act="cover">Lift Cover (5)</button>`;
  if(g.ph==='cover'||g.ph==='lift')return `<h3>Conveyor Motor</h3><p>Lift The Cover Off (Click It, Or 5).</p>${m}<button data-act="cover">Lift Cover (5)</button>`;
  if(g.ph==='fix'){const n=g.probs.length;return `<h3>Conveyor Motor</h3><p>Find What's Wrong And Fix It${n>1?` (${n} Problems)`:''}. Click The Part.</p>${m}`}
  if(g.ph==='close'||g.ph==='place')return `<h3>Conveyor Motor</h3><p>Put The Cover Back On (Click It, Or 5).</p>${m}<button data-act="cover">Cover On (5)</button>`;
  if(g.ph==='screw')return `<h3>Conveyor Motor</h3><p>Screw The 4 Bolts Back In (Click Them, Or 1–4). ${tr} Left.</p>${m}<button data-act="bolt">Screw In A Bolt</button>`;
  return `<h3>Conveyor Motor</h3><p>Motor Running!</p>${m}`},
 canFinish(g){return g.ph==='run'},
 leave(g){return 'Left the conveyor motor. It stays down until you come back and fix it.'},
 finish(g){
  const NAME={belt:g.drive==='belt'?'Replaced The Snapped Drive Belt':'Replaced The Snapped Drive Chain',coupling:'Tightened The Loose Coupling',debris:`Pulled ${g.debName||'Debris'} Out Of The Drive`,reset:'Reset The Tripped Thermal Overload'};
  const lines=g.probs.map(p=>({ok:true,text:NAME[p.k]}));
  lines.push({ok:true,text:'Cover Back On, 4 Bolts Tight'});
  if(g.wrong)lines.push({ok:false,text:`${g.wrong} Wrong Click${g.wrong>1?'s':''} (No Cost)`});
  motorFixed('');
  return {title:'Motor Running Again!',good:true,lines}}
};
}
