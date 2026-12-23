"""Builds every part of the off-roader (all but the wheels) and saves them to ../w/parts.npy. offroad.py h=.02"""
import sys, time, os; sys.path.insert(0, '.')
from kit import *; import offroad_shape as S; from pieces import *
f = S.body; H = float(next((a[2:] for a in sys.argv if a.startswith('h=')), .02)); PARTS = []; TAG = 'skin'; TOL = .0005
from simplify import simplify
def put(grp, mat, P, T, N=None, mir=True):
    if N is None: N = fnorm(P, T)
    if mir: P, T, N = mirror(P, T, N)
    PARTS.append((grp, mat, P, T, N, TAG))
def solid(mat, P, T, N=None, mir=True, grp='body', ang=35):
    if N is None: P, T, N = split(P, T, ang)
    put(grp, mat, P, T, N, mir)
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
LN = 1.84; uF = lambda P: X(P) + .9 * (LN - Z(P)); uR = lambda P: X(P) + .9 * (Z(P) + LN)
neg = lambda g: (lambda P: -g(P)); AND = lambda *g: (lambda P: np.max([q(P) for q in g], 0)); OR = lambda *g: (lambda P: np.min([q(P) for q in g], 0))
def poly(pts, u, v, r=.03, mask=None):
    Q = roundpoly(pts, r); return (lambda P: sdpoly(Q, u(P), v(P))) if mask is None else (lambda P: np.maximum(sdpoly(Q, u(P), v(P)), mask(P)))
FRONT, REAR, SIDE = (lambda P: 1.3 - Z(P)), (lambda P: Z(P) + 1.5), (lambda P: .55 - X(P))
grow = lambda g, d: (lambda P: g(P) - d)
arc = [(-1.24 + .580 * np.cos(a), .39 + .580 * np.sin(a), 0) for a in np.radians([72, 60, 48, 36, 24, 12, 4])]
# ---- lines in side view (z, y)
W1 = poly([(.735, 1.186, .035), (.520, 1.672, .045), (-.045, 1.690, .040), (-.045, 1.186, .040)], Z, Y, mask=SIDE)
W2 = poly([(-.165, 1.186, .040), (-.165, 1.690, .040), (-.850, 1.688, .040), (-.850, 1.186, .040)], Z, Y, mask=SIDE)
W3 = poly([(-1.000, 1.200, .045), (-1.000, 1.672, .045), (-1.630, 1.660, .050), (-1.655, 1.200, .050)], Z, Y, mask=SIDE)
DF = poly([(.775, .40, 0), (.775, 1.10, .02), (.800, 1.150, .02), (.548, 1.700, .05), (.500, 1.728, .04), (-.105, 1.738, .02), (-.105, .40, 0)], Z, Y)
DR = poly([(-.1055, .40, 0), (-.1055, 1.738, .02), (-.880, 1.734, .05), (-.915, 1.690, .05), (-.915, 1.05, .10)] + arc[0:] + [(-.655, .40, 0)], Z, Y)
SILL = lambda P: np.maximum(Y(P) - .515, np.abs(Z(P)) - 1.5); arch = lambda P: S.rho(Z(P), Y(P)); HOLE = lambda P: np.where(X(P) > .42, S.RA - arch(P), -1.)
HOODR = lambda P: X(P) - .700; HOODF = lambda P: 1.052 - Y(P); COWLL = lambda P: .990 - .05 * X(P)**2 - Z(P); HOOD = AND(HOODR, HOODF, COWLL)
WS = poly([(-.5, 1.205, 0), (.690, 1.205, .045), (.650, 1.690, .045), (-.5, 1.704, 0)], X, Y, mask=lambda P: .35 - Z(P))
COWL = AND(lambda P: X(P) - .700, neg(COWLL), lambda P: Y(P) - 1.186, lambda P: .75 - Z(P))
LF = poly([(.500, .840, .055), (.500, 1.000, .018), (.775, 1.000, .025), (.775, .790, .025), (.550, .790, .018)], uF, Y, mask=FRONT)
GR = poly([(-.5, .775, 0), (.395, .775, .02), (.440, .830, .02), (.440, 1.000, .018), (-.5, 1.000, 0)], X, Y, mask=FRONT)
BF = lambda P: np.maximum(np.maximum(uF(P) - .835, Y(P) - 1.046), FRONT(P))
TG = poly([(-.5, .60, 0), (.665, .60, .04), (.665, 1.10, .3), (.640, 1.715, .06), (-.5, 1.728, 0)], X, Y, mask=lambda P: Z(P) + 1.60)
RW = poly([(-.5, 1.235, 0), (.560, 1.235, .045), (.545, 1.640, .045), (-.5, 1.650, 0)], X, Y, mask=REAR)
LR = poly([(.725, .790, .015), (.725, 1.120, .015), (.905, 1.120, .025), (.905, .790, .025)], uR, Y, mask=REAR)
ALLW = OR(W1, W2, W3, WS, RW); t0 = time.time(); P, T = mesh(f, *S.BOX, H); lock = np.zeros(len(P), bool)
for yc in (S.YS + .011, S.YS - .011, S.YS + .0035, S.YS - .0035, S.YL + .011, S.YL - .011, S.YL): P, T, lock = cut(f, P, T, lambda P, yc=yc: np.where((X(P) > .6) & (np.abs(Z(P)) < 1.7), Y(P) - yc, 1.), lock=lock, snap=.32)
for d in (.016, .002, -.012, -.026): P, T, lock = cut(f, P, T, lambda P, d=d: np.where((P[:, 1] > 1.) & (Z(P) > .82), X(P) - S.hood_x(Z(P)) - d, 1.), lock=lock, snap=.32)
BASE = (P, T, lock); pan = lambda clips, **k: panel(f, BASE, clips, **{'tol': TOL, **k})
def one(grp, mat, clips, both=True, **k): put(grp, mat, *pan(clips, **k), mir=both)
# ---- painted skin
one('body', 'Paint', [HOODR, HOODF, COWLL], gap=.005)
one('body', 'Paint', [BF, neg(HOOD), neg(LF), neg(GR), neg(HOLE) if 0 else HOLE])
rubber = .013
one('body', 'Paint', [lambda P: .42 - Z(P), neg(HOOD), neg(BF), neg(COWL), neg(DF), neg(grow(WS, rubber)), neg(SILL), HOLE, lambda P: .0 - Y(P)])
one('body', 'Paint', [lambda P: Z(P) - .42, neg(DF), neg(DR), neg(TG), neg(LR), neg(grow(W3, rubber)), neg(SILL), HOLE], gap=.0008, r=.0006)
one('body', 'Paint', [TG, neg(grow(RW, rubber))], gap=.006)
for g, D, w in (('DoorL', DF, W1), ('DoorRL', DR, W2)): one(g, 'Paint', [D, neg(grow(w, rubber)), neg(SILL)], gap=.005)
one('body', 'Cladding', [SILL, HOLE, neg(BF)], off=.004, r=.004)
one('body', 'Cladding', [COWL], off=-.004)
for g, w in (('DoorL', W1), ('DoorRL', W2), ('body', W3), ('body', WS), ('body', RW)):
    one(g, 'Glass' if w in (W1, WS) else 'GlassDark', [w], off=-.007, gap=.001, r=.001); one(g, 'Rubber', [grow(w, rubber), neg(w)], gap=.001, r=.003, off=.0015, depth=.012)
