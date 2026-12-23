"""Leak tester, filler, visual window (stool, glove box), reject lane, reject tote and the mini-game close-ups.
   blender-python make_cabinets.py [name ...]   browser GLBs, one per model
   blender-python make_cabinets.py --hi         cabinets-source.blend (high detail, for Unreal), models side by side
The leak tester and filler are built once, flow along +z, walking area at -x; the game turns them (see parts.json)."""
import sys, math, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import partkit as k
from partkit import *
hi = lambda a, b: a if k.HI else b
HW, HL2, XO, E = 1.1, 2.85, .42, 2.16                  # cabinet half width / half length, side-belt offset, half length of the 12 stops
slotZ = lambda n: (n - 5.5) * .36
def foot(x, z, h, r=.035):
    lathe([(.06, 0), (.06, .015), (.02, .03), (.02, .07)], SD, x, 0, z, s=10); rod(r, h - .05, ST, x, (h + .05) / 2, z, s=10, cap=False)

# ---------- shared by the floor machines and their close-ups ----------
def test_head(lamp=True):
    """One leak-test head, hanging down from y = 0 to -.18. Local x along the row, z toward the lead."""
    box(.13, .1, .13, SD, 0, -.07, 0, .01); rod(.026, .03, AL, 0, -.008, 0, s=10)
    lathe([(.034, 0), (.034, -.018), (.03, -.02), (.05, -.034), (.05, -.06), (.043, -.06)][::-1], RUB, 0, -.12, 0, s=hi(16, 12))
    rod(.016, .02, AL, .035, -.012, 0, s=8, cap=True)
    if k.HI:
        for x in (-.05, .05):
            for z in (-.05, .05): bolt(x, -.02, z, '+y', .008, .005)
    if lamp: lathe([(.024, 0), (.024, .008), (.017, .01), (.017, .006)], 'BlackPaint', 0, -.06, .065, rot=k.FR, s=10)
def fill_valve():
    """One fill valve, hanging from y = 0 to -.24: body, clamp, nozzle; its red, blue and green hoses loop to the manifold behind."""
    box(.11, .1, .11, ST, 0, -.07, 0, .012); rod(.03, .03, AL, 0, -.01, 0, s=10); lathe([(.05, 0), (.05, -.012), (.03, -.022), (.02, -.03), (.02, -.115), (.014, -.12)][::-1], ST, 0, -.12, 0, s=12)
    rod(.044, .012, SD, 0, -.155, 0, s=12)
    for j, m in enumerate(('HoseRed', 'HoseBlue', 'HoseGreen')):
        x = (j - 1) * .034; tube([(x, -.03, 0), (x, .075, .02), (x + .012, .12, -.09), (x + .02, .075, -.2)], .0105, m, hi(8, 5), .06)
        rod(.014, .016, SD, x, -.018, 0, s=6)
def bar_pusher(length, h, mat, rods, rodlen, d=1):
    """The bar that shoves a row of bottles: face at local z = 0 looking along -z, rods going back along +z."""
    box(length, h, .028, mat, 0, 0, .02, .006); box(length - .02, h * .55, .008, 'WhitePlastic', 0, 0, .002, .002); box(length - .1, .04, .025, SD, 0, 0, .046, .004)
    for x in rods:
        box(.09, .09, .02, SD, x, 0, .044, .005); rod(.015, rodlen, ST, x, 0, .05 + rodlen / 2, 'z', 10); lathe([(.026, 0), (.026, .03), (.016, .04)], SD, x, 0, .05, 'z', 8)

