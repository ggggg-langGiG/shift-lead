# layout.json: where every piece of the warehouse goes, worked out from a dump of the running game (game-dump.json).
#   python3 make_layout.py game-dump.json
import json, sys, os, math
D = json.load(open(sys.argv[1])); C, W = D['C'], D['WH']; ea, ed, O = W['ea'], W['ed'], W['origin']
P = lambda a, d: (O[0] + ea[0] * a + ed[0] * d, O[1] + ea[1] * a + ed[1] * d)
AD = lambda x, z: ((x - O[0]) * ea[0] + (z - O[1]) * ea[1], (x - O[0]) * ed[0] + (z - O[1]) * ed[1])
yaw = lambda v: round(math.degrees(math.atan2(v[0], v[1])) % 360, 2)
neg = lambda v: [-v[0], -v[1]]; r4 = lambda v: round(v, 4) + 0.0
pieces = []; cnt = {}
def add(part, a, d, y, face, size=None, scale=None, **k):
    x, z = P(a, d); cnt[part] = cnt.get(part, 0) + 1
    q = dict(name=f'{part}_{cnt[part]:03d}', part=part, pos=[r4(x), r4(y), r4(z)], rotY=yaw(face), ad=[r4(a), r4(d)])
    if scale: q['scale'] = [r4(s) for s in scale]
    if size: q['size'] = [r4(s) for s in size]
    q.update(k); pieces.append(q)
ln, R, F = C['WH_LN'], C['WHR'], C['frames']; H, WW, WD = C['WH_H'], C['WH_W'], C['WH_D']
bounds = [ln['a0'] - ln['pitch'] / 2 + k * ln['pitch'] for k in range(ln['n'] + 1)]
SPAN = round(F['fp'] - R['fd'] - R['ud'], 4)
# check against the game's own upright instances
ups = next(o for o in D['out'] if o['tag'] == 'rack' and o['par'] and o['par'].get('height') == R['h']); got = sorted((round(m[12], 2), round(m[14], 2)) for m in ups['inst']); want = []
for b in bounds:
    for f in range(F['nf']):
        d = F['f0'] + f * F['fp'] + R['fd'] / 2; add('RackingFrame', b, d, 0, ed)
        for s in (-.5, .5): x, z = P(b, d + s * R['fd']); want.append((round(x, 2), round(z, 2)))
        if f + 1 < F['nf']:
            for y in R['yB']: add('RackingStepBeam', b, d + F['fp'] / 2, y, ed)
assert all(abs(p[0] - q[0]) < .02 and abs(p[1] - q[1]) < .02 for p, q in zip(got, sorted(want))) and len(got) == len(want), 'uprights differ from the game'
last = F['f0'] + (F['nf'] - 1) * F['fp'] + R['fd']
for k in range(ln['n']):
    am = ln['a0'] + k * ln['pitch']
    for d, f in ((F['f0'], neg(ed)), (last, ed)): add('RackingCrossBeam', am, d, R['yX'], f)
    add('LaneTag', bounds[k], F['f0'] - R['ud'] / 2, .55 + 1.375 / 2, neg(ed), texts={'LIVE_LaneNumber': str(k + 1), 'LIVE_LocationCode': f'L{k + 1:02d}-A1'})
# floor
for i in range(8):
    for j in range(9): add('FloorSlab_6x6', 3 + 6 * i, 3 + 6 * j, 0, [0, 1])
# walls
for dw, inn, docks in ((0, ed, C['WH_DOCKS']), (WD, neg(ed), C['WH_DOCKS_FAR'])):
    cur = .3; js = []
    for a in docks + [None]:
        e = a - C['WH_DOOR_W'] / 2 if a else WW + .3; w = e - cur; add(f'WallPier_{round(w * 1000)}', (cur + e) / 2, dw, 0, inn, [w, H, .6])
        if a: add('WallDoorHeader_4600', a, dw, 0, inn, [C['WH_DOOR_W'], H - 4.8, .6]); cur = a + C['WH_DOOR_W'] / 2
    for i in range(8): add('Foundation_6000', 3.3 + 6 * i, dw, 0, inn, [6, 1.25, .6])
