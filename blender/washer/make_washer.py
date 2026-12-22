# The bottle washer: one 20 m machine (4 sections of 5 m), built from code.
#   ../v/bin/python make_washer.py          -> washer.glb (browser version, everything static in one mesh)
#   ../v/bin/python make_washer.py --hi     -> washer-source.blend (high detail, separate parts, for Unreal)
# Coordinates in this file are the game's: metres, x = along the flow, y = up, z = toward the walking area (window side);
# origin = floor, middle of the washer. Sections are centred on x = -7.5, -2.5, 2.5, 7.5.
import bpy, math, sys, os
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
HI = '--hi' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
L, WD, H, Y0, Y1 = 5.0, 3.8, 3.4, 1.0, 1.85          # section length, housing depth, housing height, window band
F, TOT = WD / 2, 20.0
SEC = [-7.5, -2.5, 2.5, 7.5]
KIND = ['PreWash', 'ChemicalWash', 'ChemicalRinse', 'OzoneRinse']
def col(h):                                            # the game (three r128) uses its hex colours as linear numbers, so no sRGB conversion here
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
BAND = ['#8fd8e4', '#1f6fd1', '#2aa6b8', '#9b7cff']
PAINT = {'PaintedSteelBlue': '#1e5fd8', 'RedHandle': '#e0261b', 'PaintedSteelGrey': '#7c858e', 'BlackRubber': '#23282e', 'PaintedSteelWhite': '#d9dde2',
         'DarkSightGlass': '#0f3a50', 'YellowPaint': '#f2c200', 'GreenButton': '#1f9d55', 'BlackPaint': '#17191c',
         'BandPreWash': BAND[0], 'BandChemicalWash': BAND[1], 'BandChemicalRinse': BAND[2], 'BandOzoneRinse': BAND[3]}
ST, SD, RUB = 'StainlessSteel', 'StainlessSteelDark', 'BlackRubber'

# ---------- mesh building: parts are collected per object and material, with their own normals ----------
class Buf:
    def __init__(s, name, org): s.name, s.org, s.v, s.n, s.uv, s.c, s.f, s.m = name, V(org), [], [], [], [], [], []
OBJ, CUR = {}, ['Washer_Body']
def obj(name, org=(0, 0, 0), keep=False):
    """Start a part. Kept parts stay separate in the browser GLB (they move or change); the rest join Washer_Body."""
    key = name if (HI or keep) else 'Washer_Body'
    if key not in OBJ: OBJ[key] = Buf(key, org if (HI or keep) else (0, 0, 0))
    CUR[0] = key
TILE = 1.25                                            # metres per repeat of the brushed-steel picture
def tri_uv(p, n):
    a = [abs(t) for t in n]
    if a[1] >= a[0] and a[1] >= a[2]: return p[0] / TILE, p[2] / TILE
    if a[0] > a[2]: return p[2] / TILE, p[1] / TILE
    return p[0] / TILE, p[1] / TILE
def emit(vs, ns, fs, mat, uvs=None):
    k = CUR[0]
    if k == 'Washer_Body' and mat in PAINT:            # painted parts: one mesh coloured per vertex, one draw call
        k = 'Washer_Paint'; OBJ.setdefault(k, Buf(k, (0, 0, 0)))
    b = OBJ[k]; o = len(b.v)
    b.v += [V(p) for p in vs]; b.n += [V(n).normalized() for n in ns]
    b.uv += uvs or [tri_uv(p, n) for p, n in zip(vs, ns)]
    b.c += [col(PAINT[mat]) if mat in PAINT else (1, 1, 1)] * len(vs)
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

# ---------- parts of the machine ----------
WIN = [(-L / 2 + .2, -.6), (-.3, 1.2)]                  # the two window openings of a section (the game's)
PIL = [(-L / 2, -L / 2 + .2), (-.6, -.3), (1.2, L / 2)]
def housing(k, X):
    obj(f'Housing_{KIND[k]}', (X, 0, 0))
    box(L, .15, WD - .2, RUB, X, .075, 0, .01, skip='+x -x -y +y')
    for x in (-1.9, -.6, .6, 1.9):                     # levelling feet under the lower edge
        for z in (F - .06, -F + .06):
            if HI: lathe([(.05, 0), (.05, .02), (.018, .03), (.018, .15)], SD, X + x, 0, z, s=8)
            elif z > 0: lathe([(.05, .0), (.03, .03), (.02, .15)], SD, X + x, 0, z, s=6)
    box(L, Y0 - .15, WD, ST, X, (.15 + Y0) / 2, 0, .012, skip='+x -x')
    box(L, H - Y1, WD, ST, X, (Y1 + H) / 2, 0, .015, skip='+x -x -y')
    a, b = X - L / 2, X + L / 2
    quad([(a, Y1, -F), (b, Y1, -F), (b, Y1, F), (a, Y1, F)], (0, -1, 0), SD)
    quad([(a, Y0, -F + .15), (b, Y0, -F + .15), (b, Y1, -F + .15), (a, Y1, -F + .15)], (0, 0, 1), ST)
    quad([(a, Y0, -F), (b, Y0, -F), (b, Y1, -F), (a, Y1, -F)], (0, 0, -1), ST)
    for x in (-1.25, 0, 1.25): box(.05, Y1 - Y0, .03, ST, X + x, (Y0 + Y1) / 2, -F + .165, .006, skip='-y +y -z')  # stiffeners on the inside back wall
    for a, b in PIL: box(b - a, Y1 - Y0, .15, ST, X + (a + b) / 2, (Y0 + Y1) / 2, F - .075, .004, skip='-y +y')

