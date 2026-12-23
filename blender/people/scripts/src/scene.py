"""Assemble the shift lead and render. scene.py out.jpg|dir views px samples"""
import sys, os; sys.path.append('../pylib')
from garments import *
from head import head_sdf, warp, NOSW, NOSZ, BRI, lid_u, lid_l, EX, EZ, ER, lipmask, LIPY, NOSTRIL, WCREASE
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
    o2 = Ns*(lift+.036); V = np.vstack([V, A+o2, B+o2]); j = lambda q: i+N*q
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
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; K.new(ml.outputs[0], mx.inputs[0]); K.new(src, mx.inputs[6]); mx.inputs[7].default_value = (*PP['beardcol'],1); src = mx.outputs[2]
    K.new(src, b.inputs['Base Color']); nrmo = None
    for sc_, st, dist, *an in bump:
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = st; bp.inputs['Distance'].default_value = dist; K.new(nz(sc_, 3, *(an or [])), bp.inputs['Height'])
        if nrmo: K.new(nrmo, bp.inputs['Normal'])
        nrmo = bp.outputs[0]
    if nrmo: K.new(nrmo, b.inputs['Normal'])
    return m
M_skin = mat('Skin', None, .52, bump=((6,.45,.0007),(1.6,.22,.0012)), var=(2.4,5,.10), spec=.42, dots=True)
M_eye = mat('Eye', None, .06, spec=.6); M_hair = mat('Hair', None, .80, spec=.14); M_lash = mat('Lash', (.012,.009,.008), .6)
M_tee = mat('CottonTee', PP['shirt'], .92, bump=((9,.25,.0006),), var=(7,3,.22), spec=.2); M_teeb = mat('CottonTeeRib', PP['shirtrib'], .92, bump=((9,.4,.0008,(3,.4,3)),), spec=.2)
M_vest = mat('HiVis', None, .72, bump=((8,.25,.0006),), var=(.35,3,.07), spec=.25)
def knit(m, k=.80, scale=2.6):                       # open polyester knit: rows of small dark holes
    N, K = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; s = b.inputs['Base Color'].links[0].from_socket; a = N.new('ShaderNodeAttribute'); a.attribute_name = 'rest'; t = N.new('ShaderNodeTexVoronoi'); t.inputs['Scale'].default_value = scale; t.inputs['Randomness'].default_value = .35; K.new(a.outputs['Vector'], t.inputs['Vector'])
    r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .12; r.inputs['From Max'].default_value = .34; r.inputs['To Min'].default_value = k; r.inputs['To Max'].default_value = 1.04; K.new(t.outputs['Distance'], r.inputs[0]); x = N.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; K.new(s, x.inputs[0]); K.new(r.outputs[0], x.inputs['Scale']); K.new(x.outputs[0], b.inputs['Base Color'])
knit(M_vest)
M_lime = mat('Trim', None, .7, spec=.25); M_refl = mat('ReflectiveTape', None, .58, .12, bump=((7,.12,.0004),), var=(.5,3,.06))
M_bind = mat('Binding', PP['bind'], .75, spec=.25); M_black = mat('BlackPlastic', (.016,.016,.018), .42); M_zip = mat('ZipTape', (.03,.03,.033), .75); M_metal = mat('Metal', (.55,.54,.52), .3, 1)
M_jean = mat('Denim', None, .88, bump=((7,.35,.0008,(1,.25,1)),), var=(4,4,.20,(1,.22,1)), spec=.2); M_thr = mat('ThreadA', PP['thread'], .7)
M_thr2 = mat('ThreadGrey', tuple(1.45*x for x in PP['shirt']), .8); M_thr3 = mat('ThreadVest', PP['vthread'], .8); M_boot = mat('BootLeather', None, .5, bump=((4.5,.3,.0009),(1.1,.15,.002)), var=(1.2,4,.16))
M_sole = mat('BootSole', (.030,.026,.022), .7, bump=((2,.15,.001),)); M_lace = mat('Lace', tuple(.8*x for x in PP['boot']), .8, bump=((9,.4,.0008),)); M_capt = mat('ThreadCap', tuple(1.7*x+.01 for x in PP['cap'] or (.1,.1,.1)), .8); M_cap = mat('CapCotton', PP['cap'] or (.1,.1,.1), .85, bump=((9,.3,.0007),), var=(5,3,.15), spec=.2); M_btn = mat('Button', tuple(.35*x+.01 for x in PP['shirt']), .35); M_badge = mat('Badge', (.8,.8,.78), .3)

# ---------- head
D = np.load(SHAPE+'head.npz'); hv, hf = D['v'], D['f']; hn = vnorm(hv, hf); X = np.abs(hv[:,0]); S1 = L(1,1,1)
def paint_skin(p, base): 
    c = np.tile(L(*base), (len(p),1)); m = noise(p, .22, 3)[:,None]; c *= 1+.10*m; c *= 1+noise(p, .9, 2)[:,None]*L(.03,.06,.07); return c
