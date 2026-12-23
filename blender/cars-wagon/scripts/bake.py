"""Bakes the detailed wagon onto one 1024 set: colour, roughness+metal, normal (tex_*.png)."""
import sys, os, time; sys.path.insert(0, '.')
import numpy as np, bpy, scene as K, car, wagon_shape as S, atlas as AT
from kit import *
t0 = time.time(); K.reset(); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
M = car.mats(); M['PaintP'] = M['Paint']; tags = np.load('tags.npy'); PT = np.load('parts.npy', allow_pickle=True); FR = np.load('frames.npy', allow_pickle=True)[0]
HIDE = {'LampGlass', 'LampRed', 'LampAmberGlass', 'LensGlass'}; body, small = [], []
d = {}
for (g, m, P, T, N), t in zip(PT, tags):
    if m in HIDE and not (m == 'LampRed' and np.ptp(np.asarray(P, float)[:, 1]) < .05): continue
    if t in ('mirror', 'rails', 'wipers', 'exhaust', 'cabin'): continue
    if m == 'CabinDark': m = 'Black'      # gaps read as dark lines
    d.setdefault(('small' if t in ('plate', 'sticker') else 'body', m), []).append((P, T, N))
for (k, m), v in d.items(): (small if k == 'small' else body).append(car.group(f'{k}_{m}', m, v, M))
W = np.load('wheel.npy', allow_pickle=True); w = {}; OFF = np.array([6., 5., 0.])
for m, P, T, N in W: w.setdefault(m, []).append((np.asarray(P, float) + OFF, T, N))
for m, v in w.items(): body.append(car.group('w_' + m, m, v, M))
P, T = np.load('caliper.npy', allow_pickle=True); body.append(car.group('w_cal', 'Caliper', [(np.asarray(P, float) + OFF, T, fnorm(np.asarray(P, float), np.asarray(T, int)))], M))
for i, m in enumerate(AT.PATCH): c = np.array([10., 5., i * .3]); P = np.array([c + [0, a * .1, b * .1] for a, b in ((-1, 1), (-1, -1), (1, -1), (1, 1))]); body.append(K.add('patch_' + m, P, [(0, 1, 2), (0, 2, 3)], M[m], np.tile([1., 0, 0], (4, 1))))
# ---- targets
def target(items, name):
    n = 0; Ps, Ts, Ns, Us = [], [], [], []
    for P, T, N, U in items: Ps.append(P); Ts.append(np.asarray(T, int) + n); Ns.append(N); Us.append(U); n += len(P)
    P, T, N, U = [np.concatenate(a) for a in (Ps, Ts, Ns, Us)]; m = bpy.data.materials.new(name); m.use_nodes = True; o = K.add(name, P, T, m, N); l = o.data.uv_layers.new(); l.data.foreach_set('uv', U[T.ravel()].astype('f').ravel()); return o, m
