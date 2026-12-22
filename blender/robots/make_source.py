"""robots-source.blend for Unreal: every part in its own collection (high detail, named PBR materials, two UV sets: UVMap = non-overlapping,
Tiling = metres / 1.25 for brushed steel and the chain), plus RealLine_Layout, the whole line put together from linked copies."""
import bpy, os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, make, placement
from kit import B
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; kit.MATS.clear(); kit.set_hi(True)
C, x, tot = {}, 0, {}
for name, fn in make.ASSETS.items():
    c = bpy.data.collections.new(name); sc.collection.children.link(c); C[name] = c; fn(); root, info = kit.finish(name, c); tot[name] = info['triangles']
    for o in c.objects:
        if o.type != 'MESH': continue
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
    root.location = (x, 0, 0); c.instance_offset = root.location; x += 4
L = bpy.data.collections.new('RealLine_Layout'); sc.collection.children.link(L); n = 0
for p in placement.out:
    if p['part'] not in C: e = bpy.data.objects.new('PLACE_' + p['part'].split('/')[1] + '_' + p['id'], None); e.empty_display_size = .15; e.scale = (p.get('scale', 1),) * 3
    else: e = bpy.data.objects.new(p['part'] + '_' + p['id'], None); e.instance_type = 'COLLECTION'; e.instance_collection = C[p['part']]
    e.location = B((p['x'], p['y'], p['z'])); e.location.y -= 30; e.rotation_euler = (0, 0, p['yaw']); L.objects.link(e); n += 1
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(kit.HERE, 'robots-source.blend'), compress=True); print('SOURCE', tot, 'layout pieces', n, 'materials', sorted(m.name for m in bpy.data.materials))
