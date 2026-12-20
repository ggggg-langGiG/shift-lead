// Shift Lead: the supervisor's voice and the radio station wheel (loads after audio.js, before main.js). Justin, Dec 18 2026.
// - Music: four radio stations played by audio.js (STATIONS, AUD.st, radioSet). Justin (Dec 20 2026): hold Q for a
//   wheel of four quadrants (Rock, House, Jazz, Lo-fi); the wheel is at the end of this file.
// - wuVoice: a write-up is read out loud by a gruff, generic supervisor voice (game.js writeUp); the third one is a
//   pause and then a big, slow "You're fired!".

// ---------- the supervisor's voice for write-ups (game.js writeUp) ----------
// A gruff, generic voice from the browser's text-to-speech: low pitch, a bit slow. The music dips while he talks.
// The 3rd write-up (fired): a low rumble for a dramatic pause, then a big, slow "You're fired!".
const hasTTS=()=>'speechSynthesis' in window&&'SpeechSynthesisUtterance' in window;
const voiceVol=()=>AUD.mute?0:Math.min(1,AUD.sfxVol/100*1.15); // the supervisor's voice follows the sound effects volume
let VOICES=null;
function voices(){if(!hasTTS())return[];if(!VOICES||!VOICES.length){VOICES=speechSynthesis.getVoices().filter(v=>/^en/i.test(v.lang));VOICES.sort((a,b)=>(b.localService?1:0)-(a.localService?1:0))}return VOICES}
if(hasTTS())speechSynthesis.addEventListener('voiceschanged',()=>{VOICES=null});
const MALE=/david|mark|guy|male|daniel|george|fred|ralph|james|tom|alex|aaron|richard|ryan/i;
function pickVoice(){const v=voices();if(!v.length)return null;return v.filter(x=>MALE.test(x.name))[0]||v[0]}
function duck(on){if(AUD.duck&&AUD.ctx)AUD.duck.gain.setTargetAtTime(on?.22:1,AUD.ctx.currentTime,.15)}
function rumble(){const c=AUD.ctx;if(!c||c.state!=='running')return;const t=c.currentTime+.02,o=c.createOscillator(),g=c.createGain();o.type='sine';o.frequency.setValueAtTime(55,t);o.frequency.linearRampToValueAtTime(41,t+1.4);
 g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.35,t+.5);g.gain.linearRampToValueAtTime(0,t+1.5);o.connect(g);g.connect(AUD.sfx);o.start(t);o.stop(t+1.6)}
function wuVoice(line,fired){
 if(!hasTTS())return;const ss=speechSynthesis,vol=voiceVol();
 ss.cancel();duck(true);
 let ended=false;const end=()=>{if(ended)return;ended=true;duck(false)};
 const speak=(txt,rate,pitch)=>{const u=new SpeechSynthesisUtterance(txt),v=pickVoice();if(v)u.voice=v;u.rate=rate;u.pitch=pitch;u.volume=vol;u.onend=u.onerror=end;ss.speak(u)};
 setTimeout(end,fired?11000:8000); // in case the browser never says it's done
 if(vol<=0){setTimeout(end,1500);return}
 if(fired){rumble();setTimeout(()=>speak("You're... fired!",.55,.25),1600)} // the dramatic pause, then big and slow
 else setTimeout(()=>speak(line,.92,.45),80)} // (a moment after cancel(), or Chrome sometimes drops it)

