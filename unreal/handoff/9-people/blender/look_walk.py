"""The maths of next/SLPeople.cpp tried on the Blender skeleton: foot slide in numbers and pictures. blender -b --python look_walk.py -- folder"""
import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from rig9 import *; import rig9
if not getattr(rig9, 'ar', None): load()
K = 2.25/1.79; WT, RT = 1.08, .70; WD, RD = 1.12*WT*K, 2.80*RT*K        # clip lengths and ground covered in one cycle, at game size
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(max(0, min(1, (x-a)/(b-a))))
def gait(v):                                                                    # v m/s in the game -> run share, stride, cycles a second
    w = sm(1.6, 3.0, v); D = WD+(RD-WD)*w; f = 1/WT+(1/RT-1/WT)*w; r = v/(D*f); s = max(.5, min(1.55, r**.5)); rate = min(r/s, 1.65); return w, s, rate, f*rate, D
ARMS = {b for b in rig9.B if any(x in b for x in ('Shoulder', 'Arm', 'Hand'))}; SP = {'Spine', 'Spine1', 'Spine2'}; CARRY = sample('Carry', 0)
CACHE = {}
def clip(c, u):
    k = (c, round(u % 1, 4)); CACHE.setdefault(k, sample(c, u % 1)); return CACHE[k]
def pose(v, yaw, u, carry=False, box=V((46, 0, 132.5)), half=30.2, ik=True, warp=True):
    w, st, *_ = gait(v); p = clip('Run', u) if w > .99 else clip('Walk', u) if w < .01 else mix(clip('Walk', u), clip('Run', u), w); p = p.copy()
    if carry: p = mix(p, CARRY, 1, ARMS); p = mix(p, CARRY, .7, SP)
    if warp:
        R = rot(UP, yaw); h = p.pos('Hips'); feet = {}
        for s in ('Left', 'Right'):
            c = p.cs(s+'Foot'); d = c.translation-h; d.z = 0; d += FWD*d.dot(FWD)*(st-1); feet[s] = (h+R@d+UP*(c.translation.z-h.z), R@c.to_quaternion())
        p.shift('Hips', -UP*.10*max(0, st-1)); p.turn('Hips', rot(UP, yaw*.6))
        for b in ('Spine', 'Spine1', 'Spine2'): p.turn(b, rot(UP, -yaw*.45/3))
        p.turn('Neck', rot(UP, -yaw*.15))
        for s, (t, q) in feet.items(): p.ik(s+'UpLeg', s+'Leg', s+'Foot', t); p.face(s+'Foot', q); feet[s] = (p.pos(s+'Foot')-t).length
        pose.miss = feet
    if carry and ik:
        for s, g in (('Left', 1), ('Right', -1)):
            t = (FWD*(box.x-12)+LEFT*g*(half+3)+UP*(box.z-2))/100/K; q = CARRY.cs(s+'Hand').to_quaternion(); p.ik(s+'Arm', s+'ForeArm', s+'Hand', t); p.face(s+'Hand', q); pose.hand = (p.pos(s+'Hand')-t).length*100*K
    return p
def slide(v, yaw=0, warp=True, N=60):
    w, st, rate, cyc, D = gait(v); cyc = cyc if warp else v/D; R = rot(UP, yaw); mv = R@FWD; out = []; miss = 0
    P = [pose(v, yaw, i/N, warp=warp) for i in range(N)]; dt = 1/(cyc*N)
    for s in ('Left', 'Right'):
        z = [min(p.pos(s+'ToeBase').z-.032, p.pos(s+'Foot').z-.09) for p in P]; lo = min(z)
        for i in range(N):
            if z[i] < lo+.02: a, b = P[i].pos(s+'ToeBase'), P[(i+1) % N].pos(s+'ToeBase'); d = (b-a)*K/dt+mv*v; d.z = 0; out.append(d.length)
    return st, rate, cyc*2, sum(out)/len(out), max(out), lo
if __name__ == '__main__':
    for v in (1.0, 1.41, 2.2, 3.58, 6.5, 7.8, 10.4): st, rate, steps, a, m, lo = slide(v); print(f'LOOK {v} m/s: run share {gait(v)[0]:.2f} stride {st:.2f} rate {rate:.2f} steps/s {steps:.1f} toe slide mean {a:.2f} max {m:.2f} m/s ({100*a/v:.0f}%) toe lowest {lo*100:.1f} cm')
    for yaw in (45, 90, -90): r = slide(6.5, yaw); print('LOOK 6.5 yaw', yaw, 'slide', round(r[3], 2), 'low', round(r[5]*100, 1))
    for v in (3.58, 6.5, 10.4):
        P = [(pose(v, 0, i/40), dict(pose.miss)) for i in range(40)]; print('LOOK leg short of target cm', v, round(max(max(m.values()) for _, m in P)*100, 1))
    for v in (1.41, 6.5):
        x = []
        for i in range(20): pose(v, 0, i/20, True); x.append(pose.hand)
        print('LOOK hand off the box cm', v, round(max(x), 1))
    out = sys.argv[sys.argv.index('--')+1]; stage(400, 500); fs = []
    bpy.ops.mesh.primitive_cube_add(size=1); bx = bpy.context.object; bx.scale = (.604/K, .404/K, .502/K)
    def row(cam_yaw, v, yaw, carry=False, back=False):
        cam(cam_yaw, .95, 8); bx.hide_render = not carry; bx.location = (0, -.46/K, 1.325/K)
        for i in range(6): pose(v, yaw, (-i if back else i)/6, carry).show(); f = f'{out}/w{len(fs)}.png'; shoot(f); fs.append(f)
    row(90, 6.5, 0); row(90, 10.4, 0); row(0, 6.5, 90); row(150, 6.5, 45); row(90, 6.5, 0, back=True); row(90, 6.5, 0, True); row(20, 6.5, 0, True); row(160, 6.5, 90, True)
    sheet(fs, 12, out+'/walk.png')
