// Shift Lead: the pause menu (Justin, Dec 18 2026). Loads after crew.js, before main.js.
// Esc pauses the game and opens the menu: Resume, Settings, New Game. Everything opens and switches instantly (no
// fades). While it's open the shift is frozen: main.js skips sim / crew / mini-game / walking / the tutorial; the
// picture still draws and the music keeps playing (so you can hear the volume sliders).
// - With the mouse grabbed, Chrome eats the Esc key itself and just lets go of the mouse. So losing the mouse grab
//   without the game asking for it (Esc, or alt-tabbing away) opens the menu too. Every place the game frees the mouse
//   on purpose goes through document.exitPointerLock, which is wrapped below to mark it as ours.
// - Esc does NOT open the menu inside a machine close-up (there Esc leaves the close-up, minigame.js). With the Panels drawer open, Esc closes the drawer.
// - Esc in the menu: back from Settings / the New Game check, or resume from the main page.
// - Settings (saved between sessions): music volume and sound effects volume (shiftlead.audio), mouse sensitivity and
//   graphics quality (shiftlead.settings, SET in config.js), first / third person (shiftlead.view), creator mode
//   (shiftlead.creator).
// - Graphics quality: High = full resolution (up to 2x on high-DPI screens), 4096 shadows, bloom. Medium = up to
//   1.25x, 2048 shadows, bloom. Low = 0.8x resolution, 1024 shadows, no bloom (gfxApply).
// - Auto (the default, Dec 20 2026: Justin's laptop got ~20 FPS on High): starts at the level it settled on last time
//   (shiftlead.gfxauto), or High (Medium on built-in / software graphics, GPU_IGP in scene.js). In real play (not the
//   start screen, opening scene, pause menu or a close-up) it waits GA_WARM s, averages GA_WIN s, and steps down
//   High -> Medium -> Low while that's under GA_MIN FPS, then stops measuring for this page load. It never steps up,
//   except once from a remembered Low when the frame rate is very high (GA_UP). gfxLvl() = the level in use.
// - New Game (after an "are you sure?"): wipes the career save (shiftlead.v2) and the tutorial flag (shiftlead.tut)
//   and clocks straight in to shift 1 with the tutorial. The layout and the settings are kept.
const PAUSE={on:false,page:'main',self:false,openT:0};
{const ex=document.exitPointerLock.bind(document);document.exitPointerLock=()=>{if(document.pointerLockElement)PAUSE.self=true;return ex()}}
{const d=document.createElement('div');d.className='pause';d.id='pause';d.hidden=true;d.setAttribute('role','dialog');d.setAttribute('aria-modal','true');d.setAttribute('aria-label','Paused');
 d.innerHTML='<div class="pcard" id="pcard"></div>';$('stage').appendChild(d)}

// ---------- graphics quality ----------
const GAKEY='shiftlead.gfxauto',GA_WARM=1.5,GA_WIN=3,GA_MIN=45,GA_UP=110,GA_LV=['low','med','high'];
const GA={lvl:GPU_IGP?'med':'high',warm:0,n:0,t:0,done:false,up:false};
try{const v=localStorage.getItem(GAKEY);if(GA_LV.includes(v))GA.lvl=v}catch(e){}
const gfxLvl=()=>SET.gfx==='auto'?GA.lvl:SET.gfx;
const gfxName=q=>q==='high'?'High':q==='med'?'Medium':'Low';
const gfxLabel=()=>SET.gfx==='auto'?`Auto (${gfxName(GA.lvl)})`:gfxName(SET.gfx);
function gfxAutoSet(q){GA.lvl=q;try{localStorage.setItem(GAKEY,q)}catch(e){}gfxApply();if(PAUSE.on)pauseDraw()}
// called every frame from main.js; ok = real play is on screen
function gfxAutoTick(ms,ok){if(SET.gfx!=='auto'||GA.done)return;
 if(!ok||document.hidden){GA.warm=GA.n=GA.t=0;return}
 if(GA.warm<GA_WARM*1000){GA.warm+=ms;return} // let a fresh start / a quality change settle first
 GA.n++;GA.t+=Math.min(ms,250);if(GA.t<GA_WIN*1000)return;
 const f=GA.n*1000/GA.t;GA.warm=GA.n=GA.t=0;
 if(f<GA_MIN&&GA.lvl!=='low'){gfxAutoSet(GA.lvl==='high'?'med':'low');return}
 if(f>=GA_UP&&GA.lvl==='low'&&!GA.up){GA.up=true;gfxAutoSet('med');return}
 GA.done=true;try{localStorage.setItem(GAKEY,GA.lvl)}catch(e){}}
