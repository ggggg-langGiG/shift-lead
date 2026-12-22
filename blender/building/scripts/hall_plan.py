# Where every piece of the hall kit stands in the game's default 'Real line' layout (numbers read out of the running game).
# World: metres, y up, x along the line, +z toward the dock wall. A piece's own frame for walls: x along, y up, +z into the hall.
import math, json
HH, X0, X1, Z0, Z1, YD = 13.0, -33.0, 33.0, -23.0, 29.5, 1.2
WALLS = [  # k, runs along x?, line, start, end, inward, columns, holes (centre, width, y0, y1, kind)
    dict(k='front', ax=1, c=Z0, a=-33.3, b=33.3, inn=1, pil=[-31.7, -18.7, -5.7, 7.3, 20.3], holes=[(-25.2, 11, 1.4, 9, 'window'), (-12.2, 11, 1.4, 9, 'window'), (.5, 1.6, 0, 2.67, 'front door'), (13.8, 11, 1.4, 9, 'window')]),
    dict(k='dock', ax=1, c=Z1, a=-33.3, b=33.3, inn=-1, pil=[-31.7, -18.7, -5.7], holes=[(u, 4.6, 0, 4.8, 'bay door') for u in (-26, -11.7, -2, 10, 25.8)]),
    dict(k='side', ax=0, c=X0, a=Z0, b=Z1, inn=1, pil=[-21.4, -8.4, 4.6, 17.6], holes=[(-14.9, 11, 1.4, 9, 'window'), (-1.9, 11, 1.4, 9, 'window'), (15.6, 2, 0, 3.12, 'side door')]),
    dict(k='warehouse', ax=0, c=X1, a=Z0, b=Z1, inn=-1, pil=[-21.4, -8.4, 4.6], holes=[(16.5, 2, 0, 3.12, 'walk-through to the warehouse'), (25.1, 8, 0, 4.8, 'forklift opening to the warehouse')])]
def yaw(w): return (0 if w['inn'] > 0 else 180) if w['ax'] else (90 if w['inn'] > 0 else -90)
def at(w, u, inward=0, y=0):
    c = w['c'] + w['inn'] * inward; return (u, y, c) if w['ax'] else (c, y, u)
r3 = lambda v: round(v, 4)
def wname(w, y0, y1): return f"WallPanel_{round(w*100)}x{round((y1-y0)*100)}" + (f"_from{round(y0*100)}" if y0 else '')
L, WALLSIZES = [], {}
def put(piece, p, ry=0, scale=None, quat=None, group='', note=''):
    e = {'piece': piece, 'pos': [r3(t) for t in p]}
    h = math.radians(ry) / 2; e['rotYDeg'] = ry if quat is None else None; e['quat'] = [r3(t) for t in (quat or (0, math.sin(h), 0, math.cos(h)))]
    e['scale'] = [round(t, 5) for t in (scale or (1, 1, 1))]; e['group'] = group
    if note: e['note'] = note
    L.append(e)
FLOOR = (66 / 10, 52.5 / 8); DECK = (66.6 / 12, 53.1 / 4)
for i in range(10):
    for j in range(8): put('FloorSlab', (X0 + (i + .5) * FLOOR[0], 0, Z0 + (j + .5) * FLOOR[1]), group='floor')
