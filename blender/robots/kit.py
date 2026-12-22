"""Modelling helpers (from the washer's script) for the robots and the rack line. Coordinates are the game's: metres,
x across, y up, z depth; they're turned to Blender's Z-up when a mesh is made. HI = the Unreal source version."""
import bpy, math, os
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
HI = False
def set_hi(v):
    global HI
    HI = v
def col(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))   # three r128 uses hex colours as linear numbers
# name: (colour, metallic, roughness). In the browser version the paints share one material and the metals another (vertex colours)
PAINT = {'YellowPaint': '#f2c200', 'PaintedSteelGrey': '#7c858e', 'BlackPaint': '#17191c', 'OrangePlastic': '#ff7a1a', 'BlackRubber': '#23282e', 'RedPaint': '#e0261b', 'WhitePlastic': '#d9dde2', 'LightGreyPaint': '#9ea5ac', 'BluePaint': '#1e5fd8'}
METAL = {'GalvanizedSteel': ('#a9afb4', .7, .42), 'Aluminium': ('#cdd2d7', .78, .28), 'DarkMetal': ('#23282e', .4, .5), 'PlainSteel': ('#b4babf', .82, .32)}
ST, SD, YEL, LGR, GRY, BLK, GALV, ALU, DRK, PST, RUB = 'StainlessSteel', 'StainlessSteelDark', 'YellowPaint', 'LightGreyPaint', 'PaintedSteelGrey', 'BlackPaint', 'GalvanizedSteel', 'Aluminium', 'DarkMetal', 'PlainSteel', 'BlackRubber'

class Buf:
    def __init__(s, name, org, parent, rot): s.name, s.org, s.parent, s.rot, s.v, s.n, s.uv, s.c, s.f, s.m = name, V(org), parent, rot, [], [], [], [], [], []
OBJ, CUR, EMPTY = {}, [''], {}
def obj(name, org=(0, 0, 0), parent=None, rot=None):
    """Start (or go back to) a part. Points are given in the part's own space; org = its origin in the parent's space."""
    if name not in OBJ: OBJ[name] = Buf(name, org, parent, rot)
    CUR[0] = name
def empty(name, at, ry=0, parent=None, scale=1): EMPTY[name] = (at, ry, parent, scale)
TILE = 1.25
def tri_uv(p, n):
    a = [abs(t) for t in n]
    if a[1] >= a[0] and a[1] >= a[2]: return p[0] / TILE, p[2] / TILE
    if a[0] > a[2]: return p[2] / TILE, p[1] / TILE
    return p[0] / TILE, p[1] / TILE
def emit(vs, ns, fs, mat, uvs=None):
    b = OBJ[CUR[0]]; o = len(b.v)
    b.v += [V(p) for p in vs]; b.n += [V(n).normalized() for n in ns]
    b.uv += uvs or [tri_uv(p, n) for p, n in zip(vs, ns)]
    for f in fs:                                       # wind every face to agree with its normals
        a = V(vs[f[0]]); fn = sum(((V(vs[f[k]]) - a).cross(V(vs[f[k + 1]]) - a) for k in range(1, len(f) - 1)), V())
        if fn.dot(sum((V(ns[k]) for k in f), V())) < 0: f = f[::-1]
        b.f.append([o + k for k in f]); b.m.append(mat)

