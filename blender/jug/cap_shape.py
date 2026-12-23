# THE bottle cap: white push-on peel-off cap for a 5-gallon jug. One shape for everything (jug set, loose caps, piles).
# cap(level) -> (points, faces, corner normals), metres, z up, origin = the cap's middle (.62 m up on a jug), pull tab toward -y
# (the front: +z in the game). Skirt .111 across, z -.0335 .. +.0205 (54 mm tall). The tear line starts at the tab, climbs at 45 degrees
# to just under the rim, turns there and runs on round the whole cap: pull the tab up the 45 and the cap pops off, keep pulling and
# the whole skirt comes off as one band; only the top disc stays.
#   src   source / close-ups, with the inside       hi   on the detailed jug       mid  on the middle jug       lo  far jugs and piles  (mid, lo: no lines)
#   inside: draw the hollow underside too (loose caps).  peel (src, hi): 1 = pulled up the 45, 2 = kept pulling, two thirds of the skirt off.
import math
pi = math.pi
SLANT = 1                                               # line 1 climbs to the right, seen from outside; -1 = to the left (mirrors the cap)
C45 = math.sqrt(.5)
ROUND = True                                            # the tear line runs on round the cap, under the rim
DROP = False                                            # True: also a line from the top of the 45 straight down to the bottom edge
RS, EDGE, APEX = .0545, -.0335, .0160                   # skirt radius the slant is measured on; the bottom edge; the height of the line round the cap
HALF = .0095                                            # half the tab's width, square across it
A0 = .0140 * C45 / RS                                   # where the tab's middle line meets the bottom edge: the tab's end is then at the front
LINE1 = A0 - (HALF + .0010) / C45 / RS                  # line 1 at the bottom edge: along the tab's upper side
BEND = .005; BT = BEND * math.tan(pi / 8)               # the 45 turns into the line round the cap with this radius
LINE2 = LINE1 + (APEX - EDGE) / RS                      # the corner of that turn
def shift(z): return (z - EDGE) / RS                    # how far round a 45 degree line has come at this height
def line1(z):
    y = min(z, APEX) - EDGE; H = APEX - EDGE
    if DROP or y < H - BT * C45: return LINE1 + y / RS
    return LINE1 + (H + BT - math.sqrt(max(0, BEND ** 2 - (y - H + BEND) ** 2))) / RS
def rings_at(prof, zs):                                     # extra rings of an outline at these heights
    out = [prof[0]]
    for a, b in zip(prof, prof[1:]):
        for z in sorted(zs):
            if a[1] + 1e-5 < z < b[1] - 1e-5 and a[0] > .05: out.append((a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]), z))
        out.append(b)
    return out
def fill(prof, step):                                   # extra rings on the tall wall, so the slanted lines stay round
    out = [prof[0]]
    for a, b in zip(prof, prof[1:]):
        n = math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step) if b[0] > .033 else 1
        out += [tuple(a[q] + (b[q] - a[q]) * k / n for q in (0, 1)) for k in range(1, n + 1)]
    return out
OUTER = {                                               # (radius, height) from the bottom edge, over the skirt, to the middle of the top
 'src': [(.0540, -.0335), (.0546, -.0329), (.0546, -.0290), (.0550, -.0279), (.0555, -.0268), (.0555, -.0252), (.0550, -.0241), (.0545, -.0230), (.0540, .0040), (.0536, .0175), (.0532, .0189), (.0523, .0201), (.0512, .0205),
         (.0478, .0205), (.0469, .0201), (.0463, .0187), (.0457, .0180), (.0452, .0179), (.0425, .0179), (.0395, .0179), (.0365, .0179), (.0335, .0179), (0, .0179)],
 'hi': [(.0545, -.0335), (.0545, -.0282), (.0555, -.0268), (.0555, -.0250), (.0543, -.0232), (.0535, .0175), (.0515, .0205), (.0473, .0205), (.0459, .0179), (.0400, .0179), (.0340, .0179), (0, .0179)],
 'mid': [(.0552, -.0335), (.0534, .0190), (.0520, .0205), (.0470, .0205), (.0456, .0179), (0, .0179)],
 'lo': [(.0552, -.0335), (.0532, .0205), (.0465, .0205), (.0455, .0177), (0, .0177)]}
INNER = {                                               # from the bottom edge up the inside to the middle; the small bead is what snaps on the neck
 'src': [(.0540, -.0335), (.0516, -.0335), (.0505, -.0322), (.0503, -.0300), (.0512, -.0280), (.0524, -.0268), (.0520, .0040), (.0514, .0145), (.0500, .0157), (0, .0157)],
 'hi': [(.0545, -.0335), (.0505, -.0335), (.0505, -.0300), (.0522, -.0270), (.0512, .0150), (0, .0150)],
 'mid': [(.0552, -.0335), (.0515, -.0320), (.0505, .0150), (0, .0150)],
 'lo': [(.0552, -.0335), (.0500, .0150), (0, .0150)]}
