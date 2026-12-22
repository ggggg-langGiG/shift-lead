// Shift Lead 4/7: shift state, faults, E interactions, what each station does to a bottle, chaos events, sim()
// ---------- game state ----------
let R=null,running=false,editing=false,spd=0;
const DOSE_LOW=35; // % below which a washer chemical tank counts as low (its tube lights up in the dose mini-game, mg-dose.js)
const PURGE=3; // seconds the sniffer purge runs after one press of E
const LANE=6; // bottles the reject lane holds
const REJ_WARN=3; // the reject lane's amber warning (stack light, ! icon, HUD) starts at this many bottles (Justin, Dec 18 2026)
// Reject lane (Justin, Dec 2026 batch 2): the lane is long enough for 6 bottles; kicked bottles roll down to the yellow
// stopper at its far end and queue against it, never past it. The photo eye sits at the lane's ENTRANCE end (near the
// kicker), so it only sees a bottle once the rejects have backed all the way up to it (the 6th one). Then the lane trips
// and the FILLER stops (no more bottles come down) until the lead clears the lane.
const LANE_STOP=2.505;               // metres down the lane: the stopper's face (machines.js mRej, LL)
const LANE_EYE=.5;                   // the lane's photo eye, at the entrance end
const laneEye=()=>R.lane.some((x,k)=>x.v>=laneSpot(k)-1e-3&&Math.abs(x.v-LANE_EYE)<.17); // a bottle standing in its beam
// Sniffer reject (Justin, Dec 2026): a jug that fails the smell test rides on to a kicker SKO past the head, which
// pushes it off the belt into a reject bin beside the sniffer (inside the loop). SBIN jugs fill the bin; a full bin
// stops the line until the lead empties it (one E press).
const SBIN=8,SKO=14,SKICK=.45; // SKICK: seconds the kick takes at 1x
const S0=10.5;  // map units (.525 m) from a robot's middle to the downstream / upstream end of its two lanes of 4
const ML=12;    // map units (.6 m): lane 2's angled merge (unload) / split (load) piece past the end of the lanes
const TP=6.6;   // map units (.33 m): bottle pitch inside a train (the 8 set down together leave as one tight line). Bottles
                // are .326 m wide (bGeo), so train-mates just touch without overlapping (Justin)
const ZONE=[-10.5,-3.5,3.5,10.5]; // the 4 spots along a lane (map units from the robot's middle, downstream last): .35 m apart,
                // the same pitch as the 4x2 head, so full-size jugs stand side by side without overlapping
// Line balance (Justin, Dec 2026 speed batch): the filler is the bottleneck and sets the pace: FILL_RATE bottles a
// second at 1x (12 per cycle). Every machine before it (unload robot, decapper, sniffer, leak tester, and their belts)
// runs UPF = 30% faster than the filler, all at that same rate, so bottles flow straight through and only pile up in
// front of the filler; everything after it (capper, reject, load robot, belts) runs DNF, a little faster than the filler.
// Each machine's own timings are set so that at 1x it keeps up with FILL_RATE (robot arm: ARM_T in render.js,
// decapper: DCT in machines.js); UPF / DNF then speed them up.
// Robots batch (Justin, Dec 2026): each robot cycle (pick 8, move, place, come back) takes ARM_T (render.js; 10 s then, 7.3 s since the cleanup batch), so a
// robot moves about 48 bottles a minute (about 44 with rack changes and the top-row passes). The filler stays the
// bottleneck, a bit slower than the robots: FILL_RATE .65 = 39 a minute. Everything between the unload robot and the
// filler still runs UPF faster than the filler.
// Line timing batch (Justin, Dec 18 2026), real-line numbers. These override the notes above:
// - unload / load robot: one cycle (pick 8, move, place, come back) about 5 s (ARM_T in render.js): ~96 bottles a minute
// - washer: one index every WASH_T (8.1 s) of a row of 12 = ~89 a minute (washSim below)
// - filler: FILL_RATE a bit under what the washer delivers, so it stays the bottleneck (~80 a minute)
// - decapper, sniffer, leak tester, visual: keep up with the unload robot (UPF), so the only queue on a normal run is
//   the buffer in front of the washer
const UPF=1.3,DNF=1.1,FILL_RATE=1.33;
// The line now moves about twice as many bottles a minute as before this batch. Chances that are rolled per bottle
// (smelly / leaking returns, capper misses, scrap caps per pulled cap) are scaled by PACE_K, so bins fill, the leak
// tester trips and the reject lane fills on the same clock as before (they would otherwise come twice as often).
const PACE_K=.65/FILL_RATE;
// chemical used per bottle: scaled with the line's pace (FILL_RATE was 1.4 when it was tuned), so the tanks still run low on the
// same clock as before (Justin: keep the chemical timing as it is)
const CHEM_K=1.4/FILL_RATE;
// ---------- washer index cycle (Justin, Dec 18 2026) ----------
// The washer runs in index cycles, one every WASH_T seconds (8.1 s at 1x). Each cycle the infeed pusher loads a row of
// WCOLS (12) into the washer and everything inside moves on one row; it holds WROWS (20) rows (240 bottles) through
// pre-wash, chemical wash, chemical rinse and the ozone rinse. Each index pushes one clean row out onto the discharge table,
// which feeds it onto the belt to the filler one bottle at a time. It never runs a partial row. The infeed photo eye sits
// W_EYE bottles (1.5 rows) back from the front of the queue: if it isn't blocked when a cycle ends, the washer waits
// (and goes again as soon as bottles back up over the eye). It also waits while the last row is still on the
// discharge table (the filler is the bottleneck, so the belt to it backs up now and then).
const WASH_T=8.1,WROWS=20,WCOLS=12,W_IDX=1.4,W_ZP=.29,W_EYE=17,W_OUT=2.5; // W_IDX: seconds the index move takes; W_ZP: m between bottles across a row; W_OUT: m/s on the discharge table
const wLen=()=>WASH.length*WSTEP/20;                      // inside length, metres (4 sections of 5 m)
const wIn=()=>pp[WASH[0]]-WSTEP/2,wOut=()=>pp[WASH[WASH.length-1]]+WSTEP/2; // path s of the infeed / outfeed face
const wStop=()=>wIn()-4;                                  // where the front of the infeed queue stands (.2 m before the door)
const wSlot=(r,j)=>[(r+.5)*wLen()/(WROWS+1),(j-(WCOLS-1)/2)*W_ZP]; // row slot r (0 = just loaded .. WROWS = discharge), column j: washer-local [along, across] m
const wSec=r=>Math.min(WASH.length-1,Math.floor((r+.5)/(WROWS+1)*WASH.length)); // which section row slot r is in
// accumulation: from the leak tester's outfeed on, queued bottles close right up (TP) like on a real accumulation belt,
// so the long belts (leak tester -> visual -> washer, washer -> filler -> load robot) work as buffers
const accS=()=>pp[IX.leak]+SLOT.HL*20;
const SNIFF_DW=.3; // seconds a jug stops under the sniffer while the head drops onto its neck and samples (at 1x)
const CAPMISS=.02; // chance the capper misses a cap on a bottle (goes up on later shifts and in overtime)
// Pacing (Justin, Dec 2026 cleanup batch: busy but never overwhelming):
// - SCRAP_CAP: % of the decapper's scrap bins one pulled cap fills (was 1.5: the bins now fill at half the rate)
// - MEMORY: chance a nasty bottle gives the sniffer memory effect (was .12). With its random drift also halved (sim),
//   the sniffer needs a purge half as often.
// - CHEM_USE: % of a washer tank one bottle uses. Both tanks use the same amount now (the chemical wash used twice the
//   rinse's, .6 vs .3, so tank 1 dropped right after a dose); together they drain a third slower than before
//   (.6+.3 = .9 a bottle, now .3+.3 = .6). From full, a tank goes low (DOSE_LOW) after about 100 bottles.
const SCRAP_CAP=.75*PACE_K,MEMORY=.06,CHEM_USE=.3;
// leak tester / filler cycle steps, seconds at 1x (slotSim). The filler's fill step takes whatever is left of its
// 12 / FILL_RATE second cycle (the water visibly rises); the leak test is short.
const SLT_L={push:.55,ret:.4,down:.4,test:1.6,up:.4},SLT_F={push:.55,ret:.4,down:.4,test:0,up:.4};
SLT_F.test=12/FILL_RATE-SLT_F.push-SLT_F.ret-SLT_F.down-SLT_F.up;
const slt=mi=>ST[mi].k==='fill'?SLT_F:SLT_L;
// cap hopper (Justin): one full load lasts about half a shift, so the lead refills it about twice a shift (it starts
// the shift at 60%). CAP_USE = % per bottle capped: half a shift's bottles at the filler's pace, with some downtime.
const CAP_USE=100/(FILL_RATE*LEN/2*.85);
// quota: QUOTA / QUOTA_UP in config.js (the line racks about 120 a shift with no breakdowns at 1x)
const PAL_N=4; // cap boxes on the pallet at clock-in (Justin, Dec 20 2026): each one grabbed is gone until next shift
const REACH=2,PAL_REACH=1; // E works within about 2 m of a machine's footprint, a dose button, the hopper or the pallet (Justin, Dec 2026)
const DECAP_REACH=1.2; // the decapper reaches 1.2 m farther (Justin, Dec 19 2026: its scrap bins stand in the way, he had to get right up on it)
const laneSpot=k=>Math.max(.05,LANE_STOP-.17-.36*k); // where the k-th bottle in the reject lane rests: metres down the lane (against the stopper first)
// Reject spills (Justin, Dec 18 2026): once the lane holds its LANE (6), any more rejects fly off the end of the lane and
// land on the floor round it (R.spill, drawn by render.js), some standing, some tipped over. They lie there until
// somebody picks them up (E near them, or the helper / the coworker on your smoke break). A live watcher eye that sees
// them writes you up (watchSim).
function spillJug(b){const rl=stObj[IX.rej]&&stObj[IX.rej].lane;if(!rl)return;
 const v=new T.Vector3(),free=(x,z)=>!colliders.concat(conveyors).some(c=>!c.walk&&inBox(x,z,c,.22))&&!R.spill.some(q=>Math.hypot(q.x-x,q.z-z)<.36);
 let x=0,z=0;
 for(let k=0;k<16;k++){const lz=LANE_STOP-.7+Math.random()*2.1,lx=lz<LANE_STOP+.45?(Math.random()<.5?-1:1)*(1.05+Math.random()*.6):(Math.random()*2-1)*1.1;
  v.set(lx,0,lz).applyMatrix4(rl);x=v.x;z=v.z;if(free(x,z))break}
 v.set(0,.003,.2).applyMatrix4(rl); // it leaves the lane at its head, flies over the queued bottles and drops off the end
 R.spill.push({x,z,x0:v.x,y0:v.y,z0:v.z,t:0,tip:Math.random()<.55,ry:Math.random()*6.28,d:b.d||null})}
