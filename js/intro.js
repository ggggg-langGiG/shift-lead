// Shift Lead: the opening scene (Justin, Dec 19 2026). Loads after pause.js, before main.js.
//
// Clock In plays a short scene (about 30 s) before the shift starts. It's still dark out, a few lamps light the parking
// lot. The lead sits in their car (engine off), climbs out, walks across the lot to the plant's front entrance (the
// line hums faintly through the wall), goes in, takes their time card from the rack beside the door and punches in at
// the time clock: a loud ka-CHUNK. The punch starts the shift (and the tutorial, on a new career).
// The first time it plays all the way through; after that (shiftlead.intro = '1') Space / Enter / Esc or the Skip
// button jump straight to the punch.
//
// The front entrance, the time clock, the card rack (buildFrontDoor, called from scene.js buildHall) and the parking
// lot (buildLot) are part of the plant all the time; the lot's lamps light up whenever it's dark (lotLights, setDay).
// The front door sits in the wall opposite the dock wall, where the floor inside is clear (frontU); the lot is in front
// of it, so the truck court and lanes on the dock side stay clear. buildForest keeps trees off the lot (HALL.front).
// Door coords, like the side door's: P2(a,b) = a metres along the wall, b metres in (negative = outside).

const FD_W=1.4,FD_H=2.55,FD_ANG=1.35;  // front door clear opening (m), how far it swings open (rad)
const LOT_A=17,LOT_B0=-6.2,LOT_B1=-27,PAVE_A=19.6,PAVE_B1=-28.2;   // parking lot: a = -LOT_A..LOT_A along the wall, b from LOT_B0 out to LOT_B1
const STALL=2.7,ROW_A=[-8,-13],ROW_B=[-19.5,-24.5],LOT_END=19; // stall width; the two rows (b ranges), the drive aisle between them
const MY_STALL=[-5.65,-22];              // the lead's car: a, b (row B, nose to the building)
const INKEY='shiftlead.intro';
const INTRO={on:false,t:0,ph:'',seen:false,h:5.45,then:null,w:null,inside:0,shake:0,camP:null,camL:null,hum:null,stepS:1,fade:null};
try{INTRO.seen=localStorage.getItem(INKEY)==='1'}catch(e){}

// ---------- where the front door goes ----------
// The middle of the front wall, or the nearest spot to it with clear floor inside (no belt or machine within reach of
// the door, the time clock and the card rack) and no wall column in the way.
function frontU(w,pil){const mid=(w.a+w.b)/2,half=(w.b-w.a)/2-6;
 const W=(u,b)=>w.ax?[u,w.c+w.inn*b]:[w.c+w.inn*b,u];
 const segW=segs.filter(s=>!s.inW).map(s=>[wx(s.a[0]),wz(s.a[1]),wx(s.b[0]),wz(s.b[1])]);
 const dSeg=(x,z,s)=>{const dx=s[2]-s[0],dz=s[3]-s[1],L=dx*dx+dz*dz||1,f=Math.max(0,Math.min(1,((x-s[0])*dx+(z-s[1])*dz)/L));return Math.hypot(x-s[0]-dx*f,z-s[1]-dz*f)};
 const pilOk=u=>pil.every(p=>p-u<-FD_W/2-1.2||p-u>FD_W/2+2.9);
 const clear=u=>{for(let a=-2.2;a<=3.4;a+=.6)for(let b=.4;b<=4.2;b+=.6){const [x,z]=W(u+a,b);
  if(segW.some(s=>dSeg(x,z,s)<1))return false;if(pos.some(p=>Math.hypot(wx(p[0])-x,wz(p[1])-z)<2.6))return false}return true};
 let pick=null;
 for(let k=0;k<=half&&!pick;k+=.5)for(const s of[1,-1]){const u=mid+s*k;if(pilOk(u)&&clear(u)){pick=u;break}}
 if(pick===null)for(let k=0;k<=half;k+=.5){if(pilOk(mid+k)){pick=mid+k;break}if(pilOk(mid-k)){pick=mid-k;break}}
 return pick===null?mid:pick}

