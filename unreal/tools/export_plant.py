"""Turns whole-plant.blend into files Unreal can use. The .blend itself is never saved.
   blender -b whole-plant.blend --python export_plant.py -- <out folder> [--test]
Writes  meshes.glb       every different shape once, standing at the origin
        textures/*.png   the pictures the materials use
        plant.json       materials, and where every copy of every shape stands (Unreal axes, cm)
--test  only the washer and the "Warehouse" sign.
Blender (x, y, z) metres -> Unreal (x, -y, z) * 100."""
import bpy, json, os, re, sys

args = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(args[0]); TEST = '--test' in args
os.makedirs(os.path.join(OUT, 'textures'), exist_ok=True)
clean = lambda s: re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')
scene = bpy.context.scene
bpy.context.view_layer.update()

# ---------------------------------------------------------------- where everything stands
def wanted(o, group):
    if not TEST: return True
    return o.name.startswith(('SignBoard_Warehouse', 'SignText_Warehouse')) or \
           (group == 'machines' and any(k in names_of_washer for k in [o.name]))
names_of_washer = set()
if TEST:  # the washer is every "machines" object standing within the washer's 20 m x 5 m footprint
    import mathutils
    L = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'layout-real-line.json')))
    w = [s for s in L['stations'] if s['key'] in ('pre', 'chem', 'rinse', 'ozone')]
    xs = [s['pos'][0] for s in w]; zs = [s['pos'][-1] for s in w]
    for o in bpy.data.collections['machines'].objects:
        c = sum((o.matrix_world @ mathutils.Vector(v) for v in o.bound_box), mathutils.Vector()) / 8
        if min(xs) - 3 < c.x < max(xs) + 3 and min(zs) - 3 < -c.y < max(zs) + 3: names_of_washer.add(o.name)

meshes, places = {}, []
def add(group, o, world):
    if o.type != 'MESH' or not o.data.polygons: return
    if o.data not in meshes: meshes[o.data] = f"SM_{len(meshes):04d}_{clean(o.data.name)[:40]}"
    l, q, s = world.decompose()
    places.append([group, meshes[o.data],
                   [round(l.x * 100, 3), round(-l.y * 100, 3), round(l.z * 100, 3)],
                   [round(-q.x, 6), round(q.y, 6), round(-q.z, 6), round(q.w, 6)],      # x y z w
                   [round(v, 5) for v in s], [round(c, 4) for c in o.color[:3]]])
for col in scene.collection.children:
    for o in col.objects:
        if not wanted(o, col.name): continue
        if o.instance_collection:
            for k in o.instance_collection.objects: add(col.name, k, o.matrix_world @ k.matrix_world)
        else: add(col.name, o, o.matrix_world)

# ---------------------------------------------------------------- materials
def colour_chain(sock, out):
    """Everything multiplied into a colour input: constant, picture, painted-on (vertex) and per-object colour."""
    if not sock.is_linked:
        v = sock.default_value
        for i in range(3): out['color'][i] *= v[i]
        return
    n = sock.links[0].from_node; via = sock.links[0].from_socket.name
    if n.type == 'TEX_IMAGE': out['tex'] = n.image
    elif n.type == 'ATTRIBUTE': out['vcol'] = True
    elif n.type == 'OBJECT_INFO': out['tint'] = True
    elif n.type == 'MIX':
        ins = [s for s in n.inputs if s.enabled and s.name in ('A', 'B')]
        if n.blend_type != 'MULTIPLY': out['notes'].append('mix ' + n.blend_type)
        for s in ins: colour_chain(s, out)
    else: out['notes'].append(f'{n.type}.{via}')
def alpha_chain(sock, out):
    if not sock.is_linked: out['alpha'] *= float(sock.default_value); return
    n = sock.links[0].from_node
    if n.type == 'TEX_IMAGE': out['texAlpha'] = True; out['tex'] = out['tex'] or n.image
    elif n.type == 'ATTRIBUTE': out['vAlpha'] = True
    elif n.type == 'MATH':
        if n.operation == 'MULTIPLY':
            for s in n.inputs[:2]: alpha_chain(s, out)
        else:                                               # a cut-off: fully there or not at all
            out['mask'] = True
            for s in n.inputs[:2]:
                if s.is_linked: alpha_chain(s, out)
    else: out['notes'].append('alpha ' + n.type)

