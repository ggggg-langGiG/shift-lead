# The warehouse kit, built from code.
#   ../../v/bin/python make_warehouse.py        -> one GLB per part (browser version)
#   ../../v/bin/python make_warehouse.py --hi   -> warehouse-source.blend (high detail, for Unreal): every part once + the whole warehouse put together from layout.json
# Part axes: x along the wall / beam, y up, z toward the reader. Racking: z = down the lane (front aisle to back aisle), x across it.
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import whgeo as G
from whgeo import *
HI = G.HI = '--hi' in sys.argv
SAGE = 'PaintedSteelSage' if HI else 'PunchedUprightSage'; ORG, FP, YEL, BLK = 'PaintedSteelOrange', 'RackFootPlate', 'YellowPaint', 'BlackPaint'
PARTS = {}
def part(name, glb, what):
    def w(fn): PARTS.setdefault(glb, []).append((name, what, fn)); return fn
    return w
PLAIN = (.44, .56)                                     # the hole-free middle of the punched-steel picture
def sagebox(w, h, d, x, y, z, b=.003, rot=None):
    box(w, h, d, SAGE, x, y, z, b, rot)
    if not HI: B_ = OBJ[CUR[0]]; n = 24; B_.uv[-n:] = [(PLAIN[0] + .12 * (k % 2), .02 + .02 * (k % 3)) for k in range(n)]

