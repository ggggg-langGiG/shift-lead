"""The light mesh of the off-roader (left half where the car is symmetric), part by part: [tag, P, T, N, texture weight, mirrored?, glass?]"""
import numpy as np
from pieces import *
from simplify import simplify
import re
def windows():
    """the window outlines straight from offroad.py so both versions share them"""
    X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
    env = dict(globals()); src = open('offroad.py').read(); a = src.index("def poly(pts"); b = src.index("DF = poly("); env.update(X=X, Y=Y, Z=Z, LN=1.84); exec(src[a:b], env)
    i = src.index("WS = poly("); exec(src[i:src.index("\n", i)], env); i = src.index("RW = poly("); exec(src[i:src.index("\n", i)], env); return [env[k] for k in ('W1', 'W2', 'W3', 'WS', 'RW')]
L = []
def add(tag, P, T, N=None, w=1., mir=True, glass=False, ang=45):
    P, T = np.asarray(P, float), np.asarray(T, int)
    if N is None: P, T, N = split(P, T, ang)
    L.append([tag, P, T, N, w, mir, glass])
def box(tag, c, s, R=None, w=1., mir=True):
    v = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * s; v = v if R is None else v @ np.asarray(R).T
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; add(tag, v + c, *[np.array([t for a, b, d, e in q for t in ((a, b, d), (a, d, e))])], None, w, mir)
def rod(tag, path, w, h=None, up=None, n=4, mir=True, wt=.42, closed=False, caps=False): P, T = tube(path, w, h, up, n, closed=closed, caps=caps); add(tag, P, T, fnorm(P, T), wt, mir)
def build(skintol=.0022):
    S.DETAIL = 0; f = S.body; P, T = mesh(f, *S.BOX, .028); lock = np.zeros(len(P), bool); hole = lambda P: np.where(np.abs(P[:, 0]) > .42, S.RA + .012 - S.rho(P[:, 2], P[:, 1]), -1.); W = windows()
    P, T, lock = cut(f, P, T, hole, 'neg', lock=lock); P, T, lock = compact(P, T, lock)
    for g in W: P, T, lock = cut(f, P, T, g, lock=lock)
    P, T = simplify(f, P, T, skintol, lines=[lambda P, g=g: g(P) / 25 for g in W]); c = P[T].mean(1); inw = np.min([g(c) for g in W], 0) < 0
    flo = (c[:, 1] < .47) & (normals(f, c)[:, 1] < -.8)
    for sel, gl, tg, wt in ((~inw & ~flo, False, 'skin', 1.), (flo, False, 'floor', .22), (inw, True, 'skin', 1.)): p, t = compact(P, T[sel]); add(tg, p, t, normals(f, p), wt, True, gl)
    P, T = mesh(f, *S.BOX, .05)
    P, T, l2 = cut(f, P, T, lambda P: .98 - P[:, 1], 'neg'); 
    for g in W: P, T, l2 = cut(f, P, T, lambda P, g=g: -g(P) - .012, 'neg', lock=l2)
    P, T = compact(P, T); P, T = simplify(f, P, T, .02); N = normals(f, P); add('lining', P - N * .05, T[:, ::-1], -N, .25)
    sec = [(.092, -.004, 0), (.070, .010, 0), (.050, .940, 1), (.036, .953, 1), (.002, .951, 1), (.0, .76, 1)]
    for zc in (S.ZF, S.ZR):
        G, _, _ = flare_grid(zc, 15, sec); P = np.stack(G, 1).reshape(-1, 3); T = quads(15, 6); N = fnorm(P, T); T = T if N[np.arange(15) * 6 + 3][:, 0].mean() > 0 else T[:, ::-1]; add('flare', P, T, None, 1., True, ang=50)
        g = np.linspace(.26 if zc > 0 else -.12, np.pi + (.12 if zc > 0 else -.20), 12); r = (np.abs(np.cos(g))**2.6 + np.abs(np.sin(g))**2.6)**(-1 / 2.6) * (S.RA + .008); ring = lambda x: np.stack([np.full(12, x), .39 + r * np.sin(g), zc + r * np.cos(g)], 1)
        V = np.concatenate([ring(.54), ring(.80)]); TT = quads(2, 12); nn = fnorm(V, TT); TT = TT if (([0, .39, zc] - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; V2 = np.concatenate([[[.54, .39, zc]], ring(.54)]); T2 = np.array([(0, i, i + 1) for i in range(1, 12)]); T2 = T2 if fnorm(V2, T2)[:, 0].mean() > 0 else T2[:, ::-1]
        add('lining', np.concatenate([V, V2]), np.concatenate([TT, T2 + len(V)]), None, .3)
    for g, lo, hi in ((cutbar(2.010, .495, .705, .915, 1, []), (0, .47, 1.68), (.95, .73, 2.04)), (cutbar(2.000, .470, .655, .915, -1, [], .42), (0, .45, -2.03), (.95, .68, -1.68))): P, T = simplify(g, *mesh(g, lo, hi, .025), .0075); add('bumper', P, T, normals(g, P), 1.1)
    P, T = implicit(mir, (.88, 1.14, .65), (1.12, 1.42, .78), .02); P, T = simplify(mir, P, T, .006); add('mirror', P, T, normals(mir, P), 1.)
    for y in (1.205, 1.335): rod('mirror', [(.80, y, .665), (.94, y + .006, .705)], .015, .013, n=4, wt=.5)
    Yr, X0, Z0, Z1 = 1.925, .625, .375, -1.690
    def rect(x, z0, z1, y, r): Q = roundpoly([(x, z0), (x, z1), (-x, z1), (-x, z0)], r, 2); return np.stack([Q[:, 0], np.full(len(Q), y), Q[:, 1]], 1)
    rod('rack', rect(X0, Z0, Z1, Yr, .10), .016, closed=True, mir=False); rod('rack', rect(X0 - .004, Z0 - .004, Z1 + .004, Yr - .068, .10), .015, closed=True, mir=False)
    for z in np.linspace(Z0 - .12, Z1 + .12, 9): rod('rack', [(-X0 + .01, Yr - .066, z), (X0 - .01, Yr - .066, z)], .034, .009, mir=False)
    for z in np.linspace(Z0 - .10, Z1 + .10, 7): rod('rack', [(X0 - .002, Yr - .068, z), (X0, Yr, z)], .010, up=(0, 0, 1), n=3)
    for x in (-.36, 0, .36):
        for z in (Z0, Z1): rod('rack', [(x, Yr - .068, z), (x, Yr, z)], .010, up=(0, 0, 1), n=3, mir=False)
    for z in (.20, -.42, -1.04, -1.56): a = np.array([.765, 1.735, z]); rod('rack', [a + [.012, -.004, 0], a + [.018, .040, 0], (X0 - .004, Yr - .068, z)], .026, .009, up=(1, 0, 0))
    box('bar', [0, Yr - .028, Z0 + .034], (.90, .060, .050), w=1.3, mir=False)
    for cx, cz in ((-.300, -.62), (.020, -.66)): box('board', [cx, Yr - .040, cz], (.294, .034, 1.12), w=.55, mir=False)
    rod('step', [(.76, .43, .655), (.885, .404, .625), (.900, .400, .57), (.900, .400, -.57), (.885, .404, -.625), (.76, .43, -.655)], .038, .026, up=(0, 1, 0), wt=.8)
    sp = np.array([(.835, 1.045, 1.09), (.868, 1.105, .935), (.862, 1.180, .865), (.842, 1.36, .775), (.806, 1.70, .612), (.804, 1.850, .585)]) * [-1, 1, 1]; rod('snorkel', sp, np.array([.050, .036, .035, .034, .033, .033]), np.array([.026, .028, .029, .030, .031, .031]), up=(1, 0, 0), n=6, mir=False); box('snorkel', [-.804, 1.880, .600], (.082, .110, .085), mir=False)
    for x0, x1 in ((.60, .06), (-.04, -.58)):
        z = lambda x, y: .905 - .42 * (y - 1.15) - .060 * x * x + .012
        rod('wiper', [(x0, 1.222, z(x0, 1.222)), ((x0 + x1) / 2, 1.236, z((x0 + x1) / 2, 1.236)), (x1, 1.243, z(x1, 1.243))], .009, .007, up=(0, .4, 1), n=3, mir=False, wt=.4)
    rod('carrier', [(0, 1.045, -1.80), (0, 1.045, -1.92)], .085, n=6, wt=.3, mir=False)
    box('tailhw', [.575, .975, -1.835], (.075, .150, .040), mir=False)
    for y in (.80, 1.16): box('tailhw', [-.640, y, -1.830], (.170, .060, .040), mir=False)
    a = np.linspace(-.5 * np.pi, .5 * np.pi, 5); rod('hook', np.stack([np.full(5, .222), .560 + .036 * np.sin(a), 2.000 + .054 * np.cos(a)], 1), .011, up=(1, 0, 0), n=4, wt=.8)
    for y, z, s in ((.602, 2.020, 1), (.564, -2.012, -1)): box('plate', [0, y, z], (.332, .168, .016), w=2.6 if 1 else 1, mir=False)
    box('under', [.40, .400, 0], (.075, .12, 3.5), w=.3); V = np.array([[x, y, z] for y, z in ((.495, 1.96), (.375, 1.80), (.350, 1.45)) for x in (-.36, .36)]); T = quads(3, 2); T = T if fnorm(V, T)[:, 1].mean() < 0 else T[:, ::-1]; add('under', V, T, None, .5, False)
    for zc in (S.ZF, S.ZR): rod('under', [(-.62, .39, zc), (.62, .39, zc)], .042, n=5, mir=False, wt=.3)
    rod('under', [(-.62, .395, -1.70), (-.62, .385, -1.97)], .028, n=6, mir=False, wt=.4, caps=True); box('under', [0, .455, -1.94], (.075, .075, .19), w=.4, mir=False)
    for zc in (S.ZF - .560, S.ZR - .575): box('flap', [.735, .395, zc], (.250, .300, .010), rot('x', .06), w=.6)
    def seat(cx, cz, w, y0): box('cabin', [cx, y0, cz + .06], (w, .17, .52), rot('x', -.10), .4, False); box('cabin', [cx, y0 + .34, cz - .215], (w * .94, .64, .14), rot('x', -.17), .4, False)
    seat(.38, .02, .50, .78); seat(-.38, .02, .50, .78); seat(0, -.80, 1.22, .80)
    for c in ((.38, 1.525, -.275), (-.38, 1.525, -.275), (.40, 1.545, -1.095), (-.40, 1.545, -1.095)): box('cabin', c, (.27, .18, .10), None, .4, False)
    box('cabin', [0, 1.04, .69], (1.48, .24, .28), None, .3, False); a = np.linspace(0, 2 * np.pi, 10, endpoint=False); R = rot('x', -.42); rod('cabin', np.stack([.185 * np.cos(a), .185 * np.sin(a), 0 * a], 1) @ R.T + [.38, 1.12, .43], .016, up=R @ [0, 0, 1.], n=3, closed=True, mir=False, wt=.3)
    return L
def wheel(n=21):
    """light wheel, axle x, outside +x, centre 0: outer disc, one third of the tread (used three times), inner disc; each with its own texture coordinates in metres"""
    out = []; o = np.array([(.093, .0), (.092, .036), (.062, .070), (.050, .150), (.080, .200), (.112, .226), (.128, .262), (.131, .325), (.125, .358), (.108, .388)])
    P, T = lathe(o[::-1], n); T = T if fnorm(P, T)[:, 0].mean() > 0 else T[:, ::-1]; q = np.arange(len(P)) // n < 9; a = np.unique(T[np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) > 1e-9], axis=0); T = a; N = fnorm(P, T); c = np.arange(len(P)) // n == 9; N[c] = [1, 0, 0]
    out.append(('disc', P, T, N, P[:, [2, 1]] * [-1, 1]))
    i_ = np.array([(-.100, .0), (-.100, .215), (-.131, .30), (-.125, .358), (-.108, .388)]); P, T = lathe(i_, n); T = T if fnorm(P, T)[:, 0].mean() < 0 else T[:, ::-1]; T = T[np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) > 1e-9]; N = fnorm(P, T); N[:n] = [-1, 0, 0]; out.append(('inner', P, T, N, P[:, [2, 1]]))
    m = n // 3; a = np.linspace(0, 2 * np.pi / 3, m + 1); V = np.concatenate([np.stack([np.full(m + 1, x), .389 * np.sin(a), .389 * np.cos(a)], 1) for x in (.108, -.108)]); T = quads(2, m + 1); N = V * [0, 1, 1] / .389; T = T if (fnorm(V, T) * N).sum(1).mean() > 0 else T[:, ::-1]; N = unit(N + np.sign(V[:, :1]) * [.35, 0, 0]); out.append(('tread', V, T, N, np.stack([np.tile(a * .389, 2), V[:, 0]], 1)))
    return out
if __name__ == '__main__':
    d = {}
    for t, P, T, N, w, m, g in build(): k = t + ('_glass' if g else ''); d[k] = d.get(k, 0) + len(T) * (2 if m else 1)
    w = sum(len(x[2]) * (3 if x[0] == 'tread' else 1) for x in wheel()); print(d, 'body', sum(d.values()), 'wheel', w, 'total', sum(d.values()) + 5 * w)
    np.save('../w/low.npy', np.array(L, dtype=object), allow_pickle=True)