# ---- points on the skin
def cast(p, d, n=90):
    p = np.atleast_2d(np.array(p, float)); d = unit(np.array(d, float))
    for _ in range(n): p = p + np.maximum(f(p) * .8, -.01)[:, None] * d
    return p, normals(f, p)
def bc(*a): return [np.array(q, float) for q in np.broadcast_arrays(*[np.atleast_1d(np.asarray(q, float)) for q in a])]
def frontpt(x, y): x, y = bc(x, y); return cast(np.stack([x, y, 0 * x + 2.4], 1), (0, 0, -1))
def backpt(x, y): x, y = bc(x, y); return cast(np.stack([x, y, 0 * x - 2.4], 1), (0, 0, 1))
def sidept(z, y): z, y = bc(z, y); return cast(np.stack([0 * z + 1.2, y, z], 1), (-1, 0, 0))
def toppt(x, z): x, z = bc(x, z); return cast(np.stack([x, 0 * x + 2.2, z], 1), (0, -1, 0))
def skin(us, ys, back=False):
    us, ys = bc(us, ys); a = np.linspace(0, np.pi / 2, 90); s = -1 if back else 1; m, k = len(us), 90
    dd = np.stack([np.sin(a), 0 * a, s * np.cos(a)], 1); o = np.zeros((m, k, 3)); o[..., 1] = ys[:, None]; o[..., 2] = s * 1.2; D = np.broadcast_to(dd, (m, k, 3)); p = (o + D * 1.1).reshape(-1, 3); D = -D.reshape(-1, 3)
    for _ in range(40): p = p + np.maximum(f(p) * .8, -.01)[:, None] * D
    v = (uR if back else uF)(p).reshape(m, k); p = p.reshape(m, k, 3); q = project(f, np.array([[np.interp(us[i], v[i], p[i, :, j]) for j in range(3)] for i in range(m)]), 2); return q, normals(f, q)
def wall(G, d, mat='Black', gap=.004, grp='body'):
    P1, T1, N1 = pan([G], gap=gap, r=.001, depth=d); k = (N1[T1].mean(1) * normals(f, P1[T1].mean(1))).sum(1) < .3; put(grp, mat, P1, T1[k][:, ::-1], -N1)
def resample(Q, n): L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); s = np.linspace(0, L[-1], n); return np.stack([np.interp(s, L, Q[:, i]) for i in range(Q.shape[1])], 1)
def bolt(c, d, r=.008, h=.006, mat='Steel', mir=True, grp='body'):
    d = unit(np.array(d, float)); a = unit(np.cross(d, [0, 1, .01])); R = np.stack([d, a, np.cross(d, a)], 1); P, T = lathe([(-.002, r), (h * .7, r * .96), (h, r * .7), (h, .0001)], 6); solid(mat, P @ R.T + c, T, None, mir, grp, 30)
