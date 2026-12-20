// Shift Lead: wall decor (loads after plant.js; buildPlant calls buildDecor). Justin, Dec 20 2026.
//
// 1. "The Eye Is Always Watching": huge worn stencilled dark-red paint high on the inside of the dock wall (the robots'
//    wall, behind the watcher eye over the rack line). Placed from the washer's point of view: the ray from a person
//    standing at the washer through the eye hits the wall there; the words go either side of that point on one line, with a
//    gap as wide as the eye looks from there: "The Eye Is" [the eye] "Always Watching".
// 2. Posters and signs on the other three walls (original flat retro safety-poster art drawn on canvas; no real names,
//    logos or brands). The walls are full of windows (1.4-9 m) and rack stacks (to ~5 m) with the catwalk at 6.2 m, so
//    they hang on plain wall above the catwalk rail (8.3 m up) or over the windows (9.4 m up), clear of columns, the
//    catwalk ladders and both doors (scene.js buildHall records each wall's holes and columns: HALL.walls).
// Everything is a plane a few cm off the wall face (clear of the panel seams), tone mapped, with polygon offset (no
// z-fighting), in `world` (rebuilt with the layout). The canvases are drawn once and kept (DECOR.cv).
const DECOR={cv:{}};
const EYE_TXT={col:'#5c0f0b',cap:2.0}; // paint colour; letter height (m)
const DECOR_OFF=.345; // plane distance from the wall's middle line (the face is at .3, the panel seams stick out to .32)
// a plane of w x h metres with canvas texture tex, against a wall: centre (x,y,z), facing along (nx,nz)
function wallPlane(tex,w,h,x,y,z,nx,nz,opts){
 const m=new T.MeshStandardMaterial(Object.assign({map:tex,roughness:.88,metalness:0,transparent:true,alphaTest:.04,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-4},opts||{}));
 const o=new T.Mesh(new T.PlaneGeometry(w,h),m);o.position.set(x,y,z);o.rotation.y=Math.atan2(nx,nz);o.receiveShadow=true;o.renderOrder=1;world.add(o);return o}
function decorTex(key,W,H,draw){let c=DECOR.cv[key];if(!c){c=document.createElement('canvas');c.width=W;c.height=H;draw(c.getContext('2d'),W,H);DECOR.cv[key]=c}
 const t=new T.CanvasTexture(c);t.encoding=T.sRGBEncoding;t.anisotropy=typeof ANISO!=='undefined'?ANISO:8;return t}
const DSEED=a=>()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};

// ---------- the big stencilled text ----------
const STENCIL_FONT=(px)=>`900 ${px}px Impact, "Arial Black", "Franklin Gothic Heavy", sans-serif`;
// one line of worn stencil paint: letters with stencil bridges, overspray, drips, flaking; returns [canvas width in m]
function stencilLine(key,text){const PX=300,pad=60,rnd=DSEED(key.length*977+text.length);
 const mc=document.createElement('canvas').getContext('2d');mc.font=STENCIL_FONT(PX);const tw=mc.measureText(text).width+pad*2;
 const W=Math.ceil(tw),H=PX+260; // room under the letters for drips
 const tex=decorTex(key,W,H,(x,W,H)=>{
  const base=60+PX*.86; // baseline
  x.font=STENCIL_FONT(PX);x.textBaseline='alphabetic';x.fillStyle=EYE_TXT.col;
  // overspray: a soft haze round the letters
  x.save();x.filter='blur(10px)';x.globalAlpha=.16;x.fillText(text,pad,base);x.restore();
  x.globalAlpha=1;x.fillText(text,pad,base);
  // stencil bridges: thin gaps through every letter (where a stencil's ties hold the inside of the letter)
  x.globalCompositeOperation='destination-out';let cx=pad;
  for(const ch of text){const cw=x.measureText(ch).width;if(ch!==' '){x.fillRect(cx+cw*.5-3,base-PX*.74,6,PX*.2);x.fillRect(cx+cw*.5-3,base-PX*.3,6,PX*.18)}cx+=cw}
  // flaking and wear: blotches and speckles taken out of the paint
  for(let k=0;k<1100;k++){const r=rnd()*rnd()*6+.8;x.globalAlpha=.2+rnd()*.6;x.beginPath();x.arc(rnd()*W,40+rnd()*(PX+40),r,0,7);x.fill()}
  for(let k=0;k<22;k++){x.globalAlpha=.15+rnd()*.25;x.beginPath();x.ellipse(rnd()*W,60+rnd()*PX,20+rnd()*60,8+rnd()*20,rnd()*3,0,7);x.fill()}
  x.globalAlpha=1;x.globalCompositeOperation='source-over';
  // drips: paint ran down from the bottom of some letters
  x.fillStyle=EYE_TXT.col;cx=pad;
  for(const ch of text){const cw=x.measureText(ch).width;if(ch!==' '&&rnd()<.55){const n=1+(rnd()<.4?1:0);for(let k=0;k<n;k++){const dx=cx+cw*(.2+rnd()*.6),L=30+rnd()*190,w=4+rnd()*6;
   x.globalAlpha=.75;x.fillRect(dx-w/2,base-8,w,L);x.beginPath();x.arc(dx,base-8+L,w*.8,0,7);x.fill()}}cx+=cw}
  x.globalAlpha=1});
 return {tex,w:W/PX*EYE_TXT.cap/.72,h:H/PX*EYE_TXT.cap/.72,base:(60+PX*.86)/H}} // (Impact's capitals are ~.72 of the font size)

