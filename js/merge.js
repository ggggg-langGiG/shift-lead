// Shift Lead: fewer draw calls (loads after hopdecor.js / whbuild.js, before game.js). buildWorld (scene.js) calls
// mergeWorld() at its very end.
//
// Every separate mesh costs the browser one draw call in the picture and one more in the shadow map, and the hall is
// thousands of little boxes and pipes. Here the ones that just stand there are baked together: everything that uses the
// SAME material object (so a lamp, a tinted wall or a faded panel still changes exactly as before), throws / takes shadows
// the same way and stands in the same MRG_CELL m square becomes one mesh. Nothing looks or plays any different.
//
// What is never baked: anything see-through (its draw order matters), sprites, instanced meshes, people, hidden things,
// and every object the game keeps a reference to (mrgFind: cap boxes, robot arms' links, bottles, lamps, screens, bins,
// doors, shutters, racks, rack-conveyor motors, cars, the watcher eye ...) with everything inside it.
// Things that move as one stiff piece (mrgBodies: a trailer, a forklift's body, its fork carriage, a robot's head, the wooden cap pallet) are baked
// inside their own group, so they still drive, lift and turn; their loose parts are left out as above.
//
// Safety net (mrgArm / mrgTrip): the original meshes are taken out of the scene but kept, and watched. The moment any code
// moves, turns, hides, re-colours (a new material), removes or adds to one, it is put back as its own mesh and cut out of
// the baked one, before that change is drawn. So a new moving part somebody adds later works without knowing about this
// file. Clicks (raycasts) go to the originals, so pick() still finds the machine.
//
// MERGE.on=false before a buildWorld() builds the old way (for before / after checks); MERGE.trips lists what was put back.
const MERGE={on:true,chunks:[],trips:[],n:0,t:0};
const MRG_CELL=16; // m: the size of the squares, so what's off screen is still skipped (like RACK_CELL / FOR_CELL)
const MRG_WAIT=700; // ms without a layout change before the hall is baked again while the editor is open
const MRG_BIG=9;   // m: anything with a bounding radius past this (walls, long rails) goes in its own set per square

// ---------- what to leave alone ----------
// top-level state that holds on to objects in the world. mrgFind walks these; a name that doesn't exist is skipped.
const mrgState=()=>[stObj,props,forks,fans,RACK_MOTORS,rackLine,capFeed,dockInfo,HALL,watchers,typeof stairsAll!=='undefined'&&stairsAll,
 typeof WH!=='undefined'&&WH,typeof WHJ!=='undefined'&&WHJ,typeof LOT!=='undefined'&&LOT,typeof BAL!=='undefined'&&BAL,typeof FK!=='undefined'&&FK];
// every Object3D reachable from those (through plain objects, arrays and userData)
function mrgFind(){const seen=new Set(),out=new Set(),st=mrgState().map(v=>[v,0]);
 while(st.length){const [v,d]=st.pop();if(!v||typeof v!=='object'||seen.has(v)||d>7)continue;seen.add(v);
  if(v.isObject3D){out.add(v);for(const k in v.userData)st.push([v.userData[k],d+1]);continue}
  if(v.isBufferGeometry||v.isMaterial||v.isTexture||ArrayBuffer.isView(v)||(typeof Node!=='undefined'&&v instanceof Node))continue;
  if(Array.isArray(v)){if(typeof v[0]==='number')continue;for(const x of v)st.push([x,d+1]);continue}
  const p=Object.getPrototypeOf(v);if(p!==Object.prototype&&p!==null)continue;
  for(const k in v)st.push([v[k],d+1])}
 return out}
// containers that are referenced but only stand there: their insides may be baked (the parts held separately are not)
function mrgPlaces(){const s=new Set();
 for(const o of stObj){s.add(o.g);if(o.slot&&o.slot.fg)s.add(o.slot.fg)}
 for(const p of props)if(p.kind!=='caps')s.add(p.g);if(typeof stairsAll!=='undefined')for(const q of stairsAll)s.add(q.g);
 if(typeof BAL!=='undefined'&&BAL.root)s.add(BAL.root);if(typeof LOT!=='undefined'&&LOT.g)s.add(LOT.g);
 return s}
