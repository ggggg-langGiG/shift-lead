"""Assemble the shift lead and render. scene.py out.jpg|dir views px samples"""
import sys, os; sys.path.append('../pylib')
from garments import *
from head import head_sdf, lid_u, lid_l, EX, EZ, ER, lipmask, LIPY, NOSTRIL, WCREASE
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
import bpy
from mathutils import Vector
rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
L = lambda *a: np.array(a, float)
# ---------- helpers
def vnorm(v, f):
    n = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); o = np.zeros_like(v)
    for i in range(3): np.add.at(o, f[:,i], n)
    return o/(np.linalg.norm(o, axis=1, keepdims=True)+1e-12)
_N = rng.random((64,64,64))
def noise(p, s, o=3):
    r = 0; a = 1; t = 0
    for i in range(o):
        r = r+a*map_coordinates(_N, (p*s*2**i+i*11.3).T, order=1, mode='grid-wrap'); t += a; a *= .5
    return (r/t-.5)*2
def G2(p, c, s): return np.exp(-(((p-np.array(c))/np.array(s))**2).sum(1))
def pose(p):
    if os.environ.get("REST"): return p.copy()
    """arms down from the A-pose, elbows a little bent, chin a touch turned"""
    p = p.copy(); X = np.abs(p[:,0]); sg = np.where(p[:,0] < 0, -1., 1.); q = np.c_[X, p[:,1:]]
    def sd(q, a, b):
        u = b-a; t = np.clip(((q-a)@u)/(u@u), 0, 1); return np.linalg.norm(q-a-t[:,None]*u, axis=1)
    dA = np.maximum(np.minimum(sd(q, SH, EL), sd(q, EL, WR+HD*12))-4.5, 0)+.05; dT = np.maximum(X-13, 0)
    w = ss_np(.25, .75, dT/(dT+dA))
    # elbow
    we = ss_np(-4, 4, (q-EL)@AX)*(w > .5)
    th = np.where(sg > 0, .20, .10)*we; ax = nrm(np.cross(AX, L(0,0,1)))*1.0
    q = rodr(q, EL, ax, th)
    q = rodr(q, SH, L(0,0,1), -w*math.radians(29.5)); q = rodr(q, SH, L(1,0,0), -w*np.where(sg > 0, .02, -.05))
    p = np.c_[q[:,0]*sg, q[:,1:]]
    # head turned slightly
    y = p[:,1]; p = rodr(p, L(0,118,0), L(0,0,1), -ss_np(104, 146, y)*.036)
    p[:,0] -= 2.9*np.exp(-((y-95)/38)**2); p[:,1] -= 1.3*ss_np(-10, 16, p[:,0])*np.exp(-((y-88)/16)**2); p[:,2] += 4.0*np.exp(-((y-50)/19)**2)*ss_np(0, 4, p[:,0]); p[:,2] += .9*np.exp(-((y-108)/18)**2)
    wh = ss_np(150, 163, p[:,1])*(np.abs(p[:,0]) < 14); p = rodr(p, L(0,150,-1.5), L(0,1,0), wh*.07); p = rodr(p, L(0,150,-1.5), L(0,0,1), wh*.026)
    return p
def rodr(p, c, ax, th):
    d = p-c; c_, s_ = np.cos(th)[:,None], np.sin(th)[:,None]
    return c+d*c_+np.cross(np.broadcast_to(ax, d.shape), d)*s_+ax*(d@ax)[:,None]*(1-c_)
def bl(v): return np.c_[v[:,0], -v[:,2], v[:,1]]*.01
def srgb(h): return tuple((((int(h[i:i+2],16)/255)+.055)/1.055)**2.4 for i in (0,2,4))
NT = []
def mk(name, v, f, mat, col=None, attr={}, smooth=True, posed=True):
    me = bpy.data.meshes.new(name); w = pose(v) if posed else v
    f = np.asarray(f); NT.append((name, len(f)))
    me.from_pydata(bl(w).tolist(), [], f.tolist())
    if smooth: me.shade_smooth()
    if col is not None:
        a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[col, np.ones(len(v))].astype(np.float32).ravel())
    for k, x in attr.items():
        a = me.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', x.astype(np.float32))
    a = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', v.astype(np.float32).ravel())
    me.materials.append(mat); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def subdiv(v, f, lv):
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], f.tolist()); o = bpy.data.objects.new('t', me); sc.collection.objects.link(o)
    m = o.modifiers.new('s', 'SUBSURF'); m.levels = lv; m.render_levels = lv
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); a = np.empty(len(e.vertices)*3); e.vertices.foreach_get('co', a)
    e.calc_loop_triangles(); t = np.empty(len(e.loop_triangles)*3, int); e.loop_triangles.foreach_get('vertices', t)
    bpy.data.objects.remove(o); return a.reshape(-1,3), t.reshape(-1,3)
def border(f):
    e = np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]); k = np.sort(e, 1); u, i, c = np.unique(k, axis=0, return_index=True, return_counts=True)
    return e[i[c == 1]]
def shell(v, f, t):
    """cloth thickness: inner copy + rim"""
    n = vnorm(v, f); b = border(f); N = len(v)
    return np.vstack([v, v-n*t]), np.vstack([f, f[:, ::-1]+N, np.c_[b[:,1], b[:,0], b[:,0]+N], np.c_[b[:,1], b[:,0]+N, b[:,1]+N]])
def clipm(v, r, f, g):
    """clip a garment and its rest positions together"""
    k = np.c_[v, r]; k, f = clip(k, f, g); return k[:,:3], k[:,3:], f
def patch(v, r, f, gs, off, t):
    """sewn-on piece: region where every g(rest)<0, lifted off the cloth"""
    n = vnorm(v, f); k = np.c_[v+n*off, r]
    for g in gs: k, f = clip(k, f, g(k[:,3:]))
    V, F = shell(k[:,:3], f, t); return V, np.vstack([k[:,3:]]*2), F
