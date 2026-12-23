import sys, time; sys.path.insert(0, '.')
from kit import *; from sport_lines import *; import wheel as WH
import kit
kit.Q = Q = int(next((a[2:] for a in sys.argv if a.startswith('q=')), 0)); f = S.body; H = float(next((a[2:] for a in sys.argv if a.startswith('h=')), (.0165, .022, .030, .040)[Q])); PARTS = []            # (group, material, P, T, N)
def put(grp, mat, P, T, N=None, mir=True):
    if not len(T): return
    if N is None: N = fnorm(P, T)
    if mir: P, T, N = mirror(P, T, N)
    PARTS.append((grp, mat, np.asarray(P, 'f4'), np.asarray(T, 'i4'), np.asarray(N, 'f4')))
CR = lambda P: np.where((X(P) > .6) & (Z(P) < .72) & (Z(P) > -.95), Y(P) - S.crease(Z(P)), 1.)
t0 = time.time(); P, T = mesh(f, *S.BOX, H); lock = np.zeros(len(P), bool)

def refine(P, T, k):
    """split the triangles whose corners are marked k (and mend the neighbours), new points on the skin"""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); E.sort(1); key = E[:, 0].astype(np.int64) * len(P) + E[:, 1]; u, inv = np.unique(key, return_inverse=True); mt = k[T].any(1); mk = np.zeros(len(u), bool); mk[inv[np.tile(mt, 3)]] = True
    idx = np.full(len(u), -1); idx[mk] = len(P) + np.arange(mk.sum()); e = np.stack([u[mk] // len(P), u[mk] % len(P)], 1); M = project(f, P[e].mean(1), 3, (P[e][:, :, 0] < 1e-9).all(1)); m = idx[inv].reshape(3, -1).T; out = [T[(m < 0).all(1)]]
    full = (m >= 0).all(1); a, b, c = T[full].T; x, y, z = m[full].T; out += [np.stack(q, 1) for q in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))]
    ex = []
    for t, q in zip(T[~full & (m >= 0).any(1)], m[~full & (m >= 0).any(1)]):
        w = []
        for i in range(3):
            w.append(t[i])
            if q[i] >= 0: w.append(q[i])
        while w[0] in t: w = w[1:] + w[:1]                       # fan from a new point
        ex += [(w[0], w[i], w[i + 1]) for i in range(1, len(w) - 1) if not (w[i] in t and w[i + 1] in t and w[0] in q and False)]
    P = np.concatenate([P, M]); T = np.concatenate(out + ([np.array(ex)] if ex else [])); c = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); return P, T[c > 1e-10]
for lim in ((.016,) if Q else (.022, .010)): P, T = refine(P, T, np.min([np.abs(g(P)) for g in (HV, SV, HANDLE, LF, LR, PLATE, IN, GR, CR, DLO, WS, RW)], 0) < lim)
lock = np.zeros(len(P), bool); P, T, lock = cut(f, P, T, CR, lock=lock); k = lock & (np.abs(CR(P)) < .01)
for _ in range(3): P[k, 1] = S.crease(P[k, 2]); d_ = np.array([1e-5, 0, 0]); P[k, 0] -= f(P[k]) / np.maximum((f(P[k] + d_) - f(P[k] - d_)) / 2e-5, .3)
BASE = (P, T, lock); kit.LF0 = f; kit.LINES = [CR] if Q < 2 else []; print('mesh', len(T), time.time() - t0)
pan = lambda clips, **k: panel(f, BASE, clips, **k)
def one(grp, mat, clips, **k):
    kit.KM = 5. if k.get('off', 0) < -.02 else .8 if grp == 'DoorL' and mat == 'Paint' else 1. if mat == 'Paint' else 1.7
    try: put(grp, mat, *pan(clips, **k))
    except SystemExit: print('EMPTY', grp, mat, clips)
def wall(G, d, mat='Black', gap=.004):
    if Q < 2: put('body', mat, *kit.recess(f, BASE, [G], d, gap))
