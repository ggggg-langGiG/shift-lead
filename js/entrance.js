// ---------- dressing round the front entrance (opening scene) ----------
// Generic props so the entrance isn't bare: wall lights either side of the door, a door mat, a bench, a trash can and
// an ash stand, yellow bollards at the foot of the steps, two planters, a safety sign and a notice board, a bike rack.
// All built round HALL.front's door coords: P2(a,b) = a metres along the wall, b metres in (negative = outside).
// Landing: a -2.1..2.1, b -.3..-2.6 at floor height (y 0); steps down to the yard (y -YD) at b -2.6..-3.5; the lead's
// walk runs straight in along a ~ 0, so every prop keeps |a| >= 1.05 on the landing and |a| >= 1.9 below it.
// Materials are made once (ENT) like the front door's (FRM).

const ENT={};
function entMats(){if(ENT.metal)return ENT;
 const sharp=t=>{t.anisotropy=ANISO;t.needsUpdate=true;return t};
 ENT.metal=mat('#3a3f45',{metalness:.65,roughness:.4});
 ENT.black=mat('#1c1e21',{metalness:.3,roughness:.55});
 ENT.wood=mat('#8a5a34',{roughness:.7});
 ENT.yel=mat('#e3b326',{roughness:.5,metalness:.2});
 ENT.band=mat('#1a1a1a',{roughness:.6});
 ENT.planter=mat('#6d6f6b',{roughness:.9});
 ENT.soil=mat('#3b2a1e',{roughness:1});
 ENT.leaf=mat('#2f6b34',{roughness:.85});
 ENT.leaf2=mat('#3e8040',{roughness:.85});
 ENT.lampFace=new T.MeshBasicMaterial({color:'#ffe2b0',toneMapped:false});
 ENT.mat=mat('#ffffff',{roughness:1,map:sharp(canvasTex(256,192,(g,w,h)=>{g.fillStyle='#24272b';g.fillRect(0,0,w,h);
   g.fillStyle='#30343a';for(let x=10;x<w-10;x+=8)g.fillRect(x,10,4,h-20);g.strokeStyle='#15171a';g.lineWidth=8;g.strokeRect(4,4,w-8,h-8)}))});
 ENT.sign=new T.MeshBasicMaterial({toneMapped:false,map:sharp(canvasTex(512,640,(g,w,h)=>{g.fillStyle='#f4f4ef';g.fillRect(0,0,w,h);
   g.fillStyle='#1d5fa8';g.fillRect(0,0,w,150);g.fillStyle='#fff';g.font='bold 74px Barlow, sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('Notice',w/2,78);
   // a hard hat pictogram in a blue circle
   g.fillStyle='#1d5fa8';g.beginPath();g.arc(w/2,300,110,0,7);g.fill();g.fillStyle='#fff';g.beginPath();g.arc(w/2,320,70,Math.PI,0);g.fill();g.fillRect(w/2-95,318,190,20);g.fillRect(w/2-8,250,16,70);
   g.fillStyle='#1a1a1a';g.font='bold 52px Barlow, sans-serif';g.fillText('Hard Hat Area',w/2,470);g.font='bold 40px Barlow, sans-serif';g.fillText('Safety Glasses',w/2,535);g.fillText('Required',w/2,585);
   g.strokeStyle='#1a1a1a';g.lineWidth=10;g.strokeRect(5,5,w-10,h-10)}))});
 ENT.board=new T.MeshStandardMaterial({roughness:.9,map:sharp(canvasTex(512,384,(g,w,h)=>{g.fillStyle='#b98a55';g.fillRect(0,0,w,h);
   for(let k=0;k<900;k++){g.fillStyle=k%2?'#a87a48':'#c89a64';g.fillRect((k*97)%w,(k*53)%h,3,3)}
   const pages=[[30,40,150,190,'#f7f5ee'],[200,30,130,170,'#fff8c8'],[350,55,135,180,'#f7f5ee'],[50,250,170,110,'#d9eefc'],[260,230,200,120,'#f7f5ee']];
   for(const [x,y,pw,ph,c]of pages){g.fillStyle='rgba(0,0,0,.25)';g.fillRect(x+4,y+4,pw,ph);g.fillStyle=c;g.fillRect(x,y,pw,ph);g.fillStyle='#8a8a8a';for(let l=y+24;l<y+ph-12;l+=16)g.fillRect(x+12,l,pw-24-(l*7)%30,5);g.fillStyle='#c0392b';g.beginPath();g.arc(x+pw/2,y+8,6,0,7);g.fill()}
   g.strokeStyle='#5a3d22';g.lineWidth=18;g.strokeRect(0,0,w,h)}))});
 return ENT}

