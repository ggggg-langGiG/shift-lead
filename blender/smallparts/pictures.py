# Old (rebuilt from the game's code) beside new, same camera and lights:  python pictures.py <picture> [width] [samples]
import sys; WHAT = sys.argv[1]; W_ = int(sys.argv[2]) if len(sys.argv) > 2 else 1000; SAM = int(sys.argv[3]) if len(sys.argv) > 3 else 40; sys.argv = sys.argv[:1]
from make_smallparts import *
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
PAINT.update(g_grey='#7c858e', g_black='#17191c', g_dark='#23282e', g_orange='#ff7a1a', g_red='#e0261b', g_yel='#f2c200', g_refl='#d8261c', g_motor='#8b9399', g_blue='#1e5fd8', g_yel2='#f2c21b', g_belt='#1d1f22', g_bench='#3d4a55', g_galv='#9aa3aa', g_gd='#596168')
EMIT.update(e_green='#36ff7a', e_goff='#0c2a14', e_aoff='#33240a', e_roff='#330c0a', e_red='#ff2a1a')
def bx(w, h, d, m, x, y, z, rot=None): box(w, h, d, m, x, y, z, 0, rot)
def cy(r, l, m, x, y, z, ax='y', s=20): lathe([(0, -l / 2), (r, -l / 2), (r, l / 2), (0, l / 2)], m, x, y, z, ax, s)
def ob(n): obj(n, (0, 0, 0), True)
def sph(r, m, x, y, z): lathe([(r * math.cos(t), r * math.sin(t)) for t in (-math.pi / 2 + math.pi * i / 8 for i in range(9))], m, x, y, z)
OLD = {}
def old(n):
    def d(f): OLD[n] = f; return f
    return d
@old('stack-light')
def _():
    ob('a'); cy(.018, .22, 'g_black', 0, .11, 0, s=8); cy(.046, .025, 'g_black', 0, .232, 0, s=14); cy(.046, .025, 'g_black', 0, .525, 0, s=14)
    for j, m in enumerate(('e_green', 'e_aoff', 'e_roff')): cy(.042, .085, m, 0, .29 + j * .09, 0, s=14)
@old('photo-eye')
def _(): ob('a'); bx(.045, .07, .05, 'g_orange', 0, 0, 0); cy(.014, .012, 'g_black', .026, 0, 0, 'x'); sph(.016, 'e_green', -.005, .04, 0); bx(.03, .012, .06, SD, -.03, -.03, 0)
@old('reflector')
def _(): ob('a'); cy(.035, .012, 'g_refl', 0, 0, 0, 'x'); cy(.04, .008, SD, -.008, 0, 0, 'x')
@old('gear-motor')
def _(): ob('a'); bx(.2, .22, .18, 'g_grey', 0, 0, 0); cy(.09, .3, 'g_grey', 0, 0, .24, 'z'); cy(.087, .05, 'g_dark', 0, 0, .415, 'z'); bx(.1, .08, .1, 'g_grey', 0, .125, .2); sph(.035, 'e_green', 0, .16, .06)
@old('motor-mount-roller')
def _():
    ob('a'); bx(.34, .27, .035, 'g_dark', 0, .28, .995); cy(.028, .15, ST, 0, .3, .92, 'z')
    for x in (-.135, .135):
        for y in (-.1, .07): bx(.035, .035, .02, ST, x, .3 + y, 1.02)
