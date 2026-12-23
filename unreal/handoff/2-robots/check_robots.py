# Lane 2 check without Unreal: the same numbers and rules as SLRobots.cpp, read from that file where possible.
# With --before the arms run the old path (as first built), to see what was wrong.
# Run: "C:/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" check_robots.py
import json, math, os, re, sys
from math import pi, sin, cos, atan2, acos, sqrt, hypot
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *(['..'] * (3 if os.path.basename(HERE) == 'next' else 2)))
def mine_or_parent(n): p = os.path.join(HERE, n); return p if os.path.exists(p) else os.path.join(HERE, '..', n)
CPP = open(mine_or_parent('SLRobots.cpp'), encoding='utf8').read(); MOV = open(mine_or_parent('SLRobotsMoving.cpp'), encoding='utf8').read()
def num(name): return float(re.search(r'\b%s = (-?[\d.]+)' % name, CPP).group(1))
def arr(name): return [float(x) for x in re.search(r'\b%s\[\d\] = \{([^}]*)\}' % name, CPP).group(1).split(',')]
SU, SL, SEC = arr('SlotU'), arr('SlotL'), arr('SecFrom')
InL, T2S, END, V, A = num('InL'), num('T2S'), num('PathEnd'), num('RackV'), num('RackA')
LIFT, BACK, SLIM, SLIMEND = [num(n) for n in ('ArmLift', 'ArmBack', 'SlimBy', 'SlimEnd')]
L1, L2, SHY, TURNY, HD, IN, OUT, SAFE, DIP, ARMT = [num(n) for n in ('L1', 'L2', 'ShY', 'TurnY', 'HeadDrop', 'ArmIn', 'ArmOut', 'ArmSafe', 'ArmDip', 'ArmT')]
D = [1, .12, .45, .45, .1, .45, .3, .45, .1, .45, .45, .12, 1, .12, .55, .15]; TO = ['A', 0, 'TH', 'T', 0, 'I', 0, 'T', 0, 'TH', 'A', 0, 'B', 0, 0, 0]
body = re.search(r'Steps\[16\] = \{(.*?)\};', CPP, re.S).group(1)
assert [float(x) for x in re.findall(r'\{([\d.]+),', body)] == D, 'step table differs from the C++'
SLOW = ARMT / sum(D); PASS = [(0, 1, 1), (0, 1, 0), (2, 3, 1), (2, 3, 0), (4, 4, 1), (4, 4, 0)]; fails = []
def ok(c, t): print(('ok    ' if c else 'MISS  ') + t); c or fails.append(t)
def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
def path(u): return (-4.7, 20.5 - u) if u <= InL else (-4.7 + u - InL, 13) if u <= T2S else (18.8, 13 + u - T2S)
def sec(u): return 0 if u < SEC[1] else 1 if u <= SEC[2] else 2
def over(a, b): p, q = path(a), path(b); return abs(p[0] - q[0]) < 1.46 and abs(p[1] - q[1]) < 1.1

class Rack:
    def __init__(s, u, k, ret, at): s.u, s.k, s.ret, s.full, s.s, s.t, s.v = u, k, ret, 0, at, (SU if u else SL)[k], 0; s.leav = False; s.slide = s.fs = -1; s.srow = s.fk0 = s.fn = 0; s.gone = False; s.born = 0
class Arm:
    def __init__(s, load):
        s.load = load; s.B = (-.0895164, 1.95784, 1.61, 0, -pi / 2 + .0895164) if load else (0, 1.775, 1.61, 0, pi)
        s.k = 14 if load else 0; s.t = 0; s.acted = False; s.frm = s.cur = s.B; s.lo = s.hi = 0; s.y = 0; s.dip = 0
    def n(s): return s.lo + s.hi