def box(w, h, d, mat, x, y, z, b=.008, rot=None, skip=''):
    """A box with bevelled edges; flat faces stay flat and the bevels shade round. skip: faces nobody can see, like '-y'."""
    if not HI and (min(w, h, d) < .036 or max(w, h, d) < .32): b = 0           # too small for the bevel to show in the browser version
    sk = {('xyz'.index(t[1]), 1 if t[0] == '+' else -1) for t in skip.split()}
    hs = (w / 2, h / 2, d / 2); b = min(b, min(hs) * .6); vs, ns, idx, fs = [], [], {}, []
    for ax in range(3):
        for s in (-1, 1):
            for i in (-1, 1):
                for j in (-1, 1):
                    u, v = (ax + 1) % 3, (ax + 2) % 3; p, n, sg = [0] * 3, [0] * 3, [0] * 3
                    p[ax] = s * hs[ax]; p[u] = i * (hs[u] - (0 if (u, i) in sk else b)); p[v] = j * (hs[v] - (0 if (v, j) in sk else b)); n[ax] = s; sg[ax], sg[u], sg[v] = s, i, j
                    idx[(ax, tuple(sg))] = len(vs); vs.append(p); ns.append(n)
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
def bolt(x, y, z, d='+z', r=.013, h=.011, mat='PlainSteel'):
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

def loft(rings, mat, ax='z', n=3, cap=(True, True), at=(0, 0, 0), crease=.9):
    """A casting: rounded-rectangle sections (h along the axis, width, depth, corner radius[, centre u, centre v]) joined smoothly.
    ax 'z': u = x, v = y.  ax 'y': u = x, v = z."""
    n = n + 2 if HI else n
    P3 = (lambda u, v, h: V((u, v, h))) if ax == 'z' else (lambda u, v, h: V((u, h, v)))
    R = [(r + (0, 0))[:6] for r in rings]; at = V(at); pts, dirs = [], None
    for h, w, d, r, cu, cv in R:
        q = rrect(cu - w / 2, cu + w / 2, cv - d / 2, cv + d / 2, r, n); pts.append([P3(p[0], p[1], h) + at for p, _ in q]); dirs = [e for _, e in q]
    k = len(dirs); H = P3(0, 0, 1)
    def slope(i, j): # outward normal of band i at section point j
        a, b = pts[i][j], pts[i + 1][j]; t = b - a; o = P3(dirs[j][0], dirs[j][1], 0); t = t if t.length > 1e-9 else H * 1e-6
        return (o - t * (o.dot(t) / t.length_squared)).normalized() if abs(t.normalized().dot(o)) < .999 else H * (1 if (rings[i][1] > rings[i + 1][1]) else -1)
    nb = [[slope(i, j) for j in range(k)] for i in range(len(pts) - 1)]
    def vn(i, j, side):
        a = nb[i][j]; q = i + side
        return (a + nb[q][j]) if 0 <= q < len(nb) and a.dot(nb[q][j]) > crease else a
    for i in range(len(pts) - 1):
        emit(pts[i] + pts[i + 1], [vn(i, j, -1) for j in range(k)] + [vn(i, j, 1) for j in range(k)], [[j, (j + 1) % k, k + (j + 1) % k, k + j] for j in range(k)], mat)
    if cap[0]: emit(pts[0], [-H] * k, [list(range(k))], mat)
    if cap[1]: emit(pts[-1], [H] * k, [list(range(k))], mat)
def torus(R, r, mat, x, y, z, ax='y', s=24, m=6, a0=0, a1=2 * math.pi):
    """A ring lying flat (ax y); a0..a1 makes an arc."""
    s, m = (math.ceil(s * 1.4), m + 4) if HI else (s, m); vs, ns, fs = [], [], []; at = V((x, y, z)); full = a1 - a0 > 6.28
    for a in range(s + 1):
        A = a0 + (a1 - a0) * a / s
        for b in range(m + 1):
            B = 2 * math.pi * b / m; d = V((math.cos(B) * math.cos(A), math.sin(B), math.cos(B) * math.sin(A))); vs.append(at + AX[ax] @ (V((R * math.cos(A), 0, R * math.sin(A))) + d * r)); ns.append(AX[ax] @ d)
    for a in range(s):
        for b in range(m): k = a * (m + 1) + b; fs.append([k, k + 1, k + m + 2, k + m + 1])
    emit(vs, ns, fs, mat)
