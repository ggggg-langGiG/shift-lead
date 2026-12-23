"""Builds every part of the sedan as meshes (no Blender needed): python sedan.py [h=.02]  ->  parts.npy, wheel.npy, caliper.npy"""
import sys, time; sys.path.insert(0, '.')
from kit import *; import kit; from simplify import simplify; import sedan_shape as S, wheel as WH
f = S.body; H = float(next((a[2:] for a in sys.argv if a.startswith('h=')), .02))
PARTS = []            # (group, material, P, T, N)
def put(grp, mat, P, T, N=None, mir=True):
    if N is None: N = fnorm(P, T)
    if mir: P, T, N = mirror(P, T, N)
    PARTS.append((grp, mat, P, T, N))
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
uF = lambda P: X(P) + .9 * (2.13 - Z(P)); uR = lambda P: X(P) + .9 * (Z(P) + 2.13)
neg = lambda g: (lambda P: -g(P)); AND = lambda *g: (lambda P: np.max([q(P) for q in g], 0)); OR = lambda *g: (lambda P: np.min([q(P) for q in g], 0)); GROW = lambda g, d: (lambda P: g(P) - d)
def poly(pts, u, v, r=.03, mask=None):
    Q = roundpoly(pts, r)
    return (lambda P: sdpoly(Q, u(P), v(P))) if mask is None else (lambda P: np.maximum(sdpoly(Q, u(P), v(P)), mask(P)))
