"""Helpers: panels with real shut lines, tubes, boxes, lathes. All in game coordinates."""
import numpy as np
from surf import *
from simplify import simplify
Q = 0                     # 0 = detailed source, 1 = game close up, 2 = game far
TOL, LAM, PT = (.0006, .0034, .0048, .012), (.009, .0085, .014, .03), (.0002, .003, .005, .012)
LINES = []                # lines on the skin that must stay crisp
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def panel(f, base, clips, gap=.0042, r=.0028, depth=.016, off=0., inner=False):
    """the part of the skin where every g in clips is < 0, pulled in from its edges by half the gap, with a rounded, turned-in edge"""
    P, T, lock = base; w = gap / 2 + r
    for g in clips:
        P, T, lock = cut(f, P, T, (lambda Q, g=g: g(Q) + w), 'neg', lock=lock)
        if not len(T): raise SystemExit('empty panel')
        P, T, lock = compact(P, T, lock)
    return finish(f, P, T, r, depth, off, LINES if f is LF0 else [])
BEV = False               # game boxes: bevelled or plain
KM = 1.                   # how much rougher the next pieces may be (game versions only)
LF0 = None                # the body formula LINES belong to
def finish(f, P, T, r, depth, off, lines=(), ribbon=None):
    P, T = simplify(f, P, T, TOL[Q] * (KM if Q else 1), LAM[Q], lines); N = normals(f, P); nt, nv = len(T), len(P); G = [g(P) for g in lines]; P0 = P
    if ribbon is not None: return P, T, N
    P, T, N = edge(P, T, N, r, depth, off) if Q == 0 or Q == 1 and r > .0012 else (P + off * N, T, N)
    for g, gv in zip(lines, G):
        on = np.zeros(len(P), bool); on[:nv] = np.abs(gv) < 3e-5
        if not on.any(): continue
        c = P0[T[:nt]].mean(1); sd = g(c) > 0; w = on[T[:nt]]
        for s in (False, True):
            tri, k = np.nonzero(w & (sd == s)[:, None]); v = T[tri, k]
            if not len(v): continue
            d = unit(c[tri] - P0[v]) * .014; nn = np.zeros((len(P), 3)); np.add.at(nn, v, normals(f, P0[v] + d)); u = np.unique(v)
            if s: m = np.arange(len(P)); m[u] = len(P) + np.arange(len(u)); T = T.copy(); T[tri, k] = m[v]; P = np.concatenate([P, P[u]]); N = np.concatenate([N, unit(nn[u])]); on = np.concatenate([on, np.zeros(len(u), bool)])
            else: N[u] = unit(nn[u])
    return P, T, N
def border(P, T):
    D = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); n = len(P); B = D[~np.isin(D[:, 0].astype(np.int64) * n + D[:, 1], D[:, 1].astype(np.int64) * n + D[:, 0])]
    return B[~((P[B[:, 0], 0] < 1e-6) & (P[B[:, 1], 0] < 1e-6))]
def recess(f, base, clips, d, gap=.004, d0=0.):
    """the side walls of a hole cut in the skin, seen from outside: from depth d0 down to d"""
    P, T, lock = base
    for g in clips: P, T, lock = cut(f, P, T, (lambda R, g=g: g(R) + gap / 2), 'neg', lock=lock); P, T, lock = compact(P, T, lock)
    P, T, N = finish(f, P, T, 0, 0, 0, ribbon=1); B = border(P, T); e = unit(P[B[:, 1]] - P[B[:, 0]]); o = np.zeros_like(P)
    for i in (0, 1): np.add.at(o, B[:, i], np.cross(N[B[:, i]], e))
    u = np.unique(B); m = np.full(len(P), -1); m[u] = np.arange(len(u)); k = len(u); V = np.concatenate([P[u] - N[u] * d0, P[u] - N[u] * d]); a, b = m[B[:, 0]], m[B[:, 1]]
    TT = np.concatenate([np.stack([a, b, b + k], 1), np.stack([a, b + k, a + k], 1)]); NN = np.tile(unit(o[u]), (2, 1)); return V, TT, NN
