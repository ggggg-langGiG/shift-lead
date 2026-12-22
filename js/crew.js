// Shift Lead: the crew (loads after tutorial.js, before main.js). Justin, Dec 18 2026.
//
// SMOKE BREAK (B): a coworker walks over to the lead, they mumble a few words (muffled, you can't make them out) and
// nod, then the lead walks out the side door (scene.js buildHall: HALL.side), leans on the outside wall, pulls out a
// pack, takes one, lights it and smokes (puffs of smoke). Meanwhile the coworker covers the line: clears any fault
// (without the mini-games), purges the sniffer, doses the washer, refills the cap hopper, caps the reject lane, empties
// the bins and picks up spilled jugs. After SMOKE_T seconds (or B again once it's lit) the lead walks back in and the
// coworker walks off out the door. No write-ups while you're on the break (game.js wuBlocked: R.smk). Afterwards the
// line is luckier for LUCK_T seconds (game.js luck()), and the next break is SMOKE_CD seconds away (one in-game hour).
// HELPER (shop upgrade 'helper'): a second worker on the floor every shift. They do the floor jobs on their own (Justin,
// Dec 20 2026): every bin once it's HELP_BIN full, the cap hopper below HELP_CAPS % (a box off the pallet), spilled jugs,
// and the empty cap pallet swap with the pallet jack. No jams, trips or mini-games, and nothing they do is a write-up.
// Both walk real paths round the machines (navPath: A* over a .5 m grid of the hall floor). The belt loop is closed, so
// where they must cross a belt they step up over it.
// Tunable numbers: SMOKE_T, SMOKE_CD, LUCK_T, LUCK_K, HELP_V (config.js).

// ---------- paths ----------
const NAV={key:null,c:.5,x0:0,z0:0,W:0,H:0,cost:null};
// cost per cell: 0 = blocked (a machine, a wall column, a rack stack...), 1 = floor, 7 = a belt (crossed only if need be)
function navGrid(){if(NAV.key===world)return NAV;NAV.key=world;const b=HALL.pb,c=NAV.c;
 NAV.x0=b.x0;NAV.z0=b.z0;NAV.W=Math.floor((b.x1-b.x0)/c)+1;NAV.H=Math.floor((b.z1-b.z0)/c)+1;
 const C=NAV.cost=new Float32Array(NAV.W*NAV.H),sol=colliders.filter(q=>!q.walk&&!q.yb);
 for(let j=0;j<NAV.H;j++)for(let i=0;i<NAV.W;i++){const x=NAV.x0+i*c,z=NAV.z0+j*c;let v=1;
  for(const q of sol)if(inBox(x,z,q,.4)){v=0;break}
  if(v)for(const q of conveyors)if(inBox(x,z,q,.22)){v=7;break}
  C[j*NAV.W+i]=v}
 NAV.gs=new Float32Array(C.length);NAV.par=new Int32Array(C.length);NAV.cl=new Uint8Array(C.length);
 return NAV}
const navCell=(x,z)=>{const N=NAV,i=Math.max(0,Math.min(N.W-1,Math.round((x-N.x0)/N.c))),j=Math.max(0,Math.min(N.H-1,Math.round((z-N.z0)/N.c)));return j*N.W+i};
const navXZ=k=>[NAV.x0+(k%NAV.W)*NAV.c,NAV.z0+Math.floor(k/NAV.W)*NAV.c];
// the nearest open cell to cell k (plain: plain floor, not a belt); -1 if none within 8 m
function navFree(k,plain){const N=NAV,C=N.cost,W=N.W,ci=k%W,cj=Math.floor(k/W);
 for(let r=0;r<=16;r++){let best=-1,bd=1e9;
  for(let dj=-r;dj<=r;dj++)for(let di=-r;di<=r;di++){if(Math.max(Math.abs(di),Math.abs(dj))!==r)continue;const i=ci+di,j=cj+dj;
   if(i<0||j<0||i>=W||j>=N.H)continue;const q=j*W+i;if(C[q]&&(!plain||C[q]===1)){const d=di*di+dj*dj;if(d<bd){bd=d;best=q}}}
  if(best>=0)return best}
 return -1}
const DIRS8=[[1,0,1],[-1,0,1],[0,1,1],[0,-1,1],[1,1,1.414],[1,-1,1.414],[-1,1,1.414],[-1,-1,1.414]];
// a walking path from (ax,az) to (bx,bz) round everything solid: a list of [x,z] points (straightened where the floor is clear)
// strict: belts are walls (nobody hops a belt, Justin Dec 18 2026): returns null when the goal can't be reached on the floor
function navPath(ax,az,bx,bz,strict){const N=navGrid(),W=N.W,C=N.cost;
 const s=navFree(navCell(ax,az),!!strict),g=navFree(navCell(bx,bz),true);if(s<0||g<0)return strict?null:[[bx,bz]];
 const gs=N.gs,par=N.par,cl=N.cl;gs.fill(1e9);par.fill(-1);cl.fill(0);
 const hk=[],hv=[],gx=g%W,gy=Math.floor(g/W);
 const push=(f,v)=>{let i=hk.length;hk.push(f);hv.push(v);while(i>0){const p=(i-1)>>1;if(hk[p]<=hk[i])break;[hk[p],hk[i]]=[hk[i],hk[p]];[hv[p],hv[i]]=[hv[i],hv[p]];i=p}};
 const pop=()=>{const top=hv[0],lf=hk.pop(),lv=hv.pop();if(hk.length){hk[0]=lf;hv[0]=lv;let i=0;
  for(;;){const l=2*i+1,r=l+1;let m=i;if(l<hk.length&&hk[l]<hk[m])m=l;if(r<hk.length&&hk[r]<hk[m])m=r;if(m===i)break;[hk[m],hk[i]]=[hk[i],hk[m]];[hv[m],hv[i]]=[hv[i],hv[m]];i=m}}return top};
 const h=k=>{const dx=Math.abs(k%W-gx),dy=Math.abs(Math.floor(k/W)-gy);return dx+dy-.586*Math.min(dx,dy)};
 gs[s]=0;push(h(s),s);
 while(hk.length){const k=pop();if(k===g)break;if(cl[k])continue;cl[k]=1;const x=k%W,y=Math.floor(k/W);
  for(const [dx,dy,dl] of DIRS8){const nx=x+dx,ny=y+dy;if(nx<0||ny<0||nx>=W||ny>=N.H)continue;const q=ny*W+nx;if(!C[q]||cl[q]||(strict&&C[q]>1))continue;
   if(dx&&dy&&(!C[y*W+nx]||!C[ny*W+x]||(strict&&(C[y*W+nx]>1||C[ny*W+x]>1))))continue; // never cut a corner
   const ng=gs[k]+dl*(C[q]+C[k])/2;if(ng<gs[q]){gs[q]=ng;par[q]=k;push(ng+h(q),q)}}}
 if(g!==s&&par[g]<0)return strict?null:[[bx,bz]];
 const raw=[];for(let k=g;k>=0;k=par[k]){raw.push(navXZ(k));if(k===s)break}raw.reverse();
 const gp=navXZ(g),end=Math.hypot(gp[0]-bx,gp[1]-bz)<.5&&C[navCell(bx,bz)]===1?[bx,bz]:gp;
 const pts=[[ax,az],...raw.slice(1,-1),end];
 // straighten: skip points while the straight line between stays on plain floor
 const clear=(p,q)=>{const d=Math.hypot(q[0]-p[0],q[1]-p[1]),n=Math.ceil(d/.2);for(let k=1;k<n;k++){const f=k/n;if(C[navCell(p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f)]!==1)return false}return true};
 const out=[pts[0]];for(let i=0;i<pts.length-1;){let j=pts.length-1;while(j>i+1&&!clear(pts[i],pts[j]))j--;out.push(pts[j]);i=j}
 return out}
// A walk from (ax,az) to (bx,bz) that never crosses a belt on the floor: plain floor all the way if it can, otherwise to
// the near foot of the crossover stairs (plant.js), up, across the deck, down, and on from the far foot. Stair points
// carry a height as a third number ([x,z,y]: walkStep climbs them). Only with no stairs at all (or no way to them) does it
// fall back to the old path that steps over a belt.
function crossPath(ax,az,bx,bz){
 const d=navPath(ax,az,bx,bz,true);if(d)return d;
 // every staircase (plant.js stairsAll: the reject lane's and the sniffer's): the shortest walk over any of them
 let best=null,bl=1e9;
 for(const st of stairsAll)for(const k of[0,1]){const f=st.feet[k],g=st.feet[1-k];
  const p1=navPath(ax,az,f[0],f[1],true);if(!p1)continue;
  const p2=navPath(g[0],g[1],bx,bz,true);if(!p2)continue;
  const p=[...p1,...stairWay(k,st).slice(0,-1),...p2],L=pathLen(p);if(L<bl){bl=L;best=p}break}
 return best||navPath(ax,az,bx,bz)}
const pathLen=p=>{let L=0;for(let k=1;k<p.length;k++)L+=Math.hypot(p[k][0]-p[k-1][0],p[k][1]-p[k-1][1]);return L};

// ---------- walking ----------
// w: {x,z,y,face,walk,path,k,v}. Moves along w.path at w.v m/s, turning to face the way it goes; over a belt it steps
// up onto it and down the other side. Returns true once at the end of the path.
// On the crossover stairs (plant.js stairStep) they slow to the step rate, the height follows each step and poseMan
// puts each foot on its tread (w.stair).
function walkStep(w,dt){
 if(w.path&&w.k<w.path.length){const g0=stairStep(w.x,w.z,w.hd),v=g0?Math.min(w.v,g0.v):w.v;let left=v*dt;
  while(left>0&&w.k<w.path.length){const p=w.path[w.k],dx=p[0]-w.x,dz=p[1]-w.z,d=Math.hypot(dx,dz);
   if(d<=left){w.x=p[0];w.z=p[1];left-=d;w.k++}
   else{const f=left/d;w.x+=dx*f;w.z+=dz*f;if(d>1e-4)w.hd=Math.atan2(dx,dz);left=0}}
  w.walk+=dt*v*2.6}
 if(w.hd!==undefined){let da=w.hd-w.face;da=Math.atan2(Math.sin(da),Math.cos(da));w.face+=da*Math.min(1,dt*10)}
 const g=w.stair=stairStep(w.x,w.z,w.hd);
 if(g)w.y=g.y;else{const yb=inHall(w.x,w.z)?(onBelt(w.x,w.z)?1.02:0):outY(w.x,w.z);w.y+=(yb-w.y)*Math.min(1,dt*14)}
 return !w.path||w.k>=w.path.length}
const inHall=(x,z)=>x>HALL.x0&&x<HALL.x1&&z>HALL.z0&&z<HALL.z1;
const faceTo=(w,x,z)=>{w.hd=Math.atan2(x-w.x,z-w.z)};
// legs and arms: a walk swing, standing still, or bent over working (both arms down in front)
function poseMan(m,w,mode){const u=m.userData,sw=mode==='walk'?Math.sin(w.walk)*(w.amp!==undefined?w.amp:.6):0; // w.amp: a shorter stride (stepping back to a wall)
 m.position.set(w.x,w.y,w.z);m.rotation.y=w.face;u.body.rotation.x=0;
 u.legL.rotation.set(sw,0,0);u.legR.rotation.set(-sw,0,0);
 // working: bent at the waist (people.js u.bend), both hands busy in front
 if(mode==='work'){const b=Math.sin(tm*7)*.15;u.bend=.45;u.armL.rotation.set(-.95+b,0,0);u.armR.rotation.set(-.95-b,0,0);u.ikL=u.ikR=1}
 else{u.armL.rotation.set(-sw*.8,0,0);u.armR.rotation.set(sw*.8,0,0);if(w.carry)carryPose(m)}
 if(w.stair&&!(!w.carry&&mode!=='work'&&glbStairPose(m,w.stair)))stairLegs(m,w.stair,!!w.carry||mode==='work'); // on the crossover stairs: each foot on its tread (up: the loaded worker's stair clip)
 u.held.visible=!!w.carry}