FRONT, REAR = (lambda P: 1.2 - Z(P)), (lambda P: Z(P) + 1.35)
# ---- the lines, side view (z,y)
DLO = poly([(.640, .922, .012), (.110, 1.216, .16), (-.25, 1.246, .5), (-.72, 1.238, .5), (-1.02, 1.180, .12), (-1.262, .990, .02), (-1.225, .968, .02), (-.7, .950, .4), (0, .932, .4)], Z, Y)
SEAL, TRIM = GROW(DLO, .008), GROW(DLO, .023)
DF = poly([(.800, .222, .02), (.806, .45, .2), (.800, .862, .05), (.722, .920, .03), (.125, 1.258, .20), (-.12, 1.285, .3), (-.196, 1.287, .012), (-.206, .93, .3), (-.196, .50, .4), (-.196, .222, .02)], Z, Y)
DR = poly([(-.1975, .222, .02), (-.1975, .50, .4), (-.2075, .93, .3), (-.1975, 1.287, .012), (-.74, 1.281, .3), (-1.055, 1.222, .12), (-1.318, 1.006, .05), (-1.318, .90, .06), (-1.245, .765, .10), (-1.05, .715, .14), (-.925, .600, .12), (-.878, .44, .10), (-.868, .222, .02)], Z, Y)
arch = lambda P: S.rho(Z(P), Y(P))
HOLE = lambda P: np.where(X(P) > .45, S.RA - arch(P), -1.)
he = spline([.8, 1.3, 1.7, 1.95, 2.15], [.700, .690, .660, .618, .570])
HOODR = lambda P: X(P) - he(Z(P)); HOODF = lambda P: (.752 + .012 * X(P)) - Y(P); COWLL = lambda P: (.952 - .15 * X(P)**2) - Z(P)
HOOD = AND(HOODR, HOODF, COWLL)
WS = poly([(-.5, .940, 0), (.610, .930, .05), (.655, .955, .04), (.525, 1.262, .06), (-.5, 1.288, 0)], X, Y, mask=lambda P: -Z(P))
WSX = GROW(WS, .011)
COWL = AND(lambda P: X(P) - .672, neg(COWLL), lambda P: Y(P) - .937, lambda P: .58 - Z(P), neg(DF))
LF = poly([(.500, .604, .02), (.492, .690, .02), (.545, .724, .05), (.82, .744, .3), (1.225, .774, .012), (1.245, .756, .012), (1.10, .672, .10), (.88, .612, .12), (.62, .590, .06)], uF, Y, mask=FRONT)
GP = [(-.5, .548, 0), (.375, .548, .035), (.428, .640, .10), (.432, .708, .025), (-.5, .716, 0)]
GR = poly(GP, X, Y, mask=FRONT)
IN = poly([(-.6, .232, 0), (.455, .232, .03), (.520, .318, .03), (.500, .338, .02), (-.6, .338, 0)], X, Y, mask=FRONT)
FOG = poly([(.640, .256, .02), (.625, .345, .03), (.86, .392, .03), (.905, .372, .02), (.86, .268, .03)], uF, Y, mask=FRONT)
BF = lambda P: np.maximum(1.585 + .62 * (Y(P) - .50) - Z(P), np.minimum(Y(P) - .690, uF(P) - .66))
TG = poly([(-.5, .520, 0), (.525, .520, .04), (.600, .600, .08), (.655, .78, .12), (.668, .92, .2), (.650, 1.2, 0), (-.5, 1.2, 0)], X, Y, mask=lambda P: Z(P) + 1.722 + .12 * X(P)**2)
RW = poly([(-.5, 1.006, 0), (.535, 1.006, .05), (.578, 1.030, .04), (.500, 1.232, .06), (-.5, 1.262, 0)], X, Y, mask=lambda P: Z(P) + .7)
LR = poly([(.420, .738, .02), (.420, .838, .02), (.80, .854, .3), (1.150, .866, .015), (1.182, .845, .02), (1.10, .735, .10), (.90, .668, .06), (.69, .662, .03), (.585, .726, .05)], uR, Y, mask=REAR)
SKR = poly([(-.6, .05, 0), (.50, .05, 0), (.46, .312, .03), (-.6, .312, 0)], X, Y, mask=lambda P: Z(P) + 1.95)
BR = lambda P: np.maximum(Z(P) + 1.590 + .35 * (Y(P) - .50), Y(P) - .592)
FEND = poly([(2.5, .0, 0), (2.5, 1.2, 0), (.90, 1.2, 0), (.90, .931, 0), (.712, .931, 0), (.712, .855, 0), (.803, .855, 0), (.803, .0, 0)], Z, Y)
SILL = lambda P: np.max([Y(P) - .2195, Z(P) - .800, -.93 - Z(P)], 0)
t0 = time.time(); P, T = mesh(f, *S.BOX, H); lock = np.zeros(len(P), bool)
P, T, lock = cut(f, P, T, lambda P: np.where(X(P) > .5, Y(P) - S.YS(Z(P)), 1.), lock=lock); BASE = (P, T, lock)
CR = lambda P: np.where(X(P) > .5, Y(P) - S.YS(Z(P)), 1.); edge0 = kit.edge; TOL = .0005
def thin_edge(P, T, N, r, depth, off=0.):
    P, T = simplify(f, P, T, TOL, lines=[CR], maxlen=.35); return edge0(P, T, normals(f, P), r, depth, off)
def pan(clips, **k):
    kit.edge = thin_edge
    try: return panel(f, BASE, clips, **k)
    finally: kit.edge = edge0
