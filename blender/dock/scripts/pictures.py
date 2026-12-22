"""Pictures, old and new with the same camera and lights.  python pictures.py <shot> old|new out.jpg [width] [samples]"""
import bpy, sys, os, math, glob
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, '..'); sys.argv, A = sys.argv[:1], sys.argv[1:]
from mathutils import Vector as V, Matrix
shot, which, out = A[:3]; WID = int(A[3]) if len(A) > 3 else 500; SAM = int(A[4]) if len(A) > 4 else 16
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
lin = lambda s: tuple(int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)); MM = {}
def M(c, r=.6, m=0, e=0):
    k = (c, r, m, e)
    if k in MM: return MM[k]
    x = MM[k] = bpy.data.materials.new('m'); x.use_nodes = True; p = next(n for n in x.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs
    p['Base Color'].default_value = (*lin(c), 1); p['Roughness'].default_value = r; p['Metallic'].default_value = m
    if e: p['Emission Color'].default_value = (*lin(c), 1); p['Emission Strength'].default_value = 1
    return x
def link(me, par=None): o = bpy.data.objects.new('o', me); o.parent = par; sc.collection.objects.link(o); return o
def box(w, h, d, m, x, y, z, par=None):
    me = bpy.data.meshes.new('b'); v = [(x + a * w / 2, -(z + c * d / 2), y + b * h / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(m); return link(me, par)
def cyl(r, l, m, x, y, z, ax='x', n=24, par=None):
    import bmesh; bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=l)
    if ax == 'x': bm.transform(Matrix.Rotation(math.pi / 2, 4, 'Y'))
    me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free(); me.transform(Matrix.Translation((x, -z, y))); me.materials.append(m); return link(me, par)
def old_truck(par, trailer=True, tractor=True):      # buildTruck(), the game's code
    B = lambda *a: box(*a, par); GY, TL, TW, C = -1.2, 15.6, 3.2, 15.6
    white, grey, tyre, rim, black = M('#e9ecef', .55, .2), M('#5d646b', .5, .5), M('#1a1b1d', .9), M('#b9bfc4', .3, .7), M('#17191c', .5)
    def wh(x, z): cyl(.46, .26, tyre, x, GY + .46, z, par=par); cyl(.22, .27, rim, x, GY + .46, z, par=par)
    B(TW, .25, TL, grey, 0, -.145, TL / 2); B(TW - .16, .02, TL - .1, M('#7a5a3a', .9), 0, -.0095, TL / 2)
    for s in (-1, 1):
        B(.05, 2.8, TL, white, s * (TW / 2 - .025), 1.4, TL / 2); z = .6
        while z < TL: B(.03, 2.8, .07, white, s * (TW / 2 + .015), 1.4, z); z += 1.3
        B(.04, 2.7, 1.45, white, s * (TW / 2 + .07), 1.4, .85); B(.15, 2.86, .15, grey, s * (TW / 2 - .07), 1.43, .07); B(.12, .1, .05, M('#ff2d20', e=1), s * (TW / 2 - .3), -.2, -.01)
    B(TW, .06, TL, white, 0, 2.83, TL / 2); B(TW - .004, 2.8, .06, white, 0, 1.4, TL - .028); B(TW, .2, .15, grey, 0, 2.76, .069); B(TW - .4, .1, .1, grey, 0, -.75, .15)
    for s in (-.9, .9): B(.08, .5, .08, grey, s, -.5, .15); B(.1, .95, .1, grey, s, -.725, TL - 3.2)
    for s in (-.5, .5): B(.15, .25, TL - .5, grey, s, -.4, TL / 2)
    for z in (1.9, 3.15):
        for s in (-1, 1): wh(s * 1.25, z); wh(s * .97, z)
    for s in (-1, 1): B(.04, .6, .5, black, s * 1.25, GY + .6, .95)
    if not tractor: return
    cab = M('#b3261e', .35, .4); B(1, .3, 7.2, grey, 0, GY + .85, C + 1.6); B(2.5, 2.6, 2.3, cab, 0, GY + 2.35, C + 2.35); B(2.1, 1.15, 1.6, cab, 0, GY + 1.55, C + 4.3); B(2.4, .3, .3, rim, 0, GY + .85, C + 5.15)
    B(2.2, .9, .05, M('#1b2a36', .1, .6), 0, GY + 2.95, C + 3.52); B(1.2, .7, .06, rim, 0, GY + 1.5, C + 5.11)
    for s in (-1, 1): cyl(.07, 2.6, rim, s * 1.15, GY + 3.2, C + 1.15, 'y', par=par); B(.25, .12, .5, grey, s * 1.3, GY + 1, C + 2)
    for z in (C - .4, C + .75):
        for s in (-1, 1): wh(s * 1.05, z); wh(s * .78, z)
    for s in (-1, 1): wh(s * 1.05, C + 4.35)
def old_door():                                      # scene.js bay door / whbuild.js dock doors; the curtain picture as plain ridges of colour
    sh, hz, hk = M('#eceef0', .5, .4), M('#ffc21a', .5), M('#151515', .8); d = M('#c4c9ce', .5, .4)
    cyl(.4, 4.9, sh, 0, 5.15, .55, n=14)
    box(4.6, (1 - OPEN) * 4.8, .1, sh, 0, 4.8 - (1 - OPEN) * 2.4, 0)
    for k in range(16):
        y = .15 + k * .3
        if y > OPEN * 4.8: box(4.6, .07, .102, d, 0, y, 0)
    for s in (-1, 1):
        box(.3, 4.8, .3, hz, s * 2.5, 2.4, .5)
        for k in range(5): box(.32, .3, .32, hk, s * 2.5, .4 + .9 * k, .5)
    box(2.2, .025, 1.59, M('#8d9398', .45, .6), 0, .0125, 1.105)
def old_pallet(y, seed):
    m, m2 = (M('#7f7058', .95),) * 2 if seed == 2 else (M('#a98048', .92), M('#8f6a38', .92))   # the stack's third pallet is the grey one
    for k in range(5): box(1.25, .025, .15, m, 0, y + .132, -.45 + k * .225)
    for z in (-.45, 0, .45): box(1.25, .095, .13, m2, 0, y + .072, z); box(1.25, .022, .14, m, 0, y + .011, z)
def glb(n, loc=(0, 0, 0), ry=0):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=n if os.path.isabs(n) else os.path.join(OUT, n + '.glb')); new = [o for o in bpy.data.objects if o not in before]
    e = bpy.data.objects.new('at', None); sc.collection.objects.link(e); e.location = (loc[0], -loc[2], loc[1]); e.rotation_euler = (0, 0, ry)
    for o in new:
        if o.parent is None: o.parent = e
    return {o.name.split('.')[0]: o for o in new}
def stage(floor=0, k=1, wide=60, span=10):
    me = bpy.data.meshes.new('f'); me.from_pydata([(-300, -300, floor), (300, -300, floor), (300, 300, floor), (-300, 300, floor)], [], [(0, 1, 2, 3)]); me.materials.append(M('#b4b7ba', .6)); link(me)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value = (.82, .85, .9, 1); b.inputs[1].default_value = .75 * k
def aim(o, at): o.rotation_euler = (V(at) - o.location).to_track_quat('-Z', 'Y').to_euler()
def light(loc, at, e, s):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = s; o = bpy.data.objects.new('l', l); o.location = loc; sc.collection.objects.link(o); aim(o, at); o.visible_camera = False
def cam(loc, at, lens): c = bpy.data.cameras.new('c'); c.lens = lens; c.clip_end = 500; o = bpy.data.objects.new('c', c); o.location = loc; sc.collection.objects.link(o); aim(o, at); sc.camera = o
G = lambda x, y, z: (x, -z, y)                       # game -> Blender
ratio = .56; OPEN = 0
if shot in ('truck', 'cab', 'rear', 'inside'):
    if which == 'old': old_truck(None)
    else: glb('trailer'); glb('tractor')
    if shot in ('rear', 'inside'):
        rack = os.path.join(OUT, '..', '..', 'rack', 'rack-lo.glb')
        for k in range(22, 4 if shot == 'rear' else 11, -1): glb(rack, (0 if k == 22 else .75 if k % 2 else -.75, 0, .8 + 1.2 * (k >> 1)))
    stage(-1.2); light(G(9, 12, 24), G(0, 0, 14), 2600, 6); light(G(14, 7, 2), G(0, 0, 6), 1300, 6); light(G(4, 6, -8), G(0, 1, 0), 700, 4)
    if shot == 'truck': cam(G(17, 4.6, 27.5), G(0, .45, 10.2), 38); ratio = .46
    if shot == 'cab': cam(G(6.2, 1.9, 24.6), G(.1, .55, 18.1), 38); ratio = .72
    if shot == 'rear': cam(G(3.0, 1.9, -6.0), G(.1, .8, 1.2), 34); ratio = .78
    if shot == 'inside': light(G(0, 2.3, 3), G(0, 0, 9), 90, 1.5); cam(G(.5, 1.7, -2.6), G(-.05, 1.0, 6), 26); ratio = .78
if shot == 'door':
    OPEN = .45; W = M('#c9ccce', .85)
    for s in (-1, 1): box(3, 7, .6, W, s * 3.8, 3.5, 0)
    box(4.6, 2.2, .6, W, 0, 5.9, 0)
    if which == 'old': old_door()
    else: d = glb('dock-door'); d['DockDoor_Curtain'].location.z += OPEN * 4.8; glb('dock-post', (-2.5, 0, .5)); glb('dock-post', (2.5, 0, .5)); glb('dock-leveler')
    stage(); light(G(5, 7, 7), G(0, 2, 0), 700, 3); light(G(-6, 4, 6), G(0, 2, 0), 260, 4); cam(G(3.9, 2.6, 11.2), G(0, 2.72, 0), 42); ratio = .85
if shot == 'pallet':
    if which == 'old':
        for k in range(6): old_pallet(k * .148, k)
        for o in [o for o in sc.objects]: o.location.x -= .85
        n0 = set(sc.objects); old_pallet(0, 0)
        for o in set(sc.objects) - n0: o.location = (.85, -.2, 0)
    else: glb('pallet-stack', (-.85, 0, 0)); glb('pallet', (.85, 0, .2))
    stage(); light(G(2, 4, 3), G(0, .3, 0), 110, 1.5); light(G(-4, 3, 2), G(0, .3, 0), 50, 2); cam(G(1.6, 1.75, 4.2), G(0, .3, 0), 44); ratio = .55
if shot == 'parts':
    glb('dock-post', (-2.75, 0, -1.6)); glb('dock-leveler', (-1.3, 0, -1.75)); glb('dock-leveler-lip', (-1.3, 0, 1.25)); glb('dock-bumper', (.35, .75, -.9)); glb('bollard', (.95, 0, -.8)); glb('wheel-chock', (.55, 0, .55), .6)
    glb('dock-light', (1.6, 1.1, -.9), -.5); box(.14, 1.4, .1, M('#5d646b'), 1.6, .7, -.96); glb('pallet-old', (2.0, 0, .75), .35); glb('pallet', (2.75, 0, -.75))
    stage(); light(G(4, 6, 6), G(0, .3, 0), 520, 3); light(G(-5, 4, 4), G(0, .3, 0), 220, 3); cam(G(.9, 2.7, 6.6), G(-.05, .55, -.3), 38); ratio = .54
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = SAM; c.use_denoising = True; c.max_bounces = 5; c.use_adaptive_sampling = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = 3
sc.render.resolution_x, sc.render.resolution_y = WID, int(WID * ratio); sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.95
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90; sc.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
