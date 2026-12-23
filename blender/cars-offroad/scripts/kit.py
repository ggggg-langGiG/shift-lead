"""Helpers: panels with real shut lines, tubes, boxes, lathes. All in game coordinates."""
import numpy as np
from surf import *
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def panel(f, base, clips, gap=.0042, r=.0028, depth=.016, off=0., inner=False, tol=0.):
    """the part of the skin where every g in clips is < 0, pulled in from its edges by half the gap, with a rounded, turned-in edge"""
    P, T, lock = base; w = gap / 2 + r
    for g in clips:
        P, T, lock = cut(f, P, T, (lambda Q, g=g: g(Q) + w), 'neg', lock=lock)
        if not len(T): raise SystemExit('empty panel')
        P, T, lock = compact(P, T, lock)
    if tol: from simplify import simplify; P, T = simplify(f, P, T, tol)
    N = normals(f, P); return edge(P, T, N, r, depth, off)
def edge(P, T, N, r, depth, off=0.):
    P = P + off * N; D = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); n = len(P); k = D[:, 0].astype(np.int64) * n + D[:, 1]; kr = D[:, 1].astype(np.int64) * n + D[:, 0]
    B = D[~np.isin(k, kr)]; B = B[~((P[B[:, 0], 0] < 1e-6) & (P[B[:, 1], 0] < 1e-6))]
    if not len(B): return P, T, N
    o = np.zeros_like(P); e = unit(P[B[:, 1]] - P[B[:, 0]])
    for i in (0, 1): np.add.at(o, B[:, i], -np.cross(N[B[:, i]], e))
    u = np.unique(B); z = P[u, 0] < 1e-6; o[u[z], 0] = 0; o = unit(o); m = np.full(n, -1); m[u] = np.arange(len(u)); q = len(u); p, nn, oo = P[u], N[u], o[u]
    rings = [(p + oo * r * .7 - nn * r * .3, unit(nn + oo)), (p + oo * r - nn * r, oo), (p + oo * r * .9 - nn * max(depth, r * 1.5), oo)]
    PP, NN, TT = [P], [N], [T]; prev = B
    for i, (a, b) in enumerate(rings):
        cur = m[B] + n + i * q; PP.append(a); NN.append(b); TT += [np.stack([prev[:, 1], prev[:, 0], cur[:, 0]], 1), np.stack([prev[:, 1], cur[:, 0], cur[:, 1]], 1)]; prev = cur
    return np.concatenate(PP), np.concatenate(TT), np.concatenate(NN)
def mirror(P, T, N):
    c = P[:, 0] < 1e-6; m = np.where(c, np.arange(len(P)), 0); k = np.flatnonzero(~c); m[k] = len(P) + np.arange(len(k)); s = np.array([-1, 1, 1])
    N = N.copy(); N[c, 0] = 0; N = unit(N); return np.concatenate([P, P[k] * s]), np.concatenate([T, m[T][:, ::-1]]), np.concatenate([N, N[k] * s])
def quads(i, j, cu=False, cv=False, base=0):
    a = np.arange(i * j).reshape(i, j); b = np.roll(a, -1, 0) if cu else a[1:]; A = a if cu else a[:-1]
    if cv: A2, b2 = np.roll(A, -1, 1), np.roll(b, -1, 1)
    else: A2, b2, A, b = A[:, 1:], b[:, 1:], A[:, :-1], b[:, :-1]
    return base + np.concatenate([np.stack([A, b, b2], -1).reshape(-1, 3), np.stack([A, b2, A2], -1).reshape(-1, 3)])
def fnorm(P, T):
    N = np.zeros_like(P); c = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for i in range(3): np.add.at(N, T[:, i], c)
    return unit(N)
def split(P, T, ang=40):
    """hard edges where faces turn by more than ang"""
    c = unit(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])); a = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); vf = [[] for _ in P]
    for i, t in enumerate(T):
        for v in t: vf[v].append(i)
    NP, NN, NT, cs = [], [], [], np.cos(np.radians(ang)); 
    for i, t in enumerate(T):
        tt = []
        for v in t:
            fs = [j for j in vf[v] if c[j] @ c[i] > cs]; tt.append(len(NP)); NP.append(P[v]); NN.append(a[fs].sum(0))
        NT.append(tt)
    P2, N2 = np.array(NP), unit(np.array(NN)); key = np.round(np.concatenate([P2 * 1e5, N2 * 200], 1)).astype(np.int64); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return P2[i], inv.reshape(-1)[np.array(NT)], N2[i]