// ---------- radio station wheel (Justin, Dec 20 2026: "four stations blocked up into four quadrants") ----------
// Hold Q in normal play: a round wheel of four slices opens in the middle of the screen (top 0 Classic Rock, right
// 1 Deep House, bottom 2 Jazz, left 3 Lo-Fi; the playing one is marked). Moving the mouse points a small virtual
// cursor into a slice (the camera doesn't turn meanwhile: player.js skips turn() while RW.on); 1-4 pick a slice too.
// Letting go of Q tunes to the highlighted slice (audio.js radioSet); nothing highlighted = no change. Closes without
// changing if the window loses focus, the mouse grab is lost, the pause menu opens or play stops (a 150 ms check).
const RW={on:false,vx:0,vy:0,hi:-1,toastT:0};
const RW_MAX=70,RW_DEAD=16; // virtual cursor: max length / how far before a slice lights up (in mouse pixels)
const RW_NAMES=['Classic Rock','Deep House','Jazz','Lo-Fi'];
const rwName=i=>(typeof STATIONS!=='undefined'&&STATIONS[i]&&STATIONS[i].n)||RW_NAMES[i];
const rwCur=()=>(typeof AUD!=='undefined'&&typeof AUD.st==='number')?AUD.st:-1;
function rwCan(){
 const a=document.activeElement,typing=a&&(/TEXTAREA|SELECT/.test(a.tagName)||(a.tagName==='INPUT'&&!/range|checkbox|button/.test(a.type))); // a volume slider keeps focus after a click: Q still works
 return running&&!!R&&!editing&&!MG.on&&!typing&&
  !(typeof INTRO!=='undefined'&&INTRO.on)&&!(typeof TITLE!=='undefined'&&TITLE.on)&&!(typeof PAUSE!=='undefined'&&PAUSE.on)&&
  $('drawer').hidden&&$('ov').hidden}
function rwDraw(){const el=$('rwheel');if(!el)return;const cur=rwCur();
 el.querySelectorAll('.rwSl').forEach(s=>{const i=+s.dataset.i;s.classList.toggle('hi',i===RW.hi);s.classList.toggle('cur',i===cur)});
 const d=$('rwDot');if(d)d.style.transform=`translate(-50%,-50%) translate(${RW.vx*.9}px,${RW.vy*.9}px)`;
 const n=$('rwNow');if(n)n.textContent=RW.hi>=0?rwName(RW.hi):(cur>=0?rwName(cur):'Radio')}
function rwOpen(){if(RW.on||!rwCan())return;RW.on=true;RW.vx=RW.vy=0;RW.hi=-1;
 const el=$('rwheel');if(el){el.querySelectorAll('.rwSl span').forEach(s=>{s.textContent=rwName(+s.parentNode.dataset.i)});el.hidden=false}rwDraw()}
function rwClose(apply){if(!RW.on)return;RW.on=false;const el=$('rwheel');if(el)el.hidden=true;
 const i=RW.hi;RW.hi=-1;
 if(apply&&i>=0&&i!==rwCur()&&typeof radioSet==='function'){try{radioSet(i)}catch(e){}radioToast(i)}}
function rwMove(dx,dy){if(!RW.on)return;RW.vx+=dx;RW.vy+=dy;const l=Math.hypot(RW.vx,RW.vy);
 if(l>RW_MAX){RW.vx*=RW_MAX/l;RW.vy*=RW_MAX/l}
 if(l>RW_DEAD){const ax=Math.abs(RW.vx),ay=Math.abs(RW.vy);RW.hi=ay>=ax?(RW.vy<0?0:2):(RW.vx>0?1:3)} // screen y is down: up = top slice
 rwDraw()}
function radioToast(i){const t=$('rtoast');if(!t)return;t.textContent='📻 '+rwName(i);t.hidden=false;
 clearTimeout(RW.toastT);RW.toastT=setTimeout(()=>{t.hidden=true},2000)}
addEventListener('keydown',e=>{
 if(e.code==='KeyQ'){if(e.repeat||e.ctrlKey||e.altKey||e.metaKey)return;if(rwCan())rwOpen();return}
 if(!RW.on)return;
 const m=/^(Digit|Numpad)([1-4])$/.exec(e.code);
 if(m){e.preventDefault();e.stopImmediatePropagation();RW.hi=+m[2]-1;RW.vx=RW.vy=0;rwDraw()}});
addEventListener('keyup',e=>{if(e.code==='KeyQ')rwClose(true)});
addEventListener('blur',()=>rwClose(false));
document.addEventListener('mousemove',e=>{if(RW.on&&Math.abs(e.movementX)<200&&Math.abs(e.movementY)<200)rwMove(e.movementX,e.movementY)});
document.addEventListener('pointerlockchange',()=>{if(!document.pointerLockElement&&RW.on)rwClose(false)}); // grab lost (Esc / alt-tab): the pause menu opens
setInterval(()=>{if(RW.on&&!rwCan())rwClose(false)},150); // pause menu, a close-up, the drawer, end of shift: shut without tuning
