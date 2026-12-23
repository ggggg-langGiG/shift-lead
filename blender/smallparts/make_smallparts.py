# Small parts shared by several machines, built from code.
#   python make_smallparts.py [name ...]   -> <name>.glb (browser)
#   python make_smallparts.py --hi         -> smallparts-source.blend (high detail, one collection per part, for Unreal)
import random, json
from kitlib import *
import kitlib as K
A, EXTRA = {}, {}                                      # name -> builder; name -> empties
def asset(name, title, allpaint=False, **empties):
    def d(f): A[name] = (title, allpaint, f, empties); return f
    return d
def rx(a): return Matrix.Rotation(a, 3, 'X')
def rz(a): return Matrix.Rotation(a, 3, 'Z')
FRONT = AX['z']
def ball(r, mat, x, y, z, ax='y', s=12, n=4, rot=None): lathe([(r * math.cos(t), r * math.sin(t)) for t in (math.pi / 2 * i / n for i in range(n))] + [(0, r)], mat, x, y, z, ax, s, rot)
def screws(x, y, z, w, h, r=.006, d='+z', mat=SD):
    for i in (-1, 1):
        for j in (-1, 1): bolt(x + i * w, y + j * h, z, d, r, r * .7, mat)

# ---------- lights and sensors ----------
@asset('stack-light', 'StackLight', True)
def _():
    obj('Pole', (0, 0, 0)); lathe([(.04, 0), (.04, .008), (.036, .012), (.018, .014), (.018, .2), (.026, .206), (.044, .212), (.046, .216), (.046, .244), (.043, .2475), (0, .2475)], 'BlackPaint', 0, 0, 0, s=16)
    if HI:
        for k in range(3): a = 2.1 * k; bolt(.03 * math.cos(a), .0105, .03 * math.sin(a), '+y', .005, .004)
    for j, (n, m) in enumerate((('Green', 'LampGreen'), ('Amber', 'LampAmber'), ('Red', 'LampRed'))):
        y = .29 + j * .09; obj(f'Lamp_{n}', (0, y, 0), True)
        p = [(.0425, -.0425), (.0425, .0425)]                                     # one plain straight bulb, no ribs (the owner: that's how the real ones look)
        lathe(p, m, 0, y, 0, s=32 if HI else 20)
        obj('Rings', (0, 0, 0)); lathe([(.030, y + .0415), (.045, y + .0415), (.045, y + .0485), (.030, y + .0485)], 'BlackPaint', 0, 0, 0, s=16)
    obj('Cap', (0, .525, 0)); lathe([(.045, .515), (.046, .52), (.046, .53), (.038, .5365), (0, .5385)], 'BlackPaint', 0, 0, 0, s=16)

@asset('photo-eye', 'PhotoEye', True)
def _():
    obj('Housing'); box(.041, .07, .05, 'OrangePlastic', -.002, 0, 0, .004); box(.004, .052, .04, 'BlackPaint', .0205, 0, 0, .0015, skip='-x')
    for y, r in ((.009, .014), (-.0165, .008)):
        lathe([(r, 0), (r, .005), (r * .8, .006), (r * .72, .004)], 'BlackPaint', .0225, y, 0, 'x', 12); lathe([(r * .75, 0), (r * .5, .0025), (0, .0035)], 'LensDark', .0265, y, 0, 'x', 10)
    obj('Bracket'); box(.004, .078, .042, SD, -.0245, -.004, 0, .0015); box(.022, .004, .06, SD, -.034, -.041, 0, .0015)
    if HI: screws(-.0265, 0, 0, .0, .028, .004, '-x'); bolt(-.035, -.039, .02, '+y', .004, .003); bolt(-.035, -.039, -.02, '+y', .004, .003)
    obj('Cable'); rod(.0085, .02, 'BlackPaint', -.036, -.012, 0, 'x', 8); tube([(-.045, -.012, 0), (-.062, -.012, 0), (-.062, -.07, 0)], .0035, 'BlackRubber', 6, .015)
    obj('StatusLed', (-.005, .035, 0), True); lathe([(.0135, 0), (.0135, .006), (.0105, .015), (.005, .0195), (0, .0205)], 'LampGreen', -.005, .035, 0, s=10)
@asset('reflector', 'Reflector', True)
def _():
    obj('Reflector'); lathe([(0, -.012), (.04, -.012), (.04, -.004), (.0385, .003), (.0365, .005)], SD, 0, 0, 0, 'x', 20)
    p = [(.0365, .004)]; n = 5
    for i in range(n): r0 = .0355 * (1 - i / n); r1 = .0355 * (1 - (i + 1) / n); p += [(r0, .0065 if i % 2 else .005), (r1, .005 if i % 2 else .0065)]
    lathe(p[:1] + [(.0355, .005)], 'ReflectorRed', 0, 0, 0, 'x', 20)
    for i in range(n):                                 # rings of tiny facets, alternating light and dark like a cat's eye
        r0, r1 = .0355 * (1 - i / n), .0355 * (1 - (i + 1) / n); m = (18, 14, 10, 8, 6)[i] * (2 if HI else 1)
        for k in range(m):
            a, b = 2 * math.pi * k / m, 2 * math.pi * (k + 1) / m; q = [(.0062, r * math.cos(t), r * math.sin(t)) for r, t in ((r0, a), (r0, b), (r1, b), (r1, a))]
            if r1 < 1e-6: q = q[:3]
            emit(q, [V((1, .25 * math.cos(a + k), .25 * math.sin(a + k)))] * len(q), [list(range(len(q)))], 'ReflectorLight' if (k + i) % 2 else 'ReflectorRed')
    for s in (-1, 1): box(.006, .02, .02, SD, -.009, s * .044, 0, .0015); bolt(-.006, s * .047, 0, '+x', .0045, .003, 'BlackPaint')
def eyepost(h):
    obj('Post'); box(.03, h - .01, .03, ST, 0, h / 2 + .005, 0, .003, skip='-y'); box(.09, .008, .09, ST, 0, .004, 0, .002, skip='-y')
    for i in (-1, 1): bolt(i * .032, .008, i * .032, '+y', .008, .006)
    box(.05, .004, .05, SD, 0, h + .001, 0, .001)