SKIN = L(*PP['skin'])
pv = hv.copy(); pv[:] = [warp(*p) for p in hv]; X = np.abs(pv[:,0])                       # painted in the places of the basic face, whatever the proportions
qn = np.c_[X/(1+(NOSW-1)*ss_np(0,-3,pv[:,1])), pv[:,1], pv[:,2]-NOSZ*ss_np(0,-2.5,pv[:,1])-BRI*np.exp(-((pv[:,1]+.6)/1.7)**2)]
hc = paint_skin(pv, SKIN); q = np.c_[X, pv[:,1:]]
so_ = PP.get('soft', 0.); red = (.85-.45*so_)*G2(q,(4.2-.5*so_,-3.0-1.4*so_,7.5),(2.2+.6*so_,1.9+.9*so_,3)) + .9*G2(q,(.2,-3.4,10.8),(1.5,1.3,1.6)) + .5*G2(q,(0,-10,9),(2,1.3,2)) + .9*ss_np(6.9,7.8,X)*.7*(pv[:,1] > -5)*(pv[:,1] < 3)*(pv[:,2] < 2.2) + .35*G2(q,(3.2,-.9,8.2),(1.7,.6,1.6))
hc *= 1-red[:,None]*PP['red']*L(.04,.17,.18)
hc *= 1-G2(q,(2.2,-1.0,8.3),(1.3,.7,1.6))[:,None]*(1-.4*so_)*L(.17,.20,.13)            # under the eyes
hc *= 1-.10*G2(q,(3.2,.9,8.2),(1.7,.5,1.6))[:,None]*L(1,1.3,1)
hc *= 1+.05*G2(q,(0,5,9),(4,2.5,3))[:,None]
lp = np.minimum(np.array([0.]), 0)
from sdf import tube
def tdist(P, T): return np.array([tube(*x, T) for x in P])
mk_ = (pv[:,1] < -5.4) & (pv[:,1] > -8.4) & (X < 3.2) & (pv[:,2] > 6); lipm = np.zeros(len(pv)); ii = np.where(mk_)[0]
lipm[ii] = [lipmask(a, b-LIPY) for a, b in q[ii][:,:2]]
lc_ = L(*PP.get('lipcol', (.80,.62,.60)))*(1+.12*noise(pv*[3,.6,1], .9, 2)[:,None]); hc = hc*(1-.78*lipm[:,None])+.78*lipm[:,None]*hc*lc_
sl = .6*np.exp(-((pv[:,1]-LIPY+6.90)/.07)**2)*(X < 2.5)*(pv[:,2] > 8); hc *= 1-.55*sl[:,None]
nn_ = np.where((np.abs(pv[:,1]+3.9) < 1.2)&(X < 2.3)&(pv[:,2] > 8.4))[0]; nd = tdist(qn[nn_], NOSTRIL); hc[nn_] *= (1-.90*ss_np(.10, -.02, nd)*ss_np(-3.6, -3.95, pv[nn_,1]))[:,None]; hc[nn_] *= 1-(.14*np.exp(-(tdist(qn[nn_], WCREASE)/.18)**2))[:,None]*L(.6,1,1)
# beard field and stubble
bz = pv[:,2]; line = -2.6-.42*np.clip(bz-2, 0, 9)*1.05                       # upper edge from the ear to the mouth corner
be = ss_np(1.1, -2.4, pv[:,1]-line+.7*noise(pv, .45, 2))*ss_np(-.4, .8, bz-.3)
mou = np.exp(-(X/3.1)**6)*ss_np(-4.55, -5.0, pv[:,1])*ss_np(5.6, 7.4, bz); mou *= .8; be = np.maximum(be*(1-np.exp(-((X/2.9)**4))*(pv[:,1] > -4.7)), mou)
be *= ss_np(-14.2, -11.0, pv[:,1])*(1-lipm)*(1-.55*G2(q,(0,-8.2,9.6),(.0+1.0,.5,2)*1 if False else (3.4,.3,2)))
be = np.clip(be*(.86+.35*noise(pv, .5, 2)), 0, 1)
hc *= 1-(PP['beard'] if PP.get('haze') is None else PP['haze'])*be[:,None]*L(.33,.27,.21)
# scalp
def hairline(p):
    """>0 where hair grows. p on the head, own right/left folded"""
    X, y, z = np.abs(p[:,0]), p[:,1], p[:,2]
    if PP['hairstyle'] == 'crop':        # receding temples, tuft in the middle, square sideburns: outline seen from the side (z, y)
        W = L(12,7.95, 7.4,7.95, 6.2,8.4, 5.3,8.8, 4.1,8.6, 2.9,8.25, 2.4,7.5, 2.9,6., 3.9,4.6, 4.25,3.7, 3.35,2.1, 3.15,.2, 3.05,-.8, 1.4,-.8, .4,.7, -.9,1.8, -3.6,1.9, -4.3,-1., -4.9,-3.2, -5.7,-5.4, -6.6,-6.5, -16,-6.9, -16,16, 12,16).reshape(-1,2)
        P_ = np.c_[z, y]; B_ = np.roll(W, -1, 0); dd = np.full(len(P_), 1e9); ins = np.zeros(len(P_), bool)
        for a_, b_ in zip(W, B_):
            u_ = b_-a_; t_ = np.clip(((P_-a_)@u_)/(u_@u_), 0, 1); dd = np.minimum(dd, np.linalg.norm(P_-a_-t_[:,None]*u_, axis=1))
            c_ = (a_[1] > y) != (b_[1] > y); ins ^= c_&(z < (b_[0]-a_[0])*(y-a_[1])/(b_[1]-a_[1]+1e-12)+a_[0])
        return np.where(ins, dd, -dd)+.55*noise(p, 1.1, 2)+.35*noise(p+31, .32, 1)+.35*noise(p+57, 3.1, 1)
    front = 6.75+1.25*np.exp(-((X-4.0-.2*np.sign(p[:,0]))/1.35)**2)-.30*np.exp(-((p[:,0]-.4)/1.5)**2)-.62*np.clip(X-5.2, 0, 9)**1.25       # recession, then down to the temple
    side = np.interp(z, [-9,-6,-4.3,-3.2,-2.2,.6], [-5.6,-5.4,-4.7,-1.6,1.2,1.7])
    if PP['hairstyle'] == 'curl': front = 6.35+.25*np.exp(-((X-3.6)/1.2)**2)-.95*np.clip(X-4.7, 0, 9)**1.35      # neat rounded line
    if PP['hairstyle'] == 'sides': front = 11+0*X
    burn = np.minimum(y+2.0, (2.75+.20*np.clip(y, -2, 7)-z)*1.1)
    a = np.where(z > .6, np.maximum(y-front, burn), y-side)
    k = .4 if PP['hairstyle'] == 'curl' else 1; return a+k*(.55*noise(p, 1.1, 2)+.5*noise(p+31, .32, 1))
hl = hairline(pv); dens = ss_np(*((-.75, 1.7) if PP['hairstyle'] == 'crop' else (-.4, 1.3)), hl)*(pv[:,1] > -6.5)*(1-(X > 7.05)*(pv[:,2] > (-3.9 if PP['hairstyle'] == 'crop' else -2.4))*(pv[:,2] < 1.5)*(pv[:,1] < (1.75 if PP['hairstyle'] == 'crop' else 1.4)))

CAPY = lambda z: 3.55+.115*(np.asarray(z)+1.)                      # lower edge of a cap, if one is worn
if PP['cap']: dens = dens*ss_np(.7, .1, hv[:,1]-CAPY(hv[:,2]))
if PP['hairstyle'] == 'curl': dens = dens*(.35+.65*ss_np(-4.5, 1.5, pv[:,1]))
HAIR = L(*PP['hair']); fade = .52+.36*ss_np(-5, 3.5, pv[:,1]+1.0*noise(pv, .4, 1)); hc = hc*(1-(fade*dens)[:,None])+(fade*dens)[:,None]*HAIR*1.2
if PP.get('browfull'):                    # thick, nearly straight, low over the eyes, tail dropping at the end
    BX = L(1.0, 2.2, 3.6, 4.9, 5.7, 6.3); BC = L(1.25, 1.60, 1.86, 1.92, 1.74, 1.30); BW = L(.36, .45, .44, .38, .32, .22)
    brow = lambda t: np.c_[1.0+5.3*t, np.interp(1.0+5.3*t, BX, BC)]; bt = np.clip((X-1.0)/5.3, 0, 1); by = brow(bt)[:,1]; bw = np.interp(X, BX, BW)
    browm = np.exp(-(np.abs(pv[:,1]-by)/bw)**3)*ss_np(.75, 1.5, X)*ss_np(6.5, 5.7, X)*(pv[:,2] > 2.5); hc *= 1-(.32*browm*np.clip(.8+.8*noise(pv+17,1.3,2),0,1.2))[:,None]*L(.85,1,1.1)
else:
    brow = lambda t: np.c_[1.15+4.1*t, PP['browy']+1.56+.27*np.sin(np.clip(t,0,1)**1.1*2.4)+.02*t]
    bt = np.clip((X-1.15)/4.1, 0, 1); by = brow(bt)[:,1]; bw = .40*(1-.5*bt)
    browm = np.exp(-((pv[:,1]-by)/bw)**2)*ss_np(.9, 2.3, X)*ss_np(5.75, 4.9, X)*(pv[:,2] > 5); hc *= 1-(.34*PP['browden']*browm*np.clip(.8+.8*noise(pv+17,1.3,2),0,1.2))[:,None]
# fine skin lines, geometry
ln = .030*np.exp(-((pv[:,1]-3.9-.10*np.cos(X*.9))/.10)**2)*ss_np(4.6,2.5,X)+.026*np.exp(-((pv[:,1]-4.9-.12*np.cos(X*.8+.4))/.10)**2)*ss_np(4.2,2,X)+.02*np.exp(-((pv[:,1]-5.75+.1*np.cos(X))/.1)**2)*ss_np(3.6,1.5,X)
cr = np.zeros(len(pv))
for a, k in ((.35,.3),(.0,.0),(-.38,-.35)):
    cr += .030*np.exp(-((pv[:,1]-a-k*(X-4.95))/.07)**2)*ss_np(4.95,5.25,X)*ss_np(6.4,5.6,X)
