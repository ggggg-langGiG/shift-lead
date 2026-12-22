// ---------- warehouse logistics, AI forklifts and outbound trailers (Justin, Dec 20 2026: warehouse extension) ----------
// Geometry comes from whlayout.js (WH, warehouse coords (a,d)); the building is whbuild.js. This file owns everything
// that moves out there and the racks stored on the floor.
//
// FLOW (Justin's request): full racks leave the line on the load robot's outfeed slot (rackLine.L[5]).
//  - a trailer is docked: LIVE LOAD, the rack goes straight from the outfeed onto the trailer;
//  - no trailer: PUT AWAY, the rack goes into a storage lane;
//  - a trailer is docked but the line isn't sending racks (none for WH_IDLE s) or the line alone can't fill it before it
//    has to leave: FIFO PULLS, racks come out of storage, oldest first, onto the trailer;
//  - nobody takes the rack off the outfeed: the load slots fill, the load robot waits (scene.js updateRacks), the line
//    backs up. That's on purpose (e.g. the warehouse is full and no trailer is in).
// Outfeed racks always go before FIFO pulls. A trailer leaves when full or at its deadline, short if need be.
// Trailers dock at both dock walls (Dec 20 2026): the near docks (d = 0, the factory's dock-wall line, staged from the
// front aisle) and the far docks (d = WH_D, staged from the back aisle); a new trailer goes to the side with fewer in.
//
// STORAGE: WH_LN.n floor lanes x WH_LN.slots positions x 2 high (14 x 20 x 2 = 560 since Dec 20 2026). Lanes are flow-through: racks are put away from the back
// aisle behind the rearmost rack in the lane (on top of it if it's alone on the floor), and picked from the front aisle
// off the frontmost position (top rack first: the bottom one can't come out from under it). So a lane is a queue that
// creeps back as it's worked, and the frontmost position always holds the lane's oldest racks. A FIFO pick takes the
// lane whose front position is oldest. (The top rack of a position is stored after the bottom one, but it has to come
// off first; that's the only "younger before older" and it's within one position.) An emptied lane starts again at the
// front. WHJ.stock[k] = lane k: cells[j][l] = {t: sim time it was stored (WHJ.t), nFull} | null.
//
// JOBS (for a playable forklift / palletizer role later): WHJ.jobs is the open work, rebuilt every tick:
//   {k:'out'}            take the full rack off the outfeed; where it goes (trailer or a lane) is decided when it's on
//                        the forks (whDest)
//   {k:'pull', tk}       pull the oldest stored rack and load it on trailer tk
// A forklift object has ctl:'ai' (this file drives it) or later ctl:'player'. An AI forklift calls whNextJob(f) when it's
// free (claims the first job it can do, returns it or null) and whJobDone(f,job) when the rack is set down. A player
// forklift would use the same two calls plus whPick(f,stop) / whDrop(f,stop) at the right spots, and whStops() lists
// those spots (outfeed nose, lane front / back slots, trailer spots, parking bays).
//
// DRIVING: a small road graph in warehouse coords (drive line through the opening, side aisles, front and back roads,
// dock approaches, lane entries). A forklift drives a LEG from one stop to the next: reverse straight out of the stop to
// its entry node, turn on the spot at each corner, drive forward into the next stop (forks first). Stops (lane slots,
// trailer spots, the outfeed nose, parking bays) are dead ends off the roads, so no route ever runs through a stop.
// Right of way: when a leg starts, its whole swept footprint (boxes for the straights, cut into WHF_CHUNK m pieces,
// circles for the turns) is held, tagged with the leg's start order (f.seq); pieces are given back as it passes them.
// whGate: a step may only drive while its footprint doesn't overlap anything held by a forklift that set off EARLIER.
// Dead-end tokens (whTok / whTry): one forklift in each dead end (outfeed nose, a trailer, a lane, a parking bay) at a
// time; a leg takes the token of where it's going and gives back the one it left once it has backed out. A loaded
// forklift whose trailer is busy waits in the parking bay by that door (whStage). If two forklifts each want the dead
// end the other is in (whCycle follows the chain of wants), one backs off to a parking bay (whYield). Each also stops
// dead while the lead is within WHF_LEAD m in front of where it's going.

const WHF_N=4;                       // AI forklifts in the warehouse (4 since the warehouse grew to 8 dock doors, Dec 20 2026; was 3)
const WHF_V=6,WHF_VR=4.5,WHF_TURN=4,WHF_LIFT=3; // m/s forward, m/s reverse, rad/s turning on the spot, carriage m/s
const WHF_F=1.45,WHF_B=1.35,WHF_HW=.82,WHF_RT=1.68;  // footprint: front (rack nose) / back from the middle, half width, turn circle
const WHF_LEAD=1.6;                  // stop when the lead is this close in front
const WHF_CHUNK=3;                   // road pieces reserved / given back one at a time (m)
const WHF_CAR=.4,WHF_CAR0=.12;       // carriage travel height with / without a rack
const WH_DRIVE_D=3.3;                // the drive line (d) from the factory outfeed into the warehouse
// (bigger warehouse, Dec 20 2026, Justin: "more doors on the opposite side ... mirror ... make this bigger": dock doors in
// both the d = 0 wall (WH_DOCKS, near) and the d = WH_D wall (WH_DOCKS_FAR, far); every road and bay below comes from
// whlayout.js's numbers, so it also still works on the old 36 x 40 / 3-door plan)
const WH_FAR=typeof WH_DOCKS_FAR!=='undefined'?WH_DOCKS_FAR:[];   // far dock doors (a), in the d = WH_D wall
const WH_LANE_END=WH_LN.a0+(WH_LN.n-.5)*WH_LN.pitch;               // the storage block's far edge (a)
// side aisles (a): the drive line's corner, and the middle of the aisle past the lanes; front / back roads (d): the
// front aisle (staging for the near docks), the middle of the back aisle (put-away and staging for the far docks)
const WH_SIDE=[3.3,+((WH_LANE_END+WH_W-.3)/2).toFixed(2)],WH_ROAD=[8,+((WH_LN.d1+WH_D)/2).toFixed(2)];
// parking bays (a,d), nose toward their dock wall: between each two neighbouring doors and 4 m past the last one, on
// both walls (near ones first, from the outfeed end: an idle forklift waits in the first free near one)
const whParkRow=(ds,d)=>{const s=[...ds].sort((p,q)=>p-q),o=[];for(let i=1;i<s.length;i++)o.push([(s[i-1]+s[i])/2,d]);if(s.length)o.push([s[s.length-1]+4,d]);return o};
const WH_PARK=[...whParkRow(WH_DOCKS,3.4),...whParkRow(WH_FAR,WH_D-3.4)];
const whParkFar=i=>WH_PARK[i][1]>WH_D/2;
const WH_CAP=WH_LN.n*WH_LN.slots*WH_LN.hi;  // storage spots (560 on the 14-lane plan)
const WH_STOCK0=[Math.round(WH_CAP*.19),Math.round(WH_CAP*.38)]; // racks in storage at clock-in (60-120 of the old 312)
const WH_AGE0=[2400,300];            // their ages at clock-in (oldest, newest; seconds before the shift)
const WH_TR_N=8; // racks an outbound trailer takes (Justin, Dec 20 2026: fewer, so they leave full; was the returns trailers' 23)
const WH_TR_FIRST=[15,30],WH_TR_GAP=[95,140],WH_TR_DWELL=[130,160],WH_TR_MAX=3; // trailers: first arrival, gap, time at the dock, max docked
const WH_OUT_EARLY=24;               // the outfeed job is offered once the load robot's rack is this many bottles from full
const WH_IDLE=15;                    // no rack off the line for this long = the line is stopped: pull FIFO
const WH_GAP0=30,WH_GAP2=26;      // first guess of the seconds between racks off the line (then measured); under GAP2 two forklifts stay on the outfeed
const WH_ARRIVE=8,WH_LEAVE=7,WH_CLOSE=12;  // trailer backing in / pulling out (s); no new run into it this long before it's due

