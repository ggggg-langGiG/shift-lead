"""The robot (mRobot in js/machines.js): the same machine for unloading and loading. Every joint is its own object,
driven exactly as robotCycle / armIK (js/render.js) drive the game's."""
import kit
from kit import *
PZ, SH_Y, L1, L2, DROP, LW = 1.95, .82, 1.25, 1.45, .55, .35            # the game's numbers (machines.js)
def ik(yaw, R, y):
    """armIK: angles of the two links for a wrist R out and y up (arm space). Returned as rotation.x of LowerArm, UpperArm + the elbow's place."""
    dy = y - SH_Y; d = min(L1 + L2 - .002, max(abs(L1 - L2) + .002, math.hypot(R, dy)))
    th = math.atan2(dy, R) + math.acos(max(-1, min(1, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)))); E = (0, SH_Y + L1 * math.sin(th), -L1 * math.cos(th))
    rx = lambda a, b: -math.atan2(b[1] - a[1], b[2] - a[2])
    return rx((0, SH_Y, 0), E), rx(E, (0, y, -R)), E

def motor(x0, sx, y, z, r, l, mat=GRY):
    """A servo motor on its side: flange, ribbed body, end cover, plug box. Starts at x0, runs sx * l."""
    R_ = AX['x'] if sx > 0 else Matrix(((0, -1, 0), (1, 0, 0), (0, 0, 1))); k = 5 if kit.HI else 3; p = [(r, 0), (r, .02), (r * .86, .022)]; g = (l - .06) / k
    for i in range(k): h = .025 + g * i; p += [(r * .86, h + g * .15), (r * .97, h + g * .28), (r * .97, h + g * .72), (r * .86, h + g * .85)]
    p += [(r * .86, l - .034), (r * .9, l - .03), (r * .9, l - .008), (r * .8, l), (0, l)]
    lathe(p, mat, x0, y, z, s=18, rot=R_)
    box(.07, .035, .07, BLK, x0 + sx * l * .55, y + r + .012, z, .006)