hv2 = hv-hn*(PP['lines']*(ln*(pv[:,2] > 6)+cr*(pv[:,2] > 3.5))[:,None])
keep = hv[:,1] > -24; k3 = keep[hf].all(1)
mk('Head', hv2+HO, hf[k3], M_skin, hc, {'beard': be})
# ---------- eyes
def eye(sx):
    n = 96; m = 64; th = np.r_[np.linspace(0, .62, 44), np.linspace(.62, 2.2, m-43)[1:]]; ph = np.arange(n)*2*math.pi/n
    T, P = np.meshgrid(th, ph, indexing='ij'); lim = .485
    R = ER-.012+.085*np.clip(1-(T/lim)**2, 0, 1)**1.0
    v = np.c_[(R*np.sin(T)*np.cos(P)).ravel(), (R*np.sin(T)*np.sin(P)).ravel(), (R*np.cos(T)).ravel()]
    t = T.ravel()/lim; p = P.ravel(); fib = noise(np.c_[np.cos(p)*9, np.sin(p)*9, t*.6], .9, 3)
    iris = L(*PP['iris'])*(1+.55*fib[:,None])*(1.0+.55*np.exp(-((t-.5)/.16)**2))[:,None]
    c = np.tile(L(.60,.555,.51)*PP.get('whites', 1.), (len(v),1))*(1-.25*ss_np(1.2, 2.8, t)[:,None]*L(.2,1,1))
    w = ss_np(1.05, .93, t)[:,None]; c = c*(1-w)+w*iris*(1-.72*ss_np(.72, 1.0, t)[:,None]); w = ss_np(.40, .34, t)[:,None]; c = c*(1-w)+w*.004
    # the upper lid shades the ball
    c *= (1-(.45+.25*(PP.get('whites', 1.) < 1))*ss_np(.18-.25*(PP.get('whites', 1.) < 1), .55, v[:,1]))[:,None]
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
        V, F = strips(o, d, nv, ln_*(.62 if PP['hairstyle'] == 'crop' else 1)*(.6+.5*np.sin(np.pi*t**.8))*rng.uniform(.8,1.1,n), np.full(n,.028), np.full(n,-.25), np.full(n,-1.0), 4); V[:,0] = (V[:,0]+EX)*sx; mk('Lashes', V+HO+L(0,0,EZ), F, M_lash)
# ---------- hair
def scatter(v, f, dens, n):
    a = np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]), axis=1)*dens[f].mean(1); i = rng.choice(len(f), n, p=a/a.sum()); b = rng.dirichlet((1,1,1), n)
    return (v[f[i]]*b[:,:,None]).sum(1), nrmr((hn[f[i]]*b[:,:,None]).sum(1)), (dens[f[i]]*b).sum(1)
def nrmr(a): return a/(np.linalg.norm(a, axis=1, keepdims=True)+1e-9)
def tang(d, n): d = d-n*(d*n).sum(1)[:,None]; return nrmr(d)
p, n, w = scatter(hv, hf, dens*(dens > (.07 if PP['hairstyle'] == 'crop' else .10)), 36000 if PP['hairstyle'] == 'crop' else 27000)
top = ss_np(5.2, 8.0, p[:,1]+.10*np.abs(p[:,2]-0)*0+.12*np.clip(p[:,2],0,9))            # 0 clipped sides .. 1 top
part = p[:,0]
dt = L(.62,.12,.78)+.40*np.c_[noise(p,.33,2), noise(p+9,.33,2)*0, noise(p+23,.33,2)]; fr = ss_np(4.5, 9, p[:,2]); dt[:,0] += .35*fr; dt[:,1] += .55*fr
dsd = np.tile(L(0,-1,-.55), (len(p),1))+.2*np.c_[noise(p,.5,2), noise(p+9,.5,2), noise(p+20,.5,2)]
if PP['hairstyle'] == 'crop':            # brushed forward on top, down at the sides, no parting
    top = ss_np(3.8, 8.6, p[:,1]+.12*np.clip(p[:,2],0,9)); dt = L(.08,.05,1.)+.45*np.c_[noise(p,.33,2), noise(p+9,.33,2)*0, noise(p+23,.33,2)*.5]; dsd = np.tile(L(0,-1,-.15), (len(p),1))+np.c_[0*top, 0*top, -.5*ss_np(0,-5,p[:,2])]+.25*np.c_[noise(p,.5,2), noise(p+9,.5,2), noise(p+20,.5,2)]
d = tang(dt*top[:,None]+dsd*(1-top[:,None])+rng.normal(0, .10, p.shape), n)
rnd = ss_np(.35, .85, np.abs(n[:,0])); back = ss_np(-3, -8, p[:,2]); top = top*(1-.35*rnd); ln_ = (.22+.75*ss_np(-4, 5.5, p[:,1]))*(1-top)+top*(1-.28*rnd-.25*back)*(2.7+.5*noise(p, .5, 1)-.5*fr); ln_ *= rng.uniform(.75, 1.15, len(p))*(.45+.55*w)
lift = .22+top*(.40+.25*fr)*(1-.5*rnd)*(1-.5*back)+rng.normal(0, .10, len(p)); bend = .30+top*(.85+.2*fr)+rng.normal(0,.12,len(p))
wd = .055+.045*top*rng.random(len(p))
if PP['hairstyle'] == 'curl':            # tight curls, cropped: short coiled strands pointing every way
    top = ss_np(2.5, 5.5, p[:,1]); d = tang(rng.normal(0, 1, p.shape), n); ln_ = (.34+.52*top)*rng.uniform(.8,1.2,len(p))*(.5+.5*w); lift = rng.normal(1.0,.25,len(p)); bend = rng.normal(3.2,.9,len(p)); wd = np.full(len(p), .075)
if PP['hairstyle'] == 'sides':
    top = top*0; ln_ = (.55+.55*ss_np(-5,1,p[:,1]))*rng.uniform(.75,1.15,len(p))*(.45+.55*w); lift = .20+rng.normal(0,.09,len(p)); bend = .3+rng.normal(0,.12,len(p))
if PP['hairstyle'] == 'crop':            # short on top, a little ruffled and lifted at the front, combed down at the sides
    ln_ = (.50+1.25*ss_np(-5.5, 1.5, p[:,1]))*(1-top)+top*(1.9+.35*noise(p, .5, 1)+.7*fr*(1+.6*noise(p+5, 1.2, 1))); ln_ *= rng.uniform(.75, 1.15, len(p))*(.55+.45*w)
    lift = .30+.22*ss_np(-1,3,p[:,1])*(1-top)+top*(.62+.30*fr)*(1-.2*rnd)+rng.normal(0, .13, len(p)); bend = .30+top*(.50-.35*fr)+rng.normal(0,.12,len(p)); wd = .050+.03*top*rng.random(len(p))
HF = dict(p=p, n=n, d=d, ln=ln_, lift=lift, bend=bend, top=top, w=w)
V, F = strips(p-n*.03, d, n, ln_, wd, lift, bend, 4)
c = HAIR*(1+.35*noise(p, .8, 2)[:,None])*rng.uniform(.75, 1.4, (len(p),1)); gr = rng.random(len(p)) < (.022*(1-top)+.003)*PP['grey']; c[gr] = L(.105,.092,.08); lo = ((1-top)*ss_np(1.5, -5, p[:,1]))[:,None]*.6; c = c*(1-lo)+lo*L(*PP['skin'])*.41
c = np.repeat(c, 10, 0); c *= np.tile(np.repeat([.75,.95,1.3,1.7,2.0], 2), len(p))[:,None] if PP['hairstyle'] == 'crop' else 1.       # sun-lighter ends, so it reads brown from every side
mk('Hair', V+HO, F, M_hair, c)
if PP['beardhair']:                      # short full beard and moustache, grey
    P0, n, w = scatter(hv, hf, np.clip(be*ss_np(-11.8,-9.5,pv[:,1])*ss_np(-.4,1.6,pv[:,2])+1.6*mou, 0, 2)*(1-lipm)*(lipm < .05), 15000); pp_ = np.array([warp(*a) for a in P0]); mo = np.exp(-(np.abs(pp_[:,0])/3.2)**6)*(pp_[:,1] > -6.0)*(pp_[:,2] > 6); sg = np.sign(P0[:,0])
    d = tang(np.c_[sg*(.25+.75*mo)*np.clip(np.abs(P0[:,0])/.9,0,1), -1+.1*mo, .25-.2*mo]+rng.normal(0,.22,P0.shape), n); V, F = strips(P0-n*.02, d, n, (.55+.45*mo+.35*np.exp(-(pp_[:,0]/3)**2)*(pp_[:,1] < -8))*rng.uniform(.7,1.2,len(P0)), rng.uniform(.03,.055,len(P0)), .22+rng.normal(0,.10,len(P0)), np.full(len(P0),.35), 4)
    c = HAIR*(1+.45*noise(P0,.6,2)[:,None])*rng.uniform(.5,1.7,(len(P0),1)); k = rng.random(len(P0)) < .22; c[k] *= .38; mk('Beard', V+HO, F, M_hair, np.repeat(c, 10, 0))