def extrude(outline, x0, x1, mat, ax='x', at=(0, 0, 0), smooth=.85, bev=0):
    """A flat plate cut to an outline of (u, v) points (counter-clockwise), from x0 to x1 along ax. ax x: u=z, v=y. ax z: u=x, v=y. ax y: u=x, v=z."""
    f = {'x': lambda u, v, h: V((h, v, u)), 'z': lambda u, v, h: V((u, v, h)), 'y': lambda u, v, h: V((u, h, v))}[ax]; at = V(at); k = len(outline)
    e = [(V(outline[(i + 1) % k]) - V(outline[i])).normalized() for i in range(k)]; en = [V((t.y, -t.x)) for t in e]
    area = sum(outline[i][0] * outline[(i + 1) % k][1] - outline[(i + 1) % k][0] * outline[i][1] for i in range(k)); en = [n if area > 0 else -n for n in en]
    D = f(0, 0, 1); O = lambda n: f(n.x, n.y, 0)
    def inset(i): # corner moved in by the bevel
        a, b = en[i - 1], en[i]; m = a + b; m = m / max(m.length_squared / 2, .3); return V(outline[i]) - m * bev
    ins = [inset(i) for i in range(k)] if bev else [V(p) for p in outline]; s0, s1 = min(x0, x1) + bev, max(x0, x1) - bev
    for i in range(k):
        j = (i + 1) % k; na = en[i] + en[i - 1] if en[i].dot(en[i - 1]) > smooth else en[i]; nb = en[i] + en[j] if en[i].dot(en[j]) > smooth else en[i]
        p, q = outline[i], outline[j]
        emit([at + f(*p, s0), at + f(*q, s0), at + f(*q, s1), at + f(*p, s1)], [O(na), O(nb), O(nb), O(na)], [[0, 1, 2, 3]], mat)
        if bev:
            for h0, h1, sg in ((s0, s0 - bev, -1), (s1, s1 + bev, 1)): emit([at + f(*p, h0), at + f(*q, h0), at + f(*ins[j], h1), at + f(*ins[i], h1)], [O(na) + D * sg * .4, O(nb) + D * sg * .4, D * sg + O(nb) * .4, D * sg + O(na) * .4], [[0, 1, 2, 3]], mat)
    for h, sg in ((s0 - bev, -1), (s1 + bev, 1)): emit([at + f(*p, h) for p in ins], [D * sg] * k, [list(range(k))], mat)
def arc(cu, cv, r, a0, a1, n): return [(cu + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cv + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

# ---------- to Blender ----------
B = lambda p: V((p[0], -p[2], p[1]))
MATS = {}
def tex(name, file, size=None):
    im = bpy.data.images.get(name)
    if not im:
        im = bpy.data.images.load(os.path.join(HERE, 'tex', file)); im.name = name
        if size and not HI: im.scale(size, size)
        im.pack()
    return im
def material(name):
    key = name + ('' if HI else '_web')
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); I = p.inputs
    def base(c, metal, rough): I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = metal; I['Roughness'].default_value = rough
    def img(im, uv='Tiling'):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
        if HI: um = nt.nodes.new('ShaderNodeUVMap'); um.uv_map = uv; nt.links.new(um.outputs[0], t.inputs[0])
        return t
    if name in (ST, SD):
        t = img(tex('BrushedSteel', 'brush.png', 256))
        if name == SD:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
            mx.inputs[7].default_value = (*col('#9aa1a8'), 1); nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], I['Base Color'])
        else: nt.links.new(t.outputs[0], I['Base Color'])
        I['Metallic'].default_value, I['Roughness'].default_value = (.86, .3) if name == ST else (.82, .38)
    elif name == 'ChainBelt': nt.links.new(img(tex('ChainBelt', 'chain.png')).outputs[0], I['Base Color']); I['Metallic'].default_value, I['Roughness'].default_value = .72, .3
    elif name in ('MachinePaint', 'MachineMetal'):
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; base((1, 1, 1), *((.1, .42) if name == 'MachinePaint' else (.7, .36))); nt.links.new(a.outputs[0], I['Base Color'])
    elif name in PAINT: base(col(PAINT[name]), *((0, .7) if name == RUB else (.1, .42)))
    elif name in METAL: c, a, r = METAL[name]; base(col(c), a, r)
    elif name == 'StatusLampGreen': base((0, 0, 0), 0, 1); I['Emission Color'].default_value = (*col('#36ff7a'), 1); I['Emission Strength'].default_value = 1
    MATS[key] = m; return m
