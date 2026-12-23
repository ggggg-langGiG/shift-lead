"""Rocks: sculpted like broken stone (faces, chipped edges, layers, open cracks), cut down to the browser size, and the sculpt's detail and
colour baked into ../textures/stone.jpg + stone-normal.jpg. Shapes go to rocks.json, which ground_geo.rock() reads.   blender-python rocks_sculpt.py [bake samples]"""
import bpy, bmesh, sys, os, math, json, random
import numpy as np
from mathutils import Vector as V
R_ = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(R_, '..', 'textures'); SAM = int(sys.argv[1]) if len(sys.argv) > 1 else 24; SIZE = 1024
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
PERM = np.random.RandomState(5).permutation(256); PERM = np.concatenate([PERM, PERM, PERM]); GR = np.random.RandomState(6).normal(size=(256, 3)); GR /= np.linalg.norm(GR, axis=1)[:, None]
def perlin(p):
    i = np.floor(p).astype(int); f = p-i; i &= 255; w = f*f*f*(f*(f*6-15)+10); out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = PERM[PERM[PERM[(i[:, 0]+a) & 255]+((i[:, 1]+b) & 255)]+((i[:, 2]+c) & 255)]; d = (GR[h]*(f-np.array([a, b, c]))).sum(1)
                out = out+d*(w[:, 0] if a else 1-w[:, 0])*(w[:, 1] if b else 1-w[:, 1])*(w[:, 2] if c else 1-w[:, 2])
    return out*1.6
fbm = lambda p, o=4: sum(perlin(p*2**k+17.3*k)*.5**k for k in range(o))
step = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
unit = lambda a: a/np.linalg.norm(a, axis=-1, keepdims=True)
def sphere(sub):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); b.verts.ensure_lookup_table(); v = np.array([x.co for x in b.verts]); f = np.array([[x.index for x in t.verts] for t in b.faces]); b.free(); return unit(v), f
SPH = {}
def normals(x, f):
    n = np.cross(x[f[:, 1]]-x[f[:, 0]], x[f[:, 2]]-x[f[:, 0]]); out = np.zeros_like(x)
    for k in range(3): np.add.at(out, f[:, k], n)
    return unit(out)
def body(u, rs, sides, top, flat, tilt):
    """a convex broken block: big faces, then many small planes that only just nick its edges and corners. Radius for every direction."""
    n = []; k = []; a0 = rs.uniform(0, 6.28); gaps = rs.uniform(.6, 1.5, sides); ang = a0+np.cumsum(gaps)/gaps.sum()*2*math.pi
    for a in ang: n.append((math.cos(a), math.sin(a), rs.uniform(-.05, .42))); k.append(rs.uniform(.72, 1.0))
    n.append((tilt[0], tilt[1], 1)); k.append(top)
    for _ in range(flat): a = rs.uniform(0, 6.28); q = rs.uniform(.35, .9); n.append((q*math.cos(a), q*math.sin(a), 1)); k.append(top*rs.uniform(.86, 1.06))
    n.append((0, 0, -1)); k.append(1); n = unit(np.array(n)); k = np.array(k); rad = lambda n, k, u, p: (np.maximum(0, u@n.T/k)**p).sum(1)**(-1/p)
    pts = SPH[5][0]; pts = pts*rad(n, k, pts, 60)[:, None]; cn = unit(rs.normal(size=(70, 3))+[0, 0, .35]); ck = (pts@cn.T).max(0)*rs.uniform(.93, 1.0, 70)*1.0
    return rad(np.vstack([n, cn]), np.concatenate([k, ck]), u, 170)