const WHJ={seq:0,t:0,stock:[],jobs:[],trs:[],outBusy:null,lastOff:0,gap:WH_GAP0,offR:null,shipped:0,stored:0,pulled:0,short:0,live:0,
 nextT:null,full:false,R:null,log:[],g:null,im:null,dirty:true,graph:null,L:null};
let whLastPull=null; // test hook (worker-3's harness): {t, lane, older} of the last rack pulled from storage
const whRand=(a)=>a[0]+Math.random()*(a[1]-a[0]);
const whLevelY=l=>l*(RACK_H+.02);

// ---------- set up (buildForklifts calls this for each new world) ----------
// L: the dock wall frame from buildHall, plus fp (the outfeed nose, world) and l2 (its lane spot, world)
function whSetup(L){
 if(!WH){const HB=HALL,lo=L.alongX?HB.x0:HB.z0,hi=L.alongX?HB.x1:HB.z1;whFrame(L.alongX,L.sg,L.wl,lo,hi,L.lb>=L.la?1:-1)} // (if buildHall didn't)
 WHJ.L=L;WHJ.trs=[];
 // outbound trailers, one per dock door (hidden until one arrives)
 // (far docks: buildTruck backs a trailer up to the dock wall line it's given, outward = sg; the far wall is the same
 // frame mirrored: its line is WH_D in from the dock wall, and outward is the other way)
 const LF=Object.assign({},L,{sg:-L.sg,wl:L.wl-L.sg*WH_D});
 [[WH_DOCKS,0,L,false],[WH_FAR,WH_D,LF,true]].forEach(([ds,d,LL,far])=>ds.forEach(a=>{const p=WH.P(a,d),tk=buildTruck('out',L.alongX?p[0]:p[1],LL);
  tk.dock=WHJ.trs.length;tk.far=far;tk.g.visible=false;tk.ph='off';tk.n=0;truckRacks(tk);WHJ.trs.push(tk)}));  // (WH.dockDoors: near ones first, then far, same order)
 // stored racks: instanced (shell, front jugs, caps), up to every storage spot, in blocks of WH_BLK lanes so the blocks
 // out of view aren't drawn (parts.js instCull)
 WHJ.im=[];for(let k0=0;k0<WH_LN.n;k0+=WH_BLK){const k1=Math.min(WH_LN.n,k0+WH_BLK)-1,cap=(k1-k0+1)*WH_LN.slots*WH_LN.hi,q=cap*RACK_FRONT.length;
  const shell=new T.InstancedMesh(rackShellG,rackFrameM,cap),jugs=new T.InstancedMesh(stackJugG,stackJugM,q),caps=new T.InstancedMesh(capLieG,bMat.cap,q);
  const b=new T.Box3();for(const k of[k0,k1])for(const j of[0,WH_LN.slots-1])for(const l of[0,WH_LN.hi-1]){const p=WH.slot(k,j,l);b.expandByPoint(new T.Vector3(p.x,p.y,p.z))}
  instCull([shell,jugs,caps],b);shell.castShadow=shell.receiveShadow=true;shell.count=jugs.count=caps.count=0;world.add(shell,jugs,caps);WHJ.im.push({shell,jugs,caps})}
 WHJ.dirty=true;
 whGraph();
 WHJ.R=null}

// ---------- the road graph ----------
function whGraph(){
 const N={},E=[],key=(a,d)=>a.toFixed(2)+','+d.toFixed(2),node=(a,d)=>{const k=key(a,d);if(!N[k])N[k]={k,a,d,nb:[]};return N[k]};
 const line=(pts)=>{for(let i=1;i<pts.length;i++){const p=node(...pts[i-1]),q=node(...pts[i]),w=Math.hypot(p.a-q.a,p.d-q.d);p.nb.push([q,w]);q.nb.push([p,w])}};
 const L=WHJ.L,oe=WH.ad(...L.l2),aOut=oe[0];WHJ.aOut=aOut;
 const [SA,SB]=WH_SIDE,[RF,RB]=WH_ROAD,lanes=[...Array(WH_LN.n)].map((_,k)=>WH.laneA(k));
 const dockA=[],dockF=[];WHJ.trs.forEach(tk=>[0,1,TRUCK_N-1].forEach(k=>(tk.far?dockF:dockA).push(WH.ad(...truckSpot(tk,k).t)[0])));
 const uniq=v=>[...new Set(v.map(x=>+x.toFixed(2)))].sort((p,q)=>p-q),pk=far=>WH_PARK.filter((_,i)=>whParkFar(i)===far).map(p=>p[0]);
 line([[aOut,WH_DRIVE_D],[SA,WH_DRIVE_D],[SA,RF],[SA,RB]]);
 line(uniq([SA,SB,...lanes,...dockA,...pk(false)]).map(a=>[a,RF]));
 line(uniq([SA,SB,...lanes,...dockF,...pk(true)]).map(a=>[a,RB]));     // (the far docks and their bays are off the back road)
 line([[SB,RF],[SB,RB]]);
 WHJ.graph={N,node,key}}
// shortest route between two graph nodes (Dijkstra; ~70 nodes), as a list of [a,d] corners (straight runs merged)
function whRoute(a0,d0,a1,d1){const G=WHJ.graph,s=G.N[G.key(a0,d0)],e=G.N[G.key(a1,d1)];if(!s||!e)return null;
 const dist=new Map([[s,0]]),prev=new Map(),open=new Set([s]);
 while(open.size){let u=null;for(const n of open)if(!u||dist.get(n)<dist.get(u))u=n;open.delete(u);if(u===e)break;
  for(const [v,w] of u.nb){const nd=dist.get(u)+w;if(nd<(dist.has(v)?dist.get(v):1e9)){dist.set(v,nd);prev.set(v,u);open.add(v)}}}
 if(!dist.has(e))return null;const path=[];for(let n=e;n;n=prev.get(n))path.unshift([n.a,n.d]);
 const out=[path[0]];for(let i=1;i<path.length;i++){const p=out[out.length-1],q=path[i],r=path[i+1];
  if(r&&Math.abs((q[0]-p[0])*(r[1]-q[1])-(q[1]-p[1])*(r[0]-q[0]))<1e-6&&(q[0]-p[0])*(r[0]-q[0])+(q[1]-p[1])*(r[1]-q[1])>0)continue;out.push(q)}
 return out}

// ---------- stops: where a forklift stands to pick up / set down ----------
// {id, p:[x,z] world (forklift middle), e:[a,d] entry node, y: rack bottom height there (null = parking), kind, ...}
function whStop(kind,o){const P=(a,d)=>WH.P(a,d);
 if(kind==='out'){const L=WHJ.L;return {id:'out',kind,p:L.fp,e:[WHJ.aOut,WH_DRIVE_D],y:RACK_TOP}}
 if(kind==='front'||kind==='back'){const a=WH.laneA(o.k),dd=WH.slotD(o.j)+(kind==='front'?-1.8:1.8);
  return {id:kind+o.k+'.'+o.j+'.'+o.l,kind,k:o.k,j:o.j,l:o.l,p:P(a,dd),e:[a,kind==='front'?WH_ROAD[0]:WH_ROAD[1]],y:whLevelY(o.l)}}
 if(kind==='tr'){const s=truckSpot(o.tk,o.i).t;return {id:'tr'+o.tk.dock+'.'+o.i,kind,tk:o.tk,i:o.i,p:s,e:[+WH.ad(...s)[0].toFixed(2),WH_ROAD[o.tk.far?1:0]],y:0}}
 if(kind==='park'){const [a,d]=WH_PARK[o.i];return {id:'park'+o.i,kind,i:o.i,p:P(a,d),e:[a,WH_ROAD[whParkFar(o.i)?1:0]],y:null}}}
