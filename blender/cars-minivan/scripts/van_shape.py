"""The minivan's body as one formula: cab forward, short sloping nose, tall glass, upright tail."""
from surf import *
ZF, ZR, YW, RW, RA = 1.36, -1.48, .325, .325, .372     # axles, wheel centre height, tyre radius, arch opening
HY = .935                                              # door handle height
W = spline([2.3, 1.95, 1.43, .9, 0, -.8, -1.48, -1.9, -2.3], [.775, .850, .893, .904, .908, .909, .905, .886, .845])
SEC = spline([.13, .20, .28, .37, .47, .60, .74, .87, .97, 1.06, 1.2], [-.105, -.060, -.026, -.007, .000, -.001, -.003, .0, -.006, -.022, -.07])
YS = spline([2.3, 1.6, .8, 0, -.8, -1.5, -2.3], [.770, .818, .846, .866, .884, .902, .925])   # one long crease, lamp to lamp
FZ = spline([.10, .20, .30, .42, .54, .66, .76, .84, .92], [2.06, 2.175, 2.240, 2.274, 2.282, 2.268, 2.232, 2.170, 2.06])
HD = spline([2.3, 2.1, 1.9, 1.6, 1.35, 1.1, .8, 0, -.8, -1.5, -2.3], [.795, .880, .942, 1.012, 1.052, 1.072, 1.078, 1.082, 1.095, 1.112, 1.130])
BG = spline([1.4, 1.1, .6, 0, -.7, -1.4, -1.9, -2.3], [.775, .800, .822, .832, .832, .820, .790, .750])
ZW = spline([.85, 1.04, 1.2, 1.4, 1.55, 1.66, 1.78], [1.62, 1.36, 1.135, .84, .605, .42, .20])
RF = spline([.6, .2, -.2, -.8, -1.4, -1.9, -2.3], [1.640, 1.700, 1.722, 1.724, 1.702, 1.664, 1.622])
RR = spline([.13, .22, .32, .45, .6, .75, .9, 1.05, 1.2, 1.35, 1.5, 1.62, 1.78], [-2.10, -2.19, -2.255, -2.285, -2.282, -2.266, -2.252, -2.236, -2.206, -2.163, -2.108, -2.055, -1.97])
BT = spline([2.3, 2.0, 1.4, 0, -1.3, -1.9, -2.3], [.245, .205, .185, .180, .190, .235, .295])
HANDLES = (.065, -.215)
def rho(z, y): return np.minimum(np.hypot(z - ZF, y - YW), np.hypot(z - ZR, y - YW))
def side(z, y):
    d = y - YS(z); r = .006; fade = 1 - .45 * step(1.7, 2.2, z)
    s = W(z) + SEC(y) - .150 * fade * (np.sqrt(d * d + r * r) - r)
    m = step(1.0, .15, z) * step(-1.12, -.35, z)
    s = s - .013 * m * np.exp(-((y - .50) / .085)**2)                       # soft hollow over the sill
    for hz in HANDLES: s = s - .016 * np.exp(-(((z - hz) / .062)**4 + ((y - HY) / .030)**4))
    q = rho(z, y); return s + .019 * np.exp(-((q - .40) / .095)**2) * step(.28, .50, y) * (1 - step(.78, .92, y))
def hoodline(z): return .37 + .27 * (1 - step(1.1, 2.25, z))
def body(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; x2 = x * x
    s = x - side(z, y)
    a = x - hoodline(z); bulge = .012 * step(-.05, .012, -a) * (1 - step(1.95, 2.2, z)) * step(.9, 1.25, z)
    top = y - (HD(z) - .085 * x2 + bulge)
    fr = z - (FZ(y) - .125 * x2 - .19 * x2 * x2)
    rr = RR(y) + .070 * x2 + .10 * x2 * x2 - z
    bot = BT(z) - y
    low = smax(s, top, .10); low = smax(low, .90 * fr, .22); low = smax(low, .95 * rr, .16); low = smax(low, bot, .06)
    gs = .95 * (x - (BG(z) - .250 * (y - 1.10) - .17 * (y - 1.10)**2))
    ws = .55 * (z - (ZW(y) - .16 * x2 - .10 * x2 * x2)); rf = y - (RF(z) - .115 * x2)
    gh = smax(smax(gs, rf, .125), ws, .075); gh = smax(gh, .88 * rr, .11); gh = smax(gh, .82 - y, .02)
    return smin(low, gh, .035)
BOX = ((0, .12, -2.36), (.98, 1.79, 2.36))
