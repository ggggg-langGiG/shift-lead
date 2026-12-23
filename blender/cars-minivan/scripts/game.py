"""The light (browser) version: a thinned skin from the same formula, one 1024 texture set baked from the detailed car."""
import sys, os, time; sys.path.insert(0, '.')
import numpy as np, bpy
src = open('van_head.py').read(); exec(src[:src.index('t0 = time.time()')]); PARTS.clear()          # the outlines, nothing built
from simplify import simplify
import scene as K
AT, NTEX = {}, 1024
# ---- atlas: name: (px x, px y, scale px/m, function P -> (a,b) metres from the island's corner)
ISL = dict(side=(8, 8, 212, lambda P: (P[..., 2] + 2.31, P[..., 1] - .15)), top=(8, 362, 212, lambda P: (P[..., 2] + 2.31, np.abs(P[..., 0]))), door=(8, 540, 212, lambda P: (P[..., 2] + 1.35, P[..., 1] - .2)),
 front=(345, 540, 330, lambda P: (np.abs(P[..., 0]), P[..., 1] - .15)), rear=(660, 540, 270, lambda P: (np.abs(P[..., 0]), P[..., 1] - .15)), shade=(345, 828, 250, lambda P: (P[..., 2] + 1.82, P[..., 1] - 1.14)))
SW = 'Cladding GlossBlack SatinSilver SatinDark Chrome Black CabinDark Seat ChildSeat ChildPad MirrorGlass RimFace RimDark Disc Paint Amber LampRedInner GlassDark Steel'.split()
def swc(m): i = SW.index(m); return 212 + 17 * (i % 7) + 8, 848 + 17 * (i // 7) + 8
def isl_uv(name, C): x, y, s, g = ISL[name]; a, b = g(C); return np.stack([(x + a * s) / NTEX, (y + b * s) / NTEX], -1)
class Bag:
    def __init__(s): s.P, s.T, s.N, s.U, s.M, s.n = [], [], [], [], [], 0
    def add(s, P, T, N, U, m=0):
        """T triangles; N per point or per corner; U per corner"""
        T = np.asarray(T, int); 
        if not len(T): return
        N = N if N.ndim == 3 else N[T]; s.P.append(P); s.T.append(T + s.n); s.N.append(N); s.U.append(U); s.M.append(np.full(len(T), m)); s.n += len(P)
    def sw(s, mat, P, T, N=None, mir=False):
        P = np.asarray(P, float); T = np.asarray(T, int); N = fnorm(P, T) if N is None else N; c = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); fl = (c * N[T].sum(1)).sum(1) < 0; T = T.copy(); T[fl] = T[fl][:, ::-1]
        x, y = swc(mat); lo, hi = P.min(0), P.max(0); q = (P - lo) / np.maximum(hi - lo, 1e-6); ax = np.abs(c).argmax(1); C = q[T]; uv = np.stack([np.take_along_axis(C, np.broadcast_to(((ax + 1) % 3)[:, None, None], (len(T), 3, 1)), 2)[..., 0], np.take_along_axis(C, np.broadcast_to(((ax + 2) % 3)[:, None, None], (len(T), 3, 1)), 2)[..., 0]], -1)
        for sg in ((1, -1) if mir else (1,)):
            k = np.array([sg, 1, 1]); s.add(P * k, T[:, ::sg], N * k, ((np.array([x, y]) - 4 + 8 * uv) / NTEX)[:, ::sg])
    def cat(s): return [np.concatenate(a) for a in (s.P, s.T, s.N, s.U, s.M)]
    def tris(s): return sum(map(len, s.T))
def obj(name, bag, mats):
    P, T, N, U, M = bag.cat(); m = bpy.data.meshes.new(name); m.from_pydata(K.B(P).tolist(), [], T.tolist()); [m.materials.append(x) for x in mats]; m.polygons.foreach_set('material_index', M.astype('i')); m.shade_smooth()
    m.uv_layers.new(name='UVMap').data.foreach_set('uv', U.reshape(-1).astype('f')); m.normals_split_custom_set(K.B(unit(N.reshape(-1, 3))).tolist()); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o
