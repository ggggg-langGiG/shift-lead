"""The two-lane drop / pick zones at the robots (mRobot in js/machines.js) and the rack conveyor's parts (buildRackLine in js/scene.js)."""
import kit
from kit import *
LW, ZL, ZM, ZE = .35, .525, 1.125, 1.45                                  # lane pitch; S0, S0+ML, ZEND in metres
TOP = .35                                                               # RACK_TOP: the racks' underside
DOWN = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))                        # lathe pointing to -z

def foot(x, z, y=0, s=.05):
    lathe([(s * .95, y), (s * .95, y + .008), (s * .4, y + .016), (.011, y + .018), (.011, y + .05)], DRK, x, 0, z, s=8)
def leg(x, z, h, w=.05, mat=ST):
    box(w, h - .04, w, mat, x, h / 2 + .02, z, .004, skip='+y'); foot(x, z, 0, w)
def bearing(x, y, z, d):
    U, W, D = frame_(d); box(*[abs(t) for t in (U * .09 + W * .09 + D * .012)], DRK, *(V((x, y, z)) + D * .006), .003); R = Matrix((U, D, -W)).transposed()
    lathe([(.032, .012), (.03, .024), (.014, .026), (.014, .034), (0, .034)], PST, x, y, z, s=12, rot=R)
    for a, b in ((-.033, -.033), (.033, .033), (-.033, .033), (.033, -.033)): bolt(*(V((x, y, z)) + U * a + W * b + D * .012), d, .007, .006)

