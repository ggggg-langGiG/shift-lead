# The production hall as a modular kit, built from code.
#   python make_building.py        -> ../*.glb (browser) and ../layout.json, ../scripts/built-sizes.json (write_lists.py turns the plan into ../layout.json and ../parts.json)
#   python make_building.py --hi   -> ../building-source.blend (high detail, for Unreal: collections "Kit" and "Hall_Assembled")
from kit import *
import kit, json
from hall_plan import *
CON, FLR, YEL, SAF, DK, FRM_, GAL, LAMP = 'ConcreteWall', 'ConcreteFloor', 'PaintedSteelYellow', 'SafetyYellow', 'RoofSteelDark', 'WindowFrameDark', 'GalvanisedSteel', 'WarmLamp'
CW, GR = 'CatwalkSteel', 'GratingSteel'
def bar(a, b, r, mat, s=8, cap=False):
    """A round (or, with s=4, square) bar between two points."""
    a, b = V(a), V(b); d = (b - a).normalized(); n = d.cross(V((0, 1, 0)) if abs(d.y) < .9 else V((1, 0, 0))).normalized(); m = d.cross(n); vs, ns, fs = [], [], []
    if s == 4:
        for i in range(4):
            k0, k1 = math.pi / 4 + i * math.pi / 2, math.pi / 4 + (i + 1) * math.pi / 2; e = [n * math.cos(k) + m * math.sin(k) for k in (k0, k1)]
            emit([a + e[0] * r, a + e[1] * r, b + e[1] * r, b + e[0] * r], [e[0] + e[1]] * 4, [[0, 1, 2, 3]], mat)
        return
    s = seg(s)
    for k in range(s + 1): t = 2 * math.pi * k / s; e = n * math.cos(t) + m * math.sin(t); vs += [a + e * r, b + e * r]; ns += [e, e]
    emit(vs, ns, [[2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1] for k in range(s)], mat)
    if cap:
        for p, q in ((a, -1), (b, 1)): emit([p + (n * math.cos(2 * math.pi * k / s) + m * math.sin(2 * math.pi * k / s)) * r for k in range(s)], [d * q] * s, [list(range(s))], mat)
def torus(c, R, r, mat, ax, a0=0, a1=360, n=20, m=6):
    """ax: the ring's axis as a letter."""
    n = seg(n); m = m + 2 if HI else m; M3 = AX[ax]; vs, ns, fs = [], [], []; full = a1 - a0 >= 360
    for i in range(n + 1):
        A = math.radians(a0 + (a1 - a0) * i / n)
        for j in range(m + 1): B = 2 * math.pi * j / m; e = V((math.cos(A) * math.cos(B), math.sin(B), math.sin(A) * math.cos(B))); vs.append(V(c) + M3 @ (V((math.cos(A), 0, math.sin(A))) * R + e * r)); ns.append(M3 @ e)
    emit(vs, ns, [[i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j] for i in range(n) for j in range(m)], mat)

# ---------- shell ----------
for n, (w, y0, y1) in WALLSIZES.items():               # origin: floor level, middle of the panel, wall centre line; +z faces the hall
    piece(n, 'walls'); b = .018 if w > .3 else 0; sk = '-y' if y0 == 0 else ''
    def slab(a, c, s): box(w, c - a, .6, CON, 0, (a + c) / 2, 0, b, skip=s)
    if y1 == 13: slab(y0, 11.8, sk); slab(11.8, 13, '+y')       # the reveal line near the top (V groove from the two bevels)
    else: slab(y0, y1, sk)
piece('FoundationWall', 'structure'); box(5.55, 1.25, .6, 'FoundationConcrete', 0, -.629, 0, .012, skip='-y')
piece('FloorSlab', 'structure'); fx, fz = FLOOR; g = .006
loops([(-fx/2, fx/2, -fz/2, fz/2, -.012), (-fx/2 + g, fx/2 - g, -fz/2 + g, fz/2 - g, 0)], '+y', (0, 0, 0), FLR, cap=True)
def column(h):
    piece(f'ColumnYellow_{round(h)}', 'structure'); w = .55; e = .275       # built-up box column: plates with small lips, base plate, gussets, cap
    box(w - .03, h - .1, w - .03, YEL, 0, .06 + (h - .1) / 2, 0, .014, skip='-y +y')
    for s in (-1, 1): box(w, h - .1, .03, YEL, 0, .06 + (h - .1) / 2, s * (e - .015), .006, skip='-y +y')
    box(.9, .045, .9, YEL, 0, .0385, 0, .008, skip='-y'); box(.94, .016, .94, 'FoundationConcrete', 0, .008, 0, .004, skip='-y')
    for s in (-1, 1):
        for x in (-.17, .17):                          # gussets
            emit([(x + dx, y, s * z) for dx in (-.009, .009) for y, z in ((.06, e), (.06, .43), (.1, .43), (.4, e + .02), (.4, e))], [(-1, 0, 0)] * 5 + [(1, 0, 0)] * 5, [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]], YEL)
            quad([(x + dx, y, s * z) for dx, y, z in ((-.009, .1, .43), (.009, .1, .43), (.009, .4, e + .02), (-.009, .4, e + .02))], (0, .5, s), YEL)
            quad([(x + dx, y, s * z) for dx, y, z in ((-.009, .06, .43), (.009, .06, .43), (.009, .1, .43), (-.009, .1, .43))], (0, 0, s), YEL)
        for z in (-.37, 0, .37) if HI else (-.37, .37):
            lathe([(.03, 0), (.03, .018), (.013, .018), (.013, .05), (0, .05)] if HI else [(.028, 0), (.022, .03), (0, .034)], GAL, s * .37, .061, z, s=6)
    box(.75, .04, .75, YEL, 0, h - .02, 0, .006, skip='+y')
    if HI:
        for y in line(3, h - 1, 3.3): box(w + .012, .012, w + .012, YEL, 0, y, 0, .003)
column(13); column(11)
# ---------- roof ----------
piece('RoofDeck', 'structure'); dx, dz = DECK; n = 18; p = dx / n             # underside at y 0; real trapezoid ribs, .31 m pitch
for i in range(n):
    x = -dx / 2 + i * p; q = [(x, .012), (x + p * .42, .012), (x + p * .54, .085), (x + p * .88, .085), (x + p, .012)]
    for (a, ya), (c, yc) in zip(q, q[1:]): quad([(a, ya, -dz/2), (c, yc, -dz/2), (c, yc, dz/2), (a, ya, dz/2)], (yc - ya, -(c - a), 0), 'RoofDeckDark')