function entranceDecor(fr,group){if(!fr)return;const E=entMats(),YG=-YD-.025,out=fr.faceOut;
 // a group at P2(a,b), height y, turned so its local +z points out from the wall and local x runs along it
 const G=(a,b,y)=>{const g=new T.Group(),[x,z]=fr.P2(a,b);g.position.set(x,y,z);g.rotation.y=out;group.add(g);return g};
 const box=(g,w,h,d,m,x,y,z)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=o.receiveShadow=true;g.add(o);return o};
 const cyl=(g,r0,r1,h,m,x,y,z,seg)=>{const o=new T.Mesh(new T.CylinderGeometry(r0,r1,h,seg||16),m);o.position.set(x,y,z);o.castShadow=o.receiveShadow=true;g.add(o);return o};
 const WALL=-.3; // the wall's outside face

 // wall lights either side of the door, lit (it's still dark at clock-in)
 for(const s of[-1,1]){const g=G(s*1.2,WALL,2.15);
  box(g,.2,.32,.12,E.black,0,0,.06);box(g,.16,.24,.02,E.lampFace,0,-.01,.125);
  const gl=glowSprite('#ffd9a0',.75);gl.visible=true;gl.position.set(0,0,.3);g.add(gl)}

 // door mat just outside the door (the door swings in, so it never sweeps it)
 {const g=G(0,-.85,0),m=new T.Mesh(new T.PlaneGeometry(1.25,.85),E.mat);m.rotation.x=-Math.PI/2;m.position.y=.006;m.receiveShadow=true;g.add(m)}

 // bench against the wall on the hinge side of the landing
 {const g=G(-1.6,WALL-.32,0);
  for(const x of[-.5,.5]){box(g,.06,.42,.4,E.metal,x,.21,0);box(g,.06,.5,.05,E.metal,x,.68,-.18)}
  for(let k=0;k<3;k++)box(g,1.15,.04,.11,E.wood,0,.44,-.13+k*.13);
  for(let k=0;k<2;k++)box(g,1.15,.09,.035,E.wood,0,.62+k*.14,-.2)}

 // trash can and an ash stand on the other side
 {const g=G(1.72,WALL-.3,0);cyl(g,.24,.21,.78,E.black,0,.39,0);cyl(g,.26,.26,.05,E.metal,0,.8,0);cyl(g,.12,.12,.06,E.band,0,.84,0)}
 {const g=G(1.15,WALL-.28,0);cyl(g,.15,.18,.06,E.metal,0,.03,0);cyl(g,.035,.035,.82,E.metal,0,.44,0);cyl(g,.13,.1,.12,E.metal,0,.9,0);cyl(g,.11,.11,.01,E.band,0,.965,0)}

 // yellow bollards at the foot of the steps, clear of the walk line
 for(const s of[-1,1]){const g=G(s*1.95,-3.95,YG);cyl(g,.1,.1,.95,E.yel,0,.475,0);cyl(g,.1,.06,.08,E.yel,0,.99,0);
  for(const y of[.62,.78])cyl(g,.103,.103,.05,E.band,0,y,0)}

 // planters on the yard either side of the landing
 for(const s of[-1,1]){const g=G(s*2.75,-1.25,YG);box(g,.85,.62,.85,E.planter,0,.31,0);box(g,.75,.04,.75,E.soil,0,.6,0);
  const ball=(r,m,x,y,z)=>{const o=new T.Mesh(new T.IcosahedronGeometry(r,1),m);o.position.set(x,y,z);o.castShadow=true;g.add(o)};
  ball(.32,E.leaf,0,.88,0);ball(.24,E.leaf2,.18,1.08,.1);ball(.22,E.leaf2,-.16,1.02,-.12);ball(.18,E.leaf,.05,1.25,-.05)}

 // safety sign on the wall over the left planter, notice board over the right one
 {const g=G(-2.75,WALL,0);const p=new T.Mesh(new T.PlaneGeometry(.72,.9),E.sign);p.position.set(0,1.6,.012);g.add(p);box(g,.76,.94,.015,E.metal,0,1.6,.004)}
 {const g=G(2.75,WALL,0);box(g,1.05,.8,.04,E.black,0,1.6,.02);const p=new T.Mesh(new T.PlaneGeometry(1,.75),E.board);p.position.set(0,1.6,.042);g.add(p)}

 // a bike rack out past the right planter
 {const g=G(4.3,-1.4,YG);box(g,1.6,.03,.06,E.metal,0,.015,0);
  for(let k=0;k<4;k++){const t=new T.Mesh(new T.TorusGeometry(.32,.022,6,18,Math.PI),E.metal);t.position.set(-.6+k*.4,.02,0);t.rotation.y=Math.PI/2;t.castShadow=true;g.add(t)}}

 // the hanging direction sign just inside the door (built once the whole hall is up: HALL.side and WH are set later)
 queueMicrotask(()=>wayfindSign(fr,group));
}