def stone(d, sub):
    """d: w, dp, h (metres above ground), lean, turn, x, y, seed + shape settings -> vertices, faces, masks"""
    rs = np.random.RandomState(d['seed']); u, f = SPH[sub]; r = body(u, rs, d.get('sides', 6), d.get('top', .9), d.get('flat', 2), d.get('tilt', (.2, .1)))
    for b in d.get('steps', []): r = np.maximum(r, body(u, rs, 5, b, 1, (rs.uniform(-.2, .2), rs.uniform(-.2, .2)))*np.array(d.get('stepgrow', 1.04)))       # lower ledges beside the main block
    x = u*r[:, None]; lo, hi = x.min(0), x.max(0); w, dp, h = d['w'], d['dp'], d['h']; sink = .16*h+.04
    x = (x-lo)/(hi-lo); x = np.stack([(x[:, 0]-.5)*w, (x[:, 1]-.5)*dp, x[:, 2]*(h+sink)-sink], 1); m = min(w, dp, h*1.6); S = d['seed']*3.7; n = normals(x, f); low = max(w, dp)
    dis = .022*m*fbm(x/m*1.5+S, 3)                                                              # faces are never quite flat
    bed = unit(np.array(d.get('bed', (.18, .08, 1)))); t = x@bed+.030*m*fbm(x/m*1.1+S+9, 2); th = d.get('layer', .16)*m; q = t/th; lv = np.floor(q); fr = q-lv; amp = np.array([rs.uniform(-1, 1) for _ in range(200)])
    A = amp[(lv.astype(int)+100) % 200]; B = amp[(lv.astype(int)+101) % 200]; mask = step(-.1, .35, fbm(x/m*1.3+S+3, 2)+d.get('layers', .1)); side = 1-np.abs(n@bed)**3
    dis += d.get('ledge', .030)*m*(A+(B-A)*step(.86, 1, fr))*mask*side; seam = np.exp(-((np.minimum(fr, 1-fr))*th/(.006+.0048*m))**2)*mask*side*step(-.25, .2, perlin(x/m*2.3+S+5)); dis -= .012*m*seam
    crack = np.zeros(len(x)); wp = x+.050*m*np.stack([fbm(x/m*1.8+S+20+7*k, 3) for k in range(3)], 1)+.016*m*np.stack([perlin(x/m*9+S+50+7*k) for k in range(3)], 1)
    for i in range(d.get('cracks', 3)):                                                         # open cracks: whole planes through the stone, so the line runs on round the corners
        cn = unit(rs.normal(size=3)*[1, 1, .35]); c = wp@cn-rs.uniform(-.32, .32)*m; end = step(-.12, .12, perlin(x/m*.9+S+70+11*i)+.10); wd = (.0055+.0062*m)*rs.uniform(.6, 1.15); g = np.exp(-(c/wd)**2)*end; crack = np.maximum(crack, g); dis -= .028*m*g; dis += rs.uniform(-.013, .013)*m*np.tanh(c/(.6*wd))*end
    chip = perlin(x/m*5.5+S+31); dis -= .017*m*step(.14, .21, chip); dis -= .010*m*step(.10, .16, perlin(x/m*12+S+37)); dis += .0065*m*fbm(x/m*11+S+41, 5)
    x = x+n*dis[:, None]; a, l = d.get('turn', 0), d.get('lean', 0); x = np.stack([x[:, 0]*math.cos(l)+x[:, 2]*math.sin(l), x[:, 1], -x[:, 0]*math.sin(l)+x[:, 2]*math.cos(l)], 1); x = np.stack([x[:, 0]*math.cos(a)-x[:, 1]*math.sin(a)+d.get('x', 0), x[:, 0]*math.sin(a)+x[:, 1]*math.cos(a)+d.get('y', 0), x[:, 2]], 1)
    n = normals(x, f); zz = x[:, 2]; H = h; nz = fbm(x*3.1+S+60, 4); shade = n@unit(np.array([-.35, -.75, .25]))
    moss = step(.10, .60, (1.0-zz/(.50*H))*.60+.55*shade+.75*nz-.40)*step(-.35, .1, n[:, 2]+.25)*(1-.6*step(.5, .9, zz/H)); moss = np.maximum(moss, .7*np.maximum(seam, crack)*step(.0, .3, .15+nz-.5*zz/H))
    dust = step(.62, .95, n[:, 2]+.15*nz); tone = A*mask*.5+.5
    return x, f, dict(crack=np.maximum(crack, .55*seam), moss=np.clip(moss*d.get('moss', 1), 0, 1), dust=dust, tone=tone)