quad([(-dx/2, .4, -dz/2), (dx/2, .4, -dz/2), (dx/2, .4, dz/2), (-dx/2, .4, dz/2)], (0, 1, 0), 'RoofMembrane')
piece('RoofFascia', 'structure')                       # the roof's edge: +z is out, origin on the wall's outside line under the deck
W5 = 5.55 / 2
box(5.55, .42, .03, FRM_, 0, .2, .285, .006, skip='-x +x'); box(5.55, .03, .16, FRM_, 0, .425, .235, .006, skip='-x +x'); quad([(-W5, .004, 0), (W5, .004, 0), (W5, .004, .285), (-W5, .004, .285)], (0, -1, 0), FRM_)
piece('RoofJoist', 'structure')                        # 3.5 m of open-web joist along z, top against the deck
y0, y1 = -.545, -.012
for y in (y0 + .025, y1 - .025):
    for s in (-1, 1): box(.045, .05, 3.5, DK, s * .036, y, 0, .004 if HI else 0, skip='-z +z')
for i in range(4):
    a, c = -1.75 + .875 * i, -1.75 + .875 * (i + .5); bar((0, y1 - .03, a), (0, y0 + .03, c), .017, DK, 4 if not HI else 8); bar((0, y0 + .03, c), (0, y1 - .03, a + .875), .017, DK, 4 if not HI else 8)
piece('RoofGirder', 'structure')                       # 6 m of I-beam along x; the joists sit on it
t, b0 = -.548, -1.1
box(6, .03, .3, DK, 0, t - .015, 0, .005, skip='-x +x'); box(6, .03, .3, DK, 0, b0 + .015, 0, .005, skip='-x +x'); box(6, t - b0 - .06, .018, DK, 0, (t + b0) / 2, 0, 0, skip='-x +x -y +y')
for x in (-2.5, 0, 2.5):
    for s in (-1, 1): box(.014, t - b0 - .06, .125, DK, x, (t + b0) / 2, s * .073, 0, skip='-y +y')
for s in (-1, 1):                                      # bolted splice at one end
    box(.5, .34, .014, DK, 2.72, (t + b0) / 2, s * .016, .003)
    for x in (2.55, 2.68):
        for y in (-.93, -.82, -.71): bolt(x, y, s * .023, '+z' if s > 0 else '-z', .016)
# ---------- lights and fans: origin on the roof's underside, hanging down ----------
piece('HighBayLight', 'highbay-light'); LY = -2.4
bar((0, 0, 0), (0, LY + .42, 0), .012, GAL, 5); lathe([(.07, 0), (.07, -.03), (0, -.03)], DK, 0, -.001, 0, s=8)
lathe([(0, .44), (.03, .43), (.03, .38), (.13, .37), (.14, .3), (.29, .285), (.3, .255), (.415, .02), (.42, 0), (.395, -.004), (.365, .012)], 'LampHousing', 0, LY, 0, s=16)
for k in range(16 if HI else 6): a = 2 * math.pi * k / (16 if HI else 6); box(.13, .075, .006, 'LampHousing', .205 * math.cos(a), LY + .325, .205 * math.sin(a), 0, Matrix.Rotation(-a, 3, 'Y'), skip='-y')
lathe([(.37, .01), (.35, -.012), (0, -.022)], LAMP, 0, LY, 0, s=16)
piece('CeilingFan', 'ceiling-fan')
lathe([(.16, 0), (.16, -.02), (.06, -.05), (.045, -.06), (.045, -2.5), (.09, -2.52), (.24, -2.56), (.27, -2.6), (.27, -2.68), (.2, -2.7)], DK, 0, 0, 0, s=16)
for k in range(4): a = math.pi / 4 + k * math.pi / 2; bar((.8 * math.cos(a), 0, .8 * math.sin(a)), (.05 * math.cos(a), -1.9, .05 * math.sin(a)), .005, GAL, 4)   # guy wires
obj('CeilingFan_Rotor', (0, -2.8, 0)); y = -2.8
lathe([(0, .1), (.3, .1), (.35, .07), (.35, -.12), (.31, -.15), (.12, -.19), (0, -.19)], DK, 0, y, 0, s=20)
for k in range(6):
    R = Matrix.Rotation(k * math.pi / 3, 3, 'Y'); T = Matrix.Rotation(.12, 3, 'X'); c = [(-.16, .0), (-.1, .022), (.0, .027), (.1, .012), (.16, 0), (.1, -.004), (-.1, -.006)]
    def st(x, m=1): return [V((x, y, 0)) + T @ V((0, q[1] * m, q[0] * m)) for q in c]
    A, B = st(.48), st(3.7, .82); q = len(c); vs, ns, fs = [], [], []
    for i in range(q):
        P_, Q_ = c[i], c[(i + 1) % q]; nn = T @ V((0, -(Q_[0] - P_[0]), (Q_[1] - P_[1]))); nn = nn if nn.dot(T @ V((0, (P_[1] + Q_[1]) / 2 - .008, (P_[0] + Q_[0]) / 2))) > 0 else -nn
        emit([R @ (v - V((0, y, 0))) + V((0, y, 0)) for v in (A[i], A[(i + 1) % q], B[(i + 1) % q], B[i])], [R @ nn] * 4, [[0, 1, 2, 3]], 'FanBlade')
    emit([R @ (v - V((0, y, 0))) + V((0, y, 0)) for v in B], [R @ V((1, 0, 0))] * q, [list(range(q))], 'FanBlade')
    box(.42, .016, .14, GAL, *(R @ V((.47, 0, 0)) + V((0, y - .016, 0))), .003, R @ T)
    box(.02, .11, .29, 'FanBlade', *(R @ V((3.71, 0, 0)) + V((0, y + .035, 0))), .004, R @ T)
    for i in (.42, .6): bolt(*(R @ V((i, .025, 0)) + V((0, y, 0))), '+y', .016)
# ---------- window: 11 x 7.6 m opening, sill at 1.4 m; origin on the floor under its middle, wall centre line ----------
piece('WindowUnit', 'window'); W, a0, a1 = 11.0, 1.4, 9.0; ym = (a0 + a1) / 2
for y, s in ((a0, 1), (a1, -1)): box(W + .2, .14, .8, FRM_, 0, y, 0, .012); box(W, .05, .5, FRM_, 0, y + s * .092, 0, .006, skip='-y' if s > 0 else '+y')
for s in (-1, 1): box(.07, 7.46, .7, FRM_, s * (W / 2 - .035), ym, 0, .008, skip='-y +y')
for k in range(1, 6): box(.09, 7.46, .7, FRM_, -W / 2 + k * W / 6, ym, 0, .01, skip='-y +y')
g6 = W / 6
for k in range(6):
    x = -W / 2 + (k + .5) * g6; o = .045 + (.0125 if k in (0, 5) else 0); xx = x + (.0125 if k == 0 else -.0125 if k == 5 else 0); w = g6 - .09 - (.025 if k in (0, 5) else 0)
    box(w, .09, .7, FRM_, xx, ym, 0, .01, skip='-x +x')
    if HI:                                             # glazing beads and a rubber gasket line round every pane
        for lo, hi in ((a0 + .117, ym - .045), (ym + .045, a1 - .117)):
            for zd in (-1, 1): ring(-w/2, w/2, lo, hi, .035, .02, RUB, '+z' if zd > 0 else '-z', (xx, 0, zd * .025), r=.004, n=1, b=.004)