// ---------- hanging direction sign inside the front entrance (Justin, Dec 20 2026) ----------
// "a hanging sign that points ... towards the warehouse or like operation". One double-sided sign hung from the roof
// on two rods, WAY_B metres in from the front wall, bottom at WAY_Y (clears the 2.25 m worker; the opening scene's
// cameras look at the door / time clock, both below and behind it). Each line's arrow is worked out from the build's
// geometry (8 directions, relative to the reader facing that side): Warehouse -> the walk-through doorway (WH_WALK),
// Production Floor -> the middle of the machines, Smoking Area -> the side door (HALL.side); the back face (people
// walking out) adds Exit -> the front door. Canvases are cached by their arrow set (ENT.way); the meshes are marked
// shared so a world rebuild doesn't dispose them.
const WAYSIGN={};
const WAY_A=.6,WAY_B=5.5,WAY_Y=3.2,WAY_W=2.6,WAY_RH=.4;
function wayTargets(fr){const T2=[],w=(n,p)=>{if(p)T2.push([n,p[0],p[1]])};
 if(typeof WH!=='undefined'&&WH&&WH.P)w('Warehouse',WH.P(0,WH_WALK.d));
 if(typeof pos!=='undefined'&&pos.length){let sx=0,sz=0;for(const p of pos){sx+=wx(p[0]);sz+=wz(p[1])}w('Production Floor',[sx/pos.length,sz/pos.length])}
 if(HALL.side)w('Smoking Area',[HALL.side.x,HALL.side.z]);
 return T2}
// a face's lines: [text, arrow step 0..7 (0 ahead, 2 right, 4 behind, 6 left)] for a reader at (x,z) looking along f
function wayLines(T2,x,z,f){const r=[-f[1],f[0]];
 return T2.map(([n,tx,tz])=>{const dx=tx-x,dz=tz-z,a=Math.atan2(dx*r[0]+dz*r[1],dx*f[0]+dz*f[1]);return [n,((Math.round(a/(Math.PI/4))%8)+8)%8,a]})}
