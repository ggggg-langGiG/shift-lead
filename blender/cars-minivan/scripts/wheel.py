from kit import *
def wheel(R=.376, wd=.235, rr=.250, hub=.045, n=192):
    """parts of one wheel, axle along x, outside face to +x, middle at 0: {material: [(P,T,N)...]}"""
    out = {}; put = lambda m, *a: out.setdefault(m, []).append(a if len(a) == 3 else (*a, fnorm(*a)))
    h = wd / 2
    # tyre: sidewall, shoulder, tread with four grooves and cut blocks
    side = [(.080, rr - .012), (.094, rr - .004), (.103, rr + .004), (.106, rr + .010), (.108, rr + .012), (h - .0085, rr + .022), (h - .0062, rr + .0225), (h - .0055, rr + .026), (h - .0065, rr + .0265), (h - .004, rr + .040), (h, rr + .068), (h - .0006, rr + .078), (h + .0014, rr + .0785), (h + .0012, rr + .082), (h - .0014, rr + .0825), (h - .005, rr + .096), (h - .0025, rr + .098), (h - .008, R - .016), (h - .014, R - .0075), (h - .022, R - .003)]
    half = [(h - .030, R - .0015), (.056, R - .0003), (.0555, R - .008), (.0455, R - .008), (.045, R), (.0145, R), (.014, R - .008), (.005, R - .008)]
    prof = side + half; prof = prof + [(-a, b) for a, b in prof[::-1]]
    nn = 80 * 4; P, T = lathe([(a, b) for a, b in prof], nn); G = P.reshape(len(prof), nn, 3); x = G[..., 0]; k = np.arange(nn)
    rad = np.hypot(G[..., 1], G[..., 2])
    for i, (a, b) in enumerate(prof):
        aa = abs(a)
        if abs(b - (rr + .098)) < 1e-6 or abs(b - (R - .016)) < 1e-6: G[i, :, 0] -= np.sign(a) * .0035 * np.isin(k % 8, (0, 1, 2))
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
    # nine plain spokes, each a rounded bar that widens where it meets the rim
    rs = np.linspace(.052, rr - .012, 12); t = (rs - rs[0]) / (rs[-1] - rs[0]); face = .080 + .022 * t**1.5 - .007 * np.sin(np.pi * t)
    for s in range(9):
        ang = 2 * np.pi * s / 9 + np.pi / 2; w = .0150 + .0045 * t + .012 * t**7 + .006 * (1 - t)**5; dep = .038 - .012 * t; c, sn = np.cos(ang), np.sin(ang); sec = []
        for i in range(12):
            W = w[i]; F = face[i]; sec.append([(F - dep[i], -W * 1.2), (F - .010, -W), (F - .003, -W + .0025), (F, -W * .5), (F + .0012, 0), (F, W * .5), (F - .003, W - .0025), (F - .010, W), (F - dep[i], W * 1.2)])
        sec = np.array(sec); X = sec[..., 0]; Y = sec[..., 1]; Rr = np.repeat(rs[:, None], 9, 1); P = np.stack([X, Rr * sn + Y * c, Rr * c - Y * sn], -1)
        for a, b, m in ((1, 8, 'RimFace'), (0, 2, 'RimDark'), (7, 9, 'RimDark')):
            q = P[:, a:b].reshape(-1, 3); t2 = quads(12, b - a); nrm = fnorm(q, t2)
            o = np.array([1., 0, 0]) if m == 'RimFace' else np.array([0, c, -sn]) * (-1 if a == 0 else 1)
            put(m, q, t2 if (nrm @ o).mean() > 0 else t2[:, ::-1])
    P, T = lathe([(.030, .074), (.068, .071), (.077, .064), (.0785, .036), (.073, .033), (.073, .0001)], 60); put('RimFace', P, T)
    P, T = lathe([(.070, .030), (.079, .029), (.081, .026), (.082, .0001)], 40); put('GlossBlack', P, T)
    for s in range(5):
        a = 2 * np.pi * (s + .5) / 5 + np.pi / 2; P, T = lathe([(.066, .0105), (.082, .0095), (.0845, .006), (.0845, .0001)], 6); P = P + [0, .047 * np.sin(a), .047 * np.cos(a)]; put('Steel', *split(P, T, 30))
        P, T = lathe([(.0758, .0135), (.0752, .0001)], 16); put('RimDark', P + [0, .047 * np.sin(a), .047 * np.cos(a)], T)
    P, T = lathe([(.030, .066), (.030, .092), (.026, .094), (.026, .168), (.024, .1695), (.004, .1695), (.002, .168), (.002, .07)], 72); put('Disc', *split(P, T, 40))
    P, T = lathe([(-.03, .235), (-.03, .0001)], 48); put('Black', P, T)
    k = np.array([.90, .865, .865])          # built at the big size, brought down to this car's 0.65 m tyre
    return {m: [(P * k, T, fnorm(P * k, T)) for P, T, _ in l] for m, l in out.items()}
def caliper():
    a = np.linspace(-.42, .42, 12); pth = np.stack([np.full(12, .018), .150 * np.sin(a), -.150 * np.cos(a)], 1); P, T = tube(pth, .036, .030, up=np.stack([np.zeros(12), np.sin(a), -np.cos(a)], 1), n=12, sq=5); return P * [.9, .865, .865], T
