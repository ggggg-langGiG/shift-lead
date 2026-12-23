// Shift Lead 3b: the look (loads after scene.js, before machines.js). Realistic materials and lighting: filmic tone
// mapping, an environment map so stainless steel and glass reflect a bright hall, soft shadows, bloom on the overhead
// LEDs and lit panels, contact shadows under machines (fake ambient occlusion). Plus the shared parts, all from
// Justin's plant photos (shapes and colours only, no names, logos or labels): stainless tabletop chain conveyors on
// legs with photo-eye sections, black mesh safety fencing, yellow light-curtain posts, orange photo eyes with round
// reflectors, grey gear motors, and stacks of black racks full of blue jugs along the walls.

// ---------- renderer: tone mapping, soft shadows ----------
// Justin (Dec 2026): toned down for a real factory floor, not washed-out grey: a little dimmer, less bloom, less haze, more
// contrast (a weaker fill light and environment, a stronger overhead key light: hemi / sun in scene.js)
ren.toneMapping=T.ACESFilmicToneMapping;ren.toneMappingExposure=.52; /* darker hall (Justin, Dec 20 2026: "still pretty bright"; was .76, then .62); lamps / LEDs / labels are toneMapped:false, so they still glow */
sun.shadow.mapSize.set(4096,4096);sun.shadow.bias=-.0003;sun.shadow.normalBias=.04;

// ---------- environment map: a dim hall with bright LED strips and daylight windows, for reflections ----------
{const pm=new T.PMREMGenerator(ren),es=new T.Scene();
 es.add(new T.Mesh(new T.BoxGeometry(80,16,60),new T.MeshBasicMaterial({color:'#15181b',side:T.BackSide})));
 const fl=new T.Mesh(new T.PlaneGeometry(80,60),new T.MeshBasicMaterial({color:'#2c2e31'}));fl.rotation.x=-Math.PI/2;fl.position.y=-7.9;es.add(fl);
 const lm=new T.MeshBasicMaterial({color:new T.Color(3.1,2.76,2.1)}); // warm white (Justin, Dec 19 2026: more yellow; was 5,5,4.7). dimmer reflections = less flat grey fill on everything (night shift, Dec 20 2026: was 5,4.45,3.4; the env map lights every surface, so it's most of the hall's grey fill)
 for(let x=-30;x<=30;x+=8)for(let z=-20;z<=20;z+=8){const l=new T.Mesh(new T.BoxGeometry(1.6,.2,.5),lm);l.position.set(x,7.85,z);es.add(l)}
 const wm=new T.MeshBasicMaterial({color:new T.Color(.35,.42,.6)}); // the windows: night outside now (was 2,2.3,2.8 daylight)
 for(const s of[-1,1]){const w=new T.Mesh(new T.BoxGeometry(60,4,.2),wm);w.position.set(0,1,s*29.8);es.add(w)}
 scene.environment=pm.fromScene(es,.04).texture;pm.dispose()}

// ---------- bloom (light glow), if the post-processing scripts loaded; otherwise a plain render ----------
// The scene is drawn into a half-float target (multisampled for smooth edges), the bright parts glow, then a gamma
// pass writes it to the screen. Close-ups (minigame.js) still draw straight to the screen.
const FX={on:false};
// half-float targets need EXT_color_buffer_float, or the screen would stay black with no error
try{if(ren.extensions.get('EXT_color_buffer_float')&&T.EffectComposer&&T.RenderPass&&T.UnrealBloomPass&&T.ShaderPass&&T.GammaCorrectionShader){
 const o={minFilter:T.LinearFilter,magFilter:T.LinearFilter,format:T.RGBAFormat,type:T.HalfFloatType,stencilBuffer:true}; // stencilBuffer: r128 then gives the target a 24-bit depth buffer (DEPTH24_STENCIL8) instead of 16-bit, which let the grass 5 cm under the parking lot show through it (Dec 20 2026)
 const rt=ren.capabilities.isWebGL2&&T.WebGLMultisampleRenderTarget?new T.WebGLMultisampleRenderTarget(4,4,o):new T.WebGLRenderTarget(4,4,o);
 const c=new T.EffectComposer(ren,rt);c.addPass(new T.RenderPass(scene,cam));
 const bl=new T.UnrealBloomPass(new T.Vector2(512,512),.16,.3,.93);c.addPass(bl);
 c.addPass(new T.ShaderPass(T.GammaCorrectionShader));
 Object.assign(FX,{on:true,c,bl})}}catch(e){FX.on=false}
