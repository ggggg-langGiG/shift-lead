// fkhelp.js: forklift driver add-on (loads after fkhorn.js). Driving helpers (Justin, Dec 21 2026: "I can't actually pick
// it up ... it's gotta give me some helpers as far as picking pallets up from the line").
// While FK.on, for the job the HUD names (FK.hint.st, fkplay.js fkPlan):
//  - ROUTE (fkhRoute, every FKH_RT s or when the job changes): truck -> a road node it can reach in a straight line
//    (fkhClear) -> warehouse.js's road graph (WHJ.graph, Dijkstra from the stop's entry node) -> the stop's entry (the
//    approach point, on the stop's own line) -> the stop. Once the truck is on the final line / in the box: just the stop.
//  - FLOOR ARROWS: painted yellow chevrons every FKH_GAP m along the route from just ahead of the truck to the approach
//    point (one InstancedMesh, depth-tested like paint).
//  - FORKS IN BOX: painted outline of where the truck stands with its forks all the way in (FK_INF back to 1.2 m short,
//    FK_FUNLAT either side: the funnel's reach) with "FORKS IN" on the floor; green while the forks are in a rack / the
//    rack is over its spot (fkplay.js fkForkTip).
//  - OUTFEED SIGN: a hanging sign over the outfeed approach, "OUTFEED · FULL RACKS / FORKS IN · LIFT · BACK OUT".
//  - HUD line (fkhDir, from fkplay.js fkHud): what to do now: Turn Left / Right (In N M / Now), Straight Ahead, Back Up,
//    Forks To Pocket Height, Forks In · Drive In Slowly, Lift The Rack, Back Straight Out, Lower The Rack, or a forklift in
//    the way (fkplay.js fkUnjam backs it off). FKH.up: the carriage height it's asking for (tests drive by it).
// FKH.look (the point 2.5 m ahead on the route) and FKH.rev (it's behind: back up) are what the arrows say (tests drive by them).
const FKH={pts:null,key:'',rT:0,cmd:'',icon:'',look:null,rev:false,g:null,fin:false};
const FKH_RT=.5,FKH_GAP=1.6,FKH_MAX=40,FKH_LOOK=2.5,FKH_UP=6,FKH_ROAD=14;
// ---------- route ----------
// can the truck drive straight from p to q? (its body swept along, against the fixed things, racks and trailers, and
// staying on the floor it may drive on)
// (the truck's widest part, a carried rack too, with room to spare; from its back at p to its front at q)
function fkhClear(p,q,f){const S=fkStatic(),D=fkDyn(),dx=q[0]-p[0],dz=q[1]-p[1],L=Math.hypot(dx,dz);if(L<.05)return true;
 const hw=Math.max(FK_BODY.hw,f&&f.load?RACK_W/2:FK_FORKS.hw)+.3,u=[dx/L,dz/L],n=[-u[1],u[0]],b0=-1.2,b1=L+1.2;
 const sw={t:'b',c:[p[0]+u[0]*(b0+b1)/2,p[1]+u[1]*(b0+b1)/2],u,hl:(b1-b0)/2,hw},area=S.area.concat(D.area);
 for(const o of S.solid)if(!o.nb&&whHit(sw,o))return false;
 for(const o of D.solid)if(whHit(sw,o))return false;for(const r of D.racks)if(whHit(sw,r))return false;
 for(const o of forks)if(o!==FK.f&&o.x!=null&&!(o.steps&&o.steps.length)&&whHit(sw,whPose(o.x,o.z,o.hd)))return false; // (a parked AI truck: go round it)
 for(let s=b0;s<=b1;s+=.5)for(const w of[-hw,0,hw]){const x=[p[0]+u[0]*s+n[0]*w,p[1]+u[1]*s+n[1]*w];if(!area.some(a=>fkIn(a,x)))return false}
 return true}
// road graph distances to node t (Dijkstra; ~70 nodes): Map node -> [dist, next node toward t]
function fkhDij(t){const G=WHJ.graph,dist=new Map([[t,[0,null]]]),open=new Set([t]);
 while(open.size){let u=null;for(const n of open)if(!u||dist.get(n)[0]<dist.get(u)[0])u=n;open.delete(u);const du=dist.get(u)[0];
  for(const [v,w] of u.nb){const nd=du+w;if(!dist.has(v)||nd<dist.get(v)[0]){dist.set(v,[nd,u]);open.add(v)}}}
 return dist}