obj('WindowUnit_Glass')
for zz, s in ((.025, 1), (-.025, -1)):
    for k in range(6):
        for lo, hi in ((a0 + .1, ym - .04), (ym + .04, a1 - .1)): x = -W / 2 + k * g6; quad([(x + .04, lo, zz), (x + g6 - .04, lo, zz), (x + g6 - .04, hi, zz), (x + .04, hi, zz)], (0, 0, s), 'WindowGlass')
# ---------- catwalk: origin on the wall's inside face at deck level (6.2 m); 2 m along x, 1.1 m deep in +z ----------
def deck(name, hatch):
    piece(name, 'catwalk'); D = 1.1; N = 28 if HI else 15; hx = .5
    def bars(x0, x1, z0, z1):
        for i in range(N):
            z = .03 + (D - .06) * i / (N - 1)
            if z0 <= z <= z1: box(x1 - x0, .032, .007 if HI else .012, GR, (x0 + x1) / 2, .014, z, 0, skip='-x +x' if not HI else '-x +x')
        k = max(1, round((x1 - x0) / (.1 if HI else .25)))
        for i in range(k): box(.01, .012, z1 - z0 - .02, GR, x0 + (x1 - x0) * (i + .5) / k, .022, (z0 + z1) / 2, 0, skip='-z +z -y')
    if hatch:
        bars(-1, -hx - .01, 0, D); bars(hx + .01, 1, 0, D); bars(-hx, hx, 1.03, D)
        for s in (-1, 1): box(.02, .1, 1.03, CW, s * (hx + .01), .0, .515, .003, skip='-z')
        box(1.04, .1, .02, CW, 0, 0, 1.03, .003)
    else: bars(-1, 1, 0, D)
    box(2, .13, .02, CW, 0, .085, D - .01, .004, skip='-x +x'); box(2, .03, .02, CW, 0, .0, D - .01, 0, skip='-x +x'); box(2, .05, .02, CW, 0, 0, .012, 0, skip='-x +x -z')   # toe board, edge bars
    if not hatch: box(2, .12, .05, CW, 0, -.07, D / 2, .006, skip='-x +x')   # stringer
    else:
        for s in (-1, 1): box(.49, .12, .05, CW, s * .755, -.07, D / 2, .006, skip='-x +x')
    zr = D - .035
    for h in (1.07, .55): bar((-1, h, zr), (1, h, zr), .025 if h > 1 else .02, SAF, 8)
    box(.05, 1.03, .05, SAF, -.0, .54, zr, .006, skip='-y +y'); box(.09, .13, .012, SAF, 0, .09, D + .006, .003, skip='-z')
    if HI:
        for y in (.06, .12): bolt(0, y, D + .012, '+z', .012)
deck('CatwalkDeck_200', False); deck('CatwalkDeck_Hatch', True)
piece('CatwalkEndPost', 'catwalk'); box(.05, 1.1, .05, SAF, 0, .55, 1.065, .006, skip='-y')
for h in (1.07, .55): bar((0, h, .02), (0, h, 1.05), .025 if h > 1 else .02, SAF, 8)
for z in (.012,): box(.09, .62, .02, CW, 0, .81, z, .003, skip='-z')
piece('CatwalkBracket', 'catwalk')
box(.12, .9, .024, CW, 0, -.5, .012, .004, skip='-z'); box(.06, .09, 1.07, CW, 0, -.08, .55, .006, skip='-z')
bar((0, -.83, .03), (0, -.13, .8), .03, CW, 4 if not HI else 10); box(.09, .09, .012, CW, 0, -.83, .03, 0, skip='-z')
for x in (-.04, .04):
    for y in (-.2, -.5, -.8) if HI else (-.62,): bolt(x, y, .024, '+z', .014)
piece('CatwalkLadder', 'catwalk'); H = 7.3; z = .22             # origin on the floor at the wall's inside face; caged from 2.4 m up
for s in (-.22, .22): box(.05, H, .045, SAF, s, H / 2, z, .006, skip='-y'); box(.09, .015, .12, SAF, s, .0075, z, 0)
y = .3
while y < 6.25: bar((-.2, y, z), (.2, y, z), .0165, CW, 6); y += .3
for y in (1.2, 3.6, 5.9):
    for s in (-.22, .22): box(.04, .04, z - .02, CW, s, y, z / 2, 0, skip='-z +z'); box(.09, .09, .012, CW, s, y, .006, 0, skip='-z')
y = 2.4; hoops = []
while y < 7.2: hoops.append(y); y += .9
def hoop(y):                                           # flat-bar U: from the stiles out and round
    pts = [(-.235, z)] + [(-.38 * math.cos(math.radians(k)), .62 + .38 * math.sin(math.radians(k))) for k in range(0, 181, 15 if HI else 30)] + [(.235, z)]
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        d = V((xb - xa, 0, zb - za)); n = V((-d.z, 0, d.x)).normalized()
        if n.dot(V(((xa + xb) / 2, 0, (za + zb) / 2 - .5))) < 0: n = -n
        for s in (1, -1): quad([(xa + n.x * .003 * s, y - .025, za + n.z * .003 * s), (xb + n.x * .003 * s, y - .025, zb + n.z * .003 * s), (xb + n.x * .003 * s, y + .025, zb + n.z * .003 * s), (xa + n.x * .003 * s, y + .025, za + n.z * .003 * s)], n * s, SAF)
