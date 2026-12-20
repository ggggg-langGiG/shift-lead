// Shift Lead: sound (loads after render.js, before main.js). Made in code with Web Audio, except the music: Justin's
// MP3s in Music/ play as four radio stations (MIX, radioSet, below); the Classic lo-fi loop is the fallback when they're missing.
//  - Chill lo-fi background music: a slow 4-chord loop on soft electric-piano keys, a round bass, a quiet boom-bap
//    beat, a few lazy melody notes, vinyl crackle and a little tape wobble. Kept soft (MUSIC_LVL).
//  - Fault chimes (Justin): when a machine faults, a soft two-note bell. Every machine has its own first note (all from
//    one pentatonic scale, the second note always a fifth up) so you can learn by ear which machine is down.
//  - One volume slider and one mute (M key, or the speaker button in the top bar) for both. Saved in localStorage
//    under 'shiftlead.audio' as {vol: 0..100, mute}.
// Browsers only allow sound after a click or key press, so audio starts on the first one (audioStart).
//  - Music = four radio stations of Justin's MP3s (Dec 20 2026: Classic Rock, Deep House, Jazz, Lo-Fi; STATIONS, picked
//    on the hold-Q wheel in radio.js, radioSet). AUD.st = station index, saved as stn (its key) in 'shiftlead.audio'
//    (old saves' st is ignored: it meant something else). The Classic lo-fi loop below is the fallback.
// Pause menu batch (Justin, Dec 18 2026): separate volumes. AUD.vol is now the MUSIC volume (the top-bar slider and
// the pause menu's Music slider), AUD.sfxVol the sound effects (chimes, alarms, beeps, the supervisor's voice), saved
// as sfx in 'shiftlead.audio' (old saves: sfx = their one volume). Mute (M) still silences both.
const AUD={ctx:null,master:null,music:null,sfx:null,vol:70,sfxVol:70,mute:false,next:0,step:0,timer:null,noise:null,prev:null,prevR:null,scrapFull:false,st:3,crackle:null,duck:null,chem:null,mvol:null,svol:null};
const AKEY='shiftlead.audio',MUSIC_LVL=.22,SFX_LVL=.55;
// the radio stations: k = the file Music/music-<k>.js (tools/make-music.bat), cr = vinyl crackle under it
const STATIONS=[{k:'rock',n:'Classic Rock',cr:0},{k:'house',n:'Deep House',cr:0},{k:'jazz',n:'Jazz',cr:.1},{k:'lofi',n:'Lo-Fi',cr:.22}];
// Defaults: music and sound effects both 70% (Justin, Dec 19 2026). A save from before that (no d:70) is set to 70 / 70
// once; after that whatever he sets is kept.
try{const a=JSON.parse(localStorage.getItem(AKEY));if(a){AUD.mute=!!a.mute;if(a.d===70){if(Number.isFinite(a.vol))AUD.vol=Math.max(0,Math.min(100,a.vol));if(Number.isFinite(a.sfx))AUD.sfxVol=Math.max(0,Math.min(100,a.sfx))}
 const s=STATIONS.findIndex(x=>x.k===a.stn);if(s>=0)AUD.st=s}}catch(e){} // the station is saved by key (stn); an old st is ignored
const audSave=()=>{try{localStorage.setItem(AKEY,JSON.stringify({vol:AUD.vol,sfx:AUD.sfxVol,mute:AUD.mute,stn:STATIONS[AUD.st].k,d:70}))}catch(e){}};
audSave();
const mtof=m=>440*Math.pow(2,(m-69)/12);
const sq=v=>Math.pow(v/100,2); // squared, so the sliders feel even
function audGain(){return AUD.mute?0:1}
const audSilent=()=>AUD.mute||(!AUD.vol&&!AUD.sfxVol);
function audApply(){
 if(AUD.master){const t=AUD.ctx.currentTime;AUD.master.gain.setTargetAtTime(audGain(),t,.05);AUD.mvol.gain.setTargetAtTime(sq(AUD.vol),t,.05);AUD.svol.gain.setTargetAtTime(sq(AUD.sfxVol),t,.05)}
 if(AUD.ctx){if(audSilent())AUD.ctx.suspend();else AUD.ctx.resume()}
 const b=$('muteBtn');if(b){b.textContent=audSilent()?'🔇':'🔊';b.setAttribute('aria-pressed',AUD.mute)}
 const v=$('vol');if(v&&+v.value!==AUD.vol)v.value=AUD.vol;
 if(typeof pauseSync==='function')pauseSync()} // the pause menu's sliders follow (pause.js)