function fxSize(w,h){if(!FX.on)return;FX.c.setPixelRatio(Math.min(1.25,ren.getPixelRatio()));FX.c.setSize(w,h)} // pixel ratio capped: on high-DPI screens full-size bloom buffers eat GPU memory
// Speed (Justin, Dec 20 2026: ~120 FPS, he has a 360 Hz monitor): the shadow map is more than half the draw calls
// (~1150 of ~2060) but barely changes, so it's redrawn at most SHADOW_HZ times a second instead of every frame.
// Anything else that must force a redraw sets sun.shadow.needsUpdate (pause.js gfxApply does).
const SHADOW_HZ=60;let shadowT=-1e9;sun.shadow.autoUpdate=false;sun.shadow.needsUpdate=true;
function shadowTick(){const n=performance.now();if(n-shadowT>=1000/SHADOW_HZ-.5){shadowT=n;sun.shadow.needsUpdate=true}}
function drawMain(){shadowTick();if(typeof whCull==='function')whCull(); /* warehouse racks nobody can see aren't drawn (warehouse.js) */woodsTick(); /* the woods: near / mid / far models round the camera (woods.js) */if(FX.on&&!FX.skip){try{FX.c.render();return}catch(e){FX.on=false}}ren.render(scene,cam)} // FX.skip: bloom turned off by the Low graphics setting (pause.js)

// ---------- materials ----------
// brushed stainless: fine horizontal streaks and a few faint water spots
const brushTex=canvasTex(512,512,(g,w,h)=>{g.fillStyle='#c6cacd';g.fillRect(0,0,w,h);
 for(let i=0;i<5000;i++){const c=150+Math.random()*95|0;g.fillStyle=`rgba(${c},${c+2},${c+5},${(.12+Math.random()*.25).toFixed(2)})`;g.fillRect(Math.random()*w-60,Math.random()*h,30+Math.random()*200,1)}
 for(let i=0;i<24;i++){g.fillStyle=`rgba(95,90,75,${(Math.random()*.07).toFixed(3)})`;g.beginPath();g.arc(Math.random()*w,Math.random()*h,8+Math.random()*50,0,7);g.fill()}});
brushTex.wrapS=brushTex.wrapT=T.RepeatWrapping;
const M={
 steel:new T.MeshStandardMaterial({color:'#ffffff',map:brushTex,metalness:.86,roughness:.3}),
 steelDk:new T.MeshStandardMaterial({color:'#9aa1a8',map:brushTex,metalness:.82,roughness:.38}),
 galv:mat('#a9afb4',{metalness:.7,roughness:.42}),
 alu:mat('#cdd2d7',{metalness:.78,roughness:.28}),
 grey:mat('#7c858e',{metalness:.45,roughness:.5}),     // gear motors, splitter frame
 yel:mat('#f2c200',{roughness:.42,metalness:.1}),       // robot arms, light-curtain posts
 black:mat('#17191c',{roughness:.6,metalness:.3}),      // fencing posts
 dark:mat('#23282e',{metalness:.4,roughness:.5}),
 orange:mat('#ff7a1a',{roughness:.45}),                 // photo eyes
 red:mat('#e0261b',{roughness:.4}),
 blue:mat('#1e5fd8',{roughness:.38,metalness:.3}),      // pump motors, glove boxes
 glass:new T.MeshPhysicalMaterial({color:'#e8f4ff',transparent:true,opacity:.15,roughness:.04,metalness:0,clearcoat:1,depthWrite:false}),
 screen:new T.MeshStandardMaterial({color:'#0b1830',emissive:'#2a62b0',emissiveIntensity:.95,roughness:.2})};
