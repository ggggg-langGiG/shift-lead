"""Game version: unwraps the light mesh, bakes the detailed car onto it (normal, colour, shade/rough/metal) and writes the GLB with _hi, _mid, _lo."""
import sys, os, time, json; sys.path.insert(0, '.')
import numpy as np, bpy, scene as K, offroad_shape as S, oshoot as O, lowparts as LP
from kit import rot, normals, fnorm
SIZE = 1024; t0 = time.time(); C = bpy.context; XW = O.XW; hx = lambda name: .7 * len(name)
M = O.M
# ---- the detailed car again, one object per tag and material (oshoot built its own copy: remove it)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
M['MirrorGlass'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.20, .22, .24, 1)      # no mirror in the game: a sky-grey instead
for k_, c_ in (('LampChrome', (.12, .125, .13, 1)), ('LampClear', (.28, .26, .26, 1))): M[k_].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = c_
SKIP = {'Glass', 'GlassDark', 'LampGlass', 'LampRed', 'LensGlass'}; HI = {}
def hobj(tag, mat, P, T, N): HI.setdefault(tag, []).append(K.add(f'H_{tag}_{mat}', P, T, M[mat], N))
d = {}
for g, m, P, T, N, tag in O.parts:
    if m in SKIP: continue
    if m == 'HookOrange': tag = 'hook'
    if tag == 'rack' and m in ('LampBlack', 'LampChrome', 'LampClear'): tag = 'bar'
    d.setdefault((tag, m), []).append(O.A(P, T, N))
def join(v): n = np.cumsum([0] + [len(x[0]) for x in v]); return np.concatenate([x[0] for x in v]), np.concatenate([x[1] + k for x, k in zip(v, n)]), np.concatenate([x[2] for x in v])
for (tag, m), v in d.items(): hobj(tag, m, *join(v))
for name, R, t in (('WheelFL', np.eye(3), np.array([XW, S.YW, S.ZF])), ('Spare', rot('y', np.pi / 2), np.array([0, 1.045, -2.010]))):
    w = {}; r = rot('x', .0)
    for m, P, T, N in O.W: w.setdefault(m, []).append((P @ R.T + t, T, N @ R.T))
    for m, v in w.items(): hobj(name, m, *join(v))
for y, z, b in ((.602, 2.022, 0), (.564, -2.012, 1)):
    for s, sz, yy in (('MUD 318', .066, y - .008), ('WATER WORKS', .018, y + .056)): O.text(s, sz, (0, yy, z), b)
C.view_layer.update()
for o in [o for o in bpy.data.objects if o.type == 'FONT']:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get())); q = bpy.data.objects.new('H_plate_ink', me); q.matrix_world = o.matrix_world.copy(); C.scene.collection.objects.link(q); HI['plate'].append(q); bpy.data.objects.remove(o)
# ---- light parts as objects with texture coordinates in metres x weight
img = {k: bpy.data.images.new(k, SIZE, SIZE, alpha=False) for k in ('nor', 'col', 'orm', 'ao')}
for k in ('nor', 'orm', 'ao'): img[k].colorspace_settings.name = 'Non-Color'
img['col'].generated_color = (.02, .02, .02, 1); img['nor'].generated_color = (0, 0, 0, 1)
LM = bpy.data.materials.new('OffroadBody'); LM.use_nodes = True; tn = LM.node_tree.nodes.new('ShaderNodeTexImage'); LM.node_tree.nodes.active = tn
HI['skin'] += HI['lining']                                                  # so a gap between panels bakes as a clean dark line, not as holes
low = []; glass = []
def lobj(tag, P, T, N, w, mir, uv=None, kind=''):
    o = K.add('L_' + tag, P, T, LM, N); me = o.data; u = me.uv_layers.new(name='UVMap'); o['tag'], o['w'], o['mir'], o['kind'] = tag, w, mir, kind
    if uv is not None:
        li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li); u.data.foreach_set('uv', (np.asarray(uv)[li] * w).astype('f').ravel()); o['uv'] = 1
    low.append(o); return o
for tag, P, T, N, w, mir, gl in np.load('../w/low.npy', allow_pickle=True):
    P, T, N = O.A(P, T, N)
    if gl: glass.append((P, T, N)); continue
    lobj(tag, P, T, N, w, bool(mir))
WL = LP.wheel()
for name, R, t, k in (('WheelFL', np.eye(3), np.array([XW, S.YW, S.ZF]), 1.), ('Spare', rot('y', np.pi / 2), np.array([0, 1.045, -2.010]), .75)):
    for kind, P, T, N, uv in WL:
        if name == 'Spare' and kind == 'inner': continue
        lobj(name, P @ R.T + t, T, N @ R.T, k * dict(disc=1.25, inner=.25, tread=1.)[kind], False, uv, kind)
def sel(objs, act=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    C.view_layer.objects.active = act or objs[0]
for o in low:
    if 'uv' in o: continue
    sel([o]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=np.radians(62), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
def uvs(o): a = np.empty(len(o.data.loops) * 2, 'f'); o.data.uv_layers[0].data.foreach_get('uv', a); return a.reshape(-1, 2)
def tri(o): v = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', v); p = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', p); return p.reshape(-1, 3), v
for o in low:
    if 'uv' in o: continue
    a = uvs(o); p, v = tri(o); q = a.reshape(-1, 3, 2); e, f = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; A2 = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]).sum(); q = p[v].reshape(-1, 3, 3); A3 = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum()
    o.data.uv_layers[0].data.foreach_set('uv', (a * np.sqrt(A3 / A2) * o['w']).ravel())
