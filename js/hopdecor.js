// hopdecor.js: scenery round the bulk cap hopper and cap pallet (loads after baler.js)
// Justin (Dec 21 2026): "I want there to just be more stuff around the bulk cap hopper, but I don't want it to crowd it or
// confuse it. It just looks kind of empty over here." Plain factory clutter on the hopper's outside (away from the filler),
// all original simple shapes: a stretch-wrapped pallet of cap boxes (2 layers, scenery only: not the grab pallet), a stack
// of empty wooden pallets, a yellow cardboard bin with flattened boxes and a broom and dustpan leaning on it, a rolling step
// stand parked beside the bin (for the hopper's top), a yellow post with a fire extinguisher, a red sign and an inspection clipboard,
// a parked hand pallet jack, and yellow floor tape round the hopper / pallet zone with a "CAPS ONLY" stencil and corner
// marks for the pallet's spot. The hopper and the grab pallet are not touched.
// Where: worked out every build (buildPlant is wrapped below, so it runs after the hopper, pallet, cap conveyor, reject
// bucket, stairs and baler exist, and before the wall rack stacks, which then keep clear of it). Frame: the hopper is the
// origin, `s` = outward (away from the filler, -inN), `t` = toward the pallet. Everything stands in a row about 3.4-5.3 m out
// from the hopper / pallet line, past the crew's lane round their outer side (Real line: x 21.7-24.2). Each item tries a few spots; a spot must be
// inside the hall's floor 3 m off the walls, clear of every collider (.45 m), belt (.9 m), machine footprint (1 m), the
// stairs and their feet, the reject bucket, the other decor, HD_HOP m round the hopper's legs (its loading room), HD_PAL m
// round the pallet, the pallet jack's way in (its path before the decor, HD_JACK m) and the crew's walks from the side door
// / the loop to the pallet and hopper (HD_WALK m). Items that fit nowhere are skipped. Afterwards the jack's plan and the
// crew paths are worked out again; if one is gone or got more than HD_LONGER m longer, the big items are taken off one by
// one (last first) until they're back. Big items (wrapped pallet, pallet stack, bin) are solid colliders (flag `hd:1`);
// the small ones only leave a `walk:true, keep:1` marker so the wall rack stacks keep off them. The floor tape has none.
// Cheap: one merged mesh per material (about a dozen draw calls), materials / textures cached in HDC across builds.
// HDC.items: what got placed, [{k, x, z, yaw}] (tests / debugging).
const HD_HOP=1.6,HD_PAL=1.2,HD_JACK=1.9,HD_WALK=.85,HD_LONGER=2.5;
const HDC={mat:null,geos:[],items:[],note:'',why:[]}; // why: the spots turned down this build and why
function hdMats(){if(HDC.mat)return HDC.mat;
 const cv=(w,h,f)=>{const c=document.createElement('canvas');c.width=w;c.height=h;f(c.getContext('2d'),w,h);const t=new T.CanvasTexture(c);t.encoding=T.sRGBEncoding;t.anisotropy=4;return t};
 const S=(c,o)=>new T.MeshStandardMaterial(Object.assign({color:c,roughness:.7,metalness:.1},o||{}));
 // a cap box: kraft card, tape down the middle, a small white label
 const box=cv(128,128,(g,w,h)=>{g.fillStyle='#c4995f';g.fillRect(0,0,w,h);g.fillStyle='rgba(90,60,25,.18)';for(let k=0;k<40;k++)g.fillRect(Math.random()*w,0,1,h);
  g.fillStyle='#d9b97f';g.fillRect(56,0,16,h);g.fillStyle='#f2efe6';g.fillRect(14,78,36,24);g.fillStyle='#555';for(let k=0;k<3;k++)g.fillRect(18,83+k*6,26-k*6,2);
  g.strokeStyle='rgba(60,40,15,.5)';g.lineWidth=3;g.strokeRect(1,1,w-2,h-2)});
 const lab=(txt,bg,fg,w,h,fs)=>cv(w,h,(g)=>{g.fillStyle=bg;g.fillRect(0,0,w,h);g.fillStyle=fg;g.font=`bold ${fs}px Arial, sans-serif`;g.textAlign='center';g.textBaseline='middle';
  const L=txt.split('\n');L.forEach((s,i)=>g.fillText(s,w/2,h/2+(i-(L.length-1)/2)*fs*1.1))});
 const sheet=cv(128,176,(g,w,h)=>{g.fillStyle='#f4f4ef';g.fillRect(0,0,w,h);g.fillStyle='#222';g.font='bold 15px Arial, sans-serif';g.textAlign='center';g.fillText('HOPPER CHECK',w/2,20);
  g.strokeStyle='#8a8a8a';g.lineWidth=1;for(let k=0;k<9;k++){g.beginPath();g.moveTo(8,34+k*15);g.lineTo(w-8,34+k*15);g.stroke()}
  g.beginPath();g.moveTo(48,30);g.lineTo(48,h-8);g.moveTo(92,30);g.lineTo(92,h-8);g.stroke();
  g.strokeStyle='#2d4fa3';g.lineWidth=1.5;for(let k=0;k<5;k++){g.beginPath();g.moveTo(14,44+k*15);g.lineTo(26+Math.random()*14,40+k*15);g.stroke();g.beginPath();g.moveTo(100,44+k*15);g.lineTo(106,47+k*15);g.lineTo(116,38+k*15);g.stroke()}});
 const sten=cv(512,128,(g,w,h)=>{g.clearRect(0,0,w,h);g.fillStyle='#f2c230';g.font='bold 96px Arial, sans-serif';g.textAlign='center';g.textBaseline='middle';
  // stencil look: the letters with thin bridges cut out
  g.fillText('CAPS ONLY',w/2,h/2+4);g.globalCompositeOperation='destination-out';g.fillStyle='#000';for(let x=20;x<w;x+=34)g.fillRect(x,h/2-2,5,8);g.globalCompositeOperation='source-over'});
 const sign=lab('FIRE\nEXTINGUISHER','#c8231d','#ffffff',256,160,38);
 const card=lab('CARDBOARD\nONLY','#1d1d1d','#f2c230',256,128,40);
 const flat=(o)=>Object.assign(o,{polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
 HDC.mat={
  wood:S('#a98048',{roughness:.92}),wood2:S('#8f6a38',{roughness:.92}),woodOld:S('#7f7058',{roughness:.95}),
  box:S('#ffffff',{map:box,roughness:.85}),
  wrap:new T.MeshStandardMaterial({color:'#e8f0f4',transparent:true,opacity:.3,roughness:.18,metalness:0,depthWrite:false,side:T.DoubleSide}),
  wrapBand:new T.MeshStandardMaterial({color:'#f4f8fa',transparent:true,opacity:.55,roughness:.25,metalness:0,depthWrite:false,side:T.DoubleSide}),
  yel:S('#e2ad1c',{roughness:.55}),yelDk:S('#9a7412',{roughness:.7}),steel:S('#8b939b',{roughness:.45,metalness:.5}),dark:S('#25282c',{roughness:.75}),
  red:S('#b5231b',{roughness:.45}),jack:S('#a32b20',{roughness:.5,metalness:.2}),kraft:S('#b88d58',{roughness:.9}),paper:S('#f2efe6',{roughness:.9}),
  bristle:S('#3a3128',{roughness:1}),handle:S('#2f6fb8',{roughness:.5}),board:S('#6b4a2a',{roughness:.8}),
  sheet:S('#ffffff',{map:sheet,roughness:.9}),sign:S('#ffffff',{map:sign,roughness:.6}),card:S('#ffffff',{map:card,roughness:.6}),
  tape:flat(S('#f0bd1e',{roughness:.6})),sten:flat(new T.MeshStandardMaterial({map:sten,transparent:true,roughness:.7,metalness:0,depthWrite:false}))};
 return HDC.mat}
// one mesh per material from a group of meshes (world frame): few draw calls for a pile of small parts
function hdMerge(root,par){root.updateMatrixWorld(true);const by=new Map();
 root.traverse(o=>{if(!o.isMesh)return;if(!by.has(o.material))by.set(o.material,[]);by.get(o.material).push(o)});
 for(const [m,list] of by){const P=[],N=[],U=[];let sh=false;
  for(const o of list){const g=(o.geometry.index?o.geometry.toNonIndexed():o.geometry.clone());g.applyMatrix4(o.matrixWorld);
   P.push(...g.attributes.position.array);N.push(...g.attributes.normal.array);U.push(...(g.attributes.uv?g.attributes.uv.array:new Float32Array(g.attributes.position.count*2)));
   sh=sh||o.castShadow;g.dispose();o.geometry.dispose()}
  const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(P,3));g.setAttribute('normal',new T.Float32BufferAttribute(N,3));g.setAttribute('uv',new T.Float32BufferAttribute(U,2));
  g.computeBoundingSphere();const me=new T.Mesh(g,m);me.castShadow=sh&&!m.transparent;me.receiveShadow=!m.transparent;me.userData.shared=true;me.raycast=()=>{};
  if(m.transparent)me.renderOrder=2;par.add(me);HDC.geos.push(g)}}
// ---------- the models (local: +z = the item's front, origin on the floor in its middle) ----------
function hdBox(p,w,h,d,m,x,y,z,rx,ry,rz){const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);if(rx||ry||rz)o.rotation.set(rx||0,ry||0,rz||0);o.castShadow=true;p.add(o);return o}
function hdCyl(p,r,l,m,x,y,z,rx,rz,seg){const o=new T.Mesh(new T.CylinderGeometry(r,r,l,seg||10),m);o.position.set(x,y,z);o.rotation.set(rx||0,0,rz||0);o.castShadow=true;p.add(o);return o}
// a wooden pallet, 1.25 x 1.05 x .145 m, bottom at y
function hdPallet(p,y,m,m2,ry){const g=new T.Group();g.position.y=y;g.rotation.y=ry||0;p.add(g);
 for(let k=0;k<5;k++)hdBox(g,1.25,.025,.15,m,0,.132,-.45+k*.225);
 for(const z of[-.45,0,.45])hdBox(g,1.25,.095,.13,m2,0,.072,z);
 for(const z of[-.45,0,.45])hdBox(g,1.25,.022,.14,m,0,.011,z);return g}
