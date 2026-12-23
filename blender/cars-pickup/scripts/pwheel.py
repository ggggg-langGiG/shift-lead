"""17-inch work rim, six wide spokes, and an all-terrain tyre with real blocks. Axle along x, outside to +x, middle at 0."""
from kit import *
def wheel(R=.376, wd=.250, rr=.222, n=144):
    out = {}; put = lambda m, *a: out.setdefault(m, []).append(a if len(a) == 3 else (*a, fnorm(*a))); h = wd / 2
    np_, sub = 44, 8; nn = np_ * sub; k = np.arange(nn) % sub; pit = 2 * np.pi / np_
    # rows across the tread: x, depth pattern (row name), shear of the cross cuts in pitches
    D = .0095; rows = []
    def row(x, r, kind, sh): rows.append((x, r, kind, sh))
    side = [(.088, rr - .012), (.100, rr - .004), (.109, rr + .004), (.113, rr + .010), (h - .010, rr + .018), (h - .0062, rr + .022), (h - .004, rr + .030), (h - .0015, rr + .048), (h - .0005, rr + .052), (h + .0012, rr + .053), (h + .0012, rr + .058), (h - .0003, rr + .059), (h, rr + .075), (h - .001, rr + .088)]
    for x, r in side: row(x, r, 's', 0)
    row(h - .002, rr + .094, 's', 0)
    row(h - .0025, rr + .095, 'lug', 0); row(h - .004, R - .032, 'lug', 0); row(h - .006, R - .031, 'sh2', 0); row(h - .012, R - .010, 'sh2', 0); row(h - .019, R - .0035, 'sh', 0); row(h - .028, R - .001, 'sh', .05)
    row(.0705, R, 'sh', .22); row(.0700, R - D, 'g', .22); row(.0605, R - D, 'g', .30); row(.0600, R, 'mid', .30); row(.0430, R, 'mid', .62); row(.0425, R - .004, 'mid', .62); row(.0400, R - .004, 'mid', .66); row(.0395, R, 'mid', .66)
    row(.0275, R, 'mid', .45); row(.0270, R - D, 'g', .45); row(.0185, R - D, 'g', .40); row(.0180, R, 'cen', .40); row(.0040, R, 'cen', .05); row(.0, R, 'cen', -.05)
    allr = rows + [(-x, r, kd, -sh + .5 if kd != 's' else 0) for x, r, kd, sh in rows[::-1][1:]]
    cut = {'s': np.zeros(sub), 'g': np.zeros(sub), 'cen': np.isin(k, (0, 1, 2)) * D, 'mid': np.isin(k, (0, 1, 2, 3)) * D * .95 + np.isin(k, (8,)) * .003, 'sh': np.isin(k, (0, 1, 2, 3)) * D * 1.05, 'sh2': np.isin(k, (0, 1, 2, 3)) * .008, 'lug': np.zeros(sub)}
    kb = np.arange(nn) % (2 * sub); G = []
    base = np.arange(nn) * 2 * np.pi / nn
    # steep walls: pull the samples next to a cut edge together
    fr = np.array([0, .06, .22, .28, .44, .60, .67, .74]) * pit; ang0 = np.repeat(np.arange(np_), sub) * pit + np.tile(fr, np_)
    for x, r, kd, sh in allr:
        a = ang0 + sh * pit; d = np.zeros(nn); dx = 0
        if kd in ('cen', 'mid', 'sh', 'sh2'): d = np.isin(k, (1, 2)) * D * (1.05 if kd != 'mid' else .95) + (np.isin(k, (5, 6)) * .003 if kd in ('mid', 'sh') else 0)
        if kd in ('lug', 'sh2'): dx = -np.sign(x) * np.isin(k, (1, 2)) * .006; d = d * .6 if kd == 'sh2' else d
        if kd in ('lug',): dx = dx + np.sign(x) * np.where(np.isin(kb, range(3, 8)), .0035, .0015)
        rad = r - d; G.append(np.stack([np.full(nn, x) + dx, rad * np.sin(a), rad * np.cos(a)], 1))
    ns_ = sum(r[2] == 's' for r in rows)             # the plain side walls need far fewer steps round than the blocks
    P = np.concatenate(G[ns_ - 1:len(G) - ns_ + 1]); T = quads(len(G) - 2 * ns_ + 2, nn, False, True)[:, ::-1]; put('Tyre', P, T)
    for part in (allr[:ns_], allr[-ns_:]): P, T = lathe([(x, r) for x, r, *_ in part], 88); put('Tyre', P, T[:, ::-1])
    lip = [(.100, rr - .008), (.111, rr + .006), (.116, rr + .006), (.118, rr + .001), (.116, rr - .005), (.104, rr - .013), (.092, rr - .019)]
    P, T = lathe(lip, n); put('RimFace', P, T)
    bar = [(.092, rr - .019), (.078, rr - .027), (.03, rr - .036), (-.05, rr - .030), (-.10, rr - .010), (-.112, rr + .004)]
    P, T = lathe(bar, n); put('RimDark', P, T)
    ns = 6; rs = np.concatenate([np.linspace(.058, rr - .030, 11), [rr - .020, rr - .013]]); t = (rs - rs[0]) / (rs[-1] - rs[0]); m = len(rs)
    face = .080 + .022 * t**1.3 - .006 * np.sin(np.pi * t)
    for s in range(ns):
        ang = 2 * np.pi * s / ns + np.pi / 2; w = .0265 - .0035 * np.sin(np.pi * t) + .012 * t**4; dep = .042 - .012 * t; sec = []
        for i, r in enumerate(rs):
            W, b = w[i], .003; q = np.clip(min(t[i], .92 - t[i]) / .10, 0, 1); pk = .009 * q * q * (3 - 2 * q); wi = W * .50    # a long pocket down the middle of each spoke
            sec.append([(face[i] - dep[i], -W * 1.12), (face[i] - b * 1.3, -W), (face[i], -W + b), (face[i], -wi - .002), (face[i] - pk, -wi + .002), (face[i] - pk, 0), (face[i] - pk, wi - .002), (face[i], wi + .002), (face[i], W - b), (face[i] - b * 1.3, W), (face[i] - dep[i], W * 1.12)])
        sec = np.array(sec); X, Y = sec[..., 0], sec[..., 1]; Rr = np.repeat(rs[:, None], 11, 1); c, sn = np.cos(ang), np.sin(ang); P = np.stack([X, Rr * sn + Y * c, Rr * c - Y * sn], -1)
        for a, b, mt in ((1, 5, 'RimFace'), (4, 7, 'RimDark'), (6, 10, 'RimFace'), (0, 2, 'RimDark'), (9, 11, 'RimDark')):
            q = P[:, a:b].reshape(-1, 3); t2 = quads(m, b - a); nrm = fnorm(q, t2)
            if b - a > 2 and nrm[:, 0].mean() < 0: t2 = t2[:, ::-1]
            if b - a == 2 and (nrm @ (np.array([0, c, -sn]) * (-1 if a == 0 else 1))).mean() < 0: t2 = t2[:, ::-1]
            put(mt, *split(q, t2, 45))
    P, T = lathe([(.030, .078), (.070, .076), (.079, .070), (.0805, .040), (.074, .037), (.074, .0001)], 72); put('RimFace', *split(P, T, 40))
    P, T = lathe([(.074, .036), (.094, .034), (.098, .030), (.099, .012), (.0985, .0001)], 48); put('GlossBlack', *split(P, T, 40))
    for s in range(6):
        a = 2 * np.pi * (s + .5) / 6 + np.pi / 2; o = [0, .055 * np.sin(a), .055 * np.cos(a)]; P, T = lathe([(.070, .0102), (.090, .0095), (.0935, .006), (.0935, .0001)], 6); put('Steel', *split(P + o, T, 30)); P, T = lathe([(.0812, .0135), (.0808, .0001)], 16); put('RimDark', P + o, T)
    P, T = lathe([(.030, .066), (.030, .092), (.026, .094), (.026, .158), (.024, .1595), (.004, .1595), (.002, .158), (.002, .07)], 72); put('Disc', *split(P, T, 40))
    P, T = lathe([(-.03, .0001), (-.03, .205)], 48); put('Black', P, T); P, T = lathe([(-.112, .20), (-.05, .19), (-.03, .0001)], 48); put('Black', P, T[:, ::-1])
    return out
def caliper():
    a = np.linspace(-.45, .45, 12); pth = np.stack([np.full(12, .018), .138 * np.sin(a), -.138 * np.cos(a)], 1); return tube(pth, .036, .028, up=np.stack([np.zeros(12), np.sin(a), -np.cos(a)], 1), n=12, sq=5)