def iso(v, r, f, g, lift=.03, w=.045, dash=None):
    """thread along g(rest)=0: flat little ribbons"""
    s = g(r); n = vnorm(v, f); A = []; B = []; Ns = []
    m = (s[f] < 0).sum(1); T = f[(m == 1) | (m == 2)]
    for t in T:
        q = []
        for i in range(3):
            a, b = t[i], t[(i+1)%3]
            if (s[a] < 0) != (s[b] < 0): z = s[a]/(s[a]-s[b]); q.append(v[a]+(v[b]-v[a])*z)
        A.append(q[0]); B.append(q[1]); Ns.append(n[t].mean(0))
    if not A: return np.zeros((0,3)), np.zeros((0,3), int)
    A, B, Ns = map(np.array, (A, B, Ns)); d = B-A; l = np.linalg.norm(d, axis=1); k = l > .01; A, B, Ns, d = A[k], B[k], Ns[k], d[k]
    if dash:
        c = (A+B)/2; k = noise(c, .0+1/dash, 1) > -.55; A, B, Ns, d = A[k], B[k], Ns[k], d[k]
    sd = np.cross(Ns, d); sd /= np.linalg.norm(sd, axis=1, keepdims=True); o = Ns*lift; N = len(A)
    V = np.vstack([A+sd*w, A-sd*w, B-sd*w, B+sd*w, ])+np.vstack([o]*4); i = np.arange(N)
    V = np.vstack([V, A+o*2.2, B+o*2.2]); j = lambda q: i+N*q
    return V, np.vstack([np.c_[j(0),j(4),j(5)], np.c_[j(0),j(5),j(3)], np.c_[j(4),j(1),j(2)], np.c_[j(4),j(2),j(5)]])
def tubem(P, rad, k=8, flat=1):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    u = nrm(np.cross(T[0], L(.13,.9,.31))); V = []
    for p, t in zip(P, T):
        u = nrm(u-t*(u@t)); w = np.cross(t, u); a = np.arange(k)*2*math.pi/k
        V.append(p+rad*(np.cos(a)[:,None]*u+flat*np.sin(a)[:,None]*w))
    n = len(P); V = np.vstack(V+[P[:1], P[-1:]]); F = []
    for i in range(n-1):
        for j in range(k):
            a, b = i*k+j, i*k+(j+1)%k; F += [(a, b, b+k), (a, b+k, a+k)]
    for j in range(k): F += [(n*k, (j+1)%k, j), (n*k+1, (n-1)*k+j, (n-1)*k+(j+1)%k)]
    return V, np.array(F)
def strips(root, d, n, ln, wd, lift, bend, seg=4):
    """hair: tapered curved ribbons. d = lay direction, n = scalp normal"""
    N = len(root); sd = np.cross(d, n); sd /= np.linalg.norm(sd, axis=1, keepdims=True)+1e-9; V = []; c = root.copy(); ang = lift.copy()
    st = (ln/seg)[:,None]
    for i in range(seg+1):
        w = (wd*[1, 1, .85, .6, .3, .1][min(5, int(round(i*5/seg)))])[:,None]*.5
        V += [c-sd*w, c+sd*w]; c = c+(d*np.cos(ang)[:,None]+n*np.sin(ang)[:,None])*st; ang = ang-bend/seg
    V = np.stack(V, 1).reshape(-1, 3); b = np.arange(N)[:,None]*(2*seg+2); F = []
    for i in range(seg): q = 2*i; F += [b+[[q, q+1, q+3]], b+[[q, q+3, q+2]]]
    return V, np.vstack(F)
def box(c, s, R=np.eye(3), bev=.15):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=s, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=3, affect='EDGES'); bmesh.ops.triangulate(bm, faces=bm.faces)
    v = np.array([x.co[:] for x in bm.verts]); bm.verts.index_update(); f = np.array([[q.index for q in x.verts] for x in bm.faces]); bm.free(); return v@R.T+c, f
