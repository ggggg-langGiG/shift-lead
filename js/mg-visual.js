// Shift Lead: VISUAL INSPECTION mini-game. This is the template for the other machines' mini-games
// (the framework that runs it is in minigame.js).
// The window trips when a bad bottle reaches it (or now and then for no reason: a false trip). Press E at the
// window: you look through it at the 1-3 bottles sitting there. Each one may have trash/an object inside,
// a sticker on the side, or a faint vapor plume out of the neck (bad smell). Mark the bad ones to pull,
// or release the line if they're all clean. Pulling a good bottle or passing a bad one counts against you.
{
const S5=1.6;                                    // close-up bottle scale (about half a metre tall)
const PROF=[[0,0],[.15,0],[.155,.02],[.155,.14],[.148,.16],[.155,.18],[.155,.3],[.148,.32],[.155,.34],[.155,.42],[.1,.5],[.045,.54],[.045,.6],[.04,.6]];
const R5=.155*1.05*S5,TOP=.6*S5;                 // body radius, neck top height
const bottleGeo=new T.LatheGeometry(PROF.map(p=>new T.Vector2(p[0]*1.05*S5,p[1]*S5)),48); // no cap: bottles are decapped by now
const GLASS='#cfe6f7',GLASS_OP=.3;
const glassM=new T.MeshStandardMaterial({color:GLASS,transparent:true,opacity:GLASS_OP,roughness:.05,metalness:0,side:T.DoubleSide,depthWrite:false});
MG.keep.add(bottleGeo); // shared, so the framework must not dispose it between close-ups
const puffTex=canvasTex(64,64,(g,w,h)=>{const r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,w,h)});
MG.keep.add(puffTex);
const ri=n=>Math.floor(Math.random()*n),rr=(a,b)=>a+Math.random()*(b-a);
const M=(geo,c,o)=>new T.Mesh(geo,mat(c,o));
// things that can end up inside a returned bottle
const TRASH=[
 {n:'a candy wrapper',make:()=>{const m=M(new T.IcosahedronGeometry(.045,0),rnd(['#e53935','#fdd835','#43a047','#8e24aa','#fb8c00']),{flatShading:true,roughness:.45,metalness:.35});m.scale.set(1.5,.55,1.1);return m}},
 {n:'a cigarette butt',make:()=>{const g=new T.Group();g.add(M(new T.CylinderGeometry(.011,.011,.07,10),'#f2f2ee'));const t=M(new T.CylinderGeometry(.0115,.0115,.026,10),'#d9822b');t.position.y=.045;g.add(t);g.rotation.z=Math.PI/2;return g}},
 {n:'a loose cap',make:()=>M(new T.CylinderGeometry(.034,.034,.022,18),rnd(['#1f6fd1','#ff4a3d','#f4f4f4']))},
 {n:'a leaf',make:()=>{const m=M(new T.CircleGeometry(.05,10),rnd(['#7a8f2a','#8a5a2b']),{side:T.DoubleSide});m.scale.set(1,.5,1);m.rotation.x=-Math.PI/2+rr(-.4,.4);return m}},
 {n:'a dead bug',make:()=>{const g=new T.Group();const b=M(new T.SphereGeometry(.017,10,8),'#151515');b.scale.set(1.5,.7,1);g.add(b);for(let k=0;k<6;k++){const l=M(new T.BoxGeometry(.03,.002,.002),'#151515');l.position.set((k%3-1)*.012,0,k<3?.014:-.014);l.rotation.y=(k<3?1:-1)*.5;g.add(l)}return g}},
 {n:'a straw',make:()=>{const m=M(new T.CylinderGeometry(.006,.006,.22,8),rnd(['#ff5a5a','#e8e8e8','#4aa8ff']));m.rotation.z=Math.PI/2-.25;return m}},
 {n:'a coin',make:()=>M(new T.CylinderGeometry(.022,.022,.004,20),'#c9a23a',{metalness:.8,roughness:.3})},
 {n:'a piece of tape',make:()=>{const m=M(new T.PlaneGeometry(.07,.03),'#b8b8b0',{side:T.DoubleSide});m.rotation.x=-Math.PI/2;return m}}
];
// random everyday stickers people leave on returned bottles: smileys, fruit/produce stickers, made-up band logos,
// cartoon critters, hearts, stars, price stickers. Drawn on a transparent canvas (192x128) so shapes keep their outline.
const EMOJI='"Segoe UI Emoji","Apple Color Emoji","Noto Color Emoji",sans-serif';
const FRUIT=[['🍌','BANANA','4011'],['🍎','GALA','4133'],['🍊','NAVEL','4012'],['🍓','BERRIES','4246'],['🍉','MELON','4032'],['🍋','LEMON','4053'],['🥑','HASS','4046'],['🍍','PINEAPPLE','4430'],['🍒','CHERRY','4045'],['🥝','KIWI','4030']];
const CRITTER=['🦄','🐱','🐶','🐸','🐼','👽','👻','🦖','🐙','🐝','🦋','🐧','🦊','🐢','🤖','🐵','🦈','🐷'];
const STUFF=['🌈','⭐','🍕','🚀','🌻','🍩','🎸','💀','🔥','⚡','🌵','🍔','⚽','🎮','💎','🍦','🌮','🧁'];
const BANDS=['THE RUSTY VALVES','NOISE PILOTS','DEAD BATTERY','NEON GOATS','FORKLIFT FURY','SKULL & GEARS','LOUD SODA','CHROME WOLVES','THE BOTTLE CAPS','STATIC BLOOM'];
const BRIGHT=['#ffeb3b','#ff7043','#4fc3f7','#e91e63','#8bc34a','#b388ff','#ffffff','#ffb74d','#00e5ff','#f06292'];
const oval=(g,x,y,rx,ry)=>{g.beginPath();g.ellipse(x,y,rx,ry,0,0,Math.PI*2)};
function stickerTex(){return canvasTex(192,128,(g,w,h)=>{
 g.textAlign='center';g.textBaseline='middle';
 const kind=rnd(['smiley','smiley','fruit','fruit','band','band','critter','critter','stuff','heart','star','price']);
 if(kind==='smiley'){oval(g,96,64,58,58);g.fillStyle='#fff';g.fill();oval(g,96,64,52,52);g.fillStyle=rnd(['#ffd600','#ffd600','#69f0ae','#ff80ab']);g.fill();
  g.fillStyle='#222';oval(g,78,52,7,11);g.fill();oval(g,114,52,7,11);g.fill();g.lineWidth=7;g.strokeStyle='#222';g.beginPath();g.arc(96,66,30,.15*Math.PI,.85*Math.PI);g.stroke();
  if(Math.random()<.4){g.fillStyle='#222';g.fillRect(60,42,72,10)}}                                   // sunglasses
 else if(kind==='fruit'){const f=rnd(FRUIT);oval(g,96,64,90,58);g.fillStyle='#fff';g.fill();oval(g,96,64,84,52);g.fillStyle=rnd(['#2e7d32','#1565c0','#c62828','#ef6c00']);g.fill();
  g.fillStyle='#fff';g.font='700 34px Barlow, sans-serif';g.fillText(f[2],116,48);g.font='700 17px Barlow, sans-serif';g.fillText(f[1],116,82);g.font=`46px ${EMOJI}`;g.fillText(f[0],52,64)}
 else if(kind==='band'){g.fillStyle=rnd(['#111','#1a1a2e','#3e0a0a']);g.fillRect(4,16,184,96);g.strokeStyle=rnd(BRIGHT);g.lineWidth=5;g.strokeRect(8,20,176,88);
  const n=rnd(BANDS).split(' ');g.fillStyle=g.strokeStyle;g.font='italic 900 26px Impact, sans-serif';
  if(n.length>2){g.fillText(n.slice(0,-1).join(' '),96,48);g.fillText(n[n.length-1],96,80)}else{g.fillText(n[0],96,48);g.fillText(n[1]||'',96,80)}
  g.font=`22px ${EMOJI}`;g.fillText(rnd(['⚡','💀','🔥','🤘','⭐']),172,30)}
 else if(kind==='critter'||kind==='stuff'){oval(g,96,64,58,58);g.fillStyle='#fff';g.fill();oval(g,96,64,52,52);g.fillStyle=rnd(BRIGHT);g.fill();
  g.font=`64px ${EMOJI}`;g.fillText(rnd(kind==='critter'?CRITTER:STUFF),96,70);
  if(Math.random()<.4){g.font='900 20px Impact, sans-serif';g.fillStyle='#111';g.fillText(rnd(['RAD!','WOW','COOL','YUM','HI!','NO. 1']),96,112)}}
 else if(kind==='heart'){g.fillStyle=rnd(['#e53935','#ff4081','#ab47bc']);g.beginPath();g.moveTo(96,116);g.bezierCurveTo(10,60,40,0,96,38);g.bezierCurveTo(152,0,182,60,96,116);g.fill();
  g.fillStyle='#fff';g.font='900 22px Impact, sans-serif';g.fillText(rnd(['LOVE','XOXO','BFF','HUGS']),96,64)}
 else if(kind==='star'){g.fillStyle=rnd(['#ffd600','#ffab00','#00e5ff']);g.beginPath();for(let k=0;k<10;k++){const r=k%2?24:58,a=-Math.PI/2+k*Math.PI/5;g.lineTo(96+Math.cos(a)*r,66+Math.sin(a)*r)}g.closePath();g.fill();
  g.strokeStyle='#fff';g.lineWidth=4;g.stroke()}
 else{g.fillStyle=rnd(['#ff6d00','#ffd600','#ff1744']);g.beginPath();for(let k=0;k<24;k++){const r=k%2?46:60,a=k*Math.PI/12;g.lineTo(96+Math.cos(a)*r,64+Math.sin(a)*r)}g.closePath();g.fill();
  g.fillStyle='#111';g.font='900 30px Impact, sans-serif';g.fillText(rnd(['$1.99','SALE','99¢','2 FOR 1','NEW!']),96,66)}
})}
function desc(x){return x.kinds.map(k=>k==='trash'?`trash inside (${TRASH[x.b.vt].n})`:k==='sticker'?'a sticker on the side':'vapor coming out the top (bad smell)').join(' and ')}
// mark/unmark a bottle to pull: it turns red and gets a red ring
function toggle(g,n){const x=g.bottles[n];if(!x)return;x.pulled=!x.pulled;x.ring.visible=x.pulled;
 x.glass.color.set(x.pulled?'#ff6a5a':GLASS);x.glass.opacity=x.pulled?.42:GLASS_OP}