# ---------- storage racking ----------
UW, UD, UH, FD = .12, .1, 4.6, .8                      # upright width (across), depth, height; the two uprights of a frame are .8 m apart
def upright(z0, face):
    """A rolled, punched upright: a groove down each punched face, rounded edges."""
    w, d, g, gd, r = UW / 2, UD / 2, .015, .009, .006
    half = [(w, -d + r), (w, d - r), (w - r, d), (g + .005, d), (g, d - gd), (-g, d - gd), (-g - .005, d), (-w + r, d), (-w, d - r)]
    prof = half + [(-x, -z) for x, z in half[1:-1]] ; prof = [p for i, p in enumerate(prof) if p != prof[i - 1]]
    y0, y1 = .024, UH; k = len(prof)
    for i in range(k):
        a, b = prof[i], prof[(i + 1) % k]; dx, dz = b[0] - a[0], b[1] - a[1]
        if abs(dx) + abs(dz) < 1e-6: continue
        n = V((dz, 0, -dx)); mid = V(((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2))
        n = n if n.dot(mid) > 0 or (abs(dz) > 1e-9 and abs(mid.x) < g + .006 and n.x * -mid.x > 0 and False) else -n
        if abs(mid.x) < g + .006 and abs(dx) > 1e-6 and abs(dz) > 1e-6: n = V((-math.copysign(1, mid.x) * abs(dz), 0, math.copysign(1, mid.z) * abs(dx)))
        flat = abs(dz) < 1e-9 and abs(mid.x) > g + .006
        if HI and flat: punched(a, b, z0, y0, y1, n); continue
        uv = [((a[0] / UW + .5) if flat else PLAIN[0], y0 / .24), ((b[0] / UW + .5) if flat else PLAIN[1], y0 / .24), ((b[0] / UW + .5) if flat else PLAIN[1], y1 / .24), ((a[0] / UW + .5) if flat else PLAIN[0], y1 / .24)]
        emit([(a[0], y0, z0 + a[1]), (b[0], y0, z0 + b[1]), (b[0], y1, z0 + b[1]), (a[0], y1, z0 + a[1])], [n] * 4, [[0, 1, 2, 3]], SAGE, uv)
    # top cap: two flanges and the web between the grooves
    for x0, x1, dd in ((-w, -g, d), (-g, g, d - gd), (g, w, d)): emit([(x0, y1, z0 - dd), (x1, y1, z0 - dd), (x1, y1, z0 + dd), (x0, y1, z0 + dd)], [(0, 1, 0)] * 4, [[0, 1, 2, 3]], SAGE, [(PLAIN[0], 0), (PLAIN[1], 0), (PLAIN[1], .03), (PLAIN[0], .03)])
def punched(a, b, z0, y0, y1, n):
    """High detail: real holes, .12 m apart, with a dark inside 5 mm behind."""
    x0, x1 = sorted((a[0], b[0])); s = 1 if n.z > 0 else -1; z = z0 + a[1]; cx, r, m = math.copysign(.036, x0 + x1), .0115, 8
    def strip(p, q): emit([(x0, p, z), (x1, p, z), (x1, q, z), (x0, q, z)], [n] * 4, [[0, 1, 2, 3]], SAGE)
    cy = [.06 + .12 * i for i in range(38)]; h = .018; prev = y0
    for c in cy:
        strip(prev, c - h); prev = c + h
        cs = [(cx + r * math.cos(2 * math.pi * k / m), c + r * math.sin(2 * math.pi * k / m)) for k in range(m)]
        def edge(k):
            ax, ay = math.cos(2 * math.pi * k / m), math.sin(2 * math.pi * k / m); tx = ((x1 - cx) if ax > 0 else (x0 - cx)) / ax if abs(ax) > 1e-9 else 1e9; ty = math.copysign(h, ay) / ay if abs(ay) > 1e-9 else 1e9; t = min(tx, ty); return (cx + ax * t, c + ay * t)
        vs = [(*p, z) for p in cs] + [(*edge(k), z) for k in range(m)]
        emit(vs, [n] * len(vs), [[k, (k + 1) % m, m + (k + 1) % m, m + k] for k in range(m)], SAGE)
        for X in (x0, x1):                             # the cell's corners
            for Y in (c - h, c + h):
                q = sorted(range(m), key=lambda k: (edge(k)[0] - X) ** 2 + (edge(k)[1] - Y) ** 2); e = [edge(k) for k in q[:4]]
                ex = next(p for p in e if abs(p[0] - X) < 1e-7); ey = next(p for p in e if abs(p[1] - Y) < 1e-7)
                emit([(X, Y, z), (*ex, z), (*ey, z)], [n] * 3, [[0, 1, 2]], SAGE)
        emit([(*p, z) for p in cs] + [(*p, z - s * .005) for p in cs], [(cx - p[0], c - p[1], 0) for p in cs] * 2, [[k, (k + 1) % m, m + (k + 1) % m, m + k] for k in range(m)], SAGE)
        emit([(*p, z - s * .005) for p in cs], [n] * m, [list(range(m))], 'UprightInside')
    strip(prev, y1)

@part('RackingFrame', 'racking-frame', 'Upright frame: two punched uprights .8 m apart, foot plates, zig-zag braces, and the short pieces of the two step beams between them')
def racking_frame():
    for s in (-1, 1):
        z = s * FD / 2; upright(z, s)
        box(.22, .012, .2, FP, 0, .006, z, .002, skip='-y')
        box(.15, .012, .13, FP, 0, .018, z, .002, skip='-y')
        for x in (-.09, .09):
            for zz in (-.07, .07): bolt(x, .012, z + zz, '+y', .011, .014)
        if HI:
            for y in (.25, 4.45): bolt(.0605, y, z, '+x', .008, .006); bolt(-.0605, y, z, '-x', .008, .006)
    L = FD - UD
    for y in (.25, 4.45): sagebox(.05, .05, L + .004, 0, y, 0)
    dg = math.hypot(L, 1.0) - .02
    for i in range(4):
        sg = 1 if i % 2 else -1; sagebox(.034, dg, .036, 0, .75 + i, 0, .003, Matrix.Rotation(sg * math.atan2(L, 1.0), 3, 'X'))
    if HI:
        for i in range(5):                             # gussets where the braces meet the uprights
            z = (1 if i % 2 == 0 else -1) * (L / 2 - .035); box(.012, .1, .07, SAGE, 0, .25 + i, z, .002); bolt(.018, .25 + i, z, '+x', .008, .006); bolt(-.018, .25 + i, z, '-x', .008, .006)
    for y in (1.98, 4.2): beam(L, y)
def beam(L, y, x=0, z=0):
    """A step beam along z: a box section with a ledge down each side (the rack's edge guide)."""
    box(.074, .14, L, ORG, x, y, z, .004, skip='-z +z')
    for s in (-1, 1): box(.014, .085, L, ORG, x + s * .043, y - .0275, z, .003, skip='-z +z')
def connector(L, y):
    for s in (-1, 1):                                  # the end plate, hooked into the upright's holes
        box(.112, .2, .008, ORG, 0, y, s * (L / 2 - .004), .002)
        for x in (-.036, .036):
            for dy in (-.06, .06):
                if HI or dy > 0: bolt(x, y + dy, s * (L / 2 - .008), '-z' if s > 0 else '+z', .008, .006)
@part('RackingStepBeam', 'racking-step-beam', 'Orange step beam between two frames along a lane (3.23 m clear between uprights)')
def step_beam():
    L = SPAN; beam(L - .016, 0); connector(L, 0)
@part('RackingCrossBeam', 'racking-cross-beam', 'Orange tie beam across the top of one lane (front or back), 2.6 m from upright to upright')
def cross_beam():
    L = 2.6 - UW
    box(L - .016, .16, .095, ORG, 0, 0, 0, .006, skip='-x +x'); box(L - .016, .05, .016, ORG, 0, -.045, .0555, .003, skip='-x +x -z'); box(L - .016, .05, .016, ORG, 0, -.045, -.0555, .003, skip='-x +x +z')
    for s in (-1, 1):
        box(.008, .22, .1, ORG, s * (L / 2 - .004), 0, 0, .002)
        for f in (-1, 1): box(.05, .2, .007, ORG, s * (L / 2 + .02), 0, f * .0545, .002); [bolt(s * (L / 2 + .024), dy, f * .058, '+z' if f > 0 else '-z', .009, .007) for dy in (-.06, .06)]
@part('LaneTag', 'racking-lane-tag', 'Signs on the front upright of each lane: location tag with arrow and barcode, big lane number (live), yellow Do Not Exceed 2 plate')
def lane_tag():
    box(.106, .4125, .003, 'SignWhite', 0, .441, .0015, .0008, skip='-z'); box(.106, .15, .003, 'SignGreen', 0, 0, .0015, .0008, skip='-z'); box(.106, .234, .003, 'SignYellow', 0, -.378, .0015, .0008, skip='-z')
    e = .0034; k = 'SignBlack'; y = .605               # arrow into the lane
    emit([(.036, y, e), (.008, y + .025, e), (.008, y - .025, e), (.008, y + .01, e), (-.036, y + .01, e), (-.036, y - .01, e), (.008, y - .01, e)], [(0, 0, 1)] * 7, [[0, 1, 2], [3, 4, 5, 6]], k)
    y, s = .557, 13
    while y > .337:
        s = s * 16807 % 2147483647; t = (1 + s % 5) * .001375; quad([(-.041, y - t, e), (.041, y - t, e), (.041, y, e), (-.041, y, e)], (0, 0, 1), k); y -= t + (1 + (s >> 3) % 4) * .001375 * (1 if HI else 1.6)
    text('Do Not', 0, -.309, e, .027, k, .09); text('Exceed', 0, -.35, e, .027, k, .09); text('2', 0, -.433, e, .085, k)
    if HI:
        for yy in (.64, .243, -.268, -.488): bolt(0, yy, .003, '+z', .0035, .0015)

# ---------- openings between the warehouse and the production hall ----------
def stripe_post(x, z, h=4.8):
    a, r = .15, .018; prof = [(a - r, a), (a, a - r)]; ring_ = []
    for q in range(4): c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][q]; ring_ += [(p[0] * c - p[1] * s, p[0] * s + p[1] * c) for p in (prof[1], prof[0])]
    ys = [0.0]
    for i in range(5): ys += [.25 + .9 * i, .55 + .9 * i]
    ys.append(h)
    for i in range(len(ys) - 1):
        m = BLK if i % 2 else YEL
        for k in range(8):
            p, q = ring_[k], ring_[(k + 1) % 8]; n = V((p[0] + q[0], 0, p[1] + q[1])) if k % 2 == 0 else V((q[1] - p[1], 0, p[0] - q[0]))
            mid = V((p[0] + q[0], 0, p[1] + q[1])); n = n if n.dot(mid) > 0 else -n
            emit([(x + p[0], ys[i], z + p[1]), (x + q[0], ys[i], z + q[1]), (x + q[0], ys[i + 1], z + q[1]), (x + p[0], ys[i + 1], z + p[1])], [n] * 4, [[0, 1, 2, 3]], m)
    emit([(x + p[0], h, z + p[1]) for p in ring_], [(0, 1, 0)] * 8, [list(range(8))], m)
    box(.36, .016, .36, ST, x, .008, z, .003, skip='-y')
    for i in (-1, 1):
        for j in (-1, 1): bolt(x + i * .163, .016, z + j * .163, '+y', .012, .014)
