// ---------- Forklift Driver role (Justin, Dec 20 2026: "clock into a shift and play as the warehouse guy") ----------
// A first, crude version. The start card (main.js intro) picks the role: Line Lead (the normal game) or Forklift Driver,
// remembered in localStorage 'shiftlead.role' ('lead' | 'fork'). Clock In plays the opening scene as always; at the
// punch the shift starts (main.js start -> fkBegin) and the camera cuts to a warehouse forklift, which becomes
// ctl:'player' (warehouse.js runs the others as AI). The AI runs the line (Justin): no breakdowns, no write-ups,
// supplies don't run down (game.js tutCalm / wuBlocked include FK.on); as a backstop fkTick has the line crew fix
// anything that's down and keeps the supplies topped up.
//
// DRIVING (fkTick, from main.js's loop instead of movePlayer): W / S throttle forward / reverse, A / D steer (rear-wheel
// steer: the truck pivots about its front drive axle, the back swings), Up / Down arrows (or Page Up / Down) raise /
// lower the forks (so does the mouse wheel: fkwheel.js), the camera is the seat's first-person view (fkcam.js, which
// has fkCam; the mouse looks round a little), left click honks (fkhorn.js).
// E with the forks near a rack spot (within FK_TOL m and FK_ANG rad, nearly stopped) slides the truck square onto the spot
// if nothing is in the way (fkAlign*), lifts to the right height and moves the rack, through warehouse.js's own calls (whStop / whPick / whDrop), so the
// counters, trailers and stock stay in step:
//   empty forks: the full rack on the load robot's outfeed; the front rack of the lane whose front is oldest (FIFO, only
//                while a docked trailer has room)
//   a rack on:   the next spot in a docked trailer with room; the put-away spot at the BACK of a lane (flow-through)
// All geometry is read at run time from WH / WH_LN / WHJ / whStop (the warehouse layout is still changing).
// Collision (fkFree): the truck (body, and forks or the rack on them) must stay inside the drivable area (warehouse
// floor, the drive opening and the factory lane to the outfeed, docked trailers through their door) and not touch
// colliders (columns, ...), lane boundaries (uprights), stored racks, racks in trailers or another forklift.
// Lanes, trailers and the outfeed nose are one-at-a-time dead ends (warehouse.js tokens): the player's truck holds the
// token of any it's in (f.toks), and can't drive into one an AI forklift holds (no stand-offs). AI forklifts wait while
// the player's truck is in their way (warehouse.js whGate -> fkGate, whFork -> fkBlocks), and leave the outfeed to the
// player unless a full rack has sat there FK_HELP s (whNextJob -> fkLeaveOut), so the line never stalls for long.
const ROLE_KEY='shiftlead.role';
let role=(()=>{try{return localStorage.getItem(ROLE_KEY)==='fork'?'fork':'lead'}catch(e){return 'lead'}})();
function roleSet(r){role=r==='fork'?'fork':'lead';try{localStorage.setItem(ROLE_KEY,role)}catch(e){}}
const FK={on:false,f:null,R:null,v:0,keys:{},act:null,msg:'',msgT:0,moved:0,sug:null,hint:null,hT:0,mk:null,cd:6,mouseT:0,el:null,obs:null,obsKey:null,fixT:0};
const FK_V=4.2,FK_VR=2.8,FK_ACC=3.4,FK_BRK=8,FK_STEER=1.45,FK_PIV=.52,FK_LIFT=1.1,FK_CMAX=2.6; // m/s fwd / rev, m/s² speed up / brake, rad/s steer, drive axle ahead of the middle (m), fork m/s, top carriage height
const FK_TOL=2.0,FK_ANG=.75,FK_HELP=40;           // E reach: rack spot within m / heading within rad; AI helps at the outfeed after s
// (Justin, Dec 21 2026: "it needs to be better lined up so I can pick the racks up": wider reach, E slides the truck
// square onto the spot itself over FK_ALIGN s, if that slide is clear: fkAlign)
const FK_ALIGN=.5,FK_ESTOP=.6,FK_NEAR=7;          // auto-align s; |speed| under which E works (m/s); guide lines show a usable spot this close (m)
const FK_BODY={z0:-1.35,z1:.97,hw:.67},FK_FORKS={z0:.97,z1:2.25,hw:.44}; // truck-local boxes (forks point +z); the rack on the forks: fkRackBox()
const fkRackBox=()=>{const o=FK.rkOff||0;return {z0:1.8+o-RACK_D/2,z1:1.8+o+RACK_D/2,hw:RACK_W/2}};
const fkLive=()=>FK.on&&running&&!PAUSE.on&&!MG.on&&!INTRO.on&&!TITLE.on&&!editing;
const fkAng=a=>((a%(2*Math.PI))+3*Math.PI)%(2*Math.PI)-Math.PI;
// ---------- shapes (warehouse.js's box format: {t:'b',c,u (length axis),hl,hw}) ----------
const fkObb=(x,z,hd,s,inf=0)=>{const u=[Math.sin(hd),Math.cos(hd)],m=(s.z0+s.z1)/2;return {t:'b',c:[x+u[0]*m,z+u[1]*m],u,hl:(s.z1-s.z0)/2+inf,hw:s.hw+inf}};
const fkAabb=(x0,x1,z0,z1)=>({t:'b',c:[(x0+x1)/2,(z0+z1)/2],u:[1,0],hl:Math.abs(x1-x0)/2,hw:Math.abs(z1-z0)/2});
const fkAD=(a0,a1,d0,d1)=>{const p=WH.P(a0,d0),q=WH.P(a1,d1);return fkAabb(Math.min(p[0],q[0]),Math.max(p[0],q[0]),Math.min(p[1],q[1]),Math.max(p[1],q[1]))};
// a dead end's long axis (the way in and out; a zone box's u can run either way)
const fkZAx=s=>s.hl>=s.hw?s.u:[-s.u[1],s.u[0]];
const fkIn=(s,p)=>{const dx=p[0]-s.c[0],dz=p[1]-s.c[1];return Math.abs(dx*s.u[0]+dz*s.u[1])<=s.hl+1e-6&&Math.abs(-dx*s.u[1]+dz*s.u[0])<=s.hw+1e-6};
function fkPts(s,st=.3){const n=[-s.u[1],s.u[0]],o=[],nl=Math.max(1,Math.ceil(2*s.hl/st)),nw=Math.max(1,Math.ceil(2*s.hw/st));
 const at=(a,b)=>[s.c[0]+s.u[0]*a+n[0]*b,s.c[1]+s.u[1]*a+n[1]*b];
 for(let i=0;i<=nl;i++){const a=-s.hl+2*s.hl*i/nl;o.push(at(a,-s.hw),at(a,s.hw))}
 for(let i=1;i<nw;i++){const b=-s.hw+2*s.hw*i/nw;o.push(at(-s.hl,b),at(s.hl,b))}return o}
// the player's truck at a pose: [body, forks or the rack on them]
const fkShapes=(f,x,z,hd)=>[fkObb(x,z,hd,FK_BODY),fkObb(x,z,hd,f.load?fkRackBox():FK_FORKS)];
// ---------- the world round the truck ----------
// fixed things, worked out again when the world is rebuilt (the colliders array changes): drivable area, solid boxes,
// lane boundaries, dead-end zones. Trailers and stored racks change during the shift: fkDyn, each time.
function fkStatic(){if(FK.obsKey===colliders&&FK.obs)return FK.obs;FK.obsKey=colliders;
 const L=WHJ.L,ln=WH_LN,os=whStop('out'),e=WH.P(...os.e),hd=whHd([L.fp[0]-e[0],L.fp[1]-e[1]]);
 // the warehouse floor, the drive opening, the factory's forklift lane out to the outfeed (a bit wider than the opening:
 // room to swing round into the nose), the run in to the outfeed nose
 const area=[fkAD(.36,WH_W-.36,.36,WH_D-.36),fkAD(-1,.6,WH_DRIVE.d0+.06,WH_DRIVE.d1-.06),fkAD(Math.min(WHJ.aOut,0)-2.6,-.9,WH_DRIVE.d0+.06,Math.max(WH_DRIVE.d1,WH.ad(...L.fp)[1]+.9))];
 const sw=whSweep(e,L.fp,false);sw.hl+=1.3;sw.hw+=1.0;area.push(sw);
 const op=whPose(L.fp[0],L.fp[1],hd);op.hl+=.3;op.hw+=.2;
 // solid boxes; .nb: the rack conveyor's end at the outfeed nose (the truck noses over it), .nf: in the factory (empty
 // forks slide under the rack conveyor, like the AI's)
 const solid=colliders.filter(c=>!c.walk&&c.wh!=='store').map(c=>{const b=fkAabb(c.minx,c.maxx,c.minz,c.maxz);b.nb=whHit(b,op);b.nf=!inWH(b.c[0],b.c[1]);return b});
 const zones=[];for(let k=0;k<ln.n;k++){const a=WH.laneA(k),h=ln.pitch/2;
  solid.push(fkAD(a-h-.08,a-h+.08,ln.d0,ln.d1));if(k===ln.n-1)solid.push(fkAD(a+h-.08,a+h+.08,ln.d0,ln.d1)); // lane boundaries (the uprights)
  zones.push({s:fkAD(a-h+.09,a+h-.09,ln.d0,ln.d1),tok:'L'+k})}
 zones.push({s:op,tok:'out'});
 // the outfeed approach (FK.obs.oz): the factory lane, the drive opening, the nose and the warehouse floor just inside the
 // opening (short of the side road). While the player holds it (fkOwnsOZ) no AI forklift drives into it (fkGate).
 const oz=[area[1],area[2],sw,fkAD(-1,1.2,WH_DRIVE.d0+.06,WH_DRIVE.d1-.06)];
 return FK.obs={area,solid,zones,outHd:hd,oz}}
