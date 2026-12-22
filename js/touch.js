// ---------- Touch controls for phones and tablets (Justin, Dec 20 2026: "no navigation controls to play on the phone") ----------
// Shown only on touch devices: on at load when the main pointer is coarse (phone / tablet), or the moment a finger touches
// the screen; off again as soon as a real mouse moves (a touchscreen laptop goes back to mouse play). Desktop: nothing.
// Everything feeds the game the way the keyboard and mouse do, so no other file needed changing:
//  - keys: synthetic KeyboardEvents ({key, code}) dispatched on the focused stage, so they bubble to window (and pass the
//    capture-phase handlers in pause.js / fkplay.js) exactly like real ones;
//  - look: player.js turn() (the pointer-lock mouse path), with the pause menu's sensitivity (SET.sens);
//  - taps: player.js pick() (inspect what you tap) and, in a close-up, minigame.js mgDown / mgMove / mgUp (clicks and
//    the robot close-up's drag).
// Left ~40% of the screen: a joystick appears where the thumb lands = W / A / S / D (8 directions, a dead zone in the
// middle); pushed to the rim = Shift (sprint). Rest of the screen: drag to look, a short tap = click.
// Buttons (bottom right): Use (E), Jump (Space), Smoke (B), View (V), HUD (H), Pause (Esc); in a close-up only Leave (Esc);
// as the Forklift Driver (fkplay.js, FK.on) the joystick drives (W / S throttle, A / D steer) and the buttons are
// Pick / Drop (E), Forks Up / Forks Down (held arrow keys), Honk (fkhorn.js hornOn / hornOff while held), Pause. Start card, pause menu, end card, opening scene and
// layout editor: no game controls, taps go to the page's own buttons.
// Pointer Lock doesn't exist on phones: while touch mode is on cv.requestPointerLock is a no-op, so nothing ever
// "loses the grab" (no pause-menu pop-up).
const TCH={on:false,stick:null,look:null,held:{},mode:'',el:null,joy:null,knob:null,btns:null,hint:null,
 R:62,      // joystick radius (px)
 DEAD:.28,  // dead zone (share of R)
 RUN:.86,   // past this share of R = sprint
 LOOK:1.6,  // look speed vs the mouse (a finger moves fewer pixels than a mouse)
 TAP:10,TAP_MS:300}; // a touch that moves < TAP px and lifts within TAP_MS ms is a tap
const KCODE={w:'KeyW',a:'KeyA',s:'KeyS',d:'KeyD',e:'KeyE',b:'KeyB',v:'KeyV',h:'KeyH',' ':'Space',shift:'ShiftLeft',
 escape:'Escape',enter:'Enter',arrowup:'ArrowUp',arrowdown:'ArrowDown'};
const KNAME={shift:'Shift',escape:'Escape',enter:'Enter',arrowup:'ArrowUp',arrowdown:'ArrowDown'};
function tKey(k,down){const key=KNAME[k]||k,code=KCODE[k]||'';
 if(down){if(TCH.held[k])return;TCH.held[k]=true}else{if(!TCH.held[k])return;delete TCH.held[k]}
 const t=stage.contains(document.activeElement)?document.activeElement:stage;
 t.dispatchEvent(new KeyboardEvent(down?'keydown':'keyup',{key,code,bubbles:true,cancelable:true,shiftKey:k==='shift'&&down}))}
