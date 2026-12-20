// Shift Lead: ROBOT HEAD mini-game, shared by the UNLOAD and the LOAD robot (framework: minigame.js, template: mg-visual.js).
// Real robots: each arm has a head that grabs 8 bottles at a time (4 wide x 2 deep) by the neck, swings around and
// places them (unload: from the rack onto the belt; load: from the belt into the rack).
// Trip: a grab went wrong. Close-up of the 4x2 head. One or more bottles (random which, how many, what kind):
//  - CROOKED: hanging at an angle, half out of its gripper cup. Click it to reseat it.
//  - GAP: the bottle dropped. Its cup is empty and the bottle lies on the belt below. Click the dropped bottle (or the
//    empty cup) to clear it.
// Once every problem is fixed, restart: the head lifts and the arm swings back into its cycle.
// More problems on later shifts and on chat-caused trips (st.hard); from shift 3 the crooked ones lean less.
// Clicking a bottle that's gripped fine costs nothing.
{
const S9=1.1,PX=.46,PZ=.62; // bottle scale, spacing across (4) and deep (2)
const PROF=[[0,0],[.15,0],[.155,.02],[.155,.14],[.148,.16],[.155,.18],[.155,.3],[.148,.32],[.155,.34],[.155,.42],[.1,.5],[.045,.54],[.045,.6],[.04,.6]];
const H9=.6*S9,RB9=.155*1.05*S9,HY=1.75; // bottle height, body radius, head plate height
const geo=new T.LatheGeometry(PROF.map(p=>new T.Vector2(p[0]*1.05*S9,p[1]*S9)),32);MG.keep.add(geo);
const capG=new T.CylinderGeometry(.055*S9,.055*S9,.07,16);MG.keep.add(capG);
const rr=(a,b)=>a+Math.random()*(b-a);
const slotPos=k=>[(k%4-1.5)*PX,(k<4?1:-1)*PZ/2]; // slots 1-4: front row, 5-8: back row
const left=g=>g.b.filter(x=>x.prob&&!x.fixed).length;
function fix(g,k){const x=g.b[k];if(!x)return;
 if(!x.prob||x.fixed){g.msg=`Slot ${k+1} is gripped fine.`;return}
 x.fixed=1;g.msg='';x.anim={t:0,p0:x.bot.position.clone(),q0:x.bot.quaternion.clone()}}

function robotGame(kind){return{
 // Justin: orbit all the way round the head (drag, or arrow keys; WASD leaves the close-up) and zoom with the wheel, to see which bottles fell out
 orbit:{full:true,yaw:0,pmin:-.55,pmax:.9,zoom:[.4,1.6]},
 start(ctx){
  const sc=ctx.scene,i=ctx.i,st=R.st[i],load=kind==='load';
  sc.background=new T.Color('#1b2026');
  sc.add(new T.HemisphereLight('#ffffff','#44505c',.9));
  const dl=new T.DirectionalLight('#ffffff',.75);dl.position.set(1.5,4,3);sc.add(dl);
  const steel=mat('#9aa6b2',{metalness:.55,roughness:.35}),dark=mat('#2a2f35',{roughness:.8}),body=mat(ST[i].col,{roughness:.5});
  // what's under the head: the bottle belt (load) or the face of a black rack (unload)
  // Justin (Dec 18 2026): these used to block the view as grey bars when you orbit round. Now they fade to a faint
  // ghost whenever they're between the camera and the head (update), so the head and the rack show from every angle.
  const fadeM=(c,o)=>mat(c,Object.assign({transparent:true},o));
  const beltM=fadeM('#2a2f35',{roughness:.8}),belt=new T.Mesh(new T.BoxGeometry(4.6,.08,2.2),beltM);belt.position.set(0,-.04,.1);sc.add(belt);
  const rackM=fadeM('#16181b',{roughness:.6});
  // (the unload close-up's 4 grey rack bars behind the head are gone, Justin Dec 20 2026: the load one never had them)
  belt.raycast=()=>{}; // clicks go through them to the bottles
  // the head: arm wrist from above, a plate, 8 gripper cups
  const head=new T.Group();head.position.y=HY;sc.add(head);
  const wrist=new T.Mesh(new T.BoxGeometry(.3,1.6,.3),body);wrist.position.y=.85;head.add(wrist);
  const plate=new T.Mesh(new T.BoxGeometry(4*PX+.3,.14,2*PZ+.3),body);head.add(plate);
  const cupG=new T.CylinderGeometry(.09,.12,.14,16),cupM=mat('#c9ced4',{metalness:.5,roughness:.3});
  // the problems: which slots, how many and what kind is random
  const n=Math.min(4,rnd([1,1,2])+Math.floor((S.shift-1)/2)+(st.hard?1:0)),subtle=S.shift>=3;
  const order=[...Array(8).keys()].sort(()=>Math.random()-.5),prob=Array(8).fill(null);
  for(let k=0;k<n;k++)prob[order[k]]=k===0?rnd(['crooked','gap']):rnd(['crooked','crooked','gap']);
  const g={i,kind,head,b:[],t:0,msg:'',swing:-1,beltM,rackM};
  const bm=()=>load?new T.MeshStandardMaterial({color:'#3b8ee0',transparent:true,opacity:.85,roughness:.15}):
   new T.MeshStandardMaterial({color:'#cfe6f7',transparent:true,opacity:.5,roughness:.1,side:T.DoubleSide,depthWrite:false});
  for(let k=0;k<8;k++){const [x,z]=slotPos(k),p=prob[k];
   const cup=new T.Mesh(cupG,cupM);cup.position.set(x,-.13,z);cup.userData.mgn=k;head.add(cup);
   // the bottle hangs by its neck under the cup (a child of the head so it swings away with it)
   const bot=new T.Group();bot.add(new T.Mesh(geo,bm()));
   if(load||Math.random()<.85){const c=new T.Mesh(capG,mat(load?'#ff4a3d':rnd(['#1f6fd1','#ff4a3d','#f4f4f4']),{roughness:.45}));c.position.y=H9+.02;bot.add(c)}
   bot.position.set(x,-.15-H9,z);head.add(bot);
   if(p==='crooked'){const a=(subtle?rr(.13,.2):rr(.3,.45))*(Math.random()<.5?-1:1);
    // pivot about the neck: tilt, and slip down a little out of the cup
    if(Math.random()<.6)bot.rotation.z=a;else bot.rotation.x=a;
    const dx=Math.sin(bot.rotation.z)*H9,dz=-Math.sin(bot.rotation.x)*H9;bot.position.x+=dx;bot.position.z+=dz;bot.position.y-=subtle?.04:.09}
   if(p==='gap'){head.remove(bot);sc.add(bot); // dropped: lying on its side on the belt below, in front so you can see it
    bot.rotation.set(0,rr(-.6,.6),Math.PI/2);bot.position.set(x+rr(-.2,.2),RB9,rr(.55,.95))}
   bot.traverse(o=>o.userData.mgn=k);
   g.b.push({bot,cup,prob:p,fixed:0,anim:null,home:new T.Vector3(x,-.15-H9,z)});
  }
  ctx.cam.position.set(0,2.55,3.6);ctx.cam.lookAt(0,.95,0);g.cam=ctx.cam;
  return g},
 update(g,dt){
  g.t+=dt;
  const need=(2.6)/(Math.tan(19*Math.PI/180)*g.cam.aspect),k=Math.max(1,need/3.6);
  // orbit round the head's middle: MG.orb.yaw turns, pitch tilts (from the normal view), zoom moves in and out
  const D=Math.hypot(1.6,3.6)*k*MG.orb.zoom,el=Math.atan2(1.6,3.6)+MG.orb.pitch,yw=MG.orb.yaw;
  g.cam.position.set(Math.sin(yw)*Math.cos(el)*D,.95+Math.sin(el)*D,Math.cos(yw)*Math.cos(el)*D);g.cam.lookAt(0,.95,0);
  // fade what's in the way: the rack bars once the camera swings round behind them, the belt slab from below
  const fade=(m,inWay)=>{const tg=inWay?.12:1;m.opacity+=(tg-m.opacity)*Math.min(1,dt*10);m.depthWrite=m.opacity>.9};
  fade(g.rackM,g.cam.position.z<-.6);fade(g.beltM,g.cam.position.y<.1);
  for(const x of g.b){const a=x.anim;if(!a)continue;a.t=Math.min(1,a.t+dt/.3);const u=1-(1-a.t)*(1-a.t);
   if(x.prob==='crooked'){x.bot.position.lerpVectors(a.p0,x.home,u);x.bot.quaternion.copy(a.q0).slerp(new T.Quaternion(),u)}
   else{x.bot.position.set(a.p0.x+u*3.2,a.p0.y,a.p0.z);if(a.t>=1)x.bot.visible=false} // the dropped bottle gets pulled clear
   if(a.t>=1)x.anim=null}
  // restarts by itself once the head is good and the last fix has finished moving (Justin, Dec 20 2026: the yellow
  // button got in the way of clicking the dropped bottles low down); once only. No Restart button on the panel any more (Enter still works).
  if(!g.auto&&MG.phase==='play'&&left(g)===0&&!g.b.some(x=>x.anim)){g.auto=true;mgFinish()}
  // after the restart: the head lifts and the arm swings it back out into its cycle
  if(g.swing>=0){g.swing+=dt;const s=g.swing;g.head.position.y=HY+Math.min(1,s/.35)*.45;
   const r=Math.max(0,s-.35)*1.6;g.head.position.x=Math.sin(Math.min(r,1.3))*5;g.head.rotation.y=-Math.min(r,1.3)*.6}},
 click(g,obj){const n=obj.userData.mgn;if(n!==undefined)fix(g,n)},
 act(g,name,n){if(name==='key'&&n<8)fix(g,n)},
 canFinish:g=>left(g)===0,
 // no panel while playing (Justin, Dec 20 2026: the instructions covered the belt / shelf where dropped bottles lie):
 // an empty panel makes minigame.js mgPanel hide #mg; the results screen still shows. Click crooked / dropped bottles
 // (keys 1-4 front row, 5-8 back row), drag or arrows to look round, scroll to zoom; it restarts by itself.
 panel(g){return ''},
 finish(g){
  const st=R.st[g.i];st.state='ok';st.hard=0;R.fixed++;g.swing=0;
  const crooked=g.b.filter(x=>x.prob==='crooked').length,gaps=g.b.filter(x=>x.prob==='gap').length,lines=[];
  if(crooked)lines.push({ok:true,text:`Reseated ${crooked} crooked bottle${crooked>1?'s':''}.`});
  if(gaps)lines.push({ok:true,text:`Cleared ${gaps} dropped bottle${gaps>1?'s':''}.`});
  lines.push({ok:true,text:'The arm swings back into its cycle.'});
  const title=`${nm(g.i)} restarted.`;say(title);
  return {title,good:true,lines}}
}}
MINI.unload=robotGame('unload');
MINI.load=robotGame('load');
}
