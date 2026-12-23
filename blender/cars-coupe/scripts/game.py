"""the light game version: bodies in three weights + wheels, one 1024 picture set, shared glass -> coupe.glb"""
import sys; sys.path.insert(0, '.'); import bpy, numpy as np, scene as K, coupe_shape as S, json, os
from surf import *; from lines import *; from atlas import *; from kit import *
f = S.body; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; mode = sys.argv[1] if len(sys.argv) > 1 else 'glb'
# ---- pictures
def img(name, a, srgb):
    p = os.path.abspath(f'tex/{name}.png'); i = bpy.data.images.new(name, A, A, alpha=False); a = np.dstack([np.clip(a, 0, 1), np.ones((A, A))]).astype('f'); i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    i.pixels.foreach_set(a.ravel()); i.filepath_raw = p; i.file_format = 'PNG'; i.save(); j = bpy.data.images.load(p); j.name = name; j.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; j.pack(); return j
col, nor, orm, ao = [np.load(f'tex/{n}.npy')[..., :4].copy() for n in ('col', 'nor', 'orm', 'ao')]
bg = orm[..., 0] < .5; C = col[..., :3]; C[bg] = 0; O = orm[..., :3]; O[bg] = (1, .5, 0); Nn = nor[..., :3]; Nn[bg] = (.5, .5, 1); sh = np.clip(ao[..., 0], 0, 1); sh[bg] = 1
C = C * (.25 + .75 * sh)[..., None]
SWV = dict(Paint=((.45, .046, .003), .26, 0), Black=((.006, .006, .006), .9, 0), CabinDark=((.022, .022, .024), .85, 0), Seat=((.034, .034, .035), .7, 0), Disc=((.22, .22, .23), .45, .4), RimDark=((.012, .012, .013), .5, .2), SatinBlack=((.016, .016, .017), .6, 0), GlossBlack=((.007, .007, .008), .2, 0), Chrome=((.36, .37, .38), .2, .5), GlassOpaque=((.012, .014, .015), .08, 0), Caliper=((.45, .046, .003), .35, 0), MirrorGlass=((.45, .50, .56), .1, .3), SatinDark=((.06, .062, .066), .4, .3), Tyre=((.020, .020, .021), .88, 0))
for m, (c, r, me) in SWV.items(): x, y = swc(m); s = (slice(y - 11, y + 11), slice(x - 10, x + 10)); C[s] = c; O[s] = (1, r, me); Nn[s] = (.5, .5, 1)
# plates: lettering drawn with Blender's own font
def plate():
    q = (slice(904, 1000), slice(10, 206)); import numpy as np
    a = np.load('tex/plate.npy'); C[q] = a; O[q] = (1, .4, 0); Nn[q] = (.5, .5, 1)
plate()
# tread strip: 4 blocks round, two rows of grooves
x0, y0, tw, thh = TREAD; yy, xx = np.mgrid[0:thh, 0:tw]; H = np.ones((thh, tw)); v = yy / thh; g = lambda c, w: np.clip((np.abs(v - c) - w) * thh / 1.5, 0, 1)
for c in (.22, .43, .57, .78): H *= g(c, .014)
sip = np.clip((np.abs((xx + (np.abs(v - .5) * 22)) % 16 - 8) - 1.2) / 1.5, 0, 1); H = np.minimum(H, np.where(np.abs(v - .5) > .23, sip, np.where(np.abs(v - .5) > .08, .55 + .45 * sip, 1))); Hx = np.roll(H, -1, 1) - np.roll(H, 1, 1); Hy = np.gradient(H, axis=0) * 2; nn = np.dstack([-Hx * .8, -Hy * .8, np.ones_like(H)]); nn /= np.linalg.norm(nn, axis=2, keepdims=True)
q = (slice(y0, y0 + thh), slice(x0, x0 + tw)); C[q] = np.array([.024, .024, .025]) * (.25 + .75 * H)[..., None]; O[q] = (1, .9, 0); Nn[q] = nn * .5 + .5
enc = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9)**(1 / 2.4) - .055)
I = [img('coupe_colour', enc(C), True), img('coupe_normal', Nn, False), img('coupe_rough_metal', O, False)]
M = bpy.data.materials.new('CoupeBody'); M.use_nodes = True; t = M.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); TX = [t.nodes.new('ShaderNodeTexImage') for _ in I]
for n, i in zip(TX, I): n.image = i
sp = t.nodes.new('ShaderNodeSeparateColor'); nm = t.nodes.new('ShaderNodeNormalMap'); LK = t.links.new; LK(TX[0].outputs[0], b.inputs['Base Color']); LK(TX[1].outputs[0], nm.inputs['Color']); LK(nm.outputs[0], b.inputs['Normal']); LK(TX[2].outputs[0], sp.inputs[0]); LK(sp.outputs[1], b.inputs['Roughness']); LK(sp.outputs[2], b.inputs['Metallic']); M.use_backface_culling = True
GM = bpy.data.materials.new('CarGlass'); GM.use_nodes = True; b = next(n for n in GM.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.012, .015, .016, 1); b.inputs['Roughness'].default_value = .06; b.inputs['Alpha'].default_value = .62; GM.surface_render_method = 'BLENDED'; GM.use_backface_culling = True
# ---- light meshes
def lighten(P, T, n):
    """edge collapse to n triangles, then back onto the formula"""
    P, T = compact(P, T); me = bpy.data.meshes.new('t'); me.from_pydata(P.tolist(), [], T.tolist()); o = bpy.data.objects.new('t', me); sc.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, n / len(T)); d.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); V = np.array([v.co for v in e.vertices]); F = np.array([x.vertices for x in e.loop_triangles]); bpy.data.objects.remove(o)
    ax = V[:, 0] < .004; V[ax, 0] = 0; V = project(f, V, 3, ax); a = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return V, F[np.linalg.norm(a, axis=1) > 1e-8]
