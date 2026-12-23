"""the detailed car as a tidy .blend for Unreal: named parts, own UVs, wheels as shared meshes with pivots at the axles"""
import sys, os; os.environ['PARTS'] = 'parts_src.npy'; sys.path.insert(0, '.'); import shoot as D, bpy, numpy as np, scene as K, coupe_shape as S, math
sc = bpy.context.scene; NAME = dict(Paint='PaintDeepOrange', StripeBlack='PaintMatteBlack', SatinBlack='PlasticSatinBlack', GlossBlack='PlasticGlossBlack', Glass='GlassClear', GlassDark='GlassTinted', Tyre='Rubber', RimFace='AlloyGraphite', RimEdge='AlloyCutEdge', RimDark='AlloyDark', Steel='StainlessSteel', Seat='SeatLeather', Stitch='SeatStripeOrange', Black='PlasticBlack')
for o in list(sc.objects):
    if o.name.startswith('Pic') or o.type in ('LIGHT', 'CAMERA') : bpy.data.objects.remove(o)
for o in list(sc.objects):       # wheels: keep the left ones, the right ones share the same mesh
    if o.name.startswith(('wheel0-1', 'wheel1-1', 'cal0-1', 'cal1-1')): bpy.data.objects.remove(o)
def empty(n, at, p=None): e = bpy.data.objects.new(n, None); sc.collection.objects.link(e); e.empty_display_size = .15; e.location = at; e.parent = p; return e
root = empty('Coupe', (0, 0, 0)); bpy.context.view_layer.update()
# text -> mesh
for o in list(sc.objects):
    if o.type == 'FONT':
        o.data.resolution_u = 3; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH'); bpy.ops.object.transform_apply(location=False)
KEEP = ('Paint', 'StripeBlack', 'Glass', 'GlassDark')
for o in [q for q in sc.objects if q.type == 'MESH']:
    m = o.data.materials[0].name if o.data.materials else ''
    if m not in KEEP and len(o.data.polygons) > 600 and o.name != 'body_CabinDark':
        lim = .45 if m == 'Tyre' else .30 if m == 'SatinBlack' else .5; o.data.attributes.remove(o.data.attributes['custom_normal']) if 'custom_normal' in o.data.attributes else None
        w = o.modifiers.new('w', 'WELD'); w.merge_threshold = 1e-5; d = o.modifiers.new('d', 'DECIMATE'); d.ratio = lim; e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); old = o.data; o.data = e; bpy.data.meshes.remove(old); e.shade_smooth(); e.set_sharp_from_angle(angle=math.radians(38))
    elif m in KEEP and o.name.startswith(('body', 'DoorL')):      # skin: fewer triangles, reflections still from the formula
        from kit import fnorm; w = o.modifiers.new('w', 'WELD'); w.merge_threshold = 1e-6; d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .30; e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = e
        V = np.array([v.co for v in e.vertices]); G = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1); F = np.array([p_.vertices for p_ in e.polygons]); n1 = fnorm(G, F); n2 = S.normals(S.body, np.abs(G) * [1, 1, 0] + G * [0, 0, 1]); n2[:, 0] *= np.where(G[:, 0] < 0, -1, 1); n = np.where(((n1 * n2).sum(1) > .96)[:, None], n2, n1); e.shade_smooth(); e.normals_split_custom_set_from_vertices(K.B(n).tolist())
    elif o.name == 'body_CabinDark':
        d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .05; e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = e
W = {}
for o in [q for q in sc.objects if q.type == 'MESH']:
    n, _, m = o.name.partition('_'); m = o.data.materials[0].name; o.data.materials[0]
    if n in ('wheel01', 'wheel11', 'cal01', 'cal11'): W.setdefault(n, []).append(o)
    else: o.name = f"{'Door' if n == 'DoorL' else 'Plate' if n == 'PlateText' else 'Body'}_{NAME.get(m, m)}"; o.parent = root
for i, zc in enumerate((S.ZF, S.ZR)):
    for sx, s in ((1, 'L'), (-1, 'R')):
        at = K.B([S.XW[i] * sx, S.YW, zc]); e = empty(f"Wheel_{'FR'[i]}{s}", at, root); f = empty(f"Brake_{'FR'[i]}{s}", at, root)
        for k, par in ((f'wheel{i}1', e), (f'cal{i}1', f)):
            for o in W[k]:
                m = o.data.materials[0].name
                if sx > 0: o.data.transform(__import__('mathutils').Matrix.Translation(-__import__('mathutils').Vector(at))); q = o
                else: q = bpy.data.objects.new('x', o.data); sc.collection.objects.link(q); q.scale.x = -1
                q.name = f"{par.name}_{NAME.get(m, m)}"; q.parent = par
seen = set()
for o in [q for q in sc.objects if q.type == 'MESH']:
    if o.data in seen: continue
    seen.add(o.data); o.data.name = o.name; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.001); bpy.ops.object.mode_set(mode='OBJECT')
for a, b in NAME.items():
    if a in bpy.data.materials: bpy.data.materials[a].name = b
bpy.context.preferences.filepaths.save_version = 0; sc.world.name = 'OvercastSky'; bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.use_relative_paths = True; p = os.path.abspath('../out/coupe-source.blend'); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True)
print('tris', sum(len(m.polygons) for m in seen), sorted(((len(m.polygons), m.name) for m in seen), reverse=True)[:12], 'size', os.path.getsize(p))