def smooth(mat, g, lo, hi, h, mir=True, grp='body', relax=4):
    if lo[0] == 0: P, T = simplify(g, *mesh(g, lo, hi, h, relax), .0007); put(grp, mat, P, T, normals(g, P, 3e-4), mir)
    else: P, T = simplify(g, *implicit(g, lo, hi, h, relax), .0007); put(grp, mat, P, T, normals(g, P, 3e-4), mir)
# ---- head lamps: clear cover, dark box, two square lens units, an L of light under and outside them
one('body', 'LampGlass', [LF], gap=.003, r=.002, depth=.008); one('body', 'LampBlack', [LF], off=-.055, gap=.004, r=.002); wall(LF, .058, 'LampBlack')
Q = resample(roundpoly([(.585, .812, 0), (.748, .812, .02), (.748, .978, 0)], .02), 26); q, n = skin(Q[:, 0], Q[:, 1]); put('body', 'LampWhite', *tube(q - n * .016, .0075, .005, up=n, n=8, sq=4))
def ring(c, R, secs, mat, mk):
    V = np.concatenate([np.column_stack([mk(a), np.full(48, b)]) for a, b in secs]); TT = quads(len(secs), 48, False, True); P2 = V @ R.T + c; nn = fnorm(P2, TT); put('body', mat, P2, TT if (nn @ R[:, 2]).mean() > 0 else TT[:, ::-1])
t = np.linspace(0, 2 * np.pi, 48, endpoint=False); e = .40; sq = lambda a: np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t))**e * .048 * a, np.sign(np.sin(t)) * np.abs(np.sin(t))**e * .060 * a], 1); ci = lambda r: np.stack([np.cos(t) * r, np.sin(t) * r], 1)
q, n = skin([.566, .676], [.908, .908])
for i in range(2):
    d = unit(np.array([.10 + .12 * i, 0, 1.])); R = np.stack([np.cross([0, 1, 0], d), [0, 1, 0], d], 1); c = q[i] - n[i] * .038
    ring(c, R, [(1.03, -.012), (1.03, .014), (.97, .017), (.93, .012)], 'SatinDark', sq); ring(c, R, [(.93, .012), (.70, -.012), (.40, -.014)], 'LampChrome', sq); ring(c, R, [(.034, -.014), (.034, .004), (.031, .006), (.029, -.004)], 'Chrome', ci)
    ring(c, R, [(max(.0295 * np.sin(a), 1e-5), -.010 + .018 * np.cos(a)) for a in np.linspace(np.pi / 2, 0, 7)], 'LensGlass', ci); ring(c, R, [(.0295, -.0125), (.0001, -.0125)], 'LampClear', ci)
# ---- grille: a black field with three heavy bars, stepped ribs behind
one('body', 'Black', [GR], off=-.060, gap=.002, r=.002); wall(GR, .065, 'Cladding')
gx = lambda y: np.interp(y, [.775, .830, 1.0], [.395, .440, .440])
for j, y in enumerate((.824, .887, .950)):
    xm = gx(y) - .002; xs = np.linspace(-xm, xm, 41); q, n = frontpt(np.abs(xs), y); q[:, 0] = xs; put('body', 'SatinDark', *tube(q - [0, 0, .016], .0125, .013, up=np.tile([0, 0, 1.], (41, 1)), n=12, sq=5), mir=False)
for x in np.arange(.0, .43, .054): a, _ = frontpt(x, [.778 if x < .39 else .82, .997]); put('body', 'Cladding', *tube(a - [0, 0, .040], .005, .012, up=np.tile([0, 0, 1.], (2, 1)), n=8, sq=5), mir=x > 0)
Q = roundpoly([(-.3, .775, 0), (.395, .775, .02), (.440, .830, .02), (.440, 1.000, .018), (-.3, 1.0, 0)]); k = Q[:, 0] >= 0; Q = resample(np.concatenate([[[0, .775]], Q[k], [[0, 1.0]]]), 90); q, n = frontpt(Q[:, 0], Q[:, 1]); put('body', 'Cladding', *tube(q + n * .002, .010, .007, up=n, n=8, caps=False, sq=3))
# ---- tail lamps: tall blocks on the corners, three chambers
one('body', 'LampRed', [LR], gap=.004, r=.004, depth=.012, off=.012); one('body', 'LampRedInner', [LR], off=-.024, gap=.004, r=.002); wall(LR, .035, 'LampBlack')
one('body', 'LampBlack', [grow(LR, .007), neg(LR)], gap=.0005, r=.003, off=.004)
Q = resample(roundpoly([(.752, .940, .0), (.752, 1.092, .02), (.872, 1.092, .02), (.872, .940, 0)], .02), 40); q, n = skin(Q[:, 0], Q[:, 1], True); put('body', 'LampRedLit', *tube(q - n * .004, .0085, .005, up=n, n=8, sq=4))
for y, m in ((.905, 'LampRedLit'), (.835, 'LampClear')):
    for u in ((.785, .842) if m == 'LampRedLit' else (.81,)): q, n = skin(np.array([-.020, .020]) * (1 if m == 'LampRedLit' else 2.0) + u, y, True); put('body', m, *tube(q - n * .006, .015 if m == 'LampRedLit' else .020, .004, up=n, n=8, sq=5))
