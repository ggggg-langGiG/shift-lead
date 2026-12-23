"""Trees and bushes, modelled from code (Blender frame: Z up, metres, origin on the ground at the trunk).
Levels: src (Unreal), near, mid = leaf cards with a small cut-out texture + a real trunk and limbs;
far = pictures of the near tree on three crossed sheets (one material)."""
import bpy, math, random
from mathutils import Vector as V
CELL = {'conifer': (0, 0, .5, 1), 'conifer2': (.5, 0, .5, 1), 'tall': (0, .5, .5, .5), 'short': (.5, .5, .5, .5), 'dry': (0, 0, .5, .5), 'thin': (.5, 0, .5, .5)}     # corner and size of each picture (first two in foliage.png, the rest in grassblades.png)
KINDS = {  # H = real height of the model; the rest in parts of the height
 'pine-a':     dict(t='con', H=14, r=.235, z0=.17, tiers=9,  trunk=.02, seed=1),                       # the full, wide one
 'pine-b':     dict(t='con', H=14, r=.215, z0=.24, tiers=7,  trunk=.02, seed=2),                       # bare foot
 'pine-tall':  dict(t='con', H=18, r=.155, z0=.43, tiers=7,  trunk=.016, seed=11, round=.62, stubs=9), # bare lower trunk, crown up high
 'pine-slim':  dict(t='con', H=12, r=.145, z0=.09, tiers=11, trunk=.016, seed=12),
 'pine-young': dict(t='con', H=5.5, r=.30, z0=.03, tiers=6,  trunk=.02, seed=13, few=.8),              # bushy, green to the ground
 'spruce':     dict(t='con', H=19, r=.15,  z0=.07, tiers=15, trunk=.019, seed=3),
 'sapling':    dict(t='con', H=4.5, r=.22, z0=.10, tiers=6,  trunk=.02, seed=4, few=.55),
 'bush-a':     dict(t='bsh', H=1.1, R=1.0, seed=8, few=.5),                                            # low needle shrubs (juniper)
 'bush-b':     dict(t='bsh', H=.8, R=1.1, seed=9, few=.5)}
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
    a, b, cw, ch = CELL[cell]; U = [(a+cw*u, b+ch*v) for u, v in uvs]; P = [V(p) for p in P]; i = len(g.v); idx = list(range(i, i+len(P))); g.v += [tuple(p) for p in P]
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
    if lvl != 'mid': tube(g, pts, rad, sides, 0, .5, .35, (.85, .12))      # (mid shows its trunk on the upright pictures, see far)
    for i in range(K.get('stubs', 0) if lvl != 'mid' else 0):      # dead branch stubs on a bare trunk
        a = i*2.4; o = V((math.cos(a), math.sin(a), 0)); p = at(K['z0']*(.35+.62*i/K['stubs'])); L = H*R.uniform(.015, .045); tube(g, [p, p+o*(L+tr)+V((0, 0, -.15*L))], [tr*.16, tr*.05], 3, 0, .5, .35, (.5, .4))
    left = BUDGET[lvl]*(few if lvl == 'near' else 1)-(48 if lvl == 'mid' else 0)-g.tris()-(12 if lvl == 'near' else 6); per = {'src': 8, 'near': 4, 'mid': 2}[lvl]; n = int(left/per); z0, r0 = K['z0'], K['r']
    # heights: more branches where the tree is wide, gathered in tiers (whorls) like the real thing
    for i in range(n):
        t = 1-(1-(i+.5)/n*.997)**(.62 if lvl != 'mid' else .74); w = K['tiers']; tt = (math.floor(t*w)+.5+(t*w % 1-.5)*(.86 if 'pine' in kind else .95))/w; t = tt if lvl != 'mid' else t
        a = i*2.39996+R.uniform(-.25, .25); z = z0+(.985-z0)*t
        prof = (1-t)**K.get('round', .82)*(.62+.38*min(1, t*5) if 'round' in K else 1)*(.82+.18*math.sin(min(1, t*6)*math.pi/2)); ragged = R.uniform(.72, 1.08)
        L = max(.045, prof*r0*ragged+.022)*H*{'src': 1, 'near': 1.03, 'mid': 1.12}[lvl]
        wd = L*{'src': .52, 'near': .74, 'mid': .95}[lvl]*(1+(.5 if lvl != 'mid' else -.2)*t)
        rise = (.34-.62*(1-t)) if 'pine' in kind else (.25-.75*(1-t))                       # low branches droop, top ones reach up
        rise += R.uniform(-.13, .13); out = V((math.cos(a), math.sin(a), 0)); d = (out+V((0, 0, rise))).normalized(); side = d.cross(V((0, 0, 1))).normalized(); upn = side.cross(d)
        roll = R.uniform(-.55, .55) if lvl != 'mid' else R.uniform(-.8, .8); side, upn = side*math.cos(roll)+upn*math.sin(roll), upn*math.cos(roll)-side*math.sin(roll)
        b = at(z)+out*tr*.3; nseg = 2 if lvl == 'src' else 1; ao = .80+.20*t; N = (out*.62+V((0, 0, .62))+upn*.35).normalized(); jit = R.uniform(.88, 1.1); cell = 'conifer' if R.random() < .6 else 'conifer2'
        def pt(k, s): q = k/nseg; return b+d*L*q+side*s*wd/2-upn*(abs(s)*wd*.17)-V((0, 0, 1))*(L*.10*q*q)
        col = lambda k: min(1, ao*jit*(.42+.58*(k/nseg)))
        if lvl == 'mid':
            q = [pt(0, -1), pt(0, 1), pt(1, 1), pt(1, -1)]; quad(g, q, [(N-side*.2).normalized(), (N+side*.2).normalized()]*1+[(N+side*.2).normalized(), (N-side*.2).normalized()], cell, [col(0), col(0), col(1), col(1)]); continue
        for k in range(nseg):
            for s in (-1, 1):
                quad(g, [pt(k, 0), pt(k, s), pt(k+1, s), pt(k+1, 0)], [(N+side*s*.25).normalized()]*4, cell, [col(k), col(k), col(k+1), col(k+1)],
                     [(.5, k/nseg), (.5+.5*s, k/nseg), (.5+.5*s, (k+1)/nseg), (.5, (k+1)/nseg)])
    for i in range(3 if lvl == 'near' else 0):         # dark upright sheets inside, so the thin top doesn't show bare trunk
        a = i*math.pi/3+.4; x = V((math.cos(a), math.sin(a), 0)); b = at(z0+(.30 if lvl == 'near' else .05)*(1-z0)); e = at(.97); w = r0*H*(.42 if lvl == 'near' else .78)
        quad(g, [b-x*w, b+x*w, e+x*w, e-x*w], [(V((-x.y, x.x, 0))*.5-x*.4+V((0, 0, .7))).normalized(), (V((-x.y, x.x, 0))*.5+x*.4+V((0, 0, .7))).normalized()]*1+[(V((-x.y, x.x, 0))*.5+x*.2+V((0, 0, .8))).normalized()]*2, 'conifer', [.42]*2+[.62]*2)
    for i in range(3):                                # the leading shoot
        a = i*2.1; x = V((math.cos(a), math.sin(a), 0)); w = .022*H; b = at(.9); e = at(1.0)
        quad(g, [b-x*w, b+x*w, e+x*w, e-x*w], [(V((-x.y, x.x, 0))*.6+V((0, 0, .8))).normalized()]*4, 'conifer', [.9]*4)
    return g

