# Indoor props of the plant. Coordinates: metres, y up, +z = the item's front, origin on the floor in its middle
# (wall things: on the wall's face at floor level; small things: noted in parts.json).
#   python make_props.py          -> one .glb per prop (browser version)
#   python make_props.py --hi     -> plantprops-source.blend (high detail, plain named materials, for Unreal)
#   python make_props.py [--hi] name ...   only those props
from props_kit import *
ONLY = [a for a in sys.argv[1:] if not a.startswith('-')]
n_ = lambda lo, hi: hi if HI else lo

# ---------- fire extinguisher post ----------
def extinguisher_post():
    obj('ExtinguisherPost')
    plate(-.15, .15, -.15, .15, .014, 'BlackPaint', '+y', (0, .002, 0), .004, .02, 3)
    for x in (-.115, .115):
        for z in (-.115, .115): rod(.013, .012, SD, x, .02, z, s=6); rod(.02, .003, SD, x, .0165, z, s=10)
    lathe([(.075, .016), (.075, .024), (.05, .03), (.047, .05), (.045, .05), (.045, 1.94)], 'YellowPaint', 0, 0, 0, s=18)
    lathe([(.052, 1.93), (.052, 1.965), (.042, 1.985), (.02, 1.994), (0, 1.995)], 'BlackPaint', 0, 0, 0, s=16)
    for y in (.3, .42): lathe([(.0455, y), (.0465, y + .002), (.0465, y + .048), (.0455, y + .05)], 'BlackPaint', 0, 0, 0, s=18)
    # wall bracket: a back channel, a hook at the neck, a cradle strap round the bottle
    box(.07, .42, .02, 'BlackPaint', 0, .93, .054, .003); box(.05, .02, .075, 'BlackPaint', 0, 1.115, .09, .003)
    lathe([(.0905, .80), (.0925, .802), (.0925, .828), (.0905, .83)], 'BlackPaint', 0, 0, .15, s=20)
    box(.03, .035, .012, SD, 0, .815, .247, .002)
    for y in (.77, 1.1): bolt(.02, y, .064, '+z', .007, .005); bolt(-.02, y, .064, '+z', .007, .005)
    obj('ExtinguisherSign', (0, 1.72, .05), 'ExtinguisherPost')
    box(.4, .25, .005, 'SignRed', 0, 1.72, .0525, .001)
    ring(-.192, .192, -.117, .117, .005, .001, 'SignWhite', '+z', (0, 1.72, .055), r=.012, n=2, b=.0003)
    text('FIRE\nEXTINGUISHER', .046, (0, 1.737, .055), '+z', 'SignWhite', maxw=.34)
    emit([(-.035, 1.643, .0565), (.035, 1.643, .0565), (0, 1.617, .0565)], [(0, 0, 1)] * 3, [[0, 1, 2]], 'SignWhite')
    for y in (1.66, 1.78): lathe([(.0452, -.008), (.0475, -.008), (.0475, .008), (.0452, .008)], SD, 0, y, 0, s=16)
    obj('FireExtinguisher', (0, .65, .15)); y, z = .65, .15
    R = .085; dome = [(R * math.cos(a), .405 + .06 * math.sin(a)) for a in (math.pi / 2 * i / n_(4, 8) for i in range(1, n_(4, 8)))]
    lathe([(0, .006), (.068, .006), (.068, 0), (.08, 0), (.08, .02), (R, .028), (R, .405)] + dome + [(.024, .468), (.024, .476)], 'ExtinguisherRed', 0, y, z, s=n_(20, 24))
    lathe([(.0855, .13), (.0862, .131), (.0862, .299), (.0855, .30)], 'SignWhite', 0, y, z, s=n_(20, 24))          # the label
    W = lambda a, h, r=.0876: (r * math.sin(a), y + h, z + r * math.cos(a))
    for i, (h0, h1, a0, a1, m) in enumerate(((.262, .29, -.75, .75, 'SignRed'), (.228, .25, -.6, .2, 'InkBlack'), (.205, .215, -.6, .55, 'InkGrey'), (.188, .197, -.6, .5, 'InkGrey'), (.171, .18, -.6, .35, 'InkGrey'), (.143, .158, -.6, -.15, 'SignBlue'))):
        k = 6; vs = [W(a0 + (a1 - a0) * q / k, h) for q in range(k + 1) for h in (h0, h1)]
        emit(vs, [(math.sin(a0 + (a1 - a0) * q / k), 0, math.cos(a0 + (a1 - a0) * q / k)) for q in range(k + 1) for _ in (0, 1)], [[q * 2, q * 2 + 2, q * 2 + 3, q * 2 + 1] for q in range(k)], m)
    lathe([(.028, .474), (.028, .49), (.021, .492), (.021, .53), (.015, .535), (0, .535)], 'Brass', 0, y, z, s=n_(10, 16))   # valve
    lathe([(.0, 0), (.015, 0), (.015, .012), (0, .012)], SD, .0, y + .512, z + .02, 'z', 12); lathe([(.0125, .0122), (0, .0125)], 'SignWhite', 0, y + .512, z + .02, rot=FR, s=12)   # gauge
    rect(-.001, .001, 0, .01, '+z', (.002, y + .512, z + .0335), 'RedHandle')
    bar((-.005, y + .535, z + .012), (.115, y + .545, z + .012), .022, .009, 'BlackPaint', .003, (0, 0, 1))                    # carry handle
    obj('ExtinguisherLever', (-.015, y + .55, z), 'FireExtinguisher'); bar((-.02, y + .553, z + .012), (.12, y + .592, z + .012), .024, .007, 'BlackPaint', .002, (0, 0, 1))
    obj('ExtinguisherPin', (.012, y + .548, z + .02), 'FireExtinguisher'); rod(.0025, .05, ST, .012, y + .549, z + .014, 'z', 6)
    lathe_ring((.012, y + .549, z + .052), .013, .002, ST, 'x')
    obj('ExtinguisherHose', (.02, y + .51, z), 'FireExtinguisher')
    tube([(.02, y + .51, z), (.07, y + .51, z), (.102, y + .44, z), (.108, y + .2, z), (.104, y + .06, z + .01)], .0105, 'BlackRubber', n_(8, 10), .05)
    lathe([(.011, 0), (.013, .0), (.013, .02), (.021, .075), (.019, .075), (.008, .02)], 'BlackPaint', .1045, y + .075, z + .01, s=12, rot=Matrix.Rotation(math.pi, 3, 'X'))
    lathe([(.0905, .345), (.0925, .347), (.0925, .357), (.0905, .359)], 'BlackPaint', 0, y, z, s=n_(20, 24)); box(.02, .016, .03, 'BlackPaint', .096, y + .352, z, .003)
    clipboard((-.052, 1.35, 0))