@asset('eye-post', 'EyePost', True, PLACE_PhotoEye=(0, 1.12, 0))
def _(): eyepost(1.076)
@asset('eye-post-short', 'EyePostShort', True, PLACE_PhotoEye=(0, .265, 0))
def _(): eyepost(.221)
@asset('overhead-sensor', 'OverheadSensor', True)
def _():
    obj('Housing'); box(.08, .06, .08, 'OrangePlastic', 0, 0, 0, .006); rod(.022, .012, 'BlackPaint', 0, -.034, 0, 'y', 14); lathe([(.018, -.0405), (0, -.0425)][::-1], 'LensDark', 0, 0, 0, s=12)
    box(.05, .012, .05, SD, 0, .035, 0, .002); rod(.009, .024, 'BlackPaint', -.05, .008, 0, 'x', 8); tube([(-.06, .008, 0), (-.078, .008, 0), (-.078, .06, 0)], .0035, 'BlackRubber', 6, .015)
    obj('StatusLed', (.04, 0, 0), True); lathe([(.0145, 0), (.0145, .006), (.010, .019), (0, .026)], 'LampGreen', .04, 0, 0, 'x', 10)
@asset('panel-lamp', 'PanelLamp', True)
def _():
    obj('Bezel'); lathe([(0, -.045), (.05, -.045), (.05, -.02), (.046, -.015), (.036, -.013)], 'BlackPaint', 0, 0, 0, s=16)
    if HI:
        for k in range(12): a = math.pi * k / 6; box(.004, .018, .004, 'BlackPaint', .0505 * math.cos(a), -.033, .0505 * math.sin(a), .001)
    obj('Lamp', (0, 0, 0), True); n = 6; lathe([(.034, -.014)] + [(.035 * math.cos(t), .035 * math.sin(t)) for t in (math.pi / 2 * i / n for i in range(n))] + [(0, .035)], 'LampGreen', 0, 0, 0, s=14)
@asset('beacon-amber', 'BeaconAmber', True)
def _():
    obj('Base'); lathe([(0, -.082), (.074, -.082), (.074, -.06), (.07, -.055), (.05, -.055)], 'BlackPaint', 0, 0, 0, s=18)
    obj('Lamp', (0, 0, 0), True); p = [(.067, -.055)]                 # smooth lens, no ribs
    lathe(p + [(.067, .04), (.064, .056), (.055, .069), (.038, .077), (0, .08)], 'LampAmber', 0, 0, 0, s=32 if HI else 20)

# ---------- gear motor: gearbox at the mount (mount face z = -.09), motor along +z, fan at the end ----------
def gearbox():
    obj('Gearbox'); G = 'PaintedSteelGrey'; box(.19, .21, .165, G, 0, 0, -.0025, .012)
    rod(.082, .008, G, 0, 0, -.086, 'z', 24)                                                   # machined mounting boss
    for s in (-1, 1):                                                                          # side covers with screws, foot flanges
        d = '+x' if s > 0 else '-x'; plate(-.066, .066, -.088, .088, .006, G, d, (s * .095, 0, -.002), .002, .014, 2); lathe([(.052, 0), (.052, .004), (.046, .007), (0, .007)], G, s * .1005, 0, -.002, rot=AX['x'] if s > 0 else Matrix.Rotation(math.pi / 2, 3, 'Z'), s=18)
        for i in (-1, 1):
            for j in (-1, 1): bolt(s * .101, j * .076, -.002 + i * .054, d, .0065, .005)
        box(.028, .012, .15, G, s * .088, -.105, -.002, .003)
    for i in (-1, 0, 1): box(.176, .006, .008, G, 0, .1065, i * .045 - .002, .002, skip='-y')  # cast ribs on top
    for i in (-1, 1):
        for j in (-1, 1): bolt(i * .075, j * .085, .079, '+z', .009, .007)
    lathe([(.013, 0), (.013, .008), (.009, .011), (0, .011)], 'BlackPaint', .07, .105, .035, s=6)   # breather
    lathe([(.012, 0), (.012, .004), (0, .005)], 'YellowPaint', .1005, -.072, .0, 'x', 10)           # oil sight
def motorbody(dz=0, fan=False):
    obj('MotorBody', (0, 0, .24 + dz)); G = 'PaintedSteelGrey'; n = 20 if HI else 14
    lathe([(.05, .079), (.092, .079), (.092, .096), (.088, .1), (.076, .104), (.076, .352), (.088, .356), (.09, .36), (.09, .386), (.086, .39)] if not dz else [(0, .088), (.07, .088), (.088, .094), (.092, .1), (.092, .112), (.076, .116), (.076, .352), (.088, .356), (.09, .36), (.09, .386), (.086, .39)], G, 0, 0, dz, 'z', 24)
    for k in range(n):                                                                         # cooling fins
        a = 2 * math.pi * (k + .5) / n
        if abs(math.sin(a) - 1) < .2: continue                                                 # (room for the terminal box)
        box(.017, .0045, .246, G, .083 * math.cos(a), .083 * math.sin(a), .229 + dz, .0015, rz(a), skip='-x -z +z')
    if HI:
        for k in range(4): a = math.pi / 4 + k * math.pi / 2; bolt(.079 * math.cos(a), .079 * math.sin(a), .39 + dz, '+z', .006, .004)
    tz = .235 + dz; obj('TerminalBox', (0, .125, tz)); G2 = 'PaintedSteelDarkGrey' if fan else G
    box(.09, .02, .11, G, 0, .086, tz, .003, skip='-y'); box(.12, .062, .132, G2, 0, .125, tz, .005); box(.124, .01, .136, G2, 0, .16, tz, .003); screws_y(0, .165, tz, .05, .056)
    rod(.011, .022, 'BlackPaint', -.066, .122, tz - .03, 'x', 8); tube([(-.075, .122, tz - .03), (-.112, .122, tz - .03), (-.112, .02, tz - .03)], .007, 'BlackRubber', 6, .03) if not fan else rod(.011, .022, 'BlackPaint', -.066, .122, tz + .03, 'x', 8)
    obj('FanCover', (0, 0, .415 + dz)); D = 'BlackPaint'
    if fan:
        lathe([(.0885, .386), (.0885, .436), (.084, .4425), (.078, .4425), (.078, .438), (.083, .432), (.083, .39)], D, 0, 0, dz, 'z', 28)
        for r in (.066, .052, .038, .024): torus(r, .0022, D, 0, 0, .4395 + dz, '+z', 24, 4)
        for k in range(3): box(.158, .005, .004, D, 0, 0, .4395 + dz, 0, rz(math.pi * k / 3))
        rod(.014, .005, D, 0, 0, .4405 + dz, 'z', 12); lathe([(.083, .391), (0, .391)], RUB, 0, 0, dz, 'z', 20)
        obj('Fan', (0, 0, .41 + dz), True); rod(.022, .03, 'WhitePlastic', 0, 0, .412 + dz, 'z', 12)
        for k in range(7): a = 2 * math.pi * k / 7; box(.052, .003, .026, 'WhitePlastic', .046 * math.cos(a), .046 * math.sin(a), .412 + dz, 0, rz(a) @ rx(.6))
    else:
        lathe([(.0885, .386), (.0885, .432), (.083, .44), (.074, .441), (.074, .437), (.060, .437), (.060, .441), (.054, .441), (.054, .437), (.040, .437), (.040, .441), (.034, .441), (.034, .437), (.018, .437), (.018, .441), (0, .441)], D, 0, 0, dz, 'z', 24)
        for k in range(3): box(.15, .006, .005, D, 0, 0, .4395 + dz, 0, rz(math.pi * k / 3), skip='-z')
