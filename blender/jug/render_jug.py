# Pictures of the jug models, drawn from the GLBs themselves. Run: ../v/bin/python render_jug.py old-vs-new|states|lod|cap|bottom  (cap and bottom draw tiles into parts/; tiles.py puts them together)
import bpy, math, os, sys
from mathutils import Vector, Matrix
D = os.path.dirname(os.path.abspath(__file__)); WHAT = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else f'{D}/parts/{WHAT}.png' if WHAT.startswith('lod') else f'{D}/{WHAT}.png'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; pi = math.pi
lin = lambda h: [int(h[k:k + 2], 16) / 255 for k in (1, 3, 5)] if isinstance(h, str) else h      # game colours: hex / 255, used as linear (three.js r128)

def plain(name, h, rough, metal=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*lin(h), 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal; return m
def clear(name, h, op, edge=None, rough=.06, both=False):
    """The game's see-through plastic (scene.js jug / jugEdge): front faces only (both = the far wall shows too), clear coat, more solid at the edges."""
    m = plain(name, h, rough); t = m.node_tree; N, L = t.nodes, t.links; p = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Coat Weight'].default_value = 1; p.inputs['Coat Roughness'].default_value = .08
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); geo = N.new('ShaderNodeNewGeometry')
    a = N.new('ShaderNodeValue'); a.outputs[0].default_value = op; al = a.outputs[0]
    def math_(op_, x, y):
        n = N.new('ShaderNodeMath'); n.operation = op_; n.use_clamp = True
        for i, q in enumerate((x, y)):
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L.new(q, n.inputs[i])
        return n.outputs[0]
    if edge:
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; fr = math_('POWER', lw.outputs['Facing'], 1.6)
        al = math_('ADD', op, math_('MULTIPLY', fr, edge - op))
        r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value = .62; r.inputs['From Max'].default_value = .97; r.inputs['To Max'].default_value = .6; L.new(fr, r.inputs['Value'])
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; L.new(r.outputs[0], mix.inputs[0]); mix.inputs[6].default_value = (*lin(h), 1); mix.inputs[7].default_value = (.02, .045, .09, 1); L.new(mix.outputs[2], p.inputs['Base Color'])
    if not both: al = math_('MULTIPLY', al, math_('SUBTRACT', 1, geo.outputs['Backfacing']))
    tr = N.new('ShaderNodeBsdfTransparent'); ms = N.new('ShaderNodeMixShader'); L.new(al, ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(p.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs[0])
    return m
M = dict(new=clear('n', (.22, .55, .90), .34, .9, both=True), newWater=clear('nw', (.06, .30, .76), .8), empty=clear('e', '#86bdf2', .42, .95), full=clear('f', '#2a78dc', .8), water=clear('w', '#2a78dc', .8), dirty=clear('d', (.24, .175, .08), .5, .92, .45, both=True),
         oldDirty=plain('od', '#7a5a2a', .6), blue=plain('cb', (.03, .16, .62), .35), white=plain('cw', '#f4f6f7', .45), stack=plain('s', '#2a72d6', .18), mud=plain('mud', (.11, .06, .018), .9))

lib = {}
def load(lod, path=None):
    if lod in lib: return
    bpy.ops.object.select_all(action='DESELECT'); bpy.ops.import_scene.gltf(filepath=path or f'{D}/jug-{lod}.glb')
    lib[lod] = {o.name.split('_')[1].split('.')[0]: o for o in list(bpy.context.selected_objects) if o.type == 'MESH'}
    for o in lib[lod].values(): o.hide_render = True
def spin(name, prof, seg, smooth=True):       # the game's own LatheGeometry shapes
    v = [(r * math.cos(2 * pi * k / seg), r * math.sin(2 * pi * k / seg), z) for r, z in prof for k in range(seg)]
    f = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(len(prof) - 1) for k in range(seg)]
    import bmesh
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], f); bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(m); bm.free()
    if smooth: m.shade_smooth()
    o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); o.hide_render = True; return o
