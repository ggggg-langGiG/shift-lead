import sys, time; sys.path.insert(0, '.')
from kit import *; import van_shape as S, wheel as WH
f = S.body; H = float(next((a[2:] for a in sys.argv if a.startswith('h=')), .02))
PARTS = []            # (group, material, P, T, N)
def put(grp, mat, P, T, N=None, mir=True):
    if N is None: N = fnorm(P, T)
    T = np.array(T); fl = (np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]) * N[T].sum(1)).sum(1) < 0; T[fl] = T[fl][:, ::-1]
    if mir: P, T, N = mirror(P, T, N)
    PARTS.append((grp, mat, P, T, N))
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
uF = lambda P: X(P) + .9 * (2.25 - Z(P)); uR = lambda P: X(P) + .9 * (Z(P) + 2.25)
neg = lambda g: (lambda P: -g(P)); AND = lambda *g: (lambda P: np.max([q(P) for q in g], 0)); OR = lambda *g: (lambda P: np.min([q(P) for q in g], 0))
def poly(pts, u, v, r=.03, mask=None):
    Q = roundpoly(pts, r)
    return (lambda P: sdpoly(Q, u(P), v(P))) if mask is None else (lambda P: np.maximum(sdpoly(Q, u(P), v(P)), mask(P)))
FRONT, REAR = (lambda P: 1.3 - Z(P)), (lambda P: Z(P) + 1.5)
# ---- the lines, in side view (z,y)
DLO = poly([(1.065, 1.062, .02), (.270, 1.585, .12), (-.30, 1.622, .5), (-1.0, 1.620, .5), (-1.800, 1.566, .08), (-1.925, 1.34, .12), (-1.895, 1.158, .05), (-1.2, 1.108, .4), (0, 1.076, .4)], Z, Y)
DLOX = lambda P: DLO(P) - .017
DF = poly([(.880, .305, .02), (.880, .55, .1), (.892, .80, .2), (.888, .965, .05), (.845, 1.022, .04), (.725, 1.030, .03), (.722, 1.325, .03), (.262, 1.622, .12), (-.055, 1.648, .02), (-.075, 1.10, .3), (-.066, .60, .5), (-.066, .305, 0)], Z, Y)
DR = poly([(-.0715, .305, 0), (-.0715, .60, .5), (-.0805, 1.10, .3), (-.0605, 1.648, .02), (-.50, 1.654, .3), (-1.045, 1.648, .03), (-1.085, 1.10, .3), (-1.072, .75, .3), (-1.060, .305, .02)], Z, Y)
arch = lambda P: S.rho(Z(P), Y(P))
YC = spline([2.3, 2.0, 1.75, .9, -.8, -1.85, -2.1, -2.3], [.300, .292, .288, .300, .300, .300, .335, .350])
CLAD = lambda P: Y(P) - YC(Z(P))
HOLE = lambda P: np.where(X(P) > .45, S.RA - arch(P), -1.)
he = spline([1.1, 1.4, 1.8, 2.05, 2.2], [.752, .742, .700, .640, .590])
HOODR = lambda P: X(P) - he(Z(P)); HOODF = lambda P: (.792 + .010 * X(P)) - Y(P); COWLL = lambda P: (1.425 - .17 * X(P)**2) - Z(P)
HOOD = AND(HOODR, HOODF, COWLL)
WS = poly([(-.5, 1.090, 0), (.660, 1.072, .06), (.722, 1.105, .05), (.592, 1.606, .07), (-.5, 1.628, 0)], X, Y, mask=lambda P: -.2 - Z(P))
WSX = lambda P: WS(P) - .012
COWL = AND(lambda P: X(P) - .752, neg(COWLL), lambda P: Y(P) - 1.088, lambda P: 1.0 - Z(P))
LF = poly([(.520, .700, .02), (.535, .760, .02), (.80, .812, .25), (1.12, .872, .25), (1.370, .900, .015), (1.30, .845, .06), (1.06, .705, .10), (.80, .652, .10), (.60, .660, .05)], uF, Y, mask=FRONT)
GR = poly([(-.5, .662, 0), (.440, .668, .02), (.478, .700, .02), (.470, .748, .02), (-.5, .757, 0)], X, Y, mask=FRONT)
IN = poly([(-.5, .322, 0), (.470, .322, .04), (.545, .385, .05), (.480, .478, .03), (-.5, .490, 0)], X, Y, mask=FRONT)
FOG = poly([(.735, .345, .03), (.965, .372, .03), (1.075, .530, .02), (.955, .485, .06), (.745, .468, .03)], uF, Y, mask=FRONT)
BF = lambda P: np.maximum(1.725 + .22 * (Y(P) - .46) - Z(P), np.minimum(Y(P) - .792, uF(P) - .70))
TG = poly([(-.5, .592, 0), (.60, .592, .05), (.672, .70, .10), (.700, 1.0, .2), (.668, 1.35, .3), (.605, 1.606, .05), (-.5, 1.622, 0)], X, Y, mask=lambda P: Z(P) - S.RR(Y(P)) - .115)
RW = poly([(-.5, 1.085, 0), (.575, 1.085, .05), (.630, 1.125, .05), (.560, 1.535, .07), (-.5, 1.552, 0)], X, Y, mask=REAR)
LRO = poly([(.4, .795, 0), (.955, .795, .03), (1.005, .93, .15), (.945, 1.15, .4), (.925, 1.50, .03), (.4, 1.50, 0)], uR, Y, mask=REAR)
LR = AND(LRO, neg(TG))
SLOT = poly([(-1.13, 1.0085, .004), (-1.985, 1.0385, .010), (-1.985, 1.0615, .010), (-1.13, 1.0315, .004)], Z, Y, mask=lambda P: .5 - X(P))
BR = lambda P: np.maximum(Z(P) + 1.835 + .20 * (Y(P) - .45), Y(P) - .640)
FQ = roundpoly([(2.5, .1, 0), (2.5, 1.3, 0), (1.38, 1.3, 0), (1.20, 1.036, .02), (.80, 1.036, 0), (.80, .1, 0)])
FEND = lambda P: sdpoly(FQ, Z(P), Y(P))
t0 = time.time(); P, T = mesh(f, *S.BOX, H); lock = np.zeros(len(P), bool)
P, T, lock = cut(f, P, T, lambda P: np.where(X(P) > .5, Y(P) - S.YS(Z(P)), 1.), lock=lock); BASE = (P, T, lock)
pan = lambda clips, **k: panel(f, BASE, clips, **k)
near = lambda c, r: (lambda P: np.linalg.norm(P - np.array(c), axis=1) - r)
# ---- painted panels
put('body', 'Paint', *pan([HOODR, HOODF, COWLL, neg(LF)]))
put('body', 'Paint', *pan([FEND, neg(DF), neg(HOOD), neg(COWL), neg(CLAD), neg(BF), neg(LF), HOLE]))
put('body', 'Paint', *pan([BF, neg(HOOD), neg(CLAD), neg(LF), neg(GR), neg(IN), neg(FOG), HOLE]))
def one(grp, mat, clips, both=True, **k): put(grp, mat, *pan(clips, **k), mir=both)
for g, D in (('DoorL', DF), ('DoorRL', DR)): one(g, 'Paint', [D, neg(DLOX)])
one('body', 'Paint', [neg(DF), neg(DR), neg(FEND), neg(DLOX), neg(WSX), neg(COWL), neg(TG), neg(LR), neg(BR), neg(CLAD), neg(HOOD), neg(SLOT), HOLE])
one('body', 'Paint', [BR, neg(TG), neg(CLAD), neg(LR), HOLE])
one('body', 'Paint', [TG, lambda P: RW(P) * -1 + .012])
# ---- black plastic round the bottom
one('body', 'Cladding', [CLAD, HOLE], off=.003, r=.004, gap=.003)
one('body', 'Cladding', [COWL], off=-.006)
# ---- glass and its black trim
zq0 = lambda P: .748 - Z(P); zf = lambda P: np.maximum(-.030 - Z(P), Z(P) - .700); zr = lambda P: np.maximum(Z(P) + .110, -1.030 - .05 * (Y(P) - 1.1) - Z(P)); zq = lambda P: Z(P) + 1.128 + .05 * (Y(P) - 1.1)
for g, D, zz in (('DoorL', DF, zf), ('DoorRL', DR, zr)):
    one(g, 'GlassDark' if g == 'DoorRL' else 'Glass', [DLO, zz], off=-.005, gap=.001, r=.001); one(g, 'GlossBlack', [D, DLOX, neg(AND(DLO, zz))], gap=.002, r=.002, off=-.0005, depth=.010)