// pick the spilled jugs up (who: '' = the lead, or 'Your helper' / 'Your coworker'); they're thrown out with the rejects
// They go into the reject bucket beside the lane (Justin, Dec 19 2026; R.rbin, RBIN; built in scene.js buildRBin): past
// RBIN it overflows like the other bins (jugs on the floor round it, write-ups) until somebody empties it with E.
const RBIN=18; // a square tote 1.33 m across: 3 layers of 6 (scene.js buildRBin)
function clearSpill(who){const n=R.spill.length;if(!n)return;R.spill=[];R.spillWu=0;const was=R.rbin;R.rbin+=n;
 say(`${who||'You'} picked up ${n} spilled reject jug${n>1?'s':''} and put ${n>1?'them':'it'} in the reject bucket.`);
 if(was<=RBIN&&R.rbin>RBIN)say('The reject bucket is overflowing! Empty it before somebody notices.')}
// the washer is stopped: a chemical tank ran empty (the chemical wash section carries the fault). Dosing restarts it (washSim).
const washDown=()=>!!R&&R.st[IX.chem].state==='trip';
function washTrip(which){const st=R.st[IX.chem];if(st.state!=='ok')return;st.state='trip';st.hard=0;
 say(`The ${which} tank ran empty! The washer stopped. Dose it to restart.`)}
// smoke-break luck (crew.js): for LUCK_T seconds after a break, breakdowns, bad returns and capper misses are rarer
// tutCalm: while the first-shift tutorial is on, the line runs smooth (Justin, Dec 19 2026): luck() is 0, so no random
// breakdowns, slot jams, leakers, bad / dirty returns, sniffer drift or capper misses; the chemical tanks and the
// decapper's scrap bins don't change and no random chaos events fire. The line itself keeps running as normal.
const tutCalm=()=>(typeof TUT!=='undefined'&&TUT.on)||(typeof FK!=='undefined'&&FK.on); // (Forklift Driver role, fkplay.js: the AI runs the line, calm like the tutorial)
// R.smk: from the moment B is pressed until he's back, nothing breaks at random (Justin, Dec 19 2026: he can't move
// while the coworker walks over, so a machine going down then isn't fair)
const luck=()=>tutCalm()||(R&&R.smk)?0:R&&R.luck>0?LUCK_K:1;
const slotState=()=>({inf:[],plate:null,pushNew:null,pushOld:null,out:[],ph:'wait',t:0,tested:false,fl:0,n:0,tr:'',inMv:false,outMv:false});
// Pace. A shift is LEN real seconds (12 game hours). Random breakdowns have a cool-down (CALM seconds, shorter on
// later shifts and in overtime) so they never stack back to back. Overtime = the last 4 hours (after 2 AM; night shift since Dec 20 2026).
const OVERTIME=LEN*8/12;
const shiftN=()=>Math.min(HARD_MAX,S.shift-1); // shifts' worth of ramp (config.js HARD_MAX)
const shiftRamp=()=>1+HARD_UP*shiftN();        // breakdowns / capper misses: +25% a shift (was 12%)
const drainRamp=()=>1+.06*shiftN();            // chemical and cap use: +6% a shift
const inOT=()=>R.t>=OVERTIME;
const calmFor=()=>Math.max(8,26-2*(S.shift-1))*(inOT()?.7:1);
function newShift(){
 R={t:0,made:0,def:0,rej:0,pulled:0,quota:Math.max(1,Math.min(QUOTA_MAX,Math.round(QUOTA+(S.shift-1)*QUOTA_UP))),
  wu:[],fired:0,hopCd:0,wuNote:null, // write-ups this shift (reasons), fired: the 3rd one just landed (sim ends the shift)
  eye:{k:-1,t:eyeGap(),o:0,bl:9}, // watcher eyes: k = the live one (-1 none), t = seconds left (closed: till one opens), o = how open, bl = till its next blink
  ov:{decap:{t:0,wu:0},sniff:{t:0,wu:0},rbin:{t:0,wu:0}},rbin:0, // bins over 100%: how long, and written up already this time
  morale:80,chemW:70,chemR:70,caps:60,boxes:PAL_N,scrap:0,pep:0,rush:null,batch:0,spawn:0,b:[],log:[],bonus:0,events:0,fixed:0,recent:[],carry:null,trips:0,mtrips:0,wrong:0,missed:0,
  calm:20,ot:false, // calm: seconds before the next random breakdown may happen (20 s grace at clock-in)
  lane:[],back:[],kicked:0,capMiss:0,dirtyNext:0,sbin:0,
  spill:[],spilled:0,spillWu:0, // reject jugs lying on the floor by the lane, how many spilled this shift, written up for the ones there now
  smk:null,smokeCd:0,luck:0,breaks:0, // smoke break (crew.js): the break in progress, seconds till the next, seconds of luck left // sbin: jugs in the sniffer's reject bin // dirtyNext: the next bottle off the unload robot is a dirty one (visual window, see sim)
  unloaded:0,loaded:0, // bottles that went onto the line off the unload robot / into the load robot's pick zone (stats)
  drop:[[],[]],dropTr:0,pick:[],pickWait:0, // drop: unload lanes 1 and 2, each a list of bottle spots (map units, front first); dropTr: id of the train they leave as
  // pick: load robot's pick zone (up to 8 {u: where, e: its spot, l: lane}); pickWait: the load head just picked up and hasn't lifted clear yet. See sim()
  dc:{ph:'fill',t:0,set:[],caps:null}, // decapper claw cycle (decapSim)
  mc:{[IX.leak]:slotState(),[IX.fill]:slotState()}, // what's inside the leak tester and the filler (slotSim)
  capsPut:0,kickT:-9, // caps seated by the capper (its chute feeds the next one), last time the reject kicker fired
  defBy:{}, // defects racked, by cause (report card)
  wsh:washState(), // the washer's rows (washSim)
  st:ST.map(()=>({state:'ok',fix:0,need:0,purge:0,down:0,wu:0}))}; // down: seconds in its current fault; wu: written up for it already
 // the line was running when you clocked in: the washer is full, and its infeed buffer (back from the washer to the leak
 // tester's outfeed) is backed up, so the washer runs while the first returns make their way round from the robot
 for(let k=0,s=wStop();s>=accS()+TP;k++,s-=TP)R.b.push({s,tr:'q0',dc:1,insp:1});
 // ...and the leak tester holds a tested 12 on its plate and 12 more on its infeed (it starts cycling straight away)
 {const m=R.mc[IX.leak],jug=o=>Object.assign({s:0,dc:1,inM:IX.leak},o);
  m.inf=[...Array(12)].map((_,k)=>jug({mz:slotZ(11-k),mL:0}));m.plate=[...Array(12)].map((_,k)=>jug({mz:slotZ(k),mL:1}));m.tested=true}
 say(`Shift ${S.shift} started. Quota is ${R.quota} good bottles racked.`);
}
function washState(){const rows=[];
 for(let r=0;r<WROWS;r++){const row=[];for(let j=0;j<WCOLS;j++){const [x,z]=wSlot(r,j);row.push({s:0,dc:1,insp:1,inWs:1,wx:x,wz:z,wj:j})}row.sec=wSec(r);rows.push(row)}
 return {rows,out:[],mov:null,load:null,ph:'ready',t:0,why:'',n:0,since:9,tr:''}}
