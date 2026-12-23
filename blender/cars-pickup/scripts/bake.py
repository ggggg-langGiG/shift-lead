"""Unwraps the light mesh, then bakes colour, roughness/metal and normals from the detailed truck onto it, pass by pass."""
import sys, os, time; sys.path.insert(0, '.'); import scene as K; K.reset(); import build as BU, bpy, numpy as np
from kit import rot, fnorm
SZ = int(sys.argv[1]) if len(sys.argv) > 1 else 2048; t0 = time.time(); sc = bpy.context.scene
LOW = list(np.load('low.npy', allow_pickle=True)); WO = np.array([10., 0, 0])                 # the wheel is baked standing apart
objs = []
for i, (t, P, T, N, half, w, ps, md, lo) in enumerate(LOW):
    if t == 'GLASS': continue
    P = np.asarray(P, float) + (WO if t == 'WHEEL' else 0); o = K.add(f'L{i}', P, T, K.pmat('LowMat', (.5, .5, .5)), np.asarray(N, float)); objs.append((i, o, w))
# ---- unwrap all together, then give each part its share of the picture
bpy.ops.object.select_all(action='DESELECT')
for _, o, _w in objs: o.select_set(True); o.data.uv_layers.new(name='UVMap')
bpy.context.view_layer.objects.active = objs[0][1]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.10, island_margin=.002, scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
for _, o, w in objs:
    u = o.data.uv_layers[0].data; a = np.empty(len(u) * 2, 'f'); u.foreach_get('uv', a); a = a.reshape(-1, 2); a = a.mean(0) + (a - a.mean(0)) * w; u.foreach_set('uv', a.ravel().astype('f'))
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.0022, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
uvs = {}
for i, o, _w in objs: u = o.data.uv_layers[0].data; a = np.empty(len(u) * 2, 'f'); u.foreach_get('uv', a); uvs[i] = a.reshape(-1, 2)
np.save('low_uv.npy', np.array(uvs, dtype=object), allow_pickle=True); print('uv', round(time.time() - t0, 1), flush=True)
# ---- the detailed truck
M, H = BU.load(wheels=False); W = {}
for m, P, T, N in np.load('wheel.npy', allow_pickle=True): W.setdefault(m, []).append((np.asarray(P, float) + WO, np.asarray(T, int), np.asarray(N, float)))
def wm(P): r = np.hypot(P[:, 1], P[:, 2]); return np.where(r > .23, .26 + .30 * np.exp(-((r - .335) / .05)**2), .20 + .22 * np.clip((r - .10) / .11, 0, 1))
for m, v in W.items(): H[('WHEEL', m)] = BU.group(M, 'W_' + m, m, v, wm)
let = [o for o in bpy.data.objects if o.name.startswith('Lettering')]
for (g, m), o in H.items(): o['m'] = m; o['g'] = g
SEE = ('Glass', 'LampGlass', 'LampRed', 'LensGlass')
def sel(gs=None, ms=None, no=()): return [o for (g, m), o in H.items() if (gs is None or g in gs) and (ms is None or m in ms) and m not in SEE and m not in no]
skinno = ('Decal', 'PlateF', 'PlateR', 'BedLiner', 'Seat', 'CabinDark', 'Steel', 'FrameBlack', 'HookRed', 'LampAmberLens', 'MirrorGlass', 'TreadPlate')
body = ('Cab', 'Bed', 'DoorL', 'DoorRL', 'Tailgate')
PASS = {'skin': (sel(body, None, tuple(x for x in skinno if x != 'BedLiner')), .018, .10), 'grille': (sel(('Cab',), ('Chrome', 'SatinDark', 'GlossBlack', 'Black')), .040, .16), 'chrome': (sel(('Cab',), ('Chrome',)), .012, .04), 'plate': (sel(('Cab',), ('PlateF', 'Cladding')) + let, .006, .02), 'skinR': (sel(('Bed',), ('SteelBumper', 'Cladding', 'PlateR', 'Black', 'LampClear')) + let, .030, .13),
 'liner': (sel(('Bed', 'Tailgate'), ('BedLiner', 'Steel')), .040, .09), 'tool': (sel(('ToolBox',)), .012, .05), 'mirror': (sel(('DoorL',), ('Paint', 'Cladding', 'MirrorGlass')), .012, .05), 'handle': (sel(('DoorL', 'DoorRL'), ('Cladding',)), .022, .06), 'step': (sel(('Cab',), ('SatinDark', 'Cladding')), .012, .05), 'dam': (sel(('Cab',), ('Cladding',)), .030, .10), 'flap': (sel(('Cab', 'Bed'), ('Black',)), .010, .03), 'marker': (sel(('Cab',), ('LampAmberLens',)), .022, .06), 'steelbit': (sel(('Bed',), ('Steel', 'Chrome')), .015, .06),
 'tyre': (sel(('WHEEL',), ('Tyre',)), .012, .05), 'rim': (sel(('WHEEL',), None, ('Tyre',)), .022, .16)}
