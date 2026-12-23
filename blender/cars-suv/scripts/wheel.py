from kit import *
import kit
def wheel(R=.376, wd=.235, rr=.250, hub=.045, n=192):
    """parts of one wheel, axle along x, outside face to +x, middle at 0: {material: [(P,T,N)...]}"""
    if kit.Q: return game_wheel(R, wd, rr)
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
    # five split spokes
    rs = np.linspace(.040, rr - .013, 14); t = (rs - rs[0]) / (rs[-1] - rs[0])
    face = .076 + .026 * t**1.4 - .010 * np.sin(np.pi * t)
    for s in range(5):
        for e in (-1, 1):
            ang = 2 * np.pi * s / 5 + np.pi / 2; spread = e * (.0195 + .034 * t**1.15); w = .0168 - .0035 * np.sin(np.pi * t) + .010 * t**5; dep = .040 - .012 * t
            sec = []
            for i, r in enumerate(rs):
                b = .0035; W = w[i]
                sec.append([(face[i] - dep[i], -W * 1.15), (face[i] - b * 1.4, -W), (face[i], -W + b), (face[i] + .0006, 0), (face[i], W - b), (face[i] - b * 1.4, W), (face[i] - dep[i], W * 1.15)])
            sec = np.array(sec); X = sec[..., 0]; Y = sec[..., 1] + spread[:, None]; Rr = np.repeat(rs[:, None], 7, 1); c, sn = np.cos(ang), np.sin(ang)
            P = np.stack([X, Rr * sn + Y * c, Rr * c - Y * sn], -1); 
            for a, b, m in ((1, 6, 'RimFace'), (0, 2, 'RimDark'), (5, 7, 'RimDark')):
                q = P[:, a:b].reshape(-1, 3); t2 = quads(14, b - a); nrm = fnorm(q, t2)
                if m == 'RimFace' and nrm[:, 0].mean() < 0: t2 = t2[:, ::-1]
                if m == 'RimDark':
                    outw = np.array([0, c, -sn]) * (-1 if a == 0 else 1)
                    if (nrm @ outw).mean() < 0: t2 = t2[:, ::-1]
                put(m, q, t2)
    P, T = lathe([(.030, .070), (.066, .066), (.074, .060), (.0755, .034), (.070, .031), (.070, .0001)], 60); put('RimFace', P, T)
    P, T = lathe([(.070, .030), (.079, .029), (.081, .026), (.082, .0001)], 40); put('GlossBlack', P, T)
    for s in range(5):
        a = 2 * np.pi * (s + .5) / 5 + np.pi / 2; P, T = lathe([(.066, .0105), (.082, .0095), (.0845, .006), (.0845, .0001)], 6); P = P + [0, .047 * np.sin(a), .047 * np.cos(a)]; put('Steel', *split(P, T, 30))
        P, T = lathe([(.0758, .0135), (.0752, .0001)], 16); put('RimDark', P + [0, .047 * np.sin(a), .047 * np.cos(a)], T)
    P, T = lathe([(.030, .066), (.030, .092), (.026, .094), (.026, .168), (.024, .1695), (.004, .1695), (.002, .168), (.002, .07)], 72); put('Disc', *split(P, T, 40))
    P, T = lathe([(-.03, .0001), (-.03, .235)], 48); put('Black', P, T)
    return out
