"""shoot_game.py hi|mid|lo 700x460x16 view...   pictures of the exported game file under the same light"""
import sys, os; sys.path.insert(0, '.')
import bpy, scene as K, shoot
lev = sys.argv[1]; K.reset(); bpy.ops.import_scene.gltf(filepath=os.path.abspath('../out/sedan.glb'))
for o in list(bpy.data.objects):
    if lev not in o.name and not (lev == 'hi' and o.name.startswith('Wheel')): bpy.data.objects.remove(o)
shoot.stage(); w, h, spp = [int(a) for a in sys.argv[2].split('x')]
for v in sys.argv[3:]: K.shot(os.path.abspath(f'g_{lev}_{v}.jpg'), *K.CAM[v], w=w, h=h, spp=spp, exp=.45)