function tTap(k){tKey(k,true);tKey(k,false)}
function tRelease(){for(const k in TCH.held)tKey(k,false)}
// ---------- styles (injected, so style.css stays untouched) ----------
{const s=document.createElement('style');s.textContent=`
body.touchUI,body.touchUI .stage{touch-action:none;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;overscroll-behavior:none}
#touch{position:absolute;inset:0;pointer-events:none;z-index:24;display:none}
body.touchUI #touch{display:block}
#touch .tj{position:absolute;width:124px;height:124px;margin:-62px 0 0 -62px;border-radius:50%;border:3px solid #ffd21faa;background:#0005;display:none}
#touch .tj i{position:absolute;left:50%;top:50%;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;background:#ffd21f99;border:2px solid #ffd21f}
#touch .tj.run{border-color:#ff8a1f}#touch .tj.run i{background:#ff8a1fcc}
#touch .tjHome{position:absolute;left:calc(18px + env(safe-area-inset-left));bottom:28px;width:110px;height:110px;border-radius:50%;border:2px dashed #ffd21f55;display:flex;align-items:center;justify-content:center;color:#ffd21f88;font:700 13px Barlow,sans-serif;text-align:center}
#touch .tb{position:absolute;right:calc(14px + env(safe-area-inset-right));bottom:18px;display:grid;grid-template-columns:repeat(3,auto);gap:10px;pointer-events:none;direction:rtl;align-items:end;justify-items:center}
body.touchUI .hud.hint{display:none}
#touch .tb button{direction:ltr;pointer-events:auto;width:68px;height:68px;border-radius:50%;border:3px solid #ffd21f;background:#0d0f12a0;color:#ffd21f;font:700 13px/1.05 Barlow,sans-serif;text-transform:capitalize;padding:0;touch-action:none}
#touch .tb button b{display:block;font:20px Bungee,sans-serif}
#touch .tb button.on{background:#ffd21fcc;color:#111}
#touch .tb button.big{width:84px;height:84px}
#touch .tp{position:absolute;top:calc(8px + env(safe-area-inset-top));right:50%;transform:translateX(50%);pointer-events:auto;border:2px solid #ffd21f;background:#0d0f12a0;color:#ffd21f;font:700 14px Barlow,sans-serif;border-radius:10px;padding:6px 14px;touch-action:none}
#touch .tl2{position:absolute;right:calc(14px + env(safe-area-inset-right));bottom:18px;pointer-events:auto;width:96px;height:96px;border-radius:50%;border:3px solid #ffd21f;background:#0d0f12c0;color:#ffd21f;font:16px Bungee,sans-serif;touch-action:none}
#touch .tn{position:absolute;right:calc(14px + env(safe-area-inset-right));bottom:200px;pointer-events:auto;border:3px solid #ffd21f;background:#ffd21fcc;color:#111;font:16px Bungee,sans-serif;border-radius:12px;padding:10px 18px;touch-action:none}
#tRot{position:fixed;left:50%;top:10px;transform:translateX(-50%);z-index:9000;display:none;background:#0d0f12e0;border:2px solid #ffd21f;color:#ffd21f;font:700 15px Barlow,sans-serif;border-radius:10px;padding:8px 14px;pointer-events:none;text-transform:capitalize;white-space:nowrap}
@media (orientation:portrait){body.touchUI #tRot{display:block}}
/* short landscape phone screens: a slimmer top bar and a compact close-up panel, so the 3D view isn't covered */
@media (max-height:520px){
 body.touchUI .top{height:4px}
 body.touchUI .bar .wrap{padding-block:2px;gap:2px 12px}
 body.touchUI .bar h1{font-size:18px}
 body.touchUI .bar .stat,body.touchUI .bar button{font-size:11px}
 body.touchUI .bar .stat b{font-size:15px}
 body.touchUI .bar .snd input{width:70px}
 body.touchUI .mgp{font-size:11px;width:min(660px,calc(100% - 200px));bottom:6px;max-height:46vh;overflow:auto;padding:6px 10px}
 body.touchUI .mgp h3{font-size:13px;margin-bottom:2px}
 body.touchUI .mgp p{margin:0 0 4px}
 body.touchUI .mgp .row{gap:4px;margin-bottom:4px}
 body.touchUI .mgp button{padding:8px 8px;font-size:12px;min-height:0}
 body.touchUI .mgp .go{min-height:36px;padding:6px}
 body.touchUI .mgp kbd{font-size:10px}
 body.touchUI .mgGo{font-size:20px;padding:6px 18px}
 body.touchUI .mgp .note,body.touchUI .mgp .mgEsc{display:none} /* keyboard hints: the Leave button does it here, and the room goes to the picture */
 body.touchUI.inMG .hud.bl,body.touchUI.inMG .carry{display:none!important} /* the map and the carry line sat behind the panel */
 #touch .tb button{width:56px;height:56px;font-size:11px}#touch .tb button b{font-size:16px}
 #touch .tb button.big{width:70px;height:70px}
 #touch .tl2{width:76px;height:76px;font-size:13px}
 #touch .tn{bottom:150px;font-size:13px;padding:7px 12px}
}
`;document.head.appendChild(s)}
// ---------- elements ----------
{const d=document.createElement('div');d.id='touch';d.setAttribute('aria-hidden','true');
 d.innerHTML='<div class="tjHome">Move<br>Here</div><div class="tj"><i></i></div><div class="tb"></div><button class="tp" type="button" hidden>Pause</button><button class="tl2" type="button" hidden>Leave</button><button class="tn" type="button" hidden>Next ⏎</button>';
 stage.appendChild(d);TCH.el=d;TCH.joy=d.querySelector('.tj');TCH.knob=d.querySelector('.tj i');TCH.btns=d.querySelector('.tb');TCH.home=d.querySelector('.tjHome');
 TCH.pause=d.querySelector('.tp');TCH.leave=d.querySelector('.tl2');TCH.next=d.querySelector('.tn');
 const h=document.createElement('div');h.id='tRot';h.textContent='📱 Turn Your Phone Sideways To Play';document.body.appendChild(h)}