DW, DH = 8.0, 4.8
@part('DriveOpening', 'drive-opening', 'Trim of the 8 x 4.8 m forklift opening: striped posts and header on both faces, corner angles, floor plate')
def drive_opening():
    for f in (-1, 1):
        stripe_post(DW / 2 + .2, f * .5)
        z = f * .36; box(DW, .3, .09, YEL, 0, DH + .15, z, .006)
        n = 10; xs = [-DW / 2 + .3 + .8 * i for i in range(n)]
        for x in xs: box(.3, .304, .094, BLK, x, DH + .15, z, .006)
        for x in xs[::2] if HI else xs[::3]: bolt(x + .4, DH + .24, z + f * .045, '+z' if f > 0 else '-z', .014, .01); bolt(x + .4, DH + .06, z + f * .045, '+z' if f > 0 else '-z', .014, .01)
        box(DW, .008, .1, ST, 0, DH - .004, f * .255, .002, skip='+y')      # steel angle on the concrete's lower edge
        for s in (-1, 1): box(.008, DH - .03, .1, ST, s * (DW / 2 - .004), (DH - .008 + .02) / 2, f * .255, .002)
    box(DW - .02, .02, .7, ST, 0, .01, 0, .006, skip='-y')
    for x in line(-DW / 2 + .3, DW / 2 - .3, .8):
        for z in (-.31, .31): bolt(x, .02, z, '+y', .014, .003)
