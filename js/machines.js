// Shift Lead 3c: machine models (loads after parts.js). makeStation(s,i) builds one station from Justin's plant photos
// (shapes and colours only, no names, logos or labels) and returns what the game needs (lights, label, robot arm,
// drop / pick zone, washer dose button, reject lane spots, decapper bins, floor footprint).
// Every machine stands on legs or an inset plinth, so no face lies on top of another one (the old flicker along the
// bottom edge of each machine came from a base box and a body box sharing their side faces).
// Box stations (decapper, sniffer, leak tester, filler, capper) are turned so their belt runs along local z (stRot).
const localIn=(i,r)=>{const n=inN(i);return [n[0]*Math.cos(r)-n[1]*Math.sin(r),n[0]*Math.sin(r)+n[1]*Math.cos(r)]}; // inside of the loop, station-local [x,z]

// alert icons over a machine that needs you (Justin, Dec 2026): seen from far away (through machines, a fixed size on
// screen) so you can find problems; red = down / tripped, amber = needs attention (purge, bin full, tank low...)
const alertTex=(bg,fg,tri)=>canvasTex(128,128,(g,w,h)=>{g.fillStyle=bg;g.strokeStyle='#111';g.lineWidth=8;g.beginPath();
 if(tri){g.moveTo(64,8);g.lineTo(122,116);g.lineTo(6,116);g.closePath()}else g.arc(64,64,56,0,7);g.fill();g.stroke();
 g.fillStyle=fg;g.font='900 82px Barlow, Arial, sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('!',64,tri?78:68)});
const alertMat={r:new T.SpriteMaterial({map:alertTex('#ff3b30','#fff',false),depthTest:false,depthWrite:false,sizeAttenuation:false,toneMapped:false}),
 a:new T.SpriteMaterial({map:alertTex('#ffb21a','#111',true),depthTest:false,depthWrite:false,sizeAttenuation:false,toneMapped:false})};
function alertSprite(){const sp=new T.Sprite(alertMat.r);sp.scale.set(.045,.045,1);sp.renderOrder=10;sp.visible=false;sp.raycast=()=>{};return sp}
function makeStation(s,i){
 const g=new T.Group(),o={arm:null,zone:null,chute:null,dose:null,lane:null,binAt:null,scrapFill:null,slot:null,dc:null,capQ:null,kick:null,big:null,
  rect:[-SW/2,SW/2,-SD/2,SD/2],lampAt:[SW/2-.5,s.h+.6,-SD/2+.5],labY:null,panelAt:null,noPanel:false};
 g.position.set(wx(pos[i][0]),0,wz(pos[i][1]));
 if(s.k==='rej')mRej(g,s,i,o);else if(s.robot)mRobot(g,s,i,o);else if(s.wash)mWash(g,s,i,o);else if(s.k==='vis')mVis(g,s,i,o);
 else if(s.k==='sniff')mSniff(g,s,i,o);else if(s.k==='leak'||s.k==='fill')mSlots(g,s,i,o);else if(s.k==='decap')mDecap(g,s,i,o);else mCap(g,s,i,o);
 // status: a small stack light up top (green / amber / red, render.js setStack) and a lamp on the control panel at eye
 // level (first person). Without a set panel spot the lamp goes on the face toward the walking area.
 const stack=stackLight(g,o.lampAt[0],o.lampAt[1]-.2,o.lampAt[2]);
 let panel=null;
 if(!o.noPanel){let pa=o.panelAt;if(!pa){const li=localIn(i,g.rotation.y),[x0,x1,z0,z1]=o.rect;
   pa=Math.abs(li[0])>=Math.abs(li[1])?[li[0]>0?x1-.05:x0+.05,1.65,(z0+z1)/2]:[(x0+x1)/2,1.65,li[1]>0?z1-.05:z0+.05]}
  panel=panelLight(g,...pa)}
 const alert=alertSprite();
 const ring=new T.Mesh(new T.RingGeometry(3.4,3.8,48),new T.MeshBasicMaterial({color:'#ff4a3d',transparent:true,opacity:.8,side:T.DoubleSide,toneMapped:false,depthWrite:false}));
 ring.rotation.x=-Math.PI/2;ring.position.y=.03;ring.visible=false;g.add(ring);
 const sel=new T.Mesh(new T.RingGeometry(3.9,4.1,48),new T.MeshBasicMaterial({color:'#ffffff',side:T.DoubleSide,toneMapped:false}));
 sel.rotation.x=-Math.PI/2;sel.position.y=.04;sel.visible=false;g.add(sel);
 // name tag: hidden until you walk up within a few metres (render.js fades it in and out); the alert icon sits above it
 const lab=label();lab.position.set(0,o.labY!==null?o.labY:(s.robot?2.9:s.h)+1.9,0);lab.material.opacity=0;lab.visible=false;g.add(lab);
 let hw,hd,cx=g.position.x,cz=g.position.z;
 if(s.wash){
  lab.scale.set(1.8,.525,1);lab.position.y=s.h+2.5;ring.scale.setScalar(.75);sel.scale.setScalar(.75);
  const ax=washerAxis(pos);hw=ax[1]===0?WSTEP/40:3.0;hd=ax[1]===0?3.0:WSTEP/40; // across: housing, pumps behind, dose buttons in front
  if(WASH.indexOf(i)===0){const big=label();big.scale.set(3,.875,1);big.position.set(WSTEP/20*(WASH.length-1)/2,s.h+4.1,0);setLabel(big,'WASHER','4 sections','#29c4d6');big.material.opacity=0;big.visible=false;g.add(big);o.big=big}
 }else{
  // floor footprint: the station's local rectangle, turned into a world box
  g.updateMatrixWorld(true);const [x0,x1,z0,z1]=o.rect,cs=[[x0,z0],[x1,z0],[x0,z1],[x1,z1]].map(([x,z])=>new T.Vector3(x,0,z).applyMatrix4(g.matrixWorld));
  const xs=cs.map(v=>v.x),zs=cs.map(v=>v.z);cx=(Math.min(...xs)+Math.max(...xs))/2;cz=(Math.min(...zs)+Math.max(...zs))/2;
  hw=(Math.max(...xs)-Math.min(...xs))/2;hd=(Math.max(...zs)-Math.min(...zs))/2}
 if(s.k==='rej'){ring.scale.setScalar(.55);sel.scale.setScalar(.6);lab.scale.set(1.8,.525,1);g.updateMatrixWorld(true);o.lane=new T.Matrix4().multiplyMatrices(g.matrixWorld,o.lane)} // lane frame -> world
 if(o.binAt){const r=g.rotation.y,[x,z]=o.binAt;o.binAt=[x*Math.cos(r)+z*Math.sin(r),-x*Math.sin(r)+z*Math.cos(r)]} // bin spot: local -> world offset
 alert.position.set(s.wash?0:lab.position.x,lab.position.y+.95,lab.position.z);g.add(alert);
 g.traverse(x=>x.userData.st=i);
 return {g,stack,panel,alert,ring,sel,lab,big:o.big,arm:o.arm,zone:o.zone,chute:o.chute,hw,hd,cx,cz,dose:o.dose,lane:o.lane,binAt:o.binAt,scrapFill:o.scrapFill,
  slot:o.slot,dc:o.dc,capQ:o.capQ,kick:o.kick,tank:o.tank||null,tankFill:o.tankFill||null,doseL:o.doseL||null,wscr:o.wscr||null};
}

// stainless cabinet on legs: lower cabinet to .95, glass sides up to y1 (stainless posts), a stainless housing up to y2.
// The belt runs along z through doorways in the two end faces (bottles pass at x=0, y 1.02-1.65).
function cabinet(K,hw,hl,y1,y2){
 for(const x of[-1,1])for(const z of[-1,0,1]){K.cyl(.035,.45,M.steel,x*(hw-.1),.225,z*(hl-.12));K.cyl(.06,.02,M.dark,x*(hw-.1),.01,z*(hl-.12))}
 K.box(hw*2,.5,hl*2,M.steel,0,.7,0);
 for(const x of[-1,1])for(const z of[-1,-1/3,1/3,1])K.box(.06,y1-.95,.06,M.steel,x*(hw-.03),(y1+.95)/2,z*(hl-.03));
 const pw=2*hl/3-.08;for(const x of[-1,1])for(const z of[-1,0,1])K.box(.01,y1-1,pw,M.glass,x*(hw-.03),(y1+.95)/2,z*2*hl/3);
 for(const z of[-1,1]){for(const x of[-1,1])K.box(hw-.38,.78,.01,M.glass,x*(hw+.3)/2,1.35,z*(hl-.03));K.box(2*hw-.12,y1-1.76,.01,M.glass,0,(y1+1.75)/2,z*(hl-.03))}
 K.box(hw*2+.04,y2-y1,hl*2+.04,M.steel,0,(y1+y2)/2,0);K.box(hw*2-.3,.05,hl*2-.3,M.steelDk,0,y2+.025,0);
 aoDecal(K.g,hw*2,hl*2,0,0)}
// touchscreen + red e-stop on a side arm, on the cabinet face toward the inside of the loop (local x side sx)
function touchPanel(K,sx,hw,z){K.box(.3,.05,.05,M.steel,sx*(hw+.15),1.62,z);K.box(.07,.42,.56,M.steel,sx*(hw+.33),1.62,z);
 K.box(.012,.3,.42,M.screen,sx*(hw+.37),1.66,z);const e=K.cyl(.045,.05,M.red,sx*(hw+.385),1.45,z+.2);e.rotation.z=Math.PI/2;
 const b=K.cyl(.06,.012,M.yel,sx*(hw+.37),1.45,z+.2);b.rotation.z=Math.PI/2}

// ---------- robots (unload / load) ----------
// Turned so local +z points out to the rack conveyor. A yellow industrial arm on a grey pedestal, a 4x2 ring-style
// gripper head. The pedestal stands 1.95 m out, so there is a clear gap between the bottle belt (the drop / pick zone at
// the robot's middle) and the rack conveyor (its near edge 3.05 m out), and the head never dips into either. The arm is
// a two-link arm solved every frame (armIK in render.js) so its joints stay together wherever the wrist goes.
// The cell is fenced with black mesh (openings where the bottle belt runs through, with yellow light-curtain posts,
// and curtain posts at both ends of the rack side, where the arm reaches into the racks).
const PZ=1.95,SH_Y=.82,L1=1.25,L2=1.45,HEAD_DROP=.55,LW=.35,CELL=[-3.2,3.2,-1.75,2.9]; // (the sides end at 2.9: the rack conveyor's corner table and its bumper start at 2.97)
function mRobot(g,s,i,o){
 const rp=rackPath(),r=Math.atan2(rp.n[0],rp.n[1]);g.rotation.y=r;const K=kit(g),load=s.k==='load';
 K.box(1.5,.05,1.5,M.galv,0,.025,PZ);K.box(1,.93,1,M.grey,0,.515,PZ);K.box(1.2,.07,1.2,M.grey,0,1.015,PZ);
 for(const x of[-.65,.65])for(const z of[-.65,.65])K.cyl(.035,.03,M.dark,x,.065,PZ+z);
 aoDecal(g,1.6,1.6,0,PZ,.6);
 const arm=new T.Group();arm.position.set(0,1.05,PZ);g.add(arm);const A=kit(arm);
 A.cyl(.56,.2,M.yel,0,.1,0,null,.6,32);A.box(.72,.5,.8,M.yel,0,.45,.05);
 {const h=A.cyl(.3,.86,M.yel,0,SH_Y,0);h.rotation.z=Math.PI/2;for(const x of[-.52,.52]){const m=A.cyl(.16,.2,M.grey,x,SH_Y,0);m.rotation.z=Math.PI/2}}
 A.box(.55,.5,.4,M.dark,0,.55,.55); // counterweight at the back
 const lower=A.box(.32,.32,1,M.yel,0,0,0),upper=A.box(.25,.25,1,M.yel,0,0,0),cable=A.box(.06,.06,1,M.black,0,0,0);
 const elbow=A.cyl(.22,.5,M.yel,0,0,0);elbow.rotation.z=Math.PI/2;const emot=A.cyl(.15,.16,M.grey,0,0,0);emot.rotation.z=Math.PI/2;
 const wristG=new T.Group();arm.add(wristG);const Wk=kit(wristG);
 {const h=Wk.cyl(.13,.34,M.dark,0,0,0);h.rotation.z=Math.PI/2}Wk.box(.15,HEAD_DROP-.04,.15,M.dark,0,-HEAD_DROP/2,0);
 const hyG=new T.Group();hyG.position.y=-HEAD_DROP;wristG.add(hyG);const head=new T.Group();hyG.add(head);const H=kit(head);
 H.box(1.55,.07,.8,M.alu,0,0,0);for(const z of[-.4,.4])H.box(1.55,.06,.05,M.dark,0,.065,z);H.box(.3,.1,.3,M.dark,0,.08,0);
 // 8 ring grippers (4 x 2): a ring round each neck on two hangers, a cup over the cap; the held bottles hang below
 const ringG=new T.TorusGeometry(.13,.016,8,28),carry=new T.Group();head.add(carry);
 for(let c=0;c<4;c++)for(let rr=0;rr<2;rr++){const x=-.525+c*.35,z=(rr?1:-1)*LW/2;
  const ring=H.mesh(ringG,M.alu,x,-.13,z);ring.rotation.x=Math.PI/2;for(const sx of[-1,1])H.box(.014,.1,.014,M.alu,x+sx*.13,-.085,z);
  H.cyl(.065,.05,M.dark,x,-.055,z);
  const bt=new T.Mesh(bGeo,load?bMat.f:bMat.e);bt.position.set(x,-.68,z);bt.castShadow=true;
  if(load||Math.random()<.85){const cp=new T.Mesh(capGeo,load?bMat.cap:bMat.oldCap);cp.position.y=.62;bt.add(cp)}carry.add(bt)} // returns still have their old caps
 carry.visible=false;
 // ---- drop zone (unload) / pick zone (load): two chain belts of 4 side by side, laid along the belt direction ----
 // zone-local +x = downstream, lane 1 at z=0 (in line with the single lane), lane 2 at z=-LW. render.js (drawZone)
 // places the bottles at x = u/20 (map units along the belt from the robot's middle).
 const d=beltDir(i),dl=[d[0]*Math.cos(r)-d[1]*Math.sin(r),d[0]*Math.sin(r)+d[1]*Math.cos(r)],phi=Math.atan2(-dl[1],dl[0]);
 const zg=new T.Group();zg.rotation.y=phi;g.add(zg);const Z=kit(zg),unl=!load,ZL=S0/20,ZM=(S0+ML)/20,ZE=ZEND/20;
 const x0=unl?-.78:-(ZM+.08),x1=unl?ZM+.08:.78,len=x1-x0,xc=(x0+x1)/2,lanes=[];
 for(let l=0;l<2;l++){const {t,m}=chainMat();t.repeat.set(len/CHAIN_TILE,1);Z.box(len,.04,.32,[M.steel,M.steel,m,M.steel,M.steel,M.steel],xc,1,-l*LW);lanes.push(t)}
 Z.box(len,.16,LW+.46,M.steel,xc,.895,-LW/2);Z.box(len,.006,.014,M.dark,xc,1.023,-LW/2); // frame under both belts, the seam between them
 for(const x of[x0+.1,x1-.1])for(const z of[.12,-LW-.12])Z.box(.05,.82,.05,M.steel,x,.41,z);
 const rail=(xA,zA,xB,zB)=>{const L=Math.hypot(xB-xA,zB-zA);for(const y of[1.22,1.38]){const b=Z.box(L,.035,.02,M.alu,(xA+xB)/2,y,(zA+zB)/2);b.rotation.y=Math.atan2(-(zB-zA),xB-xA)}};
 const xs=unl?ZL+.05:-(ZL+.05),xf=unl?ZM:-ZM,xe=unl?ZE:-ZE; // lane 2's funnel runs from xs to xf (starting just past the last spot, so the jug standing there clears it); single lane from xf to xe
 rail(x0,.2,x1,.2);rail(unl?x0:xs,-LW-.2,unl?xs:x1,-LW-.2);rail(xs,-LW-.2,xf,-.2);rail(xf,-.2,xe,-.2);rail(xf<0?xe:x1,.2,xf<0?x0:xe,.2);
 // transfer to / from the single-lane chain: a dead plate of small rollers and a few steel rollers
 {const ta=unl?x1:-ZE,tb=unl?ZE:x0;Z.box(tb-ta,.12,.42,M.steel,(ta+tb)/2,.92,0);
  for(let k=0;k<5;k++){const c=Z.cyl(.012,.3,M.alu,unl?x1+.02+k*.026:x0-.02-k*.026,1.008,0);c.rotation.x=Math.PI/2}
  for(let k=0;k<3;k++){const c=Z.cyl(.025,.32,M.alu,unl?x1+.17+k*.04:x0-.17-k*.04,.995,0);c.rotation.x=Math.PI/2}}
 // each lane has its own gear motor, mounted outside its belt
 const mx=unl?x0+.3:x1-.3;gearMotor(zg,mx,.86,.27,0);gearMotor(zg,mx,.86,-LW-.27,Math.PI);
 const leds=[];
 if(unl){
  // photo eyes on posts at the end of each lane, and an overhead bar with two sensors that check the head is clear
  for(const [l,z,ry] of[[0,.3,Math.PI/2],[1,-LW-.3,-Math.PI/2]]){Z.box(.03,1.1,.03,M.steel,ZL+.2,.55,z);leds.push(photoEye(zg,ZL+.2,1.12,z,ry))}
  for(const z of[.4,-LW-.4])Z.box(.06,2.05,.06,M.steel,x0-.15,1.025,z);Z.box(.08,.08,LW+.86,M.steel,x0-.15,2.06,-LW/2);
  const bar=[0,-LW].map(z=>{Z.box(.08,.06,.08,M.orange,x0-.15,1.99,z);const lm=glow(LED.g.clone());Z.mesh(ledG,lm,x0-.15+.05,1.99,z);return lm});
  anims.push(()=>{if(!R)return;for(let l=0;l<2;l++)leds[l].color.copy(R.drop[l].length?LED.a:LED.g);
   const c=arm.userData.cy,low=!!c&&c.k>=ARM_AWAY;bar.forEach(m=>m.color.copy(low?LED.r:LED.g))});
 }else{
  // photo eyes with round reflectors across each lane at its far end
  for(const [l,x,z,ry] of[[0,.6,.3,Math.PI/2],[1,.7,-LW-.3,-Math.PI/2]]){leds.push(photoEye(zg,x,1.12,z,ry));reflector(zg,x,1.12,l?.3:-LW-.3,l?Math.PI/2:-Math.PI/2)}
  // splitter: a grey overhead frame with pneumatic cylinders and guide wheels over the split; a paddle sends bottles
  // to lane 1, then lane 2; a stop pin holds back the incoming line while both lanes hold 4
  // (the frame stops short of the pick spots, so the head can dip onto the bottles without going through it)
  const fx0=-ZM-.12,fx1=-.92;for(const x of[fx0,fx1])for(const z of[.36,-LW-.36])Z.box(.07,1.95,.07,M.grey,x,.975,z);
  for(const z of[.36,-LW-.36])Z.box(fx1-fx0+.07,.08,.08,M.grey,(fx0+fx1)/2,1.95,z);for(const x of[fx0,fx1])Z.box(.08,.08,LW+.8,M.grey,x,1.95,-LW/2);
  for(const z of[0,-LW]){Z.cyl(.04,.32,M.alu,(fx0+fx1)/2,1.74,z);Z.cyl(.012,.2,M.steel,(fx0+fx1)/2,1.5,z)}
  for(const x of[fx0+.12,fx1-.12])Z.cyl(.06,.04,M.dark,x,1.3,-LW-.17);
  const gate=new T.Group();gate.position.set(fx0+.05,1.27,-LW/2);zg.add(gate);kit(gate).box(.5,.22,.014,M.steel,.25,0,0);
  const pin=Z.cyl(.025,.3,M.steel,fx0-.12,1.45,0);
  anims.push((dt)=>{if(!R)return;const n0=R.pick.filter(p=>!p.l),n1=R.pick.filter(p=>p.l);
   [n0,n1].forEach((ln,l)=>leds[l].color.copy(ln.length>=4&&ln.every(p=>p.u>=p.e)?LED.a:LED.g));
   const hold=R.pick.length>=8||!!R.pickWait,tg=n0.length>=4?-.5:0;gate.rotation.y+=(tg-gate.rotation.y)*Math.min(1,dt*10);
   pin.position.y+=((hold?1.2:1.45)-pin.position.y)*Math.min(1,dt*12)});
 }
 const zm=[];for(let k=0;k<8;k++){const m=new T.Mesh(bGeo,load?bMat.f:bMat.e);m.position.y=1.03;m.castShadow=true;m.visible=false;
  if(load||Math.random()<.85){const c=new T.Mesh(capGeo,load?bMat.cap:bMat.oldCap);c.position.y=.62;m.add(c)}zg.add(m);zm.push(m)}
 o.zone={m:zm,lanes,prev:[null,null]};
 // the head's spot over the middle of the two lanes, and the pose that puts it there (render.js robot cycle)
 const zc=[-LW/2*Math.sin(phi),-LW/2*Math.cos(phi)],t=[zc[0],zc[1]-PZ],yawB=Math.atan2(-t[0],-t[1]);
 const hy=Math.atan2(Math.sin(phi-yawB),Math.cos(phi-yawB));
 const B={yaw:yawB,R:Math.hypot(t[0],t[1]),y:1.61,rot:0,hy};
 arm.userData={carry,load,lower,upper,cable,elbow,emot,wristG,hyG,head,n:0,lo:0,hi:0,B};
 arm.rotation.y=B.yaw;wristG.position.set(0,B.y,-B.R);hyG.rotation.y=B.hy;armIK(arm.userData); // parked over the belt until clock-in
 o.arm=arm;
 // ---- the cell: mesh fencing, openings for the bottle belt, light curtains ----
 g.updateMatrixWorld(true);const inv=g.matrixWorld.clone().invert(),loc=p=>new T.Vector3(wx(p[0]),0,wz(p[1])).applyMatrix4(inv);
 const [cx0,cx1,cz0,cz1]=CELL,edges=[{a:[cx0,cz0],b:[cx1,cz0]},{a:[cx0,cz0],b:[cx0,cz1]},{a:[cx1,cz0],b:[cx1,cz1]}];
 // Justin (Dec 2026): thin, light mesh you can see the robot through; the side facing the walkway (local -z, toward the
 // bottle belt and the loop) is a low 1.1 m panel with a yellow top rail, so the robot is in plain view from the floor
 const cor=[false,false];
 for(const e of edges){const horiz=e.a[1]===e.b[1],gaps=[],fo=horiz?{h:1.1,yellow:true}:{};
  for(const q of segs){const A=loc(q.a),B=loc(q.b),c=horiz?e.a[1]:e.a[0],pa=horiz?A.z:A.x,pb=horiz?B.z:B.x;
   if((pa-c)*(pb-c)>0||pa===pb)continue;const f=(c-pa)/(pb-pa),u=horiz?A.x+f*(B.x-A.x):A.z+f*(B.z-A.z),lo=horiz?e.a[0]:e.a[1],hi=horiz?e.b[0]:e.b[1];
   if(u>lo&&u<hi)gaps.push(u)}
  const lo=horiz?e.a[0]:e.a[1],hi=horiz?e.b[0]:e.b[1],pt=u=>horiz?[u,e.a[1]]:[e.a[0],u];let cur=lo;
  // a belt crossing the fence line gets an opening at least .65 m each side of it (it may cross at an angle), with a
  // light-curtain post either side; openings that overlap merge into one
  // a side run starts on the low front panel's yellow corner post (cor: it has one there), so its own post only goes on top
  const f0=!horiz&&cor[e.a[0]===cx0?0:1]?{p0:1.1}:fo;
  const ops=[];for(const u of gaps.sort((p,q)=>p-q)){const g0=u-.65,g1=u+.65;if(ops.length&&g0<=ops[ops.length-1][1])ops[ops.length-1][1]=g1;else ops.push([g0,g1])}
  for(const [g0,g1] of ops){if(g0>cur)fence(g,...pt(cur),...pt(g0),cur===lo?f0:fo);
   for(const [v,sg] of[[g0,1],[g1,-1]]){if(v<=lo||v>=hi)continue;const [x,z]=pt(v);curtainPost(g,x,z,horiz?(sg>0?0:Math.PI):(sg>0?-Math.PI/2:Math.PI/2),horiz?1.1:1.9)}cur=g1}
  if(hi>cur)fence(g,...pt(cur),...pt(hi),cur===lo?f0:fo);if(horiz){cor[0]=!ops.length||ops[0][0]-lo>=.15;cor[1]=!ops.length||hi-ops[ops.length-1][1]>=.15}}
 curtainPost(g,cx0,cz1-.05,0);curtainPost(g,cx1,cz1-.05,Math.PI);
 // a small stack light on the cell's front corner post, and a little control box on a post outside the low panel
 K.cyl(.03,2.05,M.dark,cx1-.12,1.025,cz0+.12);o.lampAt=[cx1-.12,2.25,cz0+.12];
 K.box(.05,1.3,.05,M.grey,cx1-.7,.65,cz0-.22);K.box(.32,.42,.14,M.grey,cx1-.7,1.45,cz0-.22);K.box(.24,.14,.01,M.screen,cx1-.7,1.4,cz0-.296);
 o.panelAt=[cx1-.7,1.62,cz0-.3];o.rect=[cx0,cx1,cz0-.32,cz1+.1];
}

// ---------- reject lane: kicker on the belt, a gravity roller lane with a glass guard into the loop ----------
function mRej(g,s,i,o){
 const bd=beltDir(i),ang=Math.atan2(-bd[1],bd[0]); // along its own direction (dirs), not the belt piece
 g.rotation.y=ang;const n=inN(i),side=(n[0]*Math.sin(ang)+n[1]*Math.cos(ang))>0?1:-1,K=kit(g); // side: +1 = lane on local +z (inside the loop)
 for(const x of[-.45,.45])for(const z of[-.7,-1.2])K.box(.05,.25,.05,M.steel,x,.125,-side*z*-1);
 K.box(1.1,.9,.6,M.steel,0,.7,-side*.95);K.box(1.14,.05,.64,M.steelDk,0,1.175,-side*.95); // kicker cabinet
 {const c=K.cyl(.05,.42,M.alu,0,1.28,-side*.55);c.rotation.x=Math.PI/2}
 const kp=K.box(.5,.18,.02,M.steel,0,1.25,-side*.3),rod=K.cyl(.015,.3,M.steel,0,1.28,-side*.42);rod.rotation.x=Math.PI/2; // pusher plate on its rod
 // the kicker shoots out across the belt each time it kicks a bottle onto the lane (game.js sets R.kickT), then pulls back
 anims.push(()=>{if(!R)return;const t=R.t-(R.kickT===undefined?-9:R.kickT),f=t<0||t>.35?0:t<.12?t/.12:1-(t-.12)/.23;
  kp.position.z=-side*(.3-.5*f);rod.position.z=-side*(.42-.5*f)});
 const eye=photoEye(g,-.6,1.12,-side*.3,side>0?-Math.PI/2:Math.PI/2);reflector(g,-.6,1.12,side*.29,side>0?Math.PI/2:-Math.PI/2);
 anims.push(()=>{if(R)eye.color.copy(R.b.some(b=>Math.abs(b.s-pp[i])<10)?LED.a:LED.g)});
 aoDecal(g,1.1,.6,0,-side*.95);
 // gravity rollers, sloping down away from the belt, under a glass guard
 const LL=2.5,lg=new T.Group();lg.rotation.order='YXZ';lg.rotation.y=side>0?0:Math.PI;lg.rotation.x=Math.atan(.14/LL);lg.position.set(0,1.0,side*.45);g.add(lg);const Lk=kit(lg);
 for(let z=.05;z<LL;z+=.1){const c=Lk.cyl(.025,.44,M.alu,0,-.025,z);c.rotation.z=Math.PI/2}
 for(const x of[-.25,.25]){Lk.box(.04,.12,LL,M.steel,x,-.04,LL/2);Lk.box(.012,.48,LL,M.glass,x*1.08,.3,LL/2);Lk.box(.03,.03,LL,M.alu,x*1.08,.55,LL/2)}
 Lk.box(.56,.012,LL,M.glass,0,.56,LL/2);for(const z of[0,LL])Lk.box(.58,.03,.03,M.alu,0,.56,z);Lk.box(.5,.25,.04,M.steel,0,.1,LL+.02);
 for(const x of[-.22,.22])for(const [z,h] of[[.15,.98],[LL-.15,.86]])K.box(.045,h,.045,M.steel,x,h/2,side*(.45+z));
 // the lane frame (z = distance along the lane from where it leaves the belt; negative = back over the belt): render.js
 // rolls each kicked bottle down it to its spot (game.js moves them). Justin (Dec 2026): no bin at the end; the lane ends
 // at its stopper plate and rejected bottles queue up against it.
 lg.updateMatrix();o.lane=lg.matrix.clone();
 Lk.box(.56,.32,.05,M.yel,0,.14,LL+.03); // the stopper, painted yellow so you can see where the lane ends (its face = LANE_STOP)
 // the lane's photo eye, at the entrance end by the kicker (game.js LANE_EYE): amber when a bottle stands in it (the
 // rejects have backed up the whole lane, about 6), which stops the filler
 {const le=photoEye(lg,-.33,.22,LANE_EYE,0);reflector(lg,.33,.22,LANE_EYE,Math.PI);Lk.box(.03,.25,.03,M.steel,-.33,.08,LANE_EYE);Lk.box(.03,.25,.03,M.steel,.33,.08,LANE_EYE);
  anims.push(()=>{if(R)le.color.copy(laneEye()?LED.a:LED.g)})}
 const zA=-side*1.35,zB=side*(.45+LL+.3);o.rect=[-.8,.8,Math.min(zA,zB),Math.max(zA,zB)];
 K.cyl(.035,.9,M.dark,.35,1.65,-side*.95);o.lampAt=[.35,2.2,-side*.95];o.labY=3;
 // a small control box on a post at the head of the lane, on the walkway side, with the eye-level status lamp
 K.box(.05,1.35,.05,M.grey,-.62,.675,side*.62);K.box(.2,.3,.14,M.grey,-.62,1.45,side*.62);o.panelAt=[-.62,1.64,side*.62];
}

// ---------- washer: one long stainless machine, a row of blue-glowing windows ----------
// One section (local x along the flow, L long). Through the windows (the +z side, mirrored to face the inside of the
// loop) you see the jugs ride the inner chain and spray lances drop into each one with water spraying. Red lockout
// switches and round sight glasses on the front, pipes along the walls, big blue pumps and a filter tank at the base
// behind. Each chemical section has its dose button (press E there).
const winGlassM=new T.MeshStandardMaterial({color:'#6fb7ff',emissive:'#1f6fd6',emissiveIntensity:.5,transparent:true,opacity:.3,roughness:.05,metalness:.1,depthWrite:false});
const sprayM=new T.MeshBasicMaterial({color:'#e6f5ff',transparent:true,opacity:.34,depthWrite:false,toneMapped:false}); // (not additive: a whole row seen end on used to add up to white triangles)
// Water from a lance's tip (origin, going down, inside the jug): five thin streams that fan out a little. The old cone was
// upside down, wide at the neck, and stuck out through the jugs' shoulders as triangles (Justin, Dec 22 2026).
const sprayG=(()=>{const v=[],ix=[];
 for(let i=0;i<5;i++){const a=i/5*Math.PI*2,r=i%2?.05:.028,x=Math.cos(a)*r,z=Math.sin(a)*r,b=v.length/3;
  for(const [y,w,k] of[[-.01,.003,0],[-.16,.0035,.4],[-.36,.0045,.85],[-.49,.006,1]])for(let q=0;q<3;q++)v.push(x*k+Math.cos(q*2.094)*w,y,z*k+Math.sin(q*2.094)*w);
  for(let j=0;j<3;j++)for(let q=0;q<3;q++){const p=b+j*3+q,n=b+j*3+(q+1)%3;ix.push(p,n,p+3,n,n+3,p+3)}}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(v,3));g.setIndex(ix);return g})();
function mWash(g,s,i,o){
 const L=WSTEP/20,WD=3.8,F=WD/2,k=WASH.indexOf(i),n=WASH.length,h=s.h,y0=1.0,y1=1.85,K=kit(g);
 K.box(L,.15,WD-.2,M.dark,0,.075,0);                                    // inset plinth
 K.box(L,y0-.15,WD,M.steel,0,(.15+y0)/2,0);K.box(L,h-y1,WD,M.steel,0,(y1+h)/2,0);
 K.box(L,y1-y0,.15,M.steel,0,(y0+y1)/2,-F+.075);                        // back wall of the window band (thin: the rows of 12 fill the whole width)
 for(const [a,b] of[[-L/2,-L/2+.2],[-.6,-.3],[1.2,L/2]])K.box(b-a,y1-y0,.15,M.steel,(a+b)/2,(y0+y1)/2,F-.075); // pillars between the windows
 for(const [a,b] of[[-L/2+.2,-.6],[-.3,1.2]]){const xc=(a+b)/2,w=b-a;K.box(w,y1-y0,.012,winGlassM,xc,(y0+y1)/2,F-.08);
  for(const y of[y0+.02,y1-.02])K.box(w,.04,.04,M.steelDk,xc,y,F-.02)}
 // the carrier bed the rows of 12 stand on, the full width inside; its chain only moves while the washer indexes
 // (Justin, Dec 18 2026: index cycle, game.js washSim)
 {const {t,m}=chainMat(),BW=WD-.4;t.repeat.set(L/CHAIN_TILE,BW/.32);K.box(L,.04,BW,[M.steelDk,M.steelDk,m,M.steelDk,M.steelDk,M.steelDk],0,1,0);
  anims.push((dt,mv)=>{if(mv&&R&&R.wsh.ph==='idx')t.offset.x-=dt*SPEEDS[spd]*wLen()/(WROWS+1)/W_IDX/CHAIN_TILE*1.5})}
 K.box(L-.2,.03,.3,glow('#8fcfff'),0,y1-.015,-.25);                    // blue light inside
 // the water header the spray lances hang from (Justin, Dec 2026: the old up-and-down "arrows" are gone). Each jug gets
 // its own thin stainless lance that drops into its neck and sprays inside it while it rides through (render.js, washLances)
 {const c=K.cyl(.035,L-.3,M.steel,0,1.8,-.05);c.rotation.z=Math.PI/2}
 // front: lockout switches (red handles), round sight glasses, a low pipe
 for(const x of[-.45,1.3]){K.box(.14,.18,.08,M.grey,x,1.45,F+.04);const hd=K.box(.04,.11,.03,M.red,x,1.45,F+.095);hd.rotation.z=.6}
 const tor=new T.TorusGeometry(.11,.025,8,24),sgM=new T.MeshStandardMaterial({color:'#0f2a33',emissive:'#0d3f5a',emissiveIntensity:.6,roughness:.05,metalness:.3});
 for(const x of[-1.4,.4]){K.mesh(tor,M.steel,x,.6,F+.012);const c=K.mesh(new T.CircleGeometry(.1,20),sgM,x,.6,F+.006)}
 {const p=K.cyl(.045,L,M.steel,0,.3,F+.12);p.rotation.z=Math.PI/2}
 // back: pipes along the wall, a big blue pump on a skid, and (first section) the filter tank
 for(const y of[2.6,1.3]){const p=K.cyl(.06,L,M.steel,0,y,-F-.12);p.rotation.z=Math.PI/2}
 K.cyl(.05,1.3,M.steel,-1.6,1.95,-F-.12);
 K.box(1.2,.08,.65,M.steel,-.85,.04,-F-.5);{const m=K.cyl(.18,.5,M.blue,-1.1,.32,-F-.5);m.rotation.z=Math.PI/2;const v=K.cyl(.22,.14,M.steel,-.72,.32,-F-.5);v.rotation.z=Math.PI/2}
 K.cyl(.05,.75,M.steel,-.72,.75,-F-.5);{const p=K.cyl(.05,.4,M.steel,-.72,1.1,-F-.3);p.rotation.x=Math.PI/2}
 if(k===0||k===2){K.cyl(.33,1.25,M.steel,1.3,1.0,-F-.62);K.mesh(new T.SphereGeometry(.33,20,10,0,Math.PI*2,0,Math.PI/2),M.steel,1.3,1.62,-F-.62);
  for(let j=0;j<3;j++)K.box(.04,.4,.04,M.steel,1.3+Math.cos(j*2.1)*.28,.2,-F-.62+Math.sin(j*2.1)*.28)}
 aoDecal(g,L,WD+.6,0,-.2);
 K.box(.12,h-.1,WD+.06,M.steelDk,L/2,(h+.1)/2,0);                     // rib between sections
 const doorM=new T.MeshStandardMaterial({color:'#0b0d10',roughness:1});
 if(k===0){K.box(.16,h-.15,WD+.08,M.steelDk,-L/2,(h+.15)/2,0);K.box(.05,.9,.8,doorM,-L/2-.09,1.4,0)}       // infeed end
 if(k===n-1){K.box(.16,h-.15,WD+.08,M.steelDk,L/2,(h+.15)/2,0);K.box(.05,.9,.8,doorM,L/2+.09,1.4,0)}      // outfeed end
 K.box(L,.5,WD-.6,M.steelDk,0,h+.25,0);K.box(L-.3,.12,WD+.03,mat(s.band,{roughness:.4}),0,h-.35,0);
 {const p=K.cyl(.12,L+.02,M.steel,0,h+.7,WD/2-.7);p.rotation.z=Math.PI/2}
 // every section has its own tank on top; chemical wash and chemical rinse are the chemical tanks (stainless, coloured band)
 // the chemical tanks' ring is their level light (render.js colours it: green full, yellow low, red empty)
 // Justin (Dec 18 2026): the two chemical tanks stand much taller than the others (3 m), with two level-light rings and
 // a glass sight tube down the front that fills to the tank's level (render.js), so they read as the chemical levels
 const tank=(r,hh,x)=>{K.cyl(r,hh,M.steel,x,h+.5+hh/2,-.3);const chem=s.k==='chem'||s.k==='rinse',rm=chem?new T.MeshBasicMaterial({color:SLC.g[0],toneMapped:false}):mat(s.band,{roughness:.4});
  K.cyl(r+.012,chem?.3:.22,rm,x,h+.5+hh*(chem?.86:.6),-.3);if(!chem)return;
  K.cyl(r+.012,.16,rm,x,h+.5+hh*.18,-.3);K.mesh(new T.SphereGeometry(r,24,10,0,Math.PI*2,0,Math.PI/2),M.steel,x,h+.5+hh,-.3); // lower ring, domed top
  const gz=-.3+r+.07,y0=h+.75,gh=hh-.5;K.cyl(.07,gh,winGlassM,x,y0+gh/2,gz);for(const y of[y0,y0+gh])K.cyl(.09,.05,M.steelDk,x,y,gz);
  const fl=K.cyl(.05,gh,rm,x,y0+gh/2,gz);fl.userData.y0=y0;fl.userData.h=gh;o.tankFill=fl;o.tank=rm};
 if(s.k==='pre'||s.k==='ozone')tank(.65,1.2,s.k==='ozone'?-.9:0);if(s.k==='chem'||s.k==='rinse')tank(.75,3.0,0);
 if(s.k==='ozone')K.box(1.1,1,1,M.steelDk,1.2,h+1,-.3);
 const xp=L/2-.65;
 // the Dose station (Justin, Dec 2026 batch 2: one Dose interaction for both chemical tanks, mg-dose.js): a panel at the
 // end of the chemical wash section, next to the chemical rinse, with a small upside-down Y of pipe on its face (the feed in from
 // the top, splitting to the two tanks) and one lamp under each branch (amber, blinking, when that tank is low)
 if(s.k==='chem'){const x=L/2-.6,z=F+.12,pz=F+.25;
  K.box(1,1.25,.22,mat('#d9dde2'),x,1.4,z);K.box(1.04,.08,.26,M.steelDk,x,2.06,z);
  const pipe=(x0,y0,x1,y1)=>{const l=Math.hypot(x1-x0,y1-y0),c=K.cyl(.028,l,M.steel,(x0+x1)/2,(y0+y1)/2,pz);c.rotation.z=-Math.atan2(x1-x0,y1-y0)};
  pipe(x,1.95,x,1.6);pipe(x,1.6,x-.28,1.35);pipe(x,1.6,x+.28,1.35);pipe(x-.28,1.35,x-.28,1.15);pipe(x+.28,1.35,x+.28,1.15);
  K.cyl(.05,.08,M.red,x,1.6,pz).rotation.x=Math.PI/2; // the diverter valve at the split
  o.doseL=[-1,1].map(sx=>{const m=new T.MeshBasicMaterial({color:SLC.g[0],toneMapped:false});K.mesh(new T.SphereGeometry(.045,12,8),m,x+sx*.28,1.04,pz);return m});
  K.box(.36,.06,.02,mat('#1f6fd1'),x-.28,.92,pz-.02);K.box(.36,.06,.02,mat('#2aa6b8'),x+.28,.92,pz-.02);
  o.dose=new T.Vector3(x,0,F+.4)}
 // washer control panel: its screen shows the washer's status (render.js drawWashScreen: running / waiting for bottles /
 // outfeed full, and a bar through the 8.1 s cycle). The screen texture is drawn mirrored if the section is mirrored.
 if(k===0){K.box(.8,1,.25,M.steel,xp,1.35,F+.125);const c=document.createElement('canvas');c.width=320;c.height=200;const t=new T.CanvasTexture(c);t.encoding=T.sRGBEncoding;
  const sm=new T.MeshBasicMaterial({map:t,toneMapped:false}),scr=K.box(.62,.39,.012,[M.screen,M.screen,M.screen,M.screen,sm,M.screen],xp,1.5,F+.256);o.wscr={c,t,key:'',scr}}
 // eye-level status lamp: on the control panel (first section) and on the Dose station (chemical wash)
 if(k===0)o.panelAt=[xp+.3,1.76,F+.27];else if(s.k==='chem')o.panelAt=[L/2-.6,2.0,F+.25];else o.noPanel=true;
 K.cyl(.035,.45,M.dark,-L/2+.4,h+.72,-F+.4);o.lampAt=[-L/2+.4,h+1.05,-F+.4];
 // the whole washer turns with its axis; the window side faces the inside of the loop (mirror the section if needed)
 const ax=washerAxis(pos);g.rotation.y=ax[0]===1?0:ax[0]===-1?Math.PI:ax[1]===1?-Math.PI/2:Math.PI/2;
 const nn=inN(i);if(Math.sin(g.rotation.y)*nn[0]+Math.cos(g.rotation.y)*nn[1]<0)g.scale.z=-1;
 // a mirrored section would show the screen's text back to front: flip the screen's picture to match
 if(o.wscr&&g.scale.z<0){o.wscr.t.wrapS=T.RepeatWrapping;o.wscr.t.repeat.x=-1;o.wscr.t.offset.x=1}
}

// ---------- visual inspection: jugs pass in front of a bright white backlit panel ----------
// Local +z is the inspector's side (faces the walking area); the belt runs along local x at z=0.
// Front of a box of nitrile gloves (made up, no brand): white with a blue band, an oval opening with a glove in it.
function gloveBoxTex(){return canvasTex(128,256,(g,w,h)=>{g.fillStyle='#eef2f7';g.fillRect(0,0,w,h);g.fillStyle='#2f6fd6';g.fillRect(0,0,w,40);g.fillRect(0,h-56,w,56);
 g.fillStyle='#24324a';g.beginPath();g.ellipse(w/2,62,40,14,0,0,7);g.fill();g.fillStyle='#3d7cf0';g.beginPath();g.ellipse(w/2,58,26,9,0,0,7);g.fill();
 g.fillStyle='#fff';g.textAlign='center';g.font='700 22px Barlow, sans-serif';g.fillText('NITRILE',w/2,h-30);g.font='600 13px Barlow, sans-serif';g.fillText('EXAM GLOVES',w/2,h-12);
 g.fillStyle='#2f6fd6';g.font='700 15px Barlow, sans-serif';g.fillText('POWDER FREE',w/2,120);g.font='700 44px Barlow, sans-serif';g.fillText('L',w/2,176);g.font='600 12px Barlow, sans-serif';g.fillText('100 GLOVES',w/2,h-66)})}
function mVis(g,s,i,o){
 g.rotation.y=stRot(i);const K=kit(g);
 for(const x of[-2.05,2.05]){K.box(.12,2.3,.12,M.steel,x,1.15,-.55);K.box(.22,.012,.22,M.steelDk,x,.006,-.55)}
 K.box(4.4,.32,1.15,M.steel,0,2.46,-.1);          // hood (its light strip is gone: Justin, Dec 20 2026, it read as a bright line across the top of the window)
 // the backlit panel: a soft light box, not a flat white square (Justin, Dec 20 2026: after the hall went darker it read as
 // a hard white square and the clear jugs melted into it). A diffuser lit brightest in the middle, falling off to dimmer
 // edges (no diffuser ribs: Justin, Dec 20 2026, the lines showed on the window), a dark gasket and a steel frame; tone-mapped like everything else so it sits in the darker
 // hall, cool grey-blue so the jugs' pale rims and ribs show against it.
 K.box(4.0,1.3,.14,M.steel,0,1.6,-.55);
 {const tx=canvasTex(512,160,(c,w,h)=>{
   const r=c.createRadialGradient(w/2,h*.48,8,w/2,h*.5,w*.56);r.addColorStop(0,'#d8e1ea');r.addColorStop(.4,'#a9b5c2');r.addColorStop(1,'#46505b');
   c.fillStyle=r;c.fillRect(0,0,w,h);
   const v=c.createLinearGradient(0,0,0,h);v.addColorStop(0,'rgba(20,26,34,.35)');v.addColorStop(.18,'rgba(20,26,34,0)');v.addColorStop(.82,'rgba(20,26,34,0)');v.addColorStop(1,'rgba(20,26,34,.4)');
   c.fillStyle=v;c.fillRect(0,0,w,h);
   c.strokeStyle='#22272d';c.lineWidth=7;c.strokeRect(3.5,3.5,w-7,h-7)});        // gasket
  const lb=new T.MeshBasicMaterial({map:tx,color:new T.Color(1.05,1.08,1.16)});K.box(3.85,1.18,.02,lb,0,1.6,-.47)}
 K.box(4.1,.1,.5,M.steel,0,.78,-.3);for(const x of[-1.4,0,1.4])K.box(.06,.73,.06,M.steel,x,.365,-.3);
 // (Justin, Dec 2026: no e-stop / button lights on the front bar, no screen above the window)
 // stool
 {const x=1,z=1.2;for(let k=0;k<5;k++){const b=K.box(.3,.025,.03,M.alu,x+Math.cos(k*1.257)*.14,.03,z+Math.sin(k*1.257)*.14);b.rotation.y=-k*1.257}
  K.cyl(.025,.58,M.alu,x,.33,z);const fr=K.mesh(new T.TorusGeometry(.17,.012,6,20),M.alu,x,.3,z);fr.rotation.x=Math.PI/2;
  K.cyl(.2,.05,mat('#b8874f',{roughness:.7}),x,.64,z);const rim=K.mesh(new T.TorusGeometry(.2,.016,6,24),M.blue,x,.64,z);rim.rotation.x=Math.PI/2}
 // black mesh fencing with yellow posts on both sides of the inspector's bay
 for(const x of[-2.45,2.45])fence(g,x,.38,x,1.65,{h:2.0,yellow:true});
 // a box of blue nitrile gloves standing in a wire holder on the right fence, opening facing the inspector, a glove poking out
 {const x=2.36,y=1.4,z=1.0;
  K.box(.1,.012,.16,M.alu,x,y-.135,z);for(const zz of[z-.075,z+.075])K.box(.012,.24,.012,M.alu,x-.055,y-.02,zz);
  const side=new T.MeshStandardMaterial({color:'#e9eef5',roughness:.8}),top=new T.MeshStandardMaterial({color:'#2f6fd6',roughness:.7});
  const bx=new T.Mesh(new T.BoxGeometry(.085,.25,.13),[side,new T.MeshStandardMaterial({map:gloveBoxTex(),roughness:.8}),top,top,side,side]);
  bx.position.set(x,y,z);bx.castShadow=true;g.add(bx);
  const gl=new T.MeshStandardMaterial({color:'#3d7cf0',roughness:.55});
  K.box(.05,.035,.06,gl,x-.06,y+.05,z);const f=K.box(.04,.02,.05,gl,x-.085,y+.035,z+.005);f.rotation.z=.5}
 aoDecal(g,4.4,1.2,0,-.3);
 K.cyl(.035,.3,M.dark,2.05,2.77,-.55);o.lampAt=[2.05,2.95,-.55];
 K.box(.26,.36,.1,M.steel,2.05,1.6,-.44);o.panelAt=[2.05,1.68,-.38]; // a small box on the right post with the status lamp
}

// ---------- sniffer: an overhead stainless box over the belt with a sampling head ----------
// Photo eyes (an orange sensor with a reflector across the belt) see a jug in position; the belt stops (game.js), the
// head drops onto the neck, samples, lifts, the jug moves on. During a purge the head stays up and a beacon flashes.
function mSniff(g,s,i,o){
 g.rotation.y=stRot(i);const K=kit(g),sx=localIn(i,g.rotation.y)[0]>=0?1:-1;
 for(const x of[-.5,.5]){K.box(.1,2.45,.1,M.steel,x,1.225,0);K.box(.22,.012,.22,M.steelDk,x,.006,0)}
 K.box(1.2,.62,.85,M.steel,0,2.76,0);K.cyl(.05,.25,M.steelDk,0,2.33,0);
 {const f=K.cyl(.17,.02,M.dark,sx*.61,2.78,0);f.rotation.z=Math.PI/2;const r=K.mesh(new T.TorusGeometry(.17,.02,6,24),M.steelDk,sx*.612,2.78,0);r.rotation.y=Math.PI/2}
 const hg=new T.Group();hg.position.y=2.15;g.add(hg);const Hk=kit(hg);
 Hk.cyl(.022,.75,M.steel,0,.375,0);Hk.box(.16,.14,.16,M.steelDk,0,0,0);Hk.cyl(.025,.09,M.black,0,-.11,0,null,.045);
 const eye=photoEye(g,.42,1.3,0,Math.PI);reflector(g,-.43,1.3,0,0);
 const bm=new T.MeshStandardMaterial({color:'#ffb21a',emissive:'#ffb21a',emissiveIntensity:.1,toneMapped:false});K.cyl(.07,.16,bm,0,3.15,.25);
 // fz: which way local z runs downstream. The side screen sits upstream, the kicker and reject bin downstream.
 const d=beltDir(i),r=g.rotation.y,fz=(d[0]*Math.sin(r)+d[1]*Math.cos(r))>=0?1:-1,pz=-fz*.6;
 K.box(.06,1.2,.06,M.steel,sx*.95,.6,pz);K.box(.12,.5,.4,M.steel,sx*.95,1.45,pz);K.box(.01,.3,.3,M.screen,sx*1.016,1.5,pz);
 // (Justin, Dec 2026: the yellow fence panel that stood on the far side is gone)
 aoDecal(g,1.3,.5,0,0);
 // reject kicker (Justin, Dec 2026) SKO past the head: a pneumatic cylinder on the far side of the belt shoves a jug that
 // failed the smell test across into a grey reject bin beside the belt, inside the loop (game.js / render.js move the jug)
 const kz=fz*SKO/20;
 for(const z of[-.12,.12])K.box(.05,.95,.05,M.steel,-sx*.5,.475,kz+z);K.box(.22,.16,.34,M.steel,-sx*.5,1.03,kz);
 {const c=K.cyl(.05,.36,M.alu,-sx*.5,1.2,kz);c.rotation.z=Math.PI/2}
 const kg=new T.Group();g.add(kg);const Kk=kit(kg);Kk.box(.02,.22,.3,M.steel,-sx*.24,1.2,kz);{const c=Kk.cyl(.015,.3,M.steel,-sx*.39,1.2,kz);c.rotation.z=Math.PI/2}
 const keye=photoEye(g,-sx*.29,1.12,kz-fz*.2,sx>0?0:Math.PI);reflector(g,sx*.27,1.12,kz-fz*.2,sx>0?Math.PI:0);
 // the bin: an open grey tote on the floor right beside the belt; jugs lie in it as it fills (SBIN, game.js)
 const BX=sx*.82,BW=.64,BL=1.12,BH=.62,binM=mat('#5d6670',{roughness:.7});
 for(const s2 of[-1,1]){K.box(BW,BH,.03,binM,BX,BH/2+.01,kz+s2*BL/2);K.box(.03,BH,BL-.03,binM,BX+s2*BW/2,BH/2+.01,kz)}
 K.box(BW-.03,.03,BL-.03,binM,BX,.025,kz);for(const s2 of[-1,1])K.box(BW+.06,.04,.06,M.yel,BX,BH+.03,kz+s2*BL/2);
 aoDecal(g,BW+.1,BL+.1,BX,kz);
 // the jugs in the bin lie the way the kicker tipped them (bottom toward the belt, neck away), 4 in a row, two layers
 const sj=[];for(let k=0;k<SBIN;k++){const m=new T.Mesh(bGeo,bMat.e);m.scale.setScalar(.85);m.rotation.z=-sx*Math.PI/2;
  m.position.set(sx*.565,.18+(k>>2)*.27,kz-.42+(k%4)*.28);m.visible=false;g.add(m);sj.push(m)}
 // overflow (Justin, Dec 2026 write-up batch): a full bin no longer stops the line; every jug past SBIN rolls off onto the
 // floor beside the bin, lying every which way
 const sp=[];for(let k=0;k<12;k++){const m=new T.Mesh(bGeo,bMat.e);m.scale.setScalar(.85);m.rotation.set(0,(Math.random()-.5)*1.2,-sx*Math.PI/2,'YXZ');
  const row=k>>2;m.position.set(BX+sx*(BW/2+.32+row*.5+Math.random()*.12),.14,kz-.5+(k%4)*.34+(Math.random()-.5)*.1);m.visible=false;g.add(m);sp.push(m)}
 anims.push(dt=>{if(!R)return;const st=R.st[i],purge=st.purge>0,smp=!purge&&R.b.some(b=>b.dw>0);
  hg.position.y+=((smp?1.8:2.15)-hg.position.y)*Math.min(1,dt*14);
  bm.emissiveIntensity=purge?(Math.floor(tm*6)%2?2:.1):.1;eye.color.copy(R.b.some(b=>Math.abs(b.s-pp[i])<8)?LED.a:LED.g);
  // the kicker shoots out while a jug is being kicked, then pulls back; the jugs in the bin; the kicker's eye
  const kb=R.b.find(b=>b.ko>0),kf=kb?Math.min(1,kb.ko/.6):0,ke=kf*kf*(3-2*kf);kg.position.x+=(sx*.42*ke-kg.position.x)*Math.min(1,dt*30);
  sj.forEach((m,k)=>m.visible=k<R.sbin);sp.forEach((m,k)=>m.visible=k<R.sbin-SBIN);keye.color.copy(R.b.some(b=>Math.abs(b.s-pp[i]-SKO)<8)?LED.a:LED.g)});
 o.rect=[-1.4,1.4,-1.3,1.3];K.cyl(.03,.2,M.dark,.45,3.17,-.3);o.lampAt=[.45,3.35,-.3];o.panelAt=[sx*1.03,1.66,pz+fz*.17]; // corner of its side screen
}

// ---------- leak tester and filler (Justin, Dec 2026): three parallel sections inside a stainless cabinet ----------
// The line comes in at the infeed end and angles onto an INFEED belt (the side away from the walking area) that dead-ends
// exactly 12 bottles long (a photo eye at the end sees it full). Beside it a flat stationary PLATE with 12 heads above
// it (leak tester: test heads with a pass / fail light; filler: fill valves with red, blue and green tubing), and on the
// far side an OUTFEED belt that angles back onto the line at the exit end. A pusher bar behind the infeed sweeps the 12
// sideways onto the plate and pulls back; the heads lower, test / fill, lift. The next 12 pushed across shove the done
// ones onto the outfeed. Leak tester: a leaker stops the machine (its head lamp goes red) until the lead pulls it by hand.
// game.js (slotSim) runs the cycle and moves the bottles, render.js draws them; this builds the parts and moves them
// from R.mc[i]. Everything inside is built in flow space (fg: +z = downstream, whichever way the belt runs).
const waterM=new T.MeshStandardMaterial({color:'#3f8ff0',transparent:true,opacity:.75,roughness:.1,depthWrite:false});
const waterG=(()=>{const g=new T.CylinderGeometry(.13,.13,1,16);g.translate(0,.5,0);return g})();
function mSlots(g,s,i,o){
 g.rotation.y=stRot(i);const fill=s.k==='fill',hw=1.1,HL=SLOT.HL,hl=HL+.05,r=g.rotation.y,sx=localIn(i,r)[0]>=0?1:-1;
 const d=beltDir(i),fz=(d[0]*Math.sin(r)+d[1]*Math.cos(r))>=0?1:-1,fg=new T.Group();fg.scale.z=fz;g.add(fg);
 const K=kit(fg),xi=-sx*SLOT.XO,xo=sx*SLOT.XO,E=SLOT_END,LD=SLOT.LEAD,ease=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t)};
 cabinet(K,hw,hl,2.25,2.85);
 // belts: a chain lane (box with the chain on top), straight or angled from (xa,za) to (xb,zb); top at 1.02
 const lane=(xa,za,xb,zb)=>{const L=Math.hypot(xb-xa,zb-za),{t,m}=chainMat();t.repeat.set(L/CHAIN_TILE,1);
  const b=K.box(L,.04,.3,[M.steel,M.steel,m,M.steel,M.steel,M.steel],(xa+xb)/2,1.0,(za+zb)/2);b.rotation.y=Math.atan2(-(zb-za),xb-xa);return t};
 const tIn=[lane(0,-HL,xi,-E),lane(xi,-E,xi,E)],tOut=[lane(xo,-E,xo,E),lane(xo,E,0,HL)];
 K.box(.38,.04,2*E,M.steelDk,0,1.0,0);                                      // the flat stationary plate
 K.box(1.3,.1,2*HL,M.steel,0,.93,0);                                         // bed under the three sections
 K.box(.32,.28,.03,M.steelDk,xi,1.16,E+.03);                                // the infeed's dead-end stop
 {const b=K.box(.03,.16,2*E,M.alu,xo+sx*.2,1.24,0)}                         // outfeed outer guide rail
 const eyeM=photoEye(fg,xi-sx*.24,1.15,E-.18,sx>0?0:Math.PI);reflector(fg,xi+sx*.22,1.15,E-.18,sx>0?Math.PI:0);
 // pusher: a long bar behind the infeed on two rods from pneumatic cylinders; it slides across and back (game.js times it)
 const rest=xi-sx*.21,pg=new T.Group();pg.position.x=rest;fg.add(pg);const P=kit(pg);
 P.box(.04,.2,2*E,M.steelDk,0,1.17,0);for(const z of[-1.2,1.2]){const c=P.cyl(.015,.5,M.steel,-sx*.25,1.17,z);c.rotation.z=Math.PI/2}
 for(const z of[-1.2,1.2]){const c=K.cyl(.05,.36,M.alu,rest-sx*.62,1.17,z);c.rotation.z=Math.PI/2}
 // the 12 heads over the plate, on a carriage that lowers onto the necks and lifts (two guide posts, a top beam)
 for(const z of[-1,1])K.box(.06,1.2,.06,M.steelDk,-sx*.3,1.65,z*(E+.12));K.box(.1,.1,2*E+.3,M.steelDk,-sx*.3,2.22,0);
 const hg=new T.Group();fg.add(hg);const H=kit(hg),leds=[];
 H.box(.16,.08,2*E+.1,M.steel,0,2.08,0);{const c=H.cyl(.03,.32,M.alu,-sx*.15,2.12,0);c.rotation.z=Math.PI/2}
 const tm2=['#e0261b','#1f6fd6','#2ec95c'].map(c=>mat(c,{roughness:.5}));
 for(let k=0;k<12;k++){const z=slotZ(k);
  if(!fill){H.box(.13,.12,.13,M.steelDk,0,1.98,z);H.cyl(.05,.06,M.black,0,1.89,z);const lm=glow('#1b1f24');H.mesh(ledG,lm,sx*.07,1.98,z);leds.push(lm)}
  else{H.box(.12,.14,.12,M.steel,0,1.97,z);H.cyl(.02,.12,M.steel,0,1.86,z);
   tm2.forEach((m,j)=>{const dx=(j-1)*.035,c=new T.CatmullRomCurve3([new T.Vector3(dx,2.04,z),new T.Vector3(dx-sx*.06,2.16,z+.05),new T.Vector3(dx-sx*.2,2.22,z+.08),new T.Vector3(dx-sx*.3,2.3,z+.08)]);
    H.mesh(new T.TubeGeometry(c,8,.011,5),m,0,0,0)})}}
 if(fill){const p=K.cyl(.05,2*E+.2,M.steel,-sx*.3,2.32,0);p.rotation.x=Math.PI/2} // the fill manifold the tubes run to
 // filler: water rising in the 12 jugs on the plate while the valves are down
 const water=[];if(fill)for(let k=0;k<12;k++){const w=K.mesh(waterG,waterM,0,1.05,slotZ(k));w.visible=false;water.push(w)}
 // (leak tester, Justin Dec 2026: no kicker and no reject bin. A leaker stops the machine with its head lamp red and
 // the lead pulls it out by hand: game.js slotSim / mg-slots.js)
 touchPanel(K,sx,hw,-(hl-.7));
 anims.push((dt)=>{const m=R&&R.mc&&R.mc[i];if(!m)return;const SLT=slt(i);
  const f=m.ph==='push'?ease(m.t/SLT.push):m.ph==='ret'?1-ease(m.t/SLT.ret):0;pg.position.x=rest+sx*SLOT.XO*f;
  const hd=m.ph==='down'?ease(m.t/SLT.down):m.ph==='test'?1:m.ph==='up'?1-ease(m.t/SLT.up):0;hg.position.y=-.24*hd;
  eyeM.color.copy(m.inf.length>=12?LED.a:LED.g);
  const sc=dt*BELT_VIS*SPEEDS[spd]/CHAIN_TILE;if(m.inMv)tIn.forEach(t=>t.offset.x-=sc);if(m.outMv)tOut.forEach(t=>t.offset.x-=sc);
  const pl=m.plate;
  water.forEach((w,k)=>{w.visible=!!pl&&m.fl>0;w.scale.y=Math.max(.01,.44*m.fl)});
  leds.forEach((l,k)=>{const b=pl&&pl.find(q=>Math.abs(q.mz-slotZ(k))<.05);l.color.set(!b?'#1b1f24':m.ph==='test'?(Math.floor(tm*8)%2?'#2a6cff':'#1b1f24'):m.tested?(b.leak?'#ff2d20':'#36ff7a'):'#1b1f24')})});
 o.slot={fg,xi,xo,hw,sx};
 o.rect=sx>0?[-hw-.25,hw+.8,-hl-.05,hl+.05]:[-hw-.8,hw+.25,-hl-.05,hl+.05];
 K.cyl(.03,.25,M.dark,-sx*(hw-.2),2.98,-(hl-.2));o.lampAt=[-sx*(hw-.2),3.2,-fz*(hl-.2)];
 o.panelAt=[sx*(hw+.38),1.88,-fz*(hl-.7)];
}

