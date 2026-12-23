"""Rocks, grass tufts, hills, clouds, the field, the far tree-line rings and the soft shadow under a tree. Blender frame, metres."""
import bpy, bmesh, math, random
from mathutils import Vector as V, Matrix, noise
from trees_geo import Geo, quad, CELL
low = lambda x, z: .5*math.sin(x*.013+1.3)*math.sin(z*.011+.7)+.3*math.sin(x*.031+z*.027+2.1)+.2*math.sin(x*.071-z*.063+.4)     # the game's own patches

def finish(name, me, mat, tint, angle=None):
    """vertex tint from tint(co, normal), one material, smooth (or split at an angle)"""
    o = bpy.data.objects.new(name, me); me.materials.clear(); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.update()
    if angle: me.set_sharp_from_angle(angle=math.radians(angle))
    a = me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT'); cols = [tint(v.co, v.normal) for v in me.vertices]
    a.data.foreach_set('color', [x for c in cols for x in (*c, 1)]); me.color_attributes.active_color = a; me.color_attributes.render_color_index = 0; return o
def ico(sub):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); m = bpy.data.meshes.new('i'); b.to_mesh(m); b.free(); return m

ROCKS = {k: 0 for k in ('rock-boulder', 'rock-mid-a', 'rock-mid-b', 'rock-slab', 'rock-cluster')}; _rk = {}
def rock(name, lvl, mat):
    """shapes from rocks_sculpt.py (rocks.json.gz); the stone's cracks, moss, dust and shading are baked into stone.jpg + stone-normal.jpg, so the vertex tint is white"""
    if not _rk: import gzip, json, os; _rk.update(json.load(gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rocks.json.gz'), 'rt')))
    d = _rk[name][lvl]; v = d['v']; m = bpy.data.meshes.new(name); m.from_pydata([v[i:i+3] for i in range(0, len(v), 3)], [], d['f']); m.materials.append(mat); m.polygons.foreach_set('use_smooth', [True]*len(m.polygons)); u = m.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', d['uv'])
    a = m.color_attributes.new('Tint', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', [1.0]*(4*len(m.loops))); m.color_attributes.active_color = a; m.color_attributes.render_color_index = 0; m.update()
    m.set_sharp_from_angle(angle=math.radians(36)); return bpy.data.objects.new(name, m)

TUFT = {'grass-short': ('short', .30, .42, 8), 'grass-tall': ('tall', .72, .62, 9), 'grass-dry': ('dry', .58, .56, 8), 'grass-patch': ('thin', .36, .50, 14)}      # picture, height, card width, cards
def card(g, P, N, cell, C, U):
    """a card you can see from both sides, each side lit from above: two sheets 2 mm apart, so the back never goes dark"""
    a, b, cw, ch = CELL[cell]; P = [V(p) for p in P]; f = (P[1]-P[0]).cross(P[2]-P[0]).normalized()*.001; U = [(a+cw*u, b+ch*v) for u, v in U]
    for s in (1, -1):
        i = len(g.v); g.v += [tuple(p+f*s) for p in P]; o = [0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]; g.poly([i+k for k in o], [(N[k]+f*s*250) for k in o], [U[k] for k in o], [C[k] for k in o], 0)
def tuft(name, lvl):
    """grass: near = curved cards leaning out from the middle, far = two crossed cards, src = real blades"""
    pic, H, W, n = TUFT[name]; R = random.Random(len(name)*7); g = Geo(); up = V((0, 0, 1)); wide = name == 'grass-patch'; spread = .42 if wide else .10
    if lvl == 'src':
        for i in range(1000 if wide else 620):
            a = R.uniform(0, 6.28); q = math.sqrt(R.random()); r_ = q*(spread+.05 if wide else .11); b = V((math.cos(a)*r_, math.sin(a)*r_, 0)); a2 = a+R.gauss(0, .7); o = V((math.cos(a2), math.sin(a2), 0)); h = H*(R.uniform(.30, .65) if R.random() < .5 else R.uniform(.65, 1))*(1-.25*q); s = V((-o.y, o.x, 0)); w = .0030*R.uniform(.7, 1.5); bend = h*(R.uniform(.05, .35)+.45*q*R.random()); droop = bend*.35; yel = R.random() < {'dry': .5, 'thin': .26}.get(pic, .14)
            T = (0, .25, .5, .7, .87, 1); p = [b+up*(h*t-droop*t**3)+o*(bend*t**2.2) for t in T]; ws = [w*.8, w, w*.9, w*.65, w*.35, w*.04]; n_ = (up*.6+o*.6).normalized(); lo, hi = (V((.060, .088, .020)).lerp(V((.10, .135, .036)), R.random()), V((.13, .205, .045)).lerp(V((.29, .365, .105)), R.random())) if not yel else (V((.18, .14, .075)), V((.31, .275, .135)).lerp(V((.44, .405, .225)), R.random())); col = [tuple(lo.lerp(hi, min(1, t*1.4))) for t in T]
            for k in range(5): quad(g, [p[k]-s*ws[k], p[k]+s*ws[k], p[k+1]+s*ws[k+1], p[k+1]-s*ws[k+1]], [n_]*4, pic, [col[k]]*2+[col[k+1]]*2)
        for i in range({'tall': 9, 'dry': 10, 'thin': 4}.get(pic, 0)):         # stalks with seed heads
            a = R.uniform(0, 6.28); o = V((math.cos(a), math.sin(a), 0)); s = V((-o.y, o.x, 0)); b = o*R.uniform(0, .07); h = H*R.uniform(.92, 1.12); bend = h*R.uniform(.08, .30); f = lambda t: b+up*(h*(t-.06*t**4))+o*(bend*t*t); c = V((.33, .295, .145))*R.uniform(.8, 1.15); n_ = (up*.6+o*.6).normalized()
            for k in range(6): quad(g, [f(k/6)-s*.0011, f(k/6)+s*.0011, f(k/6+1/6)+s*.0010, f(k/6+1/6)-s*.0010], [n_]*4, pic, [tuple(c)]*4)
            for j in range(46): t = 1-.22*j/46; e = (V((R.gauss(0, .5), R.gauss(0, .5), 1))).normalized()*.022*(.6+.9*j/46); x = e.cross(V((R.gauss(0, 1), R.gauss(0, 1), .1))).normalized()*.0016; p = f(t); quad(g, [p-x*.5, p+x*.5, p+e+x*.3, p+e-x*.3], [n_]*4, pic, [tuple(c*R.uniform(.85, 1.35))]*4)
        return g
    if lvl == 'far':
        for i in range(2): a = 1.57*i+.3; x = V((math.cos(a), math.sin(a), 0)); w = W*(1.5 if wide else 1)/2; card(g, [-x*w, x*w, x*w+up*H, -x*w+up*H], [up]*4, pic, [.8]*2+[1]*2, ((0, 0), (1, 0), (1, 1), (0, 1)))
        return g
    for i in range(n):
        a = i*2.39996+R.uniform(-.3, .3); x = V((math.cos(a), math.sin(a), 0)); f = V((-x.y, x.x, 0)); q = math.sqrt((i+.5)/n); o = V((math.cos(a*1.7+1), math.sin(a*1.7+1), 0)); b = o*q*spread*(1 if wide else .9)-up*.01; f = f if f.dot(o) >= 0 else -f
        h = H*R.uniform(.66, 1.06)*(1-.25*q); w = W*R.uniform(.85, 1.15)/2; lean = h*(.05+.34*q*R.uniform(.5, 1.2)); c = pic if R.random() < .7 else R.choice(('short', 'thin', 'dry')); J = R.uniform(.88, 1.08); flip = R.choice((-1, 1)); two = not wide and i % 2 == 0; T = (0, .5, 1) if two else (0, 1)
        pt = lambda s, t: b+x*(s*w)+up*(h*t-.10*lean*t*t)+f*(lean*t*t)
        for t0, t1 in zip(T, T[1:]): card(g, [pt(-1, t0), pt(1, t0), pt(1, t1), pt(-1, t1)], [up]*4, c, [J*(.80+.2*t0)]*2+[J*(.80+.2*t1)]*2, [(.5+.5*flip*s, t) for s, t in ((-1, t0), (1, t0), (1, t1), (-1, t1))])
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

def sheet(name, cells, z, tile, tint, mat):
    """flat ground made of square cells [(x, y, size)]; corners are shared where they meet"""
    ix = {}; vs = []; fs = []
    def vi(x, y):
        k = (round(x, 3), round(y, 3))
        if k not in ix: ix[k] = len(vs); vs.append((x, y, z))
        return ix[k]
    for x, y, c in cells: fs.append((vi(x, y), vi(x+c, y), vi(x+c, y+c), vi(x, y+c)))
    m = bpy.data.meshes.new(name); m.from_pydata(vs, [], fs); u = m.uv_layers.new(name='UVMap')
    for l in m.loops: v = m.vertices[l.vertex_index].co; u.data[l.index].uv = (v.x/tile, v.y/tile)
    o = finish(name, m, mat, lambda c, n: (1, 1, 1)); a = m.color_attributes['Tint']; a.data.foreach_set('color', [q for v in m.vertices for q in tint(v.co)]); return o
def field(mat):
    """the 1800 m grass field, flat (everything stands on it): the game's slow light and dark patches, and finer worn, lush and
    dry spots near the plant so the 4 m grass tile never shows as a pattern"""
    cells = [(-104+4*i, -104+4*j, 4) for i in range(52) for j in range(52)]; S = 104
    cells += [(-936+52*i, -936+52*j, 52) for i in range(36) for j in range(36) if not (-104 <= -936+52*i < S and -104 <= -936+52*j < S)]
    def tint(p):
        k = low(p.x, p.y); v = .84+.13*k; near = max(0, min(1, (118-max(abs(p.x), abs(p.y)))/14)); a = noise.noise(V((p.x/19, p.y/19, 1)))*near; b = noise.noise(V((p.x/7.3, p.y/7.3, 4)))*near; dry = max(0, a*1.3+b*.6-.12)
        v *= 1+.20*b+.10*a; return (v*(1+.05*k+.55*dry), v*(1+.10*dry), v*(1-.06*k-.05*dry), 1)
    return sheet('grass-field', cells, 0, 4, tint, mat)
def forest_floor(trees, mat):
    """soil and needles under the trees: a thin layer over the grass that fades out (vertex alpha) in uneven patches away from the trunks. Follows layout.json."""
    G = {}
    for t in trees: G.setdefault((int(t[1]//6), int(-t[3]//6)), []).append((t[1], -t[3]))
    def al(x, y):
        c = (int(x//6), int(y//6)); d = min((math.hypot(x-a, y-b) for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in G.get((c[0]+i, c[1]+j), [])), default=9); d += 1.3*noise.noise(V((x/2.7, y/2.7, 2)))+.8*noise.noise(V((x/7, y/7, 9))); 
        away = max(0, min(1, (math.hypot(x-20, y)-72)/14)); return max(0, min(1, (4.4+3.2*away-d)/1.9))      # solid far out: nobody gets there
    A = {}; at = lambda x, y: A.setdefault((x, y), al(x, y)); cells = []
    def split(x, y, s):
        q = [at(x+i*s/4, y+j*s/4) for i in range(5) for j in range(5)] if s > 2 else [at(x+i*s, y+j*s) for i in (0, 1) for j in (0, 1)]
        if max(q) <= 0: return
        if s == 2 or (s == 4 and math.hypot(x-20, y) > 80) or min(q) > .93: cells.append((x, y, s)); return
        for i in (0, 1):
            for j in (0, 1): split(x+i*s/2, y+j*s/2, s/2)
    for i in range(-14, 14):
        for j in range(-14, 14): split(i*16, j*16, 16)
    def tint(p): a = at(p.x, p.y); g = .86+.16*noise.noise(V((p.x/5, p.y/5, 7)))+.12*noise.noise(V((p.x/23, p.y/23, 3))); return (g, g, g*.98, 1 if a > .93 else a)
    return sheet('forest-floor', cells, 0, 3.4, tint, mat)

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
