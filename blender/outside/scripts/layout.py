# out/layout.json: where the game puts every outside piece (world metres, y up; ry = turn about y in radians, three.js sense).
# Reads work/old.json, dumped from the running game (default plant layout).
import json, math, os
H = os.path.dirname(os.path.abspath(__file__)); j = json.load(open(H + '/work/old.json')); f, s = j['front'], j['side']; YG = -j['YD'] - .025; GY = -j['YD'] - .05; L = []
def P(d, a, b): return d['x'] + d['t'][0] * a + d['n'][0] * b, d['z'] + d['t'][1] * a + d['n'][1] * b
def put(piece, x, y, z, ry=0, sc=1, **k): L.append(dict(piece=piece, pos=[round(x, 4), round(y, 4), round(z, 4)], ry=round(math.atan2(math.sin(ry), math.cos(ry)), 4), scale=sc, **k))
def on(d, piece, a, b, y, r=0, **k): x, z = P(d, a, b); put(piece, x, y, z, math.atan2(-d['n'][0], -d['n'][1]) + r, **k)
W = -.3
for q in (-1, 1): on(f, 'wall-light', q * 1.2, W, 2.15); on(f, 'bollard', q * 1.95, -3.95, YG); on(f, 'entrance-planter', q * 2.75, -1.25, YG)
on(f, 'door-mat', 0, -.85, 0); on(f, 'entrance-bench', -1.6, W - .32, 0); on(f, 'trash-can', 1.72, W - .3, 0); on(f, 'ash-stand', 1.15, W - .28, 0)
on(f, 'safety-sign-board', -2.75, W, 0); on(f, 'notice-board', 2.75, W, 0); on(f, 'bike-rack', 4.3, -1.4, YG); on(f, 'entrance-sign-board', 0, W, 2.55 + 1.32)
on(s, 'butt-receptacle-wall', -1.3, W, 0); on(s, 'electrical-disconnect', -1.68, W, 0); on(s, 'smoking-sign-board', 2.72, W, 0); on(s, 'coffee-can', -1.78, -2.85, 0); on(s, 'milk-crate', -1.62, -2.12, 0, .35)
on(s, 'smoke-shelter', -4.55, -.8, GY); on(s, 'butt-receptacle-post', -2.72, -3.0, GY); on(s, 'bucket', -6.375, -.85, GY); on(s, 'ac-condenser', -7.2, -1.05, GY)
w0, w1 = ([w for w in j['weeds'] if w[0] == k] for k in (0, 1))
for i in range(len(w0) // 3):
    g = w0[3 * i:3 * i + 3] + w1[2 * i:2 * i + 2]; x, z = (sum(q[c] for q in g) / 5 for c in (1, 3)); y = sum(q[2] - .12 * q[8] for q in g) / 5; put('weed-tuft-' + 'ab'[i % 2], x, y, z, i * 2.4, round(sum(q[8] for q in g) / 5, 3))
for q in [q for q in j['butts'] if q[0] == 0]:
    a, b, c, d = q[4:8]; dx, dz = 2 * (a * b - d * c), 2 * (b * c + d * a); put('cigarette-butt', q[1] + dx * .008, q[2] - .0065, q[3] + dz * .008, math.atan2(-dz, dx))
def lamp(a, b, arm):
    x, z = P(f, a, b); d = [f['t'][k] * arm[0] + f['n'][k] * arm[1] for k in (0, 1)]; put('lot-light' if any(arm) else 'lot-light-post-top', x, YG, z, math.atan2(*d) if any(arm) else math.atan2(-f['n'][0], -f['n'][1]))
for q in (-1, 1): lamp(q * 19, -10.5, [-q * .9, 0]); lamp(q * 19, -22, [-q * .9, 0]); lamp(q * 9, -27.6, [0, .9]); lamp(q * 9, -6.8, [0, -.9])
lamp(-3.2, -4.4, [0, 0]); on(f, 'parking-lot', 0, 0, YG); put('site-paving', 0, 0, 0)
for p in j['paving']:
    if p['kind'] != 'paveL': continue
    x = (p['x0'] + p['x1']) / 2; up = p['z0'] > 0; n = round((p['z1'] - p['z0']) / 7)
    put('road-lane', x, p['y'], p['z0'] + 3.5 if up else p['z1'] - 3.5, 0 if up else math.pi, 1, repeat=dict(count=n, step=[0, 0, 7 if up else -7]))
# check: every group the game made for these props is matched by a placed piece
G = {tuple(l['pg']) for l in j['L'] if l['pg'] and l['own'][:3] in ('ENT', 'SMA')}
miss = [g for g in G if not any(math.dist(g[:3], q['pos']) < .01 and abs(math.sin((g[3] - q['ry']) / 2)) < .01 for q in L)]
print('game groups', len(G), 'not matched', miss)
cars = [dict(pos=[round(v, 3) for v in c['pos']], ry=round(c['ry'] + (math.pi if c.get('flip') else 0), 4)) for c in j['parked']]
json.dump(dict(note='World metres, y up, +y turn as in three.js (Unreal: X = x, Y = z, Z = y, yaw = -ry in degrees, x100). ground: yard y -1.25 / lot -1.225; hall floor y 0. Default plant layout; everything round the front door follows HALL.front, the smoke area follows HALL.side.',
    frontDoor=dict(x=f['x'], z=f['z'], inward=f['n'], along=f['t']), sideDoor=dict(x=s['x'], z=s['z'], inward=s['n'], along=s['t']), lampsOnWhenDark=['lot-light', 'lot-light-post-top'], pieces=L, parkedCars=cars, leadsCar=dict(pos=[round(v, 3) for v in j['mycar']['pos']], ry=round(j['mycar']['ry'], 4))), open(H + '/out/layout.json', 'w'), separators=(',', ':'))
from collections import Counter; print(Counter(q['piece'] for q in L))
