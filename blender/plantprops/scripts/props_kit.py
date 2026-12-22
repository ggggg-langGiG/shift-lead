# Mesh-building helpers shared by the plant props (same ones the bottle washer was built with), plus materials,
# text signs, GLB export and the high-detail source file. Coordinates are the game's: metres, y up, +z = the front.
import bpy, math, sys, os, json
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
HI = '--hi' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def col(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))   # the game shows its hex colours as linear numbers
# name: (colour, family). Browser version: one vertex-coloured material per family (Paint, Metal, Matte), so 1-3 draw calls a prop
PAINT = {'PaintedSteelBlue': ('#1e5fd8', 'P'), 'RedHandle': ('#e0261b', 'P'), 'PaintedSteelGrey': ('#7c858e', 'P'), 'PaintedSteelWhite': ('#d9dde2', 'P'), 'YellowPaint': ('#f2c200', 'P'),
  'BlackPaint': ('#17191c', 'P'), 'GreenButton': ('#1f9d55', 'P'), 'BlackRubber': ('#23282e', 'R'), 'SafetyYellow': ('#e2ad1c', 'P'), 'ExtinguisherRed': ('#b5231b', 'P'), 'JackRed': ('#a32b20', 'P'),
  'SignRed': ('#940403', 'P'), 'SignGreen': ('#011207', 'P'), 'SignWhite': ('#f4f4ef', 'P'), 'DarkPlastic': ('#25282c', 'R'), 'BlueHandle': ('#2f6fb8', 'P'), 'Bristle': ('#3a3128', 'R'), 'BroomWood': ('#8a6238', 'R'),
  'Hardboard': ('#6b4a2a', 'R'), 'Paper': ('#f2efe6', 'R'), 'InkBlack': ('#222222', 'R'), 'InkBlue': ('#2d4fa3', 'R'), 'InkGrey': ('#8a8a8a', 'R'), 'ClockCream': ('#c9c4b4', 'P'), 'ClockFace': ('#f3efe2', 'R'),
  'RackGrey': ('#5b6168', 'P'), 'TimeCard': ('#efe6cc', 'R'), 'SignBlue': ('#03101c', 'P'), 'BlankPoster': ('#e9e2cc', 'R'), 'HardHatYellow': ('#f4c21a', 'P'), 'StrapWeb': ('#d9d4c4', 'R'),
  'DarkSteel': ('#3a3f45', 'M'), 'GalvanizedSteel': ('#a9afb4', 'M'), 'StainlessSteel': ('#c6cacd', 'M'), 'StainlessSteelDark': ('#8b939b', 'M'), 'Aluminium': ('#cdd2d7', 'M'), 'Brass': ('#c9a23a', 'M'),
  'CigPaper': ('#f2f2ee', 'R'), 'CigFilter': ('#d9822b', 'R'), 'Leaf': ('#7a8f2a', 'R'), 'LeafRib': ('#55661c', 'R'), 'BugBlack': ('#151515', 'P'), 'StrawRed': ('#ff5a5a', 'P'), 'StrawWhite': ('#e8e8e8', 'P'), 'MaskingTape': ('#b8b8b0', 'R'), 'WrapperFoil': ('#e53935', 'M'), 'WrapperStripe': ('#fdd835', 'M')}
FAM = {'P': ('MachinePaint', .1, .42), 'M': ('BareMetal', .72, .36), 'R': ('MatteStuff', 0, .85)}
ST, SD, RUB = 'StainlessSteel', 'StainlessSteelDark', 'BlackRubber'
class Buf:
    def __init__(s, name, org): s.name, s.org, s.v, s.n, s.uv, s.c, s.f, s.m = name, V(org), [], [], [], [], [], []
OBJ, CUR, EMPTY, ASSETS = {}, [''], {}, {}
def obj(name, org=(0, 0, 0), into=None):
    """Start a part. `into`: doesn't move in the game, so the browser version joins it to that part."""
    if into and not HI: name = into
    if name not in OBJ: OBJ[name] = Buf(name, org)
    CUR[0] = name
TILE = 1.25
def tri_uv(p, n):
    a = [abs(t) for t in n]
    if a[1] >= a[0] and a[1] >= a[2]: return p[0] / TILE, p[2] / TILE
    if a[0] > a[2]: return p[2] / TILE, p[1] / TILE
    return p[0] / TILE, p[1] / TILE
XF = [None]                                            # an extra transform on everything emitted (for tilted parts)
def emit(vs, ns, fs, mat, uvs=None):
    b = OBJ[CUR[0]]; o = len(b.v); vs = [V(p) for p in vs]; ns = [V(n) for n in ns]
    if XF[0]: R = XF[0].to_3x3(); vs = [XF[0] @ p for p in vs]; ns = [R @ n for n in ns]
    b.v += vs; b.n += [n.normalized() for n in ns]
    b.uv += uvs or [tri_uv(p, n) for p, n in zip(vs, ns)]
    b.c += [col(PAINT[mat][0]) if mat in PAINT else (1, 1, 1)] * len(vs)
    for f in fs:                                       # wind every face to agree with its normals
        a, d, e = (vs[f[k]] for k in (0, 1, 2)); fn = (d - a).cross(e - a)
        if fn.length < 1e-10 and len(f) > 3: fn = (vs[f[2]] - a).cross(vs[f[3]] - a)
        if fn.dot(sum((ns[k] for k in f), V())) < 0: f = f[::-1]
        b.f.append([o + k for k in f]); b.m.append(mat)