FEND = lambda P: .470 - Z(P); GAP = dict(gap=.0036, r=.0026)
# painted panels
one('body', 'Paint', [HOOD, neg(HV)], **GAP)
one('body', 'Paint', [NOSE, neg(HOOD), neg(LF), neg(GR), neg(IN), neg(LIP)], **GAP)
one('body', 'Paint', [FEND, neg(NOSE), neg(HOOD), neg(DOOR), neg(COWL), HOLE, neg(SV), neg(SILL), neg(LF), neg(WSX)], **GAP)
one('DoorL', 'Paint', [DOOR, neg(DLOX), neg(HANDLE), neg(SILL)], **GAP); one('DoorL', 'Paint', [HANDLE], gap=.003, r=.002, off=.0012)
one('body', 'Paint', [neg(FEND), neg(DOOR), neg(DLOX), neg(WSX), neg(COWL), neg(RWX), neg(LID), neg(LR), neg(BUMP), HOLE, neg(SILL)], **GAP)
one('body', 'Paint', [LID, neg(LR), neg(RWX)], **GAP); one('body', 'Paint', [BUMP, neg(LID), neg(LR), neg(DIFF), neg(PLATE), HOLE], **GAP)
# black trim under the car, cowl, plate recess
one('body', 'GlossBlack', [LIP, HOLE], off=.004, r=.004); one('body', 'GlossBlack', [SILL, HOLE, neg(OR(FRONT if 0 else LIP, DIFF))], off=.004, r=.004); one('body', 'GlossBlack', [DIFF, HOLE], off=-.002, r=.004)
one('body', 'Cladding', [COWL], off=-.005); one('body', 'GlossBlack', [PLATE], off=-.016, gap=.002, r=.002); wall(PLATE, .018, 'Paint')
# glass
one('DoorL', 'Glass', [DLO, ZQ, lambda P: ZQ(P) + .012], off=-.004, gap=.001, r=.001); one('DoorL', 'GlossBlack', [DOOR, DLOX, neg(AND(DLO, lambda P: ZQ(P) + .012))], gap=.0016, r=.0014, off=-.0008, depth=.010)
one('body', 'Glass', [DLO, lambda P: .012 - ZQ(P)], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [DLOX, neg(DOOR), neg(AND(DLO, lambda P: .012 - ZQ(P)))], gap=.0016, r=.0014, off=-.0008, depth=.010)
one('body', 'Glass', [WS], off=-.003, gap=.001, r=.001); one('body', 'GlossBlack', [WSX, neg(WS)], gap=.001, r=.0014, off=-.002)
one('body', 'Glass', [RW], off=-.003, gap=.001, r=.001); one('body', 'GlossBlack', [RWX, neg(RW)], gap=.001, r=.0014, off=-.002)
print('panels', round(time.time() - t0, 1))
def cast(p, d, n=90):
    p = np.atleast_2d(np.array(p, float)); d = unit(np.array(d, float))
    for _ in range(n): p = p + np.maximum(f(p) * .8, -.01)[:, None] * d
    return p, normals(f, p)
def skin(us, ys, back=False):
    us = np.atleast_1d(np.asarray(us, float)); ys = np.broadcast_to(ys, us.shape); k = 160; a = np.linspace(0, np.pi / 2, k); s = -1 if back else 1; m = len(us)
    dd = np.stack([np.sin(a), 0 * a, s * np.cos(a)], 1); o = np.zeros((m, k, 3)); o[..., 1] = ys[:, None]; o[..., 2] = s * 1.2; D = np.broadcast_to(dd, (m, k, 3)); p = (o + D * 1.15).reshape(-1, 3); D = -D.reshape(-1, 3)
    for _ in range(60): p = p + np.maximum(f(p) * .8, -.01)[:, None] * D
    v = (uR if back else uF)(p).reshape(m, k); p = p.reshape(m, k, 3); q = project(f, np.array([[np.interp(us[i], v[i], p[i, :, j]) for j in range(3)] for i in range(m)]), 2); return q, normals(f, q)
