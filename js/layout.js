// Shift Lead 2/7: layout presets, saved station positions (shiftlead.layout), map->world units, conveyor path
// Positions are in a 1000x620 map. Order is ST order. The washer's four sections (WASH) always sit in a
// straight row, WSTEP apart, so they form one long machine; fixWasher() enforces that.
// The unload robot (first) and the load robot (last) sit along one rack conveyor (rackPath below).
// The filler sits right at the washer's exit, so bottles run straight out of the washer into it (Justin).
// 'Real line' is Justin's real line, from his hand-drawn top-down map (Dec 2026): robots along the bottom on the rack
// conveyor, the empty side snaking up the left (decapper, sniffer, leak tester, visual), the washer across the top,
// the filler down the right with the capper at its exit and the kickout lane on the inside, then a U into the load
// robot. Its belt bends come from PRESET_WAYS below. The other presets are the older made-up layouts.
const PRESETS={
 'Real line':[[520,550],[265,430],[250,310],[100,180],[230,60],[410,60],[510,60],[610,60],[710,60],[800,150],[800,240],[800,320],[750,550]],
 'Loop':[[80,530],[80,320],[80,110],[220,110],[360,110],[500,110],[600,110],[700,110],[800,110],[920,110],[920,290],[920,420],[340,530]],
 'Snake':[[80,90],[240,90],[400,90],[560,90],[720,90],[900,160],[900,260],[900,360],[900,460],[900,560],[700,560],[500,560],[80,310]],
 'Two rows':[[120,150],[290,150],[460,150],[630,150],[800,150],[700,450],[600,450],[500,450],[400,450],[270,450],[270,560],[190,560],[120,450]]
};
// the Real line from before the visual window was turned to face the same way as the washer (Dec 2026): a saved copy
// is swapped for the new version
const PREVIS_PRESETS={
 'Real line':[[520,550],[265,430],[250,310],[100,180],[240,120],[410,60],[510,60],[610,60],[710,60],[800,150],[800,240],[800,320],[750,550]]
};
// presets from before the filler was moved to the washer exit (13 stations): a saved copy is swapped for the new version
const PREFILL_PRESETS={
 'Loop':[[80,530],[80,320],[80,110],[230,110],[380,110],[520,110],[620,110],[720,110],[820,110],[920,320],[920,530],[740,530],[340,530]],
 'Snake':[[80,90],[240,90],[400,90],[560,90],[720,90],[900,160],[900,260],[900,360],[900,460],[720,540],[720,310],[500,310],[80,310]]
};
// presets from before the robot was split in two (12 stations), and from before the reject lane (11 stations):
// a saved copy of one of these is swapped for the new version
const PREROBOT_PRESETS={
 'Loop':[[80,530],[80,320],[80,110],[230,110],[380,110],[520,110],[620,110],[720,110],[820,110],[920,320],[920,530],[740,530]],
 'Snake':[[80,90],[240,90],[400,90],[560,90],[720,90],[900,160],[900,260],[900,360],[900,460],[720,540],[720,310],[500,310]],
 'Two rows':[[120,150],[290,150],[460,150],[630,150],[800,150],[700,450],[600,450],[500,450],[400,450],[230,450],[120,330],[120,240]]
};
const PREREJ_PRESETS=Object.fromEntries(Object.entries(PREROBOT_PRESETS).map(([k,v])=>[k,v.slice(0,-1)]));
// presets from before the washer became one machine: a saved copy of one of these is swapped for the new version
const OLD_PRESETS={
 'Loop':[[80,530],[80,320],[80,110],[250,110],[420,110],[590,110],[760,110],[920,110],[920,320],[920,530],[500,530]],
 'Snake':[[80,90],[250,90],[420,90],[590,90],[760,90],[920,90],[920,310],[700,310],[480,310],[260,310],[260,530]],
 'Two rows':[[70,150],[210,150],[350,150],[490,150],[630,150],[770,150],[910,150],[910,450],[700,450],[490,450],[280,450]]
};
// Belt waypoints: the corners the belt runs through between one station and the next. ways[i] is for the run from
// station i to station i+1: null = automatic L-shaped run, [] = straight, [[x,y],...] = through those points. Corners
// at waypoints are drawn as rounded bends. A preset without an entry here uses automatic runs everywhere.
const PRESET_WAYS={
 'Real line':{
  0:[[130,550],[130,430]],            // unload robot: out to the left, up into the decapper row
  1:[[400,430],[400,310]],            // decapper -> sniffer: S-bend
  2:[[100,310]],                      // sniffer -> leak tester: left, then up the left side
  3:[[100,60]],                       // leak tester -> visual: up the far left, then right through the visual window
  4:[],                               // visual -> washer: straight on into the washer's end (the window faces the same way as the washer)
  8:[[800,60]],                       // washer exit: turn down into the filler
  11:[[800,400],[700,400],[700,445],[750,445]] // after the kickout: a U, then straight down into the load robot
 }
};
const noWays=()=>Array(ST.length-1).fill(null);
const waysOf=name=>{const w=noWays(),o=PRESET_WAYS[name]||{};for(const k in o)w[k]=o[k].map(p=>[...p]);return w};
// the ways for a station layout: a preset's own when it is exactly that preset, otherwise automatic everywhere
const waysFor=p=>{const k=Object.keys(PRESETS).find(k=>JSON.stringify(PRESETS[k])===JSON.stringify(p));return k?waysOf(k):noWays()};
// Visual window direction (visD): the way bottles run through it on the map ([1,0] right, [0,1] down, [-1,0] left,
// [0,-1] up), or null = it just follows its belt (older layouts). Belts laid automatically run in and out of it along
// that direction (buildPath). "Turn visual" in the editor turns it a quarter turn. Saved as v in the layout save.
const PRESET_VIS={'Real line':[1,0]}; // the real line: same way as the washer (Justin)
// ---------- tighter line (Justin, Dec 19 2026: "the line is really wide … everything brought in a little bit, the exact
// same layout") ----------
// tightP pulls a map point in by TIGHT_K without changing the layout's shape: the washer row and everything right of
// the washer's start stay put across (x >= TIGHT_X0 unchanged; left of it moves toward it), and everything below the
// filler moves up toward it (y <= TIGHT_Y0 unchanged). Machine sizes and the washer's length don't change, only the
// belt runs between them get shorter. The old line stays as the preset 'Real line (wide)'; a save made before this is
// tightened once (save flag t) and its old copy kept under shiftlead.layout.wide. Old file: backup/layout.before-tighten.js.
// Vertically only the strip below TIGHT_Y0 (the robots' rack line and the long run up from the unload robot) comes
// up, by TIGHT_KY: squeezing the reject lane's leg instead pushed the crossover stairs into the U-bend's dead-end pocket.
const TIGHT_K=.85,TIGHT_X0=410,TIGHT_Y0=400,TIGHT_KY=.6;
const tightP=q=>[Math.round((q[0]<TIGHT_X0?TIGHT_X0-(TIGHT_X0-q[0])*TIGHT_K:q[0])*2)/2,Math.round((q[1]>TIGHT_Y0?TIGHT_Y0+(q[1]-TIGHT_Y0)*TIGHT_KY:q[1])*2)/2];
PRESETS['Real line (wide)']=PRESETS['Real line'];PRESET_WAYS['Real line (wide)']=PRESET_WAYS['Real line'];PRESET_VIS['Real line (wide)']=PRESET_VIS['Real line'];
PRESETS['Real line']=PRESETS['Real line (wide)'].map(tightP);
PRESET_WAYS['Real line']=Object.fromEntries(Object.entries(PRESET_WAYS['Real line (wide)']).map(([k,v])=>[k,v.map(tightP)]));
// Justin, Dec 20 2026 (the tighter 'Real line' only; 'Real line (wide)' keeps the old shape):
// - the decapper and the sniffer sit in the middle of the short vertical leg of their U-bends on the left side, running
//   up, each with a full bend's room clear of its footprint (the Us made taller and wider for them: decapper row
//   418 -> 340, sniffer row 310 -> 224, leak tester 180 -> 140, so its top bend is a little tighter);
// - the reject lane moved down from the capper (320 -> 380, then 370: about the middle between the capper and the load
//   robot's cell, Justin) so there's room for the crossover stairs on its capper side
//   with the full walking gap (stairSpot, ST_GAP) and for the reject bucket on its far side (buildRBin); the belt then
//   runs straight down into the load robot (moved right under it, 750 -> 800; the tight U after the kickout is gone:
//   it left no floor for the bucket).
{const P=PRESETS['Real line'],W=PRESET_WAYS['Real line'];
 P[IX.decap]=[172,415];P[IX.sniff]=[401.5,282];P[IX.leak]=[146.5,140];P[IX.rej]=[800,370];P[IX.load]=[800,490];
 W[0]=[[172,490]];                     // unload robot: out to the left, then up into the decapper
 W[1]=[[172,340],[401.5,340]];         // decapper -> up, right, up into the sniffer
 W[2]=[[401.5,224],[146.5,224]];       // sniffer -> up, left, up into the leak tester
 W[11]=[]}                             // after the kickout: straight down into the load robot
{const o=PRESETS,ord=['Real line','Real line (wide)',...Object.keys(o).filter(k=>!/^Real line/.test(k))],c={};ord.forEach(k=>c[k]=o[k]);for(const k in o)delete o[k];Object.assign(o,c)} // button order: Real line, Real line (wide), then the old ones
const visOf=name=>PRESET_VIS[name]?[...PRESET_VIS[name]]:null;
const visFor=p=>{const k=Object.keys(PRESETS).find(k=>JSON.stringify(PRESETS[k])===JSON.stringify(p));return k?visOf(k):null};
const validV=v=>Array.isArray(v)&&v.length===2&&Math.abs(v[0])+Math.abs(v[1])===1&&v.every(x=>x===0||x===1||x===-1);
const isAx=v=>Array.isArray(v)&&v.length===2&&Math.abs(v[0])+Math.abs(v[1])===1&&v.every(x=>x===0||x===1||x===-1);
const validD=d=>Array.isArray(d)&&d.length===ST.length&&d.every((v,i)=>ST[i].wash?true:isAx(v)); // per-machine directions (washer sections: ignored)
const validW=w=>Array.isArray(w)&&w.length===ST.length-1&&w.every(g=>g===null||(Array.isArray(g)&&g.every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite))));
const WSTEP=100; // map units per washer section (5 m)
// washer direction: [1,0] right, [0,1] down, [-1,0] left, [0,-1] up (in map space)
function washerAxis(p){const a=p[WASH[0]],b=p[WASH[WASH.length-1]],dx=b[0]-a[0],dy=b[1]-a[1];
 return Math.abs(dx)>=Math.abs(dy)?[dx<0?-1:1,0]:[0,dy<0?-1:1]}