function buildEyeText(){const L=dockInfo,e=watchers[0];if(!L||!e)return;
 const {alongX,sg,wl}=L,face=wl-sg*DECOR_OFF;
 // standing at the washer (its middle, eye height of the lead), looking at the eye
 const ws=ST.map((s,i)=>s.wash?stObj[i]:null).filter(Boolean);if(!ws.length)return;
 const C=new T.Vector3(ws.reduce((a,o)=>a+o.cx,0)/ws.length,1.9,ws.reduce((a,o)=>a+o.cz,0)/ws.length),E=new T.Vector3(e.x,EYE_Y,e.z);
 const cn=alongX?C.z:C.x,en=alongX?E.z:E.x,t=(face-cn)/((en-cn)||1e-6);
 const H=C.clone().lerp(E,t);
 // From the washer the eye covers a big patch of that wall (its ball looks ~5 m across there), so the words go either
 // side of it on one line, at the height the eye hits: "The Eye Is" [the eye] "Always Watching". gapH: half the patch
 // the eye covers, plus a margin. The whole line is slid along the wall if it would run off an end.
 const er=.62*EYE_K*H.distanceTo(C)/E.distanceTo(C),gapH=er+.45,cap=EYE_TXT.cap;
 const yb=Math.max(6.4,Math.min(HH-1.2-cap,H.y-cap/2)); // baseline: capitals centred on the hit point (above the doors and racks, under the roof)
 const nx=alongX?0:-sg,nz=alongX?-sg:0,ru=alongX?nz:-nx; // ru: which way "right" runs along the wall (u), seen from inside
 // Justin (Dec 20 2026): from the washer the yellow wall columns stood in front of "Always Watching". The columns stand
 // .455 m in front of the painted face, so each one hides a strip of wall as seen from the washer (projected from C):
 // the words must keep clear of those strips. Choices, in order: split round the eye (full size, then 85%); the two
 // halves stacked on one side of the eye ("The Eye Is" over "Always Watching", the bigger of the two sides, at least
 // 60%); the whole line left of the eye (as seen from inside), shrunk as far as needed (down to 50%).
 // Then (Justin, Dec 20 2026: "a yellow pole in front of the wall where it says the eye is always watching ... get that
 // taken out"): any column whose strip still crosses the words is taken out (column, base plate, collider; scene.js
 // keeps their parts in dockInfo.pilObj), and the words are placed again with the wall it freed.
 const u=alongX?H.x:H.z,w0=L.lo+1.5,w1=L.hi-1.5,cn2=alongX?C.z:C.x,dC=Math.abs(face-cn2),cu=alongX?C.x:C.z,f=dC/Math.max(.5,dC-.455);
 const strip=p=>[cu+(p-cu)*f-.275*f-.35,cu+(p-cu)*f+.275*f+.35];
 const L1=stencilLine('eye1','The Eye Is'),L2=stencilLine('eye2','Always Watching'),LF=stencilLine('eye0','The Eye Is Always Watching');
 const SP=1.6; // stacked: baseline to baseline, in capitals (the top line's drips stay clear of the bottom line's letters)
 const plan=pil=>{const blk=pil.map(strip),clear=(a,b)=>{const lo=Math.min(a,b),hi=Math.max(a,b);return lo>=w0&&hi<=w1&&blk.every(([p,q])=>hi<p||lo>q)};
  for(const k of[1,.85])if(clear(u-ru*gapH,u-ru*(gapH+L1.w*k))&&clear(u+ru*gapH,u+ru*(gapH+L2.w*k)))
   return {how:'split '+k,blk,put:[[L1,u-ru*(gapH+L1.w*k/2),k,yb],[L2,u+ru*(gapH+L2.w*k/2),k,yb]],span:[[u-ru*gapH,u-ru*(gapH+L1.w*k)],[u+ru*gapH,u+ru*(gapH+L2.w*k)]]};
  let st=null;for(const sd of[-1,1]){let k=1;for(;k>=.6-1e-9;k-=.02)if(clear(u+sd*ru*gapH,u+sd*ru*(gapH+L2.w*k)))break;if(k>=.6-1e-9&&(!st||k>st.k+1e-9))st={k,sd}}
  if(st){const {k,sd}=st,ck=cap*k,b1=Math.max(6.4+ck*SP,Math.min(HH-1.2-ck,H.y+(ck*SP-ck)/2)),b2=b1-ck*SP,mid=w=>u+sd*ru*(gapH+L2.w*k/2);
   return {how:'stacked '+(sd<0?'left ':'right ')+k.toFixed(2),blk,put:[[L1,mid(),k,b1],[L2,mid(),k,b2]],span:[[u+sd*ru*gapH,u+sd*ru*(gapH+L2.w*k)]]}}
  let k=1;for(;k>.5;k-=.05)if(clear(u-ru*gapH,u-ru*(gapH+LF.w*k)))break;
  return {how:'left '+k.toFixed(2),blk,put:[[LF,u-ru*(gapH+LF.w*k/2),k,yb]],span:[[u-ru*gapH,u-ru*(gapH+LF.w*k)]]}};
 const cols=L.pilObj&&L.pilObj.length===(L.pil||[]).length?L.pilObj:(L.pil||[]).map(u=>({u}));
 let pl=plan(cols.map(o=>o.u));
 const hide=cols.filter(o=>{const [p,q]=strip(o.u);return pl.span.some(([a,b])=>Math.max(a,b)>=p&&Math.min(a,b)<=q)});
 const cut=[];
 for(const o of hide){if(!o.m||!o.c)continue; // (no parts recorded: leave it)
  o.m.forEach(m=>{if(m.parent)m.parent.remove(m);m.geometry.dispose()});const i=colliders.indexOf(o.c);if(i>=0)colliders.splice(i,1);
  const j=L.pil.indexOf(o.u);if(j>=0)L.pil.splice(j,1);cut.push(+o.u.toFixed(2))}
 if(cut.length){if(typeof sun!=='undefined')sun.shadow.needsUpdate=true;pl=plan(L.pil)}
 const put=(Ln,uc,k,b)=>{const yc=b+(Ln.base-.5)*Ln.h*k,[x,z]=alongX?[uc,face]:[face,uc];wallPlane(Ln.tex,Ln.w*k,Ln.h*k,x,yc,z,nx,nz,{roughness:.95})};
 pl.put.forEach(a=>put(...a));
 EYE_TXT.at={u,how:pl.how,blk:pl.blk,cut,span:pl.span,hit:[+H.x.toFixed(2),+H.y.toFixed(2),+H.z.toFixed(2)],yb,gapH,C:C.toArray(),w:[L1.w,L2.w,LF.w]}}

