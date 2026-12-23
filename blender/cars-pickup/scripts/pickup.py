import sys, time; sys.path.insert(0, '.')
from kit import *; import pickup_shape as S, pwheel as WH
H = float(next((a[2:] for a in sys.argv if a.startswith('h=')), .02)); t0 = time.time()
from simplify import simplify
def panel(f, base, clips, gap=.0042, r=.0028, depth=.016, off=0., inner=False):
    P, T, lock = base; w = gap / 2 + r
    for g in clips:
        P, T, lock = cut(f, P, T, (lambda Q, g=g: g(Q) + w), 'neg', lock=lock)
        if not len(T): raise SystemExit('empty panel')
        P, T, lock = compact(P, T, lock)
    P, T = simplify(f, P, T, TOL, lines=(lambda P: np.where(np.abs(P[:, 0]) > .5, P[:, 1] - S.YS(P[:, 2]), 1.),), rounds=14, maxlen=.18)
    return edge(P, T, normals(f, P), r, depth, off)
TOL = .0007
PARTS = []            # (group, material, P, T, N)
def put(grp, mat, P, T, N=None, mir=True):
    if N is None: N = fnorm(P, T)
    if mir: P, T, N = mirror(P, T, N)
    PARTS.append((grp, mat, P, T, N))
mid = lambda grp, mat, *a: put(grp, mat, *a, mir=False)
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
uF = lambda P: X(P) + .9 * (2.375 - Z(P)); uR = lambda P: X(P) + .9 * (Z(P) + 2.60)
neg = lambda g: (lambda P: -g(P)); AND = lambda *g: (lambda P: np.max([q(P) for q in g], 0)); OR = lambda *g: (lambda P: np.min([q(P) for q in g], 0))
def poly(pts, u, v, r=.03, mask=None):
    Q = roundpoly(pts, r); return (lambda P: sdpoly(Q, u(P), v(P))) if mask is None else (lambda P: np.maximum(sdpoly(Q, u(P), v(P)), mask(P)))
FRONT = lambda P: 1.95 - Z(P)
def cbox(c, s, r):
    """box with a single bevel, for the many ribs"""
    s = np.array(s, float) / 2; r = min(r, *(s * .98)); P, T, N = [], [], []
    for i in range(3):
        for sg in (-1, 1):
            u, v = (i + 1) % 3, (i + 2) % 3; q = np.zeros((4, 3)); q[:, i] = sg * s[i]; q[:, u] = np.array([-1, 1, 1, -1]) * (s[u] - r); q[:, v] = np.array([-1, -1, 1, 1]) * (s[v] - r); P.append(q)
    P = np.concatenate(P); F = [np.arange(4) + 4 * k for k in range(6)]; key = {}
    for k in range(24): key.setdefault(tuple(np.sign(P[k]).astype(int)), []).append(k)
    T = [t for k, q in enumerate(F) for t in ([(q[0], q[1], q[2]), (q[0], q[2], q[3])])]
    import itertools
    for i in range(3):
        u, v = (i + 1) % 3, (i + 2) % 3
        for a, b in itertools.product((-1, 1), repeat=2):
            e = []
            for sg in (-1, 1): g = [0, 0, 0]; g[i], g[u], g[v] = sg, a, b; ks = key[tuple(g)]; e.append([next(k for k in ks if abs(abs(P[k][j]) - s[j]) < 1e-9 and abs(abs(P[k][i]) - s[i]) > 1e-9) for j in (u, v)])
            T += [(e[0][0], e[1][0], e[1][1]), (e[0][0], e[1][1], e[0][1])]
    T += [tuple(k) for k in key.values()]; T = np.array(T); c3 = P[T].mean(1); fl = (np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]) * c3).sum(1) < 0; T[fl] = T[fl][:, ::-1]
    N = np.zeros_like(P); N[np.arange(24), np.repeat([0, 0, 1, 1, 2, 2], 4)] = np.tile(np.repeat([-1, 1], 4), 3); return P + c, T, N
box = lambda grp, mat, c, s, r=.01, R=None, m=True: put(grp, mat, *(cbox(c, s, r) if mat == 'BedLiner' and min(s) < .06 else rbox(c, s, r, R)), mir=m)
# ---------------------------------------------------------------- the cab and nose
f = S.cab
DLO = poly([(.735, 1.232, .02), (.300, 1.700, .10), (.10, 1.742, .4), (-.50, 1.746, .4), (-.800, 1.728, .07), (-.842, 1.232, .04), (-.4, 1.232, 0), (0, 1.232, 0)], Z, Y)
DLOX = lambda P: DLO(P) - .016
DF = poly([(.800, .30, 0), (.805, .52, .1), (.862, .72, .2), (.880, 1.0, .1), (.872, 1.200, .04), (.790, 1.232, .05), (.335, 1.722, .10), (.10, 1.775, .3), (-.062, 1.780, .02), (-.070, 1.2, 0), (-.070, .30, 0)], Z, Y)
DR = poly([(-.0745, .30, 0), (-.0745, 1.2, 0), (-.0665, 1.780, .02), (-.50, 1.782, .3), (-.850, 1.764, .06), (-.895, 1.30, .3), (-.905, 1.05, .1), (-.905, .30, 0)], Z, Y)
arch = lambda P: S.rho(Z(P), Y(P)); HOLE = lambda P: np.where(X(P) > .45, S.RA - arch(P), -1.)
LIP = lambda P: np.where(X(P) > .45, arch(P) - S.RA - .036, 1.)                    # black arch trim
SILL = lambda P: Y(P) - (.500 + 0 * Z(P))
he = lambda z: .690 - .030 * (z - 1.0) / 1.3
HOODR = lambda P: X(P) - he(Z(P)); HOODF = lambda P: 1.098 - Y(P); COWLL = lambda P: (1.118 - .13 * X(P)**2) - Z(P); HOOD = AND(HOODR, HOODF, COWLL)
WS = poly([(-.5, 1.268, 0), (.690, 1.258, .05), (.728, 1.280, .05), (.628, 1.735, .07), (-.5, 1.765, 0)], X, Y, mask=lambda P: .1 - Z(P)); WSX = lambda P: WS(P) - .012
COWL = AND(lambda P: X(P) - .775, neg(COWLL), lambda P: Y(P) - 1.262, lambda P: .70 - Z(P), neg(DF))
RW = poly([(-.5, 1.318, 0), (.585, 1.318, .05), (.560, 1.690, .06), (-.5, 1.702, 0)], X, Y, mask=lambda P: Z(P) + .80); RWX = lambda P: RW(P) - .012
LF = poly([(.640, .790, .015), (.640, 1.066, .015), (1.055, 1.078, .03), (1.120, 1.010, .03), (1.075, .850, .03), (.985, .790, .03)], uF, Y, mask=FRONT)
GR = poly([(-.5, .735, 0), (.545, .735, .04), (.600, .790, .03), (.600, 1.040, .03), (.572, 1.066, .02), (-.5, 1.066, 0)], X, Y, mask=FRONT)
BUMP = AND(lambda P: Y(P) - .690, lambda P: 1.955 - Z(P))
FEND = AND(lambda P: sdpoly(FQ, Z(P), Y(P)))
FQ = roundpoly([(2.6, .1, 0), (2.6, 1.4, 0), (1.09, 1.4, 0), (1.09, 1.175, .01), (.835, 1.175, .01), (.835, .1, 0)])
P, T = mesh(f, *S.BOXA, H); lock = np.zeros(len(P), bool); P, T, lock = cut(f, P, T, lambda P: np.where(X(P) > .5, Y(P) - S.YS(Z(P)), 1.), lock=lock); BASE = (P, T, lock)
pan = lambda clips, **k: panel(f, BASE, clips, **k)
def one(grp, mat, clips, m=True, **k): put(grp, mat, *pan(clips, **k), mir=m)
one('Cab', 'Paint', [HOODR, HOODF, COWLL])
NF = lambda P: 2.13 - Z(P)
one('Cab', 'Paint', [FEND, neg(DF), neg(HOOD), neg(COWL), neg(HOLE and LIP), HOLE, neg(LF), neg(GR), neg(SILL), neg(BUMP), neg(WSX)])
for g, D in (('DoorL', DF), ('DoorRL', DR)):
    one(g, 'Paint', [D, neg(DLOX), neg(SILL)]); one(g, 'GlossBlack', [D, DLOX, neg(DLO)], gap=.002, r=.002, off=-.0005, depth=.010)
