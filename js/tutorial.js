// Shift Lead: first-shift tutorial and creator mode (loads after radio.js, before main.js). Justin, Dec 18 2026.
//
// TUTORIAL: on a brand new game (shift 1, no cash, no upgrades) a short tour walks the lead to each machine in line
// order. A pop-up says where to go; yellow chevrons on the floor point the way and a yellow arrow bobs over the machine.
// Once you're next to it, the pop-up explains the machine's job and its mini-game in a sentence or two; Enter goes on.
// No write-ups while the tour is on (game.js wuBlocked). Backspace or the Skip button skips it. Finished or skipped, it
// never shows again (localStorage shiftlead.tut = '1'). The line runs as normal meanwhile. If the shift ends mid-tour,
// it carries on next shift.
// CREATOR MODE (Justin's hidden testing switch, config.js `creator`): Ctrl+Alt+C turns it on / off. No write-ups, no
// firing, every upgrade free in the shop (also on the clock-in card), "CREATOR MODE" tag on the HUD, career not saved.
// In creator mode Ctrl+Alt+T replays the tutorial from the start (to test it).
const TKEY='shiftlead.tut';
const tutDone=()=>{try{return localStorage.getItem(TKEY)==='1'}catch(e){return false}};
// k: an ST key, 'dose' (the washer's Dose station) or 'hopper' (the bulk cap hopper); no k: a pop-up with no machine
const TUT_STEPS=[
 // the opening card is big and centred over a dimmed screen (Justin, Dec 19 2026: the small one was easy to miss)
 {t:'Welcome, lead',big:1,x:"Your first shift. Press Enter to jump to each machine on the line."},
 // machine cards (Justin, Dec 19 2026): a quick look at what the machine does (d), then the controls you use there (c:
 // [key, what it does]). The card sits to one side, the rest of the screen dims and a spotlight sits on the machine.
 {k:'unload',d:"Pulls the empty return jugs out of the racks, 8 at a time, and sets them on the line.",c:[['E','open the head when it misses a grab'],['Click','reseat the crooked jug or clear the dropped one']]},
 {k:'decap',d:"Pulls the old caps off, 3 jugs at a time, into the yellow bins beside it.",c:[['E','open it when a claw misses'],['Click','each jug that still has a cap'],['E','empty the bins when they fill up']]},
 {k:'sniff',d:"Sniffs every jug for contaminated smells and kicks the bad ones into its grey bin.",c:[['E','once to purge when it drifts out of calibration'],['E','empty the grey bin']]},
 {k:'leak',d:"Vacuum-tests 12 jugs at a time for holes.",c:[['E','open it when it jams or catches a leaker'],['Click','stuck jugs to seat them'],['Click','the jug under the red light (a leaker)']]},
 {k:'vis',d:"You check jugs by eye for trash, stickers or a smelly vapor inside.",c:[['E','open the window when it trips'],['Click','each bad jug to pull it'],['Release','let the good ones go (pulling a good jug costs $2)']]},
 {k:'dose',d:"The washer cleans the jugs. Its two chemical tanks run down as it works, and if one runs empty the washer stops.",c:[['E','open the Dose station when a tank is low'],['Left tube','chemical wash'],['Right tube','chemical rinse']]},
 {k:'fill',d:"Fills 12 jugs at a time with water.",c:[['E','open it when it jams'],['Click','stuck jugs to seat them']]},
 {k:'cap',d:"Puts a white cap on every full jug. Its caps ride an overhead conveyor from the cap hopper.",c:[['—','nothing to fix here: keep the hopper loaded']]},
 {k:'hopper',r:5,d:"Feeds caps to the capper. If it runs empty, every jug goes to the reject lane.",c:[['E','at the pallet: grab a box of caps'],['E','at the hopper: load it'],['Walk','up the yellow stairs: cross the belt'],['Space','on the stairs: jump off']]},
 {k:'rej',d:"Kicks any jug without a seated cap onto this side lane. A full lane stops the filler.",c:[['E','open the lane when jugs pile up'],['Click','each jug to cap it'],['Capped jugs','roll back onto the line by themselves']]},
 {k:'load',d:"Puts the finished jugs back into the racks, 8 at a time: the end of the loop. Full racks roll out to the forklifts, which load the trailer or put them away in the warehouse next door.",c:[['E','open the head when it misses a grab'],['Click','reseat the crooked jug or clear the dropped one']]},
 {t:"That's the line",x:"A red <b class=\"bang\">!</b> over a machine means it's down: walk up and press E. <b class=\"hl-r\">From now on the watcher eye over the rack line counts:</b> <b class=\"hl-y\">hopping belts, machines left down or bins overflowing</b> get you <b class=\"heavy\">written up</b>, and <b class=\"heavy\">3 means you're fired</b>. Need a minute? Press B for a smoke break: a coworker covers the line."}];