// stiff moving pieces: baked inside their own group
function mrgBodies(){const s=new Set(),add=g=>{if(g&&g.isObject3D)s.add(g)};
 for(const f of forks){add(f.g);add(f.car);if(f.tk)add(f.tk.g)}
 if(typeof WHJ!=='undefined'&&WHJ.trs)for(const t of WHJ.trs)add(t&&t.g);
 for(const p of props)if(p.kind==='caps')add(p.g); // the pallet jack wheels it in and out (its boxes are separate: they go one by one)
 for(const o of stObj)if(o.arm){const u=o.arm.userData;add(o.arm);add(u.wristG);add(u.head)}
 return s}

// ---------- the safety net ----------
// A watched object keeps its record in o._mg {parts: [chunk, first index, how many] or null for a group, kids, v: the watched values}.
// Its position / scale are switched in place to a Vector3 whose x, y, z tell mrgTrip when they really change, so code that
// kept a reference to them is covered too; rotation / quaternion already have a change callback in three.js.
const mrgVec=Object.create(T.Vector3.prototype),mrgProtos=new Map(),MRG_KEYS=['visible','material','geometry','castShadow','receiveShadow','renderOrder'];
for(const a of['x','y','z'])Object.defineProperty(mrgVec,a,{get(){return this['_'+a]},set(v){if(v===this['_'+a])return;mrgTrip(this._mg);this[a]=v}});
function mrgProto(p){let q=mrgProtos.get(p);if(!q){q=Object.create(p);for(const k of MRG_KEYS)Object.defineProperty(q,k,{get(){return this._mg.v[k]},set(v){if(v===this._mg.v[k])return;mrgTrip(this);this[k]=v}});mrgProtos.set(p,q)}return q}
function mrgVecOn(v,o){const x=v.x,y=v.y,z=v.z;delete v.x;delete v.y;delete v.z;v._x=x;v._y=y;v._z=z;v._mg=o;Object.setPrototypeOf(v,mrgVec)}
function mrgVecOff(v){const x=v._x,y=v._y,z=v._z;Object.setPrototypeOf(v,T.Vector3.prototype);delete v._x;delete v._y;delete v._z;delete v._mg;v.x=x;v.y=y;v.z=z}
function mrgArm(o,parts){const v={},q=o.quaternion,r=o.rotation,k={x:q._x,y:q._y,z:q._z,w:q._w};
 for(const a of MRG_KEYS){v[a]=o[a];delete o[a]}
 const m=o._mg={parts,kids:[],v,out:false,proto:Object.getPrototypeOf(o),qf:q._onChangeCallback,rf:r._onChangeCallback};
 Object.setPrototypeOf(o,mrgProto(m.proto));mrgVecOn(o.position,o);mrgVecOn(o.scale,o);
 const chk=()=>{if(q._x!==k.x||q._y!==k.y||q._z!==k.z||q._w!==k.w)mrgTrip(o)};
 q._onChangeCallback=function(){m.qf.call(this);if(o._mg===m)chk()};r._onChangeCallback=function(){m.rf.call(this);if(o._mg===m)chk()}}
// back in its parent's list (and the parent in its own, if that was an empty group we took out)
function mrgIn(o){const m=o._mg;if(m&&m.out){m.out=false;mrgIn(o.parent);if(!o.parent.children.includes(o))o.parent.children.push(o)}}
// something changed on o: it (and everything inside it) goes back to being ordinary meshes
function mrgTrip(o){const m=o&&o._mg;if(!m)return;
 mrgIn(o);delete o._mg;Object.setPrototypeOf(o,m.proto);for(const a of MRG_KEYS)o[a]=m.v[a];
 mrgVecOff(o.position);mrgVecOff(o.scale);o.quaternion._onChangeCallback=m.qf;o.rotation._onChangeCallback=m.rf;o.matrixWorldNeedsUpdate=true;
 if(m.parts){MERGE.trips.push(o);
  for(const [c,i0,n] of m.parts){const ix=c.geometry.index,u=ix.updateRange;ix.array.fill(ix.array[i0],i0,i0+n);  // its triangles shrink to a point
   if(u.count<0){u.offset=i0;u.count=n}else{const e=Math.max(u.offset+u.count,i0+n);u.offset=Math.min(u.offset,i0);u.count=e-u.offset}
   ix.needsUpdate=true;c.userData.src.delete(o);if(!c.userData.src.size)c.visible=false}}
 for(const k of m.kids)mrgTrip(k)}
// taking a watched object out of its parent, or putting something into an emptied group, counts as a change
{const P=T.Object3D.prototype,rm=P.remove,ad=P.add;
 P.remove=function(...a){for(const o of a)if(o&&o._mg)mrgTrip(o);return rm.apply(this,a)};
 P.add=function(...a){if(this._mg)mrgIn(this);return ad.apply(this,a)}}
