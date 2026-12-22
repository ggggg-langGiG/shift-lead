# Everything outside the plant building except the landscape, the doors and the vehicles.
#   python make_outside.py           -> out/*.glb  (browser versions, few draw calls)
#   python make_outside.py --hi      -> out/outside-source.blend (high detail, separate parts, one collection per object, for Unreal)
# Each object is built in its own metres: x along the wall, y up, z out of the wall; origin where the game puts its group.
import bpy, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); OUT = os.path.join(HERE, 'out'); [os.makedirs(os.path.join(HERE, d), exist_ok=True) for d in ('out', 'work')]
import geo; from geo import *
geo.HI = HI = '--hi' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
S14 = 20 if HI else 14
B = lambda p: (p[0], -p[2], p[1])

# ================= the parking lot's lamp =================
def lamp(arm):
    obj('LampBasePlate'); box(.36, .02, .36, 'PolePaintGrey', 0, .01, 0, .006, skip='-y'); [bolt(x * .145, .02, z * .145, '+y', .02, .028) for x in (-1, 1) for z in (-1, 1)]
    lathe([(.17, .02), (.165, .05), (.135, .11), (.125, .12)], 'PolePaintGrey', 0, 0, 0, s=S14)
    obj('LampPole'); lathe([(.12, .1), (.08, 7.14), (.078, 7.17), (.05, 7.2), (0, 7.205)] if not arm else [(.12, .1), (.08, 7.26), (.076, 7.29), (0, 7.31)], 'PolePaintGrey', 0, 0, 0, s=S14)
    obj('LampHandhole'); plate(-.05, .05, -.09, .09, .012, 'PolePaintGrey', '+z', (0, .62, .112), .004)
    for y in (-.07, .07): bolt(0, .62 + y, .124, '+z', .008, .006)
    if arm:
        obj('LampArm'); tube([(0, 7.17, .05), (0, 7.17, arm - .3)], .035, 'PolePaintGrey', 10); lathe([(.098, 7.09), (.103, 7.095), (.103, 7.245), (.098, 7.25)], 'PolePaintGrey', 0, 0, 0, s=S14)
        for y in (-.045, .045): bolt(.1, 7.17 + y, 0, '+x', .012, .012); bolt(-.1, 7.17 + y, 0, '-x', .012, .012)
    head(arm)
    EMPTY.update({'LIVE_Glow': (0, 6.9, arm), 'LIVE_LightPool': (0, .006, arm)})
def head(z):
    y = 7.2; obj('LampHead', (0, y, z)); M_ = 'LampHeadPaint'
    if not z: rod(.095, .1, M_, 0, 7.13, 0, s=S14)
    box(.7, .075, .7, M_, 0, y - .0425, z, .018); box(.5, .04, .5, M_, 0, y + .012, z, .012, skip='-y')   # shoebox: a lip round the light, driver box on top
    for i in range(9 if HI else 7): n = 8 if HI else 6; box(.012, .035, .44, M_, -.2 + .4 * i / n, y + .047, z, .002, skip='-y')   # cooling fins
    lathe([(.028, 0), (.028, .05), (.02, .065), (0, .068)], 'BlackRubber', .27, y - .008, z - .27, s=10)                      # light sensor
    if z: box(.12, .07, .12, M_, 0, y - .03, z - .4, .01)
    ring(-.31, .31, -.31, .31, .03, .012, M_, '-y', (0, y - .08, z), r=.03, n=3 if HI else 1, b=.003)
    obj('Lamp_Lens', (0, y - .082, z), True); plate(-.28, .28, -.28, .28, .005, 'LampLens', '-y', (0, y - .08, z), .001)
    if HI:
        for i in range(4):
            for j in range(4): plate(-.045, .045, -.045, .045, .004, 'LampLens', '-y', (-.195 + .13 * i, y - .085, z - .195 + .13 * j), .002)

def wall_light():                                      # .2 x .32 x .12, a bulkhead lamp with a hood
    k = 'BlackPaint'; obj('Backplate'); box(.2, .32, .03, k, 0, 0, .015, .006, skip='-z')
    obj('Housing')
    for s in (-1, 1): box(.02, .29, .09, k, s * .09, 0, .075, .004)
    box(.2, .02, .09, k, 0, -.15, .075, .004)
    vs = [(-.1, .16, .03), (.1, .16, .03), (.1, .165, .1), (-.1, .165, .1), (-.1, .14, .155), (.1, .14, .155)]
    box(.2, .018, .125, k, 0, .151, .09, .004, Matrix.Rotation(.12, 3, 'X'))
    for y in (-.05, .05): box(.17, .008, .008, k, 0, y, .124, .002)
    for x in (-.04, .04) if HI else (): box(.008, .27, .008, k, x, 0, .128, .002)
    if HI: [bolt(x, y, .03, '+z', .008, .005) for x in (-.07, .07) for y in (-.13, .13)]
    obj('Lamp_Lens', (0, 0, .1), True); loops([(-.08, .08, -.14, .14, .03), (-.08, .08, -.14, .14, .1), (-.065, .065, -.125, .125, .115)], '+z', (0, 0, 0), 'WallLampLens', .02, 3, True)
    EMPTY['LIVE_Glow'] = (0, 0, .3)

def door_mat():
    loops([(-.625, .625, -.425, .425, 0), (-.625, .625, -.425, .425, .004), (-.6, .6, -.4, .4, .012), (-.565, .565, -.365, .365, .012), (-.56, .56, -.36, .36, .007)], '+y', (0, 0, 0), RUB, .03, 3, True)
    n = 45 if HI else 23; w = 1.1 / n
    for i in range(n): box(w * .55, .008, .7, 'RubberRib', -.55 + w * (i + .5), .0095, 0, .002, skip='-y')

def slats(xs, w, mats):
    return [mats[i % 2] for i in range(xs)]
