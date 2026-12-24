"""Measures where the trousers come through the vest, over every clip and the poses the game makes of them. Used by fix_hem.py."""
import numpy as np, bpy
from mathutils import Vector as V; from mathutils.bvhtree import BVHTree
import rig9
from rig9 import *
def parts(o):
    """vertex sets of the vest and the trousers: the two big loose pieces round the hem"""
    m = o.data; n = len(m.vertices); r = np.arange(n); e = np.array([x.vertices[:] for x in m.edges])
    while True:
        q = r.copy(); np.minimum.at(q, e[:, 0], r[e[:, 1]]); np.minimum.at(q, e[:, 1], r[e[:, 0]]); q = q[q]
        if (q == r).all(): break
        r = q
    co = verts(o); G = [g.name for g in o.vertex_groups]; W = weights(o); o_ = {}; sz = lambda k: k.sum()
    for c in np.unique(r):
        k = r == c; lo, hi = co[k].min(0), co[k].max(0)
        if lo[0] > -.05 or hi[0] < .05: continue                         # both sides of the body
        if hi[2] > 1.4 and lo[2] < .95 and hi[0] < .32: o_['vest'] = k
        elif lo[2] < .2 and .8 < hi[2] < 1.15: o_['jeans'] = k
    return o_
def verts(o): c = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', c); return c.reshape(-1, 3)
def weights(o):
    G = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(rig9.B))); ix = [rig9.B.index(g) for g in G]
    for v in o.data.vertices:
        for g in v.groups: W[v.index, ix[g.group]] = g.weight
    return W/W.sum(1, keepdims=True)
def tris(o): return np.array([p.vertices[:] for p in o.data.polygons])
def mats(p):                                                             # skinning matrices of a pose, bones x 4 x 4
    out = np.empty((len(rig9.B), 4, 4)); cs = {}
    for i, b in enumerate(rig9.B): cs[b] = cs[rig9.PAR[b]] @ p.l[b] if rig9.PAR[b] else p.l[b]; out[i] = np.array(cs[b] @ rig9.ar.data.bones[b].matrix_local.inverted())
    return out
def skin(co, W, M): return np.einsum('vb,bij,vj->vi', W, M[:, :3], np.c_[co, np.ones(len(co))], optimize=True)
def normals(co, F): n = np.zeros_like(co); f = np.cross(co[F[:, 1]]-co[F[:, 0]], co[F[:, 2]]-co[F[:, 0]]); [np.add.at(n, F[:, k], f) for k in range(3)]; return n/(np.linalg.norm(n, axis=1, keepdims=True)+1e-12)
def outer(co, F, vest):
    """vest faces on the outside: the folded-in rim faces inwards, seen from the middle of the trunk"""
    f = F[vest[F].all(1)]; c = co[f].mean(1); n = np.cross(co[f[:, 1]]-co[f[:, 0]], co[f[:, 2]]-co[f[:, 0]]); return f[(n[:, 0]*c[:, 0]+n[:, 1]*(c[:, 1]-.01)) > 0]
def edge_of(f): e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); u, n = np.unique(e, axis=0, return_counts=True); return u[n == 1]
def points(co, F, jeans, top=.70):
    """an even spread of points on the trousers above mid-thigh: triangle, three shares, about 6 mm apart"""
    out = []; 
    for t in F[jeans[F].all(1)]:
        if co[t][:, 2].max() < top: continue
        n = max(1, int(np.ceil(max(np.linalg.norm(co[t[i]]-co[t[i-1]]) for i in range(3))/.006)))
        for i in range(n+1):
            for j in range(n+1-i): out.append((*t, i/n, j/n, 1-(i+j)/n))
    a = np.array(out); return a[:, :3].astype(int), a[:, 3:]
