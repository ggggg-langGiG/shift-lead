# Shared modelling helpers (the bottle washer's, so the whole plant has one look), plus sweeps along a path and the save functions.
# Coordinates are the game's: metres, x = along the flow, y = up, z = across. HI = the detailed version for the .blend (Unreal).
import bpy, math, os, sys
from mathutils import Vector as V, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
HI = '--hi' in sys.argv
def col(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))      # the game (three r128) uses its hex colours as linear numbers
ST, SD, RUB = 'StainlessSteel', 'StainlessSteelDark', 'BlackRubber'
# name: colour, metallic, roughness (the game's own values)
PAINT = {'BlackRubber': ('#23282e', 0, .7), 'BlackPaint': ('#17191c', .3, .6), 'YellowPaint': ('#f2c200', .1, .42), 'SafetyYellow': ('#ffc21a', 0, .5),
         'PaintedSteelDarkGrey': ('#5d656d', .5, .45), 'PaintedSteelGrey': ('#7c858e', .45, .5), 'RedHandle': ('#e0261b', .1, .4), 'AluminiumBrushed': ('#cdd2d7', .78, .28),
         'StairTread': ('#d9a514', .35, .55), 'StairNosing': ('#1a1a1a', 0, .8), 'GalvanisedWire': ('#9aa3ab', .5, .5), 'WearStripPlastic': ('#1d2126', 0, .45)}

# ---------- mesh building: parts are collected per object and material, with their own normals ----------
class Buf:
    def __init__(s, name, org): s.name, s.org, s.v, s.n, s.uv, s.f, s.m = name, V(org), [], [], [], [], []
OBJ, CUR = {}, ['']
def obj(name, org=(0, 0, 0)):
    """Start (or go on with) a named part; org = its pivot."""
    if name not in OBJ: OBJ[name] = Buf(name, org)
    CUR[0] = name
TILE = 1.25                                            # metres per repeat of the brushed-steel picture
def tri_uv(p, n):
    a = [abs(t) for t in n]
    if a[1] >= a[0] and a[1] >= a[2]: return p[0] / TILE, p[2] / TILE
    if a[0] > a[2]: return p[2] / TILE, p[1] / TILE
    return p[0] / TILE, p[1] / TILE
def emit(vs, ns, fs, mat, uvs=None):
    k = CUR[0]
    b = OBJ[k]; o = len(b.v)
    b.v += [V(p) for p in vs]; b.n += [V(n).normalized() for n in ns]
    b.uv += uvs or [tri_uv(p, n) for p, n in zip(vs, ns)]
    for f in fs:                                       # wind every face to agree with its normals
        fn = sum((V(vs[f[k]]).cross(V(vs[f[(k + 1) % len(f)]])) for k in range(len(f))), V())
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

# ---------- sweeps: a cross-section carried along a path on the floor plan ----------
def path_frames(pts, ends=None):
    """pts [(x, z)] -> per point: position, side direction (+ = right of travel, the game's +z when going +x), mitre stretch, metres along."""
    out, L = [], 0; P = [V((p[0], p[1])) for p in pts]
    for k, p in enumerate(P):
        d0 = (p - P[k - 1]).normalized() if k else (P[1] - p).normalized(); d1 = (P[k + 1] - p).normalized() if k < len(P) - 1 else d0
        if ends and k in (0, len(P) - 1): d0 = d1 = V(ends[0 if k == 0 else 1])
        m = V((-(d0.y + d1.y), d0.x + d1.x)).normalized(); sc_ = 1 / max(.35, -m.x * d0.y + m.y * d0.x)
        if k: L += (p - P[k - 1]).length
        out.append((p, m, sc_, L))
    return out
def sweep(prof, mats, pts, round_=(), closed=False, uv=None, caps=False, ends=None):
    """prof [(side offset, y)]; mats: one material or one per edge; round_: corner numbers shaded smoothly; uv(edge, end, metres) -> (u, v)."""
    fr = path_frames(pts, ends); n = len(prof); E = n if closed else n - 1
    en = []
    for i in range(E):
        a, b = prof[i], prof[(i + 1) % n]; d = V((b[0] - a[0], b[1] - a[1])).normalized(); en.append(V((d.y, -d.x)))       # outside = right of the drawing direction
    run = 0
    for i in range(E):
        j = (i + 1) % n; a, b = prof[i], prof[j]; na = nb = en[i]
        if i in round_: na = (en[i - 1] + en[i]).normalized()
        if j in round_: nb = (en[i] + en[(i + 1) % E]).normalized()
        l = math.hypot(b[0] - a[0], b[1] - a[1]); vs, ns, us, fs = [], [], [], []
        for k, (p, m, s_, L) in enumerate(fr):
            for q, nn, t in ((a, na, 0), (b, nb, 1)):
                vs.append((p.x + m.x * q[0] * s_, q[1], p.y + m.y * q[0] * s_)); ns.append((m.x * nn.x, nn.y, m.y * nn.x))
                us.append(uv(i, t, L) if uv else (L / TILE, (run + l * t) / TILE))
            if k: fs.append([2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k])
        emit(vs, ns, fs, mats if isinstance(mats, str) else mats[i], us); run += l
    if caps:
        for (p, m, s_, L), sg in ((fr[0], -1), (fr[-1], 1)):
            d = (m.y * sg, 0, -m.x * sg); emit([(p.x + m.x * q[0] * s_, q[1], p.y + m.y * q[0] * s_) for q in prof], [d] * n, [list(range(n))], mats if isinstance(mats, str) else mats[0])