P = lambda **k: k
ROCKS = {
 'rock-boulder': (1150, [P(w=2.1, dp=1.55, h=1.38, seed=11, sides=6, top=.95, flat=2, tilt=(.34, .10), steps=(.52, .30), bed=(.30, .12, 1), cracks=4, lean=.03, layers=.12), P(w=.80, dp=.62, h=.46, seed=33, x=1.02, y=-.62, turn=1.1, cracks=1, sides=5), P(w=.42, dp=.34, h=.20, seed=35, x=-1.02, y=-.62, turn=2.2, cracks=0, sides=5)]),
 'rock-mid-a': (560, [P(w=1.30, dp=.95, h=.74, seed=43, sides=5, top=.85, flat=2, tilt=(-.42, .12), steps=(.42,), cracks=3, turn=.2, layers=.05)]),
 'rock-mid-b': (620, [P(w=.92, dp=.78, h=.88, seed=24, sides=5, top=1.0, flat=3, tilt=(.25, -.3), cracks=2, turn=.8, layers=.0, bed=(.9, .1, .6)), P(w=.44, dp=.34, h=.20, seed=36, x=.56, y=-.34, turn=.4, cracks=0, sides=5)]),
 'rock-slab': (640, [P(w=1.85, dp=1.25, h=.24, seed=57, sides=6, top=.95, flat=0, tilt=(.02, .02), cracks=2, layer=.30, layers=.5, ledge=.05, bed=(.03, .02, 1), lean=.04), P(w=1.25, dp=.88, h=.42, seed=52, sides=5, top=.95, flat=0, tilt=(.03, 0), x=-.20, y=.12, turn=.5, cracks=2, layer=.30, layers=.5, ledge=.05, bed=(.03, .02, 1), lean=.04)]),
 'rock-cluster': (820, [P(w=.66, dp=.52, h=.44, seed=61, turn=.5, cracks=2, tilt=(.35, 0)), P(w=.42, dp=.36, h=.26, seed=67, x=.48, y=.06, turn=1.7, cracks=1, sides=5), P(w=.36, dp=.30, h=.30, seed=63, x=-.40, y=.18, turn=.2, cracks=1, sides=5, tilt=(-.4, .1)), P(w=.34, dp=.26, h=.14, seed=64, x=.08, y=-.42, turn=2.6, cracks=0, sides=5), P(w=.20, dp=.16, h=.10, seed=65, x=-.32, y=-.30, cracks=0, sides=5), P(w=.15, dp=.13, h=.075, seed=66, x=.42, y=-.30, cracks=0, sides=5)])}