def screws_y(x, y, z, w, d):
    for i in (-1, 1):
        for j in (-1, 1): bolt(x + i * w, y, z + j * d, '+y', .005, .004)
@asset('gear-motor', 'GearMotor', True)
def _():
    gearbox(); motorbody()
    obj('LampBase', (0, .11, .06)); lathe([(.032, .1), (.032, .128), (.028, .133), (.02, .133)], 'BlackPaint', 0, 0, .06, s=14)
    obj('Lamp', (0, .16, .06), True); lathe([(.026, -.028), (.0275, .008), (.024, .022), (.013, .031), (0, .034)], 'LampGreen', 0, .16, .06, s=14)
@asset('motor-mount-roller', 'MotorMountRoller', True, PLACE_GearMotor=(0, .30, 1.10))
def _():
    y, z = .30, 1.10
    obj('MountPlate', (0, y, .995)); box(.34, .27, .035, RUB, 0, y - .02, .995, .006)
    for bx in (-.135, .135):
        for by in (-.1, .07): rod(.021, .004, SD, bx, y + by, 1.0145, 'z', 12); bolt(bx, y + by, 1.016, '+z', .016, .013, ST)
    obj('DriveShaft', (0, y, .92)); rod(.028, .15, ST, 0, y, .92, 'z', 16); rod(.045, .03, SD, 0, y, .962, 'z', 16)
@asset('motor-mount-turn', 'MotorMountTurn', True, PLACE_GearMotor_Scale1_3=(0, .25, 1.212))
def _():
    y = .25; obj('MountBlock', (0, y, 1.045)); box(.42, .36, .1, RUB, 0, y - .02, 1.045, .01); box(.05, .37, .104, 'PaintedSteelDarkGrey', -.12, y - .02, 1.045, .004); box(.05, .37, .104, 'PaintedSteelDarkGrey', .12, y - .02, 1.045, .004)
    for bx in (-.17, .17):
        for by in (-.14, .1): rod(.025, .004, SD, bx, y + by, 1.097, 'z', 12); bolt(bx, y + by, 1.098, '+z', .02, .015, ST)

# ---------- the motor close-up (mini-game): the same gear motor at 1.65, pulled .19 m apart for its coupling ----------
DA, DB = V((-.05, -.15, .105)), V((.45, .52, .105))   # (the game has z .06, half inside the gearbox)
RA, RB = .08, .13
COV = dict(x0=-.98, x1=.72, y0=-.48, y1=.8, z=.24)
BOLTS = [(COV[a] + s * .07, COV[b] + t * .07) for b, t in (('y0', 1), ('y1', -1)) for a, s in (('x0', 1), ('x1', -1))]
_d = DB - DA; LL = _d.xy.length; PHI = math.atan2(_d.y, _d.x); AL = math.acos((RA - RB) / LL); STR = math.sqrt(LL ** 2 - (RA - RB) ** 2)
LA, LB = RA * (2 * math.pi - 2 * AL), RB * 2 * AL; LOOP = LA + LB + 2 * STR
def on(c, r, th): return V((c.x + r * math.cos(PHI + th), c.y + r * math.sin(PHI + th), c.z))
def loop_at(s):
    s %= LOOP
    if s < LA: return on(DA, RA, AL + s / RA)
    s -= LA
    if s < STR: return on(DA, RA, -AL).lerp(on(DB, RB, -AL), s / STR)
    s -= STR
    if s < LB: return on(DB, RB, -AL + s / RB)
    return on(DB, RB, AL).lerp(on(DA, RA, AL), (s - LB) / STR)
def broken_path():
    a, b = on(DB, RB, -AL), on(DB, RB, AL); v = lambda *t: V(t); n = 14
    return smooth([a + v(.06, -.3, .05), a + v(.04, -.12, .02)] + [on(DB, RB, -AL + 2 * AL * k / n) for k in range(n + 1)] + [b + v(.05, -.18, .02), b + v(.02, -.38, .04)])
def smooth(P, step=.012):
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]; n = max(1, round((p2 - p1).length / step))
        for k in range(n): t = k / n; out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return out + [P[-1]]
def resample(P, d):
    out, left = [P[0]], d
    for a, b in zip(P, P[1:]):
        l = (b - a).length; s = left
        while s <= l: out.append(a.lerp(b, s / l)); s += d
        left = s - l
    return out
VB = [(-.012, .008), (-.012, -.008), (.007, -.014), (.007, .014)]                             # V-belt section
def chain(P, closed, w=.012):
    n = len(P)
    for i in range(n if closed else n - 1):
        a, b = P[i], P[(i + 1) % n]; c = (a + b) / 2; t = b - a; an = math.atan2(t.y, t.x); l = t.length; o = w if i % 2 else w - .0035
        for s in (-1, 1): box(l + .011, .0145, .003, 'ChainSteel', c.x, c.y, c.z + s * o, .001 if HI else 0, rz(an))
        rod(.0062, 2 * w + .006 if i % 2 else 2 * w - .004, ST, a.x, a.y, a.z, 'z', 8 if HI else 5, b=.001)
def sheave(c, R):
    r = R * .42; lathe([(0, -.022), (r, -.022), (r, -.01), (R - .024, -.01), (R - .022, -.02), (R + .004, -.02), (R + .006, -.017), (R - .014, -.0085), (R - .014, .0085), (R + .006, .017), (R + .004, .02), (R - .022, .02), (R - .024, .01), (r, .01), (r, .028), (r - .004, .031), (0, .031)], ST, *c, 'z', 36)
    hub(c, R, r)
def hub(c, R, r):
    for k in range(5): a = 2 * math.pi * k / 5; m = (R - .022 + r) / 2; q = (R - .022 - r) * .36; lathe([(q + .003, 0), (q + .002, .0018), (q, .0018), (q - .001, .0006), (0, .0006)], RUB, c.x + m * math.cos(a), c.y + m * math.sin(a), c.z + .0098, 'z', 12)
    rod(.026, .012, 'BlackPaint', c.x, c.y, c.z + .032, 'z', 16); box(.009, .014, .012, SD, c.x, c.y + .028, c.z + .0265, 0)
    bolt(c.x, c.y, c.z + .038, '+z', .012, .007)