one('Cab', 'Paint', [neg(DF), neg(DR), neg(FEND), neg(DLOX), neg(WSX), neg(COWL), neg(RWX), neg(SILL), neg(HOOD), neg(LIP)])
one('Cab', 'Cladding', [SILL, neg(BUMP), neg(LIP), lambda P: .415 - Y(P)], off=.006, r=.005)
one('Cab', 'Cladding', [LIP, HOLE, neg(BUMP), lambda P: .40 - Y(P)], off=.012, r=.006, gap=.002, depth=.03)
one('Cab', 'Cladding', [COWL], off=-.005)
zf, zr = (lambda P: -.044 - Z(P)), (lambda P: Z(P) + .098)
for g, D, zz in (('DoorL', DF, zf), ('DoorRL', DR, zr)):
    one(g, 'Glass', [DLO, zz], off=-.005, gap=.001, r=.001); one(g, 'GlossBlack', [D, DLO, neg(zz)], gap=.002, r=.002, off=-.001, depth=.010)
one('Cab', 'Glass', [WS], off=-.004, gap=.001, r=.001); one('Cab', 'GlossBlack', [WSX, neg(WS), neg(COWL)], gap=.001, r=.001, off=-.003)
one('Cab', 'Glass', [RW], off=-.004, gap=.001, r=.001); one('Cab', 'GlossBlack', [RWX, neg(RW)], gap=.001, r=.001, off=-.002)
print('cab', round(time.time() - t0, 1), flush=True)
def cast(p, d, f=f, n=90):
    p = np.atleast_2d(np.array(p, float)); d = unit(np.array(d, float))
    for _ in range(n): p = p + np.maximum(f(p) * .8, -.01)[:, None] * d
    return p, normals(f, p)
def skin(us, ys):
    us = np.atleast_1d(np.asarray(us, float)); ys = np.broadcast_to(ys, us.shape); a = np.linspace(0, np.pi / 2, 90); m, k = len(us), 90
    dd = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); o = np.zeros((m, k, 3)); o[..., 1] = ys[:, None]; o[..., 2] = 1.62; D = np.broadcast_to(dd, (m, k, 3)); p = (o + D * 1.2).reshape(-1, 3); D = -D.reshape(-1, 3)
    for _ in range(40): p = p + np.maximum(f(p) * .8, -.01)[:, None] * D
    v = uF(p).reshape(m, k); p = p.reshape(m, k, 3); q = project(f, np.array([[np.interp(us[i], v[i], p[i, :, j]) for j in range(3)] for i in range(m)]), 2); return q, normals(f, q)
def ray(kind, a, b, f=f):
    a, b = np.broadcast_arrays(np.atleast_1d(np.asarray(a, float)), np.asarray(b, float)); one_ = np.ones(a.shape)
    p, d = {'front': ((a, b, 2.9 * one_), (0, 0, -1)), 'back': ((a, b, -3.0 * one_), (0, 0, 1)), 'side': ((1.25 * one_, b, a), (-1, 0, 0)), 'top': ((a, 2.1 * one_, b), (0, -1, 0))}[kind]; return cast(np.stack(p, 1), d, f)
frontpt = lambda x, y, f=f: ray('front', x, y, f)
def wall(G, d, mat='Black', gap=.004, pn=pan):
    P1, T1, N1 = pn([G], gap=gap, r=.001, depth=d); ff = f if pn is pan else S.bumpF; k = (N1[T1].mean(1) * normals(ff, P1[T1].mean(1))).sum(1) < .3; put('Cab', mat, P1, T1[k][:, ::-1], -N1)
