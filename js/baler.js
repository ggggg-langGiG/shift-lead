// ---------- the baler (Justin, Dec 20 2026: from his plant photo; shapes and colours only) ----------
// A teal-green vertical baler on the factory floor ("the operation side", Justin): the lead carries the reject jugs from
// the blue reject bucket to it (E at the bucket, game.js interact -> balerBucketE) and crushes them in the baler mini-game
// (E at the baler -> mg-baler.js). Steel box with heavy frame edges, an upper gate with rib bars, the open chamber, a
// chamber door with horizontal ribs, the ram housing on top with two pipes up, a small grey control box, a yellow caution
// sign. Just the baler (Justin, Dec 21 2026: the blue pallet stack, the wire tote and the "Reject Jugs Only" sign are gone).
// Built into `world` by buildPlant (plant.js, after the reject bucket, the stairs, the hopper and the dock-wall stacks;
// the wall rack stacks come after it and keep clear of it), so it's rebuilt and disposed with the layout.
// Where (Justin, Dec 21 2026: "too close to the kick out lane ... put it on the outside, next to where the warehouse door
// is ... where you walk through ... right there to the left"): balerDoorSpot puts it on the factory floor beside the
// warehouse's walk-through doorway (WH_WALK), on the doorway's LEFT as you face it from the factory, its back against the
// shared wall, facing into the hall; the nearest clear spot along the wall wins (1.5 m clear of the door each side, the
// door's keep-clear patch, the drive opening and the forklift lane (outside HALL.pb), machines, belts, stairs, colliders;
// inside the 3 m rack band, off the painted walkway). Left side blocked: the right side. Neither, or no warehouse: the
// old search (balerSpot below). BAL.how says which.
// balerSpot: the whole baler (BAL_U, local metres: x across its front, z out of its front) plus a clear standing area in
// front of it (BAL_F) must keep clear of every collider (.9 m, except things wholly behind its back line), every belt
// (1.3 m), every machine's footprint (1.5 m), the stairs and their feet, and 5 m off the walls. Closest to the reject
// bucket wins; backed onto something solid counts BAL_BACK (5 m) closer, and a robot's fenced cell only needs .6 m. None
// within 16 m: anywhere in the hall; none at all: smaller margins; still none: the hall's middle ('forced', console warning).
const BAL={w:1.8,dp:1.1,h:3.3,x:0,z:0,yaw:0,how:'',root:null}; // baler middle (world x,z), turn, body width / depth / height
const BAL_BACK=5; // backed right up against something counts this much closer (tucked out of the walking area beats standing in the open)
const BAL_U={x0:-1.2,x1:1.15,z0:-.62,z1:.75},BAL_B={x0:-1.05,x1:1.05,z0:-.6,z1:.65},BAL_F={x0:-1.2,x1:1.2,z0:.7,z1:2.5};
// local (lx,lz) -> world [x,z] for a spot s {x,z,yaw}; and back
const balW=(s,lx,lz)=>{const c=Math.cos(s.yaw),n=Math.sin(s.yaw);return[s.x+lx*c+lz*n,s.z-lx*n+lz*c]};
const balL=(s,x,z)=>{const dx=x-s.x,dz=z-s.z,c=Math.cos(s.yaw),n=Math.sin(s.yaw);return[dx*c-dz*n,dx*n+dz*c]};
const balBox=(s,r)=>{const a=balW(s,r.x0,r.z0),b=balW(s,r.x1,r.z1);return{minx:Math.min(a[0],b[0]),maxx:Math.max(a[0],b[0]),minz:Math.min(a[1],b[1]),maxz:Math.max(a[1],b[1])}};
const balGap=(a,b)=>Math.hypot(Math.max(0,b.minx-a.maxx,a.minx-b.maxx),Math.max(0,b.minz-a.maxz,a.minz-b.maxz));
const balHit=(a,b)=>a.minx<b.maxx&&a.maxx>b.minx&&a.minz<b.maxz&&a.maxz>b.minz;
// the stairs and the floor at their feet (2.5 m out each end, .8 m either side), as boxes
function balStairZones(sol){
 return(typeof stairsAll!=='undefined'?stairsAll:[]).map(s=>{const c=sol.find(q=>s.x>q.minx&&s.x<q.maxx&&s.z>q.minz&&s.z<q.maxz)||{minx:s.x-3,maxx:s.x+3,minz:s.z-1,maxz:s.z+1};
  const ex=Math.abs(s.n[0])>.5?2.5:.8,ez=Math.abs(s.n[0])>.5?.8:2.5;return{minx:c.minx-ex,maxx:c.maxx+ex,minz:c.minz-ez,maxz:c.maxz+ez}})}