def bench():                                           # 1.15 m, black-grey steel frame, oak slats
    F_ = 'PowderCoatDarkGrey'
    for i, x in enumerate((-.5, .5)):
        obj(f'BenchFrame_{i + 1}', (x, 0, 0)); c = .05
        box(.05, .40, .05, F_, x, .21, .17, .008); box(.05, .42, .05, F_, x, .21, -.17, .008); box(.05, .045, .4, F_, x, .3975, 0, .008); box(.045, .04, .3, F_, x, .12, 0, .006)
        for z in (.17, -.17): box(.08, .012, .08, F_, x, .006, z, .003); bolt(x + (.028 if x < 0 else -.028), .012, z, '+y', .008, .006)
        r = Matrix.Rotation(-.12, 3, 'X'); box(.045, .5, .04, F_, x, .655, -.19, .008, r)
    for k in range(3):
        obj(f'SeatSlat_{k + 1}'); z = -.13 + k * .13; m = ('OakSlat', 'OakSlatLight')[k % 2]; box(1.15, .04, .115, m, 0, .44, z, .01)
        for x in (-.5, .5): bolt(x, .46, z, '+y', .011, .004)
    for k in range(2):
        obj(f'BackSlat_{k + 1}'); y = .62 + k * .15; m = ('OakSlatLight', 'OakSlat')[k]; z = -.19 + .024 - (y - .655) * .1206 + .012
        box(1.15, .1, .032, m, 0, y, z, .01, Matrix.Rotation(-.12, 3, 'X'))
        for x in (-.5, .5): bolt(x, y, z + .016, '+z', .011, .004)

def trash_can():
    k = 'BlackPaint'; n = 24 if HI else 18
    obj('CanBody'); lathe([(.19, 0), (.205, .01), (.232, .74), (.24, .75), (.24, .775), (.225, .775)], k, 0, 0, 0, s=n)
    for i in range(24 if HI else 12):                  # pressed ribs round the drum
        a = 2 * math.pi * i / (24 if HI else 12); R = Matrix.Rotation(a, 3, 'Y') @ Matrix.Rotation(.037, 3, 'X').inverted()
        c = Matrix.Rotation(a, 3, 'Y') @ V((0, .375, .2205)); box(.028, .62, .012, k, *c, .003, Matrix.Rotation(a, 3, 'Y') @ Matrix.Rotation(.037, 3, 'X'))
    obj('CanLid', (0, .775, 0)); g = 'PowderCoatDarkGrey'
    lathe([(.225, .772), (.26, .775), (.26, .81), (.25, .822), (.15, .855), (.125, .862), (.112, .858), (.105, .83)], g, 0, 0, 0, s=n); lathe([(.105, .83), (0, .83)], 'Ash', 0, 0, 0, s=n)
    obj('CanLiner'); lathe([(.262, .765), (.264, .755), (.262, .74), (.243, .735)], 'BlackRubber', 0, 0, 0, s=n)
def ash_stand():
    g = 'PowderCoatDarkGrey'; n = 24 if HI else 16
    lathe([(.18, 0), (.18, .012), (.165, .03), (.06, .05), (.045, .06), (.035, .08), (.035, .83), (.05, .84), (.1, .85), (.13, .945), (.137, .96), (.13, .966), (.122, .955)], g, 0, 0, 0, s=n)
    obj('AshSand'); lathe([(.124, .953), (.06, .96), (0, .962)], 'Ash', 0, 0, 0, s=n); obj('Butts')
    rng = random.Random(3)
    for i in range(5): a = i * 1.35; rod(.0055, .03, ('CigaretteFilter', 'CigarettePaper')[i % 2], math.cos(a) * .06, .971, math.sin(a) * .06, s=6)
def bollard():
    y_ = 'YellowPaint'; n = 24 if HI else 18
    obj('BollardPost'); lathe([(.1, .012), (.1, .955), (.095, .985), (.075, 1.015), (.04, 1.028), (0, 1.03)], y_, 0, 0, 0, s=n)
    for y in (.62, .78): obj(f'Band_{int(y * 100)}'); lathe([(.1, y - .026), (.1035, y - .025), (.1035, y + .025), (.1, y + .026)], 'BlackPaint', 0, 0, 0, s=n)
    obj('BollardFlange'); lathe([(.17, 0), (.17, .01), (.165, .014), (.112, .014), (.1, .026)], y_, 0, 0, 0, s=n); bolts_round(0, .014, 0, .14, 4, '+y', .012)
def planter():
    p = 'PlanterConcrete'; h = .425; obj('PlanterPot')
    loops([(-.36, .36, -.36, .36, 0), (-.36, .36, -.36, .36, .035), (-.4, .4, -.4, .4, .04), (-h + .01, h - .01, -h + .01, h - .01, .5), (-h + .01, h - .01, -h + .01, h - .01, .515), (-h, h, -h, h, .52), (-h, h, -h, h, .61), (-h + .01, h - .01, -h + .01, h - .01, .62),
           (-.375, .375, -.375, .375, .62), (-.365, .365, -.365, .365, .61), (-.365, .365, -.365, .365, .565)], '+y', (0, 0, 0), p, .035, 5 if HI else 3)
    for d in ('+z', '-z', '+x', '-x'):                 # a cast panel line on each side
        U, W, D = geo.frame_(d); ring(-.3, .3, -.17, .17, .018, .008, p, d, D * .404 + V((0, .27, 0)), r=.02, n=1, b=.003)
    obj('PlanterSoil'); lathe([(.5, .575), (.3, .592), (0, .6)], 'Soil', 0, 0, 0, s=8) if False else loops([(-.366, .366, -.366, .366, .57), (-.1, .1, -.1, .1, .6)], '+y', (0, 0, 0), 'Soil', .03, 2, True)
    shrub = [((0, .86, 0), .33), ((.19, 1.05, .1), .24), ((-.17, 1.0, -.13), .23), ((-.13, .98, .17), .19), ((.05, 1.24, -.04), .19)]; rng = random.Random(5)
    obj('Shrub', (0, .58, 0)); [blob(c, r * .84, 'LeafCore', 2 if HI else 1, 1, (.7, 1.3)) for c, r in shrub]
    leaves(shrub, 1500 if HI else 520, .085 if HI else .125, ['LeafGreen', 'LeafGreen', 'LeafGreenLight'], rng)
def bike_rack():
    m = 'PowderCoatDarkGrey'; obj('RackBase')
    for s in (-1, 1): box(1.6, .03, .05, m, 0, .015, s * .3, .006, skip='-y')
    for s in (-1, 1): box(.05, .028, .6, m, s * .77, .014, 0, .006, skip='-y'); bolt(s * .77, .028, .18, '+y', .013, .01); bolt(s * .77, .028, -.18, '+y', .013, .01)
    n = 22 if HI else 14
    for k in range(4):
        x = -.6 + k * .4; obj(f'RackHoop_{k + 1}', (x, .02, 0)); tube([(x, .02 + .0 + .335 * math.sin(math.pi * i / n), -.3 * math.cos(math.pi * i / n)) for i in range(n + 1)], .022, m, 12 if HI else 7, 0)
        for s in (-1, 1): flange(.036, .014, m, x, .036, s * .3, s=10)