// is machine i standing still? Its own breakdown, or (the filler) the reject lane's eye blocked. The reject lane itself
// keeps running when it trips: the bottles already past the filler still go by (and get kicked if they have no cap).
// Full bins no longer stop anything (Justin, Dec 2026 write-up batch): they overflow onto the floor instead (write-ups).
// (The lane never holds more than LANE now: more rejects spill onto the floor, so the belt never waits at the kicker.)
const stopped=i=>{if(!R)return false;const k=ST[i].k,s=R.st[i].state;
 return ((s==='jam'||s==='trip')&&k!=='rej')||(k==='fill'&&R.st[IX.rej].state==='trip')}
// what the E prompt / alerts say for each tripped machine
const TRIP={vis:['Inspect the bottles at the window','Visual window tripped: check the bottles'],
 decap:['Look inside the decapper: pull the leftover caps','Decapper missed caps: pull them'],
 leak:['Clear the leak tester jam','Leak tester jammed: clear the slots'],leakL:['Pull the leaker out of the leak tester','Leak tester found a leaker: pull it'],fill:['Clear the filler jam','Filler jammed: clear the slots'],
 rej:['Cap the bottles in the reject lane','Reject lane backed up to its eye: filler stopped'],
 unload:['Fix the unload robot head','Unload robot missed a grab: fix the head'],load:['Fix the load robot head','Load robot missed a grab: fix the head'],
 chem:['Dose the washer','Washer STOPPED: a chemical tank ran empty. Dose it']};
// why a defect got racked (b.d), for the radio and the report card
// (an empty chemical tank no longer makes defects: the washer stops instead, Justin Dec 18 2026)
const DEFWHY={smell:'a smelly jug got past a drifted sniffer and was let through at the visual window',
 debris:'a dirty jug was let through at the visual window','no ozone':'the ozone rinse was off'};
// hard: a chat-caused trip (the mini-game gets an extra problem)
function fault(i,hard){const s=ST[i],st=R.st[i];if(!s.fault||st.state!=='ok')return;
 // visual window: its random "breakdown" is usually a dirty bottle coming down the line (it trips when it gets there),
 // sometimes a false trip right away
 if(s.fault==='trip'){if(s.k==='vis'){if(Math.random()<.3)visTrip(null);else R.dirtyNext=1;return}st.state='trip';st.hard=hard?1:0;R.mtrips++;say(s.say);return}
 st.state=s.fault;st.need=s.taps;st.fix=0;say(s.say)}
// trip the visual window. b = the bad bottle that just reached it, or null for a random trip
// (which uses whatever bottle is at the window, and is skipped if the window is empty)
function visTrip(b){const st=R.st[IX.vis],pv=pp[IX.vis];if(st.state!=='ok')return;
 if(!b)b=R.b.filter(x=>!x.gone&&Math.abs(x.s-pv)<GAP*1.5).sort((x,y)=>y.s-x.s)[0];
 if(!b)return;
 b.hold=1;st.state='trip';R.trips++;R.calm=Math.max(R.calm,calmFor());say(ST[IX.vis].say)} // cool-down after it, like any breakdown