function whStops(){const s=[whStop('out')];for(let k=0;k<WH_LN.n;k++)for(let j=0;j<WH_LN.slots;j++)for(let l=0;l<WH_LN.hi;l++)s.push(whStop('front',{k,j,l}),whStop('back',{k,j,l}));
 WHJ.trs.forEach(tk=>{for(let i=TRUCK_N-WH_TR_N;i<TRUCK_N;i++)s.push(whStop('tr',{tk,i}))});WH_PARK.forEach((_,i)=>s.push(whStop('park',{i})));return s}

// ---------- footprints and reservations ----------
const whHd=v=>Math.atan2(v[0],v[1]);
// box of a forklift at (x,z) facing hd (radians, three.js yaw): {c,u,hl,hw}
function whPose(x,z,hd){const u=[Math.sin(hd),Math.cos(hd)],o=(WHF_F-WHF_B)/2;return {t:'b',c:[x+u[0]*o,z+u[1]*o],u,hl:(WHF_F+WHF_B)/2,hw:WHF_HW}}
// box swept driving straight from p to q; rev = backing up (the forks point away from q)
function whSweep(p,q,rev){const dx=q[0]-p[0],dz=q[1]-p[1],L=Math.hypot(dx,dz)||1e-6,u=[dx/L,dz/L],ep=rev?WHF_B:WHF_F,em=rev?WHF_F:WHF_B;
 const m=[(p[0]+q[0])/2+u[0]*(ep-em)/2,(p[1]+q[1])/2+u[1]*(ep-em)/2];return {t:'b',c:m,u,hl:L/2+(ep+em)/2,hw:WHF_HW}}
const whCirc=(p)=>({t:'c',c:[p[0],p[1]],r:WHF_RT});
function whHit(A,B){
 if(A.t==='c'&&B.t==='c')return Math.hypot(A.c[0]-B.c[0],A.c[1]-B.c[1])<A.r+B.r;
 if(A.t==='c'||B.t==='c'){const c=A.t==='c'?A:B,b=A.t==='c'?B:A,dx=c.c[0]-b.c[0],dz=c.c[1]-b.c[1],n=[-b.u[1],b.u[0]];
  const lx=Math.max(-b.hl,Math.min(b.hl,dx*b.u[0]+dz*b.u[1])),ly=Math.max(-b.hw,Math.min(b.hw,dx*n[0]+dz*n[1]));
  const px=b.c[0]+b.u[0]*lx+n[0]*ly,pz=b.c[1]+b.u[1]*lx+n[1]*ly;return Math.hypot(c.c[0]-px,c.c[1]-pz)<c.r}
 const nA=[-A.u[1],A.u[0]],nB=[-B.u[1],B.u[0]],d=[B.c[0]-A.c[0],B.c[1]-A.c[1]],dot=(p,q)=>Math.abs(p[0]*q[0]+p[1]*q[1]);
 for(const ax of[A.u,nA,B.u,nB]){const ra=A.hl*dot(A.u,ax)+A.hw*dot(nA,ax),rb=B.hl*dot(B.u,ax)+B.hw*dot(nB,ax);if(dot(d,ax)>ra+rb)return false}
 return true}

// ---------- stock ----------
function whEmptyLane(){return {cells:[...Array(WH_LN.slots)].map(()=>[null,null]),lock:null}}
const whFront=ln=>{for(let j=0;j<WH_LN.slots;j++){const c=ln.cells[j];if(c[0]||c[1])return j}return -1};
const whRear=ln=>{for(let j=WH_LN.slots-1;j>=0;j--){const c=ln.cells[j];if(c[0]||c[1])return j}return -1};
function whCount(){let n=0;for(const ln of WHJ.stock)for(const c of ln.cells)n+=(c[0]?1:0)+(c[1]?1:0);return n}
// where a put-away into lane ln goes ({j,l}) or null (full from the back)
function whMaxT(){let m=-Infinity;for(const ln of WHJ.stock)for(const c of ln.cells)for(const r of c)if(r&&r.t>m)m=r.t;return m}
// on top of the rear bottom rack only if that one is the newest in the warehouse (it'll be picked from under the newer one)
function whPutSpot(ln){const r=whRear(ln);if(r<0)return {j:0,l:0};const c=ln.cells[r];if(c[0]&&!c[1]&&c[0].t>=whMaxT())return {j:r,l:1};return r+1<WH_LN.slots?{j:r+1,l:0}:null}
// the rack a pick from the front of lane ln takes ({j,l,rack}) or null
function whPickSpot(ln){const j=whFront(ln);if(j<0)return null;const c=ln.cells[j],l=c[1]?1:0;return {j,l,rack:c[l]}}
const whHeadT=ln=>{const j=whFront(ln);if(j<0)return Infinity;const c=ln.cells[j];return Math.min(c[0]?c[0].t:Infinity,c[1]?c[1].t:Infinity)};
// the lane FIFO says to pick from next (oldest front position), ignoring locks
function whOldest(){let b=-1,bt=Infinity;WHJ.stock.forEach((ln,k)=>{const t=whHeadT(ln);if(t<bt){bt=t;b=k}});return b}
// choose a lane for a put-away: not locked, room at the back; not the FIFO head lane if there's another; the
// shortest drive in from the back (a lane already in use, its rearmost rack nearest the back aisle), empty lanes last
// (first choice: a lane whose rearmost position has a free top: then a position's two racks are stored one after the
// other, so FIFO by position stays FIFO by rack)
function whPutLane(){const old=whOldest();let best=-1,bs=-1e9;
 WHJ.stock.forEach((ln,k)=>{if(ln.lock)return;const s=whPutSpot(ln);if(!s)return;const r=whRear(ln);let sc=r<0?-50+Math.random():s.j*2+s.l+(s.l?100:0);if(k===old)sc-=200;if(sc>bs){bs=sc;best=k}});return best}
function whStockReset(){WHJ.stock=[...Array(WH_LN.n)].map(whEmptyLane);
 const n=Math.round(whRand(WH_STOCK0)),ts=[...Array(n)].map(()=>-whRand(WH_AGE0)).sort((p,q)=>p-q);
 // spread over some of the lanes round-robin (so every lane front holds some of the oldest), each from its front
 const used=[...Array(WH_LN.n).keys()].sort(()=>Math.random()-.5).slice(0,Math.min(WH_LN.n,Math.ceil(n/18)+2+Math.floor(Math.random()*3)));
 // (two at a time: a floor position's bottom and top racks were stored one after the other, as a put-away does)
 for(let i=0;i<ts.length;i+=2)for(let g=0;g<used.length;g++){const ln=WHJ.stock[used[(i/2+g)%used.length]],s=whPutSpot(ln);if(s&&s.l===0){
  ln.cells[s.j][0]={t:ts[i],nFull:RACK_N};if(i+1<ts.length)ln.cells[s.j][1]={t:ts[i+1],nFull:RACK_N};break}}
 WHJ.dirty=true}
