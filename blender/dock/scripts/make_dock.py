# Dock parts for the warehouse game: trailer, tractor, roll-up dock door, striped post, leveler, bumper, pallets, extras.
#   python make_dock.py        -> ../*.glb (browser)        python make_dock.py --hi  -> ../dock-source.blend (Unreal)
# Trailer and tractor share one frame: x = across, y = up (0 = hall floor), z = out from the door; 0,0,0 = middle of the
# trailer's door end at deck level. The yard is YD lower.
from geo import *
import random
bpy.ops.wm.read_factory_settings(use_empty=True)
YD, TL, TW, GY = 1.2, 15.6, 3.2, -1.2
WHITE, GREY, LIGHT, BLK, YEL, CAB, GLASS, TYRE = 'PaintedSteelWhite', 'PaintedSteelGrey', 'PaintedSteelLight', 'BlackPaint', 'YellowPaint', 'TruckCabPaint', 'TruckGlass', 'BlackRubberTyre'
def wheel(x, z, sx, kind):
    """One tyre + rim, middle at x; sx = the side its outer face looks to. kind: outer, inner, steer"""
    r, w, y = .46, .26, GY + .46; R = XS[sx]; h = w / 2; n = 28 if HI else 18
    if HI: tread = [q for k in range(4) for q in ((r, -.1 + k * .055), (r, -.1 + k * .055 + .035), (r - .012, -.1 + k * .055 + .04), (r - .012, -.1 + k * .055 + .05))][:-2]
    else: tread = [(r, -.1), (r, .1)]
    lathe([(.275, -h + .02), (.30, -h), (.40, -h), (r - .015, -h + .015)] + tread + [(r - .015, h - .015), (.40, h), (.30, h), (.275, h - .02)], TYRE, x, y, z, rot=R, s=n)
    if kind == 'inner': lathe([(.275, h - .02), (.255, h - .05), (.25, 0), (.1, 0)], LIGHT, x, y, z, rot=R, s=n); return
    if kind == 'steer': p = [(.285, h - .012), (.265, h - .004), (.245, h - .03), (.235, h - .02), (.17, h + .012), (.10, h + .02), (.095, h + .05), (.07, h + .062), (0, .195)]
    else: p = [(.285, h - .012), (.265, h - .004), (.25, h - .03), (.235, h - .13), (.17, h - .15), (.125, h - .14), (.12, h - .03), (.105, h - .012), (0, h - .008)]
    lathe(p, ST if kind == 'steer' else LIGHT, x, y, z, rot=R, s=n)
    lathe([(.285, -h + .012), (.25, -h + .04), (.1, -h + .05), (.1, -h + .02)], LIGHT, x, y, z, rot=R, s=n)
    for k in range(10 if HI else 8):                   # wheel nuts
        a = 2 * math.pi * k / (10 if HI else 8); bolt(x + sx * (h + .008 if kind == 'steer' else h - .147), y + .195 * math.cos(a) * (.98 if kind == 'steer' else 1), z + .195 * math.sin(a), '+x' if sx > 0 else '-x', .016, .022, ST)
def axle(z, xo, xi):
    for sx in (-1, 1): wheel(sx * xo, z, sx, 'outer'); wheel(sx * xi, z, sx, 'inner')
    rod(.065, xi * 2 - .3, GREY, 0, GY + .46, z, 'x', 12)
    for sx in (-1, 1): rod(.20, .12, BLK, sx * (xi - .2), GY + .46, z, 'x', 16)
def lamp(x, y, z, d, mat, w=.12, h=.05): plate(-w / 2, w / 2, -h / 2, h / 2, .022, mat, d, (x, y, z), .008)

