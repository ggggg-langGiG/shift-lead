from surf import *
ZF, ZR, YW, RW, RA = 1.325, -1.284, .310, .310, .350     # axles, wheel centre height, tyre radius, arch opening
W = spline([2.18, 1.8, 1.325, .8, 0, -.8, -1.284, -1.75, -2.18], [.765, .820, .842, .848, .850, .852, .850, .822, .762])
SEC = spline([.12, .17, .23, .31, .40, .52, .64, .75, .82, .90, 1.0, 1.2], [-.090, -.052, -.022, -.005, -.008, -.024, -.022, -.007, .0, -.012, -.045, -.13])
YS = spline([2.18, 1.5, .8, 0, -.8, -1.5, -2.18], [.735, .778, .802, .822, .842, .862, .874])   # shoulder crease: lamp to lamp, rising to the tail
FZ = spline([.10, .18, .28, .40, .50, .60, .68, .75, .82], [2.03, 2.115, 2.158, 2.174, 2.180, 2.176, 2.160, 2.120, 2.040])
HD = spline([2.2, 2.0, 1.7, 1.3, .95, .5, 0, -.7, -1.4, -1.7, -2.0, -2.2], [.758, .800, .842, .884, .914, .932, .945, .961, .978, .981, .977, .971])
BG = spline([1.0, .8, .3, -.3, -.9, -1.3, -1.7], [.610, .632, .664, .672, .658, .632, .585])       # half width of the glasshouse at y 1.10
ZW = spline([.75, .85, .92, 1.05, 1.18, 1.28, 1.36], [1.16, 1.00, .880, .640, .395, .185, -.02])          # windscreen
ZB = spline([.80, .90, .98, 1.08, 1.18, 1.27, 1.36], [-1.94, -1.78, -1.650, -1.470, -1.260, -1.030, -.70])  # back window
RF = spline([.5, .1, -.2, -.6, -1.0, -1.5], [1.302, 1.337, 1.346, 1.338, 1.306, 1.245])
RR = spline([.13, .20, .30, .42, .54, .64, .74, .84, .92, .98, 1.05], [-2.04, -2.115, -2.165, -2.180, -2.176, -2.158, -2.138, -2.130, -2.134, -2.142, -2.15])
BT = spline([2.2, 1.9, 1.325, 0, -1.284, -1.8, -2.2], [.205, .170, .155, .150, .160, .195, .255])
HANDLES = (-.095, -.975)
def rho(z, y): return np.minimum(np.hypot(z - ZF, y - YW), np.hypot(z - ZR, y - YW))
def side(z, y):
    d = y - YS(z); r = .006
    s = W(z) + SEC(y) - .13 * (np.sqrt(d * d + r * r) - r)
    m = step(1.10, .75, z) * step(-1.02, -.75, z); d2 = y - (.335 + .055 * (.9 - z) / 1.7)      # low swage on the doors, climbing to the rear wheel
    s = s + m * (.16 * (np.sqrt(d2 * d2 + 3e-5) - .0055) * np.exp(-(d2 / .075)**2))
    for hz in HANDLES: s = s - .013 * np.exp(-(((z - hz) / .056)**4 + ((y - .787 - .012 * (hz < -.5)) / .026)**4))
    q = rho(z, y); return s + .017 * np.exp(-((q - .375) / .075)**2) * step(.26, .45, y) * (1 - step(.66, .82, y))   # soft lip round the arches
def hoodline(z): return .36 + .20 * (1 - step(.9, 2.1, z))
def body(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; x2 = x * x
    s = x - side(z, y)
    a = x - hoodline(z); bulge = .012 * step(-.045, .012, -a) * (1 - step(1.8, 2.08, z)) * step(.5, .9, z)
    lip = .004 * step(-2.0, -2.135, z)
    dish = .010 * step(-1.66, -1.80, z) * (1 - step(.45, .60, x))                                                      # the boot lid sits a touch lower than the wings
    top = y - (HD(z) - .085 * x2 + bulge + lip - dish * 0)
    fr = z - (FZ(y) - .13 * x2 - .19 * x2 * x2)
    rr = RR(y) + .085 * x2 + .15 * x2 * x2 - z
    bot = BT(z) - y
    low = smax(s, top, .085); low = smax(low, .92 * fr, .15); low = smax(low, .95 * rr, .050 + .13 * (1 - step(.72, .93, y))); low = smax(low, bot, .05)
    gs = .92 * (x - (BG(z) - .40 * (y - 1.10) - .42 * (y - 1.10)**2))
    ws = .50 * (z - (ZW(y) - .14 * x2 - .16 * x2 * x2)); bw = .50 * (ZB(y) + .13 * x2 + .25 * x2 * x2 - z); rf = y - (RF(z) - .115 * x2)
    gh = smax(smax(gs, rf, .10), ws, .065); gh = smax(gh, bw, .075); gh = smax(gh, .76 - y, .02)
    return smin(low, gh, .035)
BOX = ((0, .10, -2.24), (.92, 1.40, 2.24))