// What E would use: everything within REACH (2 m) of where you stand, measured to a machine's footprint, a prop's
// footprint or the washer's Dose station. The closest wins, but something that needs you (a tripped machine, the reject
// lane, a full scrap bin, the hopper while you carry caps) gets a little head start, and the Dose station beats the washer
// section it sits on.
function nearest(){
 let best=null,bd=1e9;
 const need=i=>{const st=R&&R.st[i],k=ST[i].k;return !!st&&(st.state!=='ok'||(k==='rej'&&R.lane.length>0)||(k==='decap'&&R.scrap>=60)||(k==='sniff'&&R.sbin>=SBIN/2))};
 stObj.forEach((o,i)=>{const dx=Math.max(Math.abs(P.x-o.cx)-o.hw,0),dz=Math.max(Math.abs(P.z-o.cz)-o.hd,0),d=Math.hypot(dx,dz);
  if(d>REACH+(ST[i].k==='decap'?DECAP_REACH:0))return;const sc=d-(need(i)?.6:0)+(ST[i].wash?.3:0);if(sc<bd){bd=sc;best={t:'st',i}}});
 props.forEach(p=>{const e=p.kind==='caps'?.65:1.1,d=Math.hypot(Math.max(Math.abs(P.x-p.x)-e,0),Math.max(Math.abs(P.z-p.z)-e,0));
  const pal=p.kind==='caps'&&R&&!R.carry&&R.boxes>0; // cap pallet: reaches 1 m farther and wins over the filler / hopper next to it when your hands are empty (Justin, Dec 20 2026: had to stand right on it)
  if(d>REACH+(pal?PAL_REACH:0))return;const sc=d-(p.kind==='hopper'&&R&&R.carry?.6:0)-(pal?.8:0);if(sc<bd){bd=sc;best={t:'prop',p}}});
 doses.forEach(d=>{const dd=Math.hypot(P.x-d.x,P.z-d.z);if(dd>REACH+.15)return;const sc=dd-2;if(sc<bd){bd=sc;best={t:'dose',d,i:d.i}}});
 // the crossover stairs (plant.js): E at either foot climbs over the belt
 // (no E any more: walking into them takes them, player.js movePlayer)
 // reject jugs spilled on the floor: E within reach of any of them picks them all up
 if(R)for(const q of R.spill){const dd=Math.hypot(P.x-q.x,P.z-q.z);if(dd>REACH)continue;const sc=dd-.7;if(sc<bd){bd=sc;best={t:'spill'}}}
 // the reject bucket beside the lane (scene.js rbinAt): E empties it
 if(R&&rbinAt&&R.rbin>0){const dd=Math.max(0,Math.hypot(P.x-rbinAt.x,P.z-rbinAt.z)-rbinAt.r);if(dd<=REACH){const sc=dd-(R.rbin>=RBIN?.8:.2);if(sc<bd){bd=sc;best={t:'rbin'}}}}
 // the baler (baler.js): E there with reject jugs in your arms opens the baler mini-game
 if(typeof balerNear==='function'){const q=balerNear();if(q&&q.sc<bd){bd=q.sc;best=q}}
 // a jammed or drifting section gets fixed first, even from its dose button
 if(best&&best.t==='dose'&&R&&R.st[best.i].state!=='ok')best={t:'st',i:best.i};
 return best;
}
function promptFor(n){
 if(!n||!R)return null;
 if(n.t==='spill')return `<kbd>E</kbd>Pick up the ${R.spill.length} spilled reject jug${R.spill.length>1?'s':''}`;
 if(n.t==='baler')return balerPrompt();
 if(n.t==='rbin'&&typeof balerBucketPrompt==='function')return balerBucketPrompt(); // pick the jugs up and take them to the baler (baler.js)
 if(n.t==='rbin')return `<kbd>E</kbd>Empty the reject bucket (${binPct('rbin')}%${R.rbin>RBIN?': OVERFLOWING':''})`;
 if(n.t==='prop'){
  if(n.p.kind==='hopper')return R.carry==='caps'?'<kbd>E</kbd>Load caps into the bulk hopper':`Bulk cap hopper (${Math.round(R.caps)}%)${R.caps<35?' — grab a box from the pallet':''}`;
  if(R.carry)return 'Hands full';if(R.boxes<=0)return 'Cap pallet — new pallet on the way';return `<kbd>E</kbd>Grab a box of caps (${R.boxes} left)`}
 const i=n.i,s=ST[i],st=R.st[i];
 // the washer: one Dose station (Justin, Dec 2026 batch 2): E anywhere at the washer opens the Y-pipe dose mini-game
 if(n.t==='dose'||s.wash){const w=Math.round(R.chemW),r=Math.round(R.chemR),low=[R.chemW<DOSE_LOW&&'chemical wash',R.chemR<DOSE_LOW&&'chemical rinse'].filter(Boolean);
  if(washDown())return `<kbd>E</kbd>Washer STOPPED: dose it (wash ${w}% · rinse ${r}%)`;
  return `<kbd>E</kbd>Dose the washer (wash ${w}% · rinse ${r}%)${low.length?` — ${low.join(' and ')} low`:''}`}
 if(st.state==='trip')return `<kbd>E</kbd>${st.leak?TRIP.leakL[0]:TRIP[s.k]?TRIP[s.k][0]:`Clear the ${nm(i)} jam`}`;
 if(s.k==='rej')return R.lane.length?`<kbd>E</kbd>Cap the ${R.lane.length} bottle${R.lane.length>1?'s':''} in the reject lane${st.state==='trip'?' (filler stopped)':''}`:'Reject lane — empty';
 if(st.state==='jam')return `<kbd>E</kbd>Fix ${nm(i)} (${st.need-st.fix} left)`;
 if(s.k==='sniff'&&R.sbin>SBIN)return `<kbd>E</kbd>Empty the sniffer reject bin (${binPct('sniff')}%: OVERFLOWING)`;
 if(s.k==='decap'&&R.scrap>100)return `<kbd>E</kbd>Empty the scrap-cap bins (${Math.round(R.scrap)}%: OVERFLOWING)`;
 if(st.state==='drift'&&s.k==='sniff')return st.purge>0?`Sniffer purging… ${Math.ceil(st.purge)}s`:'<kbd>E</kbd>Purge the sniffer (3 s)';
 if(st.state==='drift')return `<kbd>E</kbd>Recalibrate ${nm(i)} (${st.need-st.fix} left)`;
 if(s.k==='sniff'&&R.sbin>0)return `<kbd>E</kbd>Empty the sniffer reject bin (${binPct('sniff')}%)`;
 if(s.k==='fill'&&stopped(i))return 'Filler stopped: the reject lane is backed up. Clear the lane.';
 if(s.k==='decap'&&R.scrap>=60)return `<kbd>E</kbd>Empty the scrap-cap bin (${Math.round(R.scrap)}% full)`;
 if(s.k==='vis')return 'Visual window — watching';
 if(s.k==='cap'&&R.carry==='caps')return 'Capper — load the caps into the bulk hopper';
 if(s.k==='cap'&&R.caps<=0)return 'Capper: OUT OF CAPS — every bottle goes to the reject lane. Load the hopper!';
 if(s.k==='cap'&&R.caps<35)return 'Capper: caps low — load the bulk hopper from the pallet';
 return `${nm(i)} — running fine`;
}
function interact(){
 if(!R||!running||editing||R.smk||P.grab)return; // (mid cap-box grab / load: player.js P.grab) (on a smoke break the lead is outside: crew.js)
 const n=nearest();if(!n)return;
 if(n.t==='spill'){clearSpill('');return}
 if(n.t==='baler'){balerE();return} // baler.js: the baler mini-game with jugs in your arms
 if(n.t==='rbin'&&typeof balerBucketE==='function'){balerBucketE();return} // baler.js: lift the jugs out as one armful
 if(n.t==='rbin'){const ov=R.rbin>RBIN;R.rbin=0;say(ov?'Emptied the overflowing reject bucket and picked up the jugs around it.':'Emptied the reject bucket.');return}
 if(n.t==='prop'){
  // (player.js boxInto / boxTake: he lifts the box and tips it into the hopper, or reaches down and picks one off the
  // pallet; the hopper fills when the box goes in, a box comes off the pallet on E, same as before)
  if(n.p.kind==='hopper'){if(R.carry==='caps'&&!P.grab)boxInto(n.p,()=>{R.caps=100;R.carry=null;say('Loaded the bulk cap hopper. The overhead conveyor feeds the capper.')});return}
  if(!R.carry&&R.boxes>0&&!P.grab){R.carry='caps';R.boxes--;const bx=n.p.g.userData.boxes;boxTake(bx&&bx[R.boxes]);say(R.boxes?`Grabbed a box of caps (${R.boxes} left on the pallet).`:'Grabbed the last box of caps on the pallet.')}return}
 // the washer's Dose station (or anywhere at the washer): the Y-pipe dose mini-game (mg-dose.js)
 if(n.t==='dose'||ST[n.i].wash){pressThen(()=>mgOpen(IX.chem));return} // a reach-and-tap of the button first (player.js pressThen)
 const i=n.i,s=ST[i],st=R.st[i];
 // a machine with a mini-game only ever clears through it (Justin): any breakdown there opens the close-up, never a
 // plain E press. (Emptying the decapper's scrap bin, below, is still one press: that's not a breakdown.)
 if(MINI[s.k]&&(st.state==='trip'||st.state==='jam')){st.state='trip';pressThen(()=>{if(running&&!MG.on)mgOpen(i)});return}
 if(s.k==='rej'){if(R.lane.length)pressThen(()=>{if(running&&!MG.on&&R.lane.length)mgOpen(i)});return} // reject lane: cap the bottles any time, before it fills
 // sniffer reject bin: one press empties it (a full bin comes first, then the purge)
 if(s.k==='sniff'&&R.sbin>0&&(R.sbin>=SBIN||st.state!=='drift'||st.purge>0)){const full=R.sbin>SBIN;R.sbin=0;say(full?'Emptied the overflowing sniffer reject bin and picked the jugs up off the floor.':'Emptied the sniffer reject bin.');return}
 if(st.state==='drift'&&s.k==='sniff'){if(!(st.purge>0)){st.purge=PURGE;say('Purging the sniffer…')}return} // one press starts a 3 s purge
 if(st.state!=='ok'){st.fix++;if(st.fix>=st.need){st.state='ok';st.fix=0;R.fixed++;say(`${nm(i)} is back up.`)}return}
 if(s.k==='decap'&&R.scrap>=60){const ov=R.scrap>100;R.scrap=0;say(ov?'Emptied the scrap-cap bins and swept the spilled caps off the floor.':'Emptied the decapper scrap-cap bin.')}
}
function process(i,b){
 const k=ST[i].k,st=R.st[i];
 // (the decapper's claws pull the caps in decapSim; the leak tester and filler work inside slotSim)
 // a smelly jug: marked for the kicker just past the head (sim), unless the sniffer has drifted and misses it
 if(k==='sniff'&&b.bad){if(st.state==='drift')b.d='smell';else{b.sk=1;if(Math.random()<MEMORY*luck()){st.state='drift';st.need=ST[i].taps;st.fix=0;say('Sniffer has memory effect after a nasty bottle. Purge it or contaminated bottles slip through.')}}}
 if(k==='vis'&&!b.insp&&(b.dirty||b.d==='smell'))visTrip(b); // bad bottle at the window: it trips
 // washer chemicals (Justin, Dec 18 2026): no more red "weak wash" defects; a tank that runs empty stops the washer
 // (the tanks hold while the tutorial is on: tutCalm)
 if(k==='chem'&&!tutCalm()){R.chemW=Math.max(0,R.chemW-CHEM_USE*CHEM_K*(1-.2*S.upg.tank)*drainRamp());if(R.chemW<=0)washTrip('chemical wash')}
 if(k==='rinse'&&!tutCalm()){R.chemR=Math.max(0,R.chemR-CHEM_USE*CHEM_K*(1-.2*S.upg.tank)*drainRamp());if(R.chemR<=0)washTrip('chemical rinse')}
 if(k==='ozone'&&st.state==='drift')b.d=b.d||'no ozone';
 if(k==='cap'){
  // no cap if the hopper is empty, the chute is jammed (chat), or now and then at random
  const miss=R.caps<=0||(R.capMiss>0&&R.capMiss--)||Math.random()<CAPMISS*PACE_K*shiftRamp()*(inOT()?1.3:1)*luck();
  // bigger cap hopper (shop): half the % per cap, so one fill lasts the whole shift instead of about half
  if(!miss){if(!tutCalm())R.caps=Math.max(0,R.caps-CAP_USE*(1-.2*S.upg.feeder)*(S.upg.hopper?.5:1)*drainRamp());b.cap=1;R.capsPut++;if(R.caps<=0)say('Cap hopper is empty! Every bottle now goes to the reject lane. Load caps fast.')}}
 // reject station: an uncapped bottle gets kicked onto the side lane. It rolls down the lane from the belt to its spot
 // (v = metres along the lane, render.js draws it there); the lane's eye trips it once one stops in the beam (sim).
 // The lane holds LANE (6) against its stopper; with the lane full the kicked jug spills onto the floor at its end.
 if(k==='rej'&&!b.cap){b.gone=1;R.kicked++;R.kickT=R.t;
  if(R.lane.length>=LANE){spillJug(b);R.spilled++;if(R.spill.length===1)say('Reject lane is full: jugs are spilling onto the floor! Cap the lane and pick them up.')}
  else R.lane.push({d:b.d||null,tilt:R.caps>0&&Math.random()<.35,v:-.45})}
}
function chaos(k){
 if(!R||!running)return;
 R.events++;
 if(k==='break'){const c=ST.map((_,i)=>i).filter(i=>(ST[i].fault||ST[i].k==='cap')&&ST[i].k!=='vis'&&R.st[i].state==='ok');if(c.length){const i=rnd(c);R.calm=Math.max(R.calm,calmFor());
  if(ST[i].k==='cap'){const n=4+S.shift;R.capMiss+=n;say(`📣 Chat jammed the cap chute. The next ${n} bottles come out with no cap: watch the reject lane.`)}
  else if(ST[i].fault==='trip'){fault(i,true);say(`📣 Chat jammed the ${nm(i)}. Go clear it.`)}
  else{fault(i);R.st[i].state='jam';R.st[i].need=12;say(`📣 Chat broke the ${nm(i)}. 12 presses to fix.`)}}}
 if(k==='rush'){if(R.rush)return;const need=8+S.shift*2;R.rush={need,start:R.made,left:30};say(`Rush order! ${need} extra good bottles in 30 seconds.`)}
 if(k==='batch'){R.batch=15;say('Nasty return batch coming. Watch the sniffer and the window.')}
 if(k==='inspect'){const n=R.recent.filter(x=>x).length;if(n){const m0=R.made;R.made=Math.max(0,m0-n*3);if(R.rush)R.rush.start-=m0-R.made; /* a rush order counts from there, so it keeps its progress */R.morale=Math.max(0,R.morale-10);say(`Inspector found ${n} bad bottles in the last racks. −${n*3} credit, morale −10.`)}else{R.morale=Math.min(100,R.morale+5);say('Inspector checked the last racks. Clean. Morale +5.')}}
 if(k==='pizza'){R.morale=Math.min(100,R.morale+20);say('Free pizza in the break room. Morale +20.')}
}
// ---------- decapper claw cycle (Justin, Dec 2026) ----------
// fill: wait until the photo eyes see 3 bottles standing still on the 3 stops (front stop DCP past the station point,
// the station point, DCP before it); then the claws come down, grip, pull the caps up (off the bottles), slide across
// to the side chute, let go (the caps go down the chute into the scrap bins: R.scrap), slide back; out: the 3 are let go
// (b.dc) and the stop waits until they've cleared it. Step times DCT (machines.js). Nothing moves while it's down.
// Line timing batch (Justin, Dec 18 2026): no low-level infeed eye. It works on whatever reaches it: with a bottle at
// the front stop it waits for 3 only while more are on their way in (DC_LOOK); otherwise it goes with 1 or 2.
const DC_LOOK=40; // map units (2 m) behind the back stop that count as "on its way in"
function decapSim(dt,sp){const d=R.dc,pd=pp[IX.decap];if(stopped(IX.decap))return;
 if(d.ph==='fill'){const set=[pd+DCP,pd,pd-DCP].map(w=>R.b.find(b=>!b.dc&&Math.abs(b.s-w)<.05&&!(b.mv>1e-4))||null);
  if(!set[0])return;
  const coming=R.b.some(b=>!b.dc&&!set.includes(b)&&b.s<pd+DCP&&b.s>pd-DCP-DC_LOOK);
  if(set.every(Boolean)||!coming){d.ph='down';d.t=0;d.set=set.filter(Boolean);d.caps=set.map(b=>!!(b&&b.old))}return}
 if(d.ph==='out'){if(d.set.every(b=>!R.b.includes(b)||b.s>pd+DCP+TP)){d.ph='fill';d.t=0;d.set=[];d.caps=null}return}
 d.t+=dt*sp;if(d.t<DCT[d.ph])return;
 if(d.ph==='grip')d.set.forEach(b=>{b.old=0}); // the caps come off the bottles with the claws
 if(d.ph==='side'){const n=d.caps.filter(Boolean).length;if(n&&!tutCalm()){const was=R.scrap;R.scrap+=SCRAP_CAP*n;if(was<=100&&R.scrap>100)say('Decapper scrap-cap bins are overflowing onto the floor! Empty them before somebody notices.')}} // let go over the chute (no cap at 100%: the bins overflow)
 if(d.ph==='up')d.set.forEach(b=>{b.dc=1}); // caps are up off the necks: let the 3 go while the carriage slides across
 d.ph={down:'grip',grip:'up',up:'side',side:'drop',drop:'back',back:'out'}[d.ph];d.t=0}

