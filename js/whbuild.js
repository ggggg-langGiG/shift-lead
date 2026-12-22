// warehouse building (whbuild.js; Justin, Dec 20 2026: warehouse extension). Geometry: whlayout.js (WH, WH_*).
// Builds the warehouse shell in `world` (rebuilt with the layout, like the hall): walls with the hall's concrete look,
// a foundation wall down to the yard, roof deck on joists and girders, round LED high-bays, yellow columns along the
// dock wall and the front wall (solid), a polished floor with painted markings (storage lane lines and numbers, staging
// boxes, the drive lane, a pedestrian walkway from the walk-through doorway, a hatched keep-clear patch at the drive
// opening), dock doors with striped posts, bumpers and dock plates in BOTH dock walls (four in the near d = 0 wall,
// four in the far d = WH_D wall, the mirror: Justin, Dec 20 2026), and a few hanging signs. It does NOT draw
// stored racks (warehouse.js). Also here: the openings in the shared wall (whOpening, called from scene.js buildHall's
// wall loop), the lead's walk area (WH.walk, walkIn / walkClamp: player.js), the camera's open air (whCamOK: player.js
// camBlocked), the minimap (whMapSVG / whTick: render.js) and the shadow camera following the camera (whTick).
//
// For warehouse.js (forklifts): nothing solid stands in the forklift corridors: the only columns hug the two dock walls
// (d .62 and WH_D - .62, .33 m half-width) between the doors, and the storage block (lanes) is WH.store. WH.cols = the
// columns' collider boxes (flag wh:'col'), WH.store = the storage block's collider (flag wh:'store': solid for the lead
// and the camera; forklifts must skip it to drive into the lane ends), WH.ped = the painted walkway (paint only),
// WH.dockDoors[k] = {a,u,x,z,open,side,face,set(f)}: near doors first (side 'near', WH_DOCKS, d 0 wall), then the far
// ones (side 'far', WH_DOCKS_FAR, d WH_D wall); face = the outward unit [x,z] (where the trailer stands); set(0..1)
// rolls that door's shutter down (0) or up (1); built open.
const WHB={tex:{}};
function whMats(){if(WHB.m)return WHB.m;
 const po=k=>({polygonOffset:true,polygonOffsetFactor:-k,polygonOffsetUnits:-k});
 const hatch=canvasTex(128,128,(g,w,h)=>{g.clearRect(0,0,w,h);g.fillStyle='#ffc21a';for(let k=-2;k<3;k++){g.beginPath();g.moveTo(k*w/2,h);g.lineTo(k*w/2+w/4,h);g.lineTo(k*w/2+w/4+w,0);g.lineTo(k*w/2+w,0);g.fill()}});
 hatch.wrapS=hatch.wrapT=T.RepeatWrapping;
 const nums=canvasTex(2048,128,(g,w,h)=>{g.clearRect(0,0,w,h);g.fillStyle='#f2f2ee';g.font='700 92px Barlow, sans-serif';g.textAlign='center';g.textBaseline='middle';
  g.globalAlpha=.88;for(let k=0;k<WH_LN.n;k++)g.fillText(String(k+1),(k+.5)*w/WH_LN.n,h/2+4)}); // lane numbers 1..n in one strip
 return WHB.m={yel:mat('#ffc21a',{roughness:.6,...po(1)}),wht:mat('#e3e5df',{roughness:.7,...po(1)}),
  hatch:mat('#ffffff',{map:hatch,transparent:true,alphaTest:.4,roughness:.6,...po(2)}),
  nums:mat('#ffffff',{map:nums,transparent:true,alphaTest:.3,roughness:.7,side:T.DoubleSide,...po(3)}),
  lane:mat('#6f7375',{roughness:.95,...po(1)}),plate:mat('#8d9398',{metalness:.6,roughness:.45}),rub:mat('#151515',{roughness:.9}),
  sign:mat('#2a2f35',{metalness:.4,roughness:.5})}}
// a sign texture: text lines on a coloured board with a border (canvas, cached; every word Capitalised)
function whSignTex(key,lines,bg,fg,W,H){if(WHB.tex[key])return WHB.tex[key];
 return WHB.tex[key]=canvasTex(W,H,(g,w,h)=>{g.fillStyle=bg;g.fillRect(0,0,w,h);g.strokeStyle=fg;g.lineWidth=h*.05;g.strokeRect(h*.07,h*.07,w-h*.14,h-h*.14);
  g.fillStyle=fg;g.textAlign='center';g.textBaseline='middle';const n=lines.length,fs=Math.min(h*.62/n,w*.86/Math.max(...lines.map(s=>s.length))/.52);
  g.font=`700 ${fs}px Barlow, sans-serif`;lines.forEach((s,k)=>g.fillText(s,w/2,h*(k+.5)/n+fs*.04))})}
// flat quads merged into one mesh: each {c:[x,z] centre, r / f: unit right / up on the floor, hw, hh, y, uv:[u0,v0,u1,v1]}
function whQuads(qs,m){if(!qs.length)return null;const P=[],N=[],U=[],I=[];
 qs.forEach((q,k)=>{const [u0,v0,u1,v1]=q.uv||[0,0,1,1];
  for(const [sr,sf,u,v] of[[-1,-1,u0,v0],[1,-1,u1,v0],[-1,1,u0,v1],[1,1,u1,v1]]){P.push(q.c[0]+q.r[0]*q.hw*sr+q.f[0]*q.hh*sf,q.y,q.c[1]+q.r[1]*q.hw*sr+q.f[1]*q.hh*sf);N.push(0,1,0);U.push(u,v)}
  const b=k*4;I.push(b,b+2,b+1,b+1,b+2,b+3)});
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('normal',new T.Float32BufferAttribute(N,3));
 g.setAttribute('uv',new T.Float32BufferAttribute(U,2));g.setIndex(I);m.side=T.DoubleSide;const o=new T.Mesh(g,m);o.receiveShadow=true;world.add(o);return o}