// ---------- decapper (Justin, Dec 2026): indexes 3 bottles at a time under 3 claws ----------
// Built along its straight belt (local z). The 3 stop positions (game.js: the front one DCP ahead of the station point,
// the station point, DCP behind it) come from the belt path itself, and a claw hangs exactly over each one. A stop holds
// the line; when the photo eyes see all 3 in place the claws come down, grip, pull the caps up, slide across on their
// carriage to the side chute and let go; the caps slide down the chute into the 3 yellow scrap bins standing in a row
// beside the machine. The 3 bottles are let go as soon as the caps are up off them (speed batch, Dec 2026), so they
// roll out and the next 3 come in while the carriage slides across, drops the caps and slides back. game.js (decapSim)
// times it (R.dc); this builds the parts and moves them.
// Seconds per claw step at 1x: set so 3 bottles per cycle keeps up with the filler (game.js FILL_RATE); it runs UPF faster.
const DCT={down:.3,grip:.15,up:.3,side:.25,drop:.15,back:.25};
function mDecap(g,s,i,o){
 g.rotation.y=stRot(i);const K=kit(g),DW=1.1,DL=1.7,sx=localIn(i,g.rotation.y)[0]>=0?1:-1,UPY=0,DN=-.28,SH=.62;
 const ease=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t)};
 cabinet(K,DW,DL,2.3,2.75);
 g.updateMatrixWorld(true);const inv=g.matrixWorld.clone().invert();
 const lz=off=>{const p=at(pp[i]+off);return new T.Vector3(wx(p[0]),0,wz(p[1])).applyMatrix4(inv).z};
 const zs=[DCP,0,-DCP].map(lz); // front, middle, back stop, in local z: one claw over each
 // claw carriage: two rails across the machine at the top, a beam along the belt that slides across on them
 for(const z of[-1,1])K.box(DW*2-.2,.08,.08,M.steelDk,0,2.24,z*(DL-.25));
 const car=new T.Group();g.add(car);const C=kit(car);C.box(.16,.12,DL*2-.4,M.steelDk,0,2.2,0);
 const claws=zs.map(z=>{const head=new T.Group();head.position.z=z;car.add(head);const Hd=kit(head);
  Hd.cyl(.022,.36,M.steel,0,2.2,0);Hd.cyl(.06,.1,M.alu,0,2.06,0);Hd.box(.13,.05,.13,M.steelDk,0,2.0,0);
  const fingers=[];for(let f=0;f<3;f++){const a=f*2.094,pv=new T.Group();pv.position.set(Math.cos(a)*.05,1.98,Math.sin(a)*.05);pv.rotation.y=-a;head.add(pv);
   const fm=new T.Mesh(new T.BoxGeometry(.014,.09,.03),M.steelDk);fm.position.set(0,-.045,0);pv.add(fm);fingers.push(pv)}
  const cap=new T.Mesh(capGeo,bMat.oldCap);cap.position.y=1.65-DN;cap.visible=false;head.add(cap);
  return {head,fingers,cap}});
 // photo eye + reflector at each stop (they see the 3 bottles in place)
 const eyes=zs.map(z=>{reflector(g,sx*.27,1.12,z,sx>0?Math.PI:0);return photoEye(g,-sx*.29,1.12,z,sx>0?0:Math.PI)});
 // stop gate just past the front stop: a pin that drops in front of the first bottle while the claws work
 const zf=zs[0]+(zs[0]-zs[1])*.5,pin=K.cyl(.02,.3,M.steel,-sx*.12,1.25,zf);
 // the side chute: a slot in the side wall under where the claws let go, a wide sloped tray out through it, over the bins
 const xA=sx*.45,yA=1.6,xB=sx*(DW+.55),yB=1.08,L=Math.hypot(xB-xA,yB-yA),cg=new T.Group();
 cg.position.set((xA+xB)/2,(yA+yB)/2,(zs[0]+zs[2])/2);cg.rotation.z=Math.atan2(yB-yA,xB-xA);g.add(cg);const Cg=kit(cg),zw=Math.abs(zs[0]-zs[2])+.5;
 Cg.box(L,.02,zw,M.steel,0,0,0);for(const s2 of[-1,1])Cg.box(L,.1,.02,M.steel,0,.05,s2*zw/2);
 K.box(.04,.05,zw+.1,M.steelDk,sx*(DW+.01),1.45,cg.position.z);K.box(.04,.05,zw+.1,M.steelDk,sx*(DW+.01),1.2,cg.position.z); // slot frame
 // scrap-cap bins: three yellow bins in a row along the machine, one under each claw's cap path
 const BW=.38,BD=.55,BH=.9,bx=sx*(DW+.72),yb=mat('#f4c21b',{roughness:.55});o.scrapFill=[];
 const cm=mat('#f4f6f7',{roughness:.45}),cmDk=mat('#a9b0b6',{roughness:.7}); // the pulled caps (same as the ones that spill on the floor)
 // the cap pile in each bin (Justin, Dec 18 2026: was a flat white square): a group whose y is the fill level
 // (render.js), holding a heap of real caps (instanced, mounded in the middle, some flat, some on edge, more of
 // them show as the bin starts to fill) over a dark-blue block that stands in for the caps buried under the heap
 const PILE=26,pm4=new T.Matrix4(),pq=new T.Quaternion(),pe=new T.Euler(),ps=new T.Vector3(1.4,1.4,1.4),pv=new T.Vector3();
 const bins=zs.map(z=>{for(const s2 of[-1,1]){K.box(BD,BH,.025,yb,bx,BH/2+.005,z+s2*BW/2);K.box(.025,BH,BW-.03,yb,bx+s2*BD/2,BH/2+.005,z)}K.box(BD-.03,.03,BW-.03,yb,bx,.02,z);
  const pg=new T.Group();pg.position.set(bx,.06,z);g.add(pg);
  const body=new T.Mesh(new T.BoxGeometry(BD-.07,1,BW-.07),cmDk);body.visible=false;pg.add(body);
  const im=new T.InstancedMesh(capGeo,cm,PILE);im.castShadow=false;
  for(let k=0;k<PILE;k++){const u=(Math.random()*2-1)*(BD/2-.09),w=(Math.random()*2-1)*(BW/2-.09),r=Math.hypot(u/(BD/2),w/(BW/2));
   const flat=Math.random()<.6;pe.set(flat?(Math.random()-.5)*.5:Math.PI/2+(Math.random()-.5)*.6,Math.random()*6.28,flat?(Math.random()-.5)*.5:0);
   pv.set(u,(1-Math.min(r,1))*.07+(k/PILE)*.03+(flat?.0:.03),w);pm4.compose(pv,pq.setFromEuler(pe),ps);im.setMatrixAt(k,pm4)}
  im.count=0;pg.add(im);o.scrapFill.push({g:pg,body,im,n:PILE});return new T.Vector3(bx,.55,z)});
 aoDecal(g,BD+.1,zw,bx,cg.position.z);
 // the caps that fly down the chute (render.js): from under claw k, down the tray, into bin k
 const caps=[];
 for(let k=0;k<6;k++){const c=new T.Mesh(capGeo,cm);c.scale.setScalar(1.4);c.visible=false;g.add(c);caps.push({m:c,t:-1,k:0})}
 // overflow (Justin, Dec 2026 write-up batch): full bins no longer stop the line; every cap past 100% spills onto the
 // floor round the bins, the pile spreading wider as it grows (up to 48 shown)
 {const spill=[],z0=Math.min(...zs)-BW/2,z1=Math.max(...zs)+BW/2;
  for(let k=0;k<48;k++){const c=new T.Mesh(capGeo,cm);c.scale.setScalar(1.4);const sp=.1+k*.012;
   c.position.set(bx+sx*(BD/2+.06+Math.random()*sp),.03,z0-sp*.6+Math.random()*(z1-z0+sp*1.2));
   if(Math.random()<.5){c.rotation.x=Math.PI/2;c.rotation.y=Math.random()*3;c.position.y=.05}c.visible=false;g.add(c);spill.push(c)}
  anims.push(()=>{const n=R?Math.max(0,Math.ceil((R.scrap-100)/SCRAP_CAP)):0;spill.forEach((c,k)=>c.visible=k<n)})}
 o.chute={as:zs.map(z=>new T.Vector3(sx*SH,1.9,z)),bs:zs.map(z=>new T.Vector3(xB,yB+.06,z)),bins,caps,last:-1};
 anims.push(()=>{const d=R&&R.dc;if(!d)return;const f=d.t/(DCT[d.ph]||1),e=ease(f);
  let y=UPY,x=0,grip=0;
  if(d.ph==='down')y=DN*e;else if(d.ph==='grip'){y=DN;grip=e}else if(d.ph==='up'){y=DN*(1-e);grip=1}
  else if(d.ph==='side'){x=e;grip=1}else if(d.ph==='drop'){x=1;grip=1-e}else if(d.ph==='back')x=1-e;
  car.position.x=sx*SH*x;
  claws.forEach((c,k)=>{c.head.position.y=y;c.fingers.forEach(p=>p.rotation.z=.45*(1-grip));
   c.cap.visible=!!(d.caps&&d.caps[k])&&(d.ph==='up'||d.ph==='side'||(d.ph==='drop'&&f<.25))});
  // the pin lifts while the 3 that were just done roll out past it, then drops in front of the next one
  const held=!(d.set.length&&d.set.some(b=>b.dc&&R.b.includes(b)&&b.s<pp[i]+DCP+TP));pin.position.y+=((held?1.25:1.55)-pin.position.y)*.3;
  eyes.forEach((m,k)=>m.color.copy(R.b.some(b=>!b.dc&&Math.abs(b.s-(pp[i]+[DCP,0,-DCP][k]))<.3)?LED.a:LED.g))});
 // control panel on the walking-area side, past the bins; stack light on the top corner: red = down, amber = bins full
 K.box(.3,1.2,.5,M.steel,sx*(DW+.2),1.3,-(DL-.3));K.box(.01,.3,.3,M.screen,sx*(DW+.355),1.6,-(DL-.3));
 o.panelAt=[sx*(DW+.37),1.84,-(DL-.3)];
 o.binAt=[bx,cg.position.z];o.rect=[-DW-.45,DW+.45,-DL-.45,DL+.45];o.lampAt=[-sx*(DW-.2),3.0,DL-.2];o.labY=s.h+1.6;o.dc=true;
}