def sprocket(c, R, pitch, ph):
    n = round(2 * math.pi * R / pitch); q = []
    for i in range(n):
        for f, r in ((-.27, R - .006), (-.09, R + .0085), (.09, R + .0085), (.27, R - .006)): a = ph + 2 * math.pi * (i + .5 + f) / n; q.append((math.cos(a), math.sin(a), r))
    k = len(q); ri = R - .02
    for s in (-1, 1):
        vs = [(c.x + x * r, c.y + y * r, c.z + s * .0055) for x, y, r in q] + [(c.x + x * ri, c.y + y * ri, c.z + s * .0055) for x, y, r in q]
        emit(vs, [(0, 0, s)] * (2 * k), [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)], SD)
    for i in range(k):
        a, b = q[i], q[(i + 1) % k]; A_, B_ = (c.x + a[0] * a[2], c.y + a[1] * a[2]), (c.x + b[0] * b[2], c.y + b[1] * b[2]); nn = (B_[1] - A_[1], A_[0] - B_[0], 0)
        emit([(*A_, c.z - .0055), (*B_, c.z - .0055), (*B_, c.z + .0055), (*A_, c.z + .0055)], [nn] * 4, [[0, 1, 2, 3]], SD)
    r = R * .42; lathe([(0, -.022), (r, -.022), (r, -.0055), (ri, -.0055)], ST, *c, 'z', 28); lathe([(ri, .0055), (R - .024, .0098), (r, .0098), (r, .028), (r - .004, .031), (0, .031)], ST, *c, 'z', 28); hub(c, R, r)
def guard_bolt(x, y, z):
    lathe([(0, -.062), (.011, -.062), (.013, -.059), (.013, 0)], SD, x, y, z, 'z', 10)
    if HI:
        for i in range(9): torus(.0128, .0016, SD, x, y, z - .012 - i * .0052, '+z', 12, 4)
    lathe([(.042, 0), (.042, .0045), (.04, .006), (.034, .006)], ST, x, y, z, 'z', 18)
    q = [(math.cos(math.pi * k / 3), math.sin(math.pi * k / 3)) for k in range(6)]; r, r2 = .034, .029
    for i in range(6):
        (a, b), (c, d) = q[i], q[(i + 1) % 6]; n = (a + c, b + d, 0)
        emit([(x + a * r, y + b * r, z + .006), (x + c * r, y + d * r, z + .006), (x + c * r, y + d * r, z + .03), (x + a * r, y + b * r, z + .03)], [n] * 4, [[0, 1, 2, 3]], ST)
        emit([(x + a * r, y + b * r, z + .03), (x + c * r, y + d * r, z + .03), (x + c * r2, y + d * r2, z + .035), (x + a * r2, y + b * r2, z + .035)], [(n[0] * .5, n[1] * .5, 1)] * 4, [[0, 1, 2, 3]], ST)
    emit([(x + a * r2, y + b * r2, z + .035) for a, b in q], [(0, 0, 1)] * 6, [[0, 1, 2, 3, 4, 5]], ST)
def find_cap():                                        # THE cap (caps/scripts/cap_shape.py): one shape for every cap in the plant
    for q in ('../caps/scripts', '../../caps/out/scripts'):
        if os.path.exists(os.path.join(HERE, q, 'cap_shape.py')): sys.path.insert(0, os.path.join(HERE, q)); break
    import cap_shape; return cap_shape.cap
