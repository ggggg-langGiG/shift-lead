"""The light mesh for the game: right half of the body (mirrored later) + the parts that are not the same left and right + one wheel."""
import os, sys; os.environ['LOWRUN'] = '1'
from pickup import *; from pickup import fr_, HX
LOW = []      # (tag, P, T, N, half?, texel weight, bake pass, in mid?, in lo?)
def low(tag, P, T, N=None, half=True, w=1., ps='skin', mid=True, lo=True):
    P = np.asarray(P, float); T = np.asarray(T, int); N = fnorm(P, T) if N is None else N
    u = np.unique(T); m = np.full(len(P), -1); m[u] = np.arange(len(u)); LOW.append((tag, P[u], m[T], N[u], half, w, ps, mid, lo))
def flat(tag, P, T, **k): P2, T2, N2 = split(np.asarray(P, float), np.asarray(T, int), 35); low(tag, P2, T2, N2, **k)
def cuts(ff, base, gs):
    P, T, l = base
    for g in gs: P, T, l = cut(ff, P, T, g, 'neg', lock=l); P, T, l = compact(P, T, l)
    return P, T
crease = (lambda P: np.where(np.abs(P[:, 0]) > .5, P[:, 1] - S.YS(P[:, 2]), 1.),)
def skinlow(tag, ff, base, gs, tol, off=0., lines=(), **k):
    P, T = cuts(ff, base, gs); P, T = simplify(ff, P, T, tol, lines=lines, maxlen=.9); N = normals(ff, P); low(tag, P + off * N, T, N, **k); return P, T, N
def lbox(tag, x0, x1, y0, y1, z0, z1, skip='', b=0., **k):
    """plain box; skip = sides left out (x X y Y z Z = low/high end)"""
    V = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float); F = {'x': (0, 1, 3, 2), 'X': (4, 6, 7, 5), 'y': (0, 4, 5, 1), 'Y': (2, 3, 7, 6), 'z': (0, 2, 6, 4), 'Z': (1, 5, 7, 3)}
    T = [t for n_, q in F.items() if n_ not in skip for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]; flat(tag, V, T, **k)