// ---------- the coworker and the helper ----------
function makeNpc(name,vest){const m=personModel({vest,hat:'#f2f2f2',shirt:name==='helper'?'#5a5f66':'#7a2f2f',pants:name==='helper'?'#2f3640':'#44628f',skin:name==='helper'?'#c98e66':'#e9bf98'});m.visible=false;scene.add(m);
 const lab=label();lab.scale.set(1.3,.38,1);lab.position.y=2.6;lab.material.opacity=0;m.add(lab);
 return {name,vest,m,lab,x:0,z:0,y:0,face:0,walk:0,path:null,k:0,v:HELP_V,st:'off',job:null,wt:0,idle:0,carry:0,say:''}}
const CREW={R:null,world:null,cw:makeNpc('coworker','#2f9e5b'),hp:makeNpc('helper','#3d7dd8'),claim:{}};
const who=n=>n.name==='helper'?'Your helper':'Your coworker';
// where to stand to work on machine i: just off its footprint on the inside of the loop
function stSpot(i){const o=stObj[i],n=inN(i),e=Math.abs(n[0])*o.hw+Math.abs(n[1])*o.hd;return [o.cx+n[0]*(e+.8),o.cz+n[1]*(e+.8)]}
function spillSpot(){let x=0,z=0;R.spill.forEach(q=>{x+=q.x;z+=q.z});return [x/R.spill.length,z/R.spill.length]}
const prop=k=>props.find(p=>p.kind===k);
// put a machine right without its mini-game (the coworker on your smoke break), with the same result a clean fix gives
function autoFix(i,nm2){const s=ST[i],st=R.st[i];if(st.state==='ok')return;
 if(s.wash){R.chemW=R.chemR=100;say(`${nm2} dosed the washer. It starts up again.`);return} // washSim restarts it
 if(s.k==='vis'){const pv=pp[IX.vis];R.b.filter(b=>!b.gone&&(b.hold||(b.s<=pv+2&&b.s>pv-GAP*2.6))).forEach(b=>{b.insp=1;if(b.dirty||b.d==='smell'){b.gone=1;R.pulled++}});R.b.forEach(b=>{b.hold=0})}
 else if(s.k==='leak'&&st.leak){const m=R.mc[i];if(m&&m.plate){const bad=m.plate.filter(b=>b.leak);m.plate=m.plate.filter(b=>!b.leak);R.rej+=bad.length}st.leak=0}
 else if(s.k==='rej'){R.back.push(...R.lane.splice(0))}
 else if(s.k==='decap')R.scrap+=SCRAP_CAP*2; // the leftover caps go in the scrap bins
 st.state='ok';st.hard=0;st.fix=0;R.fixed++;say(`${nm2} cleared the ${nm(i)}.`)}
// The jobs worker n could take now, most urgent first. The helper: only the bins and spilled jugs. The coworker covering
// your break: everything that keeps the line going.
// The helper (Justin, Dec 20 2026: "isn't really doing shit"; "prioritize emptying all the bins, filling up the cap
// hopper, and I'll worry about the jam stuff"): empties every bin once it's HELP_BIN full (never near full), keeps the
// hopper topped up from the pallet below HELP_CAPS %, picks up spilled jugs, and swaps the empty pallet (pallet jack,
// below). Never jams, trips or mini-games.
const HELP_BIN=.35,HELP_CAPS=50;
// a cap box off the pallet and into the hopper (the coworker on your break, or the helper), with the lead's own pick-up
// and tip-in (player.js boxPose): 'caps' = walk to the pallet and pick one up, then 'caps2' = carry it to the hopper and
// tip it in
function capsJob(n,pri){const pal=prop('caps'),hop=prop('hopper');
 return {k:'caps',p:palSpot(pal,n),pri,look:null,anim:1,dur:BOX_TAKE,ok:()=>n.carry>0||R.boxes>0,
  start:()=>{if(R.boxes<=0||JK.ph!=='idle')return false;R.boxes--;n.carry=1;faceTo(n,pal.x,pal.z);const b=pal.g.userData.boxes[R.boxes];n.g=b?boxTakeG(b):null},
  act:()=>({k:'caps2',p:palSpot(hop,n,1.9),pri:0,look:null,anim:1,dur:BOX_LOAD,ok:()=>n.carry>0,
   start:()=>{faceTo(n,hop.x,hop.z);n.g=boxLoadG(hop)},act:()=>{n.carry=0;n.g=null;R.caps=100;say(`${who(n)} loaded the bulk cap hopper.`)}})}}
// where to stand to work at a prop: on its side facing the worker, d m from its middle (on clear floor)
function palSpot(p,n,d){d=d||1.35;navGrid();let best=null,bd=1e9;
 for(let a=0;a<8;a++){const an=a/8*Math.PI*2,x=p.x+Math.cos(an)*d,z=p.z+Math.sin(an)*d,k=navCell(x,z);if(NAV.cost[k]!==1)continue;const dd=Math.hypot(x-n.x,z-n.z);if(dd<bd){bd=dd;best=[x,z]}}
 return best||[p.x,p.z]}
function crewJobs(n){const cover=n.name==='coworker',J=[],add=(k,p,pri,act,look,ok)=>J.push({k,p,pri,act,look,ok:ok||(()=>true)});
 if(R.spill.length)add('spill',spillSpot(),R.spillWu?3:1,()=>clearSpill(who(n)),null,()=>R.spill.length>0);
 if(R.scrap>=(cover?60:HELP_BIN*100))add('scrap',stSpot(IX.decap),R.scrap>100?0:2,()=>{const ov=R.scrap>100;R.scrap=0;say(`${who(n)} emptied the decapper scrap-cap bins${ov?' and swept up the spilled caps':''}.`)},IX.decap,()=>R.scrap>0);
 if(rbinAt&&R.rbin>=(cover?RBIN/2:Math.max(1,RBIN*HELP_BIN)))add('rbin',rbinAt.spot,R.rbin>RBIN?0:2,()=>{R.rbin=0;say(`${who(n)} emptied the reject bucket.`)},null,()=>R.rbin>0);
 if(R.sbin>=(cover?SBIN/2:Math.max(1,Math.ceil(SBIN*HELP_BIN))))add('sbin',stSpot(IX.sniff),R.sbin>SBIN?0:2,()=>{R.sbin=0;say(`${who(n)} emptied the sniffer reject bin.`)},IX.sniff,()=>R.sbin>0);
 const pal=prop('caps'),hop=prop('hopper');
 // the cap hopper: the helper keeps it over half full, the coworker on your break refills it when it's low; not while
 // the lead is already carrying a box over, or the pallet is empty / being swapped
 if(pal&&hop&&R.boxes>0&&R.carry!=='caps'&&JK.ph==='idle'&&R.caps<(cover?35:HELP_CAPS))J.push(capsJob(n,R.caps<=15?0:2));
 // the helper swaps the empty pallet (pallet jack, jackTick)
 if(!cover&&JK.ph==='call'&&HALL.side)add('jack',HALL.side.inP,JK.due?-1:0,()=>{JK.ph='fetch';leave(n)},null,()=>JK.ph==='call');
 if(cover){
  ST.forEach((s,i)=>{const st=R.st[i];
   if(st.state==='trip'||st.state==='jam'){const d=s.wash&&doses[0];add('fix'+i,d?[d.x,d.z]:stSpot(i),0,()=>autoFix(i,who(n)),i,()=>R.st[i].state!=='ok')}
   else if(st.state==='drift'&&!(st.purge>0))add('cal'+i,stSpot(i),1,()=>{if(s.k==='sniff'){st.purge=PURGE;say(`${who(n)} started a sniffer purge.`)}else{st.state='ok';R.fixed++;say(`${who(n)} recalibrated the ${nm(i)}.`)}},i,()=>R.st[i].state==='drift'&&!(R.st[i].purge>0))});
  if(!washDown()&&(R.chemW<DOSE_LOW||R.chemR<DOSE_LOW)&&doses[0])add('dose',[doses[0].x,doses[0].z],2,()=>{R.chemW=R.chemR=100;say(`${who(n)} dosed the washer.`)},IX.chem);
  if(R.lane.length>=REJ_WARN&&R.st[IX.rej].state==='ok')add('rej',stSpot(IX.rej),2,()=>{const k=R.lane.length;R.back.push(...R.lane.splice(0));say(`${who(n)} capped ${k} jug${k>1?'s':''} in the reject lane and pushed them back.`)},IX.rej,()=>R.lane.length>0)}
 const other=n===CREW.cw?CREW.hp:CREW.cw;
 return J.filter(j=>!(other.job&&other.job.k===j.k)).sort((a,b)=>a.pri-b.pri||Math.hypot(a.p[0]-n.x,a.p[1]-n.z)-Math.hypot(b.p[0]-n.x,b.p[1]-n.z))}
const JOBTXT={spill:'picking up spilled jugs',scrap:'emptying the scrap-cap bins',sbin:'emptying the sniffer bin',rbin:'emptying the reject bucket',dose:'dosing the washer',caps:'getting caps',caps2:'loading the cap hopper',jack:'fetching the pallet jack',rej:'capping the reject lane'};
const jobTxt=j=>JOBTXT[j.k]||(j.k.startsWith('fix')?'fixing the '+nm(+j.k.slice(3)).toLowerCase():j.k.startsWith('cal')?'on the '+nm(+j.k.slice(3)).toLowerCase():'');
function goJob(n,j){n.job=j;n.path=crossPath(n.x,n.z,j.p[0],j.p[1]);n.k=0;n.st='walk'}
// ---------- keeping clear of the lead ----------
// The helper and the coworker walk round the lead instead of through him (npcTick calls npcWalk; walkStep itself is as it
// was, so the lead's own scripted walks and the coworker coming to talk aren't touched). Within AV_SEE m of him, and only
// if the way ahead comes closer than AV_R, they steer to the side with clear floor (never a machine, belt, wall or stair:
// avPen); if neither side has room they stop short, look for another way round, and after AV_WAIT s squeeze past. A spot
// he's standing on: they use the nearest clear spot beside him (avSpot). On the stairs, at the side door and while he
// drives a forklift nothing changes. No random numbers here: far from the lead a run is exactly as before.
const AV_R=.7,AV_SEE=2.4,AV_WAIT=2.2,AV_MAX=6,AV_BODY=.36;
// how far a body at (x,z) is into something solid (0 = clear floor)
function avPen(x,z){const b=HALL.pb;let m=Math.max(0,b.x0-x,x-b.x1,b.z0-z,z-b.z1);
 const one=(c,r)=>{const dx=x-Math.max(c.minx,Math.min(x,c.maxx)),dz=z-Math.max(c.minz,Math.min(z,c.maxz));if(Math.abs(dx)<r&&Math.abs(dz)<r)m=Math.max(m,r-Math.hypot(dx,dz))};
 for(const c of colliders)if(!c.walk&&!c.yb)one(c,AV_BODY);for(const c of conveyors)one(c,AV_BODY);
 return m}
// a straight walk from (x,z) along (ux,uz) for L m: clear floor (or at least no deeper than where it starts)
function avFloor(x,z,ux,uz,L,ok){const p0=Math.max(avPen(x,z),ok||0)+1e-6,n=Math.max(1,Math.ceil(L/.12));for(let k=1;k<=n;k++)if(avPen(x+ux*L*k/n,z+uz*L*k/n)>p0)return false;return true}
const avLine=(x,z,p)=>{const dx=p[0]-x,dz=p[1]-z,d=Math.hypot(dx,dz);return d<.05||avFloor(x,z,dx/d,dz/d,d,avPen(p[0],p[1]))} // (a work spot itself may be a touch closer to its machine);
// ... and it stays AV_R clear of the lead (already closer than that: every step must take them away from him)
function avLead(x,z,ux,uz,L){const d0=Math.hypot(P.x-x,P.z-z),n=Math.max(1,Math.ceil(L/.1));for(let k=1;k<=n;k++){const t=L*k/n;if(Math.hypot(P.x-x-ux*t,P.z-z-uz*t)<Math.min(AV_R,d0+.5*t)-1e-4)return false}return true}
// is the lead someone to walk round right now?
function avOn(n){if(typeof FK!=='undefined'&&FK.on)return false;if(Math.hypot(P.x-n.x,P.z-n.z)>AV_SEE||Math.abs(P.y-n.y)>1.2)return false;
 const sd=HALL.side,b=HALL.pb;if(sd&&Math.hypot(n.x-sd.x,n.z-sd.z)<1.2)return false;
 return n.x>b.x0&&n.x<b.x1&&n.z>b.z0&&n.z<b.z1&&!stairStep(n.x,n.z,n.hd)&&!onBelt(n.x,n.z)}
