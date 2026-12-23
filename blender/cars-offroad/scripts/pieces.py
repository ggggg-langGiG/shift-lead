"""Forms used by both the detailed car and the game version."""
from kit import *
import offroad_shape as S
def resample(Q, n): L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); s = np.linspace(0, L[-1], n); return np.stack([np.interp(s, L, Q[:, i]) for i in range(Q.shape[1])], 1)
SEC_ = [(.092, -.03, 0), (.092, .004, 0), (.088, .009, 0), (.070, .010, 0), (.063, .018, 0), (.052, .938, 1), (.046, .949, 1), (.036, .953, 1), (.006, .953, 1), (.000, .950, 1), (-.004, .942, 1), (-.002, .80, 1), (.0, .60, 1)]
def flare_grid(zc, n=72, sec=None):
    sec = sec or SEC_
    s = 1 if zc > 0 else -1; g = np.linspace(0, np.pi, 61); r = (np.abs(np.cos(g))**2.6 + np.abs(np.sin(g))**2.6)**(-1 / 2.6); arcp = np.stack([np.cos(g) * r, np.sin(g) * r], 1) * S.RA
    lo = (.655, .47); A = np.stack([np.full(8, S.RA), np.linspace(lo[0 if s > 0 else 1] - .39, 0, 9)[:-1]], 1); B_ = np.stack([np.full(8, -S.RA), np.linspace(0, lo[1 if s > 0 else 0] - .39, 9)[1:]], 1)
    if lo[0 if s > 0 else 1] > .39: arcp = arcp[(arcp[:, 1] > lo[0 if s > 0 else 1] - .39) | (arcp[:, 0] < 0)]; A = A[:0]
    if lo[1 if s > 0 else 0] > .39: arcp = arcp[(arcp[:, 1] > lo[1 if s > 0 else 0] - .39) | (arcp[:, 0] > 0)]; B_ = B_[:0]
    p = resample(np.concatenate([A, arcp, B_]), n); p = np.stack([p[:, 0], p[:, 1]], 1); tn = unit(np.gradient(p, axis=0)); nn = np.stack([tn[:, 1], -tn[:, 0]], 1); nn = np.where(((nn * (p + [0, .2])).sum(1) < 0)[:, None], -nn, nn)
    G = []
    for o, xo, ab in sec:
        q = p + nn * o; z, y = zc + q[:, 0], .39 + q[:, 1]; bs = S.side(z, y); lean = .012 * step(.75, .95, y) + .030 * step(1.62, 1.80, np.abs(z)); bx = np.where(np.abs(z) > 1.70, np.minimum(bs, bs - .10 * ((np.abs(z) - 1.70) / .12).clip(0, 1)**2), bs); G.append(np.stack([np.full(len(q), xo) - lean if ab else bx + xo, y, z], 1))
    return G, p, nn
def plane(n, d): n = unit(np.array(n, float)); return lambda P: np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) @ n - d
def cutbar(zf, y0, y1, xe, s, holes, taper=.5, k=.016):
    q = lambda P: np.stack([np.abs(P[:, 0]), P[:, 1], s * P[:, 2]], 1)
    def g(P):
        p = q(P); x, y, z = p.T; a = z - zf + .02 * x * x; b = .5 * (x - .56) + .87 * (z - zf) * 1.; b = (x - .56) * np.sin(taper) + (z - zf + .008) * np.cos(taper); c = smax(y - y1, y0 - y, k); d = .75 * (y0 + .052 - y) + .66 * (z - zf); u = .62 * (y - y1 + .035) + .78 * (z - zf)
        r = smax(smax(a, b, k), smax(d, u, k), k); r = smax(r, c, k); r = smax(r, x - xe, k); r = smax(r, 1.70 - z, k)
        for h in holes: r = smax(r, -h(p), .008)
        return r
    return g
FOGH = lambda p: np.maximum(np.hypot(p[:, 0] - .665, p[:, 1] - .600) - .050, 1.86 - p[:, 2]); SLOT = lambda p: np.maximum(np.maximum(np.abs(p[:, 0] - .405) - .100, np.abs(p[:, 1] - .600) - .028), 1.955 - p[:, 2])
def mir(P):
    u = np.stack([(P[:, 0] - 1.000) / .098, (P[:, 1] - 1.285) / .118, np.where(P[:, 2] > .690, (P[:, 2] - .690) / .070, (.690 - P[:, 2]) / .022)], 1); return .06 * ((np.abs(u)**np.array([5., 5., 2.6])).sum(1)**(1 / 4.) - 1)
