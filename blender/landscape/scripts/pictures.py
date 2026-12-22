"""Pictures: blender-python pictures.py old|new|parts|lod <folder> [samples]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; WHAT, D = sys.argv[1], os.path.abspath(sys.argv[2]); S = int(sys.argv[3]) if len(sys.argv) > 3 else 36; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
bpy.ops.wm.read_factory_settings(use_empty=True) if WHAT == 'old' else bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, 'landscape-source.blend'))
from looks import *; import random; sc = bpy.context.scene
TINT = {'pine-a': '356638', 'pine-b': '2d5a30', 'spruce': '22482c', 'sapling': '356638', 'leafy-a': '5c9440', 'leafy-b': '4f8a3a', 'birch': '8fb04a', 'bush-a': '4a7b36', 'bush-b': '3e6e30'}; H = {'pine-a': 14, 'pine-b': 14, 'spruce': 19, 'sapling': 4.5, 'leafy-a': 11.5, 'leafy-b': 11.5, 'birch': 10.5, 'bush-a': 1, 'bush-b': 1}
X = {'pine-a': -20, 'spruce': -12.5, 'leafy-a': -4, 'leafy-b': 6.5, 'birch': 14.5, 'pine-b': 21.5}; F = {'sapling': (-16.5, -6), 'bush-a': (0, -7), 'bush-b': (17.5, -7)}
tint = lambda k: tuple(1.15*c for c in lin(TINT[k]))
if WHAT != 'old':
    for o in list(sc.objects): o.hide_render = True
    for m in bpy.data.materials: pass
    src = {o.name: o for o in sc.objects}
    def copy(n, loc, rz=0, s=1, col=None):
        o = bpy.data.objects.new(n, src[n].data); link(o, loc, rz, s, col); return o
floor = pmat('Studio', tint=(.60, .62, .60), vcol=False); plane(400, floor)
studio(3.4, .8)
if WHAT == 'new':
    for k, x in X.items(): copy(k+'_near', (x, 0, 0), .5, 1, tint(k))
    for k, p in F.items(): copy(k+'_near', (*p, 0), .5, 1 if k == 'sapling' else 1.3, tint(k))
if WHAT == 'old':       # the game's cones and balls, sizes from buildForest
    import bmesh; bark = pmat('B', tint=tuple(1.15*c for c in lin('5a4330')), vcol=False); white = pmat('W', tint=lin('e6e3da'), vcol=False)
    def part(kind, loc, sc_, mat):
        b = bmesh.new()
        if kind == 'ico': bmesh.ops.create_icosphere(b, subdivisions=2, radius=1)
        else: bmesh.ops.create_cone(b, segments=14 if kind == 'cone' else 8, radius1=1, radius2=0 if kind == 'cone' else .7, depth=1, cap_ends=True)
        m = bpy.data.meshes.new(kind); b.to_mesh(m); b.free(); m.materials.append(mat); m.polygons.foreach_set('use_smooth', [True]*len(m.polygons)); m.set_sharp_from_angle(angle=1.0); link(bpy.data.objects.new(kind, m), loc, 0, sc_)
    R = random.Random(4)
    for k, (x, y) in {**{k: (x, 0) for k, x in X.items()}, **F}.items():
        h = H[k]; m = pmat(k, tint=tuple(c*.75 for c in tint(k)), vcol=False)
        if k[:4] == 'pine':
            part('cyl', (x, y, h*.2), (h*.022, h*.022, h*.4), bark)
            for q in range(3): c = h*(.5-.09*q); part('cone', (x, y, h*(.2+.22*q)+c/2), (h*(.23-.05*q),)*2+(c,), m)
        elif k == 'spruce': part('cyl', (x, y, h*.1), (h*.018, h*.018, h*.2), bark); part('cone', (x, y, h*.55), (h*.15, h*.15, h*.9), m); part('cone', (x, y, h*.62), (h*.1, h*.1, h*.5), m)
        elif k == 'sapling': part('cyl', (x, y, h*.2), (h*.025, h*.025, h*.4), bark); part('cone', (x, y, h*.6), (h*.22, h*.22, h*.75), m)
        elif k == 'birch':
            part('cyl', (x, y, h*.35), (h*.016, h*.016, h*.7), white)
            for q in ((-.05, .7), (.05, .82)): part('ico', (x+q[0]*h, y, q[1]*h), (h*.16, h*.16, h*.2), m)
        elif k[:4] == 'bush': part('ico', (x, y, .45*1.3), (1.5, 1.5, 1.3), m)
        else:
            part('cyl', (x, y, h*.27), (h*.03, h*.03, h*.55), bark)
            for q in (((-.1, .62, .25), (.1, .72, .24)) if k == 'leafy-a' else ((-.12, .62, .26), (.11, .66, .27), (0, .75, .22))): part('ico', (x+q[0]*h, y, q[1]*h), (h*q[2], h*q[2], h*q[2]*.9), m)
if WHAT in ('old', 'new'): cam((3, -56, 4), (.6, 0, 8.6), 38); shoot(f'{D}/trees-{WHAT}.png', 1000, 460, S)
if WHAT == 'lod':
    x = 0
    for k in ('pine-a', 'leafy-b', 'birch'):
        for l, w in (('src', 7.6), ('near', 7.6), ('mid', 7.6), ('far', 9.5)): copy(f'{k}_{l}', (x, 0, 0), .5, 1, tint(k)); x += w*{'pine-a': 1, 'leafy-b': 1.25, 'birch': .75}[k]
    cam((x/2-4, -104, 6), (x/2-4, 0, 6.6), 39); shoot(f'{D}/lod.png', 1000, 260, S)
if WHAT == 'parts':
    for i, (n, x, y, s) in enumerate((('rock-a_near', -2.2, 0, 1), ('rock-b_near', -.9, -.3, 1), ('rock-c_near', -.05, -.5, 1), ('grass-short_near', .8, -.4, 1), ('grass-tall_near', 1.7, -.2, 1), ('grass-tall_src', 2.7, 0, 1), ('grass-short_src', 3.3, -.8, 1), ('rock-a_src', -3.9, .2, 1))): copy(n, (x, y, 0), .4, s, tuple(1.2*c for c in lin('4f8a2e')) if 'grass' in n else (1, 1, 1))
    floor.node_tree.nodes; cam((0, -7.5, 1.9), (-.1, 0, .35), 38); shoot(f'{D}/parts1.png', 1000, 330, S)
    for o in list(sc.objects):
        if o.type in ('CAMERA', 'MESH') and not o.hide_render and o.name != 'Floor': bpy.data.objects.remove(o)
    copy('hill-a_near', (-150, 60, 0), 0, 1, lin('557d45')); copy('hill-b_near', (90, 60, 0), .4, 1, lin('6a8a4a')); copy('cloud-a_near', (-60, 40, 62), 0, 1); copy('cloud-b_near', (45, 40, 66), .3, 1)
    cam((-30, -330, 25), (-30, 0, 38), 40); shoot(f'{D}/parts2.png', 1000, 330, S)
