"""The orange coupe as one formula. x to the driver's side, y up, z to the nose, metres. f<0 inside."""
from surf import *
ZF, ZR, YW, RW, RA = 1.215, -1.192, .3005, .3005, .338     # axles, wheel centre height, tyre radius, arch opening
W = spline([2.12, 1.80, 1.215, .75, .2, -.35, -.80, -1.20, -1.65, -2.12], [.770, .838, .876, .860, .834, .836, .876, .914, .892, .815])
SEC = spline([.12, .18, .26, .34, .44, .56, .66, .76, .84, .92, 1.05], [-.080, -.046, -.020, -.008, -.010, -.016, -.010, .0, -.010, -.034, -.10])
YS = spline([2.12, 1.7, 1.2, .6, 0, -.45, -.80, -1.20, -1.65, -2.12], [.672, .700, .716, .722, .728, .744, .782, .818, .826, .815])   # shoulder crease, kicks up over the rear wheel
FZ = spline([.10, .17, .26, .36, .48, .58, .66, .715, .77, .85], [1.98, 2.055, 2.090, 2.102, 2.106, 2.116, 2.121, 2.104, 2.05, 1.93])
HD = spline([2.12, 1.9, 1.6, 1.2, .8, .3, -.4, -1.0, -1.45, -1.75, -1.98, -2.12], [.716, .756, .795, .833, .862, .880, .893, .903, .910, .913, .934, .958])
BG = spline([.8, .5, .1, -.4, -.8, -1.1, -1.4, -1.8], [.668, .690, .706, .702, .672, .622, .548, .44])
ZW = spline([.80, .88, .95, 1.05, 1.15, 1.24, 1.32], [.900, .728, .580, .372, .165, -.020, -.18])     # windscreen
ZB = spline([.82, .92, 1.0, 1.08, 1.16, 1.23, 1.30], [-1.80, -1.535, -1.340, -1.150, -.950, -.750, -.52])     # fastback glass
RF = spline([.4, .05, -.25, -.6, -.9, -1.3], [1.232, 1.268, 1.278, 1.264, 1.232, 1.16])
RR = spline([.12, .20, .28, .38, .50, .62, .72, .82, .90, .945, 1.0], [-1.93, -2.02, -2.085, -2.115, -2.121, -2.098, -2.080, -2.082, -2.100, -2.110, -2.112])
BT = spline([2.12, 1.8, 1.2, 0, -1.2, -1.7, -2.12], [.170, .155, .150, .150, .155, .185, .250])
XW = (.764, .772)      # wheel middles
HANDLES = (-.44,)
def YL(z): return .375 - .085 * (z - .1)
def rho(z, y): return np.minimum(np.hypot(z - ZF, y - YW), np.hypot(z - ZR, y - YW) - .008)
def side(z, y):
    d = y - YS(z); r = .005; fade = 1 - .6 * step(1.75, 2.1, z)
    s = W(z) + SEC(y) - .25 * fade * (np.sqrt(d * d + r * r) - r)
    m = step(.88, .50, z) * step(-.90, -.45, z); u = y - YL(z); s = s - .019 * m * step(-.016, .034, u) * (1 - step(.03, .27, u))     # scallop in the door: a ledge that rises to the rear and dies out at the hip
    for hz in HANDLES: s = s - .014 * np.exp(-(((z - hz) / .052)**4 + ((y - .792) / .025)**4))
    qf = np.hypot(z - ZF, y - YW); qr = np.hypot(z - ZR, y - YW); up = 1 - step(.70, .86, y)
    return s + up * (.018 * np.exp(-((qf - .365) / .085)**2) + .034 * np.exp(-((qr - .375) / .105)**2)) * step(.2, .42, y)
def dome(x, z):
    a = x - (.205 + .055 * step(2.0, .8, z)); return .020 * step(.014, -.020, a) * (1 - step(1.80, 2.02, z)) * step(.70, .95, z)
def body(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; x2 = x * x
    s = x - side(z, y)
    crown = .016 * np.exp(-((x - .66) / .12)**2) * step(.5, 1.1, z) * (1 - step(1.55, 2.0, z))        # front wings stand a little proud of the bonnet
    top = y - (HD(z) - .070 * x2 + dome(x, z) + crown)
    fr = z - (FZ(y) - .045 * (np.sqrt(x2 + .0036) - .06) - .062 * x2 - .16 * x2 * x2)
    rr = RR(y) + .070 * x2 + .12 * x2 * x2 - z
    bot = BT(z) - y
    low = smax(s, top, .085); low = smax(low, .92 * fr, .13); low = smax(low, .95 * rr, .085); low = smax(low, bot, .045)
    gs = .88 * (x - (BG(z) - .50 * (y - .90) - .16 * (y - .90)**2))
    ws = .43 * (z - (ZW(y) - .13 * x2 - .16 * x2 * x2)); rf = y - (RF(z) - .115 * x2)
    bl = .37 * (ZB(y) + .10 * x2 - z)
    gh = smax(smax(gs, rf, .10), ws, .055); gh = smax(gh, bl, .055); gh = smax(gh, .72 - y, .02)
    return smin(low, gh, .035)
BOX = ((0, .11, -2.17), (.97, 1.32, 2.17))