def windows(k, X):
    for j, (a, b) in enumerate(WIN):
        obj(f'WindowFrame_{KIND[k]}_{j + 1}', (X + (a + b) / 2, (Y0 + Y1) / 2, F))
        w = .045; c = (X, 0, F); v0, v1 = Y0 - .012, Y1 + .012
        ring(a - w, b + w, v0, v1, w, .03, ST, '+z', c, r=.075, n=3 if HI else 2)
        if HI: ring(a - .002, b + .002, v0 + w - .002, v1 - w + .002, .014, .012, RUB, '+z', c, depth=.08, r=.032, n=3, b=.003)
        else: loops([(a - .002, b + .002, v0 + w - .002, v1 - w + .002, .012), (a + .012, b - .012, v0 + w + .012, v1 - w - .012, .012, .02), (a + .012, b - .012, v0 + w + .012, v1 - w - .012, -.08, .02)], '+z', c, RUB, .032, 2)
        for x in line(a + .06, b - .06, .3 if HI else .42):
            for v in (v0 + w / 2, v1 - w / 2): bolt(X + x, v, F + .029, r=.011)
        for x in (a - w / 2, b + w / 2):
            for v in ((v0 + v1) / 2 - .18, (v0 + v1) / 2 + .18): bolt(X + x, v, F + .029, r=.011)
        obj('WindowGlass', keep=True)
        z = F - .072; quad([(X + a, Y0, z), (X + b, Y0, z), (X + b, Y1, z), (X + a, Y1, z)], (0, 0, 1), 'WindowGlass')

def front(k, X):
    nm = KIND[k]
    for j, (a, b, sg) in enumerate(((-2.3, -.52, -1.4), (-.44, 1.24, .4), (1.32, 2.36, None))):
        obj(f'LowerDoor_{nm}_{j + 1}', (X + a, .56, F))
        plate(a, b, .185, .93, .016, ST, '+z', (X, 0, F), .006, .02, 2)
        if HI: ring(a + .05, b - .05, .235, .88, .012, .004, ST, '+z', (X, 0, F + .016), r=.02, n=2, b=.002)   # pressed stiffening rib
        for y in (.34, .8): hinge(X + a - .004, y, F + .008)
        for y in (.42, .8) if HI else (.72,): latch(X + b - .07, y, F + .016)
        if sg is not None:                             # round sight glass
            obj(f'SightGlass_{nm}_{j + 1}', (X + sg, .6, F))
            lathe([(.142, .0), (.142, .022), (.135, .03), (.1, .03), (.092, .014)] if HI else [(.142, 0), (.135, .022), (.117, .032), (.099, .024), (.092, .006)], ST, X + sg, .6, F + .015, rot=FR, s=16, crease=.82 if HI else .6)
            lathe([(.094, 0), (0, .009)], 'DarkSightGlass', X + sg, .6, F + .027, rot=FR, s=14)
            if HI: bolts_round(X + sg, .6, F + .045, .118, 12, '+z', .009)
        else:                                          # louvred vent
            for i in range(9 if HI else 5): box(.56, .018, .02, SD, X + 1.8, .45 + i * (.3 / (8 if HI else 4)), F + .02, .005, Matrix.Rotation(.5, 3, 'X'), skip='-z')
    obj(f'DripLedge_{nm}', (X, .96, F))
    box(L - .13, .014, .06, ST, X, .957, F + .03, .004, skip='-z'); box(L - .13, .03, .01, ST, X, .967, F + .06, .003)
    for j, (a, b) in enumerate(((-2.36, -.86), (-.8, .7), (.76, 2.36))):
        obj(f'UpperHatch_{nm}_{j + 1}', (X + (a + b) / 2, 2.9, F))
        plate(a, b, 1.98, 2.9, .02, ST, '+z', (X, 0, F), .008, .03, 2)
        loops([(a + .11, b - .11, 2.1, 2.78, .0), (a + .13, b - .13, 2.12, 2.76, .009)], '+z', (X, 0, F + .02), ST, .03 if HI else 0, 2, cap=True)   # pressed centre
        for x in (a + .3, b - .3): hinge(X + x, 2.908, F + .008, 'x', .16)
        dhandle(X + (a + b) / 2, 2.05, F + .02, .3)
        for x in (a + .16, b - .16): latch(X + x, 2.045, F + .02)
    obj(f'ColourBand_{nm}', (X, H - .35, F))
    for s, d in ((1, '+z'), (-1, '-z')): plate(-L / 2 + .15, L / 2 - .15, H - .41, H - .29, .016, 'Band' + nm, d, (X, 0, s * F), .004)
    obj(f'TopTrim_{nm}', (X, H, F))
    for s in (1, -1):
        box(L - .13, .06, .03, ST, X, H - .05, s * (F + .012), .006, skip='-x +x')
        for x in line(-L / 2 + .3, L / 2 - .3, .55 if HI else 1.1) if HI or s > 0 else (): bolt(X + x, H - .05, s * (F + .026), '+z' if s > 0 else '-z', .011)
    obj(f'CableTrunk_{nm}', (X, 1.918, F))
    box(L - .13, .05, .045, SD, X, 1.918, F + .0225, .006, skip='-z -x +x')
    for x in (-.45, 1.335):                            # lockout switches with red handles
        obj(f'LockoutSwitch_{nm}_{"A" if x < 0 else "B"}', (X + x, 1.45, F))
        box(.13, .18, .075, 'PaintedSteelGrey', X + x, 1.45, F + .0375, .01, skip='-z')
        if HI:
            for sx in (-1, 1):
                for sy in (-1, 1): bolt(X + x + sx * .05, 1.45 + sy * .075, F + .075, r=.006, h=.004)
        lathe([(.042, 0), (.042, .01), (.036, .014), (0, .014)] if HI else [(.042, 0), (.038, .013), (0, .014)], 'YellowPaint', X + x, 1.45, F + .075, rot=FR, s=12)
        box(.03, .11, .026, 'RedHandle', X + x, 1.45, F + .1, .007, Matrix.Rotation(.6, 3, 'Z'))
        tube([(X + x, 1.54, F + .03), (X + x, 1.9, F + .03)], .011, SD, 6)