def tube(path, w, h=None, up=None, n=10, sq=2.0, closed=False, caps=True):
    """sweep along points; w,h half sizes (numbers or per point); up = direction(s) for h; sq>2 = squarer section"""
    p = np.asarray(path, float); m = len(p); h = w if h is None else h; t = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else unit(np.gradient(p, axis=0)); up = np.broadcast_to(np.array([0, 1, 0.]) if up is None else np.asarray(up, float), p.shape)
    s = unit(np.cross(t, up)); u = unit(np.cross(s, t)); a = np.linspace(0, 2 * np.pi, n, endpoint=False) + np.pi / n; ca, sa = np.cos(a), np.sin(a); e = 2 / sq
    ca, sa = np.sign(ca) * np.abs(ca)**e, np.sign(sa) * np.abs(sa)**e; w = np.broadcast_to(w, m)[:, None, None]; h = np.broadcast_to(h, m)[:, None, None]
    P = p[:, None] + w * ca[None, :, None] * s[:, None] + h * sa[None, :, None] * u[:, None]; T = quads(m, n, closed, True); P = P.reshape(-1, 3)
    if caps and not closed:
        c0, c1 = len(P), len(P) + 1; P = np.concatenate([P, p[:1] - t[:1] * 0, p[-1:]]); r = np.arange(n); T = np.concatenate([T, np.stack([np.full(n, c0), r, np.roll(r, -1)], 1), np.stack([np.full(n, c1), (m-1)*n + np.roll(r, -1), (m-1)*n + r], 1)])
    return orient(P, T)
def orient(P, T):
    v = (P[T[:, 0]] * np.cross(P[T[:, 1]], P[T[:, 2]])).sum()
    c = P.mean(0); v = ((P[T[:, 0]] - c) * np.cross(P[T[:, 1]] - c, P[T[:, 2]] - c)).sum(); return P, T if v > 0 else T[:, ::-1]
def rbox(c, s, r=.01, R=None, sq=None):
    """box with rounded edges: centre, full size, radius, optional 3x3 turn"""
    s = np.array(s, float) / 2; r = min(r, *(s * .98)); k = np.array([-1, -.92, -.38, .38, .92, 1]); g = []
    ax = []
    for i in range(3): a = s[i] - r; ax.append(np.concatenate([-a - r * np.sin([np.pi/2, np.pi/4]), [-a, a], a + r * np.sin([np.pi/4, np.pi/2])]))
    P, T = [], []
    for i in range(3):
        for sg in (-1, 1):
            u, v = (i + 1) % 3, (i + 2) % 3; U, V = np.meshgrid(ax[u], ax[v], indexing='ij'); q = np.zeros((36, 3)); q[:, u] = U.ravel(); q[:, v] = V.ravel(); q[:, i] = sg * s[i]
            t = quads(6, 6, base=36 * len(P)); T.append(t if sg > 0 else t[:, ::-1]); P.append(q)
    P = np.concatenate(P); T = np.concatenate(T); core = np.clip(P, -(s - r), s - r); d = P - core; P = core + r * unit(d); N = unit(d)
    f = np.linalg.norm(d, axis=1) < 1e-9; N = np.where(f[:, None], unit(P / s), N)
    if R is not None: P, N = P @ np.asarray(R).T, N @ np.asarray(R).T
    return P + c, T, N
def lathe(prof, n, flat=None):
    """profile (x along axle, radius) turned round the x axis"""
    p = np.array(prof, float); a = np.linspace(0, 2 * np.pi, n, endpoint=False); P = np.stack([np.repeat(p[:, 0][:, None], n, 1), p[:, 1][:, None] * np.sin(a), p[:, 1][:, None] * np.cos(a)], -1).reshape(-1, 3)
    return P, quads(len(p), n, False, True)
def rot(ax, a):
    c, s = np.cos(a), np.sin(a); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
def implicit(f, lo, hi, h, relax=4):
    """a small closed shape somewhere off the middle"""
    c = np.array([lo[0] - h, 0, 0]); g = lambda P: f(P + c); P, T = mesh(lambda P: np.where(P[:, 0] < h * .4, 1., g(P)) if False else g(P), (0, lo[1], lo[2]), (hi[0] - lo[0] + 2 * h, hi[1], hi[2]), h, relax); return P + c, T
