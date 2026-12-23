# ---- the inside: door frame, front doors with their own thickness, lining, seats, dash. Runs inside suv.py (same names).
kit.LINES = []; kit.KM = 2.; LV = {}
FL = lambda L: LV[L][0]
def lvl(L):
    """the body surface moved L metres inward, on the sides"""
    if L not in LV:
        g = lambda P: f(P) + L; P, T, lk = BASE; N = normals(f, P); P = project(g, P - N * L * np.where(P[:, :1] < 1e-6, 1, 1), 4, P[:, 0] < 1e-9); LV[L] = (g, (P, T, np.zeros(len(P), bool)))
    return LV[L]
def inl(grp, mat, L, clips, flip=False, both=True, **k):
    g, b = lvl(L); kit.FLIP = flip; P, T, N = panel(g, b, clips, gap=0, r=k.pop('r', .0012), depth=k.pop('depth', .003), **k); kit.FLIP = False
    put(grp, mat, P, T, N, mir=both)
def ribbon(pts, off, L0, L1, grp, mat, outward, both=True, rad=.03, tube_=None):
    """a band following an outline in side view (moved out by off), from depth L0 to depth L1"""
    q = roundpoly(pts, rad, 3); ar = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum(); q = q if ar > 0 else q[::-1]; e = unit(np.roll(q, -1, 0) - q); nn = np.stack([e[:, 1], -e[:, 0]], 1); m = unit(nn + np.roll(nn, 1, 0)); q = q + m * (off / np.maximum((m * nn).sum(1), .5))[:, None]
    L_ = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1); d = [q[i] + (q[(i+1) % len(q)] - q[i]) * t for i in range(len(q)) for t in np.linspace(0, 1, int(L_[i] / .03) + 1, endpoint=False)]; q = np.array(d); D = np.stack([0 * q[:, 0], q[:, 1], q[:, 0]], 1)
    def at(L):
        if L == 'skin': L = -.006 * step(.445, .425, q[:, 1]) if False else np.where(q[:, 1] < .437, -.0065, .0005)      # out to the skin, cladding included
        p = np.stack([np.full(len(q), 1.2), q[:, 1], q[:, 0]], 1); g = lambda P: f(P) + L
        for _ in range(90): p[:, 0] -= np.maximum(g(p) * .8, -.01)
        return p
    A = at(L0)
    if tube_: return put(grp, mat, *tube(A, tube_, tube_, up=normals(f, A), n=8, closed=True), mir=both)
    i = dp(np.concatenate([A, A[:1]]), PT[Q]); i = i[i < len(A)]; A = A[i]; Bq = at(L1)[i]; q2 = q[i]; e = unit(np.roll(q2, -1, 0) - np.roll(q2, 1, 0)); O = np.stack([0 * e[:, 0], -e[:, 0], e[:, 1]], 1) * (1 if outward else -1); V = np.concatenate([A, Bq]); T = quads(2, len(i), False, True); g = fnorm(V, T); N = np.tile(O, (2, 1)); T = T if (g * N).sum() > 0 else T[:, ::-1]; put(grp, mat, V, T, N, mir=both)
