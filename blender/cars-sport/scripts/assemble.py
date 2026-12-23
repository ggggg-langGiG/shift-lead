"""parts*.npy -> sport-source.blend (detailed) and sport.glb (game). Run after sport.py q=0,1,2,3.   assemble.py source | game"""
import sys, os; sys.path.insert(0, '.')
import bpy, numpy as np, scene as K, mats, sport_shape as S
from kit import rot, fnorm
XF, XB, RT = .757, .780, S.RW
def load(q):
    """{node: {material: [(P,T,N,uv)]}} in car metres; left/right doors split, wheels round their own middle"""
    D = {}
    def put(n, m, P, T, N, uv=None): D.setdefault(n, {}).setdefault(m, []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float), uv))
    for g, m, P, T, N, *uv in np.load(f'parts{q}.npy', allow_pickle=True):
        P, T, N = np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)
        if g in ('DoorL', 'DoorRL'):
            c = P[T].mean(1)[:, 0] > 0
            for s, n in ((c, g), (~c, 'DoorR' if g == 'DoorL' else 'DoorRR')):
                if s.any(): u = np.unique(T[s]); k = np.zeros(len(P), int); k[u] = np.arange(len(u)); put(n, m, P[u], k[T[s]], N[u])
        elif m == 'LampWhite': put('HeadLights', m, P, T, N)
        elif m == 'LampRedLit': put('TailLights', m, P, T, N)
        else: put('Body' if g == 'body' else g, m, P, T, N, uv[0] if uv else None)
    W = np.load(f'wheel{q}.npy', allow_pickle=True); C = np.load(f'caliper{q}.npy', allow_pickle=True); fl = lambda P, T, N, s: (P * [s, 1, 1], T if s > 0 else T[:, ::-1], N * [s, 1, 1])
    for n, s in (('L', 1), ('R', -1)):
        for m, P, T, N, uv in W: put('Wheel' + n, m, *fl(np.asarray(P, float), np.asarray(T, int), np.asarray(N, float), s), None if uv is None else np.asarray(uv, float))
        if q < 2:
            P, T = np.asarray(C[0], float), np.asarray(C[1], int); N = fnorm(P, T)
            for e, a in (('F', 1.5), ('R', -1.5)): R = rot('x', a); put('Caliper' + e + n, 'Caliper', *fl(P @ R.T, T, N @ R.T, s))
    return D
PIV = {'DoorL': (.83, 0, .60), 'DoorR': (-.83, 0, .60)}
HUB = {a + b: (((XF if a == 'F' else XB) * (1 if b == 'L' else -1)), RT, S.ZF if a == 'F' else S.ZR) for a in 'FR' for b in 'LR'}
def join(l):
    n = 0; A, B, C, U = [], [], [], []
    for P, T, N, uv in l: A.append(P); B.append(T + n); C.append(N); U.append(np.zeros((len(P), 2)) if uv is None else uv); n += len(P)
    return np.concatenate(A), np.concatenate(B), np.concatenate(C), np.concatenate(U)