MINI.vis={
 start(ctx){
  const sc=ctx.scene,pv=pp[IX.vis];
  sc.background=new T.Color('#161a1f');
  sc.add(new T.HemisphereLight('#ffffff','#44505c',.85));
  const dl=new T.DirectionalLight('#ffffff',.6);dl.position.set(.5,2,3);sc.add(dl);
  // the backlit panel inspectors look against, its frame, and the belt the bottles sit on
  const panel=new T.Mesh(new T.PlaneGeometry(5.6,2.4),new T.MeshBasicMaterial({color:'#56616d'}) /* toned-down light panel so bottles, trash, stickers and vapor stand out */);panel.position.set(0,.8,-.9);sc.add(panel);
  const fr=mat('#ffc21a',{roughness:.5});
  for(const [w,h,x,y] of[[6,.2,0,2.05],[6,.2,0,-.45],[.2,2.7,-2.9,.8],[.2,2.7,2.9,.8]]){const b=new T.Mesh(new T.BoxGeometry(w,h,.2),fr);b.position.set(x,y,-.85);sc.add(b)}
  const belt=M(new T.BoxGeometry(6,.06,.8),'#2a2f35',{roughness:.8});belt.position.y=-.03;sc.add(belt);
  {const r=M(new T.BoxGeometry(6,.12,.05),'#6c7782',{metalness:.5});r.position.set(0,.03,-.43);sc.add(r)} // back rail only: no front rail hiding the bottle bottoms (Justin)
  // the bottles sitting at the window: the one that tripped it plus up to two queued behind it
  // the held (tripping) bottle first, then bottles queued behind it. Never bottles already past the window.
  const near=R.b.filter(b=>!b.gone&&(b.hold||(b.s<=pv+2&&b.s>pv-GAP*2.6))).sort((a,b)=>(!!b.hold-!!a.hold)||(b.s-a.s));
  const n=Math.min(near.length,Math.max(near.filter(b=>b.hold).length,rnd([1,2,2,3,3])));
  const g={bottles:[],t:0};
  near.slice(0,n).forEach((b,k)=>{
   if(b.dirty&&!b.vk)b.vk=rnd(['trash','trash','sticker']);
   if(b.vk==='trash'&&b.vt===undefined)b.vt=ri(TRASH.length);
   const kinds=[...(b.dirty?[b.vk]:[]),...(b.d==='smell'?['plume']:[])];
   const root=new T.Group();root.position.x=(k-(n-1)/2)*.75;sc.add(root);
   const grp=new T.Group();grp.rotation.y=rr(0,Math.PI*2);root.add(grp);
   const glass=glassM.clone();grp.add(new T.Mesh(bottleGeo,glass));
   if(Math.random()<.35){const w=M(new T.CylinderGeometry(R5*.85,R5*.85,.014,32),'#7fb8e0',{transparent:true,opacity:.35});w.position.y=.012;grp.add(w)} // harmless leftover water
   if(kinds.includes('trash')){const o=TRASH[b.vt].make(),a=rr(0,6.28);o.scale.multiplyScalar(1.8); // bigger than life so it reads on screen
    if(Math.random()<.7){const d=rr(0,R5*.6);o.position.set(Math.cos(a)*d,.022,Math.sin(a)*d)}        // on the bottom
    else{const d=R5*.82;o.position.set(Math.cos(a)*d,rr(.2,.55),Math.sin(a)*d)}                       // stuck to the wall
    grp.add(o)}
   if(kinds.includes('sticker')){const hgt=rr(.18,.24),th=rr(0,6.28),y=Math.random()<.5?.385:.125,arc=hgt*1.5/R5; // arc keeps the 3:2 sticker art unstretched
    const s=new T.Mesh(new T.CylinderGeometry(R5+.004,R5+.004,hgt,24,1,true,th,arc),new T.MeshStandardMaterial({map:stickerTex(),side:T.DoubleSide,roughness:.6,transparent:true,alphaTest:.4}));s.position.y=y;grp.add(s)}
   const plume=[];
   if(kinds.includes('plume'))for(let j=0;j<16;j++){const sp=new T.Sprite(new T.SpriteMaterial({map:puffTex,color:'#d4ea5e',transparent:true,opacity:0,depthWrite:false}));sp.userData={ph:j/16,sd:rr(0,6.28)};root.add(sp);plume.push(sp)}
   const ring=new T.Mesh(new T.RingGeometry(.31,.37,40),new T.MeshBasicMaterial({color:'#ff4a3d',side:T.DoubleSide,transparent:true}));ring.rotation.x=-Math.PI/2;ring.position.y=.006;ring.visible=false;root.add(ring);
   root.traverse(o=>o.userData.mgn=k);
   g.bottles.push({b,bad:kinds.length>0,kinds,pulled:false,grp,spin:rr(.35,.6)*(Math.random()<.5?-1:1),plume,ring,glass});
  });
  // camera framed so the bottles sit in the open space above the panel at the bottom of the screen
  ctx.cam.position.set(0,.45,3.2);ctx.cam.lookAt(0,.2,0);g.cam=ctx.cam;g.span=n*.75;
  return g},
 update(g,dt){
  g.t+=dt;
  // keep every bottle in view on narrow screens
  const need=(g.span/2+.3)/(Math.tan(19*Math.PI/180)*g.cam.aspect);g.cam.position.z=Math.max(3.2,need);
  for(const x of g.bottles){
   x.grp.rotation.y+=x.spin*dt;
   x.ring.material.opacity=.6+.4*Math.sin(g.t*6);
   for(const p of x.plume){const u=p.userData;u.ph=(u.ph+dt*.35)%1;
    // a clearly visible yellow-green plume curling up out of the open neck
    p.position.set(Math.sin(u.ph*3+u.sd)*.07,TOP-.02+u.ph*.75,Math.cos(u.ph*2+u.sd)*.04);
    p.scale.setScalar(.1+u.ph*.5);p.material.opacity=Math.min(1,Math.sin(u.ph*Math.PI)*1.3)*.7}
  }},
 click(g,obj){toggle(g,obj.userData.mgn)},
 act(g,name,n){if(name==='t'||name==='key')toggle(g,n)},
 panel(g){
  if(!g.bottles.length)return `<h3>Visual inspection</h3><p>Nothing at the window. The sensor tripped on its own.</p><button class="go" data-act="done">Reset and release the line</button>`;
  const any=g.bottles.some(x=>x.pulled);
  return `<h3>Visual inspection</h3>
  <p>Pull any bottle with <b>trash or an object inside</b>, a <b>sticker</b> on it, or <b>vapor</b> coming out the top. A little water in the bottom is normal. Nothing wrong? It's a false trip: release the line.</p>
  <div class="row">${g.bottles.map((x,k)=>`<button data-act="t" data-n="${k}" class="${x.pulled?'pull':''}">Bottle ${k+1}: ${x.pulled?'Pull':'Pass'}</button>`).join('')}</div>
  <button class="go" data-act="done">${any?'Pull marked bottles, release the line':'All clean: release the line'}</button>
  <div class="note">Click a bottle or press 1–${g.bottles.length} · Enter releases the line · The bottles turn slowly, so watch the back side too</div>`},
 finish(g){
  const lines=[];let ok=true,bad=0;
  g.bottles.forEach((x,k)=>{const b=x.b,name=`Bottle ${k+1}`;
   b.insp=1; // checked (set here, not in start(), so leaving with Esc doesn't mark bottles as checked)
   if(x.bad)bad++;
   if(x.bad&&x.pulled){b.gone=1;R.pulled++;fxs.push({b:at(b.s),t:.5,c:'#ffc21a'});lines.push({ok:true,text:`${name}: pulled. It had ${desc(x)}.`})}
   else if(x.bad){b.d=b.d||(b.dirty?'debris':'smell');R.missed++;ok=false;lines.push({ok:false,text:`${name} had ${desc(x)}. It went down the line.`})}
   else if(x.pulled){b.gone=1;R.wrong++;ok=false;lines.push({ok:false,text:`${name} was clean. A good bottle wasted.`})}
   else lines.push({ok:true,text:`${name} was clean. Passed.`});
  });
  R.b.forEach(b=>{b.hold=0});
  R.st[IX.vis].state='ok';R.fixed++;
  const title=!ok?'Line released, with mistakes':bad?'Good call! Line released.':'False trip. Nothing wrong, line released.';
  say(`Visual window: ${title}`);
  return {title,good:ok,lines}}
};
}
