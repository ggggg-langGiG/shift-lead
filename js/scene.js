// Shift Lead 3/7: three.js renderer, lights, the outdoors (sky, day cycle, trees, hills), the hall (walls, windows,
// bay doors, forklift lane), buildWorld(), rack conveyor, forklifts, bottle meshes. The look (materials, bloom, chain
// conveyors, fences...) is in parts.js and the machine models in machines.js; both load right after this file.
// ---------- three setup ----------
const stage=$('stage'),cv=$('cv');
const ren=new T.WebGLRenderer({canvas:cv,antialias:true,powerPreference:'high-performance'}); // ask for the graphics card, not the built-in Intel one
// which GPU Chrome draws on (Dec 20 2026, permanent FPS boost): GPU = the renderer string, GPU_N = a short name for the
// F readout, GPU_SOFT = no graphics card at all (software drawing), GPU_IGP = built-in / weak graphics (Auto starts at Medium)
const GPU=(()=>{try{const g=ren.getContext(),x=g.getExtension('WEBGL_debug_renderer_info');return x?String(g.getParameter(x.UNMASKED_RENDERER_WEBGL)):''}catch(e){return ''}})();
const GPU_N=(()=>{const m=GPU.match(/ANGLE \(([^,]*),\s*([^,]*)/);return (m?m[2]:GPU).replace(/\(0x[0-9a-f]+\)|\((R|TM)\)/ig,'').replace(/Direct3D.*|vs_\d.*|OpenGL.*/i,'').replace(/\s+/g,' ').trim()||'Unknown GPU'})();
const GPU_SOFT=/swiftshader|llvmpipe|softpipe|software|basic render/i.test(GPU);
const GPU_IGP=GPU_SOFT||(/intel|uhd|iris/i.test(GPU)&&!/nvidia|geforce|radeon|\barc\b/i.test(GPU));
ren.setPixelRatio(Math.min(2,devicePixelRatio));
ren.shadowMap.enabled=true;ren.shadowMap.type=T.PCFSoftShadowMap;
ren.outputEncoding=T.sRGBEncoding;
const scene=new T.Scene();
// sky colour and fog follow the shift clock (setDay below): sunrise at clock-in, sunset by the end of the shift
scene.background=new T.Color('#9cc8ee');scene.fog=new T.Fog('#9cc8ee',95,520); // starts past the far end of the hall (no haze inside, Justin); outdoors it softens the far woods and hills
const cam=new T.PerspectiveCamera(55,1,.1,700);
const hemi=new T.HemisphereLight('#dfe8ff','#2e2922',.48); // soft fill: kept low so the overhead light gives real contrastscene.add(hemi);
// the hall's overhead light (the one shadow-casting light). Steady all shift.
const sun=new T.DirectionalLight('#ffdba2',.5); // a little more yellow (Justin, Dec 19 2026: warmer factory lights; was #fff4e0); turned down three times Dec 20 2026 (1.1 → .8 → .6 → .5)
sun.position.set(14,30,10);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);
Object.assign(sun.shadow.camera,{left:-40,right:40,top:30,bottom:-30,near:1,far:90});
scene.add(sun);
// The canvas is resized from the render loop (render.js), right before a frame is drawn. It used to be resized by a
// ResizeObserver, which runs AFTER the frame is drawn: resizing clears the canvas, so the page showed an empty
// (black) frame for a moment. That was the flicker bug.
let fitW=0,fitH=0;
function fit(){const w=stage.clientWidth,h=stage.clientHeight;if(!w||!h||(w===fitW&&h===fitH))return;fitW=w;fitH=h;stage.style.setProperty('--hs',Math.min(w/1920,h/880).toFixed(4));ren.setSize(w,h,false);fxSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix()} // fxSize: the bloom buffers (parts.js)

