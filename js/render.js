// Shift Lead 6/7: draws each frame, the HUD, minimap and layout map, radio log
// ---------- render ----------
const clr={ok:'#3ddc84',jam:'#ff4a3d',drift:'#ffc21a',idle:'#9aa3ad'};
let tm=0;
// light one lamp of a stack light (stackLight in parts.js): k = 'g' / 'a' / 'r' or null (all off); blink = that lamp is
// in the off half of its flash; also = a second lamp that stays lit (the decapper: down AND bin full)
function setStack(L,k,blink,also){for(const q of['g','a','r'])L[q].color.set(SLC[q][(q===k&&!blink)||q===also?0:1])}
// name tags fade in within a few metres of the lead (d = metres to the machine's footprint) and out again
const _v3=new T.Vector3();
// ---------- the washer's insides (Justin, Dec 18 2026: index cycle, game.js washSim) ----------
// Up to 21 rows of 12 jugs (20 inside + the one on the discharge table), plus the row coming in: drawn as instanced
// meshes (one per look: clean, chemical wash tint, chemical rinse tint, defect red), seen through the washer window. Each jug has a
// thin stainless spray lance over it that drops into its neck while the rows stand still and sprays, and lifts while the
// washer indexes.
const WB_N=WCOLS*(WROWS+2),WB_S=.88; // jugs drawn a little smaller than on the belt, so 12 fit across the washer
let wDraw=null;
function washDraw(){if(wDraw)return wDraw;const mk=(g,m)=>{const im=new T.InstancedMesh(g,m,WB_N);im.count=0;im.frustumCulled=false;scene.add(im);return im};
 const lanceG=new T.CylinderGeometry(.01,.01,.75,6);lanceG.translate(0,.375,0);const spG=sprayG.clone();spG.rotateX(Math.PI);spG.translate(0,-.17,0);
 wDraw={b:{e:mk(bGeo,bMat.e),chemW:mk(bGeo,bMat.chemW),chemR:mk(bGeo,bMat.chemR),bad:mk(bGeo,bMat.bad)},lance:mk(lanceG,M.steel),spray:mk(spG,sprayM)};return wDraw}
const _wm=new T.Matrix4(),_wq0=new T.Quaternion(),_ws=new T.Vector3(),_wp=new T.Vector3();
function drawWasher(moving){const d=washDraw(),w=R&&R.wsh,cnt={e:0,chemW:0,chemR:0,bad:0};let nl=0,ns=0;
 if(w){const o=at(wIn()),a=washerAxis(pos),ox=wx(o[0]),oz=wz(o[1]),secL=wLen()/WASH.length;
  // lances: down while the rows stand still, up while it indexes (they ease down over a third of a second)
  const dn=w.ph==='idx'?0:Math.min(1,w.since/.35),spray=moving&&dn>.9;
  const put=(b,inRow)=>{const x=ox+a[0]*b.wx-a[1]*b.wz,z=oz+a[1]*b.wx+a[0]*b.wz,sec=Math.floor(b.wx/secL);
   const k=b.d?'bad':sec===1?'chemW':sec===2?'chemR':'e';_ws.setScalar(WB_S);_wm.compose(_wp.set(x,1.03,z),_wq0,_ws);d.b[k].setMatrixAt(cnt[k]++,_wm);
   if(inRow&&b.wx>0){_ws.setScalar(1);_wm.compose(_wp.set(x,1.55+.32*(1-dn),z),_wq0,_ws);d.lance.setMatrixAt(nl++,_wm);
    if(spray){_ws.set(1+.3*Math.sin(tm*31+nl),.8+.4*Math.sin(tm*23+nl*2),1+.3*Math.cos(tm*27+nl));_wm.compose(_wp.set(x,1.55,z),_wq0,_ws);d.spray.setMatrixAt(ns++,_wm)}}};
  w.rows.forEach(row=>{if(row)for(const b of row)put(b,true)});
  if(w.load)for(const b of w.load)put(b,false);
  for(const b of w.out)put(b,false)}
 for(const k in d.b){d.b[k].count=cnt[k];d.b[k].instanceMatrix.needsUpdate=true}
 d.lance.count=nl;d.lance.instanceMatrix.needsUpdate=true;d.spray.count=ns;d.spray.instanceMatrix.needsUpdate=true}
// what the washer is doing, for its name tag and its panel screen
// (Justin, Dec 18 2026: no row count or cycle time on screen any more; the washer still cycles the same.)
// washDown(): a chemical tank ran empty and the washer stopped (game.js) until it's dosed
const washTxt=()=>{const w=R.wsh;return washDown()?'STOPPED · tank empty · E to dose':w.ph==='wait'?(w.why==='in'?'Waiting for bottles':'Outfeed full · filler busy'):'Running'};
function drawWashScreen(sc){const w=R&&R.wsh,dn=!!w&&washDown(),key=w?(dn?'down':'')+w.ph+w.why+Math.floor((w.ph==='idx'?w.t:w.ph==='wait'?0:w.t+W_IDX)/WASH_T*24):'-';if(sc.key===key)return;sc.key=key;
 const g=sc.c.getContext('2d'),W=sc.c.width,H=sc.c.height,wait=w&&w.ph==='wait',col=!w?'#5a6570':dn?'#ff3b2f':wait?'#ffb21a':'#36ff7a';
 g.fillStyle='#071016';g.fillRect(0,0,W,H);g.fillStyle='#8fd8e4';g.font='700 26px Barlow, Arial, sans-serif';g.textAlign='left';g.fillText('WASHER',14,32);
 g.textAlign='center';g.fillStyle=col;g.font='700 38px Barlow, Arial, sans-serif';
 g.fillText(!w?'READY':dn?'STOPPED':wait?(w.why==='in'?'WAITING FOR BOTTLES':'OUTFEED FULL'):w.ph==='idx'?'INDEXING':'RUNNING',W/2,98);
 g.font='600 20px Barlow, Arial, sans-serif';g.fillStyle='#b8c4cc';g.fillText(!w?'':dn?'Chemical Tank Empty: Dose It To Restart':wait?(w.why==='in'?'Infeed Eye Clear: Not Enough Bottles Queued':'Discharge Table Still Full'):'Pre · Chemical Wash · Chemical Rinse · Ozone',W/2,130);
 // cycle bar
 const f=!w||wait||dn?0:Math.min(1,(w.ph==='idx'?w.t:w.t+W_IDX)/WASH_T);g.fillStyle='#1d2a33';g.fillRect(14,H-30,W-28,14);g.fillStyle=col;g.fillRect(14,H-30,(W-28)*f,14);
 sc.t.needsUpdate=true}
