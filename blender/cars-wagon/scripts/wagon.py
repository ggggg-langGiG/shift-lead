"""Builds every detailed part of the wagon and saves them (parts.npy, wheel.npy, caliper.npy). wagon.py h=.03 for a quick one."""
import sys, time, bpy; sys.path.insert(0, '.')
from kit import *; import wagon_shape as S, wheel as WH
f = S.body; H = float(next((a[2:] for a in sys.argv if a.startswith('h=')), .02))
PARTS = []; TAGS = []; TAG = ''; FR = {}
def put(grp, mat, P, T, N=None, mir=True):
    if N is None: N = fnorm(P, T)
    if mir: P, T, N = mirror(P, T, N)
    PARTS.append((grp, mat, P, T, N)); TAGS.append(TAG)
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
uF = lambda P: X(P) + .9 * (2.16 - Z(P)); uR = lambda P: X(P) + .9 * (Z(P) + 2.25)
neg = lambda g: (lambda P: -g(P)); AND = lambda *g: (lambda P: np.max([q(P) for q in g], 0)); OR = lambda *g: (lambda P: np.min([q(P) for q in g], 0))
def poly(pts, u, v, r=.03, mask=None):
    Q = roundpoly(pts, r)
    return (lambda P: sdpoly(Q, u(P), v(P))) if mask is None else (lambda P: np.maximum(sdpoly(Q, u(P), v(P)), mask(P)))