function canvasTex(w,h,draw){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new T.CanvasTexture(c);t.encoding=T.sRGBEncoding;t.anisotropy=4;return t}
const mat=(c,o={})=>new T.MeshStandardMaterial(Object.assign({color:c,roughness:.7,metalness:.15},o));
const clamp01=v=>Math.max(0,Math.min(1,v));
// soft round glow for warning lights
const glowTex=canvasTex(64,64,(g)=>{const r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.35,'rgba(255,255,255,.45)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64)});
function glowSprite(c,s){const sp=new T.Sprite(new T.SpriteMaterial({map:glowTex,color:c,transparent:true,blending:T.AdditiveBlending,depthWrite:false,toneMapped:false}));sp.scale.set(s,s,1);sp.visible=false;return sp}

// ---------- outdoors (built once): sky dome, sun, moon, stars, grass, yard, trees, hills, clouds ----------
// Outdoor materials are listed in OUT.mats with their daytime colour; setDay() tints them for dawn, dusk and night.
// Outdoor quality pass (Justin, Dec 18 2026: it looked grainy): ground and tree textures with full mipmaps and the
// GPU's best anisotropic filtering (sharp at a slant, no shimmer), a soft sky fill on every outdoor material (shaded
// sides were nearly black, which read as noise), soft contact shadows under the trees, a round forest edge with a far
// tree line, and distance haze. All cheap: instanced, a handful of draw calls.
const OUT={mats:[],h:null,fill:[]};
// SKYFILL: soft light from the whole sky, outdoors only (the hall was tuned with no fill light, so it isn't a scene
// light): added to each outdoor material's indirect light, so it's shaded by its own texture and colour (setDay sets it)
const SKYFILL={value:new T.Color(1,1,1)};
// per-pixel lit (Phong, no shine): the old Lambert lit per corner, so big faces and the low-poly trees came out blotchy
const outM=(c,o)=>{const m=new T.MeshPhongMaterial(Object.assign({color:c,specular:0x000000,shininess:2},o||{}));OUT.mats.push([m,new T.Color(c)]);
 m.onBeforeCompile=s=>{s.uniforms.skyFill=SKYFILL;s.fragmentShader='uniform vec3 skyFill;\n'+s.fragmentShader.replace('#include <lights_fragment_end>','#include <lights_fragment_end>\n\treflectedLight.indirectDiffuse += skyFill * BRDF_Diffuse_Lambert( material.diffuseColor );')};
 return m};const ANISO=Math.min(16,ren.capabilities.getMaxAnisotropy()||1);
// a tiling canvas texture: draw() may paint past the edges, everything is wrapped round so the tile repeats seamlessly
function tileTex(n,draw,rep){const c=document.createElement('canvas');c.width=c.height=n;const g=c.getContext('2d');
 const wrap=(x,y,r,f)=>{for(const dx of[-n,0,n])for(const dy of[-n,0,n])if(x+dx>-r&&x+dx<n+r&&y+dy>-r&&y+dy<n+r)f(x+dx,y+dy)};
 draw(g,n,wrap);const t=new T.CanvasTexture(c);t.encoding=T.sRGBEncoding;t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=ANISO;if(rep)t.repeat.set(rep[0],rep[1]);return t}
let _sd=7;const srnd=()=>{_sd=(_sd*16807)%2147483647;return (_sd-1)/2147483646}; // seeded: the same textures every load
// Outdoor batch 2 (Justin: still grainy): bigger tiles (1024 px), and every fleck, blade and pebble low in contrast, so
// the mipmaps average to a smooth colour far off instead of salt-and-pepper speckle up close.
// grass: soft patches, then many thin, faint blades in nearby greens
const grassTex=tileTex(1024,(g,n,wrap)=>{g.fillStyle='#8fae6a';g.fillRect(0,0,n,n);
 for(let i=0;i<110;i++){const x=srnd()*n,y=srnd()*n,r=50+srnd()*170,dk=srnd()<.5;wrap(x,y,r,(px,py)=>{const gr=g.createRadialGradient(px,py,0,px,py,r);gr.addColorStop(0,dk?'rgba(74,100,50,.18)':'rgba(186,198,122,.13)');gr.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=gr;g.fillRect(px-r,py-r,r*2,r*2)})}
 g.lineCap='round';
 for(let i=0;i<26000;i++){const x=srnd()*n,y=srnd()*n,l=6+srnd()*12,a=-Math.PI/2+(srnd()-.5)*1.1,v=srnd();
  g.strokeStyle=v<.45?'rgba(100,134,68,.22)':v<.85?'rgba(146,178,98,.2)':'rgba(190,200,128,.18)';g.lineWidth=1+srnd()*1.4;
  wrap(x,y,l,(px,py)=>{g.beginPath();g.moveTo(px,py);g.lineTo(px+Math.cos(a)*l,py+Math.sin(a)*l);g.stroke()})}},[300,300]);
// asphalt: soft darker / lighter patches, a fine low-contrast aggregate and a sealed crack or two
const paveTex=tileTex(1024,(g,n,wrap)=>{g.fillStyle='#cfcfcd';g.fillRect(0,0,n,n);
 for(let i=0;i<70;i++){const x=srnd()*n,y=srnd()*n,r=60+srnd()*200;wrap(x,y,r,(px,py)=>{const gr=g.createRadialGradient(px,py,0,px,py,r);gr.addColorStop(0,srnd()<.6?'rgba(60,62,66,.1)':'rgba(255,255,255,.08)');gr.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=gr;g.fillRect(px-r,py-r,r*2,r*2)})}
 for(let i=0;i<30000;i++){const c=srnd()<.5?165+srnd()*25|0:212+srnd()*20|0;g.fillStyle=`rgba(${c},${c},${c},.14)`;const x=srnd()*n,y=srnd()*n,s=1.5+srnd()*2;g.fillRect(x,y,s,s)}
 g.strokeStyle='rgba(40,40,42,.28)';g.lineWidth=3;g.lineCap='round';
 for(let i=0;i<3;i++){let x=srnd()*n,y=srnd()*n,a=srnd()*6.28;const pts=[[x,y]];for(let k=0;k<16;k++){a+=(srnd()-.5)*.8;x+=Math.cos(a)*24;y+=Math.sin(a)*24;pts.push([x,y])}
  for(const dx of[-n,0,n])for(const dy of[-n,0,n]){g.beginPath();pts.forEach((p,k)=>g[k?'lineTo':'moveTo'](p[0]+dx,p[1]+dy));g.stroke()}}});
// foliage (grey: each tree's own colour comes from its instance colour): soft clumps of leaves, lit on top, shaded under
const leafTex=tileTex(512,(g,n,wrap)=>{g.fillStyle='#c4c4c4';g.fillRect(0,0,n,n);
 for(let i=0;i<900;i++){const x=srnd()*n,y=srnd()*n,r=8+srnd()*16;wrap(x,y,r,(px,py)=>{const gr=g.createRadialGradient(px,py-r*.35,0,px,py,r);gr.addColorStop(0,'rgba(255,255,255,.16)');gr.addColorStop(.7,'rgba(150,150,150,.06)');gr.addColorStop(1,'rgba(90,90,90,.12)');g.fillStyle=gr;g.beginPath();g.arc(px,py,r,0,7);g.fill()})}
 for(let i=0;i<3500;i++){const x=srnd()*n,y=srnd()*n,r=2.5+srnd()*4,v=srnd(),a=srnd()*3;wrap(x,y,r,(px,py)=>{g.fillStyle=v<.5?'rgba(110,110,110,.12)':'rgba(255,255,255,.1)';g.beginPath();g.ellipse(px,py,r,r*.55,a,0,7);g.fill()})}},[4,4]);
const barkTex=tileTex(256,(g,n)=>{g.fillStyle='#bdbdbd';g.fillRect(0,0,n,n);
 for(let i=0;i<140;i++){const x=srnd()*n,w=1.5+srnd()*5;g.fillStyle=srnd()<.6?'rgba(70,70,70,.28)':'rgba(255,255,255,.16)';g.fillRect(x,0,w,n);g.fillRect(x-n,0,w,n)}},[2,1]);// soft round shadow under a tree (an alpha map: dark middle fading out)
const blobTex=(()=>{const t=canvasTex(64,64,g=>{const r=g.createRadialGradient(32,32,0,32,32,31);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.55,'rgba(255,255,255,.55)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64)});t.encoding=T.LinearEncoding;return t})();
// low rolling noise (vertex colours on the big grass plane: no two stretches of field look alike, no visible tiling)
const lowNoise=(x,z)=>.5*Math.sin(x*.013+1.3)*Math.sin(z*.011+.7)+.3*Math.sin(x*.031+z*.027+2.1)+.2*Math.sin(x*.071-z*.063+.4);
const sky=new T.Group();scene.add(sky); // centred on the camera every frame (render.js)
const DOME=520,domeG=new T.SphereGeometry(DOME,32,16);
domeG.setAttribute('color',new T.BufferAttribute(new Float32Array(domeG.attributes.position.count*3),3));
const dome=new T.Mesh(domeG,new T.MeshBasicMaterial({vertexColors:true,side:T.BackSide,fog:false,depthWrite:false}));dome.renderOrder=-2;sky.add(dome);
const sunDisc=new T.Mesh(new T.SphereGeometry(15,20,14),new T.MeshBasicMaterial({color:'#fff3c4',fog:false}));sky.add(sunDisc);
const moon=new T.Mesh(new T.SphereGeometry(8,16,12),new T.MeshBasicMaterial({color:'#dfe6f5',fog:false}));sky.add(moon);
const stars=(()=>{const n=500,p=new Float32Array(n*3);
 for(let k=0;k<n;k++){const a=Math.random()*Math.PI*2,y=.1+Math.random()*.9,r=Math.sqrt(1-y*y);p[k*3]=Math.cos(a)*r*480;p[k*3+1]=y*480;p[k*3+2]=Math.sin(a)*r*480}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(p,3));
 return new T.Points(g,new T.PointsMaterial({color:'#ffffff',size:2,sizeAttenuation:false,transparent:true,opacity:0,fog:false,depthWrite:false}))})();
sky.add(stars);
// YD: the ground outside sits YD below the hall floor (Justin, Dec 2026 batch 2: truck docks). The hall floor is at dock
// height, so a trailer backed up to a bay door has its deck level with the floor and a forklift drives straight in.
const YD=1.2,HH=13; // HH: wall / roof height (raised from 10 m for the high-bay look in Justin's overhead photo)
{
 // the field: grass texture (a 6 m tile), and slow light/dark rolling patches in vertex colours
 const gg=new T.PlaneGeometry(1800,1800,90,90),gp=gg.attributes.position,gc=new Float32Array(gp.count*3);
 for(let k=0;k<gp.count;k++){const n=lowNoise(gp.getX(k),gp.getY(k)),v=.86+.14*n;gc[k*3]=v*(1+.05*n);gc[k*3+1]=v;gc[k*3+2]=v*(1-.06*n)}
 gg.setAttribute('color',new T.BufferAttribute(gc,3));
 const grass=new T.Mesh(gg,outM('#b0d4a2',{map:grassTex,vertexColors:true}));grass.rotation.x=-Math.PI/2;grass.position.y=-.08-YD;scene.add(grass);
 // (the paved yard, the truck road and the forest round the plant depend on where the dock wall is: buildForest)
 // hills on the horizon
 const hg=new T.SphereGeometry(1,48,16,0,Math.PI*2,0,Math.PI/2),hc=['#4f7a3a','#5b8443','#46703a','#6a8a4a','#557d45'];
 for(let k=0;k<16;k++){const a=k/16*Math.PI*2+Math.random()*.3,d=240+Math.random()*130,r=70+Math.random()*80;
  const m=new T.Mesh(hg,outM(rnd(hc)));m.scale.set(r,20+Math.random()*40,r*(.6+Math.random()*.5));m.position.set(Math.cos(a)*d,-1-YD,Math.sin(a)*d);m.rotation.y=Math.random()*3;scene.add(m)}
 // clouds
 const cg=new T.IcosahedronGeometry(1,1),cm=outM('#ffffff',{fog:false});
 for(let k=0;k<12;k++){const a=Math.random()*6.28,d=170+Math.random()*170,cl=new T.Group();cl.position.set(Math.cos(a)*d,95+Math.random()*50,Math.sin(a)*d);
  for(let j=0;j<5;j++){const p=new T.Mesh(cg,cm);p.position.set((j-2)*11+Math.random()*6,Math.random()*4,Math.random()*8);p.scale.set(12+Math.random()*10,5+Math.random()*4,9+Math.random()*7);cl.add(p)}
  scene.add(cl)}
}
// ---------- day cycle ----------
// h = clock hour. Night shift (Dec 20 2026): 18 = 6 PM clock-in, 30 = 6 AM end of shift (h past 24 is wrapped). The sun
// rises at 6 AM and sets at 5:45 PM, so the shift starts at dusk, runs through the night and ends at first light.
const SKYC={topN:new T.Color('#03050d'),topD:new T.Color('#2b66c6'),horN:new T.Color('#0b1228'),horD:new T.Color('#abd0f0'),horW:new T.Color('#ff9a5a'),
 gnd:new T.Color('#2a3326'),tintN:new T.Color(.08,.09,.17),tintW:new T.Color(1,.7,.5),white:new T.Color(1,1,1),hemiN:new T.Color('#8796c4'),hemiD:new T.Color('#dfe8ff'),
 sunLo:new T.Color('#ffa04d'),sunHi:new T.Color('#fff6d8')};
const sunEl=h=>h>=6&&h<=17.75?1.05*Math.sin(Math.PI*(h-6)/11.75):-Math.min(1,(h<6?6-h:h-17.75)*.5);
const _top=new T.Color(),_hor=new T.Color(),_tint=new T.Color(),_c=new T.Color(),_v=new T.Vector3();
function setDay(h){
 if(OUT.h!==null&&Math.abs(h-OUT.h)<.01)return;OUT.h=h;
 const hc=h;h=((h%24)+24)%24; // hc: continuous clock (moon path); h: hour of the day
 const e=sunEl(h),day=clamp01((e+.15)/.45),warm=Math.pow(clamp01(1-Math.abs(e)/.42),1.5)*clamp01((e+.22)/.22);
 _top.copy(SKYC.topN).lerp(SKYC.topD,day);
 _hor.copy(SKYC.horN).lerp(SKYC.horD,day).lerp(SKYC.horW,warm*.7);
 const col=domeG.attributes.color,p=domeG.attributes.position;
 for(let k=0;k<p.count;k++){const y=p.getY(k)/DOME;
  if(y>=0)_c.copy(_hor).lerp(_top,Math.pow(y,.55));else _c.copy(_hor).lerp(SKYC.gnd,Math.min(1,-y*4)).multiplyScalar(.3+.7*day);
  col.setXYZ(k,_c.r,_c.g,_c.b)}
 col.needsUpdate=true;
 scene.background.copy(_hor);scene.fog.color.copy(_hor);
 _tint.copy(SKYC.tintN).lerp(SKYC.white,day).lerp(SKYC.tintW,warm*.55);
 for(const [m,c] of OUT.mats)m.color.copy(c).multiply(_tint);
 SKYFILL.value.copy(SKYC.hemiN).lerp(SKYC.hemiD,day).multiplyScalar(Math.PI*(.2+.14*day)); // sky fill: bluish at night, brighter by day (x PI: three's legacy light scale)
 // the sun comes up in the east at clock-in and goes down in the west by the end of the shift
 const az=Math.PI*(h-6)/11.75,el=Math.max(-.3,e);
 _v.set(Math.cos(az)*Math.cos(el),Math.sin(el),-.4*Math.cos(el)).normalize().multiplyScalar(430);sunDisc.position.copy(_v);
 sunDisc.material.color.copy(SKYC.sunLo).lerp(SKYC.sunHi,clamp01(e/.4));sunDisc.visible=e>-.06;
 _v.set(.8,.25+clamp01((hc-17.5)*.1)*.5,.45).normalize().multiplyScalar(440);moon.position.copy(_v);moon.visible=day<.55;
 stars.material.opacity=clamp01(1-day*1.6)*.95;stars.visible=stars.material.opacity>.01;
 hemi.color.copy(SKYC.hemiN).lerp(SKYC.hemiD,day);hemi.userData.base=.36+.12*day;
 if(typeof lotLights==='function')lotLights(day); // the parking lot's lamps come on in the dark (intro.js)
}

// ---------- the forest round the plant (Justin, Dec 18 2026) ----------
// The plant sits in a clearing in the middle of dense woods: a paved apron round the building, a strip of grass, then
// trees on every side, packed close at the edge and running out to the hills. Pines, tall narrow spruces, round
// leafy trees (a few turning yellow), white birches, saplings and a bush line along the edge, all sizes. The truck
// road out from the open bay doors stays clear (paved, no trees) so the trucks drive straight out. Built from the hall
// (buildHall calls it), rebuilt only when the hall or its doors move. Lives in `scene`, not `world`, so a layout
// rebuild doesn't dispose it; its materials are made once (they're in OUT.mats, tinted by setDay).
const FOR={key:'',g:null,m:null};
const FOR_CELL=70,FOR_FAR=110; // forest patch size (m) for off-screen culling; trees farther than FOR_FAR m from the plant's middle use the lighter cones / trunks
function forestMats(){if(FOR.m)return FOR.m;OUT.h=null; // new outdoor materials: make setDay tint them on its next call
 // the paved layers overlap (apron, truck court, lanes, painted lines): each sits a little higher AND is pulled toward
 // the camera with a polygon offset, so far off they never fight for the same pixels (that was flicker / grain)
 const po=k=>({polygonOffset:true,polygonOffsetFactor:-k,polygonOffsetUnits:-2*k});
 const shadow=new T.MeshBasicMaterial({color:'#000000',alphaMap:blobTex,transparent:true,opacity:.42,depthWrite:false,...po(2)});
 const ring=new T.MeshBasicMaterial({color:'#ffffff',map:treeLineTex(),alphaTest:.5,side:T.DoubleSide}); // alpha-tested (not blended): two rings now, and blended ones drew over each other
 OUT.mats.push([ring,new T.Color('#ffffff')]); // tinted by setDay like the trees (this used to sit inside the comment above, so the rings never darkened at night); white = the texture's own colours by day, as before
 return FOR.m={leaf:outM('#ffffff',{map:leafTex}),bark:outM('#ffffff',{map:barkTex}),pave:outM('#767b82',{map:paveTex}),paveC:outM('#767b82',{map:paveTex,...po(1)}),
  paveL:outM('#72777e',{map:paveTex,...po(2)}),line:outM('#c9b24a',po(4)),shadow,ring,
  cyl:new T.CylinderGeometry(.7,1,1,8),cone:new T.ConeGeometry(1,1,14),cylF:new T.CylinderGeometry(.7,1,1,6,1,true),coneF:new T.ConeGeometry(1,1,8) /* (…F: far patches, buildForest) */,blob:new T.IcosahedronGeometry(1,1),bush:new T.IcosahedronGeometry(1,1),flat:new T.PlaneGeometry(2,2).rotateX(-Math.PI/2)}}
// the far tree line: a band of treetop silhouettes (pines and round crowns), drawn on a ring just past the last trees so
// the woods read as solid all the way out instead of thinning to specks
function treeLineTex(){const W=1024,H=256,c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');let s=11;const r=()=>{s=(s*16807)%2147483647;return (s-1)/2147483646};
 const cols=['#2f4d31','#36583a','#2a4430','#3d6040','#31503a'];g.fillStyle='#2c4630';g.fillRect(0,H*.62,W,H*.38);
 for(let pass=0;pass<2;pass++)for(let x=-40;x<W+40;x+=pass?14:22){const h=(pass?.55:.75)+r()*.25,top=H*(1-h),cx=x+r()*10;g.fillStyle=cols[(r()*cols.length)|0];
  if(r()<.55){const w=18+r()*16;for(const dx of[0,W,-W]){g.beginPath();g.moveTo(cx+dx,top);g.lineTo(cx+dx+w,H);g.lineTo(cx+dx-w,H);g.fill()}} // a pine
  else{const rr=16+r()*14;for(const dx of[0,W,-W]){g.beginPath();g.arc(cx+dx,top+rr,rr,0,7);g.fill();g.fillRect(cx+dx-rr,top+rr,rr*2,H)}}} // a round crown
 const t=new T.CanvasTexture(c);t.encoding=T.sRGBEncoding;t.wrapS=T.RepeatWrapping;t.anisotropy=ANISO;return t}
function buildForest(open,alongX,sg,wl,far){ // far: {open: door positions, wl: wall line} of the warehouse's far dock wall (faces the other way), or null
 const H=HALL,fr=H.front,WB=WH&&WH.box,key=[H.x0,H.x1,H.z0,H.z1,alongX,sg,wl,fr?fr.x:0,fr?fr.z:0,...(WB?[WB.x0,WB.x1,WB.z0,WB.z1]:[]),...open,...(far?['f',far.wl,...far.open]:[])].map(v=>typeof v==='number'?v.toFixed(1):v).join();
 if(key===FOR.key)return;FOR.key=key;
 if(FOR.g){scene.remove(FOR.g);FOR.g.traverse(o=>{if(o.isInstancedMesh&&o.dispose)o.dispose();if(o.isMesh&&o.geometry&&!Object.values(FOR.m).includes(o.geometry))o.geometry.dispose()})} // (the patches' geometries are their own clones: disposed too)
 const Mt=forestMats(),g=FOR.g=new T.Group();g.position.y=-YD;scene.add(g);
 let sd=91;const r=()=>{sd=(sd*16807)%2147483647;return (sd-1)/2147483646},pick=a=>a[Math.floor(r()*a.length)],rr=(a,b)=>a+r()*(b-a);
 const mx=(H.x0+H.x1)/2,mz=(H.z0+H.z1)/2,APR=6,CLR=11,OUTR=185;
 // the trucks' ground: a paved court in front of the dock wall (deep enough for a docked 18-wheeler), then one lane per
 // open door straight out through the woods (the trucks pull straight out and back straight in)
 // (warehouse batch: one court per group of doors, so the returns door and the warehouse's three docks get their own)
 // (warehouse made bigger, Dec 20 2026: its far dock wall has doors too, facing the other way: same court and lanes there)
 const CRT=30,LW=5.5,SIDES=[{open,wl,sg}].concat(far&&far.open.length?[{open:far.open,wl:far.wl,sg:-sg}]:[]);
 for(const S of SIDES){const courts=S.courts=[];S.open.slice().sort((p,q)=>p-q).forEach(o=>{const c=courts[courts.length-1];if(c&&o-7-c[1]<2)c[1]=o+7;else courts.push([o-7,o+7])})}
 const road=(x,z,m)=>SIDES.some(S=>{const u=alongX?x:z,v=S.sg*((alongX?z:x)-S.wl);if(v<-1)return false;return v<CRT+m&&S.courts.some(([u0,u1])=>u>u0-m&&u<u1+m)||S.open.some(o=>Math.abs(u-o)<LW+m)});
 // the parking lot in front of the front entrance (intro.js PAVE_A / PAVE_B1, the paved rectangle): no trees on it
 const lotIn=(x,z,m)=>{if(!fr)return false;const dx=x-fr.x,dz=z-fr.z,a=dx*fr.t[0]+dz*fr.t[1],b=dx*fr.n[0]+dz*fr.n[1];return Math.abs(a)<PAVE_A+m&&b<1&&b>PAVE_B1-m};
 const outB=(b,x,z)=>Math.hypot(Math.max(b.x0-x,x-b.x1,0),Math.max(b.z0-z,z-b.z1,0)),outside=(x,z)=>Math.min(outB(H,x,z),WB?outB(WB,x,z):1e9); // (the warehouse too)
 // paved apron round the building, the truck court and the lanes out past the trees (a dashed yellow line down each)
 // (asphalt texture in world units, a 7 m tile, so every patch of paving lines up and keeps the same grain size)
 const wuv=p=>{const a=p.geometry.attributes.position,uvA=p.geometry.attributes.uv;for(let k=0;k<a.count;k++)uvA.setXY(k,(p.position.x+a.getX(k))/7,(-p.position.z+a.getY(k))/7);uvA.needsUpdate=true};
 {const pw=H.x1-H.x0+APR*2,pd=H.z1-H.z0+APR*2,ap=new T.Mesh(new T.PlaneGeometry(pw,pd),Mt.pave);ap.rotation.x=-Math.PI/2;ap.position.set(mx,-.05,mz);wuv(ap);g.add(ap);
  const pave=(ua,ub,va,vb,y,m,S)=>{const uc=(ua+ub)/2,vc=S.wl+S.sg*(va+vb)/2,wu=ub-ua,wv=vb-va,p=new T.Mesh(new T.PlaneGeometry(alongX?wu:wv,alongX?wv:wu),m);
   p.rotation.x=-Math.PI/2;p.position.set(alongX?uc:vc,y,alongX?vc:uc);wuv(p);g.add(p)};
  // the warehouse's apron: the part of its box + APR that the factory's apron doesn't already cover (no overlap: no flicker)
  if(WB){const A={x0:H.x0-APR,x1:H.x1+APR,z0:H.z0-APR,z1:H.z1+APR},B={x0:WB.x0-APR,x1:WB.x1+APR,z0:WB.z0-APR,z1:WB.z1+APR},pcs=[];
   if(B.x0<A.x0)pcs.push([B.x0,Math.min(A.x0,B.x1),B.z0,B.z1]);if(B.x1>A.x1)pcs.push([Math.max(A.x1,B.x0),B.x1,B.z0,B.z1]);
   const mx0=Math.max(A.x0,B.x0),mx1=Math.min(A.x1,B.x1);if(mx1>mx0){if(B.z0<A.z0)pcs.push([mx0,mx1,B.z0,Math.min(A.z0,B.z1)]);if(B.z1>A.z1)pcs.push([mx0,mx1,Math.max(A.z1,B.z0),B.z1])}
   for(const [a0,a1,b0,b1] of pcs){if(a1-a0<.01||b1-b0<.01)continue;const p=new T.Mesh(new T.PlaneGeometry(a1-a0,b1-b0),Mt.pave);p.rotation.x=-Math.PI/2;p.position.set((a0+a1)/2,-.05,(b0+b1)/2);wuv(p);g.add(p)}}
  const L=OUTR+40;for(const S of SIDES)for(const [u0,u1] of S.courts)pave(u0,u1,0,CRT,-.04,Mt.paveC,S);
  // the dashes are one mesh (one draw call; they used to be ~60 separate ones), same spots and sizes as before
  const dp=[],dn=[],du=[],di=[];
  for(const S of SIDES)for(const o of S.open){pave(o-LW+1,o+LW-1,CRT-1,L,-.03,Mt.paveL,S);const wl=S.wl,sg=S.sg;
   for(let v=CRT+4;v<L;v+=7){const pg=new T.PlaneGeometry(alongX?.22:3,alongX?3:.22).rotateX(-Math.PI/2).translate(alongX?o:wl+sg*v,-.015,alongX?wl+sg*v:o),b=dp.length/3;
    dp.push(...pg.attributes.position.array);dn.push(...pg.attributes.normal.array);du.push(...pg.attributes.uv.array);for(const k of pg.index.array)di.push(b+k);pg.dispose()}}
  if(dp.length){const dg=new T.BufferGeometry();dg.setAttribute('position',new T.Float32BufferAttribute(dp,3));dg.setAttribute('normal',new T.Float32BufferAttribute(dn,3));
   dg.setAttribute('uv',new T.Float32BufferAttribute(du,2));dg.setIndex(di);g.add(new T.Mesh(dg,Mt.line))}}
 // lay the trees out on a jittered grid; spots in the clearing or on the road are skipped; far out the woods thin a bit
 const T_=[],TB=[],CN=[],BL=[],BS=[],SH=[]; // trunk, birch trunk, cones, blobs, bushes, ground shadows: [x,y,z,sx,sy,sz,ry,colour]
 const add=(L,x,y,z,sx,sy,sz,c)=>L.push([x,y,z,sx,sy,sz,r()*6.28,c]);
 const shade=(x,z,rad)=>add(SH,x+.25*rad,-.045,z+.15*rad,rad*1.25,1,rad*1.25,'#000'); // a soft dark patch under each crown
 const PINE=['#2d5a30','#28512c','#356638','#2f5f3a','#24492a'],SPRU=['#1f4227','#22482c','#1b3b24'],LEAF=['#4f8a3a','#5c9440','#477d35','#3f7232','#6b9a3c'],
  FALL=['#b8a23a','#c98a2e','#9aa23a'],BIRCH=['#8fb04a','#7fa646','#a3b852'],BARK=['#5a4330','#4d3a2b','#634a35'],BUSH=['#3e6e30','#4a7b36','#355f2c'];
 const S=4.3;
 for(let x=mx-OUTR;x<=mx+OUTR;x+=S)for(let z=mz-OUTR;z<=mz+OUTR;z+=S){
  const px=x+rr(-1.6,1.6),pz=z+rr(-1.6,1.6),d=outside(px,pz),edge=CLR+rr(-1.5,2.5);
  if(d<edge||road(px,pz,3)||lotIn(px,pz,3))continue;if(d>95&&r()<.3)continue;if(Math.hypot(px-mx,pz-mz)>OUTR)continue; // a round forest (the tree line ring sits at its edge)
  // a bush line along the edge of the clearing
  if(d<edge+7&&r()<.6){const s=rr(.8,1.8);add(BS,px+rr(-2,2),s*.45,pz+rr(-2,2),s*rr(1,1.4),s,s*rr(1,1.4),pick(BUSH))}
  const t=r(),big=d<edge+4?rr(.55,1):rr(.7,1.25);
  if(t<.4){ // pine: a trunk and three stacked cones
   const h=rr(10,18)*big;add(T_,px,h*.2,pz,h*.022,h*.4,h*.022,pick(BARK));const c=pick(PINE);shade(px,pz,h*.23);
   for(let k=0;k<3;k++){const b=h*(.2+.22*k),ch=h*(.5-.09*k),cr=h*(.23-.05*k);add(CN,px,b+ch/2,pz,cr,ch,cr,c)}}
  else if(t<.55){ // spruce: tall and narrow, dark
   const h=rr(14,24)*big;add(T_,px,h*.1,pz,h*.018,h*.2,h*.018,pick(BARK));const c=pick(SPRU);shade(px,pz,h*.15);
   add(CN,px,h*.1+h*.45,pz,h*.15,h*.9,h*.15,c);add(CN,px,h*.62,pz,h*.1,h*.5,h*.1,c)}
  else if(t<.82){ // leafy tree: trunk and a crown of two or three blobs (now and then one turning yellow)
   const h=rr(8,15)*big,c=r()<.12?pick(FALL):pick(LEAF);add(T_,px,h*.27,pz,h*.03,h*.55,h*.03,pick(BARK));shade(px,pz,h*.3);
   const n=2+(r()<.5?1:0);for(let k=0;k<n;k++){const cr=h*rr(.2,.3);add(BL,px+rr(-.12,.12)*h,h*rr(.6,.75),pz+rr(-.12,.12)*h,cr,cr*rr(.8,1),cr,c)}}
  else if(t<.94){ // birch: thin white trunk, light small crown
   const h=rr(8,13)*big,c=pick(BIRCH);add(TB,px,h*.35,pz,h*.016,h*.7,h*.016,'#e6e3da');shade(px,pz,h*.18);
   for(let k=0;k<2;k++){const cr=h*rr(.13,.19);add(BL,px+rr(-.08,.08)*h,h*rr(.68,.85),pz+rr(-.08,.08)*h,cr,cr*1.25,cr,c)}}
  else{ // sapling
   const h=rr(3,6);add(T_,px,h*.2,pz,h*.025,h*.4,h*.025,pick(BARK));add(CN,px,h*.6,pz,h*.22,h*.75,h*.22,pick(PINE))}}
 // Frame rate (Dec 20 2026): the woods used to be 6 instanced meshes drawn whole every frame (~740 k triangles, even
 // from inside the hall looking at a machine). Now they're cut into square patches FOR_CELL m across, each patch its
 // own instanced mesh per part with a bounding sphere round all its trees, so three.js skips the patches that are off
 // screen. Trees more than FOR_FAR m from the plant's middle (50+ m from anywhere the camera goes) use lighter cones
 // (8 sides) and trunks (6 sides, no end caps): in the fog and that far off it doesn't show. Same seeded trees and colours.
 for(const a of T_)a.push(rr(1.02,1.28));for(const a of TB)a.push(rr(1.02,1.28));for(const a of CN)a.push(rr(1.02,1.28)); // colour jitter, drawn in the
 for(const a of BL)a.push(rr(1.02,1.28));for(const a of BS)a.push(rr(1.02,1.28));                                       // same order as before (same forest)
 const m4=new T.Matrix4(),q=new T.Quaternion(),c=new T.Color(),v=new T.Vector3(),s=new T.Vector3(),Y=new T.Vector3(0,1,0),sp=new T.Vector3();
 const cells=new Map(),cellOf=a=>Math.floor((a[0]-mx)/FOR_CELL+50)*1000+Math.floor((a[2]-mz)/FOR_CELL+50);
 const bucket=(L,k)=>{for(const a of L){const id=cellOf(a);let e=cells.get(id);if(!e)cells.set(id,e=[[],[],[],[],[],[]]);
  e[k<2&&Math.hypot(a[0]-mx,a[2]-mz)>FOR_FAR?k+4:k].push(a)}}; // trunks / cones far out go in their own (lighter) lists
 bucket(T_,0);bucket(TB,0);bucket(CN,1);bucket(BL,2);bucket(BS,2);bucket(SH,3); // 0 trunks (bark), 1 cones, 2 crowns + bushes (one geometry), 3 ground shadows, 4 / 5 far trunks / cones
 const inst=(L,geo,mt)=>{if(!L.length)return;const gg=geo.clone();if(!geo.boundingSphere)geo.computeBoundingSphere();const b0=geo.boundingSphere;
  const im=new T.InstancedMesh(gg,mt,L.length);let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9;const S_=[];
  L.forEach((a,k)=>{q.setFromAxisAngle(Y,a[6]);m4.compose(v.set(a[0],a[1],a[2]),q,s.set(a[3],a[4],a[5]));im.setMatrixAt(k,m4);
   sp.copy(b0.center).applyMatrix4(m4);const rad=b0.radius*Math.max(a[3],a[4],a[5]);S_.push(sp.x,sp.y,sp.z,rad);
   x0=Math.min(x0,sp.x-rad);x1=Math.max(x1,sp.x+rad);y0=Math.min(y0,sp.y-rad);y1=Math.max(y1,sp.y+rad);z0=Math.min(z0,sp.z-rad);z1=Math.max(z1,sp.z+rad);
   if(a[8]!==undefined){c.set(a[7]);im.setColorAt(k,c.multiplyScalar(a[8]))}}); // (a little brighter than before: the textures darken them)
  const ctr=new T.Vector3((x0+x1)/2,(y0+y1)/2,(z0+z1)/2);let R=0;
  for(let k=0;k<S_.length;k+=4)R=Math.max(R,Math.hypot(S_[k]-ctr.x,S_[k+1]-ctr.y,S_[k+2]-ctr.z)+S_[k+3]);
  gg.boundingSphere=new T.Sphere(ctr,R*1.01);gg.boundingBox=null;im.frustumCulled=true;g.add(im);return im}; // culled by that sphere (r128's InstancedMesh turns culling off by default: turned back on)
 for(const e of cells.values()){
  inst(e[0],Mt.cyl,Mt.bark);inst(e[4],Mt.cylF,Mt.bark);inst(e[1],Mt.cone,Mt.leaf);inst(e[5],Mt.coneF,Mt.leaf);inst(e[2],Mt.blob,Mt.leaf);
  const sh=inst(e[3],Mt.flat,Mt.shadow);if(sh){sh.renderOrder=-1}} // (no colours: the shadow material is plain black)
 // the far tree line: a ring of treetop silhouettes just past the last trees, with gaps where the truck lanes run out
 for(const [RR,HT,U0] of[[OUTR+6,28,0],[OUTR+34,40,.37]]){const N=160,pos=[],uvs=[],idx=[];let q2=0; // two rings, the far one taller: the woods read as deep layers, not one flat band
  for(let k=0;k<N;k++){const a0=k/N*Math.PI*2,a1=(k+1)/N*Math.PI*2,am=(a0+a1)/2;if(road(mx+Math.cos(am)*RR,mz+Math.sin(am)*RR,4))continue;
   const u0=U0+k*RR*Math.PI*2/N/40,u1=U0+(k+1)*RR*Math.PI*2/N/40;
   for(const [a,u] of[[a0,u0],[a1,u1]])for(const y of[0,1]){pos.push(mx+Math.cos(a)*RR,-.1+y*HT,mz+Math.sin(a)*RR);uvs.push(u,y)}
   idx.push(q2,q2+2,q2+1,q2+1,q2+2,q2+3);q2+=4}
  if(pos.length){const gg=new T.BufferGeometry();gg.setAttribute('position',new T.Float32BufferAttribute(pos,3));gg.setAttribute('uv',new T.Float32BufferAttribute(uvs,2));gg.setIndex(idx);
   const ringM=new T.Mesh(gg,Mt.ring);ringM.frustumCulled=false;g.add(ringM)}}
}

// ---------- the hall ----------
// Looks follow Justin's plant photos (shapes and colours only): a worn, polished light-grey concrete floor (blotches,
// scuffs, tyre marks, hairline cracks, saw-cut joints), light-grey concrete walls in panels, yellow steel columns, a
// high dark roof deck on black steel joists, bright linear LED high-bay lights, big slow ceiling fans, white roll-up
// dock doors.
const floorTex=canvasTex(1024,1024,(g,w,h)=>{g.fillStyle='#7d8081';g.fillRect(0,0,w,h);
 const blot=(n,r0,r1,dark,light)=>{for(let i=0;i<n;i++){const x=Math.random()*w,y=Math.random()*h,r=r0+Math.random()*(r1-r0),gr=g.createRadialGradient(x,y,0,x,y,r),dk=Math.random()<.6;
  gr.addColorStop(0,dk?dark:light);gr.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=gr;g.fillRect(x-r,y-r,r*2,r*2)}};
 blot(70,60,220,'rgba(58,60,58,.15)','rgba(232,234,232,.13)');blot(160,10,40,'rgba(48,46,40,.12)','rgba(240,240,236,.08)');
 for(let i=0;i<9000;i++){const c=Math.random()<.5?30:230;g.fillStyle=`rgba(${c},${c},${c},.035)`;g.fillRect(Math.random()*w,Math.random()*h,2+Math.random()*3,2+Math.random()*3)} // grit
 g.lineCap='round';
 for(let i=0;i<14;i++){g.strokeStyle=`rgba(30,30,28,${(.05+Math.random()*.06).toFixed(3)})`;g.lineWidth=10+Math.random()*8;const x=Math.random()*w,y=Math.random()*h,a=Math.random()*6.28,r=200+Math.random()*500;
  g.beginPath();g.arc(x,y,r,a,a+.6+Math.random()*.8);g.stroke()} // tyre marks from the forklifts and pallet jacks
 for(let i=0;i<220;i++){g.strokeStyle=`rgba(25,25,25,${(.08+Math.random()*.12).toFixed(3)})`;g.lineWidth=1+Math.random()*2;const x=Math.random()*w,y=Math.random()*h,a=Math.random()*6.28,l=6+Math.random()*30;
  g.beginPath();g.moveTo(x,y);g.lineTo(x+Math.cos(a)*l,y+Math.sin(a)*l);g.stroke()} // scuffs
 for(let i=0;i<5;i++){g.strokeStyle='rgba(40,40,38,.35)';g.lineWidth=1.2;let x=Math.random()*w,y=Math.random()*h,a=Math.random()*6.28;g.beginPath();g.moveTo(x,y);
  for(let k=0;k<14;k++){a+=(Math.random()-.5)*.9;x+=Math.cos(a)*14;y+=Math.sin(a)*14;g.lineTo(x,y)}g.stroke()} // hairline cracks
 g.fillStyle='rgba(20,20,20,.35)';g.fillRect(0,0,w,3);g.fillRect(0,0,3,h)}); // saw-cut joints (one tile = 8 m)
floorTex.wrapS=floorTex.wrapT=T.RepeatWrapping;
const walkM=mat('#d9dcd6',{roughness:.7}); // walkway crosswalk bars (white paint, a little worn)
const gratM=mat('#5d6266',{roughness:.6,metalness:.5}),cwSteel=mat('#4a4f53',{roughness:.6,metalness:.4}); // catwalk grating / steel
const stripeM=mat('#ffc21a',{roughness:.6}),wallM=mat('#939694',{roughness:.95}),seamM=mat('#7d807e',{roughness:.95}),pilM=mat('#f2c200',{roughness:.5,metalness:.3});
// The walls' OUTSIDE face (Justin, Dec 19 2026: more texture on the wall you lean on during a smoke break): weathered
// tilt-up concrete panels. One tile = one 6 m panel, the full wall height (HH), mapped by world position so it runs on
// across the pieces round windows and doors. Panel joints (sealant), a reveal line, form-tie holes, lifting-insert
// patches, mottling, rain streaks from the top, a darker splash band at the bottom, hairline cracks. Inside: unchanged.
const WALL_TW=6,wallOutTex=(()=>{let sd=11;const r=()=>{sd=(sd*16807)%2147483647;return (sd-1)/2147483646};
 const t=canvasTex(1024,2048,(g,w,h)=>{const px=w/WALL_TW,py=h/HH,Y=m=>h-m*py; // metres -> pixels (Y from the ground up)
  g.fillStyle='#9b9e9b';g.fillRect(0,0,w,h);
  for(let i=0;i<160;i++){const x=r()*w,y=r()*h,rr=40+r()*220,dk=r()<.55,gr=g.createRadialGradient(x,y,0,x,y,rr);
   gr.addColorStop(0,dk?'rgba(70,72,70,.12)':'rgba(230,232,228,.1)');gr.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=gr;
   for(const dx of[-w,0,w])g.fillRect(x+dx-rr,y-rr,rr*2,rr*2)} // mottling
  for(let i=0;i<60000;i++){const c=r()<.5?50:235;g.fillStyle=`rgba(${c},${c},${c},.05)`;g.fillRect(r()*w,r()*h,1+r()*2.5,1+r()*2.5)} // grit
  for(let i=0;i<900;i++){g.fillStyle='rgba(40,40,40,.22)';g.beginPath();g.arc(r()*w,r()*h,.8+r()*1.6,0,7);g.fill()} // air pockets
  for(let i=0;i<70;i++){const x=r()*w,len=(1+r()*6)*py,ww=4+r()*16,top=r()<.6?0:Y(HH-.9-r()*.4),gr=g.createLinearGradient(0,top,0,top+len);
   gr.addColorStop(0,'rgba(55,58,56,.2)');gr.addColorStop(1,'rgba(55,58,56,0)');g.fillStyle=gr;g.fillRect(x-ww/2,top,ww,len)} // rain streaks
  {const gr=g.createLinearGradient(0,Y(1.1),0,h);gr.addColorStop(0,'rgba(60,58,52,0)');gr.addColorStop(1,'rgba(60,58,52,.3)');g.fillStyle=gr;g.fillRect(0,Y(1.1),w,h-Y(1.1))} // splash band
  for(let x=.6;x<WALL_TW;x+=1.2)for(let y=.9;y<HH-.3;y+=1.2){const cx=x*px,cy=Y(y);g.fillStyle='rgba(205,207,203,.5)';g.beginPath();g.arc(cx,cy,5,0,7);g.fill();
   g.fillStyle='rgba(45,45,45,.55)';g.beginPath();g.arc(cx,cy,2.4,0,7);g.fill()} // form-tie holes, patched round
  for(const [x,y] of[[1.5,HH-2],[4.5,HH-2],[1.5,4],[4.5,4]]){g.fillStyle='rgba(175,178,174,.7)';g.fillRect(x*px-14,Y(y)-14,28,28);g.strokeStyle='rgba(80,80,80,.35)';g.lineWidth=1.5;g.strokeRect(x*px-14,Y(y)-14,28,28)} // lifting inserts
  g.lineCap='round';for(let i=0;i<6;i++){g.strokeStyle='rgba(45,45,45,.35)';g.lineWidth=1.2;let x=r()*w,y=r()*h,a=Math.PI/2+(r()-.5)*1.2;g.beginPath();g.moveTo(x,y);
   for(let k=0;k<12;k++){a+=(r()-.5)*.8;x+=Math.cos(a)*16;y+=Math.sin(a)*16;g.lineTo(x,y)}g.stroke()} // hairline cracks
  g.fillStyle='rgba(32,32,32,.85)';g.fillRect(0,0,6,h);g.fillStyle='rgba(225,225,222,.35)';g.fillRect(6,0,2,h); // panel joint (sealant), lit edge
  g.fillStyle='rgba(50,50,50,.5)';g.fillRect(0,Y(HH-1.2)-3,w,4);g.fillStyle='rgba(230,230,228,.3)';g.fillRect(0,Y(HH-1.2)+1,w,2)}); // reveal line near the top
 t.wrapS=T.RepeatWrapping;t.wrapT=T.ClampToEdgeWrapping;t.anisotropy=ANISO;return t})();
const wallOutM=mat('#ffffff',{map:wallOutTex,bumpMap:wallOutTex,bumpScale:.012,roughness:.95,metalness:0});
// a wall box with the concrete-panel face outside (box faces: +x,-x,+y,-y,+z,-z, 4 vertices each); UVs from world position.
// The x-running walls' end faces (±x) get the panel face too, mapped exactly like the side wall's outside face they lie
// in at the corners (same texels, same normal), so the overlap there can't flicker.
function wallBox(geo,ax,inn,x,y,z){const out=ax?(inn>0?5:4):(inn>0?1:0),ms=[0,1,2,3,4,5].map(k=>k===out||(ax&&k<2)?wallOutM:wallM);
 const p=geo.attributes.position,uv=geo.attributes.uv;
 for(let k=0;k<p.count;k++){const f=k>>2,X=p.getX(k)+x,Z=p.getZ(k)+z,u=ax?(f<2?Z*(f===0?-1:1):X*-inn):Z*inn;uv.setXY(k,u/WALL_TW,(p.getY(k)+y)/HH)}
 uv.needsUpdate=true;return ms}
const roofTex=canvasTex(64,64,(g,w,h)=>{g.fillStyle='#30353b';g.fillRect(0,0,w,h);for(let x=0;x<w;x+=16){g.fillStyle='#22262b';g.fillRect(x,0,6,h);g.fillStyle='#3a4047';g.fillRect(x+8,0,3,h)}}); // corrugated deck
roofTex.wrapS=roofTex.wrapT=T.RepeatWrapping;
const lampM=new T.MeshBasicMaterial({color:'#fff0cc',toneMapped:false}) /* warm white LEDs (was #ffffff) */,roofM=mat('#ffffff',{map:roofTex,roughness:.8,metalness:.3}),joistM=mat('#1a1c1f',{roughness:.6,metalness:.4}),laneM=mat('#6f7375',{roughness:.95});
const glassM=new T.MeshStandardMaterial({color:'#d8ecff',transparent:true,opacity:.12,roughness:.05,metalness:.2,depthWrite:false});
const winFrameM=mat('#1b2025',{metalness:.5,roughness:.4}),hazM=mat('#ffc21a',{roughness:.5}),hazK=mat('#151515');
const shutterTex=canvasTex(64,128,(g,w,h)=>{g.fillStyle='#eceef0';g.fillRect(0,0,w,h);for(let y=0;y<h;y+=8){g.fillStyle='#c4c9ce';g.fillRect(0,y,w,2)}});
shutterTex.wrapS=shutterTex.wrapT=T.RepeatWrapping;
const ventTex=canvasTex(64,64,(g,w,h)=>{g.fillStyle='#fff';g.fillRect(0,0,w,h);g.fillStyle='#8a99c4';for(let x=4;x<w;x+=10)g.fillRect(x,8,5,h-16);g.fillRect(0,0,w,3);g.fillRect(0,h-3,w,3)}); // vented bulk-bin wall
const shutterM=mat('#ffffff',{map:shutterTex,metalness:.4,roughness:.5});
// HALL: wall lines x0,x1,z0,z1 (world) and pb, the box the lead can walk in (the forklift lane is behind a rail, off limits)
let HALL={x0:-33,x1:33,z0:-23,z1:23,pb:{x0:-31.8,x1:31.8,z0:-21.8,z1:21.8}};
// the side door's clear opening (Justin, Dec 18 2026: wider and taller than the old 1.1 x 2.3 so nobody snags on the
// frame) and where its hinge line sits in the wall (SD_HN: .27 m out from the wall's middle, near the outside face)
const SD_W=1.8,SD_H=3.0,SD_HN=-.27; // door batch: 1.8 x 3.0 m (was 1.5 x 2.6), so the camera never clips the header either
function buildHall(rp){
 const h=rp.hall,b=h.bld,x0=wx(b.x0),x1=wx(b.x1),z0=wz(b.y0),z1=wz(b.y1),W=x1-x0,D=z1-z0,mx=(x0+x1)/2,mz=(z0+z1)/2;
 const bx=(w,hh,d,m,x,y,z)=>{const o=new T.Mesh(new T.BoxGeometry(w,hh,d),m);o.position.set(x,y,z);world.add(o);return o};
 const flat=(w,d,m,x,y,z)=>{const o=new T.Mesh(new T.PlaneGeometry(w,d),m);o.rotation.x=-Math.PI/2;o.position.set(x,y,z);world.add(o);return o};
 // floor
 const ft=floorTex.clone();ft.needsUpdate=true;ft.repeat.set(W/8,D/8);
 flat(W,D,mat('#ffffff',{map:ft,roughnessMap:ft,roughness:.75,metalness:0}),mx,0,mz).receiveShadow=true; // worn polished concrete: darker spots are glossier
 // the robots' side: forklift lane between the dock line (rail) and the pushed-out wall
 const alongX=h.ax===1,sg=h.sg,dk=alongX?wz(h.dock):wx(h.dock),wl=alongX?(sg<0?z0:z1):(sg<0?x0:x1);
 const lo=alongX?x0:z0,hi=alongX?x1:z1,P=(a,c)=>alongX?[a,c]:[c,a],al=p=>alongX?wx(p[0]):wz(p[1]);
 const la=al(rp.pts[0]),lb=al(rp.pts[3]),dir=lb>=la?1:-1,cl=v=>Math.max(lo+4,Math.min(hi-4,v));
 // open bay doors: one past the infeed end (racks of returns come in), one past the outfeed end (full racks go out)
 // (warehouse batch, Dec 20 2026: the outbound door past the outfeed is a CLOSED door now; full racks go to the
 // warehouse through the drive opening and leave on trailers at its dock doors: whlayout.js / whbuild.js)
 whFrame(alongX,sg,wl,lo,hi,dir);
 const dA=cl(la-dir*7),dB=cl(lb+dir*7),doors=[{u:dA,open:1},{u:dB,open:WH?0:1}];
 for(let u=lo+7;u<=hi-7;u+=12)if(doors.every(d=>Math.abs(d.u-u)>7))doors.push({u,open:0});
 const pb={x0:x0+1.2,x1:x1-1.2,z0:z0+1.2,z1:z1-1.2};pb[(alongX?'z':'x')+(sg<0?'0':'1')]=dk-sg*.6;
 HALL={x0,x1,z0,z1,pb,side:null,front:null};
 // the front entrance (intro.js, Justin Dec 19 2026): in the wall across from the dock wall, the parking lot outside it
 const frKey={y0:'y1',y1:'y0',x0:'x1',x1:'x0'}[h.key];let frU=null;
 // Side door (Justin, Dec 18 2026, smoke breaks: crew.js): a steel man door in the side wall at the end nearest a bay
 // door, a few metres in from the forklift lane, with a concrete stoop outside at floor height. The lead walks out it
 // for a smoke and leans on the wall beside it; the coworker comes in and goes out through it. sdU = where along that
 // wall (moved clear of the columns in the wall loop below).
 const endLo=Math.min(Math.abs(dA-lo),Math.abs(dB-lo))<=Math.min(Math.abs(hi-dA),Math.abs(hi-dB));
 // (warehouse batch: the warehouse covers the side wall at the load end, so the side door goes in the other end wall)
 const sdKey=WH?{x0:'x1',x1:'x0',y0:'y1',y1:'y0'}[WH.sideKey]:alongX?(endLo?'x0':'x1'):(endLo?'y0':'y1');let sdU=dk-sg*3.4;
 // the shared wall's two openings (along that wall: drive opening in line with the forklift lane, walk-through doorway)
 // and the stretch of it the warehouse covers (no windows there)
 const whU=d=>{const p=WH.P(0,d);return alongX?p[1]:p[0]},whSpan=WH?[Math.min(whU(0),whU(WH_D)),Math.max(whU(0),whU(WH_D))]:null;
 const whHoles=WH?[{u:(whU(WH_DRIVE.d0)+whU(WH_DRIVE.d1))/2,w:Math.abs(whU(WH_DRIVE.d1)-whU(WH_DRIVE.d0)),y0:0,y1:WH_DRIVE.h,wh:'drive'},
  {u:whU(WH_WALK.d),w:WH_WALK.w+.2,y0:0,y1:WH_WALK.h+.12,wh:'walk'}]:[];
 // walls: four runs; windows on three sides, bay doors on the robots' side. Pillars every 13 m (solid).
 const sides=[{k:'y0',ax:true,c:z0,a:x0-.3,b:x1+.3,inn:1},{k:'y1',ax:true,c:z1,a:x0-.3,b:x1+.3,inn:-1},{k:'x0',ax:false,c:x0,a:z0,b:z1,inn:1},{k:'x1',ax:false,c:x1,a:z0,b:z1,inn:-1}];
 for(const w of sides){
  const robot=w.k===h.key,at=(u,c)=>w.ax?[u,c]:[c,u];
  const piece=(u0,u1,y0,y1)=>{if(u1-u0<.01||y1-y0<.01)return;const L=u1-u0,u=(u0+u1)/2,[x,z]=at(u,w.c);
   const o=bx(w.ax?L:.6,y1-y0,w.ax?.6:L,wallM,x,(y0+y1)/2,z);o.material=wallBox(o.geometry,w.ax,w.inn,x,(y0+y1)/2,z);o.receiveShadow=true};
  // yellow steel columns along the wall (solid)
  const shw=!!WH&&w.k===WH.sideKey; // the wall shared with the warehouse
  const pil=[];for(let u=w.a+1.6;u<=w.b-1.6;u+=13)if((!robot||doors.every(d=>Math.abs(d.u-u)>3.3))&&(!shw||whHoles.every(o=>Math.abs(o.u-u)>o.w/2+.9)))pil.push(u);
  if(robot)h.pil=pil; // the dock wall's columns: the racks and cap pallets stacked along it keep clear of them (plant.js)
  // the foundation wall under the floor, down to the yard outside (the hall floor is at dock height)
  // (its top sits 4 mm under the floor: at 0 it z-fought with the hall floor in the side doorway, the door "flicker")
  {const [x,z]=at((w.a+w.b)/2,w.c);bx(w.ax?w.b-w.a:.6,YD+.05,w.ax?.6:w.b-w.a,seamM,x,-(YD+.05)/2-.004,z)}
  if(robot)h.pilObj=[]; // the dock wall's columns' parts, so decor.js can take out one that stands in front of "The Eye Is Always Watching"
  pil.forEach(u=>{const [x,z]=at(u,w.c+w.inn*.8),m=bx(.55,HH,.55,pilM,x,HH/2,z),b=bx(.9,.06,.9,pilM,x,.03,z),c={minx:x-.5,maxx:x+.5,minz:z-.5,maxz:z+.5};m.castShadow=true;colliders.push(c);if(robot)h.pilObj.push({u,m:[m,b],c})});
  const holes=[];
  if(robot)doors.forEach(d=>holes.push({u:d.u,w:4.6,y0:0,y1:4.8,door:d}));
  const sd=w.k===sdKey;
  // the hole is the clear opening plus the frame (posts and header sit inside it, never against a wall face: no flicker)
  if(sd){for(let k=0;k<20&&pil.some(p=>Math.abs(p-sdU)<SD_W/2+.95);k++)sdU-=sg*.5;holes.push({u:sdU,w:SD_W+.2,y0:0,y1:SD_H+.12,side:1})}
  const fr=w.k===frKey;if(fr){frU=frontU(w,pil);holes.push({u:frU,w:FD_W+.2,y0:0,y1:FD_H+.12,front:1})}
  if(shw)holes.push(...whHoles.map(o=>Object.assign({},o)));
  // windows (Justin, Dec 2026: bigger): nearly pillar to pillar (was 7 m wide) and from 1.4 m up to 9 m (was 2.4-5.6 m)
  // (none near the side door: that bay is plain wall, so the lead leaning beside the door has solid wall at their back)
  if(!robot)for(let k=0;k+1<pil.length;k++){const gap=pil[k+1]-pil[k],u=(pil[k]+pil[k+1])/2,ww=Math.min(11,gap-2);if(gap>=8&&!(sd&&Math.abs(u-sdU)<ww/2+2.8)&&!(fr&&Math.abs(u-frU)<ww/2+4)&&!(shw&&u+ww/2>whSpan[0]-.5&&u-ww/2<whSpan[1]+.5))holes.push({u,w:ww,y0:1.4,y1:9})}
  holes.sort((p,q)=>p.u-q.u);let cur=w.a;
  // (kept for the wall signs and posters, decor.js: where this wall's windows, doors and columns are)
  (HALL.walls=HALL.walls||[]).push({k:w.k,ax:w.ax,c:w.c,inn:w.inn,a:w.a,b:w.b,robot,pil:pil.slice(),holes:holes.map(o=>({u:o.u,w:o.w,y0:o.y0,y1:o.y1}))});
  for(const o of holes){const u0=o.u-o.w/2,u1=o.u+o.w/2;piece(cur,u0,0,HH);piece(u0,u1,0,o.y0);piece(u0,u1,o.y1,HH);cur=u1;
   const [x,z]=at(o.u,w.c),yc=(o.y0+o.y1)/2,hh=o.y1-o.y0;
   if(o.front)HALL.front=buildFrontDoor(w,o.u,bx); // the front entrance, time clock and card rack (intro.js)
   else if(o.wh)whOpening(o,w,at,bx); // the warehouse's drive opening / walk-through doorway (whbuild.js)
   else if(o.side){
    // the side door (Justin, Dec 18 2026: bigger, SD_W x SD_H clear): dark steel frame, a grey steel door that swings
    // out (crew.js: the lead pushes it open, steps out and pulls it shut behind them), a lamp over it outside, an exit
    // sign over it inside, and a concrete stoop at floor height with steps down to the yard at the far end and a rail.
    // Door coords: a along the wall (t), b out of the building is negative (n points in). The wall faces are b = +-.3.
    const n=w.ax?[0,w.inn]:[w.inn,0],t=w.ax?[1,0]:[0,1],P2=(a,b)=>[x+t[0]*a+n[0]*b,z+t[1]*a+n[1]*b],dM=mat('#5d666e',{metalness:.5,roughness:.45});
    const tb=(lt,hy,ln,m,a,b,y)=>{const [px,pz]=P2(a,b);return bx(w.ax?lt:ln,hy,w.ax?ln:lt,m,px,y,pz)}; // a box lt along the wall, ln through it
    const FH=SD_H+.12;
    for(const s of[-1,1])tb(.1,FH,.64,winFrameM,s*(SD_W/2+.05),0,FH/2); // posts: inside the hole, deeper than the wall
    tb(SD_W,.12,.64,winFrameM,0,0,SD_H+.06); // header between the posts
    tb(SD_W,.02,.64,M.steel,0,0,.01); // steel threshold over the floor joint
    const base=w.ax?0:-Math.PI/2,zo=w.ax?-w.inn:w.inn,[hx,hz]=P2(-SD_W/2,SD_HN),leaf=new T.Group();leaf.position.set(hx,0,hz);leaf.rotation.y=base;world.add(leaf);
    {const LW2=SD_W-.02,d=new T.Mesh(new T.BoxGeometry(LW2,SD_H-.035,.05),dM);d.position.set(LW2/2+.005,.025+(SD_H-.035)/2,0);d.castShadow=true;leaf.add(d);
     const bar=new T.Mesh(new T.BoxGeometry(LW2*.75,.06,.05),M.steel);bar.position.set(LW2*.55,1.05,-zo*.055);leaf.add(bar); // push bar (inside)
     for(const e of[-1,1]){const m2=new T.Mesh(new T.BoxGeometry(.05,.06,.05),M.steel);m2.position.set(LW2*.55+e*LW2*.36,1.05,-zo*.05);leaf.add(m2)}
     const pull=new T.Mesh(new T.BoxGeometry(.035,.36,.04),M.steel);pull.position.set(LW2-.12,1.05,zo*.065);leaf.add(pull); // pull handle (outside)
     for(const e of[-1,1]){const m2=new T.Mesh(new T.BoxGeometry(.03,.03,.05),M.steel);m2.position.set(LW2-.12,1.05+e*.15,zo*.045);leaf.add(m2)}}
    {const sgM=new T.MeshBasicMaterial({color:'#1aa64a',toneMapped:false});tb(.44,.17,.04,sgM,0,.33,SD_H+.42)} // green exit sign over it, inside
    {const [lx,lz]=P2(0,-.48),[gx,gz]=P2(0,-.9);bx(.34,.14,.34,joistM,lx,SD_H+.5,lz);const gl=glowSprite('#ffe3a6',.8);gl.visible=true;gl.position.set(gx,SD_H+.3,gz);world.add(gl); // glow kept clear of the wall (a big one cut through the wall face and flickered as the camera moved)
     const lp=new T.Mesh(new T.BoxGeometry(.28,.03,.28),lampM);lp.position.set(lx,SD_H+.42,lz);world.add(lp)}
    const cM=mat('#9a9c99',{roughness:.95}),T0=-2.1,T1=2.9,SD2=2.9; // stoop: room to walk round the open door
    tb(T1-T0,YD,SD2,cM,(T0+T1)/2,-.3-SD2/2,-YD/2).receiveShadow=true;
    for(let k=0;k<4;k++){const h2=YD-(k+1)*.3;if(h2<=0)break;tb(.3,h2,SD2,cM,T1+.15+k*.3,-.3-SD2/2,-YD+h2/2)} // steps down at the far end (away from the door's swing)
    for(const [a,b,c2,d2] of[[T0,-.35,T0,-.3-SD2+.05],[T0,-.3-SD2+.05,T1,-.3-SD2+.05]]){const [ax2,az2]=P2(a,b),[bx2,bz2]=P2(c2,d2),L=Math.hypot(bx2-ax2,bz2-az2);
     const r=new T.Mesh(new T.CylinderGeometry(.03,.03,L,8),hazM);r.rotation.set(Math.abs(bx2-ax2)>Math.abs(bz2-az2)?0:Math.PI/2,0,Math.abs(bx2-ax2)>Math.abs(bz2-az2)?Math.PI/2:0);r.position.set((ax2+bx2)/2,1.0,(az2+bz2)/2);world.add(r);
     for(let f=0;f<=1.001;f+=.5)bx(.05,1.0,.05,hazM,ax2+(bx2-ax2)*f,.5,az2+(bz2-az2)*f)}
    // keep the floor inside the door clear (rack stacks, the hopper): a walk-through marker, not solid for anybody
    {const [cx2,cz2]=P2(0,1.8),hw=w.ax?1.7:1.6,hd=w.ax?1.6:1.7;colliders.push({minx:cx2-hw,maxx:cx2+hw,minz:cz2-hd,maxz:cz2+hd,walk:true,keep:1})}
    HALL.side={x,z,n,t,leaf,base,sgn:w.ax?w.inn:-w.inn,open:0,ctl:false,P2,T1,inP:P2(0,1.9)};
    if(typeof sideDecor==='function')sideDecor(HALL.side,world); // the smoke spot: shelter, bench, receptacles, sign, butts (entrance.js)
   }else if(o.door){
    // bay door: hazard-striped posts inside; open ones have the roll-up shutter rolled up, closed ones are shut
    for(const s of[-1,1]){const [px,pz]=at(o.u+s*(o.w/2+.2),w.c+w.inn*.5);bx(.3,o.y1,.3,hazM,px,o.y1/2,pz);for(let y=.4;y<o.y1;y+=.9)bx(.32,.3,.32,hazK,px,y,pz)}
    if(o.door.open){const [rx,rz]=at(o.u,w.c+w.inn*.55);const r=new T.Mesh(new T.CylinderGeometry(.4,.4,o.w+.3,14),shutterM);r.rotation[w.ax?'z':'x']=Math.PI/2;r.position.set(rx,o.y1+.35,rz);world.add(r)}
    else{const sh=bx(w.ax?o.w:.1,hh,w.ax?.1:o.w,shutterM,x,yc,z);sh.material=shutterM}
    // the open one's shutter: comes down while its trailer is away (plant.js updateTruck), like the warehouse's dock doors
    if(o.door.open){const sh=new T.Mesh(new T.BoxGeometry(w.ax?o.w:.1,1,w.ax?.1:o.w),shutterM);sh.position.set(x,o.y1,z);sh.visible=false;world.add(sh);
     (HALL.bays=HALL.bays||[]).push({x,z,set(f){const h=(1-Math.max(0,Math.min(1,f)))*o.y1;sh.visible=h>.02;sh.scale.y=Math.max(.01,h);sh.position.y=o.y1-h/2}})}
   }else{
    // window: glass, a sill and head, and mullions
    bx(w.ax?o.w:.05,hh,w.ax?.05:o.w,glassM,x,yc,z);
    for(const y of[o.y0,o.y1])bx(w.ax?o.w+.2:.8,.14,w.ax?.8:o.w+.2,winFrameM,x,y,z);
    const n=Math.round(o.w/1.75);for(let k=1;k<n;k++){const [mx2,mz2]=at(o.u-o.w/2+k*o.w/n,w.c);bx(w.ax?.09:.7,hh,w.ax?.7:.09,winFrameM,mx2,yc,mz2)}
    bx(w.ax?o.w:.7,.09,w.ax?.7:o.w,winFrameM,x,yc,z); // a transom bar across the middle of the tall glass
   }}
  piece(cur,w.b,0,HH);
  // concrete wall panels: a seam every 6 m (not across a window or door)
  for(let u=w.a+3;u<w.b-1;u+=6)if(holes.every(o=>Math.abs(o.u-u)>o.w/2+.1)){const [x,z]=at(u,w.c+w.inn*.31);bx(w.ax?.07:.02,HH,w.ax?.02:.07,seamM,x,HH/2,z)}
  // walkway stripe 3 m in from the wall (on the robots' side the rail marks the edge instead)
  // (Dec 21 2026: on the two side walls it stops at the forklift lane's rail, so it never runs across the lane)
  const wu0=w.ax!==alongX&&sg<0?Math.max(w.a+3,dk+.6):w.a+3,wu1=w.ax!==alongX&&sg>0?Math.min(w.b-3,dk-.6):w.b-3;
  if(!robot){const [sx,sz]=at((wu0+wu1)/2,w.c+w.inn*3);flat(w.ax?wu1-wu0:.25,w.ax?.25:wu1-wu0,stripeM,sx,.015,sz)}
  // walkway (Justin, Dec 19 2026): a 1.7 m pedestrian lane on the hall side of that stripe, all the way along, painted
  // like a crosswalk: white bars across it, a second yellow edge line on the inside. The three lanes meet at the corners.
  if(!robot){const L=wu1-wu0,[ex,ez]=at((wu0+wu1)/2,w.c+w.inn*4.85);flat(w.ax?L:.25,w.ax?.25:L,stripeM,ex,.015,ez);
   for(let u=wu0+.3;u<=wu1-.3;u+=1.1){const [bx2,bz2]=at(u,w.c+w.inn*3.925);flat(w.ax?.55:1.45,w.ax?1.45:.55,walkM,bx2,.016,bz2)}}
  // raised catwalk (Justin, Dec 19 2026), scenery only: a 1.1 m steel grating walk at CW_Y on brackets along every wall
  // but the dock wall, with toe boards and a yellow handrail on the open side. The z-running walls' runs stop short of
  // the x-running ones so the decks butt up at the corners instead of overlapping (no z-fighting). A caged ladder down
  // at one end of each run. Above the rack stacks (3 high) and under the overhead pipes.
  if(!robot){const CW_Y=6.2,CW_D=1.1,u0=w.a+(w.ax?.31:.31+CW_D),u1=w.b-(w.ax?.31:.31+CW_D),L=u1-u0,um=(u0+u1)/2,v=k=>w.c+w.inn*(.3+k);
   {const [x,z]=at(um,v(CW_D/2));bx(w.ax?L:CW_D,.06,w.ax?CW_D:L,gratM,x,CW_Y,z).receiveShadow=true}       // grating deck
   {const [x,z]=at(um,v(CW_D-.01));bx(w.ax?L:.02,.12,w.ax?.02:L,cwSteel,x,CW_Y+.09,z)}                  // toe board, open side
   {const [x,z]=at(um,v(CW_D/2));bx(w.ax?L:.06,.12,w.ax?.06:L,cwSteel,x,CW_Y-.09,z)}                     // stringer under the middle
   for(const hgt of[1.07,.55]){const [x,z]=at(um,v(CW_D-.03));bx(w.ax?L:.05,.05,w.ax?.05:L,hazM,x,CW_Y+hgt,z)} // top and mid rail
   for(let u=u0+.05;u<=u1+.01;u+=Math.max(1,L/Math.ceil(L/2))){const [px,pz]=at(Math.min(u,u1-.05),v(CW_D-.03));bx(.05,1.1,.05,hazM,px,CW_Y+.55,pz)} // posts
   for(let u=u0+1.5;u<u1-1;u+=3){const [px,pz]=at(u,v(CW_D/2));bx(w.ax?.06:CW_D,.1,w.ax?CW_D:.06,cwSteel,px,CW_Y-.08,pz); // cross arm under the deck
    const [qx,qz]=at(u,v(.04));bx(w.ax?.08:.03,.9,w.ax?.03:.08,cwSteel,qx,CW_Y-.5,qz)}                       // wall plate below it
   {const lu=u0+.9,[lx,lz]=at(lu,v(.22));                                                                // caged ladder at one end
    for(const s of[-.22,.22]){const [rx,rz]=at(lu+s,v(.22));bx(.05,CW_Y+1.1,.05,hazM,rx,(CW_Y+1.1)/2,rz)}
    for(let y=.3;y<CW_Y;y+=.3)bx(w.ax?.44:.035,.035,w.ax?.035:.44,cwSteel,lx,y,lz);
    for(let y=2.4;y<CW_Y+1;y+=.9){const [cx2,cz2]=at(lu,v(.62));const r=new T.Mesh(new T.TorusGeometry(.38,.02,5,14,Math.PI),hazM);r.position.set(cx2,y,cz2);r.rotation.x=Math.PI/2;r.rotation.z=w.ax?(w.inn>0?0:Math.PI):(w.inn>0?-Math.PI/2:Math.PI/2);world.add(r)}}}
 }
 // forklift lane floor, dashed centre line, and the safety rail along the dock line (gaps where the rack conveyor legs end)
 {const lw=Math.abs(wl-dk),lc=(wl+dk)/2,[lx,lz]=P((lo+hi)/2,lc);flat(alongX?hi-lo:lw,alongX?lw:hi-lo,laneM,lx,.012,lz);
  for(let u=lo+2;u<hi-2;u+=3){const [x,z]=P(u,lc);flat(alongX?1.4:.18,alongX?.18:1.4,stripeM,x,.024,z)}
  const gaps=[la,lb],segsR=[];let s0=lo+.6;
  for(const g of gaps.slice().sort((p,q)=>p-q)){segsR.push([s0,g-1.4]);s0=g+1.4}segsR.push([s0,hi-.6]);
  for(const [u0,u1] of segsR){if(u1-u0<.3)continue;const L=u1-u0,[x,z]=P((u0+u1)/2,dk);
   for(const y of[.55,1.05])bx(alongX?L:.08,.08,alongX?.08:L,hazM,x,y,z);
   for(let u=u0;u<=u1+.01;u+=Math.max(.5,L/Math.ceil(L/2))){const [px,pz]=P(u,dk);bx(.1,1.1,.1,hazM,px,.55,pz)}}}
 // high dark corrugated roof deck on black steel joists (every 2.5 m across the short way) and girders (every 13 m the
 // long way), bright linear LED high-bay lights (they bloom), and two big slow ceiling fans (render.js turns them)
 h.doors=doors;
 {const rt=roofTex.clone();rt.needsUpdate=true;rt.repeat.set(W/1.2,1);const r=bx(W+.6,.4,D+.6,mat('#ffffff',{map:rt,roughness:.8,metalness:.3}),mx,HH+.2,mz);r.material.side=T.DoubleSide}
 {const long=W>=D,span=long?D:W,run=long?W:D,c0=long?x0:z0,mk=(n,g)=>{const o=new T.InstancedMesh(g,joistM,n);world.add(o);return o};
  const js=[];for(let u=c0+1.25;u<c0+run;u+=2.5)js.push(u);const gs=[];for(let v=(long?z0:x0)+6.5;v<(long?z1:x1)-3;v+=13)gs.push(v);
  const jm=mk(js.length,new T.BoxGeometry(long?.12:span,.55,long?span:.12)),gm=mk(gs.length,new T.BoxGeometry(long?run:.3,.8,long?.3:run)),m4=new T.Matrix4();
  js.forEach((u,k)=>jm.setMatrixAt(k,m4.makeTranslation(long?u:mx,HH-.28,long?mz:u)));
  gs.forEach((v,k)=>gm.setMatrixAt(k,m4.makeTranslation(long?mx:v,HH-.7,long?v:mz)))}
 // round LED high-bay lights (Justin's overhead photo): rows every 6 m, each a round dark housing with a bright disc under
 // it, on a hanger from the roof
 {const n=[],LY=HH-2.4;for(let x=x0+4;x<=x1-3;x+=6)for(let z=z0+4;z<=z1-3;z+=6)n.push([x,z]);
  const hs=new T.InstancedMesh(new T.CylinderGeometry(.3,.42,.28,20),mat('#3a3f45',{metalness:.6,roughness:.4}),n.length),pn=new T.InstancedMesh(new T.CylinderGeometry(.36,.36,.03,20),lampM,n.length);
  const hg=new T.InstancedMesh(new T.BoxGeometry(.02,2.4,.02),joistM,n.length),m4=new T.Matrix4();
  n.forEach(([x,z],k)=>{hs.setMatrixAt(k,m4.makeTranslation(x,LY+.14,z));pn.setMatrixAt(k,m4.makeTranslation(x,LY-.01,z));hg.setMatrixAt(k,m4.makeTranslation(x,LY+1.4,z))});world.add(hs,pn,hg)}
 fans=[];
 for(const fx of[mx-W/5,mx+W/5]){const f=new T.Group();f.position.set(fx,HH-2.8,mz);world.add(f);
  bx(.08,2.8,.08,joistM,fx,HH-1.4,mz);
  const hub=new T.Mesh(new T.CylinderGeometry(.35,.35,.3,16),joistM);f.add(hub);
  const bladeG=new T.BoxGeometry(3.4,.04,.32),bladeM=mat('#d9dde0',{metalness:.5,roughness:.4});
  for(let k=0;k<6;k++){const p=new T.Group();p.rotation.y=k*Math.PI/3;const b=new T.Mesh(bladeG,bladeM);b.position.x=2;b.rotation.x=.12;p.add(b);f.add(p)}
  fans.push(f)}
 buildWarehouse(); // the warehouse on the load end (whbuild.js): walls, roof, lights, columns, floor paint, dock doors, signs, WH.walk
 dockInfo={alongX,sg,dk,wl,P,lo,hi,doors,pil:h.pil,pilObj:h.pilObj}; // the dock wall's racks and cap pallets (plant.js buildDockWall)
 // the woods round the plant, the yard and the truck roads: the factory's open doors and the warehouse's dock doors
 // (the warehouse's far dock doors face the other way: their own court and lanes, on the far wall's line)
 {const wd=WH?WH.dockDoors:[],fd=wd.filter(d=>d.side==='far');
  buildForest(doors.filter(d=>d.open).map(d=>d.u).concat(wd.filter(d=>d.side!=='far').map(d=>d.u)),alongX,sg,wl,
   fd.length?{open:fd.map(d=>d.u),wl:(p=>alongX?p[1]:p[0])(WH.P(0,WH_D))}:null)}
 buildLot(); // the parking lot in front of the front entrance (intro.js)
 buildForklifts(rp,{alongX,sg,dk,wl,P,al,la,lb,dA,dB});
}

// ---------- forklifts ----------
// Two forklifts work the lane along the robots' wall. One brings racks of returns in through its bay door and sets them
// on the infeed end of the rack conveyor; the other picks full racks off the outfeed end and drives them out its door.
// They work off the rack slots (Justin): the unload-side forklift parks just inside its door holding a rack of returns
// and drops it on the first slot only when that slot is free (never on top of a rack), then drives out for another.
// The load-side forklift parks empty and picks a full rack off the last slot only when one is sitting there. With
// nothing to do they sit idle. Each trip is a list of steps (drive to a point, or wait and drop / pick up a rack).
let forks=[],fans=[];
function forkliftModel(){
 // (forklift look batch, Dec 20 2026, from Justin's photo: a sit-down three-wheel electric counterbalance truck: yellow
 // body and counterweight, grey battery box on the side, black open overhead guard with a slatted roof, black mast,
 // grey side-shift frame carrying blue twin forks with steel tips, a red "Stay Back 10 Feet" octagon on the back)
 const g=new T.Group(),Y=mat('#f0c010',{roughness:.5}),K=mat('#1b1e22',{roughness:.7}),St=mat('#8a96a3',{metalness:.6,roughness:.4});
 const Gy=mat('#a3a8ab',{roughness:.6,metalness:.2}),Bl=mat('#2342b8',{roughness:.5,metalness:.3}),Ti=mat('#c9ced3',{metalness:.8,roughness:.3}),Ru=mat('#111214',{roughness:.9});
 const b=(w,h,d,m,x,y,z,p)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=true;(p||g).add(o);return o};
 // the forks point to local +z
 // (Dec 20 2026: the seat sits low on the body and the guard is higher, so a seated full-size driver fits under it)
 // the body is built round an open footwell for the driver's legs (Justin, Dec 20 2026: his shins sank into a solid body):
 // rear block under the seat (yellow frame band, grey battery box inset on the sides, yellow top cover overhanging),
 // floor slab + black tread plate, side walls, a front wall and a cowl over his toes. Widths differ so no faces share a plane.
 b(1.15,.22,1.0,Y,0,.41,-.65);b(1.11,.46,.96,Gy,0,.71,-.65);b(1.19,.09,1.04,Y,0,.975,-.65);
 b(1.15,.12,.9,Y,0,.36,.3);b(.9,.03,.82,K,0,.435,.27);
 for(const sx of[-1,1])b(.115,.58,.9,Y,sx*.5175,.71,.3);b(.92,.58,.07,Y,0,.71,.715);b(.6,.23,.3,K,0,.965,.53);
 for(const sx of[-1,1])b(.2,.035,.5,K,sx*.6,.5,.3); // side step plates
 b(1.12,.62,.5,Y,0,.74,-1.05);b(1.0,.1,.06,Ru,0,.48,-1.315); // counterweight, rubber bumper on its back
 b(.52,.12,.46,K,0,1.06,-.45);b(.52,.55,.08,K,0,1.36,-.7);for(const sx of[-1,1])b(.07,.3,.4,K,sx*.27,1.2,-.47); // seat, backrest, side bolsters
 // open overhead guard: black posts (the front pair slanting back a little), a frame and slats across the roof
 for(const sx of[-1,1]){b(.07,1.5,.07,K,sx*.5,1.74,-.9);const p=b(.07,1.52,.07,K,sx*.5,1.74,.4);p.rotation.x=-.06}
 for(const sx of[-1,1])b(.07,.06,1.45,K,sx*.5,2.5,-.24);for(const z of[.46,-.94])b(1.07,.06,.07,K,0,2.5,z);
 for(let i=0;i<7;i++)b(.95,.03,.07,K,0,2.5,-.78+i*.2);
 {const bc=new T.Mesh(new T.CylinderGeometry(.05,.06,.09,10),mat('#ff8a1a',{emissive:'#ff6a00',emissiveIntensity:.6,toneMapped:false}));bc.position.set(-.4,2.575,-.86);g.add(bc)} // amber beacon
 const wheel=new T.Group();wheel.position.set(0,1.45,.12);wheel.rotation.x=-2.18;g.add(wheel); // steering wheel (moved to the driver's hands: forkDriver): the ring's face tilted ~35° off flat toward the driver, column running down and forward into the dash
 {const w=new T.Mesh(new T.TorusGeometry(.15,.02,8,20),K);w.castShadow=true;wheel.add(w);const c=new T.Mesh(new T.CylinderGeometry(.025,.025,.85,8),K);c.rotation.x=Math.PI/2;c.position.z=-.425;wheel.add(c);
  const kn=new T.Mesh(new T.CylinderGeometry(.018,.018,.06,8),mat('#c02020'));kn.rotation.x=Math.PI/2;kn.position.set(.12,0,.04);wheel.add(kn)} // spinner knob
 // black mast: outer and inner channels, cross ties, the lift cylinder
 for(const sx of[-1,1]){b(.1,2.4,.12,K,sx*.38,1.2,.85);b(.08,2.3,.1,K,sx*.28,1.2,.92)}
 for(const y of[.25,2.35])b(.86,.1,.08,K,0,y,.82);{const cy=new T.Mesh(new T.CylinderGeometry(.05,.05,1.9,10),St);cy.position.set(0,1.1,.8);g.add(cy)}
 const car=new T.Group();car.position.set(0,.12,.95);g.add(car);
 // grey side-shift frame (top and bottom bars, end plates, a cylinder) and two pairs of blue forks with steel tips,
 // each pair centred on the rack's fork pockets (x +-.34)
 b(.95,.1,.07,Gy,0,.52,0,car);b(.92,.1,.07,Gy,0,.12,0,car);for(const sx of[-1,1])b(.06,.48,.09,Gy,sx*.45,.32,0,car);
 {const sc=new T.Mesh(new T.CylinderGeometry(.03,.03,.7,8),St);sc.rotation.z=Math.PI/2;sc.position.set(0,.32,-.01);car.add(sc)}
 for(const sx of[-1,1])for(const f of[-.05,.05]){const x=sx*.34+f;b(.08,.62,.05,Bl,x,.31,.06,car);b(.08,.05,.6,Bl,x,.03,.36,car);b(.07,.04,.58,Ti,x,.025,.95,car)}
 // chunky small tyres: two drive wheels under the mast, a twin steer wheel under the counterweight (three-wheel truck)
 const wg=new T.CylinderGeometry(.3,.3,.24,16);wg.rotateZ(Math.PI/2);const hg=new T.CylinderGeometry(.15,.15,.25,10);hg.rotateZ(Math.PI/2);
 for(const sx of[-1,1]){const w=new T.Mesh(wg,Ru);w.position.set(sx*.55,.3,.52);w.castShadow=true;g.add(w);const h=new T.Mesh(hg,Ti);h.position.set(sx*.551,.3,.52);g.add(h)}
 const rg=new T.CylinderGeometry(.2,.2,.13,14);rg.rotateZ(Math.PI/2);for(const sx of[-1,1]){const w=new T.Mesh(rg,Ru);w.position.set(sx*.085,.2,-.88);g.add(w)}
 // "Stay Back 10 Feet" stop sign on the back and both sides of the counterweight
 {const sm=new T.MeshStandardMaterial({map:stayBackTex(),transparent:true,alphaTest:.5,roughness:.6});const sg=new T.PlaneGeometry(.34,.34);
  [[0,.74,-1.304,Math.PI],[.566,.74,-1.05,Math.PI/2],[-.566,.74,-1.05,-Math.PI/2]].forEach(([x,y,z,r])=>{const o=new T.Mesh(sg,sm);o.position.set(x,y,z);o.rotation.y=r;g.add(o)})}
 const tor=b(.42,.5,.3,mat('#ff7a1a'),0,1.37,-.45);const hd=new T.Mesh(new T.SphereGeometry(.15,12,10),mat('#e7b48d'));hd.position.set(0,1.75,-.45);g.add(hd); // box driver (until the real one loads)
 const rk=rackModel();rk.g.position.set(0,.06,.85);car.add(rk.g);
 world.add(g);return {g,car,rk,wheel,boxMan:[tor,hd]}}
// the red octagon decal: the canvas is drawn once, a new texture each call (buildWorld disposes the old world's textures)
let _stayCv=null;
function stayBackTex(){
 if(!_stayCv){_stayCv=document.createElement('canvas');_stayCv.width=_stayCv.height=256;const c=_stayCv.getContext('2d');
  const oct=r=>{c.beginPath();for(let i=0;i<8;i++){const a=Math.PI/8+i*Math.PI/4;c.lineTo(128+r*Math.cos(a),128+r*Math.sin(a))}c.closePath()};
  oct(124);c.fillStyle='#ffffff';c.fill();oct(112);c.fillStyle='#c4161c';c.fill();
  c.fillStyle='#ffffff';c.textAlign='center';c.textBaseline='middle';c.font='bold 50px Arial,sans-serif';
  c.fillText('Stay',128,76);c.fillText('Back',128,128);c.font='bold 44px Arial,sans-serif';c.fillText('10 Feet',128,180)}
 const t=new T.CanvasTexture(_stayCv);t.anisotropy=4;return t}
// The seated forklift driver (Justin, Dec 20 2026): models/driver.glb.js (window.DRIVER_GLB_B64, tools/make-driver.bat:
// 'Forklift Driver.fbx' with its 'Driving .fbx' clip as 'Drive'), one per forklift, parsed once and kept between world
// rebuilds (userData.shared). Sized so his head clears the guard, hips on the seat, the wheel moved to his hands.
const DRV={sc:[],busy:false,FIT:null};
function forkDriver(f,k){
 if(DRV.sc[k]){drvAttach(f,DRV.sc[k]);return}
 if(!window.DRIVER_GLB_B64||!T.GLTFLoader||DRV.busy)return;DRV.busy=true;
 const buf=b64buf(window.DRIVER_GLB_B64),parse=()=>new Promise((ok,no)=>new T.GLTFLoader().parse(buf.slice(0),'',ok,no));
 Promise.all(forks.map(parse)).then(gs=>{gs.forEach((g,i)=>{const d=drvMake(g);if(d)DRV.sc[i]=d});forks.forEach((f2,i)=>DRV.sc[i]&&drvAttach(f2,DRV.sc[i]))})
  .catch(e=>console.warn('Shift Lead: models/driver.glb did not load',e))}
function drvMake(gl){const sc=gl.scene,c=gl.animations.find(a=>/drive/i.test(a.name))||gl.animations[0];if(!c)return null;
 const B={};sc.traverse(o=>{if(o.isMesh){o.castShadow=true;o.frustumCulled=false;o.userData.shared=1;if(o.material)[].concat(o.material).forEach(m=>m.userData.shared=1)}
  if(o.isBone){const n=o.name.replace(/^mixamorig\d*:?/,'');if(/^(Hips|Head|HeadTop_End|LeftHand|RightHand)$/.test(n))B[n]=o}});
 const wrap=new T.Group();wrap.add(sc);wrap.userData.shared=1;
 const cl=c.clone();cl.tracks=cl.tracks.filter(t=>!/\.scale$/.test(t.name));const hp=B.Hips&&cl.tracks.find(t=>t.name===B.Hips.name+'.position');
 if(hp){const v=hp.values,x0=v[0],z0=v[2];for(let i=0;i<v.length;i+=3){v[i]=x0;v[i+2]=z0}} // seated in place
 DRV.clip=c;DRV.hipY=B.Hips?B.Hips.position.y:0; // (the lead's seated copy borrows this clip: leadDrvMake)
 const mx=new T.AnimationMixer(sc);mx.clipAction(cl).play();return {wrap,sc,B,mx,fit:false}}
// size and seat him on this forklift (the same sizes on both, so worked out once)
function drvAttach(f,d){drvRest(d);f.drv=d;f.g.add(d.wrap);f.boxMan.forEach(o=>o.visible=false);
 if(!d.fit){d.fit=true;d.mx.setTime(0);const w=d.wrap,B=d.B,lp=o=>f.g.worldToLocal(o.getWorldPosition(new T.Vector3()));
  w.position.set(0,0,0);w.scale.setScalar(1);f.g.updateMatrixWorld(true);
  // seated, his hip joint ~.1 m over the seat (top 1.12) and the top of his head 8 cm under the guard (2.47): shrink if
  // needed; seated height from hip joint to head top ~.95 m at most (a ~2 m man, between real size and the 2.25 m crew)
  const SEAT=1.12,hip=lp(B.Hips),top=B.HeadTop_End?lp(B.HeadTop_End).y+.03:lp(B.Head).y+.2;
  const s=Math.min(.95,2.47-.08-SEAT-.1)/Math.max(.01,top-hip.y);w.scale.setScalar(s);f.g.updateMatrixWorld(true);
  const h2=lp(B.Hips);w.position.set(-h2.x,SEAT+.1-h2.y,-.47-h2.z);d.pos=w.position.clone();d.s=s}
 else{d.wrap.position.copy(d.pos);d.wrap.scale.setScalar(d.s);d.mx.setTime(0)}
 // the wheel goes between his hands
 d.wrap.updateMatrixWorld(true);if(d.B.LeftHand&&d.B.RightHand){const m=d.B.LeftHand.getWorldPosition(new T.Vector3()).add(d.B.RightHand.getWorldPosition(new T.Vector3())).multiplyScalar(.5);
  f.wheel.position.copy(f.g.worldToLocal(m))}}
// Hands on the steering wheel: the Drive clip was made for a wider wheel, so both hands hung ~10 cm outside the rim. After
// the clip each frame (updateForklifts) the arms are bent the last few cm so each palm sits on the rim at about ten and
// two, in line with its forearm, with the fingers closed over it (elbows stay on the clip's side). The clip's small
// steering sway turns the wheel, and the hands go with it. The clip's own arm pose is put back before the next frame
// (drvRest: the mixer only writes bones whose value changed).
const DRVH={R:.15,at:.35,in:.87,lift:.036,palm:.1,curl:[.75,1,.5]}; // rim radius, angle round the rim from 3 / 9 o'clock, how far the fingers point inward (rad), bones over the rim's middle, wrist to rim, finger bend per joint (only for the lead: the AI driver's clip already has his fists closed)
const _dh=[0,1,2,3,4,5,6,7].map(()=>new T.Vector3()),_dq=[0,1,2,3].map(()=>new T.Quaternion()),_dm=new T.Matrix4();
function drvRest(d){if(d.hk&&d.hk.on){d.hk.on=false;for(const e of d.hk.all)e.o.quaternion.copy(e.q)}}
function drvBones(d){const b={};d.sc.traverse(o=>{if(o.isBone){const n=o.name.replace(/^mixamorig\d*:?/,'');if(!b[n])b[n]=o}});
 const H={on:false,all:[],s:[]};
 const m2=b.LeftHandMiddle2,open=!!m2&&!!b.LeftHandMiddle1&&m2.position.clone().applyQuaternion(b.LeftHandMiddle1.quaternion).angleTo(b.LeftHandMiddle1.position)<.6;
 for(const [S,sx] of[['Left',1],['Right',-1]]){const h={sx,arm:b[S+'Arm'],fore:b[S+'ForeArm'],hand:b[S+'Hand'],mid:b[S+'HandMiddle1'],ix:b[S+'HandIndex1'],pk:b[S+'HandPinky1'],fg:[]};
  if(!h.arm||!h.fore||!h.hand||!h.mid||!h.ix||!h.pk)return {s:[],all:[]};
  for(const F of['Index','Middle','Ring','Pinky'])for(let k=1;k<4;k++){const o=b[S+'Hand'+F+k];if(o&&open)h.fg.push([o,DRVH.curl[k-1]])}
  for(const o of[h.arm,h.fore,h.hand,...h.fg.map(e=>e[0])])H.all.push({o,q:o.quaternion.clone()});H.s.push(h)}
 return H}
// turn bone o by the world turn that takes direction a to direction b
function drvTurn(o,a,b){const q=_dq[0].setFromUnitVectors(a.normalize(),b.normalize()),p=o.parent.getWorldQuaternion(_dq[1]);
 o.quaternion.premultiply(p).premultiply(q).premultiply(p.invert());o.updateMatrixWorld(true)}
function drvHands(f){if((f.x-cam.position.x)**2+(f.z-cam.position.z)**2>1600)return; // over 40 m off: too small to see, keep the plain clip
 const d=f.drv,H=d.hk||(d.hk=drvBones(d)),W=f.wheel;if(!H.s.length)return;
 for(const e of H.all)e.q.copy(e.o.quaternion);H.on=true;
 W.rotation.z=0;f.g.updateWorldMatrix(true,false);W.updateMatrixWorld(true);d.wrap.updateMatrixWorld(true);
 {const [l,r]=H.s,a=W.worldToLocal(l.hand.getWorldPosition(_dh[0])),b=W.worldToLocal(r.hand.getWorldPosition(_dh[1]));W.rotation.z=Math.atan2(a.y-b.y,a.x-b.x);W.updateMatrixWorld(true)}
 for(const h of H.s){const c=Math.cos(DRVH.at),sn=Math.sin(DRVH.at),dir=_dh[2].set(-h.sx*Math.sin(DRVH.in),-Math.cos(DRVH.in),0);
  gripHand(h,W,W.localToWorld(_dh[3].set(h.sx*DRVH.R*c-dir.x*DRVH.palm,-DRVH.R*sn-dir.y*DRVH.palm,DRVH.lift)),dir,new T.Vector3(0,0,1))}}
// bend one arm (h: drvBones) so its wrist is at world point w, the hand pointing along dir with its back toward up (both
// in object F's own directions), the fingers closed. Also the pallet jack's tiller (crew.js jackHands).
function gripHand(h,F,w,dir,up){
 const S=h.arm.getWorldPosition(_dh[0]),E=h.fore.getWorldPosition(_dh[1]),P=h.hand.getWorldPosition(_dh[4]),L1=S.distanceTo(E),L2=E.distanceTo(P);
  // elbow: same bend plane as the clip's
  const n=_dh[5].subVectors(w,S),D=Math.min(n.length(),L1+L2-.004),pole=_dh[6].subVectors(E,S);n.normalize();
  pole.addScaledVector(n,-pole.dot(n)).normalize();
  const a=(L1*L1+D*D-L2*L2)/(2*D),E2=_dh[7].copy(S).addScaledVector(n,a).addScaledVector(pole,Math.sqrt(Math.max(0,L1*L1-a*a)));
  drvTurn(h.arm,E.sub(S),E2.clone().sub(S));
  h.fore.getWorldPosition(E);h.hand.getWorldPosition(P);drvTurn(h.fore,P.sub(E),w.sub(E));
  // the hand: fingers along dir, palm down on the rim. Its own axes come from the knuckles (y: to the middle one, z: out of the back of the hand)
  const y=h.mid.position.clone().normalize(),x=h.ix.position.clone().sub(h.pk.position),z=new T.Vector3();x.addScaledVector(y,-x.dot(y)).normalize();
  if(h.sx<0)x.negate();z.crossVectors(x,y); // x: toward the driver's right on both hands
  const ql=_dq[2].setFromRotationMatrix(_dm.makeBasis(x,y,z)).invert();
  const Y=dir.clone(),Z=up.clone(),X=new T.Vector3().crossVectors(Y,Z),qw=_dq[3].setFromRotationMatrix(_dm.makeBasis(X,Y,Z)).premultiply(F.getWorldQuaternion(_dq[0]));
  h.hand.quaternion.copy(h.hand.parent.getWorldQuaternion(_dq[1]).invert().multiply(qw).multiply(ql));
  // fingers close over the rim (each joint bends about the knuckle line, toward the palm)
  for(const [o,b] of h.fg){const ax=x.clone();if(o.parent!==h.hand){let q=new T.Quaternion();for(let p=o.parent;p!==h.hand;p=p.parent)q.premultiply(p.quaternion);ax.applyQuaternion(q.invert())}
   o.quaternion.premultiply(_dq[0].setFromAxisAngle(ax,-b))}}
// The player's own character in the seat (Justin, Dec 21 2026: "I need the character to be the same as the operator
// character ... all the AIs can stay as the other character"): while FK.on, the forklift with ctl 'player' (fkplay.js)
// gets a seated copy of the lead's model (models/worker.glb.js, the one people.js gives the lead), with his hi-vis vest
// (people.js glbVest). The lead model has no sitting clip, so the driver's Drive clip is retargeted onto it
// (leadDrvClip: the driver's bones mixamorig4... onto the worker's own mixamorig12..., matched by name). One copy, parsed the first time it's needed, kept
// between world rebuilds (userData.shared), sized and seated by drvAttach like the AI drivers. The AI forklifts (and the
// player's truck once FK mode ends) keep the driver model. No worker file or no driver clip: the AI driver as before.
// FK_SEAT (null unless the lead sits in a truck) for the first-person camera: {f: the forklift, root, head (bone),
// eyeLocal (truck-local point between his eyes, from the seated pose), eye(v): that point in the world now (v optional),
// hideHead(b): true shrinks his head away (so a camera in it sees no inside of the head), false brings it back}.
const LDRV={d:null,busy:false,fail:false};let FK_SEAT=null;
function leadDrvMake(){if(LDRV.d||LDRV.busy||LDRV.fail||!DRV.clip||!window.WORKER_GLB_B64||!T.GLTFLoader)return;LDRV.busy=true;
 new T.GLTFLoader().parse(b64buf(window.WORKER_GLB_B64),'',gl=>{LDRV.busy=false;try{
  const sc=gl.scene,B={},bones={};
  sc.traverse(o=>{if(!o.isBone)return;const n=o.name.replace(/^mixamorig\d*:?/,'');if(!bones[n])bones[n]=o;
   if(/^(Hips|Head|HeadTop_End|LeftHand|RightHand)$/.test(n)&&!B[n])B[n]=o});
  if(!B.Hips||!B.Head){LDRV.fail=true;return}
  const cl=leadDrvClip(sc,bones,B.Hips.position.y);if(!cl){LDRV.fail=true;return}
  const wrap=new T.Group();wrap.add(sc);wrap.updateMatrixWorld(true);
  try{glbVest({userData:{c:player.userData.c}},wrap)}catch(e){console.warn('Shift Lead: no vest on the seated lead',e)}
  sc.traverse(o=>{if(o.isMesh){o.castShadow=true;o.frustumCulled=false;o.userData.shared=1;[].concat(o.material||[]).forEach(m=>m.userData.shared=1)}});wrap.userData.shared=1;
  const mx=new T.AnimationMixer(sc);mx.clipAction(cl).play();LDRV.d={wrap,sc,B,mx,fit:false,lead:true}}
  catch(e){LDRV.fail=true;console.warn('Shift Lead: the lead could not be seated',e)}},e=>{LDRV.busy=false;LDRV.fail=true;console.warn('Shift Lead: models/worker.glb did not load for the forklift seat',e)})}
// the Drive clip re-made for the lead's skeleton. Copying the driver's bone rotations straight across bent the lead's
// head down onto his chest: the worker model has extra helper bones in its chain (Neck -> Neck_1 -> Neck_2 -> Head ...,
// FBX pre-rotations) and different rest poses. So it's baked pose by pose: at each key time the driver's pose is set,
// each bone's turn away from its own rest pose (relative to the model's root) is worked out, and the lead's matching
// bone gets the same turn on top of its rest pose; helper bones keep their rest. Hips position: the driver's, scaled.
function leadDrvClip(sc,bones,hipY){const dd=DRV.sc.find(Boolean);if(!dd||!DRV.clip)return null;
 const dsc=dd.sc,dB={};dsc.traverse(o=>{if(o.isBone){const n=o.name.replace(/^mixamorig\d*:?/,'');if(!dB[n])dB[n]=o}});
 const rootQ=(o,root)=>{const q=new T.Quaternion();for(let a=o;a&&a!==root;a=a.parent)q.premultiply(a.quaternion);return q};
 const map=[];for(const n in bones)if(dB[n])map.push(n);
 // rest poses: both bind poses
 let sk=null;dsc.traverse(o=>{if(o.isSkinnedMesh&&!sk)sk=o.skeleton});if(!sk)return null;
 drvRest(dd);const keep=[];dsc.traverse(o=>{if(o.isBone)keep.push([o,o.quaternion.clone(),o.position.clone()])}); // (put back at the end: the mixer doesn't rewrite bones that never move, so his fists stayed open)
 const t0=dd.mx.time;sk.pose();
 const dRest={},wRest={},wLoc={};for(const n of map){dRest[n]=rootQ(dB[n],dsc).invert();wRest[n]=rootQ(bones[n],sc)}
 sc.traverse(o=>{if(o.isBone)wLoc[o.uuid]=o.quaternion.clone()});
 const qt=DRV.clip.tracks.find(t=>/Hips\.quaternion$/.test(t.name)),times=qt?qt.times:[0];
 const out={};for(const n of map)out[n]=new Float32Array(times.length*4);
 const nm={};for(const n of map)nm[bones[n].uuid]=n;
 const walk=(o,pq,ti,D)=>{let q;const n=nm[o.uuid];
  if(n){q=D[n].clone().multiply(wRest[n]);const loc=pq.clone().invert().multiply(q);loc.toArray(out[n],ti*4)}
  else q=pq.clone().multiply(wLoc[o.uuid]||o.quaternion);
  for(const c of o.children)walk(c,q,ti,D)};
 for(let i=0;i<times.length;i++){dd.mx.setTime(times[i]);const D={};for(const n of map)D[n]=rootQ(dB[n],dsc).multiply(dRest[n]);
  const hip=bones.Hips;walk(hip,rootQ(hip.parent,sc),i,D)}
 dd.mx.setTime(t0);for(const [o,q,v] of keep){o.quaternion.copy(q);o.position.copy(v)}
 const tr=map.map(n=>new T.QuaternionKeyframeTrack(bones[n].name+'.quaternion',times,out[n]));
 const hp=DRV.clip.tracks.find(t=>/Hips\.position$/.test(t.name));
 if(hp){const k=DRV.hipY?hipY/DRV.hipY:1,v=hp.values.slice(),x0=v[0]*k,z0=v[2]*k;for(let j=0;j<v.length;j+=3){v[j]=x0;v[j+1]*=k;v[j+2]=z0} // seated in place
  tr.push(new T.VectorKeyframeTrack(bones.Hips.name+'.position',hp.times,v))}
 return new T.AnimationClip('Drive',DRV.clip.duration,tr)}
// every frame (updateForklifts): the right driver in each seat
function forkSeat(f,k){const lead=typeof FK!=='undefined'&&FK.on&&f.ctl==='player';if(lead&&!LDRV.d)leadDrvMake();
 const want=lead&&LDRV.d?LDRV.d:DRV.sc[k];if(!want||f.drv===want)return;
 if(f.drv&&f.drv.wrap.parent===f.g)f.g.remove(f.drv.wrap);
 if(want.wrap.parent&&want.wrap.parent!==f.g)want.wrap.parent.remove(want.wrap);
 drvAttach(f,want);
 if(want.lead){const d=want,v=new T.Vector3();d.f=f;d.mx.setTime(0);f.g.updateMatrixWorld(true);
  // sat on the seat, not in it: his lowest point over the cushion (top 1.12) is lifted to 1 cm over it, once (the hips
  // rule drvAttach uses put his seat 12 cm into the cushion; his head still ends ~.2 m under the guard)
  if(!d.lifted){d.lifted=true;let lo=1e9;d.sc.traverse(o=>{if(!o.isSkinnedMesh||!/body|pants/i.test(o.name))return;const P=o.geometry.attributes.position;
    for(let i=0;i<P.count;i+=3){const w=f.g.worldToLocal(o.boneTransform(i,v).applyMatrix4(o.matrixWorld));if(Math.abs(w.x)<.25&&w.z<-.25&&w.z>-.67)lo=Math.min(lo,w.y)}});
   if(lo<1.13&&lo>.8){d.pos.y+=1.13-lo;drvAttach(f,d);d.mx.setTime(0);f.g.updateMatrixWorld(true)}}
  // between his eyes in the seated pose: 10 cm over the head joint and 12 cm in front of it (truck-local, fixed;
  // measured: his eyelashes are 15 cm in front of the head joint, 9 cm over it)
  const h=f.g.worldToLocal(d.B.Head.getWorldPosition(v));d.eyeLocal=new T.Vector3(h.x,h.y+.1,h.z+.12);
  FK_SEAT={f,root:d.wrap,head:d.B.Head,eyeLocal:d.eyeLocal,eye:(o)=>f.g.localToWorld((o||new T.Vector3()).copy(d.eyeLocal)),
   hideHead:b=>{d.B.Head.scale.setScalar(b?1e-3:1)}}}
 else if(FK_SEAT&&FK_SEAT.f===f){LDRV.d.B.Head.scale.setScalar(1);FK_SEAT=null}}
// Trucks (Justin, Dec 2026 batch 2; plant.js buildTrucks / updateTrucks): an 18-wheeler is backed up to each open bay
// door. The unload-side forklift pulls racks of returns out of its trailer one at a time (nearest the door first) and
// sets each on the rack conveyor's first slot; the load-side forklift takes full racks off the last slot and loads them
// into its trailer (deepest first). A trailer holds 23 racks; once the unload trailer is empty / the load trailer is
// full, it pulls away and a new one (full / empty) backs in. While a trailer is away its forklift waits.
function buildForklifts(rp,L){
 forks=[];const {sg,dk,wl,P,la,lb,dA,dB}=L;
 // nose-up spot for a slot: the forklift's middle 1.8 m out from the slot, so the rack on its forks sits on the slot
 const nose=u=>{const p=rackAt(rp,u);return [wx(p[0]+rp.n[0]*36),wz(p[1]+rp.n[1]*36)]};
 // l1: parked just inside the door, l2: in the lane, lined up with the conveyor leg; tk: the truck at its door
 // (warehouse batch, Dec 20 2026: the load side's forklift and trailer moved out to the warehouse: warehouse.js runs
 // WHF_N forklifts there that take full racks off the last slot; the returns forklift and trailer here are unchanged)
 [['in',dA,la,rp.uSl[0]]].forEach(([kind,door,leg,u])=>{const f=forkliftModel();
  const l1=P(door,dk+sg*3.1),l2=P(leg,dk+sg*3.1),fp=nose(u),tk=buildTruck(kind,door,L);
  f.rk.ret.count=kind==='in'?RACK_N:0;setFull(f.rk.full,0);f.rk.g.visible=kind==='in';
  forks.push(Object.assign(f,{kind,l1,l2,fp,tk,steps:[],k:0,t:0,acted:false,x:l1[0],z:l1[1],hd:Math.atan2(l2[0]-l1[0],l2[1]-l1[1])}))});
 if(typeof whSetup==='function'){whSetup(Object.assign({},L,{fp:nose(rp.lSl[5]),l2:P(lb,dk+sg*3.1)}));forks.push(...whForks(L))}
 forks.forEach((f,k)=>forkDriver(f,k));
}
// what a forklift does at a wait step: set a rack down on the first slot, pick one off the last slot, take a rack out of
// its trailer / put one in, or (tfree) let its trailer leave again
function forkAct(f,act){const rl=rackLine,tk=f.tk;
 if(act==='drop'&&rl&&f.rk.g.visible&&slotFree(rl.U[0])){newRack('U',0,RACK_N,0);f.rk.g.visible=false}
 if(act==='pick'&&rl){const r=rackHere(rl.L[5]);if(r){setFull(f.rk.full,r.nFull);f.rk.ret.count=0;f.rk.g.visible=true;dropRack(r)}}
 if(act==='tload'&&tk.n>0){tk.n--;f.rk.ret.count=RACK_N;setFull(f.rk.full,0);f.rk.g.visible=true;truckRacks(tk)}
 if(act==='tput'&&tk.n<TRUCK_N){tk.n++;f.rk.g.visible=false;truckRacks(tk)}
 if(act==='tfree')tk.busy=false}
function updateForklifts(dt){
 const rl=rackLine;forks.forEach((f,k)=>{forkSeat(f,k);if(f.drv){drvRest(f.drv);f.drv.mx.update(dt);drvHands(f)}else if(window.DRIVER_GLB_B64&&!DRV.busy)forkDriver(f,k)});
 if(FK_SEAT&&!forks.includes(FK_SEAT.f)){LDRV.d.B.Head.scale.setScalar(1);FK_SEAT=null} // (the world was rebuilt)
 if(forks.R!==R){forks.R=R;forks.forEach(f=>{if(f.wh)return;f.steps=[];f.k=0;f.t=0;f.acted=false;f.rk.g.visible=f.kind==='in';f.x=f.l1[0];f.z=f.l1[1];resetTruck(f.tk)})} // a new shift
 if(typeof whSim==='function')whSim(dt); // the warehouse forklifts and trailers (warehouse.js)
 for(const f of forks){if(f.wh)continue;updateTruck(f.tk,dt);
  if(f.k>=f.steps.length){f.steps=[];f.k=0;f.t=0;f.acted=false; // parked: is there work?
   const trip=act=>[{go:f.l2},{go:f.fp},{wait:.9,act},{go:f.l2,rev:1},{go:f.l1}];
   // into the trailer: line up with the rack's spot, drive in, pick it up / set it down, back out
   const truck=act=>{const tk=f.tk,k=f.kind==='in'?TRUCK_N-tk.n:TRUCK_N-1-tk.n,s=truckSpot(tk,k);tk.busy=true;
    return [{go:s.a},{go:s.t},{wait:.9,act},{go:s.a,rev:1},{go:f.l1},{wait:0,act:'tfree'}]};
   const tk=f.tk,docked=tk.ph==='docked';
   if(f.kind==='in'){if(!f.rk.g.visible){if(docked&&tk.n>0)f.steps=truck('tload')}else if(rl&&slotFree(rl.U[0]))f.steps=trip('drop')}
   else{if(f.rk.g.visible){if(docked&&tk.n<TRUCK_N)f.steps=truck('tput')}else if(rl&&rackHere(rl.L[5]))f.steps=trip('pick')}}
  const s=f.steps[f.k];
  if(!s){}                                                                                     // idle: nothing to do
  else if(s.wait!==undefined){if(!f.acted){f.acted=true;if(s.act)forkAct(f,s.act)}f.t+=dt;if(f.t>=s.wait){f.t=0;f.k++;f.acted=false}}
  else{const dx=s.go[0]-f.x,dz=s.go[1]-f.z,d=Math.hypot(dx,dz);
   if(d<.02)f.k++;
   else{let want=Math.atan2(dx,dz)+(s.rev?Math.PI:0),da=((want-f.hd)%(Math.PI*2)+Math.PI*3)%(Math.PI*2)-Math.PI;
    if(Math.abs(da)>.03)f.hd+=Math.sign(da)*Math.min(Math.abs(da),2.2*dt);                  // turn on the spot first
    else{f.hd=want;const v=Math.min(d,3.2*dt);f.x+=dx/d*v;f.z+=dz/d*v}}}
  f.g.position.set(f.x,0,f.z);f.g.rotation.y=f.hd;
  f.car.position.y+=((f.rk.g.visible?.4:.12)-f.car.position.y)*Math.min(1,dt*3)}
}

// steel for the overhead cap conveyor
const frameM=mat('#6c7782',{metalness:.5,roughness:.4});
const legM=mat('#3a424b',{metalness:.4});

// ---------- world objects built from layout ----------
let world=new T.Group();scene.add(world);
let stObj=[],colliders=[],conveyors=[],props=[],doses=[]; // doses: washer dose buttons {i,tank,x,z}
function label(){const c=document.createElement('canvas');c.width=512;c.height=150;const t=new T.CanvasTexture(c);t.encoding=T.sRGBEncoding;const sp=new T.Sprite(new T.SpriteMaterial({map:t,depthWrite:false,toneMapped:false}));sp.scale.set(2.6,.76,1);sp.userData={c,t,txt:''};return sp}
function setLabel(sp,name,status,col){name=String(name).replace(/(^|[\s(\-\/])([a-z])/g,(m,a,b)=>a+b.toUpperCase());const key=name+status+col;if(sp.userData.txt===key)return;sp.userData.txt=key;const {c,t}=sp.userData,g=c.getContext('2d');g.clearRect(0,0,512,150);g.fillStyle='#0d0f11e6';g.beginPath();g.roundRect?g.roundRect(6,6,500,138,22):g.rect(6,6,500,138);g.fill();g.lineWidth=8;g.strokeStyle=col;g.stroke();g.fillStyle='#fff';g.textAlign='center';g.font='700 54px Barlow, sans-serif';g.fillText(name,256,68);g.font='600 40px Barlow, sans-serif';g.fillStyle=col;g.fillText(status,256,120);t.needsUpdate=true}
// Which face of an unturned station (SW along x, SD along z) looks at the inside of the loop, never the face its belt
// runs through: [axis, sign], axis 0 = the -x/+x face, 1 = the -z/+z face. Panels and the decapper's bin go there.
// The face is in the station's own (turned) frame; "inside" comes from inN() in layout.js, so it also works where the
// belt snakes (on the real line the decapper's inside is below it, away from the loop's middle).
// Box stations are turned a quarter turn when needed so their belt runs along local z, in and out of the doorways;
// the visual window is turned so its belt runs along local x, between its posts and past the light panel.
function stRot(i){
 if(ST[i].k==='vis'){const n=inN(i);return Math.atan2(n[0],n[1])} // local +z (the inspector's side) faces the walking area; the light panel stays behind the bottles
 const d=beltDir(i);return Math.abs(d[0])>=Math.abs(d[1])?Math.PI/2:0}
function inSide(i){const n=inN(i),r=stRot(i),x=n[0]*Math.cos(r)-n[1]*Math.sin(r),z=n[0]*Math.sin(r)+n[1]*Math.cos(r);
 return Math.abs(x)>=Math.abs(z)?[0,x<0?-1:1]:[1,z<0?-1:1]}

// makeStation(s,i): the machine models are in machines.js
function makeProp(kind,x,z){
 const g=new T.Group();
 if(kind==='hopper'){
  // bulk cap hopper: a steel bin on legs. Caps are loaded here; the overhead conveyor carries them to the capper.
  const steel=M.steel,binM=M.steel.clone();binM.side=T.DoubleSide;
  // Justin (Dec 20 2026): the legs "aren't connected to anything". Now a welded stand: 4 legs from foot plates on the
  // floor up to 3 m, where the bin's sloped walls reach them (the bin is .6 m out at its corners there), a collar of
  // rails round the bin at that height (they bite into its walls), low rails and an X brace on every side. Sizes all
  // differ (legs .12, collar .08, low rails .06, braces .04 / .036) so no two faces lie in one plane.
  const bx3=(w,h,d,x,y,z)=>{const m=new T.Mesh(new T.BoxGeometry(w,h,d),steel);m.position.set(x,y,z);m.castShadow=true;g.add(m);return m};
  for(const lx of[-.6,.6])for(const lz of[-.6,.6]){bx3(.12,3,.12,lx,1.5,lz);bx3(.26,.03,.26,lx,.017,lz)}
  const BH=2.6,BL=Math.hypot(1.2,BH),BA=Math.atan2(BH,1.2);
  for(const s of[-.6,.6]){bx3(1.2,.1,.08,0,2.93,s);bx3(.08,.1,1.2,s,2.93,0);bx3(1.2,.08,.06,0,.3,s);bx3(.06,.08,1.2,s,.3,0);
   for(const d of[1,-1]){const t=d>0?.04:.036;
    bx3(BL,.05,t,0,.3+BH/2,s).rotation.z=d*BA; // X brace on the z = s side
    bx3(t,.05,BL,s,.3+BH/2,0).rotation.x=-d*BA}} // and on the x = s side
  const bin=new T.Mesh(new T.CylinderGeometry(1.05,.3,1.3,4,1,true),binM);bin.rotation.y=Math.PI/4;bin.position.y=2.6;bin.castShadow=true;g.add(bin);
  const fill=new T.Mesh(new T.CylinderGeometry(.95,.3,1.2,4),mat('#eef1f2',{roughness:.8}));fill.rotation.y=Math.PI/4;fill.position.y=2.55;g.add(fill);g.userData.fill=fill; // white caps
  // small stack light like the machines' (render.js): green = enough caps, amber = getting low, red = empty
  {const pole=new T.Mesh(new T.CylinderGeometry(.03,.03,3.3,8),steel);pole.position.set(.95,1.65,.95);g.add(pole);
   g.userData.stack=stackLight(g,.95,3.3,.95,1.1)}
  const lab=label();lab.position.set(0,4.2,0);lab.scale.set(2,.585,1);g.add(lab);g.userData.lab=lab;
  setLabel(lab,'Bulk cap hopper','load caps here','#c9a16a');
  g.position.set(x,0,z);world.add(g);
  return {g,kind,x,z};
 }
 // cap pallet (Justin, Dec 20 2026): a real block pallet (1.25 x 1.05 m: deck, 9 blocks, bottom boards; a pallet jack's
 // forks slide in between the blocks from any side, crew.js) with 4 cap boxes the size of the one he carries (.6 x .5 x .4,
 // people.js u.held), so picking one up never changes its size. render.js hides the ones taken (R.boxes).
 {const wd=mat('#a2783f',{roughness:.9}),wd2=mat('#8d6735',{roughness:.9});
  const add=(w,h,d,m,x,y,z)=>{const o=new T.Mesh(new T.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;g.add(o);return o};
  add(1.25,.03,1.05,wd,0,.135,0);                                                                    // top deck
  for(const bx of[-.55,0,.55])for(const bz of[-.45,0,.45])add(.14,.1,.14,wd2,bx,.07,bz);               // blocks (.02-.12)
  for(const bz of[-.45,0,.45])add(1.25,.02,.14,wd,0,.01,bz);                                          // bottom boards
  const m=mat('#c9a16a');g.userData.boxes=[];
  for(let k=0;k<4;k++){const b=new T.Mesh(new T.BoxGeometry(.6,.5,.4),m);b.position.set((k%2)*.62-.31,.401,Math.floor(k/2)*.44-.22);b.castShadow=true;g.add(b);g.userData.boxes.push(b)}}
 const lab=label();lab.position.set(0,1.7,0);lab.scale.set(2,.585,1);g.add(lab);g.userData.lab=lab;
 setLabel(lab,'Cap pallet','E: grab one','#c9a16a');
 g.position.set(x,0,z);world.add(g);
 return {g,kind,x,z};
}
function buildWorld(){
 // free the old world's GPU memory (a layout change rebuilds everything); shared ones re-upload when next drawn
 scene.remove(world);world.traverse(o=>{if(o.userData.shared)return; /* (the car models: one copy shared by every build, intro.js) */if(o.isInstancedMesh)o.dispose();if(o.geometry)o.geometry.dispose();if(o.material)[].concat(o.material).forEach(m=>{if(m.map)m.map.dispose();m.dispose()})});
 world=new T.Group();scene.add(world);
 buildPath();stObj=[];colliders=[];conveyors=[];props=[];doses=[];anims=[];belts=[];fenceLog=[];
 buildHall(rackPath()); // floor, walls, windows, bay doors, forklift lane, forklifts (pillars become colliders)
 // the bottle belt's footprint (walking, vaulting, the camera). The chain conveyors themselves are drawn by
 // buildBelts() (parts.js) once the machines stand, so their legs stay out of the cabinets.
 segs.forEach(sg=>{if(sg.inW)return;const ax=wx(sg.a[0]),az=wz(sg.a[1]),bx=wx(sg.b[0]),bz=wz(sg.b[1]),m=.42;
  conveyors.push({minx:Math.min(ax,bx)-m,maxx:Math.max(ax,bx)+m,minz:Math.min(az,bz)-m,maxz:Math.max(az,bz)+m})});
 ST.forEach((s,i)=>{const o=makeStation(s,i);world.add(o.g);stObj.push(o);
  const x=o.cx,z=o.cz;colliders.push({minx:x-o.hw,maxx:x+o.hw,minz:z-o.hd,maxz:z+o.hd,st:i});
  if(o.binAt){const bx=x+o.binAt[0],bz=z+o.binAt[1];colliders.push({minx:bx-.65,maxx:bx+.65,minz:bz-.65,maxz:bz+.65,bin:i})}});
 buildBelts();   // stainless chain conveyors in photo-eye sections (parts.js)
 buildRackLine();
 buildStairs(); // crossover stairs (plant.js): by the reject lane, and a second at the sniffer's U; before the hopper picks its spot
 const c=loopCentre(),cx=wx(c[0]),cz=wz(c[1]);
 // bulk cap hopper and cap pallet (Justin, Dec 2026): on the floor right next to the filler, on its far side (behind it,
 // outside the loop), toward where the filler's outfeed heads on to the capper and the load robot. Hopper close to the filler's outfeed
 // end, pallet beside it farther out on the floor; the first spot (of a few tried) that is clear of machines and belts
 // with room to walk round both. The overhead conveyor runs from the hopper up and over to the capper.
 {const fo=stObj[IX.fill],fn=inN(IX.fill),fd=beltDir(IX.fill),kp=stObj[IX.cap].g.position;
  const free=(x,z)=>{const m=1.2+.95,b=HALL.pb;return x-1.2>b.x0&&x+1.2<b.x1&&z-1.2>b.z0&&z+1.2<b.z1&&
   !colliders.concat(conveyors).some(q=>x+m>q.minx&&x-m<q.maxx&&z+m>q.minz&&z-m<q.maxz)};
  // Justin (Dec 2026): mirrored to the far side, behind the filler (outside the loop), out of the walking path. Only if
  // there's no clear spot there does it fall back to the inside.
  let hp=null,cp=null;
  for(const sd of[-1,1])for(const out of[3.9,4.6,5.4,6.4])for(const al of[1.6,.6,2.6,-.4,3.6]){if(hp)break;
   const n=[fn[0]*sd,fn[1]*sd],h=[fo.cx+n[0]*out+fd[0]*al,fo.cz+n[1]*out+fd[1]*al];
   // pallet: beside the hopper on the front entrance (punch clock) side first (Justin, Dec 19 2026: "on the right side of
   // the hopper looking at the filler from outside, closer to the punch clock side"), then the other side, then farther out
   const fr=HALL.front,ts=fr&&((fr.x-h[0])*fd[0]+(fr.z-h[1])*fd[1])<0?-1:1;
   for(const p of[[h[0]+fd[0]*ts*2.8,h[1]+fd[1]*ts*2.8],[h[0]-fd[0]*ts*2.8,h[1]-fd[1]*ts*2.8],[h[0]+n[0]*2.8,h[1]+n[1]*2.8]])
    if(free(...h)&&free(...p)){hp=h;cp=p;break}}
  if(!hp){hp=[fo.cx-fn[0]*4,fo.cz-fn[1]*4];cp=[hp[0]-fd[0]*2.8,hp[1]-fd[1]*2.8]} // nothing clear: the default spot
  props=[makeProp('hopper',...hp),makeProp('caps',...cp)];
  buildCapFeed(hp[0],hp[1],kp.x,kp.z,ST[IX.cap].h)}
 // washer dose buttons, in world space
 stObj.forEach((o,i)=>{if(!o.dose)return;o.g.updateMatrixWorld(true);const v=o.dose.clone().applyMatrix4(o.g.matrixWorld);
  doses.push({i,tank:ST[i].k==='chem'?'chemW':'chemR',x:v.x,z:v.z})});
 props.forEach(p=>{const r=p.kind==='caps'?.75:1.2;colliders.push({minx:p.x-r,maxx:p.x+r,minz:p.z-r,maxz:p.z+r,pal:p.kind==='caps'})}); // (the pallet is 1.25 x 1.05 now; pal: crew.js's pallet jack drives into it)
 buildRBin();
 buildPlant();     // overhead pipes and dock-wall racks (plant.js); no stairs, platform or floor clutter (Justin)
 buildRackStacks(); // stacks of full racks along the walls, clear of everything above (parts.js)
 drawMaps();
 placePlayer(cx,cz,false);
 if(typeof mergeWorld==='function')mergeWorld(); // the parts that just stand there baked into a few big meshes (merge.js); keep this last
}

// ---------- reject bucket beside the kickout lane ----------
// Justin (Dec 19 2026): spilled reject jugs you pick up go in a bucket right beside the reject lane, on its right side
// (standing at the lane's stopper end looking back at the belt: the lane's +x). RBIN (game.js) jugs fill it; past
// that jugs pile on the floor round it until somebody empties it (E). rbinAt = {x,z,r}.
let rbinAt=null;
function buildRBin(){rbinAt=null;const o=stObj[IX.rej];if(!o||!o.lane)return;
 // Justin (same day): a square tote, a third bigger than the first round bucket (1.0 m across -> 1.33 m), tucked
 // into the corner between the lane and the main belt (the smallest distance along the lane that's clear).
 const R0=.665,H=1.0,v=new T.Vector3();let at=null;
 // (the lane's own footprint runs .8 m either side of it, so the tote stands just past that)
 const free=(x,z)=>{const m=R0+.06;return !colliders.concat(conveyors).some(c=>!c.walk&&x+m>c.minx&&x-m<c.maxx&&z+m>c.minz&&z-m<c.maxz)};
 for(const sx of[1,-1]){for(const lz of[.2,.35,.5,.65,.8,1,1.2,1.5,1.9])for(const lx of[1.5,1.65,1.85]){v.set(sx*lx,0,lz).applyMatrix4(o.lane);if(free(v.x,v.z)){at=[v.x,v.z];break}}if(at)break}
 if(!at)return;
 const g=new T.Group();g.position.set(at[0],0,at[1]);world.add(g);
 {const a=new T.Vector3(0,0,0).applyMatrix4(o.lane),b=new T.Vector3(0,0,1).applyMatrix4(o.lane);g.rotation.y=Math.atan2(b.x-a.x,b.z-a.z)} // square to the lane
 const binM=mat('#2f6fb8',{roughness:.55}),rimM=mat('#24589a',{roughness:.5}),W=R0*2,TK=.04;
 binM.side=T.DoubleSide;
 for(const [x,z,w,d] of[[0,R0-TK/2,W,TK],[0,-R0+TK/2,W,TK],[R0-TK/2,0,TK,W],[-R0+TK/2,0,TK,W]]){const s=new T.Mesh(new T.BoxGeometry(w,H,d),binM);s.position.set(x,H/2+.12,z);s.castShadow=true;g.add(s)} // walls on a pallet base
 {const b=new T.Mesh(new T.BoxGeometry(W-.02,.04,W-.02),rimM);b.position.y=.14;g.add(b)} // floor of the tote
 for(const s of[-1,1])for(const t of[-1,0,1]){const f=new T.Mesh(new T.BoxGeometry(.12,.12,.12),rimM);f.position.set(s*(R0-.08),.06,t*(R0-.08));g.add(f)} // feet
 for(const [x,z,w,d] of[[0,R0,W+.06,.07],[0,-R0,W+.06,.07],[R0,0,.07,W+.06],[-R0,0,.07,W+.06]]){const r=new T.Mesh(new T.BoxGeometry(w,.06,d),rimM);r.position.set(x,H+.12,z);g.add(r)} // top rim
 {const c=document.createElement('canvas');c.width=256;c.height=64;const x=c.getContext('2d');x.fillStyle='#f2f2f2';x.fillRect(0,0,256,64);x.fillStyle='#1d1d1d';x.font='bold 34px Arial';x.textAlign='center';x.fillText('REJECTS',128,45);
  const t=new T.CanvasTexture(c),lm=new T.MeshStandardMaterial({map:t,roughness:.7});
  for(const s of[-1,1]){const lab=new T.Mesh(new T.PlaneGeometry(.6,.15),lm);lab.position.set(s*(R0+.004),.68,0);lab.rotation.y=s*Math.PI/2;g.add(lab)}} // on both sides along the lane
 aoDecal(g,W+.2,W+.2,0,0);
 // the jugs in it: lying in layers of 6 (two rows of 3), a slow heap; any past RBIN lie on the floor round it
 const IN=[],OUT=[],rs=(()=>{let s=11;return()=>{s=(s*16807)%2147483647;return(s-1)/2147483646}})();
 // a jug lying on its side, centred on (x,y,z), turned yaw (its own mesh runs bottom-up from y 0, so it sits in a pivot)
 const lying=(x,y,z,yaw,s)=>{const p=new T.Group();p.position.set(x,y,z);p.rotation.set(0,yaw,Math.PI/2,'YXZ');p.scale.setScalar(s);
  const m=new T.Mesh(bGeo,bMat.e);m.position.y=-.3;m.castShadow=true;p.add(m);p.visible=false;g.add(p);return p};
 for(let k=0;k<RBIN;k++){const L=Math.floor(k/6),j=k%6,row=j>2?1:0,c=j%3,turn=L%2;
  const u=(c-1)*.36+(rs()-.5)*.04,w=(row?.3:-.3)+(rs()-.5)*.04,y=.33+L*.3;
  IN.push(turn?lying(w,y,u,(row?0:Math.PI)+(rs()-.5)*.2,.95):lying(u,y,w,(row?Math.PI/2:-Math.PI/2)+(rs()-.5)*.2,.95))} // each layer crosswise to the one under it
 for(let k=0;k<10;k++){const a=k*2.4+rs(),r=R0+.55+rs()*.4;OUT.push(lying(Math.cos(a)*r,.16,Math.sin(a)*r,rs()*6.3,1))}
 g.updateMatrixWorld(true);{const bx=new T.Box3().setFromCenterAndSize(new T.Vector3(0,.5,0),new T.Vector3(W,1,W)).applyMatrix4(g.matrixWorld);
  colliders.push({minx:bx.min.x,maxx:bx.max.x,minz:bx.min.z,maxz:bx.max.z})}
 const nn=inN(IX.rej);rbinAt={x:at[0],z:at[1],r:R0,spot:[at[0]+nn[0]*(R0+.55),at[1]+nn[1]*(R0+.55)]}; // spot: where the crew stand to empty it
 anims.push(()=>{if(!R)return;const n=R.rbin,f=Math.min(n,RBIN);IN.forEach((m,k)=>m.visible=k<f);OUT.forEach((m,k)=>m.visible=k<n-RBIN)})}

// ---------- rack conveyor + racks ----------
// A roller conveyor (rackPath in layout.js): infeed leg from the forklift lane, 90 degree turn, a straightaway past the
// unload robot and the load robot, then another 90 degree turn out to the lane. Racks (from Justin's photos) are black
// plastic, a pallet base and front/back plates with round holes, 4 bottles wide x 5 high x 2 deep (40 bottles), lying
// on their sides, necks toward the robots.
// Racks queue in slots (rp.uSl / rp.lSl, Justin): 6 on the unload side, 6 on the load side. A rack moves on only when
// the slot ahead is empty (a slot counts as empty once the rack that left it is 1.8 m clear), so racks go round the
// 90 degree turns one at a time. The unload robot empties the rack on the last unload slot; once empty it rolls down to
// the first load slot. The load robot fills the rack on load slot 2; once full it moves on toward the forklift pick-up.
// The robot arms move the bottles (robotPass, called from the robot cycle in render.js, which game.js runs every sim
// step). A rack leaves a robot only once it is done (empty / full) AND the arm is back out of it (armClear).
// Every shift starts with a fresh set: 6 racks of returns and one empty rack at the load robot.
// Justin (Dec 2026): a rack has 20 holes (4 wide x 5 high), each two bottles deep: 40 bottles. The robot heads work
// a hole in two passes: the LOAD robot puts the back bottle in first, then the front one. The UNLOAD robot always
// grabs from the front: after it pulls the front bottle out of a hole, the back bottle slides forward (racks are
// sloped), and the next pass takes that one from the front too. A head pass covers 4 holes x 2 rows (8 bottles):
// rows 0-1, rows 2-3, row 4, two passes each (PASSES = load order, UPASSES = unload, all front).
// Back = away from the robots (local +z).
// HOLE (Dec 2026 clipping fix): hole pitch across and up, the same as the robot head's 4x2 grid (.35 m), so the jugs the
// head carries line up with the holes exactly and never touch a wall or shelf. FRONT_Z: the front jug's middle; its
// neck sticks out .07 m past the rack face, which is where the head's rings take hold of it (the head never goes in).
const HOLE=.35,HOLE_Y0=.152+HOLE/2,FRONT_Z=-.365;
const RACK_TOP=.35,RACK_W=4*HOLE+.06,RACK_D=1.1,RACK_N=40;
// RACK_V: conveyor top speed, map units/s (2 m/s); RACK_A: how fast a rack speeds up and slows down (map units/s^2), so
// racks ease into and out of every slot instead of starting and stopping dead
const RACK_V=55,RACK_A=120; // (line timing batch, Dec 18 2026: was 40 / 70; rack changes now fit in the arm's trip to the belt)
const PASSES=[[0,1,1],[0,1,0],[2,3,1],[2,3,0],[4,4,1],[4,4,0]]; // [row a, row b, back?] for each head pass, in order
const UPASSES=PASSES.map(([a,b])=>[a,b,0]);                       // unload: always the front (the back bottle slides forward)
const rackFrameM=mat('#141619',{roughness:.62,metalness:.25});
// a jug lying in a hole, neck to the front (-z), .85 scale so 2 fit one behind the other in the 1.1 m deep rack; its cap
const jugLieG=(()=>{const g=new T.LatheGeometry([[0,0],[.155,0],[.155,.14],[.148,.16],[.155,.18],[.155,.3],[.148,.32],[.155,.34],[.155,.42],[.1,.5],[.045,.54],[.045,.6],[0,.6]].map(p=>new T.Vector2(p[0]*1.05,p[1])),16);
 g.translate(0,-.3,0);g.scale(.85,.85,.85);g.rotateX(-Math.PI/2);return g})();
const capLieG=(()=>{const g=new T.CylinderGeometry(.055,.055,.06,12);g.translate(0,.32,0);g.scale(.85,.85,.85);g.rotateX(-Math.PI/2);return g})();
// merge [geometry, matrix] pairs into one geometry (one draw call)
function mergeGeos(list){const P=[],N=[],U=[],I=[];let off=0;
 for(const [g0,m] of list){const g=g0.clone();g.applyMatrix4(m);const p=g.attributes.position,n=g.attributes.normal,u=g.attributes.uv;
  for(let k=0;k<p.count;k++){P.push(p.getX(k),p.getY(k),p.getZ(k));N.push(n.getX(k),n.getY(k),n.getZ(k));U.push(u?u.getX(k):0,u?u.getY(k):0)}
  if(g.index)for(let k=0;k<g.index.count;k++)I.push(g.index.getX(k)+off);else for(let k=0;k<p.count;k++)I.push(k+off);
  off+=p.count;g.dispose()}
 const o=new T.BufferGeometry();o.setAttribute('position',new T.Float32BufferAttribute(P,3));o.setAttribute('normal',new T.Float32BufferAttribute(N,3));
 o.setAttribute('uv',new T.Float32BufferAttribute(U,2));o.setIndex(I);return o}
// The rack itself (Justin, Dec 2026: real 3D, not flat plates): a pallet base, 6 shelves and 5 upright walls making a
// 4 x 5 grid of cells that run the full depth (two jugs deep), a round rim at the front and back of every cell, corner
// posts. One merged geometry, shared by every rack (line, forklifts, wall stacks).
const RACK_H=.152+5*HOLE+.018;
const rackShellG=(()=>{const L=[],tm=(x,y,z)=>new T.Matrix4().makeTranslation(x,y,z),D=1.1,UH=.152+5*HOLE-.14;
 L.push([new T.BoxGeometry(RACK_W,.14,D),tm(0,.07,0)]);
 for(let k=0;k<6;k++)L.push([new T.BoxGeometry(RACK_W-.04,.024,D),tm(0,.152+k*HOLE,0)]);
 for(let k=0;k<5;k++){const x=(k-2)*HOLE,outer=k===0||k===4;L.push([new T.BoxGeometry(outer?.03:.016,UH,outer?D:D-.08),tm(x,.14+UH/2,0)])}
 const ring=new T.TorusGeometry(.15,.012,4,14); // fits inside the hole (.163 to the shelf), jugs (.138) pass through it
 for(let r=0;r<5;r++)for(let c=0;c<4;c++)for(const z of[-D/2+.012,D/2-.012])L.push([ring,tm((c-1.5)*HOLE,HOLE_Y0+r*HOLE,z)]);
 for(const x of[-1,1])for(const z of[-1,1])L.push([new T.BoxGeometry(.06,RACK_H,.06),tm(x*2*HOLE,RACK_H/2,z*(D/2-.03))]);
 const g=mergeGeos(L);L.forEach(([q])=>q.dispose());return g})();
const rackRetM=new T.MeshPhysicalMaterial({color:'#9cc6ee',transparent:true,opacity:.55,roughness:.08,clearcoat:1,depthWrite:false}),rackFullM=new T.MeshPhysicalMaterial({color:'#2a78dc',transparent:true,opacity:.85,roughness:.08,clearcoat:1});
// rackSlots: bottle spots in load order (filled first .. last); a full count shows the first N. rackSlotsR: spots in
// unload order, reversed; a returns count shows its first N, so the first ones taken out are the last in that list.
const passSize=PASSES.map(p=>(p[0]===p[1]?1:2)*4);
const spotsOf=passes=>{const m=new T.Matrix4(),out=[];for(const [a,b,back] of passes)for(let row=a;row<=b;row++)for(let col=0;col<4;col++){
  m.makeTranslation((col-1.5)*HOLE,HOLE_Y0+row*HOLE,back?.27:FRONT_Z);out.push(m.clone())}return out};
const rackSlots=spotsOf(PASSES),rackSlotsR=spotsOf(UPASSES).reverse();
const rackPocketG=new T.BoxGeometry(.36,.08,RACK_D+.01),rackPocketM=mat('#060708');
// RACK_MOTORS (rebuilt by buildRackLine): every gear motor on the rack conveyor, {id ('in0','in1','s0'..'s4','out0',
// 'out1','turn1','turn2'), side ('in'|'straight'|'out'|'turn'), x, z, y (world, the motor's gearbox), yaw, g (its
// gearMotor group), mount (the group with its plate), seg {id, u0, u1 (the stretch of conveyor it drives, map units
// along it like rack.s / rp.uSl), slots ['U0','U1',...]}}. RACK_STOP: seg ids whose motor is down (mg-motor.js): a
// rack inside that stretch doesn't roll (the ones behind queue as usual).
let RACK_MOTORS=[];const RACK_STOP=new Set();
const rackStopped=s=>RACK_STOP.size>0&&RACK_MOTORS.some(m=>RACK_STOP.has(m.id)&&s>=m.seg.u0-1e-6&&s<=m.seg.u1+1e-6);
let rackLine=null; // {rp, rot, list: racks, U: 6 slots, L: 6 slots, R: the shift these racks belong to}
// the returns left in a rack on the line, hole by hole: a hole with 2 bottles shows front + back; with 1 the bottle is in
// front (the back one slid forward after the front one was pulled, animated over SLIDE seconds: r.slide)
const SLIDE=.5,_rm=new T.Matrix4();
function layoutRet(r){
 const key=r.nRet+(r.slide?'s'+r.slide.t.toFixed(2):'');if(r.retKey===key)return;r.retKey=key;
 let t=RACK_N-r.nRet,k=0;
 const put=(row,col,z)=>{_rm.makeTranslation((col-1.5)*HOLE,HOLE_Y0+row*HOLE,z);r.ret.setMatrixAt(k++,_rm)};
 for(const rows of[[0,1],[2,3],[4]]){const h=rows.length*4,tg=Math.max(0,Math.min(t,2*h));t-=tg;
  rows.forEach((row,ri)=>{for(let col=0;col<4;col++){const j=ri*4+col,n=tg>=h?(j<tg-h?0:1):(j<tg?1:2);
   if(n===2){put(row,col,.27);put(row,col,FRONT_Z)}
   else if(n===1){let z=FRONT_Z;if(r.slide&&r.slide.rows===rows[0]){const f=Math.min(1,r.slide.t/SLIDE);z=.27+(FRONT_Z-.27)*f*f*(3-2*f)}put(row,col,z)}}})}
 r.ret.count=k;r.ret.instanceMatrix.needsUpdate=true}
function rackModel(){
 const g=new T.Group(),add=(geo,m,x,y,z,sh)=>{const o=new T.Mesh(geo,m);o.position.set(x,y,z);o.castShadow=!!sh;o.receiveShadow=true;g.add(o);return o};
 add(rackShellG,rackFrameM,0,0,0,1);for(const x of[-.34,.34])add(rackPocketG,rackPocketM,x,.06,0); // the rack, fork pockets in its base
 const im=(geo,m,sl)=>{const o=new T.InstancedMesh(geo,m,RACK_N);sl.forEach((s,k)=>o.setMatrixAt(k,s));o.count=0;g.add(o);return o};
 const full=im(jugLieG,rackFullM,rackSlots);full.userData.caps=im(capLieG,bMat.cap,rackSlots); // full jugs carry white caps
 return {g,ret:im(jugLieG,rackRetM,rackSlotsR),full}}
const setFull=(m,n)=>{m.count=n;m.userData.caps.count=n};
// the head pass the robot is on: done = bottles handled in this rack so far -> {k: pass index, left: bottles left in it}
function passAt(done){let c=0;for(let k=0;k<PASSES.length;k++){c+=passSize[k];if(done<c)return {k,left:c-done}}return null}
// the rack a robot works on (sitting on its slot), or null
const robotRack=load=>rackLine?rackHere(load?rackLine.L[2]:rackLine.U[5]):null;
// where the robot's next pass goes: world height of the rows' middle and whether it's the back layer (render.js aims the head)
// where the head sits for pass k (u = the arm's userData: u.lo / u.hi = bottles on its lower / upper half):
// hb = the rack row its lower half lines up with (the upper half is at hb+1), half = which half grabs / lets go.
// The head always lines up with real rows (Justin, Dec 2026). Rows 0-3: both halves, two rows at a time. Top row (4):
// - UNLOAD: the head first sits on rows 3-4 and the upper half grabs row 4's front bottles (row 3 is already empty),
//   then it moves up one row so its upper half is above the rack and the lower half grabs the ones that slid forward.
// - LOAD (the same in reverse): upper half above the rack, the lower half fills row 4 (back); then it moves down one
//   row, so the empty lower half sits at row 3 and the upper half fills row 4 (front).
function headPlan(load,k,u){
 if(k<4)return {hb:PASSES[k][0],half:'both'};
 if(load)return u.lo>0?{hb:4,half:'lo'}:{hb:3,half:'hi'};
 return u.hi<4?{hb:3,half:'hi'}:{hb:4,half:'lo'}}
function robotTarget(load,u){const r=robotRack(load),done=r?(load?r.nFull:RACK_N-r.nRet):0,p=passAt(done)||{k:0},h=headPlan(load,p.k,u);
 return {y:RACK_TOP+HOLE_Y0+(h.hb+.5)*HOLE}}
// the head slid into the rack: take out (unload) or put in (load) one pass worth, from / into the half headPlan says.
// Unload: after the pass that pulled the front bottles off a set of holes, the back ones slide forward.
function robotPass(load,u){const r=robotRack(load);if(!r)return;
 const p=passAt(load?r.nFull:RACK_N-r.nRet);if(!p)return;
 const h=headPlan(load,p.k,u),halves=h.half==='both'?['lo','hi']:[h.half];let n=0;
 for(const f of halves){const m=Math.min(load?u[f]:4-u[f],p.left-n);u[f]+=load?-m:m;n+=m}
 // load: the head lets go of the jugs right where a front jug sits; on a back pass they then roll back into the back of
 // their holes (racks are sloped), over SLIDE seconds, so nothing jumps
 if(load){if(n&&PASSES[p.k][2])r.fslide={k0:r.nFull,n,t:0};r.nFull+=n;return}
 r.nRet-=n;
 if(n&&n===p.left&&p.k%2===0)r.slide={rows:UPASSES[p.k][0],t:0}} // first pass on these holes done: the back bottles roll forward
// can the rack at a robot leave? Only once the arm has pulled the bottles out, lifted them, turned the head back and
// started its swing away to the belt (Justin, Dec 2026), or while it's parked over the belt waiting for a rack
// (render.js ARM_STEPS: ARM_AWAY = the swing to the belt)
// (or while it waits up at A for the next rack, render.js robotCycle step 1: clear of the rack's face)
function armClear(load){const o=stObj.find(s=>s.arm&&s.arm.userData.load===load),c=o&&o.arm.userData.cy;return !c||c.k>=ARM_AWAY||(c.k<=1&&c.t===0)}
const slotU=(q,k)=>q==='U'?rackLine.rp.uSl[k]:rackLine.rp.lSl[k];
// Nothing runs into anything (Justin, Dec 21 2026, forklift role: "I pick the rack up ... the rack behind it just moves
// right into it ... every object needs to be stationary by itself"). RACK_HOLD: boxes something else occupies over the
// rack conveyor, set each frame by the player's forklift (fkplay.js: its truck and the rack on its forks),
// {x, z, hw, hd (half width / half depth, m), yaw (three.js rotation.y; hd runs along it), id}. Fill it in place
// (RACK_HOLD.length=0, push): nothing else clears it. A loaded warehouse forklift's whole footprint (rack on its forks
// included) counts too. A slot counts as taken while any of those boxes overlaps a rack standing on it, and a rolling
// rack stops short of one (rackBlocked). Only footprints are tested: an empty truck's forks in a rack's pockets don't block.
const RACK_HOLD=[];
const rackBox=(s,m=0)=>{const p=rackAt(rackLine.rp,s),r=rackLine.rot;return {t:'b',c:[wx(p[0]),wz(p[1])],u:[Math.sin(r),Math.cos(r)],hl:RACK_D/2+m,hw:RACK_W/2+m}};
function rackBlockers(){const o=[];
 for(const h of RACK_HOLD)if(h)o.push({t:'b',c:[h.x,h.z],u:[Math.sin(h.yaw||0),Math.cos(h.yaw||0)],hl:h.hd,hw:h.hw,id:h.id});
 // (whPose's nose stops at WHF_F; the rack on the forks reaches 1.8 + RACK_D/2 ahead of the truck's middle)
 if(typeof whPose==='function')for(const f of forks)if(f.wh&&f.load&&f.x!=null){const b=whPose(f.x,f.z,f.hd),e=Math.max(0,1.8+RACK_D/2-WHF_F)/2;
  b.c=[b.c[0]+b.u[0]*e,b.c[1]+b.u[1]*e];b.hl+=e;b.id='fork'+f.id;o.push(b)}
 return o}
const rackHitAny=(b,bl)=>bl.some(o=>whHit(b,o));
const slotHeld=sl=>{if(!sl||sl.q==null||!rackLine)return false;const bl=rackBlockers();return bl.length>0&&rackHitAny(rackBox(slotU(sl.q,sl.k),.05),bl)};
const slotFree=sl=>!sl.r&&!sl.out&&!slotHeld(sl);               // nothing assigned to it, nothing still leaving it, nothing standing over it
const rackHere=sl=>sl.r&&sl.r.s===sl.r.tgt?sl.r:null;            // the rack sitting on a slot (arrived)
function newRack(q,k,nRet,nFull){const m=rackModel();m.g.rotation.y=rackLine.rot;world.add(m.g);
 const r={g:m.g,ret:m.ret,full:m.full,nRet,nFull,q,k,s:slotU(q,k),tgt:slotU(q,k),leave:null};rackLine[q][k].r=r;rackLine.list.push(r);placeRack(r);return r}
// A slot counts as free again once the rack leaving it is far enough away: 1.8 m at the forklift slots and the 90 degree
// turn tables (racks take the turns one at a time, Justin), but on the straight past the robots the next rack may follow
// as soon as the leaving one is .45 m on its way (both run the same way along the same line, so they keep apart).
const RACK_STRAIGHT={U:[3,4,5],L:[0,1,2,3]};
function moveRack(r,q,k){const old=rackLine[r.q][r.k];old.r=null;old.out=r;r.leave={sl:old,s0:r.s,need:RACK_STRAIGHT[r.q].includes(r.k)?9:36};r.q=q;r.k=k;r.tgt=slotU(q,k);rackLine[q][k].r=r}
function dropRack(r){world.remove(r.g);const sl=rackLine[r.q][r.k];if(sl.r===r)sl.r=null;if(r.leave)r.leave.sl.out=null;rackLine.list.splice(rackLine.list.indexOf(r),1)}
function placeRack(r){const p=rackAt(rackLine.rp,r.s);r.g.position.set(wx(p[0]),RACK_TOP,wz(p[1]));layoutRet(r);setFull(r.full,r.nFull);
 // full jugs rolling from the front of their holes to the back (r.fslide, robotPass)
 const fs=r.fslide;if(fs){const f=Math.min(1,fs.t/SLIDE),z=fs.t>=SLIDE?.27:FRONT_Z+(.27-FRONT_Z)*f*f*(3-2*f);
  for(let k=fs.k0;k<fs.k0+fs.n;k++){_rm.copy(rackSlots[k]);_rm.elements[14]=z;r.full.setMatrixAt(k,_rm);r.full.userData.caps.setMatrixAt(k,_rm)}
  r.full.instanceMatrix.needsUpdate=true;r.full.userData.caps.instanceMatrix.needsUpdate=true;if(fs.t>=SLIDE)r.fslide=null}}
function resetRacks(){const rl=rackLine;rl.list.forEach(r=>world.remove(r.g));rl.list=[];
 rl.U=[...Array(6)].map((_,k)=>({r:null,out:null,q:'U',k}));rl.L=[...Array(6)].map((_,k)=>({r:null,out:null,q:'L',k}));
 for(let k=0;k<6;k++)newRack('U',k,RACK_N,0);newRack('L',2,0,0);rl.R=R;
 stObj.forEach(o=>{if(o.arm){const u=o.arm.userData;u.cy=null;u.n=u.lo=u.hi=0}}); // robot arms start over too
 if(R)R.pickWait=0}
// runs every sim step (game.js), so racks, arms and forklifts stand still until clock-in
function updateRacks(dt){
 const rl=rackLine;if(!rl)return;
 if(rl.R!==R)resetRacks();                                        // a new shift: fresh racks
 // roll: each rack speeds up gently, runs at RACK_V and slows down to stop exactly on its slot (no snapping)
 const bl=rackBlockers();
 for(const r of rl.list){const d=r.tgt-r.s,ad=Math.abs(d);r.v=r.v||0;
  if(ad>0&&rackStopped(r.s))r.v=0;else{const vm=Math.min(RACK_V,Math.sqrt(2*RACK_A*ad));r.v=Math.min(vm,r.v+RACK_A*dt);const st=r.v*dt;
   const ns=ad<=Math.max(st,1e-3)?r.tgt:r.s+Math.sign(d)*st;
   // never into a truck or the rack on its forks (nor into another rack on the line): stop short and wait; a rack
   // already touching one (just set down) may still roll away from it
   if(ad>0&&(bl.length&&rackHitAny(rackBox(ns,.05),bl)&&!rackHitAny(rackBox(r.s,.05),bl)||rl.list.some(q=>q!==r&&whHit(rackBox(ns),rackBox(q.s))&&!whHit(rackBox(r.s),rackBox(q.s)))))r.v=0;
   else{r.s=ns;if(ns===r.tgt)r.v=0}}
  if(r.leave&&(Math.abs(r.s-r.leave.s0)>=r.leave.need||r.s===r.tgt)){r.leave.sl.out=null;r.leave=null}
  if(r.slide){r.slide.t+=dt;if(r.slide.t>=SLIDE)r.slide=null}
  if(r.fslide)r.fslide.t+=dt}
 // queues, front first: a rack moves on only into an empty slot. The robots' racks wait until they're done AND the
 // arm is back out of them (Justin: the unload rack must not move until every bottle is out)
 // Jam guard: bottles rejected along the line never come back, so empty racks can pile up on the load side until the
 // unload robot's empty rack has nowhere to go (and the line runs dry). Then, if the load arm is idle with an empty
 // head, the load rack ships part-full to make room.
 let r=rackHere(rl.U[5]);
 const la=stObj.find(o=>o.arm&&o.arm.userData.load),lu=la&&la.arm.userData,
  stuck=!!r&&r.nRet<=0&&!slotFree(rl.L[0])&&!!lu&&lu.n===0&&(!lu.cy||lu.cy.k===ARM_BELT);
 for(let k=4;k>=0;k--){const q=rackHere(rl.L[k]);if(q&&slotFree(rl.L[k+1])&&(k!==2||((q.nFull>=RACK_N||stuck)&&!q.fslide&&armClear(true))))moveRack(q,'L',k+1)}if(r&&r.nRet<=0&&!r.slide&&armClear(false)&&slotFree(rl.L[0]))moveRack(r,'L',0);  // empty: roll down to the load side
 for(let k=4;k>=0;k--){const q=rackHere(rl.U[k]);if(q&&slotFree(rl.U[k+1]))moveRack(q,'U',k+1)}
 rl.list.forEach(placeRack)}
function buildRackLine(){
 const rp=rackPath(),rot=Math.atan2(rp.n[0],rp.n[1]);rackLine={rp,rot,list:[],U:[],L:[]};resetRacks();
 // Looks like Justin's photos: separate roller sections on legs, each with its own small grey gear motor on the outside;
 // at each 90 degree turn a square transfer table (rollers one way, chain strips the other way) with a bigger motor and
 // yellow end bumpers. A pusher frame stands beside the unload robot's rack.
 const W=1.9,H=19,T1=rp.inL,T2=rp.t2S,rl=[],m4=new T.Matrix4(),q=new T.Quaternion(),one=new T.Vector3(1,1,1),Yv=new T.Vector3(0,1,0);
 const P=u=>{const p=rackAt(rp,u);return [wx(p[0]),wz(p[1])]},dirAt=u=>u<=T1?rp.n.map(v=>-v):u<=T2?rp.d:rp.n,K=kit(world);
 const roller=(x,z,dir)=>{q.setFromEuler(new T.Euler(Math.PI/2,Math.atan2(-dir[1],dir[0]),0,'YXZ'));rl.push(m4.compose(new T.Vector3(x,RACK_TOP-.05,z),q,one).clone())};
 for(let u=2;u<=rp.end-2;u+=3.4){if(Math.abs(u-T1)<H||Math.abs(u-T2)<H)continue;const [x,z]=P(u);roller(x,z,dirAt(u))}
 // straight sections (about one slot long each): side rails, legs; gear motors on the outside
 // (Justin, Dec 21 2026: "all these motors ... they're not actually touching ... on the straightaway there's probably
 // 15 of them, we only need like maybe 5, and on the sides there's 3, let's do just 2, take away the one that's closest
 // to where the forklifts pick the racks up"). Each motor now drives a run of sections (its seg): 5 spread along the
 // straight past the robots, 2 on each leg (none on the leg section at the forklift end: the drop on the infeed leg,
 // the pick-up on the outfeed leg), and each sits on a roller's shaft: a steel mounting plate bolted to the side rail,
 // the gearbox flat against it, the roller's drive shaft through the rail into it (no air gap).
 const outSide=u=>u<=T1?rp.d.map(v=>-v):u<=T2?rp.n:rp.d; // which side the motors hang on
 const sl=(u0,u1,last)=>[...rp.uSl.map((u,k)=>['U'+k,u]),...rp.lSl.map((u,k)=>['L'+k,u])].filter(([,u])=>u>=u0&&(last?u<=u1+1e-6:u<u1)).map(q=>q[0]);
 const motor=(u,o,side,id,u0,u1,last)=>{const um=2+3.4*Math.round((u-2)/3.4),[x,z]=P(um),g=new T.Group();g.position.set(x,0,z);g.rotation.y=Math.atan2(o[0],o[1]);world.add(g);const F=kit(g),y=RACK_TOP-.05;
  F.box(.34,.27,.035,M.dark,0,y-.02,.995);                                                        // mounting plate on the rail's outer face
  for(const bx of[-.135,.135])for(const by of[-.1,.07])F.box(.035,.035,.02,M.steel,bx,y+by,1.02); // its bolts
  F.cyl(.028,.15,M.steel,0,y,.92).rotation.x=Math.PI/2;                                           // the roller's drive shaft, through the rail
  const mg=gearMotor(g,0,y,1.1,0);
  RACK_MOTORS.push({id,side,x:x+o[0]*1.1,z:z+o[1]*1.1,y,yaw:g.rotation.y,g:mg,mount:g,seg:{id,u0,u1,slots:sl(u0,u1,last)}})};
 RACK_MOTORS=[];
 for(const [u0,u1,side,m0] of[[0,T1-H,'in',2],[T1+H,T2-H,'straight',5],[T2+H,rp.end,'out',2]]){const n=Math.max(1,Math.round((u1-u0)/RACK_P)),ab=k=>[u0+(u1-u0)*k/n,u0+(u1-u0)*(k+1)/n];
  for(let k=0;k<n;k++){const [a,b]=ab(k),[ax,az]=P(a+.4),[bx,bz]=P(b-.4),len=Math.hypot(bx-ax,bz-az),ang=Math.atan2(-(bz-az),bx-ax),d=dirAt((a+b)/2);
   for(const sd of[-1,1]){const r=K.box(len,.16,.07,M.galv,(ax+bx)/2,RACK_TOP-.12,(az+bz)/2);r.rotation.y=ang;r.translateZ(sd*W/2)}
   for(const t of[.1,.9])for(const sd of[-1,1]){const x=ax+(bx-ax)*t,z=az+(bz-az)*t;K.box(.06,RACK_TOP-.2,.06,M.galv,x-d[1]*sd*.9,(RACK_TOP-.2)/2,z+d[0]*sd*.9)}}
  // motors: the straight is split into m equal runs, a motor in the middle of each; a leg's sections into m runs counted
  // from the turn, so the forklift-end section is in the last run, each run's motor on its section nearest the turn
  const m=Math.min(m0,n),r=side==='in'?k=>n-1-k:k=>k;
  for(let i=0;i<m;i++){const g0=Math.floor(i*n/m),g1=Math.floor((i+1)*n/m)-1,ks=[r(g0),r(g1)],lo=Math.min(...ks),hi=Math.max(...ks);
   if(side==='straight'){ // evenly spread: the middle of each m-th of the straight, on a roller, clear of a section joint
    const L=(u1-u0)/m,sn=u=>2+3.4*Math.round((u-2)/3.4);let um=sn(u0+(i+.5)*L);const jt=Math.round((um-u0)/((u1-u0)/n))*((u1-u0)/n)+u0;
    if(Math.abs(um-jt)<4)um+=um>=jt?3.4:-3.4;motor(um,outSide(um),side,'s'+i,u0+i*L,u0+(i+1)*L,i===m-1);continue}
   const k=r(g0),[a,b]=ab(k),U0=ab(lo)[0],U1=ab(hi)[1];
   motor((a+b)/2,outSide((a+b)/2),side,side+i,side==='in'&&lo===0?0:U0,U1,side==='out'&&hi===n-1)}}
 // the two 90 degree transfer tables
 for(const [cu,inD,outD] of[[T1,rp.n.map(v=>-v),rp.d],[T2,rp.d,rp.n]]){const [cx,cz]=P(cu);
  for(let k=-H+2.5;k<=H-2.5;k+=3.4)roller(cx+inD[0]*k/20,cz+inD[1]*k/20,inD);
  for(const s of[-.55,0,.55]){const b=K.box(.07,.04,W-.1,M.dark,cx+inD[0]*s,RACK_TOP-.03,cz+inD[1]*s);b.rotation.y=Math.atan2(outD[0],outD[1])} // chain transfer strips (run the way the rack leaves)
  K.box(W+.1,.1,W+.1,M.galv,cx,RACK_TOP-.17,cz);for(const sx of[-1,1])for(const sz of[-1,1])K.box(.07,RACK_TOP-.22,.07,M.galv,cx+sx*.9,(RACK_TOP-.22)/2,cz+sz*.9);
  // closed sides: the far side of the incoming leg and the back of the outgoing one; yellow bumpers on them
  for(const v of[inD,outD.map(x=>-x)]){const b=K.box(W,.2,.08,M.yel,cx+v[0]*(W/2+.04),RACK_TOP+.02,cz+v[1]*(W/2+.04));b.rotation.y=Math.atan2(v[0],v[1])}
  // the table's bigger motor on its closed side: bolted to a mounting block across the frame's edge and the bumper
  {const g=new T.Group(),ry=Math.atan2(inD[0],inD[1]),lx=[Math.cos(ry),-Math.sin(ry)],xs=-.6*(outD[0]*lx[0]+outD[1]*lx[1]),y=RACK_TOP-.1;
   g.position.set(cx,0,cz);g.rotation.y=ry;world.add(g);const F=kit(g);
   F.box(.42,.36,.1,M.dark,xs,y-.02,1.045);for(const bx of[-.17,.17])for(const by of[-.14,.1])F.box(.04,.04,.02,M.steel,xs+bx,y+by,1.1);
   const mg=gearMotor(g,xs,y,1.095+.117,0,1.3),id=cu===T1?'turn1':'turn2';
   RACK_MOTORS.push({id,side:"turn",x:cx+inD[0]*1.212+lx[0]*xs,z:cz+inD[1]*1.212+lx[1]*xs,y,yaw:ry,g:mg,mount:g,seg:{id,u0:cu-H,u1:cu+H,slots:sl(cu-H,cu+H)}})}}
 {const o=new T.InstancedMesh(new T.CylinderGeometry(.045,.045,W-.14,10),M.alu,rl.length);rl.forEach((x,k)=>o.setMatrixAt(k,x));o.receiveShadow=true;world.add(o)}
 // pusher frame beside the unload rack: posts, a beam, a pneumatic cylinder and a pusher plate behind the rack
 {const g=new T.Group(),[x,z]=P(rp.uSl[5]);g.position.set(x,0,z);g.rotation.y=rot;world.add(g);const F=kit(g);
  for(const sx of[-.75,.75])F.box(.08,1.6,.08,M.grey,sx,.8,1.3);F.box(1.6,.1,.1,M.grey,0,1.6,1.3);F.box(1.6,.08,.08,M.grey,0,.5,1.3);
  const c=F.cyl(.06,.55,M.alu,0,1.0,1.05);c.rotation.x=Math.PI/2;F.cyl(.02,.2,M.steel,0,1.0,.7).rotation.x=Math.PI/2;F.box(.9,.5,.04,M.steelDk,0,1.0,.62)}
 for(let u=0;u<=rp.end;u+=20){const p=rackAt(rp,u),x=wx(p[0]),z=wz(p[1]);colliders.push({minx:x-.95,maxx:x+.95,minz:z-.95,maxz:z+.95})}
}// overhead cap conveyor: a riser at the hopper, a belt high overhead (walk under it), a chute down into the capper
let capFeed=null;
function buildCapFeed(hx,hz,kx,kz,kh){
 const Y=5,dx=kx-hx,dz=kz-hz,L=Math.hypot(dx,dz),ang=Math.atan2(-dz,dx),ux=dx/L,uz=dz/L;
 // the riser stands just outside the hopper's square bin (.75 m to a side), so it never cuts through the funnel
 const off=.98/Math.max(Math.abs(ux),Math.abs(uz)),ax=hx+ux*off,az=hz+uz*off,bx=kx,bz=kz; // belt runs from the riser to above the capper
 const riser=new T.Mesh(new T.BoxGeometry(.4,Y+.1,.4),frameM);riser.position.set(ax,Y/2,az);riser.castShadow=true;world.add(riser);
 const bl=Math.hypot(bx-ax,bz-az);
 const belt=new T.Mesh(new T.BoxGeometry(bl+.4,.12,.5),mat('#2a2f35',{roughness:.8}));belt.position.set((ax+bx)/2,Y,(az+bz)/2);belt.rotation.y=ang;world.add(belt);
 for(const s of[-1,1]){const r=new T.Mesh(new T.BoxGeometry(bl+.4,.18,.06),frameM);r.position.set(0,.08,s*.28);belt.add(r)}
 const chute=new T.Mesh(new T.BoxGeometry(.35,Y-kh,.35),frameM);chute.position.set(bx,(Y+kh)/2,bz);world.add(chute); // down to the capper's roof
 const capM=bMat.cap,caps=[];
 for(let k=0;k<12;k++){const c=new T.Mesh(capGeo,capM);c.scale.setScalar(1.6);world.add(c);caps.push(c)}
 capFeed={ax,az,bx,bz,y:Y+.1,caps,ph:0};
 colliders.push({minx:ax-.22,maxx:ax+.22,minz:az-.22,maxz:az+.22}); // flush with the hopper's own collider (1.2): no nub to snag on
}
// bottles: see-through blue PET jugs (glossy, clear-coated; they reflect the hall), full ones darker blue with water,
// white caps on full bottles (Justin's load-split photos), old blue caps on returns until the decapper pulls them
// (Justin, Dec 19 2026: the empty jugs needed more definition, "no hard black lines": deeper, rounder ribs that catch the
// light, a rounded shoulder and neck ring, more segments for smooth shading, and the empties get a soft edge glow below)
const bGeo=new T.LatheGeometry([[0,0],[.13,0],[.15,.008],[.155,.025],[.155,.135],[.151,.145],[.14,.16],[.151,.175],[.155,.185],
 [.155,.295],[.151,.305],[.14,.32],[.151,.335],[.155,.345],[.155,.405],[.15,.44],[.13,.475],[.1,.5],[.07,.52],[.05,.535],
 [.046,.55],[.054,.556],[.054,.566],[.046,.572],[.045,.6],[0,.6]].map(p=>new T.Vector2(p[0]*1.05,p[1])),40),capGeo=new T.CylinderGeometry(.055,.055,.06,16);
const jug=(c,op,o)=>new T.MeshPhysicalMaterial(Object.assign({color:c,transparent:true,opacity:op,roughness:.06,metalness:0,clearcoat:1,clearcoatRoughness:.08,envMapIntensity:1.5,depthWrite:false},o||{}));
// soft edges for the clear empties: where the surface turns away from you (the outline, the ribs' sides, the shoulder)
// the plastic gets more solid and a little bluer-white, like real PET seen edge-on. No lines, just a fade.
function jugEdge(m,a,c){m.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <output_fragment>',
 `{float fr=pow(1.-abs(dot(normalize(normal),normalize(vViewPosition))),1.6);diffuseColor.a=mix(diffuseColor.a,${a.toFixed(2)},fr);
 outgoingLight+=fr*vec3(${c.map(v=>v.toFixed(3)).join(',')});
 outgoingLight=mix(outgoingLight,vec3(.02,.045,.09),smoothstep(.62,.97,fr)*.6);} // soft dark outline right at the silhouette (Justin, Dec 20 2026: empties too see-through, give them a frame)
 #include <output_fragment>`)};m.customProgramCacheKey=()=>'jugEdge';return m}
const bMat={e:jugEdge(jug('#86bdf2',.42),.95,[.07,.13,.24]),f:jug('#2a78dc',.8),dirty:mat('#7a5a2a',{roughness:.6}),
 chemW:jug('#3f7fe0',.8,{emissive:'#0d2a5a'}),  // in the chemical wash: blue chemical foam
 chemR:jug('#35c2a8',.8,{emissive:'#0b3a32'}),  // in the chemical rinse: teal
 cap:mat('#f4f6f7',{roughness:.45}),oldCap:mat('#f4f6f7',{roughness:.45}),
 bad:jug('#e0553f',.7,{emissive:'#5a0d06'}),fBad:jug('#c23a2a',.85,{emissive:'#4a0904'})}; // a jug that's already a defect (render.js): red, so you can see it
const pool=[];
function bottleMesh(i){while(pool.length<=i){const m=new T.Mesh(bGeo,bMat.e);m.castShadow=true;const c=new T.Mesh(capGeo,bMat.cap);c.position.y=.62;m.add(c);m.userData.cap=c;scene.add(m);pool.push(m)}const m=pool[i];if(m.scale.x!==1)m.scale.setScalar(1);m.userData.bb=null;return m} // userData.bb: the line bottle it shows this frame (render.js), for the crosshair grab
const fxs=[];