def finish(asset, coll=None):
    """Turn the collected parts into Blender objects under one root empty named after the asset; returns (root, triangles, info)."""
    link = (coll or bpy.context.scene.collection).objects.link
    root = bpy.data.objects.new(asset, None); link(root); done = {}; tris = 0; pts = []
    for b in OBJ.values():
        if not b.f: o = bpy.data.objects.new(b.name, None)
        else:
            me = bpy.data.meshes.new(b.name); me.from_pydata([B(p) for p in b.v], [], b.f)
            web = lambda n: 'MachinePaint' if n in PAINT else 'MachineMetal' if n in METAL else n
            names = b.m if HI else [web(n) for n in b.m]; slots = sorted(set(names))
            for s in slots: me.materials.append(material(s))
            me.polygons.foreach_set('material_index', [slots.index(n) for n in names]); me.polygons.foreach_set('use_smooth', [True] * len(b.f))
            if HI: me.uv_layers.new(name='UVMap')
            if HI or set(slots) & {ST, SD, 'ChainBelt'}:
                uv = me.uv_layers.new(name='Tiling' if HI else 'UVMap')
                for l in me.loops: uv.data[l.index].uv = b.uv[l.vertex_index]
            if not HI and set(slots) & {'MachinePaint', 'MachineMetal'}:
                ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); c = [(1, 1, 1)] * len(b.v)
                for f, n in zip(b.f, b.m):
                    if n in PAINT or n in METAL:
                        q = col(PAINT[n]) if n in PAINT else col(METAL[n][0])
                        for k in f: c[k] = q
                for i, q in enumerate(c): ca.data[i].color = (*q, 1)
            me.normals_split_custom_set_from_vertices([B(n) for n in b.n]); me.update(); me.calc_loop_triangles(); tris += len(me.loop_triangles)
            bad = sum(p.area < 1e-9 for p in me.polygons)
            if bad: print('  zero-area faces', b.name, bad)
            o = bpy.data.objects.new(b.name, me)
        o.location = B(b.org); o.parent = done.get(b.parent, root)
        if b.rot: o.rotation_mode = 'XYZ'; o.rotation_euler = (b.rot[0], -b.rot[2], b.rot[1])
        link(o); done[b.name] = o
    for n, (p, ry, par, sc) in EMPTY.items():
        e = bpy.data.objects.new(n, None); e.empty_display_type = 'ARROWS'; e.empty_display_size = .12; e.location = B(p); e.rotation_euler = (0, 0, ry); e.scale = (sc,) * 3; e.parent = done.get(par, root); link(e)
    bpy.context.view_layer.update()
    for o in done.values():
        if o.type == 'MESH':
            for v in o.data.vertices: q = o.matrix_world @ v.co; pts.append((q.x, q.z, -q.y))
    lo = [round(min(p[i] for p in pts), 3) for i in range(3)]; hi = [round(max(p[i] for p in pts), 3) for i in range(3)]
    info = dict(triangles=tris, box=[lo, hi], size=[round(h - l, 3) for l, h in zip(lo, hi)], objects=[o.name for o in done.values()], empties=list(EMPTY),
                materials=sorted({m.name for o in done.values() if o.type == 'MESH' for m in o.data.materials}), drawCalls=sum(len(o.data.materials) for o in done.values() if o.type == 'MESH'))
    OBJ.clear(); EMPTY.clear(); return root, info
