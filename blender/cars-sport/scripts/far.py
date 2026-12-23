"""the car from further away: one light skin with a small picture on it. Writes atlas.npz, parts2/3.npy, wheel2/3.npy.
The picture is read straight off the formula and the shut lines (no baking): side, top, half front, half rear at 200 px a metre."""
import sys, time; sys.path.insert(0, '.')
from kit import *; from sport_lines import *; import kit, mats
f = S.body; W, HH = 1024, 1024; PX = 200; t0 = time.time()
CH = dict(side=(4, 516, 804, 222), top=(4, 744, 804, 186), front=(816, 516, 186, 222), rear=(816, 744, 186, 222))        # x, y, w, h in the picture (y up)
Z0, Y0 = -2.01, .08
def uvof(ch, P):
    x0, y0, w, h = CH[ch]; a, b = {'side': (P[:, 2] - Z0, P[:, 1] - Y0), 'top': (P[:, 2] - Z0, np.abs(P[:, 0])), 'front': (np.abs(P[:, 0]), P[:, 1] - Y0), 'rear': (np.abs(P[:, 0]), P[:, 1] - Y0)}[ch]
    return np.stack([(x0 + np.clip(a * PX, 1, w - 1)) / W, (y0 + np.clip(b * PX, 1, h - 1)) / HH], 1)
enc = lambda c: np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6)**(1 / 2.4) - .055)
def look(P):
    n = len(P); C = np.tile(np.array(mats.PAINT), (n, 1)); R = np.full(n, .22); M = np.zeros(n); E = np.zeros((n, 3)); x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    def s(k, c, r, m=0, e=None):
        C[k] = c; R[k] = r; M[k] = m
        if e is not None: E[k] = e
    seam = np.min([np.abs(g(P)) for g in (DOOR, HOOD, LID, NOSE, BUMP, LF, LR)], 0) < .0032; s(seam, (.012, .010, .006), .7)
    s(np.abs(HANDLE(P)) < .0025, (.05, .03, .004), .6); blk = (.007, .007, .008); s(OR(LIP, SILL, DIFF)(P) < 0, blk, .25); s(COWL(P) < 0, (.017, .017, .018), .55)
    for g, k in ((GR, np.sin((y - .232) * 2 * np.pi / .030 + np.pi / 2) > .55), (IN, np.sin((y - .250) * 2 * np.pi / .040 + np.pi / 2) > .7), (SV, np.zeros(n, bool)), (HV, np.zeros(n, bool))): i = g(P) < 0; s(i, (.005, .005, .005), .7); s(i & k, (.055, .057, .06), .4, .5)
    s(OR(DLOX, WSX, RWX)(P) < 0, blk, .15); s(OR(DLO, WS, RW)(P) < 0, (.014, .016, .017), .06); s((DLO(P) < 0) & (np.abs(ZQ(P)) < .010), blk, .15)
    i = LF(P) < 0; u = uF(P); s(i, (.05, .055, .06), .1); st = np.interp(u, [.50, .65, .80, .93, 1.06, 1.20, 1.345], [.5055, .5135, .5245, .5425, .5655, .6060, .6555]); s(i & (np.abs(y - st) < .006), (.9, .92, .95), .3, 0, (.8, .8, .8))
    for a, b in ((.655, .545), (.765, .553), (.875, .566)): s(i & (np.hypot((u - a) * .8, y - b) < .018), (.55, .57, .6), .15, .4)
    i = LR(P) < 0; s(i, (.13, .004, .005), .1); s(i & (np.abs(LR(P) + .013) < .0055), (.75, .02, .02), .3, 0, (.7, .014, .014))
    i = PLATE(P) < 0; s(i, blk, .4); i &= x < .1525; s(i & (np.abs(y - .495) < .076), (.80, .81, .82), .35); s(i & (x < .125) & (np.abs(y - .487) < .024) & (np.sin(x * 2 * np.pi / .042) > -.3), (.03, .06, .16), .5)
    d = np.hypot(x - .075, y - .252); b = z < -1.5; s(b & (d < .040), (.8, .81, .82), .15, 1); s(b & (d < .032), (.004, .004, .004), .8); s((x > .45) & (S.rho(z, y) < S.RA), (.004, .004, .004), .9); return C, R, M, E