# ---- lamps: tall block, bracket-shaped running light round two stacked square units, amber corner
one('Cab', 'LampGlass', [LF], gap=.003, r=.0015, depth=.008); one('Cab', 'LampBlack', [LF], off=-.055, gap=.004, r=.002); wall(LF, .060, 'LampBlack')
u = np.array([.925, .70, .672, .672, .672, .70, .925]); y = np.array([1.050, 1.046, 1.018, .928, .838, .810, .808]); L = np.linspace(0, 6, 60); uu = np.interp(L, range(7), u); yy = np.interp(L, range(7), y)
q, n = skin(uu, yy); put('Cab', 'LampWhite', *tube(q - n * .016, .0062, .0045, up=n, n=8, sq=3))
t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
def unitlamp(c, d, sx, sy):
    R = np.stack([unit(np.cross([0, 1, 0], d)), [0, 1, 0], d], 1); e = .36
    sq = lambda a: np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t))**e * sx * a, np.sign(np.sin(t)) * np.abs(np.sin(t))**e * sy * a], 1); ci = lambda r: np.stack([np.cos(t) * r, np.sin(t) * r], 1)
    def ring(secs, mat, mk):
        V = np.concatenate([np.column_stack([mk(a), np.full(40, b)]) for a, b in secs]); TT = quads(len(secs), 40, False, True); P2 = V @ R.T + c; nn = fnorm(P2, TT); put('Cab', mat, P2, TT if (nn @ d).mean() > 0 else TT[:, ::-1])
    ring([(1.03, -.012), (1.03, .012), (.97, .014), (.93, .009)], 'SatinSilver', sq); ring([(.93, .009), (.66, -.012), (.40, -.016)], 'Chrome', sq); ring([(.0315, -.016), (.0315, .003), (.029, .004), (.027, -.004)], 'SatinDark', ci)
    ring([(max(.0275 * np.sin(a), 1e-5), -.012 + .019 * np.cos(a)) for a in np.linspace(np.pi / 2, 0, 7)], 'LensGlass', ci); ring([(.0275, -.0135), (.0001, -.0135)], 'LampClear', ci)
for yy in (.983, .876): q, n = skin([.800], [yy]); unitlamp(q[0] - n[0] * .040, unit(np.array([.12, 0, 1.])), .092, .044)
q, n = skin(np.full(14, 1.010), np.linspace(.845, 1.040, 14)); put('Cab', 'LampAmber', *tube(q - n * .020, .026, .008, up=n, n=8, sq=5))
# ---- grille: silver frame, three heavy bars, fine upright ribs behind
one('Cab', 'Black', [GR], off=-.075, gap=.002, r=.002); wall(GR, .080, 'GlossBlack')
def ring_pts(pts, k=80): Q = roundpoly(pts); Q = Q[Q[:, 0] >= -1e-6]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); s = np.linspace(0, L[-1], k); return np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1])
a, b = ring_pts([(0, .748, 0), (.540, .748, .04), (.587, .795, .03), (.587, 1.035, .03), (.566, 1.054, .02), (0, 1.054, 0)]); q, n = frontpt(a, b); put('Cab', 'Chrome', *tube(q + n * .002, .0125, .010, up=n, n=12, sq=3.5, caps=False))
gx = lambda y: .578 - .04 * np.clip((.79 - y) / .045, 0, 1)
for y, hh in ((.8255, .0145), (.901, .0145), (.9765, .0145)):
    xs = np.linspace(-gx(y), gx(y), 29); q, n = frontpt(np.abs(xs), y); q[:, 0] = xs; mid('Cab', 'SatinDark', *tube(q - [0, 0, .010], .012, hh, up=np.tile([0, 1., 0], (29, 1)), n=12, sq=4)); mid('Cab', 'Chrome', *tube(q + [0, 0, .0025], .0022, .0045, up=np.tile([0, 1., 0], (29, 1)), n=8, sq=3))
for x in np.arange(0, .575, .0225):
    y0, y1 = (.750 if x < .53 else .785), 1.050; ys = np.linspace(y0, y1, 5); q, n = frontpt(np.full(5, x), ys); put('Cab', 'GlossBlack', *tube(q - [0, 0, .040], .0032, .016, up=np.tile([0, 0, 1.], (5, 1)), n=6, sq=4), mir=x > 0)