# ======================================================= TRAILER =======================================================
def trailer():
    body = 'Trailer_Body'
    # deck, cross members, wooden floor
    obj('Trailer_Deck', into=body)
    box(TW, .12, TL - .02, GREY, 0, -.081, TL / 2 + .005, .01); box(TW, .13, .12, GREY, 0, -.205, .06, .01)
    for sx in (-1, 1): box(.06, .15, TL - .14, GREY, sx * (TW / 2 - .03), -.205, TL / 2 + .06, .008)            # side sills
    for z in line(.6, TL - .4, .6 if HI else 1.2): box(TW - .14, .1, .07, GREY, 0, -.19, z, .006)
    obj('Trailer_Floor', into=body)
    n = 14; w = (TW - .12) / n                         # planks lengthwise
    for k in range(n): box(w - .008, .024, TL - .1, 'TrailerFloorWood' if k % 3 else 'TrailerFloorWoodDark', -(TW - .12) / 2 + w * (k + .5), -.012, TL / 2, .003)
    # walls: outside skin with posts and rails, light lining inside with a scuff board
    obj('Trailer_Walls', into=body)
    for sx in (-1, 1):
        box(.035, 2.74, TL - .15, WHITE, sx * (TW / 2 - .0175), 1.42, TL / 2 + .055, .004)
        box(.012, 2.70, TL - .2, 'TrailerLiner', sx * (TW / 2 - .042), 1.40, TL / 2 + .06, 0)
        box(.012, .32, TL - .2, 'PaintedSteelLight', sx * (TW / 2 - .052), .165, TL / 2 + .06, .003)          # scuff plate
        for y in (1.15, 1.85) : box(.010, .13, TL - .3, GREY, sx * (TW / 2 - .052), y, TL / 2 + .06, .003)    # load-strap rails
        z = .6
        while z < TL - .1:
            box(.03, 2.6, .07, WHITE, sx * (TW / 2 + .015), 1.41, z, .008)
            if HI:
                for y in line(.2, 2.6, .24): bolt(sx * (TW / 2 + .03), y, z, '+x' if sx > 0 else '-x', .008, .004, LIGHT)
            z += 1.3
        z = 1.25
        while HI and z < TL - .3: box(.012, 2.6, .05, WHITE, sx * (TW / 2 + .006), 1.41, z, .004); z += 1.3
        box(.04, .13, TL - .02, LIGHT, sx * (TW / 2 + .02), .05, TL / 2 + .005, .01); box(.035, .10, TL - .02, LIGHT, sx * (TW / 2 + .0175), 2.765, TL / 2 + .005, .01)   # bottom / top rail
        for k in range(13):                            # red / white reflector strip along the bottom rail
            z0 = 2.2 + k * 1.02
            if z0 + .3 < TL - .1: box(.004, .05, .3, 'RedReflector', sx * (TW / 2 + .042), .05, z0, 0); box(.004, .05, .2, 'WhiteReflector', sx * (TW / 2 + .042), .05, z0 + .25, 0)
    # front wall with rounded corners, nose box and air / power sockets
    obj('Trailer_FrontWall', into=body)
    box(TW - .03, 2.72, .04, WHITE, 0, 1.42, TL - .03, .004); box(TW - .1, 2.70, .012, 'TrailerLiner', 0, 1.40, TL - .056, 0)
    for sx in (-1, 1): box(.12, 2.70, .05, LIGHT, sx * (TW / 2 - .075), 1.41, TL + .012, .015)
    for x in (-.8, 0, .8): box(.07, 2.6, .025, WHITE, x, 1.41, TL + .0, .008)
    box(.36, .2, .09, BLK, 0, .72, TL + .045, .02)
    for x, m in ((-.1, 'RedHandle'), (0, GREY), (.1, 'BlueHose')): rod(.028, .04, m, x, .70, TL + .105, 'z', 10)
    obj('Trailer_Roof', into=body)
    box(TW, .035, TL - .02, WHITE, 0, 2.8325, TL / 2 + .005, .012)
    for z in line(.9, TL - .6, .65 if HI else 1.3): box(TW - .1, .045, .05, LIGHT, 0, 2.79, z, .006)          # roof bows inside
    # rear frame: corner posts (inside faces .02 clear of a rack), header with lamps, dock bumpers
    obj('Trailer_RearFrame', into=body)
    for sx in (-1, 1):
        box(.105, 2.83, .15, GREY, sx * (TW / 2 - .0475), 1.42, .07, .01)
        for y in (.35, 1.0, 1.75, 2.4): box(.05, .11, .05, LIGHT, sx * 1.622, y, -.012, .008); rod(.014, .15, ST, sx * 1.615, y, -.032, 'y', 8)   # hinge blocks and pins on the corner posts
    box(TW - .22, .2, .15, GREY, 0, 2.762, .07, .01)
    for sx in (-1, 1):
        box(.2, .11, .035, BLK, sx * (TW / 2 - .3), -.2, -.008, .008); lamp(sx * (TW / 2 - .3), -.2, -.025, '-z', 'LampRed', .15, .075)
        lamp(sx * .22, 2.77, -.005, '-z', 'LampRed', .08, .035); lamp(sx * 1.3, 2.77, -.005, '-z', 'LampRed', .08, .035)
        box(.22, .14, .02, BLK, sx * .95, -.2, -.01, .006)                                                     # rubber dock pads
        for z, m in ((TL - .35, 'LampAmber'), (TL / 2, 'LampAmber'), (.35, 'LampRed')): lamp(sx * (TW / 2 + .035), -.2, z, '+x' if sx > 0 else '-x', m, .09, .035); box(.04, .06, .12, GREY, sx * (TW / 2 + .015), -.2, z, .006)
    lamp(0, 2.77, -.005, '-z', 'LampRed', .08, .035)
    obj('Trailer_UnderrideGuard', into=body)
    box(TW - .4, .1, .1, GREY, 0, -.75, .15, .012)
    for sx in (-.9, .9): box(.08, .45, .08, GREY, sx, -.48, .15, .008); ext([(.19, -.72), (.19, -.60), (.62, -.29), (.74, -.29)], sx - .025, sx + .025, GREY)
    for k in range(-3, 4): box(.18, .05, .004, 'RedReflector' if k % 2 else 'WhiteReflector', k * .38, -.75, .099, 0)
    # frame rails, kingpin plate, bogie, suspension, tanks, mud flaps
    obj('Trailer_FrameRails', into=body)
    for sx in (-.5, .5):
        box(.05, .24, TL - 3.0, GREY, sx, -.39, TL / 2 - .9, .006); box(.14, .025, TL - 3.0, GREY, sx, -.52, TL / 2 - .9, .005)
        for z in (1.15, 2.5, 3.9): box(.09, .24, .16, GREY, sx, -.63, z, .01)
        for z in (1.9, 3.15):
            ext([(z - .72, -.64), (z - .72, -.56), (z + .28, -.60), (z + .45, -.66), (z + .45, -.72), (z + .2, -.70)], sx - .04, sx + .04, BLK, b=.006)     # trailing arm
            lathe([(.05, 0), (.11, .02), (.125, .06), (.115, .09), (.125, .12), (.11, .16), (.06, .175)], RUB, sx, -.70, z + .36, s=14)                     # air spring
    for z in (4.6, 5.9, 7.2, 8.5, 9.8, 11.1): box(.95, .1, .06, GREY, 0, -.40, z, .006)
    box(1.5, .02, 1.6, GREY, 0, -.30, TL - 1.0, .004); rod(.045, .10, ST, 0, -.35, TL - .5, 'y', 14)
    lathe([(0, 0), (.1, .01), (.13, .05), (.13, .75), (.1, .79), (0, .8)], BLK, -.4, -.58, 5.2, 'x', 16)                                                    # air tank under the rails
    for x in (-.25, .25): box(.03, .30, .04, GREY, x, -.42, 5.2, .004)
    obj('Trailer_MudFlaps', into=body)
    for sx in (-1, 1): box(.62, .6, .012, RUB, sx * 1.11, GY + .52, .95, .003); box(.7, .05, .05, GREY, sx * 1.08, GY + .84, .95, .006); box(.1, .2, .05, GREY, sx * .76, -.33, .95, .006)
    # landing legs: fixed outer tubes, braces and crank; the feet slide up when a tractor takes the trailer away
    obj('Trailer_LandingGear', into=body)
    zl = TL - 3.2
    for sx in (-.9, .9): box(.13, .55, .13, GREY, sx, -.52, zl, .012); box(.2, .1, .2, GREY, sx, -.27, zl, .01); tube([(sx, -.72, zl), (sx, -.30, zl - .55)], .02, GREY, 8); box(.05, .03, .16, GREY, sx, -.285, zl - .5, .004)
    rod(.022, 1.7, GREY, 0, -.42, zl, 'x', 8); tube([(.96, -.48, zl), (1.2, -.48, zl), (1.2, -.66, zl), (1.34, -.66, zl)], .012, BLK, 8, .03); tube([(0, -.72, zl), (.88, -.42, zl)], .015, GREY, 6)
    obj('Trailer_LandingFeet', (0, GY, zl))
    for sx in (-.9, .9): box(.095, .5, .095, LIGHT, sx, GY + .27, zl, .008); box(.24, .025, .26, GREY, sx, GY + .0125, zl, .008); rod(.03, .16, GREY, sx, GY + .055, zl, 'x', 10)
    # rear doors: built folded back along the sides, as the game has them. Hinge line = the object's origin
    for sx, nm in ((-1, 'L'), (1, 'R')):
        px, pz = sx * 1.615, -.032; obj('Trailer_Door_' + nm, (px, 0, pz)); X = lambda x: sx * x; z0, z1 = .092, 1.572; zc, zw = (z0 + z1) / 2, z1 - z0
        box(.036, 2.62, zw, WHITE, X(1.668), 1.345, zc, .008); box(.006, 2.5, zw - .12, 'TrailerLiner', X(1.688), 1.345, zc, .002)             # inner face looks outward while folded back
        for y in (.075, 2.615): box(.012, .06, zw, BLK, X(1.688), y, zc, .003)                                                               # rubber seal round the inner face
        for z in (z0 + .025, z1 - .025): box(.012, 2.6, .05, BLK, X(1.688), 1.345, z, .003)
        for y in (.35, 1.0, 1.75, 2.4):                # hinge straps on the outer face, wrapped to the pin
            box(.010, .08, .42, LIGHT, X(1.646), y, .27, .003); box(.034, .08, .012, LIGHT, X(1.633), y, .07, .003); box(.012, .08, .11, LIGHT, X(1.6225), y, .018, .003) if HI else None
        for z in (.80, 1.33):                          # lock rods with brackets, cams and handles (seen when the door is shut)
            rod(.012, 2.56, ST, X(1.632), 1.345, z, 'y', 8)
            for y in (.12, .75, 1.6, 2.3, 2.57): box(.022, .06, .09, LIGHT, X(1.640), y, z, .004)
            box(.014, .035, .36, ST, X(1.632), 1.05, z - .17, .004); box(.024, .09, .05, LIGHT, X(1.638), 1.05, z - .33, .004)
        for k in range(3): box(.003, .05, .2, 'RedReflector' if k % 2 else 'WhiteReflector', X(1.6485), .17, .5 + k * .25, 0)
    for k, z in enumerate((1.9, 3.15)): obj(f'Trailer_Axle_{k + 1}', (0, GY + .46, z)); axle(z, 1.25, .97)
    E = {f'LIVE_Rack_{k:02d}': ((0 if k == 22 else .75 if k % 2 else -.75), 0, .8 + 1.2 * (k >> 1)) for k in range(23)}
    finish('trailer', E)