OLD = [(0, 0), (.13, 0), (.15, .008), (.155, .025), (.155, .135), (.151, .145), (.14, .16), (.151, .175), (.155, .185), (.155, .295), (.151, .305), (.14, .32), (.151, .335), (.155, .345), (.155, .405), (.15, .44), (.13, .475), (.1, .5), (.07, .52), (.05, .535), (.046, .55), (.054, .556), (.054, .566), (.046, .572), (.045, .6), (0, .6)]
def oldlib():
    c = spin('oldcap', [(0, -.03), (.055, -.03), (.055, .03), (0, .03)], 16, False)
    lib['old'] = {'Body': spin('old', [(r * 1.05, z) for r, z in OLD], 40), 'Cap': c}
def put(lod, body, at=(0, 0, 0), rot=None, cap=None, water=None, dirt=False):
    X = Matrix.Translation(at) @ (rot or Matrix())
    def one(part, mat, off=0):
        s = lib[lod][part]; o = bpy.data.objects.new(part, s.data.copy()); o.data.materials.clear(); o.data.materials.append(mat); sc.collection.objects.link(o); o.matrix_world = X @ Matrix.Translation((0, 0, off))
    one('Body', M[body])
    if cap: one('Cap', M[cap], .62)
    if water: one('Water', M[water])
    if dirt: one('Dirt', M['mud'])

floor = bpy.data.meshes.new('Floor'); floor.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)]); fo = bpy.data.objects.new('Floor', floor); sc.collection.objects.link(fo); floor.materials.append(plain('Floor', (.49, .50, .52), .6))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.74, .77, .8, 1); bg.inputs[1].default_value = .55
def aim(o, at): o.rotation_euler = (Vector(at) - o.location).to_track_quat('-Z', 'Y').to_euler()
def light(loc, at, e, size, sy=None):
    l = bpy.data.lights.new('L', 'AREA'); l.energy = e; l.size = size
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new('L', l); o.location = loc; sc.collection.objects.link(o); aim(o, at)
def camera(loc, at, lens, shift=0):
    c = bpy.data.cameras.new('C'); c.lens = lens; o = bpy.data.objects.new('C', c); o.location = loc; sc.collection.objects.link(o); aim(o, at); sc.camera = o; return o
def lights(k=1):
    light((1.6, -1.5, 1.9), (0, 0, .3), 26 * k, .5, 1.4); light((-1.9, -.9, 1.3), (0, 0, .3), 12 * k, 1.2); light((.2, 1.9, 1.7), (0, 0, .3), 16 * k, 1)
def shoot(x, y, out=OUT, s=32):
    r = sc.render; r.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = s; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 24; r.threads_mode = 'FIXED'; r.threads = 3
    r.resolution_x, r.resolution_y = x, y; sc.view_settings.view_transform = 'Standard'; r.filepath = out; bpy.ops.render.render(write_still=True)
lie = lambda yaw: Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Translation((0, 0, .16275)) @ Matrix.Rotation(-pi / 2, 4, 'X') @ Matrix.Translation((0, 0, -.3))

if WHAT == 'old-vs-new':                      # empties in front, full ones behind; the game's jug on the left
    oldlib(); load('hi'); lights(1.15)
    put('old', 'empty', (-.62, 0, 0), cap='white'); put('old', 'full', (-.23, 0, 0), cap='white')
    put('hi', 'new', (.23, 0, 0), cap='white'); put('hi', 'new', (.62, 0, 0), cap='white', water='newWater')
    camera((0, -2.55, .95), (0, 0, .315), 58); shoot(1000, 640)
elif WHAT == 'states':
    load('hi'); lights(1.3)
    put('hi', 'new', (-.84, 0, 0)); put('hi', 'new', (-.42, 0, 0), cap='white', water='newWater'); put('hi', 'new', (0, 0, 0), cap='white', water='newWater')
    put('hi', 'dirty', (.42, 0, 0), cap='white', dirt=True); put('hi', 'new', (1.0, -.05, 0), lie(-2.3), cap='white')
    camera((.12, -3.6, 1.25), (.12, 0, .29), 50); shoot(1000, 520)
