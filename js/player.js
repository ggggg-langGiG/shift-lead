// Shift Lead 5/7: the lead (player model), collisions, camera, keyboard/mouse input, click-to-inspect, walking
// player: the lead (the worker figure and its rig are in people.js: personModel)
const player=personModel({vest:'#ff7a1a',hat:'#ffc21a',shirt:'#2c3e5c',pants:'#3d5c8c'});
scene.add(player);
const P={x:0,z:0,y:0,vy:0,face:0,walk:0};
// The lead is a round body (radius PR) against boxes: corners are rounded, so you slide off them instead of snagging.
const PR=.45;
const inBox=(x,z,c,r)=>{const dx=x-Math.max(c.minx,Math.min(x,c.maxx)),dz=z-Math.max(c.minz,Math.min(z,c.maxz));return dx*dx+dz*dz<r*r};
// Raised walkable surfaces (plant.js walks; none at the moment, Justin had the stairs and platform taken out): their
// footprints would be colliders marked walk (the lead walks on them: surfAt), handrails only solid at their height (yb).
const solidFor=(c,y)=>!c.walk&&(!c.yb||(y>=c.yb[0]&&y<=c.yb[1]));
const STEP=.5; // the highest step the lead walks up onto (a stair tread is .21)
// Forklifts are solid too (Justin, Dec 22 2026): TKB = the boxes (warehouse.js whSolids) of the trucks near him, turned with
// the truck, filled by movePlayer for its own frame only (empty anywhere else, so nothing else that asks hits() sees them).
let TKB=[];
// the nearest point of a turned box to (x,z): [offset x, offset z] from it to (x,z), 0,0 when inside
function boxOff(b,x,z){const dx=x-b.c[0],dz=z-b.c[1],a=dx*b.u[0]+dz*b.u[1],l=dx*b.u[1]-dz*b.u[0],oa=a-Math.max(-b.hl,Math.min(b.hl,a)),ol=l-Math.max(-b.hw,Math.min(b.hw,l));
 return [oa*b.u[0]+ol*b.u[1],oa*b.u[1]-ol*b.u[0]]}
function hits(x,z,y){
 for(const c of colliders)if(solidFor(c,y)&&inBox(x,z,c,PR))return true;
 for(const b of TKB){const o=boxOff(b,x,z);if(o[0]*o[0]+o[1]*o[1]<PR*PR)return true}
 if(y<.9)for(const c of conveyors)if(inBox(x,z,c,PR))return true;
 if(walks.length&&surfMax(x,z,.3)>y+STEP)return true; // the side of a platform or a stair: too high to step onto
 return !walkIn(x,z)} // inside the walls, and out of the forklift lane (whbuild.js: the factory, the warehouse and the doorway between)
// Push a spot out of every box it overlaps (a few passes for spots touching two boxes at once).
function pushOut(x,z,y){
 for(let k=0;k<4;k++){let hit=false;
  const one=c=>{const cx=Math.max(c.minx,Math.min(x,c.maxx)),cz=Math.max(c.minz,Math.min(z,c.maxz)),dx=x-cx,dz=z-cz,d2=dx*dx+dz*dz;
   if(d2>=PR*PR)return;hit=true;
   if(d2>1e-8){const d=Math.sqrt(d2),p=PR-d+1e-3;x+=dx/d*p;z+=dz/d*p}
   else{const l=x-c.minx,rr=c.maxx-x,u=z-c.minz,dd=c.maxz-z,m=Math.min(l,rr,u,dd); // centre inside: nearest face
    if(m===l)x=c.minx-PR-1e-3;else if(m===rr)x=c.maxx+PR+1e-3;else if(m===u)z=c.minz-PR-1e-3;else z=c.maxz+PR+1e-3}};
  colliders.forEach(c=>{if(solidFor(c,y))one(c)});if(y<.9)conveyors.forEach(one);
  for(const b of TKB){const o=boxOff(b,x,z),d2=o[0]*o[0]+o[1]*o[1];if(d2>=PR*PR)continue;hit=true; // a forklift, from any angle
   if(d2>1e-8){const d=Math.sqrt(d2),p=PR-d+1e-3;x+=o[0]/d*p;z+=o[1]/d*p}
   else{const dx=x-b.c[0],dz=z-b.c[1],a=dx*b.u[0]+dz*b.u[1],l=dx*b.u[1]-dz*b.u[0],ea=b.hl-Math.abs(a),el=b.hw-Math.abs(l); // middle inside: out of the nearest side
    if(ea<el){const q=(a<0?-1:1)*(ea+PR+1e-3);x+=q*b.u[0];z+=q*b.u[1]}else{const q=(l<0?-1:1)*(el+PR+1e-3);x+=q*b.u[1];z-=q*b.u[0]}}}
  [x,z]=walkClamp(x,z); // nearest walkable spot (whbuild.js): slides along the walls and into the warehouse doorway
  if(!hit)break}
 return [x,z]}