# ======================================================= TRACTOR =======================================================
def tractor():
    C = TL; body = 'Tractor_Body'; Z = lambda z: C + z
    zf, zd = 4.35, (-.4, .75)
    obj('Tractor_Frame', into=body)
    for sx in (-1, 1): box(.08, .24, 7.1, GREY, sx * .42, -.64, Z(1.65), .008)
    for z in (-1.85, -.95, .2, 1.3, 2.4, 3.4): box(.78, .16, .08, GREY, 0, -.64, Z(z), .006)
    for sx in (-1, 1):                                 # rear flaps and lamps, quarter fenders over the drive wheels
        box(.6, .62, .012, RUB, sx * .92, GY + .42, Z(-1.12), .003); box(.62, .05, .04, GREY, sx * .72, GY + .75, Z(-1.12), .005); lamp(sx * .55, -.64, Z(-1.90), '-z', 'LampRed', .1, .1)
        box(.12, .16, .04, BLK, sx * .55, -.64, Z(-1.88), .005)
        for z in zd: box(.09, .10, .9, BLK, sx * .42, -.80, Z(z), .01); lathe([(.05, 0), (.1, .02), (.115, .06), (.1, .12), (.05, .135)], RUB, sx * .42, -.76, Z(z + .3), s=12)
    # fifth wheel: tilted plate with its throat, on brackets
    ext(fillet([(-.42, C - .98), (-.42, C - .1), (.42, C - .1), (.42, C - .98), (.2, C - .98), (.05, C - .56), (-.05, C - .56), (-.2, C - .98)], [.2, .12, .12, .2, .03, .02, .02, .03]), -.365, -.325, BLK, 'y', .006)
    for sx in (-1, 1): box(.08, .16, .34, GREY, sx * .36, -.45, Z(-.45), .01)
    box(1.0, .02, .7, LIGHT, 0, -.505, Z(1.0), .004)                                                         # deck plate behind the cab
    box(.62, .34, .5, BLK, .93, -.62, Z(1.72), .02); box(.64, .03, .52, LIGHT, .93, -.44, Z(1.72), .006)       # battery box / step
    # fuel tanks with straps
    obj('Tractor_FuelTanks', into=body)
    for sx, z0, L in ((-1, 1.42, 1.75), (1, 2.05, 1.12)):
        lathe([(0, 0), (.24, .008), (.27, .035), (.27, L - .035), (.24, L - .008), (0, L)], ST, sx * .95, -.72, Z(z0), rot=Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))), s=24 if HI else 18)
        for z in (z0 + .25, z0 + L - .25): rod(.276, .05, BLK, sx * .95, -.72, Z(z), 'z', 24 if HI else 18, False); box(.3, .12, .06, GREY, sx * .58, -.62, Z(z), .006)
        box(.34, .025, .5, LIGHT, sx * 1.0, -.44, Z(2.82), .006); box(.05, .1, .4, GREY, sx * .9, -.48, Z(2.82), .006); rod(.05, .05, GREY, sx * .84, -.46, Z(z0 + .35 if sx < 0 else 2.35), 'y', 12)
    # cab
    obj('Tractor_Cab')
    zc = lambda pts: [(C + a, b) for a, b in pts]
    prof = zc([(1.30, -.15), (1.30, 2.42), (3.02, 2.45), (3.52, 1.28), (3.52, -.15)])
    ext(fillet(prof, [.05, .16, .22, .06, .05], 5), -1.25, 1.25, CAB, 'x', .07 if HI else .06)
    box(2.3, .1, 2.1, BLK, 0, -.19, Z(2.4), .01)
    u = V((0, 1.28 - 2.45, .5)).normalized(); up = V((0, .5, 1.17)).normalized()                                # along the windshield / out of it
    a0, a1 = V((0, 2.45, C + 3.02)) + u * .19, V((0, 1.28, C + 3.52)) - u * .10
    def pane(x0, x1, p, q, off, t, mat, r):            # a rounded sheet lying on the raked windshield
        R = Matrix((V((1, 0, 0)), -u, up)).transposed(); L = (q - p).length; pts = fillet([(x0, 0), (x1, 0), (x1, L), (x0, L)], r); N = len(pts)
        vs = [q + R @ V((a, b, h)) for h in (off, off + t) for a, b in pts]; solid(vs, [list(range(N))[::-1], [N + i for i in range(N)]] + [[i, (i + 1) % N, N + (i + 1) % N, N + i] for i in range(N)], mat)
    pane(-1.15, 1.15, a0 - u * .035, a1 + u * .035, -.01, .018, BLK, .1)
    obj('Tractor_Glass', into='Tractor_Cab')
    for x0, x1 in ((-1.105, -.018), (.018, 1.105)): pane(x0, x1, a0, a1, -.01, .025, GLASS, .07)
    side = [(2.30, 1.18), (2.30, 2.12), (2.98, 2.12), (3.36, 1.18)]; big = [(2.25, 1.13), (2.25, 2.17), (3.02, 2.17), (3.44, 1.13)]
    for sx in (-1, 1):
        e = lambda pts, a, b, m, r, bv=0, part='Tractor_Glass': (obj(part, into='Tractor_Cab'), ext(fillet(zc(pts), r), min(sx * a, sx * b), max(sx * a, sx * b), m, 'x', bv))
        e([(2.18, -.10), (2.18, 2.24), (3.04, 2.24), (3.47, 1.16), (3.47, -.10)], 1.24, 1.264, CAB, [.05, .1, .1, .08, .05], .008, 'Tractor_Cab')       # door
        e(big, 1.255, 1.270, BLK, .07); e(side, 1.26, 1.276, GLASS, .05)
        e([(1.55, 1.35), (1.55, 2.0), (2.05, 2.0), (2.05, 1.35)], 1.245, 1.256, BLK, .08); e([(1.59, 1.39), (1.59, 1.96), (2.01, 1.96), (2.01, 1.39)], 1.25, 1.262, GLASS, .06)
        obj('Tractor_CabTrim', into='Tractor_Cab'); s = '+x' if sx > 0 else '-x'
        box(.03, .05, .17, ST, sx * 1.285, .98, Z(2.36), .01); box(.014, .1, .2, BLK, sx * 1.266, .98, Z(2.36), .004)
        tube([(sx * 1.25, .35, Z(2.07)), (sx * 1.32, .35, Z(2.07)), (sx * 1.32, 1.75, Z(2.07)), (sx * 1.25, 1.75, Z(2.07))], .014, ST, 8, .04)           # grab rail
        tube([(sx * 1.24, 2.15, Z(3.16)), (sx * 1.5, 2.12, Z(3.32)), (sx * 1.5, 1.22, Z(3.40)), (sx * 1.24, 1.16, Z(3.42))], .013, ST, 8, .06)             # mirror bracket
        box(.20, .52, .07, BLK, sx * 1.49, 1.78, Z(3.36), .025); box(.165, .33, .006, ST, sx * 1.49, 1.85, Z(3.324), .002); box(.165, .12, .006, ST, sx * 1.49, 1.59, Z(3.324), .002)
        box(.012, .11, 2.05, ST, sx * 1.252, -.07, Z(2.42), .004)                                              # sill strip
    ext(zc([(3.03, 2.40), (3.10, 2.43), (3.42, 2.24), (3.40, 2.20), (3.12, 2.31)]), -1.16, 1.16, CAB, 'x', .008)  # sun visor
    for x in (-.8, -.4, 0, .4, .8): box(.13, .045, .12, BLK, x, 2.455, Z(2.88), .012); lamp(x, 2.462, Z(2.94), '+z', 'LampAmber', .1, .035)
    for sx in (-1, 1):                                 # air horns
        lathe([(.02, 0), (.022, .34), (.035, .44), (.06, .5), (.052, .5), (.02, .42)], ST, sx * .6, 2.53, Z(2.25), rot=Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))), s=12); box(.05, .08, .05, BLK, sx * .6, 2.475, Z(2.4), .006)
    # hood, front fenders, grille, bumper, headlights
    obj('Tractor_Hood')
    loft([(-1.0, 1.0, -.20, 1.26, Z(3.44), .20), (-.93, .93, -.20, 1.20, Z(3.80), .22), (-.84, .84, -.20, 1.06, Z(4.45), .22), (-.76, .76, -.20, .92, Z(4.95), .20), (-.72, .72, -.20, .84, Z(5.06), .18), (-.66, .66, -.18, .76, Z(5.10), .15)], CAB, 6)
    for sx in (-1, 1):
        x0, x1 = (.70, 1.24) if sx > 0 else (-1.24, -.70); wy = GY + .46; n = 14 if HI else 9; A = [math.radians(6 + 176 * k / n) for k in range(n + 1)]
        ext([(Z(zf) + .60 * math.cos(a), wy + .60 * math.sin(a)) for a in A] + [(Z(zf) + .545 * math.cos(a), wy + .545 * math.sin(a)) for a in A[::-1]], x0, x1, CAB, 'x', .02)
        ext(fillet(zc([(3.75, -.16), (3.75, -.76), (3.56, -.76), (3.56, -.16)]), .03), x0, x1, CAB, 'x', .015)    # back of the fender, down to the step
        box(.4, .05, .02, BLK, sx * 1.0, -.55, Z(3.553), .004); box(.50, .22, .08, CAB, sx * .92, -.02, Z(4.92), .03)
        obj('Tractor_Headlights', into=body)
        box(.36, .26, .10, ST, sx * .965, -.02, Z(4.99), .03); plate(-.155, .155, -.105, .105, .02, 'HeadlightGlass', '+z', (sx * .965, -.02, Z(5.04)), .012, .04)
        lamp(sx * 1.19, -.02, Z(4.97), '+z', 'LampAmber', .055, .2); box(.1, .24, .12, CAB, sx * 1.19, -.02, Z(4.91), .015)
        obj('Tractor_Hood'); box(.012, .16, .5, BLK, sx * .855, .62, Z(4.35), .004, Matrix.Rotation(sx * -.135, 3, 'Y'))  # air vents
        for k in range(4): box(.018, .012, .46, ST, sx * .857, .565 + k * .037, Z(4.35), .003, Matrix.Rotation(sx * -.135, 3, 'Y'))
        rod(.10, .30, ST, sx * 1.03, .92, Z(3.62), 'y', 16); rod(.112, .035, BLK, sx * 1.03, 1.09, Z(3.62), 'y', 16); box(.12, .08, .1, GREY, sx * .96, .85, Z(3.62), .01)  # air cleaners
    obj('Tractor_Grille', into=body)
    box(1.0, .92, .05, BLK, 0, .26, Z(5.105), .02); G = Z(5.12)
    for x in (-.53, .53): box(.07, .99, .08, ST, x, .26, G, .02)
    for y in (-.235, .755): box(1.13, .07, .08, ST, 0, y, G, .02)
    for k in range(15 if HI else 11): box(.028, .92, .03, ST, -.44 + .88 * k / (14 if HI else 10), .26, Z(5.135), .006)
    obj('Tractor_Bumper', into=body)
    pl = [(-1.24, Z(4.72)), (-1.24, Z(4.98)), (-1.02, Z(5.24)), (1.02, Z(5.24)), (1.24, Z(4.98)), (1.24, Z(4.72)), (1.18, Z(4.72)), (1.18, Z(4.96)), (.99, Z(5.17)), (-.99, Z(5.17)), (-1.18, Z(4.96)), (-1.18, Z(4.72))]
    ext(fillet(pl, [0, .1, .12, .12, .1, 0, 0, .06, .08, .08, .06, 0]), -.56, -.24, ST, 'y', .012)
    for sx in (-1, 1): box(.1, .14, .3, GREY, sx * .42, -.60, Z(5.05), .01); rod(.055, .03, 'HeadlightGlass', sx * .8, -.40, Z(5.245), 'z', 14); rod(.07, .02, BLK, sx * .8, -.40, Z(5.24), 'z', 14); box(.1, .07, .05, BLK, sx * .3, -.43, Z(5.25), .01)
    # exhaust stacks with heat shields
    obj('Tractor_Exhaust', into=body)
    for sx in (-1, 1):
        x, z = sx * 1.13, Z(1.14)
        rod(.062, 2.46, ST, x, 1.93, z, 'y', 14, False); tube([(x, 3.10, z), (x, 3.18, z), (x, 3.27, z - .12)], .062, ST, 12, .1); tube([(x, .75, z), (x, -.45, z), (sx * .5, -.45, z)], .06, GREY, 10, .16)
        rod(.092, 1.5, ST, x, 1.35, z, 'y', 16)
        for y in line(.75, 1.95, .1 if HI else .3):
            for a in ((-2.5, -2.0, -1.57, -1.1, -.6) if HI else (-1.57,)): plate(-.012, .012, -.032, .032, .002, BLK, '-z', (x + .0 + math.cos(a) * .088, y, z + math.sin(a) * .0915), .0005) if abs(a + 1.57) < .01 else box(.004, .064, .02, BLK, x + math.cos(a) * .0915, y, z + math.sin(a) * .0915, 0, Matrix.Rotation(-a, 3, 'Y'))
        for y in (.8, 1.9): box(.06, .05, .12, GREY, x - sx * .02, y, z + .11, .006)
    # air and power lines to the trailer (hide them, or drop them, when a tractor drives without one)
    obj('Tractor_AirLines', into=None)
    for x, m, s in ((-.1, 'RedHandle', .30), (0, BLK, .36), (.1, 'BlueHose', .30)):
        pts = [];  n = 60 if HI else 9
        for k in range(n + 1):
            t = k / n; y = .95 * (1 - t) + .70 * t - s * 4 * t * (1 - t); a = t * 2 * math.pi * 9 if HI else 0; w = .022 * min(1, 8 * t, 8 * (1 - t)) if HI else 0
            pts.append((x + w * math.cos(a), y + w * math.sin(a), Z(1.30 * (1 - t) + .12 * t)))
        tube(pts, .009 if HI else .014, m, 6 if HI else 5, .02)
    for sx, nm in ((-1, 'L'), (1, 'R')): obj('Tractor_FrontWheel_' + nm, (sx * 1.05, GY + .46, Z(zf))); wheel(sx * 1.05, Z(zf), sx, 'steer'); rod(.17, .1, BLK, sx * .9, GY + .46, Z(zf), 'x', 14)
    obj('Tractor_Frame', into=body); box(1.7, .1, .12, GREY, 0, GY + .42, Z(zf), .01)
    for sx in (-1, 1): box(.08, .05, 1.2, BLK, sx * .42, GY + .50, Z(zf), .006)
    for k, z in enumerate(zd): obj(f'Tractor_DriveAxle_{k + 1}', (0, GY + .46, Z(z))); axle(Z(z), 1.05, .78); lathe([(0, 0), (.1, .02), (.16, .08), (.17, .16), (.12, .24), (0, .26)], GREY, 0, GY + .46, Z(z) - .13, rot=Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))), s=14)
    finish('tractor')

