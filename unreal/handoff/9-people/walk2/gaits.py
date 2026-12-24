"""The new Walk and Run (a plain work jog made for the game's normal speed). WHO=lead (default), crew or driver.
Left foot lands at 0, right at .5, everything stays in place: same rules as the clips they replace."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
import rig9; from rig9 import *; import numpy as np
if not getattr(rig9, 'ar', None): load()
import jump_hem
ORIG = sample; REST_ = Pose({b: m.copy() for b, m in rig9.REST.items()}); IDLE = ORIG('Idle', 0); K = REST_.pos('LeftUpLeg').z/.93
RQ = {b: REST_.cs(b).to_quaternion() for b in rig9.B}; RP = {b: REST_.pos(b) for b in rig9.B}; jump_hem.learn(); TH = [jump_hem.thigh(ORIG(c, i/20), s) for c in ('Walk', 'Run') for i in range(20) for s in ('Left', 'Right')]; THMIN, THMAX = min(t[0] for t in TH), max(t[0] for t in TH)
# T seconds, v cm/s, st: share of the cycle on the floor, zc: where in the stride the foot passes under the hips; strike and off: degrees of the foot at landing and push-off
# air: (share of the cycle, ankle cm ahead of the hips, ankle height, toes down); all lengths for a 1.80 m person
WALK = dict(T=1.0, v=140., st=.61, zc=.285, strike=16, off=36, foot=10.2, toeout=6, air=[(.70, -31, 19.5, 40), (.80, -2, 16.5, 14), (.90, 27, 12.5, -10)],
            drop=2.4, bob=1.6, bobat=.30, sway=1.2, yaw=3.0, chest=3.0, tip=1.2, lean=(2, 5), head=2, arm=(-3, 19), elbow=(24, 8), out=11, wide=(3, 11), hand=.75, lag=.02)
RUN = dict(T=.60, v=520., st=.285, zc=.112, strike=6, off=44, foot=9.6, toeout=5, air=[(.40, -51, 32, 68), (.56, -24, 40, 62), (.72, 19, 31, 18), (.87, 41, 17, -8)],
           drop=6.0, bob=2.6, bobat=.39, sway=.8, yaw=4.0, chest=4.5, tip=1.3, lean=(5, 8), head=2.5, arm=(-13, 25), elbow=(68, 7), out=14, wide=(-2, 13), hand=.85, lag=.03)
SPEED = {'Walk': WALK['v']*K, 'Run': RUN['v']*K}
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def periodic(x, y):                                  # smooth closed curve through the points; x runs from 0 to 1, last = first
    x, y = np.array(x, float), np.array(y, float); n = len(x)-1; h = np.diff(x); d = np.diff(y)/h; A = np.zeros((n, n)); r = np.zeros(n)
    for i in range(n): p = (i-1) % n; A[i, p] += h[i]; A[i, i] += 2*(h[p]+h[i]); A[i, (i+1) % n] += h[p]; r[i] = 3*(h[i]*d[p]+h[p]*d[i])
    m = np.linalg.solve(A, r); m = np.append(m, m[0])
    def f(u): u = u % 1; i = min(n-1, np.searchsorted(x, u, 'right')-1); t = (u-x[i])/h[i]; return y[i]*(1+2*t)*(1-t)**2+m[i]*h[i]*t*(1-t)**2+y[i+1]*t*t*(3-2*t)+m[i+1]*h[i]*t*t*(t-1)
    return f
def curves(g):
    heel, ball, an = np.array([-6.8, 0]), np.array([11.7, 3.2]), np.array([0, 9.]); ph, Z, Y, A = [], [], [], []
    for u in np.linspace(0, g['st'], 26):
        f = u/g['st']; a = -g['strike']*(1-ss(0, .22, f)) if f < .22 else g['off']*ss(.45, 1.12, f)/ss(.45, 1.12, 1); pv = heel if a < 0 else ball; r = np.radians(-a); d = an-pv; q = pv+np.array([d[0]*np.cos(r)-d[1]*np.sin(r), d[0]*np.sin(r)+d[1]*np.cos(r)])
        ph.append(u); Z.append(g['v']*g['T']*(g['zc']-u)+q[0]); Y.append(q[1]); A.append(a)
    for u, z, y, a in g['air']: ph.append(u); Z.append(z); Y.append(y); A.append(a)
    ph.append(1); Z.append(Z[0]); Y.append(Y[0]); A.append(A[0]); return [periodic(ph, q) for q in (Z, Y, A)]
_o = bpy.data.objects[rig9.NAME+'_hi']; _g = {g.index: g.name for g in _o.vertex_groups}; SHOE = {}
for _v in _o.data.vertices:                          # the soles, to stand them on the floor whatever the foot does
    _w = {_g[x.group]: x.weight for x in _v.groups}
    if _v.co.z < .035*K:
        for _s in ('Left', 'Right'):
            _t = _w.get(_s+'ToeBase', 0); _f = _w.get(_s+'Foot', 0)
            if _t+_f > .9: SHOE.setdefault(_s, []).append((*_v.co, _t/(_t+_f)))
SHOE = {s: np.array(v) for s, v in SHOE.items()}; FLOOR = min(v[:, 2].min() for v in SHOE.values())
def sole(p, s):                                      # lowest point of the shoe in this pose, m above the floor
    a = SHOE[s]; co = np.c_[a[:, :3], np.ones(len(a))]; z = [co@np.array(p.cs(b)@rig9.ar.data.bones[b].matrix_local.inverted())[2] for b in (s+'Foot', s+'ToeBase')]; return (z[0]*(1-a[:, 3])+z[1]*a[:, 3]).min()-FLOOR
def frame(a, b): a = a.normalized(); b = (b-a*b.dot(a)).normalized(); c = a.cross(b); return M((a, b, c)).transposed()
def arm(p, s, swing, out, elbow, wide, body):        # swing forward, away from the ribs, bend, forearm outwards: degrees, in the turn of the chest
    sg = 1 if s == 'Left' else -1; up = body @ rot(FWD, 0) @ (rot(LEFT, -swing) @ (rot(FWD, -out*sg) @ -UP)); a0, f0 = RP[s+'ForeArm']-RP[s+'Arm'], RP[s+'Hand']-RP[s+'ForeArm']
    if up.dot(body@LEFT)*sg < 0: up = body @ (rot(LEFT, -swing) @ (rot(FWD, out*sg) @ -UP))
    fore = body @ (rot(LEFT, -swing-elbow) @ -UP+LEFT*sg*math.tan(math.radians(wide))).normalized(); h0, h1 = a0.cross(f0), up.cross(fore)
    p.face(s+'Arm', (frame(up, h1) @ frame(a0, h0).transposed()).to_quaternion() @ RQ[s+'Arm']); q = (frame(fore, h1) @ frame(f0, h0).transposed()).to_quaternion(); p.face(s+'ForeArm', q @ RQ[s+'ForeArm']); p.face(s+'Hand', q @ RQ[s+'Hand'])
FIST = ORIG('Run', 0)
def make(g):
    C = curves(g); c = lambda x: math.cos(2*math.pi*x); k = K/100; short = []
    def pose(u):
        p = REST_.copy(); y = -g['yaw']*c(u-.02); ch = g['chest']*c(u-.02-g['lag']); tip = g['tip']*c(u-g['st']/2); lh, lc = g['lean']
        p.shift('Hips', UP*k*(-g['drop']+g['bob']*c(2*(u-g['bobat'])))+LEFT*k*g['sway']*c(u-g['st']/2)+FWD*k*.5)
        for b, w in (('Hips', 0), ('Spine', .3), ('Spine1', .7), ('Spine2', 1)):
            q = rot(UP, y*(1-w)+ch*w)@rot(FWD, -tip*(1-w)*1.)@rot(LEFT, lh*(1-w)+lc*w); p.face(b, q@RQ[b])
        p.face('Neck', rot(UP, ch*.3)@rot(LEFT, (lc+g['head'])/2+2)@RQ['Neck']); p.face('Head', rot(LEFT, g['head'])@RQ['Head']); body = rot(UP, ch)
        for s, o, sg in (('Left', 0, 1), ('Right', .5, -1)):
            z, h, a = (f(u-o) for f in C); q = rot(UP, g['toeout']*sg)@rot(LEFT, a); t = V((sg*g['foot']*k, -z*k+RP['Hips'].y*0, h*k)); p.ik(s+'UpLeg', s+'Leg', s+'Foot', t, .9985); short.append((p.pos(s+'Foot')-t).length*100); p.face(s+'Foot', q@RQ[s+'Foot'])
            w = (u-o) % 1; bend = max(0, a)*(1 if w <= g['st'] else max(0, 1-(w-g['st'])/.08)) if w < g['st']+.08 else 0; p.turn(s+'ToeBase', rot(rot(UP, g['toeout']*sg)@LEFT, -bend)); low = sole(p, s)
            if low < 0: q = p.cs(s+'Foot').to_quaternion(); p.ik(s+'UpLeg', s+'Leg', s+'Foot', p.pos(s+'Foot')-UP*low, .9985); p.face(s+'Foot', q)
            p.l[s+'Shoulder'] = IDLE.l[s+'Shoulder'].copy(); p.turn(s+'Shoulder', rot(FWD, 3*sg)); sw = -c(u-o-g['lag']); m, am = g['arm']; e, ea = g['elbow']; arm(p, s, m+am*sw, g['out'], e+ea*sw, g['wide'][1]+(g['wide'][0]-g['wide'][1])*(.5+.5*sw), body)
            for b in rig9.B:
                if b.startswith(s+'Hand') and b != s+'Hand': p.l[b] = M.LocRotScale(p.l[b].translation, IDLE.l[b].to_quaternion().slerp(FIST.l[b].to_quaternion(), g['hand']), None)
        for b, v in guess(p).items(): jump_hem.put(p, b, v*HEM)
        return p
    pose.short = short; return pose
HEM = 1.
def guess(p):                                        # never further than the thighs went in the clips the hem was learnt from
    o = jump_hem.thigh; jump_hem.thigh = lambda q, s: (lambda t: (min(max(t[0], THMIN), THMAX), t[1]))(o(q, s))
    try: return jump_hem.guess(p, IDLE)
    finally: jump_hem.thigh = o
FN = {'Walk': make(WALK), 'Run': make(RUN)}; LEN = {'Walk': WALK['T'], 'Run': RUN['T']}; KEYS = {}
def keys(n):
    if n not in KEYS: N = round(LEN[n]*30); KEYS[n] = [FN[n](i/N) for i in range(N)]; KEYS[n].append(KEYS[n][0].copy())
    return KEYS[n]
def at(n, u): P = keys(n); x = (u % 1)*(len(P)-1); i = int(x); return mix(P[i], P[min(i+1, len(P)-1)], x-i)     # what the game reads: straight lines between 30 keys a second
