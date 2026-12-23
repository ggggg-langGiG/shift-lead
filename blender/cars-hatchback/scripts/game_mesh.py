"""Light meshes for the game, from the same formula and cut lines: game.npy = list of (level, group, swatch or chart, P, T, N, UV or None)."""
import sys, time; sys.path.insert(0, '.')
from lines import *; from simplify import simplify; f = S.body; OUT = []; t0 = time.time()
def put(lv, grp, mat, P, T, N=None, uv=None, mir=True):
    N = fnorm(P, T) if N is None else N
    if mir:
        c = P[:, 0] < 1e-6; n = len(P); P2, T2, N2 = mirror(P, T, N); uv = uv if uv is None else np.concatenate([uv, uv[~c]]); P, T, N = P2, T2, N2
    OUT.append((lv, grp, mat, P, T, N, uv))
def count(lv): return sum(len(o[4]) for o in OUT if o[0] == lv and o[1] == 'body') + 4 * sum(len(o[4]) for o in OUT if o[0] == lv and o[1] == 'wheel')
P, T = mesh(f, *S.BOX, .026); L = np.zeros(len(P), bool); CR = lambda P: np.where((X(P) > .5) & (Z(P) < 1.95) & (Z(P) > -1.92), Y(P) - S.YS(Z(P)), 1.); P, T, L = cut(f, P, T, CR, lock=L); BASE = (P, T, L)
def region(clips, gap=.0058, tol=.0016, lam=.012, base=BASE):
    P, T, l = base
    for g in clips:
        P, T, l = cut(f, P, T, (lambda Q, g=g: g(Q) + gap / 2), 'neg', lock=l); P, T, l = compact(P, T, l)
    P, T = simplify(f, P, T, tol, lam, lines=(CR,)); return P, T, normals(f, P)
def strip(P, T, N, d=.014):
    """a black turned-in strip round the edge, so shut lines are real, dark gaps"""
    D = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); n = len(P); k = D[:, 0].astype(np.int64) * n + D[:, 1]; kr = D[:, 1].astype(np.int64) * n + D[:, 0]; B = D[~np.isin(k, kr)]; B = B[~((P[B[:, 0], 0] < 1e-6) & (P[B[:, 1], 0] < 1e-6))]
    u = np.unique(B); m = np.full(n, -1); q = len(u); m[u] = np.arange(q); B = m[B]; return np.concatenate([P[u], P[u] - N[u] * d]), np.concatenate([np.stack([B[:, 1], B[:, 0], B[:, 0] + q], 1), np.stack([B[:, 1], B[:, 0] + q, B[:, 1] + q], 1)]), np.concatenate([N[u], N[u]])
def one(mat, clips, off=0, turn=True, tol=.0016, lam=.012, uv=None, mir=True, lv='hi'):
    P, T, N = region(clips, tol=tol, lam=lam); U = None if uv is None else uv(P); P = P + off * N
    if turn: put(lv, 'body', 'Black', *strip(P, T, N), mir=mir)
    put(lv, 'body', mat, P, T, N, U, mir)