P, T = mesh(f, *S.BOX, .034); mesh_ = (P, T); lock = np.zeros(len(P), bool)
for g in (HOLE, DLO, lambda P: WS(P) - .002, lambda P: RW(P) - .002): P, T, lock = cut(f, P, T, g, lock=lock)
c = P[T].mean(1); inside = {k: g(c) < 0 for k, g in (('hole', lambda P: -HOLE(P)), ('dlo', DLO), ('ws', lambda P: WS(P) - .002), ('rw', lambda P: RW(P) - .002))}
skin_ = T[~(inside['hole'] | inside['dlo'] | inside['ws'] | inside['rw'])]
GL = {}
for k, g in (('dlo', DLO), ('ws', WS), ('rw', RW)): p_, t_, _ = cut(f, *mesh_, lambda P, g=g: g(P) - .009, 'neg'); GL[k] = (p_, t_)
class Bin:
    def __init__(s): s.P, s.T, s.N, s.U, s.n = [], [], [], [], 0
    def add(s, P, T, N, U): s.P.append(P); s.T.append(np.asarray(T) + s.n); s.N.append(N); s.U.append(U); s.n += len(P)
    def make(s, name, mat, parent=None, at=(0, 0, 0)):
        P, T, N, U = [np.concatenate(a) for a in (s.P, s.T, s.N, s.U)]; o = K.add(name, P - np.array(at), T, mat, unit(N)); u = o.data.uv_layers.new(name='UVMap'); li = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', li); u.data.foreach_set('uv', (U[li] / A).astype('f').ravel()); o.location = K.B(at); o.parent = parent; return o
def both(b, P, T, N, U):
    b.add(P, T, N, U); s = np.array([-1, 1, 1]); b.add(P * s, T[:, ::-1], N * s, U)
def sw(b, m, P, T, N=None, ang=35, mir=False):
    if N is None: P, T, N = split(P, T, ang)
    U = np.tile(np.array(swc(m), float), (len(P), 1)); (both if mir else b.add)(*((b,) if mir else ()), P, T, N, U)
def box(c, s, R=None, top=1.0, faces='xXyYzZ'):
    s = np.array(s) / 2; V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float); V[V[:, 1] > 0, 0] *= top; V = V * s
    F = dict(x=(0, 1, 3, 2), X=(4, 6, 7, 5), y=(0, 4, 5, 1), Y=(2, 3, 7, 6), z=(0, 2, 6, 4), Z=(1, 5, 7, 3)); T = np.array([t for k in faces for a, b_, c_, d in [F[k]] for t in ((a, b_, c_), (a, c_, d))]); V = V @ R.T if R is not None else V; return V + c, T