# brows
if PP.get('browfull'):
    bd = np.clip(browm-.12, 0, 1)*np.clip(.9+.5*noise(hv+17, 1.3, 2), .2, 1.3); p, n, w = scatter(hv, hf, bd, 1700); t = np.clip((np.abs(p[:,0])-1.0)/5.3, 0, 1); sg = np.sign(p[:,0]); u = p[:,1]-brow(t)[:,1]
    d = tang(np.c_[sg*(.45+.9*np.minimum(t*2,1)), .95-1.9*np.minimum(t*1.6,1)**.8-.9*np.clip(u,-.4,.4), np.zeros(len(p))]+rng.normal(0,.26,p.shape), n)
    V, F = strips(p-n*.02, d, n, rng.uniform(.5,1.05,len(p))*(1-.30*ss_np(.12,0.,t))*(1-.35*ss_np(.8,1.,t)), rng.uniform(.018,.036,len(p)), rng.uniform(.10,.42,len(p)), np.full(len(p),.55), 3); mk('Brows', V+HO, F, M_hair, np.repeat(np.tile(HAIR*.80,(len(p),1))*rng.uniform(.6,1.6,(len(p),1)), 8, 0))
else:
    bd = np.clip(browm-.16, 0, 1)*np.clip(.75+.9*noise(hv+17, 1.3, 2), .08, 1.3); p, n, w = scatter(hv, hf, bd, 640); t = np.clip((np.abs(p[:,0])-1.15)/4.1, 0, 1); sg = np.sign(p[:,0]); u = p[:,1]-brow(t)[:,1]
    d = tang(np.c_[sg*(.35+.9*t), .95-1.35*t-1.1*np.clip(u,-.4,.4), np.zeros(len(p))]+rng.normal(0,.13,p.shape), n)
    V, F = strips(p-n*.02, d, n, rng.uniform(.45,.85,len(p))*(.75+.4*np.sin(np.pi*t)), rng.uniform(.018,.034,len(p)), rng.uniform(.08,.34,len(p)), np.full(len(p),.45), 3); mk('Brows', V+HO, F, M_hair, np.repeat(np.tile(HAIR*(1.35 if PP['hairstyle'] != 'sides' else .55),(len(p),1))*rng.uniform(.75,1.5,(len(p),1)), 8, 0))
# ---------- cap
if PP['cap']:
    @njit(fastmath=True)
    def cap_sdf(x, y, z):
        X = abs(x); d = ell(X, y, z, 0, 3.75, 1.7, 7.95, 8.55, 8.45); d = smin(d, ell(X, y, z, 0, 3.1, -2.8, 8.60, 8.7, 8.1), 3.); return smin(d, ell(X, y, z, 0, 5.4, 3.7, 6.9, 7.0, 6.9), 2.5)
    G_, P_ = make_eval(cap_sdf); cv, cf = mesh(G_, P_, (-11,1,-13), (11,15,13), .3); cv = relax(cv, cf, P_, 6); cv, cf = clip(cv, cf, CAPY(cv[:,2])-cv[:,1]); cn = vnorm(cv, cf); az_ = np.arctan2(cv[:,0], cv[:,2]+.4)
    sm_ = np.abs(((az_/(math.pi/3)+.5) % 1)-.5)*(math.pi/3)*np.hypot(cv[:,0], cv[:,2]+.4); sm_ = np.minimum(sm_, 3)
    cv = cv-cn*(.10*np.exp(-(sm_/.10)**2)+.05*np.exp(-((cv[:,1]-CAPY(cv[:,2])-1.5)/.10)**2))[:,None]; V, F = shell(cv, cf, .18); mk('Cap', V+HO, F, M_cap)
    for k_ in (.28,): mk('CapStitch', *(lambda q: (q[0]+HO, q[1]))(iso(cv, cv, cf, lambda r: np.minimum(np.abs(((np.arctan2(r[:,0], r[:,2]+.4)/(math.pi/3)+.5)%1)-.5)*(math.pi/3)*np.hypot(r[:,0], r[:,2]+.4), 3)-k_, .02, .028)), M_capt)
    mk('CapButton', *(lambda q: (q[0]+HO, q[1]))(box(cv[cv[:,1].argmax()]+L(0,.1,0), (1.3,.6,1.3), bev=.28)), M_cap)
    def visor(nu, nv, lift=0.):
        V = []
        for v_ in np.linspace(0, 1, nv):
            for u in np.linspace(-1, 1, nu):
                a = u*1.02; dr = L(math.sin(a), 0, math.cos(a)); t = 5.
                for _ in range(40): o = dr*t+L(0,0,-.4); o[1] = float(CAPY(o[2]))+.25; t -= cap_sdf(*o)
                l_ = 7.0*max(0., 1-abs(u)**3.2)**.62; e = o-dr*.35; g = nrm(L(.32*math.sin(a),0,1.)); q = e+g*(l_+.35)*v_; q[1] = e[1]-.10*(l_*v_)-.012*(l_*v_)**2-.028*(q[0]**2)*(v_)+.0*v_; V.append(q+L(0,lift,0))
        V = np.array(V); i, j = np.meshgrid(np.arange(nv-1), np.arange(nu-1), indexing='ij'); a = (i*nu+j).ravel(); return V, np.vstack([np.c_[a, a+nu, a+nu+1], np.c_[a, a+nu+1, a+1]])
    vv_, vf_ = visor(61, 25, .1); V, F = shell(vv_, vf_, .28); mk('CapVisor', V+HO, F, M_cap)
    vg_ = np.repeat(np.linspace(0,1,25), 61); sn_ = vnorm(vv_, vf_)
    for k_ in (.25,.45,.65,.85): mk('CapStitch', *(lambda q: (q[0]+HO, q[1]))(iso(vv_, np.c_[vg_, vg_, vg_], vf_, lambda r: r[:,0]-k_, .02, .03)), M_capt)
# ---------- arms and hands
D = np.load(SHAPE+'arm.npz'); av, af = D['v'], D['f']; loc = (av-WR)@HM.T; ac = paint_skin(av, SKIN*L(.96,.93,.92))
kn = sum(np.exp(-((loc-FG[i,j,:3]-L(0,0,-.75))**2).sum(1)/.65) for i in range(4) for j in (0,1,2))+sum(np.exp(-((loc-FG[4,j,:3])**2).sum(1)/1.3) for j in (2,))
ac *= 1-np.clip(kn,0,1)[:,None]*L(.10,.26,.26)
tip = sum(np.exp(-((loc-FG[i,3,:3])**2).sum(1)/1.0) for i in range(5)); ac *= 1-np.clip(tip,0,1)[:,None]*L(.02,.17,.17)
palm = ss_np(-.2, .9, ((loc[:,2])))*ss_np(-1, 1.5, loc[:,0]); ac = ac*(1-.5*palm[:,None])+.5*palm[:,None]*L(*PP['palm'])
nl = np.zeros(len(av)); an = vnorm(av, af); av = av.copy()
for i in range(0 if PP['gloves'] else 5):
    N_ = NF[i]; x = loc-N_[:3]; a, u, s = x@N_[3:6], x@N_[6:9], x@N_[9:12]; r = N_[12]; w = r*NW
    e = nail_e(a, s, w); k = (np.abs(u) < .9)&(u > -.35); nl = np.maximum(nl, ss_np(.03,-.05,e)*k); tipw = ss_np(.36,.46,a+.40*s*s/w)*ss_np(.03,-.05,e)*k
    ac = ac*(1-tipw[:,None]*.5)+tipw[:,None]*.5*L(.7,.6,.5)
ac = ac*(1-.8*nl[:,None])+.8*nl[:,None]*L(*PP['nail'])
# skin creases over the finger joints (back)
for i in range(0 if PP['gloves'] else 4):
    for j, amp in ((1,.05),(2,.035)):
        A = FG[i,j]; ax_ = nrm(FG[i,j+1,:3]-FG[i,j-1,:3]); x = loc-A[:3]; a = x@ax_; bk = ss_np(.1,-.4,x[:,2])*(np.abs(x[:,1]) < 1.0)*(np.linalg.norm(x,axis=1) < 1.6)
        av -= an*(amp*bk*np.cos(a*11)*np.exp(-(a/.55)**2))[:,None]