function fadeTag(sp,d,dt){const tg=d<3.5?1:d>5.5?0:(5.5-d)/2,m=sp.material;m.opacity+=(tg-m.opacity)*Math.min(1,dt*6);sp.visible=m.opacity>.02}
// night shift (Justin, Dec 20 2026): 18 = 6 PM clock-in, 30 = 6 AM the next morning (setDay wraps past 24)
const SHIFT_H0=18;
const hourNow=()=>INTRO.on?INTRO.h:TITLE.on?TITLE_H:R?SHIFT_H0+Math.min(R.t,LEN)/LEN*12:SHIFT_H0;
function render(dt){
 tm+=dt;
 fit(); // resize the canvas (if the window changed) right before drawing, so a resize never leaves an empty frame
 if(typeof balerCarry==='function')balerCarry(player); // baler.js: an armful of reject jugs instead of the cap box
 peopleTick(dt); // people.js: knees, elbows, the waist, and the optional worker model following the rig
 if(MG.view){mgRender();return} // in a machine close-up (minigame.js)
 // camera: look direction from yaw/pitch
 const cp=Math.cos(C.pitch),dx=-Math.sin(C.yaw)*cp,dy=-Math.sin(C.pitch),dz=-Math.cos(C.yaw)*cp;
 const fp=C.fp&&!(R&&R.smk)&&!INTRO.on; // (the opening scene, intro.js: always shows the lead) on a smoke break (crew.js) the camera is always third person, so you see the lead smoke
 player.visible=!fp;
 {const fv=fp?SET.fov:55;if(cam.fov!==fv){cam.fov=fv;cam.updateProjectionMatrix()}} // first-person field of view: pause menu slider (SET.fov)
 if(fp){cam.position.set(P.x,P.y+(GLB.ok?GLB_H*.94:1.72),P.z)} // eye height: the loaded worker is taller (people.js GLB_H)
 else{
  // pivot just over the right shoulder; camera sits behind it, pulled in if a machine or wall is in the way
  // shoulder offset eases toward 0 if the shoulder point is inside something, so the camera never jumps
  // (centred while the lead works the side door on a smoke break, so the camera follows straight through the doorway)
  const wantSh=(typeof doorCam==='function'&&doorCam())||camBlocked(P.x+Math.cos(C.yaw)*1.15,P.z-Math.sin(C.yaw)*1.15,P.y+2.1)?0:1.15;
  C.sh=C.sh===undefined?wantSh:C.sh+(wantSh-C.sh)*Math.min(1,dt*8);const sh=C.sh;
  const px=P.x+Math.cos(C.yaw)*sh,py=P.y+2.1,pz=P.z-Math.sin(C.yaw)*sh;
  let want=C.dist;
  for(let s=.3;s<=C.dist;s+=.15)if(camBlocked(px-dx*s,pz-dz*s,py-dy*s)){want=Math.max(.3,s-.3);break}
  C.cur=want<C.cur?want:C.cur+(want-C.cur)*Math.min(1,dt*5);
  cam.position.set(px-dx*C.cur,Math.max(.35,py-dy*C.cur),pz-dz*C.cur);
 }
 cam.lookAt(cam.position.x+dx,cam.position.y+dy,cam.position.z+dz);
 if(INTRO.on)introCam(); // the opening scene's own camera shots (intro.js)
 else if(TITLE.on)titleCam(); // the start screen: aerial view over the parking lot (intro.js)
 // the lead fades see-through when the camera is pulled in close, so you can see past them
 if(!fp){const op=INTRO.on?1:Math.max(.22,Math.min(1,(C.cur-1.2)/1.8));if(op!==P.op){P.op=op;player.traverse(o=>{if(o.material){const tr=op<1;if(o.material.transparent!==tr){o.material.transparent=tr;o.material.depthWrite=!tr;o.material.needsUpdate=true}o.material.opacity=op}})}}
 // belts
 const moving=running&&!editing&&R;
 updateBelts(dt,!!moving);anims.forEach(f=>f(dt,!!moving)); // chain sections + photo eyes, moving machine parts (parts.js / machines.js)
 // stations
 stObj.forEach((o,i)=>{
  const s=ST[i],st=R?R.st[i]:{state:'ok',need:0,fix:0};
  let state='ok',txt='Running';
  if(st.state==='trip'){state='jam';txt=s.k==='rej'?'LANE BACKED UP · press E':s.wash?'STOPPED · dose · E':'TRIPPED · press E'}
  // reject lane (Justin, Dec 18 2026): no warning for the odd reject; the amber warning starts at REJ_WARN (3) bottles
  else if(s.k==='rej'&&R){const n=R.lane.length;if(n>=REJ_WARN){state='drift';txt=`${n}/${LANE} uncapped · E`}else txt=n?`${n}/${LANE} in the lane · E`:'Lane empty'}
  else if(s.k==='cap'&&R&&R.caps<=0){state='drift';txt='NO CAPS · load hopper'}
  else if(st.state==='jam'){state='jam';txt=`DOWN · ${st.need-st.fix} to fix`}
  else if(st.state==='drift'){state='drift';txt=s.k==='sniff'?(st.purge>0?`Purging · ${Math.ceil(st.purge)}s`:'Needs purge · E'):`Out of cal · ${st.need-st.fix}`}
  else if(R&&stopped(i)){state='drift';txt='Stopped · reject lane backed up'}
  else if(R&&s.k==='decap'&&R.scrap>=60){state='drift';txt=`Scrap bin ${Math.round(R.scrap)}%${R.scrap>100?' OVERFLOWING':''} · E`}
  else if(R&&s.k==='sniff'&&R.sbin>=SBIN/2){state='drift';txt=`Reject bin ${binPct('sniff')}%${R.sbin>SBIN?' OVERFLOWING':''} · E`}
  else if(R&&(s.k==='chem'||s.k==='rinse')&&R[s.k==='chem'?'chemW':'chemR']<=0){state='jam';txt='TANK EMPTY · washer stopped · E'} // red: the washer stops until it's dosed (Justin, Dec 18 2026)
  else if(R&&(s.k==='chem'||s.k==='rinse')&&R[s.k==='chem'?'chemW':'chemR']<DOSE_LOW){state='drift';txt='Tank low · E to dose'}
  else if(R&&s.wash)txt=washTxt();
  const c=clr[state],blink=(state==='jam'||state==='drift')&&Math.floor(tm*3)%2;
  // status lights (Justin, Dec 2026): the small stack light up top and the eye-level lamp on the control panel. Green =
  // running, amber (flashing) = needs you (purge, lane filling, bin full, tank low), red (flashing) = down. The
  // decapper shows red when it's down and amber when its scrap bin is full, both at once if need be.
  const binFull=!!R&&((s.k==='decap'&&R.scrap>=100)||(s.k==='sniff'&&R.sbin>=SBIN)),down=state==='jam',warn=state==='drift'||binFull;
  setStack(o.stack,down?'r':warn?'a':state==='ok'?'g':null,blink,down&&binFull?'a':null);
  if(o.panel)o.panel.color.set(state==='idle'?'#222':blink?'#222':down?SLC.r[0]:warn?SLC.a[0]:SLC.g[0]);
  // name tag: fades in when you walk within a few metres (Justin: hidden otherwise); the alert icon shows from anywhere
  const ed=Math.hypot(Math.max(Math.abs(P.x-o.cx)-o.hw,0),Math.max(Math.abs(P.z-o.cz)-o.hd,0));
  fadeTag(o.lab,ed,dt);if(o.big)fadeTag(o.big,Math.min(...WASH.map(j=>{const q=stObj[j];return Math.hypot(Math.max(Math.abs(P.x-q.cx)-q.hw,0),Math.max(Math.abs(P.z-q.cz)-q.hd,0))})),dt);
  const al=down?'r':warn?'a':null;o.alert.visible=!!al&&running&&!editing;if(al){o.alert.material=alertMat[al];const k=.045*(1+.12*Math.sin(tm*6));o.alert.scale.set(k,k,1)}
  // scrap caps piling up in the decapper's three yellow bins (heaped over the rim once overflowing; the spill on the floor is in mDecap)
  if(o.scrapFill){const sc=R?R.scrap:0,h=.78*Math.min(sc,100)/100+(sc>100?.08:0),n=Math.min(1,sc/15);
   const hb=Math.min(h,.78); // the dark block under the heap never rises past the rim (only caps heap over it)
   o.scrapFill.forEach(f=>{f.g.position.y=.06+h;f.body.visible=hb>.01;if(f.body.visible){f.body.scale.y=hb;f.body.position.y=hb/2-h}
    const c=Math.ceil(f.n*n);if(f.im.count!==c){f.im.count=c;f.im.instanceMatrix.needsUpdate=true}})}
  // a pulled cap slides out of the decapper's side slot and down the chute into the bins each time the bin level rises
  // then it tumbles off the wide chute into one of the three bins (they fill together)
  // caps let go by claw k fall onto the side chute, slide down it and drop into bin k (one per cap pulled)
  if(o.chute){const ch=o.chute,sc=R?R.scrap:0;
   if(ch.last>=0&&sc>ch.last){const n=Math.min(3,Math.round((sc-ch.last)/SCRAP_CAP)),ks=R.dc&&R.dc.caps?[0,1,2].filter(k=>R.dc.caps[k]):[];
    for(let j=0;j<n;j++){const c=ch.caps.find(x=>!x.go);if(c){c.t=-j*.06-.0001;c.k=ks.length?ks[j%ks.length]:Math.floor(Math.random()*3);c.go=1}}}ch.last=sc;
   ch.caps.forEach(c=>{if(!c.go){c.m.visible=false;return}c.t+=dt;if(c.t<0){c.m.visible=false;return}c.m.visible=true;const a=ch.as[c.k],b=ch.bs[c.k];
    if(c.t<.5){const f=c.t/.5;c.m.position.lerpVectors(a,b,f);c.m.position.y-=.18*Math.sin(Math.PI*f);c.m.rotation.x=f*6}
    else{const f=Math.min(1,(c.t-.5)/.3),tg=ch.bins[c.k];c.m.position.lerpVectors(b,tg,f);c.m.position.y=b.y+(tg.y-b.y)*f*f;c.m.rotation.z=f*4;if(f>=1){c.t=-1;c.go=0}}})}
  // washer chemical tanks: the coloured ring round the top of the tank is its level light (Justin, Dec 2026): green
  // when full, yellow when getting low (under 35%, when the prompts say "low"), red (blinking) when empty (under 8%,
  // the bottles come out as defects)
  if(o.tank){const lv=R?R[s.k==='chem'?'chemW':'chemR']:100,q=lv<=0?'r':lv<35?'a':'g',off=q==='r'&&Math.floor(tm*3)%2;
   o.tank.color.set(off?'#3a0c0a':SLC[q][0]);
   if(o.tankFill){const f=Math.max(.02,lv/100);o.tankFill.scale.y=f;o.tankFill.position.y=o.tankFill.userData.y0+o.tankFill.userData.h*f/2}} // the sight tube down the tank's front: fills to the level
  // the washer's control panel screen: running / waiting for bottles / outfeed full, and how far through its cycle
  if(o.wscr)drawWashScreen(o.wscr);
  if(o.big&&o.big.visible)setLabel(o.big,'WASHER',R?washTxt():'4 sections','#29c4d6');
  // the Dose station's two lamps (one per chemical tank): blink amber while that tank is low
  if(o.doseL)['chemW','chemR'].forEach((k,j)=>{const low=!!R&&R[k]<DOSE_LOW;o.doseL[j].color.set(low?(Math.floor(tm*3)%2?'#33240a':SLC.a[0]):SLC.g[0])});
  o.ring.visible=state==='jam';o.ring.material.opacity=.5+.4*Math.sin(tm*6);
  o.sel.visible=selected===i;
  if(o.lab.visible)setLabel(o.lab,s.n,txt,c);
  // the bottles in the robot's drop zone (unload) / pick zone (load): two lanes of 4 beside each other
  if(o.zone)drawZone(o.zone,s.k==='load',dt);
 });
 // the robot arms, racks and forklifts move in sim() (game.js)
 fans.forEach(f=>f.rotation.y+=dt*.9); // big ceiling fans
 drawWatchers(dt);
 // outdoors: sky follows the camera; sun, sky colours and scenery follow the shift clock
 sky.position.copy(cam.position);setDay(hourNow());
 // overhead cap conveyor + bulk hopper level
 if(capFeed){const f=capFeed,feeding=moving&&R&&R.caps>0&&!stopped(IX.cap);if(feeding)f.ph=(f.ph+dt*.12)%1;
  f.caps.forEach((c,k)=>{const t=(k/f.caps.length+f.ph)%1;c.visible=!R||R.caps>k*8;c.position.set(f.ax+(f.bx-f.ax)*t,f.y,f.az+(f.bz-f.az)*t)})}
 const hop=props.find(p=>p.kind==='hopper');
 if(hop&&R){const lv=R.caps/100;hop.g.userData.fill.scale.set(.3+.7*lv,Math.max(.02,lv),.3+.7*lv);hop.g.userData.fill.position.y=1.95+.6*lv;
  setLabel(hop.g.userData.lab,'Bulk cap hopper',`${Math.round(R.caps)}% · load caps here`,R.caps<DOSE_LOW?'#ffc21a':'#c9a16a')}
 // hopper indicator light: green when full enough, amber when getting low (under 35%, when the prompts say "low"), red
 // (blinking) when empty
 if(hop){const cp=R?R.caps:100;setStack(hop.g.userData.stack,cp<=0?'r':cp<35?'a':'g',cp<=0&&Math.floor(tm*3)%2)}
 props.forEach(p=>{const bx=p.g.userData.boxes;if(bx&&R)bx.forEach((b,k)=>{const v=k<R.boxes||(typeof JK!=='undefined'&&JK.full);if(b.visible!==v){b.visible=v;sun.shadow.needsUpdate=true}})}); // cap boxes left on the pallet (all of them on the new pallet riding in on the jack, crew.js JK.full)
 props.forEach(p=>{const L=p.g.userData.lab;if(L)fadeTag(L,Math.hypot(Math.max(Math.abs(P.x-p.x)-1.1,0),Math.max(Math.abs(P.z-p.z)-1.1,0)),dt)});
 // bottles
 let n=0;
 const rn=inN(IX.rej),sn=inN(IX.sniff);
 if(R)for(const b of R.b){const [x,y]=at(b.s),m=bottleMesh(n++);m.visible=true;m.position.set(wx(x),1.03,wz(y));m.rotation.set(0,0,0);
  if(b.off>0){m.position.x+=rn[0]*b.off;m.position.z+=rn[1]*b.off} // sliding off the reject lane's head onto the belt
  // sniffer kicker: pushed sideways off the belt (toward the inside of the loop), tipping over and dropping into the bin
  // (it ends up lying where its jug shows in the bin: machines.js mSniff)
  if(b.ko>0){const f=Math.min(1,b.ko),sm=v=>{v=Math.max(0,Math.min(1,v));return v*v*(3-2*v)},d=.565*sm(f/.75),dn=sm((f-.35)/.65),ty=.18+(Math.min(R.sbin,SBIN)>>2)*.27; // a full bin: it lands on top of the pile and rolls off onto the floor (mSniff overflow)
   m.position.x+=sn[0]*d;m.position.z+=sn[1]*d;m.position.y-=(1.03-ty)*dn;_v3.set(sn[1],0,-sn[0]);m.quaternion.setFromAxisAngle(_v3,Math.PI/2*dn);m.scale.setScalar(1-.15*dn)}
  // a jug that is already a defect shows red once it's past the visual window (Justin: a clear cue; before the window
  // the smell / debris is the window's own job)
  const bad=!!b.d&&b.s>pp[IX.vis]+1;if(bad&&!(b.ko>0)&&!(b.off>0))m.userData.bb=b; // a red jug on the belt can be grabbed with the crosshair (player.js grabBad)
  m.material=bad?(b.full?bMat.fBad:bMat.bad):b.full?bMat.f:(b.dirty&&!b.d&&b.s<pp[IX.vis]+1)?bMat.dirty:bMat.e;
  m.userData.cap.visible=!!b.cap||!!b.old;m.userData.cap.material=b.cap?bMat.cap:bMat.oldCap} // new white cap / old return cap (until the decapper's claws pull it)
 drawWasher(!!moving&&!washDown()); // the rows inside the washer (instanced); no spray while it's stopped
 // inside the leak tester and the filler: the infeed belt, the bottles sliding across, the plate, the outfeed
 if(R)for(const mi of[IX.leak,IX.fill]){const m=R.mc[mi],o=stObj[mi]&&stObj[mi].slot;if(!m||!o)continue;
  const xOf=L=>L<=1?o.xi*(1-L):o.xo*(L-1);
  const lead=b=>b.mL===0&&b.mz<-SLOT_END?1-(b.mz+SLOT.HL)/SLOT.LEAD:b.mL===2&&b.mz>SLOT_END?2-(b.mz-SLOT_END)/SLOT.LEAD:b.mL; // the angled lead-in / lead-out
  for(const b of[...m.inf,...(m.pushNew||[]),...(m.pushOld||[]),...(m.plate||[]),...m.out]){const q=bottleMesh(n++);q.visible=true;q.rotation.set(0,0,0);
   _v3.set(xOf(lead(b)),1.03,b.mz);
   q.position.copy(_v3.applyMatrix4(o.fg.matrixWorld));q.material=b.d&&mi===IX.fill?(b.full?bMat.fBad:bMat.bad):b.full?bMat.f:bMat.e;q.userData.cap.visible=!!b.cap||!!b.old;q.userData.cap.material=b.cap?bMat.cap:bMat.oldCap}}
 // the reject lane: kicked bottles roll down it to their spot (x.v, metres along the lane: game.js); capped ones waiting
 // to go back (R.back) stand at the top of the lane, by the belt
 const rl=stObj[IX.rej]&&stObj[IX.rej].lane;
 if(R&&rl){R.lane.forEach(x=>{const m=bottleMesh(n++);m.visible=true;m.rotation.set(0,0,0);m.position.copy(_v3.set(0,.003,x.v===undefined?0:x.v).applyMatrix4(rl));m.material=bMat.f;m.userData.cap.visible=false});
  R.back.forEach((x,k)=>{const m=bottleMesh(n++);m.visible=true;m.rotation.set(0,0,0);m.position.copy(_v3.set(0,.003,.05+k*.36).applyMatrix4(rl));m.material=bMat.f;m.userData.cap.visible=true;m.userData.cap.material=bMat.cap})}
 // reject jugs spilled off the end of the full lane (game.js spillJug): they fly from the lane's head over the queued
 // ones, tumbling, and land on the floor round its end, standing or tipped on their side (t: 0..1 through the flight)
 if(R)for(const q of R.spill){const m=bottleMesh(n++),f=q.t,e=f*f*(3-2*f);m.visible=true;m.material=q.d?bMat.fBad:bMat.f;m.userData.cap.visible=false;
  const lie=q.tip?(f<1?Math.PI/2*e:Math.PI/2):Math.sin(Math.PI*f)*.7;
  m.position.set(q.x0+(q.x-q.x0)*e,(q.y0+(0-q.y0)*e)+Math.sin(Math.PI*f)*.55+(q.tip?.163*Math.sin(lie):0),q.z0+(q.z-q.z0)*e);
  m.rotation.set(0,q.ry+f*2.5,lie)}
 for(let i=n;i<pool.length;i++)pool[i].visible=false;
 // fx
 for(let i=fxs.length-1;i>=0;i--){const f=fxs[i];f.t-=dt;if(!f.m){f.m=new T.Mesh(new T.RingGeometry(.3,.5,24),new T.MeshBasicMaterial({color:f.c,transparent:true,side:T.DoubleSide}));f.m.rotation.x=-Math.PI/2;f.m.position.set(wx(f.b[0]),1.1,wz(f.b[1]));scene.add(f.m)}
  const k=1+(.5-f.t)*6;f.m.scale.set(k,k,k);f.m.material.opacity=Math.max(0,f.t*2);f.m.position.y+=dt;
  if(f.t<=0){scene.remove(f.m);f.m.geometry.dispose();fxs.splice(i,1)}}
 // the hall lights are steady (the power flicker event is gone, Justin); the fill light follows the day cycle (setDay)
 hemi.intensity=hemi.userData.base||.75;
 drawMain(); // with bloom when it loaded (parts.js)
}

