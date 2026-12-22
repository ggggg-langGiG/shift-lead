// scratch: opens the finished game, dumps the forest. node game.js dump | node game.js shot old|new
const {chromium}=require('playwright'),fs=require('fs'),H=process.env.HARNESS+'/',T=H+'three/';
const [mode,which]=process.argv.slice(2);
(async()=>{await require(H+'slot.js').take();
const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']});
const p=await b.newPage({viewport:{width:960,height:540}});p.on('console',m=>{if(/draw calls|rror/.test(m.text()))console.log(m.text().slice(0,300))});p.on('pageerror',e=>console.log('ERR',e.message));
await p.route(/cdnjs|jsdelivr/,r=>{const u=r.request().url();r.fulfill({path:u.includes('three.min.js')?T+'build/three.min.js':T+u.split('three@0.128.0/')[1],contentType:'application/javascript'})});
await p.route(/\/__land\//,r=>r.fulfill({path:__dirname+'/out/'+r.request().url().split('/__land/')[1].split('?')[0]}));
await p.route(/js\/scene\.js/,r=>{let s=fs.readFileSync(H+'../final/js/scene.js','utf8');
 const rep=(a,c)=>{if(!s.includes(a))throw'missing '+a;s=s.replace(a,()=>c)};
 rep("const add=(L,x,y,z,sx,sy,sz,c)=>L.push([x,y,z,sx,sy,sz,r()*6.28,c]);","const F_=window.__F={trees:[],bushes:[],mx,mz,alongX,SIDES,wb:WB&&{x0:WB.x0,x1:WB.x1,z0:WB.z0,z1:WB.z1},hall:{x0:H.x0,x1:H.x1,z0:H.z0,z1:H.z1}},TR=(k,h,L,c)=>F_.trees.push({k,h,t:L[L.length-1],c});const add=(L,x,y,z,sx,sy,sz,c)=>L.push([x,y,z,sx,sy,sz,r()*6.28,c]);");
 rep("const c=pick(PINE);","const c=pick(PINE);TR('pine',h,T_,c);");
 rep("const c=pick(SPRU);","const c=pick(SPRU);TR('spruce',h,T_,c);");
 rep("const n=2+(r()<.5?1:0);","const n=2+(r()<.5?1:0);TR(n===2?'leafy-a':'leafy-b',h,T_,c);");
 rep("'#e6e3da');shade","'#e6e3da');TR('birch',h,TB,c);shade");
 rep("h*.22,h*.75,h*.22,pick(PINE))","h*.22,h*.75,h*.22,pick(PINE));TR('sapling',h,T_,CN[CN.length-1][7])");
 rep("const m4=new T.Matrix4(),q=new T.Quaternion(),c=new T.Color(),v=new T.Vector3(),s=new T.Vector3(),Y","F_.bushes=BS;F_.road=(x,z,m)=>road(x,z,m);const m4=new T.Matrix4(),q=new T.Quaternion(),c=new T.Color(),v=new T.Vector3(),s=new T.Vector3(),Y");
 rep("m.rotation.y=Math.random()*3;scene.add(m)}","m.rotation.y=Math.random()*3;scene.add(m);(window.__H=window.__H||[]).push(m)}");
 rep("scene.add(cl)}","scene.add(cl);(window.__C=window.__C||[]).push(cl)}");
 rep("grass.position.y=-.08-YD;","grass.position.y=-.08-YD;window.__G=grass;");
 r.fulfill({body:s,contentType:'application/javascript'})});
await p.addInitScript(()=>{localStorage.clear();localStorage.setItem('shiftlead.settings',JSON.stringify({gfx:'low',gv:1}));localStorage.setItem('shiftlead.role','lead');
 let s=5;Math.random=()=>{s=(s*16807)%2147483647;return (s-1)/2147483646}; // same hills and clouds every time
 const Q=[];window.requestAnimationFrame=f=>{Q.push(f);return Q.length};window.__pump=(n=1)=>{for(let k=0;k<n;k++){const q=Q.splice(0);window.__t=(window.__t||performance.now())+16;for(const f of q)f(window.__t)}}});
await p.goto('http://localhost:8853/index.html');
const ev=s=>p.evaluate(s=>window.eval(s),s);
for(let i=0;i<200&&!await ev("typeof start==='function'&&typeof ren!=='undefined'&&document.readyState==='complete'");i++)await p.waitForTimeout(250);
await ev('window.__R=ren.render.bind(ren);ren.render=()=>{};audStart=()=>{};0');await p.waitForTimeout(1500);
await ev(`roleSet('lead');titleEnd();document.body.classList.remove('title','cinema');start();if(TUT.on)tutEnd();__pump(5)`);
if(mode==='dump'){const d=await ev(`(()=>{const F=__F,o=[];for(const RR of[191,219]){const a=[];for(let k=0;k<160;k++){const m=(k+.5)/160*Math.PI*2;a.push(F.road(F.mx+Math.cos(m)*RR,F.mz+Math.sin(m)*RR,4)?0:1)}o.push(a)}
 return JSON.stringify({F:{...F,road:0},ring:o,HILL:__H.map(m=>({p:m.position.toArray(),s:m.scale.toArray(),ry:m.rotation.y,c:OUT.mats.find(x=>x[0]===m.material)[1].getHexString()})),CLOUD:__C.map(g=>({p:g.position.toArray(),b:g.children.map(c=>[...c.position.toArray(),...c.scale.toArray()])})),front:HALL.front&&{x:HALL.front.x,z:HALL.front.z,n:HALL.front.n,t:HALL.front.t}})})()`);
 fs.writeFileSync(__dirname+'/dump.json',d);
 for(const t of['leafTex','barkTex','grassTex'])fs.writeFileSync(__dirname+'/tex/old-'+t+'.png',Buffer.from((await ev(t+'.image.toDataURL("image/png")')).split(',')[1],'base64'));
 fs.writeFileSync(__dirname+'/tex/old-ring.png',Buffer.from((await ev('FOR.m.ring.map.image.toDataURL("image/png")')).split(',')[1],'base64'));
}else{
 if(which==='new'){await p.evaluate(fs.readFileSync(__dirname+'/newforest.js','utf8'));console.log(await p.evaluate(()=>window.__newForest()))}
 const views=JSON.parse(fs.readFileSync(__dirname+'/views.json','utf8'));
 for(const [n,v] of Object.entries(views)){if(process.argv[4]&&!process.argv[4].split(',').includes(n))continue;
  const r=await ev(`(()=>{const v=${JSON.stringify(v)};const c=new T.PerspectiveCamera(v.fov||50,960/540,.1,900);c.position.set(...v.p);c.lookAt(...v.l);c.updateMatrixWorld();sky.position.copy(c.position);OUT.h=null;setDay(v.h||10);if(window.__lod)__lod(c);ren.setPixelRatio(1);ren.setSize(960,540,false);__R(scene,c);return JSON.stringify([ren.info.render.calls,ren.info.render.triangles,ren.domElement.toDataURL('image/png')])})()`);
  const [c,t,u]=JSON.parse(r);console.log(which,n,'draw calls',c,'triangles',t);fs.writeFileSync(__dirname+'/shot-'+which+'-'+n+'.png',Buffer.from(u.split(',')[1],'base64'))}}
await b.close()})().catch(e=>{console.log(e);process.exit(1)});