// Landing right beside a belt (after a hop) can leave the lead overlapping its edge by more than one step's push, or in a
// gap narrower than he is: every normal move is refused there and he used to stand frozen until Space (Dec 22 2026 audit).
// overlap: how deep the round body is in the worst of these boxes (0 = clear, PR = his middle is at a box's edge).
function overlap(x,z,cs){let m=0;for(const c of cs){if(c.u){const o=boxOff(c,x,z),d=PR-Math.hypot(o[0],o[1]);if(d>m)m=d;continue} /* (a forklift) */const dx=x-Math.max(c.minx,Math.min(x,c.maxx)),dz=z-Math.max(c.minz,Math.min(z,c.maxz)),d=PR-Math.sqrt(dx*dx+dz*dz);if(d>m)m=d}return m}
// Only for a lead who is already overlapping and whose normal move was refused: his own step toward (nx,nz) (or its x / z
// part) if that takes him no deeper, plus a gentle slide (OUT_V m/s) toward the nearest clear floor. Every bit of it only
// ever lessens the overlap, so his middle never enters a belt, machine or wall. Returns the new spot, or null (not stuck).
const OUT_V=3,OUT_R=1.2;
function unstick(x,z,nx,nz,y,dt){
 const M=OUT_R+PR+.6,near=c=>x+M>c.minx&&x-M<c.maxx&&z+M>c.minz&&z-M<c.maxz; // only the boxes round him: this can run every frame he pushes into a corner
 const cs=colliders.filter(c=>solidFor(c,y)&&near(c));if(y<.9)cs.push(...conveyors.filter(near));cs.push(...TKB);
 let m=overlap(x,z,cs);if(m<=0||!walkIn(x,z))return null;
 const ok=(a,b)=>walkIn(a,b)&&overlap(a,b,cs)<=m+1e-6;
 for(const [a,b] of[[nx,nz],[nx,z],[x,nz]])if((a!==x||b!==z)&&ok(a,b)&&overlap((x+a)/2,(z+b)/2,cs)<PR){x=a;z=b;m=overlap(x,z,cs);break}
 if(m<=0)return [x,z];
 for(let r=.05;r<=OUT_R;r+=.05)for(let k=0;k<24;k++){const ux=Math.cos(k*Math.PI/12),uz=Math.sin(k*Math.PI/12),a=x+ux*r,b=z+uz*r;
  if(overlap(a,b,cs)>0||!walkIn(a,b))continue;const s=Math.min(r,OUT_V*dt); // nearest clear floor that way: one small step, if it's a way out
  if(ok(x+ux*s,z+uz*s))return [x+ux*s,z+uz*s]}
 return [x,z]}
// Never penned in by forklifts: they stop for him (warehouse.js whLeadAhead / whTouch) and wait until he moves, so if he's
// ever boxed in between them and a wall or shelf with no way out, he may walk through them until he's clear (P.tkOff).
// penned: no walkable way from (x,z) to PEN_R m away; a .1 m flood, run only once he's pushed against something for PEN_T s.
const PEN_R=2.4,PEN_T=.6,PEN_OFF=.6;
function penned(x,z,y){const M=PEN_R+PR+.2,near=c=>x+M>c.minx&&x-M<c.maxx&&z+M>c.minz&&z-M<c.maxz,cs=colliders.filter(c=>solidFor(c,y)&&near(c));
 if(y<.9)cs.push(...conveyors.filter(near));
 const N=Math.ceil(PEN_R/.1),W=2*N+1,shut=list=>{const seen=new Uint8Array(W*W),q=[[0,0]];seen[N*W+N]=1;
  while(q.length){const [i,j]=q.pop();if(Math.hypot(i,j)*.1>=PEN_R-.1)return false;
   for(const [a,b] of[[i+1,j],[i-1,j],[i,j+1],[i,j-1]]){if(Math.abs(a)>N||Math.abs(b)>N)continue;const k=(a+N)*W+b+N;if(seen[k])continue;seen[k]=1;
    const X=x+a*.1,Z=z+b*.1;if(walkIn(X,Z)&&overlap(X,Z,list)<.06)q.push([a,b])}}
  return true};
 return shut(cs.concat(TKB))&&!shut(cs)} // (a nook that's shut without them isn't their doing)
const onBelt=(x,z)=>conveyors.some(c=>x>c.minx&&x<c.maxx&&z>c.minz&&z<c.maxz);
function placePlayer(x,z,keep){if(P.grab)boxEnd();P.vault=null;P.press=null;P.sj=null;if(P.climb){P.climb=null;P.y=0;keep=false} // a vault never carries over into a new layout
 if(keep&&!hits(P.x,P.z,P.y))return;
 for(let r=0;r<30;r+=.5)for(let a=0;a<6.28;a+=.4){const px=x+Math.cos(a)*r,pz=z+Math.sin(a)*r;if(!hits(px,pz,0)){P.x=px;P.z=pz;P.y=0;return}}}