// ---------- watcher eyes (plant.js buildWatchers, game.js watchSim) ----------
// The live eye's lids open (snapping shut for a blink now and then) and its ball turns to follow the lead's head; the
// others stay shut, looking straight ahead. Its red lamp is lit while it's live.
const _wq=new T.Quaternion(),_wq2=new T.Quaternion();
function drawWatchers(dt){const e=R&&R.eye;
 watchers.forEach((w,k)=>{const live=!!e&&e.k===k&&running,blink=live&&eyeBlink(),tg=live&&!blink?1.05*e.o:0;
  w.a+=(tg-w.a)*Math.min(1,dt*(blink?30:9));w.up.rotation.x=-w.a;w.lo.rotation.x=w.a;
  _wq.copy(w.ball.quaternion);if(live){w.ball.lookAt(P.x,P.y+1.6,P.z);_wq2.copy(w.ball.quaternion)}else _wq2.identity();
  w.ball.quaternion.copy(_wq).slerp(_wq2,Math.min(1,dt*6));
  w.lamp.material.color.set(live?(Math.floor(tm*2)%2?'#ff2a1a':'#c01508'):'#2a0805')})}

// ---------- robot arm cycle (Justin, Dec 2026) ----------
// Swing to the rack, turn the head 90 degrees so the bottles lie level with the rack holes, slide straight in, grab
// (unload) or let go (load), pull straight out, turn the head back, swing to the belt, dip to put down / pick up.
// A short pause after each move. Poses: yaw (0 = over the belt, PI = facing the rack), R = how far out the wrist
// reaches, y = wrist height (arm space), rot = head turn. The slide-in goes to the rows and layer (back first, then
// front) of the rack's next pass (robotTarget / robotPass in scene.js). The whole cycle takes ARM_T (7.3 s) at 1x, the
// time the line needs for 8 bottles. game.js runs it every sim step (so it keeps going while you're in a close-up).
// The arm moves real bottles. The head has two halves of 4: u.lo (over lane 1 at the belt, the lower row in the rack)
// and u.hi (over lane 2 at the belt, the upper row in the rack); u.n = u.lo + u.hi.
// - UNLOAD: in the rack it grabs front bottles until it holds 8 (row 4 holds only 4 per pass: it goes back in once the
//   back bottles have slid forward). Over the belt it waits until the drop zone (two lanes of 4, R.drop) is empty,
//   then sets the 8 down; game.js runs lane 1 out, then lane 2.
// - LOAD: over the belt it waits until the pick zone (two lanes of 4, R.pick) holds 8, all at their spots, picks them
//   up, and puts them in the rack, going back in until the head is empty.
// The head always lines up with real rows (headPlan in scene.js) and stops with its cups at the rack's front edge
// (ARM_IN); it never pushes into the rack. The bottles it holds reach into the holes.
// Clearance (Justin, Dec 2026): the head swings over to the rack ARM_SAFE above the rows it's going to, then turns the
// bottles level while it lowers onto them, so hanging bottles never dip into the rack conveyor's rollers; over the belt
// it dips just far enough for the bottles to touch down (ARM_DIP), never into the belt.
// The head also turns about its vertical axis (u.B.hy at the belt, 0 at the rack) to line its 4x2 grid up with the two
// lanes, whichever way they run (machines.js mRobot); the two-link arm follows the wrist (armIK).
// No clipping (Justin, Dec 2026): the path was rebuilt so the head, the arm and the bottles never pass through the
// robot's own base, the zone's rails and frames, or the rack:
// - Travel height: the head never swings lower than over the belt (u.B.y), so hanging bottles clear the pedestal, the
//   arm's base and the drop / pick zone rails. The head turns its bottles level up there (TH), above everything, and
//   only then lowers in front of the rack (T) with the bottles already level, pointing at the holes.
// - The head only lines its grid up with the lanes (hy) while the arm is reaching far out over the belt; close to its
//   own base it always lies across the arm, so its ends never sweep through the arm's body.
// - In the rack: the head stops at the face (ARM_IN); the jugs' necks stick out of the face and the rings hold them
//   there, and the jugs it carries are exactly in line with the holes (scene.js HOLE).
// Steps: 0 swing to A (over the rack, upright), 2 turn the bottles level (TH), 3 lower to the rows (T), 5 slide in (I),
// 6 grab / let go, 7 pull out, 9 lift (TH), 10 turn upright (A), 12 swing to the belt (B), 14 dip to set down / pick up.
const ARM_STEPS=[{d:1.0,to:'A'},{d:.12},{d:.45,to:'TH'},{d:.45,to:'T'},{d:.1},{d:.45,to:'I'},{d:.3,act:'rack'},{d:.45,to:'T'},{d:.1},
 {d:.45,to:'TH'},{d:.45,to:'A'},{d:.12},{d:1.0,to:'B'},{d:.12},{d:.55,dip:1,act:'belt'},{d:.15}];
