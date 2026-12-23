# Conveyor, fence, rail, stairs and floor-paint kits, built from code (sizes and colours from the game's parts.js, machines.js, scene.js, plant.js, whbuild.js).
#   ../v/bin/python make_kit.py        -> out/*.glb (browser) + work/info.json
#   ../v/bin/python make_kit.py --hi   -> out/conveyors-source.blend (detailed, every piece under its own empty, for Unreal)
from kit_lib import *
import json
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True); os.makedirs(os.path.join(HERE, 'work'), exist_ok=True)
YP, SY, DG, AL, BP, WS = 'YellowPaint', 'SafetyYellow', 'PaintedSteelDarkGrey', 'AluminiumBrushed', 'BlackPaint', 'WearStripPlastic'
KITS = {}
def piece(kit, w):
    def deco(f): KITS.setdefault(kit, []).append((f.__name__, w, f)); return f
    return deco

# ==================== 1. bottle belt (parts.js buildBelts): chain top 1.02, frame .43 wide .86-1.036, rails 1.20 and 1.38 ====================
HALF = [(.203, .86), (.215, .872), (.215, .926), (.2105, .931), (.2105, .964), (.215, .969), (.215, 1.030), (.209, 1.036), (.203, 1.036), (.199, 1.031), (.167, 1.031), (.162, 1.026), (.162, 1.006)]
FRAME = [(-a, b) for a, b in reversed(HALF)] + HALF
FM = [WS if 2 <= min(i, 24 - i) <= -1 else ST for i in range(25)]
for i in (0, 1, 2, 22, 23, 24): FM[i] = WS                       # the low-friction strips the chain edges run on
def frame(pts, ends=None, caps=False): sweep(FRAME, FM, pts, round_=(3, 4, 5, 6, 19, 20, 21, 22) if HI else (), caps=caps, ends=ends)
def chain(pts, ends=None, tiles=None):
    L = path_frames(pts)[-1][3]; t = tiles or L / .3
    sweep([(.1605, 1.02), (-.1605, 1.02)], 'ChainBelt', pts, ends=ends, uv=lambda i, e, m: (m / L * t, e))
def rails(pts, ends=None, caps=True):
    for y in (1.2, 1.38):
        R = [(.228, y), (.234, y), (.237, y + .003), (.237, y + .032), (.234, y + .035), (.228, y + .035), (.225, y + .029), (.225, y + .006)]
        sweep(R, AL, pts, closed=True, ends=ends, caps=caps); sweep([(-a, b) for a, b in reversed(R)], AL, pts, closed=True, ends=ends, caps=caps)
def bracket(p, a):
    """Two rail posts (one each side) at floor point p, belt direction a (radians about y)."""
    M = Matrix.Rotation(-a, 3, 'Y')
    def b(w, h, d, m, y, s, bv=.003, skip=''): c = M @ V((0, 0, s)); box(w, h, d, m, p[0] + c.x, y, p[1] + c.z, bv, M, skip)
    for s in (-1, 1):
        b(.06, .05, .008, ST, .995, s * .2185, .002, '-z' if s > 0 else '+z'); b(.03, .022, .036, ST, .995, s * .239, .003)      # foot plate bolted to the frame
        b(.02, .42, .02, ST, 1.206, s * .248)
        for y in (1.2175, 1.3975):
            b(.036, .024, .03, BP, y, s * .2495, .004)                                                                  # clamp
            q = M @ V((0, 0, s * .2645)); R = M @ (AX['z'] if s > 0 else AX['z'] @ Matrix.Diagonal((1, -1, -1)))
            lathe([(.006, 0), (.006, .008), (.014, .010), (.014, .022), (.011, .025), (0, .025)] if HI else [(.013, 0), (.013, .02), (0, .022)], BP, p[0] + q.x, y, p[1] + q.z, rot=R, s=10 if HI else 6)
        if HI:
            for dx in (-.021, .021): q = M @ V((dx, 0, s * .2225)); lathe([(.007, 0), (.007, .004), (0, .005)], SD, p[0] + q.x, .995, p[1] + q.z, rot=M @ (AX['z'] if s > 0 else AX['z'] @ Matrix.Diagonal((1, -1, -1))), s=6)