def bodyskin(b, n):
    V, F = lighten(P, skin_, n); N = normals(f, V); fn = unit(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])); mn = unit(.5 * fn + .5 * unit(N[F].mean(1))); sc_ = np.stack([np.abs(mn[:, 0]), np.abs(mn[:, 1]) * 1.02, mn[:, 2] * 1.10, -mn[:, 2] * 1.10], 1)
    W_ = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4], [2, 2, 1], [1, 2, 2], [2, 1, 2]]) / np.array([3, 6, 6, 6, 5, 5, 5])[:, None]; Qs = np.einsum('kj,fjc->fkc', W_, V[F])
    for i, nm_ in enumerate(NAMES):      # a chart counts only where its picture really was baked under the whole face
        px = np.clip(np.stack(CH[nm_](Qs.reshape(-1, 3)), 1).round().astype(int), 0, A - 1); sc_[:, i] += 2 * (~bg[px[:, 1], px[:, 0]]).reshape(-1, 7).mean(1) - 9 * (sc_[:, i] < .33)
    ch = sc_.argmax(1)
    down = (fn[:, 1] < -.6); r = 0
    for i, nm_ in enumerate(NAMES):
        k = (ch == i) & ~down
        if k.any(): q, j = np.unique(F[k], return_inverse=True); both(b, V[q], j.reshape(-1, 3), N[q], np.stack(CH[nm_](V[q]), 1))
    if down.any(): q, j = np.unique(F[down], return_inverse=True); sw(b, 'Black', V[q], j.reshape(-1, 3), N[q], mir=True)
    k = V[F][..., 1].min(1) > .86; return V, F[k], N       # glasshouse, for the roof lining
def windows(b, n, m=None):
    for k in ('dlo', 'ws', 'rw'):
        V, F = lighten(*GL[k], n); N = normals(f, V); V = V - N * .004
        if m: sw(b, m, V, F, N, mir=True)
        else: both(b, V, F, N, np.zeros((len(V), 2)))
def wells(b, seg):
    for zc, ra in ((S.ZF, S.RA + .006), (S.ZR, S.RA + .014)):
        a = np.linspace(-.42, np.pi + .42, seg); V = np.concatenate([np.stack([np.full(seg, x), np.maximum(S.YW + ra * np.sin(a), .152), zc + ra * np.cos(a)], 1) for x in (.50, .74)] + [np.stack([S.side(zc + ra * np.cos(a), np.maximum(S.YW + ra * np.sin(a), .16)) - .003, np.maximum(S.YW + ra * np.sin(a), .152), zc + ra * np.cos(a)], 1)] + [[[.50, S.YW, zc]]]); TT = quads(3, seg); n = fnorm(V, TT); TT = TT if ((np.array([0, S.YW, zc]) - V) * n * [0, 1, 1]).sum() > 0 else TT[:, ::-1]
        fan = np.array([(3 * seg, i + 1, i) for i in range(seg - 1)]); g = np.cross(V[fan[0, 1]] - V[fan[0, 0]], V[fan[0, 2]] - V[fan[0, 0]]); fan = fan if g[0] > 0 else fan[:, ::-1]; sw(b, 'Black', V, np.concatenate([TT, fan]), mir=True)
def plates(b):
    for y, h, back in ((.425, .15, 0), (.53, .15, 1)):
        q = np.array([[.0, y + .06, -2.4 if back else 2.4], [0, y - .06, -2.4 if back else 2.4]])
        for _ in range(60): q[:, 2] += np.clip(f(q) * .8, -.05, .1) * (1 if back else -1)
        o = .020 if back else .024; z = (q[:, 2] - o) if back else np.full(2, q[:, 2].max() + o); d = unit(q[0] - q[1]) if back else np.array([0, 1., 0]); m = np.array([0, y, z.mean()]); s = -1 if back else 1; r = np.array([s * 1., 0, 0])
        V = np.array([m - r * .147 - d * .075, m + r * .147 - d * .075, m + r * .147 + d * .075, m - r * .147 + d * .075]); n = np.cross(r, d); x0, y0 = 10, 904; b.add(V, np.array([(0, 1, 2), (0, 2, 3)]), np.tile(n, (4, 1)), np.array([[x0, y0], [x0 + 196, y0], [x0 + 196, y0 + 96], [x0, y0 + 96]], float))
        R = np.stack([[1, 0, 0], d, np.cross([1, 0, 0], d)], 1); sw(b, 'SatinBlack', *box(m - n * .0125, (.294, .150, .024), R, faces='xXyY'))