for y in hoops: hoop(y)
for k in (0, 45, 90, 135, 180): a = math.radians(k); bar((-.37 * math.cos(a), hoops[0], .62 + .37 * math.sin(a)), (-.37 * math.cos(a), hoops[-1], .62 + .37 * math.sin(a)), .012, SAF, 4)
# ---------- pipes: straight 3.2 m along +x from the origin; elbows on the corner point, coming up from -y and leaving along +x ----------
def pmat(k): return GAL if k == 'R10' else ST
SEG_ = {'R24': 20, 'R20': 18, 'R13': 14, 'R11': 14, 'R10': 12, 'R07': 10}
for k, r in PIPES.items():
    s = SEG_[k]; big = r > .1; lap = .008 if big else 0
    piece('PipeStraight_' + k, 'pipes'); rod(r, MOD, pmat(k), MOD / 2, 0, 0, 'x', s, cap=False)
    if big:                                            # rolled laps of the insulation's steel jacket
        for x in line(0, MOD, MOD / 3)[:-1]: rod(r + .006, .05, SD, x + .025, 0, 0, 'x', s, b=.004)
    if k in ('R10',): rod(r + .02, .06, GAL, .03, 0, 0, 'x', s)
    if k in LEG and k not in ('R10', 'R07'):
        piece('PipeElbow_' + k, 'pipes'); l = LEG[k]; R = l; n = seg(6); ss = seg(s); vs, ns, uv, fs = [], [], [], []
        for i in range(n + 1):
            a = math.pi / 2 * i / n; c = V((R - R * math.cos(a), -R + R * math.sin(a), 0)); out = V((-math.cos(a), math.sin(a), 0))
            for j in range(ss + 1): b = 2 * math.pi * j / ss; e = out * math.cos(b) + V((0, 0, 1)) * math.sin(b); vs.append(c + e * r); ns.append(e); uv.append((b * r / TILE, a * R / TILE))
            if i in (0, n) or (HI and i % 2 == 0):
                rot = Matrix((V((out.x, out.y, 0)), V((out.y, -out.x, 0)), V((0, 0, 1)))).transposed()
                lathe([(r, -.02), (r + .007, -.02), (r + .007, .02), (r, .02)], SD, *c, s=s, rot=rot)
        emit(vs, ns, [[i * (ss + 1) + j, i * (ss + 1) + j + 1, (i + 1) * (ss + 1) + j + 1, (i + 1) * (ss + 1) + j] for i in range(n) for j in range(ss)], ST, uv)
        piece('PipeBand_' + k, 'pipes'); obj('LIVE_PipeBand_' + k)      # yellow label band, .5 m long, middle at the origin; the game prints the text
        rod(r + .016, .5, 'LabelYellow', 0, 0, 0, 'x', s, cap=False)
        for x in (-.235, .235): lathe([(r, -.015), (r + .022, -.015), (r + .022, .015), (r, .015)], 'BlackPaint', x, 0, 0, 'x', s)
        piece('PipeHanger_' + k, 'pipes')              # split clamp and eye nut; the rod to the roof is HangerRod
        lathe([(r, -.025), (r + .018, -.025), (r + .018, .025), (r, .025)], GAL, 0, 0, 0, 'x', s)
        for y in (-1, 1): box(.05, .05, .07, GAL, 0, y * (r + .03), 0, .004); 
        rod(.022, .04, GAL, 0, r + .06, 0, 'y', 6)
    if k != 'R07':
        piece('PipeWallFlange_' + k, 'pipes'); rod(r + .08, .04, SD, -.02, 0, 0, 'x', s, b=.006); rod(r + .035, .05, SD, -.065, 0, 0, 'x', s, b=.006)   # +x points into the wall, origin on its face
        bolts_round(-.04, 0, 0, r + .058, 8 if big else 6, '-x', .013)
    if k in ('R13', 'R11'):
        piece('PipeFootFlange_' + k, 'pipes'); rod(r + .05, .025, SD, 0, .0125, 0, 'y', s, b=.004); rod(r + .05, .025, SD, 0, .042, 0, 'y', s, b=.004); bolts_round(0, .0545, 0, r + .028, 8, '+y', .011)
        piece('PipeValve_' + k, 'pipes')               # flanged valve on a riser; the red handwheel faces +x
        lathe([(r, -.17), (r * 1.35, -.17), (r * 1.35, -.14), (r * 1.08, -.14), (r * 1.2, -.05), (r * 1.2, .05), (r * 1.08, .14), (r * 1.35, .14), (r * 1.35, .17), (r, .17)], SD, 0, 0, 0, s=s)
        lathe([(.07, r * .9), (.07, r + .05), (.09, r + .05), (.09, r + .068), (.045, r + .068), (.03, r + .1), (.012, r + .1), (.012, r + .165), (0, r + .165)], SD, 0, 0, 0, 'x', 12)
        obj(f'PipeValve_{k}_Handwheel', (r + .14, 0, 0)); torus((r + .14, 0, 0), .11, .013, 'RedHandle', 'x', n=18, m=5)
        for a in (0, 60, 120): c = V((0, math.cos(math.radians(a)), math.sin(math.radians(a)))) * .11; bar(V((r + .14, 0, 0)) - c, V((r + .14, 0, 0)) + c, .009, 'RedHandle', 4)
        lathe([(.03, r + .125), (.03, r + .15), (0, r + .155)], 'RedHandle', 0, 0, 0, 'x', 8)
piece('PipeBranch_R07', 'pipes')                       # small drop off the underside of the .24 m main: origin on the main's centre, drop goes down
rod(.07, .1, ST, 0, -.28, 0, 'y', 10, cap=False); lathe([(.13, -.2), (.13, -.236), (.085, -.27), (.072, -.27)], SD, 0, 0, 0, s=10); rod(.105, .04, SD, 0, -.31, 0, 'y', 10, b=.004)
piece('PipeTee_R10', 'pipes')                          # branch out of a .24 m riser: origin on the riser's centre, branch along +x to .29
rod(.165, .05, SD, .235, 0, 0, 'x', 14, b=.006); rod(.1, .06, GAL, .26, 0, 0, 'x', 12, cap=False)
piece('HangerRod', 'pipes'); bar((0, 0, 0), (0, -1, 0), .012, GAL, 5)     # 1 m threaded rod from the roof down; scale y to the length
# ---------- front entrance (origin floor, middle of the 1.6 x 2.67 m opening, wall centre; +z in) ----------
AL, CN, GL = 'AnodisedDark', 'StepConcrete', 'DoorGlass'
piece('FrontEntrance', 'front-entrance'); FW, FH = 1.4, 2.55
for s in (-1, 1): box(.1, FH + .12, .64, AL, s * (FW / 2 + .05), (FH + .12) / 2, 0, .008, skip='-y'); box(.02, FH, .03, RUB, s * (FW / 2 - .01), FH / 2, .2, 0)
box(FW, .12, .64, AL, 0, FH + .06, 0, .008, skip='-x +x'); box(FW, .02, .03, RUB, 0, FH - .01, .2, 0); box(FW, .02, .64, ST, 0, .01, 0, .004, skip='-y')
for i in range(5): box(FW - .06, .004, .02, SD, 0, .022, -.2 + i * .06, 0, skip='-y')
box(4.2, YD, 2.3, CN, 0, -YD / 2, -1.45, .02, skip='-y +z')                 # landing
for k in range(3): h = YD - .3 * (k + 1); box(3, h, .3, CN, 0, -YD + h / 2, -2.75 - .3 * k, .015, skip='-y +z'); box(2.9, .004, .05, SAF, 0, -.3 * (k + 1) + .002, -2.86 - .3 * k, 0, skip='-y')
box(2.9, .004, .05, SAF, 0, .002, -2.56, 0, skip='-y')
for s in (-1, 1):                                      # rails: same line as the game's, posts on plates, a mid rail
    x = s * 1.55; tube([(x, .0, -2.45), (x, 1.0, -2.45), (x, .1, -3.6), (x, -.9, -3.6)], .03, SAF, 8, .1); bar((x, .5, -2.45), (x, -.4, -3.6), .018, SAF, 6)
    box(.13, .012, .13, SAF, x, .006, -2.45, 0, skip='-y')
    lathe([(.065, 0), (.065, .012), (.03, .012)], SAF, x, -.9, -3.6, s=10)
    if s: box(.13, .3, .3, CN, x, -1.05, -3.6, .01, skip='-y')               # footing block beside the bottom step