# ================= boards (the writing is drawn live) =================
def board(w, h, t, frame, face, live, fw=.035, bolts=True):
    def f(y=0):
        obj('Frame'); ring(-w / 2, w / 2, -h / 2, h / 2, fw, t, frame, '+z', (0, y, 0), r=.012, n=2, b=.004)
        obj('Panel'); quad([(-w / 2 + fw, y - h / 2 + fw, t * .5), (w / 2 - fw, y - h / 2 + fw, t * .5), (w / 2 - fw, y + h / 2 - fw, t * .5), (-w / 2 + fw, y + h / 2 - fw, t * .5)], (0, 0, 1), face)
        if bolts: [bolt(x * (w / 2 - fw / 2), y + q * (h / 2 - fw / 2), t, '+z', .008, .005) for x in (-1, 1) for q in (-1, 1)]
        EMPTY[live] = (0, y, t * .5 + .002)
    return f
def notice_board():
    board(1.05, .8, .045, 'BoardWood', 'Cork', 'LIVE_NoticePages', .045, False)(1.6)
    obj('Papers'); rng = random.Random(2)
    for x, y, w, h, c in ((-.29, .16, .29, .36, 'SignWhite'), (.04, .2, .25, .32, 'CigarettePaper'), (.33, .14, .24, .33, 'SignWhite'), (-.26, -.21, .32, .2, 'SignNavyWhite'), (.17, -.19, .36, .22, 'SignWhite')):
        R = Matrix.Rotation(rng.uniform(-.04, .04), 3, 'Z'); z = .0235 + .001 * rng.random(); pts = [R @ V((a * w / 2, b * h / 2, 0)) + V((x, 1.6 + y, z + (.006 if b < 0 else 0))) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        quad(pts, (0, 0, 1), c); lathe([(.008, 0), (.006, .008), (0, .01)], 'PackRed', x, 1.6 + y + h / 2 - .025, z, 'y', 6, Matrix.Rotation(math.pi / 2, 3, 'X'))
        for l in range(5):
            q = R @ V((-.03 * (l % 2), h * (.24 - .14 * l), 0)) + V((x, 1.6 + y, z + .004)); quad([q + V((a * w * (.38 - .05 * (l % 2)), b * .006, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (0, 0, 1), 'EnclosureGrey')

# ================= the smoke area =================
def shelter():
    HW, HD, HB, HF, Y0 = 2.6, 1.75, 2.3, 2.55, .1; G_ = 'PowderCoatGreen'; sl = (HF - HB) / HD; P_ = 'ClearPolycarbonate'
    obj('ShelterPad'); box(HW + .5, Y0, HD + .5, 'Concrete', 0, Y0 / 2, HD / 2, .015, skip='-y')
    for z in (.02, 1.73) if HI else (): pass
    for x in (-HW / 2, HW / 2):
        for z in (0, HD):
            h = (HF if z else HB) - .05; n = f"{'L' if x < 0 else 'R'}{'Front' if z else 'Back'}"
            obj(f'Post_{n}', (x, Y0, z)); box(.07, h, .07, G_, x, Y0 + h / 2, z, .01, skip='-y'); box(.14, .012, .14, G_, x, Y0 + .006, z, .003, skip='-y')
            [bolt(x + a * .052, Y0 + .012, z + b * .052, '+y', .008, .008) for a in (-1, 1) for b in (-1, 1)] if HI else [bolt(x + (.052 if x < 0 else -.052), Y0 + .012, z + b * .052, '+y', .009, .008) for b in (-1, 1)]
    obj('RoofFrame'); box(HW + .09, .08, .08, G_, 0, Y0 + HB - .04, 0, .01); box(HW + .09, .08, .08, G_, 0, Y0 + HF - .04, HD, .01)
    R = Matrix.Rotation(-math.atan2(HF - HB, HD), 3, 'X')
    for x in (-HW / 2, -HW / 6, HW / 6, HW / 2): box(.06 if abs(x) > 1 else .045, .06, math.hypot(HD, HF - HB) - .06, G_, x, Y0 + (HB + HF) / 2 - .035, HD / 2, .008, R)
    obj('PanelFrame'); box(HW - .07, .05, .05, G_, 0, Y0 + .2, 0, .006); L = HD * .62
    for x in (-HW / 2, HW / 2):
        box(.05, .05, HD - .07, G_, x, Y0 + .2, HD / 2, .006); hp = HB - .25; box(.05, hp, .05, G_, x, Y0 + hp / 2, L + .055, .006, skip='-y')
        box(.045, .045, L + .03, G_, x, Y0 + HB - .275, L / 2 + .02, .006)
    box(.045, HB - .28, .04, G_, 0, Y0 + .22 + (HB - .28) / 2, 0, .006)
    obj('BackPanel', (0, Y0, 0), True); hh = HB - .4
    for s in (-1, 1): quad([(s * .02, Y0 + .225, 0), (s * (HW / 2 - .035), Y0 + .225, 0), (s * (HW / 2 - .035), Y0 + .225 + hh - .06 + .05, 0), (s * .02, Y0 + .225 + hh - .01, 0)], (0, 0, 1), P_)
    for i, x in enumerate((-HW / 2, HW / 2)):
        obj('BackPanel' if not HI else f'SidePanel_{i + 1}', (x, Y0, 0), HI); y0, y1 = Y0 + .225, Y0 + HB - .296; quad([(x, y0, .035), (x, y0, L + .03), (x, y1, L + .03), (x, y1, .035)], (1, 0, 0), P_)
    CUR[0] = CUR[1]; obj('PanelClips')
    for x in (-HW / 2, 0, HW / 2):
        for y in (.6, 1.2, 1.8): box(.09 if x == 0 else .05, .03, .012, ST, x + (0 if x == 0 else -.05 * (1 if x > 0 else -1)), Y0 + y, .012 if x == 0 else .02, .003)
    # corrugated see-through roof
    obj('ShelterRoof', (0, Y0 + HB, 0), True); RW, za, zb, w = HW + .3, -.15, HD + .22, 13; n = w * (8 if HI else 4); vs, ns = [], []
    amp = .018
    for i in range(n + 1):
        x = -RW / 2 + RW * i / n; a = i / n * w * 2 * math.pi; dy = amp * w * 2 * math.pi / RW * math.cos(a)
        for z in (za, zb): vs.append((x, Y0 + HB + .05 + z * sl + amp * math.sin(a) - .008, z)); ns.append((-dy, 1, -sl))
    emit(vs, ns, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(n)], 'CorrugatedPolycarbonate')
    obj('RoofScrews')
    for z in (.0, HD / 2, HD):
        for i in range(0, w, 2): x = -RW / 2 + RW * (i + .25) / w; bolt(x, Y0 + HB + .05 + z * sl + amp - .008, z, '+y', .014, .01, 'BlackRubber')
    obj('RoofEdgeTrim')
    for s in (-1, 1): box(.03, .05, math.hypot(zb - za, (zb - za) * sl), G_, s * (RW / 2 + .004), Y0 + HB + .045 + (za + zb) / 2 * sl, (za + zb) / 2, .006, R)
    obj('Gutter'); tube([(-RW / 2, Y0 + HB - .02, -.17), (RW / 2, Y0 + HB - .02, -.17)], .04, G_, 8); tube([(RW / 2 - .12, Y0 + HB - .04, -.17), (RW / 2 - .12, .25, -.17), (RW / 2 - .12, .06, -.24)], .025, G_, 8)
    # sign under the front beam
    obj('ShelterSign'); box(1.3, .24, .025, G_, 0, Y0 + HF - .2, HD, .004); EMPTY['LIVE_ShelterSign'] = (0, Y0 + HF - .2, HD + .0145)
    ring(-.65, .65, -.12, .12, .012, .006, 'SignWhite', '+z', (0, Y0 + HF - .2, HD + .0125), r=.012, n=1, b=.001)
    # the bench along the back panel
    for i, x in enumerate((-.9, 0, .9)):
        obj(f'ShelterBenchLeg_{i + 1}', (x, Y0, .33)); box(.045, .41, .045, G_, x, Y0 + .205, .5, .006); box(.045, .41, .045, G_, x, Y0 + .205, .16, .006); box(.05, .04, .42, G_, x, Y0 + .41, .33, .006); box(.04, .48, .035, G_, x, Y0 + .67, .1, .006)
        for z in (.16, .5): box(.08, .01, .08, G_, x, Y0 + .005, z, .002)
    for k in range(3):
        obj(f'ShelterSeatSlat_{k + 1}'); z = .2 + k * .13; box(2.1, .035, .115, ('WeatheredSlat', 'WeatheredSlatLight')[k % 2], 0, Y0 + .448, z, .008)
        for x in (-.9, 0, .9): bolt(x, Y0 + .4655, z, '+y', .01, .004)
    for k in range(2):
        obj(f'ShelterBackSlat_{k + 1}'); y = Y0 + .64 + k * .17; box(2.1, .1, .03, ('WeatheredSlatLight', 'WeatheredSlat')[k], 0, y, .133, .008)
        for x in (-.9, 0, .9): bolt(x, y, .148, '+z', .01, .004)
def butt_wall():
    n = S14; obj('Bracket'); box(.12, .18, .028, ST, 0, .95, .017, .005); [bolt(s * .045, 1.02, .031, '+z', .008, .005) for s in (-1, 1)]
    obj('Tube'); lathe([(.05, .645), (.066, .65), (.075, .67), (.075, 1.095), (.079, 1.1), (.079, 1.112), (.075, 1.117), (.062, 1.16), (.04, 1.172), (.034, 1.168), (.034, 1.15), (0, 1.15)], ST, 0, 0, .115, s=n)
    lathe([(.0765, .70), (.0765, .712)], SD, 0, 0, .115, s=n); obj('Hole'); lathe([(.033, 1.1515), (0, 1.1515)], 'BlackPaint', 0, 0, .115, s=n)
    obj('Lock'); rod(.012, .012, SD, 0, .9, .194, 'z', 8); obj('Stub'); box(.05, .05, .012, 'EnclosureGrey', 0, 1.0, .187, .002)
def butt_post():
    n = 24 if HI else 18; lathe([(.19, 0), (.19, .02), (.175, .04), (.135, .045)], 'BlackPaint', 0, 0, 0, s=n)
    obj('Body'); lathe([(.13, .04), (.13, .57), (.134, .575), (.134, .625), (.13, .63), (.13, .70)] + [(.13 * math.cos(a), .70 + .13 * math.sin(a)) for a in [math.pi / 2 * k / 6 for k in range(1, 6)]] + [(.031, .829), (.031, .81), (0, .81)], ST, 0, 0, 0, s=n)
    obj('Band'); lathe([(.1305, .575), (.136, .578), (.136, .622), (.1305, .625)], 'BlackPaint', 0, 0, 0, s=n); obj('Hole'); lathe([(.03, .812), (0, .812)], 'BlackPaint', 0, 0, 0, s=12)
    obj('Lock'); rod(.013, .012, SD, 0, .5, .134, 'z', 8); lathe([(.132, .1), (.132, .112)], SD, 0, 0, 0, s=n)
def disconnect():
    e = 'EnclosureGrey'; obj('Box'); box(.36, .46, .13, e, 0, 1.95, .068, .012, skip='-z'); obj('Door', (-.18, 1.95, .133)); plate(-.172, .172, -.222, .222, .03, e, '+z', (0, 1.95, .133), .008, .012, 2)
    for y in (1.8, 2.1): rod(.009, .07, SD, -.18, y, .145, s=8)
    obj('Handle', (.13, 1.95, .163), False); box(.045, .13, .012, SD, .13, 1.95, .167, .004); box(.028, .1, .03, 'PackRed', .13, 1.96, .185, .006)
    obj('Label'); box(.12, .08, .004, 'YellowPaint', -.02, 2.08, .165, 0); box(.1, .012, .002, 'BlackPaint', -.02, 2.095, .168, 0); box(.07, .008, .002, 'BlackPaint', -.02, 2.07, .168, 0)
    obj('Conduit')
    for y0, y1 in ((2.18, 3.68), (.01, 1.72)):
        tube([(-.08, y0, .06), (-.08, y1, .06)], .022, ST, 10); 
        rod(.032, .035, SD, -.08, 2.2 if y0 > 1 else 1.7, .06, s=10)
        for t in (.3, .8): y = y0 + (y1 - y0) * t; box(.09, .022, .012, SD, -.08, y, .008, .003); lathe([(.0245, y - .011), (.0245, y + .011)], SD, -.08, 0, .06, s=10); box(.05, .022, .03, SD, -.08, y, .025, .002)
    lathe([(.034, 0), (.034, .02), (0, .03)], SD, -.08, 3.68, .06, s=10)
def coffee_can():
    n = 20 if HI else 16; lathe([(.07, 0), (.075, .004), (.075, .03), (.073, .034), (.075, .038), (.075, .15), (.078, .154), (.078, .16), (.072, .16), (.07, .145), (.0, .145)], 'CopperPipe', 0, 0, 0, s=n); obj('Label'); lathe([(.0755, .045), (.0765, .046), (.0765, .13), (.0755, .131)], 'CanBandRed', 0, 0, 0, s=n)
    obj('Ash'); lathe([(.07, .147), (.03, .152), (0, .15)], 'Ash', 0, 0, 0, s=n); obj('Butts'); rng = random.Random(4)
    for k in range(5): butt(Matrix.Rotation(k * 1.9, 3, 'Y') @ Matrix.Rotation(rng.uniform(.3, 1.2), 3, 'Z'), V((math.cos(k * 1.9) * .04, .163, math.sin(k * 1.9) * .04)))
def butt(R=Matrix.Identity(3), at=V((0, 0, 0))):       # a smoked-down cigarette along x
    for m, a, b, r in (('CigarettePaper', -.019, .003, .0053), ('CigaretteFilter', .003, .019, .0056)):
        n = 10 if HI else 6; vs = []; ns = []
        for x in (a, b):
            for k in range(n): t = 2 * math.pi * k / n; d = V((0, math.cos(t), math.sin(t))); vs.append(at + R @ (d * r + V((x, 0, 0)))); ns.append(R @ d)
        emit(vs, ns, [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)], m)
        e = a if a < 0 else b; c = [at + R @ (V((0, math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n))) * r + V((e, 0, 0))) for k in range(n)]; emit(c, [R @ V((1 if e > 0 else -1, 0, 0))] * n, [list(range(n))], 'Ash' if a < 0 else m)
def cigarette_butt(): butt(at=V((0, .0058, 0)))
def crate():                                           # .34 x .29 x .34, upside down: solid grid on top, handles in two sides
    m, w, h = 'CratePlasticBlue', .34, .29; t = .012
    for sx in (-1, 1):
        for sz in (-1, 1): box(.03, h, .03, m, sx * (w / 2 - .015), h / 2, sz * (w / 2 - .015), .006)
    N = 5
    for d in range(4):
        R = Matrix.Rotation(d * math.pi / 2, 3, 'Y')
        def b(sx, sy, sz, x, y, z): c = R @ V((x, y, z)); box(sx, sy, sz, m, *c, .003, R)
        for y, hh in ((.012, .024), (.095, .014), (.175, .014), (.272, .036)): b(w - .06, hh, t, 0, y, w / 2 - t / 2)
        for k in range(1, N):
            x = -w / 2 + .03 + (w - .06) * k / N; hole = d % 2 == 0 and k in (2, 3); b(.012, .235 if not hole else .165, t * .8, x, .14 if not hole else .1, w / 2 - t / 2)
    for k in range(1, 6): x = -w / 2 + w * k / 6; box(.012, .012, w - .03, m, x, h - .008, 0, .003); box(w - .03, .01, .012, m, 0, h - .009, x, .003)
def bucket():                                          # upside down
    n = 28 if HI else 20; m = 'BucketOrange'
    lathe([(.15, 0), (.158, .004), (.158, .035), (.151, .04), (.151, .06), (.157, .064), (.157, .078), (.149, .083), (.127, .352), (.12, .36), (.112, .36), (.108, .355), (0, .355)], m, 0, 0, 0, s=n)
    obj('Bail'); pts = [(math.cos(a) * .165, .05 - .03 * math.sin(a) , math.sin(a) * .165) for a in [math.pi * k / 10 for k in range(11)]]; tube(pts, .0025, SD, 5, 0)
    for s in (-1, 1): box(.012, .03, .03, m, s * .157, .05, 0, .004)
def condenser():                                       # .9 x .88 x .9 on a 1.1 m pad, lines into the wall (.75 m behind the middle)
    p = 'CondenserPaint'; h = .39; obj('Pad'); box(1.1, .1, 1.1, 'Concrete', 0, .05, 0, .012, skip='-y')
    obj('CoilCore'); box(.84, .7, .84, 'BlackPaint', 0, .49, 0, 0, skip='-y +y'); obj('Cabinet')
    box(.9, .06, .9, p, 0, .13, 0, .01, skip='-y'); box(.9, .07, .9, p, 0, .845, 0, .012)
    for sx in (-1, 1):
        for sz in (-1, 1): box(.07, .66, .07, p, sx * .415, .48, sz * .415, .01, skip='-y +y')
    N = 15 if HI else 11
    for d in range(4):
        R = Matrix.Rotation(d * math.pi / 2, 3, 'Y'); T = R @ Matrix.Rotation(-.5, 3, 'X')
        if d == 1: continue
        obj(f'Louvres_{d + 1}')
        for k in range(N): c = R @ V((0, .19 + .6 * k / (N - 1), .432)); box(.77, .006, .032, p, *c, .001, T)
    obj('ServicePanel'); plate(-.38, .38, -.32, .32, .03, p, '+x', (.42, .485, 0), .008); [bolt(.45, .485 + y, z, '+x', .008, .005) for y in (-.29, .29) for z in (-.34, .34)]; box(.004, .1, .16, 'SignWhite', .452, .62, .15, 0)
    obj('FanWell'); lathe([(.36, .881), (.36, .893), (.35, .9), (.34, .893), (.34, .86)], p, 0, 0, 0, s=24); lathe([(.34, .8815), (0, .8815)], 'BlackPaint', 0, 0, 0, s=24)
    obj('Fan', (0, .884, 0), True)
    for k in range(4):                                  # blades show between the guard rings
        a = k * math.pi / 2; vs = []
        for t, r in ((.28, .1), (.75, .32), (.12, .33), (0, .07)): vs.append((math.cos(a + t) * r, .883 + .012 * (1 - t), math.sin(a + t) * r))
        emit(vs, [(0, 1, 0)] * 4, [[0, 1, 2, 3]], 'EnclosureGrey')
    lathe([(.07, .884), (.065, .897), (0, .898)], 'EnclosureGrey', 0, 0, 0, s=12)
    obj('FanGuard')
    for r in ((.09, .13, .17, .21, .25, .29, .33) if HI else (.12, .19, .26, .33)): tube([(r * math.cos(a), .906, r * math.sin(a)) for a in [2 * math.pi * k / 20 for k in range(21)]], .003, SD, 4, 0)
    for k in range(4): a = k * math.pi / 4; box(.7, .006, .006, SD, 0, .911, 0, .001, Matrix.Rotation(a, 3, 'Y'))
    lathe([(.06, .908), (.055, .918), (0, .92)], p, 0, 0, 0, s=14)
    obj('Refrigerant Lines'.replace(' ', ''))
    for x, r, m in ((-.08, .014, 'CopperPipe'), (.08, .024, 'BlackRubber')): tube([(x, .4, -.44), (x, .4, -.7), (x, 1.62, -.7)], r, m, 8, .08)
    obj('LineCover'); box(.24, .14, .1, p, 0, 1.64, -.7, .01, skip='-z'); obj('LineClamps'); [box(.24, .025, .012, SD, 0, y, -.72 + .012, .002) for y in (.8, 1.25)]
    obj('WhipDisconnect'); box(.16, .24, .09, 'EnclosureGrey', .33, 1.2, -.705, .008, skip='-z'); tube([(.33, 1.08, -.69), (.33, .5, -.69), (.33, .42, -.46)], .012, 'BlackRubber', 6, .1)
def weeds(seed, n, hmax):
    def f():
        rng = random.Random(seed); sg = 5 if HI else 3
        for i in range(n * (2 if HI else 1)):
            a = rng.uniform(0, 6.28); h = hmax * rng.uniform(.45, 1); b = rng.uniform(.25, .7) * h; w = rng.uniform(.006, .011) * (1 + hmax); r0 = rng.uniform(0, .05); o = V((math.cos(a) * r0, 0, math.sin(a) * r0)); d = V((math.cos(a), 0, math.sin(a))); s = V((-d.z, 0, d.x)); m = rng.choice(('WeedGreen', 'WeedGreen', 'WeedOlive')); vs, ns, cs = [], [], []
            for k in range(sg):
                t = k / sg; c = o + d * b * t * t + V((0, h * (t - .25 * t * t) / .75, 0)); q = w * (1 - t * .75) * (1 + 1.2 * t * (1 - t)); vs += [c - s * q, c + s * q]; ns += [V((0, 1, 0)) + d * .3 - s * .4, V((0, 1, 0)) + d * .3 + s * .4]; cs += [.62 + .5 * t] * 2
            vs.append(o + d * b + V((0, h, 0))); ns.append(V((0, 1, 0)) + d * .3); cs.append(1.15); e = len(vs) - 1
            emit(vs, ns, [[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2] for k in range(sg - 1)] + [[e - 2, e - 1, e]], m, None, cs)
        if seed % 2 == 0:                              # a couple of flat rosette leaves
            for i in range(6): a = i * 1.05; d = V((math.cos(a), 0, math.sin(a))); s = V((-d.z, 0, d.x)); L = hmax * .35; emit([d * .01, d * L * .55 + s * L * .2 + V((0, .03, 0)), d * L + V((0, .012, 0)), d * L * .55 - s * L * .2 + V((0, .03, 0))], [(0, 1, 0)] * 4, [[0, 1, 2], [0, 2, 3]], 'WeedGreen', None, [.6, .9, 1.1, .9])
    return f

# ================= hand-held smoke-break things (real size) =================
def cigarette():                                       # along +z from the fingers; the game shrinks nothing: 84 mm
    n = 14 if HI else 10; Z = geo.AX['z']
    obj('Filter'); lathe([(0, -.011), (.005, -.011), (.005, .011)], 'CigaretteFilter', 0, 0, 0, 'z', n, Matrix.Rotation(math.pi / 2, 3, 'X')); obj('Paper'); lathe([(.0048, .011), (.0048, .073)], 'CigarettePaper', 0, 0, 0, 'z', n, Matrix.Rotation(math.pi / 2, 3, 'X')); lathe([(.00485, .0705), (.0049, .073), (.0035, .075)], 'Ash', 0, 0, 0, 'z', n, Matrix.Rotation(math.pi / 2, 3, 'X'))
    obj('Cigarette_Ember', (0, 0, .074), True); lathe([(.0046, .0735), (.0038, .0765), (.002, .0785), (0, .079)], 'Ember', 0, 0, 0, 'z', n, Matrix.Rotation(math.pi / 2, 3, 'X'))
def pack():
    obj('PackBox'); box(.058, .062, .022, 'PackCard', 0, -.013, 0, .0015); obj('PackLid', (0, .018, -.011)); box(.0585, .026, .0225, 'PackRed', 0, .031, 0, .0015); box(.056, .001, .0232, 'PackCard', 0, .0178, 0, 0)
    obj('PackSeal'); box(.018, .02, .0006, 'PackCard', 0, .034, .0114, 0); box(.03, .004, .0004, 'PackRed', 0, -.01, .0112, 0); box(.022, .003, .0004, 'EnclosureGrey', 0, -.02, .0112, 0)
def lighter():
    obj('LighterBody'); loops([(-.011, .011, -.005, .005, -.03), (-.012, .012, -.006, .006, -.028), (-.012, .012, -.006, .006, .029), (-.0115, .0115, -.0055, .0055, .03)], '+y', (0, 0, 0), 'LighterBlue', .005, 4, True)
    quad([(-.011, -.03, -.004), (.011, -.03, -.004), (.011, -.03, .004), (-.011, -.03, .004)], (0, -1, 0), 'LighterBlue')
    obj('LighterHood'); loops([(-.011, .004, -.0055, .0055, .03), (-.011, .004, -.0055, .0055, .042), (-.0095, .0025, -.004, .004, .043)], '+y', (0, 0, 0), 'ChromeCap', .004, 3, True)
    obj('LighterWheel', (.0065, .034, 0)); rod(.0042, .006, 'ChromeCap', .0065, .035, 0, 'z', 12); obj('LighterButton'); box(.007, .003, .008, 'PackRed', .0095, .0305, 0, .001); EMPTY['LIVE_Flame'] = (-.003, .055, 0)

# ================= paving =================
AT = 7.0                                               # metres per repeat of the asphalt picture
def rect(x0, x1, z0, z1, y, mat, skirt=0, wuv=(0, 0)):
    q = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]; quad(q, (0, 1, 0), mat, [((x + wuv[0]) / AT, -(z + wuv[1]) / AT) for x, _, z in q])
    if skirt:
        for a, b, n in ((0, 1, (0, 0, -1)), (1, 2, (1, 0, 0)), (2, 3, (0, 0, 1)), (3, 0, (-1, 0, 0))):
            A, C = V(q[a]), V(q[b]); o = V(n) * skirt * .8 - V((0, skirt, 0)); quad([A, C, C + o, A + o], V(n) + V((0, .8, 0)), mat, [((p.x + wuv[0]) / AT, -(p.z + wuv[1]) / AT) for p in (A, C, C + o, A + o)])
