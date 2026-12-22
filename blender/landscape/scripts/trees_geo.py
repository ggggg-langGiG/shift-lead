"""Trees and bushes, modelled from code (Blender frame: Z up, metres, origin on the ground at the trunk).
Levels: src (Unreal), near, mid = leaf cards with a small cut-out texture + a real trunk and limbs;
far = pictures of the near tree on three crossed sheets (one material)."""
import bpy, math, random
from mathutils import Vector as V
CELL = {'conifer': (0, .5), 'broad': (.5, .5), 'birch': (0, 0), 'grass': (.5, 0)}     # corner of each picture in foliage.png
KINDS = {  # real size of the model (height), shape in parts of the height, as buildForest draws them
 'pine-a':  dict(t='con', H=14, r=.235, z0=.17, tiers=9,  trunk=.02, seed=1),
 'pine-b':  dict(t='con', H=14, r=.215, z0=.24, tiers=7,  trunk=.02, seed=2),
 'spruce':  dict(t='con', H=19, r=.15,  z0=.07, tiers=15, trunk=.019, seed=3),
 'sapling': dict(t='con', H=4.5, r=.22, z0=.10, tiers=6,  trunk=.02, seed=4, few=.55),
 'leafy-a': dict(t='brd', H=11.5, c=.64, R=(.29, .27, .33), lumps=12, lump=.125, trunk=.024, tex='broad', card=.085, seed=5),
 'leafy-b': dict(t='brd', H=11.5, c=.66, R=(.37, .34, .27), lumps=15, lump=.12, trunk=.026, tex='broad', card=.085, seed=6),
 'birch':   dict(t='brd', H=10.5, c=.68, R=(.17, .16, .30), lumps=12, lump=.085, trunk=.016, tex='birch', card=.072, seed=7),
 'bush-a':  dict(t='bsh', H=1.35, R=(1.0, .95), lumps=9, lump=.42, tex='broad', card=.26, seed=8, few=.5),
 'bush-b':  dict(t='bsh', H=1.15, R=(1.08, .9), lumps=10, lump=.36, tex='birch', card=.27, seed=9, few=.5)}
BUDGET = {'near': 1500, 'mid': 300, 'src': 9000}