one('body', 'Glass', [DLO, zq0], off=-.005, gap=.001, r=.001); one('body', 'GlassDark', [DLO, zq], off=-.005, gap=.001, r=.001)
one('body', 'GlossBlack', [DLOX, neg(DF), neg(DR), neg(AND(DLO, zq)), neg(AND(DLO, zq0))], gap=.002, r=.002, off=-.0005, depth=.010)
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
    dd = np.stack([np.sin(a), 0 * a, s * np.cos(a)], 1); o = np.zeros((m, k, 3)); o[..., 1] = ys[:, None]; o[..., 2] = s * 1.55; D = np.broadcast_to(dd, (m, k, 3)); p = (o + D * 1.1).reshape(-1, 3); D = -D.reshape(-1, 3)
    for _ in range(40): p = p + np.maximum(f(p) * .8, -.01)[:, None] * D
    v = (uR if back else uF)(p).reshape(m, k); p = p.reshape(m, k, 3); out = [[np.interp(us[i], v[i], p[i, :, j]) for j in range(3)] for i in range(m)]
    q = project(f, np.array(out), 2); return q, normals(f, q)
frontpt = lambda x, y: cast(np.stack([np.atleast_1d(x), np.broadcast_to(y, np.shape(np.atleast_1d(x))), np.full(np.shape(np.atleast_1d(x)), 2.6)], 1), (0, 0, -1))
backpt = lambda x, y: cast(np.stack([np.atleast_1d(x), np.broadcast_to(y, np.shape(np.atleast_1d(x))), np.full(np.shape(np.atleast_1d(x)), -2.6)], 1), (0, 0, 1))
sidept = lambda z, y: cast(np.stack([np.full(np.shape(np.atleast_1d(z)), 1.2), np.broadcast_to(y, np.shape(np.atleast_1d(z))), np.atleast_1d(z)], 1), (-1, 0, 0))
toppt = lambda x, z: cast(np.stack([np.atleast_1d(x), np.full(np.shape(np.atleast_1d(x)), 2.), np.broadcast_to(z, np.shape(np.atleast_1d(x)))], 1), (0, -1, 0))
# ---- head lamps: clear cover, dark bucket, two round units, a hooked light strip, amber corner
def wall(G, d, grp='body', mat='Black', gap=.004):
    P1, T1, N1 = pan([G], gap=gap, r=.001, depth=d); k = (N1[T1].mean(1) * normals(f, P1[T1].mean(1))).sum(1) < .3; put(grp, mat, P1, T1[k][:, ::-1], -N1)
