"""Shared modelling helpers (same style and material names as the bottle washer). Coordinates are the game's: metres, y up.
Parts are collected per object and material with their own normals, then turned to Blender's z-up when finished."""
import bpy, math, os
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
HI = False
def set_hi(v):
    global HI; HI = v
def col(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))     # three r128 shows hex colours as linear numbers
# name: (colour, metallic, roughness, browser group: P = MachinePaint, R = RubberPlastic, B = BrightSteel, else its own)
MAT = {'ForkliftYellow': ('#f0c010', .1, .42, 'P'), 'PaintedSteelGrey': ('#a3a8ab', .1, .5, 'P'), 'PaintedSteelDarkGrey': ('#3a3e44', .1, .5, 'P'), 'ForkBlue': ('#2342b8', .1, .42, 'P'),
       'JackOrange': ('#f0a21a', .1, .42, 'P'), 'SignRed': ('#c4161c', 0, .5, 'P'), 'SignWhite': ('#ffffff', 0, .5, 'P'), 'BlackPaint': ('#1b1e22', .1, .5, 'P'),
       'RedHandle': ('#e0261b', 0, .4, 'P'), 'GreenButton': ('#1f9d55', 0, .4, 'P'), 'YellowPaint': ('#f2c200', .1, .42, 'P'),
       'BlackRubber': ('#17181a', 0, .8, 'R'), 'BlackPlastic': ('#202327', 0, .8, 'R'), 'SeatVinyl': ('#26292e', 0, .8, 'R'), 'SeatSeam': ('#3d4249', 0, .8, 'R'), 'SafetyBelt': ('#e0601a', 0, .8, 'R'), 'GreyPlastic': ('#5a6067', 0, .8, 'R'),
       'BrightSteel': ('#c9ced3', .8, .3, 'B'), 'StainlessSteelDark': ('#8a96a3', .8, .3, 'B'),
       'BeaconAmber': ('#ff8a1a', 0, .4, ''), 'LampWhite': ('#fff4dc', 0, .3, ''), 'LampRed': ('#ff2d20', 0, .4, ''), 'ScreenGlow': ('#0b1830', 0, .2, '')}
GLOW = {'BeaconAmber': ('#ff6a00', .6), 'LampWhite': ('#fff0cc', .9), 'LampRed': ('#ff2d20', .5), 'ScreenGlow': ('#2a62b0', .95)}
GROUP = {'P': 'MachinePaint', 'R': 'RubberPlastic', 'B': 'BrightSteel'}
SD, RUB, BP = 'StainlessSteelDark', 'BlackRubber', 'BlackPaint'

class Buf:
    def __init__(s, name, org, rot, par, live=True): s.name, s.par, s.v, s.n, s.c, s.f, s.m, s.live = name, par, [], [], [], [], [], live; s.M = Matrix.Translation(V(org)) @ (rot or Matrix.Identity(3)).to_4x4()
OBJ, EMPTY, CUR, XF = {}, {}, [None, None], [Matrix.Identity(4)]
def reset(): OBJ.clear(); EMPTY.clear(); CUR[:] = [None, None]; XF[:] = [Matrix.Identity(4)]
def part(name, org=(0, 0, 0), par=None, rot=None):
    """A part that moves: always its own object, origin at its pivot."""
    OBJ[name] = Buf(name, org, rot, par); CUR[:] = [name, name]
def sub(name, org=(0, 0, 0)):
    """A fixed detail: its own object in the source file, joined to the part it sits on in the browser file."""
    m = CUR[1]
    if HI:
        if name not in OBJ: OBJ[name] = Buf(name, org, None, m)
        CUR[0] = name
    else: CUR[0] = m
def empty(name, p, par=None, rot=None): EMPTY[name] = (V(p), par, rot)
class T:
    """with T(x, y, z, rot): everything inside is moved / turned."""
    def __init__(s, x=0, y=0, z=0, rot=None): s.m = Matrix.Translation(V((x, y, z))) @ (rot or Matrix.Identity(3)).to_4x4()
    def __enter__(s): XF.append(XF[-1] @ s.m)
    def __exit__(s, *a): XF.pop()