// trailers at their doors: drivable inside (and the door threshold) only while docked; the racks on board are solid
function fkDyn(){const area=[],solid=[],zones=[],dw=typeof WH_DOOR_W==='number'?WH_DOOR_W:4.6;
 for(const tk of WHJ.trs){if(tk.ph!=='docked')continue;const u=[tk.o[0],tk.o[1]],m=[tk.base[0]+u[0]*TL/2,tk.base[1]+u[1]*TL/2];
  const s={t:'b',c:m,u,hl:TL/2-.1,hw:TW/2-.02};area.push(s);zones.push({s,tok:'tr'+tk.dock});
  area.push({t:'b',c:[tk.base[0]-u[0]*.35,tk.base[1]-u[1]*.35],u,hl:.75,hw:dw/2-.08});           // through the dock door
  for(let k=TRUCK_N-1;k>TRUCK_N-1-tk.n;k--){const t=truckSpot(tk,k).t;solid.push({t:'b',c:[t[0]+u[0]*1.8,t[1]+u[1]*1.8],u,hl:RACK_D/2,hw:RACK_W/2-.02})}}
 const racks=[];WHJ.stock.forEach((ln,k)=>ln.cells.forEach((c,j)=>{if(c[0]||c[1]){const s=WH.slot(k,j,0);racks.push({t:'b',c:[s.x,s.z],u:WH.ed,hl:RACK_D/2,hw:RACK_W/2,top:!!c[1]})}}));
 return {area,solid,zones,racks}}
// The trailers' roofs: a rack or the carriage has to stay FK_ROOF m or lower inside (the frame over a trailer's back
// doors, plant.js buildTruck, is its lowest part at 2.66; the whole trailer counts as that, so what goes up inside always
// fits back out). The box starts .05 m short of the frame. FK_CARR: the carriage's frame and fork backs, FK_CARR_T tall.
const FK_ROOF=2.64,FK_CARR={z0:.9,z1:1.04,hw:.48},FK_CARR_T=.62;
// what's too high at this pose: null or {tk, a (m the truck's middle is out from the trailer's back), cy}
function fkRoofHit(f,x,z,hd){const cy=f.cy;if(cy+(f.load?.06+RACK_H:FK_CARR_T)<=FK_ROOF)return null;
 const parts=[];if(cy+FK_CARR_T>FK_ROOF)parts.push(FK_CARR);if(f.load)parts.push(fkRackBox());else if(cy+.06>FK_ROOF)parts.push(FK_FORKS);
 for(const tk of WHJ.trs){if(tk.ph!=='docked')continue;const u=[tk.o[0],tk.o[1]],m=(TL-.05)/2,s={t:'b',c:[tk.base[0]+u[0]*m,tk.base[1]+u[1]*m],u,hl:(TL+.05)/2,hw:TW/2};
  if(parts.some(p=>whHit(fkObb(x,z,hd,p),s)))return {tk,a:(x-tk.base[0])*u[0]+(z-tk.base[1])*u[1],cy}}
 return null}
const FK_ROOFMSG='Lower The Forks To Fit In The Trailer';
// may the player's truck stand at this pose? (FK.why: what stopped it, for tests)
function fkFree(f,x,z,hd){const S=fkStatic(),D=fkDyn(),sh=fkShapes(f,x,z,hd),area=S.area.concat(D.area),zones=S.zones.concat(D.zones);
 for(const s of sh)for(const p of fkPts(s)){if(!area.some(a=>fkIn(a,p))){FK.why='area';return false}
  for(const zn of zones)if(fkIn(zn.s,p)&&whTokHeld(zn.tok,f)){FK.why='tok';return false}}  // an AI forklift has that dead end
 for(const o of S.solid){if(!o.nb&&whHit(sh[0],o)){FK.why='solid';return false}if(!o.nb&&(f.load||!o.nf)&&whHit(sh[1],o)){FK.why='solid';return false}
  if(o.nb&&!f.load&&f.cy<FK_NBY&&whHit(sh[1],o)){FK.why='forks';return false}} // (the conveyor's end at the nose: forks over its rollers, not through them)
 // every rack (conveyor, lanes, trailers): solid to the body; to the forks / the rack on them where their heights meet,
 // except forks lined up in a rack's own fork pockets (fkPocket)
 const rh=fkRackHit(f,sh,x,z,hd);if(rh){FK.why=rh;return false}
 // a docked trailer's roof: the raised rack / carriage doesn't go through it. Already up against it at the start of the
 // frame (FK.rfO): lowering and backing out still work
 const rf=fkRoofHit(f,x,z,hd),r0=FK.rfO;if(rf&&!(r0&&r0.tk===rf.tk&&f.cy<=r0.cy+1e-6&&rf.a<=r0.a+1e-3)){FK.why='roof';return false}
 for(const o of forks){if(o===f||o.x==null)continue;const b=whPose(o.x,o.z,o.hd);for(const s of sh)if(whHit(s,b)){FK.why='forklift';FK.whyF=o;return false}}
 FK.why=null;return true}
// ---------- the forks, for real (Justin, Dec 21 2026: "I want the forks to just work ... put the forks in and then lift
// the rack up and then back up ... nothing is running into itself") ----------
// No E needed: drive the forks into a rack's fork pockets, lift (wheel / Up) and the rack comes up on them (fkLiftTo ->
// fkPickLift); carrying, line the rack up over a free spot (the back of a lane, a trailer spot) and lower it: at the
// spot's height it's set down (fkDropLower) and the forks are left in its pockets; back out. E still works (fkE).
// Every rack is solid (fkRacks: the conveyor's racks, the lanes' cells, trailers): the body always, the forks / the rack
// on them where their heights meet (fork blades [cy, cy+.06] against [y-FK_PKLO, y+RACK_H-.06]: the blades ride just
// under a rack's bottom y, as warehouse.js's own E / AI pick-ups have them at y-.06; a carried rack [cy+.06, +RACK_H]
// against [y, y+RACK_H]).
// Forks may be inside a rack only in its pockets (fkPocket): square to it within FK_PKANG, the truck's centre line
// within FK_PKLAT of the rack's, the carriage FK_PKLO to -FK_PKHI below the rack's bottom y. Lifting past that with
// the forks all the way in (truck within FK_INB..FK_INF of the stop) picks the rack up if it's one to take (fkCands);
// otherwise the forks stop at the pocket's top (FK.forkWhy says why).
// The funnel (fkFunnel, Justin: "a little bit of give ... it will kind of funnel itself in"): creeping forward with the
// forks within FK_FUNLAT m and FK_FUNANG of a usable spot's line, the truck is eased onto it by the time the fork tips
// reach the rack (or, carrying, the spot); further off, no help: the forks bump the rack.
// Forks high (carriage over FK_HIGH m) while driving: speed capped to FK_CRAWL and the HUD says so (not blocked).
const FK_CMIN=-.10,FK_PKLO=.10,FK_PKHI=-.02,FK_PKLAT=.06,FK_PKANG=.06,FK_INB=-.25,FK_INF=.35,FK_NBY=.25;
const FK_FUNLAT=.35,FK_FUNANG=15*Math.PI/180,FK_FUNBACK=3.4,FK_FUNTIP=-1.05,FK_HIGH=.5,FK_CRAWL=.8;
// every rack, as {id, s (box, u = its depth: the way forks go in), y (bottom), st (pick stop, lanes)}; cached a frame
function fkRacks(){const fid=FK.fid||0;if(FK.rkC&&FK.rkCid===fid)return FK.rkC;const o=[];
 if(rackLine)for(const r of rackLine.list){const p=r.g.position,rot=r.g.rotation.y;o.push({id:'c'+rackLine.list.indexOf(r),r,s:{t:'b',c:[p.x,p.z],u:[Math.sin(rot),Math.cos(rot)],hl:RACK_D/2,hw:RACK_W/2},y:p.y})}
 WHJ.stock.forEach((ln,k)=>ln.cells.forEach((c,j)=>c.forEach((r,l)=>{if(!r)return;const s=WH.slot(k,j,l);o.push({id:'L'+k+'.'+j+'.'+l,s:{t:'b',c:[s.x,s.z],u:WH.ed,hl:RACK_D/2,hw:RACK_W/2},y:s.y})})));
 for(const tk of WHJ.trs){if(tk.ph!=='docked')continue;const u=[tk.o[0],tk.o[1]];
  for(let k=TRUCK_N-1;k>TRUCK_N-1-tk.n;k--){const t=truckSpot(tk,k).t;o.push({id:'T'+tk.dock+'.'+k,s:{t:'b',c:[t[0]+u[0]*1.8,t[1]+u[1]*1.8],u,hl:RACK_D/2,hw:RACK_W/2-.02},y:0})}}
 FK.rkCid=fid;return FK.rkC=o}