one('body', 'LampGlass', [LF], gap=.003, r=.0015, depth=.008); one('body', 'LampBlack', [LF], off=-.055, gap=.004, r=.002); wall(LF, .065, mat='LampBlack')
def lamp_strip(u, y, mat, off, w, h, back=False, sq=3, n=50):
    L = np.r_[0, np.cumsum(np.hypot(np.diff(u), np.diff(y)))]; s = np.linspace(0, L[-1], n); from_ = np.array(roundpoly([(a, b, .03 if 0 < i < len(u) - 1 else 0) for i, (a, b) in enumerate(zip(u, y))] + [(u[-1] + 5, y[-1], 0), (u[-1] + 5, y[-1] + 5, 0), (u[0] - 5, y[0] + 5, 0)]))
    Q = from_[:next(i for i, q in enumerate(from_) if np.hypot(q[0] - u[-1], q[1] - y[-1]) < 1e-9) + 1] if any(np.hypot(q[0] - u[-1], q[1] - y[-1]) < 1e-9 for q in from_) else np.stack([u, y], 1)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; s = np.linspace(0, L[-1], n); q, nn = skin(0, np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1]), back)
    put('body', mat, *tube(q - nn * off, w, h, up=nn, n=8, sq=sq))
lamp_strip([.565, .80, 1.05, 1.300], [.750, .797, .843, .880], 'LampWhite', .015, .0048, .004)
lamp_strip([.575, .78, 1.02], [.677, .668, .706], 'SatinSilver', .017, .0035, .004)
q, n = skin(0, [.735, .955], [.727, .766])
t48 = np.linspace(0, 2 * np.pi, 48, endpoint=False); ci = lambda r: np.stack([np.cos(t48) * r, np.sin(t48) * r], 1)
def ring(c, R, secs, mat, k=1., mir=True):
    V = np.concatenate([np.column_stack([ci(a) * k, np.full(48, b)]) for a, b in secs]); TT = quads(len(secs), 48, False, True); P2 = V @ R.T + c; nn = fnorm(P2, TT); put('body', mat, P2, TT if (nn @ R[:, 2]).mean() > 0 else TT[:, ::-1], mir=mir)
def unit_at(c, R, r):
    ring(c, R, [(r * 1.0, -.02), (r * 1.0, .010), (r * .95, .013), (r * .90, .009)], 'Chrome'); ring(c, R, [(r * a, -.030 + .039 * a**2) for a in (.90, .80, .70, .60, .5)], 'LampClear'); ring(c, R, [(r * .52, -.02), (r * .52, -.004), (r * .47, -.002)], 'SatinDark')
    ring(c, R, [(max(r * .47 * np.sin(a), 1e-5), -.004 + r * .34 * np.cos(a)) for a in np.linspace(np.pi / 2, 0, 8)], 'LensGlass'); ring(c, R, [(r * .47, -.0085), (.0001, -.0085)], 'LampWhite')
for i, r in ((0, .044), (1, .040)):
    d = unit(np.array([.25 + .22 * i, 0, 1.])); R = np.stack([np.cross([0, 1, 0], d), [0, 1, 0], d], 1); unit_at(q[i] - n[i] * .042, R, r)
q, n = skin(0, np.linspace(1.085, 1.225, 10), np.linspace(.800, .845, 10)); put('body', 'Amber', *tube(q - n * .030, np.linspace(.024, .012, 10), .005, up=n, n=10, sq=4))
# ---- upper grille: a slim slot with two bright wings that run into the lamps
one('body', 'Black', [GR], off=-.050, gap=.002, r=.002); wall(GR, .055, mat='GlossBlack')
for y0, bend, w, m in ((.690, -.004, .0070, 'Chrome'), (.728, .003, .0070, 'Chrome')):
    xs = np.linspace(-.466, .466, 61); q, n = frontpt(np.abs(xs), y0 + bend * (xs / .45)**2); q[:, 0] = xs; n[:, 0] *= np.sign(xs); put('body', m, *tube(q - n * .006, w, .006, up=n, n=10, sq=3), mir=False)