# ---------- materials
def mat(name, base=None, rough=.6, metal=0, bump=(), var=0, spec=.5, dots=False, back=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; K = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec
    if base is None:
        a = N.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; src = a.outputs[0]
    else:
        a = N.new('ShaderNodeRGB'); a.outputs[0].default_value = (*base, 1); src = a.outputs[0]
    r = N.new('ShaderNodeAttribute'); r.attribute_name = 'rest'; vec = r.outputs['Vector']
    def nz(scale, det=2, st=None):
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = det
        if st:
            mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; K.new(vec, mp.inputs[0]); K.new(mp.outputs[0], t.inputs['Vector'])
        else: K.new(vec, t.inputs['Vector'])
        return t.outputs[0]
    if var:
        t = nz(*var[:2], *(var[3:] or ())); mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .25; mr.inputs['From Max'].default_value = .75
        mr.inputs['To Min'].default_value = 1-var[2]; mr.inputs['To Max'].default_value = 1+var[2]; K.new(t, mr.inputs[0])
        mx = N.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'; K.new(src, mx.inputs[0]); K.new(mr.outputs[0], mx.inputs['Scale']); src = mx.outputs[0]
    if dots:
        t = N.new('ShaderNodeTexVoronoi'); t.inputs['Scale'].default_value = 15; K.new(vec, t.inputs['Vector'])
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'beard'
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .18; mr.inputs['From Max'].default_value = .42; mr.inputs['To Min'].default_value = 1; mr.inputs['To Max'].default_value = 0; K.new(t.outputs['Distance'], mr.inputs[0])
        ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = .72; K.new(mr.outputs[0], m2.inputs[0]); K.new(m2.outputs[0], ml.inputs[0]); K.new(at.outputs['Fac'], ml.inputs[1])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; K.new(ml.outputs[0], mx.inputs[0]); K.new(src, mx.inputs[6]); mx.inputs[7].default_value = (.045,.03,.024,1); src = mx.outputs[2]
    K.new(src, b.inputs['Base Color']); nrmo = None
    for sc_, st, dist, *an in bump:
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = st; bp.inputs['Distance'].default_value = dist; K.new(nz(sc_, 3, *(an or [])), bp.inputs['Height'])
        if nrmo: K.new(nrmo, bp.inputs['Normal'])
        nrmo = bp.outputs[0]
    if nrmo: K.new(nrmo, b.inputs['Normal'])
    return m
M_skin = mat('Skin', None, .52, bump=((6,.45,.0007),(1.6,.22,.0012)), var=(2.4,5,.10), spec=.42, dots=True)
M_eye = mat('Eye', None, .06, spec=.6); M_hair = mat('Hair', None, .80, spec=.14); M_lash = mat('Lash', (.012,.009,.008), .6)
M_tee = mat('CottonTee', (.115,.135,.165), .92, bump=((9,.25,.0006),), var=(7,3,.22), spec=.2); M_teeb = mat('CottonTeeRib', (.095,.112,.14), .92, bump=((9,.4,.0008,(3,.4,3)),), spec=.2)
M_vest = mat('HiVisOrange', (.86,.135,.012), .72, bump=((8,.25,.0006),), var=(.35,3,.07), spec=.25)
M_lime = mat('TrimLime', (.52,.66,.03), .7, spec=.25); M_refl = mat('ReflectiveTape', (.52,.53,.54), .58, .12, bump=((7,.12,.0004),), var=(.5,3,.06))
M_bind = mat('Binding', (.70,.10,.010), .75, spec=.25); M_black = mat('BlackPlastic', (.016,.016,.018), .42); M_zip = mat('ZipTape', (.03,.03,.033), .75); M_metal = mat('Metal', (.55,.54,.52), .3, 1)
M_jean = mat('Denim', None, .88, bump=((7,.35,.0008,(1,.25,1)),), var=(4,4,.20,(1,.22,1)), spec=.2); M_thr = mat('ThreadGold', (.36,.19,.055), .7)
M_thr2 = mat('ThreadGrey', (.17,.19,.22), .8); M_thr3 = mat('ThreadOrange', (.55,.09,.01), .8); M_boot = mat('BootLeather', None, .5, bump=((4.5,.3,.0009),(1.1,.15,.002)), var=(1.2,4,.16))
M_sole = mat('BootSole', (.030,.026,.022), .7, bump=((2,.15,.001),)); M_lace = mat('Lace', (.12,.075,.03), .8, bump=((9,.4,.0008),)); M_badge = mat('Badge', (.8,.8,.78), .3)

# ---------- head
D = np.load('../work/head.npz'); hv, hf = D['v'], D['f']; hn = vnorm(hv, hf); X = np.abs(hv[:,0]); S1 = L(1,1,1)
def paint_skin(p, base): 
    c = np.tile(L(*base), (len(p),1)); m = noise(p, .22, 3)[:,None]; c *= 1+.10*m; c *= 1+noise(p, .9, 2)[:,None]*L(.03,.06,.07); return c
SKIN = L(.50,.295,.205)
hc = paint_skin(hv, SKIN); q = np.c_[X, hv[:,1:]]
red = .85*G2(q,(4.2,-3.0,7.5),(2.2,1.9,3)) + .9*G2(q,(.2,-3.4,10.8),(1.5,1.3,1.6)) + .5*G2(q,(0,-10,9),(2,1.3,2)) + .9*ss_np(6.9,7.8,X)*.7*(hv[:,1] > -5)*(hv[:,1] < 3)*(hv[:,2] < 2.2) + .35*G2(q,(3.2,-.9,8.2),(1.7,.6,1.6))
hc *= 1-red[:,None]*L(.04,.17,.18)
hc *= 1-G2(q,(2.2,-1.0,8.3),(1.3,.7,1.6))[:,None]*L(.17,.20,.13)            # under the eyes
hc *= 1-.10*G2(q,(3.2,.9,8.2),(1.7,.5,1.6))[:,None]*L(1,1.3,1)
hc *= 1+.05*G2(q,(0,5,9),(4,2.5,3))[:,None]
lp = np.minimum(np.array([0.]), 0)
from sdf import tube
def tdist(P, T): return np.array([tube(*x, T) for x in P])
mk_ = (hv[:,1] < -5.4) & (hv[:,1] > -8.4) & (X < 3.2) & (hv[:,2] > 6); lipm = np.zeros(len(hv)); ii = np.where(mk_)[0]
lipm[ii] = [lipmask(a, b-LIPY) for a, b in q[ii][:,:2]]
lc_ = L(.80,.62,.60)*(1+.12*noise(hv*[3,.6,1], .9, 2)[:,None]); hc = hc*(1-.78*lipm[:,None])+.78*lipm[:,None]*hc*lc_
sl = .6*np.exp(-((hv[:,1]-LIPY+6.90)/.07)**2)*(X < 2.5)*(hv[:,2] > 8); hc *= 1-.55*sl[:,None]
nn_ = np.where((np.abs(hv[:,1]+3.9) < 1.2)&(X < 2.3)&(hv[:,2] > 8.4))[0]; nd = tdist(q[nn_], NOSTRIL); hc[nn_] *= (1-.90*ss_np(.10, -.02, nd)*ss_np(-3.6, -3.95, hv[nn_,1]))[:,None]; hc[nn_] *= 1-(.14*np.exp(-(tdist(q[nn_], WCREASE)/.18)**2))[:,None]*L(.6,1,1)
# beard field and stubble
bz = hv[:,2]; line = -2.6-.42*np.clip(bz-2, 0, 9)*1.05                       # upper edge from the ear to the mouth corner
be = ss_np(1.1, -2.4, hv[:,1]-line+.7*noise(hv, .45, 2))*ss_np(-.4, .8, bz-.3)
mou = np.exp(-(X/3.1)**6)*ss_np(-4.55, -5.0, hv[:,1])*ss_np(5.6, 7.4, bz); mou *= .8; be = np.maximum(be*(1-np.exp(-((X/2.9)**4))*(hv[:,1] > -4.7)), mou)
be *= ss_np(-14.2, -11.0, hv[:,1])*(1-lipm)*(1-.55*G2(q,(0,-8.2,9.6),(.0+1.0,.5,2)*1 if False else (3.4,.3,2)))
be = np.clip(be*(.86+.35*noise(hv, .5, 2)), 0, 1)
hc *= 1-be[:,None]*L(.33,.27,.21)
# scalp
def hairline(p):
    """>0 where hair grows. p on the head, own right/left folded"""
    X, y, z = np.abs(p[:,0]), p[:,1], p[:,2]
    front = 6.75+1.25*np.exp(-((X-4.0-.2*np.sign(p[:,0]))/1.35)**2)-.30*np.exp(-((p[:,0]-.4)/1.5)**2)-.62*np.clip(X-5.2, 0, 9)**1.25       # recession, then down to the temple
    side = np.interp(z, [-9,-6,-4.3,-3.2,-2.2,.6], [-5.6,-5.4,-4.7,-1.6,1.2,1.7])
    burn = np.minimum(y+2.0, (2.75+.20*np.clip(y, -2, 7)-z)*1.1)
    a = np.where(z > .6, np.maximum(y-front, burn), y-side)
    return a+.55*noise(p, 1.1, 2)+.5*noise(p+31, .32, 1)
hl = hairline(hv); dens = ss_np(-.4, 1.3, hl)*(hv[:,1] > -6.5)*(1-(X > 7.05)*(hv[:,2] > -2.4)*(hv[:,2] < 1.5)*(hv[:,1] < 1.4))
HAIR = L(.052,.033,.020); fade = .52+.36*ss_np(-5, 3.5, hv[:,1]+1.0*noise(hv, .4, 1)); hc = hc*(1-(fade*dens)[:,None])+(fade*dens)[:,None]*HAIR*1.2
brow = lambda t: np.c_[1.15+4.1*t, 1.56+.27*np.sin(np.clip(t,0,1)**1.1*2.4)+.02*t]
bt = np.clip((X-1.15)/4.1, 0, 1); by = brow(bt)[:,1]; bw = .40*(1-.5*bt)
browm = np.exp(-((hv[:,1]-by)/bw)**2)*ss_np(.9, 2.3, X)*ss_np(5.75, 4.9, X)*(hv[:,2] > 5); hc *= 1-(.34*browm*np.clip(.8+.8*noise(hv+17,1.3,2),0,1.2))[:,None]
# fine skin lines, geometry
ln = .030*np.exp(-((hv[:,1]-3.9-.10*np.cos(X*.9))/.10)**2)*ss_np(4.6,2.5,X)+.026*np.exp(-((hv[:,1]-4.9-.12*np.cos(X*.8+.4))/.10)**2)*ss_np(4.2,2,X)+.02*np.exp(-((hv[:,1]-5.75+.1*np.cos(X))/.1)**2)*ss_np(3.6,1.5,X)
cr = np.zeros(len(hv))
for a, k in ((.35,.3),(.0,.0),(-.38,-.35)):
    cr += .030*np.exp(-((hv[:,1]-a-k*(X-4.95))/.07)**2)*ss_np(4.95,5.25,X)*ss_np(6.4,5.6,X)
hv2 = hv-hn*((ln*(hv[:,2] > 6)+cr*(hv[:,2] > 3.5))[:,None])
keep = hv[:,1] > -24; k3 = keep[hf].all(1)
mk('Head', hv2+HO, hf[k3], M_skin, hc, {'beard': be})
# ---------- eyes
def eye(sx):
    n = 96; m = 64; th = np.r_[np.linspace(0, .62, 44), np.linspace(.62, 2.2, m-43)[1:]]; ph = np.arange(n)*2*math.pi/n
    T, P = np.meshgrid(th, ph, indexing='ij'); lim = .485
    R = ER-.012+.085*np.clip(1-(T/lim)**2, 0, 1)**1.0
    v = np.c_[(R*np.sin(T)*np.cos(P)).ravel(), (R*np.sin(T)*np.sin(P)).ravel(), (R*np.cos(T)).ravel()]
    t = T.ravel()/lim; p = P.ravel(); fib = noise(np.c_[np.cos(p)*9, np.sin(p)*9, t*.6], .9, 3)
    iris = L(.105,.062,.028)*(1+.55*fib[:,None])*(1.0+.55*np.exp(-((t-.5)/.16)**2))[:,None]
    c = np.tile(L(.60,.555,.51), (len(v),1))*(1-.25*ss_np(1.2, 2.8, t)[:,None]*L(.2,1,1))
    w = ss_np(1.05, .93, t)[:,None]; c = c*(1-w)+w*iris*(1-.72*ss_np(.72, 1.0, t)[:,None]); w = ss_np(.40, .34, t)[:,None]; c = c*(1-w)+w*.004
    # the upper lid shades the ball
    c *= (1-.45*ss_np(.18, .55, v[:,1]))[:,None]
    F = []; M = len(th)
    i, j = np.meshgrid(np.arange(M-1), np.arange(n), indexing='ij'); a = i*n+j; b = i*n+(j+1)%n
    F = np.vstack([np.c_[a.ravel(), (a+n).ravel(), (b+n).ravel()], np.c_[a.ravel(), (b+n).ravel(), b.ravel()]])
    v = rodr(v, L(0,0,0), L(0,1,0), np.full(len(v), -.025*sx)); return v+HO+L(EX*sx, 0, EZ), F, c
for sx in (1, -1): mk('Eye', *eye(sx)[:2], M_eye, eye(sx)[2])
# eyelashes
for sx in (1, -1):
    for up, n, ln_ in ((1, 95, .62), (0, 60, .36)):
        t = np.clip(np.linspace(.10, .97, n)+rng.normal(0, .006, n), .05, .98); ex = -1.62+3.14*t; ey = np.array([(lid_u if up else lid_l)(a, float(sx)) for a in t])
        r = ER+.13; ez = np.sqrt(np.maximum(r*r-ex**2-ey**2, .1)); o = np.c_[ex, ey, ez]; nn = o/np.linalg.norm(o, axis=1, keepdims=True)
        d = nn*.9+np.c_[(t-.42)*.9, np.full(n, .10 if up else -.62), np.zeros(n)]+rng.normal(0, .07, (n,3)); d /= np.linalg.norm(d, axis=1, keepdims=True); nv = np.tile(L(0,1. if up else -1.,0), (n,1)); nv -= d*(nv*d).sum(1)[:,None]; nv /= np.linalg.norm(nv, axis=1, keepdims=True)
        V, F = strips(o, d, nv, ln_*(.6+.5*np.sin(np.pi*t**.8))*rng.uniform(.8,1.1,n), np.full(n,.028), np.full(n,-.25), np.full(n,-1.0), 4); V[:,0] = (V[:,0]+EX)*sx; mk('Lashes', V+HO+L(0,0,EZ), F, M_lash)
# ---------- hair
def scatter(v, f, dens, n):
    a = np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]), axis=1)*dens[f].mean(1); i = rng.choice(len(f), n, p=a/a.sum()); b = rng.dirichlet((1,1,1), n)
    return (v[f[i]]*b[:,:,None]).sum(1), nrmr((hn[f[i]]*b[:,:,None]).sum(1)), (dens[f[i]]*b).sum(1)
