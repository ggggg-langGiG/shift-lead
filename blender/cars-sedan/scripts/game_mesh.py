"""Light meshes for the game version: hi / mid / lo, all on one texture atlas.  ->  low.npy   (no Blender needed)
A chart is a flat view of the car: side, top, nose (rolled round the corner), tail (same), wheel face, tyre strip, swatches."""
import sys, time; sys.path.insert(0, '.')
from kit import *; from simplify import simplify; import sedan_shape as S
f = S.body; X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
src = open('sedan.py').read(); a, b = src.index('uF = lambda'), src.index('t0 = time.time()'); exec(src[a:b])          # same outlines as the detailed car
px = 1024.
def box(u, v, u0, u1, v0, v1, x0, y0, x1, y1):
    """metres -> atlas; picture boxes in pixels from the top left"""
    return np.stack([(x0 + (u - u0) / (u1 - u0) * (x1 - x0)) / px, 1 - (y1 - (v - v0) / (v1 - v0) * (y1 - y0)) / px], 1)
CH = dict(side=lambda P: box(Z(P), Y(P), -1.75, 1.75, .13, 1.31, 4, 4, 762, 284), top=lambda P: box(Z(P), X(P), -2.14, 2.12, 0, .86, 4, 292, 762, 440), front=lambda P: box(uF(P), Y(P), -.06, 1.43, .15, .81, 4, 450, 508, 842), rear=lambda P: box(uR(P), Y(P), -.06, 1.43, .15, .965, 516, 450, 1020, 842),
 wheel=lambda P: box(-P[:, 2], P[:, 1], -.224, .224, -.224, .224, 770, 4, 1020, 254), plate=lambda P: box(P[:, 0], P[:, 1], -.150, .150, -.074, .074, 774, 262, 1016, 382))