for w in WALLS:
    g = 'wall ' + w['k']; a, b = w['a'], w['b']; seams = []; u = a + 3
    while u < b - 1:
        if all(abs(h[0] - u) > h[1] / 2 + .1 for h in w['holes']): seams.append(u)
        u += 6
    if not w['ax']: a, b = a + .3, b - .3                  # the side walls end at the front and dock walls' faces (no overlap at the corners)
    def panel(u0, u1, y0, y1):
        if u1 - u0 < .01 or y1 - y0 < .01: return
        n = wname(u1 - u0, y0, y1); WALLSIZES[n] = (u1 - u0, y0, y1); put(n, at(w, (u0 + u1) / 2), yaw(w), group=g)
    def run(u0, u1):
        c = [u0] + [s for s in seams if u0 + .95 < s < u1 - .95] + [u1]
        for p, q in zip(c, c[1:]): panel(p, q, 0, HH)
    cur = a
    for uc, ww, y0, y1, kind in w['holes']:
        run(cur, uc - ww / 2); panel(uc - ww / 2, uc + ww / 2, 0, y0); panel(uc - ww / 2, uc + ww / 2, y1, HH); cur = uc + ww / 2
        if kind == 'window': put('WindowUnit', at(w, uc), yaw(w), group='windows')
        if kind == 'front door': put('FrontEntrance', at(w, uc), yaw(w), group='doors')
        if kind == 'side door': put('SideDoor', at(w, uc), yaw(w), group='doors')
    run(cur, b)
    n = 12 if w['ax'] else 10; ln = (b - a) / n; w['fnd'] = ln
    for i in range(n): put('FoundationWall', at(w, a + (i + .5) * ln), yaw(w), (ln / 5.55, 1, 1), group='foundation')
    for p in w['pil']: put('ColumnYellow_13', at(w, p, .8), yaw(w), group='columns')
    if w['k'] == 'dock': continue
    # catwalk: 1.1 m deck on brackets, 6.2 m up, along every wall but the dock wall
    u0, u1 = w['a'] + (.31 if w['ax'] else 1.41), w['b'] - (.31 if w['ax'] else 1.41); n = round((u1 - u0) / 2); s = (u1 - u0) / n / 2
    for i in range(n):
        first = i == 0
        put("CatwalkDeck_Hatch" if first else "CatwalkDeck_200", at(w, u0 + (i + .5) * 2 * s, .3, 6.2), yaw(w), (s, 1, 1), group='catwalk ' + w['k'])
    for e in (u0, u1): put('CatwalkEndPost', at(w, e + (.025 if e == u0 else -.025), .3, 6.2), yaw(w), group='catwalk ' + w['k'])
    u = u0 + 1.5
    while u < u1 - 1: put('CatwalkBracket', at(w, u, .3, 6.2), yaw(w), group='catwalk ' + w['k']); u += 3
    put('CatwalkLadder', at(w, u0 + .9, .3), yaw(w), group='catwalk ' + w['k'])
# roof
for i in range(12):
    for j in range(4): put('RoofDeck', (-33.3 + (i + .5) * DECK[0], HH, -23.3 + (j + .5) * DECK[1]), group='roof')
for i in range(12):
    for z, r in ((-23.3, 180), (29.8, 0)): put('RoofFascia', (-33.3 + (i + .5) * 5.55, HH, z), r, group='roof')
for i in range(10):
    for x, r in ((-33.3, -90), (33.3, 90)): put('RoofFascia', (x, HH, -23.3 + (i + .5) * 5.31), r, (5.31 / 5.55, 1, 1), group='roof')
for i in range(26):
    for j in range(15): put('RoofJoist', (X0 + 1.25 + 2.5 * i, HH, Z0 + 3.5 * (j + .5)), group='roof')
for z in (-16.5, -3.5, 9.5, 22.5):
    for i in range(11): put('RoofGirder', (X0 + 6 * (i + .5), HH, z), group='roof')
x = X0 + 4
while x <= X1 - 3:
    z = Z0 + 4
    while z <= Z1 - 3: put('HighBayLight', (x, HH, z), group='lights'); z += 6
    x += 6
for x in (-13.2, 13.2): put('CeilingFan', (x, HH, 3.25), group='fans', note='CeilingFan_Rotor turns about y at .9 rad/s')
# where the eye faces: local +z looks into the loop and down at the floor (game Euler XYZ 2.60725, -0.49885, 2.86570)
def quat_xyz(a, b, c):
    ca, sa, cb, sb, cc, sc = math.cos(a/2), math.sin(a/2), math.cos(b/2), math.sin(b/2), math.cos(c/2), math.sin(c/2)
    return (sa*cb*cc + ca*sb*sc, ca*sb*cc - sa*cb*sc, ca*cb*sc + sa*sb*cc, ca*cb*cc - sa*sb*sc)
