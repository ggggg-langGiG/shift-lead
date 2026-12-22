"""Pictures.  v/bin/python pictures.py old-vs-new|stack|lod|empty   (run through ../heavy.lock)"""
import bpy, sys, os, math
R = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, R)
from rack_geo import *
from mathutils import Matrix
WHAT = sys.argv[1]; SAMPLES = 40
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def pmat(n, c, r, coat=0, metal=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; p = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; p.inputs['Coat Weight'].default_value = coat; p.inputs['Metallic'].default_value = metal; return m
lin = lambda s: tuple(int(s[i:i+2], 16)/255 for i in (0, 2, 4))   # as three r128 shows the game's hex colours
plastic = material(); tint_nodes(plastic)
gameblack = pmat('GameBlack', lin('141619'), .62, metal=.25); pocketm = pmat('Pocket', lin('060708'), .7)

def old_rack():
    """rackShellG + the two pocket boxes, exactly as js/scene.js builds them"""
    v, f, sm = [], [], []; mi = []
    def box(w, h, d, x, y, z, m=0):
        b = len(v)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1): v.append((x+sx*w/2, -(z+sz*d/2), y+sy*h/2))
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): f.append([b+k for k in q]); sm.append(False); mi.append(m)
    UH = .152+5*HOLE-.14
    box(W, .14, D, 0, .07, 0)
    for k in range(6): box(W-.04, .024, D, 0, .152+k*HOLE, 0)
    for k in range(5): box(.03 if k in (0, 4) else .016, UH, D if k in (0, 4) else D-.08, (k-2)*HOLE, .14+UH/2, 0)
    for x, y in CELLS:
        for z in (-D/2+.012, D/2-.012):
            b = len(v)
            for j in range(4):
                for i in range(14):
                    a = 2*math.pi*i/14; t = 2*math.pi*j/4; rr = .15+.012*math.cos(t)
                    v.append((x+rr*math.cos(a), -(z+.012*math.sin(t)), y+rr*math.sin(a)))
            for j in range(4):
                for i in range(14): f.append([b+j*14+i, b+j*14+(i+1) % 14, b+(j+1) % 4*14+(i+1) % 14, b+(j+1) % 4*14+i]); sm.append(True); mi.append(0)
    for x in (-1, 1):
        for z in (-1, 1): box(.061, H, .061, x*2*HOLE, H/2, z*(D/2-.03))   # (.5 mm proud: Cycles draws exactly coinciding faces black)
    for x in (-PX, PX): box(PW, .08, D+.01, x, .06, 0, 1)
    m = bpy.data.meshes.new('OldRack'); m.from_pydata(v, [], f); m.update()
    m.materials.append(gameblack); m.materials.append(pocketm)
    m.polygons.foreach_set('use_smooth', sm); m.polygons.foreach_set('material_index', mi)
    import bmesh; b = bmesh.new(); b.from_mesh(m); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(m); b.free()
    print('old triangles', sum(len(p.vertices)-2 for p in m.polygons)); return m

def lathe(name, prof, m, S=40):
    v, f = [], []
    for r, y in prof:
        r = max(r, 1e-4)
        v += [(r*math.cos(2*math.pi*k/S), r*math.sin(2*math.pi*k/S), y) for k in range(S)]
    for i in range(len(prof)-1):
        for k in range(S): q = (k+1) % S; f.append((i*S+k, i*S+q, (i+1)*S+q, (i+1)*S+k))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    # lying in a hole as the game has it: middle at the origin, .85 size, neck toward game -z (Blender +y)
    me.transform(Matrix.Rotation(-math.pi/2, 4, 'X') @ Matrix.Scale(.85, 4) @ Matrix.Translation((0, 0, -.3))); me.materials.append(m)
    me.shade_smooth(); return me