# ---- front bumper: satin steel with fog lamps, middle intake, plate, tow hooks, black air dam
BPf = mesh(S.bumpF, (0, .40, 1.955), (.97, .72, 2.47), H * .8); LB = np.zeros(len(BPf[0]), bool)
INB = poly([(-.5, .462, 0), (.42, .462, .02), (.445, .530, .02), (-.5, .530, 0)], X, Y, mask=lambda P: 2.2 - Z(P)); FOG = poly([(.575, .500, .025), (.575, .630, .025), (.765, .630, .03), (.745, .500, .03)], X, Y, mask=lambda P: 2.1 - Z(P))
bp = lambda clips, **k: panel(S.bumpF, (*BPf, LB), clips, **k)
PADT = AND(lambda P: .668 - Y(P), lambda P: 1.99 - Z(P))
put('Cab', 'SteelBumper', *bp([neg(INB), neg(FOG), lambda P: 1.972 - Z(P)], gap=.001, r=.003, depth=.02))
for G in (INB, FOG): P1, T1, N1 = bp([G], off=-.05, gap=.001, r=.002); put('Cab', 'Black', P1, T1, N1); wall(G, .055, 'Black', pn=bp)
for y in (.480, .497, .514): xs = np.linspace(-.43, .43, 25); q, n = frontpt(np.abs(xs), y, S.bumpF); q[:, 0] = xs; mid('Cab', 'Cladding', *tube(q - [0, 0, .018], .010, .0035, n=8, sq=4))
q, n = frontpt([.668], [.565], S.bumpF); d = unit(np.array([.10, 0, 1.])); R = np.stack([d, np.array([0, 1., 0]), np.cross(d, [0, 1., 0])], 1)
P2, T2 = lathe([(-.03, .062), (.012, .062), (.013, .058), (.010, .050)], 40); put('Cab', 'SatinDark', P2 @ R.T + q[0] - [0, 0, .025], T2); P2, T2 = lathe([(.006, .051), (-.008, .044), (-.030, .018), (-.032, .0001)], 32); put('Cab', 'Chrome', P2 @ R.T + q[0] - [0, 0, .025], T2); P2, T2 = lathe([(.007, .051), (.013, .032), (.015, .0001)], 32); put('Cab', 'LensGlass', P2 @ R.T + q[0] - [0, 0, .025], T2)
xs = np.linspace(-.80, .80, 41); q, n = frontpt(np.abs(xs), .50, S.bumpF); q[:, 0] = xs; q[:, 1] = .398 + .035 * np.abs(xs / .8)**4; q[:, 2] -= .085; mid('Cab', 'Cladding', *tube(q, .018, .050, up=np.tile([0, 1., 0], (41, 1)), n=12, sq=4)); a = np.linspace(-.6, 3.6, 16); hk = np.stack([np.full(16, .505), .425 + .030 * np.sin(a), 2.385 + .034 * np.cos(a)], 1); put('Cab', 'HookRed', *tube(hk, .010, .009, up=(1, 0, 0), n=10, sq=3))
q, n = frontpt([0], [.606], S.bumpF); mid('Cab', 'Cladding', *rbox([0, .606, q[0, 2] + .004], (.335, .172, .016), .007)); mid('Cab', 'PlateF', *rbox([0, .606, q[0, 2] + .013], (.305, .152, .003), .0014))
print('front', round(time.time() - t0, 1), flush=True)
# ---------------------------------------------------------------- the bed
fb = S.bed; HX = .800; zt = lambda P: S.tailz(X(P), Y(P))
P, T = mesh(fb, *S.BOXB, H); lock = np.zeros(len(P), bool); P, T, lock = cut(fb, P, T, lambda P: np.where(X(P) > .5, Y(P) - S.YS(Z(P)), 1.), lock=lock); BB = (P, T, lock)
TOPH = AND(lambda P: X(P) - HX, lambda P: Z(P) + 1.068, lambda P: -2.545 - Z(P)); FW = AND(lambda P: X(P) - HX, lambda P: -1.068 - Z(P)); TG = AND(lambda P: X(P) - .772, lambda P: Z(P) + 2.545)
BUMR = AND(lambda P: Y(P) - .705, lambda P: Z(P) + 2.470)
LR = poly([(.795, .800, .015), (.795, 1.175, .015), (.985, 1.175, .02), (.985, .800, .02)], uR, Y, mask=lambda P: Z(P) + 2.3)
CAP = AND(lambda P: 1.232 - Y(P), neg(TOPH), neg(TG))
bpan = lambda clips, **k: panel(fb, BB, clips, **k)
def b1(grp, mat, clips, m=True, **k): put(grp, mat, *bpan(clips, **k), mir=m)
FUEL = lambda P: np.maximum(np.maximum(np.abs(Z(P) + 1.235) - .085, np.abs(Y(P) - .985) - .075), -9.) if 0 else 0
b1('Bed', 'Paint', [neg(TOPH), neg(FW), neg(TG), neg(LR), neg(LIP), HOLE, neg(BUMR), neg(CAP), lambda P: .45 - Y(P)])
b1('Bed', 'Paint', [FW, lambda P: .45 - Y(P), lambda P: Y(P) - 1.245]); b1('Bed', 'BedLiner', [CAP], off=.006, r=.004, gap=.002)
b1('Bed', 'Cladding', [LIP, HOLE, lambda P: .42 - Y(P)], off=.012, r=.006, gap=.002, depth=.03)
b1('Tailgate', 'Paint', [TG, neg(BUMR), lambda P: Y(P) - 1.246], depth=.03); b1('Tailgate', 'BedLiner', [TG, lambda P: 1.246 - Y(P)], off=.004, r=.004, gap=.002)
# lamps at the corners
b1('Bed', 'LampRed', [LR], gap=.004, r=.003, depth=.012, off=.003); b1('Bed', 'LampRedInner', [LR], off=-.035, gap=.004, r=.002)
P1, T1, N1 = bpan([LR], gap=.003, r=.001, depth=.045); k = (N1[T1].mean(1) * normals(fb, P1[T1].mean(1))).sum(1) < .3; put('Bed', 'LampRedInner', P1, T1[k][:, ::-1], -N1)
def bskin(u, y):       # points round the rear corner by the same measure as uR
    u = np.atleast_1d(np.asarray(u, float)); y = np.broadcast_to(y, u.shape); a = np.linspace(0, 1.45, 80); out = []
    for ui, yi in zip(u, y):
        p, _ = cast(np.stack([1.3 * np.sin(a) , np.full(80, yi), -1.9 - 1.3 * np.cos(a)], 1), 0 * a[:, None] + 0 if 0 else np.stack([-np.sin(a), 0 * a, np.cos(a)], 1), fb, 50); out.append([np.interp(ui, uR(p), p[:, j]) for j in range(3)])
    q = project(fb, np.array(out), 2); return q, normals(fb, q)
u = np.array([.955, .835, .825, .825, .835, .955]); y = np.array([1.150, 1.150, 1.140, 1.020, 1.010, 1.010]); L = np.linspace(0, 5, 40); q, n = bskin(np.interp(L, range(6), u), np.interp(L, range(6), y)); put('Bed', 'LampRedLit', *tube(q - n * .012, .0075, .005, up=n, n=8, sq=3))
q, n = bskin(np.linspace(.835, .945, 10), .865); put('Bed', 'LampReverse', *tube(q - n * .014, .032, .004, up=n, n=8, sq=5)); q, n = bskin(np.linspace(.845, .940, 10), 1.080); put('Bed', 'LampRedLit', *tube(q - n * .018, .022, .004, up=n, n=8, sq=5)); q, n = bskin(np.linspace(.820, .965, 10), .945); put('Bed', 'LampRedInner', *tube(q - n * .008, .010, .006, up=n, n=8, sq=5))
# liner: floor with ribs, side walls, wheel housings, front wall, tailgate inside
FL = .770; zc = (-1.075 - 2.545) / 2; ln = 2.545 - 1.075; topw = S.RAIL(-1.8) - .006
box('Bed', 'BedLiner', [0, FL - .012, zc], (1.60, .024, ln), .006, m=False)
for x in np.arange(.040, .80, .080):
    segs = [(-1.09, -2.535)] if x < .53 else [(-1.09, -1.145), (-2.215, -2.535)]
    for a, b in segs: box('Bed', 'BedLiner', [x, FL + .004, (a + b) / 2], (.042, .014, abs(a - b)), .005)