for x in np.arange(0, .45, .030): a, na = frontpt([x, x], [.668, .752]); put('body', 'SatinDark', *tube(a - na * .024, .003, .008, up=np.tile([0, 0, 1.], (2, 1)), n=8, sq=4), mir=x > 0)
# ---- lower intake: hex mesh behind one body-dark bar, fog lamps in their corners
one('body', 'Black', [IN], off=-.060, gap=.002, r=.002); wall(IN, .065, mat='GlossBlack')
for y in np.linspace(.340, .470, 6):
    xm = np.interp(y, [.322, .385, .478], [.500, .542, .482]) - .004; xs = np.linspace(-xm, xm, 41); q, n = frontpt(np.abs(xs), y); q[:, 0] = xs; put('body', 'GlossBlack', *tube(q - n * .022 * [0, 0, 1], .0035, .010, up=np.tile([0, 0, 1.], (41, 1)), n=8, sq=4), mir=False)
for j, y in enumerate(np.linspace(.340, .470, 6)[:-1]):
    xm = np.interp(y + .013, [.322, .385, .478], [.500, .542, .482]) - .02
    for x in np.arange(.022 * (j % 2), xm, .044): a, na = frontpt([x, x], [y + .002, y + .024]); put('body', 'SatinDark', *tube(a - na * .026, .0025, .008, up=np.tile([0, 0, 1.], (2, 1)), n=6, sq=4), mir=x > 0)
one('body', 'GlossBlack', [FOG], off=-.036, gap=.002, r=.002); wall(FOG, .042, mat='GlossBlack')
q, n = skin(0, [.840], [.415]); d = unit(n[0] + [0, 0, .5]); R = np.stack([unit(np.cross([0, 1, 0], d)), np.cross(d, unit(np.cross([0, 1, 0], d))), d], 1); c = q[0] - n[0] * .020
ring(c, R, [(.040, -.02), (.040, .004), (.037, .007), (.034, .003), (.026, -.010)], 'Chrome'); ring(c, R, [(.0345, .001), (.022, .006), (.0001, .008)], 'LensGlass'); ring(c, R, [(.026, -.010), (.0001, -.010)], 'LampClear')
lamp_strip([.775, .955, 1.050], [.357, .379, .510], 'Chrome', .004, .0045, .004)
# ---- tail lamps: tall columns beside the hatch glass
one('body', 'LampRed', [LR], gap=.004, r=.002, depth=.012); one('body', 'LampRedInner', [LR], off=-.040, gap=.004, r=.002); wall(LR, .050, mat='LampRedInner', gap=.003)
def tl(us, ys, mat, off, w, h, sq=4): q, n = skin(0, us, ys, True); put('body', mat, *tube(q - n * off, w, h, up=n, n=8, sq=sq))
yy = np.linspace(.965, 1.465, 40); tl(np.interp(yy, [.95, 1.15, 1.30, 1.48], [.945, .910, .893, .890]), yy, 'LampRedLit', .016, .0085, .005)
yy = np.linspace(.960, 1.12, 12); tl(np.interp(yy, [.95, 1.12], [.860, .860]), yy, 'LampRedLit', .020, .030, .004)
tl(np.linspace(.795, .950, 14), np.full(14, .905), 'LampClear', .018, .024, .004); tl(np.linspace(.795, .935, 14), np.full(14, .840), 'Amber', .018, .022, .004)
tl(np.linspace(.64, .90, 16), np.linspace(.470, .478, 16), 'LampRedInner', -.001, .013, .004); tl(np.linspace(.642, .898, 16), np.linspace(.470, .478, 16), 'LampRed', -.003, .012, .004)
# ---- the sliding doors' rail slots
one('body', 'Black', [SLOT], off=-.020, gap=.001, r=.001); wall(SLOT, .024, mat='CabinDark', gap=.002)
zz = np.linspace(-1.135, -1.97, 40); q, n = sidept(zz, np.interp(zz, [-1.985, -1.13], [1.050, 1.020])); put('body', 'SatinSilver', *tube(q - n * .013, .0035, .005, up=n, n=8, sq=4))
# ---- fuel flap (driver's side only)
def ringpanel(Q, u, v, w, mask):
    g = lambda P: sdpoly(Q, u(P), v(P)); one('body', 'Black', [lambda P: np.maximum(g(P), mask(P)), lambda P: -g(P) - w], both=False, off=.0006, gap=.0, r=.0002, depth=.0004)