elif WHAT.startswith('lod'):                  # lod-near: all three the same size; lod-far: pairs at the distance they switch
    for l in ('hi', 'mid', 'lo'): load(l)
    lights(1.15)
    if WHAT == 'lod-near':
        for x, l in ((-.98, 'hi'), (.0, 'mid'), (.98, 'lo')):
            put(l, 'new', (x - .2, 0, 0), cap='white'); put(l, 'new' if l != 'lo' else 'stack', (x + .2, 0, 0), cap='white', water='newWater' if l != 'lo' else None)
        camera((0, -4.0, 1.15), (0, 0, .3), 50); shoot(1000, 400)
    elif WHAT == 'lod-3':                     # lo at its job: lying in rack holes .35 m apart, necks out; hi on the left half, lo on the right
        d = 9; fr = plain('rack', '#141619', .62)
        for r_ in range(5):
            for c_ in range(4):
                put('hi' if c_ < 2 else 'lo', 'stack', ((c_ - 1.5) * .35, .3 * .85 - .365, .327 + r_ * .35), Matrix.Rotation(pi / 2, 4, 'X') @ Matrix.Scale(.85, 4) @ Matrix.Translation((0, 0, -.3 + .3)), cap='white')
        def box(w_, d_, h_, x, y, z):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z)); o = bpy.context.object; o.scale = (w_, d_, h_); o.data.materials.append(fr)
        for k in range(6): box(1.42, 1.1, .024, 0, .3, .152 + k * .35)
        box(1.46, 1.1, .14, 0, .3, .07)
        for k in range(5): box(.03, 1.1, 1.77, (k - 2) * .35, .3, 1.02)
        el = .06; c = camera((-1.2, -d, 1.6), (0, 0, 1.0), 30); c.data.sensor_fit = 'VERTICAL'; c.data.angle_y = math.radians(55) * .5; shoot(330, 330, s=48)
    else:
        d, a, b = {'lod-1': (1.6, 'hi', 'hi'), 'lod-2': (4, 'hi', 'mid'), 'lod-3': (9, 'hi', 'lo')}[WHAT]
        put(a, 'new', (-.2, 0, 0), cap='white'); put(b, 'new', (.2, 0, 0), cap='white')
        el = .22; c = camera((0, -d * math.cos(el), .32 + d * math.sin(el)), (0, 0, .32), 30); c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 24; c.data.angle_y = math.radians(55) * .5
        shoot(330, 330, s=48)
if WHAT in ('cap', 'bottom'):                 # one setting after another, each cleared away again
    import json
    OLDJ = os.path.join(D, '..', 'jug-hi.glb'); load('hi'); load('lo')
    if os.path.exists(OLDJ): load('prev', OLDJ)
    sys.path.insert(0, D); W_ = int(sys.argv[3]) if len(sys.argv) > 3 else 330; S_ = int(sys.argv[4]) if len(sys.argv) > 4 else 32
    from cap_shape import cap as shape
    def capmesh(level, peel=False, mat='white'):
        W, G, C = shape(level, True, peel); m = bpy.data.meshes.new('c'); m.from_pydata(W, [], G); m.update(); m.shade_smooth(); m.normals_split_custom_set(C); m.materials.append(M[mat]); return m
    def add(me, X): o = bpy.data.objects.new('x', me); sc.collection.objects.link(o); o.matrix_world = X; return o
    T, Rx, Rz = Matrix.Translation, lambda a: Matrix.Rotation(a, 4, 'X'), lambda a: Matrix.Rotation(a, 4, 'Z')
    floor.materials[0] = plain('F2', (.20, .22, .25), .7) if WHAT == 'cap' else floor.materials[0]
    def tile(name, build, loc, at, lens, h=1.):
        W2 = W_ * 2 + 5 if name == 'square' else W_
        if len(sys.argv) > 5 and name not in sys.argv[5].split(','): return
        keep = set(bpy.data.objects); build(); camera(loc, at, lens); os.makedirs(D + '/parts', exist_ok=True); shoot(W2, int(W2 * h), f'{D}/parts/{WHAT}-{name}.png', S_)
        for o in list(bpy.data.objects):
            if o not in keep: bpy.data.objects.remove(o)
