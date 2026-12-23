"""The game file (read back in) on the picture lot."""
import sys, os; sys.path.insert(0, '.'); import bpy, numpy as np, scene as K
sh = open('shoot.py').read(); cams = sh[sh.index("K.light((-3"):sh.index("for v in sys.argv[2:]")]; lv = sys.argv.pop(1); K.reset(); K.asphalt(); K.stall(); K.sky(); exec(cams)
if lv == 'src':
    with bpy.data.libraries.load(os.path.abspath('../out/minivan-source.blend')) as (a, b): b.objects = a.objects
    for o in b.objects: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
else: bpy.ops.import_scene.gltf(filepath=os.path.abspath('../out/minivan.glb'))
for o in list(bpy.context.scene.objects):
    if o.name.startswith('minivan') and not o.name.startswith('minivan_' + lv): bpy.data.objects.remove(o)
for v in sys.argv[2:]: K.shot(os.path.abspath(f'g_{lv}_{v}.jpg'), *K.CAM[v], w=w, h=h, spp=spp, exp=.6)