def R(a, ax): return Matrix.Rotation(a, 3, ax)
def newell(P):
    n = V()
    for a, b in zip(P, P[1:] + P[:1]): n += V(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    return n
def emit(vs, ns, fs, mat, uvs=None):
    b = OBJ[CUR[0]]; o = len(b.v); m = XF[-1]; r = m.to_3x3(); vs = [m @ V(p) for p in vs]; ns = [(r @ V(n)).normalized() for n in ns]
    b.v += vs; b.n += ns; b.c += [col(MAT[mat][0])] * len(vs)
    for f in fs:
        nn = newell([vs[k] for k in f])
        if nn.length < 1e-11: continue
        if nn.dot(sum((ns[k] for k in f), V())) < 0: f = f[::-1]
        b.f.append([o + k for k in f]); b.m.append(mat)
def emit_auto(vs, fs, mat, ang=50):
    """Faces wound outwards; normals averaged by area across edges softer than ang."""
    vs = [V(p) for p in vs]; N = [newell([vs[k] for k in f]) for f in fs]; U = [n.normalized() if n.length > 1e-12 else V() for n in N]; at = {}
    key = lambda k: tuple(round(t, 5) for t in vs[k])
    for i, f in enumerate(fs):
        for k in f: at.setdefault(key(k), set()).add(i)
    c = math.cos(math.radians(ang)); ov, on, of, seen = [], [], [], {}
    for i, f in enumerate(fs):
        if N[i].length < 1e-12: continue
        q = []
        for k in f:
            n = sum((N[j] for j in at[key(k)] if U[j].dot(U[i]) >= c), V()).normalized(); kk = (key(k), tuple(round(t, 3) for t in n))
            if kk not in seen: seen[kk] = len(ov); ov.append(vs[k]); on.append(n)
            q.append(seen[kk])
        q = [a for a, b in zip(q, q[1:] + q[:1]) if a != b]
        if len(q) > 2: of.append(q)
    emit(ov, on, of, mat)
def outline(P, seg=None):
    """Polygon [(u, v, radius)] -> points with their outward normals, corners rounded."""
    seg = seg or (6 if HI else 2); P = [(p + (0,))[:3] for p in P]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) < 0: P.reverse()
    out = []; n = len(P)
    for i, (x, y, r) in enumerate(P):
        p = V((x, y)); a = (V(P[i - 1][:2]) - p); b = (V(P[(i + 1) % n][:2]) - p); la, lb = a.length, b.length; a.normalize(); b.normalize()
        n0, n1 = V((-a.y, a.x)), V((b.y, -b.x)); s = 1 if a.cross(b) < 0 else -1; m = (n0 + n1) / max(.2, 1 + n0.dot(n1))
        if r <= 0: out.append((p, m)); continue
        half = a.angle(b) / 2; t = min(r / math.tan(half), la * .49, lb * .49); r = t * math.tan(half); ce = p + a * t - n0 * r * s; an = n0.angle(n1); k = max(1, round(seg * an / 1.57 + .3))
        for j in range(k + 1):
            u = j / k; d = (n0 * math.sin((1 - u) * an) + n1 * math.sin(u * an)) / math.sin(an) if an > 1e-4 else n0; out.append((ce + d * r * s, d))
    return out
PL = {'x': lambda u, v, h: (h, v, u), 'y': lambda u, v, h: (u, h, v), 'z': lambda u, v, h: (u, v, h)}
def prism(P, ax, a, b, mat, bev=.008, ends=(1, 1), ang=50, seg=None):
    """Outline pushed along an axis from a to b, bevelled at both ends. x: P in (z, y); y: P in (x, z); z: P in (x, y)."""
    q = outline(P, seg); f = PL[ax]; n = len(q); bev = min(bev, (b - a) * .45); H = [(a, bev), (a + bev, 0), (b - bev, 0), (b, bev)] if bev else [(a, 0), (b, 0)]
    vs = [f(*(p - m * i), h) for h, i in H for p, m in q]; fs = [[r * n + k, r * n + (k + 1) % n, (r + 1) * n + (k + 1) % n, (r + 1) * n + k] for r in range(len(H) - 1) for k in range(n)]
    if ends[0]: fs.append(list(range(n))[::-1])
    if ends[1]: fs.append([(len(H) - 1) * n + k for k in range(n)])
    if ax != 'z': fs = [g[::-1] for g in fs]
    emit_auto(vs, fs, mat, ang)