class Sim:
    def __init__(s, line, see=0):
        s.U = [[None, None] for _ in range(6)]; s.L = [[None, None] for _ in range(6)]; s.racks = []; s.now = 0; s.line = line; s.wait = 0; s.down = [False] * 3
        for k in range(6): s.add(1, k, 40, SU[k])
        s.add(0, 2, 0, SL[2]); s.arms = [Arm(0), Arm(1)]
        for a in s.arms: a.y = s.target(a)
        s.shipped = s.unl = s.loa = s.partial = 0; s.sets = []; s.picks = []; s.fed = 0; s.reach = []; s.overl = 0; s.passes = []; s.rackin = {}; s.maxgap = 0; s.see = see; s.dropped = 0
    def add(s, u, k, ret, at): r = Rack(u, k, ret, at); s.racks.append(r); (s.U if u else s.L)[k][0] = r; return r
    def here(s, q): return q[0] if q[0] and q[0].s == q[0].t else None
    def rob(s, load): return s.here(s.L[2] if load else s.U[5])
    def free(s, q): return not q[0] and not q[1]
    def leave(s, r): q = (s.U if r.u else s.L)[r.k]; q[0] = None; q[1] = r; r.leav = True; r.fq = q; r.frm = r.s; r.need = .45 if (r.k >= 3 if r.u else r.k <= 3) else 1.8
    def to(s, r, u, k): s.leave(r); r.u, r.k = u, k; r.t = (SU if u else SL)[k]; (s.U if u else s.L)[k][0] = r
    def clear(s, load): a = s.arms[load]; return a.k >= 12 or (a.k <= 1 and a.t == 0)
    @staticmethod
    def passat(done):
        c = 0
        for k in range(6):
            c += 8 if k < 4 else 4
            if done < c: return k, c - done
        return None
    def plan(s, a, k):
        if k < 4: return PASS[k][0], 1, 1
        lo = (a.lo > 0) if a.load else not a.hi < 4
        return (4, 1, 0) if lo else (3, 0, 1)
    def target(s, a):
        r = s.rob(a.load); p = s.passat((r.full if a.load else 40 - r.ret) if r else 0) or (0, 0); return .35 + .327 + (s.plan(a, p[0])[0] + .5) * .35
    def work(s, a): r = s.rob(a.load); return bool(r) and (r.full < 40 if a.load else r.ret > 0)
    def rackpass(s, a):
        r = s.rob(a.load); p = r and s.passat(r.full if a.load else 40 - r.ret)
        if not p: return
        _, lo, hi = s.plan(a, p[0]); n = 0
        for h, on in (('lo', lo), ('hi', hi)):
            if not on: continue
            v = getattr(a, h); m = min(v if a.load else 4 - v, p[1] - n); setattr(a, h, v + (-m if a.load else m)); n += m
        if a.load:
            if n and PASS[p[0]][2]: r.fs = 0; r.fk0 = r.full; r.fn = n
            r.full += n; s.loa += n
        else:
            r.ret -= n; s.unl += n
            if n and n == p[1] and p[0] % 2 == 0: r.slide = 0; r.srow = PASS[p[0]][0]
        s.passes.append((s.now, a.load, id(r), n))
    def step(s, dt=1 / 60, sp=1):
        s.now += dt
        for r in s.racks:
            ad = abs(r.t - r.s)
            if ad > 0:
                if s.down[sec(r.s)]: r.v = 0
                else:
                    r.v = min(V, sqrt(2 * A * ad), r.v + A * dt); go = r.v * dt; nx = r.t if ad <= max(go, 5e-5) else r.s + math.copysign(go, r.t - r.s)
                    if any(o is not r and over(nx, o.s) and not over(r.s, o.s) for o in s.racks): r.v = 0
                    else:
                        r.s = nx
                        if nx == r.t: r.v = 0
            if r.leav and (abs(r.s - r.frm) >= r.need or (r.s == r.t and not r.gone)): r.fq[1] = None; r.leav = False
            for f in ('slide', 'fs'):
                v = getattr(r, f)
                if v >= 0: v += dt; setattr(r, f, -1 if v >= .5 else v)
        s.overl += any(over(a.s, b.s) for i, a in enumerate(s.racks) for b in s.racks[:i])
        at = s.here(s.U[5]); la = s.arms[1]; stuck = at and at.ret <= 0 and not s.free(s.L[0]) and la.n() == 0 and la.k == 14 and la.t == 0
        for k in range(4, -1, -1):
            q = s.here(s.L[k])
            if q and s.free(s.L[k + 1]) and (k != 2 or ((q.full >= 40 or stuck) and q.fs < 0 and s.clear(1))):
                if k == 2 and q.full < 40: s.partial += 1
                s.to(q, 0, k + 1)
        if at and at.ret <= 0 and at.slide < 0 and s.clear(0) and s.free(s.L[0]): s.to(at, 0, 0)
        for k in range(4, -1, -1):
            q = s.here(s.U[k])
            if q and s.free(s.U[k + 1]): s.to(q, 1, k + 1)
        if s.free(s.U[0]) and not s.down[0]:
            s.wait += dt
            if s.wait >= s.see: s.wait = 0; s.add(1, 0, 40, 0); s.fed += 1
        q = s.here(s.L[5])
        if q: s.leave(q); q.gone = True; q.t = END; q.w = 0
        for r in list(s.racks):
            if r.gone and r.s == END:
                r.w += dt
                if r.w >= s.see:
                    r.fq[1] = None; s.racks.remove(r); s.shipped += r.full > 0
        for a in s.arms: s.arm(a, dt * sp)
    def arm(s, a, dt):
        k = a.k
        if a.t == 0:
            if k == 1:
                if not s.work(a): return
                a.y = s.target(a)
            if k == 14 and not (s.line.ready(s.now) if a.load else s.line.free(s.now)): return
        a.t += dt / SLOW; f = min(1, a.t / D[k]); e = ease(f)
        if TO[k]:
            wy = a.y + HD - TURNY; top = max(wy + SAFE, a.B[2])
            to = {'A': (pi, OUT, top, 0, 0), 'TH': (pi, LIFT, top, pi / 2, 0), 'T': (pi, LIFT, wy, pi / 2, 0), 'I': (pi, IN, wy, pi / 2, 0), 'B': a.B}[TO[k]]
            w = [e] * 5
            if TO[k] == 'B': w[1], w[4], w[0] = ease((f - .25) / .6), ease((f - .55) / .45), ease(f / .8)
            elif k == 0: w[1], w[4], w[0] = ease(f / .6), ease(f / .4), ease((f - .15) / .85)
            a.cur = tuple(p + (q - p) * x for p, q, x in zip(a.frm, to, w))
            if k in (2, 10): a.cur = (a.cur[0], a.cur[1] - BACK * sin(pi * f) ** 2) + a.cur[2:]
        if k in (6, 14) and not a.acted and f >= (.5 if k == 14 else 1):
            a.acted = True
            if k == 6: s.rackpass(a)
            elif a.load: s.line.take(s.now); a.lo = a.hi = 4; s.picks.append(s.now)
            else: s.line.drop(s.now, a.n()); s.dropped += a.n(); s.sets.append(s.now); a.lo = a.hi = 0
        a.dip = sin(pi * f) * DIP if k == 14 else 0
        dy, dh = a.cur[2] - a.dip - SHY, a.cur[1]; s.reach.append((hypot(dy, dh), a.load, k, dy, dh))
        if f >= 1:
            a.frm = a.cur; ov = a.t - D[k]; a.acted = False
            a.k = 3 if k == 7 and (a.n() > 0 if a.load else a.n() < 8) and s.work(a) else (k + 1) % 16
            a.t = 0 if a.k in (1, 14) else ov
            if a.k in (0, 3): a.y = s.target(a)