function buildWarehouse(){if(!WH)return;
 const W_=WH,Mt=whMats(),P=W_.P,ea=W_.ea,ed=W_.ed,ax=Math.abs(ea[0])>.5;
 const add=o=>{world.add(o);return o};
 // a world-axis box covering a0 .. a1, d0 .. d1 (any order), y0 .. y1
 const boxAD=(a0,a1,d0,d1,y0,y1,m)=>{const p=P(a0,d0),q=P(a1,d1),x0=Math.min(p[0],q[0]),x1=Math.max(p[0],q[0]),z0=Math.min(p[1],q[1]),z1=Math.max(p[1],q[1]);
  const o=new T.Mesh(new T.BoxGeometry(x1-x0,y1-y0,z1-z0),m);o.position.set((x0+x1)/2,(y0+y1)/2,(z0+z1)/2);return add(o)};
 const rect=(a0,a1,d0,d1,y,uv)=>({c:P((a0+a1)/2,(d0+d1)/2),r:ea,f:ed,hw:Math.abs(a1-a0)/2,hh:Math.abs(d1-d0)/2,y,uv});
 // ---- floor ----
 {const ft=floorTex.clone();ft.needsUpdate=true;ft.repeat.set(WH_W/8,WH_D/8);
  whQuads([rect(0,WH_W,0,WH_D,0)],mat('#ffffff',{map:ft,roughnessMap:ft,roughness:.75,metalness:0}))}
 // ---- walls: the near dock wall (d 0), the far end (a WH_W) and the far dock wall (d WH_D), each dock wall with its four
 // doors. The shared wall is the factory's own side wall (scene.js buildHall cuts the drive opening and the walk-through
 // doorway in it); where the warehouse runs on past the factory's far wall it gets its own piece of wall at a 0.
 // inward: unit vector into the warehouse. holes: [{s (along the run), w, y0, y1}]
 const wall=(fix,c,s0,s1,inward,holes)=>{
  const p0=fix==='d'?P(s0,c):P(c,s0),p1=fix==='d'?P(s1,c):P(c,s1),wax=Math.abs(p1[0]-p0[0])>Math.abs(p1[1]-p0[1]),inn=Math.sign(wax?inward[1]:inward[0]);
  const piece=(u0,u1,y0,y1)=>{if(u1-u0<.01||y1-y0<.01)return;const o=fix==='d'?boxAD(u0,u1,c-.3,c+.3,y0,y1,wallM):boxAD(c-.3,c+.3,u0,u1,y0,y1,wallM);
   o.material=wallBox(o.geometry,wax,inn,o.position.x,o.position.y,o.position.z);o.receiveShadow=true};
  let cur=s0;for(const o of holes.slice().sort((p,q)=>p.s-q.s)){const u0=o.s-o.w/2,u1=o.s+o.w/2;piece(cur,u0,0,WH_H);piece(u0,u1,0,o.y0);piece(u0,u1,o.y1,WH_H);cur=u1}
  piece(cur,s1,0,WH_H);
  // the foundation wall down to the yard (top 4 mm under the floor, like the hall's)
  if(fix==='d')boxAD(s0,s1,c-.3,c+.3,-YD-.054,-.004,seamM);else boxAD(c-.3,c+.3,s0,s1,-YD-.054,-.004,seamM);
  // panel seams on the inside face every 6 m (instanced), not across a hole
  const sm=[];for(let u=s0+3;u<s1-1;u+=6)if(holes.every(o=>Math.abs(o.s-u)>o.w/2+.1)){const q=fix==='d'?P(u,c):P(c,u);sm.push([q[0]+inward[0]*.31,q[1]+inward[1]*.31])}
  if(sm.length){const im=new T.InstancedMesh(new T.BoxGeometry(wax?.07:.02,WH_H,wax?.02:.07),seamM,sm.length),m4=new T.Matrix4();sm.forEach(([x,z],k)=>im.setMatrixAt(k,m4.makeTranslation(x,WH_H/2,z)));add(im)}};
 wall('d',0,.3,WH_W+.3,ed,WH_DOCKS.map(a=>({s:a,w:WH_DOOR_W,y0:0,y1:4.8})));
 wall('a',WH_W,.3,WH_D-.3,[-ea[0],-ea[1]],[]);
 wall('d',WH_D,.3,WH_W+.3,[-ed[0],-ed[1]],WH_DOCKS_FAR.map(a=>({s:a,w:WH_DOOR_W,y0:0,y1:4.8})));
 // how far the factory runs along the shared wall (its far wall's middle line, in d); past it (+.3: that wall's outer
 // face) up to the far dock wall's outer face, the warehouse needs its own wall on the shared side
 {const Df=Math.max(...[[HALL.x0,HALL.z0],[HALL.x0,HALL.z1],[HALL.x1,HALL.z0],[HALL.x1,HALL.z1]].map(([x,z])=>W_.ad(x,z)[1]));W_.Df=Df;
  if(WH_D>Df+.05)wall('a',0,Df+.3,WH_D+.3,ea,[])}
 // ---- roof deck, joists across the short way (a) every 2.5 m, girders along d every 12 m
 {const rt=roofTex.clone();rt.needsUpdate=true;rt.repeat.set(WH_W/1.2,1);const r=boxAD(.3,WH_W+.35,-.35,WH_D+.35,WH_H,WH_H+.4,mat('#ffffff',{map:rt,roughness:.8,metalness:.3}));r.material.side=T.DoubleSide;
  const js=[],gs=[];for(let d=1.25;d<WH_D;d+=2.5)js.push(d);for(let a=6;a<WH_W-2;a+=12)gs.push(a);
  const jm=new T.InstancedMesh(new T.BoxGeometry(ax?WH_W-.6:.12,.55,ax?.12:WH_W-.6),joistM,js.length),gm=new T.InstancedMesh(new T.BoxGeometry(ax?.3:WH_D-.6,.8,ax?WH_D-.6:.3),joistM,gs.length),m4=new T.Matrix4();
  js.forEach((d,k)=>{const [x,z]=P(WH_W/2+.15,d);jm.setMatrixAt(k,m4.makeTranslation(x,WH_H-.28,z))});
  gs.forEach((a,k)=>{const [x,z]=P(a,WH_D/2);gm.setMatrixAt(k,m4.makeTranslation(x,WH_H-.7,z))});add(jm);add(gm)}
 // ---- round LED high-bays every 6 m (instanced: housing, lit disc, hanger)
 {const n=[],LY=WH_H-2.4;for(let a=4;a<=WH_W-3;a+=6)for(let d=4;d<=WH_D-3;d+=6)n.push(P(a,d));
  const hs=new T.InstancedMesh(new T.CylinderGeometry(.3,.42,.28,20),mat('#3a3f45',{metalness:.6,roughness:.4}),n.length),pn=new T.InstancedMesh(new T.CylinderGeometry(.36,.36,.03,20),lampM,n.length);
  const hg=new T.InstancedMesh(new T.BoxGeometry(.02,2.4,.02),joistM,n.length),m4=new T.Matrix4();
  n.forEach(([x,z],k)=>{hs.setMatrixAt(k,m4.makeTranslation(x,LY+.14,z));pn.setMatrixAt(k,m4.makeTranslation(x,LY-.01,z));hg.setMatrixAt(k,m4.makeTranslation(x,LY+1.4,z))});add(hs);add(pn);add(hg)}
 // ---- yellow steel columns (solid) in both dock walls' corners only (close to the wall, d .29 .. .95 from it): between
 // the doors are the forklifts' dock approaches (door a +-3.2) and parking bays (a 14.5 / 23.5 / 32.5 / 41, warehouse.js
 // WH_PARK), so nothing solid stands there. None on the end wall (a WH_W): side aisle B runs up to it.
 W_.cols=[];
 {const CA=[5,46.5],spots=[...CA.map(a=>[a,.62]),...CA.map(a=>[a,WH_D-.62])]; // (close to the wall: the lead walks past them)
  const cm=new T.InstancedMesh(new T.BoxGeometry(.55,WH_H,.55),pilM,spots.length),bm=new T.InstancedMesh(new T.BoxGeometry(.9,.06,.9),pilM,spots.length),m4=new T.Matrix4();
  spots.forEach(([a,d],k)=>{const [x,z]=P(a,d);cm.setMatrixAt(k,m4.makeTranslation(x,WH_H/2,z));bm.setMatrixAt(k,m4.makeTranslation(x,.03,z));
   const c={minx:x-.33,maxx:x+.33,minz:z-.33,maxz:z+.33,wh:'col'};colliders.push(c);W_.cols.push(c)});
  cm.castShadow=true;add(cm);add(bm)}
 // ---- floor markings (merged: one mesh per paint) ----
 const yl=[],wl=[],ln=WH_LN,lo=ln.a0-ln.pitch/2,hi=ln.a0+(ln.n-.5)*ln.pitch,DL=3.3; // DL: the forklifts' drive line (warehouse.js)
 for(let k=0;k<=ln.n;k++){const a=lo+k*ln.pitch;yl.push(rect(a-.05,a+.05,ln.d0,ln.d1,.015))}         // lane boundary lines
 for(const d of[ln.d0,ln.d1])yl.push(rect(lo-.05,hi+.05,d-.08,d+.08,.017));                       // the storage block's front / back edge (aisle edges)
 // the drive lane along the dock wall: a darker strip with a dashed yellow centre line, like the factory's lane
 whQuads([rect(3.6,WH_W-.3,.3,5.6,.012)],Mt.lane); // (5.6: clear of the staging boxes; the drive opening is wider since Dec 21 2026)
 for(let a=4.4;a<WH_W-1.5;a+=3)yl.push(rect(a,a+1.4,DL-.09,DL+.09,.024));
 // outbound staging boxes: a white outline in front of each dock door, near and far (racks wait here for a trailer)
 for(const [a,d0,d1] of[...WH_DOCKS.map(a=>[a,6.2,11.4]),...WH_DOCKS_FAR.map(a=>[a,WH_D-11.4,WH_D-6.2])]){const a0=a-2.2,a1=a+2.2;
  wl.push(rect(a0,a1,d0-.05,d0+.05,.019),rect(a0,a1,d1-.05,d1+.05,.019),rect(a0-.05,a0+.05,d0+.05,d1-.05,.018),rect(a1-.05,a1+.05,d0+.05,d1-.05,.018))}
 // pedestrian walkway from the walk-through doorway, along the shared wall to the back aisle: yellow edges, white bars
 W_.ped={a0:.3,a1:2.4,d0:WH_WALK.d-3.5,d1:WH_D-1.5}; // (starts 3.5 m before the doorway, past the drive opening's hatched patch)
 {const pw=W_.ped;for(const a of[pw.a0+.25,pw.a1-.1])yl.push(rect(a-.06,a+.06,pw.d0,pw.d1,.015));
  for(let d=pw.d0+.4;d<pw.d1-.2;d+=1.1)wl.push(rect(pw.a0+.5,pw.a1-.3,d,d+.5,.016))}
 whQuads(yl,Mt.yel);whQuads(wl,Mt.wht);
 // hatched keep-clear patch inside the drive opening (forklifts only, nobody stands here)
 {const a0=.35,a1=3.5,d0=WH_DRIVE.d0,d1=WH_DRIVE.d1;whQuads([rect(a0,a1,d0,d1,.02,[0,0,(a1-a0)/1.1,(d1-d0)/1.1])],Mt.hatch);
  whQuads([[a0,a1,d0,d0+.1],[a0,a1,d1-.1,d1],[a1-.1,a1,d0,d1]].map(([p0,p1,q0,q1])=>rect(p0,p1,q0,q1,.021)),Mt.yel)}
 // lane numbers at both ends of each lane (front: read from the front aisle; back: from the back aisle)
 {const q=[],rf=[-ed[1],ed[0]];
  for(let k=0;k<ln.n;k++){const a=ln.a0+k*ln.pitch,uv=[k/ln.n,0,(k+1)/ln.n,1];
   q.push({c:P(a,ln.d0-.75),r:rf,f:ed,hw:.6,hh:.55,y:.022,uv});
   q.push({c:P(a,ln.d1+.75),r:[-rf[0],-rf[1]],f:[-ed[0],-ed[1]],hw:.6,hh:.55,y:.022,uv})}
  whQuads(q,Mt.nums)}
 // ---- dock doors (near wall d 0, then the far wall d WH_D): striped posts inside, the roll-up shutter (rolled up =
 // open), bumpers and a dock plate. dw = the wall's d, s = +1 / -1: the way into the warehouse along d.
 W_.dockDoors=[];
 for(const [dw,s,list,side] of[[0,1,WH_DOCKS,'near'],[WH_D,-1,WH_DOCKS_FAR,'far']])for(const a of list){const hw=WH_DOOR_W/2,dd_=v=>dw+s*v;
  for(const t of[-1,1]){const [px,pz]=P(a+t*(hw+.2),dd_(.5));const o=new T.Mesh(new T.BoxGeometry(.3,4.8,.3),hazM);o.position.set(px,2.4,pz);add(o);
   for(let y=.4;y<4.8;y+=.9){const k=new T.Mesh(new T.BoxGeometry(.32,.3,.32),hazK);k.position.set(px,y,pz);add(k)}
   boxAD(a+t*(hw+.3)-.12,a+t*(hw+.3)+.12,dd_(-.31),dd_(-.45),-.62,-.12,Mt.rub)} // rubber dock bumper on the foundation, outside
  boxAD(a-1.1,a+1.1,dd_(.31),dd_(1.9),0,.025,Mt.plate); // steel dock plate (the leveller) inside the door
  const [rx,rz]=P(a,dd_(.55)),roll=new T.Mesh(new T.CylinderGeometry(.4,.4,WH_DOOR_W+.3,14),shutterM);roll.rotation[ax?'z':'x']=Math.PI/2;roll.position.set(rx,4.8+.35,rz);add(roll);
  const [sx,sz]=P(a,dw),sh=new T.Mesh(new T.BoxGeometry(ax?WH_DOOR_W:.1,1,ax?.1:WH_DOOR_W),shutterM);sh.position.set(sx,4.8,sz);sh.visible=false;add(sh);
  const face=s>0?[-ed[0],-ed[1]]:[ed[0],ed[1]];
  const dd={a,u:ax?sx:sz,x:sx,z:sz,open:1,side,face,sh,set(f){f=Math.max(0,Math.min(1,f));this.open=f;const h=(1-f)*4.8;this.sh.visible=h>.02;this.sh.scale.y=Math.max(.01,h);this.sh.position.y=4.8-h/2}};
  W_.dockDoors.push(dd);
  // door number outside over the door, and the hanging "Shipping Dock N" sign inside
  const n=W_.dockDoors.length;whSign('dockout'+n,['Dock '+n],'#1c4f8a','#ffffff',1.6,.5,a,dd_(-.38),5.5,ed,.08,true);
  whSign('dock'+n,['Shipping Dock '+n],'#1c4f8a','#ffffff',3.2,.8,a,dd_(1.6),6.3,ed)}
 // ---- hanging signs over the aisles (all above 5.5 m: forklift masts pass under) and one on the wall
 {const h=Math.ceil(ln.n/2); // (lane count from WH_LN: the forklift role batch made the lanes wider and fewer)
  whSign('l16',[`Lanes 1 - ${h}`],'#14663a','#ffffff',3,.8,ln.a0+(h-1)/2*ln.pitch,ln.d0-1.6,6.6,ed);
  whSign('l712',[`Lanes ${h+1} - ${ln.n}`],'#14663a','#ffffff',3,.8,ln.a0+(h+(ln.n-1))/2*ln.pitch,ln.d0-1.6,6.6,ed);
  // the same over the lanes' backs (read from the back aisle), with the put-away sign between them
  whSign('l16',[`Lanes 1 - ${h}`],'#14663a','#ffffff',3,.8,ln.a0+(h-1)/2*ln.pitch,ln.d1+1.6,6.6,ed);
  whSign('l712',[`Lanes ${h+1} - ${ln.n}`],'#14663a','#ffffff',3,.8,ln.a0+(h+(ln.n-1))/2*ln.pitch,ln.d1+1.6,6.6,ed)}
 // (staging signs between the middle two docks of each wall: a 23.5 with four doors)
 const midA=L=>(L[(L.length-1)>>1]+L[L.length>>1])/2;
 whSign('stage',['Outbound Staging'],'#1c4f8a','#ffffff',3.6,.8,midA(WH_DOCKS),8.8,6.9,ed);
 whSign('stage',['Outbound Staging'],'#1c4f8a','#ffffff',3.6,.8,midA(WH_DOCKS_FAR),WH_D-8.8,6.9,ed);
 whSign('back',['Put-Away Aisle'],'#14663a','#ffffff',3.2,.8,midA(WH_DOCKS_FAR),ln.d1+1.6,6.6,ed);
 whSign('fork',['Caution','Forklift Traffic'],'#ffc21a','#151515',2.4,1,2.2,DL,6,ea);
 whSign('fork',['Caution','Forklift Traffic'],'#ffc21a','#151515',2.4,1,2.2,WH_D-3.3,6,ea);
 whSign('ped',['Pedestrian Walkway'],'#ffffff','#1a1a1a',2.4,.55,.38,WH_WALK.d+3.4,3.2,ea,.05,true);
 // ---- the storage block: solid for the lead and the camera (racks stand there); forklifts drive into the lane ends
 {const p=P(lo-.15,ln.d0+.15),q=P(hi+.15,ln.d1-.15);W_.store={minx:Math.min(p[0],q[0]),maxx:Math.max(p[0],q[0]),minz:Math.min(p[1],q[1]),maxz:Math.max(p[1],q[1]),wh:'store'};colliders.push(W_.store)}
 whRacking(); // the green uprights, orange beams and lane-front tags round the lanes
 // ---- where the lead may stand: the factory's box, the warehouse floor, and the walk-through doorway joining them
 {const r=(p,q)=>({x0:Math.min(p[0],q[0]),x1:Math.max(p[0],q[0]),z0:Math.min(p[1],q[1]),z1:Math.max(p[1],q[1])});
  W_.floor=r(P(1.45,1.45),P(WH_W-1.45,WH_D-1.45)); // (1.45: clear of the columns by the walls, so walking along a wall never snags)
  const lat=WH_WALK.w/2-PR-.02;W_.door=r(P(-1.3,WH_WALK.d-lat),P(1.55,WH_WALK.d+lat));
  W_.walk=[HALL.pb,W_.floor,W_.door]}
}
// ---- storage racking (racking look batch, Dec 20 2026, from Justin's photos): drive-in style framing round the floor
// lanes. Sage-green punched uprights stand ONLY on the lane boundaries (a = a0 - pitch/2 + k*pitch), in frames of two
// (whFrames: f0 + f*fp and .8 m behind) with horizontal and diagonal braces in the boundary plane, orange step beams along each boundary
// (between the two rack levels and up high) and across the lane fronts / backs above the top rack. A lane is 2.6 m wide
// (WH_LN.pitch; 2.0 before the forklift role batch): racks are 1.46 m, a forklift's footprint is +-.82 m (WHF_HW), so
// a .12 m upright on the boundary leaves ~.42 m to the footprint. Cross beams sit at WHR.yX (bottom 4.36 m), over a
// top-level rack on raised forks (~4.05 m). On each lane's front upright: a location tag (arrow toward the lane, barcode,
// made-up code), a big white lane number and a yellow "Do Not Exceed 2" sign. Scenery only, inside WH.store.
const WHR={f0:13.2,fp:4.2,nf:5,fd:.8,h:4.6,uw:.12,ud:.1,yB:[1.98,4.2],yX:4.45};
// the frames along a boundary, worked out from WH_LN (warehouse made bigger, Dec 20 2026: lanes d 14 .. 40): the first
// upright .2 m inside the lanes' front edge, the last .2 m inside the back edge, frames about 4.2 m apart
const whFrames=()=>{const f0=WH_LN.d0+.2,L=WH_LN.d1-.2-WHR.fd-f0,nf=Math.max(2,Math.round(L/4.2)+1);return {f0,nf,fp:L/(nf-1)}};
function whRackTex(){if(WHB.rk&&WHB.rkR===WHB.rkRight)return WHB.rk;WHB.rkR=WHB.rkRight;
 const up=canvasTex(64,128,(g,w,h)=>{g.fillStyle='#8aa898';g.fillRect(0,0,w,h);
  for(let i=0;i<40;i++){g.fillStyle=`rgba(${i%2?40:200},${i%2?50:210},${i%2?45:200},.12)`;g.fillRect(Math.random()*w,Math.random()*h,2+Math.random()*4,2+Math.random()*4)}
  g.fillStyle='#1f2422';for(const x of[.2,.8])for(const y of[.25,.75]){g.beginPath();g.arc(x*w,y*h,w*.11,0,7);g.fill()}});
 up.wrapS=up.wrapT=T.RepeatWrapping;up.repeat.set(1,WHR.h/.24);
 // the lane-front decals: one 80 x 1000 px column per lane (.11 x 1.375 m on the post, y .55 .. 1.925)
 const CW=80,CH=1000,lab=canvasTex(CW*WH_LN.n,CH,(g,w,h)=>{g.clearRect(0,0,w,h);
  for(let k=0;k<WH_LN.n;k++){const x0=k*CW,R=WHB.rkRight;
   // location tag (top): white, arrow, barcode, code
   g.fillStyle='#f4f4f0';g.fillRect(x0+4,20,CW-8,300);g.fillStyle='#111';
   g.save();g.translate(x0+CW/2,60);if(!R)g.scale(-1,1);g.beginPath();g.moveTo(26,0);g.lineTo(6,-18);g.lineTo(6,-7);g.lineTo(-26,-7);g.lineTo(-26,7);g.lineTo(6,7);g.lineTo(6,18);g.closePath();g.fill();g.restore();
   let y=95,s=k*7919+13;while(y<255){s=(s*16807)%2147483647;const t=1+s%5;g.fillRect(x0+10,y,CW-20,t);y+=t+1+(s>>3)%4}
   g.font='700 21px Barlow, Arial Narrow, sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('L'+String(k+1).padStart(2,'0')+'-A1',x0+CW/2,292);
   // big white lane number
   g.fillStyle='#f6f6f2';g.font=`700 ${k>=9?58:84}px Barlow, sans-serif`;g.fillText(String(k+1),x0+CW/2,520);
   // yellow sign (bottom)
   g.fillStyle='#f5d31c';g.fillRect(x0+3,690,CW-6,170);g.fillStyle='#111';g.font='800 17px Barlow, Arial Narrow, sans-serif';
   g.fillText('Do Not',x0+CW/2,725);g.fillText('Exceed',x0+CW/2,755);g.font='800 52px Barlow, sans-serif';g.fillText('2',x0+CW/2,815)}});
 return WHB.rk={up:mat('#ffffff',{map:up,roughness:.65,metalness:.3}),beam:mat('#ee5f1c',{roughness:.55,metalness:.3}),
  plate:mat('#59675f',{roughness:.7,metalness:.3}),lab:mat('#ffffff',{map:lab,transparent:true,alphaTest:.3,roughness:.7,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2})}}