FRONT, REAR = (lambda P: 1.3 - Z(P)), (lambda P: Z(P) + 1.75)
# ---- lines in side view (z,y)
DLO = poly([(.735, .900, .015), (.115, 1.318, .10), (-.35, 1.336, .5), (-.95, 1.330, .5), (-1.50, 1.303, .3), (-1.845, 1.266, .06), (-1.955, .955, .055), (-1.2, .926, .3), (0, .912, .3)], Z, Y)
DLOX = lambda P: DLO(P) - .013
DF = poly([(.850, .235, 0), (.856, .42, .1), (.900, .60, .2), (.915, .78, .1), (.905, .872, .03), (.775, .912, .05), (.105, 1.360, .12), (-.10, 1.370, .02), (-.198, 1.372, .02), (-.203, .90, .3), (-.188, .50, .5), (-.188, .235, 0)], Z, Y)
DR = poly([(-.1935, .235, 0), (-.1935, .50, .5), (-.2085, .90, .3), (-.2035, 1.372, .02), (-.55, 1.374, .3), (-.995, 1.362, .05), (-1.140, .92, .15), (-1.125, .80, .12), (-1.03, .69, .12), (-.915, .555, .15), (-.862, .42, .1), (-.855, .235, 0)], Z, Y)
arch = lambda P: S.rho(Z(P), Y(P))
HOLE = lambda P: np.where(X(P) > .45, S.RA - arch(P), -1.)
VL = spline([2.25, 1.9, 1.6, 0, -1.6, -2.0, -2.35], [.268, .240, .206, .200, .210, .262, .300])
VAL = lambda P: Y(P) - VL(Z(P))
he = spline([.95, 1.3, 1.7, 1.95, 2.15], [.705, .690, .640, .590, .535])
HOODR = lambda P: X(P) - he(Z(P)); HOODF = lambda P: (.702 + .010 * X(P)) - Y(P); COWLL = lambda P: (1.050 - .19 * X(P)**2) - Z(P)
HOOD = AND(HOODR, HOODF, COWLL)
WS = poly([(-.5, .905, 0), (.600, .890, .05), (.655, .915, .05), (.550, 1.338, .07), (-.5, 1.362, 0)], X, Y, mask=lambda P: -.5 - Z(P))
WSX = lambda P: WS(P) - .012
COWL = AND(lambda P: X(P) - .70, neg(COWLL), lambda P: Y(P) - .902, lambda P: .68 - Z(P), neg(DF))
LL = lambda u: .562 + .055 * (u - .42)                                     # underside of the head lamp = top of the bumper
LF0 = poly([(.425, LL(.425), .012), (.418, .640, .03), (.432, .740, 0), (.72, .742, .2), (1.10, .760, .025), (1.185, .748, .02), (1.150, .655, .06), (1.075, LL(1.075), .03)], uF, Y, mask=FRONT)
LF = AND(LF0, neg(HOOD), lambda P: Y(P) - .702 - 1.2 * np.maximum(uF(P) - .50, 0))
GR = poly([(-.5, .548, 0), (.300, .548, .05), (.372, .610, .05), (.385, .680, .025), (-.5, .690, 0)], X, Y, mask=FRONT)
IN = poly([(-.5, .285, 0), (.42, .285, .02), (.455, .355, .02), (-.5, .355, 0)], X, Y, mask=FRONT)
FOG = poly([(.565, .288, .02), (.765, .294, .02), (.755, .366, .025), (.555, .366, .02)], uF, Y, mask=FRONT)
SL = lambda P: np.interp(Z(P), [-2.3, -1.5, .9, 1.6, 2.2], [.492, .490, .482, .478, .474])
BSF = AND(lambda P: np.abs(Y(P) - SL(P)) - .0235, lambda P: uF(P) - 1.16, FRONT); BSR = AND(lambda P: np.abs(Y(P) - SL(P)) - .0235, lambda P: uR(P) - 1.18, REAR)
STRIPS = lambda P: np.abs(Y(P) - SL(P)) - .05
DS = lambda a, b: (lambda P: smax(np.abs(Y(P) - SL(P)) - .031, np.maximum(Z(P) - a, b - Z(P)), .02))
BF = lambda P: np.maximum(1.735 - .10 * (Y(P) - .5) - Z(P), np.minimum(Y(P) - LL(uF(P)) - .003, uF(P) - .52))
TG = poly([(-.5, .556, 0), (.590, .556, .03), (.630, .60, .04), (.638, .93, .06), (.625, .985, .1), (.545, 1.335, .05), (-.5, 1.352, 0)], X, Y, mask=lambda P: Z(P) - S.RR(Y(P)) - .125)
RW = poly([(-.5, .955, 0), (.545, .955, .05), (.592, .985, .05), (.500, 1.285, .06), (-.5, 1.300, 0)], X, Y, mask=REAR)
LR = poly([(.560, .600, .015), (.560, .905, .015), (.90, .905, .06), (1.045, .872, .03), (1.085, .74, .15), (1.055, .600, .03)], uR, Y, mask=AND(REAR, lambda P: .646 - X(P)))
BR = lambda P: np.maximum(Z(P) + 1.795 + .12 * (Y(P) - .5), Y(P) - .550)
FQ = roundpoly([(2.5, .05, 0), (2.5, 1.0, 0), (1.03, 1.0, 0), (1.03, .885, .01), (.86, .885, .01), (.86, .05, 0)])
FEND = lambda P: sdpoly(FQ, Z(P), Y(P))
t0 = time.time(); P, T = mesh(f, *S.BOX, H); lock = np.zeros(len(P), bool)
P, T, lock = cut(f, P, T, lambda P: np.where((X(P) > .45) & (Z(P) < 1.9), Y(P) - S.YS(Z(P)), 1.), lock=lock); BASE = (P, T, lock)
def finer(keep):
    """the part of the skin where keep < 0, every triangle split in four (for narrow strips)"""
    P, T, l = compact(BASE[0], BASE[1][(keep(BASE[0])[BASE[1]] < 0).any(1)], BASE[2]); D = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); E, k = np.unique(D, axis=0, return_inverse=True); k = k.reshape(3, -1) + len(P)
    M = P[E].mean(1); M = project(f, M, 2, M[:, 0] < 1e-9); a, b, c = T.T; x, y, z = k
    return np.concatenate([P, M]), np.concatenate([np.stack(t, 1) for t in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))]), np.zeros(len(P) + len(M), bool)
