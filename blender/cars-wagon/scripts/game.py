"""The light game models: wagon_hi / _mid / _lo with four wheels each, one baked texture set + shared glass -> ../out/wagon.glb"""
import sys, os; sys.path.insert(0, '.')
import numpy as np, bpy, scene as K, wagon_shape as S, atlas as AT, car
from kit import *
f = S.body; K.reset(); OUT = os.path.abspath('../out'); FR = np.load('frames.npy', allow_pickle=True)[0]
# ---- textures
def image(name, a, srgb, q):
    i = bpy.data.images.new(name, AT.A, AT.A); i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; b = np.ones((AT.A, AT.A, 4), 'f'); b[..., :3] = np.clip(a, 0, 1); i.pixels.foreach_set(b.ravel()); png = q > 99; i.filepath_raw = os.path.abspath(f'tex_{name}.' + ('png' if png else 'jpg')); i.file_format = 'PNG' if png else 'JPEG'; i.save(quality=q); j = bpy.data.images.load(i.filepath_raw); j.name = 'wagon_' + name; j.colorspace_settings.name = i.colorspace_settings.name; return j
col, orm, nor, ao = [np.load(f'b_{k}.npy') for k in ('col', 'orm', 'nor', 'ao')]
srgb = lambda c: np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9)**(1 / 2.4) - .055)
def calm(c):
    """single stray pixels take their neighbours' value"""
    k = np.stack([np.roll(c, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)]); m = np.median(k, 0); b = (c[..., :3].sum(-1) > 3 * m[..., :3].sum(-1) + .02); c = c.copy(); c[b] = m[b]; return c
col = calm(col); k_ = np.mean([np.roll(ao, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)], 0); ao = np.where(k_ > .75, k_, ao)
o = np.where(orm[..., 1:2] < .08, 1, np.clip(ao[..., :1], 0, 1)**.8); I = [image('colour', srgb(col[..., :3] * (.25 + .75 * o)), True, 94), image('orm', orm[..., :3], False, 93), image('normal', nor[..., :3], False, 100)]
m = bpy.data.materials.new('WagonBody'); m.use_nodes = True; t = m.node_tree; N_ = t.nodes.new; L = t.links.new; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); tx = []
for i in I: n = N_('ShaderNodeTexImage'); n.image = i; tx.append(n)
sp = N_('ShaderNodeSeparateColor'); nm = N_('ShaderNodeNormalMap'); L(tx[0].outputs[0], p.inputs['Base Color']); L(tx[1].outputs[0], sp.inputs[0]); L(sp.outputs[1], p.inputs['Roughness']); L(sp.outputs[2], p.inputs['Metallic']); L(tx[2].outputs[0], nm.inputs['Color']); L(nm.outputs[0], p.inputs['Normal'])
GL = K.pmat('CarGlass', (.012, .016, .016), .05, 0, alpha=.55); GL.surface_render_method = 'BLENDED'; GL.use_backface_culling = True; m.use_backface_culling = True
# ---- pieces: (P, T, N, UV)
def decimate(P, T, n):
    me = bpy.data.meshes.new('d'); me.from_pydata(P.tolist(), [], T.tolist()); ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob); md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = min(1, n / len(T)); md.use_collapse_triangulate = True
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); P = np.array([v.co for v in e.vertices]); T = np.array([tuple(t.vertices) for t in e.loop_triangles]); bpy.data.objects.remove(ob); return P, T
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
def outline(pts, u, v, mask=None):
    Q = roundpoly(pts, .04, 3); return lambda P: sdpoly(Q, u(P), v(P)) if mask is None else np.maximum(sdpoly(Q, u(P), v(P)), mask(P))
DLO = outline([(.590, .915), (.590, 1.0, 0), (.115, 1.318, .10), (-.35, 1.336, .5), (-.95, 1.330, .5), (-1.845, 1.266, .06), (-1.955, .955, .055), (0, .912, .3)], Z, Y)
GLS = lambda P: np.maximum(DLO(P), np.maximum(.034 - np.abs(Z(P) + .203), .040 - np.abs(Z(P) + .990 + .31 * (1.33 - Y(P)))))      # the side opening without its two pillars
WS = outline([(-.5, .905, 0), (.600, .890, .05), (.655, .915, .05), (.550, 1.338, .07), (-.5, 1.362, 0)], X, Y, lambda P: -.5 - Z(P)); RW = outline([(-.5, .955, 0), (.545, .955, .05), (.592, .985, .05), (.500, 1.285, .06), (-.5, 1.300, 0)], X, Y, lambda P: Z(P) + 1.75)
HOLE = lambda P: np.where(X(P) > .45, S.RA + .004 - S.rho(Z(P), Y(P)), -1.); neg = lambda g: (lambda P: -g(P))
def skinmesh(h, clips, n, both=True):
    P, T = mesh(f, *S.BOX, h); lk = np.zeros(len(P), bool)
    for g in clips: P, T, lk = cut(f, P, T, g, 'neg', lock=lk); P, T, lk = compact(P, T, lk)
    P, T = decimate(P, T, n); z = P[:, 0] < .006; P[z, 0] = 0; P = project(f, P, 3, z); ok = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) > 1e-8; return P, T[ok]