class Always:                                    # the line is never in the way: how fast are the robots themselves?
    def free(s, t): return True
    def ready(s, t): return True
    def take(s, t): pass
    def drop(s, t, n): pass
class Pipe:                                      # what is set down comes out `lag` seconds later; the lanes need `clear` seconds to empty
    def __init__(s, clear=1.5, lag=60, lose=0): s.c, s.lag, s.last, s.q, s.lose, s.got = clear, lag, -99, [], lose, 0
    def free(s, t): return t - s.last > s.c
    def drop(s, t, n): s.last = t; s.q.append((t + s.lag, n * (1 - s.lose)))
    def ready(s, t):
        while s.q and s.q[0][0] <= t: s.got += s.q.pop(0)[1]
        return s.got >= 8
    def take(s, t): s.got -= 8
def run(line, secs=270, sp=1, see=0, brk=None, freeze=None):
    s = Sim(line, see); n = 0
    while s.now < secs:
        if brk: s.down[brk[0]] = brk[1] <= s.now < brk[2]
        s.step(sp=sp); n += 1
    return s

if '--before' in sys.argv: LIFT, BACK, SLIM = OUT, 0, 0
print('--- arm reach'); a = run(Always())
lo, hi = abs(L1 - L2), L1 + L2; rs = [r[0] for r in a.reach]
ok(min(rs) > lo + .002 and max(rs) < hi - .002, 'shoulder to wrist %.3f to %.3f m over a whole shift; the two bones allow %.3f to %.3f' % (min(rs), max(rs), lo, hi))
err = 0; low = 9
for d, ld, k, dy, dh in a.reach[::7]:
    d = max(lo + .002, min(hi - .002, d)); th = atan2(dy, dh) + acos((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)); ev, eh = SHY + L1 * sin(th), L1 * cos(th)
    err = max(err, abs(hypot(SHY + dy - ev, dh - eh) - L2)); low = min(low, ev + TURNY)