def paint(x0, x1, z0, z1, y, mat, rng, wear=0):
    """A painted line: a thin raised strip; worn ones have slightly ragged long edges."""
    n = max(1, int(max(x1 - x0, z1 - z0) / (.25 if HI else 1.0))) if wear else 1; lx = x1 - x0 > z1 - z0; L, R = [], []
    for i in range(n + 1):
        t = i / n; j, k = (rng.uniform(0, wear) for _ in 'ab')
        if lx: L.append((x0 + (x1 - x0) * t, y, z0 + j)); R.append((x0 + (x1 - x0) * t, y, z1 - k))
        else: L.append((x0 + j, y, z0 + (z1 - z0) * t)); R.append((x1 - k, y, z0 + (z1 - z0) * t))
    c = [rng.uniform(.88, 1.05) for _ in range(n + 1)]
    emit(L + R, [(0, 1, 0)] * (2 * n + 2), [[i, i + 1, n + 2 + i, n + 1 + i] for i in range(n)], mat, None, c + c)
def seal(pts, w, y, rng):
    P = [V((p[0], y, p[1])) for p in pts]; vs = []
    for i, p in enumerate(P): t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); s = V((-t.z, 0, t.x)) * w * rng.uniform(.35, .65); vs += [p - s, p + s]
    emit(vs, [(0, 1, 0)] * len(vs), [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(P) - 1)], 'CrackSealer')