function whRacking(){const W_=WH,P=W_.P,ln=WH_LN,ed=W_.ed,R={...WHR,...whFrames()};
 // is +a on the right of someone in the front aisle looking down the lanes (+d)? (the tag arrows point into the lane)
 WHB.rkRight=(-ed[1])*W_.ea[0]+ed[0]*W_.ea[1]>0;const M=whRackTex();
 const yaw=W_.yaw(ed),q0=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),yaw),m4=new T.Matrix4(),one=new T.Vector3(1,1,1),qx=new T.Quaternion(),q=new T.Quaternion();
 const at=(a,d,y)=>{const [x,z]=P(a,d);return new T.Vector3(x,y,z)};
 const inst=(geo,m,list,sh)=>{const im=new T.InstancedMesh(geo,m,list.length);list.forEach((t,i)=>im.setMatrixAt(i,t));im.castShadow=!!sh;im.receiveShadow=true;world.add(im);return im};
 const bounds=[];for(let k=0;k<=ln.n;k++)bounds.push(ln.a0-ln.pitch/2+k*ln.pitch);
 const ds=[];for(let f=0;f<R.nf;f++)ds.push(R.f0+f*R.fp,R.f0+f*R.fp+R.fd); // upright positions along each boundary (front .. back)
 const ups=[],pls=[],hor=[],dia=[],bms=[];
 const D=R.fd,dl=1.0,dg=Math.hypot(D,dl),th=Math.atan2(D,dl);
 for(const a of bounds){
  for(const d of ds){ups.push(m4.clone().compose(at(a,d,R.h/2),q0,one));pls.push(m4.clone().compose(at(a,d,.012),q0,one))}
  for(let f=0;f<R.nf;f++){const dm=R.f0+f*R.fp+D/2;
   for(const y of[.25,4.45])hor.push(m4.clone().compose(at(a,dm,y),q0,one));
   for(let i=0;i<4;i++){qx.setFromAxisAngle(new T.Vector3(1,0,0),(i%2?1:-1)*th);q.copy(q0).multiply(qx);dia.push(m4.clone().compose(at(a,dm,.25+dl*(i+.5)),q,one))}}
  for(const y of R.yB)bms.push(m4.clone().compose(at(a,(ds[0]+ds[ds.length-1])/2,y),q0,one))}
 inst(new T.BoxGeometry(R.uw,R.h,R.ud),M.up,ups,1);inst(new T.BoxGeometry(.22,.024,.2),M.plate,pls);
 inst(new T.BoxGeometry(.05,.05,D),M.up,hor,1);inst(new T.BoxGeometry(.04,dg,.04),M.up,dia,1);
 const L=ds[ds.length-1]-ds[0];inst(new T.BoxGeometry(.1,.14,L),M.beam,bms,1);
 // across the lane fronts and backs, above the top rack
 {const A=bounds[bounds.length-1]-bounds[0],g=new T.BoxGeometry(A,.16,.13),am=(bounds[0]+bounds[bounds.length-1])/2;
  const qa=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),W_.yaw(W_.ea)-Math.PI/2);
  inst(g,M.beam,[ds[0],ds[ds.length-1]].map(d=>m4.clone().compose(at(am,d,R.yX),qa,one)),1)}
 // the decals on each lane's front upright (the boundary at the lane's -a side), facing the front aisle
 const qf=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),W_.yaw([-ed[0],-ed[1]]));
 for(let k=0;k<ln.n;k++){const g=new T.PlaneGeometry(.11,1.375),uv=g.attributes.uv;
  for(let i=0;i<uv.count;i++)uv.setX(i,(k+uv.getX(i))/ln.n);
  const o=new T.Mesh(g,M.lab);o.position.copy(at(bounds[k],ds[0]-R.ud/2-.004,.55+1.375/2));o.quaternion.copy(qf);world.add(o)}}
