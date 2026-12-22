# Shared modelling helpers for the dock parts (same ones as the bottle washer, plus lofts and bevelled extrusions).
# Coordinates are the game's: metres, y = up. --hi = high-detail source (.blend), otherwise the browser version (.glb).
import bpy, math, sys, os
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); HI = '--hi' in sys.argv
def col(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))      # three r128 uses the game's hex colours as linear numbers
# glossy paint / matte things: in the browser version each group is ONE material coloured per vertex
PAINT = {'PaintedSteelWhite': '#e9ecef', 'PaintedSteelGrey': '#5d646b', 'PaintedSteelLight': '#c3c8cc', 'YellowPaint': '#ffc21a', 'BlackPaint': '#17191c', 'ShutterWhite': '#e6e9eb',
         'ShutterGrey': '#aeb4b9', 'RedHandle': '#e0261b', 'RedReflector': '#c01a14', 'WhiteReflector': '#f2f2ee', 'HeadlightGlass': '#eef4fa', 'BlueHose': '#1f5fd0', 'GreenButton': '#1f9d55'}
MATTE = {'BlackRubber': '#1a1b1d', 'BlackPlastic': '#151515', 'TrailerFloorWood': '#7a5a3a', 'TrailerFloorWoodDark': '#6c4e31', 'TrailerLiner': '#d5d3cb', 'DockPlateSteel': '#8d9398',
         'WoodLight': '#b58a56', 'WoodMid': '#a98048', 'WoodDark': '#8f6a38', 'WoodOld': '#7f7058', 'WoodOldDark': '#6d614e', 'NailSteel': '#4a4640'}
OTHER = {'TruckCabPaint': ('#b3261e', .4, .35), 'ChromedSteel': ('#c9cfd4', .9, .2), 'TruckGlass': ('#1b2a36', .6, .1), 'BlackRubberTyre': ('#1a1b1d', 0, .9)}
GLOW = {'LampRed': '#ff2d20', 'LampAmber': '#ff9a1f', 'LampWhite': '#fff4dc'}
ST, SD, RUB = 'ChromedSteel', 'PaintedSteelLight', 'BlackRubber'
class Buf:
    def __init__(s, name, org): s.name, s.org, s.v, s.n, s.f, s.m = name, V(org), [], [], [], []
OBJ, CUR = {}, [None]
def obj(name, org=(0, 0, 0), into=None):
    """Start (or go on with) a part. into: the part it is joined to in the browser version."""
    key = name if HI or not into else into
    if key not in OBJ: OBJ[key] = Buf(key, org)
    CUR[0] = key
def emit(vs, ns, fs, mat, uvs=None):
    b = OBJ[CUR[0]]; o = len(b.v); b.v += [V(p) for p in vs]; b.n += [V(n).normalized() for n in ns]
    for f in fs:                                       # wind every face to agree with its normals
        a = V(vs[f[0]]); fn = sum(((V(vs[f[i]]) - a).cross(V(vs[f[i + 1]]) - a) for i in range(1, len(f) - 1)), V())
        if fn.dot(sum((V(ns[k]) for k in f), V())) < 0: f = f[::-1]
        b.f.append([o + k for k in f]); b.m.append(mat)
def solid(vs, fs, mat, crease=38):
    """Closed shape from corners and faces (wound outward); edges sharper than the crease stay crisp."""
    vs = [V(p) for p in vs]; fn = []
    for f in fs: a = vs[f[0]]; fn.append(sum(((vs[f[i]] - a).cross(vs[f[i + 1]] - a) for i in range(1, len(f) - 1)), V()))
    at = {}; cc = math.cos(math.radians(crease))
    for i, f in enumerate(fs):
        for k in f: at.setdefault(k, []).append(i)
    ov, on, idx, of = [], [], {}, []
    for i, f in enumerate(fs):
        if fn[i].length < 1e-9: continue
        u = fn[i].normalized(); q = []
        for k in f:
            n = sum((fn[j] for j in at[k] if fn[j].length > 1e-9 and fn[j].normalized().dot(u) > cc), V()).normalized(); key = (k, tuple(round(t, 3) for t in n))
            if key not in idx: idx[key] = len(ov); ov.append(vs[k]); on.append(n)
            q.append(idx[key])
        of.append(q)
    emit(ov, on, of, mat)