FLAT = {'hook': ((.40, .018, .012), .45, 0), 'dark': ((.012, .012, .013), .8, 0), 'ink': ((.03, .032, .036), .45, 0), 'ink2': ((.045, .043, .041), .7, 0), 'wdark': ((.02, .018, .016), .85, 0)}
# ---- show a material's plain values as light, so they can be baked as they are
def expose(m, what):
    t = m.node_tree; p = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if p is None: return
    N, L = t.nodes, t.links; e = N.get('BakeE') or N.new('ShaderNodeEmission'); e.name = 'BakeE'; o = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); I = p.inputs
    lit = I['Emission Strength'].default_value > 0
    def val(k): s = I[k]; return s.links[0].from_socket if s.is_linked else s.default_value
    def mth(op, a, b, c=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    for l in list(e.inputs[0].links): L.remove(l)
    if what == 'col':
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; c = val('Base Color')
        if hasattr(c, 'links'): L.new(c, mx.inputs[6])
        else: mx.inputs[6].default_value = c
        ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = .10; k = mth('MULTIPLY_ADD', ao.outputs['AO'], 0. if lit else .60, 1. if lit else .40); L.new(k, mx.inputs[7]); L.new(mx.outputs[2], e.inputs[0])
    else:
        cb = N.new('ShaderNodeCombineColor'); cb.inputs[0].default_value = 1; r = val('Roughness'); r = float(r) if not hasattr(r, 'links') else r; cw = val('Coat Weight'); cw = float(cw) if not hasattr(cw, 'links') else cw
        L.new(mth('ADD', mth('MULTIPLY', r, mth('SUBTRACT', 1., cw)), mth('MULTIPLY', cw, .20)), cb.inputs[1]); mt = val('Metallic')
        if hasattr(mt, 'links'): L.new(mt, cb.inputs[2])
        else: cb.inputs[2].default_value = mt
        L.new(cb.outputs[0], e.inputs[0])
    L.new(e.outputs[0], o.inputs[0])
def restore():
    for m in bpy.data.materials:
        if m.name in ('LowMat',) or not m.node_tree: continue
        t = m.node_tree; p = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None); o = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if p and o: t.links.new(p.outputs[0], o.inputs[0])
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = False; b = sc.render.bake; b.use_selected_to_active = True; b.margin = 0; b.use_clear = True; b.normal_space = 'TANGENT'
lm = bpy.data.materials['LowMat']; tn = lm.node_tree.nodes.new('ShaderNodeTexImage'); lm.node_tree.nodes.active = tn
byp = {}
for i, o, _w in objs: byp.setdefault(LOW[i][6], []).append(o)
low = {}
for ps, os_ in byp.items():                      # one object per pass
    bpy.ops.object.select_all(action='DESELECT')
    for o in os_: o.select_set(True)
    bpy.context.view_layer.objects.active = os_[0]
    if len(os_) > 1: bpy.ops.object.join()
    low[ps] = os_[0]
highs = list(H.values()) + let
for o in let: o['m'] = 'Ink'
def raster(o):
    m = np.zeros((SZ, SZ), bool); u = o.data.uv_layers[0].data; a = np.empty(len(u) * 2, 'f'); u.foreach_get('uv', a)
    for t in a.reshape(-1, 3, 2) * SZ - .5:
        lo, hi = np.maximum(np.floor(t.min(0)), 0).astype(int), np.minimum(np.ceil(t.max(0)), SZ - 1).astype(int); X_, Y_ = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); A, B_, C = t
        d = (B_[0] - A[0]) * (C[1] - A[1]) - (B_[1] - A[1]) * (C[0] - A[0])
        if abs(d) < 1e-9: continue
        v = ((X_ - A[0]) * (C[1] - A[1]) - (Y_ - A[1]) * (C[0] - A[0])) / d; w = ((B_[0] - A[0]) * (Y_ - A[1]) - (B_[1] - A[1]) * (X_ - A[0])) / d; m[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] |= (v >= -1e-4) & (w >= -1e-4) & (v + w <= 1.0001)
    return m
