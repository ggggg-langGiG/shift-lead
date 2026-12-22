# Side-by-side pictures: the game's own shapes (rebuilt from its code) and the new kits, same camera and lights.
#   ../v/bin/python render.py belt|fence|stairs|floor|parts old|new width samples     (new = the browser GLBs in out/)
import sys; ARG = sys.argv[1:]; sys.argv = sys.argv[:1]
from kit_lib import *
WHAT, WHICH, WID, SAM = ARG[0], ARG[1], int(ARG[2]), int(ARG[3])
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
PAINT.update(FWall=('#939694', 0, .95))
KIT = {}
def put(name, x=0, z=0, a=0, y=0, sx=1):
    """Place a kit piece: floor point, turned a radians about y like three.js."""
    r = KIT[name]; M = Matrix.Translation(B((x, y, z))) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((sx, 1, 1, 1))
    for o in r.children:
        if o.type != 'MESH': continue
        q = o.copy(); q.parent = None; q.matrix_world = M @ o.matrix_local; q.hide_render = False; sc.collection.objects.link(q)
def load(*kits):
    for k in kits:
        bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'out', k + '.glb'))
    for o in list(bpy.data.objects):
        if o.parent is None and o.type == 'EMPTY': KIT[o.name] = o
        if o.type == 'MESH' and o.name != 'floor': o.hide_render = True
def flat(mat, w, h, d, x, y, z, a=0): box(w, h, d, mat, x, y, z, 0, Matrix.Rotation(a, 3, 'Y') if a else None)
def strip(pts, oa, ya, ob, yb, mat):
    f = path_frames(pts); vs = []; uv = []
    for p, m, s, L in f:
        for o_, y_, t in ((oa, ya, 0), (ob, yb, 1)): vs.append((p.x + m.x * o_ * s, y_, p.y + m.y * o_ * s)); uv.append((L / (.3 if mat == 'OldChain' else 1), t))
    up = V((0, 1, 0)) if ya == yb else None
    for k in range(len(f) - 1):
        n = up or V((f[k][1].x, 0, f[k][1].y)) * (1 if oa > 0 else -1); emit([vs[2 * k + i] for i in (0, 1, 3, 2)], [n] * 4, [[0, 1, 2, 3]], mat, [uv[2 * k + i] for i in (0, 1, 3, 2)])
def bez(x, z, a, n):
    c, s = math.cos(a), math.sin(a); o = []
    for j in range(n + 1): v = j / n; px, pz = 2 * (1 - v) * v * 1.5 + v * v * 1.5, v * v * 1.5; o.append((x + px * c + pz * s, z - px * s + pz * c))
    return o
