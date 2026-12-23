"""Pictures.  python pictures.py <old|new|closeold|closenew|...> out.jpg [width] [samples]   The old ones are the game's own boxes, rebuilt from js/baler.js, mg-baler.js, machines.js, hopdecor.js."""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); what, out = sys.argv[1:3]; W_ = int(sys.argv[3]) if len(sys.argv) > 3 else 500; SAM = int(sys.argv[4]) if len(sys.argv) > 4 else 16
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; B = lambda p: V((p[0], -p[2], p[1]))
hx = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)); mats = {}
def M(c, r=.6, m=.2, a=1):
    k = (c, r, m, a)
    if k not in mats:
        q = bpy.data.materials.new('m'); q.use_nodes = True; I = next(n for n in q.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs
        I['Base Color'].default_value = (*hx(c), 1); I['Roughness'].default_value = r; I['Metallic'].default_value = m; I['Alpha'].default_value = a; mats[k] = q
    return mats[k]
def add(o, m, loc, rot): o.data.materials.append(m); o.matrix_world = Matrix.Translation(B(loc)) @ rot; return o
def bx(w, h, d, m, x, y, z, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; e = 1e-4 * (len(bpy.data.objects) % 9); w, h, d = w + e, h + e, d + e; o.data.transform(Matrix.Diagonal((w, d, h, 1)))
    return add(o, m, (x, y, z), Euler((rot[0], -rot[2], rot[1]), 'XYZ').to_matrix().to_4x4())
def cy(r, h, m, x, y, z, ax='y', n=12):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=n); return add(bpy.context.object, m, (x, y, z), {'y': Matrix(), 'z': Matrix.Rotation(math.pi / 2, 4, 'X'), 'x': Matrix.Rotation(math.pi / 2, 4, 'Y')}[ax])
def text(t, size, x, y, z, c='#111111'):
    bpy.ops.object.text_add(); o = bpy.context.object; o.data.body = t; o.data.size = size; o.data.align_x = 'CENTER'; o.data.align_y = 'CENTER'; o.data.materials.append(M(c)); o.matrix_world = Matrix.Translation(B((x, y, z))) @ Matrix.Rotation(math.pi / 2, 4, 'X')
def signs(z): text('CAUTION', .055, .5, 2.99, z, '#f4cc1c'); text('Lock Out\nBefore\nServicing', .05, .5, 2.82, z)
def glb(n, at=(0, 0, 0), yaw=0):
    b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{HERE}/{n}.glb'); new = [o for o in bpy.data.objects if o not in b]
    r = next(o for o in new if o.parent is None); r.matrix_world = Matrix.Translation(B(at)) @ Matrix.Rotation(yaw, 4, 'Z') @ r.matrix_world; bpy.context.view_layer.update(); return {o.name.split('.')[0]: o for o in new}
teal, tdk = M('#478f88', .62, .35), M('#14403d', .7, .3)
def old_floor():
    dark, inner = M('#23282e', .5, .4), M('#0e1514', .9, .1); W, D, hw, hd = 1.8, 1.1, .85, .5
    bx(1.7, .1, .9, dark, 0, .06, 0); bx(1.7, 1.55, 1, teal, 0, .88, 0); bx(1.7, .97, 1, teal, 0, 2.735, 0); bx(1.6, .62, .08, inner, 0, 1.95, -.44)
    for s in (-1, 1): bx(.06, .62, 1, teal, s * .83, 1.95, 0); bx(.15, 3.26, .15, tdk, s * .88, 1.66, .52); bx(.13, 3.2, .13, tdk, s * .88, 1.63, -.48); bx(.08, 1.42, .1, tdk, s * .7, .9, .57); cy(.05, 1.6, M('#e8eaec', .4, .3), s * .18, 4.4, -.25)
    bx(1.78, .1, .12, tdk, 0, 1.67, .52); bx(1.78, .12, .12, tdk, 0, 2.26, .52); bx(1.92, .14, .16, tdk, 0, 3.24, .52); bx(1.48, .9, .05, teal, 0, 2.76, .535); bx(1.48, .06, .09, tdk, 0, 2.5, .56)
    for i in range(7): bx(.05, .24, .09, tdk, -.65 + i * 1.3 / 6, 2.4, .56)
    bx(.04, .62, .08, tdk, .05, 2.88, .55); bx(1.5, 1.42, .05, teal, 0, .9, .535)
    for i in range(6): bx(1.54, .07, .1, tdk, 0, .3 + i * .25, .57)
    bx(.08, .5, .1, dark, -.83, 1.1, .66, (0, 0, .25)); bx(1.3, .28, .72, tdk, 0, 3.45, -.05); bx(.5, .2, .4, teal, .25, 3.69, -.05); cy(.03, 1.2, dark, -.65, 2.9, -.52, n=8)
    bx(.18, .48, .24, M('#7c858e', .5, .45), -1.02, 1.45, .32); cy(.015, 1.4, M('#a9afb4', .42, .7), -1.02, 2.39, .32, n=6)
    for i in range(3): cy(.028, .04, M('#e0261b', .4) if i == 2 else dark, -1.02, 1.6 - i * .13, .46, 'z', 10)
    bx(.3, .38, .002, M('#f4cc1c'), .5, 2.86, .565); bx(.27, .075, .002, M('#111111'), .5, 2.99, .566); bx(.3, .36, .002, M('#eeeee6'), -.45, 2.84, .565); signs(.568)
def new_jugs(items):                                   # the finished jug model (moulded bottom), empty and without its cap
    J = next(q for q in (f'{HERE}/../jug', f'{HERE}/../../jug', f'{HERE}/../../jug/out-new') if os.path.exists(q + '/base_shape.py') or q.endswith('out-new')); b = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=J + '/jug-hi.glb'); q = [o for o in bpy.data.objects if o not in b]; me = next(o.data for o in q if 'Body' in o.name)
    for o in q: bpy.data.objects.remove(o)
    for p, R in items: o = bpy.data.objects.new('jug', me); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(B(p)) @ R @ Matrix.Translation((0, 0, -.3))