// ---------- the front entrance, time clock and card rack (inside), canopy and steps (outside) ----------
const FRM={};
function frontMats(){if(FRM.al)return FRM;
 FRM.al=mat('#2d3136',{metalness:.7,roughness:.35});
 FRM.glass=new T.MeshStandardMaterial({color:'#9fc4dc',transparent:true,opacity:.28,roughness:.05,metalness:.3,depthWrite:false});
 FRM.conc=mat('#a3a5a1',{roughness:.95});
 FRM.clock=mat('#c9c4b4',{roughness:.6,metalness:.1});
 FRM.dark=mat('#1b1d20',{roughness:.6});
 FRM.rack=mat('#5b6168',{metalness:.4,roughness:.5});
 FRM.card=mat('#efe6cc',{roughness:.8});
 FRM.myCard=mat('#f6efd8',{roughness:.7,emissive:'#3a3420'});
 FRM.face=new T.MeshBasicMaterial({map:canvasTex(256,256,(g,w,h)=>{g.fillStyle='#f3efe2';g.fillRect(0,0,w,h);const c=w/2;
   g.strokeStyle='#222';g.lineWidth=6;g.beginPath();g.arc(c,c,c-10,0,7);g.stroke();
   for(let k=0;k<60;k++){const a=k/60*Math.PI*2,r0=k%5?c-24:c-36;g.lineWidth=k%5?2:5;g.beginPath();g.moveTo(c+Math.sin(a)*r0,c-Math.cos(a)*r0);g.lineTo(c+Math.sin(a)*(c-14),c-Math.cos(a)*(c-14));g.stroke()}
   g.fillStyle='#222';g.font='bold 26px Barlow, sans-serif';g.textAlign='center';[12,3,6,9].forEach((n,k)=>{const a=k*Math.PI/2;g.fillText(n,c+Math.sin(a)*(c-56),c-Math.cos(a)*(c-56)+9)});
   g.font='bold 15px Barlow, sans-serif';g.fillText('TIME RECORDER',c,c+44);
   const hand=(a,l,wd)=>{g.lineWidth=wd;g.beginPath();g.moveTo(c,c);g.lineTo(c+Math.sin(a)*l,c-Math.cos(a)*l);g.stroke()};
   hand((5+58/60)/12*Math.PI*2,c*.5,8);hand(58/60*Math.PI*2,c*.75,5);g.fillStyle='#b3261e';g.beginPath();g.arc(c,c,8,0,7);g.fill()}),toneMapped:false});
 FRM.sign=new T.MeshBasicMaterial({map:canvasTex(512,96,(g,w,h)=>{g.fillStyle='#14324f';g.fillRect(0,0,w,h);g.strokeStyle='#d8e4ee';g.lineWidth=4;g.strokeRect(6,6,w-12,h-12);
   g.fillStyle='#ffffff';g.font='bold 44px Barlow, sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText('Employee Entrance',w/2,h/2+2)}),toneMapped:false});
 return FRM}
function buildFrontDoor(w,u0,bx){const Mf=frontMats();
 const n=w.ax?[0,w.inn]:[w.inn,0],t=w.ax?[1,0]:[0,1],x=w.ax?u0:w.c,z=w.ax?w.c:u0;
 const P2=(a,b)=>[x+t[0]*a+n[0]*b,z+t[1]*a+n[1]*b];
 const tb=(lt,hy,ln,m,a,b,y)=>{const [px,pz]=P2(a,b);return bx(w.ax?lt:ln,hy,w.ax?ln:lt,m,px,y,pz)}; // lt along the wall, ln through it
 const faceIn=Math.atan2(n[0],n[1]),faceOut=Math.atan2(-n[0],-n[1]);
 // frame (inside the wall hole, never against a wall face), threshold
 for(const s of[-1,1])tb(.1,FD_H+.12,.64,Mf.al,s*(FD_W/2+.05),0,(FD_H+.12)/2);
 tb(FD_W,.12,.64,Mf.al,0,0,FD_H+.06);tb(FD_W,.02,.64,M.steel,0,0,.01);
 // the door: an aluminium-framed glass door, hinged on the -a side, swinging IN (push bar inside, pull handle outside)
 const base=w.ax?0:-Math.PI/2,zo=w.ax?-w.inn:w.inn,sgnOut=w.ax?w.inn:-w.inn,LW2=FD_W-.02,[hx,hz]=P2(-FD_W/2,.16),leaf=new T.Group();
 leaf.position.set(hx,0,hz);leaf.rotation.y=base;world.add(leaf);
 const lb=(sx,sy,sz,m,px,py,pz)=>{const o=new T.Mesh(new T.BoxGeometry(sx,sy,sz),m);o.position.set(px,py,pz);o.castShadow=m!==Mf.glass;leaf.add(o);return o};
 lb(.1,FD_H-.03,.05,Mf.al,.06,FD_H/2,0);lb(.1,FD_H-.03,.05,Mf.al,LW2-.05,FD_H/2,0); // stiles
 lb(LW2-.2,.12,.05,Mf.al,LW2/2,FD_H-.08,0);lb(LW2-.2,.26,.05,Mf.al,LW2/2,.15,0);  // top rail, kick plate
 lb(LW2-.2,FD_H-.43,.02,Mf.glass,LW2/2,.28+(FD_H-.43)/2,0);                         // glass
 lb(LW2*.62,.05,.05,M.steel,LW2*.52,1.05,-zo*.055);                                 // push bar (inside)
 lb(.035,.5,.04,M.steel,LW2-.16,1.25,zo*.07);for(const e of[-1,1])lb(.03,.03,.06,M.steel,LW2-.16,1.25+e*.2,zo*.045); /* 1.25: a handle height for the 2.25 m worker */ // pull handle (outside)
 // outside: concrete landing at floor height, three steps down toward the lot, rails, a canopy with a downlight, the sign
 tb(4.2,YD,2.3,Mf.conc,0,-.3-1.15,-YD/2).receiveShadow=true;
 for(let k=0;k<3;k++){const top=-(k+1)*.3,h=YD+top;tb(3,h,.3,Mf.conc,0,-2.6-.15-k*.3,-YD+h/2).receiveShadow=true}
 for(const s of[-1,1]){const [ax2,az2]=P2(s*1.55,-2.45),[bx2,bz2]=P2(s*1.55,-3.6),y0=1,y1=1-.9,L=Math.hypot(bx2-ax2,bz2-az2,y1-y0);
  const r=new T.Mesh(new T.CylinderGeometry(.03,.03,L,8),hazM);r.position.set((ax2+bx2)/2,(y0+y1)/2,(az2+bz2)/2);
  r.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),new T.Vector3(bx2-ax2,y1-y0,bz2-az2).normalize());world.add(r);
  for(const f of[0,1]){const [px,pz]=P2(s*1.55,f?-3.6:-2.45),py=f?y1:y0;bx(.05,1,.05,hazM,px,py-.5,pz)}}
 tb(3.4,.16,1.9,Mf.al,0,-.3-.95,FD_H+.75);                                     // canopy
 {const [lx,lz]=P2(0,-1.3);const lp=new T.Mesh(new T.BoxGeometry(.5,.03,.5),lampM);lp.position.set(lx,FD_H+.66,lz);world.add(lp)}
 const sg=new T.Mesh(new T.PlaneGeometry(2.3,.43),Mf.sign);{const [sx,sz]=P2(0,-.32);sg.position.set(sx,FD_H+1.32,sz);sg.rotation.y=faceOut;world.add(sg)}
 const doorGlow=glowSprite('#ffe6b8',.9);{const [gx,gz]=P2(0,-1.2);doorGlow.position.set(gx,FD_H+.55,gz); /* was 2.6 m: a soft white blob over the sign, the 'blurry' entrance (Justin) */world.add(doorGlow)}
 // inside, on the wall beside the door: the time clock, and the card rack a step further along
 const aC=FD_W/2+.85,aR=aC+.62; // close together: the lead reaches both from one spot
 tb(.34,.44,.18,Mf.clock,aC,.3+.09,1.45);tb(.22,.025,.05,Mf.dark,aC,.3+.11,1.68);    // clock body, card slot on top
 {const f=new T.Mesh(new T.PlaneGeometry(.25,.25),Mf.face),[fx,fz]=P2(aC,.3+.181);f.position.set(fx,1.5,fz);f.rotation.y=faceIn;world.add(f)}
 const lamp=new T.Mesh(new T.BoxGeometry(.05,.03,.02),new T.MeshBasicMaterial({color:'#4a1010',toneMapped:false}));{const [qx,qz]=P2(aC+.11,.3+.185);lamp.position.set(qx,1.3,qz);lamp.rotation.y=faceIn;world.add(lamp)}
 tb(.44,.8,.03,Mf.rack,aR,.3+.015,1.38);                                                // card rack back
 const cardG=new T.BoxGeometry(w.ax?.085:.006,.16,w.ax?.006:.085);let card=null,home=null;
 for(let r=0;r<6;r++){const y=1.08+r*.12;tb(.42,.012,.05,Mf.rack,aR,.3+.04,y);           // pocket fronts
  for(const c of[-1,1]){const a=aR+c*.1,[cx,cz]=P2(a,.3+.035),m=new T.Mesh(cardG,r===3&&c>0?Mf.myCard:Mf.card);m.position.set(cx,y+.06,cz);world.add(m);
   if(r===3&&c>0){card=m;home=m.position.clone()}}}
 const [sx,sz]=P2(aC,.3+.11),slot=new T.Vector3(sx,1.69,sz);
 // keep the floor inside clear (rack stacks, the hopper): not solid for anybody
 {const [x1,z1]=P2(-2.2,.3),[x2,z2]=P2(3.4,3.6);colliders.push({minx:Math.min(x1,x2),maxx:Math.max(x1,x2),minz:Math.min(z1,z2),maxz:Math.max(z1,z2),walk:true,keep:1})}
 if(typeof entranceDecor==='function')entranceDecor({P2,faceOut},world); // lights, bench, bollards, planters, signs (entrance.js)
 return {x,z,n,t,P2,leaf,base,sgnOut,zo,open:0,card,home,slot,lamp,aC,aR,doorGlow,faceIn,faceOut}}

// ---------- the parking lot ----------
const LOT={g:null,lights:[],pools:[],key:''};
const LTM={};
function lotMats(){if(LTM.pave)return LTM;const po=k=>({polygonOffset:true,polygonOffsetFactor:-k,polygonOffsetUnits:-2*k});
 LTM.pave=outM('#5d6168',{map:paveTex,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1}); /* pushed AWAY from the camera: pulled toward it, it covered the tyres' bottoms */LTM.walk=outM('#a9aaa5',po(4));LTM.line=outM('#e6e4da',po(6));LTM.curb=outM('#b4b5b0');
 LTM.pole=mat('#4b5157',{metalness:.6,roughness:.45});LTM.head=mat('#2a2e33',{metalness:.5,roughness:.5});
 // the lamps' light on the ground: a soft round fall-off with no edge, faint and warm (Justin, Dec 19 2026: the old
 // pools were hard beige disks, and their big depth offset painted over the bottoms of the tyres)
 const pc=document.createElement('canvas');pc.width=pc.height=256;{const x=pc.getContext('2d'),gr=x.createRadialGradient(128,128,0,128,128,128);
  for(let k=0;k<=10;k++){const r=k/10;gr.addColorStop(r,'rgba(255,255,255,'+(Math.exp(-r*r*4.2)*(1-r)).toFixed(3)+')')}x.fillStyle=gr;x.fillRect(0,0,256,256)}
 LTM.pool=new T.MeshBasicMaterial({map:new T.CanvasTexture(pc),color:'#ffd6a0',transparent:true,opacity:.16,blending:T.AdditiveBlending,depthWrite:false,toneMapped:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1});
 // a soft dark patch under each car, so it sits on the lot
 LTM.under=new T.MeshBasicMaterial({map:blobTex,color:'#000',transparent:true,opacity:.6,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1});
 LTM.tire=mat('#151618',{roughness:.9});LTM.glass=mat('#141b22',{roughness:.1,metalness:.6});LTM.trim=mat('#2a2c30',{roughness:.6});
 LTM.head2=new T.MeshStandardMaterial({color:'#e8ecf0',roughness:.3});LTM.tail=new T.MeshStandardMaterial({color:'#6a1010',roughness:.4});
 LTM.paint={};LTM.g={body:new T.BoxGeometry(1.84,.62,4.5),cab:new T.BoxGeometry(1.62,.58,2.3),glass:new T.BoxGeometry(1.64,.38,2.34),
  wheel:new T.CylinderGeometry(.34,.34,.24,16).rotateZ(Math.PI/2),lamp:new T.BoxGeometry(.36,.1,.04)};
 return LTM}
const paint=c=>LTM.paint[c]||(LTM.paint[c]=mat(c,{metalness:.55,roughness:.35}));
// a plain sedan, nose along local +z; door: the side (+1 / -1 local x) whose front door is a hinged group (the lead's car)
function carModel(col,door){const L=lotMats(),g=new T.Group(),add=(geo,m,x,y,z,p)=>{const o=new T.Mesh(geo,m);o.position.set(x,y,z);o.castShadow=true;(p||g).add(o);return o};
 add(L.g.body,paint(col),0,.52,0);add(L.g.cab,paint(col),0,1.12,-.25);add(L.g.glass,L.glass,0,1.13,-.25);
 for(const sx of[-1,1])for(const sz of[-1,1])add(L.g.wheel,L.tire,sx*.86,.34,sz*1.45);
 for(const sx of[-1,1]){add(L.g.lamp,L.head2,sx*.6,.62,2.26);add(L.g.lamp,L.tail,sx*.6,.66,-2.26)}
 if(door){const h=new T.Group();h.position.set(door*.92,0,.62);g.add(h);
  add(new T.BoxGeometry(.06,.6,1.1),paint(col),door*.02,.55,-.55,h);add(new T.BoxGeometry(.04,.34,1),L.glass,door*.01,1.12,-.55,h);g.userData.door=h;g.userData.side=door}
 return g}
function buildLot(){const fr=HALL.front;LOT.lights=[];LOT.pools=[];if(!fr)return;const L=lotMats(),P2=fr.P2,YG=-YD-.025;
 const g=LOT.g=new T.Group();world.add(g);LOT.parked=[];
 // a flat patch, a0..a1 along the wall, b0..b1 out from it, UVs in world metres (7 m asphalt tile, like the yard)
 const flat=(a0,a1,b0,b1,y,m,uv)=>{const ax=Math.abs(fr.t[0])>.5,wa=Math.abs(a1-a0),wb=Math.abs(b1-b0),[cx,cz]=P2((a0+a1)/2,(b0+b1)/2);
  const p=new T.Mesh(new T.PlaneGeometry(ax?wa:wb,ax?wb:wa),m);p.rotation.x=-Math.PI/2;p.position.set(cx,y,cz);p.receiveShadow=true;
  if(uv){const a=p.geometry.attributes.position,u=p.geometry.attributes.uv;for(let k=0;k<a.count;k++)u.setXY(k,(cx+a.getX(k))/7,(-cz+a.getY(k))/7);u.needsUpdate=true}
  g.add(p);return p};
 flat(-PAVE_A,PAVE_A,LOT_B0,PAVE_B1,YG,L.pave,true); // asphalt fills the whole rectangle the lamp posts mark out (Justin, Dec 20 2026: no grass round the poles)
 flat(-2.2,2.2,-3.5,LOT_B0-1.4,YG+.004,L.walk);                         // the walkway from the lot to the steps
 for(let a=-1.5;a<=1.51;a+=.6)flat(a-.18,a+.18,ROW_A[0],ROW_A[1],YG+.008,L.line); // crosswalk through row A
 const lineAt=[];for(let k=0;k<7;k++){const a=1.6+k*STALL;if(a<=LOT_A)lineAt.push(a,-a)}
 for(const a of lineAt){if(Math.abs(a)>1.7)flat(a-.06,a+.06,ROW_A[0],ROW_A[1],YG+.008,L.line);flat(a-.06,a+.06,ROW_B[0],ROW_B[1],YG+.008,L.line)}
 for(const b of[ROW_A[0],ROW_B[1]])flat(-LOT_A+.4,LOT_A-.4,b-.06,b+.06,YG+.008,L.line);
 // lamp posts: tall poles with a head over the lot; a warm pool of light under each when it's dark
 // arm = [along the wall, out from it]: the head hangs off the pole that way, over the lot
 const lamp=(a,b,arm)=>{const [x,z]=P2(a,b),H=7.2,o=new T.Mesh(new T.CylinderGeometry(.08,.12,H,10),L.pole);o.position.set(x,YG+H/2,z);o.castShadow=true;g.add(o);
  const [hx2,hz2]=P2(a+arm[0],b+arm[1]),hd=new T.Mesh(new T.BoxGeometry(.7,.16,.7),L.head);hd.position.set(hx2,YG+H,hz2);g.add(hd);
  const am=new T.Mesh(new T.BoxGeometry(.06,.06,Math.hypot(arm[0],arm[1])+.1),L.pole);const [mx,mz]=P2(a+arm[0]/2,b+arm[1]/2);am.position.set(mx,YG+H-.02,mz);am.rotation.y=fr.faceIn+(arm[0]?Math.PI/2:0);g.add(am);
  const lit=new T.Mesh(new T.BoxGeometry(.56,.02,.56),lampM);lit.position.set(hx2,YG+H-.09,hz2);g.add(lit);LOT.lights.push(lit);
  const gl=glowSprite('#ffd7a0',1.4);gl.position.set(hx2,YG+H-.3,hz2);g.add(gl);LOT.lights.push(gl);
  const pl=new T.Mesh(new T.PlaneGeometry(12,12),L.pool);pl.rotation.x=-Math.PI/2;pl.position.set(hx2,YG+.006,hz2);g.add(pl);LOT.pools.push(pl)};
 // Justin, Dec 20 2026: the poles stood in the stalls; now they're all outside the parking spaces: on the grass past both
 // ends of the stall rows (LOT_END, beside each row's middle), along the lot's far edge behind row B, on the strip
 // between the building and row A, and the one beside the walkway. None in a stall, the aisle, the crosswalk, the
 // walkway or the lead's walk from his car.
 for(const s of[-1,1]){lamp(s*LOT_END,(ROW_A[0]+ROW_A[1])/2,[-s*.9,0]);lamp(s*LOT_END,(ROW_B[0]+ROW_B[1])/2,[-s*.9,0]);
  lamp(s*9,-27.6,[0,.9]);lamp(s*9,LOT_B0-.6,[0,-.9])}
 lamp(-3.2,-4.4,[0,0]);
 {const [px,pz]=P2(0,-2.2),pl=new T.Mesh(new T.PlaneGeometry(6,6),L.pool);pl.rotation.x=-Math.PI/2;pl.position.set(px,.012,pz);g.add(pl);LOT.pools.push(pl);LOT.lights.push(fr.doorGlow)} // under the canopy (on the landing)
 // parked cars (seeded: the same every time), the lead's in its stall, the stall beside it and the crosswalk kept clear
 let sd=7;const r=()=>{sd=(sd*16807)%2147483647;return (sd-1)/2147483646};
 const COLS=['#2b3440','#8a8f96','#7a1f1f','#e6e6e2','#1f3b5c','#3b4a3a','#c9c9c4','#121417','#5a4632'];
 const rot=Math.atan2(fr.n[0],fr.n[1]),lx=[Math.cos(rot),-Math.sin(rot)],side=lx[0]*fr.t[0]+lx[1]*fr.t[1]>0?1:-1;
 const park=(a,b,col,door)=>{const c=carModel(col,door),[x,z]=P2(a,b);c.position.set(x,YG,z);c.rotation.y=rot;g.add(c);return c};
 for(const row of[ROW_A,ROW_B])for(let k=0;k<6;k++)for(const s of[-1,1]){const a=s*(1.6+STALL/2+k*STALL),b=(row[0]+row[1])/2;
  if(row===ROW_B&&Math.abs(a-MY_STALL[0])<STALL*1.6&&a>=MY_STALL[0]-.1)continue; // the lead's stall and the one toward the door
  if(row===ROW_B&&Math.abs(a-MY_STALL[0])<.1)continue;
  if(r()<.5){const c=park(a,b,COLS[Math.floor(r()*COLS.length)]);LOT.parked.push({c,k:Math.floor(r()*99),flip:r()<.35})}}
 const my=park(MY_STALL[0],MY_STALL[1],'#3f5f7a',side);
 LOT.car=my;LOT.carSide=side;LOT.lx=lx;my.userData.doorK=-side;carFit();carsFit();
 lotLights(null)}
// lamps and light pools on when it's dark (setDay calls this with how much daylight there is, 0..1)
// ---------- the lead's car: the SUV from the car pack (Justin, Dec 19 2026) ----------
// models/car.glb.js (tools/make-car.bat; "Generic passenger car pack" by Comrade1280, CC-BY 4.0, in the Credits) holds
// it facing +z, its driver's door ('DoorL', hinged at its front edge) on its +x side, in real metres. It's scaled up
// like the 2.25 m worker (CAR_K) and put in place of the lead's box car, turned round (backed in) if the door side
// has to face the other way. The model is a shell, so a dark cabin (floor, seats, dash, inner panels) goes inside.
// The Exiting Car clip starts with him on the driver's seat: CAR_SEAT is where his root stands then (car metres).
const CAR={tried:false,scene:null};
const CAR_K=GLB_H/1.8,CAR_SEAT=[.42,.2],CAR_OPEN=1.2;
function carStart(){if(CAR.tried)return;CAR.tried=true;if(!window.CAR_GLB_B64||!T.GLTFLoader)return;
 new T.GLTFLoader().parse(b64buf(window.CAR_GLB_B64),'',g=>{CAR.scene=g.scene;g.scene.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;o.userData.shared=true}});carFit()},
  e=>console.warn('Shift Lead: models/car.glb did not load',e))}