def edge(P, T, N, r, depth, off=0.):
    P = P + off * N; n = len(P); B = border(P, T)
    if not len(B): return P, T, N
    o = np.zeros_like(P); e = unit(P[B[:, 1]] - P[B[:, 0]])
    for i in (0, 1): np.add.at(o, B[:, i], -np.cross(N[B[:, i]], e))
    u = np.unique(B); z = P[u, 0] < 1e-6; o[u[z], 0] = 0; o = unit(o); m = np.full(n, -1); m[u] = np.arange(len(u)); q = len(u); p, nn, oo = P[u], N[u], o[u]
    if Q == 0: rings = [(p + oo * r * .7 - nn * r * .3, unit(nn + oo)), (p + oo * r - nn * r, oo), (p + oo * r * .9 - nn * max(depth, r * 1.5), oo)]
    elif Q == 1: rings = [(p + oo * max(r, .0015) - nn * max(depth * .5, .004), unit(nn * .35 + oo))]
    elif r > .0016: rings = [(p + oo * r - nn * r * .8, unit(nn * .5 + oo)), (p + oo * r * .9 - nn * max(depth * .7, r * 2), oo)]
    else: rings = [(p + oo * r - nn * r * 2.5, unit(nn * .4 + oo))]
    PP, NN, TT = [P], [N], [T]; prev = B
    for i, (a, b) in enumerate(rings):
        cur = m[B] + n + i * q; PP.append(a); NN.append(b); TT += [np.stack([prev[:, 1], prev[:, 0], cur[:, 0]], 1), np.stack([prev[:, 1], cur[:, 0], cur[:, 1]], 1)]; prev = cur
    return np.concatenate(PP), np.concatenate(TT), np.concatenate(NN)
def soft(f, P, T, k=1.):
    """a free-standing soft shape (seat, dash): thinned out, normals from its formula"""
    P, T = simplify(f, P, T, TOL[Q] * (1 if Q == 0 else 3) * k, LAM[Q] * (2 if Q == 0 else 1)); return P, T, normals(f, P, .003)
