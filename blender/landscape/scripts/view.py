"""Eye-height picture of the rocks and grass.   blender-python view.py out.png W H samples [old]   (needs ../landscape-source.blend for the trees, and with "old" ../../_before/)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, random; F, W, H, S = sys.argv[1], *map(int, sys.argv[2:5]); OLD = 'old' in sys.argv; NEAR = 'src' if 'src' in sys.argv else 'near'; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(O+('/../_before/' if OLD else '/')+'landscape-source.blend')); from looks import *; sc = bpy.context.scene
import looks; T2 = os.path.abspath(O+'/textures')
def image(f): p = os.path.join(T2, f); i = bpy.data.images.load(p); return i
for o in list(sc.objects): o.hide_render = True
src = {o.name: o for o in sc.objects}
def put(o, loc, rz=0, s=1, col=None): q = bpy.data.objects.new('c', o.data); return link(q, loc, rz, s, col)
def leafy(m):           # light comes through grass
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); t = nt.nodes.new('ShaderNodeBsdfTranslucent'); a = nt.nodes.new('ShaderNodeMixShader'); b = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); a.inputs[0].default_value = .4; al = p.inputs['Alpha'].links[0].from_socket if p.inputs['Alpha'].links else None
    nt.links.new(p.inputs['Base Color'].links[0].from_socket, t.inputs[0])
    if al: [nt.links.remove(l) for l in p.inputs['Alpha'].links]
    nt.links.new(p.outputs[0], a.inputs[1]); nt.links.new(t.outputs[0], a.inputs[2]); nt.links.new(tr.outputs[0], b.inputs[1]); nt.links.new(a.outputs[0], b.inputs[2]); b.inputs[0].default_value = 1
    if al: nt.links.new(al, b.inputs[0])
    nt.links.new(b.outputs[0], o.inputs[0])
studio(3.6, .8, (-.75, -.45, .75), .06); R = random.Random(3); lt = [(-3.6, 7), (1.2, 9), (5, 8), (-8, 11), (8.5, 12), (3.5, 15), (-3, 15), (0, 20), (-11, 18), (12, 18)]
if OLD:
    g = src['grass-field']; q = bpy.data.objects.new('g', g.data); link(q, (30, 0, -.004)); rk = {'rock-boulder': ('rock-a', 1), 'rock-slab': ('rock-b', 1.3), 'rock-mid-a': ('rock-b', 1), 'rock-mid-b': ('rock-c', 1.3), 'rock-cluster': ('rock-c', .8)}; get = lambda k: (src[rk[k][0]+'_near'], rk[k][1]) if k in rk else (src[('grass-tall' if k in ('grass-tall', 'grass-dry') else 'grass-short')+'_near'], 1)
else:
    import ground_geo as gg; looks.TEX = T2
    for i in list(bpy.data.images):
        if i.name in ('stone.jpg', 'stone-normal.jpg', 'grassblades.png', 'grass.jpg', 'forestfloor.jpg'): i.name = 'was-'+i.name
    looks.TEX = T2; rock, tuft, gr, fl, bl = looks.pmat('R', 'stone.jpg', rough=.93, normal='stone-normal.jpg'), looks.pmat('T', 'grassblades.png', clip=True), looks.pmat('G', 'grass.jpg', (.72, .82, .62)), looks.pmat('F', 'forestfloor.jpg', rough=1, fade=True), looks.pmat('B'); leafy(tuft); leafy(bl); cache = {}
    def get(k):
        if k not in cache: cache[k] = gg.rock(k, NEAR, rock) if k.startswith('rock') else gg.tuft(k, NEAR).mesh(k, [bl if NEAR == 'src' else tuft])
        return cache[k], 1
    link(gg.field(gr), (30, 0, -.004)); link(gg.forest_floor([[0, x, 0, -y] for x, y in lt+[(-3.5, 11), (2, 12), (6, 11), (0, 15), (7, 16), (-7, 15)]], fl))
def add(k, x, y, z, s): o, q = get(k); put(o, (x, y, 0), z, s*q, tuple(1.2*q for q in lin('4f8a2e')) if OLD and k.startswith('grass') else None)
for n, x, y, z, s in (('rock-boulder', -1.45, 1.2, .3, 1), ('rock-slab', 1.75, .45, .25, 1), ('rock-mid-a', .55, 2.6, .8, 1.05), ('rock-mid-b', 3.1, 2.6, 2.2, 1.1), ('rock-cluster', .15, -.75, .4, 1)): add(n, x, y, z, s)
P = [(-2.75, .55), (-2.45, .15), (-.25, .35), (-.0, .85), (-1.9, .05), (2.9, .35), (2.65, -.15), (.75, .25), (1.2, 2.1), (3.7, 2.1), (-3.3, 1.6), (.85, -1.0), (-3.0, -.6), (2.2, -1.0)]
for i, (x, y) in enumerate(P): add(('grass-tall', 'grass-short', 'grass-dry', 'grass-short', 'grass-tall')[i % 5], x, y, i*1.9, R.uniform(.7, 1.05))
for i in range(110):
    x, y = R.uniform(-5, 5.5), R.uniform(-2.2, 8)
    if min(math.hypot(x-a, y-b)-c for a, b, c in ((-1.45, 1.2, 1.0), (1.75, .45, .9), (.55, 2.6, .6), (3.1, 2.6, .5), (.15, -.75, .55))) > 0: add(R.choice(('grass-patch', 'grass-short', 'grass-patch', 'grass-short', 'grass-dry')), x, y, i*2.1, R.uniform(.45, .95))
tk = (('pine-a', '356638'), ('spruce', '22482c'), ('pine-b', '2d5a30')) 
for i, (x, y) in enumerate(lt): k, c = tk[i % 3]; put(src[k+'_near'], (x, y, 0), x, 1, tuple(1.15*q for q in lin(c)))
cam((.2, -5.0, 1.6), (.2, 1.6, .62), 34) if 'close' not in sys.argv else cam((-.6, -2.9, 1.25), (-.55, .6, .42), 40)
shoot(os.path.abspath(F), W, H, S)