ok(err < 1e-6, 'the upper arm always ends exactly at the wrist (largest error %.1e m); elbow never under %.2f m from the floor' % (err, low))
print('--- arm cycle at 1x, nothing in the way')
g = [y - x for x, y in zip(a.sets, a.sets[1:])]; p = [y - x for x, y in zip(a.picks, a.picks[1:])]
ok(abs(min(g) - 4.6) < .05, 'unload: plain trip %.2f s for 8 (wanted 4.6), longest %.2f s, average %.2f s = %.0f bottles a minute' % (min(g), max(g), sum(g) / len(g), 480 / (sum(g) / len(g))))
ok(abs(min(p) - 4.6) < .05, 'load:   plain trip %.2f s for 8 (wanted 4.6), longest %.2f s, average %.2f s = %.0f bottles a minute' % (min(p), max(p), sum(p) / len(p), 480 / (sum(p) / len(p))))
for ld, nm in ((0, 'unload'), (1, 'load')):
    by = {}
    for t, l, r, n in a.passes:
        if l == ld: by.setdefault(r, []).append((t, n))
    full = [v for v in by.values() if sum(n for _, n in v) == 40]
    ok(full and all([n for _, n in v] == [8, 8, 8, 8, 4, 4] for v in full), '%s: every whole rack goes 8 8 8 8 4 4 = 5 trips of 8 (%d racks), %.1f s from first to last reach' % (nm, len(full), sum(v[-1][0] - v[0][0] for v in full) / max(1, len(full))))
print('--- racks over one 270 s shift')
for nm, kw in (('robots alone, 1x', {}), ('robots alone, 1.6x', dict(sp=1.6)), ('with a line 60 s long, 1x', dict(line=Pipe())), ('same, 5% rejected', dict(line=Pipe(lose=.05))), ('same, camera always on the rack ends (8 s waits)', dict(line=Pipe(), see=8)), ('same, middle motor down from 60 to 100 s', dict(line=Pipe(), brk=(1, 60, 100)))):
    kw = dict(kw); s = run(kw.pop('line', None) or Always(), **kw)
    print('      %-50s out of racks %d, into racks %d (%.0f a minute), racks in %d, shipped %d (part-full %d), on conveyor %d' % (nm, s.unl, s.loa, s.unl / 4.5, s.fed, s.shipped, s.partial, len(s.racks)))
    ok(s.overl == 0 and s.dropped + s.arms[0].n() == s.unl, 'no racks overlap (%d steps with overlap), no bottle lost at the unload robot' % s.overl)
    if 'brk' in kw: ok(len(s.sets) < len(run(Pipe()).sets), 'the stopped section costs %d set-downs' % (len(run(Pipe()).sets) - len(s.sets)))
