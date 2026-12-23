"""Pictures of the finished GLB, same place and light. shows: hi mid lo"""
import sys, os; sys.path.insert(0, '.'); import scene as K; K.reset(); import build as BU, bpy
glb, lv = sys.argv[1], sys.argv[2]; w, h, spp = [int(a) for a in sys.argv[3].split('x')]; bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))
for o in bpy.data.objects:
    n = o.name; keep = (n.startswith('pickup_' + lv) or (lv == 'hi' and (n.startswith('wheel_') or n == 'pickup_glass'))); o.hide_render = o.type == 'MESH' and not keep
BU.studio()
for v in sys.argv[4:]: K.shot(os.path.abspath(f'g_{lv}_{v}.jpg'), *BU.CAM[v], w=w, h=h, spp=spp, exp=.32)