def charted(P, T):
    N = normals(f, P); ch = AT.chart(P, T); c = P[T].mean(1); under = (normals(f, c)[:, 1] < -.6); out = []
    for k in ('side', 'top', 'front', 'rear'):
        s = (ch == k) & ~under
        if s.any(): a, b, n = compact(P, T[s], N); out.append((a, b, n, AT.uv(k, a)))
    if under.any(): a, b, n = compact(P, T[under], N); out.append((a, b, n, AT.patch('Black', len(a))))
    return out
def both(items):
    out = []
    for P, T, N, U in items: out += [(P, T, N, U), (P * [-1, 1, 1], T[:, ::-1], N * [-1, 1, 1], U)]
    return out
def solid(P, T, mat, N=None, hard=False):
    if hard: P, T, N = split(np.asarray(P, float), np.asarray(T, int), 40)
    return (P, T, fnorm(P, T) if N is None else N, AT.patch(mat, len(P)))
def box(c, s, mat, R=None):
    s = np.array(s) / 2; P = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s; T = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]); P, T = orient(P, T)
    if R is not None: P = P @ R.T
    return solid(P + c, T, mat, hard=True)
def quad(pts, n, uv):
    P = np.array(pts, float); T = np.array([(0, 1, 2), (0, 2, 3)]); n = np.asarray(n, float); T = T if np.cross(P[1] - P[0], P[2] - P[0]) @ n > 0 else T[:, ::-1]; return P, T, np.tile(n, (4, 1)), np.array(uv, float)