// lay the four sections in a straight row from anchor along axis, kept inside the map
function setWasher(p,anchor,axis){
 const n=WASH.length,len=(n-1)*WSTEP,sn=v=>Math.round(v/10)*10;
 let x=anchor[0],y=anchor[1];
 const ex=x+axis[0]*len,ey=y+axis[1]*len;
 const fit=(v,e,lo,hi)=>{const mn=Math.min(v,e),mx=Math.max(v,e);return mn<lo?v+(lo-mn):mx>hi?v-(mx-hi):v};
 x=sn(fit(x,ex,60,940));y=sn(fit(y,ey,50,570));
 WASH.forEach((i,k)=>{p[i]=[x+axis[0]*WSTEP*k,y+axis[1]*WSTEP*k]});
 return p}
const fixWasher=p=>setWasher(p,p[WASH[0]],washerAxis(p));
let pos=PRESETS['Real line'].map(p=>[...p]),ways=waysOf('Real line'),visD=visOf('Real line');
// a layout code is valid with every station, or with one or two less (saved before the load robot / the reject lane existed; migrateL adds them)
const validL=a=>Array.isArray(a)&&a.length>=ST.length-2&&a.length<=ST.length&&a.every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite));
// old layouts had no reject lane: put it on the old capper -> robot belt, 40% of the way along (the belt goes sideways first, then up/down)
function addRej(p){const A=p[IX.cap],B=p[0],C=[B[0],A[1]],l1=Math.abs(C[0]-A[0]),l2=Math.abs(B[1]-C[1]),d=.4*(l1+l2),sn=v=>Math.round(v/10)*10;
 const q=d<=l1?[A[0]+Math.sign(C[0]-A[0])*d,A[1]]:[C[0],C[1]+Math.sign(B[1]-C[1])*(d-l1)];
 p.splice(IX.rej,0,[sn(q[0]),sn(q[1])]);return p}