# ======================================================= DOCK DOOR =====================================================
# x = across the opening, y = up, z = into the building; origin = floor, middle of the opening, on the wall's centre line (wall +-.3)
DW, DH, PITCH, RR = 4.6, 4.8, .1, .4
def dock_door():
    b = 'DockDoor_Frame'
    obj(b)
    for sx in (-1, 1):                                 # guide channels in the opening's sides
        for z in (-.055, .055): box(.07, DH, .022, 'PaintedSteelLight', sx * (DW / 2 - .035), DH / 2, z, .004)
        box(.012, DH, .09, 'PaintedSteelLight', sx * (DW / 2 - .006), DH / 2, 0, 0)
        ext(fillet([(.29, 4.62), (.29, 5.62), (.62, 5.62), (.98, 5.40), (.98, 4.95), (.70, 4.62)], .04), sx * 2.47 - .008, sx * 2.47 + .008, GREY, 'x', .003)       # end plate on the wall's inside face
        box(.10, 1.06, .02, GREY, sx * 2.52, 5.12, .31, .004); lathe([(.07, 0), (.07, .035), (.03, .05), (0, .05)], BLK, sx * 2.478, 5.15, .55, rot=XS[sx], s=14)
        for y in (4.72, 5.12, 5.52): bolt(sx * 2.535, y, .32, '+z', .014, .012, ST)
    box(.2, .24, .34, YEL, 2.62, 5.15, .55, .02); rod(.075, .3, GREY, 2.62, 4.93, .55, 'y', 14)                 # gear motor on the right-hand end (seen from inside)
    # the coil: turns as the curtain runs. Outline = slats wound on the drum
    obj('DockDoor_Roll', (0, 5.15, .55)); n = 25 if HI else 20; pts = []
    for k in range(n):
        for t, r in ((0, RR - .016), (.12, RR), (.88, RR), (1, RR - .016)): a = 2 * math.pi * (k + t * .97) / n; pts.append((.55 + r * math.cos(a), 5.15 + r * math.sin(a)))
    ext(pts, -2.45, 2.45, 'ShutterWhite', 'x', 0, 20)
    for sx in (-1, 1): rod(.36, .012, 'ShutterGrey', sx * 2.448, 5.15, .55, 'x', 24); rod(.05, .06, GREY, sx * 2.46, 5.15, .55, 'x', 12)
    # the curtain, down: 47 slats on a .1 m pitch and a bottom bar with a rubber seal
    obj('DockDoor_Curtain'); hw = DW / 2 - .015
    slat = [(-.012, .002), (-.012, .012), (-.026, .028), (-.026, .072), (-.012, .088), (-.012, .1), (.012, .1), (.012, .088), (.026, .072), (.026, .028), (.012, .012), (.012, .002)]
    if HI:
        for k in range(1, 48): ext([(z, y + k * PITCH) for z, y in slat], -hw, hw, 'ShutterWhite', 'x', 0, 20); box(DW - .04, .006, .016, 'ShutterGrey', 0, k * PITCH + .001, 0, 0)
    else:
        ks = range(1, 48); L = [(z, y + k * PITCH) for k in ks for z, y in ((-.012, .004), (-.026, .024), (-.026, .076), (-.012, .096))]; L += [(-z, y) for z, y in L[::-1]]; ext(L, -hw, hw, 'ShutterWhite', 'x', 0, 20)
    box(DW - .03, .085, .06, 'ShutterGrey', 0, .058, 0, .008); box(DW - .05, .02, .04, RUB, 0, .01, 0, .004)
    for sx in (-1, 1): box(.16, .03, .02, BLK, sx * .6, .07, .036, .006); box(.16, .03, .02, BLK, sx * .6, .07, -.036, .006)   # lift handles
    finish('dock-door')
    # one slat by itself, for a curtain that really winds up
    if HI: obj('DockDoor_Slat'); ext(slat, -hw, hw, 'ShutterWhite', 'x', 0, 20); finish('dock-door-slat')