@asset('motor-closeup', 'MotorCloseup', **{f'PLACE_BoltTray_{k + 1}': (1.12 + k * .13, -.47, .12) for k in range(4)}, PLACE_CoverAside=(-.5, -.9, .75), PLACE_DebrisInDrive=(.32, .4, .1))
def _():
    G, GD = 'PaintedSteelGrey', 'PaintedSteelDarkGrey'
    obj('Backdrop', (0, 0, 0), True)                    # the conveyor's side frame the motor hangs on, the mounting plate, the bench
    box(3.6, .2, .05, 'Galvanised', .3, .78, -.195, .006)
    for y in (.69, .87): box(3.6, .02, .08, 'Galvanised', .3, y, -.18, .004)
    for k in range(-5, 7):
        x = .3 + k * .3; rod(.045, .1, ST, x, .86, -.115, 'z', 16); rod(.012, .03, SD, x, .86, -.06, 'z', 6); bolt(x + .15, .75, -.17, r=.012)
    for x in (-1.2, 1.75):
        box(.08, 1.69, .07, 'Galvanised', x, -.135, -.18, .008); box(.18, .02, .18, 'Galvanised', x, -.99, -.18, .004)
        for i in (-1, 1): bolt(x + i * .065, -.98, -.18 + .065 * i, '+y', .012)
        for y in (.73, .84): bolt(x, y, -.17, r=.014)
    box(1.95, 1.4, .04, GD, -.15, .15, -.3, .008)
    for x in (-1.06, .76):
        for y in (-.48, .1, .78): bolt(x, y, -.28, r=.016)
    B0 = (1.38, -.56, .1); box(.85, .05, .55, 'BenchBlue', *B0, .008); box(.85, .012, .55, SD, 1.38, -.531, .1, .003)
    for x in (-.38, .38):
        for z in (-.22, .22): box(.04, .4, .04, ST, 1.38 + x, -.79, .1 + z, .005); box(.06, .012, .06, RUB, 1.38 + x, -1.0, .1 + z, .003)
    for z in (-.22, .22): box(.74, .03, .02, ST, 1.38, -.88, .1 + z, .003)
    for a, b, c, d in ((.56, .16, 0, 0),): box(a, .006, b, RUB, 1.31, -.522, .12, .001)          # bolt tray with a rim
    for s in (-1, 1): box(.56, .024, .008, RUB, 1.31, -.513, .12 + s * .078, .002); box(.008, .024, .16, RUB, 1.31 + s * .278, -.513, .12, .002)
    XF[0] = Matrix.Translation((DA.x, DA.y, -.1)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y') @ Matrix.Scale(1.65, 4)
    DZ = .115; gearbox(); motorbody(DZ, True); XF[0] = Matrix.Identity(4)
    obj('MotorBase', (-.45, -.34, -.1)); box(.76, .03, .36, GD, -.42, -.365, -.1, .006)
    for x in (-.74, -.5):
        for z in (-.19, -.01): box(.05, .1, .04, G, x, -.305, z, .006)
        for z in (-.25, .05): bolt(x, -.35, z, '+y', .014)
    for x in (-.7, -.15): box(.02, .14, .2, GD, x, -.44, -.18, .004)
    rod(.035, .24, ST, -.3, DA.y, -.1, 'x', 16)
    rod(.03, .1, ST, DA.x, DA.y, .06, 'z', 16)
    obj('RollerShaft', (DB.x, DB.y, 0)); rod(.035, .4, ST, DB.x, DB.y, -.1, 'z', 16); lathe([(.1, -.28), (.1, -.262), (.075, -.255), (.065, -.22), (.045, -.215), (.036, -.215)], GD, DB.x, DB.y, 0, 'z', 20)
    for k in range(4): a = math.pi / 4 + k * math.pi / 2; bolt(DB.x + .085 * math.cos(a), DB.y + .085 * math.sin(a), -.262, r=.012)
    # overload reset button and lamp on the terminal box
    ty = DA.y + .21; obj('ResetBezel', (-.68, ty, 0)); lathe([(.045, 0), (.045, .007), (.041, .01), (.036, .01)], 'YellowPaint', -.68, ty, 0, 'z', 20)
    obj('ResetButton', (-.68, ty, 0), True); lathe([(.034, -.03), (.034, .02), (.031, .025), (.02, .022), (0, .021)], 'RedHandle', -.68, ty, 0, 'z', 20)
    obj('LampBezel', (-.58, ty, 0)); lathe([(.03, 0), (.03, .005), (.022, .007)], 'BlackPaint', -.58, ty, 0, 'z', 16)
    obj('OverloadLamp', (-.58, ty, 0), True); lathe([(.022, 0), (.022, .008), (.015, .015), (0, .018)], 'LampRed', -.58, ty, 0, 'z', 14)
    # coupling: two hubs and a rubber spider
    c = (-.3, DA.y, -.1); obj('Coupling', c, True)
    for s in (-1, 1):
        lathe([(.036, -.045), (.06, -.045), (.062, -.03), (.096, -.024), (.1, -.02), (.1, .008), (.036, .012)] if s < 0 else [(.036, -.012), (.1, -.008), (.1, .02), (.096, .024), (.062, .03), (.06, .045), (.036, .045)], ST, c[0] + s * .021, c[1], c[2], 'x', 28)
        for k in range(3): a = 2 * math.pi * k / 3 + (s > 0) * math.pi / 3; box(.026, .03, .036, ST, c[0] + s * .006, c[1] + .083 * math.cos(a), c[2] + .083 * math.sin(a), .003, rx(a))
    for k in range(6): a = math.pi * k / 3 + math.pi / 6; box(.02, .032, .038, 'OrangeRubber', c[0], c[1] + .084 * math.cos(a), c[2] + .084 * math.sin(a), .005, rx(a))
    rod(.07, .02, 'OrangeRubber', *c, 'x', 20)
    for a in (0, math.pi): box(.016, .02, .018, 'BlackPaint', c[0] - .053, c[1] + math.cos(a) * .064, c[2], .003)
    # pulleys and sprockets: the belt pair or the chain pair is shown
    N = round(LOOP / .0264) // 2 * 2; PIT = LOOP / N; cp = [loop_at(i * PIT) for i in range(N)]
    phase = lambda c: (lambda p: math.atan2(p.y - c.y, p.x - c.x))(min(cp, key=lambda p: (p - (c + (c - (DA + DB) / 2).normalized() * .1)).length))
    for n, cc, R in (('Drive', DA, RA), ('Driven', DB, RB)):
        obj(n + 'Pulley_Belt', cc, True); sheave(cc, R)
        obj(n + 'Sprocket_Chain', cc, True); sprocket(cc, R, PIT, phase(cc))
    arc = [on(DA, RA, AL + (2 * math.pi - 2 * AL) * k / 16) for k in range(17)] + [on(DB, RB, -AL + 2 * AL * k / 20) for k in range(21)]
    obj('DriveBelt', (0, 0, 0), True); sweep(arc, VB, 'BeltRubber', True)
    obj('DriveBelt_Snapped', (0, 0, 0), True); sweep(resample(broken_path(), .025), VB, 'BeltRubber', False)
    obj('DriveChain', (0, 0, 0), True); chain(cp, True)
    obj('DriveChain_Snapped', (0, 0, 0), True); chain(resample(broken_path(), PIT), False)
    tilt = Matrix.Rotation(-math.pi / 2 + .25, 4, 'X')
    for nm, x in (('SpareBelt', 1.2), ('SpareChain', 1.56)):
        XF[0] = Matrix.Translation((x, -.48, -.05)) @ tilt; obj(nm, (0, 0, 0), True); m = 36; ax, ay = (.14, .084) if x < 1.3 else (.14, .09)
        P = [V((ax * math.cos(2 * math.pi * k / m), ay * math.sin(2 * math.pi * k / m), 0)) for k in range(m)]
        if x < 1.3: sweep(P, VB, 'BeltRubber', True)
        else:
            dense = [V((ax * math.cos(2 * math.pi * k / 720), ay * math.sin(2 * math.pi * k / 720), 0)) for k in range(721)]; tot = sum((b - a).length for a, b in zip(dense, dense[1:])); chain(resample(dense, tot / 28 * .9999)[:28], True)
        XF[0] = Matrix.Identity(4)
    # guard cover: a folded yellow box, open at the back
    obj('GuardCover', (0, 0, 0), True); x0, x1, y0, y1, z = (COV[k] for k in ('x0', 'x1', 'y0', 'y1', 'z')); Y = 'YellowPaint'; cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    box(w + .02, h + .02, .02, Y, cx, cy, z - .01, .007)
    for y in (y0, y1): box(w + .02, .02, .41, Y, cx, y, z - .225, .005)
    for x in (x0, x1): box(.02, h - .02, .41, Y, x, cy, z - .225, .005)
    loops([(x0 + .14, x1 - .14, y0 + .14, y1 - .14, 0), (x0 + .152, x1 - .152, y0 + .152, y1 - .152, .008)], '+z', (0, 0, z), Y, .03, 3, cap=True)   # pressed panel
    zz = z + .008
    for x, y in BOLTS: lathe([(.056, 0), (.054, .003), (.043, .003)], Y, x, y, z - .0005, 'z', 18)
    for k in range(7 if HI else 6):                                                            # louvres
        yy = y1 - .24 - k * .055; box(.5, .016, .004, 'BlackPaint', cx - .3, yy, zz + .0005, 0, skip='-z'); emit([(cx - .55, yy + .008, zz), (cx - .05, yy + .008, zz), (cx - .05, yy + .008, zz + .001), (cx - .55, yy + .008, zz + .001)], [(0, 1, 0)] * 4, [[0, 1, 2, 3]], 'BlackPaint')
        box(.51, .022, .004, Y, cx - .3, yy + .012, zz + .008, .001, rx(.55))
    plate(-.16, .16, -.05, .05, .003, 'BlackPaint', '+z', (cx + .42, y1 - .24, zz), .001, .008, 2)
    q = [(cx + .3 + .032 * math.cos(math.pi / 2 + 2 * math.pi * k / 3), y1 - .248 + .032 * math.sin(math.pi / 2 + 2 * math.pi * k / 3), zz + .0036) for k in range(3)]; emit(q, [(0, 0, 1)] * 3, [[0, 1, 2]], Y)
    for i in range(3): box(.16 - .03 * i, .008, .001, Y, cx + .45 - .015 * i, y1 - .215 - i * .024, zz + .0036, 0, skip='-z')
    dhx, dhy = cx, cy - .32
    for dx in (-.16, .16): rod(.018, .008, SD, dhx + dx, dhy, zz + .003, 'z', 12)
    tube([(dhx - .16, dhy, zz), (dhx - .16, dhy, zz + .055), (dhx + .16, dhy, zz + .055), (dhx + .16, dhy, zz)], .011, 'BlackPaint', 8, .03)
    for k, (x, y) in enumerate(BOLTS): obj(f'GuardBolt_{k + 1}', (x, y, z), True); guard_bolt(x, y, z)
    # the jams: a cap or a crumple of shrink wrap caught in the drive
    p = V((DB.x - .13, DB.y - .12, .1)); XF[0] = Matrix.Translation(p) @ (Matrix.Rotation(.5, 4, 'X') @ Matrix.Rotation(.3, 4, 'Y'))
    obj('Debris_Cap', (0, 0, 0), True); W_, F_, C_ = find_cap()('src' if HI else 'hi', True); q = 0; key, vs_, ns_, fs_ = {}, [], [], []
    for f in F_:                                       # the plant's own bottle cap, its pull tab toward the front
        g = []
        for i in f:
            n_ = C_[q]; q += 1; k = (i, tuple(round(c, 3) for c in n_))
            if k not in key: key[k] = len(vs_); vs_.append((W_[i][0], W_[i][2], -W_[i][1])); ns_.append((n_[0], n_[2], -n_[1]))
            g.append(key[k])
        fs_.append(g)
    emit(vs_, ns_, fs_, 'WhitePlastic')
    XF[0] = Matrix.Translation(p); obj('Debris_ShrinkWrap', (0, 0, 0), True); import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3 if HI else 2, radius=.08); rnd = random.Random(4)
    for v in bm.verts: k = rnd.uniform(.72, 1.25); v.co = V((v.co.x * 1.4 * k, v.co.y * .7 * k, v.co.z * .9 * k))
    bm.normal_update()
    for f in bm.faces: emit([v.co.copy() for v in f.verts], [f.normal * .6 + v.normal * .4 for v in f.verts], [[0, 1, 2]], 'ShrinkWrap')
    bm.free(); XF[0] = Matrix.Identity(4)