def bar(a, b, w, h, mat, bv=.004):
    """A square tube from a to b (w wide sideways, h tall), bevelled when HI or thick."""
    a, b = V(a), V(b); d = b - a; L = d.length; x = d.normalized(); z = x.cross(V((0, 1, 0))).normalized() if abs(x.y) < .99 else V((0, 0, 1)); y = z.cross(x)
    R = Matrix((x, y, z)).transposed(); c = (a + b) / 2; box(L, h, w, mat, *c, bv, R)
def rodab(a, b, r, mat, s=10, cap=True):
    a, b = V(a), V(b); d = b - a; y = d.normalized(); x = y.orthogonal().normalized(); z = x.cross(y); c = (a + b) / 2; l = d.length; bb = min(.004, r * .3)
    p = [(r, -l / 2), (r, l / 2)]
    if cap: p = [(0, -l / 2), (r - bb, -l / 2), (r, -l / 2 + bb), (r, l / 2 - bb), (r - bb, l / 2), (0, l / 2)] if HI else [(0, -l / 2)] + p + [(0, l / 2)]
    lathe(p, mat, *c, rot=Matrix((x, y, z)).transposed(), s=s)

# ---------- to Blender (z up: x, -z, y) ----------
B = lambda p: (p[0], -p[2], p[1])
MATS = {}
TEX = {'StainlessSteel': 'brush.png', 'StainlessSteelDark': 'brush.png'}
def image(f, colour=True):
    im = bpy.data.images.get(f)
    if not im:
        im = bpy.data.images.load(os.path.join(HERE, 'src', f)); im.name = f; im.pack()
        if not colour: im.colorspace_settings.name = 'Non-Color'
    return im
def material(name):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); I = p.inputs
    two = name in ('FenceMesh', 'ChainBelt') or name.startswith('FloorPaint'); m.use_backface_culling = not two
    def base(c, metal, rough): I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = metal; I['Roughness'].default_value = rough
    def tex(f, tint=None, alpha=False, colour=True):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = image(f, colour)
        if HI: um = nt.nodes.new('ShaderNodeUVMap'); um.uv_map = 'Tiling'; nt.links.new(um.outputs[0], t.inputs[0])
        if alpha: nt.links.new(t.outputs[1], I['Alpha'])
        if colour:
            o = t.outputs[0]
            if tint:
                mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
                mx.inputs[7].default_value = (*tint, 1); nt.links.new(o, mx.inputs[6]); o = mx.outputs[2]
            nt.links.new(o, I['Base Color'])
        return t
    if name == ST: tex('brush.png'); I['Metallic'].default_value, I['Roughness'].default_value = .86, .3
    elif name == SD: tex('brush.png', col('#9aa1a8')); I['Metallic'].default_value, I['Roughness'].default_value = .82, .38
    elif name == 'ChainBelt':
        tex('chain.png'); I['Metallic'].default_value, I['Roughness'].default_value = .72, .3
        t = tex('chain_n.png', colour=False); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], I['Normal'])
        if HI: nm.uv_map = 'Tiling'
    elif name == 'FenceMesh': tex('mesh.png', alpha=True); I['Metallic'].default_value, I['Roughness'].default_value = .5, .5; m.surface_render_method = 'BLENDED'
    elif name.startswith('FloorPaint'):
        tex({'FloorPaintYellow': 'paint.png', 'FloorPaintWhite': 'paint.png', 'FloorPaintHatch': 'hatch.png'}[name], {'FloorPaintYellow': col('#ffc21a'), 'FloorPaintWhite': col('#d9dcd6')}.get(name), alpha=True)
        I['Metallic'].default_value, I['Roughness'].default_value = 0, .65; m.surface_render_method = 'BLENDED'
    elif name == 'FloorCoatGrey': base(col('#6f7375'), 0, .95)
    elif name == 'StatusLED': base((0, 0, 0), 0, 1); I['Emission Color'].default_value = (*col('#36ff7a'), 1); I['Emission Strength'].default_value = 1
    else: c, me, ro = PAINT[name]; base(col(c), me, ro)
    MATS[name] = m; return m
def finish(piece, empties={}, at=(0, 0, 0), coll=None):
    """Turn everything collected so far into Blender objects under one empty called piece; returns (root, triangles, materials)."""
    sc = bpy.context.scene; coll = coll or sc.collection; root = bpy.data.objects.new(piece, None); coll.objects.link(root); root.location = B(at); tris, used, made = 0, set(), []
    for b in OBJ.values():
        if not b.f: continue
        me = bpy.data.meshes.new(b.name); me.from_pydata([B(p - b.org) for p in b.v], [], b.f); slots = sorted(set(b.m)); used |= set(slots)
        for s in slots: me.materials.append(material(s))
        me.polygons.foreach_set('material_index', [slots.index(n) for n in b.m]); me.polygons.foreach_set('use_smooth', [True] * len(b.f))
        if HI: me.uv_layers.new(name='UVMap')
        uv = me.uv_layers.new(name='Tiling' if HI else 'UVMap')
        for l in me.loops: uv.data[l.index].uv = b.uv[l.vertex_index]
        me.normals_split_custom_set_from_vertices([B(n) for n in b.n]); me.update()
        o = bpy.data.objects.new(b.name, me); o.location = B(b.org); o.parent = root; coll.objects.link(o); made.append(o); me.calc_loop_triangles(); tris += len(me.loop_triangles)
        bad = sum(p.area < 1e-9 for p in me.polygons)
        if bad: print('  zero-area faces', b.name, bad)
    for n, p in empties.items():
        e = bpy.data.objects.new(n, None); e.empty_display_size = .1; e.location = B(p[:3]); e.parent = root; coll.objects.link(e)
        if len(p) > 3: e.rotation_euler = (0, 0, p[3])
    OBJ.clear(); return root, made, tris, sorted(used)
def unwrap(objs):
    """First UV set of the source: every part laid out with nothing overlapping. (The second set tiles the brushed steel.)"""
    for o in objs:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
