# THE bottle cap: white push-on peel-off cap for a 5-gallon jug. One shape for everything (jug set, loose caps, piles).
# cap(level) -> (points, faces, corner normals), metres, z up, origin = the cap's middle (.62 m up on a jug), pull tab toward -y
# (the front: +z in the game). Skirt .111 across, z -.0335 .. +.03, as before; the tab hangs to -.0575, .0635 out.
#   src   source / close-ups, with the inside       hi   on the detailed jug       mid  on the middle jug       lo  far jugs and piles
#   inside: draw the hollow underside too (loose caps).  peel=True: the tab pulled up and its strip torn free (src only).
import math
pi = math.pi
STRIP = .172                                            # half angle of the tear strip (about 19 mm wide)
HINGE = .010                                            # how far up the strip is torn when peeled
OUTER = {                                               # (radius, height) from the bottom edge, over the skirt, to the middle of the top
 'src': [(.0540, -.0335), (.0546, -.0329), (.0546, -.0290), (.0550, -.0279), (.0555, -.0268), (.0555, -.0252), (.0550, -.0241), (.0545, -.0230), (.0540, HINGE), (.0536, .0268), (.0532, .0284), (.0523, .0296), (.0512, .03),
         (.0478, .03), (.0469, .0296), (.0463, .0282), (.0457, .0275), (.0452, .0274), (.0340, .0274), (0, .0274)],
 'hi': [(.0545, -.0335), (.0545, -.0282), (.0555, -.0268), (.0555, -.0250), (.0543, -.0232), (.0535, .0272), (.0515, .03), (.0473, .03), (.0459, .0274), (.0340, .0274), (0, .0274)],
 'mid': [(.0552, -.0335), (.0534, .0285), (.0520, .03), (.0470, .03), (.0456, .0274), (0, .0274)],
 'lo': [(.0552, -.0335), (.0532, .03), (.0465, .03), (.0455, .0272), (0, .0272)]}
INNER = {                                               # from the bottom edge up the inside to the middle; the small bead is what snaps on the neck
 'src': [(.0540, -.0335), (.0516, -.0335), (.0505, -.0322), (.0503, -.0300), (.0512, -.0280), (.0524, -.0268), (.0520, HINGE), (.0514, .0240), (.0500, .0252), (0, .0252)],
 'hi': [(.0545, -.0335), (.0505, -.0335), (.0505, -.0300), (.0522, -.0270), (.0512, .0245), (0, .0245)],
 'mid': [(.0552, -.0335), (.0515, -.0320), (.0505, .0245), (0, .0245)],
 'lo': [(.0552, -.0335), (.0500, .0245), (0, .0245)]}