def fillet(pts, r, n=3):
    """Round the corners of a polygon; r = one radius or one per corner."""
    out = []; N = len(pts)
    if not HI: n = max(1, n - 1)
    for i, p in enumerate(pts):
        q = r[i] if isinstance(r, (list, tuple)) else r
        if q <= 0: out.append(p); continue
        P, A, B = (V((*t, 0)) for t in (p, pts[i - 1], pts[(i + 1) % N])); d0, d1 = (A - P), (B - P); t = min(q, d0.length * .49, d1.length * .49); d0, d1 = P + d0.normalized() * t, P + d1.normalized() * t
        for k in range(n + 1): u = k / n; w = d0 * (1 - u) ** 2 + P * 2 * u * (1 - u) + d1 * u * u; out.append((w.x, w.y))
    return out
TO = {'x': lambda a, b, h: (h, b, a), 'y': lambda a, b, h: (a, h, b), 'z': lambda a, b, h: (a, b, h)}
def ext(pts, h0, h1, mat, ax='x', b=0, crease=38):
    """A flat outline pushed out along an axis, edges bevelled by b. Outline: (z, y) for x, (x, z) for y, (x, y) for z."""
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    if area < 0: pts = pts[::-1]
    N = len(pts); inn = []
    for i in range(N):
        A, P, B = (V((*t, 0)) for t in (pts[i - 1], pts[i], pts[(i + 1) % N])); u, w = (P - A).normalized(), (B - P).normalized(); n0, n1 = V((-u.y, u.x, 0)), V((-w.y, w.x, 0)); m = n0 + n1
        m = m / max(.3, m.length_squared / 2); inn.append((P.x + m.x * b, P.y + m.y * b))
    rings = [(inn, h0), (pts, h0 + b), (pts, h1 - b), (inn, h1)] if b else [(pts, h0), (pts, h1)]
    vs = [TO[ax](*p, h) for R, h in rings for p in R]; k = len(rings); fs = [list(range(N))[::-1], [N * (k - 1) + i for i in range(N)]]
    fs += [[r * N + i, r * N + (i + 1) % N, (r + 1) * N + (i + 1) % N, (r + 1) * N + i] for r in range(k - 1) for i in range(N)]
    if ax != 'z': fs = [f[::-1] for f in fs]
    solid(vs, fs, mat, crease)