col = np.zeros((512, W, 3)); orm = np.zeros((512, W, 3)); orm[..., 0] = 1; em = np.zeros((512, W, 3))
for ch, (x0, y0, w, h) in CH.items():
    a, b = np.meshgrid((np.arange(w) + .5) / PX, (np.arange(h) + .5) / PX); a, b = a.ravel(), b.ravel(); o = np.zeros_like(a); q, d = {'side': (np.stack([o + 1., b + Y0, a + Z0], 1), (-1, 0, 0)), 'top': (np.stack([b, o + 1.25, a + Z0], 1), (0, -1, 0)), 'front': (np.stack([a, b + Y0, o + 2.1], 1), (0, 0, -1)), 'rear': (np.stack([a, b + Y0, o - 2.1], 1), (0, 0, 1))}[ch]
    d = np.array(d, float); lim = {'side': 1., 'top': 1.0, 'front': 1.6, 'rear': 1.6}[ch]; t = np.zeros(len(q)); live = np.arange(len(q)); hit = np.zeros(len(q), bool)
    last = t.copy()
    for _ in range(150):
        v = f(q[live] + t[live][:, None] * d); k = v < 6e-4; hit[live[k]] = True; last[live[~k]] = t[live[~k]]; t[live[~k]] += v[~k] * .6; live = live[~k]; live = live[t[live] < lim]
        if not len(live): break
    lo_, hi_ = last.copy(), t.copy()
    for _ in range(16): mid = (lo_ + hi_) / 2; k = f(q + mid[:, None] * d) < 0; hi_ = np.where(k, mid, hi_); lo_ = np.where(k, lo_, mid)
    t = np.where(hit, hi_, t); p = q + t[:, None] * d; C, R, M, E = look(p); hit = hit.reshape(h, w); C = C.reshape(h, w, 3); C[~hit] = mats.PAINT; R = R.reshape(h, w); R[~hit] = .22; M = M.reshape(h, w); M[~hit] = 0; E = E.reshape(h, w, 3); E[~hit] = 0
    # let the picture run a few pixels past the outline
    s = (slice(y0 - 512, y0 - 512 + h), slice(x0, x0 + w)); col[s] = enc(C); orm[s] = np.dstack([np.ones((h, w)), R, M]); em[s] = enc(E); print(ch, round(time.time() - t0, 1))