BLK = OR(SILL, SKF, SKR, lambda P: np.maximum(Y(P) - .205, np.abs(Z(P)) - 1.95)); low = [neg(BLK), HOLE]; TOL = float(next((a[2:] for a in sys.argv if a.startswith('t=')), .0050)); LAM = TOL * 3.2; k = dict(tol=TOL, lam=LAM)
one('Paint', [HOODR, HOODF, COWLL], **k); one('Paint', [FEND, neg(DF), neg(HOOD), neg(COWL), neg(BF), neg(LF)] + low, **k); one('Paint', [BF, neg(HOOD), neg(LF), neg(GR), neg(FOG), neg(IN)] + low, **k)
for D in (DF, DR): one('Paint', [D, neg(DLOX)] + low, **k)
one('Paint', [neg(DF), neg(DR), neg(FEND), neg(DLOX), neg(WSX), neg(COWL), neg(TG), neg(LR), neg(BR), neg(HOOD)] + low, **k); one('Paint', [BR, neg(TG), neg(LR)] + low, **k); one('Paint', [TG, neg(LR), lambda P: .012 - RW(P)] + low, **k)
one('Cladding', [BLK, HOLE, neg(IN), neg(FOG)], off=.004, turn=False, tol=.007, lam=.03); one('Cladding', [COWL], off=-.006, turn=False, tol=.004, lam=.03)
zf, zr = (lambda P: -.180 - Z(P)), (lambda P: Z(P) + .250); g = dict(off=-.003, turn=False, tol=.003, lam=.03)
for w in ([DLOX, zf], [DLOX, zr], [WSX, neg(COWL)], [lambda P: RW(P) - .012]): one('Glass', w, **g)
one('GlossBlack', [DLOX, neg(zf), neg(zr)], off=-.001, turn=False, tol=.004, lam=.03)
box = lambda u, v, a: (lambda P: np.stack([(u(P) - a[0]) / (a[1] - a[0]), (v(P) - a[2]) / (a[3] - a[2])], 1))
CH = dict(LF=box(uF, Y, (.39, 1.29, .580, .795)), LR=box(uR, Y, (.39, 1.24, .730, .935)), GR=box(X, Y, (0, .41, .575, .685)), IN=box(X, Y, (0, .56, .225, .480)), FOG=box(uF, Y, (.67, 1.02, .245, .575)))
for n, G in dict(LF=LF, LR=LR, GR=GR, IN=IN, FOG=FOG).items(): one(n, [G], off=-.002, turn=False, tol=.004, lam=.02, uv=CH[n])
# dark lining seen through gaps and windows, wheel wells, cabin
P, T = mesh(f, *S.BOX, .045); Pi, Ti, Ni = region([neg(DLO), neg(WS), neg(RW), lambda P: HOLE(P) + .010, neg(OR(LF, LR, GR, IN, FOG))], gap=.02, tol=.013, lam=.013, base=(P, T, np.zeros(len(P), bool))); put('hi', 'body', 'CabinDark', Pi - Ni * .034, Ti, Ni); put('hi', 'body', 'CabinDark', Pi - Ni * .040, Ti[:, ::-1], -Ni)
def well(lv, n):
    for zc in (S.ZF, S.ZR):
        a = np.linspace(-.42, np.pi + .42, n); pr = [np.stack([np.full(n, x), S.YW + .369 * np.sin(a), zc + .369 * np.cos(a)], 1) for x in (.50, .872)]; V = np.concatenate(pr); TT = quads(2, n); c = np.array([0, S.YW, zc]); nn = fnorm(V, TT); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put(lv, 'body', 'Black', V, TT)
        V = np.concatenate([[[.50, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, n)]); nn = fnorm(V, TT); put(lv, 'body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
well('hi', 14)
def bx(lv, mat, c, s, R=None, mir=True, skip=()):
    s = np.array(s) / 2; P, T, N = [], [], []
    for i in range(3):
        for g in (-1, 1):
            if (i, g) in skip: continue
            u, v = (i + 1) % 3, (i + 2) % 3; q = np.zeros((4, 3)); q[:, u] = s[u] * np.array([-1, 1, 1, -1]); q[:, v] = s[v] * np.array([-1, -1, 1, 1]); q[:, i] = g * s[i]; b = 4 * len(P); t = np.array([[0, 1, 2], [0, 2, 3]]) + b; T.append(t if g > 0 else t[:, ::-1]); P.append(q); n = np.zeros((4, 3)); n[:, i] = g; N.append(n)
    P, T, N = np.concatenate(P), np.concatenate(T), np.concatenate(N)
    if R is not None: P, N = P @ R.T, N @ R.T
    put(lv, 'body', mat, P + np.array(c), T, N, mir=mir)
for x, w, z in ((.36, .46, .0), (.30, .58, -.86)): bx('hi', 'Seat', (x, .44, z + .06), (w, .17, .52), rot('x', -.12), skip=((1, -1),)); bx('hi', 'Seat', (x, .755, z - .235), (w * .94, .60, .13), rot('x', -.24), skip=((1, -1),)); bx('hi', 'Seat', (x + .02, 1.125, z - .345), (.24, .16, .09), rot('x', -.15), skip=((1, -1),))
bx('hi', 'CabinDark', (.34, .80, .70), (.70, .20, .36), rot('x', .1), skip=((1, -1), (0, -1), (0, 1))); a = np.linspace(0, 2 * np.pi, 14, endpoint=False); R = rot('x', -.42); C = np.array([.36, .865, .40]); put('hi', 'body', 'Black', *tube(np.stack([.18 * np.cos(a), .18 * np.sin(a), 0 * a], 1) @ R.T + C, .014, up=R @ [0, 0, 1.], n=4, closed=True), mir=False); bx('hi', 'Black', C + [0, 0, .015], (.33, .05, .03), R, False)
# mirrors, handles, spoiler, fin, wipers, plates, exhausts, blades
src = open('hatch.py').read(); ns = dict(globals()); ns['MO'] = np.array([.955, 1.008, .640]); cut_ = src[src.index('def mir(P):'):src.index('Pm, Tm = implicit')]; exec(cut_, ns); mirf = ns['mir']; MO = ns['MO']
for lv, hh in (('hi', .042), ('mid', .055)):
    P, T = implicit(mirf, MO - [.125, .095, .08], MO + [.125, .095, .115], hh, 3)
    for g, m in ((lambda P: MO[2] - .0225 - .345 * (P[:, 0] - MO[0]) - P[:, 2], 'GlossBlack'), (lambda P: P[:, 2] - (MO[2] - .0225 - .345 * (P[:, 0] - MO[0])), 'MirrorGlass')):
        A, B, l = cut(mirf, P, T, g, 'neg'); A, B, l = compact(A, B, l)
        if m == 'MirrorGlass':       # flat glass: a fan over the rim
            D = np.concatenate([B[:, [0, 1]], B[:, [1, 2]], B[:, [2, 0]]]); k_ = D[:, 0] * 100000 + D[:, 1]; D = D[~np.isin(k_, D[:, 1] * 100000 + D[:, 0])]; c0 = A[np.unique(D)].mean(0); A = np.concatenate([A, [c0]]); B = np.column_stack([D, np.full(len(D), len(A) - 1)]); A, B = compact(A, B)
        put(lv, 'body', m, A, B, normals(mirf, A) if m == 'GlossBlack' else np.tile(unit(np.array([-.32, 0, -1.])), (len(A), 1)))
bx('hi', 'Cladding', (.845, .945, .648), (.13, .024, .055), rot('z', .22)); bx('mid', 'Cladding', (.845, .945, .648), (.13, .024, .055), rot('z', .22))
exec(src[src.index('def cast('):src.index('def skin(')] + src[src.index('frontpt ='):src.index('def wall(')], ns); frontpt, backpt, sidept = ns['frontpt'], ns['backpt'], ns['sidept']
for z in S.HANDLES:
    b = sidept([z - .11, z + .11], [.828, .828])[0][:, 0]; zz = z + np.array([-.094, -.07, .07, .094]); put('hi', 'body', 'Paint', *tube(np.stack([np.interp(zz, [z - .115, z + .115], b) + [0, .017, .017, 0], np.full(4, .828), zz], 1), .0145, .0072, up=(1, 0, 0), n=6))
def spoiler(lv, xs):
    q = []
    for x in xs:
        w = max(0, (x - .50) / .08); r = lambda z: S.RF(z) - .115 * x * x; z0, z1 = -1.52, -1.862 + .15 * x * x + .05 * w * w; lift = lambda z: .010 + .026 * step(-1.60, -1.86, z) - .012 * w * w
        lo = .020 + .045 * step(.44, .56, x); q.append([(x, r(z0) + .006, z0), (x, r(-1.68) + lift(-1.68), -1.68), (x, r(z1) + lift(z1), z1), (x, r(z1) + .008 - .25 * lo, z1 + .004), (x - .015 * w, r(-1.72) - lo, -1.70 + .02 * w), (x, r(-1.60) - .03, -1.58)])
    q = np.array(q); P = q.reshape(-1, 3); T = quads(len(xs), 6); n = fnorm(P, T); T = T if n[1, 1] > 0 else T[:, ::-1]; e = (len(xs) - 1) * 6; cap = np.array([(e, e + i, e + i + 1) for i in range(1, 5)]); nn = np.cross(P[cap[1, 1]] - P[cap[1, 0]], P[cap[1, 2]] - P[cap[1, 0]]); cap = cap if nn[0] > 0 else cap[:, ::-1]
    put(lv, 'body', 'Paint', *split(P, np.concatenate([T, cap]), 38))
spoiler('hi', [0, .16, .32, .44, .50, .55, .578]); spoiler('mid', [0, .3, .50, .575]); spoiler('lo', [0, .565])
bx('hi', 'LampRedInner', (0, S.RF(-1.84) + .006, -1.861), (.30, .010, .008), mir=False, skip=((2, 1), (0, 1), (0, -1)))
put('hi', 'body', 'GlossBlack', *split(np.array([[0, 1.448, -1.365], [.004, 1.445, -1.385], [-.004, 1.445, -1.385], [0, 1.384, -1.25], [.024, 1.38, -1.40], [-.024, 1.38, -1.40]]), np.array([[3, 0, 1], [3, 1, 4], [3, 2, 0], [3, 5, 2], [0, 2, 1], [1, 2, 5], [1, 5, 4]])), mir=False)
wsx = lambda x, y: cast(np.stack([x, y, np.full(len(x), 1.5)], 1), (0, 0, -1)); cast = ns['cast']
for x0, x1, y1 in ((.600, .02, 1.010), (-.02, -.560, 1.004)):
    x = np.linspace(x0, x1, 5); y = np.linspace(.976, y1, 5); q, n = wsx(np.abs(x), y); q[:, 0] = x; put('hi', 'body', 'SatinDark', *tube(q + n * .012, .007, .011, up=n, n=4), mir=False); s = np.array([q[0] + n[0] * .010 + [0, -.030, .070], q[1] + n[1] * .032, q[2] + n[2] * .026]); put('hi', 'body', 'SatinDark', *tube(s, .009, .006, up=n[1], n=4), mir=False)
q, n = backpt(np.array([0, .34]), np.array([1.022, 1.039])); put('hi', 'body', 'SatinDark', *tube(q + n * .008, .0065, .011, up=n, n=4), mir=False)
def plate(lv, c, R, back):
    s = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]); V = np.column_stack([s * [.1525, .076], np.zeros(4)]); d = 1
    if back: V[:, 0] *= -1
    N = np.tile([0, 0, -1. if back else 1.], (4, 1)); put(lv, 'body', 'PLATE', V @ R.T + c, np.array([[0, 1, 2], [0, 2, 3]]), N @ R.T, (s + 1) / 2, False)
