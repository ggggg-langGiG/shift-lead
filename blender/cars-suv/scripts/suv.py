import sys, time; sys.path.insert(0, '.')
from kit import *; import suv_shape as S, wheel as WH
import kit
kit.Q = Q = int(next((a[2:] for a in sys.argv if a.startswith('q=')), 0)); f = S.body; H = float(next((a[2:] for a in sys.argv if a.startswith('h=')), (.018, .024, .032)[Q]))
PARTS = []            # (group, material, P, T, N)
def put(grp, mat, P, T, N=None, mir=True):
    if not len(T): return
    if N is None: N = fnorm(P, T)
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
DLO = poly([(.800, 1.122, .02), (.10, 1.572, .10), (-.35, 1.598, .5), (-.95, 1.586, .5), (-1.62, 1.530, .09), (-1.795, 1.36, .10), (-1.735, 1.205, .05), (-1.2, 1.176, .3), (0, 1.152, .3)], Z, Y)
DLOX = lambda P: DLO(P) - .017
DF = poly([(.925, .26, 0), (.930, .46, .1), (.985, .72, .2), (1.005, .98, .1), (.985, 1.105, .03), (.845, 1.132, .05), (.105, 1.604, .12), (-.080, 1.624, .02), (-.092, 1.15, .3), (-.070, .60, .5), (-.070, .26, 0)], Z, Y)
DR = poly([(-.0755, .26, 0), (-.0755, .60, .5), (-.0975, 1.15, .3), (-.0855, 1.624, .02), (-.50, 1.632, .3), (-1.075, 1.618, .05), (-1.225, 1.20, .15), (-1.205, 1.0, .15), (-1.06, .855, .15), (-.86, .69, .2), (-.775, .50, .1), (-.765, .26, 0)], Z, Y)
arch = lambda P: S.rho(Z(P), Y(P)) if True else 0
YC = spline([2.3, 2.0, 1.75, .9, -.8, -1.65, -2.0, -2.3], [.50, .485, .465, .435, .435, .465, .50, .52])
CLAD = lambda P: smin(np.where(X(P) > .45, arch(P) - .497, .5), Y(P) - YC(Z(P)), .03)
HOLE = lambda P: np.where(X(P) > .45, S.RA - arch(P), -1.)
he = spline([1.0, 1.4, 1.8, 2.05, 2.2], [.760, .748, .712, .655, .600])
HOODR = lambda P: X(P) - he(Z(P)); HOODF = lambda P: (.952 + .010 * X(P)) - Y(P); COWLL = lambda P: (1.120 - .17 * X(P)**2) - Z(P)
HOOD = AND(HOODR, HOODF, COWLL)
WS = poly([(-.5, 1.168, 0), (.655, 1.150, .06), (.710, 1.175, .05), (.575, 1.612, .07), (-.5, 1.632, 0)], X, Y, mask=lambda P: -.5 - Z(P))
WSX = lambda P: WS(P) - .012
COWL = AND(lambda P: X(P) - .765, neg(COWLL), lambda P: Y(P) - 1.166, lambda P: .75 - Z(P), neg(DF))
LF = poly([(.445, .812, .015), (.455, .868, .02), (.80, .914, .3), (1.20, .938, .02), (1.265, .925, .012), (1.10, .852, .06), (.80, .800, .15), (.55, .782, .05)], uF, Y, mask=FRONT)
GR = poly([(-.5, .605, 0), (.315, .605, .03), (.385, .70, .08), (.418, .80, .03), (.408, .868, .02), (-.5, .872, 0)], X, Y, mask=FRONT)
IN = poly([(-.5, .372, 0), (.50, .372, .03), (.575, .455, .03), (-.5, .455, 0)], X, Y, mask=FRONT)
FOG = poly([(.735, .420, .02), (.90, .430, .02), (.925, .62, .02), (.865, .690, .02), (.80, .60, .05)], uF, Y, mask=FRONT)
SKF = poly([(-.5, .1, 0), (.40, .1, 0), (.46, .335, .03), (-.5, .335, 0)], X, Y, mask=lambda P: 1.98 - Z(P))
BF = lambda P: np.maximum(1.842 - .10 * (Y(P) - .7) - Z(P), np.minimum(Y(P) - .872, uF(P) - .70))
TG = poly([(-.5, .605, 0), (.60, .605, .04), (.690, .70, .10), (.725, 1.08, .15), (.655, 1.45, .3), (.590, 1.612, .05), (-.5, 1.626, 0)], X, Y, mask=lambda P: Z(P) - S.RR(Y(P)) - .105)
RW = poly([(-.5, 1.170, 0), (.575, 1.170, .05), (.632, 1.20, .05), (.555, 1.540, .06), (-.5, 1.556, 0)], X, Y, mask=REAR)
LR = poly([(-.5, .955, 0), (-.5, .995, 0), (.50, .998, .1), (.76, 1.050, .2), (1.13, 1.066, .03), (1.215, 1.045, .02), (1.09, .945, .1), (.86, .880, .05), (.64, .890, .05), (.50, .952, .1)], uR, Y, mask=REAR)
SKR = poly([(-.5, .1, 0), (.42, .1, 0), (.47, .365, .03), (-.5, .365, 0)], X, Y, mask=lambda P: Z(P) + 2.0)
BR = lambda P: np.maximum(Z(P) + 1.755 + .2 * (Y(P) - .6), Y(P) - .725)
FEND = lambda P: np.maximum(sdpoly(FQ, Z(P), Y(P)), -1.)
FQ = roundpoly([(2.5, .1, 0), (2.5, 1.3, 0), (1.09, 1.3, 0), (1.09, 1.118, .01), (.90, 1.118, .01), (.90, .1, 0)])
t0 = time.time(); P, T = mesh(f, *S.BOX, H); lock = np.zeros(len(P), bool)
P, T, lock = cut(f, P, T, lambda P: np.where(X(P) > .5, Y(P) - S.YS(Z(P)), 1.), lock=lock); BASE = (P, T, lock); kit.LF0 = f; kit.LINES = [lambda P: np.where(X(P) > .5, Y(P) - S.YS(Z(P)), 1.)] if Q < 2 else []
pan = lambda clips, **k: panel(f, BASE, clips, **k)
near = lambda c, r: (lambda P: np.linalg.norm(P - np.array(c), axis=1) - r)
# ---- painted panels
put('body', 'Paint', *pan([HOOD if 0 else HOODR, HOODF, COWLL]))
put('body', 'Paint', *pan([FEND, neg(DF), neg(HOOD), neg(COWL), neg(CLAD), neg(BF), neg(LF)]))
put('body', 'Paint', *pan([BF, neg(HOOD), neg(CLAD), neg(LF), neg(GR), neg(FOG)]))
EXP = [(.520, .345), (.695, .350), (.690, .425), (.515, .425)]; EX = poly(EXP, X, Y, .03, mask=REAR)
def one(grp, mat, clips, both=True, **k): put(grp, mat, *pan(clips, **k), mir=both)
for g, D in (('DoorL', DF), ('DoorRL', DR)):
    one(g, 'Paint', [D, neg(DLOX), neg(CLAD)]); one(g, 'Cladding', [D, CLAD, lambda P: .285 - Y(P)], off=.007, r=.004)
