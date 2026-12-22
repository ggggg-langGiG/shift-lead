# Side-by-side pictures: the game's own shapes (left, old/old.json) and the new models (right), same light and camera.
#   python pictures.py <name> [quick]
import bpy, sys, os, math, json, base64
from mathutils import Vector as V, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); WHAT = sys.argv[1]; QUICK = 'quick' in sys.argv
D = json.load(open(HERE + '/old/old.json')); O = D['out']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
B = lambda p: V((p[0], -p[2], p[1])); lin = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
def mat(n, c, me=0, r=.6, a=1, tex=None, em=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; p = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); I = p.inputs
    I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = me; I['Roughness'].default_value = r; I['Alpha'].default_value = a
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = image(tex); m.node_tree.links.new(t.outputs[0], I['Base Color'])
        if tex.get('alpha'): m.node_tree.links.new(t.outputs[1], I['Alpha'])
    return m
def image(t):
    f = f"{HERE}/_tmp{t['k']}.png"; open(f, 'wb').write(base64.b64decode(t['d'].split(',')[1])); i = bpy.data.images.load(f); i.pack(); os.remove(f); return i
def tx(k): return {'k': k, 'd': D['imgs'][k]} if k >= 0 else None
def old(key, at=(0, 0, 0), ry=0, keep=None, s=1):
    root = bpy.data.objects.new('old', None); sc.collection.objects.link(root); root.location = B(at); root.rotation_euler.z = ry; root.scale = (s,) * 3
    for m in (O[key] if isinstance(key, str) else key):
        P = m['p']; vs = [B(P[i:i + 3]) for i in range(0, len(P), 3)]
        if keep and not keep(m, P): continue
        me = bpy.data.meshes.new('o'); me.from_pydata(vs, [], [(i, i + 1, i + 2) for i in range(0, len(vs), 3)])
        if m['uv']:
            u = me.uv_layers.new(); 
            for l in me.loops: u.data[l.index].uv = m['uv'][l.vertex_index * 2:l.vertex_index * 2 + 2]
        me.materials.append(mat('o', m['c'], m['me'], m['r'], m['o'], tx(m['t']))); o = bpy.data.objects.new('o', me); o.parent = root; sc.collection.objects.link(o)
        if len(vs) > 60 or m.get('round'):
            import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); b.to_mesh(me); b.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=.7)
    return root
def new(name, at=(0, 0, 0), ry=0, path=None, s=1):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path or f'{HERE}/{name}.glb'); N = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('new', None); sc.collection.objects.link(root); root.location = B(at); root.rotation_euler.z = ry; root.scale = (s,) * 3
    for o in N:
        if not o.parent: o.parent = root
    return {o.name.split('.')[0]: o for o in N}
def box(w, h, d, c, x, y, z, me=0, r=.7, t=-1):
    p = []; uv = []
    for ax in range(3):
        for s in (-1, 1):
            q = []
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)): v = [0, 0, 0]; v[ax] = s; v[(ax + 1) % 3] = i; v[(ax + 2) % 3] = j; q.append((x + v[0] * w / 2, y + v[1] * h / 2, z + v[2] * d / 2))
            for k in (0, 1, 2, 0, 2, 3): p += q[k]; uv += ((0, 0), (1, 0), (1, 1), (0, 1))[k]
    return dict(p=p, uv=uv, c=lin(c), me=me, r=r, o=1, t=t)
def paint(o, png):                                     # a picture on a sign face, as the game puts there
    o.data.materials[0] = mat('pic', (1, 1, 1), 0, .7, 1, png)
def aim(o, at): o.rotation_euler = (V(at) - o.location).to_track_quat('-Z', 'Y').to_euler()
def light(p, e, s, at): l = bpy.data.lights.new('L', 'AREA'); l.energy = e; l.size = s; o = bpy.data.objects.new('L', l); o.location = p; sc.collection.objects.link(o); aim(o, at)
def scene(cam, at, lens, x, y, wall=None, k=1):
    fl = bpy.data.meshes.new('F'); fl.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); fl.materials.append(mat('Floor', (.8, .81, .83))); sc.collection.objects.link(bpy.data.objects.new('F', fl))
    if wall is not None: w = bpy.data.meshes.new('W'); q = -wall; w.from_pydata([(-60, q, 0), (60, q, 0), (60, q, 30), (-60, q, 30)], [], [(0, 1, 2, 3)]); w.materials.append(mat('Wall', (.5, .52, .54))); sc.collection.objects.link(bpy.data.objects.new('W', w))
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value = (.82, .85, .9, 1); b.inputs[1].default_value = .75
    c, a = B(cam), B(at); d = (c - a).length; R = lambda ang, el, m: a + (Matrix.Rotation(ang, 3, 'Z') @ (c - a).normalized() * d * m) + V((0, 0, el * d))
    light(R(-.75, .55, .8), 26 * d * d * k, d * .3, a); light(R(.9, .25, .9), 9 * d * d * k, d * .5, a)
    cd = bpy.data.cameras.new('C'); cd.lens = lens; cd.clip_start = .01; o = bpy.data.objects.new('C', cd); o.location = c; sc.collection.objects.link(o); aim(o, a); sc.camera = o
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 14 if QUICK else 40; sc.cycles.max_bounces = 6; sc.cycles.use_denoising = False
    try: sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: sc.cycles.use_denoising = False
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 3; f = .6 if QUICK else 1
    sc.render.resolution_x, sc.render.resolution_y = int(x * f), int(y * f); sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.95
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88
    sc.render.filepath = f'{HERE}/' + ('test/' if QUICK else 'out/photos/') + WHAT + ('' if WHAT in ('all-parts', 'bottle-trash') else '-old-vs-new') + '.jpg'; bpy.ops.render.render(write_still=True)
