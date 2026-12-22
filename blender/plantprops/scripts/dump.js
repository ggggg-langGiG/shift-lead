// the game's own versions of the props, dumped as plain geometry for the side-by-side pictures
const fs=require('fs'),{open}=require(process.env.GAME_BOOT /* helper that opens the game page */);
(async()=>{const g=await open({gfx:'low',port:8853,norender:true,nomodels:true,wait:1500});
const r=await g.ev(`(()=>{const out={},imgs=[],im=new Map();
const tx=m=>{if(!m.map||!m.map.image||!m.map.image.toDataURL)return -1;const i=m.map.image;if(!im.has(i)){im.set(i,imgs.length);imgs.push(i.toDataURL('image/png'))}return im.get(i)};
const dump=root=>{root.updateMatrixWorld(true);const L=[];root.traverse(o=>{if(!o.isMesh||!o.geometry.attributes.position)return;const q=o.geometry.index?o.geometry.toNonIndexed():o.geometry.clone();q.applyMatrix4(o.matrixWorld);const m=[].concat(o.material)[0];if(m.visible===false)return;
 L.push({p:Array.from(q.attributes.position.array,x=>+x.toFixed(4)),uv:q.attributes.uv?Array.from(q.attributes.uv.array,x=>+x.toFixed(4)):null,c:m.color?m.color.toArray():[1,1,1],me:m.metalness||0,r:m.roughness===undefined?1:m.roughness,o:m.transparent?m.opacity:1,em:m.isMeshBasicMaterial?1:0,t:tx(m)})});return L};
const M=hdMats();for(const k in HD_MAKE){const p=new T.Group();HD_MAKE[k].f(p,M);out[k]=dump(p)}
{const p=new T.Group();wayfindSign(HALL.front,p);p.children[0].position.set(0,0,0);p.children[0].rotation.y=0;out.way=dump(p);out.wayInfo={HH,L:WAYSIGN.front.map(l=>l[0]),B:WAYSIGN.back.map(l=>l[0])}}
{let x=0;const p=new T.Group();for(const P_ of POSTERS){const c=document.createElement('canvas');c.width=512;c.height=Math.round(512*P_.h/P_.w);P_.draw(c.getContext('2d'),c.width,c.height);const o=new T.Mesh(new T.PlaneGeometry(P_.w,P_.h),new T.MeshStandardMaterial({map:new T.CanvasTexture(c)}));o.name=P_.k;o.position.x=x;p.add(o);x+=3.6}out.posters=dump(p)}
{const face=FRM.face.map.image;out.clockTex=face.toDataURL('image/png')}
return JSON.stringify({out,imgs})})()`);
fs.writeFileSync(__dirname+'/old.json',r);console.log(r.length,g.errs.slice(0,3));await g.b.close()})().catch(e=>{console.error(e);process.exit(1)});