// buttons per mode: [label, key, hold?]  (hold = key down while the finger is on it, up when it lifts)
const TBTN={
 play:[['HUD','<b>▦</b>HUD','h'],['View','<b>👁</b>View','v'],['Smoke','<b>🚬</b>Smoke','b'],['Use','<b>E</b>Use','e',0,1],['Jump','<b>⤒</b>Jump',' ']], // (the grid fills right to left: Use ends up bottom right, Jump left of it)
 fk:[['Up','<b>▲</b>Forks Up','arrowup',1],['Use','<b>E</b>Pick / Drop','e',0,1],['Down','<b>▼</b>Forks Down','arrowdown',1],['Honk','<b>📯</b>Honk','horn',1]]}; // (Honk lands on its own row, under Forks Up)
function tButtons(mode){TCH.btns.innerHTML='';const L=TBTN[mode];if(!L)return;
 for(const [n,html,k,hold,big] of L){const b=document.createElement('button');b.type='button';b.innerHTML=html;b.dataset.k=k;if(hold)b.dataset.hold=1;if(big)b.className='big';b.setAttribute('aria-label',n);TCH.btns.appendChild(b)}}
function tBtnDown(e){const b=e.target.closest('button');if(!b)return;e.preventDefault();e.stopPropagation();stage.focus();
 if(b===TCH.pause){tTap('escape');return}
 if(b===TCH.leave){tTap('escape');return}
 if(b===TCH.next){tTap('enter');return}
 const k=b.dataset.k;if(!k)return;
 if(k==='horn'){if(typeof hornOn==='function')hornOn();b.classList.add('on');try{b.setPointerCapture(e.pointerId)}catch(_){}return} // fkhorn.js: press = honk, release = stop
 if(b.dataset.hold){tKey(k,true);b.classList.add('on');b._pid=e.pointerId;try{b.setPointerCapture(e.pointerId)}catch(_){}}
 else{tTap(k);b.classList.add('on');setTimeout(()=>b.classList.remove('on'),120)}}
