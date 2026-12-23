"""Shared modelling helpers (the bottle washer's, made reusable): bevelled boxes, cover plates, flange frames, turned and
bent parts, bolts, latches, plus export. Coordinates are the game's: metres, x / y up / z; written to Blender as x, -z, y.
Every model is built twice from the same code: browser version (one GLB each) and high detail (one .blend, for Unreal)."""
import bpy, math, os, json
from contextlib import contextmanager
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
HI = False
def col(h):                                            # the game (three r128) uses its hex colours as linear numbers, so no sRGB conversion here
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
PAINT = {'PaintedSteelBlue': '#1e5fd8', 'RedHandle': '#e0261b', 'PaintedSteelGrey': '#7c858e', 'BlackRubber': '#23282e', 'PaintedSteelWhite': '#d9dde2',
         'YellowPaint': '#f2c200', 'BlackPaint': '#17191c', 'WhitePlastic': '#e9eef5', 'HoseRed': '#e0261b', 'HoseBlue': '#1f6fd6', 'HoseGreen': '#2ec95c',
         'BluePlastic': '#2f6fb8', 'BluePlasticDark': '#24589a', 'WoodSeat': '#b8874f', 'NitrileBlue': '#3d7cf0', 'GloveBoxBlue': '#2f6fd6', 'LeakTesterBlue': '#4aa8ff', 'FillerGreen': '#3ddc84',
         'RejectRed': '#e0604a', 'CloseUpYellow': '#ffc21a', 'Cardboard': '#c9a16a', 'DarkFloorPlate': '#2a2f35', 'CapWhite': '#f4f6f7'}
ST, SD, AL, RUB = 'StainlessSteel', 'StainlessSteelDark', 'Aluminium', 'BlackRubber'
LOW = {'Aluminium': 'StainlessSteel'}                  # merged in the browser version (one draw call less)
# see-through and glowing materials: colour, alpha, metallic, roughness, emission colour
OTHER = {'CabinetGlass': ('#e8f4ff', .15, 0, .04, None), 'FillWater': ('#3f8ff0', .75, 0, .1, None), 'StatusLamp': ('#000000', 1, 0, 1, '#36ff7a'), 'LampOff': ('#1b1f24', 1, 0, .4, None),
         'CloseUpLightPanel': ('#000000', 1, 0, 1, '#56616d'), 'GlassTube': ('#dfefff', .28, 0, .05, None), 'ClearTub': ('#9fabb6', .55, .3, .25, None),
         'ChemicalWashLiquid': ('#3f7fe0', .85, 0, .15, '#091322'), 'ChemicalRinseLiquid': ('#35c2a8', .85, 0, .15, '#081d19'), 'FeedLiquid': ('#d9e36a', .85, 0, .2, None), 'DoseButtonGreen': ('#2fbf5a', 1, 0, .35, '#0b3617')}
TEX = {'BacklitPanel': 'backlit-panel.png', 'GloveBoxFront': 'glove-box-front.png', 'RejectsLabel': 'rejects-label.png'}

class Buf:
    def __init__(s, name, org, parent=None): s.rot = None; s.name, s.org, s.parent, s.v, s.n, s.uv, s.c, s.f, s.m = name, V(org), parent, [], [], [], [], [], []
class S: model = ''; empties = {}; yaw = {}; inst = []
OBJ, CUR, XF = {}, [''], []
def start(model): S.model = model; S.empties = {}; S.yaw = {}; S.inst = []; OBJ.clear(); XF.clear(); obj(model)
def obj(name, org=(0, 0, 0), keep=False, parent=None):
    """Start a part. Kept parts stay separate in the browser GLB (they move or change); the rest join <Model>_Body."""
    key = name if (HI or keep) else S.model + '_Body'
    if key not in OBJ: OBJ[key] = Buf(key, org if (HI or keep) else (0, 0, 0), parent)
    CUR[0] = key
def copy_of(name, src, org, parent=None): S.inst.append((name, src, V(org), parent))   # another object sharing src's mesh
def live(name, at, ry=0):
    """An empty: PLACE_ = another finished model goes here, turned ry about y (Cap_ also upside down); LIVE_ = the game draws or reads something here."""
    shared = ('StackLight', 'TouchPanel', 'PanelLamp', 'PhotoEye', 'Reflector', 'ControlBox', 'StatusBox', 'EyePost', 'Fence', 'Stool', 'GloveBox', 'Cap_')
    S.empties[('PLACE_' if name.startswith(shared) else 'LIVE_') + name] = at; S.yaw[('PLACE_' if name.startswith(shared) else 'LIVE_') + name] = ry
@contextmanager
def moved(at=(0, 0, 0), axes=None, scale=1):
    """Build in a local frame: axes = where local x, y, z point."""
    m = Matrix.Translation(V(at)) @ (Matrix(axes).transposed().to_4x4() if axes else Matrix.Identity(4)) @ Matrix.Scale(scale, 4); XF.append(m)
    try: yield
    finally: XF.pop()
