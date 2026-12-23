// How the new woods go into the browser game (used for the test pictures): loads the two GLBs, hides the old cones and balls,
// draws every tree of layout.json at near / mid / far by its distance from the camera, skipping what's off screen.
window.__newForest=async()=>window.eval(`(async()=>{
 const base='/__land/',load=f=>new Promise((a,b)=>new T.GLTFLoader().load(base+f,g=>{const o={};g.scene.traverse(m=>{if(m.isMesh||m.isGroup)o[m.name]=m});a(o)},undefined,b));
 const G={...await load('trees.glb'),...await load('ground.glb')},L=await (await fetch(base+'layout.json')).json(),mats={};
 const mt=m=>mats[m.name]||(mats[m.name]=(()=>{if(m.map)m.map.anisotropy=ANISO;const o={map:m.map,alphaTest:m.alphaTest,side:m.side,vertexColors:m.vertexColors,normalMap:m.normalMap};if(m.name==='ForestFloor')Object.assign(o,{transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2});if(m.name==='SoftShadow'||m.name==='TreeLine')return m;return outM('#'+m.color.getHexString(),o)})());
 const parts=n=>{const o=G[n],r=[];if(!o)throw 'no '+n;o.traverse(m=>{if(m.isMesh)r.push([m.geometry,mt(m.material)])});return r};
 FOR.g.traverse(o=>{if(o.isInstancedMesh&&(o.material===FOR.m.leaf||o.material===FOR.m.bark))o.visible=false;if(o.material===FOR.m.ring)o.visible=false});
 __H.concat(__C).forEach(o=>o.visible=false);
 const grp=new T.Group();scene.add(grp);const put=(n,x,y,z,ry,sx,sy,sz,c)=>{for(const [g,m] of parts(n)){const k=c?outM(c,{vertexColors:true}):m,q=new T.Mesh(g,k);q.position.set(x,y,z);q.rotation.y=ry;q.scale.set(sx,sy,sz);grp.add(q)}};
 for(const h of L.hills)put(h[0]+'_near',h[1],h[2],h[3],h[4],h[5],h[6],h[7],h[8]);for(const c of L.clouds)put(c[0]+'_near',c[1],c[2],c[3],c[4],c[5],c[5],c[5]);
 for(const n of L.treeLine.pieces)put(n,...L.treeLine.position,0,1,1,1);
 __G.visible=false;put('grass-field',0,-1.28,0,0,1,1,1);put('forest-floor',...L.forestFloor.position,0,1,1,1);grp.children[grp.children.length-1].renderOrder=-2;
 const all=[];for(const t of L.trees)all.push([t[0],t[1],t[2],t[3],t[4],t[5]*t[9],t[5],t[5]*t[9],t[6],t[7],t[8]]);for(const t of L.bushes)all.push([t[0],t[1],t[2],t[3],t[4],t[5],t[6],t[7],t[8],t[8],t[9]]);
 for(const t of L.suggested)all.push([t[0],t[1],t[2],t[3],t[4],t[5],t[5],t[5],t[6],t[6],1]);
 let live=[];window.__lod=(cam,force)=>{for(const m of live){grp.remove(m);m.dispose()}live=[];cam.updateMatrixWorld();const fr=new T.Frustum().setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse.copy(cam.matrixWorld).invert())),sp=new T.Sphere(),B={},n={near:0,mid:0,far:0};
  for(const t of all){const small=/grass|rock/.test(t[0]),d=Math.hypot(t[1]-cam.position.x,t[3]-cam.position.z);if(small&&d>80)continue;sp.center.set(t[1],t[2]+6*t[6],t[3]);sp.radius=12*Math.max(t[5],1);if(!fr.intersectsSphere(sp))continue;
   const l=force||(small?(d<22?'near':'far'):d<28?'near':d<65?'mid':'far');n[l]++;(B[t[0]+'_'+l]=B[t[0]+'_'+l]||[]).push(t)}
  const m4=new T.Matrix4(),q=new T.Quaternion(),Y=new T.Vector3(0,1,0),c=new T.Color();
  for(const k in B)for(const [g,m] of parts(k)){const im=new T.InstancedMesh(g,m,B[k].length);B[k].forEach((t,i)=>{q.setFromAxisAngle(Y,t[4]);im.setMatrixAt(i,m4.compose(new T.Vector3(t[1],t[2],t[3]),q,new T.Vector3(t[5],t[6],t[7])));im.setColorAt(i,c.set(m===mats.Bark?t[9]:t[8]).multiplyScalar(t[10]))});grp.add(im);live.push(im)}
  console.log(JSON.stringify(n),live.length,'draw calls for trees')};return 'loaded '+Object.keys(G).length})()`);