TS = .0055
a = skinlow('cab', f, BASE, [neg(AND(DLO, OR(zf, zr))), neg(WS), neg(RW), HOLE, neg(GR), neg(BUMP), lambda P: .42 - Y(P)], TS, lines=crease)
skinlow('grille', f, BASE, [GR], .006, off=-.022, ps='grille'); skinlow('bed', fb, BB, [neg(TOPH), HOLE, neg(BUMR), lambda P: .46 - Y(P)], TS, lines=crease)
for g, nm in ((AND(DLO, zf), 'side'), (AND(DLO, zr), 'side'), (WS, 'front'), (RW, 'back')): skinlow('GLASS', f, BASE, [g], .006, off=-.003, ps='')
x_, y_ = ring_pts([(0, .748, 0), (.540, .748, 0), (.587, .795, 0), (.587, 1.035, 0), (.566, 1.054, 0), (0, 1.054, 0)], 11); K_ = np.array([(0, .748), (.30, .748), (.540, .748), (.587, .795), (.587, 1.035), (.566, 1.054), (.30, 1.054), (0, 1.054)]); q, n = frontpt(K_[:, 0], K_[:, 1]); P, T = tube(q + n * .002, .0125, .010, up=n, n=4, caps=False); flat('frame', P, T, ps='chrome', w=.6, lo=False)
P, T, l = (*BPf, LB); P, T = simplify(S.bumpF, P, T, .005, maxlen=.9); low('bumpF', P, T, normals(S.bumpF, P))
q0 = frontpt([0], [.606], S.bumpF)[0][0]; lbox('plateF', -.1625, .1625, .522, .690, q0[2] - .006, q0[2] + .0145, 'z', half=False, ps='plate', lo=False)
P, T = simplify(fr_, BPr[0], BPr[1], .005, maxlen=.45); P, T, N = mirror(P, T, normals(fr_, P)); low('bumpR', *dent(P, T, N), half=False, ps='skinR')
# the bed's inside
z0, z1 = -1.076, -2.530; xi = HX - .018; yt = topw
hz, hb = S.ZR, .50; V, T = [], []
lbox('bedfloor', 0, xi, FL - .02, FL + .010, z1, z0, 'xXyzZ', ps='liner', w=.7); low('bedside', np.array([(xi, FL, z0), (xi, yt, z0), (xi, FL, z1), (xi, yt, z1)]), [(0, 2, 1), (1, 2, 3)], ps='liner', w=.6)
low('bedback', np.array([(0, FL, z1), (xi, FL, z1), (0, 1.246, z1), (xi, 1.246, z1)]), [(0, 1, 2), (1, 3, 2)], ps='liner', w=.6); low('bedfront', np.array([(0, FL, z0), (xi, FL, z0), (0, yt, z0), (xi, yt, z0)]), [(0, 2, 1), (1, 2, 3)], ps='liner', w=.3)
V = np.array([(x, y, hz + s * d) for x, y, d in ((.585, FL, .49), (.585, .90, .42), (.635, .948, .40), (xi, .952, .40)) for s in (-1, 1)] + [(xi, FL, hz - .50), (xi, FL, hz + .50)]); T = [(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4), (4, 5, 7), (4, 7, 6), (0, 2, 8), (2, 4, 8), (4, 6, 8), (1, 9, 3), (3, 9, 5), (5, 9, 7)]; flat('housing', *orient(V, np.array(T)), ps='liner', w=.6, lo=False)
lbox('toolbody', 0, .765, .94, 1.29, tz - .201, tz + .201, 'xyY', ps='tool', w=.8); lbox('toollid', 0, .864, 1.266, 1.3755, tz - .226, tz + .219, 'x', ps='tool', w=.9)
# small things outside
q, _ = ray('side', [.665], [1.262]); P, T = simplify(mirr, Pm, Tm, .0045); low('mirror', P, T, normals(mirr, P), ps='mirror'); lbox('mirarm', q[0, 0] - .01, .93, 1.235, 1.278, .655, .735, 'xX', ps='mirror', w=.5, lo=False)
for z in S.HANDLES: e = ray('side', [z - .1, z + .1], [1.024])[0][:, 0]; V = np.array([(e[i] + dx, 1.024 + dy_, z + s) for i, s in ((0, -.105), (1, .105)) for dx in (-.004, .031) for dy_ in (-.0175, .0175)]); V[[2, 3], 2] += .012; V[[6, 7], 2] -= .012; flat('handle', *orient(V, np.array([(2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3), (0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5)])), ps='handle', w=.7, mid=False, lo=False)
P, T = tube(np.stack([[.76, .86, .905, .905, .86, .76], np.full(6, .372), [.88, .82, .70, -.80, -.92, -.98]], 1), .036, .026, n=6, sq=2.6); low('step', P, T, ps='step', w=.6, lo=False)
xs = np.array([0, .3, .6, .80]); q, n = frontpt(xs, .50, S.bumpF); q[:, 1] = .398 + .035 * (xs / .8)**4; q[:, 2] -= .085; P, T = tube(q, .018, .050, up=np.tile([0, 1., 0], (4, 1)), n=4, caps=False); flat('dam', P, T, ps='dam', w=.5, lo=False)
for zc in (S.ZF - .475, S.ZR - .475): lbox('flap', .685, .895, .24, .48, zc - .006, zc + .006, 'xXyY', ps='flap', w=.6, lo=False)
lbox('hook', .496, .514, .396, .458, 2.36, 2.414, 'zY', ps='hook', w=.4, mid=False, lo=False)
for x in (0, .17, .52): c = ray('top', [x], [.255])[0][0]; (lambda V: flat('marker', *orient(V, np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (1, 5, 7), (1, 7, 3)])), ps='marker', w=.5, half=x > 0, mid=False, lo=False))(np.array([(c[0] + sx * (.044 - .006 * k), c[1] - .004 + .026 * k, c[2] + sz * (.024 - .005 * k)) for sx in (-1, 1) for sz in (-1, 1) for k in (0, 1)]))
def dark(tag, P, T, N=None, **k): low(tag, P, T, N, ps=k.pop('ps', 'dark'), w=k.pop('w', .12), **k)
for x0, x1, y1 in ((.66, .04, 1.315), (-.02, -.62, 1.310)):
    x = np.linspace(x0, x1, 5); q, n = cast(np.stack([np.abs(x), np.linspace(1.278, y1, 5), np.full(5, 1.7)], 1), (0, 0, -1)); q[:, 0] = x; n[:, 0] *= np.sign(x); P, T = tube(q + n * .013, .008, .010, up=n, n=3, caps=False); dark('wiper', P, T, half=False, mid=False, lo=False)
    A = np.array([q[0] + n[0] * .012 + [0, -.036, .080], q[1] + n[1] * .034, q[2] + n[2] * .024]); P, T = tube(A, .009, .005, n=3, caps=False); dark('wiper', P, T, half=False, mid=False, lo=False)
