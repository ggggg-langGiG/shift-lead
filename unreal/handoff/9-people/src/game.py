"""Detailed shapes -> game mesh with UVs -> baked textures. Writes work/<who>/low.blend-ready npz + png. Run after the shapes are built.
usage: game.py who texsize"""
import os, sys; os.environ['REST'] = '1'
WHO = os.environ['WHO'] = sys.argv[1]; TEX = int(sys.argv[2]); OUT = os.environ.get('GAMEOUT', f'../work/{WHO}/');       # the name given decides the person, everywhere os.makedirs(OUT, exist_ok=True)
from scene import *
_c = PP['collar']
import time; T0 = time.time()
def log(*a): print(f'[{time.time()-T0:.0f}s]', *a, flush=True)
from arap import arap, start
rng = np.random.default_rng(11)
def dec(v, f, n, w=None, name='d'):
    """collapse to about n triangles; w>1 = keep more detail there"""
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], np.asarray(f).tolist()); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, n/len(f)); m.use_collapse_triangulate = True
    if w is not None:
        g = o.vertex_groups.new(name='w'); q = np.round(np.clip(w, 0, .97), 2)
        for x in np.unique(q): g.add(np.where(q == x)[0].tolist(), float(x), 'REPLACE')
        m.vertex_group = 'w'; m.vertex_group_factor = .012
    for it in range(6 if w is not None else 1):
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); m_ = len(e.loop_triangles)
        if m_ < n*1.05 or it == 5: break
        m.ratio *= (n/m_)**1.3
        if it > 1: m.vertex_group_factor *= .6
    a = np.empty(len(e.vertices)*3); e.vertices.foreach_get('co', a); t = np.empty(len(e.loop_triangles)*3, int); e.loop_triangles.foreach_get('vertices', t)
    bpy.data.objects.remove(o); return a.reshape(-1,3), t.reshape(-1,3)
def dec_zones(v, f, zone, n):
    """one zone at a time, the others locked; n = triangles per zone"""
    for z, k in enumerate(n):
        zt = zone[f].max(1) == z; m = zone == z; ov, oz = v, zone
        me = bpy.data.meshes.new('z'); me.from_pydata(v.tolist(), [], f.tolist()); o = bpy.data.objects.new('z', me); sc.collection.objects.link(o); g = o.vertex_groups.new(name='w'); g.add(np.where(m)[0].tolist(), 1., 'REPLACE'); d = o.modifiers.new('d', 'DECIMATE'); d.use_collapse_triangulate = True; d.vertex_group = 'w'; d.vertex_group_factor = 1e-6; goal = (~zt).sum()+k; d.ratio = goal/len(f)
        for it in range(5):
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); q = len(e.loop_triangles)
            if abs(q-goal) < .06*k: break
            d.ratio = max(.001, d.ratio-(q-goal)/len(f))
        a = np.empty(len(e.vertices)*3); e.vertices.foreach_get('co', a); t = np.empty(len(e.loop_triangles)*3, int); e.loop_triangles.foreach_get('vertices', t); v, f = a.reshape(-1,3), t.reshape(-1,3); zone = oz[cKDTree(ov).query(v)[1]]; bpy.data.objects.remove(o)
    return v, f
def rim(v, f, d, sel=None, even=0):
    """cloth edge turned inwards, so the edge has thickness"""
    b = border(f); n = vnorm(v, f)
    if even:                                             # the fold turns in one direction along the edge, no saw teeth
        for _ in range(even): o = np.zeros_like(n); np.add.at(o, b[:,0], n[b[:,1]]); np.add.at(o, b[:,1], n[b[:,0]]); u = np.unique(b); n[u] = n[u]+o[u]; n[u] /= np.linalg.norm(n[u], axis=1, keepdims=True)+1e-9
    if sel is not None: b = b[sel(v[b].mean(1))]
    u, i = np.unique(b, return_inverse=True); i = i.reshape(-1,2)+len(v); return np.vstack([v, v[u]-n[u]*d]), np.vstack([f, np.c_[b[:,1], b[:,0], i[:,0]], np.c_[b[:,1], i[:,0], i[:,1]]])