// camera: third person over the right shoulder, locked behind the lead (the default again, Justin Dec 2026), or first
// person at the lead's eyes (the body is hidden, render.js). V switches; the last choice is remembered (shiftlead.view:
// 'fp' or 'tp'). Mouse turns camera and lead together.
// yaw: which way you face. pitch: look up/down (positive = down). dist: how far behind you the camera sits (third person).
const VSAVE='shiftlead.view';
const C={yaw:0,pitch:.12,dist:4.2,cur:4.2,fp:false,lock:false};
try{C.fp=localStorage.getItem(VSAVE)==='fp'}catch(e){}
function toggleView(){C.fp=!C.fp;clampPitch();try{localStorage.setItem(VSAVE,C.fp?'fp':'tp')}catch(e){}}
const clampPitch=()=>{C.pitch=C.fp?Math.max(-1.2,Math.min(1.2,C.pitch)):Math.max(-.3,Math.min(.65,C.pitch))};
function turn(dx,dy,k){C.yaw-=dx*k;C.pitch+=dy*k*.85;clampPitch();if(typeof smokeYawClamp==='function')smokeYawClamp()} // crew.js: outside on a smoke break the camera keeps to the yard side
function lockMouse(){try{const p=cv.requestPointerLock();if(p&&p.catch)p.catch(()=>{})}catch(e){}}
document.addEventListener('pointerlockchange',()=>{C.lock=document.pointerLockElement===cv});
document.addEventListener('mousemove',e=>{if(C.lock&&!(typeof RW!=='undefined'&&RW.on)&&Math.abs(e.movementX)<200&&Math.abs(e.movementY)<200){
 turn(e.movementX,e.movementY,.0025*SET.sens)}}); // ignore Windows pointer-lock spikes; SET.sens: mouse sensitivity (pause menu); RW.on: the Q radio wheel is open (radio.js), the mouse points at a station instead
const keys={};
addEventListener('keydown',e=>{if(e.target.tagName==='TEXTAREA')return;const k=e.key.toLowerCase();
 if(['w','a','s','d',' ','arrowleft','arrowright','arrowup','arrowdown'].includes(k)&&stage.contains(document.activeElement))e.preventDefault();
 if(k==='p'&&!e.repeat&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!MG.on&&!TITLE.on&&!INTRO.on&&e.target.tagName!=='INPUT'){togglePanels();return} // P works even after clicking a panel button
 if(k==='m'&&!e.repeat&&e.target.tagName!=='INPUT'){toggleMute();return}                // M: mute music and chimes (audio.js)
 if(k==='escape'&&MG.on&&!e.repeat){mgLeave();return} // Esc: leave a close-up without finishing (minigame.js)
 if(!stage.contains(document.activeElement)&&document.activeElement!==document.body)return;
 if(MG.on&&['w','a','s','d'].includes(k)&&!e.repeat&&!e.ctrlKey&&!e.altKey){mgWalk();keys[k]=true;return} // WASD: out of the close-up, already walking (minigame.js)
 if(MG.on){mgKey(k,e.repeat);if(k==='enter'||k===' ')e.preventDefault();return} // mini-game open: keys go to it
 keys[k]=true;
 if(k==='e'&&!e.repeat&&!P.vault&&!P.climb&&!P.grab)interact();if(k==='v'&&!e.repeat)toggleView();if(k===' '&&!e.repeat&&P.y<=ground()+.01&&running&&!P.vault&&!P.climb&&!P.grab&&!(R&&R.smk)&&!tryVault())P.vy=7});
addEventListener('keyup',e=>{keys[e.key.toLowerCase()]=false});
addEventListener('blur',()=>{for(const k in keys)keys[k]=false});
// Mouse grabbed: a click inspects whatever is under the centre dot.
// Mouse free: any click (or the start of a drag) grabs the mouse again, so the camera always stays locked behind you.
// (There used to be a separate drag-to-turn mode; after a drag the mouse stayed free and stopped turning you.)
cv.addEventListener('pointerdown',e=>{stage.focus();if(MG.on){mgDown(e);return}if(C.lock){if(e.button===0&&grabBad())return;pick(null);return}pick(e);if(running)lockMouse()});
// in a mini-game you can turn the close-up by dragging (minigame.js); a press and release without dragging is a click
cv.addEventListener('pointermove',e=>{if(MG.on)mgMove(e)});
cv.addEventListener('pointerup',e=>{if(MG.on)mgUp(e)});
cv.addEventListener('wheel',e=>{e.preventDefault();if(MG.on){mgZoom(e.deltaY);return}C.dist=Math.max(2.2,Math.min(8,C.dist+e.deltaY*.005))},{passive:false});
const ray=new T.Raycaster(),mv=new T.Vector2();
let selected=-1;
function pick(e){if(e){const r=cv.getBoundingClientRect();mv.set((e.clientX-r.left)/r.width*2-1,-((e.clientY-r.top)/r.height)*2+1)}else mv.set(0,0);ray.setFromCamera(mv,cam);
 const h=ray.intersectObjects(world.children,true).find(x=>x.object.userData.st!==undefined);selected=h?h.object.userData.st:-1}