// the lead is on (or right by) the spot p: the nearest clear spot beside him that can be reached on the floor, or null
function avSpot(n,p){const a=n.avS;if(a&&a.p===p&&Math.hypot(P.x-a.lx,P.z-a.lz)<.12)return a.q;
 let q=null,bd=1e9;for(let r=.1;r<=1.31;r+=.15)for(let k=0;k<16;k++){const x=p[0]+Math.cos(k*Math.PI/8)*r,z=p[1]+Math.sin(k*Math.PI/8)*r,d=r+.25*Math.hypot(x-n.x,z-n.z);
  if(d<bd&&Math.hypot(P.x-x,P.z-z)>=AV_R+.03&&!avPen(x,z)&&avLine(x,z,p)){bd=d;q=[x,z]}}
 n.avS={p,q,lx:P.x,lz:P.z};return q}
// put floor points in front of path point k (back onto the way after stepping aside, or another way round the lead)
function avSplice(n,np){if(np&&np.length>2)n.path=[...n.path.slice(0,n.k),...np.slice(1,-1),...n.path.slice(n.k)]}
// another way to p with the floor round the lead closed off, if it isn't more than 14 m longer
function avRound(n,p){const N=navGrid(),was=[];for(let k=0;k<N.cost.length;k++){if(!N.cost[k])continue;const q=navXZ(k);if(Math.hypot(q[0]-P.x,q[1]-P.z)<AV_R+.05){was.push([k,N.cost[k]]);N.cost[k]=0}}
 let np=null;try{np=navPath(n.x,n.z,p[0],p[1],true)}finally{for(const [k,c] of was)N.cost[k]=c}
 return np&&np.length>2&&pathLen(np)<Math.hypot(p[0]-n.x,p[1]-n.z)+14?np:null}
// one step along the heading h (walkStep on a one-point path: stride, turning and height as always)
function avStep(n,h,v,dt){const path=n.path,k=n.k,v0=n.v;n.path=[[n.x+Math.sin(h)*9,n.z+Math.cos(h)*9]];n.k=0;n.v=v;walkStep(n,dt);n.path=path;n.k=k;n.v=v0}
function avHold(n,dt){const path=n.path;n.path=null;walkStep(n,dt);n.path=path}
// walkStep for the crew: returns true at the end of the path; n.hold = standing (waiting for him to move)
function npcWalk(n,dt){n.hold=false;
 const p=n.path&&n.path[n.k],on=p&&p.length<3&&avOn(n);
 if(n.avGo>0){n.avGo-=dt;if(!on||(n.avGo<=0&&Math.hypot(P.x-n.x,P.z-n.z)>AV_R))n.avGo=0;else n.avGo=Math.max(n.avGo,.01);return walkStep(n,dt)} // squeezing past
 if(!on){if(n.avT||n.avD){n.avT=n.avB=0;avBack(n)}return walkStep(n,dt)}
 // the point they're heading for, or a clear spot beside the lead if he's in the way of it
 const taken=Math.hypot(P.x-p[0],P.z-p[1])<AV_R,q=taken?avSpot(n,p):p,t=q||p,dx=t[0]-n.x,dz=t[1]-n.z,d=Math.hypot(dx,dz);
 if(q&&taken&&d<.12){n.k++;n.avD=1;return n.k>=n.path.length}
 const h=Math.atan2(dx,dz);
 if(q&&!taken&&avLead(n.x,n.z,Math.sin(h),Math.cos(h),Math.min(d,AV_SEE))){if(!n.avD||avLine(n.x,n.z,p)){n.avD=0;n.avT=Math.max(0,(n.avT||0)-dt);n.avB=0;return walkStep(n,dt)}avBack(n);return walkStep(n,dt)}
 // steer: the smallest turn either way that is clear of him and of everything solid (keeping to the side once chosen)
 const dl=Math.hypot(P.x-n.x,P.z-n.z),near=dl<AV_R,lh=Math.atan2(P.x-n.x,P.z-n.z);
 const room=s=>!avPen(P.x+Math.sin(lh+s*Math.PI/2)*(AV_R+.03),P.z+Math.cos(lh+s*Math.PI/2)*(AV_R+.03)); // is there a way past him on that side?
 let best=null,bc=1e9;
 if(q)for(const s of[1,-1]){if(!near&&!taken&&!room(s))continue;
  for(let a=0;a<=(near?180:105);a+=7.5){const c=a+(n.avD&&n.avD!==s?45:0);if(c>=bc)break;const g=h+s*a*Math.PI/180,ux=Math.sin(g),uz=Math.cos(g),L=Math.min(d,near?.35:.9);
   if(avLead(n.x,n.z,ux,uz,Math.min(d,near?.35:1.4))&&avFloor(n.x,n.z,ux,uz,L)){bc=c;best=[g,s,a];break}}}
 n.avT=(n.avT||0)+dt;
 if(best&&n.avT<AV_MAX){n.avD=best[1];n.avB=0;avStep(n,best[0],Math.min(n.v,d/dt),dt);return false}
 // no room either side: walk up to him and stop short, try another way round, then squeeze past
 n.avB=(n.avB||0)+dt;n.avD=n.avD||1;
 if(n.avB>=AV_WAIT||n.avT>=AV_MAX){n.avB=n.avT=0;n.avS=null;avBack(n);n.avGo=1.2;return walkStep(n,dt)}
 if(n.avB>.6&&n.avB-dt<=.6){const np=avRound(n,p);if(np){avSplice(n,np);n.avB=0}}
 const ux=Math.sin(h),uz=Math.cos(h);
 if(avLead(n.x,n.z,ux,uz,.25)&&avFloor(n.x,n.z,ux,uz,.25)){avStep(n,h,Math.min(n.v,d/dt),dt);return false}
 n.hd=lh;n.hold=true;if(!npcShift(n,dt))avHold(n,dt);else n.hold=false;return false}
// done stepping aside: if the straight line to the next point isn't clear floor from here, walk round to it
function avBack(n){n.avD=0;const p=n.path&&n.path[n.k];if(p&&p.length<3&&!avLine(n.x,n.z,p)&&inHall(p[0],p[1]))avSplice(n,navPath(n.x,n.z,p[0],p[1],true))}
// standing (idle, working, waiting) with the lead right on top of them: step away from him onto clear floor. true = moving
// (a little sooner if he's walking at them)
function npcShift(n,dt){const d=Math.hypot(P.x-n.x,P.z-n.z);
 const vx=(P.x-n.avX)/dt,vz=(P.z-n.avZ)/dt,cl=d>.02&&(vx*(n.x-P.x)+vz*(n.z-P.z))/d>1&&Math.hypot(vx,vz)<20?.35:0;n.avX=P.x;n.avZ=P.z; // cl: closing in (a jump, e.g. loading a slot, doesn't count)
 if(d>=(n.avM?AV_R+.04:AV_R-.08)+cl||!avOn(n)){n.avM=0;return false}
 const h=d>.02?Math.atan2(n.x-P.x,n.z-P.z):n.face+Math.PI;
 for(let a=0;a<=90;a+=15)for(const s of a?[1,-1]:[1]){const g=h+s*a*Math.PI/180;
  if(avLead(n.x,n.z,Math.sin(g),Math.cos(g),.3)&&avFloor(n.x,n.z,Math.sin(g),Math.cos(g),.3)){n.avM=1;avStep(n,g,3.4,dt);return true}}
 n.avM=0;return false}
// one worker's step: take the next job, walk there, work at it a moment (WORK_T), do it; with nothing to do, wander a bit
const WORK_T=1.6;
function npcTick(n,dt){
 if(n.st==='jack')return; // bringing a new cap pallet (jackTick poses them)
 if(n.st==='off'){n.m.visible=false;return}
 n.m.visible=true;let mode='stand';
 if(n.st==='leave'){if(npcWalk(n,dt)){n.st='off';n.m.visible=false;return}mode=n.hold?'stand':'walk'}
 else if(n.st==='walk'){
  if(n.job&&!n.job.ok()){n.job=null;n.st='idle';n.carry=0}
  else if(npcWalk(n,dt)){n.st='work';n.wt=0;if(n.job&&n.job.look!=null){const o=stObj[n.job.look];if(o)faceTo(n,o.cx,o.cz)}}
  else mode=n.hold?'stand':'walk'}
 else if(n.st==='work'){const j0=n.job;
  // a job with a start (the cap box: takes it off the pallet) runs it as the work begins; false = nothing to do after all
  if(j0&&j0.start&&!j0.started){j0.started=1;if(j0.start()===false){n.job=null;n.st='idle';n.idle=.5;n.g=null}}
  if(n.st==='work'){n.wt+=dt;const mv=!n.g&&npcShift(n,dt);if(mv){if(j0&&j0.look!=null){const o=stObj[j0.look];if(o)faceTo(n,o.cx,o.cz)}}else npcWalk(n,dt);mode=mv?'walk':j0&&j0.anim&&n.g?'box':'work';
   if(n.wt>=(j0&&j0.dur?j0.dur:WORK_T*(j0&&j0.k.startsWith('fix')?1.6:1))){const j=n.job;n.job=null;n.st='idle';n.idle=1.5+Math.random()*2;n.g=null;
    const next=j&&j.ok()?j.act():null;if(next)goJob(n,next)}}}
 else if(n.st==='idle'||n.st==='roam'){
  const j=crewJobs(n)[0];
  if(j)goJob(n,j);
  else if(n.st==='roam'){if(npcWalk(n,dt))n.st='idle';else mode=n.hold?'stand':'walk'}
  else{if(npcShift(n,dt))mode='walk';else npcWalk(n,dt);n.idle-=dt;if(n.idle<=0){const c=loopCentre(),p=[wx(c[0])+(Math.random()*2-1)*5,wz(c[1])+(Math.random()*2-1)*4];n.path=crossPath(n.x,n.z,p[0],p[1]);n.k=0;n.st='roam';n.idle=6+Math.random()*8}}}
 if(mode==='box'&&!n.g)mode='stand';
 if(mode==='box'){poseMan(n.m,n,'stand');boxPose(n.m,n.g,dt)}else poseMan(n.m,n,mode);
 // name tag: who they are and what they're on; fades in near the lead like the machines' tags
 const txt=n.job?jobTxt(n.job):n.st==='leave'?'heading out':n===CREW.cw&&R&&R.smk?'covering the line':'on the floor';
 if(txt!==n.say){n.say=txt;setLabel(n.lab,n.name==='helper'?'Helper':'Coworker',txt,n.vest)}
 fadeTag(n.lab,Math.hypot(P.x-n.x,P.z-n.z)-.5,dt)}
// The side door's stoop: floor height, then steps down to the yard past its far end (scene.js buildHall, sd.T1). The
// door swings out toward the other end, so anyone coming up the steps walks round the open door, never into it.
function outY(x,z){const sd=HALL.side;if(!sd)return 0;const a=(x-sd.x)*sd.t[0]+(z-sd.z)*sd.t[1];return a>sd.T1?-Math.min(YD,a-sd.T1):0}
const doorIn=sd=>[sd.P2(sd.T1+.9,-1.5),sd.P2(.7,-1.2),sd.P2(.12,-.3),sd.P2(.1,.5)]; // up the steps, round the open door, in
// walk in through the side door (from outside) to (x,z): the start of the path, or (far) a point on its way in
function enterTo(n,x,z,near){const sd=HALL.side;let path;
 if(sd){path=[...doorIn(sd),...crossPath(sd.inP[0],sd.inP[1],x,z)];
  if(near&&pathLen(path)>near){let L=pathLen(path),k=0;while(k<path.length-2&&L-Math.hypot(path[k+1][0]-path[k][0],path[k+1][1]-path[k][1])>near){L-=Math.hypot(path[k+1][0]-path[k][0],path[k+1][1]-path[k][1]);k++}while(k>0&&path[k].length>2)k--;path=path.slice(k)}} // never start them part-way up the stairs
 else{const c=loopCentre();path=[[wx(c[0]),wz(c[1])],[x,z]]}
 Object.assign(n,{x:path[0][0],z:path[0][1],y:0,path,k:1,walk:0,job:null,carry:0,st:'walk',say:''});
 n.face=n.hd=path.length>1?Math.atan2(path[1][0]-path[0][0],path[1][1]-path[0][1]):0;n.m.visible=true}
