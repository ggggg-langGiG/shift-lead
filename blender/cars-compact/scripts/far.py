"""middle and far game versions: python far.py -> parts2.npy (seams and trim drawn in the texture, lamps a little proud of the skin), parts3.npy (one skin)"""
import sys; sys.path.insert(0, '.')
import kit; from kit import *; import compact_shape as S; from compact_lines import *; from simplify import simplify
f = S.body; PARTS = []; kit.Q = 1
def put(grp, mat, P, T, N, mir=True):
    if mir: P, T, N = mirror(P, T, N)
    PARTS.append((grp, mat, P, T, N))
def skin(P, T, clips, tol, lam, off=0.):
    lk = np.zeros(len(P), bool)
    for g in clips: P, T, lk = cut(f, P, T, g, 'neg', lock=lk); P, T, lk = compact(P, T, lk)
    P, T = simplify(f, P, T, tol, lam); N = normals(f, P, .004); return P + N * off, T, N
def cast(p, d, n=70):
    p = np.atleast_2d(np.array(p, float)); d = np.array(d, float)
    for _ in range(n): p = p + np.maximum(f(p) * .8, -.01)[:, None] * d
    return p, normals(f, p)
def quad(c, n, w, h, m, both=False):
    r = unit(np.cross([0, 1, 0], n)); u = np.cross(n, r); P = np.array([c + r * a * w / 2 + u * b * h / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); put('body', m, P, np.array([(0, 1, 2), (0, 2, 3)]), np.tile(n, (4, 1)), mir=both)
P0, T0 = mesh(f, *S.BOX, .026)
holes = [HOLE]
put('body', 'Paint', *skin(P0, T0, holes, .0085, .042))
for g, m in ((LF, 'LampClear'), (LR, 'LampRed')): put('body', m, *skin(P0, T0, [g], .004, .05, .010))
for zc in (S.ZF, S.ZR):
    a = np.linspace(-.35, np.pi + .35, 8); V = np.concatenate([np.stack([np.full(8, x), S.YW + .31 * np.sin(a), zc + .31 * np.cos(a)], 1) for x in (.55, .792)]); T = quads(2, 8); N = np.stack([0 * V[:, 0], S.YW - V[:, 1], zc - V[:, 2]], 1); g = fnorm(V, T); put('body', 'Black', V, T if (g * N).sum() > 0 else T[:, ::-1], unit(N))
    V = np.concatenate([[[.55, S.YW, zc]], V[:8]]); T = np.array([(0, i, i + 1) for i in range(1, 8)]); T = T if fnorm(V, T)[:, 0].mean() > 0 else T[:, ::-1]; put('body', 'Black', V, T, np.tile([1., 0, 0], (9, 1)))
q, n = cast([(0, .505, 2.2)], (0, 0, -1)); quad(q[0] + n[0] * .012, np.array([0, 0, 1.]), .305, .152, 'PlateF'); q, n = cast([(0, .69, -2.2)], (0, 0, 1)); quad(q[0] + n[0] * .012, n[0], .305, .152, 'PlateR'); q, n = cast([(0, .838, -2.2)], (0, 0, 1)); quad(q[0] + n[0] * .010, n[0], .32, .04, 'BlackPlastic')
def mirrors(q):
    kit.Q = q; put('body', 'BlackPlastic', *rbox([.858, .985, .57], (.165, .118, .085), .035)); kit.Q = 2; put('body', 'BlackPlastic', *rbox([.74, .970, .55], (.12, .025, .05), 0))
mirrors(1); np.save('parts2.npy', np.array(PARTS, dtype=object), allow_pickle=True); print('mid', sum(len(p[3]) for p in PARTS), [(p[1], len(p[3])) for p in PARTS])
PARTS = []; P1, T1 = mesh(f, *S.BOX, .07); put('body', 'PaintFar', *skin(P1, T1, [], .022, .036)); mirrors(2); PARTS.pop(); np.save('parts3.npy', np.array(PARTS, dtype=object), allow_pickle=True); print('lo', sum(len(p[3]) for p in PARTS))
