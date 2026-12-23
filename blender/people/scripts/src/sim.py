import sys; sys.path.append('../pylib')
from garments import *
import bpy, time
T0 = time.time()
def bl(v): return np.c_[v[:,0], -v[:,2], v[:,1]]*.01
def un(w): return np.c_[w[:,0], w[:,2], -w[:,1]]*100
def obj(n, v, f):
    me = bpy.data.meshes.new(n); me.from_pydata(bl(v).tolist(), [], f.tolist()); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); return o
def ev(o):
    m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; a = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', a); return un(a.reshape(-1,3))
def tidy(v, f, P_):
    import bmesh
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in v]
    for t in f: bm.faces.new([vs[i] for i in t])
    be = list({q for e in bm.edges if e.is_boundary for q in e.verts}); bmesh.ops.remove_doubles(bm, verts=be, dist=.55)
    bmesh.ops.triangulate(bm, faces=bm.faces); bm.verts.index_update()
    for it in range(25):
        co = {}
        for q in bm.verts:
            es = [e for e in q.link_edges if e.is_boundary]
            nb = [e.other_vert(q).co for e in (es if es else q.link_edges)]
            c = nb[0]*0
            for x in nb: c += x
            co[q] = q.co.lerp(c/len(nb), .5)
        for q in bm.verts: q.co = co[q]
        w = np.array([q.co[:] for q in bm.verts]); g = grad(P_, w); w = w-g/((g*g).sum(1, keepdims=True)+1e-9)*P_(w)[:,None]
        for q, p in zip(bm.verts, w): q.co = p
    f = np.array([[q.index for q in x.verts] for x in bm.faces]); bm.free(); return w, f
def biggest(v, f):
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components as cc
    n, l = cc(sp.coo_matrix((np.ones(len(f)*2), (np.r_[f[:,0], f[:,1]], np.r_[f[:,1], f[:,2]])), shape=(len(v),)*2), directed=False)
    k = np.bincount(l).argmax(); f = f[l[f[:,0]] == k]; u, i = np.unique(f, return_inverse=True); print('pieces', n); return v[u], i.reshape(-1, 3)
def collider(o, t=.003, fr=8):
    m = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = t; o.collision.cloth_friction = fr
def cloth(o, pin=None, mass=.18, tens=20, bend=.4, expand=0, comp=None, frames=60, dist=.003, selfd=.003, grow=None):
    m = o.modifiers.new('cl', 'CLOTH'); s = m.settings; s.quality = 5; s.mass = mass*.05
    s.tension_stiffness = s.compression_stiffness = tens; s.shear_stiffness = tens*.4; s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = 8; s.shear_damping = 5; s.bending_damping = .6; s.air_damping = 2.5
    if expand: s.shrink_min = -expand
    if pin is not None:
        g = o.vertex_groups.new(name='pin')
        for i, w in enumerate(pin):
            if w > .001: g.add([i], float(w), 'REPLACE')
        s.vertex_group_mass = 'pin'; s.pin_stiffness = 1
    c = m.collision_settings; c.collision_quality = 3; c.distance_min = dist; c.use_self_collision = True; c.self_distance_min = selfd; c.self_friction = 5
    m.point_cache.frame_end = frames; sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames
    for fr in range(1, frames+1):
        sc.frame_set(fr)
        if fr%10 == 0: print('f', fr, round(time.time()-T0), flush=True)
    return ev(o)
