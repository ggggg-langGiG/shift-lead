// fkwheel.js: forklift driver add-on (loads after fkplay.js; later definitions of fkplay.js globals replace them)
// Mouse wheel lifts the forks (Justin, Dec 21 2026: "the lift ... I'd rather it be the scroll wheel"). While FK.on a
// capture-phase wheel listener on window takes every wheel event before player.js's camera zoom (or anything else) sees
// it: wheel up = forks up, down = down, FKW_NOTCH m per notch (a 100 px notch; trackpads add up their small deltas, any
// deltaMode). It only moves a target height (FKW.tgt, clamped to FK_CMIN..FK_CMAX, fkplay.js's limits); fkTick is
// wrapped so after fkplay.js's own frame the carriage eases toward it (FKW_EASE), never faster than FK_LIFT, like ↑ / ↓.
// ↑ / ↓ / Page Up / Down still work (fkplay.js); while they're held, or an E pick-up / set-down runs (FK.act), or the
// truck changes, the target just follows the carriage. Outside forklift mode nothing here touches the wheel.
const FKW_NOTCH=.06,FKW_PX=100,FKW_EASE=9;   // m per notch, px per notch, 1/s
const FKW={tgt:null,f:null};
const fkwClamp=y=>Math.max(typeof FK_CMIN==='number'?FK_CMIN:WHF_CAR0,Math.min(FK_CMAX,y));
addEventListener('wheel',e=>{if(!FK.on)return;
 const live=fkLive();
 // paused / a close-up / the editor: let menus scroll, but the wheel still never zooms the forklift's camera
 if(!live){if(e.target===cv&&!MG.on){e.preventDefault();e.stopImmediatePropagation()}return}
 e.preventDefault();e.stopImmediatePropagation();
 const f=FK.f;if(!f||FK.act||f.cy==null)return;
 const px=e.deltaY*(e.deltaMode===1?33:e.deltaMode===2?800:1);
 if(FKW.tgt==null||FKW.f!==f){FKW.tgt=f.cy;FKW.f=f}
 FKW.tgt=fkwClamp(FKW.tgt-px/FKW_PX*FKW_NOTCH)},{capture:true,passive:false});
{const tick0=fkTick;fkTick=function(dt){const r=tick0.apply(this,arguments);const f=FK.f;
 if(!f||f.cy==null){FKW.tgt=null;return r}
 const K=FK.keys;
 if(FKW.f!==f||FKW.tgt==null||FK.act||K.arrowup||K.arrowdown||K.pageup||K.pagedown){FKW.f=f;FKW.tgt=f.cy;return r}
 FKW.tgt=fkwClamp(FKW.tgt);const d=FKW.tgt-f.cy;
 if(Math.abs(d)<1e-4)f.cy=FKW.tgt;
 else{const s=Math.max(-FK_LIFT*dt,Math.min(FK_LIFT*dt,d*Math.min(1,FKW_EASE*dt)));
  // (through fkplay.js's fkLiftTo: it picks a rack up / sets it down on the way and stops at whatever the forks would hit)
  if(typeof fkLiftTo==='function'){fkLiftTo(f,fkwClamp(f.cy+s));if(FK.forkWhy)FKW.tgt=f.cy}else f.cy=fkwClamp(f.cy+s)}
 if(f.car)f.car.position.y=f.cy; // (fkplay.js already placed the truck this frame)
 return r}}