cur = .3; e_in = neg(ea); y = cur
for w, part in [(3.0, 'WallPier_3000')] + [(6.0, 'WallPier_6000')] * 8 + [(2.4, 'WallPier_2400')]:
    add(part, WW, y + w / 2, 0, e_in, [w, H, .6]); y += w
    if y < WD - .4: add('WallJointStrip', WW, y, 0, e_in)
L_ = WD - .6
for i in range(9): add('Foundation_6000', WW, .3 + L_ / 9 * (i + .5), 0, e_in, [L_ / 9, 1.25, .6], [L_ / 9 / 6, 1, 1])
if WD > W['Df'] + .05: w = WD - W['Df']; add('WallPier_1500', 0, W['Df'] + .3 + w / 2, 0, ea, [w, H, .6]); add('Foundation_6000', 0, W['Df'] + .3 + w / 2, 0, ea, [w, 1.25, .6], [w / 6, 1, 1])
# openings in the wall shared with the hall
dr, wk = C['WH_DRIVE'], C['WH_WALK']
# (part's +x = the end away from the dock wall, where the posts stand)
add('DriveOpening', 0, (dr['d0'] + dr['d1']) / 2, 0, [-ed[1], ed[0]], [dr['d1'] - dr['d0'], dr['h'], 1.3])
add('WalkDoorway', 0, wk['d'], 0, ea, [wk['w'], wk['h'], .64])
# columns, lights and roof: shared pieces from the building kit
for c in W['cols']: a, d = AD((c['minx'] + c['maxx']) / 2, (c['minz'] + c['maxz']) / 2); add('ColumnYellow_11', a, d, 0, ed if d < WD / 2 else neg(ed), [.55, H, .55], solid=True)
for a in range(4, WW - 2, 6):
    for d in range(4, WD - 2, 6): add('HighBayLight', a, d, H, ed)
n, k = 14, (WW - .6) / 49
for i in range(22):
    for j in range(n): add('RoofJoist', .45 + 3.5 * k * (j + .5), 1.25 + 2.5 * i, H, ea, scale=[1, 1, k])
for a in (6, 18, 30, 42):
    for j in range(9): L9 = (WD - .6) / 9; add('RoofGirder', a, .3 + L9 * (j + .5), H, ea, scale=[L9 / 6, 1, 1])
for i in range(9):
    for j in range(4): A9, D4 = 48.05 / 9, (WD + .7) / 4; add('RoofDeck', .3 + A9 * (i + .5), -.35 + D4 * (j + .5), H, neg(ed), scale=[A9 / 5.55, 1, D4 / 13.275])
for i in range(9):
    add('RoofFascia', .3 + 48 / 9 * (i + .5), -.3, H, neg(ed), scale=[48 / 9 / 5.55, 1, 1]); add('RoofFascia', .3 + 48 / 9 * (i + .5), WD + .3, H, ed, scale=[48 / 9 / 5.55, 1, 1])
for i in range(10): w = (WD + .6) / 10; add('RoofFascia', WW + .3, -.3 + w * (i + .5), H, ea, scale=[w / 5.55, 1, 1])
# signs
NAME = {'Shipping Dock': 'ShippingDock', 'Dock': 'Dock', 'Lanes': 'Lanes', 'Outbound Staging': 'OutboundStaging', 'Put-Away Aisle': 'PutAwayAisle', 'Caution': 'ForkliftTraffic', 'Pedestrian': 'PedestrianWalkway', 'Forklifts Only': 'ForkliftsOnly', 'Warehouse': 'Warehouse', 'Production': 'ProductionFloor'}
safe = lambda s: ''.join(ch for ch in s.title() if ch.isalnum()); seen = set()
for o in D['out']:
    e = o['extra'] if 'extra' in o else None
    if not e or (o['par']['width'], o['par']['height']) != (e['w'], e['h']): continue
    nm = next(v for k, v in NAME.items() if e['lines'][0].startswith(k)); wt = dict(text=' / '.join(e['lines']), wall=e['flat'])
    if nm == 'ForkliftsOnly': e['a'], e['d'] = -.36, 6.1             # the game hangs it across the catwalk's bracket; here: flat on the wall, between two brackets
    add('SignBoard_' + nm, e['a'], e['d'], e['y'], e['face'], [e['w'], e['h'], e['t']], **wt); add('SignText_' + safe(' '.join(e['lines'])), e['a'], e['d'], e['y'], e['face'])
    if not e['flat']:
        f = e['face']; right = [f[1], -f[0]]
        for s in (-1, 1):
            p = P(e['a'], e['d']); q = AD(p[0] + right[0] * s * e['w'] * .4, p[1] + right[1] * s * e['w'] * .4); y0 = e['y'] + e['h'] / 2
            add('SignHangerClip', *q, y0, f); add('SignHangerRod', *q, y0 + .038, f, scale=[1, H - y0 - .038, 1])