// a worker stopped with a cap box in their arms (the coworker as your break ends, a layout change): the box goes back on
// the pallet. Already in the air over the hopper: it counts as loaded. The pallet being swapped (jackTick): nothing to
// put it back on, and a full one is on its way; still waiting for the jack: the box is on it again, so no swap yet.
function boxBack(n){const g=n.g,c=n.carry;n.carry=0;n.g=null;if(!(c>0)||!R||!running)return;
 if(g&&g.k==='load'&&g.t>=BOX_LOAD*.55){R.caps=100;return} // (.55: where boxPose lets go of it, player.js)
 if(!/^(idle|wait|call|out2)$/.test(JK.ph))return;
 R.boxes=Math.min(PAL_N,R.boxes+1);if(JK.ph==='wait'||JK.ph==='call')JK.ph='idle'}
function leave(n){const sd=HALL.side;n.job=null;boxBack(n);
 if(!sd){n.st='off';return}
 n.path=[...crossPath(n.x,n.z,sd.inP[0],sd.inP[1]),...doorIn(sd).reverse().slice(0,-1),sd.P2(sd.T1+1.5,-1.5)];n.k=0;n.st='leave'}

// ---------- the cap pallet restock: a walkie pallet jack (Justin, Dec 20 2026) ----------
// "When I grab all four boxes off the pallet, a worker comes in with a walking hand jack and puts another pallet on."
// Once the pallet is empty (R.boxes 0) for JACK_WAIT s: the helper (if hired: as a job, he walks out the side door) or,
// not hired, the same blue-vest helper coming in just for this, drives an electric walk-behind pallet jack in through the
// side door (HALL.side), forks first, him walking behind holding the tiller. He slides the forks into the empty pallet,
// lifts it, backs it out and takes it out the door; outside (out of sight for JACK_SWAP s) he swaps it for a full one,
// brings that in the same way, sets it down in the same spot (R.boxes = PAL_N then) and takes the jack back out. A
// hired helper then comes back in to work; one who came only for this leaves.
// The jack drives on its own path (jackPath): A* over the crew's floor grid, but only through cells with JACK_CLR m of
// clear floor round them (machines, walls, racks, belts), so its body never sweeps through anything at a corner; it turns
// on the spot before it sets off on a new heading. The last bit into the pallet and the backing out are straight.
// No clear way (no side door, or the floor is too tight): the pallet is restocked after the wait without the jack being
// shown (radio line). The lead and the crew don't block it (it drives through people).
// State JK: ph idle / wait / call (helper asked) / fetch (helper walking out) / drive / lift / back / swap; JK.full = the
// pallet riding on it is the new full one (render.js shows its boxes).
const JACK_WAIT=5,JACK_SWAP=2,JACK_V=2.2,JACK_TURN=1.6,JACK_CLR=1.05,JACK_LIFT=.07,JACK_LATE=90;
const JK={ph:'idle',t:0,full:false,x:0,z:0,h:0,legs:null,li:0,k:0,load:false,roff:0,n:null,hired:false,mv:0,
 m:jackModel(),key:null};
function jackModel(){const g=new T.Group(),Y=mat('#f0a21a',{roughness:.5,metalness:.1}),K=mat('#1d1f22',{roughness:.7}),D=mat('#3a3e44',{roughness:.6,metalness:.3});
 const box=(p,w,h,d,m,x,y,z)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=true;p.add(o);return o};
 const cyl=(p,r,l,m,x,y,z)=>{const o=new T.Mesh(new T.CylinderGeometry(r,r,l,14),m);o.rotation.z=Math.PI/2;o.position.set(x,y,z);o.castShadow=true;p.add(o);return o};
 // forks (+z = the way the forks point; the origin is the middle of the forks on the floor) and the load backrest: they lift
 const fk=new T.Group();g.add(fk);g.userData.fork=fk;
 for(const s of[-1,1]){box(fk,.16,.05,1.15,D,s*.28,.055,0);box(fk,.12,.02,.1,D,s*.28,.03,.52)}
 box(fk,.74,.34,.06,K,0,.26,-.62);for(const s of[-1,0,1])box(fk,.04,.3,.04,D,s*.25,.27,-.585);
 for(const s of[-1,1])cyl(g,.035,.1,K,s*.28,.035,.5); // load wheels under the fork tips
 // drive unit: orange body, black top and bumper, the drive wheel and casters underneath
 box(g,.7,.6,.46,Y,0,.38,-.9);box(g,.72,.04,.48,K,0,.7,-.9);box(g,.74,.12,.04,K,0,.14,-1.14);
 box(g,.36,.06,.22,D,0,.75,-.92); // battery cover
 cyl(g,.11,.08,K,0,.11,-.92);for(const s of[-1,1])cyl(g,.05,.05,K,s*.27,.05,-.8);
 // tiller: from the top of the drive unit, leaning back toward the operator, a T head with two grips
 const tl=new T.Group();tl.position.set(0,.74,-1.0);tl.rotation.x=-.65;g.add(tl);
 const arm=new T.Mesh(new T.CylinderGeometry(.028,.032,.62,10),K);arm.position.y=.31;arm.castShadow=true;tl.add(arm);
 box(tl,.3,.09,.13,Y,0,.65,0);const gr=new T.Mesh(new T.CylinderGeometry(.022,.022,.52,10),K);gr.rotation.z=Math.PI/2;gr.position.set(0,.66,-.03);tl.add(gr);
 g.userData.grip=[-1,1].map(s=>{const o=new T.Object3D();o.position.set(s*.2,.66,-.03);tl.add(o);return o});
 g.visible=false;scene.add(g);return g}
// a dilated copy of the crew's floor grid: 1 = the jack's middle may be here (JACK_CLR m of plain floor all round)
const JG={key:null,r:0,o:null};
function jackGrid(r){const N=navGrid();if(JG.key===world&&JG.r===r)return JG.o;const W=N.W,H=N.H,C=N.cost,o=new Uint8Array(W*H),rc=Math.ceil(r/N.c);
 for(let j=0;j<H;j++)for(let i=0;i<W;i++){let f=1;
  for(let dj=-rc;dj<=rc&&f;dj++)for(let di=-rc;di<=rc;di++){if(di*di+dj*dj>rc*rc)continue;const x=i+di,y=j+dj;if(x<0||y<0||x>=W||y>=H||C[y*W+x]!==1){f=0;break}}
  o[j*W+i]=f}
 JG.key=world;JG.r=r;JG.o=o;return o}
// the nearest cell the jack may stand on to (x,z), within m metres; -1 if none
function jackCell(o,x,z,m){const N=NAV,k=navCell(x,z),W=N.W,ci=k%W,cj=Math.floor(k/W),R0=Math.ceil(m/N.c);let best=-1,bd=1e9;
 for(let dj=-R0;dj<=R0;dj++)for(let di=-R0;di<=R0;di++){const i=ci+di,j=cj+dj;if(i<0||j<0||i>=W||j>=N.H||!o[j*W+i])continue;const q=navXZ(j*W+i),d=Math.hypot(q[0]-x,q[1]-z);if(d<bd&&d<=m){bd=d;best=j*W+i}}
 return best}
// the jack's path from (ax,az) to (bx,bz): [x,z] points, or null
function jackPath(ax,az,bx,bz,o){const N=NAV,W=N.W,s=jackCell(o,ax,az,1.6),g=jackCell(o,bx,bz,1.6);if(s<0||g<0)return null;
 const gs=new Float32Array(W*N.H).fill(1e9),par=new Int32Array(W*N.H).fill(-1),cl=new Uint8Array(W*N.H),open=[[0,s]];gs[s]=0;
 const gx=g%W,gy=Math.floor(g/W),h=k=>Math.hypot(k%W-gx,Math.floor(k/W)-gy);
 while(open.length){let bi=0;for(let q=1;q<open.length;q++)if(open[q][0]<open[bi][0])bi=q;const k=open.splice(bi,1)[0][1];if(k===g)break;if(cl[k])continue;cl[k]=1;
  const x=k%W,y=Math.floor(k/W);
  for(const [dx,dy,dl] of DIRS8){const nx=x+dx,ny=y+dy;if(nx<0||ny<0||nx>=W||ny>=N.H)continue;const q=ny*W+nx;if(!o[q]||cl[q])continue;if(dx&&dy&&(!o[y*W+nx]||!o[ny*W+x]))continue;
   const ng=gs[k]+dl;if(ng<gs[q]){gs[q]=ng;par[q]=k;open.push([ng+h(q),q])}}}
 if(g!==s&&par[g]<0)return null;
 const raw=[];for(let k=g;k>=0;k=par[k]){raw.push(navXZ(k));if(k===s)break}raw.reverse();
 const clear=(p,q)=>{const d=Math.hypot(q[0]-p[0],q[1]-p[1]),n=Math.ceil(d/.2);for(let k=1;k<n;k++){const f=k/n;if(!o[navCell(p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f)])return false}return true};
 const out=[raw[0]];for(let i=0;i<raw.length-1;){let j=raw.length-1;while(j>i+1&&!clear(raw[i],raw[j]))j--;out.push(raw[j]);i=j}
 return out}
// plan both trips: the stoop outside the door (O), just inside (I), the floor path to the spot in front of the pallet
// (A) and the pallet (Pp). Tries a smaller clearance if the floor is tight. null: no way.
function jackPlan(){const sd=HALL.side,pal=prop('caps');if(!sd||!pal)return null;
 const O=sd.P2(.45,-1.0),I=sd.P2(.45,3.4); // (I deep enough that he swings round clear of the wall's columns when the jack turns there)
 for(const r of[JACK_CLR,.85,.7]){const o=jackGrid(r);
  // the side of the pallet with the most clear floor in front of it that the jack can reach
  let best=null;
  for(const d of[[1,0],[-1,0],[0,1],[0,-1]])for(const L of[2.1,2.5,3]){const A=[pal.x+d[0]*L,pal.z+d[1]*L];if(!o[navCell(A[0],A[1])])continue;
   const p=jackPath(I[0],I[1],A[0],A[1],o);if(!p)continue;const len=pathLen(p);if(!best||len<best.len)best={A,d,p,len};break}
  if(best){const P0=[pal.x,pal.z],inn=[O,I,...best.p.slice(1),best.A],out=[...inn].reverse();
   return {inn,out,A:best.A,Pp:P0,d:best.d}}}
 return null}
// how far behind the jack's middle the operator stands: his shoulders over the grips, arms reaching down to them
function jackBehind(m){const u=m.userData,d=u.dim,Lr=(d.L1+d.L2+d.hand)*.92;m.updateMatrixWorld(true);
 const shY=u.body.worldToLocal(u.armR.getWorldPosition(new T.Vector3())).y,gy=.74+.66*Math.cos(.65),gz=1.0+.66*Math.sin(.65);
 return gz+Math.sqrt(Math.max(.04,Lr*Lr-(shY-gy)*(shY-gy)))-.04}
function jackReset(){const pal=prop('caps');JK.m.visible=false;JK.ph='idle';JK.full=false;JK.load=false;JK.legs=null;
 JK.m.userData.fork.position.y=0;
 if(pal){pal.g.position.set(pal.x,0,pal.z);pal.g.rotation.y=0;pal.g.visible=true} // (visible: a reset during the 'swap' step, when the pallet is hidden outside, used to leave it invisible)
 if(JK.n&&JK.n.st==='jack'){JK.n.st='off';JK.n.m.visible=false}JK.n=null}