const TUT={on:false,k:0,arr:false,el:null,sig:'',g:null,chev:[],mark:null};
function tutTarget(st){if(!st.k)return null;
 if(st.k==='dose'){const d=doses[0];return d?{x:d.x,z:d.z,hw:.4,hd:.4,y:3.2,bot:.95,top:2.7,grow:1.4,n:'Washer: Dose station'}:null} // spotlight on the panel itself (bot..top), not the floor under it
 if(st.k==='hopper'){const p=props.find(p=>p.kind==='hopper');return p?{x:p.x,z:p.z,hw:1.1,hd:1.1,y:4.4,grow:1.7,n:'Bulk cap hopper'}:null} // grow: a much wider spotlight (Justin)
 // reject lane: the spotlight takes in the whole side lane and the floor past its end where spilled jugs land
 // (Justin, Dec 19 2026: it only caught the kicker), and sits a little higher
 // (spot: the spotlight's box; x/z/hw/hd stay the kicker's own footprint, for the jump and the E check)
 if(st.k==='rej'){const i=IX.rej,o=stObj[i];if(!o)return null;const n=inN(i),L=2.5+.6,ex=o.cx+n[0]*L,ez=o.cz+n[1]*L;
  return {x:o.cx,z:o.cz,hw:o.hw,hd:o.hd,y:3.4,spot:{x:(o.cx+ex)/2,z:(o.cz+ez)/2,hw:Math.abs(ex-o.cx)/2+.9,hd:Math.abs(ez-o.cz)/2+.7,bot:.7,top:2.4},n:nm(i)}}
 // top: how tall the spotlight box is (the robots' ST height is their belt; the arm reaches about 3.4 m)
 // bot: the filler and capper spotlights start a little off the floor (Justin, Dec 19 2026: they showed too much ground)
 const i=IX[st.k],o=stObj[i],top=ST[i].robot?3.4:(ST[i].h||2),bot=TUT_BOT[st.k]||0;return o?{x:o.cx,z:o.cz,hw:o.hw,hd:o.hd,y:top+1.4,top,bot,n:nm(i)}:null}
const TUT_BOT={fill:.8,cap:.8,unload:1,load:1}; // robots too (Justin: the load robot showed too much floor)
function tutStart(){TUT.on=true;TUT.k=0;TUT.arr=false;TUT.sig=''}
function tutEnd(){TUT.on=false;try{localStorage.setItem(TKEY,'1')}catch(e){}TUT.el.hidden=TUT.dim.hidden=TUT.ring.hidden=true;tutShow(false)}
function tutNext(){if(!TUT.on)return;TUT.k++;TUT.arr=false;if(TUT.k>=TUT_STEPS.length){tutEnd();return}if(TUT_STEPS[TUT.k].k)tutJump(TUT_STEPS[TUT.k])}
// Enter jumps the lead straight to the next machine (Justin, Dec 19 2026: no walking on the tour): a free floor spot
// about a metre off its footprint, inside the loop where there is one (the hopper: wherever is free), facing it.
function tutJump(st){const tg=tutTarget(st);if(!tg)return;
 const ii=st.k==='dose'?IX.chem:IX[st.k],pref=ii!==undefined&&st.k!=='hopper'?inN(ii):null,pb=HALL.pb;let best=null;
 for(let a=0;a<6.28;a+=Math.PI/16)for(let r=.4;r<9;r+=.2){const px=tg.x+Math.cos(a)*(tg.hw+r),pz=tg.z+Math.sin(a)*(tg.hd+r);
  const d=Math.hypot(Math.max(Math.abs(px-tg.x)-tg.hw,0),Math.max(Math.abs(pz-tg.z)-tg.hd,0));
  if(d<.7||d>REACH-.15||px<pb.x0||px>pb.x1||pz<pb.z0||pz>pb.z1||hits(px,pz,0))continue;
  let sc=Math.abs(d-1.5)-(pref?2*(Math.cos(a)*pref[0]+Math.sin(a)*pref[1]):0);
  if(st.k!=='hopper'){const ox=P.x,oz=P.z;P.x=px;P.z=pz;const nr=nearest();P.x=ox;P.z=oz; // E there must reach this machine (not the washer next to the filler)
   if(!(nr&&(st.k==='dose'?nr.t==='dose':nr.t==='st'&&nr.i===ii)))sc+=10}
  if(!best||sc<best.sc)best={px,pz,sc}}
 boxEnd(); // a cap box grab / load still running finishes first (player.js)
 P.vault=null;P.climb=null;P.sj=null;P.vy=0;P.y=0;
 if(best){P.x=best.px;P.z=best.pz}else placePlayer(tg.x,tg.z,false);
 // camera turned a little left of the machine (TUT_AIM), so the machine sits right of centre, clear of the lead (who is
 // left of centre in the over-the-shoulder view), and the card gets the left side of the screen
 C.yaw=Math.atan2(-(tg.x-P.x),-(tg.z-P.z))+TUT_AIM;C.pitch=.2;P.face=C.yaw+Math.PI;TUT.arr=true}