def sub(v, f, keep): f = f[keep]; u, i = np.unique(f, return_inverse=True); return v[u], i.reshape(-1,3)
P = {}                                                  # part -> dict(v, f, lab)
# ---- head: scalp raised to the body of the hair
hairo = sc.objects['Hair']; hp = np.empty(len(hairo.data.vertices)*3); hairo.data.vertices.foreach_get('co', hp); hp = un_ = np.c_[hp.reshape(-1,3)[:,0], hp.reshape(-1,3)[:,2], -hp.reshape(-1,3)[:,1]]*100-HO
sm_v, sm_f = hv, hf; T_ = cKDTree(hv); idx = rng.choice(len(hp), 60000); dd, ii_ = T_.query(hp[idx]); hgt_ = ((hp[idx]-hv[ii_])*hn[ii_]).sum(1); TH = cKDTree(hp[idx]-hn[ii_]*hgt_[:,None])
near = dens > .02; H_ = np.zeros(len(hv)); d_, i_ = TH.query(hv[near], k=24); hh = np.where(d_ < 1.3, hgt_[i_], 0); H_[near] = np.clip(np.percentile(hh, 82 if PP['hairstyle'] == 'crop' else 62, axis=1), 0, 2.0 if PP['hairstyle'] == 'crop' else 1.6)*ss_np(.0, .55, dens[near])
nb_ = np.vstack([hf[:,[0,1]], hf[:,[1,2]], hf[:,[2,0]]]); import scipy.sparse as sp
A_ = sp.coo_matrix((np.ones(len(nb_)*2), (np.r_[nb_[:,0],nb_[:,1]], np.r_[nb_[:,1],nb_[:,0]])), shape=(len(hv),)*2).tocsr(); dg = np.asarray(A_.sum(1)).ravel()
for _ in range(140): H_ = .3*H_+.7*(A_@H_/dg)
hs = hv+hn*H_[:,None]; r2 = np.sqrt((X_ := np.abs(hv[:,0])-EX)**2+hv[:,1]**2+(hv[:,2]-EZ)**2)
cav = (r2 < ER+.03)&(hv[:,2] < EZ-.15); kf = ~((hv[hf].mean(1)[:,1] > CAPY(hv[hf].mean(1)[:,2])+1.0) if PP['cap'] else np.zeros(len(hf), bool))&~cav[hf].any(1)&(hv[hf].mean(1)[:,1] > (-20.5 if PP['neckhole'][0] < 1.05 else -23.5))&~((hv[hf].mean(1)[:,1] < -17.2)&(np.abs(hv[hf].mean(1)[:,0]) > 12.5))
fw = np.full(len(hv), .10); qh = np.c_[np.abs(hv[:,0]), hv[:,1:]]
for c, s_, k in (((3.2,0,8),(2.1,1.3,2.5),1.),((0,-6.6,8.8),(2.9,1.5,2.2),.9),((0,-3.6,10),(2.1,1.5,2.5),.8),((7.6,-1,-.8),(1.6,3.2,2.2),.55),((0,-5,8),(6,7,5),.32)): fw = np.maximum(fw, k*np.exp(-np.maximum(0, (((qh-np.array(c))/np.array(s_))**2).sum(1)-.6)))
v0, f0 = sub(np.c_[hs, H_, fw], hf, kf); q_ = np.c_[np.abs(v0[:,0]), v0[:,1:3]]; inb = lambda c, r: ((((q_-np.array(c))/np.array(r))**2).sum(1) < 1)
zn = np.zeros(len(v0), int); zn[(q_[:,2] > 1.8)&(q_[:,1] < 5)&(q_[:,1] > -11.5)] = 1; zn[(q_[:,0] > 6.5)&(np.abs(q_[:,1]+1.2) < 3.2)&(q_[:,2] < 1.2)&(q_[:,2] > -4)] = 2; zn[inb((3.2,.1,8),(2.5,1.8,3))|inb((0,-6.5,8.8),(3.4,1.7,3))|inb((0,-3.4,10),(2.4,2.2,3))] = 3
lv_, lf_ = dec_zones(v0[:,:3], f0, zn, (1050, 800, 420, 1900)); lid = np.zeros(len(lv_), int); ql = np.c_[np.abs(lv_[:,0])-EX, lv_[:,1], lv_[:,2]-EZ]; lid[(np.linalg.norm(ql,axis=1) < 1.95)&(np.abs(ql[:,1]) < 1.0)&(ql[:,2] > 0)] = 9
lv_, lf_ = dec_zones(lv_, lf_, lid, ((4550 if PP['hairstyle'] == 'crop' else 4750)-int((lid[lf_].max(1) == 9).sum()),)); log('lids', int((lid == 9).sum())); P['head'] = [lv_+HO, lf_]; H_low = v0[cKDTree(v0[:,:3]).query(lv_)[1], 3]
log('head', len(lf_))
def lab_head(c):
    q = c-HO; e = (np.abs(q[:,0]) > 6.55)&(q[:,1] < 1.75)&(q[:,1] > -4.1)&(q[:,2] < .9)&(q[:,2] > -3.6); a = np.abs(np.arctan2(q[:,0], q[:,2]-1.0)); fr = (a < 1.15)&(q[:,1] > -11.6+.25*(9-q[:,2]))&(q[:,1] < 6.2)
    return np.where(e, np.where(q[:,0] > 0, 2, 3), np.where(fr, 0, np.where(q[:,1] < -10.5+.2*(8-q[:,2])*(q[:,2] > 2), 4+(q[:,2] < -2.2), 1)))