# ---------- control panels: origin on the floor under the machine's wall (or under the post), front toward +z ----------
def screen(w, h, x, y, z, b=.018):
    """A flush bezel and the live screen (its own object, UV 0..1 left to right, bottom to top)."""
    obj('ScreenBezel', (x, y, z)); ring(-w / 2 - b, w / 2 + b, -h / 2 - b, h / 2 + b, b + .002, .008, 'BlackPaint', '+z', (x, y, z), r=.014, n=2, b=.003)
    obj('LIVE_Screen', (x, y, z), True); emit([(x + i * w / 2, y + j * h / 2, z + .004) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 0, 1)] * 4, [[0, 1, 2, 3]], 'Screen', [(0, 0), (1, 0), (1, 1), (0, 1)])
def button(x, y, z, mat, r=.018):
    lathe([(r * 1.5, 0), (r * 1.5, .005), (r * 1.15, .007), (r, .007)], ST, x, y, z, 'z', 14); lathe([(r, .004), (r, .014), (r * .8, .017), (0, .017)], mat, x, y, z, 'z', 12)
def selector(x, y, z):
    lathe([(.027, 0), (.027, .005), (.02, .008), (0, .008)], 'BlackPaint', x, y, z, 'z', 14); box(.01, .036, .014, 'BlackPaint', x, y, z + .014, .003, rz(-.7))
def estop(x, y, z, plate_r=.06, name='EStop_Button'):
    obj('EStop_Base', (x, y, z)); lathe([(plate_r, 0), (plate_r, .01), (plate_r - .003, .012), (.03, .012)], 'YellowPaint', x, y, z, 'z', 24); lathe([(.03, .01), (.03, .018), (.022, .02)], 'BlackPaint', x, y, z, 'z', 16)
    obj(name, (x, y, z + .012), True); lathe([(.021, .006), (.021, .018), (.043, .022), (.045, .027), (.045, .034), (.04, .041), (.02, .045), (0, .046)], 'RedHandle', x, y, z, 'z', 22)
def cabinet(w, h, d, y, z0, mat=ST, gap=0, glands=2, door=True):
    obj('Enclosure', (0, y, z0)); box(w, h, d - .012, mat, 0, y, z0 + (d - .012) / 2, .008); f = z0 + d
    plate(-w / 2 + .008, w / 2 - .008, -h / 2 + .008, h / 2 - .008, .012, mat, '+z', (0, y, f - .012), .003, .012, 2)
    box(w + .02, .012, d + .02, SD if mat == ST else mat, 0, y + h / 2 + .004, z0 + d / 2 + .008, .003)                                        # rain lip
    n = 2 if h < .6 else 3
    for i in range(n): hy = y - h * .36 + h * .72 * i / (n - 1); rod(.007, min(.06, h * .16), SD, -w / 2 - .001, hy, f - .006, 'y', 8)
    for hy in ((y,) if h < .6 else (y - h * .3, y + h * .3)): lathe([(.013, 0), (.013, .004), (.009, .006), (0, .006)], SD, w / 2 - .03, hy, f, 'z', 10); box(.004, .014, .002, 'BlackPaint', w / 2 - .03, hy, f + .006, 0)
    for i in range(glands): gx = (i - (glands - 1) / 2) * min(.09, w * .3); rod(.013, .024, 'BlackPaint', gx, y - h / 2 - .012, z0 + d * .4, 'y', 8)
    if gap:                                                                                        # stand-off rails back to the machine's wall
        for s in (-1, 1): box(w * .8, .04, gap, SD, 0, y + s * h * .32, z0 - gap / 2, .003)
    return f