const _whM=new T.Matrix4(),_whQ=new T.Quaternion(),_whV=new T.Vector3(),_whO=new T.Vector3(1,1,1),_whY=new T.Vector3(0,1,0);
const WH_BLK=4; // lanes per instanced block of stored racks
function whDraw(){if(!WHJ.dirty||!WHJ.im)return;WHJ.dirty=false;const F=RACK_FRONT,m2=new T.Matrix4();
 _whQ.setFromAxisAngle(_whY,WH.yaw(WH.ed));
 WHJ.im.forEach(({shell,jugs,caps},bi)=>{let n=0,q=0;
  for(let k=bi*WH_BLK;k<Math.min(WH_LN.n,(bi+1)*WH_BLK);k++)WHJ.stock[k].cells.forEach((c,j)=>c.forEach((r,l)=>{if(!r)return;const s=WH.slot(k,j,l);_whM.compose(_whV.set(s.x,s.y,s.z),_whQ,_whO);shell.setMatrixAt(n++,_whM);
   for(const f of F){m2.multiplyMatrices(_whM,f);jugs.setMatrixAt(q,m2);caps.setMatrixAt(q,m2);q++}}));
  shell.count=n;jugs.count=caps.count=q;shell.instanceMatrix.needsUpdate=jugs.instanceMatrix.needsUpdate=caps.instanceMatrix.needsUpdate=true})}
// Seen from inside the factory, the stored racks only show through the shared wall's two openings (the forklift drive
// opening and the walk-through doorway): with neither in view they aren't drawn. Called by drawMain (parts.js).
const _whF=new T.Frustum(),_whPV=new T.Matrix4(),_whB=new T.Box3();
function whCull(){if(!WH||!WHJ.im)return;const c=cam.position;let on=true;
 if(HALL&&c.x>HALL.x0&&c.x<HALL.x1&&c.z>HALL.z0&&c.z<HALL.z1&&!inWH(c.x,c.z,.3)){
  cam.updateMatrixWorld();_whPV.multiplyMatrices(cam.projectionMatrix,_whPV.copy(cam.matrixWorld).invert());_whF.setFromProjectionMatrix(_whPV);
  on=[[WH_DRIVE.d0,WH_DRIVE.d1],[WH_WALK.d-WH_WALK.w/2,WH_WALK.d+WH_WALK.w/2]].some(([a,b])=>{_whB.makeEmpty();
   for(const d of[a-.3,b+.3])for(const s of[-.8,.8]){const p=WH.P(s,d);_whB.expandByPoint(_whV.set(p[0],0,p[1]));_whB.expandByPoint(_whV.set(p[0],6,p[1]))}return _whF.intersectsBox(_whB)})}
 for(const o of WHJ.im)o.shell.visible=o.jugs.visible=o.caps.visible=on}

// ---------- trailers ----------
const whDocked=()=>WHJ.trs.filter(tk=>tk.ph==='docked');
// can trailer tk take another rack now (docked, not leaving, room counting the ones on their way)?
const whTrOpen=tk=>tk.ph==='docked'&&!tk.closing&&tk.n+tk.res<WH_TR_N;
// does trailer tk want racks pulled from storage? (the line has stopped, or the line alone won't fill it in time)
function whNeedsFifo(tk){if(!whTrOpen(tk))return false;const left=tk.due-WHJ.t,spots=WH_TR_N-tk.n-tk.res;
 return WHJ.t-WHJ.lastOff>WH_IDLE||spots*WHJ.gap>left}
function whTrucks(dt){
 if(WHJ.nextT!=null&&WHJ.t>=WHJ.nextT){const busy=WHJ.trs.filter(tk=>tk.ph!=='off'&&tk.ph!=='leave').length,free=WHJ.trs.filter(tk=>tk.ph==='off');
  // (both walls get trailers: the next one goes to the side with fewer in, on a tie the other side from the last one)
  if(busy<WH_TR_MAX&&free.length){const on=far=>WHJ.trs.filter(tk=>tk.ph!=='off'&&tk.ph!=='leave'&&!!tk.far===far).length,fs=[false,true].filter(far=>free.some(tk=>!!tk.far===far));
   const side=fs.length<2?fs[0]:on(false)!==on(true)?on(true)<on(false):!WHJ.lastFar,tk=rnd(free.filter(tk=>!!tk.far===side));WHJ.lastFar=side;Object.assign(tk,{ph:'arrive',t:0,n:0,res:0,closing:false,short:0,off:TDIST,fifo:0,livn:0});tk.cabM.color.set(rnd(TRUCK_CAB));truckRacks(tk);tk.g.visible=true;
   WHJ.nextT=WHJ.t+whRand(WH_TR_GAP);whLog('arrive',{dock:tk.dock+1})}
  else WHJ.nextT=WHJ.t+3}
 // the dock door's roll-up shutter (whbuild.js): up while a trailer is backing in, at the dock or pulling out; it takes 1.7 s to come down, so it starts
 // before the trailer is gone and is shut when the trailer is taken away (it used to vanish in the open doorway)
 WHJ.trs.forEach(tk=>{const d=WH.dockDoors&&WH.dockDoors[tk.dock];if(!d)return;const want=tk.ph==='off'||tk.ph==='leave'&&tk.t>=WH_LEAVE-1.8?0:1;tk.dv=tk.dv==null?want:tk.dv+Math.max(-dt*.6,Math.min(dt*.6,want-tk.dv));if(tk.dv!==tk.dvSet){tk.dvSet=tk.dv;d.set(tk.dv)}});
 for(const tk of WHJ.trs){if(tk.ph==='off')continue;tk.t+=dt;
  if(tk.ph==='arrive'){const f=Math.min(1,tk.t/WH_ARRIVE),e=1-(1-f)*(1-f);tk.off=TDIST*(1-e);
   if(f>=1){tk.ph='docked';tk.off=0;tk.t=0;tk.due=WHJ.t+whRand(WH_TR_DWELL);say(`An empty trailer backed in at warehouse dock ${tk.dock+1}.`);whLog('docked',{dock:tk.dock+1,due:tk.due})}}
  else if(tk.ph==='docked'){
   if(!tk.closing&&(tk.n>=WH_TR_N||WHJ.t>=tk.due-WH_CLOSE))tk.closing=true;                  // full, or time's up (no new run in at the very end)
   if(tk.closing&&(tk.n>=WH_TR_N||WHJ.t>=tk.due)&&!whTokHeld('tr'+tk.dock,null)){tk.ph='leave';tk.t=0;                  // and nobody's inside or on the way in
    if(tk.n>=WH_TR_N)say(`The trailer at dock ${tk.dock+1} is full (${WH_TR_N} racks). It's pulling out.`);
    else{WHJ.short++;say(`The trailer at dock ${tk.dock+1} had to leave short: ${tk.n} of ${WH_TR_N} racks.`)}
    whLog('leave',{dock:tk.dock+1,n:tk.n,late:WHJ.t-tk.due})}}
  else if(tk.ph==='leave'){const f=Math.min(1,tk.t/WH_LEAVE);tk.off=TDIST*f*f;if(f>=1){tk.ph='off';tk.g.visible=false}}
  placeTruck(tk)}}

