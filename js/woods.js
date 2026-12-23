// Shift Lead: the modelled woods (Dec 23 2026): Blender pines, junipers, rocks, grass tufts, forest floor and lawn in
// place of the stacked cones. models/woods.glb.js (window.WOODS_GLB_B64, packed by tools/make-woods.py) loads on the
// side (async); until it's in, or if it fails, scene.js buildForest's cone trees stay. Where everything stands comes
// from buildForest (FOR.ctx: the same seeded trees, the roads, courts, lot and buildings to keep clear of), so it follows
// every layout. Lives in `scene` like the forest.
// Drawing: every tree has a near, mid and far model, picked by its distance from the camera. One instanced mesh per
// model holds the trees on screen now; WOODS_CELL m patches off screen are left out. The meshes are refilled only when
// a patch comes on or goes off screen or a tree changes model, right before the frame is drawn, from arrays made once
// per layout: nothing is allocated per frame and nothing pops in late.
const WOODS_NIGHT=.8; // the woods are kept this much lighter than the night tint, so they read as trees and not as a black wall
const WOODS_CELL=24,WOODS_HYS=3,WOODS_MOVE=.6; // patch size (m); how much farther (m) a tree keeps its nearer model; how far the camera moves before distances are looked at again
// name, its own height (m; 0 = placed by scale), its crown radius / height, then the distances where near turns to mid, mid to far, far to nothing
const WOODS_K=[['pine-a',14,.235,28,65,1e4],['pine-b',14,.215,28,65,1e4],['pine-tall',18,.155,28,65,1e4],['pine-slim',12,.145,28,65,1e4],['spruce',19,.15,28,65,1e4],
 ['pine-young',5.5,.3,28,65,1e4],['sapling',4.5,.22,28,65,1e4],['bush-a',0,0,24,50,140],['bush-b',0,0,24,50,140],
 ['rock-boulder',0,0,22,22,90],['rock-mid-a',0,0,22,22,80],['rock-mid-b',0,0,22,22,80],['rock-slab',0,0,22,22,80],['rock-cluster',0,0,22,22,80],
 ['grass-short',0,0,20,20,60],['grass-tall',0,0,20,20,70],['grass-dry',0,0,20,20,65],['grass-patch',0,0,20,20,60]];
const WK=Object.fromEntries(WOODS_K.map((k,i)=>[k[0],i]));
const WOODS={on:false,busy:false,fail:false,tried:false,low:false,todo:[],g:null,G:null,M:null,P:null,D:null,floor:null,force:true,dirty:false,cx:1e9,cy:0,cz:0,nVis:0};
// is the file in but not on screen yet? (main.js keeps the black start cover up for that moment, so the swap isn't seen)
const woodsBusy=()=>!WOODS.on&&!WOODS.fail&&!!window.WOODS_GLB_B64&&!!T.GLTFLoader;
// low graphics: mid / far models only, no grass tufts (pause.js gfxApply)
function woodsLow(on){if(WOODS.low===on)return;WOODS.low=on;WOODS.force=true}

// ---------- loading: one small job a frame ----------
function woodsLoad(){if(WOODS.todo.length){try{WOODS.todo.shift()()}catch(e){woodsFail(e)}return}
 if(WOODS.tried||WOODS.fail||!window.WOODS_GLB_B64||!T.GLTFLoader||!FOR.ctx)return;WOODS.tried=true;
 try{new T.GLTFLoader().parse(b64buf(window.WOODS_GLB_B64),'',g=>{try{woodsParts(g.scene)}catch(e){woodsFail(e)}},woodsFail)}catch(e){woodsFail(e)}}
