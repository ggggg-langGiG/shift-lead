// Shift Lead 3d: the plant around the line (loads after machines.js). Justin, Dec 2026 batch 2, from his photo
// "Overhead View of Line from Top of Washer" (layout and feel only: no people, names or logos):
// - trucks: an 18-wheeler backed up to each open bay door (buildTruck / updateTruck; the forklifts in scene.js work them)
// - big stainless pipes overhead from the washer, on hangers, with labelled pipe bands (buildPipes)
// - along the dock wall: stacks of black racks full of blue jugs, and pallets of cap boxes (buildDockWall)
// Justin (Dec 2026 cleanup batch): the washer platform, every staircase (its stairs and the crossover stairs over the
// belts) and all the floor clutter (work table, tool carts, ladders, hoses, bins, trash cans) are gone: the lead got stuck
// on them and the camera snagged. The floor inside the loop is clear.
// walks: raised walkable surfaces {minx,maxx,minz,maxz,h(x,z)} (world). There are none now; player.js still reads them
// (surfAt / surfMax), so one can come back later without touching the player code.
let walks=[],dockInfo=null;
const surfAt=(x,z)=>{let h=0;for(const w of walks)if(x>=w.minx&&x<=w.maxx&&z>=w.minz&&z<=w.maxz){const y=w.h(x,z);if(y>h)h=y}return h};
// the highest surface under a round body (its middle and four points r out), for the "too high to step onto" test
const surfMax=(x,z,r)=>Math.max(surfAt(x,z),surfAt(x+r,z),surfAt(x-r,z),surfAt(x,z+r),surfAt(x,z-r));
// a seeded random, so the dock-wall stacks land in the same spots every time the world is rebuilt
function seeded(a){return()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
// a cylinder from a to b (world Vector3s)
const _up=new T.Vector3(0,1,0);
function rod(p,a,b,r,m,seg){const d=new T.Vector3().subVectors(b,a),L=d.length(),o=new T.Mesh(new T.CylinderGeometry(r,r,L,seg||16),m);
 o.position.copy(a).addScaledVector(d,.5);o.quaternion.setFromUnitVectors(_up,d.normalize());o.castShadow=r>.05;o.receiveShadow=true;p.add(o);return o}
const V=(x,y,z)=>new T.Vector3(x,y,z);

function buildPlant(){
 walks=[];
 buildPipes();buildFillPipes();
 buildDockWall();
 buildWatchers();
 if(typeof buildDecor==='function')buildDecor(); // the big wall text behind the eye and the wall posters (decor.js)
 if(typeof buildBaler==='function')buildBaler(); // the film baler corner in the warehouse (baler.js)
}

// ---------- crossover stairs over the belt (Justin, Dec 2026 write-up batch) ----------
// One yellow staircase over the main belt on the reject lane's straight, halfway from the lane to the corner
// (below). It is the legit way across to the bulk cap hopper (outside the loop) without hopping the belt (a watcher eye
// writes you up for that). Its whole footprint is a plain solid box for the crew's paths (crew.js walks them over with
// stairWay / stairStep); the lead walks them like a ramp with normal movement (player.js stairPass / stairWalls / stairH).
// Local frame: x across the belt (+x = inside the loop), z along it; the deck is ST_TOP over the floor, ST_N risers a side.
// stairs = the first staircase (the reject lane's); stairsAll = every staircase (Justin, Dec 20 2026: a second one at the
// sniffer's U, sniffStairSpot below). Everything that knows about stairs (player.js, crew.js, render.js) goes through stairsAll.
let stairs=null,stairsAll=[];
// ST_W: how wide the stairs are along the belt (Justin, Dec 18 2026 creator batch: wider, was .8)
const ST_TOP=2.135,ST_N=7,ST_RUN=.30,ST_HALF=.82,ST_W=1.3,ST_FOOT=ST_HALF+(ST_N-1)*ST_RUN; // ST_FOOT: where the bottom tread ends
// Where they stand (Justin, Dec 18 2026). History: just past the capper (right next to the filler), then on the reject
// lane's downstream side halfway to the next corner. Creator batch: mirrored to the lane's OTHER side, the side toward the
// capper (on his layout the lane sits on a straight between two corners: they were 2.6 m below it, now they're above it,
// toward that straight's other corner). stairSpot() works it out from the belt every build: the distance the old
// downstream spot had from the lane, mirrored onto the upstream stretch, but never closer to the lane than ST_GAP of clear
// walking room between the lane's footprint and the stairs (so you can walk up to the lane from both sides along the
// belt), never on a bend and never into another machine. Not attached to the lane: moving the lane just re-works it out.
// If the upstream stretch has no room, the downstream stretch with the same rules. The Real line preset has room on
// neither side (capper 1.4 m before the lane, corner 2.5 m after it), so there they go between the lane and the corner,
// as far from the lane as fits, without the full walking gap. Last resort: ST_AFTER past the capper, sliding on until clear.
const ST_AFTER=48; // map units (2.4 m) from the capper's middle (fallback only)
const ST_GAP=1.4*20; // map units of clear floor kept between the reject lane's footprint and the stairs
// ST_GAP_M: clear floor kept between the stairs and the machine on their other side (the capper on the Real line).
// Justin, Dec 20 2026: the stairs go toward the capper corner, as close to it as this gap allows (was ST_GAP and halfway)
const ST_GAP_M=.8*20;
const stHalf=(o,d)=>(Math.abs(d[0])*o.hw+Math.abs(d[1])*o.hd)*20; // a footprint's half length along the belt, map units
function stairSpot(D){const ri=IX.rej,or=stObj[ri];if(!or)return null;
 const sr=pp[ri],k0=segs.findIndex(g=>!g.bend&&sr>=g.s0-1e-6&&sr<=g.s0+g.len+1e-6);if(k0<0)return null;
 const lh=stHalf(or,beltDir(ri));
 // one stretch of straight belt from the lane toward the corner in direction dir (+1 downstream, -1 upstream):
 // eU = to where the bend starts, cU = to the corner (the bend's middle), mU = to the nearest other machine's footprint
 const stretch=dir=>{let k=k0;while(segs[k+dir]&&!segs[k+dir].bend)k+=dir;
  const edge=dir>0?segs[k].s0+segs[k].len:segs[k].s0;
  let k2=k+dir,far=edge;while(segs[k2]&&segs[k2].bend){far=dir>0?segs[k2].s0+segs[k2].len:segs[k2].s0;k2+=dir}
  let mU=1e9;ST.forEach((_,j)=>{if(j===ri||!stObj[j])return;const u=(pp[j]-sr)*dir;if(u>0)mU=Math.min(mU,u-stHalf(stObj[j],beltDir(j)))});
  return {eU:Math.abs(edge-sr),cU:Math.abs((edge+far)/2-sr),mU}};
 // the old spot's distance (radio batch rule, .8 m stairs): halfway from the lane to the downstream corner, clamped
 const dn=stretch(1),oD=(.4+.1)*20,oldU=(dn.mU>dn.eU&&lh+oD+2<=dn.eU-oD)?Math.min(Math.max(dn.cU/2,lh+oD+2),dn.eU-oD):null;
 const place=(dir,want)=>{const t=stretch(dir),lo=lh+ST_GAP+D,hi=Math.min(t.eU-D-1,t.mU-ST_GAP_M-D);
  return lo>hi?null:sr+dir*Math.min(Math.max(want,lo),hi)};
 const up=place(-1,1e9);if(up!==null)return up; // upstream: as far from the lane (toward the capper) as fits
 const dw=place(1,oldU!==null?oldU:dn.cU/2);if(dw!==null)return dw;
 // no room for the walking gap on either side (the Real line preset: the lane is 1.4 m from the capper and 2.5 m from the
 // corner): the closest fit to the radio batch spot, between the lane and the corner, as far from the lane as fits
 const lo=lh+D+2,hi=Math.min(dn.eU-D-1,dn.mU-D-2);return lo>hi?null:sr+hi}
function buildStairs(){stairs=null;stairsAll=[];
 const ci=IX.cap,oc=stObj[ci];if(oc&&segs.length)buildRejStairs(ci,oc);
 const s2=sniffStairSpot();if(s2)stairsAll.push(makeStairs(s2.s,s2.feet))}
// the first staircase: by the reject lane (stairSpot)
function buildRejStairs(ci,oc){
 const half=stHalf;
 const D=(ST_W/2+.1)*20;
 // if even that fails, the old rule: ST_AFTER past the capper, sliding on down the belt until clear
 let s=stairSpot(D);if(s===null)s=Math.max(pp[ci]+ST_AFTER,pp[ci]+half(oc,beltDir(ci))+D+2);
 // clear of every machine on the belt here, and not on a bend
 for(let k=0;k<40;k++){const hit=ST.some((_,j)=>j!==ci&&stObj[j]&&Math.abs(pp[j]-s)<half(stObj[j],beltDir(j))+D+2-1e-6);
  const sg=segs.find(g=>s>=g.s0&&s<=g.s0+g.len);if(!hit&&sg&&!sg.bend&&s-D>=sg.s0-1e-6&&s+D<=sg.s0+sg.len+1e-6)break;s+=4}
 stairs=makeStairs(s);stairsAll.push(stairs)}
// a staircase's frame at belt distance s: centre x,z, n = across the belt (toward the inside of the loop), d = along it
function stairFrame(s){const sg=segs.find(g=>s>=g.s0&&s<=g.s0+g.len)||segs[segs.length-1],p=at(s);
 const l=Math.hypot(sg.b[0]-sg.a[0],sg.b[1]-sg.a[1])||1,d=[(sg.b[0]-sg.a[0])/l,(sg.b[1]-sg.a[1])/l],n=[-d[1]*inSg,d[0]*inSg]; // along, inside
 const x=wx(p[0]),z=wz(p[1]);return {x,z,n,d,loc:(lx,lz=0)=>[x+n[0]*lx+d[0]*lz,z+n[1]*lx+d[1]*lz]}}
// where you stand at each foot (0 = inside the loop, 1 = outside): straight out from the bottom step, nudged clear if
// something is in the way (null for a foot with no clear spot at all when strict)
function stairFeet(loc,strict){return [1,-1].map(s2=>{for(let k=0;k<=12;k++){const out=.6+.1*(k>>1),al=(k&1?-1:1)*.1*(k>>2),f=loc(s2*(ST_FOOT+out),al);if(!hits(f[0],f[1],0))return f}return strict?null:loc(s2*(ST_FOOT+.6))})}
// build the staircase at belt distance s (model, solid box, feet); returns {x,z,n,d,loc,feet,g,col}
function makeStairs(s,feet0){const F=stairFrame(s),{x,z,n,d,loc}=F,g=new T.Group();g.position.set(x,0,z);g.rotation.y=Math.atan2(-n[1],n[0]);world.add(g);const K=kit(g);
 const yel=M.yel,tread=mat('#d9a514',{metalness:.35,roughness:.55}),nose=mat('#1a1a1a',{roughness:.8});
 // deck over the belt, kick plates, four legs (outside the belt's footprint)
 K.box(ST_HALF*2,.06,ST_W,tread,0,ST_TOP-.03,0);for(const sz of[-1,1])K.box(ST_HALF*2,.12,.03,yel,0,ST_TOP+.06,sz*(ST_W/2+.015));
 for(const sx of[-1,1])for(const sz of[-1,1])K.box(.08,ST_TOP-.06,.08,yel,sx*(ST_HALF-.06),(ST_TOP-.06)/2,sz*(ST_W/2-.06));
 for(const s2 of[-1,1]){
  // treads (each ST_TOP/ST_N higher), black nosing on the front edge, stringers each side, handrails at both edges
  for(let j=1;j<ST_N;j++){const tx=s2*(ST_HALF+(ST_N-j)*ST_RUN-ST_RUN/2),ty=j*ST_TOP/ST_N;
   K.box(ST_RUN+.02,.04,ST_W,tread,tx,ty-.02,0);K.box(.03,.045,ST_W,nose,tx+s2*(ST_RUN/2-.015),ty-.015,0)}
  const run=ST_FOOT+ST_RUN/2-ST_HALF,L=Math.hypot(run,ST_TOP);
  for(const sz of[-1,1]){const st=K.box(L,.2,.05,yel,s2*(ST_HALF+run/2),ST_TOP/2-.08,sz*(ST_W/2+.03));st.rotation.z=Math.atan2(ST_TOP,-s2*run);
   const r0=V(s2*(ST_FOOT+ST_RUN/2),1.0,sz*(ST_W/2+.05)),r1=V(s2*ST_HALF,ST_TOP+1.0,sz*(ST_W/2+.05));
   rod(g,r0,r1,.025,yel,8);rod(g,r0.clone().setY(.5),r1.clone().setY(ST_TOP+.5),.018,yel,8);           // top rail and mid rail
   rod(g,V(r0.x,0,r0.z),r0,.03,yel,8);rod(g,V(r1.x,ST_TOP,r1.z),r1,.03,yel,8)}}                          // posts
 for(const sz of[-1,1]){const a=V(-ST_HALF,ST_TOP+1.0,sz*(ST_W/2+.05)),b=V(ST_HALF,ST_TOP+1.0,sz*(ST_W/2+.05));rod(g,a,b,.025,yel,8);rod(g,a.clone().setY(ST_TOP+.5),b.clone().setY(ST_TOP+.5),.018,yel,8)}
 aoDecal(g,ST_FOOT*2+.3,ST_W+.3,0,0);
 // one solid box over the whole footprint (not walkable, not in the camera's way)
 const cs=[[-ST_FOOT-ST_RUN/2,-ST_W/2-.1],[ST_FOOT+ST_RUN/2,-ST_W/2-.1],[-ST_FOOT-ST_RUN/2,ST_W/2+.1],[ST_FOOT+ST_RUN/2,ST_W/2+.1]].map(([a,b])=>loc(a,b));
 const col={minx:Math.min(...cs.map(c=>c[0])),maxx:Math.max(...cs.map(c=>c[0])),minz:Math.min(...cs.map(c=>c[1])),maxz:Math.max(...cs.map(c=>c[1])),nocam:true,stairs:true};
 colliders.push(col);const feet=feet0||stairFeet(loc);
 return {x,z,n,d,loc,feet,g,col}}
// ---------- second crossover stairs, at the sniffer's U (Justin, Dec 20 2026: "a staircase at the U where the sniffer
// is ... so I can get on that side") ----------
// The sniffer's own leg of the U is too short (its footprint fills it), so they go over the next straight on either side
// of it (the U's bottom run toward the decapper, or its top run toward the leak tester), at the spot closest to the
// sniffer that: is on a straight piece (the deck and treads never over a bend), keeps ST_GAP of clear floor from the
// sniffer's footprint (and its bin) and ST_GAP_M from every other machine and solid box, keeps ST_SB_BELT clear of any
// other belt (the bends included), crosses no robot fence, stays ST_GAP from the first staircase, and has clear floor at
// both feet inside the walls. None fits (other layouts): no second staircase.
const ST_SB_BELT=.3; // m of clear floor between the stairs' box and any belt they don't cross
const ST_SB_MAX=6;  // m: the stairs' middle at most this far from the sniffer's (or it isn't "at the sniffer" any more: no second stairs)
function sniffStairSpot(){const si=IX.sniff,os=stObj[si];if(!os||!segs.length)return null;
 const sp=pp[si],k0=segs.findIndex(g=>!g.bend&&sp>=g.s0-1e-6&&sp<=g.s0+g.len+1e-6);if(k0<0)return null;
 const D=(ST_W/2+.1)*20,LE=ST_FOOT+ST_RUN/2,BW=ST_W/2+.1,sx=os.cx,sz=os.cz;
 // the next straight run (non-bend pieces in a row) past the bends on side dir of the sniffer's own straight
 const run=dir=>{let k=k0;while(segs[k+dir]&&!segs[k+dir].bend)k+=dir;k+=dir;if(!segs[k]||!segs[k].bend)return null;
  while(segs[k]&&segs[k].bend)k+=dir;if(!segs[k])return null;const ks=[];while(segs[k]&&!segs[k].bend){ks.push(k);k+=dir}
  const a=Math.min(...ks),b=Math.max(...ks);return {ks,s0:segs[a].s0,s1:segs[b].s0+segs[b].len}};
 const box=(loc,m)=>{const cs=[[-LE,-BW],[LE,-BW],[-LE,BW],[LE,BW]].map(([a,c])=>loc(a,c)),X=cs.map(c=>c[0]),Z=cs.map(c=>c[1]);
  return {minx:Math.min(...X)-m,maxx:Math.max(...X)+m,minz:Math.min(...Z)-m,maxz:Math.max(...Z)+m}};
 const ov=(a,c)=>a.minx<c.maxx&&a.maxx>c.minx&&a.minz<c.maxz&&a.maxz>c.minz;
 const sOwn=c=>c.st===si||c.bin===si; // the sniffer and its bin (scene.js buildWorld)
 const cand=[];
 for(const dir of[-1,1]){const r=run(dir);if(!r)continue;
  for(let s=r.s0+D+1;s<=r.s1-D-1;s+=2){const F=stairFrame(s);const dd=Math.hypot(F.x-sx,F.z-sz);if(dd<=ST_SB_MAX)cand.push({s,F,ks:r.ks,dd,dir})}}
 // closest to the sniffer first; on a near tie the run on the upstream side (toward the decapper: on the Real line the U's
 // bottom run, whose inside foot is out on the open floor between the decapper and the sniffer)
 cand.sort((a,b)=>(a.dd+(a.dir>0?.25:0))-(b.dd+(b.dir>0?.25:0)));
 const pb=HALL.pb,firstB=stairs?box(stairs.loc,ST_GAP/20):null;
 for(const c of cand){const L=c.F.loc,B0=box(L,0);
  if(B0.minx<pb.x0||B0.maxx>pb.x1||B0.minz<pb.z0||B0.maxz>pb.z1)continue;
  if(firstB&&ov(B0,firstB))continue;
  if(colliders.some(q=>!q.walk&&ov(box(L,sOwn(q)?ST_GAP/20:ST_GAP_M/20),q)))continue;
  const Bb=box(L,ST_SB_BELT);
  if(segs.some((g,k)=>!g.inW&&!c.ks.includes(k)&&ov(Bb,{minx:Math.min(wx(g.a[0]),wx(g.b[0]))-.42,maxx:Math.max(wx(g.a[0]),wx(g.b[0]))+.42,minz:Math.min(wz(g.a[1]),wz(g.b[1]))-.42,maxz:Math.max(wz(g.a[1]),wz(g.b[1]))+.42})))continue;
  if(fenceLog.some(f=>{for(let t=0;t<=20;t++){const x=f.a[0]+(f.b[0]-f.a[0])*t/20,z=f.a[1]+(f.b[1]-f.a[1])*t/20;if(x>Bb.minx&&x<Bb.maxx&&z>Bb.minz&&z<Bb.maxz)return true}return false}))continue;
  const feet=stairFeet(L,true);if(!feet[0]||!feet[1])continue;
  return {s:c.s,feet}}
 return null}
// the way over the stairs from foot k (0 inside the loop, 1 outside) to the other foot: the start of the stepping zone
// in front of the bottom step, the end of it past the far bottom step, then the far foot. The two stair points carry a
// third number (a marker: crew.js never starts a walker part-way over). Heights and legs come from stairStep below.
// Used by the lead's E climb (player.js) and every walker (crew.js).
function stairWay(k,st=stairs){const s=k?-1:1,QE=stQE(),L=lx=>{const [x,z]=st.loc(lx);return [x,z,0]},f=st.feet[1-k];
 return [L(s*QE),L(-s*QE),[f[0],f[1],0]]}

// ---------- stepping over the stairs (Justin, Dec 19 2026: "each foot lands on each step, no popping") ----------
// Everyone crosses foot over foot: each foot lands on each tread in turn (one tread a step), the body rises (or drops)
// with the stepping leg, and the legs reach the treads with two-bone IK (people.js legIK). It's all worked out from where
// the walker is across the stairs and which way they're heading, so it needs no state of its own: stairStep(x,z,heading).
// q = distance from the stairs' middle toward the side you came from, so q falls as you go. ST_CAD: steps a second.
const ST_RISE=ST_TOP/ST_N,ST_CAD=2.7; // (Justin, Dec 19 2026: 7 steps of .305 x .30 m, the worker's Ascending Stairs step at 2.25 m tall; a step every .37 s: 2.2 felt too slow)
let ST_FALLS=null;
// every footfall [q, height]: two on the floor before, one on each tread, across the deck, each tread down, two after.
// Going up the ankle lands ST_BACK behind the tread's middle, so the toe ends at its front edge and lifts clear of the
// open tread above; going down it lands in the middle (the toe over the edge, like on real stairs).
const ST_BACK=.1;
function stFalls(){if(ST_FALLS)return ST_FALLS;const c=j=>ST_HALF+(ST_N-.5-j)*ST_RUN,F=[],c0=c(0)+ST_BACK;
 F.push([c0+2*ST_RUN,0],[c0+ST_RUN,0]);
 for(let j=0;j<ST_N;j++)F.push([c(j)+ST_BACK,j*ST_RISE]);
 const c8=c(ST_N),nd=3;for(let k=0;k<=nd;k++)F.push([c8-2*c8*k/nd,ST_TOP]);
 for(let j=ST_N-1;j>=0;j--)F.push([-c(j),j*ST_RISE]);
 F.push([-c(0)-ST_RUN,0],[-c(0)-2*ST_RUN,0]);
 return ST_FALLS=F}
const stQE=()=>{const F=stFalls();return (F[0][0]+F[1][0])/2}; // where stepping starts / ends (both feet down)
const stSm=t=>t*t*(3-2*t);
// null off the stairs; else {y: feet height, v: top speed (m/s, the step rate), w: blend in/out at the ends, ...}
function stairStep(x,z,hd){if(!stairsAll.length||hd===undefined)return null;const F=stFalls(),QE=stQE();
 let st=null,lx=0;for(const s of stairsAll){const dx=x-s.x,dz=z-s.z,a=dx*s.n[0]+dz*s.n[1],c=dx*s.d[0]+dz*s.d[1]; // (whichever staircase they're on)
  if(Math.abs(c)<=ST_W/2&&Math.abs(a)<=QE+1e-6){st=s;lx=a;break}}
 if(!st)return null;
 const q=(Math.sin(hd)*st.n[0]+Math.cos(hd)*st.n[1]>0)?-lx:lx;
 return stepAlong(F,q,Math.max(0,Math.min(1,(QE-Math.abs(q))/.3)))}
// the stepping itself, for any list of footfalls F ([q, height], q falling as you go) at q; w = blend in / out.
// Shared by the crossover stairs (above) and the front entrance steps (intro.js entranceStep).
function stepAlong(F,q,w){const m=k=>(F[k][0]+F[k+1][0])/2;
 // between double supports i and i+1: foot F[i] swings to F[i+2], the other stands on F[i+1]
 let i=0;while(i<F.length-3&&q<m(i+1))i++;
 const span=m(i)-m(i+1),u=Math.max(0,Math.min(1,(m(i)-q)/span)),lo=k=>Math.min(F[k][1],F[k+1][1]);
 const a=F[i],b=F[i+2],up=b[1]>a[1]+.01,dn=b[1]<a[1]-.01;
 // the body rides on the lower foot, rising (or dropping) with each step; going down it stays up on the standing leg
 // while the other foot reaches out and down, and only sinks as that foot nears its tread (it looked like sitting down)
 const y=lo(i)+(lo(i+1)-lo(i))*stSm(dn?Math.max(0,(u-.4)/.6):u);
 // going up the foot lifts first, then reaches forward onto the tread; going down it reaches out past the nosing, then drops
 // (down: the whole foot is out past the edge above before it drops, so the heel never sinks into the deck or a tread)
 const fh=up?stSm(Math.max(0,(u-.3)/.7)):dn?stSm(Math.min(1,u/.55)):stSm(u),
  fv=up?stSm(Math.min(1,u*2.5)):dn?stSm(Math.max(0,(u-.25)/.75)):0; // (down: it starts sinking early, so the knee never comes up high)
 const sq=a[0]+(b[0]-a[0])*fh,sy=a[1]+(b[1]-a[1])*fv+Math.sin(Math.PI*u)*(up?.07:dn?.03:.05);
 // upClip: the stair clip only while the stepping foot ends a tread above the standing one (the last step up, onto the
 // deck / landing, ends level: the clip would leave that foot hanging a step high, so it's the walk with leg IK there)
 return {y,q,u,i,up,dn,upClip:up&&b[1]>F[i+1][1]+.01,v:span*ST_CAD,w,from:a[1],bend:up?.14:dn?.04:0,
  sw:[i%2,sq,sy],stc:[(i+1)%2,F[i+1][0],F[i+1][1]]}}
// Going UP with the loaded worker (Justin, Dec 19 2026): his Ascending Stairs clip, played from where he is on the
// stairs (one clip loop = two steps; the foot landing at the end of this step lands at its clip landing time), and his
// root lifted so the standing foot's sole sits on its tread. The stairs are sized to the clip's step (ST_RISE / ST_RUN).
// Going down, on the deck and on the floor: the walk with the legs reaching the treads (stairLegs). False = not handled.
function glbStairPose(m,g){const u=m.userData,G=u.glb;if(!g||!g.upClip||!G||!G.stair||!G.A.stairup)return false;
 // the clip runs from the standing foot's landing (the end of the last step) to the swinging foot's landing (the end of
 // this one), so it never jumps between steps (Justin, Dec 19 2026: it glitched on every step: the two landings in the
 // clip aren't exactly half a loop apart, so the old fixed half-loop step skipped a bit of the clip at each change)
 const sw=g.sw[0],st=g.stc[0],L=G.stair.land,span=((L[sw]-L[st])%1+1)%1||.5,f=((L[st]+g.u*span)%1+1)%1;
 u.clip='stairup';u.clipT=f;
 // the root sits on the standing foot; early in a step it eases over from the foot that's lifting (it was standing a
 // moment ago), so a foot landing a hair high or low never pops the body
 const yS=g.stc[2]-stairSole(G,st,f),yW=g.from-stairSole(G,sw,f),k=stSm(Math.min(1,g.u/.35));
 m.position.y=yW+(yS-yW)*k;return true}
// pose a walker's legs (and arms, unless they carry something) for stairStep g; their root is already at g.y
function stairLegs(root,g,busy){if(!g||!(g.w>0))return;const u=root.userData,w=g.w;
 u.body.position.y=-.04*w*w; // knees never lock straight (eased in, so the hips don't dip before the legs bend to match)
 for(const [side,fq,fy] of[g.sw,g.stc])legIK(root,side,g.q-fq,fy-g.y,w);
 u.bend=Math.max(u.bend||0,g.bend*w);
 if(busy)return;
 // arms swing against the legs: the arm on the stepping leg's side goes back as that leg comes forward
 const s=stSm(g.u),A=g.sw[0]?[u.armR,u.armL]:[u.armL,u.armR],t=[-.3+.6*s,.3-.6*s];
 A.forEach((arm,k)=>{arm.rotation.x+=(t[k]-arm.rotation.x)*w})}

// ---------- watcher eye (Justin, Dec 2026 write-up batch; game.js watchSim runs it) ----------
// One big eyeball hanging from the ceiling (Justin, Dec 18 2026: was four, one over each side of the loop): high over
// the washer, a little toward the walking area, where it can see the whole line. Shut most of the time (two dark lids
// close over the ball); when it's live it opens, blinks now and then and its pupil follows the lead (render.js
// drawWatchers). A red lamp on its mount lights while it's live.
let watchers=[];
const EYE_Y=7.2; // eye centre height over the rack line (Justin, Dec 20 2026: hang it a little lower; was 8.4, from when it hung over the washer's tanks)
const EYE_K=2.9; // how big the eye is (Justin: bigger on Dec 18 2026, 20% then 10% bigger Dec 20, "creepy"; 1 = the old .5 m ball, now 1.45 m)
function buildWatchers(){watchers=[];
 const xs=[],zs=[];segs.forEach(g=>{for(const q of[g.a,g.b]){xs.push(wx(q[0]));zs.push(wz(q[1]))}});if(!xs.length)return;
 const x0=Math.min(...xs),x1=Math.max(...xs),z0=Math.min(...zs),z1=Math.max(...zs),cx=(x0+x1)/2,cz=(z0+z1)/2;
 // over the rack line (Justin, Dec 19 2026: the open side, where the racks run straight across; was over the washer):
 // halfway between the two robots, out over the rack conveyor, facing into the loop
 const a=pos[0],b=pos[IX.load],rn=rackPath().n,ro=RACK_OFF/20;
 const spots=[[wx((a[0]+b[0])/2)+rn[0]*ro,wz((a[1]+b[1])/2)+rn[1]*ro]];
 const ballM=mat('#f3efe6',{roughness:.25}),irisM=new T.MeshStandardMaterial({color:'#b8321f',emissive:'#5a0c04',roughness:.3}),pupM=mat('#050505',{roughness:.15}),
  lidM=mat('#33383f',{metalness:.6,roughness:.35}),lidG=new T.SphereGeometry(.56,32,12,0,Math.PI*2,0,Math.PI/2);lidM.side=T.DoubleSide;
 for(const [x,z] of spots){
  // name: the side of the line it watches, by the closest machine
  const name='rack line';
  const k=EYE_K;
  rod(world,V(x,EYE_Y+.5*k,z),V(x,HH,z),.04*Math.sqrt(k),M.galv,8);
  const mt=new T.Mesh(new T.CylinderGeometry(.22*k,.3*k,.18*k,16),lidM);mt.position.set(x,EYE_Y+.62*k,z);world.add(mt);
  const lamp=new T.Mesh(new T.SphereGeometry(.09*k,12,8),new T.MeshBasicMaterial({color:'#2a0805',toneMapped:false}));lamp.position.set(x,EYE_Y+.78*k,z);world.add(lamp);
  const eg=new T.Group();eg.position.set(x,EYE_Y,z);eg.scale.setScalar(k);world.add(eg);
  {const dx=cx-x,dz=cz-z,l=Math.hypot(dx,dz)||1;eg.lookAt(x+dx/l*12,1.2,z+dz/l*12)} // faces into the loop, tipped down at the floor
  const ball=new T.Group();eg.add(ball);
  ball.add(new T.Mesh(new T.SphereGeometry(.5,32,24),ballM));
  const iris=new T.Mesh(new T.SphereGeometry(.506,32,8,0,Math.PI*2,0,.5),irisM);iris.rotation.x=Math.PI/2;ball.add(iris);
  const pup=new T.Mesh(new T.SphereGeometry(.512,24,6,0,Math.PI*2,0,.22),pupM);pup.rotation.x=Math.PI/2;ball.add(pup);
  const up=new T.Group(),lo=new T.Group();eg.add(up,lo);up.add(new T.Mesh(lidG,lidM));const lm=new T.Mesh(lidG,lidM);lm.rotation.z=Math.PI;lo.add(lm);
  watchers.push({x,z,name,eg,ball,up,lo,lamp,a:0})}}

// ---------- trucks at the dock doors ----------
// Each trailer holds TRUCK_N racks (23 x 40 = 920 bottles): two rows of racks side by side, 12 deep (the last one alone),
// standing on its deck, which is level with the hall floor (the yard outside is YD lower). Rack spot k counts from the
// door (k = 0 nearest). The unload trailer is emptied from the door end; the load trailer is filled from the far end.
const TRUCK_N=23,TL=15.6,TW=3.2,TDIST=26,TRUCK_CAB=['#b3261e','#1f4fa8','#e4e6e8','#2e7d32','#d98c1a','#5a5f66'];
const truckLocal=k=>{const row=k>>1;return [k===TRUCK_N-1?0:(k%2?.75:-.75),.8+1.2*row]}; // [across, out from the door]
function buildTruck(kind,door,L){
 const {sg,wl,P,alongX}=L,o=alongX?[0,sg]:[sg,0],base=P(door,wl+sg*.35),rot=Math.atan2(o[0],o[1]);
 const g=new T.Group();g.position.set(base[0],0,base[1]);g.rotation.y=rot;world.add(g);const K=kit(g);
 const white=mat('#e9ecef',{roughness:.55,metalness:.2}),grey=mat('#5d646b',{metalness:.5,roughness:.5}),tyre=mat('#1a1b1d',{roughness:.9}),rim=mat('#b9bfc4',{metalness:.7,roughness:.3});
 const GY=-YD; // the yard
 // trailer: deck (top level with the hall floor), wooden floor, sides with ribs, roof, front wall, rear frame, open
 // doors folded back along the sides
 K.box(TW,.25,TL,grey,0,-.145,TL/2);K.box(TW-.16,.02,TL-.1,mat('#7a5a3a',{roughness:.9}),0,-.01,TL/2);
 for(const sx of[-1,1]){K.box(.05,2.8,TL,white,sx*(TW/2-.025),1.4,TL/2);for(let z=.6;z<TL;z+=1.3)K.box(.03,2.8,.07,white,sx*(TW/2+.015),1.4,z);
  K.box(.04,2.7,1.45,white,sx*(TW/2+.07),1.4,.85);K.box(.15,2.86,.15,grey,sx*(TW/2-.07),1.43,.07);
  K.box(.12,.1,.05,glow('#ff2d20'),sx*(TW/2-.3),-.2,-.01)}                                   // tail lights
 K.box(TW,.06,TL,white,0,2.83,TL/2);K.box(TW,2.8,.06,white,0,1.4,TL-.03);K.box(TW,.2,.15,grey,0,2.76,.07);
 K.box(TW-.4,.1,.1,grey,0,-.75,.15);for(const sx of[-.9,.9])K.box(.08,.5,.08,grey,sx,-.5,.15);   // rear underride guard
 for(const sx of[-.5,.5])K.box(.15,.25,TL-.5,grey,sx,-.4,TL/2);                                    // frame rails
 const wheel=(x,z)=>{const w=K.cyl(.46,.26,tyre,x,GY+.46,z);w.rotation.z=Math.PI/2;const h=K.cyl(.22,.27,rim,x,GY+.46,z);h.rotation.z=Math.PI/2};
 for(const z of[1.9,3.15])for(const sx of[-1,1]){wheel(sx*1.25,z);wheel(sx*.97,z)}
 for(const sx of[-1,1])K.box(.04,.6,.5,M.black,sx*1.25,GY+.6,.95);                                // mud flaps
 for(const sx of[-.9,.9])K.box(.1,-GY-.25,.1,grey,sx,(GY-.25)/2,TL-3.2);                           // landing gear
 // tractor at the front (away from the door): chassis, cab, hood, windshield, wheels, exhaust stacks
 const cabM=mat('#b3261e',{roughness:.35,metalness:.4}),C=TL;
 K.box(1.0,.3,7.2,grey,0,GY+.85,C+1.6);
 K.box(2.5,2.6,2.3,cabM,0,GY+2.35,C+2.35);K.box(2.1,1.15,1.6,cabM,0,GY+1.55,C+4.3);K.box(2.4,.3,.3,rim,0,GY+.85,C+5.15);
 K.box(2.2,.9,.05,new T.MeshStandardMaterial({color:'#1b2a36',metalness:.6,roughness:.1}),0,GY+2.95,C+3.52);
 K.box(1.2,.7,.06,rim,0,GY+1.5,C+5.11);                                                            // grille
 for(const sx of[-1,1]){const e=K.cyl(.07,2.6,rim,sx*1.15,GY+3.2,C+1.15);K.box(.25,.12,.5,grey,sx*1.3,GY+1.0,C+2.0)}
 for(const z of[C-.4,C+.75])for(const sx of[-1,1]){wheel(sx*1.05,z);wheel(sx*.78,z)}
 for(const sx of[-1,1])wheel(sx*1.05,C+4.35);
 // the racks in the trailer: instanced, the deepest spot first, so .count = racks on board
 const list=[];for(let j=0;j<TRUCK_N;j++){const [x,z]=truckLocal(TRUCK_N-1-j);list.push(new T.Matrix4().makeTranslation(x,0,z))}
 const rk=instRacks(g,list,kind==='in');
 const tk={kind,g,base,o,lat:[Math.cos(rot),-Math.sin(rot)],cabM,rk,n:0,ph:'docked',t:0,off:0,busy:false};
 resetTruck(tk);return tk}
// show the racks on board
function truckRacks(tk){const n=tk.n,r=tk.rk;r.shell.count=n;r.jugs.count=r.caps.count=n*RACK_FRONT.length}
// clock-in: a trailer at each door, part way through (Justin: they hold 23 racks; this way you see a swap in a shift)
function resetTruck(tk){Object.assign(tk,{ph:'docked',t:0,off:0,dv:null,busy:false,n:tk.kind==='in'?4+Math.floor(Math.random()*8):9+Math.floor(Math.random()*9)});
 tk.g.visible=true;tk.cabM.color.set(rnd(TRUCK_CAB));truckRacks(tk);placeTruck(tk)}
function placeTruck(tk){tk.g.position.set(tk.base[0]+tk.o[0]*tk.off,0,tk.base[1]+tk.o[1]*tk.off)}
// where a forklift works rack spot k: a = lined up inside the door, t = its middle when the rack on its forks is on the spot
function truckSpot(tk,k){const [x,z]=truckLocal(k),pt=(a,b)=>[tk.base[0]+tk.lat[0]*a+tk.o[0]*b,tk.base[1]+tk.lat[1]*a+tk.o[1]*b];
 return {a:pt(x,-2.75),t:pt(x,z-1.8)}}
// docked -> (empty / full, and no forklift inside) pulls away -> away a moment -> a new one backs in
function updateTruck(tk,dt){
 // its bay door's shutter (scene.js HALL.bays): starts down 1.8 s before the trailer is taken away and goes up as the next
 // one comes, so it never vanishes in an open doorway (looks only: no timing here depends on it)
 {const want=tk.ph==='away'||tk.ph==='leave'&&tk.t>=5.2?0:1;tk.dv=tk.dv==null?want:tk.dv+Math.max(-dt*.6,Math.min(dt*.6,want-tk.dv));
  if(tk.dv!==tk.dvSet&&HALL.bays){const d=HALL.bays.reduce((a,b)=>Math.hypot(b.x-tk.base[0],b.z-tk.base[1])<Math.hypot(a.x-tk.base[0],a.z-tk.base[1])?b:a);tk.dvSet=tk.dv;d.set(tk.dv)}}
 if(tk.ph==='docked'){if(!tk.busy&&(tk.kind==='in'?tk.n<=0:tk.n>=TRUCK_N)){tk.ph='leave';tk.t=0;
   say(tk.kind==='in'?'Returns trailer is empty. It\'s pulling out; a full one is next.':'Outbound trailer is full (23 racks). It\'s pulling out; an empty one is next.')}return}
 tk.t+=dt;
 if(tk.ph==='leave'){const f=Math.min(1,tk.t/7);tk.off=TDIST*f*f;if(f>=1){tk.ph='away';tk.t=0;tk.g.visible=false}}
 else if(tk.ph==='away'){if(tk.t>=3){tk.ph='arrive';tk.t=0;tk.n=tk.kind==='in'?TRUCK_N:0;truckRacks(tk);tk.cabM.color.set(rnd(TRUCK_CAB));tk.g.visible=true}}
 else if(tk.ph==='arrive'){const f=Math.min(1,tk.t/8),e=1-(1-f)*(1-f);tk.off=TDIST*(1-e);
  if(f>=1){tk.ph='docked';tk.off=0;say(tk.kind==='in'?'A full trailer of returns (23 racks) backed in at the dock.':'An empty trailer backed in at the outbound dock.')}}
 placeTruck(tk)}

// ---------- overhead pipes from the washer ----------
// Two big insulated stainless pipes rise from the back of the washer's exit end and run overhead along the washer and on
// to the wall, on hangers from the roof, with yellow bands that say what's in them (like the bands in Justin's photo).
const bandTex=txt=>{const t=canvasTex(512,64,(g,w,h)=>{g.fillStyle='#f2d21a';g.fillRect(0,0,w,h);g.fillStyle='#111';g.font='700 30px Barlow, Arial, sans-serif';g.textBaseline='middle';
 for(const x0 of[0,w/2]){g.fillText(txt,x0+70,h/2+2);g.beginPath();g.moveTo(x0+12,h/2);g.lineTo(x0+30,h/2-12);g.lineTo(x0+30,h/2-4);g.lineTo(x0+58,h/2-4);g.lineTo(x0+58,h/2+4);g.lineTo(x0+30,h/2+4);g.lineTo(x0+30,h/2+12);g.closePath();g.fill()}
 g.fillRect(0,0,w,4);g.fillRect(0,h-4,w,4)});return t};
function buildPipes(){
 const a=pos[WASH[0]],b=pos[WASH[WASH.length-1]],ax=washerAxis(pos),out=inN(WASH[0]).map(v=>-v),HW=WSTEP/40;
 const E=[wx(b[0])+ax[0]*HW,wz(b[1])+ax[1]*HW],S=[wx(a[0])-ax[0]*HW,wz(a[1])-ax[1]*HW];
 // how far from p along direction d to the hall wall (less a little)
 const toWall=(p,d)=>{let t=1e9;if(d[0])t=Math.min(t,((d[0]>0?HALL.x1:HALL.x0)-p[0])/d[0]);if(d[1])t=Math.min(t,((d[1]>0?HALL.z1:HALL.z0)-p[1])/d[1]);return Math.max(0,t-.4)};
 const pipes=[{k:1.25,y:9.3,r:.24,txt:'HOT WATER SUPPLY'},{k:1.85,y:8.7,r:.2,txt:'HOT WATER RETURN'}];
 for(const p of pipes){const rx=E[0]-ax[0]*1.0+out[0]*p.k,rz=E[1]-ax[1]*1.0+out[1]*p.k,top=V(rx,p.y,rz);
  rod(world,V(rx,ST[WASH[0]].h+.5,rz),top,p.r,M.steel,20);{const el=new T.Mesh(new T.SphereGeometry(p.r,20,12),M.steel);el.position.copy(top);world.add(el)} // the elbow
  const L=toWall([rx,rz],[-ax[0],-ax[1]]),end=V(rx-ax[0]*L,p.y,rz-ax[1]*L);rod(world,top,end,p.r,M.steel,20);
  const bt=bandTex(p.txt),bm=new T.MeshStandardMaterial({map:bt,roughness:.5,side:T.DoubleSide});
  for(let s=3;s<L-1;s+=7.5){const c=V(rx-ax[0]*s,p.y,rz-ax[1]*s),bg=new T.CylinderGeometry(p.r+.012,p.r+.012,.5,24,1,true),m=new T.Mesh(bg,bm);m.position.copy(c);m.quaternion.setFromUnitVectors(_up,V(-ax[0],0,-ax[1]));world.add(m)}
  for(let s=1.5;s<L;s+=3.2){const c=V(rx-ax[0]*s,p.y,rz-ax[1]*s);rod(world,V(c.x,p.y+p.r,c.z),V(c.x,HH,c.z),.015,M.galv,6);
   const cl=new T.Mesh(new T.TorusGeometry(p.r+.02,.02,6,20),M.galv);cl.position.copy(c);cl.quaternion.setFromUnitVectors(V(0,0,1),V(ax[0],0,ax[1]));world.add(cl)}}
 // smaller drops from the supply down into the chemical wash and chemical rinse sections, and a line out to the back wall
 for(const i of[IX.chem,IX.rinse]){const q=pos[i],x=wx(q[0])+out[0]*1.25,z=wz(q[1])+out[1]*1.25;rod(world,V(x,ST[i].h+.5,z),V(x,9.3,z),.07,M.steel,12)}
 {const x=E[0]-ax[0]*1.0+out[0]*1.25,z=E[1]-ax[1]*1.0+out[1]*1.25,L=toWall([x,z],out);rod(world,V(x,7.6,z),V(x+out[0]*L,7.6,z+out[1]*L),.1,M.galv,12);rod(world,V(x,7.6,z),V(x,9.3,z),.1,M.galv,12)}
}

// ---------- overhead pipes from the filler (Justin, Dec 19 2026) ----------
// Like the washer's: two insulated stainless lines rise from the top of the filler, elbow over and run overhead out
// to the side wall on the filler's outside (away from the walking area, -inN), on hangers from the roof, with yellow
// bands. They run lower than the washer's (FP_Y) so the two sets never cross; a small valve with a red handwheel on
// each riser just above the cabinet.
const FP_Y=[7.48,6.9]; // (7.48: the pipe and its hanger rings clear the catwalk's top rail, 7.3)
function buildFillPipes(){const i=IX.fill;if(i===undefined||!pos[i])return;
 const c=[wx(pos[i][0]),wz(pos[i][1])],d=beltDir(i),out=inN(i).map(v=>-v),h=ST[i].h;
 const toWall=(p,v)=>{let t=1e9;if(v[0])t=Math.min(t,((v[0]>0?HALL.x1:HALL.x0)-p[0])/v[0]);if(v[1])t=Math.min(t,((v[1]>0?HALL.z1:HALL.z0)-p[1])/v[1]);return Math.max(0,t-.4)};
 const pipes=[{a:-.55,y:FP_Y[0],r:.13,txt:'PRODUCT WATER'},{a:.55,y:FP_Y[1],r:.11,txt:'CIP RETURN'}];
 const wheel=mat('#c0281e',{roughness:.5});
 // a line whose run would end in one of the wall's steel columns or on a window's edge or glass slides along the filler to
 // the nearest clear bit of wall, clear of the other line too. If there's none on the filler (a big window right behind
 // it), it goes to the window's glass between two of its bars instead (p.win). A line already clear stays where it is.
 const ax=out[0]?1:0,sd=out[0]+out[1]>0,wl=(HALL.walls||[]).find(w=>w.ax===!ax&&w.inn===(sd?-1:1)),cu=c[ax],du=d[ax];
 const col=(a,p)=>wl.pil.some(q=>Math.abs(cu+du*a-q)<.375+p.r),win=(a,p,m)=>wl.holes.find(o=>p.y+p.r+.08>o.y0&&p.y-p.r-.08<o.y1&&Math.abs(cu+du*a-o.u)<o.w/2+m*(p.r+.1));
 const bar=(a,p)=>{const o=win(a,p,-1);if(!o)return true;const g=o.w/Math.round(o.w/1.75),t=(cu+du*a-o.u+o.w/2)/g;return Math.abs(t-Math.round(t))*g<p.r+.15}; // (bars as in scene.js buildHall)
 if(wl)pipes.forEach((p,j)=>{const q=pipes[1-j],a0=p.a;
  for(const ok of[a=>!col(a,p)&&!win(a,p,1),a=>!col(a,p)&&!bar(a,p)])for(let k=0;k<=24;k++)for(const s of[1,-1]){const a=a0+s*k*.05;
   if(ok(a)&&(!k||Math.abs(a-q.a)>=.6)){p.a=a;p.win=!!win(a,p,1);return}}});
 for(const p of pipes){const rx=c[0]+d[0]*p.a+out[0]*.35,rz=c[1]+d[1]*p.a+out[1]*.35,top=V(rx,p.y,rz);
  rod(world,V(rx,h-.02,rz),top,p.r,M.steel,16);{const el=new T.Mesh(new T.SphereGeometry(p.r,16,10),M.steel);el.position.copy(top);world.add(el)}
  {const fl=new T.Mesh(new T.CylinderGeometry(p.r+.05,p.r+.05,.05,16),M.steelDk);fl.position.set(rx,h+.03,rz);world.add(fl)} // flange on the cabinet top
  {const vy=h+.55,vb=new T.Mesh(new T.BoxGeometry(p.r*2.3,.22,p.r*2.3),M.steelDk);vb.position.set(rx,vy,rz);world.add(vb); // valve body + red handwheel
   const st=new T.Mesh(new T.CylinderGeometry(.015,.015,.22,6),M.galv);st.rotation.z=Math.PI/2;st.position.set(rx,vy,rz);st.rotation.y=Math.atan2(out[0],out[1])+Math.PI/2;
   const wh=new T.Mesh(new T.TorusGeometry(.11,.018,6,18),wheel),wp=V(rx+out[0]*(p.r+.14),vy,rz+out[1]*(p.r+.14));wh.position.copy(wp);wh.lookAt(wp.x+out[0],vy,wp.z+out[1]);world.add(st,wh)}
  const L=toWall([rx,rz],out)+(p.win?.365:.08),end=V(rx+out[0]*L,p.y,rz+out[1]*L);rod(world,top,end,p.r,M.steel,16);
  {const wf=new T.Mesh(new T.CylinderGeometry(p.r+.08,p.r+.08,.06,16),M.steelDk);wf.position.copy(end);wf.quaternion.setFromUnitVectors(_up,V(out[0],0,out[1]));world.add(wf)} // wall flange, 1 cm into the wall's face (.3 m in from the wall line) or the glass (on the wall line)
  const bm=new T.MeshStandardMaterial({map:bandTex(p.txt),roughness:.5,side:T.DoubleSide});
  for(let s=2.2;s<L-.8;s+=5.5){const q=V(rx+out[0]*s,p.y,rz+out[1]*s),m=new T.Mesh(new T.CylinderGeometry(p.r+.012,p.r+.012,.42,20,1,true),bm);m.position.copy(q);m.quaternion.setFromUnitVectors(_up,V(out[0],0,out[1]));world.add(m)}
  {const m=new T.Mesh(new T.CylinderGeometry(p.r+.012,p.r+.012,.42,20,1,true),bm);m.position.set(rx,(h+p.y)/2+.6,rz);world.add(m)} // band on the riser
  for(let s=1.2;s<L;s+=3.2){const q=V(rx+out[0]*s,p.y,rz+out[1]*s);rod(world,V(q.x,p.y+p.r,q.z),V(q.x,HH,q.z),.015,M.galv,6);
   const cl=new T.Mesh(new T.TorusGeometry(p.r+.02,.02,6,20),M.galv);cl.position.copy(q);cl.quaternion.setFromUnitVectors(V(0,0,1),V(out[0],0,out[1]));world.add(cl)}}
}

// ---------- the dock wall: racks and cap pallets between the doors ----------
// Along the bay-door wall, against the wall, clear of the doors, its columns and the forklifts' paths: stacks of black
// racks full of blue jugs (2-3 high) and pallets of cap boxes. Inside the forklift lane (behind the rail), so they need
// no colliders. (3.45 m from a shut door's middle: its striped posts reach 2.66 m out and a rack is .73 m to each side)
function buildDockWall(){
 const L=dockInfo;if(!L)return;const {alongX,sg,wl,P,lo,hi,doors,pil}=L,rand=seeded(77);
 const racks=[],boxes=[],pallets=[],rot=(alongX?(sg>0?0:Math.PI):(sg>0?Math.PI/2:-Math.PI/2)),q=new T.Quaternion().setFromAxisAngle(_up,rot),one=V(1,1,1);
 for(let u=lo+2;u<=hi-2;u+=1.6){
  if(doors.some(d=>Math.abs(d.u-u)<(d.open?3.8:3.0))||(pil||[]).some(p=>Math.abs(p-u)<1.1))continue;
  if(typeof WH!=='undefined'&&WH&&Math.abs(u-WH.side)<4)continue; // keep the forklift drive opening into the warehouse clear (no colliders on these stacks)
  const [x,z]=P(u,wl-sg*1.0),no=doors.some(d=>Math.abs(d.u-u)<3.45); // no: it would stand in a shut door's post, so left out (after its rand()s, so the other stacks stay as they were)
  if(rand()<.7){const n=rand()<.55?3:2;if(!no)for(let k=0;k<n;k++)racks.push(new T.Matrix4().compose(V(x,k*(RACK_H+.02),z),q,one))}
  else{const lay=2+Math.floor(rand()*2);if(no)continue;pallets.push([x,z]);for(let l=0;l<lay;l++)for(const a of[-.3,.3])for(const b of[-.22,.22]){const [bx,bz]=alongX?[x+a,z+b]:[x+b,z+a];boxes.push(V(bx,.14+.24+l*.48,bz))}}}
 instRacksCull(world,racks);
 if(boxes.length){const bm=new T.InstancedMesh(new T.BoxGeometry(.58,.46,.42),mat('#b08850',{roughness:.85}),boxes.length),sm=new T.InstancedMesh(new T.BoxGeometry(.6,.1,.44),mat('#2a6fd0',{roughness:.6}),boxes.length),m4=new T.Matrix4();
  boxes.forEach((p,k)=>{bm.setMatrixAt(k,m4.makeTranslation(p.x,p.y,p.z));sm.setMatrixAt(k,m4.makeTranslation(p.x,p.y+.08,p.z))});bm.castShadow=true;world.add(bm,sm)}
 const pg=new T.BoxGeometry(alongX?1.25:1.0,.14,alongX?1.0:1.25),pm=mat('#a2783f',{roughness:.9});
 for(const [x,z] of pallets){const m=new T.Mesh(pg,pm);m.position.set(x,.07,z);world.add(m)}}