pan = lambda clips, base=None, **k: panel(f, base or BASE, clips, **k)
def one(grp, mat, clips, both=True, **k): put(grp, mat, *pan(clips, **k), mir=both)
SEEN = neg(VAL)
# ---- paint
one('body', 'Paint', [HOODR, HOODF, COWLL])
one('body', 'Paint', [FEND, neg(DF), neg(HOOD), neg(COWL), SEEN, HOLE, neg(BF), neg(LF)])
one('body', 'Paint', [BF, neg(HOOD), SEEN, HOLE, neg(LF), neg(GR), neg(FOG), neg(IN)])
for g, D in (('DoorL', DF), ('DoorRL', DR)): one(g, 'Paint', [D, neg(DLOX), lambda P: .238 - Y(P)])
one('body', 'Paint', [neg(DF), neg(DR), neg(FEND), neg(DLOX), neg(WSX), neg(COWL), neg(TG), neg(LR), neg(BR), SEEN, HOLE, neg(HOOD)])
one('body', 'Paint', [BR, neg(TG), SEEN, HOLE, neg(LR)])
one('body', 'Paint', [TG, neg(LR), lambda P: .012 - RW(P)])
# ---- grey plastic: lower edge, bump strips all round
one('body', 'Cladding', [VAL, HOLE, neg(IN), neg(FOG)], off=-.002, r=.003, gap=.003)
FB = finer(STRIPS)
one('body', 'Bumpstrip', [BSF], off=.009, r=.0055, gap=.001, base=FB); one('body', 'Bumpstrip', [BSR], off=.009, r=.0055, gap=.001, base=FB)
one('DoorL', 'Bumpstrip', [DS(.835, -.176)], off=.010, r=.006, gap=.001, base=FB); one('DoorRL', 'Bumpstrip', [DS(-.206, -.850)], off=.010, r=.006, gap=.001, base=FB)
one('body', 'Cladding', [COWL], off=-.005)
# ---- glass
zf = lambda P: np.maximum(-.166 - Z(P), Z(P) - .585); zr = lambda P: np.maximum(Z(P) + .240, -(Z(P) + .945 + .31 * (1.33 - Y(P)))); zq = lambda P: Z(P) + 1.035 + .31 * (1.33 - Y(P))
for g, D, zz in (('DoorL', DF, zf), ('DoorRL', DR, zr)):
    one(g, 'Glass' if g == 'DoorL' else 'GlassDark', [DLO, zz], off=-.005, gap=.001, r=.001); one(g, 'SatinBlack', [D, DLOX, neg(AND(DLO, zz))], gap=.002, r=.002, off=-.0005, depth=.010)
one('body', 'GlassDark', [DLO, zq], off=-.005, gap=.001, r=.001); one('body', 'SatinBlack', [DLOX, neg(DF), neg(DR), neg(AND(DLO, zq))], gap=.002, r=.002, off=-.0005, depth=.010)
one('body', 'Glass', [WS], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [WSX, neg(WS), neg(COWL)], gap=.001, r=.001, off=-.003)
one('body', 'GlassDark', [RW], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [lambda P: RW(P) - .012, neg(RW)], gap=.001, r=.001, off=-.003)
print('panels', round(time.time() - t0, 1), flush=True)
# ---- points on the skin
def cast(p, d, n=90):
    p = np.atleast_2d(np.array(p, float)); d = unit(np.array(d, float))
    for _ in range(n): p = p + np.maximum(f(p) * .8, -.01)[:, None] * d
    return p, normals(f, p)
def skin(us, ys, back=False):
    us = np.atleast_1d(np.asarray(us, float)); ys = np.broadcast_to(ys, us.shape); a = np.linspace(0, np.pi / 2, 90); s = -1 if back else 1; m, k = len(us), 90
    dd = np.stack([np.sin(a), 0 * a, s * np.cos(a)], 1); o = np.zeros((m, k, 3)); o[..., 1] = ys[:, None]; o[..., 2] = s * 1.5; D = np.broadcast_to(dd, (m, k, 3)); p = (o + D * 1.1).reshape(-1, 3); D = -D.reshape(-1, 3)
    for _ in range(40): p = p + np.maximum(f(p) * .8, -.01)[:, None] * D
    v = (uR if back else uF)(p).reshape(m, k); p = p.reshape(m, k, 3); out = [[np.interp(us[i], v[i], p[i, :, j]) for j in range(3)] for i in range(m)]
    q = project(f, np.array(out), 2); return q, normals(f, q)
