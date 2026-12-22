"""The sit-down three-wheel electric forklift with twin blue forks. Forks point +z, driver's right hand is -x, origin on the floor
at the game's spot (js/scene.js forkliftModel). cab=True: the one the player sits in (every control its own part)."""
import lib as L
from lib import *
Y, G, K, B, ST = 'ForkliftYellow', 'PaintedSteelGrey', 'BlackPaint', 'ForkBlue', 'BrightSteel'
WHEEL, WROT = (0, 1.61, -.131), -2.18                  # steering wheel where the game puts it: between the driver's hands
C0 = .12                                               # carriage height the model is made at
def stay_back(at, d):
    U, W, D = L.frame_(d); at = V(at)
    for r, m, h in ((.17, 'SignWhite', .0015), (.155, 'SignRed', .0022)):
        q = [at + (U * math.cos(math.pi / 8 + i * math.pi / 4) + W * math.sin(math.pi / 8 + i * math.pi / 4)) * r + D * h for i in range(8)]; emit(q, [D] * 8, [list(range(8))], m)
    text('Stay\nBack\n10 Feet', .068, 'SignWhite', at, d, .003, .85)
def body(cab):
    HI = L.HI; part('Forklift_Body')
    # chassis: frame band, footwell floor, front wall, leg shields, drive wheel arches
    prism([(-.86, .26, .02), (-.86, .53), (-.165, .53), (-.165, .43), (.745, .43), (.745, .27, .02)], 'x', -.415, .415, Y, .01)
    for s in (-1, 1): prism([(-.86, .26, .02), (-.86, .53), (-.17, .53), (-.17, .26, .02)], 'x', *sorted((s * .41, s * .57)), Y, .012)
    prism([(-.41, .42), (.41, .42), (.41, 1.0), (-.41, 1.0)], 'z', .69, .745, Y, .006)
    for s in (-1, 1):
        prism([(-.165, .40), (-.165, .50), (.10, .55, .12), (.25, .97, .10), (.745, 1.0, .03), (.745, .40)], 'x', *sorted((s * .385, s * .424)), Y, .008)
        prism([(.135, .665), (.25, .985, .10), (.40, 1.025, .06), (.745, 1.025, .05), (.745, .70, .0), (.70, .665, .0)], 'x', *sorted((s * .40, s * .575)), Y, .014)
        arc = lambda r, a0, a1, n: [(.52 + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), .30 + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        n = 18 if HI else 9; prism(arc(.372, 38, 178, n) + arc(.337, 178, 38, n), 'x', *sorted((s * .42, s * .655)), Y, .008)
        sub('Forklift_Steps'); x = s * .545; box(.25, .03, .25, K, x, .385, -.03, .006); box(.03, .1, .2, K, s * .43, .33, -.03, .004)
        for k in range(5 if HI else 3): box(.23, .008, .014, SD, x, .404, -.12 + k * (.045 if HI else .09), .002)
        sub('Forklift_Body')
    sub('Forklift_FloorMat'); box(.76, .012, .80, 'BlackRubber', 0, .436, .28, .004)
    if HI:
        for k in range(19): box(.70, .005, .012, 'BlackRubber', 0, .444, -.08 + k * .04, .002)
    # battery box and the hood over it
    sub('Forklift_BatteryBox', (0, .72, -.51)); box(1.10, .42, .67, G, 0, .73, -.515, .012)
    for s in (-1, 1):
        d = '+x' if s > 0 else '-x'; at = (s * .55, .73, -.515)
        plate(-.30, .30, -.175, .175, .012, G, d, at, .005, .02, 3)
        for z in (-.70, -.33): box(.012, .035, .11, K, s * .562, .86, z, .003)                # hand slots
        for z in (-.79, -.24):
            for y in (.57, .89): bolt(s * .562, y, z, d, .011, .007)
        if cab or HI: text('24 V Battery', .036, 'BlackPaint', (s * .5625, .70, -.515), d, .001)
    sub('Forklift_BatteryPlug', (.57, .62, -.72)); box(.05, .06, .10, 'RedHandle', .575, .605, -.72, .008); tube([(.58, .605, -.67), (.60, .60, -.58), (.60, .53, -.52), (.555, .49, -.52)], .011, 'BlackRubber', 8, .04)
    sub('Forklift_Hood', (0, .94, -.6)); prism([(-.593, -1.04, .06), (.593, -1.04, .06), (.593, -.145, .05), (-.593, -.145, .05)], 'y', .94, 1.022, Y, .016)
    box(.16, .02, .012, K, 0, .975, -.143, .003)                                             # hood release
    # counterweight: one cast block with rounded corners, a cast line, tail lamps, vents, tow pin
    sub('Forklift_Counterweight', (0, .26, -1.0)); r = .15; q = lambda i, h: (-.562 + i, .562 - i, .80, 1.298 - i, h, r - i * .5)
    loops([q(.05, .245), q(.018, .27), q(0, .30), q(0, .505), q(.012, .515), q(.012, .53), q(0, .54), q(0, 1.0), q(.006, 1.03), q(.025, 1.055), q(.06, 1.068)], '+y', (0, 0, 0), Y, r, 7 if HI else 3, cap=True)
    prism([(-.35, -1.24, .03), (.35, -1.24, .03), (.35, -1.0, .03), (-.35, -1.0, .03)], 'y', 1.066, 1.078, K, .005)
    for k in range(9 if HI else 5): box(.62, .008, .012, 'BlackRubber', 0, 1.08, -1.21 + k * (.022 if HI else .042), .002)
    for s in (-1, 1): lathe([(.03, 0), (.03, .012), (.014, .02), (.014, .05), (0, .055)], SD, s * .43, 1.066, -1.12, s=10)    # lifting eyes
    sub('Forklift_RearBumper', (0, .46, -1.3)); prism([(-.44, .425, .02), (.44, .425, .02), (.44, .495, .02), (-.44, .495, .02)], 'z', -1.336, -1.29, 'BlackRubber', .012)
    box(.16, .11, .02, K, 0, .355, -1.30, .004); rod(.012, .16, ST, 0, .355, -1.322, s=8); lathe([(.02, 0), (.02, .012), (0, .016)], ST, 0, .433, -1.322, s=8)
    sub('Forklift_TailLamps', (0, .95, -1.3))
    for s in (-1, 1): box(.13, .06, .02, K, s * .33, .95, -1.299, .006); box(.07, .04, .012, 'LampRed', s * .345, .95, -1.309, .004); box(.035, .04, .012, 'LampWhite', s * .285, .95, -1.309, .004)
    sub('Forklift_StayBackSigns', (0, .74, -1.05)); stay_back((0, .74, -1.298), '-z'); stay_back((.562, .74, -1.045), '+x'); stay_back((-.562, .74, -1.045), '-x')
    if HI or cab: plate(-.05, .05, -.03, .03, .002, SD, '+x', (.576, .86, .60), .001); text('Max 2000 kg', .013, K, (.5785, .86, .60), '+x')
    # seat
    sub('Forklift_Seat', (0, 1.02, -.45)); V_ = 'SeatVinyl'; box(.42, .05, .42, K, 0, 1.035, -.45, .008); rake = R(-.10, 'X')
    for s in (-1, 1): rod(.012, .40, SD, s * .17, 1.018, -.45, 'z', 6)
    pillow(.34, .10, .45, V_, 0, 1.075, -.44, .05, .035); pillow(.075, .13, .43, V_, .2, 1.09, -.44, .035, .03); pillow(.075, .13, .43, V_, -.2, 1.09, -.44, .035, .03)
    with T(0, 1.10, -.685, rake):
        with T(0, .27, 0, R(math.pi / 2, 'X')): pillow(.33, .10, .50, V_, 0, 0, 0, .07, .035); pillow(.08, .13, .46, V_, .195, .008, 0, .035, .035); pillow(.08, .13, .46, V_, -.195, .008, 0, .035, .035)
        prism([(-.215, 0, .05), (.215, 0, .05), (.18, .52, .09), (-.18, .52, .09)], 'z', -.075, -.04, 'BlackPlastic', .012)
        if HI:
            for y in (.13, .26, .39): box(.27, .004, .004, 'SeatSeam', 0, y, .0505, .001)
    for s in (-1, 1): bar([(s * .275, 1.03, -.66), (s * .285, 1.22, -.63), (s * .285, 1.24, -.36), (s * .275, 1.03, -.30)], .035, .03, 'BlackPlastic', bend=.07)          # hip restraints
    sub('Forklift_SeatBelt', (.24, 1.1, -.62)); box(.03, .10, .05, 'SafetyBelt', -.245, 1.10, -.60, .008, R(.35, 'X')); box(.03, .055, .042, 'RedHandle', -.247, 1.165, -.575, .006, R(.35, 'X')); rod(.03, .035, 'BlackPlastic', .25, 1.09, -.62, 'x', 12); box(.006, .11, .045, 'SafetyBelt', .243, 1.15, -.59, .002, R(.4, 'X'))
    # overhead guard
    sub('Forklift_OverheadGuard', (0, 1.02, -.24))
    for s in (-1, 1):
        x = s * .5; bar([(x, 1.0, .455), (x, 2.5, .365), (x, 2.5, -.925), (x, 1.0, -.905)], .06, .065, K, bend=.13)
        for z in (.455, -.905): box(.10, .014, .13, K, x, 1.03, z, .004); [bolt(x + a, 1.037, z + b, '+y', .009, .007) for a in (-.036,) for b in (-.048, .048)]
    for z in (.335, -.90): box(.96, .055, .055, K, 0, 2.5, z, .008)
    for i in range(7): box(.95, .062, .014, K, 0, 2.502, -.74 + i * .16, .003, R(.42, 'X'))
    sub('Forklift_GrabHandle', (.5, 1.6, .4)); tube([(.468, 1.42, .43), (.43, 1.42, .415), (.43, 1.78, .395), (.468, 1.78, .405)], .013, 'BlackRubber', 8, .04)
    sub('Forklift_WorkLights', (0, 2.33, .42))
    for s in (-1, 1):
        x = s * .5; box(.02, .06, .05, K, x, 2.32, .40, .003)
        with T(x, 2.32, .452, R(.18, 'X')):
            prism([(-.05, -.045, .014), (.05, -.045, .014), (.05, .045, .014), (-.05, .045, .014)], 'z', -.03, .03, K, .006); prism([(-.041, -.036, .01), (.041, -.036, .01), (.041, .036, .01), (-.041, .036, .01)], 'z', .029, .034, 'LampWhite', .002)
            if HI: [box(.10, .006, .02, K, 0, y, -.035, .001) for y in (-.03, -.015, 0, .015, .03)]
    sub('Forklift_Beacon', (-.4, 2.53, -.86)); lathe([(.062, 0), (.062, .014), (.056, .02)], K, -.4, 2.528, -.86, s=14); lathe([(.053, .018), (.053, .06), (.046, .085), (.028, .096), (0, .099)], 'BeaconAmber', -.4, 2.528, -.86, s=14)
    # dash
    sub('Forklift_Dash', (0, .9, .5)); prism([(.40, .88, .02), (.345, .93, .03), (.355, 1.03, .03), (.45, 1.095, .04), (.735, 1.065, .03), (.735, .88)], 'x', -.398, .398, 'BlackPlastic', .014)
    prism([(-.37, .47, .02), (-.135, .47, .02), (-.135, .62, .02), (-.37, .62, .02)], 'y', 1.075, 1.098, 'GreyPlastic', .006)                                # lever panel
    prism([(.14, .48, .02), (.37, .48, .02), (.37, .62, .02), (.14, .62, .02)], 'y', 1.07, 1.096, 'GreyPlastic', .006)
    sub('Forklift_KeySwitch', (.19, 1.1, .56)); lathe([(.016, 0), (.016, .008), (.01, .012), (0, .012)], ST, .19, 1.095, .56, s=10); box(.006, .03, .02, ST, .19, 1.12, .56, .002)
    sub('Forklift_ParkingBrakeSwitch', (.19, 1.1, .515)); box(.03, .012, .02, 'RedHandle', .19, 1.1, .515, .003)
    # screen on a stalk at the driver's right front post
    sub('Forklift_Display', (-.44, 1.70, .40)); box(.03, .06, .05, K, -.462, 1.70, .405, .005); tube([(-.462, 1.70, .39), (-.42, 1.70, .37), (-.37, 1.72, .35)], .011, K, 8, .03)
    with T(-.345, 1.735, .325, R(math.pi - .33, 'Y') @ R(-.45, 'X')):
        prism([(-.095, -.065, .012), (.095, -.065, .012), (.095, .065, .012), (-.095, .065, .012)], 'z', -.028, 0, 'BlackPlastic', .006)
        prism([(-.08, -.047, .004), (.08, -.047, .004), (.08, .052, .004), (-.08, .052, .004)], 'z', -.002, .0015, 'ScreenGlow', .001)
        for k in range(5): box(.011, .02, .001, 'GreenButton', -.055 + k * .015, .033, .0022, 0)
        for k, w in enumerate((.12, .09, .11)): box(w, .006, .001, 'SignWhite', -.068 + w / 2, .006 - k * .016, .0022, 0)
        for k in range(4): box(.018, .007, .004, 'GreyPlastic', -.045 + k * .03, -.056, .002, .001)
    sub('Forklift_SteeringColumn', WHEEL)
    with T(*WHEEL, R(WROT, 'X')):
        lathe([(.024, -.98), (.024, -.62), (.034, -.60), (.034, -.16), (.042, -.14), (.042, -.05), (.026, -.04)], 'BlackPlastic', 0, 0, 0, 'z', 12)
        box(.10, .075, .11, 'BlackPlastic', 0, 0, -.13, .016)
    sub('Forklift_Mast_Brackets', (0, .3, .76))
    for s in (-1, 1): box(.12, .16, .06, K, s * .30, .34, .755, .008); lathe([(.045, 0), (.045, .02), (.034, .035), (.034, .055)], RUB, s * .30, .86, .74, 'z', 12)
def controls(cab):
    P = 'Forklift_Body'
    part('Steering_Wheel', WHEEL, P, R(WROT, 'X'))
    with T(*WHEEL, R(WROT, 'X')):
        n, m = (48, 12) if L.HI else (24, 7); vs, ns, fs = [], [], []
        for i in range(n):
            a = 2 * math.pi * i / n; c, s_ = math.cos(a), math.sin(a); g = .0012 * math.cos(a * 24) if L.HI else 0
            for j in range(m): b = 2 * math.pi * j / m; vs.append(((.15 + (.017 + g) * math.cos(b)) * c, (.15 + (.017 + g) * math.cos(b)) * s_, .017 * math.sin(b))); ns.append((math.cos(b) * c, math.cos(b) * s_, math.sin(b)))
        fs = [[i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(n) for j in range(m)]; emit(vs, ns, fs, 'BlackRubber')
        for a in (90, 210, 330):
            with T(0, 0, 0, R(math.radians(a), 'Z')): bar([(.03, 0, -.022), (.09, 0, -.016), (.148, 0, 0)], .024, .008, 'BlackPlastic', (0, 1, 0), .03, .003)
        lathe([(.0, -.04), (.026, -.04), (.045, -.034), (.05, -.018), (.046, -.006), (.036, -.002)], 'BlackPlastic', 0, 0, 0, 'z', 16)
        lathe([(.008, 0), (.008, .022), (.02, .03), (.022, .044), (.016, .054), (0, .057)], 'RedHandle', .127, .055, .008, 'z', 12)
        part('Horn_Button', (0, 0, 0), 'Steering_Wheel') if False else None
    m = OBJ['Steering_Wheel'].M; hp = m @ V((0, 0, -.004))
    part('Horn_Button', hp, 'Steering_Wheel', R(WROT, 'X'))
    with T(*WHEEL, R(WROT, 'X')): lathe([(.034, -.006), (.034, .002), (.028, .008), (0, .010)], 'YellowPaint', 0, 0, 0, 'z', 16); box(.022, .004, .001, K, 0, .005, .0095, 0); box(.022, .004, .001, K, 0, -.005, .0095, 0)
    def lever(name, x, z, kn):
        p = (x, 1.095, z); part(name, p, P) if cab or L.HI else sub(name, p)
        lathe([(.02, -.004), (.018, .008), (.011, .022), (.007, .026)], RUB, *p, s=8); q = (x, 1.095 + .20, z - .055); tube([p, (x, 1.20, z - .012), q], .0055, ST, 6, .05); lathe([(.008, -.012), (.015, 0), (.017, .02), (.012, .034), (0, .038)], kn, q[0], q[1], q[2], rot=R(-.3, 'X'), s=10)
    for n, x, k in (('Lever_Lift', -.165, 'BlackPlastic'), ('Lever_Tilt', -.222, 'BlackPlastic'), ('Lever_SideShift', -.279, 'BlackPlastic'), ('Lever_ForkSpread', -.336, 'GreyPlastic')): lever(n, x, .545, k)
    CUR[:] = [P, P]
    part('EStop_Button', (.30, 1.096, .55), P) if cab or L.HI else sub('EStop', (.3, 1.096, .55))
    lathe([(.034, 0), (.034, .006)], 'YellowPaint', .30, 1.095, .55, s=14); lathe([(.034, .006), (.012, .0061), (.012, .02), (.027, .022), (.027, .034), (.02, .04), (0, .041)], 'RedHandle', .30, 1.095, .55, s=14); CUR[:] = [P, P]
    p = OBJ['Steering_Wheel'].M @ V((.04, 0, -.13)); part('Lever_Direction', p, P, R(WROT, 'X')) if cab or L.HI else sub('Lever_Direction', p)
    with T(*WHEEL, R(WROT, 'X')): tube([(.04, 0, -.13), (.12, .0, -.12), (.17, .0, -.095)], .006, ST, 6, .04); lathe([(.009, 0), (.013, .008), (.013, .035), (0, .042)], 'BlackPlastic', .165, 0, -.097, rot=R(-math.pi / 2 + .5, 'Y') @ AX['z'], s=8)
    CUR[:] = [P, P]
    for n, x, w in (('Pedal_Accelerator', -.17, .085), ('Pedal_Brake', -.03, .12)):
        p = (x, .47, .665); part(n, p, P) if cab or L.HI else sub(n, p)
        with T(*p, R(-.75, 'X')):
            box(w, .15, .014, 'BlackRubber', 0, .075, 0, .004)
            if L.HI or cab: [box(w - .02, .006, .005, 'GreyPlastic', 0, .03 + k * .024, -.0085, 0) for k in range(5)]
        box(.02, .05, .02, SD, x, .455, .675, .003); CUR[:] = [P, P]
def wheels():
    HI = L.HI; P = 'Forklift_Body'
    for s, n in ((1, 'Wheel_Front_Left'), (-1, 'Wheel_Front_Right')):
        x = s * .55; part(n, (x, .3, .52), P); tyre(.30, .235, x, .3, .52, lugs=14 if HI else 12)
        D = R(-math.pi / 2 * s, 'Z') if True else None
        lathe([(.19, .06), (.19, .108), (.178, .112), (.165, .092), (.10, .085), (.085, .10), (.05, .104), (.045, .118), (0, .122)], ST, x, .3, .52, rot=D, s=20 if HI else 14)
        lathe([(.19, .10), (.0, .10)], K, x, .3, .52, rot=R(math.pi / 2 * s, 'Z'), s=14)
        for i in range(6): a = math.pi / 3 * i; bolt(x + s * .087, .3 + .135 * math.cos(a), .52 + .135 * math.sin(a), '+x' if s > 0 else '-x', .014, .014)
    part('Steer_Axle', (0, .2, -.88), P); box(.05, .10, .10, K, 0, .27, -.88, .008); rod(.03, .24, SD, 0, .2, -.88, 'x', 10); lathe([(.09, 0), (.09, .03), (.06, .045)], SD, 0, .245, -.88, s=14)
    for s, n in ((1, 'Wheel_Steer_Left'), (-1, 'Wheel_Steer_Right')):
        x = s * .085; part(n, (x, .2, -.88), 'Steer_Axle'); tyre(.20, .125, x, .2, -.88, lugs=12, groove=False); lathe([(.124, 0), (.124, .056), (.112, .058), (.10, .046), (.04, .044), (.036, .056), (0, .058)], ST, x, .2, -.88, rot=R(-math.pi / 2 * s, 'Z'), s=12); lathe([(.124, .05), (0, .05)], K, x, .2, -.88, rot=R(math.pi / 2 * s, 'Z'), s=12)
def mast():
    HI = L.HI; part('Mast_Outer', (0, .30, .80), 'Forklift_Body')                     # tilts about its foot
    for s in (-1, 1):
        f = lambda a: s * a                                                          # a C channel, open toward the middle
        prism([(f(.33), .79), (f(.43), .79, .006), (f(.43), .912, .006), (f(.33), .912), (f(.33), .899), (f(.412), .899), (f(.412), .803), (f(.33), .803)], 'y', .07, 2.40, K, .003, ang=40)
        box(.12, .16, .05, K, s * .30, .34, .776, .008); rod(.03, .16, SD, s * .30, .30, .80, 'x', 10)
        rod(.028, 2.0, K, s * .30, 1.20, .765, s=12, cap=True); lathe([(.034, 0), (.034, .05), (.02, .055)], SD, s * .30, 2.18, .765, s=12)       # side lift cylinders
        box(.09, .04, .05, K, s * .33, .20, .775, .005); box(.10, .03, .05, K, s * .345, 1.60, .775, .005)
        rod(.017, .07, ST, s * .30, .86, .775, 'z', 10); box(.07, .08, .03, K, s * .34, .86, .79, .006)                                                     # tilt cylinder rods
    for y, h in ((2.345, .09), (.15, .10)): prism([(-.43, y - h / 2, .01), (.43, y - h / 2, .01), (.43, y + h / 2, .01), (-.43, y + h / 2, .01)], 'z', .773, .795, K, .005)
    part('Mast_Inner', (0, .09, .875), 'Mast_Outer')
    for s in (-1, 1):
        f = lambda a: s * a; prism([(f(.235), .818), (f(.325), .818, .004), (f(.325), .830), (f(.290), .830), (f(.290), .914), (f(.325), .914), (f(.325), .926, .004), (f(.235), .926), (f(.235), .914), (f(.272), .914), (f(.272), .830), (f(.235), .830)], 'y', .10, 2.32, K, .003, ang=40)
        if HI: [rod(.034, .03, SD, s * .345, y, .855, 'x', 14) for y in (.22, 1.3)]
    for y, h in ((2.27, .08), (.165, .09)): prism([(-.30, y - h / 2, .01), (.30, y - h / 2, .01), (.30, y + h / 2, .01), (-.30, y + h / 2, .01)], 'z', .804, .822, K, .004)
    sub('Mast_FreeLiftCylinder', (0, .12, .865)); lathe([(0, 0), (.042, 0), (.042, .92), (.047, .925), (.047, .975), (.03, .985), (.022, .985)], K, 0, .12, .862, s=16); box(.12, .05, .06, K, 0, .15, .85, .006)
    for s in (-1, 1): box(.018, .85, .008, SD, s * .062, .70, .826, 0); box(.03, .04, .03, SD, s * .062, .27, .835, .004)                             # chain runs to the anchors
    sub('Mast_Hoses', (-.18, .2, .85))
    for x in (-.165, -.185): tube([(x, .20, .832), (x, 1.26, .832), (x, 1.30, .86), (x, 1.26, .888), (x, .66, .888)], .006, RUB, 6, .024)
    part('Mast_FreeLiftRod', (0, 1.20, .865), 'Mast_Inner'); rod(.022, .13, ST, 0, 1.135, .862, s=12, cap=False); box(.085, .05, .05, K, 0, 1.20, .862, .008)
    for s in (-1, 1): rod(.045, .016, SD, s * .062, 1.20, .862, 'x', 16); rod(.05, .004, SD, s * .052, 1.20, .862, 'x', 16)
    part('Mast_Chains', (0, 1.20, .905), 'Mast_FreeLiftRod')
    for s in (-1, 1):
        box(.018, .88, .008, SD, s * .062, .76, .905, 0)
        if HI: [box(.022, .010, .011, SD, s * .062, .335 + k * .02, .905, .002) for k in range(43)]
def carriage(rack=False):
    HI = L.HI; org = (0, C0, .95); part('Carriage', org, 'Mast_Outer')
    with T(*org):
        for y in (.19, .53): box(.80, .075, .034, K, 0, y, -.002, .006)
        for s in (-1, 1):
            prism([(s * .18, .13, .0), (s * .22, .13, .0), (s * .22, .60, .0), (s * .18, .60, .0)], 'z', -.10, -.018, K, .005); [rod(.036, .026, SD, s * .222, y, -.08, 'x', 12) for y in (.21, .52)]
            box(.03, .06, .03, SD, s * .062, .20, -.035, .004)                      # chain anchors
        part('SideShift', org, 'Carriage')
        for y, h in ((.17, .08), (.555, .08)): prism([(-.475, y - h / 2, .008), (.475, y - h / 2, .008), (.475, y + h / 2, .008), (-.475, y + h / 2, .008)], 'z', .018, .05, G, .006)
        for s in (-1, 1): prism([(s * .425, .13, .0), (s * .48, .13, .015), (s * .48, .595, .015), (s * .425, .595, .0)], 'z', -.02, .054, G, .006); box(.02, .30, .025, G, s * .20, .36, .032, .003)
        sub('SideShift_Cylinder', org); rod(.026, .44, K, -.06, .36, .02, 'x', 12); rod(.014, .84, ST, 0, .36, .02, 'x', 10); [box(.02, .07, .05, G, s * .40, .36, .025, .004) for s in (-1, 1)]
        for s, n in ((1, 'Forks_Left'), (-1, 'Forks_Right')):
            part(n, (s * .34, C0, .95), 'SideShift')
            for f in (-.05, .05):
                x = s * .34 + f; w = .038                                          # blade top .155, bottom .115: a rack sits at .06, so this is .055 to .095 up in its .02 to .10 pocket
                prism([(.052, .62, .008), (.052, .115, .035), (.66, .115), (.66, .155), (.092, .155, .02), (.092, .62, .008)], 'x', x - w, x + w, B, .005, ends=(1, 1))
                prism([(.655, .1165), (1.10, .1165, .2), (1.24, .128, .008), (1.24, .142, .008), (1.12, .1535, .2), (.655, .1535)], 'x', x - .035, x + .035, ST, .004)
                box(.07, .03, .05, B, x, .605, .045, .005); box(.07, .025, .035, B, x, .128, .04, .004)
            box(.05, .05, .045, B, s * .34, .52, .075, .006)
    if rack: pass
def empties():
    W = OBJ['Steering_Wheel'].M; r = R(WROT, 'X')
    for n, s in (('Left', 1), ('Right', -1)): empty(f'GRIP_{n}Hand_Wheel', W @ V((s * .15 * math.cos(.35), -.15 * math.sin(.35), 0)), 'Steering_Wheel', r)
    for n, p in {'SEAT_CushionTop': (0, 1.125, -.45), 'SEAT_Hip': (0, 1.22, -.47), 'CAM_DriverEye': (0, 2.17, -.42), 'FOOT_Left': (.15, .45, .45), 'FOOT_Right_Accelerator': (-.17, .52, .60), 'LIGHT_Work_Left': (.5, 2.32, .49), 'LIGHT_Work_Right': (-.5, 2.32, .49), 'LIGHT_Beacon': (-.4, 2.58, -.86),
                 'LIVE_StayBack_Rear': (0, .74, -1.304), 'LIVE_StayBack_Left': (.566, .74, -1.045), 'LIVE_StayBack_Right': (-.566, .74, -1.045), 'LIVE_Screen': (-.345, 1.735, .325), 'SOUND_Horn': (0, .6, .7)}.items(): empty(n, p, 'Forklift_Body')
    empty('GRIP_RightHand_LeverLift', (-.165, 1.305, .49), 'Lever_Lift' if 'Lever_Lift' in OBJ else 'Forklift_Body')
    empty('MOUNT_Rack', (0, C0 + .06, .95 + .85), 'SideShift'); empty('FORK_Tips', (0, C0 + .135, .95 + 1.24), 'SideShift')
def build(cab): body(cab); controls(cab); wheels(); mast(); carriage(); empties()