function setVolume(v){AUD.vol=Math.max(0,Math.min(100,Math.round(v)));if(AUD.vol>0)AUD.mute=false;audSave();audApply()}
function setSfxVolume(v){AUD.sfxVol=Math.max(0,Math.min(100,Math.round(v)));if(AUD.sfxVol>0)AUD.mute=false;audSave();audApply()}
function toggleMute(){AUD.mute=!AUD.mute;audSave();audStart();audApply()}
function audStart(){
 if(AUD.ctx)return;const AC=window.AudioContext||window.webkitAudioContext;if(!AC)return;
 const c=AUD.ctx=new AC();
 AUD.master=c.createGain();AUD.master.gain.value=audGain();AUD.master.connect(c.destination);
 // all the music goes through the duck: it dips while the supervisor talks (radio.js wuVoice)
 AUD.mvol=c.createGain();AUD.mvol.gain.value=sq(AUD.vol);AUD.mvol.connect(AUD.master);   // music volume
 AUD.svol=c.createGain();AUD.svol.gain.value=sq(AUD.sfxVol);AUD.svol.connect(AUD.master); // sound effects volume
 AUD.duck=c.createGain();AUD.duck.connect(AUD.mvol);
 // music bus: a gentle low-pass keeps it warm and in the background
 const lp=c.createBiquadFilter();lp.type='lowpass';lp.frequency.value=2600;lp.connect(AUD.duck);
 AUD.music=c.createGain();AUD.music.gain.value=MUSIC_LVL;AUD.music.connect(lp);
 AUD.sfx=c.createGain();AUD.sfx.gain.value=SFX_LVL;AUD.sfx.connect(AUD.svol);
 // white noise (drums, crackle)
 const nb=c.createBuffer(1,c.sampleRate*2,c.sampleRate),nd=nb.getChannelData(0);for(let k=0;k<nd.length;k++)nd[k]=Math.random()*2-1;AUD.noise=nb;
 // vinyl crackle: sparse clicks over a faint hiss, looped
 {const cb=c.createBuffer(1,c.sampleRate*3,c.sampleRate),cd=cb.getChannelData(0);
  for(let k=0;k<cd.length;k++)cd[k]=(Math.random()*2-1)*.04+(Math.random()<.0007?(Math.random()*2-1)*.9:0);
  const s=c.createBufferSource();s.buffer=cb;s.loop=true;const f=c.createBiquadFilter();f.type='bandpass';f.frequency.value=2500;f.Q.value=.6;
  const g=c.createGain();g.gain.value=.12;s.connect(f);f.connect(g);g.connect(AUD.music);s.start();AUD.crackle=g}
 // chip bus (the Japanese-game touches): brighter than the lo-fi bus, with a soft dotted-8th echo
 {const lp2=c.createBiquadFilter();lp2.type='lowpass';lp2.frequency.value=4200;lp2.connect(AUD.duck);
  AUD.chip=c.createGain();AUD.chip.gain.value=MUSIC_LVL;AUD.chip.connect(lp2);
  const dl=c.createDelay(1),fb=c.createGain(),wet=c.createGain();dl.delayTime.value=SIX*3;fb.gain.value=.28;wet.gain.value=.3;
  AUD.chip.connect(dl);dl.connect(fb);fb.connect(dl);dl.connect(wet);wet.connect(lp2)}
 // a 25% pulse wave, the classic thin chip lead sound
 {const N=24,re=new Float32Array(N+1),im=new Float32Array(N+1);for(let n=1;n<=N;n++)re[n]=2/(n*Math.PI)*Math.sin(Math.PI*n*.25);AUD.pulse=c.createPeriodicWave(re,im)}
 AUD.next=c.currentTime+.15;AUD.step=0;
 AUD.timer=setInterval(audSchedule,50);
 audApply()}
