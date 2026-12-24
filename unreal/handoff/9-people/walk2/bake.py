"""Writes <who>-walkrun.json: the new Walk and Run as bone turns, 30 a second. WHO=crew blender -b --python bake.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gaits import *; import json
Y = M(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))); out = dict(who=rig9.WHO, speeds={k: round(v, 2) for k, v in SPEED.items()}, clips={})
for n in FN:
    P = keys(n); c = out['clips'][n] = dict(time=[i/30 for i in range(len(P))], rotation={}, translation={}, check=[list(Y@P[len(P)//3].pos(b)) for b in rig9.B])
    for b in rig9.B:
        L = [(Y@p.l[b] if rig9.PAR[b] is None else p.l[b]) for p in P]; q = [m.to_quaternion() for m in L]
        for i in range(1, len(q)):
            if q[i].dot(q[i-1]) < 0: q[i].negate()
        c['rotation'][b] = [[x.x, x.y, x.z, x.w] for x in q]
        if b == 'Hips' or 'Vest' in b: c['translation'][b] = [list(m.translation) for m in L]
out['bones'] = rig9.B; json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), rig9.WHO+'-walkrun.json'), 'w')); print('BAKED', rig9.WHO, out['speeds'], {n: len(c['time']) for n, c in out['clips'].items()})