const glow=c=>new T.MeshBasicMaterial({color:c,toneMapped:false}); // lit surfaces that bloom
// shape helpers bound to a parent (boxes / cylinders that cast shadows when they're big enough to matter)
function kit(g){
 const fin=(o,x,y,z,p)=>{o.position.set(x,y,z);o.receiveShadow=true;(p||g).add(o);return o};
 return {g,
  box:(w,h,d,m,x,y,z,p)=>{const o=fin(new T.Mesh(new T.BoxGeometry(w,h,d),m),x,y,z,p);o.castShadow=Math.max(w,h,d)>.25&&!m.transparent;return o},
  cyl:(r,h,m,x,y,z,p,r2,seg)=>{const o=fin(new T.Mesh(new T.CylinderGeometry(r,r2===undefined?r:r2,h,seg||20),m),x,y,z,p);o.castShadow=Math.max(r*2,h)>.25;return o},
  mesh:(geo,m,x,y,z,p)=>fin(new T.Mesh(geo,m),x,y,z,p)}}

// ---------- contact shadows (fake ambient occlusion) ----------
const aoTex=canvasTex(128,128,(g,w,h)=>{g.fillStyle='#000';g.fillRect(0,0,w,h);g.filter='blur(12px)';g.fillStyle='#fff';g.fillRect(30,30,68,68)});
const aoM=new T.MeshBasicMaterial({color:'#000',alphaMap:aoTex,transparent:true,opacity:.5,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-4,polygonOffsetUnits:-4});
const aoG=new T.PlaneGeometry(1,1);aoG.rotateX(-Math.PI/2);
// a soft dark patch on the floor under something w x d metres (the white square fills about half the texture)
function aoDecal(p,w,d,x,z,op){const m=new T.Mesh(aoG,op?aoM.clone():aoM);if(op)m.material.opacity=op;m.scale.set(w/.53+.3,1,d/.53+.3);m.position.set(x,.004,z);m.renderOrder=1;m.raycast=()=>{};p.add(m);return m} // not clickable: clicking the floor near a machine doesn't select it

// ---------- small parts ----------
const LED={g:new T.Color('#36ff7a'),a:new T.Color('#ffb21a'),r:new T.Color('#ff2d20'),off:new T.Color('#2a2a2a')};
const ledG=new T.SphereGeometry(.016,8,6);
// photo eye: a small orange box whose lens looks along local +x, with a status LED on top. Returns its LED material.
function photoEye(p,x,y,z,ry){const g=new T.Group();g.position.set(x,y,z);g.rotation.y=ry||0;p.add(g);const K=kit(g);
 K.box(.045,.07,.05,M.orange,0,0,0);const l=K.cyl(.014,.012,M.black,.026,0,0);l.rotation.z=Math.PI/2;
 const lm=glow(LED.g.clone());K.mesh(ledG,lm,-.005,.04,0);K.box(.03,.012,.06,M.steelDk,-.03,-.03,0);return lm}
// round reflector across the belt from a photo eye, facing local +x
function reflector(p,x,y,z,ry){const g=new T.Group();g.position.set(x,y,z);g.rotation.y=ry||0;p.add(g);const K=kit(g);
 const r=K.cyl(.035,.012,mat('#d8261c',{roughness:.25,metalness:.2}),0,0,0);r.rotation.z=Math.PI/2;
 const b=K.cyl(.04,.008,M.steelDk,-.008,0,0);b.rotation.z=Math.PI/2;return g}
// grey gear motor: gearbox at the mount, motor body along local +z, fan cover at the end
function gearMotor(p,x,y,z,ry,s){const g=new T.Group();g.position.set(x,y,z);g.rotation.y=ry||0;if(s)g.scale.setScalar(s);p.add(g);const K=kit(g);
 K.box(.2,.22,.18,M.grey,0,0,0);const m=K.cyl(.09,.3,M.grey,0,0,.24);m.rotation.x=Math.PI/2;
 const f=K.cyl(.087,.05,M.dark,0,0,.415);f.rotation.x=Math.PI/2;K.box(.1,.08,.1,M.grey,0,.125,.2);return g}
// yellow light-curtain post: emitter strip facing local +x, green LED on top
function curtainPost(p,x,z,ry,h){h=h||1.9;const g=new T.Group();g.position.set(x,0,z);g.rotation.y=ry||0;p.add(g);const K=kit(g);
 K.box(.09,h,.09,M.yel,0,h/2+.02,0);K.box(.012,h-.3,.05,M.black,.047,h/2+.02,0);K.box(.18,.02,.18,M.yel,0,.01,0);
 K.mesh(ledG,glow(LED.g),0,h+.04,0);return g}