function woodsFail(e){WOODS.fail=true;WOODS.on=false;WOODS.todo=[];if(WOODS.g)scene.remove(WOODS.g);console.warn('Shift Lead: models/woods.glb did not load',e)}
// the file's models as geometry + outdoor material (tinted by setDay like the rest of the outdoors)
function woodsParts(root){const G={},M={},tex=[];
 const mt=m=>{if(M[m.name])return M[m.name];for(const t of[m.map,m.normalMap])if(t){t.anisotropy=m.alphaTest?2:ANISO;tex.push(t)} // (cut-out needles and blades: many layers over each other, so cheap filtering)
  if(m.name==='TreeLine'||m.name==='Grass')return M[m.name]=m; // only their pictures are used
  const o={map:m.map,alphaTest:m.alphaTest,side:m.side,vertexColors:m.vertexColors};if(m.normalMap)o.normalMap=m.normalMap;
  if(m.name==='ForestFloor')Object.assign(o,{vertexColors:true,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2});
  const n=outM('#'+m.color.getHexString(),o),e=OUT.mats[OUT.mats.length-1];e[2]=WOODS_NIGHT;outTint(e);return M[m.name]=n}; // (tinted here, not by OUT.h=null: that would wipe the start screen's own sky)
 root.traverse(o=>{if(!o.isMesh)return;const m=mt(o.material),k=[o.name,o.parent&&o.parent.name].find(n=>/_(near|mid|far)$/.test(n||''));if(k)(G[k]=G[k]||[]).push([o.geometry,m])}); // (two materials: a group of two meshes)
 for(const [n] of WOODS_K)for(const l of['near','far'])if(!G[n+'_'+l])throw new Error('no '+n+'_'+l);
 WOODS.G=G;WOODS.M=M;WOODS.g=new T.Group();
 WOODS.todo=tex.map(t=>()=>ren.initTexture(t));woodsQueue()}
function woodsQueue(){const later=WOODS.todo.filter(f=>!f.plant),job=f=>{f.plant=true;return f}; // a layout change half way: plant again
 WOODS.todo=later.concat([job(()=>{WOODS.L=woodsTrees(FOR.ctx)}),job(()=>woodsGround(FOR.ctx,WOODS.L)),job(()=>{woodsArrays(WOODS.L);WOODS.L=null}),job(()=>{woodsFloor(FOR.ctx)}),job(woodsShow)])}
// swap: the cones go, the models, lawn and far tree line come in
function woodsShow(){WOODS.on=true;WOODS.force=true;scene.add(WOODS.g);
 for(const o of FOR.old||[]){FOR.g.remove(o);o.dispose();o.geometry.dispose()}FOR.old=null;
 if(!WOODS.blob)WOODS.blob=canvasTex(64,64,g=>{const q=g.createRadialGradient(32,32,0,32,32,31);q.addColorStop(0,'#fff');q.addColorStop(.5,'#d8d8d8');q.addColorStop(.78,'#707070');q.addColorStop(1,'#000');g.fillStyle='#000';g.fillRect(0,0,64,64);g.fillStyle=q;g.fillRect(0,0,64,64)});
 FOR.m.shadow.alphaMap=WOODS.blob; // the dark patch under each tree fades right out: on bare soil the old one's rim showed
 const lt=WOODS.M.Grass.map,m=OUT.lawn.material;lt.wrapS=lt.wrapT=T.RepeatWrapping;lt.repeat.set(450,450);m.map=lt; // a 4 m tile
 const e=OUT.mats.find(q=>q[0]===m);e[1].setRGB(.8,1,.64);outTint(e);
 const rt=WOODS.M.TreeLine.map;rt.wrapS=T.RepeatWrapping;rt.wrapT=T.ClampToEdgeWrapping;rt.repeat.set(1,-.985);rt.offset.set(0,.995);FOR.m.ring.map=rt} // (glTF pictures are upside down for our ring)
// scene.js buildForest calls this when the forest was laid out again
function woodsReplant(){if(!WOODS.G||WOODS.fail)return;if(!WOODS.on){woodsQueue();return}
 try{const L=woodsTrees(FOR.ctx);woodsGround(FOR.ctx,L);woodsArrays(L);woodsFloor(FOR.ctx);WOODS.force=true}catch(e){woodsFail(e);FOR.again()}} // (failed: the cone trees come back)