def lathe_ring(c, R, r, mat, ax):
    """A small ring (torus) round axis ax."""
    m = n_(4, 8); k = n_(12, 24); vs, ns, fs = [], [], []; M = AX[ax]; c = V(c)
    for i in range(k):
        a = 2 * math.pi * i / k
        for j in range(m):
            b = 2 * math.pi * j / m; d = V((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)))
            vs.append(c + M @ (V((R * math.cos(a), 0, R * math.sin(a))) + d * r)); ns.append(M @ d); fs.append([i * m + j, i * m + (j + 1) % m, ((i + 1) % k) * m + (j + 1) % m, ((i + 1) % k) * m + j])
    emit(vs, ns, fs, mat)
def clipboard(at):
    x, y, z = at; obj('InspectionClipboard', (x, y + .15, z)); f = (x - .012, y, z)
    box(.008, .34, .24, 'Hardboard', x - .008, y, z, .0025)
    rect(-.1, .1, -.15, .12, '-x', (x - .0126, y, z), 'Paper')
    p = (x - .0132, y, z)
    text('HOPPER CHECK', .011, (x - .0126, y + .1, z), '-x', 'InkBlack', .0006)
    for i in range(9): v = .08 - .024 * i; rect(-.092, .092, v - .0008, v + .0008, '-x', p, 'InkGrey')
    for u in (-.03, .045): rect(u - .0008, u + .0008, -.14, .085, '-x', p, 'InkGrey')
    q = (x - .0134, y, z)
    for i in range(5):                                 # initials and ticks in blue pen
        v = .068 - .024 * i
        for du, dv, a in ((-.075, 0, .5), (-.062, .002, -.6), (-.05, 0, .4)): line_((q[0], y + v + dv, z + du), .014, a, 'InkBlue')
        line_((q[0], y + v - .003, z + .063), .008, -.8, 'InkBlue'); line_((q[0], y + v, z + .072), .016, .9, 'InkBlue')
    box(.006, .02, .11, ST, x - .015, y + .15, z, .002); tube([(x - .018, y + .157, z - .035), (x - .034, y + .15, z - .03), (x - .034, y + .15, z + .03), (x - .018, y + .157, z + .035)], .003, ST, n_(4, 8), .01)
    tube([(x - .012, y + .163, z), (x - .012, y + .178, z), (x + .004, y + .178, z)], .003, SD, n_(4, 8), .006)
def line_(c, l, a, mat, w=.0014):
    U, W_, D = frame_('-x'); c = V(c); u = U * math.cos(a) + W_ * math.sin(a); v = D.cross(u); quad([c - u * l / 2 - v * w / 2, c + u * l / 2 - v * w / 2, c + u * l / 2 + v * w / 2, c - u * l / 2 + v * w / 2], D, mat)

# ---------- rolling step stand ----------
def step_stand():
    H, X = .95, .33; T = [(.2375, -.327), (.475, -.104), (.7125, .119)]       # tread heights and middles (the game's)
    obj('StepStand')
    for s in (-1, 1):
        x = s * X; a, b = (x, .09, -.466), (x, H - .02, .323)
        rail(a, b)
        box(.04, H - .1, .04, SD, x, (H + .06) / 2 + .01, .5, .005, skip='')           # back leg
        box(.035, .035, 1.03, SD, x, .125, -.03, .005)                                 # bottom rail to the casters
        capsule((x, .14, -.1), (x, .5, .48), .012, SD, 8)                             # brace
        # handrail: up from the first step, along the slope, level round the platform
        tube([(x * 1.02, .12, -.515), (x * 1.02, 1.02, -.52), (x * 1.02, 1.85, .02), (x * 1.02, 1.85, .5), (x * 1.02, H - .1, .5)], .017, ST, n_(8, 12), .13)
        tube([(x * 1.02, .8, -.52), (x * 1.02, 1.42, .06), (x * 1.02, 1.42, .5)], .012, ST, n_(6, 10), .1)
        capsule((x * 1.02, H, .1), (x * 1.02, 1.85, .1), .013, ST, n_(8, 12))
        rod(.02, .05, RUB, x, .035, -.545, s=10); rod(.012, .07, SD, x, .08, -.545, s=8)          # rubber feet under the front: it doesn't roll when you stand on it
        box(.09, .012, .06, SD, x, .1, .5, .002)
    for (y, z), d in zip(T, (.22,) * 3): tread(y, z, d, X)
    tread(H, .32, .42, X, True)
    box(.6, .06, .012, ST, 0, H + .045, .515, .003)                        # kick plate at the back of the platform
    tube([(-X * 1.02, 1.85, .5), (X * 1.02, 1.85, .5)], .017, ST, n_(8, 12)); tube([(-X * 1.02, 1.42, .5), (X * 1.02, 1.42, .5)], .012, ST, n_(6, 10))
    for z, y in ((.5, .3), (-.5, .125)): box(2 * X, .035, .035, SD, 0, y, z, .005)
    for s in (-1, 1): plate(-.05, .05, -.03, .03, .004, 'SafetyYellow', '+x' if s > 0 else '-x', (s * (X + .021), .55, .5), .001) if HI else None
    for s, n in ((-1, 'Left'), (1, 'Right')): obj('StepStandCaster_' + n, (s * X, .05, .5), 'StepStand'); caster(s * X, .5, .045, .035, .1)
def rail(a, b):
    """The sloped channel the treads are bolted to."""
    a, b = V(a), V(b); L_ = (b - a).length; R = Matrix.Rotation(math.atan2(b.z - a.z, b.y - a.y), 3, 'X'); c = (a + b) / 2
    box(.03, L_, .09, SD, *c, .005, R)