const ARM_BACKIN=3,ARM_AWAY=12,ARM_BELT=14; // step to go back into the rack from, the swing away to the belt, the dip at the belt
// ARM_T: seconds per cycle at 1x. History: 4.6 s (speed batch), 10 s (batch 2: felt much too slow, Justin), now 7.3 s,
// halfway between (cleanup batch): about 66 bottles a minute flat out, ~58 with rack changes. The filler (game.js
// FILL_RATE, 39 a minute) stays the bottleneck. Only the timing changes: the path (and its clearances) is the same, and
// every move still eases in and out.
// Line timing batch (Justin, Dec 18 2026): about 5 s a cycle, so a robot supplies ~96 bottles a minute, a little more than
// the washer's 89. ARM_T is 4.6 s: each rack also costs an extra top-row pass (ARM_BACKIN) and a rack change, and with
// those the unload robot measures ~95 a minute over a shift (at 5 s it measured ~85, less than the washer takes).
// Same path and easing, only faster; the load robot uses the same speed.
const ARM_T=4.6,ARM_SLOW=ARM_T/ARM_STEPS.reduce((a,s)=>a+s.d,0);
const ARM_IN=1.35,ARM_SAFE=.7,ARM_DIP=.4; // ARM_IN: wrist reach when slid in (the rack's face is 1.5 m from the arm; the rings stop just outside it)
function armPose(key,tg,u){const wy=tg.y+HEAD_DROP-1.05,top=Math.max(wy+ARM_SAFE,u.B.y); // wy: wrist height that puts the head's middle level with the target rows
 if(key==='B')return u.B;
 // R .8 in front of the rack: level bottles end .1 m short of its face, the head's ends still clear the arm's body
 if(key==='A')return {yaw:Math.PI,R:.8,y:top,rot:0,hy:0};
 if(key==='TH')return {yaw:Math.PI,R:.8,y:top,rot:Math.PI/2,hy:0};
 if(key==='T')return {yaw:Math.PI,R:.8,y:wy,rot:Math.PI/2,hy:0};
 return {yaw:Math.PI,R:ARM_IN,y:wy,rot:Math.PI/2,hy:0}} // I: slid in up to the rack's face