q, n = frontpt([0], [.505]); zpf = q[0, 2]; q, n = backpt([0, 0], [.605, .755]); Rb = rot('x', np.arctan2(q[1, 2] - q[0, 2], .15)); cb = q.mean(0)
for lv in ('hi', 'mid', 'lo'):
    plate(lv, np.array([0, .505, zpf + .016]), np.eye(3), False); plate(lv, cb - [0, 0, .013], Rb, True)
bx('hi', 'Cladding', (0, .505, zpf + .004), (.33, .168, .022), mir=False, skip=((2, -1),)); bx('hi', 'Cladding', cb - [0, 0, .004], (.35, .19, .016), Rb, False, skip=((2, 1),)); q, n = backpt([0], [.806]); bx('hi', 'GlossBlack', q[0] - [0, 0, .003], (.36, .022, .022), mir=False, skip=((2, 1),))
P2, T2 = lathe([(-.10, .041), (.041, .0415), (.043, .036), (-.03, .030)], 10); eq, _ = backpt([.52], [.27]); P2 = np.stack([P2[:, 2] * 1.25, P2[:, 1], -P2[:, 0]], 1) + [.50, .262, eq[0, 2] - .012]; nn = fnorm(P2, T2); T2 = T2; put('hi', 'body', 'SteelDark', *split(P2, T2, 50)); bx('hi', 'Black', (.50, .262, eq[0, 2] + .02), (.07, .055, .01), skip=((2, 1),))
for x in (.10, .28): y = np.linspace(.200, .418, 3); q, n = backpt(np.full(3, x), y); put('hi', 'body', 'Cladding', *tube(q + n * .010, .006, .026, up=np.tile([0, 0, -1.], (3, 1)), n=4))
xs = np.linspace(-.74, .74, 11); q, n = frontpt(np.abs(xs), .196); q[:, 0] = xs; n[:, 0] *= np.sign(xs); put('hi', 'body', 'GlossBlack', *tube(q + n * [.012, 0, .012], .024, .0065, up=(0, 1, 0), n=4), mir=False)
us = ns.get('x'); 
bx('lo', 'GlossBlack', (.955, 1.005, .65), (.17, .075, .06), skip=((0, -1),))
# ---- whole skin in one piece for further away, colours painted from the detailed car
SH = [HOLE]; A4 = dict(side=(-2.12, 2.14, .12, 1.10), top=(-2.12, 2.14, 0, .95), front=(0, .95, .15, .95), rear=(0, .95, .15, 1.45))
def shell(lv, tol, lam, hh):
    P, T = mesh(f, *S.BOX, hh); L = np.zeros(len(P), bool); P, T, L = cut(f, P, T, HOLE, 'neg', lock=L); P, T, L = compact(P, T, L); P, T = simplify(f, P, T, tol, lam); N = normals(f, P); m = P[T].mean(1); c = normals(f, project(f, m, 4))      # by the smooth skin, so every level picks the same side
    kind = np.where(c[:, 1] < -.6, 4, np.where((c[:, 1] > .60) & (m[:, 1] > .7), 1, np.where(c[:, 0] > np.abs(c[:, 2]) * .8, 0, np.where(c[:, 2] > 0, 2, np.where(c[:, 2] < 0, 3, 0))))); kind = np.where((kind < 2) & (m[:, 1] > 1.0) & (c[:, 0] > .45), 5, kind)
    for i, nm in enumerate(('side', 'top', 'front', 'rear', None, 'glasshouse')):
        t = T[kind == i]
        if not len(t): continue
        p, t, n = compact(P, t, N); C = dict(side=(Z, Y), top=(Z, X), front=(X, Y), rear=(X, Y), glasshouse=(Z, Y)); r = dict(A4, glasshouse=(-2.12, 2.14, .90, 1.46))
        put(lv, 'body', nm or 'Black', p, t, n, box(*C[nm], r[nm])(p) if nm else None)
