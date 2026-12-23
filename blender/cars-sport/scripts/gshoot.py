"""game version pictures: gshoot.py WxHxS lod:view ..."""
import sys, os; sys.path.insert(0, '.')
import bpy, scene as K, sport_shape as S
res, *views = sys.argv[1:]; w, h, spp = [int(a) for a in res.split('x')]
K.reset(); bpy.ops.import_scene.gltf(filepath=os.path.abspath('../out/sport.glb'))
K.asphalt(); K.stall(); K.sky(); K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .8, 0), 130, 6, .7); K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84))
import cams; K.CAM.update(cams.C)
def on(o, v):
    o.hide_render = not v
    for c in o.children: on(c, v)
for v in views:
    l, n = v.split(':')
    for k in ('hi', 'mid', 'lo'): on(bpy.data.objects['sport_' + k], k == l)
    K.shot(os.path.abspath(f'g_{l}_{n}.jpg'), *K.CAM[n], w=w, h=h, spp=spp, exp=.38)