def dock_post():
    obj('DockPost'); box(.3, DH, .3, YEL, 0, DH / 2, 0, .02)
    for k in range(5): box(.32, .3, .32, 'BlackPlastic', 0, .4 + .9 * k, 0, .012)
    box(.44, .016, .44, GREY, 0, .008, 0, .004); box(.302, .012, .302, YEL, 0, DH + .0, 0, .004)
    for x in (-1, 1):
        for z in (-1, 1): bolt(x * .19, .016, z * .19, '+y', .016, .018, ST)
    finish('dock-post')

def leveler():
    # origin = floor, door middle, on the wall's centre line, like the door; the plate lies z .31 to 1.9, 25 mm proud
    obj('DockLeveler_Plate', (0, 0, 1.9)); box(2.2, .018, 1.59, 'DockPlateSteel', 0, .009, 1.105, .005)
    zs, xs = (22, 30) if HI else (9, 13)               # tread plate: raised diamonds, turned both ways
    for i in range(zs):
        for k in range(xs):
            x, z = -1.02 + 2.04 * (k + .5) / xs, .37 + 1.36 * (i + .5) / zs; L, w = (.046, .013) if HI else (.10, .022); R = Matrix.Rotation(math.radians(45 if (i + k) % 2 else -45), 3, 'Y')
            q = [V((x, .018, z)) + R @ V(t) for t in ((-L / 2, 0, 0), (0, 0, w / 2), (L / 2, 0, 0), (0, 0, -w / 2))]; top = [V((x, .0225, z)) + R @ V(t) for t in ((-L / 4, 0, 0), (0, 0, w / 5), (L / 4, 0, 0), (0, 0, -w / 5))]
            solid(q + top, [[4, 5, 6, 7]] + [[a, (a + 1) % 4, 4 + (a + 1) % 4, 4 + a] for a in range(4)], 'DockPlateSteel', 10)
    for sx in (-1, 1): box(.05, .022, 1.585, YEL, sx * 1.073, .0135, 1.105, .003)
    rod(.0115, 2.1, ST, 0, .013, 1.865, 'x', 10); box(.14, .004, .08, BLK, 0, .0195, 1.76, 0)
    finish('dock-leveler')
