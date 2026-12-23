"""Surface kit: a car body as one smooth formula (f<0 inside), meshed evenly, then cut into panels along exact lines.
Coordinates here are the game's: x to the driver's side, y up, z to the nose, metres."""
import numpy as np
def spline(xs, ys):
    """natural cubic through the points, straight beyond the ends"""
    p = sorted(zip(xs, ys)); x = np.array([a for a, _ in p], float); y = np.array([b for _, b in p], float); n = len(x)
    h = np.diff(x); A = np.eye(n); r = np.zeros(n)
    for i in range(1, n - 1):
        A[i, i-1], A[i, i], A[i, i+1] = h[i-1], 2 * (h[i-1] + h[i]), h[i]
        r[i] = 6 * ((y[i+1] - y[i]) / h[i] - (y[i] - y[i-1]) / h[i-1])
    M = np.linalg.solve(A, r)
    d0 = (y[1] - y[0]) / h[0] - h[0] * M[1] / 6; d1 = (y[-1] - y[-2]) / h[-1] + h[-1] * M[-2] / 6
    def f(t):
        t = np.asarray(t, float); i = np.clip(np.searchsorted(x, t) - 1, 0, n - 2); H = h[i]; a = (x[i+1] - t) / H; b = (t - x[i]) / H
        v = a * y[i] + b * y[i+1] + ((a**3 - a) * M[i] + (b**3 - b) * M[i+1]) * H * H / 6
        return np.where(t < x[0], y[0] + d0 * (t - x[0]), np.where(t > x[-1], y[-1] + d1 * (t - x[-1]), v))
    return f
def smax(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * h * k / 6
def smin(a, b, k): return -smax(-a, -b, k)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * t * (t * (6 * t - 15) + 10)
def grad(f, P, e=1e-4):
    G = np.empty_like(P)
    for i in range(3):
        d = np.zeros(3); d[i] = e; G[:, i] = (f(P + d) - f(P - d)) / (2 * e)
    return G
def normals(f, P, e=4e-4): G = grad(f, P, e); return G / np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-9)
def project(f, P, n=3, keepx=None):
    for _ in range(n):
        G = grad(f, P)
        if keepx is not None: G[keepx, 0] = 0
        P = P - np.clip(f(P) / np.maximum((G * G).sum(1), .05), -.05, .05)[:, None] * G
    return P
def mesh(f, lo, hi, h, relax=6):
    """even mesh of f=0 on the half x>=0 (surface nets + smoothing on the surface)"""
    xs = np.arange(-h / 2, hi[0] + h, h); ys = np.arange(lo[1], hi[1] + h, h); zs = np.arange(lo[2], hi[2] + h, h)
    nx, ny, nz = len(xs), len(ys), len(zs); Fv = np.empty((nx, ny, nz))
    Y, Z = np.meshgrid(ys, zs, indexing='ij')
    for i, x in enumerate(xs): Fv[i] = f(np.stack([np.full(Y.size, x), Y.ravel(), Z.ravel()], 1)).reshape(ny, nz)
    ins = Fv < 0; cnt = np.zeros((nx-1, ny-1, nz-1)); acc = np.zeros((nx-1, ny-1, nz-1, 3)); org = np.array([xs[0], ys[0], zs[0]])
    quads = []
    for ax in range(3):
        a = [slice(None)] * 3; b = [slice(None)] * 3; a[ax] = slice(0, -1); b[ax] = slice(1, None)
        c = np.argwhere(ins[tuple(a)] != ins[tuple(b)]); e = np.eye(3, dtype=int)[ax]
        f0 = Fv[tuple(c.T)]; f1 = Fv[tuple((c + e).T)]; p = org + h * (c + (f0 / (f0 - f1))[:, None] * e)
        u, v = [(1, 2), (2, 0), (0, 1)][ax]; cells = []
        for du, dv in ((0, 0), (-1, 0), (-1, -1), (0, -1)):
            q = c.copy(); q[:, u] += du; q[:, v] += dv; cells.append(q)
        ok = np.all([np.all((q >= 0) & (q < [nx-1, ny-1, nz-1]), 1) for q in cells], 0)
        for q in cells:
            g = np.all((q >= 0) & (q < [nx-1, ny-1, nz-1]), 1); np.add.at(cnt, tuple(q[g].T), 1); np.add.at(acc, tuple(q[g].T), p[g])
        Q = np.stack([np.ravel_multi_index(tuple(q[ok].T), cnt.shape) for q in cells], 1)
        fl = ~(f0 < 0)[ok]; Q[fl] = Q[fl][:, ::-1]; quads.append(Q)
    Q = np.concatenate(quads); used = np.unique(Q); idx = np.full(cnt.size, -1); idx[used] = np.arange(len(used))
    P = (acc.reshape(-1, 3)[used] / np.maximum(cnt.reshape(-1)[used], 1)[:, None]); Q = idx[Q]
    sx = np.unravel_index(used, cnt.shape)[0] == 0; P[sx, 0] = 0; P = project(f, P, 4, sx)
    E = np.unique(np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]), 1), axis=0)
    for _ in range(relax):
        s = np.zeros_like(P); n = np.zeros(len(P))
        for a, b in ((0, 1), (1, 0)): np.add.at(s, E[:, a], P[E[:, b]]); np.add.at(n, E[:, a], 1)
        T = P + .6 * (s / np.maximum(n, 1)[:, None] - P); T[sx, 0] = 0; P = project(f, T, 2, sx)
    d1 = np.linalg.norm(P[Q[:, 0]] - P[Q[:, 2]], axis=1); d2 = np.linalg.norm(P[Q[:, 1]] - P[Q[:, 3]], axis=1); s = d1 < d2
    T = np.concatenate([Q[s][:, [0, 1, 2]], Q[s][:, [0, 2, 3]], Q[~s][:, [0, 1, 3]], Q[~s][:, [1, 2, 3]]])
    return P, T
