# The teal vertical baler with its loose parts, bales and the wheeled / reject bins.
#   python make_baler.py        -> *.glb (browser)       python make_baler.py --hi  -> baler-source.blend (Unreal)
# Game coordinates: metres, x across the front, y up, z out of the front; origin = floor, middle of the thing.
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import *
T, TD, IN, GR = 'PaintedSteelTeal', 'PaintedSteelTealDark', 'ChamberSteelDark', 'PaintedSteelGrey'
FL = .92                                               # chamber floor height (the close-up's y 0)
FZ = rx(math.pi / 2)                                   # lathe turned to stick out toward +z

def baler():
    obj('Baler_Body')
    # skid with fork pockets, base cabinet, chamber floor with strap slots
    box(1.7, .1, .9, 'BlackPaint', 0, .06, 0, .01, skip='+y')
    for x in (-.42, .42): ring(-.13, .13, -.035, .035, .012, .012, SD, '+z', (x, .06, .45), r=.012, n=1, b=.003); quad([(x - .12, .035, .4512), (x + .12, .035, .4512), (x + .12, .085, .4512), (x - .12, .085, .4512)], (0, 0, 1), IN)
    box(1.7, FL - .13, 1.0, T, 0, .11 + (FL - .13) / 2, 0, .008)
    box(1.6, .02, .94, IN, 0, FL - .01, .02, .003, skip='-y')
    for x in (-.45, .45): box(.05, .004, .9, 'BlackPaint', x, FL + .001, .02, 0, skip='-y')
    # chamber shell: side walls, back, dark liners, roof
    for s in (-1, 1):
        box(.05, 2.32, 1.0, T, s * .825, 2.06, 0, .006)
        box(.008, 1.75, .92, IN, s * .797, .92 + .875, -.01, 0)
        for z in (.438, .494): box(.03, 2.24, .008, SD, s * .785, 2.05, z, 0)     # gate guides
        for z in (-.2, .2): box(.05, 3.0, .09, TD, s * .872, 1.66, z, .01)        # side stiffeners
        for y in (.92, 2.26): box(.045, .1, .86, TD, s * .87, y, 0, .01)
        box(.012, .3, .3, T, s * .856, 2.75, 0, .004)
        for y in (2.62, 2.88):
            for z in (-.13, .13): bolt(s * .862, y, z, '+x' if s > 0 else '-x', .011)
    box(1.6, 2.32, .05, T, 0, 2.06, -.475, .006); box(1.59, 1.75, .008, IN, 0, 1.795, -.446, 0)
    for y in (.5, .92, 1.45, 2.0, 2.6): box(1.62, .09, .05, TD, 0, y, -.522, .01)
    box(1.704, .05, 1.004, T, 0, 3.199, 0, .006)
    # frame: posts on foot plates, head rail, feed rail
    for s in (-1, 1):
        box(.15, 3.26, .15, TD, s * .88, 1.66, .52, .014); box(.13, 3.2, .13, TD, s * .88, 1.63, -.48, .012)
        for z, w in ((.52, .19), (-.48, .17)): box(w, .02, w, TD, s * .88, .02, z, .004)
        for y in (2.2, 3.17): emit([(s * .805, y, .57), (s * .805, y - .1, .57), (s * .7, y, .57)], [(0, 0, 1)] * 3, [[0, 1, 2]], TD)   # gussets
        for y in (3.2, 3.28): bolt(s * .88, y, .6, '+z', .014)
        for y in (.45, 1.0, 2.26): bolt(s * .88, y, .595, '+z', .013)
    box(1.92, .14, .16, TD, 0, 3.24, .52, .014)
    box(1.62, .12, .12, TD, 0, 2.26, .52, .012)
    # upper gate plate: panel, rib bars, middle bar
    box(1.7, .92, .02, T, 0, 2.74, .505, 0)
    plate(-.74, .74, -.45, .45, .05, T, '+z', (0, 2.76, .51), .008, .015)
    box(1.48, .06, .09, TD, 0, 2.5, .56, .01)
    for i in range(7): box(.05, .2, .08, TD, -.65 + i * 1.3 / 6, 2.4, .555, .009)
    box(.04, .62, .06, TD, .05, 2.86, .565, .008)
    for x in (-.69, .69):
        for y in (2.62, 2.86, 3.1): bolt(x, y, .56, '+z', .012)
    # skirt under the door: same ribs, so door + skirt read as one ribbed front
    plate(-.77, .77, .19, .895, .05, T, '+z', (0, 0, .5), .008, .012)
    for y in (.3, .55, .8): box(1.54, .07, .1, TD, 0, y, .57, .012)
    for s in (-1, 1): box(.08, .69, .1, TD, s * .7, .54, .568, .01)
    # hinge: fixed knuckles, pin
    for x in (-.55, 0, .55):
        for s in (-1, 1): rod(.021, .06, TD, x + s * .065, FL, .645, 'x', 10); box(.05, .05, .08, TD, x + s * .065, FL - .035, .605, .006)
        rod(.009, .24, SD, x, FL, .645, 'x', 8)
    for s in (-1, 1): rod(.045, .025, SD, s * .88, 1.32, .605, 'z', 14)           # latch bosses
    # ram housing on the roof: guide box, cylinders, hydraulic power pack, white pipes, hoses
    box(1.3, .28, .72, TD, 0, 3.45, -.05, .015); box(1.36, .03, .78, TD, 0, 3.235, -.05, .006)
    for s in (-1, 1):
        for z in (-.3, .2): box(.03, .24, .05, T, s * .665, 3.44, z, .006)
        rod(.075, .56, SD, s * .4, 2.95, .01, 'y', 16); flange(.1, .03, SD, s * .4, 2.68, .01, 'y', 16)
    lathe([(.12, 0), (.12, .025), (.1, .035), (.1, .06), (0, .06)], SD, -.4, 3.59, .01, s=20); bolts_round(-.4, 3.615, .01, .108, 8, '+y', .009)
    box(.5, .12, .4, T, .25, 3.65, -.05, .012)                                 # oil tank
    lathe([(0, -.17), (.05, -.17), (.075, -.155), (.075, .13), (.06, .14), (.06, .16), (0, .16)], GR, .25, 3.785, .03, 'x', 18)
    for k in range(9): torus((.13 + k * .03, 3.785, .03), .076, .0035, GR, ry(math.pi / 2), 14, 3)
    box(.07, .05, .06, GR, .26, 3.865, .03, .006); box(.1, .07, .1, SD, .42, 3.745, -.13, .008); lathe([(.022, 0), (.022, .03), (.014, .04), (0, .04)], 'YellowPaint', .06, 3.71, .08, s=10)
    for s in (-1, 1):
        rod(.05, 1.6, 'PaintedSteelWhite', s * .18, 4.4, -.25, 'y', 16); flange(.085, .02, SD, s * .18, 3.6 + (.12 if s > 0 else 0), -.25)
        for y in (4.1, 4.9): rod(.054, .03, SD, s * .18, y, -.25, 'y', 16, b=.004)
    for y in (4.1, 4.9): box(.27, .025, .02, SD, 0, y, -.25, .004)
    tube([(.42, 3.77, -.13), (.42, 3.86, -.13), (.42, 3.86, -.36), (.42, 3.45, -.44), (.42, 3.35, -.36)], .014, RUB, 8, .07)
    tube([(.02, 3.66, -.12), (-.14, 3.66, -.02), (-.4, 3.72, .01), (-.4, 3.64, .01)], .014, RUB, 8, .06)
    tube([(-.65, 3.45, -.36), (-.65, 3.52, -.46), (-.65, 3.45, -.575), (-.65, 2.35, -.575), (-.65, 2.3, -.49)], .022, RUB, 8, .07)
    for y in (2.75, 3.05): box(.07, .025, .1, SD, -.65, y, -.545, .004)
    # control box on the left, on its bracket, conduit up and into the wall
    x = -1.02
    box(.18, .48, .24, GR, x, 1.45, .32, .012)
    for y in (1.3, 1.6): box(.09, .06, .12, TD, -.89, y, .32, .006)
    plate(-.075, .075, -.21, .21, .012, GR, '+z', (x, 1.45, .44), .004, .012)
    for y in (1.6, 1.47, 1.34): lathe([(.036, 0), (.036, .006), (.03, .008), (0, .008)], SD, x, y, .452, s=14, rot=FZ)
    for y in (1.535, 1.405): box(.05, .012, .002, 'PaperWhite', x, y, .4535, 0, skip='-z')
    rod(.024, .03, SD, x, 1.7, .32, 'y', 10); tube([(x, 1.69, .32), (x, 3.08, .32), (-.84, 3.08, .32)], .015, SD, 8, .08)
    for y in (2.26, 2.9): box(.17, .02, .05, SD, -.93, y, .32, .003)
    # signs on the gate (the words are drawn by the game / as decals at the LIVE_ spots)
    box(.3, .38, .012, 'YellowPaint', .5, 2.86, .566, .002, skip='-z'); quad([(.367, 2.953, .5735), (.633, 2.953, .5735), (.633, 3.03, .5735), (.367, 3.03, .5735)], (0, 0, 1), 'BlackPaint')
    box(.3, .36, .012, 'PaperWhite', -.45, 2.84, .566, .002, skip='-z')
    for i in range(10): w = .23 * (.5 + .5 * ((i * 37) % 11) / 11); y = 2.98 - i * .03; quad([(-.57, y, .5735), (-.57 + w, y, .5735), (-.57 + w, y + .008, .5735), (-.57, y + .008, .5735)], (0, 0, 1), 'PrintGrey')
    # strap spool holder on the right side
    box(.02, .1, .52, SD, .905, 1.5, 0, .004); rod(.011, .5, SD, .985, 1.5, 0, 'z', 10)
    for z in (-.245, .245): box(.1, .04, .012, SD, .95, 1.5, z, .003)
    for z in (-.33, -.05): tube([(-.88, 1.32, z), (-.945, 1.32, z), (-.945, 1.35, z)], .008, SD, 6, .02); box(.05, .06, .05, SD, -.87, 1.32, z, .004)   # chain hooks

    # ---- moving parts ----
    obj('Baler_ChamberDoor', (0, FL, .645))            # drop-down door: turns about its bottom edge
    box(1.54, .775, .045, T, 0, 1.3225, .5325, .008); box(1.5, .74, .006, IN, 0, 1.32, .507, 0, skip='+z')
    for y in (1.05, 1.3, 1.55): box(1.54, .07, .1, TD, 0, y, .585, .012)
    for s in (-1, 1): box(.08, .77, .1, TD, s * .7, 1.323, .583, .01); rod(.016, .05, SD, s * .73, 1.32, .645, 'z', 10); flange(.025, .008, SD, s * .73, 1.32, .672, 'z', 10)
    box(1.58, .1, .12, TD, 0, 1.68, .56, .012)
    for x in (-.55, 0, .55): rod(.021, .064, TD, x, FL, .645, 'x', 10); box(.055, .1, .06, TD, x, .975, .605, .006); box(.05, .07, .02, TD, x, .955, .645, .004)
    for s, n in ((-1, 'Left'), (1, 'Right')):          # latch levers: turn about the post, claw over the door's stud
        obj('Baler_DoorLatch_' + n, (s * .88, 1.32, .63))
        rod(.034, .03, SD, s * .88, 1.32, .632, 'z', 14); bolt(s * .88, 1.32, .647, '+z', .016)
        box(.15, .045, .018, SD, s * .8, 1.352, .642, .005); box(.03, .07, .018, SD, s * .70, 1.335, .642, .005)
        box(.034, .3, .02, 'BlackPaint', s * .905, 1.17, .645, .005, rot=rz(s * .12)); lathe([(0, -.075), (.014, -.075), (.02, -.068), (.02, .068), (.014, .075), (0, .075)], 'RedHandle', s * .929, .975, .645, s=12, rot=rz(s * .12))
    obj('Baler_Ram', (0, 2.4, .01))                    # origin: middle of the plate's underside
    box(1.56, .05, .82, ST, 0, 2.425, .01, .01)
    for z in (-.25, .27): box(1.4, .06, .06, SD, 0, 2.48, z, .008)
    for x in (-.7, 0, .7): box(.05, .055, .6, SD, x, 2.4775, .01, .006)
    for s in (-1, 1): rod(.042, .8, ST, s * .4, 2.85, .01, 'y', 16); flange(.09, .03, SD, s * .4, 2.465, .01)
    obj('Baler_RamStage', (0, 2.6, .01))               # middle stage of the two cylinders
    for s in (-1, 1): rod(.058, .8, ST, s * .4, 3.0, .01, 'y', 16, b=.004); rod(.063, .03, SD, s * .4, 2.61, .01, 'y', 16)
    for n, z in (('Lower', .453), ('Upper', .479)):    # the bar gate: two leaves that slide down over the opening
        y = 2.24; obj('Baler_BarGate_' + n, (0, y, z))
        for yy in (y + .02, y + .32, y + .63): box(1.55, .04, .016, TD, 0, yy, z, .004)
        for i in range(9): box(.03, .57, .014, TD, -.76 + i * .19, y + .325, z, .004)
    for n, y, m, r in (('Up', 1.6, 'BlackPaint', .028), ('Down', 1.47, 'BlackPaint', .028), ('Stop', 1.34, 'RedHandle', .033)):
        obj('Baler_Button_' + n, (x, y, .458)); lathe([(r * .75, 0), (r * .75, .01), (r, .012), (r, .024), (r - .005, .029), (0, .029)], m, x, y, .458, rot=FZ, s=16)
    for k, z in enumerate((-.12, .12)):
        obj(f'Baler_StrapSpool_{k + 1}', (.985, 1.5, z))
        for d in (-.055, .055): lathe([(.016, -.004), (.1, -.004), (.103, 0), (.1, .004), (.016, .004)], GR, .985, 1.5, z + d, 'z', 24)
        lathe([(.086, -.051), (.086, .051)], 'StrapPlastic', .985, 1.5, z, 'z', 24)
    obj('Baler_EjectorChain', (-.945, 1.33, -.19))     # hangs in a loop from two hooks
    N = 25; ch = lambda u: (math.cosh(2.2 * u) - 1) / (math.cosh(2.2) - 1)
    pts = [V((-.945, 1.325 - .42 * (1 - ch(k / N * 2 - 1)), -.19 + .14 * (k / N * 2 - 1))) for k in range(N + 1)]; L = [0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
    n = round(L[-1] / .036)
    for k in range(n):
        d = (k + .5) / n * L[-1]; i = max(j for j in range(N) if L[j] <= d); t = (pts[i + 1] - pts[i]).normalized(); p = pts[i] + t * (d - L[i])
        e = V((1, 0, 0)); f = t.cross(e); a = (e, f) if k % 2 else (f, -e)
        torus(p, .0135, .0042, SD, Matrix((t, a[0], a[1])).transposed(), 8, 4, 1.75)
    EMPTY.update({'LIVE_CautionSign': (.5, 2.86, .575), 'LIVE_NoticeSheet': (-.45, 2.84, .575), 'LIVE_BaleSpot': (0, FL, .01), 'LIVE_StandHere': (0, 0, 1.4)})

def press_stand():
    """The close-up's big green button box, on a floor post; the needle turns with the pressure."""
    obj('PressStand_Body')
    box(.34, .6, .3, GR, 0, 1.17, 0, .015); plate(-.15, .15, -.28, .28, .012, GR, '+z', (0, 1.17, .15), .004, .015)
    box(.09, .86, .09, 'BlackPaint', 0, .44, -.02, .01); box(.34, .015, .3, 'BlackPaint', 0, .0075, 0, .004)
    for x in (-.13, .13):
        for z in (-.11, .11): bolt(x, .015, z, '+y', .012)
    lathe([(.14, 0), (.14, .012), (.135, .016), (.115, .016), (.115, .004), (0, .004)], 'YellowPaint', 0, 1.24, .16, rot=FZ, s=28)
    lathe([(.072, 0), (.072, .022), (.066, .026), (.062, .022), (.062, .012), (0, .012)], SD, 0, 1.02, .16, rot=FZ, s=24)
    lathe([(.0615, 0), (0, 0)], 'PaperWhite', 0, 1.02, .1735, rot=FZ, s=24)
    for k in range(9):
        a = math.radians(225 - k * 270 / 8); box(.012, .004, .001, 'BlackPaint' if k < 7 else 'RedHandle', math.cos(a) * .05, 1.02 + math.sin(a) * .05, .1742, 0, rot=rz(a), skip='-z')
    for y in (.97, 1.37): box(.02, .05, .02, SD, -.175, y, .1, .003)
    obj('PressStand_Button', (0, 1.24, .165)); lathe([(.085, 0), (.085, .02), (.11, .022), (.11, .048), (.1, .058), (0, .062)], 'GreenButton', 0, 1.24, .165, rot=FZ, s=28)
    obj('PressStand_GaugeNeedle', (0, 1.02, .177)); a = math.radians(225)
    box(.052, .004, .002, 'RedHandle', math.cos(a) * .018, 1.02 + math.sin(a) * .018, .177, 0, rot=rz(a)); lathe([(.007, 0), (.007, .003), (0, .003)], 'BlackPaint', 0, 1.02, .1765, rot=FZ, s=10)

def cart():
    """The flat cart the armful is dumped on (close-up). Top at 1.15 m."""
    obj('JugCart'); C = 'PaintedCartGrey'
    box(1.4, .045, .9, C, 0, 1.1275, 0, .01); box(1.2, .012, .72, C, 0, .325, 0, .003)
    for s in (-1, 1): box(1.4, .05, .03, C, 0, 1.09, s * .435, .006); box(.03, .05, .84, C, s * .685, 1.09, 0, .006); box(1.24, .04, .03, SD, 0, .3, s * .38, .006); box(.03, .04, .76, SD, s * .62, .3, 0, .006)
    for x in (-.62, .62):
        for z in (-.38, .38): box(.05, .98, .05, SD, x, .62, z, .008); caster(x, z, .135, .05, .035, .5 if x > 0 else -.3)
    tube([(.7, 1.05, -.34), (.8, 1.05, -.34), (.8, 1.05, .34), (.7, 1.05, .34)], .014, ST, 8, .06)

def find_cap():                                        # THE cap (caps/scripts/cap_shape.py): one shape for every cap in the plant
    for q in ('../caps/scripts', '../../caps/out/scripts'):
        if os.path.exists(os.path.join(HERE, q, 'cap_shape.py')): sys.path.insert(0, os.path.join(HERE, q)); break
    import cap_shape; return cap_shape.cap
CAP = find_cap()
# the reject jugs' outline: pushed-in moulded bottom, wall with its two grooves, shoulder, open neck (a bottle cap sits on half of them)
JP = [(0, .018), (.034, .022), (.085, .014), (.128, .002), (.16, .03), (.16, .115), (.147, .13), (.16, .145), (.16, .275), (.147, .29), (.16, .305), (.16, .4), (.13, .475), (.07, .52), (.047, .55), (.047, .6), (0, .6)]
def cube(w, h, d, x, y, z):
    vs, ns, fs = [], [], []
    for ax in range(3):
        for s in (-1, 1):
            u, v = (ax + 1) % 3, (ax + 2) % 3; f = []
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0] * 3; p[ax] = s; p[u] = i; p[v] = j; f.append(len(vs)); vs.append((x + p[0] * w / 2, y + p[1] * h / 2, z + p[2] * d / 2)); ns.append([s if q == ax else 0 for q in range(3)])
            fs.append(f)
    return vs, ns, fs