function fkhRoute(f,st){const c=[f.x,f.z],A=WH.P(...st.e),u=[Math.sin(st.hd),Math.cos(st.hd)],q=fkBoxAt(st,f.x,f.z),B=fkBoxOf(st);
 const LA=Math.hypot(st.p[0]-A[0],st.p[1]-A[1]);
 // on the final line already (between the approach point and the stop, near the line, roughly facing in): straight in
 if(q[0]>-LA-.6&&q[0]<B.f+2.5&&Math.abs(q[1])<Math.max(B.w,1.1)&&Math.abs(fkAng(st.hd-f.hd))<1.9){FKH.fin=true;return [c,st.p]}
 FKH.fin=false;
 const G=WHJ.graph,tn=G&&G.N[G.key(st.e[0],st.e[1])];
 if(!tn)return [c,A,st.p];
 if(FKH.dk!==tn||FKH.dg!==G){FKH.dk=tn;FKH.dg=G;FKH.dm=fkhDij(tn)}
 const dm=FKH.dm,cand=[];
 for(const [n,v] of dm){const P=WH.P(n.a,n.d),d=Math.hypot(P[0]-c[0],P[1]-c[1]);if(d<24)cand.push({n,P,cost:d+v[0]})}
 cand.sort((a,b)=>a.cost-b.cost);
 let pick=null;for(const k of cand.slice(0,12))if(fkhClear(c,k.P,f)){pick=k;break}
 if(!pick)pick=cand.slice().sort((a,b)=>Math.hypot(a.P[0]-c[0],a.P[1]-c[1])-Math.hypot(b.P[0]-c[0],b.P[1]-c[1]))[0];
 const pts=[c];for(let n=pick?pick.n:null;n;n=dm.get(n)[1])pts.push(WH.P(n.a,n.d));
 if(!pick)pts.push(A);pts.push(st.p);
 // drop a first node that's behind the truck when the next one is reachable straight from here (no doubling back)
 if(pts.length>3){const a=pts[1],b=pts[2],ab=[b[0]-a[0],b[1]-a[1]],ca=[a[0]-c[0],a[1]-c[1]];if(ab[0]*ca[0]+ab[1]*ca[1]<0&&fkhClear(c,b,f))pts.splice(1,1)}
 // merge straight runs
 const o=[pts[0]];for(let i=1;i<pts.length;i++){const p=o[o.length-1],m=pts[i],r=pts[i+1];if(Math.hypot(m[0]-p[0],m[1]-p[1])<.05)continue;
  if(r&&i<pts.length-2&&Math.abs((m[0]-p[0])*(r[1]-m[1])-(m[1]-p[1])*(r[0]-m[0]))<1e-3&&(m[0]-p[0])*(r[0]-m[0])+(m[1]-p[1])*(r[1]-m[1])>0)continue;o.push(m)}
 return o}
// where the truck is along the route: {i: segment, s: metres along the route, at: [x,z] on it}
function fkhOn(pts,c){let b=null;let acc=0;for(let i=0;i<pts.length-1;i++){const p=pts[i],q=pts[i+1],dx=q[0]-p[0],dz=q[1]-p[1],L=Math.hypot(dx,dz)||1e-6;
 const t=Math.max(0,Math.min(1,((c[0]-p[0])*dx+(c[1]-p[1])*dz)/(L*L))),x=[p[0]+dx*t,p[1]+dz*t],d=Math.hypot(c[0]-x[0],c[1]-x[1]);
 if(!b||d<b.d-1e-6)b={i,s:acc+L*t,at:x,d};acc+=L}return b}
function fkhAlong(pts,s){let acc=0;for(let i=0;i<pts.length-1;i++){const p=pts[i],q=pts[i+1],L=Math.hypot(q[0]-p[0],q[1]-p[1]);
 if(acc+L>=s){const t=L?(s-acc)/L:0;return {p:[p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t],u:[(q[0]-p[0])/(L||1),(q[1]-p[1])/(L||1)],i}}acc+=L}
 const q=pts[pts.length-1],p=pts[pts.length-2]||q,L=Math.hypot(q[0]-p[0],q[1]-p[1])||1;return {p:q,u:[(q[0]-p[0])/L,(q[1]-p[1])/L],i:pts.length-2}}