def pipe(b, seg):
    for dx in (0, .098):
        p, t_ = lathe([(-.10, .039), (.030, .039), (.033, .033), (-.03, .031), (-.03, .0001)], seg); p = np.stack([p[:, 2] * 1.1, p[:, 1], -p[:, 0]], 1) + [.385 + dx, .252, -2.105]; k = np.arange(len(t_)); r = np.isin(t_, np.arange(3 * seg)).all(1); sw(b, 'Chrome', *compact(p, t_[r])[:2], mir=True); sw(b, 'Black', *compact(p, t_[~r])[:2], mir=True)
def mirrors(b, su, sv):
    c = np.array([.872, .945, .475]); u = np.linspace(0, 2 * np.pi, su, endpoint=False); V = [c + [0, 0, .066]]
    for a in np.linspace(np.pi / 2 / sv, np.pi / 2, sv): x = np.sign(np.cos(u)) * np.abs(np.cos(u))**.65; y = np.sign(np.sin(u)) * np.abs(np.sin(u))**.7; r = np.sin(a); V += list(c + np.stack([.082 * r * x, r * (.046 + .006 * x) * y + .014 * x * r, .066 * np.cos(a) - .026 * x * r - .0], 1))
    n = len(V); V += list(c + np.stack([.080 * x, (.045 + .006 * x) * y + .014 * x, -.022 - .026 * x], 1)); V = np.array(V); tr = [(0, 1 + i, 1 + (i + 1) % su) for i in range(su)] + [tuple(q + 1) for q in quads(sv + 1, su, False, True)]; V2, T2 = orient(V, np.array(tr)); sw(b, 'Paint', V2, T2, fnorm(V2, T2), mir=True)
    r = V[-su:]; cc = r.mean(0); W = np.concatenate([[cc], r]); T3 = np.array([(0, 1 + i, 1 + (i + 1) % su) for i in range(su)]); g = np.cross(W[T3[0, 1]] - W[0], W[T3[0, 2]] - W[0]); sw(b, 'MirrorGlass', W, T3 if g[2] < 0 else T3[:, ::-1], mir=True); sw(b, 'GlossBlack', *box([.765, .912, .474], (.15, .018, .040)), mir=True)
def cabin(b, roof, full):
    c0 = lambda c, s, fc: sw(b, 'CabinDark', *(lambda V, T_: (V, T_[:, ::-1]))(*box(c, s, faces=fc)))
    c0([0, .56, -.35], (1.38, .60, 2.10), 'xXyzZ')
    if full:
        V, F, N = roof; q, j = np.unique(F, return_inverse=True); sw(b, 'CabinDark', V[q] - N[q] * .022, j.reshape(-1, 3)[:, ::-1], -N[q], mir=True)
    for sx in (-.345, .345):
        sw(b, 'Seat', *box([sx, .42, -.04], (.45, .15, .46), rot('x', -.12))); sw(b, 'Seat', *box([sx, .69, -.315], (.42, .56, .12), rot('x', -.30), .84))
        if full: sw(b, 'Seat', *box([sx, 1.035, -.435], (.23, .15, .08), rot('x', -.18), .8))
    sw(b, 'Seat', *box([0, .73, -1.10], (1.05, .50, .12), rot('x', -.30), .95)); sw(b, 'CabinDark', *box([0, .80, .60], (1.30, .13, .44), rot('x', .08), faces='xXYz'))
    if full:
        a = np.linspace(0, 2 * np.pi, 14, endpoint=False); R = rot('x', -.38); c = np.array([.345, .785, .30]); V, T_ = tube(np.stack([.160 * np.cos(a), .160 * np.sin(a), 0 * a], 1) @ R.T + c, .013, up=R @ [0, 0, 1.], n=3, closed=True); sw(b, 'Black', V, T_, fnorm(V, T_)); sw(b, 'Black', *box(c + [0, 0, .012], (.30, .05, .025), R)); sw(b, 'Black', *box([0, 1.155, .06], (.20, .052, .024)))
def wipers(b):
    for x0, x1, y1 in ((.545, .02, .930), (-.02, -.50, .926)):
        x = np.linspace(x0, x1, 4); q = np.stack([np.abs(x), np.linspace(.908, y1, 4), np.full(4, 1.2)], 1)
        for _ in range(60): q[:, 2] -= np.clip(f(q) * .8, -.02, .1)
        n = normals(f, q); q[:, 0] = x; n[:, 0] *= np.sign(x); sw(b, 'Black', *tube(q + n * .011, .006, .010, up=n, n=4, caps=False))