const HD_MAKE={
 // stretch-wrapped pallet of cap boxes, 2 layers of 4 (1.25 x 1.05, 1.15 m high)
 wrap:{w:1.3,d:1.1,solid:1,f(p,M){hdPallet(p,0,M.wood,M.wood2);
  for(let L=0;L<2;L++)for(let k=0;k<4;k++)hdBox(p,.6,.49,.5,M.box,(k%2)*.62-.31,.145+.25+L*.5,Math.floor(k/2)*.52-.26);
  const sh=new T.Mesh(new T.CylinderGeometry(.92,.92,1.02,4,1,true).rotateY(Math.PI/4),M.wrap);sh.scale.set(1,1,1.08/1.3);sh.position.y=.13+.51;p.add(sh);
  for(const y of[.22,.62,1.02]){const b=new T.Mesh(new T.CylinderGeometry(.925,.925,.14,4,1,true).rotateY(Math.PI/4),M.wrapBand);b.scale.set(1,1,1.085/1.3);b.position.y=y;p.add(b)}
  hdBox(p,.21,.28,.004,M.sheet,.3,.82,.548)}}, // packing slip under the wrap
 // a stack of 6 empty pallets, the odd one turned and a bit off square, a grey one in the middle
 stack:{w:1.35,d:1.15,solid:1,f(p,M){const r=seeded(7);for(let k=0;k<6;k++)hdPallet(p,k*.148,k===2?M.woodOld:M.wood,k===2?M.woodOld:M.wood2,(r()-.5)*.06+(k===4?Math.PI:0)).position.x=(r()-.5)*.05}},
 // yellow cardboard bin on casters, flattened boxes sticking up out of it
 bin:{w:1.25,d:.95,solid:1,f(p,M){const W=1.15,D=.85,H=.95,t=.04;
  for(const [x,z,w,d] of[[0,D/2-t/2,W,t],[0,-D/2+t/2,W,t],[W/2-t/2,0,t,D],[-W/2+t/2,0,t,D]])hdBox(p,w,H-.12,d,M.yel,x,.12+(H-.12)/2,z);
  hdBox(p,W-.02,.03,D-.02,M.yelDk,0,.14,0);
  for(const [x,z,w,d] of[[0,D/2,W+.05,.06],[0,-D/2,W+.05,.06],[W/2,0,.06,D+.05],[-W/2,0,.06,D+.05]])hdBox(p,w,.05,d,M.yelDk,x,H+.02,z);
  for(const sx of[-1,1])for(const sz of[-1,1]){hdBox(p,.06,.08,.06,M.dark,sx*(W/2-.08),.1,sz*(D/2-.08));hdCyl(p,.05,.04,M.dark,sx*(W/2-.08),.05,sz*(D/2-.08),0,Math.PI/2)}
  const r=seeded(3);for(let k=0;k<5;k++)hdBox(p,.95-r()*.25,.012,.62+r()*.15,M.kraft,(r()-.5)*.2,.55+k*.09,(k-2)*.12,1.25+(r()-.5)*.3,(r()-.5)*.25,0);
  const lb=new T.Mesh(new T.PlaneGeometry(.62,.31),M.card);lb.position.set(0,.6,D/2+.022);p.add(lb);
  // broom and dustpan leaning on the bin's right end
  const bp=new T.Group();bp.position.set(W/2+.07,0,.12);p.add(bp);
  const br=new T.Group();br.rotation.z=-.22;bp.add(br);hdCyl(br,.015,1.35,M.handle,.0,.75,0,0,0,8);hdBox(br,.08,.06,.42,M.board,0,.07,0);hdBox(br,.06,.08,.4,M.bristle,0,.0,0);br.position.x=.18;
  const dp=new T.Group();dp.position.set(.16,0,-.22);dp.rotation.z=-.5;bp.add(dp);hdBox(dp,.02,.3,.3,M.dark,0,.16,0);hdBox(dp,.12,.02,.3,M.dark,.05,.02,0,0,0,.5);hdCyl(dp,.012,.2,M.dark,-.01,.38,0,0,0,6)}},
 // rolling step stand: 4 steps up to a .95 m platform, handrails, casters; its top end (+z) toward the hopper
 steps:{w:.75,d:1.25,solid:0,f(p,M){const N=4,H=.95;
  for(const sx of[-1,1]){const x=sx*.33;hdBox(p,.05,.05,1.42,M.steel,x,H/2,-.025,-Math.atan2(H,1.05));hdBox(p,.05,H,.05,M.steel,x,H/2,.5);
   hdBox(p,.04,.9,.04,M.steel,x,H+.45,.5);hdBox(p,.04,.04,.75,M.steel,x,H+.9,.12,0);hdBox(p,.04,.95,.04,M.steel,x,H+.38,-.2,-.55);
   for(const z of[-.6,.5])hdCyl(p,.045,.04,M.dark,x,.045,z,0,Math.PI/2)}
  for(let k=0;k<N;k++){const y=(k+1)/N*H,z=-.55+(k+1)/N*1.05*.85;hdBox(p,.66,.03,k===N-1?.42:.22,k===N-1?M.yel:M.steel,0,y,k===N-1?.32:z)}
  hdBox(p,.66,.04,.04,M.steel,0,H+.9,.5)}},
 // yellow post: fire extinguisher and red sign on its front, inspection clipboard on its left side
 post:{w:.5,d:.5,solid:0,f(p,M){hdBox(p,.3,.02,.3,M.dark,0,.01,0);hdCyl(p,.045,1.95,M.yel,0,.98,0,0,0,10);hdCyl(p,.05,.05,M.dark,0,1.97,0,0,0,10);
  const sg=new T.Mesh(new T.PlaneGeometry(.4,.25),M.sign);sg.position.set(0,1.72,.05);p.add(sg);
  hdBox(p,.1,.08,.06,M.dark,0,1.15,.06);hdCyl(p,.085,.46,M.red,0,.88,.15,0,0,12);hdCyl(p,.04,.08,M.dark,0,1.15,.15,0,0,8);hdBox(p,.03,.12,.04,M.dark,.04,1.22,.15);
  hdCyl(p,.012,.32,M.dark,.08,.98,.15,0,-.12,6);
  hdBox(p,.025,.34,.24,M.board,-.06,1.35,0);const sh=new T.Mesh(new T.PlaneGeometry(.2,.28),M.sheet);sh.position.set(-.075,1.34,0);sh.rotation.y=-Math.PI/2;p.add(sh);hdBox(p,.03,.03,.09,M.steel,-.078,1.5,0)}},
 // manual hand pallet jack, parked: forks along z, pump and handle at -z, handle up
 hjack:{w:.6,d:1.6,solid:0,f(p,M){for(const sx of[-1,1]){hdBox(p,.16,.06,1.15,M.jack,sx*.27,.055,.15);hdCyl(p,.035,.08,M.dark,sx*.27,.035,.62,0,Math.PI/2)}
  hdBox(p,.7,.14,.14,M.jack,0,.1,-.5);hdBox(p,.2,.32,.2,M.jack,0,.3,-.55);hdCyl(p,.05,.06,M.steel,0,.5,-.55,0,0,10);
  for(const sx of[-1,1])hdCyl(p,.08,.05,M.dark,sx*.12,.08,-.62,0,Math.PI/2);
  const hd=new T.Group();hd.position.set(0,.5,-.58);hd.rotation.x=-.12;p.add(hd);
  for(const sx of[-1,1])hdBox(hd,.035,.95,.035,M.jack,sx*.09,.48,0);hdBox(hd,.24,.04,.04,M.jack,0,.95,0);hdBox(hd,.2,.03,.03,M.dark,0,.82,-.02)}}};