const fkhLen=pts=>{let s=0;for(let i=1;i<pts.length;i++)s+=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]);return s};
// ---------- the HUD line ----------
// would the truck (at x,z; .35 m to spare) be in the way of the next FKH_ROAD m of road AI forklift o is driving?
function fkhInWay(f,o,x,z){const mine=fkShapes(f,x,z,f.hd).map(s=>Object.assign({},s,{hl:s.hl+.35,hw:s.hw+.35})),cur=o.steps&&o.steps[o.k],on=cur&&cur.go&&o.gk===o.k; // (on: driving this step already, so only what's left of it)
 let kx=o.k,L=0,p=[o.x,o.z];for(;o.steps&&kx<o.steps.length&&L<FKH_ROAD;kx++){const g=o.steps[kx].go;if(g){L+=Math.hypot(g[0]-p[0],g[1]-p[1]);p=g}}
 const road=(o.hold||[]).filter(h=>h.k>=0&&h.k<kx&&(on?h.k>o.k:h.k>=o.k)).map(h=>h.s);if(on)road.push(whSweep([o.x,o.z],cur.go,!!cur.rev));
 return road.some(s=>mine.some(m=>whHit(s,m)))}
// fkFree without touching what fkplay.js noted about the last real move (FK.why / whyF)
function fkhFree(f,x,z,hd){const w=FK.why,o=FK.whyF,r=fkFree(f,x,z,hd);FK.why=w;FK.whyF=o;return r}
// which way to let o by: -1 back up, 1 pull ahead, 0 neither. The shorter way to a spot clear of its road; none within
// 14 m: away from it, if there's any room that way. In a dead end (a lane, a trailer, the outfeed) only ever back out
function fkhAway(f,o){const u=[Math.sin(f.hd),Math.cos(f.hd)],away=(o.x-f.x)*u[0]+(o.z-f.z)*u[1]>0?-1:1;let best=0,bd=1e9;const nose=(f.toks||[]).length>0;
 for(const b of nose?[-1]:[away,-away])for(let d=.4;d<14;d+=.5){const x=f.x+u[0]*b*d,z=f.z+u[1]*b*d;if(!fkhFree(f,x,z,f.hd))break;if(!fkhInWay(f,o,x,z)){if(d<bd-1){bd=d;best=b}break}}
 const a=nose?-1:away;return best||(fkhFree(f,f.x+u[0]*a*.4,f.z+u[1]*a*.4,f.hd)?a:0)}
// the AI forklift to let by, FKH.yl {o, dir (fkhAway), mark: last stopped by the truck, clr: truck last in its way, dT / sw:
// dir last checked / changed}: from when it has waited on the truck .8 s until the truck has been clear of its road for 1 s,
// so the line doesn't flip each time it creeps on a step. Dropped too if it's gone off, or the truck hasn't stopped it for
// 8 s (something else is holding it up)
// (WHJ.t starts again each shift, the stamps on the AI trucks don't: one from last shift is "in the future", not a wait.
// So how long it has waited is counted here, o.fkhW, not from o.fkW0)
function fkhYield(f){const t=WHJ.t,live=o=>o.fkW1!=null&&o.fkWP&&o.fkW1<=t&&t-o.fkW1<1.5,waits=o=>o.wh&&o!==f&&o.ctl==='ai'&&live(o)&&o.fkhW!=null&&o.fkW1-o.fkhW>.8&&Math.hypot(o.x-f.x,o.z-f.z)<9;
 for(const o of forks)if(!live(o))o.fkhW=null;else if(o.fkhW==null||o.fkhW>t)o.fkhW=o.fkW1;
 let y=FKH.yl;if(y&&(!forks.includes(y.o)||y.t0>t))y=null;
 if(y){const o=y.o;if(live(o))y.mark=o.fkW1;if(fkhInWay(f,o,f.x,f.z)||t-y.mark<.4)y.clr=t;
  if(t-y.clr>1||t-y.mark>8||t-y.mark>1.5&&Math.hypot(o.x-f.x,o.z-f.z)>14)y=null}
 if(!y){const o=forks.find(waits);if(o)y={o,dir:fkhAway(f,o),mark:o.fkW1,clr:t,dT:t,t0:t,sw:t}}
 else if(t-y.dT>.5&&y.clr>=t-.05){y.dT=t;const u=[Math.sin(f.hd),Math.cos(f.hd)];if(!y.dir||!fkhFree(f,f.x+u[0]*y.dir*.4,f.z+u[1]*y.dir*.4,f.hd)){const b=fkhAway(f,y.o);if(b!==y.dir&&t-y.sw>2){y.dir=b;y.sw=t}}}
 return FKH.yl=y}
