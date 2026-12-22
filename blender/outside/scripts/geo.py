# Shared modelling helpers (same look and code as the washer's): bevelled boxes, plates, lathed parts, pipes, leaves.
# Coordinates are the game's: metres, x along, y up, z out of the wall / toward the viewer.
import math, random
from mathutils import Vector as V, Matrix
HI = False
def col(h):                                            # the game (three r128) uses its hex colours as linear numbers, so no sRGB conversion here
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
# name: (colour, metallic, roughness, browser group). In the browser GLB, everything in a group is one mesh coloured per vertex (one draw call).
MATTE, METAL = 'OutdoorMatte', 'OutdoorMetal'
MAT = {'GalvanizedSteel': ('#a4a9ac', .7, .35, METAL), 'GalvanizedSteelDark': ('#767c80', .65, .42, METAL), 'PowderCoatDarkGrey': ('#3a3f45', .6, .42, METAL),
       'PowderCoatGreen': ('#2f4a3c', .45, .5, METAL), 'PolePaintGrey': ('#4b5157', .6, .45, METAL), 'LampHeadPaint': ('#2a2e33', .5, .5, METAL), 'CopperPipe': ('#6e4a30', .5, .6, METAL),
       'EnclosureGrey': ('#9a9e9b', .45, .5, METAL), 'CondenserPaint': ('#a9aba6', .3, .55, METAL), 'ChromeCap': ('#c0c4c8', .8, .3, METAL),
       'BlackPaint': ('#1c1e21', .2, .55, MATTE), 'BlackRubber': ('#101113', 0, .8, MATTE), 'RubberRib': ('#1a1c1f', 0, .85, MATTE), 'YellowPaint': ('#e3b326', .1, .5, MATTE),
       'Concrete': ('#8d8f8b', 0, .95, MATTE), 'ConcreteLight': ('#a9aaa5', 0, .95, MATTE), 'PlanterConcrete': ('#6d6f6b', 0, .9, MATTE), 'Soil': ('#3b2a1e', 0, 1, MATTE),
       'OakSlat': ('#8a5a34', 0, .65, MATTE), 'OakSlatLight': ('#97653d', 0, .65, MATTE), 'WeatheredSlat': ('#857560', 0, .85, MATTE), 'WeatheredSlatLight': ('#92826c', 0, .85, MATTE),
       'BucketOrange': ('#d0651f', 0, .55, MATTE), 'CanBandRed': ('#8f3a2e', .1, .7, MATTE), 'Ash': ('#4a4846', 0, 1, MATTE), 'CratePlasticBlue': ('#071c66', 0, .5, MATTE),
       'CigarettePaper': ('#f1ede2', 0, .85, MATTE), 'CigaretteFilter': ('#c48f55', 0, .85, MATTE), 'PackCard': ('#e8e6e0', 0, .6, MATTE), 'PackRed': ('#b3261e', 0, .5, MATTE), 'LighterBlue': ('#2f6fd0', .05, .35, MATTE),
       'Cork': ('#7c4117', 0, .95, MATTE), 'BoardWood': ('#20100a', 0, .7, MATTE), 'SignWhite': ('#e6e0d0', 0, .7, MATTE), 'SignBlue': ('#030a16', .1, .5, MATTE), 'SignNavyWhite': ('#d8e4ee', 0, .6, MATTE),
       'LinePaintWhite': ('#e6e4da', 0, .85, MATTE), 'LinePaintYellow': ('#c9b24a', 0, .85, MATTE), 'CrackSealer': ('#33363a', 0, .7, MATTE),
       'LeafGreen': ('#2f6b34', 0, .8, 'Foliage'), 'LeafGreenLight': ('#4b9146', 0, .8, 'Foliage'), 'LeafCore': ('#1d4522', 0, .95, 'Foliage'), 'WeedGreen': ('#4f7a35', 0, .85, 'Foliage'), 'WeedOlive': ('#6b8a3a', 0, .85, 'Foliage')}
SPECIAL = {'LampLens': ('#fff0cc', 1), 'WallLampLens': ('#ffe2b0', 1), 'Ember': ('#ff5a14', 1), 'ClearPolycarbonate': ('#c4d6dc', .24), 'CorrugatedPolycarbonate': ('#d4e0d8', .55),
           'Asphalt': ('#767b82', 0), 'AsphaltLot': ('#5d6168', 0), 'AsphaltLane': ('#72777e', 0)}