DJP = [(.926, .292, .03), (.930, .46, .1), (.985, .72, .2), (1.005, .98, .1), (.985, 1.105, .03), (.845, 1.132, .05), (.105, 1.604, .12), (-.080, 1.624, .02), (-.092, 1.15, .3), (-.070, .60, .5), (-.070, .292, .03)]
DJ = poly(DJP, Z, Y); ins = lambda d: (lambda P: DJ(P) + d)
WINP = [(.800, 1.122, .02), (.10, 1.572, .10), (-.050, 1.582, .012), (-.050, 1.154, .012)]; WIN = poly(WINP, Z, Y)
only = [('DoorL', True)]
if Q < 2:
    BOTH = Q == 0          # the game version only details the door that opens; the source has both
    # frame in the body: painted step, rubber seal, black lip
    ribbon(DJP, .0035, .002, .055, 'body', 'Paint', False, BOTH); inl('body', 'Paint', .055, [ins(-.006), lambda P: -DJ(P) - .036], both=BOTH)
    ribbon(DJP, -.036, .053, .100, 'body', 'Black', False, BOTH); ribbon(DJP, -.030, .052, 0, 'body', 'Black', False, BOTH, tube_=.006)
    # the door: edge, inner frame, card
    ribbon(DJP, -.0035, 'skin', .044, 'DoorL', 'Paint', True, BOTH); inl('DoorL', 'Paint', .044, [ins(.005), neg(WIN), lambda P: Y(P) - 1.108, lambda P: -np.maximum(DJ(P) + .046, Y(P) - 1.09)], True, BOTH)
    inl('DoorL', 'Cladding', .044, [ins(.005), neg(WIN), lambda P: 1.104 - Y(P)], True, BOTH); ribbon(WINP, .0, .006, .044, 'DoorL', 'Black', False, BOTH)
    CG = lambda P: f(P) + .070 + .020 * np.exp(-((Y(P) - .80) / .055)**4) - .022 * np.exp(-(((Y(P) - .46) / .10)**4 + ((Z(P) - .42) / .34)**4)) + .010 * step(.93, 1.0, Y(P))
    LV[1.] = (CG, None); p0, t0_, _ = BASE; k = (p0[t0_].mean(1)[:, 0] > .6) & (np.abs(p0[t0_].mean(1)[:, 2] - .45) < .7); p1, t1 = compact(p0, t0_[k]); p1 = project(CG, p1 - normals(f, p1) * .07, 5); LV[1.] = (CG, (p1, t1, np.zeros(len(p1), bool)))
    CARD = [ins(.046), lambda P: Y(P) - 1.088]
    inl('DoorL', 'CabinDark', 1., CARD + [lambda P: np.minimum(.88 - Y(P), Y(P) - .99) * -1 if False else np.maximum(Y(P) - .865, -9)], True, True, r=.003, depth=.022); inl('DoorL', 'SeatInsert', 1., CARD + [lambda P: .865 - Y(P), lambda P: Y(P) - .985], True, True, r=.003, depth=.022); inl('DoorL', 'CabinDark', 1., CARD + [lambda P: .985 - Y(P)], True, True, r=.003, depth=.022)
    cx = lambda y, z: (lambda p: p[0][0, 0])(cast([1.2, y, z], (-1, 0, 0))) - .07
    x0 = cx(.80, .34); put('DoorL', 'Cladding', *rbox([x0 - .040, .808, .30], (.070, .045, .40), .014)); put('DoorL', 'GlossBlack', *rbox([x0 - .040, .832, .44], (.045, .006, .13), .003))
    for z in (.41, .47): put('DoorL', 'SatinDark', *rbox([x0 - .040, .837, z], (.020, .007, .026), .003))
    x1 = cx(.93, .62); put('DoorL', 'Chrome', *rbox([x1 - .008, .930, .62], (.012, .022, .105), .005)); put('DoorL', 'Black', *rbox([x1 - .002, .930, .62], (.010, .046, .135), .004))
    P2, T2 = lathe([(-.012, .078), (-.016, .070), (-.012, .066), (-.014, .0001)], 32); put('DoorL', 'Black', P2 + [cx(.50, .70) + .015, .52, .72], T2[:, ::-1])
    for y in (.52, 1.0): put('body', 'Steel', *rbox([.826, y, .975], (.026, .070, .045), .006), mir=BOTH)
else: kit.KM = 6.; inl('body', 'Black', .03, [neg(DLO), neg(WS), neg(RW), lambda P: HOLE(P) - .01, neg(OR(LF, LR, GR, IN, FOG, EX))], False)
if Q < 2:
    LIN = [lambda P: -DLO(P) - .010, lambda P: -WS(P) - .022, lambda P: -RW(P) - .018, lambda P: HOLE(P) + .012, neg(OR(LF, LR, GR, IN, FOG, EX)), neg(ins(.030))]
    kit.KM = 14.; inl('body', 'CabinDark', .050, LIN + [lambda P: Y(P) - 1.555], True); inl('body', 'Headliner', .050, LIN + [lambda P: 1.555 - Y(P)], True); kit.KM = 14.; inl('body', 'Black', .046 if Q == 0 else .040, LIN)
    ribbon([(-.105, 1.147, .02), (-.092, 1.606, .02), (-.36, 1.604, .5), (-.95, 1.592, .5), (-1.62, 1.536, .09), (-1.80, 1.36, .10), (-1.74, 1.199, .05), (-1.2, 1.170, .3)], .0, .008, .048, 'body', 'Black', False) if Q == 0 else None
    # hidden black sheets just under the front-door gap and rear doors keep daylight out of the shut lines
