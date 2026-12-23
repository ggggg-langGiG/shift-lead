"""The sports car's skin as one formula. Everything about its stance is in these curves."""
from surf import *
ZF, ZR, YW, RW, RA = 1.200, -1.265, .318, .318, .352     # axles, wheel centre height, tyre radius, arch opening
W = spline([2.0, 1.75, 1.5, 1.2, .85, .4, 0, -.4, -.8, -1.2, -1.6, -2.0], [.775, .838, .872, .884, .872, .846, .838, .850, .882, .904, .888, .815])      # half width in plan: pinched at the doors
SEC = spline([.10, .17, .25, .35, .47, .60, .72, .85, 1.0, 1.2], [-.115, -.062, -.028, -.007, .0, -.006, -.026, -.070, -.15, -.29])
HD = spline([2.05, 1.9, 1.7, 1.45, 1.2, .9, .6, 0, -.6, -1.1, -1.5, -1.8, -1.95, -2.1], [.430, .512, .597, .672, .726, .776, .812, .838, .852, .862, .866, .870, .880, .896])   # hood / deck height in the middle
RID = spline([2.05, 1.8, 1.55, 1.25, .95, .6, .2, -.2, -.6, -.95, -1.25, -1.55, -1.85, -2.1], [.030, .070, .106, .124, .110, .068, .034, .032, .062, .098, .108, .080, .038, .02])      # how far the fender crests stand above it
RX = spline([2.0, 1.2, .3, -.5, -1.2, -2.0], [.60, .665, .70, .705, .685, .62])                    # where the crest runs
FZ = spline([.08, .16, .25, .34, .42, .50, .58, .66, .76, .90], [1.88, 1.960, 2.003, 2.018, 2.006, 1.960, 1.880, 1.76, 1.58, 1.30])
RR = spline([.10, .20, .30, .40, .50, .60, .70, .78, .85, .92, 1.0], [-1.62, -1.71, -1.800, -1.872, -1.898, -1.898, -1.888, -1.890, -1.906, -1.926, -1.935])
BG = spline([1.0, .7, .4, 0, -.4, -.8, -1.2, -1.5, -1.8], [.66, .70, .715, .724, .712, .666, .588, .510, .42])
ZW = spline([.76, .84, .92, 1.0, 1.08, 1.14, 1.20], [.74, .550, .378, .200, .005, -.165, -.38])
RF = spline([.4, .1, -.12, -.30, -.50, -.75, -1.05, -1.35, -1.6, -1.9], [1.09, 1.150, 1.174, 1.180, 1.172, 1.142, 1.078, .984, .890, .76])
BT = spline([2.0, 1.75, 1.2, 0, -1.2, -1.7, -2.0], [.175, .150, .135, .130, .150, .195, .27])
def rho(z, y): return np.minimum(np.hypot(z - ZF, y - YW), np.hypot(z - ZR, y - YW))
def crease(z): return .470 + .175 * step(.72, -.95, z)            # the one line on the door, climbing from the vent into the haunch
def side(z, y):
    s = W(z) + SEC(y); fade = step(.86, .62, z) * step(-.92, -.55, z)
    d = y - crease(z); u = np.maximum(-d, 0) / .062; s = s - fade * .031 * u * np.exp(1 - u)             # a fold: sharp on the line, hollow under it
    q = rho(z, y); return s + .016 * np.exp(-((q - .385) / .075)**2) * step(.25, .5, y) * (1 - step(.68, .84, y))
def topy(x, z): return HD(z) - .080 * x * x + RID(z) * np.exp(-((x - RX(z)) / .185)**2) - RID(z) * np.exp(-(RX(z) / .185)**2)
def glasshouse(P):
    """side glass, windscreen and roof planes: where two are equal is the pillar or the roof edge"""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; x2 = x * x; v = y - .84
    return .88 * (x - (BG(z) - .44 * v - .75 * v * np.maximum(v, 0))), .52 * (z - (ZW(y) - .20 * x2 - .16 * x2 * x2)), .93 * (y - (RF(z) - .16 * x2))
def body(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; x2 = x * x
    s = x - side(z, y); top = .95 * (y - topy(x, z))
    fr = z - (FZ(y) - .20 * x2 - .36 * x2 * x2); rr = RR(y) + .11 * x2 + .22 * x2 * x2 - z; bot = BT(z) - y
    low = smax(s, top, .20); low = smax(low, .88 * fr, .13); low = smax(low, .95 * rr, .10 - .062 * step(.70, .84, y) * step(.75, .55, x)); low = smax(low, bot, .04)
    gs, ws, rf = glasshouse(P)
    gh = smax(smax(gs, rf, .15), ws, .06); gh = smax(gh, np.maximum(.70 - y, -1.70 - z), .02)
    return smin(low, gh, .035)
BOX = ((0, .09, -2.08), (.96, 1.24, 2.08))