def cabinet(hw, hl, y1, y2, band=0):
    """Stainless cabinet on legs with glass doors: base to .95, glass to y1, housing to y2, doorways in both ends. band = +1 / -1: that side has steel up to 1.32 for the pusher cylinders."""
    obj('CabinetBase')
    for x in (-1, 1):
        for z in (-1, 0, 1): foot(x * (hw - .1), z * (hl - .12), .47)
    box(hw * 2, .5, hl * 2, ST, 0, .7, 0, .012)
    for x in (-1, 1): rod(.022, hl * 2 - .24, ST, x * (hw - .1), .24, 0, 'z', 8)            # tie bars between the legs
    p3 = 2 * hl / 3; top = .95 if not band else 1.32
    for s, d in ((1, '+x'), (-1, '-x')):
        for j in (-1, 0, 1):
            obj(f'BaseDoor_{"L" if s < 0 else "R"}{j + 2}', (s * hw, .7, j * p3))
            with face(d, (s * hw, 0, j * p3)):
                plate(-p3 / 2 + .04, p3 / 2 - .04, .49, .91, .014, ST, '+z', (0, 0, 0), .006, .02, 2)
                for y in (.56, .84): hinge(-p3 / 2 + .036, y, .006)
                latch(p3 / 2 - .11, .7, .014)
                if k.HI:
                    for u in (-.7, .7):
                        for v in (.52, .88): bolt(u, v, .014, r=.008)
    for z, d in ((-1, '-z'), (1, '+z')):
        obj(f'EndPlate_{"In" if z < 0 else "Out"}', (0, .7, z * hl))
        with face(d, (0, 0, z * hl)):
            plate(-hw + .05, hw - .05, .49, .91, .012, ST, '+z', (0, 0, 0), .006, .02, 2)
            for u in line(-hw + .1, hw - .1, hi(.3, .9)):
                for v in (.53, .87): bolt(u, v, .012)
    obj('Frame')
    for x in (-1, 1):
        for z in (-1, -1 / 3, 1 / 3, 1): box(.06, y1 - .95, .06, ST, x * (hw - .03), (y1 + .95) / 2, z * (hl - .03), .008, skip='-y +y')
    if band: 
        box(.03, .37, hl * 2 - .12, ST, band * (hw - .02), 1.135, 0, .006, skip='-y'); box(.05, .03, hl * 2 - .1, ST, band * (hw - .025), 1.33, 0, .006)
    def door(nm, w, v0, v1, hand):                     # a framed glass door, local x across, z out
        obj(nm); fr = .045
        ring(-w / 2, w / 2, v0, v1, fr, .016, ST, '+z', (0, 0, 0), depth=.012, r=.02, n=2); loops([(-w / 2, w / 2, v0, v1, -.012), (-w / 2, w / 2, v0, v1, 0)], '+z', (0, 0, 0), ST, .02, 2)
        for y in (v0 + .16, v1 - .16): hinge(-w / 2 * hand, y, .004)
        tube([(w / 2 * hand - .022 * hand, (v0 + v1) / 2 - .11, .014), (w / 2 * hand - .022 * hand, (v0 + v1) / 2 - .11, .055), (w / 2 * hand - .022 * hand, (v0 + v1) / 2 + .11, .055), (w / 2 * hand - .022 * hand, (v0 + v1) / 2 + .11, .014)], .009, SD, 6, .02)
        obj('DoorGlass', keep=True); quad([(-w / 2 + fr, v0 + fr, 0), (w / 2 - fr, v0 + fr, 0), (w / 2 - fr, v1 - fr, 0), (-w / 2 + fr, v1 - fr, 0)], (0, 0, 1), 'CabinetGlass')
    for s, d in ((1, '+x'), (-1, '-x')):
        for j in (-1, 0, 1):
            with face(d, (s * (hw - .022), 0, j * 2 * (hl - .03) / 3)): door(f'GlassDoor_{"L" if s < 0 else "R"}{j + 2}', 2 * (hl - .03) / 3 - .07, (1.35 if s == band else .965), y1 - .01, 1)
    for z, d in ((-1, '-z'), (1, '+z')):
        nm = 'In' if z < 0 else 'Out'
        obj(f'Doorway_{nm}', (0, 1.35, z * hl))
        for x in (-1, 1): box(.04, .81, .05, ST, x * .355, 1.355, z * (hl - .03), .006, skip='-y')
        box(2 * hw - .12, .04, .05, ST, 0, 1.765, z * (hl - .03), .006, skip='-x +x')
        with face(d, (0, 0, z * (hl - .022))):
            for x in (-1, 1): ring(x * .7075 - .3275, x * .7075 + .3275, .955, 1.742, .025, .01, SD, '+z', (0, 0, 0), depth=.006, r=.012, n=1, b=.003)
            obj('DoorGlass', keep=True)
            for x in (-1, 1): quad([(x * .7075 - .305, .98, 0), (x * .7075 + .305, .98, 0), (x * .7075 + .305, 1.72, 0), (x * .7075 - .305, 1.72, 0)], (0, 0, 1), 'CabinetGlass')
            quad([(-hw + .06, 1.785, 0), (hw - .06, 1.785, 0), (hw - .06, y1, 0), (-hw + .06, y1, 0)], (0, 0, 1), 'CabinetGlass')
    obj('Housing', (0, y1, 0))
    box(hw * 2 + .04, y2 - y1, hl * 2 + .04, ST, 0, (y1 + y2) / 2, 0, .016)
    box(hw * 2 - .3, .05, hl * 2 - .3, SD, 0, y2 + .025, 0, .012, skip='-y')
    for s, d in ((1, '+x'), (-1, '-x')):
        with face(d, (s * (hw + .02), 0, 0)):
            for j in (-1, 0, 1):
                u = j * p3; plate(u - p3 / 2 + .05, u + p3 / 2 - .05, y1 + .07, y2 - .06, .016, ST, '+z', (0, 0, 0), .007, .025, 2)
                for x in (-.5, .5): hinge(u + x, y2 - .052, .006, 'x', .14)
                for x in (-.6, .6): latch(u + x, y1 + .12, .016)
                dhandle(u, y1 + .125, .016, .26)
            box(hl * 2 + .02, .02, .025, SD, 0, y1 + .012, .01, .004, skip='-z')
    for z, d in ((-1, '-z'), (1, '+z')):
        with face(d, (0, 0, z * (hl + .02))):
            plate(-hw + .08, hw - .08, y1 + .07, y2 - .06, .014, ST, '+z', (0, 0, 0), .006, .025, 2)
            for u in line(-hw + .14, hw - .14, hi(.3, .6)):
                for v in (y1 + .11, y2 - .1): bolt(u, v, .014)
    obj('RoofHatch', (0, y2 + .05, 0)); plate(-.35, .35, -.45, .45, .03, ST, '+y', (0, y2 + .05, 0), .01, .04, 3)
    with face('+y', (0, y2 + .08, 0)): dhandle(0, -.36, 0, .22)

