import sys, time; sys.path.insert(0, '.')
from kit import *; import coupe_shape as S, wheel as WH; from lines import *
f = S.body; H = float(next((a[2:] for a in sys.argv if a.startswith('h=')), .02))
PARTS = []            # (group, material, P, T, N)
def put(grp, mat, P, T, N=None, mir=True):
    if N is None: N = fnorm(P, T)
    if mir: P, T, N = mirror(P, T, N)
    PARTS.append((grp, mat, P, T, N))
t0 = time.time(); P, T = mesh(f, *S.BOX, H); lock = np.zeros(len(P), bool)
P, T, lock = cut(f, P, T, lambda P: np.where(X(P) > .5, Y(P) - S.YS(Z(P)), 1.), lock=lock)
P, T, lock = cut(f, P, T, lambda P: np.where((X(P) > .5) & (np.abs(Z(P)) < .85), Y(P) - S.YL(Z(P)) + .012, 1.), lock=lock)
P, T, lock = cut(f, P, T, lambda P: np.where((Y(P) > .7) & (Z(P) > .3), STRIPE(P), 1.), lock=lock); BASE = (P, T, lock)
pan = lambda clips, base=None, **k: panel(f, base or BASE, clips, **k)
def one(grp, mat, clips, both=True, **k): put(grp, mat, *pan(clips, **k), mir=both)
def wall(G, d, mat='Black', gap=.004, grp='body'):
    P1, T1, N1 = pan([G], gap=gap, r=.001, depth=d); k = (N1[T1].mean(1) * normals(f, P1[T1].mean(1))).sum(1) < .3; put(grp, mat, P1, T1[k][:, ::-1], -N1)
# ---- paint
P1, T1, N1 = pan([HOOD, neg(SCOOP)]); c = P1[T1].mean(1); k = STRIPE(c) < 0; put('body', 'StripeBlack', *compact(P1, T1[k], N1)); put('body', 'Paint', *compact(P1, T1[~k], N1))
one('body', 'Paint', [FEND, neg(DF), neg(HOOD), neg(COWL), neg(CLAD), neg(BF), neg(LF), HOLE, *map(neg, VENT)])
one('body', 'Paint', [BF, neg(HOOD), neg(CLAD), neg(LF), neg(GR), neg(IN), neg(DUCT), HOLE])
one('DoorL', 'Paint', [DF, neg(DLOX), neg(CLAD)])
one('body', 'Paint', [neg(DF), neg(FEND), neg(DLOX), neg(WSX), neg(COWL), neg(TL), neg(LR), neg(BAND), neg(BR), neg(CLAD), neg(HOOD), HOLE, lambda P: RW(P) * -1 + .010])
one('body', 'Paint', [BR, neg(CLAD), neg(LR), neg(DIFF), HOLE]); one('body', 'Paint', [TL])
# ---- satin black below: sills, chin, diffuser
one('body', 'SatinBlack', [AND(CLAD, neg(DIFF)), HOLE], off=.006, r=.003, gap=.002)
one('body', 'SatinBlack', [DIFF], off=-.012, r=.002, gap=.002, depth=.03)
one('body', 'SatinBlack', [COWL], off=-.005)
# ---- glass with black trim
zf, zq = (lambda P: -.612 + .25 * (Y(P) - 1.0) - Z(P)), (lambda P: Z(P) + .640 - .25 * (Y(P) - 1.0))
one('DoorL', 'Glass', [DLO, zf], off=-.004, gap=.001, r=.001); one('body', 'GlassDark', [DLO, zq], off=-.004, gap=.001, r=.001)
one('body', 'GlossBlack', [DLOX, neg(AND(DLO, zf)), neg(AND(DLO, zq))], gap=.0015, r=.0015, off=-.0005, depth=.010)
one('body', 'Glass', [WS], off=-.0035, gap=.001, r=.001); one('body', 'GlossBlack', [WSX, neg(WS), neg(COWL)], gap=.001, r=.001, off=-.0025)
one('body', 'GlassDark', [RW], off=-.0035, gap=.001, r=.001); one('body', 'GlossBlack', [lambda P: RW(P) - .010, neg(RW)], gap=.001, r=.001, off=-.0025)
print('panels', round(time.time() - t0, 1), flush=True)
def cast(p, d, n=70):
    p = np.atleast_2d(np.array(p, float)); d = unit(np.array(d, float))
    for _ in range(n): p = p + np.clip(f(p) * .8, -.01, .1)[:, None] * d
    return p, normals(f, p)