def loft(rings, mat, n=4, crease=38, ax='z'):
    """Rounded rectangles (u0, u1, v0, v1, height, r) joined along z (or, ax='x', along x with u = z)."""
    if not HI: n = max(2, n // 2)
    P = [[TO[ax](*p, R[4]) for p, _ in rrect(*R[:4], R[5], n)] for R in rings]; N = len(P[0]); vs = [p for r in P for p in r]; k = len(P)
    fs = [list(range(N))[::-1], [N * (k - 1) + i for i in range(N)]] + [[r * N + i, r * N + (i + 1) % N, (r + 1) * N + (i + 1) % N, (r + 1) * N + i] for r in range(k - 1) for i in range(N)]
    if ax != 'z': fs = [f[::-1] for f in fs]
    solid(vs, fs, mat, crease)
TILE = 1
def box(w, h, d, mat, x, y, z, b=.008, rot=None, skip=''):
    """A box with bevelled edges; flat faces stay flat and the bevels shade round. skip: faces nobody can see, like '-y'."""
    if not HI and (min(w, h, d) < .04 or max(w, h, d) < .3): b = 0           # too small for the bevel to show in the browser version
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
                vs.append(at + R @ V((r * ca, h, r * sa))); ns.append(R @ V((nn[0] * ca, nn[1], nn[0] * sa))); uv.append((a * rr / TILE, vv / TILE))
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
            a = 2 * math.pi * k / s; d = N0 * math.cos(a) + B0 * math.sin(a); vs.append(p + d * r); ns.append(d); uv.append((a * r / TILE, run / TILE))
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
XS = {1: AX['x'], -1: Matrix(((0, -1, 0), (1, 0, 0), (0, 0, 1)))}          # spin axis pointing to +x / -x
# ---------- to Blender (z up: x, -z, y) ----------
B = lambda p: (p[0], -p[2], p[1])
MATS = {}
def material(name):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); I = p.inputs
    def base(c, metal, rough): I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = metal; I['Roughness'].default_value = rough
    if name in ('MachinePaint', 'MattePaint'):
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; base((1, 1, 1), *((.1, .42) if name == 'MachinePaint' else (0, .85))); nt.links.new(a.outputs[0], I['Base Color'])
    elif name in PAINT: base(col(PAINT[name]), .1, .42)
    elif name in MATTE: base(col(MATTE[name]), 0, .85)
    elif name in GLOW: base((0, 0, 0), 0, 1); I['Emission Color'].default_value = (*col(GLOW[name]), 1); I['Emission Strength'].default_value = 1
    else: base(col(OTHER[name][0]), *OTHER[name][1:])
    MATS[name] = m; return m
ALL = []                                               # finished models: (name, root, objects)
def finish(name, empties={}):
    """Turn the parts made since the last finish() into one model: a root empty and its objects."""
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); root = bpy.data.objects.new(name, None); c.objects.link(root); objs = []
    for b in OBJ.values():
        if not b.f: continue
        me = bpy.data.meshes.new(b.name); me.from_pydata([B(p - b.org) for p in b.v], [], b.f)
        grp = [n if HI else 'MachinePaint' if n in PAINT else 'MattePaint' if n in MATTE else n for n in b.m]; slots = sorted(set(grp))
        for s in slots: me.materials.append(material(s))
        me.polygons.foreach_set('material_index', [slots.index(n) for n in grp]); me.polygons.foreach_set('use_smooth', [True] * len(b.f))
        if not HI:
            ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); C = {**PAINT, **MATTE}
            for f, n in zip(me.polygons, b.m):
                for l in f.loop_indices: ca.data[l].color = (*(col(C[n]) if n in C else (1, 1, 1)), 1)
        me.normals_split_custom_set_from_vertices([B(n) for n in b.n]); me.update(); me.calc_loop_triangles()
        o = bpy.data.objects.new(b.name, me); o.location = B(b.org); o.parent = root; c.objects.link(o); objs.append(o)
    for n, p in empties.items(): e = bpy.data.objects.new(n, None); e.empty_display_size = .15; e.location = B(p); e.parent = root; c.objects.link(e)
    OBJ.clear(); ALL.append((name, root, objs))
    print(f"{name}: {sum(len(o.data.loop_triangles) for o in objs)} triangles, {len(objs)} objects, {sum(len(o.data.materials) for o in objs)} draw calls")
def save(out, blend):
    vl = bpy.context.view_layer
    if not HI:
        for name, root, objs in ALL:
            bpy.ops.object.select_all(action='DESELECT')
            for o in [root, *root.children]: o.select_set(True)
            bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + '.glb'), export_format='GLB', use_selection=True, export_yup=True, export_texcoords=False, export_vertex_color='MATERIAL')
        return
    for _, _, objs in ALL:                             # every part unwrapped, nothing overlapping
        for o in objs:
            o.data.uv_layers.new(name='UVMap'); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); vl.objects.active = o
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.scene.unit_settings.system = 'METRIC'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, blend), compress=True)
