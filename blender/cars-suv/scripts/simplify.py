"""Thin out a skin panel without losing its look: points only slide along their own mesh, edge points only along the edge,
and a triangle may not leave the formula f by more than tol. Normals always come from f."""
import numpy as np
from surf import normals
def simplify(f, P, T, tol, lam=.012, lines=(), rounds=70, maxlen=.6):
    """P,T on f=0. lines = functions whose zero line must stay an edge. Returns P,T"""
    P = P.copy(); T = np.asarray(T, int).copy(); N = normals(f, P); n = len(P)
    c = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); a = np.linalg.norm(c, axis=1); T = T[a > 1e-12]; c = c[a > 1e-12]; a = a[a > 1e-12]
    Q = np.zeros((n, 4, 4)); W = np.zeros(n); pl = np.column_stack([c / a[:, None], -np.einsum('ij,ij->i', c / a[:, None], P[T[:, 0]])]); K = pl[:, :, None] * pl[:, None, :] * a[:, None, None] / 2
    for i in range(3): np.add.at(Q, T[:, i], K); np.add.at(W, T[:, i], a / 2)
    on = [np.abs(g(P)) < 3e-5 for g in lines]; P0 = P.copy()
    def feats(T):
        D = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); k = D.min(1).astype(np.int64) * n + D.max(1); u, ix, ct = np.unique(k, return_index=True, return_counts=True); E = np.stack([u // n, u % n], 1); F = ct == 1
        for o in on: F |= o[E[:, 0]] & o[E[:, 1]]
        return E, F
    E, F = feats(T); fe = E[F]; d = P[fe[:, 1]] - P[fe[:, 0]]; L = np.linalg.norm(d, axis=1); m = np.cross(d, N[fe[:, 0]] + N[fe[:, 1]]); m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
    pl = np.column_stack([m, -np.einsum('ij,ij->i', m, P[fe[:, 0]])]); K = pl[:, :, None] * pl[:, None, :]; QB = np.zeros((n, 4, 4))      # the outline counts by plain distance, whatever the panel's size
    for i in (0, 1): np.add.at(QB, fe[:, i], K / 2)
    ban = np.zeros(0, np.int64); rng = np.random.default_rng(1)
    for r in range(rounds):
        E, F = feats(T); nf = np.bincount(E[F].ravel(), minlength=n); C = np.concatenate([E, E[:, ::-1]]); FF = np.concatenate([F, F]); u, v = C[:, 0], C[:, 1]
        ok = (nf[u] == 0) | ((nf[u] == 2) & FF); key = u.astype(np.int64) * n + v; ok &= ~np.isin(key, ban); ok &= np.linalg.norm(P[u] - P[v], axis=1) < maxlen
        C = C[ok]; key = key[ok]; u, v = C[:, 0], C[:, 1]
        if not len(C): break
        h = np.column_stack([P[v], np.ones(len(v))]); q = np.einsum('ij,ijk,ik->i', h, Q[u] + Q[v], h) / (W[u] + W[v]) + np.einsum('ij,ijk,ik->i', h, QB[u] + QB[v], h) * .15; ang = np.arccos(np.clip((N[u] * N[v]).sum(1), -1, 1))
        L2 = ((P[u] - P[v])**2).sum(1); cost = np.abs(q) + (lam * ang)**2 + 1e-7 * L2; k = cost < tol * tol; C, key, cost = C[k], key[k], cost[k]
        if not len(C):
            if len(ban): ban = ban[:0]; continue
            break
        o = np.lexsort((cost, C[:, 0])); C, key, cost = C[o], key[o], cost[o]; _, i = np.unique(C[:, 0], return_index=True); C, key, cost = C[i], key[i], cost[i]
        pri = np.full(n, np.inf); pri[C[:, 0]] = cost * (1 + .3 * rng.random(len(C))); tm = pri[T].min(1); lo = np.full(n, np.inf)
        for j in range(3): np.minimum.at(lo, T[:, j], tm)
        s = pri[C[:, 0]] <= lo[C[:, 0]]; C, key = C[s], key[s]; tgt = np.arange(n); tgt[C[:, 0]] = C[:, 1]; act = np.zeros(n, bool); act[C[:, 0]] = True
        # neighbours shared by both ends: two for an inner edge, one for a border edge
        nb = np.unique(np.concatenate([E[:, 0].astype(np.int64) * n + E[:, 1], E[:, 1].astype(np.int64) * n + E[:, 0]])); a0, b0 = nb // n, nb % n; w = act[a0]; sh = np.isin(tgt[a0[w]].astype(np.int64) * n + b0[w], nb); common = np.bincount(a0[w][sh], minlength=n)
        w = act[T].any(1); X = T[w]; Y = tgt[X]; who = X[np.arange(len(X)), act[X].argmax(1)]; dead = (Y[:, 0] == Y[:, 1]) | (Y[:, 1] == Y[:, 2]) | (Y[:, 0] == Y[:, 2]); drop = np.bincount(who[dead], minlength=n)
        bad = act & (common != drop); y = Y[~dead]; wy = who[~dead]
        A, B, G = P[y[:, 0]], P[y[:, 1]], P[y[:, 2]]; cr = np.cross(B - A, G - A); ar = np.linalg.norm(cr, axis=1); nn = cr / np.maximum(ar, 1e-15)[:, None]; e2 = np.maximum(np.maximum(((B-A)**2).sum(1), ((G-B)**2).sum(1)), ((A-G)**2).sum(1))
        f1 = np.min([(nn * N[y[:, j]]).sum(1) for j in range(3)], 0) < (.80 if tol < .002 else .5 if tol < .004 else .2); f2 = ar / e2 < .012
        dv = np.max([np.abs(f(M)) for M in ((A + B + G) / 3, (A + B) / 2, (B + G) / 2, (A + G) / 2)], 0) > tol * 2.2
        b = f1 | f2 | dv; np.logical_or.at(bad, wy[b], True); ban = np.concatenate([ban, key[bad[C[:, 0]]]]); g = act & ~bad
        if not g.any():
            continue
        tgt = np.where(g, tgt, np.arange(n)); T = tgt[T]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; gi = np.flatnonzero(g); np.add.at(Q, tgt[gi], Q[gi]); np.add.at(W, tgt[gi], W[gi]); np.add.at(QB, tgt[gi], QB[gi])
        if r % 8 == 7: ban = ban[:0]
    u = np.unique(T); m = np.full(n, -1); m[u] = np.arange(len(u)); return P[u], m[T]