# ---- arm (left; the right one mirrors it)
kt = (((av[af].mean(1)-WR)@WD) > (-2.9 if PP['gloves'] else -5.0)) if LONG else ((av[af].mean(1)-SH)@AX) > 18.5; a0, f0 = sub(av, af, kt); la = (a0-WR)@HM.T; la = la*np.c_[np.ones(len(la)), np.repeat((1-.14*LONG*ss_np(-1.5,-2.5,la[:,0]))[:,None],2,1)]; a0 = WR+la@HM; w = .22+.6*ss_np(1, 7, la[:,0]); P['arm'] = list(dec(a0, f0, 1350 if LONG else 1700, w)); log('arm', len(P['arm'][1]))
def lab_arm(c):
    l = (c-WR)@HM.T; mid = np.zeros(len(l)); D = np.stack([np.min([segd(l, FG[i,j,:3], FG[i,j+1,:3]) for j in range(3)], 0) for i in range(5)], 1); n_ = D.argmin(1)
    for i in range(4):
        F = FG[i,:,:3]; m = (n_ == i)&(l[:,0] > F[0,0]-.5); mid[m] = np.interp(l[m,0], F[:,0], F[:,2])
    m = (n_ == 4)&(l[:,0] > 2.5)&(D[:,4] < 1.6); F = FG[4,:,:3]; mid[m] = np.interp(l[m,0], F[:,0], F[:,2])
    e = (c-EL); z_ = l[:,2]; return (z_ > mid).astype(int)
from rigdef import segd, weights, covered, BN
# ---- clothes. vest first, so what it hides can be left out
def world(o):
    a = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', a); a = a.reshape(-1,3); return np.c_[a[:,0], a[:,2], -a[:,1]]*100
def tris(o): t = np.empty(len(o.data.polygons)*3, int); o.data.polygons.foreach_get('vertices', t); return t.reshape(-1,3)
def outer(n): o = sc.objects[n]; v = world(o); f = tris(o); N = len(v)//2; k = (f < N).all(1); return v[:N], f[k]          # shell(): first half is the outside
vv, vf = outer('Vest'); vb = cKDTree(vv[np.unique(border(vf))]); ved = vb.query(vv)[0]; VT = cKDTree(vv)
def hidden(c, deep=3.2, near=4.): d, i = VT.query(c); return (d < near)&(ved[i] > deep)
def even_edge(v, f, n, sharp=False):                    # the cut edge of the vest runs smooth; what lies next to it moves along
    b = border(f); N = len(v); A = sp.coo_matrix((np.ones(2*len(b)), (np.r_[b[:,0],b[:,1]], np.r_[b[:,1],b[:,0]])), (N,N)).tocsr(); u = np.unique(b); A = sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A; p = v.copy()
    if sharp:                                            # only the corners that turn hard
        nb = {}; [(nb.setdefault(i, []).append(j), nb.setdefault(j, []).append(i)) for i, j in b.tolist()]
        for _ in range(n):
            for i, q in nb.items():
                if len(q) == 2 and (p[q[0]]-p[i])@(p[q[1]]-p[i]) > -.5*np.linalg.norm(p[q[0]]-p[i])*np.linalg.norm(p[q[1]]-p[i]): p[i] = .5*p[i]+.25*(p[q[0]]+p[q[1]])
        return p
    for k in range(n): d = (A@p-p)[u]; p[u] += (.5 if k%2 == 0 else -.52)*d
    dd, ii = cKDTree(v[u]).query(v); return v+(p[u]-v[u])[ii]*ss_np(4., 0., dd)[:,None]