// one-time hint when the browser draws without the graphics card (software: SwiftShader etc.); shiftlead.gpuhint = shown
const GHKEY='shiftlead.gpuhint';let ghDone=!GPU_SOFT;
function gpuHint(){if(ghDone||!BOOT.done||TITLE.on||INTRO.on)return; // after clock-in only: on the start screen it covered the card's bottom
 if(!GPU_SOFT&&!GPU_IGP){ghDone=true;return} // on the graphics card already: nothing to say
ghDone=true;
 try{if(localStorage.getItem(GHKEY))return;localStorage.setItem(GHKEY,'1')}catch(e){}
 const d=document.createElement('div');d.id='gpuHint';d.setAttribute('role','alert');
 d.style.cssText='position:fixed;left:50%;bottom:16px;transform:translateX(-50%);z-index:60;max-width:min(720px,92vw);background:#111d;border:2px solid #ffd21f;border-radius:12px;padding:12px 18px;color:#fff;font:600 17px/1.35 sans-serif;box-shadow:0 8px 24px #000a;cursor:pointer';
 // the steps depend on the browser (Justin, Dec 20 2026: players may be on Edge, Firefox, Opera, Brave..., not only Chrome)
 const ua=navigator.userAgent,br=/Edg\//.test(ua)?'Edge':/Firefox\//.test(ua)?'Firefox':/OPR\//.test(ua)?'Opera':navigator.brave?'Brave':/Chrome\//.test(ua)?'Chrome':/Safari\//.test(ua)?'Safari':'Your Browser';
 const how=br==='Firefox'?'in Firefox Settings → General → Performance, untick "Use Recommended Performance Settings" and tick "Use Hardware Acceleration When Available"'
  :br==='Edge'?'in <code>edge://settings/system</code> turn on "Use Graphics Acceleration When Available"'
  :br==='Opera'?'in <code>opera://settings</code> → System turn on "Use Graphics Acceleration When Available"'
  :br==='Brave'?'in <code>brave://settings/system</code> turn on "Use Graphics Acceleration When Available"'
  :br==='Chrome'?'in <code>chrome://settings/system</code> turn on "Use Graphics Acceleration When Available"'
  :'turn on hardware / graphics acceleration in its settings';
 const win=/Windows/.test(ua)?`Windows Settings → System → Display → Graphics → ${br==='Your Browser'?'your browser':br} → High Performance, and `:'';
 // built-in Intel / AMD graphics (Justin, Dec 20 2026: his RTX 4050 laptop ran the game on the motherboard's graphics).
 // A web page can't pick the card itself (powerPreference is only a request), so tell them how to make the browser use it.
 const brn=br==='Your Browser'?'your browser':br;
 if(!GPU_SOFT)d.innerHTML=`<b style="color:#ffd21f">${br} Is Using Built-In Graphics (${GPU_N})</b>, not your graphics card, so the game will run slow.<br>If this computer has an NVIDIA or AMD card: ${/Windows/.test(ua)?`Windows Settings → System → Display → Graphics → ${brn} → Options → High Performance (pick the NVIDIA / AMD card). Or NVIDIA Control Panel → Manage 3D Settings → Program Settings → ${brn} → High-Performance NVIDIA Processor. `:''}Plug the laptop in, then quit ${brn} fully (also from the tray by the clock) and open it again. Still not? Laptops with a GPU switch: set it to the NVIDIA / discrete GPU only (NVIDIA Control Panel → Manage Display Mode, or the maker's app). Press F in game to check which card it's on. (Click to close.)`;
 else d.innerHTML=`<b style="color:#ffd21f">${br} Isn't Using Your Graphics Card</b>, so the game will run slow.<br>Fix: ${win}${how}. Then restart ${br==='Your Browser'?'the browser':br}. (Click to close.)`;
 d.onclick=()=>d.remove();document.body.appendChild(d);setTimeout(()=>d.remove(),25000)}