def skin(us, ys, back=False):
    """points at perimeter coordinate u (nose or tail) and height y"""
    us = np.atleast_1d(np.asarray(us, float)); ys = np.broadcast_to(ys, us.shape); a = np.linspace(0, np.pi / 2, 90); s = -1 if back else 1; m, k = len(us), 90
    dd = np.stack([np.sin(a), 0 * a, s * np.cos(a)], 1); o = np.zeros((m, k, 3)); o[..., 1] = ys[:, None]; o[..., 2] = s * 1.40; D = np.broadcast_to(dd, (m, k, 3)); p = (o + D * 1.1).reshape(-1, 3); D = -D.reshape(-1, 3)
    for _ in range(40): p = p + np.maximum(f(p) * .8, -.01)[:, None] * D
    v = (uR if back else uF)(p).reshape(m, k); p = p.reshape(m, k, 3); v0 = np.maximum(us, v[:, 0]); q = project(f, np.array([[np.interp(v0[i], v[i], p[i, :, j]) for j in range(3)] for i in range(m)]), 2); return q, normals(f, q)
def grid(a, b, c): a = np.atleast_1d(np.asarray(a, float)); return a, np.broadcast_to(b, a.shape), np.full(a.shape, c)
def frontpt(x, y): a, b, c = grid(x, y, 2.4); return cast(np.stack([a, b, c], 1), (0, 0, -1))
def backpt(x, y): a, b, c = grid(x, y, -2.4); return cast(np.stack([a, b, c], 1), (0, 0, 1))
def sidept(z, y): a, b, c = grid(z, y, 1.2); return cast(np.stack([c, b, a], 1), (-1, 0, 0))
def toppt(x, z): a, b, c = grid(x, z, 1.6); return cast(np.stack([a, c, b], 1), (0, -1, 0))
# ---- head lamps: clear cover, black bucket, two square lens units, a light blade along the bottom that hooks up at the outer end
one('body', 'LampGlass', [LF], gap=.003, r=.0015, depth=.008); one('body', 'LampBlack', [LF], off=-.050, gap=.004, r=.002); wall(LF, .055, 'LampBlack')
uu = np.array([.500, .60, .72, .82, .925, .972, .992]); yy = np.array([.613, .608, .606, .610, .634, .652, .678]); s = np.linspace(0, 1, 40); sp = lambda v: spline(np.linspace(0, 1, 7), v)(s); q, n = skin(sp(uu), sp(yy)); put('body', 'LampWhite', *tube(q - n * .014, .0055, .004, up=n, n=8, sq=3))
q, n = skin([.590, .735, .865], [.652, .655, .660]); th = np.linspace(0, 2 * np.pi, 40, endpoint=False)
for i in range(3):
    d = unit(np.array([.22 + .13 * i, 0, 1.])); R = np.stack([np.cross([0, 1, 0], d), [0, 1, 0], d], 1); c = q[i] - n[i] * .032; e = .32; hw = (.055, .055, .040)[i]
    sq = lambda a: np.stack([np.sign(np.cos(th)) * np.abs(np.cos(th))**e * hw * a, np.sign(np.sin(th)) * np.abs(np.sin(th))**e * .0255 * a], 1); ci = lambda r: np.stack([np.cos(th) * r, np.sin(th) * r], 1)
    def ring(secs, mat, mk):
        V = np.concatenate([np.column_stack([mk(a), np.full(40, b)]) for a, b in secs]); TT = quads(len(secs), 40, False, True); P2 = V @ R.T + c; nn = fnorm(P2, TT); put('body', mat, P2, TT if (nn @ d).mean() > 0 else TT[:, ::-1])
    ring([(1.04, -.012), (1.04, .012), (.97, .014), (.93, .010)], 'SatinDark', sq); ring([(.93, .010), (.62, -.010), (.30, -.012)], 'LampBlack', sq); ring([(.0215, -.012), (.0215, .003), (.0195, .004), (.018, -.004)], 'Chrome', ci)
    ring([(max(.0185 * np.sin(a), 1e-5), -.010 + .015 * np.cos(a)) for a in np.linspace(np.pi / 2, 0, 7)], 'LensGlass', ci); ring([(.0185, -.0115), (.0001, -.0115)], 'LampClear', ci)
