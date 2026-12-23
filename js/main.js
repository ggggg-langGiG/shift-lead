// Shift Lead 7/7: game loop, buttons, layout editor, start/end screens and shop, stream hook, startup
// ---------- loop ----------
let last=performance.now();
// Fade in from black on page load (Justin, Dec 19 2026): #boot covers the page until the car models are in and the
// frames come smoothly (BOOT_OK frames in a row under BOOT_MS each), so the first-load stutter isn't seen. BOOT_MAX s
// at most, then it fades anyway.
const BOOT={n:0,t0:performance.now(),done:false},BOOT_OK=12,BOOT_MS=40,BOOT_MAX=8;
function bootTick(ms){if(BOOT.done)return;const el=$('boot');if(!el){BOOT.done=true;return}
 const cars=(CAR.scene||!window.CAR_GLB_B64)&&(CARS.list||!window.CARS_GLB_B64)&&!woodsBusy();
 BOOT.n=cars&&ms<BOOT_MS?BOOT.n+1:0; if(BOOT.n>=BOOT_OK||performance.now()-BOOT.t0>BOOT_MAX*1000){BOOT.done=true;el.classList.add('off');setTimeout(()=>el.remove(),1200)}}
// FPS counter (Justin, Dec 20 2026: the frames felt choppy; F toggles it). Every half second: average frames a second,
// and the slowest frame in that time (a stutter shows there even when the average looks fine).
const FPS={on:false,n:0,t:0,worst:0,el:null};
addEventListener('keydown',e=>{if(e.code!=='KeyF'||e.repeat||e.ctrlKey||e.altKey||e.metaKey||/INPUT|TEXTAREA/.test(e.target.tagName)||PAUSE.on)return;
 FPS.on=!FPS.on;if(!FPS.el){FPS.el=document.createElement('div');FPS.el.id='fps';document.body.appendChild(FPS.el)}FPS.el.hidden=!FPS.on;FPS.n=FPS.t=FPS.worst=0;FPS.el.textContent='FPS …'});
// H hides / shows the HUD boxes (quota side and status / alerts side) so a streamer or a small screen sees the floor.
// Remembered in shiftlead.hud ('0' = hidden). Only .hud.tl / .hud.tr hide (css body.nohud); notices, prompts, tutorial stay.
try{document.body.classList.toggle('nohud',localStorage.getItem('shiftlead.hud')==='0')}catch(e){} // (storage blocked: the game must still start)
addEventListener('keydown',e=>{if(e.code!=='KeyH'||e.repeat||e.ctrlKey||e.altKey||e.metaKey||/INPUT|TEXTAREA/.test(e.target.tagName)||PAUSE.on||TITLE.on||INTRO.on)return;
 const off=document.body.classList.toggle('nohud');try{localStorage.setItem('shiftlead.hud',off?'0':'1')}catch(_){}});
function fpsTick(ms){if(!FPS.on)return;FPS.n++;FPS.t+=ms;FPS.worst=Math.max(FPS.worst,ms);
 if(FPS.t>=500){FPS.el.textContent=`FPS ${Math.round(FPS.n*1000/FPS.t)} · Slowest Frame ${Math.round(FPS.worst)} ms · ${gfxLabel()} · ${GPU_N}`;FPS.n=FPS.t=FPS.worst=0}}
function loop(now){
 const ms=now-last,dt=Math.min(.05,ms/1000);last=now;bootTick(ms);fpsTick(ms);gpuHint();
 gfxAutoTick(ms,BOOT.done&&running&&!editing&&!PAUSE.on&&!INTRO.on&&!TITLE.on&&!MG.on); // Auto graphics quality (pause.js)
 if(PAUSE.on){render(0);hud();requestAnimationFrame(loop);return} // pause menu open (pause.js): the shift is frozen, the picture still draws
 if(INTRO.on)introTick(dt); // the opening scene (intro.js): the car, the lot, the punch clock
 else if(running&&!editing){if(R.stash)lineFeed(dt);sim(dt);if(running)crewTick(dt);mgUpdate(dt);if(FK.on)fkTick(dt);else if(!MG.on)movePlayer(dt)}else if(!R)movePlayer(dt); // crewTick: coworker, helper, smoke break (crew.js)
 render(dt);hud();audioTick();tutTick(dt); // audioTick: fault chimes (audio.js); tutTick: first-shift tutorial (tutorial.js)
 requestAnimationFrame(loop);
}

