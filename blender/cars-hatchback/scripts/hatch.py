"""The hatchback in full detail: parts.npy + wheel.npy (python hatch.py h=.012). Shape in hatch_shape.py, cut lines in lines.py."""
import sys, time; sys.path.insert(0, '.')
from lines import *; import wheel as WH; from simplify import simplify
f = S.body; H = float(next((a[2:] for a in sys.argv if a.startswith('h=')), .02))
TH = float(next((a[2:] for a in sys.argv if a.startswith('t=')), .00035)); PARTS = []            # (group, material, P, T, N)
def put(grp, mat, P, T, N=None, mir=True):
    if N is None: N = fnorm(P, T)
    if mir: P, T, N = mirror(P, T, N)
    PARTS.append((grp, mat, P, T, N))
t0 = time.time(); P, T = mesh(f, *S.BOX, H); lock = np.zeros(len(P), bool)
P, T, lock = cut(f, P, T, lambda P: np.where((X(P) > .5) & (Z(P) < 1.95) & (Z(P) > -1.92), Y(P) - S.YS(Z(P)), 1.), lock=lock); BASE = (P, T, lock)
CR = lambda P: np.where((X(P) > .5) & (Z(P) < 1.95) & (Z(P) > -1.92), Y(P) - S.YS(Z(P)), 1.)
def thin(P, T): return simplify(f, P, T, TH, TH * 4.6, lines=(CR,), rounds=40, maxlen=.12)
pan = lambda clips, **k: panel(f, BASE, clips, thin=thin, **k)
def one(grp, mat, clips, both=True, **k): put(grp, mat, *pan(clips, **k), mir=both)
BLK = OR(SILL, SKF, SKR, lambda P: np.maximum(Y(P) - .205, np.abs(Z(P)) - 1.95))                  # sill, splitter, diffuser and floor: one black moulding
low = [neg(BLK), HOLE]
# ---- painted panels
one('body', 'Paint', [HOOD_ for HOOD_ in (HOODR, HOODF, COWLL)])
one('body', 'Paint', [FEND, neg(DF), neg(HOOD), neg(COWL), neg(BF), neg(LF)] + low)
one('body', 'Paint', [BF, neg(HOOD), neg(LF), neg(GR), neg(FOG), neg(IN)] + low)
for g, D in (('DoorL', DF), ('DoorRL', DR)): one(g, 'Paint', [D, neg(DLOX)] + low)
Q4 = [neg(DF), neg(DR), neg(FEND), neg(DLOX), neg(WSX), neg(COWL), neg(TG), neg(LR), neg(BR), neg(HOOD)] + low
one('body', 'Paint', Q4 + [neg(FLAP)], both=False); A = pan(Q4); A = (A[0] * [-1, 1, 1], A[1][:, ::-1], A[2] * [-1, 1, 1]); put('body', 'Paint', *A, mir=False); one('body', 'Paint', [FLAP], both=False)     # fuel flap on one side only
one('body', 'Paint', [BR, neg(TG), neg(LR)] + low)
one('body', 'Paint', [TG, neg(LR), lambda P: .012 - RW(P)] + low)
one('body', 'Cladding', [BLK, HOLE, neg(IN), neg(FOG)], off=.005, r=.004, gap=.003); one('body', 'Cladding', [COWL], off=-.006)
# ---- glass and its black trim
zf, zr = (lambda P: -.180 - Z(P)), (lambda P: Z(P) + .250)
for g, D, zz, m in (('DoorL', DF, zf, 'Glass'), ('DoorRL', DR, zr, 'GlassDark')):
    one(g, m, [DLO, zz], off=-.005, gap=.001, r=.001); one(g, 'GlossBlack', [D, DLOX, neg(AND(DLO, zz))], gap=.002, r=.002, off=-.0005, depth=.010)
one('body', 'Glass', [WS], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [WSX, neg(WS), neg(COWL)], gap=.001, r=.001, off=-.003)
one('body', 'GlassDark', [RW], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [lambda P: RW(P) - .012, neg(RW)], gap=.001, r=.001, off=-.003)
print('panels', round(time.time() - t0, 1))
# ---- points on the skin
def cast(p, d, n=90):
    p = np.atleast_2d(np.array(p, float)); d = unit(np.array(d, float))
    for _ in range(n): p = p + np.maximum(f(p) * .8, -.01)[:, None] * d
    return p, normals(f, p)
