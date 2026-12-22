"""Builds rack-hi.glb, rack-lo.glb and rack-source.blend.  v/bin/python make_rack.py"""
import bpy, sys, os
R = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, R)
from rack_geo import *
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1
m = material(); objs = {}
for lvl, name in (('src', 'BottleRack_Source'), ('hi', 'BottleRack_Hi'), ('lo', 'BottleRack_Lo')):
    o = rack(lvl).mesh(name, m); objs[lvl] = o
    col = bpy.data.collections.new(name); sc.collection.children.link(col); col.objects.link(o)
    print(name, 'triangles', tris(o), 'size', [round(x, 4) for x in o.dimensions])
m.use_backface_culling = False     # double-sided: the holes' lips are open behind on hi/lo
for lvl in ('hi', 'lo'):
    bpy.ops.object.select_all(action='DESELECT'); objs[lvl].select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{R}/rack-{lvl}.glb', export_format='GLB', use_selection=True, export_yup=True, export_texcoords=False,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False)
for o in objs.values():            # non-overlapping UVs on everything in the source file
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.001)
    bpy.ops.object.mode_set(mode='OBJECT')
tint_nodes(m)
for k in ('hi', 'lo'): bpy.data.collections[objs[k].name].hide_render = True; objs[k].hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=f'{R}/rack-source.blend', compress=True)