function tBtnUp(e){const b=e.target.closest('button');if(!b||!b.dataset.hold)return;
 if(b.dataset.k==='horn'){if(typeof hornOff==='function')hornOff();b.classList.remove('on');return}
tKey(b.dataset.k,false);b.classList.remove('on')}
TCH.el.addEventListener('pointerdown',tBtnDown);
TCH.el.addEventListener('pointerup',tBtnUp);TCH.el.addEventListener('pointercancel',tBtnUp);
TCH.el.addEventListener('contextmenu',e=>e.preventDefault());
// ---------- which controls show ----------
function tMode(){if(!running||PAUSE.on||!$('ov').hidden||INTRO.on||TITLE.on||editing||!$('drawer').hidden)return 'off';
 if(MG.on)return 'mg';
 if(typeof FK!=='undefined'&&FK.on)return 'fk';return 'play'}
function tTick(){if(!TCH.on)return;const m=tMode();
 TCH.next.hidden=!(m==='play'&&typeof TUT!=='undefined'&&TUT.on&&!(R&&R.smk)); // first-shift tutorial: Enter = next stop (Skip is on its card)
 if(m===TCH.mode)return;
 TCH.mode=m;tRelease();tStickEnd();TCH.look=null;
 const g=m==='play'||m==='fk';tButtons(m==='play'||m==='fk'?m:'');
 TCH.home.style.display=g?'flex':'none';TCH.home.innerHTML=m==='fk'?'Drive<br>Here':'Move<br>Here';
 TCH.pause.hidden=!g;TCH.leave.hidden=m!=='mg'}
setInterval(tTick,120); // (a timer, not requestAnimationFrame: works while the page's frames are stopped / throttled)
// ---------- on / off ----------
function tSet(on){if(TCH.on===on)return;TCH.on=on;document.body.classList.toggle('touchUI',on);
 // no Pointer Lock on touch: every lockMouse() becomes a no-op, so a refused / dropped grab can't open the pause menu
 if(on)cv.requestPointerLock=()=>Promise.resolve();else delete cv.requestPointerLock
 TCH.mode='';tRelease();tStickEnd();TCH.look=null;tTick()}
addEventListener('pointerdown',e=>{if(e.pointerType==='touch')tSet(true)},true);
addEventListener('pointermove',e=>{if(e.pointerType==='mouse'&&(e.movementX||e.movementY)&&TCH.on&&!TCH.look&&!TCH.stick)tSet(false)},true);
// ---------- joystick ----------
function tStickEnd(){if(!TCH.stick)return;TCH.stick=null;TCH.joy.style.display='none';TCH.joy.classList.remove('run');
 for(const k of ['w','a','s','d','shift'])tKey(k,false)}
function tStickMove(x,y){const s=TCH.stick;let dx=x-s.x,dy=y-s.y;const l=Math.hypot(dx,dy),r=TCH.R;
 if(l>r){dx*=r/l;dy*=r/l}TCH.knob.style.transform=`translate(${dx}px,${dy}px)`;
 const want={};const n=Math.min(1,l/r);
 if(n>TCH.DEAD){const a=Math.atan2(dy,dx),c=Math.cos(a),si=Math.sin(a); // 8 directions (45° each, with overlap at the diagonals)
  if(si<-.38)want.w=1;if(si>.38)want.s=1;if(c<-.38)want.a=1;if(c>.38)want.d=1;
  if(n>TCH.RUN&&!(typeof FK!=='undefined'&&FK.on))want.shift=1}
 TCH.joy.classList.toggle('run',!!want.shift);
 for(const k of ['shift','w','a','s','d'])tKey(k,!!want[k])}