SW = ['Paint', 'Cladding', 'GlossBlack', 'SatinDark', 'Chrome', 'Black', 'CabinDark', 'Seat', 'Steel', 'RimDark', 'Permit', 'RimFace', 'MirrorGlass', 'Disc', 'Caliper', 'Tyre']
def swatch(n, k): i = SW.index(n); return np.tile([(524 + 62 * (i % 8) + 28) / px, 1 - (856 + 82 * (i // 8) + 38) / px], (k, 1))
gF = lambda P: np.maximum(1.45 + .62 * (Y(P) - .50) - Z(P), Y(P) - (S.HD(Z(P)) - .085 * X(P)**2 - .006)); gR = lambda P: np.maximum(Z(P) + 1.535 + .35 * (Y(P) - .50), Y(P) - (S.HD(Z(P)) - .085 * X(P)**2 - .040)); gU = lambda P: Y(P) - (S.BT(Z(P)) + .012)
xs_ = lambda z: np.interp(z, [-1.74, -1.5, -1.3, -.9, -.2, .27, .73, .95, 1.5, 1.72], [.87, .68, .575, .49, .50, .575, .70, .752, .75, .87]); gT = lambda P: X(P) - xs_(Z(P))
def region(P): return np.select([gU(P) < 0, gF(P) < 0, gR(P) < 0, gT(P) < 0], ['under', 'front', 'rear', 'top'], 'side')
only = lambda g, *o: (lambda P: np.where(np.min([q(P) for q in o], 0) < -1e-4, 1., g(P)))
LINES = [gU, only(gF, gU), only(gR, gU), only(gT, gU, gF, gR)]; CR = lambda P: np.where(X(P) > .5, Y(P) - S.YS(Z(P)), 1.)
def welded(P, T, tol, maxlen, crease): return simplify(f, P, T, tol, lines=LINES + ([only(CR, gF, gR, gT)] if crease else []), maxlen=maxlen, rounds=220)
Qs = []                 # current level: (material 'body'|'glass', P, T, N, UV)
def put(m, P, T, N=None, uv=None, mir=False, sw=None):
    N = fnorm(P, T) if N is None else N; uv = swatch(sw, len(P)) if sw else (np.zeros((len(P), 2)) if uv is None else uv)
    if mir: s = np.array([-1, 1, 1]); T = np.concatenate([T, T[:, ::-1] + len(P)]); P, N, uv = np.concatenate([P, P * s]), np.concatenate([N, N * s]), np.concatenate([uv, uv])
    Qs.append((m, P, T, N, uv))
def charts(P, T):
    u, a, b, t = gU(P), gF(P), gR(P), gT(P); mx = lambda *g: np.max([q[T].max(1) for q in g], 0)
    v = np.array([mx(u), mx(a, -u), mx(b, -u), mx(t, -a, -b, -u), mx(-t, -a, -b, -u)]); n = np.abs(unit(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]))); hz = np.maximum(n[:, 0], n[:, 2])
    r = np.array(['under', 'front', 'rear', 'top', 'side'])[np.argmin(np.where(v < 1e-4, 0, .01 + v + .06 * (1 - np.array([n[:, 1] * 0 - .5, hz, hz, n[:, 1], n[:, 0]]))), 0)]; out = []
    for c in np.unique(r):
        p, t = compact(P, T[r == c]); n = normals(f, p); p2 = p.copy()
        # points shared across a seam may sit a hair outside the box: fine, there is a margin
        out.append((c, p, t, n, swatch('Black', len(p)) if c == 'under' else CH[c](p)))
    return out
def base(h):
    P, T = mesh(f, *S.BOX, h); lock = np.zeros(len(P), bool)
    for g in (gU, gF, gR, gT, CR): P, T, lock = cut(f, P, T, g, lock=lock)
    P, T, lock = cut(f, P, T, HOLE, 'neg', lock=lock); P, T, lock = compact(P, T, lock); G = {}
    for n, g in (('door', DLO), ('ws', WS), ('rw', RW)):
        p, t, _ = cut(f, P, T, g, 'neg', lock=lock); G[n] = compact(p, t)
        P, T, lock = cut(f, P, T, neg(g), 'neg', lock=lock); P, T, lock = compact(P, T, lock)
    return P, T, G
def low_wheel(n, full, dish=True):
    """one wheel round its own middle, outside to +x: list of (part, P, T, N, uv)"""
    R, rr, h, o = .310, .214, .100, -.0175; out = []
    pr = [(.094 + o, rr - .002), (h, rr + .050), (h - .010, R - .009), (h - .026, R), (-(h - .026), R), (-(h - .010), R - .009), (-h, rr + .050), (-(.09 + o), rr - .002)] if full else [(.094 + o, rr - .002), (h, rr + .055), (h - .016, R), (-(h - .016), R), (-h, rr + .05)][:4 if n < 10 else 5]
    pr = np.array(pr); arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]); arc = np.minimum(arc / .365, 1); m = n // 2
    for half in range(2):
        a = np.pi * (half + np.linspace(0, 1, m + 1)); P = np.stack([np.repeat(pr[:, 0], m + 1), (pr[:, 1][:, None] * np.sin(a)).ravel(), (pr[:, 1][:, None] * np.cos(a)).ravel()], 1); T = quads(len(pr), m + 1); N = fnorm(P, T)
        if (N * (P * [0, 1, 1])).sum() < 0: T = T[:, ::-1]
        d = np.gradient(pr, axis=0); nx, nr = d[:, 1], -d[:, 0]; l = np.hypot(nx, nr); nx, nr = (nx / l), (nr / l); s = np.sign(nr[len(pr) // 2]); N = unit(np.stack([np.repeat(nx * s, m + 1), (nr[:, None] * s * np.sin(a)).ravel(), (nr[:, None] * s * np.cos(a)).ravel()], 1))
        uv = np.stack([(4 + np.tile(np.linspace(0, 1, m + 1), len(pr)) * 504) / px, 1 - (1020 - np.repeat(arc, m + 1) * 164) / px], 1); out.append((f'tyre{half}', P, T, N, uv))
    if not full:
        a = np.linspace(0, 2 * np.pi, n, endpoint=False); P = np.concatenate([[[.050, 0, 0]] if dish else [[.07, 0, 0]], np.stack([0 * a + .094 + o, (rr + .002) * np.sin(a), (rr + .002) * np.cos(a)], 1)]); T = np.array([(0, i + 1, (i + 1) % n + 1) for i in range(n)]); N = fnorm(P, T)
        if N[0, 0] < 0: T = T[:, ::-1]; N = -N
        out.append(('disc', P, T, N, CH['wheel'](P))); return out
    lip = [(.094 + o, rr - .002), (.1095 + o, rr + .003), (.099 + o, rr - .012)]; P, T = lathe(lip, n); N = fnorm(P, T); T, N = (T, N) if N[:, 0].mean() > 0 else (T[:, ::-1], -N); out.append(('lip', P * [1, 1.004, 1.004], T, N, swatch('RimFace', len(P))))
    P, T = lathe([(.099 + o, rr - .012), (.02 + o, rr - .032)], n); out.append(('barrel', P, T, fnorm(P, T), swatch('RimDark', len(P)))); q = P * [0, 1, 1]
    if (out[-1][3] * q).sum() > 0: out[-1] = ('barrel', P, T[:, ::-1], -out[-1][3], out[-1][4])
    for r0, r1, x, sw in ((0, .146, .010, 'Disc'), (.146, rr - .02, -.01, 'Black')):
        k = 16; a = np.linspace(0, 2 * np.pi, k, endpoint=False); P = np.stack([np.full(2 * k, x), np.concatenate([(r0 + .03) * np.sin(a) if r0 == 0 else r0 * .98 * np.sin(a), r1 * np.sin(a)]), np.concatenate([(r0 + .03) * np.cos(a) if r0 == 0 else r0 * .98 * np.cos(a), r1 * np.cos(a)])], 1); T = quads(2, k, False, True); N = fnorm(P, T); T, N = (T, N) if N[:, 0].mean() > 0 else (T[:, ::-1], -N); out.append(('disk', P, T, N, swatch(sw, 2 * k)))
    rs = np.array([.034, .085, .140, .185, rr - .011]); t = (rs - .034) / (rr - .012 - .034); face = o + .078 + .021 * t**1.5 - .007 * np.sin(np.pi * np.clip(t, 0, 1)); W = .0265 - .0055 * np.sin(np.pi * np.clip(t, 0, 1)**.8) + .016 * t**6 + .004 * (1 - np.clip(t, 0, 1))**4
    for s in range(5):
        ang = 2 * np.pi * s / 5 + np.pi / 2; c, sn = np.cos(ang), np.sin(ang); mk = lambda x, y, r: np.stack([x, r * sn + y * c, r * c - y * sn], -1)
        P = np.concatenate([mk(face - .001, -W, rs), mk(face, 0 * W, rs), mk(face - .001, W, rs)]); T = quads(3, 5); N = fnorm(P, T); T, N = (T, N) if N[:, 0].mean() > 0 else (T[:, ::-1], -N); out.append(('spoke', P, T, N, CH['wheel'](P)))
        for e in (-1, 1): P = np.concatenate([mk(face - .001, e * W, rs), mk(face - .034, e * W * 1.1, rs)]); T = quads(2, 5); N = fnorm(P, T); w = np.array([0, c, -sn]) * e; T, N = (T, N) if (N @ w).mean() > 0 else (T[:, ::-1], -N); out.append(('spokeside', P, T, N, swatch('RimDark', len(P))))
    P, T = lathe([(o + .052, .064), (o + .0755, .054), (o + .0765, .028), (o + .082, .024), (o + .083, .0001)], 12); N = fnorm(P, T); T, N = (T, N) if N[:, 0].mean() > 0 else (T[:, ::-1], -N); out.append(('hub', P, T, N, CH['wheel'](P))); return out
def liner(P0, T0, tol, off):
    """dark inside of the cabin seen through the windows"""
    P, T = P0, T0
    for g in (lambda P: Z(P) - .93, lambda P: -1.62 - Z(P), lambda P: .30 - Y(P)): P, T, _ = cut(f, P, T, g, 'neg'); P, T = compact(P, T)
    P, T = simplify(f, P, T, tol, lam=.02, rounds=150, maxlen=1.5); N = normals(f, P); put('body', P - N * off, T[:, ::-1], -N, mir=True, sw='CabinDark'); print('liner', 2 * len(T))
t0 = time.time(); P0, T0, G = base(.024); print('base', len(T0), round(time.time() - t0, 1), flush=True)
raw = np.load('parts.npy', allow_pickle=True); OUT = {}
def thin(P, T, tol, lam=.012, fn=None):
    """any closed little shape: weld, then simplify on its own flat faces"""
    k = np.round(P * 2e4).astype(np.int64); _, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); P, T = P[i], inv.reshape(-1)[T]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; return P, T
def implic(fn, lo, hi, h, tol, lam=.03): P, T = implicit(fn, lo, hi, h, 3); P, T = simplify(fn, P, T, tol, lam=lam, rounds=150, maxlen=2); return P, T, normals(fn, P, .003)
MC = (.885, .985, .585)
def mirf(P):
    u = (P[:, 0] - MC[0]) / .086; v = (P[:, 1] - MC[1] - .010 * u) / (.054 - .006 * u); w = (P[:, 2] - (MC[2] - .030 * u)) / .062
    wz = np.where(w > 0, w / 1.12, w / .36); return .045 * ((np.abs(u)**2.9 + np.abs(v)**2.7 + np.abs(wz)**np.where(w > 0, 2.1, 4))**(1 / 2.8) - 1)
def seat(cx, cz, w, tol):
    if tol > .02:
        for c, s_, an in (([cx, .42, cz + .06], (w, .16, .50), -.12), ([cx, .72, cz - .235], (w * .94, .56, .14), -.28), *(([hx, 1.055, cz - .345], (.25, .16, .09), -.18) for hx in ([cx] if w < 1 else [cx - .38, cx + .38]))):
            v = np.array([(i, j, k) for i in (-.5, .5) for j in (-.5, .5) for k in (-.5, .5)]) * s_ @ rot('x', an).T + c; t = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]); put('body', *split(*orient(v, t[4:] if s_[1] > .5 or s_[1] < .2 else t), 40), sw='Seat')
        return
    g = lambda c, s, r, ang=0: (lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((P - c) @ rot('x', ang)))
    a = g([cx, .42, cz + .06], (w, .16, .50), .055, -.12); b = g([cx, .72, cz - .235], (w * .94, .56, .14), .055, -.28); k = lambda P: smin(a(P), b(P), .05); put('body', *implic(k, (cx - w / 2 - .02, .30, cz - .47), (cx + w / 2 + .02, 1.08, cz + .38), .03, .022, .010), sw='Seat')
    for hx in ([cx] if w < 1 else [cx - .38, cx + .38]): put('body', *implic(g([hx, 1.055, cz - .345], (.25, .16, .09), .040, -.18), (hx - .2, .93, cz - .46), (hx + .2, 1.18, cz - .22), .022, .014, .008), sw='Seat')
