"""The posing of SLPeople.cpp on the Blender skeleton, old numbers and new. v in game cm/s."""
from gaits import *; import gaits
SIZE = 1.25; OK = {'lead': (113.4, 285.), 'crew': (115.7, 290.7), 'driver': (110.6, 277.9)}[rig9.WHO]
OLD = dict(walk=OK[0], run=OK[1], T=(32/30, .70), lo=160, hi=300, most=1.55, rate=1.65, share=.5, drop=10, get=lambda c, u: ORIG(c, u % 1))
NEW = dict(walk=SPEED['Walk'], run=SPEED['Run'], T=(LEN['Walk'], LEN['Run']), lo=220, hi=420, most=1.55, rate=1.65, share=.4, drop=10, get=at, feet=True)
def sm(a, b, x): t = max(0, min(1, (x-a)/(b-a))); return t*t*(3-2*t)
def pace(G, v):
    w = sm(G['lo'], G['hi'], v); cover = (G['walk']*G['T'][0]*(1-w)+G['run']*G['T'][1]*w)*SIZE; beat = (1-w)/G['T'][0]+w/G['T'][1]; more = v/(cover*beat); st = max(.5, min(G['most'], more**G['share'])); r = min(more/st, G['rate']); return w, st, r, beat*r
ARMS = {b for b in rig9.B if any(x in b for x in ('Shoulder', 'Arm', 'Hand'))}; CARRY = ORIG('Carry', 0); CACHE = {}
def posed(G, v, yaw, u, carry=False):
    w, st, *_ = pace(G, v)
    def clip(c):
        k = (id(G), c, round(u % 1, 4))
        if k not in CACHE: CACHE[k] = G['get'](c, u)
        return CACHE[k]
    p = clip('Run') if w >= 1 else clip('Walk') if w <= 0 else mix(clip('Walk'), clip('Run'), w); p = p.copy(); R = rot(UP, yaw); h = p.pos('Hips'); feet = {}; own = {s: p.cs(s+'Foot') for s in ('Left', 'Right')}
    if G.get('feet') and 0 < w < 1:                   # between walk and run the shoes go halfway too: mixing the turns of the joints alone puts them through the floor
        for s in own: a, b = clip('Walk').cs(s+'Foot'), clip('Run').cs(s+'Foot'); own[s] = M.LocRotScale(a.translation.lerp(b.translation, w), a.to_quaternion().slerp(b.to_quaternion(), w), None)
    for s in ('Left', 'Right'): c = own[s]; d = c.translation-h; d.z = 0; d += FWD*d.dot(FWD)*(st-1); feet[s] = (h+R@d+UP*(c.translation.z-h.z), R@c.to_quaternion())
    p.shift('Hips', -UP*G['drop']/100*max(0, st-1))
    if yaw:
        p.turn('Hips', rot(UP, yaw*.6)); [p.turn(b, rot(UP, -yaw*.45/3)) for b in ('Spine', 'Spine1', 'Spine2')]; p.turn('Neck', rot(UP, -yaw*.15))
    posed.miss = 0
    for s, (t, q) in feet.items(): p.ik(s+'UpLeg', s+'Leg', s+'Foot', t); p.face(s+'Foot', q); posed.miss = max(posed.miss, (p.pos(s+'Foot')-t).length*100)
    if carry:
        p = mix(p, CARRY, 1, ARMS); p = mix(p, CARRY, .7, {'Spine', 'Spine1', 'Spine2'})
        for s, g in (('Left', 1), ('Right', -1)): t = (FWD*(46-12)+LEFT*g*33.2+UP*130.5)/100/SIZE; p.ik(s+'Arm', s+'ForeArm', s+'Hand', t); p.face(s+'Hand', CARRY.cs(s+'Hand').to_quaternion()); posed.hand = (p.pos(s+'Hand')-t).length*100*SIZE
    return p
def slide(G, v, yaw=0, carry=False, N=60):           # same yardstick as blender/look_walk.py: the toe joint, while the shoe is within 2 cm of its lowest
    cyc = pace(G, v)[3]; mv = rot(UP, yaw)@FWD; P = []; miss = 0
    for i in range(N): P.append(posed(G, v, yaw, i/N)); miss = max(miss, posed.miss)
    out = []; dt = 1/(cyc*N); low = 9
    for s in ('Left', 'Right'):
        z = [min(p.pos(s+'ToeBase').z-RP[s+'ToeBase'].z, p.pos(s+'Foot').z-RP[s+'Foot'].z) for p in P]; lo = min(z); low = min(low, lo)
        for i in range(N):
            if z[i] < lo+.02: d = (P[(i+1) % N].pos(s+'ToeBase')-P[i].pos(s+'ToeBase'))*SIZE*100/dt+mv*v; d.z = 0; out.append(d.length)
    return 100*np.mean(out)/v, low*100*SIZE, miss*SIZE