def rect(b): return [((b[0] + b[2] * u + (.5 - u) * 2) / AT.A, (b[1] + b[3] * v + (.5 - v) * 2) / AT.A) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
def onside(z, y): p = np.array([[1.2, y, z]]); [p.__setitem__((0, 0), p[0, 0] - f(p)[0] * .8) for _ in range(60)]; return p[0]
def ontop(x, z): p = np.array([[x, 2., z]]); [p.__setitem__((0, 1), p[0, 1] - f(p)[0] * .8) for _ in range(60)]; return p[0]
def onfront(x, y): p = np.array([[abs(x), y, 2.6]]); [p.__setitem__((0, 2), p[0, 2] - f(p)[0] * .8) for _ in range(90)]; return np.array([x, y, p[0, 2]])
def wells(n):
    out = []
    for zc in (S.ZF, S.ZR):
        a = np.linspace(-.38, np.pi + .38, n); r = [np.stack([np.full(n, x), S.YW + .366 * np.sin(a), zc + .366 * np.cos(a)], 1) for x in (.50, .846)]; P = np.concatenate(r + [[[.50, S.YW, zc]]]); T = quads(2, n); T = T if ((np.array([0, S.YW, zc]) - P) * fnorm(P, T) * [0, 1, 1]).sum() > 0 else T[:, ::-1]
        F = np.array([(2 * n, i, i + 1) for i in range(n - 1)]); F = F if fnorm(P, F)[2 * n, 0] > 0 else F[:, ::-1]; out += [solid(P, T, 'Black'), solid(P, F, 'Black')]
    return both(out)
def mirrors(n):
    P, T = [(p, t) for p, t in [(np.concatenate([np.asarray(q[2], float) for q in PM]), None)]][0]
    c = np.array([.892, .962, .690]); s = np.array([.098, .062, .072]); a = np.linspace(0, 2 * np.pi, n, endpoint=False); e = .72; ca, sa = np.sign(np.cos(a)) * np.abs(np.cos(a))**e, np.sign(np.sin(a)) * np.abs(np.sin(a))**e
    R = [np.stack([ca * r, sa * r, np.full(n, w) - .30 * ca * r], 1) * s + c for r, w in ((.97, -.33), (1., .1), (.80, .72))] + [np.array([[0, 0, 1.05]]) * s + c]; V = np.concatenate(R); T = np.concatenate([quads(3, n, False, True), [(3 * n, 2 * n + i, 2 * n + (i + 1) % n) for i in range(n)]]); V, T = orient(V, T); b = R[0]; F = np.array([(0, i, i + 1) for i in range(1, n - 1)]); F = F if fnorm(b, F)[0, 2] < 0 else F[:, ::-1]
    st = tube([(.72, .922, .662), (.86, .925, .682)], .030, .015, n=4); return both([solid(V, T, 'PaintP'), solid(b, F, 'MirrorGlass'), solid(*st, 'SatinBlack', hard=True)])
PM = [q for q, t in zip(np.load('parts.npy', allow_pickle=True), np.load('tags.npy')) if t == 'mirror']
def rails(k, n):
    zz = np.concatenate([[.03, -.05], np.linspace(-.12, -1.65, k), [-1.72, -1.80]]); xx = np.interp(zz, [-1.80, -.8, .03], [.500, .540, .530]); h = np.full(len(zz), .043); h[[0, -1]] = .002; h[[1, -2]] = .028; P = np.array([ontop(x, z) + [0, a, 0] for x, z, a in zip(xx, zz, h)]); out = [solid(*tube(P, .0125, .0095, n=n, caps=False), 'SatinSilver')]
    if k > 3: out += [box(ontop(np.interp(z, [-1.80, -.8, .03], [.500, .540, .530]), z) + [0, .012, 0], (.017, .046, .10), 'SatinBlack') for z in (-.88,)]
    return both(out)
def details():
    out = []
    for i in (0, 1):
        c, R = FR[f'plate{i}']; h = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; out += [quad([c + R[:, 0] * a * .1525 + R[:, 1] * b * .076 + R[:, 2] * .0022 for a, b in h], R[:, 2], rect(AT.PLATE)), box(c - R[:, 2] * .009, (.325, .168, .018), 'Cladding', None if i == 0 else R)]
    P, N = FR['sticker']; k = [0, 4, 60, 64, 120, 124]; P, N = P[k] + N[k] * .0025, N[k]; T = quads(3, 2); T = T if (fnorm(P, T) * N).sum() > 0 else T[:, ::-1]; x, y, w, h = AT.STICK; U = np.array([(x + 1 + (w - 2) * a, y + 1 + (h - 2) * b) for a in (0, .5, 1) for b in (0, 1)]) / AT.A; out.append((P, T, N, U))
    for a, b, ya, yb in ((.60, .02, .925, .950), (-.02, -.58, .932, .948)): q = [onfront(x, y) + [0, .006, .016] for x, y in ((a, ya), ((a + b) / 2, (ya + yb) / 2), (b, yb))]; out.append(solid(*tube(q, .009, .007, n=4), 'SatinDark', hard=True))
    q = ontop(0, -1.78); out += [solid(*tube([q + [0, .0, .01], q + [0, .21, -.105]], .0045, n=3), 'Black'), box(q + [0, .006, 0], (.045, .022, .075), 'SatinBlack'), solid(*tube([(.50, .215, -2.12), (.50, .215, -2.28)], .027, n=8), 'Steel', hard=True)]
    for hz in S.HANDLES: y = S.HY(hz); e = onside(hz - .11, y)[0]; out += both([solid(*tube([(e - .002, y, hz - .092), (e + .019, y, hz - .06), (e + .019, y, hz + .06), (e - .002, y, hz + .092)], .015, .007, up=(1, 0, 0), n=6), 'PaintP')])
    return out
def cabin(full):
    lin = [box([0, .36, -.55], (1.0, .2, 2.7), 'CabinDark')]
    P, T = skinmesh(.07, [neg(lambda P: DLO(P) - .02), neg(lambda P: WS(P) - .02), neg(lambda P: RW(P) - .02), lambda P: HOLE(P) + .035, lambda P: .40 - Y(P)], 400); N = normals(f, P); lin += both([(P - N * .03, T[:, ::-1], -N, AT.patch('CabinDark', len(P)))])
    if full:
        for cx in (.37, -.37): lin += [box([cx, .44, .06], (.48, .17, .5), 'Seat', None), box([cx, .74, -.21], (.46, .60, .13), 'Seat', rot('x', -.24)), box([cx, 1.105, -.31], (.25, .16, .09), 'Seat', rot('x', -.15))]
        lin += [box([0, .74, -1.09], (1.2, .60, .13), 'Seat', rot('x', -.24)), box([0, .44, -.82], (1.2, .17, .5), 'Seat')]; lin += [box([x, 1.105, -1.19], (.25, .16, .09), 'Seat', rot('x', -.15)) for x in (.4, -.4)]
        a = np.linspace(0, 2 * np.pi, 14, endpoint=False); R = rot('x', -.42); lin.append(solid(*tube(np.stack([.185 * np.cos(a), .185 * np.sin(a), 0 * a], 1) @ R.T + [.37, .825, .41], .015, up=R @ [0, 0, 1.], n=4, closed=True), 'Black')); lin.append(box([.37, .82, .42], (.34, .06, .03), 'Black', R))
        lin.append(box([0, 1.255, .16], (.24, .06, .03), 'Black'))
    return lin + [box([0, .72, .69], (1.36, .30, .40), 'CabinDark'), box([0, .80, -1.70], (1.26, .15, .84), 'CabinDark')]
def wheel(seg, spokes, full):
    out = []; a = 2 * np.pi * np.arange(seg) / seg; R = .315; rr = .206; h = .1025; ring = lambda x, r: np.stack([np.full(seg, x), r * np.sin(a), r * np.cos(a)], 1); fx = np.array([1., 0, 0])
    def face(rs, n=None, mat=None, T0=None):
        P = np.concatenate([ring(x, r) for x, r in rs]); T = quads(len(rs), seg, False, True); T = T if fnorm(P, T)[:, 0].mean() > 0 else T[:, ::-1]; out.append((P, T, np.tile(fx, (len(P), 1)), AT.uvwheel(P[:, 1], P[:, 2])) if mat is None else solid(P, T, mat))
    face([(h + .001, rr + .030), (h, R - .040), (h - .010, R - .010), (h - .028, R)] if full else [(h, rr + .02), (h - .010, R)] if spokes else [(h, rr), (h - .010, R)]) # side wall
    # tread, one little baked piece per segment
    x0, y0, w, th = AT.TREAD; P, T, N, U = [], [], [], []; k = 40 / seg
    for i in range(seg):
        b = len(P); 
        for j, s_ in ((i, 0), (i + 1, 1)):
            g = 2 * np.pi * j / seg
            for v in (-1, 1): x = v * (h - (.028 if full else .010)); P.append((x, R * np.sin(g), R * np.cos(g))); N.append((v * .15, np.sin(g), np.cos(g))); U.append(((x0 + w * s_) / AT.A, (y0 + th * (.5 + x / .205)) / AT.A))
        T += [(b, b + 1, b + 3), (b, b + 3, b + 2)]
    P, T, N, U = np.array(P), np.array(T), unit(np.array(N)), np.array(U); T = T if (fnorm(P, T) * N).sum() > 0 else T[:, ::-1]; out.append((P, T, N, U))
    if spokes:
        face([(.098, rr - .010), (.103, rr + .006), (h + .001, rr + .030)] if full else [(.096, rr - .012), (h, rr + .020)]); P = np.concatenate([ring(.097, rr - .011), ring(.02, rr - .03)]); T = quads(2, seg, False, True); n = fnorm(P, T); T = T if (n * P * [0, 1, 1]).sum() < 0 else T[:, ::-1]; out.append(solid(P, T, 'RimSide'))
        P = np.concatenate([[[.018, 0, 0]], ring(.020, rr - .028)]); T = np.array([(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]); T = T if fnorm(P, T)[0, 0] > 0 else T[:, ::-1]; out.append(solid(P, T, 'Black'))
        k = 20; g = 2 * np.pi * np.arange(k) / k; P = np.concatenate([np.stack([np.full(k, .024), .139 * np.sin(g), .139 * np.cos(g)], 1), [[.024, 0, 0]]]); T = np.array([(k, (i + 1) % k, i) for i in range(k)]); T = T if fnorm(P, T)[k, 0] > 0 else T[:, ::-1]; out.append(solid(P, T, 'Steel'))
        rs = np.array([.050, .125, rr - .012]); fc = np.array([.065, .064, .087])
        for s_ in range(spokes):
            g = 2 * np.pi * s_ / spokes + np.pi / 2; c, sn = np.cos(g), np.sin(g); w = np.array([.0088, .0076, .0125]); pt = lambda i, v, d: (fc[i] - d, rs[i] * sn + v * w[i] * c, rs[i] * c - v * w[i] * sn); P = np.array([pt(i, v, 0) for i in range(3) for v in (-1, 1)]); T = quads(3, 2); T = T if fnorm(P, T)[:, 0].mean() > 0 else T[:, ::-1]; out.append((P, T, np.tile(fx, (6, 1)), AT.uvwheel(P[:, 1], P[:, 2])))
            for v in (-1, 1): P = np.array([pt(i, v, d) for i in (0, 2) for d in (0, .024)]); T = quads(2, 2); o_ = np.array([0, c, -sn]) * v; T = T if (fnorm(P, T) @ o_).mean() > 0 else T[:, ::-1]; out.append((P, T, np.tile(o_, (4, 1)), AT.patch('RimSide', 4)))
        k = 15; g = 2 * np.pi * np.arange(k) / k; P = np.concatenate([np.stack([np.full(k, x), r * np.sin(g), r * np.cos(g)], 1) for r, x in ((.064, .050), (.060, .066), (.027, .074))] + [[[.0745, 0, 0]]]); T = np.concatenate([quads(3, k, False, True), [(3 * k, 2 * k + i, 2 * k + (i + 1) % k) for i in range(k)]]); T = T if fnorm(P, T)[3 * k, 0] > 0 else T[:, ::-1]; fx_ = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])[:, 0] < 0; T[fx_] = T[fx_][:, ::-1]; out.append((P, T, np.tile(fx, (len(P), 1)), AT.uvwheel(P[:, 1], P[:, 2])))
    else: P = np.concatenate([ring(h, rr), [[.075, 0, 0]]]); T = np.array([(seg, (i + 1) % seg, i) for i in range(seg)]); T = T if fnorm(P, T)[seg, 0] > 0 else T[:, ::-1]; out.append((P, T, np.tile(fx, (len(P), 1)), AT.uvwheel(P[:, 1], P[:, 2])))
    return out