// Grab a bad jug off the line (Justin, Dec 20 2026): a red jug (a defect, past the visual window) under the centre dot,
// within GRAB_R of the lead, comes off the belt with a left click, so it never reaches the rack as a defect. No
// highlight or prompt on purpose: you have to spot it. Returns true when it took one (the click then inspects nothing).
const GRAB_R=3;
function grabBad(){if(!R||!running||editing||R.smk||P.climb)return false;
 mv.set(0,0);ray.setFromCamera(mv,cam);
 const h=ray.intersectObjects(pool.filter(m=>m.visible&&m.userData.bb),false)[0];if(!h)return false;
 const b=h.object.userData.bb,k=R.b.indexOf(b);if(k<0||Math.hypot(h.object.position.x-P.x,h.object.position.z-P.z)>GRAB_R)return false;
 R.b.splice(k,1);R.rej++;R.grabbed=(R.grabbed||0)+1;h.object.visible=false;h.object.userData.bb=null;
 say('Pulled a bad jug off the line before it reached the rack.');return true}
// is a camera point (x,z at height y) inside a machine, rack, prop or wall? used to pull the camera in
function camBlocked(x,z,y){
 // on a smoke break the camera may pass through the side doorway (it used to slam in against the wall there, and the
 // lead flickered see-through: crew.js walks you through it)
 const sd=HALL.side;if(R&&R.smk&&sd){const dx=x-sd.x,dz=z-sd.z,a=dx*sd.t[0]+dz*sd.t[1],b=dx*sd.n[0]+dz*sd.n[1];if(Math.abs(b)<1&&Math.abs(a)<SD_W/2-.12&&y>.15&&y<SD_H-.08)return false}
 if((x<HALL.x0+.6||x>HALL.x1-.6||z<HALL.z0+.6||z>HALL.z1-.6)&&!whCamOK(x,z,y)){ // whCamOK: inside the warehouse, or in its two openings (whbuild.js)
  // on a smoke break the lead goes outside (crew.js): out there the camera is free (only the wall and the yard stop it)
  if(R&&R.smk&&(x<HALL.x0-.5||x>HALL.x1+.5||z<HALL.z0-.5||z>HALL.z1+.5))return y<-YD+.3;
  return true}
 if(y<1.15)for(const c of conveyors)if(x>c.minx-.2&&x<c.maxx+.2&&z>c.minz-.2&&z<c.maxz+.2)return true;
 if(y>5)return false;
 for(const c of colliders)if(!c.walk&&!c.yb&&!c.nocam&&x>c.minx-.25&&x<c.maxx+.25&&z>c.minz-.25&&z<c.maxz+.25)return true;
 return false}
const ground=()=>Math.max(onBelt(P.x,P.z)?1.02:0,surfAt(P.x,P.z),stairGround(P.x,P.z)); // stairGround: the crossover stairs (below)
// the way the movement keys push you (unit, world x/z), or null when none are held
function moveDir(){const f=[-Math.sin(C.yaw),-Math.cos(C.yaw)],r=[Math.cos(C.yaw),-Math.sin(C.yaw)];let mx=0,mz=0;
 if(keys.w||keys.arrowup){mx+=f[0];mz+=f[1]}if(keys.s||keys.arrowdown){mx-=f[0];mz-=f[1]}
 if(keys.d||keys.arrowright){mx+=r[0];mz+=r[1]}if(keys.a||keys.arrowleft){mx-=r[0];mz-=r[1]}
 const l=Math.hypot(mx,mz);return l>0?[mx/l,mz/l]:null}
// Belt hurdle (Justin): facing a belt and moving toward it, Space vaults you cleanly over to the other side, landing on
// clear floor (never on a belt or its edge). The path over may only cross belts, not a machine. Otherwise Space is a
// normal jump (returns false).
// Justin (Dec 19 2026): only while sprinting (Shift), as a running jump; walking up to a belt, Space is a plain jump.
function tryVault(){
 const d=moveDir();if(!d||P.y>.01||!keys.shift||(R&&R.carry))return false;
 const f=[-Math.sin(C.yaw),-Math.cos(C.yaw)];if(d[0]*f[0]+d[1]*f[1]<.3)return false; // you have to face the belt
 const at=s=>[P.x+d[0]*s,P.z+d[1]*s];
 let s0=-1;for(let s=.2;s<=1.4;s+=.1){const [x,z]=at(s);if(onBelt(x,z)){s0=s;break}}if(s0<0)return false; // a belt right ahead?
 const solid=(x,z)=>colliders.some(c=>x+.3>c.minx&&x-.3<c.maxx&&z+.3>c.minz&&z-.3<c.maxz);
 for(let s=.1;s<=5;s+=.1){const [x,z]=at(s);
  if(solid(x,z))return false;                                       // a machine or wall in the way: just jump
  if(s>s0&&!onBelt(x,z)&&!hits(x,z,0)){const [x2,z2]=at(s+.15);      // first clear spot past the belt (a little margin)
   const [lx,lz]=hits(x2,z2,0)?[x,z]:[x2,z2];
   P.vault={t:0,dur:Math.max(.62,Math.hypot(lx-P.x,lz-P.z)/6.5),x0:P.x,z0:P.z,x1:lx,z1:lz};return true}} // a hurdle: long enough for the running-jump clip to read
 return false}
