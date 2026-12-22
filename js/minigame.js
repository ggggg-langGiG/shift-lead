// Shift Lead: machine mini-game framework (loads after render.js, before the mini-games and main.js).
// When a machine trips, pressing E next to it calls mgOpen(i): the floor fades to black, a close-up scene
// of that machine fades in, you do the hands-on task, then it fades back to the floor and the line restarts.
// The rest of the shift keeps running while you're in the close-up.
//
// To add a mini-game for another machine, register MINI['<station key>'] = { start, update, click, act, panel, finish }
// (see mg-visual.js, the template):
//   start(ctx)            build the close-up into ctx.scene, aim ctx.cam; return a game object g
//   update(g,dt)          animate every frame
//   click(g,obj)          a 3D object in the close-up was clicked
//   act(g,name,n)         a panel button with data-act=name data-n=n was pressed (also number keys: act(g,'key',n))
//   panel(g)              HTML for the panel while playing
//   canFinish(g)          optional: return false while the machine can't restart yet (Enter/Done are ignored)
//   finish(g)             apply the outcome to the game; return {title, good, lines:[{ok,text}]} for the results screen
//   orbit                 optional {yaw, pmin, pmax}: the player can turn the close-up (drag the mouse, or arrow keys).
//                         MG.orb.yaw / MG.orb.pitch are the turn and tilt (radians, 0 = the normal view); update() aims
//                         the camera with them. Clicks then count on release, so a drag doesn't also click a bottle.
//                         {full:true} turns all the way round (no yaw limit); {zoom:[min,max]} lets the mouse wheel
//                         zoom: MG.orb.zoom (1 = normal distance, smaller = closer).
// update() keeps running during the results screen, so finish() can start a short "it runs again" animation.
const MINI={};
const MG={on:false,i:-1,def:null,game:null,phase:'',t:0,view:false,result:null,keep:new Set(),orb:{yaw:0,pitch:0},drag:null}; // keep: shared geometries/textures a mini-game reuses (never disposed)
const mgScene=new T.Scene(),mgCam=new T.PerspectiveCamera(38,1,.05,60),mgRay=new T.Raycaster(),mgV=new T.Vector2();
const MG_FADE=.12,MG_RESULT=1.6; // fades are quick (Justin: half a second or less in and out); click or any key skips the result
function mgOpen(i){
 const def=MINI[ST[i].k];if(!def||MG.on)return false;
 Object.assign(MG,{on:true,i,def,game:null,phase:'in',t:0,view:false,result:null,orb:{yaw:0,pitch:0,zoom:1},drag:null});
 if(document.pointerLockElement)document.exitPointerLock();
 for(const k in keys)keys[k]=false;
 selected=-1;
 return true}
// free the GPU memory of the last close-up (geometries, materials, textures), except shared ones in MG.keep
function mgClear(){
 mgScene.traverse(o=>{
  if(o.geometry&&!o.isSprite&&!MG.keep.has(o.geometry))o.geometry.dispose(); // sprites share one built-in geometry
  for(const m of[].concat(o.material||[])){if(m.map&&!MG.keep.has(m.map))m.map.dispose();if(!MG.keep.has(m))m.dispose()}});
 while(mgScene.children.length)mgScene.remove(mgScene.children[0]);
}
function mgBuild(){
 mgClear();
 mgScene.background=null;mgScene.fog=null;
 mgCam.clearViewOffset();MG.fit=0;$('mgGo').hidden=true; // (mg-slots.js shifts the view and shows its green button; every other close-up starts clean)
 mgCam.aspect=stage.clientWidth/stage.clientHeight;mgCam.updateProjectionMatrix();
 MG.game=MG.def.start({scene:mgScene,cam:mgCam,i:MG.i});
 MG.view=true;document.body.classList.add('inMG');mgPanel()} // inMG: the HUD drops its dark backdrops (style.css)
function mgFinish(){
 if(!MG.on||MG.phase!=='play')return;
 if(MG.def.canFinish&&!MG.def.canFinish(MG.game))return;
 MG.result=MG.def.finish(MG.game);MG.phase='result';MG.t=0;mgPanel();
 lockMouse(); // the Done click / Enter press lets us grab the mouse back for the floor
}
// Esc: leave the close-up without finishing (Justin). Nothing is applied: the machine stays down (the line stays
// stopped) until you come back, press E and clear it. Each mini-game only changes the game in finish(), so leaving is
// safe; coming back starts a fresh close-up.
function mgLeave(){
 if(!MG.on||!['in','show','play'].includes(MG.phase))return;
 const i=MG.i,lm=mgLeftEarly();MG.result=null;MG.drag=null;MG.phase='out';MG.t=0;$('mg').hidden=true;
 if(lm){say(lm);return}
 if(!R||!R.st[i])return; // (the baler isn't a station: MG.i -1)
 say(R.st[i].state==='trip'?`Left the ${nm(i)} for now. It stays down until you come back and clear it.`:`Left the ${nm(i)} for now.`)}
 // (the mouse can't be grabbed back from an Esc press: Chrome doesn't count Esc as a click. One click on the floor does it.)
