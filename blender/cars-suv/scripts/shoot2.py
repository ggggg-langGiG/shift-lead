"""pictures of the finished car: shoot2.py source|game|mid WxHxS view[:open] ..."""
import sys, os; sys.path.insert(0, '.')
import bpy, scene as K, suv_shape as S
which, res, *views = sys.argv[1:]; w, h, spp = [int(a) for a in res.split('x')]
if which == 'source': bpy.ops.wm.open_mainfile(filepath=os.path.abspath('out/cars-source.blend')); door = bpy.data.objects['DoorL']
else:
    K.reset(); bpy.ops.import_scene.gltf(filepath=os.path.abspath('out/suv.glb')); lod = 'mid' if which == 'mid' else 'hi'; door = bpy.data.objects['DoorL' if lod == 'hi' else 'DoorL_mid']
    def off(o):
        o.hide_render = True
        for c in o.children: off(c)
    off(bpy.data.objects['SUV_mid' if lod == 'hi' else 'SUV_hi'])
K.asphalt(); K.stall(); K.sky(); K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .8, 0), 130, 6, .7); K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84))
K.CAM.update(wheel=((3.1, .72, 3.6), (.80, .56, 1.75), 85), quarter=((4.6, 1.5, -3.2), (.6, 1.3, -1.6), 110), lamp=((2.2, 1.15, 4.4), (.68, .83, 2.05), 125), door=((4.3, 1.45, -1.9), (.75, .82, .45), 62), cabin=((2.6, 1.45, -.9), (.45, .90, .45), 60), dash=((.24, 1.36, .10), (.20, .95, .9), 18), exh=((1.9, .8, -4.6), (.55, .42, -2.2), 95), gate=((3.4, 1.35, 3.6), (.55, 1.0, .5), 80), card=((2.6, 1.25, -1.0), (1.25, .85, .75), 70))
door.rotation_mode = 'XYZ'
for v in views:
    n, _, o = v.partition(':'); door.rotation_euler = (0, 0, -1.2 if o else 0); K.shot(os.path.abspath(f'v_{which}_{n}{"_open" if o else ""}.jpg'), *K.CAM[n], w=w, h=h, spp=spp, exp=1.35 if n in ('door', 'dash', 'cabin') else .7)
