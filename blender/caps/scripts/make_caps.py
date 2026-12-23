# Decapper, sniffer, capper, cap hopper, overhead cap conveyor, cap pallet and boxes, scrap-cap bin.
#   python make_caps.py          -> one .glb per model next to this folder (browser)
#   python make_caps.py --hi     -> caps-source.blend (high detail, separate parts, for Unreal)
#   add names to build only some:  python make_caps.py decapper capper
# Built the way the game's own layout stands them: x, z = the station's own frame, belt along z. Mirror where the layout mirrors.
from partkit import *
import random, json
from cap_shape import cap as cap_shape, finish as cap_weld     # THE cap: one shape, four detail levels
pi = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = 'METRIC'
ONLY = [a for a in sys.argv[1:] if not a.startswith('-')]
MODELS = []
def model(f): MODELS.append(f); return f
GREY, YEL, BLK, ALU, WHT = 'PaintedSteelGrey', 'YellowPaint', 'BlackPaint', 'AluminiumBrushed', 'CapPlasticWhite'

# ---------- shared pieces ----------
def frame4(a, b, v0, v1, w, t, z, mat=ST):
    """A door frame of four bars, centred on depth z."""
    for y in (v0 + w / 2, v1 - w / 2): box(b - a, w, t, mat, (a + b) / 2, y, z, .004)
    for x in (a + w / 2, b - w / 2): box(w, v1 - v0 - 2 * w, t, mat, x, (v0 + v1) / 2, z, .004, skip='-y +y')
def pane(a, b, v0, v1, z):
    k = CUR[0]; obj('WindowGlass', keep=True); quad([(a, v0, z), (b, v0, z), (b, v1, z), (a, v1, z)], (0, 0, 1), 'WindowGlass'); CUR[0] = k
def glass_door(nm, a, b, v0, v1, z, handle=1):
    obj(nm, ((a + b) / 2, (v0 + v1) / 2, z))
    frame4(a, b, v0, v1, .045, .028, z); pane(a + .04, b - .04, v0 + .04, v1 - .04, z)
    if HI: frame4(a + .043, b - .043, v0 + .043, v1 - .043, .012, .02, z, RUB)
    if handle:
        hx = b - .022 if handle > 0 else a + .022; ym = (v0 + v1) / 2
        with frame(hx, ym, z + .014, 0, Matrix.Translation((hx, ym, z + .014)) @ Matrix.Rotation(pi / 2, 4, 'Z')): dhandle(0, 0, 0, .22)
        for y in (v0 + .16, v1 - .16): hinge(a + .01 if handle > 0 else b - .01, y, z + .012)
def louvres(x, y, z, w, h, n):
    n = n * 2 if HI else n
    for i in range(n): box(w, .016, .02, SD, x, y - h / 2 + h * (i + .5) / n, z, .004, Matrix.Rotation(.5, 3, 'X'), skip='-z')
def cabinet(hw, hl, y1, y2, chute=False):
    """The glass machine cabinet (machines.js cabinet()): feet, steel base .45-.95, posts and glass doors to y1, header y1-y2."""
    obj('Feet')
    for x in (-1, 1):
        for z in (-1, 0, 1):
            px, pz = x * (hw - .1), z * (hl - .12)
            lathe([(.06, 0), (.06, .018), (.022, .032), (.022, .09), (.036, .09), (.036, .455)] if HI else [(.06, 0), (.056, .02), (.022, .035), (.022, .1), (.036, .1), (.036, .455)], SD, px, 0, pz, s=10)
    obj('Base', (0, .45, 0)); box(hw * 2, .5, hl * 2, ST, 0, .7, 0, .012)
    for s in (-1, 1): box(.05, .05, hl * 2 - .24, SD, s * (hw - .1), .3, 0, .006, skip='-z +z')
    obj('Header', (0, y1, 0)); box(hw * 2 + .04, y2 - y1, hl * 2 + .04, ST, 0, (y1 + y2) / 2, 0, .016)
    obj('Roof', (0, y2, 0)); box(hw * 2 - .3, .05, hl * 2 - .3, SD, 0, y2 + .025, 0, .01, skip='-y')
    for x in line(-hw + .2, hw - .2, .4) if HI else ():
        for s in (-1, 1): bolt(x, y2 + .05, s * (hl - .2), '+y')
    for sx in (1, -1):                                 # the two long sides (belt runs along z)
        with frame(ry=sx * pi / 2):
            W, D = hl, hw; n = 'Right' if sx > 0 else 'Left'; slot = chute and sx > 0
            xs = [-W + .03, -.72 if slot else -W / 3, .72 if slot else W / 3, W - .03]
            obj('Posts')
            for x in xs: box(.06, y1 - .95, .06, ST, x, (y1 + .95) / 2, D - .03, .008, skip='-y +y')
            for k in range(3):
                a, b = xs[k] + .034, xs[k + 1] - .034
                obj(f'BaseDoor_{n}_{k + 1}', ((a + b) / 2, .7, D))
                plate(a, b, .49, .91, .014, ST, '+z', (0, 0, D), .005, .02, 2)
                if k == 1: louvres((a + b) / 2, .7, D + .018, min(.6, b - a - .2), .2, 6)
                for x in (a + .12, b - .12): hinge(x, .478, D + .004, 'x', .1)
                latch((a + b) / 2, .87, D + .014)
                if slot and k == 1:                    # middle bay: a steel panel with the cap slot, glass above it
                    obj('ChutePanel', (0, 1.25, D)); box(b - a + .06, .17, .03, ST, 0, 1.035, D - .03, .005); frame4(a - .02, b + .02, 1.12, 1.55, .05, .05, D - .025, SD)
                    glass_door(f'GlassPanel_{n}_{k + 1}', a, b, 1.56, y1 - .01, D - .03, 0)
                else: glass_door(f'GlassDoor_{n}_{k + 1}', a, b, .965, y1 - .01, D - .03, 1 if k < 2 else -1)
            obj(f'HeaderPanels_{n}', (0, y1, D))
            for k in range(3): a, b = (-W + 2 * W * k / 3 + .04, -W + 2 * W * (k + 1) / 3 - .04); plate(a, b, y1 + .07, y2 - .06, .012, ST, '+z', (0, 0, D + .02), .005, .02, 2); [bolt(x, y, D + .032, r=.01) for x in (a + .05, b - .05) for y in ((y1 + .12, y2 - .11) if HI else (y2 - .11,))]
            box(2 * W - .1, .03, .025, SD, 0, y1 + .02, D + .03, .005, skip='-z')
    for sz in (1, -1):                                 # the two ends, with the doorway the bottles run through
        with frame(ry=0 if sz > 0 else pi):
            D, n = hl, 'Outfeed' if sz < 0 else 'Infeed'
            obj(f'EndGlass_{n}')
            for s in (-1, 1): a, b = sorted((s * .345, s * (hw - .065))); glass_door(f'EndGlass_{n}', a, b, .965, 1.735, D - .03, 0)
            glass_door(f'EndGlass_{n}', -hw + .065, hw - .065, 1.76, y1 - .01, D - .03, 0)
            obj(f'Doorway_{n}', (0, 1.35, D))
            for s in (-1, 1): box(.05, .8, .075, SD, s * .317, 1.355, D - .025, .008, skip='-y')
            box(.7, .05, .075, SD, 0, 1.752, D - .025, .008)
            obj(f'BasePlate_{n}', (0, .7, D)); plate(-hw + .08, hw - .08, .49, .91, .012, ST, '+z', (0, 0, D), .005, .02, 2)
            for x in line(-hw + .14, hw - .14, .45): [bolt(x, y, D + .012, r=.011) for y in ((.53, .87) if HI else (.87,))]
            obj(f'HeaderEnd_{n}', (0, y1, D)); plate(-hw + .06, hw - .06, y1 + .07, y2 - .06, .012, ST, '+z', (0, 0, D + .02), .005, .02, 2)