// set off on a run of legs: each {pts:[[x,z],...], rev (backing up: the heading stays put)}
function jackGo(legs,ph){JK.legs=legs;JK.li=0;JK.k=0;JK.ph=ph||'drive'}
const angD=(a,b)=>Math.atan2(Math.sin(a-b),Math.cos(a-b));
// one step along the legs; true when done
function jackMove(dt){const L=JK.legs[JK.li];if(!L)return true;JK.mv=0;
 const p=L.pts[JK.k];if(!p){JK.li++;JK.k=0;return JK.li>=JK.legs.length}
 const dx=p[0]-JK.x,dz=p[1]-JK.z,d=Math.hypot(dx,dz);
 if(d<1e-3){JK.k++;return false}
 if(!L.rev){const want=Math.atan2(dx,dz),da=angD(want,JK.h);
  if(Math.abs(da)>.08){const st=Math.sign(da)*Math.min(Math.abs(da),JACK_TURN*dt);JK.h+=st;JK.mv=.5;if(Math.abs(da)>.3)return false}} // turn on the spot first
 const v=Math.min(d,JACK_V*(L.rev?.6:1)*dt);JK.x+=dx/d*v;JK.z+=dz/d*v;JK.mv=1;if(v>=d-1e-4){JK.x=p[0];JK.z=p[1];JK.k++}
 return false}
// the operator: behind the tiller, hands on the grips, walking when the jack moves
function jackPose(dt){const n=JK.n;if(!n)return;const fx=Math.sin(JK.h),fz=Math.cos(JK.h),b=JK.bh||1.8;
 n.x=JK.x-fx*b;n.z=JK.z-fz*b;n.face=n.hd=JK.h;n.y=inHall(n.x,n.z)?0:outY(n.x,n.z);if(JK.mv)n.walk+=dt*JACK_V*2.6*(JK.mv>.6?1:.5);
 poseMan(n.m,n,JK.mv?'walk':'stand');JK.m.updateMatrixWorld(true);
 // (he faces the way the jack does, so the grip on the jack's -x side is the hand on his own -x side)
 for(const [k,s] of[[0,-1],[1,1]])handIK(n.m,armSide(n.m,s),JK.m.userData.grip[k].getWorldPosition(new T.Vector3()),1)
 n.m.userData.grips=JK.m; // a loaded model: people.js closes his hands on the grips after his pose is worked out (jackHands)
 if(n.say!=='jack'){n.say='jack';setLabel(n.lab,'Helper','bringing a new cap pallet',n.vest)}fadeTag(n.lab,Math.hypot(P.x-n.x,P.z-n.z)-.5,dt)}
// the loaded model's hands on the tiller's grips: palms over the bar, fingers round it, in line with the forearms
// (the rig's arms only bring his wrists near it: the hands hung open under the bar, 6-24 cm off). scene.js gripHand.
const JKH={dir:new T.Vector3(0,-.6,.8),up:new T.Vector3(0,.8,.6),palm:.09,lift:.04}; // in the jack's own directions; wrist to bar, bones over the bar
function jackHands(r,j){if((r.position.x-cam.position.x)**2+(r.position.z-cam.position.z)**2>1600)return;
 const G=r.userData.glb,H=G.hk||(G.hk=drvBones({sc:r}));if(!H.s.length)return;
 for(const e of H.all)e.q.copy(e.o.quaternion);H.on=true;r.updateMatrixWorld(true);j.updateMatrixWorld(true);
 for(const h of H.s){const g=j.userData.grip[h.sx<0?0:1],w=j.worldToLocal(g.getWorldPosition(new T.Vector3())).addScaledVector(JKH.dir,-JKH.palm).addScaledVector(JKH.up,JKH.lift);
  gripHand(h,j,j.localToWorld(w),JKH.dir,JKH.up)}}
// the jack and him at the door as they come into view (not for a frame where they were last)
function jackShow(){JK.mv=0;JK.m.position.set(JK.x,0,JK.z);JK.m.rotation.y=JK.h;jackPose(0)}
function jackTick(dt){if(!R)return;const pal=prop('caps');
 if(JK.ph==='idle'){if(R.boxes<=0&&pal&&!(P.grab&&P.grab.k==='take')){JK.ph='wait';JK.t=JACK_WAIT}return}
 if(!pal){jackReset();return}
 const n=CREW.hp,sd=HALL.side;
 const offscreen=()=>{R.boxes=PAL_N;say('A new pallet of cap boxes was dropped off at the cap pallet.');jackReset()};
 if(JK.ph==='wait'){JK.t-=dt;if(JK.t>0)return;
  JK.plan=jackPlan();if(!JK.plan){offscreen();return}
  // the helper on the floor takes it as a job (he finishes what he's on first); not hired: he comes in just for this
  JK.hired=!!S.upg.helper&&n.st!=='off'&&n.st!=='leave';
  if(JK.hired){JK.ph='call';JK.t=25;JK.due=0}else{JK.ph='out';JK.t=.3}return}
 // not out of the door after 25 s: the jack waits for him (it used to start without him, and he jumped across the hall
 // onto it). JK.due: it's his next job, before any overflowing bin (crewJobs). Still nothing JACK_LATE s later: the pallet
 // comes without the jack being shown, so the swap always gets done
 if(JK.ph==='call'){JK.t-=dt;if(JK.t<=0){if(n.st==='off'){JK.ph='out';JK.t=1.2}else if(!JK.due){JK.due=1;JK.t=JACK_LATE}else offscreen()}return}
 if(JK.ph==='fetch'){if(n.st==='off'){JK.ph='out';JK.t=1.2}else if(n.st!=='leave')leave(n);return}
 const pl=JK.plan;
 if(JK.ph==='out'){JK.t-=dt;if(JK.t>0)return;
  // in with the empty jack: forks first through the door, to the pallet, forks under it
  JK.n=n;n.st='jack';n.job=null;n.carry=0;n.g=null;n.m.visible=true;JK.bh=jackBehind(n.m);
  JK.x=pl.inn[0][0];JK.z=pl.inn[0][1];JK.h=Math.atan2(pl.inn[1][0]-JK.x,pl.inn[1][1]-JK.z);JK.m.visible=true;JK.m.userData.fork.position.y=0;jackShow();
  jackGo([{pts:pl.inn.slice(1)},{pts:[pl.Pp]}],'in1');return}
 if(JK.ph==='swap'){JK.t-=dt;if(JK.t>0)return;
  JK.full=true;pal.g.visible=true;JK.m.visible=true;n.m.visible=true;
  JK.x=pl.inn[0][0];JK.z=pl.inn[0][1];JK.h=Math.atan2(pl.inn[1][0]-JK.x,pl.inn[1][1]-JK.z);jackShow();
  jackGo([{pts:pl.inn.slice(1)},{pts:[pl.Pp]}],'in2');return}
 const fk=JK.m.userData.fork;
 if(JK.ph==='lift'||JK.ph==='drop'){JK.t+=dt;const e=Math.min(1,JK.t/.7),y=JK.ph==='lift'?e*JACK_LIFT:(1-e)*JACK_LIFT;fk.position.y=y;JK.mv=0;
  if(JK.load){pal.g.position.set(JK.x,y,JK.z);pal.g.rotation.y=JK.h+JK.roff}
  if(e>=1){if(JK.ph==='lift')jackGo([{pts:[pl.A],rev:true},{pts:pl.out.slice(1)}],'out1');
   else{JK.load=false;pal.g.position.set(pal.x,0,pal.z);pal.g.rotation.y=0;R.boxes=PAL_N;JK.full=false;say('A new pallet of cap boxes is in.');jackGo([{pts:[pl.A],rev:true},{pts:pl.out.slice(1)}],'out2')}}
  jackPose(dt);return}
 // driving
 const done=jackMove(dt);
 JK.m.position.set(JK.x,0,JK.z);JK.m.rotation.y=JK.h;
 if(JK.load){pal.g.position.set(JK.x,fk.position.y,JK.z);pal.g.rotation.y=JK.h+JK.roff}
 jackPose(dt);
 if(!done)return;
 if(JK.ph==='in1'){JK.load=true;JK.roff=angD(pal.g.rotation.y,JK.h);JK.ph='lift';JK.t=0}
 else if(JK.ph==='in2'){JK.ph='drop';JK.t=0}
 else if(JK.ph==='out1'){JK.ph='swap';JK.t=JACK_SWAP;JK.m.visible=false;pal.g.visible=false;n.m.visible=false} // outside: empty pallet off, full one on
 else if(JK.ph==='out2'){JK.m.visible=false;JK.ph='idle';JK.legs=null;fk.position.y=0;
  if(JK.hired&&S.upg.helper&&inHall(n.x,n.z)){n.st='idle';n.idle=.5;n.path=null;n.job=null;n.v=HELP_V} // (the jack is out, he's just inside the door: back to work from there)
  else if(JK.hired&&S.upg.helper){const c=loopCentre();n.st='off';enterTo(n,wx(c[0]),wz(c[1]));n.v=HELP_V}else{n.st='off';n.m.visible=false}JK.n=null}}

// ---------- smoke break props: cigarette, pack, lighter flame, smoke, speech bubbles ----------
const SMK={parts:[],bub:[]};
{const u=player.userData,white=mat('#f4f1ea'),tan=mat('#c98a3a');
 // (Justin, Dec 19 2026: the old one was "chunky": a real-size cigarette now, a few mm thick, and the tip is a small
 // glowing bead with only a faint glow round it)
 const cig=new T.Group();cig.position.set(0,-.01,0);cig.rotation.y=Math.PI;u.handR.add(cig);cig.visible=false; // held in the right hand (people.js palm anchor), pointing out past the fingers
 {const a=new T.Mesh(new T.CylinderGeometry(.0048,.0048,.062,10),white);a.rotation.x=Math.PI/2;a.position.z=.042;cig.add(a);
  const f=new T.Mesh(new T.CylinderGeometry(.005,.005,.022,10),tan);f.rotation.x=Math.PI/2;f.position.z=0;cig.add(f)}
 const ember=new T.Group();ember.position.z=.074;cig.add(ember);
 {const b=new T.Mesh(new T.SphereGeometry(.0052,10,8),new T.MeshBasicMaterial({color:'#ff5a14',toneMapped:false}));b.scale.z=.6;ember.add(b)}
 const glow=glowSprite('#ff6a1a',.03);glow.visible=true;ember.add(glow);
 const pack=new T.Mesh(new T.BoxGeometry(.058,.088,.022),mat('#e8e6e0'));pack.position.set(0,-.02,.02);u.handL.add(pack);pack.visible=false;
 {const band=new T.Mesh(new T.BoxGeometry(.06,.026,.024),mat('#b3261e'));band.position.y=.026;pack.add(band)}
 const lighter=new T.Mesh(new T.BoxGeometry(.024,.06,.012),mat('#2f6fd0',{roughness:.4}));lighter.position.set(0,0,.02);u.handL.add(lighter);lighter.visible=false;
 {const cap=new T.Mesh(new T.BoxGeometry(.025,.012,.013),mat('#c0c4c8',{metalness:.8,roughness:.3}));cap.position.y=.036;lighter.add(cap)}
 const flame=glowSprite('#ffc35a',.05);flame.position.set(0,.055,.02);u.handL.add(flame);
 Object.assign(SMK,{cig,ember,glow,pack,lighter,flame});
 // speech bubbles: a white bubble with scribbles in it (they're talking, but you can't make out a word)
 const tex=canvasTex(128,96,(g,w,h)=>{g.fillStyle='#fff';g.strokeStyle='#222';g.lineWidth=4;g.beginPath();g.roundRect?g.roundRect(6,6,116,62,22):g.rect(6,6,116,62);g.fill();g.stroke();
  g.beginPath();g.moveTo(40,66);g.lineTo(30,90);g.lineTo(60,66);g.closePath();g.fill();g.beginPath();g.moveTo(40,68);g.lineTo(30,90);g.lineTo(60,68);g.stroke();
  g.strokeStyle='#555';g.lineWidth=3;for(const y of[26,46]){g.beginPath();for(let x=22;x<=106;x+=2)g[x===22?'moveTo':'lineTo'](x,y+Math.sin(x*.35+y)*4);g.stroke()}});
 for(let k=0;k<2;k++){const s=new T.Sprite(new T.SpriteMaterial({map:tex,depthWrite:false,toneMapped:false,transparent:true}));s.scale.set(.6,.45,1);s.visible=false;scene.add(s);SMK.bub.push(s)}}