// nose up against something (not a forklift: that has its own line), no room to swing round to the right (sg 1) / left (-1)
// from here either, and free behind
function fkhNosed(f,sg){const u=[Math.sin(f.hd),Math.cos(f.hd)],w=FK.why,o=FK.whyF,h=f.hd-sg*.06;
 const r=!fkFree(f,f.x+u[0]*.25,f.z+u[1]*.25,f.hd)&&FK.why!=='forklift'&&FK.why!=='tok'&&!fkFree(f,f.x+(u[0]-Math.sin(h))*FK_PIV,f.z+(u[1]-Math.cos(h))*FK_PIV,h)&&FK.why!=='forklift'&&fkFree(f,f.x-u[0]*.6,f.z-u[1]*.6,f.hd);
 FK.why=w;FK.whyF=o;return r}
function fkhSay(f,st){const pts=FKH.pts;FKH.rev=false;FKH.look=null;
 if(FK.act){FKH.cmd='';return}
 // a forklift in the way (fkplay.js: FK.blkF stopped us; or an AI is waiting on us; not in the middle of a pick-up / set-down)
 const tip=fkForkTip(f),yl=fkhYield(f);
 if(FK.blkT>.8&&FK.blkF){const u=[Math.sin(f.hd),Math.cos(f.hd)],b=FK.hitDir>0?-1:1;FKH.icon='⛔';FKH.cmd=`Forklift In The Way: It Will Back Off · Or ${b<0?'Back Up':'Pull Ahead'}`;FKH.rev=b<0;FKH.look=[f.x+u[0]*b*FKH_LOOK,f.z+u[1]*b*FKH_LOOK];return}
 if(yl&&!tip){const u=[Math.sin(f.hd),Math.cos(f.hd)],b=yl.dir;FKH.un=null;FKH.icon=b<0?'⬇':b?'⬆':'✋';FKH.cmd=(b<0?'Back Up':b?'Pull Ahead':'Steer Out Of The Way')+': Let The Other Forklift By';FKH.rev=b<0;if(b)FKH.look=[f.x+u[0]*b*FKH_LOOK,f.z+u[1]*b*FKH_LOOK];return}
 // the forks are in a rack / carrying one over its spot / just picked one up: what the forks need (fkplay.js fkForkTip)
 if(tip){FKH.icon=tip.icon;FKH.cmd=tip.cmd;FKH.up=tip.up!=null?tip.up:null;FKH.un=null;
  const u=[Math.sin(f.hd),Math.cos(f.hd)];if(/Back/.test(tip.cmd)&&!/Lift|Lower/.test(tip.cmd)){FKH.rev=true;FKH.look=[f.x-u[0]*FKH_LOOK,f.z-u[1]*FKH_LOOK]}else if(/Drive/.test(tip.cmd))FKH.look=[f.x+u[0]*FKH_LOOK,f.z+u[1]*FKH_LOOK];return}
 if(FKH.un){const d=Math.hypot(f.x-FKH.un.x,f.z-FKH.un.z);if(d<1.1&&FKH.un.t>0){const u=[Math.sin(f.hd),Math.cos(f.hd)],b=FKH.un.dir;
  FKH.rev=b<0;FKH.look=[f.x+u[0]*b*FKH_LOOK,f.z+u[1]*b*FKH_LOOK];FKH.icon=b<0?'⬇':'⬆';FKH.cmd=FKH.un.nose?'Back Up A Bit, Then Turn':b<0?'Stuck: Back Up A Bit, Then Straighten Up':'Stuck: Pull Ahead A Bit, Then Straighten Up';return}FKH.un=null}
 if(!st||!pts){FKH.cmd='';return}
 // the dead end it's going into is another forklift's right now (a trailer it's loading, a lane): wait short of it
 const tok=st.kind==='out'||st.kind==='tr'||st.kind==='front'||st.kind==='back'?whTok(st):null;
 if(tok&&whTokHeld(tok,f)&&!(f.toks||[]).includes(tok)){const A=WH.P(...st.e),d=Math.hypot(A[0]-f.x,A[1]-f.z);
  if(d<7||FKH.fin){FKH.icon='✋';FKH.cmd=`Wait Here: A Forklift Is In ${st.kind==='tr'?'That Trailer':st.kind==='out'?'The Outfeed':'That Lane'}`;FKH.wait=true;return}}
 FKH.wait=false;
 const c=[f.x,f.z],on=fkhOn(pts,c),lk=fkhAlong(pts,on.s+FKH_LOOK);FKH.look=lk.p;
 const at=fkAt(f),hd=[Math.sin(f.hd),Math.cos(f.hd)],to=[lk.p[0]-c[0],lk.p[1]-c[1]],ang=Math.atan2(hd[0]*to[1]-hd[1]*to[0],hd[0]*to[0]+hd[1]*to[1]); // + = to the right
 if(FKH.fin){const q=fkStopQ(st,f),u=[Math.sin(st.hd),Math.cos(st.hd)],off=f.load?FK.rkOff||0:0,back=()=>{FKH.rev=true;FKH.look=[st.p[0]-u[0]*2.5,st.p[1]-u[1]*2.5];FKH.icon='⬇'};FKH.icon='▲';
  // the forks in / the rack over its spot: fkForkTip had it. Past it, or off the line by more than the funnel takes: back up
  if(q[0]+off>.15&&f.load||q[0]>FK_INF){back();FKH.cmd='Too Far: Back Up A Little';return}
  // the outfeed with no rack on it yet: wait short of it, forks at pocket height
  if(!f.load&&st.kind==='out'&&!rackHere(rackLine.L[5])&&q[0]>-2.4){const y=st.y;FKH.up=y-.06;
   if(q[0]>-1.4){back();FKH.cmd='Back Up A Little · Wait For The Full Rack';return}
   FKH.icon='■';FKH.cmd='Stop Here · Wait For The Full Rack'+(f.cy<y-FK_PKLO||f.cy>y+FK_PKHI?` <small>Forks To ${(y-.06).toFixed(2)} M</small>`:'');FKH.look=null;return}
  if(Math.abs(q[1])>FK_FUNLAT||Math.abs(q[2])>FK_FUNANG){if(q[0]>-2.6){back();FKH.cmd=f.load?"Back Up · Line Up Straight With The Spot":"Back Up · Line Up Straight With The Rack";return}
   FKH.cmd=Math.abs(q[1])>FK_FUNLAT&&Math.abs(q[2])<.5?(q[1]>0?'Line Up: Move Left A Little':'Line Up: Move Right A Little'):ang<0?'Turn Left Into The Spot':'Turn Right Into The Spot';return}
  const d=Math.max(0,(f.load?-.15-off:FK_INB)-q[0]);
  if(!f.load){const y=st.y;
   if((f.cy<y-FK_PKLO||f.cy>y+FK_PKHI)&&q[0]>-FKH_UP){FKH.icon=f.cy<y-.06?'⇧':'⇩';FKH.up=y-.06;FKH.cmd=`Forks To Pocket Height <small>Mouse Wheel ${f.cy<y-.06?'Up':'Down'} · To ${(y-.06).toFixed(2)} M</small>`;return}
   FKH.cmd=`Forks In · Drive In Slowly${d>1?` <small>${d.toFixed(0)} M</small>`:''}`;return}
  // a rack going on top of another one: the forks must be up before the rack on them gets there
  if(st.y>.3&&f.cy<st.y+.02&&q[0]>-FKH_UP){FKH.icon='⇧';FKH.cmd=`Raise The Forks <small>Mouse Wheel Up · To ${(st.y+.06).toFixed(1)} M</small>`;FKH.up=st.y+.06;return}
  FKH.cmd=`Drive In Slowly · Line The Rack Up${d>1?` <small>${d.toFixed(0)} M</small>`:''}`;return}
 // forks still up (after a top rack): down to travel height before driving on (Justin: "don't be driving with your forks
 // in the air"; fkplay.js caps the speed meanwhile)
 if(f.cy>FK_HIGH){FKH.icon='⇩';FKH.up=f.load?WHF_CAR:WHF_CAR0;FKH.cmd='Lower The Forks Before Driving <small>Mouse Wheel Down</small>';FKH.look=null;return}
 // in a dead end (a lane, a trailer, the outfeed nose) and not going on in: straight out first, along its middle, out of
 // its open end (the outfeed: toward its entry; a trailer: toward the dock door; a lane: behind the truck, the way it came in)
 if(f.toks&&f.toks.length){const zs=fkStatic().zones.concat(fkDyn().zones),sh=fkShapes(f,f.x,f.z,f.hd),lat=q=>{const v=fkZAx(q.s);return Math.abs((c[0]-q.s.c[0])*v[1]-(c[1]-q.s.c[1])*v[0])},oe=WH.P(...whStop('out').e),z=zs.filter(q=>f.toks.includes(q.tok)&&sh.some(x=>whHit(x,q.s))&&(q.tok[0]==='L'?fkIn(q.s,c):q.tok!=='out'||fkIn(q.s,c)||Math.hypot(c[0]-oe[0],c[1]-oe[1])>1.2&&Math.abs(Math.sin(f.hd-Math.atan2(fkZAx(q.s)[0],fkZAx(q.s)[1])))<.3)).sort((p,q)=>lat(p)-lat(q))[0];  // (the one it's in most: nearest its middle line)
  if(z){const zu=fkZAx(z.s),ex=z.tok==='out'?WH.P(...whStop('out').e):z.tok.startsWith('tr')?(t=>t&&t.base)(WHJ.trs.find(t=>'tr'+t.dock===z.tok)):[c[0]-Math.sin(f.hd),c[1]-Math.cos(f.hd)];   // (a lane: the way it came in, forks first)
   const sg=z.tok[0]==='L'?(Math.sin(f.hd)*zu[0]+Math.cos(f.hd)*zu[1]>0?-1:1):ex&&((ex[0]-z.s.c[0])*zu[0]+(ex[1]-z.s.c[1])*zu[1])<0?-1:1,a=(c[0]-z.s.c[0])*zu[0]+(c[1]-z.s.c[1])*zu[1]+sg*FKH_LOOK,u=[Math.sin(f.hd),Math.cos(f.hd)];
   const fwd=(u[0]*zu[0]+u[1]*zu[1])*sg>0;FKH.rev=!fwd;FKH.look=[z.s.c[0]+zu[0]*a,z.s.c[1]+zu[1]*a];FKH.icon=fwd?'⬆':'⬇';FKH.cmd=fwd?'Drive Straight Out':'Back Straight Out';return}}
 // the way on is behind: a short way, back up to it; farther, turn round
 // (never backs toward the stop: it'd end up going in backwards)
 if(Math.abs(ang)>1.95&&Math.hypot(to[0],to[1])>.5){const far=fkhLen(pts)-on.s>8||pts.length<=3;
  if(!far){FKH.rev=true;FKH.icon='⬇';FKH.cmd='Back Up'+(Math.abs(ang)<2.9?(ang>0?' · Swing The Back Left':' · Swing The Back Right'):'');return}
  FKH.icon=ang<0?'↶':'↷';FKH.cmd=`Turn Around · Full ${ang<0?'Left':'Right'}`;return}
 // the next corner ahead: which way and how far
 let s=0,turn=null,dc=0;{let acc=0;for(let i=1;i<pts.length-1;i++){const p=pts[i-1],m=pts[i],r=pts[i+1];acc+=Math.hypot(m[0]-p[0],m[1]-p[1]);if(acc<on.s+.4)continue;
  const a1=[m[0]-p[0],m[1]-p[1]],a2=[r[0]-m[0],r[1]-m[1]],t=Math.atan2(a1[0]*a2[1]-a1[1]*a2[0],a1[0]*a2[0]+a1[1]*a2[1]);if(Math.abs(t)<.2)continue;turn=t;dc=acc-on.s;break}}
 const dir=t=>t<0?'Left':'Right',into=st.kind==='out'?'Into The Outfeed':st.kind==='tr'?'Into The Trailer':'Into The Lane';
 const lastTurn=turn!=null&&dc>=fkhLen(pts)-on.s-Math.hypot(st.p[0]-pts[pts.length-2][0],st.p[1]-pts[pts.length-2][1])-.5;
 if(Math.abs(ang)>.6){FKH.icon=ang<0?'⬅':'➡';FKH.cmd=`Turn ${dir(ang)}`;return}
 if(turn!=null&&dc<3){FKH.icon=turn<0?'⬅':'➡';FKH.cmd=`Turn ${dir(turn)} Now${lastTurn?' '+into:''}`;return}
 FKH.icon='⬆';FKH.cmd=turn!=null?`Straight Ahead · Turn ${dir(turn)} In ${Math.round(dc)} M`:'Straight Ahead'}