S12 = [(0, 0), (1.2, 0)]
@piece('belt-kit', 1.2)
def Belt_Straight_1200():
    obj('BeltFrame_1200'); frame(S12)
    obj('BeltChain_1200'); chain(S12)
    obj('GuideRails_1200'); rails(S12, caps=False); bracket((.3, 0), 0)
    return {'SNAP_Out': (1.2, 0, 0)}
def bend_pts(n=0):
    n = n or (28 if HI else 12); return [(2 * (1 - v) * v * 1.5 + v * v * 1.5, v * v * 1.5) for v in (j / n for j in range(n + 1))]
@piece('belt-kit', 1.75)
def Belt_Bend_90():
    P, E = bend_pts(), ((1, 0), (0, 1))
    obj('BeltFrame_Bend90'); frame(P, E)
    obj('BeltChain_Bend90'); chain(P, E, 8)
    obj('GuideRails_Bend90'); rails(P, E, caps=False)
    for v in (.22, .78): t = V((2 * (1 - v) * 1.5, 2 * v * 1.5)); bracket((2 * (1 - v) * v * 1.5 + v * v * 1.5, v * v * 1.5), math.atan2(t.y, t.x))
    return {'SNAP_Out': (1.5, 0, 1.5, -math.pi / 2)}
def eye_brackets(name, x=0, y=.99, z=.215):
    """Steel angles that carry the photo eye (+z side) and its reflector (-z side); z, y = where they bolt to the side of the frame."""
    obj(name)
    for s, zu, top in ((1, .324, 1.0745), (-1, .285, 1.162)):                 # upright: under the eye's foot plate / behind the reflector
        d = '+z' if s > 0 else '-z'; y0 = y - .02
        box(.05, .04, .006, ST, x, y, s * (z + .003), .0015); box(.05, .006, zu - z + .003, ST, x, y0 + .003, s * (zu + .003 + z) / 2, .0015)
        box(.05, top - y0, .006, ST, x, (top + y0) / 2, s * zu, .0015)
        for dx in (-.015, .015): bolt(x + dx, y + .006, s * (z + .006), d, .006, .004)
    box(.05, .005, .03, ST, x, 1.0745, .324, .0015)                                                                          # shelf the eye stands on
@piece('belt-kit', .4)
def Belt_SensorBracket():
    """For an eye pair that is not at a belt joint (decapper, sniffer kicker, reject belt)."""
    eye_brackets('BeltSensorBracket'); return EYES
EYES = {'PLACE_PhotoEye': (0, 1.12, .29, math.pi / 2), 'PLACE_Reflector': (0, 1.12, -.27, -math.pi / 2)}                     # lens and reflector look at each other across the belt
@piece('belt-kit', .4)
def Belt_Joint():
    obj('BeltJoint_SplicePlates')
    for s, d in ((1, '+z'), (-1, '-z')):
        plate(-.09, .09, -.055, .055, .008, ST, d, (0, .948, s * .211), .003, .008, 2)
        for x in (-.065, .065):
            for y in (.91, .986): bolt(x, y, s * .219, d, .009, .007)
    box(.18, .008, .36, SD, 0, .857, 0, .003, skip='+y')
    eye_brackets('BeltJoint_SensorBrackets', y=.950, z=.219); return EYES
@piece('belt-kit', .4)
def Belt_Legs():
    obj('BeltLegs')
    for s in (-1, 1):
        z = s * .17
        box(.05, .80, .05, ST, 0, .46, z, .005, skip='-y +y')
        lathe([(.042, 0), (.042, .010), (.034, .016), (.011, .024), (.011, .062)] if HI else [(.042, 0), (.040, .012), (.011, .022), (.011, .062)], SD, 0, 0, z, s=10)       # levelling foot
        rod(.017, .014, SD, 0, .053, z, s=6, cap=HI)
        box(.12, .012, .075, ST, 0, .856, s * .165, .003, skip='+y')                                                 # top plate under the frame
        for x in (-1, 1): emit([(x * a, b, z + e) for e in (.002, -.002) for a, b in ((.025, .85), (.058, .85), (.025, .79))], [(0, 0, 1)] * 3 + [(0, 0, -1)] * 3, [[0, 1, 2], [3, 4, 5]], ST)
    box(.04, .04, .29, ST, 0, .22, 0, .004, skip='-z +z')
    if HI:
        for s in (-1, 1): box(.056, .06, .006, ST, 0, .22, s * .142, .002)