def shell(vs, fs, cc):
    """Crumpled plastic: triangles with normals half way between flat and smooth."""
    out, ns, ff, co = [], [], [], []; N = [V() for _ in vs]; good = []
    for f in fs:
        for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3])):
            n = (vs[t[2]] - vs[t[0]]).cross(vs[t[1]] - vs[t[0]])       # outward
            if n.length > 2e-6:
                good.append((t, n.normalized()))
                for i in t: N[i] = N[i] + n
    if not kit.HI:                                     # browser: shared corners, smooth, a fifth of the size
        keep = sorted({i for t, _ in good for i in t}); m = {i: k for k, i in enumerate(keep)}
        return emit([vs[i] for i in keep], [N[i].normalized() if N[i].length > 1e-9 else V((0, 1, 0)) for i in keep], [[m[i] for i in t] for t, _ in good], 'CrushedPET', None, [cc[i] for i in keep])
    for t, n in good:
        ff.append([len(out) + k for k in range(3)]); out += [vs[i] for i in t]; co += [cc[i] for i in t]
        ns += [(n + (N[i].normalized() * .8 if N[i].length > 1e-9 and N[i].dot(n) > 0 else V())).normalized() for i in t]
    emit(out, ns, ff, 'CrushedPET', None, co)
def bale(name, W, H, D, straps, cells, seed):
    """Crushed reject jugs pressed into a block: real jug shapes, squashed, crumpled and flattened against the block's faces."""
    r = random.Random(seed); obj(name); hi = kit.HI; S = 16 if hi else 8; P = JP if hi else [JP[k] for k in (0, 3, 4, 6, 8, 11, 13, 14, 16)]; n = len(P)
    nx, ny, nz = cells; blues = ['#86bdf2', '#7cb4ec', '#92c4f4', '#74abe4']; e = .085
    q = cube(W - 2 * e, H - 2 * e, D - 2 * e, 0, H / 2, 0); emit(*q, 'CrushedPET', None, [col('#1d3b5e')] * len(q[0]))
    for i, j, k in ((i, j, k) for i in range(nx) for j in range(ny) for k in range(nz)):
        if 0 < i < nx - 1 and 0 < j < ny - 1 and 0 < k < nz - 1: continue          # nobody sees the middle
        cx = ((i + .5) / nx - .5) * W * .97 + r.uniform(-.03, .03); cy = H * (j + .5) / ny + r.uniform(-.02, .02); cz = ((k + .5) / nz - .5) * D * .94 + r.uniform(-.03, .03)
        sq = r.uniform(.42, .62); yaw = r.randrange(4) * math.pi / 2 + r.uniform(-.5, .5)
        M = ry(yaw) @ rx(math.pi / 2 + r.uniform(-.28, .28)) @ ry(r.uniform(-.3, .3)); ph = [r.uniform(0, 6.3) for _ in range(6)]
        c0 = V(col(r.choice(blues))) * r.uniform(.88, 1.04); deep = r.uniform(.012, .05); cc = []; vs = []; capped = r.random() < .5
        if capped: r.random()                          # (keeps the block's crumple exactly as it was)
        def crush(R, t, h, tint):                      # a point of the straight jug -> where it ended up in the block, with its colour
                cr = 1 + .13 * math.sin(3 * t + ph[0] + h * 9) + .09 * math.sin(5 * t + ph[1] - h * 17)
                q = M @ V((R * math.cos(t) * 1.18 * cr, h - .3 + .025 * math.sin(2 * t + ph[2]), R * math.sin(t) * sq + .03 * math.sin(h * 11 + ph[3]) + .014 * math.sin(4 * t + h * 23 + ph[4])))
                p = [cx + q.x, cy + q.y, cz + q.z]; nip = max(max(0, 1 - abs(p[0] - s) / .07) for s in straps) * .012
                # pressed flat against the faces, but each jug keeps some of its bulge and lies a little deeper or prouder than the next
                sh = 1; p[1] -= H / 2
                for x, l in ((0, W / 2), (1, H / 2), (2, D / 2)):
                    l -= deep + (nip if x else 0); v = abs(p[x])
                    if v > l - .03: v = l - .03 + .045 * math.tanh((v - l + .03) / .09)
                    p[x] = math.copysign(min(v, l + .012), p[x]); sh = min(sh, .55 + .45 * max(0, min(1, 1 - (l + .012 - v) / .05)) if v > l - .06 else 1)
                p[1] = max(.002, p[1] + H / 2); return V(p), tuple(tint * sh)
        for R, h in P:
            for a in range(S):
                t = 2 * math.pi * a / S; rib = .012 * (a % 2) if hi and R == .085 else 0      # the ribs in the bottom
                v_, c_ = crush(R, t, h - rib, c0); vs.append(v_); cc.append(c_)
        fs = [[a * S + b, a * S + (b + 1) % S, (a + 1) * S + (b + 1) % S, (a + 1) * S + b] for a in range(n - 1) for b in range(S)]
        shell(vs, fs, cc)
        m_ = crush(0, 0, .62, c0)[0]                   # (a cap deep inside the block is never seen)
        if capped and (hi or min(W / 2 - abs(m_.x), H / 2 - abs(m_.y - H / 2), D / 2 - abs(m_.z)) < .11):
            W_, F_, C_ = CAP('hi' if hi else 'lo'); X = [M @ V((a, z, -b)) for a, b, z in W_]     # caps are stiff: they stay round and only get pushed inside the block's faces
            for x, lo_, up in ((0, -W / 2, W / 2), (1, 0, H), (2, -D / 2, D / 2)): m_[x] = min(max(m_[x], lo_ + .002 - min(v[x] for v in X)), up - .002 - max(v[x] for v in X))
            vs = []; ns = []; fs = []; q = 0
            for f in F_:
                fs.append(list(range(len(vs), len(vs) + len(f))))
                for k_ in f: a, b, z = C_[q]; q += 1; vs.append(m_ + X[k_]); ns.append(M @ V((a, z, -b)))
            emit(vs, ns, fs, 'CrushedPET', None, [col('#f0f2f4')] * len(vs))
    for s in straps:                                   # straps: thin bands right round, with a crimp seal
        t, hh, dd = .0025, H - .004, D
        for z in (-dd / 2, dd / 2): box(.03, hh, t, 'StrapPlastic', s, hh / 2, z, 0)
        for y in (hh, .0013): box(.03, t, dd, 'StrapPlastic', s, y, 0, 0)
        box(.036, .05, .006, SD, s, H * .62, dd / 2 + .003, 0)