def bar(path, w, h, mat, side=(1, 0, 0), bend=.1, c=.012, cap=True):
    """A rectangular tube (w along side, h across) following the points, with rounded elbows."""
    P = [V(p) for p in path]; pts = [P[0]]; n = 6 if HI else 3; s = V(side)
    for a, b, d in zip(P, P[1:], P[2:]):
        d0, d1 = (a - b).normalized(), (d - b).normalized(); t = min(bend, (a - b).length * .49, (d - b).length * .49)
        for k in range(n + 1): u = k / n; pts.append((b + d0 * t) * (1 - u) ** 2 + b * 2 * u * (1 - u) + (b + d1 * t) * u * u)
    pts.append(P[-1]); q = [p for p, _ in outline([(-w / 2, -h / 2, c), (w / 2, -h / 2, c), (w / 2, h / 2, c), (-w / 2, h / 2, c)], 3 if HI else 1)]; k = len(q); vs, fs = [], []
    for i, p in enumerate(pts):
        t0 = (pts[i] - pts[i - 1]).normalized() if i else (pts[1] - p).normalized(); t1 = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else t0; t = (t0 + t1).normalized(); up = t.cross(s).normalized(); g = 1 / max(.5, t.dot(t1)); vs += [p + s * a.x + up * a.y * g for a in q]
    for i in range(len(pts) - 1): fs += [[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for j in range(k)]
    if cap: fs += [list(range(k))[::-1], [(len(pts) - 1) * k + j for j in range(k)]]
    if newell([V(vs[t]) for t in fs[0]]).dot(sum((V(vs[t]) for t in fs[0]), V()) / 4 - (pts[0] + pts[1]) / 2) < 0: fs = [f[::-1] for f in fs]
    emit_auto(vs, fs, mat, 50)
def pillow(w, h, d, mat, x, y, z, r=.05, e=.025, rot=None):
    """A soft block: rounded in plan and over its top and bottom edges."""
    n = 5 if HI else 2; rings = []
    for lo in (1, 0):
        for k in range(n + 1): t = math.pi / 2 * (k / n); t = math.pi / 2 - t if not lo else t; i = e * (1 - (math.sin(t) if lo else math.sin(t))); yy = (-h / 2 + e * (1 - math.cos(t))) if lo else (h / 2 - e * (1 - math.cos(t))); rings.append((i, yy))
    vs, fs = [], []
    for i, yy in rings: vs += [(p.x, yy, p.y) for p, _ in [(a - m * i, m) for a, m in outline([(-w / 2, -d / 2, r), (w / 2, -d / 2, r), (w / 2, d / 2, r), (-w / 2, d / 2, r)])]]
    k = len(vs) // len(rings)
    for i in range(len(rings) - 1): fs += [[i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k] for j in range(k)]
    fs += [list(range(k)), [(len(rings) - 1) * k + j for j in range(k)][::-1]]
    with T(x, y, z, rot): emit_auto(vs, fs, mat, 60)
def text(s, size, mat, at, d, depth=.0008, gap=1.0):
    """Lettering as real geometry, centred at a point on a surface facing d."""
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.space_line = gap; c.resolution_u = 4 if HI else 1
    o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    U, W, D = frame_(d); at = V(at); ys = [v.co.y for v in m.vertices]; my = (min(ys) + max(ys)) / 2
    emit([at + U * v.co.x + W * (v.co.y - my) + D * depth for v in m.vertices], [D] * len(m.vertices), [list(p.vertices) for p in m.polygons], mat)
    bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(m)
def tyre(r, w, x, y, z, mat=RUB, lugs=20, groove=True, ri=None):
    """Solid tyre lying along x: rounded shoulders with cut lugs, centre groove."""
    ri = ri or r * .62; s = lugs * (4 if HI else 2); h = w / 2; g = .012 if groove else 0
    prof = [(ri, -h * .86, 0), (r * .86, -h, 0), (r * .955, -h * .97, 1), (r, -h * .72, 1), (r, -h * .1 - .004, 0)] + ([(r - g, -h * .06, 0), (r - g, h * .06, 0)] if g else []) + [(r, h * .1 + .004, 0), (r, h * .72, 1), (r * .955, h * .97, 1), (r * .86, h, 0), (ri, h * .86, 0)]
    vs, fs = [], []; n = len(prof)
    for k in range(s):
        cut = (k % 4 == 3) if HI else 0
        for rr, xx, l in prof: a = 2 * math.pi * k / s; q = rr - (min(.014, .05 * r) if l and cut else 0); vs.append((x + xx, y + q * math.cos(a), z + q * math.sin(a)))
    for k in range(s): j = (k + 1) % s; fs += [[k * n + i, k * n + i + 1, j * n + i + 1, j * n + i] for i in range(n - 1)]
    emit_auto(vs, [f[::-1] for f in fs], mat, 40)
def box(w, h, d, mat, x, y, z, b=.008, rot=None, skip=''):
    """A box with bevelled edges; flat faces stay flat and the bevels shade round. skip: faces nobody can see, like '-y'."""
    if not HI and (min(w, h, d) < .036 or max(w, h, d) < .32): b = 0           # too small for the bevel to show in the browser version
    hs = (w / 2, h / 2, d / 2); b = min(b, min(hs) * .6); vs, ns, idx, fs = [], [], {}, []
    for ax in range(3):
        for s in (-1, 1):
            for i in (-1, 1):
                for j in (-1, 1):
                    u, v = (ax + 1) % 3, (ax + 2) % 3; p, n, sg = [0] * 3, [0] * 3, [0] * 3
                    p[ax] = s * hs[ax]; p[u] = i * (hs[u] - b); p[v] = j * (hs[v] - b); n[ax] = s; sg[ax], sg[u], sg[v] = s, i, j
                    idx[(ax, tuple(sg))] = len(vs); vs.append(p); ns.append(n)
    sk = {('xyz'.index(t[1]), 1 if t[0] == '+' else -1) for t in skip.split()}
    def at(face, vals):
        sg = [0] * 3
        for a, s in vals: sg[a] = s
        return idx[(face, tuple(sg))]
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for s in (-1, 1):
            if (ax, s) not in sk: fs.append([at(ax, ((ax, s), (u, i), (v, j))) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        if b == 0: continue
        for i in (-1, 1):                              # edges running along ax
            for j in (-1, 1):
                if (u, i) in sk or (v, j) in sk: continue
                fs.append([at(face, ((ax, e), (u, i), (v, j))) for face, e in ((u, -1), (u, 1), (v, 1), (v, -1))])
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1) if b else ():
                if not {(0, i), (1, j), (2, k)} & sk: fs.append([idx[(a, (i, j, k))] for a in range(3)])
    if rot: vs = [rot @ V(p) for p in vs]; ns = [rot @ V(n) for n in ns]
    used = sorted({k for f in fs for k in f}); rm = {k: i for i, k in enumerate(used)}
    emit([(vs[k][0] + x, vs[k][1] + y, vs[k][2] + z) for k in used], [ns[k] for k in used], [[rm[k] for k in f] for f in fs], mat)

DIR = {'+z': ((1, 0, 0), (0, 1, 0), (0, 0, 1)), '-z': ((-1, 0, 0), (0, 1, 0), (0, 0, -1)), '+x': ((0, 0, -1), (0, 1, 0), (1, 0, 0)),
       '-x': ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), '+y': ((1, 0, 0), (0, 0, -1), (0, 1, 0)), '-y': ((1, 0, 0), (0, 0, 1), (0, -1, 0))}
def frame_(d): return tuple(V(t) for t in DIR[d])
def rrect(u0, u1, v0, v1, r, n):
    p = []
    for cu, cv, a0 in ((u1 - r, v0 + r, -90), (u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180)):
        for k in range(n + 1): a = math.radians(a0 + 90 * k / n); p.append(((cu + r * math.cos(a), cv + r * math.sin(a)), (math.cos(a), math.sin(a))))
    return p
def loops(rings, d, at, mat, r=0, n=1, cap=False):
    """Rounded-rectangle rings stacked along direction d. rings: (u0,u1,v0,v1,height[,r]). Each band is shaded flat across."""
    U, W, D = frame_(d); at = V(at)
    if r <= 0:
        pts = [[at + U * u + W * v + D * R[4] for u, v in ((R[1], R[2]), (R[1], R[3]), (R[0], R[3]), (R[0], R[2]))] for R in rings]
    else:
        pts = [[at + U * p[0] + W * p[1] + D * R[4] for p, _ in rrect(*R[:4], R[5] if len(R) > 5 else r, n)] for R in rings]
        dirs = [q for _, q in rrect(*rings[0][:4], r, n)]
    for A, B, Ra, Rb in zip(pts, pts[1:], rings, rings[1:]):
        dh = Rb[4] - Ra[4]; din = ((Rb[0] - Ra[0]) + (Ra[1] - Rb[1])) / 2      # how far the band leans in
        k = len(A)
        if r <= 0:                                     # square corners: each side its own flat face
            for i in range(4):
                j = (i + 1) % 4; emit([A[i], A[j], B[j], B[i]], [[U, W, -U, -W][i] * dh + D * din] * 4, [[0, 1, 2, 3]], mat)
        else:
            ns = [(U * e[0] + W * e[1]) * dh + D * din for e in dirs]
            emit(A + B, ns + ns, [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)], mat)
    if cap: emit(pts[-1], [D] * len(pts[-1]), [list(range(len(pts[-1])))], mat)
