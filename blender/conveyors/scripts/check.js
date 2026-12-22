// loads the GLBs with three r128's own GLTFLoader (no browser): node check.js <folder of three r128>
const fs=require('fs'),T3=process.argv[2]+'/';global.THREE=require(T3+'build/three.js');global.self=global;global.window=global;
THREE.TextureLoader.prototype.load=function(u,f){const t=new THREE.Texture();setTimeout(()=>f&&f(t),0);return t};THREE.ImageBitmapLoader=undefined;global.URL.createObjectURL=()=>'x';global.navigator={userAgent:''};
eval(fs.readFileSync(T3+'examples/js/loaders/GLTFLoader.js','utf8'));
for(const f of fs.readdirSync(__dirname+'/out').filter(x=>x.endsWith('.glb'))){const b=fs.readFileSync(__dirname+'/out/'+f);
 new THREE.GLTFLoader().parse(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),'',g=>{let t=0,flip=0,bad=0,dc=0;const mats=new Set();g.scene.updateMatrixWorld(true);
  g.scene.traverse(o=>{if(!o.isMesh)return;dc++;mats.add(o.material.name);const G=o.geometry,N=G.attributes.normal,P=G.attributes.position,I=G.index;t+=I.count/3;const a=new THREE.Vector3(),q=a.clone(),c=a.clone(),n=a.clone();
   for(let k=0;k<I.count;k+=3){a.fromBufferAttribute(P,I.getX(k));q.fromBufferAttribute(P,I.getX(k+1)).sub(a);c.fromBufferAttribute(P,I.getX(k+2)).sub(a);q.cross(c);if(q.length()<1e-10){bad++;continue}n.set(0,0,0);for(let j=0;j<3;j++){c.fromBufferAttribute(N,I.getX(k+j));n.add(c)}if(n.dot(q)<=0)flip++}});
  console.log(f,(b.length/1024).toFixed(0)+'kB tris',t,'meshes',dc,'materials',[...mats].join(','),'insideOut',flip,'degenerate',bad)},e=>console.log(f,'ERR',e))}