TAG = 'flare'
# ---- wheel arch flares: thick moulded lips, bolted on
def flare(zc, up):
    G, p, nn = flare_grid(zc); sec = SEC_
    P = np.stack(G, 1).reshape(-1, 3); m, k = 72, len(sec); T = quads(m, k); N = fnorm(P, T); T = T if N[np.arange(m) * k + 7][:, 0].mean() > 0 else T[:, ::-1]; solid('Cladding', P, T, None, True, ang=40)
    for i in (0, m - 1): r_ = i * k + np.arange(k); c = P[r_].mean(0); V = np.concatenate([P[r_], [c]]); TT = np.array([(j, j + 1, k) for j in range(k - 1)]); nd = fnorm(V, TT)[k]; w = np.array([0, p[i, 1] - p[i + (1 if i == 0 else -1), 1], 0]); solid('Cladding', V, TT if nd @ w > 0 else TT[:, ::-1])
    for i in np.linspace(5, m - 6, 9).astype(int): q = p[i] + nn[i] * .079; z, y = zc + q[0], .39 + q[1]; bolt([S.side(z, y) + .009, y, z], (1, 0, 0), .0075, .005, 'Steel')
flare(S.ZF, 0); flare(S.ZR, 0)
TAG = 'bumper'
# ---- steel bumpers
fb = cutbar(2.010, .495, .705, .915, 1, [FOGH, SLOT]); smooth('SteelBlack', fb, (0, .47, 1.68), (.95, .73, 2.04), .0105)
hz = 1.885; P2, T2 = lathe([(-.05, .049), (.018, .049), (.020, .046), (.014, .044), (-.008, .030), (-.012, .0001)], 32); ax = unit(np.array([.35, 0, 1.])); R = np.stack([ax, [0, 1., 0], np.cross(ax, [0, 1., 0])], 1); solid('LampChrome', P2 @ R.T + [.660, .600, 1.918], T2); P2, T2 = lathe([(.016, .046), (.022, .030), (.024, .0001)], 32); solid('LensGlass', P2 @ R.T + [.660, .600, 1.918], T2)
for y in (.585, .615): put('body', 'LampChrome', *rbox([.405, y, 1.958], (.196, .018, .012), .004))
rb = cutbar(2.000, .470, .655, .915, -1, [], .42); smooth('SteelBlack', rb, (0, .45, -2.03), (.95, .68, -1.68), .0105)
q = np.stack([np.linspace(.40, .78, 14), np.full(14, .660), np.linspace(-1.955, -1.90, 14)], 1)
for i in range(4): put('body', 'Rubber', *rbox([.62, .6575, -1.862 - .030 * i], (.40 - .04 * i, .007, .012), .003))
for y, z, m in ((.565, -2.003, 'LampRed'),): put('body', m, *rbox([.42, y, -1.9975], (.13, .034, .012), .005))
# recovery eyes, tow hitch
for z0, y0, x0, s in ((2.005, .560, .222, 1),):
    a = np.linspace(-.5 * np.pi, .5 * np.pi, 15); pth = np.concatenate([[[x0, y0 - .034, z0 - .03]], np.stack([np.full(15, x0), y0 + .034 * np.sin(a), z0 + .012 + .040 * np.cos(a)], 1), [[x0, y0 + .034, z0 - .03]]]); put('body', 'HookOrange', *tube(pth, .010, up=(1, 0, 0), n=12))
put('body', 'SteelBlack', *rbox([0, .455, -1.93], (.075, .075, .20), .008), mir=False); put('body', 'Black', *rbox([0, .455, -2.031], (.050, .050, .004), .002), mir=False)
TAG = 'under'
# skid plate, frame, axles, springs underneath
V = []; ys = np.array([[.500, 1.965], [.490, 1.955], [.375, 1.80], [.355, 1.76], [.350, 1.45]]); G = np.stack([np.stack([np.where(np.arange(9) >= 0, x, 0), np.interp(np.linspace(0, 4, 9), range(5), ys[:, 0]), np.interp(np.linspace(0, 4, 9), range(5), ys[:, 1])], 1) for x in np.linspace(-.36, .36, 9)]); P2 = G.reshape(-1, 3); T2 = quads(9, 9); nn = fnorm(P2, T2); T2 = T2 if nn[:, 1].mean() < 0 else T2[:, ::-1]; put('body', 'SatinSilver', P2, T2, None, False)
put('body', 'Black', *rbox([.40, .400, 0], (.075, .12, 3.5), .01)); put('body', 'Black', *rbox([0, .425, -.05], (1.55, .03, 1.45), .01), mir=False); put('body', 'Black', *rbox([.0, .37, .55], (.42, .12, .8), .04), mir=False)
for zc in (S.ZF, S.ZR):
    put('body', 'Black', *tube([(-.62, .39, zc), (-.3, .39, zc), (.3, .39, zc), (.62, .39, zc)], .042, n=14), mir=False); a = np.linspace(0, np.pi, 9); P2, T2 = lathe([(.11 * -np.cos(i), max(.105 * np.sin(i), 1e-4)) for i in a], 20); solid('Black', P2 + [.18, .39, zc], T2, fnorm(P2, T2), False)
    a = np.linspace(0, 10 * np.pi, 80); put('body', 'Steel', *tube(np.stack([.50 + .048 * np.cos(a), .42 + .26 * a / a[-1], zc + .02 + .048 * np.sin(a)], 1), .007, up=(0, 1, 0), n=5))