def lamp_pole(x, y, z, top):
    obj('StackLightPole', (x, y, z)); rod(.03, top - y, 'BlackRubber', x, (y + top) / 2, z, s=8); flange(.06, .02, SD, x, y + .01, z, s=10)
# ---------- the claw: used in the decapper and, 1.5 times the size, in its close-up ----------
def claw(name, at, parent=None, rod_up=.45):
    """Pivot = the height its three fingers turn at. Each finger turns about its own z: +.45 rad = open, 0 = closed on the cap."""
    obj(name, at, True, parent, local=True)
    lathe([(.022, .06), (.022, rod_up)], ST, 0, 0, 0, s=12)
    lathe([(.03, .16), (.052, .155), (.06, .147), (.06, .045), (.054, .035), (0, .035)] if HI else [(.022, .16), (.056, .152), (.06, .142), (.06, .035)], ALU, 0, 0, 0, s=16)
    lathe([(.0615, .105), (.0615, .095)] if not HI else [(.06, .108), (.063, .106), (.063, .094), (.06, .092)], BLK, 0, 0, 0, s=16)
    lathe([(0, .04), (.07, .04), (.078, .033), (.078, .005), (.072, -.004), (.034, -.006), (.034, -.0275), (0, -.0275)], SD, 0, 0, 0, s=18 if HI else 12)     # finger plate and the soft pusher in its middle
    tube([(0, .09, -.055), (0, .09, -.088), (0, .152, -.088), (0, .152, -.02)], .006, 'BlackRubber', 5, .02)                              # air line
    if HI:
        for k in range(6): a = k * pi / 3 + .5; bolt(.055 * math.cos(a), .04, .055 * math.sin(a), '+y', .006, .005)
    for f in range(3):
        a = f * 2.094
        obj(name, at, True, parent, local=True)
        with frame(math.cos(a) * .05, 0, math.sin(a) * .05, -a):
            for s in (-1, 1): box(.03, .034, .008, SD, .012, .004, s * .019, .002)                                                   # clevis
        obj(f'{name}_Finger{f + 1}', V(at) + V((math.cos(a) * .05, 0, math.sin(a) * .05)), True, name, ry=-a, local=True)
        q = [(-.004, .012), (.022, .012), (.027, -.012), (.024, -.082), (.014, -.096), (.0015, -.096), (.0015, -.089), (.011, -.084), (.012, -.03), (-.004, -.008)]   # the jaw's side view
        w = .0135; n = len(q)
        emit([(x, y, w) for x, y in q] + [(x, y, -w) for x, y in q], [(0, 0, 1)] * n + [(0, 0, -1)] * n, [[0, 1, 2, 9], [2, 3, 8, 9], [3, 4, 7, 8], [4, 5, 6, 7], [10, 11, 12, 19], [12, 13, 18, 19], [13, 14, 17, 18], [14, 15, 16, 17]], SD)
        for i in range(n):
            (x0, y0), (x1, y1) = q[i], q[(i + 1) % n]; nn = (-(y1 - y0), x1 - x0, 0); emit([(x0, y0, w), (x1, y1, w), (x1, y1, -w), (x0, y0, -w)], [nn] * 4, [[0, 1, 2, 3]], SD)
        box(.006, .045, .024, 'BlackRubber', .0095, -.055, 0, .0015)                                                                     # rubber grip pad
        rod(.006, .05, SD, .004, .002, 0, 'z', 8, b=.001)
ZS = (-.4, 0, .4)                                      # the three stops: front (downstream), middle, back

@model
def decapper():
    hw, hl, y1, y2, DN = 1.1, 1.7, 2.3, 2.75, .28
    cabinet(hw, hl, y1, y2, chute=True)
    obj('CarriageRails', (0, 2.24, 0))
    for z in (-1.45, 1.45):
        box(2.0, .05, .08, SD, 0, 2.275, z, .006); lathe([(.018, -1.0), (.018, 1.0)], ST, 0, 2.235, z, 'x', 10)
        for x in (-.95, .95): box(.05, .07, .07, GREY, x, 2.24, z, .008)
    obj('Carriage', (0, 2.2, 0), True)
    box(.12, .1, 2.8, ALU, 0, 2.2, 0, .008)
    for s in (-1, 1):
        box(.02, .03, 2.8, BLK, s * .062, 2.2, 0, .002)
        box(.2, .075, .16, SD, 0, 2.235, s * 1.45, .01)
    for z in ZS:
        lathe([(.0, 2.13), (.04, 2.13), (.046, 2.137), (.046, 2.265), (.04, 2.272), (.022, 2.272)] if HI else [(.022, 2.13), (.044, 2.132), (.046, 2.265), (.022, 2.272)], ST, .0, 0, z, s=14)
        box(.17, .115, .1, SD, 0, 2.2, z, .01); rod(.007, .03, 'RedHandle', .09, 2.22, z + .03, 'x', 6)
    for i, z in enumerate(ZS): claw(f'Claw{i + 1}', (0, 1.98, z), 'Carriage')
    obj('CarriageDrive', (0, 2.285, .75)); box(2.0, .04, .05, ALU, 0, 2.285, .75, .004); box(.12, .05, .07, 'PaintedSteelGrey', -.95, 2.28, .84, .006)
    obj('Carriage', keep=True); box(.12, .02, .1, SD, 0, 2.256, .75, .003)
    # stop pin: drops in front of the first bottle
    obj('StopPinCylinder', (-.12, 1.72, -.6))
    lathe([(.012, 1.72), (.026, 1.722), (.03, 1.73), (.03, 2.3)], ST, -.12, 0, -.6, s=12); box(.09, .05, .09, SD, -.12, 2.27, -.6, .006)
    obj('StopPin', (-.12, 1.25, -.6), True)
    lathe([(0, 1.1), (.018, 1.103), (.021, 1.11), (.021, 1.395), (.011, 1.4), (.011, 2.0)], ST, -.12, 0, -.6, s=12)
    # the chute: from under where the claws let go, out through the slot, over the three bins
    xA, yA, xB, yB = .45, 1.6, 1.65, 1.08; L = math.hypot(xB - xA, yB - yA); ang = math.atan2(yB - yA, xB - xA); zw = 1.3
    obj('CapChute', ((xA + xB) / 2, (yA + yB) / 2, 0))
    with frame(m=Matrix.Translation(((xA + xB) / 2, (yA + yB) / 2, 0)) @ Matrix.Rotation(ang, 4, 'Z')):
        box(L, .012, zw, ST, 0, 0, 0, .003)
        for s in (-1, 1): box(L, .11, .012, ST, 0, .05, s * (zw / 2 - .006), .003); lathe([(.011, -L / 2), (.011, L / 2)], ST, 0, .108, s * (zw / 2 - .006), 'x', 8)
        for z in (-.2, .2): box(L - .12, .045, .012, ST, .05, .027, z, .003)      # guides that split it into three lanes
        for x in (-.35, .02) : box(.04, .05, zw - .02, SD, x, -.031, 0, .005)
    obj('ChuteBrackets')
    for z in (-.55, .55): box(.05, .42, .05, SD, .62, 1.16 + .11, z, .006); tube([(1.1, .9, z), (1.4, .93, z), (1.52, 1.09, z)], .014, SD, 6, .05)
    obj('ControlConduit'); tube([(1.3, 1.9, -1.5), (1.3, 2.5, -1.5), (1.1, 2.5, -1.5)], .02, SD, 8, .08)
    lamp_pole(-.9, 2.75, 1.5, 3.0)
    E = {'LIVE_StackLight': (-.9, 2.8, 1.5), 'LIVE_StatusLamp': (1.47, 1.84, -1.4, pi / 2), 'PLACE_Panel': (1.1, 0, -1.4, pi / 2), 'LIVE_NameTag': (0, 4.2, 0)}
    for i, z in enumerate(ZS):
        E[f'PLACE_PhotoEye{i + 1}'] = (-.29, 1.12, z); E[f'PLACE_Reflector{i + 1}'] = (.27, 1.12, z, pi); E[f'PLACE_ScrapCapBin{i + 1}'] = (1.82, 0, z); E[f'PLACE_JugStop{i + 1}'] = (0, 1.03, z); E[f'PLACE_CapInClaw{i + 1}'] = (0, 1.93, z)
        E[f'PATH_CapDrop{i + 1}'] = (.62, 1.9, z); E[f'PATH_CapChuteEnd{i + 1}'] = (1.65, 1.14, z)
    return E

