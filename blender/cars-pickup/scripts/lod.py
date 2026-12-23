"""Mid and far versions, made fresh from the formulas (not by crushing the near one); each triangle borrows the picture area of the near version's patch it lies on."""
import low as LW; from low import *
R = [list(r) for r in LW.LOW]; UV = np.load('low_uv.npy', allow_pickle=True).item(); hits = {}
def patches(tag):
    """the flat picture patches of a near part: triangle centres, normals, and the map from space to picture"""
    if tag in hits: return hits[tag]
    A, B = [], []
    for i, r in enumerate(R):
        if r[0] != tag or i not in UV: continue
        A.append(r[1][r[2]]); B.append(UV[i].reshape(-1, 3, 2))
    X_, U = np.concatenate(A), np.concatenate(B); key = np.round(np.concatenate([X_.reshape(-1, 3) * 1e4, U.reshape(-1, 2) * 1e4], 1)).astype(np.int64); _, v = np.unique(key, axis=0, return_inverse=True); v = v.reshape(-1, 3); lab = np.arange(v.max() + 1)
    while True:
        m = lab[v].min(1); new = lab.copy(); [np.minimum.at(new, v[:, j], m) for j in range(3)]; new = new[new]
        if (new == lab).all(): break
        lab = new
    isl = lab[v[:, 0]]; ids, isl = np.unique(isl, return_inverse=True); ar = np.linalg.norm(np.cross(X_[:, 1] - X_[:, 0], X_[:, 2] - X_[:, 0]), axis=1); M = []
    for k in range(len(ids)): q = X_[isl == k].reshape(-1, 3); c = q.mean(0); s, *_ = np.linalg.lstsq(np.column_stack([q - c, np.ones(len(q))]), U[isl == k].reshape(-1, 2), rcond=1e-4); M.append((c, s))
    n = unit(np.cross(X_[:, 1] - X_[:, 0], X_[:, 2] - X_[:, 0])); rg = np.random.default_rng(3); w = np.repeat(np.arange(len(X_)), 3 + np.ceil(ar / 2 / .0012).astype(int)); b = rg.random((len(w), 2)); fl = b.sum(1) > 1; b[fl] = 1 - b[fl]      # evenly strewn sample points
    pts = X_[w, 0] + b[:, :1] * (X_[w, 1] - X_[w, 0]) + b[:, 1:] * (X_[w, 2] - X_[w, 0]); hits[tag] = (pts, n[w], isl[w], M); return hits[tag]
BARY = np.array([(1/3, 1/3, 1/3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)])
SAFE = [None]; IM = np.load('tex_col.npy')[::-1] / 255.; look = lambda uv: IM[np.clip((uv[:, 1] * 1024).astype(int), 0, 1023), np.clip((uv[:, 0] * 1024).astype(int), 0, 1023)]
FINE = np.array([(i, j, 12 - i - j) for i in range(13) for j in range(13 - i)]) / 12.
def borrow(tag, P, T):
    pts, n, isl, M = patches(tag); tn = unit(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])); out = np.zeros((len(T), 3, 2))
    for i, t in enumerate(T):
        s = BARY @ P[t]; pen = (n @ tn[i] < .3) * 5. + .15 * (1 - n @ tn[i]); d = np.linalg.norm(pts[None] - s[:, None], axis=2) + pen; w = isl[d.argmin(1)]; k = np.bincount(w).argmax(); c, m = M[k]; out[i] = np.column_stack([P[t] - c, np.ones(3)]) @ m
        if SAFE[0] is not None and tag in ('cab', 'bed'):          # does the borrowed area really show what is there? if not, one plain colour
            q = FINE @ P[t]; pen2 = pen[None]; jj = (np.linalg.norm(pts[None] - q[:, None], axis=2) + pen2).argmin(1); real = np.array([np.append(x - M[isl[j]][0], 1) @ M[isl[j]][1] for x, j in zip(q, jj)]); a, b = look(real), look(FINE @ out[i])
            if (np.abs(a - b).sum(1) > .45).mean() > .012: out[i] = WT if np.median(a) > .45 else DK
    return out.reshape(-1, 2)