@part('WalkDoorway', 'walk-doorway', 'Frame of the 1.8 x 3 m walk-through doorway: dark steel frame, threshold')
def walk_doorway():
    cw, h = 1.8, 3.0; D_ = 'DarkFrameSteel'
    for s in (-1, 1):
        box(.1, h + .12, .64, D_, s * (cw / 2 + .05), (h + .12) / 2, 0, .008, skip='-y')
        for f in (-1, 1): box(.05, h + .1, .008, D_, s * (cw / 2 + .122), (h + .1) / 2, f * .304, .002)   # cover strip lapping the wall
        box(.012, h - .02, .05, D_, s * (cw / 2 - .006), h / 2 + .01, 0, .003)                          # rebate
        for y in (.3, 1.1, 1.9, 2.7):
            for z in (-.2, .2): bolt(s * cw / 2, y, z, '-x' if s > 0 else '+x', .01, .004)
    box(cw, .12, .64, D_, 0, h + .06, 0, .008, skip='-x +x'); box(cw - .024, .012, .05, D_, 0, h - .006, 0, .003)
    for f in (-1, 1): box(cw + .29, .05, .008, D_, 0, h + .145, f * .304, .002)
    box(cw - .002, .016, .66, 'BrushedThreshold', 0, .008, 0, .005, skip='-y')
    for z in line(-.27, .27, .045 if HI else .09): box(cw - .12, .004, .012, 'BrushedThreshold', 0, .018, z, .0018, skip='-y')