@model
def decapper_closeup():
    """mg-decap.js: the claws' gantry over three jugs drawn 1.5 times life size. The claws are the machine's own, 1.5x."""
    JOIN[0] = 'Closeup_Body'; BL = 'PaintedSteelLightBlue'
    obj('BeltBed'); box(6.4, .05, .7, 'ConveyorBeltRubber', 1.1, -.025, 0, .006)
    for i in range(43 if HI else 0): box(.004, .003, .68, BLK, -2.0 + i * .148, .0005, 0, 0)
    for z in (-.38, .38):
        box(6.4, .12, .04, ST, 1.1, .06, z, .008); box(6.4, .02, .05, BLK, 1.1, .127, z, .005)
        for x in line(-1.9, 4.1, 1.0): bolt(x, .05, z + math.copysign(.02, z), '+z' if z > 0 else '-z', .018, .014)
    obj('Gantry')
    for s in (-1, 1):
        x = s * 1.75; box(.18, 2.28, .18, BL, x, 1.16, -.45, .016, skip='-y'); box(.34, .035, .34, BL, x, .0175, -.45, .01)
        for a in (-.12, .12):
            for b in (-.12, .12): bolt(x + a, .035, -.45 + b, '+y', .022, .018)
        with frame(x, 2.1, -.45): emit([(-s * .09, .14, .07), (-s * .09, -.2, .07), (-s * .4, .14, .07), (-s * .09, .14, -.07), (-s * .09, -.2, -.07), (-s * .4, .14, -.07)], [(0, 0, 1)] * 3 + [(0, 0, -1)] * 3, [[0, 1, 2], [3, 4, 5]], BL); quad([(-s * .09, -.2, .07), (-s * .4, .14, .07), (-s * .4, .14, -.07), (-s * .09, -.2, -.07)], (-s * .34, -.31, 0), BL)
    box(3.7, .22, .3, BL, 0, 2.35, -.45, .018); box(3.3, .03, .012, SD, 0, 2.35, -.295, .004)
    for i in (-1, 0, 1):                               # an arm out to each claw, with its lift cylinder
        x = i * .95; box(.2, .1, .52, SD, x, 2.51, -.24, .012); box(.24, .24, .06, SD, x, 2.4, -.275, .01)
        lathe([(.045, 2.36), (.062, 2.365), (.066, 2.38), (.066, 3.3), (.055, 3.32), (0, 3.32)], ST, x, 0, 0, s=18); lathe([(.034, 2.352), (.05, 2.352), (.05, 2.365)], BLK, x, 0, 0, s=14)
        for sx in (-1, 1): bolt(x + sx * .08, 2.47, -.245, r=.016)
    for i in (-1, 0, 1):
        x = i * .95; n = f'Claw{i + 2}'
        k = len(OBJ); claw(n, (x, 1.81, 0), None, .98)
    for nme, b in OBJ.items():                         # scale the claws up about their own pivots
        if nme.startswith('Claw'):
            b.v = [p * 1.5 for p in b.v]
            if '_Finger' in nme: c0 = OBJ[nme.split('_')[0]].org; b.org = c0 + (b.org - c0) * 1.5
    obj('ScrapTote', (-2.35, 0, .2), True)
    tote(.6, .5, .6, 'BinPlasticRed', -2.35, 0, .2)
    return {'PLACE_Jug1': (-.95, 0, 0), 'PLACE_Jug2': (0, 0, 0), 'PLACE_Jug3': (.95, 0, 0), 'PLACE_Camera': (0, 1.75, 3.3)}
def tote(w, h, d, mat, x, y, z, t=.02):
    """An open box with a rolled rim and pressed ribs."""
    a, c = w / 2, d / 2; k = .02; r = .035
    loops([(-a + k + .02, a - k - .02, -c + k + .02, c - k - .02, .005), (-a + k, a - k, -c + k, c - k, .02), (-a + k, a - k, -c + k, c - k, h - .05), (-a, a, -c, c, h - .045), (-a, a, -c, c, h - .006), (-a + .005, a - .005, -c + .005, c - .005, h), (-a + k + t - .005, a - k - t + .005, -c + k + t - .005, c - k - t + .005, h),
           (-a + k + t, a - k - t, -c + k + t, c - k - t, h - .008), (-a + k + t, a - k - t, -c + k + t, c - k - t, .03)], '+y', (x, y, z), mat, r, 3 if HI else 2, cap=True)
    for s in (-1, 1):
        for u in line(-a + .13, a - .13, .17): box(.05, h - .12, .012, mat, x + u, y + h / 2 - .02, z + s * (c - k + .004), .005, skip='+z' if s < 0 else '-z')
        for u in line(-c + .13, c - .13, .17): box(.012, h - .12, .05, mat, x + s * (a - k + .004), y + h / 2 - .02, z + u, .005, skip='+x' if s < 0 else '-x')