def nrmr(a): return a/(np.linalg.norm(a, axis=1, keepdims=True)+1e-9)
def tang(d, n): d = d-n*(d*n).sum(1)[:,None]; return nrmr(d)
p, n, w = scatter(hv, hf, dens*(dens > .10), 27000)
top = ss_np(5.2, 8.0, p[:,1]+.10*np.abs(p[:,2]-0)*0+.12*np.clip(p[:,2],0,9))            # 0 clipped sides .. 1 top
part = p[:,0]
dt = L(.62,.12,.78)+.40*np.c_[noise(p,.33,2), noise(p+9,.33,2)*0, noise(p+23,.33,2)]; fr = ss_np(4.5, 9, p[:,2]); dt[:,0] += .35*fr; dt[:,1] += .55*fr
dsd = np.tile(L(0,-1,-.55), (len(p),1))+.2*np.c_[noise(p,.5,2), noise(p+9,.5,2), noise(p+20,.5,2)]
d = tang(dt*top[:,None]+dsd*(1-top[:,None])+rng.normal(0, .10, p.shape), n)
rnd = ss_np(.35, .85, np.abs(n[:,0])); back = ss_np(-3, -8, p[:,2]); top = top*(1-.35*rnd); ln_ = (.22+.75*ss_np(-4, 5.5, p[:,1]))*(1-top)+top*(1-.28*rnd-.25*back)*(2.7+.5*noise(p, .5, 1)-.5*fr); ln_ *= rng.uniform(.75, 1.15, len(p))*(.45+.55*w)
lift = .22+top*(.40+.25*fr)*(1-.5*rnd)*(1-.5*back)+rng.normal(0, .10, len(p)); bend = .30+top*(.85+.2*fr)+rng.normal(0,.12,len(p))
wd = .055+.045*top*rng.random(len(p))
HF = dict(p=p, n=n, d=d, ln=ln_, lift=lift, bend=bend, top=top, w=w)
V, F = strips(p-n*.03, d, n, ln_, wd, lift, bend, 4)
c = HAIR*(1+.35*noise(p, .8, 2)[:,None])*rng.uniform(.75, 1.4, (len(p),1)); gr = rng.random(len(p)) < .022*(1-top)+.003; c[gr] = L(.105,.092,.08); lo = ((1-top)*ss_np(1.5, -5, p[:,1]))[:,None]*.6; c = c*(1-lo)+lo*L(.20,.12,.085)
mk('Hair', V+HO, F, M_hair, np.repeat(c, 10, 0))
# brows
bd = np.clip(browm-.16, 0, 1)*np.clip(.75+.9*noise(hv+17, 1.3, 2), .08, 1.3); p, n, w = scatter(hv, hf, bd, 640); t = np.clip((np.abs(p[:,0])-1.15)/4.1, 0, 1); sg = np.sign(p[:,0]); u = p[:,1]-brow(t)[:,1]
d = tang(np.c_[sg*(.35+.9*t), .95-1.35*t-1.1*np.clip(u,-.4,.4), np.zeros(len(p))]+rng.normal(0,.13,p.shape), n)
V, F = strips(p-n*.02, d, n, rng.uniform(.45,.85,len(p))*(.75+.4*np.sin(np.pi*t)), rng.uniform(.018,.034,len(p)), rng.uniform(.08,.34,len(p)), np.full(len(p),.45), 3); mk('Brows', V+HO, F, M_hair, np.repeat(np.tile(HAIR*1.35,(len(p),1))*rng.uniform(.75,1.5,(len(p),1)), 8, 0))
# ---------- arms and hands
D = np.load('../work/arm.npz'); av, af = D['v'], D['f']; loc = (av-WR)@HM.T; ac = paint_skin(av, SKIN*L(.96,.93,.92))
kn = sum(np.exp(-((loc-FG[i,j,:3]-L(0,0,-.75))**2).sum(1)/.65) for i in range(4) for j in (0,1,2))+sum(np.exp(-((loc-FG[4,j,:3])**2).sum(1)/1.3) for j in (2,))
ac *= 1-np.clip(kn,0,1)[:,None]*L(.10,.26,.26)
tip = sum(np.exp(-((loc-FG[i,3,:3])**2).sum(1)/1.0) for i in range(5)); ac *= 1-np.clip(tip,0,1)[:,None]*L(.02,.17,.17)
palm = ss_np(-.2, .9, ((loc[:,2])))*ss_np(-1, 1.5, loc[:,0]); ac = ac*(1-.5*palm[:,None])+.5*palm[:,None]*L(.56,.32,.245)
nl = np.zeros(len(av)); an = vnorm(av, af); av = av.copy()
for i in range(5):
    N_ = NF[i]; x = loc-N_[:3]; a, u, s = x@N_[3:6], x@N_[6:9], x@N_[9:12]; r = N_[12]; w = r*.74
    e = np.maximum(np.abs(s)-w, np.maximum(-a-.78, a-.62+.35*s*s/w)); k = (np.abs(u) < .9)&(u > -.35); nl = np.maximum(nl, ss_np(.03,-.05,e)*k); tipw = ss_np(.38,.5,a-(-.35*s*s/w))*ss_np(.03,-.05,e)*k
    ac = ac*(1-tipw[:,None]*.5)+tipw[:,None]*.5*L(.7,.6,.5)