function gfxApply(){const q=gfxLvl(),dpr=window.devicePixelRatio||1;
 ren.setPixelRatio(q==='high'?Math.min(2,dpr):q==='med'?Math.min(1.25,dpr):Math.min(1,dpr)*.8);
 const s=q==='high'?4096:q==='med'?2048:1024;
 if(sun.shadow.mapSize.x!==s){sun.shadow.mapSize.set(s,s);if(sun.shadow.map){sun.shadow.map.dispose();sun.shadow.map=null}sun.shadow.needsUpdate=true}
 FX.skip=q==='low';woodsLow(q==='low');fitW=0;fitH=0} // fit() resizes the canvas and the bloom buffers on the next frame
gfxApply();

// ---------- open / close ----------
function canPause(){return !INTRO.on&&!MG.on&&!editing}
function pauseOpen(){if(PAUSE.on)return;if(typeof rwClose==='function')rwClose(false); // the Q radio wheel shuts without tuning (radio.js)
 PAUSE.on=true;PAUSE.openT=performance.now();PAUSE.page='main';
 for(const k in keys)keys[k]=false; // nobody keeps walking on a held key
 if(document.pointerLockElement)document.exitPointerLock();
 $('pause').hidden=false;pauseDraw()}
// the clock-in card's menu buttons open a page straight away; Back / Esc there go back to the card (PAUSE.from 'intro')
function pausePage(p){pauseOpen();PAUSE.from='intro';PAUSE.page=p;pauseDraw()}
function pauseClose(){if(!PAUSE.on)return;PAUSE.on=false;PAUSE.from='';$('pause').hidden=true;stage.focus();
 if(running&&!MG.on&&$('drawer').hidden&&$('ov').hidden)lockMouse()} // grab the mouse again (if Chrome says it's too soon after Esc, click the floor)

// ---------- controls (Justin, Dec 19 2026: the key list lives here, in sections, instead of on the clock-in card
// and the bottom-right hint line). Also shown on the clock-in card behind a Controls button (main.js intro). ----------
const CONTROLS=[
 ['Moving',[['W A S D','Walk'],['Shift','Sprint (hold)'],['Space','Jump, or vault a belt you sprint at (empty hands)'],['Mouse','Look around (click the floor to grab the mouse)'],['Scroll','Zoom the camera'],['V','First / third person']]],
 ['Working',[['E','Use the machine you stand next to'],['Click','Inspect a machine'],['B','Smoke break: a coworker covers the line'],['Walk','Up the yellow stairs: over the belt (they walk like the floor)'],['Space','On the stairs: jump (off over a rail if you jump high enough)'],['E','Reject bucket: pick up the jugs; at the baler: crush them'],['E','At a stopped conveyor motor (red lamp): fix it']]],
 ['Forklift Driver',[['W / S','Drive forward / reverse'],['A / D','Steer'],['Mouse wheel (or ↑ / ↓)','Forks up / down'],['Mouse','Look a little left / right'],['Left click','Horn'],['Drive in + lift','Forks into a rack, then up: it comes up with them. Lower it over a free spot to set it down'],['E','Or let the truck line itself up: pick up / set down'],['Start card','Pick Line Lead or Forklift Driver before you clock in']]],
 ['In a close-up',[['Click','Fix what\'s wrong'],['Drag / Arrows','Turn the view (robots)'],['Space (hold)','Baler: press, let go in the green'],['1–4 / 5','Conveyor motor: bolts / cover'],['Esc / W A S D','Leave (the machine stays down)']]],
 ['Menus & sound',[['Esc','Pause menu'],['P','Panels (layout, line speed, chat chaos)'],['M','Mute'],['F','Show / hide the FPS counter'],['H','Show / hide the HUD boxes'],['Q (hold)','Radio station wheel: point the mouse (or press 1-4), let go to tune']]],
 ['On a phone / tablet',[['Left thumb','Joystick: walk (push to the edge to sprint)'],['Right side','Drag to look, tap to inspect'],['Buttons','Use (E), Jump, Smoke, View, HUD, Pause; Leave in a close-up']]],
 ['On the floor',[['Red !','A machine is down: walk up, press E'],['Amber !','Needs you soon'],['Watcher eye','Hopping belts, machines left down, overflowing bins or spilled jugs = a write-up'],['Write-ups',`${WU_FIRE} in one shift and you're fired`]]]];