shell('mid', .006, .014, .035); shell('lo', .018, .028, .07); well('mid', 8); well('lo', 4)
# ---- wheels: axle along x, outside to +x
def lw(lv, prof, n, mat, uv=None, ang=40):
    P, T = lathe(prof, n); N = fnorm(P, T); put(lv, 'wheel', mat, *split(P, T, ang), mir=False)
R, h, rr = S.RW, .1125, .236
lw('hi', [(h - .03, rr - .006), (h - .004, rr + .012), (h - .001, rr + .050), (h - .012, R - .006), (h - .030, R), (-h + .030, R), (-h + .006, R - .014)], 20, 'Tyre', ang=60)
lw('hi', [(h - .010, rr + .004), (h - .001, rr + .005), (h - .003, rr - .007), (.090, rr - .019)], 20, 'RimLip'); lw('hi', [(.090, rr - .019), (.03, rr - .034), (-.09, rr - .012)], 20, 'RimDark')
rs = np.array([.034, .120, .219]); t = (rs - .040) / (rr - .052); t = np.clip(t, 0, 1); fc = .072 + .030 * t**1.3 - .010 * np.sin(np.pi * t)
for s in range(10):
    for e in (-1, 1):
        a = 2 * np.pi * s / 10 + np.pi / 2; sd = e * (.0036 + .0336 * step(.18, 1.10, t)); w = np.array([.0066, .0058, .0090]); d = np.array([.03, .026, .02]); c, sn = np.cos(a), np.sin(a)
        X_ = np.stack([fc - d, fc, fc, fc - d], 1); Y_ = sd[:, None] + np.stack([-w * 1.2, -w, w, w * 1.2], 1); r_ = np.repeat(rs[:, None], 4, 1); P = np.stack([X_, r_ * sn + Y_ * c, r_ * c - Y_ * sn], -1)
        for j, m in ((0, 'RimDark'), (1, 'RimFace'), (2, 'RimDark')):
            if (j == 0 and e > 0) or (j == 2 and e < 0): t2 = quads(2, 2); q = P[1:, j:j+2].reshape(-1, 3)
            else: t2 = quads(3, 2); q = P[:, j:j+2].reshape(-1, 3)
            nn = fnorm(q, t2); o = [np.array([0, -c, sn]), np.array([1., 0, 0]), np.array([0, c, -sn])][j]; put('hi', 'wheel', m, q, t2 if (nn @ o).mean() > 0 else t2[:, ::-1], mir=False)