vein = np.abs(noise(loc*[.35,1,.4], .42, 1)); vm = np.exp(-(vein/.09)**2)*ss_np(-.3,-1.0,loc[:,2])*ss_np(-22,-8,loc[:,0])*ss_np(8.5,6,loc[:,0]); vm *= not PP['gloves']; av += an*(vm*.060)[:,None]; ac *= 1-vm[:,None]*L(.17,.09,.03)
if PP['gloves']:                         # leather work gloves with a knitted cuff
    g_ = L(*PP['gloves']); ac = np.tile(g_, (len(av),1))*(1+.22*noise(av,.5,3)[:,None])*(1-.28*palm[:,None])*(1-.25*np.clip(tip,0,1)[:,None]); k_ = ss_np(-1.0,-1.2,loc[:,0])[:,None]; ac = ac*(1-k_)+k_*L(.05,.05,.055)*(1+.5*np.sin(loc[:,1]*9)[:,None])
for sx in (1, -1): mk('Arm', av*[sx,1,1], af if sx > 0 else af[:, ::-1], M_skin, ac, {'beard': np.zeros(len(av))})
# arm hair
f_ = (loc[:,0] < -2)&(loc[:,2] < .8)&(av[:,1] < 121); hn_b = hn; hn = an
p, n, w = scatter(av, af, f_*1., 1500); hn = hn_b; d = tang(np.tile(HD+HL*-.5, (len(p),1))+rng.normal(0,.25,p.shape), n); V, F = strips(p, d, n, rng.uniform(.5,1.1,len(p)), np.full(len(p),.013), np.full(len(p),.35), np.full(len(p),.5), 3)
for sx in ((1, -1) if PP['sleeve'] == 'short' else ()): mk('ArmHair', V*[sx,1,1], F, M_hair, np.tile(HAIR*2.2,(len(V),1)))
# watch, left wrist
w_ = (av-WR)@HM.T
V, R_, F = patch(av, av, af, [lambda r: np.abs(((r-WR)@HM.T)[:,0]+3.2)-.95], .10, .02); V2 = V; _w = 'watch' in PP['extras']
if _w: mk('WatchStrap', V, F, M_black)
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
    F = np.array(F); return V@Rm.T+c, F if np.linalg.det(Rm) > 0 else F[:, ::-1]
if _w: mk('WatchCase', *disc(2.05,-.5,.75,c0+ds*t), M_metal); mk('WatchFace', *disc(1.78,.7,.78,c0+ds*t), M_black)
for g, l_, wd_ in ((.6,1.25,.09),(2.5,.85,.13)) if _w else (): mk('WatchHand', *box(c0+ds*(t+.80)+Rm[:,:2]@(np.array([math.cos(g),math.sin(g)])*l_/2), (l_,wd_,.02), (Rm*[1,1,np.sign(np.linalg.det(Rm))])@np.array([[math.cos(g),-math.sin(g),0],[math.sin(g),math.cos(g),0],[0,0,1]]), .005), M_badge)

# ---------- clothes
def load(n, lv):
    D = np.load(f'{SHAPE}{n}.npz'); v, f = subdiv(D['v'], D['f'], lv); r, _ = subdiv(D['r'], D['f'], lv); return v, r, f
def edist(r, f, sel):
    b = np.unique(border(f)); b = b[sel(r[b])]; T = cKDTree(r[b]); return lambda q: T.query(q)[0]
fold = lambda r, g, d, w: d*np.exp(-(g(r)/w)**2)
def calm(v, k, f, r=None):
    if r is not None: return r+calm(v-r, k, f)              # evens out how the cloth moved, not its cut: seams and tapes stay straight
    for _ in range(k):                                          # calm the jitter of the cloth run, folds stay
        nb = np.zeros_like(v); ct = np.zeros(len(v)); b_ = border(f); eb = np.zeros(len(v), bool); eb[b_.ravel()] = True; nb2 = np.zeros_like(v); np.add.at(nb2, b_[:,0], v[b_[:,1]]); np.add.at(nb2, b_[:,1], v[b_[:,0]]); c2_ = np.zeros(len(v)); np.add.at(c2_, b_.ravel(), 1)
        for a_, k_ in ((0,1),(1,2),(2,0),(1,0),(2,1),(0,2)): np.add.at(nb, f[:,a_], v[f[:,k_]]); np.add.at(ct, f[:,a_], 1)
        v = v+.5*(np.where(eb[:,None], nb2/np.maximum(c2_,1)[:,None], nb/np.maximum(ct,1)[:,None])-v)
    return v
# tee
def centre_cuff(v, lo=3.75, hi=4.75):
    """a wide sleeve hangs off the wrist in the cloth run: bring its last stretch back around the arm"""
    s = np.where(v[:,0] < 0, -1., 1.); q = v*np.c_[s, np.ones((len(v),2))]-WR; u = q@WD; p = q-u[:,None]*WD; on = (q[:,0]+WR[0] > 30)&(u > -22); e1 = nrm(np.cross(WD, L(0,0,1))); e2 = np.cross(WD, e1); xy = np.c_[p@e1, p@e2]; w = ss_np(-17, -6, u)*on
    B = np.arange(-20, 4.); C = np.array([[(xy[(s == m)&on&(abs(u-b) < 1.2)].min(0)+xy[(s == m)&on&(abs(u-b) < 1.2)].max(0))/2 if ((s == m)&on&(abs(u-b) < 1.2)).sum() > 8 else [np.nan]*2 for b in B] for m in (1,-1)])
    for m in (0,1):
        for c in (0,1): g = np.isfinite(C[m,:,c]); C[m,:,c] = np.interp(B, B[g], C[m,g,c])
        k = s == (1,-1)[m]; xy[k] -= w[k,None]*np.c_[np.interp(u[k], B, C[m,:,0]), np.interp(u[k], B, C[m,:,1])]
    R = np.linalg.norm(xy, axis=1)+1e-9; T_ = lo+(hi-lo)*np.tanh(np.maximum(R-lo, 0)/(hi-lo)); xy *= ((1-w)+w*T_/R)[:,None]; q = u[:,None]*WD+xy[:,:1]*e1+xy[:,1:]*e2+WR
    o = v.copy(); o[on] = (q*np.c_[s, np.ones((len(v),2))])[on]; return o
v, r, f = load('shirt', 1)
if LONG and PP["cloth"] > 1.2: v = centre_cuff(v)
v, r, f = clipm(v, r, f, 96.-r[:,1])
if LONG: v, r, f = clipm(v, r, f, np.where(np.abs(v[:,0]) > 32, (np.c_[np.abs(v[:,0]), v[:,1:]]-WR)@WD+1.9, -9))
if PP['cloth'] < 1.2:
    v = calm(v, 5, f); hs_ = pv[(pv[:,1] < 153-HO[1])]+HO; hn_ = hn[(pv[:,1] < 153-HO[1])]; ht_ = cKDTree(hs_)            # sleeves without jitter; nothing of the neck shows through the cloth
    for _ in range(3): d_, i_ = ht_.query(v, k=3); s_ = ((v[:,None]-hs_[i_])*hn_[i_]).sum(2).mean(1); v = v+hn_[i_].mean(1)*np.where((d_[:,0] < 2.5)&(r[:,1] < 150), np.clip(.30-s_, 0, 1.5), 0)[:,None]
