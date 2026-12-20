// Shift Lead: DECAPPER mini-game (framework: minigame.js, template: mg-visual.js).
// Real machine: bottles come in 3 at a time and a claw reaches down on top of each one (like an arcade claw machine)
// and pulls the cap off into the scrap bin. Capless bottles pass through untouched.
// Trip: the claw missed. Close-up of the 3 bottles under the claws: one or more still has a cap on (random which and
// how many). Click a bottle (or press 1-3) to send its claw down and pull what's left. The decapper can't restart until
// every bottle is clean. Kinds of leftovers: a cap still on, a cap half pulled (sitting crooked), and from shift 3 a
// torn-off tamper ring left around the neck (smaller, easier to miss). Clicking a clean bottle costs nothing.
{
const S7=1.5,PITCH=.95;
const PROF=[[0,0],[.15,0],[.155,.02],[.155,.14],[.148,.16],[.155,.18],[.155,.3],[.148,.32],[.155,.34],[.155,.42],[.1,.5],[.045,.54],[.045,.6],[.04,.6]];
const TOP=.6*S7,NECK=.045*1.05*S7;
const geo=new T.LatheGeometry(PROF.map(p=>new T.Vector2(p[0]*1.05*S7,p[1]*S7)),40);MG.keep.add(geo);
const CAPC=['#f4f6f7']; // returns' caps are white like the new ones (Justin, Dec 20 2026), as on the floor (bMat.oldCap; Justin, Dec 20 2026: no pink / red caps in the close-ups)
const rr=(a,b)=>a+Math.random()*(b-a);
const CLAW_UP=1.75,CLAW_DOWN=TOP+.16; // claw heights (bottom of the gripper)
const left=g=>g.b.filter(x=>x.prob&&!x.done).length;
function pull(g,n){const x=g.b[n];if(!x||x.anim)return;
 if(!x.prob||x.done){g.msg=`Bottle ${n+1} is already clean.`;return}
 x.done=1;x.anim={t:0};g.msg=''}

MINI.decap={
 start(ctx){
  const sc=ctx.scene,i=ctx.i,st=R.st[i];
  sc.background=new T.Color('#1b2026');
  sc.add(new T.HemisphereLight('#ffffff','#44505c',.9));
  const dl=new T.DirectionalLight('#ffffff',.75);dl.position.set(1,3,3);sc.add(dl);
  const steel=mat('#9aa6b2',{metalness:.55,roughness:.35}),dark=mat('#2a2f35',{roughness:.8}),body=mat(ST[i].col,{roughness:.5});
  const box=(w,h,d,m,x,y,z)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);sc.add(o);return o};
  // belt, side rails, the claw gantry (two posts and a beam) and the red scrap bin off to the left (upstream) side;
  // the belt runs on to the right, where the bottles slide out on restart
  box(6.4,.05,.7,dark,1.1,-.025,0);
  for(const z of[-.38,.38])box(6.4,.12,.04,steel,1.1,.06,z);
  for(const sx of[-1,1])box(.18,2.4,.18,body,sx*1.75,1.2,-.45);
  box(3.7,.22,.3,body,0,2.35,-.45);
  const bin=box(.6,.5,.6,mat('#c0392b'),-2.35,.25,.2);
  // the problems: which bottles, how many and what kind is random; more on later shifts and chat jams
  let n=Math.min(3,rnd([1,1,2])+Math.floor((S.shift-1)/2)+(st.hard?1:0));
  const kinds=S.shift>=3?['cap','cap','tilt','ring']:['cap','cap','tilt'];
  const order=[0,1,2].sort(()=>Math.random()-.5),prob=[null,null,null];
  for(let k=0;k<n;k++)prob[order[k]]=rnd(kinds);
  const g={i,b:[],t:0,msg:'',bin:bin.position.clone(),count:n,exitT:null};
  for(let k=0;k<3;k++){
   const x=(k-1)*PITCH,root=new T.Group();root.position.x=x;sc.add(root);
   const glass=new T.MeshStandardMaterial({color:'#cfe6f7',transparent:true,opacity:.45,roughness:.1,side:T.DoubleSide,depthWrite:false});
   const bm=new T.Mesh(geo,glass);bm.rotation.y=rr(0,6.28);root.add(bm);
   // what's left on top
   const p=prob[k],cm=mat(rnd(CAPC),{roughness:.45});let cap=null;
   if(p==='cap'||p==='tilt'){cap=new T.Mesh(new T.CylinderGeometry(NECK+.012,NECK+.012,.11,24),cm);cap.position.y=TOP+.035;
    if(p==='tilt'){cap.rotation.z=(Math.random()<.5?-1:1)*rr(.35,.6);cap.position.y+=.04;cap.position.x=cap.rotation.z*-.05}}
   if(p==='ring'){cap=new T.Mesh(new T.TorusGeometry(NECK+.006,.014,8,24),cm);cap.rotation.x=Math.PI/2;cap.position.y=TOP-.07}
   if(cap)root.add(cap);
   // the claw over this bottle: a head and three fingers (on the gantry, not the bottle, so the bottle can slide away)
   const claw=new T.Group();claw.position.set(x,CLAW_UP,0);sc.add(claw);
   const rod=new T.Mesh(new T.CylinderGeometry(.03,.03,2.4,10),steel);rod.position.y=1.3;claw.add(rod);
   const head=new T.Mesh(new T.CylinderGeometry(.11,.13,.14,16),body);head.position.y=.12;claw.add(head);
   const fingers=[];
   for(let f=0;f<3;f++){const a=f*Math.PI*2/3,piv=new T.Group();piv.position.set(Math.cos(a)*.1,.06,Math.sin(a)*.1);piv.rotation.y=-a;claw.add(piv);
    const fm=new T.Mesh(new T.BoxGeometry(.025,.16,.04),steel);fm.position.set(0,-.08,0);piv.add(fm);fingers.push(piv)}
   root.traverse(o=>o.userData.mgn=k);claw.traverse(o=>o.userData.mgn=k);
   g.b.push({root,cap,claw,fingers,prob:p,done:0,anim:null});
  }
  ctx.cam.position.set(0,1.75,3.3);ctx.cam.lookAt(0,.7,0);g.cam=ctx.cam;
  return g},
 update(g,dt){
  g.t+=dt;
  // keep all 3 bottles and the bin in view on narrow screens
  const need=(2.9)/(Math.tan(19*Math.PI/180)*g.cam.aspect),k=Math.max(1,need/3.3);
  g.cam.position.set(0,.55+1.2*k,3.3*k);g.cam.lookAt(0,.75,0);
  for(const x of g.b){
   const a=x.anim;
   const open=f=>x.fingers.forEach(p=>p.rotation.z=f); // fingers spread (open) or close on the cap
   if(!a){open(.45);continue}
   a.t+=dt/.55;const t=Math.min(1,a.t);
   // 0-.35 claw drops; .35-.45 grips; .45-.75 lifts with the cap; .75-1 swings the cap off to the bin
   const yDown=CLAW_DOWN-(x.prob==='ring'?.1:0);
   const y=t<.35?CLAW_UP+(yDown-CLAW_UP)*(t/.35):t<.45?yDown:t<.75?yDown+(CLAW_UP-yDown)*((t-.45)/.3):CLAW_UP;
   x.claw.position.y=y;open(t<.35?.45:t<.45?.45-.45*((t-.35)/.1):t<.75?0:.45);
   if(x.cap&&t>=.4&&t<.75){x.cap.rotation.set(x.prob==='ring'?Math.PI/2:0,0,0);x.cap.position.set(0,y-.03,0)}
   if(x.cap&&t>=.75){const u=(t-.75)/.25,bx=g.bin.x-x.root.position.x;x.cap.position.set(bx*u,CLAW_UP-.03-(CLAW_UP-.4)*u*u,g.bin.z*u);if(t>=1)x.cap.visible=false}
   if(a.t>=1)x.anim=null;
  }
  // no Restart click needed (Justin, Dec 20 2026): once the last cap is off and its claw is back up, it restarts by itself
  if(!g.auto&&g.exitT===null&&MG.phase==='play'&&left(g)===0&&g.b.every(x=>!x.anim)){g.auto=true;mgFinish()}
  // restart: once the claws are back up, the 3 clean bottles slide out of the decapper to the right
  if(g.exitT!==null&&g.b.every(x=>!x.anim)){g.exitT+=dt;const u=Math.min(1,g.exitT/.8),e=u*u;
   g.b.forEach((x,k)=>{x.root.position.x=(k-1)*PITCH+e*5;x.root.visible=x.root.position.x<5})}},
 click(g,obj){const n=obj.userData.mgn;if(n!==undefined&&g.exitT===null)pull(g,n)},
 act(g,name,n){if(name==='t'||name==='key')pull(g,n)},
 canFinish:g=>left(g)===0,
 panel(g){const l=left(g);
  return `<h3>Decapper: missed caps</h3>
  <p>The claw missed. Look at the top of each bottle: a <b>cap still on</b>, a cap <b>half pulled</b> (crooked)${S.shift>=3?', or a torn <b>tamper ring</b> left around the neck':''}. Click it to send the claw down and pull it.</p>
  <div class="row">${g.b.map((x,k)=>`<button data-act="t" data-n="${k}">Bottle ${k+1}: ${x.done?'pulled':'claw'}</button>`).join('')}</div>
  <p>${l?`<b>${l}</b> still to pull.`:'All 3 clean.'}${g.msg?` <i>${g.msg}</i>`:''}</p>
  <div class="note">Click a bottle or press 1–3 · no restart button: the decapper restarts by itself once all 3 are clean</div>`},
 finish(g){
  const st=R.st[g.i];st.state='ok';st.hard=0;R.fixed++;g.exitT=0; // bottles slide out behind the results

  R.scrap+=SCRAP_CAP*g.count; // the pulled caps go in the scrap bin too
  const title=`Caps pulled. Decapper restarted.`;say(title);
  return {title,good:true,lines:[{ok:true,text:`Pulled ${g.count} leftover cap${g.count>1?'s':''} into the scrap bin.`}]}}
};
}