def bdec(P, T, n, weld=.0008):
    key = np.round(P / weld).astype(np.int64); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); P = P[i]; T = inv.reshape(-1)[T]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    m = bpy.data.meshes.new('t'); m.from_pydata(P.tolist(), [], T.tolist()); o = bpy.data.objects.new('t', m); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, n / len(T)); d.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); Q = np.array([v.co for v in e.vertices]); t = np.array([x.vertices for x in e.loop_triangles]); bpy.data.objects.remove(o); return Q, t
K.reset(); t0 = time.time()
# ---- thinned skin (half), openings for wheels and glass
win = [AND(DLO, z) for z in (lambda P: .748 - Z(P), lambda P: np.maximum(-.030 - Z(P), Z(P) - .700), lambda P: np.maximum(Z(P) + .110, -1.030 - .05 * (Y(P) - 1.1) - Z(P)), lambda P: Z(P) + 1.128 + .05 * (Y(P) - 1.1))] + [WS, RW]
P0, T0 = mesh(f, *S.BOX, .022); DRc = AND(DR, lambda P: Y(P) - 1.14)
def skin_low(tol, dl=True, lam=.012, holes=0.):
    P, T, l = P0, T0, np.zeros(len(P0), bool); P, T, l = cut(f, P, T, HOLE, 'neg', lock=l)
    for g in win: P, T, l = cut(f, P, T, lambda P, g=g: -g(P) - holes, 'neg', lock=l)
    crease = lambda P: np.where(X(P) > .5, Y(P) - S.YS(Z(P)), 1.); L = [crease] if tol < .01 else []; 
    for g in L + ([DRc] if dl else []): P, T, l = cut(f, P, T, g, lock=l)
    P, T = compact(P, T); return trim(*simplify(f, P, T, tol, lam=lam, lines=L + ([DRc] if dl else [])))
BASE_ = {}
def skin_to(n, dl, holes=0.):
    """a rough skin with about n triangles for the half car"""
    if dl not in BASE_: BASE_[dl] = skin_low(.0055, dl=dl)
    P, T = bdec(*BASE_[dl], n, .0001); s = P[:, 0] < .02; P[s, 0] = 0; return trim(project(f, P, 3, s), T)
def skin_uv(P, T, sg, door):
    C = P[T]; c = C.mean(1); n = unit(normals(f, P)[T].sum(1)); a = np.abs(n[:, 0]) * 1.05; u = n[:, 1] * .95; z = n[:, 2]; k = np.array(['side', 'top', 'front', 'rear'])[np.stack([a, u, z, -z], 1).argmax(1)]; bad = ((k == 'front') & ((c[:, 2] < 1.55) | (c[:, 1] > 1.0))) | ((k == 'rear') & (c[:, 2] > -1.75)); k[bad] = np.where(a > u, 'side', 'top')[bad]; k[(n[:, 1] < -.55) & (C[:, :, 1].max(1) < .36)] = 'under'
    if door and sg > 0: k[(k == 'side') & (np.max(DRc(C.reshape(-1, 3)).reshape(-1, 3), 1) < .02)] = 'door'
    return k
def bake_skin(bag, P, T):
    """for baking: every island gets all the skin that faces it at all, so the rougher versions find a picture there too"""
    C = P[T]; c = C.mean(1); N = normals(f, P); n = unit(N[T].sum(1)); m = np.array([-1, 1, 1])
    for name, k, sg in (('side', n[:, 0] > .28, -1), ('top', (n[:, 1] > .28) & (c[:, 1] > .62), -1), ('front', (n[:, 2] > .28) & (c[:, 2] > 1.5) & (c[:, 1] < 1.0), -1), ('rear', (n[:, 2] < -.28) & (c[:, 2] < -1.7), -1), ('door', (n[:, 0] > .28) & (DRc(c) < 0), 1)):
        t = T[k]; Q = P * [sg, 1, 1]; bag.add(Q, t[:, ::sg], N * [sg, 1, 1], isl_uv(name, P[t])[:, ::sg])
def trim(P, T):
    """no slivers hanging into the wheel openings"""
    c = P[T].mean(1); k = (np.abs(c[:, 0]) > .47) & (S.rho(c[:, 2], c[:, 1]) < S.RA - .004); return P, T[~k]