// a hanging (or wall) sign: a thin box with the text on both big faces, facing along `face` (unit [x,z]); on two rods
// from the roof unless `flat` (then t = its thickness: mounted on a wall)
function whSign(key,lines,bg,fg,w,h,a,d,y,face,t,flat){const Mt=whMats(),[x,z]=WH.P(a,d),px=Math.round(w*160),py=Math.round(h*160);
 const tm=new T.MeshStandardMaterial({map:whSignTex(key,lines,bg,fg,px,py),roughness:.6,metalness:0});
 const g=new T.Group();g.position.set(x,y,z);g.rotation.y=Math.atan2(face[0],face[1]);world.add(g);
 const b=new T.Mesh(new T.BoxGeometry(w,h,t||.06),[Mt.sign,Mt.sign,Mt.sign,Mt.sign,tm,tm]);g.add(b);
 if(!flat)for(const s of[-1,1]){const L=WH_H-y-h/2,r=new T.Mesh(new T.BoxGeometry(.03,L,.03),joistM);r.position.set(s*w*.4,h/2+L/2,0);g.add(r)}
 return g}

// The two openings in the shared wall (scene.js buildHall's wall loop calls this for holes flagged wh): o = the hole
// {u,w,y0,y1,wh:'drive'|'walk'}, w = the wall {ax,c,inn}, at(u,c) = world point, bx = buildHall's box helper.
function whOpening(o,w,at,bx){const inn=w.inn,fz=v=>w.c+inn*v; // fz(+) = factory side, fz(-) = warehouse side
 if(o.wh==='drive'){
  // a wide forklift opening: striped posts on both faces at the end clear of the dock wall, a striped header over it
  // on both faces, and a steel plate over the floor joint
  for(const e of[o.u-o.w/2,o.u+o.w/2]){if(Math.abs(e-WH.wl)<.9)continue;const s=e<o.u?-1:1;
   for(const f of[.5,-.5]){const [px,pz]=at(e+s*.2,fz(f));bx(.3,o.y1,.3,hazM,px,o.y1/2,pz);for(let y=.4;y<o.y1;y+=.9)bx(.32,.3,.32,hazK,px,y,pz)}}
  for(const f of[.36,-.36]){const [hx,hz]=at(o.u,fz(f));bx(w.ax?o.w:.1,.3,w.ax?.1:o.w,hazM,hx,o.y1+.15,hz);
   for(let u=o.u-o.w/2+.3;u<o.u+o.w/2-.2;u+=.8){const [kx,kz]=at(u,fz(f*1.04));bx(w.ax?.3:.1,.3,w.ax?.1:.3,hazK,kx,o.y1+.15,kz)}}
  {const [x,z]=at(o.u,w.c);bx(w.ax?o.w:.7,.02,w.ax?.7:o.w,M.steel,x,.01,z)}
  whSign('drvIn',['Forklifts Only'],'#ffc21a','#151515',2.2,.5,-.47,(WH_DRIVE.d0+WH_DRIVE.d1)/2,o.y1+.65,[-WH.ea[0],-WH.ea[1]],.08,true);
 }else{
  // the walk-through doorway: dark frame inside the hole (never against a wall face), a steel threshold, and a sign
  // over it on each side ("Warehouse" from the factory, "Production Floor" from the warehouse)
  const cw=WH_WALK.w,FH=WH_WALK.h+.12,[x,z]=at(o.u,w.c);
  for(const s of[-1,1]){const [px,pz]=at(o.u+s*(cw/2+.05),w.c);bx(w.ax?.1:.64,FH,w.ax?.64:.1,winFrameM,px,FH/2,pz)}
  bx(w.ax?cw:.64,.12,w.ax?.64:cw,winFrameM,x,WH_WALK.h+.06,z);
  bx(w.ax?cw:.66,.02,w.ax?.66:cw,M.steel,x,.01,z);
  whSign('toWh',['Warehouse'],'#1aa64a','#ffffff',1.5,.36,-.36,WH_WALK.d,WH_WALK.h+.45,[-WH.ea[0],-WH.ea[1]],.05,true);
  whSign('toPr',['Production Floor'],'#1aa64a','#ffffff',1.9,.36,.36,WH_WALK.d,WH_WALK.h+.45,WH.ea,.05,true);
  // keep the factory floor in front of it clear (rack stacks along the wall): walk-through, not solid for anybody
  {const [cx,cz]=at(o.u,fz(1.9)),hw=w.ax?1.6:1.5,hd=w.ax?1.5:1.6;colliders.push({minx:cx-hw,maxx:cx+hw,minz:cz-hd,maxz:cz+hd,walk:true,keep:1})}
 }}