def stage():
    for n, c, r in (('Ground', (.36, .37, .39), .6),):
        m = bpy.data.materials.new(n); m.use_nodes = True; p = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r
    f = bpy.data.meshes.new('floor'); f.from_pydata([(-200, -200, 0), (200, -200, 0), (200, 200, 0), (-200, 200, 0)], [], [(0, 1, 2, 3)]); f.materials.append(m); sc.collection.objects.link(bpy.data.objects.new('floor', f))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sx.inputs[0]); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1
    nt.links.new(sx.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    e = cr.color_ramp.elements; e[0].position = .45; e[0].color = (.35, .36, .38, 1); e[1].position = .62; e[1].color = (.8, .83, .87, 1); bg.inputs[1].default_value = .6
def aim(o, at): o.rotation_euler = (V(at) - o.location).to_track_quat('-Z', 'Y').to_euler()
def area(loc, at, e, sx, sy):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; o = bpy.data.objects.new('l', l); o.location = B(loc); sc.collection.objects.link(o); aim(o, B(at)); o.visible_camera = False
def shoot(cam, at, lens, asp, k=1):
    c = bpy.data.cameras.new('c'); c.lens = lens; c.clip_start = .02; o = bpy.data.objects.new('c', c); o.location = B(cam); sc.collection.objects.link(o); aim(o, B(at)); sc.camera = o
    x, y, z = at; area((x - 3, 5.5, z + 4), at, 180 * k, 5, 1.2); area((x + 5, 3.5, z + 3), at, 70 * k, 2.5, 2); area((x, 5, z - 5), at, 80 * k, 6, 1.5)
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = SAM; cy.use_denoising = True; cy.max_bounces = 5; cy.transparent_max_bounces = 24; sc.render.threads_mode = 'FIXED'; sc.render.threads = 3
    sc.render.resolution_x = WID; sc.render.resolution_y = int(WID * asp); sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.1
    sc.render.filepath = os.path.join(HERE, 'work', f'{WHAT}-{WHICH}.png'); bpy.ops.render.render(write_still=True)
old = WHICH == 'old'; stage(); obj('Old')
def old_belt(pts, posts, legs):
    strip(pts, -.16, 1.02, .16, 1.02, 'OldChain')
    for s in (-1, 1):
        strip(pts, s * .215, .86, s * .215, 1.036, ST); strip(pts, s * .16, 1.031, s * .215, 1.031, ST)
        for y in (1.2, 1.38): strip(pts, s * .225, y, s * .225, y + .035, AL)
    for (x, z), a in posts:
        for s in (-1, 1): flat(AL, .02, .4, .02, x + math.sin(a) * s * .232, 1.22, z + math.cos(a) * s * .232)
    for (x, z), a in legs:
        for s in (-1, 1): flat(ST, .05, .86, .05, x + math.sin(a) * s * .17, .43, z + math.cos(a) * s * .17, a)
        flat(ST, .04, .04, .34, x, .22, z, a)
AL, YP, DG, SY, BP = 'AluminiumBrushed', 'YellowPaint', 'PaintedSteelDarkGrey', 'SafetyYellow', 'BlackPaint'
def new_belt():
    for x in (-3.6, -2.4, -1.2): put('Belt_Straight_1200', x)
    put('Belt_Bend_90'); 
    for z in (1.5, 2.7): put('Belt_Straight_1200', 1.5, z, -math.pi / 2)
    for x in (-3.0, -1.4): put('Belt_Legs', x)
    put('Belt_Legs', 1.125, .375, -math.pi / 4 * 1.0); put('Belt_Legs', 1.5, 2.1, -math.pi / 2); put('Belt_Legs', 1.5, 3.7, -math.pi / 2)
    put('Belt_Joint', -1.2)
BP_ = [(-3.6, 0)] + bez(0, 0, 0, 8) + [(1.5, 3.9)]
OB = ([((-3.3, 0), 0), ((-2.1, 0), 0), ((-.9, 0), 0), ((.587, .073), -.274), ((1.427, .913), -1.296), ((1.5, 1.8), -math.pi / 2), ((1.5, 3.0), -math.pi / 2)], [((-3.0, 0), 0), ((-1.4, 0), 0), ((1.125, .375), -math.pi / 4), ((1.5, 2.1), -math.pi / 2), ((1.5, 3.7), -math.pi / 2)])
def chainmat():
    m = bpy.data.materials.new('OldChain'); m.use_nodes = True; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(HERE, 'work', 'oldchain.png')); t.image.colorspace_settings.name = 'Non-Color'
    nt.links.new(t.outputs[0], p.inputs['Base Color']); p.inputs['Metallic'].default_value = .72; p.inputs['Roughness'].default_value = .3; MATS['OldChain'] = m
def old_curtain(x, z, a, h):
    c, s = math.cos(a), math.sin(a); flat(YP, .09, h, .09, x, h / 2 + .02, z, a); flat(BP, .012, h - .3, .05, x + .047 * c, h / 2 + .02, z - .047 * s, a); flat(YP, .18, .02, .18, x, .01, z, a); lathe([(0, -.016), (.011, -.011), (.016, 0), (.011, .011), (0, .016)], 'StatusLED', x, h + .04, z, s=8, crease=.3)