@model
def scrap_cap_bin():
    """One slim yellow bin (.55 x .9 x .38). Three stand in a row, .4 m apart."""
    JOIN[0] = 'ScrapCapBin_Body'; Y = 'BinPlasticYellow'; a, c, h = .275, .19, .9
    obj('BinShell')
    loops([(-a + .045, a - .045, -c + .035, c - .035, .055), (-a + .025, a - .025, -c + .02, c - .02, .08), (-a + .013, a - .013, -c + .011, c - .011, h - .07), (-a, a, -c, c, h - .06), (-a, a, -c, c, h - .012), (-a + .008, a - .008, -c + .008, c - .008, h), (-a + .024, a - .024, -c + .022, c - .022, h),
           (-a + .03, a - .03, -c + .028, c - .028, h - .008), (-a + .045, a - .045, -c + .037, c - .037, .08)], '+y', (0, 0, 0), Y, .05, 4 if HI else 2, cap=True)
    for s in (-1, 1):                                  # pressed panel and a grip on both narrow ends, ribs on the long sides
        with frame(ry=s * pi / 2):
            obj('BinGrip'); box(.2, .03, .035, Y, 0, .76, a + .003, .008, skip='-z')
            for x in (-.085, .085): box(.03, .05, .035, Y, x, .745, a + .003, .008, skip='-z')
        with frame(ry=0 if s > 0 else pi):
            obj('BinRibs')
            for x in (-.14, 0, .14): box(.05, .6, .016, Y, x, .46, c - .014, .006, skip='-z', rot=Matrix.Rotation(.0115, 3, 'X'))
    obj('CapSymbol')                                   # a plain cap picture on the walkway end
    with frame(ry=pi / 2): plate(-.075, .075, .5, .64, .004, 'LabelWhite', '+z', (0, 0, a - .0165), .001, .012, 3); lathe([(.034, 0), (.034, .002), (0, .002)], BLK, 0, .57, a - .012, rot=FR, s=18); lathe([(.026, 0), (.026, .002), (0, .002)], 'LabelWhite', 0, .57, a - .0105, rot=FR, s=18)
    obj('Casters')
    for x in (-.2, .2):
        for z in (-.13, .13): rod(.03, .022, BLK, x, .03, z, 'z', 12 if HI else 8); box(.03, .03, .034, GREY, x, .05, z, .004, skip='+y')
    heap('CapHeap', (0, .06, 0), HEAPS['scrap'], 1.4, [(.236, .154, -.1), (.24, .16, .30)], torn=(0,), round_=16); fill_block('CapHeapFill', (0, .06, 0), .235, .15)
    return {'PLACE_CapLanding': (0, .55, 0)}
def draw_cap(level, inside=True, peel=False, m=Matrix.Identity(4)):
    """The cap, middle at the origin, tab toward +z."""
    W, G, C = cap_shape(level, inside, peel); key, vs, ns, fs, q = {}, [], [], [], 0
    for f in G:
        g = []
        for i in f:
            n = C[q]; q += 1; k = (i, tuple(round(c, 4) for c in n))
            if k not in key: key[k] = len(vs); x, y, z = W[i]; vs.append((x, z, -y)); ns.append((n[0], n[2], -n[1]))
            g.append(key[k])
        fs.append(g)
    with frame(m=m): emit(vs, ns, fs, WHT)
import cap_shape as CS
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
HEAPS = json.load(open(os.path.join(HERE, 'cap_heaps.json')))      # where tipped-in caps came to rest (tip_caps.py)
def torn_cap(m):
    """A cap that was pulled up the 45, for heaps: the approved tear with fewer sides."""
    k = CS.SEG['hi'], CS.TAB['hi']; CS.SEG['hi'], CS.TAB['hi'] = (22, k[1]) if HI else (13, (4, 2)); draw_cap('hi', True, True, m); CS.SEG['hi'], CS.TAB['hi'] = k
def heap(name, at, caps, sc_, walls, torn=(), round_=0, parent=None, least=1, lid=None):
    """Loose caps, tipped in. Browser: only what can be seen from above is kept, and the light that gets down between the caps is painted in.
    walls: outline of the bin above the heap as (half x, half z, y) rings. round_: how many caps from the top get the rounder shape."""
    obj(name, at, True, parent, local=True); b = OBJ[CUR[0]]; start = len(b.f); order = sorted(range(len(caps)), key=lambda k: -caps[k][2])
    for n, k in enumerate(order):
        x, y, z, *q = caps[k]; m = Matrix.Translation((x, z, -y)) @ (YUP @ Quaternion(q).to_matrix().to_4x4() @ YUP.inverted()) @ Matrix.Rotation(k * 2.4, 4, 'Y') @ Matrix.Scale(sc_, 4)
        def out(m):                                    # how close the tab comes to the walls: turn each cap so that it stays well inside
            p = m @ V((.10, .015, .05) if n in torn else (-.004, -.05, .062)); (a0, c0, y0), (a1, c1, y1) = walls[0], walls[-1]; t = (p.y - y0) / (y1 - y0); return max(abs(p.x) - a0 - (a1 - a0) * t, abs(p.z) - c0 - (c1 - c0) * t, -.03)
        m = min((m @ Matrix.Rotation(a * pi / 6, 4, 'Y') for a in range(12)), key=out)
        if lid:                                        # whatever still sticks through a wall or over the top is nudged in (the simulation knew no tabs)
            for _ in range(3):
                Q = [m @ V((x, z, -y)) for x, y, z in LO_PTS]; w = lambda q: a0 + (a1 - a0) * (q.y - y0) / (y1 - y0) - .004; (a0, c0, y0), (a1, c1, y1) = walls[0], walls[-1]
                d = V([max([0] + [-q[k] - w(q) for q in Q]) - max([0] + [q[k] - w(q) for q in Q]) if k != 1 else min(0, lid - max(q.y for q in Q)) for k in range(3)]); m = Matrix.Translation(d) @ m
        if n in torn: torn_cap(m)
        else: draw_cap('hi' if HI and round_ < 20 else 'mid' if HI or n < round_ else 'lo', True, m=m)
    if HI: return
    pts = list(b.v); F = b.f[start:]; W_ = []; tri = [[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)]
    for (a0, c0, y0), (a1, c1, y1) in zip(walls, walls[1:]):
        for (u, v), (p, q) in (((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1)), ((-1, 1), (1, 1))):
            i = len(pts); pts += [V((u * a0, y0, v * c0)), V((p * a0, y0, q * c0)), V((p * a1, y1, q * c1)), V((u * a1, y1, v * c1))]; tri += [[i, i + 1, i + 2], [i, i + 2, i + 3]]
    T = BVHTree.FromPolygons(pts, tri); D = []; g = pi * (3 - math.sqrt(5)); nd = 90
    for i in range(nd): y = 1 - (i + .5) / nd * .86; D.append(V((math.sqrt(1 - y * y) * math.cos(i * g), y, math.sqrt(1 - y * y) * math.sin(i * g))))
    def open_(p, n): return [d for d in D if n.dot(d) > .02 and T.ray_cast(p + n * .0012 + d * .0004, d)[0] is None]
    keep = []; light = {}
    for q, f in enumerate(F):
        P_ = [b.v[i] for i in f]; fn = (P_[1] - P_[0]).cross(P_[2] - P_[0]); c = sum(P_, V()) / len(P_)
        if fn.length < 1e-12: continue
        fn.normalize(); s = [open_(c * .45 + p * .55, fn) for p in P_] + [open_(c, fn)]
        if sum(map(len, s)) >= least: keep.append(q)
        a = sum(sum(d.dot(fn) for d in t) for t in s) / len(s) / (sum(d.y for d in D))       # share of the sky it sees
        for i in f: light.setdefault(i, []).append(a)
    for i, a in light.items(): k = .36 + .64 * min(1, sum(a) / len(a) * 2.2) ** .75; b.c[i] = tuple(k * t for t in b.c[i])
    ms = b.m[start:]; used = {}; f2 = []; new = Buf(b.name, b.org, b.parent, b.ry); new.local = b.local
    for q in keep:
        g_ = []
        for i in F[q]:
            if i not in used: used[i] = len(new.v); new.v.append(b.v[i]); new.n.append(b.n[i]); new.uv.append(b.uv[i]); new.c.append(b.c[i])
            g_.append(used[i])
        new.f.append(g_); new.m.append(ms[q])
    print('heap', name, len(F), 'faces, seen', len(keep)); OBJ[CUR[0]] = new