def view(ax, s):
    def g(a, b):
        a = np.atleast_1d(np.asarray(a, float)); b = np.broadcast_to(np.asarray(b, float), a.shape); p = np.zeros((len(a), 3)); d = np.zeros(3); d[ax] = -s; p[:, ax] = s * 2.6 if ax != 1 else 2.
        if ax == 2: p[:, 0], p[:, 1] = a, b
        elif ax == 0: p[:, 2], p[:, 1] = a, b
        else: p[:, 0], p[:, 2] = a, b
        return cast(p, d)
    return g
frontpt, backpt, sidept, toppt = view(2, 1), view(2, -1), view(0, 1), view(1, 1)     # (x,y) (x,y) (z,y) (x,z)
def wall(G, d, mat='Black', gap=.004):
    P1, T1, N1 = pan([G], gap=gap, r=.001, depth=d); k = (N1[T1].mean(1) * normals(f, P1[T1].mean(1))).sum(1) < .3; put('body', mat, P1, T1[k][:, ::-1], -N1)
def frame_of(d, up=(0, 1, 0)):
    d = unit(np.array(d, float)); a = unit(np.cross(up, d)); return np.stack([a, np.cross(d, a), d], 1)
def turned(prof, c, R, mat, n=48, grp='body', back=False):
    """round thing on an axis: (height, radius) points; R's third column is the axis"""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); V = np.concatenate([np.stack([np.cos(a) * r, np.sin(a) * r, np.full(n, h)], 1) for h, r in prof]); TT = quads(len(prof), n, False, True); nn = fnorm(V, TT)
    if (nn[:, 2].mean() < 0) != back: TT = TT[:, ::-1]
    put(grp, mat, V @ R.T + c, TT)
# ---- head lamps: clear cover, silver bucket, two round reflectors, amber corner
one('body', 'LampGlass', [LF], gap=.003, r=.0015, depth=.008); wall(LF, .062, 'LampSilver')
AM = lambda P: .905 + .35 * (Y(P) - .65) - uF(P)
one('body', 'LampBlack', [LF, neg(AM)], off=-.055, gap=.004, r=.002); one('body', 'LampAmber', [LF, AM], off=-.026, gap=.003, r=.002, depth=.03)
q, n = skin([.525, .660, .800], [.622, .640, .660])
for i, r in enumerate((.050, .062, .040)):
    d = unit(np.array([.10 + .12 * i, .0, 1.])); R = frame_of(d); c = q[i] - n[i] * (.020 + .006 * i) - d * .004
    t = np.linspace(1, .22, 9); turned([(-.034 * (1 - (x * x)), r * x) for x in t], c, R, 'LampChrome'); turned([(-.004, r * 1.14), (.004, r * 1.12), (.005, r * 1.04), (0, r)], c, R, 'LampSilver')
    turned([(-.034, r * .24), (-.006, r * .22), (-.001, r * .16), (0, .0001)], c, R, 'LampSilver' if i < 2 else 'LensGlass', 24)
# ---- grille: a wide shallow mouth, six thin slats in a satin frame
one('body', 'Black', [GR], off=-.055, gap=.002, r=.002); wall(GR, .06, 'GlossBlack')
def gx(y): return np.interp(y, [.548, .57, .61, .68, .69], [.285, .335, .370, .384, .380])
for y in np.linspace(.570, .670, 6):
    xm = gx(y) + .003; xs = np.linspace(-xm, xm, 41); q, n = frontpt(np.abs(xs), y); q[:, 0] = xs; put('body', 'SatinBlack', *tube(q - [0, 0, .010], .0042, .012, up=np.tile([0, 0, 1.], (41, 1)), n=8, sq=4), mir=False)
for x in (.125, .25): yy = np.linspace(.552, .684, 8); a, na = frontpt(np.full(8, x), yy); put('body', 'Black', *tube(a - [0, 0, .028], .005, .008, up=np.tile([0, 0, 1.], (8, 1)), n=8, sq=4))
def loop(pts, off, w, h, mat, n=110):
    Q = roundpoly(pts); Q = Q[Q[:, 0] >= 0]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); s = np.linspace(0, L[-1], n); q, n_ = frontpt(np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1])); q[0, 0] = q[-1, 0] = -.002; put('body', mat, *tube(q + n_ * off, w, h, up=n_, n=10, caps=False, sq=2.6))