// ---- the lead's walk area (player.js hits / pushOut): the union of WH.walk's rects (just HALL.pb with no warehouse)
const walkRects=()=>WH&&WH.walk?WH.walk:[HALL.pb];
function walkIn(x,z){for(const b of walkRects())if(x>=b.x0&&x<=b.x1&&z>=b.z0&&z<=b.z1)return true;return false}
function walkClamp(x,z){let best=null,bd=1e9;
 for(const b of walkRects()){const cx=Math.max(b.x0,Math.min(b.x1,x)),cz=Math.max(b.z0,Math.min(b.z1,z)),d=(cx-x)**2+(cz-z)**2;if(d<bd){bd=d;best=[cx,cz]}if(d===0)break}
 return best}
const inWH=(x,z,m=0)=>!!WH&&x>WH.box.x0+m&&x<WH.box.x1-m&&z>WH.box.z0+m&&z<WH.box.z1-m;
// is a camera point outside the factory's own box still open air? (inside the warehouse, or in one of the two openings)
// (WH_CAMD: farther off the two dock walls, so it never sits in the doors' striped posts or rolled-up shutters)
const WH_CAMD=1;
function whCamOK(x,z,y){if(!WH)return false;
 const [a,d]=WH.ad(x,z);
 if(inWH(x,z,.6)&&d>WH_CAMD&&d<WH_D-WH_CAMD&&y<WH_H-.3)return true;
 if(Math.abs(a)>.95||y<.1)return false;
 if(d>WH_DRIVE.d0+.12&&d<WH_DRIVE.d1-.12&&y<WH_DRIVE.h-.08)return true;
 return Math.abs(d-WH_WALK.d)<WH_WALK.w/2-.12&&y<WH_WALK.h-.08}