def tread(y, z, d, X, top=False):
    w = 2 * X - .035; m = 'SafetyYellow' if top else SD
    box(w, .028, d, m, 0, y - .014, z, .005)
    box(w, .03, .03, 'SafetyYellow' if not top else 'BlackPaint', 0, y - .012, z - d / 2 + .012, .006)       # nosing
    nx, nz = (13, 7) if top else (13, 3)                                                 # raised grip pattern
    for i in range(nx):
        for j in range(nz):
            px, pz = -w / 2 + w * (i + .5) / nx, z - d / 2 + .045 + (d - .07) * (j + .5) / nz
            if HI: box(.032, .003, .008, m, px, y + .0015, pz, .001, Matrix.Rotation(.7 if (i + j) % 2 else -.7, 3, 'Y'), '-y')
            elif (i + j) % 2 and not top or top and (i + j) % 2: rect(-.016, .016, -.005, .005, '+y', (px, y + .001, pz), 'BlackRubber')
    for s in (-1, 1):
        for q in (-.025, .025): bolt(s * (X + .017), y - .014, z + q, '+x' if s > 0 else '-x', .009, .006)

# ---------- manual hand pallet jack ----------
def hand_jack():
    R = 'JackRed'
    obj('HandJack_Forks', (0, .025, 0))                # lifts .12 m on the pump
    for s in (-1, 1):
        x = s * .27; w, y1 = .08, .085
        # fork: a pressed channel with a tapered tip
        P = [(-.44, y1), (.68, y1), (.725, y1 - .02), (.725, y1 - .038), (.68, .034), (-.44, .034)]
        for q in (-1, 1): emit([(x + q * w, y, z) for z, y in P], [(q, 0, 0)] * 6, [list(range(6))], R)
        for (za, ya), (zb, yb) in zip(P, P[1:] + P[:1]):
            if ya == yb == .034: continue
            emit([(x - w, ya, za), (x + w, ya, za), (x + w, yb, zb), (x - w, yb, zb)], [(0, zb - za, -(yb - ya))] * 4, [[0, 1, 2, 3]], R)
        emit([(x - w, .036, -.44), (x + w, .036, -.44), (x + w, .036, .68), (x - w, .036, .68)], [(0, -1, 0)] * 4, [[0, 1, 2, 3]], 'BlackPaint')
        for z in (.52, ): box(.09, .002, .16, 'BlackPaint', x, y1 + .0005, z, 0, skip='-y')     # the roller's slot
        bar((x, .1, -.44), (x * .62, .30, -.475), .13, .03, R, .006, (0, 0, 1))        # gusset up to the frame
    box(.7, .14, .05, R, 0, .115, -.455, .012); box(.42, .2, .04, R, 0, .27, -.465, .012); box(.5, .03, .05, R, 0, .375, -.465, .008)
    box(.2, .06, .002, 'SignWhite', 0, .28, -.444, 0); text('2500 KG', .026, (0, .28, -.443), '+z', 'InkBlack', maxw=.16)
    for s, n in ((-1, 'Left'), (1, 'Right')):          # tandem load rollers in the fork tips
        x = s * .27; obj('HandJack_LoadRoller_' + n, (x, .035, .52))
        rod(.035, .085, 'SafetyYellow', x, .035, .565, 'x', 14, b=.005); rod(.035, .085, 'SafetyYellow', x, .035, .475, 'x', 14, b=.005)
        for q in (-.05, .05): box(.008, .03, .13, SD, x + q, .04, .52, .002)
        for z in (.475, .565): rod(.008, .115, SD, x, .035, z, 'x', 8)
    obj('HandJack_PumpHead', (0, .08, -.57))           # steers: turns about the upright through the pump
    rod(.028, .3, ST, 0, .29, -.57, s=14); lathe([(.05, .15), (.055, .16), (.055, .30), (.045, .31), (.045, .36), (.03, .365), (.03, .4), (0, .4)], R, 0, 0, -.57, s=16)
    lathe([(.0, .14), (.075, .14), (.075, .155), (.055, .16)], SD, 0, 0, -.57, s=16)
    box(.05, .08, .09, R, 0, .22, -.63, .01); lathe([(0, 0), (.016, 0), (.016, .07), (.02, .07), (.02, .085), (0, .085)], ST, .045, .2, -.645, s=10); box(.07, .045, .05, R, .03, .2, -.635, .01)
    for s in (-1, 1):
        rod(.08, .05, RUB, s * .08, .08, -.57, 'x', n_(16, 24), b=.008); rod(.045, .054, SD, s * .08, .08, -.57, 'x', 12, b=.003); rod(.018, .06, 'BlackPaint', s * .08, .08, -.57, 'x', 8)
    rod(.012, .2, SD, 0, .08, -.57, 'x', 8); box(.05, .07, .06, SD, 0, .115, -.57, .008)
    for s in (-1, 1): box(.014, .12, .06, R, s * .058, .42, -.585, .005)
    obj('HandJack_Handle', (0, .46, -.59)); XF[0] = Matrix.Translation((0, .46, -.59)) @ Matrix.Rotation(-.12, 4, 'X')   # swings back to pull, pumps to lift
    rod(.012, .15, SD, 0, 0, 0, 'x', 10); lathe([(.024, 0), (.024, .09), (.019, .1), (.019, .7)], R, 0, 0, 0, s=n_(12, 16)); box(.06, .06, .05, R, 0, .01, 0, .01)
    # loop grip at the top
    tube([(0, .66, 0), (0, .72, 0), (-.115, .78, 0), (-.115, .985, 0), (.115, .985, 0), (.115, .78, 0), (0, .72, 0)], .0145, R, n_(8, 12), .055)
    tube([(-.085, .985, 0), (.085, .985, 0)], .0185, 'BlackRubber', n_(10, 14)); box(.1, .045, .035, R, 0, .715, 0, .01)
    obj('HandJack_ReleaseLever', (0, 1.22, -.68), 'HandJack_Handle'); tube([(-.0, .75, .004), (0, .80, .008), (-.05, .86, .012), (.05, .86, .012), (0, .80, .008)], .006, 'BlackPaint', n_(6, 8), .02)
    capsule((0, .72, .02), (0, .78, .004), .005, SD, 6); XF[0] = None

