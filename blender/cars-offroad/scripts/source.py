"""Saves the detailed car as ../out/offroad-source.blend: named objects, plain materials, wheels with pivots at the axles."""
import sys, os; sys.path.insert(0, '.')
import numpy as np, bpy, scene as K, offroad_shape as S, oshoot as O
from kit import rot
for o in list(bpy.data.objects):
    if o.name.startswith('Pic'): bpy.data.objects.remove(o)
M = O.M
for n in ('Glass', 'GlassDark', 'LampGlass', 'LensGlass', 'LampRed'):
    old = M[n]; old.name = n + 'Pic'; c, a = dict(Glass=((.02, .025, .024), .45), GlassDark=((.012, .014, .014), .72), LampGlass=((.9, .92, .94), .12), LensGlass=((.7, .8, .92), .35), LampRed=((.45, .01, .012), .6))[n]
    m = K.pmat(n, c, .05, alpha=a); m.surface_render_method = 'BLENDED'; old.user_remap(m); bpy.data.materials.remove(old)
OBJ = {}
for o in list(bpy.data.objects):
    if o.name.startswith('Wheel') or o.name.startswith('cal') or o.name.startswith('Spare'): OBJ.setdefault(o.name.split('_')[0], []).append(o)
def join(v, name, at):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in v]; bpy.context.view_layer.objects.active = v[0]
    if len(v) > 1: bpy.ops.object.join()
    o = v[0]; o.name = o.data.name = name; c = K.B(np.array(at, float)); o.data.transform(__import__('mathutils').Matrix.Translation([-float(x) for x in c])); o.location = c; return o
for a, z in (('F', S.ZF), ('R', S.ZR)):
    # all five wheels share one mesh
    for b, sx in (('L', 1), ('R', -1)):
        w = join(OBJ['Wheel' + a + b], f'Wheel_{a}{b}', (sx * O.XW, S.YW, z)); join(OBJ['cal' + a + b], f'BrakeCaliper_{a}{b}', (sx * O.XW, S.YW, z))
        if a + b != 'FL': old = w.data; w.data = bpy.data.objects['Wheel_FL'].data; bpy.data.meshes.remove(old); w.rotation_euler.z = 0 if sx > 0 else np.pi
join(OBJ['Spare'], 'SpareWheel', (0, 1.045, -2.010)); w = bpy.data.objects['SpareWheel']; w.data = bpy.data.objects['Wheel_FL'].data; w.rotation_euler.z = np.pi / 2
texts = [o for o in bpy.data.objects if o.type == 'FONT']; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in texts]; bpy.context.view_layer.objects.active = texts[0]; bpy.ops.object.convert(target='MESH'); bpy.ops.object.join(); bpy.context.view_layer.objects.active.name = 'PlateText'
for o in list(bpy.data.objects):
    if o.name.startswith(('body_', 'DoorL_', 'DoorRL_')): o.name = o.name.replace('body_', 'Body_').replace('DoorL_', 'FrontDoors_').replace('DoorRL_', 'RearDoors_')
for o in bpy.data.objects:                                                     # dense or hard-edged parts shade the same without stored normals
    if o.type == 'MESH' and len(o.data.materials) == 1 and o.data.materials[0].name in ('Steel', 'BoardOrange', 'Seat', 'CabinDark', 'Black', 'LampChrome', 'SatinDark', 'LensGlass', 'LampClear', 'Chrome', 'HookOrange', 'Caliper'): bpy.context.view_layer.objects.active = o; bpy.ops.mesh.customdata_custom_splitnormals_clear()
root = bpy.data.objects.new('Offroad', None); bpy.context.scene.collection.objects.link(root); n = 0; seen = set()
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    o.parent = root; n += len(o.data.polygons)
    if o.data.name in seen: continue
    seen.add(o.data.name); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.001); bpy.ops.object.mode_set(mode='OBJECT')
    for data, key, k, q in ((o.data.uv_layers[0].data, 'uv', 2, 2048), (o.data.vertices, 'co', 3, 16384)): a_ = np.empty(len(data) * k, 'f'); data.foreach_get(key, a_); data.foreach_set(key, np.round(a_ * q) / q)      # tidy numbers pack far smaller
for c in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.worlds):
    for x in list(c):
        if not x.users: c.remove(x)
f = os.path.abspath('../out/offroad-source.blend'); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=f, compress=True); print('source', n, 'triangles', os.path.getsize(f), len(bpy.data.objects), 'objects')