# ---- grille: open mesh of slanted slats in a dark hole
one('body', 'Black', [GR], off=-.060, gap=.002, r=.002); wall(GR, .065, 'GlossBlack')
def bar(us, ys, w, d, mat, sink=.012, mir=True, sq=4, back=False): q, n = skin(us, ys, back); put('body', mat, *tube(q - n * sink, w, d, up=n, n=8, sq=sq), mir=mir)
gb, gt = [.285, .440], [.528, .592]
for y in (.552, .580, .608, .636, .662):
    um = .285 + (y - .528) / (.592 - .528) * .155 if y < .592 else .440 + (y - .592) / .090 * .032; bar(np.linspace(-.047, um + .004, 26), np.full(26, y), .0036, .012, 'GlossBlack', .016)
for u in np.arange(.0, .47, .052):
    lo = .528 if u < .285 else np.interp(u, [.285, .440, .472], [.528, .592, .676]); bar(np.linspace(max(u - .010, -.047), u + .012, 4), np.linspace(lo + .001, .678, 4), .0030, .010, 'GlossBlack', .019)
def frame(pts, mat, w, d, lift, back=False, n=80, u0=-.047):
    Q = roundpoly(pts, .02); k = Q[:, 0] > u0; Q = Q[k]; Q = np.concatenate([[[u0, Q[0, 1]]], Q, [[u0, Q[-1, 1]]]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); s = np.linspace(0, L[-1], n); q, nn = skin(np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1]), back); q[[0, -1], 0] = -.001; put('body', mat, *tube(q + nn * lift, w, d, up=nn, n=8, caps=False))
frame([(-.5, .526, 0), (.286, .526, .02), (.442, .591, .015), (.4745, .684, .01), (.36, .680, .03), (-.5, .672, 0)], 'SatinDark', .0042, .0045, 0)
one('body', 'Black', [IN], off=-.050, gap=.002, r=.002); wall(IN, .055)
for y in (.292, .322, .352, .382): um = np.interp(y, [.262, .405], [.42, .50]); bar(np.linspace(-.047, um, 26), np.full(26, y), .0036, .012, 'SatinBlack', .020)
one('body', 'GlossBlack', [DUCT], off=-.045, gap=.002, r=.002); wall(DUCT, .050, 'SatinBlack')
for u, a, b in ((.76, .305, .372), (.83, .305, .415), (.895, .31, .448)): bar([u - .012, u, u + .010], [a, (a + b) / 2, b], .0040, .010, 'GlossBlack', .020)
# ---- chin blade and side skirts
u = np.linspace(-.047, 1.17, 60); q, n = skin(u, np.full(60, .186)); n[:, 1] = 0; n = unit(n); q[0, 0] = -.001; ext = .020 * (1 - step(.9, 1.17, u)) + .002; q = q + n * (ext - .020)[:, None]; q[:, 1] = .166; put('body', 'SatinBlack', *tube(q, .034, .0055, up=(0, 1, 0), n=10, sq=4, caps=True))
z = np.linspace(.86, -.80, 50); q, n = sidept(z, np.full(50, .185)); q[:, 0] += .001 + .012 * np.sin(np.linspace(0, np.pi, 50))**.4; q[:, 1] = .168; put('body', 'SatinBlack', *tube(q, .024, .0075, up=(0, 1, 0), n=10, sq=4))
# ---- vents
for v in VENT: one('body', 'Black', [v], off=-.030, gap=.001, r=.001); wall(v, .034, 'GlossBlack', .001)
one('body', 'Black', [SCOOP], off=-.020, gap=.001, r=.001); wall(SCOOP, .024, 'GlossBlack', .001)
# ---- tail: two stacked light blades each side, black band between
one('body', 'LampRed', [LR], gap=.004, r=.002, depth=.012); one('body', 'LampRedInner', [LR], off=-.034, gap=.004, r=.002); wall(LR, .045, 'LampRedInner', .003)
one('body', 'GlossBlack', [BAND], off=-.010, gap=.003, r=.002)
for a, b, y0, y1, ye in ((.300, 1.010, .748, .755, .752), (.285, .985, .693, .686, .714)):
    uu = np.linspace(a, b, 30); bar(uu, np.interp(uu, [a, .78, b], [y0, y1, ye]), .0085, .004, 'LampRedLit', .012, back=True); 
