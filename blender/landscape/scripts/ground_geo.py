"""Rocks, grass tufts, hills, clouds, the field, the far tree-line rings and the soft shadow under a tree. Blender frame, metres."""
import bpy, bmesh, math, random
from mathutils import Vector as V, noise
from trees_geo import Geo, quad
low = lambda x, z: .5*math.sin(x*.013+1.3)*math.sin(z*.011+.7)+.3*math.sin(x*.031+z*.027+2.1)+.2*math.sin(x*.071-z*.063+.4)     # the game's own patches

def finish(name, me, mat, tint, angle=None):
    """vertex tint from tint(co, normal), one material, smooth (or split at an angle)"""
    o = bpy.data.objects.new(name, me); me.materials.clear(); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.update()
    if angle: me.set_sharp_from_angle(angle=math.radians(angle))
    a = me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT'); cols = [tint(v.co, v.normal) for v in me.vertices]
    a.data.foreach_set('color', [x for c in cols for x in (*c, 1)]); me.color_attributes.active_color = a; me.color_attributes.render_color_index = 0; return o
def ico(sub):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); m = bpy.data.meshes.new('i'); b.to_mesh(m); b.free(); return m

ROCKS = {'rock-a': (1.5, 1.15, .95, 3), 'rock-b': (.95, .8, .42, 8), 'rock-c': (.55, .45, .40, 14)}      # width, depth, height, seed
def rock(name, sub, mat):
    w, d, h, seed = ROCKS[name]; R = random.Random(seed); m = ico(sub); off = V((seed*7.3, seed*3.1, 0)); cuts = []
    for i in range(11):
        n = V((R.gauss(0, 1), R.gauss(0, 1), R.gauss(.25, .8))).normalized(); cuts.append((n, R.uniform(.68, .92)))
    for v in m.vertices:
        p = v.co.normalized(); p *= 1+.22*noise.noise(p*1.4+off)
        for n, k in cuts:                    # broken flat faces
            e = p.dot(n)-k
            if e > 0: p -= n*e*.9
        if sub > 3: p *= 1+.022*noise.noise(p*6+off)+.010*noise.noise(p*17+off)+.005*noise.noise(p*45+off)
        v.co = V((p.x*w*.58, p.y*d*.58, (p.z*.62+.40)*h))
    m.update()
    def tint(c, n):
        g = .27+.10*noise.noise(c*2.2+off)+.06*noise.noise(c*9+off); g *= .55+.45*min(1, max(0, c.z/h*2.2)); moss = max(0, min(1, (n.z-.45)*2.2+noise.noise(c*3+off)*1.5))*.8
        a = V((g*1.02, g, g*.95)); return tuple(a.lerp(V((.12, .19, .05)), moss))
    return finish(name, m, mat, tint, 34)

def tuft(name, lvl):
    """grass: near/far = cut-out cards; src = real blades"""
    tall = name == 'grass-tall'; H, W = (.62, .75) if tall else (.28, .5); R = random.Random(5 if tall else 6); g = Geo(); up = V((0, 0, 1))
    if lvl == 'src':
        for i in range(420):
            a = R.uniform(0, 6.28); r = W*.42*math.sqrt(R.random()); b = V((math.cos(a)*r, math.sin(a)*r, 0)); h = H*R.uniform(.5, 1)*(1-.45*r/(W*.42)); o = V((math.cos(a), math.sin(a), 0)); s = V((-o.y, o.x, 0)).lerp(V((R.gauss(0, 1), R.gauss(0, 1), 0)), .5).normalized(); w = .0042*R.uniform(.7, 1.3); bend = h*R.uniform(.1, .5); T = (0, .35, .7, 1)
            p = [b+up*(h*t)+o*(bend*t*t) for t in T]; ws = [w, w*.9, w*.6, w*.08]; n = (up*.7+o*.5).normalized(); v = R.uniform(.8, 1.1)
            for k in range(3): quad(g, [p[k]-s*ws[k], p[k]+s*ws[k], p[k+1]+s*ws[k+1], p[k+1]-s*ws[k+1]], [n]*4, 'grass', [v*(.35+.6*T[k])]*2+[v*(.35+.6*T[k+1])]*2, ((.49, .1), (.51, .1), (.51, .3), (.49, .3)))
        return g
    n = 7 if lvl == 'near' else 2
    for i in range(n):
        a = math.pi*i/n+R.uniform(-.2, .2); x = V((math.cos(a), math.sin(a), 0)); f = V((-x.y, x.x, 0))*(1 if i % 2 else -1); w = W*(.5 if lvl == 'near' else .55)*R.uniform(.85, 1.1); h = H*R.uniform(.8, 1.05); b = f*(R.uniform(0, .16)*W if lvl == 'near' else 0); K = 2 if lvl == 'near' else 1
        for k in range(K):
            p = lambda s, t: b+x*(s*w)+up*(h*t)+f*(.30*h*t*t if lvl == 'near' else 0); nn = (up*.9+f*.35).normalized(); t0, t1 = k/K, (k+1)/K
            quad(g, [p(-1, t0), p(1, t0), p(1, t1), p(-1, t1)], [nn]*4, 'grass', [.45+.55*t0]*2+[.45+.55*t1]*2, ((0, t0), (1, t0), (1, t1), (0, t1)))
    return g