n = vnorm(v, f)
NKY = 143; _c = PP['collar']
neck = edist(r, f, lambda b: (b[:,1] > NKY)&(np.abs(b[:,0]) < 16)); cuff = edist(r, f, lambda b: (np.abs(b[:,0]) > 21)&(b[:,1] < NKY)); hem = edist(r, f, lambda b: b[:,1] < 97)
armh = lambda r: np.abs(r[:,0])-18.3-.10*np.abs(r[:,1]-140)*0
v = v+n*(-(fold(r,neck,.08,.0+.25)*0)-.10*np.exp(-(armh(r)/.22)**2)*(r[:,1] > 131)-.05*np.exp(-((cuff(r)-2.1)/.15)**2)-.05*np.exp(-((hem(r)-2.2)/.15)**2))[:,None]
TV_, TN_ = v, vnorm(v, f); V, F = shell(v, f, .11); mk('Tee', V, F, M_tee)
V, _, F = patch(v, r, f, [lambda r: neck(r)-1.9], .10, .16)
if not _c: mk('TeeCollar', V, F, M_teeb)
for g in (lambda r: cuff(r)-1.9, lambda r: cuff(r)-2.25, lambda r: hem(r)-2.0, *(() if _c else (lambda r: neck(r)-2.25,))): mk('TeeStitch', *iso(v, r, f, g, .02, .03), M_thr2)
SV_ = (v, r, f); TEEV = SV_
if _c:                                    # button front or zip, cuffs
    fr0 = lambda r: 1.-r[:,2]
    V, _, F = patch(v, r, f, [lambda r: cuff(r)-(5.0 if _c == 'shirt' else 4.0), lambda r: 25-np.abs(r[:,0])], .10, .14); mk('TeeCuff', V, F, M_tee)
    for k_ in (.35, 4.6 if _c == 'shirt' else 3.6): mk('TeeStitch', *iso(v, r, f, lambda r: np.where(np.abs(r[:,0]) > 25, cuff(r)-k_, 9), .13, .03), M_thr2)
    if _c == 'shirt':
        V, _, F = patch(v, r, f, [lambda r: np.abs(r[:,0]-.2)-1.6, fr0], .10, .14); mk('TeeFront', V, F, M_tee)
        fs_ = f[(np.abs(r[f].mean(1)[:,0]) < 5)&(r[f].mean(1)[:,2] > 1)]
        for k_ in (-1.2, 1.6): mk('TeeStitch', *iso(v, r, fs_, lambda r: np.where(r[:,2] > 1, r[:,0]-k_, 9), .13, .03), M_thr2)
    else:
        V, _, F = patch(v, r, f, [lambda r: np.abs(r[:,0])-1.1, fr0], .08, .12); mk('TeeZip', V, F, M_zip); V, _, F = patch(v, r, f, [lambda r: np.abs(r[:,0])-.25, fr0, lambda r: np.abs(((r[:,1]/.42)%1)-.5)-.30], .15, .10); mk('TeeZip', V, F, M_metal)
        for k_ in (1.5, 1.95): mk('TeeStitch', *iso(v, r, f, lambda r: np.where(r[:,2] > 1, np.abs(r[:,0])-k_, 9), .03, .03), M_thr2)
        for g_ in (lambda r: r[:,1]-133.5,): mk('TeeStitch', *iso(v, r, f, lambda r: np.where(np.abs(r[:,0]) < 17, g_(r), 9), .03, .03), M_thr2)
# jeans
v, r, f = load('jeans', 1); v, r, f = clipm(v, r, f, r[:,1]-98.4); v = v-vnorm(v, f)*(.95*ss_np(86, 95, r[:,1]))[:,None]; n = vnorm(v, f); X = np.abs(r[:,0])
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
PT = L(*PP['pants']); c = np.tile(PT, (len(v),1)); q = np.c_[X, r[:,1:]]
fade = .85*G2(q,(10,70,9),(5.5,17,7))+.75*G2(q,(10.6,49,8),(5,8,6))+.55*G2(q,(9,86,-13),(6,8,6))+.35*G2(q,(11,25,6),(6,12,6))
fade *= PP['fade']; curvv = np.zeros(len(v)); nb = np.zeros((len(v),3)); cnt = np.zeros(len(v))
for a_, b_ in ((0,1),(1,2),(2,0)): np.add.at(nb, f[:,a_], v[f[:,b_]]); np.add.at(cnt, f[:,a_], 1)
curvv = ((v-nb/np.maximum(cnt,1)[:,None])*n).sum(1); cn = np.clip(curvv/.03, -1.5, 1.5)
c = c*(1+fade[:,None]*L(1.5,1.3,1.0)*(1+.3*noise(r,.3,3)[:,None]))*(1+.06*cn[:,None])*(1+.12*noise(r*[1,.4,1],.5,3)[:,None])
sm = np.exp(-((np.abs(side(r))-.45)/.25)**2)+np.exp(-((hem(r)-1.0)/.5)**2)*.6; c *= 1+.35*sm[:,None]*noise(r, 1.1, 2)[:,None]
JV_, JN_, JF_ = v, vnorm(v, f), f; V, F = shell(v, f, .14); c2 = np.vstack([c, c*1.6]); mk('Jeans', V, F, M_jean, c2)
V, R_, F = patch(v, r, f, [lambda r: hem(r)-1.5], .09, .10); mk('JeansHem', V, F, M_jean, np.tile(PT*(1.5 if WHO == 'lead' else 1.1), (len(V),1))*(1+.35*noise(R_,.9,2)[:,None]))
pk = lambda r: np.maximum(np.abs(np.abs(r[:,0])-10.2)-6.3, np.maximum(r[:,1]-91.0, 77.2+.28*np.abs(np.abs(r[:,0])-10.2)-r[:,1]))
V, R_, F = patch(v, r, f, [lambda r: r[:,2]+4, pk], .16, .14); mk('JeansPocket', V, F, M_jean, np.tile(PT*(1.85 if WHO == 'lead' else 1.12), (len(V),1))*(1+.25*noise(R_,.5,3)[:,None]))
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
v, r, f = load('vest', 1); v, r, f = clipm(v, r, f, np.clip(np.abs(r[:,0])-armedge(r[:,1], r[:,2]), -9, 9)); v, r, f = clipm(v, r, f, np.clip(r[:,1]-neckline(r[:,0], r[:,2]), -9, 9))
v = calm(v, 8, f, r); v = v+(r-v)*(.85*ss_np(119, 108, r[:,1]))[:,None]          # the fitted lower part keeps its cut, with only a trace of the drape
k_ = TV_[:,1] > (112.5 if PP['vestx'] < 22 else 116.5); TV_ = np.vstack([TV_[k_], JV_]); TN_ = np.vstack([TN_[k_], JN_])          # below the armholes the shirt is out of sight and gives way
T_ = cKDTree(TV_)                                             # keep it clear of the shirt everywhere
for _ in range(3):
    d_, i_ = T_.query(v, k=4); s_ = ((v[:,None]-TV_[i_])*TN_[i_]).sum(2).mean(1); push = np.where(d_[:,0] < 5, np.clip(.80-s_, 0, 4), 0)*(1 if PP['vestx'] < 22 else np.maximum(ss_np(113, 122, r[:,1]), ss_np(104, 99, r[:,1])))
    k_ = ss_np(116, 128, r[:,1])[:,None]; nn_ = v*[.8,0,1]; nn_ = nn_/np.linalg.norm(nn_,axis=1,keepdims=True)*(1-k_)+vnorm(v, f)*k_; mv = nn_*push[:,None]
    for k in range(6):
        nb = np.zeros_like(mv); ct = np.zeros(len(v))
        for a_, b_ in ((0,1),(1,2),(2,0),(1,0),(2,1),(0,2)): np.add.at(nb, f[:,a_], mv[f[:,b_]]); np.add.at(ct, f[:,a_], 1)
        av_ = nb/np.maximum(ct,1)[:,None]; mv = np.where((np.linalg.norm(av_,axis=1) > np.linalg.norm(mv,axis=1))[:,None], av_, mv*.5+av_*.5)
    v = v+mv