// ---- minimap (render.js mapSVG): the warehouse outline, its lanes (faint), the dock doors, the two openings
const mpx=x=>(x*20+500).toFixed(1),mpz=z=>(z*20+310).toFixed(1);
function whMapSVG(){if(!WH)return '';const b=WH.box,P=WH.P,ln=WH_LN;let s='';
 s+=`<rect x="${mpx(b.x0)}" y="${mpz(b.z0)}" width="${(b.x1-b.x0)*20}" height="${(b.z1-b.z0)*20}" fill="#1b1f24" stroke="#6b7682" stroke-width="8"/>`;
 const line=(p,q,c,wd,da)=>`<line x1="${mpx(p[0])}" y1="${mpz(p[1])}" x2="${mpx(q[0])}" y2="${mpz(q[1])}" stroke="${c}" stroke-width="${wd}"${da?` stroke-dasharray="${da}"`:''}/>`;
 for(let k=0;k<ln.n;k++){const a=ln.a0+k*ln.pitch;s+=line(P(a,ln.d0),P(a,ln.d1),'#3d4650',22)}
 for(const a of WH_DOCKS)s+=line(P(a-WH_DOOR_W/2,0),P(a+WH_DOOR_W/2,0),'#ffc21a',14);
 for(const a of WH_DOCKS_FAR)s+=line(P(a-WH_DOOR_W/2,WH_D),P(a+WH_DOOR_W/2,WH_D),'#ffc21a',14);
 s+=line(P(0,WH_DRIVE.d0+.2),P(0,WH_DRIVE.d1-.2),'#2a2f35',18)+line(P(-1,3.3),P(WH_W-2,3.3),'#ffc21a',4,'10 8');
 s+=line(P(0,WH_WALK.d-WH_WALK.w/2),P(0,WH_WALK.d+WH_WALK.w/2),'#7fe08a',14);
 return `<g class="wh" pointer-events="none">${s}</g>`}