def skin(fn, us, ys, back=False):
    """points at perimeter coordinate u (front or rear) and height y"""
    us = np.atleast_1d(np.asarray(us, float)); ys = np.broadcast_to(ys, us.shape); a = np.linspace(0, np.pi / 2, 90); s = -1 if back else 1; m, k = len(us), 90
    dd = np.stack([np.sin(a), 0 * a, s * np.cos(a)], 1); o = np.zeros((m, k, 3)); o[..., 1] = ys[:, None]; o[..., 2] = s * 1.30; D = np.broadcast_to(dd, (m, k, 3)); p = (o + D * 1.1).reshape(-1, 3); D = -D.reshape(-1, 3)
    for _ in range(40): p = p + np.maximum(f(p) * .8, -.01)[:, None] * D
    v = (uR if back else uF)(p).reshape(m, k); p = p.reshape(m, k, 3); out = [[np.interp(us[i], v[i], p[i, :, j]) for j in range(3)] for i in range(m)]
    q = project(f, np.array(out), 2); return q, normals(f, q)
frontpt = lambda x, y: cast(np.stack([np.atleast_1d(x), np.broadcast_to(y, np.shape(np.atleast_1d(x))), np.full(np.shape(np.atleast_1d(x)), 2.6)], 1), (0, 0, -1))
backpt = lambda x, y: cast(np.stack([np.atleast_1d(x), np.broadcast_to(y, np.shape(np.atleast_1d(x))), np.full(np.shape(np.atleast_1d(x)), -2.6)], 1), (0, 0, 1))
sidept = lambda z, y: cast(np.stack([np.full(np.shape(np.atleast_1d(z)), 1.2), np.broadcast_to(y, np.shape(np.atleast_1d(z))), np.atleast_1d(z)], 1), (-1, 0, 0))
toppt = lambda x, z: cast(np.stack([np.atleast_1d(x), np.full(np.shape(np.atleast_1d(x)), 2.), np.broadcast_to(z, np.shape(np.atleast_1d(x)))], 1), (0, -1, 0))
def wall(G, d, mat='Black', gap=.004):
    P1, T1, N1 = pan([G], gap=gap, r=.001, depth=d); k = (N1[T1].mean(1) * normals(f, P1[T1].mean(1))).sum(1) < .3; put('body', mat, P1, T1[k][:, ::-1], -N1)
def line(us, ys, back=False, n=60):
    """points evenly along a bent line on the nose or tail"""
    a = np.array(us, float); b = np.array(ys, float); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(a), np.diff(b)))]); s = np.linspace(0, L[-1], n); return skin(0, np.interp(s, L, a), np.interp(s, L, b), back)
# ---- head lamps: clear cover, dark bucket, three slim lens blocks, light line along the lower edge
one('body', 'LampGlass', [LF], gap=.003, r=.0015, depth=.008); one('body', 'LampBlack', [LF], off=-.048, gap=.004, r=.002); wall(LF, .058, 'LampBlack')
Qd = roundpoly([(.430, .645, 0), (.665, .641, .05), (.800, .609, .03), (.895, .616, .04), (1.095, .698, .05), (1.245, .769, 0)]); q, n = line(Qd[:, 0], Qd[:, 1]); put('body', 'LampWhite', *tube(q - n * .012, .0052, .0042, up=n, n=8))
q, n = skin(0, [.760, .885, 1.010], [.660, .664, .694])
for i in range(3):
    d = unit(np.array([.30 + .16 * i, 0, 1.])); R = np.stack([np.cross([0, 1, 0], d), [0, 1, 0], d], 1) @ rot('z', .10 + .16 * i); c = q[i] - n[i] * .032; t = np.linspace(0, 2 * np.pi, 48, endpoint=False); e = .30
    sq = lambda w, h: np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t))**e * w, np.sign(np.sin(t)) * np.abs(np.sin(t))**e * h], 1)
    def ring(secs, mat):
        V = np.concatenate([np.column_stack([sq(w, h), np.full(48, b)]) for w, h, b in secs]); TT = quads(len(secs), 48, False, True); P2 = V @ R.T + c; nn = fnorm(P2, TT); put('body', mat, P2, TT if (nn @ d).mean() > 0 else TT[:, ::-1])
    ring([(.050, .0235, -.012), (.050, .0235, .010), (.0475, .0215, .012), (.0455, .0195, .009)], 'SatinDark'); ring([(.0455, .0195, .009), (.037, .0135, -.008)], 'LampBlack'); ring([(.037, .0135, -.008), (.0355, .012, -.008), (.0345, .0112, -.013), (.0001, .0001, -.015)], 'LampClear')
    ring([(.0355, .0125, -.008), (.0330, .0110, -.002), (.0260, .0080, .002), (.0001, .0001, .004)], 'LensGlass')