one('body', 'Paint', [neg(DF), neg(DR), neg(FEND), neg(DLOX), neg(WSX), neg(COWL), neg(TG), neg(LR), neg(BR), neg(CLAD), neg(HOOD)])
one('body', 'Paint', [BR, neg(TG), neg(CLAD), neg(LR)])
one('body', 'Paint', [TG, neg(LR), lambda P: RW(P) * -1 + .012, neg(CLAD)])
# ---- black plastic round the bottom
low = lambda P: .285 - Y(P)
kit.KM = 4.
one('body', 'Cladding', [CLAD, HOLE, neg(IN), neg(FOG), neg(SKF), neg(SKR), neg(EX), neg(OR(AND(DF, low), AND(DR, low)))], off=.007, r=.004, gap=.003)
one('body', 'SatinSilver', [SKF], off=.010, r=.004); one('body', 'SatinSilver', [SKR], off=.010, r=.004)
one('body', 'Cladding', [COWL], off=-.006)
kit.KM = 1.4
# ---- glass and its black trim
zf, zr, zq = (lambda P: -.052 - Z(P)), (lambda P: np.maximum(Z(P) + .128, -1.095 - .22 * (Y(P) - 1.6) * -1 - Z(P))), (lambda P: Z(P) + 1.185 + .22 * (1.6 - Y(P)))
zr = lambda P: np.maximum(Z(P) + .128, -(Z(P) + 1.105 + .22 * (1.6 - Y(P))))
for g, D, zz in (('DoorL', DF, zf), ('DoorRL', DR, zr)):
    one(g, 'GlassDark' if g == 'DoorRL' else 'Glass', [DLO, zz], off=-.005, gap=.001, r=.001); one(g, 'GlossBlack', [D, DLOX, neg(AND(DLO, zz))], gap=.002, r=.002, off=-.0005, depth=.010)