def slots(fill):
    """The leak tester / filler: infeed belt at +x dead-ending 12 bottles long, plate with 12 heads, outfeed belt at -x."""
    cabinet(HW, HL2, 2.25, 2.85, band=1); xi, xo = XO, -XO
    obj('Bed', (0, .93, 0)); box(1.3, .08, 5.6, ST, 0, .92, 0, .01)
    for z in line(-2.0, 2.0, 1.0): box(1.2, .03, .05, SD, 0, .972, z, .004, skip='-y')
    obj('Plate', (0, 1.0, 0)); box(.52, .036, 2 * E, SD, 0, 1.002, 0, .005, skip='-y')
    if k.HI:
        for n in range(12): lathe([(.12, 0), (.122, .001), (.13, .001), (.132, 0)], ST, 0, 1.0202, slotZ(n), s=24)
    for nm, pts in (('InfeedChain', [(0, -2.8), (xi, -E), (xi, E)]), ('OutfeedChain', [(xo, -E), (xo, E), (0, 2.8)])):
        obj(nm, (0, 1.02, 0), keep=True); poly_strip(pts, .146, 1.02, 'ChainBelt')
        obj(nm + 'Frame', (0, 1, 0)); poly_strip(pts, .15, 1.012, SD, side=ST, drop=.05)
    obj('InfeedStop', (xi, 1.16, E)); box(.32, .28, .03, SD, xi, 1.16, E + .03, .006); box(.26, .2, .012, RUB, xi, 1.17, E + .012, .003); box(.05, .16, .1, SD, xi, 1.04, E + .09, .006)
    obj('OutfeedRail', (xo - .2, 1.24, 0))
    for y in (1.19, 1.3): rod(.012, 2 * E, AL, xo - .2, y, 0, 'z', 8)
    for z in line(-E + .1, E - .1, hi(.55, 1.05)): box(.02, .36, .03, SD, xo - .222, 1.14, z, .004); box(.05, .02, .04, SD, xo - .215, .97, z, .004)
    # pusher, and the cylinders it runs in (fixed through the cabinet's side)
    rest = xi + .21; obj('Pusher', (rest, 1.17, 0), keep=True)
    with moved((rest - .02, 1.17, 0), ((0, 0, -1), (0, 1, 0), (1, 0, 0))): bar_pusher(2 * E, .2, SD, (-1.2, 1.2), .52)
    for z in (-1.2, 1.2):
        obj(f'PusherCylinder_{"A" if z < 0 else "B"}', (rest + .15, 1.17, z)); x0 = rest + .15
        lathe([(.02, 0), (.058, 0), (.058, .05), (.047, .055), (.047, .43), (.058, .435), (.058, .49), (.0, .49)], AL, x0, 1.17, z, 'x', 14)
        box(.02, .2, .2, SD, HW + .006, 1.17, z, .006)
        for q in ((.07, .07), (.07, -.07), (-.07, .07), (-.07, -.07)):
            with face('+x', (HW + .016, 1.17, z)): bolt(*q, 0)
        for dx in (.38, .46): rod(.012, .03, SD, x0 + dx, 1.235, z, s=6)
        if k.HI: 
            for a in range(4): t = math.pi / 4 + a * math.pi / 2; rod(.005, .46, ST, x0 + .25, 1.17 + .055 * math.sin(t), z + .055 * math.cos(t), 'x', 6)
        tube([(x0 + .46, 1.24, z), (x0 + .46, 1.31, z), (HW - .02, 1.31, z + .06)], .008, 'HoseBlue', 5, .03)
    # carriage with the 12 heads
    obj('CarriageGuides', (.3, 2.25, 0)); box(.1, .06, 2 * E + .3, SD, .3, 2.215, 0, .008, skip='+y')
    for z in (-1, 1): rod(.022, .57, ST, .3, 1.965, z * (E + .12), s=10); box(.09, .05, .09, SD, .3, 2.2, z * (E + .12), .008)
    lathe([(.022, 0), (.04, 0), (.04, .06)], SD, .15, 2.19, 0, s=12)
    obj('HeadCarriage', (0, 2.08, 0), keep=True)
    box(.16, .08, 2 * E + .1, ST, 0, 2.08, 0, .01)
    for z in (-1, 1): box(.42, .035, .1, ST, .13, 2.08, z * (E + .1), .008); lathe([(.023, -.045), (.042, -.045), (.042, .045), (.023, .045)], AL, .3, 2.08, z * (E + .12), s=12)
    box(.14, .05, .1, ST, .12, 2.08, 0, .008); rod(.018, .42, AL, .15, 2.31, 0, s=10)
    if fill:
        box(.05, .05, 2 * E + .1, SD, .205, 2.14, 0, .01); rod(.03, 2 * E + .02, ST, .205, 2.18, 0, 'z', 10)
    else: rod(.014, 2 * E, 'HoseBlue', .1, 2.075, 0, 'z', 6)
    for n in range(12):
        with moved((0, 2.045, slotZ(n)), ((0, 0, 1), (0, 1, 0), (-1, 0, 0))):
            if fill: fill_valve()
            else:
                test_head()
                if k.HI: tube([(.035, -.01, 0), (.035, .02, -.05), (.035, .03, -.1)], .006, 'HoseBlue', 5, .02)
    if not fill:
        obj('HeadLamp_01', (-.075, 1.985, slotZ(0)), keep=True, parent='HeadCarriage')
        with face('-x', (-.071, 1.985, slotZ(0))): lathe([(.0165, 0), (.015, .008), (.009, .014), (0, .016)], 'LampOff', 0, 0, 0, rot=k.FR, s=8, crease=.4)
        for n in range(1, 12): copy_of(f'HeadLamp_{n + 1:02d}', 'HeadLamp_01', (-.075, 1.985, slotZ(n)), 'HeadCarriage')
    else:
        # water level in each jug: true size, scale.y 0..1 = empty..full (hollow underneath, over the jug's pushed-in bottom)
        obj('JugWater_01', (0, 1.05, slotZ(0)), keep=True); lathe([(0, .035), (.036, .035), (.066, .029), (.096, .016), (.13, 0), (.156, 0), (.156, .44), (0, .44)], 'FillWater', 0, 1.05, slotZ(0), s=16)
        # the stream: a thin jet from the nozzle tip to the jug's bottom, rides with the heads
        obj('FillStream_01', (0, 1.805, slotZ(0)), keep=True, parent='HeadCarriage'); lathe([(0, 0), (.008, 0), (.0072, -.06), (.0062, -.25), (.0056, -.5), (0, -.5)][::-1], 'FillWater', 0, 1.805, slotZ(0), s=10)
        for n in range(1, 12):
            copy_of(f'JugWater_{n + 1:02d}', 'JugWater_01', (0, 1.05, slotZ(n))); copy_of(f'FillStream_{n + 1:02d}', 'FillStream_01', (0, 1.805, slotZ(n)), 'HeadCarriage')
        for z, r, nm in ((-.55, .13, 'ProductWater'), (.55, .11, 'CipReturn')):   # sleeves the overhead pipes stand in
            obj(f'PipeSleeve_{nm}', (.35, 2.9, z), keep=True); lathe([(r + .07, 0), (r + .07, .02), (r + .025, .026), (r + .025, .085), (r + .004, .09)], ST, .35, 2.898, z, s=16)
            live(f'Pipe_{nm}', (.35, 2.98, z))
    obj('StackLightPole', (.9, 2.85, -2.65)); rod(.03, .15, RUB, .9, 2.925, -2.65, s=8, cap=True); flange(.06, .015, SD, .9, 2.858, -2.65, s=10)
    live('TouchPanel', (-HW, 0, -2.15), -math.pi / 2); live('PanelLamp', (-1.48, 1.88, -2.15)); live('StackLight', (.9, 3.0, -2.65)); live('PhotoEye_InfeedFull', (xi + .24, 1.15, E - .18), math.pi); live('Reflector_InfeedFull', (xi - .22, 1.15, E - .18))
    live('BottlesIn', (0, 1.02, -2.8)); live('BottlesOut', (0, 1.02, 2.8)); live('CloseUpCamera', (-2.6, 2.6, 0))
    for n in (0, 11): live(f'Slot_{n + 1:02d}', (0, 1.02, slotZ(n)))