def add_skin(bag, P, T, door=True, only=None):
    N = normals(f, P)
    for sg in (1, -1):
        k = skin_uv(P, T, sg, door); m = np.array([sg, 1, 1])
        for name in np.unique(k):
            if only and (sg, name) not in only: continue
            t = T[k == name]
            if name == 'under': 
                b = Bag(); b.sw('Cladding', P, t, N); bag.add(P * m, b.T[0][:, ::sg], b.N[0][:, ::sg] * m, b.U[0][:, ::sg]); continue
            bag.add(P * m, t[:, ::sg], N * m, isl_uv(name, P[t])[:, ::sg])
def glass(bag, tol, mat=1):
    for g, o in ((DLO, .006), (WS, .005), (RW, .005)):
        P, T, l = cut(f, P0, T0, lambda P: g(P) - .006, 'neg'); P, T = compact(P, T); P, T = simplify(f, P, T, tol, lam=.012); N = normals(f, P); P = P - N * o; U = np.zeros((len(T), 3, 2)) + .5; U[:, 1, 0] += .004; U[:, 2, 1] += .004
        if mat == 1: bag.add(P, T, N, U, 1); bag.add(P * [-1, 1, 1], T[:, ::-1], N * [-1, 1, 1], U, 1)
        else: bag.sw('GlassDark', P, T, N, mir=True)
def wells(bag, n):
    for zc in (S.ZF, S.ZR):
        a = np.linspace(-.17, np.pi + .17, n); y, z = S.YW + .378 * np.sin(a), zc + .378 * np.cos(a); xo = np.minimum(.88, S.side(z, np.maximum(y, .25)) - .025)
        P = np.concatenate([np.stack([np.full(n, .50), y, z], 1), np.stack([xo, y, z], 1), [[.50, S.YW, zc]]]); i = np.arange(n - 1); T = np.concatenate([np.stack([i, i + 1, n + i], 1), np.stack([i + 1, n + i + 1, n + i], 1), np.stack([np.full(n - 1, 2 * n), i, i + 1], 1)])
        N = np.concatenate([np.stack([0 * a, -np.sin(a), -np.cos(a)], 1)] * 2 + [[[1., 0, 0]]]); bag.sw('Black', P, T, N, mir=True)
def lining(bag, tol):
    P, T = skin_to(tol, False); k = P[T][:, :, 1].min(1) > .50; T = T[k]; P, T = compact(P, T); N = normals(f, P); bag.sw('CabinDark', P - N * .03, T[:, ::-1], -N, mir=True)
    bag.sw('CabinDark', *rq([(-.85, .5, -2.1), (.85, .5, -2.1), (.85, .5, 1.5), (-.85, .5, 1.5)], (0, 1, 0)))
