"""Small signed-distance toolkit (numba) + meshing helpers. Units: cm. x = person's left, y up, z forward."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pylib'))
import numpy as np, math
from numba import njit, prange
J = njit(fastmath=True, inline='always')

@J
def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * .25
@J
def smax(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * .25
@J
def ell(x, y, z, cx, cy, cz, rx, ry, rz):
    x -= cx; y -= cy; z -= cz
    k0 = math.sqrt((x/rx)**2 + (y/ry)**2 + (z/rz)**2)
    k1 = math.sqrt((x/rx**2)**2 + (y/ry**2)**2 + (z/rz**2)**2)
    if k1 < 1e-9: return -min(rx, ry, rz)
    return k0 * (k0 - 1.0) / k1
@J
def cap(x, y, z, ax, ay, az, bx, by, bz, ra, rb):
    ux = bx-ax; uy = by-ay; uz = bz-az
    px = x-ax; py = y-ay; pz = z-az
    t = (px*ux+py*uy+pz*uz)/(ux*ux+uy*uy+uz*uz)
    t = min(1.0, max(0.0, t))
    dx = px-ux*t; dy = py-uy*t; dz = pz-uz*t
    return math.sqrt(dx*dx+dy*dy+dz*dz) - (ra+(rb-ra)*t)
@njit(fastmath=True)
def tube(x, y, z, P):
    """polyline tube; P rows: x y z r. returns distance"""
    best = 1e9
    for i in range(P.shape[0]-1):
        d = cap(x, y, z, P[i,0], P[i,1], P[i,2], P[i+1,0], P[i+1,1], P[i+1,2], P[i,3], P[i+1,3])
        if d < best: best = d
    return best
@J
def gau(x, y, z, cx, cy, cz, sx, sy, sz):
    return math.exp(-(((x-cx)/sx)**2 + ((y-cy)/sy)**2 + ((z-cz)/sz)**2))
@J
def ss(a, b, x):
    t = min(1.0, max(0.0, (x-a)/(b-a)))
    return t*t*(3-2*t)

def ss_np(a,b,x):
    t = np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

def curve(pts, n=24):
    """Catmull-Rom through rows (any columns)"""
    p = np.asarray(pts, float); p = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]])
    out = []; m = len(p)-3
    for t in np.linspace(0, m, n):
        i = min(int(t), m-1); f = t-i
        a, b, c, d = p[i:i+4]
        out.append(.5*((2*b)+(-a+c)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f**3))
    return np.array(out)

def mesh(fgrid, fpts, lo, hi, h, newton=3):
    """fgrid(xs,ys,zs)->volume ; fpts(P)->d.  Returns verts, tris (outward)"""
    from skimage.measure import marching_cubes
    xs, ys, zs = [np.arange(a, b+h, h) for a, b in zip(lo, hi)]
    V = fgrid(xs, ys, zs)
    bad = np.argwhere(~np.isfinite(V))
    if len(bad):
        P = np.stack([xs[bad[:,0]], ys[bad[:,1]], zs[bad[:,2]]], 1); V[tuple(bad.T)] = fpts(P+.0037); print('patched', len(bad), P[:2], V[tuple(bad.T)][:2])
    v, f, _, _ = marching_cubes(V, 0.0)
    v = v*h + np.array(lo)
    f = f[:, ::-1] if True else f
    for _ in range(newton):
        g = grad(fpts, v); d = fpts(v)
        l = np.linalg.norm(g, axis=1, keepdims=True)+1e-9
        step = np.clip(d[:, None]/l, -h*.5, h*.5)
        v = v - g/l*step
    # orientation check
    a, b, c = v[f[:,0]], v[f[:,1]], v[f[:,2]]
    n = np.cross(b-a, c-a); g = grad(fpts, (a+b+c)/3)
    if (n*g).sum() < 0: f = f[:, ::-1]
    return v, f

def grad(fpts, v, e=.02):
    g = np.empty_like(v)
    for i in range(3):
        o = np.zeros(3); o[i] = e
        g[:, i] = (fpts(v+o)-fpts(v-o))/(2*e)
    return g

def make_eval(fn):
    @njit(parallel=True, fastmath=True)
    def G(xs, ys, zs):
        V = np.empty((len(xs), len(ys), len(zs)), np.float32)
        for i in prange(len(xs)):
            for j in range(len(ys)):
                for k in range(len(zs)):
                    V[i, j, k] = fn(xs[i], ys[j], zs[k])
        return V
    @njit(parallel=True, fastmath=True)
    def Pf(P):
        o = np.empty(len(P))
        for i in prange(len(P)): o[i] = fn(P[i,0], P[i,1], P[i,2])
        return o
    return G, Pf

def relax(v, f, fpts, it=8, lam=.6):
    """tangential smoothing kept on the surface: even triangles"""
    import scipy.sparse as sp
    n = len(v); e = np.vstack([f[:, [0,1]], f[:, [1,2]], f[:, [2,0]]])
    A = sp.coo_matrix((np.ones(len(e)*2), (np.r_[e[:,0], e[:,1]], np.r_[e[:,1], e[:,0]])), shape=(n, n)).tocsr()
    A.data[:] = 1; dg = np.asarray(A.sum(1)).ravel(); dg[dg == 0] = 1
    for _ in range(it):
        v = v + lam*(A@v/dg[:, None]-v)
        g = grad(fpts, v); l2 = (g*g).sum(1, keepdims=True)+1e-9
        v = v - g/l2*fpts(v)[:, None]
    return v

from who import P as PP, WHO, SHAPE
