"""The hem bones of the vest for the Jump clip: learnt from the thighs and hem of the lead's own Idle, Walk and Run. Used by make_jump.py."""
import numpy as np
import rig9
from rig9 import *
SIDE = ('Vest', 'VestSide')
def off(p, b): m = rig9.REST[b].inverted() @ p.l[b]; q = m.to_quaternion(); q = -q if q.w < 0 else q; a = q.to_exponential_map(); return [*m.translation, *a]
def thigh(p, s):                                     # thigh direction (fwd, out) in the hips' frame, against rest
    h = p.cs('Hips').to_quaternion() @ rig9.ar.data.bones['Hips'].matrix_local.to_quaternion().inverted(); d = h.inverted() @ (p.pos(s+'Leg')-p.pos(s+'UpLeg')).normalized(); return d.dot(FWD), d.dot(LEFT)*(1 if s == 'Left' else -1)
def feats(p, s):
    o = 'Right' if s == 'Left' else 'Left'; a, b = thigh(p, s); c, _ = thigh(p, o); return [1, a, a*a, max(a, 0)**2, a**3, b, c, c*c, a*c]
def feats_w(p): (a, _), (c, _) = thigh(p, 'Left'), thigh(p, 'Right'); return [1, a, c, a*a, c*c, a*c, max(a, 0)**2, max(c, 0)**2]
def learn():
    global FIT
    P = [sample(c, i/n) for c, n in (('Idle', 12), ('Walk', 32), ('Run', 42)) for i in range(n)]; FIT = {}
    def solve(X, Y): X, Y = np.array(X), np.array(Y); w = np.linalg.solve(X.T@X+1e-4*np.eye(X.shape[1]), X.T@Y); return w, np.abs(X@w-Y).max(0)
    for s in ('Left', 'Right'):
        for k in SIDE: FIT[s+k] = solve([feats(p, s) for p in P], [off(p, s+k) for p in P])
    FIT['VestWaist'] = solve([feats_w(p) for p in P], [off(p, 'VestWaist') for p in P])
    for b, (w, e) in FIT.items(): print('HEMFIT', b, 'worst miss cm', np.round(e[:3]*100, 1), 'deg', np.round(np.degrees(e[3:]), 0))
def put(p, b, v): q = V(v[3:]); r = Q(q.normalized(), q.length) if q.length > 1e-9 else Q(); p.l[b] = rig9.REST[b] @ M.LocRotScale(V(v[:3]), r, None)
def guess(p, idle):
    o = {}
    for b, (w, _) in FIT.items():
        f = (lambda q: np.array(feats_w(q))) if b == 'VestWaist' else (lambda q, s=b[:-8] if b.endswith('Side') else b[:-4]: np.array(feats(q, s))); o[b] = (f(p)-f(idle))@w
    return o