def plates(full=True, o=0.):
    for mname, back in (('PlateF', 0), ('PlateR', 1)):
        P = next(np.asarray(p[2], float) for p in raw if p[1] == mname); c = P.mean(0) + [0, 0, -o if back else o]; t = P[P[:, 1] > c[1] + .05][:, 2].mean() - P[P[:, 1] < c[1] - .05][:, 2].mean(); ti = np.arctan2(t, .145); e = -1 if back else 1; up = np.array([0, np.cos(ti), np.sin(ti)]); rt = np.array([e, 0, 0.]); n = np.cross(rt, up); v = np.array([[-.150, -.074], [.150, -.074], [.150, .074], [-.150, .074]]); fr = np.array([c + n * .0015 + rt * a + up * b for a, b in v]); q = np.array([c + n * .0010 + rt * a * 1.08 + up * b * 1.13 for a, b in v]); bk = q - n * .016
        put('body', fr, np.array([(0, 1, 2), (0, 2, 3)]), np.tile(n, (4, 1)), CH['plate'](np.column_stack([v, 0 * v[:, 0]])))
        if not full: continue
        V = np.concatenate([q, bk]); T = [(0, 1, 2), (0, 2, 3)]
        for i in range(4): j = (i + 1) % 4; T += [(i, i + 4, j + 4), (i, j + 4, j)]
        put('body', *orient(V, np.array(T)), sw='Cladding')
