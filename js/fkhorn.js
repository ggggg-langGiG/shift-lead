// fkhorn.js: forklift driver add-on (loads after fkplay.js; later definitions of fkplay.js globals replace them)
// ---------- Horn (Justin, Dec 21 2026: "a little honk button ... maybe horn is like mouse click") ----------
// While driving (FK.on): LEFT CLICK = horn. A tap gives one short beep (at least HORN_MIN s), holding keeps it
// sounding until you let go. The click does nothing else in forklift mode (no machine inspect / pick, no grabBad).
// With the mouse not grabbed yet, the first click only grabs it (no honk). Line Lead mode: clicks untouched.
// Sound: an electric forklift beep, not a car horn: two square-ish tones a major third apart (~440 / 554 Hz) with a
// slight wobble, light distortion, a bright band-pass, short attack / release, into AUD.sfx (sound effects volume, mute).
// Touch: the Honk button in touch.js calls hornOn() / hornOff().
const HORN={on:false,v:null,t0:0,n:0}; // v = the voice playing now; n = honks this page (tests)
const HORN_F=[440,554],HORN_MIN=.16,HORN_ATK=.012,HORN_REL=.05,HORN_LVL=.5;
function hornCurve(){if(HORN.cv)return HORN.cv;const n=512,a=new Float32Array(n);
 for(let i=0;i<n;i++){const x=i/(n-1)*2-1;a[i]=Math.tanh(2.2*x)/Math.tanh(2.2)}return HORN.cv=a}
function hornOn(){if(HORN.on)return;HORN.on=true;HORN.n++;HORN.t0=performance.now();
 if(typeof audStart==='function')audStart();const c=AUD.ctx;if(!c||!AUD.sfx)return;
 if(c.state!=='running')c.resume&&c.resume();
 const t=c.currentTime+.005,g=c.createGain(),sh=c.createWaveShaper(),bp=c.createBiquadFilter(),lp=c.createBiquadFilter(),os=[];
 sh.curve=hornCurve();bp.type='peaking';bp.frequency.value=2200;bp.Q.value=1.2;bp.gain.value=6;lp.type='lowpass';lp.frequency.value=4200;
 g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(HORN_LVL,t+HORN_ATK);
 HORN_F.forEach((f,k)=>{const o=c.createOscillator(),og=c.createGain();o.type=k?'sawtooth':'square';o.frequency.value=f;o.detune.value=k?6:-4;
  og.gain.value=k?.32:.42;o.connect(og);og.connect(sh);o.start(t);os.push(o)});
 const lfo=c.createOscillator(),lg=c.createGain();lfo.frequency.value=28;lg.gain.value=5;lfo.connect(lg);os.forEach(o=>lg.connect(o.detune));lfo.start(t);os.push(lfo);
 sh.connect(bp);bp.connect(lp);lp.connect(g);g.connect(AUD.sfx);
 HORN.v={g,os}}
function hornOff(){if(!HORN.on)return;HORN.on=false;const v=HORN.v;HORN.v=null;if(!v)return;const c=AUD.ctx;
 const held=(performance.now()-HORN.t0)/1000,t=c.currentTime+Math.max(0,HORN_MIN-held);
 v.g.gain.cancelScheduledValues(t);v.g.gain.setValueAtTime(HORN_LVL,t);v.g.gain.linearRampToValueAtTime(0,t+HORN_REL);
 for(const o of v.os)o.stop(t+HORN_REL+.02);setTimeout(()=>{try{v.g.disconnect()}catch(e){}},(t-c.currentTime+HORN_REL+.2)*1000)}
// capture phase on window: runs before player.js's canvas handler (pick / grabBad / lockMouse) and touch.js
addEventListener('pointerdown',e=>{if(!(typeof FK!=='undefined'&&FK.on)||e.target!==cv||e.pointerType==='touch'||MG.on)return;
 e.preventDefault();e.stopImmediatePropagation();if(e.button!==0)return;stage.focus();
 if(!C.lock){if(running)lockMouse();return} // first click only grabs the mouse
 hornOn()},true);
addEventListener('pointerup',e=>{if(e.button===0&&e.pointerType!=='touch')hornOff()},true);
addEventListener('pointercancel',()=>hornOff(),true);
addEventListener('blur',hornOff);
document.addEventListener('pointerlockchange',()=>{if(document.pointerLockElement!==cv)hornOff()});
setInterval(()=>{if(HORN.on&&!(typeof FK!=='undefined'&&FK.on&&!PAUSE.on))hornOff()},150); // left forklift mode / paused mid-honk