function wayMat(L,N){ENT.way=ENT.way||{};const key=N+':'+L.map(l=>l[0]+l[1]).join('|');if(ENT.way[key])return ENT.way[key];
 const H=128*N+48,top=64*(N-L.length);
 const tex=canvasTex(1024,H,(g,w,h)=>{g.fillStyle='#0f4a2f';g.fillRect(0,0,w,h);g.strokeStyle='#f2f4f0';g.lineWidth=10;g.strokeRect(12,12,w-24,h-24);
  g.fillStyle='#ffffff';g.strokeStyle='#ffffff';g.textBaseline='middle';g.font='bold 76px Barlow, sans-serif';
  L.forEach(([n,s],k)=>{const cy=top+24+64+k*128,right=s>=1&&s<=3,ax=right?w-110:110;
   if(k)g.fillRect(40,cy-64,w-80,3);
   // the arrow: points up for ahead, turned clockwise by 45 degrees a step
   g.save();g.translate(ax,cy);g.rotate(s*Math.PI/4);g.beginPath();g.moveTo(0,-46);g.lineTo(40,-4);g.lineTo(14,-4);g.lineTo(14,44);g.lineTo(-14,44);g.lineTo(-14,-4);g.lineTo(-40,-4);g.closePath();g.fill();g.restore();
   g.textAlign=right?'right':'left';g.fillText(n,right?w-190:190,cy+3)})});
 tex.anisotropy=ANISO;
 return ENT.way[key]={m:new T.MeshBasicMaterial({map:tex,color:'#d8ddd8',toneMapped:false}),h:H/1024*WAY_W}}
function wayfindSign(fr,group){if(!fr||!group)return;const T2=wayTargets(fr);if(!T2.length)return;
 const [x0,z0]=fr.P2(0,0),[x1,z1]=fr.P2(0,1),n=[x1-x0,z1-z0],[sx,sz]=fr.P2(WAY_A,WAY_B);
 const front=wayLines(T2,sx,sz,n),back=wayLines(T2.concat([['Exit',x0,z0]]),sx,sz,[-n[0],-n[1]]);
 const N=Math.max(front.length,back.length),mF=wayMat(front,N),mB=wayMat(back,N),ph=mF.h,yb=WAY_Y,g=new T.Group();
 g.position.set(sx,0,sz);g.rotation.y=Math.atan2(-n[0],-n[1]);group.add(g); // local +z faces the door (the way in)
 const sh=o=>{o.userData.shared=1;return o}; // cached materials: world disposal skips these meshes
 const frame=new T.Mesh(new T.BoxGeometry(WAY_W+.08,ph+.08,.05),ENT.metal||entMats().metal);frame.position.y=yb+ph/2;frame.castShadow=true;g.add(frame);
 for(const [m,s]of[[mF,1],[mB,-1]]){const p=sh(new T.Mesh(new T.PlaneGeometry(WAY_W,m.h),m.m));p.position.set(0,yb+ph/2,s*.031);if(s<0)p.rotation.y=Math.PI;g.add(p)}
 for(const s of[-1,1]){const L=HH-.35-(yb+ph+.04),r=new T.Mesh(new T.CylinderGeometry(.012,.012,L,6),ENT.metal);r.position.set(s*(WAY_W/2-.15),yb+ph+.04+L/2,0);g.add(r);
  const c=new T.Mesh(new T.BoxGeometry(.06,.05,.09),ENT.metal);c.position.set(s*(WAY_W/2-.15),yb+ph+.065,0);g.add(c)}
 Object.assign(WAYSIGN,{x:sx,z:sz,y:yb,h:ph,front,back,T:T2})}