// are forks at (x,z,hd), carriage cy, in R's fork pockets?
function fkPocket(R,x,z,hd,cy){const u=[Math.sin(hd),Math.cos(hd)],v=R.s.u;if(Math.abs(u[0]*v[1]-u[1]*v[0])>Math.sin(FK_PKANG))return false;
 const dx=R.s.c[0]-x,dz=R.s.c[1]-z;return Math.abs(dx*u[1]-dz*u[0])<=FK_PKLAT&&cy>=R.y-FK_PKLO-1e-6&&cy<=R.y+FK_PKHI+1e-6}
// what of the truck at this pose hits a rack ('rack' body, 'forks' fork blades, 'load' the carried rack) or null. Racks
// it was already in at the start of the frame (FK.ovl: one rolled into it) don't stop it moving out
function fkRackHit1(f,sh,x,z,hd,R){const cy=f.cy,top=R.y+RACK_H;
 if(whHit(sh[0],R.s))return 'rack';
 if(f.load){if(cy+.06<top-.01&&cy+.06+RACK_H>R.y+.01&&whHit(sh[1],R.s))return 'load'}
 else if(cy<top-.06&&cy+.06>R.y-FK_PKLO&&whHit(sh[1],R.s)&&!fkPocket(R,x,z,hd,cy))return 'forks';
 return null}
function fkRackHit(f,sh,x,z,hd){for(const R of fkRacks()){if(FK.ovl&&FK.ovl.has(R.id))continue;const h=fkRackHit1(f,sh,x,z,hd,R);if(h)return h}return null}
// the rack whose pockets the forks are in now (or null)
function fkInPocket(f){const sh=fkShapes(f,f.x,f.z,f.hd)[1];for(const R of fkRacks())if(whHit(sh,R.s)&&fkPocket(R,f.x,f.z,f.hd,f.cy))return R;return null}
// a stop's frame for the truck: [along (+ = past the stop), across, heading off]
const fkStopQ=(st,f)=>{const q=fkBoxAt(st,f.x,f.z);return [q[0],q[1],fkAng(st.hd-f.hd)]};
// the pick-up the forks in R would be (fkCands entry whose rack is R), or null
function fkPickOf(f,R){if(!R||f.load)return null;let b=null;for(const c of fkCands(f)){const d=Math.hypot(c.st.rp[0]-R.s.c[0],c.st.rp[1]-R.s.c[1]);if(d<.35&&(!b||b.why&&!c.why))b=c}return b}
// the set-down spot the carried rack is over, lined up (or null)
function fkDropOf(f){if(!f.load)return null;const off=FK.rkOff||0;
 for(const c of fkCands(f)){const q=fkStopQ(c.st,f);if(Math.abs(q[0]+off)<=.15&&Math.abs(q[1])<=FK_PKLAT&&Math.abs(q[2])<=FK_PKANG)return c}return null}
// move the carriage toward y: picks up / sets down on the way, stops at whatever it would hit
function fkLiftTo(f,y){y=Math.max(FK_CMIN,Math.min(FK_CMAX,y));const c0=f.cy;if(Math.abs(y-c0)<1e-6)return;FK.forkWhy=null;
 if(!f.load&&y>c0){const R=fkInPocket(f);
  if(R&&y>R.y+FK_PKHI){const c=fkPickOf(f,R),st=c&&c.st,q=st?fkStopQ(st,f):null;
   if(c&&!c.why&&q[0]>=FK_INB&&q[0]<=FK_INF){f.cy=R.y+FK_PKHI;if(fkPickLift(f,st,q[0]))f.cy=Math.min(y,FK_CMAX);return}
   f.cy=Math.max(c0,R.y+FK_PKHI);FK.forkWhy=c&&c.why?c.why:c?'Drive The Forks All The Way In':'You Can\'t Take That Rack From Here';return}}
 if(f.load&&y<c0){const c=fkDropOf(f);if(c&&!c.why&&y+.06<=c.st.y+.02){f.cy=c.st.y+.02-.06;fkDropLower(f,c.st);return}}
 f.cy=y;if(fkFree(f,f.x,f.z,f.hd))return;
 // blocked: as far as it goes (a few halvings)
 let lo=c0,hi=y,why=FK.why;for(let i=0;i<6;i++){const m=(lo+hi)/2;f.cy=m;if(fkFree(f,f.x,f.z,f.hd))lo=m;else{hi=m;why=FK.why}}f.cy=lo;
 FK.forkWhy=why==='roof'?'The Trailer Roof Is In The Way':f.load?'The Rack Is Sitting On Something: Line It Up With A Free Spot':'The Forks Are Against A Rack'}
function fkPickLift(f,st,along){if(!fkDo(f,{st,pick:true}))return false;FK.rkC=null;FK.rkOff=-along;if(f.rk)f.rk.g.position.z=.85+FK.rkOff;FK.pkT=WHJ.t;FK.pkSt=st;return true}
function fkDropLower(f,st){const ok=fkDo(f,{st,pick:false});FK.rkC=null;if(ok){FK.rkOff=0;if(f.rk)f.rk.g.position.z=.85;FK.dpT=WHJ.t}return ok}
// the funnel (after each move)
function fkFunnel(f,dt){if(FK.v<.02||FK.act)return;const ds=FK.v*dt,off=f.load?FK.rkOff||0:0;let best=null;
 for(const c of fkCands(f)){if(c.why)continue;const q=fkStopQ(c.st,f);
  if(q[0]<-FK_FUNBACK||q[0]>FK_INF+.1||Math.abs(q[1])>FK_FUNLAT||Math.abs(q[2])>FK_FUNANG)continue;if(Math.abs(q[1])<1e-4&&Math.abs(q[2])<1e-4)return;
  if(!best||Math.abs(q[1])<Math.abs(best.q[1]))best={c,q}}
 if(!best)return;
 // (empty: the forks settle to pocket height too, from up to .15 off)
 if(!f.load){const y=best.c.st.y-.06,d=y-f.cy;if(Math.abs(d)>1e-3&&Math.abs(d)<.15){const c0=f.cy;f.cy+=Math.sign(d)*Math.min(Math.abs(d),.6*dt);if(!fkFree(f,f.x,f.z,f.hd))f.cy=c0;else if(typeof FKW!=='undefined'&&FKW.f===f)FKW.tgt=f.cy}}
 const st=best.c.st,q=best.q,tip=FK_FUNTIP-off,rem=tip-q[0],k=rem<=0?1:Math.min(1,ds/(rem+ds)*1.6);
 const u=[Math.sin(st.hd),Math.cos(st.hd)],n=[u[1],-u[0]],l=q[1]*(1-k),x=st.p[0]+u[0]*q[0]+n[0]*l,z=st.p[1]+u[1]*q[0]+n[1]*l,h=f.hd+q[2]*k;
 if(fkFree(f,x,z,h)){f.x=x;f.z=z;f.hd=h}}
// the player's truck and the rack on its forks, for scene.js's conveyor and lanes (RACK_HOLD: they never roll into it).
// Empty forks only while they'd hit a rack rolling in (not when they're below it or lined up in its pockets)
function fkHold(f){if(typeof RACK_HOLD==='undefined')return;RACK_HOLD.length=0;if(!FK.on||!f||f.x==null)return;
 const add=b=>RACK_HOLD.push({x:b.c[0],z:b.c[1],hw:b.hw,hd:b.hl,yaw:Math.atan2(b.u[0],b.u[1]),id:'player'});const sh=fkShapes(f,f.x,f.z,f.hd);add(sh[0]);
 if(f.load)add(sh[1]);else if(f.cy+.06>RACK_TOP-FK_PKLO&&f.cy<RACK_TOP+RACK_H){const st=fkSpot(whStop('out')),q=fkStopQ(st,f);
  if(!(f.cy>=RACK_TOP-FK_PKLO&&f.cy<=RACK_TOP+FK_PKHI&&Math.abs(q[1])<=FK_PKLAT&&Math.abs(q[2])<=FK_PKANG))add(sh[1])}}
