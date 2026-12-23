from kit import *
import kit
def wheel(R=.318, wd=.235, rr=.242, hub=.045, n=128):
    """parts of one wheel, axle along x, outside face to +x, middle at 0: {material: [(P,T,N)...]}"""
    if kit.Q: return game_wheel(R, wd, rr)
    out = {}; put = lambda m, *a: out.setdefault(m, []).append(a if len(a) == 3 else (*a, fnorm(*a)))
    h = wd / 2
    # tyre: sidewall, shoulder, tread with four grooves and cut blocks
    k_ = (R - rr - .0) / .126; side = [(.080, rr - .012), (.094, rr - .004), (.103, rr + .004), (.106, rr + .010), (.108, rr + .012), (h - .0085, rr + .022 * k_), (h - .0062, rr + .0225 * k_), (h - .0055, rr + .026 * k_), (h - .0065, rr + .0265 * k_), (h - .004, rr + .040 * k_), (h, rr + .068 * k_), (h - .0006, rr + .078 * k_), (h + .0010, rr + .0785 * k_), (h + .0008, rr + .082 * k_), (h - .0014, rr + .0825 * k_), (h - .004, R - .022), (h - .009, R - .012), (h - .015, R - .0055), (h - .022, R - .0025)]
    half = [(h - .030, R - .0015), (.056, R - .0003), (.0555, R - .008), (.0455, R - .008), (.045, R), (.0145, R), (.014, R - .008), (.005, R - .008)]
    prof = side + half; prof = prof + [(-a, b) for a, b in prof[::-1]]
    nn = 56 * 4; P, T = lathe([(a, b) for a, b in prof], nn); G = P.reshape(len(prof), nn, 3); x = G[..., 0]; k = np.arange(nn)
    rad = np.hypot(G[..., 1], G[..., 2])
    for i, (a, b) in enumerate(prof):
        aa = abs(a)
        if abs(b - (R - .012)) < 1e-6: G[i, :, 0] -= np.sign(a) * .002 * np.isin(k % 8, (0, 1))
        if b > R - .0085:
            sh = 0 if aa > .05 else 2; d = np.isin((k + sh) % 4, (0, 1)) * (.0045 if aa > .0565 else 0)
            if (b < R - .007 and aa < .06): d = d * 0
            s = 1 - d / rad[i]; G[i, :, 1] *= s; G[i, :, 2] *= s
    put('Tyre', *split(G.reshape(-1, 3), T[:, ::-1], 35) if False else (G.reshape(-1, 3), T[:, ::-1]))
    # rim: lip, barrel
    lip = [(.094, rr - .006), (.106, rr + .006), (.110, rr + .006), (.112, rr + .002), (.110, rr - .004), (.100, rr - .012), (.092, rr - .018)]
    P, T = lathe(lip, n); put('RimFace', P, T)
    bar = [(.092, rr - .018), (.080, rr - .026), (.03, rr - .036), (-.05, rr - .030), (-.10, rr - .010), (-.105, rr + .004)]
    P, T = lathe(bar, n); put('RimDark', P, T)
    # ten slim twin spokes that open into a fork at the rim
    m = 18; rs = np.linspace(.034, rr - .012, m); t = (rs - rs[0]) / (rs[-1] - rs[0]); face = .070 + .030 * t**1.6 - .010 * np.sin(np.pi * t)
    for s in range(10):
        for e in (-1, 1):
            ang = 2 * np.pi * s / 10 + np.pi / 2; w = .0064 - .0014 * t + .005 * np.maximum(t - .88, 0) / .12; spread = e * (.0060 + .0205 * np.maximum((t - .42) / .58, 0)**1.35); dep = .030 - .010 * t; sec = []
            for i in range(m):
                q = .0022; W = w[i]; sec.append([(face[i] - dep[i], -W * 1.25), (face[i] - q * 1.6, -W), (face[i] - q * .4, -W + q * .5), (face[i], -W + q * 1.3), (face[i], W - q * 1.3), (face[i] - q * .4, W - q * .5), (face[i] - q * 1.6, W), (face[i] - dep[i], W * 1.25)])
            sec = np.array(sec); X = sec[..., 0]; Y = sec[..., 1] + spread[:, None]; Rr = np.repeat(rs[:, None], 8, 1); c, sn = np.cos(ang), np.sin(ang); P = np.stack([X, Rr * sn + Y * c, Rr * c - Y * sn], -1)
            T = quads(m, 8, False, True); P = P.reshape(-1, 3); T = T if fnorm(P, T).reshape(m, 8, 3)[:, 3:5, 0].mean() > 0 else T[:, ::-1]; put('RimFace', *split(P, T, 50))
    P, T = lathe([(.030, .052), (.060, .050), (.069, .046), (.0715, .040), (.0700, .027), (.0640, .0255), (.0640, .0001)], 60); put('RimFace', P, T)
    P, T = lathe([(.064, .0245), (.0715, .0240), (.0735, .0215), (.0745, .0001)], 40); put('SatinDark', P, T)
    for s in range(5):
        a = 2 * np.pi * (s + .5) / 5 + np.pi / 2; P, T = lathe([(.060, .0052), (.0735, .0048), (.0745, .003), (.0745, .0001)], 6); put('Steel', *split(P + [0, .0345 * np.sin(a), .0345 * np.cos(a)], T, 30))
    P, T = lathe([(.020, .066), (.020, .084), (.016, .086), (.016, .170), (.014, .1715), (-.006, .1715), (-.008, .170), (-.008, .07)], 72); put('Disc', *split(P, T, 40))
    for i in range(60):
        a = 2 * np.pi * i / 60; r = (.102, .124, .146, .160)[i % 4]; P, T = lathe([(.0162, .0028), (.0162, .0001)], 8); put('Black', P + [0, r * np.sin(a), r * np.cos(a)], T)
    P, T = lathe([(-.04, .0001), (-.04, .225)], 48); put('Black', P, T)
    return out