# wheel face, 104 px, for the lower half of the picture at x 4, y 186
n = 104; g = (np.arange(n) + .5) / n * 2 - 1; X_, Y_ = np.meshgrid(g, g); r = np.hypot(X_, Y_) * S.RW; an = np.arctan2(Y_, X_); rr = .242; k = np.clip((r - .034) / (rr - .045), 0, 1); off = np.abs((an + np.pi / 10) % (2 * np.pi / 10) - np.pi / 10) * r; sp = np.abs(off - (.0060 + .0205 * np.maximum((k - .42) / .58, 0)**1.35)) < .0066
wc = np.zeros((n, n, 3)) + .018; wo = np.zeros((n, n, 3)) + (1, .8, 0); rim = r < rr + .003; wc[rim] = .012; i = rim & (r < .171); wc[i] = .10; wo[i] = (1, .4, .6); i = rim & (sp | (r > rr - .009) | (r < .068)); wc[i] = (.62, .63, .65); wo[i] = (1, .35, .55); i = r < .03; wc[i] = .1; np.savez_compressed('atlas.npz', col=col, orm=orm, em=em, wc=enc(wc), wo=wo)
wuv = lambda P: np.stack([(4 + 52 + P[:, 2] / S.RW * 51) / W, (186 + 52 + P[:, 1] / S.RW * 51) / HH], 1)
P0, T0 = mesh(f, *S.BOX, .030); P0, T0, _ = cut(f, P0, T0, HOLE, 'neg'); P0, T0 = compact(P0, T0); cen = P0[T0].mean(1); T0 = T0[~((cen[:, 1] < .20) & (normals(f, cen)[:, 1] < -.93))]; P0, T0 = compact(P0, T0)
for q, want in ((2, 700), (3, 165)):
    parts = []; put = lambda m, P, T, N, uv=None: parts.append(('body', m, np.asarray(P, 'f4'), np.asarray(T, 'i4'), np.asarray(N, 'f4'), uv)); tol = .003 if q == 2 else .010; best = None
    for _ in range(9):
        P, T = kit.simplify(f, P0, T0, tol, .05 if q == 2 else .08, rounds=110); print(q, round(tol, 4), len(T))
        if best is None or abs(len(T) - want) < abs(len(best[1]) - want): best = (P, T)
        if abs(len(T) - want) < want * .06: break
        tol *= (len(T) / want)**.8
    P, T = best; N = normals(f, P); fn = fnorm; c = unit(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])); w = np.stack([np.abs(c[:, 0]) * 1.05, c[:, 1], c[:, 2], -c[:, 2]], 1); ch = w.argmax(1)
    for i, nm in enumerate(('side', 'top', 'front', 'rear')):
        if not (ch == i).any(): continue
        p, t, nn = compact(P, T[ch == i], N); uv = uvof(nm, p); put('Skin', p, t, nn, uv); put('Skin', p * [-1, 1, 1], t[:, ::-1], nn * [-1, 1, 1], uv)
    na = 9 if q == 2 else 5
    for zc in (S.ZF, S.ZR):
        a = np.linspace(-.35, np.pi + .35, na); V = np.concatenate([np.stack([np.full(na, x), S.YW + .356 * np.sin(a), zc + .356 * np.cos(a)], 1) for x in (.55, .84)]); t = quads(2, na); nn = fnorm(V, t); k = ((np.array([0, S.YW, zc]) - V) * nn * [0, 1, 1]).sum() > 0; put('Black', *mirror(V, t if k else t[:, ::-1], nn if k else -nn))
        if q == 2: V = np.concatenate([[[.55, S.YW, zc]], V[:na]]); t = np.array([(0, i, i + 1) for i in range(1, na)]); nn = fnorm(V, t); k = nn[:, 0].mean() > 0; put('Black', *mirror(V, t if k else t[:, ::-1], nn if k else -nn))
    MC = np.array([.868, .926, .360]); m, k = (6, 4) if q == 2 else (4, 3); a = np.linspace(0, 2 * np.pi, m, endpoint=False) + np.pi / m; pr = [(.070, .30), (.030, .85), (-.018, 1.)] if q == 2 else [(.060, .5), (-.018, 1.)]
    V = np.concatenate([MC + np.stack([.076 * b * np.cos(a) * 1.05, .042 * b * np.sin(a) * 1.05, np.full(m, z)], 1) for z, b in pr]); nn = unit((V - MC) * [1, 1, .6]); t = quads(len(pr), m, False, True); t = t if (fnorm(V, t) * nn).sum() > 0 else t[:, ::-1]
    cap = np.array([(0, i, i + 1) for i in range(1, m - 1)]); put('Paint', *mirror(V, np.concatenate([t, cap if np.cross(V[1] - V[0], V[2] - V[0])[2] > 0 else cap[:, ::-1]]), nn)); b = len(pr) * m - m; B = V[b:]; t = cap if np.cross(B[1] - B[0], B[2] - B[0])[2] < 0 else cap[:, ::-1]; put('MirrorGlass', *mirror(B, t, np.tile([0, 0, -1.], (m, 1))))
    pa = np.array([[.755, .888, .335], [.755, .888, .375], [.850, .905, .375], [.850, .905, .345]]); t = np.array([[0, 1, 2], [0, 2, 3]]); put('GlossBlack', *mirror(pa, t, np.tile([0, 1., 0], (4, 1)))); a_ = np.empty(len(parts), object); a_[:] = parts; np.save(f'parts{q}.npy', a_, allow_pickle=True); print('level', q, sum(len(x[3]) for x in parts))
    n = 14 if q == 2 else 8; a = np.linspace(0, 2 * np.pi, n, endpoint=False) + np.pi / n; h = .1175; R1 = S.RW / np.cos(np.pi / n) * (.975 if q == 2 else .94); ring = lambda x, r: np.stack([np.full(n, x), r * np.sin(a), r * np.cos(a)], 1); out = []
    V = np.concatenate([ring(h - .006, R1), ring(-h + .006, R1)]); t = quads(2, n, False, True); nn = V * [0, 1, 1]; nn = unit(nn); t = t if (fnorm(V, t) * nn).sum() > 0 else t[:, ::-1]; out.append(('Tyre', V, t, nn, None))
    V = np.concatenate([ring(h - .004, S.RW * .985), ring(h - .004, .236), ring(.072, .05)] if q == 2 else [ring(h - .010, S.RW * .985)]); t = quads(3, n, False, True) if q == 2 else np.zeros((0, 3), int); b = len(V) - n; cap = np.array([(b, b + i, b + i + 1) for i in range(1, n - 1)]); t = np.concatenate([t, cap]) if len(t) else cap; g = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])[:, 0]; t = np.where((g > 0)[:, None], t, t[:, ::-1]); out.append(('Skin', V, t, np.tile([1., 0, 0], (len(V), 1)), wuv(V)))
    a_ = np.empty(len(out), object); a_[:] = out; np.save(f'wheel{q}.npy', a_, allow_pickle=True); print('wheel', sum(len(x[2]) for x in out)); np.save(f'caliper{q}.npy', np.zeros(2))