def visual_window():
    """Local +z = the inspector's side, belt along x at z = 0."""
    obj('Posts')
    for x in (-2.05, 2.05):
        box(.12, 2.3, .12, ST, x, 1.15, -.55, .01, skip='-y +y'); box(.24, .014, .24, SD, x, .007, -.55, .003, skip='-y')
        for a in (-.09, .09):
            for b in (-.09, .09): bolt(x + a, .014, -.55 + b, '+y', .013)
        for s in (-1, 1): box(.012, .12, .1, SD, x + s * .064, .07, -.55, .003)
    obj('Hood', (0, 2.46, -.1)); box(4.4, .32, 1.15, ST, 0, 2.46, -.1, .02)
    for a, b in ((-2.16, -.74), (-.7, .7), (.74, 2.16)):
        plate(a, b, 2.33, 2.59, .012, ST, '+z', (0, 0, .475), .006, .02, 2); plate(-b, -a, 2.33, 2.59, .012, ST, '-z', (0, 0, -.675), .006, .02, 2)
        for x in line(a + .1, b - .1, hi(.4, .61)):
            for y in (2.36, 2.56): bolt(x, y, .487, r=.01)
    for s, d in ((1, '+x'), (-1, '-x')): plate(-.45, .45, 2.34, 2.58, .01, ST, d, (s * 2.2, 0, -.1), .005, .02, 2)
    box(4.42, .025, .03, SD, 0, 2.31, .47, .005)
    for x in (-1.5, 1.5): tube([(x, 2.62, -.25), (x, 2.68, -.25), (x, 2.68, .05), (x, 2.62, .05)], .012, SD, 6, .03)    # lifting eyes
    obj('LightBox', (0, 1.6, -.55)); box(4.0, 1.3, .14, ST, 0, 1.6, -.55, .012)
    ring(-2.0, 2.0, .95, 2.25, .06, .02, ST, '+z', (0, 0, -.48), r=.04, n=3); ring(-1.945, 1.945, 1.005, 2.195, .02, .014, RUB, '+z', (0, 0, -.48), r=.02, n=2, b=.003)
    for x in line(-1.9, 1.9, hi(.38, .76)):
        for y in (.98, 2.22): bolt(x, y, -.461, r=.009)
    for x in (-1.3, 0, 1.3):                           # back: vented service covers
        plate(x - .58, x + .58, 1.1, 2.1, .014, ST, '-z', (0, 0, -.62), .006, .02, 2)
        for i in range(hi(8, 5)): box(.5, .012, .016, SD, x, 1.72 + i * hi(.035, .055), -.636, .003, skip='+z')
        if k.HI:
            with face('-z', (-x * 0, 0, -.634)): latch(-x + .5, 1.2, 0); latch(-x - .5, 1.2, 0)
    obj('BacklitPanel', (0, 1.6, -.46)); quad([(-1.925, 1.01, -.474), (1.925, 1.01, -.474), (1.925, 2.19, -.474), (-1.925, 2.19, -.474)], (0, 0, 1), 'BacklitPanel', [(0, 0), (1, 0), (1, 1), (0, 1)])
    obj('Bench', (0, .78, -.3)); box(4.1, .1, .5, ST, 0, .78, -.3, .014)
    for x in (-1.4, 0, 1.4):
        box(.06, .7, .06, ST, x, .38, -.3, .008, skip='+y'); box(.14, .012, .14, SD, x, .02, -.3, .003); lathe([(.04, 0), (.04, .012), (.015, .014)], SD, x, 0, -.3, s=8)
        for s in (-1, 1): box(.03, .3, .02, SD, x + s * .11, .62, -.3, .004, Matrix.Rotation(-s * .75, 3, 'Z'))
    rod(.02, 2.8, ST, 0, .2, -.3, 'x', 8)
    obj('LampConduit')
    tube([(2.05, 1.78, -.44), (2.05, 2.3, -.44)], .014, SD, 6)
    obj('StackLightPole', (2.05, 2.62, -.55)); rod(.03, .14, RUB, 2.05, 2.69, -.55, s=8); flange(.06, .015, SD, 2.05, 2.628, -.55, s=10)
    live('StackLight', (2.05, 2.75, -.55)); live('StatusBox', (2.05, 0, -.49)); live('PanelLamp', (2.05, 1.68, -.38)); live('InspectionPoint', (0, 1.02, 0)); live('CloseUpCamera', (0, 1.75, 1.9))
    for x, n in ((-2.45, 'Left'), (2.45, 'Right')): live(f'Fence_{n}_Start', (x, 0, .38)); live(f'Fence_{n}_End', (x, 0, 1.65))
    live('Stool', (1, 0, 1.2)); live('GloveBox', (2.36, 1.4, 1.0))

def stool():
    obj('StoolBase')
    lathe([(.0, .035), (.05, .035), (.05, .075), (.034, .085), (.034, .3), (.028, .305), (.028, .5), (.022, .505), (.022, .6)], AL, 0, 0, 0, s=14)
    for n in range(5):
        a = n * 2 * math.pi / 5; R = Matrix.Rotation(-a, 3, 'Y'); c, s = math.cos(a), math.sin(a)
        box(.26, .03, .036, AL, c * .16, .055, s * .16, .008, R); lathe([(.022, 0), (.026, .012), (.02, .034), (0, .034)], RUB, c * .275, .008, s * .275, s=10); lathe([(0, 0), (.022, 0)], RUB, c * .275, .008, s * .275, s=10)
        if n != 1: box(.14, .012, .012, AL, c * .1, .3, s * .1, .003, R)
    torus(.17, .012, .3, AL)
    obj('Seat', (0, .6, 0), keep=False); lathe([(0, .605), (.12, .605), (.14, .615), (.14, .622)], SD, 0, 0, 0, s=16)
    lathe([(0, .62), (.185, .62), (.2, .63), (.2, .655), (.19, .668), (.15, .674), (0, .668)], 'WoodSeat', 0, 0, 0, s=24, crease=.7); torus(.2, .013, .64, 'PaintedSteelBlue', 24)
    tube([(.02, .6, 0), (.1, .585, .06), (.16, .57, .1)], .006, SD, 6, .03)
def torus(R, r, y, mat, n=20):
    n, m = hi((n + 8, 8), (n, 6)); vs, ns, fs = [], [], []
    for a in range(n):
        A = 2 * math.pi * a / n
        for b in range(m):
            Q = 2 * math.pi * b / m; q = R + r * math.cos(Q); vs.append((q * math.cos(A), y + r * math.sin(Q), q * math.sin(A))); ns.append((math.cos(Q) * math.cos(A), math.sin(Q), math.cos(Q) * math.sin(A)))
            fs.append([a * m + b, a * m + (b + 1) % m, ((a + 1) % n) * m + (b + 1) % m, ((a + 1) % n) * m + b])
    emit(vs, ns, fs, mat)

def glove_box():
    """Origin = the middle of the box. Its front (label, opening) looks along -x, at the inspector; it hangs on the fence at +x."""
    obj('WireHolder'); r = .004
    for z in (-.073, .073):
        tube([(.055, .06, z), (.055, -.131, z), (-.052, -.131, z), (-.052, -.02, z)], r, AL, hi(8, 5), .015); tube([(.055, .06, z), (.07, .075, z), (.09, .075, z), (.09, .04, z)], r, AL, hi(8, 5), .01)
    for x, y in ((-.052, -.02), (-.052, -.075), (.055, .06), (.055, -.03), (.0, -.131), (.03, -.131), (-.03, -.131)): rod(r, .146, AL, x, y, 0, 'z', 5, cap=False)
    obj('GloveBox'); box(.085, .25, .13, 'WhitePlastic', 0, 0, 0, .003, skip='-x'); box(.0855, .006, .1305, 'GloveBoxBlue', 0, .123, 0, .001)
    quad([(-.0427, -.125, -.065), (-.0427, -.125, .065), (-.0427, .125, .065), (-.0427, .125, -.065)], (-1, 0, 0), 'GloveBoxFront', [(0, 0), (1, 0), (1, 1), (0, 1)])
    obj('Glove', (-.045, .066, 0))                     # one glove pulled half out: cuff, limp palm, fingers
    pts = [(-.040, .066, .026, .010), (-.056, .068, .028, .012), (-.074, .058, .030, .013), (-.088, .038, .030, .010), (-.096, .014, .029, .007)]
    n = hi(16, 10); vs, ns, fs = [], [], []
    for i, (x, y, w, t) in enumerate(pts):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]; d = V((b[0] - a[0], b[1] - a[1], 0)).normalized(); up = V((-d.y, d.x, 0))
        for q in range(n): A = 2 * math.pi * q / n; e = up * math.sin(A) * t + V((0, 0, 1)) * math.cos(A) * w; vs.append(V((x, y, 0)) + e); ns.append(up * math.sin(A) / t + V((0, 0, 1)) * math.cos(A) / w)
    for i in range(len(pts) - 1): fs += [[i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q] for q in range(n)]
    emit(vs, ns, fs, 'NitrileBlue'); fz = (-.021, -.007, .007, .021)
    for j, z in enumerate(fz): l = (.046, .058, .055, .042)[j]; tube([(-.093, .026, z * .95), (-.1, .0, z * 1.05), (-.098, -l + .012, z * 1.12)], .0068, 'NitrileBlue', hi(8, 5), .02); lathe([(.0068, 0), (.004, -.005), (0, -.006)][::-1], 'NitrileBlue', -.098, -l + .013, z * 1.12, s=hi(6, 5), crease=.3)
    live('FenceMount', (.09, .06, 0))