def slab(o, s0, s1, mat):
    """A flat plate with outline o [(x, y)] (counter-clockwise), standing between side offsets s0 and s1."""
    n = len(o)
    for z, d in ((s0, -1), (s1, 1)): emit([(x, y, z) for x, y in o], [(0, 0, d)] * n, [list(range(n))], mat)
    for i in range(n):
        a, b = o[i], o[(i + 1) % n]; e = (b[1] - a[1], a[0] - b[0], 0); emit([(*a, s0), (*b, s0), (*b, s1), (*a, s1)], [e] * 4, [[0, 1, 2, 3]], mat)
def belt_end(name, drive):
    CX, CY, R, N = .42, .948, .072, 18 if HI else 10
    obj(f'BeltFrame_{name}'); frame([(0, 0), (.33, 0)], caps=True)
    arc = [(CX + .088 * math.sin(math.pi * k / N), CY - .088 * math.cos(math.pi * k / N)) for k in range(N + 1)]
    for s in (-1, 1): slab([(.33, .86)] + arc + [(.33, 1.036)], *sorted((s * .200, s * .215)), ST)
    rod(.05, .30, SD, CX, CY, 0, 'z', 16); rod(.0175, .56 if drive else .49, SD, CX, CY, .035 if drive else 0, 'z', 10)
    for s in (-1, 1):
        if drive and s > 0: continue
        fl = '+z' if s > 0 else '-z'
        plate(-.055, .055, -.055, .055, .012, DG, fl, (CX, CY, s * .215), .003, .02, 3)
        lathe([(.036, 0), (.034, .016), (.024, .020), (.018, .020)], DG, CX, CY, s * .227, rot=AX['z'] if s > 0 else AX['z'] @ Matrix.Diagonal((1, -1, -1)), s=14)
        for x in (-.04, .04):
            for y in (-.04, .04): bolt(CX + x, CY + y, s * .227, fl, .008, .006)
    if drive:
        plate(-.12, .12, -.088, .088, .022, DG, '+z', (CX - .005, CY, .215), .004, .012, 2)                          # motor mounting plate
        for x in (-.105, .095):
            for y in (-.07, .07): bolt(CX + x, CY + y, .237, '+z', .010, .008)
    obj(f'BeltChain_{name}')                                                                                        # over the top, round the sprocket, a little way back underneath
    path = [((0, 1.02), (0, 1))] + [((CX + R * math.sin(a), CY + R * math.cos(a)), (math.sin(a), math.cos(a))) for a in (math.pi * k / N for k in range(N + 1))] + [((.30, CY - R), (0, -1))]
    L = [0]
    for (a, _), (b, _) in zip(path, path[1:]): L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    vs = [(x, y, z) for (x, y), _ in path for z in (.1605, -.1605)]; ns = [(a, b, 0) for _, (a, b) in path for _ in (0, 1)]; uv = [(l / .3, e) for l in L for e in (0, 1)]
    emit(vs, ns, [[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2] for k in range(len(path) - 1)], 'ChainBelt', uv)
    return dict({'SNAP_In': (0, 0, 0)}, **({'PLACE_GearMotor': (CX, CY, .328)} if drive else {}))
@piece('belt-kit', .75)
def Belt_End_Idle(): return belt_end('EndIdle', False)
@piece('belt-kit', .9)
def Belt_End_Drive(): return belt_end('EndDrive', True)
@piece('belt-kit', .3)
def Belt_ChainPlate():
    """One flat-top chain plate (37.5 mm pitch), for placing real plates along a spline in Unreal instead of the moving picture."""
    obj('ChainPlate', (0, 1.02, 0)); g, f, q = .0006, .0052, .0375; zs = [-.16, -.08, -.048, -.016, .016, .048, .08, .16]
    on = [0, 1, 0, 1, 0, 1, 0]; xr = [q / 2 - g + (f if k else 0) for k in on]; xl = [-q / 2 + g + (f if k else 0) for k in on]
    o = []
    for k in range(7): o += [(xr[k], zs[k] + (g if k and on[k] else 0)), (xr[k], zs[k + 1] - (g if k < 6 and on[k] else 0))]
    for k in reversed(range(7)): o += [(xl[k], zs[k + 1]), (xl[k], zs[k])]
    n = len(o); emit([(x, 1.02, z) for x, z in o], [(0, 1, 0)] * n, [list(range(n))], ST); emit([(x, 1.012, z) for x, z in o], [(0, -1, 0)] * n, [list(range(n))], ST)
    for i in range(n): a, b = o[i], o[(i + 1) % n]; emit([(a[0], 1.02, a[1]), (b[0], 1.02, b[1]), (b[0], 1.012, b[1]), (a[0], 1.012, a[1])], [(b[1] - a[1], 0, a[0] - b[0])] * 4, [[0, 1, 2, 3]], ST)
    rod(.004, .19, SD, .0215, 1.011, 0, 'z', 6)