function carFit(){carStart();const c=LOT.car;if(!c||!CAR.scene||c.userData.glb)return;
 const m=CAR.scene.clone(true);m.scale.setScalar(CAR_K);const turn=new T.Group();turn.rotation.y=LOT.carSide>0?0:Math.PI;turn.add(m);
 const dk=mat('#1b1d20',{roughness:.92}),box=(w,h,d,x,y,z,p)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),dk);o.position.set(x,y,z);(p||m).add(o);return o};
 box(1.7,.04,3.2,0,.33,-.45);                                     // floor
 for(const sx of[-1,1]){box(.5,.14,.52,sx*.42,.66,.36);box(.5,.62,.1,sx*.42,.98,.06).rotation.x=-.18} // front seats
 box(1.55,.14,.5,0,.66,-.85);box(1.55,.6,.1,0,.98,-1.12).rotation.x=-.15;                               // back seat
 box(1.7,.3,.35,0,.92,1.02);box(.04,.62,3.4,-.88,.68,-.4);                                             // dash, the far side's inside
 const door=m.getObjectByName('DoorL');if(door){const p=box(.02,.56,.96,.2,.73,-.57,door);p.material=mat('#08090b',{roughness:.6})} /* near-black: the cabin's #1b1d20 read as a grey slab under the lot lamp (Justin) */                    // the door's inside (well in from its skin: at .34 it poked out and showed grey)
 c.children.forEach(o=>o.visible=false);c.add(turn);c.userData.glb=m;c.userData.turn=turn;carShadow(c,m);
 if(door){c.userData.door=door;c.userData.doorK=-1}}