# ---------- floor, walls, foundation (columns, roof and lights are the shared pieces in ../building) ----------
@part('FloorSlab_6x6', 'floor-slab', 'Polished concrete floor slab, 6 x 6 m, with a sawn joint round it (8 x 9 of them make the floor)')
def floor_slab():
    c, d = .008, .008; h = 3.0; q = h - c
    def f(ps, n, uv=None): emit(ps, [n] * len(ps), [list(range(len(ps)))], 'ConcreteFloor', [(p[0] / 4, p[2] / 4) for p in ps])
    f([(-q, 0, -q), (q, 0, -q), (q, 0, q), (-q, 0, q)], (0, 1, 0))
    for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        P_ = [((sx * a + sz * b), y, (sz * a + sx * b)) for a, b, y in ((q, -q, 0), (q, q, 0), (h, h, -d), (h, -h, -d))]; f(P_, (sx, 1, sz))
WH = 11.0
def wallpiece(w, y0, y1, hdr=False):
    """A cast concrete wall piece .6 m thick, chamfered edges, seen from both sides; origin at floor level, middle of its width."""
    c, t = .015, .3; X, a = w / 2, y0
    for s in (-1, 1):
        def uv(p): return (p[0] / 2.4 + (.31 if s < 0 else 0), p[1] / 2.4)
        A = [(-X + c, y0 + c, s * t), (X - c, y0 + c, s * t), (X - c, y1, s * t), (-X + c, y1, s * t)]
        emit(A, [(0, 0, s)] * 4, [[0, 1, 2, 3]], 'ConcreteWall', [uv(p) for p in A])
        for sx in (-1, 1):
            Q = [(sx * (X - c), y0 + c, s * t), (sx * X, y0, s * (t - c)), (sx * X, y1, s * (t - c)), (sx * (X - c), y1, s * t)]; emit(Q, [(sx, 0, s)] * 4, [[0, 1, 2, 3]], 'ConcreteWall', [uv(p) for p in Q])
        Q = [(-X + c, y0 + c, s * t), (X - c, y0 + c, s * t), (X, y0, s * (t - c)), (-X, y0, s * (t - c))]; emit(Q, [(0, -1, s)] * 4, [[0, 1, 2, 3]], 'ConcreteWall', [uv(p) for p in Q])
        if HI and not hdr:                             # lifting-insert pads
            for x in line(-X + 1.1, X - 1.1, 3.2) if w > 2.4 else [0]: box(.17, .17, .006, 'ConcreteFoundation', x, 1.6, s * (t + .003), .002)
    for sx in (-1, 1): Q = [(sx * X, y0, -t + c), (sx * X, y0, t - c), (sx * X, y1, t - c), (sx * X, y1, -t + c)]; emit(Q, [(sx, 0, 0)] * 4, [[0, 1, 2, 3]], 'ConcreteWall', [(p[2] / 2.4, p[1] / 2.4) for p in Q])
    for y, n in ((y0, -1), (y1, 1)): Q = [(-X, y, -t + c), (X, y, -t + c), (X, y, t - c), (-X, y, t - c)]; emit(Q, [(0, n, 0)] * 4, [[0, 1, 2, 3]], 'ConcreteWall', [(p[0] / 2.4, p[2] / 2.4) for p in Q])
    if hdr:                                            # steel angle on the opening's edge
        for s in (-1, 1): box(w - .02, .008, .09, ST, 0, y0 - .004, s * .255, .002, skip='+y'); box(w - .02, .09, .008, ST, 0, y0 + .045, s * .304, .002)
for nm, w in (('WallPier_7400', 7.4), ('WallPier_4400', 4.4), ('WallPier_9000', 9.0), ('WallPier_6000', 6.0), ('WallPier_3000', 3.0), ('WallPier_2400', 2.4), ('WallPier_1500', 1.5)):
    part(nm, 'wall-pieces', f'Concrete wall piece {w:g} m wide, 11 m high, .6 m thick')(lambda w=w: wallpiece(w, 0, WH))
part('WallDoorHeader_4600', 'wall-pieces', 'Concrete wall over a dock door: 4.6 m wide, 4.8 to 11 m up')(lambda: wallpiece(4.6, 4.8, WH, True))
@part('WallJointStrip', 'wall-pieces', 'Sealed joint strip between two wall pieces, both sides')
def joint():
    for s in (-1, 1): box(.05, WH, .012, 'ConcreteSealant', 0, WH / 2, s * .3, .003, skip='-y +y')