for i in range(5): u = .37 + .075 * i; q, n = skin([u, u + .050], [.7205, .7205], True); put('body', 'LampClear' if i > 2 else 'LampRedInner', *tube(q - n * .013, .010, .004, up=n, n=8, sq=5))
# ---- dark lining, wheel wells
Pi, Ti, li = BASE
for g in (neg(DLO), neg(WS), neg(RW), HOLE, neg(OR(LF, LR, GR, IN, DUCT)), neg(OR(SCOOP, *VENT))): Pi, Ti, li = cut(f, Pi, Ti, lambda P, g=g: g(P) - .008, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
Ni = normals(f, Pi); put('body', 'CabinDark', Pi - Ni * .022, Ti, Ni); put('body', 'CabinDark', Pi - Ni * .024, Ti[:, ::-1], -Ni)
for zc, ra in ((S.ZF, S.RA + .004), (S.ZR, S.RA + .012)):
    a = np.linspace(-.42, np.pi + .42, 40); xi = .46; pr = [np.stack([np.full(40, x), S.YW + ra * np.sin(a), zc + ra * np.cos(a)], 1) for x in (xi, .6, .74)]
    q, n = sidept(zc + ra * np.cos(a), np.maximum(S.YW + ra * np.sin(a), .16)); pr.append(np.stack([q[:, 0] - .014, S.YW + ra * np.sin(a), zc + ra * np.cos(a)], 1))
    V = np.concatenate(pr); TT = quads(4, 40); nn = fnorm(V, TT); c = np.array([0, S.YW, zc]); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put('body', 'Black', V, TT)
    V = np.concatenate([[[xi, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, 40)]); nn = fnorm(V, TT); put('body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
# ---- mirrors: slim, on a stalk from the door
MC = np.array([.872, .945, .475])
def mir_(P):
    u = (P[:, 0] - MC[0]) / .082; v = (P[:, 1] - MC[1] - .014 * u) / (.046 + .006 * u); w = (P[:, 2] - (MC[2] - .026 * u)) / .058; wz = np.where(w > 0, w / 1.15, w / .42); return .04 * ((np.abs(u)**3.2 + np.abs(v)**3.0 + np.abs(wz)**np.where(w > 0, 2.2, 4))**(1 / 3.) - 1)
Pm, Tm = implicit(mir_, (.775, .87, .39), (.97, 1.02, .56), min(.008, H * .5)); L0 = np.zeros(len(Pm), bool); mp = lambda clips, mat, **k: put('DoorL', mat, *panel(mir_, (Pm, Tm, L0), clips, **k))
lip = lambda P: .922 + .10 * (P[:, 0] - MC[0]) - P[:, 1]; bk = lambda P: P[:, 2] - (MC[2] - .0175 - .317 * (P[:, 0] - MC[0])); face = lambda P: np.maximum(bk(P), ((np.abs((P[:, 0] - MC[0]) / .070)**3.5 + np.abs((P[:, 1] - MC[1] - .17 * (P[:, 0] - MC[0])) / .036)**3.5)**(1 / 3.5) - 1) * .04)
mp([lip, neg(face)], 'Paint', gap=.0025, r=.0015, depth=.006); mp([neg(lip), neg(face)], 'GlossBlack', gap=.0025, r=.0015, depth=.006); mp([face], 'MirrorGlass', gap=.002, r=.001, off=-.005); mp([face], 'Black', gap=.0, r=.001, off=-.008)
put('DoorL', 'GlossBlack', *tube([(.700, .905, .470), (.770, .912, .474), (.835, .920, .480)], [.026, .021, .020], [.010, .008, .009], up=(0, 1, 0), n=14, sq=3))
# ---- door handle, fuel flap ring
z = S.HANDLES[0]; zz = z + np.linspace(-.082, .082, 21); base = np.interp(zz, [z - .1, z + .1], [sidept([z - .1], .792)[0][0, 0], sidept([z + .1], .792)[0][0, 0]]); t = np.abs(np.linspace(-1, 1, 21)); put('DoorL', 'Paint', *tube(np.stack([base + .015 - .016 * t**5, np.full(21, .794), zz], 1), .0125 - .003 * t**4, .0060, up=(1, 0, 0), n=14, sq=3.2))
Q = roundpoly([(-1.005, .862), (-1.012, .772), (-1.122, .782), (-1.115, .872)], .022); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([Q, Q[:1]]), axis=0), axis=1))]); Qc = np.concatenate([Q, Q[:1]]); s = np.linspace(0, L[-1], 48, endpoint=False); q, n = sidept(np.interp(s, L, Qc[:, 0]), np.interp(s, L, Qc[:, 1])); put('body', 'Black', *tube(q - n * .0008, .0016, .0014, up=n, n=6, closed=True), mir=False)
# ---- wipers
def ws(x, y): return cast(np.stack([x, y, np.full(len(x), 1.4)], 1), (0, 0, -1))
for x0, x1, y1 in ((.545, .02, .930), (-.02, -.50, .926)):
    x = np.linspace(x0, x1, 24); y = np.linspace(.908, y1, 24); q, n = ws(np.abs(x), y); q[:, 0] = x; n[:, 0] *= np.sign(x); put('body', 'Black', *tube(q + n * .007, .0025, .007, up=n, n=6), mir=False); put('body', 'SatinDark', *tube(q + n * .015, .0055, .0035, up=n, n=8, sq=3), mir=False)
    a = np.array([q[0] + n[0] * .010 + [.0, -.022, .060], q[2] + n[2] * .030, q[12] + n[12] * .022]); s = np.linspace(0, 1, 12)[:, None]; put('body', 'SatinDark', *tube((1-s)**2 * a[0] + 2 * s * (1-s) * a[1] + s * s * a[2], np.linspace(.008, .005, 12), .004, up=n[2], n=8, sq=3), mir=False)