def ring_wheel(seg, prof, rim):
    P, T = lathe(prof, seg); T = T[:, ::-1]; a = [(P, T, fnorm(P, T))]; P, T = lathe(rim, seg); T = T if fnorm(P, T)[:, 0].mean() > 0 else T[:, ::-1]; a.append((P, T, fnorm(P, T))); return a
def steps(ff, P, T, tol, lines=()):
    for t in ((tol,) if tol < .015 else (.008, .012, .016, tol)): P, T = simplify(ff, P, T, t, lines=lines, maxlen=1.6)
    return P, T
def level(name, tols, wheel, keep, hs):
    def coarse(ff, box, h): p, t = mesh(ff, *box, h); return p, t, np.zeros(len(p), bool)
    BA_, BB_ = coarse(f, S.BOXA, hs[0]), coarse(fb, S.BOXB, hs[0]); F_, R_ = coarse(S.bumpF, ((0, .40, 1.955), (.97, .72, 2.47)), hs[1]), coarse(S.bumpR, ((0, .46, -2.80), (.97, .74, -2.44)), hs[1]); MM = implicit(mirr, (.87, 1.17, .60), (1.09, 1.46, .76), hs[2])
    out = []; put_ = lambda tag, P, T, N, half: out.append((tag, P, T, N, half, borrow(tag, P, T)))
    for tag, ff, base, gs, lines in (('cab', f, BA_, [neg(AND(DLO, OR(zf, zr))), neg(WS), neg(RW), HOLE, neg(GR), neg(BUMP), lambda P: .42 - Y(P)], crease), ('bed', fb, BB_, [neg(TOPH), HOLE, neg(BUMR), lambda P: .46 - Y(P)], crease)):
        P, T = cuts(ff, base, gs); P, T = steps(ff, P, T, tols[0], lines if name == 'mid' else ()); put_(tag, P, T, normals(ff, P), True)
    P, T = steps(S.bumpF, F_[0], F_[1], tols[1]); put_('bumpF', P, T, normals(S.bumpF, P), True)
    P, T = simplify(fr_, R_[0], R_[1], tols[1], maxlen=.5) if name == 'mid' else steps(fr_, R_[0], R_[1], tols[1]); P, T, N = mirror(P, T, normals(fr_, P)); put_('bumpR', *(dent(P, T, N) if name == 'mid' else (P, T, N)), False)
    P, T = simplify(mirr, *MM, tols[2]); put_('mirror', P, T, normals(mirr, P), True)
    for i, r in enumerate(R):
        if r[0] in keep: out.append((r[0], r[1], r[2], r[3], r[4], UV[i]))
    for P, T, N in wheel: put_('WHEEL', P, T, N, 'wheel')
    c = {}
    for t, P, T, N, h, U in out: c[t] = c.get(t, 0) + len(T) * (4 if h == 'wheel' else 2 if h else 1)
    print(name, sum(c.values()), c); np.save(f'lod_{name}.npy', np.array(out, dtype=object), allow_pickle=True)
TY = [(.112, .230), (.1245, .300), (.102, .3745), (-.102, .3745), (-.115, .30)]
level('mid', (.013, .013, .010), ring_wheel(12, TY, [(.116, .229), (.082, .080), (.0985, .036), (.0985, .0001)]), ('grille', 'plateF', 'bedfloor', 'bedside', 'bedback', 'bedfront', 'housing', 'toolbody', 'toollid', 'mirarm', 'flap', 'number', 'well', 'under', 'seat', 'hitch', 'step'), (.075, .065, .03))
# ---- far version: a hand-laid shell of about 500 triangles, opaque dark windows
out = []
def texel(tag, want):
    """a spot of the picture with the wanted colour, from the middle of that part's own patches"""
    im = np.load('tex_col.npy')[::-1] / 255.; best = None
    for i, r in enumerate(R):
        if r[0] == tag and i in UV:
            c = UV[i].reshape(-1, 3, 2).mean(1); px = im[np.clip((c[:, 1] * 1024).astype(int), 0, 1023), np.clip((c[:, 0] * 1024).astype(int), 0, 1023)]; d = np.abs(px - want).sum(1); k = d.argmin(); best = (d[k], c[k]) if best is None or d[k] < best[0] else best
    return best[1]