const armEase=v=>{v=Math.max(0,Math.min(1,v));return v*v*(3-2*v)};
const _ua=new T.Vector3(),_ub=new T.Vector3(),_ue=new T.Vector3(),_us=new T.Vector3(),_z=new T.Vector3(0,0,1);
// lay a link (a box 1 long in z) from A to B
function setLink(m,A,B){m.position.copy(A).add(B).multiplyScalar(.5);_ub.copy(B).sub(A);const L=_ub.length();m.quaternion.setFromUnitVectors(_z,_ub.normalize());m.scale.z=L}
// two-link arm: shoulder -> elbow (kept above the line to the wrist) -> wrist, in the arm's own (turning) space
function armIK(u){const W=u.wristG.position,Rr=-W.z,dy=W.y-SH_Y,d=Math.min(L1+L2-.002,Math.max(Math.abs(L1-L2)+.002,Math.hypot(Rr,dy)));
 const th=Math.atan2(dy,Rr)+Math.acos(Math.max(-1,Math.min(1,(L1*L1+d*d-L2*L2)/(2*L1*d))));
 _ue.set(0,SH_Y+L1*Math.sin(th),-L1*Math.cos(th));_us.set(0,SH_Y,0);
 setLink(u.lower,_us,_ue);setLink(u.upper,_ue,W);u.elbow.position.copy(_ue);u.emot.position.copy(_ue);u.emot.position.x+=.3;
 u.cable.position.copy(u.upper.position);u.cable.quaternion.copy(u.upper.quaternion);u.cable.scale.z=u.upper.scale.z*.9;u.cable.translateY(.16)}
// show the bottles on the head: r=1 is the lower half (u.lo), r=0 the upper half (u.hi)
function showCarry(u){u.n=u.lo+u.hi;u.carry.visible=u.n>0;u.carry.children.forEach((b,k)=>{const c=k>>1,r=k&1;b.visible=c<(r?u.lo:u.hi)})}
// the jugs on the head shrink from belt size to rack size (.85, the size the rack's jugs are drawn) as the head turns them
// level, so they fit the holes and match the jugs already in the rack; the neck stays in the ring
function carryScale(u,rot){const s=1-.15*Math.min(1,Math.max(0,rot/(Math.PI/2)));if(u.cs===s)return;u.cs=s;
 u.carry.children.forEach(b=>{b.scale.setScalar(s);b.position.y=-.08-.6*s})}
