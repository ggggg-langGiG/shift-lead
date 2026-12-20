// Shift Lead: BALER mini-game (Justin, Dec 20 2026: "it crushes bottles, and there's like a little mini game that you
// play to crush the bottles"). Built on the Visual inspection template (mg-visual.js; framework in minigame.js).
// You bring an armful of reject jugs from the reject bucket (baler.js balerBucketE) and press E at the baler: a close-up of
// its open chamber. 1) Toss the jugs in (click them on the floor, or 1). Some land crooked, sticking out of the front:
// click them (or 1) to push them down flat. 2) Close the gate (click it, or 2). 3) Hold the green button (or hold Space):
// the pressure climbs and the ram comes down. Let go inside the green band: a bale. Let go early: half crushed, the
// pressure bleeds off, hold again. Hold on into the red: it jams; Back Off (3) and try again.
// Never the same twice: how many jugs show (4-10 from your armful), which land crooked, where the green band sits; later
// shifts: more crooked jugs, a narrower band, the pressure climbs faster.
// Not a station: opened with balerOpen() (no ST entry), MG.i = -1. Leaving (Esc / WASD) applies nothing: the jugs stay in
// your arms (leave() only gives the radio line). finish() counts R.baled and empties your hands.
{
const BJ_RATE=.5;               // pressure a second while held (shift 1; +5% a shift)
const BJ_BLEED=.35;             // pressure lost a second when let go early
const BJ_GRACE=.07;             // how far into the red before it jams
const RAM_UP=1.48,RAM_LOW=.2;   // ram plate's underside: up, and fully down (a bale ~.2 m)
const ri=n=>Math.floor(Math.random()*n),rr=(a,b)=>a+Math.random()*(b-a);
const BM=(c,o)=>new T.MeshStandardMaterial(Object.assign({color:c,roughness:.6,metalness:.2},o||{}));
const ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;
// a slot in the chamber: 2 across (end to end) x 2 deep x 3 layers
const slot=k=>{const L=Math.floor(k/4),j=k%4;return new T.Vector3((j%2?.31:-.31)+rr(-.03,.03),.17+L*.3,(j>1?-.62:-.23)+rr(-.03,.03))};

// open it from the floor (baler.js balerE); same as mgOpen but for a game that isn't a station
function balerOpen(){if(MG.on||!MINI.baler)return false;
 Object.assign(MG,{on:true,i:-1,def:MINI.baler,game:null,phase:'in',t:0,view:false,result:null,orb:{yaw:0,pitch:0,zoom:1},drag:null});
 if(document.pointerLockElement)document.exitPointerLock();
 for(const k in keys)keys[k]=false;selected=-1;return true}
window.balerOpen=balerOpen;

const live=()=>MG.on&&MG.def===MINI.baler&&MG.game;
// hold Space / the button: our own listeners (player.js only passes key presses on, not releases)
addEventListener('keydown',e=>{if(e.code==='Space'&&live())MG.game.kH=true});
addEventListener('keyup',e=>{if(e.code==='Space'&&live())MG.game.kH=false});
addEventListener('pointerup',()=>{if(live())MG.game.mH=false});
addEventListener('blur',()=>{if(live()){MG.game.kH=MG.game.mH=false}});
$('mg').addEventListener('pointerdown',e=>{if(e.target.closest('[data-hold]')&&live()&&MG.phase==='play'){MG.game.mH=true;e.preventDefault()}});

function msg(g,t){g.msg=t;g.msgT=2.2}
function toss(g,x){ // a jug from the floor into its slot
 if(x.st!=='pile')return;x.st='fly';x.t=0;x.p0=x.o.position.clone();x.q0=x.in.quaternion.clone();
 x.p1=x.slot.clone();if(x.bad)x.p1.add(new T.Vector3(0,.05,.26));x.q1=x.bad?x.qBad:x.qFlat}
function fixJug(g,x){if(x.st!=='crook')return;x.st='fix';x.t=0;x.p0=x.o.position.clone();x.q0=x.in.quaternion.clone();x.p1=x.slot.clone();x.q1=x.qFlat}
function next(g){ // 1 / the Toss button: next crooked jug first, else the next one on the floor
 const c=g.jugs.find(x=>x.st==='crook');if(c){fixJug(g,c);return}
 const p=g.jugs.filter(x=>x.st==='pile').sort((a,b)=>b.o.position.y-a.o.position.y)[0];if(p)toss(g,p)} // top of the heap first
function gate(g){
 if(g.ph!=='load')return;
 if(g.jugs.some(x=>x.st==='pile'||x.st==='fly'))return msg(g,'Toss All The Jugs In First');
 if(g.jugs.some(x=>x.st==='crook'||x.st==='fix'))return msg(g,'Push The Crooked Jugs Down First: The Gate Won\'t Close');
 g.ph='gate';g.t=0}
function backOff(g){if(g.ph!=='jam')return;g.ph='back';g.t=0;g.p0=g.p}

MINI.baler={
 start(ctx){
  const sc=ctx.scene,sh=typeof shiftN==='function'?shiftN():0,carried=Math.max(1,R.jugs||1);
  MG.keep.add(bGeo); // the floor's jug shape (scene.js): shared, never disposed
  sc.background=new T.Color('#14191c');
  sc.add(new T.HemisphereLight('#ffffff','#3a4248',.75));
  const dl=new T.DirectionalLight('#fff4e0',.75);dl.position.set(1.2,3,3);sc.add(dl);
  const teal=BM('#4fa59d',{roughness:.6,metalness:.35}),tealDk=BM('#2c6763'),inner=BM('#1b2422',{roughness:.9,metalness:.1}),steel=BM('#8d969c',{metalness:.6,roughness:.4});
  const box=(w,h,d,m,x,y,z,p)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);(p||sc).add(o);return o};
  // the room floor (chamber floor is .9 m up), the chamber: back, sides, floor, a heavy frame round the opening
  box(8,.04,6,BM('#5d625f',{roughness:.95}),0,-.92,0);
  box(1.6,1.62,.06,inner,0,.79,-.9);
  for(const s of[-1,1])box(.06,1.62,.96,inner,s*.83,.79,-.45);
  box(1.72,.08,1,inner,0,-.04,-.45);
  box(2.3,.9,1.1,teal,0,-.46,-.5);                                    // the body under the chamber
  for(const s of[-1,1])box(.22,2.9,.2,tealDk,s*.97,.55,.06);          // front posts
  box(2.16,.22,.22,tealDk,0,1.7,.06);                                 // top beam
  box(2.16,.1,.14,tealDk,0,.02,.08);                                  // lip
  // the ram: a steel plate on two rods, down from the housing
  const ram=new T.Group();sc.add(ram);box(1.56,.1,.82,steel,0,.05,0,ram).position.z=-.45;
  for(const s of[-1,1]){const r=new T.Mesh(new T.CylinderGeometry(.04,.04,1.6,12),steel);r.position.set(s*.4,.9,-.45);ram.add(r)}
  box(1.9,.3,1.1,tealDk,0,2.0,-.45);                                  // ram housing (top of the view)
  // the gate: a frame of bars that drops down over the opening
  const gateG=new T.Group();sc.add(gateG);const gm=BM('#2c6763',{metalness:.4});
  box(1.7,.08,.06,gm,0,0,0,gateG);box(1.7,.08,.06,gm,0,1.55,0,gateG);
  for(let i=0;i<9;i++)box(.04,1.55,.04,gm,-.8+i*.2,.78,0,gateG);
  {const pick=box(1.8,1.6,.1,new T.MeshBasicMaterial({visible:false}),0,.78,0,gateG);pick.userData.gate=1} // a big click target
  gateG.position.set(0,1.62,.2);gateG.traverse(o=>o.userData.gate=1);
  // a flat cart left of the baler the armful was dumped on (top at y .2, so the heap shows above the panel)
  box(1.4,.06,.9,BM('#3d4a55',{metalness:.5}),-1.8,.2,.25);for(const x of[-.62,.62])for(const z of[-.38,.38])box(.05,1.08,.05,steel,-1.8+x,-.38,.25+z);
  // control box on the right with the big green press button
  box(.34,.6,.3,BM('#7c858b'),1.35,.25,.15);
  const btn=new T.Mesh(new T.CylinderGeometry(.11,.11,.07,24),new T.MeshStandardMaterial({color:'#27c24a',emissive:'#0b5c1c',roughness:.4}));
  btn.rotation.x=Math.PI/2;btn.position.set(1.35,.32,.33);btn.userData.btn=1;sc.add(btn);
  {const ring=new T.Mesh(new T.CylinderGeometry(.14,.14,.04,24),BM('#f4cc1c'));ring.rotation.x=Math.PI/2;ring.position.set(1.35,.32,.31);sc.add(ring);ring.userData.btn=1}
  // the jugs: how many show (from your armful), which land crooked, all random
  const n=carried<=10?Math.max(4,carried):8+ri(3),nb=Math.min(Math.floor(n/2),1+ri(2)+Math.floor(sh/2));
  const badSet=new Set();while(badSet.size<nb)badSet.add(ri(Math.min(n,8))); // crooked ones land in the lower two layers (in front of the gate)
  const jm=new T.MeshStandardMaterial({color:'#86bdf2',transparent:true,opacity:.55,roughness:.15,metalness:0,emissive:'#000000'});
  const g={jugs:[],ph:'load',t:0,p:0,crush:0,carried,n,ram,gateG,btn,msg:'',msgT:0,kH:false,mH:false,jams:0,early:0,
   lo:rr(.55,.68),w:Math.max(.09,.2-.015*sh),rate:BJ_RATE*(1+.05*sh),cam:ctx.cam,sc};
  g.hi=g.lo+g.w;
  for(let k=0;k<n;k++){
   const o=new T.Group(),inn=new T.Group(),m=new T.Mesh(bGeo,jm.clone());m.position.y=-.3;inn.add(m);o.add(inn);sc.add(o);
   const qFlat=new T.Quaternion().setFromEuler(new T.Euler(rr(-.15,.15),rr(-.12,.12),Math.PI/2+rr(-.05,.05),'YXZ'));
   const qBad=new T.Quaternion().setFromEuler(new T.Euler(-Math.PI/2+rr(.35,.7),rr(-.5,.5),0,'YXZ')); // neck out of the front, tipped up
   // on the floor in front of the baler, lying every which way
   {const L=k<4?0:k<7?1:2,j=L===0?k:L===1?k-4:k-7;o.position.set(-1.8+(j-(L===0?1.5:1))*.31+rr(-.03,.03),.38+L*.27,.25+rr(-.06,.06))} // a loose heap on the cart left of the baler
   inn.quaternion.setFromEuler(new T.Euler(0,Math.PI/2+rr(-.35,.35),Math.PI/2,'YXZ')); // lying front to back
   const x={o,in:inn,m,k,bad:badSet.has(k),st:'pile',slot:slot(k),qFlat,qBad,t:0,cr:1};
   o.traverse(q=>q.userData.jug=x);g.jugs.push(x)}
  ctx.cam.position.set(-.5,1.75,3.9);ctx.cam.lookAt(-.5,.3,-.2);
  return g},
 update(g,dt){
  g.t+=dt;if(g.msgT>0)g.msgT-=dt;
  const cam=g.cam,need=2.45/(Math.tan(19*Math.PI/180)*cam.aspect);cam.position.z=Math.max(3.9,need);cam.lookAt(-.5,.3,-.2); // keep it all in view on narrow screens
  for(const x of g.jugs){
   if(x.st==='pile'){let y=.38;for(const q of g.jugs)if(q!==x&&q.st==='pile'&&q.o.position.y<x.o.position.y-.1&&Math.abs(q.o.position.x-x.o.position.x)<.3)y=Math.max(y,q.o.position.y+.27);
    if(x.o.position.y>y)x.o.position.y=Math.max(y,x.o.position.y-2.5*dt)} // the heap settles when a jug under it is taken
   if(x.st==='fly'||x.st==='fix'){x.t+=dt/(x.st==='fly'?.42:.25);const e=Math.min(1,x.t),a=ease(e);
    x.o.position.lerpVectors(x.p0,x.p1,a);if(x.st==='fly')x.o.position.y+=Math.sin(e*Math.PI)*.75;
    x.in.quaternion.copy(x.q0).slerp(x.q1,a);
    if(e>=1)x.st=x.st==='fly'&&x.bad?'crook':'in'}
   x.m.material.emissive.setRGB(x.st==='crook'?.45+.35*Math.sin(g.t*8):0,x.st==='crook'?.3+.2*Math.sin(g.t*8):0,0); // crooked ones pulse amber
  }
  const hold=g.kH||g.mH;
  if(g.ph==='gate'){g.t+=dt;const a=ease(Math.min(1,g.t/.35));g.gateG.position.y=1.62-1.6*a;if(a>=1){g.ph='press';msg(g,'Gate Closed: Hold The Green Button')}}
  else if(g.ph==='press'){
   if(hold){g.p+=g.rate*dt;g.held=true;if(g.p>=g.hi+BJ_GRACE){g.ph='jam';g.jams++;msg(g,'Jammed! Back Off')}}
   else{if(g.held){g.held=false;
     if(g.p>=g.lo&&g.p<=g.hi+BJ_GRACE){g.ph='done';g.t=0}
     else{g.early++;msg(g,'Not Enough Pressure: Hold It Again')}}
    g.p=Math.max(g.crush*g.lo*.8,g.p-BJ_BLEED*dt)}}
  else if(g.ph==='back'){g.t+=dt;const a=Math.min(1,g.t/.4);g.p=g.p0+(g.lo*.5-g.p0)*ease(a);if(a>=1){g.ph='press';g.held=false}}
  else if(g.ph==='done'){g.t+=dt;if(g.t>.45&&!g.straps){g.straps=1;for(const x of[-.45,.45]){const st=new T.Mesh(new T.BoxGeometry(.04,.2,.86),new T.MeshStandardMaterial({color:'#f2f2ee',roughness:.7}));st.position.set(x,.11,-.45);g.sc.add(st)}} /* two straps round the bale */g.p=Math.max(0,g.p-.2*dt);if(g.t>1.1&&MG.phase==='play')mgFinish()}
  // the ram follows the pressure; the jugs squash under it (and stay squashed when it backs off)
  const reach=Math.min(1,g.p/g.lo),ry=g.ph==='done'?Math.max(RAM_LOW,RAM_UP-(RAM_UP-RAM_LOW)*Math.min(1,.97+g.t)):RAM_UP-(RAM_UP-RAM_LOW)*reach*.97;
  g.crush=Math.max(g.crush,g.ph==='done'?1:Math.max(0,(reach-.45)/.55)*.85);
  g.ram.position.y=ry-.0+(g.ph==='jam'?Math.sin(g.t*70)*.012:0);
  if(g.ph==='jam')g.t+=dt;
  const sq=1-.72*g.crush;
  for(const x of g.jugs)if(x.st==='in'){x.o.scale.set(1+.12*g.crush,sq,1+.06*g.crush);x.o.position.y=x.slot.y*sq*(g.crush>0?1:1)+(g.ph==='done'&&g.t<.5?Math.sin(g.t*40)*.01*(1-g.t*2):0)}
  g.btn.position.z=(g.kH||g.mH)&&g.ph==='press'?.3:.33;
  if(g.ph!==g.lastPh){g.lastPh=g.ph;mgPanel()} // (first, so the gauge below fills the new panel's bar this frame)
  // the gauge in the panel
  const el=document.getElementById('balG');if(el){const pc=v=>Math.round(Math.min(1.2,v)/1.2*1000)/10+'%';
   el.querySelector('.n').style.left=pc(g.p);el.querySelector('.gz').style.left=pc(g.lo);el.querySelector('.gz').style.width=pc(g.hi+BJ_GRACE-g.lo);
   el.querySelector('.rz').style.left=pc(g.hi+BJ_GRACE);el.classList.toggle('jam',g.ph==='jam'&&g.t%.4<.2)}
  const m=document.getElementById('balM');if(m)m.textContent=g.msgT>0?g.msg:'';
  },
 click(g,obj){const u=obj.userData;
  if(u.jug){if(u.jug.st==='pile')toss(g,u.jug);else if(u.jug.st==='crook')fixJug(g,u.jug);return}
  if(u.gate){gate(g);return}
  if(u.btn){if(g.ph==='press')g.mH=true;else if(g.ph==='load')msg(g,'Close The Gate First');else if(g.ph==='jam')msg(g,'Back Off First')}},
 act(g,name,n){
  if(name==='key'){if(n===0)next(g);else if(n===1)gate(g);else if(n===2)backOff(g);return}
  if(name==='toss')next(g);else if(name==='gate')gate(g);else if(name==='back')backOff(g)},
 panel(g){
  const left=g.jugs.filter(x=>x.st==='pile').length,crook=g.jugs.filter(x=>x.st==='crook').length;
  const gauge=`<div id="balG" style="position:relative;height:22px;margin:8px 0;background:#3b4247;border-radius:4px;overflow:hidden">
   <div class="gz" style="position:absolute;top:0;bottom:0;background:#2fbf55"></div><div class="rz" style="position:absolute;top:0;bottom:0;right:0;background:#d8362b"></div>
   <div class="n" style="position:absolute;top:-2px;bottom:-2px;width:5px;margin-left:-2px;background:#fff;box-shadow:0 0 4px #000"></div></div>`;
  const m='<p id="balM" style="min-height:1.3em;color:#ffd21f;font-weight:700;margin:4px 0"></p>';
  if(g.ph==='load')return `<h3>Baler</h3><p>${left?`Toss the jugs in (${left} left).`:crook?'Push the crooked jugs down flat.':'Close the gate.'}</p>${m}
   <button data-act="toss">${left?'Toss In':'Push Down'} (1)</button> <button data-act="gate">Close Gate (2)</button>`;
  if(g.ph==='gate'||g.ph==='press')return `<h3>Baler</h3><p>Hold the green button (or Space). Let go in the green.</p>${gauge}${m}
   <button class="go" data-hold="1">Hold To Press</button>`;
  if(g.ph==='jam'||g.ph==='back')return `<h3>Baler: Jammed</h3><p>Too much pressure. Back off and try again.</p>${gauge}${m}<button data-act="back">Back Off (3)</button>`;
  return `<h3>Baler</h3><p>Bale done!</p>${gauge}`},
 canFinish(g){return g.ph==='done'},
 leave(g){return 'Left the baler. The reject jugs are still in your arms.'},
 finish(g){
  const n=R.jugs||g.carried;
  R.baled=(R.baled||0)+n;R.jugs=0;if(R.carry==='jugs')R.carry=null;
  const lines=[{ok:true,text:`${n} reject jug${n===1?'':'s'} baled.`}];
  if(g.jams)lines.push({ok:false,text:`Jammed it ${g.jams} time${g.jams>1?'s':''}: too much pressure.`});
  if(g.early)lines.push({ok:true,text:`Let go early ${g.early} time${g.early>1?'s':''}.`});
  if(!g.jams&&!g.early)lines.push({ok:true,text:'One clean press.'});
  say(`Baled ${n} reject jug${n===1?'':'s'}.`);
  return {title:g.jams?'Bale done, after a jam':'Bale done!',good:!g.jams,lines}}
};
}