DK, WT = texel('lining', .12), texel('cab', .77); SAFE[0] = WT
def quad(G, tag, out_, half=True, uv=None):
    """grid of points (rows of columns) -> faces turned toward out_"""
    G = np.array(G, float); a, b = G.shape[:2]; P = G.reshape(-1, 3); T = quads(a, b); n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T if (n @ np.array(out_, float)).sum() > 0 else T[:, ::-1]; k = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) > 1e-6; T = T[k]
    P2, T2, N2 = split(P, T, 42); out.append((tag, P2, T2, N2, half, np.tile(uv, (len(T2) * 3, 1)) if uv is not None else borrow(tag, P2, T2)))
sd = lambda z, y, ff=f: ray('side', z, y, ff)[0]
az = lambda zc: [zc + S.RA, zc + .32, zc, zc - .32, zc - S.RA]; ay = lambda dz: S.YW + np.sqrt(max(S.RA**2 - dz * dz, 0))
z = np.array([2.28, 1.95] + az(S.ZF)[1:] + [-.985]); lo_ = np.array([.69, .69, ay(.32), ay(0), ay(.32), .43, .43]); hi_ = S.YS(z); quad([sd(z, lo_), sd(z, hi_)], 'cab', (1, 0, 0)); edge_ = sd(z, hi_)
zz = np.array([2.28, 1.95, S.ZF, 1.02]); e2 = sd(zz, S.YS(zz)); m2 = ray('top', np.full(4, .70), np.minimum(zz, 2.26))[0]; c2 = ray('top', np.zeros(4), np.minimum(zz, 2.30))[0]; quad([e2, m2, c2], 'cab', (0, 1, 0))
fx = np.array([0, .60, .79]); a = frontpt(fx, .69)[0]; b = frontpt(fx, 1.10)[0]; quad([np.vstack([a, sd([2.28], [.69])]), np.vstack([b, e2[:1]]), np.vstack([c2[:1], (c2[:1] + m2[:1]) / 2 * [1.7, 1, 1], m2[:1], e2[:1]])], 'cab', (0, 0, 1))
# glasshouse: outer corners, window corners
bf, br = np.array([.800, 1.225, .955]), np.array([.812, 1.215, -.985]); bs = sd([1.02, -.985], S.YS(np.array([1.02, -.985]))); quad([bs, [bf, br]], 'cab', (0, 1, 0), uv=WT); tf, tr = np.array([.665, 1.768, .345]), np.array([.670, 1.775, -.935])
w = sd([.735, .30, -.80, -.842], [1.236, 1.70, 1.728, 1.236]); o = np.array([bf, tf, tr, br])
def frame(o, w, d):
    for i in range(len(o)):
        j = (i + 1) % len(o)
        if o[i][0] < 1e-6 and o[j][0] < 1e-6: continue
        quad([[o[i], o[j]], [w[i], w[j]]], 'cab', d, uv=WT)
    quad([[w[0], w[1]], [w[3], w[2]]], 'cab', d, uv=DK)