def sniffer_bin():
    """The grey tote the sniffer's kicker drops smelly jugs into (.64 x 1.12 m, .66 high)."""
    obj('SnifferRejectBin'); G = 'GreyPlastic'; W, L, H = .64, 1.12, .62; a, b = W / 2, L / 2
    R = lambda d, y, *r: (-a + d, a - d, -b + d, b - d, y, *r)
    loops([R(.03, .01), R(0, .04), R(0, H + .01), R(-.012, H + .01), R(-.012, H + .035), R(.025, H + .035, .035), R(.03, .045, .03)], '+y', (0, 0, 0), G, .05, 5 if kit.HI else 3, cap=True)
    for s in (-1, 1):
        for z in (-.36, -.12, .12, .36): box(.012, .5, .035, G, s * (a + .004), .31, z, .005)
        for x in (-.2, .2): box(.035, .5, .012, G, x, .31, s * (b + .004), .005)
        for y in (.09, .5): box(.01, .03, L - .1, G, s * (a + .003), y, 0, .004)
        box(W + .06, .045, .062, 'YellowPaint', 0, H + .032, s * b, .012)         # yellow end grips
        ring(-.09, .09, -.028, .028, .012, .01, G, '+z' if s > 0 else '-z', (0, .5, s * b), r=.02, n=2, b=.003); quad([(x, y, s * (b + .002)) for x, y in ((-.08, .478), (.08, .478), (.08, .522), (-.08, .522))], (0, 0, s), 'BlackPaint')
    for x in (-.15, 0, .15): box(.025, .012, L - .12, G, x, .05, 0, .004, skip='-y')
    EMPTY['LIVE_FirstJug'] = (-.255, .18, -.42)