def reject_lane():
    """Local x along the main belt's flow, +z = the lane, into the walking area."""
    obj('KickerCabinet', (0, .7, -.95))
    for x in (-.45, .45):
        for z in (-.75, -1.15): foot(x, z, .27, .025)
    box(1.1, .9, .6, ST, 0, .7, -.95, .012); box(1.14, .04, .64, SD, 0, 1.17, -.95, .01, skip='-y')
    for a, b in ((-.51, -.01), (.01, .51)):
        plate(-b, -a, .3, 1.1, .014, ST, '-z', (0, 0, -1.25), .006, .02, 2)
        with face('-z', (0, 0, -1.25)): 
            for y in (.45, .95): hinge((-b if a < 0 else -a) + 0, y, .006)
            latch(-.06 if a > 0 else .06, .7, .014)
    plate(-.5, .5, .3, 1.1, .012, ST, '+z', (0, 0, -.65), .006, .02, 2)
    for i in range(hi(7, 4)): box(.4, .014, .016, SD, 0, .5 + i * hi(.035, .06), -.636, .003, skip='-z')
    obj('KickerCylinder', (0, 1.28, -.34)); lathe([(.0, -.66), (.055, -.66), (.058, -.655), (.058, -.6), (.048, -.595), (.048, -.06), (.058, -.055), (.058, 0), (.018, 0)], AL, 0, 1.28, -.34, 'z', 14)
    for z in (-.72, -.92): box(.15, .09, .05, SD, 0, 1.215, z, .008, skip='-y')
    for z in (-.42, -.96): rod(.012, .03, SD, 0, 1.35, z, s=6)
    tube([(0, 1.36, -.42), (0, 1.42, -.42), (.09, 1.42, -.62), (.2, 1.19, -.8)], .008, 'HoseBlue', 5, .05); tube([(0, 1.36, -.96), (0, 1.42, -.96), (.12, 1.4, -.96), (.2, 1.19, -.92)], .008, 'HoseBlue', 5, .05)
    obj('Kicker', (0, 1.28, -.3), keep=True)
    box(.5, .18, .016, SD, 0, 1.25, -.304, .005); box(.48, .15, .012, 'WhitePlastic', 0, 1.25, -.292, .004); box(.1, .1, .02, SD, 0, 1.27, -.32, .005); rod(.016, .56, ST, 0, 1.28, -.61, 'z', 10); lathe([(.028, -.03), (.028, 0)], SD, 0, 1.28, -.33, 'z', 8)
    LL = 2.5; t = math.atan(.14 / LL); ax = ((1, 0, 0), (0, math.cos(t), math.sin(t)), (0, -math.sin(t), math.cos(t)))
    lane = lambda p: V((0, 1, .45)) + V(ax[0]) * p[0] + V(ax[1]) * p[1] + V(ax[2]) * p[2]
    with moved((0, 1, .45), ax):
        obj('LaneFrame', (0, 1, .45))
        for s in (-1, 1): box(.03, .12, LL, ST, s * .25, -.04, LL / 2, .008); box(.012, .014, LL, SD, s * .268, .012, LL / 2, .003)
        for z in line(.3, LL - .3, .63): rod(.012, .5, SD, 0, -.075, z, 'x', 6)
        if not k.HI:
            for n in range(25): lathe([(.012, -.232), (.025, -.22), (.025, .22), (.012, .232)], AL, 0, -.025, .05 + n * .1, 'x', 8)
        else:
            for n in range(25): obj(f'Roller_{n + 1:02d}', lane((0, -.025, .05 + n * .1))); lathe([(0, -.236), (.008, -.236), (.008, -.224), (.024, -.224), (.025, -.222), (.025, .222), (.024, .224), (.008, .224), (.008, .236), (0, .236)], AL, 0, -.025, .05 + n * .1, 'x', 12)
        obj('LaneGuard', (0, 1, .45))
        for s in (-1, 1):
            rod(.014, LL, AL, s * .27, .55, LL / 2, 'z', 8); 
            for z in (.03, LL / 3, 2 * LL / 3, LL - .03): box(.018, .56, .024, AL, s * .278, .27, z, .004)
        for z in (.0, LL): box(.58, .03, .03, AL, 0, .56, z, .006)
        obj('LaneGlass', keep=True)
        for s in (-1, 1): quad([(s * .268, .06, 0), (s * .268, .06, LL), (s * .268, .54, LL), (s * .268, .54, 0)], (s, 0, 0), 'CabinetGlass')
        quad([(-.27, .566, 0), (.27, .566, 0), (.27, .566, LL), (-.27, .566, LL)], (0, 1, 0), 'CabinetGlass')
        obj('Stopper', lane((0, .14, LL + .03))); box(.56, .32, .05, 'YellowPaint', 0, .14, LL + .03, .01); box(.4, .16, .012, RUB, 0, .16, LL - .0, .003)   # its face stays at LANE_STOP
        for x in (-.22, .22):
            for y in (.05, .24):
                with face('+z', (x, y, LL + .055)): bolt(0, 0, 0)
    live('EyePost_LaneA', (-.33, .927, .954)); live('EyePost_LaneB', (.33, .927, .954)); live('PhotoEye_LaneBacksUp', lane((-.33, .22, .5))); live('Reflector_LaneBacksUp', lane((.33, .22, .5)), math.pi); live('LaneFrame', (0, 1, .45)); live('LaneStop', lane((0, 0, 2.505)))
    obj('LaneLegs')
    for z, h in ((.6, .91), (2.8, .79)):
        for x in (-.22, .22): box(.045, h, .045, ST, x, h / 2, z, .007, skip='-y +y'); box(.1, .012, .1, SD, x, .006, z, .003, skip='-y'); bolt(x + .035, .012, z, '+y', .01); bolt(x - .035, .012, z, '+y', .01)
        box(.42, .035, .03, ST, 0, .35, z, .006)
    for x in (-.22, .22): box(.025, .025, 2.2, ST, x, .35, 1.7, .005)
    obj('BeltEyeMounts')
    for s, zu, top in ((-1, .334, 1.0745), (1, .305, 1.162)):                 # angles bolted to the belt frame: under the eye's foot plate, behind the reflector
        box(.05, .04, .006, ST, -.6, .99, s * .218, .0015); box(.05, .006, zu - .212, ST, -.6, .973, s * (zu + .218) / 2, .0015); box(.05, top - .97, .006, ST, -.6, (top + .97) / 2, s * zu, .0015)
    box(.05, .005, .03, ST, -.6, 1.0745, -.334, .0015)
    obj('StackLightPole', (.35, 1.19, -.95)); rod(.03, .8, RUB, .35, 1.59, -.95, s=8); flange(.06, .015, SD, .35, 1.198, -.95, s=10)
    live('StackLight', (.35, 2.0, -.95)); live('ControlBox', (-.62, 0, .62)); live('PanelLamp', (-.62, 1.64, .62)); live('PhotoEye_Belt', (-.6, 1.12, -.3), -math.pi / 2); live('Reflector_Belt', (-.6, 1.12, .29), math.pi / 2); live('KickPoint', (0, 1.02, 0)); live('CloseUpCamera', (-1.4, 2.4, 1.7))