// ---------- the other parked cars: the pack's 9 other vehicles (Justin, Dec 19 2026) ----------
// models/cars.glb.js (tools/make-cars.bat) holds them as groups (Compact, Coupe, Hatchback, Minivan, Offroad, Pickup,
// Sedan, Sport, Wagon), each facing +z, wheels on y 0. Each parked box car (LOT.parked, seeded) gets one of them, some
// backed in; the box cars stay as the fallback when the file isn't there.
const CARS={tried:false,list:null};
function carsStart(){if(CARS.tried)return;CARS.tried=true;if(!window.CARS_GLB_B64||!T.GLTFLoader)return;
 new T.GLTFLoader().parse(b64buf(window.CARS_GLB_B64),'',g=>{ /* each vehicle by its name: the file's top is one group holding all nine (taken whole, every parked car was all nine on top of each other) */
  const L=['Compact','Coupe','Hatchback','Minivan','Offroad','Pickup','Sedan','Sport','Wagon'].map(n=>g.scene.getObjectByName(n)).filter(Boolean).map(o=>{o.parent&&o.parent.remove(o);o.position.set(0,0,0);return o});
  L.forEach(o=>o.traverse(q=>{if(q.isMesh){q.castShadow=true;q.receiveShadow=true;q.userData.shared=true}}));CARS.list=L;carsFit()},
  e=>console.warn('Shift Lead: models/cars.glb did not load',e))}
function carsFit(){carsStart();if(!CARS.list||!CARS.list.length||!LOT.parked)return;
 LOT.parked.forEach((p,i)=>{if(p.c.userData.glb)return;const m=CARS.list[(i+LOT.parked[0].k)%CARS.list.length].clone(true); /* each one a different model, round the list */m.scale.setScalar(CAR_K);m.rotation.y=p.flip?Math.PI:0;
  p.c.children.forEach(o=>o.visible=false);p.c.add(m);p.c.userData.glb=m;carShadow(p.c,m)})}