pj = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parts.json')     # [width, height, depth] of each part at scale 1
SIZES = {q['name']: q['size'] for q in json.load(open(pj))} if os.path.exists(pj) else {}
SIZES.update(ColumnYellow_11=[.55, 11, .55], HighBayLight=[.84, 2.42, .84], RoofJoist=[.117, .533, 3.5], RoofGirder=[6, .55, .3], RoofDeck=[5.55, .4, 13.275], RoofFascia=[5.55, .45, .315])
slots = [dict(lane=k + 1, slot=j + 1, level=l, pos=[x, y, z]) for k, j, l, x, y, z in D['slots']]
rect = lambda a0, a1, d0, d1: dict(a=[a0, a1], d=[d0, d1])
out = dict(what='The warehouse, dumped from the running game (Real line layout). Every number is in metres.',
  coordinates=dict(world='three.js: x right, y up, z toward the front; rotY in degrees about +y (0 = the part faces +z).',
    ad='a = distance from the wall shared with the hall into the warehouse, d = distance from the near dock wall inward. world x = %g %+g*a %+g*d, z = %g %+g*a %+g*d' % (O[0], ea[0], ed[0], O[1], ea[1], ed[1]),
    unreal='Unreal is centimetres, Z up, left-handed: X = x*100, Y = z*100, Z = y*100, yaw = -rotY (glTF import already turns the mesh itself).'),
  size=dict(a=WW, d=WD, wallHeight=H, wallThickness=.6, yardBelowFloor=C['YD'], hallHeight=C['HH']), box=W['box'],
  openings=dict(drive=dr, walk=wk, wall='a = 0'), dockDoors=[dict(q, width=C['WH_DOOR_W'], height=4.8, pos=[q['x'], 0, q['z']]) for q in D['docks']],
  racking=dict(uprightSize=[R['uw'], R['h'], R['ud']], frameDepth=R['fd'], framesPerLine=F['nf'], framePitch=F['fp'], stepBeamLength=SPAN, stepBeamHeights=R['yB'], crossBeamHeight=R['yX'], linesAtA=[r4(b) for b in bounds], clearBetweenUprights=round(ln['pitch'] - R['uw'], 3)),
  storage=dict(lanes=ln['n'], slotsPerLane=ln['slots'], levels=ln['hi'], capacity=len(slots), lanePitch=ln['pitch'], slotPitch=ln['sp'], levelHeight=round(C['RACK_H'] + .02, 3), slotRotY=yaw(ed), solidBlock=W['store'],
    howItWorks='Flow-through lanes: racks go in from the back aisle (slot 20 end), come out at the front aisle (slot 1), oldest first. pos = floor point under the rack, middle.', slots=slots),
  traffic=dict(driveLineD=C['WH_DRIVE_D'], sideAislesA=C['WH_SIDE'], roadsD=C['WH_ROAD'], parkingBays=C['WH_PARK'], frontAisleD=[0, 14], backAisleD=[40, WD]),
  walkableForPlayer=dict(floor=W['floor'], doorway=W['door']), pedestrianWalkway=W['ped'],
  floorPaintIsElsewhere='Lane lines, staging boxes, walkway, hatching and lane numbers: the conveyors kit (floor markings). Dock doors, levelers, bumpers and their striped posts: the dock kit. Columns, lights and roof modules: the building kit.',
  partSizes=SIZES, counts=cnt, pieces=pieces)
s = json.dumps(out, separators=(',', ':')).replace('{"name"', '\n{"name"').replace('{"lane"', '\n{"lane"'); open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'layout.json'), 'w').write(s)
print(cnt, len(pieces), SPAN, len(s))
