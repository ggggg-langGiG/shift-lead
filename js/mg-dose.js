// Shift Lead: WASHER DOSE mini-game (framework: minigame.js, template: mg-visual.js). Justin, Dec 2026 batch 2, reworked
// in the cleanup batch (Justin: the old one was glitchy).
// The washer has two chemical tanks (chemical wash, chemical rinse) that drain as bottles go through (game.js process). There is
// one Dose station on the washer: E there (or anywhere at the washer) opens this close-up of an upside-down Y pipe: one
// feed tube comes in from the top and splits two ways, one tube down into each tub. No valve handle any more: each side
// of the Y is its own button. Click the LEFT tube (or press 1) to dose the chemical wash, the RIGHT tube (or 2) for the chem
// rinse. Chemical runs down the feed, along that branch and into the tub, which fills to 100% and its ring goes green.
// You can dose both in one visit (a click while one is running waits its turn). A tub under DOSE_LOW blinks amber.
// A tank is set to 100% the moment its tub fills (fill()), and leaving with Esc / WASD mid-pour counts the pour as done
// (leave()), so Done isn't needed (Justin, Dec 19 2026). finish() still sets the dosed tanks to 100 and shows the results.
{
const TANK=['chemW','chemR'],NAME=['Chemical wash','Chemical rinse'],COL=['#3f7fe0','#35c2a8'];
const SPLIT=new T.Vector3(0,1.85,0),TOPP=new T.Vector3(0,2.9,0),XS=1.15,ELB=1.15,TUBY=.62;
const FLOW=1.4,DRAIN=.35; // seconds: chemical running down into the tub, then the pipes emptying
function lvl(g,s){return Math.round(g.lv[s])}
// queue a dose of side s (0 = left, chemical wash; 1 = right, chemical rinse); it starts as soon as the pipe is free
// the tub is full: the real tank is set to 100 right now (Justin, Dec 19 2026: no Done needed; leaving with Esc / WASD
// keeps it). washSim restarts a stopped washer by itself once both tanks are above 0.
function fill(g,s){g.done[s]=true;R[TANK[s]]=100}
// start a dose of side s right away; both sides can pour at once (Justin, Dec 19 2026: "fill both tanks at the same
// time"; the Dose Both button / key 3 starts both). g.fl[s] = that side's pour, or null.
function dose(g,s){if(g.fl[s])return;g.fl[s]={t:0,from:g.lv[s]};g.msg='';if(MG.phase==='play')mgPanel()}
const pouring=g=>!!(g.fl[0]||g.fl[1]);
// a glass tube from a to b with the liquid inside it (it grows from a toward b: setFill)
function tube(sc,a,b,r,glassM,liqM){const d=new T.Vector3().subVectors(b,a),L=d.length(),q=new T.Quaternion().setFromUnitVectors(new T.Vector3(0,1,0),d.clone().normalize());
 const gl=new T.Mesh(new T.CylinderGeometry(r,r,L,20,1,true),glassM);gl.position.copy(a).addScaledVector(d,.5);gl.quaternion.copy(q);sc.add(gl);
 const lg=new T.CylinderGeometry(r*.72,r*.72,1,14);lg.translate(0,.5,0);const lq=new T.Mesh(lg,liqM);lq.position.copy(a);lq.quaternion.copy(q);lq.scale.y=.001;lq.visible=false;sc.add(lq);
 for(const p of[a,b]){const c=new T.Mesh(new T.TorusGeometry(r+.012,.014,8,20),mat('#b9c2ca',{metalness:.7,roughness:.3}));c.position.copy(p);c.quaternion.copy(q);c.rotateX(Math.PI/2);sc.add(c)}
 return {gl,lq,L,setFill(f){lq.visible=f>.002;lq.scale.y=Math.max(.001,f*L)}}}

MINI.chem={
 start(ctx){
  const sc=ctx.scene;
  sc.background=new T.Color('#1b2026');
  sc.add(new T.HemisphereLight('#ffffff','#44505c',.9));
  const dl=new T.DirectionalLight('#ffffff',.8);dl.position.set(1.5,4,3);sc.add(dl);
  const steel=mat('#9aa6b2',{metalness:.55,roughness:.35}),dark=mat('#2a2f35',{roughness:.8});
  const glassM=new T.MeshPhysicalMaterial({color:'#dfefff',transparent:true,opacity:.28,roughness:.05,metalness:0,depthWrite:false,side:T.DoubleSide});
  const box=(w,h,d,m,x,y,z)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);sc.add(o);return o};
  box(4.4,.06,1.6,dark,0,-.03,0);                                  // floor plate
  for(const sx of[-1.9,1.9])box(.12,3.3,.12,dark,sx,1.65,-.7);box(3.9,.1,.12,dark,0,3.25,-.7); // a frame behind the pipes
  const g={lv:TANK.map(k=>R[k]),done:[false,false],msg:'',fl:[null,null],t:0,side:[]};
  // the feed comes in from the top (from the chemical supply) to a plain stainless tee at the split
  const feedM=new T.MeshStandardMaterial({color:'#d9e36a',transparent:true,opacity:.85,roughness:.2});
  g.feed=tube(sc,TOPP,SPLIT,.07,glassM,feedM);
  {const p=new T.Mesh(new T.CylinderGeometry(.09,.09,.4,16),steel);p.position.set(0,3.1,0);sc.add(p)}
  {const v=new T.Mesh(new T.SphereGeometry(.12,20,14),steel);v.position.copy(SPLIT);sc.add(v)}
  for(let s=0;s<2;s++){const sx=s?XS:-XS,col=COL[s],liqM=new T.MeshStandardMaterial({color:col,transparent:true,opacity:.85,roughness:.15,emissive:col,emissiveIntensity:.15});
   const elbow=new T.Vector3(sx,ELB,0),bot=new T.Vector3(sx,TUBY+.05,0);
   const t1=tube(sc,SPLIT,elbow,.07,glassM,liqM),t2=tube(sc,elbow,bot,.07,glassM,liqM);
   // the tub: an open see-through stainless tub (so you can read the level), the chemical inside, a level ring on its rim
   const tub=new T.Mesh(new T.CylinderGeometry(.5,.46,.7,32,1,true),new T.MeshStandardMaterial({color:'#9fabb6',metalness:.3,roughness:.25,transparent:true,opacity:.55,side:T.DoubleSide,depthWrite:false}));
   tub.position.set(sx,.35,0);sc.add(tub);
   const base=new T.Mesh(new T.CircleGeometry(.46,32),dark);base.rotation.x=-Math.PI/2;base.position.set(sx,.005,0);sc.add(base);
   const lq=new T.Mesh(new T.CylinderGeometry(.47,.45,1,32),liqM);lq.position.set(sx,0,0);sc.add(lq);
   const ringM=new T.MeshBasicMaterial({color:SLC.g[0],toneMapped:false}),ring=new T.Mesh(new T.TorusGeometry(.51,.035,10,40),ringM);ring.rotation.x=Math.PI/2;ring.position.set(sx,.7,0);sc.add(ring);
   // the indicator on this side's tube: a lamp and a ring round the pipe, blinking amber while its tub is low
   const mid=new T.Vector3().lerpVectors(SPLIT,elbow,.5),indM=new T.MeshBasicMaterial({color:SLC.g[0],toneMapped:false});
   const lamp=new T.Mesh(new T.SphereGeometry(.08,16,10),indM);lamp.position.copy(mid).add(new T.Vector3(0,.2,.12));sc.add(lamp);
   const iring=new T.Mesh(new T.TorusGeometry(.12,.025,8,24),indM);iring.position.copy(mid);
   iring.quaternion.setFromUnitVectors(new T.Vector3(0,0,1),new T.Vector3().subVectors(elbow,SPLIT).normalize());sc.add(iring); // round the pipe
   const lab=label();lab.position.set(sx,2.35,0);lab.scale.set(1.25,.37,1);lab.material.depthTest=false;sc.add(lab);
   // one big invisible box over this whole side (its branch from the tee down to the tub), in front of everything, so a
   // click anywhere on that side's tube or tub counts. The two boxes meet at the tee and never overlap.
   const hit=new T.Mesh(new T.BoxGeometry(1.85,1.95,1.3),new T.MeshBasicMaterial({visible:false}));hit.position.set(s?.925:-.925,.975,0);sc.add(hit);
   [t1.gl,t1.lq,t2.gl,t2.lq,tub,lq,ring,lamp,iring,hit,base].forEach(o=>o.userData.side=s);
   g.side.push({t1,t2,lq,ringM,indM,lab,liqM})}
  // a big green push button on the front of the tee, in the middle of the Y (Justin, Dec 19 2026): doses both at once.
  // Its body sits in front of the side click boxes (they reach z .65), so a click on it hits it first.
  {const pM=mat('#3a3f46',{metalness:.5,roughness:.4}),bM=new T.MeshStandardMaterial({color:'#2fbf5a',emissive:'#1f9a43',emissiveIntensity:.35,roughness:.35});
   const stem=new T.Mesh(new T.CylinderGeometry(.045,.045,.62,12),steel);stem.rotation.x=Math.PI/2;stem.position.set(0,SPLIT.y,.31);sc.add(stem);
   const plate=new T.Mesh(new T.CylinderGeometry(.2,.2,.06,28),pM);plate.rotation.x=Math.PI/2;plate.position.set(0,SPLIT.y,.66);sc.add(plate);
   const btn=new T.Mesh(new T.SphereGeometry(.17,28,14,0,Math.PI*2,0,Math.PI/2),bM);btn.rotation.x=Math.PI/2;btn.position.set(0,SPLIT.y,.69);sc.add(btn);
   const lab=label();lab.position.set(0,SPLIT.y-.72,.75);lab.scale.set(.85,.25,1);lab.material.depthTest=false;sc.add(lab);setLabel(lab,'Dose both','Push','#3ddc84');
   [stem,plate,btn].forEach(o=>o.userData.both=true);g.both={btn,t:0}}
  ctx.cam.position.set(0,1.6,5.2);ctx.cam.lookAt(0,1.3,0);g.cam=ctx.cam;
  return g},
 update(g,dt){
  g.t+=dt;
  const need=2.1/(Math.tan(19*Math.PI/180)*g.cam.aspect),d=Math.max(5.2,need);
  g.cam.position.set(0,1.5+.05*d,d);g.cam.lookAt(0,1.35,0);
  // each pour: the chemical runs down the feed, the branch, the drop into the tub; the tub fills to 100; then the pipes
  // drain. With both pouring, the shared feed shows the fuller of the two (its colour: the newer pour's).
  let feed=0,fc=-1;
  for(const s of[0,1]){const f=g.fl[s];if(!f)continue;f.t+=dt;const S=g.side[s];
   if(f.t<FLOW){const u=f.t/FLOW,seg=(a,b)=>Math.max(0,Math.min(1,(u-a)/(b-a)));
    feed=Math.max(feed,seg(0,.25));S.t1.setFill(seg(.25,.5));S.t2.setFill(seg(.5,.65));
    g.lv[s]=f.from+(100-f.from)*seg(.65,1)}
   else{g.lv[s]=100;if(!g.done[s])fill(g,s);const k=Math.max(0,1-(f.t-FLOW)/DRAIN);feed=Math.max(feed,k);S.t1.setFill(k);S.t2.setFill(k);
    if(f.t>=FLOW+DRAIN){g.msg=g.fl[1-s]?'':`${NAME[s]} tub dosed to 100%.`;if(g.done[0]&&g.done[1]&&!g.fl[1-s])g.msg='Both tubs dosed to 100%.';g.fl[s]=null;if(MG.phase==='play')mgPanel()}}
   if(fc<0||f.t<g.fl[fc]?.t)fc=s}
  g.feed.setFill(feed);if(fc>=0)g.feed.lq.material.color.set(g.fl[0]&&g.fl[1]?'#8fa8b8':COL[fc]);
  if(g.both){g.both.t=Math.max(0,g.both.t-dt);g.both.btn.position.z=.69-(g.both.t>0?.05:0)} // the button pushes in
  const blink=Math.floor(g.t*3)%2;
  g.side.forEach((S,s)=>{const lv=g.lv[s],q=lv<8?'r':lv<DOSE_LOW?'a':'g',busy=!!g.fl[s];
   S.lq.scale.y=Math.max(.01,.66*lv/100);S.lq.position.y=.02+S.lq.scale.y/2;
   S.ringM.color.set(q!=='g'&&blink?'#2a2a2a':SLC[q][0]);
   S.indM.color.set(busy?SLC.a[0]:lv<DOSE_LOW?(blink?'#3a2a08':SLC.a[0]):SLC.g[0]);
   setLabel(S.lab,NAME[s],`${lvl(g,s)}%${lv<DOSE_LOW?' · LOW':g.done[s]?' · DOSED':''}`,lv<DOSE_LOW?'#ffc21a':'#3ddc84')})},
 click(g,obj){if(obj.userData.both){dose(g,0);dose(g,1);g.both.t=.18;return}const s=obj.userData.side;if(s!==undefined)dose(g,s)},
 act(g,name,n){if((name==='v'||name==='key')&&(n===0||n===1))dose(g,n);if((name==='v'||name==='key')&&n===2){dose(g,0);dose(g,1)}},
 canFinish:g=>!pouring(g),
 // leaving early (Esc / WASD, minigame.js mgLeftEarly): a dose mid-pour counts as full too
 leave(g){[0,1].forEach(s=>{if(g.fl[s])fill(g,s)});g.fl=[null,null];
  const d=[0,1].filter(s=>g.done[s]);return d.length?`Dosed the washer: ${d.map(s=>NAME[s].toLowerCase()).join(' and ')}.`:''},
 panel(g){const busy=pouring(g),low=[0,1].filter(s=>g.lv[s]<DOSE_LOW);
  return `<h3>Washer chemical dosing</h3>
  <p>Click the <b>left tube</b> to dose the <b>chemical wash</b>, the <b>right tube</b> for the <b>chemical rinse</b>. Each one fills its tub to 100%. You can do both before you leave. A blinking tub is low.</p>
  <p>${[0,1].map(s=>`${NAME[s]}: <b>${lvl(g,s)}%</b>${g.done[s]?' ✔':g.lv[s]<DOSE_LOW?' (low)':''}`).join(' · ')}${g.msg?`<br><i>${g.msg}</i>`:''}</p>
  <button data-act="v" data-n="0">Dose chemical wash (1)</button> <button data-act="v" data-n="1">Dose chemical rinse (2)</button> <button data-act="v" data-n="2">Dose both (3)</button>
  <button class="go" data-act="done" ${busy?'disabled':''}>${busy?'Dosing…':low.length?'Done (a tank is still low)':'Done'}</button>
  <div class="note">Click a tube or press 1 / 2 · the green button in the middle (or 3) doses both · Enter when you're done</div>`},
 finish(g){
  const lines=[];
  g.done.forEach((d,s)=>{if(d){R[TANK[s]]=100;lines.push({ok:true,text:`${NAME[s]} tank dosed to 100%.`})}});
  const still=[0,1].filter(s=>R[TANK[s]]<DOSE_LOW);
  if(still.length)lines.push({ok:false,text:`${still.map(s=>NAME[s]).join(' and ')} still low.`});
  if(!lines.length)lines.push({ok:true,text:'Nothing dosed. Both tanks were fine.'});
  const n=g.done.filter(Boolean).length;if(n)say(`Dosed the washer: ${[0,1].filter(s=>g.done[s]).map(s=>NAME[s].toLowerCase()).join(' and ')}.`);
  return {title:n?'Washer dosed':'Washer dosing',good:!still.length,lines}}
};
}