def cut(f, P, T, g, keep='both', snap=.32, lock=None):
    """cut the mesh along g(P)=0; keep='neg' keeps g<0. Points near the line move onto it (no slivers)."""
    P = P.copy(); gv = g(P); lock = np.zeros(len(P), bool) if lock is None else lock.copy(); gv[np.abs(gv) < 2e-5] = 0
    if keep == 'neg':
        t = gv[T].min(1) < 0; T = T[t]
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    ga, gb = gv[E[:, 0]], gv[E[:, 1]]; X = E[ga * gb < 0]; ga, gb = gv[X[:, 0]], gv[X[:, 1]]; t = ga / (ga - gb)
    if len(X):
        near = np.where(t < .5, X[:, 0], X[:, 1]); far = np.where(t < .5, X[:, 1], X[:, 0]); tt = np.minimum(t, 1 - t)
        ok = (tt < snap) & ~lock[near] & ~((P[near, 0] < 1e-9) & (P[far, 0] > 1e-9)); o = np.argsort(-tt[ok])
        n, fr, w = near[ok][o], far[ok][o], tt[ok][o]; N = P.copy(); N[n] = P[n] + w[:, None] * (P[fr] - P[n]); mv = np.unique(n)
        P = N; P[mv] = project(f, P[mv], 2, P[mv, 0] < 1e-9); gv[mv] = 0; lock[mv] = True
        ga, gb = gv[X[:, 0]], gv[X[:, 1]]; X = X[ga * gb < 0]
    key = {}; 
    if len(X):
        ga, gb = gv[X[:, 0]], gv[X[:, 1]]; t = (ga / (ga - gb))[:, None]; NP = P[X[:, 0]] * (1 - t) + P[X[:, 1]] * t
        NP = project(f, NP, 2, NP[:, 0] < 1e-9); base = len(P); key = {(int(a), int(b)): base + i for i, (a, b) in enumerate(X)}
        P = np.concatenate([P, NP]); gv = np.concatenate([gv, np.zeros(len(NP))]); lock = np.concatenate([lock, np.ones(len(NP), bool)])
    G = gv[T]; mixed = (G.min(1) < 0) & (G.max(1) > 0); out = [T[~mixed]]; ex = []
    for tri in T[mixed]:
        poly = []
        for i in range(3):
            a, b = int(tri[i]), int(tri[(i+1) % 3]); poly.append(a); k = key.get((min(a, b), max(a, b)))
            if k is not None and gv[a] * gv[b] < 0: poly.append(k)
        for s in (-1, 1):
            q = [v for v in poly if gv[v] * s >= 0]
            for i in range(1, len(q) - 1): ex.append((q[0], q[i], q[i+1]))
    if ex: out.append(np.array(ex))
    T = np.concatenate(out)
    if keep == 'neg':
        G = gv[T]; T = T[(G.min(1) < 0) & (G.max(1) <= 0)]
    return P, T, lock
def compact(P, T, *more):
    u = np.unique(T); m = np.full(len(P), -1); m[u] = np.arange(len(u)); return (P[u], m[T]) + tuple(a[u] for a in more)
def roundpoly(pts, r=.03, n=14):
    """closed polygon with rounded corners; a point may carry its own radius as a third number"""
    out = []; m = len(pts)
    for i in range(m):
        p = np.array(pts[i][:2], float); a = np.array(pts[i-1][:2], float); b = np.array(pts[(i+1) % m][:2], float); R = pts[i][2] if len(pts[i]) > 2 else r
        u = a - p; v = b - p; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u /= lu; v /= lv; ang = np.arccos(np.clip(u @ v, -1, 1))
        if R <= 0 or ang > 3.12: out.append(p); continue
        d = min(R / np.tan(ang / 2), .49 * lu, .49 * lv)
        for t in np.linspace(0, 1, n + 1): out.append((1-t)**2 * (p + u * d) + 2 * t * (1-t) * p + t * t * (p + v * d))
    return np.array(out)
def sdpoly(Q, u, v):
    """signed distance to a closed polygon (minus inside)"""
    P = np.stack([u, v], 1); d = np.full(len(P), 1e9); s = np.zeros(len(P), bool)
    for i in range(len(Q)):
        a, b = Q[i-1], Q[i]; e = b - a; L = e @ e
        if L < 1e-14: continue
        w = P - a; t = np.clip(w @ e / L, 0, 1); q = w - t[:, None] * e; d = np.minimum(d, (q * q).sum(1))
        c = (a[1] <= P[:, 1]) != (b[1] <= P[:, 1])
        with np.errstate(divide='ignore', invalid='ignore'): xi = a[0] + (P[:, 1] - a[1]) * e[0] / e[1]
        s ^= c & (P[:, 0] < xi)
    d = np.sqrt(d); return np.where(s, -d, d)