def drain(x, z, y):
    ring(-.35, .35, -.35, .35, .05, .006, SD, '+y', (x, y, z), 0, .01, 1, .002)
    box(.6, .002, .6, 'BlackPaint', x, y + .001, z, 0, skip='-y'); [box(.02, .004, .6, SD, x - .27 + .06 * i, y + .004, z, 0, skip='-y') for i in range(10)]
STALL, ROWA, ROWB = 2.7, (8, 13), (19.5, 24.5)
def parking_lot():                                     # origin: ground level under the middle of the front door; z = metres out from the wall
    rng = random.Random(8); W = 'LinePaintWhite'; Y = .006
    obj('LotAsphalt'); rect(-19.6, 19.6, 6.2, 28.2, 0, 'AsphaltLot', .08)
    obj('LotGutter'); rect(-19.6, 19.6, 6.0, 6.2, .001, 'ConcreteLight')     # a flush concrete strip where the lot meets the building's apron
    obj('Walkway')
    for i in range(3): z0 = 3.52 + i * 1.366; box(4.38, .03, 1.35, 'ConcreteLight', 0, -.008, z0 + .675, .008, skip='-y')
    obj('Crosswalk'); a = -1.5
    while a <= 1.51: paint(a - .18, a + .18, *ROWA, Y, W, rng, .012); a += .6
    obj('StallLines')
    for k in range(6):
        for s in (-1, 1):
            a = s * (1.6 + k * STALL)
            if abs(a) > 17: continue
            if abs(a) > 1.7: paint(a - .06, a + .06, *ROWA, Y, W, rng, .008)
            paint(a - .06, a + .06, *ROWB, Y, W, rng, .008)
    for b in (ROWA[0], ROWB[1]): paint(-16.6, 16.6, b - .06, b + .06, Y + .0015, W, rng, .008)
    obj('CrackSeal')
    for x, z, dx, dz, n in ((-19, 15.1, .9, .06, 14), (3.4, 17.9, .8, -.05, 12), (9.6, 6.4, .06, .9, 10), (-11.3, 18.6, -.05, .85, 11), (17.6, 9, .1, .8, 16)):
        p = [(x, z)]
        for i in range(n): x += dx + rng.uniform(-.22, .22); z += dz + rng.uniform(-.2, .2); p.append((x, z))
        seal([q for q in p if abs(q[0]) < 19.5 and 6.3 < q[1] < 28.1], .05, .003, rng)
    obj('StormDrains'); drain(-8, 16.25, .001); drain(8, 16.25, .001)