// ---------- capper: a glass cabinet with a capping head; caps come down from the overhead cap conveyor ----------
function mCap(g,s,i,o){
 g.rotation.y=stRot(i);const K=kit(g),hw=1.0,hl=1.4,[ax,sg]=inSide(i);
 cabinet(K,hw,hl,2.3,2.8);
 // Justin (Dec 2026): caps come down a chute and each bottle runs into its cap. The chute slopes down the way the belt
 // runs and holds one cap at its lip, tilted, right at neck height over the station point; the neck catches it (game.js
 // seats it: b.cap) and the next cap slides down into place. A pressure shoe just past it presses the cap home.
 const d=beltDir(i),r=g.rotation.y,fz=(d[0]*Math.sin(r)+d[1]*Math.cos(r))>=0?1:-1,A=new T.Vector3(0,2.3,-fz*.62),B=new T.Vector3(0,1.69,0);
 {const dv=B.clone().sub(A),L=dv.length(),cg=new T.Group();cg.position.copy(A).add(B).multiplyScalar(.5);cg.rotation.x=fz*Math.atan2(-dv.y,Math.abs(dv.z));g.add(cg);const Ck=kit(cg);
  Ck.box(.14,.015,L,M.steel,0,-.045,0);for(const s2 of[-1,1])Ck.box(.012,.07,L,M.steel,s2*.07,-.01,0)} // the chute: a floor and two side rails
 {const c=new T.CatmullRomCurve3([new T.Vector3(0,2.8,-fz*.15),new T.Vector3(0,2.62,-fz*.5),A.clone().setY(A.y+.08)]);K.mesh(new T.TubeGeometry(c,12,.05,8),M.steel,0,0,0)} // from the overhead feed
 K.box(.18,.05,.55,M.steelDk,0,1.74,fz*.38);K.cyl(.03,.4,M.steel,0,2.0,fz*.38); // pressure shoe on a rod
 const cq=K.mesh(capGeo,bMat.cap,0,B.y,0),ease=t=>t*t*(3-2*t);let last=-1,tt=1;
 anims.push(dt=>{if(!R)return;const n=R.capsPut||0;if(last>=0&&n!==last)tt=0;last=n;tt=Math.min(1,tt+dt*SPEEDS[spd]/.22);
  cq.position.lerpVectors(A,B,ease(tt));cq.rotation.x=-fz*.35;cq.visible=R.caps>0});
 if(ax===1){K.box(.6,1.2,.3,M.steel,hw-.4,1.3,sg*(hl+.2));o.panelAt=[hw-.22,1.76,sg*(hl+.37)]}
 else{K.box(.3,1.2,.9,M.steel,sg*(hw+.2),1.3,hl-.45);o.panelAt=[sg*(hw+.37),1.76,hl-.17]}
 o.rect=[-hw-.4,hw+.4,-hl-.4,hl+.4];K.cyl(.03,.25,M.dark,hw-.2,2.93,-hl+.2);o.lampAt=[hw-.2,3.15,-hl+.2];
}