loop([(-.3, .546, 0), (0, .546, 0), (.301, .546, .05), (.374, .609, .05), (.388, .682, .025), (0, .692, 0), (-.3, .692, 0)], .001, .0085, .0065, 'SatinSilver')
# ---- lower mouth, fog lamps
one('body', 'Black', [IN], off=-.050, gap=.002, r=.002); wall(IN, .055)
for y in (.308, .332): xs = np.linspace(-.44, .44, 31); q, n = frontpt(np.abs(xs), y); q[:, 0] = xs; put('body', 'Cladding', *tube(q - [0, 0, .016], .0045, .012, up=np.tile([0, 0, 1.], (31, 1)), n=8, sq=4), mir=False)
one('body', 'Cladding', [FOG], off=-.030, gap=.002, r=.002); wall(FOG, .035, 'Cladding')
q, n = skin([.660], [.330]); R = frame_of([.12, 0, 1]); c = q[0] - n[0] * .026; turned([(-.010, .033), (.012, .033), (.013, .030), (.006, .028)], c, R, 'SatinBlack', 32); turned([(-.006, .006), (.002, .02), (.006, .028)], c, R, 'LampChrome', 32); turned([(.006, .029), (.011, .016), (.012, .0001)], c, R, 'LampGlass', 32)
# ---- tail lamps: tall corner lamps in four fields
LA, LB = (lambda P: Y(P) - .700), (lambda P: Y(P) - .762)
FI = ((['LampRed', 'LampRedInner'], [neg(LB)]), (['LampAmberGlass', 'LampAmber'], [LB, neg(LA), lambda P: .82 - uR(P)]), (['LampGlass', 'LampSilver'], [LB, neg(LA), lambda P: uR(P) - .82]), (['LampRed', 'LampRedInner'], [LA]))
for (a, b), c in FI: one('body', a, [LR] + c, gap=.0025, r=.0015, depth=.012, off=.002); one('body', b, [LR] + c, off=-.030, gap=.002, r=.001)
wall(LR, .045, 'LampRedInner', .003)
q, n = skin([.755, .905, .755, .905], [.832, .832, .650, .650], True)
for i in range(4):
    R = frame_of(n[i]); c = q[i] - n[i] * .024; r = .052 if i < 2 else .036; turned([(-.010 * (1 - x * x), r * x) for x in np.linspace(1, .2, 7)], c, R, 'LampRedInner'); turned([(-.002, r * 1.1), (.006, r * 1.08), (.006, r * 1.01), (0, r)], c, R, 'LampRedInner'); turned([(-.009, r * .22), (.004, r * .18), (.006, .0001)], c, R, 'LampSilver', 20)