// old layouts had one robot (start and end of the loop): it becomes the unload robot, and the load robot goes on the
// last straight piece of the old reject -> robot belt, up to 11 m from the unload robot, so both sit on one rack conveyor
function addLoad(p){const A=p[IX.rej],B=p[0],C=[B[0],A[1]],sn=v=>Math.round(v/10)*10;
 const P=Math.hypot(C[0]-B[0],C[1]-B[1])>.5?C:A,len=Math.hypot(P[0]-B[0],P[1]-B[1]);
 if(len<1){p.push([sn(B[0]+(B[0]<500?220:-220)),B[1]]);return p}
 const d=Math.min(220,len*.7);p.push([sn(B[0]+(P[0]-B[0])/len*d),sn(B[1]+(P[1]-B[1])/len*d)]);return p}
// load a saved layout; old saves are migrated (old preset -> new preset, otherwise the washer is straightened
// and a missing reject lane / load robot is added)
function migrateL(l){const same=o=>Object.keys(o).find(k=>JSON.stringify(o[k])===JSON.stringify(l));
 const old=same(OLD_PRESETS)||same(PREREJ_PRESETS)||same(PREROBOT_PRESETS)||same(PREFILL_PRESETS)||same(PREVIS_PRESETS);if(old)return PRESETS[old].map(p=>[...p]);
 l=l.map(p=>[...p]);if(l.length===ST.length-2)addRej(l);if(l.length===ST.length-1)addLoad(l);
 return fixWasher(l)}
