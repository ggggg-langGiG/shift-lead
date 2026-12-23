from kit import *
def wheel(R=.3005, wd=.21, rr=.2125, dish=0., n=160):
    """one wheel, axle along x, outside face to +x, middle at 0: {material: [(P,T,N)...]}"""
    out = {}; put = lambda m, *a: out.setdefault(m, []).append(a if len(a) == 3 else (*a, fnorm(*a)))
    h = wd / 2; k = (R - rr) / .126; o = lambda a: rr + a * k; j = lambda a: h - a * .8
    side = [(h - .030, rr - .010), (h - .016, rr - .002), (h - .010, rr + .004), (h - .008, o(.010)), (h - .0075, o(.014)), (j(.0085), o(.022)), (j(.0062), o(.0235)), (j(.0055), o(.028)), (j(.0065), o(.0295)), (j(.004), o(.042)), (h, o(.066)), (j(.0006), o(.076)), (j(-.0014), o(.077)), (j(-.0012), o(.081)), (j(.0014), o(.082)), (j(.005), o(.096)), (j(.0025), o(.099)), (j(.008), o(.110)), (j(.014), R - .006), (j(.022), R - .0024)]
    g1, g2 = h * .47, h * .13
    prof = side + [(j(.030), R - .0012), (g1 + .005, R - .0002), (g1 + .0046, R - .0065), (g1 - .0046, R - .0065), (g1 - .005, R), (g2 + .0045, R), (g2 + .004, R - .0065), (g2 - .004, R - .0065)]
    prof = prof + [(-a, b) for a, b in prof[::-1]]
    nn = 72 * 4; P, T = lathe(prof, nn); G = P.reshape(len(prof), nn, 3); q = np.arange(nn); rad = np.hypot(G[..., 1], G[..., 2])
    for i, (a, b) in enumerate(prof):
        aa = abs(a)
        if i in (16, 17, len(prof) - 17, len(prof) - 18): G[i, :, 0] -= np.sign(a) * .003 * np.isin(q % 8, (0, 1, 2))
        if b > R - .0062:
            sh = 0 if aa > g1 else 2; d = np.isin((q + sh) % 4, (0, 1)) * (.0052 if aa > g1 + .006 else .003 if g2 < aa < g1 else 0); s = 1 - d / rad[i]; G[i, :, 1] *= s; G[i, :, 2] *= s
    put('Tyre', G.reshape(-1, 3), T[:, ::-1])
    L = h - .006     # outer plane of the rim
    P, T = lathe([(L - .012, rr - .004), (L - .001, rr + .005), (L + .003, rr + .005), (L + .0045, rr + .002)], n); put('RimFace', P, T)
    P, T = lathe([(L + .0045, rr + .002), (L + .003, rr - .002), (L - .004, rr - .006), (L - .012, rr - .0095)], n); put('RimEdge', P, T)
    P, T = lathe([(L - .012, rr - .0095), (L - .022, rr - .016), (L - .05, rr - .022), (0, rr - .026), (-h * .6, rr - .022), (-h + .02, rr - .008), (-h + .012, rr + .003)], n); put('RimDark', P, T)
    # five wide spokes: a bright cut edge each side, a shallow channel down the middle
    rs = np.linspace(.030, rr - .0125, 16); t = (rs - rs[0]) / (rs[-1] - rs[0]); fc = L - .016 - dish * (1 - t)**1.3 - .012 * (1 - t)**1.5 - .006 * np.sin(np.pi * t)
    w = .0265 - .0060 * np.sin(np.pi * np.minimum(t * 1.15, 1)) + .0135 * t**3; dep = .036 - .010 * t; gr = .0045 * step(.10, .30, t) * (1 - step(.80, .97, t))
    for s in range(5):
        ang = 2 * np.pi * s / 5 + np.pi / 2; c, sn = np.cos(ang), np.sin(ang); sec = []
        for i in range(16):
            W = w[i]; f = fc[i]; g = gr[i]; half = [(f - dep[i], W * 1.12), (f - .0060, W), (f - .0052, W - .0002), (f, W - .0046), (f, W - .0050), (f - .0002, W * .50), (f - g, W * .50 - .0035 * g / .0045)]
            sec.append([(a, -b) for a, b in half] + [(a, b) for a, b in half[::-1]])
        sec = np.array(sec); X, Y = sec[..., 0], sec[..., 1]; Rr = np.repeat(rs[:, None], 14, 1); P = np.stack([X, Rr * sn + Y * c, Rr * c - Y * sn], -1)
        for a, b, m in ((0, 2, 'RimDark'), (12, 14, 'RimDark'), (2, 4, 'RimEdge'), (10, 12, 'RimEdge'), (4, 6, 'RimFace'), (8, 10, 'RimFace'), (5, 9, 'RimDark')):
            q2 = P[:, a:b].reshape(-1, 3); t2 = quads(16, b - a); nrm = fnorm(q2, t2)
            want = nrm[:, 0].mean() if m != 'RimDark' or a == 5 else (nrm @ np.array([0, c, -sn])).mean() * (-1 if a == 0 else 1)
            put(m, q2, t2 if want > 0 else t2[:, ::-1])
    f0 = fc[0]
    P, T = lathe([(f0 - .035, .060), (f0 - .006, .058), (f0 + .001, .053), (f0 + .0015, .034), (f0 - .004, .031), (f0 - .004, .0001)], 60); put('RimFace', P, T)
    P, T = lathe([(f0 - .004, .029), (f0 + .008, .0275), (f0 + .0105, .024), (f0 + .0105, .020), (f0 + .009, .0185), (f0 + .009, .0001)], 40); put('GlossBlack', P, T)
    for s in range(5):
        a = 2 * np.pi * (s + .5) / 5 + np.pi / 2; e = np.array([0, .0425 * np.sin(a), .0425 * np.cos(a)])
        P, T = lathe([(f0 - .001, .0082), (f0 + .010, .0075), (f0 + .012, .005), (f0 + .012, .0001)], 6); put('Steel', *split(P + e, T, 30))
    P, T = lathe([(L - .085 - dish, .055), (L - .058 - dish, .055), (L - .056 - dish, .058), (L - .056 - dish, .148), (L - .058 - dish, .1495), (L - .076 - dish, .1495), (L - .078 - dish, .148), (L - .078 - dish, .06)], 72); put('Disc', *split(P, T, 40))
    P, T = lathe([(-.03 - dish * .5, .0001), (-.03 - dish * .5, rr - .012)], 48); put('Black', P, T)
    return out, L - .067 - dish
def caliper():
    a = np.linspace(-.44, .44, 12); r = .132; return tube(np.stack([np.zeros(12), r * np.sin(a), -r * np.cos(a)], 1), .032, .024, up=np.stack([np.zeros(12), np.sin(a), -np.cos(a)], 1), n=12, sq=5)