// ---------- drop-down panels (line speed, layout, chat chaos, radio) ----------
function togglePanels(open){
 const d=$('drawer');if(open===undefined)open=d.hidden;
 document.documentElement.style.setProperty('--hb',$('hdr').offsetHeight+'px');
 d.hidden=!open;$('panelsBtn').setAttribute('aria-expanded',open);$('panelsBtn').firstChild.textContent=open?'Panels ▴ ':'Panels ▾ ';
 if(open){if(document.pointerLockElement)document.exitPointerLock()} // free the mouse to use the panels
 else{stage.focus();if(running&&!MG.on)lockMouse()}
}
$('panelsBtn').onclick=()=>{if(MG.on&&$('drawer').hidden)return;togglePanels()}; // (never opens over a close-up)

// ---------- controls ----------
$('pep').onclick=()=>{if(!R||R.pep>0||!running)return;R.morale=Math.min(100,R.morale+15);R.pep=30;say('You gave the crew a pep talk. Morale +15.')};
$('speed').innerHTML=SPEEDS.map((s,i)=>`<button data-s="${i}">${s}×</button>`).join('');
const markSpeed=()=>[...$('speed').children].forEach((b,i)=>b.className=i===spd?'on':'');
$('speed').onclick=e=>{const b=e.target.closest('button');if(!b)return;spd=+b.dataset.s;markSpeed();if(R&&running)say(spd?`Line cranked to ${SPEEDS[spd]}×. More faults, morale drains.`:'Line back to normal speed.')};
markSpeed();
$('chaos').innerHTML=CHAOS.map(c=>`<button class="${c.c}" data-k="${c.k}">${c.t}</button>`).join('');
$('chaos').onclick=e=>{const b=e.target.closest('button');if(b)chaos(b.dataset.k)};

// layout editor
const ed=$('ed');let drag=null,dragFrom=null;
// undo: every layout change (drag, preset, turn, pasted code) pushes the layout from before it; Undo / Ctrl+Z pops it
const undoL=[],snapL=()=>JSON.stringify({p:pos,w:ways,v:visD,d:dirs,n:rackN});
const markUndo=()=>{$('undoL').disabled=!undoL.length};
// apply a layout change: fn changes pos / ways / visD; remembered for undo only if it really changed something
function editL(fn,before=snapL()){fn();if(snapL()===before)return;undoL.push(before);if(undoL.length>40)undoL.shift();markUndo();saveL();rebuild()}
function undoLayout(){if(drag!==null||!undoL.length)return;setLayout(JSON.parse(undoL.pop()));markUndo();saveL();rebuild()}
$('undoL').onclick=undoLayout;
addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&e.key.toLowerCase()==='z'&&!$('drawer').hidden&&!/INPUT|TEXTAREA/.test(document.activeElement.tagName)){e.preventDefault();undoLayout()}});
const toSvg=e=>{const pt=ed.createSVGPoint();pt.x=e.clientX;pt.y=e.clientY;return pt.matrixTransform(ed.getScreenCTM().inverse())};
// drag a machine (data-i), or a yellow belt-bend handle (data-w="gap,k": waypoint k of the belt after station gap)
ed.addEventListener('pointerdown',e=>{const ro=e.target.closest('[data-rot]');if(ro){e.preventDefault();editL(()=>rotateSt(+ro.dataset.rot));return}
 const w=e.target.closest('[data-w]'),g=e.target.closest('[data-i]');if(!w&&!g)return;
 drag=w?w.dataset.w.split(',').map(Number):+g.dataset.i;dragFrom=snapL();editing=true;ed.setPointerCapture(e.pointerId);e.preventDefault()});