@old('touch-panel')
def _(): ob('a'); bx(.05, .05, .3, ST, 0, 1.62, .15); bx(.56, .42, .07, ST, 0, 1.62, .33); bx(.42, .3, .012, 'Screen', 0, 1.66, .37); cy(.045, .05, 'g_red', -.2, 1.45, .385, 'z'); cy(.06, .012, 'g_yel', -.2, 1.45, .37, 'z')
@old('control-box-robot')
def _(): ob('a'); bx(.05, 1.3, .05, 'g_grey', 0, .65, 0); bx(.32, .42, .14, 'g_grey', 0, 1.45, 0); bx(.24, .14, .01, 'Screen', 0, 1.4, .076); old_lamp(0, 1.62, .08)
def old_lamp(x, y, z): cy(.05, .03, 'g_black', x, y - .03, z, s=16); sph(.035, 'e_green', x, y, z)
@old('panel-decapper')
def _(): ob('a'); bx(.5, 1.2, .3, ST, 0, 1.3, .2); bx(.3, .3, .01, 'Screen', 0, 1.6, .355); old_lamp(0, 1.84, .37)
@old('motor-closeup')
def _():
    G, GD, D = 'g_motor', 'g_gd', 'g_dark'; ob('a'); cx = lambda r, l, m, x, y, z: cy(r, l, m, x, y, z, 'x', 24); cz = lambda r, l, m, x, y, z, s=24: cy(r, l, m, x, y, z, 'z', s)
    bx(3.6, .2, .08, 'g_galv', .3, .78, -.18); [cz(.045, .1, ST, .3 + k * .3, .86, -.12) for k in range(-5, 7)]; [bx(.08, 1.8, .08, 'g_galv', x, -.12, -.18) for x in (-1.2, 1.75)]; bx(1.95, 1.4, .04, GD, -.15, .15, -.3)
    bx(.34, .36, .32, G, -.05, -.15, -.1); cx(.15, .5, G, -.64, -.15, -.1); [cx(.155, .015, GD, -.45 - k * .065, -.15, -.1) for k in range(7)]; cx(.035, .2, ST, -.3, -.15, -.1); cx(.14, .06, D, -.92, -.15, -.1); bx(.7, .06, .36, GD, -.45, -.34, -.1)
    cz(RA, .05, ST, *DA); cz(RA * .4, .07, D, DA.x, DA.y, .07); bx(.02, RA * 1.4, .052, D, *DA); cz(RB, .04, 'ChainSteel', *DB, s=18); cz(RB * .35, .06, D, DB.x, DB.y, .07); bx(.03, RB * 1.6, .042, D, *DB); cz(.035, .4, ST, DB.x, DB.y, -.12)
    cx(.1, .05, ST, -.33, -.15, -.1); cx(.1, .05, ST, -.27, -.15, -.1); cx(.085, .02, 'OrangeRubber', -.3, -.15, -.1)
    bx(.22, .13, .2, GD, -.64, .06, -.1); cz(.035, .05, 'g_refl', -.68, .06, 0); cz(.045, .012, 'g_yel2', -.68, .06, -.003); cz(.022, .02, 'e_red', -.58, .06, 0)
    bx(.85, .06, .55, 'g_bench', 1.38, -.56, .1); [bx(.04, .44, .04, ST, 1.38 + x, -.81, .1 + z) for x in (-.38, .38) for z in (-.22, .22)]; bx(.56, .03, .16, D, 1.31, -.515, .12)
    c = [loop_at(LOOP * k / 120) + V((0, 0, .035)) for k in range(120)]; sweep(c, [(.016 * math.cos(-a * 1.0472), .016 * math.sin(-a * 1.0472)) for a in range(6)][::-1], 'g_belt', True)
    R = Matrix.Rotation(-math.pi / 2 + .25, 4, 'X'); XF[0] = Matrix.Translation((1.2, -.48, -.05)) @ R; torus(.12, .016, 'g_belt', 0, 0, 0, '+z', 32, 6, 1.2, .7); XF[0] = Matrix.Translation((1.56, -.48, -.05)) @ R
    for k in range(36): a = k / 36 * math.pi * 2; bx(.028, .012, .028, 'ChainSteel', math.cos(a) * .14, math.sin(a) * .09, 0, rz(a + math.pi / 2))
    XF[0] = Matrix.Identity(4); [(cz(.034, .03, ST, 1.12 + k * .13, -.47, .14, 6), cz(.042, .006, ST, 1.12 + k * .13, -.47, .123)) for k in range(4)]
    if WHAT == 'motor-guard':
        x0, x1, y0, y1 = -.98, .72, -.48, .8; bx(1.7, 1.28, .02, 'g_yel2', -.13, .16, .23); [bx(1.7, .02, .42, 'g_yel2', -.13, y, .02) for y in (y0, y1)]; [bx(.02, 1.28, .42, 'g_yel2', x, .16, .02) for x in (x0, x1)]
        [bx(.5, .025, .005, D, -.43, y1 - .2 - k * .07, .241) for k in range(6)]; bx(.32, .1, .004, 'g_black', .29, y1 - .18, .242); [(cz(.034, .03, ST, x, y, .26, 6), cz(.042, .006, ST, x, y, .243)) for x, y in BOLTS]