ac = ac*(1-.6*nl[:,None])+.6*nl[:,None]*L(.60,.37,.30)
# skin creases over the finger joints (back)
for i in range(4):
    for j, amp in ((1,.05),(2,.035)):
        A = FG[i,j]; ax_ = nrm(FG[i,j+1,:3]-FG[i,j-1,:3]); x = loc-A[:3]; a = x@ax_; bk = ss_np(.1,-.4,x[:,2])*(np.abs(x[:,1]) < 1.0)*(np.linalg.norm(x,axis=1) < 1.6)
        av -= an*(amp*bk*np.cos(a*11)*np.exp(-(a/.55)**2))[:,None]
vein = np.abs(noise(loc*[.35,1,.4], .42, 1)); vm = np.exp(-(vein/.09)**2)*ss_np(-.3,-1.0,loc[:,2])*ss_np(-22,-8,loc[:,0])*ss_np(8.5,6,loc[:,0]); av += an*(vm*.045)[:,None]; ac *= 1-vm[:,None]*L(.09,.05,.02)
for sx in (1, -1): mk('Arm', av*[sx,1,1], af if sx > 0 else af[:, ::-1], M_skin, ac, {'beard': np.zeros(len(av))})
# arm hair
f_ = (loc[:,0] < -2)&(loc[:,2] < .8)&(av[:,1] < 121); hn_b = hn; hn = an
p, n, w = scatter(av, af, f_*1., 1500); hn = hn_b; d = tang(np.tile(HD+HL*-.5, (len(p),1))+rng.normal(0,.25,p.shape), n); V, F = strips(p, d, n, rng.uniform(.5,1.1,len(p)), np.full(len(p),.013), np.full(len(p),.35), np.full(len(p),.5), 3)
for sx in (1, -1): mk('ArmHair', V*[sx,1,1], F, M_hair, np.tile(HAIR*2.2,(len(V),1)))
# watch, left wrist
w_ = (av-WR)@HM.T
V, R_, F = patch(av, av, af, [lambda r: np.abs(((r-WR)@HM.T)[:,0]+3.2)-.95], .10, .02); V2 = V; mk('WatchStrap', V, F, M_black)
c0 = WR+HD*-3.2; ds = nrm(-HN); from numba import njit as _n
t = 1.0
while arm_sdf(*(c0+ds*t)) < 0: t += .02
Rm = np.stack([HD, HL, ds], 1); a = np.arange(48)*2*math.pi/48
def disc(r, z0, z1, c):
    k = np.c_[np.cos(a)*r, np.sin(a)*r]; V = np.vstack([np.c_[k, np.full(48,z0)], np.c_[k*.99, np.full(48,z1-.05)], np.c_[k*.94, np.full(48,z1)], [[0,0,z1]]]); F = []
    for i in range(48):
        j = (i+1)%48
        for q in (0,48): F += [(q+i,q+j,q+48+j),(q+i,q+48+j,q+48+i)]
        F.append((96+i,96+j,144))
    return V@Rm.T+c, np.array(F)