broomOnly = lambda m, P: min(P[0::3]) > .575 and (m['c'][0] < .3 or m['c'][0] < .45) and min(P[1::3]) > -.2 and not (abs(m['c'][0] - .886) < .02)
CAPBOX = f'{HERE}/../caps/out/cap-box.glb'; PALLET = f'{HERE}/../dock/out/pallet.glb'
def wrapped(at, ry):                                   # with the pallet and cap boxes from the dock and caps folders
    e = new('stretch-wrap', at, ry); root = e['StretchWrap'].parent.parent
    def put(path, p, s=(1, 1, 1)):
        b = set(bpy.data.objects); new('', p, 0, path); r = next(o for o in bpy.data.objects if o not in b and not o.parent); r.parent = root; r.scale = s
    put(PALLET, (0, 0, 0))
    for k, o in e.items():
        if k.startswith('PUT_CapBox'): l = o.location; put(CAPBOX, (l.x, l.z, -l.y), (1, 1.25, .98))   # (hopdecor's boxes are .6 x .49 x .5)
def clock_old():
    G = [box(.34, .44, .18, '#c9c4b4', 0, 1.45, .09), box(.22, .025, .05, '#1b1d20', 0, 1.68, .11), box(.05, .03, .02, '#4a1010', .11, 1.3, .185)]
    f = box(.25, .25, .001, '#ffffff', 0, 1.5, .181); D['imgs'].append(O['clockTex']); f['t'] = len(D['imgs']) - 1; G.append(f)
    G.append(box(.44, .8, .03, '#5b6168', .62, 1.38, .015, .4))
    for r in range(6):
        y = 1.08 + r * .12; G.append(box(.42, .012, .05, '#5b6168', .62, y, .04, .4))
        for c in (-1, 1): G.append(box(.085, .16, .006, '#efe6cc', .62 + c * .1, y + .06, .035))
    return G
def sphere(c, col, sy, sz, r, half=True, y0=0, seg=20, rings=12):
    p = []
    for i in range(rings):
        for j in range(seg):
            q = []
            for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)): t = math.pi / 2 * a / rings; u = 2 * math.pi * b / seg; q.append((r * math.cos(t) * math.cos(u), y0 + r * sy * math.sin(t), r * sz * math.cos(t) * math.sin(u)))
            for k in (0, 1, 2, 0, 2, 3): p += q[k]
    return dict(p=p, uv=None, c=lin(col), me=.05, r=.35, o=1, t=-1, round=1)
def hat_old(): 
    b = []; n = 24
    for j in range(n):
        a, c = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n; P = lambda t, y: (.142 * math.cos(t), y, .025 + .173 * math.sin(t))
        for q in ((P(a, -.005), P(c, -.005), P(c, .009), P(a, .009)), ): 
            for k in (0, 1, 2, 0, 2, 3): b += q[k]
        for y in (-.005, .009): b += (0, y, .025) + P(a, y) + P(c, y)
    return [sphere(0, '#f4c21a', .88, 1.1, .128), dict(p=b, uv=None, c=lin('#f4c21a'), me=.05, r=.35, o=1, t=-1, round=1)]
if WHAT == 'extinguisher-post': old('post', (-.45, 0, 0), .35 - .8 + .1); new(WHAT, (.45, 0, 0), .35 - .8 + .1); scene((.1, 1.55, 3.4), (0, 1.02, 0), 52, 900, 1000)
if WHAT == 'extinguisher-close': old('post', (-.33, 0, 0), -.35); new('extinguisher-post', (.33, 0, 0), -.35); scene((.1, 1.35, 1.75), (0, 1.12, 0), 46, 1000, 800)
if WHAT == 'step-stand': old('steps', (-.75, 0, 0), 2.45); new(WHAT, (.75, 0, 0), 2.45); scene((.2, 1.9, 4.4), (0, .9, 0), 48, 1000, 820)
if WHAT == 'hand-pallet-jack': old('hjack', (-.8, 0, 0), .75); new(WHAT, (.8, 0, 0), .75); scene((.2, 1.9, 4.3), (0, .55, 0), 48, 1000, 700)
if WHAT == 'stretch-wrap': old('wrap', (-.95, 0, 0), .5); wrapped((.95, 0, 0), .5); scene((.1, 1.9, 4.8), (0, .56, 0), 44, 1000, 580, None, .7)
if WHAT == 'broom-dustpan':
    r = old('bin', (-.95 - .3, 0, 0), 0, broomOnly); new('broom', (.32, 0, 0), .6); new('dustpan', (.72, 0, .15), .6); scene((.1, 1.35, 3.2), (-.1, .72, 0), 50, 1000, 800)
