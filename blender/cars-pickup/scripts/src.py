"""The detailed truck as a tidy .blend: one object per part and material, pivots right, wheels share one mesh, every mesh unwrapped."""
import sys, os; sys.path.insert(0, '.'); import scene as K; K.reset(); import build as BU, bpy, numpy as np, pickup_shape as S
from mathutils import Vector, Matrix
from kit import rot, fnorm
M, H = BU.load(wheels=False); sc = bpy.context.scene
def empty(n, at, parent=None): e = bpy.data.objects.new(n, None); sc.collection.objects.link(e); e.empty_display_size = .15; e.location = K.B(np.array(at, float)); e.parent = parent; return e
root = empty('Pickup', (0, 0, 0)); PIV = {'Cab': (0, 0, 0), 'Bed': (0, 0, S.BEDZ), 'DoorL': None, 'DoorRL': None, 'Tailgate': (0, .72, -2.57), 'ToolBox': (0, .94, -1.30)}
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = name; objs[0].data.name = name; return objs[0]
def setpivot(o, at, par): v = Vector(K.B(np.array(at, float))); o.data.transform(Matrix.Translation(-v)); o.location = v if par is None else (0, 0, 0); o.parent = par
let = [o for o in bpy.data.objects if o.name.startswith('Lettering')]
for o in let: bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def halves(o):          # doors are built both sides at once: split them left / right
    d = o.copy(); d.data = o.data.copy(); sc.collection.objects.link(d)
    for q, s in ((o, 1), (d, -1)):
        import bmesh; b = bmesh.new(); b.from_mesh(q.data); bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().x * s < 0], context='FACES'); b.to_mesh(q.data); b.free()
    return o, d
DP = {'DoorL': ((.84, .80, .845), 'DoorFront'), 'DoorRL': ((.86, .80, -.075), 'DoorRear')}; par = {}
for (g, m), o in list(H.items()):
    if g in DP:
        p, nm = DP[g]
        for q, s, t in zip(halves(o), (1, -1), ('L', 'R')):
            if not len(q.data.polygons): bpy.data.objects.remove(q); continue
            k = nm + t; at = np.array(p) * [s, 1, 1]; par[k] = par.get(k) or empty(k, at, root); q.name = q.data.name = f'{k}_{m}'; setpivot(q, at, par[k])
    else: par[g] = par.get(g) or empty(g, PIV[g], root); setpivot(o, PIV[g], par[g])
for o in let: g = 'Cab' if o.matrix_world.translation.y < 0 or sum((v.co.y for v in o.data.vertices)) < 0 else 'Bed'; setpivot(o, PIV[g], par[g]); o.name = 'PlateLettering_' + ('Front' if g == 'Cab' else 'Rear')
W = {}
for m, P, T, N in np.load('wheel.npy', allow_pickle=True): W.setdefault(m, []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
def wm(P): r = np.hypot(P[:, 1], P[:, 2]); return np.where(r > .23, .26 + .30 * np.exp(-((r - .335) / .05)**2), .20 + .22 * np.clip((r - .10) / .11, 0, 1))
wo = join([BU.group(M, 'w' + m, m, v, wm) for m, v in W.items()], 'Wheel'); cal = np.load('caliper.npy', allow_pickle=True); cP, cT = np.asarray(cal[0], float), np.asarray(cal[1], int)
for t, sx, zc in (('FL', 1, S.ZF), ('FR', -1, S.ZF), ('RL', 1, S.ZR), ('RR', -1, S.ZR)):
    o = wo if t == 'FL' else bpy.data.objects.new('w', wo.data)
    if o is not wo: sc.collection.objects.link(o)
    o.name = 'Wheel_' + t; o.location = K.B(np.array([S.XW * sx, .376, zc])); o.rotation_euler = (0, 0, 0 if sx > 0 else np.pi); o.parent = root
    P = cP @ rot('x', 1.5 if zc > 0 else -1.5).T * [sx, 1, 1]; T = cT if sx > 0 else cT[:, ::-1]; c = K.add('Caliper_' + t, P, T, M['Caliper'], fnorm(P, T)); c.location = K.B(np.array([S.XW * sx, .376, zc])); c.parent = root
seen = set(); bpy.ops.object.select_all(action='DESELECT')
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    if o.data.name in seen or not len(o.data.polygons): continue
    seen.add(o.data.name); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    me = o.data; vn = np.empty(len(me.vertices) * 3, 'f'); me.corner_normals; cn = np.empty(len(me.loops) * 3, 'f'); me.corner_normals.foreach_get('vector', cn); lv = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', lv); vn = np.zeros((len(me.vertices), 3), 'f'); vn[lv] = cn.reshape(-1, 3); co = [tuple(me.vertices[i].co) for i in (0, len(me.vertices) - 1)]
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.tris_convert_to_quads(face_threshold=.5, shape_threshold=.9); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.001); bpy.ops.object.mode_set(mode='OBJECT')
    assert len(vn) == len(o.data.vertices) and co == [tuple(o.data.vertices[i].co) for i in (0, len(vn) - 1)]; me = o.data; me.normals_split_custom_set_from_vertices(np.zeros_like(vn).tolist()); an = np.empty(len(me.loops) * 3, 'f'); me.corner_normals.foreach_get('vector', an); lv = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', lv)
    far = np.zeros(len(vn), bool); far[lv[(an.reshape(-1, 3) * vn[lv]).sum(1) < .9994]] = True; me.normals_split_custom_set_from_vertices(np.where(far[:, None], vn, 0).tolist())      # only where Blender's own smooth normal is more than 2 degrees off
    n = len(o.data.uv_layers[0].data); a = np.empty(n * 2, 'f'); o.data.uv_layers[0].data.foreach_get('uv', a); o.data.uv_layers[0].data.foreach_set('uv', np.round(a * 2048) / 2048)      # rounds away noise so the file packs small
for me in bpy.data.meshes:             # the same for points (1/8 mm) and mud values
    if not me.users: continue
    n = len(me.vertices); a = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', a); me.vertices.foreach_set('co', np.round(a * 8192) / 8192)
    for k in ('mud', 'scrape'):
        if k in me.attributes: v = np.empty(n, 'f'); me.attributes[k].data.foreach_get('value', v); v = np.round(v * 32) / 32; (me.attributes.remove(me.attributes[k]) if v.max() == 0 else me.attributes[k].data.foreach_set('value', v))
    if 'custom_normal' in me.attributes: q = me.attributes['custom_normal']; print(me.name, q.data_type, q.domain, len(me.polygons)) if len(me.polygons) > 9000 else None
for m in list(bpy.data.materials):
    if not m.users: bpy.data.materials.remove(m)
tr = {o.data.name: len(o.data.loops) - 2 * len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'}; print('objects', len(bpy.data.objects), 'triangles', sum(tr.values()) + 3 * tr.get('Wheel', 0), 'materials', len(bpy.data.materials))
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('pickup-source.blend'), compress=True); print('MB', os.path.getsize('pickup-source.blend') / 1e6)