def post(h, s, y0=0):
    obj('Post'); box(s, h - .01, s, 'PaintedSteelGrey', 0, h / 2 + .005, 0, .005, skip='-y'); box(.18, .012, .18, 'PaintedSteelGrey', 0, .006, 0, .003, skip='-y')
    for i in (-1, 1):
        for j in (-1, 1): bolt(i * .065, .012, j * .065, '+y', .01)
@asset('touch-panel', 'TouchPanel', PLACE_PanelLamp=(0, 1.88, .38))
def _():
    obj('SideArm', (0, 1.62, 0)); box(.1, .14, .012, SD, 0, 1.62, .006, .003); screws(0, 1.62, .012, .035, .052, .007)
    tube([(0, 1.62, .01), (0, 1.62, .3)], .024, ST, 14); lathe([(.034, 0), (.034, .02), (.026, .026)], SD, 0, 1.62, .012, 'z', 14); box(.12, .12, .03, SD, 0, 1.62, .284, .006)
    f = cabinet(.56, .42, .07, 1.62, .295, glands=0); screen(.42, .3, 0, 1.66, f)
    obj('Buttons', (0, 1.45, f)); button(-.02, 1.455, f, 'GreenButton', .014); button(-.09, 1.455, f, 'BlackPaint', .014)
    estop(.2, 1.45, f, .045)
@asset('control-box-robot', 'ControlBoxRobot', PLACE_PanelLamp=(0, 1.62, .08))
def _():
    post(1.3, .05); f = cabinet(.32, .42, .14, 1.45, -.07, 'PaintedSteelGrey'); screen(.24, .14, 0, 1.44, f, .012)
    obj('Buttons', (0, 1.3, f)); button(-.1, 1.31, f, 'GreenButton', .014); button(-.045, 1.31, f, 'BlackPaint', .014); selector(.01, 1.31, f); estop(.09, 1.31, f, .038)
@asset('control-box-reject', 'ControlBoxReject', PLACE_PanelLamp=(0, 1.64, 0))
def _():
    post(1.35, .05); f = cabinet(.2, .3, .14, 1.45, -.07, 'PaintedSteelGrey', glands=1)
    obj('Buttons', (0, 1.5, f)); button(-.04, 1.53, f, 'GreenButton', .015); button(.02, 1.53, f, 'RedHandle', .015); selector(-.01, 1.455, f); plate(-.07, .05, -.015, .015, .002, 'BlackPaint', '+z', (0, 1.385, f), .0005)
@asset('panel-sniffer', 'PanelSniffer', PLACE_PanelLamp=(.17, 1.66, .08))
def _():
    obj('Post'); box(.06, 1.2, .06, ST, 0, .6, 0, .005, skip='-y'); box(.2, .012, .2, ST, 0, .006, 0, .003, skip='-y')
    for i in (-1, 1):
        for j in (-1, 1): bolt(i * .075, .012, j * .075, '+y', .011)
    f = cabinet(.4, .5, .12, 1.45, -.06, glands=2); screen(.3, .3, 0, 1.5, f); obj('Buttons', (0, 1.26, f)); button(-.1, 1.265, f, 'GreenButton', .016); button(-.03, 1.265, f, 'BlackPaint', .016); selector(.06, 1.265, f)
def wallpanel(w, sy, gap=.05, scr=True):
    f = cabinet(w, 1.2, .3, 1.3, gap, gap=gap, glands=3); obj('Vent', (0, .9, f))
    for i in range(7 if HI else 5): box(w * .5, .008, .008, 'BlackPaint', 0, .82 + i * .024, f + .001, .001, skip='-z')
    if scr: screen(.3, .3, 0, sy, f)
    obj('Buttons', (0, 1.3, f)); y = 1.32 if scr else 1.5; button(-.13, y, f, 'GreenButton'); button(-.06, y, f, 'BlackPaint'); button(.01, y, f, 'BlackPaint'); selector(.09, y, f); estop(0, y - .15, f, .05)
@asset('panel-decapper', 'PanelDecapper', PLACE_PanelLamp=(0, 1.84, .37))
def _(): wallpanel(.5, 1.6)
@asset('panel-capper', 'PanelCapper', PLACE_PanelLamp_Narrow=(.18, 1.76, .37))
def _(): wallpanel(.6, 1.6, scr=False)
@asset('panel-capper-wide', 'PanelCapperWide', PLACE_PanelLamp=(.28, 1.76, .37))
def _(): wallpanel(.9, 1.6, scr=False)
@asset('status-box', 'StatusBox', PLACE_PanelLamp=(0, 1.68, .11))
def _():
    f = cabinet(.26, .36, .1, 1.6, 0, glands=1); obj('Buttons', (0, 1.55, f)); button(-.05, 1.56, f, 'GreenButton', .015); button(.03, 1.56, f, 'BlackPaint', .015); plate(-.08, .08, -.015, .015, .002, 'BlackPaint', '+z', (0, 1.49, f), .0005)

# ---------- switches, boxes, valve, pump, tag ----------
@asset('e-stop', 'EStop', True)
def _(): estop(0, 0, 0, name='Button')
@asset('lockout-switch', 'LockoutSwitch', True)
def _():
    obj('Box'); box(.13, .17, .06, 'PaintedSteelGrey', 0, 0, .03, .008, skip='-z'); plate(-.066, .066, -.086, .086, .016, 'PaintedSteelGrey', '+z', (0, 0, .06), .004, .012, 2); screws(0, 0, .076, .055, .075, .005)
    lathe([(.044, 0), (.044, .008), (.04, .011), (.02, .011)], 'YellowPaint', 0, 0, .076, 'z', 22); rod(.012, .02, 'BlackPaint', 0, -.095, .03, 'y', 8); rod(.012, .02, 'BlackPaint', 0, .095, .03, 'y', 8)
    obj('Handle', (0, 0, .087), True); R = rz(.6); lathe([(.026, 0), (.026, .012), (.022, .015), (0, .015)], 'RedHandle', 0, 0, .087, 'z', 18); box(.028, .11, .022, 'RedHandle', 0, 0, .1, .005, R)
    o = R @ V((0, .044, 0)); rod(.0055, .0235, 'BlackPaint', o.x, o.y, .1, 'z', 8)                    # padlock hole