if WHAT == 'hanging-sign':
    old('way', (-1.5, -1.6, 0), .28); n = new(WHAT, (1.5, -1.6, 0), .28); 
    t = next(m['t'] for m in O['way'] if m['t'] >= 0); im = tx(t); paint(n['SignFace_In'], im)
    for x in (-1.15, 1.15): r = new('hang-rod', (0, 0, 0)); [setattr(o, 'location', B((x, 4.7 - (0 if 'Rod' in k else 0), 0)) if o.type == 'MESH' else o.location) for k, o in r.items()]; [setattr(o, 'parent', n['HangingSign'].parent) for k, o in r.items() if o.type == 'MESH']
    scene((.3, 2.6, 7.6), (0, 2.5, 0), 38, 1000, 480, -1.6, .4)
if WHAT == 'poster-boards':
    old([m for m in O['posters'][:1]], (-2.8, 1.8, 0)); n = new(WHAT, (-.25, 1.8, 0)); P = O['posters']; paint(n['PosterFace_Tall'], tx(P[0]['t'])); paint(n['PosterFace_Wide'], tx(P[3]['t'])); scene((.8, 2.2, 8.6), (.45, 1.75, 0), 34, 1000, 420, -.002, .4)
if WHAT == 'time-clock': old(clock_old(), (-1.05, 0, 0)); new(WHAT, (.35, 0, 0)); new('card-rack', (.97, 0, 0)); scene((-.1, 1.65, 3.0), (.06, 1.48, 0), 38, 1000, 480, -.001, .4)
if WHAT == 'hard-hat': old(hat_old(), (-.2, .015, 0), .6); new(WHAT, (.2, .022, 0), .6); scene((.05, .42, 1.0), (0, .055, 0), 44, 1000, 520, None, .4)
if WHAT == 'bottle-trash': new(WHAT, (-.48, 0, 0)); scene((.0, .6, .8), (0, .0, .0), 30, 1000, 380, None, .35)

if WHAT == 'all-parts':                                # contact sheet of everything, for a quick look
    ps = [('extinguisher-post', -2.9, 0, -.4), ('step-stand', -2.0, 0, 2.5), ('hand-pallet-jack', -.75, .1, .6), ('broom', .15, .1, .4), ('dustpan', .15, .75, .5), ('time-clock', 1.0, -1.0, 0), ('card-rack', 1.7, -1.0, 0)]
    for n, x, z, r in ps: new(n, (x, 0, z), r)
    wrapped((2.75, 0, .1), -.45); new('hard-hat', (.75, .025, 1.0), .5); new('bottle-trash', (1.05, 0, 1.25), 0, None, 1.6)
    n = new('outfeed-sign', (-1.3, 2.55, -.6), math.pi); n = new('poster-boards', (4.4, 1.6, -.95)); P = O['posters']; paint(n['PosterFace_Tall'], tx(P[0]['t'])); paint(n['PosterFace_Wide'], tx(P[3]['t']))
    scene((1.0, 2.6, 9.2), (1.0, 1.45, 0), 36, 1000, 640, -1.0, .33)
if WHAT == 'outfeed-sign':
    G = [box(1.96, .66, .05, '#2a2f36', -1.15, 2, 0)] + [box(.02, 1.6, .02, '#2a2f36', -1.15 + x, 3.1, 0) for x in (-.8, .8)]; f = box(1.9, .6, .002, '#03101c', -1.15, 2, .0255); G.append(f); old(G)
    for s, h, y in (('OUTFEED \u00b7 FULL RACKS', .124, 2.1), ('FORKS IN \u00b7 LIFT \u00b7 BACK OUT', .094, 1.9)):   # (the game draws this text on a canvas)
        c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.align_x = 'CENTER'; c.size = h / .73; c.offset = .004; c.materials.append(mat('w', (.9, .9, .9))); o = bpy.data.objects.new('t', c); o.location = B((-1.15, y - h / 2, .0275)); o.rotation_euler.x = math.pi / 2; sc.collection.objects.link(o)
    new(WHAT, (1.15, 2, 0), math.pi); scene((.2, 2.1, 6), (0, 2.45, 0), 42, 1000, 480, -1, .4)