def one(grp, mat, clips, both=True, **k): put(grp, mat, *pan(clips, **k), mir=both)
# ---- painted panels
one('body', 'Paint', [HOODR, HOODF, COWLL])
one('body', 'Paint', [FEND, neg(DF), neg(HOOD), neg(COWL), HOLE, neg(BF), neg(LF)])
one('body', 'Paint', [BF, neg(HOOD), HOLE, neg(LF), neg(GR), neg(FOG), neg(IN)])
for g, D in (('DoorL', DF), ('DoorRL', DR)): one(g, 'Paint', [D, neg(TRIM)])
one('body', 'Paint', [neg(DF), neg(DR), neg(FEND), neg(TRIM), neg(WSX), neg(COWL), neg(TG), neg(LR), neg(BR), HOLE, neg(HOOD), neg(GROW(RW, .011)), neg(SILL)])
one('body', 'Paint', [SILL, HOLE], gap=.003)
one('body', 'Paint', [BR, neg(TG), HOLE, neg(LR), neg(SKR)])
one('body', 'Paint', [TG, neg(LR), neg(GROW(RW, .011))])
one('body', 'Cladding', [SKR], off=-.004, r=.003, gap=.003)
one('body', 'Cladding', [COWL], off=-.005)
# ---- glass, rubber seals, the bright window line
sail = lambda P: Z(P) - .530; q1 = lambda P: Z(P) + .232
for g, D, zz in (('DoorL', DF, [AND(sail, lambda P: -.172 - Z(P))]), ('DoorRL', DR, [q1])):
    for z1 in zz: one(g, 'Glass', [DLO, z1], off=-.005, gap=.001, r=.001)
    one(g, 'GlossBlack', [D, SEAL, neg(AND(DLO, OR(*zz)))], gap=.002, r=.0015, off=-.001, depth=.010)
    one(g, 'Chrome', [D, TRIM, neg(SEAL)], gap=.001, r=.0022, off=.0015, depth=.008)
one('body', 'Glass', [WS], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [WSX, neg(WS), neg(COWL)], gap=.001, r=.001, off=-.003)
one('body', 'Glass', [RW], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [GROW(RW, .011), neg(RW)], gap=.001, r=.001, off=-.003)
PLN = 1
print('panels', round(time.time() - t0, 1), flush=True)
# ---- points on the skin
def cast(p, d, n=90):
    p = np.atleast_2d(np.array(p, float)); d = unit(np.array(d, float))
    for _ in range(n): p = p + np.maximum(f(p) * .8, -.01)[:, None] * d
    return p, normals(f, p)
def skin(us, ys, back=False):
    """points at perimeter coordinate u (front or rear) and height y"""
    us = np.atleast_1d(np.asarray(us, float)); ys = np.broadcast_to(ys, us.shape); a = np.linspace(0, np.pi / 2, 90); s = -1 if back else 1; m, k = len(us), 90
    dd = np.stack([np.sin(a), 0 * a, s * np.cos(a)], 1); o = np.zeros((m, k, 3)); o[..., 1] = ys[:, None]; o[..., 2] = s * 1.45; D = np.broadcast_to(dd, (m, k, 3)); p = (o + D * 1.1).reshape(-1, 3); D = -D.reshape(-1, 3)
    for _ in range(40): p = p + np.maximum(f(p) * .8, -.01)[:, None] * D
    v = (uR if back else uF)(p).reshape(m, k); p = p.reshape(m, k, 3); out = [[np.interp(us[i], v[i], p[i, :, j]) for j in range(3)] for i in range(m)]
    q = project(f, np.array(out), 2); return q, normals(f, q)
A1 = np.atleast_1d; full = lambda a, v: np.broadcast_to(v, np.shape(A1(a))).astype(float)
frontpt = lambda x, y: cast(np.stack([A1(x), full(x, y), full(x, 2.6)], 1), (0, 0, -1))
backpt = lambda x, y: cast(np.stack([A1(x), full(x, y), full(x, -2.6)], 1), (0, 0, 1))
sidept = lambda z, y: cast(np.stack([full(z, 1.2), full(z, y), A1(z)], 1), (-1, 0, 0))
toppt = lambda x, z: cast(np.stack([A1(x), full(x, 1.8), full(x, z)], 1), (0, -1, 0))
def signed(fn, xs, y):
    q, n = fn(np.abs(xs), y); q[:, 0] = xs; n[:, 0] = np.abs(n[:, 0]) * np.sign(xs); return q, n
def wall(G, d, grp='body', mat='Black', gap=.004):
    """the side walls of a recess, facing in"""
    P1, T1, N1 = pan([G], gap=gap, r=.001, depth=d); k = (N1[T1].mean(1) * normals(f, P1[T1].mean(1))).sum(1) < .3; put(grp, mat, P1, T1[k][:, ::-1], -N1)