// ---------- jobs ----------
function whLog(ev,o){WHJ.log.push(Object.assign({t:+WHJ.t.toFixed(2),ev},o||{}));if(WHJ.log.length>4000)WHJ.log.shift()}
function whJobsTick(){const rl=rackLine,J=[];if(!rl)return;
 // racks coming off the line: when a full one first sits on the outfeed, for the line-stopped clock and the gap estimate
 const r=rackHere(rl.L[5]);if(r&&r!==WHJ.offR){WHJ.offR=r;if(WHJ.lastOffSeen!=null)WHJ.gap=WHJ.gap*.7+.3*Math.min(120,WHJ.t-WHJ.lastOffSeen);WHJ.lastOffSeen=WHJ.t}
 if(r||rl.L[5].r||rackHere(rl.L[4]))WHJ.lastOff=WHJ.t;                                         // a rack is coming / waiting
 // (Clear Outfeed Faster, Justin Dec 22 2026: the job goes out early, while the load robot's rack is nearly full or a
 // full one is rolling down, so a forklift is already waiting at the outfeed's entry when the rack gets there: whLeg's
 // waitOut step)
 const l2=rackHere(rl.L[2]);if(l2&&(l2!==WHJ.l2r||l2.nFull!==WHJ.l2n)){WHJ.l2r=l2;WHJ.l2n=l2.nFull;if(l2.nFull>0)WHJ.l2t=WHJ.t} // last time the load robot put bottles in a rack (whSpare)
 const soon=!!l2&&l2.nFull>=RACK_N-WH_OUT_EARLY||!!rl.L[3].r&&rl.L[3].r.nFull>=RACK_N||!!rl.L[4].r;
 if(!WHJ.outBusy&&(rl.L[5].r||rackHere(rl.L[4])||soon))J.push({k:'out'});
 whDocked().filter(whNeedsFifo).sort((p,q)=>p.res-q.res||p.due-q.due).forEach(tk=>J.push({k:'pull',tk}));
 WHJ.jobs=J}
// forklifts other than f busy with a FIFO pull (one is always kept free for the outfeed: with far-dock runs a pull
// takes ~30 s, so the first rack after a stop would wait that long; two while the racks come fast)
const whPullers=f=>forks.filter(o=>o.wh&&o!==f&&o.job&&o.job.k==='pull').length;
// (Clear Outfeed Faster, Justin Dec 22 2026) while the line is sending racks, a pull starts only if two other AI
// forklifts stay free (no job, nothing on its forks; three while racks come faster than every WH_GAP2 s): one for the
// rack on its way now and one already waiting in a bay for the next, while the first is still out at a trailer. A
// forklift loaded and waiting its turn at a trailer isn't free (the old puller count missed those).
function whSpare(f){if(WHJ.t-WHJ.lastOff>WH_IDLE&&WHJ.t-(WHJ.l2t||0)>WH_IDLE)return true; // (the line counts as stopped only when the load robot isn't filling a rack either)
 if(typeof fkLeaveOut==='function'&&fkLeaveOut(f))return true;   // (Forklift Driver: the outfeed is the player's, no need to keep AI free for it)
 return forks.filter(o=>o.wh&&o!==f&&o.ctl==='ai'&&!o.job&&!o.load).length>=(WHJ.gap<WH_GAP2?3:2)}
// (Clear Outfeed Faster) the outfeed job goes to the free AI forklift with the shortest road to it, not whichever
// plans first (one that has just set a rack down at a far trailer would take twice as long)
const whRoadLen=(e0,e1)=>{const r=whRoute(e0[0],e0[1],e1[0],e1[1]);if(!r)return 1e9;let L=0;for(let i=1;i<r.length;i++)L+=Math.hypot(r[i][0]-r[i-1][0],r[i][1]-r[i-1][1]);return L};
function whOutNearest(f){if(f.ctl!=='ai'||!f.stop)return true;const e=whStop('out').e,me=whRoadLen(f.stop.e,e);
 return !forks.some(o=>o.wh&&o!==f&&o.ctl==='ai'&&!o.job&&!o.load&&!o.plan&&o.stop&&o.k>=o.steps.length&&!(typeof fkLeaveOut==='function'&&fkLeaveOut(o))&&whRoadLen(o.stop.e,e)<me-3)}
// claim a job for forklift f (it's empty and free); returns the job or null
function whNextJob(f){
 for(const j of WHJ.jobs){
  if(j.k==='out'&&!WHJ.outBusy&&!(typeof fkLeaveOut==='function'&&fkLeaveOut(f))&&!forks.some(o=>o.wh&&o!==f&&o.toks.includes('out'))&&whOutNearest(f)){WHJ.outBusy=f; // (not while another still stands at the nose: it would wait on its spot)
  return {k:'out',from:whStop('out')}}
  if(j.k==='pull'&&!(typeof fkLeavePull==='function'&&fkLeavePull(f,j.tk))&&whNeedsFifo(j.tk)&&whPullers(f)<(WHJ.t-WHJ.lastOff>WH_IDLE?WHF_N-1:WHF_N-(WHJ.gap<WH_GAP2?2:1))&&whSpare(f)){const k=whOldest();if(k<0)continue;const ln=WHJ.stock[k];if(ln.lock||whTokHeld('L'+k,f))continue;const s=whPickSpot(ln);
   ln.lock=f;j.tk.res++;return {k:'pull',tk:j.tk,lane:k,from:whStop('front',{k,j:s.j,l:s.l})}}}
 return null}
// where the rack on f's forks goes: a docked trailer (the one leaving first) or a storage lane; reserves it
function whDest(f,job){
 const tks=WHJ.trs.filter(whTrOpen).sort((p,q)=>p.due-q.due);
 if(job.tk&&!whTrLive(job.tk)){job.tk.res=Math.max(0,job.tk.res-1);job.tk=null}
 const tk=job.tk||tks[0];
 if(tk){if(!job.tk){tk.res++;job.tk=tk}return whStop('tr',{tk,i:Math.max(0,TRUCK_N-1-tk.n)})}
 const k=whPutLane();if(k<0){if(!WHJ.full){WHJ.full=true;say('The warehouse is full. Full racks are waiting on the outfeed.')}return null}
 WHJ.full=false;const ln=WHJ.stock[k],s=whPutSpot(ln);ln.lock=f;job.lane=k;return whStop('back',{k,j:s.j,l:s.l})}
function whJobDone(f,job){if(WHJ.outBusy===f)WHJ.outBusy=null;whLog('done',{f:f.id,k:job.k,to:job.to})}
// pick up at a stop: true if a rack is now on the forks
function whPick(f,st){
 if(st.kind==='out'){const r=rackHere(rackLine.L[5]);if(!r)return false;f.load={t:WHJ.t,nFull:r.nFull,from:'line'};dropRack(r);WHJ.outBusy=null;f.job.live=1;whLog('pickOut',{f:f.id,n:r.nFull})}
 else{const ln=WHJ.stock[st.k],c=ln.cells[st.j];const rk=c[st.l];if(!rk)return false;
  let older=false;WHJ.stock.forEach((l2,k)=>l2.cells.forEach((cc,j)=>cc.forEach((x,l)=>{if(x&&x!==rk&&!(k===st.k&&j===st.j)&&x.t<rk.t)older=true})));
  whLastPull={t:rk.t,lane:st.k,older};c[st.l]=null;ln.lock=null;f.load={t:rk.t,nFull:rk.nFull,from:'wh'};WHJ.pulled++;WHJ.dirty=true;
  whLog('pull',{f:f.id,lane:st.k,j:st.j,l:st.l,rt:rk.t,older,tk:f.job.tk&&f.job.tk.dock+1})}
 setFull(f.rk.full,f.load.nFull);f.rk.ret.count=0;f.rk.g.visible=true;return true}