# ---------- mesh building: parts are collected per object and material, with their own normals ----------
TILE = 1.25                                            # metres per repeat of the brushed-steel picture
def tri_uv(p, n):
    a = [abs(t) for t in n]
    if a[1] >= a[0] and a[1] >= a[2]: return p[0] / TILE, p[2] / TILE
    if a[0] > a[2]: return p[2] / TILE, p[1] / TILE
    return p[0] / TILE, p[1] / TILE
def emit(vs, ns, fs, mat, uvs=None):
    uv = uvs or [tri_uv(p, n) for p, n in zip(vs, ns)]
    vs = [V(p) for p in vs]; ns = [V(n) for n in ns]
    for m in reversed(XF): r3 = m.to_3x3(); vs = [m @ p for p in vs]; ns = [r3 @ n for n in ns]
    k = CUR[0]
    if not HI: mat = LOW.get(mat, mat)
    if not HI and k == S.model + '_Body' and mat in PAINT:   # painted static parts: one mesh coloured per vertex, one draw call
        k = S.model + '_Paint'; OBJ.setdefault(k, Buf(k, (0, 0, 0)))
    b = OBJ[k]; o = len(b.v)
    b.v += vs; b.n += [n.normalized() for n in ns]; b.uv += uv; b.c += [col(PAINT[mat]) if mat in PAINT else (1, 1, 1)] * len(vs)
    for f in fs:                                       # wind every face to agree with its normals
        a, d, e = (vs[f[q]] for q in (0, 1, 2)); fn = (d - a).cross(e - a)
        if fn.length < 1e-10 and len(f) > 3: fn = (vs[f[2]] - a).cross(vs[f[3]] - a)
        if fn.dot(sum((ns[q] for q in f), V())) < 0: f = f[::-1]
        b.f.append([o + q for q in f]); b.m.append(mat)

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

def face(d, at):
    """Local frame on a wall: x across, y up, z out of the wall (d = '+x', '-x', '+z', '-z', '+y')."""
    return moved(at, DIR[d])
def poly_strip(pts, hw, y, mat, tile=.3, side=None, drop=.04):
    """A flat belt along a bent line on the floor plan (x, z), mitred at the bends, u running along it in tiles."""
    P = [V((p[0], 0, p[1])) for p in pts]; L, R, run, uL = [], [], 0, []
    for i, p in enumerate(P):
        d0 = (p - P[i - 1]).normalized() if i else (P[1] - p).normalized(); d1 = (P[i + 1] - p).normalized() if i < len(P) - 1 else d0
        t = (d0 + d1).normalized(); n = V((t.z, 0, -t.x)); k = hw / max(.3, n.dot(V((d1.z, 0, -d1.x))))
        if i: run += (p - P[i - 1]).length
        L.append(p + n * k + V((0, y, 0))); R.append(p - n * k + V((0, y, 0))); uL.append(run / tile)
    for i in range(len(P) - 1):
        emit([L[i], L[i + 1], R[i + 1], R[i]], [(0, 1, 0)] * 4, [[0, 1, 2, 3]], mat, [(uL[i], 0), (uL[i + 1], 0), (uL[i + 1], 1), (uL[i], 1)])
        if side:
            for A, sg in ((L, 1), (R, -1)):
                d = (A[i + 1] - A[i]).normalized(); n = V((d.z, 0, -d.x)) * sg; q = [A[i], A[i + 1], A[i + 1] - V((0, drop, 0)), A[i] - V((0, drop, 0))]; emit(q, [n] * 4, [[0, 1, 2, 3]], side)

# ---------- to Blender ----------
B = lambda p: (p[0], -p[2], p[1])
BM = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
def picture(file, name, small=None):
    key = name + ('' if HI else '-s'); im = bpy.data.images.get(key)
    if not im:
        im = bpy.data.images.load(os.path.join(HERE, 'textures', file)); im.name = key
        if small and not HI: im.scale(*small)
        im.pack()
    return im
def material(name):
    key = name; m = bpy.data.materials.get(key)
    if m: return m
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); I = p.inputs
    m.use_backface_culling = True
    def base(c, metal, rough): I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = metal; I['Roughness'].default_value = rough
    def tex(im, uvname=None):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
        if HI: um = nt.nodes.new('ShaderNodeUVMap'); um.uv_map = 'Tiling'; nt.links.new(um.outputs[0], t.inputs[0])
        return t
    if name in (ST, SD):
        t = tex(picture('brushed-steel.png', 'BrushedSteel', (256, 256))); base((1, 1, 1), *((.86, .3) if name == ST else (.82, .38)))
        if name == SD:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
            mx.inputs[7].default_value = (*col('#9aa1a8'), 1); nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], I['Base Color'])
        else: nt.links.new(t.outputs[0], I['Base Color'])
    elif name == AL: base(col('#cdd2d7'), .78, .28)
    elif name == 'ChainBelt': base((1, 1, 1), .72, .3); nt.links.new(tex(picture('chain.png', 'Chain')).outputs[0], I['Base Color'])
    elif name == 'MachinePaint':
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; base((1, 1, 1), .1, .45); nt.links.new(a.outputs[0], I['Base Color'])
    elif name in PAINT: base(col(PAINT[name]), *((0, .7) if name in (RUB, 'WoodSeat', 'Cardboard', 'DarkFloorPlate') else (0, .5) if 'Plastic' in name or 'Hose' in name or 'Nitrile' in name else (.1, .45)))
    elif name in OTHER:
        c, al, me, ro, em = OTHER[name]; base(col(c), me, ro); I['Alpha'].default_value = al
        if al < 1: m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
        if em: I['Emission Color'].default_value = (*col(em), 1); I['Emission Strength'].default_value = 1
    elif name == 'BacklitPanel': base((0, 0, 0), 0, 1); nt.links.new(tex(picture(TEX[name], name)).outputs[0], I['Emission Color']); I['Emission Strength'].default_value = 1
    elif name in TEX: base((1, 1, 1), 0, .75); nt.links.new(tex(picture(TEX[name], name)).outputs[0], I['Base Color'])
    else: raise KeyError(name)
    return m
