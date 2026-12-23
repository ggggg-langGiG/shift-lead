"""Writes layout.json from the forest dumped out of the running game (dump.json).  python layout.py dump.json"""
import sys, json, math, random, os
d = json.load(open(sys.argv[1])); F = d['F']; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); G = -1.2; r2 = lambda *a: [round(x, 3)+0 for x in a]
REF = {'pine-a': 14, 'pine-b': 14, 'pine-tall': 18, 'pine-slim': 12, 'pine-young': 5.5, 'spruce': 19, 'sapling': 4.5}
# All pines (the owner's wish): every leafy tree and birch of the game becomes a pine on the same spot; the game's own conifers keep their size.
# Heights are spread, neighbours get different shapes, and width, turn and green vary a little from tree to tree.
TR = random.Random(2026); GREEN = ['#2d5a30', '#28512c', '#356638', '#2f5f3a', '#24492a', '#3a6b3a', '#336034']; near_ = {}; trees = []; heights = []; changed = 0
def shape(h, x, z, pool):
    c = (int(x//6), int(z//6)); seen = [k for i in (-1, 0, 1) for j in (-1, 0, 1) for k, a, b in near_.get((c[0]+i, c[1]+j), []) if math.hypot(a-x, b-z) < 7]
    return min(pool, key=lambda k: (seen.count(k)+TR.random()*1.2)/pool[k])
for t in F['trees']:
    k = t['k']; b = t['t']; h = t['h']; x, z = b[0], b[2]; tint = t['c']
    if k in ('leafy-a', 'leafy-b', 'birch'):
        changed += 1; q = TR.random(); h = TR.uniform(4, 7) if q < .24 else TR.uniform(7, 14) if q < .84 else TR.uniform(13, 17) if q < .97 else TR.uniform(18, 22); tint = TR.choice(GREEN)
        name = shape(h, x, z, {'pine-young': 3, 'sapling': 1, 'pine-slim': 1} if h < 7 else {'pine-a': 2, 'pine-b': 2, 'pine-slim': 2, 'pine-young': .6} if h < 11 else {'pine-a': 2, 'pine-b': 2, 'pine-slim': 1.5, 'pine-tall': 2} if h < 17 else {'pine-tall': 3, 'spruce': 1})
    elif k == 'pine': name = shape(h, x, z, {'pine-a': 2.5, 'pine-b': 2.5, 'pine-slim': 1, 'pine-tall': 1.2 if h > 11 else .01})
    elif k == 'sapling': name = shape(h, x, z, {'sapling': 1, 'pine-young': 1})
    else: name = k
    near_.setdefault((int(x//6), int(z//6)), []).append((name, x, z)); heights.append(h); v = TR.uniform(.93, 1.07); w = TR.uniform(-.05, .05)
    rgb = [int(tint[i:i+2], 16) for i in (1, 3, 5)]; tint = '#'+''.join('%02x' % max(0, min(255, round(c*v*(1+e)))) for c, e in zip(rgb, (w, 0, -w)))
    trees.append([name, *r2(x, G, z, b[6], h/REF[name]), tint, b[7] if b[7] != '#e6e3da' else TR.choice(('#5a4330', '#4d3a2b', '#634a35')), round(b[8], 2), round(TR.uniform(.86, 1.16), 2)])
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
extra = []; spots = []
def nz(x, z, s, o): xi, zi = math.floor(x/s), math.floor(z/s); f = lambda t: t*t*(3-2*t); u, v = f(x/s-xi), f(z/s-zi); g = lambda i, j: random.Random((xi+i)*7919+(zi+j)*104729+o).random(); return (g(0, 0)*(1-u)+g(1, 0)*u)*(1-v)+(g(0, 1)*(1-u)+g(1, 1)*u)*v
def spot():      # somewhere on the grass between the paving and a little way into the woods
    while True:
        b = R.choice(B); x, z = R.uniform(b['x0']-30, b['x1']+30), R.uniform(b['z0']-30, b['z1']+30)
        if R.random() < .35 and fr: x, z = fr['x']+R.uniform(-34, 34), fr['z']-R.uniform(0, 44)*fr['n'][1]
        q = outside(x, z)
        if 6.6 < q and (q < 25 or lot(x, z, 14)) and not road(x, z, .8) and not lot(x, z, .7): return x, z, q
tdist = lambda x, z: min((math.hypot(x-a, z-b) for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in grid.get((int(x//4)+i, int(z//4)+j), [])), default=9)
def put(k, x, z, s, c='#ffffff'): extra.append([k, *r2(x, G-.08, z, R.uniform(0, 6.283), s), c])
WARM = ('#8ea56a', '#9cae72', '#a5a670', '#829c5c')      # game light is strong on grass: these keep the tufts in tune with the lawn
while len(spots) < 64:
    x, z, q = spot(); big = R.random()
    if tdist(x, z) < 1.5 or any(math.hypot(x-a, z-b) < (2.0 if R.random() < .3 else 6) for a, b, _ in spots): continue
    k, rad = ('rock-boulder', 1.1) if big < .13 else ('rock-mid-a', .62) if big < .36 else ('rock-mid-b', .5) if big < .58 else ('rock-slab', .85) if big < .76 else ('rock-cluster', .5); s = R.uniform(.75, 1.25); put(k, x, z, s); spots.append((x, z, rad*s))
    for i in range(R.randint(3, 7)):           # grass gathers round a rock
        a = R.uniform(0, 6.28); d = rad*s*R.uniform(.95, 1.35); u, v = x+d*math.cos(a), z+d*math.sin(a)
        if not road(u, v, .5) and not lot(u, v, .5): put(R.choice(('grass-tall', 'grass-dry', 'grass-short', 'grass-short')), u, v, R.uniform(.6, 1.1), R.choice(WARM))
rocks_only = len(spots); n = 0
while n < 2100:
    x, z, q = spot(); t = tdist(x, z); clump = nz(x, z, 3.1, 1)*.6+nz(x, z, 9, 2)*.4; edge = 1 if 2 < t < 5 else .55 if t >= 5 else .30
    if t < .55 or R.random() > max(0, clump-.36)*3.2*edge or any(math.hypot(x-a, z-b) < r_*.85 for a, b, r_ in spots): continue
    k = R.choices(('grass-short', 'grass-patch', 'grass-tall', 'grass-dry'), (34, 34, 20 if clump > .6 else 6, 12))[0]; put(k, x, z, R.uniform(.6, 1.2)*(.75 if t > 5 else 1), R.choice(WARM)); n += 1
N = lambda i: {k: v for k, v in ((k, sum(1 for t in i if t[0] == k)) for k in sorted({t[0] for t in i}))}
doc = {'_about': 'Where every tree, bush, hill and cloud stands. Game frame: metres, x right, y up, z toward the truck docks, right-handed (three.js). ry = turn about y in radians. Trees: height scale = "scale", across (x and z) = "scale" x "width". crown / bark = hex tint used as plain numbers (hex/255), times "bright". For Unreal (same turn its glTF import gives the meshes): X = x*100, Y = z*100, Z = y*100 (cm), yaw = -ry in degrees; put each kind in a Foliage / HISM component.',
 'source': 'final/js/scene.js buildForest, spots dumped from the running game, leafy trees and birches turned into pines on the same spots (fixed random seed 91: the same woods every time, but it changes if the hall, warehouse, doors or parking lot move)', 'groundY': G, 'grassY': -1.28, 'forestCentre': [F['mx'], F['mz']], 'forestRadius': 185,
 'counts': {**N(trees), **N(bushes)},
 'treeColumns': ['kind', 'x', 'y', 'z', 'ry', 'scale', 'crown', 'bark', 'bright', 'width'], 'trees': trees,
 'bushColumns': ['kind', 'x', 'y', 'z', 'ry', 'scaleX', 'scaleY', 'scaleZ', 'crown', 'bright'], 'bushes': bushes,
 'hillColumns': ['kind', 'x', 'y', 'z', 'ry', 'scaleX', 'scaleY', 'scaleZ', 'tint'], 'hills': hills, 'hillNote': 'the game rolls hills and clouds afresh every load; this is one fixed set',
 'cloudColumns': ['kind', 'x', 'y', 'z', 'ry', 'scale'], 'clouds': clouds,
 'treeLine': {'pieces': ['treeline-ring-near', 'treeline-ring-far'], 'position': [F['mx'], G, F['mz']], 'note': 'already have the gaps for the present truck lanes'},
 'forestFloor': {'piece': 'forest-floor', 'position': [0, -1.262, 0], 'note': 'soil and needles over the grass, built from the tree spots above; vertex alpha fades its edge; draw it just after the grass (polygon offset -1)'},
 'treeShadow': {'piece': 'tree-shadow', 'note': 'one under each tree (browser only): y -1.245, scale = 1.25 x crown radius, moved .25 / .15 of that radius in x / z', 'crownRadiusTimesHeight': {'pine-a': .235, 'pine-b': .215, 'pine-tall': .155, 'pine-slim': .145, 'pine-young': .3, 'spruce': .15, 'sapling': .22}},
 'sky': {'_about': 'drawn by code (setDay), not a model: use SkyAtmosphere / directional light in Unreal', 'sunrise': 6, 'sunset': 17.75, 'dayTop': '#2b66c6', 'dayHorizon': '#abd0f0', 'nightTop': '#03050d', 'nightHorizon': '#0b1228', 'warmHorizon': '#ff9a5a', 'domeRadius': 520, 'stars': 500, 'sunRadius': 15, 'moonRadius': 8, 'shift': '18:00 to 06:00'},
 'suggestedColumns': ['kind', 'x', 'y', 'z', 'ry', 'scale', 'tint'], 'suggestedNote': 'NOT in the game: grass tufts and rocks along the edge of the clearing, clear of everything paved; optional', 'suggested': extra}
s = json.dumps(doc, separators=(',', ':')); s = s.replace('],[', '],\n['); open(OUT+'/layout.json', 'w').write(s); heights.sort(); print(changed, 'leafy trees became pines; heights', [round(heights[int(q*(len(heights)-1))], 1) for q in (0, .1, .5, .9, 1)]); print(doc['counts'], N(extra), len(s))