sel(low); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.0025, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
a = np.concatenate([uvs(o).reshape(-1, 3, 2) for o in low]); e, f = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; print('uv', a.min(), a.max(), 'fill', round(float(np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]).sum() / 2), 2), round(time.time() - t0), 's', flush=True)
grp = {}                                                                    # one object per tag: far fewer bakes
for o in low: grp.setdefault((o['tag'], bool(o['mir']), o['kind']), []).append(o)
low = []
for v in grp.values():
    if len(v) > 1: sel(v); bpy.ops.object.join()
    low.append(v[0])
bgrp = {}
# ---- bake
s = C.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.render.bake.use_selected_to_active = True; s.render.bake.margin = 0; s.render.bake.use_clear = False; s.cycles.use_denoising = False
REACH = dict(skin=(.035, .145), flare=(.02, .08), bumper=(.03, .11), rack=(.012, .05), bar=(.02, .05), board=(.02, .06), mirror=(.02, .06), step=(.02, .06), snorkel=(.02, .06), plate=(.012, .03), WheelFL=(.03, .14), Spare=(.03, .14), lining=(.05, .12), cabin=(.05, .16), under=(.03, .1), hook=(.012, .04), floor=(.02, .12))
def emit(which):
    for m in {o.data.materials[0] for v in HI.values() for o in v}:
        t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); L = t.links.new
        if which is None: L(p.outputs[0], out.inputs[0]); continue
        e = t.nodes.get('BakeEmit') or t.nodes.new('ShaderNodeEmission'); e.name = 'BakeEmit'
        for l in list(e.inputs[0].links): t.links.remove(l)
        if which == 'col':
            i = p.inputs['Base Color']
            if i.links: L(i.links[0].from_socket, e.inputs[0])
            else: e.inputs[0].default_value = i.default_value
        else:
            c = t.nodes.get('BakeC') or t.nodes.new('ShaderNodeCombineXYZ'); c.name = 'BakeC'; c.inputs[0].default_value = 1
            for j, nm in ((1, 'Roughness'), (2, 'Metallic')):
                i = p.inputs[nm]
                if i.links: L(i.links[0].from_socket, c.inputs[j])
                else: c.inputs[j].default_value = i.default_value
                # clear-coated paint: the coat gives the shine, so its roughness is what the game needs
                if nm == 'Roughness' and m.name == 'Paint':
                    mx = t.nodes.get('BakeR') or t.nodes.new('ShaderNodeMath'); mx.name = 'BakeR'; mx.operation = 'MULTIPLY_ADD'; L(i.links[0].from_socket, mx.inputs[0]); mx.inputs[1].default_value = 1.74; mx.inputs[2].default_value = -.69; L(mx.outputs[0], c.inputs[j])
            L(c.outputs[0], e.inputs[0])
        L(e.outputs[0], out.inputs[0])
for k in ('nor', 'ao', 'col', 'orm'):
    emit(None if k in ('nor', 'ao') else k); tn.image = img[k]; s.cycles.samples = dict(nor=4, ao=16, col=6, orm=2)[k]; s.world = s.world or bpy.data.worlds.new('w')
    if k == 'ao': s.world.light_settings.distance = .6
    for o in low:
        h = HI.get('skin' if o['tag'] == 'floor' else o['tag']) or HI['under']; ex, mx = REACH.get(o['tag'], (.03, .1)); s.render.bake.cage_extrusion = ex; s.render.bake.max_ray_distance = mx; vis = low + [x for v in HI.values() for x in v]
        for x in low: x.hide_render = x is not o
        for v in HI.values():
            for x in v: x.hide_render = k != 'ao' and x not in h
        sel(h + [o], o); bpy.ops.object.bake(type=dict(nor='NORMAL', ao='AO', col='EMIT', orm='EMIT')[k], use_selected_to_active=True, cage_extrusion=ex, max_ray_distance=mx, use_clear=False, margin=0)
    print('baked', k, round(time.time() - t0), 's', flush=True)
emit(None); px = {k: np.array(i.pixels, 'f').reshape(SIZE, SIZE, 4) for k, i in img.items()}
px['ao'][..., :3] = np.median(np.stack([np.roll(px['ao'][..., :3], (a_, b_), (0, 1)) for a_, b_ in ((0, 0), (0, 1), (1, 0), (0, -1), (-1, 0))]), 0)      # takes the grain out
free = px['nor'][..., :3].sum(2) < .05; print('empty', round(float(free.mean()), 2))
for _ in range(10):                                                         # spread the edges outward ourselves: Blender's margin paints over neighbours
    acc = np.zeros((SIZE, SIZE)); val = {k: np.zeros((SIZE, SIZE, 3)) for k in px}
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        g_ = ~np.roll(free, (dy, dx), (0, 1)); acc += g_
        for k in px: val[k] += np.roll(px[k][..., :3], (dy, dx), (0, 1)) * g_[..., None]
    w_ = free & (acc > 0)
    for k in px: px[k][w_, :3] = (val[k][w_] / acc[w_][:, None])
    free = free & ~w_
np.savez_compressed('../w/bake.npz', **{k: (v[..., :3] * 255 + .5).astype('u1') for k, v in px.items()})
o_ = [dict(tag=o['tag'], kind=o['kind'], mir=o['mir'], P=K_inv, T=t, uv=uvs(o)) for o in low for K_inv, t in [tri(o)]]
for r, o in zip(o_, low):      # back to game axes, one normal per corner
    n = np.empty(len(o.data.loops) * 3, 'f'); o.data.corner_normals.foreach_get('vector', n) if hasattr(o.data, 'corner_normals') else o.data.loops.foreach_get('normal', n); n = n.reshape(-1, 3); r['N'] = np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1); p = r['P']; r['P'] = np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1)
np.save('../w/lowuv.npy', np.array([o_, glass], dtype=object), allow_pickle=True); print('done', round(time.time() - t0), 's')