def stall_kit():                                       # one stall: a line on its left, repeat every 2.7 m
    rng = random.Random(1); paint(-.06, .06, 0, 5, .006, 'LinePaintWhite', rng, .008)
def crosswalk_bar(): paint(-.18, .18, 0, 5, .006, 'LinePaintWhite', random.Random(2), .012)
def asphalt_tile(): rect(-3.5, 3.5, -3.5, 3.5, 0, 'Asphalt')
def road_lane():                                       # 9 m wide, 7 m long, one 3 m dash; repeat along z every 7 m, side by side every 9 m
    rect(-4.5, 4.5, -3.5, 3.5, 0, 'AsphaltLane'); obj('LaneDash'); paint(-.11, .11, 0, 3, .008, 'LinePaintYellow', random.Random(6), .012)
    if HI: obj('LaneCrackSeal'); rng = random.Random(9); seal([(-3.1 + rng.uniform(-.1, .1), -3.5 + i * .5) for i in range(15)], .04, .004, rng)
def site_paving():                                     # the apron round both buildings and the truck courts, in the game's own world metres
    for i, p in enumerate(q for q in SITE if q['kind'] in ('pave', 'paveC')):
        obj(('Apron' if p['kind'] == 'pave' else 'TruckCourt') + f'_{i + 1}'); rect(p['x0'], p['x1'], p['z0'], p['z1'], p['y'], 'Asphalt', 0)
