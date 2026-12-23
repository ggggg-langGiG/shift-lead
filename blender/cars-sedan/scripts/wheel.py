from kit import *
def wheel(R=.310, wd=.200, rr=.214, n=160, nt=68):
    """one wheel, axle along x, outside face to +x, middle at 0: {material: [(P,T,N)...]}. Plain five-spoke alloy."""
    out = {}; put = lambda m, *a: out.setdefault(m, []).append(a if len(a) == 3 else (*a, fnorm(*a)))
    h = wd / 2; o = h - .1175; k_ = (R - rr) / .126; s_ = lambda d: rr + d * k_
    side = [(.080 + o, rr - .012), (.094 + o, rr - .004), (.103 + o, rr + .004), (.106 + o, rr + .008), (h - .0095, s_(.012)), (h - .0085, s_(.022)), (h - .0055, s_(.026)), (h - .0065, s_(.0275)), (h - .004, s_(.040)), (h, s_(.066)), (h - .0006, s_(.078)), (h + .0012, s_(.079)), (h + .001, s_(.083)), (h - .0014, s_(.084)), (h - .005, s_(.097)), (h - .0025, s_(.099)), (h - .008, R - .014), (h - .013, R - .0065), (h - .020, R - .0028)]
    half = [(h - .027, R - .0014), (.046, R - .0003), (.0455, R - .007), (.0375, R - .007), (.037, R), (.0125, R), (.012, R - .007), (.0045, R - .007)]
    prof = side + half; prof = prof + [(-a, b) for a, b in prof[::-1]]; nn = nt * 4; P, T = lathe(prof, nn); G = P.reshape(len(prof), nn, 3); k = np.arange(nn); rad = np.hypot(G[..., 1], G[..., 2])
    for i, (a, b) in enumerate(prof):
        aa = abs(a)
        if b > R - .0070:
            sh = 0 if aa > .04 else 2; d = np.isin((k + sh) % 4, (0, 1)) * (.0055 if aa > .0465 else .003 if .0118 < aa < .038 else 0)
            if b < R - .0064 and aa < .05: d = d * 0
            s = 1 - d / rad[i]; G[i, :, 1] *= s; G[i, :, 2] *= s
    put('Tyre', G.reshape(-1, 3), T[:, ::-1])
    lip = [(.094, rr - .006), (.105, rr + .005), (.1085, rr + .005), (.110, rr + .001), (.108, rr - .005), (.099, rr - .012), (.092, rr - .018)]; P, T = lathe([(a + o, b) for a, b in lip], n); put('RimFace', P, T)
    P, T = lathe([(a + o, b) for a, b in [(.092, rr - .018), (.080, rr - .024), (.03, rr - .032), (-.05, rr - .028), (-.10, rr - .010), (-.105, rr + .004)]], n); put('RimDark', P, T)
    # five broad spokes: waisted, a shallow valley down the middle, wide feet at hub and lip
    m = 18; rs = np.linspace(.034, rr - .012, m); t = (rs - rs[0]) / (rs[-1] - rs[0]); face = o + .078 + .021 * t**1.5 - .007 * np.sin(np.pi * t); W = .0265 - .0055 * np.sin(np.pi * t**.8) + .016 * t**6 + .004 * (1 - t)**4; dep = .038 - .012 * t; va = .0042 * np.sin(np.pi * np.clip(t * 1.05, 0, 1))**.6
    for s in range(5):
        ang = 2 * np.pi * s / 5 + np.pi / 2; sec = []
        for i in range(m):
            w, F, b = W[i], face[i], .0032; sec.append([(F - dep[i], -w * 1.12), (F - b * 1.5, -w), (F - b * .4, -w + b * .5), (F, -w + b * 1.4), (F - .0004, -w * .52), (F - va[i], -w * .30), (F - va[i] * 1.12, 0), (F - va[i], w * .30), (F - .0004, w * .52), (F, w - b * 1.4), (F - b * .4, w - b * .5), (F - b * 1.5, w), (F - dep[i], w * 1.12)])
        sec = np.array(sec); X, Y = sec[..., 0], sec[..., 1]; Rr = np.sqrt(np.maximum(rs[:, None]**2 - np.where(t[:, None] > .9, Y**2 * (t[:, None] - .9) * 10, 0), 1e-6)); c, sn = np.cos(ang), np.sin(ang); P = np.stack([X, Rr * sn + Y * c, Rr * c - Y * sn], -1)
        for a, b, mat in ((1, 12, 'RimFace'), (0, 2, 'RimDark'), (11, 13, 'RimDark')):
            q = P[:, a:b].reshape(-1, 3); t2 = quads(m, b - a); nrm = fnorm(q, t2); w = np.array([1., 0, 0]) if mat == 'RimFace' else np.array([0, c, -sn]) * (-1 if a == 0 else 1); put(mat, q, t2 if (nrm @ w).mean() > 0 else t2[:, ::-1])
    P, T = lathe([(o + .030, .062), (o + .064, .059), (o + .0745, .054), (o + .0775, .046), (o + .0775, .030), (o + .073, .027), (o + .073, .0001)], 60); put('RimFace', P, T)
    P, T = lathe([(o + .072, .0265), (o + .080, .0255), (o + .082, .022), (o + .083, .0001)], 40); put('SatinDark', P, T)
    for s in range(5):
        a = 2 * np.pi * (s + .5) / 5 + np.pi / 2; P, T = lathe([(o + .066, .0090), (o + .080, .0082), (o + .082, .005), (o + .082, .0001)], 6); P = P + [0, .0405 * np.sin(a), .0405 * np.cos(a)]; put('Steel', *split(P, T, 30))
        P, T = lathe([(o + .0782, .0118), (o + .0776, .0001)], 16); put('RimDark', P + [0, .0405 * np.sin(a), .0405 * np.cos(a)], T)
    P, T = lathe([(o + .030, .056), (o + .030, .078), (o + .026, .080), (o + .026, .144), (o + .024, .1455), (o + .004, .1455), (o + .002, .144), (o + .002, .06)], 72); put('Disc', *split(P, T, 40))
    P, T = lathe([(-.03, .0001), (-.03, rr - .015)], 48); put('Black', P, T); return out
def caliper():
    a = np.linspace(-.45, .45, 12); pth = np.stack([np.full(12, .000), .128 * np.sin(a), -.128 * np.cos(a)], 1); return tube(pth, .032, .026, up=np.stack([np.zeros(12), np.sin(a), -np.cos(a)], 1), n=12, sq=5)