frame(o, w, (1, 0, 0)); tc = np.array([0, 1.822, .300]); bc = np.array([0, 1.240, 1.03]); rc = np.array([0, 1.815, -.935]); rb = np.array([0, 1.215, -1.0])
fr2 = lambda x, y: ray('front', x, y)[0]; bk2 = lambda x, y: ray('back', x, y)[0]
frame(np.array([bc, tc, tf, bf]), fr2([0, 0, .615, .705], [1.27, 1.755, 1.725, 1.262]), (0, .4, 1)); frame(np.array([rb, rc, tr, br]), bk2([0, 0, .555, .580], [1.318, 1.70, 1.688, 1.318]), (0, .2, -1)); quad([[tc, tf], [ray('top', [0], [-.35])[0][0], ray('top', [.60], [-.35])[0][0] + [.06, -.03, 0]], [rc, tr]], 'cab', (0, 1, 0), uv=WT)
# bed
z = np.array([-1.03] + az(S.ZR) + [-2.45, -2.575]); lo_ = np.array([.46, .43, ay(.32), ay(0), ay(.32), .49, .56, .70]); y2 = S.RAIL(z) - .015; t_ = sd(z, y2, fb); quad([sd(z[:-1], lo_[:-1], fb), t_[:-1]], 'bed', (1, 0, 0)); L3 = [sd(z[-2:], y_, fb) for y_ in (np.array([.56, .70]), np.array([.80, .80]), np.array([1.175, 1.175]))] + [t_[-2:]]; quad(L3[:2], 'bed', (1, 0, 0), uv=WT); quad(L3[1:3], 'bed', (1, 0, 0), uv=texel('bed', np.array([.45, .05, .05]))); quad(L3[2:], 'bed', (1, 0, 0), uv=WT); a = ray('back', np.array([0, .76, .84]), .70, fb)[0]; b = ray('back', np.array([0, .76, .84]), 1.245, fb)[0]; quad([np.vstack([a, sd([-2.575], [.70], fb)]), np.vstack([b, t_[-1:]])], 'bed', (0, 0, -1)); quad([[t_[0], t_[-1]], [(xi, 1.262, -1.03), (xi, 1.262, -2.53)]], 'bed', (0, 1, 0), uv=DK); quad([[(0, 1.262, -2.53), (xi, 1.262, -2.53)], [b[0], t_[-1]]], 'bed', (0, 1, 0), uv=DK)
quad([[(0, .5, -1.03), (.86, .5, -1.03)], [(0, 1.262, -1.03), (.86, 1.262, -1.03)]], 'bed', (0, 0, 1), uv=WT); quad([[(0, 1.0, -1.035), (xi, 1.0, -1.035)], [(0, 1.262, -1.035), (xi, 1.262, -1.035)]], 'bed', (0, 0, -1), uv=DK)
# bumpers, plate, mirrors, dark insides, wheels
bx = np.array([0, .60, .82]); g = [np.vstack([frontpt(bx, y, S.bumpF)[0], sd([2.20, 1.97], [y, y], S.bumpF)]) for y in (.47, .655)]; tp = g[1].copy(); tp[:, 1] = .680; tp[:, [0, 2]] *= .955; quad(g + [tp], 'bumpF', (0, 0, 1))
bx = np.array([-.86, -.30, .30, .86]); sg = lambda y: np.vstack([ray('side', [-2.51], [y], fr_)[0] * [-1, 1, 1], ray('back', np.abs(bx), y, fr_)[0] * np.column_stack([np.sign(bx), np.ones(4), np.ones(4)]), ray('side', [-2.51], [y], fr_)[0]]); g = [sg(.52), sg(.675)]; quad(g, 'bumpR', (0, 0, -1), half=False); quad([g[1], g[1] * [.97, 1, 0] + [0, .012, -2.50]], 'bumpR', (0, 1, 0), half=False, uv=DK)
i = next(i for i, r in enumerate(R) if r[0] == 'plateF'); out.append(('plateF', R[i][1], R[i][2], R[i][3], False, UV[i]))
V = [(x, y, zq) for x in (.893, 1.067) for y in (1.195, 1.441) for zq in (.630, .735)]; V, T, N = split(np.array(V), np.array([(0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5), (4, 5, 7), (4, 7, 6), (0, 2, 3), (0, 3, 1), (2, 6, 7), (2, 7, 3)]), 35); out.append(('mirror', V, T, N, True, borrow('mirror', V, T)))
for zc in (S.ZF, S.ZR): quad([[(.56, .25, zc - .5), (.56, .25, zc + .5)], [(.56, .93, zc - .5), (.56, .93, zc + .5)]], 'cab', (1, 0, 0), uv=DK)
quad([[(0, .42, 2.2), (.86, .42, 2.0)], [(0, .42, -2.5), (.86, .42, -2.4)]], 'cab', (0, -1, 0), uv=DK)
for i, r in enumerate(R):
    if r[0] == 'grille': r[1] = r[1] + [0, 0, .034]
    if r[0] in ('grille', 'bedfloor', 'bedside', 'bedback', 'toollid'): out.append((r[0], r[1], r[2], r[3], r[4], UV[i]))
for P, T, N in ring_wheel(9, [(.114, .235), (.115, .378), (-.115, .378)], [(.114, .235), (.095, .0001)]): out.append(('WHEEL', P, T, N, 'wheel', borrow('WHEEL', P, T)))
c = {}
for t, P, T, N, h, U in out: c[t] = c.get(t, 0) + len(T) * (4 if h == 'wheel' else 2 if h else 1)
print('lo', sum(c.values()), c); np.save('lod_lo.npy', np.array(out, dtype=object), allow_pickle=True)