def shrub(kind, lvl):
    """a low, ragged needle bush: sprays fanning up and out from a few stems, never a ball"""
    K = KINDS[kind]; H, W = K['H'], K['R']; R = random.Random(K['seed']*10); g = Geo(); per = {'src': 8, 'near': 4, 'mid': 2}[lvl]; n = int(BUDGET[lvl]*{'src': .5, 'near': K['few'], 'mid': .5}[lvl]/per)
    arms = [(i*2*math.pi/7+R.uniform(-.35, .35), R.uniform(.62, 1.12), R.uniform(.6, 1.15)) for i in range(7)]      # each main stem has its own reach and height
    for i in range(n):
        q = (i+.5)/n; am, rw, rh = arms[i % 7]; a = am+R.gauss(0, .30); el = math.asin(min(.97, .06+.92*q)); out = V((math.cos(a), math.sin(a), 0)); d = (out*math.cos(el)+V((0, 0, math.sin(el)))).normalized()
        reach = 1/math.sqrt((math.cos(el)/(W*rw))**2+(math.sin(el)/(H*rh))**2)*R.uniform(.70, 1.08); L = max(.18, reach*{'src': .48, 'near': .62, 'mid': .72}[lvl]); b = d*max(0, reach-L); b.z = max(b.z, .02); wd = L*{'src': .5, 'near': .80, 'mid': 1.1}[lvl]
        side = d.cross(V((0, 0, 1))).normalized(); up = side.cross(d); ro = R.uniform(-.9, .9); side, up = side*math.cos(ro)+up*math.sin(ro), up*math.cos(ro)-side*math.sin(ro)
        N = (d*.8+V((0, 0, .45))).normalized(); cell = 'conifer2' if R.random() < .6 else 'conifer'; J = R.uniform(.85, 1.12); ns = 2 if lvl == 'src' else 1; c = lambda t: min(1, J*(.30+.66*t)*(.70+.30*q))
        pt = lambda t, s: b+d*L*t+side*s*wd/2-up*abs(s)*wd*.15+V((0, 0, .16*L*t*t))
        for k in range(ns):
            t0, t1 = k/ns, (k+1)/ns
            for s0, s1 in (((-1, 1),) if lvl == 'mid' else ((-1, 0), (0, 1))): quad(g, [pt(t0, s0), pt(t0, s1), pt(t1, s1), pt(t1, s0)], [N]*4, cell, [c(t0)]*2+[c(t1)]*2, ((.5+s0/2, t0), (.5+s1/2, t0), (.5+s1/2, t1), (.5+s0/2, t1)))
    return g

def far(kind, rect, size, g=None, mat=0, shade=1):
    """rect = its picture in treefar.png (u0,v0,u1,v1), size = (width, height) in metres. Each sheet has its own front and back, so both light properly.
    Given a mid tree (g), the same sheets go inside it, a little darker, so it never looks thin."""
    g = g or Geo(); W, H = size; u0, v0, u1, v1 = rect; con = KINDS[kind]['t'] == 'con'; bush = KINDS[kind]['t'] == 'bsh'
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
                    g.poly([b+z for z in q], [nn[z] for z in q], [uu[z] for z in q], [shade]*4, mat)
    return g

def build(kind, lvl): return (conifer if KINDS[kind]['t'] == 'con' else shrub)(kind, lvl)