// A layout code / save is either the plain station list (older saves, layouts with no bends) or {p: stations, w: ways,
// v: visual window direction}. Returns {p, w, v} or null when it isn't a layout. A layout without v (saved before the
// visual window could be turned) gets the preset's direction if it is a preset, otherwise null (follows its belt).
function readL(l){
 if(validL(l)){const p=migrateL(l);return {p,w:waysFor(p),v:visFor(p),d:null,n:null}}
 if(l&&typeof l==='object'&&validL(l.p)){const p=migrateL(l.p),kept=JSON.stringify(p)===JSON.stringify(l.p);
  const w=validW(l.w)&&kept?l.w.map((g,i)=>WASH.includes(i)&&i!==WASH[WASH.length-1]?null:g&&g.map(q=>[...q])):waysFor(p); // no bends inside the washer
  const v=kept&&l.v===null?null:kept&&validV(l.v)?[...l.v]:visFor(p);
  const d=kept&&validD(l.d)?l.d.map((x,i)=>ST[i].wash?null:[...x]):null,n=kept&&d&&isAx(l.n)?[...l.n]:null; // none: worked out from the belts (deriveDirs)
  return {p,w,v,d,n}}
 return null}
const codeL=()=>{ensureDirs();return {p:pos,w:ways,v:visD,d:dirs,n:rackN}};
// put a layout in place (a preset, a pasted code, an undo step); without directions it gets them from its belts
function setLayout(r){pos=r.p.map(p=>[...p]);ways=r.w.map(g=>g&&g.map(q=>[...q]));visD=r.v?[...r.v]:null;
 dirs=r.d?r.d.map(x=>x&&[...x]):null;rackN=r.n?[...r.n]:null;ensureDirs()}
// The save is {p,w,v,r}. r = LRESET marks a save made after the last forced reset. Justin's saved layout got scrambled
// (Dec 2026), so every save without the current mark is dropped once and the game starts on 'Real line' (his line
// sketch, decapper on the straight after the corner); from then on whatever he builds is kept. Bump LRESET to force
// another one-time reset. Layout codes (copy / paste) don't need r.
const LRESET=4;
const saveL=()=>{try{localStorage.setItem(LSAVE,JSON.stringify({p:pos,w:ways,v:visD,d:dirs,n:rackN,r:LRESET,t:1}))}catch(e){}};
try{const l=JSON.parse(localStorage.getItem(LSAVE));
 // a save from before the tighter line: keep a copy, pull it in once (tightP above), save it with t:1
 if(l&&l.r===LRESET&&!l.t&&validL(l.p)){try{localStorage.setItem(LSAVE+'.wide',JSON.stringify(l))}catch(e){}
  l.p=l.p.map(tightP);if(Array.isArray(l.w))l.w=l.w.map(g=>g&&g.map(tightP));l.t=1;
  const r=readL(l);if(r){pos=r.p;ways=r.w;visD=r.v;dirs=r.d;rackN=r.n;saveL()}}
 else if(l&&l.r===LRESET){const r=readL(l);if(r){pos=r.p;ways=r.w;visD=r.v;dirs=r.d;rackN=r.n}}
 else if(l)saveL()}catch(e){}                                                // older save: back to the Real line, once