x_, y_ = dec((even_edge(vv, vf, 40) if WHO == 'driver' else vv)+vnorm(vv, vf)*.10, vf, 1850 if PP['vestx'] < 22 else 1640); x_ = even_edge(x_, y_, 12, True) if WHO == 'driver' else x_; P['vest'] = list(rim(x_, y_, .55, even=6 if WHO == 'driver' else 0)); NVEST = len(x_)
tv, tf = outer('Tee'); k = ~covered(tv[tf].mean(1), 'tee', vv, ved); x_, y_ = sub(tv, tf, k); x_, y_ = dec(x_+vnorm(x_, y_)*.05, y_, (1750 if PP['cloth'] > 1.2 else 2150) if LONG else 1500); P['tee'] = list(rim(x_, y_, .5, lambda c: (np.abs(c[:,0]) > 25)|((c[:,1] > 146)&(not _c))))
jv, jf = outer('Jeans'); k = ~covered(jv[jf].mean(1), 'jeans', vv, ved); x_, y_ = sub(jv, jf, k); x_, y_ = dec(x_+vnorm(x_, y_)*.04, y_, 2250 if PP['vestx'] < 22 else 1900); P['jeans'] = list(rim(x_, y_, .6, lambda c: c[:,1] < 30))
sl = lambda y: np.interp(y, [80,100,125,150], [-1.2,.2,-1.0,-3.0])
lab_vest = lambda c: (c[:,2] > sl(c[:,1])).astype(int)
def lab_tee(c): s = np.abs(c[:,0]) > 19.5-.12*(c[:,1]-130)+.35*(PP['vestx']-21.5); u = np.c_[np.abs(c[:,0]), c[:,1:]]-SH; return (c[:,2] > np.where(s, np.interp(np.abs(c[:,0]), [17.6,34.8,47.6], [-3.0,-3.9,2.2]) if LONG else -3.1+.02*(u@AX), sl(c[:,1]))).astype(int)+2*(s*(1+(c[:,0] > 0)))
def lab_jeans(c): return (c[:,2] > np.interp(c[:,1], [4,20,50,87,100], [-1.2,-2.2,.6,-.6,-.4])).astype(int)+2*(c[:,0] > 0)
# ---- boot (left)
D = np.load(SHAPE+'boot.npz'); up_v = place(uv, 1); k = uv[uf].mean(1)[:,1] < 13.5; x_, y_ = sub(up_v, uf, k); k = x_[y_].mean(1)[:,1] > 2.75; x_, y_ = sub(x_, y_, k); b1 = dec(x_, y_, 640); s1 = dec(place(D['sv'], 1), D['sf'], 420)
P['boot'] = [np.vstack([b1[0], s1[0]]), np.vstack([b1[1], s1[1]+len(b1[0])])]; NB = len(b1[1])
# ---- watch, radio: joined small pieces
def join(names, n):
    V, F, k = [], [], 0
    for nm, q in zip(names, n):
        for o in [o for o in sc.objects if o.name.split('.')[0] == nm]:
            v, f = world(o), tris(o); v, f = dec(v, f, q) if len(f) > q else (v, f); V.append(v); F.append(f+k); k += len(v)
    return [np.vstack(V), np.vstack(F)]
if 'watch' in PP['extras']: P['watch'] = join(['WatchStrap','WatchCase'], [240, 90])
if _c: x_ = collar_grid(37 if PP['vestx'] < 22 else 33, 1); P['collar'] = [x_[0]+vnorm(x_[0], x_[1])*0, x_[1]]
if PP['cap']:
    x_, y_ = outer('Cap'); x_, y_ = dec(x_, y_, 460); x_, y_ = rim(x_, y_, .7); a_ = visor(19, 5, .1); q_, z_ = shell(a_[0], a_[1], .28); P['cap'] = [np.vstack([x_, q_+HO]), np.vstack([y_, z_+len(x_)])]
