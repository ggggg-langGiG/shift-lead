"""Writes ../next/<who>-hi.glb (WHO=crew for another person, lead when not set): src/lead-hi.glb with the Jump clip added and a Walk that closes: the whole 1.08 s step fitted into 32 whole frames.
blender -b --python make_lead_hi.py"""
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from make_jump import *; import rig9
ar, tr = rig9.ar, rig9.ar.animation_data.nla_tracks
def bake(name, poses):
    a = bpy.data.actions.new(name+'_new'); ar.animation_data.action = a; rig9.LAST.clear()
    for i, p in enumerate(poses): p.show(i)
    ar.animation_data.action = None; return a
walk = [sample('Walk', i/32) for i in range(33)]; gap = max((walk[0].pos(b)-walk[32].pos(b)).length for b in rig9.B); print('LEAD walk seam cm', round(gap*100, 3))
new = {'Walk': bake('Walk', walk), 'Jump': bake('Jump', [pose(i/N*T) for i in range(N+1)])}
for n, a in new.items():
    for t in [t for t in tr if t.name == n]: tr.remove(t)
    t = tr.new(); t.name = n; s = t.strips.new(n, 0, a); s.name = n; t.mute = True
for b in ar.pose.bones: b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
hi = bpy.data.objects[rig9.NAME+'_hi']; hi.hide_set(False); bpy.ops.object.select_all(action='DESELECT'); ar.select_set(True); hi.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, '..', 'next', rig9.WHO+'-hi.glb'), export_format='GLB', use_selection=True, export_apply=False, export_yup=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_influence_nb=4, export_all_influences=False, export_morph=False, export_tangents=False, export_image_format='AUTO', export_optimize_animation_size=True, export_def_bones=False, export_rest_position_armature=True, export_extras=False, export_cameras=False, export_lights=False)