if __name__ == '__main__':
    t0 = time.time(); H = 1.25
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from head import head_sdf
    @njit(fastmath=True)
    def full(x, y, z):
        d = body_sdf(x, y, z)
        return skin(x, y, z)
    GB, PB = make_eval(full)
    bv, bf = mesh(GB, PB, (-45, 14, -20), (45, 158, 20), 1.7); body = obj('body', bv, bf); collider(body)
    up = boot_parts(.9)[0]
    for s in (1, -1):
        v = up[0].copy(); v[:,0] *= s; v += [AN[0]*s, 0, AN[2]]; f = up[1] if s > 0 else up[1][:, ::-1]; collider(obj('boot', v, f), .003)
    which = sys.argv[1]; out = {}
    if which == 'jeans':
        G_, P_ = make_eval(jeans_sdf); v, f = mesh(G_, P_, (-24, 0, -20), (24, 103, 20), H); v = relax(v, f, P_, 10)
        v, f = clip(v, f, v[:,1]-99); v, f = clip(v, f, 5.4+.26*np.clip(v[:,2]-AN[2]-.9,-7,7)-v[:,1])
        v, f = biggest(v, f); v, f = tidy(v, f, P_); r = v.copy(); pin = ss_np(88, 97, v[:,1])
        o = obj('g', v, f); w = cloth(o, pin, mass=.42, tens=22, bend=1.1, expand=.014, frames=70)
    if which == 'shirt':
        G_, P_ = make_eval(shirt_sdf); v, f = mesh(G_, P_, (-46-12*LONG, 74, -20), (46+12*LONG, 158, 22), H); v = relax(v, f, P_, 10)
        X = np.c_[np.abs(v[:,0]), v[:,1:]]
        v, f = clip(v, f, 86-v[:,1]); X = np.c_[np.abs(v[:,0]), v[:,1:]]
        v, f = clip(v, f, np.where(X[:,0] > 32, (X-WR)@WD+.8, -9) if LONG else np.where(X[:,0] > 20, (X-SH)@AX-23.5, -9)); 
        v, f = clip(v, f, np.minimum(v[:,1]-(149.6-.40*v[:,2]+.05*v[:,0]**2), 10*(1-np.hypot(v[:,0]/11, (v[:,2]+.5)/12.5)))) if PP['collar'] == 'jacket' else clip(v, f, 1-np.sqrt((v[:,0]/8.3/PP['neckhole'][0])**2+((v[:,2]+1.6)/8.2/PP['neckhole'][0])**2+(np.minimum(v[:,1]-153.6, 0)/(PP['neckhole'][1]+.28*np.clip(v[:,2]+1.6,-4,8)))**2))
        v, f = biggest(v, f); v, f = tidy(v, f, P_); r = v.copy(); o = obj('g', v, f); w = cloth(o, None, mass=.17, tens=14, bend=.30, expand=.010, frames=55)
    if which == 'vest':
        D = np.load(SHAPE+'shirt.npz'); 
        # the shirt pushed out a touch is what the vest rests on
        sv_, sf_ = clip(D['v'], D['f'], (112.5 if PP['vestx'] < 22 else 116.5)-D['v'][:,1]); s = obj('sh', sv_, sf_); collider(s, .0025)      # lower down the shirt is tucked in and gives way
        G_, P_ = make_eval(vest_sdf); v, f = mesh(G_, P_, (-30, 72, -20), (30, 162, 22), H); v = relax(v, f, P_, 10)
        v, f = clip(v, f, 93.1-(0 if PP['vestx'] < 22 else 1.4)*ss_np(4, 16, v[:,2])+.3*np.sin(np.arctan2(v[:,0], v[:,2])*3+.7)-.8*ss_np(2,-8,v[:,2])-v[:,1])
        v, f = clip(v, f, np.clip(np.abs(v[:,0])-armedge(v[:,1], v[:,2])-.5, -9, 9)); v, f = clip(v, f, np.clip(v[:,1]-neckline(v[:,0], v[:,2])-.4, -9, 9))
        v, f = biggest(v, f); v, f = tidy(v, f, P_); r = v.copy(); o = obj('g', v, f); w = cloth(o, None, mass=.26, tens=20, bend=.35, expand=.002, frames=60)
    mv = np.abs(w-r).max()
    if not mv < 9: print('UNSTABLE, keeping the undraped shape', mv); w = r.copy()
    np.savez(f'{SHAPE}{which}.npz', v=w, f=f, r=r); print(which, len(v), len(f), 'moved', np.abs(w-r).max(0), time.time()-t0)