if Q == 1:             # the other front door doesn't open: just close it from the inside
    for mt, L, fl in (('CabinDark', .050, True), ('Black', .040, False)):
        g, b = lvl(L); kit.KM = 14.; P, T, N = panel(g, b, [lambda P: DJ(P) + .020, lambda P: -WIN(P) - .012], gap=0, r=.0012, depth=.003); s = np.array([-1, 1, 1])
        put('body', mt, P * s, T if fl else T[:, ::-1], (-N if fl else N) * s, mir=False)
# ---- floor, sills, seats
put('body', 'Carpet', *rbox([0, .335, -.35], (1.56, .05, 2.60), .02), mir=False)
if Q < 2: put('body', 'SatinSilver', *rbox([.800, .3635, .42], (.050, .006, .62), .003))
put('body', 'CabinDark', *rbox([0, .52, .995], (1.50, .40, .03), .01), mir=False)
def half(fn, hi, h, at, mat, grp='body', k=2.4):
    """soft shape that is the same left and right, put down at x = each of at"""
    P, T = mesh(fn, (0, hi[1], hi[2]), (hi[0], hi[3], hi[4]), h, 4); P, T, N = mirror(*soft(fn, P, T, k))
    for x in at: put(grp, mat, P + [x, 0, 0], T, N, mir=False)
bx = lambda c, s, r, ang=0: (lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - c) @ rot('x', ang)))
CZ = S.CAR_SEAT[1] + .13; hs = .018 if Q == 0 else .026
cush = lambda P: smin(bx([0, .600, CZ], (.40, .17, .53), .05, -.12)(P), bx([.215, .640, CZ - .02], (.095, .19, .48), .042, -.12)(P), .03)
back = lambda P: smin(smin(bx([0, .935, CZ - .285], (.38, .62, .11), .045, -.24)(P), bx([.205, .900, CZ - .255], (.10, .50, .16), .045, -.24)(P), .035), bx([0, 1.19, CZ - .345], (.40, .14, .10), .045, -.24)(P), .05)
head = bx([0, 1.345, CZ - .375], (.27, .17, .10), .042, -.14)
sx = S.CAR_SEAT[0]
if Q < 2:
    half(cush, (.29, .46, CZ - .33, .80, CZ + .33), hs, (sx, -sx), 'Seat'); half(back, (.29, .55, CZ - .50, 1.32, CZ - .05), hs, (sx, -sx), 'Seat'); half(head, (.16, 1.22, CZ - .47, 1.47, CZ - .28), hs, (sx, -sx), 'Seat')
    for x in (sx, -sx):
        put('body', 'SeatInsert', *rbox([x, .673, CZ + .02], (.27, .040, .44), .014, rot('x', -.12)), mir=False); put('body', 'SeatInsert', *rbox([x, .925, CZ - .222], (.25, .46, .030), .012, rot('x', -.24)), mir=False)
        put('body', 'Black', *rbox([x, .44, CZ], (.40, .17, .46), .02), mir=False)
        for d in (-.055, .055): put('body', 'Chrome', *tube([(x + d, 1.22, CZ - .365), (x + d, 1.30, CZ - .375)], .007, n=8), mir=False)
RZ = -.72
rcu = bx([0, .60, RZ], (1.22, .19, .52), .06, -.10); rba = lambda P: smin(bx([0, .93, RZ - .29], (1.20, .66, .14), .055, -.24)(P), bx([.62, .9, RZ - .29], (.06, .5, .1), .03, -.24)(P), .02)
if Q < 2:
    half(rcu, (.66, .46, RZ - .32, .76, RZ + .32), .03, (0,), 'Seat'); half(rba, (.68, .55, RZ - .52, 1.32, RZ - .05), .03, (0,), 'Seat')
    for x in (.40, 0, -.40): put('body', 'Seat', *rbox([x, 1.335, RZ - .385], (.25, .15, .09), .035, rot('x', -.14)), mir=False)
else:
    for x in (sx, -sx): put('body', 'Seat', *rbox([x, .60, CZ], (.48, .22, .52), 0), mir=False); put('body', 'Seat', *rbox([x, .95, CZ - .285], (.46, .66, .13), 0, rot('x', -.24)), mir=False)
    put('body', 'Seat', *rbox([0, .75, RZ - .1], (1.2, .5, .7), 0), mir=False)