// what the forks need next, for the HUD (fkhelp.js) or null: {cmd, icon, up (carriage target)}
function fkForkTip(f){const R=f.load?null:fkInPocket(f);
 if(R){const c=fkPickOf(f,R);if(FK.dpT!=null&&WHJ.t-FK.dpT<20&&!c)return {icon:'⬇',cmd:'Set Down · Back Straight Out'};
  if(!c)return {icon:'⬇',cmd:'Back Straight Out'};if(c.why)return {icon:'✋',cmd:c.why+' <small>Back Out</small>'};
  const q=fkStopQ(c.st,f);if(q[0]<FK_INB)return {icon:'▲',cmd:'Forks In · Drive All The Way In'};
  return {icon:'⇧',cmd:'Lift The Rack <small>Mouse Wheel Up</small>',up:R.y+.12}}
 if(f.load&&FK.pkT!=null&&FK.pkSt&&WHJ.t-FK.pkT<20){const q=fkStopQ(FK.pkSt,f);if(q[0]>-1.6&&Math.abs(q[1])<1.2&&Math.abs(q[2])<.3)return {icon:'⬇',cmd:'Got It · Back Straight Out'};FK.pkT=null} // (once, till the rack is out of its spot)
 const d=fkDropOf(f);if(d&&!d.why)return {icon:'⇩',cmd:'Lower The Rack <small>Mouse Wheel Down</small>',up:d.st.y-.04};
 return null}
// the dead ends the player's truck is in (so AI forklifts keep out of them)
function fkToks(f){const S=fkStatic(),D=fkDyn(),sh=fkShapes(f,f.x,f.z,f.hd),t=[];
 for(const zn of S.zones.concat(D.zones))if(sh.some(s=>whHit(s,zn.s)))t.push(zn.tok);return t}
// for warehouse.js: would an AI forklift moving to this pose touch the player's truck? (already touching: let it move apart)
// (each refusal is stamped on the AI truck, o.fkW0 / o.fkW1: fkUnjam backs it off after FK_JAM s)
function fkBlocks(o,x,z,hd){const f=FK.f;if(!FK.on||!f||o===f)return false;const b=whPose(x,z,hd);b.hl+=.15;b.hw+=.15;
 const mine=fkShapes(f,f.x,f.z,f.hd);if(!mine.some(s=>whHit(s,b)))return false;
 const r=!mine.some(s=>whHit(s,whPose(o.x,o.z,o.hd)));if(r)fkWaitMark(o,1);return r}
// (phys: the player's truck itself is in the way, not just the outfeed approach being the player's: o.fkWP)
function fkWaitMark(o,phys){const t=WHJ.t;if(o.fkW1==null||t-o.fkW1>.3){o.fkW0=t;o.fkWP=0}o.fkW1=t;if(phys)o.fkWP=1}
// is a shape in the outfeed approach (fkStatic().oz)?
const fkInOZ=s=>fkStatic().oz.some(z=>whHit(s,z));
// does the player hold the outfeed approach? Their truck is in it, or it's empty, its job is the outfeed and it's within
// FK_OZNEAR m of the drive opening and has driven in the last FK_OZIDLE s (parked and idle, the AI still helps after
// FK_HELP) (Justin, Dec 21 2026: boxed in at the outfeed by AI forklifts, one in front, one behind)
const FK_OZNEAR=22,FK_OZIDLE=8,FK_JAM=2,FK_NOOUT=10; // (an AI truck that backed off takes no outfeed job for FK_NOOUT s)
function fkOwnsOZ(){const f=FK.f;if(!FK.on||!f||f.x==null)return false;if(fkShapes(f,f.x,f.z,f.hd).some(fkInOZ))return true;
 if(f.load||!FK.hint||!FK.hint.st||FK.hint.st.kind!=='out'||FK.mvT==null||WHJ.t-FK.mvT>FK_OZIDLE)return false;
 const o=WH.P(0,(WH_DRIVE.d0+WH_DRIVE.d1)/2);return Math.hypot(f.x-o[0],f.z-o[1])<FK_OZNEAR}
// for warehouse.js whGate: may an AI step with these footprints start? Not into the player's truck (with .3 m to
// spare), and not into the outfeed approach while the player holds it (unless that AI is in there already: it's on its
// way out). o: the AI forklift (if warehouse.js passes it; else the one whGate is checking now, FK.gf)
function fkGate(shapes,o){const f=FK.f;if(!FK.on||!f)return true;o=o||FK.gf;const mine=fkShapes(f,f.x,f.z,f.hd).map(s=>Object.assign({},s,{hl:s.hl+.3,hw:s.hw+.3}));
 const ok=!shapes.some(s=>mine.some(m=>whHit(s,m)));if(!ok){if(o)fkWaitMark(o,1);return false}
 if(o&&o!==f&&fkOwnsOZ()&&shapes.some(fkInOZ)&&!fkInOZ(whPose(o.x,o.z,o.hd))){fkWaitMark(o,0);return false}
 return true}
{const g0=whGate;whGate=function(f){FK.gf=f;try{return g0.apply(this,arguments)}finally{FK.gf=null}}}
// for warehouse.js whNextJob: the outfeed is the player's job: an AI forklift takes it only if a full rack has waited
// there FK_HELP s and the player isn't on the way to it (fkOwnsOZ)
function fkLeaveOut(f){if(!FK.on||f.ctl!=='ai'||!rackLine)return false;if(fkOwnsOZ()||f.fkNo>WHJ.t)return true;return !(rackHere(rackLine.L[5])&&WHJ.lastOffSeen!=null&&WHJ.t-WHJ.lastOffSeen>FK_HELP)}
// ---------- no stand-offs with the AI (Justin, Dec 21 2026: "now I'm stuck ... a forklift driver right behind me and in front of me") ----------
// An AI forklift that has waited on the player's truck FK_JAM s (fkBlocks / fkGate refused it), or that has stopped the
// player's truck FK_JAM s (the player trying to drive into it), backs off toward a parking bay (fkBackOff): standing at
// a stop, it drops an empty job (whCancel; loaded: whYield) and plans a parking bay; part way along a leg it drives back
// the way it came to that leg's first point (the stop's entry), drops an empty job / a lane it was taking a rack to and
// the dead end it was heading into, and plans from there. Only if the way back is clear of the player's truck and of
// every other forklift (where it stands and the road it holds); otherwise it keeps waiting (the HUD tells the player to
// back up: fkhelp.js).
function fkBackOff(o){if(!o||o.ctl!=='ai'||!o.wh)return false;
 if(!o.steps.length||o.k>=o.steps.length){if(o.stop&&o.stop.kind==='park')return false;if(o.plan&&o.plan.T&&o.plan.T.kind==='park')return false;
  if(!o.load){whCancel(o);const i=whFreePark(o,null);if(i<0)return false;o.park=i;o.plan={T:whStop('park',{i})}}else whYield(o);
  o.fkW0=o.fkW1=null;o.fkNo=WHJ.t+FK_NOOUT;whLog('fkYield',{f:o.id});FK.backs=(FK.backs||0)+1;return !!o.plan}
 const S=o.stop,pts=[];for(let i=0;i<o.k;i++){const s=o.steps[i];if(s.go)pts.push({p:s.go,rev:!!s.rev})}
 const cur=o.steps[o.k],back=[];let at=[o.x,o.z],rv=cur&&cur.go?!!cur.rev:pts.length?pts[pts.length-1].rev:false;
 for(let i=pts.length-1;i>=0;i--){const q=pts[i].p;if(Math.hypot(q[0]-at[0],q[1]-at[1])>.01){back.push({go:q,rev:!rv});at=q}rv=pts[i].rev}
 // and on back into the stop the leg started from (off the road: a forklift standing on a road node would hold up the
 // others' reserved roads), if no other forklift is in it now
 if(!S||!S.p)return false;const stok=whTok(S);
 // coming out of a dead end (the outfeed nose, a lane, a trailer): it doesn't go back in; the player is told to back up
 // and let it out (fkhelp.js)
 if(S.kind!=='park'&&S.kind!=='bk')return false;
 if(!back.length&&Math.hypot(S.p[0]-at[0],S.p[1]-at[1])<.01){                     // hasn't left the stop yet: call the leg off
  if(!o.load)whCancel(o);if(o.dest){const tk=whTok(o.dest);if(tk!==stok)o.toks=o.toks.filter(t=>t!==tk)}
  Object.assign(o,{steps:[],k:0,t:0,gk:-1,turning:false,plan:null,srcTok:null,dest:S,want:null,tokW:0,fkW0:null,fkW1:null,fkNo:WHJ.t+FK_NOOUT,
   hold:[{s:whPose(o.x,o.z,o.hd),k:-1,q:o.hold[0]?o.hold[0].q:o.seq}]});
  whLog('fkStay',{f:o.id});FK.backs=(FK.backs||0)+1;return true}
 if(whTokHeld(stok,o))return false;
 if(Math.hypot(S.p[0]-at[0],S.p[1]-at[1])>.01)back.push({go:S.p,rev:!rv});const dest=S;
 const f=FK.f,mine=f?fkShapes(f,f.x,f.z,f.hd).map(s=>Object.assign({},s,{hl:s.hl+.3,hw:s.hw+.3})):[],hold=[{s:whPose(o.x,o.z,o.hd),k:-1,q:o.seq}];
 let p=[o.x,o.z],hd=o.hd;back.forEach((st,i)=>{st.hd2=whHd([st.go[0]-p[0],st.go[1]-p[1]])+(st.rev?Math.PI:0);
  if(Math.abs(fkAng(st.hd2-hd))>.03)hold.push({s:whCirc(p),k:i,q:o.seq});hold.push({s:whSweep(p,st.go,st.rev),k:i,q:o.seq});p=st.go;hd=st.hd2});
 const others=forks.filter(x=>x.wh&&x!==o&&x!==f);
 for(const h of hold.slice(1)){if(mine.some(m=>whHit(h.s,m)))return false;
  for(const x of others){if(whHit(h.s,whPose(x.x,x.z,x.hd)))return false;
   for(const g of x.hold)if((g.q<o.seq||g.k<=x.k)&&whHit(h.s,g.s))return false}}   // (what an earlier leg holds, and where a later one is driving now: later ones wait on o's new road at their next step, whGate)
 if(!o.load)whCancel(o);else if(o.job&&o.job.lane!=null&&WHJ.stock[o.job.lane]&&WHJ.stock[o.job.lane].lock===o&&o.job.k!=='pull'){WHJ.stock[o.job.lane].lock=null;o.job.lane=null}
 if(o.dest){const tk=whTok(o.dest);if(tk!==stok)o.toks=o.toks.filter(t=>t!==tk)}if(!o.toks.includes(stok))o.toks.push(stok);
 Object.assign(o,{steps:back,k:0,t:0,gk:-1,turning:false,plan:null,srcTok:null,dest,want:null,tokW:0,hold,fkW0:null,fkW1:null,fkNo:WHJ.t+FK_NOOUT});
 whLog('fkBack',{f:o.id,n:back.length});FK.backs=(FK.backs||0)+1;return true}