def jugs(items):
    from importlib import import_module
    P = [(0, 0), (.137, 0), (.158, .008), (.163, .025), (.163, .135), (.147, .16), (.163, .185), (.163, .295), (.147, .32), (.163, .345), (.163, .405), (.137, .475), (.073, .52), (.048, .55), (.047, .6), (0, .6)]; n = 24
    me = bpy.data.meshes.new('jug'); me.from_pydata([(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), h - .3) for r, h in P for k in range(n)], [], [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(P) - 1) for k in range(n)]); me.shade_smooth(); me.materials.append(M('#86bdf2', .15, 0, .62))
    for p, R in items: o = bpy.data.objects.new('jug', me); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(B(p)) @ R
side = lambda yaw=0: Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y')
def load(dy, dz):                                      # 5 jugs in the chamber, 4 on the cart (close-up coordinates + offset)
    (new_jugs if what == 'closenew' else jugs)([((s * .31, .17 + L * .3 + dy, z + dz), side(.08 * s + L * .1)) for L in range(2) for s in (-1, 1) for z in (-.23, -.62)][:6] + [((-1.8 + (k - 1.5) * .31, .38 + dy, .25 + dz), side(math.pi / 2 + .2 * (k % 2))) for k in range(4)])
def old_close():
    t2, d2, inn, st = M('#4fa59d', .6, .35), M('#2c6763'), M('#1b2422', .9, .1), M('#8d969c', .4, .6); O = .92; Z = .46
    b = lambda w, h, d, m, x, y, z, **k: bx(w, h, d, m, x, y + O, z + Z, **k)
    b(1.6, 1.62, .06, inn, 0, .79, -.9); b(1.72, .08, 1, inn, 0, -.04, -.45); b(2.3, .9, 1.1, t2, 0, -.46, -.5); b(2.16, .22, .22, d2, 0, 1.7, .06); b(2.16, .1, .14, d2, 0, .02, .08)
    for s in (-1, 1): b(.06, 1.62, .96, inn, s * .83, .79, -.45); b(.22, 2.9, .2, d2, s * .97, .55, .06); cy(.04, 1.6, st, s * .4, 2.38 + O, -.45 + Z)
    b(1.56, .1, .82, st, 0, 1.53, -.45); b(1.9, .3, 1.1, d2, 0, 2, -.45); b(1.7, .08, .06, d2, 0, 1.62, .2); b(1.7, .08, .06, d2, 0, 3.17, .2)
    for i in range(9): b(.04, 1.55, .04, d2, -.8 + i * .2, 2.4, .2)
    b(1.4, .06, .9, M('#3d4a55', .6, .5), -1.8, .2, .25); b(.34, .6, .3, M('#7c858b'), 1.35, .25, .15); cy(.11, .07, M('#27c24a', .4), 1.35, .32 + O, .33 + Z, 'z', 24); cy(.14, .04, M('#f4cc1c'), 1.35, .32 + O, .31 + Z, 'z', 24)
    for x in (-.62, .62):
        for z in (-.38, .38): b(.05, 1.08, .05, st, -1.8 + x, -.38, .25 + z)
def move(o, x=0, y=0, z=0): o.location = o.location + B((x, y, z))
def new_close():
    o = glb('baler'); o['Baler_ChamberDoor'].rotation_mode = 'XYZ'; o['Baler_ChamberDoor'].rotation_euler = (math.radians(176), 0, 0); signs(.576)
    for s, n in ((1, 'Left'), (-1, 'Right')): q = o['Baler_DoorLatch_' + n]; q.rotation_mode = 'XYZ'; q.rotation_euler = (0, -s * math.radians(172), 0)
    glb('baler-press-stand', (1.35, 0, .61)); glb('baler-jug-cart', (-1.8, 0, .71)); return o
def bin_old():
    G = M('#5d6670', .7, 0)
    for s in (-1, 1): bx(.64, .62, .03, G, 0, .32, s * .56); bx(.03, .62, 1.09, G, s * .32, .32, 0); bx(.7, .04, .06, M('#f2c200', .42, .1), 0, .65, s * .56)
    bx(.61, .03, 1.09, G, 0, .025, 0)