P, T = mesh(S.body, *S.BOX, .035); N = normals(S.body, P); c = P[T].mean(1); n = normals(S.body, c); it = []
for ch, k in dict(side=n[:, 0] > .22, top=(n[:, 1] > .35), front=(n[:, 2] > .12) & (c[:, 2] > 1.2) & (n[:, 1] < .93), rear=(n[:, 2] < -.12) & (c[:, 2] < -1.5) & (n[:, 1] < .93)).items(): p, t, nn = compact(P, T[k], N); it.append((p, t, nn, AT.uv(ch, p)))
a = np.linspace(0, 2 * np.pi, 64, endpoint=False); y, z = np.sin(a) * .326, np.cos(a) * .326; P = np.concatenate([[[.135, 0, 0]], np.stack([np.full(64, .135), y, z], 1)]); T = np.array([(0, 1 + (i + 1) % 64, 1 + i) for i in range(64)])
if np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]])[0] < 0: T = T[:, ::-1]
it.append((P + OFF, T, np.tile([1., 0, 0], (65, 1)), AT.uvwheel(P[:, 1], P[:, 2])))
x0, y0, tw, th = AT.TREAD; U, V = np.meshgrid(np.linspace(-.05, 1.05, 7), np.linspace(-.03, 1.03, 5), indexing='ij'); an = U.ravel() * 2 * np.pi / 40; rr = .3165
P = np.stack([(V.ravel() - .5) * .205, rr * np.sin(an), rr * np.cos(an)], 1); T = quads(7, 5); N = P * [0, 1, 1] / rr
if (fnorm(P, T) * N).sum() < 0: T = T[:, ::-1]
it.append((P + OFF, T, N, np.stack([x0 + tw * U.ravel(), y0 + th * V.ravel()], 1) / AT.A))
for i, m in enumerate(AT.PATCH): c = np.array([10.002, 5., i * .3]); q = np.array([(-1, 1), (-1, -1), (1, -1), (1, 1)]); P = np.stack([np.full(4, c[0]), c[1] + q[:, 0] * .08, c[2] + q[:, 1] * .08], 1); x, y = AT.PATCH[m]; it.append((P, np.array([(0, 1, 2), (0, 2, 3)]), np.tile([1., 0, 0], (4, 1)), (np.array([x + 10, y + 10]) + q[:, ::-1] * [-10, 10]) / AT.A))
TA = target(it, 'bakeBody'); it = []
def rect(b, uv): return np.stack([b[0] + b[2] * uv[:, 0], b[1] + b[3] * uv[:, 1]], 1) / AT.A
c, R = FR['plate0']; q = np.array([(0, 0), (1, 0), (1, 1), (0, 1.)]); it.append((c + (q[:, :1] - .5) * .305 * R[:, 0] + (q[:, 1:] - .5) * .152 * R[:, 1] + R[:, 2] * .004, np.array([(0, 1, 2), (0, 2, 3)]), np.tile(R[:, 2], (4, 1)), rect(AT.PLATE, q)))
P, N = FR['sticker']; T = quads(25, 5); T = T if (fnorm(P, T) * N).sum() > 0 else T[:, ::-1]; u, v = np.meshgrid(np.linspace(0, 1, 25), np.linspace(0, 1, 5), indexing='ij'); it.append((P + N * .004, T, N, rect(AT.STICK, np.stack([u.ravel(), v.ravel()], 1))))
TB = target(it, 'bakeSmall')
# ---- materials that shine their own values
FLAT = dict(Glass=((.012, .015, .015), .06, 0), GlassDark=((.012, .015, .015), .06, 0), LampRed=((.45, .015, .015), .2, 0))
TINT = dict(LampRedInner=(.42, .08, .08), LampAmber=(.62, .55, .5), Seat=(.45, .45, .45))
def emit(mode):
    for m in bpy.data.materials:
        if m.name.startswith('bake'): continue
        t = m.node_tree; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); N = t.nodes.new; L = t.links.new; e = N('ShaderNodeEmission'); p = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if m.name in FLAT: c, r, me = FLAT[m.name]; e.inputs[0].default_value = (*c, 1) if mode == 'col' else (1, r, me, 1)
        elif p is None: continue
        elif mode == 'col':
            i = p.inputs['Base Color']
            if i.links: L(i.links[0].from_socket, e.inputs[0])
            else: e.inputs[0].default_value = tuple(np.array(i.default_value) * np.array((*TINT.get(m.name, (1, 1, 1)), 1)))
        else:
            C = N('ShaderNodeCombineColor'); C.inputs[0].default_value = 1; C.inputs[2].default_value = p.inputs['Metallic'].default_value; i = p.inputs['Roughness']
            if m.name == 'Paint':
                ds, cr = car.MASK['Paint']; a = N('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; L(ds, a.inputs[0]); a.inputs[1].default_value = .62; a.inputs[2].default_value = .15; b = N('ShaderNodeMath'); b.operation = 'ADD'; L(a.outputs[0], b.inputs[0]); L(cr, b.inputs[1]); L(b.outputs[0], C.inputs[1]); C.inputs[2].default_value = .15
            elif i.links: L(i.links[0].from_socket, C.inputs[1])
            else: C.inputs[1].default_value = i.default_value
            L(C.outputs[0], e.inputs[0])
        L(e.outputs[0], o.inputs[0])
def bake(mode):
    img = bpy.data.images.new(mode, AT.A, AT.A, float_buffer=True); img.colorspace_settings.name = 'Non-Color'; s.cycles.samples = dict(ao=24, nor=8).get(mode, 8); s.render.bake.margin = 6
    for (o, m), hi, clear in ((TA, body, True), (TB, small, False)):
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n
        for h in small: h.hide_render = clear
        bpy.ops.object.select_all(action='DESELECT'); [h.select_set(True) for h in hi]; o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type=dict(ao='AO', nor='NORMAL').get(mode, 'EMIT'), use_selected_to_active=True, cage_extrusion=.022, max_ray_distance=.17, use_clear=clear, margin=6)
        if mode == 'nor' and clear: pass
    a = np.empty(AT.A**2 * 4, 'f'); img.pixels.foreach_get(a); np.save(f'b_{mode}.npy', a.reshape(AT.A, AT.A, 4)); print(mode, round(time.time() - t0, 1), flush=True)
world = bpy.data.worlds.new('W'); s.world = world; world.light_settings.distance = .12
bake('ao'); bake('nor'); emit('col'); bake('col'); emit('orm'); bake('orm')