SEG = {'src': 72, 'hi': 22, 'mid': 14, 'lo': 10}
TAB = {'src': (12, 8), 'hi': (7, 4), 'mid': (3, 2), 'lo': (2, 1)}         # tab: steps down, steps across
PATH = [(.0531, .0210), (.0531, .0130), (.0533, .0050), (.0538, -.0030), (.0551, -.0120), (.0574, -.0205), (.0606, -.0285)]     # the tab's middle line: (radius, distance up the strip from the bottom edge), curving out
THICK = .0019

def along(path, t):
    """Point and downward direction at t (0..1) of a smooth curve through the path."""
    n = len(path) - 1; x = min(t * n, n - 1e-9); i = int(x); f = x - i
    P = [path[max(0, min(n, i + k))] for k in (-1, 0, 1, 2)]
    c = [.5 * (2 * P[1][a] + (P[2][a] - P[0][a]) * f + (2 * P[0][a] - 5 * P[1][a] + 4 * P[2][a] - P[3][a]) * f * f + (3 * P[1][a] - P[0][a] - 3 * P[2][a] + P[3][a]) * f ** 3) for a in (0, 1)]
    d = [.5 * ((P[2][a] - P[0][a]) + 2 * (2 * P[0][a] - 5 * P[1][a] + 4 * P[2][a] - P[3][a]) * f + 3 * (3 * P[1][a] - P[0][a] - 3 * P[2][a] + P[3][a]) * f * f) for a in (0, 1)]
    l = math.hypot(*d); return c, (d[0] / l, d[1] / l)