def finish(at=(0, 0, 0)):
    """Turn the collected parts into Blender objects under one empty named after the model."""
    coll = bpy.data.collections.new(S.model); bpy.context.scene.collection.children.link(coll); objs, tris = {}, 0
    root = bpy.data.objects.new(S.model, None); coll.objects.link(root)
    for b in list(OBJ.values()):
        if not b.f: continue
        me = bpy.data.meshes.new(b.name); inv = b.rot.transposed() if b.rot else Matrix.Identity(3); me.from_pydata([B(inv @ (p - b.org)) for p in b.v], [], b.f)   # rot: the part's own axes (its local y runs along the pipe)
        names = [(n if HI or n not in PAINT else 'MachinePaint') for n in b.m]; slots = sorted(set(names))
        for s in slots: me.materials.append(material(s))
        me.polygons.foreach_set('material_index', [slots.index(n) for n in names]); me.polygons.foreach_set('use_smooth', [True] * len(b.f))
        if HI: me.uv_layers.new(name='UVMap')
        uv = me.uv_layers.new(name='Tiling' if HI else 'UVMap')
        for l in me.loops: uv.data[l.index].uv = b.uv[l.vertex_index]
        if 'MachinePaint' in slots:
            ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
            for i, c in enumerate(b.c): ca.data[i].color = (*c, 1)
        me.normals_split_custom_set_from_vertices([B(inv @ n) for n in b.n]); me.update()
        o = bpy.data.objects.new(b.name, me); o.location = B(b.org); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (BM @ (b.rot or Matrix.Identity(3)) @ BM.transposed()).to_quaternion(); coll.objects.link(o); objs[b.name] = o
    for n, src, org, par in S.inst: o = bpy.data.objects.new(n, objs[src].data); o.location = B(org); coll.objects.link(o); objs[n] = o; OBJ[n] = Buf(n, org, par)
    for n, o in objs.items():
        par = OBJ[n].parent; o.parent = objs[par] if par else root
        if par: o.location = V(B(OBJ[n].org)) - V(B(OBJ[par].org))
        o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
    for n, p in S.empties.items():
        loose = 'Cap_' in n; e = bpy.data.objects.new(n, None); e.empty_display_size = .1; e.rotation_euler = (0, math.pi if loose else 0, S.yaw[n])     # loose caps lie top down, pull tab up
        e.parent = objs['CapTray'] if loose else root; e.location = V(B(p)) - (objs['CapTray'].location if loose else V()); coll.objects.link(e)
    root.location = B(at)
    bad = {o.name for o in objs.values() for p in o.data.polygons if p.area < 1e-10}
    pts = [q - V(b.org) * 0 for b in OBJ.values() for q in b.v]; lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
    mats = sorted({m.name for o in objs.values() for m in o.data.materials})
    info = dict(triangles=tris, drawCalls=sum(len(o.data.materials) for o in objs.values()), materials=mats, min=[round(x, 3) for x in lo], max=[round(x, 3) for x in hi], objects=list(objs), live=list(S.empties))
    print('MODEL', S.model, 'HI' if HI else 'LO', tris, 'tris', info['drawCalls'], 'calls', len(mats), 'mats', info['min'], info['max'], 'BAD ' + str(bad) if bad else '')
    return coll, objs, info
def fresh(hi):
    global HI
    HI = hi; bpy.ops.wm.read_factory_settings(use_empty=True)
def save_glb(coll, file):
    bpy.ops.object.select_all(action='DESELECT')
    for o in coll.all_objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=file, export_format='GLB', use_selection=True, export_yup=True, export_vertex_color='MATERIAL', export_image_format='JPEG', export_jpeg_quality=80)
def save_blend(file):
    """First UV set: every part unwrapped, nothing overlapping (baking, lightmaps). Second set 'Tiling': brushed steel at 1.25 m, chain, labels."""
    done = set()
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        if o.data.name in done: continue
        done.add(o.data.name); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.003); bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.scene.unit_settings.system = 'METRIC'; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=file, compress=True)