def front_pipe():
    obj('FrontPipe', (0, .3, F + .12))
    rod(.045, TOT, ST, 0, .3, F + .12, 'x', 12)
    for X in SEC:
        for x in (-1.9, .0, 1.35) if HI else (-1.3, .8):
            box(.035, .12, .02, SD, X + x, .3, F + .02, .004, skip='-z'); box(.03, .025, .12, SD, X + x, .245, F + .07, .004)
            rod(.053, .03, SD, X + x, .3, F + .12, 'x', 8, b=.004)
        pair(.075, .013, .022, ST, X - L / 2 + .3, .3, F + .12)

def rib(x, i):
    """The bolted flange pair where two sections meet; open in the window band so the inside runs straight through."""
    obj(f'SectionJoint_{i}', (x, 0, 0))
    for s in (1, -1):
        for dx in (-.033, .033):
            box(.052, H - .08, .16, ST, x + dx, (H + .12) / 2, s * (F - .048), .007, skip='-y')
            if s > 0 or HI:
                for y in line(.35, H - .2, .45 if HI else .8): bolt(x + dx, y, s * (F + .031), '+z' if s > 0 else '-z', r=.012)
    for dx in (-.033, .033): box(.052, .05, WD - .1, ST, x + dx, H + .012, 0, .007, skip='-y -z +z')
    n = 24 if HI else 8                               # short rubber splash strips from the ceiling, above the bottles
    for j in range(n): z = -1.7 + 3.4 * (j + .5) / n; box(.008, .19, 3.4 / n - .012, RUB, x, 1.757, z, .002, skip='+y')

def end(sx):
    nm = 'Infeed' if sx < 0 else 'Outfeed'; d, di = ('-x', '+x') if sx < 0 else ('+x', '-x'); x = sx * TOT / 2; xf = x + sx * .08; c = (xf, 0, 0)
    obj(f'EndWall_{nm}', (x, 0, 0))
    W2 = F + .04; top = H + .03; o = .014
    loops([(-W2, W2, .15, top, -.16), (-W2, W2, .15, top, -o), (-W2 + o, W2 - o, .15 + o, top - o, 0)], d, c, ST)
    for h_, dd in ((0, d), (-.16, di)):                # the wall itself, outside and inside, with the doorway cut out
        U, W, D = frame_(d); at = V(c) + D * h_; nn = frame_(dd)[2]; i = o if h_ == 0 else 0
        A = [(-W2 + i, .15 + i), (W2 - i, .15 + i), (W2 - i, top - i), (-W2 + i, top - i)]; B = [(-.4, .95), (.4, .95), (.4, 1.85), (-.4, 1.85)]
        for q in range(4):
            r = (q + 1) % 4; quad([at + U * p[0] + W * p[1] for p in (A[q], A[r], B[r], B[q])], nn, ST)
    def bb(u, v, t=.014, r=.012): p = V(c) + U * u + W * v + D * t; bolt(*p, d, r)
    for z in (-1.45, 1.45):
        plate(z - .36, z + .36, .32, 2.95, .014, ST, d, c, .006, .03, 2)
        for u in (-.31, .31):
            for v in line(.4, 2.87, .4 if HI else .82): bb(z + u, v)
    plate(-.75, .75, .3, .8, .014, ST, d, c, .006, .03, 2); plate(-.95, .95, 2.12, 2.95, .014, ST, d, c, .006, .03, 2)
    for u in line(-.88, .88, .44):
        for v in (2.18, 2.89): bb(u, v)
    for u in line(-.68, .68, .45):
        for v in (.36, .74): bb(u, v)
    obj(f'Doorway_{nm}', (xf, 1.4, 0))
    ring(-.5, .5, .85, 1.95, .1, .035, ST, d, c, depth=.17, r=.12, n=3)
    for u in line(-.36, .36, .24):
        for v in (.9, 1.9): bb(u, v, .034)
    for u in (-.45, .45):
        for v in (1.1, 1.4, 1.7): bb(u, v, .034)
    n = 10 if HI else 6                                # short strips in the doorway, above the bottles
    for j in range(n): z = -.4 + .8 * (j + .5) / n; box(.006, .21, .8 / n - .01, RUB, x + sx * .06, 1.745, z, .002, skip='+y')