// wire-mesh safety fence from (x0,z0) to (x1,z1) in p's space: posts every 2.4 m at most, mesh between.
// Justin (Dec 2026): thin, light mesh so you can clearly see the robot through it. o.yellow: yellow end posts and top
// rail; o.h: height (the robot cells' walkway side is a low 1.1 m panel). Every fence line is logged in fenceLog (world
// space) so a check can make sure no belt, rail or bottle runs through one. Callers add colliders. o.p0: height the first
// post starts at (a run that starts on another run's corner post: only the part above that post, never two in one spot).
const fenceTex=canvasTex(64,64,(g,w,h)=>{g.fillStyle='#000';g.fillRect(0,0,w,h);g.fillStyle='#fff';for(let k=0;k<w;k+=16){g.fillRect(k,0,1,h);g.fillRect(0,k,w,1)}});
fenceTex.wrapS=fenceTex.wrapT=T.RepeatWrapping;
const fenceM=new T.MeshStandardMaterial({color:'#9aa3ab',alphaMap:fenceTex,transparent:true,opacity:.55,side:T.DoubleSide,depthWrite:false,metalness:.5,roughness:.5});
const fencePostM=mat('#5d656d',{metalness:.5,roughness:.45});
let fenceLog=[];
function fence(p,x0,z0,x1,z1,o){o=o||{};const h=o.h||2.1,L=Math.hypot(x1-x0,z1-z0);if(L<.15)return;
 const n=Math.max(1,Math.ceil(L/2.4)),ang=Math.atan2(-(z1-z0),x1-x0),K=kit(p);
 p.updateMatrixWorld(true);const A=new T.Vector3(x0,0,z0).applyMatrix4(p.matrixWorld),B=new T.Vector3(x1,0,z1).applyMatrix4(p.matrixWorld);fenceLog.push({a:[A.x,A.z],b:[B.x,B.z],p});
 for(let k=0;k<=n;k++){const t=k/n,yel=o.yellow&&(k===0||k===n);const b=k===0&&o.p0||0;K.box(.04,h-b,.04,yel?M.yel:fencePostM,x0+(x1-x0)*t,(h+b)/2,z0+(z1-z0)*t)}
 const pl=new T.PlaneGeometry(L/n-.05,h-.18),uv=pl.attributes.uv;for(let k=0;k<uv.count;k++)uv.setXY(k,uv.getX(k)*(L/n)/.2,uv.getY(k)*(h-.18)/.2);
 for(let k=0;k<n;k++){const t=(k+.5)/n,m=new T.Mesh(pl,fenceM);m.position.set(x0+(x1-x0)*t,.1+(h-.18)/2,z0+(z1-z0)*t);m.rotation.y=ang;p.add(m)}
 for(const y of[.08,h-.03]){const b=K.box(L,.025,.025,o.yellow&&y>1?M.yel:fencePostM,(x0+x1)/2,y,(z0+z1)/2);b.rotation.y=ang}}

// ---------- status lights ----------
// Small industrial stack light (Justin, Dec 2026: no big glowing balls): green at the bottom, amber, red on top, on a
// short black pole. Returns its three lamp materials {g,a,r}; setStack (render.js) lights one. s = size.
const SLC={g:['#36ff7a','#0c2a14'],a:['#ffb21a','#33240a'],r:['#ff2d20','#330c0a']};
const slG={pole:new T.CylinderGeometry(.018,.018,.22,8),seg:new T.CylinderGeometry(.042,.042,.085,14),cap:new T.CylinderGeometry(.046,.046,.025,14)};
function stackLight(p,x,y,z,s){const g=new T.Group();g.position.set(x,y,z);g.scale.setScalar(s||1);p.add(g);
 const add=(geo,m,yy)=>{const o=new T.Mesh(geo,m);o.position.y=yy;g.add(o);return o};
 add(slG.pole,M.black,.11);add(slG.cap,M.black,.232);const out={};
 ['g','a','r'].forEach((k,j)=>{const m=new T.MeshBasicMaterial({color:SLC[k][1],toneMapped:false});add(slG.seg,m,.29+j*.09);out[k]=m});
 add(slG.cap,M.black,.29+2*.09+.055);return out}