// ---------- the smoke spot outside the side door (smoke breaks, crew.js) ----------
// Justin (Dec 19 2026): "more detail out by the smoke area", "a bench and maybe a smoke hut". Built round HALL.side's
// door coords: sd.P2(a,b) = a metres along the wall, b metres out (negative = outside). The stoop is a -2.1..2.9,
// b -.3..-3.2 at floor height (y 0), steps down to the yard (y -YD) at a 2.9..4.1, rail along a -2.1 and the outer edge.
// Kept clear: the door's swing and the lead's walk round it (a -1 .. 1.2), the lean spot (a 1.85 at the wall) and the
// spot he turns at (b -1.05), the steps and the crew's walk up them (a 2.9+), and the camera while he leans (it sits
// out in front of him, up to 30 degrees either side, so everything big goes on the -a side, past the stoop's rail).
// Nothing here is solid (no colliders: nobody walks out there except along those paths).
const SMA={};
function smkMats(){if(SMA.steel)return SMA;
 const sharp=t=>{t.anisotropy=ANISO;t.needsUpdate=true;return t};
 SMA.steel=mat('#a4a9ac',{metalness:.7,roughness:.35});
 SMA.frame=mat('#2f4a3c',{metalness:.45,roughness:.55}); // shelter frame: dark green powder coat
 SMA.black=mat('#1c1e21',{metalness:.3,roughness:.55});
 SMA.pad=mat('#8d8f8b',{roughness:.95});
 SMA.wood=mat('#857560',{roughness:.9}); // weathered bench slats
 SMA.roof=new T.MeshStandardMaterial({color:'#d4e0d8',roughness:.35,metalness:0,transparent:true,opacity:.55,side:T.DoubleSide,depthWrite:false});
 SMA.panel=new T.MeshStandardMaterial({color:'#c4d6dc',roughness:.12,metalness:0,transparent:true,opacity:.22,side:T.DoubleSide,depthWrite:false});
 SMA.ebox=mat('#9a9e9b',{metalness:.45,roughness:.55});
 SMA.yel=mat('#e3b326',{roughness:.5});
 SMA.can=mat('#6e4a30',{metalness:.5,roughness:.75}); // rusty coffee can
 SMA.canBand=mat('#8f3a2e',{roughness:.8});
 SMA.ash=mat('#4a4846',{roughness:1});
 SMA.bucket=mat('#d0651f',{roughness:.6});
 SMA.ac=mat('#c6c8c3',{metalness:.3,roughness:.6});
 SMA.butt=mat('#ebe5d6',{roughness:.9});SMA.filt=mat('#c08f58',{roughness:.9});
 SMA.weed=mat('#4f7a35',{roughness:.9,side:T.DoubleSide});SMA.weed2=mat('#6b8a3a',{roughness:.9,side:T.DoubleSide});
 SMA.crate=mat('#ffffff',{roughness:.7,map:sharp(canvasTex(128,128,(g,w,h)=>{g.fillStyle='#2b57a3';g.fillRect(0,0,w,h);g.fillStyle='#14284a';
   for(let y=14;y<h-10;y+=26)for(let x=12;x<w-10;x+=22)g.fillRect(x,y,14,18)}))});
 SMA.acSide=mat('#ffffff',{metalness:.3,roughness:.6,map:sharp(canvasTex(128,128,(g,w,h)=>{g.fillStyle='#c6c8c3';g.fillRect(0,0,w,h);g.fillStyle='#55585a';
   for(let y=10;y<h-8;y+=6)g.fillRect(8,y,w-16,3)}))});
 // a faded old sign: sun-bleached red band, a cigarette pictogram, rust streaks
 SMA.sign=new T.MeshStandardMaterial({roughness:.85,map:sharp(canvasTex(384,480,(g,w,h)=>{g.fillStyle='#e6e0d0';g.fillRect(0,0,w,h);
   g.fillStyle='#b8645a';g.fillRect(0,0,w,120);g.fillStyle='#f3ece0';g.font='bold 50px Barlow, sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('Designated',w/2,62);
   g.fillStyle='#3f3d3a';g.fillRect(70,250,200,30);g.fillStyle='#c49a6a';g.fillRect(270,250,46,30);g.fillStyle='#c9684a';g.fillRect(60,250,10,30); // the cigarette
   g.strokeStyle='#6d6b67';g.lineWidth=7;g.beginPath();g.moveTo(80,240);g.bezierCurveTo(60,210,100,190,80,160);g.moveTo(108,238);g.bezierCurveTo(90,206,128,190,110,150);g.stroke();
   g.fillStyle='#45423e';g.font='bold 50px Barlow, sans-serif';g.fillText('Smoking Area',w/2,345);g.font='bold 30px Barlow, sans-serif';g.fillText('Please Use The',w/2,400);g.fillText('Receptacles',w/2,436);
   for(let k=0;k<7;k++){const x=20+k*53+(k*37)%20,gr=g.createLinearGradient(0,0,0,h);gr.addColorStop(0,'rgba(120,70,30,.35)');gr.addColorStop(1,'rgba(120,70,30,0)');g.fillStyle=gr;g.fillRect(x,0,4+(k%3)*3,h*(.4+(k%4)*.12))}
   g.fillStyle='rgba(90,80,60,.12)';for(let k=0;k<300;k++)g.fillRect((k*97)%w,(k*61)%h,5,5);
   g.strokeStyle='#5d5a54';g.lineWidth=10;g.strokeRect(5,5,w-10,h-10)}))});
 SMA.sign2=new T.MeshStandardMaterial({roughness:.8,map:sharp(canvasTex(512,96,(g,w,h)=>{g.fillStyle='#2f4a3c';g.fillRect(0,0,w,h);g.fillStyle='#e9e4d4';
   g.font='bold 58px Barlow, sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('Smoking Shelter',w/2,h/2+2)}))});
 return SMA}

function sideDecor(sd,group){if(!sd)return;const E=smkMats(),GY=-YD-.05,n=sd.n,t=sd.t,out=Math.atan2(-n[0],-n[1]),WALL=-.3;
 const ts=Math.sign(t[0]*-n[1]+t[1]*n[0])||1; // a group turned to face out has its local +x along ts*t
 // a group at sd.P2(a,b), height y, local +z out from the wall
 const G=(a,b,y,r)=>{const g=new T.Group(),[x,z]=sd.P2(a,b);g.position.set(x,y,z);g.rotation.y=out+(r||0);group.add(g);return g};
 const box=(g,w,h,d,m,x,y,z,sh)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=sh!==false;o.receiveShadow=true;g.add(o);return o};
 const cyl=(g,r0,r1,h,m,x,y,z,seg)=>{const o=new T.Mesh(new T.CylinderGeometry(r0,r1,h,seg||14),m);o.position.set(x,y,z);o.castShadow=o.receiveShadow=true;g.add(o);return o};
 let sdd=4242;const rnd=()=>{sdd=(sdd*16807)%2147483647;return (sdd-1)/2147483646},rr=(a,b)=>a+rnd()*(b-a);

 // wall-mounted butt receptacle on the stoop, past the door's hinge side
 {const g=G(-1.3,WALL,0);box(g,.12,.18,.028,E.steel,0,.95,.017);
  cyl(g,.075,.075,.42,E.steel,0,.9,.115);cyl(g,.062,.075,.05,E.steel,0,1.135,.115);cyl(g,.034,.034,.014,E.black,0,1.165,.115);cyl(g,.075,.064,.04,E.steel,0,.67,.115)}
 // electrical disconnect box with conduit up the wall, over it and a bit to the side
 {const g=G(-1.68,WALL,0),ex=ts*-.08;box(g,.36,.46,.16,E.ebox,0,1.95,.083);box(g,.03,.09,.025,E.black,ts*.13,1.95,.175);box(g,.12,.08,.006,E.yel,0,2.1,.165);
  cyl(g,.022,.022,1.5,E.steel,ex,2.18+.75,.06,8);cyl(g,.022,.022,1.72,E.steel,ex,1.72/2+.01,.06,8)}
 // faded "Designated Smoking Area" sign on the wall past the lean spot, toward the steps (in the leaning shot)
 {const g=G(2.72,WALL,0);box(g,.56,.7,.012,E.ebox,0,1.85,.009);const p=new T.Mesh(new T.PlaneGeometry(.52,.65),E.sign);p.position.set(0,1.85,.0165);g.add(p)}
 // an old coffee can for butts and an upturned milk crate (a seat) on the stoop by the rail corner
 {const g=G(-1.78,-2.85,0);cyl(g,.075,.075,.16,E.can,0,.08,0);cyl(g,.0765,.0765,.09,E.canBand,0,.08,0);cyl(g,.067,.067,.006,E.ash,0,.163,0);
  for(let k=0;k<4;k++){const b=new T.Mesh(new T.CylinderGeometry(.0055,.0055,.035,6),k%2?E.butt:E.filt);b.position.set(Math.cos(k*1.9)*.035,.175,Math.sin(k*1.9)*.035);b.rotation.set(rr(-.5,.5),0,rr(-.5,.5));g.add(b)}}
 {const g=G(-1.62,-2.12,0,.35);box(g,.34,.29,.34,E.crate,0,.145,0)}

 // the smoke shelter in the yard past the rail: open front, clear back and side panels, corrugated clear roof, a bench
 const HA=-4.55,HW=2.6,HD=1.75,HB=2.3,HF=2.55,Y0=.1;
 {const g=G(HA,-.8,GY),sl=(HF-HB)/HD;
  box(g,HW+.5,Y0,HD+.5,E.pad,0,Y0/2,HD/2);
  for(const x of[-HW/2,HW/2])for(const z of[0,HD]){const h=(z?HF:HB)-.01;box(g,.07,h,.07,E.frame,x,Y0+h/2,z)}
  box(g,HW+.09,.08,.08,E.frame,0,Y0+HB-.04,0);box(g,HW+.09,.08,.08,E.frame,0,Y0+HF-.04,HD);
  for(const x of[-HW/2,HW/2]){const L=Math.hypot(HD,HF-HB),b=box(g,.06,.06,L,E.frame,x,Y0+(HB+HF)/2-.03,HD/2);b.rotation.x=-Math.atan2(HF-HB,HD);
   box(g,.05,.05,HD,E.frame,x,Y0+.2,HD/2)} // sloped top rails, low side rails
  box(g,HW,.05,.05,E.frame,0,Y0+.2,0);
  box(g,HW-.02,HB-.4,.012,E.panel,0,Y0+.25+(HB-.4)/2,0,false); // back panel (ends inside the posts)
  for(const x of[-HW/2,HW/2]){const L=HD*.62,p=box(g,.012,HB-.45,L,E.panel,x,Y0+.25+(HB-.45)/2,L/2+.03,false);
   box(g,.05,HB-.25,.05,E.frame,x,Y0+(HB-.25)/2,L+.055)} // side panels to two-thirds of the depth, a post at their front edge
  // corrugated roof, rising toward the open front
  {const RW=HW+.3,za=-.15,zb=HD+.22,geo=new T.PlaneGeometry(RW,zb-za,52,1),pa=geo.attributes.position;
   for(let k=0;k<pa.count;k++){const x=pa.getX(k),v=pa.getY(k),z=(za+zb)/2-v;pa.setXYZ(k,x,Y0+HB+.05+z*sl+.018*Math.sin(x/RW*52*Math.PI),z)}
   geo.computeVertexNormals();const r=new T.Mesh(geo,E.roof);g.add(r)}
  // sign under the front beam
  box(g,1.3,.24,.02,E.frame,0,Y0+HF-.2,HD);{const p=new T.Mesh(new T.PlaneGeometry(1.24,.2),E.sign2);p.position.set(0,Y0+HF-.2,HD+.0115);g.add(p)}
  // bench along the back panel
  for(const x of[-.9,0,.9]){box(g,.045,.43,.045,E.frame,x,Y0+.215,.5);box(g,.045,.43,.045,E.frame,x,Y0+.215,.16);box(g,.05,.04,.42,E.frame,x,Y0+.41,.33);box(g,.04,.5,.04,E.frame,x,Y0+.7,.1)}
  for(let k=0;k<3;k++)box(g,2.1,.035,.11,E.wood,0,Y0+.448,.2+k*.13);
  for(let k=0;k<2;k++)box(g,2.1,.09,.03,E.wood,0,Y0+.64+k*.17,.135)}
 // a standing butt receptacle at the shelter's corner nearest the stoop
 {const g=G(-2.72,-3.0,GY);cyl(g,.16,.18,.04,E.black,0,.02,0);cyl(g,.13,.13,.66,E.steel,0,.37,0);
  const d=new T.Mesh(new T.SphereGeometry(.13,14,6,0,Math.PI*2,0,Math.PI/2),E.steel);d.position.y=.7;d.castShadow=true;g.add(d);
  cyl(g,.134,.134,.05,E.black,0,.6,0);cyl(g,.03,.03,.02,E.black,0,.83,0)}
 // an upturned bucket (a spare seat) by the wall between the shelter and the AC unit (Justin, Dec 22 2026)
 {const g=G(-6.375,-.85,GY);cyl(g,.125,.15,.36,E.bucket,0,.18,0);cyl(g,.158,.158,.03,E.bucket,0,.025,0)}
 // an AC condenser on a pad farther along the wall, with its lines into the building
 {const g=G(-7.2,-1.05,GY),wz=-(1.05-.3);box(g,1.1,.1,1.1,E.pad,0,.05,0);box(g,.9,.78,.9,E.acSide,0,.1+.39,0);
  cyl(g,.36,.36,.02,E.black,0,.885,0,20);cyl(g,.06,.06,.03,E.ac,0,.9,0);
  for(const x of[-.08,.08]){const l=cyl(g,.014,.014,-wz-.45,E.can,x,.4,(wz+(-.45))/2,6);l.rotation.x=Math.PI/2;cyl(g,.014,.014,1.2,E.can,x,1.0,wz+.03,6)}box(g,.24,.12,.06,E.ac,0,1.62,wz+.03)}

 // weeds along the foot of the wall and beside the steps; cigarette butts on the stoop and the yard
 {const pts=[];for(let a=-8;a<-2.3;a+=rr(.5,1.1))pts.push([a,-.38-rr(0,.12),GY]);for(let k=0;k<4;k++)pts.push([rr(4.2,4.8),-.4-rr(0,.5),GY]);
  const geo=new T.ConeGeometry(.025,.26,3),N=pts.length*5,im=[new T.InstancedMesh(geo,E.weed,N),new T.InstancedMesh(geo,E.weed2,N)],m4=new T.Matrix4(),q=new T.Quaternion(),e=new T.Euler(),s=new T.Vector3();let c=[0,0];
  for(const [a,b,y] of pts)for(let k=0;k<5;k++){const [x,z]=sd.P2(a+rr(-.08,.08),b+rr(-.05,.05)),h=rr(.6,1.3),j=k%2;e.set(rr(-.5,.5),rr(0,6.3),rr(-.5,.5));q.setFromEuler(e);s.set(1,h,1);
   m4.compose(new T.Vector3(x,y+.12*h,z),q,s);im[j].setMatrixAt(c[j]++,m4)}
  im.forEach((o,j)=>{o.count=c[j];o.instanceMatrix.needsUpdate=true;group.add(o)})}
 {const spots=[[-2.0,-1.0,-.35,-1.25,10,0],[1.25,2.6,-.45,-1.6,8,0],[-5.6,-2.4,-2.95,-3.8,12,GY],[-2.95,-2.3,-.45,-2.4,6,GY]],N=36;
  const gp=new T.CylinderGeometry(.0055,.0055,.022,6),gf=new T.CylinderGeometry(.0058,.0058,.016,6),ip=new T.InstancedMesh(gp,E.butt,N),iff=new T.InstancedMesh(gf,E.filt,N);
  const m4=new T.Matrix4(),q=new T.Quaternion(),qy=new T.Quaternion(),Y=new T.Vector3(0,1,0),Z=new T.Vector3(0,0,1),one=new T.Vector3(1,1,1);let c=0;
  for(const [a0,a1,b0,b1,k,y] of spots)for(let i=0;i<k&&c<N;i++,c++){const [x,z]=sd.P2(rr(a0,a1),rr(b0,b1)),h=y+.0065;
   q.setFromAxisAngle(Z,Math.PI/2);qy.setFromAxisAngle(Y,rr(0,6.3));q.premultiply(qy);const d=Y.clone().applyQuaternion(q);
   m4.compose(new T.Vector3(x-d.x*.008,h,z-d.z*.008),q,one);ip.setMatrixAt(c,m4);m4.compose(new T.Vector3(x+d.x*.011,h,z+d.z*.011),q,one);iff.setMatrixAt(c,m4)}
  ip.count=iff.count=c;[ip,iff].forEach(o=>{o.instanceMatrix.needsUpdate=true;o.receiveShadow=true;group.add(o)})}
}
