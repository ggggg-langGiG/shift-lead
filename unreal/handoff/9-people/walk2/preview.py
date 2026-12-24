"""walk-old-new.png, sprint-old-new.png and walk-old-new.mp4, posed as the game does. blender -b --python preview.py -- scratch-folder"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ingame import *
out = sys.argv[sys.argv.index('--')+1]; os.makedirs(out, exist_ok=True); HERE_ = os.path.dirname(os.path.abspath(__file__)); sc = rig9.sc
stage(380, 540); sc.world = bpy.data.worlds.new('W'); sc.world.use_nodes = False; sc.world.color = (.35, .37, .4); sc.display.shading.shadow_intensity = .25; sc.view_settings.exposure = 1.4; cd = sc.camera.data; cd.ortho_scale = 2.1
sc.display.shading.color_type = 'TEXTURE'; BAR = []
for i in range(-6, 7): bpy.ops.mesh.primitive_plane_add(size=1, location=(0, i, .002)); b = bpy.context.object; b.scale = (2.4, .03, 1); BAR.append(b)      # joints in the floor, a metre apart: they pass at the walking speed
for m in ('dark',): mt = bpy.data.materials.new(m); mt.diffuse_color = (.12, .12, .13, 1)
for b in BAR: b.data.materials.append(mt)
tx = bpy.data.curves.new('t', 'FONT'); to = bpy.data.objects.new('t', tx); sc.collection.objects.link(to); to.parent = sc.camera; tx.size = .1; tx.align_x = 'LEFT'; to.location = (-.68, .9, -2); tx.materials.append(mt)
def one(G, v, c, u, dist, label, f):
    cam(c, .93, 5); tx.body = label; posed(G, v, 0, u).show()
    for i, b in enumerate(BAR): b.location.y = (i-6)+(dist/100/SIZE) % 1
    shoot(f)
def strip(rows, name):
    fs = []
    for r, (G, v, c, l) in enumerate(rows):
        for i in range(6): f = f'{out}/{name}{r}_{i}.png'; one(G, v, c, i/6+.02, (i/6+.02)*v/pace(G, v)[3], l, f); fs.append(f)
    sheet(fs, 6, os.path.join(HERE_, name+'.png'))
strip([(G, 650, c, n+w) for c, w in ((0, ' front'), (90, ' side'), (180, ' back')) for G, n in ((OLD, 'OLD'), (NEW, 'NEW'))], 'walk-old-new')
strip([(G, 1040, c, n+' sprint') for c in (35, 90) for G, n in ((OLD, 'OLD'), (NEW, 'NEW'))], 'sprint-old-new')
import numpy as np
FPS, SEC = 60, 5; panels = [(OLD, 40, 'OLD'), (NEW, 40, 'NEW'), (OLD, 90, 'OLD'), (NEW, 90, 'NEW')]; mv = out+'/mv'; os.makedirs(mv, exist_ok=True); sc.render.resolution_percentage = 100
for k in range(FPS*SEC):
    t = k/FPS; fs = []
    for j, (G, c, l) in enumerate(panels): f = f'{out}/p{j}.png'; one(G, 650, c, t*pace(G, 650)[3], 650*t, l, f); fs.append(f)
    A = []
    for f in fs: i = bpy.data.images.load(f); w, h = i.size; a = np.empty(w*h*4, 'f'); i.pixels.foreach_get(a); A.append(a.reshape(h, w, 4)); bpy.data.images.remove(i)
    a = np.hstack(A); i = bpy.data.images.new('f', a.shape[1], a.shape[0]); i.pixels.foreach_set(a.ravel()); i.filepath_raw = f'{mv}/{k:04d}.png'; i.file_format = 'PNG'; i.save(); bpy.data.images.remove(i)
print('FRAMES', FPS*SEC)