if 'radio' in PP['extras']: P['radio'] = join(['Radio','RadioAntenna','RadioKnob'], [110, 44, 36])
for k, (v, f) in P.items(): log(k, len(f))
# ================= UV
def low(name, v, f, lab):
    me = bpy.data.meshes.new('low_'+name); me.from_pydata(bl(v).tolist(), [], f.tolist()); me.shade_smooth(); o = bpy.data.objects.new('low_'+name, me); sc.collection.objects.link(o); me.uv_layers.new(name='UVMap')
    ek = {}
    for i, t in enumerate(f):
        for a, b in ((0,1),(1,2),(2,0)): ek.setdefault((min(t[a],t[b]), max(t[a],t[b])), []).append(i)
    for e in me.edges:
        q = ek.get(tuple(sorted(e.vertices)), []); e.use_seam = bool(len(q) != 2 or lab[q[0]] != lab[q[1]])
    return o
def smoothlab(f, lab, it=3):                            # no ragged chart borders
    ek = {}
    for i, t in enumerate(f):
        for a, b in ((0,1),(1,2),(2,0)): ek.setdefault((min(t[a],t[b]), max(t[a],t[b])), []).append(i)
    nb = [[] for _ in f]
    for q in ek.values():
        if len(q) == 2: nb[q[0]].append(q[1]); nb[q[1]].append(q[0])
    lab = lab.copy()
    for _ in range(it):
        for i, n in enumerate(nb):
            u, c = np.unique(lab[n], return_counts=True) if n else ([], [])
            if len(n) and c.max() >= 2 and u[c.argmax()] != lab[i]: lab[i] = u[c.argmax()]
    return lab
LAB = {'head': lab_head, 'arm': lab_arm, 'vest': lab_vest, 'tee': lab_tee, 'jeans': lab_jeans}
def ops(o, fn):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); fn(); bpy.ops.object.mode_set(mode='OBJECT')
LO = {}
for k, (v, f) in P.items():
    c = v[f].mean(1)
    if k == 'head':
        lab = smoothlab(f, lab_head(c), 6); o = low(k, v, f, lab); u = np.zeros((len(f),3,2))
        for l in np.unique(lab):
            m = lab == l; vi, fi = sub(v, f, m); r, bad = arap(vi, fi, start(l, vi-HO)); u[m] = r[fi]; log('chart', l, m.sum(), 'flipped %.3f'%bad)
            u[m] += [200*l, 0]
        o.data.uv_layers[0].data.foreach_set('uv', (u*.001).astype(np.float32).ravel()); HLAB = lab
    elif k in LAB: lab = smoothlab(f, LAB[k](c)); o = low(k, v, f, lab); ops(o, lambda: bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.002))
    elif k == 'collar': o = low(k, v, f, np.zeros(len(f), int)); ops(o, lambda: bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.002))
    elif k == 'boot':
        q = c-np.array([AN[0],0,AN[2]]); lab = np.zeros(len(f), int); lab[:NB] = (rodr(q[:NB], L(0,0,0), L(0,1,0), np.full(NB, -.10))[:,0] > .1).astype(int); n = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); n /= np.linalg.norm(n,axis=1,keepdims=True)+1e-9
        lab[NB:] = np.where(n[NB:,1] < -.75, 3, np.where(n[NB:,1] > .8, 4, np.where(q[NB:,0]-.10*q[NB:,2] > .1, 5, 6))); o = low(k, v, f, lab); ops(o, lambda: bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.002))
    else: o = low(k, v, f, np.zeros(len(f), int)); ops(o, lambda: bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.002))
    LO[k] = o
    # every chart to true size, then a share of the picture by how closely it is looked at