// ---------- posters ----------
// each: key, size (m), draw(ctx,W,H) on a canvas of 512 px per metre-ish
const POSTERS=[
 {k:'safety',w:2.2,h:2.9,draw:posterSafety},
 {k:'smile',w:2.2,h:2.9,draw:posterSmile},
 {k:'team',w:2.2,h:2.9,draw:posterTeam},
 {k:'days',w:3.2,h:2.2,draw:posterDays},
 {k:'hard',w:2.2,h:2.9,draw:posterHard},
 {k:'water',w:2.2,h:2.9,draw:posterWater}];
// text helpers: centred bold lines that fit the width
function pText(x,lines,cx,y0,size,col,W,lh){x.fillStyle=col;x.textAlign='center';x.textBaseline='alphabetic';
 lines.forEach((s,i)=>{let px=size;x.font=`900 ${px}px "Arial Black", Impact, sans-serif`;while(x.measureText(s).width>W&&px>10){px-=2;x.font=`900 ${px}px "Arial Black", Impact, sans-serif`}x.fillText(s,cx,y0+i*(lh||size*1.15))})}
// the common poster bits: paper, a border, a little wear, tape on the corners
function pFrame(x,W,H,bg,border){x.fillStyle=bg;x.fillRect(0,0,W,H);x.lineWidth=W*.035;x.strokeStyle=border;x.strokeRect(W*.03,W*.03,W-W*.06,H-W*.06)}
function pWear(x,W,H,seed){const r=DSEED(seed);
 // faded, a bit sun-bleached toward the top, specks, a crease, and tape on two corners
 const g=x.createLinearGradient(0,0,0,H);g.addColorStop(0,'rgba(255,250,235,.14)');g.addColorStop(1,'rgba(60,40,20,.10)');x.fillStyle=g;x.fillRect(0,0,W,H);
 for(let k=0;k<500;k++){x.fillStyle=`rgba(${r()<.5?'40,30,20':'255,255,240'},${.03+r()*.07})`;x.fillRect(r()*W,r()*H,1+r()*3,1+r()*3)}
 x.strokeStyle='rgba(255,255,255,.10)';x.lineWidth=3;x.beginPath();x.moveTo(0,H*(.3+r()*.4));x.lineTo(W,H*(.3+r()*.4));x.stroke();
 x.fillStyle='rgba(235,228,200,.78)';for(const [cx,cy,a] of[[W*.06,H*.03,-.6],[W*.94,H*.03,.6]]){x.save();x.translate(cx,cy);x.rotate(a);x.fillRect(-W*.08,-W*.025,W*.16,W*.05);x.restore()}}