const PICK_OK=()=>R.pick.length>=8&&R.pick.every(p=>p.u>=p.e); // both pick lanes hold exactly 4, all at their spots
const lanePos=n=>ZONE.slice(4-n).reverse(); // n bottles set down at a lane's downstream end (front first)
// is the robot's rack there with work in it? (unload: bottles left, load: room left)
function rackWork(load){const r=robotRack(load);return !!r&&(load?r.nFull<RACK_N:r.nRet>0)}
function robotCycle(arm,dt){const u=arm.userData;
 if(!u.cy){u.lo=u.lo||0;u.hi=u.hi||0;u.cy={k:u.load?ARM_BELT:0,t:0,from:{...u.B},cur:{...u.B},tg:robotTarget(u.load,u),acted:false};showCarry(u);armIK(u)} // load starts at the pick-up
 const c=u.cy,st=ARM_STEPS[c.k];
 if(c.t===0){
  // no rack on its slot yet (racks changing over): the arm swings over anyway and waits up at A (.7 m clear of the
  // rack's face, so the rack rolls in under nothing), then aims at the new rack's rows (speeds up rack changes)
  if(c.k===1){if(!rackWork(u.load))return;c.tg=robotTarget(u.load,u)}
  if(c.k===ARM_BELT&&(u.load?!PICK_OK():R.drop[0].length+R.drop[1].length>0))return; // load: wait for 8 in place; unload: wait for an empty drop zone
 }
 c.t+=dt/ARM_SLOW;
 const f=Math.min(1,c.t/st.d),e=armEase(f);
 if(st.to){const to=armPose(st.to,c.tg,u);
  // the swings between the rack and the belt: toward the belt the arm swings round first and only then reaches out and
  // lines the head up with the lanes; back toward the rack it squares the head up and pulls in first, then swings
  const sw=st.to==='B'||(st.to==='A'&&c.k===0);
  for(const k in to){let w=e;
   if(sw&&k==='R')w=st.to==='B'?armEase((f-.25)/.6):armEase(f/.6);
   if(sw&&k==='hy')w=st.to==='B'?armEase((f-.55)/.45):armEase(f/.4);
   if(sw&&k==='yaw')w=st.to==='B'?armEase(f/.8):armEase((f-.15)/.85);
   c.cur[k]=c.from[k]+(to[k]-c.from[k])*w}}
 carryScale(u,c.cur.rot);
 if(st.act&&!c.acted&&f>=(st.dip?.5:1)){c.acted=true;
  if(st.act==='rack')robotPass(u.load,u);
  else if(u.load){u.lo=R.pick.filter(p=>!p.l).length;u.hi=R.pick.length-u.lo;R.pick=[];R.pickWait=1} // pick up the 8 waiting bottles; the infeed waits until the head is clear
  else{R.drop=[lanePos(u.lo),lanePos(u.hi)];R.dropTr++;u.lo=u.hi=0;R.spawn=-.4}     // set 8 down; the lanes start a moment later
  showCarry(u)}
 const dip=st.dip?Math.sin(Math.PI*f)*ARM_DIP:0;
 if(f>=1){c.from={...c.cur};c.t=0;c.acted=false;
  // pulled out of the rack: go back in if the head isn't full (unload) / empty (load) yet and the rack has more
  // (from the pulled-out pose it moves straight up or down to the next rows, the bottles still level)
  if(c.k===7&&(u.load?u.n>0:u.n<8)&&rackWork(u.load))c.k=ARM_BACKIN;else c.k=(c.k+1)%ARM_STEPS.length;
  if(c.k===0&&u.load)R.pickWait=0; // load head lifted clear of the pick zone: restart the infeed
  if(c.k===0||c.k===ARM_BACKIN)c.tg=robotTarget(u.load,u)}
 arm.rotation.y=c.cur.yaw;u.wristG.position.set(0,c.cur.y-dip,-c.cur.R);u.hyG.rotation.y=c.cur.hy;u.head.rotation.x=c.cur.rot;
 armIK(u)} // the links stay joined from the shoulder through the elbow to the wrist

// ---------- robot drop / pick zones ----------
// Two chain belts of 4 side by side with a seam down the middle, under where the head sets down / picks up (zone
// space, machines.js: +x downstream, lane 1 in line with the single lane at z=0, lane 2 beside it at z=-LW). Positions
// come from game.js in map units along the belt from the robot's middle (u); lane 2 angles over its merge / split
// piece (ML) past the lanes. Each lane has its own motor: its chain moves only while its bottles do.
function drawZone(z,load,dt){
 z.m.forEach(m=>m.visible=false);if(!R)return;
 const sm=f=>{f=Math.max(0,Math.min(1,f));return f*f*(3-2*f)};
 const put=(m,u,l,f)=>{m.visible=true;m.position.x=u/20;m.position.z=l?-LW*f:0};
 if(!load)R.drop.forEach((ln,l)=>ln.forEach((u,q)=>put(z.m[l*4+q],u,l,1-sm((u-S0)/ML))));
 else R.pick.forEach((p,k)=>put(z.m[k],p.u,p.l,sm((p.u+S0+ML)/ML)));
 for(let l=0;l<2;l++){const key=load?R.pick.filter(p=>(p.l?1:0)===l).reduce((a,p)=>a+p.u,0):R.drop[l].reduce((a,u)=>a+u,0);
  if(z.prev[l]!==null&&key!==z.prev[l])z.lanes[l].offset.x-=dt*BELT_VIS*SPEEDS[spd]/CHAIN_TILE;z.prev[l]=key}}