// Crossover stairs for the lead (plant.js buildStairs). Justin, Dec 19 2026: "There should be no delay. As soon as I walk
// up to it, whatever speed I go to, just have it go up and over. Don't have an animation when I'm doing the stairs. Just
// let me control the movement up and down the stairs." So there is no script, no stair clip and no stepping for the lead
// any more (the crew still climb with crew.js walkStep / plant.js stairStep): the stairs are a ramp he walks on with his
// normal movement. Walk (or sprint) into either end anywhere across their width and he carries straight on, up, over and
// down, at his own speed; WASD and the mouse steer exactly like on the floor; he can stop, turn and walk back anywhere; his
// height just follows the treads (stairH). The two sides (the handrails) are walls: from inside they hold him in, from
// outside he slides along them (his sideways spot is never pulled toward the middle; the only nudge is a few cm in from
// the very edge when he steps on beside the end posts). Space jumps as on the floor; in the air above rail height he can
// leave (or come in) over a side. The stairs' solid box (for the crew's paths) is ignored for the lead.
// Stairs frame: lx across the belt (along st.n), lz along it (st.d). Every staircase (plant.js stairsAll: the reject
// lane's and the sniffer's) works the same; each helper takes the staircase it's about.
const ST_BW=ST_W/2+.1,ST_LZ=ST_W/2-.12,ST_LE=ST_FOOT+ST_RUN/2; // box half width, his sideways limit on them, end of the box
const stFr=(x,z,st=stairs)=>{const dx=x-st.x,dz=z-st.z;return [dx*st.n[0]+dz*st.n[1],dx*st.d[0]+dz*st.d[1]]};
// the walking height at lx: a straight line through the middle of every tread (floor at the box's end, deck at the top)
const stairH=lx=>Math.max(0,Math.min(1,(ST_LE-Math.abs(lx))/(ST_N*ST_RUN)))*ST_TOP;
const onSt=(x,z,st)=>{const [lx,lz]=stFr(x,z,st);return Math.abs(lx)<ST_LE&&Math.abs(lz)<=ST_LZ+1e-3};
const stairUnder=(x,z)=>stairsAll.find(st=>onSt(x,z,st))||null; // the staircase (x,z) is on, or null
function onStairs(x,z){return !!stairUnder(x,z)}
const stairGround=(x,z)=>{const st=stairUnder(x,z);return st?stairH(stFr(x,z,st)[0]):0};
// a move from (ox,oz) to (x,z) that is onto / along the stairs (from on them, or in through an end): no other collision
function stairPass(ox,oz,x,z,st){const [lxo,lzo]=stFr(ox,oz,st),[lx,lz]=stFr(x,z,st);
 return Math.abs(lx)<ST_LE&&Math.abs(lz)<ST_BW&&((Math.abs(lxo)<ST_LE&&Math.abs(lzo)<=ST_LZ+1e-3)||(Math.abs(lxo)>=ST_LE&&Math.abs(lzo)<ST_BW))}
// the rails: the spot a move from (ox,oz) to (x,z) at height y may end on
function stairWalls(ox,oz,x,z,y,st){if(!st)return [x,z];
 const [lxo,lzo]=stFr(ox,oz,st),[lx,lz0]=stFr(x,z,st);let lz=lz0;
 if(Math.abs(lx)>=ST_LE)return [x,z];                                   // off past an end: plain floor
 const sg=(lzo||lz0)<0?-1:1,above=y>=stairH(lx)+.9,out=ST_BW+PR;          // above: in the air over the rails
 if(Math.abs(lxo)<ST_LE&&Math.abs(lzo)<=ST_LZ+1e-3){                      // was on them
  if(Math.abs(lz)>ST_LZ&&!above)lz=Math.sign(lz)*ST_LZ}                   // the rail holds him in
 else if(Math.abs(lz)<out){
  if(Math.abs(lxo)>=ST_LE&&Math.abs(lzo)<ST_BW)lz=Math.max(-ST_LZ,Math.min(ST_LZ,lz)); // stepping on through an end
  else if(above){if(Math.abs(lz)<Math.abs(lzo)&&Math.abs(lz)>ST_LZ&&Math.abs(lz)<ST_BW)lz=Math.sign(lz)*ST_LZ} // over a rail: coming in lands on the treads, going out is free
  else lz=sg*Math.max(sg*lz,Math.min(Math.abs(lzo),out))}                 // beside them: slides along the side, never in
 if(lz===lz0)return [x,z];const p=st.loc(lx,lz);return [p[0],p[1]]}