def inside():
    """Everything seen through the windows: header pipes the lances slide in, the light, the bed's edges. Bottles, lances and spray are the game's."""
    zc = [(j - 5.5) * .29 for j in range(12)]
    obj('SprayHeaders', (0, 1.8, 0))
    for z in zc: rod(.02, TOT - .2, ST, 0, 1.8, z, 'x', 8 if z > .8 else 5, cap=False)
    for r in range(21):
        for j, z in enumerate(zc):
            if HI and j > 3: lathe([(.026, .03), (.026, -.045), (.017, -.06)], SD, -10 + (r + .5) * 20 / 21, 1.8, z, s=6)
            elif j > 8: lathe([(.027, 0), (.02, -.06)], SD, -10 + (r + .5) * 20 / 21, 1.8, z, s=6)
    for X in SEC:
        for x in (-1.25, 1.25): box(.05, .03, WD - .32, SD, X + x, 1.835, 0, .004, skip='+y -z +z')
    obj('InteriorLight', (0, Y1, -.25))
    for X in SEC: box(L - .3, .024, .3, 'InteriorLight', X, Y1 - .012, -.25, .004, skip='+y')
    obj('BedRails', (0, 1, 0))
    for s in (1, -1): box(TOT - .16, .07, .03, ST, 0, 1.03, s * 1.765, .006, skip='-y -x +x')
    obj('ChainBed', (0, 1.02, 0), keep=True)
    w = (WD - .4) / 2; y = 1.02
    # one flat strip; u runs 0..1 per section, so the game's scrolling chain picture (chainMat) fits as it is
    for X in SEC: quad([(X - L / 2, y, w), (X + L / 2, y, w), (X + L / 2, y, -w), (X - L / 2, y, -w)], (0, 1, 0), 'ChainBelt', [(0, 0), (1, 0), (1, 1), (0, 1)])

def deck(k, X):
    nm = KIND[k]; D2 = (WD - .6) / 2
    obj(f'RoofPlenum_{nm}', (X, H, 0))
    box(L, .5, WD - .6, SD, X, H + .25, 0, .02, skip=('-y' if k in (0, 3) else '+x -x -y') + (' +x' if k == 0 else ' -x' if k == 3 else ''))
    for s, d in ((1, '+z'), (-1, '-z')):
        for a, b in ((-2.4, -.84), (-.78, .78), (.84, 2.4)) if HI or s > 0 else (): plate(a, b, H + .07, H + .43, .012, SD, d, (X, 0, s * D2), .005)
    if k < 3: box(.1, .03, WD - .56, ST, X + L / 2, H + .505, 0, .008, skip='-y')
    if k < 3:                                          # roof hatch, clear of the tanks and pipes
        lx = -1.5 if k < 2 else 1.55
        obj(f'RoofHatch_{nm}', (X + lx, H + .5, -.3)); plate(lx - .42, lx + .42, -.42, .42, .05, ST, '+y', (X, H + .5, -.3), .012, .05, 3)
        tube([(X + lx - .12, H + .55, .02), (X + lx - .12, H + .6, .02), (X + lx + .12, H + .6, .02), (X + lx + .12, H + .55, .02)], .009, SD, 6, .025)
        for x in (-.3, .3): hinge(X + lx + x, H + .52, -.735, 'x', .12)
    obj(f'StackLightPole_{nm}', (X - L / 2 + .4, H + .5, -F + .4))
    rod(.035, .45, RUB, X - L / 2 + .4, H + .72, -F + .4, s=8); flange(.075, .02, SD, X - L / 2 + .4, H + .51, -F + .4, s=8)

def roof_pipe():
    y, z = H + .7, F - .7
    obj('RoofPipe', (0, y, z))
    lathe([(0, -10.06), (.07, -10.05), (.11, -10.02), (.12, -9.96), (.12, 9.96), (.11, 10.02), (.07, 10.05), (0, 10.06)], ST, 0, y, z, 'x', 14)
    for X in SEC:
        for x in (-2.0, 2.0):
            box(.05, .1, .3, SD, X + x, H + .545, z, .008, skip='-y'); rod(.13, .045, SD, X + x, y, z, 'x', 14, b=.005)
        pair(.185, .018, .03, ST, X + .9, y, z, 14)
        vx = X + 1.35                                  # drop into the machine with a red hand valve
        tube([(vx, y, z), (vx, y, z + .22), (vx, H + .5, z + .22)], .05, ST, 8, .1)
        flange(.085, .025, ST, vx, H + .515, z + .22, s=10)
        box(.1, .09, .1, SD, vx, y - .1, z + .22, .02); rod(.012, .09, ST, vx, y - .1, z + .305, 'z', 5, cap=HI)
        handwheel(vx, y - .1, z + .345, .065, .009)