SITE = json.load(open(os.path.join(HERE, 'site.json')))

A = {'lot-light': lambda: lamp(.9), 'lot-light-post-top': lambda: lamp(0), 'wall-light': wall_light, 'entrance-planter': planter, 'entrance-bench': bench, 'trash-can': trash_can, 'ash-stand': ash_stand, 'bollard': bollard, 'bike-rack': bike_rack, 'door-mat': door_mat,
     'entrance-sign-board': lambda: board(2.3, .43, .03, 'PowderCoatDarkGrey', 'SignBlue', 'LIVE_EntranceSign', .02)(), 'safety-sign-board': lambda: board(.76, .94, .02, 'PowderCoatDarkGrey', 'SignWhite', 'LIVE_SafetySign', .02)(1.6), 'notice-board': notice_board,
     'smoke-shelter': shelter, 'smoking-sign-board': lambda: board(.56, .7, .02, 'EnclosureGrey', 'SignWhite', 'LIVE_SmokingSign', .02)(1.85), 'butt-receptacle-wall': butt_wall, 'butt-receptacle-post': butt_post, 'electrical-disconnect': disconnect, 'coffee-can': coffee_can, 'milk-crate': crate, 'bucket': bucket, 'ac-condenser': condenser,
     'weed-tuft-a': weeds(1, 9, .3), 'weed-tuft-b': weeds(2, 7, .2), 'cigarette-butt': cigarette_butt, 'cigarette': cigarette, 'cigarette-pack': pack, 'lighter': lighter,
     'parking-lot': parking_lot, 'stall-line': stall_kit, 'crosswalk-bar': crosswalk_bar, 'asphalt-tile': asphalt_tile, 'road-lane': road_lane, 'site-paving': site_paving}