def LINE_():
    """the bright window line as a thin ribbon"""
    dl = roundpoly([(.640, .922, .012), (.110, 1.216, .16), (-.25, 1.246, .5), (-.72, 1.238, .5), (-1.02, 1.180, .12), (-1.262, .990, .02), (-1.225, .968, .02), (-.7, .950, .4), (0, .932, .4)], 0, 5); ln = np.linalg.norm(np.diff(np.concatenate([dl, dl[:1]]), axis=0), axis=1) > .012; dl = dl[ln]; dl = np.concatenate([a_ + (b_ - a_) * np.linspace(0, 1, max(int(np.ceil(np.hypot(*(b_ - a_)) / .16)), 1), endpoint=False)[:, None] for a_, b_ in zip(dl, np.roll(dl, -1, 0))]); tg = unit(np.roll(dl, -1, 0) - np.roll(dl, 1, 0)); no = np.stack([tg[:, 1], -tg[:, 0]], 1); no = no if ((no * (dl - dl.mean(0))).sum(1)).mean() > 0 else -no; rows = []
    for d_ in (.0095, .0215): e_ = dl + no * d_; q = np.stack([0 * e_[:, 0], e_[:, 1], e_[:, 0]], 1); q[:, 0] = project_x(q); rows.append(q)
    V = np.concatenate(rows); nn = normals(f, V); T = quads(2, len(dl), False, True); T = T if (fnorm(V, T) * nn).sum() > 0 else T[:, ::-1]; put('body', V + nn * .0045, T, nn, mir=True, sw='Chrome'); print('line', 2 * len(T), end=' ')