// set down at a stop
function whDrop(f,st){const ld=f.load;if(!ld)return false;
 if(st.kind==='tr'){const tk=st.tk;tk.n++;tk.res=Math.max(0,tk.res-1);truckRacks(tk);WHJ.shipped++;if(ld.from==='line'){WHJ.live++;tk.livn++}else tk.fifo++;
  whLog('load',{f:f.id,dock:tk.dock+1,n:tk.n,from:ld.from,left:tk.due-WHJ.t})}
 else if(st.kind==='back'){const ln=WHJ.stock[st.k];ln.cells[st.j][st.l]={t:WHJ.t,nFull:ld.nFull};/* stored now, also a pulled rack put back (its trailer left): it's behind newer ones in its lane */;ln.lock=null;WHJ.stored++;WHJ.dirty=true;
  whLog('store',{f:f.id,lane:st.k,j:st.j,l:st.l,from:ld.from})}
 f.load=null;f.rk.g.visible=false;return true}

// ---------- forklifts ----------
function whForks(L){const out=[];
 for(let i=0;i<Math.min(WHF_N,WH_PARK.length);i++){const f=forkliftModel();f.rk.ret.count=0;setFull(f.rk.full,0);f.rk.g.visible=false;
  Object.assign(f,{kind:'wh',wh:1,ctl:'ai',id:i,steps:[],k:0,t:0,hold:[],job:null,plan:null,load:null,toks:[],seq:i,stop:null,x:0,z:0,hd:0,cy:WHF_CAR0,wait:0,blockT:0});
  whPark(f,i);out.push(f)}
 return out}
function whPark(f,i){const st=whStop('park',{i});f.stop=st;f.park=i;f.x=st.p[0];f.z=st.p[1];
 const e=WH.P(...st.e);f.hd=whHd([st.p[0]-e[0],st.p[1]-e[1]]);f.seq=i-10;f.hold=[{s:whPose(f.x,f.z,f.hd),k:-1,q:f.seq}];f.toks=['P'+i];f.steps=[];f.k=0;f.job=null;f.plan=null;f.load=null;
 f.cy=WHF_CAR0;f.rk.g.visible=false;whPlace(f)}
function whPlace(f){f.g.position.set(f.x,0,f.z);f.g.rotation.y=f.hd;f.car.position.y=f.cy}
// the steps and footprint of a leg from f's stop to stop T; then (at T) the act steps
function whLeg(f,T,acts){const S=f.stop,se=WH.P(...S.e),te=WH.P(...T.e),route=whRoute(S.e[0],S.e[1],T.e[0],T.e[1]);if(!route)return null;
 const steps=[],shapes=[];let p=[f.x,f.z],lastHd=f.hd;
 const go=(q,rev)=>{if(Math.hypot(q[0]-p[0],q[1]-p[1])<.01)return;const want=whHd([q[0]-p[0],q[1]-p[1]])+(rev?Math.PI:0),hd=lastHd;lastHd=want;
  const turn=Math.abs(((want-hd)%(2*Math.PI)+3*Math.PI)%(2*Math.PI)-Math.PI)>.03;
  steps.push({go:q,rev,hd2:want});const si=steps.length-1;if(turn)shapes.push({s:whCirc(p),k:si});shapes.push({s:whSweep(p,q,rev),k:si});p=q};
 go(se,1);                                                                   // straight back out of the stop
 steps.push({lift:f.load?WHF_CAR:WHF_CAR0});
 // (long straight runs are cut into pieces of at most WHF_CHUNK m, so they're given back bit by bit as it passes)
 for(let i=1;i<route.length;i++){const q=WH.P(...route[i]),L=Math.hypot(q[0]-p[0],q[1]-p[1]),n=Math.max(1,Math.ceil(L/WHF_CHUNK)),p0=p;
  for(let c=1;c<=n;c++)go([p0[0]+(q[0]-p0[0])*c/n,p0[1]+(q[1]-p0[1])*c/n])}
 const y=T.y==null?WHF_CAR0:T.y-.06+(f.load?.12:-.04);steps.push({lift:y});   // forks at the right height before going in
 if(T.kind==='out'&&!f.load)steps.push({waitOut:1});                          // wait at the outfeed's entry until the rack is on the last slot
 go(T.p);const last=steps.length-1;
 shapes.push({s:whPose(T.p[0],T.p[1],whHd([T.p[0]-te[0],T.p[1]-te[1]])),k:last}); // standing at the stop (checked with the last drive in)
 for(const a of acts)steps.push(a);
 return {steps,shapes,T}}
// dead ends (the outfeed nose, a trailer, a storage lane, a parking bay): one forklift in each at a time. A forklift
// takes the token of where it's going when it sets off and gives back the one it's leaving once it has backed out.
const whTok=T=>T.kind==='out'?'out':T.kind==='tr'?'tr'+T.tk.dock:T.kind==='park'?'P'+T.i:'L'+T.k;
const whTokHeld=(t,f)=>forks.some(o=>o.wh&&o!==f&&o.toks.includes(t));
// start the leg to T if nobody else is in (or on the way into) that dead end
function whTry(f,T,acts){const tok=whTok(T);if(whTokHeld(tok,f)){f.blockT++;f.blockTo=T.id;return false}
 const lg=whLeg(f,T,acts);if(!lg)return false;
 const cur={s:f.hold[0]?f.hold[0].s:whPose(f.x,f.z,f.hd),k:-1,q:f.hold[0]?f.hold[0].q:f.seq};
 f.seq=++WHJ.seq;f.steps=lg.steps;f.k=0;f.t=0;f.gk=-1;f.hold=[cur,...lg.shapes.map(h=>Object.assign(h,{q:f.seq}))];f.dest=T;
 f.srcTok=f.stop?whTok(f.stop):null;if(!f.toks.includes(tok))f.toks.push(tok);
 // (Clear Outfeed Faster) an empty forklift setting off for the outfeed (or one backing out of it with the rack, so
 // the road to the outfeed clears sooner) goes ahead of every AI leg that hasn't moved yet (still at its stop, first step not started): those get a later turn (seq), so they wait on this leg instead of
 // it waiting on their whole reserved route. Where they stand still counts (their stop pose keeps its old turn), and
 // one standing on this leg's way isn't moved back, so the order stays strict and nobody waits on someone waiting for them.
 if(T.kind==='out'&&!f.load||f.stop&&f.stop.kind==='out'&&f.load)for(const o of forks)if(o!==f&&o.wh&&o.ctl==='ai'&&o.steps.length&&o.k===0&&o.gk!==0&&o.hold[0]&&o.hold[0].k===-1&&!lg.shapes.some(h=>whHit(h.s,o.hold[0].s))&&!forks.some(p=>p!==o&&p!==f&&p.wh&&p.hold.some(h=>h.k>=0&&whHit(h.s,o.hold[0].s)))){ // (and no other forklift's road crosses where o stands: moving o back then could make a 3-way wait)
  o.seq=++WHJ.seq;for(const h of o.hold)if(h.k>=0)h.q=o.seq}
 whLog('leg',{f:f.id,from:f.stop&&f.stop.id,to:T.id,load:!!f.load});return true}
// may f drive step k now? Not while any of that step's footprint overlaps what a forklift that set off EARLIER still
// holds (its road ahead, or where it stands). Earlier legs go first, so nobody ever waits on someone waiting for them.
function whGate(f){const mine=f.hold.filter(h=>h.k===f.k);if(!mine.length)return true;
 if(typeof fkGate==='function'&&!fkGate(mine.map(h=>h.s)))return false; // the player's forklift (fkplay.js) is in the way of this step
 for(const o of forks){if(o===f||!o.wh)continue;for(const h of o.hold){if(h.q>=f.seq)continue;for(const m of mine)if(whHit(h.s,m.s)){f.blockBy=o.id;return false}}}
 return true}