def game_wheel(R, wd, rr):
    """light wheel: smooth tyre with tread and side wall from the shared texture (u round, v across), modelled rim"""
    hi = kit.Q == 1; out = {}; put = lambda m, *a: out.setdefault(m, []).append(a if len(a) >= 3 else (*a, fnorm(*a))); h = wd / 2; n = 26 if hi else 14
    a = np.linspace(0, 2 * np.pi, n + 1); ca, sa = np.cos(a), np.sin(a)
    def turn(prof, nrm, v, mat):
        p = np.array(prof, float); m = len(p); P = np.stack([np.repeat(p[:, :1], n + 1, 1), p[:, 1:] * sa, p[:, 1:] * ca], -1).reshape(-1, 3); q = unit(np.array(nrm, float)); N = np.stack([np.repeat(q[:, :1], n + 1, 1), q[:, 1:] * sa, q[:, 1:] * ca], -1).reshape(-1, 3)
        T = quads(m, n + 1); g = fnorm(P, T); T = T if (g * N).sum() > 0 else T[:, ::-1]; uv = np.stack([np.tile(np.linspace(0, 1, n + 1), m), np.repeat(v, n + 1)], 1) if v is not None else None
        put(mat, P, T, N, uv) if uv is not None else put(mat, P, T, N)
    # texture rows: tread .02-.15, side wall .17-.33
    turn([(h - .016, R - .006), (.0, R), (-h + .016, R - .006)] if hi else [(h - .016, R - .004), (-h + .016, R - .004)], [(.25, 1), (0, 1), (-.25, 1)] if hi else [(.2, 1), (-.2, 1)], [.02, .085, .15] if hi else [.02, .15], 'TyreTex')
    for s in ((1, -1) if hi else (1,)): turn([(s * (h - .016), R - .006), (s * (h - .001), rr + .075), (s * .106, rr + .006)] if hi else [(s * (h - .012), R - .004), (s * .106, rr + .004)], [(s * .6, .8), (s, .15), (s, -.15)] if hi else [(s, .4), (s, 0)], [.17, .235, .33] if hi else [.17, .33], 'TyreTex')
    P, T = lathe([(.106, rr + .006), (.112, rr + .002), (.098, rr - .014)] if hi else [(.106, rr + .006), (.100, rr - .012)], n); put('RimFace', P, T)
    P, T = lathe([(.098, rr - .014), (.02, rr - .034), (-.105, rr + .004)] if hi else [(.10, rr - .012), (-.06, rr - .02)], n); put('RimDark', P, T)
    k = 5 if hi else 2; rs = np.linspace(.040, rr - .011, k); t = (rs - rs[0]) / (rs[-1] - rs[0]); face = .076 + .026 * t**1.4 - .010 * np.sin(np.pi * t)
    for s in range(5):
        for e in (-1, 1):
            ang = 2 * np.pi * s / 5 + np.pi / 2; sp = e * (.0195 + .034 * t**1.15); w = .0168 - .0035 * np.sin(np.pi * t) + .010 * t**5; c, sn = np.cos(ang), np.sin(ang)
            sec = [(-.034, -1.12), (0, -1), (0, 1), (-.034, 1.12)] if hi else [(0, -1), (0, 1)]; X = np.stack([face + d for d, _ in sec], 1); Y = np.stack([sp + w * b for _, b in sec], 1); Rr = np.repeat(rs[:, None], len(sec), 1)
            P = np.stack([X, Rr * sn + Y * c, Rr * c - Y * sn], -1)
            for a0, mat in ((0, 'RimDark'), (1, 'RimFace'), (2, 'RimDark')) if hi else ((0, 'RimFace'),):
                q = P[:, a0:a0+2].reshape(-1, 3); T = quads(k, 2); nn = fnorm(q, T); want = np.array([1., 0, 0]) if mat == 'RimFace' else np.array([0, c, -sn]) * (-1 if a0 == 0 else 1)
                if (nn @ want).mean() < 0: T = T[:, ::-1]; nn = -nn
                if mat == 'RimFace' and hi: sd = np.tile([-.35, .35], k)[:, None] * np.array([0, c, -sn]); nn = unit(nn + sd)
                put(mat, q, T, nn)
    P, T = lathe([(.066, .066), (.0745, .058), (.0755, .032)] if hi else [(.066, .066), (.075, .0001)], 12); put('RimFace', P, T)
    if hi:
        P, T = lathe([(.0755, .032), (.081, .026), (.082, .0001)], 10); put('GlossBlack', P, T)
        for s in range(5): a1 = 2 * np.pi * (s + .5) / 5 + np.pi / 2; P, T = lathe([(.070, .0105), (.084, .008), (.084, .0001)], 6); put('Steel', P[:] + [0, .047 * np.sin(a1), .047 * np.cos(a1)], T)
        P, T = lathe([(.026, .094), (.026, .168), (.004, .168)], 26); put('Disc', *split(P, T, 40))
    P, T = lathe([(-.03 if hi else .0, .0001), (-.03 if hi else .0, .235)], 20 if hi else 12); g = fnorm(P, T); put('Black' if hi else 'RimDark', P, T if g[:, 0].mean() > 0 else T[:, ::-1])
    return out
def caliper():
    a = np.linspace(-.42, .42, 12); pth = np.stack([np.full(12, .018), .150 * np.sin(a), -.150 * np.cos(a)], 1); return tube(pth, .036, .030, up=np.stack([np.zeros(12), np.sin(a), -np.cos(a)], 1), n=12, sq=5)