def well(n):
    for zc in (S.ZF, S.ZR):
        a = np.linspace(-.46, np.pi + .46, n); P = []
        for x in (.50, .84):
            q = np.stack([np.full(n, x), S.YW + .3505 * np.sin(a), zc + .3505 * np.cos(a)], 1)
            if x > .6: k = project_x(q); q[:, 0] = k
            P.append(q)
        P = np.concatenate(P); T = quads(2, n); N = fnorm(P, T); c = np.array([0, S.YW, zc])
        if ((c - P) * N * [0, 1, 1]).sum() < 0: T, N = T[:, ::-1], -N
        put('body', P, T, N, mir=True, sw='Black'); V = np.concatenate([[[.50, S.YW, zc]], P[:n]]); T = np.array([(0, i, i + 1) for i in range(1, n)]); N = fnorm(V, T); T = T if N[:, 0].mean() > 0 else T[:, ::-1]; put('body', V, T, np.tile([1., 0, 0], (len(V), 1)), mir=True, sw='Black')
def project_x(q):
    p = np.stack([np.full(len(q), 1.2), np.maximum(q[:, 1], .19), q[:, 2]], 1)
    for _ in range(90): p[:, 0] -= np.maximum(f(p) * .8, -.01)
    return p[:, 0] - .001