// ---------- music ----------
// IV - iii - ii - I in C, one bar each, 72 BPM, swung 16ths. [bass, chord notes] (MIDI note numbers)
// Justin (Dec 2026): keep the slow lo-fi base, layer in old Japanese game-menu touches. The loop is 16 bars:
// bars 0-3 lo-fi only, bars 4-11 a bright chip lead melody (LEAD, written for this game) over soft chip arpeggios,
// bars 12-15 arpeggios only, with a little sparkle run into the top of the loop.
const CHORDS=[[41,[57,60,64,67]],[40,[55,59,62,66]],[38,[53,57,60,64]],[36,[52,55,59,62]]];
const MEL=[72,74,76,79,81,84],BPM=72,SIX=60/BPM/4,SWING=.028;
// lead melody, 8 bars: [16th step, MIDI note, length in 16ths]
const LEAD=[
 [[0,81,4],[4,79,2],[6,77,2],[8,76,4],[12,72,2],[14,74,2]],
 [[0,76,6],[6,79,2],[8,83,4],[12,81,4]],
 [[0,77,3],[3,76,3],[6,74,2],[8,72,2],[10,74,2],[12,77,4]],
 [[0,76,8],[10,72,2],[12,74,2],[14,76,2]],
 [[0,81,3],[3,84,3],[6,83,2],[8,81,4],[12,79,2],[14,77,2]],
 [[0,79,4],[4,76,4],[8,74,2],[10,76,2],[12,79,4]],
 [[0,77,4],[4,81,4],[8,79,2],[10,77,2],[12,74,4]],
 [[0,76,12]]];
// the scheduler plays the lo-fi loop one 16th step at a time
function audSchedule(){const c=AUD.ctx;if(!c||c.state!=='running')return;
 if(mixTick())return; // Justin's MP3s, when they're there (below); the Classic lo-fi loop only without them
 if(AUD.next<c.currentTime)AUD.next=c.currentTime+.05; // the tab was in the background (slow timers): skip ahead, no burst of late notes
 while(AUD.next<c.currentTime+.3){lofiStep(AUD.next,AUD.step%16,Math.floor(AUD.step/16));AUD.step++;AUD.next+=SIX}}
function lofiStep(t0,s,Bn){const B=Bn%16,bar=B%CHORDS.length,t=t0+(s%2?SWING:0),[bass,ch]=CHORDS[bar];{
  const lead=B>=4&&B<12,arps=B>=4;
  if(lead)for(const [st,m,len] of LEAD[B-4])if(st===s)leadNote(t,m,len*SIX);
  if(arps)arpNote(t,ch[[0,1,2,3,2,1][s%6]]+12,s%4?.018:.026);                    // soft chip arpeggio up the chord
  if(B===15&&s>=12)arpNote(t,[84,88,91,96][s-12],.03);                             // sparkle run back to the top
  if(s===0)ch.forEach((m,k)=>keyNote(t+k*.012,m,.075,SIX*15));                 // chord on 1 (a slight strum)
  if(s===10)ch.slice(1).forEach(m=>keyNote(t,m,.04,SIX*5));                      // soft re-hit
  if(s===0||s===7)bassNote(t,bass,s?.18:.24,SIX*(s?3:6));
  if(s===0||s===10||(s===7&&bar%2))kick(t,s?.5:.7);
  if(s===4||s===12)snare(t);
  if(s%2===0)hat(t,s%4?.035:.055);
  if(!lead&&s%2===0&&Math.random()<.13)keyNote(t,rnd(MEL),.05,SIX*6,true);}}   // lazy melody notes (not under the lead)
