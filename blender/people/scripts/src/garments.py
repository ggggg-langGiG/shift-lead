"""Starting shapes of shirt, vest and jeans (before the cloth is dropped on the body)."""
from body import *
from head import head_sdf
def clip(v, f, g, extra=None):
    """keep the part of the mesh where g(v) < 0, cut cleanly along g = 0"""
    s = g; keep = s < 0; V = list(v); F = []; E = {}
    def cut(a, b):
        k = (min(a,b), max(a,b))
        if k not in E:
            t = s[a]/(s[a]-s[b]); t = min(.98, max(.02, t)); E[k] = len(V); V.append(v[a]+(v[b]-v[a])*t)
        return E[k]
    m = keep[f].sum(1); F = [tuple(x) for x in f[m == 3]]
    for t in f[(m == 1) | (m == 2)]:
        k = keep[t]
        if k.sum() == 1:
            i = int(np.argmax(k)); a, b, c = t[i], t[(i+1)%3], t[(i+2)%3]
            F.append((a, cut(a,b), cut(a,c)))
        else:
            i = int(np.argmin(k)); a, b, c = t[i], t[(i+1)%3], t[(i+2)%3]
            p, q = cut(a,b), cut(a,c); F.append((b, c, p)); F.append((c, q, p))
    V = np.array(V); F = np.array(F); u, inv = np.unique(F, return_inverse=True)
    return V[u], inv.reshape(-1, 3)
AX = (EL-SH)/np.linalg.norm(EL-SH); WD = (WR-EL)/np.linalg.norm(WR-EL); LONG = PP['sleeve'] == 'long'; CL, SR = PP['cloth'], PP['sleever']
@njit(fastmath=True)
def skin(x, y, z):             # body and neck together
    d = body_sdf(x, y, z)
    return min(d, max(head_sdf(x-HO[0], y-HO[1], z-HO[2]), 144-y)) if y > 144 else d
@njit(fastmath=True)
def trunk(X, y, z):            # the body under the clothes, without arms and legs
    d = lofted(X, y, z, TB, TB0, TBd, 2.25)
    d = smin(d, ell(X, y, z, 8.2, 88, -5.2, 8.6, 9, 8), 3.)
    d = smin(d, ell(X, y, z, 8.0, 133, 5.4, 7.6, 6, 4.8), 4.)
    d = smin(d, cap(X, y, z, 6, 149.5, -4.5, 17, 146.3, -3.6, 3.7, 5.0), 4.)
    return smin(d, cap(X, y, z, 0, 142, -3.6, 0, 158, -1.9, 5.6, 5.4), 3.)
@njit(fastmath=True)
def shirt_sdf(x, y, z):
    X = abs(x)
    s = cap(X, y, z, 16.8, 145.8, -3, SH[0]+AX[0]*32, SH[1]+AX[1]*32, SH[2]+AX[2]*32, 6.4, 7.3)
    if LONG:
        s = cap(X, y, z, 16.8, 145.8, -3, EL[0]+.6, EL[1], EL[2]-.3, 6.4*AR+SR*.6, 6.0*AR+SR)
        s = smin(s, cap(X, y, z, EL[0]+.6, EL[1], EL[2]-.3, WR[0]+WD[0]*3, WR[1]+WD[1]*3, WR[2]+WD[2]*3, 6.0*AR+SR, 3.75+SR*.7), 3.)
    return smin(smin(trunk(X, y, z)-CL, s, 4.), skin(x, y, z)-.75*CL, 1.)
@njit(fastmath=True)
def vest_sdf(x, y, z):
    X = abs(x)
    s = cap(X, y, z, 16.8, 145.8, -3, SH[0]+AX[0]*32, SH[1]+AX[1]*32, SH[2]+AX[2]*32, 6.4, 7.3)
    if LONG: s = cap(X, y, z, 16.8, 145.8, -3, SH[0]+AX[0]*(9. if CL > 1.2 else 28.), SH[1]+AX[1]*(9. if CL > 1.2 else 28.), SH[2], 6.4*AR+SR*.6, 6.2*AR+SR)
    t = smin(trunk(X, y, z)-CL, lofted(X, y, z, TB, TB0, TBd, 2.25)-.6*CL, 2.)
    t = smin(t, skin(x, y, z)-.75*CL, 1.)
    return smin(t, s, 4.)-.7
@njit(fastmath=True)
def jeans_sdf(x, y, z):
    X = abs(x)
    d = lofted(X, y, z, TB, TB0, TBd, 2.25)-.6
    d = smin(d, ell(X, y, z, 8.2, 88, -5.2, 9.0, 9.4, 8.5), 3.)
    l = cap(X, y, z, HIP[0]+.3, HIP[1]-6, HIP[2], KN[0], KN[1], KN[2]-.2, 9.5*LR, 6.9*(.5+.5*LR))
    l = smin(l, cap(X, y, z, KN[0], KN[1], KN[2]-.2, AN[0], AN[1]-7, AN[2]+.9, 6.9*(.5+.5*LR), 6.7), 3.)
    d = smin(smin(d, l, 3.), body_sdf(x, y, z)-.75, 1.5)
    return max(d, .25-X) if y < 80 else d      # the legs never fuse