const controlsHTML=()=>`<div class="ctl">${CONTROLS.map(([h,rows])=>`<section><h3>${h}</h3>${rows.map(([k,t])=>`<div class="crow"><kbd>${k}</kbd><span>${t}</span></div>`).join('')}</section>`).join('')}</div>`;
// ---------- save slots (Justin, Dec 19 2026) ----------
// Three save slots in localStorage under shiftlead.slots: [{shift,cash,upg,when} or null, ...]. Saving stores the career
// as it stands (the shift you're on, cash and upgrades; progress inside the current shift isn't kept). Loading a slot
// makes it the career (shiftlead.v2) and clocks in to the start of that shift.
const SLKEY='shiftlead.slots',SLOTS_N=3;
const slotsGet=()=>{try{const a=JSON.parse(localStorage.getItem(SLKEY));if(Array.isArray(a))return a.map(s=>s&&typeof s==='object'&&!Array.isArray(s)?Object.assign(cleanS(s),{when:Number.isFinite(+s.when)?+s.when:0}):null)}catch(e){}return []};
const slotTxt=s=>s?`Shift ${s.shift} · $${(s.cash||0).toLocaleString()}${s.when?` · ${new Date(s.when).toLocaleString([], {month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})}`:''}`:'Empty';
// Creator mode: no saving to a slot (its free upgrades would get into the real career when that slot is loaded). Loading
// still works: a slot only ever holds a real career.
function slotSave(k){if(creator){pauseDraw();return}const a=slotsGet();a[k]={shift:S.shift,cash:S.cash,upg:Object.assign({},S.upg),when:Date.now()};
 try{localStorage.setItem(SLKEY,JSON.stringify(a))}catch(e){}pauseDraw();say(`Game saved to slot ${k+1} (shift ${S.shift}).`)}
function slotLoad(k){const s=slotsGet()[k];if(!s)return;
 if(MG.on)mgClose();if(R&&R.smk)smokeAbort();
 if(TUT.on){TUT.on=false;TUT.el.hidden=true;tutShow(false)}
 S=cleanS(s);delete S.when;
 try{localStorage.setItem(SAVE,JSON.stringify(S))}catch(e){} // straight to storage, like New Game
 PAUSE.on=false;PAUSE.from='';$('pause').hidden=true;stage.focus();
 spd=0;markSpeed(); // a loaded career starts at normal line speed (an ordinary next shift keeps the speed you set)
 running=false;clockIn();say(`Loaded slot ${k+1}: back on shift ${S.shift}.`)}
// ---------- credits (pause menu → Credits). Anything made by someone else that the game uses goes here, with its licence. ----------
const CREDITS=[
 ['Cars in the parking lot (opening scene)','"Generic Passenger Car Pack" by Comrade1280, licensed CC BY 4.0. All ten vehicles from the pack, scaled up; your SUV has its driver\'s door cut out so it opens and a cabin added inside.','sketchfab.com/comrade1280 · creativecommons.org/licenses/by/4.0'],
 ['Worker character and animations','Mixamo','mixamo.com'],
 ['3D engine','three.js','threejs.org'],
 ['Game','Shift Lead, made by Justin']];