def col(*c): return np.stack(np.broadcast_arrays(*[np.atleast_1d(np.asarray(a, float)) for a in c]), 1)
frontpt = lambda x, y: cast(col(x, y, 2.4), (0, 0, -1)); backpt = lambda x, y: cast(col(x, y, -2.4), (0, 0, 1)); sidept = lambda z, y: cast(col(1.2, y, z), (-1, 0, 0)); toppt = lambda x, z: cast(col(x, 1.6, z), (0, -1, 0))
def lens(c, d, r, grp='body'):
    """one round lamp unit: chrome ring, dark cone, glass bulge"""
    d = unit(d); s = unit(np.cross([0, 1, 0], d)); u = np.cross(d, s); R = np.stack([d, u, s], 1)
    for m, pr in (('Chrome', [(-.012, 1.20), (.004, 1.20), (.006, 1.12), (.004, 1.02), (-.004, .98)] if Q == 0 else [(.0, 1.25), (.004, 1.0)]), ('LampClear', [(-.005, 1.0), (-.009, .0001)]), ('LensGlass', [(-.002 + .30 * r * np.cos(a), max(np.sin(a), 1e-3)) for a in np.linspace(np.pi / 2, 0, 7 if Q == 0 else 3)])):
        if Q and m == 'LampClear': continue
        V, TT = lathe([(a, b * r) for a, b in pr], 40); V = V @ R.T; N = fnorm(V, TT); TT = TT if (N @ d).mean() > 0 or m == 'Chrome' and 0 else TT[:, ::-1]; put(grp, m, V + c, TT)
def back(G, mat, d): wall(G, d, mat)
# head lamps
one('body', 'LampGlass', [LF], gap=.003, r=.0015, depth=.008); one('body', 'LampBlack', [LF], off=-.040, gap=.004, r=.002); back(LF, 'LampBlack', .045)
uu = np.linspace(.525, 1.29, 44); q, n = skin(uu, np.interp(uu, [.50, .65, .80, .93, 1.06, 1.20, 1.345], [.5055, .5135, .5245, .5425, .5655, .6060, .6555])); put('body', 'LampWhite', *tube(q - n * .012, .0045, .0035, up=n, n=8))
q, n = skin([.655, .765, .875], [.545, .553, .566])
for i in range(3 if Q < 2 else 0): lens(q[i] - n[i] * .024, [.22 + .10 * i, .05, 1.], .0185 - .001 * i)
# mouth, side intakes, vents
def recess(G, d, mat='Black'): one('body', mat, [G], off=-d, gap=.002, r=.002); wall(G, d + .005, 'GlossBlack')
recess(GR, .07); recess(IN, .05); recess(SV, .035); recess(HV, .028)
def blades(ys, half, inn, th, dp, mat):
    for y in ys if Q < 3 else ():
        xs = np.linspace(-half(y), half(y), 45); q, n = frontpt(np.abs(xs), y); q[:, 0] = xs; put('body', mat, *tube(q - [0, 0, inn], th, dp, up=np.tile([0, 0, 1.], (45, 1)), n=8, sq=4), mir=False)
blades((.232, .262, .292, .322, .352), lambda y: float(np.interp(y, [.205, .318, .350, .392], [.497, .452, .392, .30])), .020, .0035, .012, 'SatinDark')
for x in (-.30, -.10, .10, .30) if Q < 2 else (): q, n = frontpt([abs(x)] * 2, [.215, .370]); q[:, 0] = x; put('body', 'GlossBlack', *tube(q - [0, 0, .036], .004, .010, up=np.tile([0, 0, 1.], (2, 1)), n=8, sq=4), mir=False)
for y, a, b in ((.250, .69, 1.005), (.290, .675, 1.03), (.330, .715, 1.045)) if Q < 2 else (): q, n = skin(np.linspace(a, b, 14), y); put('body', 'SatinDark', *tube(q - n * .018, .0035, .011, up=n, n=8, sq=4))
for z0, y0, z1, y1 in ((.764, .575, .752, .425), (.728, .588, .722, .420), (.695, .600, .700, .480)) if Q < 2 else (): q, n = sidept(np.linspace(z0, z1, 8), np.linspace(y0, y1, 8)); put('body', 'SatinDark', *tube(q - n * .012, .003, .010, up=n + [0, 0, .7], n=8, sq=4))
for z in (1.185, 1.130, 1.075, 1.020) if Q < 2 else (): q, n = toppt(np.linspace(.222 + .5 * (1.205 - z) * .7, .335 + .3 * (1.205 - z), 8), z + np.linspace(0, .02, 8)); put('body', 'SatinDark', *tube(q - n * .010, .013, .0025, up=unit(n + [0, 0, .55]), n=8, sq=4))
# tail lamps: a lit loop inside a dark red cover
one('body', 'LampRed', [LR], gap=.0036, r=.002, depth=.010); one('body', 'LampRedInner', [LR], off=-.032, gap=.004, r=.002); back(LR, 'LampRedInner', .038)
QR = roundpoly([(.480, .716, .025), (.482, .758, .025), (.80, .776, .2), (1.10, .758, .02), (1.03, .701, .04), (.80, .685, .1)], .03, 8); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([QR, QR[:1]]), axis=0), axis=1))]); s = np.linspace(0, L[-1], 110 if Q == 0 else 14, endpoint=False); QQ = np.vstack([QR, QR[:1]])
q, n = skin(np.interp(s, L, QQ[:, 0]), np.interp(s, L, QQ[:, 1]), True); put('body', 'LampRedLit', *tube(q - n * .012, .0042, .004, up=n, n=8, closed=True))
q, n = skin(np.linspace(.56, .90, 16), np.interp(np.linspace(.56, .90, 16), [.56, .90], [.728, .729]), True); put('body', 'LampClear', *tube(q - n * .016, .0085, .004, up=n, n=8, sq=5))
# diffuser fins, tail pipes, plate
for x in (.20, .34, .47):
    q, n = backpt([x, x], [.215, .285]); put('body', 'GlossBlack', *rbox([x, .235, q[:, 2].mean() + .040], (.007, .090, .130), .003))