// every .25 s: who has been stuck on whom too long?
function fkUnjam(f,dt){FK.ujT=(FK.ujT||0)-dt;if(FK.ujT>0)return;FK.ujT=.25;const t=WHJ.t;
 for(const o of forks){if(!o.wh||o===f||o.ctl!=='ai')continue;
  const waited=o.fkW1!=null&&t-o.fkW1<.4&&t-o.fkW0>FK_JAM,stops=FK.blkF===o&&FK.blkT>FK_JAM;
  if((waited||stops)&&fkBackOff(o)&&stops)FK.blkT=0}}
// for warehouse.js whNextJob: FIFO pulls are the player's work first (Dec 21 2026): while the player's truck is free (no
// rack, no job, no E move) an AI forklift starts a pull only for a trailer that would otherwise leave short (under
// FK_PULLHELP s to its deadline)
const FK_PULLHELP=45;
function fkLeavePull(f,tk){const p=FK.f;if(!FK.on||!p||f===p||f.ctl!=='ai')return false;
 if(p.load||p.job||FK.act)return false;return !(tk&&tk.due!=null&&tk.due-WHJ.t<FK_PULLHELP)}
// ---------- start / stop ----------
// main.js start(): the role for this shift
function fkBegin(){fkEnd();FK.on=role==='fork';document.body.classList.toggle('fork',FK.on);FK.moved=0;FK.msg='';FK.sug=null;FK.mvT=null;FK.blkT=0;FK.blkF=null;FK.backs=0;
 for(const o of forks)o.fkW0=o.fkW1=o.fkNo=null; // the warehouse clock (WHJ.t) starts over each shift: last shift's times would stop the AI trucks backing off for you
 if(FK.on){if(!FK.el){FK.el=document.createElement('div');FK.el.id='fkHud';FK.el.className='hud';$('stage').appendChild(FK.el)}FK.el.innerHTML=''}}
// clocking in again / leaving the role: the truck goes back to the AI
function fkEnd(){const f=FK.f;if(f&&forks.includes(f)){f.ctl='ai';f.load=null;f.job=null;f.rk.g.visible=false;f.park=-1;const q=typeof whFreePark==='function'?whFreePark(f):f.id;if(q>=0)whPark(f,q)}
 if(f&&f.rk)f.rk.g.position.z=.85;FK.rkOff=0;FK.pkT=FK.dpT=null;if(typeof RACK_HOLD!=='undefined')RACK_HOLD.length=0;FK.f=null;FK.R=null;FK.on=false;FK.act=null;FK.v=0;FK.keys={};document.body.classList.remove('fork');if(FK.mk)FK.mk.g.visible=false}
// take over a warehouse forklift (once warehouse.js has reset for this shift, and again after a world rebuild)
function fkEnsure(){if(!WH||!WHJ.L||WHJ.R!==R)return null;const f0=FK.f;
 if(f0&&FK.R===R&&forks.includes(f0))return f0;
 const f=forks.find(o=>o.wh&&o.id===0)||forks.find(o=>o.wh);if(!f)return null;
 if(f.ctl==='ai')whCancel(f);if(f.load&&f.job&&f.job.k==='pull'&&WHJ.stock[f.job.lane])WHJ.stock[f.job.lane].lock=null;f.load=null;f.rk.g.visible=false; // (a new shift: empty forks)
 Object.assign(f,{ctl:'player',steps:[],k:0,plan:null,hold:[],toks:[],park:-1,want:null,job:null,seq:-1e6});
 // start in its parking bay, facing out to the road (off the road: the AI forklifts drive along it)
 const st=whStop('park',{i:Math.max(0,f.id)}),p=WH.P(...st.e);f.x=st.p[0];f.z=st.p[1];f.hd=whHd([p[0]-st.p[0],p[1]-st.p[1]]);f.cy=WHF_CAR0;whPlace(f);
 if(!fkFree(f,f.x,f.z,f.hd)){f.x=p[0];f.z=p[1];f.hd=WH.yaw(WH.ed);whPlace(f)}                                 // (no room there: the road)
 FK.f=f;FK.R=R;FK.v=0;FK.act=null;C.yaw=0;C.pitch=.12;FK.camK=0;return f}
// ---------- input (capture phase: player.js / crew.js never see the driving keys) ----------
const FK_KEYS=['w','a','s','d','arrowup','arrowdown','arrowleft','arrowright','pageup','pagedown',' ','e','b','v','shift','enter'];
addEventListener('keydown',e=>{if(!fkLive()||e.ctrlKey||e.altKey||e.metaKey||/INPUT|TEXTAREA|SELECT/.test(e.target.tagName))return;const k=e.key.toLowerCase();
 if(!FK_KEYS.includes(k))return; // Esc, M, P, H, F, Q ... work as normal
 e.preventDefault();e.stopImmediatePropagation();FK.keys[k]=true;if(k==='e'&&!e.repeat)fkE()},true);
addEventListener('keyup',e=>{FK.keys[e.key.toLowerCase()]=false},true);
addEventListener('blur',()=>{FK.keys={}});
document.addEventListener('mousemove',()=>{FK.mouseT=performance.now()});
// ---------- pick / drop spots ----------
// a stop (warehouse.js whStop) with where its rack sits (rp) and which way the truck faces there (hd)
function fkSpot(st){const e=WH.P(...st.e),hd=st.kind==='out'?fkStatic().outHd:whHd([st.p[0]-e[0],st.p[1]-e[1]]),u=[Math.sin(hd),Math.cos(hd)];
 return Object.assign(st,{hd,rp:[st.p[0]+u[0]*1.8,st.p[1]+u[1]*1.8]})}