// ---------- where things stand ----------
const wRnd=sd=>()=>{sd=(sd*16807)%2147483647;return (sd-1)/2147483646};
const wHash=(i,j,o)=>{let h=Math.imul(i,374761393)+Math.imul(j,668265263)+Math.imul(o,974711)|0;h=Math.imul(h^h>>>13,1274126177);return ((h^h>>>16)>>>0)/4294967296};
function wNoise(x,z,s,o){x/=s;z/=s;const i=Math.floor(x),j=Math.floor(z);let u=x-i,v=z-j;u=u*u*(3-2*u);v=v*v*(3-2*v); // smooth noise, 0..1
 return (wHash(i,j,o)*(1-u)+wHash(i+1,j,o)*u)*(1-v)+(wHash(i,j+1,o)*(1-u)+wHash(i+1,j+1,o)*u)*v}
// a look-up grid of points: near(x,z) = distance to the nearest one (up to about a cell away, else 9)
function wGrid(S){const m=new Map(),id=(i,j)=>(i+500)*1000+j+500;return {add(x,z,k){const q=id(Math.floor(x/S),Math.floor(z/S));let a=m.get(q);if(!a)m.set(q,a=[]);a.push([x,z,k])},
 each(x,z,f){const i=Math.floor(x/S),j=Math.floor(z/S);for(let a=-1;a<2;a++)for(let b=-1;b<2;b++){const l=m.get(id(i+a,j+b));if(l)for(const p of l)f(p)}},
 near(x,z){let d=81;this.each(x,z,p=>{const e=(x-p[0])**2+(z-p[1])**2;if(e<d)d=e});return Math.sqrt(d)}}}
// the forest's own trees: same spots, heights and greens; neighbours get different shapes. One entry: [kind,x,y,z,turn,sx,sy,colour,bark,brightness]
function woodsTrees(C){const L=[],r=wRnd(2026),gr=C.grid=wGrid(7),cnt=new Float32Array(WOODS_K.length);
 const pick=(x,z,pool)=>{cnt.fill(0);gr.each(x,z,p=>{if((p[0]-x)**2+(p[1]-z)**2<49)cnt[p[2]]++});let b=0,bv=1e9;for(const [n,w] of pool){const v=(cnt[WK[n]]+r()*1.2)/w;if(v<bv){bv=v;b=WK[n]}}return b};
 const FULL=[['pine-a',2.5],['pine-b',2.5],['pine-slim',.8]],FULLT=[['pine-a',2],['pine-b',2],['pine-tall',2]],TALL=[['spruce',2],['pine-slim',1],['pine-tall',.8]],TALLT=[['spruce',2.5],['pine-tall',1.5]],YNG=[['pine-young',1.5],['sapling',1]];
 for(const t of C.trees){const x=t[0],z=t[2],h=t.h;
  if(t.kind===3&&r()<.3){const s=h*.42,k=WK[r()<.5?'bush-a':'bush-b'];L.push([k,x,-YD,z,t[6],s*(.9+r()*.25),s*(.85+r()*.3),t.c,t[7],t[8]]);gr.add(x,z,k);continue} // a juniper among the little ones along the edge
  const k=pick(x,z,t.kind===0?(h>13?FULLT:FULL):t.kind===1?(h>15?TALLT:TALL):YNG),K=WOODS_K[k],s=h/K[1];gr.add(x,z,k);
  L.push([k,x,-YD,z,t[6],s*Math.min(1.16,Math.max(.86,t.w/K[2])),s,t.c,t[7],t[8]])}
 return L}