def tank(k, X):
    nm = KIND[k]; chem = k in (1, 2); r, hh, x = (.75, 3.0, X) if chem else (.65, 1.2, X + (-.9 if k == 3 else 0)); y, z = H + .5, -.3
    obj(f'Tank_{nm}', (x, y, z)); bead = lambda h: [(r, h - .012), (r + .006, h - .005), (r + .006, h + .005), (r, h + .012)] if HI else [(r, h - .01), (r + .01, h), (r, h + .01)]
    dome = r if chem else .16; n = 10 if HI else 4
    p = [(r + .05, 0), (r + .05, .025), (r + .012, .03), (r + .012, .09), (r, .095)] if HI else [(r + .05, 0), (r + .05, .025), (r, .03)]
    for h in ((.98, 1.72) if chem and HI else (1.35,) if chem else (.36,)): p += bead(h)
    p += [(r, hh)] + [(r * math.cos(t), hh + dome * math.sin(t)) for t in (math.pi / 2 * i / n for i in range(1, n))]
    lathe(p + [(0, hh + dome)], ST, x, y, z, s=24 if chem or HI else 20)
    top = y + hh + dome - .03; lathe([(.17, 0), (.17, .1), (.21, .1), (.21, .125), (.2, .135), (.05, .15), (0, .15)] if HI else [(.17, 0), (.17, .1), (.21, .1), (.21, .13), (0, .15)], ST, x, top, z, s=12)   # neck and lid
    if HI: bolts_round(x, top + .13, z, .19, 8, '+y', .01)
    a = math.radians(215); R = r + .13; ca, sa = math.cos(a), math.sin(a); px, pz = x + R * ca, z + R * sa; ty = y + hh - .25   # fill line down the back into the roof
    tube([(x + (r - .05) * ca, ty, z + (r - .05) * sa), (px, ty, pz), (px, y, pz)], .04, ST, 6, .1); flange(.075, .02, ST, px, y + .01, pz, s=8)
    if not chem:
        lathe([(r, -.11), (r + .012, -.11), (r + .012, .11), (r, .11)], 'Band' + nm, x, y + hh * .6, z, s=24); return
    obj(f'LevelRings_{nm}', (x, y, z), keep=True)
    for c, w in ((hh * .86, .3), (hh * .18, .16)): lathe([(r - .002, c - w / 2), (r + .012, c - w / 2), (r + .012, c + w / 2), (r - .002, c + w / 2)], 'LevelLight', x, y, z, s=24)
    gz, gy, gh = z + r + .07, H + .75, hh - .5
    obj(f'LevelFill_{nm}', (x, gy, gz), keep=True); lathe([(0, 0), (.05, 0), (.05, gh), (0, gh)], 'LevelLight', x, gy, gz, s=12)
    obj('WindowGlass', keep=True); lathe([(.07, 0), (.07, gh)], 'WindowGlass', x, gy, gz, s=14)
    obj(f'SightTubeMount_{nm}', (x, gy, gz))
    for yy, s in ((gy, -1), (gy + gh, 1)): rod(.09, .06, SD, x, yy + s * .02, gz, s=10); box(.07, .05, .12, SD, x, yy + s * .02, gz - .1, .006)
    for sx in (-1, 1): rod(.008, gh, ST, x + sx * .083, gy + gh / 2, gz + .03, s=6, cap=False)
    for f in ((.25, .5, .75) if HI else (1 / 3, 2 / 3)): lathe([(.078, -.012), (.084, -.012), (.084, .012), (.078, .012)], SD, x, gy + gh * f, gz, s=10)

def ozone_cabinet(X):
    x, y, z = X + 1.2, H + 1.0, -.3
    obj('OzoneGenerator', (x, H + .5, z))
    box(1.1, .92, 1.0, SD, x, y + .04, z, .02); box(1.0, .08, .9, RUB, x, H + .54, z, .004, skip='+y -y')
    for a, b in ((-.52, -.015), (.015, .52)): plate(a, b, H + .62, H + 1.45, .014, SD, '+z', (x, 0, z + .5), .006, .012, 2)
    for i in range(10 if HI else 6): box(.34, .014, .014, RUB, x - .27, H + .74 + i * (.2 / (9 if HI else 5)), z + .518, .003, skip='-z')
    latch(x + .07, H + 1.05, z + .514); latch(x - .07, H + 1.05, z + .514)
    for i in range(6 if HI else 0): box(.5, .02, .012, RUB, x, H + .8 + i * .06, z - .505, .003, skip='+z')
    tx = X - .9 + .35
    tube([(x - .3, H + 1.48, z), (x - .3, H + 2.02, z), (tx, H + 2.02, z), (tx, H + 1.7, z)], .035, ST, 8, .1); flange(.06, .02, ST, x - .3, H + 1.51, z, s=10)