lw('hi', [(.052, .066), (.074, .060), (.0755, .032), (.081, .026), (.082, .0001)], 10, 'RimFace', ang=50); lw('hi', [(.030, .168), (.030, .0001)], 14, 'Disc')
a = np.linspace(-.42, .42, 3); CAL = tube(np.stack([np.full(3, .022), .146 * np.sin(a), -.146 * np.cos(a)], 1), .034, .028, up=np.stack([np.zeros(3), np.sin(a), -np.cos(a)], 1), n=4)
for zc in (S.ZF, S.ZR): P = CAL[0] @ rot('x', 1.5 if zc > 0 else -1.5).T; put('hi', 'body', 'Caliper', *split(P + [S.XW, S.YW, zc], CAL[1], 40))
def face(lv, n, back=True):
    prof = [(h - .004, R - .004), (h - .001, rr + .045), (.098, rr - .012), (.076, .085), (.080, .0001)]; prof = prof if lv == 'mid' else [(h - .004, R - .004), (.090, .0001)]; P, T = lathe(prof, n); q = P[:, 1:] / (2 * R) + .5; N = fnorm(P, T); put(lv, 'wheel', 'WHEEL', P, T, N, np.stack([1 - q[:, 1], q[:, 0]], 1), False); lw(lv, [(-h + .012, .0001), (-h, R - .02), (-h + .01, R), (h - .004, R - .004)] if lv == 'mid' else [(-h, .0001), (-h, R - .004), (h - .004, R - .004)], n, 'Tyre')
face('mid', 16); face('lo', 8)
for lv in ('hi', 'mid', 'lo'):
    print(lv, count(lv), {m: sum(len(o[4]) for o in OUT if o[0] == lv and o[2] == m) for m in dict.fromkeys(o[2] for o in OUT if o[0] == lv)})
print(round(time.time() - t0)); np.save('game.npy', np.array(OUT, dtype=object), allow_pickle=True)