# ==================== 2. safety fence and light curtain posts (parts.js fence, curtainPost) ====================
def post(name, h, mat, y0=0):
    obj(name); box(.04, h - y0 - .004, .04, mat, 0, (h + y0 - .004) / 2, 0, .004, skip='-y')
    box(.042, .006, .042, BP, 0, h - .001, 0, .002, skip='-y')
    if y0: box(.046, .03, .046, SD, 0, y0 + .015, 0, .002)
    else:
        box(.12, .008, .10, mat, 0, .004, 0, .002, skip='-y')
        for x in (-.042, .042): bolt(x, .008, 0, '+y', .010, .010)
for nm, h, m, y0 in (('Fence_Post_2100', 2.1, DG, 0), ('Fence_Post_1100_Yellow', 1.1, YP, 0), ('Fence_Post_2000_Yellow', 2.0, YP, 0), ('Fence_Post_1100', 1.1, DG, 0), ('Fence_PostTop_1100to2100', 2.1, DG, 1.1)):
    KITS.setdefault('fence-kit', []).append((nm, .35, (lambda nm=nm, h=h, m=m, y0=y0: post(nm.replace('Fence_', 'Fence'), h, m, y0))))
def bay(tag, L, h, top, x0=.02, x1=None, leaf=False):
    """One mesh bay between two posts; x = 0 and L are the posts' middles."""
    x1 = L - .02 if x1 is None else x1; w = x1 - x0; c = (x0 + x1) / 2
    for y, m in ((.08, DG), (h - .03, top)): box(w, .025, .025, m, c, y, 0, .004, skip='' if leaf else '-x +x')
    for x in (x0 + .024, x1 - .024): box(.02, h - .135, .02, DG, x, .0925 + (h - .135) / 2, 0, .003, skip='-y +y')
    if not leaf:
        for x in (x0 + .007, x1 - .007):
            for y in (.3, h - .3): box(.016, .04, .032, SD, x, y, 0, .002)                                               # clips to the post
    a, b, y0, y1 = x0 + .034, x1 - .034, .0925, h - .0425
    if HI:
        n = max(1, round((b - a) / .05)); k = max(1, round((y1 - y0) / .05))
        for i in range(1, n): rod(.0015, y1 - y0, 'GalvanisedWire', a + (b - a) * i / n, (y0 + y1) / 2, .0013, 'y', 4, False)
        for j in range(1, k): rod(.0015, b - a, 'GalvanisedWire', c, y0 + (y1 - y0) * j / k, -.0013, 'x', 4, False)
    else:
        obj(f'FenceMesh_{tag}', (0, 0, 0)); quad([(a, y0, 0), (b, y0, 0), (b, y1, 0), (a, y1, 0)], (0, 0, 1), 'FenceMesh', [(0, 0), ((b - a) / .2, 0), ((b - a) / .2, (y1 - y0) / .2), (0, (y1 - y0) / .2)])
for h, tag, top in ((2.1, '2100', DG), (1.1, '1100_YellowTop', YP), (2.0, '2000_YellowTop', YP)):
    for L in ((2.4, 1.2, .6) if h != 2.0 else (1.27,)):
        nm = f'Fence_Bay_{tag}_W{round(L * 1000)}'
        def f(nm=nm, L=L, h=h, top=top): t = nm.replace('Fence_Bay_', ''); obj('FenceFrame_' + t); bay(t, L, h, top); return {'SNAP_NextPost': (L, 0, 0)}
        KITS['fence-kit'].append((nm, L + .3, f))