def plate(u0, u1, v0, v1, t, mat, d, at, b=.006, r=0, n=2):
    """A raised cover plate lying on a wall: sides, a bevel all round, the face. No back."""
    loops([(u0, u1, v0, v1, 0), (u0, u1, v0, v1, t - b), (u0 + b, u1 - b, v0 + b, v1 - b, t)], d, at, mat, r if HI else 0, n, cap=True)
def ring(u0, u1, v0, v1, w, t, mat, d, at, depth=0, r=.05, n=3, b=.005):
    """A flange frame round an opening (outer size given, w wide), inner wall reaching back by depth."""
    ri = max(r - w, .015)
    loops([(u0, u1, v0, v1, 0), (u0, u1, v0, v1, t - b), (u0 + b, u1 - b, v0 + b, v1 - b, t), (u0 + w - b, u1 - w + b, v0 + w - b, v1 - w + b, t, ri),
           (u0 + w, u1 - w, v0 + w, v1 - w, t - b, ri), (u0 + w, u1 - w, v0 + w, v1 - w, -depth, ri)], d, at, mat, r, n)

AX = {'y': Matrix.Identity(3), 'x': Matrix(((0, 1, 0), (1, 0, 0), (0, 0, -1))), 'z': Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))}
def seg(n): return math.ceil(n * 1.25) if HI else n
def lathe(prof, mat, x, y, z, ax='y', s=16, rot=None, crease=.82):
    """Spin (radius, height) points round an axis; corners sharper than the crease (35 degrees) stay crisp. x, y, z = height 0."""
    s = seg(s); R = rot or AX[ax]; at = V((x, y, z)); segs = []
    prof = [prof[0]] + [q for p, q in zip(prof, prof[1:]) if (abs(p[0] - q[0]) + abs(p[1] - q[1])) > 1e-6]
    for p, q in zip(prof, prof[1:]):
        dr, dh = q[0] - p[0], q[1] - p[1]; l = math.hypot(dr, dh); segs.append((dh / l, -dr / l))
    def nrm(i, side):
        a = segs[i]; j = i + side
        if 0 <= j < len(segs) and a[0] * segs[j][0] + a[1] * segs[j][1] > crease: b = segs[j]; m = (a[0] + b[0], a[1] + b[1]); l = math.hypot(*m); return (m[0] / l, m[1] / l)
        return a
    run = 0
    for i, (p, q) in enumerate(zip(prof, prof[1:])):
        vs, ns, uv, fs = [], [], [], []; l = math.hypot(q[0] - p[0], q[1] - p[1]); rr = max(p[0], q[0])
        for (r, h), nn, vv in ((p, nrm(i, -1), run), (q, nrm(i, 1), run + l)):
            for k in range(s + 1):
                a = 2 * math.pi * k / s; ca, sa = math.cos(a), math.sin(a)
                vs.append(at + R @ V((r * ca, h, r * sa))); ns.append(R @ V((nn[0] * ca, nn[1], nn[0] * sa))); uv.append((a * rr / 1.25, vv / 1.25))
        for k in range(s):
            A, B, C, D = k, k + 1, s + 2 + k, s + 1 + k
            fs.append([A, B, C] if q[0] < 1e-6 else [A, C, D] if p[0] < 1e-6 else [A, B, C, D])
        emit(vs, ns, fs, mat, uv); run += l