// ---------- the MP3 radio stations (Justin, Dec 19-20 2026) ----------
// Four stations (STATIONS, above) of Justin's tracks, each packed by tools/make-music.bat into Music/music-<k>.js
// (window.MUSIC_ST[k]=[{n,b}]). A station's file is only loaded when it's wanted (stLoad: a <script> tag, which works
// on a double-clicked page); the saved station starts loading as the page opens. Each station plays as an endless
// radio mix: shuffled (a new shuffle each round, never the same track twice in a row), MIX_XF seconds of crossfade,
// tuned in part-way through a random track with a soft static burst, the station's own amount of vinyl crackle under
// it (STATIONS cr). Every track is levelled to the same loudness when it's decoded (mixNorm), so rock doesn't blast
// over jazz. Kept low (MIX_LVL). Only the track playing and the next one are decoded (a decoded track is ~60 MB).
// radioSet(i) (the Q wheel in radio.js) switches: the old station fades out under static, the new one tunes in.
// A station whose file is missing or won't decode: the Classic lo-fi loop plays instead.
const MIX_XF=3,MIX_LVL=.15,MIX_RMS=.21; // .21 = the lo-fi tracks' average loudness (measured .17-.32 over all 18), so lo-fi sounds as before
const MIX={on:null,bus:null,L:null,order:[],k:0,buf:{},dec:{},fail:{},cur:null,next:null,last:-1,gen:0,live:[]};
const STL={}; // station key -> promise of its track list (null if the file is missing)
function stLoad(k){if(STL[k])return STL[k];
 return STL[k]=new Promise(ok=>{const M=window.MUSIC_ST;if(M&&M[k]){ok(M[k]);return}
  const s=document.createElement('script');s.src='Music/music-'+k+'.js';
  s.onload=()=>ok((window.MUSIC_ST||{})[k]||null);s.onerror=()=>ok(null);document.head.appendChild(s)})}
setTimeout(()=>stLoad(STATIONS[AUD.st].k),0);
function mixB64(s){const bin=atob(s),a=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)a[i]=bin.charCodeAt(i);return a.buffer}
// the gain that brings a decoded track to MIX_RMS loudness (sampled, clamped so nothing gets silly)
function mixNorm(b){let sum=0,n=0;for(let ch=0;ch<Math.min(2,b.numberOfChannels);ch++){const d=b.getChannelData(ch);for(let i=0;i<d.length;i+=97){sum+=d[i]*d[i];n++}}
 const rms=n?Math.sqrt(sum/n):0;return rms>1e-4?Math.max(.5,Math.min(1.8,MIX_RMS/rms)):1}
function mixShuffle(){const n=MIX.L.length,o=[...Array(n).keys()];
 for(let i=n-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[o[i],o[j]]=[o[j],o[i]]}
 if(n>1&&o[0]===MIX.last)[o[0],o[1]]=[o[1],o[0]];return o}
function mixTrack(){if(MIX.k>=MIX.order.length){MIX.order=mixShuffle();MIX.k=0}return MIX.order[MIX.k++]}
// decode track i of the current station (once at a time); resolves to its AudioBuffer, or null if it won't decode
// (or the station was changed meanwhile: callers check MIX.gen)
function mixLoad(i){if(MIX.buf[i])return Promise.resolve(MIX.buf[i]);if(MIX.dec[i])return MIX.dec[i];const g=MIX.gen,L=MIX.L;
 return MIX.dec[i]=new Promise(ok=>{const done=b=>{if(g!==MIX.gen){ok(null);return}MIX.dec[i]=null;if(b){b.lv=mixNorm(b);MIX.buf[i]=b}else MIX.fail[i]=1;ok(b)};
  try{AUD.ctx.decodeAudioData(mixB64(L[i].b),done,()=>done(null))}catch(e){done(null)}})}