def game_wheel(R, wd, rr):
    """light wheel: smooth tyre with tread and side wall from the shared texture (u round, v across), modelled rim"""
    hi = kit.Q == 1; out = {}; put = lambda m, *a: out.setdefault(m, []).append(a if len(a) >= 3 else (*a, fnorm(*a))); h = wd / 2; n = 22 if hi else 14 if kit.Q == 2 else 10
    a = np.linspace(0, 2 * np.pi, n + 1); ca, sa = np.cos(a), np.sin(a)
    def turn(prof, nrm, v, mat):
        p = np.array(prof, float); m = len(p); P = np.stack([np.repeat(p[:, :1], n + 1, 1), p[:, 1:] * sa, p[:, 1:] * ca], -1).reshape(-1, 3); q = unit(np.array(nrm, float)); N = np.stack([np.repeat(q[:, :1], n + 1, 1), q[:, 1:] * sa, q[:, 1:] * ca], -1).reshape(-1, 3)
        T = quads(m, n + 1); g = fnorm(P, T); T = T if (g * N).sum() > 0 else T[:, ::-1]; uv = np.stack([np.tile(np.linspace(0, 1, n + 1), m), np.repeat(v, n + 1)], 1) if v is not None else None
        put(mat, P, T, N, uv) if uv is not None else put(mat, P, T, N)
    # texture rows: tread .02-.15, side wall .17-.33
    turn([(h - .016, R - .006), (.0, R), (-h + .016, R - .006)] if hi else [(h - .016, R - .004), (-h + .016, R - .004)], [(.25, 1), (0, 1), (-.25, 1)] if hi else [(.2, 1), (-.2, 1)], [.02, .085, .15] if hi else [.02, .15], 'TyreTex')
    for s in (1,): turn([(s * (h - .016), R - .006), (s * (h - .001), rr + .045), (s * .106, rr + .006)] if hi else [(s * (h - .012), R - .004), (s * .106, rr + .004)], [(s * .6, .8), (s, .15), (s, -.15)] if hi else [(s, .4), (s, 0)], [.17, .235, .33] if hi else [.17, .33], 'TyreTex')
    P, T = lathe([(.106, rr + .006), (.112, rr + .002), (.098, rr - .014)] if hi else [(.106, rr + .006), (.100, rr - .012)], n); put('RimFace', P, T)
    P, T = lathe([(.098, rr - .014), (.02, rr - .034), (-.105, rr + .004)] if hi else [(.10, rr - .012), (-.06, rr - .02)], n); put('RimDark', P, T)
    if hi: k = np.array([0, .55, 1.]); rs = .034 + (rr - .011 - .034) * k; face = .070 + .030 * k**1.6 - .010 * np.sin(np.pi * k)
    for s in range(10 if kit.Q < 3 else 0):
        ang = 2 * np.pi * s / 10 + np.pi / 2; c, sn = np.cos(ang), np.sin(ang); pt = lambda x, r, y: [x, r * sn + y * c, r * c - y * sn]
        if not hi:
            q = np.array([pt(.068, .04, -.010), pt(.068, .04, .010), pt(.096, rr - .011, .022), pt(.096, rr - .011, -.022)]); T = np.array([[0, 1, 2], [0, 2, 3]]); nn = fnorm(q, T); put('RimFace', q, T if nn[0, 0] > 0 else T[:, ::-1], np.abs(nn) * [1, 0, 0] + [0, 0, 1e-6]); continue
        for e in (-1, 1):
            sp = e * (.0060 + .0205 * np.maximum((k - .42) / .58, 0)**1.35); hw = .0064 - .0012 * k; X = np.stack([face - .024, face, face, face - .024], 1); Y = np.stack([sp - hw * 1.2, sp - hw, sp + hw, sp + hw * 1.2], 1); P = np.array([[pt(X[i, j], rs[i], Y[i, j]) for j in range(4)] for i in range(3)])
            for a0 in range(3):
                mid = a0 == 1; q = (P[1:] if (a0 - 1) == -e and 0 else P)[:, a0:a0 + 2].reshape(-1, 3); T = quads(len(q) // 2, 2); nn = fnorm(q, T); want = np.array([1., 0, 0]) if mid else np.array([0, c, -sn]) * (-1 if a0 == 0 else 1)
                if (nn @ want).mean() < 0: T = T[:, ::-1]; nn = -nn
                if mid: nn = unit(nn + np.tile([-.35, .35], len(q) // 2)[:, None] * np.array([0, c, -sn]))
                elif (a0 == 0) == (e == 1): continue                      # the hidden inside faces near the hub
                put('RimFace', q, T, nn)
    P, T = lathe([(.050, .052), (.068, .046), (.070, .027)] if hi else [(.058, .050), (.070, .0001)], 12); put('RimFace', P, T)
    if hi:
        P, T = lathe([(.070, .027), (.0745, .0215), (.0745, .0001)], 10); put('SatinDark', P, T)
        for s in range(0): a1 = 2 * np.pi * (s + .5) / 5 + np.pi / 2; P, T = lathe([(.070, .0105), (.084, .008), (.084, .0001)], 6); put('Steel', P[:] + [0, .047 * np.sin(a1), .047 * np.cos(a1)], T)
        P, T = lathe([(.016, .070), (.016, .1705), (-.006, .1705)], 16); put('Disc', *split(P, T, 40))
    P, T = lathe([(-.04 if hi else .0, .0001), (-.04 if hi else .0, .225)], 20 if hi else 12); g = fnorm(P, T); put('Black' if hi else 'RimDark', P, T if g[:, 0].mean() > 0 else T[:, ::-1])
    return out
def caliper():
    a = np.linspace(-.46, .46, 14); pth = np.stack([np.full(14, .006), .152 * np.sin(a), -.152 * np.cos(a)], 1); return tube(pth, .034, .027, up=np.stack([np.zeros(14), np.sin(a), -np.cos(a)], 1), n=16, sq=5)
