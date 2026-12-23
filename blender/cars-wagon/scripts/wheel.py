from kit import *
def wheel(R=.315, wd=.205, rr=.206, hub=.045, n=192):
    """parts of one wheel, axle along x, outside face to +x, middle at 0: {material: [(P,T,N)...]}"""
    out = {}; put = lambda m, *a: out.setdefault(m, []).append(a if len(a) == 3 else (*a, fnorm(*a)))
    h = wd / 2; k_ = (R - rr) / .126; dx = h - .1175
    # tyre: sidewall, shoulder, tread with four grooves and cut blocks
    side = [(.080 + dx, rr - .012), (.094 + dx, rr - .004), (.103 + dx, rr + .004 * k_), (.106 + dx, rr + .010 * k_), (.108 + dx, rr + .012 * k_), (h - .0085, rr + .022 * k_), (h - .0062, rr + .0225 * k_), (h - .0055, rr + .026 * k_), (h - .0065, rr + .0265 * k_), (h - .004, rr + .040 * k_), (h, rr + .068 * k_), (h - .0006, rr + .078 * k_), (h + .0014, rr + .0785 * k_), (h + .0012, rr + .082 * k_), (h - .0014, rr + .0825 * k_), (h - .005, rr + .096 * k_), (h - .0025, rr + .098 * k_), (h - .008, R - .016), (h - .014, R - .0075), (h - .022, R - .003)]
    half = [(h - .030, R - .0015), (.056, R - .0003), (.0555, R - .008), (.0455, R - .008), (.045, R), (.0145, R), (.014, R - .008), (.005, R - .008)]
    prof = side + half; prof = prof + [(-a, b) for a, b in prof[::-1]]
    nn = 80 * 4; P, T = lathe([(a, b) for a, b in prof], nn); G = P.reshape(len(prof), nn, 3); x = G[..., 0]; k = np.arange(nn)
    rad = np.hypot(G[..., 1], G[..., 2])
    for i, (a, b) in enumerate(prof):
        aa = abs(a)
        if abs(b - (rr + .098 * k_)) < 1e-6 or abs(b - (R - .016)) < 1e-6: G[i, :, 0] -= np.sign(a) * .0035 * np.isin(k % 8, (0, 1, 2))
        if b > R - .0085:
            sh = 0 if aa > .05 else 2; d = np.isin((k + sh) % 4, (0, 1)) * (.0065 if aa > .0565 else .0035 if .014 < aa < .046 else 0)
            if (b < R - .007 and aa < .06): d = d * 0
            s = 1 - d / rad[i]; G[i, :, 1] *= s; G[i, :, 2] *= s
    put('Tyre', *split(G.reshape(-1, 3), T[:, ::-1], 35) if False else (G.reshape(-1, 3), T[:, ::-1]))
    # rim: lip, barrel
    lip = [(.094, rr - .006), (.106, rr + .006), (.110, rr + .006), (.112, rr + .002), (.110, rr - .004), (.100, rr - .012), (.092, rr - .018)]
    P, T = lathe(lip, n); put('RimFace', P, T)
    bar = [(.092, rr - .018), (.080, rr - .026), (.03, rr - .036), (-.05, rr - .030), (-.10, rr - .010), (-.105, rr + .004)]
    P, T = lathe(bar, n); put('RimDark', P, T)
    # fifteen slim spokes, dished, running up into the lip
    rs = np.linspace(.052, rr - .012, 13); t = (rs - rs[0]) / (rs[-1] - rs[0]); ns = 15
    face = .080 + .022 * t**1.5 - .012 * np.sin(np.pi * t)
    for s in range(ns):
        ang = 2 * np.pi * s / ns + np.pi / 2; w = .0088 - .0016 * np.sin(np.pi * t) + .0075 * t**7; dep = .032 - .010 * t; sec = []
        for i, r in enumerate(rs): b = .0025; Wd = w[i]; sec.append([(face[i] - dep[i], -Wd * 1.2), (face[i] - b * 1.5, -Wd), (face[i], -Wd + b), (face[i] + .0008, 0), (face[i], Wd - b), (face[i] - b * 1.5, Wd), (face[i] - dep[i], Wd * 1.2)])
        sec = np.array(sec); X = sec[..., 0]; Y = sec[..., 1]; Rr = np.repeat(rs[:, None], 7, 1); c, sn = np.cos(ang), np.sin(ang)
        P = np.stack([X, Rr * sn + Y * c, Rr * c - Y * sn], -1)
        for a, b in ((1, 6), (0, 2), (5, 7)):
            q = P[:, a:b].reshape(-1, 3); t2 = quads(13, b - a); nrm = fnorm(q, t2); outw = np.array([1, 0, 0]) if b - a > 2 else np.array([0, c, -sn]) * (-1 if a == 0 else 1)
            if (nrm @ outw).mean() < 0: t2 = t2[:, ::-1]
            put('RimFace' if b - a > 2 else 'RimSide', q, t2)
    P, T = lathe([(.040, .068), (.074, .066), (.0815, .060), (.0825, .031), (.077, .028), (.077, .0001)], 60); put('RimFace', P, T)
    P, T = lathe([(.077, .027), (.086, .0255), (.088, .021), (.0885, .0001)], 40); put('RimFace', P, T)
    P, T = lathe([(.0884, .017), (.0895, .0165), (.0895, .0001)], 32); put('GlossBlack', P, T)
    for s in range(5):
        a = 2 * np.pi * (s + .5) / 5 + np.pi / 2; P, T = lathe([(.072, .0095), (.088, .0088), (.090, .006), (.090, .0001)], 6); P = P + [0, .045 * np.sin(a), .045 * np.cos(a)]; put('Steel', *split(P, T, 30))
        P, T = lathe([(.0827, .0125), (.0822, .0001)], 16); put('RimDark', P + [0, .045 * np.sin(a), .045 * np.cos(a)], T)
    P, T = lathe([(.030, .060), (.030, .076), (.026, .078), (.026, .138), (.024, .1395), (.004, .1395), (.002, .138), (.002, .06)], 72); put('Disc', *split(P, T, 40))
    P, T = lathe([(-.03, .0001), (-.03, .190)], 48); put('Black', P, T)
    for m in out:
        if m != 'Tyre': out[m] = [(P + [dx, 0, 0], T, N) for P, T, N in out[m]]
    return out
def caliper():
    a = np.linspace(-.42, .42, 12); pth = np.stack([np.full(12, .018), .122 * np.sin(a), -.122 * np.cos(a)], 1); return tube(pth, .032, .026, up=np.stack([np.zeros(12), np.sin(a), -np.cos(a)], 1), n=12, sq=5)