c = FH + .75; box(3.4, .16, 1.9, AL, 0, c, -1.25, .012, skip='+z'); box(3.46, .05, 1.94, AL, 0, c + .1, -1.25, .008, skip='+z')
for x in line(-1.55, 1.55, .31 if HI else .62): box(.02, .012, 1.78, DK, x, c - .086, -1.25, 0, skip='+y -z +z')
for s in (-1, 1): bar((s * 1.45, c + .12, -1.95), (s * 1.45, c + 1.0, -.31), .014, ST, 6); box(.12, .16, .02, ST, s * 1.45, c + 1.0, -.31, .003, skip='+z'); box(.1, .06, .1, ST, s * 1.45, c + .14, -1.95, .004)
box(.56, .03, .56, AL, 0, c - .083, -1.3, .004, skip='+y'); obj('FrontEntrance_Downlight'); box(.5, .02, .5, LAMP, 0, c - .1, -1.3, 0, skip='+y')
obj('FrontEntrance_DoorLeaf', (-FW / 2, 0, .16)); LW = FW - .02; hx, hz = -FW / 2, .16                 # hinged on the -x side, swings in
for px in (.06, LW - .05): box(.1, FH - .03, .05, AL, hx + px, FH / 2, hz, .006)
box(LW - .2, .12, .05, AL, hx + LW / 2, FH - .08, hz, .006, skip='-x +x'); box(LW - .2, .26, .05, AL, hx + LW / 2, .15, hz, .006, skip='-x +x'); box(LW - .24, .2, .004, ST, hx + LW / 2, .15, hz + .027, 0)
for z in (-.012, .012): quad([(hx + .1, .27, hz + z), (hx + LW - .09, .27, hz + z), (hx + LW - .09, FH - .13, hz + z), (hx + .1, FH - .13, hz + z)], (0, 0, z), GL)
if HI:
    for s in (-1, 1): ring(-(LW - .2) / 2, (LW - .2) / 2, .28, FH - .14, .02, .008, RUB, '+z' if s > 0 else '-z', (hx + LW / 2 + .005, 0, hz + s * .012), r=.004, n=1, b=.002)
bar((hx + .1, 1.05, hz + .08), (hx + LW - .08, 1.05, hz + .08), .02, ST, 8, True)               # push bar inside
for px in (.1, LW - .09): box(.07, .09, .07, SD, hx + px, 1.05, hz + .05, .006)
tube([(hx + LW - .1, 1.0, hz - .02), (hx + LW - .1, 1.0, hz - .085), (hx + LW - .1, 1.5, hz - .085), (hx + LW - .1, 1.5, hz - .02)], .0145, ST, 8, .03)
for y in (.3, 1.27, 2.25): rod(.013, .13, ST, hx + .0, y, hz + .025, 'y', 8)
box(.3, .07, .06, SD, hx + .3, FH - .06, hz + .055, .006); bar((hx + .42, FH - .02, hz + .07), (hx + .16, FH + .04, hz + .12), .008, SD, 4)
# ---------- side door (origin floor, middle of the 2 x 3.12 m opening; +z in, +x is the hinge side) ----------
piece('SideDoor', 'side-door'); DW, DH = 1.8, 3.0
for s in (-1, 1): box(.1, DH + .12, .64, FRM_, s * (DW / 2 + .05), (DH + .12) / 2, 0, .008, skip='-y'); box(.022, DH, .03, FRM_, s * (DW / 2 - .011), DH / 2, -.225, 0, skip='-y')
box(DW, .12, .64, FRM_, 0, DH + .06, 0, .008, skip='-x +x'); box(DW, .018, .03, FRM_, 0, DH - .009, -.225, 0); box(DW, .02, .64, ST, 0, .01, 0, .004, skip='-y')
E1 = 'ExitGreen'; box(.46, .19, .03, 'LampHousing', 0, DH + .42, .315, .005, skip='-z'); obj('SideDoor_ExitSign'); box(.42, .15, .018, E1, 0, DH + .42, .337, 0, skip='-z')
obj('SideDoor')
lathe([(.05, 0), (.05, .02), (.02, .03), (.02, .12)], DK, 0, DH + .56, -.3, rot=Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))), s=10)
lathe([(0, .17), (.05, .165), (.06, .13), (.17, .02), (.175, 0), (.16, -.002), (.15, .01)], DK, 0, DH + .43, -.48, s=16); obj('SideDoor_Lamp'); lathe([(.15, .012), (.12, -.01), (0, -.018)], LAMP, 0, DH + .43, -.48, s=16)
obj('SideDoor')
box(5.0, YD, 2.9, CN, -.4, -YD / 2, -1.75, .02, skip='-y +z')                # stoop: along the wall from x 2.1 to -2.9
for k in range(3): h = YD - .3 * (k + 1); box(.3, h, 2.9, CN, -3.05 - .3 * k, -YD + h / 2, -1.75, .015, skip='-y +x +z'); box(.05, .004, 2.8, SAF, -3.16 - .3 * k, -.3 * (k + 1) + .002, -1.75, 0, skip='-y')
xa, xb, za, zb = 2.1 - .04, -2.9 + .04, -.35, -3.15
tube([(xa, 1.0, za), (xa, 1.0, zb), (xb, 1.0, zb)], .03, SAF, 8, .1); tube([(xa, .52, za), (xa, .52, zb), (xb, .52, zb)], .02, SAF, 6, .08)
for px, pz in ((xa, za), (xa, (za + zb) / 2), (xa, zb + .1), (xa - .1, zb), ((xa + xb) / 2, zb), (xb, zb)): bar((px, 0, pz), (px, 1.0, pz), .025, SAF, 8); box(.12, .012, .1, SAF, px, .006, pz, 0, skip='-y')
obj('SideDoor_Leaf', (DW / 2, 0, -.27)); hx, hz = DW / 2, -.27; LW = DW - .02; DM = 'DoorPaintGrey'       # hinge on +x, swings out
X_ = hx - LW / 2 - .005; box(LW, DH - .035, .05, DM, X_, .025 + (DH - .035) / 2, hz, .006)
for s in (-1, 1): box(LW - .1, .3, .004, ST, X_, .22, hz + s * .027, 0)                          # kick plates
if HI:
    for s in (-1, 1):
        for y0, y1 in ((.5, 1.4), (1.65, 2.75)): ring(-LW / 2 + .18, LW / 2 - .18, y0, y1, .02, .006, DM, '+z' if s > 0 else '-z', (X_, 0, hz + s * .025), r=.02, n=2, b=.003)