one('body', 'GlassDark', [DLO, zq], off=-.005, gap=.001, r=.001); one('body', 'GlossBlack', [DLOX, neg(DF), neg(DR), neg(AND(DLO, zq))], gap=.002, r=.002, off=-.0005, depth=.010)
one('body', 'Glass', [WS], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [WSX, neg(WS), neg(COWL)], gap=.001, r=.001, off=-.003)
one('body', 'GlassDark', [RW], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [lambda P: RW(P) - .012, neg(RW)], gap=.001, r=.001, off=-.003)
print('panels', round(time.time() - t0, 1))
kit.KM = 1.6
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
def wall(G, d, grp='body', mat='Black', gap=.004, d0=0.):
    if Q < 2 or G is GR or G is IN: put(grp, mat, *recess(f, BASE, [G], d, gap, d0))
# ---- head lamps: clear cover, dark bucket, three lens units, light strip
one('body', 'LampGlass', [LF], gap=.003, r=.0015, depth=.008); one('body', 'LampBlack', [LF], off=-.050, gap=.004, r=.002)
wall(LF, .052, mat='LampBlack', d0=.004)
uu = np.linspace(.485, 1.19, 34); yt = np.interp(uu, [.485, .80, 1.19], [.860, .902, .926]); q, n = skin(0, uu, yt); up = np.tile([0, 1., 0], (34, 1)); put('body', 'LampWhite', *tube(q - n * .016, .0065, .0042, up=n, n=8))
q, n = skin(0, [.565, .690, .815, .935], [.828, .840, .853, .868])
NS = (48, 8, 8)[Q]
for i in range(4 if Q < 2 else 0):
    d = unit(np.array([.25 + .1 * i, 0, 1.])); R = np.stack([np.cross([0, 1, 0], d), [0, 1, 0], d], 1); c = q[i] - n[i] * .034; s = .046 - .003 * i
    t = np.linspace(0, 2 * np.pi, NS, endpoint=False) + np.pi / NS; e = .42 if Q == 0 else .5
    sq = lambda a: np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t))**e * .056 * a, np.sign(np.sin(t)) * np.abs(np.sin(t))**e * .030 * a], 1); ci = lambda r: np.stack([np.cos(t) * r, np.sin(t) * r], 1)
    def ring(secs, mat, mk):
        V = np.concatenate([np.column_stack([mk(a), np.full(NS, b)]) for a, b in secs]); TT = quads(len(secs), NS, False, True); P2 = V @ R.T + c; nn = fnorm(P2, TT); put('body', mat, P2, TT if (nn @ d).mean() > 0 else TT[:, ::-1])
    Q == 0 and ring([(1.03, -.01), (1.03, .012), (.97, .014), (.94, .010)], 'SatinDark', sq); ring([(.94, .010), (.62, -.010), (.30, -.012)], 'LampBlack', sq); ring([(.0245, -.012), (.0245, .002), (.0225, .003), (.021, -.004)], 'Chrome', ci)
    ring([(max(.0215 * np.sin(a), 1e-5), -.010 + .015 * np.cos(a)) for a in np.linspace(np.pi / 2, 0, (7, 3, 3)[Q])], 'LensGlass', ci); ring([(.0215, -.0115), (.0001, -.0115)], 'LampClear', ci)
    if i < 3:                                             # a small upright fin between two units
        a, na = skin(0, [.628 + .125 * i] * 4, np.linspace(.806 + .012 * i, .866 + .012 * i, 4)); put('body', 'SatinDark', *tube(a - na * .026, .0022, .014, up=na, n=8, sq=4))