def poke(co, fo, edges, T, S, deep=.06):
    """how far (m) each trouser point stands outside the vest; 0 where it does not. Past the hem's edge is not through it."""
    bv = BVHTree.FromPolygons(co.tolist(), fo.tolist()); p = np.einsum('ij,ijk->ik', S, co[T]); d = np.zeros(len(p)); fn = np.cross(co[fo[:, 1]]-co[fo[:, 0]], co[fo[:, 2]]-co[fo[:, 0]]); fn /= np.linalg.norm(fn, axis=1, keepdims=True)+1e-12
    a, b = co[edges[:, 0]], co[edges[:, 1]]
    for i, q in enumerate(p):
        h = bv.find_nearest(V(q), deep)
        if h[0] is None: continue
        s = float((q-np.array(h[0]))@fn[h[2]])
        if s <= .0005: continue
        t = np.clip(((np.array(h[0])-a)*(b-a)).sum(1)/((b-a)**2).sum(1), 0, 1); e = np.linalg.norm(a+(b-a)*t[:, None]-np.array(h[0]), axis=1).min()
        if e > .002: d[i] = s
    return d
def crossing(co, fo, Fj):
    """length (cm) of the line where trousers and vest cut through each other: 0 = clean"""
    A, B = BVHTree.FromPolygons(co.tolist(), fo.tolist()), BVHTree.FromPolygons(co.tolist(), Fj.tolist()); L = 0
    for i, j in A.overlap(B):
        pts = []
        for f, g in ((co[fo[i]], co[Fj[j]]), (co[Fj[j]], co[fo[i]])):
            n = np.cross(g[1]-g[0], g[2]-g[0]); a = (f-g[0])@n
            for k in range(3):
                if a[k]*a[k-1] < 0:
                    x = f[k]+(f[k-1]-f[k])*a[k]/(a[k]-a[k-1]); c = [np.cross(g[m]-g[m-1], x-g[m-1])@n for m in range(3)]
                    if min(c) >= -1e-12: pts.append(x)
        if len(pts) > 1: L += max(np.linalg.norm(u-v) for u in pts for v in pts)
    return L*100
def poses():
    import look_walk as L, make_jump as J
    o = {}
    for c, n in (('Idle', 6), ('Walk', 12), ('Run', 14), ('Drive', 10), ('Push', 8), ('Carry', 4)): o[c] = [sample(c, i/n) for i in range(n)]
    if bpy.data.actions.get('Forklift'): o['Forklift'] = [sample('Forklift', i/10) for i in range(10)]
    o['Jump'] = [J.pose(i/20) for i in range(21)]
    for n, v, y, k in (('Run 650', 6.5, 0, 0), ('Sprint 1040', 10.4, 0, 0), ('Right 650', 6.5, -90, 0), ('Left 650', 6.5, 90, 0), ('Diagonal 650', 6.5, 45, 0), ('Diagonal sprint', 10.4, -45, 0), ('Run with box', 6.5, 0, 1)): o[n] = [L.pose(v, y, i/14, bool(k)) for i in range(14)]
    o['Run into jump'] = [mix(L.pose(6.5, 0, i/6), J.pose(.24), .5) for i in range(6)]
    return o
def seen(co, fo, Fj, step=.005, near=.04):
    """cm2 of trousers seen lying on the outside of the vest, added up over eight directions: trousers in front, and within 4 cm behind them the vest's outer side facing the eye. A thigh that rightly stands in front of the hem counts a little too."""
    A, B = BVHTree.FromPolygons(co.tolist(), Fj.tolist()), BVHTree.FromPolygons(co.tolist(), fo.tolist()); q = co[np.unique(fo)]; q = q[q[:, 2] < q[:, 2].min()+.30]; mid = q.mean(0); n = 0; fn = np.cross(co[fo[:, 1]]-co[fo[:, 0]], co[fo[:, 2]]-co[fo[:, 0]])
    for a in range(0, 360, 45):
        d = -np.array([np.sin(np.radians(a)), -np.cos(np.radians(a)), .15]); d /= np.linalg.norm(d); r = np.cross(d, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, d); D = V(d)
        for x in np.arange(-.3, .3, step):
            for y in np.arange(-.25, .2, step):
                h = B.ray_cast(V(mid+r*x+u*y-d), D)
                if h[0] is None or fn[h[2]]@d >= 0: continue
                k = A.ray_cast(V(mid+r*x+u*y-d), D)
                if k[0] is not None and .0008 < h[3]-k[3] < near: n += 1
    return n*step*step*1e4