LO_PTS = cap_shape('mid', False)[0]
YUP = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))        # z up -> y up
def fill_block(name, at, a, c):
    """The buried caps: a plain block one metre high; scale its height to the fill level. Its top hides under the heap."""
    obj(name, at, True, local=True); loops([(-a, a, -c, c, 0), (-a, a, -c, c, 1)], '+y', (0, 0, 0), 'CapPlasticShaded', 0, cap=True)

@model
def sniffer():
    JOIN[0] = 'Sniffer_Body'
    obj('Posts')
    for x in (-.5, .5):
        box(.1, 2.44, .1, ST, x, 1.23, 0, .01, skip='-y +y'); box(.22, .014, .22, SD, x, .007, 0, .003)
        for a in (-.08, .08):
            for b in (-.08, .08): bolt(x + a, .014, b, '+y', .014, .012)
        for z in (-1, 1): box(.012, .16, .1, SD, x, .09, z * .07, .003, Matrix.Rotation(z * .0, 3, 'X'))
    box(.9, .06, .06, ST, 0, 2.35, .0, .006, skip='-x +x') if False else None
    obj('SamplingCabinet', (0, 2.76, 0)); box(1.2, .62, .85, ST, 0, 2.76, 0, .02)
    for s in (0, pi):
        with frame(ry=s):
            for i, (a, b) in enumerate(((-.57, -.01), (.01, .57))):
                obj(f'CabinetDoor_{"Front" if s == 0 else "Back"}_{i + 1}', ((a + b) / 2, 2.76, .425)); plate(a, b, 2.485, 3.035, .014, ST, '+z', (0, 0, .425), .006, .015, 2)
                for y in (2.58, 2.94): hinge(a + .012 if i == 0 else b - .012, y, .429)
                latch(-.06 if i == 0 else .06, 2.76, .439)
                if i == 0: louvres(-.32, 2.6, .443, .3, .14, 4)
    obj('CoolingFan', (.6, 2.78, 0))
    with frame(ry=pi / 2):
        ring(-.21, .21, 2.57, 2.99, .035, .022, SD, '+z', (0, 0, .6), r=.205, n=6)
        lathe([(.176, .002), (0, .002)], BLK, 0, 2.78, .6, rot=FR, s=20); lathe([(.045, 0), (.045, .012), (0, .014)], SD, 0, 2.78, .602, rot=FR, s=12)
        for k in range(5):                             # fan blades behind the guard
            a = k * 2 * pi / 5; ca, sa = math.cos(a), math.sin(a); cb, sb = math.cos(a + .7), math.sin(a + .7); emit([(.045 * ca, 2.78 + .045 * sa, .606), (.16 * ca, 2.78 + .16 * sa, .604), (.16 * cb, 2.78 + .16 * sb, .612), (.045 * cb, 2.78 + .045 * sb, .61)], [(0, 0, 1)] * 4, [[0, 1, 2, 3]], GREY)
        for r in ((.06, .1, .14) if HI else (.075, .13)): lathe([(r - .004, .022), (r, .026), (r + .004, .022)], ST, 0, 2.78, .6, rot=FR, s=20)
        for a in (0, pi / 2): box(.35, .006, .004, ST, 0, 2.78, .621, 0, Matrix.Rotation(a + pi / 4, 3, 'Z'))
    obj('HeadGuide', (0, 2.33, 0)); lathe([(.07, 2.45), (.07, 2.4), (.05, 2.385), (.05, 2.21), (.042, 2.205), (.024, 2.205)], SD, 0, 0, 0, s=16); box(.24, .02, .2, SD, 0, 2.44, 0, .004, skip='+y')
    for s in (-1, 1): lathe([(.016, 2.45), (.016, 2.36), (.009, 2.36)], SD, s * .085, 0, 0, s=8)
    # the head that drops onto each neck
    obj('SamplingHead', (0, 2.15, 0), True, local=True)
    lathe([(.022, .06), (.022, .72)], ST, 0, 0, 0, s=14)
    for s in (-1, 1): lathe([(.0085, .06), (.0085, .72)], ST, s * .085, 0, 0, s=8)
    box(.23, .014, .13, SD, 0, .067, 0, .003); box(.16, .13, .16, SD, 0, -.005, 0, .012); plate(-.06, .06, -.045, .04, .006, BLK, '+z', (0, 0, .08), .002, .01, 2)
    lathe([(.028, -.068), (.028, -.085), (.022, -.09), (.024, -.105), (.047, -.13), (.05, -.137), (.05, -.153), (.042, -.155), (.036, -.135), (0, -.12)], 'BlackRubber', 0, 0, 0, s=18)   # soft sampling bell
    tube([(.08, .02, 0), (.13, .02, 0), (.13, -.02, .05), (.06, -.09, .05), (.03, -.095, .02)], .007, 'BlackRubber', 6, .03)
    rod(.012, .035, 'RedHandle', -.05, .078, -.05, s=8)
    obj('ScreenCable'); tube([(.95, 1.7, .6), (.95, 2.75, .6), (.95, 2.75, .3), (.59, 2.75, .3)], .016, SD, 8, .1); rod(.028, .03, BLK, .95, 1.71, .6, s=8)
    lamp_pole(.45, 3.07, -.3, 3.27)
    # kicker, downstream: shoves a failed jug across into the reject bin
    kz = -.7; obj('KickerStand', (-.5, 0, kz))
    for z in (-.12, .12): box(.05, .95, .05, ST, -.5, .475, kz + z, .005, skip='-y'); box(.11, .012, .09, SD, -.5, .006, kz + z, .003)
    box(.22, .16, .34, ST, -.5, 1.03, kz, .012); plate(-.13, .13, .97, 1.09, .008, SD, '-x', (-.61, 0, kz), .003, .01, 2)
    obj('KickerCylinder', (-.5, 1.2, kz))
    lathe([(0, -.18), (.05, -.178), (.054, -.172), (.054, -.135), (.046, -.13), (.046, .13), (.054, .135), (.054, .172), (.05, .178), (.016, .18)], ALU, -.5, 1.2, kz, 'x', 16)
    for a, b in ((.038, .038), (-.038, .038), (.038, -.038), (-.038, -.038)): lathe([(.006, -.15), (.006, .15)], ST, -.5, 1.2 + a, kz + b, 'x', 6)
    lathe([(0, -.33), (.022, -.328), (.022, -.178)], SD, -.5, 1.2, kz, 'x', 10)
    box(.16, .07, .06, SD, -.5, 1.13, kz, .006); [rod(.01, .04, 'RedHandle' if s > 0 else BLK, -.5 + s * .155, 1.265, kz, s=8) for s in (-1, 1)]
    tube([(-.345, 1.285, kz), (-.345, 1.33, kz), (-.6, 1.33, kz), (-.6, 1.1, kz)], .007, 'BlackRubber', 6, .04)
    obj('KickerPlate', (-.24, 1.2, kz), True)
    lathe([(.015, -.8), (.015, -.245)], ST, 0, 1.2, kz, 'x', 10); box(.012, .22, .3, ST, -.246, 1.2, kz, .003); box(.012, .2, .28, 'BlackRubber', -.236, 1.2, kz, .004); rod(.03, .02, SD, -.26, 1.2, kz, 'x', 10)
    return {'PLACE_PhotoEye': (.42, 1.3, 0, pi), 'PLACE_Reflector': (-.43, 1.3, 0), 'PLACE_KickerPhotoEye': (-.29, 1.12, -.5), 'PLACE_KickerReflector': (.27, 1.12, -.5, pi), 'PLACE_SnifferRejectBin': (.82, 0, kz), 'PLACE_JugStop': (0, 1.03, 0),
            'PLACE_Panel': (.95, 0, .6, pi / 2), 'PLACE_Beacon': (0, 3.15, .25), 'LIVE_StatusLamp': (1.03, 1.66, .43), 'LIVE_StackLight': (.45, 3.15, -.3), 'LIVE_NameTag': (0, 4, 0)}