P2, T2 = lathe([(-.10, .030), (.030, .0345), (.034, .0375), (.031, .041), (-.10, .038)] if Q == 0 else [(-.08, .030), (.030, .0345), (.034, .0375), (.031, .041), (-.08, .038)], 40); P2 = np.stack([P2[:, 2], P2[:, 1], -P2[:, 0]], 1); q, n = backpt([.075], [.252]); put('body', 'Chrome', P2 + [.075, .252, q[0, 2] - .012], orient(P2, T2)[1]); V, TT = lathe([(0, .034), (0, .0001)], 32); V = np.stack([V[:, 2], V[:, 1], -V[:, 0]], 1); TT = TT if fnorm(V, TT)[:, 2].mean() < 0 else TT[:, ::-1]; put('body', 'Black', V + [.075, .252, q[0, 2] + .045], TT)
q, n = backpt([0, 0], [.44, .55]); th = np.arctan2(q[1, 2] - q[0, 2], .11); R = rot('x', th); c = q.mean(0) + n.mean(0) * .004; put('body', 'Cladding', *rbox(c - n.mean(0) * .008, (.322, .166, .012), .005, R), mir=False); put('body', 'PlateR', *rbox(c, (.305, .152, .003), .0014, R), mir=False)
for x in (.09,): put('body', 'LampWhite', *rbox([x, .580, q[1, 2] + .006], (.05, .006, .012), .002))
xx = np.linspace(-.11, .11, 9); q, n = cast(col(np.abs(xx), 1.6, -.722), (0, -1, 0)); q[:, 0] = xx; put('body', 'LampRed', *tube(q + n * .0005, .005, .003, up=n, n=8, sq=4), mir=False)
# fuel flap on the right rear wing, aerial
fl = lambda P: np.hypot(Z(P) + 1.02, (Y(P) - .800)) - .058
# dark lining behind the skin, wheel wells
Pi, Ti, li = BASE
if Q: Pi, Ti = mesh(f, *S.BOX, .045); li = np.zeros(len(Pi), bool)
for g in (neg(DLO), neg(WS), neg(RW), HOLE, neg(OR(LF, LR, GR, IN, SV, HV))): Pi, Ti, li = cut(f, Pi, Ti, lambda P, g=g: g(P) - .010, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
Pi, Ti = kit.simplify(f, Pi, Ti, (.002, .010)[Q], .014 if Q == 0 else .014); Ni = normals(f, Pi); put('body', 'CabinDark', Pi - Ni * .022, Ti, Ni)
if Q == 0: put('body', 'CabinDark', Pi - Ni * .024, Ti[:, ::-1], -Ni)
for zc in (S.ZF, S.ZR):
    NA = 40 if Q == 0 else 13; a = np.linspace(-.42, np.pi + .42, NA); pr = [np.stack([np.full(NA, x), S.YW + .362 * np.sin(a), zc + .362 * np.cos(a)], 1) for x in ((.52, .60, .75, .855) if Q == 0 else (.52, .855))]; V = np.concatenate(pr); TT = quads(len(pr), NA); nn = fnorm(V, TT); c = np.array([0, S.YW, zc]); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put('body', 'Black', V, TT)
    V = np.concatenate([[[.52, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, NA)]); nn = fnorm(V, TT); put('body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
# mirrors
MC = np.array([.868, .926, .360])
def mir(P):
    x, y, z = (P - MC).T; u = x / .080; v = (y - .008 * u) / (.044 + .007 * u); w = (z + .030 * u) / .060; wz = np.where(w > 0, w / 1.2, w / .42); return .045 * ((np.abs(u)**2.7 + np.abs(v)**2.6 + np.abs(wz)**np.where(w > 0, 2.2, 4))**(1 / 2.7) - 1)
Pm, Tm = implicit(mir, MC - [.10, .07, .08], MC + [.10, .08, .10], .008); L0 = np.zeros(len(Pm), bool)
def mp(clips, mat, **k):
    if Q > 1 and mat == 'Black': return
    kit.KM = 2.5; put('DoorL', mat, *panel(mir, (Pm, Tm, L0), clips, **k))
bk = lambda P: P[:, 2] - (MC[2] - .018 - .333 * (P[:, 0] - MC[0])); face = lambda P: np.maximum(bk(P), ((np.abs((P[:, 0] - MC[0]) / .069)**3 + np.abs((P[:, 1] - MC[1]) / .038)**3)**(1 / 3) - 1) * .05); lip = lambda P: MC[1] - .026 - P[:, 1]
mp([lip, neg(face)], 'Paint', gap=.0024, r=.002, depth=.008); mp([neg(lip), neg(face)], 'GlossBlack', gap=.0024, r=.002, depth=.008); mp([face], 'MirrorGlass', gap=.002, r=.001, off=-.005); mp([face], 'Black', gap=.0, r=.001, off=-.009)
q, n = sidept([.345], [.884]); put('DoorL', 'GlossBlack', *tube([q[0] - [.02, .004, 0], q[0] + [.030, .006, .002], MC + [-.030, -.030, .010], MC + [0, -.026, .012]], [.026, .022, .020, .018], [.010, .008, .008, .008], n=14, sq=3))
# wipers
def ws(x, y): return cast(col(np.abs(x), y, 1.2), (0, 0, -1))
for x0, x1, y0, y1 in ((.50, .02, .892, .905), (-.02, -.49, .888, .900)):
    x = np.linspace(x0, x1, 24); y = np.linspace(y0, y1, 24); q, n = ws(x, y); q[:, 0] = x; n[:, 0] *= np.sign(x)
    if Q == 0: put('body', 'Black', *tube(q + n * .006, .0025, .007, up=n, n=6), mir=False)
    put('body', 'SatinDark', *tube(q + n * .014, .006, .0035, up=n, n=8, sq=3), mir=False)
    a = np.array([q[0] + n[0] * .008 + [0, -.022, .060], q[2] + n[2] * .028, q[12] + n[12] * .020]); s = np.linspace(0, 1, 12)[:, None]; put('body', 'SatinDark', *tube((1 - s)**2 * a[0] + 2 * s * (1 - s) * a[1] + s * s * a[2], np.linspace(.009, .005, 12), .0045, up=n[2], n=8, sq=3), mir=False)
put('body', 'CabinDark', *rbox([0, .56, -1.485], (1.44, .52, .02), .005), mir=False); put('body', 'CabinDark', *rbox([0, .47, .640], (1.36, .60, .02), .005), mir=False)
# ---- cabin: two bucket seats in tan, dash, wheel, tunnel, shelf under the rear glass
put('body', 'CabinDark', *rbox([0, .175, -.25], (1.40, .04, 1.7), .015), mir=False); put('body', 'CabinDark', *rbox([0, .30, -.15], (.20, .28, 1.2), .05), mir=False); put('body', 'CabinDark', *rbox([0, .52, -1.08], (1.08, .40, .78), .06), mir=False); put('body', 'SatinDark', *rbox([0, .445, .02], (.10, .012, .30), .005), mir=False)
g_ = lambda c, s, r, ang=0, roll=0: (lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((P - np.array(c)) @ rot('x', ang) @ rot('y', roll)))
for cx in (.345, -.345):
    ss = [g_([cx, .315, -.16], (.36, .12, .50), .05, -.16), g_([cx, .62, -.47], (.36, .60, .10), .045, -.30), g_([cx, .985, -.590], (.22, .15, .085), .04, -.25)]
    ss += [g_([cx + e * .200, .355, -.16], (.075, .17, .46), .035, -.16) for e in (-1, 1)] + [g_([cx + e * .195, .60, -.430], (.075, .50, .16), .035, -.30) for e in (-1, 1)]
    def st(P):
        v = ss[0](P)
        for b in ss[1:]: v = smin(v, b(P), .035)
        return v
    if Q:
        kit.BEV = True; A, B = rot('x', -.16), rot('x', -.30)
        for c, z, r, R in (([cx, .325, -.16], (.40, .13, .50), .04, A), ([cx, .62, -.47], (.37, .60, .10), .04, B), ([cx, .985, -.590], (.22, .15, .085), .035, rot('x', -.25)), ([cx + .195, .60, -.44], (.08, .48, .17), .03, B), ([cx - .195, .60, -.44], (.08, .48, .17), .03, B)): put('body', 'Seat', *rbox(c, z, r, R), mir=False)
        kit.BEV = False; continue
    V, TT = implicit(st, (cx - .27, .20, -.76), (cx + .27, 1.10, .14), .022 if Q == 0 else .045, 3); put('body', 'Seat', *kit.soft(st, V, TT, 2.2 if Q else 1), mir=False)
dash = lambda P: smax(smax(smax(P[:, 1] - (.832 - .05 * P[:, 0]**2 - .06 * step(.36, .20, P[:, 2]) + .035 * np.exp(-((np.abs(P[:, 0] - .345) / .17)**4)) * step(.45, .28, P[:, 2])), .56 - P[:, 1], .05), .17 - P[:, 2] + .3 * (.80 - P[:, 1]), .05), np.maximum(P[:, 2] - .60, np.abs(P[:, 0]) - .66), .03)
c = np.array([-.70, 0, 0]); Ps, Ts = implicit(dash, (-.70, .52, .10), (.70, .92, .64), .028, 3); put('body', 'CabinDark', *kit.soft(dash, Ps, Ts, 2.2 if Q else 1), mir=False)
a = np.linspace(0, 2 * np.pi, 48 if Q == 0 else 16, endpoint=False); R = rot('x', -.36); sw = np.array([.345, .745, .075]); put('body', 'Black', *tube(np.stack([.172 * np.cos(a), .172 * np.sin(a), 0 * a], 1) @ R.T + sw, .0135, up=R @ [0, 0, 1.], n=10, closed=True), mir=False); put('body', 'Black', *rbox(sw + [0, 0, .012], (.31, .036, .022), .010, R), mir=False); put('body', 'Black', *rbox(sw + [0, -.075, .040], (.034, .15, .02), .008, R), mir=False); put('body', 'Black', *rbox(sw + [0, 0, .014], (.105, .095, .035), .018, R), mir=False); put('body', 'SatinDark', *tube([sw + [0, 0, .02], sw + [0, -.05, .16]], .022, n=12), mir=False)
put('body', 'GlossBlack', *rbox([0, .735, .150], (.22, .13, .016), .006, rot('x', -.30)), mir=False); put('body', 'Black', *rbox([0, 1.075, -.02], (.20, .055, .024), .010), mir=False); put('body', 'SatinDark', *tube([(0, .44, -.02), (0, .54, -.01)], .007, n=8), mir=False)
if Q == 0: V, TT = implicit(g_([0, .555, -.01], (.042, .042, .042), .0205), (-.04, .52, -.05), (.04, .59, .03), .007, 2); put('body', 'SatinSilver', V, TT, mir=False)
print('all', round(time.time() - t0, 1), sum(len(p[3]) for p in PARTS)); np.save(f'parts{Q}.npy', np.array(PARTS, dtype=object), allow_pickle=True)
W = WH.wheel(); C = WH.caliper(); np.save(f'wheel{Q}.npy', np.array([(m, *x, *([None] * (4 - len(x)))) for m, l in W.items() for x in l], dtype=object), allow_pickle=True); np.save(f'caliper{Q}.npy', np.array([C[0], C[1]], dtype=object), allow_pickle=True)