// one small round status lamp in a dark bezel on a machine's control panel, at eye level, so you can read a machine's
// status in first person. Returns its material.
const plG={lamp:new T.SphereGeometry(.035,12,8),bez:new T.CylinderGeometry(.05,.05,.03,16)};
function panelLight(p,x,y,z){const m=new T.MeshBasicMaterial({color:SLC.g[0],toneMapped:false});
 const b=new T.Mesh(plG.bez,M.black);b.position.set(x,y-.03,z);p.add(b);const l=new T.Mesh(plG.lamp,m);l.position.set(x,y,z);p.add(l);return m}

// ---------- stainless tabletop chain conveyors ----------
// The bottle belt is a narrow stainless frame on legs with a flat-top chain (plates with hinge knuckles), wear strips
// and two guide rails at bottle height, laid as smooth strips along the belt path (buildPath rounds every corner).
// It is cut into SECTIONS, each with its own chain (texture) and a photo eye with a reflector at its end (Justin:
// photo-eye logic on every belt section): a section stops when a bottle is stalled at its end and runs when it
// clears, so bottles back up naturally. The eye's LED is amber while a bottle is in front of it, green when clear.
const CHAIN_TILE=.3;
const chainTex=canvasTex(128,128,(g,w,h)=>{g.fillStyle='#53585d';g.fillRect(0,0,w,h);const n=8,pw=w/n; // u along the belt, v across
 for(let k=0;k<n;k++){const x=k*pw,gr=g.createLinearGradient(x,0,x+pw,0);gr.addColorStop(0,'#cdd2d6');gr.addColorStop(.6,'#b2b8bd');gr.addColorStop(1,'#8e959b');
  g.fillStyle=gr;g.fillRect(x+1,5,pw-3,h-10);g.fillStyle='#42474c';for(const y of[h*.28,h*.72])g.fillRect(x+pw-5,y-11,4,22)}
 g.fillStyle='#34383c';g.fillRect(0,0,w,5);g.fillRect(0,h-5,w,5)});
chainTex.wrapS=chainTex.wrapT=T.RepeatWrapping;
function chainMat(){const t=chainTex.clone();t.needsUpdate=true;return {t,m:new T.MeshStandardMaterial({map:t,metalness:.72,roughness:.3,side:T.DoubleSide})}}
const stripM={skirt:M.steel.clone(),rail:M.alu.clone()};stripM.skirt.side=T.DoubleSide;stripM.rail.side=T.DoubleSide;
// a strip along a world polyline pts [[x,z],...] between side offsets oA and oB (metres, + = left of travel) at heights
// yA and yB; mitred at the joints; u = metres along / tile
function strip(pts,oA,yA,oB,yB,tile){const n=pts.length,P=[],U=[],I=[];let L=0;
 const dir=(a,b)=>{const dx=b[0]-a[0],dz=b[1]-a[1],l=Math.hypot(dx,dz)||1;return [dx/l,dz/l]};
 for(let k=0;k<n;k++){const p=pts[k],d0=k>0?dir(pts[k-1],p):dir(p,pts[1]),d1=k<n-1?dir(p,pts[k+1]):d0;
  let mx=-(d0[1]+d1[1]),mz=d0[0]+d1[0];const ml=Math.hypot(mx,mz)||1;mx/=ml;mz/=ml;
  const sc=1/Math.max(.35,-mx*d0[1]+mz*d0[0]);if(k>0)L+=Math.hypot(p[0]-pts[k-1][0],p[1]-pts[k-1][1]);
  P.push(p[0]+mx*oA*sc,yA,p[1]+mz*oA*sc,p[0]+mx*oB*sc,yB,p[1]+mz*oB*sc);U.push(L/tile,0,L/tile,1);
  if(k<n-1){const a=2*k;I.push(a,a+1,a+2,a+1,a+3,a+2)}}
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(P,3));geo.setAttribute('uv',new T.Float32BufferAttribute(U,2));
 geo.setIndex(I);geo.computeVertexNormals();return geo}
// world points along the belt path from s0 to s1 (map units along the path)
function pathPts(s0,s1){const out=[at(s0)];for(const g of segs){const e=g.s0+g.len;if(e>s0+.5&&e<s1-.5)out.push(g.b)}out.push(at(s1));
 return out.filter((p,k)=>k===0||Math.hypot(p[0]-out[k-1][0],p[1]-out[k-1][1])>.05).map(p=>[wx(p[0]),wz(p[1])])}