const BAL_DOOR_CLR=1.5,BAL_RACK_BAND=3; // clear of the doorway each side; stay inside the wall-rack band (the painted walkway starts past it)
// beside the warehouse walk-through doorway, its back to the shared wall (warehouse coords: a < 0 is the factory side)
function balerDoorSpot(){
 if(typeof WH==='undefined'||!WH||!WH.P||!WH.ad||typeof WH_WALK==='undefined')return null;
 const H=HALL,ea=WH.ea,ed=WH.ed,WT=.3; // shared wall half thickness (scene.js piece: .6 thick)
 const yaw=Math.atan2(-ea[0],-ea[1]); // the baler's front (local +z) looks into the factory (-ea)
 const lft=[ea[1],-ea[0]],sgL=lft[0]*ed[0]+lft[1]*ed[1]>0?1:-1; // left of someone facing the doorway from the factory, in +d or -d
 // the floor the corner may use: inside HALL.pb (never in the forklift lane), but right up to the shared wall's face
 const pb=Object.assign({},H.pb),dk=pb.x1!==undefined?(Math.abs(ea[0])>.5?(ea[0]>0?'x1':'x0'):(ea[1]>0?'z1':'z0')):null;
 if(dk)pb[dk]=dk[0]==='x'?(dk[1]==='1'?H.x1-WT:H.x0+WT):(dk[1]==='1'?H.z1-WT:H.z0+WT);
 const sol=colliders.filter(c=>!c.baler&&!c.yb),stz=balStairZones(sol);
 const stb=stObj.map((o,i)=>({minx:o.cx-o.hw,maxx:o.cx+o.hw,minz:o.cz-o.hd,maxz:o.cz+o.hd,rb:ST[i].robot||/unload|load/.test(ST[i].k)}));
 const adBox=b=>{const p=[WH.ad(b.minx,b.minz),WH.ad(b.maxx,b.maxz)];return{a0:Math.min(p[0][0],p[1][0]),a1:Math.max(p[0][0],p[1][0]),d0:Math.min(p[0][1],p[1][1]),d1:Math.max(p[0][1],p[1][1])}};
 const dw=WH_WALK.d,dhw=WH_WALK.w/2,DR=typeof WH_DRIVE!=='undefined'?WH_DRIVE:null;
 const ok=s=>{const U=balBox(s,BAL_U),F=balBox(s,BAL_F),u=adBox(U),fc=balW(s,0,1.4);
  if(U.minx<pb.x0||U.maxx>pb.x1||U.minz<pb.z0||U.maxz>pb.z1)return false;
  if(fc[0]<H.pb.x0||fc[0]>H.pb.x1||fc[1]<H.pb.z0||fc[1]>H.pb.z1)return false;
  if(u.a1>-WT+.02||u.a0<-WT-BAL_RACK_BAND)return false;                        // factory side, inside the rack band
  if(u.d1>dw-dhw-BAL_DOOR_CLR&&u.d0<dw+dhw+BAL_DOOR_CLR)return false;          // the doorway and 1.5 m either side
  if(DR&&u.d1>DR.d0-BAL_DOOR_CLR&&u.d0<DR.d1+BAL_DOOR_CLR)return false;        // the forklifts' drive opening
  for(const b of stb)if(balGap(U,b)<(b.rb?.6:1.5)||balHit(F,b))return false;
  for(const b of conveyors)if(balGap(U,b)<1.3||balHit(F,b))return false;
  for(const b of stz)if(balHit(U,b)||balHit(F,b))return false;
  for(const b of sol){if(balHit(F,b)||balHit(U,b))return false;if(balGap(U,b)>=.9)continue;
   const p=balL(s,b.minx,b.minz),q=balL(s,b.maxx,b.maxz);if(Math.max(p[1],q[1])<=BAL_U.z0+.01)continue;return false}
  return true};
 const a0=-(WT+.02-BAL_U.z0); // the baler's middle with its back right against the wall
 for(const [side,how] of[[sgL,'by the warehouse walk-through door (left)'],[-sgL,'by the warehouse walk-through door (right)']]){
  const off0=dhw+BAL_DOOR_CLR+Math.min(-BAL_U.x0,BAL_U.x1); // (start as close as it could be; ok() checks the real clearance)
  for(let off=off0;off<=off0+12;off+=.1)for(let da=0;da<=1.2;da+=.1){
   const [x,z]=WH.P(a0-da,dw+side*off),s={x,z,yaw};if(ok(s)){s.how=how;return s}}}
 return null}