// every frame (render.js hud): the minimap shows the warehouse while the lead is in it; the shadow camera moves over
// whichever building the camera is in (its frustum covers one building at full sharpness, not both)
const WHT={map:'',sh:''};
function whTick(){if(!WH)return;const b=WH.box,inw=inWH(P.x,P.z,-.2);
 const vb=inw?(()=>{const h=(b.z1-b.z0)*20+160,w=h*1000/620,cx=(b.x0+b.x1)/2*20+500,cz=(b.z0+b.z1)/2*20+310;return `${(cx-w/2).toFixed(0)} ${(cz-h/2).toFixed(0)} ${w.toFixed(0)} ${h.toFixed(0)}`})():'0 0 1000 620';
 if(vb!==WHT.map){WHT.map=vb;const m=$('mini');if(m)m.setAttribute('viewBox',vb)}
 const cw=inWH(cam.position.x,cam.position.z,.3),k=cw?'w':'f';
 if(k!==WHT.sh){WHT.sh=k;const t=cw?[(b.x0+b.x1)/2,0,(b.z0+b.z1)/2]:[0,0,0];sun.target.position.set(...t);sun.target.updateMatrixWorld();sun.position.set(t[0]+14,30,t[2]+10);
  // the shadow camera's box: the factory's own (scene.js) outside the warehouse; inside, big enough for the whole
  // warehouse (48 x 54 m, roof included, seen from the sun's slant: up to ~36 m from the middle each way)
  const sc=sun.shadow.camera;if(!WHT.box0)WHT.box0={left:sc.left,right:sc.right,top:sc.top,bottom:sc.bottom};
  const hb=Math.max(Math.abs(b.x1-b.x0),Math.abs(b.z1-b.z0))/2+9;
  Object.assign(sc,cw?{left:-Math.max(WHT.box0.right,hb),right:Math.max(WHT.box0.right,hb),top:Math.max(WHT.box0.top,hb),bottom:-Math.max(WHT.box0.top,hb)}:WHT.box0);sc.updateProjectionMatrix();
  sun.shadow.needsUpdate=true}}