// a puff of smoke: soft grey sprites that drift up, grow and fade
function puff(p,v,size,life){let s=SMK.parts.find(q=>!q.on);
 if(!s){if(SMK.parts.length>=60)return;const sp=new T.Sprite(new T.SpriteMaterial({map:glowTex,color:'#eef0f2',transparent:true,depthWrite:false,opacity:.6}));scene.add(sp);s={sp,p:new T.Vector3(),v:new T.Vector3()};SMK.parts.push(s)}
 s.on=true;s.p.copy(p);s.v.copy(v);s.age=0;s.life=life;s.size=size;s.sp.visible=true}
function smokeParts(dt){flyTick(dt);for(const s of SMK.parts){if(!s.on)continue;s.age+=dt;if(s.age>=s.life){s.on=false;s.sp.visible=false;continue}
 s.v.multiplyScalar(1-.9*dt);s.v.y+=.12*dt;s.v.x+=.05*dt;s.p.addScaledVector(s.v,dt);s.sp.position.copy(s.p);const f=s.age/s.life;
 s.sp.scale.setScalar(s.size*(1+f*2.2));s.sp.material.opacity=.62*(1-f)*Math.min(1,s.age*6)}}
// arm poses: where each hand goes (people.js handIK reaches it), in the lead's body space, worked out from the figure
// itself (its shoulders and mouth), so they fit the built-in worker and a loaded model alike. null = hanging at rest.
const _q=new T.Quaternion(),_dn=new T.Vector3(0,-1,0);
const MOUTH_GLB=-.01; // the loaded worker's mouth, up from its head pivot (the built-in one's is .075)
function handAt(k,side){const u=player.userData;player.updateMatrixWorld(true);
 const sh=u.body.worldToLocal((side<0?u.armL:u.armR).getWorldPosition(new T.Vector3())),m=u.body.worldToLocal(u.head.localToWorld(new T.Vector3(0,u.glb?MOUTH_GLB:.075,.12))),L=u.dim.L1+u.dim.L2+u.dim.hand;
 const sx=Math.sign(sh.x)||side; // the arm's own side of the body (the loaded worker's armL is at +x: with side here his hands crossed in front of his face)
 switch(k){ // (sizes from the arm's length L, so they fit the built-in worker and the taller loaded one)
  case 'rest':return sh.clone().add(new T.Vector3(sx*.05,-L*.97,.04));
  case 'mouth':return m.clone().add(new T.Vector3(sx*(u.glb?.07:.02),-.015,u.glb?.09:.05)); // cigarette at the lips (the hand off to the side of the face)
  case 'hold':return new T.Vector3(sh.x*.8,sh.y-L*.6,L*.4);                     // held low in front, between drags
  case 'pack':return new T.Vector3(sx*.03,sh.y-L*.37,L*.43);                  // taking one out of the pack
  case 'chestL':return new T.Vector3(sx*.06,sh.y-L*.37,L*.39);                    // the pack (or lighter) held at the chest
  case 'pocketL':return new T.Vector3(sh.x*.95,sh.y-L*.86,L*.08);               // front left jeans pocket
  case 'flick':return new T.Vector3(sh.x*1.15,sh.y-L*.42,L*.62);                // the flick: arm out in front, wrist snapping
  case 'mouthL':return m.clone().add(new T.Vector3(sx*(u.glb?.08:.03),-.04,u.glb?.14:.09))}}            // the lighter up to the tip
// The smoke break, by hand (Justin, Dec 19 2026: no Mixamo smoking clip any more): the left hand takes the pack out of
// the front pocket, the right takes a cigarette, puts it in his mouth; the pack goes back, the lighter comes out, lights
// it, goes back; then a drag every CYC s (tip flares, a cloud breathed out after), and at the end he flicks the butt away
// (it arcs out, lands and smoulders on the ground a few seconds). Keyframes [time, pose]:
const KL=[[0,'rest'],[.4,'rest'],[1.0,'pocketL'],[1.4,'pocketL'],[2.0,'chestL'],[3.1,'chestL'],[3.6,'pocketL'],[4.1,'pocketL'],[4.6,'mouthL'],[5.4,'mouthL'],[5.9,'pocketL'],[6.3,'pocketL'],[6.8,'rest']],
 KR=[[0,'rest'],[1.6,'rest'],[2.2,'pack'],[2.8,'pack'],[3.3,'mouth'],[5.6,'mouth'],[6.2,'hold']];
const SM={pack:[1.2,3.85],cig:2.5,lighter:[3.85,6.1],flame:[4.6,5.3],lit:5.0,drags:6.2};
// 'rest' = no reach at all: the arm just hangs as the figure (or the loaded model's idle) has it; going to / from rest
// the reach fades in / out instead of aiming the hand at a made-up hanging spot (it swung the arm behind his back)
function keyPose(K,t,side){let a=K[0],b=K[K.length-1];for(let k=0;k<K.length-1;k++)if(t>=K[k][0]&&t<K[k+1][0]){a=K[k];b=K[k+1];break}
 if(t>=K[K.length-1][0])a=b;const f=a===b?1:armEase((t-a[0])/(b[0]-a[0])),ra=a[1]==='rest',rb=b[1]==='rest';
 if(ra&&rb)return;if(ra){reachBody(side,handAt(b[1],side),f);return}if(rb){reachBody(side,handAt(a[1],side),1-f);return}
 reachBody(side,handAt(a[1],side).lerp(handAt(b[1],side),f))}
// the lead's hand to a point in body space
const reachBody=(side,p,w=1)=>handIK(player,side,player.userData.body.localToWorld(p),w);
const CYC=4,DRAG=[.6,1.3,1.9]; // a drag: arm up (0-.6 s), hold at the mouth, arm down (1.3-1.9 s), breathe out
const FLICK=SMOKE_T-1.3,FL_GO=.28; // the flick starts here (B on the wall jumps to it once a drag is done); lets go FL_GO in
function smokePose(t,dt){const u=player.userData,s=R.smk;
 // B pressed: finish the drag in hand, then flick
 const c=(t-SM.drags)%CYC,inDrag=t>SM.drags&&c<DRAG[2];
 if(s.quit&&!inDrag&&t<FLICK){s.t=t=FLICK;s.quit=0}
 // leaning back on the wall: LEAN at the hips, the head tipped forward a touch
 u.body.rotation.x+=(-LEAN-u.body.rotation.x)*Math.min(1,dt*4);u.head.rotation.x+=(HEADT-u.head.rotation.x)*Math.min(1,dt*4);u.legL.rotation.set(-.12,0,0);u.legR.rotation.set(.05,0,0);
 keyPose(KL,t,-1);
 if(t<SM.drags)keyPose(KR,t,1);
 else if(t<FLICK){const f=c<DRAG[0]?armEase(c/DRAG[0]):c<DRAG[1]?1:c<DRAG[2]?1-armEase((c-DRAG[1])/(DRAG[2]-DRAG[1])):0;reachBody(1,handAt('hold',1).lerp(handAt('mouth',1),f))}
 else{const e=t-FLICK,f=e<FL_GO?armEase(e/FL_GO):Math.max(0,1-armEase((e-FL_GO-.2)/.6));
  if(e<FL_GO)reachBody(1,handAt('hold',1).lerp(handAt('flick',1),f));else reachBody(1,handAt('flick',1),f); // then the arm drops back to hanging
  if(e>=FL_GO&&!SMK.fly&&!s.flicked){s.flicked=1;flickButt()}}
 SMK.pack.visible=t>SM.pack[0]&&t<SM.pack[1];SMK.lighter.visible=t>SM.lighter[0]&&t<SM.lighter[1];
 if(!SMK.fly)SMK.cig.visible=t>SM.cig&&!s.flicked;
 const flameOn=t>SM.flame[0]&&t<SM.flame[1];SMK.flame.visible=flameOn;if(flameOn)SMK.flame.scale.setScalar(.045+.015*Math.random());
 if(s.lit!==flameOn&&flameOn&&typeof lighterSound==='function')lighterSound();s.lit=flameOn;
 if(SMK.fly)return;
 const lit=t>SM.lit,dragOn=t>SM.drags&&t<FLICK&&c>=DRAG[0]*.8&&c<DRAG[1];
 SMK.ember.visible=lit&&SMK.cig.visible;SMK.glow.scale.setScalar((t<SM.drags-.6||dragOn?.06:.03)*(1+.15*Math.sin(tm*13)));
 // a thin wisp off the tip, and a cloud breathed out after the light-up and after each drag
 s.wisp=(s.wisp||0)-dt;if(SMK.ember.visible&&s.wisp<=0){s.wisp=.25;SMK.ember.getWorldPosition(_v3);puff(_v3,new T.Vector3(0,.22,0),.035,2)}
 if(s.nx===undefined)s.nx=SM.drags+.2;
 if(t>=s.nx&&t<FLICK){s.nx=s.nx<SM.drags+1?SM.drags+DRAG[2]+.1:s.nx+CYC;const hd=player.userData.head;hd.updateMatrixWorld(true);const m=hd.localToWorld(new T.Vector3(0,.075,.2)),fw=new T.Vector3(Math.sin(R.smk.face),0,Math.cos(R.smk.face));
  for(let k=0;k<7;k++)puff(m,fw.clone().multiplyScalar(.5+Math.random()*.4).add(new T.Vector3((Math.random()-.5)*.25,.1+Math.random()*.15,(Math.random()-.5)*.25)),.13,2.6+Math.random())}}
// the flicked butt: off the fingers in an arc, tumbling, lands, lies smouldering a few seconds, gone
function flickButt(){const c=SMK.cig;scene.attach(c);c.visible=true;SMK.ember.visible=true;
 const fw=new T.Vector3(Math.sin(R.smk.face),0,Math.cos(R.smk.face)),sd=new T.Vector3(fw.z,0,-fw.x);
 SMK.fly={v:fw.multiplyScalar(2.6).addScaledVector(sd,-.6).add(new T.Vector3(0,1.6,0)),t:0,g:player.position.y+.006,down:false,spin:new T.Vector3(9,3,0)}}
function flyTick(dt){const F=SMK.fly;if(!F)return;const c=SMK.cig;F.t+=dt;
 if(!F.down){F.v.y-=9.8*dt;c.position.addScaledVector(F.v,dt);c.rotation.x+=F.spin.x*dt;c.rotation.y+=F.spin.y*dt;
  if(c.position.y<=F.g){c.position.y=F.g;F.down=F.t;F.v.set(0,0,0);c.rotation.set(0,c.rotation.y,0)}} // lies flat on the ground
 else{const a=F.t-F.down;SMK.glow.scale.setScalar(.03*Math.max(0,1-a/4));
  F.w=(F.w||0)-dt;if(a<3.5&&F.w<=0){F.w=.4;SMK.ember.getWorldPosition(_v3);puff(_v3,new T.Vector3(0,.18,0),.025,1.6)}
  if(a>5){SMK.fly=null;c.visible=false;cigHome()}}}
// the cigarette back in the right hand (after it was flicked away)
const CIG_HOME={p:SMK.cig.position.clone(),q:SMK.cig.quaternion.clone()};
function cigHome(){if(SMK.fly)return;const c=SMK.cig,h=player.userData.handR;if(c.parent!==h){h.add(c);c.position.copy(CIG_HOME.p);c.quaternion.copy(CIG_HOME.q);c.scale.set(1,1,1)}SMK.glow.scale.setScalar(.03)}
function resetArms(){const u=player.userData;u.armL.rotation.set(0,0,0);u.armR.rotation.set(0,0,0);u.foreL.rotation.set(0,0,0);u.foreR.rotation.set(0,0,0);u.body.rotation.x=0;u.head.rotation.set(0,0,0);
 if(!SMK.fly)SMK.cig.visible=false;SMK.pack.visible=SMK.lighter.visible=SMK.flame.visible=false;SMK.bub.forEach(b=>b.visible=false);cigHome()}

