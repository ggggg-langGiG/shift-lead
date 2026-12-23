"""Detailed model next to the game model: same pose, same light, same camera.  usage: compare.py who glb views px samples"""
import os, sys; os.environ['REST'] = '1'
from scene import *
import scene as S_
from rigdef import weights, evened, covered, follow, skin, CLIPS, BN, nrm as _n
WHO, GLB, VW, px, smp = sys.argv[1], sys.argv[2], sys.argv[3].split(','), int(sys.argv[4]), int(sys.argv[5]); cl = CLIPS['Idle'][0](0.)

KIND = [(('Head','Hair','Brows','Cap','Beard'),'head'), (('Eye','Lashes'),'eye'), (('Arm',),'arm'), (('ArmHair',),'arm'), (('Vest','Zip'),'vest'), (('Tee',),'tee'), (('Collar',),'collar'), (('Jeans','Belt'),'jeans'), (('Boot','Sole','Lace'),'boot'), (('Watch',),'watch'), (('Radio',),'radio')]
bpy.context.view_layer.update(); L_ = dict(np.load(f'../work/{WHO}/low.npz')); vv = L_['vest_v']; vw = weights(vv, 'vest'); ed = cKDTree(vv[int(L_['vest_n']):]).query(vv)[0]; hi = []
for o in list(sc.objects):
    if o.type != 'MESH' or o.data.materials[0].name in ('Floor','Wall') or o.name.split('.')[0] == 'Plane': continue
    k = next((k for p, k in KIND if o.name.startswith(p)), None)
    if k is None: print('left as it is:', o.name); continue
    a = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', a); a = a.reshape(-1,3); v = np.c_[a[:,0], a[:,2], -a[:,1]]*100; w = weights(v, k)
    if o.name.startswith(('Boot','Lace')): t_ = ss_np(11, 14, v[:,1])*.45; c_ = np.sign(v[:,0])*AN[0]; v = np.c_[v[:,0]*(1-t_)+c_*t_, v[:,1], v[:,2]*(1-t_)+AN[2]*t_]      # shaft stays inside the trouser leg
    o.data.calc_loop_triangles(); f_ = np.empty(len(o.data.loop_triangles)*3, int); o.data.loop_triangles.foreach_get('vertices', f_)
    if o.name == 'Tee': w = evened(v, f_.reshape(-1,3), w)
    if k in ('tee','jeans'):
        w, _t = follow(v, w, vv, vw, ed); import bmesh; t = np.zeros(len(o.data.polygons)*3); o.data.polygons.foreach_get('center', t); t = t.reshape(-1,3); h = np.where(covered(np.c_[t[:,0], t[:,2], -t[:,1]]*100, k, vv, ed))[0]      # the game mesh has no cloth there either
        b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in h], context='FACES_ONLY'); b.to_mesh(o.data); b.free()
    q = skin(v, w, cl); o.data.vertices.foreach_set('co', (bl(q)*PP['scale']).ravel()); o.data.update(); hi.append(o)
from hairedge import hairedge
old = set(sc.objects); bpy.ops.import_scene.gltf(filepath=GLB); hairedge(); new = [o for o in sc.objects if o not in old]; arm = next(o for o in new if o.type == 'ARMATURE')
for t in (arm.animation_data.nla_tracks if arm.animation_data else []): t.mute = True
a = next(a for a in bpy.data.actions if a.name.startswith('Idle')); arm.animation_data.action = a
try: arm.animation_data.action_slot = a.slots[0]
except Exception as e: print(e)
sc.frame_set(0); sc.cycles.samples = smp; from PIL import Image
for k in VW:
    az, el, tz, dist, hgt, asp = V[k]; a, e = math.radians(az), math.radians(el); rig(az*.8 if abs(az) < 100 else az+20); t = Vector((-.02, -.02, tz-(.0 if k == 'full' else .01))); co.location = t+Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))*dist; co.rotation_euler = (t-co.location).to_track_quat('-Z','Y').to_euler()
    sc.render.resolution_y = px; sc.render.resolution_x = int(px*asp); cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 24; cam.lens = 24*dist/hgt
    for nm in (('hi',) if os.environ.get('HIONLY') else ('hi','game')):
        for o in hi: o.hide_render = nm != 'hi'
        for o in new: o.hide_render = nm == 'hi'
        p = os.path.abspath(f'../work/_{k}.png' if os.environ.get('HIONLY') else f'../work/{WHO}/cmp_{k}_{nm}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