v = v+(calm(v, 7, f, r)-v)*ss_np(124, 132, r[:,1])[:,None]
n = vnorm(v, f); an_ = np.arctan2(r[:,0], r[:,2]); X = np.abs(r[:,0]); q_ = np.c_[an_*16, r[:,1:2], 0*X]            # small creases: pulled from the shoulders, puckered along the tapes
CR = [(1,1,13.0,128,.50,1.0,8,.55),(1,1,9.5,122,.36,.9,9,.50),(1,1,15.5,117,.95,1.1,6,.28),(-1,1,13.0,127,.62,1.0,8,.55),(-1,1,8.5,120,.30,.9,8,.45),(-1,1,15.5,117,.80,1.1,6,.28),(1,-1,11,131,.52,1.1,9,.60),(-1,-1,11.5,129,.66,1.1,9,.62),(1,-1,6,122,.30,1.0,9,.45),(-1,-1,4.5,125,.22,1.0,10,.45),(1,-1,14.5,120,.85,1.,7,.45),(-1,-1,15,119,.95,1.,7,.45),
  (1,1,5.0,106.5,-.10,.9,4,.35),(-1,1,6.5,107,.12,.9,4,.40),(-1,1,12.5,106,.18,.9,4,.45),(1,-1,4,106.5,.08,1.,4.5,.45),(1,-1,11,106.5,-.16,1.,4.5,.45),(-1,-1,8,106.5,.14,1.,4.5,.45),(-1,-1,14,106.5,-.05,1.,4.5,.40),(1,1,7,95.0,.05,1.,4,.45),(1,1,14,95.5,-.10,1.,4,.45),(-1,1,4.8,95.5,.0,1.,4,.40),(-1,1,11,95.5,.10,1.1,4,.50),(1,-1,5.5,95.5,.05,1.2,4,.50),(1,-1,13,95.5,-.10,1.1,4,.45),(-1,-1,2.5,95.5,.02,1.1,4,.45),(-1,-1,10,95.5,.08,1.2,4,.50)]
fo = 0*X; v0_ = v.copy()
for s_, z_, x0, y0, g_, w_, l_, d in CR:                    # side, front/back, place, height, slant, width, length, depth: a crest with a shallow trough beside it
    a_ = (X-x0)*math.cos(g_)-(r[:,1]-y0)*math.sin(g_)*(1 if y0 > 112 else .6); b_ = (r[:,1]-y0)*math.cos(g_)+(X-x0)*math.sin(g_); u_ = a_/w_
    fo += .70*d*(np.exp(-u_*u_)-.55*np.exp(-((u_-1.9)/1.1)**2))*np.exp(-(b_/l_)**2)*((r[:,0] > 0) == (s_ > 0))*ss_np(-2.5, 2.5, r[:,2]*z_)
nz_ = noise(q_, .30, 2)
for y0 in (106.0, 118.0): fo = fo+.06*np.sin(q_[:,0]*1.9+2.4*nz_+y0)*np.exp(-((r[:,1]-y0)/2.6)**2)*(X > 2.5)
fo = fo*(1-.75*ss_np(5.6,4.2,np.abs(r[:,0]-8.4))*ss_np(4.6,3.3,np.abs(r[:,1]-106.1))*(r[:,2] > 0))
fo = fo+.10*noise(q_*[1,.35,1], .22, 2)*ss_np(134, 124, r[:,1])
v = v+n*(fo*ss_np(.6, 2.6, edist(r, f, lambda b: np.ones(len(b), bool))(r))+.15)[:,None]*(1-.0*X)[:,None]; v = calm(v, 2, f, r)
n = vnorm(v, f); ed = edist(r, f, lambda b: np.ones(len(b), bool)); nb = np.zeros_like(v); ct = np.zeros(len(v))
for a_, b_ in ((0,1),(1,2),(2,0),(1,0),(2,1),(0,2)): np.add.at(nb, f[:,a_], n[f[:,b_]]*0+v[f[:,b_]]); np.add.at(ct, f[:,a_], 1)
cv_ = -((nb/np.maximum(ct,1)[:,None]-v)*n).sum(1); cs_ = v+0
for _ in range(10):
    nb = np.zeros_like(v); nq = np.zeros(len(v))
    for a_, b_ in ((0,1),(1,2),(2,0),(1,0),(2,1),(0,2)): np.add.at(nb, f[:,a_], cs_[f[:,b_]]); np.add.at(nq, f[:,a_], cv_[f[:,b_]])
    cs_ = .3*cs_+.7*nb/np.maximum(ct,1)[:,None]; cv_ = (.6*cv_+.4*nq/np.maximum(ct,1)) if _ < 4 else cv_
hv_ = ((v-cs_)*n).sum(1); SHV = 1+np.clip(hv_*.55, -.34, .10)+np.clip(cv_*2.5, -.14, .08); SHT = cKDTree(r)       # a little shade in the valleys, light on the crests
def shd(base, R_): return L(*base)*SHV[SHT.query(R_)[1]][:,None]
VESTV = (v.copy(), ed(r), r.copy(), f.copy()); vi_, ri_, fi_ = clipm(v, r, f, .14-ed(r)); V, F = shell(vi_, fi_, .13); mk('Vest', V, F, M_vest, np.vstack([shd(PP['vest'], ri_), .55*shd(PP['vest'], ri_)]))        # ends just inside its binding
V, _, F = patch(v, r, f, [lambda r: ed(r)-.72], .09, .30); mk('VestBinding', V, F, M_bind); mk('VestStitch', *iso(v, r, f, lambda r: ed(r)-.50, .115, .025), M_zip)
hz = lambda y0, w: (lambda r: np.abs(r[:,1]-y0)-w)
vt = lambda x0, w: (lambda r: np.abs(np.abs(r[:,0])-x0)-w); notz = lambda r: np.where(r[:,2] > 0, 1.0-np.abs(r[:,0]), -9)
for y0 in (99.7, 112.4):
    V, _, F = patch(v, r, f, [hz(y0, 2.5), notz], .13, .15); mk('VestTrim', V, F, M_lime, shd(PP['trim'], _))
    V, _, F = patch(v, r, f, [hz(y0, 1.8), notz], .23, .12); mk('VestTape', V, F, M_refl, shd((.52,.53,.54), _))
    for k in (1.62,): mk('VestStitch', *iso(v, r, f[notz(r[f].mean(1)) < -.3], hz(y0, k), .25, .025), M_badge)
up_ = lambda r: 114.7-r[:,1]; VX = 10.7+.4*(PP['vestx']-21.5)
V, _, F = patch(v, r, f, [vt(VX, 1.9), up_], .11, .13); mk('VestTrim', V, F, M_lime, shd(PP['trim'], _))
V, _, F = patch(v, r, f, [vt(VX, 1.32), up_], .22, .13); mk('VestTape', V, F, M_refl, shd((.52,.53,.54), _))
fr_ = lambda r: 2-r[:,2]
V, _, F = patch(v, r, f, [lambda r: np.abs(r[:,0])-1.15, fr_], .10, .12); mk('ZipTape', V, F, M_zip)
zl_ = (np.abs(r[:,0]) < 1.2)&(r[:,2] > 0); zy_ = np.arange(r[zl_][:,1].min()+.5, r[zl_][:,1].max()-1.6, .40); ZV, ZF = [], []; W_ = [(lambda w: (w@v[zl_]/w.sum(), nrm(w@n[zl_])))(np.exp(-((r[zl_][:,1]-y)/.5)**2-(r[zl_][:,0]/.5)**2)) for y in zy_]
for k in range(1, len(W_)-1):                                # teeth, one by one, left and right in turn
    t_ = nrm(W_[k+1][0]-W_[k-1][0]); m_ = W_[k][1]; m_ = nrm(m_-t_*(m_@t_)); s_ = nrm(np.cross(t_, m_)); V, F = box(W_[k][0]+m_*.27+s_*(.11 if k%2 else -.11), (.50,.24,.16), np.stack([s_, t_, m_], 1), .04); ZF.append(F+len(ZV)*len(V)); ZV.append(V)
mk('ZipTeeth', np.vstack(ZV), np.vstack(ZF), M_metal)
pkt = lambda r: np.maximum(np.maximum(np.abs(r[:,0]-8.4)-4.0, np.abs(r[:,1]-106.1)-2.9), 1-r[:,2])                         # small pocket between the tapes
V, _, F = patch(v, r, f, [pkt], .30, .26); mk('VestPocket', V, F, M_vest, shd(PP['vest'], _)); V, _, F = patch(v, r, f, [pkt, lambda r: 108.2-r[:,1]], .36, .20); mk('VestPocketHem', V, F, M_bind); mk('VestStitch', *iso(v, r, f, lambda r: pkt(r)+.35, .33, .03), M_thr3)
# shirt under the vest stays under it
_t = sc.objects['Tee'].data; _a = np.empty(len(_t.vertices)*3); _t.vertices.foreach_get('co', _a); _a = _a.reshape(-1,3); _p = np.c_[_a[:,0], _a[:,2], -_a[:,1]]*100; _d, _i = cKDTree(v).query(_p); _e = cKDTree(v[np.unique(border(f))]).query(v)[0][_i]
_s = np.clip(((_p-v[_i])*n[_i]).sum(1)+.30, 0, 1.2)*(_d < 1.5)*ss_np(.6, 1.6, _e); _p = _p-n[_i]*_s[:,None]; _t.vertices.foreach_set('co', (np.c_[_p[:,0], -_p[:,2], _p[:,1]]*.01).ravel()); _t.update()
# zip pull, radio on the right-hand strap
def on(x, y, zs=1):
    k = np.where(r[:,2]*zs > 0)[0]; i = k[np.argmin((r[k,0]-x)**2+(r[k,1]-y)**2)]; return v[i], n[i]