ed.addEventListener('pointermove',e=>{if(drag===null)return;const p=toSvg(e),c=(v,a,b)=>Math.max(a,Math.min(b,Math.round(v/10)*10));
 if(Array.isArray(drag)){const [gi,k]=drag;if(ways[gi]&&ways[gi][k])ways[gi][k]=[c(p.x,20,980),c(p.y,20,600)]}
 else if(ST[drag].wash){const k=WASH.indexOf(drag),ax=washerAxis(pos);setWasher(pos,[Math.round(p.x/10)*10-ax[0]*WSTEP*k,Math.round(p.y/10)*10-ax[1]*WSTEP*k],ax);dropWays(WASH[0]);dropWays(WASH[WASH.length-1])} // whole washer moves together
 // a robot slides along its rack conveyor on its own; pulling it toward / away from the racks moves the whole rack
 // conveyor, so both robots (they share it) move with it, keeping their own directions
 else if(ST[drag].robot&&rackN){const o=drag?0:ST.length-1,q=[c(p.x,60,940),c(p.y,36,584)],n=rackN,dn=(q[0]-pos[drag][0])*n[0]+(q[1]-pos[drag][1])*n[1];
  pos[drag]=q;const m=[pos[o][0]+n[0]*dn,pos[o][1]+n[1]*dn];pos[o]=[Math.max(60,Math.min(940,m[0])),Math.max(36,Math.min(584,m[1]))];dropWays(drag);dropWays(o)}
 else{pos[drag]=[c(p.x,60,940),c(p.y,36,584)];dropWays(drag)} // the belts into and out of a moved machine go back to automatic runs; no other machine turns
 buildPath();mapSVG(ed,true)});
const endDrag=()=>{if(drag===null)return;drag=null;editing=false;const from=dragFrom;dragFrom=null;
 if(snapL()===from){rebuild();return}undoL.push(from);if(undoL.length>40)undoL.shift();markUndo();saveL();rebuild()};
ed.addEventListener('pointerup',endDrag);ed.addEventListener('pointercancel',endDrag);
// ---------- a layout change in the middle of a shift ----------
// Every jug on the belt stays between the same two machines (they used to be spread over the new belt by their share of
// the whole length, so some jumped past the filler or the capper). The belt is cut into stretches, one per machine:
// lineCuts gives, for machine i, a = the first spot after it, z = where jugs wait for the next one, p = that next one's
// own point (n = its station, act: it works on jugs as they pass it). Near both ends of a stretch a jug keeps its
// distance to the machine, in between it's stretched; jugs riding close together stay as close (robot trains, queues).
// What's inside the washer, leak tester, filler, lane, buckets and robot zones is kept machine-local and moves with it.
// Jugs a shorter belt has no room for wait off the line (R.stash {b, k}) and go back on just after the machine they last
// passed, as soon as there's room there (lineFeed). lineWas: the path R.b's s values were measured on.
let lineWas=null;
const lineNow=()=>({pp:pp.slice(),L:Ltot});
function lineCuts(q){const p=q.pp,H=SLOT.HL*20,D=IX.decap,N=IX.sniff,K=IX.leak,V=IX.vis,F=IX.fill,C=IX.cap,J=IX.rej,w0=p[WASH[0]]-WSTEP/2-4,w1=p[WASH[WASH.length-1]]+WSTEP/2,PE=q.L-S0-ML-.01;
 const pass=i=>({z:p[i]-1,p:p[i]-.01,n:i,act:1}),stop=z=>({z,p:z});
 return [{a:S0,...stop(p[D]+DCP),e:S0+ML},{a:p[D]-DCP,...pass(N),e:p[D]+3*DCP+.5},{a:p[N],...stop(p[K]-H-.01)},{a:p[K]+H,...pass(V)},
  {a:p[V],...stop(w0)},{a:w1,...stop(p[F]-H-.01)},{a:p[F]+H,...pass(C)},{a:p[C],...pass(J)},{a:p[J],...stop(PE)}]}