def dp(p, tol):
    """leave out path points that lie on the line anyway"""
    keep = {0, len(p) - 1}; st = [(0, len(p) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        s = p[b] - p[a]; L = s @ s; t = np.clip((p[a+1:b] - p[a]) @ s / max(L, 1e-12), 0, 1); d = np.linalg.norm(p[a+1:b] - p[a] - t[:, None] * s, axis=1); i = int(d.argmax())
        if d[i] > tol or (L < 1e-9): keep.add(a + 1 + i); st += [(a, a + 1 + i), (a + 1 + i, b)]
    return np.array(sorted(keep))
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
    p = np.asarray(path, float); h = w if h is None else h
    if Q or len(p) > 24:
        i = dp(np.concatenate([p, p[:1]]) if closed else p, PT[Q]); i = i[i < len(p)]
        if len(i) >= (3 if closed else 2):
            if up is not None and np.ndim(up) == 2: up = np.asarray(up)[i]
            w, h = [x if np.ndim(x) == 0 else np.asarray(x)[i] for x in (w, h)]; p = p[i]
    if Q: n = min(n, (4 if sq >= 3 or np.max(w) < .008 else 6) if Q == 1 else 4 if np.max(w) > .012 else 3)
    m = len(p); t = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else unit(np.gradient(p, axis=0)); up = np.broadcast_to(np.array([0, 1, 0.]) if up is None else np.asarray(up, float), p.shape)
    s = unit(np.cross(t, up)); u = unit(np.cross(s, t)); a = np.linspace(0, 2 * np.pi, n, endpoint=False) + np.pi / n; ca, sa = np.cos(a), np.sin(a); e = 2 / sq
    ca, sa = np.sign(ca) * np.abs(ca)**e, np.sign(sa) * np.abs(sa)**e; w = np.broadcast_to(w, m)[:, None, None]; h = np.broadcast_to(h, m)[:, None, None]
    P = p[:, None] + w * ca[None, :, None] * s[:, None] + h * sa[None, :, None] * u[:, None]; T = quads(m, n, closed, True); P = P.reshape(-1, 3)
    if caps and not closed and not (Q and np.max(w) < .012):
        c0, c1 = len(P), len(P) + 1; P = np.concatenate([P, p[:1] - t[:1] * 0, p[-1:]]); r = np.arange(n); T = np.concatenate([T, np.stack([np.full(n, c0), r, np.roll(r, -1)], 1), np.stack([np.full(n, c1), (m-1)*n + np.roll(r, -1), (m-1)*n + r], 1)])
    return orient(P, T)
def orient(P, T):
    v = (P[T[:, 0]] * np.cross(P[T[:, 1]], P[T[:, 2]])).sum()
    c = P.mean(0); v = ((P[T[:, 0]] - c) * np.cross(P[T[:, 1]] - c, P[T[:, 2]] - c)).sum(); return P, T if v > 0 else T[:, ::-1]
def rbox(c, s, r=.01, R=None, sq=None):
    """box with rounded edges: centre, full size, radius, optional 3x3 turn"""
    if Q:
        s = np.array(s, float) / 2; r = min(r, *(s * .6)) if BEV else 0; V, NN = [], []; key = {}
        for i in range(3):
            for sg in (-1, 1):
                for a in (-1, 1):
                    for b in (-1, 1):
                        q = np.zeros(3); q[i] = sg * s[i]; q[(i+1) % 3] = a * (s[(i+1) % 3] - r); q[(i+2) % 3] = b * (s[(i+2) % 3] - r); e = np.zeros(3); e[i] = sg; cs = np.zeros(3, int); cs[i], cs[(i+1) % 3], cs[(i+2) % 3] = sg, a, b; key[i, tuple(cs)] = len(V); V.append(q); NN.append(e)
        V, NN = np.array(V), np.array(NN); F = []
        def quad(ids): a, b, c_, d = ids; nn = np.cross(V[b] - V[a], V[c_] - V[a]); f_ = (V[a] + V[c_]) @ nn; F.extend([(a, b, c_), (a, c_, d)] if f_ > 0 else [(a, c_, b), (a, d, c_)])
        for i in range(3):
            j, k = (i+1) % 3, (i+2) % 3
            for sg in (-1, 1):
                def at(x, y, ax=i): c3 = [0] * 3; c3[i], c3[j], c3[k] = sg, x, y; return key[ax, tuple(c3)]
                quad([at(-1, -1), at(1, -1), at(1, 1), at(-1, 1)])
                if r > 0:
                    for x in (-1, 1): quad([at(x, -1, i), at(x, 1, i), at(x, 1, j), at(x, -1, j)])
        if r > 0:
            for cs in np.ndindex(2, 2, 2):
                t3 = tuple(2 * np.array(cs) - 1); ids = [key[i, t3] for i in range(3)]; nn = np.cross(V[ids[1]] - V[ids[0]], V[ids[2]] - V[ids[0]]); F.append(ids if nn @ V[ids[0]] > 0 else ids[::-1])
        T = np.array(F)
        if R is not None: V, NN = V @ np.asarray(R).T, NN @ np.asarray(R).T
        return V + c, T, NN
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
    p = np.array(prof, float)
    if Q: n = min(n, max(8 if Q == 1 else 6, int(2 * np.pi * p[:, 1].max() / (.058 if Q == 1 else .13))))
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); P = np.stack([np.repeat(p[:, 0][:, None], n, 1), p[:, 1][:, None] * np.sin(a), p[:, 1][:, None] * np.cos(a)], -1).reshape(-1, 3)
    return P, quads(len(p), n, False, True)
def rot(ax, a):
    c, s = np.cos(a), np.sin(a); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
def implicit(f, lo, hi, h, relax=4):
    """a small closed shape somewhere off the middle"""
    c = np.array([lo[0] - h, 0, 0]); g = lambda P: f(P + c); P, T = mesh(lambda P: np.where(P[:, 0] < h * .4, 1., g(P)) if False else g(P), (0, lo[1], lo[2]), (hi[0] - lo[0] + 2 * h, hi[1], hi[2]), h, relax); return P + c, T