@piece('fence-kit', 1.5)
def Fence_Gate_1000():
    """Optional: a hinged door bay (the game has openings with light curtains instead)."""
    obj('GateLeaf', (.03, 0, 0)); bay('GateLeaf', 1.0, 2.1, YP, .035, .965, True); CUR[0] = 'GateLeaf'
    box(.86, .04, .022, DG, .5, 1.05, 0, .003, skip='-x +x')
    for y in (.35, 1.05, 1.75): rod(.011, .09, SD, .028, y, .018, 'y', 8); box(.05, .06, .006, SD, .05, y, .016, .002)
    box(.05, .17, .05, BP, .93, 1.05, 0, .006); 
    for s in (-1, 1): tube([(.93, 1.0, s * .024), (.93, 1.0, s * .07), (.93, 1.11, s * .07), (.93, 1.11, s * .024)], .008, SD, 6, .02)
    obj('GateLock'); box(.04, .16, .05, 'RedHandle', 1.0, 1.35, .045, .006); box(.05, .06, .04, YP, .95, 1.35, .035, .005)
    return {'SNAP_NextPost': (1.0, 0, 0)}
@piece('fence-kit', .5)
def LightPole_2050():
    """Pole of a robot cell's stack light: .06 thick, floor to 2.05 m, where the stack light's foot stands."""
    obj('LightPole'); lathe([(.03, .008), (.03, 2.042)], DG, 0, 0, 0, s=20 if HI else 14)
    lathe([(.03, 2.035), (.052, 2.036), (.052, 2.049), (.051, 2.05), (0, 2.05)], SD, 0, 0, 0, s=20 if HI else 14)
    box(.16, .01, .16, DG, 0, .005, 0, .003, skip='-y'); lathe([(.045, .01), (.031, .03)], DG, 0, 0, 0, s=20 if HI else 14)
    for x in (-.058, .058):
        for z in (-.058, .058): bolt(x, .01, z, '+y', .010, .010)
    return {'PLACE_StackLight': (0, 2.05, 0)}
def curtain(tag, h):
    obj(f'CurtainPost_{tag}'); y0, y1 = .02, h + .02
    box(.18, .02, .18, YP, 0, .01, 0, .004, skip='-y')
    for x in (-.07, .07):
        for z in (-.07, .07): bolt(x, .02, z, '+y', .010, .010)
    b, f = .045, .045                                                                    # housing: a channel, open where the lens strip sits (+x)
    a = [(f - .006, -.030), (f, -.030), (f, -b + .007), (f - .007, -b), (-b + .007, -b), (-b, -b + .007), (-b, b - .007), (-b + .007, b), (f - .007, b), (f, b - .007), (f, .030), (f - .006, .030)]
    for i, (p, q) in enumerate(zip(a, a[1:])):
        e = V((p[1] - q[1], q[0] - p[0])).normalized()
        emit([(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1])], [(e.x, 0, e.y)] * 4, [[0, 1, 2, 3]], YP)
    emit([(x, y1, z) for x, z in a[1:-1]], [(0, 1, 0)] * 10, [list(range(10))], YP)
    box(.012, h - .3, .052, 'DarkLens', .041, h / 2 + .02, 0, .003, skip='-x -y +y')       # emitter / receiver strip
    for y in (y0 + .075, y1 - .075): box(.008, .15, .0598, YP, .0405, y, 0, 0, skip='-x')
    box(.094, .025, .094, BP, 0, y1 + .0, 0, .005)
    rod(.012, .05, BP, -.055, .16, 0, 'x', 8); tube([(-.075, .16, 0), (-.105, .16, 0), (-.105, .02, 0)], .006, BP, 6, .03)
    if HI:
        for y in line(.3, h - .3, .08): box(.002, .012, .02, 'BlackPaint', .0475, y, 0, 0)
    obj(f'StatusLED_{tag}', (0, h + .04, 0)); lathe([(.016, 0), (.016, .010), (.011, .020), (0, .023)], 'StatusLED', 0, h + .0325, 0, s=10, crease=.5)
PAINT['DarkLens'] = ('#17191c', .1, .12)
KITS['fence-kit'] += [('LightCurtainPost_1900', .5, lambda: curtain('1900', 1.9)), ('LightCurtainPost_1100', .5, lambda: curtain('1100', 1.1))]

# ==================== 3. forklift-lane safety rail (scene.js buildHall: rails .08 at .55 and 1.05, posts .1 x 1.1) ====================
@piece('safety-rail', .6)
def SafetyRail_Post():
    obj('SafetyRailPost'); box(.1, 1.094, .1, SY, 0, .547, 0, .010, skip='-y'); box(.104, .012, .104, BP, 0, 1.094, 0, .004)
    box(.2, .012, .2, SY, 0, .006, 0, .003, skip='-y')
    for x in (-.075, .075):
        for z in (-.075, .075): bolt(x, .012, z, '+y', .012, .014)