function movePlayer(dt){
 if(R&&R.smk)return; // on a smoke break crew.js walks the lead out, poses and walks them back
 P.climb=null;P.sj=null; // (the old scripted stair climb and its jump-off: gone, the stairs are walked like a ramp)
 if(P.vault){const v=P.vault;v.t+=dt;const u=Math.min(1,v.t/v.dur);
  P.x=v.x0+(v.x1-v.x0)*u;P.z=v.z0+(v.z1-v.z0)*u;P.y=1.45*Math.sin(Math.PI*u);P.vy=0;P.walk+=dt*12;
  if(u>=1){P.vault=null;P.y=0}
  P.face=C.yaw+Math.PI;player.position.set(P.x,P.y,P.z);player.rotation.y=P.face;
  const ud=player.userData;ud.legL.rotation.x=.7;ud.legR.rotation.x=-.4;ud.clip='jump';ud.clipT=JUMP_T[0]+(JUMP_T[1]-JUMP_T[0])*u;return}
 if(P.grab){boxTick(dt);return} // picking up / loading a cap box (boxTake / boxInto below): stands still meanwhile
 // the reach-and-tap before a machine's close-up (pressThen): stands still, hand out to the button, then opens it
 if(P.press){const p=P.press;p.t+=dt;const u=player.userData,G=u.glb;player.position.set(P.x,P.y,P.z);player.rotation.y=P.face;
  if(hasClip(player,'push')){u.clip='push';u.clipT=(G.pushT||.4)*Math.min(1,p.t/(PRESS_T*.8))}
  else{const e=Math.sin(Math.min(1,p.t/PRESS_T)*Math.PI*.5);player.updateMatrixWorld(true);handIK(player,1,u.body.localToWorld(new T.Vector3(.12,1.25,.62)),e)}
  if(p.t>=PRESS_T){P.press=null;p.fn()}return}
 // the crossover stairs: their solid box (for the crew's paths) is set aside for the lead; stairPass / stairWalls do the rails
 const scs=colliders.filter(c=>c.stairs),ox=P.x,oz=P.z; // (every staircase's box: plant.js stairsAll)
 const f=[-Math.sin(C.yaw),-Math.cos(C.yaw)],r=[Math.cos(C.yaw),-Math.sin(C.yaw)];
 TKB=typeof whNearLead==='function'?whNearLead(P.x,P.z,P.y):[]; // forklifts within reach (warehouse.js)
 if(P.tkOff>0){P.tkOff-=dt;if(overlap(P.x,P.z,TKB)>0)P.tkOff=Math.max(P.tkOff,.05);TKB=[]} // walking out through one that had him penned in: PEN_OFF s, and on until he's clear of it
 let mx=0,mz=0;
 if(keys.w||keys.arrowup){mx+=f[0];mz+=f[1]}if(keys.s||keys.arrowdown){mx-=f[0];mz-=f[1]}
 if(keys.d||keys.arrowright){mx+=r[0];mz+=r[1]}if(keys.a||keys.arrowleft){mx-=r[0];mz-=r[1]}
 // hold Shift to sprint (not while carrying a box of caps)
 const run=!!keys.shift&&!(R&&R.carry),l=Math.hypot(mx,mz),speed=6.5*(1+.1*S.upg.boots)*(run?1.6:1);
 if(l>0){mx/=l;mz/=l;const nx=P.x+mx*speed*dt,nz=P.z+mz*speed*dt;
  const sp=stairsAll.find(st=>stairPass(ox,oz,nx,nz,st));
  if(sp){const p=stairWalls(ox,oz,nx,nz,P.y,sp);P.x=p[0];P.z=p[1]} // on / onto a staircase: only its rails
  else{scs.forEach(c=>c.walk=true);
   const [px,pz]=pushOut(nx,nz,P.y);
   if(!hits(px,pz,P.y)&&Math.hypot(px-P.x,pz-P.z)<speed*dt*1.5+.05){P.x=px;P.z=pz}
   else{if(!hits(nx,P.z,P.y))P.x=nx;if(!hits(P.x,nz,P.y))P.z=nz // wedged in a notch: the old one-axis-at-a-time step
    if(P.x===ox&&P.z===oz){const q=unstick(ox,oz,nx,nz,P.y,dt);if(q){P.x=q[0];P.z=q[1]}}} // came down overlapping a belt or machine: ease out
   scs.forEach(c=>c.walk=false);for(const st of stairsAll){const p=stairWalls(ox,oz,P.x,P.z,P.y,st);P.x=p[0];P.z=p[1]}}
  if(TKB.length&&Math.hypot(P.x-ox,P.z-oz)<speed*dt*.15){P.tkT=(P.tkT||0)+dt;if(P.tkT>PEN_T){P.tkT=0;if(penned(P.x,P.z,P.y))P.tkOff=PEN_OFF}}else P.tkT=0;
  P.walk+=dt*(run?14:10)}
 else P.walk*=.8;
 TKB=[];
 P.face=C.yaw+Math.PI; // the lead always faces where the camera looks
 P.vy-=20*dt;P.y+=P.vy*dt;let gr=ground();
 // (on the stairs a bigger snap, so sprinting down them at a low frame rate never leaves him floating off the treads)
 if(P.y<=gr||(P.onG&&P.vy<=0&&P.y-gr<(onStairs(P.x,P.z)?.9:.35))){P.y=gr;P.vy=0;P.onG=true}else P.onG=false; // walking down stairs: stay on the treads instead of hopping
 player.position.set(P.x,P.y,P.z);player.rotation.y=P.face;
 const sw=Math.sin(P.walk)*(l>0?.6:0);const u=player.userData;
 u.legL.rotation.x=sw;u.legR.rotation.x=-sw;u.armL.rotation.set(-sw*.8,0,0);u.armR.rotation.set(sw*.8,0,0);if(R&&R.carry)carryPose(player);
 u.held.visible=!!(R&&R.carry);if(R&&R.carry)u.held.material.color.set('#c9a16a');
 u.run=run&&l>0; // walk or sprint clip (people.js glbPose)
 if(!P.onG&&P.y>gr+.05){u.clip='jump';u.clipT=JUMP_T[0]+(JUMP_T[1]-JUMP_T[0])*Math.max(0,Math.min(1,(7-P.vy)/14))} // a plain jump: the airborne part of the clip
}
// the running jump clip's airborne part (0..1 of the clip) the hurdle and a plain jump play through
const JUMP_T=[.12,.88];
// E on a machine (game.js interact): a quick reach-and-tap of its button, then fn (opens the close-up). Justin, Dec 19 2026.
const PRESS_T=.5;
function pressThen(fn){if(P.press)return;if(P.vault||P.climb||P.y>.05){fn();return}P.press={t:0,fn}}

