"""The front seats, shaped to the lead sitting (clip Drive at .42, .115, .21). x = 0 is the middle of the seat."""
from kit import *
TOP = spline([-.02, .06, .13, .21, .28, .36, .42, .47], [.528, .505, .490, .480, .479, .494, .511, .512])     # under his thighs
FACE = spline([.44, .52, .62, .75, .87, .98, 1.06, 1.16, 1.24], [.060, .050, .044, .044, .031, .027, .028, .022, .004])      # behind his back
def cushion(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; b = step(.215, .262, x)
    t = .97 * (y - (TOP(np.clip(z, -.02, .47)) + .045 * b * (1 - step(.30, .46, z)))); q = np.maximum(smax(smax(z - .468, -.085 - z, .01), x - .272, .06), .378 - y); return smax(t, q, .055)
def backrest(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; b = step(.205, .250, x) * step(.50, .60, y) * (1 - step(.86, 1.02, y))
    fr = z - (FACE(y) + .045 * b); bk = (FACE(y) - .098 - .012 * b) - z; w = .262 - .085 * step(.95, 1.25, y); return smax(smax(smax(fr, bk, .055), x - w, .07), smax(y - 1.225, .42 - y, .01), .07)
def headrest(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; q = np.stack([x, y - 1.352, z - .034 - .10 * (y - 1.352)], 1); s = np.array([.135, .088, .048]); r = .042; return np.linalg.norm(np.maximum(np.abs(q) - (s - r), 0), axis=1) + np.minimum((np.abs(q) - (s - r)).max(1), 0) - r
SHAPES = [(cushion, (.30, .34, -.12, .60, .50)), (backrest, (.29, .38, -.14, 1.28, .13)), (headrest, (.16, 1.24, -.05, 1.47, .12))]
def patch(fn, P, T, clips):
    """a raised panel in the other colour, out of the same surface"""
    lock = np.zeros(len(P), bool)
    for g in clips: P, T, lock = cut(fn, P, T, g, 'neg', lock=lock); P, T, lock = compact(P, T, lock)
    return P, T