function fkhDir(f){return FKH.cmd?`<div class="fkDir">${FKH.icon?`<b>${FKH.icon}</b> `:''}${FKH.cmd}</div>`:''}
// ---------- floor paint and the sign ----------
function fkhTex(lines,w,h,bg,fg){const cv=document.createElement('canvas');cv.width=w;cv.height=h;const x=cv.getContext('2d');
 if(bg){x.fillStyle=bg;x.fillRect(0,0,w,h);x.strokeStyle=fg;x.lineWidth=h*.05;x.strokeRect(h*.04,h*.04,w-h*.08,h*.08>0?h-h*.08:h)}
 x.fillStyle=fg;x.textAlign='center';x.textBaseline='middle';lines.forEach((l,i)=>{x.font=`900 ${l[1]}px Arial,sans-serif`;x.fillText(l[0],w/2,h*(i+1)/(lines.length+1))});
 const t=new T.CanvasTexture(cv);t.anisotropy=4;return t}
function fkhMake(){if(FKH.g)return FKH.g;const g=new T.Group();g.name='fkHelp';
 const paint=new T.MeshBasicMaterial({color:'#ffd21f',transparent:true,opacity:.8,toneMapped:false,depthWrite:false,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
 // chevron pointing +z
 const sh=new T.Shape();sh.moveTo(-.36,-.1);sh.lineTo(0,.22);sh.lineTo(.36,-.1);sh.lineTo(.36,-.28);sh.lineTo(0,.04);sh.lineTo(-.36,-.28);sh.closePath();
 const cg=new T.ShapeGeometry(sh);cg.rotateX(Math.PI/2);const arr=new T.InstancedMesh(cg,paint,FKH_MAX);arr.count=0;arr.frustumCulled=false;g.add(arr);
 // the box: 4 bars (scaled to the box each time) + the words
 const bm=paint.clone();bm.opacity=.85;const box=new T.Group(),bars=[0,1,2,3].map(()=>{const m=new T.Mesh(new T.BoxGeometry(1,.012,1),bm);box.add(m);return m});
 const wt=fkhTex([['FORKS IN',150]],512,192,null,'#ffffff'),wm=new T.MeshBasicMaterial({map:wt,color:'#ffd21f',transparent:true,toneMapped:false,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
 const wg=new T.PlaneGeometry(1.9,.71);wg.rotateX(-Math.PI/2);wg.rotateY(Math.PI);const words=new T.Mesh(wg,wm);box.add(words);g.add(box);
 // the hanging outfeed sign (two chains to 1.6 m above it)
 const sg=new T.Group(),st=fkhTex([['OUTFEED · FULL RACKS',92],['FORKS IN · LIFT · BACK OUT',70]],1024,320,'#14324f','#ffffff');
 const face=new T.Mesh(new T.PlaneGeometry(1.9,.6),new T.MeshBasicMaterial({map:st,toneMapped:false}));face.position.z=-.026;face.rotation.y=Math.PI;sg.add(face);
 const backM=new T.MeshLambertMaterial({color:'#2a2f36'}),bk=new T.Mesh(new T.BoxGeometry(1.96,.66,.05),backM);sg.add(bk);
 for(const x of[-.8,.8]){const ch=new T.Mesh(new T.CylinderGeometry(.012,.012,1.6,5),backM);ch.position.set(x,1.1,0);sg.add(ch)}
 g.add(sg);g.visible=false;scene.add(g);
 return FKH.g={g,arr,box,bars,words,bm,sign:sg,on:null,m4:new T.Matrix4(),q:new T.Quaternion(),e:new T.Euler(),v:new T.Vector3(),one:new T.Vector3(1,1,1)}}
const FKH_GRN=new T.Color('#2ee86a'),FKH_YEL=new T.Color('#ffd21f');
function fkhDraw(f,st){const H=fkhMake(),pts=FKH.pts,show=!!(FK.on&&st&&pts&&!INTRO.on);H.g.visible=show;if(!show)return;
 if(H.g.parent!==scene)scene.add(H.g);
 // arrows: from 2.2 m ahead of the truck to the approach point (not on the last stretch into the stop: the box is there)
 let n=0;if(!FK.act&&!FKH.fin){const on=fkhOn(pts,[f.x,f.z]),end=fkhLen(pts)-Math.hypot(st.p[0]-pts[pts.length-2][0],st.p[1]-pts[pts.length-2][1]);
  for(let s=Math.ceil((on.s+2.2)/FKH_GAP)*FKH_GAP;s<end-.6&&n<FKH_MAX;s+=FKH_GAP){const a=fkhAlong(pts,s);
   H.e.set(0,Math.atan2(a.u[0],a.u[1]),0);H.q.setFromEuler(H.e);H.v.set(a.p[0],.03,a.p[1]);H.m4.compose(H.v,H.q,H.one);H.arr.setMatrixAt(n++,H.m4)}}
 H.arr.count=n;H.arr.instanceMatrix.needsUpdate=true;
 // the Stop Here box (the truck's whole footprint, its middle anywhere in FK_BOX)
 const B={b:1.2,f:FK_INF,w:FK_FUNLAT},a0=-B.b+FK_BODY.z0,a1=B.f+FK_BODY.z1,hw=B.w+FK_BODY.hw,L=a1-a0,mid=(a0+a1)/2,t=.09;
 H.box.position.set(st.p[0],.032,st.p[1]);H.box.rotation.y=st.hd;
 const [b0,b1,b2,b3]=H.bars;b0.scale.set(2*hw+t,1,t);b0.position.set(0,0,a0);b1.scale.set(2*hw+t,1,t);b1.position.set(0,0,a1);
 b2.scale.set(t,1,L);b2.position.set(-hw,0,mid);b3.scale.set(t,1,L);b3.position.set(hw,0,mid);
 H.words.position.set(0,.002,Math.min(a1-1.2,-B.b+FK_BODY.z1+.3));H.words.visible=!FK.act;
 const ok=!!fkForkTip(f)||!!FK.act;if(ok!==H.on){H.on=ok;H.bm.color.copy(ok?FKH_GRN:FKH_YEL);H.words.material.color.copy(ok?FKH_GRN:FKH_YEL)}
 // the outfeed sign: over the stretch in, facing the driver coming in
 const os=fkSpot(whStop('out')),A=WH.P(...os.e);H.sign.visible=true;
 H.sign.position.set((os.p[0]+A[0])/2,4.05,(os.p[1]+A[1])/2);H.sign.rotation.y=os.hd+Math.PI}
// ---------- every frame ----------
(()=>{const st=document.createElement('style');st.textContent='#fkHud .fkDir{background:#000c;padding:.3em .6em;font-weight:700;font-size:1.25em;color:#fff;border-left:.25em solid #2ee86a}#fkHud .fkDir b{color:#ffd21f;margin-right:.2em}#fkHud .fkDir small{color:#ffd21f;font-weight:400}';document.head.appendChild(st)})();
{const tick0=fkTick;fkTick=function(dt){const r=tick0.apply(this,arguments);const f=FK.f;
 if(!FK.on||!f||f.x==null){if(FKH.g)FKH.g.g.visible=false;return r}
 const st=FK.act?FK.act.st:FK.hint&&FK.hint.st;const id=st&&st.id;
 FKH.rT-=dt;if(st&&(FKH.rT<=0||id!==FKH.key)){FKH.rT=FKH_RT;FKH.key=id;FKH.pts=fkhRoute(f,st);FKH.st=st}
 if(!st){FKH.pts=null;FKH.key=''}
 if(FKH.pts)FKH.pts[0]=[f.x,f.z];
 if(FK.hitT>.7&&!FKH.un&&FK.why!=='forklift'&&!FKH.fin&&!fkInPocket(f)){FKH.un={x:f.x,z:f.z,dir:-(FK.hitDir||1),t:4};FK.hitT=0}if(FKH.un)FKH.un.t-=dt;
 FKH.up=null;fkhSay(f,st);
 // told to turn / line up / drive on, but the nose is against something: back up a bit first (fkhNosed)
 if(!FKH.un&&FKH.look&&!FKH.rev&&/^(Turn|Straight Ahead|Line Up)/.test(FKH.cmd)){const u=[Math.sin(f.hd),Math.cos(f.hd)],l=[FKH.look[0]-f.x,FKH.look[1]-f.z];
  if(fkhNosed(f,u[0]*l[1]-u[1]*l[0]>0?1:-1)){FKH.un={x:f.x,z:f.z,dir:-1,t:6,nose:true};fkhSay(f,st)}}
 fkhDraw(f,st);return r}}