def rod(r, l, mat, x, y, z, ax='y', s=12, cap=True, b=None):
    """A cylinder centred on x, y, z."""
    b = min(.006, r * .3) if b is None else b
    p = [(r, -l / 2), (r, l / 2)]
    if cap and not HI: p = [(0, -l / 2), (r, -l / 2), (r, l / 2), (0, l / 2)]
    elif cap: p = [(0, -l / 2), (r - b, -l / 2), (r, -l / 2 + b), (r, l / 2 - b), (r - b, l / 2), (0, l / 2)]
    lathe(p, mat, x, y, z, ax, s)
def pair(R, gap, t, mat, x, y, z, s=14):
    """Two pipe flanges bolted face to face on a pipe along x."""
    if HI:
        for dx in (-gap, gap): flange(R, t, mat, x + dx, y, z, 'x', s)
        bolts_round(x + gap + t / 2, y, z, R * .8, 8, '+x', .009)
    else: flange(R, gap * 2 + t, mat, x, y, z, 'x', s)
def flange(R, t, mat, x, y, z, ax='y', s=16): rod(R, t, mat, x, y, z, ax, s, b=.005)
def tube(path, r, mat, s=10, bend=.12):
    """A pipe through the points with rounded elbows."""
    s = seg(s); P = [V(p) for p in path]; pts = [P[0]]; n = (3 if r < .02 else 5) if HI else 1 if r < .02 else 2
    for a, b, c in zip(P, P[1:], P[2:]):
        d0, d1 = (a - b).normalized(), (c - b).normalized(); t = min(bend, (a - b).length * .49, (c - b).length * .49)
        for k in range(n + 1): u = k / n; pts.append((b + d0 * t) * (1 - u) ** 2 + b * 2 * u * (1 - u) + (b + d1 * t) * u * u)
    pts.append(P[-1]); vs, ns, uv, fs = [], [], [], []; T0 = (pts[1] - pts[0]).normalized()
    N0 = T0.cross(V((0, 1, 0)) if abs(T0.y) < .9 else V((1, 0, 0))).normalized(); run = 0
    for i, p in enumerate(pts):
        t = ((pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])).normalized(); N0 = (N0 - t * N0.dot(t)).normalized(); B0 = t.cross(N0)
        if i: run += (p - pts[i - 1]).length
        for k in range(s + 1):
            a = 2 * math.pi * k / s; d = N0 * math.cos(a) + B0 * math.sin(a); vs.append(p + d * r); ns.append(d); uv.append((a * r / 1.25, run / 1.25))
    for i in range(len(pts) - 1):
        for k in range(s): A = i * (s + 1) + k; fs.append([A, A + 1, A + s + 2, A + s + 1])
    emit(vs, ns, fs, mat, uv)
