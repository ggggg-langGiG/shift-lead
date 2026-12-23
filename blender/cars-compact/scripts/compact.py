"""The compact, every part in metres: python compact.py q=0|1|2  ->  parts<q>.npy (group, material, points, triangles, normals)
q=0 detailed, 1 game close up. The two farther game versions are made by far.py"""
import sys, time; sys.path.insert(0, '.')
import kit; from kit import *; import compact_shape as S
kit.Q = Q = int(next((a[2:] for a in sys.argv if a.startswith('q=')), 0)); f = S.body; H = float(next((a[2:] for a in sys.argv if a.startswith('h=')), (.014, .020, .020)[Q])); FINE = Q == 0
kit.TOL, kit.LAM, kit.PT = (.0004, .0052, .0085), (.008, .027, .042), (.0002, .0045, .009)
SMALL = {'Reflector', 'Steel', 'Chrome', 'SatinDark', 'LampRedInner', 'Permit', 'LampAmberIn', 'LampRedLit', 'LampClear'}
PARTS = []
def put(grp, mat, P, T, N=None, mir=True):
    if Q == 2 and mat in SMALL: return
    if N is None: N = fnorm(P, T)
    if mir: P, T, N = mirror(P, T, N)
    PARTS.append((grp, mat, P, T, N))
from compact_lines import *
t0 = time.time(); P, T = mesh(f, *S.BOX, H); lock = np.zeros(len(P), bool)
CR = lambda P: np.where((X(P) > .5) & (Z(P) < 1.35) & (Z(P) > -1.45), Y(P) - S.YS(Z(P)), 1.)
P, T, lock = cut(f, P, T, CR, lock=lock); BASE = (P, T, lock); kit.LF0 = f; kit.LINES = [CR] if Q < 2 else []
pan = lambda clips, **k: panel(f, BASE, clips, **k)
def one(grp, mat, clips, both=True, **k): put(grp, mat, *pan(clips, **k), mir=both)
# ---- painted panels
FACE = [neg(LFX), neg(NOS), neg(IN), neg(IND)]
one('body', 'Paint', [HOODR, HOODF, COWLL])
one('body', 'Paint', [FEND, neg(DF), neg(HOOD), neg(COWL), neg(CLAD), neg(BF), neg(LFX), HOLE, lambda P: -NOS(P)])
one('body', 'Paint', [BF, neg(HOOD), neg(CLAD), HOLE, *FACE])
one('DoorL', 'Paint', [DF, neg(DLOX), neg(CLAD)]); one('DoorL', 'DustyPlastic', [DF, CLAD], off=(.005, .003)[Q], r=.003, depth=(.016, .010)[Q])
one('body', 'Paint', [neg(DF), neg(FEND), neg(DLOX), neg(WSX), neg(COWL), neg(TG), neg(LRX), neg(BR), neg(CLAD), neg(HOOD), HOLE])
one('body', 'Paint', [BR, neg(TG), neg(CLAD), neg(LRX), HOLE])
one('body', 'Paint', [TG, neg(LRX), lambda P: .012 - RW(P)])
TL1, LM1 = kit.TOL, kit.LAM; kit.TOL, kit.LAM = (TL1[0], TL1[1] * 1.7, TL1[2]), (LM1[0], LM1[1] * 1.7, LM1[2])
one('body', 'DustyPlastic', [CLAD, HOLE, neg(IN), neg(DF)], off=(.005, .003)[Q], r=.003, gap=.003, depth=(.016, .010)[Q])
one('body', 'BlackPlastic', [COWL], off=-.005); kit.TOL, kit.LAM = TL1, LM1
# ---- rubbing strips: door and quarter panel
one('DoorL', 'DustyPlastic', [ST(-.315, .722)], off=.0075, gap=.001, r=.003, depth=.008); one('body', 'DustyPlastic', [ST(-.622, -.347)], off=.0075, gap=.001, r=.003, depth=.008)
one('body', 'DustyPlastic', [STR], off=.008, gap=.001, r=.003, depth=.008)
# ---- glass
zf, zq = (lambda P: -.322 - Z(P)), (lambda P: Z(P) + .398)
one('DoorL', 'Glass', [DLO, zf], off=-.005, gap=.001, r=.001); one('DoorL', 'GlossBlack', [DF, DLOX, neg(AND(DLO, zf))], gap=.002, r=.002, off=-.0005, depth=.010)
one('body', 'Glass', [DLO, zq], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [DLOX, neg(DF), neg(AND(DLO, zq))], gap=.002, r=.002, off=-.0005, depth=.010)
one('body', 'Glass', [WS], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [WSX, neg(WS), neg(COWL)], gap=.001, r=.001, off=-.003)
one('body', 'Glass', [RW], off=-.004, gap=.001, r=.001); one('body', 'GlossBlack', [lambda P: RW(P) - .012, neg(RW)], gap=.001, r=.001, off=-.003)
print('panels', round(time.time() - t0, 1), flush=True)
# ---- points on the skin
def cast(p, d, n=70):
    p = np.atleast_2d(np.array(p, float)); d = unit(np.array(d, float))
    for _ in range(n): p = p + np.maximum(f(p) * .8, -.01)[:, None] * d
    return p, normals(f, p)