def uvof(o): a = np.empty(len(o.data.loops)*2); o.data.uv_layers[0].data.foreach_get('uv', a); return a.reshape(-1,3,2)
def setuv(o, u): o.data.uv_layers[0].data.foreach_set('uv', u.astype(np.float32).ravel())
def islands(u, f):                                      # triangles joined where they share an edge with the same uv
    ek = {}; par = list(range(len(f)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i, t in enumerate(f):
        for a in range(3):
            b = (a+1)%3; p, q = (t[a], *np.round(u[i,a],5)), (t[b], *np.round(u[i,b],5)); k = (p, q) if p < q else (q, p)
            if k in ek: par[root(i)] = root(ek[k])
            else: ek[k] = i
    return np.array([root(i) for i in range(len(f))])
SC = {'head': lambda l, c: {0: 1.0, 1: .50, 2: .95, 3: .95, 4: .50, 5: .50}[l], 'arm': lambda l, c: 1.25, 'vest': lambda l, c: .85, 'tee': lambda l, c: .62, 'jeans': lambda l, c: .62, 'boot': lambda l, c: {0:.85,1:.85,3:.35,4:.6,5:.8,6:.8}.get(l,.8), 'collar': lambda l, c: .8, 'cap': lambda l, c: .8, 'watch': lambda l, c: 1.5, 'radio': lambda l, c: 1.1}
for k, o in LO.items():
    v, f = P[k]; u = uvof(o); isl = islands(u, f); c = v[f].mean(1); lab = HLAB if k == 'head' else smoothlab(f, LAB[k](c)) if k in LAB else (lab_b if False else np.zeros(len(f), int))
    a3 = np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]), axis=1); a2 = np.abs(np.cross(u[:,1]-u[:,0], u[:,2]-u[:,0])) if False else np.abs((u[:,1,0]-u[:,0,0])*(u[:,2,1]-u[:,0,1])-(u[:,1,1]-u[:,0,1])*(u[:,2,0]-u[:,0,0]))
    for i in np.unique(isl):
        m = isl == i; s_ = math.sqrt(a3[m].sum()/max(a2[m].sum(), 1e-12))*.01; l = int(np.bincount(lab[m]).argmax()); s_ *= SC[k](l, c[m].mean(0)) if k != 'boot' else (.45 if np.abs(np.cross(v[f[m][:,1]]-v[f[m][:,0]], v[f[m][:,2]]-v[f[m][:,0]]).sum(0)/a3[m].sum())[1] > .8 else .85); u[m] = (u[m]-u[m].mean((0,1)))*s_
    setuv(o, u)
def pack(objs, box):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.006, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    for o in objs: u = uvof(o); setuv(o, u*box)
pack([LO['head']], .78); pack([LO[k] for k in P if k != 'head'], 1.); log('uv')
if os.environ.get('UVONLY'): np.savez(OUT+'low.npz', **{f'{k}_{n}': x for k in P for n, x in zip('v f uv'.split(), (P[k][0], P[k][1], uvof(LO[k])))}, head_h=H_low, vest_n=NVEST); sys.exit()
# ================= bake
grp = {'collar': ('Collar','CollarStitch'), 'cap': ('Cap','CapVisor','CapStitch','CapButton'), 'head': ('Head','Hair','Brows','Beard'), 'arm': ('Arm',), 'vest': ('Vest','VestPocket','VestPocketHem','VestBinding','VestStitch','VestTrim','VestTape','ZipTape','ZipTeeth','ZipPull','ZipSlider'), 'tee': ('TeeButton','TeeZip','TeeCuff','TeeFront','Tee','TeeCollar','TeeStitch'), 'jeans': ('Jeans','JeansHem','JeansPocket','JeansStitch'), 'boot': ('Boot','Sole','Lace','BootStitch'), 'watch': ('WatchStrap','WatchCase','WatchFace','WatchHand'), 'radio': ('Radio','RadioFace','RadioGrille','RadioAntenna','RadioKnob','RadioClip')}
ALLH = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('low_')]
for o in ALLH:
    if o.name.split('.')[0] in ('Plane','Lashes') or o.data.materials[0].name in ('Floor','Wall'): o.hide_render = True