// ---------- leak tester / filler insides (Justin, Dec 2026; the model is mSlots in machines.js) ----------
// Machine-local metres along the flow (z): the infeed door at -HL, the outfeed door at +HL. A bottle (b.mz = z, b.mL =
// which belt: 0 infeed .. 1 plate .. 2 outfeed, in between while it slides across) rolls along the infeed to the dead
// end, the next ones queueing one pitch behind. With exactly 12 lined up (and the plate done and the outfeed clear by
// it), the pusher sweeps them onto the plate (shoving the done 12 onto the outfeed) and pulls back; the heads lower,
// test / fill, lift. Leak tester: a leaker trips the machine (leakTrip) until the lead pulls it by hand. The outfeed rolls them
// out the door back onto the line as one train, when there's room. Nothing moves while the machine is down.
// Leak tester found a leaker (Justin, Dec 2026: no kicker, no bin): it faults and stops the line. The lead walks over,
// presses E and pulls the leaker(s) out by hand in the close-up (mg-slots.js, leak mode), then restarts it.
function leakTrip(mi){const st=R.st[mi];if(st.state!=='ok')return;st.state='trip';st.leak=1;st.hard=0;R.mtrips++;
 say('Leak tester found a leaker. Line stopped: pull it out by hand.')}
function slotTake(mi,b,u){const m=R.mc[mi];if(!m||stopped(mi)||m.inf.length>=12)return false;
 const last=m.inf[m.inf.length-1],z=Math.min(-SLOT.HL+u,last?last.mz-SLOT.PT:Infinity);if(z<-SLOT.HL-1e-6)return false;
 b.inM=mi;b.mz=z;b.mL=0;m.inf.push(b);return true}
function slotSim(mi,dt,vm,sp){const m=R.mc[mi];if(!m)return;m.inMv=m.outMv=false;if(stopped(mi))return;
 const HL=SLOT.HL,PT=SLOT.PT,E=SLOT_END,fill=ST[mi].k==='fill',SLT=slt(mi);
 let lim=slotZ(11);for(const b of m.inf){const z=Math.min(b.mz+vm*dt,lim);if(z>b.mz+1e-6){m.inMv=true;b.mz=z}lim=b.mz-PT}
 m.t+=dt*sp;
 if(m.ph==='wait'){m.t=0;
  if(m.inf.length>=12&&m.inf.slice(0,12).every((b,k)=>b.mz>=slotZ(11-k)-.002)&&m.out.every(b=>b.mz>E+.02)&&(!m.plate||m.tested)){
   m.pushNew=m.inf.splice(0,12);m.pushOld=m.plate;m.plate=null;m.ph='push';m.fl=0;if(m.pushOld&&fill)m.pushOld.forEach(b=>{b.full=1})}}
 else if(m.ph==='push'){const f=Math.min(1,m.t/SLT.push),e=f*f*(3-2*f);m.pushNew.forEach(b=>{b.mL=e});if(m.pushOld)m.pushOld.forEach(b=>{b.mL=1+e});
  if(f>=1){m.plate=m.pushNew.reverse();m.plate.forEach(b=>{b.mL=1}); // plate[k] stands at slotZ(k)
   if(m.pushOld){m.tr='m'+mi+'.'+(++m.n);m.pushOld.forEach(b=>{b.mL=2;b.tr=m.tr});m.out.push(...m.pushOld);m.out.sort((a,b)=>b.mz-a.mz)}
   m.pushNew=m.pushOld=null;m.tested=false;m.ph='ret';m.t=0}}
 else if(m.ph==='ret'){if(m.t>=SLT.ret){m.ph='down';m.t=0}}
 else if(m.ph==='down'){if(m.t>=SLT.down){m.ph='test';m.t=0}}
 else if(m.ph==='test'){if(fill)m.fl=Math.min(1,m.t/SLT.test);if(m.t>=SLT.test){m.ph='up';m.t=0;m.tested=true;if(fill)m.fl=1;else if(m.plate.some(b=>b.leak))leakTrip(mi)}}
 else if(m.ph==='up'){if(m.t>=SLT.up){m.ph='wait';m.t=0}}
 // outfeed: roll toward the door
 let lim2=HL;
 for(const b of m.out){const z=Math.min(b.mz+vm*dt,lim2);if(z>b.mz+1e-6){m.outMv=true;b.mz=z}lim2=b.mz-PT}
 // out the door, back onto the line, when the belt there has room
 const b=m.out[0],sOut=pp[mi]+HL*20;
 // A machine standing right at the exit, closer than the outfeed door (the capper right off the filler, Justin), still
 // does its job: the bottle passes it on the way out (and waits in the outfeed while that machine is down).
 const skip=[];for(let j=1;j<ST.length-1;j++)if(j!==mi&&pp[j]>pp[mi]&&pp[j]<=sOut)skip.push(j);
 if(b&&b.mz>=HL-1e-4&&!skip.some(stopped)){let ah=null;for(const q of R.b)if(q.s>=sOut-.5&&(!ah||q.s<ah.s))ah=q;
  if(!ah||ah.s-sOut>=(ah.tr===b.tr?TP:GAP)){m.out.shift();delete b.inM;b.s=sOut;b.mv=0;
   for(const j of skip)if(!b.gone)process(j,b);
   if(!b.gone)R.b.push(b)}}}