def box(w, h, d, mat, x, y, z, b=.008, rot=None, skip=''):
    """A box with bevelled edges; flat faces stay flat and the bevels shade round. skip: faces nobody can see, like '-y'."""
    if not HI and (min(w, h, d) < .012 or max(w, h, d) < .1): b = 0      # too small for the bevel to show in the browser version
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
    if cap and not HI and r < .03: p = [(0, -l / 2), (r, -l / 2), (r, l / 2), (0, l / 2)]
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
def dhandle(x, y, z, w):
    """A round-bar pull handle standing off the front."""
    tube([(x - w / 2, y, z), (x - w / 2, y, z + .05), (x + w / 2, y, z + .05), (x + w / 2, y, z)], .009, ST, 6, .025)
FR = AX['z']                                           # lathe turned to point out of the front
def latch(x, y, z):
    """A quarter-turn compression latch: round body, black wing."""
    lathe([(.026, 0), (.026, .012), (.02, .018), (0, .018)] if HI else [(.027, 0), (.024, .016), (0, .018)], SD, x, y, z, rot=FR, s=8 if HI else 6)
    box(.014, .062, .02, 'BlackPaint', x, y, z + .024, .004)
def hinge(x, y, z, ax='y', l=.11):
    rod(.012, l, SD, x, y, z + .012, ax, 6, cap=HI, b=.003)
    if HI:
        for t in (-l / 6, l / 6): rod(.0135, .004, 'BlackPaint', x + (t if ax == 'x' else 0), y + (t if ax == 'y' else 0), z + .012, ax, 8, b=.001)
def handwheel(x, y, z, R, r):
    ns, m = (24, 8) if HI else (10, 4); vs, nn, fs = [], [], []
    for a in range(ns):
        A = 2 * math.pi * a / ns
        for b in range(m):
            B = 2 * math.pi * b / m; q = R + r * math.cos(B)
            vs.append((x + q * math.cos(A), y + q * math.sin(A), z + r * math.sin(B))); nn.append((math.cos(B) * math.cos(A), math.cos(B) * math.sin(A), math.sin(B)))
            fs.append([a * m + b, a * m + (b + 1) % m, ((a + 1) % ns) * m + (b + 1) % m, ((a + 1) % ns) * m + b])
    emit(vs, nn, fs, 'RedHandle')
    for a in (0, math.pi / 2): box(R * 2, .012, .008, 'RedHandle', x, y, z, .002, Matrix.Rotation(a + .4, 3, 'Z'))


FONT = next((f for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf') if os.path.exists(f)), None)
CAPH = []
def text(s, size, at, d, mat, lift=.0015, rot=0, maxw=9):
    """Lettering as thin flat shapes on a surface facing d, centred on `at`; size = capital height."""
    if not CAPH: CAPH.append(1); CAPH[0] = cap_height()
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.align_x = 'CENTER'; c.size = size / CAPH[0]; c.resolution_u = 4 if HI else 1; c.space_line = .86
    if FONT: c.font = bpy.data.fonts.load(FONT, check_existing=True)
    o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); bpy.context.view_layer.update()
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); U, W, D = frame_(d); at = V(at)
    if me.vertices:
        xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; m = (min(ys) + max(ys)) / 2; kx = min(1, maxw / (max(xs) - min(xs))); ca, sa = math.cos(rot), math.sin(rot)
        P = [at + U * (v.co.x * kx * ca - (v.co.y - m) * sa) + W * (v.co.x * sa + (v.co.y - m) * ca) + D * lift for v in me.vertices]
        emit(P, [D] * len(P), [list(p.vertices) for p in me.polygons if p.area > 1e-10], mat)
    o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
def cap_height():
    c = bpy.data.curves.new('t', 'FONT'); c.body = 'H'; c.size = 1
    if FONT: c.font = bpy.data.fonts.load(FONT, check_existing=True)
    o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); bpy.context.view_layer.update(); h = o.dimensions.y; bpy.data.objects.remove(o); return h
def rect(u0, u1, v0, v1, d, at, mat, uv=False):
    U, W, D = frame_(d); at = V(at)
    quad([at + U * u + W * v for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], D, mat, [(0, 0), (1, 0), (1, 1), (0, 1)] if uv else None)
def bar(a, b, w, t, mat, bev=.004, up=(0, 1, 0)):
    """A flat bar from point a to point b, w across, t thick."""
    a, b = V(a), V(b); Y = (b - a).normalized(); X = Y.cross(V(up)); X = X.normalized() if X.length > .01 else V((1, 0, 0)); Z = X.cross(Y)
    c = (a + b) / 2; box(w, (b - a).length, t, mat, *c, bev, Matrix((X, Y, Z)).transposed())