def rq(c, n): return np.array(c, float), np.array([(0, 1, 2), (0, 2, 3)]), np.tile(np.array(n, float), (4, 1))
# ---- wheels
RIMR = .2163
def wheel_low(bag, n, level):
    """axle along x, outside +x, middle at 0. Everything that looks outwards shares one flat picture (normals from the map)"""
    s = np.linspace(0, 2 * np.pi, n + 1); FX = lambda P: np.stack([(8 + 4 + (P[..., 2] + .326) * 288) / NTEX, (760 + 4 + (P[..., 1] + .326) * 288) / NTEX], -1)
    def band(x0, r0, x1, r1, face, mat=None):
        P = np.concatenate([np.stack([0 * s + x0, r0 * np.sin(s), r0 * np.cos(s)], 1), np.stack([0 * s + x1, r1 * np.sin(s), r1 * np.cos(s)], 1)]); i = np.arange(n); T = np.concatenate([np.stack([i, i + 1, n + 1 + i], 1), np.stack([i + 1, n + 2 + i, n + 1 + i], 1)]); m = n + 1
        nx, nr = (r0 - r1), (x1 - x0); 
        if nr * 1 < 0 and not mat: nx, nr = -nx, -nr
        if face: nx, nr = 1., 0.
        N = unit(np.stack([0 * s + nx, nr * np.sin(s), nr * np.cos(s)], 1)); N = np.concatenate([N, N]); c = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); fl = (c * N[T].sum(1)).sum(1) < 0; T[fl] = T[fl][:, ::-1]
        if mat: return bag.sw(mat, P, T, N)
        if face: return bag.add(P, T, N, FX(P[T]))
        sec = max(n // 8, 1); k = T % m; tri = (T % m).min(1); base = (tri // sec) * sec; u = (k - base[:, None]) / sec; v = np.where(T < m, x0, x1); bag.add(P, T, N, np.stack([(214 + u * 116) / NTEX, (762 + (v + .1) / .2 * 66) / NTEX], -1))
    if level == 'hi':
        band(.0925, .2215, .1055, .270, 1); band(.1055, .270, .098, .309, 1); band(.098, .309, .079, .3245, 0); band(.079, .3245, -.079, .3245, 0); band(-.079, .3245, -.098, .309, 0)
        band(.0995, .2205, .0800, .2010, 1); band(.0800, .2010, .012, .190, 0, 'RimDark'); band(.012, .190, .012, .147, 1, 'Black'); band(.022, .147, .022, .055, 1, 'Disc')
        r = np.array([.045, .105, .165, .2045]); t = (r / .865 - .052) / (.238 - .052); F = .9 * (.080 + .022 * np.clip(t, 0, 1)**1.5 - .007 * np.sin(np.pi * np.clip(t, 0, 1))); w = .865 * (.0150 + .0045 * t + .012 * np.clip(t, 0, 1)**7 + .006 * (1 - t)**5) * 1.05
        for q in range(9):
            a = 2 * np.pi * q / 9 + np.pi / 2; c, sn = np.cos(a), np.sin(a); L = []
            for dx, ws_ in ((.034, -1.15), (.004, -1), (.004, 1), (.034, 1.15)): yy = w * ws_; L.append(np.stack([F - dx, r * sn + yy * c, r * c - yy * sn], 1))
            P = np.concatenate(L); qd = lambda a, b: np.concatenate([np.stack([a + np.arange(3), a + np.arange(1, 4), b + np.arange(3)], 1), np.stack([a + np.arange(1, 4), b + np.arange(1, 4), b + np.arange(3)], 1)])
            T = qd(4, 8); T = T if np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]])[0] > 0 else T[:, ::-1]; bag.add(P, T, np.tile([1., 0, 0], (16, 1)), FX(P[T]))
            for (i, j), sg in (((0, 4), -1), ((8, 12), 1)): bag.sw('RimDark', P, qd(i, j), np.tile(np.array([0, c, -sn]) * sg, (16, 1)))
        aa = np.linspace(0, 2 * np.pi, 9, endpoint=False); ring = lambda x, r: np.stack([0 * aa + x, r * np.sin(aa), r * np.cos(aa)], 1); P = np.concatenate([[[.070, 0, 0]], ring(.069, .052), ring(.035, .056)]); i = np.arange(9); j = (i + 1) % 9; T = np.stack([0 * i, 1 + j, 1 + i], 1); T = T if np.cross(P[1 + j[0]] - P[0], P[1 + i[0]] - P[0])[0] > 0 else T[:, ::-1]; bag.add(P, T, np.tile([1., 0, 0], (19, 1)), FX(P[T]))
    elif level == 'mid': band(.0925, .2215, .102, .300, 1); band(.086, .0001, .0925, .2215, 1); band(.102, .300, .079, .3245, 0); band(.079, .3245, -.098, .3245, 0)
    elif level == 'lo': band(.098, .0001, .098, .3245, 1); band(.098, .3245, -.098, .3245, 0)
    elif level == 'bake':
        P = np.array([[.118, .326, .326], [.118, .326, -.326], [.118, -.326, -.326], [.118, -.326, .326]]); T = np.array([(0, 1, 2), (0, 2, 3)]); T = T if np.cross(P[1] - P[0], P[2] - P[0])[0] > 0 else T[:, ::-1]; bag.add(P, T, np.tile([1., 0, 0], (4, 1)), FX(P[T]))
        n = 24; s = np.linspace(0, 2 * np.pi / 8, 4); sub = Bag()
        for x0, r0, x1, r1 in ((.098, .309, .079, .3245), (.079, .3245, -.079, .3245), (-.079, .3245, -.098, .309)):
            P = np.concatenate([np.stack([0 * s + x0, r0 * np.sin(s), r0 * np.cos(s)], 1), np.stack([0 * s + x1, r1 * np.sin(s), r1 * np.cos(s)], 1)]); i = np.arange(3); T = np.concatenate([np.stack([i, i + 1, 4 + i], 1), np.stack([i + 1, 5 + i, 4 + i], 1)]); nx, nr = r0 - r1, x1 - x0
            if nr < 0: nx, nr = -nx, -nr
            N = unit(np.stack([0 * s + nx, nr * np.sin(s), nr * np.cos(s)], 1)); N = np.concatenate([N, N]); c = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); fl = (c * N[T].sum(1)).sum(1) < 0; T[fl] = T[fl][:, ::-1]; v = np.where(T < 4, x0, x1); bag.add(P, T, N, np.stack([(214 + (T % 4) / 3 * 116) / NTEX, (762 + (v + .1) / .2 * 66) / NTEX], -1))