// ---------- HUD + 2D maps ----------
function mapSVG(el,interactive){
 const W=120,H=72;
 const d='M'+segs.map(g=>g.a.join(' ')).join('L')+(segs.length?'L'+segs[segs.length-1].b.join(' '):'');
 const rk='M'+rackPath().pts.map(p=>p.join(' ')).join('L'); // fresh, so it follows the robots while you drag them in the editor
 el.innerHTML=(typeof whMapSVG==='function'?whMapSVG():'')+`<path d="${rk}" fill="none" stroke="#2a2f35" stroke-width="38" stroke-linejoin="round"/><path d="${rk}" fill="none" stroke="#5a4a3a" stroke-width="3" stroke-dasharray="4 6"/>`+
  `<path d="${d}" fill="none" stroke="#0b0d10" stroke-width="22"/><path d="${d}" fill="none" stroke="#4b545e" stroke-width="4" stroke-dasharray="10 12"/>`+
  ST.map((s,i)=>{
   // washer sections are drawn edge to edge so the washer reads as one long machine
   let w=W,h=H,rx=10,txt=s.n,fs=19;
   if(s.wash){const hz=washerAxis(pos)[1]===0;w=hz?WSTEP:72;h=hz?72:WSTEP;rx=2;txt=s.short;fs=17}
   if(s.k==='rej'){w=66;h=46;rx=8;txt=s.short;fs=15} // small kicker station on the belt
   // drawn the way the 3D machine lies: box machines are long along their belt (local z), the visual window across its
   // local x. (This used to be the wrong way round, so the decapper looked turned across its belt on the map.)
   else if(!s.wash&&!s.robot){const r=stRot(i),longX=s.k==='vis'?Math.abs(Math.cos(r))>.7:Math.abs(Math.sin(r))>.7;if(!longX){w=H;h=W;fs=15}}
   // editor: a small arrow shows which way bottles run through the machine (its own direction, dirs), and a round
   // button on its corner turns it (main.js rotateSt); the washer gets one arrow and one button for the whole machine
   const dd=dirAt(i),ar=interactive&&(!s.wash||i===WASH[WASH.length-1])?(()=>{const cx=w/2+dd[0]*(w/2-11),cy=h/2+dd[1]*(h/2-11),px=-dd[1],py=dd[0];
    return `<polygon points="${cx+dd[0]*7},${cy+dd[1]*7} ${cx-dd[0]*5+px*7},${cy-dd[1]*5+py*7} ${cx-dd[0]*5-px*7},${cy-dd[1]*5-py*7}" fill="#111" opacity=".75" pointer-events="none"/>`})():'';
   const rot=interactive&&(!s.wash||i===WASH[WASH.length-1])?`<g data-rot="${i}" style="cursor:pointer" transform="translate(${pos[i][0]+w/2-2},${pos[i][1]-h/2+2})"><title>Turn ${s.wash?'the washer':s.n} a quarter turn</title><circle r="15" fill="#fff" stroke="#0b0d10" stroke-width="3"/><text y="7" text-anchor="middle" font-family="Barlow,sans-serif" font-weight="700" font-size="21" fill="#111" pointer-events="none">↻</text></g>`:'';
   return `<g data-i="${i}" transform="translate(${pos[i][0]-w/2},${pos[i][1]-h/2})"><rect width="${w}" height="${h}" rx="${rx}" fill="${s.col}" stroke="#0b0d10" stroke-width="3" class="r"/>${s.wash?`<rect x="4" y="4" width="${w-8}" height="8" fill="${s.band}"/>`:''}${interactive?`<text x="${w/2}" y="${h/2+7}" text-anchor="middle" font-family="Barlow,sans-serif" font-weight="700" font-size="${fs}" fill="#111">${txt}</text>`:''}${ar}</g>${rot}`}).join('')+
  (interactive?(()=>{const a=pos[WASH[0]],b=pos[WASH[WASH.length-1]],hz=washerAxis(pos)[1]===0,x=Math.min(a[0],b[0])-(hz?WSTEP/2:36),y=Math.min(a[1],b[1])-(hz?36:WSTEP/2);
   return `<text x="${x+2}" y="${Math.max(18,y-6)}" font-family="Bungee,sans-serif" font-size="18" fill="#29c4d6">WASHER</text>`})():'')+
  // editor only: a yellow handle on every belt bend; drag it to move the bend
  (interactive?ways.map((g,gi)=>(g||[]).map((p,k)=>`<circle data-w="${gi},${k}" cx="${p[0]}" cy="${p[1]}" r="10" fill="#ffc21a" stroke="#0b0d10" stroke-width="3" style="cursor:grab"/>`).join('')).join(''):'')+
  `<g class="props">${props.map(p=>`<rect x="${p.x*20+500-22}" y="${p.z*20+310-22}" width="44" height="44" rx="6" fill="${p.kind==='hopper'?'#8a96a3':'#c9a16a'}" stroke="#0b0d10" stroke-width="3"/>`).join('')}</g>`+
  watchers.map((w,k)=>`<g class="eye" data-e="${k}" pointer-events="none" transform="translate(${w.x*20+500},${w.z*20+310})"><ellipse rx="17" ry="11" fill="#2a2f35" stroke="#fff" stroke-width="3"/><circle r="6" fill="#555"/></g>`).join('')+
  stairsAll.map(st=>{const a=st.loc(-ST_FOOT),b=st.loc(ST_FOOT);return `<line x1="${a[0]*20+500}" y1="${a[1]*20+310}" x2="${b[0]*20+500}" y2="${b[1]*20+310}" stroke="#ffc21a" stroke-width="16" stroke-dasharray="4 4" pointer-events="none"/>`}).join('')+
  `<circle class="me" r="14" fill="#fff" stroke="#ff7a1a" stroke-width="6"/>`;
}
function drawMaps(){mapSVG($('mini'),false);mapSVG($('ed'),true)}
function clock(){if(!R)return '6:00 PM';const h=SHIFT_H0+Math.min(R.t,LEN)/LEN*12,hh=Math.floor(h),mm=Math.floor((h-hh)*4)*15,h24=hh%24;return `${h24%12||12}:${String(mm).padStart(2,'0')} ${h24>=12?'PM':'AM'}`}
let sigA='',sigP='',sigSel='';
function hud(){
 $('sShift').textContent=S.shift;$('sCash').textContent=creator?'∞':'$'+S.cash;$('sClock').textContent=clock();
 $('creatorTag').hidden=!creator; // creator mode (tutorial.js): unlimited cash, no write-ups
 if(typeof whTick==='function')whTick(); // warehouse (whbuild.js): the minimap follows the lead into it; the shadow camera follows the camera
 for(const el of[$('mini'),$('ed')]){const me=el.querySelector('.me');if(me){me.setAttribute('cx',P.x*20+500);me.setAttribute('cy',P.z*20+310)}
  el.querySelectorAll('[data-i]').forEach(g=>{const i=+g.dataset.i,st=R?R.st[i].state:'ok';g.querySelector('.r').setAttribute('stroke',st==='jam'||st==='trip'?'#ff4a3d':st==='drift'?'#ffc21a':'#0b0d10');g.querySelector('.r').setAttribute('stroke-width',st==='ok'?3:10)})}
 $('xh').style.display=C.lock&&!MG.on?'block':'none';
 const pr=running&&!editing&&!MG.on?promptFor(nearest()):null;
 if(pr!==sigP){sigP=pr;$('prompt').style.display=pr?'block':'none';$('prompt').innerHTML=pr||''}
 if(!R)return;
 const made=Math.floor(R.made);
 $('qTxt').textContent=`${made} / ${R.quota}`;$('qFill').style.width=Math.min(100,R.made/R.quota*100)+'%';$('qFill').style.background=R.made>=R.quota?'var(--grn)':'var(--yel)';
 $('dTxt').textContent=R.def;$('dTxt').style.color=R.def>5?'var(--red)':'';
 $('mTxt').textContent=Math.round(R.morale)+'%';$('mFill').style.width=R.morale+'%';$('mFill').style.background=R.morale<40?'var(--red)':R.morale<65?'var(--yel)':'var(--grn)';
 // write-ups, the live watcher eye, and the write-up notice (game.js watchSim / writeUp)
 {const n=R.wu.length,w=$('wTxt');w.textContent=`${n} / ${WU_FIRE}`;w.style.color=n>=WU_FIRE-1?'var(--red)':n?'var(--yel)':'';
  const eo=$('eyeOn'),ek=R.eye.k>=0&&watchers[R.eye.k];eo.style.display=ek?'block':'none';if(ek)eo.textContent=`👁 Watcher eye open over the ${ek.name}`;
  const wn=$('wu'),note=R.wuNote,key=note?note.n+note.txt:'';if(wn.dataset.k!==key){wn.dataset.k=key;wn.innerHTML=note?`<h3>Write-up ${note.n} / ${WU_FIRE}</h3><p class="wuline">“${note.line}”</p><p>${note.txt}</p>`:''}
  wn.style.display=note?'block':'none';if(note)wn.style.opacity=Math.min(1,note.t/.6);
  for(const el of[$('mini'),$('ed')])el.querySelectorAll('.eye').forEach(g=>{const live=+g.dataset.e===R.eye.k;g.firstChild.setAttribute('fill',live?'#ff3b2f':'#2a2f35')})}
 const r=$('rush');if(R.rush){r.style.display='block';r.textContent=`Rush: ${Math.floor(R.made-R.rush.start)} / ${R.rush.need} · ${Math.ceil(R.rush.left)}s`}else r.style.display='none';
 const c=$('carry');c.style.display=R.carry?'block':'none';c.textContent=R.carry==='caps'?'Carrying caps → load them into the bulk cap hopper':R.carry==='jugs'?'Carrying reject jugs → take them to the baler':'';
 const al=[];
 ST.forEach((s,i)=>{const st=R.st[i];if(st.state==='jam')al.push(`<div class="al">${nm(i)} is down</div>`);if(st.state==='drift')al.push(`<div class="al w">${nm(i)} out of calibration</div>`);if(st.state==='trip')al.push(`<div class="al">${st.leak?TRIP.leakL[1]:TRIP[s.k]?TRIP[s.k][1]:nm(i)+' tripped'}</div>`)});
 if(R.lane.length>=REJ_WARN&&R.st[IX.rej].state!=='trip')al.push(`<div class="al w">Reject lane: ${R.lane.length} bottles</div>`);
 if(R.spill.length)al.push(`<div class="al">${R.spill.length} reject jug${R.spill.length>1?'s':''} on the floor by the lane: pick ${R.spill.length>1?'them':'it'} up (E)</div>`);
 al.push(...whHud()); // warehouse: stock, the trailer at the dock, the outfeed backing up (whHud below, warehouse.js whStatus)
 al.push(...smokeHud()); // smoke break: ready / on break / cool-down, and the lucky streak after one (crew.js)
 // a washer chemical tank ran empty: the washer stops until you dose it (Justin, Dec 18 2026; the alarm: audio.js).
 // The "Washer stopped" line itself comes from the chemical wash section's trip above.
 if(R.chemW<=0)al.push('<div class="al">Chemical wash tank EMPTY. Dose it at the washer</div>');
 if(R.chemR<=0)al.push('<div class="al">Chemical rinse tank EMPTY. Dose it at the washer</div>');
 if(R.wsh.ph==='wait'&&R.wsh.why==='in')al.push('<div class="al w">Washer waiting for bottles</div>');
 if(R.rbin>=RBIN*.75)al.push(`<div class="al ${R.rbin>RBIN?'':'w'}">Reject bucket ${binPct('rbin')}%${R.rbin>RBIN?': OVERFLOWING':''}</div>`);
 if(R.sbin>=SBIN/2)al.push(`<div class="al ${R.sbin>SBIN?'':'w'}">Sniffer reject bin ${binPct('sniff')}%${R.sbin>SBIN?': OVERFLOWING':''}</div>`);
 if(R.caps<=0)al.push('<div class="al">Cap hopper EMPTY: bottles going to reject</div>');
 if(R.scrap>=60)al.push(`<div class="al ${R.scrap>100?'':'w'}">Decapper scrap bin ${Math.round(R.scrap)}%${R.scrap>100?': OVERFLOWING':''}</div>`);
 al.push(`<div class="al ${R.chemW<DOSE_LOW?'w':'g'}">Chemical wash tank ${Math.round(R.chemW)}%</div>`);
 al.push(`<div class="al ${R.chemR<DOSE_LOW?'w':'g'}">Chemical rinse tank ${Math.round(R.chemR)}%</div>`);
 al.push(`<div class="al ${R.caps<DOSE_LOW?'w':'g'}">Cap hopper ${Math.round(R.caps)}%</div>`);
 if(R.ot)al.push('<div class="al w">Overtime</div>');
 const a=al.join('');if(a!==sigA){$('alerts').innerHTML=a;sigA=a}
 let sl='';if(selected>=0){const s=ST[selected],st=R.st[selected];sl=`<b>${nm(selected)}</b> ·${st.state==='trip'?(st.leak?TRIP.leakL[1]:TRIP[s.k]?TRIP[s.k][1]:'tripped'):st.state==='jam'?`down, ${st.need-st.fix} presses to fix`:st.state==='drift'?'out of calibration':'running'} · walk up and press E`}
 if(sl!==sigSel){sigSel=sl;$('sel').style.display=sl?'block':'none';$('sel').innerHTML=sl}
 const p=$('pep');p.disabled=R.pep>0||!running;p.textContent=R.pep>0?`Pep talk in ${Math.ceil(R.pep)}s`:'Pep talk (+15 morale)';
}
// ---------- warehouse HUD lines (Dec 20 2026, warehouse batch) ----------
// m:ss for a countdown in real seconds
const mmss=s=>{s=Math.max(0,Math.ceil(s));return `${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}`};
// The rack outfeed (rackLine.L[5], where the forklift picks the full rack off): how long the rack sitting there has
// waited (sim seconds, R.t), and whether the load robot is held up because of it (its rack on L[2] is full and can't
// roll on). whOut() updates R.whOut {r: the rack, t0: when it arrived, max: the longest wait this shift}.
const WH_OUT_WARN=10;
function whOut(){if(!R||!rackLine||rackLine.R!==R)return null;const o=R.whOut||(R.whOut={r:null,t0:0,max:0}),r=rackHere(rackLine.L[5]);
 if(r!==o.r){o.r=r;o.t0=R.t}const w=r&&r.nFull>0?R.t-o.t0:0;if(w>o.max)o.max=w;
 const lr=rackHere(rackLine.L[2]),stop=!!r&&!!lr&&lr.nFull>=RACK_N&&!slotFree(rackLine.L[3]);
 return {wait:w,stop}}