print('--- air round the carried bottles (all racks, both robots)')
sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import clearance
low, neck, seen = clearance.survey(globals())
ok(all(p == set(range(6)) for p in seen), 'all 6 passes looked at for both robots')
for ld, nm in ((0, 'unload'), (1, 'load')):
    for what, least in (('bottles in the racks', .03), ('rack frame', .005), ('own arm', .03)):
        v = low.get((ld, what)); ok(not v or v[0] >= least, '%s robot, %s: %s' % (nm, what, 'over 10 cm everywhere' if not v else 'least %.1f cm (%.2f s, at %s, arm step %d)' % (v[0] * 100, *v[1:])))
ok(neck[0] <= 0, "lane 5's own measure: neck %.1f cm inside a carried bottle, %d bottle-looks (minus = that far outside)" % (neck[0] * 100, neck[1]))
print('--- the wall round the rack conveyor')
W = [tuple(float(v) for v in b.split(',')) for b in re.findall(r'\{ (-?[\d.]+, -?[\d.]+, -?[\d.]+, -?[\d.]+) \}', re.search(r'Walls\[3\]\[4\] = \{(.*?)\};', CPP).group(1))]
inside = lambda x, z: any(b[0] - 1e-9 <= x <= b[1] + 1e-9 and b[2] - 1e-9 <= z <= b[3] + 1e-9 for b in W)
web = [c for c in json.load(open(os.path.join(ROOT, 'shift-lead', 'blender', 'plan', 'layout-real-line.json')))['colliders'] if any(abs((c['x0'] + c['x1']) / 2 - path(u)[0]) < .001 and abs((c['z0'] + c['z1']) / 2 - path(u)[1]) < .001 for u in range(39))]
ok(len(W) == 3 and len(web) == 39 and all(inside(c[x], c[z]) for c in web for x in ('x0', 'x1') for z in ('z0', 'z1')), '%d browser boxes, all inside the %d walls' % (len(web), len(W)))
grid = [(-6 + .05 * i + .025, 11.8 + .05 * j + .025) for i in range(520) for j in range(200)]
extra = sum(inside(x, z) and not any(c['x0'] <= x <= c['x1'] and c['z0'] <= z <= c['z1'] for c in web) for x, z in grid) * .0025
ok(extra < 1, 'floor blocked beyond the browser: %.2f m2' % extra)
ok(all(inside(path(.05 * i)[0] + a, path(.05 * i)[1] + b) for i in range(771) for a in (-.73, .73) for b in (-.55, .55)), 'a rolling rack never sticks out of the walls')
print('--- pieces in the map')
plant = json.load(open(os.path.join(ROOT, 'build', 'full', 'plant.json')))['places']
have = {}
for q in plant: have.setdefault((q[0], q[1][8:]), []).append(q[2])
mine = []; i = 0
while .1 + .17 * i <= END - .1 + 1e-9:
    u = .1 + .17 * i; i += 1
    if abs(u - InL) < .95 - 1e-9 or abs(u - T2S) < .95 - 1e-9: continue
    mine.append(tuple(100 * c for c in path(u)))
mine += [(-470, 1382.5 - 17 * i) for i in range(10)] + [(1797.5 + 17 * i, 1300) for i in range(10)]
real = have[('robots', 'Rack_Roller')]
ok(len(mine) == len(real), 'rollers: %d drawn, %d in the map' % (len(mine), len(real)))
ok(max(min(hypot(m[0] - r[0], m[1] - r[1]) for r in real) for m in mine) < 1, 'every drawn roller sits on one from the map (furthest %.2f cm)' % max(min(hypot(m[0] - r[0], m[1] - r[1]) for r in real) for m in mine))
out = json.load(open(mine_or_parent('static_out.json')))
bad = [o['group'] + ' / ' + o['name'] for o in out if (o['group'], o['name']) not in have]
ok(not bad, 'static_out.json: %d names, all in the map %s; %d copies become actors, %d are left out' % (len(out), bad, sum(len(have.get((o['group'], o['name']), [])) for o in out if o['mode'] == 'actor'), sum(len(have.get((o['group'], o['name']), [])) for o in out if o['mode'] == 'remove')))
base = lambda n: re.sub(r'_0\d\d$', '', n); act = {}
for o in out:
    if o['mode'] == 'actor': act.setdefault(base(o['name']), []).extend(have.get((o['group'], o['name']), []))