box(LW * .82, .05, .045, ST, hx - LW * .52, 1.05, hz + .075, .008); box(LW * .5, .012, .012, 'RedHandle', hx - LW * .52, 1.05, hz + .101, 0, skip='-z')     # push bar inside
for px in (LW * .13, LW * .91): box(.09, .1, .07, SD, hx - px, 1.05, hz + .06, .008)
px = hx - LW + .12; tube([(px, .87, hz - .02), (px, .87, hz - .09), (px, 1.23, hz - .09), (px, 1.23, hz - .02)], .0145, ST, 8, .03); box(.09, .46, .008, ST, px, 1.05, hz - .029, .002, skip='+z'); lathe([(.022, 0), (.02, .012), (0, .013)], SD, px, 1.36, hz - .025, rot=Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))), s=10)
for y in (.35, 1.5, 2.65): rod(.013, .14, SD, hx + .002, y, hz - .03, 'y', 8)
box(.34, .08, .065, SD, hx - .34, DH - .09, hz + .055, .008); bar((hx - .22, DH - .09, hz + .1), (hx - .5, DH - .03, hz + .2), .009, SD, 4)
# ---------- the watcher eye (origin: the eyeball's centre, 7.2 m up; head faces +z) ----------
K = 2.9; LID, WH_ = 'EyeLidMetal', 'EyeWhite'; piece('WatcherEye', 'watcher-eye')
bar((0, .85 * K, 0), (0, 5.8, 0), .068, GAL, 12); lathe([(.24, 5.8), (.24, 5.76), (.1, 5.72), (.068, 5.7)], GAL, 0, 0, 0, s=14)
lathe([(.5 * K * .4, .5 * K), (.87, .53 * K), (.87, .55 * K), (.8, .575 * K), (.68, .69 * K), (.638, .71 * K), (.2, .72 * K), (.2, .735 * K), (0, .735 * K)], LID, 0, 0, 0, s=28)
bolts_round(0, .706 * K, 0, .55, 10, '+y', .035)
obj('WatcherEye_Lamp', (0, .78 * K, 0)); r = .09 * K; lathe([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(-60, 90, 15)] + [(0, r)], 'EyeLampRed', 0, .78 * K, 0, s=16)
obj('WatcherEye')
torus((0, .78 * K, 0), r + .01, .012, DK, 'y', n=18)
for a in (0, 90): torus((0, .78 * K, 0), r + .012, .012, DK, 'x' if a else 'z', 0 if a else 0, 180 if a == 0 else 180, n=12, m=4) if HI else None
obj('WatcherEye_Head', (0, 0, 0)); torus((0, 0, 0), .575 * K, .035, LID, 'z', n=36, m=6)              # ring the lids hinge on
for s in (-1, 1): rod(.13, .16, LID, s * .585 * K, 0, 0, 'x', 16, b=.02); rod(.06, .18, GAL, s * .59 * K, 0, 0, 'x', 10, b=.01)
FZ = AX['z']
def cap(r0, a, b, mat, s, n):
    """A slice of a sphere round +z from angle a to b (radians)."""
    lathe([(r0 * math.sin(a + (b - a) * k / n) if a + (b - a) * k / n > 1e-6 else 0, r0 * math.cos(a + (b - a) * k / n)) for k in range(n, -1, -1)], mat, 0, 0, 0, rot=FZ, s=s, crease=.5)
obj('WatcherEye_Ball', (0, 0, 0)); R = .5 * K
cap(R, .46, math.pi, WH_, 48 if HI else 36, 24 if HI else 18)
b_ = OBJ['WatcherEye_Ball']                            # the painted white is laid on looking straight at the pupil: angle from the pupil = distance from the picture's middle
for i, q_ in enumerate(b_.v):
    t_, p_ = math.acos(max(-1, min(1, q_.z / q_.length))), math.atan2(q_.y, q_.x); r_ = .15 + .85 * .98 * min(1, (t_ - .46) / 1.84); b_.uv[i] = (.5 + .5 * r_ * math.cos(p_), .5 + .5 * r_ * math.sin(p_))
lathe([(R * math.sin(.46), R * math.cos(.46)), (R * 1.012 * math.sin(.455), R * 1.012 * math.cos(.455)), (R * 1.012 * math.sin(.40), R * 1.012 * math.cos(.40))], 'EyePupil', 0, 0, 0, rot=FZ, s=36)
q = 48; ri, rp = R * 1.012 * math.sin(.40), R * math.sin(.21); zi, zp = R * 1.012 * math.cos(.40), R * .985                    # iris: a shallow dish of fibres
import random; rnd = random.Random(7); vs, ns, f1, f2 = [], [], [], []
jag = [rnd.uniform(.35, .75) for _ in range(q)]
for k in range(q):
    a, b, m_ = 2 * math.pi * k / q, 2 * math.pi * (k + 1) / q, 2 * math.pi * (k + .5) / q; P3 = lambda r_, z_, t: (r_ * math.cos(t), r_ * math.sin(t), z_)
    j = jag[k]; rm, zm = rp + (ri - rp) * j, zp + (zi - zp) * j; tilt = (math.cos(a) * .5 + rnd.uniform(-.3, .3), math.sin(a) * .5 + rnd.uniform(-.3, .3), 1)
    A, B, C, D, E_ = P3(rp, zp, a), P3(rp, zp, b), P3(ri, zi, b), P3(ri, zi, a), P3(rm, zm, m_)
    emit([A, B, E_], [tilt] * 3, [[0, 1, 2]], 'EyeIrisInner'); emit([B, C, D, A, E_], [tilt] * 5, [[0, 1, 4], [1, 2, 4], [2, 3, 4]], 'EyeIrisRed')