def bumper():
    # origin = on the wall's outside face at floor level, middle of the bumper; z = out from the wall
    obj('DockBumper'); n = 6 if HI else 4; w = .24 / n
    for k in range(n): box(w - .003, .5, .128, RUB, -.12 + w * (k + .5), -.37, .074, .01)
    for x in (-.1235, .1235): box(.007, .44, .11, GREY, x, -.37, .058, .002)
    for y in (-.22, -.52): rod(.012, .262, ST, 0, y, .07, 'x', 8)
    box(.24, .5, .012, GREY, 0, -.37, .006, .002)
    finish('dock-bumper')

# ======================================================= PALLETS =======================================================
def pallet_at(M, old, seed):
    """Stringer pallet 1.25 x 1.05 x .145 m; forks go in from the x ends (and, through the notches, the sides)."""
    r = random.Random(seed); tones = ('WoodOld', 'WoodOldDark', 'WoodOld') if old else ('WoodLight', 'WoodMid', 'WoodMid', 'WoodDark')
    R = M.to_3x3(); at = M.translation
    def bx(w, h, d, m, x, y, z, b=.004): p = R @ V((x, y, z)) + at; box(w, h, d, m, *p, b, R)
    for z in (-.505, 0, .505):
        p = [(-.625, .022), (-.625, .12), (.625, .12), (.625, .022), (.42, .022), (.40, .058), (.20, .058), (.18, .022), (-.18, .022), (-.20, .058), (-.40, .058), (-.42, .022)]
        k = CUR[0]; tmp = Buf('t', (0, 0, 0)); OBJ['__t'] = tmp; CUR[0] = '__t'; ext(p, z - .02, z + .02, 'WoodOldDark' if old else 'WoodDark', 'z', .003 if HI else 0); CUR[0] = k; del OBJ['__t']
        emit([R @ v + at for v in tmp.v], [R @ n for n in tmp.n], tmp.f, tmp.m[0])
    xs = [-.555, -.375, -.187, 0, .187, .375, .555]
    for i, x in enumerate(xs):
        w = .14 if i in (0, 6) else .098; bx(w, .025, 1.05 - r.random() * .008, r.choice(tones), x + (r.random() - .5) * .006, .1325, 0)
        for z in (-.505, 0, .505):
            for d in (-.028, .028): p = R @ V((x + d, .1452, z)) + at; (bolt(*p, '+y', .005, .0006, 'NailSteel') if HI else None)
    for x in (-.555, -.29, 0, .29, .555): bx(.11 if abs(x) > .5 else .095, .022, 1.05 - r.random() * .008, r.choice(tones), x, .011, 0)