def chk(n, x, y):
    global want, miss; want += 1; ds = [hypot(x - q[0], y - q[1]) for q in act.get(n, [])]
    if not ds or min(ds) > 40: miss.append((n, x, y))
    else: far.append((min(ds), n, x, y))
want, miss, far = 0, [], []; F = r'(-?[\d.]+)f?'
for n, x, y in re.findall(r'(?:Want|P\.Near)\(TEXT\("(\w+)"\), (?:FVector\()?' + F + ', ' + F + r'(?:, [\d.]+\))?\)', MOV): chk(n, float(x), float(y))
T = lambda n: re.search(r'%s\[(?:16)?\] = \{(.*?)\};' % n, MOV, re.S).group(1)
for x, y, k, b in re.findall(r'\{' + F + ',' + F + r',(\d+)(,true)?', T('BeltPieces')): chk('BeltChain_Bend90' if b else 'BeltChain_1200', float(x), float(y))
for x, y in re.findall(r'\{' + F + ',' + F + r'\}', T('BeltEyes')): chk('PhotoEye_StatusLed', float(x), float(y))
for x, y in re.findall(r'\{' + F + ',' + F + ',ESL', T('Stacks')): [chk('StackLight_Lamp_' + c, float(x), float(y)) for c in ('Green', 'Amber', 'Red')]
for x, y in re.findall(r'\{' + F + ',' + F + ',ESL', T('Panels')): chk('PanelLamp_Lamp', float(x), float(y))
for k in range(3):
    y = 485 + 40 * k; chk('Claw%d' % (k + 1), -1640, y); chk('CapHeap', -1458, y); chk('CapHeapFill', -1458, y); chk('PhotoEye_StatusLed', -1669.5, y)
    for f, (dx, dy) in enumerate(((5, 0), (-2.5, 4.33), (-2.5, -4.33))): chk('Claw%d_Finger%d' % (k + 1, f + 1), -1640 + dx, y + dy)
for n, l in (('Pusher', ((-1830.5, -850), (1563, -800))), ('HeadCarriage', ((-1767.5, -850), (1500, -800))), ('InfeedChain', ((-1767.5, -850), (1500, -800))), ('OutfeedChain', ((-1767.5, -850), (1500, -800))), ('PhotoEye_StatusLed', ((-1834.1, -1048), (1566.5, -602))),
             ('GearMotor_Body', ((-580, 1496), (711, 1190), (1990, 1508))), ('GearMotor_Lamp', ((-586, 1496), (711, 1184), (1996, 1508)))):
    for x, y in l: chk(n, x, y)
for k in range(12): chk('HeadLamp_01', -1759.9, -652 - 36 * k); chk('JugWater_01', 1500, -998 + 36 * k)
for q in have[('roof hall', 'CeilingFan_Rotor')]: chk('CeilingFan_Rotor', q[0], q[1])
ok(not miss, 'SLRobotsMoving looks for %d pieces, %d found within 40 cm, furthest off %.1f cm %s' % (want, len(far), max(far)[0], miss))
for n in ('Turntable', 'LowerArm', 'UpperArm', 'Wrist', 'HeadTurn', 'Head'): len(act.get('Robot_' + n, [])) == 2 or fails.append(n)
ok(all(len(act.get('Robot_' + n, [])) == 2 for n in ('Turntable', 'LowerArm', 'UpperArm', 'Wrist', 'HeadTurn', 'Head')), 'both arms: 6 moving pieces each')
print('\n%s' % ('ALL OK' if not fails else '%d MISSED: %s' % (len(fails), fails)))