@piece('safety-rail', 2.4)
def SafetyRail_Bay_2000():
    obj('SafetyRailBay_2000')
    for y in (.55, 1.05):
        box(1.90, .08, .08, SY, 1.0, y, 0, .010, skip='-x +x')
        for x, s in ((.054, 1), (1.946, -1)):
            box(.008, .13 if y < 1 else .10, .098, SY, x, y - (0 if y < 1 else .010), 0, .002)                         # end flange bolted to the post
    return {'SNAP_NextPost': (2, 0, 0)}

# ==================== 4. crossover stairs (plant.js makeStairs): x across the belt, z along it ====================
@piece('crossover-stairs', 6)
def CrossoverStairs():
    TOP, N, RUN, HF, W = 2.135, 7, .30, .82, 1.3; FOOT = HF + (N - 1) * RUN; ZR = W / 2 + .05; X0 = FOOT + RUN / 2
    obj('CrossoverStairs')
    box(HF * 2, .05, W, 'StairTread', 0, TOP - .025, 0, .005)
    for z in (-W / 2 + .1, 0, W / 2 - .1): box(HF * 2 - .04, .08, .05, YP, 0, TOP - .09, z, .004, skip='+y')
    for s in (-1, 1):
        box(HF * 2, .13, .012, YP, 0, TOP + .055, s * (W / 2 + .012), .003)                                            # kick plate
        box(HF * 2 + .06, .16, .05, YP, 0, TOP - .08, s * (W / 2 + .03), .006)                                         # deck side beam
        for x in (-1, 1):
            box(.08, TOP - .13, .08, YP, x * (HF - .06), (TOP - .13) / 2 + .01, s * (W / 2 - .06), .008, skip='-y +y')
            box(.18, .012, .16, YP, x * (HF - .06), .006, s * (W / 2 - .06), .003, skip='-y')
            for dz in (-.055, .055): bolt(x * (HF - .06) + x * .065, .012, s * (W / 2 - .06) + dz, '+y', .011, .012)
    for x in (-1, 1):                                                                                                    # bracing between the legs, beside the belt
        X = x * (HF - .06); box(.05, .05, W - .2, YP, X, .32, 0, .005, skip='-z +z')
        for s in (-1, 1): bar((X + s * .006, .36, -s * (W / 2 - .11)), (X + s * .006, TOP - .2, s * (W / 2 - .11)), .012, .045, YP, .002)
    grit = [(-.1, .004), (-.05, .004), (0, .004), (.05, .004)]
    for sx in (-1, 1):
        for j in range(1, N):
            tx = sx * (HF + (N - j) * RUN - RUN / 2); ty = j * TOP / N
            box(RUN + .01, .012, W, 'StairTread', tx, ty - .006, 0, .002); box(.012, .04, W, 'StairTread', tx - sx * (RUN / 2 - .001), ty - .024, 0, .002, skip='+y'); box(.012, .04, W, 'StairTread', tx + sx * (RUN / 2 - .001), ty - .026, 0, .002, skip='+y')
            box(.045, .010, W - .002, 'StairNosing', tx + sx * (RUN / 2 - .020), ty + .002, 0, .003); box(.006, .044, W - .002, 'StairNosing', tx + sx * (RUN / 2 + .007), ty - .018, 0, .002)
            if HI:
                for dx, _ in grit: box(.010, .003, W - .08, 'StairTread', tx + sx * dx, ty + .0008, 0, .001, skip='-y')
        if HI: box(.045, .010, W - .002, 'StairNosing', sx * (HF - .022), TOP + .002, 0, .003)
        else: box(.045, .010, W - .002, 'StairNosing', sx * (HF - .022), TOP + .002, 0, 0, skip='-y')
        run = X0 - HF
        for s in (-1, 1):
            z = s * (W / 2 + .03); dx, dy = -run, TOP; ll = math.hypot(dx, dy); nx, ny = dy / ll, -dx / ll                    # stringer: 200 deep, cut flat at the floor and plumb at the deck
            lo = lambda y, o: X0 - run * ((y - (TOP / 2 - .08 - TOP / 2) - o * ll / run) / TOP)                              # x where the band edge (o up from the middle line) is at height y
            P = [(sx * lo(0, -.1), 0), (sx * lo(0, .1), 0), (sx * HF, TOP - .08 + .1 * ll / run), (sx * HF, TOP - .08 - .1 * ll / run)]
            P[2] = (sx * HF, min(P[2][1], TOP + .0))
            if sx * 1 < 0: P.reverse()
            A = sum(P[i][0] * P[(i + 1) % 4][1] - P[(i + 1) % 4][0] * P[i][1] for i in range(4))
            if A < 0: P.reverse()
            slab(P, z - .006, z + .006, YP)
            C = [V((x_, y_)) for x_, y_ in P]                                                                                # channel lips along both long edges
            for e in range(4):
                a, b = C[e], C[(e + 1) % 4]
                if (b - a).length > 1.5: d = (b - a).normalized(); i = V((-d.y, d.x)) * .008; bar((*(a + i + d * .012), z + s * .018), (*(b + i - d * .012), z + s * .018), .036, .012, YP, .002)
            box(.16, .012, .12, YP, sx * (X0 - .05), .006, z + s * .015, .003, skip='-y')
            m = (HF + X0) / 2; my = TOP / 2; rodab((sx * m, my - .02, s * ZR), (sx * m, my + .99, s * ZR), .017, YP, 8, False)                     # middle handrail post
    for s in (-1, 1):
        z = s * ZR
        tube([(X0, .0, z), (X0, 1.0, z), (HF, TOP + 1.0, z), (-HF, TOP + 1.0, z), (-X0, 1.0, z), (-X0, .0, z)], .025, YP, 10, .14)
        tube([(X0, .5, z), (HF, TOP + .5, z), (-HF, TOP + .5, z), (-X0, .5, z)], .018, YP, 8, .10)
        for x in (-HF, HF): rodab((x, TOP - .05, z), (x, TOP + .99, z), .019, YP, 8, False)
        for x in (-X0, X0): box(.13, .010, .10, YP, x, .005, z, .003, skip='-y')
    if HI:
        for z in line(-W / 2 + .12, W / 2 - .12, .09): box(HF * 2 - .12, .003, .010, 'StairTread', 0, TOP + .0008, z, .001, skip='-y')
    return {'LIVE_FootInside': (FOOT + .6, 0, 0), 'LIVE_FootOutside': (-FOOT - .6, 0, 0)}