function whHud(){const o=[],w=typeof whStatus==='function'?whStatus():null,f=whOut();
 if(w){const t=w.trailer;
  o.push(`<div class="al g">🏭 Warehouse: ${w.stock} / ${w.cap} Racks</div>`);
  // every docked trailer (up to 2 at once), soonest to leave first; " · Pulling" while racks are pulled out of storage (FIFO)
  const ts=w.trailers||(t?[t]:[]);
  for(const q of ts)o.push(`<div class="al ${q.left<30?'w':'g'}">🚚 Dock ${q.door}: ${q.n} / ${q.cap} · Leaves In ${mmss(q.left)}${q.mode!=='live'?' · Pulling':''}</div>`);
  if(!ts.length&&w.next!=null)o.push(`<div class="al g">🚚 Next Trailer In ${mmss(w.next)}</div>`)}
 if(f&&f.stop&&f.wait>3)o.push('<div class="al">Outfeed Backed Up: Load Robot Stopped</div>');
 else if(f&&f.wait>WH_OUT_WARN)o.push('<div class="al w">Outfeed Backed Up: Full Rack Waiting For A Forklift</div>');
 return o}
function say(t){if(!R)return;R.log.unshift(`${clock()} — ${t}`);R.log=R.log.slice(0,40);$('log').innerHTML=R.log.map(l=>`<li>${l}</li>`).join('')}