@model
def capper():
    JOIN[0] = 'Capper_Body'; hw, hl, y1, y2 = 1.0, 1.4, 2.3, 2.8
    cabinet(hw, hl, y1, y2)
    # cap chute: from the overhead feed down to neck height, one cap waiting at its lip
    A, Bp = V((0, 2.3, -.62)), V((0, 1.69, 0)); dv = Bp - A; L = dv.length; mid = (A + Bp) / 2; a = math.atan2(-dv.y, dv.z)
    obj('CapChute', mid)
    with frame(m=Matrix.Translation(mid) @ Matrix.Rotation(a, 4, 'X')):
        for s in (-1, 1): box(.046, .01, L, ST, s * .042, -.043, 0, .002)      # two runners: the pull tab hangs in the open slot between them
        box(.13, .012, .03, SD, 0, -.074, -.3, .003); [box(.012, .036, .03, SD, s * .059, -.06, -.3, .002) for s in (-1, 1)]
        for s in (-1, 1): box(.012, .085, L, ST, s * .066, -.004, 0, .003); lathe([(.006, -L / 2 + .02), (.006, L / 2 - .05)], ST, s * .03, .0425, 0, 'z', 6)     # hold-down rails over the caps
        for z in (-.28, .02, .3): box(.155, .012, .018, SD, 0, .0525, z, .002); [box(.01, .06, .018, SD, s * .0745, .0265, z, .002) for s in (-1, 1)]
        for s in (-1, 1): box(.01, .05, .07, ALU, s * .069, -.01, L / 2 + .012, .002)                   # spring jaws at the lip
    obj('FeedTube'); tube([(0, 2.82, -.15), (0, 2.62, -.5), (0, 2.27, -.64)], .068, ST, 14, .16); rod(.082, .03, SD, 0, 2.3, -.633, s=14)
    obj('ChuteHanger'); [box(.02, .42, .04, SD, s * .085, 2.13, -.28, .004) for s in (-1, 1)]
    # pressure shoe: rollers press the cap home as the jug rides under
    obj('PressureShoe', (0, 1.74, .38)); box(.18, .05, .55, SD, 0, 1.7355, .38, .008); box(.1, .12, .2, ST, 0, 1.8205, .38, .01)
    for z in line(.15, .61, .115): lathe([(0, -.07), (.017, -.07), (.017, .07), (0, .07)], 'BlackRubber', 0, 1.7075, z, 'x', 10)
    lathe([(.03, 1.87), (.03, 2.06), (.045, 2.065), (.045, 2.3)], ST, 0, 0, .38, s=14)
    for s in (-1, 1): lathe([(.011, 1.755), (.011, 2.3)], ST, s * .065, 0, .28, s=8); lathe([(.011, 1.755), (.011, 2.3)], ST, s * .065, 0, .48, s=8)
    box(.2, .04, .3, SD, 0, 2.28, .38, .006)
    obj('SideGuides')                                  # rails that steady the jugs' shoulders
    for s in (-1, 1): lathe([(0, -1.25), (.012, -1.248), (.012, 1.248), (0, 1.25)], ST, s * .2, 1.36, 0, 'z', 8); [tube([(s * .2, 1.36, z), (s * .3, 1.36, z), (s * .3, .95, z)], .011, SD, 6, .04) for z in (-.9, 0, .9)]
    obj('ControlConduit'); tube([(-1.2, 1.9, .7), (-1.2, 2.5, .7), (-1.0, 2.5, .7)], .02, SD, 8, .08)
    obj('FeedCollar', (0, 2.85, 0))                    # where the overhead conveyor's drop chute lands on the roof
    loops([(-.25, .25, -.25, .25, 0), (-.25, .25, -.25, .25, .012), (-.18, .18, -.18, .18, .014), (-.18, .18, -.18, .18, .07)], '+y', (0, 2.85, 0), SD, 0)
    for s in (-1, 1): [bolt(s * .215, 2.862, t * .215, '+y') for t in (-1, 1)]
    lamp_pole(.8, 2.8, -1.2, 3.055)
    return {'LIVE_StackLight': (.8, 2.95, -1.2), 'LIVE_StatusLamp': (-1.37, 1.76, 1.23, -pi / 2), 'PLACE_Panel': (-1.0, 0, .95, -pi / 2), 'LIVE_NameTag': (0, 4, 0), 'PATH_CapTop': tuple(A), 'PATH_CapLip': tuple(Bp), 'PLACE_FeedChute': (0, 2.8, 0), 'PLACE_JugStop': (0, 1.03, 0)}