FL = roundpoly([(-1.735, .790, .03), (-1.735, .930, .03), (-1.885, .935, .03), (-1.885, .790, .03)]) if 0 else None
# ---- mirrors
MC = np.array([.990, 1.128, .800])
def mir(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; u = (x - MC[0]) / .108; v = (y - MC[1] - .010 * u) / (.080 + .010 * u); w = (z - (MC[2] - .030 * u)) / .080
    wz = np.where(w > 0, w / 1.05, w / .42); return .05 * ((np.abs(u)**2.8 + np.abs(v)**2.7 + np.abs(wz)**np.where(w > 0, 2.0, 4))**(1 / 2.8) - 1)
Pm, Tm = implicit(mir, (.86, 1.02, .71), (1.12, 1.24, .92), .010); L0 = np.zeros(len(Pm), bool)
def mp(clips, mat, **k): put('DoorL', mat, *panel(mir, (Pm, Tm, L0), clips, **k))
lip = lambda P: 1.082 + .06 * (P[:, 0] - .93) - P[:, 1]; bk = lambda P: P[:, 2] - (MC[2] - .0215 - .278 * (P[:, 0] - MC[0])); face = lambda P: np.maximum(bk(P), ((np.abs((P[:, 0] - MC[0]) / .093)**3.2 + np.abs((P[:, 1] - MC[1]) / .067)**3.2)**(1 / 3.2) - 1) * .06)
sig = lambda P: np.maximum(np.abs(P[:, 1] - 1.150 - .05 * (P[:, 0] - .99)) - .007, np.maximum(1.00 - P[:, 0], MC[2] + .012 - P[:, 2]))
mp([lip, neg(face), neg(sig)], 'Paint', gap=.003, r=.002, depth=.008); mp([sig], 'Amber', gap=.002, r=.001, depth=.006); mp([neg(lip), neg(face)], 'GlossBlack', gap=.003, r=.002, depth=.008); mp([face], 'MirrorGlass', gap=.002, r=.001, off=-.006); mp([face], 'Black', gap=.0, r=.001, off=-.010)
q, n = sidept([.790], 1.000); put('DoorL', 'GlossBlack', *tube([q[0] - n[0] * .012, q[0] + [.030, .018, .002], [.945, 1.062, .802]], [.034, .026, .026], [.017, .013, .014], up=(0, 1, 0), n=14, sq=3))
# ---- door handles: painted bars over the scoops, lock barrel on the front one
for g, z in zip(('DoorL', 'DoorRL'), S.HANDLES):
    zz = z + np.linspace(-.092, .092, 21); base = np.interp(zz, [z - .10, z + .10], [sidept([z - .10], S.HY)[0][0, 0], sidept([z + .10], S.HY)[0][0, 0]])
    t = np.abs(np.linspace(-1, 1, 21)); lift = .021 - .021 * t**5; put(g, 'Paint', *tube(np.stack([base + lift, np.full(21, S.HY), zz], 1), .0150 - .003 * t**4, .0070, up=(1, 0, 0), n=14, sq=3.2))
# ---- roof rails, fin, small lip over the hatch, wipers
xr = lambda z: np.interp(z, [-1.75, -.8, .05], [.548, .588, .575])
zz = np.linspace(.02, -1.72, 40); q, n = toppt(xr(zz), zz); t = np.minimum(np.arange(40) / 2., (39 - np.arange(40)) / 2.); put('body', 'GlossBlack', *tube(q + [0, 1, 0] * (.004 + .022 * step(0, 1, t))[:, None], .010, .008, n=12, sq=3))
for z in (-.03, -.85, -1.67): q, n = toppt([xr(z)], [z]); put('body', 'GlossBlack', *rbox(q[0] + [0, .008, 0], (.018, .030, .09), .006))
sec = []; yb = toppt([0.], [-1.68])[0][0, 1] - .004
for a in np.linspace(0, 1, 16):
    zf_ = -1.60 - .125 * a; zb = -1.765 + .02 * a; w = .026 * (1 - a**1.5 * .9); y = yb + .062 * a; c = np.linspace(0, 1, 9); zz = zf_ + (zb - zf_) * c; hw = w * np.sqrt(np.clip(c * 2.2, 0, 1)) * (1 - .25 * c**4)
    sec.append(np.concatenate([np.stack([hw, np.full(9, y), zz], 1), np.stack([-hw[::-1], np.full(9, y), zz[::-1]], 1)]))
V = np.concatenate(sec); TT = quads(16, 18, False, True); top = np.arange(15 * 18, 16 * 18); cc = len(V); V = np.concatenate([V, [V[top].mean(0)]]); TT = np.concatenate([TT, [(cc, a, b) for a, b in zip(top, np.roll(top, -1))]]); put('body', 'Paint', *orient(V, TT), mir=False)
rfy = lambda P: S.RF(P[:, 2]) - .125 * P[:, 0]**2
sp = lambda P: smax(smax(smax(P[:, 1] - (rfy(P) + .006 + .022 * step(-1.80, -2.13, P[:, 2])), (rfy(P) - .030) - P[:, 1], .008), np.maximum(-2.128 + .16 * P[:, 0]**2 - P[:, 2], P[:, 2] + 1.94), .016), np.abs(P[:, 0]) - .575 + .30 * (-1.9 - P[:, 2]), .03)
Ps, Ts = mesh(sp, (0, 1.52, -2.17), (.62, 1.72, -1.90), .010, 4); put('body', 'Paint', Ps, Ts, normals(sp, Ps))
q = np.stack([np.linspace(-.15, .15, 9), np.full(9, 1.634), np.full(9, -2.124)], 1); put('body', 'LampRedInner', *tube(q, .006, .006, n=8, sq=4), mir=False)
def ws(x, y): q, n = cast(np.stack([x, y, np.full(len(x), 1.9)], 1), (0, 0, -1)); return q, n
for x0, x1, y1 in ((.63, -.01, 1.150), (-.05, -.60, 1.130)):
    x = np.linspace(x0, x1, 24); y = np.linspace(1.105, y1, 24); q, n = ws(np.abs(x), y); q[:, 0] = x; n[:, 0] *= np.sign(x); put('body', 'Black', *tube(q + n * .008, .003, .008, up=n, n=6), mir=False); put('body', 'SatinDark', *tube(q + n * .018, .007, .004, up=n, n=8, sq=3), mir=False)
    a = np.array([q[0] + n[0] * .010 + [.0, -.030, .055], q[2] + n[2] * .035, q[12] + n[12] * .026]); s = np.linspace(0, 1, 12)[:, None]; put('body', 'SatinDark', *tube((1-s)**2 * a[0] + 2 * s * (1-s) * a[1] + s * s * a[2], np.linspace(.010, .006, 12), .005, up=n[2], n=8, sq=3), mir=False)
x = np.linspace(.0, .37, 16); q, n = backpt(x, 1.125 + .015 * x); put('body', 'SatinDark', *tube(q + n * .012, .007, .008, up=n, n=8, sq=3), mir=False); put('body', 'SatinDark', *rbox(q[0] + n[0] * .012, (.05, .034, .034), .012), mir=False)
# ---- plates, chrome bar over the rear one, pipe
q, n = frontpt([0], [.575]); zf0 = frontpt([0, 0], [.505, .645])[0][:, 2].max(); put('body', 'Cladding', *rbox([0, .575, zf0 + .004], (.33, .170, .016), .008), mir=False); put('body', 'PlateF', *rbox([0, .575, zf0 + .0135], (.305, .152, .003), .0014), mir=False)
q, n = backpt([0, 0], [.735, .885]); th = np.arctan2(q[1, 2] - q[0, 2], .15); R = rot('x', th); c = q.mean(0); put('body', 'Cladding', *rbox(c - [0, 0, .002], (.36, .195, .014), .006, R), mir=False); put('body', 'PlateR', *rbox(c - [0, 0, .0105], (.305, .152, .003), .0014, R), mir=False)
xs = np.linspace(-.50, .50, 41); q, n = backpt(np.abs(xs), .950); q[:, 0] = xs; n[:, 0] *= np.sign(xs); put('body', 'Chrome', *tube(q + n * .004, .0125 - .006 * np.abs(xs / .5)**6, .010, up=n, n=12, sq=3), mir=False)
P2, T2 = lathe([(-.16, .024), (.045, .0235), (.046, .0255), (.045, .0275), (-.16, .0265)], 28); P2 = np.stack([P2[:, 2], P2[:, 1], -P2[:, 0]], 1); put('body', 'Steel', P2 @ rot('x', -.12).T + [-.55, .262, -2.17], T2, mir=False)
# ---- cabin: three rows, child seat, dash, wheel
put('body', 'CabinDark', *rbox([0, .33, -.45], (1.56, .05, 3.2), .02), mir=False)
G_ = lambda c, s, r, ang=0: (lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((P - c) @ rot('x', ang)))
def seat(cx, cz, w, heads=(0,), grp='body', y=0.):
    a = G_([cx, .60 + y, cz + .06], (w, .17, .52), .06, -.12); b = G_([cx, .93 + y, cz - .225], (w * .94, .62, .15), .06, -.20); k = lambda P: smin(a(P), b(P), .05); V, TT = implicit(k, (cx - w / 2 - .02, .46 + y, cz - .43), (cx + w / 2 + .02, 1.30 + y, cz + .4), .03, 3); put(grp, 'Seat', V, TT, normals(k, V, .004), mir=False)
    for hx in heads: V, TT = implicit(G_([cx + hx, 1.325 + y, cz - .315], (.26, .18, .10), .045, -.15), (cx + hx - .2, 1.19 + y, cz - .43), (cx + hx + .2, 1.46 + y, cz - .18), .025, 3); put(grp, 'Seat', V, TT, mir=False)
seat(.40, .22, .52); seat(-.40, .22, .52); seat(.40, -.66, .50); seat(-.40, -.66, .50); seat(0, -1.50, 1.16, (-.36, .36), y=.04)
cx, cz = .42, -.60                 # child seat, forward facing: shell with side wings, pad, harness
sh = lambda P: smin(smin(G_([cx, .755, cz + .06], (.42, .16, .40), .06, -.18)(P), G_([cx, 1.02, cz - .115], (.40, .56, .09), .04, -.16)(P), .06), np.minimum(G_([cx - .185, 1.10, cz - .055], (.055, .36, .20), .026, -.16)(P), G_([cx + .185, 1.10, cz - .055], (.055, .36, .20), .026, -.16)(P)), .04)
V, TT = implicit(sh, (cx - .26, .62, cz - .28), (cx + .26, 1.36, cz + .32), .022, 3); put('body', 'ChildSeat', V, TT, normals(sh, V, .004), mir=False)
pad = lambda P: smin(G_([cx, .845, cz + .06], (.29, .06, .33), .028, -.18)(P), G_([cx, 1.06, cz - .055], (.29, .46, .06), .028, -.16)(P), .05); V, TT = implicit(pad, (cx - .17, .78, cz - .20), (cx + .17, 1.32, cz + .26), .020, 3); put('body', 'ChildPad', V, TT, normals(pad, V, .004), mir=False)
for s in (-1, 1): put('body', 'Black', *tube([[cx + s * .055, 1.24, cz - .055], [cx + s * .05, 1.08, cz - .005], [cx + s * .03, .93, cz + .045], [cx, .885, cz + .085]], .014, .004, up=(0, 0, 1), n=8, sq=4), mir=False)
put('body', 'LampRedInner', *rbox([cx, .892, cz + .088], (.05, .045, .02), .008), mir=False)
dash = lambda P: smax(smax(smax(P[:, 1] - (1.045 - .06 * P[:, 0]**2 - .07 * step(1.0, .74, P[:, 2])), .72 - P[:, 1], .06), .74 - P[:, 2] + .3 * (.95 - P[:, 1]), .08), np.maximum(P[:, 2] - 1.24, np.abs(P[:, 0]) - .73), .04)
Ps, Ts = mesh(dash, (0, .66, .55), (.8, 1.12, 1.32), .035, 3); put('body', 'CabinDark', Ps, Ts, normals(dash, Ps))
a = np.linspace(0, 2 * np.pi, 40, endpoint=False); R = rot('x', -.50); ringp = np.stack([.185 * np.cos(a), .185 * np.sin(a), 0 * a], 1) @ R.T + [.40, 1.000, .635]; put('body', 'Black', *tube(ringp, .015, up=R @ [0, 0, 1.], n=8, closed=True), mir=False); put('body', 'Black', *rbox([.40, 1.000, .650], (.34, .05, .03), .012, R), mir=False); put('body', 'Black', *rbox([.40, .985, .650], (.13, .12, .045), .02, R), mir=False)
put('body', 'GlossBlack', *rbox([0, 1.075, .86], (.26, .15, .02), .008, rot('x', .15)), mir=False); put('body', 'Black', *rbox([0, 1.525, .46], (.24, .065, .03), .012), mir=False)
# ---- family life: sunshade behind the third side window, ding in the sliding door, cat sticker on the hatch glass
SHD = poly([(-1.205, 1.150, .05), (-1.205, 1.520, .06), (-1.745, 1.500, .06), (-1.800, 1.200, .05)], Z, Y, mask=lambda P: .4 - X(P)); inn = lambda P: SHD(P) + .012
one('body', 'Shade', [inn], both=False, off=-.030, gap=0, r=.0005, depth=.002); one('body', 'ShadeTrim', [SHD, neg(inn)], both=False, off=-.028, gap=0, r=.002, depth=.006)
sunp = roundpoly([(-1.50 + (.088 if i % 2 else .135) * np.sin(np.pi * i / 12), 1.350 + (.088 if i % 2 else .135) * np.cos(np.pi * i / 12), .008) for i in range(24)]); one('body', 'ShadeTrim', [lambda P: np.maximum(sdpoly(sunp, Z(P), Y(P)), .4 - X(P))], both=False, off=-.0285, gap=0, r=.0004, depth=.001)   # a sun printed on it
for z, y in ((-1.255, 1.475), (-1.700, 1.462), (-1.255, 1.195), (-1.735, 1.235)): q, n = sidept([z], y); d = n[0]; R = np.stack([unit(np.cross([0, 1, 0], d)), np.cross(d, unit(np.cross([0, 1, 0], d))), d], 1); ring(q[0] - d * .024, R, [(.0165, .016), (.013, .010), (.006, .006), (.0055, -.004), (.0001, -.005)], 'LampClear', mir=False)
DC, DS, DA = sidept([-.66], .705)[0][0], np.array([1., .042, .030]), .0085
def ding(g, m, P, T, N):
    if g != 'DoorRL' or m != 'Paint': return P, N
    d = (P - DC) / [.2, DS[1], DS[2]]; w = DA * np.exp(-(d * d).sum(1)) * (P[:, 0] > 0); g_ = -2 * w[:, None] * d / [.2, DS[1], DS[2]]; return P - N * w[:, None], unit(N + g_ - (g_ * N).sum(1)[:, None] * N)
PARTS = [(g, m, *(lambda r: (r[0], T, r[1]))(ding(g, m, P, T, N))) for g, m, P, T, N in PARTS]
def bez(*k, n=10):
    out = []
    for a, b, c, d in k: t = np.linspace(0, 1, n, endpoint=False)[:, None]; a, b, c, d = map(np.array, (a, b, c, d)); out.append((1-t)**3 * a + 3 * t * (1-t)**2 * b + 3 * t * t * (1-t) * c + t**3 * d)
    return np.concatenate(out)
# the cat, seen from behind, sitting, tail curling round; a fish bone cut out of its back (units: cm, about 15 tall)
ell = lambda P, c, a, b: (np.hypot((np.abs(P[:, 0]) - c[0]) / a, (P[:, 1] - c[1]) / b) - 1) * min(a, b)
ear = roundpoly([(.55, 11.0, .2), (2.62, 13.7, .22), (2.62, 9.9, .2)])
def bodyc(P):
    h_ = np.minimum(ell(P, (0, 9.75), 2.45, 2.05), sdpoly(ear, np.abs(P[:, 0]), P[:, 1])); t_ = smin(ell(P, (0, 4.6), 2.55, 4.3), ell(P, (1.75, 2.05), 2.45, 2.35), 1.4); return np.maximum(smin(h_, t_, .9), -P[:, 1])
def seg(pts, r):
    p = np.array(pts, float); r = np.broadcast_to(r, len(p)).astype(float)
    def g(P):
        d = np.full(len(P), 1e9)
        for a, b, ra, rb in zip(p[:-1], p[1:], r[:-1], r[1:]): e = b - a; t = np.clip((P[:, :2] - a) @ e / (e @ e), 0, 1); d = np.minimum(d, np.hypot(*(P[:, :2] - a - t[:, None] * e).T) - (ra + (rb - ra) * t))
        return d
    return g
tail = seg(bez([(3.2, .9), (6.2, .2), (7.6, 1.6), (6.6, 3.6)], [(6.6, 3.6), (5.9, 5.0), (7.0, 6.2), (8.1, 5.6)], n=9), np.linspace(.85, .5, 18))
bone = [seg([(0, 1.9), (0, 6.1)], .20)] + [seg([(-w, y + .45), (0, y), (w, y + .45)], .19) for w, y in ((.85, 2.75), (1.25, 3.55), (1.45, 4.35), (1.35, 5.15))] + [lambda P: sdpoly(roundpoly([(-1.15, .75, .1), (0, 1.35, .2), (1.15, .75, .1), (.35, 2.15, .3), (-.35, 2.15, .3)]), P[:, 0], P[:, 1])]
hd = lambda P: np.maximum(sdpoly(roundpoly([(-1.25, 6.0, .3), (1.25, 6.0, .3), (.95, 7.2, .5), (0, 8.0, .3), (-.95, 7.2, .5)]), P[:, 0], P[:, 1]), .26 - np.hypot(P[:, 0] - .5, P[:, 1] - 6.75)); bn = lambda P: np.min([g(P) for g in bone] + [hd(P)], 0)
cat = lambda P: np.maximum(np.minimum(bodyc(P), tail(P)), -bn(P)); hc = .17
U, V_ = np.meshgrid(np.arange(-5, 9.2, hc), np.arange(-.6, 14.6, hc), indexing='ij'); Pc = np.stack([U.ravel(), V_.ravel(), 0 * U.ravel()], 1); Tc = quads(*U.shape); flat = lambda P: P[:, 2]
Pc, Tc, _ = cut(flat, Pc, Tc, cat, 'neg', snap=.25); Pc, Tc = compact(Pc, Tc); k = .0102; x0, y0 = -.455, 1.125           # low corner of the hatch glass
q, n = backpt(np.abs(x0 - Pc[:, 0] * k), y0 + Pc[:, 1] * k); q[:, 0] = x0 - Pc[:, 0] * k; n[:, 0] = -n[:, 0]; nf = fnorm(q, Tc); put('body', 'DecalWhite', q - n * .0025, Tc if (nf[:, 2]).mean() < 0 else Tc[:, ::-1], n, mir=False)
# ---- dark lining inside the skin, wheel wells
Pi, Ti, li = BASE
for g in (neg(DLO), neg(WS), neg(RW), lambda P: HOLE(P) - .012 + .024, neg(OR(LF, LR, GR, IN, FOG, SLOT))): Pi, Ti, li = cut(f, Pi, Ti, lambda P, g=g: g(P) - .010, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
Ni = normals(f, Pi); put('body', 'CabinDark', Pi - Ni * .024, Ti, Ni); put('body', 'CabinDark', Pi - Ni * .026, Ti[:, ::-1], -Ni)
for zc in (S.ZF, S.ZR):
    a = np.linspace(-.42, np.pi + .42, 40); pr = []
    for x in (.52, .62, .76, .880): yy, zz = S.YW + .378 * np.sin(a), zc + .378 * np.cos(a); pr.append(np.stack([np.minimum(x, S.side(zz, np.maximum(yy, S.BT(zz) + .03)) - .02 - .10 * np.clip(.30 - yy, 0, 1)), yy, zz], 1))
    V = np.concatenate(pr); TT = quads(4, 40); nn = fnorm(V, TT); c = np.array([0, S.YW, zc]); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put('body', 'Black', V, TT)
    V = np.concatenate([[[.52, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, 40)]); nn = fnorm(V, TT); put('body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
print('all', round(time.time() - t0, 1), sum(len(p[3]) for p in PARTS)); np.save('parts.npy', np.array(PARTS, dtype=object), allow_pickle=True)
W = WH.wheel(); C = WH.caliper(); np.save('wheel.npy', np.array([(m, *x) for m, l in W.items() for x in l], dtype=object), allow_pickle=True); np.save('caliper.npy', np.array([C[0], C[1]], dtype=object), allow_pickle=True)