SEG = {'src': 58, 'hi': 22, 'mid': 14, 'lo': 10}
TAB = {'src': (12, 8), 'hi': (6, 4), 'mid': (3, 2), 'lo': (2, 1)}         # tab: steps down, steps across
PATH = [(.0532, -.0280), (.0536, -.0335), (.0547, -.0395), (.0570, -.0465), (.0597, -.0525), (.0626, -.0575)]     # the tab's middle line, curving out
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
    def bend(r, z):                                     # peeled: everything below the hinge curls out and up
        if not peel or z >= HINGE: return r, z
        s = HINGE - z; off = r - .0530; rho = .0135; m = math.radians(158); p = min(s / rho, m); rest = max(0, s - rho * m)
        return .0530 + rho * (1 - math.cos(p)) + rest * math.sin(p) + off * math.cos(p), HINGE - rho * math.sin(p) - rest * math.cos(p) + off * math.sin(p)
    def P(r, a, z, b=False):
        if b: r, z = bend(r, z)
        V.append((r * math.sin(a), -r * math.cos(a), z)); return len(V) - 1
    # ---- the angles of the columns: extra ones where the two score lines run
    if fine:
        g = .0135 if level == 'src' else .015; m = 4 if level == 'src' else 1
        cut = [-STRIP - g, -STRIP, -STRIP + g]; strip = cut + [(-STRIP + g) + 2 * (STRIP - g) * k / (m + 1) for k in range(1, m + 1)] + [-a for a in cut[::-1]]
        n = SEG[level]; a0 = STRIP + g; ang = strip + [a0 + (2 * pi - 2 * a0) * k / n for k in range(1, n)]; score = {1, len(strip) - 2}; zone = range(1, len(strip) - 2)
    else: n = SEG[level]; ang = [2 * pi * k / n + pi / n for k in range(n)]; score = set(); zone = range(0)
    N = len(ang)
    def spin(prof, flip, cutdeep):
        rings = []; grow = 1 if fine else 2 / (1 + math.cos(pi / n))       # few flats: grow them to the round one's average width
        for i, (r, z) in enumerate(prof):
            if r == 0: rings.append([P(0, 0, z)]); continue
            q0, q1 = prof[max(0, i - 1)], prof[min(len(prof) - 1, i + 1)]; l = math.hypot(q1[0] - q0[0], q1[1] - q0[1]); nr, nz = (q1[1] - q0[1]) / l, -(q1[0] - q0[0]) / l
            deep = cutdeep if r > .035 else 0
            rings.append([P(r * grow - (nr * deep if k in score else 0), a, z - (nz * deep if k in score else 0)) for k, a in enumerate(ang)])
        for i in range(len(prof) - 1):
            A, B = rings[i], rings[i + 1]
            if len(B) == 1: F.append(A[::-1] if flip else A[:]); continue       # a flat end is one face
            for k in range(N):
                if peel and k in zone and prof[i + 1][1] <= HINGE + 1e-9: continue      # torn open here
                j = (k + 1) % N; q = [A[k], A[j], B[j], B[k]]; F.append(q[::-1] if flip else q)
        return rings
    spin(OUTER[level], False, .0009)
    if inside: spin(INNER[level], True, 0)
    if peel:                                            # the torn edges of the skirt, and the strip itself with its own back
        o = [p for p in OUTER[level] if p[1] <= HINGE + 1e-9]; q = [p for p in INNER[level] if p[1] <= HINGE + 1e-9]
        for s in (-1, 1): f = [P(r, s * STRIP, z) for r, z in o] + [P(r, s * STRIP, z) for r, z in q[:0:-1]]; F.append(f[::-1] if s > 0 else f)
        F.append([P(q[-1][0], -STRIP, HINGE), P(q[-1][0], STRIP, HINGE), P(o[-1][0], STRIP, HINGE), P(o[-1][0], -STRIP, HINGE)][::-1])
        hs = [HINGE - (HINGE + .0335) * k / 18 for k in range(19)]; W = STRIP - .012; m = 6; G = []
        rad = lambda z: next((a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(o[1:], o[2:]) if a[1] <= z <= b[1]), .0546)
        for off in (0, -.0021): G.append([[P((rad(z) if off == 0 else .0541 + off), -W + 2 * W * k / m, z, True) for k in range(m + 1)] for z in hs])
        slab(G[0], G[1], F)
    # ---- the pull tab: a tongue off the skirt's lower edge
    nt, nc = TAB[level]; out, back = [], []
    ts = [k / nt for k in range(nt + 1)] if level != 'src' else [0, .1, .2, .32, .44, .56, .68, .78, .86, .92, .96, .985, 1.0]
    def half(t):                                        # half width: flares into the skirt, rounded at the end
        w = .0095 + .0022 * max(0, 1 - t / .28) ** 2
        if not fine: return w * (.8 if t > .99 else 1)
        return w * (1 if t < .72 else math.sqrt(max(.10 if level == 'src' else .35, 1 - ((t - .72) / .28) ** 2 * .93)))
    def tabpt(t, u, off):
        (r, z), d = along(PATH, t); nr, nz = -d[1], d[0]; w = half(t) * u
        return P(r + nr * off, w / .0565, z + nz * off, True)
    for t in ts:
        th = THICK * (1 - .35 * t) / 2 if level != 'src' or t < 1 else THICK * .25
        out.append([tabpt(t, -1 + 2 * k / nc, th) for k in range(nc + 1)]); back.append([tabpt(t, -1 + 2 * k / nc, -th) for k in range(nc + 1)])
    slab(out, back, F, sides=level != 'lo')
    if fine:                                            # four raised grip ridges across it
        s = [(-1, 0), (-.55, .75), (0, 1), (.55, .75), (1, 0)] if level == 'src' else [(-1, 0), (0, 1), (1, 0)]
        for t in (.46, .58, .70, .82):
            w = .74 if t < .75 else .66; m = 6 if level == 'src' else 2; rows = []
            for k in range(m + 1):
                u = (-1 + 2 * k / m) * w; e = 1 if 0 < k < m or level == 'hi' else .35
                rows.append([tabpt(t + a * .034, u, THICK * (1 - .35 * t) / 2 - .0003 + b * .0014 * e) for a, b in s])
            for A, B in zip(rows, rows[1:]):
                for k in range(len(s) - 1): F.append([A[k], A[k + 1], B[k + 1], B[k]])
            F.append(rows[0][::-1]); F.append(rows[-1][:])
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