// every spot that fits what's on the forks now: [{st, why: null (OK) or the reason it can't be used}]
function fkCands(f){const o=[],lockOK=ln=>!ln.lock||ln.lock===f;
 if(!f.load){
  if(rackHere(rackLine.L[5]))o.push({st:fkSpot(whStop('out')),why:WHJ.outBusy&&WHJ.outBusy!==f?'Another Forklift Is Coming For That Rack':null});
  const old=whOldest(),open=WHJ.trs.some(whTrOpen);
  WHJ.stock.forEach((ln,k)=>{const s=whPickSpot(ln);if(!s)return;
   o.push({st:fkSpot(whStop('front',{k,j:s.j,l:s.l})),why:!lockOK(ln)?'Another Forklift Is Working That Lane':k!==old?`Oldest First: Pull From Lane ${old+1}`:!open?'No Trailer Needs A Rack Right Now':null})})}
 else{
  for(const tk of WHJ.trs)if(tk.ph==='docked')o.push({st:fkSpot(whStop('tr',{tk,i:Math.max(0,TRUCK_N-1-tk.n)})),why:whTrOpen(tk)?null:tk.closing?'That Trailer Is Leaving':'That Trailer Is Spoken For'});
  WHJ.stock.forEach((ln,k)=>{const s=whPutSpot(ln);if(s)o.push({st:fkSpot(whStop('back',{k,j:s.j,l:s.l})),why:lockOK(ln)?null:'Another Forklift Is Working That Lane'})})}
 return o}
// the Stop Here box (Justin, Dec 21 2026: "it's gotta give me some helpers as far as picking pallets up"): with the truck's
// middle anywhere in the box in front of a spot (b m back to f m past the stop, w m either side) and its heading within
// a rad, E works too: the slide goes in through a point on the spot's own line (fkE, a.via). The outfeed's box is the
// biggest (the turn into the nose is tight: stopped crooked in the lane, even still facing along it, is fine).
const FK_BOX={out:{b:3.4,f:.6,w:1.4,a:1.75},def:{b:2.6,f:.4,w:.75,a:.95}};
const fkBoxOf=st=>FK_BOX[st.kind]||FK_BOX.def;
function fkBoxAt(st,x,z){const u=[Math.sin(st.hd),Math.cos(st.hd)],dx=x-st.p[0],dz=z-st.p[1];return [dx*u[0]+dz*u[1],dx*u[1]-dz*u[0]]} // [along (+ = past the stop), across]
function fkBoxed(st,f){const B=fkBoxOf(st),q=fkBoxAt(st,f.x,f.z);return q[0]>=-B.b&&q[0]<=B.f&&Math.abs(q[1])<=B.w&&Math.abs(fkAng(st.hd-f.hd))<=B.a}
// in E's reach: forks within FK_TOL / FK_ANG of the spot, or the truck in its Stop Here box
const fkReach=(st,f,d,a)=>d<FK_TOL&&a<FK_ANG||fkBoxed(st,f);
// the spot the forks are lined up with (or null)
// (a spot that can be used now wins over a closer one that can't: with the wide reach the next lane's spot is often in it)
function fkAt(f){const u=[Math.sin(f.hd),Math.cos(f.hd)],fp=[f.x+u[0]*1.8,f.z+u[1]*1.8];let b=null,bs=1e9;
 for(const c of fkCands(f)){const d=Math.hypot(c.st.rp[0]-fp[0],c.st.rp[1]-fp[1]),a=Math.abs(fkAng(c.st.hd-f.hd));
  if(fkReach(c.st,f,d,a)){const sc=d+a+(c.why?10:0);if(sc<bs){bs=sc;b=c}}}return b}
// the slide E makes: from where the truck is onto the spot, forks to height y1. Going up (a top rack, or stacking onto a
// floor rack) the forks rise first with the truck standing (at FK_ALUP m/s), then it slides in; otherwise the forks reach
// their height in the first 60% of the slide. a.T = its length (s), a.ku = the part of it that's the lift first.
// Every step of it (and the end pose) must pass fkFree, with the carriage where it will be then (fkAlignBlocked)
const FK_ALUP=3;
// a.via (from the Stop Here box): first slide and turn square onto a point on the spot's line, then straight in; a.f1 =
// the part of the slide that's the first leg
function fkAlignSet(a){const up=a.y1-a.c0>.15,tl=up?(a.y1-a.c0)/FK_ALUP:0,dh=Math.abs(fkAng(a.st.hd-a.h0));let sl=FK_ALIGN;
 if(a.via){const L1=Math.hypot(a.via[0]-a.x0,a.via[1]-a.z0)+dh*1.2,L2=Math.hypot(a.st.p[0]-a.via[0],a.st.p[1]-a.via[1]);a.f1=L1/(L1+L2||1);sl+=.3*(L1+L2)}
 a.T=sl+tl;a.ku=tl/a.T;return a}
function fkAlignPose(a,k){const ku=a.ku||0,ks=ku?Math.max(0,(k-ku)/(1-ku)):k,kc=Math.min(1,ku?k/ku:k/.6),sc=kc*kc*(3-2*kc),S=t=>t*t*(3-2*t);
 if(a.via){if(ks<a.f1){const m=S(ks/a.f1);return [a.x0+(a.via[0]-a.x0)*m,a.z0+(a.via[1]-a.z0)*m,a.h0+fkAng(a.st.hd-a.h0)*m,a.c0+(a.y1-a.c0)*sc]}
  const m=S((ks-a.f1)/(1-a.f1));return [a.via[0]+(a.st.p[0]-a.via[0])*m,a.via[1]+(a.st.p[1]-a.via[1])*m,a.st.hd,a.c0+(a.y1-a.c0)*sc]}
 const sm=S(ks);return [a.x0+(a.st.p[0]-a.x0)*sm,a.z0+(a.st.p[1]-a.z0)*sm,a.h0+fkAng(a.st.hd-a.h0)*sm,a.c0+(a.y1-a.c0)*sc]}
function fkAlignBlocked(f,a){const L=a.via?Math.hypot(a.via[0]-a.x0,a.via[1]-a.z0)+Math.hypot(a.st.p[0]-a.via[0],a.st.p[1]-a.via[1]):Math.hypot(a.st.p[0]-a.x0,a.st.p[1]-a.z0);
 const n=Math.max(8+(a.ku?8:0),Math.ceil(L/.1),Math.ceil(Math.abs(fkAng(a.st.hd-a.h0))/.04)),cy=f.cy;let why=null;
 for(let i=1;i<=n&&!why;i++){const q=fkAlignPose(a,i/n);f.cy=q[3];if(!fkFree(f,q[0],q[1],q[2]))why=FK.why||'?'}
 f.cy=cy;return why}
// "wire guidance" (Dec 21 2026: Justin could barely get in; a lane is only ~.2 m wider than a rack each side): driving
// (either way) nearly straight along the line into the stop the HUD is sending him to, or along the middle of the lane /
// trailer / outfeed nose the truck is in, the truck eases onto that line and square to it (FK_RAIL /s), if that's clear
const FK_RAIL=3; // (inside a lane / trailer: up to FK_FUNLAT m off its middle / FK_FUNANG off square)
function fkRail(f,dt){const lines=[],st=FK.hint&&FK.hint.st,K=FK.keys;if(K.a||K.d||K.arrowleft||K.arrowright)return; // (steering: the driver has it)
 // (the stop's own line: fkFunnel, only within FK_FUNLAT / FK_FUNANG)
 if(f.toks&&f.toks.length){const zs=fkStatic().zones.concat(fkDyn().zones);for(const z of zs)if(z.tok!=='out'&&f.toks.includes(z.tok)&&fkIn(z.s,[f.x,f.z]))lines.push({c:z.s.c,u:fkZAx(z.s),m:FK_FUNLAT,a:FK_FUNANG})}
 for(const L of lines){const dx=f.x-L.c[0],dz=f.z-L.c[1],lat=dx*L.u[1]-dz*L.u[0];if(Math.abs(lat)>L.m)continue;
  const lh=Math.atan2(L.u[0],L.u[1]),d0=fkAng(lh-f.hd),dh=Math.abs(d0)<Math.PI/2?d0:fkAng(lh+Math.PI-f.hd);if(Math.abs(dh)>L.a)continue;
  if(Math.abs(lat)<.005&&Math.abs(dh)<.002)return;const k=Math.min(1,FK_RAIL*dt),nl=-lat*k,x=f.x+L.u[1]*nl,z=f.z-L.u[0]*nl,h=f.hd+dh*k;
  if(fkFree(f,x,z,h)){f.x=x;f.z=z;f.hd=h}return}}
