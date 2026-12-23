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