function hardHat(x,cx,cy,s,col){x.fillStyle=col;x.beginPath();x.arc(cx,cy,s,Math.PI,0);x.fill();
 x.fillRect(cx-s*1.35,cy-s*.02,s*2.7,s*.22);x.fillStyle='rgba(0,0,0,.18)';x.fillRect(cx-s*.12,cy-s*.98,s*.24,s*.96); // brim and ridge
 x.fillStyle='rgba(255,255,255,.35)';x.beginPath();x.ellipse(cx-s*.45,cy-s*.55,s*.18,s*.32,-.5,0,7);x.fill()}
function posterSafety(x,W,H){pFrame(x,W,H,'#f4c21a','#1d2a44');
 // a big hard hat over a thumbs-up
 hardHat(x,W/2,H*.43,W*.27,'#e8571c');
 x.fillStyle='#f0c9a0';x.strokeStyle='#1d2a44';x.lineWidth=8;const hx=W/2,hy=H*.6;
 x.beginPath();x.roundRect?x.roundRect(hx-W*.13,hy,W*.26,H*.14,18):x.rect(hx-W*.13,hy,W*.26,H*.14);x.fill();x.stroke();
 x.beginPath();x.roundRect?x.roundRect(hx-W*.06,hy-H*.1,W*.09,H*.13,14):x.rect(hx-W*.06,hy-H*.1,W*.09,H*.13);x.fill();x.stroke(); // the thumb
 for(let k=1;k<4;k++){x.beginPath();x.moveTo(hx-W*.13,hy+k*H*.035);x.lineTo(hx+W*.06,hy+k*H*.035);x.stroke()}
 pText(x,['Safety Is'],W/2,H*.15,W*.16,'#1d2a44',W*.84);pText(x,["Everyone's Job"],W/2,H*.86,W*.12,'#1d2a44',W*.86);
 // hazard stripes along the bottom
 x.save();x.beginPath();x.rect(W*.06,H*.9,W*.88,H*.05);x.clip();for(let k=-2;k<20;k++){x.fillStyle=k%2?'#1d2a44':'#f4c21a';x.beginPath();x.moveTo(W*.06+k*W*.06,H*.95);x.lineTo(W*.06+(k+1)*W*.06,H*.95);x.lineTo(W*.06+(k+2)*W*.06,H*.9);x.lineTo(W*.06+(k+1)*W*.06,H*.9);x.fill()}x.restore();
 pWear(x,W,H,11)}
