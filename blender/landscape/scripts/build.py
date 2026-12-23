"""Step 4: builds everything, writes trees.glb, ground.glb, landscape-source.blend, pieces.json.  blender-python build.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json, struct; bpy.ops.wm.read_factory_settings(use_empty=True)
from looks import *; from trees_geo import *; from ground_geo import *
OUT = os.path.abspath(os.path.join(R, '..')); sc = bpy.context.scene; RECT = json.load(open(TEX+'/treefar.json')); GAPS = json.load(open(R+'/ring-gaps.json'))
if not os.path.exists(TEX+'/shadow.png'):
    n = 64; im = bpy.data.images.new('shadow.png', n, n, alpha=True); px = []
    for j in range(n):
        for i in range(n): r = min(1, math.hypot(i-31.5, j-31.5)/31); px += [0, 0, 0, (1-.45*r/.55 if r < .55 else .55*(1-(r-.55)/.45))]
    im.pixels = px; im.filepath_raw = TEX+'/shadow.png'; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
foliage, bark, tfar = export_mat('Foliage', 'foliage.png'), export_mat('Bark', 'bark.jpg'), export_mat('FoliageFar', 'treefar.png')
blade, floorm = export_mat('GrassTuft', 'grassblades.png'), export_mat('ForestFloor', 'forestfloor.jpg', rough=1)
rockm, hillm, cloudm = export_mat('Rock', 'stone.jpg', rough=.93, normal='stone-normal.jpg'), export_mat('WoodedHill', rough=1), export_mat('Cloud', rough=1)
grass, line, shad = export_mat('Grass', 'grass.jpg'), export_mat('TreeLine', 'treeline.png'), export_mat('SoftShadow', 'shadow.png')
SET = {foliage.name: dict(alphaMode='MASK', alphaCutoff=.4, doubleSided=True), 'Bark': dict(doubleSided=False), 'GrassTuft': dict(alphaMode='MASK', alphaCutoff=.35, doubleSided=True), 'ForestFloor': dict(alphaMode='BLEND', doubleSided=False), 'FoliageFar': dict(alphaMode='MASK', alphaCutoff=.33, doubleSided=False), 'TreeLine': dict(alphaMode='MASK', alphaCutoff=.5, doubleSided=True, extensions={'KHR_materials_unlit': {}}),
       'SoftShadow': dict(alphaMode='BLEND', doubleSided=False), 'Grass': dict(doubleSided=False, factor=[.80, 1, .64, 1]), 'Rock': dict(doubleSided=False), 'WoodedHill': dict(doubleSided=False), 'Cloud': dict(doubleSided=False)}
T, Gd = [], []; info = {}
def add(lst, o, kind, lvl):
    sc.collection.objects.link(o); lst.append(o); o['kind'] = kind; o['level'] = lvl
    t = sum(len(p.vertices)-2 for p in o.data.polygons); v = [w.co for w in o.data.vertices]; mn = [min(c[i] for c in v) for i in range(3)]; mx = [max(c[i] for c in v) for i in range(3)]
    info[o.name] = dict(kind=kind, level=lvl, triangles=t, size=[round(mx[0]-mn[0], 2), round(mx[2]-min(mn[2], 0) if kind in KINDS else mx[2]-mn[2], 2), round(mx[1]-mn[1], 2)], materials=[m.name for m in o.data.materials]); return o
SIZE = json.load(open(R+'/far-size.json')); matsof = lambda g, lvl: [foliage] if not max(g.m) else [foliage, tfar if lvl == 'mid' else bark]
for k in KINDS:
    for lvl in ('src', 'near', 'mid'):
        g = build(k, lvl)
        if lvl == 'mid' and KINDS[k]['t'] == 'con': far(k, RECT[k], SIZE[k], g, 1, .8)
        add(T, g.mesh(f'{k}_{lvl}', matsof(g, lvl)), k, lvl)
    add(T, far(k, RECT[k], SIZE[k]).mesh(k+'_far', [tfar]), k, 'far')
solid = export_mat('GrassBlade')                                   # real blades (Unreal only): colour is in the vertices
for k in TUFT:
    for lvl in ('src', 'near', 'far'): add(Gd, tuft(k, lvl).mesh(f'{k}_{lvl}', [solid if lvl == 'src' else blade]), k, lvl)
for k in ROCKS:
    for lvl in ('src', 'near', 'far'): add(Gd, rock(k, lvl, rockm), k, lvl).name = f'{k}_{lvl}'; info[f'{k}_{lvl}'] = info.pop(k)
for k in ('hill-a', 'hill-b'):
    for lvl, a, b in (('src', 160, 60), ('near', 36, 12)): add(Gd, hill(k, a, b, hillm), k, lvl).name = f'{k}_{lvl}'; info[f'{k}_{lvl}'] = info.pop(k)
for k in ('cloud-a', 'cloud-b'):
    for lvl, n in (('src', 9000), ('near', 600)): add(Gd, cloud(k, n, cloudm), k, lvl).name = f'{k}_{lvl}'; info[f'{k}_{lvl}'] = info.pop(k)
add(Gd, field(grass), 'grass-field', 'near'); add(Gd, forest_floor(json.load(open(OUT+'/layout.json'))['trees'], floorm), 'forest-floor', 'near'); add(Gd, ring('treeline-ring-near', 191, 28, 0, GAPS[0], line), 'treeline-ring-near', 'near'); add(Gd, ring('treeline-ring-far', 219, 40, .37, GAPS[1], line), 'treeline-ring-far', 'near'); add(Gd, shadow(shad), 'tree-shadow', 'near')
def fix(path):          # cut-out / one-sided / tint settings the plain writer can't be told
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); rest = b[20+n:]
    for m in j['materials']:
        s = dict(SET[m['name']]); f = s.pop('factor', None); m.pop('extensions', None); m.update(s)
        if f: m['pbrMetallicRoughness']['baseColorFactor'] = f
        if not m.get('doubleSided'): m.pop('doubleSided', None)
        m['pbrMetallicRoughness']['metallicFactor'] = 0
    ext = sorted({e for m in j['materials'] for e in m.get('extensions', {})}); j.pop('extensionsUsed', None); j.pop('extensionsRequired', None)
    if ext: j['extensionsUsed'] = ext
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' '*(-len(s) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 20+len(s)+len(rest))+struct.pack('<II', len(s), 0x4E4F534A)+s+rest)
def export(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        if o['level'] != 'src': o.select_set(True)
    p = f'{OUT}/{name}.glb'; bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_yup=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='AUTO', export_extras=False); fix(p); print(name, os.path.getsize(p)//1024, 'kB')
export(T, 'trees'); export(Gd, 'ground')
# ---- the Unreal source file: laid out in rows, working materials, a second non-overlapping UV set on everything
def light_uv(o):
    me = o.data; n = len(me.polygons); u = me.uv_layers.new(name='UVUnique'); c = math.ceil(math.sqrt(n)); s = 1/c; q = [(.06, .06), (.94, .06), (.94, .94), (.06, .94)]; a = [0]*(2*len(me.loops))
    for i, p in enumerate(me.polygons):
        for k, l in enumerate(p.loop_indices): a[2*l] = (i % c+q[k % 4][0])*s; a[2*l+1] = (i//c+q[k % 4][1])*s
    u.data.foreach_set('uv', a)
    if len(me.uv_layers) == 1: return
    me.uv_layers.active_index = 0
for o in T+Gd:
    if len(o.data.uv_layers) == 0:            # rocks, hills, clouds: a proper unwrap
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
    elif o['kind'] not in ('grass-field', 'forest-floor'): light_uv(o)
new = {'Foliage': pmat('x', 'foliage.png', 'object', clip=True), 'FoliageFar': pmat('x', 'treefar.png', 'object', clip=True, vcol=False), 'Rock': pmat('x', 'stone.jpg', rough=.93, normal='stone-normal.jpg'), 'GrassTuft': pmat('x', 'grassblades.png', 'object', clip=True), 'GrassBlade': pmat('x'), 'ForestFloor': pmat('x', 'forestfloor.jpg', rough=1, fade=True), 'WoodedHill': pmat('x', None, 'object', 1), 'Cloud': pmat('x', rough=1), 'Grass': pmat('x', 'grass.jpg', (.80, 1, .64)), 'TreeLine': pmat('x', 'treeline.png', clip=True), 'SoftShadow': pmat('x', 'shadow.png', clip=False)}
barks = {q: pmat('Bark'+q, 'bark.jpg', lin(c)) for q, c in (('Brown', '5a4330'),)}
for m in (foliage, tfar, blade, solid, floorm, rockm, hillm, cloudm, grass, line, shad): n = m.name; m.name = n+'_plain'; new[n].name = n
sn = new['SoftShadow'].node_tree; pn = next(x for x in sn.nodes if x.type == 'BSDF_PRINCIPLED'); tn = next(x for x in sn.nodes if x.type == 'TEX_IMAGE'); mm = sn.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = .42; sn.links.new(tn.outputs['Alpha'], mm.inputs[0]); sn.links.new(mm.outputs[0], pn.inputs['Alpha'])
TINT = dict(pine='2d5a30', spruce='1f4227', sapling='356638', bush='3e6e30', hill='4f7a3a'); cols = {}
for lvl in ('src', 'near', 'mid', 'far'): cols[lvl] = bpy.data.collections.new({'src': 'SOURCE (Unreal, LOD0)', 'near': 'NEAR (LOD1)', 'mid': 'MID (LOD2)', 'far': 'FAR (LOD3)'}[lvl]); sc.collection.children.link(cols[lvl])
big = bpy.data.collections.new('FIELD and TREE LINE'); sc.collection.children.link(big); xs = {}; x = 0; row = {}
for o in T+Gd:
    k, lvl = o['kind'], o['level']; me = o.data
    for i, m in enumerate(me.materials): me.materials[i] = barks['Brown'] if m.name.startswith('Bark') else new[m.name.replace('_plain', '')]
    o.color = (*lin(next((c for p, c in TINT.items() if k.startswith(p)), 'ffffff')), 1); sc.collection.objects.unlink(o)
    if k in ('grass-field', 'forest-floor', 'treeline-ring-near', 'treeline-ring-far'): big.objects.link(o); continue
    cols[lvl].objects.link(o); w = info[o.name]['size'][0]
    if k not in xs: xs[k] = x+w/2; x += w+2
    o.location = (xs[k], {'src': 0, 'near': 1, 'mid': 2, 'far': 3}[lvl]*14 if k in KINDS or k.startswith(('grass', 'rock', 'tree')) else {'src': 0, 'near': 1}[lvl]*230, 0)
big.hide_render = True
for m in list(bpy.data.materials):
    if m.name.endswith('_plain') or (m.users == 0): bpy.data.materials.remove(m)
for me in bpy.data.meshes:                    # numbers rounded to half a millimetre / a thousandth: nothing visible, a much smaller file
    def snap(data, key, n, k): a = [0.0]*(len(data)*n); data.foreach_get(key, a); data.foreach_set(key, [round(x*k)/k for x in a])
    snap(me.vertices, 'co', 3, 2048)
    for u in me.uv_layers: snap(u.data, 'uv', 2, 8192)
    for c in me.color_attributes: snap(c.data, 'color', 4, 256)
for i in bpy.data.images:
    if i.users: i.filepath = '//textures/'+i.name          # the pictures stay in textures/, next to this file
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=OUT+'/landscape-source.blend', compress=True); print('blend', os.path.getsize(OUT+'/landscape-source.blend')//1024, 'kB'); json.dump(info, open(OUT+'/pieces.json', 'w'), indent=0)
for k, v in info.items(): print(k, v['triangles'], v['size'])