mats, images = {}, {}
used = {m for me in meshes for m in me.materials if m}
for m in sorted(used, key=lambda m: m.name):
    d = dict(color=[1, 1, 1], tex=None, vcol=False, tint=False, alpha=1.0, texAlpha=False, vAlpha=False, mask=False,
             metal=0.0, rough=.6, emit=[0, 0, 0], normal=None, unlit=False, notes=[])
    d['twoSided'] = not m.use_backface_culling
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b:
        colour_chain(b.inputs['Base Color'], d); alpha_chain(b.inputs['Alpha'], d)
        d['metal'] = b.inputs['Metallic'].default_value; d['rough'] = b.inputs['Roughness'].default_value
        e = b.inputs['Emission Color']; k = b.inputs['Emission Strength'].default_value
        if k > 0:
            if e.is_linked: d['emitTex'] = True; d['emit'] = [k, k, k]
            else: d['emit'] = [v * k for v in e.default_value[:3]]
        nl = b.inputs['Normal']
        if nl.is_linked:
            t = nl.links[0].from_node.inputs['Color']
            if t.is_linked: d['normal'] = t.links[0].from_node.image
    else:
        e = next(n for n in m.node_tree.nodes if n.type == 'EMISSION')
        colour_chain(e.inputs['Color'], d); d['unlit'] = True; d['mask'] = d['texAlpha'] = True
    for k in ('tex', 'normal'):
        if d[k]:
            im = d[k]
            if im not in images: images[im] = f"T_{len(images):03d}_{clean(im.name)}"
            d[k] = images[im]
    d['vcolNames'] = sorted({n.attribute_name for n in m.node_tree.nodes if n.type == 'ATTRIBUTE'})
    mats[clean(m.name)] = d
assert len(mats) == len(used), 'two materials share a cleaned name'
for m in used: m.name = clean(m.name)
isnormal = {d['normal'] for d in mats.values() if d['normal']}
for im, n in images.items():
    im.file_format = 'PNG'; im.save(filepath=os.path.join(OUT, 'textures', n + '.png'))

# ---------------------------------------------------------------- the shapes
ex = bpy.data.scenes.new('export'); info = {}
for me, n in meshes.items():
    me.name = n; o = bpy.data.objects.new(n, me); ex.collection.objects.link(o)
    v = [c.co for c in me.vertices]
    lo = [min(p[i] for p in v) for i in range(3)]; hi = [max(p[i] for p in v) for i in range(3)]
    info[n] = dict(min=[lo[0] * 100, -hi[1] * 100, lo[2] * 100], max=[hi[0] * 100, -lo[1] * 100, hi[2] * 100],
                   tris=sum(len(p.vertices) - 2 for p in me.polygons), slots=[m.name if m else None for m in me.materials],
                   colours=[a.name for a in me.color_attributes])
# the look is in plant.json; plain stand-ins keep the slot names and let the painted-on colours through untouched
for me in meshes:
    for i, m in enumerate(me.materials):
        if m and not m.get('plain'):
            n = m.name; m.name = 'old_' + n; q = bpy.data.materials.new(n); q['plain'] = True
            for k in meshes:
                for j, x in enumerate(k.materials):
                    if x == m: k.materials[j] = q
bpy.context.window.scene = ex
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'meshes.glb'), export_format='GLB', use_active_scene=True,
                          export_yup=True, export_apply=False, export_animations=False, export_materials='EXPORT',
                          export_image_format='NONE', export_vertex_color='ACTIVE', export_extras=False)
json.dump(dict(materials=mats, meshes=info, normals=sorted(isnormal), places=places), open(os.path.join(OUT, 'plant.json'), 'w'))
print('EXPORTED meshes', len(meshes), 'copies', len(places), 'materials', len(mats), 'pictures', len(images),
      'triangles drawn', sum(info[p[1]]['tris'] for p in places))
for k, d in mats.items():
    if d['notes']: print('NOTE', k, d['notes'])
    if d['alpha'] < 1 or d['texAlpha'] or d['vAlpha']: print('SEE-THROUGH', k, round(d['alpha'], 2), 'mask' if d['mask'] else '', 'tex' if d['texAlpha'] else '', 'vertex' if d['vAlpha'] else '')
print('COLOUR ATTRIBUTES', {c for i in info.values() for c in i['colours']}, 'ASKED FOR', {c for d in mats.values() for c in d['vcolNames']})