def bolt(x, y, z, d='+z', r=.013, h=.011, mat=SD):
    U, W, D = frame_(d); at = V((x, y, z))
    if HI: _disc(at, U, W, D, r, h, mat, 6)
    else:                                              # a low button head: six triangles
        q = [U * math.cos(math.pi * k / 3) + W * math.sin(math.pi * k / 3) for k in range(6)]
        emit([at + e * r * 1.15 for e in q] + [at + D * h], [e + D * .5 for e in q] + [D], [[k, (k + 1) % 6, 6] for k in range(6)], mat)
def _disc(at, U, W, D, r, h, mat, n):
    q = [U * math.cos(2 * math.pi * k / n) + W * math.sin(2 * math.pi * k / n) for k in range(n)]
    A = [at + e * r for e in q]; B = [at + e * r + D * h for e in q]
    emit(B, [(D * 1.6 + e) for e in q], [list(range(n))], mat)
    emit(A + B, q + q, [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)], mat)
def quad(p, n, mat, uv=None): emit(p, [n] * 4, [[0, 1, 2, 3]], mat, uv)
def bolts_round(x, y, z, R, k, d, r=.012, a0=0):
    U, W, D = frame_(d)
    for i in range(k): a = a0 + 2 * math.pi * i / k; p = V((x, y, z)) + U * math.cos(a) * R + W * math.sin(a) * R; bolt(*p, d, r)