const TUT_AIM=.5;
// a new career's first clock-in (main.js start) starts the tour
// Shift 1 always opens with the tutorial (Justin, Dec 19 2026: "if it's shift 1 it should go right into the tutorial"),
// even if it was finished / skipped before or the career has cash. Backspace still skips it. A tour left mid-way on a
// later shift carries on as before (that path doesn't come through here).
function tutMaybe(){if(TUT.on)return;if(S.shift===1)tutStart()}
// ---------- floor arrows ----------
function tutMeshes(){if(TUT.g)return;const g=TUT.g=new T.Group();scene.add(g);
 const m=new T.MeshBasicMaterial({color:'#ffc21a',transparent:true,opacity:.85,depthWrite:false,toneMapped:false,side:T.DoubleSide});
 const sh=new T.Shape();[[-.42,-.18],[0,.26],[.42,-.18],[.42,-.42],[0,-.02],[-.42,-.42]].forEach(([x,y],k)=>k?sh.lineTo(x,y):sh.moveTo(x,y));sh.closePath();
 const geo=new T.ShapeGeometry(sh);geo.rotateX(-Math.PI/2); // shape +y = world -z (forward)
 for(let k=0;k<5;k++){const c=new T.Mesh(geo,m.clone());c.renderOrder=5;g.add(c);TUT.chev.push(c)}
 const cone=new T.Mesh(new T.ConeGeometry(.42,.9,20),new T.MeshBasicMaterial({color:'#ffc21a',toneMapped:false}));cone.rotation.x=Math.PI;g.add(cone);TUT.mark=cone}
function tutShow(v){if(TUT.g)TUT.g.visible=v}
// ---------- spotlight: the machine's box on screen, the rest dimmed, the card on the side with more room ----------
const _tv=new T.Vector3();
function tutSpot(tg){const dim=TUT.dim,ring=TUT.ring,el=TUT.el;
 if(!tg){dim.hidden=ring.hidden=true;el.style.left=el.style.right=el.style.width='';return}
 if(tg.spot)tg=Object.assign({},tg,tg.spot);
 const sr=$('stage').getBoundingClientRect(),cr=cv.getBoundingClientRect(),W=sr.width,H=sr.height,ox=cr.left-sr.left,oy=cr.top-sr.top;
 let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;const top=tg.top||Math.max(1,tg.y-1.4);
 for(const sx of[-1,1])for(const sz of[-1,1])for(const y of[tg.bot||0,top]){_tv.set(tg.x+sx*tg.hw,y,tg.z+sz*tg.hd).project(cam);if(_tv.z>1)continue;
  const px=ox+(_tv.x+1)/2*cr.width,py=oy+(1-_tv.y)/2*cr.height;x0=Math.min(x0,px);x1=Math.max(x1,px);y0=Math.min(y0,py);y1=Math.max(y1,py)}
 if(x0>x1){dim.hidden=ring.hidden=true;return}
 const cx=Math.max(0,Math.min(W,(x0+x1)/2)),cy=Math.max(0,Math.min(H,(y0+y1)/2)),gw=tg.grow||1,rx=Math.min(W*.22*gw,Math.max(90,(x1-x0)/2*1.1*gw)),ry=Math.min(H*.4*Math.min(gw,1.2),Math.max(90,(y1-y0)/2*1.1*gw));
 dim.hidden=ring.hidden=false;
 dim.style.background=`radial-gradient(ellipse ${rx}px ${ry}px at ${cx}px ${cy}px,rgba(0,0,0,0) 0%,rgba(0,0,0,0) 86%,rgba(0,0,0,.62) 100%)`;
 Object.assign(ring.style,{left:cx-rx*.93+'px',top:cy-ry*.93+'px',width:rx*1.86+'px',height:ry*1.86+'px'});
 // the card: on whichever side of the spotlight has more room, as wide as that room allows (380-520 px)
 const room=Math.max(cx-rx,W-(cx+rx)),w=Math.max(380,Math.min(520,room-48));el.style.width=w+'px';
 if(cx-rx>W-(cx+rx)){el.style.left='24px';el.style.right='auto'}else{el.style.left='auto';el.style.right='24px'}}
