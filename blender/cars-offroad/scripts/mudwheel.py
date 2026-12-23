"""17-inch six-spoke rim and a mud tyre with real tread blocks. Axle along x, outside to +x."""
from kit import *
R0, WD, RR0 = .390, .262, .222
def crown(x): return R0 - .010 * np.abs(x / .125)**3
def block(x0, x1, a0, a1, h, skew=0., n=3, cut=.75):
    """one rubber block on the tread: x0..x1 across, a0..a1 round (radians), h high, top a bit smaller than its foot"""
    xs = np.linspace(x0, x1, n); G = []
    for lift, k in ((-.004, 1.0), (h - .003, .94), (h, .84)):
        for t in (0, 1):
            m = (a0 + a1) / 2; a = m + (t - .5) * (a1 - a0) * k; x = (x0 + x1) / 2 + (xs - (x0 + x1) / 2) * (1 - (1 - k) * .5); aa = a + skew * (xs - x0) / max(x1 - x0, 1e-6); r = crown(x) - h + lift
            G.append(np.stack([x, r * np.sin(aa), r * np.cos(aa)], 1))
    V = np.concatenate(G); I = lambda l, t, i: (l * 2 + t) * n + i; T = []
    def q(a, b, c, d): T.extend([(a, b, c), (a, c, d)])
    for l in (0, 1):
        for i in range(n - 1): q(I(l, 0, i), I(l, 0, i+1), I(l+1, 0, i+1), I(l+1, 0, i)); q(I(l, 1, i+1), I(l, 1, i), I(l+1, 1, i), I(l+1, 1, i+1))
        q(I(l, 1, 0), I(l, 0, 0), I(l+1, 0, 0), I(l+1, 1, 0)); q(I(l, 0, n-1), I(l, 1, n-1), I(l+1, 1, n-1), I(l+1, 0, n-1))
    for i in range(n - 1): q(I(2, 0, i), I(2, 0, i+1), I(2, 1, i+1), I(2, 1, i))
    return orient(V, np.array(T))
def tread(N=30, h=.013):
    Ps, Ts, n = [], [], 0; p = 2 * np.pi / N
    for i in range(N):
        a = i * p
        for s in (-1, 1):
            o = 0 if s > 0 else p * .5; L = [(.066, .127 if i % 2 else .121, a + o, a + o + p * .60, .0), (.006, .054, a + o + p * .10 + .02, a + o + p * .66 + .02, .055), ]
            for x0, x1, b0, b1, sk in L:
                V, T = block(x0, x1, b0, b1, h, sk); V = V * [s, 1, 1]; T = T if s > 0 else T[:, ::-1]; Ps.append(V); Ts.append(T + n); n += len(V)
            # side lug: runs down over the shoulder
            x = .1215 if i % 2 else .1190; V, T, _ = rbox([0, 0, 0], (.013, .040 if i % 2 else .028, R0 * p * .50), .003); r = R0 - .035; aa = a + o + p * .30
            V = np.stack([V[:, 0] + x, 0 * V[:, 0], 0 * V[:, 0]], 1) + (V[:, 1] + r)[:, None] * [0, np.sin(aa), np.cos(aa)] + V[:, 2][:, None] * [0, np.cos(aa), -np.sin(aa)]; V, T = orient(V, T)
            V = V * [s, 1, 1]; T = T if s > 0 else T[:, ::-1]; Ps.append(V); Ts.append(T + n); n += len(V)
    return np.concatenate(Ps), np.concatenate(Ts)
def carcass(n=120):
    h = WD / 2; r = RR0
    pr = [(.080, r - .014), (.096, r - .004), (.104, r + .004), (.108, r + .012), (h - .012, r + .024), (h - .006, r + .030), (h - .0055, r + .034), (h - .009, r + .036), (h - .003, r + .062), (h - .002, r + .078), (h + .0008, r + .080), (h + .0005, r + .084), (h - .003, r + .086), (h - .006, r + .108), (h - .010, R0 - .030), (h - .020, R0 - .0165), (h - .040, R0 - .0135), (0, R0 - .013)]
    pr = pr + [(-a, b) for a, b in pr[-2::-1]]; P, T = lathe(pr, n); return P, T[:, ::-1]