# ================= to Blender =================
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; MATS = {}
def material(n):
    if n in MATS: return MATS[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; I = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED').inputs; m.use_backface_culling = True
    def base(c, me, r): I['Base Color'].default_value = (*c, 1); I['Metallic'].default_value = me; I['Roughness'].default_value = r
    if n in (MATTE, METAL, 'Foliage') or (n in MAT and MAT[n][3] == 'Foliage'):
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; base((1, 1, 1), .55 if n == METAL else 0, .42 if n == METAL else .82); nt.links.new(a.outputs[0], I['Base Color']); m.use_backface_culling = n in (MATTE, METAL)
    elif n in MAT: base(col(MAT[n][0]), MAT[n][1], MAT[n][2])
    else:
        c, a = SPECIAL[n]; c = col(c)
        if 'Lens' in n or n == 'Ember': base((.05, .05, .05), 0, .4); I['Emission Color'].default_value = (*c, 1); I['Emission Strength'].default_value = 1
        elif 'Poly' in n: base(c, 0, .15 if 'Clear' in n else .35); I['Alpha'].default_value = a; m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
        else:
            base(c, 0, .93); im = bpy.data.images.get('AsphaltTile') or bpy.data.images.load(os.path.join(HERE, 'asphalt.jpg')); im.name = 'AsphaltTile'; im.pack() if not im.packed_file else None
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*c, 1)
            if HI: u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = 'Tiling'; nt.links.new(u.outputs[0], t.inputs[0])
            nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], I['Base Color'])
    MATS[n] = m; return m
info, gx, gz, rowh = {}, 0, 0, 0
for name, fn in A.items():
    if only and name not in only: continue
    nm = ''.join(w.capitalize() for w in name.split('-')); start(nm); fn(); bufs = [b for b in OBJ.values() if b.f]
    coll = bpy.data.collections.new(nm); sc.collection.children.link(coll); root = bpy.data.objects.new(nm + '_Root' if any(b.name == nm for b in bufs) else nm, None); root.empty_display_size = .2; coll.objects.link(root); objs = []; lo, hi, tris, ms = V((9e9,) * 3), V((-9e9,) * 3), 0, set()
    for b in bufs:
        me = bpy.data.meshes.new(b.name); me.from_pydata([B(p - b.org) for p in b.v], [], b.f); names = [(n if HI or n not in MAT else MAT[n][3]) for n in b.m]; slots = sorted(set(names)); ms |= set(slots)
        for s in slots: me.materials.append(material(s))
        me.polygons.foreach_set('material_index', [slots.index(n) for n in names]); me.polygons.foreach_set('use_smooth', [True] * len(b.f))
        tex = any(n.startswith('Asphalt') for n in b.m)
        if HI: me.uv_layers.new(name='UVMap')
        if HI or tex:
            uv = me.uv_layers.new(name='Tiling' if HI else 'UVMap')
            for l in me.loops: uv.data[l.index].uv = b.uv[l.vertex_index]
        if any(s in (MATTE, METAL, 'Foliage') or (s in MAT and MAT[s][3] == 'Foliage') for s in slots):
            ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
            for i, c in enumerate(b.c): ca.data[i].color = (*c, 1)
        me.normals_split_custom_set_from_vertices([B(n) for n in b.n]); me.update(); me.calc_loop_triangles(); tris += len(me.loop_triangles)
        full = b.name if not HI or b.name.startswith(nm) else nm + '_' + b.name; me.name = full; o = bpy.data.objects.new(full, me); o.location = B(b.org); o.parent = root; coll.objects.link(o); objs.append(o)
        for p in b.v: lo = V(map(min, lo, p)); hi = V(map(max, hi, p))
        bad = sum(p.area < 1e-10 for p in me.polygons)
        if bad: print('zero-area', name, b.name, bad)
    for n, p in EMPTY.items(): e = bpy.data.objects.new(n + '_' + nm if HI else n, None); e.empty_display_size = .1; e.location = B(p); e.parent = root; coll.objects.link(e); objs.append(e)
    info[name] = dict(tris=tris, objects=[o.name for o in objs], mats=sorted(ms), draws=sum(len(o.data.materials) for o in objs if o.data), size=[round(c, 3) for c in hi - lo], lo=[round(c, 3) for c in lo])
    bpy.ops.object.select_all(action='DESELECT')
    if HI:
        for o in objs:
            if not o.data: continue
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
        if name != 'site-paving':                      # set out side by side so nothing overlaps in the file
            w = hi.x - lo.x
            if gx + w > 45: gx = 0; gz += rowh + 2; rowh = 0
            root.location = B((gx - lo.x, 0, gz - lo.z)); gx += w + 1; rowh = max(rowh, hi.z - lo.z)
        else: root.location = B((0, 0, 150))
    else:
        root.select_set(True); [o.select_set(True) for o in objs]
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', use_selection=True, export_yup=True, export_vertex_color='MATERIAL', export_image_format='JPEG', export_jpeg_quality=80)
        for o in objs + [root]: o.name = '_done_' + o.name                      # so the next object can use the same part names
    print(name, tris, len(objs), info[name]['draws'], info[name]['size'])
if HI: sc.unit_settings.system = 'METRIC'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'outside-source.blend'), compress=True)
if not only: json.dump(info, open(os.path.join(HERE, 'work', 'info-hi.json' if HI else 'info.json'), 'w'))
print('total', sum(i['tris'] for i in info.values()))