function lineRemap(o,n){if(o.L===n.L&&o.pp.every((v,i)=>v===n.pp[i]))return; // nothing moved along the belt
 const A=lineCuts(o),B=lineCuts(n),dF=n.pp[IX.decap]+DCP,pk=n.pp[IX.sniff]+SKO,NEAR=24,stash=R.stash||[];R.stash=[];
 // past a machine that now stands closer than the last one's exit door (like the capper right off the filler): it still works on the jug
 const skip=x=>{while(B[x.k].act&&B[x.k].a>B[x.k].p){process(B[x.k].n,x.b);if(x.b.gone)return false;x.k++}return true};
 const far=b=>b.hold||b.sk; // these have a fixed spot, so jugs ahead make room for them
 const q=[...R.b].sort((x,y)=>y.s-x.s).map(b=>{let k=b.dc?1:0;for(let j=2;j<A.length;j++)if(b.s>=A[j].a-1e-6)k=j;return {b,k,k0:k,s:b.s}}).filter(skip);
 // where each would like to be
 for(const x of q){const a=A[x.k0],c=B[x.k],s=x.s,hi=s>a.z||c.a>c.z?c.p:c.z;x.hi=hi;
  if(!x.b.dc)x.hi=Math.min(x.hi,dF);if(x.b.sk)x.hi=Math.min(x.hi,pk);x.lo=Math.min(c.a,x.hi);
  if(x.k!==x.k0){x.t=x.lo;continue}
  const L=a.z-a.a,M=Math.max(0,c.z-c.a),m=Math.min(L,M),first=Math.min(NEAR,m),r0=x.k?first:Math.min(NEAR,m-first),r1=x.k?Math.min(NEAR,m-first):first;
  x.t=s>=a.z-r1?c.z-(a.z-s):s<=a.a+r0?c.a+(s-a.a):c.a+r0+(s-a.a-r0)/Math.max(1e-6,L-r0-r1)*(M-r0-r1);
  x.pin=x.b.hold||x.b.dw>0||x.b.ko>0||(!x.b.dc&&s>=a.z-2*DCP-.01)}
 // front to back: the farthest forward each can stand; no room left in its stretch: off the line for now
 const gap=(x,at)=>!x.b.dc&&at>=dF-2*DCP-.01&&at<=dF+.01?DCP:TP,on=[];let at=Infinity;
 q.forEach((x,j)=>{const room=Math.min(x.hi,at-gap(x,at)),kept=far(x.b)?0:q.slice(j+1).filter(y=>y.k===x.k&&far(y.b)).length;
  if(room<x.lo+kept*TP-1e-6&&!x.b.hold){R.stash.push({b:x.b,k:x.k});return}x.max=at=room;on.push(x)});
 // back to front: how far back they can stand; then place them
 let low=-Infinity;for(let j=on.length-1;j>=0;j--){const x=on[j],g=low+TP>=dF-2*DCP-.01&&low<=dF&&on[j+1]&&!on[j+1].b.dc?DCP:TP;
  low=x.min=Math.min(x.max,Math.max(x.lo,x.pin?x.t:-Infinity,low+g))}
 let pr=null;for(const x of on){const og=pr?pr.s-x.s:Infinity,follow=pr&&pr.k===x.k&&pr.k0===x.k0&&og<=GAP+.5&&!x.pin,lim=pr?pr.b.s-gap(x,pr.b.s):Infinity;
  const v=Math.max(x.min,Math.min(follow?pr.b.s-og:x.t,x.max,lim));x.b.s=v;x.b.mv=0;pr=x}
 const keep=new Set(on.map(x=>x.b));R.b=R.b.filter(b=>keep.has(b));
 R.stash.push(...stash.filter(skip));R.stash.sort((x,y)=>y.k-x.k);
 if(!R.stash.length)R.stash=null;else say(`The new belt is shorter: ${R.stash.length} jug${R.stash.length>1?'s':''} had no room and go${R.stash.length>1?'':'es'} back on as it clears.`)}