// the dark patch under a car model, sized to it (its own box, car-local)
// The whole chain's world matrices are brought up to date first: Box3.setFromObject only refreshes the model itself, so
// the lead's car (model inside a 'turn' group nobody had updated yet) got its box at the world's origin, and its patch
// lay as a big black blob in the middle of the hall floor (Justin, Dec 20 2026: "a black circle in the middle of the floor").
function carShadow(c,m){c.updateWorldMatrix(true,true);const b=new T.Box3().setFromObject(m),s=b.getSize(new T.Vector3());
 const q=new T.Mesh(new T.PlaneGeometry(1,1),lotMats().under);q.rotation.x=-Math.PI/2;q.scale.set(s.x*1.15,s.z*1.15,1); /* (the box is world-aligned: the lot's rows run along a wall) */
 const ctr=b.getCenter(new T.Vector3());q.position.set(ctr.x,b.min.y+.004,ctr.z);LOT.g.add(q)}
// a point in the car's own metres (x = toward its driver's door, z = forward) in the world
function carPt(x,y,z){const g=LOT.car.userData.glb;g.updateWorldMatrix(true,false);return g.localToWorld(new T.Vector3(x,y,z))}
function carYaw(){const a=carPt(0,0,0),b=carPt(0,0,1);return Math.atan2(b.x-a.x,b.z-a.z)} // the way the car's nose points, in the world
function lotLights(day){if(day!==null)LOT.day=day;const on=(LOT.day===undefined?1:LOT.day)<.45;
 LOT.lights.forEach(l=>{l.visible=on});LOT.pools.forEach(p=>{p.visible=on})}

// ---------- sounds (Web Audio, made here like the rest) ----------
const sfxOK=()=>AUD.ctx&&AUD.ctx.state==='running'&&AUD.noise;
function iNoise(t,type,f,q,v,dec){const c=AUD.ctx,s=c.createBufferSource(),fl=c.createBiquadFilter(),g=c.createGain();s.buffer=AUD.noise;fl.type=type;fl.frequency.value=f;fl.Q.value=q;
 g.gain.setValueAtTime(v,t);g.gain.exponentialRampToValueAtTime(.0005,t+dec);s.connect(fl);fl.connect(g);g.connect(AUD.sfx);s.start(t,Math.random()*1.5);s.stop(t+dec+.05)}
function iTone(t,type,f0,f1,v,dec){const c=AUD.ctx,o=c.createOscillator(),g=c.createGain();o.type=type;o.frequency.setValueAtTime(f0,t);if(f1)o.frequency.exponentialRampToValueAtTime(f1,t+dec*.8);
 g.gain.setValueAtTime(v,t);g.gain.exponentialRampToValueAtTime(.0005,t+dec);o.connect(g);g.connect(AUD.sfx);o.start(t);o.stop(t+dec+.05)}
// the punch: a sharp "ka" as the card trips the switch, then the heavy "CHUNK" of the stamp, with a metal ring after it
function punchSound(){if(!sfxOK())return;const t=AUD.ctx.currentTime+.01;
 iNoise(t,'highpass',2600,.7,.4,.035);iTone(t,'square',1900,950,.07,.045);
 const t2=t+.12;iTone(t2,'sine',160,46,1,.3);iNoise(t2,'lowpass',750,1,.9,.17);iNoise(t2,'bandpass',2300,5,.4,.12);
 iTone(t2,'triangle',1320,1270,.14,.45);iTone(t2,'triangle',2040,2010,.07,.3)}
function carDoorSound(shut){if(!sfxOK())return;const t=AUD.ctx.currentTime+.01;
 if(shut){iTone(t,'sine',120,48,.7,.25);iNoise(t,'lowpass',520,1,.6,.14);iNoise(t,'bandpass',1700,4,.15,.07)}
 else{iNoise(t,'highpass',2200,1,.18,.04);iTone(t+.03,'sine',220,140,.12,.1)}}
function doorLatch(){if(!sfxOK())return;const t=AUD.ctx.currentTime+.01;iNoise(t,'bandpass',3200,6,.2,.04);iTone(t+.02,'triangle',900,700,.06,.08)}
function stepSound(inside){if(!sfxOK())return;const t=AUD.ctx.currentTime;iNoise(t,'bandpass',inside?1300:850+Math.random()*400,1.1,inside?.09:.11,.07)}
// the line humming through the wall: low motor hum and a soft mechanical rush, muffled outside, clearer once inside
function humStart(){if(!sfxOK()||INTRO.hum)return;const c=AUD.ctx,g=c.createGain(),lp=c.createBiquadFilter();g.gain.value=0;lp.type='lowpass';lp.frequency.value=200;lp.connect(g);g.connect(AUD.sfx);
 const s=c.createBufferSource();s.buffer=AUD.noise;s.loop=true;const ng=c.createGain();ng.gain.value=.55;s.connect(ng);ng.connect(lp);s.start();const src=[s];
 for(const [f,v] of[[60,.3],[120,.2],[180,.06],[94,.05]]){const o=c.createOscillator();o.frequency.value=f;const og=c.createGain();og.gain.value=v;o.connect(og);og.connect(lp);o.start();src.push(o)}
 const lfo=c.createOscillator(),lg=c.createGain();lfo.frequency.value=2.3;lg.gain.value=.12;lfo.connect(lg);lg.connect(ng.gain);lfo.start();src.push(lfo); // a slow chug
 INTRO.hum={g,lp,src}}
function humSet(v,f){const h=INTRO.hum;if(!h)return;const t=AUD.ctx.currentTime;h.g.gain.setTargetAtTime(v,t,.25);h.lp.frequency.setTargetAtTime(f,t,.3)}
function humStop(fade){const h=INTRO.hum;if(!h)return;INTRO.hum=null;const t=AUD.ctx.currentTime;h.g.gain.setTargetAtTime(0,t,fade/3);h.src.forEach(s=>{try{s.stop(t+fade+.2)}catch(e){}})}

// ---------- the scene ----------
const _iv=new T.Vector3(),_iv2=new T.Vector3();
const FV=(a,b,y)=>{const [x,z]=HALL.front.P2(a,b);return new T.Vector3(x,y,z)};
function introPlay(then){const fr=HALL.front;if(!fr||!LOT.car){then();return}
 audStart();if(typeof duck==='function')duck(true);humStart();
 INTRO.on=true;INTRO.t=0;INTRO.ph='wide';INTRO.pt=0;INTRO.then=then;INTRO.inside=0;INTRO.h=17.8; /* night shift (Dec 20 2026): just after sunset, was 5.42 (before dawn) */INTRO.shake=0;INTRO.camP=null;INTRO.punched=false;
 INTRO.exp=INTRO.exp||ren.toneMappingExposure;INTRO.sun=INTRO.sun||sun.intensity;
 if(MG.on)mgClose();$('ov').hidden=true;togglePanels(false);if(document.pointerLockElement)document.exitPointerLock();
 CREW.cw.m.visible=CREW.hp.m.visible=false;
 // they climb out behind the open door (between it and the car's middle), so the door never swings through them
 const car=LOT.car,lx=LOT.lx,s=LOT.carSide,ex=car.position.x+lx[0]*s*1.25-fr.n[0]*.35,ez=car.position.z+lx[1]*s*1.25-fr.n[1]*.35;
 INTRO.exit=[ex,ez];INTRO.seat=[car.position.x+lx[0]*s*.42,car.position.z+lx[1]*s*.42]; // sitting in the driver's seat for the wide shot
 INTRO.w={x:ex,z:ez,y:-YD-.025-.45,face:Math.atan2(lx[0]*s,lx[1]*s),hd:Math.atan2(lx[0]*s,lx[1]*s),walk:0,v:1.45,path:null,k:0};
 carFit();INTRO.dOpen=INTRO.dShut=INTRO.os=0;INTRO.clipCar=!!(car.userData.glb&&hasClip(player,'exitcar'));
 if(INTRO.clipCar){const p=carPt(CAR_SEAT[0],0,CAR_SEAT[1]),f=carYaw();Object.assign(INTRO.w,{x:p.x,z:p.z,y:-YD-.025,face:f,hd:f})}
 car.userData.door.rotation.y=0;fr.open=0;fr.leaf.rotation.y=fr.base;fr.card.position.copy(fr.home);
 const st=$('stage');document.body.classList.add('cinema');
 let cn=$('cine');if(!cn){cn=document.createElement('div');cn.id='cine';cn.className='cine';
  cn.innerHTML='<div class="cb t"></div><div class="cb b"></div><div class="cap" id="cineCap"></div><button class="skip" id="cineSkip">Skip <kbd>Space</kbd></button><div class="cf" id="cineFade"></div>';
  st.appendChild(cn);$('cineSkip').onclick=()=>introSkip()}
 cn.hidden=false;$('cineSkip').hidden=!INTRO.seen;$('cineCap').innerHTML=`5:52 PM<small>Shift ${S.shift}</small>`;$('cineCap').classList.remove('show');
 const f=$('cineFade');f.style.transition='none';f.style.opacity=1;void f.offsetWidth;f.style.transition='';f.style.opacity=0;
 setTimeout(()=>{if(INTRO.on)$('cineCap').classList.add('show')},700)}