put('body', 'Steel', *tube([(-.62, .395, -1.70), (-.62, .400, -1.86), (-.62, .385, -1.97)], .028, up=(0, 1, 0), n=16), mir=False); put('body', 'Black', *rbox([-.62, .3855, -1.971], (.036, .036, .004), .002), mir=False)
TAG = 'step'
# ---- side steps
pth = resample(roundpoly3([(.76, .44, .66), (.905, .405, .60), (.905, .405, -.60), (.76, .44, -.66)], .05) if 'roundpoly3' in globals() else np.array([(.76, .43, .655), (.86, .408, .640), (.890, .402, .615), (.900, .400, .57), (.900, .400, -.57), (.890, .402, -.615), (.86, .408, -.640), (.76, .43, -.655)]), 40); put('body', 'SteelBlack', *tube(pth, .030, .022, up=(0, 1, 0), n=16, sq=3))
for z in (.30, -.18): put('body', 'Rubber', *rbox([.900, .4225, z - .03], (.036, .006, .36), .003))
for z in (.40, 0, -.40): put('body', 'Black', *tube([(.42, .42, z), (.89, .405, z)], .018, .014, n=8, sq=4))
TAG = 'lining'
# ---- wheel wells, inside lining
Pi, Ti, li = BASE
for g in (neg(ALLW), lambda P: HOLE(P) - .012, neg(OR(LF, LR, GR))): Pi, Ti, li = cut(f, Pi, Ti, lambda P, g=g: g(P) - .010, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
Pi, Ti = simplify(f, Pi, Ti, .003); Ni = normals(f, Pi); put('body', 'CabinDark', Pi - Ni * .032, Ti[:, ::-1], -Ni)
for zc in (S.ZF, S.ZR):
    g = np.linspace(.26 if zc > 0 else -.12, np.pi + (.12 if zc > 0 else -.20), 48); r = (np.abs(np.cos(g))**2.6 + np.abs(np.sin(g))**2.6)**(-1 / 2.6) * (S.RA + .012); ring_ = lambda x: np.stack([np.full(48, x), .39 + r * np.sin(g), zc + r * np.cos(g)], 1)
    V = np.concatenate([ring_(x) for x in (.54, .62, .75, .83)]); TT = quads(4, 48); nn = fnorm(V, TT); TT = TT if (([0, .39, zc] - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put('body', 'Black', V, TT)
    V = np.concatenate([[[.54, .39, zc]], ring_(.54)]); TT = np.array([(0, i, i + 1) for i in range(1, 48)]); nn = fnorm(V, TT); put('body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
TAG = 'flap'
for zc, w0 in ((S.ZF - .560, .735), (S.ZR - .575, .735)): put('body', 'Rubber', *rbox([w0, .395, zc], (.250, .300, .010), .004, rot('x', .06)))
# ---- mirrors: square, on two-arm brackets
TAG = 'mirror'
Pm, Tm = implicit(mir, (.88, 1.14, .65), (1.12, 1.42, .78), .0095); L0 = np.zeros(len(Pm), bool); face = lambda P: np.maximum(P[:, 2] - .680, .06 * (((np.abs((P[:, 0] - 1.0) / .085))**6 + np.abs((P[:, 1] - 1.285) / .105)**6)**(1 / 6) - 1))
put('DoorL', 'Cladding', *panel(mir, (Pm, Tm, L0), [neg(face)], tol=.0004, gap=.002, r=.002, depth=.006)); put('DoorL', 'MirrorGlass', *panel(mir, (Pm, Tm, L0), [face], tol=.0004, gap=.002, r=.001, off=-.004))
for y in (1.205, 1.335): a, _ = sidept(.665, y); put('DoorL', 'Cladding', *tube([a[0] - [.01, 0, 0], (.88, y + .004, .690), (.94, y + .006, .705)], .013, .010, up=(0, 1, 0), n=10, sq=3))
a, _ = sidept(.665, 1.27); put('DoorL', 'Cladding', *rbox(a[0] + [.002, 0, 0], (.016, .19, .055), .006, rot('z', .10)))
TAG = 'skin'
# ---- door handles, hinges, fuel cap, side marker
for g, z in zip(('DoorL', 'DoorRL'), S.HANDLES):
    zz = z + np.linspace(-.092, .092, 21); t = np.abs(np.linspace(-1, 1, 21)); b0 = sidept(z + .15, .905)[0][0, 0]; pth = np.stack([b0 + .018 - .022 * t**7, np.full(21, .905), zz], 1); put(g, 'Cladding', *tube(pth, .0145, .0075, up=(1, 0, 0), n=14, sq=4))
    q, _ = sidept(z - .112, .905); P2, T2 = lathe([(-.002, .011), (.002, .011), (.003, .009), (.003, .0001)], 20); solid('Steel', P2 + q[0], T2, grp=g)
for g, z in (('body', .7775), ('body', -.108)):
    for y in (.735, 1.075):
        q, _ = sidept(z + .03, y); put('body', 'Cladding', *tube([q[0] + [.010, -.034, -.028], q[0] + [.010, .034, -.028]], .009, up=(0, 0, 1), n=12)); put('body', 'Cladding', *rbox(q[0] + [.004, 0, .008], (.010, .046, .070), .004)); 
        for dz in (0, .028): bolt(q[0] + [.009, 0, dz], (1, 0, 0), .0065, .004)
q, n = sidept(1.70, .955) ; put('body', 'LampAmber', *rbox(sidept(1.655, .945)[0][0] + [.004, 0, 0], (.016, .030, .075), .006, rot('y', -.05)))
TAG = 'rack'
# ---- rain gutters along the roof, roof rack with a light bar
zz = np.linspace(.455, -1.735, 50); xx = []; 
for z in zz: q, n = sidept(z, 1.728); xx.append(q[0, 0])
yy = np.interp(zz, [-1.735, -1., .2, .455], [1.728, 1.738, 1.742, 1.735]); q, n = sidept(zz, yy); put('body', 'Paint', *tube(q + [.004, 0, 0], .010, .006, n=10, sq=3))
Yr, X0, Z0, Z1 = 1.925, .625, .375, -1.690
def rect(x, z0, z1, y, r, n=140): Q = roundpoly([(x, z0), (x, z1), (-x, z1), (-x, z0)], r, 8); Q = resample(np.concatenate([Q, Q[:1]]), n + 1)[:-1]; return np.stack([Q[:, 0], np.full(n, y), Q[:, 1]], 1)
put('body', 'SteelBlack', *tube(rect(X0, Z0, Z1, Yr, .10), .0135, n=10, closed=True), mir=False); put('body', 'SteelBlack', *tube(rect(X0 - .004, Z0 - .004, Z1 + .004, Yr - .068, .10), .0125, n=10, closed=True), mir=False)
for z in np.linspace(Z0 - .12, Z1 + .12, 9): put('body', 'SteelBlack', *tube([(-X0 + .01, Yr - .066, z), (X0 - .01, Yr - .066, z)], .027, .008, n=10, sq=5), mir=False)
for z in np.linspace(Z0 - .10, Z1 + .10, 7): put('body', 'SteelBlack', *tube([(X0 - .002, Yr - .068, z), (X0, Yr, z)], .008, up=(0, 0, 1), n=8))
for x in (-.36, 0, .36):
    for z in (Z0, Z1): put('body', 'SteelBlack', *tube([(x, Yr - .068, z), (x, Yr, z)], .008, up=(0, 0, 1), n=8), mir=False)
for z in (.20, -.42, -1.04, -1.56):
    a, _ = sidept(z, 1.735); put('body', 'SteelBlack', *tube([a[0] + [.012, -.004, 0], a[0] + [.018, .040, 0], (X0 + .012, Yr - .110, z), (X0 - .004, Yr - .068, z)], .022, .007, up=(1, 0, 0), n=10, sq=5)); put('body', 'SteelBlack', *rbox(a[0] + [.012, .002, 0], (.022, .030, .060), .005)); bolt(a[0] + [.022, .002, 0], (1, 0, 0), .008, .006)
bz = Z0 + .034; put('body', 'SteelBlack', *rbox([0, Yr - .028, bz], (.90, .060, .046), .010), mir=False); put('body', 'LampBlack', *rbox([0, Yr - .028, bz + .0215], (.876, .044, .006), .002), mir=False)
for i in range(6): put('body', 'LampChrome', *rbox([.0365 + .073 * i, Yr - .028, bz + .0255], (.062, .036, .004), .0015)); P2, T2 = lathe([(.0, .013), (.004, .009), (.0055, .0001)], 16); solid('LampClear', np.stack([P2[:, 2], P2[:, 1], P2[:, 0]], 1) + [.0365 + .073 * i, Yr - .028, bz + .0275], T2[:, ::-1])
for s in (.41,): put('body', 'SteelBlack', *rbox([s, Yr - .040, bz - .020], (.03, .05, .05), .004))
TAG = 'board'
# two traction boards strapped flat on the rack
def board(cx, cz, y):
    n = 0
    w, L = .290, 1.12; put('body', 'BoardOrange', *rbox([cx, y, cz], (w, .018, L), .008), mir=False)
    for s in (-1, 1): put('body', 'BoardOrange', *rbox([cx + s * (w / 2 - .012), y + .010, cz], (.022, .030, L - .03), .008), mir=False)
    for i in range(13):
        for j in range(4):
            if (i in (3, 9)): continue
            P2, T2 = lathe([(0, .021), (.010, .017), (.012, .012), (.012, .0001)], 6); solid('BoardOrange', np.stack([P2[:, 1], P2[:, 0], P2[:, 2]], 1) + [cx + (j - 1.5) * .060 + .0 * i, y + .008, cz + (i - 6) * .080], T2[:, ::-1], None, False)
    for z in (cz - .24, cz + .24): put('body', 'Rubber', *tube([(cx - w / 2 - .012, y - .012, z), (cx - w / 2 - .006, y + .029, z), (cx, y + .031, z), (cx + w / 2 + .006, y + .029, z), (cx + w / 2 + .012, y - .012, z)], .016, .0025, up=(0, 1, 0), n=8, sq=5), mir=False)
board(-.300, -.62, Yr - .046); board(.020, -.66, Yr - .046)
TAG = 'snorkel'
# ---- snorkel up the right-hand pillar
q, n = sidept([1.02, .93, .84, .76, .66, .56, .485], [1.065, 1.085, 1.13, 1.23, 1.45, 1.66, 1.80]); 
sp = np.array([(.835, 1.045, 1.09), (.862, 1.070, 1.02), (.868, 1.105, .935), (.862, 1.180, .865), (.842, 1.36, .775), (.818, 1.56, .680), (.806, 1.70, .612), (.804, 1.79, .580), (.804, 1.850, .585)]) * [-1, 1, 1]; s = spline(np.arange(9), sp[:, 0]), spline(np.arange(9), sp[:, 1]), spline(np.arange(9), sp[:, 2]); tt = np.linspace(0, 8, 48); pth = np.stack([g(tt) for g in s], 1); put('body', 'Cladding', *tube(pth, np.interp(tt, [0, 1.5, 8], [.050, .034, .030]), np.interp(tt, [0, 1.5, 8], [.024, .026, .028]), up=np.array([1, 0, 0.]), n=16, sq=3.2), mir=False)
put('body', 'Cladding', *rbox([-.804, 1.880, .600], (.082, .110, .085), .020), mir=False)
for i in range(5): put('body', 'Black', *rbox([-.804, 1.848 + .016 * i, .6425], (.062, .007, .004), .0015), mir=False)
for y, z in ((1.42, .752), (1.66, .640)): a, _ = sidept(z - .02, y); put('body', 'Cladding', *rbox([-(a[0, 0] + .012), y, z - .012], (.050, .024, .080), .005, rot('x', -.40)), mir=False)
TAG = 'skin'
# ---- bonnet: catches, washer jets, vents; wipers
for z in (1.52,): q, n = toppt(.700, z); put('body', 'Rubber', *rbox(q[0] + [0, .010, 0], (.075, .016, .030), .006)); put('body', 'Steel', *rbox(q[0] + [.012, .018, 0], (.030, .006, .014), .002))
q, n = toppt(.30, 1.12)
for i in range(5): qq, nn = toppt(.30, 1.10 + .030 * i); put('body', 'Cladding', *rbox(qq[0] + [0, .001, 0], (.170, .010, .013), .003, rot('x', .25)))
def wscr(x, y): x, y = bc(x, y); return cast(np.stack([x, y, 0 * x + 1.6], 1), (0, 0, -1))
TAG = 'wiper'
for x0, x1, y1 in ((.60, .06, 1.245), (-.04, -.58, 1.240)):
    x = np.linspace(x0, x1, 24); y = np.linspace(1.222, y1, 24); q, n = wscr(np.abs(x), y); q[:, 0] = x; n[:, 0] *= np.sign(x); put('body', 'Rubber', *tube(q + n * .006, .003, .008, up=n, n=6), mir=False); put('body', 'SatinDark', *tube(q + n * .016, .006, .004, up=n, n=8, sq=3), mir=False)
    a = np.array([q[2] + [0, -.050, .055], q[5] + n[5] * .045, q[12] + n[12] * .024]); s = np.linspace(0, 1, 12)[:, None]; put('body', 'SatinDark', *tube((1-s)**2 * a[0] + 2 * s * (1-s) * a[1] + s * s * a[2], np.linspace(.010, .006, 12), .005, up=n[2], n=8, sq=3), mir=False)
TAG = 'tailhw'
# ---- tailgate: hinges, handle, spare carrier, high brake lamp, wiper
for y in (.80, 1.16): q, n = backpt(-.625, y); put('body', 'Cladding', *rbox(q[0] + [0, 0, -.010], (.150, .050, .022), .007), mir=False); put('body', 'Cladding', *tube([q[0] + [-.052, -.036, -.014], q[0] + [-.052, .036, -.014]], .013, up=(0, 0, 1), n=12), mir=False); [bolt(q[0] + [dx, 0, -.021], (0, 0, -1), .008, .005, mir=False) for dx in (.0, .040)]
q, n = backpt(.575, .975); put('body', 'Cladding', *rbox(q[0] + [0, 0, -.004], (.075, .150, .016), .007), mir=False); put('body', 'Black', *rbox(q[0] + [0, .012, -.012], (.050, .080, .006), .003), mir=False); put('body', 'Cladding', *rbox(q[0] + [.0, .012, -.021], (.030, .090, .010), .004), mir=False)
TAG = 'carrier'
SP = np.array([0, 1.045, -2.010]); q, n = backpt([0], [1.045])
for a in (np.pi / 2, np.pi * 7 / 6, np.pi * 11 / 6): e_ = np.array([.21 * np.cos(a), 1.045 + .21 * np.sin(a), q[0, 2]]); put('body', 'SteelBlack', *tube([e_, (0.07 * np.cos(a), 1.045 + .07 * np.sin(a), q[0, 2] - .070)], .022, .010, up=(0, 0, 1) if 0 else np.array([-np.sin(a), np.cos(a), 0]), n=10, sq=4), mir=False)
put('body', 'SteelBlack', *tube([(0, 1.045, q[0, 2] + .01), (0, 1.045, q[0, 2] - .09)], .085, up=(0, 1, 0), n=24), mir=False)
TAG = 'skin'
q, n = backpt([0], [1.695]); put('body', 'LampBlack', *rbox(q[0] + [0, 0, -.004], (.30, .034, .024), .008), mir=False); put('body', 'LampRed', *rbox(q[0] + [0, 0, -.015], (.27, .020, .008), .003), mir=False)
TAG = 'wiper'
x = np.linspace(-.36, .10, 16); q, n = backpt(np.abs(x), 1.268 + .02 * (x + .36)); q[:, 0] = x; put('body', 'SatinDark', *tube(q + n * .012 * [0, 1, 1], .006, .007, up=(0, 0, -1), n=8, sq=3), mir=False); put('body', 'SatinDark', *rbox(q[0] + [0, 0, -.012], (.045, .032, .030), .010), mir=False)
TAG = 'plate'
# ---- plates
put('body', 'Cladding', *rbox([0, .602, 2.012], (.33, .168, .012), .006), mir=False); put('body', 'PlateF', *rbox([0, .602, 2.0195], (.305, .152, .003), .0014), mir=False)
put('body', 'Cladding', *rbox([0, .564, -2.002], (.33, .166, .012), .006), mir=False); put('body', 'PlateR', *rbox([0, .564, -2.0095], (.305, .152, .003), .0014), mir=False)
TAG = 'cabin'
# ---- cabin
put('body', 'CabinDark', *rbox([0, .52, -.45], (1.54, .05, 2.6), .02), mir=False)
def seat(cx, cz, w, y0, bench=False):
    g = lambda c, s, r, a=0: (lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((P - c) @ rot('x', a)))
    a = g([cx, y0, cz + .06], (w, .17, .52), .06, -.10); b = g([cx, y0 + .34, cz - .215], (w * .94, .64, .15), .06, -.17); k = lambda P: smin(a(P), b(P), .05); V, TT = implicit(k, (cx - w / 2 - .02, y0 - .14, cz - .42), (cx + w / 2 + .02, y0 + .74, cz + .38), .03, 3); V, TT = simplify(k, V, TT, .0012); put('body', 'Seat', V, TT, normals(k, V, .004), mir=False)
    for hx in ([cx] if not bench else [cx - .40, cx + .40]): V, TT = implicit(g([hx, y0 + .745, cz - .295], (.27, .18, .10), .045, -.12), (hx - .2, y0 + .6, cz - .42), (hx + .2, y0 + .9, cz - .16), .025, 3); hk = g([hx, y0 + .745, cz - .295], (.27, .18, .10), .045, -.12); V, TT = simplify(hk, V, TT, .001); put('body', 'Seat', V, TT, normals(hk, V, .003), mir=False)
seat(.38, .02, .50, .78); seat(-.38, .02, .50, .78); seat(0, -.80, 1.22, .80, True)
dash = lambda P: smax(smax(smax(P[:, 1] - 1.175 + .03 * step(.85, .60, P[:, 2]), .92 - P[:, 1], .05), .545 - P[:, 2] + .2 * (1.1 - P[:, 1]), .05), np.maximum(P[:, 2] - .83, np.abs(P[:, 0]) - .74), .03); Ps, Ts = mesh(dash, (0, .85, .4), (.8, 1.25, .92), .03, 3); put('body', 'CabinDark', Ps, Ts, normals(dash, Ps))
a = np.linspace(0, 2 * np.pi, 40, endpoint=False); R = rot('x', -.42); cc = np.array([.38, 1.12, .43]); put('body', 'Black', *tube(np.stack([.185 * np.cos(a), .185 * np.sin(a), 0 * a], 1) @ R.T + cc, .014, up=R @ [0, 0, 1.], n=8, closed=True), mir=False); put('body', 'Black', *rbox(cc + [0, 0, .012], (.34, .05, .03), .012, R), mir=False); put('body', 'Black', *rbox(cc + [0, -.012, .015], (.13, .12, .045), .02, R), mir=False)
put('body', 'GlossBlack', *rbox([0, 1.20, .585], (.26, .14, .02), .008, rot('x', .12)), mir=False); put('body', 'SteelBlack', *tube([(-.70, 1.13, .52), (-.42, 1.13, .515), (-.16, 1.13, .52)], .012, n=8), mir=False); put('body', 'Black', *rbox([0, 1.60, .50], (.24, .060, .03), .012), mir=False)
n = {}; [n.__setitem__(m, n.get(m, 0) + len(T)) for _, m, _, T, _, _ in PARTS]; print('built', round(time.time() - t0, 1), 's', sum(n.values()), n)
np.save('../w/parts.npy', np.array(PARTS, dtype=object), allow_pickle=True)
