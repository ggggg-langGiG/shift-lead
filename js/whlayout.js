// ---------- warehouse geometry (Justin, Dec 20 2026: warehouse extension) ----------
// The shared plan every warehouse file works from (whbuild.js builds it, warehouse.js runs it, player.js walks it).
// The warehouse is a big building attached to the factory's side wall at the LOAD end of the rack conveyor (the end
// the full racks leave from), flush with the dock wall. Everything is in world metres, in warehouse coordinates:
//   a = distance from the shared side wall's centre line INTO the warehouse (0 .. WH_W)
//   d = distance from the dock wall's line INWARD, toward the front of the building (0 .. WH_D)
// whFrame() (called once in buildHall, before the walls) works out where that is for the current layout and stores
// it in WH; WH.P(a,d) gives the world [x,z] of a point, WH.ad(x,z) the other way round.
//
// Inside (d ranges):  0 .. 14   near dock / staging aisle: the drive lane from the factory comes in along d = WH_LANE_D,
//                               the near dock doors are in the d = 0 wall (trailers outside, like the factory's)
//                    14 .. 40   floor storage lanes: WH_LN.n lanes running in d, racks 2 high, WH_LN.slots deep
//                    40 .. 54   back aisle: put-away into the lanes' backs (flow-through lanes, so picking from the
//                               front is FIFO) and staging for the far dock doors in the d = WH_D wall (the mirror of
//                               the near ones: trailers outside that wall, pointing away from the warehouse)
// Side aisles a 0 .. 5.4 and 42.1 .. 48 join the front and back aisles.
// (Justin, Dec 20 2026: "more doors on the opposite side ... mirror what the other side is ... widen the whole
// warehouse out": 48 x 54 m, was 36 x 40; four dock doors on each side, was three on the near side only.)
// The shared wall has two openings: the forklift drive opening (in line with the factory's forklift lane) and a
// walk-through doorway for the lead (inside the factory's walkable area). Past the factory's own wall (the warehouse is
// deeper than the factory), the warehouse has its own wall on that side (whbuild.js).
const WH_W=48,WH_D=54,WH_H=11;                 // size along the factory wall (a), depth (d), wall height
const WH_LANE_D=2.9;                           // drive lane centre line in the warehouse (the AI forklifts' drive line is warehouse.js WH_DRIVE_D)
// (Dec 21 2026: the factory's forklift lane is 9 m wide now, layout.js FLANE, so the opening runs d .4 .. 8.4, was 5.4,
// and the walk-through doorway moved with the dock line, d 13, was 10: still 4 m inside the lead's floor)
const WH_DRIVE={d0:.4,d1:8.4,h:4.8};           // drive opening in the shared wall (d range, height)
const WH_WALK={d:13,w:1.8,h:3.0};              // walk-through doorway in the shared wall (centre d, clear width, height)
const WH_DOCKS=[10,19,28,37],WH_DOOR_W=4.6;    // near dock door centres (a) in the warehouse's d = 0 wall
const WH_DOCKS_FAR=[10,19,28,37];              // far dock door centres (a) in the d = WH_D wall (mirror of the near ones)
// (Justin, Dec 20 2026, forklift driver role: "it's got to be wider in the rows": lanes 2.6 m apart, was 2.0;
// clear width between the uprights ~2.45 m for a 1.64 m truck. Boundaries a 5.7 .. 42.1, clear of the side aisles' roads)
const WH_LN={n:14,a0:7,pitch:2.6,d0:14,d1:40,slots:20,sp:1.3,hi:2}; // lanes: centres a0 + k*pitch; slot j centre d0+.7+j*sp; 2 high
const WH_AISLE={front:[0,14],back:[40,WH_D],sideA:[0,5.4],sideB:[42.1,WH_W]};
let WH=null;
// alongX/sg/wl/lo/hi: as in buildHall (the dock wall frame); dir: +1 if the rack line runs unload -> load toward +along
function whFrame(alongX,sg,wl,lo,hi,dir){
 const side=dir>0?hi:lo,sideKey=alongX?(dir>0?'x1':'x0'):(dir>0?'y1':'y0');
 const P=(a,d)=>{const u=side+dir*a,c=wl-sg*d;return alongX?[u,c]:[c,u]};
 const ad=(x,z)=>{const u=alongX?x:z,c=alongX?z:x;return [(u-side)*dir,(wl-c)*sg]};
 const c0=P(0,0),c1=P(WH_W,WH_D),box={x0:Math.min(c0[0],c1[0]),x1:Math.max(c0[0],c1[0]),z0:Math.min(c0[1],c1[1]),z1:Math.max(c0[1],c1[1])};
 // unit vectors in world: ea = +a, ed = +d (both [x,z]); yaw of a heading along +a / +d (three.js rotation.y, model faces +z)
 const ea=alongX?[dir,0]:[0,dir],ed=alongX?[0,-sg]:[-sg,0],yaw=v=>Math.atan2(v[0],v[1]);
 // storage slot: lane k (0..n-1), slot j (0 = front / pick end, slots-1 = back / put-away end), level l (0 floor, 1 top)
 const laneA=k=>WH_LN.a0+k*WH_LN.pitch,slotD=j=>WH_LN.d0+.7+j*WH_LN.sp;
 WH={alongX,sg,wl,side,sideKey,dir,P,ad,box,ea,ed,yaw,laneA,slotD,
  slot:(k,j,l)=>{const [x,z]=P(laneA(k),slotD(j));return {x,y:l*(RACK_H+.02),z}}};
 return WH}