def cap(level='src', inside=None, peel=False):
    V, F = [], []
    inside = level == 'src' if inside is None else inside
    fine = level in ('src', 'hi')
    def P(r, a, z):
        V.append((r * math.sin(a), -r * math.cos(a), z)); return len(V) - 1
    # ---- where a point of the skirt or tab ends up when it is torn: a runs from line 1 once round the cap
    H = APEX - EDGE; TH = math.radians(38); st, ct = math.sin(TH), math.cos(TH); RHO, TURN = .009, math.radians(150); AT = LINE2 + 4.1
    if peel == 2:                                       # the free band seen from above: bends away from the cap, then curls the way it was moulded
        path, x, y, h, dt = [], .0536 * math.sin(AT), -.0536 * math.cos(AT), AT + pi, .001       # h: heading, as the angle of (cos, sin)
        for k in range(330):
            path.append((x, y, h)); d = k * dt
            bend = 1 / .012 if d < .0265 else -1 / (.036 - .010 * min(1, (d - .0265) / .2))
            h += bend * dt; x += math.cos(h) * dt; y += math.sin(h) * dt
    def S(r, a, z):                                     # radius, angle, height
        if not peel: return P(r, a, z)
        x, y = (a - LINE1) * RS, z - EDGE
        if peel == 2:
            t = (AT - a) * RS
            if t <= 0: return P(r, a, z)
            i = min(int(t / .001), len(path) - 2); f = t / .001 - i; (x0, y0, h0), (x1, y1, h1) = path[i], path[i + 1]; h = h0 + (h1 - h0) * f; off = r - .0536
            V.append((x0 + (x1 - x0) * f + off * -math.sin(h), y0 + (y1 - y0) * f + off * math.cos(h), z - .30 * t * t / (t + .06))); return len(V) - 1
        dx, dy = x - H - BT, y - H; t, c = -(dx * ct + dy * st), dx * st - dy * ct
        if t <= 0: return P(r, a, z)
        p = min(t / RHO, TURN); rest = max(0, t - RHO * TURN); a0 = LINE1 + (H + BT + c * st) / RS; am = LINE1 + (H + BT + .028 * st) / RS
        ae = am + (a0 - am) * math.exp(-t / .014); N3 = (math.sin(ae), -math.cos(ae), 0); T3 = (-ct * math.cos(ae), -ct * math.sin(ae), -st); H3 = (.0536 * math.sin(a0), -.0536 * math.cos(a0), APEX - c * ct)
        off = r - .0536; o = RHO * (1 - math.cos(p)) + rest * math.sin(p) + off * math.cos(p); q = RHO * math.sin(p) + rest * math.cos(p) - off * math.sin(p)
        V.append(tuple(h + o * n + q * e for h, n, e in zip(H3, N3, T3))); return len(V) - 1
    # ---- the angles of the columns at a height: the triangle's narrow to nothing at its tip, the others open up to match
    n = SEG[level] * (2 if peel else 1); mt = {'src': 14, 'hi': 3}.get(level, 0) if DROP else 0; g1, g2 = (.0011 / C45 / RS, .0010 / RS) if level == 'src' else (.0015 / C45 / RS, .0015 / RS)
    score, N = ({0, mt + 2}, mt + n + 4) if fine and DROP else ({0}, n + 2) if fine else (set(), n)
    L0 = line1((EDGE + APEX) / 2)
    def columns(z):
        if not fine: return [2 * pi * k / n + pi / n for k in range(n)]
        a, b = line1(z), LINE2
        if not DROP: return [L0 + o + (a - L0) * max(0, 1 - min(o, 2 * pi - o) / 1.7) for o in [0, g1] + [g1 + (2 * pi - 2 * g1) * k / n for k in range(1, n)] + [2 * pi - g1]]      # all lean along with line 1, less and less further round
        w = b - a; e1, e2 = a + min(g1, w / 2), b - min(g2, w / 2); f1, f2 = b + g2, a + 2 * pi - g1
        return [a, e1] + [e1 + (e2 - e1) * k / (mt + 1) for k in range(1, mt + 1)] + [e2, b, f1] + [f1 + (f2 - f1) * k / n for k in range(1, n)] + [f2]
    DEEP, WIDE = (.0017, .0008) if level == 'src' else (.0014, .0011)
    def depth(z): return .75 * DEEP * max(0, 1 - abs(z - APEX) / WIDE) if ROUND else 0      # of the line round the cap
    def spin(prof, flip, lines):
        if lines: prof = rings_at(fill(prof, .0030 if level == 'src' else .0130), [APEX + d for d in ((-.0035, -.0022, -.00146, -WIDE, -.0004, 0, WIDE) if level == 'src' else (-WIDE, 0, WIDE))])
        if lines and peel: prof = [p for p in prof if p[1] > APEX - 1e-6 or p[0] < .05]
        rings = []; grow = 1 if fine else 2 / (1 + math.cos(pi / n)); zt = APEX if peel else EDGE       # few flats: grow them to the round one's average width
        for i, (r, z) in enumerate(prof):
            if r == 0: rings.append([P(0, 0, z)]); continue
            if lines: zt = max(zt, z)
            d0 = depth(z) if lines else 0; d1 = max(d0, DEEP if lines and z < APEX + 1e-6 else 0)
            rings.append([P(r * grow - (d1 if k in score else d0), a, z) for k, a in enumerate(columns(zt))])
        for i in range(len(prof) - 1):
            A, B = rings[i], rings[i + 1]
            if len(B) == 1: F.append(A[::-1] if flip else A[:]); continue       # a flat end is one face
            for k in range(N):
                j = (k + 1) % N; q = [A[k], A[j], B[j], B[k]]
                if fine and lines and not {k, j} & score:                          # long slanted fields: split them so they bulge, not dent
                    d1, d2 = (sum((V[a][c] + V[b][c]) ** 2 for c in (0, 1)) for a, b in ((q[0], q[2]), (q[1], q[3])))
                    F.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]] if d1 >= d2 else [[q[0], q[1], q[3]], [q[1], q[2], q[3]]])
                else: F.append(q[::-1] if flip else q)
        return rings
    A = spin(OUTER[level], False, fine)
    if inside and not peel: spin(INNER[level], True, False)
    if peel:                                            # the disc with its torn edge, and the skirt as one long band that starts and ends at line 1
        B = spin([p for p in INNER[level] if p[1] > .0140], True, False)
        for k in range(N): j = (k + 1) % N; F.append([A[0][k], B[0][k], B[0][j], A[0][j]])
        o = [p for p in OUTER[level] if p[1] < .0176][1:]; q = [p for p in INNER[level] if p[1] < .0146][1:]
        def at(L, z): return next((a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(L, L[1:]) if a[1] <= z <= b[1]), L[0][0] if z < 0 else L[-1][0])
        top = APEX - .0001; m = 18 if level == 'src' else 6; zs = sorted({z for r_, z in o + q if z < top - .0004} | {EDGE + (APEX - .0036 - EDGE) * k / m for k in range(m + 1)} | {APEX - d for d in ((.0022, .00146, .0009, .00045, .0001) if level == 'src' else (WIDE, .0001))}); G = []
        for off in (0, 1):
            G.append([])
            for z in zs[::-1]:
                c = columns(z); c.append(c[0] + 2 * pi)
                G[-1].append([S(at(o, z) - (DEEP if k in (0, N) else depth(z)) if off == 0 else at(q, z), a, z) for k, a in enumerate(c)])
        slab(G[0], G[1], F)
    # ---- the pull tab: a tongue off the skirt's lower edge
    nt, nc = TAB[level]; out, back = [], []
    ts = [k / nt for k in range(nt + 1)] if level != 'src' else [0, .06, .12, .18, .25, .33, .43, .53, .63, .73, .82, .88, .93, .967, .988, 1.0]
    def half(t, u):                                     # half width: its lower side runs out into the triangle's bottom edge in a curve; rounded at the end
        t = (t * 6 - 1) / 5; w = HALF + (.011 * max(0, (.42 - t) / .62) ** 2 if u > 0 else 0)
        if not fine: return w * (.8 if t > .99 else 1)
        return w * (1 if t < .72 else math.sqrt(max(.10 if level == 'src' else .35, 1 - ((t - .72) / .28) ** 2 * .93)))
    def tabpt(t, u, off):
        (r, s), d = along(PATH, t); w = half(t, u) * u; s += d[0] * off; z = EDGE + (s - w) * C45
        r -= d[1] * off
        if peel and z > EDGE: r = max(r, .0524)            # its root stays hidden inside the piece
        return S(r, A0 + shift(z) + w / C45 / RS, z)
    for t in ts:
        th = THICK * (1 - .35 * t) / 2 if level != 'src' or t < 1 else THICK * .25
        out.append([tabpt(t, -1 + 2 * k / nc, th) for k in range(nc + 1)]); back.append([tabpt(t, -1 + 2 * k / nc, -th) for k in range(nc + 1)])
    slab(out, back, F, sides=level != 'lo')
    if fine:                                            # four raised grip ridges across it
        s = [(-1, 0), (-.55, .75), (0, 1), (.55, .75), (1, 0)] if level == 'src' else [(-1, 0), (0, 1), (1, 0)]
        for t in (.600, .675, .750, .825):
            w = .74 if t < .8 else .68; m = 6 if level == 'src' else 2; rows = []
            for k in range(m + 1):
                u = (-1 + 2 * k / m) * w; e = 1 if 0 < k < m or level == 'hi' else .35
                rows.append([tabpt(t + a * .0217, u, THICK * (1 - .35 * t) / 2 - .0003 + b * .0014 * e) for a, b in s])
            for A, B in zip(rows, rows[1:]):
                for k in range(len(s) - 1): F.append([A[k], A[k + 1], B[k + 1], B[k]])
            F.append(rows[0][::-1]); F.append(rows[-1][:])
    if SLANT < 0: V = [(-x, y, z) for x, y, z in V]; F = [f[::-1] for f in F]
    return finish(V, F)

