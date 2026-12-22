# Modelling helpers (same ones the washer was built with): parts are collected per object and material, then turned
# into Blender objects. Coordinates are the game's: metres, x right, y up, z toward you. HI = high-detail source.
import bpy, math, os
import numpy as np
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
HI = False
sc = None
def col(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))      # three r128 takes hex colours as linear numbers
PAINT = {'PaintedSteelTeal': '#4fa59d', 'PaintedSteelTealDark': '#1c4a46', 'ChamberSteelDark': '#1b2422', 'PaintedSteelGrey': '#7c858e',
         'BlackRubber': '#23282e', 'BlackPaint': '#17191c', 'RedHandle': '#e0261b', 'YellowPaint': '#f2c200', 'PaintedSteelWhite': '#d9dde2',
         'PaintedCartGrey': '#3d4a55', 'StrapPlastic': '#f2f2ee', 'PaperWhite': '#eeeee6', 'PrintGrey': '#8a8f8a', 'GreyPlastic': '#5d6670',
         'BinYellow': '#e2ad1c', 'BinYellowDark': '#9a7412', 'KraftCardboard': '#b88d58', 'KraftEdge': '#8d6838'}
WORN = {'PaintedSteelTeal', 'PaintedSteelTealDark'}                          # these get the scuffed-paint picture
ST, SD, RUB = 'StainlessSteel', 'StainlessSteelDark', 'BlackRubber'
class Buf:
    def __init__(s, name, org): s.name, s.org, s.v, s.n, s.uv, s.c, s.f, s.m = name, V(org), [], [], [], [], [], []
OBJ, CUR, EMPTY = {}, [''], {}
def set_hi(hi):
    global HI; HI = hi
def reset(hi):
    """Empty Blender scene, nothing collected."""
    set_hi(hi); OBJ.clear(); EMPTY.clear(); MATS.clear(); bpy.ops.wm.read_factory_settings(use_empty=True)
def obj(name, org=(0, 0, 0)):
    """Start (or go on with) a separate object with its origin at org."""
    if name not in OBJ: OBJ[name] = Buf(name, org)
    CUR[0] = name
TILE = 1.25                                            # metres per repeat of the brushed-steel picture
def tri_uv(p, n):
    a = [abs(t) for t in n]
    if a[1] >= a[0] and a[1] >= a[2]: return p[0] / TILE, p[2] / TILE
    if a[0] > a[2]: return p[2] / TILE, p[1] / TILE
    return p[0] / TILE, p[1] / TILE
def emit(vs, ns, fs, mat, uvs=None, cols=None):
    b = OBJ[CUR[0]]; o = len(b.v)
    b.v += [V(p) for p in vs]; b.n += [V(n).normalized() for n in ns]
    b.uv += uvs or [tri_uv(p, n) for p, n in zip(vs, ns)]
    b.c += cols or [col(PAINT[mat]) if mat in PAINT else (1, 1, 1)] * len(vs)
    for f in fs:                                       # wind every face to agree with its normals
        a, d, e = (V(vs[f[k]]) for k in (0, 1, 2)); fn = (d - a).cross(e - a)
        if fn.length < 1e-10 and len(f) > 3: fn = (V(vs[f[2]]) - a).cross(V(vs[f[3]]) - a)
        if fn.dot(sum((V(ns[k]) for k in f), V())) < 0: f = f[::-1]
        b.f.append([o + k for k in f]); b.m.append(mat)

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

def torus(at, R, r, mat, M=None, n=10, m=6, sx=1):
    """A ring lying in its own x-y plane (stretched along x by sx), turned by M."""
    if HI: n, m = n * 2, m + 2
    M = M or Matrix.Identity(3); at = V(at); vs, ns, fs = [], [], []
    for i in range(n):
        a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a)
        for j in range(m):
            b = 2 * math.pi * j / m; q = R + r * math.cos(b)
            vs.append(at + M @ V((q * c * sx, q * s, r * math.sin(b)))); ns.append(M @ V((math.cos(b) * c, math.cos(b) * s, math.sin(b))))
            fs.append([i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + (j + 1) % m, i * m + (j + 1) % m])
    emit(vs, ns, fs, mat)