def pallets():
    for nm, old in (('pallet', 0), ('pallet-old', 1)): obj('Pallet' + ('_Old' if old else '')); pallet_at(Matrix.Identity(4), old, 3 + old); finish(nm)
    r = random.Random(7)
    for k in range(6):
        obj(f'PalletStack_{k + 1}', (0, k * .148, 0), into='PalletStack'); pallet_at(Matrix.Translation(((r.random() - .5) * .05, k * .148, 0)) @ Matrix.Rotation((r.random() - .5) * .06 + (math.pi if k == 4 else 0), 4, 'Y'), k == 2, 11 + k)
    finish('pallet-stack')

# ======================================================= EXTRAS (not in the game yet) ===================================
def extras():
    obj('WheelChock', (0, 0, 0))                       # nose toward -z: that side goes against the tyre
    ext(fillet([(-.13, 0), (-.13, .02), (.02, .17), (.09, .18), (.13, .15), (.13, 0)], [0, .01, .05, .02, .02, 0]), -.1, .1, YEL, 'x', .008)
    for k in range(4): box(.17, .012, .016, RUB, 0, .055 + k * .035, -.098 + k * .035, .003, Matrix.Rotation(math.radians(-45), 3, 'X'))
    box(.19, .012, .25, RUB, 0, .003, 0, .002); tube([(-.04, .175, .06), (-.04, .25, .06), (.04, .25, .06), (.04, .175, .06)], .009, ST, 8, .03)
    finish('wheel-chock')
    obj('DockLight_Bracket'); box(.12, .22, .02, YEL, 0, 0, .01, .004); rod(.02, .2, YEL, 0, 0, .055, 'y', 12)    # origin = wall bracket; swings about y
    for x in (-.04, .04):
        for y in (-.085, .085): bolt(x, y, .02, '+z', .011, .009, ST)
    obj('DockLight_Arm', (0, 0, .055))
    for y in (-.07, .07): tube([(0, y, .055), (0, y, 1.0)], .014, YEL, 8)
    for z in (.35, .68, 1.0): box(.02, .16, .02, YEL, 0, 0, z, .003)
    rod(.027, .06, BLK, 0, .07, .055, 'y', 12); rod(.027, .06, BLK, 0, -.07, .055, 'y', 12)
    obj('DockLight_Head', (0, 0, 1.03)); lathe([(0, -.09), (.06, -.085), (.075, -.05), (.115, .06), (.12, .075), (.108, .075), (.10, .055)], YEL, 0, -.02, 1.09, 'x', 18)
    rod(.098, .01, 'LampWhite', .055, -.02, 1.09, 'x', 18); box(.05, .03, .06, BLK, 0, .0, 1.02, .006)
    finish('dock-light')
    obj('Bollard'); rod(.10, .95, YEL, 0, .475, 0, 'y', 20, False); lathe([(.10, .95), (.092, .98), (.065, 1.012), (0, 1.03)], YEL, 0, 0, 0, s=20)
    for y in (.62, .78): rod(.103, .05, BLK, 0, y, 0, 'y', 20)
    lathe([(.17, 0), (.17, .012), (.10, .014)], GREY, 0, 0, 0, s=20); bolts_round(0, .012, 0, .14, 4, '+y', .012, .78)
    finish('bollard')
    # lip: hinged at the leveler plate's wall-side edge, bridges the gap onto the trailer deck. Origin = hinge line (z .31 in the door's frame)
    obj('DockLeveler_Lip'); box(1.9, .014, .80, 'DockPlateSteel', 0, .016, -.41, .005); rod(.0115, 1.9, ST, 0, .012, 0, 'x', 10); finish('dock-leveler-lip')

trailer(); tractor(); dock_door(); dock_post(); leveler(); bumper(); pallets(); extras()
if __name__ == '__main__': save(os.path.join(HERE, '..'), 'dock-source.blend')