def old_fence(x0, z0, x1, z1, h, yellow=False, p0=0):
    L = math.hypot(x1 - x0, z1 - z0); n = max(1, math.ceil(L / 2.4)); a = math.atan2(-(z1 - z0), x1 - x0); f = lambda t: (x0 + (x1 - x0) * t, z0 + (z1 - z0) * t); d = ((x1 - x0) / L, (z1 - z0) / L)
    for k in range(n + 1): p = f(k / n); b = p0 if k == 0 else 0; flat(YP if yellow and k in (0, n) else DG, .04, h - b, .04, p[0], (h + b) / 2, p[1])
    for y in (.08, h - .03): p = f(.5); flat(YP if yellow and y > 1 else DG, L, .025, .025, p[0], y, p[1], a)
    for k in range(n):
        p = f((k + .5) / n); w = L / n - .05; H = h - .18; q = [(p[0] + d[0] * u * w / 2, .1 + H / 2 + v * H / 2, p[1] + d[1] * u * w / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        quad(q, (-d[1], 0, d[0]), 'FenceMesh', [(0, 0), (w / .2, 0), (w / .2, H / .2), (0, H / .2)])
if WHAT == 'belt':
    if old: chainmat(); old_belt(BP_, *OB)
    else: load('belt-kit'); new_belt()
    finish('OldRoot'); shoot((-2.7, 2.35, 3.7), (-.25, .78, .6), 34, .56)
if WHAT == 'beltclose':
    if old: chainmat(); old_belt(BP_, *OB)
    else: load('belt-kit'); new_belt()
    finish('OldRoot'); shoot((-2.35, 1.72, 1.25), (-1.15, 1.08, -.02), 36, .56, .7)
if WHAT == 'fence':
    if old:
        old_fence(-2.4, 0, -.65, 0, 1.1, True); old_fence(.65, 0, 3.0, 0, 1.1, True); old_curtain(-.65, 0, 0, 1.1); old_curtain(.65, 0, math.pi, 1.1); old_fence(-2.4, 0, -2.4, -3.6, 2.1, False, 1.1); old_fence(3.0, 0, 3.0, -3.6, 2.1, False, 1.1); old_curtain(-2.4, -3.75, 0, 1.9); old_curtain(3.0, -3.75, math.pi, 1.9)
    else:
        load('fence-kit'); L1, L2 = 1.75 / 1.2, 2.35 / 2.4
        put('Fence_Bay_1100_YellowTop_W1200', -2.4, 0, sx=L1); put('Fence_Bay_1100_YellowTop_W2400', .65, 0, sx=L2); put('LightCurtainPost_1100', -.65); put('LightCurtainPost_1100', .65, 0, math.pi)
        for x in (-2.4, 3.0):
            put('Fence_Post_1100_Yellow', x); put('Fence_PostTop_1100to2100', x)
            for k in range(2): put('Fence_Bay_2100_W2400', x, -1.8 * k, math.pi / 2, sx=.75); put('Fence_Post_2100', x, -1.8 * (k + 1))
            put('LightCurtainPost_1900', x, -3.75, 0 if x < 0 else math.pi)
    finish('OldRoot'); shoot((-2.6, 1.75, 4.6), (.15, .92, -.9), 32, .56, 1.2)
if WHAT == 'stairs':
    if old:
        PAINT['T'] = ('#d9a514', .35, .55); chainmat(); old_belt([(0, -4), (0, 4)], [((0, z), math.pi / 2) for z in (-2.2, 2.2, 1)], [((0, z), math.pi / 2) for z in (-2.6, 2.6)])
        TOP, N, RUN, HF, W = 2.135, 7, .3, .82, 1.3; FT = HF + 1.8; X0 = FT + .15; ZR = W / 2 + .05
        flat('T', HF * 2, .06, W, 0, TOP - .03, 0)
        for s in (-1, 1):
            flat(YP, HF * 2, .12, .03, 0, TOP + .06, s * (W / 2 + .015))
            for x in (-1, 1): flat(YP, .08, TOP - .06, .08, x * (HF - .06), (TOP - .06) / 2, s * (W / 2 - .06))
            z = s * ZR
            for x in (-1, 1):
                bar((x * X0, -.08, s * (W / 2 + .03)), (x * HF, TOP - .08, s * (W / 2 + .03)), .05, .2, YP, 0)
                for y, r in ((1, .025), (.5, .018)): rodab((x * X0, y, z), (x * HF, TOP + y, z), r, YP, 8)
                rodab((x * X0, 0, z), (x * X0, 1, z), .03, YP, 8); rodab((x * HF, TOP, z), (x * HF, TOP + 1, z), .03, YP, 8)
            for y, r in ((1, .025), (.5, .018)): rodab((-HF, TOP + y, z), (HF, TOP + y, z), r, YP, 8)
        for x in (-1, 1):
            for j in range(1, N): tx = x * (HF + (N - j) * RUN - RUN / 2); ty = j * TOP / N; flat('T', RUN + .02, .04, W, tx, ty - .02, 0); flat('StairNosing', .03, .045, W, tx + x * .135, ty - .015, 0)
    else:
        load('belt-kit', 'crossover-stairs'); put('CrossoverStairs_Root')
        for k in range(-4, 3): put('Belt_Straight_1200', 0, 1.2 * k + .6, -math.pi / 2)
        for z in (-2.6, 2.6): put('Belt_Legs', 0, z, -math.pi / 2)
    finish('OldRoot'); shoot((3.9, 2.9, 6.6), (.1, 1.42, 0), 36, .66, 1.6)
if WHAT == 'floor':
    PAINT.update(W=('#d9dcd6', 0, .7), Y=('#ffc21a', 0, .6))
    if old:
        def fl(m, w, d, x, y, z): quad([(x - w / 2, y, z - d / 2), (x - w / 2, y, z + d / 2), (x + w / 2, y, z + d / 2), (x + w / 2, y, z - d / 2)], (0, 1, 0), m)
        for z in (-.925, .925): fl('Y', 8.8, .25, 0, .015, z)
        for k in range(8): fl('W', .55, 1.45, -3.85 + 1.1 * k, .016, 0)
        fl('FloorCoatGrey', 8.8, 3, 0, .012, -3.6)
        for x in (-3, 0, 3): fl('Y', 1.4, .18, x, .024, -3.6)
        for y in (.55, 1.05): flat(SY, 6, .08, .08, 0, y, -1.9)
        for x in (-3, -1, 1, 3): flat(SY, .1, 1.1, .1, x, .55, -1.9)
    else:
        load('floor-markings', 'safety-rail')
        for z in (-.925, .925): [put('Paint_WalkwayEdge_250_L1100', -4.4 + 1.1 * k, z) for k in range(8)]
        for k in range(8): put('Paint_CrosswalkBar_550x1450', -3.85 + 1.1 * k)
        for k in range(9):
            for j in range(3): put('Floor_LaneCoat_1000', -4 + k, -4.6 + j)
        for x in (-3, 0, 3): put('Paint_LaneDash_1400x180', x, -3.6)
        for x in (-3, -1, 1): put('SafetyRail_Bay_2000', x, -1.9)
        for x in (-3, -1, 1, 3): put('SafetyRail_Post', x, -1.9)
    finish('OldRoot'); shoot((-3.0, 2.1, 4.0), (-.2, .35, -1.2), 34, .56, 1.2)
if WHAT == 'parts':
    load('belt-kit', 'fence-kit', 'safety-rail', 'floor-markings')
    X = lambda n, x, z=0, a=0, y=0: put(n, x, z, a, y)
    X('Belt_End_Idle', -2.9, 2.6, 0, -.85); X('Belt_End_Drive', -2.05, 2.6, 0, -.85); X('Belt_Joint', -1.1, 2.6, 0, -.84); X('Belt_ChainPlate', -.7, 2.7, .5, -1.0); X('Belt_Legs', -.7, 1.4)
    X('LightCurtainPost_1900', .1, .6, -1.0); X('LightCurtainPost_1100', .6, 1.2, -1.0); X('SafetyRail_Post', 1.1, 1.3); X('SafetyRail_Bay_2000', 1.1, 1.3); X('Paint_HatchTile_1100', 3.6, .3)
    X('Fence_Gate_1000', -3.6, -.8); X('Fence_Post_2100', -3.6, -.8); X('Fence_Post_2100', -2.6, -.8); X('Fence_Bay_2100_W1200', -2.6, -.8); X('Fence_Post_2100', -1.4, -.8); X('Fence_Bay_1100_YellowTop_W2400', -.6, -.8); X('Fence_Post_1100_Yellow', -.6, -.8); X('Fence_Post_1100_Yellow', 1.8, -.8); X('Fence_Post_2000_Yellow', 2.4, -.8); X('Fence_Bay_2000_YellowTop_W1270', 2.4, -.8); X('Fence_Post_2000_Yellow', 3.67, -.8)
    X('Guide_Arrow', 2.9, 2.6, 0); X('Paint_TapeCorner_300', 1.8, 2.5); X('Paint_CrosswalkBar_550x1450', .5, 2.7, 1.2)
    finish('OldRoot'); shoot((0, 3.1, 7.9), (.05, .68, .1), 32, .56, 1.6)