# ---- grille: dark recess, bars, frame
def outline(pts, r, view, off, n=70, closed=False):
    Q = roundpoly(pts, r); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); s = np.linspace(0, L[-1], n); a = np.interp(s, L, Q[:, 0]); b = np.interp(s, L, Q[:, 1]); q, nn = view(a, b); return q + nn * off, nn
one('body', 'Black', [GR], off=-.060, gap=.002, r=.002)
wall(GR, .065, mat='GlossBlack')
for j, y in enumerate(np.linspace(.640, .838, 6)):
    xm = np.interp(y, [.605, .70, .80, .868], [.322, .383, .414, .405]) + .004; xs = np.linspace(-xm, xm, 41); q, n = frontpt(np.abs(xs), y); q[:, 0] = xs; n[:, 0] *= np.sign(xs); put('body', 'GlossBlack', *tube(q - n * .012, .0055, .014, up=np.tile([0, 0, 1.], (41, 1)), n=8, sq=4), mir=False)
    for x in np.arange(.0 + .036 * (j % 2), xm - .02, .072):
        if j < 5 and Q < 2: a, na = frontpt([x + .0, x + .0], [y + .003, y + .0366]); put('body', 'SatinDark', *tube(a - na * .018, .0036, .010, up=np.tile([0, 0, 1.], (2, 1)), n=8, sq=4), mir=x > 0)
q, n = outline([(0, .604), (.315, .604, .03), (.385, .70, .08), (.419, .80, .03), (.409, .869, .02), (0, .873)][0:], .0, frontpt, .001) if 0 else (None, None)
GQ = roundpoly([(-.3, .604, 0), (.315, .604, .03), (.386, .70, .08), (.420, .80, .03), (.410, .870, .02), (-.3, .874, 0)]); k = GQ[:, 0] >= 0; GQ = np.concatenate([[[0, .604]], GQ[k], [[0, .8735]]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(GQ, axis=0), axis=1))]); s = np.linspace(0, L[-1], 90); q, n = frontpt(np.interp(s, L, GQ[:, 0]), np.interp(s, L, GQ[:, 1])); put('body', 'SatinDark', *tube(q + n * .001, .0065, .005, up=n, n=8, caps=False))
one('body', 'Black', [IN], off=-.050, gap=.002, r=.002); wall(IN, .055)
for y in ((.392, .413, .434) if Q < 2 else ()): xs = np.linspace(-.54, .54, 31); q, n = frontpt(np.abs(xs), y); q[:, 0] = xs; put('body', 'Cladding', *tube(q - n * .02 * [0, 0, 1], .004, .012, up=np.tile([0, 0, 1.], (31, 1)), n=8, sq=4), mir=False)
one('body', 'GlossBlack', [FOG], off=-.034, gap=.002, r=.002); wall(FOG, .040, mat='Cladding')
q, n = skin(0, [.882, .872, .862], [.665, .60, .54]); put('body', 'LampWhite', *tube(q - n * .016, .005, .006, up=n, n=8, sq=4))
q, n = skin(0, [.825], [.475]); d = unit(n[0] + [0, 0, .6]); R = np.stack([d, unit(np.cross([0, 1, 0], d)) * -1, [0, 1, 0]], 1); R = np.stack([d, np.array([0, 1., 0]), np.cross(d, [0, 1., 0])], 1)
P2, T2 = lathe([(-.012, .036), (.006, .036), (.006, .031), (-.006, .018)], 32); put('body', 'Chrome', P2 @ R.T + q[0] - n[0] * .022, T2); P2, T2 = lathe([(.002, .032), (.008, .02), (.010, .0001)], 32); put('body', 'LensGlass', P2 @ R.T + q[0] - n[0] * .022, T2)
# ---- tail lamps + the light bar between them
for D in (TG, neg(TG)):
    one('body', 'LampRed', [LR, D], gap=.004, r=.002, depth=.012); one('body', 'LampRedInner', [LR, D], off=-.034, gap=.004, r=.002)
