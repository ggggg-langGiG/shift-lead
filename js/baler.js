// ---------- film baler corner (Justin, Dec 20 2026: from his plant photo; shapes and colours only) ----------
// A teal-green vertical baler against the warehouse's far end wall (a = WH_W), in the front corner by the dock wall:
// steel box with heavy frame edges, an upper gate with rib bars, the open chamber stuffed with film plastic that bulges
// out of the opening and hangs down its sides, a chamber door with horizontal ribs, the ram housing on top with two
// pipes up, a small grey control box with buttons, a yellow caution sign; beside it a big bag of film on the floor, a
// "Film Plastic Only" sign on the wall, a stack of blue plastic pallets and a small grey wire tote. Scenery only (no
// game logic). Built into `world` by buildPlant (plant.js), so it's rebuilt and disposed with the layout.
// Where (warehouse coords, whlayout.js): a 34.4 .. 35.7 (the wall face), d .35 .. 5.2. Nothing drives there: the
// nearest forklift spots are parking bay 3 (WH_PARK [32,3.4], its footprint ends at a 32.82) and the road corner at
// (WH_SIDE[1] 33.5, WH_ROAD[0] 8) where they turn on the spot (WH_F_RT 1.68 m): both 1.4 m+ clear. The forklifts only
// ever drive the fixed road graph and their stops (warehouse.js whGraph / whStop), so they never path through it.
// Solid colliders for the lead (baler, bag, pallets, tote).
const BAL={a:35.12,d:2.55,w:1.8,dp:1.1,h:3.3}; // baler middle (a,d), width (along d), depth (along a), body height
function buildBaler(){
 if(typeof WH==='undefined'||!WH)return; // no warehouse on this layout: no baler
 const ea=WH.ea,ed=WH.ed,out=[-ea[0],-ea[1]],yaw=WH.yaw(out);
 // local +z = out of the wall into the warehouse; which way local +x runs in d (so the layout is the same either way)
 const sx=Math.sign(Math.cos(yaw)*ed[0]-Math.sin(yaw)*ed[1])||1;
 const root=new T.Group();root.name='baler';world.add(root);
 const grp=(a,d)=>{const g=new T.Group(),[x,z]=WH.P(a,d);g.position.set(x,0,z);g.rotation.y=yaw;root.add(g);return g};
 const solid=(a0,a1,d0,d1)=>{const p=WH.P(a0,d0),q=WH.P(a1,d1);colliders.push({minx:Math.min(p[0],q[0]),maxx:Math.max(p[0],q[0]),minz:Math.min(p[1],q[1]),maxz:Math.max(p[1],q[1]),baler:1})};
 const rnd=(s=>()=>(s=(s*16807)%2147483647)/2147483647)(90211);

 // ---- materials (own ones: disposed with the world) ----
 const tealTex=canvasTex(256,256,(g,w,h)=>{g.fillStyle='#4fa59d';g.fillRect(0,0,w,h);
  for(let i=0;i<900;i++){g.fillStyle=`rgba(${rnd()<.5?'20,50,48':'80,140,132'},${.05+rnd()*.1})`;g.fillRect(rnd()*w,rnd()*h,1+rnd()*6,1+rnd()*3)}
  for(let i=0;i<40;i++){g.fillStyle=`rgba(120,70,40,${.15+rnd()*.3})`;g.beginPath();g.arc(rnd()*w,rnd()*h,1+rnd()*4,0,7);g.fill()}   // rust spots
  g.strokeStyle='rgba(170,190,185,.25)';for(let i=0;i<25;i++){g.lineWidth=.5+rnd();g.beginPath();const x=rnd()*w,y=rnd()*h;g.moveTo(x,y);g.lineTo(x+(rnd()-.5)*40,y+(rnd()-.5)*8);g.stroke()}}); // scuffs
 tealTex.wrapS=tealTex.wrapT=T.RepeatWrapping;
 const teal=new T.MeshStandardMaterial({color:'#ffffff',map:tealTex,roughness:.62,metalness:.35});
 const tealDk=new T.MeshStandardMaterial({color:'#2c6763',map:tealTex,roughness:.7,metalness:.3});
 const inner=mat('#0e1514',{roughness:.9,metalness:.1});
 const film=new T.MeshStandardMaterial({color:'#f2f6f8',roughness:.22,metalness:0,transparent:true,opacity:.62,depthWrite:false,side:T.DoubleSide});
 const filmD=new T.MeshStandardMaterial({color:'#dfe7ea',roughness:.3,metalness:0,transparent:true,opacity:.8,side:T.DoubleSide});
 const pipeM=mat('#e8eaec',{roughness:.4,metalness:.3});
 const palM=mat('#1d4fc4',{roughness:.55,metalness:.05});
 const sign=(w,h,draw)=>new T.MeshStandardMaterial({map:canvasTex(w,h,draw),roughness:.6,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
 const plane=(m,w,h,x,y,z,p)=>{const o=new T.Mesh(new T.PlaneGeometry(w,h),m);o.position.set(x,y,z);p.add(o);return o};
 // a soft lumpy film shape: an icosahedron pushed in and out by a smooth hash of the position (shared corners move
 // together, so no cracks), flat-shaded so it reads as crinkled plastic
 const lump=(r,det,sx_,sy,sz,m,seed)=>{const g=new T.IcosahedronGeometry(r,det),p=g.attributes.position,v=new T.Vector3();
  for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i);const n=Math.sin(v.x*9.1+seed)*Math.cos(v.y*7.3-seed*.7)*Math.sin(v.z*8.2+seed*1.3),
   k=1+.22*n+.1*Math.sin((v.x+v.y+v.z)*17+seed);p.setXYZ(i,v.x*k*sx_,v.y*k*sy,v.z*k*sz)}
  g.computeVertexNormals();const o=new T.Mesh(g,m);o.castShadow=false;o.receiveShadow=true;return o};

 // ---- the baler (local: x across its front, z out of the wall, y up; back at z -dp/2) ----
 const B=grp(BAL.a,BAL.d),k=kit(B),W=BAL.w,D=BAL.dp,hw=W/2-.05,hd=D/2-.05;
 aoDecal(B,W+.2,D+.2,0,0,.55);
 k.box(W-.1,.1,D-.2,M.dark,0,.06,0);                         // skid base (inset)
 k.box(W-.1,1.55,D-.1,teal,0,.1+.775+.005,0);               // lower chamber y .11 .. 1.66
 k.box(W-.1,.97,D-.1,teal,0,2.25+.485,0);                    // upper box y 2.25 .. 3.22
 // the open chamber between them: dark inside, side cheeks, a heavy lip at its front edge
 k.box(W-.2,.62,.08,inner,0,1.95,-hd+.06);
 for(const s of[-1,1])k.box(.06,.62,D-.1,teal,s*(hw-.02),1.95,0);
 k.box(W-.02,.1,.12,tealDk,0,1.67,hd+.02);                   // lip
 k.box(W-.02,.12,.12,tealDk,0,2.26,hd+.02);                  // gate bottom rail
 // heavy frame: corner posts front and back, a top rail
 for(const s of[-1,1]){k.box(.15,3.26,.15,tealDk,s*(hw+.03),1.66,hd+.02);k.box(.13,3.2,.13,tealDk,s*(hw+.03),1.63,-hd+.02)}
 k.box(W+.12,.14,.16,tealDk,0,3.24,hd+.02);
 // upper gate: a front plate with a row of box ribs along its bottom and a centre seam
 k.box(W-.32,.9,.05,teal,0,2.76,hd+.035);
 k.box(W-.32,.06,.09,tealDk,0,2.5,hd+.06);
 for(let i=0;i<7;i++)k.box(.05,.24,.09,tealDk,-hw+.2+i*(W-.5)/6,2.4,hd+.06);
 k.box(.04,.62,.08,tealDk,.05,2.88,hd+.05);
 // chamber door: a front plate with heavy horizontal ribs and two vertical edge bars
 k.box(W-.3,1.42,.05,teal,0,.9,hd+.035);
 for(let i=0;i<6;i++)k.box(W-.26,.07,.1,tealDk,0,.3+i*.25,hd+.07);
 for(const s of[-1,1])k.box(.08,1.42,.1,tealDk,s*(hw-.15),.9,hd+.07);
 k.box(.08,.5,.1,M.dark,-hw+.02,1.1,hd+.16).rotation.z=.25;  // the ejector handle, hooked on the left post
 // ram housing on top, two white pipes up into the roof space, a hydraulic hose loop down the back
 k.box(1.3,.28,.72,tealDk,0,3.31+.14,-.05);
 k.box(.5,.2,.4,teal,.25,3.69,-.05);
 for(const s of[-1,1])k.cyl(.05,1.6,pipeM,s*.18,3.6+.8,-.25,null,undefined,10);
 k.cyl(.03,1.2,M.dark,-hw+.2,2.9,-hd-.02,null,undefined,8);
 // grey control box on the left side, buttons on its front, conduit up
 const cbx=-sx*(hw+.17);k.box(.18,.48,.24,M.grey,cbx,1.45,hd-.18);
 for(let i=0;i<3;i++){const b=k.cyl(.028,.04,i===2?M.red:M.dark,cbx,1.6-i*.13,hd-.04,null,undefined,10);b.rotation.x=Math.PI/2}
 k.cyl(.015,1.4,M.galv,cbx,2.39,hd-.18,null,undefined,6);
 // signs on the gate: a yellow caution sign and a plain notice sheet (no real text)
 plane(sign(256,320,(g,w,h)=>{g.fillStyle='#f4cc1c';g.fillRect(0,0,w,h);g.fillStyle='#111';g.fillRect(14,14,w-28,64);
  g.fillStyle='#f4cc1c';g.font='bold 50px Arial';g.textAlign='center';g.fillText('CAUTION',w/2,64);g.fillStyle='#111';g.font='bold 40px Arial';
  ['Lock Out','Before','Servicing'].forEach((t,i)=>g.fillText(t,w/2,140+i*56))}),.3,.38,.5,2.86,hd+.065,B);
 plane(sign(256,320,(g,w,h)=>{g.fillStyle='#eeeee6';g.fillRect(0,0,w,h);g.fillStyle='#8a8f8a';for(let i=0;i<14;i++)g.fillRect(24,30+i*19,(w-48)*(.5+.5*((i*37)%11)/11),6)}),.3,.36,-.45,2.84,hd+.065,B);
 // film: a mass stuffed in the chamber, bulging out of the opening, hanging down both front corners, a heap at the foot
 for(let i=0;i<7;i++){const o=lump(.32,1,1.1,.7,.9,film,i*1.7);o.position.set(-hw+.25+i*(W-.5)/6,1.95+(rnd()-.5)*.1,hd-.15+rnd()*.25);o.rotation.set(rnd()*3,rnd()*3,rnd()*3);B.add(o)}
 for(const s of[-1,1])for(let i=0;i<3;i++){const o=lump(.17,1,.8,1.4,.7,film,s*3+i);o.position.set(s*(hw+.14),1.35-i*.42,hd-.05-rnd()*.25);o.rotation.y=rnd()*3;B.add(o)}
 {const o=lump(.4,1,1.3,.42,.9,film,11);o.position.set(.1,.14,hd+.4);B.add(o)}
 solid(BAL.a-D/2-.05,BAL.a+D/2,BAL.d-W/2-.15,BAL.d+W/2+.15);

 // ---- the big bag of film on the floor beside it ----
 {const g=grp(35.2,4.05),o=lump(.5,2,1,.85,.95,filmD,4.2);o.position.y=.42;o.castShadow=true;g.add(o);
  const t=lump(.12,1,1,1.6,1,filmD,7.7);t.position.set(.05,.95,.05);g.add(t);aoDecal(g,.9,.9,0,0,.4);solid(34.7,35.7,3.6,4.55)}

 // ---- stack of blue plastic pallets between the baler and the dock wall ----
 {const g=grp(35.05,.85),pk=kit(g);aoDecal(g,1.0,1.2,0,0,.4);
  for(let i=0;i<7;i++){const p=new T.Group();p.position.y=i*.152+.002;p.rotation.y=(rnd()-.5)*.06;p.position.x=(rnd()-.5)*.03;g.add(p);
   pk.box(1.0,.04,1.2,palM,0,.125,0,p);
   for(const s of[-1,0,1])pk.box(.12,.11,1.2,palM,s*.42,.06,0,p)}
  solid(34.45,35.7,.35,1.35)}

 // ---- small grey wire tote with some film in it ----
 {const g=grp(35.28,4.96),tk=kit(g),tw=.75,tdd=.62,th=.85;aoDecal(g,tw,tdd,0,0,.4);
  const wireT=canvasTex(128,128,(c,w,h)=>{c.clearRect(0,0,w,h);c.strokeStyle='#fff';c.lineWidth=7;for(let i=0;i<=8;i++){c.beginPath();c.moveTo(i*16,0);c.lineTo(i*16,h);c.stroke();c.beginPath();c.moveTo(0,i*16);c.lineTo(w,i*16);c.stroke()}});
  wireT.wrapS=wireT.wrapT=T.RepeatWrapping;wireT.repeat.set(2,2);
  const wire=new T.MeshStandardMaterial({color:'#8d959c',map:wireT,alphaMap:wireT,alphaTest:.5,metalness:.6,roughness:.45,side:T.DoubleSide});
  const box=new T.Mesh(new T.BoxGeometry(tw,th,tdd),[wire,wire,mat('#000',{visible:false}),wire,wire,wire]);box.position.y=th/2+.1;g.add(box);
  for(const x of[-1,1])for(const z of[-1,1]){tk.box(.05,th+.12,.05,M.galv,x*(tw/2+.03),(th+.12)/2,z*(tdd/2+.03))}
  tk.box(tw+.12,.04,tdd+.12,M.galv,0,th+.11,0);
  const f=lump(.33,1,1.05,.65,.85,film,2.2);f.position.y=th-.02;g.add(f);
  solid(34.86,35.7,4.62,5.3)}

 // ---- wall sign above the bag: "Film Plastic Only" (generic), green on white ----
 {const g=grp(35.66,4.4);
  const m=sign(512,320,(c,w,h)=>{c.fillStyle='#f3f4ef';c.fillRect(0,0,w,h);c.strokeStyle='#1f5a3a';c.lineWidth=10;c.strokeRect(8,8,w-16,h-16);
   c.fillStyle='#1f5a3a';c.font='bold 64px Georgia';c.textAlign='left';c.fillText('Film Plastic',30,92);c.fillText('Only',30,160);
   c.font='bold 32px Georgia';['• No Trash Bags','• No Cardboard','• No Strapping'].forEach((t,i)=>c.fillText(t,40,212+i*36));
   // three chasing arrows round a circle (a generic recycle mark)
   c.lineWidth=12;for(let i=0;i<3;i++){const a0=i*2.094+.3,a1=a0+1.5;c.beginPath();c.arc(410,170,62,a0,a1);c.stroke();
    const ax=410+62*Math.cos(a1),ay=170+62*Math.sin(a1),tx=-Math.sin(a1),ty=Math.cos(a1);c.beginPath();c.moveTo(ax+tx*20,ay+ty*20);c.lineTo(ax-14*Math.cos(a1)-tx*4,ay-14*Math.sin(a1)-ty*4);c.lineTo(ax+14*Math.cos(a1)-tx*4,ay+14*Math.sin(a1)-ty*4);c.closePath();c.fill()}});
  const bd=new T.Mesh(new T.BoxGeometry(1.64,1.04,.02),M.dark);bd.position.set(0,3.1,-.01);g.add(bd);
  const o=new T.Mesh(new T.PlaneGeometry(1.6,1.0),m);o.position.set(0,3.1,.002);g.add(o)}
 BAL.root=root}