// They go on one at a time, front ones first (called before every sim step while any wait). lineSec: which part of the line
// a stretch is in (after the unload robot, leak tester, washer, filler). While jugs wait to go on farther down that part,
// the machine that feeds it holds its own back, or its jugs would fill every gap first.
const lineSec=k=>k<3?0:k<5?1:k<6?2:3;
function lineFeed(dt){const B=lineCuts(lineNow()),seen=new Set();
 R.stash=R.stash.filter(x=>{const c=B[x.k],b=x.b,sec=lineSec(x.k);if(seen.has(sec))return true;seen.add(sec);
  if(sec===0&&x.k)R.spawn=Math.min(R.spawn,-.1);
  const s=Math.min(c.e||c.a,c.p,b.dc?Infinity:c.z);
  // hold that machine's next jug just inside its exit door. The washer only loads once its infeed eye sees a long enough
  // queue, which can reach back past this spot: then the leak tester still sends what the eye needs.
  if(x.k===4||x.k>6){const mi=sec===1?IX.leak:IX.fill,o=R.mc[mi].out[0],ws=wStop(),short=x.k===4&&R.b.some(q=>Math.abs(q.s-s)<TP&&!(q.mv>1e-4))&&R.b.filter(q=>q.s>=accS()-.5&&q.s<=ws+.01).length<=W_EYE;
   if(o&&!short)o.mz=Math.min(o.mz,SLOT.HL-2e-4-dt*1.02*85*SPEEDS[spd]*(1+.08*S.upg.belt)*(.75+R.morale/400)*(mi===IX.fill?1:UPF)/20)}
  if(R.b.some(q=>Math.abs(q.s-s)<TP)||(!x.k&&R.drop.some(l=>l.length&&l[0]>s-TP)))return true;
  b.s=s;b.mv=0;b.tr='s'+(R.stashN=(R.stashN||0)+1);R.b.push(b);return false});if(!R.stash.length)R.stash=null}
// spilled reject jugs move with the reject lane they lie round
function spillMove(m0){const o=stObj[IX.rej],m1=o&&o.lane;if(!m0||!m1||!R.spill.length||m0.equals(m1))return;const v=new T.Vector3(),mt=m0.clone().invert().premultiply(m1);
 for(const q of R.spill.slice()){v.set(q.x,0,q.z).applyMatrix4(mt);q.x=v.x;q.z=v.z;v.set(q.x0,q.y0,q.z0).applyMatrix4(mt);q.x0=v.x;q.z0=v.z;
  if(colliders.concat(conveyors).some(c=>!c.walk&&inBox(q.x,q.z,c,.22))){R.spill.splice(R.spill.indexOf(q),1);spillJug(q);R.spill[R.spill.length-1].t=1}}}