ST, SD, RUB = 'GalvanizedSteel', 'GalvanizedSteelDark', 'BlackRubber'
class Buf:
    def __init__(s, name, org): s.name, s.org, s.v, s.n, s.uv, s.c, s.f, s.m = name, V(org), [], [], [], [], [], []
OBJ, CUR, EMPTY = {}, [''], {}
def start(name): OBJ.clear(); EMPTY.clear(); CUR[0] = name; OBJ[name] = Buf(name, (0, 0, 0)); CUR.append(name); CUR[1:] = [name]
def obj(name, org=(0, 0, 0), keep=False):
    """Start a part. Kept parts stay separate in the browser GLB (they move or change); the rest join the main mesh."""
    k = name if (HI or keep) else CUR[1]
    if k not in OBJ: OBJ[k] = Buf(k, org if (HI or keep) else (0, 0, 0))
    CUR[0] = k
TILE = 1.25                                            # metres per repeat of the brushed-steel picture
def tri_uv(p, n):
    a = [abs(t) for t in n]
    if a[1] >= a[0] and a[1] >= a[2]: return p[0] / TILE, p[2] / TILE
    if a[0] > a[2]: return p[2] / TILE, p[1] / TILE
    return p[0] / TILE, p[1] / TILE
def emit(vs, ns, fs, mat, uvs=None, cs=None):
    b = OBJ[CUR[0]]; o = len(b.v)
    b.v += [V(p) for p in vs]; b.n += [V(n).normalized() for n in ns]
    b.uv += uvs or [tri_uv(p, n) for p, n in zip(vs, ns)]
    c = col(MAT[mat][0]) if mat in MAT else (1, 1, 1)
    b.c += [tuple(q * k for q in c) for k in (cs or [1] * len(vs))]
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
def flange(R, t, mat, x, y, z, ax='y', s=16): rod(R, t, mat, x, y, z, ax, s, b=.005)
def tube(path, r, mat, s=10, bend=.12):
    """A pipe through the points with rounded elbows."""
    s = seg(s); P = [V(p) for p in path]; pts = [P[0]]; n = (3 if r < .02 else 5) if HI else 1 if r < .02 else 2
    if not bend: pts = P[:-1]
    for a, b, c in zip(P, P[1:], P[2:]) if bend else ():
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
def blob(c, r, mat, sub=1, squash=1, shade=(.75, 1.1)):
    """An icosphere, lighter on top."""
    import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); bm.verts.ensure_lookup_table()
    vs = [V((v.co.x * r, v.co.z * r * squash, v.co.y * r)) + V(c) for v in bm.verts]; ns = [V((v.co.x, v.co.z, v.co.y)) for v in bm.verts]
    emit(vs, ns, [[v.index for v in f.verts] for f in bm.faces], mat, None, [shade[0] + (shade[1] - shade[0]) * (n.y + 1) / 2 for n in ns]); bm.free()
def leaves(blobs, n, size, mats, rng):
    """Leaves standing off the surface of a clump of balls; none inside another ball. Shaded like the ball, so the shrub reads soft."""
    tot = sum(r * r for _, r in blobs); k = 0
    while k < n:
        c, r = rng.choices(blobs, [b[1] ** 2 for b in blobs])[0]; c = V(c)
        d = V((rng.gauss(0, 1), rng.gauss(.25, 1), rng.gauss(0, 1))).normalized(); p = c + d * r * rng.uniform(.86, 1.05)
        if any((p - V(c2)).length < r2 * .84 for c2, r2 in blobs if c2 != tuple(c)): continue
        t = d.cross(V((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))).normalized(); a = (t + d * rng.uniform(.1, .9) + V((0, .15, 0))).normalized(); w = a.cross(d).normalized()
        L = size * rng.uniform(.75, 1.25); W = L * .3; s = rng.uniform(.8, 1.15) * (.72 + .33 * (d.y + 1) / 2); up = w.cross(a).normalized()
        if up.dot(d) < 0: up = -up
        q = [p, p + a * L * .45 + w * W + up * L * .1, p + a * L - up * L * .12, p + a * L * .45 - w * W + up * L * .1]
        nn = [(d + up * .4 + x * .25).normalized() for x in (V(), w, a, -w)]
        emit(q, nn, [[0, 1, 2], [0, 2, 3]], rng.choice(mats), None, [s * .75, s, s * 1.12, s]); k += 1
