from kit import *
def wheel(R=.325, wd=.225, rr=.236, hub=.045, n=192):
    """parts of one wheel, axle along x, outside face to +x, middle at 0: {material: [(P,T,N)...]}"""
    out = {}; put = lambda m, *a: out.setdefault(m, []).append(a if len(a) == 3 else (*a, fnorm(*a)))
    h = wd / 2
    # tyre: sidewall, shoulder, tread with four grooves and cut blocks
    side = [(.080, rr - .012), (.094, rr - .004), (.103, rr + .004), (.106, rr + .010), (.108, rr + .012), (h - .0085, rr + .022), (h - .0062, rr + .0225), (h - .0055, rr + .026), (h - .0065, rr + .0265), (h - .004, rr + .040), (h, rr + .068), (h - .0006, rr + .078), (h + .0014, rr + .0785), (h + .0012, rr + .082), (h - .0014, rr + .0825), (h - .005, rr + .096), (h - .0025, rr + .098), (h - .008, rr + .110), (h - .014, rr + .1185), (h - .022, rr + .123)]
    half = [(h - .030, R - .0015), (.056, R - .0003), (.0555, R - .008), (.0455, R - .008), (.045, R), (.0145, R), (.014, R - .008), (.005, R - .008)]
    prof = side + half
    rim0 = rr; prof = [(a, rim0 + (b - rim0) * (R - rim0) / .126 if i < len(side) else b) for i, (a, b) in enumerate(prof)]; prof = prof + [(-a, b) for a, b in prof[::-1]]
    nn = 80 * 4; P, T = lathe([(a, b) for a, b in prof], nn); G = P.reshape(len(prof), nn, 3); x = G[..., 0]; k = np.arange(nn)
    rad = np.hypot(G[..., 1], G[..., 2])
    for i, (a, b) in enumerate(prof):
        aa = abs(a)
        if i in (16, 17, len(prof) - 17, len(prof) - 18): G[i, :, 0] -= np.sign(a) * .0035 * np.isin(k % 8, (0, 1, 2))
        if b > R - .0085:
            sh = 0 if aa > .05 else 2; d = np.isin((k + sh) % 4, (0, 1)) * (.0065 if aa > .0565 else .0035 if .014 < aa < .046 else 0)
            if (b < R - .007 and aa < .06): d = d * 0
            s = 1 - d / rad[i]; G[i, :, 1] *= s; G[i, :, 2] *= s
    put('Tyre', *split(G.reshape(-1, 3), T[:, ::-1], 35) if False else (G.reshape(-1, 3), T[:, ::-1]))
    # rim: lip, barrel
    lip = [(.094, rr - .006), (.106, rr + .006), (.110, rr + .006), (.112, rr + .002), (.110, rr - .004), (.100, rr - .012), (.092, rr - .018)]
    P, T = lathe(lip, n); put('RimLip', P, T)
    bar = [(.092, rr - .018), (.080, rr - .026), (.03, rr - .036), (-.05, rr - .030), (-.10, rr - .010), (-.105, rr + .004)]
    P, T = lathe(bar, n); put('RimDark', P, T)
    # ten slim spokes, each forking in two towards the rim
    rs = np.linspace(.040, rr - .012, 18); t = (rs - rs[0]) / (rs[-1] - rs[0]); face = .072 + .030 * t**1.3 - .010 * np.sin(np.pi * t)
    for s in range(10):
        for e in (-1, 1):
            ang = 2 * np.pi * s / 10 + np.pi / 2; spread = e * (.0036 + .0300 * step(.18, 1.10, t) * 1.12); w = .0066 - .0012 * np.sin(np.pi * t) + .007 * t**9; dep = .036 - .012 * t; sec = []
            for i, r in enumerate(rs):
                b = .0022; q = w[i]; sec.append([(face[i] - dep[i], -q * 1.3), (face[i] - b * 1.6, -q), (face[i], -q + b), (face[i] + .0008, 0), (face[i], q - b), (face[i] - b * 1.6, q), (face[i] - dep[i], q * 1.3)])
            sec = np.array(sec); X = sec[..., 0]; Y = sec[..., 1] + spread[:, None]; Rr = np.repeat(rs[:, None], 7, 1); c, sn = np.cos(ang), np.sin(ang); P = np.stack([X, Rr * sn + Y * c, Rr * c - Y * sn], -1)
            for a, b, m in ((1, 6, 'RimFace'), (0, 2, 'RimDark'), (5, 7, 'RimDark')):
                q = P[:, a:b].reshape(-1, 3); t2 = quads(18, b - a); nrm = fnorm(q, t2)
                if m == 'RimFace' and nrm[:, 0].mean() < 0: t2 = t2[:, ::-1]
                if m == 'RimDark' and (nrm @ (np.array([0, c, -sn]) * (-1 if a == 0 else 1))).mean() < 0: t2 = t2[:, ::-1]
                put(m, q, t2)
    P, T = lathe([(.030, .070), (.066, .066), (.074, .060), (.0755, .034), (.070, .031), (.070, .0001)], 60); put('RimFace', P, T)
    P, T = lathe([(.070, .030), (.079, .029), (.081, .026), (.082, .0001)], 40); put('GlossBlack', P, T)
    for s in range(5):
        a = 2 * np.pi * (s + .5) / 5 + np.pi / 2; P, T = lathe([(.066, .0105), (.082, .0095), (.0845, .006), (.0845, .0001)], 6); P = P + [0, .047 * np.sin(a), .047 * np.cos(a)]; put('Steel', *split(P, T, 30))
        P, T = lathe([(.0758, .0135), (.0752, .0001)], 16); put('RimDark', P + [0, .047 * np.sin(a), .047 * np.cos(a)], T)
    P, T = lathe([(.030, .066), (.030, .092), (.026, .094), (.026, .168), (.024, .1695), (.004, .1695), (.002, .168), (.002, .07)], 72); put('Disc', *split(P, T, 40))
    P, T = lathe([(-.03, .0001), (-.03, .235)], 48); put('Black', P, T)
    return out
def caliper():
    a = np.linspace(-.42, .42, 12); pth = np.stack([np.full(12, .018), .150 * np.sin(a), -.150 * np.cos(a)], 1); return tube(pth, .036, .030, up=np.stack([np.zeros(12), np.sin(a), -np.cos(a)], 1), n=12, sq=5)