def calipers(b):
    for i, zc in enumerate((S.ZF, S.ZR)):
        s = 1 if zc > 0 else -1; x = S.XW[i] + (.03, .03)[i]; sw(b, 'Caliper', *box([x, S.YW - .0, zc - s * .132], (.055, .13, .05)), mir=True)
def pic(P): return np.stack([WC[0] - P[:, 2] * WK, WC[1] + P[:, 1] * WK], 1)
def wheel(b, sx, rear, lod):
    h = (.1025, .131)[rear]; R, rr = .3005, .2125; dish = (0, .030)[rear]; L_ = h - .006; sg = np.array([sx, 1, 1]); fl = lambda T_: T_ if sx > 0 else T_[:, ::-1]; seg = {2: 28, 1: 16, 0: 9}[lod]
    def ring(prof, uv=None, m=None):
        V, T_ = lathe(prof, seg); T_ = T_[:, ::-1] if m == 'in' else T_; return V, T_
    def add(V, T_, N, U): b.add(V * sg, fl(T_), N * sg, U)
    # outside: side wall (from the picture)
    prof = [(h - .016, R - .002), (h - .004, R - .020), (h, .245), (L_ + .002, rr)] if lod == 2 else [(h - .012, R), (h, .25)] + ([] if lod == 0 else [(L_, rr)])
    V, T_ = lathe(prof, seg); N = fnorm(V, T_); T_ = T_ if N[:, 0].mean() > 0 else T_[:, ::-1]; N = fnorm(V, T_); add(V, T_, N, pic(V))
    # tread
    e = h - prof[0][0]; a = np.linspace(0, 2 * np.pi, seg + 1); V, N, U, TT = [], [], [], []; x0, y0, tw, th_ = TREAD
    for i in range(seg):
        for k, (aa, u) in enumerate(((a[i], 0), (a[i + 1], 1))):
            for x, v in ((-h + e, 0), (h - e, 1)): V.append([x, prof[0][1] * np.sin(aa), prof[0][1] * np.cos(aa)]); N.append([(-.35, .35)[v], np.sin(aa), np.cos(aa)]); U.append([x0 + 1 + (tw - 2) * u, y0 + 2 + (th_ - 4) * v])
        q = 4 * i; TT += [(q, q + 1, q + 3), (q, q + 3, q + 2)]
    V, N, U, TT = map(np.array, (V, N, U, TT)); g = np.cross(V[TT[0, 1]] - V[TT[0, 0]], V[TT[0, 2]] - V[TT[0, 0]]); TT = TT if g @ N[0] > 0 else TT[:, ::-1]; add(V, TT, unit(N), U.astype(float))
    if lod == 2:
        V, T_ = lathe([(-h + e, prof[0][1]), (-h, .25), (-h + .02, .18)], seg // 2); N = fnorm(V, T_); T_ = T_ if N[:, 0].mean() < 0 else T_[:, ::-1]; add(V, T_, fnorm(V, T_), np.tile(np.array(swc('Tyre'), float), (len(V), 1)))
        V, T_ = lathe([(L_ + .002, rr), (L_ - .012, rr - .010)], seg); N = fnorm(V, T_); T_ = T_ if N[:, 0].mean() > 0 else T_[:, ::-1]; add(V, T_, fnorm(V, T_), pic(V))
        V, T_ = lathe([(L_ - .012, rr - .010), (L_ - .075 - dish, rr - .022)], seg); N = fnorm(V, T_); inn = (N * V * [0, 1, 1]).sum() < 0; T_ = T_ if inn else T_[:, ::-1]; add(V, T_, fnorm(V, T_), np.tile(np.array(swc('RimDark'), float), (len(V), 1)))
        for r0, r1, x, m in ((.148, .0001, L_ - .058 - dish, 'Disc'), (rr - .02, .10, L_ - .074 - dish, 'Black')): V, T_ = lathe([(x, r0), (x, r1)], 16); T_ = T_ if fnorm(V, T_)[:, 0].mean() > 0 else T_[:, ::-1]; add(V, T_, np.tile([1., 0, 0], (len(V), 1)), np.tile(np.array(swc(m), float), (len(V), 1)))
        rs = np.array([.045, .10, .16, .2015]); t = (rs - .030) / (.2 - .030); fc = L_ - .016 - dish * (1 - np.minimum(t, 1))**1.3 - .012 * (1 - np.minimum(t, 1))**1.5 - .006 * np.sin(np.pi * np.minimum(t, 1)); w = .0275 - .0060 * np.sin(np.pi * np.minimum(t * 1.15, 1)) + .0135 * t**3
        for s in range(5):
            an = 2 * np.pi * s / 5 + np.pi / 2 - (.80 + S.ZF * .7); c, sn = np.cos(an), np.sin(an); F_ = lambda W, x: np.stack([x, rs * sn + W * c, rs * c - W * sn], 1); V = np.concatenate([F_(-w, fc), F_(w, fc)]); T_ = quads(2, 4); T_ = T_ if fnorm(V, T_)[:, 0].mean() > 0 else T_[:, ::-1]; add(V, T_, fnorm(V, T_), pic(V))
            for e_ in (-1, 1): V = np.concatenate([F_(e_ * w, fc), F_(e_ * w * 1.1, fc - .034)]); T_ = quads(2, 4); o = np.array([0, c, -sn]) * e_; T_ = T_ if (fnorm(V, T_) @ o).mean() > 0 else T_[:, ::-1]; add(V, T_, fnorm(V, T_), np.tile(np.array(swc('RimDark'), float), (len(V), 1)))
        V, T_ = lathe([(fc[0] - .034, .060), (fc[0] - .001, .057), (fc[0] + .0015, .03), (fc[0] + .008, .024), (fc[0] + .008, .0001)], 15); T_ = T_ if fnorm(V, T_)[:, 0].mean() > 0 else T_[:, ::-1]; add(V, T_, fnorm(V, T_), pic(V))
    else:
        r = prof[-1][1]; a = np.linspace(0, 2 * np.pi, seg, endpoint=False); V = np.concatenate([[[prof[-1][0] - (.045 if lod else .02) - dish, 0, 0]], np.stack([np.full(seg, prof[-1][0]), r * np.sin(a), r * np.cos(a)], 1)]); T_ = np.array([(0, i + 1, (i + 1) % seg + 1) for i in range(seg)]); g = np.cross(V[T_[0, 1]] - V[0], V[T_[0, 2]] - V[0]); T_ = T_ if g[0] > 0 else T_[:, ::-1]; add(V, T_, np.tile([1., 0, 0], (len(V), 1)), pic(V))
NSK, rep, roots = {'hi': (1900, 46), 'mid': (430, 20), 'lo': (105, 7)}, {}, []
for ln, nm_ in ((2, 'hi'), (1, 'mid'), (0, 'lo')):
    b, g = Bin(), Bin(); n, ng = NSK[nm_]; roof = bodyskin(b, n); windows(b if ln == 0 else g, ng, 'GlassOpaque' if ln == 0 else None)
    if ln: plates(b); wells(b, 9 if ln == 2 else 5); cabin(b, roof, ln == 2)
    if ln == 2: pipe(b, 12); mirrors(b, 12, 3); wipers(b); calipers(b)
    if ln == 1: mirrors(b, 6, 1)
    if ln == 0: wells(b, 6); plates(b)
    o = b.make('coupe_' + nm_, M); roots.append(o); objs = [o]
    if ln: objs.append(g.make(f'coupe_{nm_}_glass', GM, o))
    for i, zc in enumerate((S.ZF, S.ZR)):
        for sx in (1, -1): w = Bin(); wheel(w, sx, i, ln); q = w.make(f"coupe_{nm_}_wheel_{'FR'[i]}{'L' if sx > 0 else 'R'}", M, o); q.location = K.B([S.XW[i] * sx, S.YW, zc]); objs.append(q)
    rep[nm_] = dict(triangles=int(sum(len(x.data.polygons) for x in objs)), body=len(o.data.polygons), objects=[x.name for x in objs])
print(json.dumps({k: (v['triangles'], v['body']) for k, v in rep.items()})); json.dump(rep, open('rep.json', 'w'))
if mode == 'glb':
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=os.path.abspath('../out/coupe.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88, export_yup=True, export_apply=False, export_animations=False); print('glb', os.path.getsize('../out/coupe.glb'))