for s in (5, 6, 7): SPH[s] = sphere(s)
def smat():
    """the sculpt's own stone: grey with speckles, rusty stains, pale lichen, dark cracks, moss and dust"""
    m = bpy.data.materials.new('Sculpt'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; p = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); g = N.new('ShaderNodeNewGeometry').outputs['Position']; p.inputs['Roughness'].default_value = 1
    def noise(s, det=5, ro=.6, off=0):
        n = N.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['W'].default_value = off; n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = ro; L(g, n.inputs['Vector']); return n.outputs[0]
    def ramp(x, a, b, lo=0, hi=1): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; L(x, n.inputs[0]); [setattr(n.inputs[i+1], 'default_value', v) for i, v in enumerate((a, b, lo, hi))]; return n.outputs[0]
    def mix(f, a, b, mode='MIX'):
        n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            elif isinstance(v, tuple): n.inputs[i].default_value = (*v, 1)
            else: L(v, n.inputs[i])
        return n.outputs[2]
    def math_(op, a, b):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    at = lambda k: (lambda n: (setattr(n, 'attribute_name', k), n.outputs['Fac'])[1])(N.new('ShaderNodeAttribute'))
    c = mix(ramp(noise(3.2, 6), .35, .66), (.150, .147, .138), (.335, .325, .300)); c = mix(ramp(at('tone'), 0, 1, .0, .22), c, (.36, .35, .325)); c = mix(ramp(noise(2.1, 5, .65, 3), .56, .74, 0, .42), c, (.27, .185, .105))
    c = mix(ramp(noise(95, 4, .75, 5), .53, .63, 0, .6), c, (.50, .49, .46)); c = mix(ramp(noise(110, 4, .75, 9), .54, .63, 0, .7), c, (.065, .064, .062))
    c = mix(math_('MULTIPLY', ramp(noise(9, 6, .72, 12), .60, .64, 0, .8), ramp(noise(1.7, 2, .5, 2), .46, .58)), c, (.46, .475, .38)); c = mix(ramp(noise(14, 6, .7, 15), .645, .67, 0, .7), c, (.42, .30, .085))
    c = mix(math_('MULTIPLY', at('dust'), ramp(noise(22, 5, .6, 21), .35, .6, .12, .55)), c, (.44, .42, .37)); c = mix(ramp(at('crack'), .12, .8, 0, .88), c, (.022, .020, .017))
    ms = math_('MULTIPLY', ramp(at('moss'), .25, .75), ramp(math_('ADD', noise(26, 6, .7, 31), math_('MULTIPLY', at('moss'), .22)), .52, .64)); c = mix(ms, c, mix(ramp(noise(70, 4, .7, 33), .35, .65), (.034, .044, .014), (.125, .138, .046)))
    z = N.new('ShaderNodeSeparateXYZ'); L(g, z.inputs[0]); c = mix(ramp(math_('ADD', z.outputs[2], math_('MULTIPLY', noise(8, 4, .6, 41), .10)), .03, .13, .72, 0), c, (.060, .046, .030))
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .16; ao.samples = 8; c = mix(1, c, mix(ramp(ao.outputs['AO'], .15, .95), (.30, .29, .28), (1, 1, 1)), 'MULTIPLY'); L(c, p.inputs['Base Color'])
    h = math_('ADD', math_('MULTIPLY', noise(38, 7, .74, 51), .021), math_('ADD', math_('MULTIPLY', noise(150, 4, .75, 53), .006), math_('MULTIPLY', ms, .008))); b = N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = 1; b.inputs['Strength'].default_value = .8; L(h, b.inputs['Height']); L(b.outputs[0], p.inputs['Normal']); return m
sm = smat(); hi, lo = {}, {}
def mk(name, x, f, at=None):
    me = bpy.data.meshes.new(name); me.from_pydata(x.tolist(), [], f.tolist()); me.polygons.foreach_set('use_smooth', [True]*len(f)); me.update()
    for k, v in (at or {}).items(): a = me.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', v.astype(np.float32))
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def only(*o):
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in o]; bpy.context.view_layer.objects.active = o[-1]
def decimate(o, tris):
    q = o.modifiers.new('d', 'DECIMATE'); q.ratio = tris/len(o.data.polygons); only(o); bpy.ops.object.modifier_apply(modifier='d')