class Geo:
    def __init__(s): s.v = []; s.f = []; s.n = []; s.uv = []; s.c = []; s.m = []
    def poly(s, idx, N, U, C, mat):
        s.f.append(idx); s.n += [tuple(n) for n in N]; s.uv += U; s.c += C; s.m.append(mat)
    def tris(s): return sum(len(f)-2 for f in s.f)
    def mesh(s, name, mats, smooth=True):
        m = bpy.data.meshes.new(name); m.from_pydata(s.v, [], s.f); m.update()
        u = m.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', [x for p in s.uv for x in p])
        a = m.color_attributes.new('Tint', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', [x for c in s.c for x in ((c, c, c, 1) if not hasattr(c, '__len__') else (*c, 1))])
        m.color_attributes.active_color = a; m.color_attributes.render_color_index = 0
        for q in mats: m.materials.append(q)
        m.polygons.foreach_set('material_index', s.m); m.polygons.foreach_set('use_smooth', [True]*len(m.polygons))
        m.normals_split_custom_set([tuple(V(n).normalized()) for n in s.n]); return bpy.data.objects.new(name, m)

def quad(g, P, N, cell, C, uvs=((0, 0), (1, 0), (1, 1), (0, 1)), mat=0):
    """one leaf card; wound so its front faces the way its (rounded) normals point"""
    a, b = CELL[cell]; U = [(a+.5*u, b+.5*v) for u, v in uvs]; P = [V(p) for p in P]; i = len(g.v); idx = list(range(i, i+len(P))); g.v += [tuple(p) for p in P]
    if (P[1]-P[0]).cross(P[2]-P[0]).dot(sum(N, V((0, 0, 0)))) < 0: idx.reverse(); N = N[::-1]; U.reverse(); C = C[::-1]
    g.poly(idx, N, U, C, mat)

def tube(g, pts, rad, sides, u0, u1, vscale, shade=(1, 1), mat=1, cap=False):
    """a trunk or limb along pts"""
    base = len(g.v); up = V((0, 0, 1)); L = 0; ns = []
    for i, p in enumerate(pts):
        d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); x = d.cross(V((0, 1, 0)) if abs(d.y) < .9 else V((1, 0, 0))).normalized(); y = d.cross(x)
        if i: L += (p-pts[i-1]).length
        for k in range(sides+1):
            a = 2*math.pi*k/sides; n = x*math.cos(a)+y*math.sin(a); g.v.append(tuple(p+n*rad[i])); ns.append((n, (u0+(u1-u0)*k/sides, L*vscale)))
    S = sides+1
    for i in range(len(pts)-1):
        for k in range(sides):
            q = [i*S+k, i*S+k+1, (i+1)*S+k+1, (i+1)*S+k]; t = [shade[0]+(shade[1]-shade[0])*(j//S)/(len(pts)-1) for j in q]
            a, b, c = (V(g.v[base+q[j]]) for j in (0, 1, 2))
            if (b-a).cross(c-a).dot(ns[q[0]][0]+ns[q[1]][0]) < 0: q.reverse(); t.reverse()
            g.poly([base+j for j in q], [ns[j][0] for j in q], [ns[j][1] for j in q], t, mat)

def conifer(kind, lvl):
    K = KINDS[kind]; H = K['H']; R = random.Random(K['seed']*10); g = Geo(); few = K.get('few', 1)
    sides, rings = {'src': (16, 14), 'near': (8, 5), 'mid': (5, 2)}[lvl]
    lean = V((R.uniform(-.012, .012), R.uniform(-.012, .012), 0))*H
    at = lambda t: V((0, 0, H*t))+lean*math.sin(t*3)
    tr = K['trunk']*H; pts = [at(i/rings*.93) for i in range(rings+1)]; pts[0].z = -.35
    rad = [tr*(1-.93*(i/rings))*(1.35 if i == 0 else 1) for i in range(rings+1)]
    tube(g, pts, rad, sides, 0, .5, .35, (.85, .12))
    left = BUDGET[lvl]*(few if lvl == 'near' else 1)-g.tris()-(12 if lvl != 'src' else 0); per = {'src': 8, 'near': 4, 'mid': 2}[lvl]; n = int(left/per); z0, r0 = K['z0'], K['r']
    # heights: more branches where the tree is wide, gathered in tiers (whorls) like the real thing
    for i in range(n):
        t = 1-(1-(i+.5)/n*.997)**(.62 if lvl != 'mid' else .74); w = K['tiers']; tt = (math.floor(t*w)+.5+(t*w % 1-.5)*(.86 if 'pine' in kind else .95))/w; t = tt if lvl != 'mid' else t
        a = i*2.39996+R.uniform(-.25, .25); z = z0+(.985-z0)*t
        prof = (1-t)**.82*(.82+.18*math.sin(min(1, t*6)*math.pi/2)); ragged = R.uniform(.72, 1.08)
        L = max(.045, prof*r0*ragged+.022)*H*{'src': 1, 'near': 1.03, 'mid': 1.12}[lvl]
        wd = L*{'src': .52, 'near': .74, 'mid': .95}[lvl]*(1+(.5 if lvl != 'mid' else -.2)*t)
        rise = (.34-.62*(1-t)) if 'pine' in kind else (.25-.75*(1-t))                       # low branches droop, top ones reach up
        rise += R.uniform(-.13, .13); out = V((math.cos(a), math.sin(a), 0)); d = (out+V((0, 0, rise))).normalized(); side = d.cross(V((0, 0, 1))).normalized(); upn = side.cross(d)
        roll = R.uniform(-.55, .55) if lvl != 'mid' else R.uniform(-.8, .8); side, upn = side*math.cos(roll)+upn*math.sin(roll), upn*math.cos(roll)-side*math.sin(roll)
        b = at(z)+out*tr*.3; nseg = 2 if lvl == 'src' else 1; ao = .80+.20*t; N = (out*.62+V((0, 0, .62))+upn*.35).normalized(); jit = R.uniform(.88, 1.1)
        def pt(k, s): q = k/nseg; return b+d*L*q+side*s*wd/2-upn*(abs(s)*wd*.17)-V((0, 0, 1))*(L*.10*q*q)
        col = lambda k: min(1, ao*jit*(.42+.58*(k/nseg)))
        if lvl == 'mid':
            q = [pt(0, -1), pt(0, 1), pt(1, 1), pt(1, -1)]; quad(g, q, [(N-side*.2).normalized(), (N+side*.2).normalized()]*1+[(N+side*.2).normalized(), (N-side*.2).normalized()], 'conifer', [col(0), col(0), col(1), col(1)]); continue
        for k in range(nseg):
            for s in (-1, 1):
                quad(g, [pt(k, 0), pt(k, s), pt(k+1, s), pt(k+1, 0)], [(N+side*s*.25).normalized()]*4, 'conifer', [col(k), col(k), col(k+1), col(k+1)],
                     [(.5, k/nseg), (.5+.5*s, k/nseg), (.5+.5*s, (k+1)/nseg), (.5, (k+1)/nseg)])
    for i in range(3 if lvl != 'src' else 0):         # dark upright sheets inside, so the thin top doesn't show bare trunk
        a = i*math.pi/3+.4; x = V((math.cos(a), math.sin(a), 0)); b = at(z0+(.30 if lvl == 'near' else .05)*(1-z0)); e = at(.97); w = r0*H*(.42 if lvl == 'near' else .78)
        quad(g, [b-x*w, b+x*w, e+x*w, e-x*w], [(V((-x.y, x.x, 0))*.5-x*.4+V((0, 0, .7))).normalized(), (V((-x.y, x.x, 0))*.5+x*.4+V((0, 0, .7))).normalized()]*1+[(V((-x.y, x.x, 0))*.5+x*.2+V((0, 0, .8))).normalized()]*2, 'conifer', [.42]*2+[.62]*2)
    for i in range(3):                                # the leading shoot
        a = i*2.1; x = V((math.cos(a), math.sin(a), 0)); w = .022*H; b = at(.9); e = at(1.0)
        quad(g, [b-x*w, b+x*w, e+x*w, e-x*w], [(V((-x.y, x.x, 0))*.6+V((0, 0, .8))).normalized()]*4, 'conifer', [.9]*4)
    return g

def broad(kind, lvl):
    K = KINDS[kind]; H = K['H']; R = random.Random(K['seed']*10); g = Geo(); bush = K['t'] == 'bsh'; few = K.get('few', 1); up = V((0, 0, 1))
    E = V((K['R'][0], K['R'][1], .62*H)) if bush else V(K['R'])*H; C = V((0, 0, H*.40)) if bush else V((0, 0, K['c']*H)); lr = K['lump']*(1 if bush else H)
    lumps = []
    for i in range(K['lumps']):                       # lumps spread evenly over an egg shape
        y = 1-2*(i+.5)/K['lumps']; a = i*2.39996+R.uniform(-.3, .3); q = math.sqrt(1-y*y)*R.uniform(.92, 1.05); r = lr*R.uniform(.85, 1.25)
        p = V((math.cos(a)*q, math.sin(a)*q, y)); lumps.append((C+V((p.x*(E.x-r*.85), p.y*(E.y-r*.85), p.z*(E.z-r*.8))), r))
    lumps.append((C+V((0, 0, E.z*.15)), min(E)*.62))
    birch = kind == 'birch'; u0, u1 = (.5, 1) if birch else (0, .5)
    if not bush:
        tr = K['trunk']*H; sides, rings = {'src': (18, 12), 'near': (9, 5), 'mid': (5, 2)}[lvl]; topz = (.86 if birch else .62)*H
        bend = V((R.uniform(-.03, .03), R.uniform(-.03, .03), 0))*H; at = lambda t: V((0, 0, topz*t))+bend*math.sin(t*2.6)
        pts = [at(i/rings) for i in range(rings+1)]; pts[0].z = -.35; rad = [tr*(1-.62*i/rings)*(1.5 if i == 0 else 1) for i in range(rings+1)]
        if birch: rad = [tr*(1-.85*i/rings)*(1.25 if i == 0 else 1) for i in range(rings+1)]
        tube(g, pts, rad, sides, u0, u1, .3, (.9, .6))
        ls, lr_, nl = {'src': (8, 6, 99), 'near': (4, 2, 7), 'mid': (3, 1, 3)}[lvl]
        for p, r in sorted(lumps[:-1], key=lambda q: q[0].z)[:nl]:
            t = max(.42, min(.9, (p.z-(.28*H if not birch else .12*H))/topz)); b = at(t); e = b+(p-b)*.9; L = (e-b).length
            tube(g, [b+(e-b)*(i/lr_)+up*(-.10*L*math.sin(i/lr_*math.pi)) for i in range(lr_+1)], [tr*(.42 if not birch else .5)*(1-.75*i/lr_) for i in range(lr_+1)], ls, u0, u1, .3, (.62, .42))
    elif lvl != 'mid':
        for i in range(12 if lvl == 'src' else 6):
            a = i*2.4; e = V((math.cos(a)*.6, math.sin(a)*.6, H*.62)); tube(g, [V((math.cos(a)*.08, math.sin(a)*.08, -.1)), e*.5+up*.05, e], [.022, .016, .006], 4, 0, .5, 1, (.7, .4))
    n = int((BUDGET[lvl]*(few if lvl != 'src' else .5 if bush else 1)*(1.25 if bush and lvl == 'mid' else 1)-g.tris())/2); size = K['card']*(1.08 if lvl == 'mid' else 1)*(1 if bush else H)*{'src': .62, 'near': 1.28, 'mid': 2.45}[lvl]
    W = [r*r for _, r in lumps]; W[-1] *= (.9 if lvl == 'mid' else .5); tot = sum(W); made = 0; i = 0
    def inside(p, me): return any(j != me and (p-c).length < r*.80 for j, (c, r) in enumerate(lumps))
    lo, hi = C.z-E.z, C.z+E.z
    while made < n and i < n*20:
        i += 1; j = R.choices(range(len(lumps)), W)[0]; c, r = lumps[j]
        y = R.uniform(-1, 1); a = R.uniform(0, 2*math.pi); q = math.sqrt(1-y*y); nn = V((q*math.cos(a), q*math.sin(a), y)); p = c+nn*r*(R.uniform(.80, 1.14) if lvl != 'mid' else R.uniform(.75, .98))
        if inside(p, j) or (bush and p.z < size*.28): continue
        o = V(((p.x-C.x)/E.x, (p.y-C.y)/E.y, (p.z-C.z)/E.z)); depth = min(1, o.length); env = V((o.x/E.x, o.y/E.y, o.z/E.z)).normalized()
        N = (nn*.45+env*.55+up*.22).normalized(); f = (nn+V((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1)))*.42).normalized()
        x = f.cross(V((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1)))).normalized(); y_ = f.cross(x); s = size*R.uniform(.8, 1.2)/2
        h = (p.z-lo)/(hi-lo); ao = min(1, (.50+.5*depth**2)*(.62+.38*h)*(.74+.26*max(0, nn.z*.6+.4))*R.uniform(.9, 1.14)*1.12)
        P = [p-x*s-y_*s, p+x*s-y_*s, p+x*s+y_*s, p-x*s+y_*s]; NN = [(N+(z-p)*(.35/s)).normalized() for z in P]
        quad(g, P, NN, K['tex'], [ao]*4); made += 1
    return g