def zone(load):
    P = 'PickZone' if load else 'DropZone'; m = -1 if load else 1        # the pick zone is the drop zone seen the other way along x
    x0, x1 = (-(ZM + .08), .78) if load else (-.78, ZM + .08); ln = x1 - x0; xc = (x0 + x1) / 2; F0, F1 = .23, -LW - .23
    # ---- frame
    obj(P + '_Frame')
    box(ln - .02, .15, LW + .44, ST, xc, .895, -LW / 2, .004); box(ln, .008, LW + .46, SD, xc, .977, -LW / 2, 0)
    for z, d, s in ((F0, '+z', 1), (F1, '-z', -1)):                      # side covers, screwed on, a gap at each end for the bearings
        a, b = x0 + .13, x1 - .13; mid = (a + b) / 2; zz = z - s * .010
        for u0, u1 in ((a, mid - .003), (mid + .003, b)):
            plate(u0, u1, .825, .965, .010, ST, d, (0, 0, zz), .004)
            for u in (u0 + .03, u1 - .03):
                for y in (.845, .945): bolt(u, y, z, d, .007, .005)
        for x in (x0 + .055, x1 - .055): bearing(x, .925, z - s * .010, d)
    for x in (x0 + .1, x1 - .1):
        for z in (.12, -LW - .12): leg(x, z, .82)
        box(.035, .035, LW + .19, ST, x, .22, -LW / 2, 0)
    for z in (.12, -LW - .12): box(ln - .25, .035, .035, ST, xc, .22, z, 0)
    box(ln, .012, .014, 'WhitePlastic', xc, 1.020, -LW / 2, .004)        # the divider between the two belts
    for z in (.168, -LW - .168): box(ln, .03, .008, 'WhitePlastic', xc, 1.0, z, 0)
    # ---- the two belts: each its own object, the chain picture runs along x (scroll U, one repeat = .3 m)
    for l in (0, 1):
        obj(f'{P}_LaneBelt_{l + 1}', (0, 0, -l * LW)); n = 6 if kit.HI else 4; r = .02; hw = .16
        path = [(x0 + r + r * math.sin(a), 1.0 + r * math.cos(a), math.sin(a), math.cos(a)) for a in [math.pi + math.pi * k / n for k in range(n + 1)]] + [(x1 - r + r * math.sin(a), 1.0 + r * math.cos(a), math.sin(a), math.cos(a)) for a in [math.pi * k / n for k in range(n + 1)]]
        u = 0; vs, ns, uv = [], [], []
        for i, (x, y, nx, ny) in enumerate(path):
            if i: u += math.hypot(x - path[i - 1][0], y - path[i - 1][1])
            for s in (-1, 1): vs.append((x, y, s * hw)); ns.append((nx, ny, 0)); uv.append((u / .3, .5 + s * .5))
        emit(vs, ns, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(path) - 1)], 'ChainBelt', uv)
        for s in (-1, 1): emit([(p[0], p[1], s * hw) for p in path], [(0, 0, s)] * len(path), [list(range(len(path)))], PST)
    # ---- guide rails, on clamps and posts standing off the frame
    obj(P + '_GuideRails')
    def rail(a, b):
        A, B_ = V((a[0], 0, a[1])), V((b[0], 0, b[1])); L = (B_ - A).length; ang = math.atan2(-(B_.z - A.z), B_.x - A.x); M = Matrix.Rotation(ang, 3, 'Y'); c = (A + B_) / 2
        for y in (1.22, 1.38): box(L, .035, .02, ALU, c.x, y, c.z, .006, M)
    def post(x, z, s, y0=.88):                                           # s: which side of the rail the post stands on
        rod(.009, 1.41 - y0, PST, x, (1.41 + y0) / 2, z + s * .036, 'y', 6); box(.05, .035, .02, ST, x, y0 + .02, z + s * .034, .003)
        for y in (1.22, 1.38): box(.028, .028, .036, DRK, x, y, z + s * .026, .004)
    xs, xf, xe = m * (ZL + .05), m * ZM, m * ZE; near = -m * .78        # near: the closed end; xs..xf the angled merge / split; xf..xe the single lane
    rail((near, .2), (xe, .2)); rail((near, -LW - .2), (xs, -LW - .2)); rail((xs, -LW - .2), (xf, -.2)); rail((xf, -.2), (xe, -.2))
    for x in (near + m * .08, -m * .12, m * .28, m * .95): post(x, .2, 1)
    post(m * 1.33, .2, 1, .90); post(m * 1.33, -.2, -1, .90)
    for x in (near + m * .08, -m * .12, m * .42): post(x, -LW - .2, -1)
    xm, zm = m * (ZL + .05 + ZM) / 2, -LW / 2 - .2; rod(.009, .53, PST, xm, 1.145, F1 - .012, 'y', 6); box(.05, .035, .02, ST, xm, .90, F1 - .008, .003)   # the angled rail's arm reaches in from outside
    for y in (1.22, 1.38): rod(.008, abs(F1 - zm), PST, xm, y, (F1 - .012 + zm) / 2, 'z', 6); box(.03, .03, .03, DRK, xm, y, F1 - .012, .004)
    # ---- transfer rollers between the belts and the single-lane chain
    obj(P + '_TransferRollers'); xb = m * (ZM + .08); lo, hi = sorted((xb, xe))
    box(hi - lo, .1, .344, ST, (lo + hi) / 2, .91, 0, .004)
    for s in (-1, 1): box(hi - lo + .03, .15, .012, ST, (lo + hi) / 2 + m * .015, .935, s * .178, .003)
    for k in range(5): rod(.012, .345, ALU, xb + m * (.02 + k * .026), 1.008, 0, 'z', 8)
    for k in range(3):
        x = xb + m * (.17 + k * .04); rod(.0195, .33, ALU, x, 1.0005, 0, 'z', 12)
        for s in (-1, 1): bolt(x, .985, s * .184, '+z' if s > 0 else '-z', .007, .005)
    # ---- where the shared small parts go (their own GLBs, placed at these empties)
    mx = -m * .48; empty(f'PLACE_GearMotor_{P}Lane1', (mx, .86, .27), 0); empty(f'PLACE_GearMotor_{P}Lane2', (mx, .86, -LW - .27), math.pi)
    empty('LIVE_BottleSpots_Lane1', (0, 1.03, 0)); empty('LIVE_BottleSpots_Lane2', (0, 1.03, -LW))
    if not load:
        for l, z, ry in ((0, .3, math.pi / 2), (1, -LW - .3, -math.pi / 2)):
            empty(f'PLACE_PhotoEye_{P}Lane{l + 1}', (ZL + .2, 1.12, z), ry); empty(f'PLACE_EyePost_{P}Lane{l + 1}', (ZL + .2, 0, z), ry)
        obj(P + '_SensorBar'); xb_ = x0 - .15                            # overhead bar for two sensors that check the head is clear
        for z in (.4, -LW - .4):
            box(.06, 2.03, .06, ST, xb_, 1.025, z, .004, skip='+y -y'); box(.14, .012, .14, SD, xb_, .006, z, 0)
            for a in (-.05, .05): bolt(xb_ + a, .012, z + a, '+y', .009, .012); bolt(xb_ + a, .012, z - a, '+y', .009, .012)
        box(.08, .08, LW + .86, ST, xb_, 2.06, -LW / 2, .004)
        for i, z in enumerate((0, -LW)): empty(f'PLACE_OverheadSensor_{i + 1}', (xb_, 1.99, z))
    else:
        for l, x, z, ry in ((0, .6, .3, math.pi / 2), (1, .7, -LW - .3, -math.pi / 2)):
            empty(f'PLACE_PhotoEye_{P}Lane{l + 1}', (x, 1.12, z), ry); empty(f'PLACE_Reflector_{P}Lane{l + 1}', (x, 1.12, .3 if l else -LW - .3), math.pi / 2 if l else -math.pi / 2)
            obj(P + '_Frame')
            for q, s in ((.3, 1), (-LW - .3, -1)): box(.025, .2, .012, ST, x, .985, q + s * .024, 0); box(.025, .012, .1, ST, x, .89, q - s * .025, 0)
        # splitter: overhead frame, two stop cylinders, guide wheels; the paddle and the stop pin move
        obj(P + '_SplitterFrame'); a, b = -ZM - .12, -.92; mid = (a + b) / 2
        for x in (a, b):
            for z in (.36, -LW - .36): box(.07, 1.93, .07, GRY, x, .975, z, .006, skip='+y -y'); box(.13, .012, .13, GRY, x, .006, z, 0); bolt(x + .05, .012, z + .05, '+y', .009, .012); bolt(x - .05, .012, z - .05, '+y', .009, .012)
            box(.08, .08, LW + .8, GRY, x, 1.95, -LW / 2, .006)
        for z in (.36, -LW - .36): box(b - a + .06, .072, .072, GRY, mid, 1.95, z, .006)
        box(.07, .05, LW + .7, GRY, mid, 1.94, -LW / 2, .005)
        for z in (0, -LW):
            lathe([(0, 1.575), (.03, 1.575), (.044, 1.58), (.044, 1.61), (.036, 1.615), (.036, 1.865), (.044, 1.87), (.044, 1.9), (0, 1.9)], ALU, mid, 0, z, s=16); rod(.012, .18, PST, mid, 1.49, z, 'y', 10); rod(.03, .02, RUB, mid, 1.41, z, 'y', 12)
            for y in (1.6, 1.88): rod(.009, .03, BLK, mid + .05, y, z, 'x', 6)
            tube([(mid + .06, 1.88, z), (mid + .09, 1.88, z), (mid + .09, 1.985, z), (mid, 1.985, z)], .005, BLK, 5, .02)
        zw = -LW - .17; box(b - a, .03, .03, ST, mid, 1.36, -LW - .30, .003)
        for x in (a, b): box(.03, .03, .07, ST, x, 1.36, -LW - .315, 0)
        for x in (a + .12, b - .12):
            box(.03, .012, .16, ST, x, 1.36, zw - .07, .002); rod(.008, .08, PST, x, 1.33, zw, 'y', 6); lathe([(0, 1.28), (.05, 1.28), (.06, 1.288), (.06, 1.312), (.05, 1.32), (0, 1.32)], RUB, x, 0, zw, s=18)
        box(.1, .012, .06, ST, a + .05, 1.905, -LW / 2, .002)
        box(.16, .03, .05, ST, a - .08, 1.925, 0, .003); lathe([(0, 1.625), (.026, 1.625), (.034, 1.63), (.034, 1.9), (.026, 1.91), (0, 1.91)], ALU, a - .12, 0, 0, s=14)
        obj(P + '_SplitterPaddle', (a + .05, 1.27, -LW / 2)); box(.5, .22, .014, ST, .25, 0, 0, .003); rod(.014, .74, PST, 0, .26, 0, 'y', 10)
        for y in (-.07, .07): box(.09, .03, .034, DRK, .035, y, 0, .003)
        obj(P + '_StopPin', (a - .12, 1.45, 0)); lathe([(0, -.15), (.018, -.15), (.025, -.14), (.025, .13), (.018, .14), (.012, .14), (.012, .43), (0, .43)], PST, 0, 0, 0, s=14)

