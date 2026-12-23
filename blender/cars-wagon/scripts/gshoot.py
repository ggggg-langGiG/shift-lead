"""Pictures of the game models: gshoot.py WxHxS view.. (names: g_<view>.jpg); 'lods' = the three side by side"""
import sys, os; sys.path.insert(0, '.')
import numpy as np, scene as K, bpy
K.reset(); K.asphalt(); K.stall(); K.sky(); bpy.ops.import_scene.gltf(filepath=os.path.abspath('../out/wagon.glb'))
K.light((-3, 6.5, 3), (0, .7, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .7, 0), 130, 6, .7); K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84))
K.CAM.update(rearl=((-4.7, 1.55, -6.3), (-.05, .68, -.25), 64), front=((4.5, 1.40, 6.4), (.05, .66, .22), 64), side=((11.5, 1.05, 0), (0, .70, -.03), 80), rear=((4.7, 1.55, -6.3), (.05, .68, -.25), 64), corner=((3.2, .85, 4.9), (.72, .50, 1.72), 118), wheel=((3.4, .60, 2.6), (.85, .36, 1.34), 110), tail=((-2.0, 1.0, -5.0), (-.45, .62, -2.2), 100), glass=((3.2, 1.7, 4.2), (.1, 1.05, .2), 90), lods=((9, 3.2, 14.5), (0, .5, 0), 62))
w, h, spp = [int(a) for a in sys.argv[1].split('x')]; R = {k: bpy.data.objects[f'wagon_{k}'] for k in ('hi', 'mid', 'lo')}
for v in sys.argv[2:]:
    for k, o in R.items():
        o.location = K.B((dict(hi=2.4, mid=0, lo=-2.4)[k] if v == 'lods' else 0, 0, 0))
        for q in (o, *o.children): q.hide_render = v != 'lods' and k != 'hi'
    K.shot(os.path.abspath(f'g_{v}.jpg'), *K.CAM[v], w=w, h=h, spp=spp, exp=.6)