# ---- dash, screens, console, wheel, pedals
dash = lambda P: smax(smax(smax(P[:, 1] - (1.070 - .05 * P[:, 0]**2 - .035 * step(.93, .78, P[:, 2])), .78 - P[:, 1], .05), .765 - P[:, 2] + .45 * (.95 - P[:, 1]) + .035 * np.exp(-((P[:, 1] - .93) / .03)**2) * -1, .07), np.maximum(P[:, 2] - 1.02, np.abs(P[:, 0]) - .745), .04)
Ps, Ts = mesh(dash, (0, .7, .6), (.8, 1.2, 1.08), .02 if Q == 0 else .035, 3); put('body', 'CabinDark', *soft(dash, Ps, Ts, 1.5 if Q < 2 else 3))
SW = np.array([sx, .965, .640]); Rw = rot('x', .40)
if Q < 2:
    put('body', 'Cladding', *rbox([sx, 1.052, .830], (.36, .075, .15), .03), mir=False); put('body', 'Screen', *rbox([sx, 1.050, .752], (.30, .058, .008), .004, rot('x', .25)), mir=False)
    put('body', 'GlossBlack', *rbox([0, 1.085, .765], (.315, .175, .018), .008, rot('x', .15)), mir=False); put('body', 'Screen', *rbox([0, 1.085, .7555], (.295, .155, .004), .002, rot('x', .15)), mir=False)
    for x in (-.62, .13, -.13, .68): put('body', 'GlossBlack', *rbox([x, .945, .742], (.085, .042, .012), .005), mir=False)
    put('body', 'SatinDark', *rbox([-.40, .915, .746], (.40, .010, .014), .004), mir=False)
    put('body', 'CabinDark', *rbox([0, .56, .20], (.21, .40, 1.05), .04), mir=False); put('body', 'CabinDark', *rbox([0, .80, .76], (.24, .24, .16), .04), mir=False); put('body', 'Seat', *rbox([0, .785, -.10], (.20, .07, .36), .028), mir=False); put('body', 'GlossBlack', *rbox([0, .763, .36], (.13, .008, .34), .004), mir=False)
    put('body', 'Black', *tube([(0, .76, .46), (0, .81, .45), (0, .845, .437)], [.016, .014, .024], n=12), mir=False)
    for z in (.25, .34): P2, T2 = lathe([(.0, .036), (.006, .038), (.006, .033), (-.0, .032)], 24); put('body', 'SatinDark', np.stack([P2[:, 1], P2[:, 0], P2[:, 2]], 1) + [.0, .768, z], T2[:, ::-1], mir=False)
    for x, w, z in ((sx - .02, .085, .925), (sx - .135, .050, .945)): put('body', 'Steel', *rbox([x, .485, z], (w, .075 if w > .06 else .13, .016), .006, rot('x', .55)), mir=False); put('body', 'Black', *tube([(x, .49, z + .01), (x, .60, .985)], .009, n=8), mir=False)
    put('body', 'Black', *tube([SW + Rw @ [0, 0, .04], SW + Rw @ [0, 0, .20]], .036, n=16), mir=False)
    for s in (-1, 1): put('body', 'Black', *tube([SW + Rw @ [s * .03, .01, .06], SW + Rw @ [s * .17, .03, .055]], .008, .012, n=8), mir=False)
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False); g = np.stack([.182 * np.cos(a), .176 * np.sin(a), 0 * a], 1) @ Rw.T + SW; put('SteeringWheel', 'Black', *tube(g, .0145, .0135, up=np.tile(Rw @ [0, 0, 1.], (48, 1)), n=12, closed=True), mir=False)
    put('SteeringWheel', 'Black', *rbox(SW + Rw @ [0, -.008, .012], (.125, .105, .045), .022, Rw), mir=False)
    for s, e in ((1, (.172, .006)), (-1, (-.172, .006)), (0, (0, -.168))): put('SteeringWheel', 'SatinDark' if s == 0 else 'Black', *tube([SW + Rw @ [e[0] * .3, e[1] * .3 - .008, .016], SW + Rw @ [e[0], e[1], .004]], .016 if s else .013, .008, up=Rw @ [0, 0, 1.], n=10, sq=3), mir=False)
    q, n = ws(np.array([0.]), np.array([1.545])); put('body', 'Black', *rbox(q[0] + [0, -.045, -.075], (.235, .066, .026), .012, rot('x', .12)), mir=False); put('body', 'MirrorGlass', *rbox(q[0] + [0, -.045, -.0895], (.215, .052, .003), .0015, rot('x', .12)), mir=False); put('body', 'Black', *tube([q[0] + [0, -.005, -.012], q[0] + [0, -.04, -.065]], .009, n=8), mir=False)
    for s in (1, -1): put('body', 'CabinDark', *rbox([s * .35, 1.578, .165], (.38, .012, .16), .006, rot('x', .30)), mir=False)