for kind, (tris, parts) in ROCKS.items():
    X, F, A, los = [], [], {}, []; base = 0; area = [p['w']*p['dp']+(p['w']+p['dp'])*p['h'] for p in parts]
    for i, (p, ar) in enumerate(zip(parts, area)):
        x, f, a = stone(p, 7 if p['w'] > .7 else 6); X.append(x); F.append(f+base); base += len(x); [A.setdefault(k, []).append(v) for k, v in a.items()]
        l = mk(f'{kind}_lo{i}', x, f); share = max(46, tris*ar**.75/sum(q**.75 for q in area))*1.25; decimate(l, share); b = bmesh.new(); b.from_mesh(l.data); bmesh.ops.bisect_plane(b, geom=b.verts[:]+b.edges[:]+b.faces[:], plane_co=(0, 0, -.05), plane_no=(0, 0, -1), clear_outer=True); bmesh.ops.triangulate(b, faces=b.faces[:]); b.to_mesh(l.data); b.free(); los.append(l)
    hi[kind] = mk(kind+'_hi', np.vstack(X), np.vstack(F), {k: np.concatenate(v) for k, v in A.items()}); hi[kind].data.materials.append(sm)
    only(*los); (bpy.ops.object.join() if len(los) > 1 else None); lo[kind] = los[-1]; lo[kind].name = kind; print(kind, len(lo[kind].data.polygons), [round(v, 2) for v in lo[kind].dimensions], flush=True)
# one shared picture: unwrap all five together
img = {k: bpy.data.images.new(k, SIZE, SIZE, alpha=False) for k in ('stone', 'stone-normal')}; img['stone-normal'].colorspace_settings.name = 'Non-Color'
bm = bpy.data.materials.new('Bake'); bm.use_nodes = True; tn = bm.node_tree.nodes.new('ShaderNodeTexImage'); bm.node_tree.nodes.active = tn
for o in lo.values(): o.data.materials.append(bm); o.data.uv_layers.new(name='UVMap'); o.data.polygons.foreach_set('use_smooth', [True]*len(o.data.polygons)); o.data.set_sharp_from_angle(angle=math.radians(36))
only(*lo.values()); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=.003); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.render.threads_mode = 'FIXED'; sc.render.threads = 3; w = bpy.data.worlds.new('W'); sc.world = w
for k, typ in (('stone-normal', 'NORMAL'), ('stone', 'DIFFUSE')):
    tn.image = img[k]; sc.cycles.samples = SAM if typ == 'DIFFUSE' else max(4, SAM//4)
    for i, n in enumerate(lo):
        for q in hi: hi[q].hide_render = q != n
        only(hi[n], lo[n]); bpy.ops.object.bake(type=typ, pass_filter={'COLOR'} if typ == 'DIFFUSE' else set(), use_selected_to_active=True, cage_extrusion=.05, max_ray_distance=.12, margin=8, use_clear=i == 0)
    im = img[k]; im.filepath_raw = os.path.join(TEX, k+'.png'); im.file_format = 'PNG'; im.save(); print('baked', k, flush=True)
# ---- shapes: near (as baked), src = near with every face split in 4 and pressed onto the sculpt, far = near thinned out
def dump(o):
    m = o.data; m.calc_loop_triangles(); return dict(v=[round(c, 4) for v in m.vertices for c in v.co], f=[list(p.vertices) for p in m.polygons], uv=[round(c, 5) for l in m.uv_layers['UVMap'].data for c in l.uv])
out = {}
for n, o in lo.items():
    out[n] = {'near': dump(o)}
    s = o.copy(); s.data = o.data.copy(); sc.collection.objects.link(s); only(s); q = s.modifiers.new('s', 'SUBSURF'); q.subdivision_type = 'SIMPLE'; q.levels = 1; k = s.modifiers.new('w', 'SHRINKWRAP'); k.target = hi[n]; bpy.ops.object.modifier_apply(modifier='s'); bpy.ops.object.modifier_apply(modifier='w'); out[n]['src'] = dump(s)
    s = o.copy(); s.data = o.data.copy(); sc.collection.objects.link(s); decimate(s, 90 if n != 'rock-cluster' else 130); out[n]['far'] = dump(s)
import gzip; json.dump(out, gzip.open(os.path.join(R_, 'rocks.json.gz'), 'wt', 9), separators=(',', ':')); print('shapes', os.path.getsize(os.path.join(R_, 'rocks.json.gz'))//1024, 'kB', {n: [len(q['f']) for q in v.values()] for n, v in out.items()})