# ---- the small things, thinned from the detailed ones
HP = [(g, m, np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)) for g, m, P, T, N in np.load('parts.npy', allow_pickle=True)]
def find(mat, lo, hi): lo, hi = np.array(lo), np.array(hi); return [(P, T) for g, m, P, T, N in HP if m == mat and np.all((P.min(0) + P.max(0)) / 2 > lo) and np.all((P.min(0) + P.max(0)) / 2 < hi) and np.ptp(P[:, 2]) < 2]
A9 = 9.
def plates(bag, frames):
    pf = next(P for g, m, P, T, N in HP if m == 'PlateF'); pr = next(P for g, m, P, T, N in HP if m == 'PlateR'); c = pf.mean(0)
    if frames: bag.sw('Cladding', *bx(c - [0, 0, .0095], (.33, .17, .016)))
    for P, sg in ((pf, 1), (pr, -1)):
        c = P.mean(0); up = P[P[:, 1] > c[1] + .06].mean(0) - P[P[:, 1] < c[1] - .06].mean(0); up /= np.linalg.norm(up); r = np.array([1., 0, 0]); n = np.cross(r, up) * sg; o = c + n * .0022; Q = np.array([o - r * sg * .1525 - up * .076, o + r * sg * .1525 - up * .076, o + r * sg * .1525 + up * .076, o - r * sg * .1525 + up * .076])
        if sg < 0 and frames: bag.sw('Cladding', *bx(c - n * .0095, (.36, .195, .014), np.stack([r, up, np.cross(r, up)], 1)))
        U = np.array([(512, 830), (648, 830), (648, 898), (512, 898)]) / NTEX; T = np.array([(0, 1, 2), (0, 2, 3)]); T = T if np.cross(Q[1] - Q[0], Q[2] - Q[0]) @ n > 0 else T[:, ::-1]; bag.add(Q, T, np.tile(n, (4, 1)), U[T])