def meshobj(name, items, mats_, pivot=(0, 0, 0), parent=None, ppiv=(0, 0, 0), uv=False, link=None):
    """items: [(material, P, T, N, uv)] -> one object, one slot per material"""
    if link is not None: m = link
    else:
        P, T, N, U, mi, n = [], [], [], [], [], 0
        slots = []
        for mt, p, t, nn, u in items:
            if mt not in slots: slots.append(mt)
            P.append(p); T.append(t + n); N.append(nn); U.append(u); mi += [slots.index(mt)] * len(t); n += len(p)
        P, T, N, U = [np.concatenate(x) for x in (P, T, N, U)]; m = bpy.data.meshes.new(name); m.from_pydata(K.B(P - np.array(pivot)).tolist(), [], T.tolist())
        for s in slots: m.materials.append(mats_[s])
        m.polygons.foreach_set('material_index', mi); m.shade_smooth()
        if uv: l = m.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', U[T.ravel()].astype('f').ravel())
        m.normals_split_custom_set_from_vertices(K.B(N).tolist())
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); o.location = K.B(np.array(pivot, float) - np.array(ppiv, float)); o.parent = parent; return o
def empty(name, at=(0, 0, 0), parent=None, ppiv=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); o.empty_display_size = .2; bpy.context.scene.collection.objects.link(o); o.location = K.B(np.array(at, float) - np.array(ppiv, float)); o.parent = parent; return o
def plates(q, m, root, suf=''):
    for p in np.load(f'parts{q}.npy', allow_pickle=True):
        if p[1] not in ('PlateF', 'PlateR'): continue
        P = np.asarray(p[2], float); c = P.mean(0); f = p[1] == 'PlateF'; ti = 0 if f else np.arctan2(P[P[:, 1] > c[1] + .05][:, 2].mean() - P[P[:, 1] < c[1] - .05][:, 2].mean(), .15)
        nn = np.array([0, 0, 1.]) if f else np.array([0, np.sin(ti), -np.cos(ti)]); up = np.array([0, 1., 0]) if f else np.array([0, np.cos(ti), np.sin(ti)])
        for t, sz, d in ((('WKND 7', .070, -.008),) if q < 3 else ()) + ((('WATER WORKS', .018, .056),) if q < 2 else ()):
            cu = bpy.data.curves.new('Plate', 'FONT'); cu.body = t; cu.size = sz; cu.align_x = cu.align_y = 'CENTER'; cu.resolution_u = 4 if q == 0 else 1; o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            V = np.array([v.co[:] for v in e.vertices]); e.calc_loop_triangles(); T = np.array([t_.vertices[:] for t_ in e.loop_triangles]); bpy.data.objects.remove(o); rt = np.array([1., 0, 0]) if f else np.array([-1., 0, 0])
            V = c + nn * .0022 + V[:, :1] * rt + (V[:, 1:2] + d) * up; g = np.cross(V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]]) @ nn; T = T if g > 0 else T[:, ::-1]; yield V, T, np.tile(nn, (len(V), 1))
def build(q, M, conv, suf='', merge=(), src=False):
    D = load(q); root = empty('sport' + ('_' + suf if suf else '')); sfx = '' if suf in ('', 'hi') else '_' + suf
    for V, T, N in plates(q, M, root): D['Body'].setdefault('Ink', []).append((V, T, N, None))
    for a, b in merge:
        for m, l in D.pop(a, {}).items(): D.setdefault(b, {}).setdefault(m, []).extend(l)
    def items(n, d=None): return [(*conv(m, *join(l)),) for m, l in sorted((d or D[n]).items())]
    out = {}
    for n in ('Body', 'DoorL', 'DoorR', 'DoorRL', 'DoorRR', 'SteeringWheel', 'HeadLights', 'TailLights'):
        if n not in D: continue
        pv = PIV.get(n, (0, 0, 0))
        if src:      # one object per surface, under the part's empty: easy to pick in an editor
            e = empty(n, pv, root)
            for it in items(n): meshobj(f'{n}_{it[0]}', [it], M, pv, e, pv)
        else: out[n] = meshobj(n + sfx, items(n), M, pv, root, uv=True)
    lk = {}
    for k, hb in HUB.items():
        side = k[1]
        w = meshobj('Wheel' + k + sfx, items('Wheel' + side) if side not in lk else None, M, (0, 0, 0), root, uv=not src, link=lk.get(side)); w.location = K.B(hb); lk[side] = w.data
        if 'Caliper' + k in D: meshobj('Caliper' + k + sfx, items('Caliper' + k), M, (0, 0, 0), root, uv=not src).location = K.B(hb)
    return root
