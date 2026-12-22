// Shift Lead 1/7: helpers, station list (ST), shop, chaos list, line speeds, career save (shiftlead.v2)
const $=id=>document.getElementById(id);
if(!window.THREE){$('load').textContent='The 3D engine did not load. Check your connection and reload.';throw new Error('no three')}
const T=THREE;
const LEN=270,GAP=24,SW=5.2,SD=3.4;
// ---------- easy-to-tune settings (Justin) ----------
// QUOTA: good bottles to rack on shift 1 (shown on the HUD). QUOTA_UP: how many more each later shift (0 = the same every shift).
// Ending a shift under quota is an automatic write-up.
// Line timing batch (Dec 18 2026): the line runs about 2.7 times as fast as before (~320 racked a shift with no
// breakdowns, was ~120), so the quota went up the same way (was 70 / +15).
// Harder shifts batch (Justin, Dec 19 2026): the quota climbs QUOTA_UP a shift but never past QUOTA_MAX = 85% of what
// the line racks in a shift with no breakdowns (LINE_MAX, measured ~320): "85% for the hardest level is realistic".
// (See the update below for where the cap is now.) HARD_UP: how much harder each shift gets (breakdowns, chaos events,
// chemical / cap use), up to HARD_MAX shifts' worth.
// Update (Justin, same day): he racked 334 on shift 4, so a 272 cap was too low. LINE_MAX is the line at 1x; running it
// faster (line speed 1.3x / 1.6x, Panels) makes more, so the cap is now 85% of the line at its top speed (~435, reached
// on shift 12): later shifts need the line run faster, which also makes breakdowns come quicker (sim: sp*sp).
const QUOTA=185,QUOTA_UP=22,LINE_MAX=320,LINE_TOP=1.6,QUOTA_MAX=Math.round(LINE_MAX*LINE_TOP*.85),HARD_UP=.25,HARD_MAX=8;
// Write-ups: WU_FIRE in one shift and you're fired. FAULT_LIMIT: seconds a machine may sit down / out of calibration before
// a live watcher eye writes you up for it. BIN_LIMIT: seconds a bin (decapper cap bins, sniffer reject bin) may sit over 100%
// before that's a write-up on its own (a live eye that sees it overflowing writes you up straight away).
const WU_FIRE=3,FAULT_LIMIT=45,BIN_LIMIT=30;
// WU_CD: after any write-up, no other write-up can land for this many real-time seconds, whatever happens (Justin, Dec 18 2026).
// Whatever would have been a write-up in that time is simply dropped (it doesn't wait and land later).
const WU_CD=30;
// Watcher eye (one, over the washer): the gap before it opens is random between EYE_GAP's two numbers (seconds; short
// gaps come more often than long ones, 0 = back to back), then it stays open EYE_LIVE seconds (random between the two).
const EYE_GAP=[0,100],EYE_LIVE=[30,60];
// Smoke break (B key, crew.js; Justin, Dec 18 2026). SMOKE_T: real seconds the lead smokes outside (B again heads back
// sooner). SMOKE_CD: seconds after you're back before the next break (LEN/12 = one in-game hour). After a break the line
// is luckier for LUCK_T real seconds: random breakdowns, bad / leaking / dirty returns and capper misses are all
// multiplied by LUCK_K (.6 = 40% fewer).
const SMOKE_T=14,SMOKE_CD=LEN/12,LUCK_T=45,LUCK_K=.6;
// Hired helper (shop upgrade; what they do and when: crew.js HELP_BIN, HELP_CAPS). HELP_V: walking speed, m/s.
const HELP_V=3.4;
const ST=[
 // two robots on the rack conveyor (rackPath in layout.js): UNLOAD takes empty returns out of the racks (start of the line),
 // LOAD puts full bottles back into the racks (end of the line, last entry). Each head grabs 8 bottles (4x2). Mini-game: mg-robot.js
 {k:'unload',n:'Unload robot',short:'Unload',col:'#ff8a3d',fault:'trip',h:1.3,robot:1,say:'Unload robot missed a grab. Line stopped: go fix the head.'},
 {k:'decap',n:'Decapper',col:'#4aa8ff',fault:'trip',h:2.6,say:'Decapper claw missed some caps. Line stopped: go pull them.'},
 {k:'sniff',n:'Sniffer',col:'#b07cff',fault:'drift',taps:4,h:2.4,say:'Sniffer drifted out of cal. Bad bottles slipping by.'},
 {k:'leak',n:'Leak test',col:'#4aa8ff',fault:'trip',h:2.6,say:'Leak tester jammed feeding the 12 slots. Line stopped: go clear it.'},
 // 'trip' = stops the line until you do that machine's mini-game (MINI[k], mg-*.js). The visual window also trips on a bad bottle.
 {k:'vis',n:'Visual',col:'#ffc21a',fault:'trip',h:3.2,say:'Visual window tripped. Line stopped: go check the bottles.'},
 // The washer is ONE long machine. These four entries are its sections, in order (wash:1 marks them). It never breaks down (Justin): the job there is dosing the two chemical tanks.
 {k:'pre',n:'Pre-wash',short:'Pre',band:'#8fd8e4',wash:1,col:'#29c4d6',h:3.4},
 {k:'chem',n:'Chemical wash',short:'Chem',band:'#1f6fd1',wash:1,col:'#29c4d6',h:3.4},
 {k:'rinse',n:'Chemical rinse',short:'Rinse',band:'#2aa6b8',wash:1,col:'#29c4d6',h:3.4},
 {k:'ozone',n:'Ozone rinse',short:'Ozone',band:'#9b7cff',wash:1,col:'#29c4d6',h:3.4},
 {k:'fill',n:'Filler',col:'#3ddc84',fault:'trip',h:3.0,say:'Filler jammed in the 12 slots. Line stopped: go clear it.'},
 // the capper never stops on its own: it misses a cap now and then (and every cap when the hopper is empty).
 // Uncapped bottles get kicked onto the reject lane right after it (mg-reject.js).
 {k:'cap',n:'Capper',col:'#3ddc84',h:2.8},
 // reject station: kicks uncapped bottles onto a small side lane. A full lane stops the line.
 {k:'rej',n:'Reject lane',short:'Reject',col:'#e0604a',h:1.4},
 {k:'load',n:'Load robot',short:'Load',col:'#ff8a3d',fault:'trip',h:1.3,robot:1,say:'Load robot missed a grab. Line stopped: go fix the head.'}
];
const IX=Object.fromEntries(ST.map((s,i)=>[s.k,i]));
const WASH=ST.map((s,i)=>s.wash?i:-1).filter(i=>i>=0); // washer section indexes, in flow order
const nm=i=>ST[i].wash?`Washer (${ST[i].n.toLowerCase()})`:ST[i].n; // full name for prompts and the radio
const SHOP=[
 {k:'pm',t:'Preventive maintenance',d:'Machines fault less often',max:4},
 {k:'belt',t:'Faster conveyor',d:'+8% line speed',max:4},
 {k:'tank',t:'Bigger chemical tank',d:'Chemical lasts longer',max:3},
 {k:'feeder',t:'Cap auto-feeder',d:'Caps last longer',max:3},
 {k:'boots',t:'Good work boots',d:'Walk 10% faster',max:3},
 {k:'coffee',t:'Real coffee',d:'Morale drains slower',max:3},
 // c: base price (default 120); the price is c × the next level
 {k:'hopper',t:'Bigger cap hopper',d:'One fill lasts the whole shift (was about half)',max:1,c:350},
 {k:'helper',t:'Hire a helper',d:'A second worker empties the bins, picks up spilled jugs, refills the cap hopper and brings in new cap pallets',max:1,c:1500}
];
const upgCost=u=>(u.c||120)*(S.upg[u.k]+1);
const CHAOS=[
 {k:'break',t:'Break a machine',c:'bad'},{k:'rush',t:'Rush order',c:'bad'},
 {k:'batch',t:'Nasty return batch',c:'bad'},
 {k:'inspect',t:'Surprise inspection',c:'bad'},{k:'pizza',t:'Free pizza',c:'good'},{k:'motor',t:'Fry a conveyor motor',c:'bad'}
];
const SPEEDS=[1,1.3,1.6];
const SAVE='shiftlead.v2',LSAVE='shiftlead.layout';
const fresh=()=>({shift:1,cash:0,upg:{pm:0,belt:0,tank:0,feeder:0,boots:0,coffee:0,hopper:0,helper:0}});
// a saved career (or save slot) with anything broken in it put right: whole shift from 1, cash and upgrade levels real numbers
const cleanS=v=>{const f=fresh(),n=(x,lo,hi)=>Math.max(lo,Math.min(hi,Math.floor(Number.isFinite(+x)?+x:lo))),s=Object.assign(f,v,{upg:Object.assign(fresh().upg,v.upg)});
 s.shift=n(s.shift,1,9999);s.cash=n(s.cash,0,1e12);for(const u of SHOP)s.upg[u.k]=n(s.upg[u.k],0,u.max);return s};