// a free parking bay for f (nobody else's, the player's truck included): its own one (f.id) if that's free and on the
// side wanted (far: true / false / null = either), else the first free one there (near bays first, from the outfeed end)
function whFreePark(f,far){const used=forks.filter(o=>o.wh&&o!==f).map(o=>o.park),ok=i=>!used.includes(i)&&(far==null||whParkFar(i)===far);
 if(f.id>=0&&f.id<WH_PARK.length&&ok(f.id))return f.id;for(let i=0;i<WH_PARK.length;i++)if(ok(i))return i;return -1}
// what to do at a stop now: {T: stop or a function giving it when the leg starts, acts} for the next leg, or null to
// wait. Claims (a job, a lane, a trailer spot) are made once here and kept until the leg starts (f.plan).
const W_PICK=T=>[{act:'pick'},{lift:T.y-.06+.12}],W_DROP=T=>[{lift:T.y-.06},{act:'drop'},{lift:T.y-.11}];
const whTrLive=tk=>tk&&tk.ph==='docked'&&!tk.closing;
function whPlan(f){
 if(f.load){const T=whDest(f,f.job);if(!T)return null;f.job.to=T.kind;
  return T.kind==='tr'?{tk:T.tk,T:()=>whStop('tr',{tk:T.tk,i:Math.max(0,TRUCK_N-1-T.tk.n)})}:{T}}
 if(f.job&&!f.job.got)return {T:f.job.from};
 if(f.job){whJobDone(f,f.job);f.job=null}
 const j=whNextJob(f);if(j){f.job=j;return {T:j.from}}
 if(f.stop.kind!=='park'){let i=whFreePark(f,false);if(i<0)i=whFreePark(f,null);
  if(WHJ.t-WHJ.lastOff<=WH_IDLE){const u=forks.filter(o=>o.wh&&o!==f).map(o=>o.park),j=WH_PARK.findIndex((_,x)=>!whParkFar(x)&&!u.includes(x));if(j>=0)i=j} // the line is sending racks: wait in the bay nearest the outfeed
  if(i<0)return null;f.park=i;
  return {T:whStop('park',{i})}}
 return null}
// drive (loaded) to the free parking bay nearest the dock of trailer stop T (on that trailer's wall) and wait there; keeps f.plan
function whStage(f,T){const used=forks.filter(o=>o.wh&&o!==f).map(o=>o.park);let b=-1,bd=1e9;
 const fa=WH.ad(f.x,f.z)[0],far=T.e[1]>WH_D/2;WH_PARK.forEach((q,i)=>{if(used.includes(i)||whParkFar(i)!==far)return;const d=Math.abs(q[0]-T.e[0])+((q[0]-T.e[0])*(fa-T.e[0])<0?12:0);if(d<bd){bd=d;b=i}}); // the near side of its door: no crossing in front of it
 if(b<0)return false;
 const st=whStop('park',{i:b});if(!whTry(f,st,[]))return false;f.park=b;whLog('stage',{f:f.id,i:b});return true}
// does the forklift holding what f wants wait (maybe through others) for something f holds?
function whCycle(f){let o=f,seen=new Set();
 for(let n=0;n<forks.length+1;n++){const w=o.want;if(!w)return false;const h=forks.find(x=>x.wh&&x!==o&&x.toks.includes(w));if(!h)return false;
  if(h===f)return true;if(seen.has(h))return false;seen.add(h);o=h}
 return false}
// back out of the way to a parking bay (empty: drop the job; loaded: keep the rack and its trailer spot, give back a lane)
function whYield(f){if(!f.load)whCancel(f);
 else if(f.job&&f.job.lane!=null&&WHJ.stock[f.job.lane]&&WHJ.stock[f.job.lane].lock===f&&f.job.k!=='pull'){WHJ.stock[f.job.lane].lock=null;f.job.lane=null}
 let i=whFreePark(f,false);if(i<0)i=whFreePark(f,null);if(i<0){f.plan=null;return}f.park=i;
 f.plan={T:whStop('park',{i})};whLog('yield',{f:f.id,load:!!f.load})}
// give up a pull whose trailer has gone before the rack was picked (unlock the lane, free the trailer spot)
function whCancel(f){const j=f.job;if(!j)return;if(j.k==='pull'){WHJ.stock[j.lane].lock=null;if(j.tk)j.tk.res=Math.max(0,j.tk.res-1)}
 if(WHJ.outBusy===f)WHJ.outBusy=null;whLog('cancel',{f:f.id,k:j.k});f.job=null}
function whFork(f,dt){
 // at a stop with nothing to run: plan the next leg (once), then start it when its footprint is free
 if(f.k>=f.steps.length){f.steps=[];f.k=0;
  if(f.plan&&f.plan.tk&&!whTrLive(f.plan.tk)){f.plan.tk.res=Math.max(0,f.plan.tk.res-1);f.job.tk=null;f.plan=null} // trailer leaving: somewhere else
  if(f.plan&&!f.load&&f.job&&f.job.k==='pull'&&!f.job.got&&!whTrLive(f.job.tk)){whCancel(f);f.plan=null}
  if(!f.plan)f.plan=whPlan(f);
  if(f.plan){const T=typeof f.plan.T==='function'?f.plan.T():f.plan.T,acts=T.kind==='park'?[]:f.load?W_DROP(T):W_PICK(T);
   if(T.kind==='tr'&&f.load&&f.stop.kind!=='park'&&whTokHeld(whTok(T),f)&&whStage(f,T)){} // trailer busy: wait in a bay by its door, not here
   else if(whTry(f,T,acts)){f.plan=null;f.tokW=0;f.want=null}
   else if(f.blockTo===T.id&&f.stop.kind!=='park'){f.blockTo=null;f.want=whTok(T); // its dead end is taken: by someone waiting for ours?
    f.tokW=whCycle(f)?(f.tokW||0)+dt:0;if(f.tokW>(f.load?2.5:.6)){f.tokW=0;f.want=null;whYield(f)}}
   else f.want=null}
  if(!f.steps.length)return}
 const s=f.steps[f.k];
 // free footprint pieces already passed
 if(f.hold.length>1){const cur=f.turning?whCirc([f.x,f.z]):whPose(f.x,f.z,f.hd);f.hold=f.hold.filter(h=>h.k>=f.k||whHit(h.s,cur))}
 if(s.waitOut){if(rackHere(rackLine.L[5]))f.k++;else f.wait+=dt}
 else if(s.lift!==undefined){const d=s.lift-f.cy,st=WHF_LIFT*dt;if(whTouch(f,f.x,f.z,f.hd,Math.abs(d)<=st?s.lift:f.cy+Math.sign(d)*st))f.wait+=dt; // the lead is under the forks: don't come down on him
  else if(Math.abs(d)<=st){f.cy=s.lift;f.k++}else f.cy+=Math.sign(d)*st}
 else if(s.act){if(s.act==='pick'){if(whPick(f,f.dest)){f.job.got=1;f.k++}}else{whDrop(f,f.dest);f.k++}}
 else{const dx=s.go[0]-f.x,dz=s.go[1]-f.z,d=Math.hypot(dx,dz);
  if(d<.01){f.x=s.go[0];f.z=s.go[1];f.k++;f.turning=false}
  else if(f.gk!==f.k&&!whGate(f)){f.blockT++}                                              // wait for an earlier forklift
  else{f.gk=f.k;const want=Math.atan2(dx,dz)+(s.rev?Math.PI:0),da=((want-f.hd)%(Math.PI*2)+Math.PI*3)%(Math.PI*2)-Math.PI;
   f.turning=Math.abs(da)>.03;
   if(!whLeadAhead(f,s.rev,f.turning)){let nh=f.hd,nx=f.x,nz=f.z;
    if(f.turning)nh+=Math.sign(da)*Math.min(Math.abs(da),WHF_TURN*dt);
    else{nh=want;const v=Math.min(d,(s.rev?WHF_VR:WHF_V)*dt);nx+=dx/d*v;nz+=dz/d*v}
    if(whTouch(f,nx,nz,nh,f.cy)||f.turning&&whTouch(f,nx,nz,nh+Math.sign(da)*Math.min(Math.abs(da),WHF_LOOK),f.cy))f.wait+=dt; // would touch the lead: wait till he moves
    else if(typeof fkBlocks==='function'&&fkBlocks(f,nx,nz,nh))f.wait+=dt; // would touch the player's forklift (fkplay.js): wait
    else{f.hd=nh;f.x=nx;f.z=nz}}
   else f.wait+=dt}}
 if(f.srcTok&&f.k>=1){if(f.srcTok!==whTok(f.dest))f.toks=f.toks.filter(t=>t!==f.srcTok);f.srcTok=null} // backed out of where it was
 if(f.k>=f.steps.length){f.stop=f.dest;f.hold=[{s:whPose(f.x,f.z,f.hd),k:-1,q:f.seq}];f.turning=false}
}
// is the lead standing within WHF_LEAD m of where this forklift is going?
function whLeadAhead(f,rev,turning){if(typeof player==='undefined'||!player||(typeof FK!=='undefined'&&FK.on))return false; // (forklift driver role: the lead is on a forklift, fkBlocks instead)
 const px=player.position.x-f.x,pz=player.position.z-f.z;
 if(turning)return Math.hypot(px,pz)<WHF_RT+.3;
 const u=[Math.sin(f.hd)*(rev?-1:1),Math.cos(f.hd)*(rev?-1:1)],al=px*u[0]+pz*u[1],lat=Math.abs(px*u[1]-pz*u[0]);
 return al>0&&al<(rev?WHF_B:WHF_F)+WHF_LEAD&&lat<WHF_HW+.45}