// W / A / S / D (Justin, Dec 19 2026): out of the close-up at once, straight back to walking (player.js then holds the
// key down, so you're already moving). On the results screen the fix is already applied (finish ran); mid-game it's the
// same as Esc: nothing applied, the machine stays down until you come back.
function mgWalk(){if(!MG.on)return;const i=MG.i,mid=['in','show','play'].includes(MG.phase),lm=mid?mgLeftEarly():'';
 mgClose();if(lm)say(lm);else if(mid&&R&&R.st[i])say(R.st[i].state==='trip'?`Left the ${nm(i)} for now. It stays down until you come back and clear it.`:`Left the ${nm(i)} for now.`);
 if(running)lockMouse()} // a key press counts as a user action, so Chrome lets the game grab the mouse back
// optional leave(g) hook (only the washer dose game has one): work already done in the close-up that must count even when
// you walk out without Done (Justin: once the chemical is in, the tank is full). Returns a radio line, or nothing.
function mgLeftEarly(){return MG.game&&MG.def&&MG.def.leave?MG.def.leave(MG.game)||'':''}
function mgClose(){Object.assign(MG,{on:false,view:false,phase:'',game:null,def:null});$('mg').hidden=true;$('mgGo').hidden=true;document.body.classList.remove('inMG');$('fade').style.opacity=0}
// runs every frame while the shift is running
function mgUpdate(dt){
 if(!MG.on)return;
 MG.t+=dt;const f=$('fade').style;
 if(MG.phase==='in'){f.opacity=Math.min(1,MG.t/MG_FADE);if(MG.t>=MG_FADE){mgBuild();MG.phase='show';MG.t=0}}
 else if(MG.phase==='show'){f.opacity=Math.max(0,1-MG.t/MG_FADE);if(MG.t>=MG_FADE){MG.phase='play';MG.t=0}}
 else if(MG.phase==='result'){if(MG.t>=MG_RESULT){MG.phase='out';MG.t=0}}
 else if(MG.phase==='out'){f.opacity=Math.min(1,MG.t/MG_FADE);if(MG.t>=MG_FADE){MG.view=false;$('mg').hidden=true;MG.phase='back';MG.t=0}}
 else if(MG.phase==='back'){f.opacity=Math.max(0,1-MG.t/MG_FADE);if(MG.t>=MG_FADE)mgClose()}
 if(MG.view&&MG.game)MG.def.update(MG.game,dt);
}
// close-ups draw straight to the screen without the floor's filmic tone mapping (parts.js), so they look as designed
// Short phone screens only (touch mode, 520 px or less tall): shrink / lift the picture so the working part of the close-up
// sits above the panel, the way mg-slots.js fitView does for the 12 slots. [top y,z, bottom y,z] in each close-up's scene.
const MGFIT={decap:[1.95,0,0,.36],vis:[1.18,0,-.06,.4],chem:[2.72,0,0,.5],rej:[1.02,0,0,.8],baler:[1.75,.2,-.05,.6],motor:[.95,0,-.62,.3]};
function mgFit(){
 const k0=MGFIT[Object.keys(MGFIT).find(k=>MINI[k]===MG.def)],pn=$('mg');if(!k0)return;
 if(!TCH.on||innerHeight>520){if(MG.fit){MG.fit=0;mgCam.clearViewOffset()}return}
 const W=stage.clientWidth,H=stage.clientHeight,pt=pn.hidden?H:pn.offsetTop;
 if(MG.phase!=='result'&&MG.phase!=='out')MG.fit=Math.min(MG.fit||H,pt); // the tallest panel so far: the picture doesn't jump when a message line comes and goes
 mgCam.clearViewOffset();mgCam.updateMatrixWorld();
 const py=(y,z)=>(1-new T.Vector3(mgCam.position.x,y,z).project(mgCam).y)/2*H,yt=py(k0[0],k0[1]),yb=py(k0[2],k0[3]),m=6,hf=MG.fit||H;
 const k=Math.min(1,Math.max(.3,(hf-2*m)/(yb-yt)));
 mgCam.setViewOffset(W*k,H*k,(W*k-W)/2,(yt+yb)/2*k-hf/2,W,H)}