BASE0 = (P0, T0)
for lev, tol, gt, ml in (('hi', .0032, .004, .5), ('mid', .008, .008, .7), ('lo', .022, .03, 1.2)):
    Qs.clear(); P, T = welded(*BASE0, tol, ml, lev == 'hi'); BASE0 = (P, T) if lev == 'mid' else BASE0; n0 = 2 * len(T); cs = charts(P, T)
    if lev == 'hi': BK = [(c, p, t, n, u) for c, p, t, n, u in cs if c != 'under']
    for c, p, t, n, u in cs: put('body', p, t, n, u, mir=True)
    for g in G.values(): p, t = simplify(f, *g, gt, maxlen=1.2, rounds=110); n = normals(f, p); put('glass', p - n * .003, t, n, mir=True)
    print(lev, 'skin', n0, 'glass', sum(len(q[2]) for q in Qs if q[0] == 'glass'), end=' ')
    well({'hi': 14, 'mid': 8, 'lo': 7}[lev]); liner(P0, T0, *{'hi': (.014, .035), 'mid': (.035, .075)}[lev]) if lev != 'lo' else None
    print('sofar', sum(len(q[2]) for q in Qs), end=' ')
    P, T, N = implic(mirf, (.79, .90, .52), (.98, 1.07, .68), .013, {'hi': .003, 'mid': .010, 'lo': .02}[lev]); k = N[:, 2] < -.80; face = k[T].all(1); put('body', *compact(P, T[~face], N), mir=True, sw='Paint'); put('body', *compact(P, T[face], N), mir=True, sw='MirrorGlass') if face.any() else None
    if lev == 'lo': plates(False, .02)
    if lev != 'lo':
        n = 6 if lev == 'hi' else 4; put('body', *tube([(.70, .938, .585), (.80, .945, .585), (.875, .960, .582)], [.032, .028, .024], [.011, .011, .013], up=(0, 1, 0), n=n, caps=False), mir=True, sw='Cladding'); plates(True, 0. if lev == 'hi' else .012); seat(.36, .06, .48, .012 if lev == 'hi' else .03); seat(-.36, .06, .48, .012 if lev == 'hi' else .03); seat(0, -.80, 1.16, .012 if lev == 'hi' else .03)
        print('seats', sum(len(q[2]) for q in Qs), end=' ')
        dash = lambda P: smax(smax(smax(P[:, 1] - (.890 - .06 * P[:, 0]**2 - .09 * step(.62, .40, P[:, 2])), .62 - P[:, 1], .06), .40 - P[:, 2] + .3 * (.80 - P[:, 1]), .08), np.maximum(P[:, 2] - .80, np.abs(P[:, 0]) - .66), .04); p, t = mesh(dash, (0, .55, .25), (.7, 1.0, .85), .035, 3); p, t = simplify(dash, p, t, .025, lam=.012, rounds=150, maxlen=2); put('body', p, t, normals(dash, p), mir=True, sw='CabinDark')
        put('body', np.array([[-.66, .27, .9], [.66, .27, .9], [.66, .27, -1.5], [-.66, .27, -1.5]]), np.array([(0, 1, 2), (0, 2, 3)]), np.tile([0, 1., 0], (4, 1)), sw='CabinDark')
        for m_, P, T, N in [(p[1], np.asarray(p[2], float), np.asarray(p[3], int), None) for p in raw if p[1] == 'Permit']: c = P.mean(0); n = np.array([0, .72, -.69]); up = np.array([0, .69, .72]); rt = np.array([-1., 0, 0]); q = np.array([c + n * .001 + rt * a + up * b for a, b in ((-.035, -.03), (.035, -.03), (.035, .03), (-.035, .03))]); q = q; put('body', q, np.array([(0, 1, 2), (0, 2, 3)]), np.tile(n, (4, 1)), sw='Permit')
    if lev != 'lo':
        LINE_()
    if lev == 'hi':
        a = np.linspace(0, 2 * np.pi, 12, endpoint=False); R = rot('x', -.42); put('body', *tube(np.stack([.175 * np.cos(a), .175 * np.sin(a), 0 * a], 1) @ R.T + [.36, .815, .34], .014, up=R @ [0, 0, 1.], n=4, closed=True), sw='GlossBlack'); put('body', *tube([(.20, .812, .345), (.52, .812, .345)], .022, .012, n=4), sw='GlossBlack')
        yy = np.array([.945, 1.225]); zz = -.9425 - .10 * (yy - .97); q = project_x(np.stack([0 * zz, yy, zz], 1)); put('body', *tube(np.stack([q - .001, yy, zz], 1), .0125, .003, up=(1, .4, 0), n=4, caps=False), mir=True, sw='GlossBlack')
        for z in S.HANDLES:
            y = .790 + .012 * (z < -.5); zz = z + np.array([-.088, -.062, .062, .088]); q = project_x(np.stack([0 * zz, 0 * zz + y, z + np.array([-.105, -.105, .105, .105])], 1)); put('body', *tube(np.stack([q + [.0, .018, .018, .0], 0 * zz + y, zz], 1), [.010, .014, .014, .010], .007, up=(1, 0, 0), n=6), mir=True, sw='Paint')
        for x0, x1, y1 in ((.56, .02, .975), (-.02, -.54, .970)):
            x = np.linspace(x0, x1, 5); p = np.stack([np.abs(x), np.linspace(.947, y1, 5), np.full(5, 1.3)], 1)
            for _ in range(90): p[:, 2] -= np.maximum(f(p) * .8, -.01)
            n = normals(f, p); p[:, 0] = x; n[:, 0] = np.abs(n[:, 0]) * np.sign(x); put('body', *tube(p + n * .009, .007, .009, up=n, n=4, caps=False), sw='SatinDark')
            pth = np.array([p[0] + n[0] * .010 + [0, -.022, .055], p[1] + n[1] * .024, p[2] + n[2] * .020]); put('body', *tube(pth, [.010, .007, .006], .005, up=n[1], n=4, caps=False), sw='SatinDark')
        y0 = float(S.RF(-.9)); V = np.array([(.012, y0 - .012, -.90), (-.012, y0 - .012, -.90), (-.021, y0 - .018, -.995), (.021, y0 - .018, -.995), (.004, y0 + .026, -.980), (-.004, y0 + .026, -.980), (0, y0 - .008, -.862)]); T = np.array([(6, 0, 4), (6, 4, 5), (6, 5, 1), (0, 3, 4), (1, 5, 2), (3, 2, 5), (3, 5, 4)]); q_, t_, n_ = split(V, T, 50); put('body', q_, t_, n_, sw='Paint')
        P2, T2 = lathe([(-.14, .030), (.030, .0305), (.030, .025), (-.05, .024)], 10); P2 = np.stack([P2[:, 2], P2[:, 1], -P2[:, 0]], 1); N2 = fnorm(P2, T2); put('body', P2 + [.44, .205, -2.105], T2 if (N2[10:20] * (P2[10:20] * [1, 1, 0])).sum() > 0 else T2[:, ::-1], sw='Steel')
    wl = low_wheel(*{'hi': (24, True), 'mid': (14, False), 'lo': (8, False)}[lev]); OUT[lev] = list(Qs); OUT[lev + '_wheel'] = wl
    nb = sum(len(q[2]) for q in Qs); nw = sum(len(q[2]) for q in wl); print(lev, 'body', nb, 'wheel', nw, 'total', nb + 4 * nw, round(time.time() - t0, 1), flush=True)
OUT['bake'] = BK; o = np.empty(1, dtype=object); o[0] = OUT; np.save('low.npy', o, allow_pickle=True)