# ---- slim upper slot and the big lower intake with a honeycomb
one('body', 'Black', [GR], off=-.045, gap=.002, r=.002); wall(GR, .050, 'GlossBlack')
for y in (.616, .644): xm = np.interp(y, [.60, .62, .668], [.36, .392, .382]) + .003; xs = np.linspace(-xm, xm, 41); q, n = frontpt(np.abs(xs), y); q[:, 0] = xs; put('body', 'GlossBlack', *tube(q - n * [0, 0, .014], .0038, .012, up=np.tile([0, 0, 1.], (41, 1)), n=8, sq=4), mir=False)
one('body', 'Black', [IN], off=-.055, gap=.002, r=.002); wall(IN, .062, 'GlossBlack')
QI = roundpoly([(-.500, .238, .03), (.500, .238, .03), (.545, .275, .03), (.415, .462, .03), (-.415, .462, .03), (-.545, .275, .03)]); hx = .0215; A = []
for j in range(-1, 9):
    for i in range(0, 18):
        cx = i * hx * 1.732 + (j % 2) * hx * .866; cy = .236 + j * hx * 1.5
        for k in range(3): a0, a1 = np.pi / 6 + k * np.pi / 3, np.pi / 6 + (k + 1) * np.pi / 3; A.append([(cx + hx * np.cos(a0), cy + hx * np.sin(a0)), (cx + hx * np.cos(a1), cy + hx * np.sin(a1))])
