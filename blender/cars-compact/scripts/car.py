"""puts the compact together in Blender from the npy files. detail(at) and game(level, at) return the parts they made"""
import sys, os; sys.path.insert(0, '.')
import bpy, numpy as np, scene as K, compact_shape as S, look as L
from kit import rot, fnorm
WHEELS = (('FL', S.ZF, 1), ('FR', S.ZF, -1), ('RL', S.ZR, 1), ('RR', S.ZR, -1)); SCUFF = 'FL'
def image(size, kind, srgb):
    n = f'compact_{kind}_{size}'; i = bpy.data.images.get(n)
    if not i: i = bpy.data.images.load(os.path.abspath(f'tex/{size}_{kind}.' + ('png' if kind == 'normal' else 'jpg'))); i.name = n; i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    return i
def textured(name, size, coat=0, normal=False, spec=.5, colour=True):
    m = bpy.data.materials.get(name)
    if m: return m
    m = K.pmat(name, (.5, .5, .5), .5, coat=coat, spec=spec); t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); N = t.nodes.new; k = t.links.new
    a = N('ShaderNodeTexImage'); a.image = image(size, 'color', True); k(a.outputs[0], p.inputs['Base Color']); b = N('ShaderNodeTexImage'); b.image = image(size, 'mr', False); s = N('ShaderNodeSeparateColor'); k(b.outputs[0], s.inputs[0]); k(s.outputs[1], p.inputs['Roughness']); k(s.outputs[2], p.inputs['Metallic'])
    if normal: c = N('ShaderNodeTexImage'); c.image = image(size, 'normal', False); d = N('ShaderNodeNormalMap'); k(c.outputs[0], d.inputs[1]); k(d.outputs[0], p.inputs['Normal'])
    p.inputs['Coat Roughness'].default_value = .09; return m
GL = dict(Glass=(0, (.88, .92, .90)), LampGlass=((.9, .92, .95, .12), (.95, .96, .97)), LampRed=((.40, .008, .010, .62), (.66, .035, .035)), LampAmber=((.75, .22, .02, .62), (.95, .45, .08)))
def flat(m):
    if m in GL: return bpy.data.materials.get(m) or K.glass(m, GL[m][1])
    c = L.FLAT[m]; e = dict(LampRedLit=(1, .02, .02, .15), Reflector=(1, 1, 1, .10), LampAmberIn=(1, .3, .03, .08), LampClear=(1, 1, 1, .08)).get(m); return K.pmat(m, c[:3], c[3], c[4], coat=.6 if m in ('GlossBlack', 'LampRed3') else 0, emit=e)
def add(name, P, T, N, mat, uv, parent=None):
    o = K.add(name, P, T, mat, N, parent); u = o.data.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', L.finish(uv).reshape(-1).astype('f')); return o
def uvs(m, P, T, N, scuffed=None):
    """atlas place of each triangle corner"""
    p = P[T]; fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12); vn = N[T].mean(1); vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
    if m in ('Paint', 'DustyPlastic'): return L.body_uv(p, vn)
    if m in ('PlateF', 'PlateR', 'Sticker', 'Permit'):
        b = dict(PlateF=L.PLATE, PlateR=L.PLATE, Sticker=L.STK, Permit=L.PRM)[m]; s = 1 if m in ('PlateF', 'Permit') else -1; c = P.mean(0); w = np.ptp(P[:, 0]); h = np.ptp(P[:, 1]); face = vn[:, 2] * s > .5; a = np.clip((p[..., 0] - c[0]) * s / w + .5, .004, .996); v = np.clip(.5 - (p[..., 1] - c[1]) / h, .01, .99)
        a = np.where(face[:, None], a, .5); v = np.where(face[:, None], v, .985 if m[0] == 'P' else .1); return np.stack([b[0] + a * b[2], b[1] + v * b[3]], -1)
    if m in ('Hubcap', 'HubMid'): return L.wheel_uv(p, scuffed)
    if m == 'Tyre':
        r = np.hypot(p[..., 1], p[..., 2]); uv = L.wheel_uv(p, scuffed); tr = (np.abs(vn[:, 0]) < .6) & (r.min(1) > .24); a = np.arctan2(p[..., 1], p[..., 2]); a = np.where(np.ptp(a, axis=1)[:, None] > 3, a % (2 * np.pi), a); q = a[tr] / (2 * np.pi) * 9; q = q - np.floor(q.min(1, keepdims=True) + 1e-6); b = L.TREAD
        uv[tr] = np.stack([b[0] + np.clip(q, 0, 1) * b[2], b[1] + np.clip(p[tr][..., 0] / .17 + .5, .02, .98) * b[3]], -1); return uv
    return np.tile(np.array(L.sw(m), float) , (len(T), 3, 1)) + 0
def load(fn): return [(g, m, np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)) for g, m, P, T, N in np.load(fn, allow_pickle=True)]
def join(items):
    P, T, N, U, n = [], [], [], [], 0
    for p, t, nn, u in items: P.append(p); T.append(t + n); N.append(nn); U.append(u); n += len(p)
    return np.concatenate(P), np.concatenate(T), np.concatenate(N), np.concatenate(U)
SPIN = dict(FL=-.35, FR=.5, RL=.9, RR=-.2)
def detail(at=(0, 0, 0), size=2048):
    out = []; at = np.array(at, float); root = bpy.data.objects.new('compact_source', None); bpy.context.scene.collection.objects.link(root); root.location = K.B(at); d = {}
    TX = dict(Paint=lambda: textured('PaintedRed', size, coat=.55, spec=.35), DustyPlastic=lambda: textured('BlackPlasticDusty', size, spec=.35), Hubcap=lambda: textured('HubcapPlastic', size), HubMid=lambda: textured('HubcapPlastic', size), Tyre=lambda: textured('TyreRubber', size, normal=True, spec=.25))
    for k in ('PlateF', 'PlateR', 'Sticker', 'Permit'): TX[k] = lambda: textured('PlatesStickers', size)
    for g, m, P, T, N in load('parts0.npy'): d.setdefault((g, m if m not in ('PlateF', 'PlateR') else 'PlateF'), []).append((P, T, N, uvs(m, P, T, N)))
    for (g, m), it in d.items(): out.append(add(f'{g}_{m}', *join(it)[:3], TX[m]() if m in TX else flat(m), join(it)[3], root))
    W = np.load('wheel0.npy', allow_pickle=True)
    for n, zc, sx in WHEELS:
        w = {}; e = bpy.data.objects.new(f'wheel_{n}', None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = K.B([S.XW * sx, S.YW, zc]); e.rotation_mode = 'ZXY'; e.rotation_euler = (SPIN[n], 0, 0 if sx > 0 else np.pi)
        for m, P, T, N in W:
            P, T, N = np.asarray(P, float), np.asarray(T, int), np.asarray(N, float); U = uvs(m, P, T, N, n == SCUFF and m != 'Tyre')
            w.setdefault(m if m != 'HubMid' else 'Hubcap', []).append((P, T, N, U))
        for m, it in w.items(): a = join(it); out.append(add(f'wheel_{n}_{m}', *a[:3], TX[m]() if m in TX else flat(m), a[3], e))
    return root, out