# ==================== 5. floor paint: flat pieces; y = height over the floor the game uses (keeps layers apart) ====================
def rect_(w, d, y, mat, cx=0, cz=0, rot=False):
    u = lambda x, z: ((x + cx * 0) / 1.1, z / 1.1); P = [(cx - w / 2, y, cz - d / 2), (cx - w / 2, y, cz + d / 2), (cx + w / 2, y, cz + d / 2), (cx + w / 2, y, cz - d / 2)]
    quad(P, (0, 1, 0), mat, [(p[0] / 1.1, p[2] / 1.1) for p in P])
def paint(nm, w, d, y, mat, gap=None, org=0):
    def f(): obj(nm.replace('Paint_', 'Paint')); rect_(w, d, y, mat, w / 2 if org else 0)
    KITS.setdefault('floor-markings', []).append((nm, (gap or w) + .3, f))
FY, FW = 'FloorPaintYellow', 'FloorPaintWhite'
paint('Paint_WalkwayEdge_250_L1100', 1.1, .25, .015, FY, org=1)
paint('Paint_CrosswalkBar_550x1450', .55, 1.45, .016, FW)
paint('Paint_LaneDash_1400x180', 1.4, .18, .024, FY)
paint('Paint_YellowLine_100_L1100', 1.1, .10, .015, FY, org=1)
paint('Paint_YellowLine_120_L1100', 1.1, .12, .015, FY, org=1)
paint('Paint_YellowLine_160_L1100', 1.1, .16, .017, FY, org=1)
paint('Paint_WhiteLine_100_L1100', 1.1, .10, .019, FW, org=1)
@piece('floor-markings', 4.8)
def Paint_StagingBox_4400x5200():
    obj('PaintStagingBox')
    for s in (-1, 1): rect_(4.4, .1, .019, FW, 0, s * 2.6); rect_(.1, 5.1, .019, FW, s * 2.2, 0)