function rebuild(){const o=lineWas,m0=R&&stObj[IX.rej]&&stObj[IX.rej].lane&&stObj[IX.rej].lane.clone();buildWorld();lineWas=lineNow();if(R){if(o)lineRemap(o,lineWas);spillMove(m0)}placePlayer(P.x,P.z,true)}
$('presets').innerHTML=Object.keys(PRESETS).map(k=>`<button data-p="${k}">${k}</button>`).join('');
$('presets').onclick=e=>{const b=e.target.closest('button');if(!b)return;editL(()=>setLayout({p:PRESETS[b.dataset.p],w:waysOf(b.dataset.p),v:visOf(b.dataset.p),d:null,n:null}))};
// the rotate handle on each machine in the editor: turn that one machine a quarter turn clockwise (on the map). Its
// belts reroute (the bends on the belts into and out of it go back to automatic runs); nothing else turns. The washer
// turns as one machine about its middle. A robot turns its own belt (its arm always faces the racks), never pointing
// its belt into the rack conveyor.
function rotateSt(i){ensureDirs();const cw=d=>[-d[1]||0,d[0]||0];
 if(ST[i].wash){const ax=washerAxis(pos),nx=cw(ax),a=pos[WASH[0]],half=WSTEP*(WASH.length-1)/2,cx=a[0]+ax[0]*half,cy=a[1]+ax[1]*half;
  setWasher(pos,[cx-nx[0]*half,cy-nx[1]*half],nx);dropWays(WASH[0]);dropWays(WASH[WASH.length-1]);return}
 let d=cw(dirs[i]);
 if(ST[i].robot&&rackN){const bad=v=>(i===0?1:-1)*(v[0]*rackN[0]+v[1]*rackN[1])>.5;if(bad(d))d=cw(d)}
 dirs[i]=d;if(i===IX.vis)visD=[...d];dropWays(i)}$('copyL').onclick=async()=>{const code=JSON.stringify(codeL());try{await navigator.clipboard.writeText(code);$('copyL').textContent='Copied'}catch(e){$('pasteL').value=code;$('pasteL').closest('details').open=true;$('copyL').textContent='Copy from the box below'}setTimeout(()=>$('copyL').textContent='Copy layout code',2000)};
$('applyL').onclick=()=>{try{const r=readL(JSON.parse($('pasteL').value));if(!r)throw 0;editL(()=>setLayout(r));$('applyL').textContent='Applied'}catch(e){$('applyL').textContent='That code did not work'}setTimeout(()=>$('applyL').textContent='Apply layout',2000)};