// ---------- the cap box: picking one up off the pallet, tipping it into the hopper (Justin, Dec 20 2026) ----------
// "The animation's kind of weird when I grab a box": the box used to pop from the pallet into his hands, and out of them
// into the hopper, with no reach. Now (both quick, he stands still meanwhile, the line keeps running):
// - take (BOX_TAKE s): he bends and reaches toward the pallet box, it comes off the pallet into his hands (it starts at
//   the pallet box's spot, size and turn, and eases into the held box), then he straightens up into the usual carry
//   pose (carryPose in people.js, unchanged: Justin likes how he holds it).
// - load (BOX_LOAD s): he lifts the box up over his chest, it leaves his hands, arcs up into the hopper's mouth tipping
//   over and shrinking out of sight; then fn() (game.js: hopper full, hands empty).
// Game rules are applied by game.js at the same moments as before (take: on E; load: when the box is in), so nothing
// else changes. State P.grab {k 'take'|'load', t, R (the shift it began in), ...}.
const BOX_TAKE=.5,BOX_LOAD=.5,BOX_BEND=.55;
const _gv=new T.Vector3(),_gq=new T.Quaternion(),_gq2=new T.Quaternion();
const boxEase=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)};
// the state of a take / load (also used by crew.js for the coworker and helper: boxPose on their own figure)
// take: b = the pallet box mesh being taken (render.js hides it next frame)
function boxTakeG(b){b.updateMatrixWorld(true);const pr=b.geometry.parameters||{};
 return {k:'take',t:0,R,p0:b.getWorldPosition(new T.Vector3()),q0:b.getWorldQuaternion(new T.Quaternion()),s0:[pr.width||.6,pr.height||.5,pr.depth||.4]}}
const boxLoadG=hop=>({k:'load',t:0,R,mouth:new T.Vector3(hop.x,3.1,hop.z)});
// E at the pallet (game.js)
function boxTake(b){if(P.grab||!b||P.vault||P.y>.05)return;P.grab=boxTakeG(b)}
// E at the hopper with a box (game.js): fn applies the load once the box is in
function boxInto(hop,fn){if(P.grab)return;if(P.vault||P.y>.05){fn();return}P.grab=Object.assign(boxLoadG(hop),{fn})}
// end it now (placePlayer, the tutorial's jump, a reset shift): a load still finishes (only if it's the same shift)
function boxEnd(){const g=P.grab;if(!g)return;P.grab=null;boxReset(player);
 if(g.k==='load'&&g.R===R&&R&&R.carry==='caps')g.fn()}