# ---------- rack conveyor ----------
def roller():
    """One driven roller, lying along z, origin on the floor under its middle. The conveyor uses one every .17 m."""
    obj('Rack_Roller', (0, TOP - .05, 0))
    lathe([(.014, -.915), (.014, -.88), (.040, -.88), (.045, -.872), (.045, .872), (.040, .88), (.014, .88), (.014, .915)] if kit.HI else
          [(.012, -.915), (.012, -.88), (.045, -.88), (.045, .88), (.012, .88), (.012, .915)], ALU, 0, 0, 0, 'z', 14 if kit.HI else 12, crease=.9)
    for t in (-1, 1): lathe([(.024, 0), (.024, .010), (.017, .014), (0, .014)], DRK, 0, 0, t * .985, s=6, rot=AX['z'] if t > 0 else DOWN)
def channel(L, z, s, y0, y1, mat, t=.008, fl=.045):
    """A C-channel rail along x: web on the outside (z, facing s), flanges turned in."""
    o = [(0, y0), (0, y1), (-fl, y1), (-fl, y1 - t), (-t, y1 - t), (-t, y0 + t), (-fl, y0 + t), (-fl, y0)]
    for i in range(8):
        p, q = o[i], o[(i + 1) % 8]; e = V((q[0] - p[0], q[1] - p[1])).normalized(); n = V((0, -e.x, s * e.y))
        emit([(x, a[1], z + s * a[0]) for a in (p, q) for x in (-L / 2, L / 2)], [n] * 4, [[0, 1, 3, 2]], mat)
    for e in (-1, 1): # ends: three strips
        for u0, u1, v0, v1 in ((-t, 0, y0, y1), (-fl, -t, y1 - t, y1), (-fl, -t, y0, y0 + t)): emit([(e * L / 2, v, z + s * u) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], [(e, 0, 0)] * 4, [[0, 1, 2, 3]], mat)