def slab(a, b, F, sides=True):
    """Two grids back to back (a outside), closed round the edge."""
    n, m = len(a), len(a[0])
    for i in range(n - 1):
        for k in range(m - 1): F.append([a[i][k], a[i + 1][k], a[i + 1][k + 1], a[i][k + 1]]); F.append([b[i][k], b[i][k + 1], b[i + 1][k + 1], b[i + 1][k]])
        if sides: F.append([a[i][0], b[i][0], b[i + 1][0], a[i + 1][0]]); F.append([a[i][-1], a[i + 1][-1], b[i + 1][-1], b[i][-1]])
    if sides:
        for k in range(m - 1): F.append([a[-1][k], b[-1][k], b[-1][k + 1], a[-1][k + 1]])

def finish(V, F, angle=38):
    """Weld, then corner normals: rounded where faces meet gently, hard at real edges."""
    key = {}; ids = [key.setdefault(tuple(round(c, 6) + 0. for c in p), len(key)) for p in V]; W = list(key); G = []
    for f in F:
        g = []
        for i in f:
            if ids[i] not in g: g.append(ids[i])
        if len(g) > 2: G.append(g)
    N, at = [], {}
    for q, f in enumerate(G):
        n = [0, 0, 0]
        for i, j in zip(f, f[1:] + f[:1]):
            a, b = W[i], W[j]; n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
        l = math.sqrt(sum(c * c for c in n)) or 1e-12; N.append(([c / l for c in n], l))
        for i in f: at.setdefault(i, []).append(q)
    c0 = math.cos(math.radians(angle)); C = []
    for q, f in enumerate(G):
        for i in f:
            s = [0, 0, 0]
            for o in at[i]:
                if sum(x * y for x, y in zip(N[o][0], N[q][0])) > c0:
                    for k in range(3): s[k] += N[o][0][k] * N[o][1]
            l = math.sqrt(sum(c * c for c in s)) or 1; C.append(tuple(c / l for c in s))
    return W, G, C
def tris(F): return sum(len(f) - 2 for f in F)
if __name__ == '__main__':
    for l in SEG:
        for ins in (False, True):
            W, F, C = cap(l, ins); print(l, 'with inside' if ins else '', tris(F), 'x', [round(f(p[0] for p in W), 4) for f in (min, max)], 'y', [round(f(p[1] for p in W), 4) for f in (min, max)], 'z', [round(f(p[2] for p in W), 4) for f in (min, max)])