function gear(x,cx,cy,r,teeth,col,rot){x.save();x.translate(cx,cy);x.rotate(rot||0);x.fillStyle=col;x.beginPath();
 for(let k=0;k<teeth*2;k++){const a=k/(teeth*2)*Math.PI*2,rr=k%2?r:r*1.18;x.lineTo(Math.cos(a-.12)*rr,Math.sin(a-.12)*rr);x.lineTo(Math.cos(a+.12)*rr,Math.sin(a+.12)*rr)}
 x.closePath();x.fill();x.globalCompositeOperation='destination-out';x.beginPath();x.arc(0,0,r*.38,0,7);x.fill();x.restore()}
function posterTeam(x,W,H){pFrame(x,W,H,'#1f5fa8','#f4f1e6');
 // three meshing gears, each a different colour
 gear(x,W*.36,H*.42,W*.17,10,'#f4c21a',.1);gear(x,W*.66,H*.36,W*.13,8,'#e8571c',.3);gear(x,W*.62,H*.6,W*.11,8,'#f4f1e6',.05);
 pText(x,['Teamwork'],W/2,H*.15,W*.17,'#f4f1e6',W*.84);pText(x,['Makes The','Dream Work'],W/2,H*.79,W*.12,'#f4f1e6',W*.84,W*.13);
 pWear(x,W,H,23)}
function posterHard(x,W,H){pFrame(x,W,H,'#d9442c','#f6ead0');
 // a cartoon alarm clock with raised eyebrows
 const cx=W/2,cy=H*.48,r=W*.25;x.fillStyle='#f6ead0';
 for(const s of[-1,1]){x.beginPath();x.arc(cx+s*r*.75,cy-r*.95,r*.3,0,7);x.fill()}
 x.beginPath();x.arc(cx,cy,r,0,7);x.fill();x.lineWidth=W*.025;x.strokeStyle='#2a1d1a';x.stroke();
 x.fillStyle='#2a1d1a';for(let k=0;k<12;k++){const a=k/12*Math.PI*2;x.fillRect(cx+Math.cos(a)*r*.8-3,cy+Math.sin(a)*r*.8-3,6,6)}
 x.lineCap='round';x.lineWidth=W*.022;x.beginPath();x.moveTo(cx,cy);x.lineTo(cx+r*.05,cy-r*.6);x.moveTo(cx,cy);x.lineTo(cx+r*.45,cy+r*.15);x.stroke();
 x.lineWidth=W*.018;for(const s of[-1,1]){x.beginPath();x.moveTo(cx+s*r*.55,cy-r*1.25);x.lineTo(cx+s*r*.2,cy-r*1.35);x.stroke()} // eyebrows
 pText(x,['Working Hard'],W/2,H*.15,W*.13,'#f6ead0',W*.86);pText(x,['Or Hardly','Working?'],W/2,H*.8,W*.13,'#f6ead0',W*.86,W*.14);
 pWear(x,W,H,37)}
function eyeArt(x,cx,cy,r,lid){x.fillStyle='#f3efe6';x.beginPath();x.ellipse(cx,cy,r*1.6,r,0,0,7);x.fill();
 x.fillStyle='#b8321f';x.beginPath();x.arc(cx,cy,r*.72,0,7);x.fill();x.fillStyle='#050505';x.beginPath();x.arc(cx,cy,r*.32,0,7);x.fill();
 x.fillStyle='rgba(255,255,255,.8)';x.beginPath();x.arc(cx-r*.2,cy-r*.22,r*.1,0,7);x.fill();
 x.lineWidth=r*.14;x.strokeStyle=lid;x.beginPath();x.ellipse(cx,cy,r*1.6,r,0,0,7);x.stroke();
 for(let k=0;k<7;k++){const a=Math.PI*(1.15+k*.117),px=cx+Math.cos(a)*r*1.6,py=cy+Math.sin(a)*r;x.beginPath();x.moveTo(px,py);x.lineTo(px+Math.cos(a)*r*.35,py+Math.sin(a)*r*.45);x.stroke()}}