def section(L, name):
    def f():
        """A straight roller section, rollers left out (they run through at their own .17 m pitch). x = along the conveyor."""
        obj(name)
        for s in (-1, 1):
            channel(L - .006, s * .985, s, .15, .31, GALV); d = '+z' if s > 0 else '-z'
            for t in (.1, .9):
                x = (t - .5) * (L - .04); box(.06, .15, .06, GALV, x, .085, s * .9, .004, skip='-y'); box(.12, .01, .12, GALV, x, .005, s * .9, 0, skip='-y'); bolt(x + .045, .01, s * .945, '+y', .01, .014); bolt(x - .045, .01, s * .945, '+y', .01, .014)
                for u in (-.028, .028): bolt(x + u, .2, s * .985, d, .010, .008)
            for e in (-1, 1):                              # half a splice plate at each end: two sections make a whole one
                x = e * (L / 2 - .045); box(.09, .09, .008, GALV, x, .222, s * .989, 0)
                for y in (.2, .245): bolt(x, y, s * .993, d, .010, .008)
        for t in (.1, .9): box(.05, .05, 1.88, GALV, (t - .5) * (L - .04), .185, 0, .004)
        box(L * .8, .035, .05, GALV, 0, .185, 0, 0)
    return f
def table():
    """Square transfer table at a 90 degree corner. Racks come in along +z (over the -z side) and leave toward -x."""
    obj('RackTable_Frame'); W = 1.9
    box(1.98, .012, 1.98, GALV, 0, .206, 0, 0)
    for s in (-1, 1):
        channel(2.0, s * 1.0, s, .13, .23, GALV); box(.008, .1, 1.98, GALV, s * .996, .18, 0, 0); box(.045, .008, 1.90, GALV, s * .97, .226, 0, 0)
        box(.012, .085, 1.80, GALV, s * .945, .2725, -.02, .002); box(.05, .008, 1.80, GALV, s * .925, .234, -.02, 0)      # bearing bars the rollers sit in
        for t in (-1, 1):
            box(.07, .19, .07, GALV, s * .9, .105, t * .9, .004, skip='-y +y'); box(.13, .01, .13, GALV, s * .9, .005, t * .9, 0, skip='-y'); bolt(s * .945, .01, t * .855, '+y', .010, .014); bolt(s * .855, .01, t * .945, '+y', .010, .014)
    for x in (-.45, .45): box(.05, .06, 1.9, GALV, x, .17, 0, 0)
    obj('RackTable_Bumpers')                               # yellow end bumpers with a rubber face, on brackets
    for M, d in ((Matrix.Identity(3), '+z'), (Matrix.Rotation(math.pi / 2, 3, 'Y'), '+x')):
        q = lambda x, y, z: M @ V((x, y, z)); box(W, .2, .06, YEL, *q(0, .37, 1.0), .012, M); box(W - .1, .11, .02, RUB, *q(0, .37, .96), .006, M)
        for x in (-.8, .8) if d == '+z' else (-.8, -.27, .27, .8):
            box(.08, .27, .02, DRK, *q(x, .285, 1.018 + .012), .003, M)
            for y in (.18, .37): bolt(*q(x, y, 1.04), d, .012, .010)
    # three chain strips across, between the rollers, that carry the rack out sideways
    for i, z in enumerate((-.57, -.06, .62)):
        obj('RackTable_ChainRails'); box(1.62, .05, .022, DRK, 0, .262, z, .003)
        for s in (-1, 1): box(.06, .03, .05, DRK, s * .6, .222, z, 0)
        obj(f'RackTable_TransferChain_{i + 1}', (0, .30, z)); n = 8 if kit.HI else 5; r = .034; h = .85; N = []
        for e in (1, -1): N += [(e * (h + r * math.sin(a)), e * r * math.cos(a), e * math.sin(a), e * math.cos(a)) for a in [math.pi * k / n for k in range(n + 1)]]
        vs = [(x, y, s * .02) for x, y, *_ in N for s in (-1, 1)]; ns = [(a, b, 0) for *_, a, b in N for s in (-1, 1)]; k = len(N)
        emit(vs, ns, [[2 * i, 2 * i + 1, (2 * i + 3) % (2 * k), (2 * i + 2) % (2 * k)] for i in range(k)], DRK)
        p = .05 if kit.HI else .1
        for x in line(-h, h, p)[:-1]: box(p * .6, .006, .046, PST, x + p / 2, .037, 0, 0)
        for s in (-1, 1): lathe([(0, -.014), (.028, -.014), (.028, .014), (0, .014)], PST, s * h, 0, 0, 'z', 12)
    for j in range(10): empty(f'PLACE_Roller_{j}', (0, 0, -.825 + .17 * j), -math.pi / 2)
    empty('PLACE_MotorMount_Turn', (.6, 0, 0)); empty('PLACE_GearMotor_Turn', (.6, .25, 1.212), 0, None, 1.3)