// ---------- pages ----------
const segB=(name,opts,cur)=>`<div class="seg" role="group">${opts.map(([v,t])=>`<button type="button" data-${name}="${v}" aria-pressed="${v===cur}">${t}</button>`).join('')}</div>`;
function pauseDraw(){const c=$('pcard'),p=PAUSE.page;c.classList.toggle('wide',p==='controls');
 if(p==='main')c.innerHTML=`<h2>Paused</h2><p>${running?`Shift ${S.shift} · ${clock()}`:'Shift Lead'}</p>
  <button class="go" data-pa="resume">Resume</button>
  <button data-pa="saves">Save / Load Game</button>
  <button data-pa="controls">Controls</button>
  <button data-pa="settings">Settings</button>
  <button data-pa="new">New Game</button>
  <button data-pa="credits">Credits</button>
  <p class="tip">Esc to resume</p>`;
 else if(p==='saves'){const a=slotsGet();c.innerHTML=`<h2>Save / Load</h2>
  <p>You're on shift ${S.shift} with $${S.cash.toLocaleString()}. Loading a save starts you at the beginning of its shift.</p>
  ${creator?'<p style="color:var(--yel);font-weight:700">Saving Is Off In Creator Mode. Loading A Save Still Replaces Your Real Career.</p>':''}
  ${[...Array(SLOTS_N)].map((_,k)=>`<div class="slot"><div><b>Slot ${k+1}</b><span>${slotTxt(a[k])}</span></div>
   <button data-sv="${k}" ${creator?'disabled':''}>Save</button><button data-ld="${k}" ${a[k]?'':'disabled'}>Load</button></div>`).join('')}
  <button class="go" data-pa="back">Back</button>`}
 else if(p==='credits')c.innerHTML=`<h2>Credits</h2><div class="cred">${CREDITS.map(([w,t,l])=>`<p><b>${w}</b><br>${t}${l?`<br><code>${l}</code>`:''}</p>`).join('')}</div><button class="go" data-pa="back">Back</button>`;
 else if(p==='controls')c.innerHTML=`<h2>Controls</h2>${controlsHTML()}<button class="go" data-pa="back">Back</button>`;
 else if(p==='new')c.innerHTML=`<h2>New game?</h2>
  <p>Are you sure? This wipes your saved career (shift ${S.shift}, $${S.cash.toLocaleString()} and your upgrades) and starts shift 1 ${role==='fork'?'over as the Forklift Driver':'with the tutorial again'}. Your layout and settings stay.</p>
  <button class="go warn" data-pa="wipe">Yes, wipe it and start over</button>
  <button data-pa="back">Cancel</button>`;
 else{
  c.innerHTML=`<h2>Settings</h2>
  <div class="prow"><label for="psMus">Music volume</label><input type="range" id="psMus" min="0" max="100" value="${AUD.vol}"><output id="psMusO">${AUD.vol}</output></div>
  <div class="prow"><label for="psSfx">Sound effects</label><input type="range" id="psSfx" min="0" max="100" value="${AUD.sfxVol}"><output id="psSfxO">${AUD.sfxVol}</output></div>
  <div class="prow"><label for="psSens">Mouse sensitivity</label><input type="range" id="psSens" min="0" max="100" step="1" value="${Math.round(sensToUI(SET.sens)*100)}"><output id="psSensO">${sensToUI(SET.sens).toFixed(2)}</output></div>
  <div class="prow"><label for="psFov">First-person view (FOV)</label><input type="range" id="psFov" min="50" max="120" step="1" value="${SET.fov}"><output id="psFovO">${SET.fov}°</output></div>
  <div class="prow two"><span>Graphics quality</span>${segB('gfx',[['auto',SET.gfx==='auto'?gfxLabel():'Auto'],['low','Low'],['med','Medium'],['high','High']],SET.gfx)}</div>
  <div class="prow two"><span>Camera</span>${segB('cam',[['tp','Third person'],['fp','First person']],C.fp?'fp':'tp')}</div>
  <div class="prow two"><span>Creator mode</span>${segB('cre',[['0','Off'],['1','On']],creator?'1':'0')}</div>
  <p class="tip">Creator mode: no write-ups, free upgrades, nothing saved. Settings save automatically.</p>
  <button class="go" data-pa="back">Back</button>`;
  // (read the value before audStart: starting the sound refreshes these sliders from AUD)
  $('psMus').oninput=e=>{const v=+e.target.value;audStart();setVolume(v)};
  $('psSfx').oninput=e=>{const v=+e.target.value;audStart();setSfxVolume(v)};
  $('psSens').oninput=e=>{const s=+e.target.value/100;SET.sens=sensFromUI(s);setSave();$('psSensO').textContent=s.toFixed(2)};
  $('psFov').oninput=e=>{SET.fov=+e.target.value;setSave();$('psFovO').textContent=SET.fov+'°'}}
 const f=c.querySelector('.go');if(f)f.focus({preventScroll:true})}
