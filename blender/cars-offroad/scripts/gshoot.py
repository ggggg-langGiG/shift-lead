"""pictures of the game version: gshoot.py 600x380x16 hi|mid|lo views..."""
import sys, os; sys.path.insert(0, '.')
import bpy, scene as K
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('../w/game.blend')); K.asphalt(); K.stall(); K.sky(); CAM = dict(K.CAM)
K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .8, 0), 130, 6, .7); K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84))
CAM.update(front=((4.6, 1.5, 6.5), (.03, .88, .12), 62), side=((11.5, 1.25, .1), (0, .93, -.03), 86), rear=((4.6, 1.75, -6.4), (.03, .88, -.18), 62), close=((3.0, 1.12, 4.0), (.62, .72, 1.55), 78), right=((-4.8, 1.7, 5.2), (0, .95, .3), 70))
w, h, spp = [int(a) for a in sys.argv[1].split('x')]
for a in sys.argv[2:]:
    lod, v = a.split(':')
    for o in bpy.data.objects:
        if o.name.startswith('offroad'): o.hide_render = not (o.name == 'offroad_' + lod or (lod == 'hi' and 'wheel' in o.name))
    K.shot(os.path.abspath(f'../w/g_{lod}_{v}.jpg'), *CAM[v], w=w, h=h, spp=spp, exp=.6)