FW = np.array([0, 0, 1.])
# ---- head lamps: clear cover, dark bucket with a bright shelf, two round lens units, light tick along the lower edge
one('body', 'LampGlass', [LF], gap=.003, r=.0015, depth=.008); one('body', 'LampBlack', [LF], off=-.052, gap=.004, r=.002); wall(LF, .062, mat='LampBlack')
def bowl(c, d, secs, mat, n=40):
    R = np.stack([unit(np.cross([0, 1, 0], d)), [0, 1, 0], d], 1); R[:, 1] = np.cross(R[:, 2], R[:, 0]); t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.concatenate([np.stack([np.cos(t) * a, np.sin(t) * a, 0 * t + b], 1) for a, b in secs]); TT = quads(len(secs), n, False, True); P2 = V @ R.T + c; nn = fnorm(P2, TT); put('body', mat, P2, TT if (nn @ d).mean() > 0 else TT[:, ::-1])
dome = lambda r, h, z: [(max(r * np.sin(a), 1e-5), z + h * np.cos(a)) for a in np.linspace(np.pi / 2, 0, 7)]
q, n = skin([.635, .815], [.664, .682])
for i, r in enumerate((.040, .040)):
    d = unit(np.array([.12 + .16 * i, 0, 1.])); c = q[i] - n[i] * .040
    bowl(c, d, [(r + .004, -.016), (r + .004, .008), (r + .001, .010), (r - .003, .006)], 'Chrome'); bowl(c, d, [(r - .003, .006), (r - .012, -.008)], 'SatinDark'); bowl(c, d, dome(r - .012, .014, -.008), 'LensGlass'); bowl(c, d, [(r - .012, -.010), (.0001, -.010)], 'LampClear')
uu = np.linspace(.975, 1.165, 9); q, n = skin(uu, np.interp(uu, [.975, 1.165], [.700, .742])); put('body', 'LampAmber', *tube(q - n * .030, np.linspace(.024, .010, 9), .004, up=n, n=10, sq=4))
uu = np.concatenate([np.full(5, .522), np.linspace(.535, 1.165, 36)]); yy = np.concatenate([np.linspace(.690, .630, 5), np.interp(np.linspace(.535, 1.165, 36), [.535, .62, .88, 1.10, 1.165], [.615, .605, .626, .686, .728])]); q, n = skin(uu, yy); put('body', 'LampWhite', *tube(q - n * .015, .0052, .004, up=n, n=8))
uu = np.linspace(.53, 1.14, 30); q, n = skin(uu, np.interp(uu, [.53, .82, 1.14], [.708, .728, .752])); put('body', 'SatinSilver', *tube(q - n * .028, .006, .014, up=n, n=8, sq=4))
# ---- grille: dark recess, four bright-edged slats, chrome frame
one('body', 'Black', [GR], off=-.055, gap=.002, r=.002); wall(GR, .060, mat='GlossBlack')
def frame(pts, start, end, w, h, mat, off=.001, n=90):
    Q = roundpoly(pts, 0); k = Q[:, 0] >= 0; Q = np.concatenate([[start], Q[k], [end]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); s = np.linspace(0, L[-1], n); q, nn = frontpt(np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1])); q[[0, -1], 0] = 0; nn[[0, -1], 0] = 0
    put('body', mat, *tube(q + nn * off, w, h, up=nn, n=10, sq=2.6, caps=False))
frame(GP, (0, .548), (0, .716), .0095, .0085, 'Chrome')
for y in np.linspace(.575, .686, 4):
    xm = np.interp(y, [.548, .640, .708], [.378, .426, .430]) + .003; xs = np.linspace(-xm, xm, 41); q, n = signed(frontpt, xs, y); u = np.tile(FW, (41, 1))
    put('body', 'GlossBlack', *tube(q - n * .022, .0105, .016, up=u, n=8, sq=4), mir=False); put('body', 'Chrome', *tube(q - n * .0065 - [0, .0045, 0], .0036, .0032, up=u, n=8, sq=3), mir=False)