A1 = np.atleast_1d; col = lambda a, b, c: np.stack(np.broadcast_arrays(A1(np.asarray(a, float)), b, c), 1).astype(float)
frontpt = lambda x, y: cast(col(x, y, 2.2), (0, 0, -1)); backpt = lambda x, y: cast(col(x, y, -2.2), (0, 0, 1)); sidept = lambda z, y: cast(col(1.1, y, z), (-1, 0, 0)); toppt = lambda x, z: cast(col(x, 1.8, z), (0, -1, 0))
def skin(us, ys):
    """points on the tail at perimeter coordinate u and height y"""
    us = A1(np.asarray(us, float)); ys = np.broadcast_to(ys, us.shape); k = 90; a = np.linspace(0, np.pi / 2, k); m = len(us); dd = np.stack([np.sin(a), 0 * a, -np.cos(a)], 1); o = np.zeros((m, k, 3)); o[..., 1] = ys[:, None]; o[..., 2] = -1.0
    D = np.broadcast_to(dd, (m, k, 3)); p = (o + D * 1.0).reshape(-1, 3); D = -D.reshape(-1, 3)
    for _ in range(40): p = p + np.maximum(f(p) * .8, -.01)[:, None] * D
    v = uR(p).reshape(m, k); p = p.reshape(m, k, 3); q = project(f, np.array([[np.interp(us[i], v[i], p[i, :, j]) for j in range(3)] for i in range(m)]), 2); return q, normals(f, q)
def wall(G, d, grp='body', mat='Black', gap=.003):
    if Q < 2: put(grp, mat, *recess(f, BASE, [G], d, gap))
    P1, T1, N1 = pan([G], gap=gap, r=.001, depth=d); k = (N1[T1].mean(1) * normals(f, P1[T1].mean(1))).sum(1) < .3; put(grp, mat, P1, T1[k][:, ::-1], -N1)
def frame(d, up=(0, 1, 0)):
    d = unit(np.array(d, float)); r = unit(np.cross(d, up)); return np.stack([d, np.cross(r, d), r], 1)       # lathe axis -> d
def turned(prof, n, c, R, mat, grp='body', mir=True, hard=0):
    P, T = lathe(prof, n); P, T, N = split(P, T, hard) if hard else (P, T, fnorm(P, T)); put(grp, mat, P @ R.T + c, T, N @ R.T, mir=mir)