def rx(a): return Matrix.Rotation(a, 3, 'X')
def ry(a): return Matrix.Rotation(a, 3, 'Y')
def rz(a): return Matrix.Rotation(a, 3, 'Z')
def caster(x, z, top, r=.05, w=.035, yaw=0, mat='PaintedSteelGrey'):
    """A swivel caster: plate under y=top, fork, rubber wheel touching the floor."""
    R = ry(yaw); q = R @ V((0, 0, -.022)); A = R @ AX['x']
    box(.1, .012, .09, mat, x, top - .006, z, .003); rod(.022, .02, mat, x, top - .02, z, s=10)
    cy = top - .03; h = cy - r + .012
    box(w + .024, .008, .07, mat, x + q.x * .5, cy, z + q.z * .5, .002, rot=R)
    for s in (-1, 1): o = R @ V((s * (w / 2 + .009), 0, -.012)); box(.005, h, .046, mat, x + o.x, cy - h / 2, z + o.z, .002, rot=R)
    lathe([(0, -w / 2), (r - .008, -w / 2), (r, -w / 2 + .008), (r, w / 2 - .008), (r - .008, w / 2), (0, w / 2)], 'BlackRubber', x + q.x, r, z + q.z, s=14, rot=A)
    lathe([(0, -w / 2 - .016), (.01, -w / 2 - .016), (.01, w / 2 + .016), (0, w / 2 + .016)], SD, x + q.x, r, z + q.z, s=8, rot=A)

# ---------- to Blender (z up: x, -z, y) ----------
B = lambda p: (p[0], -p[2], p[1])
MATS = {}
def image(name, n, f):
    im = bpy.data.images.get(name)
    if not im:
        im = bpy.data.images.new(name, n, n); a = np.ones((n, n, 4), np.float32); a[:, :, :3] = np.clip(f(n, np.random.default_rng(5)), 0, 1)
        im.pixels.foreach_set(a.ravel()); im.update(); im.pack()
    return im