// moving a station in the editor drops the bends on the belts into and out of it (they go back to automatic runs)
const dropWays=i=>{if(i>0)ways[i-1]=null;if(i<ST.length-1)ways[i]=null};
const wx=x=>(x-500)/20,wz=y=>(y-310)/20;
// ---------- path ----------
let segs=[],pp=[],Ltot=1,inSg=1;
const BEND=30; // radius of a belt bend, map units (1.5 m)
// The leak tester and the filler take bottles off the line at their infeed door and put them back at their outfeed door,
// SLOT_SPAN map units (SLOT.HL, 2.8 m, in parts.js) either side of their middle. The belt must run dead straight over that
// whole length, or bottles would leave / rejoin on a bend, off to the side of the doors (Justin, Dec 2026).
const SLOT_SPAN=56,slotM=i=>i>=0&&i<ST.length&&(ST[i].k==='leak'||ST[i].k==='fill');
function buildPath(){
 if((!dirs||!rackN)&&!buildPath.der){buildPath.der=1;try{deriveDirs()}finally{buildPath.der=0}} // a layout without directions gets them once
 segs=[];pp=[];let s=0;
 let inW=false; // true while laying belt that runs inside the washer housing (no belt model drawn there)
 const add=(a,b,bend)=>{const len=Math.hypot(b[0]-a[0],b[1]-a[1]);if(len>.5){segs.push({a,b,s0:s,len,inW,bend:!!bend});s+=len}};
 const horiz=washerAxis(pos)[1]===0,first=WASH[0],last=WASH[WASH.length-1];
 // lay a run through points q (station, corners..., station); every corner is rounded into a bend (a few short
 // pieces along a curve), so belts sweep round like the real side-flexing ones. Stations are never rounded.
 const lay=(q,pa=0,pb=0)=>{q=q.filter((p,k)=>k===0||Math.hypot(p[0]-q[k-1][0],p[1]-q[k-1][1])>.5);
  // drop in-between points that sit on a straight line (a stub ending on the way to a corner), so bends get full size
  q=q.filter((p,k)=>{if(k===0||k===q.length-1)return true;const a=q[k-1],b=q[k+1],u=[p[0]-a[0],p[1]-a[1]],v=[b[0]-p[0],b[1]-p[1]];
   return Math.abs(u[0]*v[1]-u[1]*v[0])>.01*Math.hypot(...u)*Math.hypot(...v)||u[0]*v[0]+u[1]*v[1]<0});
  let cur=q[0];
  for(let k=1;k<q.length;k++){const P=q[k];
   if(k===q.length-1){add(cur,P);break}
   const N=q[k+1],l1=Math.hypot(P[0]-q[k-1][0],P[1]-q[k-1][1]),l2=Math.hypot(N[0]-P[0],N[1]-P[1]);
   const u1=[(P[0]-q[k-1][0])/l1,(P[1]-q[k-1][1])/l1],u2=[(N[0]-P[0])/l2,(N[1]-P[1])/l2];
   const ang=Math.acos(Math.max(-1,Math.min(1,u1[0]*u2[0]+u1[1]*u2[1])));
   if(ang<.05){continue}                                      // straight on: no corner here
   let t=Math.min(BEND*Math.tan(ang/2),l1/2,l2/2);            // how far back from the corner the bend starts
   if(k===1&&pa)t=Math.max(0,Math.min(t,l1-pa));if(k===q.length-2&&pb)t=Math.max(0,Math.min(t,l2-pb)); // keep a leak tester / filler straight
   const T1=[P[0]-u1[0]*t,P[1]-u1[1]*t],T2=[P[0]+u2[0]*t,P[1]+u2[1]*t];
   add(cur,T1);let prev=T1;const n=8; // 8 short pieces per bend: the chain conveyors read as smooth curves
   for(let j=1;j<=n;j++){const v=j/n,a=(1-v)*(1-v),b=2*(1-v)*v,c=v*v; // curve through T1 (pulled toward P) to T2
    const B=[a*T1[0]+b*P[0]+c*T2[0],a*T1[1]+b*P[1]+c*T2[1]];add(prev,B,true);prev=B}
   cur=T2}};
 // the bottle line runs from the unload robot (s=0) to the load robot (s=Ltot); there is no bottle belt back from
 // the load robot to the unload robot (the racks carry them, on the rack conveyor)
 const D=dirs; // null only while working out the directions of a layout that has none yet (deriveDirs)
 ST.forEach((_,i)=>{pp[i]=s;if(i===ST.length-1)return;const A=pos[i],B=pos[i+1];
  inW=WASH.includes(i)&&i!==last;
  if(inW){lay([A,B]);return}                                   // between washer sections, inside the housing
  const w=ways[i],pa=slotM(i)?SLOT_SPAN+2:0,pb=slotM(i+1)?SLOT_SPAN+2:0;
  if(D){                                                       // every machine has its own direction (Dec 2026)
   const dA=dirAt(i),dB=dirAt(i+1),a0=stubFor(i),b0=stubFor(i+1);
   const dot=(u,v)=>u[0]*v[0]+u[1]*v[1],AB=[B[0]-A[0],B[1]-A[1]];
   if(w&&w.length){                                            // the layout's own corners, with straight stubs out of A / into B
    const f=w[0],l=w[w.length-1],sa=Math.min(a0,Math.max(0,dot([f[0]-A[0],f[1]-A[1]],dA)*.5)),sb=Math.min(b0,Math.max(0,dot([B[0]-l[0],B[1]-l[1]],dB)*.5));
    lay([A,[A[0]+dA[0]*sa,A[1]+dA[1]*sa],...w,[B[0]-dB[0]*sb,B[1]-dB[1]*sb],B],pa,pb);return}
   const cr=AB[0]*dA[1]-AB[1]*dA[0];
   if(dA[0]===dB[0]&&dA[1]===dB[1]&&Math.abs(cr)<1&&dot(AB,dA)>0){lay([A,B]);return} // straight on, in line
   lay(route(A,dA,a0,B,dB,b0,pa?pa+BEND:0,pb?pb+BEND:0),pa,pb);return}
  if(w){lay([A,...w,B]);return}
  // (only while deriving directions for an older layout) the old automatic runs: a visual window with a set
  // direction (visD) gets straight stubs, everything else an L-shaped run
  const V=IX.vis;
  if(visD&&(i===V||i+1===V)){const dB=i+1===V?visD:i+1===first?washerAxis(pos):null;lay(route(A,i===V?visD:null,70,B,dB,70));return}
  let C=[B[0],A[1]];
  if(i+1===first&&horiz)C=[A[0],B[1]];
  if(i===last&&!horiz)C=[A[0],B[1]];
  if(i===ST.length-2){const U=pos[0];C=Math.abs(B[0]-U[0])>=Math.abs(B[1]-U[1])?[A[0],B[1]]:[B[0],A[1]]}
  lay([A,C,B])});
 Ltot=s;
 // which way round the loop goes (closing it from the load robot back to the unload robot): +1 = the inside of the
 // loop is on the right of the bottles' travel as seen on the map, -1 = on the left
 const q=segs.map(g=>g.a).concat(segs.length?[segs[segs.length-1].b]:[]);let A2=0;
 q.forEach((p,k)=>{const n=q[(k+1)%q.length];A2+=p[0]*n[1]-n[0]*p[1]});inSg=A2>=0?1:-1;
}
// Machine directions (Justin, Dec 2026): every machine has its own direction, dirs[i] = the way bottles run through it
// on the map ([1,0] right, [0,1] down, [-1,0] left, [0,-1] up; robots: the way their belt runs, out of the unload
// robot / into the load robot). The washer's four sections take the washer's own axis. Moving a machine never turns
// another one: the belts reroute between them, with a straight stub out of every machine and into the next (stubFor:
// long enough for the machine's own straight run, e.g. the leak tester / filler infeed) and a route between the stubs
// that never doubles back. The editor's rotate handle turns one machine a quarter turn (main.js rotateSt).
// rackN: the way from the robots to their rack conveyor (stored, so moving a machine never flips it).
let dirs=null,rackN=null;
const axisOf=v=>Math.abs(v[0])>=Math.abs(v[1])?[v[0]<0?-1:1,0]:[0,v[1]<0?-1:1];
const dirAt=i=>ST[i].wash?washerAxis(pos):dirs&&dirs[i]?dirs[i]:[1,0];
const STUB={unload:60,load:60,decap:50,sniff:40,leak:90,fill:90,vis:70,cap:36,rej:30};
const stubFor=i=>ST[i].wash?70:STUB[ST[i].k]||50;
// a belt route from A (leaving along dA) to B (arriving along dB): straight stubs, then the shortest of a few L / Z / U
// shapes between them that never turns straight back on itself
function route(A,dA,sa,B,dB,sb,ma=0,mb=0){ // ma / mb: the shortest the stub may get (leak tester / filler)
 const AB=[B[0]-A[0],B[1]-A[1]],dot=(u,v)=>u[0]*v[0]+u[1]*v[1];
 if(dA){const al=dot(AB,dA);if(al>0)sa=Math.max(ma,Math.min(sa,Math.max(14,al*.4)))}
 if(dB){const al=dot(AB,dB);if(al>0)sb=Math.max(mb,Math.min(sb,Math.max(14,al*.4)))}
 const a=dA?[A[0]+dA[0]*sa,A[1]+dA[1]*sa]:A,b=dB?[B[0]-dB[0]*sb,B[1]-dB[1]*sb]:B;
 const ms=[(a[1]+b[1])/2,a[1]+60,a[1]-60,b[1]+60,b[1]-60],mx=[(a[0]+b[0])/2,a[0]+60,a[0]-60,b[0]+60,b[0]-60];
 const cands=[[[b[0],a[1]]],[[a[0],b[1]]],...ms.map(y=>[[a[0],y],[b[0],y]]),...mx.map(x=>[[x,a[1]],[x,b[1]]])];
 let best=null,bs=Infinity;
 for(const c of cands){const P=[A,a,...c,b,B].filter((p,k,q)=>k===0||Math.hypot(p[0]-q[k-1][0],p[1]-q[k-1][1])>.5);
  let sc=0,prev=null,turns=0;
  for(let k=1;k<P.length;k++){const l=Math.hypot(P[k][0]-P[k-1][0],P[k][1]-P[k-1][1]),u=[(P[k][0]-P[k-1][0])/l,(P[k][1]-P[k-1][1])/l];sc+=l;
   if(prev){const dd=dot(u,prev);if(dd<-.5)sc+=1e5;else if(dd<.99)turns++}prev=u}
  if(dA&&P.length>1){const l=Math.hypot(P[1][0]-A[0],P[1][1]-A[1]);if(l>.5&&dot([(P[1][0]-A[0])/l,(P[1][1]-A[1])/l],dA)<.99)sc+=1e5}
  if(dB&&P.length>1){const Q=P[P.length-2],l=Math.hypot(B[0]-Q[0],B[1]-Q[1]);if(l>.5&&dot([(B[0]-Q[0])/l,(B[1]-Q[1])/l],dB)<.99)sc+=1e5}
  sc+=turns*25;if(sc<bs){bs=sc;best=P}}
 return best}
