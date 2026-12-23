"""pictures of the light game version in the same place and light: gshoot.py WxHxS hi|mid|lo views..."""
import sys, os; sys.path.insert(0, '.'); import bpy, numpy as np, scene as K
src = open('shoot.py').read(); K.reset(); K.asphalt(); K.stall(); K.sky()
exec(next(l for l in src.splitlines() if l.startswith('K.light(')))
exec(src[src.index('CAM = '):src.index("if __name__")])
bpy.ops.import_scene.gltf(filepath=os.path.abspath('../out/coupe.glb')); lv = sys.argv[2]
for o in list(bpy.context.scene.objects):
    if o.name.startswith('coupe_') and not o.name.startswith('coupe_' + lv): o.hide_render = True
w, h, spp = [int(a) for a in sys.argv[1].split('x')]
for v in sys.argv[3:]: K.shot(os.path.abspath(f'g_{lv}_{v}.jpg'), *CAM[v], w=w, h=h, spp=spp, exp=.6)