def back(k, X):
    nm = KIND[k]; B = -F
    for j, (a, b) in enumerate(((-2.36, -.86), (-.8, .7), (.76, 2.36))):
        obj(f'BackPanel_{nm}_{j + 1}', (X + (a + b) / 2, 1.4, B))
        for v0, v1 in ((.22, 1.2), (1.4, 2.5)) if not HI else ((.22, 1.2), (1.4, 1.9), (1.98, 2.5)): plate(-b, -a, v0, v1, .014, ST, '-z', (X, 0, B), .006, .03, 2)
    obj(f'PumpSkid_{nm}', (X - .85, 0, B - .5)); z = B - .5
    box(1.2, .08, .65, ST, X - .85, .04, z, .01, skip='-y')
    lathe([(0, -.26), (.13, -.26), (.17, -.235), (.18, -.2), (.18, -.12), (.165, -.115), (.165, .2), (.18, .205), (.18, .25), (.07, .27), (.03, .28), (.03, .36)] if HI else [(0, -.26), (.13, -.26), (.18, -.22), (.18, -.12), (.165, -.115), (.165, .24), (.03, .27), (.03, .36)], 'PaintedSteelBlue', X - 1.1, .32, z, 'x', 10)
    nf = 20 if HI else 0
    for i in range(nf):                                # cooling fins on the motor
        a = 2 * math.pi * i / nf; box(.3, .03, .008, 'PaintedSteelBlue', X - 1.06, .32 + .172 * math.sin(a), z + .172 * math.cos(a), .002, Matrix.Rotation(-(a - math.pi / 2), 3, 'X'), skip='-x +x -y')
    for x in (-1.26, -.94): box(.06, .12, .3, 'PaintedSteelBlue', X + x, .13, z, .008, skip='-y')
    box(.14, .09, .12, 'PaintedSteelGrey', X - 1.05, .53, z, .01, skip='-y')
    lathe([(.05, -.12), (.16, -.1), (.22, -.06), (.22, .06), (.16, .09), (.09, .095), (.09, .14), (.12, .14), (.12, .17), (0, .17)] if HI else [(.05, -.12), (.22, -.06), (.22, .06), (.12, .1), (.12, .17), (0, .17)], ST, X - .72, .32, z, 'x', 10)
    if HI: bolts_round(X - .55, .32, z, .1, 6, '+x', .01)
    box(.12, .1, .24, SD, X - .72, .11, z, .01, skip='-y')
    tube([(X - .72, .45, z), (X - .72, 1.1, z), (X - .72, 1.1, B)], .05, ST, 8, .14); flange(.09, .03, ST, X - .72, .62, z, s=10); flange(.09, .025, ST, X - .72, 1.1, B - .02, 'z', 10)
    obj(f'RiserPipe_{nm}', (X - 1.6, 1.3, B - .12)); rod(.05, 1.3, ST, X - 1.6, 1.95, B - .12, s=10, cap=False)
    if k in (0, 2):
        x, z = X + 1.3, B - .62; obj(f'FilterTank_{nm}', (x, 0, z)); n = 8 if HI else 4; r = .33
        p = [(0, .3), (.2, .33), (r - .03, .38), (r, .44), (r, 1.2), (r + .025, 1.2), (r + .025, 1.26), (r, 1.26), (r, 1.62)] if HI else [(0, .3), (.22, .33), (r, .44), (r, 1.2), (r + .025, 1.2), (r + .025, 1.26), (r, 1.27), (r, 1.62)] + [(r * math.cos(t), 1.62 + r * math.sin(t)) for t in (math.pi / 2 * i / n for i in range(1, n))] + [(0, 1.62 + r)]
        lathe(p, ST, x, 0, z, s=12)
        for j in range(3):
            a = j * 2.1; q, w = x + math.cos(a) * .28, z + math.sin(a) * .28; box(.05, .5, .05, ST, q, .25, w, .008, skip='-y'); flange(.05, .015, SD, q, .008, w, s=8)
        if HI: bolts_round(x, 1.26, z, r + .012, 12, '+y', .01)
        tube([(x, 1.9, z), (x, 2.12, z), (x, 2.12, B)], .035, ST, 6, .1); tube([(x, .34, z), (x, .2, z), (x - .9, .2, z)], .035, ST, 6, .1)
def back_pipes():
    for y in (2.6, 1.3):
        obj(f'BackPipe_{"Upper" if y > 2 else "Lower"}', (0, y, -F - .12)); rod(.06, TOT, ST, 0, y, -F - .12, 'x', 8)
        for X in SEC:
            for x in (-2.2, 0, 2.0) if HI else (-2.2, 0): box(.04, .14, .06, SD, X + x, y, -F - .03, .005, skip='+z'); rod(.068, .035, SD, X + x, y, -F - .12, 'x', 8, b=.004)
            pair(.1, .014, .024, ST, X + .5, y, -F - .12, 10)
    obj('OverheadPipeCollars', (0, H, -1.25))           # where the hall's overhead pipes (plant.js buildPipes) meet the machine
    lathe([(.33, 0), (.33, .03), (.32, .036), (.25, .036), (.25, .09), (.24, .095)], ST, 9.0, H + .5, -1.25, s=16); bolts_round(9.0, H + .536, -1.25, .29, 8, '+y', .013)
    lathe([(0, -.55), (.1, -.54), (.17, -.48), (.2, -.4), (.2, .5), (.27, .5), (.27, .54), (.2, .54)] if HI else [(0, -.55), (.17, -.48), (.2, -.4), (.2, .5), (.27, .5), (.27, .54), (.2, .54)], ST, 9.0, H, -1.85, s=14)
    for x in (-2.5, 2.5): flange(.12, .03, ST, x, H + .515, -1.25, s=14); bolts_round(x, H + .53, -1.25, .095, 6, '+y', .01) if HI else None

