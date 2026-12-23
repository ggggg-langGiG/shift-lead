"""The hatchback's skin as one formula (f<0 inside). x to the driver's side, y up, z to the nose, metres."""
from surf import *
ZF, ZR, YW, RW, RA, XW = 1.280, -1.270, .325, .325, .362, .772     # axles, wheel centre height, tyre radius, arch opening, wheel centre x
W = spline([2.1, 1.75, 1.28, .80, 0, -.70, -1.27, -1.70, -2.05], [.800, .866, .893, .874, .870, .880, .902, .884, .832])
SEC = spline([.12, .20, .28, .36, .46, .58, .70, .80, .88, .96, 1.03, 1.20], [-.105, -.052, -.020, -.005, -.008, -.022, -.021, -.008, .0, -.014, -.045, -.13])
YS = spline([2.1, 1.6, .8, 0, -.8, -1.5, -2.05], [.775, .822, .858, .880, .902, .922, .936])      # shoulder crease, nose to tail
FZ = spline([.10, .20, .30, .40, .50, .60, .70, .80, .90, 1.0], [1.90, 2.005, 2.066, 2.095, 2.102, 2.092, 2.066, 2.018, 1.94, 1.84])
HD = spline([2.1, 1.9, 1.5, 1.0, .5, 0, -.7, -1.5, -2.05], [.752, .800, .868, .938, .965, .975, .995, 1.018, 1.030])
BG = spline([1.0, .8, .2, -.4, -1.0, -1.5, -1.9], [.755, .770, .795, .802, .790, .755, .715])
ZW = spline([.85, .93, 1.05, 1.20, 1.33, 1.42], [1.185, 1.040, .825, .560, .325, .160])
RF = spline([.5, .15, -.2, -.7, -1.2, -1.6, -1.9], [1.372, 1.424, 1.440, 1.432, 1.402, 1.363, 1.328])
RR = spline([.12, .22, .34, .46, .58, .70, .82, .92, 1.00, 1.12, 1.28, 1.42], [-1.85, -1.945, -2.012, -2.036, -2.034, -2.018, -2.000, -1.966, -1.905, -1.800, -1.665, -1.550])
BT = spline([2.1, 1.75, 1.2, 0, -1.2, -1.75, -2.05], [.235, .190, .170, .165, .172, .215, .300])
HANDLES = (-.090, -.985)
def rho(z, y): return np.minimum(np.hypot(z - ZF, y - YW), np.hypot(z - ZR, y - YW))
def soft(d, r): return np.sqrt(d * d + r * r) - r
def side(z, y):
    d = y - YS(z); s = W(z) + SEC(y) - .12 * (1 - .4 * step(1.6, 2.05, z)) * soft(d, .005)
    m = step(.92, .25, z) * step(-.92, -.25, z)                                                  # between the wheels only
    e = y - (.395 + .075 * (.85 - z) / 1.6); s = s + m * (.15 * soft(e, .022) * np.exp(-(e / .12)**2) - .007 * np.exp(-((e - .085) / .055)**2))   # lower door line, rising to the rear
    for hz in HANDLES: s = s - .015 * np.exp(-(((z - hz) / .058)**4 + ((y - .826) / .027)**4))
    q = rho(z, y); up = step(.22, .45, y)
    return s + .026 * np.exp(-((q - .40) / .115)**2) * up * (1 - step(.78, .95, y))                    # wide shoulders over the wheels
def hoodline(z): return .30 + .24 * (1 - step(.9, 2.05, z))
def body(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; x2 = x * x
    s = x - side(z, y); a = x - hoodline(z); bulge = .012 * step(-.045, .010, -a) * (1 - step(1.75, 2.0, z)) * step(.6, 1.0, z)
    top = y - (HD(z) - .080 * x2 + bulge)
    fr = z - (FZ(y) - .120 * x2 - .20 * x2 * x2)
    rr = RR(y) + .085 * x2 + .15 * x2 * x2 - z; rl = rr + .085 * soft(y - .945, .006) * step(.72, .82, y) * step(1.13, 1.0, y) - .006    # a sharp edge across the tail gate, above the lamps
    bot = BT(z) - y
    low = smax(s, top, .095); low = smax(low, .92 * fr, .19); low = smax(low, .95 * rl, .15); low = smax(low, bot, .05)
    gs = .93 * (x - (BG(z) - .40 * (y - .95) - .16 * (y - .95)**2))
    ws = .50 * (z - (ZW(y) - .16 * x2 - .10 * x2 * x2)); rf = y - (RF(z) - .12 * x2)
    gh = smax(smax(gs, rf, .105), ws, .062); gh = smax(gh, .80 * rr, .10); gh = smax(gh, .75 - y, .02)
    return smin(low, gh, .035)
BOX = ((0, .12, -2.12), (.98, 1.50, 2.16))