# ---- plates, exhausts, diffuser fins, high brake light
q, n = frontpt([0], [.44]); put('body', 'SatinBlack', *rbox([0, .425, q[0, 2] + .005], (.295, .150, .016), .007), mir=False); put('body', 'PlateF', *rbox([0, .425, q[0, 2] + .0145], (.272, .134, .003), .0014), mir=False)
q, n = backpt([0, 0], [.46, .60]); a = np.arctan2(q[1, 2] - q[0, 2], .14); R = rot('x', a); c = q.mean(0); put('body', 'SatinBlack', *rbox(c - [0, 0, .003], (.315, .170, .012), .006, R), mir=False); put('body', 'PlateR', *rbox(c - [0, 0, .0105], (.272, .134, .003), .0014, R), mir=False)
for dx in (0, .098):
    P2, T2 = lathe([(-.10, .028), (.030, .032), (.034, .035), (.030, .039), (-.10, .037)], 36); P2 = np.stack([P2[:, 2] * 1.10, P2[:, 1], -P2[:, 0]], 1); put('body', 'Chrome', P2 + [.385 + dx, .252, -2.105], T2); put('body', 'Black', *rbox([.385 + dx, .252, -2.05], (.056, .052, .02), .004))
for x in (.0, .10, .20, .29): q, n = backpt([x, x], [.225, .325]); c = q.mean(0); put('body', 'SatinBlack', *rbox(c + [0, -.012, .012], (.007, .105, .070), .003), mir=x > 0)
q = np.stack([np.linspace(-.11, .11, 9), np.full(9, 1.192), np.zeros(9)], 1); q2, n2 = backpt(np.abs(q[:, 0]), 1.196); q2[:, 0] = q[:, 0]; put('body', 'LampRed', *tube(q2 - n2 * .010, .0045, .003, up=n2, n=8, sq=4), mir=False)
# ---- cabin
put('body', 'CabinDark', *rbox([0, .24, -.35], (1.40, .04, 2.2), .02), mir=False)
def seat(cx, cz, w, bench=False):
    def g(c, s, r, ang=0): return lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((P - c) @ rot('x', ang))
    up = .06 if bench else 0; hh = .50 if bench else .58
    a = g([cx, .42 + up, cz + .06], (w, .15, .46), .05, -.12); b = g([cx, .69 + up, cz - .215], (w * .92, hh, .13), .05, -.30); k = lambda P: smin(a(P), b(P), .04); V, TT = implicit(k, (cx - w / 2 - .02, .28, cz - .46), (cx + w / 2 + .02, 1.06, cz + .33), .028, 3); put('body', 'Seat', V, TT, normals(k, V, .004), mir=False)
    if not bench:
        V, TT = implicit(g([cx, 1.035, cz - .335], (.23, .155, .085), .04, -.18), (cx - .17, .92, cz - .44), (cx + .17, 1.15, cz - .22), .022, 3); put('body', 'Seat', V, TT, mir=False)
        for sx in (-1, 1): put('body', 'Stitch', *rbox([cx + sx * w * .22, .70, cz - .142], (.012, .40, .012), .004, rot('x', -.30)), mir=False)