def control_panel(X):
    x = X + L / 2 - .65; obj('ControlPanel', (x, 1.35, F))
    box(.8, 1.0, .235, ST, x, 1.35, F + .1175, .012, skip='-z')
    plate(-.385, .385, -.485, .485, .012, ST, '+z', (x, 1.35, F + .235), .005, .015, 2)
    ring(-.345, .345, -.23, .23, .032, .011, 'BlackPaint', '+z', (x, 1.5, F + .247), r=.04, n=2, b=.004)   # bezel round the game's screen
    for i, m in enumerate(('GreenButton', 'BlackPaint', 'BlackPaint')):
        bx = x - .2 + i * .12
        lathe([(.028, 0), (.028, .008), (.022, .01), (.018, .01)], ST, bx, 1.1, F + .247, rot=FR, s=12); lathe([(.018, .006), (.018, .018), (.014, .021), (0, .021)], m, bx, 1.1, F + .247, rot=FR, s=12)
    box(.012, .045, .018, 'BlackPaint', x + .2, 1.1, F + .265, .004, Matrix.Rotation(.7, 3, 'Z')); flange(.03, .012, ST, x + .2, 1.1, F + .25, 'z', 12)
    hinge(x - .392, 1.65, F + .235); hinge(x - .392, 1.05, F + .235); latch(x + .33, 1.0, F + .247)
    box(.86, .02, .29, SD, x, 1.862, F + .14, .006)

def dose_station(X):
    x = X + L / 2 - .6; pz = F + .25; zz = pz + .012; obj('DoseStation', (x, 1.4, F))
    box(1.0, 1.25, .23, 'PaintedSteelWhite', x, 1.4, F + .115, .015, skip='-z')
    box(1.05, .07, .28, SD, x, 2.06, F + .13, .01, skip='-z')
    ring(-.47, .47, -.6, .58, .02, .006, SD, '+z', (x, 1.4, F + .23), r=.03, n=2, b=.002)
    r = .028; rod(r, .36, ST, x, 1.8, zz, s=12)
    for s in (-1, 1):
        tube([(x, 1.6, zz), (x + s * .28, 1.38, zz), (x + s * .28, 1.13, zz)], r, ST, 10, .09)
        flange(.043, .02, SD, x + s * .28, 1.2, zz, s=12)
        lathe([(.06, 0), (.06, .006), (.05, .01), (0, .01)], 'BlackPaint', x + s * .28, 1.04, F + .23, rot=FR, s=14)
        plate(-.18, .18, -.03, .03, .012, 'BandChemicalWash' if s < 0 else 'BandChemicalRinse', '+z', (x + s * .28, .92, F + .23), .004)
        box(.09, .02, .03, SD, x + s * .28, 1.27, F + .242, .004, skip='-z')
    flange(.045, .025, SD, x, 1.9, zz, s=12); box(.1, .1, .06, SD, x, 1.6, zz, .018)
    lathe([(.05, 0), (.05, .02), (.042, .028), (0, .028)], 'RedHandle', x, 1.6, zz + .03, rot=FR, s=14)
    box(.018, .085, .02, 'RedHandle', x, 1.6, zz + .064, .005)

for k, X in enumerate(SEC):
    housing(k, X); windows(k, X); front(k, X); deck(k, X); tank(k, X); back(k, X)
for i, x in enumerate((-5, 0, 5)): rib(x, i + 1)
end(-1); end(1); inside(); front_pipe(); roof_pipe(); back_pipes(); control_panel(SEC[0]); dose_station(SEC[1]); ozone_cabinet(SEC[3])

# ---------- empties: where the game puts its live things ----------
EMPTY = {}
for k, X in enumerate(SEC):
    EMPTY[f'LIVE_SectionCentre_{KIND[k]}'] = (X, 0, 0); EMPTY[f'LIVE_StackLight_{KIND[k]}'] = (X - L / 2 + .4, H + .85, -F + .4)
    EMPTY[f'LIVE_NameTag_{KIND[k]}'] = (X, H + 2.5, 0)