@model
def cap_hopper():
    JOIN[0] = 'Hopper_Body'; Y0_, Y1_, a0, a1 = 1.95, 3.25, .212, .7425
    obj('Stand')
    for x in (-.6, .6):
        for z in (-.6, .6):
            box(.12, 2.72, .12, ST, x, 1.39, z, .012, skip='-y'); box(.26, .03, .26, ST, x, .015, z, .006)
            for i in (-.09, .09):
                for j in (-.09, .09): bolt(x + i, .03, z + j, '+y', .014, .014)
    for ry in (0, pi / 2, pi, -pi / 2):
        with frame(ry=ry):
            obj('Stand'); box(1.24, .1, .08, ST, .04, 2.80, .62, .008); box(1.08, .08, .06, ST, 0, .3, .6, .008, skip='-x +x')
            H_ = 2.56; Lb = math.hypot(1.2, H_) - .16; an = math.atan2(H_, 1.2)
            for d, t, dz in ((1, .036, .012), (-1, .036, -.012)): box(Lb, .05, .012, ST, 0, .3 + H_ / 2 + .02, .6 + dz, .003, Matrix.Rotation(d * an, 3, 'Z'))
            plate(-.08, .08, 1.52, 1.68, .012, SD, '+z', (0, 0, .612), .003, .01, 2); [bolt(i, 1.6, .624, r=.014) for i in (-.045, .045)]
            for s in (-1, 1): plate(s * .47 - .08, s * .47 + .08, .35, .5, .01, SD, '+z', (0, 0, .616), .003, .01, 1)          # gussets
            obj('Bin', (0, Y0_, 0))
            slope = math.atan2(a1 - a0, Y1_ - Y0_); f = lambda y: a0 + (y - Y0_) / (Y1_ - Y0_) * (a1 - a0)
            for y in (2.28, 2.62): box(2 * f(y) + .03, .04, .035, ST, 0, y, f(y) + .017, .006)                             # stiffening bands
            for s in (-.5, 0, .5): y = 2.86; box(.03, .5, .018, ST, s * f(y), 3.05 + .02, f(3.05) + .02, .004, Matrix.Rotation(slope, 3, 'X')) if False else None
    obj('Bin', (0, Y0_, 0)); t = .012
    loops([(-a0, a0, -a0, a0, 0), (-a1, a1, -a1, a1, 1.3), (-a1 - .035, a1 + .035, -a1 - .035, a1 + .035, 1.3), (-a1 - .035, a1 + .035, -a1 - .035, a1 + .035, 1.33), (-a1 + t, a1 - t, -a1 + t, a1 - t, 1.33), (-a0 + t, a0 - t, -a0 + t, a0 - t, .0)], '+y', (0, Y0_, 0), ST, 0)
    for s in (-1, 1):                                  # lifting eyes on the rim
        for u in (-1, 1): tube([(s * a1, 3.27, u * .35), (s * a1, 3.35, u * .35), (s * a1, 3.35, u * .27), (s * a1, 3.27, u * .27)], .01, SD, 6, .03)
    obj('VibratorMotor'); rod(.055, .2, 'PaintedSteelGrey', 0, 2.42, .47, 'x', 12); box(.14, .02, .12, SD, 0, 2.36, .44, .004); [rod(.06, .03, BLK, s * .1, 2.42, .47, 'x', 12) for s in (-1, 1)]
    # feeder under the bin: a gate and a screw feeder box, with the pick-up tube to the riser (this piece fits the game's own layout)
    obj('Feeder', (0, 1.84, 0)); box(.46, .03, .46, SD, 0, 1.94, 0, .005); box(.34, .22, .34, ST, 0, 1.82, 0, .012); box(.03, .05, .3, 'RedHandle', .27, 1.94, 0, .006)
    [bolt(i, 1.955, j, '+y') for i in (-.2, .2) for j in (-.2, .2)] ; rod(.07, .2, 'PaintedSteelGrey', .27, 1.8, 0, 'x', 14); rod(.074, .03, BLK, .37, 1.8, 0, 'x', 14)
    obj('PickupTube', (0, 1.86, 0), True); tube([(-.16, 1.88, 0), (-.98, 1.88, 0), (-.98, 1.62, .6)], .072, ST, 14, .22); rod(.09, .03, SD, -.19, 1.88, 0, 'x', 14)
    obj('StackLightPole', (.95, 0, .95)); rod(.03, 3.3, ST, .95, 1.65, .95, s=10); lathe([(.09, 0), (.09, .012), (.04, .02), (.03, .05)], SD, .95, 0, .95, s=12)
    for y in (.6, 2.6): box(.4, .03, .03, SD, .79, y, .79, .004, Matrix.Rotation(-pi / 4, 3, 'Y'))
    # the caps: a full load; scale it with the level like the game does
    # five heaps, one shown at a time: the same pile, full to just under the rim and then sinking down the funnel (CapFill carries them)
    f = lambda y: a0 + y / 1.3 * (a1 - a0) - .013
    obj('CapFill', (0, Y0_, 0), True, local=True); OBJ[CUR[0]].group = True
    for k, low, near in (('100', .74, 18), ('75', .52, 14), ('50', .30, 12), ('25', .06, 8), ('10', .02, 4)):
        L = [c for c in HEAPS['hopper'][k] if c[2] > low - .03]
        heap('CapFill_' + k, (0, Y0_, 0), L, 1.5, [(f(0), f(0), 0), (f(1.33), f(1.33), 1.33)], round_=near, parent='CapFill', least=8, lid=1.318)
        loops([(-f(0) * .9, f(0) * .9, -f(0) * .9, f(0) * .9, .002), (-f(low) * .97, f(low) * .97, -f(low) * .97, f(low) * .97, low)], '+y', (0, 0, 0), 'BlackRubber', 0, cap=True)       # dark below: nothing to see down there
        if k != '100': HIDE.add('CapFill_' + k)
    return {'LIVE_StackLight': (.95, 3.3, .95), 'LIVE_NameTag': (0, 4.2, 0), 'PLACE_FeedRiser': (-.98, 0, .784)}

# ---------- overhead cap conveyor: a kit (belt middle 5 m up) ----------
FRM = 'PaintedSteelBlueGrey'
@model
def cap_feed_riser():
    """Bucket elevator from the floor to the overhead belt; pivot on the floor."""
    JOIN[0] = 'CapFeedRiser'; obj('Riser')
    box(.4, 5.0, .4, FRM, 0, 2.54, 0, .014); box(.5, .05, .5, FRM, 0, .025, 0, .008); [bolt(i, .05, j, '+y', .016, .014) for i in (-.21, .21) for j in (-.21, .21)]
    for y in (1.05, 2.3, 3.55): box(.46, .05, .46, FRM, 0, y, 0, .008); [bolt(s * .19, y + .025, t * .215, '+y', .01) for s in (-1, 1) for t in (-1, 1)] if HI else None
    for ry in (0, pi / 2, pi, -pi / 2):
        with frame(ry=ry): plate(-.15, .15, .2, .85, .012, FRM, '+z', (0, 0, .2), .005, .015, 2); [latch(x, .8, .212) for x in (-.11, .11)]; [plate(-.15, .15, y0, y0 + 1.05, .008, FRM, '+z', (0, 0, .2), .004, .015, 2) for y0 in (1.15, 2.4, 3.65)]
    obj('HeadBox', (0, 5.0, 0)); box(.46, .34, .44, FRM, 0, 5.21, 0, .016); lathe([(0, -.17), (.07, -.165), (.075, -.15), (.075, .1), (.06, .12), (.06, .15)], GREY, 0, 5.24, .38, 'z', 14); box(.14, .16, .1, GREY, 0, 5.24, .26, .01)
@model
def cap_feed_belt():
    """One metre of overhead belt, along x; pivot = belt middle (put it at y 5). Set them end to end, or stretch one."""
    JOIN[0] = 'CapFeedBelt'; obj('Belt'); box(1.0, .035, .49, 'ConveyorBeltRubber', 0, .0425, 0, 0, skip='-x +x'); box(1.0, .03, .49, 'ConveyorBeltRubber', 0, -.045, 0, 0, skip='-x +x')
    for x in (-.375, -.125, .125, .375) if HI else (-.25, .25): rod(.024, .5, ST, x, 0, 0, 'z', 10, cap=False)
    obj('SideRails')
    for s in (-1, 1):
        with frame(ry=0 if s > 0 else pi):
            box(1.0, .18, .012, FRM, 0, .08, .25 + .012, 0, skip='-x +x'); [box(1.0, .014, .05, FRM, 0, y, .28, .003, skip='-x +x') for y in (-.003, .163)]
            for x in (-.25, .25): box(.05, .13, .03, FRM, x, .08, .28, .004, skip='-y +y'); bolt(x, .08, .295, r=.012)
    box(.05, .04, .56, FRM, 0, -.082, 0, .005)
@model
def cap_feed_end():
    """The belt's end: pulley, end plates; +x is outward. Pivot = belt middle at the end line."""
    JOIN[0] = 'CapFeedEnd'; obj('End'); lathe([(0, -.245), (.06, -.245), (.06, .245), (0, .245)], 'ConveyorBeltRubber', 0, 0, 0, 'z', 16)
    for s in (-1, 1): box(.2, .18, .02, FRM, 0, .08, s * .28, .005); lathe([(0, 0), (.035, 0), (.03, .025), (.012, .03), (0, .03)] if s > 0 else [(0, 0), (.035, 0), (.03, -.025), (.012, -.03), (0, -.03)], GREY, 0, .0, s * .29, 'z', 12)
    box(.02, .18, .56, FRM, .1, .08, 0, .005)
