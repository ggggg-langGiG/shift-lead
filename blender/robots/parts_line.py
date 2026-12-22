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
# Pusher numbers, metres, from the rack slot's middle on the floor (+z away from the robot). The rack's openings: js/scene.js HOLE, HOLE_Y0; the rack stands at y = TOP.
P_X, P_Y = [(c - 1.5) * .35 for c in range(4)], [TOP + .152 + .175 + r * .35 for r in range(5)]
P_REST, P_OUT = .61, -.11                                               # pad face: 6 cm behind the rack; and where the front bottle's base sits
def pusher():
    """Wall of 20 pushers behind the unload robot's rack, one per opening. Five rows, each its own moving object, bottom to top.
    Origin: the rack slot's middle on the floor, +z away from the robot."""
    obj('RackPusher_Frame'); ZW, ZP, ZB = .665, 1.10, 1.53; yb, yt = .405, 2.335; mid = [y - .175 for y in P_Y[1:]]; hi = kit.HI; sb = lambda b: b if hi else 0   # small parts: bevels only in the detailed version
    # ---- the light grey backing wall: one plate with a hole for every rod, a guide bushing in each hole
    n = 12 if kit.HI else 8; R = .026
    for y in P_Y:
        for x in P_X:
            for s in (-1, 1):
                z = ZW + s * .01; sq, ci = [], []
                for k in range(n):
                    a = 2 * math.pi * (k + .5) / n - math.pi / n; ca, sa = math.cos(a), math.sin(a); m = .175 / max(abs(ca), abs(sa)); sq.append((x + ca * m, y + sa * m, z)); ci.append((x + ca * R, y + sa * R, z))
                emit(sq + ci, [(0, 0, s)] * (2 * n), [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)], LGR)
            lathe([(.0155, -.0195), (.034, -.0195), (.039, -.015), (.039, -.01)] if hi else [(.0155, -.0195), (.039, -.0195), (.039, -.01)], DRK, x, y, ZW, 'z', 10 if hi else 8)
            lathe([(.034, .01), (.034, .036), (.030, .040), (.0155, .040)] if hi else [(.034, .01), (.034, .040), (.0155, .040)], DRK, x, y, ZW, 'z', 10 if hi else 8)
            if hi: lathe([(.0155, .040), (.0155, -.0195)], DRK, x, y, ZW, 'z', 8)
    y0, y1 = P_Y[0] - .175, P_Y[-1] + .175
    for a, b in ((.38, y0), (y1, 2.36)): box(1.64, b - a, .02, LGR, 0, (a + b) / 2, ZW, 0, skip='+y' if a < 1 else '-y')
    for s in (-1, 1): box(.12, y1 - y0, .02, LGR, s * .76, (y0 + y1) / 2, ZW, 0, skip='+y -y ' + ('-x' if s > 0 else '+x'))
    # ---- frame: stiffeners across the wall between the rows, side uprights, four posts, all outside the conveyor
    for y in [yb] + mid + [yt]:
        box(1.84, .04, .032, GRY, 0, y, .691, sb(.004))
        for x in (-.525, -.175, .175, .525) if hi else (): bolt(x, y, ZW - .01, '-z', .010, .004)
    for s in (-1, 1):
        box(.06, 1.99, .05, GRY, s * .95, 1.37, .690, .005)
        for y in (yb + .02, mid[1], yt): box(.05, .06, ZP - .745, GRY, s * .95, y, (.715 + ZP - .03) / 2, sb(.004))
        for z in (ZP, ZB):
            box(.06, 2.35, .06, GRY, s * .95, 1.187, z, .006, skip='-y'); box(.14, .012, .13, GRY, s * .96, .006, z + (.01 if z > 1.2 else .005), 0, skip='-y')
            for a in (-.048, .048): bolt(s * .96 + a, .012, z + a + .005, '+y', .009, .014); bolt(s * .96 + a, .012, z - a + .010, '+y', .009, .014)
        for y in (.15, mid[1], yt): box(.05, .05, ZB - ZP - .06, GRY, s * .95, y, (ZP + ZB) / 2, sb(.004))
    for y in (.15, yt): box(1.84, .05, .05, GRY, 0, y, ZB, .005)
    # ---- drive: a rodless air cylinder on each side of each row
    for s in (-1, 1):
        for y in P_Y:
            box(.05, .05, .82, ALU, s * .876, y, 1.10, sb(.006))
            for g in (-.012, .012): box(.003, .006, .815, BLK, s * .901, y + g, 1.10, 0, skip='-x' if s > 0 else '+x')
            for z in (.6725, 1.5275): box(.056, .060, .035, DRK, s * .876, y, z, sb(.005))
            for z in (ZP, ZB - .04): box(.03, .07, .04, DRK, s * .911, y, z, sb(.003))
            for z in (.6725, 1.5275): rod(.008, .022, PST, s * .876, y + .040, z, 'y', 6)
            if hi: tube([(s * .876, y + .045, 1.5275), (s * .876, y + .085, 1.5275), (s * .876, y + .085, 1.575)], .0055, BLK, 5, .02)
            else: rod(.0055, .045, BLK, s * .876, y + .068, 1.5275, 'y', 5, False); rod(.0055, .053, BLK, s * .876, y + .087, 1.5495, 'z', 5, False)
        rod(.013, 1.60, BLK, s * .876, 1.57, 1.575, 'y', 8)                # air pipe up to the valves
        tube([(s * .876, 2.36, 1.575), (s * .876, 2.40, 1.575), (s * .22, 2.40, 1.575)], .013, BLK, 8, .04)
        for y in (.80, 1.55, 2.30): box(.07, .02, .012, DRK, s * .905, y, 1.565, 0)
    box(.46, .08, .10, GRY, 0, 2.40, ZB + .02, .006)
    for i in range(5): box(.05, .06, .07, BLK, -.16 + i * .08, 2.47, ZB + .02, sb(.005)); box(.03, .012, .03, ALU, -.16 + i * .08, 2.506, ZB + .02, sb(.002))
    # ---- the rows: four pads on rods, one cross beam, a runner on each cylinder. Origin = the pads' face
    for r, y in enumerate(P_Y):
        obj(f'RackPusher_Row_{r + 1}', (0, y, P_REST))
        for x in P_X:
            lathe([(0, 0), (.084, 0), (.097, .005), (.100, .013), (.100, .018)] if hi else [(0, 0), (.090, 0), (.100, .010), (.100, .018)], RUB, x, 0, 0, 'z', 18 if hi else 14, crease=.6)
            lathe([(.100, .018), (.094, .020), (.094, .024), (.034, .027), (.030, .030), (.014, .030)] if hi else [(.100, .018), (.094, .024), (.014, .030)], ALU, x, 0, 0, 'z', 18 if hi else 14)
            lathe([(.014, .030), (.014, .832)], PST, x, 0, 0, 'z', 8); bolt(x, 0, .880, '+z', .022, .012)
        box(1.644, .070, .050, ALU, 0, 0, .855, .005)
        for s in (-1, 1):
            box(.028, .060, .075, DRK, s * .836, 0, .855, sb(.003))
            for v in (-.02, .02) if hi else (): bolt(s * .79, v, .880, '+z', .008, .006)
    empty('LIVE_RackBack', (0, TOP + .97, .55))

ASSETS = {'drop-zone': lambda: zone(False), 'pick-zone': lambda: zone(True), 'rack-roller': roller,
          'rack-section-straight': section(432 / 11 / 20, 'RackSection_Straight'), 'rack-section-leg': section(131 / 3 / 20, 'RackSection_Leg'), 'rack-table': table, 'rack-pusher': pusher}