def hill(name, seg, rings, mat):
    """a wooded hill 200 m across and 40 m high (radius 100); the rim is buried"""
    off = V((3.7, 1.2, 5)) if name == 'hill-a' else V((11.3, 7.9, 2)); vs = []; fs = []
    def z(x, y):
        r = math.hypot(x, y); s = 1+.16*noise.noise(V((x, y, 0))/62+off); q = min(1, r*s); return -2+42*(math.cos(q*math.pi/2)**1.25)*(1+.30*noise.noise(V((x*1.7, y*1.7, 0))+off))+(1.7*noise.noise(V((x*14, y*14, 0))+off)+2.0*abs(noise.noise(V((x*24, y*24, 3))+off)))*min(1, (1-min(1, r))*5)
    vs.append((0, 0, z(0, 0)))
    for i in range(1, rings+1):
        r = i/rings
        for k in range(seg): a = 2*math.pi*(k+.5*(i % 2))/seg; x, y = r*math.cos(a), r*math.sin(a); vs.append((x*100, y*100, z(x, y) if i < rings else -4))
    for k in range(seg): fs.append((0, 1+k, 1+(k+1) % seg))
    for i in range(rings-1):
        a, b = 1+i*seg, 1+(i+1)*seg
        for k in range(seg):
            q = (k+1) % seg
            fs += [(a+k, b+k, b+q), (a+k, b+q, a+q)] if i % 2 else [(a+k, b+k, a+q), (a+q, b+k, b+q)]
    m = bpy.data.meshes.new(name); m.from_pydata(vs, [], fs); m.update()
    def tint(c, n): g = .80+.20*noise.noise(c/9+off)+.14*noise.noise(c/33+off); g *= .72+.28*min(1, max(0, c.z/30)); y = .10*noise.noise(c/16+off); return (g*(1+y), g, g*(1-y))
    return finish(name, m, mat, tint)

def cloud(name, target, mat):
    R = random.Random(21 if name == 'cloud-a' else 34); m = bpy.data.metaballs.new(name); m.resolution = 2.2; m.threshold = .35; n = 5 if name == 'cloud-a' else 4
    def ball(x, y, z, r): e = m.elements.new(); e.co = (x, y, z); e.radius = r
    for i in range(n):
        x = (i-(n-1)/2)*11.5; big = 1-abs(i-(n-1)/2)/n*1.1; ball(x, R.uniform(-3, 3), 2, 15*big+4)
        for j in range(5): a = R.uniform(0, 6.28); ball(x+R.uniform(-7, 7), math.cos(a)*8*big, 4+R.uniform(1, 8)*big, R.uniform(6, 9.5)*(.55+.45*big))
    o = bpy.data.objects.new(name+'mb', m); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    for v in me.vertices:                    # flat underneath, puffy on top
        v.co += v.normal*(1.5*noise.noise(v.co/5.5)+.6*noise.noise(v.co/2.3)) if v.co.z > 0 else V((0, 0, 0))
        if v.co.z < -1: v.co.z = -1+(v.co.z+1)*.22
    q = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(q); t = sum(len(p.vertices)-2 for p in me.polygons)
    if t > target: d = q.modifiers.new('d', 'DECIMATE'); d.ratio = target/t; me = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(q); me.name = name
    return finish(name, me, mat, lambda c, n: (lambda g: (g, g*1.005, g*1.02))(.80+.20*max(0, min(1, (c.z+2)/12))))

def field(n, mat):
    """the 1800 m grass field, flat (everything stands on it), with the game's slow light and dark patches as tint"""
    S = 1800; m = bpy.data.meshes.new('grass-field'); c = [(-S/2+S*i/n) for i in range(n+1)]; m.from_pydata([(x, y, 0) for y in c for x in c], [], [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(n) for i in range(n)])
    u = m.uv_layers.new(name='UVMap')
    for l in m.loops: v = m.vertices[l.vertex_index].co; u.data[l.index].uv = (v.x/6, v.y/6)
    def tint(p, _): k = low(p.x, p.y); v = .86+.14*k; return (v*(1+.05*k), v, v*(1-.06*k))
    return finish('grass-field', m, mat, tint)

def ring(name, RR, HT, U0, gaps, mat):
    """the far tree line round the woods; gaps = pieces left out where the truck lanes run (from the game)"""
    N = 160; g = Geo()
    for k in range(N):
        if gaps[k]: continue
        a0, a1 = k/N*2*math.pi, (k+1)/N*2*math.pi; u0, u1 = (U0+q*RR*math.pi*2/N/40 for q in (k, k+1)); b = len(g.v); i = lambda a: V((-math.cos(a), math.sin(a), 0))
        P = [(math.cos(a)*RR, -math.sin(a)*RR, -.1+y*HT) for a, y in ((a0, 0), (a1, 0), (a1, 1), (a0, 1))]; g.v += P; g.poly([b, b+1, b+2, b+3], [i(a0), i(a1), i(a1), i(a0)], [(u0, 0), (u1, 0), (u1, .99), (u0, .99)], [1]*4, 0)
    return g.mesh(name, [mat])
def shadow(mat):
    g = Geo(); g.v = [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]; g.poly([0, 1, 2, 3], [(0, 0, 1)]*4, [(0, 0), (1, 0), (1, 1), (0, 1)], [1]*4, 0); return g.mesh('tree-shadow', [mat])