lathe([(rp, zp), (rp * .96, zp + .02), (rp * .6, zp + .05), (0, zp + .06)], 'EyePupil', 0, 0, 0, rot=FZ, s=30, crease=.3)
def lid(name, sg):
    obj(name, (0, 0, 0)); r0, r1 = .56 * K, .545 * K; sm = 32; T_ = 9     # half-sphere shell, edge along the eye's middle, hinged on x
    M3 = Matrix.Identity(3) if sg > 0 else Matrix.Rotation(math.pi, 3, 'Z')
    P1 = [(r0 * math.cos(math.radians(90 * k / T_)), r0 * math.sin(math.radians(90 * k / T_))) for k in range(T_)] + [(0, r0)]
    e = .012; P1[0] = (r0, e); lathe(P1, LID, 0, 0, 0, s=sm, rot=M3); P2 = [(0, r1)] + [(r1 * math.cos(math.radians(90 * k / T_)), r1 * math.sin(math.radians(90 * k / T_))) for k in range(T_ - 1, 0, -1)] + [(r1, e)]
    vs = len(OBJ[name].v); lathe(P2, LID, 0, 0, 0, s=sm, rot=M3)
    b = OBJ[name]                                      # the inside faces look at the ball
    for i in range(vs, len(b.n)): b.n[i] = -b.n[i]
    cnt = 0
    for i, f in enumerate(b.f):
        if min(f) >= vs: b.f[i] = f[::-1]
    lathe([(r1, e), (r1, e), (r0, e)][1:], LID, 0, 0, 0, s=sm, rot=M3) if False else None
    lathe([(r1 - .004, e), (r0 + .022, e), (r0 + .022, e + .07), (r0 - .003, e + .075)], DK, 0, 0, 0, s=sm, rot=M3)                      # heavy rim
    for k in range(-2, 3) if HI else (-1, 0, 1):       # raised seams running back over the lid
        a = math.radians(90 + k * 32); pts = [M3 @ V((r0 * 1.004 * math.cos(math.radians(t)) * math.cos(a), r0 * 1.004 * math.sin(math.radians(t)), r0 * 1.004 * math.cos(math.radians(t)) * math.sin(a))) for t in range(4, 88, 12)]
        tube(pts, .014, LID, 5, .2)
lid('WatcherEye_LidUpper', 1); lid('WatcherEye_LidLower', -1)

# ---------- the big stencilled words on the dock wall (origin: middle of the line at the letters' foot, on the wall's face, +z into the hall) ----------
def words(name, text, cap, width, seed):
    import bmesh, subprocess
    piece(name, 'wall-lettering')
    try: f = subprocess.run(['fc-match', '-f', '%{file}', 'Inter:black'], capture_output=True, text=True).stdout; font = bpy.data.fonts.load(f)
    except Exception: font = None
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = text; cu.align_x = 'CENTER'; cu.size = 1; cu.fill_mode = 'FRONT'; cu.resolution_u = 6 if HI else 3; cu.space_character = 1.02
    if font: cu.font = font
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    k = cap / max(v.co.y for v in me.vertices); sx = width / (max(v.co.x for v in me.vertices) - min(v.co.x for v in me.vertices))      # the game's letter height and line length
    for v in me.vertices: v.co = (v.co.x * sx, v.co.y * k, v.co.z)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); isl, seen = [], set()
    for v in list(bm.verts):                               # letters = connected islands
        if v in seen: continue
        st_, ck = [v], []; seen.add(v)
        while st_:
            q = st_.pop(); ck.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w not in seen: seen.add(w); st_.append(w)
        isl.append(ck)
    big = []
    for ck in isl:                                         # stencil bridges: a thin gap through the top and foot of every letter
        xs, ys = [v.co.x for v in ck], [v.co.y for v in ck]; a, b, lo, hi = min(xs), max(xs), min(ys), max(ys)
        if b - a < .1 * cap: continue
        big.append((a, b, lo, hi)); xm, g_, ya, yb = (a + b) / 2, .0225, lo + .3 * (hi - lo), hi - .3 * (hi - lo); vs_ = set(ck)
        for co, no in (((xm - g_, 0, 0), (1, 0, 0)), ((xm + g_, 0, 0), (1, 0, 0)), ((0, ya, 0), (0, 1, 0)), ((0, yb, 0), (0, 1, 0))):
            fs_ = {f for v in vs_ for f in v.link_faces}; r = bmesh.ops.bisect_plane(bm, geom=list(vs_) + list({e for f in fs_ for e in f.edges}) + list(fs_), plane_co=co, plane_no=no, dist=1e-6); vs_ |= {q for q in r['geom'] if isinstance(q, bmesh.types.BMVert)}
        kill = [f for f in {f for v in vs_ for f in v.link_faces} if abs(f.calc_center_median().x - xm) < g_ and not ya < f.calc_center_median().y < yb]; bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.triangulate(bm, faces=bm.faces); z = .004
    for f in bm.faces:
        if f.calc_area() > 1e-7: emit([(v.co.x, v.co.y, z) for v in f.verts], [(0, 0, 1)] * 3, [[0, 1, 2]], 'WallPaintRed')
    bm.free(); import random; rn = random.Random(seed)
    for a, b, lo, hi in big:                               # paint runs from the foot of some letters
        if rn.random() < .7 and lo < .1:
            x, ln, w = a + (.2 if rn.random() < .5 else .8) * (b - a), rn.uniform(.15, .75) * cap, rn.uniform(.012, .022)
            emit([(x - w, .02, z), (x + w, .02, z), (x + w * .7, -ln, z), (x - w * .7, -ln, z)], [(0, 0, 1)] * 4, [[0, 1, 2, 3]], 'WallPaintRed')
            emit([(x + w * 1.5 * math.cos(math.radians(d)), -ln + w * 1.9 * math.sin(math.radians(d)), z + .0004) for d in range(0, 360, 45)], [(0, 0, 1)] * 8, [list(range(8))], 'WallPaintRed')
words('WallText_TheEyeIs', 'The Eye Is', 1.4, 9.6, 3); words('WallText_AlwaysWatching', 'Always Watching', 1.4, 15.9, 5)

# ---------- to Blender (z up: x, -z, y) ----------
sc = None; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
B = lambda p: (p[0], -p[2], p[1])
# name: base colour, metallic, roughness[, alpha][, emissive]
SPEC = {CON: ('concrete-wall.jpg', 0, .93), FLR: ('concrete-floor.jpg', 0, .52), 'FoundationConcrete': ('#7d807e', 0, .95), YEL: ('#f2c200', .15, .42), SAF: ('#ffc21a', .1, .45), DK: ('#1a1c1f', .4, .6),
    'RoofDeckDark': ('#101317', .3, .75), 'RoofMembrane': ('#4a4d50', 0, .95), FRM_: ('#1b2025', .5, .4), GAL: ('#a9afb4', .7, .42), CW: ('#4a4f53', .4, .55), GR: ('#5d6266', .5, .5), 'LampHousing': ('#3a3f45', .6, .4),
    LAMP: ('#fff0cc', 0, 1, 1, 1), 'FanBlade': ('#d9dde0', .5, .4), 'WindowGlass': ('#d8ecff', .2, .05, .12), RUB: ('#15181b', 0, .75), 'LabelYellow': ('#e2a403', 0, .5), 'BlackPaint': ('#17191c', .1, .5), 'RedHandle': ('#c0281e', .1, .45),
    AL: ('#2d3136', .7, .35), CN: ('#a3a5a1', 0, .95), GL: ('#9fc4dc', .3, .05, .28), 'DoorPaintGrey': ('#5d666e', .4, .45), E1: ('#1aa64a', 0, 1, 1, 1), LID: ('#33383f', .6, .35), WH_: ('eye-white.jpg', 0, .13), 'EyeIrisRed': ('#b8321f', 0, .3, 1, .08), 'EyeIrisInner': ('#c8501e', 0, .3, 1, .1),
    'WallPaintRed': ('#5c0f0b', 0, .9), 'EyePupil': ('#050505', 0, .12), 'EyeLampRed': ('#2a0805', 0, .25), ST: ('brushed-steel.png', .86, .3), SD: ('brushed-steel.png', .82, .38)}