// give a layout without directions its directions: lay its belts the old way (each machine follows its belt) and keep
// the direction every machine ended up with, and the side the racks were on
function deriveDirs(){dirs=null;buildPath();
 const d=ST.map((_,i)=>{const g=(i>0&&segs.find(q=>q.b[0]===pos[i][0]&&q.b[1]===pos[i][1]))||segs.find(q=>q.a[0]===pos[i][0]&&q.a[1]===pos[i][1])||segs[0];
  return ST[i].wash?null:i===IX.vis&&visD?[...visD]:g?axisOf([g.b[0]-g.a[0],g.b[1]-g.a[1]]):[1,0]});
 rackN=null;rackN=axisOf(rackPath().n);dirs=d}
const ensureDirs=()=>{if(!dirs||!rackN)deriveDirs()};
// the belt's travel direction at station i (map units, unit length): the machine's own direction
function beltDir(i){return dirAt(i)}
// the direction from station i, square to its belt, toward the inside of the loop (the walking area)
function inN(i){const d=beltDir(i);return [-d[1]*inSg,d[0]*inSg]}// ---------- building (map units) ----------
// The hall is BASE, with the wall on the robots' side (the side the rack conveyor faces) pushed out by EXT (Justin:
// extend the wall where the robots are). Along that wall runs a forklift lane, FLANE wide, behind a safety rail on the
// "dock line"; forklifts bring racks in and out through bay doors in that wall (scene.js).
// (Justin, Dec 21 2026, driving the forklift: "it's too close ... extend that walkway where I pick the pallets up by
// like 2 or 3": the wall went 3 m farther out, EXT 3.5 -> 6.5 m, and the lane with it, FLANE 6 -> 9 m. The dock line,
// the rack conveyor and the outfeed stay where they were: only the forklift side got the room, to drive in, swing
// round square to the outfeed and pick the rack up.)
// key: which side ('x0','x1','y0','y1'); ax: 0 = that wall is at an x, 1 = at a y; sg: -1/+1 = which way is out.
const BASE={x0:-160,x1:1160,y0:-150,y1:770},EXT=130,FLANE=180; // FLANE: forklift lane width
function hallFor(n){const ax=Math.abs(n[0])>=Math.abs(n[1])?0:1,sg=n[ax]<0?-1:1,key=(ax?'y':'x')+(sg<0?'0':'1');
 const bld={...BASE};bld[key]+=sg*EXT;return {bld,ax,sg,key,dock:bld[key]-sg*FLANE}}