function balerSpot(){
 {const s=balerDoorSpot();if(s)return s}
 const H=HALL,ref=rbinAt?[rbinAt.x,rbinAt.z]:[(H.pb.x0+H.pb.x1)/2,(H.pb.z0+H.pb.z1)/2];
 const sol=colliders.filter(c=>!c.baler&&!c.yb),stb=stObj.map((o,i)=>({minx:o.cx-o.hw,maxx:o.cx+o.hw,minz:o.cz-o.hd,maxz:o.cz+o.hd,rb:ST[i].robot||/unload|load/.test(ST[i].k)}));
 const stz=balStairZones(sol);
 const W=5,lim={x0:H.x0+W,x1:H.x1-W,z0:H.z0+W,z1:H.z1-W};
 let SOL=sol,STB=stb,CV=conveyors;
 const test=(s,k,bt)=>{ // k: margin set, bt: how close behind counts as backed up against it; returns null (no) or the score
  const U=balBox(s,BAL_U),F=balBox(s,BAL_F);
  if(U.minx<lim.x0||U.maxx>lim.x1||U.minz<lim.z0||U.maxz>lim.z1||U.minx<H.pb.x0||U.maxx>H.pb.x1||U.minz<H.pb.z0||U.maxz>H.pb.z1||F.minx<H.pb.x0||F.maxx>H.pb.x1||F.minz<H.pb.z0||F.maxz>H.pb.z1)return null;
  for(const b of STB)if(balGap(U,b)<(b.rb?Math.min(k.st,.6):k.st)||balHit(F,b))return null; // (a robot's footprint is its whole fenced cell: .6 m is enough there)
  for(const b of CV)if(balGap(U,b)<k.cv||balHit(F,b))return null;
  for(const b of stz)if(balHit(U,b)||balHit(F,b))return null;
  let back=false;
  for(const b of SOL){if(balHit(F,b))return null;const g=balGap(U,b);if(g>=k.co)continue;
   if(balHit(U,b))return null;
   // closer than the margin: only right up against something wholly behind the corner
   const p=balL(s,b.minx,b.minz),q=balL(s,b.maxx,b.maxz);if(Math.max(p[1],q[1])<=BAL_U.z0+.01){if(g<=bt)back=true;continue}return null}
  const f=balW(s,0,1.4);return Math.hypot(f[0]-ref[0],f[1]-ref[1])-(back?BAL_BACK:0)};
 // coarse pass on a .5 m grid (backed = within .55 m), then a fine .1 m pass round its best few (backed = within .25 m)
 const run=(k,R)=>{const top=[];
  const near=R?(b=>balGap(b,{minx:ref[0]-R-6,maxx:ref[0]+R+6,minz:ref[1]-R-6,maxz:ref[1]+R+6})===0):()=>true; // (only what can matter: quicker)
  SOL=sol.filter(near);STB=stb.filter(near);CV=conveyors.filter(near);
  const X0=R?Math.max(H.pb.x0,ref[0]-R):H.pb.x0,X1=R?Math.min(H.pb.x1,ref[0]+R):H.pb.x1,Z0=R?Math.max(H.pb.z0,ref[1]-R):H.pb.z0,Z1=R?Math.min(H.pb.z1,ref[1]+R):H.pb.z1;
  for(let x=X0;x<=X1;x+=.5)for(let z=Z0;z<=Z1;z+=.5){if(R&&Math.hypot(x-ref[0],z-ref[1])>R)continue;
   for(let r=0;r<4;r++){const s={x,z,yaw:r*Math.PI/2},sc=test(s,k,.55);if(sc!==null){s.sc=sc;top.push(s)}}}
  top.sort((a,b)=>a.sc-b.sc);let best=null;
  for(const c of top.slice(0,8))for(let dx=-.5;dx<=.5;dx+=.1)for(let dz=-.5;dz<=.5;dz+=.1){
   const s={x:c.x+dx,z:c.z+dz,yaw:c.yaw},sc=test(s,k,.25);if(sc!==null&&(!best||sc<best.sc)){s.sc=sc;best=s}}
  return best};
 const K={co:.9,cv:1.3,st:1.5};
 let s=run(K,16);if(s){s.how='near the reject bucket';return s}
 s=run(K,0);if(s){s.how='farther out (no room within 16 m of the reject bucket)';return s}
 s=run({co:.5,cv:.8,st:1},0);if(s){s.how='smaller margins (no room with the normal ones)';return s}
 console.warn('Baler: no clear spot on this layout, put in the middle of the hall');
 return{x:(H.pb.x0+H.pb.x1)/2,z:(H.pb.z0+H.pb.z1)/2,yaw:0,how:'forced'}}