mk('WatchCase', *disc(2.05,-.5,.75,c0+ds*t), M_metal); mk('WatchFace', *disc(1.78,.7,.78,c0+ds*t), M_black)
for g, l_, wd_ in ((.6,1.25,.09),(2.5,.85,.13)): mk('WatchHand', *box(c0+ds*(t+.80)+Rm[:,:2]@(np.array([math.cos(g),math.sin(g)])*l_/2), (l_,wd_,.02), Rm@np.array([[math.cos(g),-math.sin(g),0],[math.sin(g),math.cos(g),0],[0,0,1]]), .005), M_badge)

# ---------- clothes
def load(n, lv):
    D = np.load(f'../work/{n}.npz'); v, f = subdiv(D['v'], D['f'], lv); r, _ = subdiv(D['r'], D['f'], lv); return v, r, f
def edist(r, f, sel):
    b = np.unique(border(f)); b = b[sel(r[b])]; T = cKDTree(r[b]); return lambda q: T.query(q)[0]
fold = lambda r, g, d, w: d*np.exp(-(g(r)/w)**2)
# tee
v, r, f = load('shirt', 1); v, r, f = clipm(v, r, f, 90.5-r[:,1]); n = vnorm(v, f)
neck = edist(r, f, lambda b: b[:,1] > 143); cuff = edist(r, f, lambda b: (np.abs(b[:,0]) > 21)&(b[:,1] < 143)); hem = edist(r, f, lambda b: b[:,1] < 90)
armh = lambda r: np.abs(r[:,0])-18.3-.10*np.abs(r[:,1]-140)*0
v = v+n*(-(fold(r,neck,.08,.0+.25)*0)-.10*np.exp(-(armh(r)/.22)**2)*(r[:,1] > 131)-.05*np.exp(-((cuff(r)-2.1)/.15)**2)-.05*np.exp(-((hem(r)-2.2)/.15)**2))[:,None]
TV_, TN_ = v, vnorm(v, f); V, F = shell(v, f, .11); mk('Tee', V, F, M_tee)
V, _, F = patch(v, r, f, [lambda r: neck(r)-1.9], .10, .16); mk('TeeCollar', V, F, M_teeb)
for g in (lambda r: cuff(r)-1.9, lambda r: cuff(r)-2.25, lambda r: hem(r)-2.0, lambda r: neck(r)-2.25): mk('TeeStitch', *iso(v, r, f, g, .02, .03), M_thr2)
# jeans
v, r, f = load('jeans', 1); v, r, f = clipm(v, r, f, r[:,1]-91.5); n = vnorm(v, f); X = np.abs(r[:,0])
hem = edist(r, f, lambda b: b[:,1] < 30); lx = np.interp(r[:,1], [9,50,87], [AN[0],KN[0],HIP[0]+.3])
legx = lambda r: np.interp(r[:,1], [9,50,87], [AN[0],KN[0],HIP[0]+.3]); legz = lambda r: np.interp(r[:,1], [2,50,87], [AN[2]+1.4,KN[2]-.2,HIP[2]])
side = lambda r: np.where(np.abs(r[:,0])-legx(r) > 0, r[:,2]-legz(r)+1.0, 9); ins = lambda r: np.where((np.abs(r[:,0])-legx(r) < 0)&(r[:,1] < 82), r[:,2]-legz(r)+.4, 9)
sw = ss_np(42, 34, r[:,1])*ss_np(9, 15, r[:,1])                       # calm the shins
for _ in range(14):
    nb = np.zeros_like(v); ct = np.zeros(len(v))
    for a_, b_ in ((0,1),(1,2),(2,0)): np.add.at(nb, f[:,a_], v[f[:,b_]]); np.add.at(ct, f[:,a_], 1)
    v = v+(nb/np.maximum(ct,1)[:,None]-v)*(sw*.8)[:,None]