const dirAtS=s=>{for(const g of segs)if(s<=g.s0+g.len)return [(g.b[0]-g.a[0])/g.len,(g.b[1]-g.a[1])/g.len];return [1,0]};
// where a machine's infeed is, map units before its middle along the belt: the section ends (and its photo eye sits) there
const ENTRY={decap:40,sniff:16,leak:60,fill:60,vis:46,cap:34,rej:22};
// Leak tester / filler insides (Justin, Dec 2026; machines.js mSlots, game.js slotSim), metres, machine-local, z along the
// flow: the line comes in at z=-HL, an infeed belt (offset XO to one side) dead-ends 12 bottles long, a flat plate with the
// 12 heads above it in the middle, an outfeed belt XO to the other side, back to the line at z=+HL. PT: bottle pitch on
// the infeed / plate; LEAD: the angled lead-in / lead-out between the line and the side belts. Slot k sits at slotZ(k).
const SLOT={HL:2.8,PT:.36,XO:.42,LEAD:.64};
const slotZ=k=>(k-5.5)*SLOT.PT,SLOT_END=slotZ(11)+SLOT.PT/2; // the infeed's dead end
const DCP=8; // decapper: map units (.4 m) between its 3 stop positions; a claw hangs exactly over each (game.js / machines.js)
const ZEND=29; // the single-lane chain starts / ends this far from a robot's middle (its two-lane belts and transfer rollers are in machines.js)
const BELT_VIS=1; // m/s the chain texture appears to move at 1x
let anims=[],belts=[]; // anims: per-frame functions (dt, moving) for moving machine parts; belts: chain sections {s0,s1,t,led}
function buildBelts(){
 const W0=pp[WASH[0]]-WSTEP/2,W1=pp[WASH[WASH.length-1]]+WSTEP/2; // the washer has its own belt inside
 // so do the leak tester and the filler (their infeed / outfeed belts are in machines.js): the line stops at their doors
 const holes=[[W0,W1],...['leak','fill'].map(k=>[pp[IX[k]]-SLOT.HL*20,pp[IX[k]]+SLOT.HL*20])].sort((a,b)=>a[0]-b[0]);
 let ranges=[],c0=ZEND;for(const [a,b] of holes){ranges.push([c0,a]);c0=Math.max(c0,b)}ranges.push([c0,Ltot-ZEND]);
 ranges=ranges.filter(r=>r[1]-r[0]>4);const vis=pp[IX.vis];
 const inMachine=(x,z)=>colliders.some(c=>c.st!==undefined&&x>c.minx+.05&&x<c.maxx-.05&&z>c.minz+.05&&z<c.maxz-.05);
 const legs=[],braces=[],posts=[],m4=new T.Matrix4(),q=new T.Quaternion(),Y=new T.Vector3(0,1,0),one=new T.Vector3(1,1,1);
 const add=(geo,m,sh)=>{const o=new T.Mesh(geo,m);o.receiveShadow=true;o.castShadow=!!sh;world.add(o);return o};
 for(const [r0,r1] of ranges){
  // sections: cut at each machine's infeed and every 7 m at most
  const cuts=[r0,r1];ST.forEach((s,i)=>{const e=ENTRY[s.k];if(e){const c=pp[i]-e;if(c>r0+10&&c<r1-10)cuts.push(c)}});cuts.sort((a,b)=>a-b);
  for(let k=0;k+1<cuts.length;k++){const a=cuts[k],b=cuts[k+1],n=Math.max(1,Math.ceil((b-a)/140));
   for(let j=0;j<n;j++){const s0=a+(b-a)*j/n,s1=a+(b-a)*(j+1)/n,{t,m}=chainMat();add(strip(pathPts(s0,s1),-.16,1.02,.16,1.02,CHAIN_TILE),m);
    belts.push({s0,s1,t,led:beltEye(s1)})}}
  // frame: side skirts, the underside, wear strips over the chain edges
  const pts=pathPts(r0,r1);
  for(const sd of[-1,1]){add(strip(pts,sd*.215,.86,sd*.215,1.036,1),stripM.skirt,true);add(strip(pts,sd*.16,1.031,sd*.215,1.031,1),stripM.skirt)}
  add(strip(pts,-.215,.86,.215,.86,1),stripM.skirt);
  // guide rails at bottle height, on brackets (none in front of the visual window's light panel)
  for(const [g0,g1] of[[r0,Math.min(r1,vis-46)],[Math.max(r0,vis+46),r1]]){if(g1-g0<4)continue;const rp=pathPts(g0,g1);
   for(const sd of[-1,1])for(const y of[1.2,1.38])add(strip(rp,sd*.225,y,sd*.225,y+.035,1),stripM.rail);
   for(let s=g0+6;s<g1;s+=24){const p=at(s),d=dirAtS(s);for(const sd of[-1,1])posts.push([wx(p[0])-d[1]*sd*.232,wz(p[1])+d[0]*sd*.232])}}
  // legs every 1.6 m (not inside machines: their cabinets carry the belt)
  for(let s=r0+12;s<r1-4;s+=32){const p=at(s),d=dirAtS(s),x=wx(p[0]),z=wz(p[1]);if(inMachine(x,z))continue;
   q.setFromAxisAngle(Y,Math.atan2(-d[1],d[0]));
   for(const sd of[-1,1])legs.push(m4.compose(new T.Vector3(x-d[1]*sd*.17,.43,z+d[0]*sd*.17),q,one).clone());
   braces.push(m4.compose(new T.Vector3(x,.22,z),q,one).clone())}}
 const inst=(geo,m,list,sh)=>{if(!list.length)return;const o=new T.InstancedMesh(geo,m,list.length);list.forEach((x,k)=>o.setMatrixAt(k,x));o.castShadow=!!sh;o.receiveShadow=true;world.add(o)};
 inst(new T.BoxGeometry(.05,.86,.05),M.steel,legs,true);inst(new T.BoxGeometry(.04,.04,.34),M.steel,braces);
 inst(new T.BoxGeometry(.02,.4,.02),M.alu,posts.map(([x,z])=>new T.Matrix4().makeTranslation(x,1.22,z)));
}
// photo eye + reflector across the belt at path position s; returns the eye's LED material
function beltEye(s){const p=at(s),d=dirAtS(s),x=wx(p[0]),z=wz(p[1]),px=-d[1],pz=d[0],ry=Math.atan2(-pz,px);
 const lm=photoEye(world,x+px*.29,1.12,z+pz*.29,ry+Math.PI);reflector(world,x-px*.27,1.12,z-pz*.27,ry);return lm}