MASK = {ps: raster(o) for ps, o in low.items()}; print('used', round(sum(m.mean() for m in MASK.values()), 3), flush=True)
def run(kind, fill, spp, img_float):
    res = np.zeros((SZ, SZ, 4), 'f'); res[..., :3] = fill; got = np.zeros((SZ, SZ), bool); sc.cycles.samples = spp
    for ps, o in low.items():
        img = bpy.data.images.new('b', SZ, SZ, alpha=True, float_buffer=True); img.generated_color = (0, 0, 0, 0); img.colorspace_settings.name = 'Non-Color'; tn.image = img
        for x in highs: x.hide_render = True
        for q in low.values(): q.hide_render = q is not o
        bpy.ops.object.select_all(action='DESELECT')
        if ps in PASS:
            hs, ext, far = PASS[ps]; b.use_selected_to_active = True; b.cage_extrusion = ext; b.max_ray_distance = far
            for x in hs: x.hide_render = False; x.select_set(True)
        else: b.use_selected_to_active = False
        o.select_set(True); bpy.context.view_layer.objects.active = o
        if ps in FLAT and kind != 'NORMAL':        # plain parts: fill by hand through a mask
            pass
        elif ps in PASS: bpy.ops.object.bake(type='NORMAL' if kind == 'NORMAL' else 'EMIT', margin=0)
        a = np.empty(SZ * SZ * 4, 'f'); img.pixels.foreach_get(a); a = a.reshape(SZ, SZ, 4); k = MASK[ps].copy()
        if kind == 'NORMAL' and ps in FLAT: a[..., :3] = (.5, .5, 1)
        elif kind == 'NORMAL': k &= np.abs(a[..., :3]).sum(-1) > .3
        elif ps in PASS: k &= a[..., :3].sum(-1) > (.5 if kind == 'orm' else 1e-6)
        if ps in FLAT and kind != 'NORMAL': c, r, mt = FLAT[ps]; a[..., :3] = c if kind == 'col' else (1, r, mt)
        res[k] = a[k]; got |= k; miss = 1 - k.sum() / max(MASK[ps].sum(), 1); (miss > .02) and print('  missed', kind, ps, round(miss, 2)); bpy.data.images.remove(img)
    print(kind, round(time.time() - t0, 1), 'filled', round(got.mean(), 3), flush=True)
    return res[..., :3], got
def grow(a, k, n=14):
    a = a.copy(); k = k.copy()
    for _ in range(n):
        s = np.zeros_like(a); c = np.zeros(k.shape, 'f')
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): kk = np.roll(k, (dy, dx), (0, 1)); s += np.roll(a, (dy, dx), (0, 1)) * kk[..., None]; c += kk
        w = ~k & (c > 0); a[w] = s[w] / c[w][:, None]; k |= w
    return a
def half(a): return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
def save(a, name, srgb=False):
    if srgb: a = np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, None)**(1 / 2.4) - .055)
    np.save(name + '.npy', (np.clip(a, 0, 1)[::-1] * 255 + .5).astype('uint8'))
def tint(n, c): next(q for q in bpy.data.materials[n].node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (*c, 1)
tint('LampReverse', (.30, .025, .025)); tint('LampWhite', (.95, .97, 1.)); tint('LampRedLit', (.80, .02, .02))          # as they look through the red cover
for m in bpy.data.materials:
    if m.name != 'LowMat' and m.node_tree: expose(m, 'col')
a, k = run('col', (.02, .02, .02), 8, 1); save(half(grow(a, k)), 'tex_col', True)
for m in bpy.data.materials:
    if m.name != 'LowMat' and m.node_tree: expose(m, 'orm')
a, k = run('orm', (1, .8, 0), 4, 1); save(half(grow(a, k)), 'tex_orm')
restore(); a, k = run('NORMAL', (.5, .5, 1), 4, 1); a = half(grow(a, k)) * 2 - 1; a /= np.maximum(np.linalg.norm(a, axis=2, keepdims=True), 1e-6); save(a / 2 + .5, 'tex_nrm')
import resource; print('peak MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