// ---------- placing ----------
function buildHopDecor(){
 for(const g of HDC.geos)g.dispose();HDC.geos=[];HDC.items=[];HDC.note='';HDC.why=[];
 const hop=props.find(q=>q.kind==='hopper'),pal=props.find(q=>q.kind==='caps');if(!hop||!pal||IX.fill===undefined||!stObj[IX.fill])return;
 const M=hdMats(),fn=inN(IX.fill),u0=[-fn[0],-fn[1]],dv=[pal.x-hop.x,pal.z-hop.z],dl=Math.hypot(...dv)||1;
 // t: toward the pallet (or along the filler's belt if the pallet is outward); s: square to it, away from the filler
 let t=Math.abs((dv[0]*u0[0]+dv[1]*u0[1])/dl)<.7?[dv[0]/dl,dv[1]/dl]:beltDir(IX.fill);
 let s=[-t[1],t[0]];if(s[0]*u0[0]+s[1]*u0[1]<0)s=[-s[0],-s[1]];
 const W=(a,b)=>[hop.x+s[0]*a+t[0]*b,hop.z+s[1]*a+t[1]*b],tp=dv[0]*t[0]+dv[1]*t[1],sp=dv[0]*s[0]+dv[1]*s[1]; // the pallet at (sp,tp)
 const yawOf=(dir)=>Math.atan2(dir[0],dir[1]); // a group's yaw that points its +z along dir
 const box=(x,z,yaw,w,d,m)=>{const c=Math.abs(Math.cos(yaw)),n=Math.abs(Math.sin(yaw)),hx=(w*c+d*n)/2+m,hz=(w*n+d*c)/2+m;return{minx:x-hx,maxx:x+hx,minz:z-hz,maxz:z+hz}};
 const hit=(a,b)=>a.minx<b.maxx&&a.maxx>b.minx&&a.minz<b.maxz&&a.maxz>b.minz;
 const gap=(a,b)=>Math.hypot(Math.max(0,b.minx-a.maxx,a.minx-b.maxx),Math.max(0,b.minz-a.maxz,a.minz-b.maxz));
 const segGap=(b,p,q)=>{const L=Math.hypot(q[0]-p[0],q[1]-p[1]),n=Math.max(1,Math.ceil(L/.25));let g=1e9;for(let k=0;k<=n;k++){const f=k/n,x=p[0]+(q[0]-p[0])*f,z=p[1]+(q[1]-p[1])*f;
  g=Math.min(g,Math.hypot(Math.max(0,b.minx-x,x-b.maxx),Math.max(0,b.minz-z,z-b.maxz)))}return g};
 // ways that must stay open (before the decor): the pallet jack's, and the crew's walks to the pallet and hopper
 const paths=()=>{NAV.key=null;if(typeof JG!=='undefined')JG.key=null;const o={jack:null,walk:[]};
  try{const j=typeof jackPlan==='function'?jackPlan():null;if(j)o.jack={pts:[...j.inn,j.Pp],len:pathLen(j.inn)}}catch(e){}
  // where the crew really stand: the pallet side nearest where they come from (the side door, the loop's middle), then
  // the hopper side nearest that (crew.js capsJob / palSpot)
  const sd=HALL.side,c=loopCentre(),from=[sd?sd.P2(.45,3.4):null,[wx(c[0]),wz(c[1])]].filter(Boolean);
  const add=(a,g)=>{const p=crossPath(a[0],a[1],g[0],g[1]);o.walk.push(p?{pts:p,len:pathLen(p)}:null)};
  for(const f of from){const ps=palSpot(pal,{x:f[0],z:f[1]}),hs=palSpot(hop,{x:ps[0],z:ps[1]},1.9),h2=palSpot(hop,{x:f[0],z:f[1]},1.9);add(f,ps);add(ps,hs);add(f,h2)}
  NAV.key=null;if(typeof JG!=='undefined')JG.key=null;return o};
 const before=paths();HDC.ways=before;
 const sol=colliders.filter(c=>!c.walk||c.keep),hopC=colliders.find(c=>c.pal===false&&Math.abs((c.minx+c.maxx)/2-hop.x)<.01&&Math.abs((c.minz+c.maxz)/2-hop.z)<.01),stb=stObj.map(o=>({minx:o.cx-o.hw,maxx:o.cx+o.hw,minz:o.cz-o.hd,maxz:o.cz+o.hd}));
 const stz=(typeof stairsAll!=='undefined'?stairsAll:[]).map(st=>({minx:st.x-3.2,maxx:st.x+3.2,minz:st.z-3.2,maxz:st.z+3.2}));
 const hopK={minx:hop.x-.75-HD_HOP,maxx:hop.x+.75+HD_HOP,minz:hop.z-.75-HD_HOP,maxz:hop.z+.75+HD_HOP},hopB=box(hop.x,hop.z,0,2.4,2.4,0);
 const palK={minx:pal.x-.63-HD_PAL,maxx:pal.x+.63+HD_PAL,minz:pal.z-.63-HD_PAL,maxz:pal.z+.63+HD_PAL};
 // the strip between them, and their own floor (the tape zone): nothing standing there
 const mid={minx:Math.min(hop.x,pal.x)-1.4,maxx:Math.max(hop.x,pal.x)+1.4,minz:Math.min(hop.z,pal.z)-1.4,maxz:Math.max(hop.z,pal.z)+1.4};
 const b=HALL.pb,placed=[];
 const fits=(k,x,z,yaw,hopOK)=>{const r=fitWhy(k,x,z,yaw,hopOK);if(typeof r==='string'){HDC.why.push(k+' '+x.toFixed(1)+','+z.toFixed(1)+': '+r);return false}return r};
 const fitWhy=(k,x,z,yaw,hopOK)=>{const I=HD_MAKE[k],B=box(x,z,yaw,I.w,I.d,0);
  if(B.minx<b.x0+3||B.maxx>b.x1-3||B.minz<b.z0+3||B.maxz>b.z1-3)return 'wall';
  if(hopOK){if(gap(B,hopB)<.05)return 'hopper'}else if(hit(B,hopK)||hit(B,mid))return 'hopper zone';
  if(hit(B,palK))return 'pallet zone';
  for(const c of sol)if(!(hopOK&&c===hopC)&&gap(B,c)<.45)return 'collider';
  for(const c of conveyors)if(gap(B,c)<.9)return 'belt';
  for(const c of stb)if(gap(B,c)<1)return 'machine';
  for(const c of stz)if(hit(B,c))return 'stairs';
  if(rbinAt&&gap(B,{minx:rbinAt.x-1.5,maxx:rbinAt.x+1.5,minz:rbinAt.z-1.5,maxz:rbinAt.z+1.5})<.01)return 'reject bucket';
  if(capFeed&&gap(B,{minx:capFeed.ax-.2,maxx:capFeed.ax+.2,minz:capFeed.az-.2,maxz:capFeed.az+.2})<.6)return 'cap riser'; // the conveyor's riser
  for(const q of placed)if(gap(B,q.B)<.3)return 'decor';
  if(before.jack){const pts=before.jack.pts;for(let i=1;i<pts.length;i++)if(segGap(B,pts[i-1],pts[i])<(I.solid?HD_JACK:1.3))return 'jack path'}
  for(const w of before.walk){if(!w)continue;const pts=w.pts;for(let i=1;i<pts.length;i++)if(segGap(B,pts[i-1],pts[i])<HD_WALK)return 'walk path'}
  return B};
 const why=HDC.dbg?[]:null;const fits0=fits;const fitsD=(k,x,z,yaw,h)=>{const r=fits0(k,x,z,yaw,h);return r};
 // the spots each item tries, (s, t) from the hopper; the pallet is at (sp, tp). The yaw turns its +z: 'in' = facing the
 // hopper / pallet pair, 'hop' = toward the hopper, 'along' = along t
 const pT=tp,OUT=Math.max(0,sp);
 const plan=[
  ['wrap',[[OUT+3.65,pT],[OUT+3.65,pT+1.35],[OUT+5.1,pT],[OUT+3.65,pT-1.4],[OUT+5.1,pT+1.4]],'in'],
  ['stack',[[OUT+3.7,pT+1.75],[OUT+3.7,pT+3.1],[OUT+5.2,pT+1.5],[OUT+5.2,pT],[OUT+3.7,pT-1.6],[OUT+3.7,-1.6]],'in'],
  ['bin',[[3.6,0],[3.6,-.6],[3.6,1.2],[5.1,0],[3.6,-1.8],[5.1,1.4]],'in'],
  ['post',[[3.4,pT/2],[3.4,pT/2+.5],[3.4,pT/2-.5],[3.4,-1.3]],'in'],
  ['hjack',[[OUT+5.25,pT],[OUT+5.3,pT+1.5],[OUT+5.3,pT-1.4],[OUT+6.6,pT]],'along'],
  ['steps',[[3.75,-1.55],[5.2,-1.4],[5.2,0],[3.75,-2.2]],'in']];
 const yawFor=(mode,x,z)=>mode==='hop'?Math.atan2(hop.x-x,hop.z-z):mode==='along'?yawOf([-t[0],-t[1]]):yawOf([-s[0],-s[1]]);
 for(const [k,spots,mode] of plan)for(const [a,c] of spots){const [x,z]=W(a,c),yaw=yawFor(mode,x,z),B=fits(k,x,z,yaw,k==='steps');
  if(B){placed.push({k,x,z,yaw,B,solid:HD_MAKE[k].solid});break}}
 // colliders, then check the ways are still open; take big items off (last first) until they are
 const addCol=()=>{for(const q of placed){const I=HD_MAKE[q.k],c=box(q.x,q.z,q.yaw,I.w,I.d,0);c.hd=1;if(I.solid)colliders.push(c);else{c.walk=true;c.keep=1;colliders.push(c)}q.col=c}};
 const dropCol=()=>{colliders=colliders.filter(c=>!c.hd)};
 const worse=(a,b)=>!b||(a&&b.len>a.len+HD_LONGER);
 for(;;){addCol();if(!placed.some(q=>q.solid))break;const af=paths();
  const bad=(before.jack&&worse(before.jack,af.jack))||before.walk.some((w,i)=>w&&worse(w,af.walk[i]));
  if(!bad)break;dropCol();const k=placed.map(q=>q.solid).lastIndexOf(1);HDC.note+=`dropped ${placed[k].k}; `;placed.splice(k,1)}
 NAV.key=null;if(typeof JG!=='undefined')JG.key=null;
 // the models
 const tmp=new T.Group();
 for(const q of placed){const g=new T.Group();g.position.set(q.x,0,q.z);g.rotation.y=q.yaw;HD_MAKE[q.k].f(g,M);tmp.add(g);HDC.items.push({k:q.k,x:+q.x.toFixed(2),z:+q.z.toFixed(2),yaw:+q.yaw.toFixed(2)})}
 // floor tape: a yellow box round the hopper and pallet (segments that would run onto a belt or a machine are left out),
 // L corner marks at the pallet's spot, and CAPS ONLY stencilled on the outer side between them
 const tape=(a,c,a2,c2)=>{const [x1,z1]=W(a,c),[x2,z2]=W(a2,c2),L=Math.hypot(x2-x1,z2-z1);if(L<.05)return;
  const B={minx:Math.min(x1,x2)-.05,maxx:Math.max(x1,x2)+.05,minz:Math.min(z1,z2)-.05,maxz:Math.max(z1,z2)+.05};
  if(conveyors.some(q=>gap(B,q)<.15)||stb.some(q=>gap(B,q)<.15)||(typeof stairsAll!=='undefined'&&colliders.some(q=>q.stairs&&hit(B,q))))return;
  const m=new T.Mesh(new T.PlaneGeometry(L+.08,.08),M.tape);m.rotation.set(-Math.PI/2,0,-Math.atan2(z2-z1,x2-x1));m.position.set((x1+x2)/2,.007,(z1+z2)/2);tmp.add(m)};
 {const a0=Math.min(0,sp)-1.6,a1=Math.max(0,sp)+1.6,c0=Math.min(0,tp)-1.6,c1=Math.max(0,tp)+1.35;
  tape(a0,c0,a1,c0);tape(a1,c0,a1,c1);tape(a1,c1,a0,c1);tape(a0,c1,a0,c0);
  const L=.3,cs=.78,ct=.68;for(const i of[-1,1])for(const j of[-1,1]){const A=sp+i*cs,C=tp+j*ct;tape(A,C,A-i*L,C);tape(A,C,A,C-j*L)}
  const [x,z]=W(Math.max(0,sp)+1.15,tp/2),st=new T.Mesh(new T.PlaneGeometry(1.5,.38),M.sten);st.rotation.set(-Math.PI/2,0,-Math.atan2(-s[0],s[1])); // reads from the outside: letters' tops toward the hopper
  st.position.set(x,.008,z);
  if(!conveyors.some(q=>gap(box(x,z,0,1.5,1.5,0),q)<.1))tmp.add(st)}
 world.add(tmp);hdMerge(tmp,world);world.remove(tmp);
 for(const q of placed){const I=HD_MAKE[q.k];aoDecal(world,I.w*.9,I.d*.9,q.x,q.z).rotation.y=q.yaw}
}
{const _bp=buildPlant;buildPlant=function(){_bp.apply(this,arguments);try{buildHopDecor()}catch(e){console.warn('hopdecor:',e)}}}