// each frame: a section's chain moves while the line runs, unless a bottle is stalled at its end (backed up)
function updateBelts(dt,moving){const bs=R?R.b:[];
 for(const b of belts){let stall=false,here=false;
  for(const x of bs){if(x.s>b.s1-GAP&&x.s<=b.s1+2&&x.mv!==undefined&&!(x.mv>1e-4))stall=true;if(Math.abs(x.s-b.s1)<9)here=true}
  if(moving&&!stall)b.t.offset.x-=dt*BELT_VIS*SPEEDS[spd]/CHAIN_TILE;
  b.led.color.copy(here?LED.a:LED.g)}}

// ---------- stacks of full racks along the walls ----------
// Real 3D black racks (the same shell as the racks on the line, scene.js rackShellG), 4 x 5 holes, two jugs deep, full
// of blue jugs with white caps facing the hall, stacked 2-3 high along every wall except the robots' (the forklift
// lane), wherever the floor is clear of machines, belts and props. Instanced: one draw for the shells, one for the
// jugs you can see (the front layer: the back layer is hidden behind it and the solid sides), one for their caps.
const stackJugG=(()=>{const g=new T.LatheGeometry([[0,0],[.155,0],[.155,.42],[.1,.5],[.045,.54],[.045,.6],[0,.6]].map(p=>new T.Vector2(p[0]*1.05,p[1])),10);
 g.translate(0,-.3,0);g.scale(.85,.85,.85);g.rotateX(-Math.PI/2);return g})();