rx, ry = np.abs(r[:,0])-1.0, r[:,1]-83.5; an_, ra_ = np.arctan2(ry, rx), np.hypot(rx, ry); nw = noise(r, .13, 2)
fo = .30*np.sin(an_*8.5+1.2*nw+.6*np.sign(r[:,0]))*np.exp(-((ra_-6.5)/4.0)**2)*ss_np(1.0, .1, np.abs(an_))*(r[:,2] > 0)          # from the crotch
fo += .17*np.sin((r[:,1]+.35*(np.abs(r[:,0])-10)*np.sign(r[:,0]))*1.25+2.2*nw)*np.exp(-((r[:,1]-49)/8)**2)*np.where(r[:,2] < .8, 1.25, .55)*(r[:,0]*0+1)      # knee
fo += .28*np.sin((r[:,1]-.30*np.abs(r[:,0]))*1.35+1.5*nw)*np.exp(-((r[:,1]-76)/4.5)**2)*(r[:,2] < -2)          # under the seat
fo += .05*np.sin(r[:,1]*1.15+2.5*nw)*np.exp(-((r[:,1]-13)/7)**2)
v = v+n*fo[:,None]; n = vnorm(v, f)
v = v-n*(.11*np.exp(-(side(r)/.22)**2)+.10*np.exp(-(ins(r)/.22)**2)+.07*np.exp(-((hem(r)-1.6)/.16)**2))[:,None]
c = np.tile(L(.036,.052,.088), (len(v),1)); q = np.c_[X, r[:,1:]]
fade = .85*G2(q,(10,70,9),(5.5,17,7))+.75*G2(q,(10.6,49,8),(5,8,6))+.55*G2(q,(9,86,-13),(6,8,6))+.35*G2(q,(11,25,6),(6,12,6))
curvv = np.zeros(len(v)); nb = np.zeros((len(v),3)); cnt = np.zeros(len(v))
for a_, b_ in ((0,1),(1,2),(2,0)): np.add.at(nb, f[:,a_], v[f[:,b_]]); np.add.at(cnt, f[:,a_], 1)
curvv = ((v-nb/np.maximum(cnt,1)[:,None])*n).sum(1); cn = np.clip(curvv/.03, -1.5, 1.5)
c = c*(1+fade[:,None]*L(1.5,1.3,1.0)*(1+.3*noise(r,.3,3)[:,None]))*(1+.06*cn[:,None])*(1+.12*noise(r*[1,.4,1],.5,3)[:,None])
sm = np.exp(-((np.abs(side(r))-.45)/.25)**2)+np.exp(-((hem(r)-1.0)/.5)**2)*.6; c *= 1+.35*sm[:,None]*noise(r, 1.1, 2)[:,None]
JV_, JN_ = v, vnorm(v, f); V, F = shell(v, f, .14); c2 = np.vstack([c, c*1.6]); mk('Jeans', V, F, M_jean, c2)
V, R_, F = patch(v, r, f, [lambda r: hem(r)-1.5], .09, .10); mk('JeansHem', V, F, M_jean, np.tile(L(.05,.08,.145), (len(V),1))*(1+.35*noise(R_,.9,2)[:,None]))
pk = lambda r: np.maximum(np.abs(np.abs(r[:,0])-10.2)-6.3, np.maximum(r[:,1]-91.0, 77.2+.28*np.abs(np.abs(r[:,0])-10.2)-r[:,1]))
V, R_, F = patch(v, r, f, [lambda r: r[:,2]+4, pk], .16, .14); mk('JeansPocket', V, F, M_jean, np.tile(L(.062,.098,.175), (len(V),1))*(1+.25*noise(R_,.5,3)[:,None]))
bk = r[f].mean(1)[:,2] < -4
ft = (r[f].mean(1)[:,2] > 1); fp = lambda r: np.hypot((np.abs(r[:,0])-17.5)/7.0, (r[:,1]-93)/8.5)-1           # front pocket openings, fly
for k in (0, .07): mk('JeansStitch', *iso(v, r, f[ft], lambda r: fp(r)-k, .05, .035), M_thr)
fly = lambda r: np.where(r[:,1] > 86, r[:,0]-3.2, np.hypot(r[:,0]-.2, r[:,1]-86)-3.0); mk('JeansStitch', *iso(v, r, f[ft&(r[f].mean(1)[:,0] > .2)], fly, .05, .035), M_thr)
mk('JeansStitch', *iso(v, r, f[ft&(r[f].mean(1)[:,1] > 80)], lambda r: r[:,0]-.05, .03, .035), M_thr)
fm = r[f].mean(1); so = np.abs(fm[:,0])-legx(fm); so_, in_ = f[so > 2.5], f[(so < -2.5)&(fm[:,1] < 80)]
zz = lambda r, k: r[:,2]-legz(r)+k
for g, F_, lf in ((lambda r: hem(r)-1.35, f, .11),(lambda r: zz(r,1.32), so_, .03),(lambda r: zz(r,.12), in_, .03),(lambda r: zz(r,-.22), in_, .03)): mk('JeansStitch', *iso(v, r, F_, g, lf, .032), M_thr)
for k in (.35, .85): mk('JeansStitch', *iso(v+n*.16, r, f[bk], lambda r: pk(r)+k, .03, .035), M_thr)
# vest
v, r, f = load('vest', 1); v, r, f = clipm(v, r, f, np.abs(r[:,0])-(15.4+9*ss_np(136, 122, r[:,1])))
TV_ = np.vstack([TV_, JV_]); TN_ = np.vstack([TN_, JN_])
T_ = cKDTree(TV_)                                             # keep it clear of the shirt everywhere
for _ in range(3):
    d_, i_ = T_.query(v, k=4); s_ = ((v[:,None]-TV_[i_])*TN_[i_]).sum(2).mean(1); push = np.where(d_[:,0] < 5, np.clip(.66-s_, 0, 4), 0)
    nn_ = TN_[i_].mean(1); mv = nn_*push[:,None]
    for k in range(6):
        nb = np.zeros_like(mv); ct = np.zeros(len(v))
        for a_, b_ in ((0,1),(1,2),(2,0),(1,0),(2,1),(0,2)): np.add.at(nb, f[:,a_], mv[f[:,b_]]); np.add.at(ct, f[:,a_], 1)
        av_ = nb/np.maximum(ct,1)[:,None]; mv = np.where((np.linalg.norm(av_,axis=1) > np.linalg.norm(mv,axis=1))[:,None], av_, mv*.5+av_*.5)
    v = v+mv
n = vnorm(v, f); X = np.abs(r[:,0])
ed = edist(r, f, lambda b: np.ones(len(b), bool)); V, F = shell(v, f, .10); mk('Vest', V, F, M_vest)
V, _, F = patch(v, r, f, [lambda r: ed(r)-.80], .07, .12); mk('VestBinding', V, F, M_bind); mk('VestStitch', *iso(v, r, f, lambda r: ed(r)-.66, .09, .03), M_thr3)
hz = lambda y0, w: (lambda r: np.abs(r[:,1]-y0)-w)
vt = lambda x0, w: (lambda r: np.abs(np.abs(r[:,0])-x0)-w); notz = lambda r: np.where(r[:,2] > 0, 1.0-np.abs(r[:,0]), -9)
for y0 in (95.5, 110.5):
    V, _, F = patch(v, r, f, [hz(y0, 3.0), notz], .05, .06); mk('VestTrim', V, F, M_lime)
    V, _, F = patch(v, r, f, [hz(y0, 2.1), notz], .11, .07); mk('VestTape', V, F, M_refl)
    for k in (2.0,): mk('VestStitch', *iso(v, r, f, lambda r: np.where(notz(r) > 0, 9, hz(y0, k)(r)), .13, .025), M_badge)
up_ = lambda r: 113.5-r[:,1]
V, _, F = patch(v, r, f, [vt(12.3, 2.2), up_, lambda r: .9-ed(r)], .05, .06); mk('VestTrim', V, F, M_lime)
V, _, F = patch(v, r, f, [vt(12.3, 1.55), up_, lambda r: .9-ed(r)], .11, .07); mk('VestTape', V, F, M_refl)
fr_ = lambda r: 2-r[:,2]
V, _, F = patch(v, r, f, [lambda r: np.abs(r[:,0])-1.15, fr_], .10, .12); mk('ZipTape', V, F, M_zip)
V, _, F = patch(v, r, f, [lambda r: np.abs(r[:,0])-.28, fr_, lambda r: np.abs(((r[:,1]/.42)%1)-.5)-.30], .17, .10); mk('ZipTeeth', V, F, M_metal)
pkt = lambda r: np.maximum(np.abs(np.abs(r[:,0])-9.6)-5.6, np.abs(r[:,1]-83.6)-4.9)
# zip pull, radio on the right-hand strap
def on(x, y, zs=1):
    k = np.where(r[:,2]*zs > 0)[0]; i = k[np.argmin((r[k,0]-x)**2+(r[k,1]-y)**2)]; return v[i], n[i]