// the volume sliders follow M / the top-bar slider (audio.js audApply calls this)
function pauseSync(){if(!PAUSE.on||PAUSE.page!=='settings')return;
 for(const [id,v] of[['psMus',AUD.vol],['psSfx',AUD.sfxVol]]){const el=$(id);if(el&&document.activeElement!==el)el.value=v;const o=$(id+'O');if(o)o.textContent=v}}
$('pcard').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset;
 if(d.pa==='resume')pauseClose();
 else if(d.pa==='settings'){PAUSE.page='settings';pauseDraw()}
 else if(d.pa==='controls'){PAUSE.page='controls';pauseDraw()}
 else if(d.pa==='credits'){PAUSE.page='credits';pauseDraw()}
 else if(d.pa==='saves'){PAUSE.page='saves';pauseDraw()}
 else if(d.sv!=null)slotSave(+d.sv);
 else if(d.ld!=null)slotLoad(+d.ld);
 else if(d.pa==='new'){PAUSE.page='new';pauseDraw()}
 else if(d.pa==='back'){if(PAUSE.from==='intro')pauseClose();else{PAUSE.page='main';pauseDraw()}}
 else if(d.pa==='wipe')newGame();
 else if(d.gfx){SET.gfx=d.gfx;if(d.gfx==='auto'){GA.done=GA.up=false;GA.warm=GA.n=GA.t=0}setSave();gfxApply();pauseDraw()}
 else if(d.cam){if((d.cam==='fp')!==C.fp)toggleView();pauseDraw()}
 else if(d.cre){if((d.cre==='1')!==creator)creatorSet(d.cre==='1');pauseDraw()}});
// New Game: wipe the career and the tutorial flag, then clock straight in to shift 1 (start() starts the tutorial)
function newGame(){
 if(MG.on)mgClose();if(R&&R.smk)smokeAbort();
 if(TUT.on){TUT.on=false;TUT.el.hidden=true;tutShow(false)}
 S=fresh();try{localStorage.setItem(SAVE,JSON.stringify(S));localStorage.removeItem(TKEY)}catch(e){} // straight to storage, so it wipes even in creator mode
 PAUSE.on=false;PAUSE.from='';$('pause').hidden=true;stage.focus();
 spd=0;markSpeed(); // back to normal line speed, like slotLoad
 running=false;clockIn();say('New game: shift 1, fresh career.'+(role==='fork'?' You clock in as the Forklift Driver.':' The tutorial walks you round the line.'))}

// ---------- keys and the mouse grab ----------
// capture phase on window, so it runs before every other key handler; while paused, keys go nowhere else
addEventListener('keydown',e=>{
 if(PAUSE.on){
  if(e.key==='Escape'&&!e.repeat){e.preventDefault();if(performance.now()-PAUSE.openT<350)return; // the same Esc that just freed the mouse
   if(PAUSE.page==='main'||PAUSE.from==='intro')pauseClose();else{PAUSE.page='main';pauseDraw()}}
  e.stopImmediatePropagation(); // no game keys while paused (Tab / Enter / Space / arrows still work the menu's buttons and sliders: that's their default action)
  return}
 if(e.key!=='Escape'||e.repeat||/INPUT|TEXTAREA/.test(e.target.tagName)&&e.target.type!=='range')return;
 if(!canPause())return; // close-up: its own Esc
 if(!$('drawer').hidden){e.preventDefault();e.stopImmediatePropagation();togglePanels(false);return}
 e.preventDefault();pauseOpen()},true);
// the mouse grab was lost without the game asking (Esc while grabbed, alt-tab): pause
// Only when the game really had the mouse: Chrome also fires this when a grab request is refused (no lock to lose),
// e.g. the grab at the end of the opening scene, which used to drop you straight onto the pause menu.
let pauseHadLock=false;
document.addEventListener('pointerlockchange',()=>{
 if(document.pointerLockElement){pauseHadLock=true;return}
 const had=pauseHadLock;pauseHadLock=false;
 const ours=PAUSE.self;PAUSE.self=false;
 if(had&&!ours&&!PAUSE.on&&running&&canPause())pauseOpen()});