// clicks: ask the originals, so the hit is the same object as before (its userData, its parents)
function mrgHitRay(rc,hits){for(const o of this.userData.src){if(this.userData.body)o.updateWorldMatrix(true,false);
  if(this.userData.lead(o)===this)o.raycast(rc,hits)}}
const mrgLead=o=>o._mg&&o._mg.parts[0][0]; // (a mesh with several materials is in several chunks: only the first one asks it)

// ---------- baking ----------
// can this mesh be baked at all? Only plain solid ones with ordinary geometry.
function mrgOk(o){if(!o.isMesh||o.isInstancedMesh||o.isSkinnedMesh||o.children.length||!o.visible||!o.frustumCulled||!o.matrixAutoUpdate||o.userData.shared||
  o.customDepthMaterial||o.customDistanceMaterial||o.onBeforeRender!==T.Object3D.prototype.onBeforeRender||o.layers.mask!==1)return false;
 const g=o.geometry,a=g&&g.attributes;if(!a||!a.position||!a.normal||g.morphAttributes.position||g.drawRange.start!==0||g.drawRange.count!==Infinity)return false;
 for(const k in a)if(!/^(position|normal|uv)$/.test(k)||a[k].isInterleavedBufferAttribute||!(a[k].array instanceof Float32Array))return false;
 const ms=Array.isArray(o.material)?o.material:[o.material];if(Array.isArray(o.material)&&(!g.groups.length||g.groups.some(q=>!ms[q.materialIndex])))return false;
 return ms.every(m=>m&&!m.userData.shared&&!m.vertexColors&&!m.wireframe&&m.visible&&(!m.transparent||m===aoM&&o.renderOrder===1))} // aoM: the soft floor shadows, all one plain black drawn after the rest, so their order can't show
