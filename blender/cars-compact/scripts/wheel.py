"""narrow tyre, black steel rim, silver plastic hubcap. axle along x, outside to +x. python wheel.py -> wheel.npy"""
from kit import *
def wheel(R=.268, wd=.162, rr=.168, n=144):
    out = []; put = lambda m, *a: out.append((m, *(a if len(a) == 3 else (*a, fnorm(*a))))); h = wd / 2
    side = [(.052, rr - .010), (.062, rr - .003), (.068, rr + .004), (.069, rr + .008), (h - .0075, rr + .016), (h - .0055, rr + .0165), (h - .005, rr + .019), (h - .006, rr + .0195), (h - .003, rr + .030), (h, rr + .048), (h - .0006, rr + .056), (h + .0010, rr + .0565), (h + .0008, rr + .0595), (h - .001, rr + .060), (h - .004, rr + .070), (h - .003, rr + .072), (h - .008, R - .012), (h - .013, R - .006), (h - .020, R - .0025)]
    half = [(h - .026, R - .001), (.0405, R - .0003), (.040, R - .007), (.0330, R - .007), (.0325, R), (.0115, R), (.011, R - .007), (.004, R - .007)]; prof = side + half; prof += [(-a, b) for a, b in prof[::-1]]
    nn = 72 * 4; P, T = lathe(prof, nn); G = P.reshape(len(prof), nn, 3); k = np.arange(nn); rad = np.hypot(G[..., 1], G[..., 2])
    for i, (a, b) in enumerate(prof):
        aa = abs(a)
        if abs(b - (rr + .072)) < 1e-6 or abs(b - (R - .012)) < 1e-6: G[i, :, 0] -= np.sign(a) * .0025 * np.isin(k % 8, (0, 1, 2))
        if b > R - .0068:
            d = np.isin((k + (0 if aa > .036 else 2)) % 4, (0, 1)) * (.005 if aa > .0406 else .0028 if .0112 < aa < .0327 else 0); s = 1 - d / rad[i]; G[i, :, 1] *= s; G[i, :, 2] *= s
    put('Tyre', G.reshape(-1, 3), T[:, ::-1])
    P, T = lathe([(.056, rr - .008), (.067, rr + .002), (.071, rr + .003), (.0725, rr), (.070, rr - .004), (.058, rr - .012), (.020, rr - .022), (-.05, rr - .018), (-.066, rr + .002)], n); put('SteelRim', P, T)
    P, T = lathe([(.012, rr - .020), (.030, .130), (.034, .100), (.026, .060), (.026, .0001)], 72); put('SteelRim', P, T)
    P, T = lathe([(-.02, .0001), (-.02, .16)], 48); put('Black', P, T[:, ::-1]); P, T = lathe([(-.0195, .0001), (-.0195, .16)], 48); put('Black', P, T)
    # hubcap: shallow dome, eight rounded windows, a raised ring, plain middle
    dome = lambda r: .0600 + .016 * (1 - (r / .162)**2) + .0045 * np.exp(-((r - .148) / .008)**2) - .006 * np.exp(-((r - .052) / .010)**2) + .004 * step(.046, .036, r) - .030 * np.maximum(r - .158, 0) / .008
    g = lambda P: (P[:, 0] - dome(np.hypot(P[:, 1], P[:, 2]))) * .9; rs = np.concatenate([[.0006], np.linspace(.008, .166, 44)]); na = 224; a = np.linspace(0, 2 * np.pi, na, endpoint=False)
    V = np.stack([np.repeat(dome(rs)[:, None], na, 1), rs[:, None] * np.sin(a), rs[:, None] * np.cos(a)], -1).reshape(-1, 3); TT = quads(len(rs), na, False, True); TT = TT if fnorm(V, TT)[:, 0].mean() > 0 else TT[:, ::-1]
    Q = roundpoly([(.078, -.013), (.136, -.026), (.136, .026), (.078, .013)], .012, 6)
    def slot(P): r = np.hypot(P[:, 1], P[:, 2]); t = np.arctan2(P[:, 1], P[:, 2]); w = 2 * np.pi / 8; t = (t + w / 2) % w - w / 2; return sdpoly(Q, r * np.cos(t), r * np.sin(t))
    put('Hubcap', *panel(g, (V, TT, np.zeros(len(V), bool)), [lambda P: -slot(P)], gap=0, r=.0022, depth=.012))
    for i in range(8):                                                                                 # moulded false nuts between the windows
        t = 2 * np.pi * (i + .5) / 8; P, T = lathe([(-.004, .0068), (.0030, .0062), (.0042, .0045), (.0042, .0001)], 12); put('Hubcap', *split(P + [dome(.064), .064 * np.sin(t), .064 * np.cos(t)], T, 35))
    P, T = lathe([(dome(.03) - .002, .0265), (dome(.03) + .0016, .026), (dome(.02) + .0022, .0245), (dome(0) + .0024, .0001)], 40); put('HubMid', P, T)
    P, T = lathe([(0, .0032), (.020, .0032), (.021, .002), (.021, .0001)], 10); put('Black', P + [.055, .148 * np.sin(1.18), .148 * np.cos(1.18)], T)
    return out
if __name__ == '__main__': W = wheel(); np.save('wheel0.npy', np.array(W, dtype=object), allow_pickle=True); print(sum(len(w[2]) for w in W))