function posterSmile(x,W,H){pFrame(x,W,H,'#15171c','#f4c21a');
 eyeArt(x,W/2,H*.42,W*.17,'#f4c21a');
 x.strokeStyle='#f4c21a';x.lineWidth=W*.03;x.lineCap='round';x.beginPath();x.arc(W/2,H*.5,W*.3,Math.PI*.2,Math.PI*.8);x.stroke(); // a smile under it
 pText(x,['Smile!'],W/2,H*.17,W*.2,'#f4c21a',W*.84);pText(x,["You're Being","Watched"],W/2,H*.8,W*.11,'#f3efe6',W*.84,W*.13);
 pWear(x,W,H,41)}
function posterDays(x,W,H){x.fillStyle='#2f6b3a';x.fillRect(0,0,W,H);x.fillStyle='#f4f1e6';x.fillRect(W*.04,H*.3,W*.92,H*.64);
 x.lineWidth=W*.012;x.strokeStyle='#1c3f23';x.strokeRect(W*.02,H*.02,W*.96,H*.96);
 pText(x,['Days Without An Incident'],W/2,H*.2,W*.075,'#f4f1e6',W*.9);
 // the flip number: 0, red
 x.fillStyle='#22262b';x.fillRect(W*.36,H*.36,W*.28,H*.44);x.fillStyle='#2e3339';x.fillRect(W*.36,H*.575,W*.28,H*.01);
 pText(x,['0'],W/2,H*.75,H*.42,'#d92a1c',W*.26);
 pText(x,['Previous Record: 0'],W*.2,H*.88,W*.03,'#2f6b3a',W*.3);pText(x,['Keep It Up!'],W*.8,H*.88,W*.035,'#2f6b3a',W*.3);
 pWear(x,W,H,53)}
function posterWater(x,W,H){pFrame(x,W,H,'#bfe3f2','#1d4f8c');
 // a five-gallon jug with a grin that's a little too wide
 const cx=W/2,cy=H*.48,jw=W*.26,jh=H*.25;x.fillStyle='rgba(70,140,220,.85)';
 x.beginPath();x.roundRect?x.roundRect(cx-jw,cy-jh*.7,jw*2,jh*1.7,jw*.35):x.rect(cx-jw,cy-jh*.7,jw*2,jh*1.7);x.fill();
 x.fillStyle='rgba(70,140,220,.85)';x.beginPath();x.moveTo(cx-jw,cy-jh*.55);x.quadraticCurveTo(cx-jw*.9,cy-jh*1.05,cx-jw*.3,cy-jh*1.15);x.lineTo(cx+jw*.3,cy-jh*1.15);x.quadraticCurveTo(cx+jw*.9,cy-jh*1.05,cx+jw,cy-jh*.55);x.fill();
 x.fillRect(cx-jw*.3,cy-jh*1.45,jw*.6,jh*.32);x.fillStyle='#f3f3f3';x.fillRect(cx-jw*.36,cy-jh*1.55,jw*.72,jh*.14); // neck and white cap
 x.strokeStyle='rgba(255,255,255,.35)';x.lineWidth=6;for(const f of[.1,.55])x.strokeRect(cx-jw*.95,cy+jh*f-jh*.06,jw*1.9,jh*.12); // ribs
 x.fillStyle='#10223f';for(const s of[-1,1]){x.beginPath();x.arc(cx+s*jw*.38,cy-jh*.2,jw*.09,0,7);x.fill()}
 x.fillStyle='#f6f6f2';x.strokeStyle='#10223f';x.lineWidth=5;x.beginPath();x.moveTo(cx-jw*.95,cy+jh*.15);x.quadraticCurveTo(cx,cy+jh*.95,cx+jw*.95,cy+jh*.15);x.closePath();x.fill();x.stroke();
 for(let k=1;k<8;k++){const px=cx-jw*.95+k*jw*1.9/8;x.beginPath();x.moveTo(px,cy+jh*.15);x.lineTo(px,cy+jh*.15+Math.sin(k/8*Math.PI)*jh*.38);x.stroke()} // teeth
 x.fillStyle='#4d9fe0';for(const [dx,dy] of[[-.36,.28],[.36,.24],[.3,.62]]){const px=W/2+dx*W,py=dy*H;x.beginPath();x.moveTo(px,py-W*.05);x.quadraticCurveTo(px+W*.035,py,px,py+W*.02);x.quadraticCurveTo(px-W*.035,py,px,py-W*.05);x.fill()}
 pText(x,['Hydrate!'],W/2,H*.15,W*.17,'#1d4f8c',W*.84);pText(x,['Our Water Is','100% Pure'],W/2,H*.81,W*.11,'#1d4f8c',W*.84,W*.125);
 pText(x,["Drink Up. Don't Ask."],W/2,H*.935,W*.035,'rgba(29,79,140,.75)',W*.7);
 pWear(x,W,H,67)}