def reject_tote():
    """The big square REJECTS tote: ribbed plastic walls on a pallet base. Local z along the reject lane."""
    R0, T = .665, .04; obj('ReclaimTote'); BP, BD = 'BluePlastic', 'BluePlasticDark'; y0, y1 = .12, 1.12
    box(2 * R0 - .02, .045, 2 * R0 - .02, BD, 0, .1375, 0, .008)
    for s, d in ((1, '+z'), (-1, '-z'), (1, '+x'), (-1, '-x')):
        U, W, D = (V(t) for t in k.DIR[d]); p = D * R0; h = R0 if 'z' in d else R0 - T
        with face(d, p):
            quad([(-R0, y0, -T), (R0, y0, -T), (R0, y1, -T), (-R0, y1, -T)], (0, 0, -1), BP); quad([(-R0 + .02, y0, -.012), (R0 - .02, y0, -.012), (R0 - .02, y1, -.012), (-R0 + .02, y1, -.012)], (0, 0, 1), BP)
            for u in (-.6, -.36, .36, .6): box(.05, .84, .018, BP, u, .6, -.006, .005, skip='-z')      # upright ribs, clear of the label
            for v in (.22, .5, .86): box(1.25, .04, .012, BP, 0, v, -.006, .004, skip='-z')
            box(.26, .05, .03, BD, 0, .97, -.004, .01, skip='-z')                                          # grip under the rim
            if 'x' in d:
                box(.64, .19, .008, BD, 0, .68, -.004, .003, skip='-z'); obj('RejectsLabel'); quad([(-.3, .605, .003), (.3, .605, .003), (.3, .755, .003), (-.3, .755, .003)], (0, 0, 1), 'RejectsLabel', [(0, 0), (1, 0), (1, 1), (0, 1)]); obj('ReclaimTote')
    for sx in (-1, 1):
        for sz in (-1, 1): box(.05, y1 - y0, .05, BP, sx * (R0 - .024), (y0 + y1) / 2, sz * (R0 - .024), .02, skip='-y +y')
    for s in (-1, 1):                                  # rolled rim
        box(2 * R0 + .07, .06, .07, BD, 0, y1, s * R0, .018); box(.068, .058, 2 * R0, BD, s * R0, y1, 0, .018, skip='-z +z')
        for t in (-1, 0, 1): box(.13, .118, .13, BD, s * (R0 - .08), .06, t * (R0 - .08), .015)
        box(.09, .03, 2 * R0 - .1, BD, s * (R0 - .08), .02, 0, .006, skip='-y')
    live('JugHeap', (0, .33, 0)); live('EmptyFrom', (0, 0, R0 + .55))

# ---------- mini-game close-ups, at the mini-games' own scale and places ----------
def closeup_slots():
    """mg-slots.js: 12 slots .46 m apart (jugs 1.15 x). One file for both machines: show HeadsLeakTester + SidePostsLeakTester or HeadsFiller + SidePostsFiller."""
    N, P = 12, .46; W = N * P; sx = lambda n: (n - 5.5) * P
    obj('SlotBed'); box(W + .5, .04, .6, ST, 0, -.02, -.05, .008); box(W + .5, .12, .02, SD, 0, -.08, .25, .005); box(W + .1, .35, .05, ST, 0, .175, -.26, .008)
    box(W + .1, .03, .012, RUB, 0, .3, -.231, .003)
    for n in range(N + 1):
        x = (n - 6) * P; box(.03, .27, .36, ST, x, .135, -.09, .006, skip='-y'); lathe([(.015, 0), (.015, .24), (.008, .252), (0, .254)], 'WhitePlastic', x, 0, .1, s=10)
        if k.HI: bolt(x, .27, -.18, '+y', .008); bolt(x, .27, 0, '+y', .008)
    obj('InfeedBelt'); quad([(-W / 2 - .25, .001, .955), (W / 2 + .25, .001, .955), (W / 2 + .25, .001, .255), (-W / 2 - .25, .001, .255)], (0, 1, 0), 'ChainBelt', [(0, 0), (20, 0), (20, 1), (0, 1)])
    box(W + .5, .06, .03, ST, 0, -.024, .975, .006); obj('PusherBar', (0, .07, 1.02), keep=True)
    with moved((0, .07, .99)): box(W, .14, .045, 'CloseUpYellow', 0, 0, .032, .01); box(W - .04, .08, .01, 'WhitePlastic', 0, 0, .005, .003); [box(.12, .1, .03, SD, x, 0, .06, .006) for x in (-1.9, 0, 1.9)]
    for nm, m in (('SidePostsLeakTester', 'LeakTesterBlue'), ('SidePostsFiller', 'FillerGreen')):   # the station's colour, shown with its heads
        obj(nm, (0, 0, -.02), keep=True)
        for s in (-1, 1): box(.14, 1.35, .13, m, s * (W / 2 + .25), .65, -.02, .012)
    obj('SidePostFeet')
    for s in (-1, 1):
        x = s * (W / 2 + .25); box(.2, .03, .2, SD, x, .0, -.02, .006); rod(.03, 1.3, AL, x, .66, .09, s=12)
    for nm, m in (('HeadsLeakTester', 'LeakTesterBlue'), ('HeadsFiller', 'FillerGreen')):
        obj(nm, (0, 1.3, -.02), keep=True); box(W + .6, .17, .24, m, 0, 1.305, -.02, .016); box(W + .3, .03, .26, ST, 0, 1.235, -.02, .008)
        for s in (-1, 1): box(.2, .22, .3, SD, s * (W / 2 + .25), 1.3, -.02, .015)
        for n in range(N):
            with moved((sx(n), 1.225 if nm == 'HeadsLeakTester' else 1.13, -.02), scale=1.15):
                if nm == 'HeadsLeakTester': test_head(lamp=False)
                else: fill_valve(); rod(.02, .09, AL, 0, .045, 0, s=10)
        if nm == 'HeadsFiller': box(W + .1, .06, .05, SD, 0, 1.2, -.27, .01); [box(.05, .05, .2, SD, x, 1.24, -.18, .006) for x in line(-W / 2, W / 2, W / 4)]
        else: rod(.016, W, 'HoseBlue', 0, 1.24, -.155, 'x', 6)
    obj('HeadLamp_01', (sx(0), 1.1, .13), keep=True, parent='HeadsLeakTester'); lathe([(.045, 0), (.041, .02), (.026, .038), (0, .045)], 'StatusLamp', sx(0), 1.1, .1, rot=k.FR, s=12, crease=.4)
    for n in range(1, 12): copy_of(f'HeadLamp_{n + 1:02d}', 'HeadLamp_01', (sx(n), 1.1, .13), 'HeadsLeakTester')
    obj('HeadsLeakTester', keep=True)
    for n in range(N): rod(.054, .07, 'BlackPaint', sx(n), 1.1, .07, 'z', 12)
    for n in range(N): live(f'Slot_{n + 1:02d}', (sx(n), 0, 0))