def capsule(a, b, r, mat, s=10):
    a, b = V(a), V(b); R = V((0, 1, 0)).rotation_difference(b - a).to_matrix(); l = (b - a).length; e = r * .3
    lathe([(0, 0), (r - e, 0), (r, e), (r, l - e), (r - e, l), (0, l)] if HI or r > .012 else [(0, 0), (r, 0), (r, l), (0, l)], mat, *a, s=s, rot=R)
def caster(x, z, r=.045, w=.03, h=.11, top=SD):
    """A swivel caster: wheel, fork, plate at height h."""
    rod(r, w, RUB, x, r, z, 'x', 14, b=.006); rod(r * .45, w + .004, SD, x, r, z, 'x', 8, b=.002)
    for s in (-1, 1): box(.004, h - r + .008, r * 1.1, top, x + s * (w / 2 + .006), (h + r) / 2 - .008, z, .001)
    box(w + .03, .006, r * 1.6, top, x, h - .003, z, .002); rod(.007, w + .024, SD, x, r, z, 'x', 6)

B = lambda p: (p[0], -p[2], p[1])                      # to Blender (z up)
MATS = {}
def material(name):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); I = p.inputs; m.use_backface_culling = True
    def base(c, me, r): I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = me; I['Roughness'].default_value = r
    fam = next((f for f in FAM.values() if f[0] == name), None)
    if fam: a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; base((1, 1, 1), fam[1], fam[2]); nt.links.new(a.outputs[0], I['Base Color'])
    elif name in PAINT: f = FAM[PAINT[name][1]]; base(col(PAINT[name][0]), f[1], f[2])
    elif name in ('StretchWrap', 'StretchWrapBand'):
        base(col('#e8f0f4'), 0, .18); I['Alpha'].default_value = .26 if name == 'StretchWrap' else .4; m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
    elif name == 'LampRed': base(col('#4a1010'), 0, .4); I['Emission Color'].default_value = (*col('#4a1010'), 1); I['Emission Strength'].default_value = 1
    elif name.startswith('Face'): base(col({'FaceSign': '#011207'}.get(name, '#e9e2cc')), 0, .75)   # the game draws its own picture on these
    MATS[name] = m; return m
def finish(asset, gap):
    """Turn what's been collected into objects under one root; browser: export <asset>.glb, source: stand it beside the others."""
    root = bpy.data.objects.new(asset, None); sc.collection.objects.link(root); objs = []; low, high = V((1e9,) * 3), V((-1e9,) * 3)
    for b in OBJ.values():
        me = bpy.data.meshes.new(b.name); me.from_pydata([B(p - b.org) for p in b.v], [], b.f)
        names = [n if HI or n not in PAINT else FAM[PAINT[n][1]][0] for n in b.m]; slots = sorted(set(names))
        for s in slots: me.materials.append(material(s))
        me.polygons.foreach_set('material_index', [slots.index(n) for n in names]); me.polygons.foreach_set('use_smooth', [True] * len(b.f))
        uv = me.uv_layers.new(name='UVMap')
        for l in me.loops: uv.data[l.index].uv = b.uv[l.vertex_index]
        if not HI and any(n in PAINT for n in b.m):
            ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT'); ca.data.foreach_set('color', [x for c in b.c for x in (*c, 1)])
        me.normals_split_custom_set_from_vertices([B(n) for n in b.n]); me.update()
        o = bpy.data.objects.new(b.name, me); o.location = B(b.org); o.parent = root; sc.collection.objects.link(o); objs.append(o)
        for p in b.v: low = V(map(min, low, p)); high = V(map(max, high, p))
    for n, p in EMPTY.items(): e = bpy.data.objects.new(n, None); e.empty_display_size = .08; e.location = B(p); e.parent = root; sc.collection.objects.link(e)
    tris = 0
    for o in objs: o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
    mats = sorted({m.name for o in objs for m in o.data.materials}); bad = sum(p.area < 1e-10 for o in objs for p in o.data.polygons)
    ASSETS[asset] = dict(size=[round(x, 3) for x in high - low], min=[round(x, 3) for x in low], triangles=tris, materials=mats, objects=[o.name for o in objs], empties=list(EMPTY))
    print(asset, 'tris', tris, 'size', ASSETS[asset]['size'], 'mats', mats, 'zero-area', bad)
    if HI:
        for o in objs:                                 # non-overlapping unwrap (text faces and the picture faces included)
            if any(m.name.startswith('Face') for m in o.data.materials) and len(o.data.polygons) == 1: continue
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
        c = bpy.data.collections.new(asset); sc.collection.children.link(c)
        for o in [root, *root.children]: sc.collection.objects.unlink(o); c.objects.link(o)
        root.location.x = finish.x - low.x; finish.x += high.x - low.x + gap
    else:
        bpy.ops.object.select_all(action='DESELECT'); root.select_set(True)
        for o in root.children: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, asset + '.glb'), export_format='GLB', use_selection=True, export_yup=True, export_vertex_color='MATERIAL', export_texcoords=asset in ('hanging-sign', 'poster-boards'))
        for o in [*root.children, root]: bpy.data.objects.remove(o)
    OBJ.clear(); EMPTY.clear()
finish.x = 0