def put(name, at, ry=0, old_=False, s=1, only=None, hide=()):
    if old_: start('Old_' + name, False); OLD[name](); root, objs, t = finish({}, sc.collection)
    else: root, objs, t = build(name, sc.collection)
    root.location = K.B(at); root.rotation_euler = (0, 0, ry); root.scale = (s,) * 3
    for o in objs:
        if any(h in o.name for h in hide): o.hide_render = True
        if o.name.endswith(('Lamp_Amber', 'Lamp_Red')) and name == 'stack-light': o.data = o.data.copy(); o.data.materials[0] = material('e_aoff' if 'Amber' in o.name else 'e_roff')
    return root, objs
def flat(n, c, r):
    m = bpy.data.materials.new(n); m.use_nodes = True; p = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; return m
def aim(o, at): o.rotation_euler = (V(K.B(at)) - o.location).to_track_quat('-Z', 'Y').to_euler()
def area(loc, at, e, a, b):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy = a, b, e; o = bpy.data.objects.new('l', l); o.location = K.B(loc); sc.collection.objects.link(o); aim(o, at); o.visible_camera = False
def shoot(eye, at, lens, ratio, size=1, floor=0):
    me = bpy.data.meshes.new('floor'); f = floor; me.from_pydata([(-60, -60, f), (60, -60, f), (60, 60, f), (-60, 60, f)], [], [(0, 1, 2, 3)]); me.materials.append(flat('floor', (.5, .51, .53), .55)); sc.collection.objects.link(bpy.data.objects.new('floor', me))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(tc.outputs['Generated'], sx.inputs[0]); mr.inputs[1].default_value = -1; nt.links.new(sx.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    e = cr.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = .45, (.35, .36, .38, 1), .62, (.8, .83, .87, 1); bg.inputs[1].default_value = .55
    t = V(at); area(t + V((-1.5, 2.2, 2)) * size, at, 38 * size ** 2, 1.4 * size, .5 * size); area(t + V((2.2, .8, 1.6)) * size, at, 12 * size ** 2, 1 * size, 1 * size); area(t + V((.5, 1.8, -2)) * size, at, 18 * size ** 2, 1.5 * size, .4 * size)
    c = bpy.data.cameras.new('c'); c.lens = lens; c.clip_start = .005; o = bpy.data.objects.new('c', c); o.location = K.B(eye); sc.collection.objects.link(o); aim(o, at); sc.camera = o
    sc.render.engine = 'CYCLES'; cy_ = sc.cycles; cy_.device = 'CPU'; cy_.samples = SAM; cy_.use_denoising = True; cy_.max_bounces = 5; sc.render.threads_mode = 'FIXED'; sc.render.threads = 3
    sc.render.resolution_x = W_; sc.render.resolution_y = int(W_ * ratio); sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 88; sc.render.filepath = os.path.join(HERE, 'photos', '_' + WHAT + '.jpg'); bpy.ops.render.render(write_still=True)
P2 = math.pi / 2
if WHAT == 'stack-light': put('stack-light', (-.16, 0, 0), 0, True); put('stack-light', (.16, 0, 0)); shoot((.25, .55, 1.75), (0, .262, 0), 68, .66, .5)
if WHAT == 'photo-eye':
    for s, o in ((-.13, True), (.11, False)): put('photo-eye', (s, .1, 0), -P2 + .55, o); put('reflector', (s + .115, .08, 0), -P2 + .35, o)
    shoot((.02, .2, .8), (.048, .08, 0), 60, .45, .25)
if WHAT == 'gear-motor':
    for s, o in ((-.45, True), (.45, False)): put('motor-mount-roller', (s - 1.0, .0, -.68), .95, o); put('gear-motor', (s - 1.0 + 1.1 * math.sin(.95), .3, -.68 + 1.1 * math.cos(.95)), .95, o)
    shoot((.25, 1.0, 2.6), (0, .27, 0), 55, .46, .9)
if WHAT == 'panels':
    for s, o in ((-1.35, True), (.95, False)):
        for n, d in (('touch-panel', -.35), ('control-box-robot', .22), ('panel-decapper', .8)):
            put(n, (s + d, 0, 0), .15, o)
            if not o and n != 'touch-panel': e = A[n][3]['PLACE_PanelLamp']; q = Matrix.Rotation(.15, 3, 'Y') @ V(e); put('panel-lamp', (s + d + q.x, q.y, q.z), .15)
    shoot((-.05, 1.7, 5.6), (-.02, 1.2, .1), 38, .42, 1.8)
if WHAT in ('close-old', 'close-new', 'motor-guard'):
    h = ('Snapped', 'Chain', 'Debris'); o = WHAT == 'close-old'
    if WHAT == 'motor-guard': put('motor-closeup', (0, 0, 0), 0, False, 1, None, h + ('LIVE',)); shoot((1.3, .7, 3.6), (.3, -.02, 0), 46, .62, 1.7, -1)
    else:
        _, ob_ = put('motor-closeup', (0, 0, 0), 0, o, 1, None, h[:1] + ('Sprocket', 'DriveChain', 'Debris', 'GuardCover'))
        if not o:
            for b in ob_:
                if 'GuardBolt' in b.name: k = int(b.name[-1]) - 1; b.location = K.B((1.12 + k * .13, -.47, .12))
        shoot((.75, .45, 3.3), (.3, -.02, 0), 42, .62, 1.7, -1)
if WHAT == 'states':
    put('motor-closeup', (0, 0, 0), 0, False, 1, None, ('Belt', 'DriveChain', 'GuardCover', 'ShrinkWrap', 'GuardBolt')); [setattr(o, 'hide_render', False) for o in sc.objects if 'DriveChain_Snapped' in o.name or 'Spare' in o.name]
    shoot((.9, .5, 2.4), (.25, .1, 0), 42, .62, 1.7, -1)
if WHAT == 'all-parts':                                 # small ones are enlarged (x) so they can be seen
    T = {-2.2: [('touch-panel', .8, 0, 0), ('control-box-robot', .8, 0, 0), ('control-box-reject', .8, 0, 0), ('panel-sniffer', .8, 0, 0), ('panel-decapper', .8, 0, 0), ('panel-capper', .8, 0, 0), ('panel-capper-wide', .8, 0, 0), ('status-box', .8, 0, 0), ('eye-post', .8, 0, 0)],
         0: [('gear-motor', 1.7, .111, 0), ('motor-mount-roller', 1.6, -.145, -.98), ('motor-mount-turn', 1.5, -.045, -1.03), ('pump-skid', .75, 0, 0), ('pipe-valve-130', 1.7, .16, 0), ('pipe-valve-110', 1.7, .16, 0), ('lockout-switch', 3.4, .105, 0), ('junction-box', 2.4, .155, 0), ('e-stop', 5, .06, 0)],
         1.7: [('stack-light', 1.5, 0, 0), ('photo-eye', 5.5, .07, 0), ('reflector', 6, .054, 0), ('eye-post-short', 2.5, 0, 0), ('overhead-sensor', 5, .043, 0), ('panel-lamp', 5.5, .045, 0), ('beacon-amber', 3.5, .082, 0)]}
    def label(t, x, z):
        c = bpy.data.curves.new(t, 'FONT'); c.body = t; c.size = .1 if z > 1 else .125 if z > -1 else .15; c.align_x = 'CENTER'; o = bpy.data.objects.new(t, c); o.location = K.B((x, .004, z)); c.materials.append(MATS.get('lab') or MATS.setdefault('lab', flat('lab', (.03, .03, .03), .8))); sc.collection.objects.link(o)
    for z, row in T.items():
        for i, (n, s, y, dz) in enumerate(row):
            x = (i - (len(row) - 1) / 2) * (1.0 if len(row) > 7 else 1.1); ry = 1 if n == 'gear-motor' else -P2 + .55 if n in ('photo-eye', 'reflector', 'overhead-sensor') else .35; q = Matrix.Rotation(ry, 3, 'Y') @ V((0, 0, dz * s)); put(n, (x + q.x, y * s, z + q.z), ry, False, s); label((n if z > -1 else n.replace('control-box-', 'box-').replace('panel-', '')) + (f'  x{s:g}' if s > 2 else ''), x, z + .62)
    put('name-tag-board', (0, 1.35, -3.4), 0, False, .7); shoot((0, 6.5, 11), (0, .62, -.2), 51, .56, 3.6)
