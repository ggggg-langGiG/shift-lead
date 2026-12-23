# The jug's moulded bottom, as a stretch-blown bottle has it: rounded heel, a standing ring, eight shallow ribs running up into a
# pushed-in middle, and dead centre the thicker preform disc with its gate nub. base(level, ring) -> (points, faces, corner normals);
# ring = the wall outline's own lowest points (so the two close without a gap). z up, looks down.
import math
from cap_shape import finish
pi = math.pi
def floor(r):                                           # height of the smooth bottom at radius r
    P = [(0, .0420), (.030, .0416), (.048, .0394), (.070, .0335), (.092, .0245), (.108, .0155), (.122, .0050), (.134, 0)]
    for (a, za), (b, zb) in zip(P, P[1:]):
        if r <= b: t = (r - a) / (b - a); return za + (zb - za) * t
    return 0
RIB = .0135                                             # how far a rib stands out of the push-up
def ribh(r):
    if r < .040 or r > .130: return 0
    return RIB * min(1, (r - .040) / .022, (.130 - r) / .026) ** .8
#          (radius, height or None = floor, points round, ribbed)
RINGS = {
 'src': [(.1315, .0003, 96, 1), (.128, None, 96, 1), (.124, None, 96, 1), (.117, None, 96, 1), (.110, None, 96, 1), (.101, None, 96, 1), (.092, None, 96, 1), (.081, None, 96, 1), (.070, None, 96, 1), (.059, None, 96, 1), (.050, None, 96, 1), (.043, None, 96, 1),
         (.0385, .0407, 48, 0), (.0365, .0395, 48, 0), (.0345, .0387, 48, 0), (.0310, .0385, 48, 0), (.0285, .0390, 48, 0), (.0265, .0402, 48, 0), (.0240, .0407, 48, 0), (.0110, .0409, 24, 0), (.0092, .0404, 24, 0), (.0086, .0393, 24, 0), (.0083, .0361, 24, 0), (.0076, .0351, 24, 0), (.0060, .0346, 24, 0), (0, .0345, 1, 0)],
 'hi': [(.124, None, 56, 1), (.110, None, 56, 1), (.092, None, 56, 1), (.066, None, 56, 1), (.045, None, 56, 1),
        (.0375, .0407, 16, 0), (.0345, .0383, 16, 0), (.0290, .0383, 16, 0), (.0260, .0407, 16, 0), (.0100, .0409, 10, 0), (.0085, .0357, 10, 0), (.0065, .0347, 10, 0), (0, .0347, 1, 0)],
 'mid': [(.122, .0050, 16, 1), (.095, None, 16, 1), (.055, None, 16, 1), (.036, .0383, 10, 0), (.028, .0407, 10, 0), (.0110, .0407, 6, 0), (.0085, .0347, 6, 0), (0, .0347, 1, 0)],
 'lo': [(.124, .0035, 16, 1), (.085, None, 16, 1), (.044, .0398, 8, 0), (.035, .0365, 8, 0), (.026, .0400, 8, 0), (.0110, .0390, 5, 0), (.0100, .0330, 5, 0), (0, .0330, 1, 0)]}
def base(level, ring):
    look = {}                                           # coarse versions: the ribs live in the shading, see below
    V = [tuple(p) for p in ring]; F = []; rings = [list(range(len(V)))]
    for r, z, n, rib in RINGS[level]:
        ids = []
        for k in range(n):
            a = 2 * pi * (k + .5 * (n == 16)) / n; c = .5 + .5 * math.cos(8 * a); s = {96: max(0, c * 1.7 - .7) ** .8, 56: c ** 2, 16: .5}.get(n, 0) if rib else 0
            zz = floor(r) if z is None else z
            p = (r * math.cos(a), r * math.sin(a), max(.0004, zz - ribh(r) * s)); ids.append(len(V)); V.append(p)
            if n == 16:                                 # its 16 points sit on the ribs' flanks, each leaning the way the flank does: smooth shading then rolls over rib and valley
                fr = max(-.75, (floor(r + .012) - floor(r - .012)) / .024); ft = (.85 if r < .11 else .5) * (1 if math.sin(8 * a) > 0 else -1)
                v = (fr * math.cos(a) - ft * math.sin(a), fr * math.sin(a) + ft * math.cos(a), -1); l = math.sqrt(sum(c * c for c in v)); look[tuple(round(c, 6) + 0. for c in p)] = tuple(c / l for c in v)
        rings.append(ids)
    for A, B in zip(rings, rings[1:]):                  # sew ring to ring, whatever their counts
        a, b = len(A), len(B)
        if b == 1: F.append(A[::-1]); continue          # the nub's flat end
        if a == b:
            for k in range(a):                          # (cut each side of a rib the same way, so it looks even)
                q = (k + 1) % a
                if math.sin(8 * 2 * pi * (k + .5) / a) > 0: F += [[A[k], B[k], A[q]], [A[q], B[k], B[q]]]
                else: F += [[A[k], B[k], B[q]], [A[k], B[q], A[q]]]
            continue
        i = j = 0
        while i < a or j < b:
            if j >= b or (i < a and (i + .5) / a <= (j + .5) / b): F.append([A[i % a], B[j % b], A[(i + 1) % a]]); i += 1
            else: F.append([A[i % a], B[j % b], B[(j + 1) % b]]); j += 1
    W, G, C = finish(V, F, {'src': 40, 'hi': 48, 'mid': 50, 'lo': 50}[level])
    q = 0                                               # on the ring it stands on, everything looks straight down
    for f in G:
        for i in f:
            if W[i][2] < 1e-6: C[q] = (0, 0, -1)
            C[q] = look.get(W[i], C[q])
            q += 1
    return W, G, C