// the entrance steps (buildFrontDoor: landing at 0 out to b -2.6, three .3 m treads, the yard at YG): footfalls for
// stepAlong (plant.js), q = -b so it falls as he climbs; ankles land ST_BACK short of each tread's middle, like the crossover stairs
let ENT_F=null;
function entranceStep(x,z){const fr=HALL.front;if(!fr)return null;const YG=-YD-.025;
 if(!ENT_F){ENT_F=[[4.05,YG],[3.75,YG]];for(let k=2;k>=0;k--)ENT_F.push([2.75+k*.3+ST_BACK,-(k+1)*.3]);ENT_F.push([2.55,0],[2.25,0],[1.95,0])} // every footfall .3 apart: the clip's step
 const b=(x-fr.x)*fr.n[0]+(z-fr.z)*fr.n[1],a=(x-fr.x)*fr.n[1]-(z-fr.z)*fr.n[0],q=-b,F=ENT_F,q0=(F[0][0]+F[1][0])/2,q1=(F[F.length-2][0]+F[F.length-1][0])/2;
 if(Math.abs(a)>1.5||q>q0||q<q1)return null;
 return stepAlong(F,q,Math.max(0,Math.min(1,Math.min(q0-q,q-q1)/.3)))}
// walk w along its path of [x,z,y] points (height eased along each leg: up the steps)
function iWalk(w,dt){let left=w.v*dt;
 while(left>0&&w.path&&w.k<w.path.length){const p=w.path[w.k],dx=p[0]-w.x,dz=p[1]-w.z,d=Math.hypot(dx,dz);
  if(d<=left){w.x=p[0];w.z=p[1];w.y=p[2];left-=d;w.k++}
  else{const f=left/d;w.x+=dx*f;w.z+=dz*f;w.y+=(p[2]-w.y)*f;w.hd=Math.atan2(dx,dz);left=0}}
 w.walk+=dt*w.v*2.6;const ph=Math.sin(w.walk)>0;if(ph!==INTRO.stepS){INTRO.stepS=ph;stepSound(INTRO.inside>.5)}
 return !w.path||w.k>=w.path.length}