// where the posters go: plain wall above the catwalk rail (POST_LO) or over the windows (POST_HI), spread out
const POST_LO=8.3,POST_HI=9.3; // (8.3: from the floor the catwalk rail, 1.1 m out from the wall, hides up to ~8 m of wall behind it)
function posterSpots(){const out=[],fr=HALL.front,sd=HALL.side;
 for(const w of HALL.walls||[]){if(w.robot)continue;
  const cwU0=w.a+(w.ax?.31:1.41),lad=cwU0+.9; // the catwalk's caged ladder (scene.js)
  const doorU=p=>p?(w.ax?p.x:p.z):null,onW=p=>p&&Math.abs((w.ax?p.z:p.x)-w.c)<1.5,fu=onW(fr)?doorU(fr):null,su=onW(sd)?doorU(sd):null;
  for(let u=w.a+2.2;u<=w.b-2.2;u+=.5){
   for(const y0 of[POST_LO,POST_HI]){
    const ok=(hw,hh)=>w.holes.every(o=>o.u+o.w/2<u-hw-.25||o.u-o.w/2>u+hw+.25||o.y1<y0-.2||o.y0>y0+hh+.2)&&w.pil.every(p=>Math.abs(p-u)>hw+.55)&&
     Math.abs(u-lad)>hw+.8&&(fu==null||Math.abs(u-fu)>hw+3)&&(su==null||Math.abs(u-su)>hw+2)&&y0+hh<HH-.6;
    out.push({w,u,y0,ok})}}}
 return out}
function buildPosters(){if(!HALL.walls)return;const spots=posterSpots(),placed=[];DECOR.posters=[];
 // the dock wall's facing wall first, then the sides: round-robin over the walls, each poster the first free spot (low
 // ones first) at least POST_GAP m from the others on that wall
 const walls=(HALL.walls||[]).filter(w=>!w.robot);let wi=0;
 for(const P0 of POSTERS){let got=null;
  for(let tries=0;tries<walls.length&&!got;tries++){const w=walls[(wi+tries)%walls.length];
   for(const y0 of[POST_LO,POST_HI]){
    const cand=spots.filter(s=>s.w===w&&s.y0===y0&&s.ok(P0.w/2,P0.h)&&placed.every(p=>p.w!==w||Math.abs(p.u-s.u)>(p.pw+P0.w)/2+5));
    if(cand.length){const s=cand[Math.floor(cand.length/2)];got={w,u:s.u,y0,pw:P0.w};break}}
   if(got)wi=(wi+tries+1)%walls.length}
  if(!got)continue;placed.push(got);
  const w=got.w,f=w.c+w.inn*DECOR_OFF,[x,z]=w.ax?[got.u,f]:[f,got.u],nx=w.ax?0:w.inn,nz=w.ax?w.inn:0;
  const tex=decorTex('p_'+P0.k,Math.round(P0.w*300),Math.round(P0.h*300),P0.draw);
  wallPlane(tex,P0.w,P0.h,x,got.y0+P0.h/2,z,nx,nz,{transparent:false,alphaTest:0,depthWrite:true});
  DECOR.posters.push({k:P0.k,wall:w.k,x:+x.toFixed(2),z:+z.toFixed(2),y:+(got.y0+P0.h/2).toFixed(2),w:P0.w,h:P0.h})}}

function buildDecor(){buildEyeText();buildPosters()}