PART = {}
def small(bag, lv):
    st = lambda n: PART.__setitem__((lv, n), bag.tris())
    k = 1. if lv == 'hi' else .35
    def dec(mat, sw, lo, hi, n, ang=50, weld=.0008):
        r = find(mat, lo, hi)
        if not r: print('nothing for', mat, lo)
        for P, T in r: Q, t = bdec(P, T, max(int(n * k), 8), weld); bag.sw(sw, *split(Q, t, ang))
    for P, T in find('Seat', (-A9,) * 3, (A9,) * 3): Q, t = bdec(P, T, (104 if np.ptp(P[:, 1]) > .4 else 30) * (1 if lv == 'hi' else .22)); bag.sw('Seat', *split(Q, t, 70))
    st('seats'); dec('ChildSeat', 'ChildSeat', (-A9,) * 3, (A9,) * 3, 170, 60); dec('ChildPad', 'ChildPad', (-A9,) * 3, (A9,) * 3, 60, 60); dec('CabinDark', 'CabinDark', (-A9, .75, .6), (A9, 1.2, 1.2), 130, 60)
    dec('SatinDark', 'SatinDark', (-A9, 1.0, 1.0), (A9, 1.3, 1.6), 26); dec('SatinDark', 'SatinDark', (-A9, 1.0, -A9), (A9, 1.3, -2.), 22)
    dec('Paint', 'Paint', (-.1, 1.58, -2.3), (.1, 1.9, -1.98), 190, 45); dec('Paint', 'Paint', (-.1, 1.6, -1.9), (.1, 1.9, -1.5), 16, 60); dec('Chrome', 'Chrome', (-.1, .90, -A9), (.1, 1.0, -2), 60); dec('Steel', 'Steel', (-1, 0, -A9), (0, .4, -2), 44, 60)
    if lv == 'hi':
        a = np.linspace(0, 2 * np.pi, 18, endpoint=False); R = rot('x', -.50); bag.sw('Black', *tube(np.stack([.185 * np.cos(a), .185 * np.sin(a), 0 * a], 1) @ R.T + [.40, 1., .635], .015, up=R @ [0, 0, 1.], n=5, closed=True)); bag.sw('Black', *bx([.40, 1., .65], (.34, .05, .03), R)); bag.sw('Black', *bx([.40, .985, .65], (.13, .12, .045), R)); bag.sw('GlossBlack', *bx([0, 1.075, .86], (.26, .15, .02))); bag.sw('Black', *bx([0, 1.525, .46], (.24, .065, .03)))
    st('inside'); # roof rails, handles, plates, mirrors
    xr = lambda z: np.interp(z, [-1.75, -.8, .05], [.548, .588, .575]); zz = np.array([.02, -.05, -.6, -1.15, -1.65, -1.72] if lv == 'hi' else [.02, -.05, -1.65, -1.72]); q = np.stack([xr(zz), S.RF(zz) - .115 * xr(zz)**2, zz], 1); q = project(f, q, 4); q[:, 1] += np.where((zz > 0) | (zz < -1.7), .004, .026); bag.sw('GlossBlack', *split(*tube(q, .010, .008, n=5 if lv == 'hi' else 4), 50), mir=True)
    if lv == 'hi':
        for z in (-.03, -.85, -1.67): bag.sw('GlossBlack', *bx(project(f, np.array([[xr(z), S.RF(z) - .04, z]]), 4)[0] + [0, .010, 0], (.018, .030, .09)), mir=True)
        for z in S.HANDLES:
            zz = z + np.array([-.092, -.078, 0, .078, .092]); sx = lambda zz: S.side(np.asarray(zz, float), np.full(np.shape(zz), S.HY)); b = np.interp(zz, [z - .10, z + .10], [sx([z - .10])[0], sx([z + .10])[0]]); bag.sw('Paint', *split(*tube(np.stack([b + [0, .013, .021, .013, 0], np.full(5, S.HY), zz], 1), .0145, .007, up=(1, 0, 0), n=6), 50), mir=True)
    plates(bag, True)
    
    st('outside'); ms = open('van_rest.py').read(); i = ms.index('MC = np.array'); g = dict(globals()); exec(ms[i:ms.index('L0 = np.zeros(len(Pm)', i)].rstrip().rstrip(';'), g); mir, Pm, Tm, MC = g['mir'], g['Pm'], g['Tm'], g['MC']
    bk = lambda P: P[:, 2] - (MC[2] - .0215 - .278 * (P[:, 0] - MC[0])); lp = lambda P: 1.082 + .06 * (P[:, 0] - .93) - P[:, 1]; l = np.zeros(len(Pm), bool); Pm, Tm, l = cut(mir, Pm, Tm, bk, lock=l); Pm, Tm, l = cut(mir, Pm, Tm, lp, lock=l); Pm, Tm = compact(Pm, Tm); Pm, Tm = simplify(mir, Pm, Tm, .004, lam=.03, lines=[bk, lp]); PART[lv, 'mirror0'] = len(Tm); (Pm, Tm) = (Pm, Tm) if len(Tm) < 150 * k else bdec(Pm, Tm, 150 * k, .0001); Pm = project(mir, Pm, 2); c = Pm[Tm].mean(1); b = bk(c) < 0; lo_ = lp(c) > 0; Nm = normals(mir, Pm)
    bag.sw('Paint', Pm, Tm[~b & ~lo_], Nm, mir=True); bag.sw('GlossBlack', Pm, Tm[~b & lo_], Nm, mir=True); bag.sw('MirrorGlass', Pm, Tm[b], np.tile(unit(np.array([-.268, 0, -.96])), (len(Pm), 1)), mir=True)
    x0 = float(S.side(np.array([.79]), np.array([1.0]))[0]); bag.sw('GlossBlack', *split(*tube([[x0 - .03, 1.0, .79], [x0 + .03, 1.018, .792], [.945, 1.062, .802]], [.034, .026, .026], [.017, .013, .014], up=(0, 1, 0), n=5), 50), mir=True)