# ---------- broom and dustpan (each its own object, standing upright at the origin) ----------
def broom():
    obj('Broom'); import random; r = random.Random(5)
    box(.42, .045, .062, 'BroomWood', 0, .118, 0, .012)
    n, m = n_(26, 46), n_(3, 5)                        # bristle tufts, splayed and worn uneven
    for i in range(n):
        for j in range(m):
            x, z = -.2 + .4 * (i + .5) / n, -.024 + .048 * (j + .5) / m; q = .4 / n * .62; y0 = r.random() * .008
            dx, dz = x * .1 + r.uniform(-.004, .004), z * .45 + r.uniform(-.004, .004); A = [(x - q, .1, z - .007), (x + q, .1, z - .007), (x + q, .1, z + .007), (x - q, .1, z + .007)]
            C = [(a[0] + dx, y0, a[2] * 1.0 + dz) for a in A]
            for k in range(4): e = (k + 1) % 4; emit([A[k], A[e], C[e], C[k]], [((0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0))[k]] * 4, [[0, 1, 2, 3]], 'Bristle')
            if j in (0, m - 1) or HI: emit(C, [(0, -1, 0)] * 4, [[0, 1, 2, 3]], 'Bristle')
    lathe([(.024, .138), (.024, .175), (.018, .19), (.016, .19)], SD, 0, 0, 0, s=12)     # ferrule
    lathe([(.0135, .18), (.0135, 1.40), (.0155, 1.40), (.0155, 1.48), (.012, 1.49), (0, 1.492)], 'BlueHandle', 0, 0, 0, s=n_(10, 14))
    rod(.0045, .036, SD, 0, .165, 0, 'x', 6); lathe_ring((0, 1.503, 0), .012, .0022, SD, 'x')
def dustpan():
    obj('Dustpan'); M = 'DarkPlastic'; w0, w1, D_, h, t = .13, .15, .27, .07, .004       # lies on the floor, lip toward +z
    P = lambda s, z, y: (s * (w0 + (w1 - w0) * z / D_), y, z - D_ / 2)
    fl = lambda z: .003 + .012 * (1 - z / D_)
    wl = lambda z: fl(z) + h * (1 - z / D_) ** .7 + .004 if z < D_ else fl(z) + .004
    Z = [D_ * i / 6 for i in range(7)]
    for a, b in zip(Z, Z[1:]):
        quad([P(-1, a, fl(a)), P(1, a, fl(a)), P(1, b, fl(b)), P(-1, b, fl(b))], (0, 1, .05), M); quad([P(-1, a, fl(a) - .003), P(1, a, fl(a) - .003), P(1, b, fl(b) - .003), P(-1, b, fl(b) - .003)], (0, -1, 0), M)
        for s in (-1, 1):
            quad([P(s, a, fl(a) - .003), P(s, b, fl(b) - .003), P(s, b, wl(b)), P(s, a, wl(a))], (s, 0, 0), M)
            i = lambda p: (p[0] - s * t, p[1], p[2])
            quad([i(P(s, a, fl(a))), i(P(s, b, fl(b))), i(P(s, b, wl(b))), i(P(s, a, wl(a)))], (-s, 0, 0), M); quad([P(s, a, wl(a)), P(s, b, wl(b)), i(P(s, b, wl(b))), i(P(s, a, wl(a)))], (0, 1, .4), M)
    box(2 * w0, h + .008, t, M, 0, fl(0) + h / 2 + .001, -D_ / 2 + t / 2 - .001, .001)
    quad([P(-1, D_, 0), P(1, D_, 0), P(1, D_, .0035), P(-1, D_, .0035)], (0, 0, 1), RUB); rect(-w1, w1, -.018, 0, '+y', (0, .0068, D_ / 2 - .02), RUB)
    for x in [-.09 + .036 * i for i in range(6)]: box(.004, .003, .17, M, x, .0125, -.03, .001, Matrix.Rotation(.05, 3, 'X'))
    tube([(0, h * .8, -D_ / 2 + .02), (0, h + .008, -D_ / 2 - .04), (0, h + .022, -D_ / 2 - .16)], .013, M, n_(8, 12), .03); lathe_ring((0, h + .024, -D_ / 2 - .172), .012, .004, M, 'y')