// ---------- the side door, worked by hand (Justin, Dec 18 2026; redone in the door batch) ----------
// Going out: walk up to the door, reach for the push bar, push the door open while stepping into the doorway with it,
// walk round its free edge, turn round, take the outside handle and pull it shut while walking round with it (so the
// door never swings through the lead), then go and lean on the wall. Coming back: walk up to the handle, pull the door
// open walking round with it, walk round its edge into the doorway, turn to the push bar and pull the door shut while
// stepping back inside, turn round and walk back to where the break started (over the stairs if a belt is in the way).
// Door coords (sd.P2(a,b)): a along the wall, b < 0 outside. The door hinges at a = -SD_W/2 and opens DMAX.
const DMAX=1.05,LEAN=.06,HEADT=.25,LEAN_A=SD_W/2+.95; // how far the door opens (rad); the lean pose; where along the wall the lead leans
// a point that turns with the door: f of its width out from the hinge, off out from its outside face (negative = in from
// its inside face), with the door open th (radians). Returns [a,b] door coords.
function doorAB(f,off,th){const L=(SD_W-.02)*f;return [-SD_W/2+L*Math.cos(th)-off*Math.sin(th),SD_HN-L*Math.sin(th)-off*Math.cos(th)]}
// a point on the door at fraction f of its width, on its outside (side 1) or inside (side -1) face, height y
function doorPt(sd,f,side,y){const [a,b]=doorAB(f,side*.08,sd.open*DMAX),[x,z]=sd.P2(a,b);return new T.Vector3(x,y,z)}
const handleOut=()=>doorPt(HALL.side,.92,1,1.05),barIn=()=>doorPt(HALL.side,.62,-1,1.05);
// where the lead stands while working the door, as it turns: outside past its free edge (holding the handle), or inside
// by the push bar
const OUT_F=1.1,OUT_O=.5,IN_F=.62,IN_O=-.55;
const standOut=(sd,o)=>sd.P2(...doorAB(OUT_F,OUT_O,o*DMAX)),standIn=(sd,o)=>sd.P2(...doorAB(IN_F,IN_O,o*DMAX));// how far the lead's back sticks out behind their feet in the lean pose (measured from the model, so the back just
// touches the wall and nothing sinks into it, whatever the model looks like)
function leanBack(){const u=player.userData,sv=u.rig.map(o=>o.quaternion.clone()),p0=player.position.clone(),r0=player.rotation.y;
 player.position.set(0,0,0);player.rotation.y=0;u.rig.forEach(o=>o.quaternion.identity());
 u.body.rotation.x=-LEAN;u.head.rotation.set(HEADT,0,0);u.legL.rotation.set(-.12,0,0);u.legR.rotation.set(.05,0,0);
 const spd=u.spd;u.spd=0;let back=0;
 // standing still (not mid-stride), and the deepest point of a loaded model's idle sway
 const G=u.glb,idle=G&&G.mixer&&G.A.idle,t0=idle?idle.a.time:0,N=idle?8:1;
 for(let k=0;k<N;k++){if(idle){idle.a.time=idle.a.getClip().duration*k/N}peoplePose(player,0);back=Math.max(back,backReach(player))}
 // the loaded worker's smoking clip: the deepest point of all of it (the elbow going back, a lean), head not tipped
 if(hasClip(player,'smoke')){u.head.rotation.set(0,0,0);for(let k=0;k<24;k++){u.body.rotation.x=-LEAN;u.clip='smoke';u.clipT=k/24;peoplePose(player,0);back=Math.max(back,backReach(player))}}
 // and with the hands up (the drag, the lighter): the elbows must not reach the wall either
 for(const [r2,l2] of[['mouth','chestL'],['hold','mouthL']]){reachBody(1,handAt(r2,1));reachBody(-1,handAt(l2,-1));peoplePose(player,0);back=Math.max(back,backReach(player))}
 if(idle)idle.a.time=t0;u.spd=spd;
 player.position.copy(p0);player.rotation.y=r0;u.rig.forEach((o,k)=>o.quaternion.copy(sv[k]));peoplePose(player,0);return back}// the lead's spot on the wall: back against the outside face (b = -.3), clear of the door frame
const leanSpot=sd=>sd.P2(LEAN_A,-.3-leanBack()-.012); // 12 mm: the idle breathing / a loaded model's idle clip never pushes the back into the wall
// reach the hand nearest the target out to it (weight w over the walking pose; people.js handIK)
function aimArm(st,target,w){if(w<=0)return;const u=player.userData;player.updateMatrixWorld(true);
 if(!st.side)st.side=armSide(player,u.body.worldToLocal(target.clone()).x);handIK(player,st.side,target,w)}// stepping back to the wall / off it (e: 0 at the wall, 1 out at the turning spot): a stride short enough that the back
// foot never swings into the wall. The back foot's reach at swing a: thigh, then the shin kicked up by the knee
// (people.js peoplePose: knee .04 + 1.15a), plus the heel behind the ankle.
function wallAmp(sd,e){const b=(PW.x-sd.x)*sd.n[0]+(PW.z-sd.z)*sd.n[1],room=-.3-b-.03,
 reach=a=>RIG.thigh*Math.sin(a)+RIG.shin*Math.sin(2.15*a+.04)+.1;
 let a=Math.min(.6,.6*e+.1);while(a>0&&reach(a)>room)a-=.01;return Math.max(0,a)}
// The lead's steps: {walk:[points] or ()=>[points] (worked out when the step starts), v} or a timed step {dur,
// door:[from,to], at:e=>[x,z] (where the lead stands, e = eased 0..1 through the step), face:()=>point,
// hand:()=>Vector3, hin, hout}; cam: which way the camera looks, in door coords [a,b] (null = from behind the lead).
function doorSeq(sd,out){const D=sd.P2,A=D(.2,.8),hz=()=>{const p=handleOut();return [p.x,p.z]},bz=()=>{const p=barIn();return [p.x,p.z]},
  lerp=(p,q,e)=>[p[0]+(q[0]-p[0])*e,p[1]+(q[1]-p[1])*e],round=[D(.6,-1.5),D(.75,-2.15)],lk=[-.5,1],ck=[.2,1],
  pre=D(LEAN_A,-1.05),away=()=>D(LEAN_A,-12); // pre: in front of the lean spot, room to turn (shoulders .75 m off the wall)
 let ls=null;
 if(out)return [
  {walk:()=>[...crossPath(PW.x,PW.z,A[0],A[1]),A],v:4.4,cam:null},                                  // over the stairs if a belt is in the way
  {dur:.3,face:()=>D(.2,-3),cam:[0,-1]},
  {dur:.35,face:()=>D(.2,-3),hand:barIn,hin:.3,cam:[0,-1]},                                          // reach for the push bar
  {dur:.9,door:[0,1],at:e=>lerp(A,standIn(sd,sd.open),e),face:()=>D(.2,-3),hand:barIn,hout:.35,cam:[0,-1]}, // push it open, stepping into the doorway with it
  {walk:[...round,standOut(sd,1)],v:1.8,cam:[0,-1]},                                                 // round its free edge
  {dur:.35,face:hz,cam:ck,cut:1},                                                                    // turn round
  {dur:.3,face:hz,hand:handleOut,hin:.25,cam:ck},                                                    // take the handle
  {dur:1.3,door:[1,0],at:()=>standOut(sd,sd.open),face:hz,hand:handleOut,hout:.3,cam:lk},            // pull it shut, walking round with it
  // to the wall: stop well out from it, turn round there (turning right at the wall swung a shoulder into it, Justin
  // Dec 19 2026), then step back against it
  {walk:[pre],v:1.6,cam:lk},
  {dur:.55,face:away,cam:lk},
  {dur:.6,at:e=>lerp(pre,ls||(ls=leanSpot(sd)),e),amp:e=>wallAmp(sd,1-e),face:away,cam:lk}]; // (leanSpot measures the model: once)
 let s0=null;
 return [
  {dur:.6,at:e=>{if(!s0)s0=[PW.x,PW.z];return lerp(s0,pre,e)},amp:e=>wallAmp(sd,e),face:away,cam:lk}, // step off the wall first, still facing out
  {walk:[standOut(sd,0)],v:1.6,cam:lk},
  {dur:.3,face:hz,cam:lk},
  {dur:.3,face:hz,hand:handleOut,hin:.25,cam:lk},                                                    // take the handle
  {dur:1.3,door:[0,1],at:()=>standOut(sd,sd.open),face:hz,hand:handleOut,hout:.3,cam:ck},            // pull it open, walking round with it
  {walk:[...round.slice().reverse(),standIn(sd,1)],v:1.8,cam:[0,1]},                                 // round its edge into the doorway
  {dur:.35,face:bz,cam:[-.5,-.6],cut:1},                                                             // turn to the push bar
  {dur:.3,face:bz,hand:barIn,hin:.25,cam:[-.5,-.6]},                                                 // take it
  {dur:1.1,door:[1,0],at:()=>standIn(sd,sd.open),face:bz,hand:barIn,hout:.3,cam:[-.5,-.6]},          // pull it shut, stepping back inside
  {walk:()=>{const h=R.smk.home;return crossPath(PW.x,PW.z,h[0],h[1])},v:4.4,cam:null}]}       // turn round and back to work// run the current step; returns the walk mode, or null once the whole list is done
function seqTick(s,dt){const sd=HALL.side;let mode='stand';
 for(;;){const st=s.seq[s.si];if(!st)return null;
  if(st.walk){s.cur=null;PW.amp=undefined;if(!st.go){st.go=1;PW.path=typeof st.walk==="function"?st.walk():st.walk;PW.k=0;PW.v=st.v||2}
   if(walkStep(PW,dt)){s.si++;continue}return 'walk'}
  st.t=(st.t||0)+dt;const f=Math.min(1,st.t/st.dur),e=armEase(f);
  if(st.door)sd.open=st.door[0]+(st.door[1]-st.door[0])*e;
  if(st.at){const [x,z]=st.at(e),d=Math.hypot(x-PW.x,z-PW.z);PW.x=x;PW.z=z;PW.walk+=d*2.6;if(d>dt*.2)mode='walk'}
  PW.amp=st.amp?st.amp(e):undefined;
  PW.path=null;if(st.face){const p=st.face();faceTo(PW,p[0],p[1])}walkStep(PW,dt);
  st.w=st.hand?Math.min(1,st.t/(st.hin||.001))*(st.hout?Math.min(1,(st.dur-st.t)/st.hout):1):0;s.cur=st;
  if(f>=1){s.si++;const nx=s.seq[s.si];if(nx&&nx.hand&&st.hand)nx.side=st.side} // the same hand stays on the door
  return mode}}
// the camera on the way out / back in: from behind the lead, or looking the step's way (eased round)
function seqCam(s,dt){const sd=HALL.side,st=s.seq[Math.min(s.si,s.seq.length-1)];let want;
 if(st&&st.cam){const L=[sd.t[0]*st.cam[0]+sd.n[0]*st.cam[1],sd.t[1]*st.cam[0]+sd.n[1]*st.cam[1]];want=Math.atan2(-L[0],-L[1])}else want=PW.face+Math.PI;
 // a turn-round step cuts straight to its view: swinging round would drag the camera through the wall
 if(st&&st.cut&&!st.cutDone){st.cutDone=1;C.yaw=want;return}
 let dy=want-C.yaw;dy=Math.atan2(Math.sin(dy),Math.cos(dy));C.yaw+=dy*Math.min(1,dt*2.5)}
// outside on a smoke break (Justin, Dec 19 2026): the camera may only turn through the 180° that faces away from the
// building (it sits out in the yard looking back at the lead / the wall), so it never swings into or through the wall.
// Only while the lead is past the wall's outer face; skipped during a scripted doorway step that looks out through the
// door (cam pointing away from the wall). Back inside, normal control.
function smokeYawClamp(){const s=R&&R.smk,sd=HALL.side;if(!s||!sd)return;
 if((P.x-sd.x)*sd.n[0]+(P.z-sd.z)*sd.n[1]>-.3)return; // inside, or still in the doorway
 const st=s.seq&&(s.ph==='out'||s.ph==='back')?s.seq[Math.min(s.si,s.seq.length-1)]:null;if(st&&(st.cam&&st.cam[1]<0||st.cut&&!st.cutDone))return; // (or about to cut: seqCam does it next frame; clamping first flashed a third view for one frame)
 // leaning on the wall (Justin, Dec 19 2026): locked to SMOKE_CONE either side of straight out in front of the lead, so
 // the camera stays well out in the yard and never comes near the wall (eased in by the swing in smokeTick first)
 if(s.ph==='smoke'&&s.t<1.6)return;
 const c=Math.atan2(-sd.n[0],-sd.n[1]),lim=s.ph==='smoke'?SMOKE_CONE:Math.PI/2-.06;let d=C.yaw-c;d=Math.atan2(Math.sin(d),Math.cos(d));
 if(d>lim)C.yaw=c+lim;else if(d<-lim)C.yaw=c-lim}