def bx(c, s, R=None):
    P = np.array([(a, b, d) for a in (-.5, .5) for b in (-.5, .5) for d in (-.5, .5)]) * s; F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; T = np.array([t for q in F for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]); P = P if R is None else P @ np.asarray(R).T; return split(P + np.array(c), T, 30)
def shade(bag):
    z = np.array([-1.215, -1.215, -1.73, -1.79]); y = np.array([1.155, 1.515, 1.496, 1.205]); C = np.array([.8, 1.33, -1.5]); P = np.array([S.BG(z) - .25 * (y - 1.10) - .17 * (y - 1.10)**2 - .031, y, z]).T
    n = unit(np.array([.96, .28, -.02])); g = np.linspace(0, 1, 4); Q = [];
    for a in g:
        for b in g: Q.append((1-b) * ((1-a) * P[0] + a * P[3]) + b * ((1-a) * P[1] + a * P[2]))
    Q = np.array(Q); q = project(f, Q + n * .03, 4); Nn = normals(f, q); Q = q - Nn * .029; T = quads(4, 4); T = T if np.cross(Q[T[0, 1]] - Q[T[0, 0]], Q[T[0, 2]] - Q[T[0, 0]])[0] > 0 else T[:, ::-1]; bag.add(Q, T, Nn, isl_uv('shade', Q[T])); return Q, T, Nn
def cat(bag, n):
    P, T = find('DecalWhite', (-A9,) * 3, (A9,) * 3)[0]; Q, t = bdec(P, T, n, .0003); bag.sw('Cat', Q, t, np.tile([0, .1, -1.], (len(Q), 1)))
SW.append('Cat')
def level(lv, tol=None, cap=None):
    B = Bag(); c0 = [0]
    def note(n): PART[lv, n] = B.tris() - c0[0]; c0[0] = B.tris()
    if lv == 'hi': wells(B, 9); note('wells'); lining(B, 420); note('lining'); glass(B, .0045); note('glass'); small(B, 'hi'); note('small'); q = shade(B); B.sw('Shade', q[0] - q[2] * .002, q[1][:, ::-1], -q[2]); cat(B, 150); note('shade+cat')
    elif lv == 'mid': wells(B, 5); note('wells'); glass(B, .014); note('glass'); lining(B, 170); note('lining'); small(B, 'mid'); note('small'); shade(B); cat(B, 30); note('shade+cat')
    else: glass(B, .014, 0); note('glass'); wells(B, 3); plates(B, False); note('wells')
    t = TOL[lv]; rest = B.tris() + 4 * WL[lv].tris()
    if lv == 'hi':
        for _ in range(4):
            P, T = skin_low(t)
            if rest + 2 * len(T) <= cap: break
            t *= 1.25
    else: P, T = skin_to((cap - rest) // 2, lv == 'mid')
    add_skin(B, P, T, lv != 'lo'); note('skin'); TOL[lv] = t; return B
CAP = dict(hi=8900, mid=2250, lo=560)
SW.append('Shade'); TOL = dict(hi=.0030, mid=.009, lo=.028)
WL = {}
for lv, n in (('hi', 24), ('mid', 16), ('lo', 8)): WL[lv] = Bag(); wheel_low(WL[lv], n, lv)
LV = {lv: level(lv, None, CAP[lv]) for lv in ('hi', 'mid', 'lo')}
for lv in LV: print(lv, 'body', LV[lv].tris(), 'wheel', WL[lv].tris(), 'all', LV[lv].tris() + 4 * WL[lv].tris(), round(time.time() - t0, 1), flush=True)
print(PART, TOL, flush=True)
if __name__ == '__main__' and 'count' in sys.argv: sys.exit()