def robot(B_=dict(yaw=0, R=1.775, y=1.61, hy=math.pi)):
    # ---- pedestal: floor plate, welded box, top plate
    obj('Robot_Pedestal', (0, 0, PZ))
    box(1.5, .05, 1.5, GALV, 0, .025, 0, .008, skip='-y')
    box(1.0, .93, 1.0, GRY, 0, .515, 0, .02, skip='-y +y'); box(1.2, .07, 1.2, GRY, 0, 1.015, 0, .012)
    for a in range(4):                                  # corner gussets under the top plate and on the floor plate
        M = Matrix.Rotation(a * math.pi / 2, 3, 'Y')
        for s in (-1, 1):
            for tri, y in ((((0, 0), (.09, 0), (0, -.2)), .98), (((0, 0), (0, .2), (.12, 0)), .05)):
                pts = [(.5 + u, y + v) for u, v in tri]; w = .012
                for t in (-1, 1): emit([M @ V((p[0], p[1], s * .36 + t * w)) for p in pts], [M @ V((0, 0, t))] * 3, [[0, 1, 2]], GRY)
                i, j = ((1, 2) if y > .5 else (1, 2)); P = [M @ V((pts[k][0], pts[k][1], s * .36 + t * w)) for k, t in ((i, -1), (j, -1), (j, 1), (i, 1))]
                emit(P, [M @ V((.8, -.45 if y > .5 else .55, 0))] * 4, [[0, 1, 2, 3]], GRY)
        for u in (-.65, 0, .65):                        # floor anchors
            if a in (0, 2) or u == 0:
                q = M @ V((.65, 0, u)); lathe([(.045, .05), (.045, .056), (.026, .057), (.026, .074), (.012, .075), (.012, .095), (0, .095)], DRK, q.x, 0, q.z, s=8)
    plate(-.3, .3, -.27, .27, .012, GRY, '-z', (0, .5, -.5), .004)                    # access cover toward the walkway, cable entry at the back
    for x in (-.27, .27):
        for y in (-.24, .24): bolt(x, .5 + y, -.512, '-z', .012)
    plate(-.17, .17, -.12, .12, .05, BLK, '+x', (.5, .3, .15), .008)
    for z in (.07, .15, .23): tube([(.55, .3, z), (.6, .3, z), (.6, .06, z)], .017, BLK, 6, .05)
    # ---- turning base (axis 1): origin on the turntable's middle, turns about Y
    obj('Robot_Turntable', (0, 1.05, PZ), None, (0, B_['yaw'], 0))
    lathe([(.6, 0), (.6, .05), (.575, .06), (.575, .075), (.56, .085), (.56, .17), (.53, .2), (0, .2)], YEL, 0, 0, 0, s=36)
    for i in range(20 if kit.HI else 10): a = 2 * math.pi * (i + .5) / (20 if kit.HI else 10); bolt(.588 * math.cos(a), .05, .588 * math.sin(a), '+y', .011)
    loft([(.19, .86, .98, .2, 0, .03), (.26, .80, .92, .18, 0, .03), (.33, .73, .82, .1, 0, .05), (.50, .70, .78, .08, 0, .05), (.545, .66, .72, .07, 0, .05)], YEL, 'y', 3, (False, True))
    for s in (-1, 1):                                   # the two cheeks that carry the shoulder
        o = [(-.27, .42), *arc(0, SH_Y, .27, -20, 200, 14 if kit.HI else 9)[::-1][::-1], (-.25, .42)]
        o = [(.33, .42)] + arc(0, SH_Y, .255, 0, 180, 14 if kit.HI else 9) + [(-.30, .42)]
        extrude(o, s * .195, s * .335, YEL, 'x', bev=.012)
        lathe([(.225, 0), (.225, .03), (.205, .045), (.17, .045), (.165, .035), (0, .035)] if s < 0 else [(.225, 0), (.225, .055), (.21, .07), (0, .07)], YEL, s * .335, SH_Y, 0, s=24, rot=AX['x'] if s > 0 else Matrix(((0, -1, 0), (1, 0, 0), (0, 0, 1))))
        motor(s * (.40 if s > 0 else .37), s, SH_Y, 0, .16, .22 if s > 0 else .25)
        for i in range(8): a = 2 * math.pi * (i + .5) / 8; bolt(s * (.38 if s < 0 else .39), SH_Y + .188 * math.sin(a), .188 * math.cos(a), '+x' if s > 0 else '-x', .011)
    loft([(.35, .50, .42, .05, 0, .56), (.42, .55, .5, .07, 0, .55), (.70, .55, .5, .07, 0, .55), (.77, .49, .42, .05, 0, .54)], DRK, 'z', 3, (False, True))   # counterweight
    for x in (-.17, .17): torus(.028, .008, PST, x, .81, .55, 'z', 12, 5)
    lathe([(.11, 0), (.11, .16), (.1, .17), (0, .17)], GRY, -.24, .54, -.24, s=16)                                                             # axis 1 motor standing on the base
    box(.07, .06, .07, BLK, -.24, .74, -.24, .006); tube([(-.24, .765, -.24), (-.24, .8, -.24), (-.13, .8, -.3), (-.05, .6, -.36), (-.05, .5, -.36)], .014, BLK, 6, .04)
    # ---- lower arm (axis 2): origin in the shoulder, the arm runs along local +z to the elbow
    a1, a2, E = ik(0, B_['R'], B_['y'])
    obj('Robot_LowerArm', (0, SH_Y, 0), 'Robot_Turntable', (a1, 0, 0))
    lathe([(0, -.19), (.21, -.19), (.225, -.175), (.225, .175), (.21, .19), (0, .19)], YEL, 0, 0, 0, 'x', 24)
    loft([(.02, .34, .32, .05), (.17, .33, .325, .06), (.34, .27, .27, .06), (.80, .235, .235, .055), (1.02, .25, .26, .055), (1.15, .30, .32, .05), (1.25, .30, .33, .05)], YEL, 'z', 3, (False, True))
    tube([(.0, .15, .17), (.0, .165, .3), (.0, .155, .62), (.0, .165, .95), (0, .2, 1.08)], .024, BLK, 8, .08)
    for z in (.34, .64, .94): box(.09, .05, .035, DRK, 0, .147, z, .006)
    # ---- upper arm (axis 3): origin in the elbow, runs along local +z to the wrist
    obj('Robot_UpperArm', E, 'Robot_Turntable', (a2, 0, 0))
    lathe([(0, -.25), (.15, -.25), (.155, -.235), (.155, -.2), (.205, -.195), (.22, -.18), (.22, .18), (.205, .195), (.155, .2), (.155, .235), (0, .235)], YEL, 0, 0, 0, 'x', 24)
    motor(.215, 1, 0, 0, .15, .17)
    for i in range(8): a = 2 * math.pi * (i + .5) / 8; bolt(-.197, .178 * math.sin(a), .178 * math.cos(a), '-x', .010)
    loft([(-.24, .19, .19, .05), (-.22, .24, .24, .06), (.0, .25, .27, .06), (.22, .25, .26, .055), (.42, .205, .215, .05), (1.12, .165, .175, .04), (1.27, .2, .19, .045), (1.45, .2, .19, .045)], YEL, 'z', 3, (True, True))
    lathe([(0, -.115), (.105, -.115), (.115, -.105), (.115, .105), (.105, .115), (0, .115)], YEL, 0, 0, L2, 'x', 20)
    for i, (x, y) in enumerate(((-.06, .06), (.06, .06), (0, -.06))): lathe([(.045, 0), (.045, .11), (.035, .12), (0, .12)], GRY, x, y, -.235, s=12, rot=Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))))   # wrist motors behind the elbow
    path = [(0, .15, .10), (0, .172, .24), (0, .16, .6), (0, .15, 1.0), (0, .14, 1.28)]; tube(path, .03, BLK, 8, .1)      # the hose pack along the underside
    for z, y in ((.24, .165), (.62, .155), (1.02, .146)): box(.1, .055, .04, DRK, 0, y - .008, z, .006)
    if kit.HI:
        for i in range(46): t = .27 + i * .021; torus(.03, .0045, RUB, 0, .172 - (t - .24) * .031, t, 'z', 12, 4)
    # ---- wrist: stays upright in the game (only moves), hangs the tool post
    obj('Robot_Wrist', (0, B_['y'], -B_['R']), 'Robot_Turntable')
    for s in (-1, 1): lathe([(.13, 0), (.13, .035), (.115, .05), (0, .05)], DRK, s * .12, 0, 0, s=20, rot=AX['x'] if s > 0 else Matrix(((0, -1, 0), (1, 0, 0), (0, 0, 1))))
    for s in (-1, 1): extrude([(-.07, -.17), (.07, -.17)] + arc(0, 0, .1, 0, 180, 8), s * .121, s * .155, DRK, 'x', bev=.006)
    loft([(-.24, .15, .15, .03), (-.20, .31, .17, .03), (-.165, .31, .17, .03), (-.15, .29, .15, .03)], DRK, 'y', 3)
    lathe([(.06, -.42), (.06, -.23)], GRY, 0, 0, 0, s=18); lathe([(0, -.445), (.085, -.445), (.092, -.438), (.092, -.415), (.085, -.405), (.06, -.405)], PST, 0, 0, 0, s=20)
    bolts_round(0, -.405, 0, .076, 6, '+y', .007)
    # ---- head turn (axis about Y): lines the head up with the lanes
    obj('Robot_HeadTurn', (0, -DROP, 0), 'Robot_Wrist', (0, B_['hy'], 0))
    lathe([(0, .104), (.09, .104), (.09, .084), (.055, .074), (0, .074)][::-1], DRK, 0, 0, 0, s=20)
    for s in (-1, 1): extrude([(-.035, .08)] + arc(0, 0, .034, 180, 360, 6) + [(.035, .08)], s * .062, s * .098, DRK, 'x', bev=.004)
    rod(.017, .3, PST, 0, 0, 0, 'x', 12)
    # ---- the head (tips about X, 90 degrees to face the rack): origin on the pivot in the middle of the plate
    obj('Robot_Head', (0, 0, 0), 'Robot_HeadTurn')
    w, d, s_, c = .775, .4, .112, .03                  # the plate is slotted where the tool post swings in when the head tips
    extrude([(-w + c, d), (-w, d - c), (-w, -d + c), (-w + c, -d), (-s_, -d), (-s_, .1), (s_, .1), (s_, -d), (w - c, -d), (w, -d + c), (w, d - c), (w - c, d)], -.02, .02, ALU, 'y', bev=.004)
    for z in (-.375, .375):                            # stiffeners
        if z > 0: box(1.55, .07, .05, DRK, 0, .055, z, .008)
        else:
            for s in (-1, 1): box(.655, .07, .05, DRK, s * .4475, .055, z, .008)
    for x in (-.35, .35): box(.05, .055, .7, DRK, x, .0475, 0, .008)
    for s in (-1, 1): box(.055, .11, .13, DRK, s * .148, .0, 0, .008); box(.10, .02, .2, DRK, s * .165, .03, 0, .004)
    # air manifold and hoses on top
    box(.30, .05, .07, BLK, .0, .046, .22, .006); box(.2, .045, .05, GRY, 0, .092, .22, .006)
    for i in range(4): rod(.008, .03, PST, -.075 + i * .05, .125, .22, 'y', 8)
    for i in range(4):
        for q in (0, 1):
            x = -.525 + i * .35; z = (1 if q else -1) * LW / 2; xm = (-.13 + i * .02) if i < 2 else (.07 + (i - 2) * .06); zz = .29 if q == 0 else .25
            tube([(max(-.15, min(.15, x)), .05, zz - .03), (x + (.05 if x < 0 else -.05), .062, zz - .03), (x + (.05 if x < 0 else -.05), .062, z), (x, .07, z), (x, .035, z)], .007, BLK, 5, .03)
    for i in range(4):                                 # 8 neck grippers: a ring on two hangers, a cup over the cap, three soft jaws
        for q in (0, 1):
            x, z = -.525 + i * .35, (1 if q else -1) * LW / 2
            torus(.13, .013, ALU, x, -.13, z, 'y', 24, 6)
            for s in (-1, 1): box(.03, .102, .012, ALU, x, -.069, z + s * .131, .003); box(.04, .012, .03, ALU, x, -.024, z + s * .128, .002)
            lathe([(.028, -.02), (.028, -.032), (.055, -.036), (.065, -.046), (.065, -.078), (.056, -.08), (.05, -.066), (0, -.062)], RUB, x, 0, z, s=14)
            lathe([(.022, .02), (.022, .045), (.012, .048), (.012, .06), (0, .06)], PST, x, 0, z, s=8)
            for t in range(3):
                a = 2 * math.pi * t / 3 + math.pi / 6; M = Matrix.Rotation(-a, 3, 'Y'); p = V((x, -.13, z)) + M @ V((.098, 0, 0)); box(.05, .022, .03, DRK, *p, .004, M); p = V((x, -.13, z)) + M @ V((.0705, 0, 0)); box(.009, .04, .042, RUB, *p, .003, M)