let S=fresh();
try{const s=JSON.parse(localStorage.getItem(SAVE));if(s&&s.upg)S=cleanS(s)}catch(e){}
// Creator mode (Justin's testing switch, hidden: Ctrl+Alt+C toggles it, tutorial.js). Everything runs the same, but no
// write-ups, no firing, and unlimited cash: every upgrade is free in the shop. It's a sandbox on top of the real career:
// while it's on nothing is saved to shiftlead.v2, and turning it off puts the career back the way it was saved.
// Remembered in localStorage under shiftlead.creator ('1' = on).
const CKEY='shiftlead.creator';
let creator=false;try{creator=localStorage.getItem(CKEY)==='1'}catch(e){}
const save=()=>{if(creator)return;try{localStorage.setItem(SAVE,JSON.stringify(S))}catch(e){}};
const loadCareer=()=>{let s=fresh();try{const v=JSON.parse(localStorage.getItem(SAVE));if(v&&v.upg)s=cleanS(v)}catch(e){}return s};
// Settings from the pause menu (Justin, Dec 18 2026; pause.js), saved under shiftlead.settings:
// sens = mouse sensitivity (multiplier, .05-2; shown as 0.00-1.00), gfx = graphics quality ('auto' / 'low' / 'med' / 'high').
// gfx 'auto' is the default (Dec 20 2026, permanent FPS boost; pause.js gfxAutoTick). gv:1 marks settings saved since then: an
// older save's 'high' was just the old default, so it becomes 'auto' once; an older 'low' / 'med' is kept.
// (Music / sound effects volume live in shiftlead.audio, the camera view in shiftlead.view, creator mode in shiftlead.creator.)
// fov = first-person field of view in degrees (vertical, 50-120 since Dec 20 2026, was 50-100; Justin, Dec 19 2026: "eyes feel too close"; third
// person stays 55).
const SETKEY='shiftlead.settings',SET={sens:1,gfx:'auto',fov:70,gv:1};
// the pause menu shows sensitivity on a 0.00-1.00 scale (Justin, Dec 20 2026): 0.50 = the old normal 1x, 1.00 = 2x,
// 0.00 = .05x (very slow, never frozen). SET.sens is still the multiplier itself.
const sensToUI=m=>Math.max(0,Math.min(1,(m-.05)/1.95)),sensFromUI=s=>.05+1.95*s;
try{const v=JSON.parse(localStorage.getItem(SETKEY));if(v){if(Number.isFinite(v.sens))SET.sens=Math.max(.05,Math.min(2,v.sens));if(Number.isFinite(v.fov))SET.fov=Math.max(50,Math.min(120,v.fov));if(['auto','low','med','high'].includes(v.gfx))SET.gfx=v.gfx==='high'&&!v.gv?'auto':v.gfx}}catch(e){}
const setSave=()=>{try{localStorage.setItem(SETKEY,JSON.stringify(SET))}catch(e){}};
const rnd=a=>a[Math.floor(Math.random()*a.length)];
