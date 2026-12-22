// fkcam.js: forklift driver add-on (loads after fkplay.js; later definitions of fkplay.js globals replace them)
// ---------- Forklift Driver: seated first-person camera (Justin, Dec 21 2026: "the camera's shaking around a lot when
// I'm driving the forklift. So maybe forklift is only first person view", "a little bit of camera turn left and right") ----------
// fkplay.js wraps drawMain and calls fkCam() just before each frame is drawn while FK.on; this is that fkCam (it took over from a chase
// camera). The camera is bolted to the truck: its position and heading come straight from the drawn truck group (f.g),
// with no easing, no collision pull-in and no swing, so it can't wobble. The seat eye comes from FK_SEAT.eyeLocal
// (people.js / scene.js, worker-1: the lead seated in the truck) when it's there, else FKC_EYE (truck-local metres:
// forks point +z, seat top 1.12 at z -.45, steering wheel at z .12). Head bone positions (FK_SEAT.eye()) are NOT used:
// they move with the driving clip.
// Mouse look is limited: yaw ±FKC_YAW off straight ahead, pitch FKC_P0 ±FKC_PIT; when the mouse (or a touch drag) has
// been still FKC_IDLE s it eases back to straight ahead. C.yaw / C.pitch (player.js) hold the look, clamped here every
// frame so they never pile up past the limits. V does nothing (fkplay.js swallows it); the wheel isn't ours (fkwheel.js).
// The seated driver's head (or, without FK_SEAT, the truck's own driver figure) is hidden while this camera is on, and
// the near plane is FKC_NEAR so the dash, wheel and mast don't clip. Leaving forklift mode puts everything back; the
// lead's camera (render.js, third / first person as saved) sets its own position and fov every frame.
const FKC_EYE=[0,2.0,-.36],FKC_YAW=35*Math.PI/180,FKC_P0=.06,FKC_PIT=15*Math.PI/180,FKC_IDLE=.6,FKC_BACK=2.6,FKC_NEAR=.03;
const FKC={on:false,f:null,yaw:0,pitch:FKC_P0,idle:0,near0:.1,hid:null,dbg:null};
const fkcSeat=f=>{const s=typeof FK_SEAT!=='undefined'?FK_SEAT:window.FK_SEAT;return s&&(!s.f||s.f===f)?s:null};
// hide whatever would sit over the lens; remembers how it was so fkcOff can put it back
function fkcHide(f){const s=fkcSeat(f);
 if(s&&typeof s.hideHead==='function'){if(FKC.hid!=='seat'){fkcShow();try{s.hideHead(true)}catch(e){}FKC.hid='seat'}return}
 if(FKC.hid&&FKC.hid!=='seat'&&FKC.hid.f===f)return;fkcShow();
 const objs=[];if(f.drv&&f.drv.wrap)objs.push(f.drv.wrap);if(f.boxMan)objs.push(...f.boxMan); // (no FK_SEAT: the truck's own driver)
 FKC.hid={f,objs:objs.map(o=>[o,o.visible])};objs.forEach(o=>o.visible=false)}
function fkcShow(){const h=FKC.hid;FKC.hid=null;if(!h)return;
 if(h==='seat'){const s=typeof FK_SEAT!=='undefined'?FK_SEAT:window.FK_SEAT;if(s&&typeof s.hideHead==='function')try{s.hideHead(false)}catch(e){}return}
 h.objs.forEach(([o,v])=>o.visible=v)}
function fkcOff(){if(!FKC.on)return;FKC.on=false;FKC.f=null;fkcShow();
 if(cam.near!==FKC.near0){cam.near=FKC.near0;cam.updateProjectionMatrix()}}
function fkCam(){const f=FK.f;if(!f||!f.g)return;const dt=FK.camDt||1/60;
 if(!FKC.on||FKC.f!==f){FKC.on=true;FKC.f=f;FKC.near0=cam.near===FKC_NEAR?.1:cam.near;C.yaw=0;C.pitch=FKC_P0;FKC.yaw=0;FKC.pitch=FKC_P0;FKC.idle=0}
 // look: anything that moved C since last frame is the player's input (mouse, touch drag); clamp it, else ease home
 let y=C.yaw,p=C.pitch;const moved=Math.abs(y-FKC.yaw)>1e-6||Math.abs(p-FKC.pitch)>1e-6;
 y=Math.max(-FKC_YAW,Math.min(FKC_YAW,y));p=Math.max(FKC_P0-FKC_PIT,Math.min(FKC_P0+FKC_PIT,p));
 if(moved)FKC.idle=0;else FKC.idle+=dt;
 if(FKC.idle>FKC_IDLE){const k=1-Math.exp(-FKC_BACK*dt);y-=y*k;p+=(FKC_P0-p)*k;if(Math.abs(y)<1e-4)y=0;if(Math.abs(p-FKC_P0)<1e-4)p=FKC_P0}
 C.yaw=FKC.yaw=y;C.pitch=FKC.pitch=p;
 // eye: truck-local point -> world, from the drawn truck itself (rigid)
 const s=fkcSeat(f),e=s&&s.eyeLocal?[s.eyeLocal.x,s.eyeLocal.y,s.eyeLocal.z]:FKC_EYE,hd=f.g.rotation.y,sn=Math.sin(hd),cs=Math.cos(hd),g=f.g.position;
 const ex=g.x+e[0]*cs+e[2]*sn,ey=g.y+e[1],ez=g.z-e[0]*sn+e[2]*cs;
 cam.position.set(ex,ey,ez);
 const a=hd+y,cp=Math.cos(p);cam.lookAt(ex+Math.sin(a)*cp,ey-Math.sin(p),ez+Math.cos(a)*cp);
 const fov=(typeof SET!=='undefined'&&SET.fov)||70;let upd=false;
 if(cam.fov!==fov){cam.fov=fov;upd=true}if(cam.near!==FKC_NEAR){cam.near=FKC_NEAR;upd=true}if(upd)cam.updateProjectionMatrix();
 player.visible=false;fkcHide(f);FK.camK=1}
// after fkplay.js's wrapper: put the lead's camera back whenever the forklift camera isn't the one drawing
{const draw1=drawMain;drawMain=function(){const r=draw1.apply(this,arguments);
 if(FKC.on&&!(FK.on&&FK.f&&running&&!INTRO.on&&!TITLE.on&&!MG.view))fkcOff();return r}}