def closeup():
    """The robot-head close-up of the mini-game (js/mg-robot.js), in its own scale: slots .46 x .62 apart, plate middle at y 1.75, belt top at y 0, camera on +z."""
    PX, Z, S = .46, .62, 1.314
    obj('Closeup_Head', (0, 1.75, 0)); w, d, s_, c = 1.07, .77, .147, .04; yp = -.05
    extrude([(-w + c, d), (-w, d - c), (-w, -d + c), (-w + c, -d), (-s_, -d), (-s_, .13), (s_, .13), (s_, -d), (w - c, -d), (w, -d + c), (w, d - c), (w - c, d)], yp - .02, yp + .02, ALU, 'y', bev=.005)
    box(2.14, .09, .065, DRK, 0, .015, .725, .01)
    for s in (-1, 1):
        box(.915, .09, .065, DRK, s * .6125, .015, -.725, .01); box(.065, .07, 1.385, DRK, s * PX, .005, 0, .01)
        box(.072, .145, .17, DRK, s * .195, .0, 0, .01); box(.13, .026, .26, DRK, s * .217, -.017, 0, .005)
        for z in (-.105, .105): bolt(s * .25, -.004, z, '+y', .013, .012)
        for z in (-.66, .66): bolt(s * PX, .04, z, '+y', .013, .012)
        for x in (.75, 1.02): bolt(s * x, .06, .725, '+y', .013, .012); bolt(s * x, .06, -.725, '+y', .013, .012)
    rod(.022, .39, PST, 0, 0, 0, 'x', 14)
    box(.40, .065, .09, BLK, 0, .002, .42, .008); box(.26, .06, .065, GRY, 0, .064, .42, .008)
    for i in range(4): rod(.010, .04, PST, -.1 + i * .066, .11, .42, 'y', 8)
    for i in range(4):                                                   # an air hose from the manifold to every gripper
        for q in (0, 1):
            x, z = (i - 1.5) * PX, (1 if q else -1) * Z / 2; m = .39 if q else .45; e = (.06 if abs(x) < .3 else -.06) * (1 if x > 0 else -1)
            tube([(.12 if x > 0 else -.12, .055, m), (x + e, .055, m), (x + e, .055, z), (x, .055, z), (x, -.01, z)], .009, BLK, 6, .025)
            lathe([(.03, -.03), (.03, -.005), (.017, 0), (.017, .014), (0, .014)], PST, x, 0, z, s=10)
    # ---- the arm coming down from above (moves with the head)
    obj('Closeup_ArmStub', (0, 0, 0), 'Closeup_Head'); y = .72
    lathe([(0, .137), (.118, .137), (.118, .110), (.072, .097), (0, .097)][::-1], DRK, 0, 0, 0, s=24)
    for s in (-1, 1): extrude([(-.046, .105)] + arc(0, 0, .045, 180, 360, 8) + [(.046, .105)], s * .082, s * .129, DRK, 'x', bev=.005)
    lathe([(0, .137), (.112, .137), (.121, .146), (.121, .176), (.112, .189), (.079, .189)], PST, 0, 0, 0, s=24); lathe([(.079, .189), (.079, .43)], GRY, 0, 0, 0, s=24)
    bolts_round(0, .189, 0, .100, 6, '+y', .009)
    loft([(.405, .20, .20, .04), (.457, .41, .223, .04), (.503, .41, .223, .04), (.523, .38, .197, .04)], DRK, 'y', 3)
    L_ = Matrix(((0, -1, 0), (1, 0, 0), (0, 0, 1)))
    for s in (-1, 1):
        lathe([(.171, 0), (.171, .046), (.151, .066), (0, .066)], DRK, s * .157, y, 0, s=24, rot=AX['x'] if s > 0 else L_)
        extrude([(-.092, .497), (.092, .497)] + [(u, v + y) for u, v in arc(0, 0, .131, 0, 180, 10)], s * .159, s * .204, DRK, 'x', bev=.008)
    rod(.150, .312, YEL, 0, y, 0, 'x', 24)
    loft([(y + .02, .25, .25, .05), (y + .22, .25, .22, .05), (y + .32, .27, .25, .05), (1.65, .30, .30, .05)], YEL, 'y', 3)
    tube([(.05, .30, -.079), (.05, .30, -.19), (.05, .62, -.215), (.05, 1.02, -.17), (.05, 1.65, -.185)], .022, BLK, 8, .08)
    for v in (1.05, 1.42): box(.09, .03, .075, DRK, .05, v, -.155, .005)
    # ---- eight grippers, each its own object: the slot numbers of the game (1-4 front row, 5-8 back row), origin = the game's cup
    for k in range(8):
        obj(f'Closeup_Cup_{k + 1}', ((k % 4 - 1.5) * PX, -.13, (1 if k < 4 else -1) * Z / 2), 'Closeup_Head')
        lathe([(.040, .060), (.040, .052), (.078, .046), (.086, .036), (.086, -.004), (.078, -.008), (.069, -.004), (.066, .034), (0, .038)], RUB, 0, 0, 0, s=20)     # bell over the cap
        torus(.118, .013, ALU, 0, -.055, 0, 'y', 28, 7)
        for s in (-1, 1): box(.035, .113, .013, ALU, 0, .0035, s * .118, .003); box(.05, .014, .04, ALU, 0, .053, s * .118, .003); bolt(0, .046, s * .130, '-y', .007, .005)
        for t in range(3):                                               # three soft jaws round the neck
            M = Matrix.Rotation(-(2 * math.pi * t / 3 + math.pi / 6), 3, 'Y'); f = lambda r: M @ V((r, -.055, 0)); box(.045, .024, .034, DRK, *f(.091), .004, M); box(.010, .034, .044, RUB, *f(.066), .003, M)
        empty(f'LIVE_Bottle_{k + 1}', ((k % 4 - 1.5) * PX, -.81, (1 if k < 4 else -1) * Z / 2), 0, 'Closeup_Head')
    # ---- the belt under the head: top at y 0, where a dropped bottle lies
    obj('Closeup_Belt'); n = 6; g = .012; wz = (2.12 - g * (n - 1)) / n
    for k in range(n):
        z = -.96 + wz / 2 + k * (wz + g); x = 2.3; V_ = [(-x, 0, z - wz / 2), (-x, 0, z + wz / 2), (x, 0, z + wz / 2), (x, 0, z - wz / 2)]
        emit(V_, [(0, 1, 0)] * 4, [[0, 1, 2, 3]], 'ChainBelt', [(0, 0), (0, 1), (4.6 / .33, 1), (4.6 / .33, 0)])
    box(4.596, .066, 2.12, DRK, 0, -.045, .1, 0)
    for s in (-1, 1):
        box(4.6, .076, .036, ST, 0, -.042, .1 + s * 1.082, .004)
        for i in range(8): bolt(-2.1 + i * .6, -.042, .1 + s * 1.1, '+z' if s > 0 else '-z', .013, .003)