// ---------- washer index cycle (constants and the idea: top of this file) ----------
// w.ph: 'idx' (the index move, W_IDX s) -> 'dwell' (the rest of the WASH_T cycle) -> 'ready' (cycle over: index again if
// it can) or 'wait' (w.why: 'in' = the infeed eye isn't blocked / no full row, 'out' = the last row is still on the
// discharge table). Bottles inside carry washer-local metres b.wx (along, from the infeed face) / b.wz (across) and
// their column b.wj; render.js draws them through the washer window.
const wLocal=s=>{const o=at(wIn()),p=at(s),a=washerAxis(pos);return [((p[0]-o[0])*a[0]+(p[1]-o[1])*a[1])/20,((p[0]-o[0])*-a[1]+(p[1]-o[1])*a[0])/20]};
const wQueue=()=>{const sS=wStop();return R.b.filter(b=>b.s>=sS-(WCOLS-.5)*TP&&b.s<=sS+.01&&!b.hold&&!(b.mv>1e-4)).sort((a,b)=>b.s-a.s)}; // a jug held for the visual window stays on the belt until that's cleared
const wEye=()=>{const e=wStop()-W_EYE*TP;return R.b.some(b=>Math.abs(b.s-e)<TP*.55&&!(b.mv>1e-4))}; // a bottle standing in the infeed eye's beam
function washSim(dt,sp){const w=R.wsh,L=wLen(),sm=f=>{f=Math.max(0,Math.min(1,f));return f*f*(3-2*f)};
 // stopped on an empty chemical tank (washTrip): nothing inside moves (no index, no discharge) until both tanks have
 // chemical again (the dose mini-game sets them in its finish(), or the coworker on your smoke break doses it)
 if(washDown()){if(R.chemW>0&&R.chemR>0&&!(MG.on&&MG.i===IX.chem)){R.st[IX.chem].state='ok';R.fixed++;say('Washer dosed. It starts up again.')}else return}
 w.t+=dt*sp;w.since+=dt*sp;
 if(w.ph==='idx'){const f=Math.min(1,w.t/W_IDX),e=sm(f);
  // rows slide on one slot; the new row comes in through the door first, then spreads across
  for(const b of w.mov){const ld=b.w0[0]<0,xf=ld?sm(f/.6):e,zf=ld?sm((f-.35)/.65):e;b.wx=b.w0[0]+(b.w1[0]-b.w0[0])*xf;b.wz=b.w0[1]+(b.w1[1]-b.w0[1])*zf}
  if(f>=1){const old=w.rows.pop();w.rows.unshift(w.load);w.load=null;w.mov=null;
   if(old){w.out=old;w.tr='w'+(++w.n)}
   // a row entering a section gets that section's treatment (the chemicals are used here: process)
   w.rows.forEach((row,r)=>{if(!row)return;const sc=wSec(r);while(row.sec<sc){row.sec++;for(const b of row)process(WASH[row.sec],b)}});
   w.ph='dwell';w.t=0;w.since=0}}
 else if(w.ph==='dwell'){if(w.t>=WASH_T-W_IDX)w.ph='ready'}
 if(w.ph==='ready'||w.ph==='wait'){const q=wQueue(),full=q.length>=WCOLS&&q[0].s>=wStop()-.5;
  if(w.out.length)w.why='out';else if(!full||!wEye())w.why='in';else w.why='';
  if(w.why)w.ph='wait';
  else{ // index: the infeed pusher takes the front 12, everything inside moves on a row
   const load=q.slice(0,WCOLS);load.sec=-1;
   load.forEach((b,j)=>{const [x,z]=wLocal(b.s);b.inWs=1;b.wx=x;b.wz=z;b.wj=j;b.mv=0});
   R.b=R.b.filter(b=>!b.inWs);
   w.mov=[];load.forEach(b=>{b.w0=[b.wx,b.wz];b.w1=wSlot(0,b.wj);w.mov.push(b)});
   w.rows.forEach((row,r)=>{if(row)for(const b of row){b.w0=[b.wx,b.wz];b.w1=wSlot(r+1,b.wj);w.mov.push(b)}});
   w.load=load;w.ph='idx';w.t=0}}
 // discharge table: the row that came out closes in toward the middle (the exit lane), innermost first; one at a time
 // goes out the door onto the belt to the filler, when the belt there has room
 if(w.out.length){const v=W_OUT*sp*dt,ex=w.out.find(b=>b.wex);
  if(ex){ex.wx=Math.min(L,ex.wx+v);
   if(ex.wx>=L-1e-4){const sOut=wOut();let ah=null;for(const q of R.b)if(q.s>=sOut-.5&&(!ah||q.s<ah.s))ah=q;
    if(!ah||ah.s-sOut>=TP){w.out.splice(w.out.indexOf(ex),1);for(const k of['wex','inWs','wx','wz','wj','w0','w1'])delete ex[k];ex.s=sOut;ex.mv=0;ex.tr=w.tr;R.b.push(ex)}}}
  const sides=[w.out.filter(b=>!b.wex&&b.wz<0).sort((a,b)=>b.wz-a.wz),w.out.filter(b=>!b.wex&&b.wz>=0).sort((a,b)=>a.wz-b.wz)];
  // which side goes next: the one whose innermost bottle is nearer the middle
  const nx=!sides[0].length?1:!sides[1].length?0:Math.abs(sides[0][0].wz)<=Math.abs(sides[1][0].wz)?0:1;
  sides.forEach((sd,k)=>{let lim=ex||k!==nx?W_ZP:0;for(const b of sd){const a=Math.abs(b.wz),na=Math.max(lim,a-v);b.wz=(k?1:-1)*na;lim=na+W_ZP}});
  if(!ex&&sides[nx].length&&Math.abs(sides[nx][0].wz)<.003){sides[nx][0].wz=0;sides[nx][0].wex=1}}}

// ---------- watcher eyes and write-ups (Justin, Dec 2026) ----------
// Four eyeballs hang from the ceiling, one over each side of the line loop (plant.js buildWatchers). Most of the time
// they're shut. Now and then (EYE_GAP) one opens for EYE_LIVE seconds, blinks now and then, and its pupil follows the
// lead (render.js). Only one is ever open. While it's open, it writes you up if it sees, on its side of the loop:
// - you hopping the belt (a Space vault over it, or standing / jumping on it): the stairs are the legit way across
// - a machine that has sat down / out of calibration longer than FAULT_LIMIT
// - a bin over 100% (overflowing onto the floor)
// A bin over 100% longer than BIN_LIMIT is a write-up whether an eye sees it or not, and so is ending the shift under
// quota (main.js endShift). WU_FIRE write-ups in a shift and you're fired: the shift ends on the "You're fired" screen.
const rr=a=>a[0]+Math.random()*(a[1]-a[0]);
// what the supervisor says for write-up 1, 2 and 3 (the 3rd is the firing: a pause, then a big slow "You're fired!")
const WU_LINES=["Hey, you're slipping. Time to pick it up.","This is your last warning. Don't make me tell you again.","You're fired!"];
const binPct=k=>Math.round(k==='sniff'?R.sbin/SBIN*100:k==='rbin'?R.rbin/RBIN*100:R.scrap); // fill of the sniffer reject bin / decapper cap bins, %
// No write-up at all in creator mode or during the first-shift tutorial, or within WU_CD real seconds of the last one
// (wuLast: performance.now() of the last write-up; real time, so the line speed and close-ups don't change it).
let wuLast=-1e9;
// Also none while you're on a smoke break (R.smk, crew.js): leaving the line for it is allowed.
const wuBlocked=()=>creator||(typeof FK!=='undefined'&&FK.on)||(typeof TUT!=='undefined'&&TUT.on)||(R&&R.smk)||performance.now()-wuLast<WU_CD*1000;
// returns true if the write-up landed (false: blocked, e.g. inside the cool-down)
function writeUp(why,quiet){if(!R||R.fired||wuBlocked())return false;wuLast=performance.now();R.wu.push(why);const n=R.wu.length;
 say(`📝 WRITE-UP ${n}/${WU_FIRE}: ${why}`);
 // the supervisor says it out loud (radio.js wuVoice: browser text-to-speech), and the notice shows the line too
 const line=WU_LINES[Math.min(n,WU_FIRE)-1]||WU_LINES[WU_LINES.length-1];R.wuLine=line;
 if(typeof wuVoice==='function')wuVoice(line,n>=WU_FIRE);
 if(!quiet){R.wuNote={txt:why,line,n,t:5.5};if(typeof wuSound==='function')wuSound()}
 if(n>=WU_FIRE)R.fired=1;return true}