def data(name, items, mat, sx=1):
    n = 0; A, B, C, D = [], [], [], []
    for P, T, N, U in items: A.append(P); B.append(np.asarray(T, int) + n); C.append(N); D.append(U); n += len(P)
    P, T, N, U = [np.concatenate(a) for a in (A, B, C, D)]
    if sx < 0: P = P * [-1, 1, 1]; N = N * [-1, 1, 1]; T = T[:, ::-1]
    T = np.asarray(T); me = bpy.data.meshes.new(name); me.from_pydata(K.B(P).tolist(), [], T.tolist()); me.materials.append(mat); me.shade_smooth(); me.normals_split_custom_set_from_vertices(K.B(unit(N)).tolist()); l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', U[T.ravel()].astype('f').ravel()); return me
def obj(name, me, parent=None, at=(0, 0, 0)): o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = K.B(at); return o
tris = {}
for lod, (h, nb, ng) in dict(hi=(.045, 1870, 210), mid=(.07, 480, 70), lo=(.10, 165, 0)).items():
    holes = [HOLE] + ([neg(GLS), neg(WS), neg(RW)] if ng else []); body = both(charted(*skinmesh(h, holes, nb))) + wells(dict(hi=14, mid=7, lo=4)[lod]); W = dict(hi=(32, 15, True), mid=(16, 0, False), lo=(8, 0, False))[lod]
    if lod == 'hi': body += mirrors(12) + rails(8, 6) + details() + cabin(True)
    if lod == 'mid': body += mirrors(6) + rails(3, 3) + cabin(False)
    root = obj(f'wagon_{lod}', data(f'wagon_{lod}_body', body, m))
    if ng:
        g = []
        for G in (DLO, WS, RW): P, T = skinmesh(h, [lambda P: G(P) - .014], int(ng * (.45 if G is DLO else .27))); N = normals(f, P); g += both([(P - N * .005, T, N, np.zeros((len(P), 2)))])
        obj(f'wagon_{lod}_glass', data(f'wagon_{lod}_glass', g, GL), root)
    w = wheel(*W); ms = {1: data(f'wheel_{lod}_L', w, m), -1: data(f'wheel_{lod}_R', w, m, -1)}
    for fr, zc in (('F', S.ZF), ('R', S.ZR)):
        for sd, sx in (('L', 1), ('R', -1)): obj(f'wheel_{fr}{sd}' + ('' if lod == 'hi' else f'_{lod}'), ms[sx], root, (car.XW * sx, S.RW, zc))
    tris[lod] = sum(len(o.data.polygons) for o in [root, *root.children]); print(lod, tris[lod], {o.name: len(o.data.polygons) for o in [root, *root.children]})
bpy.ops.export_scene.gltf(filepath=OUT + '/wagon.glb', export_format='GLB', export_yup=True, export_image_format='AUTO', export_tangents=False, export_animations=False)
print(os.path.getsize(OUT + '/wagon.glb')); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('game.blend'))