q, n = ray('top', [.785], [1.28]); q = q[0] * [-1, 1, 1]; P, T = tube([q, q + [0, .62, -.09]], [.0045, .002], n=3, caps=False); dark('aerial', P, T, half=False, mid=False, lo=False)
lbox('hitch', -.045, .045, .41, .50, -2.75, -2.55, 'Z', ps='dark', w=.12, half=False, lo=False)
P2, T2 = lathe([(-.03, .012), (.022, .013), (.030, .024), (.050, .022), (.068, .0001)], 7); low('ball', np.stack([P2[:, 1], P2[:, 0], P2[:, 2]], 1) + [0, .460, -2.862], T2[:, ::-1], ps='steelbit', w=.5, half=False, mid=False, lo=False); lbox('tongue', -.026, .026, .430, .463, -2.895, -2.75, 'Z', ps='steelbit', w=.4, half=False, lo=False)
# unit numbers (plain dark shapes, so they are not mirrored)
def lowdigit(ch, h, w, t):
    V, T = [], []
    def bar(a, b, c, d): k = len(V); V.extend([a, b, c, d]); T.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])
    if ch == '0':
        c = .022; o = [(c, 0), (w - c, 0), (w, c), (w, h - c), (w - c, h), (c, h), (0, h - c), (0, c)]; ci = c * .55; i = [(ci + t, t), (w - ci - t, t), (w - t, ci + t), (w - t, h - ci - t), (w - ci - t, h - t), (ci + t, h - t), (t, h - ci - t), (t, ci + t)]
        for k in range(8): bar(o[k], o[(k + 1) % 8], i[(k + 1) % 8], i[k])
    else: bar((0, h - t), (w, h - t), (w, h), (0, h)); bar((w - t * 1.15, h - t), (w * .22, 0), (w * .22 + t * 1.1, 0), (w, h - t))
    return np.array(V, float), np.array(T)
digit = lowdigit
def mid(grp, mat, P, T, N): dark('number', P + N * .0025, T, N, half=False, ps='ink', w=.10, mid=True, lo=False)
import pickup as PK; PK.digit = lowdigit; PK.mid = mid
PK.number(PK.onside(1), 'a'); PK.number(PK.onside(-1), 'a')
PK.number(lambda u, v: (lambda q: (q[0] * np.column_stack([np.where(u > .50, -1, 1), 0 * u + 1, 0 * u + 1]), q[1]))(ray('back', np.abs(u - .50), .822 + v, fb)), 'a', .085, .053, .014)
# dark things: wheel wells, underside, lining, seats, dash, steering wheel
for zc in (S.ZF, S.ZR):
    a = np.linspace(-.12, np.pi + .12, 11); r0 = np.stack([S.YW + .458 * np.sin(a), zc + .458 * np.cos(a)], 1); V = np.concatenate([np.column_stack([np.full(11, x), r0]) for x in (.50, .893)] + [[[.50, S.YW, zc]]]); T = [t for i in range(10) for t in ((i, i + 11, i + 12), (i, i + 12, i + 1))]
    N = fnorm(V, np.array(T)); c = np.array([.5, S.YW, zc]); T = np.array(T) if ((c - V) * N * [0, 1, 1]).sum() > 0 else np.array(T)[:, ::-1]; dark('well', V, T); D = np.array([(22, i, i + 1) for i in range(10)]); D = D if fnorm(V, D)[22, 0] > 0 else D[:, ::-1]; dark('well', V, D, lo=False)