for x in np.arange(.06, .40, .06): a, na = frontpt([x, x], [.553, .710]); put('body', 'Black', *tube(a - na * .032, .004, .010, up=np.tile(FW, (2, 1)), n=6, sq=4))
one('body', 'Black', [IN], off=-.050, gap=.002, r=.002); wall(IN, .055)
for y in (.256, .283, .310): xm = np.interp(y, [.232, .318], [.458, .515]); xs = np.linspace(-xm, xm, 31); q, n = signed(frontpt, xs, y); put('body', 'Cladding', *tube(q - n * .020, .0045, .012, up=np.tile(FW, (31, 1)), n=8, sq=4), mir=False)
one('body', 'Cladding', [FOG], off=-.030, gap=.002, r=.002); wall(FOG, .036, mat='Cladding')
q, n = skin([.755], [.318]); d = unit(n[0] + [0, 0, .8]); c = q[0] - n[0] * .020; bowl(c, d, [(.036, -.012), (.036, .008), (.031, .010), (.029, .004)], 'Chrome'); bowl(c, d, dome(.029, .007, .004), 'LensGlass'); bowl(c, d, [(.029, .003), (.012, -.008), (.0001, -.008)], 'LampClear')
q, n = skin(np.linspace(.668, .845, 8), np.linspace(.350, .372, 8)); put('body', 'Chrome', *tube(q - n * .010, .0035, .004, up=n, n=8, sq=3))
# ---- tail lamps in two parts (wing and boot lid): C of light, amber and clear windows
for D in (TG, neg(TG)):
    one('body', 'LampRed', [LR, D], gap=.004, r=.002, depth=.012); one('body', 'LampRedInner', [LR, D], off=-.036, gap=.004, r=.002)