// start track i at context time t, from offset off seconds into it, fading in over fin seconds
function mixPlay(i,t,off,fin){const c=AUD.ctx,b=MIX.buf[i],s=c.createBufferSource(),g=c.createGain(),lv=b.lv||1;s.buffer=b;
 g.gain.setValueAtTime(fin?0:lv,t);if(fin)g.gain.linearRampToValueAtTime(lv,t+fin);
 const end=t+(b.duration-off);g.gain.setValueAtTime(lv,end-MIX_XF);g.gain.linearRampToValueAtTime(0,end); // fades out under the next one
 s.connect(g);g.connect(MIX.bus);s.start(t,off);s.stop(end+.05);MIX.last=i;
 const p={i,s,g,end};MIX.live.push(p);s.onended=()=>{const k=MIX.live.indexOf(p);if(k>=0)MIX.live.splice(k,1)};
 return p}
// free decoded tracks that aren't playing or up next
function mixTidy(){for(const k in MIX.buf){const i=+k;if((!MIX.cur||MIX.cur.i!==i)&&MIX.next!==i)delete MIX.buf[k]}}
// the vinyl crackle: the station's own amount under the tracks, the lo-fi loop's .12 when that's playing
function mixCrackle(){if(AUD.crackle&&AUD.ctx)AUD.crackle.gain.setTargetAtTime(MIX.on===false?.12:STATIONS[AUD.st].cr,AUD.ctx.currentTime,.2)}
// the soft static burst of tuning in: band-passed noise sweeping down, fading out as the music fades up
function tuneStatic(t){const c=AUD.ctx,s=c.createBufferSource(),f=c.createBiquadFilter(),g=c.createGain();s.buffer=AUD.noise;
 f.type='bandpass';f.Q.value=.8;f.frequency.setValueAtTime(3200,t);f.frequency.exponentialRampToValueAtTime(900,t+.9);
 g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.5,t+.04);g.gain.setTargetAtTime(0,t+.35,.25);
 s.connect(f);f.connect(g);g.connect(AUD.music);s.start(t,Math.random());s.stop(t+1.6)}
// switch to station i (0..3). Before sound has started this just picks (and saves) it; mixTick tunes in to it.
function radioSet(i){const n=STATIONS.length;i=((i|0)%n+n)%n;if(i===AUD.st&&MIX.on!==false)return;
 AUD.st=i;audSave();stLoad(STATIONS[i].k);
 const c=AUD.ctx;if(!c||!MIX.bus)return;
 const t=c.currentTime;MIX.gen++;
 for(const p of MIX.live){try{p.g.gain.cancelScheduledValues(t);p.g.gain.setValueAtTime(p.g.gain.value,t);p.g.gain.linearRampToValueAtTime(0,t+.5);p.s.stop(t+.6)}catch(e){}}
 MIX.live=[];MIX.buf={};MIX.dec={};MIX.fail={};MIX.cur=null;MIX.next=null;MIX.last=-1;MIX.tidyAt=0;MIX.on=null;
 mixCrackle();tuneStatic(t)}