TILES = {CON: 2.4, FLR: 4.0, ST: 1.25, SD: 1.25}
def image(f):
    im = bpy.data.images.get(f)
    if not im:
        im = bpy.data.images.load(os.path.join(OUT, 'textures', f)); im.name = f
        if 'steel' in f and not HI: im.scale(256, 256)
        if 'eye' in f and not HI: im.scale(1024, 1024)
        im.pack()
    return im
MATS = {}
def material(n):
    if n in MATS: return MATS[n]
    s = SPEC[n]; m = bpy.data.materials.new(n); m.use_nodes = True; m.use_backface_culling = True; nt = m.node_tree; I = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED').inputs
    I['Metallic'].default_value, I['Roughness'].default_value = s[1], s[2]
    if s[0][0] == '#': c = (*col(s[0]), 1); I['Base Color'].default_value = c
    else:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = image(s[0])
        if HI: um = nt.nodes.new('ShaderNodeUVMap'); um.uv_map = 'Tiling'; nt.links.new(um.outputs[0], t.inputs[0])
        if n == SD:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*col('#9aa1a8'), 1); nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], I['Base Color'])
        else: nt.links.new(t.outputs[0], I['Base Color'])
    if len(s) > 3 and s[3] < 1: I['Alpha'].default_value = s[3]; m.surface_render_method = 'BLENDED'
    if len(s) > 4:
        I['Emission Color'].default_value = c; I['Emission Strength'].default_value = s[4]
        if s[4] == 1: I['Base Color'].default_value = (0, 0, 0, 1)
    MATS[n] = m; return m
MESH = {}
for b in list(OBJ.values()):
    if not b.f: continue
    me = bpy.data.meshes.new(b.name); me.from_pydata([B(p - b.org) for p in b.v], [], b.f); slots = sorted(set(b.m))
    for s in slots: me.materials.append(material(s))
    me.polygons.foreach_set('material_index', [slots.index(n) for n in b.m]); me.polygons.foreach_set('use_smooth', [True] * len(b.f))
    if HI: me.uv_layers.new(name='UVMap')
    uv = me.uv_layers.new(name='Tiling' if HI else 'UVMap')
    for p, mt in zip(me.polygons, b.m):
        k = TILE / TILES.get(mt, 1.25)
        for li in p.loop_indices: q = b.uv[me.loops[li].vertex_index]; uv.data[li].uv = (q[0] * k, q[1] * k)
    me.normals_split_custom_set_from_vertices([B(n) for n in b.n]); me.update(); MESH[b.name] = me
coll = bpy.data.collections.new('Kit'); sc.collection.children.link(coll); hall = bpy.data.collections.new('Hall_Assembled'); sc.collection.children.link(hall)
def new(name, data, parent, loc, c): o = bpy.data.objects.new(name, data); o.location = loc; o.parent = parent; c.objects.link(o); return o
STATS, KIT = {}, {}
from mathutils import Quaternion
def build(n, c, nm=None):
    """All parts of a piece; the main part (or an empty) is the root."""
    ps = ORDER[n]['parts']; root = new(nm or n, MESH.get(n), None, (0, 0, 0), c)
    for p in ps:
        if p != n: new(p if nm is None else p + nm[len(n):], MESH[p], root, B(OBJ[p].org), c)
    return root
shelf = {}
for n, o in ORDER.items():                             # the kit on a shelf: the node positions are only for looking at it
    r = build(n, coll); KIT[n] = r; pts = [V(B(q)) for p in o['parts'] for q in OBJ[p].v]; lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
    tris = 0; mats = set()
    for p in o['parts']:
        if p in MESH: MESH[p].calc_loop_triangles(); tris += len(MESH[p].loop_triangles); mats |= {m.name for m in MESH[p].materials}
    bad = [p for p in o['parts'] if p in MESH and any(f.area < 1e-9 for f in MESH[p].polygons)]
    if bad: print('zero-area faces in', bad)
    STATS[n] = dict(file=o['file'], tris=tris, materials=sorted(mats), min=[r3(lo[0]), r3(lo[2]), r3(-hi[1])], max=[r3(hi[0]), r3(hi[2]), r3(-lo[1])], parts=o['parts'])
    x = shelf.get(o['file'], 0)
    if len([1 for q in ORDER.values() if q['file'] == o['file']]) > 1: r.location.x = x - lo[0]; shelf[o['file']] = x + hi[0] - lo[0] + .6
def place(e, k):
    n = e['piece']; r = build(n, hall, f'{n}.{k:04d}'); r.location = B(e['pos']); q = e['quat']; r.rotation_mode = 'QUATERNION'; r.rotation_quaternion = Quaternion((q[3], q[0], -q[2], q[1])); s = e['scale']; r.scale = (s[0], s[2], s[1])
    if 'headQuat' in e:
        h = e['headQuat']; H_ = Quaternion((h[3], h[0], -h[2], h[1]))
        for c in r.children:
            if 'Lamp' not in c.name: c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = H_
for k, e in enumerate(L): place(e, k)
tot = sum(STATS[e['piece']]['tris'] for e in L); print('PIECES', len(ORDER), 'placed', len(L), 'triangles kit', sum(s['tris'] for s in STATS.values()), 'hall', tot)
for n, s in STATS.items(): print(f"{n:32} {s['file']:15} {s['tris']:6} {len(s['materials'])} {s['min']} {s['max']}")
json.dump(STATS, open(os.path.join(HERE, 'built-sizes-hi.json' if HI else 'built-sizes.json'), 'w'))
if HI:
    for n, me in MESH.items():                         # first UV set: unwrapped, nothing overlapping; second: real-size tiling for the pictures
        o = bpy.data.objects.new('t', me); sc.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; me.uv_layers.active_index = 0; me.uv_layers[0].active_render = True
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT'); bpy.data.objects.remove(o)
    sc.unit_settings.system = 'METRIC'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'building-source.blend'), compress=True)
else:
    def export(f, objs):
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f + '.glb'), export_format='GLB', use_selection=True, export_yup=True, export_image_format='JPEG', export_jpeg_quality=88 if f == 'watcher-eye' else 80)
    for f in dict.fromkeys(o['file'] for o in ORDER.values()): export(f, [q for n, o in ORDER.items() if o['file'] == f for q in (KIT[n], *KIT[n].children)])
    export('hall-assembled', list(hall.objects))