if WHAT == 'cap':
    bg.inputs[1].default_value = .35
    def lit(): light((.30, -.12, .22), (0, 0, .05), .95, .06); light((-.35, -.35, .30), (0, 0, .05), .38, .3); light((0, .4, .35), (0, 0, .05), .5, .25)
    up = .0560                                # standing on nothing: the tab reaches the floor
    def one(me, X=Matrix()): return lambda: (lit(), add(me, T((0, 0, up)) @ X))
    new = capmesh('src')
    tile('new', one(new), (.10, -.34, .20), (0, 0, .052), 62)
    tile('top', one(new), (0, -.045, .42), (0, -.004, .06), 66)
    tile('zoom', one(new), (.22, -.22, .30), (.03, -.035, .07), 120)
    tile('side', one(new), (.24, -.30, .062), (0, 0, .05), 66)
    tile('square', one(new), (.62 * .375, -.62 * .927, .075), (0, 0, .047), 100, .5)
    tile('back', one(new), (-.06, .34, .16), (0, 0, .052), 62)
    pe = one(capmesh('src', 2), T((0, 0, .05)))
    tile('peel', lambda: (pe(), light((-.35, -.40, .30), (-.05, 0, .08), 1.3, .15)), (.12, -.46, .20), (-.036, .01, .082), 66)
    def neck(me, X=Matrix()):
        def go():
            for q in list(sc.objects):
                if q.type == 'LIGHT': bpy.data.objects.remove(q)
            light((.45, -.3, .95), (0, 0, .6), 3, .2); light((-.5, -.5, .8), (0, 0, .6), 2.5, .4); light((0, .6, 1), (0, 0, .6), 2.5, .4); put('hi', 'new', cap=None, water='newWater'); add(me, T((0, 0, .62)) @ X)
        return go
    tile('neck', neck(new), (.17, -.52, .74), (0, 0, .575), 62)
    tile('pulled', neck(capmesh('src', 1), T((-.003, 0, .007)) @ Matrix.Rotation(math.radians(-6), 4, 'Y')), (.22, -.44, .70), (.012, 0, .612), 78)
    tile('levels', lambda: (lit(), [add(capmesh(l), T((x, 0, up))) for x, l in ((-.135, 'src'), (0, 'mid'), (.135, 'lo'))]), (.08, -.62, .30), (0, 0, .045), 62, .5)
if WHAT == 'bottom':
    laid = lambda yaw=0: Rz(yaw) @ T((0, 0, .16275)) @ Rx(-pi / 2) @ T((0, 0, -.3))      # lying, its bottom toward the camera
    def b(lod, body, water=None, yaw=0, stand=False): return lambda: (light((1.1, -1.0, .75), (0, -.3, .16), 9, .3), light((-1.3, -.9, 1.1), (0, -.3, .16), 12, .7), light((0, 1.2, 1.4), (0, 0, .16), 16, .8), put(lod, body, (0, 0, 0), laid(yaw), cap='white', water=water))
    for n, a in (('prev', ('prev', 'new')), ('empty', ('hi', 'new')), ('full', ('hi', 'new', 'newWater')), ('lo', ('lo', 'stack'))):
        if a[0] not in lib: continue
        tile(n + '-angle', b(*a, **{'yaw': .62}), (.0, -1.25, .42), (0, -.05, .155), 66); tile(n + '-straight', b(*a), (0, -1.45, .19), (0, -.3, .163), 88)