def card_old():
    import random; r = random.Random(3).random; Y, K, X = M('#e2ad1c', .55, .1), M('#9a7412', .7, .1), M('#25282c', .75, .1)
    for s in (-1, 1): bx(1.15, .83, .04, Y, 0, .535, s * .405); bx(.04, .83, .85, Y, s * .555, .535, 0); bx(1.2, .05, .06, K, 0, .97, s * .425); bx(.06, .05, .9, K, s * .575, .97, 0); [(bx(.06, .08, .06, X, s * .495, .1, t * .345), cy(.05, .04, X, s * .495, .05, t * .345, 'x')) for t in (-1, 1)]
    for k in range(5): bx(.95 - r() * .25, .012, .62 + r() * .15, M('#b88d58', .9, .1), (r() - .5) * .2, .55 + k * .09, (k - 2) * .12, (1.25 + (r() - .5) * .3, (r() - .5) * .25, 0))
    bx(.62, .31, .002, M('#1d1d1d'), 0, .6, .447); text('CARDBOARD\nONLY', .08, 0, .6, .45, '#f2c230')
C = {'floor': ((3.1, 2.3, 5.9), (0, 1.95, 0), 40, 1.25), 'close': ((-.5, 2.75, 5.3), (-.35, 1.3, .2), 36, .75), 'part': ((1.5, 1.7, 2.6), (0, .45, 0), 45, .85)}
if what == 'old': old_floor(); c = 'floor'
elif what == 'new': glb('baler'); signs(.576); c = 'floor'
elif what == 'closeold': old_close(); load(.92, .46); c = 'close'
elif what == 'closenew': new_close(); load(.92, .46); c = 'close'
elif what == 'press':                                  # gate down, ram down on a small bale, straps on
    o = new_close(); move(o['Baler_BarGate_Lower'], y=-1.3); move(o['Baler_BarGate_Upper'], y=-.65); move(o['Baler_Ram'], y=-1.17); move(o['Baler_RamStage'], y=-.585); glb('bale-jugs-small', (0, .924, .01)); c = 'close'
elif what == 'left': glb('baler'); signs(.576); c = 'left'; C[c] = ((-4.2, 3.0, 4.2), (0, 1.8, 0), 40, 1.25)
elif what == 'back': glb('baler'); c = 'back'; C[c] = ((3.8, 3.3, -4.6), (0, 1.9, 0), 40, 1.25)
elif what == 'binold': bin_old(); c = 'part'
elif what == 'binnew': glb('sniffer-reject-bin'); c = 'part'
elif what == 'cardold': card_old(); c = 'part'
elif what == 'cardnew': glb('cardboard-bin'); text('CARDBOARD\nONLY', .08, 0, .6, .4495, '#f2c230'); c = 'part'
elif what == 'bales': 
    [glb('bale-jugs', p, y) for p, y in (((0, 0, 0), 0), ((0, .9, 0), math.pi), ((1.5, 0, .02), math.pi), ((1.48, .9, 0), 0), ((-1.3, 0, .6), .3))]; glb('bale-jugs-small', (.75, 0, 1.25), .1); c = 'b'; C[c] = ((1.2, 2.5, 5.2), (.35, .7, 0), 42, .7)
elif what == 'stand': glb('baler-press-stand', (.9, 0, 0), -.2); glb('baler-jug-cart', (-.35, 0, 0)); c = 'b'; C[c] = ((.9, 1.9, 3.3), (.1, .7, 0), 42, .85)
else: raise SystemExit('?')
loc, at, lens, asp = C[c]
f = bpy.data.meshes.new('floor'); f.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); f.materials.append(M('#8c8e92', .6, 0)); sc.collection.objects.link(bpy.data.objects.new('floor', f))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; g = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs; g[0].default_value = (.78, .81, .86, 1); g[1].default_value = .5
def aim(o, a): o.rotation_euler = (V(a) - o.location).to_track_quat('-Z', 'Y').to_euler()
fl = -1 if what == 'back' else 1; k = {'floor': 1, 'left': 1, 'back': 1, 'close': .8}.get(c, .55)
for p, e, s in (((-3.2, -4.5 * fl, 5.2), 330, 2.2), ((4.5, -3.5 * fl, 3), 130, 3), ((0, 5 * fl, 5), 130, 3)):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = e * k; l.size = s; o = bpy.data.objects.new('l', l); o.location = p; sc.collection.objects.link(o); aim(o, (0, 0, 1)); o.visible_camera = False
q = bpy.data.cameras.new('c'); q.lens = lens; o = bpy.data.objects.new('c', q); o.location = B(loc); sc.collection.objects.link(o); aim(o, B(at)); sc.camera = o
sc.render.engine = 'CYCLES'; y = sc.cycles; y.device = 'CPU'; y.samples = SAM; y.use_denoising = True; y.max_bounces = 5; y.transparent_max_bounces = 16; sc.render.threads_mode = 'FIXED'; sc.render.threads = 2
sc.render.resolution_x = W_; sc.render.resolution_y = int(W_ * asp); sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.35
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92; sc.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