wall(LR, .045, mat='LampRedInner', gap=.003)
uu = np.concatenate([np.linspace(.70, 1.06, 18), [1.085, 1.105, 1.115], np.linspace(1.095, .735, 18)]); yy = np.concatenate([np.interp(np.linspace(.70, 1.06, 18), [.70, .90, 1.06], [.686, .692, .746]), [.770, .802, .825], np.interp(np.linspace(1.095, .735, 18), [.735, 1.095], [.832, .844])]); q, n = skin(uu, yy, True); put('body', 'LampRedLit', *tube(q - n * .013, .0072, .004, up=n, n=8, sq=3))
uu = np.linspace(.45, .655, 10); q, n = skin(uu, np.interp(uu, [.45, .655], [.817, .828]), True); put('body', 'LampRedLit', *tube(q - n * .013, .0065, .004, up=n, n=8, sq=3))
q, n = skin(np.linspace(.455, .635, 6), np.linspace(.768, .772, 6), True); put('body', 'LampClear', *tube(q - n * .012, .017, .004, up=n, n=8, sq=6))
q, n = skin(np.linspace(.79, .985, 6), np.linspace(.762, .778, 6), True); put('body', 'LampAmber', *tube(q - n * .013, .019, .004, up=n, n=8, sq=6))
q, n = skin(np.linspace(.70, .92, 8), np.linspace(.402, .412, 8), True); put('body', 'LampRedInner', *tube(q + n * .001, .0125, .0045, up=n, n=10, sq=6))
xs = np.linspace(-.405, .405, 41); q, n = signed(backpt, xs, .800); put('body', 'Chrome', *tube(q + n * .002, .0105 - .004 * np.abs(xs / .405)**3, .007, up=n, n=10, sq=3), mir=False)
# ---- dark lining inside the skin, wheel wells
Pi, Ti, li = BASE
for g in (neg(DLO), neg(WS), neg(RW), HOLE, neg(OR(LF, LR, GR, IN, FOG))): Pi, Ti, li = cut(f, Pi, Ti, lambda P, g=g: g(P) - .010, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
Pi, Ti = simplify(f, Pi, Ti, .003, maxlen=.4); Ni = normals(f, Pi); put('body', 'CabinDark', Pi - Ni * .022, Ti, Ni); put('body', 'CabinDark', Pi - Ni * .024, Ti[:, ::-1], -Ni)
for zc in (S.ZF, S.ZR):
    a = np.linspace(-.46, np.pi + .46, 40); pr = []
    for x, rr in ((.50, .357), (.60, .357), (.75, .357), (.825, .355)): pr.append(np.stack([np.full(40, x), S.YW + rr * np.sin(a), zc + rr * np.cos(a)], 1))
    for q_ in pr:
        sx_, _ = cast(np.stack([np.full(40, 1.2), np.maximum(q_[:, 1], .20), q_[:, 2]], 1), (-1, 0, 0)); q_[:, 0] = np.minimum(q_[:, 0], sx_[:, 0] - .018)
    V = np.concatenate(pr); TT = quads(4, 40); nn = fnorm(V, TT); c = np.array([0, S.YW, zc]); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put('body', 'Black', V, TT)
    V = np.concatenate([[[.50, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, 40)]); nn = fnorm(V, TT); put('body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
# ---- door mirrors, painted cap over a black foot
MC = (.885, .985, .585)
def mirf(P):
    u = (P[:, 0] - MC[0]) / .086; v = (P[:, 1] - MC[1] - .010 * u) / (.054 - .006 * u); w = (P[:, 2] - (MC[2] - .030 * u)) / .062
    wz = np.where(w > 0, w / 1.12, w / .36); return .045 * ((np.abs(u)**2.9 + np.abs(v)**2.7 + np.abs(wz)**np.where(w > 0, 2.1, 4))**(1 / 2.8) - 1)
Pm, Tm = implicit(mirf, (.79, .90, .52), (.98, 1.07, .68), .009); L0 = np.zeros(len(Pm), bool)
def mp(clips, mat, **k): put('DoorLMirror', mat, *panel(mirf, (Pm, Tm, L0), clips, **k))
lip = lambda P: MC[1] - .030 + .08 * (P[:, 0] - .84) - P[:, 1]; bk = lambda P: P[:, 2] - (MC[2] - .0165 - .349 * (P[:, 0] - MC[0])); face = lambda P: np.maximum(bk(P), ((np.abs((P[:, 0] - MC[0]) / .075)**3.2 + np.abs((P[:, 1] - MC[1]) / .045)**3.2)**(1 / 3.2) - 1) * .05)
mp([lip, neg(face)], 'Paint', gap=.003, r=.002, depth=.008); mp([neg(lip), neg(face)], 'Cladding', gap=.003, r=.002, depth=.008); mp([face], 'MirrorGlass', gap=.002, r=.001, off=-.005); mp([face], 'Black', gap=.0, r=.001, off=-.009)
q, n = sidept([.585], [.935]); put('DoorLMirror', 'Cladding', *tube([q[0] - [.02, 0, 0], q[0] + [.02, .004, 0], (.835, .950, .585), (.875, .958, .582)], [.036, .030, .026, .024], [.013, .011, .012, .014], up=(0, 1, 0), n=14, sq=3))
# ---- door handles: a painted bar over a scooped cup, with a thin bright insert
for g, z in zip(('DoorL', 'DoorRL'), S.HANDLES):
    y = .787 + .012 * (z < -.5); zz = z + np.linspace(-.088, .088, 21); base = np.interp(zz, [z - .115, z + .115], [sidept([z - .105], y)[0][0, 0], sidept([z + .105], y)[0][0, 0]]); t = np.abs(np.linspace(-1, 1, 21)); lift = .018 - .018 * t**5; pth = np.stack([base + lift, np.full(21, y + .003), zz], 1)
    put(g + 'Handle', 'Paint', *tube(pth, .0140 - .003 * t**4, .0070, up=(1, 0, 0), n=14, sq=3.0)); put(g + 'Handle', 'Chrome', *tube(pth[2:-2] + [.0062, 0, 0], .0030, .0020, up=(1, 0, 0), n=8, sq=3))
# ---- divider bar in the rear door window
yy = np.linspace(.945, 1.222, 12); q, n = sidept(-.9425 - .10 * (yy - .97), yy); put('DoorRL', 'GlossBlack', *tube(q - n * .004, .0125, .005, up=n, n=8, sq=4))
# ---- roof fin, wipers, washer jets
def fin(P):
    k = np.clip((-.870 - P[:, 2]) / .105, 0, 1); hh = .040 * k**.8; y0 = S.RF(P[:, 2]) - .006; v = np.clip((P[:, 1] - y0) / np.maximum(hh, .004), 0, 1.2)
    return .02 * np.max([np.abs(P[:, 0]) / (.003 + .017 * np.sqrt(np.clip(k * 1.6, 0, 1)) * (1 - .72 * np.clip(v, 0, 1)**.8)) - 1, (P[:, 1] - y0 - hh) / .02, (y0 - .01 - P[:, 1]) / .02, (-.985 + .02 * v - P[:, 2]) / .02, (P[:, 2] + .872) / .02], 0)
Pf, Tf = mesh(fin, (0, 1.27, -1.01), (.03, 1.39, -.85), .0045, 2); put('body', 'Paint', Pf, Tf)
def ws(x, y): return cast(np.stack([x, y, np.full(len(x), 1.3)], 1), (0, 0, -1))
for x0, x1, y1 in ((.56, .02, .975), (-.02, -.54, .970)):
    x = np.linspace(x0, x1, 24); y = np.linspace(.947, y1, 24); q, n = ws(np.abs(x), y); q[:, 0] = x; n[:, 0] = np.abs(n[:, 0]) * np.sign(x); put('body', 'Black', *tube(q + n * .007, .0025, .007, up=n, n=6), mir=False); put('body', 'SatinDark', *tube(q + n * .015, .0060, .0035, up=n, n=8, sq=3), mir=False)
    a = np.array([q[0] + n[0] * .010 + [.0, -.022, .060], q[2] + n[2] * .030, q[12] + n[12] * .022]); s = np.linspace(0, 1, 12)[:, None]; pth = (1-s)**2 * a[0] + 2 * s * (1-s) * a[1] + s * s * a[2]; put('body', 'SatinDark', *tube(pth, np.linspace(.009, .0055, 12), .0045, up=n[2], n=8, sq=3), mir=False)
# ---- plates, exhaust
q, n = frontpt([0], [.440]); put('body', 'Cladding', *rbox([0, .440, q[0, 2] + .004], (.325, .165, .018), .008), mir=False); put('body', 'PlateF', *rbox([0, .440, q[0, 2] + .0145], (.300, .148, .003), .0014), mir=False)
q, n = backpt([0, 0], [.628, .748]); th = np.arctan2(q[1, 2] - q[0, 2], .12); R = rot('x', th); c = q.mean(0); put('body', 'Cladding', *rbox(c - [0, 0, .002], (.335, .172, .014), .006, R), mir=False); put('body', 'PlateR', *rbox(c - [0, 0, .0105], (.300, .148, .003), .0014, R), mir=False)
for sx in (-1, 1): put('body', 'GlossBlack', *rbox([sx * .07, .792, backpt([0], [.79])[0][0, 2] + .002], (.05, .012, .012), .004), mir=False)
P2, T2 = lathe([(-.14, .024), (.030, .026), (.033, .0285), (.030, .031), (-.14, .030)], 32); P2 = np.stack([P2[:, 2], P2[:, 1], -P2[:, 0]], 1); nn = fnorm(P2, T2); put('body', 'Steel', P2 + [.44, .205, -2.105], T2, mir=False); put('body', 'Black', *rbox([.44, .205, -2.03], (.05, .05, .02), .005), mir=False)
# ---- parking permit in the back window
q, n = backpt([-.0 + .47], [1.045]); d = n[0]; put('body', 'Permit', *rbox(q[0] + d * .001, (.070, .060, .0016), .0007, np.stack([unit(np.cross([0, 1, 0], d)), np.cross(d, unit(np.cross([0, 1, 0], d))), d], 1)), mir=False)
# ---- simple cabin so there is something behind the glass
put('body', 'CabinDark', *rbox([0, .24, -.40], (1.48, .05, 2.5), .02), mir=False)
def seat(cx, cz, w, bench=False, by=0.):
    g = lambda c, s, r, ang=0: (lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((P - c) @ rot('x', ang)))
    a = g([cx, .42 + by, cz + .06], (w, .16, .50), .055, -.12); b = g([cx, .72 + by, cz - .235], (w * .94, .56, .14), .055, -.28); k = lambda P: smin(a(P), b(P), .05); V, TT = implicit(k, (cx - w / 2 - .02, .30 + by, cz - .47), (cx + w / 2 + .02, 1.08 + by, cz + .38), .028, 3); put('body', 'Seat', V, TT, normals(k, V, .004), mir=False)
    for hx in ([cx] if not bench else [cx - .38, cx + .38]): V, TT = implicit(g([hx, 1.055 + by * 1.0, cz - .345], (.25, .16, .09), .040, -.18), (hx - .2, .93 + by, cz - .46), (hx + .2, 1.18 + by, cz - .22), .022, 3); put('body', 'Seat', V, TT, mir=False)
seat(.36, .06, .48); seat(-.36, .06, .48); seat(0, -.80, 1.16, bench=True)
shelf = [(-.0, .93, -1.36)]; put('body', 'CabinDark', *rbox([0, .925, -1.36], (1.06, .02, .46), .008), mir=False)
dash = lambda P: smax(smax(smax(P[:, 1] - (.890 - .06 * P[:, 0]**2 - .09 * step(.62, .40, P[:, 2])), .62 - P[:, 1], .06), .40 - P[:, 2] + .3 * (.80 - P[:, 1]), .08), np.maximum(P[:, 2] - .80, np.abs(P[:, 0]) - .66), .04)
Ps, Ts = mesh(dash, (0, .55, .25), (.7, 1.0, .85), .03, 3); put('body', 'CabinDark', Ps, Ts, normals(dash, Ps))
a = np.linspace(0, 2 * np.pi, 40, endpoint=False); R = rot('x', -.42); ring = np.stack([.175 * np.cos(a), .175 * np.sin(a), 0 * a], 1) @ R.T + [.36, .815, .34]; put('body', 'Black', *tube(ring, .014, up=R @ [0, 0, 1.], n=8, closed=True), mir=False); put('body', 'Black', *rbox([.36, .815, .355], (.32, .045, .028), .012, R), mir=False); put('body', 'Black', *rbox([.36, .80, .355], (.12, .11, .04), .02, R), mir=False)
put('body', 'GlossBlack', *rbox([0, .885, .50], (.24, .14, .02), .008, rot('x', .15)), mir=False); put('body', 'Black', *rbox([0, 1.205, .13], (.21, .055, .026), .012), mir=False)
print('all', round(time.time() - t0, 1), sum(len(p[3]) for p in PARTS)); lo = np.min([p[2].min(0) for p in PARTS], 0); hi = np.max([p[2].max(0) for p in PARTS], 0); print(lo.round(3), hi.round(3))
np.save('parts.npy', np.array(PARTS, dtype=object), allow_pickle=True)
W_ = WH.wheel(); C = WH.caliper(); np.save('wheel.npy', np.array([(m, *x) for m, l in W_.items() for x in l], dtype=object), allow_pickle=True); o = np.empty(2, dtype=object); o[0], o[1] = C; np.save('caliper.npy', o, allow_pickle=True)