const boxReset=m=>{const h=m.userData.held;h.scale.set(1,1,1);h.quaternion.identity()};
// hands flat on the two sides of the held box where it is now (by weight w)
// On the loaded worker the rig's waist pivot sits lower than his own chest bone, so when he bends the rig's shoulders
// swing farther forward than his: aim the rig's hand that much farther (his real shoulder to the box is what counts).
function boxHands(m,w){const u=m.userData,h=u.held,hx=(h.geometry.parameters.width/2)*h.scale.x+.012,G=u.glb;m.updateMatrixWorld(true);
 for(const s of[-1,1]){const a=armSide(m,s),t=h.localToWorld(_gv.set(s*hx/h.scale.x,0,0)).clone();
  if(G&&G.B.armL&&G.B.armR)t.add((a<0?u.armL:u.armR).getWorldPosition(new T.Vector3()).sub((a<0?G.B.armL:G.B.armR).getWorldPosition(new T.Vector3())));
  handIK(m,a,t,w)}}
// the lead's frame of it (movePlayer): stands still, runs boxPose, applies the load when the box is in
function boxTick(dt){const g=P.grab,u=player.userData;
 if(g.R!==R||!R){P.grab=null;boxReset(player);return}
 player.position.set(P.x,P.y,P.z);player.rotation.y=P.face;
 u.legL.rotation.x=u.legR.rotation.x=0;u.armL.rotation.set(0,0,0);u.armR.rotation.set(0,0,0);
 if(boxPose(player,g,dt)){P.grab=null;if(g.k==='load'){if(R.carry==='caps')g.fn();u.held.visible=!!R.carry}}}
// one frame of a take / load on figure m (standing where it is); true once it's over
function boxPose(m,g,dt){const u=m.userData,h=u.held,b=u.body;
 g.t+=dt;h.visible=true;h.material.color.set('#c9a16a');m.updateMatrixWorld(true);
 if(g.k==='take'){const e=g.t/BOX_TAKE,A=.45;
  if(e<A){const a=boxEase(e/A);u.bend=BOX_BEND*Math.sin(a*Math.PI*.5);
   // where his hands meet it: low in front of him, as far down as his arms reach once he's bent over (worked out from
   // his own shoulders and arm length, so it suits the 2.25 m worker and the built-in figure); it comes off the pallet
   // to there (E reaches the pallet from up to 2 m away, farther than his arms)
   // (the shoulders swing forward about a point ~.5 m under them as he bends: the loaded worker's chest bone)
   if(!g.meet){const d=u.dim,Lr=(d.L1+d.L2+d.hand)*.9,sh=u.spine.position.clone().add(u.armR.position),bb=BOX_BEND*.75;sh.y-=.5*(1-Math.cos(bb));sh.z+=.5*Math.sin(bb);
    g.meet=new T.Vector3(0,sh.y-.78*Lr,sh.z+.5*Lr);g.meetW=b.localToWorld(g.meet.clone())}
   h.position.copy(b.worldToLocal(_gv.copy(g.p0).lerp(g.meetW,a)));
   b.getWorldQuaternion(_gq).invert();h.quaternion.copy(_gq.multiply(g.q0)).slerp(_gq2.identity(),a);
   h.scale.set(g.s0[0]/.6+(1-g.s0[0]/.6)*a,g.s0[1]/.5+(1-g.s0[1]/.5)*a,g.s0[2]/.4+(1-g.s0[2]/.4)*a);
   boxHands(m,boxEase(e/(A*.8)))}
  else{const a=boxEase((e-A)/(1-A));u.bend=BOX_BEND*(1-a);boxReset(m);
   carryPose(m);const c=h.position.clone();h.position.copy(g.meet).lerp(c,a);boxHands(m,1)}
  if(e>=1){boxReset(m);carryPose(m);return true}}
 else{const e=g.t/BOX_LOAD,A=.55;
  if(e<A){const a=boxEase(e/A);carryPose(m);const c=h.position.clone(),sh=b.worldToLocal(u.armR.getWorldPosition(_gv)).y;
   h.position.set(0,c.y+(sh+.35-c.y)*a,c.z+.12*a);h.quaternion.setFromAxisAngle(_gv.set(1,0,0),.35*a);boxHands(m,1);g.rel=null}
  else{const a=Math.min(1,(e-A)/(1-A));
   if(!g.rel){g.rel=h.getWorldPosition(new T.Vector3());g.relQ=h.getWorldQuaternion(new T.Quaternion())}
   // out of his hands: an arc up and over into the hopper's mouth, tipping forward and shrinking out of sight
   const p=_gv.copy(g.rel).lerp(g.mouth,a);p.y+=Math.sin(a*Math.PI)*.45;h.position.copy(b.worldToLocal(p));
   b.getWorldQuaternion(_gq).invert();h.quaternion.copy(_gq.multiply(g.relQ)).multiply(_gq2.setFromAxisAngle(_gv.set(1,0,0),1.6*a));
   const k=Math.max(.05,1-a*a*.85);h.scale.set(k,k,k);
   // hands follow it up a moment, then drop back to his sides
   const w=Math.max(0,1-a*1.6);if(w>0)for(const s of[-1,1])handIK(m,armSide(m,s),m.localToWorld(new T.Vector3(s*.32,b.worldToLocal(g.rel.clone()).y+.1*a,.5)),w)}
  if(e>=1){boxReset(m);return true}}
 return false}