// rocks and grass tufts on the grass between the paving and a little way into the woods, never on anything paved
function woodsGround(C,L){const r=wRnd(4),rr=(a,b)=>a+r()*(b-a),B=C.WB?[C.H,C.WB]:[C.H],fr=C.fr,P=[0,0,0],rocks=[],y=-YD-.08,WARM=['#7c915c','#879864','#908f60','#718a50'],any=a=>a[Math.floor(r()*a.length)];
 const free=(x,z,m)=>!C.road(x,z,m)&&!C.lotIn(x,z,m)&&C.outside(x,z)>6.1+m;
 const clump=(x,z)=>wNoise(x,z,3.1,1)*.6+wNoise(x,z,9,2)*.4,spot=tuft=>{for(let k=0;k<400;k++){const b=any(B);let x=rr(b.x0-30,b.x1+30),z=rr(b.z0-30,b.z1+30);
   if(fr&&r()<.35){const a=rr(-34,34),q=rr(0,44);x=fr.x+fr.t[0]*a-fr.n[0]*q;z=fr.z+fr.t[1]*a-fr.n[1]*q} // more round the parking lot
   if(tuft&&clump(x,z)<=.36)continue; // tufts grow in clumps
   if((C.outside(x,z)<25||C.lotIn(x,z,14))&&free(x,z,.8)){P[0]=x;P[1]=z;return true}}return false};
 const put=(k,x,z,s,c)=>L.push([WK[k],x,y,z,r()*6.283,s,s,c,c,1]);
 for(let n=0,g=0;n<64&&g<3000;g++){if(!spot())return;const [x,z]=P,big=r();
  if(C.grid.near(x,z)<1.5)continue;const gap=r()<.3?2:6;if(rocks.some(q=>Math.hypot(x-q[0],z-q[1])<gap))continue;
  const [k,rad]=big<.13?['rock-boulder',1.1]:big<.36?['rock-mid-a',.62]:big<.58?['rock-mid-b',.5]:big<.76?['rock-slab',.85]:['rock-cluster',.5],s=rr(.75,1.25);
  if(!free(x,z,rad*s))continue;put(k,x,z,s,'#ffffff');rocks.push([x,z,rad*s]);n++;
  for(let i=3+Math.floor(r()*5);i>0;i--){const a=rr(0,6.28),d=rad*s*rr(.95,1.35),u=x+d*Math.cos(a),v=z+d*Math.sin(a);if(free(u,v,.5))put(any(['grass-tall','grass-dry','grass-short','grass-short']),u,v,rr(.6,1.1),any(WARM))}} // grass gathers round a rock
 for(let n=0,g=0;n<2100&&g<60000;g++){if(!spot(true))return;const [x,z]=P,cl=clump(x,z);
  const t=C.grid.near(x,z);if(t<.55||r()>(cl-.36)*3.2*(t>=5?.55:t>2?1:.3)||rocks.some(q=>Math.hypot(x-q[0],z-q[1])<q[2]*.85))continue;
  const q=r()*(cl>.6?100:86);put(q<34?'grass-short':q<68?'grass-patch':q<80?'grass-dry':'grass-tall',x,z,rr(.6,1.2)*(t>5?.75:1),any(WARM));n++}}