// called by audSchedule: true while a station is the music (so the lo-fi loop stays quiet)
function mixTick(){const c=AUD.ctx;
 if(!MIX.bus){MIX.bus=c.createGain();MIX.bus.gain.value=MIX_LVL;MIX.bus.connect(AUD.duck)} // straight to the duck: not through the lo-fi bus's low-pass (the tracks are already mixed)
 if(MIX.on===null){MIX.on='load';const g=MIX.gen;
  stLoad(STATIONS[AUD.st].k).then(L=>{if(g!==MIX.gen)return;
   if(!(L&&L.length&&L.every(x=>x&&x.b))){MIX.on=false;mixCrackle();return}
   MIX.L=L;MIX.order=mixShuffle();MIX.k=0;MIX.next=mixTrack();mixCrackle();
   mixLoad(MIX.next).then(b=>{if(g!==MIX.gen)return;if(!b){MIX.on=false;mixCrackle();return} // tuning in: a random spot in a random track
    MIX.on=true;const t=c.currentTime+.1,off=Math.random()*Math.max(0,b.duration-MIX_XF-20);tuneStatic(t);
    MIX.cur=mixPlay(MIX.next,t+.25,off,1.2);MIX.next=mixTrack();mixLoad(MIX.next)})})}
 if(MIX.on===false)return false;
 const cur=MIX.cur;if(MIX.on!==true||!cur)return true; // still loading / decoding the first track
 // queue the next track to come in MIX_XF before this one ends (a few seconds of look-ahead: background tabs tick slowly)
 // (if the next one isn't decoded in time, it starts as soon as it is, with a short fade in)
 if(!cur.queued&&c.currentTime>cur.end-MIX_XF-8){const b=MIX.buf[MIX.next];
  if(b){cur.queued=true;const t=Math.max(c.currentTime+.05,cur.end-MIX_XF),late=t>cur.end-MIX_XF+.01;
   MIX.cur=mixPlay(MIX.next,t,0,late?.4:MIX_XF);MIX.next=mixTrack();MIX.tidyAt=Math.max(t,cur.end)+.5}
  else if(MIX.fail[MIX.next]){ // that track won't decode: skip it (every track bad: the lo-fi loop takes over)
   if(Object.keys(MIX.fail).length>=MIX.L.length){MIX.on=false;mixCrackle()}else MIX.next=mixTrack()}
  else mixLoad(MIX.next)}
 // once the old track has faded out: drop it from memory and decode the one after (minutes of headroom)
 if(MIX.tidyAt&&c.currentTime>MIX.tidyAt){MIX.tidyAt=0;mixTidy();mixLoad(MIX.next)}
 return true}
function env(g,t,a,peak,dur){g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(peak,t+a);g.gain.setTargetAtTime(0,t+a,dur/4)}
function keyNote(t,m,v,dur,mel){const c=AUD.ctx,g=c.createGain(),f=c.createBiquadFilter();f.type='lowpass';f.frequency.value=mel?1800:1300;
 for(const [type,mul,lvl] of[['triangle',1,1],['sine',2,.25]]){const o=c.createOscillator();o.type=type;o.frequency.value=mtof(m)*mul;o.detune.value=9*Math.sin(t*2.2); // tape wobble
  const og=c.createGain();og.gain.value=lvl;o.connect(og);og.connect(f);o.start(t);o.stop(t+dur+1.5)}
 env(g,t,mel?.03:.015,v,dur);f.connect(g);g.connect(AUD.music)}
function bassNote(t,m,v,dur){const c=AUD.ctx,o=c.createOscillator(),g=c.createGain();o.type='sine';o.frequency.value=mtof(m);
 env(g,t,.02,v,dur);o.connect(g);g.connect(AUD.music);o.start(t);o.stop(t+dur+1)}
function kick(t,v){const c=AUD.ctx,o=c.createOscillator(),g=c.createGain();o.frequency.setValueAtTime(105,t);o.frequency.exponentialRampToValueAtTime(42,t+.12);
 g.gain.setValueAtTime(v,t);g.gain.exponentialRampToValueAtTime(.001,t+.35);o.connect(g);g.connect(AUD.music);o.start(t);o.stop(t+.4)}
function noiseHit(t,type,freq,q,v,dec){const c=AUD.ctx,s=c.createBufferSource(),f=c.createBiquadFilter(),g=c.createGain();s.buffer=AUD.noise;
 f.type=type;f.frequency.value=freq;f.Q.value=q;g.gain.setValueAtTime(v,t);g.gain.exponentialRampToValueAtTime(.001,t+dec);
 s.connect(f);f.connect(g);g.connect(AUD.music);s.start(t,Math.random()*1.5);s.stop(t+dec+.05)}