lbox('under', 0, .84, .415, .46, -1.00, .96, 'xY', ps='dark', w=.10); lbox('under', 0, .50, .42, .50, .96, 2.30, 'xYz', ps='dark', w=.10); lbox('under', 0, .50, .42, .50, -2.52, -1.00, 'xYZ', ps='dark', w=.10); lbox('gap', 0, .80, .46, .80, -1.03, -.995, 'xXyYzZ'[:1] + 'X', ps='dark', w=.1, mid=False, lo=False) if 0 else None
P, T = cuts(f, BASE, [neg(DLO), neg(WS), neg(RW), lambda P: 1.16 - Y(P), lambda P: Z(P) - 1.0]); P, T = simplify(f, P, T, .010, maxlen=.9); N = normals(f, P); dark('lining', P - N * .020, T[:, ::-1], -N, lo=False)
lbox('cabfloor', 0, .84, .60, .62, -.98, .95, 'xXyzZ', ps='dark', w=.1, lo=False)
def seatlow(cx, cz, w, bench, **k):
    y = .185; t = -.22 if not bench else -.10; V = []
    s0, s1 = .56 + y - .085, .56 + y + .085; zf_, zb = cz + .31, cz - .20
    V = [(zf_, s0 + .03), (zf_, s1 + .02), (cz - .10, s1 - .02), (cz - .16 + np.sin(t) * .52, 1.38), (cz - .16 + np.sin(t) * .52 - .13, 1.38), (zb - .10, s0)]
    h2 = [(cx - w / 2, cx + w / 2)][0]; A = np.array([(x, yy, zz) for x in h2 for zz, yy in V]); T = [(i, (i + 1) % 6, (i + 1) % 6 + 6) for i in range(5)] + [(i, (i + 1) % 6 + 6, i + 6) for i in range(5)] + [(0, 2, 1), (0, 5, 2), (5, 4, 3), (5, 3, 2)] + [(6, 7, 8), (6, 8, 11), (11, 9, 10), (11, 8, 9)]
    P2, T2 = orient(A, np.array(T)); flat('seat', P2, T2, ps='ink2', w=.12, **k)
    for hx in ([cx] if not bench else [.42]): zz = cz - (.325 if not bench else .27); lbox('head', hx - .13, hx + .13, 1.37, 1.54, zz - .045, zz + .045, 'y', ps='ink2', w=.12, **k)
seatlow(.41, .06, .52, False, lo=False); seatlow(.335, -.64, .67, True, lo=False)
P, T = simplify(dash, Ps, Ts, .02); dark('dash', P, T, normals(dash, P), lo=False)
a = np.linspace(0, 2 * np.pi, 12, endpoint=False); P, T = tube(np.stack([.19 * np.cos(a), .19 * np.sin(a), 0 * a], 1) @ rot('x', -.42).T + [.41, 1.115, .455], .016, up=rot('x', -.42) @ [0, 0, 1.], n=3, closed=True); dark('steer', P, T, half=False, mid=False, lo=False)
# one wheel, at the origin
n_ = 28; prof = [(.112, .230), (.1255, .285), (.1205, .345), (.102, .3745), (-.102, .3745), (-.1205, .345), (-.112, .232)]; P, T = lathe(prof, n_); T = T[:, ::-1]; low('WHEEL', P, T, ps='tyre', half=False, w=.85)
P, T = lathe([(.118, .229), (.104, .208), (.080, .080), (.0945, .040), (.099, .0001)], n_); P2, T2, N2 = split(P, T, 50); N2 = N2 if N2[:, 0].mean() > 0 else -N2; T2 = T2 if (fnorm(P2, T2)[:, 0].mean() > 0) else T2[:, ::-1]; low('WHEEL', P2, T2, N2, ps='rim', half=False, w=1.3)
V = np.concatenate([[[-.10, 0, 0]], np.stack([np.full(14, -.112), .235 * np.sin(np.linspace(0, 2 * np.pi, 14, endpoint=False)), .235 * np.cos(np.linspace(0, 2 * np.pi, 14, endpoint=False))], 1)]); T = np.array([(0, 1 + i, 1 + (i + 1) % 14) for i in range(14)]); T = T if fnorm(V, T)[0, 0] < 0 else T[:, ::-1]; low('WHEEL', V, T, ps='wdark', half=False, w=.1)
tot = {}
for t, P, T, N, h2, *_ in LOW: tot[t] = tot.get(t, 0) + len(T) * (4 if t == 'WHEEL' else 2 if h2 else 1)
print(sum(tot.values()), dict(sorted(tot.items(), key=lambda a: -a[1]))); np.save('low.npy', np.array(LOW, dtype=object), allow_pickle=True)