function iFace(w,dt){if(w.hd===undefined)return;let da=w.hd-w.face;da=Math.atan2(Math.sin(da),Math.cos(da));w.face+=da*Math.min(1,dt*7)}
const ease=e=>e<0?0:e>1?1:e*e*(3-2*e);
function introTick(dt){if(!INTRO.on)return;const fr=HALL.front,w=INTRO.w,u=player.userData,YG=-YD-.025;
 INTRO.t+=dt;INTRO.pt+=dt;const pt=INTRO.pt;INTRO.h=Math.min(17.98,INTRO.h+dt*.006);let mode='stand',reach=null;
 const next=ph=>{INTRO.ph=ph;INTRO.pt=0};
 if(INTRO.ph==='wide'){if(!INTRO.clipCar){w.x=INTRO.seat[0];w.z=INTRO.seat[1];w.y=YG-.5}if(pt>4.6){next('car');if(!INTRO.clipCar){w.x=INTRO.exit[0];w.z=INTRO.exit[1]}}}
 // with the car model and the Exiting Car clip (Justin, Dec 19 2026): the door swings open, he climbs out (the clip moves
 // him), then steps on away from the car while the door swings shut, and walks to the building
 else if(INTRO.ph==='car'&&INTRO.clipCar){const d=LOT.car.userData.door,D=player.userData.glb.A.exitcar.a.getClip().duration;
  if(pt<.15&&!INTRO.dOpen){INTRO.dOpen=1;carDoorSound(false)}
  // the clip's own end swings the door shut with his left hand (about 3.5 to 4.5 s into it): the door closes with it, once (Justin, Dec 19 2026: it used to shut again after a walk back to it)
  const cs=pt-.45-3.5;d.rotation.y=-ease(pt/.8)*CAR_OPEN*(1-ease(cs/.95));w.y=YG;
  if(cs>.85&&!INTRO.dShut){INTRO.dShut=1;carDoorSound(true)}
  if(pt>=.45+D){const G=player.userData.glb,hp=G.B.hips.getWorldPosition(new T.Vector3()),f=new T.Vector3(0,0,1).applyQuaternion(G.B.hips.getWorldQuaternion(new T.Quaternion()));
   w.x=hp.x;w.z=hp.z;w.face=w.hd=Math.atan2(f.x,f.z);glbSnap(player,'idle');next('out');INTRO.os=3}}
 // he shuts the door himself (Justin, Dec 19 2026: it swung shut on its own): a step over to its free edge, a hand on
 // it, a shove, and it swings closed with a thunk as his hand comes away
 else if(INTRO.ph==='out'){const d=LOT.car.userData.door;d.updateWorldMatrix(true,false);const E=d.localToWorld(new T.Vector3(.4,.9,-1.02));
  if(!INTRO.os){const dx=w.x-E.x,dz=w.z-E.z,l=Math.hypot(dx,dz)||1;w.path=[[E.x+dx/l*.62,E.z+dz/l*.62,YG]];w.k=0;w.v=.9;INTRO.os=1;INTRO.ot=0}
  if(INTRO.os===1){mode='walk';if(iWalk(w,dt)||pt>1.6)INTRO.os=2}
  let go=INTRO.os===3;
  if(INTRO.os===2){const q=INTRO.ot+=dt;w.hd=Math.atan2(E.x-w.x,E.z-w.z);
   reach={p:E,w:q<.35?ease(q/.35):q<.7?1:1-ease((q-.7)/.3)};d.rotation.y=-CAR_OPEN*(1-ease((q-.38)/.5));
   if(q>.86&&!INTRO.dShut){INTRO.dShut=1;carDoorSound(true)}
   go=q>1.15}
  if(go){d.rotation.y=0;INTRO.dOpen=INTRO.dShut=0;INTRO.os=0;next('lot');w.v=1.45;
   w.path=[[w.x+fr.n[0]*3.6,w.z+fr.n[1]*3.6,YG],FV(-.2,-15.5,0),FV(0,-8,0),FV(0,-3.85,0),FV(0,-2.6,0),FV(.35,-.3,0)].map((p,k)=>k===0?p:[p.x,p.z,k>=4?0:YG]);w.k=0}}
 else if(INTRO.ph==='car'){const d=LOT.car.userData.door,s=LOT.carSide;
  if(pt<.15&&!INTRO.dOpen){INTRO.dOpen=1;carDoorSound(false)}
  const open=ease(pt/.6)*(pt<2.3?1:1-ease((pt-2.3)/.35));d.rotation.y=LOT.car.userData.doorK*open*1.05;
  // climbing out: ducked under the door frame, a step out from the car, standing up straight. Feet always on the
  // ground (Justin, Dec 19 2026: lowering him sank the loaded worker's legs into the lot, since only his back bends)
  const e=ease((pt-.5)/1.3),lx=LOT.lx,s2=LOT.carSide,back=.45*(1-ease((pt-.4)/1));
  w.x=INTRO.exit[0]-lx[0]*s2*back;w.z=INTRO.exit[1]-lx[1]*s2*back;w.y=YG;u.bend=.7*(1-e);if(back>.02&&pt>.4)mode='walk';
  if(pt>2.62&&!INTRO.dShut){INTRO.dShut=1;carDoorSound(true)}
  if(pt>2.9){INTRO.dOpen=INTRO.dShut=0;next('lot');w.y=YG;
   w.path=[[w.x+fr.n[0]*3.6,w.z+fr.n[1]*3.6,YG],FV(-.2,-15.5,0),FV(0,-8,0),FV(0,-3.85,0),FV(0,-2.6,0),FV(.35,-.3,0)].map((p,k)=>k===0?p:[p.x,p.z,k>=4?0:YG]);w.k=0}}
 else if(INTRO.ph==='lot'){mode='walk';const done=iWalk(w,dt);
  // up the entrance steps foot on each tread (Justin, Dec 19 2026: he used to glide up a ramp, feet off the steps)
  const g=w.stair=entranceStep(w.x,w.z);if(g){w.y=g.y;w.v=Math.min(1.45,Math.max(.5,g.v))}else w.v=1.45;
  if(done){w.stair=null;w.y=0;next('door');w.hd=fr.faceIn}}
 else if(INTRO.ph==='door'){ // reach for the pull handle and swing the door in
  fr.leaf.updateMatrixWorld(true);const hand=fr.leaf.localToWorld(_iv.set(FD_W-.18,1.25,fr.zo*.1)); // the pull handle, outside
  fr.open=ease((pt-.45)/.9)*.95;reach={p:hand,w:Math.min(1,pt/.4)*(pt<.75?1:Math.max(0,1-(pt-.75)/.2)) /* lets go as the door swings away (it used to reach on into the air) */};
  if(pt>.4&&!INTRO.latch){INTRO.latch=1;doorLatch()}
  if(pt>1.25){INTRO.latch=0;next('in');w.path=[[...fr.P2(.3,.9),0],[...fr.P2(.9,1.6),0],[...fr.P2((fr.aC+fr.aR)/2,1.3),0],[...fr.P2((fr.aC+fr.aR)/2,.8),0]];w.k=0;w.v=1.3}} /* wide of the open leaf, along the wall well off it, then square up to the clock (Justin: his arm went through the wall at the corner) */
 else if(INTRO.ph==='in'){mode='walk';const done=iWalk(w,dt);
  const b=(w.x-fr.x)*fr.n[0]+(w.z-fr.z)*fr.n[1];INTRO.inside=Math.max(INTRO.inside,ease((b+.2)/1.2));
  if(b>1.6)fr.open=Math.max(0,fr.open-dt*.9);
  if(done){next('punch');w.hd=fr.faceOut}}
 else if(INTRO.ph==='punch'){fr.open=Math.max(0,fr.open-dt*.9);
  // card: rack -> hand -> above the slot -> down into it (ka-CHUNK) -> out -> back in the rack
  const H=fr.home,S2=fr.slot,up=_iv2.copy(S2).add(new T.Vector3(0,.13,0)),cp=fr.card.position;
  if(pt<.85)cp.copy(H);
  else if(pt<1.6)cp.lerpVectors(H,up,ease((pt-.85)/.75));
  else if(pt<1.85)cp.lerpVectors(up,S2,ease((pt-1.6)/.25));
  else if(pt<2.6)cp.copy(S2);
  else if(pt<2.85)cp.lerpVectors(S2,up,ease((pt-2.6)/.25));
  else if(pt<3.55)cp.lerpVectors(up,H,ease((pt-2.85)/.7));
  else cp.copy(H);
  if(pt>=1.85&&!INTRO.punched){INTRO.punched=true;punchSound();INTRO.shake=.3;fr.lamp.material.color.set('#ff3b2f')}
  if(pt>2.6)fr.lamp.material.color.set('#4a1010');
  const wgt=pt<.2?0:pt<.75?ease((pt-.2)/.55):pt<3.55?1:1-ease((pt-3.55)/.75); // (the arm eases back down: it used to drop in .4 s)
  reach={p:_iv.copy(cp).add(new T.Vector3(0,.04,0)).addScaledVector(new T.Vector3(fr.n[0],0,fr.n[1]),.04),w:wgt};
  if(pt>2.2&&INTRO.hum)humStop(3);
  if(pt>3.75&&!INTRO.fading){INTRO.fading=1;$('cineFade').style.opacity=1}
  if(pt>4.3){introFinish();return}}
 iFace(w,dt);poseMan(player,w,mode);
 if(INTRO.clipCar&&(INTRO.ph==='wide'||INTRO.ph==='car')){u.clip='exitcar';u.clipT=INTRO.ph==='wide'?0:Math.max(0,Math.min(1,(pt-.45)/u.glb.A.exitcar.a.getClip().duration))}
 else if(INTRO.ph==='car')u.bend=.7*(1-ease((INTRO.pt-.5)/1.3));
 if(reach&&reach.w>0){if(!INTRO.side){player.updateMatrixWorld(true);const lx=u.body.worldToLocal(reach.p.clone()).x;INTRO.side=INTRO.ph==='door'?(lx>0?-1:1):(lx>0?1:-1)} /* the door handle: the near hand (the loaded worker's +x is his left) */handIK(player,INTRO.side,reach.p,reach.w)}else INTRO.side=0;
 fr.leaf.rotation.y=fr.base-fr.sgnOut*fr.open*FD_ANG;
 P.x=w.x;P.z=w.z;P.y=Math.max(0,w.y);P.face=w.face;
 // darkness outside: lower exposure and a dimmer overhead light until the lead is through the door
 const k=INTRO.inside;ren.toneMappingExposure=INTRO.exp*(.5+.5*k);sun.intensity=INTRO.sun*(.28+.72*k);
 // the hum: muffled through the wall outside, louder as they get close, clearer with the door open / once inside
 if(INTRO.hum){const d=Math.hypot(w.x-fr.x,w.z-fr.z),open=Math.max(fr.open,k);humSet(.03+.05*Math.max(0,1-d/30)+.07*open,200+700*open)}
 if(INTRO.shake>0)INTRO.shake=Math.max(0,INTRO.shake-dt)}
