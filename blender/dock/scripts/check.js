// loads every GLB with three r128's own GLTFLoader (node check.js) and tests the racks against the trailer
const fs=require('fs'),T3=(process.env.THREE_DIR||'three')+'/';
global.THREE=require(T3+'build/three.js');global.self=global;global.window=global;eval(fs.readFileSync(T3+'examples/js/loaders/GLTFLoader.js','utf8'));
const out=[];let left=0;
for(const f of fs.readdirSync(__dirname+'/..').filter(f=>f.endsWith('.glb'))){left++;const b=fs.readFileSync(__dirname+'/../'+f);
 new THREE.GLTFLoader().parse(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),'',g=>{g.scene.updateMatrixWorld(true);const bx=new THREE.Box3().setFromObject(g.scene);let tris=0,dc=0,bad=0,flip=0;const mats=new Set(),objs=[];const T=[];
  g.scene.children[0].children.forEach(o=>{if(!/^LIVE/.test(o.name))objs.push(o.name)});
  g.scene.traverse(o=>{if(!o.isMesh)return;dc++;mats.add(o.material.name);const G=o.geometry,N=G.attributes.normal,P=G.attributes.position,I=G.index;tris+=I.count/3;
   const a=new THREE.Vector3(),q=new THREE.Vector3(),c=new THREE.Vector3(),n=new THREE.Vector3();
   for(let k=0;k<I.count;k+=3){a.fromBufferAttribute(P,I.getX(k));q.fromBufferAttribute(P,I.getX(k+1)).sub(a);c.fromBufferAttribute(P,I.getX(k+2)).sub(a);q.cross(c);if(q.length()<1e-9){bad++;continue}
    n.set(0,0,0);for(let j=0;j<3;j++){c.fromBufferAttribute(N,I.getX(k+j));n.add(c)}if(n.dot(q)<=0)flip++;
    if(f==='trailer.glb'){const t=new THREE.Box3();for(let j=0;j<3;j++)t.expandByPoint(c.fromBufferAttribute(P,I.getX(k+j)).applyMatrix4(o.matrixWorld));T.push([o.name,o.material.name,t])}}});
  const sz=bx.getSize(new THREE.Vector3()),r=v=>[v.x,v.y,v.z].map(x=>+x.toFixed(3));
  out.push({f,min:r(bx.min),size:r(sz),tris,dc,mats:[...mats],objs,bad,flip,kB:Math.round(b.length/1024)});
  if(T.length){let h=0,gap=9;for(let k=0;k<23;k++){const x=k===22?0:k%2?.75:-.75,z=.8+1.2*(k>>1);const R=new THREE.Box3(new THREE.Vector3(x-.73,.001,z-.55),new THREE.Vector3(x+.73,1.92,z+.55));
    // the way in too: the same box swept back out of the door
    const W=new THREE.Box3(new THREE.Vector3(x-.73,.001,-.5),new THREE.Vector3(x+.73,1.92+.15,z+.55));
    for(const [n,m,t] of T)if(t.intersectsBox(W)){h++;if(h<8)console.log('HIT',k,n,m,r(t.min),r(t.max))}}console.log('rack hits',h)}
  if(!--left){out.forEach(o=>console.log(JSON.stringify(o)));fs.writeFileSync(__dirname+'/../../check.json',JSON.stringify(out))}},e=>console.log('ERR',f,e))}