def cardboard_bin():
    """Yellow bin on casters for flattened boxes, by the cap hopper."""
    W, D, H = 1.15, .85, .95; Y, K = 'BinYellow', 'BinYellowDark'; obj('CardboardBin'); a, b = W / 2, D / 2
    R = lambda d, y, *r: (-a + d, a - d, -b + d, b - d, y, *r)
    loops([R(.02, .125), R(0, .15), R(0, H), R(-.025, H - .005), R(-.025, H + .04), R(-.015, H + .05), R(.035, H + .05, .03), R(.04, H + .03, .03), R(.04, .16, .03)], '+y', (0, 0, 0), Y, .05, 5 if kit.HI else 3, cap=True)
    box(W - .06, .01, D - .06, K, 0, .124, 0, 0, skip='+y')
    for s in (-1, 1):
        box(W - .02, .05, .02, K, 0, H + .02, s * (b + .022), .006); box(.02, .05, D - .02, K, s * (a + .022), H + .02, 0, .006)
        for x in (-.46, .46): box(.05, .68, .02, Y, x, .52, s * (b + .004), .008)
        for z in (-.25, 0, .25): box(.02, .68, .05, Y, s * (a + .004), .52, z, .008)
        box(W - .1, .04, .028, K, 0, .19, s * (b + .004), .006); box(.028, .04, D - .1, K, s * (a + .004), .19, 0, .006)
        for z in (-1, 1): caster(s * (a - .1), z * (b - .1), .12, .05, .04, .4 * s * z)
        tube([(s * (a + .01), .8, -.14), (s * (a + .06), .8, -.14), (s * (a + .06), .8, .14), (s * (a + .01), .8, .14)], .012, SD, 8, .03)
    box(.62, .31, .008, 'BlackPaint', 0, .6, b + .018, .003)
    for x in (-.29, .29):
        for y in (.47, .73): bolt(x, y, b + .022, '+z', .008)
    EMPTY['LIVE_CardboardSign'] = (0, .6, b + .0235)
    obj('FlattenedBoxes', (0, .16, 0)); r = random.Random(3)
    for k in range(6):                                 # flattened boxes standing in the bin, leaning, a flap folded over
        w, h, th = .98 - r.random() * .22, .84 + r.random() * .12, .012; z = -.25 + k * .1; x = (r.random() - .5) * .08
        M = rz((r.random() - .5) * .08) @ rx((.02, .07, -.03, .05, -.06, .03)[k]); c = V((x, .19 + h / 2, z)); box(w, h, th, 'KraftCardboard', *c, 0, rot=M)
        for e in (-1, 1): q = c + M @ V((0, e * (h / 2 + .0005), 0)); box(w, .002, th + .001, 'KraftEdge', *q, 0, rot=M)
        for u in (-.25, .2): q = c + M @ V((u * w, 0, th / 2)); box(.004, h, .002, 'KraftEdge', *q, 0, rot=M)
        f = M @ rx(-.35 if k % 2 else .4); q = c + M @ V((.02 * k - .05, h / 2, 0)) + f @ V((0, .07, 0)); box(w * .5, .14, .008, 'KraftCardboard', *q, 0, rot=f)

