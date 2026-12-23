from surf import *
ZF, ZR, YW, RW, RA = 1.432, -1.298, .376, .376, .432     # axles, wheel centre height, tyre radius, arch opening
W = spline([2.3, 1.95, 1.43, .9, 0, -.8, -1.3, -1.8, -2.3], [.800, .868, .903, .905, .906, .910, .914, .892, .845])
SEC = spline([.15, .22, .30, .38, .47, .58, .72, .85, .95, 1.03, 1.12, 1.3], [-.110, -.060, -.024, -.006, -.010, -.024, -.021, -.007, .0, -.012, -.040, -.12])
YS = spline([2.3, 1.6, .8, 0, -.8, -1.5, -2.3], [.925, .955, .972, .984, .996, 1.010, 1.025])   # shoulder crease
FZ = spline([.10, .22, .32, .43, .55, .68, .80, .90, .98, 1.08], [2.10, 2.195, 2.262, 2.297, 2.303, 2.292, 2.272, 2.242, 2.195, 2.10])
HD = spline([2.3, 2.1, 1.8, 1.4, 1.0, .5, 0, -.7, -1.5, -2.3], [.972, 1.010, 1.052, 1.096, 1.130, 1.158, 1.175, 1.195, 1.215, 1.225])
BG = spline([1.1, .9, .2, -.6, -1.3, -1.9, -2.3], [.752, .768, .797, .800, .785, .738, .690])
ZW = spline([1.0, 1.1, 1.3, 1.5, 1.62, 1.75], [1.225, 1.085, .800, .505, .310, .085])
RF = spline([.5, .1, -.3, -.9, -1.5, -2.0, -2.3], [1.640, 1.682, 1.695, 1.684, 1.648, 1.598, 1.56])
RR = spline([.15, .24, .34, .46, .58, .72, .90, 1.05, 1.15, 1.30, 1.50, 1.65, 1.75], [-2.08, -2.18, -2.262, -2.300, -2.298, -2.278, -2.258, -2.228, -2.186, -2.100, -1.975, -1.865, -1.79])
BT = spline([2.3, 2.0, 1.4, 0, -1.3, -1.9, -2.3], [.285, .235, .21, .205, .215, .255, .33])
HANDLES = (.075, -1.02)
def rho(z, y): return np.minimum(np.hypot(z - ZF, y - YW), np.hypot(z - ZR, y - YW))
def side(z, y):
    d = y - YS(z); r = .007; fade = 1 - .5 * step(1.7, 2.25, z)
    s = W(z) + SEC(y) - .11 * fade * (np.sqrt(d * d + r * r) - r)
    d2 = y - (.565 + .055 * (.95 - z) / 1.7); s = s + .10 * step(1.45, 1.15, z) * step(-1.95, -1.60, z) * (np.sqrt(d2 * d2 + 1e-4) - .01) * np.exp(-(d2 / .13)**2) - .006 * step(1.45, 1.15, z) * step(-1.95, -1.60, z) * np.exp(-((y - .66) / .06)**2)      # lower door line: a scoop that catches the sky
    for hz in HANDLES: s = s - .017 * np.exp(-(((z - hz) / .060)**4 + ((y - .912) / .030)**4))      # the scoop behind each door handle
    q = rho(z, y); return s + .020 * np.exp(-((q - .47) / .13)**2) * step(.35, .62, y) * (1 - step(.86, 1.02, y))
def hoodline(z): return .36 + .16 * (1 - step(1.0, 2.2, z))
def body(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; x2 = x * x
    s = x - side(z, y)
    a = x - hoodline(z); bulge = .013 * step(-.05, .012, -a) * (1 - step(1.9, 2.2, z)) * step(.6, 1.0, z)
    top = y - (HD(z) - .075 * x2 + bulge)
    u = x + .9 * (2.25 - z)                                                     # bumper corner: a shallow pocket round the fog lamp, so it isn't one big blank
    pk = .019 * step(.660, .800, u - .22 * (y - .5)) * (1 - step(.95, 1.10, u)) * step(.47, .52, y) * (1 - step(.62, .86, y))
    fr = z + .8 * pk - (FZ(y) - .095 * x2 - .13 * x2 * x2)
    rr = RR(y) + .075 * x2 + .10 * x2 * x2 - z
    bot = BT(z) - y
    s = s + .5 * pk
    low = smax(s, top, .115); low = smax(low, .92 * fr, .21); low = smax(low, .95 * rr, .17); low = smax(low, bot, .06)
    gs = .95 * (x - (BG(z) - .335 * (y - 1.10) - .12 * (y - 1.10)**2))
    ws = .60 * (z - (ZW(y) - .15 * x2 - .09 * x2 * x2)); rf = y - (RF(z) - .12 * x2)
    gh = smax(smax(gs, rf, .12), ws, .075); gh = smax(gh, .88 * rr, .10); gh = smax(gh, .9 - y, .02)
    return smin(low, gh, .04)
BOX = ((0, .15, -2.36), (.98, 1.75, 2.36))
CAR_SEAT = (.42, .20)          # where the game's getting-out clip starts
HINGE = (.850, 0, .995)        # the driver's door turns here