def blur(a, k, ax): return sum(np.roll(a, i, ax) for i in range(-k, k + 1)) / (2 * k + 1)
def brushed(n, r): g = blur(r.random((n, n)), n // 12, 1); g = (g - g.mean()) / g.std(); return np.repeat((.8 + g * .035)[:, :, None], 3, 2)
def worn(n, r):
    """Scuffed paint, nearly white: it multiplies the paint colour. Patches, light scratches, a few rust chips."""
    g = r.random((n, n))
    for k in (n // 24, n // 48): g = blur(blur(g, k, 0), k, 1)
    g = (g - g.mean()) / g.std(); a = np.repeat((.92 + g * .014)[:, :, None], 3, 2); y, x = np.mgrid[:n, :n]
    for _ in range(26):
        cx, cy = r.random(2) * n; q = .6 + r.random() ** 2 * n / 110; d = np.hypot((x - cx + n / 2) % n - n / 2, (y - cy + n / 2) % n - n / 2)
        m = np.clip(q - d + .5, 0, 1)[:, :, None] * (.4 + .4 * r.random()); a = a * (1 - m) + np.array([.95, .42, .28]) * m
    for _ in range(22):
        cx, cy, l, t = r.random() * n, r.random() * n, n * (.03 + .1 * r.random()), (r.random() - .5) * .7
        for i in range(int(l)): a[int(cy + i * math.sin(t)) % n, int(cx + i * math.cos(t)) % n] = 1
    return a
def material(name):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); I = p.inputs
    def base(c, metal, rough): I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = metal; I['Roughness'].default_value = rough
    def tex(im):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
        if HI: um = nt.nodes.new('ShaderNodeUVMap'); um.uv_map = 'Tiling'; nt.links.new(um.outputs[0], t.inputs[0])
        return t.outputs[0]
    def mul(a, b):
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; nt.links.new(a, mx.inputs[6])
        if isinstance(b, tuple): mx.inputs[7].default_value = (*b, 1)
        else: nt.links.new(b, mx.inputs[7])
        nt.links.new(mx.outputs[2], I['Base Color'])
    def vcol(): a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; return a.outputs[0]
    if name in (ST, SD):
        base((1, 1, 1), *((.86, .3) if name == ST else (.82, .38))); t = tex(image('BrushedSteel', 128, brushed))
        mul(t, col('#9aa1a8')) if name == SD else nt.links.new(t, I['Base Color'])
    elif name == 'WornPaint': base((1, 1, 1), .2, .5); mul(tex(image('ScuffedPaint', 512, worn)), vcol())
    elif name == 'MachinePaint': base((1, 1, 1), .1, .45); nt.links.new(vcol(), I['Base Color'])
    elif name == 'CrushedPET': base((1, 1, 1), 0, .22); nt.links.new(vcol(), I['Base Color'])
    elif name == 'GreenButton': base(col('#27c24a'), 0, .4); I['Emission Color'].default_value = (*col('#0b5c1c'), 1); I['Emission Strength'].default_value = 1
    elif name in WORN: base((1, 1, 1), .2, .5); mul(tex(image('ScuffedPaint', 512, worn)), col(PAINT[name]))
    elif name in PAINT: base(col(PAINT[name]), *((0, .75) if name in (RUB, 'KraftCardboard', 'KraftEdge', 'PaperWhite') else (0, .5) if 'Plastic' in name or 'Bin' in name else (.1, .45)))
    MATS[name] = m; return m
def slot(n): return n if HI or n not in PAINT else 'WornPaint' if n in WORN else 'MachinePaint'
def build(rootname):
    """Everything collected so far -> objects under one empty called rootname."""
    sc = bpy.context.scene; root = bpy.data.objects.new(rootname, None); sc.collection.objects.link(root); made = []
    for b in OBJ.values():
        me = bpy.data.meshes.new(b.name); me.from_pydata([B(p - b.org) for p in b.v], [], b.f)
        names = [slot(n) for n in b.m]; slots = sorted(set(names))
        for s in slots: me.materials.append(material(s))
        me.polygons.foreach_set('material_index', [slots.index(n) for n in names]); me.polygons.foreach_set('use_smooth', [True] * len(b.f))
        if HI: me.uv_layers.new(name='UVMap')
        uv = me.uv_layers.new(name='Tiling' if HI else 'UVMap')
        for l in me.loops: uv.data[l.index].uv = b.uv[l.vertex_index]
        if {'MachinePaint', 'WornPaint', 'CrushedPET'} & set(slots):
            ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
            for i, c in enumerate(b.c): ca.data[i].color = (*c, 1)
        me.normals_split_custom_set_from_vertices([B(n) for n in b.n]); me.update()
        o = bpy.data.objects.new(b.name, me); o.location = B(b.org); o.parent = root; sc.collection.objects.link(o); made.append(o)
    for n, p in EMPTY.items():
        e = bpy.data.objects.new(n, None); e.empty_display_size = .1; e.location = B(p); e.parent = root; sc.collection.objects.link(e)
    tris = 0
    for o in made: o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
    bad = sum(p.area < 1e-9 for o in made for p in o.data.polygons)
    print('BUILT', rootname, 'HI' if HI else 'browser', 'tris', tris, 'objects', len(made), 'draw calls', sum(len(o.data.materials) for o in made), 'zero-area', bad)
    if HI:                                             # UV set 1: nothing overlapping; set 2 ('Tiling'): 1.25 m repeats for the pictures
        for o in made:
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
    return root
def export(name):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, name + '.glb'), export_format='GLB', export_yup=True, export_vertex_color='MATERIAL', export_image_format='JPEG', export_jpeg_quality=82)