@part('Foundation_6000', 'foundation', 'Foundation wall under the walls, 6 m long, from just under the floor to the yard 1.2 m below')
def foundation():
    box(6, 1.25, .6, 'ConcreteFoundation', 0, -.629, 0, .01, skip='-x +x -y')
    for s in (-1, 1): box(6, .06, .012, 'ConcreteSealant', 0, -.05, s * .303, .003, skip='-x +x')

# ---------- signs: boards with their lettering as a separate object ----------
SIGNS = [('ShippingDock', 3.2, .8, .06, 'SignBlue', 'SignWhite', [[f'Shipping Dock {i}'] for i in range(1, 9)]), ('Dock', 1.6, .5, .08, 'SignBlue', 'SignWhite', [[f'Dock {i}'] for i in range(1, 9)]),
  ('Lanes', 3.0, .8, .06, 'SignGreen', 'SignWhite', [['Lanes 1 - 7'], ['Lanes 8 - 14']]), ('OutboundStaging', 3.6, .8, .06, 'SignBlue', 'SignWhite', [['Outbound Staging']]),
  ('PutAwayAisle', 3.2, .8, .06, 'SignGreen', 'SignWhite', [['Put-Away Aisle']]), ('ForkliftTraffic', 2.4, 1.0, .06, 'YellowPaint', 'SignBlack', [['Caution', 'Forklift Traffic']]),
  ('PedestrianWalkway', 2.4, .55, .05, 'SignWhite', 'SignBlack', [['Pedestrian Walkway']]), ('ForkliftsOnly', 2.2, .5, .08, 'YellowPaint', 'SignBlack', [['Forklifts Only']]),
  ('Warehouse', 1.5, .36, .05, 'SignGreenBright', 'SignWhite', [['Warehouse']]), ('ProductionFloor', 1.9, .36, .05, 'SignGreenBright', 'SignWhite', [['Production Floor']])]
def safe(s): return ''.join(ch for ch in s.title() if ch.isalnum())
def sign_board(w, h, t, bg, fg, flat):
    f = t / 2; sides = (1,) if flat else (1, -1)
    box(w, h, t - .012, 'SignFrame', 0, 0, 0, .004)
    for s in sides:
        d = '+z' if s > 0 else '-z'
        ring(-w / 2, w / 2, -h / 2, h / 2, .018, .006, 'SignFrame', d, (0, 0, s * (f - .006)), r=0, n=1, b=.002)
        loops([(-w / 2 + .016, w / 2 - .016, -h / 2 + .016, h / 2 - .016, .0015), (-w / 2 + .017, w / 2 - .017, -h / 2 + .017, h / 2 - .017, .002)], d, (0, 0, s * (f - .006)), bg, 0, 1, cap=True)
        a, b = h * .045, h * .095; z = s * (f - .0032); U, WW = w / 2, h / 2  # painted border line, as on the game's boards
        for x0, x1, y0, y1 in ((-U + a, U - a, WW - b, WW - a), (-U + a, U - a, -WW + a, -WW + b), (-U + a, -U + b, -WW + b, WW - b), (U - b, U - a, -WW + b, WW - b)): quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], (0, 0, s), fg)
        if HI or flat:
            for sx in (-1, 1):
                for sy in (-1, 1): bolt(sx * (w / 2 - .009), sy * (h / 2 - .009), s * f, d, .006, .003)
    if flat:
        for x in (-w * .35, w * .35): box(.05, h * .7, .03, ST, x, 0, -f - .008, .003)
def sign_text(w, h, t, lines, fg, flat):
    n = len(lines); fs = min(h * .62 / n, w * .86 / max(len(s) for s in lines) / .52)
    for s in (1,) if flat else (1, -1):
        for k, L in enumerate(lines): text(L, 0, h / 2 - h * (k + .5) / n, s * (t / 2 - .003), fs, fg, w * .84, '+z' if s > 0 else '-z')