// now = don't wait. Baking takes about half as long as building the hall, so while the layout editor is open (Panels drawer) a
// change shows straight away, unbaked, and the baking is done once, when the map has been left alone for MRG_WAIT ms.
const mrgLater=()=>{MERGE.t=setTimeout(()=>drag===null?mergeWorld(true):mrgLater(),MRG_WAIT)}; // drag (main.js): a machine is being dragged on the map
function mergeWorld(now){clearTimeout(MERGE.t);MERGE.chunks=[];MERGE.trips=[];MERGE.n=0;if(!MERGE.on)return;
 if(now!==true&&!$('drawer').hidden){mrgLater();return}
 scene.updateMatrixWorld(true);
 const held=mrgFind(),places=mrgPlaces(),bodies=mrgBodies(),by=new Map(),v=new T.Vector3(),inv=new Map(),m4=new T.Matrix4(),n3=new T.Matrix3();
 // walk the world: body = the stiff piece we're inside (null: the hall itself)
 const walk=(o,body)=>{for(const c of o.children){
   if(bodies.has(c)){walk(c,c);continue} // (also one that's away just now: its baked meshes are inside it, so they hide with it)
   if(!c.visible)continue;
   if(held.has(c)&&!places.has(c))continue;
   if(c.children.length){walk(c,body);continue}
   if(mrgOk(c))put(c,body)}};
 const put=(o,body)=>{const g=o.geometry,ms=Array.isArray(o.material)?o.material:null;if(!g.boundingSphere)g.computeBoundingSphere();
  const s=g.boundingSphere,r=s.radius*o.matrixWorld.getMaxScaleOnAxis();v.copy(s.center).applyMatrix4(o.matrixWorld);
  const at=body?body.uuid:Math.floor(v.x/MRG_CELL)+','+Math.floor(v.z/MRG_CELL)+(r>MRG_BIG?'b':''),all=g.index?g.index.count:g.attributes.position.count;
  const it={o,body,b:[]},key=[at,o.castShadow?1:0,o.receiveShadow?1:0,o.renderOrder].join();
  for(const q of ms?g.groups:[{start:0,count:all}]){const m=ms?ms[q.materialIndex]:o.material,k=key+m.uuid;let e=by.get(k);
   if(!e)by.set(k,e={m,body,cast:o.castShadow,recv:o.receiveShadow,ro:o.renderOrder,L:[]});e.L.push([it,q.start,q.count]);it.b.push(e)}};
 walk(world,null);
 // a set of one saves nothing. A mesh is baked only if all its parts can be, so drop the lonely ones until it settles
 for(let more=true;more;){more=false;for(const e of by.values())if(!e.out&&new Set(e.L.map(q=>q[0])).size<2){e.out=true;for(const [it] of e.L)if(!it.out){it.out=true;more=true}}
  if(more)for(const e of by.values())e.L=e.L.filter(q=>!q[0].out)}
 const items=new Map();
 for(const e of by.values()){if(e.out||!e.L.length)continue;let nv=0,ni=0;
  for(const [it,,n] of e.L){nv+=it.o.geometry.attributes.position.count;ni+=n}
  const P=new Float32Array(nv*3),N=new Float32Array(nv*3),U=new Float32Array(nv*2),I=nv>65535?new Uint32Array(ni):new Uint16Array(ni);let a=0,i=0;
  const geo=new T.BufferGeometry(),c=new T.Mesh(geo,e.m),src=new Set();
  if(e.body&&!inv.has(e.body))inv.set(e.body,e.body.matrixWorld.clone().invert());
  for(const [it,s0,n] of e.L){const o=it.o,g=o.geometry,p=g.attributes.position.array,q=g.attributes.normal.array,u=g.attributes.uv,cnt=g.attributes.position.count,ix=g.index&&g.index.array;
   const M4=e.body?m4.multiplyMatrices(inv.get(e.body),o.matrixWorld):o.matrixWorld,w=M4.elements,t=n3.getNormalMatrix(M4).elements;
   for(let k=0;k<cnt;k++){const x=p[k*3],y=p[k*3+1],z=p[k*3+2],nx=q[k*3],ny=q[k*3+1],nz=q[k*3+2],j=(a+k)*3;
    P[j]=w[0]*x+w[4]*y+w[8]*z+w[12];P[j+1]=w[1]*x+w[5]*y+w[9]*z+w[13];P[j+2]=w[2]*x+w[6]*y+w[10]*z+w[14];
    const ax=t[0]*nx+t[3]*ny+t[6]*nz,ay=t[1]*nx+t[4]*ny+t[7]*nz,az=t[2]*nx+t[5]*ny+t[8]*nz,l=Math.hypot(ax,ay,az)||1;N[j]=ax/l;N[j+1]=ay/l;N[j+2]=az/l}
   if(u)U.set(u.array.subarray(0,cnt*2),a*2);
   const flip=M4.determinant()<0; // a mirrored machine: its triangles are wound the other way
   for(let k=0;k<n;k++){const j=flip?k-k%3+(2-k%3):k;I[i+k]=a+(ix?ix[s0+j]:s0+j)}
   if(!items.has(it))items.set(it,[]);items.get(it).push([c,i,n]);src.add(o);a+=cnt;i+=n}
  geo.setAttribute('position',new T.BufferAttribute(P,3));geo.setAttribute('normal',new T.BufferAttribute(N,3));geo.setAttribute('uv',new T.BufferAttribute(U,2));
  geo.setIndex(new T.BufferAttribute(I,1));geo.computeBoundingSphere();
  c.castShadow=e.cast;c.receiveShadow=e.recv;c.renderOrder=e.ro;c.matrixAutoUpdate=false;c.name='merged';c.userData={src,body:e.body,lead:mrgLead};c.raycast=mrgHitRay;MERGE.chunks.push(c)}
 // take the originals out of the scene (they stay reachable: their .parent is kept) and watch them and the groups they're in
 const gone=new Set(),grp=new Map();
 for(const [it,parts] of items){const o=it.o;mrgArm(o,parts);gone.add(o);MERGE.n++;
  for(let k=o,p=o.parent;p&&p!==world&&!bodies.has(p);k=p,p=p.parent){const known=grp.get(p);if(known)known.add(k);else grp.set(p,new Set([k]))}}
 const parents=new Set([...gone].map(o=>o.parent));for(const p of parents)p.children=p.children.filter(o=>!gone.has(o));
 for(const [p,kids] of grp){mrgArm(p,null);p._mg.kids=[...kids]}
 for(const o of gone)o._mg.out=true;
 // groups that are empty now go too (nobody else holds them: every frame three.js would still work out where they are)
 const empty=p=>{if(!grp.has(p)||p._mg.out||p.children.length||held.has(p)||!p.isGroup)return;const q=p.parent;q.children.splice(q.children.indexOf(p),1);p._mg.out=true;empty(q)};
 for(const p of [...grp.keys()])empty(p);
 for(const c of MERGE.chunks){(c.userData.body||world).add(c);c.updateWorldMatrix(false,false)}}