box('Bed', 'BedLiner', [HX - .008, (FL + topw) / 2, zc], (.020, topw - FL, ln), .005)
for z in np.arange(-1.14, -2.53, -.105): box('Bed', 'BedLiner', [HX - .022, (FL + topw) / 2 - .02, z], (.012, topw - FL - .09, .050), .005)
box('Bed', 'BedLiner', [HX - .024, topw - .040, zc], (.018, .030, ln - .02), .006)
wh = lambda P: smax(smax(.565 - P[:, 0], P[:, 1] - .955, .06), smax(np.abs(P[:, 2] - S.ZR) - .505 + .28 * np.maximum(P[:, 1] - FL, 0), P[:, 0] - .83, .01), .07)
V, TT = implicit(wh, (.55, FL - .04, -2.24), (.80, .97, -1.12), .022, 3); k = V[TT].mean(1); k = (k[:, 0] < .795) & (k[:, 1] > FL - .015); put('Bed', 'BedLiner', V, TT[k], normals(wh, V, .003))
box('Bed', 'BedLiner', [0, (FL + topw) / 2, -1.076], (1.60, topw - FL, .016), .005, m=False)
box('Tailgate', 'BedLiner', [0, (FL + 1.246) / 2, -2.540], (1.53, 1.246 - FL, .018), .006, m=False)
for y in np.arange(.835, 1.21, .085): box('Tailgate', 'BedLiner', [0, y, -2.528], (1.40, .040, .012), .005, m=False)
for z in (-1.60, -2.44):                                                                             # tie-down rings
    a = np.linspace(-.3, np.pi + .3, 12); put('Bed', 'Steel', *tube(np.stack([np.full(12, .752), 1.115 - .026 * np.sin(a), z + .026 * np.cos(a)], 1), .0042, n=8, up=(1, 0, 0))); box('Bed', 'Steel', [HX - .034, 1.122, z], (.008, .036, .070), .003)
# tailgate handle, third lamp, markers
def bk(x, y): return ray('back', x, y, fb)
q, n = bk([0], [1.062]); mid('Tailgate', 'Cladding', *rbox(q[0] - [0, 0, .001], (.250, .082, .016), .007)); mid('Tailgate', 'Black', *rbox(q[0] - [0, .008, .008], (.200, .042, .006), .003)); mid('Tailgate', 'GlossBlack', *rbox(q[0] + [0, .012, -.013], (.196, .026, .012), .005))
q, n = ray('back', [0], [1.772]); mid('Cab', 'LampRed', *rbox(q[0] - [0, 0, .003], (.32, .026, .014), .005)); mid('Cab', 'GlossBlack', *rbox(q[0] + [0, 0, .003], (.36, .038, .014), .006))
for x in (0, .17, .52): q, n = ray('top', [x], [.255]); (put if x else mid)('Cab', 'LampAmberLens', *rbox(q[0] + [0, .010, 0], (.085, .024, .046), .009)); (put if x else mid)('Cab', 'GlossBlack', *rbox(q[0] + [0, .001, 0], (.100, .012, .060), .005))
print('bed', round(time.time() - t0, 1), flush=True)
# ---- toolbox behind the cab: bright tread plate, two lids, paddle latches
tz, ty = -1.300, 1.392
put('ToolBox', 'TreadPlate', *rbox([0, 1.140, tz], (1.520, .400, .400), .010), mir=False)
box('ToolBox', 'TreadPlate', [0, 1.302, tz], (1.720, .072, .420), .008, m=False)
for s in (1, ): box('ToolBox', 'TreadPlate', [.433, 1.357, tz - .004], (.858, .036, .446), .008); box('ToolBox', 'TreadPlate', [.433, 1.338, tz - .222], (.852, .036, .010), .004)
box('ToolBox', 'SatinSilver', [0, 1.374, tz], (.030, .008, .430), .003, m=False)
for x in (.433,):
    box('ToolBox', 'SatinDark', [x, 1.300, tz - .213], (.120, .060, .012), .004); box('ToolBox', 'Chrome', [x, 1.302, tz - .221], (.086, .036, .012), .005)
    P2, T2 = lathe([(0, .009), (.006, .009), (.007, .007), (.007, .0001)], 16); put('ToolBox', 'Steel', np.stack([P2[:, 2], P2[:, 1], -P2[:, 0]], 1) + [x + .034, 1.302, tz - .227], T2)
for x in (.12, .75): box('ToolBox', 'Steel', [x, 1.366, tz + .216], (.075, .020, .016), .006)
i = 0
def loz(c, u, v, n, big=.0165, sm=.0042, hh=.0018):
    a = np.linspace(0, 2 * np.pi, 6, endpoint=False); q = np.stack([np.cos(a) * big, np.sin(a) * sm * (1 + .3 * np.cos(a)**2)], 1); V = np.concatenate([c + q[:, :1] * u + q[:, 1:] * v, c + q[:, :1] * .72 * u + q[:, 1:] * .6 * v + n * hh]); TT = quads(2, 6, False, True); TT = np.concatenate([TT, [(6, 6 + j, 7 + j) for j in range(1, 5)]]); nn = fnorm(V, TT); return V, (TT if (nn[6:] @ n).mean() > 0 else TT[:, ::-1])
LV, LT, nv = [], [], 0
def tread(o, u, v, n, lu, lv, st=.040):
    global nv
    o, u, v, n = [np.array(a, float) for a in (o, u, v, n)]
    for i in range(int(lu / st)):
        for j in range(int(lv / st)):
            s = 1 if (i + j) % 2 else -1; d = (u + s * v) / 2**.5; e = (v - s * u) / 2**.5; V, TT = loz(o + u * ((i + .5) * st + (lu % st) / 2) + v * ((j + .5) * st + (lv % st) / 2), d, e, n); LV.append(V); LT.append(TT + nv); nv += len(V)
tread([.022, 1.375, tz - .22], [1, 0, 0], [0, 0, 1], [0, 1, 0], .82, .432); tread([.015, .955, tz - .2002], [1, 0, 0], [0, 1, 0], [0, 0, -1], .74, .300)
V, TT = np.concatenate(LV), np.concatenate(LT); put('ToolBox', 'TreadPlate', *split(V, TT, 30))
# ---- rear bumper, hitch
BPr = mesh(S.bumpR, (0, .46, -2.80), (.97, .74, -2.44), H * .7); Lr = np.zeros(len(BPr[0]), bool); fr_ = S.bumpR
PLR = poly([(-.5, .515, 0), (.185, .515, .02), (.185, .660, .02), (-.5, .660, 0)], X, Y, mask=lambda P: Z(P) + 2.6)
PAD = AND(lambda P: .686 - Y(P), lambda P: X(P) - .845, lambda P: .30 - X(P), lambda P: -2.725 - Z(P)); PADC = AND(lambda P: .686 - Y(P), lambda P: X(P) - .285, lambda P: -2.725 - Z(P))
rp = lambda clips, **k: panel(fr_, (*BPr, Lr), clips, **k)
def dent(P, T, N):
    """somebody backed into a post: the +x corner is pushed in with a fold across it"""
    c = np.array([.865, .600, -2.725]); d = P - c; w = np.exp(-((d[:, 0] / .125)**2 + (d[:, 1] / .13)**2 + (d[:, 2] / .13)**2)); fold = np.exp(-((d[:, 0] * .8 + d[:, 1] * .6 + .035) / .017)**2) * np.exp(-((d[:, 0] / .16)**2 + (d[:, 1] / .10)**2)) + .7 * np.exp(-((d[:, 0] * .5 - d[:, 1] * .85 + .05) / .015)**2) * np.exp(-((d[:, 0] / .15)**2 + (d[:, 1] / .10)**2))
    Q = P + (w * .112)[:, None] * unit(np.array([-.55, .12, .85])) - (fold * .016 * (P[:, 2] < -2.6))[:, None] * np.array([0., 0, 1]); Q[:, 1] += .016 * w * np.sin(d[:, 0] * 38); M = fnorm(Q, T); k = np.linalg.norm(Q - P, axis=1) > .0006; return Q, T, np.where(k[:, None], M, N)