// screens
function start(){P.vault=null;P.press=null;P.sj=null;if(P.climb){P.climb=null;P.y=0;placePlayer(P.x,P.z,false)}newShift();running=true;$('ov').hidden=true;togglePanels(false);fkBegin();if(FK.on)TUT.on=false;else tutMaybe()} // tutMaybe: a new career's first clock-in starts the tutorial; fkBegin: the Forklift Driver role (fkplay.js) drives a warehouse forklift instead, no tutorial (a tour left mid-way is put away, not marked done)
function endShift(){
 running=false;$('card').dataset.v='end';if(MG.on)mgClose();if(document.pointerLockElement)document.exitPointerLock();
 smokeAbort(); // the bell rang during a smoke break: back inside (crew.js)
 if(FK.on){forkEnd();return} // Forklift Driver role: the warehouse report card (no quota, no write-ups)
 const made=Math.floor(R.made),ratio=made/R.quota;
 // under quota at the bell: an automatic write-up (Justin); if that's the 3rd, you're fired after all
 if(!R.fired&&made<R.quota)writeUp(`Ended the shift under quota (${made} / ${R.quota}).`,true);
 R.wuNote=null;
 const wuList=R.wu.length?`<ol class="wul">${R.wu.map(w=>`<li>${w}</li>`).join('')}</ol>`:'';
 // both cards below: the role picker, a go button worded for the picked role (lead = its Line Lead wording), show the card
 const roles=lead=>{const go=$('go'),lab=()=>{go.textContent=role==='fork'?'Clock In As Forklift Driver':lead};
  roleWire();lab();$('card').querySelector('.role').addEventListener('click',lab);go.onclick=clockIn;$('ov').hidden=false};
 // fired (WU_FIRE write-ups in one shift): no paycheck, same shift again (cash and upgrades kept)
 if(R.fired){
  $('card').innerHTML=`<h2>You're fired</h2><div class="grade" style="color:var(--red)">✖</div>
  <p class="firedLine">“You're fired!”</p>
  <p>${R.wu.length} write-ups in one shift. Security walks you out at ${clock()}.</p>${wuList}
  <div class="rep"><span>Good bottles racked</span><b>${made} / ${R.quota}</b><span>Paycheck</span><b>$0</b></div>
  <p>No paycheck for this one. You keep your cash and upgrades, and you can try shift ${S.shift} again.</p>
  ${roleHTML()}<button class="go" id="go"></button>`;
  roles(`Beg for your job back (shift ${S.shift})`);return}
 let gi=ratio>=1.3?0:ratio>=1.1?1:ratio>=1?2:ratio>=.8?3:4;if(R.def>5&&gi<4)gi++;
 const g='SABCF'[gi],passed=ratio>=1;
 const pay=Math.max(0,Math.round((made-R.def*2-R.wrong*2)*(passed?1:.5)))+R.bonus; // good bottles pulled by mistake cost $2 each, like defects
 S.cash+=pay;if(passed)S.shift++;save();
 const col=['var(--yel)','var(--grn)','var(--grn)','var(--blu)','var(--red)'][gi];
 $('card').innerHTML=`<h2>${passed?'Shift complete':'Missed quota'}</h2><div class="grade" style="color:${col}">${g}</div>
 <div class="rep"><span>Good bottles racked</span><b>${made} / ${R.quota}</b><span>Defects shipped</span><b>${R.def}${R.def>5?' (grade −1)':''}</b><span>Rejected (By Sensors Or By Hand)</span><b>${R.rej}</b><span>Visual window trips</span><b>${R.trips}</b><span>Breakdowns (Robots, Decapper, Leak Tester, Filler, Conveyor Motors)</span><b>${R.mtrips}</b><span>Bottles kicked to the reject lane</span><b>${R.kicked}</b><span>Reject jugs spilled on the floor</span><b>${R.spilled}</b>${R.baled?`<span>Reject jugs baled</span><b>${R.baled}</b>`:''}<span>Smoke breaks</span><b>${R.breaks}</b>${whRep()}<span>Bad bottles pulled (window)</span><b>${R.pulled}</b><span>Bad bottles missed (window)</span><b>${R.missed}</b><span>Good bottles pulled by mistake</span><b>${R.wrong}${R.wrong?` (−$${R.wrong*2})`:''}</b><span>Machines fixed</span><b>${R.fixed}</b><span>Write-ups</span><b>${R.wu.length} / ${WU_FIRE}</b><span>Rush bonus</span><b>$${R.bonus}</b><span>Paycheck${passed?'':' (half pay)'}</span><b>$${pay}</b></div>
 ${R.def?`<p class="defBy">Defects shipped, by cause: ${Object.entries(R.defBy).map(([k,n])=>`${n} × ${DEFSHORT[k]||k}`).join(' · ')}</p>`:''}
 ${wuList}<p>${passed?'Next shift the quota goes up. Spend some cash first.':'Same shift again. Upgrades might help.'}</p>
 <div class="shop" id="shop"></div>${roleHTML()}<button class="go" id="go"></button>`;
 shop();roles(`Clock in for shift ${S.shift}`);
}
// warehouse lines on the report card (Dec 20 2026; warehouse.js whStatus, if it's loaded)
function whRep(){const w=typeof whStatus==='function'?whStatus():null;if(!w)return '';
 return `<span>Racks shipped</span><b>${w.shipped|0}</b><span>Racks put away in the warehouse</span><b>${w.stored|0}</b><span>Racks pulled from the warehouse (oldest first)</span><b>${w.pulled|0}</b><span>Trailers shipped short</span><b>${w.short|0}</b>`}
