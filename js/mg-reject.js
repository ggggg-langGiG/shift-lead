// Shift Lead: REJECT LANE mini-game (framework: minigame.js, template: mg-visual.js).
// Real line: as full bottles leave the filler, caps come down a chute and the bottle runs into the cap, which seats it.
// Right after the capper a reject station kicks any bottle without a seated cap onto a small side lane.
// Bottles land there when the bulk cap hopper is empty (all of them), when the capper misses a cap now and then, or when
// chat jams the cap chute. They queue against the stopper at the lane's end; once one stands in the photo eye a bottle
// length in from the stopper (LANE_EYE, game.js), the filler stops until the lane is cleared here.
// Close-up: the bottles on the lane. Each one has NO cap (click: a cap drops on and you seat it) or a cap sitting
// CROOKED (click: press it down straight). Once every bottle is capped, push them back onto the line (button or Enter).
// You can do this any time there are bottles in the lane, not only when it's full.
{
const S8=1.1,PITCH=.46;
const PROF=[[0,0],[.15,0],[.155,.02],[.155,.14],[.148,.16],[.155,.18],[.155,.3],[.148,.32],[.155,.34],[.155,.42],[.1,.5],[.045,.54],[.045,.6],[.04,.6]];
const TOP=.6*S8,NECK=.045*1.05*S8;
const geo=new T.LatheGeometry(PROF.map(p=>new T.Vector2(p[0]*1.05*S8,p[1]*S8)),36);MG.keep.add(geo);
const capGeo7=new T.CylinderGeometry(NECK+.01,NECK+.01,.08,20);MG.keep.add(capGeo7);
const SEAT=TOP+.025;
const rr=(a,b)=>a+Math.random()*(b-a);
const left=g=>g.b.filter(x=>!x.ok).length;
function capIt(g,n){const x=g.b[n];if(!x)return;
 if(x.ok){g.msg=`Bottle ${n+1} is capped already.`;return}
 x.ok=1;g.msg='';x.cap.visible=true;
 x.anim={t:0,p0:x.cap.position.clone(),r0:x.cap.rotation.z,y0:x.tilt?x.cap.position.y:SEAT+.5}}

MINI.rej={
 start(ctx){
  const sc=ctx.scene,i=ctx.i;
  sc.background=new T.Color('#1b2026');
  sc.add(new T.HemisphereLight('#ffffff','#44505c',.9));
  const dl=new T.DirectionalLight('#ffffff',.75);dl.position.set(1.5,3,3);sc.add(dl);
  const steel=mat('#9aa6b2',{metalness:.55,roughness:.35}),dark=mat('#2a2f35',{roughness:.8}),body=mat(ST[i].col,{roughness:.5});
  const box=(w,h,d,m,x,y,z)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);sc.add(o);return o};
  const n=Math.min(R.lane.length,LANE+3); // a few more may have been kicked after the eye tripped (already past the filler)
  const span=Math.max(3,n*PITCH+.8);
  // the side lane belt with its rails and end stop, the main line behind it, and the kicker at the left end
  // (only the front rail: the back side is open so the bottles can be pushed across onto the main line)
  box(span,.05,.6,dark,0,-.025,0);
  box(span,.14,.04,steel,0,.07,.33);
  box(.06,.3,.6,steel,span/2,.15,0);
  box(span+1,.05,.6,dark,-.3,-.025,-1.1);
  box(span,.05,.5,dark,0,-.025,-.55);                     // dead plate between the lane and the main line
  box(.5,.7,.4,body,-span/2-.35,.35,-.55);
  const pusher=box(span-.1,.26,.06,mat('#ffc21a',{roughness:.5}),0,.3,.39); // push-back bar (rides just over the front rail)
  // a box of caps at the front
  const tray=box(.5,.12,.35,mat('#c9a16a'),-span/2+.1,.06,.6);
  const capM=mat('#f4f6f7',{roughness:.45}); // new caps are white, like the full jugs on the floor (Justin, Dec 20 2026: they were red and read as pink)
  for(let k=0;k<6;k++){const c=new T.Mesh(capGeo7,capM);c.position.set(tray.position.x-.15+(k%3)*.15,.15,tray.position.z-.07+Math.floor(k/3)*.14);sc.add(c)}
  const g={i,n,b:[],t:0,msg:'',pusher,pushT:null};
  for(let k=0;k<n;k++){
   const lx=(k-(n-1)/2)*PITCH,root=new T.Group();root.position.x=lx;sc.add(root);
   const water=new T.MeshStandardMaterial({color:'#3b8ee0',transparent:true,opacity:.75,roughness:.1});
   root.add(new T.Mesh(geo,water));
   // problem: no cap (most) or a cap sitting crooked; empty-hopper bottles never have a cap
   const tilt=!!R.lane[k].tilt,cap=new T.Mesh(capGeo7,capM);cap.position.y=SEAT;
   if(tilt){const s=Math.random()<.5?-1:1,a=S.shift>=3?rr(.18,.3):rr(.35,.55);cap.rotation.z=s*a;cap.position.y=SEAT+.04;cap.position.x=-s*.03}
   else cap.visible=false;
   root.add(cap);
   root.traverse(o=>o.userData.mgn=k);
   g.b.push({root,cap,tilt,ok:0,anim:null});
  }
  g.span=span;ctx.cam.position.set(0,1.5,3);ctx.cam.lookAt(0,.25,0);g.cam=ctx.cam;
  return g},
 update(g,dt){
  g.t+=dt;
  const need=(g.span/2+.4)/(Math.tan(19*Math.PI/180)*g.cam.aspect),k=Math.max(1,need/3);
  g.cam.position.set(0,.3+1.2*k,3*k);g.cam.lookAt(0,.3,0);
  for(const x of g.b){const a=x.anim;if(!a)continue;a.t=Math.min(1,a.t+dt/.25);const u=1-(1-a.t)*(1-a.t);
   x.cap.position.set(a.p0.x*(1-u),a.y0+(SEAT-a.y0)*u,0);x.cap.rotation.z=a.r0*(1-u);if(a.t>=1)x.anim=null}
  // no push-back button (Justin, Dec 20 2026): once the last cap is on and seated, it pushes them back by itself, once
  if(!g.auto&&MG.phase==='play'&&g.pushT===null&&left(g)===0&&g.b.every(x=>!x.anim)){g.auto=true;mgFinish()}
  // push back: the bar shoves the capped bottles across onto the main line (0-.45 s), they ride off down the line
  // (.45-1.25 s) and the bar pulls back
  if(g.pushT!==null&&g.b.every(x=>!x.anim)){g.pushT+=dt;const t=g.pushT,ez=v=>v<0?0:v>1?1:v*v*(3-2*v),u=ez(t/.45),v=ez((t-.45)/.8);
   g.b.forEach((x,k)=>{x.root.position.z=-1.1*u;x.root.position.x=(k-(g.n-1)/2)*PITCH+v*v*(g.span+1.5);x.root.visible=x.root.position.x<g.span/2+.8});
   g.pusher.position.z=.39-1.23*u+1.23*ez((t-.6)/.5)}},
 click(g,obj){const n=obj.userData.mgn;if(n!==undefined&&g.pushT===null)capIt(g,n)},
 act(g,name,n){if(name==='t'||name==='key')capIt(g,n)},
 canFinish:g=>left(g)===0,
 panel(g){const l=left(g),full=R.st[g.i].state==='trip';
  return `<h3>Reject lane${full?': backed up, filler stopped':''}</h3>
  <p>These bottles came off the capper without a seated cap. Click a bottle with <b>no cap</b> to put one on, or one with a <b>crooked cap</b> to press it down straight. Once they're all capped they go back onto the line by themselves.</p>
  <p>${l?`<b>${l}</b> of ${g.n} still need a cap.`:`All ${g.n} capped.`}${g.msg?` <i>${g.msg}</i>`:''}</p>
  <div class="note">Click the bottles${g.n<=9?` or press 1–${g.n}`:''} · once all are capped they're pushed back onto the line by themselves</div>`},
 finish(g){
  // these bottles leave the lane and merge back onto the line after the reject station (sim() in game.js)
  const done=R.lane.splice(0,g.n);R.back.push(...done);g.pushT=0; // show the push-back behind the results
  const st=R.st[g.i],was=st.state==='trip';
  if(was&&!laneEye()){st.state='ok';R.fixed++} // the eye is clear again: the filler restarts
  const title=`Capped ${g.n} bottle${g.n>1?'s':''} and pushed ${g.n>1?'them':'it'} back onto the line.`;say(title);
  const lines=[{ok:true,text:title}];
  if(R.lane.length)lines.push({ok:false,text:`${R.lane.length} more landed in the lane while you worked.`});
  if(R.caps<=0)lines.push({ok:false,text:'The cap hopper is still empty: load caps or the lane fills right back up.'});
  return {title:was?'Reject lane cleared. Filler running again.':'Reject lane cleared.',good:true,lines}}
};
}
