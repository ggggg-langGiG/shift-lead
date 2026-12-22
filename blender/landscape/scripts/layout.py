"""Writes layout.json from the forest dumped out of the running game (dump.json).  python layout.py dump.json"""
import sys, json, math, random, os
d = json.load(open(sys.argv[1])); F = d['F']; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); G = -1.2; r2 = lambda *a: [round(x, 3)+0 for x in a]
REF = {'pine': 14, 'spruce': 19, 'sapling': 4.5, 'leafy-a': 11.5, 'leafy-b': 11.5, 'birch': 10.5}
trees = []
for i, t in enumerate(F['trees']):
    k = t['k']; b = t['t']; s = t['h']/REF[k]; name = k if k != 'pine' else ('pine-a', 'pine-b')[int(abs(b[0]*7.3+b[2]*3.1)) % 2]
    trees.append([name, *r2(b[0], G, b[2], b[6], s), t['c'], b[7], round(b[8], 2)])
bushes = [[('bush-a', 'bush-b')[i % 2], *r2(b[0], G, b[2], b[6], b[3], b[4], b[5]), b[7], round(b[8], 2)] for i, b in enumerate(F['bushes'])]
hills = [[('hill-a', 'hill-b')[i % 2], *r2(h['p'][0], -2.2, h['p'][2], h['ry'], h['s'][0]/100, h['s'][1]/40, h['s'][2]/100), '#'+h['c']] for i, h in enumerate(d['HILL'])]
clouds = [[('cloud-a', 'cloud-b')[i % 2], *r2(*c['p'], (i*2.4) % 6.283, .8+.45*((i*.618) % 1))] for i, c in enumerate(d['CLOUD'])]
# new small stuff the game doesn't have: grass tufts and rocks along the edge of the clearing, off everything paved
B = [b for b in (F['hall'], F['wb']) if b]; fr = d['front']; R = random.Random(4)
outside = lambda x, z: min(math.hypot(max(b['x0']-x, x-b['x1'], 0), max(b['z0']-z, z-b['z1'], 0)) for b in B)
def road(x, z, m):
    for S in F['SIDES']:
        u, v = (x, z) if F['alongX'] else (z, x); v = S['sg']*(v-S['wl'])
        if v >= -1 and ((v < 30+m and any(a-m < u < b+m for a, b in S['courts'])) or any(abs(u-o) < 5.5+m for o in S['open'])): return True
    return False
def lot(x, z, m):
    if not fr: return False
    dx, dz = x-fr['x'], z-fr['z']; a = dx*fr['t'][0]+dz*fr['t'][1]; b = dx*fr['n'][0]+dz*fr['n'][1]; return abs(a) < 19.6+m and -28.2-m < b < 1
grid = {}
for t in trees: grid.setdefault((int(t[1]//4), int(t[3]//4)), []).append((t[1], t[3]))
clear = lambda x, z, m: all(math.hypot(x-a, z-b) > m for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in grid.get((int(x//4)+i, int(z//4)+j), []))
extra = []
while len(extra) < 1000:
    b = R.choice(B); x, z = R.uniform(b['x0']-26, b['x1']+26), R.uniform(b['z0']-26, b['z1']+26); q = outside(x, z)
    if lot(x, z, 13) and not lot(x, z, .8) and R.random() < .8: q = 9
    if not 7 < q < 24 or road(x, z, 1) or lot(x, z, .8) or not clear(x, z, .7) or R.random() > (1 if q > 9 else .35): continue
    extra.append([R.choices(('grass-short', 'grass-tall', 'rock-a', 'rock-b', 'rock-c'), (60, 34, 1, 2, 3))[0], *r2(x, G-.08, z, R.uniform(0, 6.283), R.uniform(.7, 1.35)), R.choice(('#4f8a2e', '#5c9440', '#3f7a28', '#6b8f36'))])
for e in extra:
    if e[0].startswith('rock'): e[6] = '#ffffff'
N = lambda i: {k: v for k, v in ((k, sum(1 for t in i if t[0] == k)) for k in sorted({t[0] for t in i}))}
doc = {'_about': 'Where every tree, bush, hill and cloud stands. Game frame: metres, x right, y up, z toward the truck docks, right-handed (three.js). ry = turn about y in radians. Trees scale evenly by "scale". crown / bark = hex tint used as plain numbers (hex/255), times "bright". For Unreal (same turn its glTF import gives the meshes): X = x*100, Y = z*100, Z = y*100 (cm), yaw = -ry in degrees; put each kind in a Foliage / HISM component.',
 'source': 'final/js/scene.js buildForest, dumped from the running game (fixed random seed 91: the same woods every time, but it changes if the hall, warehouse, doors or parking lot move)', 'groundY': G, 'grassY': -1.28, 'forestCentre': [F['mx'], F['mz']], 'forestRadius': 185,
 'counts': {**N(trees), **N(bushes)},
 'treeColumns': ['kind', 'x', 'y', 'z', 'ry', 'scale', 'crown', 'bark', 'bright'], 'trees': trees,
 'bushColumns': ['kind', 'x', 'y', 'z', 'ry', 'scaleX', 'scaleY', 'scaleZ', 'crown', 'bright'], 'bushes': bushes,
 'hillColumns': ['kind', 'x', 'y', 'z', 'ry', 'scaleX', 'scaleY', 'scaleZ', 'tint'], 'hills': hills, 'hillNote': 'the game rolls hills and clouds afresh every load; this is one fixed set',
 'cloudColumns': ['kind', 'x', 'y', 'z', 'ry', 'scale'], 'clouds': clouds,
 'treeLine': {'pieces': ['treeline-ring-near', 'treeline-ring-far'], 'position': [F['mx'], G, F['mz']], 'note': 'already have the gaps for the present truck lanes'},
 'treeShadow': {'piece': 'tree-shadow', 'note': 'one under each tree (browser only): y -1.245, scale = 1.25 x crown radius, moved .25 / .15 of that radius in x / z', 'crownRadiusTimesHeight': {'pine': .23, 'spruce': .15, 'leafy': .3, 'birch': .18}},
 'sky': {'_about': 'drawn by code (setDay), not a model: use SkyAtmosphere / directional light in Unreal', 'sunrise': 6, 'sunset': 17.75, 'dayTop': '#2b66c6', 'dayHorizon': '#abd0f0', 'nightTop': '#03050d', 'nightHorizon': '#0b1228', 'warmHorizon': '#ff9a5a', 'domeRadius': 520, 'stars': 500, 'sunRadius': 15, 'moonRadius': 8, 'shift': '18:00 to 06:00'},
 'suggestedColumns': ['kind', 'x', 'y', 'z', 'ry', 'scale', 'tint'], 'suggestedNote': 'NOT in the game: grass tufts and rocks along the edge of the clearing, clear of everything paved; optional', 'suggested': extra}
s = json.dumps(doc, separators=(',', ':')); s = s.replace('],[', '],\n['); open(OUT+'/layout.json', 'w').write(s); print(doc['counts'], N(extra), len(s))