const stackJugM=mat('#2a72d6',{roughness:.18,metalness:.05});
function buildRackStacks(){
 const key=rackPath().hall.key,{x0,x1,z0,z1}=HALL,SH=RACK_H+.02,list=[],m4=new T.Matrix4(),q=new T.Quaternion(),Y=new T.Vector3(0,1,0),one=new T.Vector3(1,1,1);
 const busy=(x,z,hw,hd)=>colliders.concat(conveyors).some(c=>x+hw>c.minx&&x-hw<c.maxx&&z+hd>c.minz&&z-hd<c.maxz);
 const walls=[{k:'y0',ax:1,c:z0,a:x0,b:x1,inn:1},{k:'y1',ax:1,c:z1,a:x0,b:x1,inn:-1},{k:'x0',ax:0,c:x0,a:z0,b:z1,inn:1},{k:'x1',ax:0,c:x1,a:z0,b:z1,inn:-1}];
 for(const w of walls){if(w.k===key)continue;let run=0;
  for(let u=w.a+3;u<=w.b-3;u+=RACK_W+.08){
   if(run<=0&&Math.random()<.18){run=4+Math.floor(Math.random()*6);u+=1.2;continue} // a gap now and then
   run--;const v=w.c+w.inn*1.95,x=w.ax?u:v,z=w.ax?v:u,hw=w.ax?RACK_W/2+.25:RACK_D/2+.25,hd=w.ax?RACK_D/2+.25:RACK_W/2+.25;
   if(busy(x,z,hw+.7,hd+.7))continue; // leave a walkway (the lead needs .9 m)
   {const b=HALL.pb;if(x<b.x0||x>b.x1||z<b.z0||z>b.z1)continue} // never in the forklift lane
   q.setFromAxisAngle(Y,(w.ax?(w.inn>0?0:Math.PI):(w.inn>0?Math.PI/2:-Math.PI/2))+Math.PI); // necks (rack front, -z) toward the hall
   const n=Math.random()<.55?3:2;for(let k=0;k<n;k++)list.push(m4.compose(new T.Vector3(x,k*SH,z),q,one).clone());
   colliders.push({minx:x-hw+.25,maxx:x+hw-.25,minz:z-hd+.25,maxz:z+hd-.25})}}
 instRacksCull(world,list)}
// The same racks cut into 16 m patches, each its own instanced set that's skipped when it's off screen (r128 never culls
// an InstancedMesh by itself, so every wall stack used to be drawn every frame, whichever way you looked).
const RACK_CELL=16;
function instRacksCull(p,list){const cells={};
 list.forEach(m=>{const e=m.elements;(cells[Math.floor(e[12]/RACK_CELL)+','+Math.floor(e[14]/RACK_CELL)]||=[]).push(m)});
 for(const k in cells){const s=instRacks(p,cells[k]),b=new T.Box3();cells[k].forEach(m=>b.expandByPoint(_rcV.setFromMatrixPosition(m)));instCull([s.shell,s.jugs,s.caps],b)}}
const _rcV=new T.Vector3();
// let the camera and the shadow light skip these instanced meshes when box b (the racks' floor points) is out of view.
// Culling goes by the geometry's bounding sphere, so each mesh gets its own copy of the geometry (as buildForest does).
function instCull(ms,b){const s=b.clone().expandByVector(_rcV.set(1.2,0,1.2));s.max.y+=RACK_H+.3;const sp=s.getBoundingSphere(new T.Sphere());
 for(const m of ms){m.geometry=m.geometry.clone();m.geometry.boundingSphere=sp.clone();m.frustumCulled=true}}
// a set of black racks full of blue jugs (front layer shown), instanced: list = one matrix per rack, in p's space.
// ret: returns (see-through jugs, old blue caps) instead of full ones. Returns the three meshes (set .count to show fewer).
const RACK_FRONT=rackSlots.filter(s=>s.elements[14]<0);
function instRacks(p,list,ret){if(!list.length)return null;
 const shell=new T.InstancedMesh(rackShellG,rackFrameM,list.length);list.forEach((x,k)=>shell.setMatrixAt(k,x));shell.castShadow=shell.receiveShadow=true;p.add(shell);
 const jm=[];list.forEach(r=>RACK_FRONT.forEach(s=>jm.push(new T.Matrix4().multiplyMatrices(r,s))));
 const jugs=new T.InstancedMesh(stackJugG,ret?rackRetM:stackJugM,jm.length),caps=new T.InstancedMesh(capLieG,ret?bMat.oldCap:bMat.cap,jm.length);
 jm.forEach((x,k)=>{jugs.setMatrixAt(k,x);caps.setMatrixAt(k,x)});p.add(jugs,caps);return {shell,jugs,caps}}