put('WatcherEye', (8, 7.2, 13), group='watcher eye', note='mount and rod hang straight down; only WatcherEye_Head takes headQuat')
L[-1]['headQuat'] = [r3(t) for t in quat_xyz(2.607248722, -.498846302, 2.865703359)]
for n, y in (('WallText_TheEyeIs', 10.40), ('WallText_AlwaysWatching', 8.16)): put(n, (22.9, y, 29.2), 180, group='wall lettering')
# ---------- overhead pipes ----------
PIPES = {'R24': .24, 'R20': .20, 'R13': .13, 'R11': .11, 'R10': .10, 'R07': .07}; MOD = 3.2
LEG = {k: round(r * 1.9 + .06, 3) for k, r in PIPES.items()}
UP, ALONG = (0, 0, math.sin(math.pi / 4), math.cos(math.pi / 4)), {'+x': 0, '-x': 180, '-z': 90, '+z': -90}
def go(p, d, l): dx, dy, dz = {'+x': (1, 0, 0), '-x': (-1, 0, 0), '-z': (0, 0, -1), '+z': (0, 0, 1), '+y': (0, 1, 0)}[d]; return (p[0] + dx * l, p[1] + dy * l, p[2] + dz * l)
def runpipe(k, p, d, l, g):
    n = max(1, round(l / MOD)); s = l / n / MOD
    for i in range(n): put('PipeStraight_' + k, go(p, d, i * l / n), ALONG.get(d, 0), (s, 1, 1), UP if d == '+y' else None, g)
def band(k, ln, p, d, g, txt): put(f'PipeBand_{k}', p, ALONG.get(d, 0), (ln / .5, 1, 1), UP if d == '+y' else None, g, 'live text on the band: ' + txt)
def hang(k, p, d, g):
    put('PipeHanger_' + k, p, ALONG[d], group=g); y = p[1] + PIPES[k] + .05; put('HangerRod', (p[0], HH, p[2]), scale=(1, HH - y, 1), group=g)
for k, y, z, txt in (('R24', 9.3, -13.75, 'HOT WATER SUPPLY'), ('R20', 8.7, -14.35, 'HOT WATER RETURN')):
    g = 'washer pipes'; runpipe(k, (12, 3.9, z), '+y', y - 3.9 - LEG[k], g); put('PipeElbow_' + k, (12, y, z), 180, group=g)
    runpipe(k, (12 - LEG[k], y, z), '-x', 44.7 - LEG[k], g); put('PipeWallFlange_' + k, (-32.7, y, z), 180, group=g)
    for s in range(6): band(k, .5, (9 - 7.5 * s, y, z), '-x', g, txt)
    for s in range(14): hang(k, (10.5 - 3.2 * s, y, z), '-x', g)
for x in (.5, 5.5): put('PipeBranch_R07', (x, 9.3, -13.75), group='washer pipes'); runpipe('R07', (x, 3.9, -13.75), '+y', 5.4 - .27, 'washer pipes')
put('PipeTee_R10', (12, 7.6, -13.75), 90, group='washer pipes'); runpipe('R10', (12, 7.6, -14.04), '-z', 22.7 - 14.04, 'washer pipes'); put('PipeWallFlange_R10', (12, 7.6, -22.7), 90, group='washer pipes')
for k, y, z, txt, yb in (('R13', 7.48, -8.95, 'PRODUCT WATER', 5.84), ('R11', 6.9, -7.45, 'CIP RETURN', 5.55)):
    g = 'filler pipes'; X = 15.35; put('PipeFootFlange_' + k, (X, 3.005, z), group=g); put('PipeValve_' + k, (X, 3.55, z), group=g)
    runpipe(k, (X, 3.0, z), '+y', y - 3 - LEG[k], g); put('PipeElbow_' + k, (X, y, z), 0, group=g); runpipe(k, (X + LEG[k], y, z), '+x', 32.7 - X - LEG[k], g)
    put('PipeWallFlange_' + k, (32.7, y, z), 0, group=g)
    for x in (17.55, 23.05, 28.55): band(k, .42, (x, y, z), '+x', g, txt)
    band(k, .42, (X, yb, z), '+y', g, txt)
    for s in range(6): hang(k, (16.55 + 3.2 * s, y, z), '+x', g)