function snare(t){noiseHit(t,'bandpass',1700,.7,.22,.2)}
// chip lead: a 25% pulse with a soft triangle an octave down, vibrato that fades in on held notes
function leadNote(t,m,dur){const c=AUD.ctx,g=c.createGain(),lfo=c.createOscillator(),lg=c.createGain(),v=.065;
 lfo.frequency.value=5.5;lg.gain.setValueAtTime(0,t);lg.gain.linearRampToValueAtTime(14,t+Math.min(.35,dur));lfo.connect(lg);
 for(const [wave,mul,lvl] of[[AUD.pulse,1,1],['triangle',.5,.5]]){const o=c.createOscillator(),og=c.createGain();
  if(typeof wave==='string')o.type=wave;else o.setPeriodicWave(wave);o.frequency.value=mtof(m)*mul;lg.connect(o.detune);
  og.gain.value=lvl;o.connect(og);og.connect(g);o.start(t);o.stop(t+dur+.6)}
 g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(v,t+.012);g.gain.setTargetAtTime(v*.6,t+.012,.18);g.gain.setTargetAtTime(0,t+dur*.92,.06);
 lfo.start(t);lfo.stop(t+dur+.6);g.connect(AUD.chip)}
// chip arpeggio blip: a short square note
function arpNote(t,m,v){const c=AUD.ctx,o=c.createOscillator(),g=c.createGain();o.type='square';o.frequency.value=mtof(m);
 g.gain.setValueAtTime(v,t);g.gain.exponentialRampToValueAtTime(.0005,t+.11);o.connect(g);g.connect(AUD.chip);o.start(t);o.stop(t+.13)}
function hat(t,v){noiseHit(t,'highpass',7500,.5,v,.04)}
// ---------- fault chimes ----------
// each machine's first note (C major pentatonic); the second note is a fifth above. Soft sine bells, about a second.
const CHIME={unload:60,decap:62,sniff:64,leak:67,vis:69,fill:72,cap:74,rej:76,load:79,chem:57}; // chem: a washer tank getting low
// a washer chemical tank ran empty (the washer stops until it's dosed): three quick, sharp beeps
function alarm(){const c=AUD.ctx;if(!c||c.state!=='running')return;const t=c.currentTime+.02;
 for(let k=0;k<3;k++){const o=c.createOscillator(),g=c.createGain();o.type='square';o.frequency.value=1320;
  g.gain.setValueAtTime(0,t+k*.2);g.gain.linearRampToValueAtTime(.12,t+k*.2+.01);g.gain.setValueAtTime(.12,t+k*.2+.11);g.gain.linearRampToValueAtTime(0,t+k*.2+.13);
  o.connect(g);g.connect(AUD.sfx);o.start(t+k*.2);o.stop(t+k*.2+.15)}}
function chime(k){const c=AUD.ctx;if(!c||c.state!=='running'||CHIME[k]===undefined)return;const t=c.currentTime+.02,m=CHIME[k];
 [[m,0],[m+7,.16]].forEach(([n,dt])=>{const g=c.createGain();g.gain.setValueAtTime(0,t+dt);g.gain.linearRampToValueAtTime(.35,t+dt+.008);g.gain.exponentialRampToValueAtTime(.001,t+dt+1.1);
  for(const [mul,lvl] of[[1,1],[2.76,.12]]){const o=c.createOscillator(),og=c.createGain();o.type='sine';o.frequency.value=mtof(n)*mul;og.gain.value=lvl;o.connect(og);og.connect(g);o.start(t+dt);o.stop(t+dt+1.2)}
  g.connect(AUD.sfx)})}