// ---- forklifts are solid to the lead (Justin, Dec 22 2026) ----
// What of forklift f is solid, standing at (x,z) turned hd with its carriage at cy: the body (counterweight to mast, driver
// and guard), the carriage with its forks, and a rack on them. Turned boxes as whPose's, with heights y0..y1.
const WHF_LOOK=.3,WHF_GAP=.06; // while turning it also looks this far round (rad); it stops this far (m) off the lead
function whSolids(f,x,z,hd,cy){const u=[Math.sin(hd),Math.cos(hd)],b=(z0,z1,hw,y0,y1)=>({t:'b',c:[x+u[0]*(z0+z1)/2,z+u[1]*(z0+z1)/2],u,hl:(z1-z0)/2,hw,y0,y1});
 const r=[b(-1.35,1,.69,0,2.55),b(.9,2.2,.47,cy,cy+.62)];if(f.load)r.push(b(1.8-RACK_D/2,1.8+RACK_D/2,RACK_W/2,cy+.06,cy+.06+RACK_H));return r}
// is a box at the height of a lead whose feet are at y? (forks or a rack up over his head don't count)
const whAtLead=(b,y)=>b.y0<y+GLB_H&&b.y1>y+.02;
// the solid boxes of the forklifts near (x,z), for a lead standing at height y (player.js movePlayer). Line Lead only.
function whNearLead(x,z,y){if(!WH||typeof FK!=='undefined'&&FK.on)return [];const r=[];
 for(const f of forks)if(f.wh&&Math.abs(f.x-x)<4.5&&Math.abs(f.z-z)<4.5)for(const b of whSolids(f,f.x,f.z,f.hd,f.cy))if(whAtLead(b,y))r.push(b);
 return r}
// would forklift f at this pose touch the lead, deeper than it does where it is now? (so it can always move off him)
function whTouch(f,x,z,hd,cy){if(typeof player==='undefined'||!player||typeof FK!=='undefined'&&FK.on)return false;
 const p=player.position;if(Math.abs(p.x-f.x)>5||Math.abs(p.z-f.z)>5)return false;
 const deep=L=>{let m=0;for(const b of L){if(!whAtLead(b,p.y))continue;const dx=p.x-b.c[0],dz=p.z-b.c[1],a=Math.abs(dx*b.u[0]+dz*b.u[1])-b.hl,l=Math.abs(dx*b.u[1]-dz*b.u[0])-b.hw;
  m=Math.max(m,PR+WHF_GAP-(a>0||l>0?Math.hypot(Math.max(0,a),Math.max(0,l)):Math.max(a,l)))}return m};
 const m=deep(whSolids(f,x,z,hd,cy));return m>0&&m>deep(whSolids(f,f.x,f.z,f.hd,f.cy))+1e-6}
// every sim tick (scene.js updateForklifts)
function whSim(dt){if(!WH||!WHJ.L)return;
 if(WHJ.R!==R)whReset();
 WHJ.t+=dt;whTrucks(dt);whJobsTick();
 for(const f of forks)if(f.wh){if(f.ctl==='ai')whFork(f,dt);whPlace(f)}
 whDraw()}
// a new shift: fresh stock, no trailers, forklifts parked, counters zeroed
function whReset(){WHJ.R=R;Object.assign(WHJ,{seq:0,t:0,l2t:0,l2r:null,l2n:0,jobs:[],outBusy:null,lastOff:0,lastOffSeen:null,offR:null,gap:WH_GAP0,shipped:0,stored:0,pulled:0,short:0,live:0,full:false,log:[]});
 WHJ.nextT=whRand(WH_TR_FIRST);whLastPull=null;
 WHJ.trs.forEach(tk=>{Object.assign(tk,{ph:'off',t:0,n:0,res:0,closing:false,off:TDIST});tk.g.visible=false;truckRacks(tk)});
 whStockReset();
 let i=0;for(const f of forks)if(f.wh&&f.ctl!=='player'&&i<WH_PARK.length){f.park=i;whPark(f,i);i++}} // (the player's truck: fkplay.js places it)
// for the HUD / report card (render.js, main.js): see the brief
function whStatus(){if(!WHJ.L)return null;
 const ds=whDocked().sort((p,q)=>p.due-q.due),tr=tk=>{const fifo=whNeedsFifo(tk)||forks.some(f=>f.wh&&f.job&&f.job.k==='pull'&&f.job.tk===tk),live=WHJ.t-WHJ.lastOff<=WH_IDLE;
  return {door:tk.dock+1,side:tk.far?'far':'near',n:tk.n,cap:WH_TR_N,left:Math.max(0,tk.due-WHJ.t),mode:fifo?(live?'both':'fifo'):'live'}};
 return {stock:whCount(),cap:WH_CAP,trailer:ds.length?tr(ds[0]):null,trailers:ds.map(tr),
  next:WHJ.nextT==null?null:Math.max(0,WHJ.nextT-WHJ.t),shipped:WHJ.shipped,stored:WHJ.stored,pulled:WHJ.pulled,short:WHJ.short,live:WHJ.live,full:WHJ.full}}