// the camera for each part of the scene (render.js calls this after its own camera, while the scene plays)
function introCam(){const fr=HALL.front,w=INTRO.w,ph=INTRO.ph,pt=INTRO.pt;let p,l,smooth=false;
 if(ph==='wide'){const e=ease(pt/4.6);p=FV(12-2.5*e,-26.5+2*e,5-1.1*e);l=FV(-4,-13-3*e,.3)}
 else if((ph==='car'||ph==='out')&&INTRO.clipCar){p=carPt(3.7,1.25,3.3);l=carPt(1.1,.85,-.2)} // the door side, from in front of it
 else if(ph==='car'){p=FV(MY_STALL[0]+4.3,MY_STALL[1]-3.9,-.15);l=FV(MY_STALL[0]+1.3,MY_STALL[1]+.6,-.35)}
 else if(ph==='lot'){const f=[Math.sin(w.face),Math.cos(w.face)],rt=[f[1],-f[0]];
  p=new T.Vector3(w.x-f[0]*3.6+rt[0]*1.1,w.y+1.75,w.z-f[1]*3.6+rt[1]*1.1);l=new T.Vector3(w.x+f[0]*3,w.y+1.2,w.z+f[1]*3);smooth=true}
 else if(ph==='door'||(ph==='in'&&w.k<3)){p=FV(1.5,3.6,1.75);l=FV(-.1,-.6,1.3)}
 else{p=FV(fr.aR+1.9,.9,1.75);l=FV(fr.aC+.2,.45,1.4)} // from the card rack's side, out in front of him (Justin, Dec 19 2026: from behind his shoulder the reaching arm looked like it cut through the vest; here both arms, the rack and the clock show)
 if(smooth&&INTRO.camP){INTRO.camP.lerp(p,.06);INTRO.camL.lerp(l,.08)}else{INTRO.camP=p.clone();INTRO.camL=l.clone()}
 cam.position.copy(INTRO.camP);if(INTRO.shake>0){const s=INTRO.shake*.05;cam.position.x+=(Math.random()-.5)*s;cam.position.y+=(Math.random()-.5)*s}
 cam.lookAt(INTRO.camL);if(ph==='wide'&&!INTRO.clipCar)player.visible=false} // (the box car: his head would poke through its roof; in the SUV he sits in the driver's seat) // in the car for the wide shot: not shown (the tall worker's head would poke through the roof)
// the end (punched in, or skipped): put everything back and start the shift; the lead stands at the clock, facing the floor
function introFinish(){if(!INTRO.on)return;const fr=HALL.front;INTRO.on=false;INTRO.fading=0;INTRO.punched=false;
 try{localStorage.setItem(INKEY,'1')}catch(e){}INTRO.seen=true;
 ren.toneMappingExposure=INTRO.exp;sun.intensity=INTRO.sun;humStop(1.5);if(typeof duck==='function')duck(false);
 fr.open=0;fr.leaf.rotation.y=fr.base;fr.card.position.copy(fr.home);fr.lamp.material.color.set('#4a1010');LOT.car.userData.door.rotation.y=0;
 player.userData.bend=0;if(typeof resetArms==='function')resetArms();
 document.body.classList.remove('cinema');$('cine').hidden=true;$('cineFade').style.opacity=0;
 const then=INTRO.then;INTRO.then=null;if(then)then();
 const [sx,sz]=fr.P2((fr.aC+fr.aR)/2,1.05);P.x=sx;P.z=sz;P.y=0;P.vy=0;if(hits(P.x,P.z,0))placePlayer(sx,sz,false);
 C.yaw=Math.atan2(-fr.n[0],-fr.n[1]);C.pitch=.12;P.face=C.yaw+Math.PI;C.cur=C.dist;
 stage.focus();lockMouse()}
function introSkip(){if(INTRO.on&&INTRO.seen)introFinish()}
// clocking in: the scene, then the shift (main.js / pause.js call this instead of start())
function clockIn(){titleEnd();if(typeof fkEnd==='function')fkEnd();introPlay(start)} // (fkEnd: a forklift driver's truck goes back to the AI until the next shift starts: fkplay.js)
// the start screen (Justin, Dec 19 2026): on page load the start-game card sits over a slow aerial drift above the
// parking lot, the building behind it; ends when you clock in (any Start / Clock In / New Game / Load Game)
const TITLE={on:false};
function titleStart(){TITLE.on=true;document.body.classList.add('title')}
function titleEnd(){if(!TITLE.on)return;TITLE.on=false;TITLE.sky=false;OUT.h=null; /* setDay paints the normal sky again */
document.body.classList.remove('title')}
// Justin, Dec 19 2026: lower and aimed at the building (more factory, less lot), at sunrise: TITLE_H is the clock
// hour the sky shows (render.js hourNow), and the sun is held low in the sky just right of the building so it's in shot
// (the real 6 AM sun is off to the side, behind the camera). Clocking in hands the sky back to the shift clock.
const TITLE_H=6.3, /* a little later than 6.15: a lighter, still warm dawn sky (Justin: brighter) */TITLE_SUN={yaw:.42,el:.135};
// the start screen's own sunrise sky (Justin, Dec 19 2026: "more vibrant, more yellow orange", the dawn read grey): a warm
// yellow-orange horizon into peach, then blue overhead. Painted once after setDay has run for TITLE_H (setDay skips
// repaints while the hour stays put); titleEnd hands the sky back to setDay.
const TSKY=[[0,new T.Color('#ffb03a')],[.12,new T.Color('#ff9a52')],[.32,new T.Color('#f0a28a')],[.6,new T.Color('#7f8fc4')],[1,new T.Color('#3c66b8')]];
function titleSky(){if(TITLE.sky||OUT.h!==TITLE_H)return;TITLE.sky=true;
 const col=domeG.attributes.color,p=domeG.attributes.position,c=new T.Color(),gnd=new T.Color('#5a4a3a');
 for(let k=0;k<p.count;k++){const y=p.getY(k)/DOME;
  if(y<0)c.copy(TSKY[0][1]).lerp(gnd,Math.min(1,-y*4));
  else{let j=0;while(j<TSKY.length-2&&y>TSKY[j+1][0])j++;const [y0,a]=TSKY[j],[y1,b]=TSKY[j+1];c.copy(a).lerp(b,Math.min(1,(y-y0)/(y1-y0)))}
  col.setXYZ(k,c.r,c.g,c.b)}
 col.needsUpdate=true;scene.background.set('#ffb03a');scene.fog.color.set('#e8a66e')} // warm haze on the far hills
function titleCam(){const fr=HALL.front;if(!fr)return;
 const t=performance.now()/1000,a=Math.sin(t*.13)*.45; // pans side to side out over the lot, easing round at each end and straight back (about 48 s a round trip; Justin: it used to seem to stop at the left, at .045 it took 2.3 min)
 const p=FV(Math.sin(a)*16,-29+Math.abs(Math.sin(a))*2,13) /* inside the trees' 30 m keep-off round the lot */,l=FV(Math.sin(a)*-4,4,5.5);
 cam.position.copy(p);cam.lookAt(l);
 // the sun: just above the tree line, a little right of where the camera looks
 const dx=l.x-p.x,dz=l.z-p.z,yw=Math.atan2(dx,dz)-TITLE_SUN.yaw,ce=Math.cos(TITLE_SUN.el);
 sunDisc.position.set(Math.sin(yw)*ce,Math.sin(TITLE_SUN.el),Math.cos(yw)*ce).multiplyScalar(430);sunDisc.visible=true;
 titleSky();
 sunDisc.material.color.setRGB(1.45,.66,.1); // a bright orange rising sun (much brighter than this washes out to cream through the tone mapping); setDay sets the normal colour back once the hour moves
 // (no glow halos round it: Justin, Dec 19 2026, took the two rings out; just the bright disc)
}
// keys while it plays: nothing reaches the game; Space / Enter / Esc skip (once you've seen it)
addEventListener('keydown',e=>{if(!INTRO.on)return;e.preventDefault();e.stopImmediatePropagation();
 if(!e.repeat&&(e.key===' '||e.key==='Enter'||e.key==='Escape'))introSkip()},true);