const DEFSHORT={smell:'smelly jug let through at the window',debris:'dirty jug let through at the window'};
function shop(){
 // creator mode (tutorial.js): every upgrade is free (cash untouched)
 // one-level upgrades (bigger hopper, helper) say Bought / Hired instead of a level number
 $('shop').innerHTML=SHOP.map(u=>{const lv=S.upg[u.k],cost=upgCost(u),max=lv>=u.max,one=u.max===1;return `<button data-k="${u.k}" ${max||(!creator&&S.cash<cost)?'disabled':''}><span>${u.t}${one?'':` (lvl ${lv})`}<small>${u.d}</small></span><b>${max?(one?(u.k==='helper'?'Hired':'Bought'):'Maxed'):creator?'Free':'$'+cost}</b></button>`}).join('');
 $('shop').onclick=e=>{const b=e.target.closest('button');if(!b)return;const u=SHOP.find(x=>x.k===b.dataset.k),cost=upgCost(u);if((creator||S.cash>=cost)&&S.upg[u.k]<u.max){if(!creator)S.cash-=cost;S.upg[u.k]++;save();shop()}};
}
function intro(){
 $('card').dataset.v='intro';
 $('card').innerHTML=`<h1 class="ttl">Shift Lead</h1>
 <p>Work the returnable bottle line for a 12-hour shift and hit quota. The last 4 hours are overtime: things break more.</p>
 <p class="tip">Esc anytime for the pause menu: Controls and Settings are in there.</p>
 ${roleHTML()}
 <button class="go" id="go">Start Game · Shift ${S.shift}</button>
 <div class="imenu"><button class="ghost" data-ip="controls">Controls</button><button class="ghost" data-ip="saves">Save / Load Game</button><button class="ghost" data-ip="settings">Settings</button><button class="ghost" data-ip="new">New Game</button></div>`;
 // clock-in card menu (Justin, Dec 19 2026): the pause menu's pages, opened straight from here (Back returns to this card); no shop here
 $('card').querySelectorAll('[data-ip]').forEach(b=>b.onclick=()=>pausePage(b.dataset.ip));
 $('go').onclick=clockIn;roleWire();
}
// role choice on the start card and the end-of-shift card (fkplay.js role / roleSet, saved as shiftlead.role)
const roleHTML=()=>`<div class="role" role="radiogroup" aria-label="Role"><button class="ghost${role==='lead'?' on':''}" data-role="lead" role="radio" aria-checked="${role==='lead'}">Line Lead<small>Run The Bottle Line</small></button><button class="ghost${role==='fork'?' on':''}" data-role="fork" role="radio" aria-checked="${role==='fork'}">Forklift Driver<small>Work The Warehouse</small></button></div>`;
function roleWire(){$('card').querySelectorAll('[data-role]').forEach(b=>b.onclick=()=>{roleSet(b.dataset.role);$('card').querySelectorAll('[data-role]').forEach(o=>{const on=o.dataset.role===role;o.classList.toggle('on',on);o.setAttribute('aria-checked',on)})})}
// the Forklift Driver's report card (fkplay.js; the AI ran the line): the warehouse numbers, a paycheck for the racks
// you moved. No quota, no write-ups, and it doesn't move the Line Lead's shift number on (crude first version).
const FK_PAY=15;
function forkEnd(){const n=FK.moved,gi=n>=12?0:n>=9?1:n>=6?2:n>=3?3:4,g='SABCF'[gi],w=typeof whStatus==='function'?whStatus():null;
 const pay=Math.max(0,n*FK_PAY-(w?w.short|0:0)*10);S.cash+=pay;save();
 const col=['var(--yel)','var(--grn)','var(--grn)','var(--blu)','var(--red)'][gi];
 $('card').innerHTML=`<h2>Shift Complete · Forklift Driver</h2><div class="grade" style="color:${col}">${g}</div>
 <div class="rep"><span>Racks You Moved</span><b>${n}</b>${whRep()}<span>Paycheck ($${FK_PAY} A Rack, −$10 A Short Trailer)</span><b>$${pay}</b></div>
 <p>The Line Ran Itself Tonight. Pick A Role For The Next Shift:</p>${roleHTML()}<button class="go" id="go">Clock In Again</button>`;
 roleWire();$('go').onclick=clockIn;$('ov').hidden=false}
window.shift={chaos,state:()=>({S,R,pos,P})};
buildWorld();lineWas=lineNow();fit();titleStart();intro();$('load').remove();requestAnimationFrame(loop);