def line(a, b, step):
    n = max(1, round((b - a) / step)); return [a + (b - a) * i / n for i in range(n + 1)]
FR = AX['z']
# ---------- to Blender ----------
C4 = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
MATS = {}
def material(n):
    if n in MATS: return MATS[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; m.use_backface_culling = True; p = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); I = p.inputs
    def base(c, me, ro): I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = me; I['Roughness'].default_value = ro
    if n in ('MachinePaint', 'RubberPlastic') or (n == 'BrightSteel' and not HI):
        a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; base((1, 1, 1), *{'M': (.1, .42), 'R': (0, .8), 'B': (.8, .3)}[n[0]]); m.node_tree.links.new(a.outputs[0], I['Base Color'])
    else: base(col(MAT[n][0]), MAT[n][1], MAT[n][2])
    if n in GLOW: I['Emission Color'].default_value = (*col(GLOW[n][0]), 1); I['Emission Strength'].default_value = GLOW[n][1]
    MATS[n] = m; return m
def finish(root, at=(0, 0, 0)):
    """Make the Blender objects of the model just built; returns (root object, all objects)."""
    sc = bpy.context.scene; co = bpy.data.collections.new(root); sc.collection.children.link(co); r = bpy.data.objects.new(root, None); co.objects.link(r); objs = {}; sfx = ''
    for b in list(OBJ.values()):
        if not b.f and not any(o.par == b.name for o in OBJ.values()): continue
        iM = b.M.inverted(); r3 = iM.to_3x3(); C3 = C4.to_3x3(); me = bpy.data.meshes.new(b.name)
        me.from_pydata([C3 @ (iM @ p) for p in b.v], [], b.f); nm = [n if HI or not MAT[n][3] else GROUP[MAT[n][3]] for n in b.m]; sl = sorted(set(nm))
        for s in sl: me.materials.append(material(s))
        me.polygons.foreach_set('material_index', [sl.index(n) for n in nm]); me.polygons.foreach_set('use_smooth', [True] * len(b.f))
        if not HI:
            ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
            for i, c in enumerate(b.c): ca.data[i].color = (*c, 1)
        me.normals_split_custom_set_from_vertices([C3 @ (r3 @ n) for n in b.n]); me.update(); o = bpy.data.objects.new(b.name, me); co.objects.link(o); objs[b.name] = (o, b)
    def place(o, M, par):
        PM = objs[par][1].M if par else Matrix.Identity(4); o.parent = objs[par][0] if par else r; o.matrix_local = C4 @ (PM.inverted() @ M) @ C4.inverted()
    for o, b in objs.values(): place(o, b.M, b.par)
    for n, (p, par, rot) in EMPTY.items():
        e = bpy.data.objects.new(n, None); e.empty_display_size = .08; co.objects.link(e); place(e, Matrix.Translation(p) @ (rot or Matrix.Identity(3)).to_4x4(), par)
    r.location = (at[0], -at[2], at[1]); tris = 0
    for o, _ in objs.values(): o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
    print(root, 'triangles', tris, 'objects', len(objs), 'draw calls', sum(len(o.data.materials) for o, _ in objs.values())); return r, [r] + list(co.objects)
def export(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_texcoords=False, export_vertex_color='MATERIAL', export_animations=False)
def unwrap(objs):
    for o in objs:
        if o.type != 'MESH' or not o.data.polygons: continue
        o.data.uv_layers.new(name='UVMap'); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.003); bpy.ops.object.mode_set(mode='OBJECT')