seat(.345, -.10, .45); seat(-.345, -.10, .45); seat(0, -.86, 1.05, bench=True)
dash = lambda P: smax(smax(smax(P[:, 1] - (.872 - .05 * P[:, 0]**2 - .08 * step(.62, .42, P[:, 2])), .64 - P[:, 1], .05), .40 - P[:, 2] + .3 * (.76 - P[:, 1]), .06), np.maximum(P[:, 2] - .66, np.abs(P[:, 0]) - .62), .035)
Ps, Ts = mesh(dash, (0, .55, .3), (.7, .95, .72), .03, 3); put('body', 'CabinDark', Ps, Ts, normals(dash, Ps))
a = np.linspace(0, 2 * np.pi, 40, endpoint=False); R = rot('x', -.38); c = np.array([.345, .785, .30]); put('body', 'Black', *tube(np.stack([.160 * np.cos(a), .160 * np.sin(a), 0 * a], 1) @ R.T + c, .013, up=R @ [0, 0, 1.], n=8, closed=True), mir=False); put('body', 'Black', *rbox(c + [0, 0, .012], (.30, .04, .025), .010, R), mir=False); put('body', 'Black', *rbox(c + [0, -.02, .012], (.10, .10, .04), .018, R), mir=False)
put('body', 'GlossBlack', *rbox([0, .870, .50], (.24, .10, .02), .008, rot('x', .15)), mir=False); put('body', 'Black', *rbox([0, 1.155, .06], (.20, .052, .024), .010), mir=False)
PARTS_ = [(g, m, P.astype('f4'), T.astype('i4'), N.astype('f4')) for g, m, P, T, N in PARTS]
print('all', round(time.time() - t0, 1), sum(len(p[3]) for p in PARTS)); np.save(next((a[4:] for a in sys.argv if a.startswith('out=')), 'parts.npy'), np.array(PARTS_, dtype=object), allow_pickle=True)
WF, cf = WH.wheel(wd=.205, dish=.0); WRr, cr = WH.wheel(wd=.262, dish=.030)
np.save('wheel.npy', np.array([(a, m, *x) for a, W in ((0, WF), (1, WRr)) for m, l in W.items() for x in l], dtype=object), allow_pickle=True); np.save('caliper.npy', np.array([*WH.caliper(), cf, cr], dtype=object), allow_pickle=True)