def face(P):
    """outside face of the rim: a thick dish with six windows"""
    x, r = P[:, 0], np.hypot(P[:, 1], P[:, 2]); a = np.arctan2(P[:, 1], P[:, 2]); k = np.pi / 3; b = np.abs((a + k / 2) % k - k / 2)
    xf = .072 - .030 * step(.060, .150, r) + .036 * step(.140, .205, r); t = .013 + .010 * step(.12, .06, r)
    slab = smax(x - xf - .004 * step(.17, .05, r), xf - t * 1.6 - x, .008)
    w = b * np.maximum(r, .02); hw = .058 * (r - .055) / .15 + .004; win = smax(smax(w - hw, .092 - r, .030), r - .187, .030)     # the opening between two spokes
    rib = np.abs(np.abs(k / 2 - b) * r) - .006; slab = slab + 0 * rib
    f = smax(slab, -win, .010); f = smax(f, r - RR0 + .006, .004)
    groove = smax(np.abs((k / 2 - b) * r) - .0065, smax(.082 - r, r - .165, .01), .005); f = smax(f, -smax(groove, xf - .0045 - x, .003), .003)
    return smax(f, .030 - r, .004)
def wheel():
    out = {}; put = lambda m, P, T, N=None: out.setdefault(m, []).append((P, T, fnorm(P, T) if N is None else N))
    put('Tyre', *split(*tread(), 35)); put('Tyre', *carcass())
    from simplify import simplify; P, T = simplify(face, *implicit(face, (.0, -.226, -.226), (.095, .226, .226), .0058, 4), .0004); put('RimFace', P, T, normals(face, P))
    r = RR0; put('RimFace', *lathe([(.080, r - .020), (.092, r - .010), (.104, r - .004), (.110, r + .004), (.114, r + .006), (.115, r + .002), (.113, r - .006), (.100, r - .013), (.082, r - .024)][::1], 120))
    put('RimDark', *lathe([(.090, r - .018), (.075, r - .024), (.03, r - .040), (-.05, r - .034), (-.10, r - .010), (-.105, r + .004)], 96))
    P, T = lathe([(.074, .036), (.092, .035), (.097, .031), (.0985, .024), (.0985, .0001)], 48); put('GlossBlack', P, T)
    for i in range(12):                                                                                  # ring of small bolts on the lip
        a = 2 * np.pi * i / 12 + .13; P, T = lathe([(.066, .0062), (.0825, .0058), (.084, .004), (.084, .0001)], 6); put('Steel', *split(P + [0, .199 * np.sin(a), .199 * np.cos(a)], T, 30))
    for i in range(6):
        a = 2 * np.pi * i / 6 + np.pi / 6; P, T = lathe([(.060, .0115), (.086, .0105), (.090, .0065), (.090, .0001)], 6); put('Steel', *split(P + [0, .058 * np.sin(a), .058 * np.cos(a)], T, 30))
    put('Disc', *split(*lathe([(.026, .066), (.026, .092), (.022, .094), (.022, .152), (.020, .1535), (-.002, .1535), (-.004, .152), (-.004, .07)], 72), 40)); put('Black', *lathe([(-.03, .0001), (-.03, .20)], 48))
    return out
def caliper():
    a = np.linspace(-.42, .42, 12); return tube(np.stack([np.full(12, .010), .138 * np.sin(a), -.138 * np.cos(a)], 1), .034, .027, up=np.stack([np.zeros(12), np.sin(a), -np.cos(a)], 1), n=12, sq=5)
if __name__ == '__main__':
    o = wheel(); c = caliper(); print({m: sum(len(t) for _, t, _ in l) for m, l in o.items()})
    np.save('../w/wheel.npy', np.array([(m, *x) for m, l in o.items() for x in l], dtype=object), allow_pickle=True); np.save('../w/caliper.npy', np.array([c[0], c[1]], dtype=object), allow_pickle=True)