# ---------- stretch wrap round a pallet of 8 cap boxes ----------
def stretch_wrap():
    import random; r = random.Random(3); X, Z, y0, y1 = .632, .528, .12, 1.152
    def skin(name, ya, yb, off, rows, mat, amp):
        obj(name, (0, 0, 0)); ry = [ya + (yb - ya) * i / rows for i in range(rows + 1)]; R = []
        for y in ry:
            pts = rrect(-X - off, X + off, -Z - off, Z + off, .035, 2 if not HI else 4); loop = []
            for k in range(len(pts)):                  # walls between the corners get in-between points so they can ripple
                p, q = pts[k], pts[(k + 1) % len(pts)]; m = n_(5, 12) if math.dist(p[0], q[0]) > .2 else 1
                loop += [((p[0][0] * (1 - t) + q[0][0] * t, p[0][1] * (1 - t) + q[0][1] * t), p[1]) for t in (i / m for i in range(m))]
            R.append(loop)
        off_ = [[(r.uniform(-1, 1) * amp, r.uniform(-1, 1) * .012) for _ in R[0]] for _ in ry]; vs, ns, fs = [], [], []; n = len(R[0])
        for i, y in enumerate(ry):
            for k, ((x, z), d) in enumerate(R[i]):
                a, b = off_[i][k]; b = b if 0 < i < rows else 0; vs.append((x + d[0] * a, y + b, z + d[1] * a)); ns.append(V((d[0], r.uniform(-.5, .5), d[1])) + V((d[1], 0, -d[0])) * r.uniform(-.4, .4))
        for i in range(rows):
            for k in range(n): fs.append([i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k])
        emit(vs, ns, fs, mat)
        return R
    skin('StretchWrap', y0, y1, .004, n_(9, 16), 'StretchWrap', .005)
    # the film folded over the top edge
    obj('StretchWrap'); a, b = [], []
    for (p, d) in rrect(-X - .004, X + .004, -Z - .004, Z + .004, .035, n_(2, 4)): a.append((p[0], y1, p[1])); w = .09 + r.uniform(-.03, .04); b.append((max(-X + w, min(X - w, p[0])), y1 + .0055, max(-Z + w, min(Z - w, p[1]))))
    n = len(a); emit(a + b, [(0, 1, 0)] * 2 * n, [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)], 'StretchWrap')
    for i, y in enumerate((.22, .62, 1.02)): skin(f'StretchWrapBand_{i + 1}', y - .07, y + .07, .011, 2, 'StretchWrapBand', .001)
    obj('PackingSlip', (.3, .82, Z + .001)); z = Z + .0015
    rect(-.105, .105, -.14, .14, '+z', (.3, .82, z), 'Paper'); text('PACKING LIST', .013, (.3, .935, z), '+z', 'InkBlack', .0006)
    for i in range(9): rect(-.09, .09 - (i * 7 % 5) * .012, -.001, .001, '+z', (.3, .905 - i * .022, z + .0006), 'InkGrey')
    rect(-.09, .09, -.012, .012, '+z', (.3, .70, z + .0005), 'InkBlack')
    for i in range(14): rect(-.085 + i * .0125, -.085 + i * .0125 + .003 + (i * 5 % 3) * .002, -.011, .011, '+z', (.3, .70, z + .0008), 'Paper')
    EMPTY['PUT_Pallet'] = (0, 0, 0)
    for L_ in range(2):
        for k in range(4): EMPTY[f'PUT_CapBox_{L_ * 4 + k + 1}'] = ((k % 2) * .62 - .31, .145 + .25 + L_ * .5, (k // 2) * .52 - .26)

# ---------- hanging direction sign ----------
def hanging_sign():
    W_, H_ = 2.6, (128 * 4 + 48) / 1024 * 2.6; y0 = 3.2; yc = y0 + H_ / 2; X, Y = W_ / 2 + .04, H_ / 2 + .04
    obj('HangingSign', (0, y0, 0))
    for s in (-1, 1): box(.045, 2 * Y, .056, 'DarkSteel', s * (X - .0225), yc, 0, .007); box(2 * X - .09, .045, .056, 'DarkSteel', 0, yc + s * (Y - .0225), 0, .007, skip='-x +x')
    box(2 * X - .08, 2 * Y - .08, .03, 'SignGreen', 0, yc, 0, .002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z, d in ((.028, '+z'), (-.028, '-z')): bolt(sx * (X - .0225), yc + sy * (Y - .0225), z, d, .008, .005)
    x = W_ / 2 - .15
    for s in (-1, 1):
        box(.07, .05, .075, 'DarkSteel', s * x, yc + Y + .02, 0, .006); rod(.007, .09, 'DarkSteel', s * x, yc + Y + .025, 0, 'z', 6)
        lathe([(.02, 0), (.02, .02), (.013, .02), (.013, .06)], 'DarkSteel', s * x, yc + Y + .045, 0, s=6 if not HI else 12)
        EMPTY['PUT_HangRod_' + ('L' if s < 0 else 'R')] = (s * x, yc + Y + .06, 0)
    for n, z, d in (('In', .0165, '+z'), ('Out', -.0165, '-z')): obj('SignFace_' + n, (0, yc, z)); rect(-W_ / 2, W_ / 2, -H_ / 2, H_ / 2, d, (0, yc, z), 'FaceSign', True); EMPTY['LIVE_SignText_' + n] = (0, yc, z)
def hang_rod():
    obj('HangRod_1m'); rod(.012, 1, 'DarkSteel', 0, .5, 0, s=n_(8, 12), cap=False)
    obj('RoofClamp', (0, 0, 0)); box(.09, .012, .09, 'DarkSteel', 0, .15, 0, .002); box(.012, .05, .05, 'DarkSteel', 0, .125, 0, .002); lathe([(.018, .06), (.018, .1), (.012, .1)], 'DarkSteel', 0, 0, 0, s=6 if not HI else 12); rod(.006, .05, 'DarkSteel', 0, .125, 0, 'x', 6)

# ---------- the Forklift Driver role's hanging sign over the rack outfeed (origin: the board's middle; its face looks toward -z) ----------
def outfeed_sign():
    obj('OutfeedSign'); X, Y = .98, .33
    box(1.9, .6, .036, 'SignBlue', 0, 0, 0, .002)
    for s in (-1, 1): box(.04, 2 * Y, .05, 'DarkSteel', s * (X - .02), 0, 0, .006); box(2 * X - .08, .04, .05, 'DarkSteel', 0, s * (Y - .02), 0, .006, skip='-x +x')
    for d, z in (('-z', -.018),):
        ring(-.925, .925, -.275, .275, .013, .0012, 'SignWhite', d, (0, 0, z), r=.02, n=2, b=.0003)
        text('OUTFEED \u00b7 FULL RACKS', .118, (0, .092, z), d, 'SignWhite', maxw=1.6); text('FORKS IN \u00b7 LIFT \u00b7 BACK OUT', .09, (0, -.108, z), d, 'SignWhite', maxw=1.72)
    for s in (-1, 1):
        lathe([(.02, 0), (.02, .008), (.007, .01), (.007, .03)], SD, s * .8, Y, 0, s=10); n = 30; p = 1.57 / n
        for i in range(n): link(s * .8, Y + .03 + p * (i + .5), p, i % 2)
def link(x, y, p, turn):
    m, k = n_(3, 6), n_(3, 6); r = .0035; h = p / 2 + r * .6 - .004; w = .0085; vs, ns, fs = [], [], []; M = Matrix.Rotation(math.pi / 2 * turn, 3, 'Y'); c = V((x, y, 0))
    P = [(w * math.cos(a), (h - w) * (1 if q == 0 else -1) + w * math.sin(a), a) for q in (0, 1) for a in (math.pi * q + math.pi * i / (k - 1) for i in range(k))]; n = len(P)
    for px, py, a in P:
        for j in range(m): b = 2 * math.pi * j / m; d = V((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))); vs.append(c + M @ (V((px, py, 0)) + d * r)); ns.append(M @ d)
    for i in range(n):
        for j in range(m): fs.append([i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j])
    emit(vs, ns, fs, SD)

# ---------- poster boards ----------
def poster_boards():
    for n, w, h, x in (('Tall', 2.2, 2.9, 0), ('Wide', 3.2, 2.2, 3.2)):
        obj('PosterBoard_' + n, (x, 0, 0)); t = .032
        box(w - .01, h - .01, .014, 'PaintedSteelGrey', x, 0, .007, .002)
        for s in (-1, 1):                              # snap-frame edges: a rounded aluminium lip over the poster
            for u, v, ll, d in ((x + s * (w / 2 - .02), 0, h, 'y'), (x, s * (h / 2 - .02), w - .08, 'x')):
                box(.04 if d == 'y' else ll, ll if d == 'y' else .04, t, 'Aluminium', u, v, t / 2, .009, skip='-z' if d == 'y' else '-z -x +x')
        for sx in (-1, 1):
            for sy in ((-1, 0, 1) if n == 'Tall' else (-1, 1)): lathe([(.014, 0), (.012, .004), (0, .005)], SD, x + sx * (w / 2 - .02), sy * (h / 2 - .1), t, rot=FR, s=8)
        obj('PosterFace_' + n, (x, 0, .0155)); rect(-w / 2 + .03, w / 2 - .03, -h / 2 + .03, h / 2 - .03, '+z', (x, 0, .0155), 'FacePoster', True); EMPTY['LIVE_Poster_' + n] = (x, 0, .0155)

# ---------- time clock and card rack (on the wall: z = 0 is the wall's face) ----------
def time_clock():
    y = 1.45; C = 'ClockCream'; obj('TimeClock', (0, y, 0))
    box(.30, .40, .01, 'BlackPaint', 0, y, .005, .002, skip='-z')
    loops([(-.17, .17, y - .22, y + .22, .01), (-.17, .17, y - .22, y + .22, .15), (-.158, .158, y - .208, y + .208, .172, .028), (-.15, .15, y - .2, y + .2, .176, .02)], '+z', (0, 0, 0), C, .04, n_(4, 8), cap=True)
    obj('TimeClockFace', (0, 1.5, .18), 'TimeClock'); f = 1.5
    lathe([(.137, -.004), (.137, .006), (.131, .012), (.125, .012), (.122, .004)], ST, 0, f, .176, rot=FR, s=n_(28, 48)); lathe([(.125, .0035), (0, .0035)], 'ClockFace', 0, f, .176, rot=FR, s=n_(28, 48))
    for k in range(60):
        if not HI and k % 5: continue
        a = k / 60 * 2 * math.pi; big = k % 5 == 0; r0, r1, w = (.1, .115, .0022) if big else (.107, .115, .0009); u, v = V((math.sin(a), math.cos(a), 0)), V((math.cos(a), -math.sin(a), 0)); c = V((0, f, .1802))
        quad([c + u * r0 - v * w, c + u * r0 + v * w, c + u * r1 + v * w, c + u * r1 - v * w], (0, 0, 1), 'InkBlack')
    for k, s in enumerate(('12', '3', '6', '9')): a = k * math.pi / 2; text(s, .018, (math.sin(a) * .082, f + math.cos(a) * .082, .1797), '+z', 'InkBlack', .0006)
    text('TIME RECORDER', .008, (0, f - .045, .1797), '+z', 'InkBlack', .0006, maxw=.095)
    for nm, l, w, a, z in (('HourHand', .062, .004, (5 + 58 / 60) / 12, .183), ('MinuteHand', .09, .0028, 58 / 60, .1855)):    # set to 5:58 like the game's face
        obj('TimeClock_' + nm, (0, f, z)); a *= 2 * math.pi; box(w * 2, l + .015, .0014, 'BlackPaint', math.sin(a) * (l - .015) / 2, f + math.cos(a) * (l - .015) / 2, z, .0004, Matrix.Rotation(-a, 3, 'Z'))
    obj('TimeClock_CentreCap', (0, f, .1865), 'TimeClock'); lathe([(.0075, 0), (.006, .003), (0, .004)], 'RedHandle', 0, f, .186, rot=FR, s=12)
    obj('TimeClock')                                    # below the dial: name strip, punch window, key lock; on top: the card slot
    plate(-.075, .075, -.013, .013, .003, 'SignBlue', '+z', (-.03, 1.325, .176), .001); text('PUNCH IN / OUT', .0085, (-.03, 1.325, .179), '+z', 'SignWhite', .0006)
    box(.08, .022, .006, 'BlackPaint', -.03, 1.29, .177, .002)
    lathe([(.009, 0), (.009, .004), (0, .004)], ST, .1, 1.262, .176, rot=FR, s=10); rect(-.001, .001, -.005, .005, '+z', (.1, 1.262, .1806), 'BlackPaint')
    ring(-.11, .11, -.032, .032, .014, .02, 'BlackPaint', '+y', (0, 1.67, .11), r=.018, n=3, b=.004); rect(-.095, .095, -.01, .01, '+y', (0, 1.6715, .11), 'InkBlack')
    for s in (-1, 1): box(.02, .012, .006, C, s * .06, 1.225, .1, .001)
    tube([(.12, 1.65, .05), (.12, 1.95, .02), (.12, 2.3, .02)], .009, SD, n_(6, 10), .05); lathe([(.014, 0), (.014, .02), (.009, .022)], SD, .12, 1.668, .046, s=8)
    obj('TimeClock_Lamp', (.11, 1.30, .18)); lathe([(.0125, 0), (.0125, .006), (.009, .011), (0, .012)], 'LampRed', .11, 1.30, .178, rot=FR, s=12); obj('TimeClock'); lathe([(.017, 0), (.017, .004), (.0125, .005)], 'BlackPaint', .11, 1.30, .176, rot=FR, s=12)
    EMPTY['PUT_CardSlot'] = (0, 1.69, .11)
def card(x, y, mine=False):
    """A time card, .085 x .16, standing in its pocket."""
    M = 'TimeCard'; box(.085, .16, .0016, M, x, y, .035, 0); z = .0359
    rect(-.0385, .0385, .058, .072, '+z', (x, y, z), 'SignRed' if mine else 'SignBlue')
    for i in range(3): rect(-.036, .036 - .012 * (i % 2), .048 - i * .008, .049 - i * .008, '+z', (x, y, z), 'InkGrey')
    if mine: 
        for i in range(3): rect(-.03 + i * .02, -.018 + i * .02, .0325, .0355, '+z', (x, y, z + .0002), 'InkBlue')
def card_rack():
    obj('CardRack', (0, 1.38, 0)); y0, y1 = .98, 1.78; G = 'RackGrey'
    box(.44, .8, .006, G, 0, 1.38, .003, .001, skip='-z')
    for s in (-1, 1): box(.012, .8, .062, G, s * .214, 1.38, .031, .003, skip='-z')
    for y in (y0 + .006, y1 - .006): box(.416, .012, .062, G, 0, y, .031, .003, skip='-z')
    for r in range(6):
        y = 1.08 + r * .12
        box(.415, .012, .05, G, 0, y - .012, .031, .002, skip='-x +x'); XF[0] = Matrix.Translation((0, y - .01, .054)) @ Matrix.Rotation(.12, 4, 'X')
        box(.415, .05, .003, G, 0, .025, 0, .001, skip='-x +x'); XF[0] = None                # sloping pocket front
        box(.004, .05, .046, G, 0, y + .012, .031, .001)
        for s in (-1, 1): rect(-.022, .022, -.0075, .0075, '+z', (s * .1, y + .014, .0585), 'SignWhite'); 
        for s in (-1, 1): rect(-.014, .010, -.0015, .0015, '+z', (s * .1, y + .014, .0592), 'InkGrey')
    for sx in (-1, 1):
        for y in (1.01, 1.75): lathe([(.007, 0), (.006, .003), (0, .004)], SD, sx * .19, y, .006, rot=FR, s=8)
    obj('TimeCards')
    for r in range(6):
        for c in (-1, 1):
            if not (r == 3 and c > 0): card(c * .1, 1.08 + r * .12 + .06)
    obj('TimeCard_Mine', (.1, 1.50, .035)); card(.1, 1.50, True)

# ---------- hard hat (origin: middle of the shell's bottom edge) ----------
def hard_hat():
    M = 'HardHatYellow'; obj('HardHat'); k, m = n_(8, 14), n_(24, 40); rx, ry, rz = .128, .1126, .1408; vs, ns, fs = [], [], []
    for inn in (0, 1):
        o = len(vs); g = .003 if inn else 0
        for i in range(k + 1):
            t = math.pi / 2 * i / k
            for j in range(m):
                a = 2 * math.pi * j / m; e = V((math.cos(t) * math.cos(a), math.sin(t), math.cos(t) * math.sin(a))); vs.append((e.x * (rx - g), e.y * (ry - g), e.z * (rz - g)))
                q = V((e.x / rx, e.y / ry, e.z / rz)).normalized(); ns.append(-q if inn else q)
        for i in range(k):
            for j in range(m):
                f = [o + i * m + j, o + i * m + (j + 1) % m, o + (i + 1) * m + (j + 1) % m, o + (i + 1) * m + j]; fs.append(f if i < k - 1 else f[:3])
    emit(vs, ns, fs, M)
    # brim: short round the sides and back, a peak in front, edge turned down
    pr = lambda a, u: (.012 + .030 * max(0, math.sin(a)) ** 1.5) * u; R = [];
    for u, y in ((0, .004), (.85, -.004), (1, -.010), (1, -.014), (.85, -.0085), (0, 0)):
        R.append([((rx + pr(a, u)) * math.cos(a), y - (.006 * max(0, math.sin(a)) * u), (rz + pr(a, u) * 1.15) * math.sin(a)) for a in (2 * math.pi * j / m for j in range(m))])
    for i, (p, q) in enumerate(zip(R, R[1:])):
        up = (0, 1, 0) if i < 2 else (0, -1, 0)
        n = [(math.cos(2 * math.pi * j / m), 0, math.sin(2 * math.pi * j / m)) for j in range(m)] if i in (1, 2) else [up] * m
        n = [V(a) + V((0, .8 if i == 1 else 0, 0)) for a in n]
        emit(p + q, n + n, [[j, (j + 1) % m, m + (j + 1) % m, m + j] for j in range(m)], M)
    for s in (-1, 1): box(.006, .02, .03, M, s * .131, .012, 0, .002)                      # accessory slots
    obj('HardHat_Suspension', (0, 0, 0), 'HardHat')  # headband and web straps inside
    lathe([(.1, -.018), (.1, .012), (.097, .012), (.097, -.018), (.1, -.018)], 'DarkPlastic', 0, 0, 0, s=n_(20, 32), rot=Matrix.Diagonal((1, 1, 1.12)))
    for a in (.785, 2.356):
        P = [V((math.cos(a) * .1 * math.cos(t), .085 * math.sin(t), math.sin(a) * .112 * math.cos(t))) for t in (math.pi * i / 10 for i in range(11))]
        w = V((-math.sin(a), 0, math.cos(a))) * .009
        for p, q in zip(P, P[1:]): 
            for d in (1, -1): quad([p - w, p + w, q + w, q - w], (p + q) * d, 'StrapWeb')

# ---------- the odd bits found inside returned bottles (real sizes; the close-up shows them 1.8 times bigger) ----------
def bottle_trash():
    import random; r = random.Random(9); X = [i * .16 for i in range(7)]
    x = X[0]; obj('Trash_CandyWrapper', (x, 0, 0)); nu, nv = n_(14, 28), n_(6, 10); g = {}
    for i in range(nu + 1):
        for j in range(nv + 1):
            u, v = i / nu * 2 - 1, j / nv * 2 - 1; e = max(0, abs(u) - .55) / .45
            w = .03 * (1 - .75 * math.exp(-((abs(u) - .58) / .09) ** 2)) * (1 + .25 * e)
            g[i, j] = V((x + u * .068, .014 + .010 * math.sin(v * 9 + u * 4) * (e > 0) + .012 * (1 - v * v) * (e == 0) + r.uniform(-.003, .003), v * w))
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]; n = (b - a).cross(d - a); n = n if n.y > 0 else -n; m = 'WrapperStripe' if abs(i / nu * 2 - 1) < .5 and j in (1, nv - 2) else 'WrapperFoil'
            for s, o in ((1, 0), (-1, .0004)): [emit([p - V((0, o, 0)) for p in t], [n * s] * 3, [[0, 1, 2]], m) for t in ((a, b, c), (a, c, d))]
    x = X[1]; obj('Trash_CigaretteButt', (x, 0, 0)); lathe([(0, -.03), (.0095, -.028), (.0108, -.02), (.011, .012)], 'CigPaper', x, .011, 0, 'x', 10); lathe([(.0113, .012), (.0113, .036), (.0095, .038), (0, .037)], 'CigFilter', x, .011, 0, 'x', 10); lathe([(0, -.034), (.007, -.0325), (.0097, -.0275)], 'InkBlack', x, .011, 0, 'x', 10)
    x = X[2]; obj('Trash_Leaf', (x, 0, 0)); n = n_(10, 20); L = lambda t: .026 * math.sin(math.pi * t ** .8) * (1 - .25 * t); yy = lambda t, s: .006 + .010 * t * t + abs(s) * .008
    for i in range(n):
        for s in (-1, 1):
            t0, t1 = i / n, (i + 1) / n; q = [V((x - .05 + .1 * t, yy(t, k), s * k * L(t))) for t, k in ((t0, 0), (t1, 0), (t1, 1), (t0, 1))]
            for d in (1, -1): f = [p for k, p in enumerate(q) if not (k == 3 and i == 0) and not (k == 2 and i == n - 1)]; emit([p - V((0, 0 if d > 0 else .0005, 0)) for p in f], [(0, d, -s * .3 * d)] * len(f), [list(range(len(f)))], 'Leaf')
    tube([(x - .075, .004, .002), (x - .045, .0075, 0), (x + .046, .0165, 0)], .0011, 'LeafRib', n_(4, 6), .01)
    for i in range(1, 5):
        for s in (-1, 1): t = i / 6 + .05; capsule((x - .05 + .1 * t, yy(t, 0) + .0005, 0), (x - .05 + .1 * (t + .13), yy(t + .13, .7) + .0008, s * L(t + .13) * .75), .0005, 'LeafRib', 4)
    x = X[3]; obj('Trash_DeadBug', (x, 0, 0)); el = lambda c, a, b, d, s=10: lathe([(math.sin(math.pi * i / 6), -math.cos(math.pi * i / 6)) for i in range(7)], 'BugBlack', *c, s=s, rot=Matrix((((0, a, 0)), ((b, 0, 0)), ((0, 0, -d)))), crease=.3)
    el((x - .008, .012, 0), .018, .0105, .0135); el((x + .013, .012, 0), .008, .008, .0105); el((x + .0225, .0115, 0), .0055, .006, .0065, 8)
    for i in range(3):
        for s in (-1, 1): bx = x + .012 - i * .012; tube([(bx, .012, s * .009), (bx + (.4 - i * .4) * .018, .019, s * .02), (bx + (1 - i) * .013, .0008, s * .033)], .0009, 'BugBlack', 4, .003)
    for s in (-1, 1): tube([(x + .026, .013, s * .002), (x + .034, .018, s * .006), (x + .041, .015, s * .012)], .0005, 'BugBlack', 4, .003)
    if HI: line2((x - .025, .0226, 0), (x + .006, .0226, 0), .0004)
    x = X[4]; obj('Trash_Straw', (x, 0, 0)); 
    for i in range(11): z0 = -.11 + .02 * i; lathe([(.006, 0), (.006, .02)], 'StrawRed' if i % 2 else 'StrawWhite', x, .006, z0, rot=FR, s=8)
    lathe([(.0052, .22), (.0052, 0)], 'StrawWhite', x, .006, -.11, rot=FR, s=8); lathe([(.0052, .22), (.006, .22)], 'StrawWhite', x, .006, -.11, rot=FR, s=8); lathe([(.006, 0), (.0052, 0)], 'StrawWhite', x, .006, -.11, rot=FR, s=8)
    x = X[5]; obj('Trash_Coin', (x, 0, 0)); lathe([(0, .0005), (.0185, .0005), (.0195, 0), (.0215, 0), (.022, .0005), (.022, .0035), (.0215, .004), (.0195, .004), (.0185, .0032), (0, .0032)], 'Brass', x, 0, 0, s=n_(20, 40)); text('5', .015, (x, .0032, 0), '+y', 'Brass', .0006)
    x = X[6]; obj('Trash_TapePiece', (x, 0, 0)); n = 8; P = [V((x - .035 + .07 * i / n, .001 + .016 * max(0, i / n - .55) ** 1.5 * 4 + .002 * math.sin(i), 0)) for i in range(n + 1)]
    for p, q in zip(P, P[1:]):
        d = q - p; m = V((-d.y, d.x, 0))
        for s in (1, -1): quad([p + V((0, .0004 * (s > 0), -.015)), q + V((0, .0004 * (s > 0), -.015)), q + V((0, .0004 * (s > 0), .015)), p + V((0, .0004 * (s > 0), .015))], m * s, 'MaskingTape')
def line2(a, b, r): capsule(a, b, r, 'InkGrey', 4)

ALL = {'extinguisher-post': extinguisher_post, 'step-stand': step_stand, 'hand-pallet-jack': hand_jack, 'broom': broom, 'dustpan': dustpan, 'stretch-wrap': stretch_wrap, 'hanging-sign': hanging_sign,
       'hang-rod': hang_rod, 'outfeed-sign': outfeed_sign, 'poster-boards': poster_boards, 'time-clock': time_clock, 'card-rack': card_rack, 'hard-hat': hard_hat, 'bottle-trash': bottle_trash}
for name, f in ALL.items():
    if ONLY and name not in ONLY: continue
    f(); [OBJ.pop(k) for k in [k for k, b in OBJ.items() if not b.f]]; finish(name, .5)
if HI:
    sc.unit_settings.system = 'METRIC'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'plantprops-source.blend'), compress=True)
json.dump(ASSETS, open(os.path.join(HERE, 'built' + ('-hi' if HI else '') + '.json'), 'w'), indent=1)