function fkSay(t){FK.msg=t;FK.msgT=3;if(FK.f)fkHud(FK.f)}
function fkE(){const f=FK.f;if(!f||FK.act)return;if(Math.abs(FK.v)>FK_ESTOP){fkSay('Stop The Truck First');return}
 const c=fkAt(f);if(!c){fkSay(f.load?'Line The Rack Up With A Trailer Spot Or The Back Of A Lane':'Line The Forks Up With A Rack');return}
 if(c.why){fkSay(c.why);return}
 const st=c.st,y=st.y,pick=!f.load;
 const base={t:0,x0:f.x,z0:f.z,h0:f.hd,c0:f.cy,st,pick,done:false,y1:pick?y-.06:y+.06,y2:pick?y+.12:y-.04};FK.rkOff=0;if(f.rk)f.rk.g.position.z=.85; // (set down: the forks stay in its pockets)
 let a=fkAlignSet(Object.assign({},base)),bl=fkAlignBlocked(f,a);
 // straight on blocked (or from the box, well off the line): in through a point on the spot's line, the nearest that's clear
 if(bl){const q=fkBoxAt(st,f.x,f.z),B=fkBoxOf(st),u=[Math.sin(st.hd),Math.cos(st.hd)],s0=Math.min(-.05,q[0]);
  for(const sv of[s0,s0-.5,s0+.5,s0-1,s0+1,-1.5,-2.2,-B.b]){if(sv>-.05||sv<-B.b-.2)continue;const v=fkAlignSet(Object.assign({},base,{via:[st.p[0]+u[0]*sv,st.p[1]+u[1]*sv]}));
   const vb=fkAlignBlocked(f,v);if(!vb){a=v;bl=null;break}}}
 FK.alignWhy=bl;if(bl){fkSay(bl==='roof'?FK_ROOFMSG:'Something\'s In The Way: Back Up And Try Again');return}
 FK.v=0;FK.act=a}
function fkDo(f,a){const st=a.st;
 if(a.pick){if(st.kind==='out'){if(!rackHere(rackLine.L[5]))return false;f.job={k:'out'};WHJ.outBusy=f}
  else{f.job={k:'pull',lane:st.k,tk:null};WHJ.stock[st.k].lock=f}
  if(!whPick(f,st)){if(st.kind!=='out')WHJ.stock[st.k].lock=null;if(WHJ.outBusy===f)WHJ.outBusy=null;f.job=null;fkSay('Nothing There To Pick Up');return false}
  f.job.got=1;FK.sug=null; // (FK.moved counts a rack once, when it's set down)
 fkSay(st.kind==='out'?'Got It: A Full Rack Off The Outfeed':`Got It: The Oldest Rack From Lane ${st.k+1}`);return true}
 if(st.kind==='tr'){if(!whTrOpen(st.tk)){fkSay('That Trailer Can\'t Take It');return false}st.tk.res++;whDrop(f,st);fkSay(`Loaded: Dock ${st.tk.dock+1} Has ${st.tk.n} / ${WH_TR_N}`)}
 else{WHJ.stock[st.k].lock=f;whDrop(f,st);fkSay(`Put Away In Lane ${st.k+1}`)}
 if(f.job){whJobDone(f,f.job);f.job=null}FK.moved++;FK.sug=null;FK.alignWhy=null;return true}
// ---------- what to do next (the HUD's job line and the floor marker) ----------
// (mirrors warehouse.js's job list, whNextJob / whDest, without claiming anything)
function fkPlan(f){const open=WHJ.trs.filter(whTrOpen).sort((p,q)=>p.due-q.due);
 if(f.load){
  // a trailer no AI forklift is in (or on its way into) first; one that is: put the rack away instead rather than wait on
  // the road, unless the truck is nearly there already (it keeps that trailer and waits)
  const h=FK.hint&&FK.hint.st,near=h&&h.kind==='tr'&&open.includes(h.tk)&&Math.hypot(WH.P(...h.e)[0]-f.x,WH.P(...h.e)[1]-f.z)<12;
  const inLane=h&&h.kind==='back'&&(f.toks||[]).includes('L'+h.k)&&WHJ.stock[h.k]&&!WHJ.stock[h.k].lock;  // (already in the lane it was sent to: keep it)
  const tk0=near?h.tk:inLane?null:open.find(k=>!whTokHeld('tr'+k.dock,f));
  if(tk0||!inLane&&open.length&&!WHJ.stock.some(ln=>!ln.lock&&whPutSpot(ln))){const tk=tk0||open[0];return {t:`Load The Rack On The Trailer At Dock ${tk.dock+1}`,st:fkSpot(whStop('tr',{tk,i:Math.max(0,TRUCK_N-1-tk.n)}))}}
  const ok=k=>k!=null&&WHJ.stock[k]&&!WHJ.stock[k].lock&&whPutSpot(WHJ.stock[k]);
  if(inLane)FK.sug=h.k;if(!ok(FK.sug)){const k=whPutLane();FK.sug=k<0?null:k}
  if(FK.sug==null)return {t:'The Warehouse Is Full: Wait For A Trailer',st:null};
  const s=whPutSpot(WHJ.stock[FK.sug]);return {t:`Put It Away In Lane ${FK.sug+1} (From The Back Aisle)`,st:fkSpot(whStop('back',{k:FK.sug,j:s.j,l:s.l}))}}
 const rl=rackLine,there=rackHere(rl.L[5]),coming=rackHere(rl.L[4]);
 if((there||coming)&&!(WHJ.outBusy&&WHJ.outBusy!==f)){const to=open.length?`To Dock ${open[0].dock+1}`:'Into Storage';
  return {t:there?`Take The Full Rack Off The Outfeed ${to}`:'A Full Rack Is Coming: Head To The Outfeed',st:fkSpot(whStop('out'))}}
 const need=open.find(whNeedsFifo)||(open.length&&!there&&!coming?open[0]:null);
 if(need){const k=whOldest();if(k>=0&&!WHJ.stock[k].lock){const s=whPickSpot(WHJ.stock[k]);
  return {t:`Pull The Oldest Rack From Lane ${k+1} For Dock ${need.dock+1}`,st:fkSpot(whStop('front',{k,j:s.j,l:s.l}))}}}
 return {t:'Wait By The Outfeed For The Next Full Rack',st:fkSpot(whStop('out'))}}
// the floor marker: a yellow outline where the truck should stop and a bobbing arrow over the rack spot (in `scene`,
// made once, not disposed with the world)
// + two guide lines on the floor where the forks must go (fork pairs at x +-.34), led back toward the approach; all of it
// yellow, green when the truck is lined up (in E's reach). One material, recoloured: nothing made per frame.
const FK_YEL=new T.Color('#ffd21f'),FK_GRN=new T.Color('#2ee86a');
// The floor lines (outline + fork lines, material ml) draw on top of everything (depthTest off, renderOrder 990) while
// the spot is within FK_NEAR+2 m of the truck, so a rack carried on the forks doesn't hide them in the seat view;
// farther off they're depth-tested again (no lines showing through walls / racks across the warehouse). The arrow
// (material m) is always depth-tested.
function fkMarker(){if(FK.mk)return FK.mk;const g=new T.Group(),m=new T.MeshBasicMaterial({color:'#ffd21f',transparent:true,opacity:.85,toneMapped:false,depthWrite:false}),ml=m.clone();
 const L=FK_BODY.z1-FK_BODY.z0,W=FK_BODY.hw*2+.3,zc=(FK_BODY.z1+FK_BODY.z0)/2,bar=(w,d,x,z)=>{const o=new T.Mesh(new T.BoxGeometry(w,.02,d),ml);o.renderOrder=990;o.position.set(x,.035,z);g.add(o)};
 bar(W,.08,0,zc-L/2);bar(W,.08,0,zc+L/2);bar(.08,L-.08,-W/2,zc);bar(.08,L-.08,W/2,zc);
 for(const x of[-.34,.34]){bar(.14,4.2,x,.25);bar(.34,.08,x,2.31)}                                    // fork lines (z -1.85..2.35) and their end ticks
 const ar=new T.Mesh(new T.ConeGeometry(.28,.6,4),m);ar.rotation.x=Math.PI;g.add(ar);g.visible=false;scene.add(g);return FK.mk={g,ar,m,ml,on:false,top:null}}
// what the guide shows (every .1 s): the usable spot nearest the forks within FK_NEAR m (the planned one wins a tie),
// else the plan's spot. g = {st, d (m from the forks' middle to the rack spot), a (rad off square), use (a spot E can
// work), s: 'ok' lined up | 'ang' close enough but crooked | 'far'}
function fkGuide(f){const u=[Math.sin(f.hd),Math.cos(f.hd)],fx=f.x+u[0]*1.8,fz=f.z+u[1]*1.8,hid=FK.hint&&FK.hint.st&&FK.hint.st.id;let b=null,bs=1e9;
 const at=(st,use)=>{const d=Math.hypot(st.rp[0]-fx,st.rp[1]-fz),a=Math.abs(fkAng(st.hd-f.hd));return {st,d,a,use,s:!use?'far':fkReach(st,f,d,a)?'ok':d<FK_TOL?'ang':'far'}};
 for(const c of fkCands(f)){if(c.why)continue;const g=at(c.st,true);if(g.d>FK_NEAR)continue;const sc=g.d+g.a+(c.st.id===hid?-.5:0);if(sc<bs){bs=sc;b=g}}
 if(!b&&FK.hint&&FK.hint.st)b=at(FK.hint.st,fkCands(f).some(c=>!c.why&&c.st.id===hid));
 return b}