zy = r[(np.abs(r[:,0]) < .5)&(r[:,2] > 0)][:,1].max(); a_, b_ = on(0, zy-1.2); mk('ZipPull', *box(a_+b_*.35+L(0,-1.2,.05), (.55,2.3,.16), bev=.07), M_metal); mk('ZipSlider', *box(a_+b_*.28, (.8,1.1,.4), bev=.12), M_metal)
def collar_grid(K, dense=1):
    """collar: a strip round the neckline that stands up, folds over and lies on shirt and vest. K steps round the neck"""
    sv, sr, sf = SV_; b = np.unique(border(sf)); b = b[(sr[b][:,1] > NKY)&(np.abs(sr[b][:,0]) < 16)]; B = sv[b]; th = np.arctan2(B[:,0], B[:,2]+1.6); o_ = np.argsort(th); th, B = th[o_], B[o_]; th = np.r_[th-2*math.pi, th, th+2*math.pi]; B = np.vstack([B]*3)
    jk = _c == 'jacket'; g0 = .16 if jk else .10; T = np.r_[np.linspace(g0, 2*math.pi-g0, K)]; Bq = np.stack([np.convolve(np.interp(np.r_[T], th, B[:,i]), [1], 'same') for i in range(3)], 1)
    for _ in range(3): Bq[1:-1] = .5*Bq[1:-1]+.25*(Bq[2:]+Bq[:-2])
    out = np.stack([np.sin(T), 0*T, np.cos(T)], 1); fr = np.exp(-(np.minimum(T, 2*math.pi-T)/.62)**2); h = (1.25 if jk else 1.0); st = np.stack([h*np.ones(K)]*1, 0)[0]
    fall = (3.9 if jk else 3.3)+fr*(2.6 if jk else 3.0)
    S = [(.15,-.9),(-.7,.8),(-1.3,2.0),(-1.55,3.1),(-1.35,3.6),(-.85,3.65)]; pts = [Bq+out*(a*(.25 if jk else 1))+np.c_[0*T, b*st*(1-.25*fr), 0*T] for a, b in S]; e = pts[-1]; n_ = 5
    for i in range(1, n_+1): k = i/n_; pts.append(e+out*(.35+.55*k*fall*(1-.25*fr))[:,None]+np.c_[0*T, -k*fall*.92, 0*T]+np.c_[np.sin(T)*0+np.where(T < math.pi, 1, -1)*fr*.9*k, 0*T, 0*T])
    if dense > 1: A = np.array(pts); A = curve(A.reshape(len(A), -1), dense*(len(A)-1)+1).reshape(-1, K, 3)
    else: A = np.array(pts)
    m = len(A); fold = m*5.2/11; O = A.reshape(-1,3); lay = np.repeat(np.arange(m), K); nk = O-HO
    for _ in range(4):                                      # off the neck, over the cloth below
        d = np.array([head_sdf(*p) for p in O-HO]); g = np.array([[head_sdf(*(p+e_)) - head_sdf(*(p-e_)) for e_ in np.eye(3)*.05] for p in O-HO])/.1; g /= np.linalg.norm(g,axis=1,keepdims=True)+1e-9; O = O+g*np.clip(.45-d, 0, 2)[:,None]*(O[:,1] > 146)[:,None]
        for (cv_, cn_), gap in ((SHN, .30 if dense > 1 else .50), (VSN, .45 if dense > 1 else .75)):
            dd, ii = cKDTree(cv_).query(O, k=4); s_ = ((O[:,None]-cv_[ii])*cn_[ii]).sum(2).mean(1); O = O+cn_[ii].mean(1)*(np.where((lay > fold)&(dd[:,0] < 2.5), np.clip(gap-s_, 0, 3), 0))[:,None]
    A = O.reshape(m, K, 3)
    for _ in range(int(3*(K/60)**2)+1): A[:,1:-1] = .5*A[:,1:-1]+.25*(A[:,2:]+A[:,:-2])
    O = A.reshape(-1,3)
    i, j = np.meshgrid(np.arange(m-1), np.arange(K-1), indexing='ij'); a = (i*K+j).ravel(); F = np.vstack([np.c_[a, a+1, a+K+1], np.c_[a, a+K+1, a+K]]); return O, F, np.repeat(np.linspace(0,1,m), K), np.tile(np.linspace(0,1,K), m)
if _c:
    SHN = (SV_[0], vnorm(SV_[0], SV_[2])); VSN = (v, n); cg, cF, cs, ct = collar_grid(140, 5); n2 = vnorm(cg, cF)
    N_ = len(cg); V = np.vstack([cg+n2*.08, cg-n2*.08]); mk('Collar', V, np.vstack([cF, cF[:, ::-1]+N_]), M_tee); mk('CollarStitch', *iso(cg-n2*.0, np.c_[cs, ct, cs], cF, lambda r: r[:,0]-.94, -.12, .03), M_thr2); mk('CollarStitch', *iso(cg, np.c_[cs, ct, cs], cF, lambda r: r[:,0]-.94, .12, .03), M_thr2)
    if _c == 'shirt':
        sv, sr, sf = SV_; sn = vnorm(sv, sf)
        for y in (147., 139.5, 132., 124.5):
            k = np.where(sr[:,2] > 0)[0]; i_ = k[np.argmin((sr[k,0]-.2)**2+(sr[k,1]-y)**2)]; z_ = nrm(sn[i_]); x_ = nrm(np.cross(L(0,1,0), z_)); mk('TeeButton', *tubem([sv[i_]+z_*a for a in (.15,.30,.38)], .58, 16), M_btn)
if 'radio' in PP['extras']:
    a_, b_ = on(-11.2, 125); fw = nrm(b_); sd = nrm(np.cross(L(0,1,0), fw)); up2 = np.cross(fw, sd); Rr = np.stack([sd, up2, fw], 1); c0 = a_+fw*1.5
    mk('Radio', *box(c0, (5.4,9.6,2.7), Rr, .45), M_black); mk('RadioFace', *box(c0+fw*1.38+up2*1.2, (3.9,4.2,.18), Rr, .07), M_zip)
    for i in range(6): mk('RadioGrille', *box(c0+fw*1.49+up2*(2.6-.55*i), (3.0,.18,.10), Rr, .03), M_black)
    V, F = tubem([c0+up2*(4.6+k)-sd*1.6 for k in (0,2,4,6.5)], .42, 12); mk('RadioAntenna', V, F, M_black); V, F = tubem([c0+up2*(4.6+k)+sd*1.4 for k in (0,.5,1.1)], .62, 14); mk('RadioKnob', V, F, M_black)
    mk('RadioClip', *box(c0-fw*1.5, (2.2,6,.5), Rr, .12), M_metal)
# ---------- boots
D = np.load(SHAPE+'boot.npz'); uv, uf = D['uv'], D['uf']; q = uv
bc = np.tile(L(*PP['boot']), (len(uv),1))*(1+.22*noise(q,.25,4)[:,None]); toe = ss_np(-.05,.05,q[:,2]-(10.6+.10*q[:,0]**2-.32*(q[:,1]-4))); bc *= 1-.22*toe[:,None]
sc_ = ss_np(.18,.55,noise(q+50,.55,4))*ss_np(6.5,3,q[:,1])*ss_np(8,16,q[:,2]); bc = bc*(1-.45*sc_[:,None])+.45*sc_[:,None]*L(*PP['scuff']); bc *= 1-.35*ss_np(4,2.6,q[:,1])[:,None]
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