// Justin (Dec 18 2026): just ONE eye now, hung high over the washer, and it sees the whole line. Its timing is random:
// the gap before it opens is anywhere from 0 (back to back) to EYE_GAP[1] seconds, short gaps more often than long ones
// (eyeGap), and it stays open EYE_LIVE (30-60 s).
const eyeOf=(x,z)=>watchers.length?0:-1;
const eyeGap=()=>EYE_GAP[0]+(EYE_GAP[1]-EYE_GAP[0])*Math.random()**2;
const eyeBlink=()=>R.eye.bl<0&&R.eye.bl>-.18; // mid-blink: it doesn't see a thing
const eyeSees=(x,z)=>R.eye.k>=0&&R.eye.o>.6&&!eyeBlink()&&eyeOf(x,z)===R.eye.k;
function watchSim(dt){const e=R.eye;e.t-=dt;
 if(e.k>=watchers.length)e.k=-1;
 if(e.k<0){e.o=Math.max(0,e.o-dt*2.5);
  if(e.t<=0&&watchers.length&&e.o<=0){e.k=0;e.t=rr(EYE_LIVE);e.bl=1.5+Math.random()*3;say(`👁 The watcher over the ${watchers[0].name} opened its eye.`)}}
 else{e.o=Math.min(1,e.o+dt*2.5);e.bl-=dt;if(e.bl<-.18)e.bl=2+Math.random()*4;
  if(e.t<=0){say(`The watcher over the ${watchers[e.k].name} closed its eye.`);e.k=-1;e.t=eyeGap()}}
 R.hopCd=Math.max(0,R.hopCd-dt);
 if(R.wuNote){R.wuNote.t-=dt;if(R.wuNote.t<=0)R.wuNote=null}
 // hopping the belt where the live eye can see you
 if(!P.climb&&!P.sj&&(P.vault||(P.y>.5&&onBelt(P.x,P.z)&&!onStairs(P.x,P.z)))&&!R.hopCd&&eyeSees(P.x,P.z)){R.hopCd=4;writeUp('Caught hopping the belt. Use the crossover stairs.')}
 // machines sitting in a fault (the clock stops while you're in that machine's close-up, or while the sniffer purges)
 // (on a smoke break the clocks stop: the coworker has the line, crew.js)
 R.st.forEach((st,i)=>{if(st.state==='ok'){st.down=0;st.wu=0;return}
  if(!(MG.on&&MG.i===i)&&!(st.purge>0)&&!R.smk)st.down+=dt;
  const o=stObj[i];if(!st.wu&&st.down>FAULT_LIMIT&&o&&eyeSees(o.cx,o.cz)){st.wu=1;writeUp(`${nm(i)} sat ${st.state==='drift'?'out of calibration':'down'} for ${Math.round(st.down)} s with nobody on it.`)}});
 // bins over 100%
 for(const k of['decap','sniff','rbin']){const ov=R.ov[k],o=k==='rbin'?(rbinAt&&{cx:rbinAt.x,cz:rbinAt.z}):stObj[IX[k]],pct=binPct(k),name=k==='decap'?'Decapper scrap-cap bins':k==='rbin'?'Reject bucket':'Sniffer reject bin';
  if(pct<=100){ov.t=0;ov.wu=0;continue}
  if(!R.smk)ov.t+=dt;if(ov.wu)continue;
  if(o&&eyeSees(o.cx,o.cz)){ov.wu=1;writeUp(`${name} overflowing onto the floor (${pct}%).`)}
  else if(ov.t>BIN_LIMIT){ov.wu=1;writeUp(`${name} left overflowing for over ${BIN_LIMIT} s.`)}}
 // reject jugs spilled on the floor (Justin, Dec 18 2026): the live eye sees them = a write-up, once for the jugs lying
 // there now (picking them all up resets it). Inside the 30 s write-up cool-down nothing lands; if the jugs are still
 // there and the eye still sees them once it's over, that's the write-up.
 if(R.spill.length&&!R.spillWu){const q=R.spill.find(q=>q.t>=1);
  if(q&&eyeSees(q.x,q.z)&&writeUp(`${R.spill.length} reject jug${R.spill.length>1?'s':''} lying on the floor by the reject lane.`))R.spillWu=1}
}