// ---------- touches on the 3D view ----------
// capture phase on window: runs before player.js's canvas handlers; touches on the canvas never reach them
// (so a look drag doesn't select a machine or ask for the mouse grab)
const tOnView=e=>e.target===cv||e.target===TCH.el;
function tFake(e){return {clientX:e.clientX,clientY:e.clientY,pointerId:e.pointerId,button:0,pointerType:'touch',target:cv,preventDefault(){},stopPropagation(){}}}
addEventListener('pointerdown',e=>{if(e.pointerType!=='touch'||!TCH.on||!tOnView(e))return;
 e.preventDefault();e.stopImmediatePropagation();stage.focus();
 const m=TCH.mode;if(m==='off')return;
 if(m==='mg'){if(TCH.look)return;TCH.look={id:e.pointerId,mg:true};mgDown(tFake(e));return}
 const w=innerWidth;
 if(e.clientX<w*.4&&!TCH.stick){TCH.stick={id:e.pointerId,x:e.clientX,y:e.clientY};const r=stage.getBoundingClientRect();
  TCH.joy.style.left=(e.clientX-r.left)+'px';TCH.joy.style.top=(e.clientY-r.top)+'px';TCH.joy.style.display='block';TCH.knob.style.transform='';return}
 if(!TCH.look)TCH.look={id:e.pointerId,x:e.clientX,y:e.clientY,x0:e.clientX,y0:e.clientY,t0:performance.now(),moved:false}},true);
addEventListener('pointermove',e=>{if(e.pointerType!=='touch'||!TCH.on)return;
 const s=TCH.stick,l=TCH.look;
 if(s&&e.pointerId===s.id){e.preventDefault();e.stopImmediatePropagation();tStickMove(e.clientX,e.clientY);return}
 if(l&&e.pointerId===l.id){e.preventDefault();e.stopImmediatePropagation();
  if(l.mg){if(MG.on)mgMove(tFake(e));return}
  const dx=e.clientX-l.x,dy=e.clientY-l.y;l.x=e.clientX;l.y=e.clientY;
  if(Math.hypot(e.clientX-l.x0,e.clientY-l.y0)>TCH.TAP)l.moved=true;
  if(TCH.mode==='play'||TCH.mode==='fk'){turn(dx,dy,.0025*SET.sens*TCH.LOOK);if(typeof FK!=='undefined')FK.mouseT=performance.now()}}},true);
function tUp(e){if(e.pointerType!=='touch'||!TCH.on)return;
 const s=TCH.stick,l=TCH.look;
 if(s&&e.pointerId===s.id){e.preventDefault();e.stopImmediatePropagation();tStickEnd();return}
 if(l&&e.pointerId===l.id){e.preventDefault();e.stopImmediatePropagation();TCH.look=null;
  if(l.mg){if(MG.on&&e.type==='pointerup')mgUp(tFake(e));else MG.drag=null;return}
  // a short tap: same as a mouse click on the floor (inspects / selects what's under the finger)
  if(e.type==='pointerup'&&!l.moved&&performance.now()-l.t0<TCH.TAP_MS&&TCH.mode==='play')pick(tFake(e))}}
addEventListener('pointerup',tUp,true);addEventListener('pointercancel',tUp,true);
// no scrolling, pinch-zoom, double-tap zoom or long-press menu on the game; taps on the page's HTML buttons
// (cards, pause menu, mini-game panel) are left alone so they still click
addEventListener('touchstart',e=>{if(TCH.on&&tOnView(e))e.preventDefault()},{passive:false,capture:true});
addEventListener('touchmove',e=>{if(TCH.on&&!e.target.closest('.pcard,.card,.drawer,.mgp'))e.preventDefault()},{passive:false,capture:true});
stage.addEventListener('contextmenu',e=>{if(TCH.on)e.preventDefault()});
addEventListener('blur',()=>{tRelease();tStickEnd();TCH.look=null});
addEventListener('gesturestart',e=>e.preventDefault()); // iOS Safari pinch
// ---------- start-up ----------
if(window.matchMedia&&matchMedia('(pointer: coarse)').matches){
 {const m=document.querySelector('meta[name=viewport]');if(m)m.content='width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover'}
 // phones / tablets: their GPUs report no "Intel", so Auto graphics would start on High (2x pixels, 4096 shadows).
 // Start Auto on Medium instead the first time (it still steps down to Low if it's slow, and remembers it).
 try{if(SET.gfx==='auto'&&!localStorage.getItem(GAKEY)&&GA.lvl==='high'){GA.lvl='med';gfxApply()}}catch(e){}
 tSet(true)}