xp, xd = SEC[0] + L / 2 - .65, SEC[1] + L / 2 - .6
EMPTY.update({'LIVE_NameTag_Washer': (0, H + 4.1, 0), 'LIVE_Screen': (xp, 1.5, F + .256), 'LIVE_PanelLamp_Control': (xp + .3, 1.79, F + .27), 'LIVE_PanelLamp_Dose': (xd, 1.98, F + .25),
    'LIVE_DoseLamp_ChemicalWash': (xd - .28, 1.04, F + .25), 'LIVE_DoseLamp_ChemicalRinse': (xd + .28, 1.04, F + .25), 'LIVE_DoseSpot': (xd, 0, F + .4),
    'LIVE_BottlesIn': (-10, 1.02, 0), 'LIVE_BottlesOut': (10, 1.02, 0), 'LIVE_BottleRow_First': (-10 + 10 / 21, 1.03, 0), 'LIVE_BottleRow_Last': (10 - 10 / 21, 1.03, 0),
    'LIVE_LanceTips': (0, 1.55, 0), 'LIVE_OverheadPipe_Supply': (9, H + .5, -1.25), 'LIVE_OverheadPipe_Return': (9, H + .5, -1.85)})

# ---------- to Blender (z up: x, -z, y) ----------
B = lambda p: (p[0], -p[2], p[1])
MATS = {}
def brushed():
    im = bpy.data.images.get('BrushedSteel')
    if not im:
        im = bpy.data.images.load(os.path.join(HERE, 'src', 'brush.png')); im.name = 'BrushedSteel'
        if not HI: im.scale(256, 256)
        im.pack()
    return im
def material(name):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = name != 'WindowGlass'; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); I = p.inputs
    def base(c, metal, rough): I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = metal; I['Roughness'].default_value = rough
    if name in (ST, SD):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = brushed()
        if name == SD:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
            mx.inputs[7].default_value = (*col('#9aa1a8'), 1); nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], I['Base Color'])
        else: nt.links.new(t.outputs[0], I['Base Color'])
        I['Metallic'].default_value, I['Roughness'].default_value = (.86, .3) if name == ST else (.82, .38)
        if HI: um = nt.nodes.new('ShaderNodeUVMap'); um.uv_map = 'Tiling'; nt.links.new(um.outputs[0], t.inputs[0])
    elif name == 'MachinePaint':
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; base((1, 1, 1), .1, .42); nt.links.new(a.outputs[0], I['Base Color'])
    elif name in PAINT: base(col(PAINT[name]), *((0, .7) if name == RUB else (.2, .08) if name == 'DarkSightGlass' else (.1, .42)))
    elif name == 'WindowGlass':
        base(col('#6fb7ff'), .1, .05); I['Alpha'].default_value = .2; I['Emission Color'].default_value = (*col('#1f6fd6'), 1); I['Emission Strength'].default_value = .4; m.surface_render_method = 'BLENDED'
    elif name in ('InteriorLight', 'LevelLight'):
        base((0, 0, 0), 0, 1); I['Emission Color'].default_value = (*col('#8fcfff' if name == 'InteriorLight' else '#36ff7a'), 1); I['Emission Strength'].default_value = 1
    elif name == 'ChainBelt': base(col('#a4abb0'), .72, .3)
    MATS[name] = m; return m
objs = {}
for b in OBJ.values():
    me = bpy.data.meshes.new(b.name); me.from_pydata([B(p - b.org) for p in b.v], [], b.f)
    names = [(n if HI or n not in PAINT else 'MachinePaint') for n in b.m]; slots = sorted(set(names))
    for s in slots: me.materials.append(material(s))
    me.polygons.foreach_set('material_index', [slots.index(n) for n in names]); me.polygons.foreach_set('use_smooth', [True] * len(b.f))
    if HI: me.uv_layers.new(name='UVMap')
    uv = me.uv_layers.new(name='Tiling' if HI else 'UVMap')
    for l in me.loops: uv.data[l.index].uv = b.uv[l.vertex_index]
    if 'MachinePaint' in slots:
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        for i, c in enumerate(b.c): ca.data[i].color = (*c, 1)
    me.normals_split_custom_set_from_vertices([B(n) for n in b.n]); me.update()
    o = bpy.data.objects.new(b.name, me); o.location = B(b.org); sc.collection.objects.link(o); objs[b.name] = o
root = bpy.data.objects.new('BottleWasher', None); sc.collection.objects.link(root)
for o in objs.values(): o.parent = root
for n, p in EMPTY.items():
    e = bpy.data.objects.new(n, None); e.empty_display_size = .15; e.location = B(p); e.parent = root; sc.collection.objects.link(e)
tris = 0
for o in objs.values(): o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
bad = [(o.name, o.data.materials[p.material_index].name) for o in objs.values() for p in o.data.polygons if p.area < 1e-9]
print('TRIS', tris, 'objects', len(objs), 'draw calls', sum(len(o.data.materials) for o in objs.values()), 'materials', len(MATS), 'zero-area faces', len(bad), set(bad))
if HI:
    # first UV set: every part unwrapped with nothing overlapping (for baking and lightmaps); second set: 1.25 m tiles for brushed steel
    for o in objs.values():
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
    sc.unit_settings.system = 'METRIC'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'washer-source.blend'), compress=True)
else:
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'washer.glb'), export_format='GLB', export_yup=True, export_vertex_color='MATERIAL', export_image_format='JPEG', export_jpeg_quality=80)