@asset('junction-box', 'JunctionBox', True)
def _():
    obj('Box'); G = 'PaintedSteelGrey'; box(.2, .26, .085, G, 0, 0, .0425, .008, skip='-z'); plate(-.103, .103, -.133, .133, .015, G, '+z', (0, 0, .085), .004, .014, 2); screws(0, 0, .1, .085, .115, .007)
    for s in (-1, 1): box(.03, .3, .006, SD, s * .07, 0, .003, .001); bolt(s * .07, .141, .006); bolt(s * .07, -.141, .006)
    for x in (-.055, 0, .055): rod(.013, .026, 'BlackPaint', x, -.142, .045, 'y', 8)
def valve(p):
    obj('Body'); r = p * 1.15; g = p + .045
    prof = [(p, -.16), (g, -.16), (g, -.135), (p + .012, -.13), (r, -.085), (r + .012, -.03), (r + .012, .03), (r, .085), (p + .012, .13), (g, .135), (g, .16), (p, .16)]
    lathe(prof, SD, 0, 0, 0, 'y', 20)
    for s in (-1, 1): bolts_round(0, s * .135, 0, p + .03, 8, '+y' if s < 0 else '-y', .009)
    lathe([(.055, 0), (.055, p + .02), (.07, p + .022), (.07, p + .04), (.03, p + .046), (.026, p + .085), (.012, p + .088), (.012, p + .155), (0, p + .155)], SD, 0, 0, 0, 'z', 16)
    for s in (-1, 1): box(.012, .02, .09, SD, s * .035, 0, p + .075, .002)
    obj('HandWheel', (0, 0, p + .14), True); z = p + .14; torus(.11, .013, 'RedHandle', 0, 0, z, '+z', 28 if HI else 20, 8 if HI else 6); lathe([(0, -.014), (.026, -.014), (.026, .014), (0, .014)], 'RedHandle', 0, 0, z, 'z', 12)
    for k in range(5): a = 2 * math.pi * k / 5; box(.086, .016, .01, 'RedHandle', .065 * math.cos(a), .065 * math.sin(a), z, .003, rz(a))
    bolt(0, 0, z + .014, '+z', .011)
@asset('pipe-valve-130', 'PipeValve130', True)
def _(): valve(.13)
@asset('pipe-valve-110', 'PipeValve110', True)
def _(): valve(.11)
@asset('pump-skid', 'PumpSkid', PLACE_PipeTop=(.13, 1.125, 0))
def _():                                                # the washer's pump on its own; origin = middle of the skid on the floor
    BL = 'PaintedSteelBlue'; y = .32; obj('Skid')
    box(1.2, .07, .65, ST, 0, .045, 0, .008); [box(.08, .012, .08, RUB, x, .006, z, .002) for x in (-.52, .52) for z in (-.25, .25)]
    obj('Motor', (-.25, y, 0)); lathe([(0, -.26), (.13, -.26), (.17, -.235), (.18, -.2), (.18, -.12), (.165, -.115), (.165, .2), (.18, .205), (.18, .25), (.07, .27), (.03, .28), (.03, .36)], BL, -.25, y, 0, 'x', 20)
    n = 24 if HI else 16
    for i in range(n): a = 2 * math.pi * i / n; box(.31, .024, .007, BL, -.21, y + .172 * math.sin(a), .172 * math.cos(a), .0015, rx(-(a - math.pi / 2)), skip='-x +x -y')
    for x in (-.41, -.09): box(.06, .12, .3, BL, x, .13, 0, .008); bolt(x, .08, .17, '+y'); bolt(x, .08, -.17, '+y')
    box(.15, .09, .13, 'PaintedSteelGrey', -.2, .53, 0, .008)
    obj('PumpHead', (.13, y, 0)); lathe([(.05, -.12), (.16, -.1), (.22, -.06), (.22, .06), (.16, .09), (.09, .095), (.09, .14), (.12, .14), (.12, .17), (0, .17)], ST, .13, y, 0, 'x', 20); bolts_round(.30, y, 0, .1, 6, '+x', .01); bolts_round(.19, y, 0, .2, 10, '+x', .009)
    box(.12, .1, .24, SD, .13, .11, 0, .01); tube([(.13, .45, 0), (.13, 1.125, 0)], .05, ST, 14); flange(.09, .03, ST, .13, .62, 0, s=16)
@asset('name-tag-board', 'NameTagBoard')
def _():
    w, h, r = 2.54, .7, .11; obj('Board'); n = 5 if HI else 3
    loops([(-w / 2, w / 2, -h / 2, h / 2, -.035), (-w / 2, w / 2, -h / 2, h / 2, .0)], '+z', (0, 0, 0), 'BlackPaint', r, n, cap=True); loops([(-w / 2, w / 2, -h / 2, h / 2, .034), (-w / 2, w / 2, -h / 2, h / 2, .035)], '-z', (0, 0, 0), 'BlackPaint', r, n, cap=True)
    obj('Frame', (0, 0, 0), True); ring(-w / 2, w / 2, -h / 2, h / 2, .04, .012, 'TagFrame', '+z', (0, 0, 0), r=r, n=n, b=.003)
    W, H = w - .08, h - .08; obj('LIVE_Text', (0, 0, 0), True); emit([(i * W / 2, j * H / 2, .002) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 0, 1)] * 4, [[0, 1, 2, 3]], 'TagBoard', [(0, 0), (1, 0), (1, 1), (0, 1)])

# ---------- build ----------
def build(name, coll, at=(0, 0, 0)):
    title, ap, f, emp = A[name]; start(title, ap); f(); root, objs, tris = finish(emp, coll, at); root['source'] = name; return root, objs, tris
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; want = [a for a in sys.argv[1:] if a in A] or list(A); rep = {}; x = 0
    for name in want:
        if not HI:
            for o in list(bpy.data.objects): bpy.data.objects.remove(o)
            coll = sc.collection
        else: coll = bpy.data.collections.new(A[name][0]); sc.collection.children.link(coll)
        big = 2.2 if name in ('motor-closeup', 'name-tag-board') else .7; x += big if HI else 0
        root, objs, tris = build(name, coll, (x, 0, 0)); x += big if HI else 0
        bad = sum(1 for o in objs for p in o.data.polygons if p.area < 1e-10); print(name, 'tris', tris, 'objects', len(objs), 'draws', sum(len(o.data.materials) for o in objs), 'zero-area', bad)
        if HI: unwrap(objs)
        else:
            bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, name + '.glb'), export_format='GLB', export_yup=True, export_vertex_color='MATERIAL')
    if HI: sc.unit_settings.system = 'METRIC'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'smallparts-source.blend'), compress=True)
