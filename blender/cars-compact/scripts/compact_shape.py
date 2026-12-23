"""The compact's skin as one formula. x to the driver's side, y up, z to the nose, metres. Own design: short, tall, round-faced."""
from surf import *
ZF, ZR, YW, RW, RA, XW = 1.110, -.995, .268, .268, .306, .688     # axles, wheel centre height, tyre radius, arch opening, wheel middle
W = spline([1.7, 1.45, 1.11, .75, 0, -.6, -1.0, -1.35, -1.65], [.690, .748, .779, .785, .786, .790, .788, .765, .715])
SEC = spline([.12, .19, .27, .36, .48, .62, .74, .83, .90, .97, 1.05, 1.2], [-.10, -.046, -.016, -.003, .0, -.002, -.006, -.016, -.032, -.056, -.09, -.2])
YS = spline([1.7, 1.2, .6, 0, -.6, -1.1, -1.7], [.700, .738, .768, .786, .800, .808, .806])     # the one crease, lamp to lamp
FZ = spline([.08, .16, .25, .34, .44, .54, .64, .73, .81, .90], [1.50, 1.575, 1.635, 1.664, 1.672, 1.666, 1.646, 1.608, 1.545, 1.44])
HD = spline([1.75, 1.6, 1.4, 1.2, 1.0, .8, .4, 0, -.7, -1.7], [.665, .752, .826, .872, .905, .932, .957, .965, .975, .975])
BG = spline([.95, .75, .3, -.3, -.9, -1.3, -1.6], [.665, .690, .718, .726, .710, .672, .625])
ZW = spline([.80, .93, 1.05, 1.18, 1.30, 1.40, 1.5], [.955, .815, .693, .565, .440, .325, .20])
RF = spline([.6, .35, .1, -.25, -.7, -1.1, -1.35, -1.6], [1.325, 1.388, 1.424, 1.442, 1.428, 1.388, 1.350, 1.300])
RR = spline([.12, .20, .28, .37, .47, .60, .75, .88, 1.0, 1.12, 1.25, 1.36, 1.45], [-1.40, -1.485, -1.546, -1.580, -1.588, -1.582, -1.570, -1.553, -1.518, -1.456, -1.368, -1.280, -1.20])
BT = spline([1.7, 1.5, 1.1, 0, -1.0, -1.35, -1.65], [.225, .178, .162, .162, .168, .195, .275])
HANDLES = (-.205,); YH = .842
def rho(z, y): return np.minimum(np.hypot(z - ZF, y - YW), np.hypot(z - ZR, y - YW))
def side(z, y):
    d = y - YS(z); r = .005; fade = (1 - step(1.15, 1.45, z)) * step(-1.52, -1.25, z)
    s = W(z) + SEC(y) - .10 * fade * (np.sqrt(d * d + r * r) - r) * np.exp(-(d / .10)**2)
    s = s - .010 * fade * step(0, .10, -d) * step(.42, .60, y)                                    # the flank falls in under the crease
    mid = step(.74, .55, z) * step(-.62, -.45, z)
    d2 = y - .345; s = s + .055 * mid * (np.sqrt(d2 * d2 + 4e-5) - .0063) * np.exp(-(d2 / .07)**2)  # small tuck above the sill
    for hz in HANDLES: s = s - .016 * np.exp(-(((z - hz) / .070)**4 + ((y - YH) / .030)**4))
    q = rho(z, y); hi = 1 - step(.64, .86, y)
    return s + .015 * (1 - step(.330, .398, q)) * hi + .010 * np.exp(-((q - .37) / .09)**2) * hi   # rounded eyebrow over each wheel
def hoodline(z): return .27 + .15 * step(1.55, .85, z)
def body(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; x2 = x * x
    s = x - side(z, y)
    bulge = .011 * step(-.045, .012, hoodline(z) - x) * (1 - step(1.35, 1.6, z)) * step(.5, .8, z)
    top = y - (HD(z) - .11 * x2 + bulge)
    fr = z - (FZ(y) - .18 * x2 - .44 * x2 * x2)
    rr = RR(y) + .11 * x2 + .24 * x2 * x2 - z
    bot = BT(z) - y
    low = smax(s, top, .115); low = smax(low, .92 * fr, .30); low = smax(low, .95 * rr, .21); low = smax(low, bot, .05)
    gs = .95 * (x - (BG(z) - .30 * (y - .95) - .20 * (y - .95)**2))
    ws = .70 * (z - (ZW(y) - .17 * x2 - .14 * x2 * x2)); rf = y - (RF(z) - .13 * x2)
    gh = smax(smax(gs, rf, .115), ws, .070); gh = smax(gh, .90 * rr, .12); gh = smax(gh, .80 - y, .02)
    return smin(low, gh, .035)
BOX = ((0, .12, -1.68), (.88, 1.50, 1.74))