wall(LR, .036, mat='LampRedInner', d0=.004)
q, n = skin(0, np.linspace(.0, 1.14, 48), np.interp(np.linspace(0, 1.14, 48), [0, .5, .78, 1.14], [.975, .977, 1.026, 1.046]), True); q[0, 0] = -.002; put('body', 'LampRedLit', *tube(q - n * .013, .0075, .004, up=n, n=8, sq=3, caps=False))
q, n = skin(0, np.linspace(.68, 1.06, 20), np.interp(np.linspace(.68, 1.06, 20), [.68, .86, 1.06], [.914, .903, .945]), True); put('body', 'LampRedLit', *tube(q - n * .013, .0065, .004, up=n, n=8, sq=3))
q, n = skin(0, [.735, .80, .865, .93], [.950, .952, .960, .972], True); put('body', 'LampClear', *tube(q - n * .014, .017, .004, up=n, n=8, sq=5))
q, n = skin(0, np.linspace(.70, .93, 9), np.linspace(.558, .572, 9), True); put('body', 'Reflector', *tube(q + n * .002, .0135, .006, up=n, n=10, sq=4))
# ---- dark lining inside the skin, wheel wells
for zc in (S.ZF, S.ZR):
    NA = (40, 14, 7)[Q]; a = np.linspace(-.42, np.pi + .42, NA); pr = []
    for x in ((.52, .60, .75, .885) if Q == 0 else (.52, .66, .77, .885)): pr.append(np.stack([np.full(NA, x), S.YW + .440 * np.sin(a), zc + .440 * np.cos(a)], 1))
    V = np.concatenate(pr); TT = quads(4, NA); nn = fnorm(V, TT); c = np.array([0, S.YW, zc]); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put('body', 'Black', V, TT)
    V = np.concatenate([[[.52, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, NA)]); nn = fnorm(V, TT); put('body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
# ---- mirrors
def mir(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; u = (x - .985) / .105; v = (y - 1.150 - .012 * u) / (.069 + .010 * u); w = (z - (.735 - .035 * u)) / .075
    fr = np.where(w > 0, 1.0, 3.); wz = np.where(w > 0, w / 1.15, w / .42); return .05 * ((np.abs(u)**3.2 + np.abs(v)**3.0 + np.abs(wz)**np.where(w > 0, 2.2, 4))**(1 / 3.) - 1)
Pm, Tm = implicit(mir, (.86, 1.05, .66), (1.11, 1.25, .85), .010); L0 = np.zeros(len(Pm), bool)
def mp(clips, mat, **k):
    if Q == 2 and mat == 'Black': return
    kit.KM = 3.; put('DoorL', mat, *panel(mir, (Pm, Tm, L0), clips, **k))
lip = lambda P: 1.103 + .10 * (P[:, 0] - .93) - P[:, 1]; bk = lambda P: P[:, 2] - (.7125 - .333 * (P[:, 0] - .985)); face = lambda P: np.maximum(bk(P), -.0 + ((np.abs((P[:, 0] - .985) / .090)**3.5 + np.abs((P[:, 1] - 1.150) / .057)**3.5)**(1 / 3.5) - 1) * .06)
mp([lip, neg(face)], 'Paint', gap=.003, r=.002, depth=.008); mp([neg(lip), neg(face)], 'GlossBlack', gap=.003, r=.002, depth=.008); mp([face], 'MirrorGlass', gap=.002, r=.001, off=-.006); mp([face], 'Black', gap=.0, r=.001, off=-.010)
put('DoorL', 'GlossBlack', *tube([(.800, 1.112, .735), (.86, 1.108, .738), (.93, 1.112, .745)], [.034, .028, .026], [.015, .012, .013], up=(0, 1, 0), n=14, sq=3))
# ---- door handles, fuel flap line is left out; belt handles are painted bars over the scoop
for g, z in zip(('DoorL', 'DoorRL'), S.HANDLES):
    zz = z + np.linspace(-.098, .098, 21); q, _ = sidept(np.full(21, z + .11), .914); q2, _ = sidept(zz, .945); base = np.interp(zz, [z - .12, z + .12], [sidept([z - .115], .914)[0][0, 0], sidept([z + .115], .914)[0][0, 0]])
    t = np.abs(np.linspace(-1, 1, 21)); lift = .021 - .020 * t**5; pth = np.stack([base + lift, np.full(21, .914), zz], 1); put(g, 'Paint', *tube(pth, .0165 - .003 * t**4, .0075, up=(1, 0, 0), n=14, sq=3.2))
# ---- roof rails, fin, spoiler, wipers
zz = np.linspace(.02, -1.66, 40); xx = np.interp(zz, [-1.66, -.8, .02], [.545, .572, .560]); q, n = toppt(xx, zz); t = np.minimum((np.arange(40)) / 3., (39 - np.arange(40)) / 3.); hgt = .004 + .036 * step(0, 1, t); put('body', 'SatinSilver', *tube(q + [0, 1, 0] * hgt[:, None], .011, .010, n=12, sq=3))
for z in (-.08, -.82, -1.56): x = np.interp(z, [-1.66, -.8, .02], [.545, .572, .560]); q, n = toppt([x], [z]); put('body', 'GlossBlack', *rbox(q[0] + [0, .014, 0], (.018, .040, .085), .006))
fin = lambda P: .3 * np.maximum(np.abs(P[:, 0]) / (.004 + .024 * np.sqrt(np.clip((1.715 + .0 - P[:, 1]) / .11, 0, 1)) * np.sqrt(np.clip((-1.50 - P[:, 2]) / .17, 0, 1))) - 1, np.maximum((P[:, 1] - (1.62 + .1 * np.clip((-1.50 - P[:, 2]) / .15, 0, 1)**.75)) / .05, (-1.675 + .25 * (P[:, 1] - 1.65) - P[:, 2]) / .05)) * .1
NF = (16, 4, 2)[Q]; u = np.linspace(0, 1, NF)
sec = []
for a in u:
    top_ = 1.632 + .075 * a**.8; zf_ = -1.50 - .135 * a; zb = -1.675 + .02 * a; w = .026 * (1 - a**1.5 * .9); y = 1.628 + .078 * a; c = np.linspace(0, 1, 9); zz = zf_ + (zb - zf_) * c; hw = w * np.sqrt(np.clip(c * 2.2, 0, 1)) * (1 - .25 * c**4)
    sec.append(np.concatenate([np.stack([hw, np.full(9, y), zz], 1), np.stack([-hw[::-1], np.full(9, y), zz[::-1]], 1)]))
V = np.concatenate(sec); TT = quads(NF, 18, False, True); top = np.arange((NF - 1) * 18, NF * 18); cc = len(V); V = np.concatenate([V, [V[top].mean(0)]]); TT = np.concatenate([TT, [(cc, a, b) for a, b in zip(top, np.roll(top, -1))]]); put('body', 'GlossBlack', *orient(V, TT), mir=False)
sp = lambda P: smax(smax(smax(P[:, 1] - (S.RF(P[:, 2]) - .115 * P[:, 0]**2 + .010 + .03 * step(-1.7, -2.05, P[:, 2])), (S.RF(P[:, 2]) - .115 * P[:, 0]**2 - .022) - P[:, 1], .006), np.maximum(-2.035 + .16 * P[:, 0]**2 - P[:, 2], P[:, 2] + 1.80), .014), np.abs(P[:, 0]) - .565 + .25 * (-1.8 - P[:, 2]), .02)
if Q == 2: put('body', 'GlossBlack', *rbox([0, 1.612, -1.93], (1.06, .03, .21), 0, rot('x', -.09)), mir=False)
else: Ps, Ts = mesh(sp, (0, 1.5, -2.08), (.6, 1.70, -1.76), .011, 4); put('body', 'GlossBlack', *soft(sp, Ps, Ts, 3.))
q = np.stack([np.linspace(-.13, .13, 9), np.full(9, 1.603), np.full(9, -2.034)], 1); put('body', 'LampRed', *tube(q, .006, .006, n=8, sq=4), mir=False)
def ws(x, y): q, n = cast(np.stack([x, y, np.full(len(x), 1.6)], 1), (0, 0, -1)); return q, n
for x0, x1, y1, px in ((.62, .02, 1.205, .60), (-.02, -.60, 1.200, -.05)):
    x = np.linspace(x0, x1, 24); y = np.linspace(1.176, y1, 24); q, n = ws(np.abs(x), y); q[:, 0] = x; n[:, 0] *= np.sign(x); put('body', 'Black', *tube(q + n * .008, .003, .008, up=n, n=6), mir=False); put('body', 'SatinDark', *tube(q + n * .018, .007, .004, up=n, n=8, sq=3), mir=False)
    a = np.array([q[0] + n[0] * .012 + [.0, -.034, .075], q[2] + n[2] * .035, q[12] + n[12] * .026]); s = np.linspace(0, 1, 12)[:, None]; pth = (1-s)**2 * a[0] + 2 * s * (1-s) * a[1] + s * s * a[2]; put('body', 'SatinDark', *tube(pth, np.linspace(.010, .006, 12), .005, up=n[2], n=8, sq=3), mir=False)
x = np.linspace(.02, .36, 16); q, n = backpt(x, 1.20 + .02 * x); put('body', 'SatinDark', *tube(q + n * .012, .007, .008, up=n, n=8, sq=3), mir=False); put('body', 'SatinDark', *rbox(q[0] + n[0] * .012, (.05, .034, .034), .012), mir=False)
# ---- plates, tailgate handle strip, exhausts
q, n = frontpt([0], [.545]); R = rot('x', -.05); put('body', 'Cladding', *rbox([0, .540, q[0, 2] + .006], (.33, .170, .018), .008), mir=False); put('body', 'PlateF', *rbox([0, .540, q[0, 2] + .017], (.305, .152, .003), .0014), mir=False)
q, n = backpt([0, 0], [.72, .87]); th = np.arctan2(q[1, 2] - q[0, 2], .15); R = rot('x', th); c = q.mean(0); put('body', 'Cladding', *rbox(c - [0, 0, .004], (.36, .195, .014), .006, R), mir=False); put('body', 'PlateR', *rbox(c - [0, 0, .0125], (.305, .152, .003), .0014, R), mir=False)
q, n = backpt([0], [.915]); put('body', 'GlossBlack', *rbox(q[0] - [0, 0, .004], (.44, .026, .024), .008), mir=False)
wall(EX, .075, mat='Cladding', d0=-.006); one('body', 'Black', [EX], off=-.075, gap=.002, r=.002)
Qe = roundpoly(EXP, .03, 5); q, n = backpt(Qe[:, 0], Qe[:, 1]); put('body', 'Chrome', *tube(q + n * .008, .0075, .008, up=n, n=10, sq=3, closed=True))
if Q < 2: P2, T2 = lathe([(-.09, .028), (.0, .030), (.003, .032), (.0, .034), (-.09, .034)], 28); q, n = backpt([.60], [.385]); put('body', 'Steel', np.stack([P2[:, 2] * 1.7, P2[:, 1], -P2[:, 0]], 1) + [.60, .385, q[0, 2] + .022], T2)
exec(open('suv_inside.py').read())
print('all', round(time.time() - t0, 1), sum(len(p[3]) for p in PARTS)); np.save(f'parts{Q}.npy', np.array(PARTS, dtype=object), allow_pickle=True)
W = WH.wheel(); C = WH.caliper(); np.save(f'wheel{Q}.npy', np.array([(m, *x, *([None] * (4 - len(x)))) for m, l in W.items() for x in l], dtype=object), allow_pickle=True); np.save(f'caliper{Q}.npy', np.array([C[0], C[1]], dtype=object), allow_pickle=True)