paint('Paint_HatchTile_1100', 1.1, 1.1, .02, 'FloorPaintHatch')
@piece('floor-markings', 1.4)
def Floor_LaneCoat_1000(): obj('FloorLaneCoat'); rect_(1, 1, .012, 'FloorCoatGrey')
@piece('floor-markings', 1.5)
def Paint_LaneNumber_1200x1100(): return {'LIVE_LaneNumber': (0, .022, 0)}
# hopdecor.js: tape round the cap hopper / pallet zone; fkhelp.js: the forklift guide's arrows and box
PAINT.update(FloorTapeYellow=('#f0bd1e', 0, .6), GuidePaintYellow=('#ffd21f', 0, .6))
paint('Paint_TapeLine_80_L1000', 1.0, .08, .007, 'FloorTapeYellow', org=1)
@piece('floor-markings', .6)
def Paint_TapeCorner_300(): obj('PaintTapeCorner'); rect_(.34, .08, .007, 'FloorTapeYellow', .13, 0); rect_(.08, .26, .007, 'FloorTapeYellow', 0, .17)
@piece('floor-markings', 1.8)
def Paint_CapsOnlyStencil_1500x380(): return {'LIVE_CapsOnly': (0, .008, 0)}
def guide(o, y):
    emit([(x, y, z) for x, z in o], [(0, 1, 0)] * len(o), [list(range(len(o)))], 'GuidePaintYellow')
@piece('floor-markings', 1.0)
def Guide_Arrow():
    obj('GuideArrow'); guide([(-.36, -.1), (0, .22), (0, .04), (-.36, -.28)], .03); guide([(.36, -.1), (0, .22), (0, .04), (.36, -.28)], .03)
@piece('floor-markings', 1.3)
def Guide_ForksInBar_1000(): obj('GuideBar'); box(1, .012, .09, 'GuidePaintYellow', .5, .02, 0, 0, skip='-y')
@piece('floor-markings', 2.2)
def Guide_ForksInWords_1900x710(): return {'LIVE_ForksIn': (0, .03, 0)}

info = {}
for kit, ps in KITS.items():
    x = 0; total = 0; allobj = []; mats = set(); K = None
    if HI: K = bpy.data.collections.new(kit); sc.collection.children.link(K)
    roots = []
    for nm, w, f in ps:
        e = f() or {}; e = {n: v for n, v in e.items()}
        off = (x + (w / 2 if kit == 'floor-markings' or nm.startswith(('Fence_Post', 'Light')) else 0), 0, list(KITS).index(kit) * 8 if HI else 0); x += w + (.25 if kit != 'floor-markings' else 0)
        tag = nm if len(ps) > 1 else 'CrossoverStairs_Root'
        if e: e = {f'{n}_{nm}' if len(ps) > 1 else n: v for n, v in e.items()}
        r, made, t, m = finish(tag, e, off, K); roots.append(r); allobj += made; mats |= set(m); total += t
        c = [r_.matrix_basis @ v.co for r_ in made for v in r_.data.vertices]
        if c: lo = [min(q[i] for q in c) for i in range(3)]; hi = [max(q[i] for q in c) for i in range(3)]; sz = [round(hi[0] - lo[0], 3), round(hi[2] - lo[2], 3), round(hi[1] - lo[1], 3)]
        else: sz = [int(q) / 1000 if i_ != 1 else 0 for i_, q in enumerate(nm.split('_')[-1].replace('x', ' 0 ').split())]
        info[nm] = dict(kit=kit, tris=t, mats=m, size=sz, objects=[o.name for o in made], empties=list(e))
        print(f'{nm:36s} {t:6d} tris', sz, m)
    if HI: unwrap(allobj)
    else:
        bpy.ops.object.select_all(action='DESELECT')
        for r in roots:
            r.select_set(True)
            for c in r.children: c.select_set(True)
        p = os.path.join(OUT, kit + '.glb'); bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_yup=True, export_image_format='AUTO'); print('==', kit, total, 'tris', len(mats), 'materials', os.path.getsize(p) // 1024, 'kB')
        info['_' + kit] = dict(tris=total, mats=sorted(mats), kB=os.path.getsize(p) // 1024)
json.dump(info, open(os.path.join(HERE, 'work', 'info-hi.json' if HI else 'info.json'), 'w'), indent=1)
if HI:
    sc.unit_settings.system = 'METRIC'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'conveyors-source.blend'), compress=True); print('blend', os.path.getsize(os.path.join(OUT, 'conveyors-source.blend')) // 1024, 'kB')