// ---------- each frame (main.js loop) ----------
function tutTick(dt){
 if(!TUT.el)return;
 const live=TUT.on&&running&&!MG.on&&!editing&&!(R&&R.smk); // hidden on a smoke break (crew.js)
 if(!live){TUT.el.hidden=TUT.dim.hidden=TUT.ring.hidden=true;tutShow(false);return}
 const st=TUT_STEPS[TUT.k],tg=tutTarget(st);
 let d=0;if(tg){d=Math.hypot(Math.max(Math.abs(P.x-tg.x)-tg.hw,0),Math.max(Math.abs(P.z-tg.z)-tg.hd,0));if(d<=(st.r||REACH+.6))TUT.arr=true}
 // pop-up
 const n=TUT_STEPS.length-2,num=st.k?`${TUT_STEPS.slice(0,TUT.k).filter(s=>s.k).length+1} / ${n} · `:'';
 const title=st.k?(tg?tg.n:st.k):st.t,go=!st.k||TUT.arr;
 const body=!go?`<p>Walk to the <b>${title}</b>: follow the yellow arrows (${Math.max(0,Math.round(d))} m).</p>`:st.k?
  `<p>${st.d}</p><ul class="tc">${st.c.map(([k,t])=>`<li><kbd>${k}</kbd><span>${t}</span></li>`).join('')}</ul>`:`<p>${st.x}</p>`;
 const foot=go?`<kbd>Enter</kbd>${TUT.k===TUT_STEPS.length-1?'Finish':TUT.k?'Next machine':'Start the tour'}`:'';
 const sig=TUT.k+'|'+body+'|'+foot;
 if(sig!==TUT.sig){TUT.sig=sig;TUT.el.innerHTML=`<h3><span>Tutorial ${num}</span>${title}</h3>${body}<div class="tf">${foot}<span class="sk"><kbd>Backspace</kbd><button type="button" id="tutSkip">Skip tutorial</button></span></div>`}
 // every card is big (Justin, Dec 19 2026). Welcome and the last card: centred over a dimmed screen. Machine cards: to
 // one side of the machine, the rest dimmed, a spotlight and a yellow ring on the machine (tutSpot)
 TUT.el.classList.add('big');TUT.el.classList.toggle('side',!!tg);TUT.el.hidden=false;tutSpot(tg);
 // arrows
 tutMeshes();if(!tg){tutShow(false);return}tutShow(true);
 const dx=tg.x-P.x,dz=tg.z-P.z,l=Math.hypot(dx,dz)||1,ux=dx/l,uz=dz/l,a=Math.atan2(-ux,-uz),t=performance.now()/1000;
 TUT.chev.forEach((c,k)=>{const s=1.3+k*1.1,on=!TUT.arr&&s<d-.3;c.visible=on;if(!on)return;
  c.position.set(P.x+ux*s,.04,P.z+uz*s);c.rotation.y=a;c.material.opacity=.35+.55*Math.max(0,Math.sin(t*5-k*.9))});
 TUT.mark.position.set(tg.x,tg.y+.25*Math.sin(t*3.2),tg.z);TUT.mark.rotation.y=t*1.5}
// ---------- the pop-up, keys ----------
{for(const [k,id] of[['dim','tutDim'],['ring','tutRing']]){const d=document.createElement('div');d.id=id;d.hidden=true;$('stage').appendChild(d);TUT[k]=d}
 const el=document.createElement('div');el.id='tut';el.className='hud box tut';el.hidden=true;el.setAttribute('aria-live','polite');$('stage').appendChild(el);TUT.el=el;
 el.addEventListener('pointerdown',e=>{if(e.target.id==='tutSkip'){e.stopPropagation();e.preventDefault();tutEnd()}})}
function creatorSet(on){creator=on;try{localStorage.setItem(CKEY,on?'1':'0')}catch(e){}
 if(!on)S=loadCareer(); // back to the real, saved career (anything bought in creator mode was never saved)
 say(on?'🛠 Creator mode ON: no write-ups, no firing, upgrades free, nothing saved.':'Creator mode off. Career back to your saved one.');
 if(!running&&!$('ov').hidden){if($('card').dataset.v==='intro')intro();else if($('shop'))shop()}}
addEventListener('keydown',e=>{
 if(e.ctrlKey&&e.altKey&&!e.repeat&&e.code==='KeyC'){e.preventDefault();creatorSet(!creator);return}
 if(e.ctrlKey&&e.altKey&&!e.repeat&&e.code==='KeyT'&&creator){e.preventDefault();try{localStorage.removeItem(TKEY)}catch(x){}tutStart();say('🛠 Tutorial restarted.');return}
 if(!TUT.on||!running||MG.on||(R&&R.smk)||e.repeat||/INPUT|TEXTAREA/.test(e.target.tagName))return;
 if(e.key==='Enter'){const st=TUT_STEPS[TUT.k];if(!st.k||TUT.arr){e.preventDefault();tutNext()}}
 else if(e.key==='Backspace'){e.preventDefault();tutEnd()}});
