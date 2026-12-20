// Shift Lead: SLOT JAM mini-game, shared by the LEAK TESTER and the FILLER (framework: minigame.js, template: mg-visual.js).
// Real machines: 12 bottles slide in, a pusher shoves them forward into 12 slots, then the heads come down from the top
// (leak tester: air; filler: fill nozzles). Most jams happen feeding into those 12 slots.
// Close-up: the 12 slots. One or more bottles is wrong: pushed back (not seated), stuck between two slots, or tipped
// over on its side. Click each one to seat it / stand it up. The machine can't restart until every slot is clear.
// Fixed view for both (no turning or tilting since Dec 20 2026); WASD leaves the close-up.
// Filler only: on restart the nozzles come down and blue water fills the jugs (Justin: so you see the fix pay off).
// Difficulty: more problems on later shifts (and when chat caused the jam); short pushes get subtler from shift 3.
{
const N=12,PITCH=.46,S6=1.15;
const PROF=[[0,0],[.15,0],[.155,.02],[.155,.14],[.148,.16],[.155,.18],[.155,.3],[.148,.32],[.155,.34],[.155,.42],[.1,.5],[.045,.54],[.045,.6],[.04,.6]];
const R6=.155*1.05*S6,H6=.6*S6,FULL=.44*S6; // body radius, height, water level when full
const GL='#cfe6f7',JAM={short:1,between:1,tipped:1};
const rr=(a,b)=>a+Math.random()*(b-a);
const baseGeo=new T.LatheGeometry(PROF.map(p=>new T.Vector2(p[0]*1.05*S6,p[1]*S6)),40);MG.keep.add(baseGeo); // shared: never disposed between close-ups
const waterGeo=new T.CylinderGeometry(R6*.9,R6*.9,1,24);waterGeo.translate(0,.5,0);MG.keep.add(waterGeo);       // water column, base at 0, scaled to the level
const slotX=k=>(k-(N-1)/2)*PITCH;
const ID=new T.Quaternion();
const ease=t=>t<0?0:t>1?1:t*t*(3-2*t);
function seat(x){x.anim={t:0,p0:x.mesh.position.clone(),q0:x.mesh.quaternion.clone()};x.prob=null;x.fixed=1}
const jamsLeft=g=>g.b.filter(x=>JAM[x.prob]).length;
const leaksLeft=g=>g.b.filter(x=>x.prob==='leak'&&!x.pull).length;
// the big yellow restart button (#mgGo; green until Justin asked for yellow, Dec 20 2026): a click restarts once the slots are clear (same as Enter)
let GO=null;
function goEl(){if(GO)return GO;GO=$('mgGo');
 GO.addEventListener('pointerdown',e=>e.stopPropagation());
 GO.addEventListener('click',e=>{e.stopPropagation();const g=MG.game;stage.focus();
  if(!MG.on||MG.phase!=='play'||!g||!g.go||g.fillT!==null)return;g.go.t=.18;
  if(g.leak?leaksLeft(g)===0:jamsLeft(g)===0){g.msg='';mgFinish()}else{g.msg=g.leak?'Pull the leaker first.':'Clear the jams first.';mgPanel()}});
 return GO}
// fit the close-up into the space above the bottom panel at any window size (Justin's 1280x720 window: the panel covered
// the front of the slots and the button). Measures the heads bar's top and the yellow pusher bar's front in the normal
// view, then shrinks / lifts the picture with a view offset so both sit above the panel with room for the button under
// them. g.go.y = where the button goes (px from the stage's top). Clicks still line up (the raycaster uses the same view).
const VT=new T.Vector3();
function fitView(g){const c=g.cam,W=stage.clientWidth,H=stage.clientHeight;if(!W||!H)return;
 c.clearViewOffset();c.aspect=W/H;c.updateProjectionMatrix();c.updateMatrixWorld();
 const py=(x,y,z)=>(1-VT.set(x,y,z).project(c).y)/2*H,yt=py(0,1.42,-.02),yb=py(0,0,1.06); // top of the heads bar, front of the pusher bar
 const pn=$('mg'),pt=pn.hidden?H:pn.offsetTop,hf=pt-(goEl().offsetHeight||100)-14,m=8; // room for the big button and gaps
 const k=Math.min(1,Math.max(.3,(hf-m)/(yb-yt)));let oy=(yt+yb)/2*k-(m+hf)/2;if(k>=1)oy=Math.max(0,oy);
 c.setViewOffset(W*k,H*k,(W*k-W)/2,oy,W,H);g.go.y=Math.round(yb*k-oy+4)}

function slotGame(kind){return{
 // Both close-ups are a fixed view: the leak tester since Dec 19 2026, the filler since Dec 20 (Justin: no turning it
 // with a jam in there). The old filler orbit was {yaw:1.25,pmin:-.45,pmax:.6}.
 orbit:null,
 start(ctx){
  const sc=ctx.scene,i=ctx.i,st=R.st[i],fill=kind==='fill';
  sc.background=new T.Color('#1b2026');
  sc.add(new T.HemisphereLight('#ffffff','#44505c',.9));
  const dl=new T.DirectionalLight('#ffffff',.75);dl.position.set(1.5,3,3);sc.add(dl);
  const steel=mat('#9aa6b2',{metalness:.55,roughness:.35}),dark=mat('#2a2f35',{roughness:.8}),body=mat(ST[i].col,{roughness:.5});
  const box=(w,h,d,m,x,y,z,p)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);(p||sc).add(o);return o};
  // bed with 12 slots (dividers + back stop), the infeed belt in front, and the pusher bar
  box(N*PITCH+.5,.04,.6,steel,0,-.02,-.05);
  for(let k=0;k<=N;k++)box(.03,.3,.42,steel,(k-N/2)*PITCH,.15,-.06);
  box(N*PITCH+.1,.35,.05,steel,0,.175,-.26);
  box(N*PITCH+.5,.03,.75,dark,0,-.015,.6);
  box(N*PITCH,.14,.06,mat('#ffc21a',{roughness:.5}),0,.07,1.02);
  // the heads that come down from the top (a group, so the filler's nozzles can drop on restart)
  for(const sx of[-1,1])box(.15,1.35,.15,body,sx*(N*PITCH/2+.25),.65,-.02);
  const heads=new T.Group();sc.add(heads);
  box(N*PITCH+.6,.18,.25,body,0,1.3,-.02,heads);
  for(let k=0;k<N;k++){const x=slotX(k);
   if(fill){box(.05,.32,.05,steel,x,1.05,-.02,heads);box(.1,.05,.1,dark,x,.88,-.02,heads)}
   else{const c=new T.Mesh(new T.CylinderGeometry(.13,.13,.16,20),dark);c.position.set(x,1.1,-.02);heads.add(c)}}
  // leak mode (Justin, Dec 2026): the test found a leaker. All 12 sit in their slots; the test head over each leaker
  // shows a red lamp (the good ones green). Pull the leaker(s) out by hand, then restart.
  const leak=!fill&&!!st.leak,mc=R.mc[i],plateAt=k=>mc&&mc.plate?mc.plate.find(q=>Math.abs(q.mz-slotZ(k))<.05):null;
  // the problems: which slots, how many and what kind is random; later shifts (and chat jams) get more and subtler ones
  const subtle=S.shift>=3;
  const n=leak?0:Math.min(5,rnd([1,1,2])+Math.floor((S.shift-1)/2)+(st.hard?1:0));
  const probs=[];while(probs.length<n)probs.push(rnd(['short','between','tipped']));
  const slots=[...Array(N).keys()].sort(()=>Math.random()-.5),prob=Array(N).fill(null);
  probs.forEach((p,k)=>prob[slots[k]]=p);
  if(leak){for(let k=0;k<N;k++){const q=plateAt(k);if(q&&q.leak)prob[k]='leak'}
   if(!prob.includes('leak'))prob[rnd([...Array(N).keys()])]='leak'; // (safety: always something to pull)
   for(let k=0;k<N;k++){const lm=new T.MeshBasicMaterial({color:prob[k]==='leak'?'#ff2d20':'#36ff7a',toneMapped:false});
    const l=new T.Mesh(new T.SphereGeometry(.045,12,8),lm);l.position.set(slotX(k),1.1,.13);heads.add(l)}}
  const g={i,kind,b:[],t:0,msg:'',heads,fillT:null,leak};
  const waterM=mat('#2a7fe0',{roughness:.2,emissive:'#0b2f66'});
  for(let k=0;k<N;k++){
   const p=prob[k];
   const m=new T.MeshStandardMaterial({color:GL,transparent:true,opacity:.55,roughness:.15,metalness:.1,side:T.DoubleSide,depthWrite:false});
   const mesh=new T.Mesh(baseGeo,m);mesh.position.set(slotX(k),0,0);mesh.userData.mgn=k;
   if(p==='short')mesh.position.z=subtle?rr(.17,.24):rr(.3,.4);                         // not pushed all the way in
   if(p==='between'){const sd=k<N-1?1:-1;mesh.position.x+=sd*PITCH/2;mesh.position.z=.36;mesh.rotation.z=-sd*.14} // hung up on a divider
   if(p==='tipped'){mesh.rotation.x=Math.PI/2;mesh.position.set(slotX(k),R6,.25)}            // lying on its side on the infeed
   let water=null;if(fill){water=new T.Mesh(waterGeo,waterM);water.scale.y=.001;water.visible=false;water.userData.mgn=k;mesh.add(water)}
   sc.add(mesh);g.b.push({mesh,mat:m,prob:p,fixed:0,anim:null,water});
  }
  // restart button (yellow now) right under the jugs (Justin, Dec 20 2026: hit it instead of going all the way down to the
  // yellow Restart button; "a 2D green button", the 3D one was huge). A small flat HTML button (#mgGo, index.html)
  // that update() places under the pusher bar every frame, above the panel; dark until the slots are clear, then lit.
  g.go={t:0};
  ctx.cam.position.set(0,2.3,4.6);ctx.cam.lookAt(0,-.15,0);g.cam=ctx.cam;
  return g},
 update(g,dt){
  g.t+=dt;
  // keep all 12 slots in view on narrow screens; MG.orb turns/tilts the view (dragged by the player)
  const need=(N*PITCH/2+.6)/(Math.tan(19*Math.PI/180)*g.cam.aspect),k=Math.max(5.1,need)/5.1;
  const pit=.49+MG.orb.pitch,yaw=MG.orb.yaw,dist=5.21*k,ty=-.15+.15*Math.min(0,MG.orb.pitch)/-.45; // aim a bit higher when tilted low
  g.cam.position.set(Math.sin(yaw)*Math.cos(pit)*dist,ty+Math.sin(pit)*dist,Math.cos(yaw)*Math.cos(pit)*dist);g.cam.lookAt(0,ty,0);
  // a pulled bottle: lifted straight up out of its slot, then out toward you and gone
  for(const x of g.b){if(!x.pull)continue;const p=x.pull;p.t=Math.min(1,p.t+dt/.45);
   x.mesh.position.set(p.x,.9*ease(p.t/.5),1.6*ease((p.t-.4)/.6));x.mesh.visible=p.t<1;
   if(p.t>=1)x.mesh.position.y=-50} // gone: out of the way too (the raycaster ignores .visible, so a hidden pulled jug left at z 1.6 caught clicks meant for the slots behind it)
  for(const [n,x] of g.b.entries()){if(!x.anim)continue;const a=x.anim;a.t=Math.min(1,a.t+dt/.22);const u=1-(1-a.t)*(1-a.t);
   x.mesh.position.lerpVectors(a.p0,new T.Vector3(slotX(n),0,0),u);x.mesh.quaternion.copy(a.q0).slerp(ID,u);if(a.t>=1)x.anim=null}
  // filler restart: nozzles drop into the necks (0-.2 s), blue water fills the jugs (.2-1.1 s), nozzles lift (1.1-1.3 s)
  fitView(g);
  // the yellow button: lit once the slots are clear, pushes in when clicked, only while you're playing
  {const b=goEl(),ok=g.leak?leaksLeft(g)===0:jamsLeft(g)===0;g.go.t=Math.max(0,g.go.t-dt);
   b.hidden=MG.phase!=='play'||g.fillT!==null;b.classList.toggle('on',ok);b.classList.toggle('push',g.go.t>0);
   b.title=ok?'':(g.leak?'Pull The Leaker First':'Clear The Jams First');b.style.top=g.go.y+'px'}
  if(g.fillT!==null){g.fillT+=dt;const t=g.fillT;
   g.heads.position.y=-.3*(ease(t/.2)-ease((t-1.1)/.2));
   for(const x of g.b)if(x.water){x.water.visible=true;x.water.scale.y=Math.max(.001,FULL*ease((t-.2)/.9))}}
 },
 click(g,obj){
  const n=obj.userData.mgn;if(n===undefined||g.fillT!==null)return;const x=g.b[n];
  if(g.leak){if(x.pull)return;x.pull={t:0,x:x.mesh.position.x};
   g.msg=x.prob==='leak'?'':'That one passed the test (green lamp): a good bottle wasted.';return}
  if(JAM[x.prob]){seat(x);g.msg='';return}
  g.msg='That bottle is seated fine.'},
 act(){},
 canFinish:g=>g.leak?leaksLeft(g)===0:jamsLeft(g)===0,
 panel(g){
  if(g.leak){const l=leaksLeft(g);
   return `<h3>Leak tester: leaker found</h3>
  <p>The test head over a leaking bottle shows a <b style="color:#ff5a4d">red lamp</b>; the good ones are green. <b>Click</b> the leaker to pull it out by hand.</p>
  <p>${l?`<b>${l}</b> leaker${l>1?'s':''} still in the slots.`:'Leakers pulled.'}${g.msg?` <i>${g.msg}</i>`:''}</p>
  <div class="note">Click the bottle under the red lamp · the yellow Restart button above (or Enter) restarts once the leakers are out</div>`} // (no yellow button in these two: the big flat one replaces it, Justin Dec 20 2026; now yellow)
  const j=jamsLeft(g),fill=kind==='fill';
  return `<h3>${fill?'Filler':'Leak tester'}: slot jam</h3>
  <p>Click any bottle that's <b>pushed back</b>, <b>stuck between slots</b> or <b>tipped over</b> to seat it.</p>
  <p>${j?`<b>${j}</b> slot${j>1?'s':''} still jammed.`:'All 12 slots are clear.'}${g.msg?` <i>${g.msg}</i>`:''}</p>
  <div class="note">Click the bottles · the yellow Restart button above (or Enter) restarts once the slots are clear</div>`},
 finish(g){
  if(g.leak){const i=g.i,st=R.st[i],m=R.mc[i],out=[];let bad=0,good=0;
   g.b.forEach((x,k)=>{if(!x.pull)return;if(x.prob==='leak')bad++;else good++;
    const q=m&&m.plate?m.plate.find(b=>Math.abs(b.mz-slotZ(k))<.05):null;if(q)out.push(q)});
   if(m&&m.plate)m.plate=m.plate.filter(b=>!out.includes(b));
   R.rej+=bad;R.wrong+=good;st.state='ok';st.leak=0;st.hard=0;R.fixed++;
   const title=good?'Leaker pulled, with mistakes':'Leaker pulled. Leak tester restarted.';say(title);
   const lines=[{ok:true,text:`Pulled ${bad} leaking bottle${bad>1?'s':''} by hand.`}];
   if(good)lines.push({ok:false,text:`Pulled ${good} good bottle${good>1?'s':''} too (−$${2*good}).`});
   return {title,good:!good,lines}}
  const i=g.i,seated=g.b.filter(x=>x.fixed).length;
  if(kind==='fill')g.fillT=0; // play the fill animation behind the results
  const st=R.st[i];st.state='ok';st.hard=0;R.fixed++;
  const title=`Slots clear. ${nm(i)} restarted.`;
  say(title);
  return {title,good:true,lines:[{ok:true,text:`Seated ${seated} bottle${seated>1?'s':''}. The ${kind==='fill'?'fill nozzles':'air heads'} come down and it runs again.`}]}}
}}
MINI.leak=slotGame('leak');
MINI.fill=slotGame('fill');
}