// ---------- every frame (main.js loop, instead of movePlayer) ----------
function fkTick(dt){const f=fkEnsure();if(!f)return;
 // the AI runs the line: anything that's down anyway gets fixed by the line crew, supplies stay topped up
 FK.fixT-=dt;if(FK.fixT<=0&&R){FK.fixT=1.5;
  if(typeof autoFix==='function')ST.forEach((s,i)=>{const q=R.st[i];if(q&&q.state!=='ok'&&q.state!=='purge')autoFix(i,'The line crew')});
  R.caps=Math.max(R.caps,60);R.chemW=Math.max(R.chemW,60);R.chemR=Math.max(R.chemR,60);if(R.scrap>50)R.scrap=0;if(R.sbin>4)R.sbin=0;if(R.rbin>6)R.rbin=0;
  if(Array.isArray(R.spill)&&R.spill.length)R.spill.length=0}
 FK.fid=(FK.fid||0)+1;
 // racks the truck is already in (one rolled into it, or a world change): it may drive out of them
 {const sh=fkShapes(f,f.x,f.z,f.hd),o=new Set();for(const R of fkRacks())if(fkRackHit1(f,sh,f.x,f.z,f.hd,R))o.add(R.id);FK.ovl=o.size?o:null;if(o.size)FK.ovlN=(FK.ovlN||0)+1}
 FK.rfO=fkRoofHit(f,f.x,f.z,f.hd); // (and a trailer roof it's already up against)
 const K=FK.keys,a=FK.act;
 if(a){a.t+=dt;
  if(!a.done){const k=Math.min(1,a.t/a.T),q=fkAlignPose(a,k);f.x=q[0];f.z=q[1];f.hd=q[2];f.cy=q[3];
   if(k>=1){a.done=true;a.t=0;a.ok=fkDo(f,a);FK.rkC=null;if(!a.ok)a.y2=a.y1}}
  else{const k2=Math.min(1,a.t/.35);f.cy=a.y1+(a.y2-a.y1)*k2;if(k2>=1)FK.act=null}}
 else{
  const thr=(K.w?1:0)-(K.s?1:0),st=((K.a||K.arrowleft)?1:0)-((K.d||K.arrowright)?1:0),hi=f.cy>FK_HIGH,want=thr>0?(hi?FK_CRAWL:FK_V):thr<0?-(hi?FK_CRAWL:FK_VR):0;FK.hi=hi&&(thr!==0||Math.abs(FK.v)>.1); // (forks up: a crawl, FK_HIGH)
  const rate=thr===0||thr*FK.v<0?FK_BRK:FK_ACC;FK.v+=Math.max(-rate*dt,Math.min(rate*dt,want-FK.v));
  const turnK=Math.max(.4,Math.min(1,Math.abs(FK.v)/1.6)),dh=st*FK_STEER*turnK*dt*(FK.v<-.05?-1:1);
  if(Math.abs(FK.v)>1e-3||dh){
   const u=[Math.sin(f.hd),Math.cos(f.hd)],h2=f.hd+dh,u2=[Math.sin(h2),Math.cos(h2)],ax=f.x+u[0]*(FK_PIV+FK.v*dt),az=f.z+u[1]*(FK_PIV+FK.v*dt);
   // the full move, else just straight on, else just the turn (so it slides off whatever it touched)
   const tries=[[ax-u2[0]*FK_PIV,az-u2[1]*FK_PIV,h2],[f.x+u[0]*FK.v*dt,f.z+u[1]*FK.v*dt,f.hd],[f.x+u[0]*FK_PIV-u2[0]*FK_PIV,f.z+u[1]*FK_PIV-u2[1]*FK_PIV,h2]];
   if(!dh)tries.length=2;if(Math.abs(FK.v)<1e-3)tries.splice(1,1);let moved=-1,roof=false;for(let i=0;i<tries.length;i++){const [x,z,h]=tries[i];if(fkFree(f,x,z,h)){f.x=x;f.z=z;f.hd=h;moved=i;break}if(FK.why==='roof')roof=true}
   if(moved<0||(dh&&moved===tries.length-1&&tries.length>1))FK.v=0
   if(roof&&thr&&FK.v===0){FK.msg=FK_ROOFMSG;FK.msgT=2;FK.hitT=0}   // (too high for the trailer: say so, backing off isn't the cure)
   else if(moved<0&&thr){FK.hitT=(FK.hitT||0)+dt;FK.hitDir=thr}else if(thr)FK.hitT=0;   // (driving into something: fkhelp.js says back off a bit)
   if(moved<0&&FK.why==='forklift'&&FK.whyF&&(thr||st)){if(FK.blkF!==FK.whyF){FK.blkF=FK.whyF;FK.blkT=0}FK.blkT+=dt}else if(thr||st)FK.blkT=0}
  if(Math.abs(FK.v)>.05)fkRail(f,dt);fkFunnel(f,dt);
  const lift=((K.arrowup||K.pageup)?1:0)-((K.arrowdown||K.pagedown)?1:0);
  if(lift)fkLiftTo(f,f.cy+lift*FK_LIFT*dt)}
 whPlace(f);f.toks=fkToks(f);fkHold(f);if(Math.abs(FK.v)>.2||FK.act)FK.mvT=WHJ.t;fkUnjam(f,dt);
 P.x=f.x;P.z=f.z;P.y=0;P.vy=0; // the minimap dot and the warehouse's map / shadow camera follow the truck
 // (the look eases back to straight ahead in fkcam.js)
 FK.msgT-=dt;FK.hT-=dt;if(FK.forkWhy){if(FK.forkWhy!==FK.fw0){FK.fw0=FK.forkWhy;FK.fwT=2.5}}else FK.fw0=null;FK.fwT=(FK.fwT||0)-dt;if(FK.hT<=0){FK.hT=.25;FK.hint=fkPlan(f);fkHud(f)}
 FK.gT-=dt;if(FK.gT==null||FK.gT<=0){FK.gT=.1;FK.guide=FK.act?null:fkGuide(f)}
 const mk=fkMarker(),G=FK.act?{st:FK.act.st,s:'ok'}:FK.guide,s=G&&G.st;mk.g.visible=!!s;
 if(s){mk.g.position.set(s.p[0],0,s.p[1]);mk.g.rotation.y=s.hd;mk.ar.position.set(0,3.2+Math.sin(performance.now()/260)*.25,1.8);
  const on=G.s==='ok';if(on!==mk.on){mk.on=on;mk.m.color.copy(on?FK_GRN:FK_YEL);mk.ml.color.copy(on?FK_GRN:FK_YEL)}
  const top=Math.hypot(s.p[0]-f.x,s.p[1]-f.z)<FK_NEAR+2;if(top!==mk.top){mk.top=top;mk.ml.depthTest=!top;mk.ml.needsUpdate=true}}}
function fkHud(f){if(!FK.el)return;const h=FK.hint||{},s=h.st,dist=s?Math.hypot(s.p[0]-f.x,s.p[1]-f.z):0,at=FK.act?null:fkAt(f),g=FK.act?null:FK.guide;
 const w=typeof whHud==='function'?whHud():[];
 FK.el.innerHTML=`<div class="fkJob">${h.t||''}${s&&dist>2?` <small>${Math.round(dist)} M</small>`:''}</div>`+(typeof fkhDir==='function'?fkhDir(f):'')+ // (the turn-by-turn line: fkhelp.js)

  (FK.hi?`<div class="fkMsg">Lower The Forks Before Driving <small>Mouse Wheel Down</small></div>`:'')+
  (FK.msgT>0&&FK.msg?`<div class="fkMsg">${FK.msg}</div>`:FK.forkWhy&&FK.fwT>0?`<div class="fkMsg">${FK.forkWhy}</div>`:'')+
  `<div class="fkStat">Racks You Moved: ${FK.moved} · Forks ${f.cy.toFixed(1)} M · ${Math.abs(FK.v*3.6).toFixed(0)} Km/H</div>`+w.join('')}
// the camera (fkCam, fkcam.js) is set just before the frame is drawn (drawMain is the last thing render.js's render() does,
// after it has placed its own camera for the lead), so render.js needs no change
{const draw0=drawMain;let t0=performance.now();drawMain=function(){const t=performance.now();FK.camDt=Math.min(.1,(t-t0)/1000);t0=t;if(FK.on&&FK.f&&running&&!INTRO.on&&!TITLE.on&&!MG.view)fkCam();else FK.camK=0;return draw0.apply(this,arguments)}}