one('body', 'LampRedInner', [poly([(.60, .395, .006), (.60, .420, .006), (.80, .420, .006), (.80, .395, .006)], uR, Y, mask=REAR)], off=.004, gap=.001, r=.0015)
# ---- dark lining, wheel wells
Pi, Ti, li = BASE
for g in (neg(DLO), neg(WS), neg(RW), lambda P: HOLE(P) + .012, neg(OR(LF, LR, GR, IN, FOG))): Pi, Ti, li = cut(f, Pi, Ti, lambda P, g=g: g(P) - .010, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
Ni = normals(f, Pi); put('body', 'CabinDark', Pi - Ni * .022, Ti, Ni); put('body', 'CabinDark', Pi - Ni * .024, Ti[:, ::-1], -Ni)
for zc in (S.ZF, S.ZR):
    a = np.linspace(-.42, np.pi + .42, 40); pr = [np.stack([np.full(40, x), S.YW + .372 * np.sin(a), zc + .372 * np.cos(a)], 1) for x in (.50, .60, .72, .842)]
    V = np.concatenate(pr); TT = quads(4, 40); nn = fnorm(V, TT); c = np.array([0, S.YW, zc]); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put('body', 'Black', V, TT)
    V = np.concatenate([[[.50, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, 40)]); nn = fnorm(V, TT); put('body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
TAG = 'mirror'
# ---- mirrors, on a black corner of the front window
MC = np.array([.892, .962, .690]); mu = lambda P: (P - MC) / np.array([.098, .062, .070])
def mirf(P):
    u, v, w = mu(P).T; w = w + .30 * u; v = v - .10 * u; wz = np.where(w > 0, w / 1.15, w / .42); return .05 * ((np.abs(u)**2.7 + np.abs(v)**2.7 + np.abs(wz)**np.where(w > 0, 2.1, 4))**(1 / 2.7) - 1)
Pm, Tm = implicit(mirf, (.77, .87, .60), (1.01, 1.05, .80), .009); L0 = np.zeros(len(Pm), bool)
def mp(clips, mat, **k): put('DoorL', mat, *panel(mirf, (Pm, Tm, L0), clips, **k))
def face(P): u, v, w = mu(P).T; return np.maximum((w + .30 * u + .33) * .07, ((np.abs(u / .90)**3.2 + np.abs((v - .10 * u) / .86)**3.2)**(1 / 3.2) - 1) * .06)
low = lambda P: .928 - P[:, 1]
mp([low, neg(face)], 'Paint', gap=.003, r=.002, depth=.008); mp([neg(low), neg(face)], 'SatinBlack', gap=.003, r=.002, depth=.008); mp([face], 'MirrorGlass', gap=.002, r=.001, off=-.005); mp([face], 'Black', gap=0., r=.001, off=-.009)
put('DoorL', 'SatinBlack', *tube([(.725, .925, .660), (.78, .924, .668), (.850, .928, .682)], [.045, .034, .028], [.022, .017, .016], up=(0, 1, 0), n=14, sq=3))
TAG = ''
# ---- door handles, belt trim, fuel flap
for g, z in zip(('DoorL', 'DoorRL'), S.HANDLES):
    y = S.HY(z); zz = z + np.linspace(-.092, .092, 21); e, _ = sidept([z - .112, z + .112], y); base = np.interp(zz, [z - .112, z + .112], e[:, 0]); t = np.abs(np.linspace(-1, 1, 21)); pth = np.stack([base + .021 - .019 * t**5, np.full(21, y), zz], 1); put(g, 'Paint', *tube(pth, .0155 - .003 * t**4, .0072, up=(1, 0, 0), n=14, sq=3.0))
for g, a, b in (('DoorL', .70, -.196), ('DoorRL', -.212, -1.128), ('body', -1.146, -1.93)):
    zz = np.linspace(a, b, 26); yy = np.interp(zz, [-1.955, -1.2, 0, .735], [.955, .926, .912, .900]) - .008; q, n = sidept(zz, yy); put(g, 'SatinSilver', *tube(q + n * .003, .0055, .004, up=n, n=8, sq=3))
Q = roundpoly([(-1.56, .665), (-1.56, .795), (-1.70, .795), (-1.70, .665)], .035, 8); Q = np.concatenate([Q, Q[:1]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); s = np.linspace(0, L[-1], 90, endpoint=False); q, n = sidept(np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1])); p, t = tube(q - n * .0008, .0020, .0014, up=n, n=6, closed=True); put('body', 'Black', p * [-1, 1, 1], t[:, ::-1], mir=False)
TAG = 'rails'
# ---- roof rails, aerial, wipers, high brake light
zz = np.linspace(.03, -1.80, 46); xx = np.interp(zz, [-1.80, -.8, .03], [.500, .540, .530]); q, n = toppt(xx, zz); k = np.arange(46); t = np.minimum(k / 4., (45 - k) / 4.); put('body', 'SatinSilver', *tube(q + [0, 1, 0] * (.003 + .040 * step(0, 1, t))[:, None], .0115 + .006 * (1 - step(0, 1, t)), .0095, n=12, sq=2.6))
for z in (-.10, -.88, -1.66): x = np.interp(z, [-1.80, -.8, .03], [.500, .540, .530]); q, n = toppt([x], [z]); put('body', 'SatinBlack', *rbox(q[0] + [0, .015, 0], (.017, .046, .10), .006))
q, n = toppt([0.], [-1.78]); put('body', 'SatinBlack', *rbox(q[0] + [0, .006, 0], (.045, .022, .075), .010), mir=False); a = np.linspace(0, 1, 10)[:, None]; put('body', 'Black', *tube(q[0] + [0, .012, .01] + a * [0, .20, -.115], np.linspace(.0042, .0026, 10), n=8), mir=False)
TAG = ''
xs = np.linspace(-.15, .15, 13); q, n = backpt(np.abs(xs), 1.312); q[:, 0] = xs; put('body', 'LampRed', *tube(q + n * .004, .012, .008, up=n, n=8, sq=4), mir=False)
TAG = 'wipers'
for x0, x1, y0, y1 in ((.60, .02, .925, .950), (-.02, -.58, .932, .948)):
    x = np.linspace(x0, x1, 24); q, n = frontpt(np.abs(x), np.linspace(y0, y1, 24)); q[:, 0] = x; n[:, 0] *= np.sign(x); put('body', 'Black', *tube(q + n * .008, .003, .008, up=n, n=6), mir=False); put('body', 'SatinDark', *tube(q + n * .018, .006, .004, up=n, n=8, sq=3), mir=False)
    a = np.array([q[0] + n[0] * .008 + [0., -.030, .05], q[2] + n[2] * .034, q[12] + n[12] * .025]); s = np.linspace(0, 1, 12)[:, None]; pth = (1-s)**2 * a[0] + 2 * s * (1-s) * a[1] + s * s * a[2]; put('body', 'SatinDark', *tube(pth, np.linspace(.010, .006, 12), .005, up=n[2], n=8, sq=3), mir=False)
x = np.linspace(0., .34, 16); q, n = backpt(x, .985 + .03 * x); put('body', 'SatinDark', *tube(q + n * .014, .007, .008, up=n, n=8, sq=3), mir=False); put('body', 'SatinBlack', *rbox(q[0] + n[0] * .012 - [0, .012, 0], (.055, .05, .034), .012), mir=False)
TAG = ''
# ---- tailgate strip, plates, badge bar, exhaust
xs = np.linspace(-.30, .30, 25); q, n = backpt(np.abs(xs), .800); q[:, 0] = xs; n[:, 0] *= np.sign(xs); put('body', 'SatinSilver', *tube(q + n * .008, .017, .010, up=n, n=12, sq=3), mir=False)
def text(t, size):
    """flat lettering as triangles (u right, v up), middle at 0"""
    c = bpy.data.curves.new('T', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = 3; o = bpy.data.objects.new('T', c); bpy.context.scene.collection.objects.link(o); m = o.to_mesh(); m.calc_loop_triangles()
    return np.array([v.co[:2] for v in m.vertices]), np.array([tuple(t.vertices) for t in m.loop_triangles])
def letters(t, size, at, mat):
    uv, T = text(t, size); P, N = at(uv); f_ = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = np.where((f_ * N[T[:, 0]]).sum(1)[:, None] < 0, T[:, ::-1], T); put('body', mat, P, T, N, mir=False)
def plate(c, R, name):
    FR[f'plate{len(FR)}'] = (c, R)
    put('body', 'Cladding', *rbox(c - R[:, 2] * .009, (.325, .168, .014), .006, R), mir=False); put('body', name, *rbox(c, (.305, .152, .003), .0014, R), mir=False)
    for t, sz, dy in (('OLD 2 GO', .056, -.008), ('WATER WORKS', .018, .056)): letters(t, sz, lambda uv: (c + R[:, 0] * uv[:, :1] + R[:, 1] * (uv[:, 1:] + dy) + R[:, 2] * .0021, np.tile(R[:, 2], (len(uv), 1))), 'Ink')
TAG = 'plate'
q, n = frontpt([0, 0], [.40, .52]); plate(np.array([0, .455, q[:, 2].max() + .026]), frame_of([0, .04, 1]), 'Plate')
q, n = backpt([0, 0], [.62, .76]); d = np.array([0, q[1, 2] - q[0, 2], -.14]); d = unit(d); plate(q.mean(0) + d * .016, frame_of(d), 'Plate')
TAG = 'sticker'
# bumper sticker, following the bumper
sx, sy = -.41, .425
def onskin(off):
    def g(uv): q, n = backpt(np.abs(sx - uv[:, 0]), sy + uv[:, 1]); q[:, 0] = sx - uv[:, 0]; n[:, 0] *= -1; return q + n * off, n
    return g
u, v = np.meshgrid(np.linspace(-.145, .145, 25), np.linspace(-.032, .032, 5), indexing='ij'); uv = np.stack([u.ravel(), v.ravel()], 1); P_, N_ = onskin(.0010)(uv); T_ = quads(25, 5); 
if (fnorm(P_, T_) * N_).sum() < 0: T_ = T_[:, ::-1]
FR['sticker'] = (P_, N_); put('body', 'Sticker', P_, T_, N_, mir=False); letters('I BRAKE FOR', .026, lambda uv: onskin(.0016)(uv + [0, .0155]), 'StickerInk'); letters('BOTTLE CAPS', .034, lambda uv: onskin(.0016)(uv + [0, -.012]), 'StickerInk')
TAG = 'exhaust'
P2, T2 = lathe([(-.12, .022), (.045, .023), (.046, .025), (.045, .027), (-.12, .027)], 32); P2 = np.stack([P2[:, 2], P2[:, 1], -P2[:, 0]], 1); put('body', 'Steel', P2 + [.50, .215, -2.235], T2, mir=False); put('body', 'Black', *rbox([.50, .215, -2.13], (.045, .045, .02), .005), mir=False)
TAG = 'cabin'
# ---- cabin
put('body', 'CabinDark', *rbox([0, .25, -.55], (1.50, .05, 2.9), .02), mir=False)
def seat(cx, cz, w, heads):
    g = lambda c, s, r, ang=0: (lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((P - c) @ rot('x', ang)))
    a = g([cx, .43, cz + .06], (w, .17, .52), .06, -.12); b = g([cx, .73, cz - .235], (w * .94, .60, .14), .055, -.24); k = lambda P: smin(a(P), b(P), .05); V, TT = implicit(k, (cx - w / 2 - .02, .30, cz - .45), (cx + w / 2 + .02, 1.10, cz + .4), .03, 3); put('body', 'Seat', V, TT, normals(k, V, .004), mir=False)
    for hx in heads: V, TT = implicit(g([hx, 1.105, cz - .335], (.26, .17, .095), .045, -.15), (hx - .2, .98, cz - .45), (hx + .2, 1.24, cz - .2), .025, 3); put('body', 'Seat', V, TT, mir=False)
seat(.37, .02, .49, [.37]); seat(-.37, .02, .49, [-.37]); seat(0, -.86, 1.22, (-.40, .40))
put('body', 'CabinDark', *rbox([0, .875, -1.68], (1.30, .02, .86), .01), mir=False)      # load cover
dash = lambda P: smax(smax(smax(P[:, 1] - (.895 - .06 * P[:, 0]**2 - .08 * step(.75, .52, P[:, 2])), .60 - P[:, 1], .06), .50 - P[:, 2] + .3 * (.76 - P[:, 1]), .08), np.maximum(P[:, 2] - .88, np.abs(P[:, 0]) - .70), .04)
Ps, Ts = mesh(dash, (0, .5, .3), (.75, 1.0, .95), .035, 3); put('body', 'CabinDark', Ps, Ts, normals(dash, Ps))
a = np.linspace(0, 2 * np.pi, 40, endpoint=False); R = rot('x', -.42); c = np.array([.37, .825, .41]); put('body', 'Black', *tube(np.stack([.185 * np.cos(a), .185 * np.sin(a), 0 * a], 1) @ R.T + c, .015, up=R @ [0, 0, 1.], n=8, closed=True), mir=False); put('body', 'Black', *rbox(c + [0, 0, .015], (.34, .05, .03), .012, R), mir=False); put('body', 'Black', *rbox(c + [0, -.015, .015], (.13, .12, .045), .02, R), mir=False)
put('body', 'Black', *rbox([0, 1.255, .16], (.24, .06, .03), .012), mir=False)
np.save('tags.npy', np.array(TAGS)); np.save('frames.npy', np.array([FR], dtype=object), allow_pickle=True)
print('all', round(time.time() - t0, 1), sum(len(p[3]) for p in PARTS))
np.save('parts.npy', np.array(PARTS, dtype=object), allow_pickle=True); W = WH.wheel(); C = WH.caliper(); np.save('wheel.npy', np.array([(m, *x) for m, l in W.items() for x in l], dtype=object), allow_pickle=True); np.save('caliper.npy', np.array([C[0], C[1]], dtype=object), allow_pickle=True)