zy = r[(np.abs(r[:,0]) < .5)&(r[:,2] > 0)][:,1].max(); a_, b_ = on(0, zy-1.2); mk('ZipPull', *box(a_+b_*.35+L(0,-1.2,.05), (.55,2.3,.16), bev=.07), M_metal); mk('ZipSlider', *box(a_+b_*.28, (.8,1.1,.4), bev=.12), M_metal)
a_, b_ = on(-11.2, 125); fw = nrm(b_); sd = nrm(np.cross(L(0,1,0), fw)); up2 = np.cross(fw, sd); Rr = np.stack([sd, up2, fw], 1); c0 = a_+fw*1.5
mk('Radio', *box(c0, (5.4,9.6,2.7), Rr, .45), M_black); mk('RadioFace', *box(c0+fw*1.38+up2*1.2, (3.9,4.2,.18), Rr, .07), M_zip)
for i in range(6): mk('RadioGrille', *box(c0+fw*1.49+up2*(2.6-.55*i), (3.0,.18,.10), Rr, .03), M_black)
V, F = tubem([c0+up2*(4.6+k)-sd*1.6 for k in (0,2,4,6.5)], .42, 12); mk('RadioAntenna', V, F, M_black); V, F = tubem([c0+up2*(4.6+k)+sd*1.4 for k in (0,.5,1.1)], .62, 14); mk('RadioKnob', V, F, M_black)
mk('RadioClip', *box(c0-fw*1.5, (2.2,6,.5), Rr, .12), M_metal)
# ---------- boots
D = np.load('../work/boot.npz'); uv, uf = D['uv'], D['uf']; q = uv
bc = np.tile(L(.150,.072,.030), (len(uv),1))*(1+.22*noise(q,.25,4)[:,None]); toe = ss_np(-.05,.05,q[:,2]-(10.6+.10*q[:,0]**2-.32*(q[:,1]-4))); bc *= 1-.22*toe[:,None]
sc_ = ss_np(.18,.55,noise(q+50,.55,4))*ss_np(6.5,3,q[:,1])*ss_np(8,16,q[:,2]); bc = bc*(1-.45*sc_[:,None])+.45*sc_[:,None]*L(.24,.15,.085); bc *= 1-.35*ss_np(4,2.6,q[:,1])[:,None]
tg = (np.abs(q[:,0]) < 1.45+.05*(q[:,1]-6))&(q[:,1] > 6.8)&(q[:,2] > 2); bc[tg] *= .75
def surf(x, y):
    z = 14.
    while upper_sdf(x, y, z) > 0: z -= .03
    return L(x, y, z)
lc = []
for i, y in enumerate(np.linspace(7.6, 17, 8)):
    for s in (1, -1):
        a_ = surf(s*(1.75+.05*(y-6)), y); b_ = surf(-s*(1.8+.05*(y-6)), y+1.1); m_ = surf(0, y+.55); P = curve([a_-L(0,0,.35), a_+L(0,0,.12), m_+L(0,.0,.30+.12*(s > 0)), b_+L(0,0,.12), b_-L(0,0,.35)], 14); lc.append(tubem(P, .20, 6, .65))
sg = []
for s in (1, -1):
    V, F = uv, uf
st1 = iso(uv, uv, uf[(uv[uf].mean(1)[:,1] > 3.2)], lambda q: q[:,2]-(11.05+.10*q[:,0]**2-.32*(q[:,1]-4)), .03, .04)
st2 = iso(uv, uv, uf[(uv[uf].mean(1)[:,1] > 3.2)&(uv[uf].mean(1)[:,1] < 11.5)], lambda q: -q[:,2]-(2.3+.035*(q[:,1]-6)**2), .03, .04)
def place(V, s): V = V.copy(); V[:,0] *= s; V = rodr(V, L(0,0,0), L(0,1,0), np.full(len(V), .10*s)); return V+L(AN[0]*s, 0, AN[2])
for s in (1, -1):
    fl = lambda F: F if s > 0 else F[:, ::-1]
    mk('Boot', place(uv, s), fl(uf), M_boot, bc); mk('Sole', place(D['sv'], s), fl(D['sf']), M_sole)
    for V, F in lc: mk('Lace', place(V, s), fl(F), M_lace)
    for V, F in (st1, st2): mk('BootStitch', place(V, s), fl(F), M_thr)
# ---------- hall light and camera
def flat(n, c, r): return mat(n, c, r)
bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(flat('Floor', (.42,.425,.43), .55))
bpy.ops.mesh.primitive_plane_add(size=30, location=(0,7,0), rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(flat('Wall', (.55,.56,.57), .8))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62,.66,.72,1); w.node_tree.nodes['Background'].inputs[1].default_value = .30
def rig(az):
    for o in [o for o in sc.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
    a = math.radians(az)
    for dx, dy, z, e, sx in ((-1.9,-1.9,3.6,95,1.0),(2.4,-1.6,2.6,26,1.6),(.9,2.2,3.4,70,1.0),(0,-3.2,1.5,9,2.0)):
        x_, y_ = dx*math.cos(a)-dy*math.sin(a), dx*math.sin(a)+dy*math.cos(a); l = bpy.data.lights.new('k','AREA'); l.energy = e; l.size = sx; l.color = (1,.97,.93) if e > 60 else (.93,.96,1)
        o = bpy.data.objects.new('k', l); o.location = (x_, y_, z); o.rotation_euler = (Vector((0,0,1.35))-o.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25
sc.render.use_persistent_data = True
V = {'full': (28,4,.915,4.6,1.92,.45), 'front': (0,3,.915,4.6,1.92,.45), 'back': (205,4,.915,4.6,1.92,.45), 'head': (22,2,1.625,1.5,.42,.80), 'hq': (-35,2,1.65,1.5,.42,1.), 'side': (90,0,1.65,1.5,.42,.8), 'hback': (165,8,1.65,1.5,.42,1.), 'hf': (3,1,1.63,1.5,.42,.8), 'side2': (90,1,1.63,1.5,.42,.8), 'eye': (15,0,1.685,1.2,.16,1.), 'mouth': (15,0,1.62,1.2,.16,1.), 'hand': (55,5,.86,1.5,.36,1.), 'torso': (20,3,1.22,2.5,.80,1.), 'feet': (35,18,.16,2.2,.75,.8), 'legs': (25,3,.5,3,1.1,1.)}
if __name__ == '__main__':
    print('tris', sum(x[1] for x in NT)); out, views, px, smp = sys.argv[1], sys.argv[2].split(','), int(sys.argv[3]), int(sys.argv[4]); sc.cycles.samples = smp
    from PIL import Image; ims = []
    for k in views:
        az, el, tz, dist, hgt, asp = V[k]; a, e = math.radians(az), math.radians(el); rig(az*.8 if abs(az) < 100 else az+20)
        t = Vector((.27 if k == 'hand' else 0, -.02, tz)); co.location = t+Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))*dist; co.rotation_euler = (t-co.location).to_track_quat('-Z','Y').to_euler()
        sc.render.resolution_y = px; sc.render.resolution_x = int(px*asp); cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 24; cam.lens = 24*dist/hgt
        p = os.path.abspath(f'../work/_{k}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); ims.append(Image.open(p).convert('RGB'))
    im = Image.new('RGB', (sum(i.width for i in ims), px)); x = 0
    for i in ims: im.paste(i, (x, 0)); x += i.width
    im.save(out, quality=90)