// called every frame (main.js): a chime when a machine goes from running to faulted (down, out of calibration,
// tripped), or when the decapper's scrap bins fill up (they overflow after that; nothing stops)
function audioTick(){
 if(!R){AUD.prev=null;return}
 const tl=Math.min(R.chemW,R.chemR),lvl=tl<=0?2:tl<DOSE_LOW?1:0; // washer chemicals: 0 fine, 1 low, 2 empty (the washer stops)
 if(AUD.prevR!==R){AUD.prevR=R;AUD.prev=R.st.map(s=>s.state);AUD.scrapFull=R.scrap>=100;AUD.chem=lvl;return} // a new shift: no chimes for the start state
 R.st.forEach((s,i)=>{if(AUD.prev[i]==='ok'&&s.state!=='ok')chime(ST[i].k);AUD.prev[i]=s.state});
 const full=R.scrap>=100;if(full&&!AUD.scrapFull)chime('decap');AUD.scrapFull=full;
 // a washer tank going low: its chime; running empty (the washer stops): the alarm (Justin, Dec 18 2026)
 if(lvl>AUD.chem){if(lvl===2)alarm();else chime('chem')}AUD.chem=lvl}
// write-up (game.js writeUp): a low, buzzy two-note "uh-oh", down a minor third
function wuSound(){const c=AUD.ctx;if(!c||c.state!=='running')return;const t=c.currentTime+.02;
 [[55,0],[52,.2]].forEach(([n,dt])=>{const o=c.createOscillator(),g=c.createGain(),f=c.createBiquadFilter();o.type='sawtooth';o.frequency.value=mtof(n);
  f.type='lowpass';f.frequency.value=900;g.gain.setValueAtTime(0,t+dt);g.gain.linearRampToValueAtTime(.22,t+dt+.01);g.gain.exponentialRampToValueAtTime(.001,t+dt+.35);
  o.connect(f);f.connect(g);g.connect(AUD.sfx);o.start(t+dt);o.stop(t+dt+.4)})}
// smoke break (crew.js): muffled talk you can't make out (a buzzy voice through a heavy low-pass, in random
// syllables), pitch = roughly the voice's pitch in Hz; and the click-and-hiss of a lighter
function mumble(dur,pitch){const c=AUD.ctx;if(!c||c.state!=='running')return;const t=c.currentTime+.02;
 const o=c.createOscillator(),f=c.createBiquadFilter(),g=c.createGain();o.type='sawtooth';f.type='lowpass';f.frequency.value=500;f.Q.value=3;
 g.gain.setValueAtTime(0,t);o.frequency.setValueAtTime(pitch,t);
 for(let tt=t;tt<t+dur;){const sl=.08+Math.random()*.14;
  g.gain.setTargetAtTime(.13+Math.random()*.08,tt,.02);g.gain.setTargetAtTime(.01,tt+sl*.75,.03);
  o.frequency.linearRampToValueAtTime(pitch*(.85+Math.random()*.35),tt+sl);f.frequency.setTargetAtTime(350+Math.random()*450,tt,.03);
  tt+=sl+(Math.random()<.2?.18:.03)}
 g.gain.setTargetAtTime(0,t+dur,.05);o.connect(f);f.connect(g);g.connect(AUD.sfx);o.start(t);o.stop(t+dur+.5)}
function lighterSound(){const c=AUD.ctx;if(!c||c.state!=='running')return;const t=c.currentTime+.02;
 for(const [d,v,fr,len] of[[0,.25,5200,.03],[.05,.05,2200,.5]]){const s=c.createBufferSource(),f=c.createBiquadFilter(),g=c.createGain();s.buffer=AUD.noise;
  f.type='bandpass';f.frequency.value=fr;f.Q.value=.8;g.gain.setValueAtTime(v,t+d);g.gain.exponentialRampToValueAtTime(.001,t+d+len);
  s.connect(f);f.connect(g);g.connect(AUD.sfx);s.start(t+d,Math.random());s.stop(t+d+len+.05)}}
// controls: the speaker button and slider in the top bar; any click or key starts the audio
addEventListener('pointerdown',audStart,true);addEventListener('keydown',audStart,true);
// (focus goes back to the game afterwards, so WASD keeps working)
$('muteBtn').onclick=e=>{e.stopPropagation();toggleMute();stage.focus()};
$('vol').addEventListener('input',e=>setVolume(+e.target.value));
$('vol').addEventListener('change',()=>stage.focus());
audApply();