def pusher():
    """Pusher frame behind the unload robot's rack. Origin: the rack slot's middle on the floor, +z away from the robot."""
    obj('RackPusher_Frame')
    for s in (-1, 1):
        box(.08, 1.6, .08, GRY, s * .75, .8, 1.3, .006, skip='-y'); box(.18, .012, .18, GRY, s * .75, .006, 1.3, 0)
        for a in (-.065, .065): bolt(s * .75 + a, .012, 1.3 + a, '+y', .011, .016); bolt(s * .75 + a, .012, 1.3 - a, '+y', .011, .016)
        extrude([(1.34, .012), (1.60, .012), (1.34, .34)], s * .75 - .006, s * .75 + .006, GRY, 'x'); box(.05, .012, .25, GRY, s * .75, .006, 1.505, 0)
    box(1.6, .1, .1, GRY, 0, 1.6, 1.3, .008); box(1.42, .08, .08, GRY, 0, .5, 1.3, .006); box(1.42, .1, .07, GRY, 0, 1.0, 1.3, .006)
    box(.3, .26, .016, DRK, 0, 1.0, 1.257, .003)
    lathe([(0, 0), (.066, 0), (.066, .04), (.056, .045), (.056, .43), (.066, .435), (.066, .475), (.03, .48), (0, .48)], ALU, 0, 1.0, 1.25, s=20, rot=DOWN)
    for a, b in ((-.05, -.05), (.05, .05), (-.05, .05), (.05, -.05)): rod(.006, .47, PST, a, 1.0 + b, 1.01, 'z', 6)
    for s in (-1, 1): lathe([(.03, 0), (.03, .14), (.02, .145), (0, .145)], DRK, s * .28, 1.0, 1.25, s=14, rot=DOWN); box(.09, .09, .02, DRK, s * .28, 1.0, 1.256, 0)
    for z in (1.22, .80): rod(.010, .05, BLK, 0, 1.08, z, 'y', 6)
    tube([(0, 1.1, 1.22), (0, 1.2, 1.22), (.2, 1.3, 1.24), (.2, 1.56, 1.24), (.2, 1.70, 1.24), (.2, 1.70, 1.28)], .007, BLK, 5, .05); tube([(0, 1.1, .8), (0, 1.17, .8), (0, 1.17, 1.05), (.24, 1.33, 1.24), (.24, 1.70, 1.24), (.24, 1.70, 1.28)], .007, BLK, 5, .05)
    box(.16, .1, .09, GRY, .22, 1.7, 1.3, .006); [rod(.012, .04, PST, .18 + i * .04, 1.77, 1.3, 'y', 6) for i in range(3)]
    obj('RackPusher_Plate', (0, 1.0, .62)); box(.9, .5, .025, SD, 0, 0, .0075, .006); box(.84, .44, .015, RUB, 0, 0, -.0125, .004)
    for x in (-.28, 0, .28): box(.09, .4 if x else .16, .02, DRK, x, 0, .03, .003)
    rod(.02, .19, PST, 0, 0, .115, 'z', 12); [rod(.014, .62, PST, s * .28, 0, .33, 'z', 10) for s in (-1, 1)]
    empty('LIVE_RackFace', (0, 1.0, .55))

ASSETS = {'drop-zone': lambda: zone(False), 'pick-zone': lambda: zone(True), 'rack-roller': roller,
          'rack-section-straight': section(432 / 11 / 20, 'RackSection_Straight'), 'rack-section-leg': section(131 / 3 / 20, 'RackSection_Leg'), 'rack-table': table, 'rack-pusher': pusher}