@model
def cap_feed_chute():
    """Drop chute from the overhead belt to the capper's roof, 2.2 m; pivot at its foot (the capper's roof, y 2.8)."""
    JOIN[0] = 'CapFeedChute'; obj('Chute'); box(.35, 2.2, .35, FRM, 0, 1.1, 0, .012, skip='-y')
    for y in (.09, 1.1, 2.0): box(.41, .045, .41, FRM, 0, y, 0, .008)
    for ry in (0, pi / 2, pi, -pi / 2):
        with frame(ry=ry): ring(-.1, .1, .3, .95, .025, .012, SD, '+z', (0, 0, .175), r=.03, n=2); quad([(-.078, .322, .179), (.078, .322, .179), (.078, .928, .179), (-.078, .928, .179)], (0, 0, 1), 'DarkSightGlass'); plate(-.12, .12, 1.2, 1.9, .008, FRM, '+z', (0, 0, .175), .004, .012, 2)

# ---------- the cap itself ----------
@model
def cap():
    """One loose cap with its hollow inside: hands, close-ups, claws, flying caps. Middle at the origin, tab toward +z."""
    JOIN[0] = 'Cap'; obj('Cap'); draw_cap('src' if HI else 'hi')
@model
def cap_lo():
    """The same cap for crowds: about a hundred triangles."""
    JOIN[0] = 'Cap_Lo'; obj('Cap_Lo'); draw_cap('lo')
@model
def cap_pulled():
    """The cap being taken off by hand: pulled up the 45, about to pop off."""
    JOIN[0] = 'Cap_Pulled'; obj('Cap_Pulled'); draw_cap('src' if HI else 'hi', True, True)

# ---------- pallet and boxes ----------
@model
def cap_pallet():
    """Wooden block pallet 1.25 x 1.05 x .15; forks go in from any side. Pivot on the floor, middle."""
    JOIN[0] = 'CapPallet'; obj('Pallet'); W_, W2 = 'WoodPallet', 'WoodPalletDark'; r = random.Random(5)
    for i in range(7):                                 # deck boards
        z = -.525 + .066 + i * (1.05 - .132) / 6; m = W2 if i in (2, 5) else W_; box(1.25 - (r.random() * .006 if HI else 0), .018, .132, m, 0, .141, z, .003)
        for x in (-.55, 0, .55): [lathe([(.005, 0), (.005, .001), (0, .0015)], 'NailSteel', x + dx, .15, z + dx, s=6) for dx in ((-.03, .03) if HI else ())]
    for x in (-.55, 0, .55): box(.14, .012, 1.05, W_, x, .126, 0, .003); [box(.14, .1, .14, W2, x, .07, z, .006) for z in (-.45, 0, .45)]
    for z in (-.45, 0, .45): box(1.25, .02, .14, W_, 0, .01, z, .004)
    return {f'PLACE_CapBox{k + 1}': ((k % 2) * .62 - .31, .401, (k // 2) * .44 - .22) for k in range(4)}
def carton(name, w, h, d, m, band=None):
    JOIN[0] = name; obj(name + '_Card', keep=True) if False else obj(name); E_ = 'CardboardEdge'; H2 = h / 2
    box(w, h, d, m, 0, 0, 0, .006 if HI else 0)
    if not HI: pass
    for s in (-1, 1): box(w - .004, .003, d / 2 - .003, m, 0, H2 - .0008, s * (d / 4 + .0005), .001)      # the two top flaps, a hair apart
    box(w - .004, .0012, .004, 'PrintBlack', 0, H2 - .0001, 0, 0)
    if band:
        for ry, q, l in ((0, d / 2, w), (pi, d / 2, w), (pi / 2, w / 2, d), (-pi / 2, w / 2, d)):
            with frame(ry=ry): emit([(-l / 2, .03, q + .0015), (l / 2, .03, q + .0015), (l / 2, .13, q + .0015), (-l / 2, .13, q + .0015)], [(0, 0, 1)] * 4, [[0, 1, 2, 3]], band)
    else:
        box(w - .002, .0012, .06, 'PackingTape', 0, H2 + .0012, 0, 0)
        for s in (-1, 1):
            with frame(ry=s * pi / 2): quad([(-.03, H2 - .09, w / 2 + .001), (.03, H2 - .09, w / 2 + .001), (.03, H2 + .0015, w / 2 + .001), (-.03, H2 + .0015, w / 2 + .001)], (0, 0, 1), 'PackingTape'); quad([(-.055, .05, w / 2 + .0008), (.055, .05, w / 2 + .0008), (.055, .09, w / 2 + .0008), (-.055, .09, w / 2 + .0008)], (0, 0, 1), E_); quad([(-.046, .058, w / 2 + .002), (.046, .058, w / 2 + .002), (.046, .082, w / 2 + .002), (-.046, .082, w / 2 + .002)], (0, 0, 1), 'PrintBlack')
        for s in (0, pi):                              # a white slip with plain bars, and a printed cap picture
            with frame(ry=s):
                quad([(-.25, -.19, d / 2 + .001), (-.08, -.19, d / 2 + .001), (-.08, -.07, d / 2 + .001), (-.25, -.07, d / 2 + .001)], (0, 0, 1), 'PaperLabel')
                for i in range(7): x = -.235 + i * .02; quad([(x, -.175, d / 2 + .0018), (x + .004 + .003 * (i % 3), -.175, d / 2 + .0018), (x + .004 + .003 * (i % 3), -.13, d / 2 + .0018), (x, -.13, d / 2 + .0018)], (0, 0, 1), 'PrintBlack')
                quad([(-.235, -.1, d / 2 + .0018), (-.12, -.1, d / 2 + .0018), (-.12, -.09, d / 2 + .0018), (-.235, -.09, d / 2 + .0018)], (0, 0, 1), 'PrintBlack')
                lathe([(.06, 0), (.045, 0)], 'PrintBlack', .14, .0, d / 2 + .001, rot=FR, s=20) if False else ring(.08, .2, -.06, .06, .008, .0012, 'PrintBlack', '+z', (0, 0, d / 2), r=.058, n=5, b=.0006)
                ring(.105, .175, -.035, .035, .006, .0012, 'PrintBlack', '+z', (0, 0, d / 2), r=.033, n=4, b=.0006)
@model
def cap_box(): carton('CapBox', .6, .5, .4, 'Cardboard')
@model
def cap_box_blue_band(): carton('CapBoxBlueBand', .58, .46, .42, 'CardboardBrown', 'TapeBlue')

x = 0
for f in MODELS:
    name = f.__name__.replace('_', '-')
    if ONLY and name not in ONLY and f.__name__ not in ONLY: continue
    if f in (decapper,): JOIN[0] = 'Decapper_Body'
    E = f() or {}; finish(name, E, (x, 0, 0)); w = REPORT[-1]['box'][1][0] - REPORT[-1]['box'][0][0]; x += w + 1.5
if HI and not ONLY: bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'caps-source.blend'), compress=True)
elif not HI and not ONLY: json.dump(REPORT, open(os.path.join(HERE, 'report.json'), 'w'), indent=1)