def closeup_visual():
    obj('LightPanel'); quad([(-2.8, -.4, -.88), (2.8, -.4, -.88), (2.8, 2.0, -.88), (-2.8, 2.0, -.88)], (0, 0, 1), 'CloseUpLightPanel')
    obj('Frame'); loops([(-3, 3, -.55, 2.15, -.95), (-3, 3, -.55, 2.15, -.765), (-2.985, 2.985, -.535, 2.135, -.75), (-2.815, 2.815, -.365, 1.965, -.75), (-2.8, 2.8, -.35, 1.95, -.765), (-2.8, 2.8, -.35, 1.95, -.9)], '+z', (0, 0, 0), 'CloseUpYellow')
    ring(-2.8, 2.8, -.35, 1.95, .03, .02, RUB, '+z', (0, 0, -.88), r=.01, n=1, b=.004)
    for x in line(-2.88, 2.88, hi(.48, .96)):
        for y in (-.45, 2.05): bolt(x, y, -.75, r=.022, h=.016)
    for y in (.2, .8, 1.4):
        for x in (-2.9, 2.9): bolt(x, y, -.75, r=.022, h=.016)
    obj('Belt'); quad([(-3, 0, .37), (3, 0, .37), (3, 0, -.4), (-3, 0, -.4)], (0, 1, 0), 'ChainBelt', [(0, 0), (12, 0), (12, 1), (0, 1)])
    box(6, .08, .03, ST, 0, -.044, .385, .006); obj('BackRail')
    for y in (.045, .1): rod(.014, 6, AL, 0, y, -.42, 'x', 10)
    box(6, .1, .03, ST, 0, -.03, -.425, .006)
    for x in line(-2.6, 2.6, 1.3): box(.04, .15, .02, SD, x, .045, -.445, .004)
    for n, x in enumerate((-.75, 0, .75)): live(f'Bottle_{n + 1}', (x, 0, 0))

