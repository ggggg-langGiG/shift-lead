"""Where every piece stands on the game's "Real line" layout, in the game's metres (x, z on the floor, yaw about +y).
Same sums as buildRackLine (js/scene.js) and mRobot (js/machines.js). Writes placement.json."""
import math, json, os
P_ = [[406, 720], [406, 570], [876, 570], [876, 720]]                  # rackPath().pts of the Real line, map units (20 a metre)
N, D = (0, 1), (1, 0); T1, T2, END, H, RP = 150, 620, 770, 19, 38
USL, LSL = [16, 112, 150, 188, 226, 264], [468, 506, 544, 582, 620, 754]
W = lambda p: (p[0] / 20 - 25, p[1] / 20 - 15.5)
def at(u):
    if u <= T1: return W((P_[0][0], P_[0][1] - u))
    if u <= T2: return W((P_[1][0] + u - T1, P_[1][1]))
    return W((P_[2][0], P_[2][1] + u - T2))
def direction(u): return (0, -1) if u <= T1 else D if u <= T2 else N
out = []
def add(part, x, z, yaw, y=0, id='', scale=1): out.append(dict(part=part, id=id, x=round(x, 4), y=y, z=round(z, 4), yaw=round(math.atan2(math.sin(yaw), math.cos(yaw)), 6), **({'scale': scale} if scale != 1 else {})))
along = lambda d: math.atan2(-d[1], d[0])                              # yaw that turns local +x to a direction
facing = lambda d: math.atan2(d[0], d[1])                              # yaw that turns local +z to a direction
for k, x in (('unload', 1), ('load', 15)):
    add('robot', x, 9, 0, id=k); add('drop-zone' if k == 'unload' else 'pick-zone', x, 9, math.pi if k == 'unload' else -math.pi / 2, id=k)
u = 2; n = 0
while u <= END - 2:
    if abs(u - T1) >= H and abs(u - T2) >= H: add('rack-roller', *at(u), along(direction(u)), id=f'r{n}'); n += 1
    u = round(u + 3.4, 4)
for (u0, u1, side) in ((0, T1 - H, 'in'), (T1 + H, T2 - H, 'straight'), (T2 + H, END, 'out')):
    m = max(1, round((u1 - u0) / RP))
    for k in range(m): mid = u0 + (u1 - u0) * (k + .5) / m; add('rack-section-straight' if side == 'straight' else 'rack-section-leg', *at(mid), along(direction(mid)), id=f'{side}{k}')
for cu, ind, name in ((T1, (0, -1), 'turn1'), (T2, D, 'turn2')):
    x, z = at(cu); add('rack-table', x, z, facing(ind), id=name)
    k = -H + 2.5
    while k <= H - 2.5 + 1e-6: add('rack-roller', x + ind[0] * k / 20, z + ind[1] * k / 20, along(ind), id=f'r{n}'); n += 1; k += 3.4
    lx = (math.cos(facing(ind)), -math.sin(facing(ind))); add('smallparts/motor-mount-turn', x + lx[0] * .6, z + lx[1] * .6, facing(ind), id=name)
    add('smallparts/gear-motor', x + ind[0] * 1.212 + lx[0] * .6, z + ind[1] * 1.212 + lx[1] * .6, facing(ind), .25, name, 1.3)
add('rack-pusher', *at(USL[5]), facing(N), id='unload')
sn = lambda u: 2 + 3.4 * math.floor((u - 2) / 3.4 + .5)
def motor(u, o, id): x, z = at(sn(u)); add('smallparts/motor-mount-roller', x, z, facing(o), id=id); add('smallparts/gear-motor', x + o[0] * 1.1, z + o[1] * 1.1, facing(o), .3, id)
# One motor per roller section (Justin): when one stops, only that section is down and there's one thing to fix. The browser
# game still has 11 (2 on each leg, 5 on the straight, 1 on each turn table).
LEG, sec = (T1 - H) / 3, (T2 - H - T1 - H) / 11                          # frame lengths; the straight's sections are 4, 3 and 4 frames
SECTIONS = [dict(id='in0', u0=0, u1=T1 - H), dict(id='turn1', u0=T1 - H, u1=T1 + H), dict(id='s0', u0=T1 + H, u1=T1 + H + 4 * sec),
            dict(id='s2', u0=T1 + H + 4 * sec, u1=T1 + H + 7 * sec), dict(id='s3', u0=T1 + H + 7 * sec, u1=T2 - H), dict(id='turn2', u0=T2 - H, u1=T2 + H), dict(id='out0', u0=T2 + H, u1=END)]
motor(T1 - H - LEG / 2, (-1, 0), 'in0'); motor(T2 + H + LEG / 2, (1, 0), 'out0')
L = (T2 - H - T1 - H) / 5
for i in (0, 2, 3):
    um = sn(T1 + H + (i + .5) * L); jt = math.floor((um - T1 - H) / sec + .5) * sec + T1 + H
    if abs(um - jt) < 4: um += 3.4 if um >= jt else -3.4
    motor(um, N, f's{i}')
RACK_SLOTS = {**{f'U{i}': at(u) for i, u in enumerate(USL)}, **{f'L{i}': at(u) for i, u in enumerate(LSL)}}
if __name__ == '__main__':
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'placement.json')
    json.dump(dict(what='Real line layout; metres; x right, y up, z toward the loading docks; yaw = radians about +y (glTF / three.js). In Unreal: X=x, Y=z, Z=y (x100 for cm), yaw = minus this, in degrees',
                   sections=[dict(id=q['id'], motor=q['id'], fromMetres=round(q['u0'] / 20, 3), toMetres=round(q['u1'] / 20, 3)) for q in SECTIONS],
                   rackSlots={k: dict(x=round(a, 3), y=.35, z=round(b, 3), yaw=0) for k, (a, b) in RACK_SLOTS.items()}, pieces=out), open(f, 'w'), indent=None, separators=(',', ':'))
    old = os.path.join(os.path.dirname(f), '..', 'work', 'old.json')
    if os.path.exists(old):                                             # check against the running game
        J = json.load(open(old)); mo = {m['id']: m for m in J['motors']}
        print('rollers', sum(p['part'] == 'rack-roller' for p in out), 'game', len(J['rollers']), 'worst', max(min(math.hypot(p['x'] - r[12], p['z'] - r[14]) for r in J['rollers']) for p in out if p['part'] == 'rack-roller'))
        for p in out:
            if p['part'] == 'smallparts/gear-motor': m = mo[p['id']]; d = math.hypot(m['x'] - p['x'], m['z'] - p['z']); print(p['id'], round(d, 4), round(math.cos(m['yaw'] - p['yaw']), 4), end=' | ')
        g = [l for l in J['rack'] if l['tag'] == 'line']
        def box(l): Q = l['P']; return [((min(Q[i::3]) + max(Q[i::3])) / 2, max(Q[i::3]) - min(Q[i::3])) for i in range(3)]
        rails = [box(l) for l in g if len(l['I']) == 36 and abs(box(l)[1][0] - .23) < 1e-3]
        print('\nrails', len(rails), 'worst section middle off', max(min(math.hypot((a[0][0] + b[0][0]) / 2 - p['x'], (a[2][0] + b[2][0]) / 2 - p['z']) for a in rails for b in rails if a is not b) for p in out if 'section' in p['part']))