// ---------- rack conveyor (map units) ----------
// Racks come in on an infeed leg from the forklift lane, take a 90 degree turn, run straight past the unload robot and,
// farther down, the load robot, then take another 90 degree turn back out to the forklift lane (Justin: same turn at
// both robots). The straightaway runs along unload -> load, set off to the outside of the line (away from its centre).
// Returns the corner points [infeed start, turn 1, turn 2, end], the straight direction d, the outward side n, the hall,
// and distances along the conveyor: leg lengths inL / outL, unload spot uS, load spot lS, turn 2 t2S and the end.
// Racks queue in slots (Justin): 6 on the unload side (forklift drop .. unload robot) and 6 on the load side (two
// waiting spots, the load robot, then out to the forklift pick-up). A slot sits on each 90 degree turn, so racks go
// round a turn one at a time. RACK_P is the slot pitch; RACK_PRE / RACK_POST put the turns 3 and 2 slots from the robots.
// RACK_OFF 80 (4 m, was 3.2): a clear gap between the robots' bottle belts and the rack conveyor (Justin, Dec 2026), so
// the bottom-row bottles never touch the rollers and the head never hits the belt. The arm's pedestal sits 1.95 m out.
const RACK_P=38,RACK_OFF=80,RACK_PRE=3*RACK_P,RACK_POST=2*RACK_P; // set-off from the robots, straight before the unload robot, after the load robot
const loopCentre=()=>[pos.reduce((a,p)=>a+p[0],0)/pos.length,pos.reduce((a,p)=>a+p[1],0)/pos.length];
function rackPath(){
 const U=pos[0],L=pos[ST.length-1];let dx=L[0]-U[0],dy=L[1]-U[1],l=Math.hypot(dx,dy),d,n;
 if(l<1){dx=1;dy=0;l=1}
 if(rackN){ // the stored rack side (Dec 2026): the racks run square to it, unload -> load, whatever the robots' spacing
  n=[...rackN];d=[-n[1],n[0]];if(dx*d[0]+dy*d[1]<0)d=[-d[0],-d[1]];l=Math.max(40,dx*d[0]+dy*d[1])}
 else{d=[dx/l,dy/l];const c=loopCentre();n=[-d[1],d[0]];if((c[0]-U[0])*n[0]+(c[1]-U[1])*n[1]>0)n=[-n[0],-n[1]]}
 const o=[U[0]+n[0]*RACK_OFF,U[1]+n[1]*RACK_OFF],t1=[o[0]-d[0]*RACK_PRE,o[1]-d[1]*RACK_PRE];
 const t2=[o[0]+d[0]*(l+RACK_POST),o[1]+d[1]*(l+RACK_POST)],hall=hallFor(n);
 // each leg runs out along n until it reaches the dock line (at least 4.8 m so two slots fit on it, at most 15 m)
 const leg=p=>Math.max(96,Math.min(300,(hall.dock-p[hall.ax])/n[hall.ax]));
 const inL=leg(t1),outL=leg(t2),mid=RACK_PRE+l+RACK_POST,uS=inL+RACK_PRE,lS=uS+l,t2S=inL+mid,E=inL+mid+outL,P=RACK_P;
 const st=[t1[0]+n[0]*inL,t1[1]+n[1]*inL],end=[t2[0]+n[0]*outL,t2[1]+n[1]*outL];
 // slot spots (distance along the conveyor): uSl[0] = forklift drop, uSl[2] = turn 1, uSl[5] = unload robot;
 // lSl[2] = load robot, lSl[4] = turn 2, lSl[5] = forklift pick-up. Robots close together: load slots pushed on.
 const uSl=[16,inL-P,inL,inL+P,inL+2*P,uS],lSl=[lS-2*P,lS-P,lS,lS+P,t2S,E-16];
 for(let k=0,prev=uS;k<6;k++){lSl[k]=Math.max(lSl[k],prev+P);prev=lSl[k]}
 return {pts:[st,t1,t2,end],d,n,hall,inL,outL,uS,lS,t2S,end:E,uSl,lSl}}
// point on the rack conveyor at distance u (map units)
function rackAt(rp,u){const [a,b,c]=rp.pts;
 if(u<=rp.inL){const t=Math.max(0,u)/rp.inL;return [a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]}
 if(u<=rp.t2S){const v=u-rp.inL;return [b[0]+rp.d[0]*v,b[1]+rp.d[1]*v]}
 const v=Math.min(u-rp.t2S,rp.outL);return [c[0]+rp.n[0]*v,c[1]+rp.n[1]*v]}
function at(s){for(const g of segs){if(s<=g.s0+g.len){const t=(s-g.s0)/g.len;return [g.a[0]+(g.b[0]-g.a[0])*t,g.a[1]+(g.b[1]-g.a[1])*t]}}return pos[0]}