HR = {o.name: o.hide_render for o in ALLH}
def left(o): return o.data.vertices[0].co.x > 0
sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.render.bake.use_selected_to_active = True; sc.render.bake.margin = max(4, TEX//170); sc.render.bake.use_clear = False; sc.render.bake.normal_g = 'POS_Y'
CAGE = {'collar': .16, 'cap': .40, 'head': .42 if PP['beardhair'] else .30, 'arm': .22, 'vest': .75, 'tee': .4, 'jeans': .45, 'boot': .45, 'watch': .25, 'radio': .35}
mats = {m: m.node_tree for m in bpy.data.materials if m.node_tree}
def emit(sock):                                          # show one input of every material as light, so it bakes exactly
    for m, nt in mats.items():
        b = nt.nodes.get('Principled BSDF'); out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not b: continue
        e = nt.nodes.get('EMITBAKE') or nt.nodes.new('ShaderNodeEmission'); e.name = 'EMITBAKE'; i = b.inputs[sock]
        for l in list(e.inputs[0].links): nt.links.remove(l)
        if i.is_linked: nt.links.new(i.links[0].from_socket, e.inputs[0])
        else: x = i.default_value; e.inputs[0].default_value = tuple(x) if hasattr(x, '__len__') else (x, x, x, 1)
        nt.links.new(e.outputs[0], out.inputs[0])
def restore():
    for m, nt in mats.items():
        b = nt.nodes.get('Principled BSDF'); out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if b: nt.links.new(b.outputs[0], out.inputs[0])
lm = bpy.data.materials.new('low'); lm.use_nodes = True; ti = lm.node_tree.nodes.new('ShaderNodeTexImage'); lm.node_tree.nodes.active = ti
cages = {}
for k, o in LO.items():
    o.data.materials.append(lm); v, f = P[k]; n = vnorm(v, f); d = np.full(len(v), CAGE[k])
    if k == 'head': d += .75*np.clip(H_low/.6, 0, 1)
    c = low(k+'_cage', v+n*d[:,None], f, np.zeros(len(f), int)); c.hide_render = True; cages[k] = c; o.hide_render = True
IM = {}
for at, keys in (('head', ['head']), ('body', [k for k in P if k != 'head'])):
    for mp in ('color','normal','rough','ao'):
        im = bpy.data.images.new(f'{at}_{mp}', TEX, TEX, alpha=True, float_buffer=(mp == 'color')); im.colorspace_settings.name = 'Non-Color' if mp != 'color' else 'Linear Rec.709'; im.generated_color = (0,0,0,0); IM[at, mp] = im
def bake(kind, mp, smp=1):
    sc.cycles.samples = smp
    for k, o in LO.items():
        at = 'head' if k == 'head' else 'body'; ti.image = IM[at, mp]; hi = [h for h in ALLH if h.name.split('.')[0] in grp[k] and (k not in ('arm','boot') or left(h))]
        for q in LO.values(): q.hide_render = q is not o
        for h in ALLH: h.hide_render = (h not in hi) if kind != 'AO' else (HR[h.name] or h.name.startswith('Eye') or (k == 'arm' and h.name.startswith(('Watch','ArmHair'))) or (k != 'head' and h.name.startswith(('Hair','Brows','Beard'))))
        bpy.ops.object.select_all(action='DESELECT')
        for h in hi: h.select_set(True)
        o.select_set(True); bpy.context.view_layer.objects.active = o; sc.render.bake.use_cage = True; sc.render.bake.cage_object = cages[k]; sc.render.bake.cage_extrusion = 0
        cages[k].hide_render = False; bpy.ops.object.bake(type=kind); cages[k].hide_render = True
    log('baked', mp)
bake('NORMAL', 'normal', 3); bake('AO', 'ao', 16); emit('Base Color'); bake('EMIT', 'color', 3); emit('Roughness'); bake('EMIT', 'rough', 2); restore()
from PIL import Image as PI
def arr(im): a = np.empty(TEX*TEX*4, np.float32); im.pixels.foreach_get(a); return a.reshape(TEX,TEX,4)[::-1]
A = {k: arr(i) for k, i in IM.items()}; np.savez(OUT+'maps.npz', **{f'{a}_{b}': x.astype(np.float16) for (a, b), x in A.items()})
np.savez(OUT+'low.npz', **{f'{k}_v': P[k][0] for k in P}, **{f'{k}_f': P[k][1] for k in P}, **{f'{k}_uv': uvof(LO[k]) for k in P}, head_h=H_low, vest_n=NVEST)
np.savez(OUT+'hairfield.npz', color=HAIR, H=H_[T_.query(HF['p'])[1]], **HF)
log('done')