a = rp([neg(PLR), neg(PAD), neg(PADC), lambda P: Z(P) + 2.500], gap=.001, r=.003, depth=.02); mid('Bed', 'SteelBumper', *dent(*mirror(*a)))
for G in (PAD, PADC): mid('Bed', 'Cladding', *dent(*mirror(*rp([G], gap=.001, r=.002, off=.003))))
P1, T1, N1 = rp([PLR], off=-.030, gap=.001, r=.002); put('Bed', 'Black', P1, T1, N1); P1, T1, N1 = rp([PLR], gap=.002, r=.001, depth=.035); k = (N1[T1].mean(1) * normals(fr_, P1[T1].mean(1))).sum(1) < .3; put('Bed', 'Black', P1, T1[k][:, ::-1], -N1)
mid('Bed', 'PlateR', *rbox([0, .588, -2.7215], (.305, .135, .003), .0014)); box('Bed', 'LampClear', [.166, .588, -2.728], (.014, .030, .012), .004)
mid('Bed', 'FrameBlack', *rbox([0, .455, -2.560], (1.10, .062, .062), .008)); mid('Bed', 'FrameBlack', *rbox([0, .455, -2.640], (.078, .078, .200), .008)); mid('Bed', 'FrameBlack', *rbox([0, .455, -2.735], (.094, .094, .020), .006)); mid('Bed', 'Black', *rbox([0, .455, -2.7455], (.054, .054, .004), .001))
mid('Bed', 'Steel', *rbox([0, .447, -2.790], (.050, .034, .150), .005)); mid('Bed', 'Steel', *rbox([0, .452, -2.860], (.070, .020, .070), .009)); P2, T2 = lathe([(0, .024), (.008, .024), (.010, .014), (.022, .013), (.026, .017)] + [(.046 - .024 * np.cos(a), max(.024 * np.sin(a), 1e-4)) for a in np.linspace(.8, np.pi, 12)], 28); mid('Bed', 'Chrome', np.stack([P2[:, 1], P2[:, 0], P2[:, 2]], 1) + [0, .460, -2.862], T2[:, ::-1])
for x in (.115,): a = np.linspace(-.2, np.pi + .2, 12); put('Bed', 'FrameBlack', *tube(np.stack([x + .022 * np.cos(a), .435 - .030 * np.sin(a), np.full(12, -2.600)], 1), .006, n=8, up=(0, 0, 1)))
print('back', round(time.time() - t0, 1), flush=True)
# ---------------------------------------------------------------- linings, wheel wells, frame
Pi, Ti, li = BASE
for g in (neg(DLO), neg(WS), neg(RW), lambda P: HOLE(P) + .012, neg(OR(LF, GR)), lambda P: .42 - Y(P)): Pi, Ti, li = cut(f, Pi, Ti, lambda P, g=g: g(P) - .010, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
Pi, Ti = simplify(f, Pi, Ti, .005, rounds=40, maxlen=.5); Ni = normals(f, Pi); put('Cab', 'CabinDark', Pi - Ni * .026, Ti, Ni); put('Cab', 'CabinDark', Pi - Ni * .028, Ti[:, ::-1], -Ni)
Pi, Ti, li = BB
for g in (neg(TOPH), neg(FW), neg(TG), neg(LR), lambda P: HOLE(P) + .012, lambda P: .46 - Y(P)): Pi, Ti, li = cut(fb, Pi, Ti, lambda P, g=g: g(P) - .010, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
Pi, Ti = simplify(fb, Pi, Ti, .005, rounds=40, maxlen=.5); Ni = normals(fb, Pi); put('Bed', 'Black', Pi - Ni * .022, Ti, Ni); put('Bed', 'Black', Pi - Ni * .024, Ti[:, ::-1], -Ni)
for g, zc in (('Cab', S.ZF), ('Bed', S.ZR)):
    a = np.linspace(-.12, np.pi + .12, 40); pr = [np.stack([np.full(40, x), S.YW + .458 * np.sin(a), zc + .458 * np.cos(a)], 1) for x in (.50, .60, .75, .895)]
    V = np.concatenate(pr); TT = quads(4, 40); nn = fnorm(V, TT); c = np.array([0, S.YW, zc]); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put(g, 'Black', V, TT)
    V = np.concatenate([[[.50, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, 40)]); nn = fnorm(V, TT); put(g, 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
zz = np.array([2.25, 1.95, 1.2, .8, -1.0, -1.25, -2.1, -2.55]); yy = np.array([.50, .50, .50, .42, .42, .50, .50, .47]); pth = np.stack([np.full(8, .40), yy, zz], 1); put('Cab', 'FrameBlack', *tube(pth, .035, .062, n=12, sq=6))
for z in (.6, -.4, -1.02, -2.2): mid('Cab', 'FrameBlack', *rbox([0, .43, z], (.80, .07, .07), .01))
for zc in (S.ZR, S.ZF):
    mid('Cab', 'FrameBlack', *tube([(-.68, S.YW, zc), (0, S.YW, zc), (.68, S.YW, zc)], .042, n=14)); P2, T2 = lathe([(-.13, .03), (-.10, .09), (-.03, .13), (.03, .13), (.10, .09), (.13, .03)], 24); mid('Cab', 'FrameBlack', P2 + [.0 if zc < 0 else .16, S.YW, zc], T2)
zz = np.linspace(-.62, .62, 15); put('Bed', 'FrameBlack', *tube(np.stack([np.full(15, .50), .46 + .10 * (zz / .62)**2 - .055, S.ZR + zz], 1), .030, .018, n=8, sq=5)); put('Bed', 'Steel', *tube([(.54, .39, S.ZR + .06), (.50, .74, S.ZR + .20)], .024, n=12)); mid('Cab', 'FrameBlack', *tube([(0, .44, .9), (0, .40, -1.58)], .036, n=14))
mid('Bed', 'Steel', *tube([(-.52, .40, .3), (-.52, .40, -1.05), (-.50, .60, -1.45), (-.50, .60, -1.95), (-.62, .47, -2.25), (-.74, .43, -2.40), (-.86, .42, -2.44)], .026, n=14)); mid('Bed', 'Steel', *tube([(-.52, .40, -.15), (-.52, .40, -.75)], .085, .062, n=18, sq=3))
P2, T2 = lathe([(-.09, .20), (-.11, .28), (-.09, .34), (.09, .34), (.11, .28), (.09, .20), (.05, .0001)], 32); mid('Bed', 'Black', np.stack([P2[:, 1], .60 + P2[:, 0] * .75, -2.22 + P2[:, 2] * .85], 1) if 0 else np.stack([P2[:, 1] , .600 + P2[:, 0] * .7, -2.215 + P2[:, 2] * .8], 1), T2[:, ::-1])
mid('Cab', 'FrameBlack', *rbox([0, .52, -.05], (1.62, .06, 1.95), .02)); mid('Cab', 'Black', *rbox([0, .72, 1.62], (.90, .50, .90), .08))
# side steps
zz = np.array([.88, .82, .70, -.80, -.92, -.98]); xx = np.array([.76, .86, .905, .905, .86, .76]); put('Cab', 'SatinDark', *tube(np.stack([xx, np.full(6, .372), zz], 1), .036, .026, n=16, sq=2.6))
for z in (.42, -.52): box('Cab', 'Cladding', [.905, .3975, z], (.062, .008, .36), .003)
for z in (.55, -.62): put('Cab', 'FrameBlack', *tube([(.40, .43, z), (.80, .385, z), (.90, .372, z)], .020, n=8))
# mud flaps
for g, z, x in (('Cab', S.ZF - .475, .79), ('Bed', S.ZR - .475, .79)): box(g, 'Black', [x, .36, z], (.21, .24, .010), .004)
# ---- mirrors: tall work mirrors on an arm
MC = (.980, 1.318, .660)
def mirr(P):
    x, y, z = P[:, 0] - MC[0], P[:, 1] - MC[1], P[:, 2] - MC[2]; u = x / (.092 + .02 * y); v = y / .128; w = np.where(z > 0, z / .085, z / .035); return .06 * ((np.abs(u)**4.5 + np.abs(v)**4.5 + np.abs(w)**np.where(z > 0, 2.4, 5))**(1 / 4.) - 1)
Pm, Tm = implicit(mirr, (.87, 1.17, .60), (1.09, 1.46, .76), .010); L0 = np.zeros(len(Pm), bool)
face = lambda P: np.maximum(P[:, 2] - (MC[2] - .026), (((np.abs((P[:, 0] - MC[0]) / .080)**5 + np.abs((P[:, 1] - MC[1]) / .114)**5)**.2) - 1) * .08); cap = lambda P: np.maximum(MC[2] + .022 - P[:, 2], 1.262 - P[:, 1])
def mp(clips, mat, **k): put('DoorL', mat, *panel(mirr, (Pm, Tm, L0), clips, **k))
mp([neg(face), cap], 'Paint', gap=.003, r=.002, depth=.008); mp([neg(face), neg(cap)], 'Cladding', gap=.003, r=.002, depth=.008); mp([face], 'Black', gap=0, r=.001, off=-.010)
for a, b in ((-.026, .1125), (-.110, -.030)): mp([face, lambda P, a=a, b=b: np.maximum(MC[1] + a - P[:, 1], P[:, 1] - MC[1] - b)], 'MirrorGlass', gap=.002, r=.001, off=-.005)
put('DoorL', 'Cladding', *tube([(.775, 1.262, .700), (.86, 1.252, .695), (.92, 1.250, .680)], [.045, .030, .030], [.020, .015, .016], up=(0, 1, 0), n=14, sq=3)); q, _ = ray('side', [.665], [1.262]); box('DoorL', 'Cladding', [q[0, 0] - .002, 1.264, .690], (.030, .062, .115), .010)
# ---- door handles, badge-free trim, wipers, aerial, fuel door, washer jets
for g, z in zip(('DoorL', 'DoorRL'), S.HANDLES):
    zz = z + np.linspace(-.105, .105, 21); e = ray('side', [z - .125, z + .125], [1.024])[0][:, 0]; t = np.abs(np.linspace(-1, 1, 21)); pth = np.stack([np.interp(zz, [z - .125, z + .125], e) + .024 - .022 * t**6, np.full(21, 1.024), zz], 1); put(g, 'Cladding', *tube(pth, .0175 - .002 * t**4, .0085, up=(1, 0, 0), n=14, sq=3.2))
Q, _ = ray('side', [-.02], [1.024]); 
a = np.linspace(0, 2 * np.pi, 48, endpoint=False); sx = np.sign(np.cos(a)) * np.abs(np.cos(a))**.4 * .078; sy = np.sign(np.sin(a)) * np.abs(np.sin(a))**.4 * .078; q, n = ray('side', -1.155 + sx * .9, 1.185 - .125 + sy * .9, fb) if 0 else ray('side', -1.165 + sx, .985 + sy * .9, fb); mid('Bed', 'Black', *(lambda V: tube(V[0] * [-1, 1, 1] , .0022, .0012, up=V[1] * [-1, 1, 1], n=6, closed=True))((q, n)))
for x0, x1, y1 in ((.66, .04, 1.315), (-.02, -.62, 1.310)):
    x = np.linspace(x0, x1, 24); y = np.linspace(1.278, y1, 24); q, n = cast(np.stack([np.abs(x), y, np.full(24, 1.7)], 1), (0, 0, -1)); q[:, 0] = x; n[:, 0] *= np.sign(x); mid('Cab', 'Black', *tube(q + n * .008, .003, .008, up=n, n=6)); mid('Cab', 'SatinDark', *tube(q + n * .018, .0075, .004, up=n, n=8, sq=3))
    a = np.array([q[0] + n[0] * .012 + [0, -.036, .080], q[2] + n[2] * .035, q[12] + n[12] * .026]); s = np.linspace(0, 1, 12)[:, None]; mid('Cab', 'SatinDark', *tube((1-s)**2 * a[0] + 2 * s * (1-s) * a[1] + s * s * a[2], np.linspace(.011, .006, 12), .005, up=n[2], n=8, sq=3))
q, n = ray('top', [.785], [1.28]); q = q[0] * [-1, 1, 1]; mid('Cab', 'Black', *tube([q, q + [0, .022, -.003]], [.014, .008], n=12)); mid('Cab', 'Black', *tube([q + [0, .02, -.003], q + [0, .62, -.09]], [.0026, .0012], n=6))
# ---- unit number on doors and tailgate, sprayed through a stencil: seven-line digits laid on the skin
def digit(ch, h, w, t):
    a, b = [], []
    def bar(p, q):
        p, q = np.array(p, float), np.array(q, float); d = unit(q - p); n_ = np.array([-d[1], d[0]]); m = max(2, int(np.linalg.norm(q - p) / .02)); s = np.linspace(0, 1, m)[:, None]; L = p + s * (q - p); V = np.stack([L - n_ * t / 2, L + n_ * t / 2], 1).reshape(-1, 2); k = sum(len(x) for x in a); a.append(V); b.append(quads(m, 2, base=k))
    o, e = t / 2, .010
    if ch == '0':
        for p, q in (((o, .022), (o, h - .022)), ((w - o, .022), (w - o, h - .022)), ((.022, o), (w - .022, o)), ((.022, h - o), (w - .022, h - o))): bar(p, q)
        for p, q in (((o * .9, .024), (.024, o * .9)), ((w - .024, o * .9), (w - o * .9, .024)), ((o * .9, h - .024), (.024, h - o * .9)), ((w - .024, h - o * .9), (w - o * .9, h - .024))): bar(p, q)
    else: bar((0, h - o), (w, h - o)); bar((w - o * 1.2, h - t), (w * .34, 0))
    return np.concatenate(a), np.concatenate(b)
def number(place, grp, h=.120, w=.075, t=.020):
    for i, ch in enumerate('07'):
        q, tt = digit(ch, h, w, t); P2, N2 = place(q[:, 0] + i * (w + .024) - (w + .012), q[:, 1]); tn = fnorm(P2, tt); tt = tt if (tn * N2).sum() > 0 else tt[:, ::-1]; mid(grp, 'Decal', P2 + N2 * .0012, tt, N2)
def onside(sx):
    def g(u, v): q, n = ray('side', .44 - sx * u if 0 else .44 - u * sx, .770 + v); s = np.array([sx, 1, 1]); return q * s, n * s
    return g
number(onside(1), 'DoorL'); number(onside(-1), 'DoorL')
number(lambda u, v: ray('back', np.abs(u - .0) , v, fb) if 0 else (lambda q: (q[0] * np.column_stack([np.where(-(u - .50) < 0, -1, 1), 0 * u + 1, 0 * u + 1]), q[1]))(ray('back', np.abs(u - .50), .822 + v, fb)), 'Tailgate', .085, .053, .014)
# ---- simple cabin
dy = .185
def seat(cx, cz, w, bench=False):
    g = lambda c, s, r, ang=0: (lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((P - c) @ rot('x', ang)))
    tl = -.22 if not bench else -.10; a = g([cx, .56 + dy, cz + .06], (w, .17, .52), .06, -.12); b = g([cx, .89 + dy, cz - .225], (w * .94, .62, .15), .06, tl); k = lambda P: smin(a(P), b(P), .05); V, TT = implicit(k, (cx - w / 2 - .02, .42 + dy, cz - .45), (cx + w / 2 + .02, 1.27 + dy, cz + .4), .042, 3); mid('Cab', 'Seat', V, TT, normals(k, V, .004))
    for hx in ([cx] if not bench else [cx - .42, cx + .42]): V, TT = implicit(g([hx, 1.27 + dy, cz - (.325 if not bench else .27)], (.27, .18, .10), .045, -.15), (hx - .2, 1.13 + dy, cz - .45), (hx + .2, 1.41 + dy, cz - .18), .032, 3); mid('Cab', 'Seat', V, TT)
seat(.41, .06, .52); seat(-.41, .06, .52); seat(0, -.64, 1.34, bench=True); box('Cab', 'CabinDark', [0, .80, .06], (.24, .26, .60), .04, m=False)
dash = lambda P: smax(smax(smax(P[:, 1] - (1.215 - .06 * P[:, 0]**2 - .10 * step(.80, .58, P[:, 2])), .90 - P[:, 1], .06), .56 - P[:, 2] + .3 * (1.08 - P[:, 1]), .08), np.maximum(P[:, 2] - .90, np.abs(P[:, 0]) - .74), .04)
Ps, Ts = mesh(dash, (0, .8, .4), (.8, 1.3, .97), .035, 3); put('Cab', 'CabinDark', Ps, Ts, normals(dash, Ps))
a = np.linspace(0, 2 * np.pi, 40, endpoint=False); R = rot('x', -.42); c = np.array([.41, 1.115, .455]); mid('Cab', 'Black', *tube(np.stack([.19 * np.cos(a), .19 * np.sin(a), 0 * a], 1) @ R.T + c, .015, up=R @ [0, 0, 1.], n=8, closed=True)); mid('Cab', 'Black', *rbox(c + [0, 0, .015], (.35, .05, .03), .012, R)); mid('Cab', 'Black', *rbox(c + [0, -.015, .015], (.13, .12, .045), .02, R))
mid('Cab', 'GlossBlack', *rbox([0, 1.205, .60], (.26, .15, .02), .008, rot('x', .15))); mid('Cab', 'Black', *rbox([0, 1.655, .345], (.25, .068, .03), .012))
import os
if not os.environ.get('LOWRUN'):
    print('all', round(time.time() - t0, 1), sum(len(p[3]) for p in PARTS)); np.save('parts.npy', np.array(PARTS, dtype=object), allow_pickle=True)
    W = WH.wheel(); C = WH.caliper(); np.save('wheel.npy', np.array([(m, *x) for m, l in W.items() for x in l], dtype=object), allow_pickle=True); np.save('caliper.npy', np.array([C[0], C[1]], dtype=object), allow_pickle=True); print('wheel', sum(len(x[1]) for l in W.values() for x in l))