FLAT = {'Dock', 'PedestrianWalkway', 'ForkliftsOnly', 'Warehouse', 'ProductionFloor'}
for nm, w, h, t, bg, fg, tx in SIGNS:
    fl = nm in FLAT
    part('SignBoard_' + nm, 'signs', f'{"Wall" if fl else "Hanging, double-sided"} sign board {w} x {h} m')(lambda a=(w, h, t, bg, fg, fl): sign_board(*a))
    for L in tx: part('SignText_' + safe(' '.join(L)), 'signs', 'Lettering: ' + ' / '.join(L))(lambda a=(w, h, t, L, fg, fl): sign_text(*a))
@part('SignHangerClip', 'signs', 'Eye bracket on top of a hanging board (origin: the board\'s top edge)')
def clip():
    box(.05, .006, .05, ST, 0, .003, 0, .001); box(.012, .05, .04, ST, 0, .03, 0, .003); rod(.006, .04, SD, 0, .038, 0, 'x', 8)
@part('SignHangerRod', 'signs', 'Hanger rod, 1 m: scale its height to reach the roof (origin at the bottom)')
def hanger(): rod(.009, 1.0, 'RoofSteelDark', 0, .5, 0, 'y', 8 if HI else 6, cap=False)

SPAN = 0
def main():
    global SPAN
    L = json.load(open(os.path.join(HERE, 'layout.json'))); SPAN = L['racking']['stepBeamLength']
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; info = {}
    EMP = {'LaneTag': {'LIVE_LaneNumber': (0, 0, .004), 'LIVE_LocationCode': (0, .286, .004)}}
    kit = bpy.data.collections.new('Kit_Parts'); sc.collection.children.link(kit); LIB = {}; px = 0
    for glb, ps in PARTS.items():
        made = []
        for nm, what, fn in ps:
            OBJ.clear(); obj(nm); fn(); emp = EMP.get(nm, {}); o = to_objects(kit, None, emp)[0]; made.append(o); LIB[nm] = o
            for e in emp: bpy.data.objects[e].parent = o
            bb = [[min(v.co[i] for v in o.data.vertices), max(v.co[i] for v in o.data.vertices)] for i in range(3)]
            info[nm] = dict(glb=glb + '.glb', what=what, triangles=tris([o]), size=[round(bb[0][1] - bb[0][0], 3), round(bb[2][1] - bb[2][0], 3), round(bb[1][1] - bb[1][0], 3)], materials=[m.name for m in o.data.materials])
        if not HI:
            bpy.ops.object.select_all(action='DESELECT')
            for o in made:
                o.select_set(True)
                for c in o.children: c.select_set(True)
            bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, glb + '.glb'), export_format='GLB', export_yup=True, use_selection=True, export_vertex_color='MATERIAL', export_image_format='AUTO')
    for k, v in info.items(): print(k, v['triangles'], v['size'], v['materials'])
    json.dump(info, open(os.path.join(HERE, '..', 'info-hi.json' if HI else 'info-lo.json'), 'w'))
    if HI:
        for o in LIB.values():
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
        asm = bpy.data.collections.new('Warehouse_Assembled'); sc.collection.children.link(asm); place(L, LIB, asm)
        x = 0
        for nm, o in LIB.items():                      # the kit laid out in a row beside the building, 5 m in front of it
            w = info[nm]['size'][0]; o.location = (30 + x + w / 2, -40, 0); x += w + 1
        sc.unit_settings.system = 'METRIC'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'warehouse-source.blend'), compress=True)
def place(L, LIB, coll):
    n = 0
    for p in L['pieces']:
        o = LIB.get(p['part'])
        if not o: continue
        c = bpy.data.objects.new(p['name'], o.data); c.location = B(p['pos']); c.rotation_euler = (0, 0, math.radians(p['rotY'])); s = p.get('scale', [1, 1, 1]); c.scale = (s[0], s[2], s[1]); coll.objects.link(c); n += 1
    print('placed', n, 'of', len(L['pieces']))
if __name__ == '__main__': main()
