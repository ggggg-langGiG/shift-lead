"""Paints the small parts of the detailed car (lamps, mesh, wheel, plate, far-away skin) into one picture set: tex_*.png"""
import sys; sys.path.insert(0, '.')
import bpy, numpy as np, scene as K
from mats import *
K.reset(); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.use_denoising = False
w = bpy.data.worlds.new('W'); s.world = w; w.light_settings.distance = .10
GM = {}
def em(n):
    if n not in GM:
        m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = t.nodes.new('ShaderNodeEmission'); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0], o.inputs[0]); GM[n] = (m, e)
    return GM[n][0]
def hi(name, items):
    out = []
    by = {}
    for m, P, T, N in items: by.setdefault(m, []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
    for m, l in by.items():
        n = 0; a, b, c = [], [], []
        for P, T, N in l: a.append(P); b.append(T + n); c.append(N); n += len(P)
        out.append(K.add(name + m, np.concatenate(a), np.concatenate(b), em(m), np.concatenate(c)))
    return out
body = []
for g, m, P, T, N in np.load('parts.npy', allow_pickle=True):
    if m == 'LampGlass' or (m == 'LampRed' and len(P) > 0 and np.abs(P[:, 0]).min() > .3 and P[:, 1].max() > .6) or m.startswith('Plate'): continue
    ax = np.abs(P[:, 0])
    if ax.min() > .77 and P[:, 1].min() > .90 and P[:, 2].min() > .5 and P[:, 2].max() < .8: continue        # mirrors
    if m == 'Paint' and P[:, 2].max() < -1.4 and P[:, 1].min() > 1.2: continue                                 # spoiler
    k = (P[T][:, :, 0].max(1) > -.02); body.append((m, P, T[k], N))
HB = hi('b', body); HW = hi('w', [(m, P, T, N) for m, P, T, N in np.load('wheel.npy', allow_pickle=True)])
c = bpy.data.curves.new('T', 'FONT'); c.body = 'HB 7316'; c.size = .078; c.align_x = c.align_y = 'CENTER'; o = bpy.data.objects.new('T', c); c2 = bpy.data.curves.new('T2', 'FONT'); c2.body = 'WATER WORKS'; c2.size = .018; c2.align_x = c2.align_y = 'CENTER'; o2 = bpy.data.objects.new('T2', c2)
HP = [K.add('pl', np.array([[-.2, -.1, 0], [.2, -.1, 0], [.2, .1, 0], [-.2, .1, 0.]]), np.array([[0, 1, 2], [0, 2, 3]]), em('PlateF'))]
bpy.context.view_layer.update()
for q, dy in ((o, -.008), (o2, .056)): s.collection.objects.link(q); q.location = K.B([0, dy, .002]); q.rotation_euler = (1.5708, 0, 0); q.data.materials.append(em('Ink')); HP.append(q)
for q in list(HP[1:]):
    bpy.ops.object.select_all(action='DESELECT'); q.select_set(True); bpy.context.view_layer.objects.active = q; bpy.ops.object.convert(target='MESH')
low = {}
for lv, g, m, P, T, N, uv in np.load('game.npy', allow_pickle=True):
    k = 'patch' if m in ('LF', 'LR', 'GR', 'IN', 'FOG') else 'shell' if lv == 'mid' and m in ('side', 'top', 'glasshouse', 'front', 'rear') else 'wheel' if m == 'WHEEL' and lv == 'mid' else 'plate' if m == 'PLATE' and lv == 'hi' and P[:, 2].mean() > 0 else None
    if k is None: continue
    if k == 'plate': P = P - P.mean(0) + [0, 0, .001]
    if k in ('patch', 'shell'): T = T[P[T][:, :, 0].min(1) > -1e-6]
    low.setdefault(k, []).append((P, T, N, chart(m, uv)))
bm = bpy.data.materials.new('Bake'); bm.use_nodes = True; tx = bm.node_tree.nodes.new('ShaderNodeTexImage'); bm.node_tree.nodes.active = tx; LO = {}
for k, l in low.items():
    n = 0; a, b, c, d = [], [], [], []
    for P, T, N, U in l: a.append(P); b.append(T + n); c.append(N); d.append(U); n += len(P)
    T = np.concatenate(b); ob = K.add('low_' + k, np.concatenate(a), T, bm, np.concatenate(c)); U = np.concatenate(d); ul = ob.data.uv_layers.new(name='UV'); vi = np.empty(len(ob.data.loops), int); ob.data.loops.foreach_get('vertex_index', vi); ul.data.foreach_set('uv', U[vi].astype('f').ravel()); LO[k] = ob
SETS = dict(shell=(HB, .030, .14), patch=(HB, .010, .085), wheel=(HW, .020, .14), plate=(HP, .01, .03))
def bake(kind, passes):
    img = bpy.data.images.new(kind, A, A, float_buffer=True, alpha=True); img.colorspace_settings.name = 'Non-Color'; img.pixels.foreach_set(np.zeros(A * A * 4, 'f')); tx.image = img
    for k, (H, ex, md) in SETS.items():
        if kind == 'NORMAL' and k == 'shell': continue
        for q in s.objects: q.hide_render = q not in H and q is not LO[k]
        bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in H]; LO[k].select_set(True); bpy.context.view_layer.objects.active = LO[k]; s.cycles.samples = passes
        bpy.ops.object.bake(type=kind if kind in ('AO', 'NORMAL') else 'EMIT', use_selected_to_active=True, cage_extrusion=ex, max_ray_distance=md, margin=5, use_clear=False, normal_space='TANGENT')
    a = np.empty(A * A * 4, 'f'); img.pixels.foreach_get(a); return a.reshape(A, A, 4)
def setm(fn):
    for n, (m, e) in GM.items(): e.inputs[0].default_value = (*fn(MAT[n]), 1)
setm(lambda v: v[0]); col = bake('COL', 8); setm(lambda v: (0, v[1], v[2])); mr = bake('MR', 8); ao = bake('AO', 32); nr = bake('NORMAL', 8); print('baked')
hit = col[..., 3:] > .01; c = col[..., :3] * (.30 + .70 * np.clip(ao[..., :1], 0, 1)); c[~hit[..., 0]] = .02; m = mr[..., :3].copy(); m[~hit[..., 0]] = (0, .6, 0); m[..., 0] = 1; n = nr[..., :3].copy(); nz = nr[..., 3] < .5; n[nz] = (.5, .5, 1)
for i, k in enumerate(SW): b = (slice(984, 1016), slice(6 + i * 32, 38 + i * 32)); c[b] = MAT[k][0]; m[b] = (1, MAT[k][1], MAT[k][2]); n[b] = (.5, .5, 1)
def save(nm, a, size=A):
    if size < A: q = A // size; a = a.reshape(size, q, size, q, 3).mean((1, 3))
    i = bpy.data.images.new(nm, size, size); i.pixels.foreach_set(np.concatenate([np.clip(a, 0, 1), np.ones((size, size, 1))], 2).astype('f').ravel()); i.file_format = 'PNG'; i.filepath_raw = f'tex_{nm}.png'; i.save()
save('color', np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6)**(1 / 2.4) - .055)); save('mr', m, 512); save('normal', n)