def tris(): return {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'}
# ---------- game materials: one colour table
TS = 512
def rows(): return list(mats.T) 
def cell(m): i = rows().index(m); return ((i % 16 + .5) / 16, (.56 + (i // 16) * .0625 + .03125) / 2)
LAMPUV = {'LampWhite': (15.5 / 16, .48), 'LampRedLit': (14.5 / 16, .48)}
def image(name, a, srgb, path=None):
    h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h, alpha=False); i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; i.pixels.foreach_set(np.dstack([a, np.ones((h, w))]).astype('f').ravel()); i.pack(); return i
def textures():
    enc = lambda c: np.where(np.array(c) < .0031308, np.array(c) * 12.92, 1.055 * np.array(c)**(1 / 2.4) - .055); W, Hh = 1024, 512
    col = np.zeros((Hh, W, 3)); orm = np.zeros((Hh, W, 3)); orm[..., 0] = 1; orm[..., 1] = .8; em = np.zeros((Hh, W, 3)); ht = np.zeros((Hh, W)); col[:] = enc(mats.T['Tyre'][0]); orm[..., 1] = .8
    for m, (c, r, mt) in mats.T.items(): u, v = cell(m); x, y = int(u * W), int(v * 2 * Hh); col[y-16:y+16, x-32:x+32] = enc(c); orm[y-16:y+16, x-32:x+32] = (1, r, mt)
    for m, (c, e, s) in mats.LAMP.items(): u, v = LAMPUV[m]; x, y = int(u * W), int(v * 2 * Hh); col[y-18:y+18, x-32:x+32] = enc(c); em[y-18:y+18, x-32:x+32] = enc(np.array(e) * s); orm[y-18:y+18, x-32:x+32] = (1, .3, 0)
    # tyre: tread rows (u once round, 80 blocks), then the side wall
    X = np.arange(W); y0, y1 = int(.02 * Hh), int(.15 * Hh)
    for y in range(0, int(.16 * Hh)):
        a = abs((y - y0) / (y1 - y0) - .5) * .235; k = (X * 80 * 4 / W).astype(int); h = np.ones(W)
        if .045 < a < .0565 or .004 < a < .0145: h[:] = 0
        elif a >= .0565: h = 1 - np.isin(k % 4, (0, 1)) * 1.
        elif a >= .0145: h = 1 - np.isin((k + 2) % 4, (0,)) * .7
        ht[y] = h * .006
    s0, s1 = int(.17 * Hh), int(.33 * Hh)
    for y in range(int(.16 * Hh), int(.35 * Hh)):
        t = np.clip((y - s0) / (s1 - s0), 0, 1); h = np.zeros(W)          # 0 = tread shoulder, 1 = rim
        if t < .20: h = np.where(np.isin((X * 80 // W) % 2, (0,)), .0025, 0) * 1.
        if .22 < t < .27 or .60 < t < .635: h[:] = .0014
        if .78 < t < .84: h[:] = .002
        ht[y] = h
    k = np.array([.25, .5, .25]); ht = k[0] * np.roll(ht, 1, 1) + k[1] * ht + k[2] * np.roll(ht, -1, 1); gx = (np.roll(ht, -1, 1) - np.roll(ht, 1, 1)) / (2 * 2.36 / W); gy = np.zeros_like(ht); gy[1:-1] = (ht[2:] - ht[:-2]) / (2 * .0035)
    n = np.dstack([-gx, -gy, np.ones_like(ht)]); n /= np.linalg.norm(n, axis=2, keepdims=True); shade = np.ones_like(ht); shade[:int(.16 * Hh)] = .45 + .55 * ht[:int(.16 * Hh)] / .006; col[:int(.35 * Hh)] *= shade[:int(.35 * Hh), :, None]
    A = np.load('atlas.npz'); full = lambda lo, up: np.concatenate([lo, up]); x, y = 4, 186; col[y:y+104, x:x+104] = A['wc']; orm[y:y+104, x:x+104] = A['wo']; col, orm, em = full(col, A['col']), full(orm, A['orm']), full(em, A['em']); n = full(n, np.zeros((512, W, 3)) + (0, 0, 1))
    return image('TrimColour', col, True), image('TrimRoughMetal', orm, False), image('TrimNormal', n * .5 + .5, False), image('LampGlow', em, True)
def gamemats():
    C, O, N_, E = textures(); M = {}
    def base(name): m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; t = m.node_tree; return m, t, next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    def tex(t, im): x = t.nodes.new('ShaderNodeTexImage'); x.image = im; return x
    m, t, p = base('CarPaint'); p.inputs['Base Color'].default_value = (*mats.PAINT, 1); p.inputs['Roughness'].default_value = .34; p.inputs['Metallic'].default_value = .18; p.inputs['Coat Weight'].default_value = 1; p.inputs['Coat Roughness'].default_value = .03; M['Paint'] = m
    m, t, p = base('CarTrim'); a, b, c = tex(t, C), tex(t, O), tex(t, N_); s = t.nodes.new('ShaderNodeSeparateColor'); nm = t.nodes.new('ShaderNodeNormalMap'); L = t.links.new
    L(a.outputs[0], p.inputs['Base Color']); L(b.outputs[0], s.inputs[0]); L(s.outputs[1], p.inputs['Roughness']); L(s.outputs[2], p.inputs['Metallic']); L(c.outputs[0], nm.inputs['Color']); L(nm.outputs[0], p.inputs['Normal']); e = tex(t, E); L(e.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = 1; M['Trim'] = m
    m, t, p = base('CarGlass'); g = bpy.data.images.new('GlassTint', 64, 16, alpha=True); a = np.zeros((16, 64, 4), 'f')
    for i, c in enumerate(mats.GLASS.values()): a[:, i*12:i*12+12] = (*[x * 12.92 if x < .0031308 else 1.055 * x**(1 / 2.4) - .055 for x in c[:3]], c[3])
    g.alpha_mode = 'STRAIGHT'; g.pixels.foreach_set(a.ravel()); g.pack(); x = tex(t, g); x.interpolation = 'Closest'; t.links.new(x.outputs[0], p.inputs['Base Color']); t.links.new(x.outputs[1], p.inputs['Alpha']); p.inputs['Roughness'].default_value = .05
    m.use_backface_culling = False; m.surface_render_method = 'BLENDED'; M['CarGlass'] = m; return M

def conv(m, P, T, N, U):
    m = mats.ALIAS.get(m, m); n = len(P)
    if m == 'Paint': return 'Paint', P, T, N, U
    if m == 'TyreTex': return 'Trim', P, T, N, U * [1, .5]
    if m == 'Skin': return 'Trim', P, T, N, U
    if m in mats.GLASS: return 'CarGlass', P, T, N, np.tile([(list(mats.GLASS).index(m) * 12 + 6) / 64, .5], (n, 1))
    if m in mats.LAMP: return 'Trim', P, T, N, np.tile(LAMPUV[m], (n, 1))
    return 'Trim', P, T, N, np.tile(cell(m), (n, 1))
def group(P, T, N, U):
    """join equal points"""
    k = np.round(np.column_stack([P * 2e4, N * 120, U * 4096])).astype(np.int64); _, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); T = inv.reshape(-1)[T]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; return P[i], T, N[i], U[i]
if __name__ == '__main__':
    K.reset(); os.makedirs('../out', exist_ok=True)
    if sys.argv[1] == 'source':
        build(0, mats.source(), lambda m, *a: (mats.ALIAS.get(m, m), *a), src=True); s = bpy.context.scene; s.unit_settings.system = 'METRIC'
        bpy.ops.object.select_all(action='DESELECT')
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and not o.data.uv_layers:
                bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
        bpy.context.preferences.filepaths.save_version = 0
        t = tris(); print('source', sum(t.values())); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('../out/sport-source.blend'), compress=True)
    else:
        M = gamemats(); big = conv; cv = lambda m, *a: (lambda r: (r[0], *group(*r[1:])))(big(m, *a))
        mg = tuple((x, 'Body') for x in ('DoorL', 'DoorR', 'HeadLights', 'TailLights')); last = 0
        for q, n in ((1, 'hi'), (2, 'mid'), (3, 'lo')): build(q, M, cv, n, merge=mg); tot = sum(tris().values()); print(n, tot - last); last = tot
        print(tris())
        bpy.ops.export_scene.gltf(filepath=os.path.abspath('../out/sport.glb'), export_format='GLB', export_yup=True, export_apply=False, export_image_format='AUTO', export_animations=False); print(os.path.getsize('../out/sport.glb'))