function mgRender(){mgCam.aspect=stage.clientWidth/stage.clientHeight;mgCam.updateProjectionMatrix();mgFit();const tmp=ren.toneMapping;ren.toneMapping=T.NoToneMapping;ren.render(mgScene,mgCam);ren.toneMapping=tmp}
function mgPanel(){
 const el=$('mg');el.hidden=false;
 if(MG.phase==='result'&&MG.result){const r=MG.result;
  el.innerHTML=`<h3 class="${r.good?'ok':'bad'}">${r.title}</h3><ul>${r.lines.map(l=>`<li class="${l.ok?'ok':'bad'}">${l.ok?'✔':'✖'} ${l.text}</li>`).join('')}</ul>`;return}
 const ph=MG.def.panel(MG.game);if(!ph){el.hidden=true;return} // a game with no panel text (the robots): no panel at all while playing
 el.innerHTML=ph+'<p class="mgEsc"><kbd>Esc</kbd> or <kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd> leave for now'+(MG.i>=0?' (it stays down)':'')+'</p>';
}
$('mg').addEventListener('click',e=>{const b=e.target.closest('[data-act]');if(!b||!MG.on||MG.phase!=='play')return;
 if(b.dataset.act==='done')mgFinish();else{MG.def.act(MG.game,b.dataset.act,+b.dataset.n);mgPanel()}});
// called from player.js input handlers while a mini-game is open
const ORBK={arrowleft:[-1,0],arrowright:[1,0],arrowup:[0,1],arrowdown:[0,-1]}; // up = look from higher, down = drop to bottle level (WASD leaves now: mgWalk)
function mgTurn(dy,dp){const o=MG.def&&MG.def.orbit;if(!o)return;
 MG.orb.yaw=o.full?MG.orb.yaw+dy:Math.max(-o.yaw,Math.min(o.yaw,MG.orb.yaw+dy));MG.orb.pitch=Math.max(o.pmin,Math.min(o.pmax,MG.orb.pitch+dp))}
// mouse wheel in a close-up that can zoom
function mgZoom(dy){const o=MG.def&&MG.def.orbit;if(!o||!o.zoom||MG.phase!=='play')return;MG.orb.zoom=Math.max(o.zoom[0],Math.min(o.zoom[1],MG.orb.zoom*Math.exp(dy*.001)))}
function mgKey(k,rep){
 if(ORBK[k]&&MG.phase==='play'){mgTurn(ORBK[k][0]*.06,ORBK[k][1]*.04);return} // held arrow keys keep turning
 if(rep)return;
 if(MG.phase==='result'){MG.t=MG_RESULT;return}if(MG.phase!=='play')return;
 if(k==='enter'){mgFinish();return}
 if(/^[1-9]$/.test(k)){MG.def.act(MG.game,'key',+k-1);mgPanel()}}
// mouse: a mini-game that can be turned clicks on release (unless the mouse was dragged); others click on press
function mgDown(e){if(MG.def&&MG.def.orbit&&MG.phase==='play'){MG.drag={x:e.clientX,y:e.clientY,moved:false};try{cv.setPointerCapture(e.pointerId)}catch(_){}return}mgClick(e)}
function mgMove(e){const d=MG.drag;if(!d)return;const dx=e.clientX-d.x,dy=e.clientY-d.y;
 if(!d.moved&&Math.hypot(dx,dy)<5)return;d.moved=true;mgTurn(-dx*.0025,dy*.002); /* slower (Justin, Dec 20 2026: the robot close-up spun "crazy fast"; was .006 / .004) */d.x=e.clientX;d.y=e.clientY}
function mgUp(e){const d=MG.drag;if(!d)return;MG.drag=null;if(!d.moved)mgClick(e)}
function mgClick(e){if(MG.phase==='result'){MG.t=MG_RESULT;return}if(MG.phase!=='play'||!MG.game)return;
 const r=cv.getBoundingClientRect();mgV.set((e.clientX-r.left)/r.width*2-1,-((e.clientY-r.top)/r.height)*2+1);mgRay.setFromCamera(mgV,mgCam);
 let h=mgRay.intersectObjects(mgScene.children,true).find(x=>x.object.isMesh);
 // short phone screens, conveyor motor: a finger is fatter than a bolt or the reset button, so a near miss (14 px) counts
 if(MG.fit&&MG.def===MINI.motor){const small=q=>q&&(q.object.userData.bolt||['reset','debris','coupling','spare','broken'].includes(q.object.userData.part));
  for(let n=0;n<16&&!small(h);n++){const a=n*Math.PI/4,d=n<8?7:14;
   mgV.set((e.clientX+Math.cos(a)*d-r.left)/r.width*2-1,-((e.clientY+Math.sin(a)*d-r.top)/r.height)*2+1);mgRay.setFromCamera(mgV,mgCam);
   const q=mgRay.intersectObjects(mgScene.children,true).find(x=>x.object.isMesh);if(small(q))h=q}}
 if(h){MG.def.click(MG.game,h.object);mgPanel()}}