function sim(dt){
 R.t+=dt;R.pep=Math.max(0,R.pep-dt);
 watchSim(dt);
 const sp=SPEEDS[spd],v=85*sp*(1+.08*S.upg.belt)*(.75+R.morale/400);
 // sniffer purge timer
 R.st.forEach((st,i)=>{if(st.purge>0){st.purge-=dt;if(st.purge<=0){st.purge=0;st.state='ok';R.fixed++;say(`${nm(i)} purged and back in calibration.`)}}});
 // overtime starts at 2 AM
 if(!R.ot&&inOT()){R.ot=true;say('Overtime. The crew is tired and machines act up more often.')}
 // random breakdowns: at most one per cool-down, so they don't stack back to back
 // the cool-down only counts while every machine is running, so the next breakdown never lands right after a fix
 if(!R.st.some(s=>s.state!=='ok'))R.calm=Math.max(0,R.calm-dt);
 if(R.calm<=0)for(let i=0;i<ST.length;i++){const s=ST[i];if(!s.fault||R.st[i].state!=='ok')continue;
  const p=(s.robot?.003:.006)*sp*sp*(R.morale<40?1.7:1)*(1-.15*S.upg.pm)*shiftRamp()*(inOT()?1.4:1)*(s.k==='vis'?.7:1)*(s.k==='sniff'?.5:1)*luck(); // sniffer drift: half as often (Justin, cleanup batch); luck: after a smoke break
  if(Math.random()<p*dt){fault(i);R.calm=calmFor();break}}
 // Dirty bottles: only the one queued by the visual window's breakdown roll above (so the window trips about as often
 // as the other machines, Justin), plus a few in a nasty return batch.
 // Bottles come onto the line from the unload robot's drop zone (Justin, Dec 2026): two separate lane belts of 4 with
 // a solid divider. The arm sets 8 down (lane 1 in line with the exit belt, lane 2 beside it). Lane 1 pushes its 4 out
 // together as one unit; as soon as its last bottle has passed the front of lane 2, lane 2 pushes its 4 out right
 // behind, angling into the exit belt over its merge piece (ML), so the 8 leave as one tight line (a train, b.tr).
 // A lane only moves while the bottle ahead on the line leaves room. The arm (render.js robotCycle) sets the next 8
 // down only once both lanes are empty.
 if(!stopped(0)&&(R.drop[0].length||R.drop[1].length)){R.spawn+=dt;if(R.spawn>=0){
  const L=R.drop[0].length?0:1,ln=R.drop[L],end=L?S0+ML:S0;
  let rear=null;for(const b of R.b)if(!rear||b.s<rear.s)rear=b;
  const step=Math.min(v*UPF*dt,rear?rear.s-(rear.tr===R.dropTr?TP:GAP)-ln[0]:Infinity);
  if(step>0){for(let q=0;q<ln.length;q++)ln[q]+=step;
   while(ln.length&&ln[0]>=end){const s=ln.shift();R.unloaded++;const m=R.batch>0?3:1;if(R.batch>0)R.batch--;
    const lk=luck();let dirty=m>1&&Math.random()<.03*lk;if(R.dirtyNext){dirty=true;R.dirtyNext=0}
    R.b.push({s,tr:R.dropTr,old:Math.random()<.85,bad:Math.random()<.06*m*PACE_K*lk,leak:Math.random()<.004*m*PACE_K*lk,dirty})}}}}
 // spilled reject jugs fly off the end of the lane (t 0..1, render.js draws the arc), then lie on the floor
 for(const q of R.spill)if(q.t<1)q.t=Math.min(1,q.t+dt/.8);
 R.luck=Math.max(0,R.luck-dt);
 // bottles capped in the reject lane merge back onto the line right after the reject station, one at a time when there's room
 // (off: it slides sideways off the lane head onto the belt, render.js)
 if(R.back.length){const s0=pp[IX.rej]+1;if(!R.b.some(b=>Math.abs(b.s-s0)<GAP)){const x=R.back.shift();R.b.push({s:s0,full:1,cap:1,insp:1,dc:1,d:x.d,off:.45})}}
 // bottles in the reject lane roll down it (gravity rollers) to their spot against the stopper / the bottle ahead
 R.lane.forEach((x,k)=>{const tg=laneSpot(k);if(x.v===undefined)x.v=tg;x.v=Math.min(tg,x.v+1.8*dt)});
 // the lane's photo eye (one bottle length in from the stopper): a bottle standing in its beam stops the filler
 {const st=R.st[IX.rej];if(st.state==='ok'&&laneEye()){st.state='trip';say('Reject lane backed up to its photo eye. Filler stopped: cap those bottles and push them back.')}}
 // Load robot pick zone (Justin): the line splits into two lanes of 4 just before the load robot (lane 2 angles off
 // over its split piece, ML). Once all 8 are in place that section stops (bottles queue on the belt at PE) until the
 // arm picks them up (it waits until both lanes hold exactly 4, all at their spots), then the infeed restarts.
 // A bottle counts as racked (made / defect) when it goes into the pick zone.
 const last=ST.length-1,PE=Ltot-S0-ML,pfull=R.pick.length>=8||R.pickWait||stopped(last);
 for(const p of R.pick)p.u=Math.min(p.e,p.u+v*DNF*dt);
 const bs=R.b.sort((x,y)=>y.s-x.s);let front=Infinity,ftr=0;
 const ps=pp[IX.sniff],sampling=R.st[IX.sniff].purge<=0&&!stopped(IX.sniff);
 const DI=IX.decap,pd=pp[DI],dF=pd+DCP,dHalt=stopped(DI),SM=[IX.leak,IX.fill];
 const fIn=pp[IX.fill]-SLOT.HL*20,fOut=pp[IX.fill]+SLOT.HL*20,beltF=s=>s<fIn?UPF:s>=fOut-.5?DNF:1; // belt speed by where a bottle is
 const aS=accS(),wS=wStop();
 for(const b of bs){
  let gp=b.tr&&b.tr===ftr||b.s>=aS?TP:GAP; // bottles of one train ride close together; past the leak tester queued bottles close right up
  // in the decapper they close up one claw apart (DCP) under the 3 claws. This starts as soon as the bottle ahead is in
  // the stop zone, so a follower never gets closer than DCP (it can't back up to its stop afterwards).
  if(!b.dc&&front<=dF+.01&&front>=pd-DCP-.01)gp=DCP;
  let t=Math.min(b.s+v*beltF(b.s)*dt,front-gp);
  if(b.hold)t=b.s; // held at the visual window until the inspection is done
  // sniffer (Justin): a photo eye sees the jug in position, the belt stops, the head drops onto the neck, samples and
  // lifts, then the jug moves on (the ones behind queue up). During a purge the head stays up and jugs ride through.
  if(b.dw>0){b.dw-=dt*sp*UPF;t=b.s}else if(sampling&&b.s<ps&&t>=ps){t=ps;b.dw=SNIFF_DW}
  // sniffer kicker: a jug that failed the smell test stops at the kicker and is pushed sideways into the reject bin
  // (b.ko 0..1 = how far through the kick; render.js draws it sliding off and dropping in). A full bin no longer stops
  // anything: past SBIN the jugs land on the floor beside it (overflow, write-ups).
  if(b.sk){const pk=ps+SKO;if(b.s<=pk&&t>=pk){t=pk;if(!(b.ko>0))b.ko=1e-6}
   if(b.ko>0){t=b.s;b.ko+=dt*sp*UPF/SKICK;
    if(b.ko>=1){b.gone=1;R.sbin++;R.rej++;if(R.sbin===SBIN+1)say('Sniffer reject bin is overflowing onto the floor! Empty it before somebody notices.')}}}
  // decapper (Justin, Dec 2026): the stop holds every bottle the claws haven't done yet at the front stop (the next two
  // close up behind it at the other two stops); decapSim lets the 3 go (b.dc) once their caps are off. While the
  // decapper is down nothing inside it moves.
  if(!b.dc&&b.s<=dF+.01&&t>dF)t=dF;
  if(b.s<=wS+.01&&t>wS)t=wS; // the washer's infeed: bottles queue here until the pusher takes a row of 12 (washSim)
  if(dHalt&&b.s>=pd-DCP-.5&&b.s<=dF+2*DCP)t=b.s;
  for(let i=1;i<ST.length;i++){if(i===DI||SM.includes(i))continue;const p=pp[i];if(stopped(i)&&b.s<=p-1&&t>p-1)t=p-1} // the last station (load robot) sits at pp[last]=Ltot
  // the leak tester and the filler: a bottle at the infeed door leaves the line onto the machine's infeed belt when
  // there's room (slotTake); otherwise it waits at the door. slotSim runs it through and back out the outfeed door.
  for(const mi of SM){const sin=pp[mi]-SLOT.HL*20;if(b.s<sin&&t>=sin){if(slotTake(mi,b,(t-sin)/20))break;t=sin-.01}}
  if(b.inM!==undefined){b.mv=0;continue}
  if(b.off>0)b.off=Math.max(0,b.off-1.6*dt*sp);
  if((pfull||R.pick.length>=8)&&t>PE-.01)t=PE-.01;
  if(t<b.s)t=b.s;
  for(let i=1;i<ST.length&&!b.gone;i++)if(b.s<pp[i]&&t>=pp[i])process(i,b);
  if(!b.gone&&t>=PE&&!pfull&&R.pick.length<8){b.gone=1;const k=R.pick.length;
   R.pick.push({u:-(S0+ML),e:ZONE[3-k%4],l:k<4?0:1}); // lane 1 fills first, each bottle rolls to the far free spot
   R.loaded++;if(b.d){R.def++;R.defBy[b.d]=(R.defBy[b.d]||0)+1;if(R.def===1||R.defBy[b.d]===1)say(`Defect racked: ${DEFWHY[b.d]||b.d}.`)}else R.made++;R.recent.push(!!b.d);if(R.recent.length>15)R.recent.shift()}
  b.mv=t-b.s;b.s=t;if(b.gone)continue;front=b.s;ftr=b.tr; // mv: how far it moved this step (a stalled bottle stops its belt section, parts.js)
 }
 // the robot arms, the rack conveyor and the forklifts (render.js / scene.js) run here, so they keep going while you're
 // in a close-up
 R.b=R.b.filter(b=>!b.gone&&b.inM===undefined&&!b.inWs);
 decapSim(dt,sp*UPF);washSim(dt,sp);SM.forEach(mi=>{const f=mi===IX.fill?1:UPF;slotSim(mi,dt,v*f/20,sp*f)});
 updateRacks(dt);updateForklifts(dt);
 stObj.forEach((o,i)=>{if(o.arm&&!stopped(i))robotCycle(o.arm,dt*sp)}); // ARM_T (7.3 s a cycle at 1x) is the robots' own pace
 R.morale=Math.max(0,Math.min(100,R.morale-(sp-1)*1.4*(1-.2*S.upg.coffee)*dt+(sp===1?.12*dt:0)));
 if(R.rush){R.rush.left-=dt;const got=R.made-R.rush.start;
  if(got>=R.rush.need){const bo=20+S.shift*5;R.bonus+=bo;say(`Rush order done! +$${bo} bonus.`);R.rush=null}
  else if(R.rush.left<=0){R.morale=Math.max(0,R.morale-10);say('Missed the rush order. Morale −10.');R.rush=null}}
 if(!tutCalm()&&Math.random()<.007*dt*(1.1+HARD_UP*shiftN())){const k=rnd(['rush','batch','inspect']);if(k!=='rush'||!R.rush){chaos(k);R.events--}}
 if(R.fired||R.t>=LEN)endShift(); // the 3rd write-up ends the shift right away (fired)
}