// soil and needles over the grass: fades out in uneven patches away from the trunks, solid far out; never on paving
function woodsFloor(C){const gr=wGrid(6),A=new Map(),cx=Math.round(C.mx),cz=Math.round(C.mz);for(const t of C.trees)gr.add(t[0],t[2]);
 const al=(x,z)=>{const o=C.outside(x,z);if(o<6.3||C.road(x,z,0)||C.lotIn(x,z,.4))return 0;const aw=clamp01((o-46)/14);if(aw>=1)return 1;
  return clamp01((4.4+3.2*aw-gr.near(x,z)-(wNoise(x,z,2.7,5)-.5)*2.2-(wNoise(x,z,7,6)-.5)*1.5)/1.9)};
 const key=(x,z)=>(x-cx+1024)*2048+z-cz+1024,at=(x,z)=>{const k=key(x,z);let a=A.get(k);if(a===undefined)A.set(k,a=al(x,z));return a};
 const pos=[],col=[],uv=[],idx=[],V=new Map(),vert=(x,z)=>{const k=key(x,z);let i=V.get(k);if(i!==undefined)return i;i=pos.length/3;V.set(k,i);const a=at(x,z),g=.58+.32*wNoise(x,z,5,7)+.24*wNoise(x,z,23,3);
  pos.push(x,0,z);uv.push(x/3.4,z/3.4);col.push(g,g,g*.98,a>.93?1:a);return i};
 const split=(x,z,s)=>{let lo=2,hi=0;const n=s>2?4:1;for(let i=0;i<=n;i++)for(let j=0;j<=n;j++){const a=at(x+i*s/n,z+j*s/n);if(a<lo)lo=a;if(a>hi)hi=a}
  if(hi<=0)return;if(s===2||(s===4&&C.outside(x+2,z+2)>58)||lo>.93){const a=vert(x,z),b=vert(x+s,z),c=vert(x+s,z+s),d=vert(x,z+s);idx.push(a,d,c,a,c,b);return}
  const h=s/2;split(x,z,h);split(x+h,z,h);split(x,z+h,h);split(x+h,z+h,h)};
 for(let i=-14;i<14;i++)for(let j=-14;j<14;j++)split(cx+i*16,cz+j*16,16);
 const g=new T.BufferGeometry(),n=new Float32Array(pos.length);for(let k=1;k<n.length;k+=3)n[k]=1;
 g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('normal',new T.BufferAttribute(n,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setAttribute('color',new T.Float32BufferAttribute(col,4));g.setIndex(idx);
 if(WOODS.floor){WOODS.floor.geometry.dispose();WOODS.floor.geometry=g}
 else{const m=WOODS.floor=new T.Mesh(g,WOODS.M.ForestFloor);m.position.y=-YD-.062;m.renderOrder=-2;m.frustumCulled=false;WOODS.g.add(m)}}

// ---------- drawing ----------
// L sorted into patches, as flat arrays: matrices, colours, kind, position, the model shown now (0 near, 1 mid, 2 far, 3 none)
function woodsArrays(L){const N=L.length,cells=new Map(),c=new T.Color(),NK=WOODS_K.length,tot=new Int32Array(NK);
 for(const a of L){tot[a[0]]++;const id=(Math.floor(a[1]/WOODS_CELL)+500)*1000+Math.floor(a[3]/WOODS_CELL);let q=cells.get(id);if(!q)cells.set(id,q=[]);q.push(a)}
 const D=WOODS.D={N,M:new Float32Array(N*16),C:new Float32Array(N*3),B:new Float32Array(N*3),K:new Uint8Array(N),X:new Float32Array(N),Z:new Float32Array(N),l:new Uint8Array(N).fill(2),cells:[]};let i=0;
 for(const q of cells.values()){const e={a:i,b:0,s:new T.Sphere(),far:false,vis:false,d:0};let x0=1e9,x1=-1e9,z0=1e9,z1=-1e9,h=1;
  for(const a of q){const o=i*16,cs=Math.cos(a[4]),sn=Math.sin(a[4]),K=WOODS_K[a[0]],M=D.M,w=K[1]?K[1]*.3*a[5]:2*a[5];
   M[o]=cs*a[5];M[o+2]=-sn*a[5];M[o+5]=a[6];M[o+8]=sn*a[5];M[o+10]=cs*a[5];M[o+12]=a[1];M[o+13]=a[2];M[o+14]=a[3];M[o+15]=1;
   c.set(a[7]).multiplyScalar(a[9]);c.toArray(D.C,i*3);c.set(a[8]).multiplyScalar(a[9]);c.toArray(D.B,i*3);D.K[i]=a[0];D.X[i]=a[1];D.Z[i]=a[3];
   x0=Math.min(x0,a[1]-w);x1=Math.max(x1,a[1]+w);z0=Math.min(z0,a[3]-w);z1=Math.max(z1,a[3]+w);h=Math.max(h,(K[1]||1.5)*a[6]*1.05);i++}
  e.b=i;e.s.center.set((x0+x1)/2,-YD+h/2,(z0+z1)/2);e.s.radius=Math.hypot(x1-x0,h,z1-z0)/2;D.cells.push(e)}
 // the instanced meshes (drawn after the hall and near before far, so what's hidden costs little): kept between layouts, made again only if a kind now has more trees than fit
 const P=WOODS.P=WOODS.P||new Array(NK*3).fill(null);
 WOODS_K.forEach((K,k)=>['near','mid','far'].forEach((lv,l)=>{const parts=WOODS.G[K[0]+'_'+lv],old=P[k*3+l];if(!parts||(old&&old.cap>=tot[k])||!tot[k])return;
  if(old)for(const m of old.im){WOODS.g.remove(m);m.dispose()}
  const cap=Math.ceil(tot[k]*1.2)+8,dyn=n=>new T.InstancedBufferAttribute(new Float32Array(cap*n),n).setUsage(T.DynamicDrawUsage),p=P[k*3+l]={n:0,cap,m:dyn(16),c:dyn(3),b:null,im:[]};
  for(const [g,mt] of parts){const im=new T.InstancedMesh(g,mt,1);im.instanceMatrix=p.m;im.instanceColor=mt===WOODS.M.Bark?(p.b=dyn(3)):p.c;im.count=0;im.visible=false;im.frustumCulled=false;im.matrixAutoUpdate=false;im.renderOrder=.1*(l+1);WOODS.g.add(im);p.im.push(im)}}))}
const _wPV=new T.Matrix4(),_wF=new T.Frustum(),wUp=(a,n)=>{a.updateRange.offset=0;a.updateRange.count=n*a.itemSize;a.needsUpdate=true};
// right before the picture is drawn (parts.js drawMain)
function woodsTick(){if(!WOODS.on){woodsLoad();return}
 const W=WOODS,D=W.D,c=cam.position,X=D.X,Z=D.Z,K=D.K,l=D.l,cs=D.cells,H2=WOODS_HYS;let dirty=W.force;
 // the camera has moved: which model does each tree near it need?
 if(W.force||(c.x-W.cx)**2+(c.y-W.cy)**2+(c.z-W.cz)**2>WOODS_MOVE*WOODS_MOVE){W.cx=c.x;W.cy=c.y;W.cz=c.z;
  for(let q=0;q<D.cells.length;q++){const e=D.cells[q],s=e.s,dc=Math.hypot(c.x-s.center.x,c.z-s.center.z),far=dc-s.radius>145;e.d=dc;if(far&&e.far&&!W.force)continue;e.far=far;
   for(let i=e.a;i<e.b;i++){const k=WOODS_K[K[i]],d=Math.hypot(X[i]-c.x,Z[i]-c.z),o=l[i];let n;
    if(W.low)n=K[i]>=WK['grass-short']?3:d<k[4]+(o<2?H2:0)&&k[4]>k[3]?1:d<k[5]+(o<3?H2:0)?2:3;
    else n=d<k[3]+(o<1?H2:0)?0:d<k[4]+(o<2?H2:0)&&k[4]>k[3]?1:d<k[5]+(o<3?H2:0)?2:3;
    if(n!==o){l[i]=n;if(e.vis)dirty=true}}}
  for(let a=1;a<cs.length;a++){const e=cs[a];let b=a-1;while(b>=0&&cs[b].d>e.d){cs[b+1]=cs[b];b--}cs[b+1]=e}} // nearest patches first (nearly sorted already: cheap)
 W.force=false;
 cam.updateMatrixWorld();_wPV.multiplyMatrices(cam.projectionMatrix,_wPV.copy(cam.matrixWorld).invert());_wF.setFromProjectionMatrix(_wPV);
 for(let q=0;q<D.cells.length;q++){const e=D.cells[q],v=_wF.intersectsSphere(e.s);if(v!==e.vis){e.vis=v;dirty=true}}
 if(!dirty)return;
 const P=W.P,M=D.M,C=D.C,B=D.B;for(let k=0;k<P.length;k++)if(P[k])P[k].n=0;
 for(let q=0;q<D.cells.length;q++){const e=D.cells[q];if(!e.vis)continue;
  for(let i=e.a;i<e.b;i++){if(l[i]>2)continue;const p=P[K[i]*3+l[i]],n=p.n++,a=p.m.array,cc=p.c.array;for(let j=0,o=n*16,u=i*16;j<16;j++)a[o+j]=M[u+j];
   cc[n*3]=C[i*3];cc[n*3+1]=C[i*3+1];cc[n*3+2]=C[i*3+2];if(p.b){const bb=p.b.array;bb[n*3]=B[i*3];bb[n*3+1]=B[i*3+1];bb[n*3+2]=B[i*3+2]}}}
 for(let k=0;k<P.length;k++){const p=P[k];if(!p)continue;for(const m of p.im){m.count=p.n;m.visible=p.n>0}if(p.n){wUp(p.m,p.n);wUp(p.c,p.n);if(p.b)wUp(p.b,p.n)}}}