# ---- head lamps: clear cover, chrome bowl with a bulb cap, dark bezel
def finer(k): kit.TOL, kit.LAM = (TL0[0], TL0[1] * k, TL0[2]), (LM0[0], LM0[1] * k, LM0[2])
TL0, LM0 = kit.TOL, kit.LAM; finer(.6)
one('body', 'LampGlass', [LF], gap=.002, r=.0015, depth=.006, off=.002); one('body', 'GlossBlack', [LFX, neg(LF)], gap=.0015, r=.002, off=.0015, depth=.012); wall(LF, .034, mat='Reflector')
finer(1); q, n = frontpt([LC[0]], LC[1]); d = unit(np.array([.20, 0, 1.])); R = frame(d); c = q[0] - d * .050 + [.010, 0, 0]
turned([(-.036, .118), (-.036, .0001)], 32, c, R, 'SatinDark'); turned([(-.050, .108), (.020, .0965)], 72, c, R, 'Reflector')
turned([(u_, v_ * 1.02) for u_, v_ in ([(.030, .0925), (.032, .088), (.030, .0845), (.012, .076), (-.010, .060), (-.024, .040), (-.030, .018), (-.030, .0001)] if Q == 0 else [(.032, .090), (.006, .072), (-.022, .042), (-.030, .0001)])], 72, c, R, 'Reflector'); turned([(-.03, .013), (.012, .013), (.016, .0155), (.024, .0150), (.029, .010), (.030, .0001)] if Q == 0 else [(-.03, .013), (.024, .015), (.030, .0001)], 32, c, R, 'Chrome')
for k in range(-3, 4) if Q == 0 else ():                                                                                 # vertical flutes that make it read as a lamp from afar
    x = k * .021; hh = np.sqrt(max(.076**2 - x * x, 1e-4)); s = np.linspace(-hh, hh, 13); dep = .0135 - .30 * (1 - ((np.hypot(s, x)) / .09)**2) * .12
    if abs(k) > 0: put('body', 'Reflector', *tube(np.stack([np.interp(np.hypot(s, x), [0, .018, .04, .06, .076, .088], [-.028, -.028, -.022, -.008, .014, .032]), s, np.full(13, x)], 1) @ R.T + c, .0016, .0016, up=d, n=6))
# ---- slot, smile, indicators
one('body', 'Black', [NOS], off=-.040, gap=.001, r=.001); wall(NOS, .045, mat='BlackPlastic'); xs = np.linspace(-.318, .318, 41); q, n = frontpt(np.abs(xs), .659); q[:, 0] = xs; put('body', 'BlackPlastic', *tube(q - [0, 0, .012], .0035, .010, up=np.tile([0, 0, 1.], (41, 1)), n=8, sq=4), mir=False)
one('body', 'Black', [IN], off=-.055, gap=.001, r=.001); wall(IN, .060, mat='BlackPlastic')
for y0, y1, xm in ((.334, .372, .40), (.362, .398, .425)):
    xs = np.linspace(-xm, xm, 41); q, n = frontpt(np.abs(xs), y0 + (y1 - y0) * step(.18, .46, np.abs(xs))); q[:, 0] = xs; put('body', 'BlackPlastic', *tube(q - [0, 0, .016], .0045, .012, up=np.tile([0, 0, 1.], (41, 1)), n=8, sq=4), mir=False)
for x in np.arange(.0, .36, .06) if Q == 0 else ():
    yl = .310 + .055 * step(.24, .43, x); yh = .390 + .024 * step(.2, .42, x); q, n = frontpt([x] * 5, np.linspace(yl, yh, 5)); put('body', 'BlackPlastic', *tube(q - [0, 0, .030], .0025, .010, up=np.tile([0, 0, 1.], (5, 1)), n=8, sq=4), mir=x > 0)
finer(.5); one('body', 'LampAmber', [IND], gap=.002, r=.003, off=.003, depth=.02); one('body', 'Reflector', [IND], gap=.002, r=.001, off=-.016); finer(1)
q, n = frontpt([0], .7155); q = q + n * .0045; R = frame(n[0]); turned([(-.008, .0275), (.003, .0275), (.005, .025), (.0038, .0235), (.0036, .0225)], 48, q[0], R, 'Chrome', mir=False); turned([(.0036, .0226), (.0048, .012), (.0050, .0001)], 48, q[0], R, 'Steel', mir=False)
# ---- tail lamps: three round units in a tall capsule
one('body', 'LampRed', [LR], gap=.002, r=.0025, depth=.010, off=.004); one('body', 'GlossBlack', [LRX, neg(LR)], gap=.0015, r=.002, off=.002, depth=.012); one('body', 'LampRedInner', [LR], off=-.035, gap=.002, r=.001); wall(LR, .045, mat='LampRedInner')
for y, m in ((.835, 'LampRedLit'), (.7325, 'LampAmberIn'), (.630, 'LampClear')):
    q, n = skin([.7075], y); R = frame(n[0]); c = q[0] - n[0] * .030; turned([(.014, .050), (.018, .047), (.012, .043), (.002, .034), (-.002, .016), (-.002, .0001)] if Q == 0 else [(.014, .049), (-.002, .0001)], 48, c, R, m); Q == 0 and turned([(-.002, .010), (.010, .010), (.014, .006), (.015, .0001)], 24, c, R, 'Reflector')