def far(kind, rect, size):
    """rect = its picture in treefar.png (u0,v0,u1,v1), size = (width, height) in metres. Each sheet has its own front and back, so both light properly."""
    g = Geo(); W, H = size; u0, v0, u1, v1 = rect; con = KINDS[kind]['t'] == 'con'; bush = KINDS[kind]['t'] == 'bsh'
    rows = [(-.0, 1), (.42, .80), (1, .20)] if con else [(0, 1), (.55, 1), (1, .78)]
    for k in range(2 if bush else 3):
        a = math.pi*k/(2 if bush else 3)+.3
        for sg in (1, -1):
            x = V((math.cos(a), math.sin(a), 0)); f = V((-math.sin(a), math.cos(a), 0))*sg; b = len(g.v); nn = []; uu = []; cc = []
            for t, w in rows:
                for s in (-1, 0, 1):
                    g.v.append(tuple(x*(s*w*W/2)+f*.012*(H/10)+V((0, 0, t*H)))); nn.append((f*.75+x*s*.75+V((0, 0, .25+.55*t))).normalized())
                    uu.append((u0+(u1-u0)*(.5+.5*s*w), v0+(v1-v0)*t)); cc.append(1)
            for i in range(len(rows)-1):
                for j in range(2):
                    q = [i*3+j, i*3+j+1, i*3+j+4, i*3+j+3]
                    if sg > 0: q.reverse()       # x cross up = -f
                    g.poly([b+z for z in q], [nn[z] for z in q], [uu[z] for z in q], [1]*4, 0)
    return g

def build(kind, lvl): return (conifer if KINDS[kind]['t'] == 'con' else broad)(kind, lvl)