ASSETS = [('baler', 'Baler', baler, (0, 0)), ('baler-press-stand', 'BalerPressStand', press_stand, (2, .15)), ('baler-jug-cart', 'BalerJugCart', cart, (-2.4, .2)),
          ('bale-jugs', 'Bale_Jugs', lambda: bale('Bale', 1.4, .9, .82, (-.5, -.17, .17, .5), (4, 5, 3), 4), (0, 3)),
          ('bale-jugs-small', 'Bale_Jugs_Small', lambda: bale('Bale_Small', 1.36, .3, .82, (-.45, .45), (4, 2, 3), 9), (2, 3)),
          ('sniffer-reject-bin', 'SnifferBin', sniffer_bin, (4, 0)), ('cardboard-bin', 'CardboardBinOnCasters', cardboard_bin, (4, 3))]
if __name__ == '__main__':
    only = [a for a in sys.argv[1:] if not a.startswith('-')]
    if '--hi' in sys.argv:
        reset(True)
        for n, rn, f, at in ASSETS: OBJ.clear(); EMPTY.clear(); f(); build(rn).location = B((at[0], 0, at[1]))
        bpy.context.scene.unit_settings.system = 'METRIC'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'baler-source.blend'), compress=True)
    else:
        for n, rn, f, at in ASSETS:
            if only and n not in only: continue
            reset(False); f(); build(rn); export(n)