one('body', 'LampRed', [poly([(.50, .368, .006), (.50, .410, .006), (.64, .410, .006), (.64, .368, .006)], uR, Y, mask=REAR)], off=.004, gap=.001, r=.0015)
# ---- dark lining, wheel wells, underside
kit.LINES = []; Pi, Ti, li = BASE
for g in (neg(DLO), neg(WS), neg(RW), lambda P: HOLE(P) + .012, lambda P: (.012, .032)[Q] - LF(P), neg(OR(LFX, LRX, NOS, IN, IND))): Pi, Ti, li = cut(f, Pi, Ti, lambda P, g=g: g(P) - .010, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
sv = kit.TOL, kit.LAM; kit.TOL, kit.LAM = (.0012, .026, .020), (.02, .015, .028); Pi, Ti = simplify(f, Pi, Ti, kit.TOL[Q], kit.LAM[Q]); kit.TOL, kit.LAM = sv
Ni = normals(f, Pi); put('body', 'CabinDark', Pi - Ni * .024, Ti, Ni); up = np.ones(len(Ti), bool) if Q == 0 else Pi[Ti][..., 1].max(1) > .93; up &= Q < 2; Q < 2 and put('body', 'CabinGrey', Pi - Ni * .026, Ti[up][:, ::-1], -Ni)
for zc in (S.ZF, S.ZR):
    NA = (40, 13, 9)[Q]; a = np.linspace(-.33, np.pi + .33, NA); pr = [np.stack([np.full(NA, x), S.YW + .313 * np.sin(a), zc + .313 * np.cos(a)], 1) for x in ((.45, .55, .66, .772) if Q == 0 else (.45, .772))]
    V = np.concatenate(pr); TT = quads(len(pr), NA); nn = fnorm(V, TT); c = np.array([0, S.YW, zc]); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put('body', 'Black', V, TT)
    V = np.concatenate([[[.45, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, NA)]); nn = fnorm(V, TT); put('body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
# ---- mirrors: plain black plastic, rounded
MC = np.array([.862, .985, .555])
def mirf(P):
    u = (P[:, 0] - MC[0]) / .088; v = (P[:, 1] - MC[1] - .006 * u) / (.062 + .006 * u); w = P[:, 2] - (MC[2] - .028 * u); wz = np.where(w > 0, w / .070, w / .030)
    return .05 * ((np.abs(u)**2.8 + np.abs(v)**2.8 + np.abs(wz)**np.where(w > 0, 2.2, 4))**(1 / 2.8) - 1)
Pm, Tm = implicit(mirf, (.76, .90, .49), (.965, 1.07, .665), .009 if not FINE else .007); L0 = np.zeros(len(Pm), bool); mp = lambda clips, mat, **k: put('DoorL', mat, *panel(mirf, (Pm, Tm, L0), clips, **k))
face = lambda P: np.maximum(P[:, 2] - (MC[2] - .0205 - .318 * (P[:, 0] - MC[0])), ((np.abs((P[:, 0] - MC[0]) / .076)**3 + np.abs((P[:, 1] - MC[1]) / .052)**3)**(1 / 3) - 1) * .05)
sv = kit.TOL, kit.LAM; kit.TOL, kit.LAM = tuple(t * k for t, k in zip(sv[0], (1, 1.6, 1.6))), sv[1]
mp([neg(face)], 'BlackPlastic', gap=.002, r=.002, depth=.008); mp([face], 'MirrorGlass', gap=.002, r=.001, off=-.006); mp([face], 'Black', gap=.0, r=.001, off=-.010); kit.TOL, kit.LAM = sv
put('DoorL', 'BlackPlastic', *tube([(.655, .982, .545), (.72, .968, .548), (.80, .965, .552)], [.036, .026, .022], [.013, .011, .012], up=(0, 1, 0), n=14, sq=3))
# ---- door handle (black), key lock, fuel flap, side repeater
for z in S.HANDLES:
    zz = z + np.linspace(-.088, .088, 21); b0, b1 = sidept([z - .110], S.YH)[0][0, 0], sidept([z + .110], S.YH)[0][0, 0]; base = np.interp(zz, [z - .11, z + .11], [b0, b1]); t = np.abs(np.linspace(-1, 1, 21)); lift = .017 - .016 * t**5
    put('DoorL', 'BlackPlastic', *tube(np.stack([base + lift, np.full(21, S.YH), zz], 1), .0145 - .003 * t**4, .0065, up=(1, 0, 0), n=14, sq=3.2)); q, n = sidept([z - .122], S.YH); Q == 0 and turned([(-.003, .0085), (.003, .008), (.0035, .007), (.0035, .0001)], 20, q[0], frame(n[0]), 'Steel')
FL = poly([(-.655, .660, .025), (-.655, .775, .025), (-.530, .775, .025), (-.530, .660, .025)], Z, Y, mask=lambda P: .4 - X(P))
one('body', 'Black', [lambda P: FL(P) - .0030], False, off=.0004 if Q == 0 else .002, gap=0, r=.0002, depth=.002); one('body', 'Paint', [FL], False, off=.0016 if Q == 0 else .0042, gap=.002, r=.0015, depth=.002)
q, n = sidept([.795], .640); turned([(-.004, .021), (.004, .020), (.007, .015), (.008, .0001)], 28, q[0], frame(n[0]), 'LampAmber'); turned([(-.004, .024), (.0025, .0235), (.003, .0205)], 28, q[0], frame(n[0]), 'BlackPlastic')
# ---- roof gutters, whip aerial, wipers, high brake lamp, hinges, tailgate handle
zz = np.linspace(.20, -1.12, 40); q, n = toppt(np.interp(zz, [-1.12, -.4, .2], [.470, .505, .492]), zz); put('body', 'BlackPlastic', *tube(q + n * .0005, .006, .0025, up=n, n=8, sq=4))
q, n = toppt([0], -.98); turned([(-.004, .018), (.008, .016), (.014, .009), (.028, .006), (.032, .0035)], 24, q[0], frame([0, 1, -.25], (0, 0, 1)), 'BlackPlastic', mir=False); u = unit(np.array([0, 1, -1.15])); s = np.linspace(0, .36, 12)[:, None]; put('body', 'Black', *tube(q[0] + [0, .022, -.006] + s * u, np.linspace(.0034, .0016, 12), n=8), mir=False); Q == 0 and put('body', 'Black', *tube(q[0] + [0, .022, -.006] + np.array([.352, .368])[:, None] * u, .0032, n=8), mir=False)
for x0, x1, y1 in ((.52, .02, 1.000), (-.03, -.50, .998)):
    x = np.linspace(x0, x1, 24); y = np.linspace(.980, y1, 24); q, n = cast(col(np.abs(x), y, 1.3), (0, 0, -1)); q[:, 0] = x; n[:, 0] *= np.sign(x); put('body', 'Black', *tube(q + n * .006, .0025, .007, up=n, n=6), mir=False); put('body', 'BlackPlastic', *tube(q + n * .015, .006, .0035, up=n, n=8, sq=3), mir=False)
    a = np.array([q[0] + n[0] * .012 + [0, -.028, .062], q[2] + n[2] * .032, q[12] + n[12] * .022]); s = np.linspace(0, 1, 12)[:, None]; put('body', 'BlackPlastic', *tube((1-s)**2 * a[0] + 2 * s * (1-s) * a[1] + s * s * a[2], np.linspace(.009, .005, 12), .0045, up=n[2], n=8, sq=3), mir=False)
x = np.linspace(.0, .34, 16); q, n = backpt(x, .985 + .05 * x); put('body', 'BlackPlastic', *tube(q + n * .012, .006, .007, up=n, n=8, sq=3), mir=False); Q == 0 and put('body', 'BlackPlastic', *tube(q[7:] + n[7:] * .006, .003, .006, up=n[7:], n=6), mir=False); turned([(-.01, .024), (.018, .021), (.024, .015), (.025, .0001)], 28, q[0], frame(n[0]), 'BlackPlastic', mir=False)
xs = np.linspace(-.13, .13, 15); q, n = backpt(np.abs(xs), 1.306); q[:, 0] = xs; put('body', 'BlackPlastic', *tube(q + n * .004, .017, .007, up=n, n=12, sq=5), mir=False); put('body', 'LampRed3', *tube((q + n * .0085)[1:-1], .0105, .0055, up=n[1:-1], n=12, sq=5), mir=False)
q, n = toppt([.30], -1.225); put('body', 'BlackPlastic', *rbox(q[0] + n[0] * .002, (.07, .014, .045), .005, rot('x', -.35)))
xs = np.linspace(-.16, .16, 15); q, n = backpt(np.abs(xs), .838); q[:, 0] = xs; put('body', 'BlackPlastic', *tube(q + n * .006, .020, .012, up=n, n=14, sq=4), mir=False)
def card(c, s, R, sg):
    if Q == 0: return rbox(c, s, .0014 if s[2] > .002 else .0004, R)
    P = np.array([(a * s[0] / 2, b * s[1] / 2, sg * s[2] / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) @ np.asarray(R).T + c; return P, np.array([(0, 1, 2), (0, 2, 3)])[:, ::sg], np.tile(np.asarray(R) @ [0, 0, sg], (4, 1))
# ---- plates, tail pipe
q, n = frontpt([0], .515); zf0 = q[0, 2]; put('body', 'BlackPlastic', *rbox([0, .505, zf0 + .004], (.322, .168, .016), .007), mir=False); put('body', 'PlateF', *card([0, .505, zf0 + .0135], (.305, .152, .003), np.eye(3), 1), mir=False)
q, n = backpt([0, 0], [.615, .765]); th = np.arctan2(q[1, 2] - q[0, 2], .15); R = rot('x', th); c = q.mean(0); put('body', 'BlackPlastic', *rbox(c - [0, 0, .002], (.335, .180, .012), .005, R), mir=False); put('body', 'PlateR', *card(c - [0, 0, .0095], (.305, .152, .003), R, -1), mir=False)
P2, T2 = lathe([(-.12, .019), (.03, .019), (.032, .0215), (.030, .0235), (-.12, .0235)], 28); P2 = np.stack([P2[:, 2], P2[:, 1], -P2[:, 0]], 1); put('body', 'Steel', P2 + [.40, .215, -1.545], T2, mir=False); put('body', 'Black', *rbox([.40, .215, -1.45], (.03, .03, .02), .005), mir=False)
put('body', 'Black', *rbox([0, .215, 0], (1.16, .05, 2.7), .02), mir=False)
# ---- cabin
def seat(cx, cz, w, bench=False):
    if Q:
        for c, s, a in (([cx, .47, cz + .06], (w, .15, .48), -.12), ([cx, .775, cz - .20], (w * .94, .60, .13), -.20)): put('body', 'Seat', *rbox(c, s, .045, rot('x', a)), mir=False)
        for hx in ([cx] if not bench else [cx - .23, cx + .23]): put('body', 'Seat', *rbox([hx, 1.125, cz - .285], (.24, .15, .085), .03, rot('x', -.12)), mir=False)
        return
    g = lambda c, s, r, ang=0: (lambda P: (lambda q: np.linalg.norm(np.maximum(np.abs(q) - (np.array(s) / 2 - r), 0), axis=1) - r)((P - c) @ rot('x', ang)))
    a = g([cx, .47, cz + .06], (w, .15, .48), .055, -.12); b = g([cx, .775, cz - .20], (w * .94, .60, .13), .055, -.20); k = lambda P: smin(a(P), b(P), .05); V, TT = implicit(k, (cx - w / 2 - .02, .35, cz - .42), (cx + w / 2 + .02, 1.14, cz + .36), .028, 3); put('body', 'Seat', *soft(k, V, TT, 1.5), mir=False)
    for hx in ([cx] if not bench else [cx - .23, cx + .23]): hr = g([hx, 1.125, cz - .285], (.24, .15, .085), .04, -.12); V, TT = implicit(hr, (hx - .16, 1.02, cz - .38), (hx + .16, 1.24, cz - .18), .02, 3); put('body', 'Seat', *soft(hr, V, TT, 1.5), mir=False); Q == 0 and [put('body', 'Steel', *tube([(hx + s, 1.02, cz - .268), (hx + s, 1.08, cz - .278)], .005, n=6), mir=False) for s in (-.05, .05)]
seat(.335, -.02, .44); seat(-.335, -.02, .44); seat(0, -.72, .87, True)
put('body', 'CabinDark', *rbox([0, .275, -.30], (.88, .04, 2.1), .015), mir=False); put('body', 'CabinDark', *rbox([0, .80, -1.18], (1.10, .02, .42), .008), mir=False)
dash = lambda P: smax(smax(smax(P[:, 1] - (.945 - .05 * P[:, 0]**2 - .06 * step(.66, .48, P[:, 2]) + .03 * step(.20, .10, np.abs(P[:, 0] - .335))), .68 - P[:, 1], .05), .46 - P[:, 2] + .3 * (.82 - P[:, 1]), .06), np.maximum(P[:, 2] - .74, np.abs(P[:, 0]) - .64), .03)
if Q: [put('body', 'CabinGrey', *rbox(c, s, .03), mir=False) for c, s in (([0, .80, .60], (1.24, .24, .26)), ([.335, .915, .52], (.34, .07, .14)))]
else: Ps, Ts = mesh(dash, (0, .6, .3), (.7, 1.02, .8), .028, 3); put('body', 'CabinGrey', *soft(dash, Ps, Ts, (1.5, 3, 3)[Q]))
a = np.linspace(0, 2 * np.pi, (40, 14)[Q], endpoint=False); R = rot('x', -.45); C = np.array([.335, .875, .375]); put('body', 'Black', *tube(np.stack([.178 * np.cos(a), .178 * np.sin(a), 0 * a], 1) @ R.T + C, .0125, up=R @ [0, 0, 1.], n=8, closed=True), mir=False)
put('body', 'Black', *rbox(C + [0, .0, .010], (.33, .04, .022), .010, R), mir=False); put('body', 'Black', *rbox(C + [0, -.01, .010], (.12, .11, .04), .018, R), mir=False); put('body', 'Black', *tube([C + [0, 0, .02], C + [0, -.06, .16]], .03, n=10), mir=False)
put('body', 'Black', *rbox([0, 1.285, .26], (.21, .058, .028), .012), mir=False); put('body', 'Black', *tube([(0, 1.30, .27), (0, 1.36, .32)], .007, n=8), mir=False)
q, n = cast(col([-.40], 1.04, 1.3), (0, 0, -1)); Rn = frame(n[0]) @ np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]); put('body', 'Permit', *card(q[0] - n[0] * .010, (.075, .055, .001), Rn, 1), mir=False)   # parking permit inside the screen
q, n = backpt([.33], .590); Rn = frame(n[0]) @ np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]); put('body', 'Sticker', *card(q[0] + n[0] * .0008, (.20, .062, .0012), Rn, 1), mir=False)
if Q: [print(len(p[3]), p[0], p[1], np.round((p[2].min(0) + p[2].max(0)) / 2, 2), np.round(np.ptp(p[2], axis=0), 2)) for p in sorted(PARTS, key=lambda p: -len(p[3]))[:26]]
print('all', round(time.time() - t0, 1), sum(len(p[3]) for p in PARTS)); np.save(f'parts{Q}.npy', np.array(PARTS, dtype=object), allow_pickle=True)