A = np.array(A); ok = (sdpoly(QI, A[:, 0, 0], A[:, 0, 1]) < .003) & (sdpoly(QI, A[:, 1, 0], A[:, 1, 1]) < .003) & (A[:, :, 0].min(1) > -.001); A = A[ok]; q, n = frontpt(A[:, :, 0].ravel(), A[:, :, 1].ravel()); q = q.reshape(-1, 2, 3); n = n.reshape(-1, 2, 3)
for a, b in zip(q, n): put('body', 'GlossBlack', *tube(a - [0, 0, .024], .0024, .009, up=np.tile([0, 0, 1.], (2, 1)), n=6, sq=4, caps=False), mir=a[:, 0].mean() > .001)
one('body', 'Black', [FOG], off=-.040, gap=.002, r=.002); wall(FOG, .046, 'GlossBlack')
for y, a, b in ((.335, .755, .980), (.395, .825, .990), (.455, .872, .995)): q, n = line([a, b], [y, y + .012], n=14); put('body', 'GlossBlack', *tube(q - n * .018, .0035, .012, up=n, n=8, sq=4))
Qs = np.linspace(-.74, .74, 41); q, n = frontpt(np.abs(Qs), .196); q[:, 0] = Qs; n[:, 0] *= np.sign(Qs); put('body', 'GlossBlack', *tube(q + n * [.012, 0, .012], .022, .0055, up=(0, 1, 0), n=10, sq=4), mir=False)      # splitter blade
# ---- tail lamps: a line along the top that turns down at the corner
for D in (TG, neg(TG)): one('body', 'LampRed', [LR, D], gap=.004, r=.002, depth=.012); one('body', 'LampRedInner', [LR, D], off=-.034, gap=.004, r=.002)
wall(LR, .045, 'LampRedInner', gap=.003)
q, n = line([.425, .85, 1.150], [.874, .888, .900], True); put('body', 'LampRedLit', *tube(q - n * .012, .0068, .004, up=n, n=8, sq=3)); q, n = line([1.150, 1.075, .905, .815], [.900, .800, .763, .772], True); put('body', 'LampRedLit', *tube(q - n * .012, .0068, .004, up=n, n=8, sq=3))
q, n = line([.84, .985], [.822, .835], True, 12); put('body', 'LampClear', *tube(q - n * .018, .014, .004, up=n, n=8, sq=5))
q, n = line([.60, .92], [.470, .490], True, 20); put('body', 'LampRed', *tube(q + n * .001, .0095, .005, up=n, n=8, sq=4)); put('body', 'LampRedInner', *tube(q + n * .000, .0085, .003, up=n, n=8, sq=4))
# ---- dark lining inside the skin, wheel wells
Pi, Ti, li = BASE
for g in (neg(DLO), neg(WS), neg(RW), lambda P: HOLE(P) + .012, neg(OR(LF, LR, GR, IN, FOG))): Pi, Ti, li = cut(f, Pi, Ti, lambda P, g=g: g(P) - .010, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
Pi, Ti = simplify(f, Pi, Ti, .003, .006); Ni = normals(f, Pi); put('body', 'CabinDark', Pi - Ni * .024, Ti, Ni); put('body', 'CabinDark', Pi - Ni * .026, Ti[:, ::-1], -Ni)
for zc in (S.ZF, S.ZR):
    a = np.linspace(-.42, np.pi + .42, 40); pr = []
    for x in (.50, .60, .75, .868): pr.append(np.stack([np.full(40, x), S.YW + .371 * np.sin(a), zc + .371 * np.cos(a)], 1))
    V = np.concatenate(pr); TT = quads(4, 40); nn = fnorm(V, TT); c = np.array([0, S.YW, zc]); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put('body', 'Black', V, TT)
    V = np.concatenate([[[.50, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, 40)]); nn = fnorm(V, TT); put('body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
# ---- mirrors: slim, black, on the door
MO = np.array([.955, 1.008, .640])
def mir(P):
    x, y, z = (P - MO).T; u = x / .104; v = (y - .014 * u) / (.058 + .011 * u); w = (z + .036 * u) / .075
    wz = np.where(w > 0, w / 1.25, w / .42); return .05 * ((np.abs(u)**3.2 + np.abs(v)**3.0 + np.abs(wz)**np.where(w > 0, 2.0, 4))**(1 / 3.) - 1)
Pm, Tm = implicit(mir, MO - [.125, .095, .08], MO + [.125, .095, .115], .010); L0 = np.zeros(len(Pm), bool)
def mp(clips, mat, **k): put('DoorL', mat, *panel(mir, (Pm, Tm, L0), clips, **k))
lip = lambda P: MO[1] - .030 + .12 * (P[:, 0] - MO[0]) - P[:, 1]; bk = lambda P: P[:, 2] - (MO[2] - .0225 - .345 * (P[:, 0] - MO[0])); face = lambda P: np.maximum(bk(P), ((np.abs((P[:, 0] - MO[0]) / .090)**3.5 + np.abs((P[:, 1] - MO[1]) / .047)**3.5)**(1 / 3.5) - 1) * .05)
mp([lip, neg(face)], 'GlossBlack', gap=.003, r=.002, depth=.008); mp([neg(lip), neg(face)], 'Cladding', gap=.003, r=.002, depth=.008); mp([face], 'MirrorGlass', gap=.002, r=.001, off=-.006); mp([face], 'Black', gap=.0, r=.001, off=-.010)
put('DoorL', 'Cladding', *tube([(.795, .932, .645), (.850, .938, .648), (.905, .966, .650)], [.034, .028, .026], [.014, .011, .012], up=(0, 1, 0), n=14, sq=3))
# ---- door handles
for g, z in zip(('DoorL', 'DoorRL'), S.HANDLES):
    zz = z + np.linspace(-.094, .094, 21); y = .828; base = np.interp(zz, [z - .115, z + .115], [sidept([z - .110], y)[0][0, 0], sidept([z + .110], y)[0][0, 0]])
    t = np.abs(np.linspace(-1, 1, 21)); pth = np.stack([base + .019 - .018 * t**5, np.full(21, y), zz], 1); put(g, 'Paint', *tube(pth, .0145 - .003 * t**4, .0072, up=(1, 0, 0), n=14, sq=3.2))
# ---- fin, spoiler, wipers
sec = []
for a in np.linspace(0, 1, 16):
    zf_ = -1.25 - .115 * a; zb = -1.405 + .02 * a; w = .024 * (1 - a**1.5 * .9); y = 1.380 + .068 * a; c = np.linspace(0, 1, 9); zz = zf_ + (zb - zf_) * c; hw = w * np.sqrt(np.clip(c * 2.2, 0, 1)) * (1 - .25 * c**4)
    sec.append(np.concatenate([np.stack([hw, np.full(9, y), zz], 1), np.stack([-hw[::-1], np.full(9, y), zz[::-1]], 1)]))
V = np.concatenate(sec); TT = quads(16, 18, False, True); top = np.arange(15 * 18, 16 * 18); cc = len(V); V = np.concatenate([V, [V[top].mean(0)]]); TT = np.concatenate([TT, [(cc, a, b) for a, b in zip(top, np.roll(top, -1))]]); put('body', 'GlossBlack', *orient(V, TT), mir=False)
def sp(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; r = S.RF(z) - .115 * x * x; t = y - (r + .010 + .026 * step(-1.60, -1.86, z)); b = (r - .020 - .045 * step(.44, .56, x)) - y
    return smax(smax(smax(t, b, .008), np.maximum(-1.862 + .15 * x * x + .22 * np.clip(1.31 - y, 0, 1) - z, z + 1.50), .012), x - .585 + .20 * (-1.5 - z), .022)
Ps, Ts = mesh(sp, (0, 1.20, -1.90), (.62, 1.44, -1.46), .010, 4); put('body', 'Paint', Ps, Ts, normals(sp, Ps))
q = np.stack([np.linspace(-.15, .15, 9), np.full(9, S.RF(-1.84) + .006), np.full(9, -1.8615)], 1); put('body', 'LampRed', *tube(q, .005, .004, n=8, sq=4), mir=False)
def ws(x, y): return cast(np.stack([x, y, np.full(len(x), 1.5)], 1), (0, 0, -1))
for x0, x1, y1 in ((.600, .02, 1.010), (-.02, -.560, 1.004)):
    x = np.linspace(x0, x1, 24); y = np.linspace(.976, y1, 24); q, n = ws(np.abs(x), y); q[:, 0] = x; n[:, 0] *= np.sign(x); put('body', 'Black', *tube(q + n * .008, .003, .008, up=n, n=6), mir=False); put('body', 'SatinDark', *tube(q + n * .018, .0065, .004, up=n, n=8, sq=3), mir=False)
    a = np.array([q[0] + n[0] * .010 + [.0, -.030, .070], q[2] + n[2] * .034, q[12] + n[12] * .026]); s = np.linspace(0, 1, 12)[:, None]; pth = (1-s)**2 * a[0] + 2 * s * (1-s) * a[1] + s * s * a[2]; put('body', 'SatinDark', *tube(pth, np.linspace(.010, .006, 12), .005, up=n[2], n=8, sq=3), mir=False)
x = np.linspace(.0, .34, 16); q, n = backpt(x, 1.022 + .05 * x); put('body', 'SatinDark', *tube(q + n * .012, .0065, .008, up=n, n=8, sq=3), mir=False); put('body', 'SatinDark', *rbox(q[0] + n[0] * .010, (.046, .034, .032), .012), mir=False)
# ---- plates, tailgate handle, diffuser, exhausts
q, n = frontpt([0], [.505]); put('body', 'Cladding', *rbox([0, .505, q[0, 2] + .004], (.33, .168, .016), .007), mir=False); put('body', 'PlateF', *rbox([0, .505, q[0, 2] + .0135], (.305, .152, .003), .0014), mir=False)
q, n = backpt([0, 0], [.605, .755]); th = np.arctan2(q[1, 2] - q[0, 2], .15); R = rot('x', th); c = q.mean(0); put('body', 'Cladding', *rbox(c - [0, 0, .003], (.35, .190, .013), .006, R), mir=False); put('body', 'PlateR', *rbox(c - [0, 0, .0105], (.305, .152, .003), .0014, R), mir=False)
q, n = backpt([0], [.806]); put('body', 'GlossBlack', *rbox(q[0] - [0, 0, .003], (.36, .022, .022), .008), mir=False)
for x in (.10, .28):
    y = np.linspace(.200, .418, 8); q, n = backpt(np.full(8, x), y); put('body', 'Cladding', *tube(q + n * .010, .0045, .024, up=np.tile([0, 0, -1.], (8, 1)), n=8, sq=5))
P2, T2 = lathe([(-.12, .030), (.040, .034), (.043, .038), (.038, .0425), (-.12, .041)], 40); P2 = np.stack([P2[:, 2] * 1.25, P2[:, 1], -P2[:, 0]], 1); eq, _ = backpt([.52], [.27]); put('body', 'SteelDark', P2 + [.50, .262, eq[0, 2] - .012], T2); put('body', 'Black', *rbox([.50, .262, eq[0, 2] + .07], (.08, .06, .02), .005))
# ---- simple cabin
put('body', 'CabinDark', *rbox([0, .24, -.45], (1.55, .05, 2.6), .02), mir=False)
def seat(cx, cz, w, bench=False):
    g = lambda c, s, r, ang=0: (lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((P - c) @ rot('x', ang)))
    a = g([cx, .42, cz + .06], (w, .16, .52), .06, -.12); b = g([cx, .745, cz - .235], (w * .94, .62, .14), .06, -.24); k = lambda P: smin(a(P), b(P), .05); V, TT = implicit(k, (cx - w / 2 - .02, .29, cz - .45), (cx + w / 2 + .02, 1.12, cz + .4), .03, 3); put('body', 'Seat', V, TT, normals(k, V, .004), mir=False)
    for hx in ([cx] if not bench else [cx - .38, cx + .38]): V, TT = implicit(g([hx, 1.125, cz - .345], (.25, .17, .095), .045, -.15), (hx - .2, 1.0, cz - .46), (hx + .2, 1.26, cz - .22), .025, 3); put('body', 'Seat', V, TT, mir=False)
seat(.36, .00, .48); seat(-.36, .00, .48); seat(0, -.86, 1.20, bench=True)
dash = lambda P: smax(smax(smax(P[:, 1] - (.925 - .06 * P[:, 0]**2 - .08 * step(.78, .55, P[:, 2])), .66 - P[:, 1], .06), .52 - P[:, 2] + .3 * (.80 - P[:, 1]), .08), np.maximum(P[:, 2] - .90, np.abs(P[:, 0]) - .70), .04)
Ps, Ts = mesh(dash, (0, .55, .32), (.76, 1.05, .97), .035, 3); put('body', 'CabinDark', Ps, Ts, normals(dash, Ps))
a = np.linspace(0, 2 * np.pi, 40, endpoint=False); R = rot('x', -.42); C = np.array([.36, .865, .40]); ring_ = np.stack([.180 * np.cos(a), .180 * np.sin(a), 0 * a], 1) @ R.T + C; put('body', 'Black', *tube(ring_, .015, up=R @ [0, 0, 1.], n=8, closed=True), mir=False); put('body', 'Black', *rbox(C + [0, 0, .015], (.33, .05, .03), .012, R), mir=False); put('body', 'Black', *rbox(C + [0, -.015, .015], (.13, .12, .045), .02, R), mir=False)
put('body', 'GlossBlack', *rbox([0, .945, .60], (.28, .13, .02), .008, rot('x', .15)), mir=False); put('body', 'Black', *rbox([0, 1.285, .24], (.23, .06, .03), .012), mir=False)
print('all', round(time.time() - t0, 1), sum(len(p[3]) for p in PARTS)); np.save('parts.npy', np.array(PARTS, dtype=object), allow_pickle=True)
w_ = WH.wheel(); C = WH.caliper(); np.save('wheel.npy', np.array([(m, *x) for m, l in w_.items() for x in l], dtype=object), allow_pickle=True); np.save('caliper.npy', np.array([C[0], C[1]], dtype=object), allow_pickle=True)