r_ = .163
body = [(0, .012), (r_*.72, .012), (r_*.8, 0), (r_*.93, .004), (r_, .03), (r_, .10)]
for z in (.13, .19, .29, .35): body += [(r_, z-.012), (r_-.007, z-.005), (r_-.007, z+.005), (r_, z+.012)]
body += [(r_, .42), (r_*.985, .44), (r_*.92, .465), (r_*.75, .495), (r_*.5, .52), (r_*.33, .537), (.047, .55), (.045, .585), (0, .585)]
JUG = lathe('Jug', body, pmat('Jug', lin('2a72d6'), .16, coat=.5))
CAP = lathe('Cap', [(0, .600), (.044, .600), (.050, .595), (.052, .560), (.050, .556), (.0475, .556)], pmat('Cap', (.8, .82, .84), .4), 24)
def obj(me, loc=(0, 0, 0), ry=0, par=None):
    o = bpy.data.objects.new(me.name, me); o.location = loc; o.rotation_euler = (0, 0, ry); o.parent = par; sc.collection.objects.link(o); return o
def fill(par, n=2):
    for x, y in CELLS:
        for z in (FRONT_Z, BACK_Z)[:n]:
            for me in (JUG, CAP): obj(me, (x, -z, y), par=par)
fl = bpy.data.meshes.new('Floor'); fl.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); fl.materials.append(pmat('Floor', (.8, .81, .83), .6)); obj(fl)
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.82, .85, .9, 1); bg.inputs[1].default_value = .9
def aim(o, at): o.rotation_euler = (V(at)-o.location).to_track_quat('-Z', 'Y').to_euler()
def light(loc, e, s, at=(0, 0, 1)):
    l = bpy.data.lights.new('L', 'AREA'); l.energy = e; l.size = s; o = bpy.data.objects.new('L', l); o.location = loc; sc.collection.objects.link(o); aim(o, at)
def cam(loc, at, lens):
    c = bpy.data.cameras.new('C'); c.lens = lens; o = bpy.data.objects.new('C', c); o.location = loc; sc.collection.objects.link(o); aim(o, at); sc.camera = o
def shoot(name, x, y):
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.max_bounces = 5
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 3
    sc.render.resolution_x, sc.render.resolution_y = x, y; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.95   # (the game darkens too: exposure .52)
    sc.render.filepath = f'{R}/{name}.png'; bpy.ops.render.render(write_still=True)
def key(k=1, low=True):
    light((2.6, 3.4, 4.2), 260*k, 1.6); light((-4, 2.5, 2), 90*k, 2.5)
    if low: light((0, 5, .9), 40*k, 2)
new = lambda l: rack(l).mesh('New-'+l, plastic).data
if WHAT in ('old', 'new', 'empty', 'back', 'close', 'closeold'):
    o = obj(old_rack() if WHAT in ('old', 'closeold') else new('hi')); key()
    if WHAT != 'empty': fill(o)
    if WHAT == 'back': o.rotation_euler = (0, 0, math.pi)
    if WHAT.startswith('close'): cam((.75, 1.9, .62), (.22, .5, .33), 42); shoot('_'+WHAT, 500, 420)
    else: cam((2.15, 4.1, 1.95), (0, 0, .93), 50); shoot('_'+WHAT, 500, 600)
if WHAT == 'stack':
    key(1.5)
    for x in (-.77, .77):
        for k in range(3): o = obj(new('hi'), (x, 0, k*PITCH)); fill(o)
    cam((4.6, 8.2, 2.3), (0, 0, 2.85), 42); shoot('stack', 800, 1000)
if WHAT in ('lodnear', 'lodfar'):
    key(1.4 if WHAT == 'lodnear' else 1, WHAT == 'lodnear')
    for x, l in ((.85, 'hi'), (-.85, 'lo')): o = obj(new(l), (x, 0, 0)); fill(o, 1 if l == 'lo' else 2)
    if WHAT == 'lodnear': cam((1.2, 5.6, 1.75), (0, 0, .93), 45); shoot('_lodnear', 1000, 640)
    else: cam((2, 13, 1.75), (0, 0, .95), 45); shoot('_lodfar', 1000, 640)
