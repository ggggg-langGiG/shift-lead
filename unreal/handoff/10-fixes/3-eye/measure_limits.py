"""Blender, background: the eye's angle limits, measured on the real pieces (parts.npz from dump_parts.py).
blender -b --factory-startup --python measure_limits.py -- <parts.npz>"""
import sys, math, numpy as np
from mathutils import Vector as V, Quaternion as Q
from mathutils.bvhtree import BVHTree
P = np.load(sys.argv[sys.argv.index('--') + 1])
def tree(n, q=None):
    v = [V(p) for p in P[n + '.v']]
    if q is not None: v = [q @ p for p in v]
    return BVHTree.FromPolygons(v, [tuple(int(i) for i in t) for t in P[n + '.t']])
X = V((1, 0, 0)); OPEN = 1.05
up, lo, ring = (tree('WatcherEye_LidUpper', Q(X, OPEN)), tree('WatcherEye_LidLower', Q(X, -OPEN)), tree('WatcherEye_Head'))
# 1. how far the ball may turn off the head's front before an open lid or the ring covers the pupil / the iris, looked at from where the ball points
def clear(az, off, rad, depth, dist):
    d = V((math.sin(off) * math.cos(az), math.cos(off), math.sin(off) * math.sin(az))); q = V((0, 1, 0)).rotation_difference(d); eye = d * dist
    for k in range(48):
        a = 2 * math.pi * k / 48; p = q @ V((rad * math.cos(a), depth, rad * math.sin(a))); w = eye - p; L = w.length; w.normalize()
        for t in (up, lo, ring):
            if t.ray_cast(p, w, L)[0] is not None: return False
    return True
for dist in (400, 550, 1500):
    for name, rad, depth in (('pupil', 30, 129), ('iris', 57.1, 133.3)):
        lim = {}
        for a in range(0, 360, 5):
            o = 0
            while o < 120 and clear(math.radians(a), math.radians(o), rad, depth, dist): o += .5
            lim[a] = o - .5
        m = min(lim, key=lim.get); print(f'LIMIT {name} from {dist} cm: least {lim[m]} deg (towards {m}), sideways {lim[0]}/{lim[180]}, up {lim[90]}, down {lim[270]}, slant {lim[45]}')
# 2. how little the head may be tipped down before the ring runs into the fixed mount
mount = tree('WatcherEye')
def head(pitch, roll=0): return Q(X, -math.radians(pitch)) @ Q(V((0, 1, 0)), math.radians(roll))
for r in (0, 15, 30, 45, 60, 75, 90):
    hit = [p for p in range(0, 91) if mount.overlap(tree('WatcherEye_Head', head(p, r)))]
    print(f'MOUNT ring and pins, hinge rolled {r}: touch at tips', (hit[0], hit[-1]) if hit else 'none', 'gaps in that' if hit and len(hit) != hit[-1] - hit[0] + 1 else '')
print('MOUNT at as-built tip 26.57:', len(mount.overlap(tree('WatcherEye_Head', head(26.57)))), 'triangle pairs')