def closeup_reject():
    """mg-reject.js: the lane is span = max(3, jugs * .46 + .8) long. Stretch parts are 1 m long, scale.x = their length; end parts slide to the ends."""
    for nm, org in (('LaneBelt_1m', (0, 0, 0)), ('MainBelt_1m', (0, 0, -1.1))):
        obj(nm, org, keep=True); z = org[2]; quad([(-.5, 0, z + .28), (.5, 0, z + .28), (.5, 0, z - .28), (-.5, 0, z - .28)], (0, 1, 0), 'ChainBelt', [(0, 0), (3, 0), (3, 1), (0, 1)])
        for s in (-1, 1): box(1, .06, .02, ST, 0, -.032, z + s * .29, .004, skip='-x +x')
    obj('DeadPlate_1m', (0, 0, -.55), keep=True); box(1, .03, .5, SD, 0, -.016, -.55, .006, skip='-x +x')
    obj('FrontRail_1m', (0, 0, .33), keep=True); box(1, .1, .022, ST, 0, .085, .33, .005, skip='-x +x'); rod(.014, 1, AL, 0, .14, .33, 'x', 10, cap=False); box(1, .05, .04, SD, 0, .015, .33, .006, skip='-x +x')
    obj('EndStop', (0, 0, 0), keep=True); box(.05, .3, .6, ST, 0, .15, 0, .01); box(.014, .2, .5, RUB, -.03, .17, 0, .004); [box(.1, .12, .02, SD, .06, .06, z, .004) for z in (-.2, .2)]
    obj('KickerBox', (0, .35, -.55), keep=True); box(.5, .7, .4, 'RejectRed', 0, .35, -.55, .018); plate(-.2, .2, -.28, .28, .012, 'RejectRed', '+z', (0, .35, -.35), .006, .02, 2); lathe([(.05, 0), (.05, .1), (.02, .1), (.02, .2), (.045, .2), (.045, .225), (0, .225)], AL, .25, .45, -.55, 'x', 12)
    with face('+z', (0, .35, -.338)): latch(.15, 0, 0); hinge(-.206, .18, -.006); hinge(-.206, -.18, -.006)
    obj('PushBackBar_1m', (0, .3, .39), keep=True); box(1, .24, .035, 'CloseUpYellow', 0, .3, .395, .008, skip='-x +x'); box(1, .14, .012, 'WhitePlastic', 0, .3, .372, .003, skip='-x +x'); box(1, .05, .03, SD, 0, .3, .425, .005, skip='-x +x')
    obj('CapTray', (0, 0, .6), keep=True); w, d, h, t = .5, .35, .12, .012; CB = 'Cardboard'
    box(w, t, d, CB, 0, t / 2, .6, .002)
    for s in (-1, 1): box(w, h, t, CB, 0, h / 2, .6 + s * (d / 2 - t / 2), .002); box(t, h, d - 2 * t, CB, s * (w / 2 - t / 2), h / 2, .6, .002)
    for s in (-1, 1): box(w, .01, .07, CB, 0, h - .02, .6 + s * (d / 2 + .028), .002, Matrix.Rotation(s * .7, 3, 'X'))
    for n in range(6): live(f'Cap_{n + 1}', (-.15 + (n % 3) * .15, .035, .53 + (n // 3) * .14), (n % 3 - 1) * .3)

def pipe_run(a, b, r, liquid, name, caps=True):
    a, b = V(a), V(b); d = b - a; q = V((0, 1, 0)).rotation_difference(d).to_matrix(); L = d.length
    obj('GlassPipes', keep=True); lathe([(r, 0), (r, L)], 'GlassTube', *a, rot=q, s=18)
    obj(name, a, keep=True); OBJ[name].rot = q; lathe([(0, 0), (r * .72, 0), (r * .72, L), (0, L)], liquid, *a, rot=q, s=12)
    obj('PipeClamps')
    for h in (0, L): lathe([(r + .003, h - .02), (r + .026, h - .014), (r + .026, h + .014), (r + .003, h + .02)], ST, *a, rot=q, s=18)
def closeup_dose():
    """mg-dose.js: feed from the top, a tee, two glass branches down to two open tubs."""
    SP, XS, ELB = 1.85, 1.15, 1.15
    obj('FloorPlate'); box(4.4, .06, 1.6, 'DarkFloorPlate', 0, -.03, 0, .01)
    obj('BackFrame')
    for x in (-1.9, 1.9): box(.12, 3.25, .12, SD, x, 1.625, -.7, .012); box(.26, .02, .26, SD, x, .01, -.7, .004, skip='-y'); [bolt(x + a, .02, -.7 + b, '+y', .016) for a in (-.1, .1) for b in (-.1, .1)]
    box(3.92, .1, .12, SD, 0, 3.25, -.7, .012); box(3.7, .06, .06, SD, 0, 1.7, -.7, .01); [box(.05, .05, .52, SD, x, y, -.4, .008) for x, y in ((0, 3.12),)]
    rod(.018, .6, ST, 0, SP, -.4, 'z', 8)
    obj('Tee', (0, SP, 0)); rod(.09, .4, ST, 0, 3.1, 0, s=18); flange(.13, .03, ST, 0, 2.92, 0, s=18); rod(.12, .05, SD, 0, 3.12, 0, s=16)
    lathe([(0, -.125)] + [(.125 * math.cos(a), .125 * math.sin(a)) for a in (math.pi * (i / 10 - .5) for i in range(1, 10))] + [(0, .125)], ST, 0, SP, 0, s=20)
    pipe_run((0, 2.9, 0), (0, SP, 0), .07, 'FeedLiquid', 'FeedLiquid')
    for s, nm in ((-1, 'ChemicalWash'), (1, 'ChemicalRinse')):
        x = s * XS; LQ = nm + 'Liquid'; pipe_run((0, SP, 0), (x, ELB, 0), .07, LQ, f'BranchLiquid_{nm}'); pipe_run((x, ELB, 0), (x, .67, 0), .07, LQ, f'DropLiquid_{nm}')
        obj(f'TubBase_{nm}', (x, 0, 0)); lathe([(0, .0), (.5, 0), (.5, .02), (.47, .03), (.0, .03)], SD, x, 0, 0, s=28)
        obj(f'Tub_{nm}', (x, 0, 0), keep=True); lathe([(.46, .02), (.5, .7)], 'ClearTub', x, 0, 0, s=28)
        obj(f'TubHoops_{nm}', (x, 0, 0)); 
        for y in (.2, .46): r = .46 + .04 * (y - .02) / .68; lathe([(r, y - .012), (r + .014, y - .01), (r + .014, y + .01), (r, y + .012)], ST, x, 0, 0, s=28)
        obj(f'TubLiquid_{nm}', (x, .02, 0), keep=True); lathe([(0, 0), (.448, 0), (.468, 1), (0, 1)], LQ, x, .02, 0, s=24)
        obj(f'TubLevelRing_{nm}', (x, .7, 0), keep=True)
        with moved((x, .7, 0)): torus(.51, .03, 0, 'StatusLamp', 32)
        mid = (V((0, SP, 0)) + V((x, ELB, 0))) / 2; d = (V((x, ELB, 0)) - V((0, SP, 0))).normalized(); q = V((0, 1, 0)).rotation_difference(d).to_matrix()
        obj(f'BranchLamp_{nm}', mid, keep=True); lathe([(0, .0), (.08, 0), (.074, .03), (.046, .064), (0, .08)], 'StatusLamp', mid.x, mid.y + .2, .1, rot=k.FR, s=16, crease=.4)
        with moved(mid, tuple(q.transposed())): torus(.12, .02, 0, 'StatusLamp', 20)
        obj('LampBrackets'); rod(.092, .05, 'BlackPaint', mid.x, mid.y + .2, .075, 'z', 16); box(.03, .16, .02, SD, mid.x, mid.y + .1, .06, .004)
        live(f'Label_{nm}', (x, 2.35, 0)); live(f'ClickArea_{nm}', (s * .925, .975, 0))
    obj('ButtonMount', (0, SP, .66)); rod(.045, .56, ST, 0, SP, .36, 'z', 12); lathe([(.19, 0), (.2, .008), (.2, .05), (.19, .06), (0, .06)], 'BlackPaint', 0, SP, .63, 'z', 24) if False else lathe([(0, 0), (.19, 0), (.2, .008), (.2, .05), (.19, .06), (.178, .06)], 'BlackPaint', 0, SP, .63, rot=k.FR, s=24)
    lathe([(.178, .05), (.178, .068), (.172, .072)], ST, 0, SP, .63, rot=k.FR, s=24)
    obj('DoseBothButton', (0, SP, .69), keep=True); lathe([(.17, -.02)] + [(.17 * math.cos(a), .15 * math.sin(a)) for a in (math.pi / 2 * i / 6 for i in range(0, 6))] + [(0, .15)], 'DoseButtonGreen', 0, SP, .69, rot=k.FR, s=24)
    live('Label_DoseBoth', (0, 1.13, .75))

MODELS = [('leak-tester', 'LeakTester', lambda: slots(False)), ('filler', 'Filler', lambda: slots(True)), ('visual-window', 'VisualWindow', visual_window), ('inspector-stool', 'InspectorStool', stool),
          ('glove-box', 'GloveBoxHolder', glove_box), ('reject-lane', 'RejectLane', reject_lane), ('reject-tote', 'RejectTote', reject_tote),
          ('closeup-slots', 'CloseUpSlots', closeup_slots), ('closeup-visual', 'CloseUpVisual', closeup_visual), ('closeup-reject', 'CloseUpReject', closeup_reject), ('closeup-dose', 'CloseUpDose', closeup_dose)]
if __name__ == '__main__':
    want = [a for a in sys.argv[1:] if not a.startswith('-')]
    if '--hi' in sys.argv:
        fresh(True); x = 0
        for f, nm, fn in MODELS:
            if want and f not in want: continue
            start(nm); fn(); w = max(abs(b.v[i].x) for b in OBJ.values() for i in range(len(b.v))) + .6; x += w; finish((x, 0, 0)); x += w
        save_blend(os.path.join(k.HERE, 'cabinets-source.blend'))
    else:
        p = os.path.join(k.HERE, 'sizes.json'); info = json.load(open(p)) if os.path.exists(p) else {}
        for f, nm, fn in MODELS:
            if want and f not in want: continue
            fresh(False); start(nm); fn(); c, o, i = finish(); save_glb(c, os.path.join(k.HERE, f + '.glb')); info[f] = i
        json.dump(info, open(p, 'w'), indent=1)