function buildBaler(){
 BAL.root=null;
 const s=balerSpot();Object.assign(BAL,{x:s.x,z:s.z,yaw:s.yaw,how:s.how});
 const root=new T.Group();root.name='baler';root.position.set(s.x,0,s.z);root.rotation.y=s.yaw;world.add(root);
 const sub=(lx,lz)=>{const g=new T.Group();g.position.set(lx,0,lz);root.add(g);return g};
 const solid=(x0,x1,z0,z1)=>{const b=balBox(s,{x0,x1,z0,z1});b.baler=1;colliders.push(b)};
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
 const pipeM=mat('#e8eaec',{roughness:.4,metalness:.3});
 const sign=(w,h,draw)=>new T.MeshStandardMaterial({map:canvasTex(w,h,draw),roughness:.6,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
 const plane=(m,w,h,x,y,z,p)=>{const o=new T.Mesh(new T.PlaneGeometry(w,h),m);o.position.set(x,y,z);p.add(o);return o};

 // ---- the baler (local: x across its front, z out of the wall, y up; back at z -dp/2) ----
 const B=sub(0,0),k=kit(B),W=BAL.w,D=BAL.dp,hw=W/2-.05,hd=D/2-.05;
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
 const cbx=-(hw+.17);k.box(.18,.48,.24,M.grey,cbx,1.45,hd-.18);
 for(let i=0;i<3;i++){const b=k.cyl(.028,.04,i===2?M.red:M.dark,cbx,1.6-i*.13,hd-.04,null,undefined,10);b.rotation.x=Math.PI/2}
 k.cyl(.015,1.4,M.galv,cbx,2.39,hd-.18,null,undefined,6);
 // signs on the gate: a yellow caution sign and a plain notice sheet (no real text)
 plane(sign(256,320,(g,w,h)=>{g.fillStyle='#f4cc1c';g.fillRect(0,0,w,h);g.fillStyle='#111';g.fillRect(14,14,w-28,64);
  g.fillStyle='#f4cc1c';g.font='bold 50px Arial';g.textAlign='center';g.fillText('CAUTION',w/2,64);g.fillStyle='#111';g.font='bold 40px Arial';
  ['Lock Out','Before','Servicing'].forEach((t,i)=>g.fillText(t,w/2,140+i*56))}),.3,.38,.5,2.86,hd+.065,B);
 plane(sign(256,320,(g,w,h)=>{g.fillStyle='#eeeee6';g.fillRect(0,0,w,h);g.fillStyle='#8a8f8a';for(let i=0;i<14;i++)g.fillRect(24,30+i*19,(w-48)*(.5+.5*((i*37)%11)/11),6)}),.3,.36,-.45,2.84,hd+.065,B);


 solid(BAL_B.x0,BAL_B.x1,BAL_B.z0,BAL_B.z1);

 BAL.root=root}

// ---------- reject jugs: bucket -> the lead's arms -> the baler (Justin, Dec 20 2026) ----------
// E at the reject bucket with empty hands lifts every jug in it as one armful (R.carry 'jugs', R.jugs = how many; the
// bucket drops to 0 at once, so an overflow write-up clears like before). E again at the bucket adds what's in it now.
// E at the baler with the jugs: a reach-and-tap of its button (player.js pressThen), then the baler mini-game (mg-baler.js,
// balerOpen). The helper / coworker still empty the bucket on their own (crew.js), they don't use the baler.
// Hooks: game.js nearest (balerNear), promptFor ('baler' -> balerPrompt, 'rbin' -> balerBucketPrompt), interact ('baler'
// -> balerE, 'rbin' -> balerBucketE); render.js render (balerCarry: the armful of jugs in his hands).
function balerNear(){
 if(!BAL.root||!R)return null;
 const [lx,lz]=balL(BAL,P.x,P.z),d=Math.hypot(Math.max(BAL_B.x0-lx,0,lx-BAL_B.x1),Math.max(BAL_B.z0-lz,0,lz-BAL_B.z1));
 if(d>REACH)return null;
 return{t:'baler',sc:d-(R.carry==='jugs'?.9:0)+.1}}
function balerPrompt(){
 if(R.carry==='jugs')return `<kbd>E</kbd>Bale The ${R.jugs} Reject Jug${R.jugs===1?'':'s'}`;
 if(R.carry)return 'Baler: Hands Full';
 return 'Baler: Grab The Jugs From The Blue Reject Bucket First (E)'}
function balerE(){
 if(R.carry==='jugs'){pressThen(()=>{if(running&&!MG.on&&R.carry==='jugs')balerOpen()});return}
 say(R.carry?'Your hands are full.':'Grab the jugs from the blue reject bucket by the kick out lane first, then bring them here and press E.')}
function balerBucketPrompt(){const pc=`${binPct('rbin')}%${R.rbin>RBIN?': OVERFLOWING':''}`;
 if(R.carry==='jugs')return `<kbd>E</kbd>Pick Up ${R.rbin} More Reject Jug${R.rbin===1?'':'s'} For The Baler (${pc})`;
 if(R.carry)return `Reject bucket (${pc}): hands full`;
 return `<kbd>E</kbd>Pick Up The Reject Jugs For The Baler (${R.rbin} jug${R.rbin===1?'':'s'}, ${pc})`}
function balerBucketE(){
 if(R.carry&&R.carry!=='jugs'){say('Your hands are full.');return}
 const n=R.rbin,ov=n>RBIN,more=R.carry==='jugs';R.rbin=0;R.carry='jugs';R.jugs=(R.jugs||0)+n;
 if(!more&&rbinAt&&typeof boxTake==='function'){ // he bends and lifts the armful out of the bucket (player.js boxTake, from a box at the tote's top)
  const b=new T.Mesh(new T.BoxGeometry(.6,.5,.4));b.position.set(rbinAt.x,.95,rbinAt.z);b.rotation.y=player.rotation.y;b.updateMatrixWorld(true);boxTake(b);b.geometry.dispose()}
 const to=/warehouse/.test(BAL.how)?'the baler by the warehouse walk-through door':'the baler';
 say(ov?`Picked up all ${n} jugs from the overflowing reject bucket. Take them to ${to}.`:more?`Picked up ${n} more reject jugs (${R.jugs} in your arms).`:`Picked up ${n} reject jug${n===1?'':'s'}. Take them to ${to}.`)}
// every frame (render.js): the armful rides where the cap box would be (same hands, carryPose), the box itself hidden
function balerCarry(m){const u=m&&m.userData;if(!u||!u.held)return;
 let g=u.jugs;
 if(!g){g=u.jugs=new T.Group();g.name='jugArmful';
  for(const [y,z,r] of[[-.11,-.09,.05],[-.11,.13,-.04],[.12,.02,.1]]){const p=new T.Group();p.position.set(0,y,z);p.rotation.set(r,0,Math.PI/2);p.scale.setScalar(.85);
   const j=new T.Mesh(bGeo,bMat.e);j.position.y=-.3;j.castShadow=true;p.add(j);g.add(p)}}
 if(g.parent!==u.held.parent)u.held.parent.add(g);
 const on=!!(R&&R.carry==='jugs');g.visible=on;
 if(on){u.held.visible=false;g.position.copy(u.held.position);g.quaternion.copy(u.held.quaternion);g.scale.copy(u.held.scale)}}
