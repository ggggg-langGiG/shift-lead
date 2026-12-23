"""game versions. python game.py -> compact.glb (compact_hi/_mid/_lo, each with four wheels turning on their own axles)"""
import sys, os; sys.path.insert(0, '.')
import bpy, numpy as np, scene as K, compact_shape as S, look as L, car
from kit import lathe, split, fnorm
LV = ('hi', 'mid', 'lo'); GLASS = ['Glass', 'LampGlass', 'LampRed', 'LampAmber']
def jpg(size, kind):
    from importlib import util
    p = os.path.abspath(f'tex/compact_{kind}.' + ('png' if kind == 'normal' else 'jpg')); return p
def mats():
    a = bpy.data.materials.get('CompactBody')
    if a: return a, bpy.data.materials['CompactGlass']
    out = []
    for name in ('CompactBody', 'CompactGlass'):
        m = K.pmat(name, (.5, .5, .5), .5); t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); N = t.nodes.new; k = t.links.new
        def tex(kind, srgb, near=False): n = N('ShaderNodeTexImage'); i = bpy.data.images.load(jpg(1024, kind) if kind != 'glass' else os.path.abspath('tex/compact_glass.png')); i.name = 'compact_' + kind; i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; n.image = i; n.interpolation = 'Closest' if near else 'Linear'; return n
        if name == 'CompactBody':
            k(tex('color', True).outputs[0], p.inputs['Base Color']); s = N('ShaderNodeSeparateColor'); k(tex('mr', False).outputs[0], s.inputs[0]); k(s.outputs[1], p.inputs['Roughness']); k(s.outputs[2], p.inputs['Metallic']); d = N('ShaderNodeNormalMap'); k(tex('normal', False).outputs[0], d.inputs[1]); k(d.outputs[0], p.inputs['Normal'])
        else: g = tex('glass', True, True); k(g.outputs[0], p.inputs['Base Color']); k(g.outputs[1], p.inputs['Alpha']); p.inputs['Roughness'].default_value = .06
        m.use_backface_culling = True; out.append(m)
    return out
def wheel(lv, scuffed):
    n = (22, 12, 8)[lv]; dm = lambda r: .060 + L.dome(np.float64(r))
    ty = [[(-.079, .252), (-.060, .2685), (.060, .2685), (.080, .250), (.071, .167)], [(-.066, .268), (.066, .268), (.080, .250), (.071, .167)], [(-.05, .268), (.134, .268)]][lv]; hb = [[(.071, .167), (dm(.158) + .001, .158), (dm(.10), .10), (dm(0), .0001)], [(.071, .167), (dm(0), .0001)], [(.134, .268), (.134, .0001)]][lv]; it = []
    for m, pr in (('Tyre', ty), ('Hubcap', hb)):
        P, T = lathe(pr, 999 if 0 else n); T = T[:, ::-1] if fnorm(P, T)[:, 0].mean() < 0 or m == 'Tyre' else T
        a = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T[np.linalg.norm(a, axis=1) > 1e-7]
        c = P[T].mean(1); rr = np.maximum(np.hypot(c[:, 1], c[:, 2]), 1e-6)[:, None]; c = np.concatenate([c[:, :1], c[:, 1:] * (1 - .195 / rr)], 1) if m == 'Tyre' else c * 0 + [1, 0, 0]; a = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); flip = (a * c).sum(1) < 0; T = np.where(flip[:, None], T[:, ::-1], T)
        P, T, N = split(P, T, 50 if lv < 2 else 30); it.append((P, T, N, car.uvs(m, P, T, N, scuffed)))
    x = ty[0][0]; r = ty[0][1] - .001; P, T = lathe([(x, r), (x, .0001)], n); T = T[:n]; T = np.array([(i, (i + 1) % n, n) for i in range(n)]); T = T if fnorm(P, T)[0, 0] < 0 else T[:, ::-1]; P = P[:n + 1]; it.append((P, T, np.tile([-1., 0, 0], (n + 1, 1)), car.uvs('Black', P, T, np.tile([-1., 0, 0], (n + 1, 1)))))          # closed at the back
    return car.join(it)
def show(lv, at=(0, 0, 0)):
    M = mats(); nm = f'compact_{LV[lv]}'; root = bpy.data.objects.new(nm, None); bpy.context.scene.collection.objects.link(root); root.location = K.B(at); A, G = [], []
    for g, m, P, T, N in car.load(f'parts{lv + 1}.npy'):
        if m in GLASS and lv == 0: G.append((P, T, N, np.tile([(GLASS.index(m) * 4 + 2) / 16 * L.SZ, .5 * L.SZ], (len(T), 3, 1))))
        elif m == 'PaintFar': p = P[T]; A.append((P, T, N, L.body_uv(p, car.fnorm(P, T)[T].mean(1) * 0 + N[T].mean(1), True)))
        else: A.append((P, T, N, car.uvs(m, P, T, N)))
    o = [car.add(f'{nm}_body', *car.join(A)[:3], M[0], car.join(A)[3], root)]
    if G: o.append(car.add(f'{nm}_glass', *car.join(G)[:3], M[1], car.join(G)[3], root))
    for n, zc, sx in car.WHEELS:
        P, T, N, U = wheel(lv, n == car.SCUFF)
        if sx < 0: P, N = P * [-1, 1, -1], N * [-1, 1, -1]
        w = car.add(f'{nm}_wheel_{n}', P, T, N, M[0], U, root); w.location = K.B([S.XW * sx, S.YW, zc]); o.append(w)
    print(nm, sum(len(x.data.polygons) for x in o), [(x.name, len(x.data.polygons)) for x in o[:3]]); return root, o
if __name__ == '__main__':
    K.reset(); [show(i) for i in range(3)]; os.makedirs('../out', exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath('../out/compact.glb'), export_format='GLB', export_yup=True, export_apply=False, export_image_format='AUTO', export_animations=False, export_cameras=False, export_lights=False, export_extras=False); print(os.path.getsize('../out/compact.glb'))