// how far the camera may turn off straight-in-front while the lead leans on the wall. Justin (Dec 19 2026, Mixamo worker\n// batch): about 30° either side of straight out in front of him, so it never gets near the wall (it's centred on the\n// lead there, doorCam, so the old shoulder-offset glitch at 30° can't happen).
const SMOKE_CONE=30*Math.PI/180;
// camera centred on the lead (no over-the-shoulder offset): in the doorway, and while leaning on the wall, where the
// shoulder point would sit in the wall as soon as the camera turned and the camera then pulled in through the wall
const doorCam=()=>!!(R&&R.smk&&((R.smk.ph==='smoke')||(R.smk.seq&&((R.smk.ph==='back'&&R.smk.si<R.smk.seq.length-1)||(R.smk.ph==='out'&&R.smk.si>0)))));
// after poseMan: the reaching arm
function seqArm(s){const st=s.cur;if(st&&st.hand&&st.w>0)aimArm(st,st.hand(),st.w)}

// ---------- the smoke break ----------
// R.smk.ph: 'call' (the coworker walks over) -> 'talk' -> 'out' (the lead walks out the side door) -> 'smoke' (leaning
// on the wall) -> 'back' (walks back in) -> done: the coworker walks off out the door.
const PW={x:0,z:0,y:0,face:0,walk:0,path:null,k:0,v:4.4}; // the lead as a walker while on the break
function smokeStart(){
 if(!R||!running||editing||MG.on||R.fired)return;
 if(R.smk){if(R.smk.ph==='smoke'&&R.smk.t>SM.drags)R.smk.quit=1;return} // B again: finish this drag, flick it and head back
 if(R.smokeCd>0){say(`No smoke break yet: the next one is in ${Math.ceil(R.smokeCd)} s (about one an hour).`);return}
 if(P.vault||P.climb||P.y>.05){return}
 if(R.carry){say(R.carry==='jugs'?'Take the reject jugs to the baler before your smoke break.':'Put the box of caps in the hopper before your smoke break.');return}
 if(!HALL.side){say('There is no side door to go out of.');return}
 navGrid();
 R.smk={ph:'call',t:0,face:P.face,home:[P.x,P.z]};R.breaks++;
 Object.assign(PW,{x:P.x,z:P.z,y:P.y,face:P.face,walk:0,path:null,k:0,hd:undefined});
 const cw=CREW.cw,a=P.face,tx=P.x+Math.sin(a)*1.15,tz=P.z+Math.cos(a)*1.15; // the coworker comes to stand in front of you
 cw.v=4.6;enterTo(cw,tx,tz,16);cw.st='come';
 say('🚬 Smoke break. You wave a coworker over to cover the line.')}
function smokeEnd(){const s=R.smk;if(!s)return;R.smk=null;resetArms();R.smokeCd=SMOKE_CD;R.luck=LUCK_T;
 P.x=PW.x;P.z=PW.z;P.y=0;P.vy=0;placePlayer(P.x,P.z,true);
 if(CREW.cw.st!=='off'){CREW.cw.v=HELP_V;leave(CREW.cw)}
 say(`Back from your smoke break. Feeling lucky: fewer breakdowns, bad returns and rejects for a bit (${LUCK_T} s).`);
 if(running&&!MG.on)lockMouse()}
// the shift ended (or a new one / a new layout) in the middle of a break: back inside at once, the coworker gone
function smokeAbort(){if(!R||!R.smk)return;R.smk=null;resetArms();const sd=HALL.side;if(sd){sd.ctl=false;sd.open=0;placePlayer(sd.inP[0],sd.inP[1],false)}CREW.cw.st='off';CREW.cw.m.visible=false}
function smokeTick(dt){const s=R.smk,cw=CREW.cw,sd=HALL.side,u=player.userData;s.t+=dt;let mode='stand';
 if(s.ph==='call'){
  // the coworker walks over; the lead turns to them as they get close
  const d=Math.hypot(cw.x-PW.x,cw.z-PW.z);if(d<7)faceTo(PW,cw.x,cw.z);
  if(cw.st==='come'){if(walkStep(cw,dt)||d<1.25||s.t>14){cw.st='talk';if(s.t>14&&d>2){cw.x=PW.x+Math.sin(PW.face)*1.15;cw.z=PW.z+Math.cos(PW.face)*1.15}}
   poseMan(cw.m,cw,cw.st==='come'?'walk':'stand');fadeTag(cw.lab,9,dt)}
  if(cw.st==='talk'){s.ph='talk';s.t=0;s.lines=0}}
 else if(s.ph==='talk'){
  // a few muffled words each way, with nods; then the lead heads for the side door and the coworker takes the line
  faceTo(PW,cw.x,cw.z);faceTo(cw,PW.x,PW.z);walkStep(cw,dt);poseMan(cw.m,cw,'stand');fadeTag(cw.lab,9,dt);
  const LN=[[0,cw,1.0,165],[1.15,null,.9,125],[2.2,cw,.7,170],[3.05,null,.55,120]];
  LN.forEach(([at,sp,dur,pitch],k)=>{if(s.t>=at&&s.lines<=k){s.lines=k+1;if(typeof mumble==='function')mumble(dur,pitch)}});
  const cur=LN.find(([at,,dur])=>s.t>=at&&s.t<at+dur);
  SMK.bub.forEach((b,k)=>{const on=!!cur&&(k===0)===(cur[1]===cw);b.visible=on;if(on){const w=k?PW:cw;b.position.set(w.x,w.y+2.75+.05*Math.sin(tm*9),w.z)}});
  const nod=(h,a)=>{const f=s.t-a;h.rotation.x=f>0&&f<.7?.32*Math.sin(f/.7*Math.PI*2)**2:0};
  nod(u.head,.95);if(s.t>2.4)nod(u.head,2.75);nod(cw.m.userData.head,1.95);if(s.t>3.3)nod(cw.m.userData.head,3.4);
  if(s.t>=4.1){SMK.bub.forEach(b=>b.visible=false);u.head.rotation.x=0;cw.m.userData.head.rotation.x=0;
   s.ph='out';s.t=0;s.seq=doorSeq(sd,true);s.si=0;s.cur=null;sd.ctl=true;
   cw.v=HELP_V*1.15;cw.st='idle';cw.idle=0;say('🚬 "Mm-hm… yeah, go ahead." Your coworker has the line.')}}
 else if(s.ph==='out'){seqCam(s,dt);mode=seqTick(s,dt);
  if(!mode){mode='stand';s.ph='smoke';s.t=0;sd.ctl=false;sd.open=0;s.cur=null;PW.hd=Math.atan2(-sd.n[0],-sd.n[1]);s.face=PW.hd;
   // the loaded worker's own smoking clip, from its start, with the cigarette in the hand that smokes
   s.flicked=0;s.quit=0}}
 else if(s.ph==='smoke'){walkStep(PW,dt);
  // swing the camera round to straight in front of the lead on the wall (the mouse can sway it SMOKE_CONE afterwards)
  if(s.t<1.6){const want=Math.atan2(-sd.n[0],-sd.n[1]);let dy=want-C.yaw;dy=Math.atan2(Math.sin(dy),Math.cos(dy));C.yaw+=dy*Math.min(1,dt*3.2);C.pitch+=(.1-C.pitch)*Math.min(1,dt*3)}
  smokePose(s.t,dt);
  if(s.t>=SMOKE_T){s.ph='back';s.t=0;s.flick=1;
   resetArms();s.seq=doorSeq(sd,false);s.si=0;s.cur=null;sd.ctl=true}}
 else if(s.ph==='back'){seqCam(s,dt);mode=seqTick(s,dt);
  if(!mode){sd.ctl=false;sd.open=0;smokeEnd();return}}
 if(s.ph==='call'||s.ph==='talk')walkStep(PW,dt); // stands still, turning to the coworker
 if(s.ph!=='smoke'){poseMan(player,PW,mode);if(s.ph==='out'||s.ph==='back')seqArm(s)}else{player.position.set(PW.x,PW.y,PW.z);player.rotation.y=PW.face}
 P.x=PW.x;P.z=PW.z;P.y=PW.y;P.face=PW.face;smokeYawClamp()}

// ---------- every frame (main.js loop, while the shift runs) ----------
function crewTick(dt){
 if(!R)return;
 if(CREW.R!==R||CREW.world!==world){ // a new shift, or the layout was rebuilt: start the crew over (a break cut short by a layout change isn't counted)
  const fresh=CREW.R!==R;CREW.R=R;CREW.world=world;if(!fresh&&R.smk)R.breaks--;smokeAbort();resetArms();CREW.cw.st='off';CREW.cw.m.visible=false;CREW.cw.job=null;
  jackReset(); // (the cap pallet back home, any pallet jack run dropped; a new shift has a full pallet)
  for(const n of[CREW.cw,CREW.hp]){if(fresh)n.carry=0;boxBack(n)} // (a cap box they were carrying: back on the pallet)
  CREW.hp.st='off';CREW.hp.job=null;CREW.hp.m.visible=false;
  // the helper walks in through the side door at clock-in; after a layout change they just stand near the middle
  if(S.upg.helper){const c=loopCentre();navGrid();if(fresh)enterTo(CREW.hp,wx(c[0]),wz(c[1]));else{const k=navFree(navCell(wx(c[0]),wz(c[1])),true),p=k>=0?navXZ(k):[wx(c[0]),wz(c[1])];Object.assign(CREW.hp,{x:p[0],z:p[1],y:0,st:'idle',idle:1,path:null})}CREW.hp.v=HELP_V}}
 if(S.upg.helper&&CREW.hp.st==='off'&&JK.ph==='idle'){const c=loopCentre();navGrid();enterTo(CREW.hp,wx(c[0]),wz(c[1]));CREW.hp.v=HELP_V} // hired after clock-in (creator mode shop)
 R.smokeCd=Math.max(0,R.smokeCd-dt);
 if(R.smk)smokeTick(dt);
 if(!(R.smk&&(R.smk.ph==='call'||R.smk.ph==='talk')))npcTick(CREW.cw,dt);
 jackTick(dt); // the cap pallet restock (pallet jack)
 npcTick(CREW.hp,dt);
 smokeParts(dt);
 // the side door: the lead works it by hand on a smoke break (sd.ctl, seqTick); otherwise it swings open while the
 // coworker or helper walks through it (opens at 2 m, shuts once they're 2.4 m away: no flapping at the edge)
 const sd=HALL.side;if(sd){
  if(!sd.ctl){const d=w=>w.st==='off'?1e9:Math.hypot(w.x-sd.x,w.z-sd.z),m=Math.min(d(CREW.cw),d(CREW.hp),JK.m.visible?Math.hypot(JK.x-sd.x,JK.z-sd.z)-.6:1e9); // (the pallet jack's forks lead the way through it)
   if(m<2)sd.want=1;else if(m>2.4)sd.want=0;const want=sd.want||0,k=want?2.6:1.8;
   sd.open+=Math.max(-k*dt,Math.min(k*dt,want-sd.open))}
  sd.open=Math.max(0,Math.min(1,sd.open));sd.leaf.rotation.y=sd.base+sd.sgn*sd.open*DMAX}}
// the HUD lines (render.js hud)
function smokeHud(){if(!R)return [];const o=[];
 if(R.smk)o.push(`<div class="al g">🚬 Smoke break: your coworker has the line${R.smk.ph==='smoke'&&R.smk.t>SM.drags?' · B: head back':''}</div>`);
 else if(R.smokeCd>0)o.push(`<div class="al g">🚬 Next smoke break in ${Math.ceil(R.smokeCd)} s</div>`);
 else o.push('<div class="al g">🚬 Smoke break ready: press B</div>');
 if(R.luck>0)o.push(`<div class="al g">🍀 Lucky streak: ${Math.ceil(R.luck)} s</div>`);
 return o}
addEventListener('keydown',e=>{if(e.code!=='KeyB'||e.repeat||e.ctrlKey||e.altKey||e.metaKey||/INPUT|TEXTAREA/.test(e.target.tagName))return;
 if(!stage.contains(document.activeElement)&&document.activeElement!==document.body)return;smokeStart()});
